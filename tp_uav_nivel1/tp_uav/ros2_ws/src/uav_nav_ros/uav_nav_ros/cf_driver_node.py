"""
cf_driver_node -- Hace de "framework del lab": es el UNICO que habla con el
Crazyflie (por cflib) y lo expone en ROS 2.

Con CrazySim el URI es udp://127.0.0.1:19850 (el plugin de Gazebo le manda la
pose al firmware, como haria el mocap). Con un CF real seria radio://...

Publica:
  pose          geometry_msgs/PoseStamped   estimacion de estado del CF (en el
                                            simu = pose de Gazebo = "mocap")
Se suscribe:
  cmd_vel       geometry_msgs/TwistStamped  -> send_velocity_world_setpoint
  cmd_position  geometry_msgs/PoseStamped   -> send_position_setpoint
Servicios:
  takeoff       uav_nav_interfaces/Takeoff  -> high_level_commander.takeoff
  land          uav_nav_interfaces/Land     -> high_level_commander.land
  go_to         uav_nav_interfaces/GoTo     -> high_level_commander.go_to
  stop          std_srvs/Trigger            -> high_level_commander.stop (corta motores, sin bloquear el CF)

Parametros:
  uri, frame_id, pose_rate_hz, reset_estimator, arm,
  publish_pose  (bool, en vivo) false = deja de publicar la pose (perdida de pose)
  push_velocity ([vx,vy,vz] m/s, en vivo) se SUMA a cada cmd_vel: simula una
                rafaga que empuja al CF. Solo para las demos de emergencia en
                simulacion (sim/demo_emergencias.py). Default [0, 0, 0].
  mocap_topic   (str) si no esta vacio, se suscribe a ese PoseStamped (mocap del
                lab) y se lo manda al CF como posicion externa (extpos) para su
                estimador. Vacio = no (en CrazySim lo hace el simulador, y en el
                lab puede hacerlo el framework).
"""

import math
import os
import threading
import time

import rclpy
from geometry_msgs.msg import PoseStamped, TwistStamped
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from std_srvs.srv import Trigger

from uav_nav_interfaces.srv import GoTo, Land, Takeoff

import cflib.crtp
from cflib.crazyflie import Crazyflie
from cflib.crazyflie.log import LogConfig
from cflib.crazyflie.syncCrazyflie import SyncCrazyflie


