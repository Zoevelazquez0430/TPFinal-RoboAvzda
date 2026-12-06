"""
mission_node -- Nuestro sistema de navegacion en ROS 2. Envuelve el nucleo
uav_nav (Mission) sin cambiarlo: los callbacks hacen lo mismo que el lazo del
simulador de Python.

Se suscribe:
  cf_pose        geometry_msgs/PoseStamped   pose del CF (mocap)        -> Mission.on_pose
  wall_pose      geometry_msgs/PoseStamped   T_v de la pared            -> Mission.on_wall
Publica:
  cmd_vel        geometry_msgs/TwistStamped  (via RosCrazyflie)
  cmd_position   geometry_msgs/PoseStamped   (via RosCrazyflie, modo position)
  mission_state  std_msgs/String             etapa actual / motivo de emergencia
  markers        visualization_msgs/MarkerArray  para RViz
Clientes:
  takeoff, land, go_to, stop                 (servicios del cf_driver)
Servicio:
  start          std_srvs/Trigger            arranca la mision
Timer:
  follower.rate_hz (50 Hz) -> Mission.step(t)
Parametros:
  cf_interface   ros (default): servicios/topicos de nuestro cf_driver
                 lab: estacion terrena del LINAR (cmd_full_state, pad_z0). El CF
                 lo despega `cfgs takeoff`; /start solo anda con el CF en el aire,
                 y al terminar (o ante una emergencia) dejamos de publicar y
                 aterriza la estacion. Fuerza takeoff_land_mode = lab.
  lab_min_start_height  [m] altura minima sobre pad_z0 para aceptar /start (lab)
  pad_z0         [m] fija el piso a mano (lab); NaN = leerlo de /cfN/pad_z0
  follower_mode  velocity | full_state | position; vacio = el de params_file
  max_tracking_error  umbral del error de seguimiento [m], en vivo; <= 0 lo desactiva
  goal           se puede cambiar en vivo ANTES de /start, o cuando la mision
                 ya termino (DONE, ABORTED, o EMERGENCY ya en el piso):
                 ros2 param set /mission_node goal "[1.0, 1.0, 1.2]"
                 Despues, /start arranca una mision NUEVA desde donde esta el CF.
RViz:
  el plan COMPLETO (verde) se ve desde antes de despegar; si no es valido,
  en rojo con el motivo.

Los nombres son relativos para poder remapearlos en el launch (la consigna dice
que los topicos del lab se mapean al momento del vuelo).
"""

import math
import os
from collections import deque

import numpy as np
import rclpy
from ament_index_python.packages import get_package_share_directory
from geometry_msgs.msg import PoseStamped
from rcl_interfaces.msg import SetParametersResult
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.time import Time
from std_msgs.msg import String
from std_srvs.srv import Trigger
from visualization_msgs.msg import MarkerArray

from uav_nav.geometry import WallWindow
from uav_nav.mission import FLYING, Mission, Phase
from uav_nav.params import load_params
from uav_nav.planner import MissionPlanner, PlanningError

from . import markers as mk
from .ros_cf_interface import RosCrazyflie


