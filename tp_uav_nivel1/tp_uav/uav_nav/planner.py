"""
planner.py -- Generador de trayectorias.

Dos pasos separados:

1) CAMINO (geometria): una lista de waypoints unidos por SEGMENTOS RECTOS.
   - Mismo sector:      start -> goal
   - Distinto sector:   start -> A -> B -> goal
         A = t_v + s_start * d_a * n     (punto de aproximacion, lado de partida)
         B = t_v - s_start * d_a * n     (punto de salida, lado de llegada)
         d_a = D_P + window_approach_extra
     El tramo A -> B va sobre el eje de la ventana (rho = 0).

   Por que alcanza con chequear los waypoints: cada restriccion "fuera de la
   ventana" es un conjunto CONVEXO (caja del ENTORNO, semiespacio z >= z_min,
   semiespacio n.(p - t_v) >= D_P del lado correspondiente). Si los dos
   extremos de un segmento estan en un convexo, todo el segmento tambien.

2) TEMPORIZACION: cada segmento se recorre con un perfil quintico
   rest-to-rest  s(tau) = 10 tau^3 - 15 tau^4 + 6 tau^5,  tau = t/T
   que arranca y termina con velocidad y aceleracion nulas, y NO se sale de la
   recta (la forma del camino queda intacta). Picos:
       v_pico = 15/8 * L/T          a_pico = 10/sqrt(3) * L/T^2
   => T = max( 15 L / (8 v_max),  sqrt(10 L / (sqrt(3) a_max)),  T_min )
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from .geometry import Arena, WallWindow

_C_V = 15.0 / 8.0
_C_A = 10.0 / np.sqrt(3.0)


class PlanningError(Exception):
    """El pedido no se puede planificar respetando las restricciones."""


# ==========================================================================
#  1) Camino
# ==========================================================================
def check_cruise_point(p, name: str, geom: WallWindow, arena: Arena, P) -> list[str]:
    """Problemas de un punto de crucero (fuera de la ventana). Lista vacia = OK."""
    probs = []
    p = np.asarray(p, dtype=float)
    if not arena.contains(p, P.arena.plan_margin):
        probs.append(f"{name} {np.round(p, 3)} fuera del ENTORNO (margen {P.arena.plan_margin} m)")
    if p[2] < P.mission.min_flight_height - 1e-9:
        probs.append(f"{name} z={p[2]:.2f} m < altura minima {P.mission.min_flight_height} m")
    if abs(geom.signed_distance(p)) < P.wall.clearance - 1e-9:
        probs.append(f"{name} a {abs(geom.signed_distance(p)):.2f} m de la PARED (< D_P={P.wall.clearance} m)")
    return probs


def plan_waypoints(start, goal, geom: WallWindow, arena: Arena, P):
    """
    Devuelve (waypoints, info). Levanta PlanningError si el pedido no es valido.
    start y goal son puntos de crucero (ya a altura de vuelo).
    """
    start = np.asarray(start, dtype=float)
    goal = np.asarray(goal, dtype=float)

    probs = check_cruise_point(start, "Inicio", geom, arena, P) + \
        check_cruise_point(goal, "Objetivo", geom, arena, P)
    if probs:
        raise PlanningError("; ".join(probs))

    s0, s1 = geom.side(start), geom.side(goal)
    if s0 == s1:
        return [start, goal], {"crosses_window": False}

    # La ventana tiene que ser "pasable" por el dron
    slack = geom.radius - P.drone.radius
    if slack < P.planner.window_min_margin:
        raise PlanningError(
            f"La ventana (r_v={geom.radius}) no deja margen para el dron "
            f"(radio {P.drone.radius}); holgura {slack:.3f} < {P.planner.window_min_margin}")

    d_a = P.wall.clearance + P.planner.window_approach_extra
    A = geom.t + s0 * d_a * geom.n
    B = geom.t - s0 * d_a * geom.n
    probs = check_cruise_point(A, "Aproximacion A", geom, arena, P) + \
        check_cruise_point(B, "Salida B", geom, arena, P)
    if probs:
        raise PlanningError("No se puede cruzar la ventana: " + "; ".join(probs))
    return [start, A, B, goal], {"crosses_window": True, "A": A, "B": B}


def validate_polyline(wps, geom: WallWindow, arena: Arena, P, n_samples: int = 50):
    """
    Chequeo "de fuerza bruta" del camino muestreando cada segmento. Sirve como
    test independiente del argumento de convexidad. Devuelve lista de problemas.
    """
    probs = []
    for i in range(len(wps) - 1):
        for s in np.linspace(0.0, 1.0, n_samples):
            p = (1 - s) * wps[i] + s * wps[i + 1]
            if not arena.contains(p, P.arena.plan_margin - 1e-9):
                probs.append(f"seg {i} s={s:.2f}: fuera del ENTORNO")
            if p[2] < P.mission.min_flight_height - 1e-9:
                probs.append(f"seg {i} s={s:.2f}: debajo de la altura minima")
            if geom.collides(p, P.drone.radius):
                probs.append(f"seg {i} s={s:.2f}: COLISION con la PARED")
            elif not geom.respects_clearance(p, P.wall.clearance - 1e-9, P.drone.radius):
                probs.append(f"seg {i} s={s:.2f}: a menos de D_P de la PARED fuera de la ventana")
        if probs:
            break
    return probs


# ==========================================================================
#  2) Temporizacion
# ==========================================================================
def segment_duration(L: float, v_max: float, a_max: float, T_min: float) -> float:
    if L < 1e-9:
        return T_min
    return max(_C_V * L / v_max, np.sqrt(_C_A * L / a_max), T_min)


@dataclass
class QuinticSegment:
    p0: np.ndarray
    p1: np.ndarray
    t0: float
    T: float

    def sample(self, t: float):
        tau = np.clip((t - self.t0) / self.T, 0.0, 1.0)
        s = 10 * tau**3 - 15 * tau**4 + 6 * tau**5
        ds = (30 * tau**2 - 60 * tau**3 + 30 * tau**4) / self.T
        dds = (60 * tau - 180 * tau**2 + 120 * tau**3) / self.T**2
        if (t - self.t0) < 0 or (t - self.t0) > self.T:   # fuera del tramo: quieto
            ds, dds = 0.0, 0.0
        d = self.p1 - self.p0
        return self.p0 + s * d, ds * d, dds * d


@dataclass
class Trajectory:
    """Concatenacion de segmentos quinticos. sample(t) -> (p, v, a)."""
    segments: list = field(default_factory=list)
    label: str = ""

    @property
    def t_start(self) -> float:
        return self.segments[0].t0

    @property
    def t_end(self) -> float:
        s = self.segments[-1]
        return s.t0 + s.T

    @property
    def end_point(self) -> np.ndarray:
        return self.segments[-1].p1.copy()

    def sample(self, t: float):
        for seg in self.segments:
            if t <= seg.t0 + seg.T:
                return seg.sample(t)
        return self.segments[-1].sample(t)

    def waypoints(self):
        return [self.segments[0].p0] + [s.p1 for s in self.segments]


def make_trajectory(wps, t0: float, v_max: float, a_max: float, T_min: float,
                    label: str = "") -> Trajectory:
    segs, t = [], t0
    for p0, p1 in zip(wps[:-1], wps[1:]):
        p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
        T = segment_duration(float(np.linalg.norm(p1 - p0)), v_max, a_max, T_min)
        segs.append(QuinticSegment(p0, p1, t, T))
        t += T
    return Trajectory(segs, label)


@dataclass
class HoldReference:
    """Referencia constante (mantener posicion)."""
    p: np.ndarray

    def sample(self, t: float):
        return self.p.copy(), np.zeros(3), np.zeros(3)


# ==========================================================================
#  Planificador de la mision completa (fachada)
# ==========================================================================
class MissionPlanner:
    """Arma las trayectorias de cada etapa a partir de ORIGEN, OBJETIVO y la pared."""

    def __init__(self, P, geom: WallWindow, arena: Arena):
        self.P, self.geom, self.arena = P, geom, arena

    def hover_point(self, origin) -> np.ndarray:
        """
        Punto a takeoff_height sobre ORIGEN. Si el ORIGEN medido queda apenas por
        debajo de z=0 (ruido del mocap) el punto quedaria a 0.499 m y violaria la
        altura minima: por eso se toma max(z_origen + h, z_min).
        """
        p = np.asarray(origin, float) + np.array([0.0, 0.0, self.P.mission.takeoff_height])
        p[2] = max(p[2], self.P.mission.min_flight_height)
        return p

    def takeoff(self, origin, t0: float) -> Trajectory:
        pp = self.P.planner
        return make_trajectory([np.asarray(origin, float), self.hover_point(origin)], t0,
                               pp.v_max_vertical, pp.a_max, pp.min_segment_time, "despegue")

    def land(self, origin, t0: float) -> Trajectory:
        pp = self.P.planner
        ground = np.asarray(origin, float).copy()
        return make_trajectory([self.hover_point(origin), ground], t0,
                               pp.v_max_vertical, pp.a_max, pp.min_segment_time, "aterrizaje")

    def cruise(self, start, goal, t0: float, label: str):
        wps, info = plan_waypoints(start, goal, self.geom, self.arena, self.P)
        pp = self.P.planner
        return make_trajectory(wps, t0, pp.v_max, pp.a_max, pp.min_segment_time, label), info
