"""Refined 3D architectural model for Building #63 (OSM ID: 244884784).

Real-world building:
  The Devereux Public House (Eldon Chambers), 20 Devereux Court, Temple, London WC2R 3JJ
  (Grade II listed, NHLE 1066888; originally built c. 1676 as the Grecian Coffee House,
  converted into Eldon Chambers and a public house in 1843-1844).
  Location: L-shaped corner plot on the pedestrianised dog-leg of Devereux Court,
  immediately east of 22 Devereux Court (#52, OSM 244884790) and 23 Devereux Court (#46,
  OSM 244884783), and south of the taller red-brick chambers (#57, OSM 244884788).

Verified exterior architecture (Wikimedia Commons / Geograph photographs & EA LiDAR):
  - 3-storey stuccoed Georgian/early-Victorian corner pub: dark painted base plinth,
    channelled rusticated ochre-buff ground floor, smooth cream-buff upper stucco, and
    crisp white classical dressings.
  - East court frontage (13.67 m): 6 symmetrical upper bays (3+3) over a central pub
    doorway framed by vermiculated white quoins and flanked by 2+2 ground-floor sash
    windows with 3-block splayed white keystones, historical plaque, window flower boxes,
    console-bracketed 1st-floor window cornices, terracotta-red bust of Robert Devereux on
    a central white corbel, scrolled wrought-iron hanging pub sign, and 3 coach lanterns.
  - SE corner ("Eldon Chambers A.D. 1844"): vermiculated ground quoins, upper rusticated
    quoins, and a 45-degree projecting carved stone corner scroll at the 1st-floor band.
  - South court frontage (9.28 m, adjoining #52): matching rusticated ground floor with
    secondary dark-timber double-door entrance and glazed transom fanlight in the west bay,
    2 ground-floor sash windows, 3 first-floor sashes, 2 second-floor sashes (east bay
    plain stucco above the corner sign), 2 coach lanterns, and a second hanging pub sign.
  - West rear courtyard elevation (8.35 m, inferred): London stock brick, dark stone
    plinth, 3 bays of recessed Georgian sash windows, cast-iron downpipe, stone parapet.
  - Party walls (North & SW notch abutting #52/#57): flush stock brick with zero openings
    or outward projections, topped by raised firebreak parapets.
  - Roofscape (calibrated to LiDAR p50=22.16 m, p75=22.28 m, p95=23.15 m): white eaves
    cornice and stone-coped parapet (20.98 m), dark-slate hipped/mansard slopes rising to
    a flat lead deck at z=22.22 m (sitting cleanly below #52 at 23.16 m and #46 at
    23.50 m), glazed skylight lantern, low lead plant enclosure, and party-wall brick
    chimney stacks with terracotta pots reaching z=23.12 m.
"""
from __future__ import annotations

from math import atan2, hypot
import numpy as np
import shapely as sh
from shapely.geometry import Polygon

from refined_buildings.common import ArchMesh


def _edge_box(mesh: ArchMesh, e: tuple[float, float, float, float, float, float]):
    ox, oy, dx, dy, nx, ny = e
    return lambda m, u0, u1, d0, d1, z0, z1, top_m=None, front_m=None: mesh.box_local(
        m, ox, oy, dx, dy, nx, ny, u0, u1, d0, d1, z0, z1, top_m=top_m, front_m=front_m
    )


def _add_wall_with_openings(
    mesh: ArchMesh,
    e: tuple[float, float, float, float, float, float],
    length: float,
    z_bot: float,
    z_top: float,
    openings: list[tuple[float, float, float, float]],
    wall_m: str,
    thickness: float = 0.28,
) -> None:
    """Build a masonry facade panel (d = -thickness..0) with true 3D punched cutouts."""
    B = _edge_box(mesh, e)
    if not openings:
        B(wall_m, 0.0, length, -thickness, 0.0, z_bot, z_top)
        return

    u_cuts = sorted({0.0, length} | {u for o in openings for u in (o[0], o[1]) if 0.0 <= u <= length})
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
            if not any(o[0] <= um <= o[1] and o[2] <= zm <= o[3] for o in openings):
                B(wall_m, ua, ub, -thickness, 0.0, za, zb)


def _add_rustication(
    mesh: ArchMesh,
    e: tuple[float, float, float, float, float, float],
    length: float,
    z_bot: float,
    z_top: float,
    openings: list[tuple[float, float, float, float]],
    wall_m: str = 'sand',
    u_l: float = 0.0,
    u_r: float = 0.0,
    course_h: float = 0.36,
) -> None:
    """Horizontal channelled stucco rustication courses across solid ground-floor piers."""
    B = _edge_box(mesh, e)
    z = z_bot + 0.04
    while z < z_top - 0.12:
        zb = min(z + course_h - 0.045, z_top - 0.03)
        if zb - z < 0.08:
            break
        zm = 0.5 * (z + zb)
        blocked = sorted(
            (max(u_l, o[0] - 0.04), min(length - u_r, o[1] + 0.04))
            for o in openings
            if o[2] - 0.04 <= zm <= o[3] + 0.04
        )
        cur = u_l
        end = length - u_r
        for b0, b1 in blocked:
            if b0 > cur + 0.08:
                B(wall_m, cur, b0, 0.0, 0.032, z, zb)
            cur = max(cur, b1)
        if end > cur + 0.08:
            B(wall_m, cur, end, 0.0, 0.032, z, zb)
        z += course_h


