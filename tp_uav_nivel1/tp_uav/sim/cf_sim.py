"""
cf_sim.py -- Crazyflie simulado "en lazo cerrado".

NO simulamos motores ni actitud en detalle: simulamos lo que nosotros vemos
desde afuera cuando le mandamos comandos al CF, que ya tiene sus controladores
a bordo. Es el mismo nivel de abstraccion que la Python API.

Estado: posicion p, velocidad v, aceleracion "real" a_act.

  a_des = segun el modo del CF:
     velocity : (v_sp - v) / tau_v                              (lazo de velocidad a bordo)
     position : wn^2 (p_sp - p) - 2 zeta wn v                   (lazo de posicion a bordo)
     hl       : a_r + wn^2 (p_r - p) + 2 zeta wn (v_r - v)      (high-level commander)
     drift    : 0                                               (perdio setpoints, se nivela)
  |a_des| <= a_max
  a_act' = (a_des - a_act) / tau_att        (la actitud tarda en inclinarse)
  v' = a_act + a_viento + a_falla
  p' = v

Viento: ruido Ornstein-Uhlenbeck (aceleracion) + media constante.
Watchdog: sin setpoints de bajo nivel por mas de setpoint_timeout -> drift;
          por mas de shutdown_timeout -> se apagan motores (cae).
Todos los numeros son "razonables", NO identificados de un CF real.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from uav_nav.cf_interface import CrazyflieInterface
from uav_nav.planner import make_trajectory


@dataclass
class CFSimParams:
    tau_v: float = 0.25
    pos_wn: float = 3.0
    pos_zeta: float = 0.9
    a_max: float = 4.0
    tau_att: float = 0.05
    setpoint_timeout: float = 0.5
    shutdown_timeout: float = 2.0
    wind_mean: list = field(default_factory=lambda: [0.0, 0.0, 0.0])
    wind_std: float = 0.05
    wind_tau: float = 1.0
    ground_z: float = 0.0


class CFPlant:
    def __init__(self, p0, sp: CFSimParams, rng):
        self.sp, self.rng = sp, rng
        self.p = np.asarray(p0, float).copy()
        self.v = np.zeros(3)
        self.a_act = np.zeros(3)
        self.a_wind = np.zeros(3)
        self.mode = "ground"          # ground | velocity | position | hl | drift | falling
        self.sp_val = np.zeros(3)
        self.last_sp_t = -np.inf
        self.hl_traj = None
        self.hl_is_landing = False
        self.extra_accel = np.zeros(3)  # fallas tipo rafaga
        self.crashed = False

    # --- entradas ----------------------------------------------------------
    def set_lowlevel(self, t, mode, val):
        if self.mode == "falling":
            return
        self.mode, self.sp_val, self.last_sp_t = mode, np.asarray(val, float), t

    def start_hl(self, t, target, duration, landing):
        if self.mode in ("falling",):
            return
        self.hl_traj = make_trajectory([self.p.copy(), np.asarray(target, float)], t,
                                       1e9, 1e9, duration)
        self.hl_is_landing = landing
        self.mode = "hl"

    def motors_off(self):
        if self.p[2] > self.sp.ground_z + 0.05 and self.mode != "ground":
            self.mode = "falling"
        else:
            self.mode = "ground"

    # --- dinamica ------------------------------------------------------------
    def step(self, t, dt):
        sp = self.sp
        wn, z = sp.pos_wn, sp.pos_zeta

        if self.mode in ("velocity", "position") and t - self.last_sp_t > sp.setpoint_timeout:
            self.mode = "drift"
        if self.mode == "drift" and t - self.last_sp_t > sp.shutdown_timeout:
            self.motors_off()

        if self.mode == "ground":
            self.v[:] = 0.0
            self.a_act[:] = 0.0
            return

        if self.mode == "velocity":
            a_des = (self.sp_val - self.v) / sp.tau_v
        elif self.mode == "position":
            a_des = wn**2 * (self.sp_val - self.p) - 2 * z * wn * self.v
        elif self.mode == "hl":
            pr, vr, ar = self.hl_traj.sample(t)
            a_des = ar + wn**2 * (pr - self.p) + 2 * z * wn * (vr - self.v)
            if self.hl_is_landing and t > self.hl_traj.t_end and self.p[2] < sp.ground_z + 0.02:
                self.mode = "ground"
                return
        elif self.mode == "drift":
            a_des = np.zeros(3)
        else:  # falling: sin empuje
            a_des = np.array([0.0, 0.0, -9.81])

        n = np.linalg.norm(a_des)
        if self.mode != "falling" and n > sp.a_max:
            a_des *= sp.a_max / n
        if self.mode == "falling":
            self.a_act = a_des
        else:
            self.a_act += dt / sp.tau_att * (a_des - self.a_act)

        # viento (OU) -- solo en el aire
        k = dt / sp.wind_tau
        self.a_wind += -k * self.a_wind + sp.wind_std * np.sqrt(2 * k) * self.rng.standard_normal(3)
        a = self.a_act + self.a_wind + np.asarray(sp.wind_mean) + self.extra_accel

        self.v += a * dt
        self.p += self.v * dt

        if self.p[2] <= sp.ground_z:          # contacto con el piso
            if self.mode == "falling" and self.v[2] < -0.5:
                self.crashed = True
            self.p[2] = sp.ground_z
            if self.v[2] < 0:
                self.v[:] = 0.0
            if self.mode == "falling":
                self.mode = "ground"


class SimCrazyflie(CrazyflieInterface):
    """Implementa la interfaz que usa la mision, sobre la planta simulada."""

    def __init__(self, plant: CFPlant, clock):
        self.plant, self.clock = plant, clock   # clock() -> tiempo de simulacion
        self.link_ok = True                      # para simular perdida de radio
        self.log: list[tuple[float, str]] = []

    def _deliver(self) -> bool:
        return self.link_ok

    def send_velocity_world(self, v, yaw_rate=0.0):
        if self._deliver():
            self.plant.set_lowlevel(self.clock(), "velocity", v)

    def send_position(self, p, yaw=0.0):
        if self._deliver():
            self.plant.set_lowlevel(self.clock(), "position", p)

    def takeoff(self, height, duration):
        if self._deliver():
            tgt = self.plant.p.copy()
            tgt[2] = height
            self.plant.start_hl(self.clock(), tgt, duration, landing=False)

    def land(self, height, duration):
        if self._deliver():
            tgt = self.plant.p.copy()
            tgt[2] = height
            self.plant.start_hl(self.clock(), tgt, duration, landing=True)

    def go_to(self, p, duration):
        if self._deliver():
            self.plant.start_hl(self.clock(), p, duration, landing=False)

    def stop(self):
        if self._deliver():
            self.plant.motors_off()

    def emergency_land(self, speed):
        self.log.append((self.clock(), "emergency_land"))
        if not self._deliver():
            return
        h = self.plant.p[2] - self.plant.sp.ground_z
        tgt = self.plant.p.copy()
        tgt[2] = self.plant.sp.ground_z
        # quintico: v_pico = 1.875 h / T  -> T para que el pico sea `speed`
        T = max(1.875 * h / max(speed, 1e-3), 0.5)
        self.plant.start_hl(self.clock(), tgt, T, landing=True)
