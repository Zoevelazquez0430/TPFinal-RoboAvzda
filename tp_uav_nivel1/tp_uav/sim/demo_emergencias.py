"""
demo_emergencias.py -- Provoca cada PARADA DE EMERGENCIA (consigna 3.2) en
CrazySim, en el momento justo, y muestra que motivo reporta la mision.

Requiere corriendo:  bash sim/crazysim.sh   y   ros2 launch uav_nav_ros crazysim_mission.launch.py
Uso, desde tp_uav/ con ROS y el venv:

    python -m sim.demo_emergencias pose           # sin pose 0.5 s en pleno vuelo      -> POSE_TIMEOUT
    python -m sim.demo_emergencias pose_ventana   # sin pose cruzando la ventana       -> POSE_TIMEOUT + escape
    python -m sim.demo_emergencias limites        # empujon en el OBJETIVO hacia afuera -> OUT_OF_BOUNDS
    python -m sim.demo_emergencias pared          # empujon lateral al entrar a la ventana -> WALL_COLLISION
    python -m sim.demo_emergencias seguimiento    # empujon en el primer tramo         -> TRACKING_ERROR

Como lo hace (lo mismo que los escenarios E1..E5 del simulador propio):
  * perdida de pose: /cf_driver publish_pose = false durante un rato.
  * rafaga: /cf_driver push_velocity = [vx, vy, vz], que se suma a cada cmd_vel.
  * En "limites" y "pared" desactiva el error de seguimiento (mecanismo extra),
    porque si no salta ese primero y no se llega a ver la emergencia pedida.
Al terminar (o con Ctrl+C) deja todo como estaba. La mision arranca con el
OBJETIVO que tenga /mission_node goal.
"""

from __future__ import annotations

import argparse
import sys
import time

import numpy as np
import rclpy
from geometry_msgs.msg import PoseStamped
from rcl_interfaces.srv import SetParameters
from rclpy.parameter import Parameter
from std_msgs.msg import String
from std_srvs.srv import Trigger

from uav_nav.geometry import Arena, WallWindow
from uav_nav.params import load_params
from sim.mujoco_scene import DEFAULT_PARAMS

CASES = {
    'pose': dict(expect='POSE_TIMEOUT', tracking=None, trigger='lejos', action='pose', dur=0.5,
                 desc='Se corta la pose 0.5 s en el primer tramo, lejos de la pared'),
    'pose_ventana': dict(expect='POSE_TIMEOUT', tracking=None, trigger='ventana', action='pose',
                         dur=1.5, desc='Se corta la pose justo dentro de la VENTANA: primero se '
                                       'aleja de la pared por la normal y despues aterriza'),
    'limites': dict(expect='OUT_OF_BOUNDS', tracking=0.0, trigger='objetivo', action='push_out',
                    dur=8.0, desc='Rafaga hacia el borde mas cercano mientras espera en el OBJETIVO'),
    'pared': dict(expect='WALL_COLLISION', tracking=0.0, trigger='aproximacion', action='push_lateral',
                  dur=3.0, desc='Rafaga lateral justo al entrar a la VENTANA: toca el borde de la PARED'),
    'seguimiento': dict(expect='TRACKING_ERROR', tracking='default', trigger='lejos',
                        action='push_lateral', dur=2.0,
                        desc='Rafaga lateral en el primer tramo: se aleja de la referencia'),
}
PUSH = 1.5   # [m/s] mas que follower.v_cmd_max (0.8): el seguidor no la puede compensar


