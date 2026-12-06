"""
mission.py -- Maquina de estados de la mision (Nivel 1: un CF).

  WAIT_INPUTS --(pose + T_v + plan valido)--> TAKEOFF --(estable a 0.5 m)--> TO_GOAL
  TO_GOAL --(llego y estable)--> HOVER_GOAL --(2 s estable)--> TO_HOME
  TO_HOME --(llego y estable)--> LAND --(z < corte)--> DONE
  cualquier etapa en vuelo --(evento de seguridad)--> EMERGENCY
  WAIT_INPUTS --(plan invalido)--> ABORTED  (nunca despega)

takeoff_land_mode:
  planner     despegue/aterrizaje con nuestras trayectorias
  high_level  takeoff()/land() del CF
  lab         estacion terrena del LINAR: el CF ya esta en el aire (lo despego
              cfgs takeoff) y aterriza la estacion cuando dejamos de publicar.
              ORIGEN = (x, y actuales, ground_z) con ground_z = /cfN/pad_z0.

Se usa igual en simulacion y en ROS 2:
  on_pose(stamp, p)        <- callback del topico de pose del CF
  on_wall(geom)            <- callback del topico de T_v (o default)
  step(t)                  <- timer a follower.rate_hz
"""

from __future__ import annotations

from enum import Enum

import numpy as np

from .follower import TrajectoryFollower
from .geometry import Arena, WallWindow
from .planner import HoldReference, MissionPlanner, PlanningError
from .safety import SafetyMonitor


class Phase(Enum):
    WAIT_INPUTS = "espera"
    TAKEOFF = "despegue"
    TO_GOAL = "hacia objetivo"
    HOVER_GOAL = "permanencia"
    TO_HOME = "retorno"
    LAND = "aterrizaje"
    DONE = "terminada"
    EMERGENCY = "emergencia"
    ABORTED = "abortada"


FLYING = {Phase.TAKEOFF, Phase.TO_GOAL, Phase.HOVER_GOAL, Phase.TO_HOME, Phase.LAND}


