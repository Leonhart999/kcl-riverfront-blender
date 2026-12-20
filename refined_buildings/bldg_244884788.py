"""Refined 3D architectural model for Building #57 (OSM ID: 244884788).

Location & Real-world context:
  Irregular L-shaped plot immediately north of The Devereux public house (20 Devereux Court,
  WC2R 3JJ) and south of The George (213 Strand), fronting the west and south sides of the
  dog-leg pedestrian passage of Devereux Court, Temple, London WC2R.
  Street number and specific historic facade details of this individual plot were not
  confirmed from public web listings in this session and are inferred in late-Georgian /
  Victorian Temple legal chambers character consistent with Devereux Court and Essex Street.

LiDAR-calibrated massing (project Z = EA 1m DSM - 1.35 m):
  - Main north-south wing along Devereux Court: 4 masonry storeys + dormered dark-slate
    mansard attic, flat lead deck at Z = 25.57 m (lidar_p75 = 25.57 m).
  - East dog-leg wing adjoining The Devereux: 4 masonry storeys + lower dormered mansard
    attic, flat lead deck at Z = 25.12 m (lidar_p50 = 25.11 m).
  - Central L-elbow stair/lift headhouse pavilion rising to Z = 26.80 m (lidar_p95 = 26.79 m).
  - West mid-plot rear outshot (adjoining party wall on edge 2): lower 4-storey flat-roofed
    block at Z = 22.85 m with stone-coped parapet to Z = 23.42 m (LiDAR ~23.0-23.3 m).
  - North-west rear stepped terrace along edge 0: 3-storey terrace deck at Z = 20.45 m
    with parapet/railing and set-back 3F masonry wall + mansard along the inner line.
  - South-west stepped rear courtyard (edges 4-9): preserves every recess and setback
    without bridging.
"""
from __future__ import annotations

from math import atan2, hypot
import numpy as np
import shapely as sh
from shapely.geometry import Polygon

from refined_buildings.common import ArchMesh


def _edge_frame(p0: np.ndarray, p1: np.ndarray) -> tuple[float, float, float, float, float, float, float]:
    dx_raw = float(p1[0] - p0[0])
    dy_raw = float(p1[1] - p0[1])
    L = hypot(dx_raw, dy_raw)
    dx, dy = dx_raw / L, dy_raw / L
    nx, ny = dy, -dx
    return float(p0[0]), float(p0[1]), dx, dy, nx, ny, L


def _face_local_outward(
    mesh: ArchMesh,
    m: str,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, d: float, z0: float, z1: float,
) -> None:
    """Emit a single outward-facing (+d) quad in edge-local coordinates."""
    def P(u: float, z: float) -> tuple[float, float, float]:
        return (ox + u * dx + d * nx, oy + u * dy + d * ny, z)

    if dx * ny - dy * nx < 0:
        mesh.quad(m, P(u0, z0), P(u1, z0), P(u1, z1), P(u0, z1))
    else:
        mesh.quad(m, P(u1, z0), P(u0, z0), P(u0, z1), P(u1, z1))


def _add_wall_with_openings(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u_min: float, u_max: float,
    z_bot: float, z_top: float,
    openings: list[tuple[float, float, float, float]],
    wall_m: str,
    thickness: float = 0.30,
) -> None:
    """Build a masonry facade panel (d = -thickness..0) with true 3D cutouts for openings."""
    if u_max - u_min < 0.05 or z_top <= z_bot + 1e-4:
        return
    u_cuts = sorted({u_min, u_max} | {u for o in openings for u in (o[0], o[1]) if u_min <= u <= u_max})
    z_cuts = sorted({z_bot, z_top} | {z for o in openings for z in (o[2], o[3]) if z_bot <= z <= z_top})

    for iz in range(len(z_cuts) - 1):
        za, zb = z_cuts[iz], z_cuts[iz + 1]
        if zb - za < 1e-4:
            continue
        zm = 0.5 * (za + zb)
        for iu in range(len(u_cuts) - 1):
            ua, ub = u_cuts[iu], u_cuts[iu + 1]
            if ub - ua < 1e-4:
                continue
            um = 0.5 * (ua + ub)
            if any(o[0] <= um <= o[1] and o[2] <= zm <= o[3] for o in openings):
                continue
            mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny, ua, ub, -thickness, 0.0, za, zb)


