"""
live.py -- Simulacion EN VIVO en una ventana interactiva.

Uso (desde tp_uav/):
    python -m sim.live sim/scenarios/01_nominal_cruce.yaml
    python -m sim.live sim/scenarios/E5_perdida_pose_en_ventana.yaml --speed 2

Teclas (con la ventana enfocada):
    espacio   pausa / sigue
    + / -     acelera / frena (x2 / /2)
    r         reinicia el escenario
    q         cierra

Corre exactamente la misma mision, planta y mocap que run_sim.py, pero
avanzando la simulacion al ritmo del reloj real (por speed) y redibujando.
"""

from __future__ import annotations

import argparse
import sys
import time
from collections import deque
from pathlib import Path
from types import SimpleNamespace

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import matplotlib  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.animation import FuncAnimation  # noqa: E402

from uav_nav.geometry import Arena, quat_xyzw_from_yaw  # noqa: E402
from uav_nav.mission import FLYING, Mission, Phase  # noqa: E402
from uav_nav.params import deep_merge, load_params, load_yaml  # noqa: E402
from sim.cf_sim import CFPlant, CFSimParams, SimCrazyflie  # noqa: E402
from sim.run_sim import DEFAULT_PARAMS, _wall_from_params  # noqa: E402
from sim.viz import PHASE_COLORS, _draw_scene_3d  # noqa: E402


# ==========================================================================
#  Simulacion que avanza de a pedazos
# ==========================================================================
class LiveSim:
    def __init__(self, path):
        self.path = path
        self.reset()

    def reset(self):
        sc = load_yaml(self.path)
        base = load_yaml(DEFAULT_PARAMS)
        over = sc.get("params", {}) or {}
        if "wall" in over and "yaw_deg" in over["wall"]:
            over = deep_merge(over, {})
            yaw = np.deg2rad(over["wall"].pop("yaw_deg"))
            over["wall"]["default_quaternion_xyzw"] = quat_xyzw_from_yaw(yaw).tolist()
        self.description = sc.get("description", "")
        self.P = load_params(None, deep_merge(base, over))
        S = sc.get("sim", {}) or {}
        self.rng = np.random.default_rng(S.get("seed", 0))
        self.dt = S.get("dt", 0.002)
        self.t_max = S.get("t_max", 80.0)
        self.mocap_dt = 1.0 / S.get("mocap_rate_hz", 100.0)
        self.mocap_std = S.get("mocap_noise_std", 0.002)
        self.ctrl_dt = 1.0 / self.P.follower.rate_hz
        self.origin = np.asarray(S.get("origin", [-1.2, -1.0, 0.0]), float)
        self.faults = S.get("faults", []) or []

        cfp = CFSimParams(**(S.get("cf", {}) or {}))
        cfp.ground_z = float(self.origin[2])
        self.plant = CFPlant(self.origin, cfp, self.rng)
        self.t = 0.0
        self.cf = SimCrazyflie(self.plant, lambda: self.t)
        self.messages = deque(maxlen=7)
        self.mission = Mission(self.P, self.cf, "cf1", log=self._on_log)
        self.geom = _wall_from_params(self.P)
        self.arena = Arena.from_params(self.P.arena)
        self.mission.on_wall(self.geom)

        self.k = 0
        self.next_mocap = 0.0
        self.next_ctrl = 0.0
        self.end_t = None
        self.finished = False
        self.trail = [self.plant.p.copy()]
        self.active_faults: list[str] = []

    def _on_log(self, s):
        print(s)
        self.messages.append(s)

    def advance(self, t_target):
        """Integra hasta t_target (o hasta que termina la mision)."""
        while not self.finished and self.t < t_target:
            t = self.k * self.dt
            self.t = t
            active = [f for f in self.faults if f["t0"] <= t < f["t1"]]
            self.active_faults = [f["type"] for f in active]
            self.plant.extra_accel = sum((np.asarray(f["accel"], float) for f in active
                                          if f["type"] == "gust"), np.zeros(3))
            self.cf.link_ok = not any(f["type"] == "link_loss" for f in active)
            dropout = any(f["type"] == "pose_dropout" for f in active)

            if t >= self.next_mocap - 1e-12:
                self.next_mocap += self.mocap_dt
                if not dropout:
                    self.mission.on_pose(t, self.plant.p + self.mocap_std *
                                         self.rng.standard_normal(3))
            if t >= self.next_ctrl - 1e-12:
                self.next_ctrl += self.ctrl_dt
                self.mission.step(t)
                self.trail.append(self.plant.p.copy())

            self.plant.step(t, self.dt)
            self.k += 1

            ph = self.mission.phase
            terminal = ph in (Phase.DONE, Phase.ABORTED) or \
                (ph is Phase.EMERGENCY and self.plant.mode == "ground")
            if terminal and self.end_t is None:
                self.end_t = t
            if (self.end_t is not None and t - self.end_t > 1.0) or t > self.t_max:
                self.finished = True