def _add_quoins(
    mesh: ArchMesh,
    e: tuple[float, float, float, float, float, float],
    u_edge: float,
    inward: float,
    z_bot: float,
    z_top: float,
    m: str = 'chalk',
    w_long: float = 0.42,
    w_short: float = 0.28,
    course_h: float = 0.36,
    proj: float = 0.055,
) -> None:
    """Alternating long-and-short rusticated or vermiculated stone quoins."""
    B = _edge_box(mesh, e)
    z = z_bot + 0.02
    idx = 0
    while z < z_top - 0.08:
        zb = min(z + course_h - 0.035, z_top)
        w = w_long if (idx % 2 == 0) else w_short
        u0 = u_edge if inward > 0 else u_edge - w
        u1 = u_edge + w if inward > 0 else u_edge
        B(m, u0, u1, -0.01, proj, z, zb)
        z += course_h
        idx += 1


def _add_splayed_keystone(
    mesh: ArchMesh,
    e: tuple[float, float, float, float, float, float],
    u0: float,
    u1: float,
    z_head: float,
    m: str = 'chalk',
    h: float = 0.40,
    proj: float = 0.065,
) -> None:
    """Three-block splayed Georgian white keystone above ground-floor openings."""
    B = _edge_box(mesh, e)
    um = 0.5 * (u0 + u1)
    fw = min(0.24, (u1 - u0) * 0.22)
    B(m, um - 0.13 - fw, um - 0.14, 0.0, proj * 0.85, z_head - 0.02, z_head + h * 0.88)
    B(m, um + 0.14, um + 0.13 + fw, 0.0, proj * 0.85, z_head - 0.02, z_head + h * 0.88)
    B(m, um - 0.12, um + 0.12, 0.0, proj * 1.15, z_head - 0.04, z_head + h)
    B(m, um - 0.15, um + 0.15, 0.0, proj * 1.30, z_head + h - 0.09, z_head + h + 0.03)


def _add_sash_window(
    mesh: ArchMesh,
    e: tuple[float, float, float, float, float, float],
    u0: float,
    u1: float,
    z0: float,
    z1: float,
    *,
    style: str = 'upper',
    panes_x: int = 3,
    panes_y_top: int = 2,
    panes_y_bot: int = 2,
    glass_m: str = 'pane',
    flower_box: bool = False,
) -> None:
    """Recessed Georgian double-hung timber sash window with style-specific dressings."""
    w = u1 - u0
    h = z1 - z0
    if w < 0.40 or h < 0.50:
        return

    B = _edge_box(mesh, e)
    recess = 0.22 if style != 'rear' else 0.18
    reveal_m = 'ivory' if style != 'rear' else 'trim'
    trim_m = 'chalk' if style != 'rear' else 'stone_warm'
    frame_m = 'ivory'

    # 1. Reveal lining (jambs, head, sill bed)
    jt = min(0.055, w * 0.08)
    B(reveal_m, u0, u0 + jt, -recess, 0.015, z0, z1)
    B(reveal_m, u1 - jt, u1, -recess, 0.015, z0, z1)
    B(reveal_m, u0, u1, -recess, 0.015, z1 - jt, z1)
    B(reveal_m, u0, u1, -recess, 0.015, z0, z0 + jt)

    # 2. Stepped double-hung glass planes
    z_mid = z0 + h * 0.50
    g_bot = -recess + 0.035
    g_top = -recess + 0.068
    B(glass_m, u0 + jt, u1 - jt, g_bot - 0.02, g_bot, z0 + jt, z_mid + 0.02)
    B(glass_m, u0 + jt, u1 - jt, g_top - 0.02, g_top, z_mid - 0.02, z1 - jt)

    # 3. Outer sash frame & central meeting rail
    ft = 0.048
    fd0, fd1 = g_top - 0.01, g_top + 0.045
    B(frame_m, u0 + jt, u0 + jt + ft, fd0, fd1, z0 + jt, z1 - jt)
    B(frame_m, u1 - jt - ft, u1 - jt, fd0, fd1, z0 + jt, z1 - jt)
    B(frame_m, u0 + jt, u1 - jt, fd0, fd1, z0 + jt, z0 + jt + ft)
    B(frame_m, u0 + jt, u1 - jt, fd0, fd1, z1 - jt - ft, z1 - jt)
    B(frame_m, u0 + jt, u1 - jt, g_bot, fd1 + 0.012, z_mid - 0.028, z_mid + 0.028)

    # 4. Glazing bars
    ui0, ui1 = u0 + jt + ft, u1 - jt - ft
    zi0, zi1 = z0 + jt + ft, z1 - jt - ft
    bw = 0.014
    for i in range(1, panes_x):
        um = ui0 + (ui1 - ui0) * i / panes_x
        B(frame_m, um - bw, um + bw, g_top, g_top + 0.025, z_mid + 0.028, zi1)
        B(frame_m, um - bw, um + bw, g_bot, g_bot + 0.025, zi0, z_mid - 0.028)
    for j in range(1, panes_y_top):
        zm = z_mid + 0.028 + (zi1 - (z_mid + 0.028)) * j / panes_y_top
        B(frame_m, ui0, ui1, g_top, g_top + 0.025, zm - bw, zm + bw)
    for j in range(1, panes_y_bot):
        zm = zi0 + ((z_mid - 0.028) - zi0) * j / panes_y_bot
        B(frame_m, ui0, ui1, g_bot, g_bot + 0.025, zm - bw, zm + bw)

    # 5. Projecting sill
    sill_p = 0.14 if style != 'rear' else 0.10
    B(trim_m, u0 - 0.09, u1 + 0.09, -0.04, sill_p, z0 - 0.12, z0 + 0.015)

    # 6. Head & architrave dressings
    if style == 'ground':
        _add_splayed_keystone(mesh, e, u0, u1, z1, m=trim_m, h=0.40, proj=0.065)
    elif style == 'piano':
        aw = 0.13
        B(trim_m, u0 - aw, u0 + 0.01, -0.02, 0.065, z0 - 0.08, z1 + 0.14)
        B(trim_m, u1 - 0.01, u1 + aw, -0.02, 0.065, z0 - 0.08, z1 + 0.14)
        B(trim_m, u0 - aw, u1 + aw, -0.02, 0.075, z1, z1 + 0.16)
        B(trim_m, u0 - aw - 0.03, u0 + 0.02, 0.02, 0.20, z1 - 0.22, z1 + 0.18)
        B(trim_m, u1 - 0.02, u1 + aw + 0.03, 0.02, 0.20, z1 - 0.22, z1 + 0.18)
        B(trim_m, u0 - aw - 0.06, u1 + aw + 0.06, -0.02, 0.18, z1 + 0.16, z1 + 0.26)
        B(trim_m, u0 - aw - 0.12, u1 + aw + 0.12, -0.02, 0.28, z1 + 0.26, z1 + 0.36)
    elif style == 'upper':
        aw = 0.09
        B(trim_m, u0 - aw, u0 + 0.01, -0.02, 0.045, z0 - 0.06, z1 + 0.09)
        B(trim_m, u1 - 0.01, u1 + aw, -0.02, 0.045, z0 - 0.06, z1 + 0.09)
        B(trim_m, u0 - aw, u1 + aw, -0.02, 0.055, z1, z1 + 0.11)
    else:
        B('brick', u0 - 0.08, u1 + 0.08, -0.02, 0.03, z1, z1 + 0.20)

    # 7. Optional pub window flower box with greenery
    if flower_box:
        B('shopfront_dark', u0 + 0.04, u1 - 0.04, 0.02, 0.24, z0 + 0.015, z0 + 0.20)
        B('leaf0', u0 + 0.02, u1 - 0.02, 0.04, 0.30, z0 + 0.18, z0 + 0.36)
        B('leaf2', u0 + 0.10, u1 - 0.10, 0.10, 0.33, z0 + 0.26, z0 + 0.42)


