"""
estacion_falsa -- Imita la estacion terrena del LINAR (linar-gs) sobre CrazySim,
para ensayar el modo lab en casa. Es NUESTRA lectura de la presentacion de la
catedra, no la estacion real:

  /poses              NamedPoseArray best-effort ~100 Hz  ("mocap" = estimacion del CF simulado)
  /cf1/pad_z0         PointStamped transient_local        (z del CF apoyado, al arrancar)
  /cf1/cmd_full_state, /cf1/cmd_velocity_world  -> al CF. Compuerta desactivada: reenvia
                      TODO, tambien despues de aterrizar (quien publica debe frenar solo).
  /estacion/takeoff   Trigger = cfgs takeoff --target cf1 --height <height>
  /estacion/land      Trigger = cfgs land --target cf1
  flight_director:    cliente publicando y hueco > 0.25 s -> aterriza.
                      HOLD sin cliente durante hold_sin_cliente s -> aterriza (D3.4).

Uso (con CrazySim corriendo, terminal A):
    python -m sim.estacion_falsa                  # desde tp_uav/
    python -m sim.estacion_falsa --height 0.5 --hold-sin-cliente 20
Despegar ("cfgs takeoff"):  ros2 service call /estacion/takeoff std_srvs/srv/Trigger
Aterrizar ("cfgs land"):    ros2 service call /estacion/land std_srvs/srv/Trigger
"""

import argparse
import math
import os
import threading
import time

import cflib.crtp
import rclpy
from cflib.crazyflie import Crazyflie
from cflib.crazyflie.log import LogConfig
from cflib.crazyflie.syncCrazyflie import SyncCrazyflie
from crazyflie_interfaces.msg import FullState, VelocityWorld
from geometry_msgs.msg import PointStamped
from motion_capture_tracking_interfaces.msg import NamedPose, NamedPoseArray
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.qos import (DurabilityPolicy, HistoryPolicy, QoSProfile, ReliabilityPolicy,
                       qos_profile_sensor_data)
from std_srvs.srv import Trigger

GAP = 0.25


