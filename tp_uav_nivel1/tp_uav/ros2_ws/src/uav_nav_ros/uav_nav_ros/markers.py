"""
markers -- Marcadores de RViz: ENTORNO, PARED (con el agujero), VENTANA,
trayectoria planificada, referencia, estela del CF y etapa de la mision.
"""

from itertools import product

import numpy as np
from geometry_msgs.msg import Point
from std_msgs.msg import ColorRGBA
from visualization_msgs.msg import Marker


def _pt(p):
    return Point(x=float(p[0]), y=float(p[1]), z=float(p[2]))


def _marker(ns, mid, mtype, frame, stamp, rgba, scale=(0.02, 0.02, 0.02)):
    m = Marker()
    m.header.frame_id = frame
    m.header.stamp = stamp
    m.ns = ns
    m.id = mid
    m.type = mtype
    m.action = Marker.ADD
    m.pose.orientation.w = 1.0
    m.scale.x, m.scale.y, m.scale.z = map(float, scale)
    m.color = ColorRGBA(r=float(rgba[0]), g=float(rgba[1]), b=float(rgba[2]), a=float(rgba[3]))
    return m


def _deleted(ns, mid, frame, stamp):
    m = Marker()
    m.header.frame_id = frame
    m.header.stamp = stamp
    m.ns = ns
    m.id = mid
    m.action = Marker.DELETE
    return m


# ---------------------------------------------------------------- estaticos
def arena_marker(arena, frame, stamp):
    m = _marker('entorno', 0, Marker.LINE_LIST, frame, stamp, (0.7, 0.7, 0.7, 1.0),
                (0.01, 0, 0))
    corners = [np.array(c) for c in product(*zip(arena.lo, arena.hi))]
    for a in corners:
        for b in corners:
            if np.sum(a != b) == 1 and np.all(a <= b):
                m.points += [_pt(a), _pt(b)]
    return m


def _plane_triangles(center, u, w, arena, hole_radius, step=0.05):
    """
    Triangulos de un plano (por center, generado por u, w) recortado a la caja
    del ENTORNO y con un agujero circular de radio hole_radius. Los cuadraditos
    seguidos de cada fila se juntan en un rectangulo (antes eran ~19000 puntos
    y armarlos tardaba ~0.9 s, trabando el nodo de la mision).
    """
    s = np.arange(-3.0, 3.0, step) + step / 2
    h = step / 2
    pts = []
    for b in s:
        C = center + s[:, None] * u + b * w
        keep = np.all((C >= arena.lo) & (C <= arena.hi), axis=1) & (np.hypot(s, b) >= hole_radius)
        idx = np.flatnonzero(keep)
        if idx.size == 0:
            continue
        cut = np.flatnonzero(np.diff(idx) > 1)
        for i0, i1 in zip(np.r_[idx[0], idx[cut + 1]], np.r_[idx[cut], idx[-1]]):
            a0, a1 = s[i0] - h, s[i1] + h
            p00 = center + a0 * u + (b - h) * w
            p10 = center + a1 * u + (b - h) * w
            p11 = center + a1 * u + (b + h) * w
            p01 = center + a0 * u + (b + h) * w
            pts += [_pt(p00), _pt(p10), _pt(p11), _pt(p00), _pt(p11), _pt(p01)]
    return pts


def wall_markers(geom, arena, frame, stamp, clearance=None, step=0.05):
    """
    PARED recortada a la caja y sin la ventana, aro de la VENTANA y, si se pasa
    clearance (D_P), los dos planos a +-D_P que limitan la zona donde el CF no
    puede estar salvo pasando por la ventana (ningun waypoint puede caer ahi).
    """
    u, w = geom.plane_basis()
    wall = _marker('pared', 0, Marker.TRIANGLE_LIST, frame, stamp, (0.55, 0.35, 0.2, 0.55),
                   (1, 1, 1))
    wall.points = _plane_triangles(geom.t, u, w, arena, geom.radius, step)

    ring = _marker('ventana', 0, Marker.LINE_STRIP, frame, stamp, (0.9, 0.1, 0.1, 1.0),
                   (0.015, 0, 0))
    for th in np.linspace(0, 2 * np.pi, 64):
        ring.points.append(_pt(geom.t + geom.radius * (np.cos(th) * u + np.sin(th) * w)))
    out = [wall, ring]

    if clearance:
        zone = _marker('zona_D_P', 0, Marker.TRIANGLE_LIST, frame, stamp, (1.0, 0.3, 0.3, 0.12),
                       (1, 1, 1))
        for sgn in (+1, -1):
            zone.points += _plane_triangles(geom.t + sgn * clearance * geom.n, u, w, arena,
                                            geom.radius, 2 * step)
        out.append(zone)
    return out