def _add_pub_doorway(
    mesh: ArchMesh,
    e: tuple[float, float, float, float, float, float],
    u0: float,
    u1: float,
    z_base: float,
    z_ground: float,
    z_top: float,
    *,
    vermiculated: bool = True,
    with_fanlight: bool = False,
) -> None:
    """Recessed dark-timber double pub entrance with stone step and surround."""
    B = _edge_box(mesh, e)
    um = 0.5 * (u0 + u1)
    recess = 0.28
    z_thresh = z_ground + 0.16

    B('stone_warm', u0 - 0.12, u1 + 0.12, -0.26, 0.26, z_base, z_thresh)

    jt = 0.08
    B('chalk', u0, u0 + jt, -recess, 0.04, z_thresh, z_top)
    B('chalk', u1 - jt, u1, -recess, 0.04, z_thresh, z_top)
    B('chalk', u0, u1, -recess, 0.04, z_top - jt, z_top)

    if vermiculated:
        _add_quoins(mesh, e, u0, -1.0, z_base + 1.0, z_top + 0.16, m='chalk', w_long=0.38, w_short=0.26, course_h=0.34, proj=0.065)
        _add_quoins(mesh, e, u1, 1.0, z_base + 1.0, z_top + 0.16, m='chalk', w_long=0.38, w_short=0.26, course_h=0.34, proj=0.065)
        _add_splayed_keystone(mesh, e, u0, u1, z_top, m='chalk', h=0.44, proj=0.075)
    else:
        _add_splayed_keystone(mesh, e, u0, u1, z_top, m='chalk', h=0.38, proj=0.065)

    iu0, iu1 = u0 + jt, u1 - jt
    gd = -recess + 0.05
    z_door_top = z_top - (0.58 if with_fanlight else jt)
    B('shopfront_dark', iu0, iu1, gd - 0.05, gd + 0.02, z_thresh, z_door_top)

    leaf_gap = 0.03
    B('timber_dark', iu0 + 0.05, um - leaf_gap, gd + 0.015, gd + 0.045, z_thresh + 0.14, z_door_top - 0.12)
    B('timber_dark', um + leaf_gap, iu1 - 0.05, gd + 0.015, gd + 0.045, z_thresh + 0.14, z_door_top - 0.12)
    B('gold', iu0 + 0.03, iu1 - 0.03, gd + 0.02, gd + 0.04, z_thresh + 0.01, z_thresh + 0.11)
    B('gold', um - 0.13, um - 0.07, gd + 0.02, gd + 0.08, z_thresh + 0.94, z_thresh + 1.12)
    B('gold', um + 0.07, um + 0.13, gd + 0.02, gd + 0.08, z_thresh + 0.94, z_thresh + 1.12)

    if with_fanlight:
        B('ivory', iu0, iu1, gd - 0.02, gd + 0.07, z_door_top - 0.04, z_door_top + 0.05)
        fz0, fz1 = z_door_top + 0.05, z_top - jt
        B('window_warm', iu0 + 0.02, iu1 - 0.02, gd - 0.02, gd + 0.03, fz0, fz1)
        for k in range(1, 3):
            ub = iu0 + (iu1 - iu0) * k / 3.0
            B('ivory', ub - 0.014, ub + 0.014, gd + 0.01, gd + 0.05, fz0, fz1)
        zm = 0.5 * (fz0 + fz1)
        B('ivory', iu0 + 0.02, iu1 - 0.02, gd + 0.01, gd + 0.05, zm - 0.014, zm + 0.014)