# ==========================================================================
#  Ventana
# ==========================================================================
def _draw_top_static(ax, sim):
    P, g, A = sim.P, sim.geom, sim.arena
    ax.add_patch(plt.Rectangle(A.lo[:2], *(A.hi - A.lo)[:2], fill=False, color="0.6"))
    m = P.arena.plan_margin
    ax.add_patch(plt.Rectangle(A.lo[:2] + m, *(A.hi - A.lo - 2 * m)[:2], fill=False,
                               ls=":", color="0.7"))
    if abs(g.n[2]) < 0.99:
        u = np.cross([0, 0, 1], g.n)
        u /= np.linalg.norm(u)
        nh = g.n[:2] / np.linalg.norm(g.n[:2])
        for s in (-1, 1):
            a = g.t[:2] + s * g.radius * u[:2]
            b = g.t[:2] + s * 6 * u[:2]
            ax.plot(*zip(a, b), color="tab:brown", lw=4, solid_capstyle="butt")
            for k in (-1, 1):
                ax.plot(*zip(a + k * P.wall.clearance * nh, b + k * P.wall.clearance * nh),
                        color="tab:brown", lw=0.6, ls="--")
    ax.plot(*sim.origin[:2], "go", ms=8)
    ax.plot(*P.mission.goal[:2], "*", color="purple", ms=14)
    ax.set_xlim(A.lo[0] - 0.1, A.hi[0] + 0.1)
    ax.set_ylim(A.lo[1] - 0.1, A.hi[1] + 0.1)
    ax.set_aspect("equal")
    ax.grid(alpha=0.3)
    ax.set_title("Vista desde arriba", fontsize=9)


