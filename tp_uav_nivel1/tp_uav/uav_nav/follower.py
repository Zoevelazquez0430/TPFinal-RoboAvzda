"""
follower.py -- Seguidor de trayectorias.

Recibe una referencia (p_ref, v_ref) que se muestrea en t y la pose medida p,
y decide QUE comando mandarle al CF.

Modo "velocity" (default): lazo externo nuestro, cerrado con el mocap
    v_cmd = v_ref + tau_ff a_ref + Kp (p_ref - p)
            [  feedforward   ]   [ correccion P ]
    |v_cmd| <= v_cmd_max                    (saturacion conservando direccion)
  El CF sigue v_cmd con su controlador interno de velocidad, que se parece a un
  primer orden  v' = (v_cmd - v)/tau. Si queremos v = v_ref hay que pedir
  v_cmd = v_ref + tau v_ref' = v_ref + tau a_ref: ese es el termino tau_ff a_ref
  (compensa el retardo del lazo interno). tau_ff = 0 lo desactiva.

Modo "position": mandamos p_ref y el CF cierra el lazo de posicion a bordo
  (con su propio estimador). Mas simple; menos control nuestro.

Modo "full_state": mandamos (p_ref, v_ref, a_ref) de la trayectoria y el CF la
  sigue con su controlador de posicion a bordo, con feedforward de velocidad y
  aceleracion. Es lo que acepta la estacion terrena del LINAR (/cfN/cmd_full_state).
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass
class Command:
    kind: str                 # "velocity" | "position"
    value: np.ndarray         # v_cmd [m/s] o p_cmd [m]
    p_ref: np.ndarray
    v_ref: np.ndarray
    a_ref: np.ndarray | None = None


def saturate(v: np.ndarray, vmax: float) -> np.ndarray:
    n = float(np.linalg.norm(v))
    return v if n <= vmax or n == 0.0 else v * (vmax / n)


class TrajectoryFollower:
    def __init__(self, fp):
        if fp.mode not in ("velocity", "position", "full_state"):
            raise ValueError(f"follower.mode invalido: {fp.mode}")
        self.fp = fp

    def compute(self, t: float, p_meas, reference) -> Command:
        p_ref, v_ref, a_ref = reference.sample(t)
        if self.fp.mode == "position":
            return Command("position", p_ref.copy(), p_ref, v_ref, a_ref)
        if self.fp.mode == "full_state":
            return Command("full_state", p_ref.copy(), p_ref, v_ref, a_ref)
        e = p_ref - np.asarray(p_meas, float)
        v_ff = v_ref + self.fp.accel_ff_time * a_ref
        v_cmd = saturate(v_ff + self.fp.kp * e, self.fp.v_cmd_max)
        return Command("velocity", v_cmd, p_ref, v_ref, a_ref)