def _add_sash_window(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z0: float, z1: float,
    *,
    is_front: bool = True,
    with_balconette: bool = False,
    with_hood: bool = False,
    with_keystone: bool = True,
    with_guard: bool = False,
    glass_m: str = "pane",
) -> None:
    """Build a recessed Georgian/Victorian double-hung timber sash window inside a wall cutout."""
    w = u1 - u0
    h = z1 - z0
    if w < 0.36 or h < 0.45:
        return

    recess = 0.24 if is_front else 0.20
    reveal_m = "stone_warm" if is_front else "trim"
    sill_m = "stone_warm" if is_front else "trim"
    lintel_m = "brick_red" if is_front else "brick"
    frame_m = "ivory"

    # Dark interior backing & outward-facing recessed glass quad (zero hidden back faces)
    jt = min(0.055, w * 0.08)
    g_d = -recess + 0.045
    _face_local_outward(mesh, "shopfront_dark", ox, oy, dx, dy, nx, ny, u0 + 0.01, u1 - 0.01, -recess + 0.01, z0 + 0.01, z1 - 0.01)
    _face_local_outward(mesh, glass_m, ox, oy, dx, dy, nx, ny, u0 + jt, u1 - jt, g_d, z0 + jt, z1 - jt)

    # Reveal surround lining (left, right, head, sill)
    mesh.box_local(reveal_m, ox, oy, dx, dy, nx, ny, u0, u0 + jt, -recess, 0.012, z0, z1)
    mesh.box_local(reveal_m, ox, oy, dx, dy, nx, ny, u1 - jt, u1, -recess, 0.012, z0, z1)
    mesh.box_local(reveal_m, ox, oy, dx, dy, nx, ny, u0 + jt, u1 - jt, -recess, 0.012, z1 - jt, z1)
    mesh.box_local(reveal_m, ox, oy, dx, dy, nx, ny, u0 + jt, u1 - jt, -recess, 0.012, z0, z0 + jt)

    # Sash frame perimeter, meeting rail, and clean Georgian mullion
    ft = 0.046
    fd0, fd1 = g_d, g_d + 0.048
    z_mid = z0 + h * 0.50
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, u0 + jt, u0 + jt + ft, fd0, fd1, z0 + jt, z1 - jt)
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, u1 - jt - ft, u1 - jt, fd0, fd1, z0 + jt, z1 - jt)
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, u0 + jt + ft, u1 - jt - ft, fd0, fd1, z0 + jt, z0 + jt + ft)
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, u0 + jt + ft, u1 - jt - ft, fd0, fd1, z1 - jt - ft, z1 - jt)
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, u0 + jt + ft, u1 - jt - ft, fd0, fd1 + 0.012, z_mid - 0.026, z_mid + 0.026)

    if is_front:
        um = 0.5 * (u0 + u1)
        mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, um - 0.016, um + 0.016, fd0, fd1, z0 + jt + ft, z1 - jt - ft)

    # Projecting stone sill
    sill_proj = 0.13 if is_front else 0.09
    mesh.box_local(sill_m, ox, oy, dx, dy, nx, ny, u0 - 0.08, u1 + 0.08, -0.02, sill_proj, z0 - 0.12, z0 + 0.015)

    # Gauged flat-arch brick lintel
    lintel_h = 0.24 if is_front else 0.18
    lintel_proj = 0.04 if is_front else 0.025
    mesh.box_local(lintel_m, ox, oy, dx, dy, nx, ny, u0 - 0.09, u1 + 0.09, -0.01, lintel_proj, z1, z1 + lintel_h)

    if with_keystone:
        um = 0.5 * (u0 + u1)
        mesh.box_local("stone_warm", ox, oy, dx, dy, nx, ny, um - 0.10, um + 0.10, 0.0, lintel_proj + 0.055, z1 - 0.03, z1 + lintel_h + 0.07)

    if with_hood:
        mesh.box_local("stone_warm", ox, oy, dx, dy, nx, ny, u0 - 0.13, u1 + 0.13, 0.0, 0.18, z1 + lintel_h + 0.01, z1 + lintel_h + 0.12)

    if with_balconette:
        mesh.box_local(sill_m, ox, oy, dx, dy, nx, ny, u0 - 0.10, u1 + 0.10, 0.0, 0.23, z0 - 0.13, z0 + 0.01)
        mesh.box_local("iron", ox, oy, dx, dy, nx, ny, u0 - 0.08, u1 + 0.08, 0.18, 0.22, z0 + 0.56, z0 + 0.60)
        mesh.box_local("iron", ox, oy, dx, dy, nx, ny, u0 - 0.08, u0 - 0.04, 0.0, 0.22, z0 + 0.56, z0 + 0.60)
        mesh.box_local("iron", ox, oy, dx, dy, nx, ny, u1 + 0.04, u1 + 0.08, 0.0, 0.22, z0 + 0.56, z0 + 0.60)
        for k in range(5):
            ub = (u0 - 0.04) + (w + 0.08) * k / 4.0
            mesh.box_local("iron", ox, oy, dx, dy, nx, ny, ub - 0.012, ub + 0.012, 0.19, 0.21, z0 + 0.01, z0 + 0.58)
    elif with_guard:
        mesh.box_local("iron", ox, oy, dx, dy, nx, ny, u0 - 0.04, u1 + 0.04, 0.09, 0.12, z0 + 0.26, z0 + 0.29)
        for k in range(4):
            ub = u0 + w * k / 3.0
            mesh.box_local("iron", ox, oy, dx, dy, nx, ny, ub - 0.011, ub + 0.011, 0.095, 0.115, z0 + 0.01, z0 + 0.28)