def _add_hanging_pub_sign(
    mesh: ArchMesh,
    e: tuple[float, float, float, float, float, float],
    u_pos: float,
    z_arm: float,
    proj: float = 1.05,
) -> None:
    """Scrolled wrought-iron bracket with suspended heraldic 'The Devereux' sign board."""
    B = _edge_box(mesh, e)
    B('iron', u_pos - 0.04, u_pos + 0.04, 0.0, 0.05, z_arm - 1.12, z_arm + 0.18)
    B('iron', u_pos - 0.025, u_pos + 0.025, 0.04, proj, z_arm, z_arm + 0.055)
    B('iron', u_pos - 0.02, u_pos + 0.02, 0.08, proj * 0.84, z_arm + 0.22, z_arm + 0.26)
    B('iron', u_pos - 0.02, u_pos + 0.02, 0.24, 0.29, z_arm + 0.05, z_arm + 0.24)
    B('iron', u_pos - 0.02, u_pos + 0.02, proj * 0.56, proj * 0.61, z_arm + 0.05, z_arm + 0.24)
    for k in range(5):
        t0, t1 = k / 5.0, (k + 1) / 5.0
        B('iron', u_pos - 0.018, u_pos + 0.018, 0.04 + 0.50 * t0, 0.04 + 0.50 * t1 + 0.03,
          z_arm - 0.55 * (1.0 - t0), z_arm - 0.55 * (1.0 - t1) + 0.04)
    B('iron', u_pos - 0.018, u_pos + 0.018, 0.30, 0.34, z_arm - 0.12, z_arm + 0.01)
    B('iron', u_pos - 0.018, u_pos + 0.018, proj - 0.18, proj - 0.14, z_arm - 0.12, z_arm + 0.01)
    d0, d1 = 0.22, proj - 0.06
    B('shopfront_dark', u_pos - 0.032, u_pos + 0.032, d0, d1, z_arm - 1.06, z_arm - 0.10)
    B('brick_red', u_pos - 0.038, u_pos + 0.038, d0 + 0.07, d1 - 0.07, z_arm - 0.80, z_arm - 0.17)
    B('chalk', u_pos - 0.042, u_pos + 0.042, 0.5 * (d0 + d1) - 0.12, 0.5 * (d0 + d1) + 0.12, z_arm - 0.66, z_arm - 0.38)
    B('gold', u_pos - 0.038, u_pos + 0.038, d0 + 0.10, d1 - 0.10, z_arm - 0.99, z_arm - 0.86)


def _add_coach_lantern(
    mesh: ArchMesh,
    e: tuple[float, float, float, float, float, float],
    u_pos: float,
    z_mount: float,
) -> None:
    """Projecting traditional black wrought-iron pub coach lantern with warm lamp glow."""
    B = _edge_box(mesh, e)
    B('iron', u_pos - 0.035, u_pos + 0.035, 0.0, 0.04, z_mount - 0.20, z_mount + 0.12)
    B('iron', u_pos - 0.02, u_pos + 0.02, 0.03, 0.52, z_mount + 0.02, z_mount + 0.06)
    B('iron', u_pos - 0.018, u_pos + 0.018, 0.03, 0.28, z_mount - 0.16, z_mount - 0.12)
    B('iron', u_pos - 0.16, u_pos + 0.16, 0.36, 0.68, z_mount - 0.04, z_mount + 0.03)
    B('iron', u_pos - 0.10, u_pos + 0.10, 0.42, 0.62, z_mount + 0.03, z_mount + 0.12)
    B('lamp_glow', u_pos - 0.13, u_pos + 0.13, 0.39, 0.65, z_mount - 0.34, z_mount - 0.04)
    B('iron', u_pos - 0.09, u_pos + 0.09, 0.43, 0.61, z_mount - 0.40, z_mount - 0.34)


def _add_devereux_bust(
    mesh: ArchMesh,
    e: tuple[float, float, float, float, float, float],
    u_pos: float,
    z_corbel: float,
) -> None:
    """Terracotta-red bust of Robert Devereux, Earl of Essex on a carved white corbel."""
    B = _edge_box(mesh, e)
    ox, oy, dx, dy, nx, ny = e
    B('chalk', u_pos - 0.18, u_pos + 0.18, 0.0, 0.22, z_corbel - 0.28, z_corbel - 0.12)
    B('chalk', u_pos - 0.24, u_pos + 0.24, 0.0, 0.32, z_corbel - 0.12, z_corbel)
    bx = ox + u_pos * dx + 0.17 * nx
    by = oy + u_pos * dy + 0.17 * ny
    B('brick_red', u_pos - 0.15, u_pos + 0.15, 0.05, 0.27, z_corbel, z_corbel + 0.12)
    B('brick_red', u_pos - 0.22, u_pos + 0.22, 0.04, 0.30, z_corbel + 0.12, z_corbel + 0.42)
    mesh.cylinder('brick_red', bx, by, z_corbel + 0.42, 0.11, 0.13, 0.28, n=10)
    mesh.cylinder('brick_red', bx, by, z_corbel + 0.66, 0.12, 0.06, 0.10, n=10)


def _add_corner_cartouche(
    mesh: ArchMesh,
    cx: float,
    cy: float,
    n_south: tuple[float, float],
    n_east: tuple[float, float],
    z_band: float,
) -> None:
    """Projecting 45-degree 'Eldon Chambers A.D. 1844' carved corner stone at SE corner."""
    bx = n_south[0] + n_east[0]
    by = n_south[1] + n_east[1]
    bl = hypot(bx, by)
    bnx, bny = bx / bl, by / bl
    btx, bty = -bny, bnx
    ang = atan2(bty, btx)
    mesh.block('chalk', cx + 0.14 * bnx, cy + 0.14 * bny, z_band - 0.22, 0.56, 0.36, 0.22, ang)
    mesh.block('chalk', cx + 0.22 * bnx, cy + 0.22 * bny, z_band, 0.88, 0.50, 0.34, ang)
    mesh.block('chalk', cx + 0.24 * bnx, cy + 0.24 * bny, z_band + 0.34, 0.72, 0.42, 0.32, ang)
    mesh.block('chalk', cx + 0.20 * bnx, cy + 0.20 * bny, z_band + 0.66, 0.44, 0.30, 0.22, ang)


