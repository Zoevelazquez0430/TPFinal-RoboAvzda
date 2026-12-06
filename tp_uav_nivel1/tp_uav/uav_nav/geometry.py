"""
geometry.py -- ENTORNO, PARED y VENTANA.

Convenciones
------------
* Cuaternion de ROS: [x, y, z, w] (escalar AL FINAL, como geometry_msgs/Pose).
  Ojo: el TP de SO(3) usaba escalar primero.
* T_v = [R_v t_v; 0 1]. t_v = centro de la VENTANA.
  n = columna `normal_axis` de R_v = normal unitaria al plano de la PARED.
* Distancia con signo al plano:   d(p) = n . (p - t_v)
  Sector de p:                     sign(d(p))  (+1 o -1)
  Distancia al eje de la ventana:  rho(p) = || (p - t_v) - d(p) n ||
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

_AXIS = {"x": 0, "y": 1, "z": 2}


def R_from_quat_xyzw(q) -> np.ndarray:
    """Matriz de rotacion a partir de un cuaternion [x, y, z, w] (se normaliza)."""
    x, y, z, w = np.asarray(q, dtype=float) / np.linalg.norm(q)
    return np.array([
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w),     2 * (x * z + y * w)],
        [2 * (x * y + z * w),     1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
        [2 * (x * z - y * w),     2 * (y * z + x * w),     1 - 2 * (x * x + y * y)],
    ])


def quat_xyzw_from_yaw(yaw: float) -> np.ndarray:
    """Cuaternion de una rotacion pura alrededor de z (util para escenarios)."""
    return np.array([0.0, 0.0, np.sin(yaw / 2), np.cos(yaw / 2)])


# --------------------------------------------------------------------------
@dataclass
class Arena:
    lo: np.ndarray
    hi: np.ndarray

    @classmethod
    def from_params(cls, ap) -> "Arena":
        lo = np.array([ap.x_lim[0], ap.y_lim[0], ap.z_lim[0]], dtype=float)
        hi = np.array([ap.x_lim[1], ap.y_lim[1], ap.z_lim[1]], dtype=float)
        return cls(lo, hi)

    def contains(self, p, margin: float = 0.0) -> bool:
        """True si p esta dentro de la caja achicada `margin` (margin<0 la agranda)."""
        p = np.asarray(p, dtype=float)
        return bool(np.all(p >= self.lo + margin) and np.all(p <= self.hi - margin))


# --------------------------------------------------------------------------
class WallWindow:
    """PARED infinita (divide el ENTORNO en dos) con una VENTANA cilindrica."""

    def __init__(self, t_v, R_v, thickness: float, window_radius: float,
                 normal_axis: str = "x"):
        self.t = np.asarray(t_v, dtype=float).reshape(3)
        self.R = np.asarray(R_v, dtype=float).reshape(3, 3)
        self.n = self.R[:, _AXIS[normal_axis]].copy()
        self.n /= np.linalg.norm(self.n)
        self.thickness = float(thickness)
        self.radius = float(window_radius)

    @classmethod
    def from_pose(cls, position, quat_xyzw, wp) -> "WallWindow":
        """Construye desde una PoseStamped (posicion + cuaternion) y WallParams."""
        return cls(position, R_from_quat_xyzw(quat_xyzw), wp.thickness,
                   wp.window_radius, wp.normal_axis)

    # --- consultas basicas ------------------------------------------------
    def signed_distance(self, p) -> float:
        return float(self.n @ (np.asarray(p, dtype=float) - self.t))

    def side(self, p) -> int:
        """Sector: +1 del lado hacia donde apunta n, -1 del otro."""
        return 1 if self.signed_distance(p) >= 0.0 else -1

    def radial_distance(self, p) -> float:
        r = np.asarray(p, dtype=float) - self.t
        return float(np.linalg.norm(r - (self.n @ r) * self.n))

    # --- predicados de seguridad -----------------------------------------
    def inside_window_tube(self, p, body_radius: float) -> bool:
        """La esfera de radio body_radius cabe entera dentro del cilindro de la ventana."""
        return self.radial_distance(p) + body_radius <= self.radius

    def collides(self, p, body_radius: float) -> bool:
        """
        Colision esfera-pared (aproximacion conservadora):
        la esfera toca la losa de espesor Delta_P y NO cabe dentro de la ventana.
        """
        touches_slab = abs(self.signed_distance(p)) < 0.5 * self.thickness + body_radius
        return touches_slab and not self.inside_window_tube(p, body_radius)

    def respects_clearance(self, p, clearance: float, body_radius: float) -> bool:
        """|d| >= D_P, salvo que este pasando por la ventana."""
        if abs(self.signed_distance(p)) >= clearance:
            return True
        return self.inside_window_tube(p, body_radius)

    # --- util para graficar -----------------------------------------------
    def plane_basis(self):
        """Dos vectores unitarios u, w que generan el plano de la pared."""
        a = np.array([0.0, 0.0, 1.0]) if abs(self.n[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
        u = np.cross(a, self.n)
        u /= np.linalg.norm(u)
        w = np.cross(self.n, u)
        return u, w