def _add_chambers_doorway(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z_base: float, z_thresh: float, z_top: float,
    *,
    is_main: bool = True,
) -> None:
    """Build a recessed Temple legal chambers doorway with classical stone surround and fanlight."""
    w = u1 - u0
    um = 0.5 * (u0 + u1)
    recess = 0.26 if is_main else 0.22
    z_door_top = z_top - 0.58

    step_proj = 0.28 if is_main else 0.18
    mesh.box_local("granite_dark", ox, oy, dx, dy, nx, ny, u0 - 0.12, u1 + 0.12, -recess, step_proj, z_base, z_thresh)
    if is_main:
        mesh.box_local("granite_dark", ox, oy, dx, dy, nx, ny, u0 - 0.18, u1 + 0.18, 0.0, step_proj + 0.16, z_base, z_thresh - 0.16)

    mesh.box_local("stone_warm", ox, oy, dx, dy, nx, ny, u0, u0 + 0.08, -recess, 0.02, z_thresh, z_top)
    mesh.box_local("stone_warm", ox, oy, dx, dy, nx, ny, u1 - 0.08, u1, -recess, 0.02, z_thresh, z_top)
    mesh.box_local("stone_warm", ox, oy, dx, dy, nx, ny, u0 + 0.08, u1 - 0.08, -recess, 0.02, z_top - 0.07, z_top)

    du0, du1 = u0 + 0.08, u1 - 0.08
    mesh.box_local("timber_dark", ox, oy, dx, dy, nx, ny, du0, du1, -recess, -recess + 0.06, z_thresh, z_door_top)
    if is_main and w >= 1.25:
        for pu0, pu1 in ((du0 + 0.09, um - 0.05), (um + 0.05, du1 - 0.09)):
            _face_local_outward(mesh, "window_warm", ox, oy, dx, dy, nx, ny, pu0 + 0.02, pu1 - 0.02, -recess + 0.068, z_thresh + 1.12, z_door_top - 0.14)
        mesh.box_local("gold", ox, oy, dx, dy, nx, ny, um - 0.09, um - 0.04, -recess + 0.06, -recess + 0.095, z_thresh + 0.96, z_thresh + 1.04)
        mesh.box_local("gold", ox, oy, dx, dy, nx, ny, um + 0.04, um + 0.09, -recess + 0.06, -recess + 0.095, z_thresh + 0.96, z_thresh + 1.04)
    else:
        mesh.box_local("gold", ox, oy, dx, dy, nx, ny, du1 - 0.18, du1 - 0.11, -recess + 0.06, -recess + 0.095, z_thresh + 0.96, z_thresh + 1.03)

    mesh.box_local("ivory", ox, oy, dx, dy, nx, ny, du0, du1, -recess + 0.02, -recess + 0.09, z_door_top, z_door_top + 0.08)
    _face_local_outward(mesh, "window_warm", ox, oy, dx, dy, nx, ny, du0 + 0.02, du1 - 0.02, -recess + 0.045, z_door_top + 0.08, z_top - 0.07)
    for k in (1, 2):
        ub = du0 + (du1 - du0) * k / 3.0
        mesh.box_local("ivory", ox, oy, dx, dy, nx, ny, ub - 0.015, ub + 0.015, -recess + 0.045, -recess + 0.075, z_door_top + 0.08, z_top - 0.07)

    if is_main:
        pw = 0.24
        mesh.pilaster(ox, oy, dx, dy, nx, ny, u0 - pw * 0.5, z_thresh, z_top + 0.04, width=pw, proj=0.14, m="stone_warm", base_h=0.35, cap_h=0.28)
        mesh.pilaster(ox, oy, dx, dy, nx, ny, u1 + pw * 0.5, z_thresh, z_top + 0.04, width=pw, proj=0.14, m="stone_warm", base_h=0.35, cap_h=0.28)
        mesh.box_local("stone_warm", ox, oy, dx, dy, nx, ny, u0 - pw - 0.04, u1 + pw + 0.04, -0.02, 0.22, z_top + 0.02, z_top + 0.24)
        mesh.box_local("stone_warm", ox, oy, dx, dy, nx, ny, u0 - pw - 0.12, u1 + pw + 0.12, -0.02, 0.38, z_top + 0.24, z_top + 0.40)
        mesh.box_local("gold", ox, oy, dx, dy, nx, ny, u1 + pw + 0.12, u1 + pw + 0.54, 0.0, 0.038, z_thresh + 1.05, z_thresh + 1.62)
    else:
        mesh.box_local("stone_warm", ox, oy, dx, dy, nx, ny, u0 - 0.14, u0, -0.01, 0.09, z_thresh, z_top + 0.04)
        mesh.box_local("stone_warm", ox, oy, dx, dy, nx, ny, u1, u1 + 0.14, -0.01, 0.09, z_thresh, z_top + 0.04)
        mesh.box_local("stone_warm", ox, oy, dx, dy, nx, ny, u0 - 0.18, u1 + 0.18, -0.02, 0.22, z_top + 0.02, z_top + 0.22)


def _add_rear_door(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z_base: float, z_thresh: float, z_top: float,
) -> None:
    """Build a simple recessed rear courtyard service doorway."""
    recess = 0.20
    mesh.box_local("granite_dark", ox, oy, dx, dy, nx, ny, u0 - 0.06, u1 + 0.06, -recess, 0.14, z_base, z_thresh)
    mesh.box_local("trim", ox, oy, dx, dy, nx, ny, u0, u0 + 0.06, -recess, 0.015, z_thresh, z_top)
    mesh.box_local("trim", ox, oy, dx, dy, nx, ny, u1 - 0.06, u1, -recess, 0.015, z_thresh, z_top)
    mesh.box_local("trim", ox, oy, dx, dy, nx, ny, u0 + 0.06, u1 - 0.06, -recess, 0.015, z_top - 0.06, z_top)
    mesh.box_local("timber_dark", ox, oy, dx, dy, nx, ny, u0 + 0.06, u1 - 0.06, -recess, -recess + 0.05, z_thresh, z_top - 0.06)
    mesh.box_local("brick", ox, oy, dx, dy, nx, ny, u0 - 0.08, u1 + 0.08, -0.01, 0.03, z_top, z_top + 0.20)


def _add_downpipe(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u: float, z0: float, z1: float,
) -> None:
    """Add a vertical cast-iron rainwater downpipe and hopper on a rear courtyard wall."""
    px = ox + u * dx + 0.08 * nx
    py = oy + u * dy + 0.08 * ny
    mesh.cylinder("iron", px, py, z0, 0.048, 0.048, z1 - z0, n=6)
    mesh.box_local("iron", ox, oy, dx, dy, nx, ny, u - 0.11, u + 0.11, 0.01, 0.17, z1 - 0.22, z1 + 0.02)


def _add_roof_dormer(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    uc: float, z0: float, z_roof: float, slope_inset: float,
    width: float = 1.24, height: float = 1.48,
) -> None:
    """Build a lead-cheeked mansard dormer set cleanly behind the parapet line."""
    hw = width * 0.5
    d_front = -0.34
    d_back = -min(slope_inset + 0.15, 1.48)
    if d_front <= d_back + 0.25:
        d_back = d_front - 0.65
    z1 = min(z0 + height, z_roof - 0.14)
    if z1 - z0 < 0.70:
        return

    mesh.box_local("lead", ox, oy, dx, dy, nx, ny, uc - hw, uc + hw, d_back, d_front, z0, z1, top_m="lead")
    mesh.box_local("lead", ox, oy, dx, dy, nx, ny, uc - hw - 0.07, uc + hw + 0.07, d_back - 0.04, d_front + 0.08, z1, z1 + 0.11)
    mesh.box_local("lead", ox, oy, dx, dy, nx, ny, uc - hw * 0.62, uc + hw * 0.62, d_back, d_front + 0.05, z1 + 0.11, z1 + 0.23)
    _face_local_outward(mesh, "pane", ox, oy, dx, dy, nx, ny, uc - hw + 0.12, uc + hw - 0.12, d_front + 0.012, z0 + 0.12, z1 - 0.12)
    mesh.box_local("ivory", ox, oy, dx, dy, nx, ny, uc - hw + 0.08, uc - hw + 0.13, d_front, d_front + 0.04, z0 + 0.10, z1 - 0.10)
    mesh.box_local("ivory", ox, oy, dx, dy, nx, ny, uc + hw - 0.13, uc + hw - 0.08, d_front, d_front + 0.04, z0 + 0.10, z1 - 0.10)
    mesh.box_local("ivory", ox, oy, dx, dy, nx, ny, uc - 0.02, uc + 0.02, d_front + 0.005, d_front + 0.042, z0 + 0.12, z1 - 0.12)
    zm = 0.5 * (z0 + z1)
    mesh.box_local("ivory", ox, oy, dx, dy, nx, ny, uc - hw + 0.12, uc + hw - 0.12, d_front + 0.005, d_front + 0.042, zm - 0.02, zm + 0.02)


