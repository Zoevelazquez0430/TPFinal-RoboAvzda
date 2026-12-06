"""
mujoco_scene.py -- Genera una escena MuJoCo para CrazySim con el ENTORNO, la
PARED con su VENTANA y el OBJETIVO, leidos de config/params.yaml.

    python -m sim.mujoco_scene                       # -> ~/crazysim/scene_tp.xml
    python -m sim.mujoco_scene --params otro.yaml --out ~/crazysim/otra.xml

Despues:

    bash tools/crazyflie-simulation/simulator_files/mujoco/launch/sitl_singleagent.sh \
        -m cf2x_T350 -x -1.2 -y -1.0 -s ~/crazysim/scene_tp.xml

Que es fisico y que es solo visual:
  * PARED: fisica. El CF choca contra ella. La ventana (cilindro de radio r_v)
    se aproxima con franjas horizontales; en cada franja el agujero se toma con
    el ancho MINIMO, asi que nunca es mas grande que el real (conservador).
  * ENTORNO, aro de la VENTANA, OBJETIVO: solo visuales (no chocan). El
    ENTORNO no es una jaula fisica: lo hace cumplir safety.py.

La salida por defecto va a ~/crazysim porque el script de CrazySim no soporta
rutas con espacios (la carpeta "TP final" tiene uno).
"""

from __future__ import annotations

import argparse
from itertools import product
from pathlib import Path

import numpy as np

from uav_nav.geometry import Arena, WallWindow
from uav_nav.params import load_params

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PARAMS = ROOT / "config" / "params.yaml"
DEFAULT_OUT = Path.home() / "crazysim" / "scene_tp.xml"


def _v(a) -> str:
    return " ".join(f"{x:.6f}" for x in a)


def _box(name, center, xaxis, yaxis, half, material, collide=True) -> str:
    c = "" if collide else ' contype="0" conaffinity="0"'
    return (f'    <geom name="{name}" type="box" pos="{_v(center)}" '
            f'xyaxes="{_v(xaxis)} {_v(yaxis)}" size="{_v(half)}" material="{material}"{c}/>')


def _capsule(name, a, b, radius, material) -> str:
    return (f'    <geom name="{name}" type="capsule" fromto="{_v(a)} {_v(b)}" '
            f'size="{radius:.4f}" material="{material}" contype="0" conaffinity="0"/>')


def wall_geoms(geom: WallWindow, arena: Arena, n_strips: int = 40) -> list[str]:
    """
    Pared en coordenadas locales (n normal, u horizontal, w vertical-ish), con
    extension suficiente para cubrir el ENTORNO. El agujero va de w=-r a w=r en
    n_strips franjas; arriba y abajo, losas enteras.
    """
    n = geom.n
    u, w = geom.plane_basis()
    t, r, h = geom.t, geom.radius, 0.5 * geom.thickness

    corners = np.array(list(product(*zip(arena.lo, arena.hi)))) - t
    U = float(np.max(np.abs(corners @ u)))
    W = float(np.max(np.abs(corners @ w)))

    out = []

    def slab(name, u0, u1, w0, w1):
        if u1 - u0 <= 1e-6 or w1 - w0 <= 1e-6:
            return
        center = t + 0.5 * (u0 + u1) * u + 0.5 * (w0 + w1) * w
        # ejes locales de la caja: x = n (espesor), y = u, z = n x u = w
        out.append(_box(name, center, n, u, [h, 0.5 * (u1 - u0), 0.5 * (w1 - w0)], "wall"))

    slab("wall_low", -U, U, -W, -r)
    slab("wall_high", -U, U, r, W)
    edges = np.linspace(-r, r, n_strips + 1)
    for i, (w0, w1) in enumerate(zip(edges[:-1], edges[1:])):
        a = np.sqrt(max(r * r - max(w0 * w0, w1 * w1), 0.0))   # medio ancho minimo del agujero
        slab(f"wall_s{i}_l", -U, -a, w0, w1)
        slab(f"wall_s{i}_r", a, U, w0, w1)
    return out


def ring_geoms(geom: WallWindow, k: int = 36) -> list[str]:
    u, w = geom.plane_basis()
    ang = np.linspace(0, 2 * np.pi, k + 1)
    pts = [geom.t + geom.radius * (np.cos(a) * u + np.sin(a) * w) for a in ang]
    return [_capsule(f"window_ring_{i}", pts[i], pts[i + 1], 0.008, "ring") for i in range(k)]


def arena_geoms(arena: Arena) -> list[str]:
    out = []
    corners = [np.array(c, float) for c in product(*zip(arena.lo, arena.hi))]
    k = 0
    for i, a in enumerate(corners):
        for b in corners[i + 1:]:
            if np.count_nonzero(np.abs(a - b) > 1e-9) == 1:      # aristas de la caja
                out.append(_capsule(f"arena_edge_{k}", a, b, 0.006, "arena"))
                k += 1
    return out


def build_scene(P) -> str:
    arena = Arena.from_params(P.arena)
    wp = P.wall
    geom = WallWindow.from_pose(wp.default_position, wp.default_quaternion_xyzw, wp)
    goal = np.asarray(P.mission.goal, float)

    body = wall_geoms(geom, arena) + ring_geoms(geom) + arena_geoms(arena)
    body.append(f'    <geom name="goal" type="sphere" pos="{_v(goal)}" size="0.05" '
                f'material="goal" contype="0" conaffinity="0"/>')

    return f"""<mujoco model="TP UAV nivel 1">
  <!-- Generado por sim/mujoco_scene.py desde params.yaml. No editar a mano. -->
  <option integrator="RK4" density="1.225" viscosity="1.8e-5" timestep="0.001"/>
  <compiler inertiafromgeom="false" autolimits="true"/>
  <statistic center="0 0 1" extent="3"/>

  <visual>
    <headlight diffuse="0.6 0.6 0.6" ambient="0.5 0.5 0.5" specular="0 0 0"/>
    <rgba haze="0.15 0.25 0.35 0" fog="1 1 1 0"/>
    <map fogstart="0" fogend="0"/>
    <global azimuth="-120" elevation="-25" ellipsoidinertia="true"/>
  </visual>

  <asset>
    <texture type="skybox" builtin="gradient" rgb1="0.3 0.5 0.7" rgb2="0 0 0"
             width="512" height="3072"/>
    <texture type="2d" name="groundplane" builtin="checker" mark="edge"
             rgb1="0.2 0.3 0.4" rgb2="0.1 0.2 0.3"
             markrgb="0.8 0.8 0.8" width="512" height="512"/>
    <material name="groundplane" texture="groundplane" texuniform="true"
              texrepeat="2 2" reflectance="0.2"/>
    <material name="wall"  rgba="0.75 0.75 0.8 0.55"/>
    <material name="ring"  rgba="0.9 0.1 0.1 1"/>
    <material name="arena" rgba="1 0.85 0.2 0.9"/>
    <material name="goal"  rgba="0.6 0.2 0.9 0.8"/>
  </asset>

  <worldbody>
    <light pos="0 0 3" dir="0 0 -1" directional="true"/>
    <geom name="floor" size="0 0 0.05" type="plane" material="groundplane"/>
{chr(10).join(body)}
  </worldbody>
</mujoco>
"""


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--params", default=str(DEFAULT_PARAMS))
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    a = ap.parse_args()

    out = Path(a.out).expanduser()
    if " " in str(out):
        print(f"OJO: '{out}' tiene espacios y sitl_singleagent.sh no lo va a poder abrir.")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(build_scene(load_params(a.params)), encoding="utf-8")
    print(f"Escena escrita en {out}")


if __name__ == "__main__":
    main()