def goal_marker(goal, frame, stamp):
    m = _marker('objetivo', 0, Marker.SPHERE, frame, stamp, (0.6, 0.2, 0.8, 0.8),
                (0.08, 0.08, 0.08))
    m.pose.position = _pt(goal)
    return m


def plan_preview_markers(points, frame, stamp, error=None):
    """
    Plan COMPLETO (despegue, ida, vuelta, aterrizaje) como linea verde con los
    waypoints marcados. Se ve antes de despegar y queda durante el vuelo para
    comparar con la estela.
    Si el plan es invalido NO se dibuja ningun camino (no hay camino: una linea
    recta daba la idea equivocada de que habia intentado ir en diagonal); se
    marca el OBJETIVO en rojo con el motivo al lado, un renglon por problema.
    """
    if points is None or len(points) < 1:
        return [_deleted('plan_completo', i, frame, stamp) for i in range(3)]
    if error:
        goal = np.asarray(points[-1], float)
        dot = _marker('plan_completo', 1, Marker.SPHERE, frame, stamp,
                      (1.0, 0.15, 0.15, 0.9), (0.12, 0.12, 0.12))
        dot.pose.position = _pt(goal)
        txt = _marker('plan_completo', 2, Marker.TEXT_VIEW_FACING, frame, stamp,
                      (1.0, 0.35, 0.35, 1.0), (0, 0, 0.07))
        lines = [e.strip() for e in error.replace('No se puede cruzar la ventana: ', '').split(';')]
        txt.text = 'PLAN INVALIDO\n' + '\n'.join(lines)
        txt.pose.position = _pt(goal + np.array([0.0, 0.0, 0.15 + 0.08 * len(lines)]))
        return [_deleted('plan_completo', 0, frame, stamp), dot, txt]

    line = _marker('plan_completo', 0, Marker.LINE_STRIP, frame, stamp,
                   (0.2, 0.9, 0.3, 0.9), (0.012, 0, 0))
    line.points = [_pt(p) for p in points]
    dots = _marker('plan_completo', 1, Marker.SPHERE_LIST, frame, stamp,
                   (0.2, 0.9, 0.3, 1.0), (0.04, 0.04, 0.04))
    dots.points = [_pt(p) for p in points]
    return [line, dots, _deleted('plan_completo', 2, frame, stamp)]


# ---------------------------------------------------------------- dinamicos
def path_marker(waypoints, frame, stamp):
    if waypoints is None or len(waypoints) < 2:
        return _deleted('plan', 0, frame, stamp)
    m = _marker('plan', 0, Marker.LINE_STRIP, frame, stamp, (1.0, 1.0, 1.0, 0.8), (0.01, 0, 0))
    m.points = [_pt(p) for p in waypoints]
    return m


def ref_marker(p_ref, frame, stamp):
    if p_ref is None:
        return _deleted('referencia', 0, frame, stamp)
    m = _marker('referencia', 0, Marker.SPHERE, frame, stamp, (1.0, 0.6, 0.0, 1.0),
                (0.05, 0.05, 0.05))
    m.pose.position = _pt(p_ref)
    return m


def trail_marker(points, frame, stamp):
    if len(points) < 2:
        return _deleted('estela', 0, frame, stamp)
    m = _marker('estela', 0, Marker.LINE_STRIP, frame, stamp, (0.2, 0.6, 1.0, 1.0), (0.01, 0, 0))
    m.points = [_pt(p) for p in points]
    return m


def drone_marker(p, frame, stamp, emergency=False):
    if p is None:
        return _deleted('cf', 0, frame, stamp)
    color = (1.0, 0.1, 0.1, 1.0) if emergency else (0.1, 0.1, 0.1, 1.0)
    m = _marker('cf', 0, Marker.CYLINDER, frame, stamp, color, (0.12, 0.12, 0.03))
    m.pose.position = _pt(p)
    return m


def text_marker(p, text, frame, stamp, emergency=False):
    if p is None:
        return _deleted('etapa', 0, frame, stamp)
    color = (1.0, 0.2, 0.2, 1.0) if emergency else (1.0, 1.0, 1.0, 1.0)
    m = _marker('etapa', 0, Marker.TEXT_VIEW_FACING, frame, stamp, color, (0, 0, 0.12))
    m.pose.position = _pt(np.asarray(p) + np.array([0.0, 0.0, 0.25]))
    m.text = text
    return m
