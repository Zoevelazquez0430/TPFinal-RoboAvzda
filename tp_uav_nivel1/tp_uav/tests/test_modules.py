"""
Tests por modulo. Correr desde la raiz:  python -m pytest -q
"""

import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from uav_nav.follower import TrajectoryFollower  # noqa: E402
from uav_nav.geometry import Arena, R_from_quat_xyzw, WallWindow, quat_xyzw_from_yaw  # noqa: E402
from uav_nav.params import load_params  # noqa: E402
from uav_nav.planner import (HoldReference, PlanningError, make_trajectory,  # noqa: E402
                             plan_waypoints, validate_polyline)
from uav_nav.safety import SafetyMonitor  # noqa: E402

P0 = load_params(ROOT / "config" / "params.yaml")


def wall(t=(0, 0, 1.0), yaw=0.0, P=P0):
    return WallWindow(t, R_from_quat_xyzw(quat_xyzw_from_yaw(yaw)), P.wall.thickness,
                      P.wall.window_radius, P.wall.normal_axis)


ARENA = Arena.from_params(P0.arena)


# ---------------------------------------------------------------- geometria
class TestGeometry:
    def test_quat_identity_and_yaw(self):
        assert np.allclose(R_from_quat_xyzw([0, 0, 0, 1]), np.eye(3))
        R = R_from_quat_xyzw(quat_xyzw_from_yaw(np.pi / 2))
        assert np.allclose(R @ [1, 0, 0], [0, 1, 0])

    def test_quat_is_rotation(self):
        q = np.random.default_rng(0).normal(size=4)
        R = R_from_quat_xyzw(q)
        assert np.allclose(R.T @ R, np.eye(3)) and np.isclose(np.linalg.det(R), 1)

    def test_sides_and_distances(self):
        g = wall()
        assert g.side([-1, 0, 1]) == -1 and g.side([1, 0, 1]) == 1
        assert np.isclose(g.signed_distance([0.7, 3, 0]), 0.7)
        assert np.isclose(g.radial_distance([0.3, 0.2, 1.0]), 0.2)

    def test_collision_inside_window_is_free(self):
        g = wall()
        assert not g.collides([0, 0, 1.0], 0.06)               # centro de la ventana
        assert not g.collides([0, 0.18, 1.0], 0.06)            # 0.18+0.06 <= 0.25
        assert g.collides([0, 0.20, 1.0], 0.06)                # toca el borde
        assert g.collides([0, 0, 0.5], 0.06)                   # pared maciza
        assert not g.collides([0.2, 0, 0.5], 0.06)             # lejos del espesor

    def test_rotated_wall_normal(self):
        g = wall(yaw=np.deg2rad(30))
        assert np.allclose(g.n, [np.cos(np.pi / 6), np.sin(np.pi / 6), 0])


# --------------------------------------------------------------- planificador
class TestPlanner:
    def test_same_sector_is_direct(self):
        wps, info = plan_waypoints([-1, -1, 0.5], [-1, 1, 1.2], wall(), ARENA, P0)
        assert len(wps) == 2 and not info["crosses_window"]

    def test_cross_goes_through_window_axis(self):
        g = wall()
        wps, info = plan_waypoints([-1.2, -1, 0.5], [1.3, 0.8, 1.0], g, ARENA, P0)
        assert info["crosses_window"] and len(wps) == 4
        assert np.isclose(g.radial_distance(wps[1]), 0) and np.isclose(g.radial_distance(wps[2]), 0)
        assert validate_polyline(wps, g, ARENA, P0) == []

    @pytest.mark.parametrize("goal,msg", [
        ([1.3, 0.8, 0.3], "altura minima"),
        ([2.5, 0.0, 1.0], "fuera del ENTORNO"),
        ([0.1, 1.0, 1.0], "PARED"),
    ])
    def test_invalid_goals_rejected(self, goal, msg):
        with pytest.raises(PlanningError, match=msg):
            plan_waypoints([-1.2, -1, 0.5], goal, wall(), ARENA, P0)

    def test_low_window_rejected(self):
        with pytest.raises(PlanningError, match="cruzar la ventana"):
            plan_waypoints([-1.2, -1, 0.5], [1.3, 0.8, 1.0], wall(t=(0, 0, 0.4)), ARENA, P0)

    def test_random_plans_always_valid(self):
        """Propiedad: todo plan aceptado respeta las restricciones (muestreo denso)."""
        rng = np.random.default_rng(42)
        accepted = 0
        for _ in range(400):
            g = wall(t=(rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(0.8, 1.5)),
                     yaw=rng.uniform(-np.pi, np.pi))
            a = rng.uniform([-1.85, -1.85, 0.5], [1.85, 1.85, 1.85])
            b = rng.uniform([-1.85, -1.85, 0.5], [1.85, 1.85, 1.85])
            try:
                wps, _ = plan_waypoints(a, b, g, ARENA, P0)
            except PlanningError:
                continue
            accepted += 1
            assert validate_polyline(wps, g, ARENA, P0, n_samples=80) == []
        assert accepted > 150

    def test_quintic_respects_limits(self):
        pp = P0.planner
        tr = make_trajectory([[0, 0, 0.5], [1.5, 1.0, 1.2], [1.5, 1.0, 0.6]], 0.0,
                             pp.v_max, pp.a_max, pp.min_segment_time)
        ts = np.linspace(tr.t_start, tr.t_end, 4000)
        V = np.array([np.linalg.norm(tr.sample(t)[1]) for t in ts])
        A = np.array([np.linalg.norm(tr.sample(t)[2]) for t in ts])
        assert V.max() <= pp.v_max + 1e-6 and A.max() <= pp.a_max + 1e-6
        p0, v0, a0 = tr.sample(0.0)
        p1, v1, a1 = tr.sample(tr.t_end)
        assert np.allclose(v0, 0) and np.allclose(v1, 0) and np.allclose(p1, [1.5, 1.0, 0.6])

    def test_quintic_stays_on_segment(self):
        tr = make_trajectory([[0, 0, 1], [1, 2, 1.5]], 0.0, 0.5, 0.6, 1.0)
        d = np.array([1, 2, 0.5]) / np.linalg.norm([1, 2, 0.5])
        for t in np.linspace(0, tr.t_end, 50):
            r = tr.sample(t)[0] - np.array([0, 0, 1])
            assert np.linalg.norm(r - (r @ d) * d) < 1e-12