class Demo:
    def __init__(self, node, a):
        self.n, self.a = node, a
        self.P = load_params(a.params)
        self.arena = Arena.from_params(self.P.arena)
        self.state, self.p, self.geom = None, None, None
        node.create_subscription(String, a.state_topic, self._on_state, 10)
        node.create_subscription(PoseStamped, a.pose_topic, self._on_pose, 10)
        node.create_subscription(PoseStamped, a.wall_topic, self._on_wall, 10)
        self.drv = node.create_client(SetParameters, f'{a.driver}/set_parameters')
        self.mis = node.create_client(SetParameters, f'{a.mission}/set_parameters')
        self.start = node.create_client(Trigger, a.start_srv)
        self.t0 = time.monotonic()
        self.events = []

    # ----------------------------------------------------------------- io
    def _on_state(self, msg):
        self.state = msg.data
        self.log(f'estado -> {msg.data}')

    def _on_pose(self, msg):
        q = msg.pose.position
        self.p = np.array([q.x, q.y, q.z])

    def _on_wall(self, msg):
        q, o = msg.pose.position, msg.pose.orientation
        self.geom = WallWindow.from_pose([q.x, q.y, q.z], [o.x, o.y, o.z, o.w], self.P.wall)

    def log(self, s):
        where = '' if self.p is None else f'  p=({self.p[0]:+.2f}, {self.p[1]:+.2f}, {self.p[2]:.2f})'
        print(f'[{time.monotonic() - self.t0:6.2f} s] {s}{where}', flush=True)

    def spin(self, sec):
        end = time.monotonic() + sec
        while time.monotonic() < end:
            rclpy.spin_once(self.n, timeout_sec=0.01)

    def call(self, client, req, what, timeout=5.0):
        if not client.wait_for_service(timeout_sec=timeout):
            sys.exit(f'No encuentro {client.srv_name}: esta corriendo el launch? ({what})')
        fut = client.call_async(req)
        end = time.monotonic() + timeout
        while not fut.done() and time.monotonic() < end:
            rclpy.spin_once(self.n, timeout_sec=0.01)
        return fut.result()

    def set_param(self, client, name, value):
        req = SetParameters.Request()
        req.parameters = [Parameter(name, value=value).to_parameter_msg()]
        r = self.call(client, req, f'{name}={value}')
        ok = r is not None and r.results and r.results[0].successful
        if not ok:
            self.log(f'OJO: no pude setear {name}={value}: {r.results[0].reason if r else "timeout"}')
        return ok

    # ------------------------------------------------------------ helpers
    def phase(self):
        return (self.state or '').split(':')[0]

    def push(self, v):
        self.set_param(self.drv, 'push_velocity', [float(x) for x in v])

    def restore(self):
        self.set_param(self.drv, 'push_velocity', [0.0, 0.0, 0.0])
        self.set_param(self.drv, 'publish_pose', True)
        self.set_param(self.mis, 'max_tracking_error', float(self.P.safety.max_tracking_error))

    def triggered(self, kind):
        if self.p is None or self.geom is None or self.phase() != 'TO_GOAL' and kind != 'objetivo':
            return False
        d = abs(self.geom.signed_distance(self.p))
        DP = self.P.wall.clearance
        if kind == 'lejos':
            return d > DP + 0.25 and self._in_phase_for(1.0)
        if kind == 'ventana':
            return d < 0.10
        if kind == 'aproximacion':
            return d < DP
        if kind == 'objetivo':
            return self.phase() == 'HOVER_GOAL' and self._in_phase_for(0.3)
        return False

    def _in_phase_for(self, sec):
        if self._phase_seen != self.phase():
            self._phase_seen, self._phase_t = self.phase(), time.monotonic()
        return time.monotonic() - self._phase_t >= sec

    def push_vector(self, action):
        if action == 'push_lateral':
            u, _ = self.geom.plane_basis()                 # horizontal, en el plano de la pared
            return PUSH * u
        # push_out: hacia el borde del ENTORNO mas cercano en XY
        lo, hi = self.arena.lo, self.arena.hi
        gaps = [(self.p[0] - lo[0], [-1, 0, 0]), (hi[0] - self.p[0], [1, 0, 0]),
                (self.p[1] - lo[1], [0, -1, 0]), (hi[1] - self.p[1], [0, 1, 0])]
        return PUSH * np.array(min(gaps)[1], float)

    # --------------------------------------------------------------- demo
    def run(self, name):
        c = CASES[name]
        print(f'\n=== DEMO {name}: {c["desc"]}\n    se espera: {c["expect"]}\n', flush=True)
        self._phase_seen, self._phase_t = None, time.monotonic()
        self.spin(1.0)
        if self.p is None or self.geom is None:
            sys.exit('No llega la pose del CF o la de la pared. Esta corriendo todo?')

        if c['tracking'] == 'default':
            tr = float(self.P.safety.max_tracking_error) or 0.4
            self.set_param(self.mis, 'max_tracking_error', tr)
        elif c['tracking'] is not None:
            self.set_param(self.mis, 'max_tracking_error', float(c['tracking']))

        r = self.call(self.start, Trigger.Request(), '/mission/start')
        self.log(f'/mission/start -> {r.message if r else "sin respuesta"}')
        if not r or not r.success:
            return False

        t_end = time.monotonic() + 90.0
        fired = False
        while time.monotonic() < t_end:
            self.spin(0.02)
            if self.phase() in ('EMERGENCY', 'DONE', 'ABORTED'):
                break
            if not fired and self.triggered(c['trigger']):
                fired = True
                if c['action'] == 'pose':
                    self.log(f'>>> FALLA: corto la pose {c["dur"]} s')
                    self.set_param(self.drv, 'publish_pose', False)
                    self.spin(c['dur'])
                    self.set_param(self.drv, 'publish_pose', True)
                    self.log('>>> vuelve la pose')
                else:
                    v = self.push_vector(c['action'])
                    self.log(f'>>> FALLA: rafaga {np.round(v, 2)} m/s (hasta la emergencia, max {c["dur"]} s)')
                    self.push(v)
                    end = time.monotonic() + c['dur']
                    while time.monotonic() < end and self.phase() != 'EMERGENCY':
                        self.spin(0.02)
                    self.push([0.0, 0.0, 0.0])
                    self.log('>>> fin de la rafaga')

        # que termine de aterrizar
        self.spin(6.0)
        got = (self.state or '')
        ok = c['expect'] in got
        print(f'\n=== RESULTADO: estado final "{got}"  ->  '
              + ('OK, salto la emergencia esperada' if ok else f'NO es la esperada ({c["expect"]})'),
              flush=True)
        if name == 'pared':
            print('    (si el CF quedo dado vuelta contra la pared: reiniciar CrazySim y el launch)')
        return ok


def main():
    ap = argparse.ArgumentParser(description='Demos de parada de emergencia en CrazySim')
    ap.add_argument('caso', choices=list(CASES))
    ap.add_argument('--params', default=str(DEFAULT_PARAMS))
    ap.add_argument('--pose-topic', default='/cf1/pose')
    ap.add_argument('--wall-topic', default='/wall/pose')
    ap.add_argument('--state-topic', default='/mission/state')
    ap.add_argument('--start-srv', default='/mission/start')
    ap.add_argument('--driver', default='/cf_driver')
    ap.add_argument('--mission', default='/mission_node')
    a = ap.parse_args()

    rclpy.init()
    node = rclpy.create_node('demo_emergencias')
    demo = Demo(node, a)
    ok = False
    try:
        ok = demo.run(a.caso)
    except KeyboardInterrupt:
        print('\nCortado con Ctrl+C')
    finally:
        demo.restore()
        node.destroy_node()
        rclpy.shutdown()
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