def _add_skylight(
    mesh: ArchMesh,
    cx: float, cy: float, z_deck: float,
    l: float, w: float, ang: float,
) -> None:
    """Build a pitched glazed roof lantern skylight on a flat lead deck."""
    mesh.block("lead", cx, cy, z_deck, l + 0.18, w + 0.18, 0.24, ang)
    mesh.block("ivory", cx, cy, z_deck + 0.24, l + 0.06, w + 0.06, 0.09, ang)
    mesh.block("skylight", cx, cy, z_deck + 0.33, l - 0.04, w - 0.04, 0.22, ang, top="skylight")
    mesh.block("lead", cx, cy, z_deck + 0.55, l * 0.72, 0.08, 0.08, ang)


def _stepped_cornice(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z: float, m: str, height: float, proj: float, steps: int = 3,
) -> None:
    """Stepped classical cornice strictly clamped to [u0, u1] so it never encroaches past party walls."""
    for k in range(steps):
        t0, t1 = k / steps, (k + 1) / steps
        p = proj * (0.35 + 0.65 * t1)
        mesh.box_local(m, ox, oy, dx, dy, nx, ny, u0, u1, -0.02, p, z + height * t0, z + height * t1)


def _build_street_facade(
    mesh: ArchMesh,
    edge: dict,
    z_base: float,
    z_gf_top: float,
    z_eave: float,
    z_parapet: float,
    n_bays: int,
    *,
    door_bay: int | None = None,
    is_main_door: bool = False,
    party_start: bool = False,
    party_end: bool = False,
    win_w: float = 1.18,
) -> list[float]:
    """Build a 4-storey Devereux Court brick-and-Portland-stone street facade."""
    p0 = np.array(edge["p0"], dtype=float)
    p1 = np.array(edge["p1"], dtype=float)
    ox, oy, dx, dy, nx, ny, L = _edge_frame(p0, p1)
    zg0 = float(edge["z_ground_0"])
    zg1 = float(edge["z_ground_1"])

    bay_centers = [(i + 0.5) * L / n_bays for i in range(n_bays)]

    # Safe u-extents for projecting stonework so party walls are never encroached
    u_proj0 = 0.08 if party_start else 0.0
    u_proj1 = L - 0.08 if party_end else L

    gf_openings: list[tuple[float, float, float, float]] = []
    gf_items: list[tuple[str, float, float, float, float]] = []
    for idx, uc in enumerate(bay_centers):
        zg = zg0 + (zg1 - zg0) * (uc / L)
        if door_bay is not None and idx == door_bay:
            dw = 1.38 if is_main_door else 1.18
            u0, u1 = uc - dw * 0.5, uc + dw * 0.5
            z_th = zg + 0.16
            z_dt = min(z_th + 2.86, z_gf_top - 0.56)
            gf_openings.append((u0, u1, z_base, z_dt))
            gf_items.append(("door", u0, u1, z_th, z_dt))
        else:
            ww = min(win_w, L / n_bays - 0.55)
            u0, u1 = uc - ww * 0.5, uc + ww * 0.5
            zw0 = max(zg + 0.96, 11.15)
            zw1 = min(zw0 + 2.15, z_gf_top - 0.55)
            gf_openings.append((u0, u1, zw0, zw1))
            gf_items.append(("win", u0, u1, zw0, zw1))

    _add_wall_with_openings(mesh, ox, oy, dx, dy, nx, ny, 0.0, L, z_base, z_gf_top, gf_openings, "stone_warm", thickness=0.30)

    # Granite plinth band along ground level (cut around doorway, clamped from party walls)
    z_plinth = min(zg0, zg1) + 0.68
    plinth_cuts = [(it[1] - 0.08, it[2] + 0.08) for it in gf_items if it[0] == "door"]
    u_pts = sorted({u_proj0, u_proj1} | {max(u_proj0, min(u_proj1, u)) for seg in plinth_cuts for u in seg})
    for ua, ub in zip(u_pts, u_pts[1:]):
        um = 0.5 * (ua + ub)
        if any(seg[0] <= um <= seg[1] for seg in plinth_cuts):
            continue
        mesh.box_local("granite_dark", ox, oy, dx, dy, nx, ny, ua, ub, -0.02, 0.055, z_base, z_plinth)
        mesh.box_local("stone_dark", ox, oy, dx, dy, nx, ny, ua, ub, -0.01, 0.07, z_plinth, z_plinth + 0.09)

    for kind, u0, u1, za, zb in gf_items:
        if kind == "door":
            _add_chambers_doorway(mesh, ox, oy, dx, dy, nx, ny, u0, u1, z_base, za, zb, is_main=is_main_door)
        else:
            _add_sash_window(
                mesh, ox, oy, dx, dy, nx, ny, u0, u1, za, zb,
                is_front=True, with_keystone=True, with_guard=True, glass_m="window_warm",
            )

    # First-floor belt cornice / string course at z_gf_top
    _stepped_cornice(mesh, ox, oy, dx, dy, nx, ny, u_proj0, u_proj1, z_gf_top - 0.16, "stone_warm", height=0.28, proj=0.20, steps=2)

    # Upper 3 masonry storeys (1F, 2F, 3F) in London brick
    stories = [
        (15.08, 16.96, True, True),
        (18.08, 19.72, False, False),
        (20.78, 22.14, False, False),
    ]
    up_openings: list[tuple[float, float, float, float]] = []
    up_specs: list[tuple[float, float, float, float, bool, bool]] = []
    for zw0, zw1, balc, hood in stories:
        for uc in bay_centers:
            ww = min(win_w, L / n_bays - 0.58)
            u0, u1 = uc - ww * 0.5, uc + ww * 0.5
            up_openings.append((u0, u1, zw0, zw1))
            up_specs.append((u0, u1, zw0, zw1, balc, hood))

    _add_wall_with_openings(mesh, ox, oy, dx, dy, nx, ny, 0.0, L, z_gf_top, z_eave, up_openings, "brick", thickness=0.30)

    for u0, u1, zw0, zw1, balc, hood in up_specs:
        _add_sash_window(
            mesh, ox, oy, dx, dy, nx, ny, u0, u1, zw0, zw1,
            is_front=True, with_balconette=balc, with_hood=hood, with_keystone=True, glass_m="pane",
        )

    # Stone sill band at 3F and stepped classical main cornice at z_eave
    mesh.box_local("stone_warm", ox, oy, dx, dy, nx, ny, u_proj0, u_proj1, -0.01, 0.08, 20.62, 20.76)
    _stepped_cornice(mesh, ox, oy, dx, dy, nx, ny, u_proj0, u_proj1, z_eave - 0.34, "stone_warm", height=0.40, proj=0.32, steps=3)

    # Brick parapet with Portland stone coping above cornice
    mesh.box_local("brick", ox, oy, dx, dy, nx, ny, 0.0, L, -0.30, 0.0, z_eave, z_parapet - 0.10)
    mesh.box_local("stone_warm", ox, oy, dx, dy, nx, ny, u_proj0, u_proj1, -0.34, 0.05, z_parapet - 0.10, z_parapet)

    return bay_centers