class LiveView:
    ARM = 0.07   # medio brazo del dibujo del CF [m] (solo visual)

    def __init__(self, path, speed):
        self.sim = LiveSim(path)
        self.speed = speed
        self.paused = False
        self.last_wall = time.perf_counter()
        self._shown_ref = None

        self.fig = plt.figure(figsize=(14, 7.5))
        self.ax3 = self.fig.add_subplot(1, 2, 1, projection="3d")
        self.axt = self.fig.add_subplot(2, 2, 2)
        self.axs = self.fig.add_subplot(2, 2, 4)
        self.fig.canvas.mpl_connect("key_press_event", self.on_key)
        self._build()

    # --- dibujo estatico + artistas que se actualizan ----------------------
    def _build(self):
        s = self.sim
        for ax in (self.ax3, self.axt, self.axs):
            ax.cla()
        self.fig.suptitle(f"{Path(s.path).stem}: {s.description}", fontsize=10)

        _draw_scene_3d(self.ax3, SimpleNamespace(geom=s.geom, arena=s.arena))
        self.ax3.scatter(*s.origin, color="green", s=30)
        self.ax3.scatter(*s.P.mission.goal, color="purple", marker="*", s=90)
        self.ax3.view_init(elev=24, azim=-60)
        self.plan3, = self.ax3.plot([], [], [], "k--", lw=0.9)
        self.trail3, = self.ax3.plot([], [], [], color="tab:blue", lw=1.3)
        self.armA3, = self.ax3.plot([], [], [], color="k", lw=2.5)
        self.armB3, = self.ax3.plot([], [], [], color="k", lw=2.5)
        self.ref3, = self.ax3.plot([], [], [], "o", color="orange", ms=5)

        _draw_top_static(self.axt, s)
        self.plant_, = self.axt.plot([], [], "k--", lw=0.9)
        self.trailt, = self.axt.plot([], [], color="tab:blue", lw=1.2)
        self.dott, = self.axt.plot([], [], "o", color="tab:blue", ms=8)
        self.reft, = self.axt.plot([], [], "o", color="orange", ms=5)

        self.axs.axis("off")
        self.status = self.axs.text(0.0, 1.0, "", va="top", ha="left", family="monospace",
                                    fontsize=9.5, transform=self.axs.transAxes)
        self.help = self.axs.text(0.0, 0.0, "espacio: pausa   +/-: velocidad   r: reiniciar   "
                                  "q: salir", fontsize=8, color="0.4",
                                  transform=self.axs.transAxes)

    def on_key(self, ev):
        if ev.key == " ":
            self.paused = not self.paused
        elif ev.key in ("+", "="):
            self.speed = min(self.speed * 2, 16)
        elif ev.key == "-":
            self.speed = max(self.speed / 2, 0.125)
        elif ev.key == "r":
            self.sim.reset()
            self._shown_ref = None
            self._build()

    # --- cada cuadro -----------------------------------------------------------
    def update(self, _frame):
        now = time.perf_counter()
        wall_dt = min(now - self.last_wall, 0.1)   # si la ventana se traba, no salta
        self.last_wall = now
        s = self.sim
        if not self.paused:
            s.advance(s.t + wall_dt * self.speed)

        m, p = s.mission, s.plant.p
        tr = np.array(s.trail)
        self.trail3.set_data(tr[:, 0], tr[:, 1])
        self.trail3.set_3d_properties(tr[:, 2])
        self.trailt.set_data(tr[:, 0], tr[:, 1])
        self.dott.set_data([p[0]], [p[1]])

        # CF dibujado como una "X" en el plano horizontal
        a = self.ARM
        for line, d in ((self.armA3, np.array([a, a, 0])), (self.armB3, np.array([a, -a, 0]))):
            q = np.vstack([p - d, p + d])
            line.set_data(q[:, 0], q[:, 1])
            line.set_3d_properties(q[:, 2])

        # trayectoria planificada vigente y punto de referencia
        if m.ref is not None and hasattr(m.ref, "waypoints") and m.ref is not self._shown_ref:
            w = np.array(m.ref.waypoints())
            self.plan3.set_data(w[:, 0], w[:, 1])
            self.plan3.set_3d_properties(w[:, 2])
            self.plant_.set_data(w[:, 0], w[:, 1])
            self._shown_ref = m.ref
        if m.ref_p is not None and m.phase in FLYING:
            r = m.ref_p
            self.ref3.set_data([r[0]], [r[1]])
            self.ref3.set_3d_properties([r[2]])
            self.reft.set_data([r[0]], [r[1]])
        else:
            self.ref3.set_data([], [])
            self.ref3.set_3d_properties([])
            self.reft.set_data([], [])

        self._update_status(m, p)
        return []

    def _update_status(self, m, p):
        s = self.sim
        g = s.geom
        err = np.linalg.norm(p - m.ref_p) * 100 if m.ref_p is not None and m.phase in FLYING \
            else float("nan")
        flags = []
        if self.paused:
            flags.append("PAUSA")
        if s.finished:
            flags.append("TERMINADO")
        if s.active_faults:
            flags.append("falla: " + ", ".join(s.active_faults))
        lines = [
            f"t = {s.t:6.2f} s    velocidad x{self.speed:g}    {'  '.join(flags)}",
            "",
            f"Etapa:      {m.phase.value.upper()}",
            f"Posicion:   x={p[0]:+.2f}  y={p[1]:+.2f}  z={p[2]:.2f} m",
            f"Error seg.: {err:5.1f} cm",
            f"Pared:      d={g.signed_distance(p):+.2f} m   rho={g.radial_distance(p):.2f} m",
            f"Modo CF:    {s.plant.mode}",
            "",
            "Eventos:",
        ] + [f"  {x}" for x in s.messages]
        self.status.set_text("\n".join(lines))
        if m.phase is Phase.EMERGENCY:
            self.status.set_color("tab:red")
        elif m.phase is Phase.ABORTED:
            self.status.set_color("0.4")
        else:
            self.status.set_color("black")
        self.status.set_bbox(dict(facecolor=PHASE_COLORS.get(m.phase, "white"), alpha=0.5,
                                  edgecolor="none", boxstyle="round,pad=0.6"))

    def run(self):
        self.anim = FuncAnimation(self.fig, self.update, interval=30, cache_frame_data=False)
        plt.tight_layout()
        plt.show()


def main(argv=None):
    ap = argparse.ArgumentParser(description="Simulacion en vivo de un escenario")
    ap.add_argument("scenario")
    ap.add_argument("--speed", type=float, default=1.0, help="1 = tiempo real")
    a = ap.parse_args(argv)
    if matplotlib.get_backend().lower() == "agg":
        print("Matplotlib no tiene backend grafico (esta en 'agg').\n"
              "En Ubuntu: sudo apt install python3-tk   (y volver a correr)")
        return 1
    LiveView(a.scenario, a.speed).run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
