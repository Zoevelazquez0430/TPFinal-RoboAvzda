"""
viz.py -- Graficos de un resultado de simulacion.

plot_result   -> PNG con: vista 3D, vista desde arriba, corte en el marco de la
                 pared (d vs rho) y series temporales con las etapas.
animate_result-> MP4 de la vista 3D (necesita ffmpeg).
"""

from __future__ import annotations

from itertools import product

import matplotlib.pyplot as plt  # noqa: E402
# Ojo: aca NO se fuerza el backend "Agg" para que sim/live.py pueda abrir una
# ventana. run_sim.py lo fuerza antes de importar este modulo.
import numpy as np  # noqa: E402
from matplotlib.animation import FFMpegWriter, FuncAnimation  # noqa: E402
from mpl_toolkits.mplot3d.art3d import Poly3DCollection  # noqa: E402

from uav_nav.mission import Phase  # noqa: E402

PHASE_COLORS = {
    Phase.WAIT_INPUTS: "#dddddd", Phase.TAKEOFF: "#9ecae1", Phase.TO_GOAL: "#6baed6",
    Phase.HOVER_GOAL: "#fdae6b", Phase.TO_HOME: "#74c476", Phase.LAND: "#bcbddc",
    Phase.DONE: "#f0f0f0", Phase.EMERGENCY: "#fb6a4a", Phase.ABORTED: "#969696",
}


def _plane_box_polygon(g, lo, hi):
    """Interseccion del plano de la pared con la caja del ENTORNO (poligono 3D)."""
    corners = np.array(list(product(*zip(lo, hi))))
    pts = []
    for i in range(8):
        for j in range(i + 1, 8):
            a, b = corners[i], corners[j]
            if np.sum(a != b) != 1:
                continue
            da, db = g.signed_distance(a), g.signed_distance(b)
            if da * db < 0:
                pts.append(a + da / (da - db) * (b - a))
    if len(pts) < 3:
        return None
    pts = np.array(pts)
    c = pts.mean(axis=0)
    u, w = g.plane_basis()
    ang = np.arctan2((pts - c) @ w, (pts - c) @ u)
    return pts[np.argsort(ang)]


def _window_circle(g, n=60):
    u, w = g.plane_basis()
    th = np.linspace(0, 2 * np.pi, n)
    return g.t + g.radius * (np.outer(np.cos(th), u) + np.outer(np.sin(th), w))


def _draw_scene_3d(ax, res):
    g, A = res.geom, res.arena
    lo, hi = A.lo, A.hi
    for s, e in [(a, b) for a in product(*zip(lo, hi)) for b in product(*zip(lo, hi))]:
        s, e = np.array(s), np.array(e)
        if np.sum(s != e) == 1 and np.all(s <= e):
            ax.plot(*zip(s, e), color="0.75", lw=0.6)
    poly = _plane_box_polygon(g, lo, hi)
    if poly is not None:
        ax.add_collection3d(Poly3DCollection([poly], alpha=0.18, facecolor="tab:brown",
                                             edgecolor="tab:brown"))
    ax.plot(*_window_circle(g).T, color="tab:red", lw=2, label="ventana")
    ax.set_xlim(lo[0], hi[0]); ax.set_ylim(lo[1], hi[1]); ax.set_zlim(lo[2], hi[2])
    ax.set_box_aspect(hi - lo)
    ax.set_xlabel("x [m]"); ax.set_ylabel("y [m]"); ax.set_zlabel("z [m]")


def _phase_mask(res, phases):
    return np.array([x in phases for x in res.log["phase"]])