def _build_courtyard_facade(
    mesh: ArchMesh,
    p0: np.ndarray, p1: np.ndarray,
    zg0: float, zg1: float,
    z_base: float, z_top_wall: float, z_parapet: float,
    n_bays: int,
    *,
    stories: list[tuple[float, float]],
    with_rear_door_bay: int | None = None,
    with_downpipe_u: float | None = None,
    win_w: float = 0.96,
    wall_m: str = "stock",
    parapet_m: str = "trim",
    start_from_z: float | None = None,
    party_start: bool = False,
    party_end: bool = False,
) -> list[float]:
    """Build a London stock-brick rear courtyard elevation with recessed sash windows."""
    ox, oy, dx, dy, nx, ny, L = _edge_frame(p0, p1)
    z_lo = z_base if start_from_z is None else start_from_z
    u_wall0 = 0.05 if party_start else 0.0
    u_wall1 = L - 0.05 if party_end else L
    u_proj0 = 0.08 if party_start else 0.0
    u_proj1 = L - 0.08 if party_end else L

    if n_bays <= 0:
        mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny, u_wall0, u_wall1, -0.30, 0.0, z_lo, z_top_wall)
        if z_parapet > z_top_wall + 0.05:
            mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny, u_wall0, u_wall1, -0.30, 0.0, z_top_wall, z_parapet - 0.09)
            mesh.box_local(parapet_m, ox, oy, dx, dy, nx, ny, u_proj0, u_proj1, -0.33, 0.035, z_parapet - 0.09, z_parapet)
        if with_downpipe_u is not None:
            _add_downpipe(mesh, ox, oy, dx, dy, nx, ny, with_downpipe_u, min(zg0, zg1) - 0.2, z_top_wall - 0.1)
        return []

    bay_centers = [(i + 0.5) * L / n_bays for i in range(n_bays)]
    openings: list[tuple[float, float, float, float]] = []
    win_items: list[tuple[float, float, float, float]] = []
    door_item: tuple[float, float, float, float] | None = None

    for st_idx, (zw0, zw1) in enumerate(stories):
        if zw0 < z_lo + 0.2 or zw1 > z_top_wall - 0.25:
            continue
        for b_idx, uc in enumerate(bay_centers):
            zg = zg0 + (zg1 - zg0) * (uc / L)
            if st_idx == 0 and with_rear_door_bay is not None and b_idx == with_rear_door_bay:
                dw = min(1.06, L / n_bays - 0.45)
                u0, u1 = uc - dw * 0.5, uc + dw * 0.5
                z_th = zg + 0.16
                z_dt = min(z_th + 2.32, zw1 + 0.10)
                openings.append((u0, u1, z_lo, z_dt))
                door_item = (u0, u1, z_th, z_dt)
            else:
                ww = min(win_w, L / n_bays - 0.48)
                if ww < 0.42:
                    continue
                u0, u1 = uc - ww * 0.5, uc + ww * 0.5
                a0 = max(zw0, zg + 0.85) if st_idx == 0 and start_from_z is None else zw0
                if zw1 - a0 < 0.65:
                    continue
                openings.append((u0, u1, a0, zw1))
                win_items.append((u0, u1, a0, zw1))

    _add_wall_with_openings(mesh, ox, oy, dx, dy, nx, ny, u_wall0, u_wall1, z_lo, z_top_wall, openings, wall_m, thickness=0.30)

    if start_from_z is None:
        z_pl = min(zg0, zg1) + 0.55
        if door_item is None:
            mesh.box_local("granite_dark", ox, oy, dx, dy, nx, ny, u_proj0, u_proj1, -0.02, 0.04, z_base, z_pl)
        else:
            if door_item[0] > u_proj0 + 0.1:
                mesh.box_local("granite_dark", ox, oy, dx, dy, nx, ny, u_proj0, door_item[0] - 0.04, -0.02, 0.04, z_base, z_pl)
            if door_item[1] < u_proj1 - 0.1:
                mesh.box_local("granite_dark", ox, oy, dx, dy, nx, ny, door_item[1] + 0.04, u_proj1, -0.02, 0.04, z_base, z_pl)

    if door_item is not None:
        _add_rear_door(mesh, ox, oy, dx, dy, nx, ny, door_item[0], door_item[1], z_base, door_item[2], door_item[3])

    for u0, u1, zw0, zw1 in win_items:
        _add_sash_window(
            mesh, ox, oy, dx, dy, nx, ny, u0, u1, zw0, zw1,
            is_front=False, with_keystone=False, glass_m="pane",
        )

    if z_top_wall >= 14.5 and z_lo < 14.0:
        mesh.box_local("trim", ox, oy, dx, dy, nx, ny, u_proj0, u_proj1, -0.01, 0.055, 14.22, 14.36)
    if z_parapet > z_top_wall + 0.05:
        mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny, u_wall0, u_wall1, -0.30, 0.0, z_top_wall, z_parapet - 0.09)
        mesh.box_local(parapet_m, ox, oy, dx, dy, nx, ny, u_proj0, u_proj1, -0.33, 0.035, z_parapet - 0.09, z_parapet)

    if with_downpipe_u is not None:
        _add_downpipe(mesh, ox, oy, dx, dy, nx, ny, with_downpipe_u, min(zg0, zg1) - 0.2, z_top_wall - 0.1)

    return bay_centers