class Mission:
    def __init__(self, P, cf, name: str = "cf1", log=print):
        self.P, self.cf, self.name, self._print = P, cf, name, log
        self.arena = Arena.from_params(P.arena)
        self.geom: WallWindow | None = None
        self.follower = TrajectoryFollower(P.follower)
        self.phase = Phase.WAIT_INPUTS
        self.events: list[tuple[float, str]] = []
        # estado
        self.pose_stamp: float | None = None
        self.p: np.ndarray | None = None
        self.origin: np.ndarray | None = None
        self.goal = np.asarray(P.mission.goal, float)
        self.ref = None              # referencia activa (Trajectory o HoldReference)
        self.ref_p: np.ndarray | None = None
        self.last_cmd = None
        self._settle_t0: float | None = None
        self._hover_t0: float | None = None
        self.phase_start: dict[Phase, float] = {}
        self.emergency: list = []
        self._escape_until: float | None = None
        self.planner: MissionPlanner | None = None
        self.plan_info: dict = {}
        # Altura del piso bajo el CF (modo lab: el CF arranca en el aire y el
        # ORIGEN es el punto del piso debajo de el). None = la pose al arrancar.
        self.ground_z: float | None = None
        self.max_track_err = 0.0     # mayor |p - p_ref| en crucero (informativo)

    # ------------------------------------------------------------------ io
    def log(self, t: float, msg: str) -> None:
        self.events.append((t, msg))
        self._print(f"[{t:7.2f} s] {msg}")

    def on_pose(self, stamp: float, p) -> None:
        self.pose_stamp, self.p = float(stamp), np.asarray(p, float)

    def on_wall(self, geom: WallWindow) -> None:
        self.geom = geom

    def set_goal(self, goal) -> None:
        if self.phase is not Phase.WAIT_INPUTS:
            raise RuntimeError("El objetivo solo se puede cambiar antes de despegar")
        self.goal = np.asarray(goal, float)

    # ------------------------------------------------------------ helpers
    def _enter(self, t: float, phase: Phase, msg: str = "") -> None:
        self.phase = phase
        self.phase_start[phase] = t
        self._settle_t0 = None
        self.log(t, f"-> {phase.name}" + (f": {msg}" if msg else ""))

    def _settled(self, t: float, target) -> bool:
        """True cuando el error a `target` estuvo < tol durante settle_time."""
        mp = self.P.mission
        if np.linalg.norm(self.p - target) < mp.position_tol:
            if self._settle_t0 is None:
                self._settle_t0 = t
            return t - self._settle_t0 >= mp.settle_time
        self._settle_t0 = None
        return False

    def _hl(self) -> bool:
        """Despegue y aterrizaje los hace otro (el CF a bordo o la estacion)."""
        return self.P.mission.takeoff_land_mode in ("high_level", "lab")

    def origin_from(self, p) -> np.ndarray:
        o = np.asarray(p, float).copy()
        if self.ground_z is not None:
            o[2] = self.ground_z
        return o

    def _track(self, t: float) -> None:
        cmd = self.follower.compute(t, self.p, self.ref)
        self.ref_p = cmd.p_ref
        self.last_cmd = cmd
        if self.phase in (Phase.TO_GOAL, Phase.HOVER_GOAL, Phase.TO_HOME):
            self.max_track_err = max(self.max_track_err,
                                     float(np.linalg.norm(self.p - cmd.p_ref)))
        if cmd.kind == "velocity":
            self.cf.send_velocity_world(cmd.value)
        elif cmd.kind == "full_state":
            self.cf.send_full_state(cmd.p_ref, cmd.v_ref, cmd.a_ref)
        else:
            self.cf.send_position(cmd.value)

    def _trigger_emergency(self, t: float, events) -> None:
        self.emergency = list(events)
        for e in events:
            self.log(t, str(e))           # "Reportar en pantalla el motivo"
        sp = self.P.safety
        esc = self._escape_point()
        if sp.escape_wall_before_landing and esc is not None:
            dist = float(np.linalg.norm(esc - self.p))
            T = max(1.875 * dist / sp.escape_speed, 0.5)
            self.cf.go_to(esc, T)
            self._escape_until = t + T
            self._enter(t, Phase.EMERGENCY, f"cerca de la PARED: escape a {np.round(esc, 2)} "
                                            f"({T:.1f} s) y despues aterrizaje")
        else:
            self.cf.emergency_land(sp.emergency_land_speed)
            self._enter(t, Phase.EMERGENCY, "aterrizaje inmediato")

    def _escape_point(self):
        """
        Si el CF esta a menos de D_P de la pared, devuelve el punto sobre la normal
        (mismo rho, mismo lado que el mas cercano) a distancia D_P. Si no, None.
        Moverse a lo largo de n no cambia rho: si estaba dentro del tubo de la
        ventana, sigue dentro durante todo el escape.
        """
        if self.geom is None or self.p is None:
            return None
        d = self.geom.signed_distance(self.p)
        D = self.P.wall.clearance
        if abs(d) >= D:
            return None
        s = 1.0 if d >= 0 else -1.0
        return self.p + (s * D - d) * self.geom.n

    # --------------------------------------------------------------- step
    def step(self, t: float) -> None:
        if self.phase is Phase.EMERGENCY and self._escape_until is not None \
                and t >= self._escape_until:
            self._escape_until = None
            self.cf.emergency_land(self.P.safety.emergency_land_speed)
            self.log(t, "escape terminado -> aterrizaje")
        if self.phase in (Phase.DONE, Phase.EMERGENCY, Phase.ABORTED):
            return

        if self.phase is Phase.WAIT_INPUTS:
            self._step_wait(t)
            return

        # --- seguridad primero -------------------------------------------
        hl = self._hl() and self.phase in (Phase.TAKEOFF, Phase.LAND)
        refs = {self.name: None if hl else self.ref_p}
        ev = SafetyMonitor(self.P, self.arena, self.geom).check(
            t, {self.name: (self.pose_stamp, self.p)}, refs)
        if ev:
            self._trigger_emergency(t, ev)
            return

        getattr(self, f"_step_{self.phase.name.lower()}")(t)

    # ------------------------------------------------------------- etapas
    def _step_wait(self, t: float) -> None:
        if self.p is None or self.geom is None:
            return
        self.origin = self.origin_from(self.p)
        self.planner = MissionPlanner(self.P, self.geom, self.arena)
        hover = self.planner.hover_point(self.origin)
        try:  # validamos AMBOS tramos antes de despegar
            _, info_go = self.planner.cruise(hover, self.goal, t, "ida")
            self.planner.cruise(self.goal, hover, t, "vuelta")
        except PlanningError as e:
            self.log(t, f"PLAN INVALIDO, no se despega: {e}")
            self._enter(t, Phase.ABORTED)
            return
        self.plan_info = info_go
        self.log(t, f"ORIGEN={np.round(self.origin, 3)} OBJETIVO={np.round(self.goal, 3)} "
                    f"cruza ventana={info_go['crosses_window']}")
        self._start_takeoff(t)

    def _start_takeoff(self, t: float) -> None:
        mp = self.P.mission
        if self._hl():
            T = mp.takeoff_height / self.P.planner.v_max_vertical * 1.875
            self.cf.takeoff(self.origin[2] + mp.takeoff_height, T)
            self.ref, self.ref_p = None, self.planner.hover_point(self.origin)
        else:
            self.ref = self.planner.takeoff(self.origin, t)
        self._enter(t, Phase.TAKEOFF)

    def _step_takeoff(self, t: float) -> None:
        target = self.planner.hover_point(self.origin)
        if self.ref is not None:
            self._track(t)
            done_time = t >= self.ref.t_end
        else:
            done_time = True
        if done_time and self._settled(t, target):
            self.ref, _ = self.planner.cruise(target, self.goal, t, "ida")
            self._enter(t, Phase.TO_GOAL, f"duracion {self.ref.t_end - t:.1f} s")

    def _step_to_goal(self, t: float) -> None:
        self._track(t)
        if t >= self.ref.t_end and self._settled(t, self.goal):
            self.ref = HoldReference(self.goal.copy())
            self._hover_t0 = None
            self._enter(t, Phase.HOVER_GOAL)

    def _step_hover_goal(self, t: float) -> None:
        self._track(t)
        mp = self.P.mission
        if np.linalg.norm(self.p - self.goal) < mp.position_tol:
            if self._hover_t0 is None:
                self._hover_t0 = t
            if t - self._hover_t0 >= mp.hover_time:
                hover = self.planner.hover_point(self.origin)
                self.ref, _ = self.planner.cruise(self.goal, hover, t, "vuelta")
                self._enter(t, Phase.TO_HOME, f"estable {t - self._hover_t0:.2f} s en OBJETIVO")
        elif self._hover_t0 is not None:
            self.log(t, "se salio de tolerancia en OBJETIVO: reinicia el conteo de 2 s")
            self._hover_t0 = None

    def _step_to_home(self, t: float) -> None:
        self._track(t)
        hover = self.planner.hover_point(self.origin)
        if t >= self.ref.t_end and self._settled(t, hover):
            if self._hl():
                T = self.P.mission.takeoff_height / self.P.planner.v_max_vertical * 1.875
                self.cf.land(self.origin[2], T)
                self.ref, self.ref_p = None, self.origin.copy()
            else:
                self.ref = self.planner.land(self.origin, t)
            self._enter(t, Phase.LAND)

    def _step_land(self, t: float) -> None:
        if self.ref is not None:
            self._track(t)
            done_time = t >= self.ref.t_end
        else:
            done_time = True
        if done_time and self.p[2] - self.origin[2] < self.P.mission.land_cutoff_height:
            self.cf.stop()
            self._enter(t, Phase.DONE, f"error final {np.linalg.norm(self.p - self.origin):.3f} m, "
                                       f"error de seguimiento max {self.max_track_err:.3f} m")