def _add_rainwater_downpipe(
    mesh: ArchMesh,
    e: tuple[float, float, float, float, float, float],
    u_pos: float,
    z_bot: float,
    z_top: float,
) -> None:
    """Traditional cast-iron rainwater downpipe and lead hopper head."""
    B = _edge_box(mesh, e)
    ox, oy, dx, dy, nx, ny = e
    px = ox + u_pos * dx + 0.07 * nx
    py = oy + u_pos * dy + 0.07 * ny
    mesh.cylinder('iron', px, py, z_bot, 0.048, 0.048, z_top - z_bot, n=8)
    B('lead', u_pos - 0.13, u_pos + 0.13, 0.0, 0.17, z_top - 0.26, z_top + 0.04)
    B('lead', u_pos - 0.16, u_pos + 0.16, 0.0, 0.20, z_top - 0.04, z_top + 0.05)


def _add_clamped_cornice(
    mesh: ArchMesh,
    e: tuple[float, float, float, float, float, float],
    u0: float,
    u1: float,
    z: float,
    m: str = 'chalk',
    height: float = 0.34,
    proj: float = 0.32,
    steps: int = 3,
    extend_l: bool = False,
    extend_r: bool = False,
) -> None:
    """Stepped eaves cornice clamped flush at party-wall ends to avoid neighbor overlap."""
    B = _edge_box(mesh, e)
    for k in range(steps):
        t0, t1 = k / steps, (k + 1) / steps
        p = proj * (0.35 + 0.65 * t1)
        lu0 = u0 - (p * 0.3 if extend_l else 0.0)
        lu1 = u1 + (p * 0.3 if extend_r else 0.0)
        B(m, lu0, lu1, -0.02, p, z + height * t0, z + height * t1)


def _offset_ring_pts(edges: list[dict], offsets: list[float]) -> list[tuple[float, float]]:
    """Compute exact mitred inner polygon vertices from per-edge inward normal offsets."""
    n_edges = len(edges)
    pts: list[tuple[float, float]] = []
    for i in range(n_edges):
        e_prev = edges[i - 1]
        e_curr = edges[i]
        mat = np.array([e_prev['normal'], e_curr['normal']], dtype=float)
        rhs = np.array([offsets[i - 1], offsets[i]], dtype=float)
        delta = np.linalg.solve(mat, rhs)
        p0 = e_curr['p0']
        pts.append((float(p0[0] + delta[0]), float(p0[1] + delta[1])))
    return pts