class CfDriver(Node):
    def __init__(self):
        super().__init__('cf_driver')
        self.declare_parameter('uri', 'udp://127.0.0.1:19850')
        self.declare_parameter('frame_id', 'world')
        self.declare_parameter('pose_rate_hz', 100.0)
        self.declare_parameter('publish_pose', True)
        self.declare_parameter('reset_estimator', True)
        self.declare_parameter('arm', True)
        self.declare_parameter('push_velocity', [0.0, 0.0, 0.0])
        self.declare_parameter('mocap_topic', '')

        self.frame_id = self.get_parameter('frame_id').value
        self.pub_pose = self.create_publisher(PoseStamped, 'pose', 10)
        self._lowlevel = False
        self._last_z = None

        uri = self.get_parameter('uri').value
        self.get_logger().info(f'Conectando a {uri} ...')
        cflib.crtp.init_drivers()
        self.scf = SyncCrazyflie(uri, cf=Crazyflie(rw_cache='/tmp/cf_cache'))
        # cflib espera la conexion para siempre, sin avisar, y mientras tanto
        # Ctrl+C no lo corta (rclpy se queda con la senal). Si quedaba vivo, se
        # enganchaba al proximo CrazySim y trababa al siguiente driver.
        connected = threading.Event()

        def _watch():
            t0, next_warn = time.monotonic(), 30
            while not connected.wait(0.5):
                if not rclpy.ok():                    # llego Ctrl+C
                    print('[cf_driver] Ctrl+C durante la conexion: salgo.', flush=True)
                    os._exit(130)
                if time.monotonic() - t0 >= next_warn:
                    self.get_logger().warn(
                        f'Sin conexion hace {next_warn} s. Normalmente tarda ~20 s. Si sigue asi: '
                        'Ctrl+C aca, Ctrl+C a CrazySim, relanzar CrazySim y recien despues esto.')
                    next_warn += 30

        threading.Thread(target=_watch, daemon=True).start()
        try:
            self.scf.open_link()
        except Exception as e:
            self.get_logger().error(
                f'No pude conectar a {uri}: {str(e).splitlines()[-1]}. '
                'Esta corriendo CrazySim? Lanzarlo primero (terminal A) y despues esto.')
            raise SystemExit(1)
        finally:
            connected.set()
        self.cf = self.scf.cf
        self.get_logger().info('Conectado.')

        self._setup_cf()
        self._start_logging(float(self.get_parameter('pose_rate_hz').value))

        self.create_subscription(TwistStamped, 'cmd_vel', self._on_cmd_vel, 10)
        self.create_subscription(PoseStamped, 'cmd_position', self._on_cmd_position, 10)
        self.create_service(Takeoff, 'takeoff', self._srv_takeoff)
        self.create_service(Land, 'land', self._srv_land)
        self.create_service(GoTo, 'go_to', self._srv_go_to)
        self.create_service(Trigger, 'stop', self._srv_stop)

        mocap = self.get_parameter('mocap_topic').value
        self._mocap_n, self._mocap_reset = 0, False
        if mocap:
            self.create_subscription(PoseStamped, mocap, self._on_mocap, 10)
            self.create_timer(0.5, self._reset_with_mocap)
            self.get_logger().info(f'Reenviando {mocap} al CF como extpos')

    # ------------------------------------------------------------ setup
    def _set_param(self, name, value):
        try:
            self.cf.param.set_value(name, str(value))
            return True
        except Exception as e:  # el parametro puede no existir en este firmware
            self.get_logger().warn(f'No pude setear {name}: {e}')
            return False

    def _setup_cf(self):
        self._set_param('commander.enHighLevel', 1)   # firmwares viejos lo necesitan
        if self.get_parameter('reset_estimator').value:
            if self._set_param('kalman.resetEstimation', 1):
                time.sleep(0.1)
                self._set_param('kalman.resetEstimation', 0)
                time.sleep(1.0)
                self.get_logger().info('Estimador reseteado.')
        if self.get_parameter('arm').value and hasattr(self.cf.platform, 'send_arming_request'):
            self.cf.platform.send_arming_request(True)
            time.sleep(0.5)
            self.get_logger().info('CF armado.')

    def _start_logging(self, rate_hz):
        period = max(10, int(round(1000.0 / rate_hz)))
        lc = LogConfig(name='pose', period_in_ms=period)
        for v in ('stateEstimate.x', 'stateEstimate.y', 'stateEstimate.z', 'stateEstimate.yaw'):
            lc.add_variable(v, 'float')
        self.cf.log.add_config(lc)
        lc.data_received_cb.add_callback(self._on_log)
        lc.start()
        self._logconf = lc
        self.get_logger().info(f'Publicando pose cada {period} ms.')

    # ------------------------------------------------------------ pose
    def _on_log(self, timestamp, data, logconf):
        self._last_z = float(data['stateEstimate.z'])
        if not rclpy.ok() or not self.get_parameter('publish_pose').value:
            return
        msg = PoseStamped()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.header.frame_id = self.frame_id
        msg.pose.position.x = float(data['stateEstimate.x'])
        msg.pose.position.y = float(data['stateEstimate.y'])
        msg.pose.position.z = float(data['stateEstimate.z'])
        yaw = math.radians(float(data['stateEstimate.yaw']))
        msg.pose.orientation.z = math.sin(yaw / 2.0)
        msg.pose.orientation.w = math.cos(yaw / 2.0)
        try:
            self.pub_pose.publish(msg)
        except Exception:      # cerrando (Ctrl+C): el contexto de ROS ya no existe
            pass

    # ------------------------------------------------------------ comandos
    def _to_high_level(self):
        # los setpoints de bajo nivel tienen prioridad: hay que "soltarlos"
        if self._lowlevel:
            self.cf.commander.send_notify_setpoint_stop()
            self._lowlevel = False

    def _on_cmd_vel(self, msg):
        v = msg.twist.linear
        b = self.get_parameter('push_velocity').value
        yaw_rate_deg = math.degrees(msg.twist.angular.z)
        self.cf.commander.send_velocity_world_setpoint(v.x + b[0], v.y + b[1], v.z + b[2],
                                                       yaw_rate_deg)
        self._lowlevel = True

    def _on_mocap(self, msg):
        p = msg.pose.position
        self.cf.extpos.send_extpos(p.x, p.y, p.z)
        self._mocap_n += 1

    def _reset_with_mocap(self):
        # El reset del arranque fue ANTES de que llegara el mocap: se repite una
        # vez cuando ya esta llegando, para que el estimador arranque en la pose real.
        if self._mocap_reset or self._mocap_n < 20:
            if not self._mocap_reset and self._mocap_n == 0:
                self.get_logger().warn('Todavia no llega nada del mocap '
                                       f'({self.get_parameter("mocap_topic").value})',
                                       throttle_duration_sec=5.0)
            return
        self._mocap_reset = True
        if self._set_param('kalman.resetEstimation', 1):
            time.sleep(0.1)
            self._set_param('kalman.resetEstimation', 0)
            self.get_logger().info(f'Estimador reseteado con el mocap ({self._mocap_n} poses recibidas)')

    def _on_cmd_position(self, msg):
        p = msg.pose.position
        self.cf.commander.send_position_setpoint(p.x, p.y, p.z, 0.0)
        self._lowlevel = True

    def _srv_takeoff(self, req, res):
        self._to_high_level()
        self.cf.high_level_commander.takeoff(float(req.height), float(req.duration))
        self.get_logger().info(f'takeoff a {req.height:.2f} m en {req.duration:.1f} s')
        res.success = True
        return res

    def _srv_land(self, req, res):
        self._to_high_level()
        self.cf.high_level_commander.land(float(req.height), float(req.duration))
        self.get_logger().info(f'land a {req.height:.2f} m en {req.duration:.1f} s')
        res.success = True
        return res

    def _srv_go_to(self, req, res):
        self._to_high_level()
        g = req.goal
        self.cf.high_level_commander.go_to(g.x, g.y, g.z, 0.0, float(req.duration))
        self.get_logger().info(f'go_to ({g.x:.2f}, {g.y:.2f}, {g.z:.2f}) en {req.duration:.1f} s')
        res.success = True
        return res

    def _srv_stop(self, req, res):
        # NO send_stop_setpoint(): el supervisor del firmware lo toma como parada
        # de emergencia y deja el CF bloqueado ("SUP: Locked, reboot required"),
        # y no vuelve a despegar sin reiniciar. stop() del alto nivel apaga los
        # motores igual (si esta volando, cae) pero sin bloquear.
        self._to_high_level()
        self.cf.high_level_commander.stop()
        self.get_logger().info('stop (motores apagados)')
        res.success = True
        return res

    def close(self):
        # Si se cierra el driver (Ctrl+C) con el CF en el aire, que aterrice: el
        # alto nivel corre a bordo y termina aunque se corte el enlace. NUNCA
        # send_stop_setpoint(): bloquea el CF (ver _srv_stop) y si vuela, cae.
        try:
            if self._last_z is not None and self._last_z > 0.10:
                self._to_high_level()
                self.cf.high_level_commander.land(0.0, max(2.0, 2.0 * self._last_z))
                print(f'[cf_driver] Cerrando con el CF en el aire (z={self._last_z:.2f} m): '
                      'aterrizaje.', flush=True)
                time.sleep(0.2)
            self._logconf.stop()
        except Exception:
            pass
        try:
            self.scf.close_link()
        except Exception:
            pass


def main(args=None):
    rclpy.init(args=args)
    node = CfDriver()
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
            node.close()
            node.destroy_node()
        except BaseException:      # un segundo Ctrl+C mientras cierra: no ensuciar
            pass
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
