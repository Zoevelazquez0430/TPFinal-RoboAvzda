"""
run_sim.py -- Corre un escenario: mision + CF simulado + "mocap" simulado.

Uso:
    python -m sim.run_sim sim/scenarios/01_nominal_cruce.yaml [--plot] [--anim]

Un escenario es un YAML con:
    description: texto
    params:   overrides de config/params.yaml (misma estructura)
    sim:      origen, mocap, planta del CF, fallas
    expect:   resultado esperado (para validar automaticamente)

El lazo reproduce lo que pasa en ROS 2:
    - el mocap publica la pose cada 1/mocap_rate_hz (con ruido, con cortes)
    - el timer de la mision corre a follower.rate_hz
    - la planta integra a dt
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from uav_nav.geometry import Arena, WallWindow, quat_xyzw_from_yaw  # noqa: E402
from uav_nav.mission import FLYING, Mission, Phase  # noqa: E402
from uav_nav.params import deep_merge, load_params, load_yaml  # noqa: E402
from sim.cf_sim import CFPlant, CFSimParams, SimCrazyflie  # noqa: E402

DEFAULT_PARAMS = ROOT / "config" / "params.yaml"
CRUISE = {Phase.TO_GOAL, Phase.HOVER_GOAL, Phase.TO_HOME}


@dataclass
class SimResult:
    name: str
    description: str
    P: object
    geom: WallWindow
    arena: Arena
    origin: np.ndarray
    log: dict
    events: list
    mission: Mission
    checks: list = field(default_factory=list)   # (nombre, ok, detalle)
    passed: bool = True


def _wall_from_params(P) -> WallWindow:
    wp = P.wall
    return WallWindow.from_pose(wp.default_position, wp.default_quaternion_xyzw, wp)


def run_scenario(path, quiet=False) -> SimResult:
    sc = load_yaml(path)
    base = load_yaml(DEFAULT_PARAMS)
    over = sc.get("params", {}) or {}
    # azucar: wall.yaw_deg en el escenario -> cuaternion
    if "wall" in over and "yaw_deg" in over["wall"]:
        over = deep_merge(over, {})
        yaw = np.deg2rad(over["wall"].pop("yaw_deg"))
        over["wall"]["default_quaternion_xyzw"] = quat_xyzw_from_yaw(yaw).tolist()
    P = load_params(None, deep_merge(base, over))
    S = sc.get("sim", {}) or {}
    rng = np.random.default_rng(S.get("seed", 0))

    dt = S.get("dt", 0.002)
    t_max = S.get("t_max", 80.0)
    mocap_dt = 1.0 / S.get("mocap_rate_hz", 100.0)
    mocap_std = S.get("mocap_noise_std", 0.002)
    ctrl_dt = 1.0 / P.follower.rate_hz
    origin = np.asarray(S.get("origin", [-1.2, -1.0, 0.0]), float)
    faults = S.get("faults", []) or []

    cfp = CFSimParams(**(S.get("cf", {}) or {}))
    cfp.ground_z = float(origin[2])
    plant = CFPlant(origin, cfp, rng)
    clock = {"t": 0.0}
    cf = SimCrazyflie(plant, lambda: clock["t"])

    lines = []
    mission = Mission(P, cf, "cf1", log=(lambda s: None) if quiet else print)
    mission.log = _wrap_log(mission, lines, quiet)
    geom = _wall_from_params(P)
    arena = Arena.from_params(P.arena)
    mission.on_wall(geom)          # en ROS: callback del topico de T_v

    L = {k: [] for k in ("t", "p", "p_meas", "p_ref", "v", "phase", "cmd")}
    next_mocap, next_ctrl = 0.0, 0.0
    end_t = None
    n_steps = int(t_max / dt)
    for k in range(n_steps):
        t = k * dt
        clock["t"] = t
        active = [f for f in faults if f["t0"] <= t < f["t1"]]
        plant.extra_accel = sum((np.asarray(f["accel"], float) for f in active
                                 if f["type"] == "gust"), np.zeros(3))
        cf.link_ok = not any(f["type"] == "link_loss" for f in active)
        dropout = any(f["type"] == "pose_dropout" for f in active)

        if t >= next_mocap - 1e-12:
            next_mocap += mocap_dt
            if not dropout:
                mission.on_pose(t, plant.p + mocap_std * rng.standard_normal(3))

        if t >= next_ctrl - 1e-12:
            next_ctrl += ctrl_dt
            mission.step(t)
            L["t"].append(t)
            L["p"].append(plant.p.copy())
            L["p_meas"].append(mission.p.copy() if mission.p is not None else plant.p.copy())
            L["p_ref"].append(mission.ref_p.copy() if mission.ref_p is not None
                              and mission.phase in FLYING else np.full(3, np.nan))
            L["v"].append(plant.v.copy())
            L["phase"].append(mission.phase)
            L["cmd"].append(mission.last_cmd.value.copy() if mission.last_cmd is not None
                            and mission.phase in FLYING else np.full(3, np.nan))

        plant.step(t, dt)

        terminal = mission.phase in (Phase.DONE, Phase.ABORTED) or \
            (mission.phase is Phase.EMERGENCY and plant.mode == "ground")
        if terminal and end_t is None:
            end_t = t
        if end_t is not None and t - end_t > 1.0:
            break

    log = {k: (np.array(v) if k != "phase" else v) for k, v in L.items()}
    res = SimResult(Path(path).stem, sc.get("description", ""), P, geom, arena,
                    origin, log, lines, mission)
    res.plant_crashed = plant.crashed
    evaluate(res, sc.get("expect", {}) or {})
    return res


def _wrap_log(mission, lines, quiet):
    orig = mission.log

    def log(t, msg):
        lines.append((t, msg))
        orig(t, msg)
    return log


# ==========================================================================
#  Validacion de requisitos sobre la verdad de la simulacion
# ==========================================================================
def evaluate(res: SimResult, expect: dict) -> None:
    P, g, A, Lg = res.P, res.geom, res.arena, res.log
    m = res.mission
    t, p, ph = Lg["t"], Lg["p"], Lg["phase"]
    r = P.drone.radius
    tol_h = expect.get("min_height_tolerance", 0.02)
    C = res.checks

    outcome = m.phase.name
    want = expect.get("outcome", "DONE")
    C.append(("Resultado de la mision", outcome == want, f"{outcome} (esperado {want})"))

    if want == "EMERGENCY":
        codes = [e.code for e in m.emergency]
        wc = expect.get("emergency_code")
        C.append(("Motivo de la emergencia", wc in codes, f"{codes} (esperado {wc})"))
    if want == "ABORTED":
        C.append(("No despego", float(np.max(p[:, 2]) - res.origin[2]) < 0.01,
                  f"z max {np.max(p[:, 2]):.3f} m"))

    flying = np.array([x in FLYING for x in ph])
    cruise = np.array([x in CRUISE for x in ph])

    provoked = set(expect.get("provoked", []))   # lo que el escenario rompe a proposito
    # Entorno
    inside = np.array([A.contains(q) for q in p])
    if "OUT_OF_BOUNDS" in provoked:
        C.append(("(info) sale del ENTORNO, provocado", True, f"{(~inside).sum()} muestras afuera"))
    else:
        C.append(("Siempre dentro del ENTORNO (verdad)", bool(inside.all()),
                  f"{(~inside).sum()} muestras afuera"))
    # Pared
    coll = np.array([g.collides(q, r) for q in p])
    if "WALL_COLLISION" in provoked:
        C.append(("(info) toca la PARED, provocado", True, f"{coll.sum()} muestras en colision"))
    else:
        C.append(("Nunca choca la PARED (verdad)", bool(~coll.any()),
                  f"{coll.sum()} muestras en colision"))
    clear = np.array([g.respects_clearance(q, P.wall.clearance, r) for q in p[flying]]) \
        if flying.any() else np.array([True])
    dmin = min((abs(g.signed_distance(q)) for q, ok in zip(p[flying], clear)
                if not g.inside_window_tube(q, r)), default=np.inf)
    if want == "DONE":
        C.append(("Distancia D_P a la PARED fuera de la ventana", bool(clear.all()),
                  f"min |d| fuera de la ventana = {dmin:.3f} m (D_P = {P.wall.clearance})"))
    if want == "EMERGENCY":
        t_em = next((tt for tt, x in zip(t, ph) if x is Phase.EMERGENCY), None)
        landed = p[-1, 2] - res.origin[2] < 0.02
        C.append(("Termina apoyado en el piso", bool(landed),
                  f"emergencia en t={t_em:.2f} s, z final {p[-1, 2]:.3f} m"))

    if want != "DONE":
        _finish(res, expect)
        return

    # Cruce por la ventana: cada cambio de signo de d ocurre dentro del tubo
    d = np.array([g.signed_distance(q) for q in p])
    idx = np.where(np.sign(d[:-1]) != np.sign(d[1:]))[0]
    rho = [g.radial_distance(p[i]) for i in idx]
    ok_cross = all(x + r <= g.radius for x in rho)
    C.append(("Cruza la PARED solo por la VENTANA", ok_cross,
              f"{len(idx)} cruces, rho max = {max(rho, default=0):.3f} m "
              f"(limite r_v - r = {g.radius - r:.3f})"))
    C.append(("Cruza cuando ORIGEN y OBJETIVO estan en distinto sector",
              (len(idx) > 0) == bool(m.plan_info.get("crosses_window")),
              f"plan cruza = {m.plan_info.get('crosses_window')}"))

    # Despegue: llego a 0.5 m sobre ORIGEN antes de avanzar
    hover = res.origin + np.array([0, 0, P.mission.takeoff_height])
    i_go = next((i for i, x in enumerate(ph) if x is Phase.TO_GOAL), None)
    if i_go is None:
        C.append(("Llega a TO_GOAL", False, "nunca termino el despegue"))
        _finish(res, expect)
        return
    e_to = np.linalg.norm(p[i_go] - hover)
    C.append(("Despegue: a 0.50 m sobre ORIGEN antes de avanzar", e_to < P.mission.position_tol,
              f"error al pasar a TO_GOAL = {e_to:.3f} m"))

    # Altura minima en crucero
    zmin = float(np.min(p[cruise, 2]))
    C.append(("Altura minima en crucero", zmin >= P.mission.min_flight_height - tol_h,
              f"z min = {zmin:.3f} m (min {P.mission.min_flight_height}, tolerancia {tol_h})"))

    # Permanencia en el OBJETIVO
    hv = np.array([x is Phase.HOVER_GOAL for x in ph])
    th = t[hv]
    err_h = np.linalg.norm(p[hv] - np.asarray(P.mission.goal), axis=1)
    C.append(("Permanencia >= 2 s estable en OBJETIVO",
              (th[-1] - th[0]) >= P.mission.hover_time - 1e-6,
              f"{th[-1] - th[0]:.2f} s, error max {err_h.max():.3f} m"))

    # Aterrizaje en ORIGEN
    e_land = float(np.linalg.norm(p[-1] - res.origin))
    C.append(("Aterriza en ORIGEN", e_land < 0.10, f"error final = {e_land:.3f} m"))
    C.append(("Duracion total", True, f"{t[-1]:.1f} s"))
    _finish(res, expect)


def _finish(res, expect):
    xf = set(expect.get("xfail", []))
    res.checks = [(n, bool(ok) if n not in xf else ("XFAIL" if not ok else True), d)
                  for n, ok, d in res.checks]
    res.passed = all(ok is True or ok == "XFAIL" for _, ok, _ in res.checks)


def print_report(res: SimResult) -> None:
    print(f"\n=== {res.name} === {res.description}")
    for name, ok, det in res.checks:
        tag = "OK " if ok is True else ("FALLA esperada" if ok == "XFAIL" else "FALLA")
        print(f"  [{tag}] {name}: {det}")
    print(f"  -> {'PASA' if res.passed else 'NO PASA'}")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("scenarios", nargs="+")
    ap.add_argument("--plot", action="store_true")
    ap.add_argument("--anim", action="store_true")
    ap.add_argument("--out", default=str(ROOT / "out"))
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args(argv)
    Path(a.out).mkdir(parents=True, exist_ok=True)
    allok = True
    for s in a.scenarios:
        res = run_scenario(s, quiet=a.quiet)
        print_report(res)
        allok &= res.passed
        if a.plot or a.anim:
            import matplotlib
            matplotlib.use("Agg")      # solo archivos, sin ventana
            from sim import viz
            if a.plot:
                print("  figura:", viz.plot_result(res, Path(a.out) / f"{res.name}.png"))
            if a.anim:
                print("  animacion:", viz.animate_result(res, Path(a.out) / f"{res.name}.mp4"))
    return 0 if allok else 1


if __name__ == "__main__":
    sys.exit(main())