# ------------------------------------------------------------------ seguidor
class TestFollower:
    def test_zero_error_gives_feedforward(self):
        f = TrajectoryFollower(P0.follower)
        cmd = f.compute(0.0, [1, 1, 1], HoldReference(np.array([1.0, 1.0, 1.0])))
        assert np.allclose(cmd.value, 0)

    def test_saturation(self):
        f = TrajectoryFollower(P0.follower)
        cmd = f.compute(0.0, [0, 0, 0], HoldReference(np.array([5.0, 0, 0])))
        assert np.isclose(np.linalg.norm(cmd.value), P0.follower.v_cmd_max)
        assert cmd.value[0] > 0


# ----------------------------------------------------------------- seguridad
class TestSafety:
    def mon(self):
        return SafetyMonitor(P0, ARENA, wall())

    def codes(self, t, poses, refs=None):
        return {e.code for e in self.mon().check(t, poses, refs)}

    def test_nominal_no_events(self):
        assert self.codes(1.0, {"cf1": (0.95, np.array([-1, -1, 1.0]))}) == set()

    def test_pose_timeout(self):
        assert "POSE_TIMEOUT" in self.codes(1.0, {"cf1": (0.75, np.array([-1, -1, 1.0]))})
        assert "POSE_TIMEOUT" not in self.codes(1.0, {"cf1": (0.81, np.array([-1, -1, 1.0]))})

    def test_out_of_bounds(self):
        assert "OUT_OF_BOUNDS" in self.codes(1.0, {"cf1": (1.0, np.array([2.1, 0, 1.0]))})
        assert "OUT_OF_BOUNDS" not in self.codes(1.0, {"cf1": (1.0, np.array([-1, -1, -0.01]))})

    def test_wall(self):
        assert "WALL_COLLISION" in self.codes(1.0, {"cf1": (1.0, np.array([0.0, 0.5, 1.0]))})
        assert "WALL_COLLISION" not in self.codes(1.0, {"cf1": (1.0, np.array([0.0, 0.0, 1.0]))})

    def test_inter_drone(self):
        poses = {"a": (1.0, np.array([-1, -1, 1.0])), "b": (1.0, np.array([-1, -0.9, 1.0]))}
        assert "DRONES_TOO_CLOSE" in self.codes(1.0, poses)

    def test_tracking(self):
        assert "TRACKING_ERROR" in self.codes(1.0, {"cf1": (1.0, np.array([-1, -1, 1.0]))},
                                              {"cf1": np.array([-1, -0.5, 1.0])})


# -------------------------------------------------- escenarios de simulacion
SCEN = sorted((ROOT / "sim" / "scenarios").glob("*.yaml"))


@pytest.mark.parametrize("path", SCEN, ids=[p.stem for p in SCEN])
def test_scenario(path):
    from sim.run_sim import run_scenario
    res = run_scenario(path, quiet=True)
    bad = [(n, d) for n, ok, d in res.checks if ok is not True and ok != "XFAIL"]
    assert res.passed, bad