def plot_result(res, path):
    L = res.log
    t, p, pref, pm = L["t"], L["p"], L["p_ref"], L["p_meas"]
    g, P = res.geom, res.P
    fig = plt.figure(figsize=(15, 10))
    fig.suptitle(f"{res.name}: {res.description}\n"
                 f"resultado: {res.mission.phase.name}  |  "
                 f"{'PASA' if res.passed else 'NO PASA'}", fontsize=11)

    # --- 3D --------------------------------------------------------------
    ax = fig.add_subplot(2, 2, 1, projection="3d")
    _draw_scene_3d(ax, res)
    ax.plot(*pref[~np.isnan(pref[:, 0])].T, "k--", lw=1, label="referencia")
    ax.plot(*p.T, color="tab:blue", lw=1.5, label="real (verdad)")
    ax.scatter(*res.origin, color="green", s=40, label="ORIGEN")
    ax.scatter(*P.mission.goal, color="purple", marker="*", s=90, label="OBJETIVO")
    em = _phase_mask(res, {Phase.EMERGENCY})
    if em.any():
        i = np.argmax(em)
        ax.scatter(*p[i], color="red", marker="X", s=80, label="emergencia")
    ax.view_init(elev=24, azim=-60)
    ax.legend(loc="upper left", fontsize=7)

    # --- vista superior ----------------------------------------------------
    ax2 = fig.add_subplot(2, 2, 2)
    A = res.arena
    ax2.add_patch(plt.Rectangle(A.lo[:2], *(A.hi - A.lo)[:2], fill=False, color="0.6"))
    m = P.arena.plan_margin
    ax2.add_patch(plt.Rectangle(A.lo[:2] + m, *(A.hi - A.lo - 2 * m)[:2], fill=False,
                                ls=":", color="0.6", label="margen de planificacion"))
    if abs(g.n[2]) < 0.99:   # traza de la pared en planta
        u = np.cross([0, 0, 1], g.n); u /= np.linalg.norm(u)
        nh = g.n[:2] / np.linalg.norm(g.n[:2])
        for s in (-1, 1):   # tramos de pared a cada lado del hueco (a la altura de la ventana)
            a = g.t[:2] + s * g.radius * u[:2]
            b = g.t[:2] + s * 6 * u[:2]
            ax2.plot(*zip(a, b), color="tab:brown", lw=4, solid_capstyle="butt")
            for k in (-1, 1):
                ax2.plot(*zip(a + k * P.wall.clearance * nh, b + k * P.wall.clearance * nh),
                         color="tab:brown", lw=0.6, ls="--")
        ax2.plot([], [], color="tab:brown", lw=0.6, ls="--", label="D_P")
    ax2.plot(*pref[:, :2].T, "k--", lw=1, label="referencia")
    ax2.plot(*p[:, :2].T, color="tab:blue", lw=1.2, label="real")
    ax2.plot(*res.origin[:2], "go")
    ax2.plot(*P.mission.goal[:2], "*", color="purple", ms=12)
    if em.any():
        ax2.plot(*p[np.argmax(em), :2], "rX", ms=10)
    ax2.set_xlim(A.lo[0] - 0.1, A.hi[0] + 0.1); ax2.set_ylim(A.lo[1] - 0.1, A.hi[1] + 0.1)
    ax2.set_aspect("equal"); ax2.grid(alpha=0.3)
    ax2.set_title("Vista desde arriba (pared cortada a la altura de la ventana)", fontsize=9)
    ax2.set_xlabel("x [m]"); ax2.set_ylabel("y [m]"); ax2.legend(fontsize=7, loc="lower right")

    # --- marco de la pared: d vs rho ----------------------------------------
    ax3 = fig.add_subplot(2, 2, 3)
    d = np.array([g.signed_distance(q) for q in p])
    rho = np.array([g.radial_distance(q) for q in p])
    h, r = g.thickness / 2, P.drone.radius
    ax3.fill_between([-h, h], g.radius, 2.5, color="tab:brown", alpha=0.6, label="PARED")
    ax3.fill_between([-h - r, h + r], g.radius - r, 2.5, color="tab:brown", alpha=0.15,
                     label="PARED inflada por el radio del CF")
    ax3.axvspan(-P.wall.clearance, P.wall.clearance, color="orange", alpha=0.08, label="zona D_P")
    fly = _phase_mask(res, {Phase.TAKEOFF, Phase.TO_GOAL, Phase.HOVER_GOAL, Phase.TO_HOME,
                            Phase.LAND, Phase.EMERGENCY})
    ax3.plot(d[fly], rho[fly], color="tab:blue", lw=1.2, label="real")
    ax3.set_xlim(-1.2, 1.2); ax3.set_ylim(0, 1.2)
    ax3.set_xlabel("d = n·(p − t_v)  [m]  (distancia con signo al plano)")
    ax3.set_ylabel("rho [m]  (distancia al eje de la ventana)")
    ax3.set_title("Corte en el marco de la pared: cruzar = pasar de d<0 a d>0 con rho chico",
                  fontsize=9)
    ax3.grid(alpha=0.3); ax3.legend(fontsize=7, loc="upper right")

    # --- series temporales ----------------------------------------------------
    ax4 = fig.add_subplot(2, 2, 4)
    ph = L["phase"]
    start = 0
    for i in range(1, len(ph) + 1):
        if i == len(ph) or ph[i] is not ph[start]:
            ax4.axvspan(t[start], t[min(i, len(t) - 1)], color=PHASE_COLORS[ph[start]], alpha=0.5,
                        lw=0)
            if t[min(i, len(t) - 1)] - t[start] > 1.5:
                ax4.text((t[start] + t[min(i, len(t) - 1)]) / 2, 2.12, ph[start].value,
                         ha="center", fontsize=7, rotation=0)
            start = i
    for k, c in zip(range(3), ["tab:red", "tab:green", "tab:blue"]):
        ax4.plot(t, p[:, k], color=c, lw=1.2, label="xyz"[k])
        ax4.plot(t, pref[:, k], color=c, lw=0.8, ls="--")
    ax4.axhline(P.mission.min_flight_height, color="k", lw=0.6, ls=":", label="z min")
    err = np.linalg.norm(p - pref, axis=1)
    ax4b = ax4.twinx()
    ax4b.plot(t, err * 100, color="0.3", lw=0.8)
    ax4b.set_ylabel("error de seguimiento [cm]", color="0.3")
    ax4b.set_ylim(0, max(10, np.nanmax(err) * 100 * 1.1 if np.isfinite(np.nanmax(err)) else 10))
    ax4.set_ylim(-2.1, 2.3)
    ax4.set_xlabel("t [s]"); ax4.set_ylabel("posicion [m]  (- - referencia)")
    ax4.legend(fontsize=7, loc="lower left", ncol=4); ax4.grid(alpha=0.3)

    fig.tight_layout()
    fig.savefig(path, dpi=110)
    plt.close(fig)
    return path