def _build_party_wall(
    mesh: ArchMesh,
    p0: np.ndarray, p1: np.ndarray,
    z_base: float, z_parapet: float,
) -> None:
    """Clean flush party wall with zero outward projection to avoid encroaching on neighbours."""
    ox, oy, dx, dy, nx, ny, L = _edge_frame(p0, p1)
    mesh.box_local("stock", ox, oy, dx, dy, nx, ny, 0.0, L, -0.30, 0.0, z_base, z_parapet - 0.09)
    mesh.box_local("trim", ox, oy, dx, dy, nx, ny, 0.0, L, -0.32, 0.0, z_parapet - 0.09, z_parapet)


def build_refined(spec: dict) -> list:
    """Build the refined architectural mesh for OSM 244884788."""
    mesh = ArchMesh(spec["label"])

    poly_spec = spec["polygons"][0]
    edges = poly_spec["edges"]
    pts = np.array(poly_spec["exterior"][:-1], dtype=float)
    assert len(pts) == 15 and len(edges) == 15

    t_vec = np.roll(pts, -1, axis=0) - pts
    e_len = np.linalg.norm(t_vec, axis=1)
    t_vec = t_vec / e_len[:, None]
    n_vec = np.stack([t_vec[:, 1], -t_vec[:, 0]], axis=-1)

    def meet_lines(i: int, j: int, d_i: float = 0.0, d_j: float = 0.0) -> np.ndarray:
        return np.linalg.solve(np.stack([n_vec[i], n_vec[j]]), [pts[i] @ n_vec[i] - d_i, pts[j] @ n_vec[j] - d_j])

    # Key vertical elevations (absolute project Z)
    z_base = float(spec["z_ground_min"]) - 1.50  # 8.03 m
    z_gf_top = 14.35
    z_terrace = 20.45       # NW rear stepped terrace deck (LiDAR ~17.5-22 m strip)
    z_terrace_par = 21.30
    z_eave = 22.85          # Main cornice & west outshot roof level (LiDAR outshot ~23.0-23.3 m)
    z_parapet = 23.42       # Main parapet coping
    z_roof_east = 25.12     # East wing mansard flat deck (lidar_p50 = 25.11 m)
    z_roof_main = 25.57     # Main N-S wing mansard flat deck (lidar_p75 = 25.57 m)
    z_headhouse = 26.80     # Central stair/lift headhouse pavilion (lidar_p95 = 26.79 m)

    # Exact geometric partition of the 15-vertex footprint
    pt_A = meet_lines(0, 14, 1.24, 0.0)
    pt_B = meet_lines(0, 1, 1.24, 0.0)

    # 1. Street frontages on Devereux Court (Edges 11, 12, 13)
    bays_13 = _build_street_facade(
        mesh, edges[13], z_base, z_gf_top, z_eave, z_parapet,
        n_bays=8, door_bay=2, is_main_door=True,
        party_start=False, party_end=True, win_w=1.20,
    )
    bays_12 = _build_street_facade(
        mesh, edges[12], z_base, z_gf_top, z_eave, z_parapet,
        n_bays=4, door_bay=1, is_main_door=False,
        party_start=False, party_end=False, win_w=1.18,
    )
    bays_11 = _build_street_facade(
        mesh, edges[11], z_base, z_gf_top, z_eave, z_parapet,
        n_bays=2, door_bay=None, is_main_door=False,
        party_start=True, party_end=False, win_w=1.24,
    )

    # 2. Party walls (Edges 2, 10, 14) - strictly flush
    _build_party_wall(mesh, pts[10], pts[11], z_base, z_parapet)
    _build_party_wall(mesh, pts[14], pt_A, z_base, z_parapet)
    _build_party_wall(mesh, pt_A, pts[0], z_base, z_terrace_par)
    _build_party_wall(mesh, pts[2], pts[3], z_base, z_parapet)

    # 3. Stepped rear courtyard & lower wings (Edges 0, 1, 3, 4, 5, 6, 7, 8, 9)
    rear_stories_4f = [
        (11.35, 13.45),
        (15.10, 16.92),
        (18.08, 19.68),
        (20.78, 22.10),
    ]
    rear_stories_3f = rear_stories_4f[:3]

    # Edge 0 (NW rear strip, 10.34 m): 3 storeys up to terrace deck z_terrace = 20.45 m
    _build_courtyard_facade(
        mesh, pts[0], pts[1], float(edges[0]["z_ground_0"]), float(edges[0]["z_ground_1"]),
        z_base, z_terrace, z_terrace_par, n_bays=4, stories=rear_stories_3f,
        with_downpipe_u=0.35, win_w=1.06, party_start=True,
    )
    terrace_poly = sh.orient_polygons(Polygon([pts[0], pts[1], pt_B, pt_A]))
    mesh.cap_polygon("york", terrace_poly, z_terrace)
    ox0, oy0, dx0, dy0, nx0, ny0, L0 = _edge_frame(pts[0], pts[1])
    mesh.box_local("iron", ox0, oy0, dx0, dy0, nx0, ny0, 0.20, L0 - 0.20, -0.18, -0.14, z_terrace_par + 0.24, z_terrace_par + 0.28)
    for k in range(11):
        ub = 0.25 + (L0 - 0.50) * k / 10.0
        mesh.box_local("iron", ox0, oy0, dx0, dy0, nx0, ny0, ub - 0.014, ub + 0.014, -0.175, -0.145, z_terrace_par, z_terrace_par + 0.26)

    # Set-back 3F wall above NW terrace along pt_A -> pt_B
    _build_courtyard_facade(
        mesh, pt_A, pt_B, z_terrace, z_terrace,
        z_terrace, z_eave, z_parapet, n_bays=3,
        stories=[(20.82, 22.12)], win_w=1.06, start_from_z=z_terrace, party_start=True,
    )

    # West rear outshot (edges 1 and 3, plus party wall edge 2): 4 storeys, flat roof at z_eave = 22.85 m
    _build_courtyard_facade(
        mesh, pts[1], pts[2], float(edges[1]["z_ground_0"]), float(edges[1]["z_ground_1"]),
        z_base, z_eave, z_parapet, n_bays=1, stories=rear_stories_4f, win_w=0.92, party_end=True,
    )
    _build_courtyard_facade(
        mesh, pts[3], pts[4], float(edges[3]["z_ground_0"]), float(edges[3]["z_ground_1"]),
        z_base, z_eave, z_parapet, n_bays=1, stories=rear_stories_4f, win_w=1.04, party_start=True,
    )
    outshot_poly = sh.orient_polygons(Polygon([pt_B, pts[1], pts[2], pts[3], pts[4]]))
    mesh.cap_polygon("felt", outshot_poly, z_eave)
    out_c = outshot_poly.centroid
    _add_skylight(mesh, out_c.x, out_c.y, z_eave, 1.35, 0.95, atan2(t_vec[2, 1], t_vec[2, 0]))
    ox_tb, oy_tb, dx_tb, dy_tb, nx_tb, ny_tb, L_tb = _edge_frame(pt_B, pts[1])
    mesh.box_local("stock", ox_tb, oy_tb, dx_tb, dy_tb, nx_tb, ny_tb, 0.0, L_tb, -0.30, 0.0, z_terrace, z_parapet - 0.09)
    mesh.box_local("trim", ox_tb, oy_tb, dx_tb, dy_tb, nx_tb, ny_tb, 0.0, L_tb, -0.32, 0.03, z_parapet - 0.09, z_parapet)

    # Edge 4 (SW main rear courtyard wall, 6.88 m): 3 bays + rear service door at bay 2
    _build_courtyard_facade(
        mesh, pts[4], pts[5], float(edges[4]["z_ground_0"]), float(edges[4]["z_ground_1"]),
        z_base, z_eave, z_parapet, n_bays=3, stories=rear_stories_4f,
        with_rear_door_bay=2, with_downpipe_u=0.25, win_w=1.02,
    )
    _build_courtyard_facade(
        mesh, pts[5], pts[6], float(edges[5]["z_ground_0"]), float(edges[5]["z_ground_1"]),
        z_base, z_eave, z_parapet, n_bays=0, stories=[],
    )
    _build_courtyard_facade(
        mesh, pts[6], pts[7], float(edges[6]["z_ground_0"]), float(edges[6]["z_ground_1"]),
        z_base, z_eave, z_parapet, n_bays=1, stories=rear_stories_4f, win_w=0.90,
    )
    _build_courtyard_facade(
        mesh, pts[7], pts[8], float(edges[7]["z_ground_0"]), float(edges[7]["z_ground_1"]),
        z_base, z_eave, z_parapet, n_bays=0, stories=[], with_downpipe_u=0.63,
    )
    _build_courtyard_facade(
        mesh, pts[8], pts[9], float(edges[8]["z_ground_0"]), float(edges[8]["z_ground_1"]),
        z_base, z_eave, z_parapet, n_bays=1, stories=rear_stories_4f, win_w=0.78,
    )
    _build_courtyard_facade(
        mesh, pts[9], pts[10], float(edges[9]["z_ground_0"]), float(edges[9]["z_ground_1"]),
        z_base, z_eave, z_parapet, n_bays=0, stories=[], party_end=True,
    )

    # 4. Two-level mitred mansard roof (Main 25.57 m + East Wing 25.12 m)
    P = np.array([pt_A, pt_B, *pts[4:]], dtype=float)
    T = np.roll(P, -1, axis=0) - P
    L_P = np.linalg.norm(T, axis=1)
    T = T / L_P[:, None]
    N = np.stack([T[:, 1], -T[:, 0]], axis=-1)

    widths = [0.96, 0.96, 0.96, 0.68, 0.66, 0.68, 0.70, 0.70, 0.74, 1.30, 1.44, 1.48, 0.64]
    H = np.array(
        [
            np.linalg.solve(
                np.stack([N[i - 1], N[i]]),
                [P[i] @ N[i - 1] - widths[i - 1], P[i] @ N[i] - widths[i]],
            )
            for i in range(len(P))
        ],
        dtype=float,
    )

    q10_eave = pts[10] + t_vec[10] * 3.10
    q10_top = q10_eave - n_vec[10] * widths[8]
    q12_eave = pts[12] + t_vec[12] * 9.14
    q12_top = q12_eave - n_vec[12] * widths[10]

    def pt3(xy: np.ndarray, z: float) -> tuple[float, float, float]:
        return (float(xy[0]), float(xy[1]), float(z))

    for i in range(len(P)):
        j = (i + 1) % len(P)
        if i == 8:
            mesh.quad("slate_dark", pt3(P[i], z_eave), pt3(q10_eave, z_eave), pt3(q10_top, z_roof_main), pt3(H[i], z_roof_main))
            mesh.quad("slate_dark", pt3(q10_eave, z_eave), pt3(P[j], z_eave), pt3(H[j], z_roof_east), pt3(q10_top, z_roof_east))
            mesh.face("lead", [pt3(q10_eave, z_eave), pt3(q10_top, z_roof_east), pt3(q10_top, z_roof_main)])
        elif i == 10:
            mesh.quad("slate_dark", pt3(P[i], z_eave), pt3(q12_eave, z_eave), pt3(q12_top, z_roof_east), pt3(H[i], z_roof_east))
            mesh.quad("slate_dark", pt3(q12_eave, z_eave), pt3(P[j], z_eave), pt3(H[j], z_roof_main), pt3(q12_top, z_roof_main))
            mesh.face("lead", [pt3(q12_eave, z_eave), pt3(q12_top, z_roof_main), pt3(q12_top, z_roof_east)])
        else:
            z_top_i = z_roof_east if i == 9 else z_roof_main
            mesh.quad("slate_dark", pt3(P[i], z_eave), pt3(P[j], z_eave), pt3(H[j], z_top_i), pt3(H[i], z_top_i))

    mesh.quad(
        "lead",
        pt3(q10_top, z_roof_east), pt3(q12_top, z_roof_east),
        pt3(q12_top, z_roof_main), pt3(q10_top, z_roof_main),
    )

    main_deck = sh.orient_polygons(Polygon([q12_top, *H[11:], *H[:9], q10_top]))
    east_deck = sh.orient_polygons(Polygon([q10_top, H[9], H[10], q12_top]))
    mesh.cap_polygon("lead", main_deck, z_roof_main)
    mesh.cap_polygon("lead", east_deck, z_roof_east)

    # 5. Mansard dormer windows
    fr13 = _edge_frame(pts[13], pts[14])
    for idx in (0, 1, 3, 4, 6, 7):
        _add_roof_dormer(mesh, *fr13[:6], bays_13[idx], z_parapet - 0.10, z_roof_main, widths[11], width=1.22, height=1.52)

    fr12 = _edge_frame(pts[12], pts[13])
    for idx in (0, 1, 2):
        _add_roof_dormer(mesh, *fr12[:6], bays_12[idx], z_parapet - 0.10, z_roof_east, widths[10], width=1.18, height=1.34)

    fr11 = _edge_frame(pts[11], pts[12])
    for uc in bays_11:
        _add_roof_dormer(mesh, *fr11[:6], uc, z_parapet - 0.10, z_roof_east, widths[9], width=1.18, height=1.34)

    fr_ab = _edge_frame(pt_A, pt_B)
    for uc in (2.2, 5.2, 8.2):
        _add_roof_dormer(mesh, *fr_ab[:6], uc, z_parapet - 0.10, z_roof_main, widths[0], width=1.10, height=1.42)
    fr4 = _edge_frame(pts[4], pts[5])
    for uc in (1.75, 4.85):
        _add_roof_dormer(mesh, *fr4[:6], uc, z_parapet - 0.10, z_roof_main, widths[2], width=1.10, height=1.42)

    # 6. Raised central stair/lift headhouse pavilion (LiDAR p95 = 26.79 m)
    hh_local = np.array(
        [
            [-3.37, -0.61],
            [-1.80, -0.61],
            [-1.80, 1.76],
            [1.36, 1.76],
            [1.36, 4.50],
            [0.44, 4.50],
            [0.44, 4.06],
            [-2.72, 3.62],
            [-3.17, 3.10],
        ],
        dtype=float,
    )
    hh_pts = [pts[13] + t_vec[13] * u - n_vec[13] * d for u, d in hh_local]
    hh_poly = sh.orient_polygons(Polygon(hh_pts))
    mesh.extrude_polygon_walls("stock", hh_poly, z_roof_main - 0.05, z_headhouse - 0.12)
    mesh.extrude_polygon_walls("trim", hh_poly, z_headhouse - 0.12, z_headhouse)
    mesh.cap_polygon("lead", hh_poly, z_headhouse)

    hh_ring = np.array(hh_poly.exterior.coords[:-1], dtype=float)
    for i in range(len(hh_ring)):
        pa, pb = hh_ring[i], hh_ring[(i + 1) % len(hh_ring)]
        ox_h, oy_h, dx_h, dy_h, nx_h, ny_h, lh = _edge_frame(pa, pb)
        if lh >= 2.2:
            mesh.box_local("iron", ox_h, oy_h, dx_h, dy_h, nx_h, ny_h, 0.35, lh - 0.35, -0.02, 0.05, z_roof_main + 0.35, z_headhouse - 0.25)
            _face_local_outward(mesh, "skylight", ox_h, oy_h, dx_h, dy_h, nx_h, ny_h, 0.42, lh - 0.42, 0.054, z_roof_main + 0.44, z_headhouse - 0.34)

    # 7. Roof lanterns / skylights & brick chimney stacks
    ang13 = atan2(t_vec[13, 1], t_vec[13, 0])
    ang10 = atan2(t_vec[10, 1], t_vec[10, 0])

    for u_sk, d_sk in ((6.90, 3.20), (14.35, 3.20)):
        c_xy = pts[13] + t_vec[13] * u_sk - n_vec[13] * d_sk
        _add_skylight(mesh, float(c_xy[0]), float(c_xy[1]), z_roof_main, 2.05, 1.18, ang13)
    c_east = pts[10] + t_vec[10] * 6.10 - n_vec[10] * 2.85
    _add_skylight(mesh, float(c_east[0]), float(c_east[1]), z_roof_east, 1.95, 1.08, ang10)

    ch_n = pts[13] + t_vec[13] * 18.30 - n_vec[13] * 3.24
    mesh.chimney_stack(float(ch_n[0]), float(ch_n[1]), z_roof_main - 0.20, l=0.68, w=1.70, h=1.05, ang=ang13, body_m="brick", cap_m="trim", pot_m="terracotta", n_pots=3)
    ch_s = pts[10] + t_vec[10] * 8.90 - n_vec[10] * 1.48
    mesh.chimney_stack(float(ch_s[0]), float(ch_s[1]), z_roof_east - 0.20, l=1.65, w=0.72, h=1.25, ang=ang10, body_m="brick", cap_m="trim", pot_m="terracotta", n_pots=3)

    return mesh.to_payload()
