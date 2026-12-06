"""
params.py -- Carga de parametros desde YAML a dataclasses tipadas.

La idea: TODO valor de la consigna vive en config/params.yaml. Un escenario de
simulacion puede pisar solo algunas claves (merge profundo).
"""

from __future__ import annotations

import copy
from dataclasses import dataclass, field, fields, is_dataclass
from pathlib import Path
from typing import Any

import yaml


@dataclass
class ArenaParams:
    x_lim: list = field(default_factory=lambda: [-2.0, 2.0])
    y_lim: list = field(default_factory=lambda: [-2.0, 2.0])
    z_lim: list = field(default_factory=lambda: [0.0, 2.0])
    plan_margin: float = 0.15


@dataclass
class WallParams:
    thickness: float = 0.05
    window_radius: float = 0.25
    clearance: float = 0.30
    normal_axis: str = "x"
    default_position: list = field(default_factory=lambda: [0.0, 0.0, 1.0])
    default_quaternion_xyzw: list = field(default_factory=lambda: [0.0, 0.0, 0.0, 1.0])


@dataclass
class DroneParams:
    radius: float = 0.06


@dataclass
class MissionParams:
    goal: list = field(default_factory=lambda: [1.3, 0.8, 1.0])
    takeoff_height: float = 0.5
    min_flight_height: float = 0.5
    hover_time: float = 2.0
    position_tol: float = 0.06
    settle_time: float = 0.3
    land_cutoff_height: float = 0.04
    takeoff_land_mode: str = "planner"


@dataclass
class PlannerParams:
    v_max: float = 0.5
    a_max: float = 0.6
    v_max_vertical: float = 0.3
    min_segment_time: float = 1.0
    window_approach_extra: float = 0.10
    window_min_margin: float = 0.05


@dataclass
class FollowerParams:
    rate_hz: float = 50.0
    mode: str = "velocity"
    kp: float = 1.5
    accel_ff_time: float = 0.25
    v_cmd_max: float = 0.8


@dataclass
class SafetyParams:
    pose_timeout: float = 0.2
    min_inter_drone_distance: float = 0.15
    bounds_tolerance: float = 0.05
    max_tracking_error: float = 0.4
    emergency_land_speed: float = 0.3
    escape_wall_before_landing: bool = True
    escape_speed: float = 0.3


@dataclass
class Params:
    arena: ArenaParams = field(default_factory=ArenaParams)
    wall: WallParams = field(default_factory=WallParams)
    drone: DroneParams = field(default_factory=DroneParams)
    mission: MissionParams = field(default_factory=MissionParams)
    planner: PlannerParams = field(default_factory=PlannerParams)
    follower: FollowerParams = field(default_factory=FollowerParams)
    safety: SafetyParams = field(default_factory=SafetyParams)


# --------------------------------------------------------------------------
def deep_merge(base: dict, override: dict) -> dict:
    """Merge recursivo: override pisa a base solo en las claves que trae."""
    out = copy.deepcopy(base)
    for k, v in (override or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = deep_merge(out[k], v)
        else:
            out[k] = copy.deepcopy(v)
    return out


def _build(cls, data: dict):
    """Construye una dataclass anidada; rechaza claves desconocidas (atrapa typos)."""
    kwargs = {}
    known = {f.name: f for f in fields(cls)}
    for k, v in (data or {}).items():
        if k not in known:
            raise KeyError(f"Parametro desconocido '{k}' en {cls.__name__}")
        default = known[k].default_factory() if callable(known[k].default_factory) else None
        if is_dataclass(default):
            kwargs[k] = _build(type(default), v)
        else:
            kwargs[k] = v
    return cls(**kwargs)


def params_from_dict(data: dict) -> Params:
    return _build(Params, data)


def load_yaml(path) -> dict:
    with open(Path(path), "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def load_params(path=None, override: dict | None = None) -> Params:
    data = load_yaml(path) if path else {}
    if override:
        data = deep_merge(data, override)
    return params_from_dict(data)