def animate_result(res, path, fps=20, speed=2.0):
    L = res.log
    t, p = L["t"], L["p"]
    fig = plt.figure(figsize=(7, 6))
    ax = fig.add_subplot(111, projection="3d")
    _draw_scene_3d(ax, res)
    pref = L["p_ref"]
    ax.plot(*pref[~np.isnan(pref[:, 0])].T, "k--", lw=0.8)
    ax.scatter(*res.origin, color="green", s=30)
    ax.scatter(*res.P.mission.goal, color="purple", marker="*", s=80)
    trail, = ax.plot([], [], [], color="tab:blue", lw=1.5)
    dot, = ax.plot([], [], [], "o", color="tab:blue", ms=6)
    txt = ax.text2D(0.02, 0.95, "", transform=ax.transAxes, fontsize=9)
    ax.view_init(elev=24, azim=-60)
    step = max(1, int(round(speed / fps / (t[1] - t[0]))))
    idx = list(range(0, len(t), step))

    def upd(k):
        i = idx[k]
        trail.set_data(p[:i + 1, 0], p[:i + 1, 1]); trail.set_3d_properties(p[:i + 1, 2])
        dot.set_data([p[i, 0]], [p[i, 1]]); dot.set_3d_properties([p[i, 2]])
        txt.set_text(f"t = {t[i]:5.1f} s   {L['phase'][i].value}")
        return trail, dot, txt

    anim = FuncAnimation(fig, upd, frames=len(idx), blit=False)
    anim.save(path, writer=FFMpegWriter(fps=fps, bitrate=1800))
    plt.close(fig)
    return path
