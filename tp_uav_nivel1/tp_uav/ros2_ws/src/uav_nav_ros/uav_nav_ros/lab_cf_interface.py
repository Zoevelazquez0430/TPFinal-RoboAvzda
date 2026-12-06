"""
lab_cf_interface -- CrazyflieInterface para la estacion terrena del LINAR (linar-gs).

En el labo la radio la maneja la estacion (Crazyswarm2 + cmd_gate +
flight_director). Nosotros solo publicamos setpoints:
  * El operador despega con `cfgs takeoff` y el CF queda en HOLD.
  * Mientras publicamos /cfN/cmd_full_state a 50 Hz, el CF nos obedece.
  * Si dejamos de publicar mas de 0.25 s, el flight_director aterriza solo.

Por eso:
  send_full_state / send_position -> FullState     en cmd_full_state
  send_velocity_world             -> VelocityWorld en cmd_velocity_world
  takeoff(h, T) / go_to(p, T)     -> tramo quintico desde donde esta el CF, que
                                     publicamos NOSOTROS a 50 Hz (el CF ya vuela),
                                     con el mismo seguidor que la mision
  land / emergency_land / stop    -> dejamos de publicar y aterriza la estacion.
                                     Nunca cortamos motores desde aca.

QoS de los comandos: reliable, volatile, keep_last 10 (lo que pide la compuerta).
pad_z0 (PointStamped, transient_local + reliable): altura del piso de la
plataforma, la referencia de z del ORIGEN.
El yaw se mantiene en el que tenia el CF cuando empezamos a publicar.
"""

import math

import numpy as np
from geometry_msgs.msg import PointStamped
from rclpy.qos import DurabilityPolicy, HistoryPolicy, QoSProfile, ReliabilityPolicy

from uav_nav.cf_interface import CrazyflieInterface
from uav_nav.follower import TrajectoryFollower
from uav_nav.planner import QuinticSegment

CMD_QOS = QoSProfile(depth=10, reliability=ReliabilityPolicy.RELIABLE,
                     durability=DurabilityPolicy.VOLATILE, history=HistoryPolicy.KEEP_LAST)
LATCHED_QOS = QoSProfile(depth=1, reliability=ReliabilityPolicy.RELIABLE,
                         durability=DurabilityPolicy.TRANSIENT_LOCAL,
                         history=HistoryPolicy.KEEP_LAST)


class LabCrazyflie(CrazyflieInterface):
    def __init__(self, node, get_position, follower_params, get_yaw=lambda: None,
                 frame_id='world'):
        try:
            from crazyflie_interfaces.msg import FullState, VelocityWorld
        except ImportError as e:
            raise SystemExit(
                'Falta crazyflie_interfaces. Instalar con:\n  sudo apt install '
                'ros-humble-crazyflie-interfaces ros-humble-motion-capture-tracking-interfaces'
            ) from e
        self._FullState, self._VelocityWorld = FullState, VelocityWorld
        self.node, self.get_position, self.get_yaw = node, get_position, get_yaw
        self.frame_id = frame_id
        self.pub_fs = node.create_publisher(FullState, 'cmd_full_state', CMD_QOS)
        self.pub_vw = node.create_publisher(VelocityWorld, 'cmd_velocity_world', CMD_QOS)
        self.pad_z0 = None
        node.create_subscription(PointStamped, 'pad_z0', self._on_pad, LATCHED_QOS)
        self._seg = None            # tramo propio (takeoff / go_to)
        self._follower = TrajectoryFollower(follower_params)
        self._yaw = 0.0
        self.publishing = False
        node.create_timer(1.0 / follower_params.rate_hz, self._tick)

    # ------------------------------------------------------------ helpers
    def _on_pad(self, msg):
        if self.pad_z0 is None:
            self.node.get_logger().info(f'pad_z0 = {msg.point.z:.3f} m (piso de la plataforma)')
        self.pad_z0 = float(msg.point.z)

    def _now(self):
        return self.node.get_clock().now().nanoseconds * 1e-9

    def _begin(self):
        if not self.publishing:
            y = self.get_yaw()
            self._yaw = float(y) if y is not None else 0.0
            self.publishing = True
            self.node.get_logger().info(
                f'Empezamos a publicar setpoints (yaw fijo {math.degrees(self._yaw):.0f} grados)')

    def _silence(self, why):
        self._seg = None
        if self.publishing:
            self.publishing = False
            self.node.get_logger().warn(
                f'{why}: dejamos de publicar. La estacion aterriza el CF (hueco > 0.25 s).')

    def _publish_fs(self, p, v=None, a=None):
        m = self._FullState()
        m.header.stamp = self.node.get_clock().now().to_msg()
        m.header.frame_id = self.frame_id
        m.pose.position.x, m.pose.position.y, m.pose.position.z = map(float, p)
        m.pose.orientation.z = math.sin(self._yaw / 2)
        m.pose.orientation.w = math.cos(self._yaw / 2)
        if v is not None:
            m.twist.linear.x, m.twist.linear.y, m.twist.linear.z = map(float, v)
        if a is not None:
            m.acc.x, m.acc.y, m.acc.z = map(float, a)
        self.pub_fs.publish(m)

    def command_listeners(self):
        """Cuantos escuchan el topico de comandos que vamos a usar (la compuerta = 1)."""
        pub = self.pub_vw if self._follower.fp.mode == 'velocity' else self.pub_fs
        return pub.topic_name, pub.get_subscription_count()

    def _tick(self):
        """Publica el tramo propio (takeoff / go_to). Al terminar, mantiene el punto final."""
        if self._seg is None:
            return
        p_meas = self.get_position()
        if p_meas is None:
            return
        cmd = self._follower.compute(self._now(), p_meas, self._seg)
        if cmd.kind == 'velocity':
            self._publish_vw(cmd.value)
        else:
            self._publish_fs(cmd.p_ref, cmd.v_ref, cmd.a_ref)

    # --- bajo nivel: los llama la mision a 50 Hz ----------------------------
    def send_full_state(self, p, v, a):
        self._seg = None
        self._begin()
        self._publish_fs(p, v, a)

    def send_position(self, p, yaw=0.0):
        self._seg = None
        self._begin()
        self._publish_fs(p)

    def send_velocity_world(self, v, yaw_rate=0.0):
        self._seg = None
        self._begin()
        self._publish_vw(v, yaw_rate)

    def _publish_vw(self, v, yaw_rate=0.0):
        m = self._VelocityWorld()
        m.header.stamp = self.node.get_clock().now().to_msg()
        m.header.frame_id = self.frame_id
        m.vel.x, m.vel.y, m.vel.z = map(float, v)
        m.yaw_rate = float(yaw_rate)
        self.pub_vw.publish(m)

    # --- "alto nivel": tramos que publicamos nosotros -----------------------
    def go_to(self, p, duration):
        p0 = self.get_position()
        if p0 is None:
            self._silence('go_to sin pose del CF')
            return
        self._begin()
        self._seg = QuinticSegment(np.asarray(p0, float), np.asarray(p, float),
                                   self._now(), max(float(duration), 0.5))

    def takeoff(self, height, duration):
        """El CF ya esta en el aire (cfgs takeoff): lo llevamos a `height` sobre su x, y."""
        p0 = self.get_position()
        if p0 is None:
            self._silence('takeoff sin pose del CF')
            return
        self.go_to([p0[0], p0[1], height], duration)

    def land(self, height, duration):
        self._silence('Aterrizaje')

    def emergency_land(self, speed):
        self._silence('Emergencia')

    def stop(self):
        self._silence('Fin')