class EstacionFalsa(Node):
    def __init__(self, a):
        super().__init__('estacion_falsa')
        self.a = a
        self.state = 'piso'          # piso | despegando | HOLD | cliente | aterrizando
        self.t_state = time.monotonic()
        self.last_cmd = None
        self.z0 = None
        self.p = None
        self.lock = threading.Lock()

        cflib.crtp.init_drivers()
        self.get_logger().info(f'Conectando a {a.uri} ...')
        self.scf = SyncCrazyflie(a.uri, cf=Crazyflie(rw_cache='/tmp/cf_cache'))
        self.scf.open_link()
        self.cf = self.scf.cf
        self.cf.param.set_value('commander.enHighLevel', '1')
        ctrl = {'pid': '1', 'mellinger': '2'}[a.controlador]
        self.cf.param.set_value('stabilizer.controller', ctrl)
        self.get_logger().info(f'Controlador a bordo: {a.controlador}')
        self.cf.param.set_value('kalman.resetEstimation', '1')
        time.sleep(0.1)
        self.cf.param.set_value('kalman.resetEstimation', '0')
        time.sleep(1.0)
        (self.cf.supervisor if hasattr(self.cf, 'supervisor') else self.cf.platform).send_arming_request(True)
        time.sleep(0.3)

        self.pub_poses = self.create_publisher(NamedPoseArray, '/poses', qos_profile_sensor_data)
        latched = QoSProfile(depth=1, reliability=ReliabilityPolicy.RELIABLE,
                             durability=DurabilityPolicy.TRANSIENT_LOCAL,
                             history=HistoryPolicy.KEEP_LAST)
        self.pub_z0 = self.create_publisher(PointStamped, f'/{a.cf}/pad_z0', latched)
        cmd_qos = QoSProfile(depth=10, reliability=ReliabilityPolicy.RELIABLE,
                             durability=DurabilityPolicy.VOLATILE, history=HistoryPolicy.KEEP_LAST)
        self.create_subscription(FullState, f'/{a.cf}/cmd_full_state', self._on_fs, cmd_qos)
        self.create_subscription(VelocityWorld, f'/{a.cf}/cmd_velocity_world', self._on_vw, cmd_qos)
        self.create_service(Trigger, '/estacion/takeoff', self._srv_takeoff)
        self.create_service(Trigger, '/estacion/land', self._srv_land)
        self.create_timer(0.02, self._director)

        lc = LogConfig(name='pose', period_in_ms=10)
        for v in ('stateEstimate.x', 'stateEstimate.y', 'stateEstimate.z', 'stateEstimate.yaw'):
            lc.add_variable(v, 'float')
        lc.data_received_cb.add_callback(self._on_log)
        self.cf.log.add_config(lc)
        lc.start()
        self.lc = lc
        self.get_logger().info(
            'Estacion falsa lista. Despegar: ros2 service call /estacion/takeoff std_srvs/srv/Trigger')

    # ------------------------------------------------------------- "mocap"
    def _on_log(self, ts, d, _):
        if not rclpy.ok():
            return
        self.p = (d['stateEstimate.x'], d['stateEstimate.y'], d['stateEstimate.z'])
        if self.z0 is None:
            self.z0 = self.p[2]
            m = PointStamped()
            m.header.stamp = self.get_clock().now().to_msg()
            m.header.frame_id = 'world'
            m.point.z = float(self.z0)
            self.pub_z0.publish(m)
            self.get_logger().info(f'pad_z0 = {self.z0:.3f}')
        yaw = math.radians(d['stateEstimate.yaw'])
        msg = NamedPoseArray()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.header.frame_id = 'world'
        for name, off in ((self.a.cf, 0.0), ('otro_cuerpo', 5.0)):
            np_ = NamedPose()
            np_.name = name
            np_.pose.position.x = float(self.p[0] + off)
            np_.pose.position.y = float(self.p[1])
            np_.pose.position.z = float(self.p[2])
            np_.pose.orientation.z = math.sin(yaw / 2)
            np_.pose.orientation.w = math.cos(yaw / 2)
            msg.poses.append(np_)
        try:
            self.pub_poses.publish(msg)
        except Exception:
            pass

    # ------------------------------------------------------------ comandos
    def _cmd_arrived(self):
        with self.lock:
            self.last_cmd = time.monotonic()
            if self.state in ('despegando', 'HOLD', 'piso', 'aterrizando'):
                if self.state != 'cliente':
                    self.get_logger().info(f'Llegan setpoints del cliente (estado {self.state})')
                self._set('cliente')

    def _on_fs(self, m):
        self._cmd_arrived()
        p, v, a, q = m.pose.position, m.twist.linear, m.acc, m.pose.orientation
        self.cf.commander.send_full_state_setpoint(
            [p.x, p.y, p.z], [v.x, v.y, v.z], [a.x, a.y, a.z], [q.x, q.y, q.z, q.w],
            m.twist.angular.x, m.twist.angular.y, m.twist.angular.z)

    def _on_vw(self, m):
        self._cmd_arrived()
        self.cf.commander.send_velocity_world_setpoint(
            m.vel.x, m.vel.y, m.vel.z, math.degrees(m.yaw_rate))

    # ---------------------------------------------------- flight_director
    def _set(self, s):
        if s != self.state:
            self.get_logger().info(f'estacion: {self.state} -> {s}')
        self.state, self.t_state = s, time.monotonic()

    def _land(self, why):
        self.get_logger().warn(f'{why}: la estacion aterriza el CF')
        T = max(2.0, 2.0 * ((self.p[2] - self.z0) if self.p else 1.0))
        self.cf.commander.send_notify_setpoint_stop()
        self.cf.high_level_commander.land(self.z0, T)
        self._t_land = T
        self._set('aterrizando')

    def _director(self):
        now = time.monotonic()
        with self.lock:
            s, dt = self.state, now - self.t_state
            if s == 'despegando' and dt > self._t_takeoff:
                self._set('HOLD')
            elif s == 'HOLD' and dt > self.a.hold_sin_cliente:
                self._land(f'D3.4: {self.a.hold_sin_cliente:.0f} s en HOLD sin cliente')
            elif s == 'cliente' and now - self.last_cmd > GAP:
                self._land(f'Hueco de {now - self.last_cmd:.2f} s en los setpoints')
            elif s == 'aterrizando' and dt > self._t_land + 0.5:
                self.cf.high_level_commander.stop()
                self._set('piso')

    def _srv_takeoff(self, req, res):
        with self.lock:
            if self.state != 'piso':
                res.success, res.message = False, f'estado {self.state}'
                return res
            self._t_takeoff = max(2.0, self.a.height / 0.25)
            self.cf.high_level_commander.takeoff(self.z0 + self.a.height, self._t_takeoff)
            self._set('despegando')
        res.success, res.message = True, f'despegando a z0 + {self.a.height} m'
        return res

    def _srv_land(self, req, res):
        with self.lock:
            self._land('cfgs land')
        res.success, res.message = True, 'aterrizando'
        return res

    def close(self):
        try:
            if self.p and self.z0 is not None and self.p[2] - self.z0 > 0.1:
                self.cf.commander.send_notify_setpoint_stop()
                self.cf.high_level_commander.land(self.z0, 3.0)
                print('[estacion_falsa] aterrizando antes de cerrar', flush=True)
                time.sleep(0.3)
            self.lc.stop()
        finally:
            self.scf.close_link()


def main():
    port = int(os.environ.get('CRAZYSIM_PORT', '19950')) - 100
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument('--uri', default=f'udp://127.0.0.1:{port}')
    ap.add_argument('--cf', default='cf1')
    ap.add_argument('--height', type=float, default=0.5, help='altura de cfgs takeoff sobre pad_z0')
    ap.add_argument('--hold-sin-cliente', type=float, default=20.0,
                    help='segundos en HOLD sin cliente antes de aterrizar (D3.4; real: preguntar)')
    ap.add_argument('--controlador', choices=('pid', 'mellinger'), default='pid',
                    help='controlador a bordo. OJO: Mellinger NO esta ajustado para el modelo '
                         'de CrazySim (cf2x_T350): en hover queda ~8 cm corrido; sirve solo PID')
    a = ap.parse_args()
    rclpy.init()
    node = EstacionFalsa(a)
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        try:
            node.close()
            node.destroy_node()
        except BaseException:
            pass
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
