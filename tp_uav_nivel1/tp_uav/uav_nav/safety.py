"""
safety.py -- Mecanismos de seguridad (parada de emergencia, consigna 3.2).

Chequeos sobre la POSE MEDIDA (lo que el sistema realmente ve):
  1. WALL_COLLISION      la esfera del CF toca la PARED fuera de la VENTANA
  2. OUT_OF_BOUNDS       el CF sale del ENTORNO (+ tolerancia por ruido)
  3. POSE_TIMEOUT        no llega pose hace mas de pose_timeout (0.2 s)
  4. DRONES_TOO_CLOSE    distancia entre CF < 0.15 m (Nivel 2/3)
  Extra:
  5. TRACKING_ERROR      |p_ref - p| > max_tracking_error (algo anda mal)

Esta escrito para N drones desde ya: recibe un dict nombre -> (stamp, p).
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations

import numpy as np

from .geometry import Arena, WallWindow


@dataclass
class SafetyEvent:
    code: str
    drone: str
    message: str

    def __str__(self) -> str:
        return f"[EMERGENCIA:{self.code}] {self.drone}: {self.message}"


class SafetyMonitor:
    def __init__(self, P, arena: Arena, geom: WallWindow | None):
        self.P, self.arena, self.geom = P, arena, geom

    def check(self, t: float, poses: dict, refs: dict | None = None) -> list[SafetyEvent]:
        sp, r = self.P.safety, self.P.drone.radius
        ev: list[SafetyEvent] = []
        for name, (stamp, p) in poses.items():
            age = t - stamp
            if age > sp.pose_timeout:
                ev.append(SafetyEvent("POSE_TIMEOUT", name,
                                      f"sin pose hace {age:.3f} s (> {sp.pose_timeout} s)"))
            if not self.arena.contains(p, -sp.bounds_tolerance):
                ev.append(SafetyEvent("OUT_OF_BOUNDS", name,
                                      f"posicion {np.round(p, 3)} fuera del ENTORNO"))
            if self.geom is not None and self.geom.collides(p, r):
                ev.append(SafetyEvent(
                    "WALL_COLLISION", name,
                    f"choca la PARED: d={self.geom.signed_distance(p):+.3f} m, "
                    f"rho={self.geom.radial_distance(p):.3f} m"))
            if refs and sp.max_tracking_error > 0 and name in refs and refs[name] is not None:
                err = float(np.linalg.norm(np.asarray(refs[name]) - p))
                if err > sp.max_tracking_error:
                    ev.append(SafetyEvent("TRACKING_ERROR", name,
                                          f"error de seguimiento {err:.3f} m"))
        for (a, (_, pa)), (b, (_, pb)) in combinations(poses.items(), 2):
            d = float(np.linalg.norm(pa - pb))
            if d < sp.min_inter_drone_distance:
                ev.append(SafetyEvent("DRONES_TOO_CLOSE", f"{a}-{b}", f"distancia {d:.3f} m"))
        return ev