def build_refined(spec: dict) -> list:
    """Build the refined 3D architectural mesh payload for The Devereux (OSM 244884784)."""
    mesh = ArchMesh(spec['label'])

    poly_data = spec['polygons'][0]
    ext = poly_data['exterior']
    poly = sh.orient_polygons(Polygon([(float(p[0]), float(p[1])) for p in ext]))
    edges = poly_data['edges']

    z_g_min = float(spec['z_ground_min'])        # 8.91
    z_base = z_g_min - 1.50                      # 7.41
    z_p50 = float(spec.get('lidar_p50', 22.16))
    z_p75 = float(spec.get('lidar_p75', 22.28))

    # 3-storey Georgian/Victorian corner pub levels calibrated to LiDAR (p50=22.16, p75=22.28):
    z_plinth_top = 9.95
    z_gf_band0 = 13.18
    z_gf_top = 13.48
    z_f1_top = 17.30
    z_eave = 20.45
    z_parapet_top = 20.98
    z_roof_eave = 20.80
    z_roof_top = round(0.5 * (z_p50 + z_p75), 2)  # 22.22 m (cleanly below #52 23.16m & #46 23.50m)
    wall_depth = 0.28

    # 1. Watertight inner dark structural core inset by wall_depth
    inner_core = poly.buffer(-wall_depth, join_style=2)
    if inner_core.is_empty or inner_core.area < 1.0:
        inner_core = poly
    mesh.extrude_polygon_walls('brick_dark', inner_core, z_base, z_roof_eave)
    mesh.cap_polygon('felt', inner_core, z_roof_eave)

    # Identify roles of the 3 non-party edges
    non_party = [i for i, e in enumerate(edges) if not e['is_party_wall']]
    east_idx = max(non_party, key=lambda i: float(edges[i]['length']))
    south_idx = min((i for i in non_party if i != east_idx), key=lambda i: float(edges[i].get('street_dist', 99.0)))
    rear_idx = next(i for i in non_party if i not in (east_idx, south_idx))

    # 2. Build perimeter walls according to role
    for idx, edge in enumerate(edges):
        ox, oy = float(edge['p0'][0]), float(edge['p0'][1])
        dx, dy = float(edge['dir'][0]), float(edge['dir'][1])
        nx, ny = float(edge['normal'][0]), float(edge['normal'][1])
        length = float(edge['length'])
        zg0, zg1 = float(edge['z_ground_0']), float(edge['z_ground_1'])
        e_frame = (ox, oy, dx, dy, nx, ny)
        B = _edge_box(mesh, e_frame)

        if edge['is_party_wall']:
            B('stock', 0.0, length, -wall_depth - 0.02, 0.0, z_base, z_eave)
            B('stock', 0.0, length, -wall_depth - 0.02, 0.0, z_eave, z_parapet_top + 0.16)
            B('stone_warm', 0.0, length, -wall_depth - 0.04, 0.0, z_parapet_top + 0.16, z_parapet_top + 0.27)
            continue

        if idx == east_idx:
            # --- EAST MAIN FRONTAGE ON DEVEREUX COURT (L=13.671m, 6 upper bays / central doorway + 4 GF windows) ---
            B('shopfront_dark', -0.02, length, -wall_depth, 0.055, z_base, z_plinth_top)

            door_u0, door_u1 = 6.18, 7.49
            door_z_g = zg0 + (zg1 - zg0) * (0.5 * (door_u0 + door_u1) / length)
            door_z1 = z_gf_band0 - 0.44
            gf_win_z0, gf_win_z1 = z_plinth_top + 0.56, z_gf_band0 - 0.44
            gf_wins = [(1.18, 2.38), (3.55, 4.75), (8.92, 10.12), (11.29, 12.49)]
            gf_openings = [(door_u0, door_u1, z_plinth_top, door_z1)] + [(u0, u1, gf_win_z0, gf_win_z1) for u0, u1 in gf_wins]

            _add_wall_with_openings(mesh, e_frame, length, z_plinth_top, z_gf_band0, gf_openings, 'sand', wall_depth)
            _add_rustication(mesh, e_frame, length, z_plinth_top, z_gf_band0, gf_openings, 'sand', u_l=0.45, u_r=0.45)

            _add_quoins(mesh, e_frame, 0.0, 1.0, z_plinth_top, z_gf_band0, m='chalk', w_long=0.46, w_short=0.32, proj=0.065)
            _add_quoins(mesh, e_frame, length, -1.0, z_plinth_top, z_gf_band0, m='chalk', w_long=0.46, w_short=0.32, proj=0.065)

            _add_pub_doorway(mesh, e_frame, door_u0, door_u1, z_base, door_z_g, door_z1, vermiculated=True, with_fanlight=False)
            for u0, u1 in gf_wins:
                _add_sash_window(mesh, e_frame, u0, u1, gf_win_z0, gf_win_z1, style='ground',
                                 panes_x=3, panes_y_top=2, panes_y_bot=2, glass_m='window_warm', flower_box=True)

            # Historical pub plaque on pier between southern ground-floor windows
            B('shopfront_dark', 2.74, 3.22, 0.03, 0.065, z_plinth_top + 0.96, z_plinth_top + 1.80)
            B('brick_red', 2.77, 3.19, 0.06, 0.075, z_plinth_top + 0.99, z_plinth_top + 1.77)
            B('shopfront_dark', 2.80, 3.16, 0.07, 0.082, z_plinth_top + 1.02, z_plinth_top + 1.74)

            # Continuous white 1st-floor plat band (clamped flush at North party wall u=length)
            B('chalk', -0.04, length, -0.02, 0.14, z_gf_band0, z_gf_top)

            centers = [1.48, 3.46, 5.44, 8.23, 10.21, 12.19]
            f1_bays = [(c - 0.62, c + 0.62) for c in centers]
            f2_bays = [(c - 0.56, c + 0.56) for c in centers]

            f1_z0, f1_z1 = z_gf_top + 0.34, z_f1_top - 0.66
            _add_wall_with_openings(mesh, e_frame, length, z_gf_top, z_f1_top, [(u0, u1, f1_z0, f1_z1) for u0, u1 in f1_bays], 'render_cream', wall_depth)
            for u0, u1 in f1_bays:
                _add_sash_window(mesh, e_frame, u0, u1, f1_z0, f1_z1, style='piano',
                                 panes_x=3, panes_y_top=3, panes_y_bot=2, glass_m='window_warm', flower_box=True)

            f2_z0, f2_z1 = z_f1_top + 0.42, z_eave - 0.52
            _add_wall_with_openings(mesh, e_frame, length, z_f1_top, z_eave, [(u0, u1, f2_z0, f2_z1) for u0, u1 in f2_bays], 'render_cream', wall_depth)
            for u0, u1 in f2_bays:
                _add_sash_window(mesh, e_frame, u0, u1, f2_z0, f2_z1, style='upper',
                                 panes_x=3, panes_y_top=2, panes_y_bot=2, glass_m='pane', flower_box=False)

            _add_quoins(mesh, e_frame, 0.0, 1.0, z_gf_top, z_eave - 0.16, m='chalk', w_long=0.40, w_short=0.26, course_h=0.44, proj=0.05)
            B('chalk', length - 0.24, length, -0.02, 0.045, z_gf_top, z_eave)

            _add_devereux_bust(mesh, e_frame, u_pos=0.5 * (door_u0 + door_u1), z_corbel=z_f1_top + 0.38)
            _add_hanging_pub_sign(mesh, e_frame, u_pos=6.32, z_arm=z_gf_top + 2.02, proj=1.08)
            for ul in (1.02, 6.84, 12.66):
                _add_coach_lantern(mesh, e_frame, u_pos=ul, z_mount=z_gf_band0 + 0.06)

            _add_clamped_cornice(mesh, e_frame, 0.0, length, z_eave - 0.28, m='chalk', height=0.34, proj=0.32, steps=3, extend_l=True, extend_r=False)
            B('render_cream', 0.0, length, -0.32, 0.02, z_eave + 0.06, z_parapet_top - 0.10)
            B('chalk', -0.04, length, -0.35, 0.08, z_parapet_top - 0.10, z_parapet_top)

        elif idx == south_idx:
            # --- SOUTH RETURN FRONTAGE ON DEVEREUX COURT (L=9.281m, adjoining #52) ---
            B('shopfront_dark', 0.0, length + 0.02, -wall_depth, 0.055, z_base, z_plinth_top)

            s_door_u0, s_door_u1 = 1.48, 2.72
            s_door_zg = zg0 + (zg1 - zg0) * (0.5 * (s_door_u0 + s_door_u1) / length)
            s_door_z1 = z_gf_band0 - 0.42
            s_gf_z0, s_gf_z1 = z_plinth_top + 0.56, z_gf_band0 - 0.44
            s_gf_wins = [(4.18, 5.38), (6.58, 7.78)]
            s_gf_openings = [(s_door_u0, s_door_u1, z_plinth_top, s_door_z1)] + [(u0, u1, s_gf_z0, s_gf_z1) for u0, u1 in s_gf_wins]

            _add_wall_with_openings(mesh, e_frame, length, z_plinth_top, z_gf_band0, s_gf_openings, 'sand', wall_depth)
            _add_rustication(mesh, e_frame, length, z_plinth_top, z_gf_band0, s_gf_openings, 'sand', u_l=0.22, u_r=0.45)

            B('chalk', 0.0, 0.22, -0.02, 0.04, z_plinth_top, z_eave)
            _add_quoins(mesh, e_frame, length, -1.0, z_plinth_top, z_gf_band0, m='chalk', w_long=0.46, w_short=0.32, proj=0.065)

            _add_pub_doorway(mesh, e_frame, s_door_u0, s_door_u1, z_base, s_door_zg, s_door_z1, vermiculated=False, with_fanlight=True)
            B('shopfront_dark', 0.94, 1.32, 0.03, 0.07, z_plinth_top + 0.50, z_plinth_top + 1.25)
            B('gold', 0.97, 1.29, 0.06, 0.085, z_plinth_top + 0.54, z_plinth_top + 1.21)

            for u0, u1 in s_gf_wins:
                _add_sash_window(mesh, e_frame, u0, u1, s_gf_z0, s_gf_z1, style='ground',
                                 panes_x=3, panes_y_top=2, panes_y_bot=2, glass_m='window_warm', flower_box=True)

            B('chalk', 0.0, length + 0.04, -0.02, 0.14, z_gf_band0, z_gf_top)

            s_centers = [2.10, 4.78, 7.18]
            s_f1_bays = [(c - 0.60, c + 0.60) for c in s_centers]
            s_f2_bays = [(c - 0.56, c + 0.56) for c in s_centers[:2]]

            f1_z0, f1_z1 = z_gf_top + 0.34, z_f1_top - 0.66
            _add_wall_with_openings(mesh, e_frame, length, z_gf_top, z_f1_top, [(u0, u1, f1_z0, f1_z1) for u0, u1 in s_f1_bays], 'render_cream', wall_depth)
            for u0, u1 in s_f1_bays:
                _add_sash_window(mesh, e_frame, u0, u1, f1_z0, f1_z1, style='upper',
                                 panes_x=3, panes_y_top=2, panes_y_bot=2, glass_m='window_warm', flower_box=True)

            f2_z0, f2_z1 = z_f1_top + 0.42, z_eave - 0.52
            _add_wall_with_openings(mesh, e_frame, length, z_f1_top, z_eave, [(u0, u1, f2_z0, f2_z1) for u0, u1 in s_f2_bays], 'render_cream', wall_depth)
            for u0, u1 in s_f2_bays:
                _add_sash_window(mesh, e_frame, u0, u1, f2_z0, f2_z1, style='upper',
                                 panes_x=3, panes_y_top=2, panes_y_bot=2, glass_m='pane', flower_box=False)

            _add_quoins(mesh, e_frame, length, -1.0, z_gf_top, z_eave - 0.16, m='chalk', w_long=0.40, w_short=0.26, course_h=0.44, proj=0.05)

            _add_hanging_pub_sign(mesh, e_frame, u_pos=6.32, z_arm=z_gf_top + 2.02, proj=1.02)
            for ul in (3.44, 6.20):
                _add_coach_lantern(mesh, e_frame, u_pos=ul, z_mount=z_gf_band0 + 0.06)

            _add_clamped_cornice(mesh, e_frame, 0.0, length, z_eave - 0.28, m='chalk', height=0.34, proj=0.32, steps=3, extend_l=False, extend_r=True)
            B('render_cream', 0.0, length, -0.32, 0.02, z_eave + 0.06, z_parapet_top - 0.10)
            B('chalk', 0.0, length + 0.04, -0.35, 0.08, z_parapet_top - 0.10, z_parapet_top)

        else:
            # --- WEST REAR COURTYARD ELEVATION (L=8.350m, inferred London stock brick rear) ---
            B('stone_dark', 0.0, length, -wall_depth, 0.05, z_base, z_plinth_top)
            r_centers = [1.85, 4.18, 6.50]
            r_bays = [(c - 0.56, c + 0.56) for c in r_centers]

            rd_u0, rd_u1 = r_bays[2]
            rd_z0 = zg0 + (zg1 - zg0) * (r_centers[2] / length) + 0.16
            rd_z1 = z_gf_band0 - 0.54
            rw_z0, rw_z1 = z_plinth_top + 0.52, z_gf_band0 - 0.48
            r_gf_openings = [(u0, u1, rw_z0, rw_z1) for u0, u1 in r_bays[:2]] + [(rd_u0, rd_u1, max(z_plinth_top, rd_z0), rd_z1)]

            _add_wall_with_openings(mesh, e_frame, length, z_plinth_top, z_gf_top, r_gf_openings, 'stock', wall_depth)
            for u0, u1 in r_bays[:2]:
                _add_sash_window(mesh, e_frame, u0, u1, rw_z0, rw_z1, style='rear', panes_x=3, panes_y_top=2, panes_y_bot=2, glass_m='pane')

            B('stone_warm', rd_u0 - 0.06, rd_u1 + 0.06, -0.24, 0.08, z_base, rd_z0)
            B('timber_dark', rd_u0 + 0.05, rd_u1 - 0.05, -0.22, -0.14, rd_z0, rd_z1 - 0.04)
            B('ivory', rd_u0, rd_u0 + 0.05, -0.22, 0.02, rd_z0, rd_z1)
            B('ivory', rd_u1 - 0.05, rd_u1, -0.22, 0.02, rd_z0, rd_z1)
            B('brick', rd_u0 - 0.08, rd_u1 + 0.08, -0.02, 0.03, rd_z1, rd_z1 + 0.20)

            for fl_z0, fl_z1, s_off, h_off in (
                (z_gf_top, z_f1_top, 0.44, 0.62),
                (z_f1_top, z_eave, 0.46, 0.56),
            ):
                wz0, wz1 = fl_z0 + s_off, fl_z1 - h_off
                _add_wall_with_openings(mesh, e_frame, length, fl_z0, fl_z1, [(u0, u1, wz0, wz1) for u0, u1 in r_bays], 'stock', wall_depth)
                for u0, u1 in r_bays:
                    _add_sash_window(mesh, e_frame, u0, u1, wz0, wz1, style='rear', panes_x=3, panes_y_top=2, panes_y_bot=2, glass_m='pane')

            _add_rainwater_downpipe(mesh, e_frame, u_pos=0.28, z_bot=z_plinth_top, z_top=z_eave - 0.16)
            _add_clamped_cornice(mesh, e_frame, 0.0, length, z_eave - 0.22, m='stone_warm', height=0.26, proj=0.18, steps=2, extend_l=False, extend_r=False)
            B('stock', 0.0, length, -0.32, 0.0, z_eave + 0.04, z_parapet_top - 0.12)
            B('stone_warm', 0.0, length, -0.35, 0.05, z_parapet_top - 0.12, z_parapet_top - 0.02)

    # 3. SE Corner "Eldon Chambers A.D. 1844" carved stone scroll at plat band
    se_pt = edges[east_idx]['p0']
    _add_corner_cartouche(
        mesh,
        float(se_pt[0]),
        float(se_pt[1]),
        (float(edges[south_idx]['normal'][0]), float(edges[south_idx]['normal'][1])),
        (float(edges[east_idx]['normal'][0]), float(edges[east_idx]['normal'][1])),
        z_gf_band0 - 0.04,
    )

    # 4. Watertight dark-slate hipped/mansard roof with flat lead deck (z=22.22m matching LiDAR p50..p75)
    outer_off = [-wall_depth] * len(edges)
    inner_off = []
    for i, ed in enumerate(edges):
        if ed['is_party_wall']:
            inner_off.append(-wall_depth)
        elif i == east_idx:
            inner_off.append(-1.72)
        elif i == south_idx:
            inner_off.append(-1.52)
        else:
            inner_off.append(-1.05)

    outer_pts = _offset_ring_pts(edges, outer_off)
    inner_pts = _offset_ring_pts(edges, inner_off)
    # Close perimeter gutter strip between exterior footprint and roof-slope eave ring (eliminates concave corner gap)
    outer_poly = sh.orient_polygons(Polygon(outer_pts))
    gutter_ring = poly.difference(outer_poly)
    if not gutter_ring.is_empty:
        mesh.cap_polygon('lead', gutter_ring, z_roof_eave)

    n_pts = len(outer_pts)
    for i in range(n_pts):
        j = (i + 1) % n_pts
        a, b = outer_pts[i], outer_pts[j]
        pa, pb = inner_pts[i], inner_pts[j]
        slope_m = 'stock' if edges[i]['is_party_wall'] else 'slate_dark'
        mesh.quad(slope_m, (a[0], a[1], z_roof_eave), (b[0], b[1], z_roof_eave), (pb[0], pb[1], z_roof_top), (pa[0], pa[1], z_roof_top))

    deck_poly = sh.orient_polygons(Polygon(inner_pts))
    mesh.cap_polygon('lead', deck_poly, z_roof_top)

    deck_rim = deck_poly.difference(deck_poly.buffer(-0.18, join_style=2))
    if not deck_rim.is_empty:
        mesh.extrude_polygon_walls('lead', deck_rim, z_roof_top, z_roof_top + 0.10)
        mesh.cap_polygon('lead', deck_rim, z_roof_top + 0.10)

    # 5. Roof furniture: central glazed skylight lantern, low lead housing, party-wall chimney stacks
    e_east = edges[east_idx]
    e_ang = atan2(float(e_east['dir'][1]), float(e_east['dir'][0]))
    cx_roof, cy_roof = float(deck_poly.centroid.x), float(deck_poly.centroid.y)

    mesh.block('lead', cx_roof + 0.35, cy_roof - 0.25, z_roof_top, 2.20, 1.55, 0.32, e_ang)
    mesh.block('skylight', cx_roof + 0.35, cy_roof - 0.25, z_roof_top + 0.32, 1.96, 1.32, 0.24, e_ang)
    mesh.block('iron', cx_roof + 0.35, cy_roof - 0.25, z_roof_top + 0.56, 2.02, 0.08, 0.06, e_ang)

    mesh.block('lead', cx_roof - 2.35, cy_roof + 1.40, z_roof_top, 1.65, 1.15, 0.58, e_ang, top='zinc')

    # Party-wall brick chimney stacks (kept strictly inside footprint; top ~23.29m near lidar_p95=23.15)
    p0_w = edges[rear_idx]['p0']
    dw = edges[rear_idx]['dir']
    nw = edges[rear_idx]['normal']
    s1x = float(p0_w[0]) + 7.10 * float(dw[0]) - 2.15 * float(nw[0])
    s1y = float(p0_w[1]) + 7.10 * float(dw[1]) - 2.15 * float(nw[1])
    mesh.chimney_stack(s1x, s1y, z_roof_top - 0.15, l=1.50, w=0.72, h=0.35, ang=e_ang,
                       body_m='brick', cap_m='stone_warm', pot_m='terracotta', n_pots=3)

    s2x = float(p0_w[0]) + 1.05 * float(dw[0]) - 3.05 * float(nw[0])
    s2y = float(p0_w[1]) + 1.05 * float(dw[1]) - 3.05 * float(nw[1])
    mesh.chimney_stack(s2x, s2y, z_roof_top - 0.15, l=1.70, w=0.74, h=0.35, ang=e_ang + 1.5708,
                       body_m='brick', cap_m='stone_warm', pot_m='terracotta', n_pots=3)

    return mesh.to_payload()