class MissionNode(Node):
    def __init__(self):
        super().__init__('mission_node')
        default_file = os.path.join(get_package_share_directory('uav_nav_ros'),
                                    'config', 'params.yaml')
        self.declare_parameter('params_file', default_file)
        P = load_params(self.get_parameter('params_file').value)
        self.declare_parameter('goal', [float(x) for x in P.mission.goal])
        self.declare_parameter('takeoff_land_mode', P.mission.takeoff_land_mode)
        self.declare_parameter('autostart', False)
        self.declare_parameter('use_header_stamp', False)
        self.declare_parameter('frame_id', 'world')
        self.declare_parameter('max_tracking_error', float(P.safety.max_tracking_error))
        self.declare_parameter('cf_interface', 'ros')
        self.declare_parameter('lab_min_start_height', 0.25)
        self.declare_parameter('pad_z0', float('nan'))
        self.declare_parameter('follower_mode', '')     # '' = el de params_file
        if self.get_parameter('follower_mode').value:
            P.follower.mode = self.get_parameter('follower_mode').value
        self.lab = self.get_parameter('cf_interface').value == 'lab'
        if self.lab:
            self.set_parameters([rclpy.Parameter('takeoff_land_mode', value='lab')])
        P.safety.max_tracking_error = float(self.get_parameter('max_tracking_error').value)
        P.mission.goal = [float(x) for x in self.get_parameter('goal').value]
        P.mission.takeoff_land_mode = self.get_parameter('takeoff_land_mode').value
        self.P = P
        self.frame = self.get_parameter('frame_id').value
        self.use_header_stamp = bool(self.get_parameter('use_header_stamp').value)

        self.last_p = None
        self.last_yaw = None
        self.trail = deque(maxlen=3000)
        if self.lab:
            from .lab_cf_interface import LabCrazyflie
            self.cf = LabCrazyflie(self, lambda: self.last_p, P.follower,
                                   lambda: self.last_yaw, self.frame)
        else:
            self.cf = RosCrazyflie(self, lambda: self.last_p, self.frame)
        self.mission = Mission(P, self.cf, 'cf1', log=self._log)
        self.geom = None
        self.started = bool(self.get_parameter('autostart').value)
        self._last_state = None

        self.create_subscription(PoseStamped, 'cf_pose', self._on_pose, 10)
        self.create_subscription(PoseStamped, 'wall_pose', self._on_wall, 10)
        self.pub_state = self.create_publisher(String, 'mission_state', 10)
        self.pub_markers = self.create_publisher(MarkerArray, 'markers', 10)
        self.create_service(Trigger, 'start', self._srv_start)
        self.add_on_set_parameters_callback(self._on_set_params)
        self.create_timer(1.0 / P.follower.rate_hz, self._tick)
        self.create_timer(0.1, self._publish_markers)
        self.create_timer(1.0, self._publish_static_markers)

        self.get_logger().info(
            f'Mision lista. OBJETIVO={P.mission.goal}, despegue/aterrizaje: '
            f'{P.mission.takeoff_land_mode}, seguidor: {P.follower.mode}'
            + (' (ESTACION DEL LINAR)' if self.lab else '') + '. '
            + ('Arranca sola.' if self.started else
               'Esperando: ros2 service call /mission/start std_srvs/srv/Trigger'))

    # ----------------------------------------------------------------- io
    def now(self):
        return self.get_clock().now().nanoseconds * 1e-9

    def _log(self, s):
        if 'EMERGENCIA' in s or 'INVALIDO' in s:
            self.get_logger().error(s)
        else:
            self.get_logger().info(s)

    def _on_pose(self, msg):
        t = Time.from_msg(msg.header.stamp).nanoseconds * 1e-9 if self.use_header_stamp \
            else self.now()
        p = np.array([msg.pose.position.x, msg.pose.position.y, msg.pose.position.z])
        q = msg.pose.orientation
        self.last_yaw = math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y ** 2 + q.z ** 2))
        self.last_p = p
        self.mission.on_pose(t, p)
        if not self.trail or np.linalg.norm(p - self.trail[-1]) > 0.01:
            self.trail.append(p)

    def _on_wall(self, msg):
        # T_v se toma mientras no despegamos; despues el plan queda fijo
        if self.mission.phase is not Phase.WAIT_INPUTS:
            return
        pos = [msg.pose.position.x, msg.pose.position.y, msg.pose.position.z]
        q = msg.pose.orientation
        self.geom = WallWindow.from_pose(pos, [q.x, q.y, q.z, q.w], self.P.wall)
        self.mission.on_wall(self.geom)

    def _ground_z(self):
        """Piso bajo el CF en modo lab: parametro pad_z0 o el topico. None si no se sabe."""
        z = float(self.get_parameter('pad_z0').value)
        if not math.isnan(z):
            return z
        return getattr(self.cf, 'pad_z0', None)

    def _finished(self):
        """La mision termino y el CF esta en el piso: se puede arrancar otra."""
        m = self.mission
        if m.phase in (Phase.DONE, Phase.ABORTED):
            return True
        if m.phase is Phase.EMERGENCY and self.last_p is not None and m.origin is not None:
            return bool(self.last_p[2] - m.origin[2] < 0.08)
        return False

    def _new_mission(self):
        """Mision nueva con el mismo CF: ORIGEN = donde este parado al arrancar."""
        self.mission = Mission(self.P, self.cf, 'cf1', log=self._log)
        if self.geom is not None:
            self.mission.on_wall(self.geom)
        if self.last_p is not None:
            self.mission.on_pose(self.now(), self.last_p)
        self.started = False
        self.trail.clear()
        self._last_state = None
        self.get_logger().info('Mision nueva lista (la anterior habia terminado)')

    def _on_set_params(self, params):
        for p in params:
            if p.name == 'max_tracking_error':
                # umbral del mecanismo extra; <= 0 lo desactiva (demos de emergencia)
                self.P.safety.max_tracking_error = float(p.value)
                self.get_logger().info(f'max_tracking_error = {float(p.value)} m'
                                       + (' (desactivado)' if p.value <= 0 else ''))
                continue
            if p.name != 'goal':
                continue
            finished = self._finished()
            if not finished and (self.started or self.mission.phase is not Phase.WAIT_INPUTS):
                return SetParametersResult(
                    successful=False,
                    reason=f'La mision esta en {self.mission.phase.name}: el objetivo se cambia '
                           'antes de /mission/start o cuando termino (con el CF en el piso)')
            g = [float(x) for x in p.value]
            if len(g) != 3:
                return SetParametersResult(successful=False, reason='goal tiene que ser [x, y, z]')
            self.P.mission.goal = g
            if finished:
                self._new_mission()          # toma P.mission.goal
            else:
                self.mission.set_goal(g)
            self._static_key = None          # redibujar el OBJETIVO
            pts, err = self._plan_preview()
            self.get_logger().info(f'Nuevo OBJETIVO={g}. ' + (
                f'PLAN INVALIDO: {err}' if err else
                f'Plan OK ({len(pts) - 1} tramos, verde en RViz)' if pts else
                'Falta la pose o la pared para planificar'))
        return SetParametersResult(successful=True)

    def _plan_preview(self):
        """
        Mismo plan que arma Mission al despegar (mismo planificador): ORIGEN ->
        despegue -> ida -> vuelta -> aterrizaje. Antes de despegar usa la pose
        actual como ORIGEN; despues, el ORIGEN que fijo la mision.
        """
        m = self.mission
        origin = m.origin
        if origin is None and self.last_p is not None:
            origin = self.last_p.copy()
            if self.lab and self._ground_z() is not None:
                origin[2] = self._ground_z()
        if origin is None or self.geom is None:
            return None, None
        planner = MissionPlanner(self.P, self.geom, m.arena)
        hover = planner.hover_point(origin)
        try:
            ida, _ = planner.cruise(hover, m.goal, 0.0, 'ida')
            vuelta, _ = planner.cruise(m.goal, hover, 0.0, 'vuelta')
        except PlanningError as e:
            return [origin, hover, m.goal], str(e)
        return [origin] + ida.waypoints() + vuelta.waypoints()[1:] + [origin], None

    def _srv_start(self, req, res):
        if self._finished():
            self._new_mission()
        if self.mission.phase is not Phase.WAIT_INPUTS or self.started:
            res.success = False
            res.message = f'La mision ya esta en {self.mission.phase.name}'
        elif self.last_p is None or self.geom is None:
            res.success = False
            res.message = 'Falta la pose del CF o la de la pared (revisar topicos)'
        elif self.lab and self._ground_z() is None:
            res.success = False
            res.message = ('Falta pad_z0 (no llega /cf1/pad_z0). Fijarlo a mano: '
                           'ros2 param set /mission_node pad_z0 <z del CF apoyado>')
        elif self.lab and self.cf.command_listeners()[1] == 0:
            res.success = False
            res.message = (f'Nadie escucha {self.cf.command_listeners()[0]}: la estacion no esta '
                           'arriba, no la vemos (DDS) o no tiene ese topico (probar el otro '
                           'follower.mode en params_lab.yaml)')
        elif self.lab and self.last_p[2] - self._ground_z() < \
                float(self.get_parameter('lab_min_start_height').value):
            res.success = False
            res.message = (f'El CF no esta en el aire (z - pad_z0 = '
                           f'{self.last_p[2] - self._ground_z():.2f} m). Primero cfgs takeoff.')
        else:
            if self.lab:
                self.mission.ground_z = self._ground_z()
            self.started = True
            res.success = True
            res.message = 'Mision iniciada'
        self.get_logger().info(res.message)
        return res

    # --------------------------------------------------------------- lazo
    def _tick(self):
        if self.started:
            self.mission.step(self.now())
        m = self.mission
        state = m.phase.name
        if m.phase is Phase.EMERGENCY and m.emergency:
            state += ': ' + ', '.join(e.code for e in m.emergency)
        if not self.started and m.phase is Phase.WAIT_INPUTS:
            state = 'WAIT_START'
        if state != self._last_state:
            self.pub_state.publish(String(data=state))
            self._last_state = state

    # ------------------------------------------------------------ markers
    def _publish_static_markers(self):
        if self.geom is None:
            return
        # Se arman solo cuando cambia la pared: este timer comparte el hilo con
        # el lazo de control y con la recepcion de la pose, y no lo puede trabar.
        key = (tuple(np.round(self.geom.t, 6)), tuple(np.round(self.geom.R, 6).ravel()))
        stamp = self.get_clock().now().to_msg()
        if getattr(self, '_static_key', None) != key:
            arr = MarkerArray()
            arr.markers.append(mk.arena_marker(self.mission.arena, self.frame, stamp))
            arr.markers += mk.wall_markers(self.geom, self.mission.arena, self.frame, stamp,
                                           clearance=self.P.wall.clearance)
            arr.markers.append(mk.goal_marker(self.P.mission.goal, self.frame, stamp))
            self._static_arr, self._static_key = arr, key
        for m in self._static_arr.markers:
            m.header.stamp = stamp
        arr = MarkerArray()
        arr.markers = list(self._static_arr.markers)
        pts, err = self._plan_preview()
        arr.markers += mk.plan_preview_markers(pts, self.frame, stamp, err)
        self.pub_markers.publish(arr)

    def _publish_markers(self):
        m = self.mission
        stamp = self.get_clock().now().to_msg()
        emergency = m.phase is Phase.EMERGENCY
        wps = m.ref.waypoints() if (m.ref is not None and hasattr(m.ref, 'waypoints')
                                    and m.phase in FLYING) else None
        ref = m.ref_p if (m.ref_p is not None and m.phase in FLYING) else None
        text = m.phase.value.upper()
        if emergency and m.emergency:
            text += '\n' + ', '.join(e.code for e in m.emergency)
        if not self.started and m.phase is Phase.WAIT_INPUTS:
            text = 'ESPERANDO /mission/start'
        arr = MarkerArray()
        arr.markers += [
            mk.path_marker(wps, self.frame, stamp),
            mk.ref_marker(ref, self.frame, stamp),
            mk.trail_marker(list(self.trail), self.frame, stamp),
            mk.drone_marker(self.last_p, self.frame, stamp, emergency),
            mk.text_marker(self.last_p, text, self.frame, stamp, emergency),
        ]
        self.pub_markers.publish(arr)


def main(args=None):
    rclpy.init(args=args)
    node = MissionNode()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    except Exception:
        if rclpy.ok():
            raise          # error de verdad: que se vea
        # si no, es un callback que corrio mientras ROS ya se apagaba (Ctrl+C)
    finally:
        try:
            node.destroy_node()
        except BaseException:      # un segundo Ctrl+C mientras cierra: no ensuciar
            pass
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
