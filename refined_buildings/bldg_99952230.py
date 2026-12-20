"""Refined 3D architectural model for Building #20 (OSM ID: 99952230).

Real building: 352-353 Strand ("353 The Strand"), City of Westminster,
London WC2R 0HS / WC2R 0JE — between The Wellington (351 Strand) and
The Lyceum Tavern (354 Strand), directly opposite Lancaster Place and
adjacent to Somerset House.

Architectural character (Thomas Edward Collcutt, 1902):
- Edwardian Baroque / Free Classical Portland-stone commercial terrace
  (6 storeys: generous ground-floor shopfront + 3 lateral upper floors
  + 4th-floor balustraded balcony attic + 5th-floor slate mansard
  duplex penthouse).
- Grounded on a stepped dark granite plinth following the subtle W-to-E
  Strand slope (z = 12.63 m down to 12.38 m), extending cleanly to
  z_ground_min - 0.6 m.
- Ground floor: dark bronze/charcoal café shopfront (352-353 Strand,
  three wide glazed bays with recessed central entrance, fascia board,
  and dentilled shopfront cornice) flanked by rusticated Portland stone
  piers and a dedicated recessed residential portal on the east side
  (353 Strand) with keystone architrave, dark timber door, and fanlight.
- 1st–3rd floors (Strand frontage): dressed Portland stone ashlar
  divided into three classical bays by fluted pilasters, featuring a
  prominent central tripartite bay with projecting stone-and-iron
  balcony, flanking sash windows with triangular/cornice pediments,
  keystones, wrought-iron Juliet balconies, and a carved stone-and-gilt
  cartouche.
- Main entablature at z ~ 28.0–28.85 m with deep 4-stepped dentil
  cornice and pierced stone balustrade parapet fronting the 4th-floor
  setback penthouse balcony terrace.
- 5th-floor steep dark-slate mansard roof (eave 32.15 m, deck 35.80 m)
  with three lead-cheeked classical dormers facing Strand, central
  glazed roof lantern, twin brick chimney stacks with terracotta pots
  along the party walls, and a rear private roof terrace overlooking
  the L-shaped London stock brick light well.
"""
from __future__ import annotations

from math import atan2
import shapely as sh

from refined_buildings.common import ArchMesh


def _wall_with_opening(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    bu0: float, bu1: float, wu0: float, wu1: float,
    z_lo: float, z_hi: float, wz0: float, wz1: float,
    wall_m: str,
    d_back: float = -0.28,
    d_front: float = 0.0,
) -> None:
    """Build true masonry piers and spandrels framing a recessed opening."""
    if wz0 > z_lo + 0.01:
        mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny, bu0, bu1, d_back, d_front, z_lo, wz0)
    if z_hi > wz1 + 0.01:
        mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny, bu0, bu1, d_back, d_front, wz1, z_hi)
    if wu0 > bu0 + 0.01:
        mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny, bu0, wu0, d_back, d_front, wz0, wz1)
    if bu1 > wu1 + 0.01:
        mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny, wu1, bu1, d_back, d_front, wz0, wz1)


def _rusticated_pier(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z0: float, z1: float,
    m: str = 'stone',
    course_h: float = 0.56,
    proj: float = 0.09,
) -> None:
    """Banded rusticated Portland stone pier on the ground floor."""
    mesh.box_local(m, ox, oy, dx, dy, nx, ny, u0, u1, -0.30, 0.02, z0, z1)
    z = z0 + 0.04
    while z < z1 - 0.10:
        zt = min(z1 - 0.03, z + course_h - 0.06)
        mesh.box_local(m, ox, oy, dx, dy, nx, ny, u0 + 0.02, u1 - 0.02, 0.01, proj, z, zt)
        z += course_h


def _balustrade(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z_base: float, height: float = 0.96,
    d_offset: float = 0.0,
    m: str = 'trim',
    dies: tuple[float, ...] = (),
) -> None:
    """Classical pierced Portland stone balustrade with plinth, coping rail, and dies."""
    d0 = d_offset - 0.28
    d1 = d_offset + 0.04
    # Bottom plinth rail
    mesh.box_local(m, ox, oy, dx, dy, nx, ny, u0, u1, d0, d1, z_base, z_base + 0.18)
    # Top moulded coping rail
    mesh.box_local(m, ox, oy, dx, dy, nx, ny, u0 - 0.04, u1 + 0.04, d0 - 0.03, d1 + 0.04, z_base + height - 0.14, z_base + height)
    # Stone dies / pedestals
    die_spans: list[tuple[float, float]] = []
    for ud in dies:
        a, b = max(u0, ud - 0.24), min(u1, ud + 0.24)
        die_spans.append((a, b))
        mesh.box_local(m, ox, oy, dx, dy, nx, ny, a, b, d0 - 0.03, d1 + 0.05, z_base, z_base + height + 0.08)
        # Small classical stone finial cap on top of each die
        mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, a + 0.08, b - 0.08, d0 + 0.03, d1 - 0.01, z_base + height + 0.08, z_base + height + 0.28)
    # Turned/chamfered balusters between dies
    pitch = 0.28
    u = u0 + 0.16
    while u < u1 - 0.14:
        in_die = any(a - 0.08 <= u <= b + 0.08 for a, b in die_spans)
        if not in_die:
            mesh.box_local(m, ox, oy, dx, dy, nx, ny, u - 0.055, u + 0.055, d0 + 0.08, d1 - 0.08, z_base + 0.18, z_base + height - 0.14)
        u += pitch


def _cartouche(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    uc: float, zc: float,
    width: float = 0.88, height: float = 0.72,
) -> None:
    """Edwardian Baroque carved stone cartouche with subtle gilt emblem."""
    hw = width * 0.5
    hh = height * 0.5
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, uc - hw, uc + hw, 0.0, 0.14, zc - hh, zc + hh)
    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, uc - hw * 0.65, uc + hw * 0.65, 0.12, 0.22, zc - hh * 0.65, zc + hh * 0.55)
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, uc - hw * 0.30, uc + hw * 0.30, 0.18, 0.25, zc - hh * 0.25, zc + hh * 0.25)


def _iron_railing(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z_base: float, height: float = 1.02,
    d_pos: float = -0.10,
    m: str = 'iron',
) -> None:
    """Wrought-iron terrace railing with top/bottom rails and vertical pickets."""
    w = u1 - u0
    if w < 0.3:
        return
    mesh.box_local(m, ox, oy, dx, dy, nx, ny, u0, u1, d_pos - 0.025, d_pos + 0.025, z_base + height - 0.05, z_base + height)
    mesh.box_local(m, ox, oy, dx, dy, nx, ny, u0, u1, d_pos - 0.02, d_pos + 0.02, z_base + 0.08, z_base + 0.12)
    n = max(3, int(w / 0.24))
    for k in range(n + 1):
        ub = u0 + w * k / n
        t = 0.022 if k in (0, n) else 0.013
        mesh.box_local(m, ox, oy, dx, dy, nx, ny, ub - t, ub + t, d_pos - t, d_pos + t, z_base, z_base + height - 0.04)


def _build_strand_facade(
    mesh: ArchMesh,
    edge: dict,
    z_plinth_bot: float,
    z_gf_top: float,
    z_f1_top: float,
    z_f2_top: float,
    z_f3_top: float,
    z_cornice_top: float,
    z_f4_top: float,
) -> None:
    """Build the principal Edwardian Baroque Portland stone Strand elevation (Edge 1)."""
    ox, oy = edge['p0']
    dx, dy = edge['dir']
    nx, ny = edge['normal']
    L = edge['length']  # ~10.881 m
    zg0 = edge['z_ground_0']
    zg1 = edge['z_ground_1']
    z_plinth_top = max(zg0, zg1) + 0.42  # ~13.05 m

    # --- 1. GROUND FLOOR (z_plinth_bot .. z_gf_top = 17.30 m) ---
    # Stepped dark granite plinth following W-to-E slope
    mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, 0.0, L * 0.52, -0.32, 0.11, z_plinth_bot, zg0 + 0.42)
    mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, L * 0.50, L, -0.32, 0.11, z_plinth_bot, zg1 + 0.42)

    # Rusticated Portland stone piers framing the commercial frontage and 353 residential portal
    p_w0, p_w1 = 0.0, 0.84
    p_m0, p_m1 = 8.14, 8.84
    p_e0, p_e1 = L - 0.80, L
    _rusticated_pier(mesh, ox, oy, dx, dy, nx, ny, p_w0, p_w1, z_plinth_top, z_gf_top - 0.55)
    _rusticated_pier(mesh, ox, oy, dx, dy, nx, ny, p_m0, p_m1, z_plinth_top, z_gf_top - 0.55)
    _rusticated_pier(mesh, ox, oy, dx, dy, nx, ny, p_e0, p_e1, z_plinth_top, z_gf_top - 0.55)

    # Commercial bakery/cafe shopfront (352-353 Strand, u = 0.84 .. 8.14, width 7.30 m)
    sf_u0, sf_u1 = p_w1, p_m0
    sf_w = sf_u1 - sf_u0
    z_stall_top = z_plinth_top + 0.42  # ~13.47 m
    z_transom = 15.35
    z_fascia_bot = 15.95
    z_fascia_top = z_gf_top - 0.55  # 16.75 m

    # Dark granite stallriser under shop windows (left & right of central recessed doorway)
    door_u0 = sf_u0 + sf_w * 0.36
    door_u1 = sf_u0 + sf_w * 0.64
    mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, sf_u0, door_u0, -0.24, 0.06, z_plinth_bot, z_stall_top)
    mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, door_u1, sf_u1, -0.24, 0.06, z_plinth_bot, z_stall_top)
    mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, door_u0, door_u1, -0.58, 0.04, z_plinth_bot, max(zg0, zg1) + 0.06)

    # Warm interior backing behind shopfront glass
    mesh.box_local('window_warm', ox, oy, dx, dy, nx, ny, sf_u0 + 0.06, door_u0 - 0.06, -0.34, -0.26, z_stall_top, z_fascia_bot)
    mesh.box_local('window_warm', ox, oy, dx, dy, nx, ny, door_u1 + 0.06, sf_u1 - 0.06, -0.34, -0.26, z_stall_top, z_fascia_bot)

    # Clear glazing panels for left & right display windows
    for bay_u0, bay_u1 in ((sf_u0 + 0.08, door_u0 - 0.08), (door_u1 + 0.08, sf_u1 - 0.08)):
        mesh.box_local('glass_clear', ox, oy, dx, dy, nx, ny, bay_u0, bay_u1, -0.22, -0.17, z_stall_top + 0.05, z_fascia_bot - 0.05)
        # Outer dark charcoal/bronze shopfront frame
        mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, bay_u0 - 0.08, bay_u0, -0.24, 0.04, z_stall_top, z_fascia_bot)
        mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, bay_u1, bay_u1 + 0.08, -0.24, 0.04, z_stall_top, z_fascia_bot)
        mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, bay_u0 - 0.08, bay_u1 + 0.08, -0.24, 0.05, z_stall_top, z_stall_top + 0.07)
        mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, bay_u0 - 0.08, bay_u1 + 0.08, -0.24, 0.05, z_transom - 0.04, z_transom + 0.04)
        # Slender bronze vertical mullion dividing each display bay
        bm = 0.5 * (bay_u0 + bay_u1)
        mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, bm - 0.03, bm + 0.03, -0.20, -0.10, z_stall_top + 0.06, z_fascia_bot - 0.04)

    # Recessed central cafe entrance doorway (door_u0 .. door_u1)
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, door_u0 - 0.06, door_u0 + 0.06, -0.58, 0.04, max(zg0, zg1) + 0.06, z_fascia_bot)
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, door_u1 - 0.06, door_u1 + 0.06, -0.58, 0.04, max(zg0, zg1) + 0.06, z_fascia_bot)
    # Recessed double glazed doors
    mesh.box_local('glass_clear', ox, oy, dx, dy, nx, ny, door_u0 + 0.10, door_u1 - 0.10, -0.54, -0.48, max(zg0, zg1) + 0.12, z_transom - 0.05)
    mesh.box_local('window_warm', ox, oy, dx, dy, nx, ny, door_u0 + 0.10, door_u1 - 0.10, -0.60, -0.54, max(zg0, zg1) + 0.12, z_fascia_bot)
    dm = 0.5 * (door_u0 + door_u1)
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, dm - 0.04, dm + 0.04, -0.54, -0.44, max(zg0, zg1) + 0.10, z_transom)
    mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, dm - 0.18, dm - 0.13, -0.46, -0.39, 13.75, 14.35)
    mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, dm + 0.13, dm + 0.18, -0.46, -0.39, 13.75, 14.35)
    # Transom fanlight over entrance
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, door_u0, door_u1, -0.56, 0.02, z_transom - 0.05, z_transom + 0.06)
    mesh.box_local('glass_clear', ox, oy, dx, dy, nx, ny, door_u0 + 0.08, door_u1 - 0.08, -0.22, -0.16, z_transom + 0.06, z_fascia_bot - 0.04)

    # Dark fascia signboard with warm bronze/gold halo signage bar
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, sf_u0 - 0.02, sf_u1 + 0.02, -0.26, 0.12, z_fascia_bot, z_fascia_top)
    mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, sf_u0 + 0.12, sf_u1 - 0.12, 0.11, 0.15, z_fascia_bot + 0.08, z_fascia_bot + 0.13)
    mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, sf_u0 + 0.12, sf_u1 - 0.12, 0.11, 0.15, z_fascia_top - 0.13, z_fascia_top - 0.08)
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, sf_u0 + 1.55, sf_u1 - 1.55, 0.12, 0.16, z_fascia_bot + 0.30, z_fascia_top - 0.30)

    # Dedicated residential entrance portal for 353 Strand (u = p_m1 .. p_e0, width ~1.24 m)
    res_u0, res_u1 = p_m1, p_e0
    res_uc = 0.5 * (res_u0 + res_u1)
    mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, res_u0 - 0.04, res_u1 + 0.04, -0.45, 0.16, z_plinth_bot, zg1 + 0.18)
    # Recessed dark timber panelled door + glazed fanlight
    mesh.box_local('timber_dark', ox, oy, dx, dy, nx, ny, res_u0 + 0.06, res_u1 - 0.06, -0.42, -0.30, zg1 + 0.18, 15.10)
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, res_u0 + 0.12, res_u1 - 0.12, -0.30, -0.27, zg1 + 0.22, zg1 + 0.42)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, res_u0, res_u1, -0.44, 0.06, 15.10, 15.24)
    mesh.box_local('pane', ox, oy, dx, dy, nx, ny, res_u0 + 0.08, res_u1 - 0.08, -0.38, -0.30, 15.24, 15.88)
    mesh.box_local('ivory', ox, oy, dx, dy, nx, ny, res_uc - 0.025, res_uc + 0.025, -0.30, -0.24, 15.24, 15.88)
    # Moulded stone portal head & keystone above residential entrance
    mesh.box_local('stone', ox, oy, dx, dy, nx, ny, res_u0, res_u1, -0.30, 0.04, 15.88, z_fascia_top)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, res_u0 - 0.06, res_u1 + 0.06, 0.0, 0.14, 15.88, 16.12)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, res_uc - 0.14, res_uc + 0.14, 0.02, 0.20, 15.82, 16.28)

    # Full-width Portland stone ground-floor entablature & dentilled shopfront cornice
    mesh.box_local('stone', ox, oy, dx, dy, nx, ny, 0.0, L, -0.30, 0.04, z_fascia_top, z_gf_top)
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_gf_top - 0.42, m='trim', height=0.42, proj=0.34, steps=3, dentils=True)

    # --- 2. UPPER STOREYS 1, 2, 3 (z = 17.30 .. 28.00 m) — PORTLAND STONE ---
    # 3 balanced bays across L = 10.881 m:
    #   Left bay:   0.00 .. 3.45  (window 0.95 .. 2.75, width 1.80 m)
    #   Centre bay: 3.45 .. 7.43  (grand tripartite window 4.15 .. 6.73, width 2.58 m)
    #   Right bay:  7.43 .. L     (window 8.13 .. 9.93, width 1.80 m)
    bays = [
        (0.0, 3.45, 0.95, 2.75, False),
        (3.45, 7.43, 4.15, 6.73, True),
        (7.43, L, 8.13, 9.93, False),
    ]

    # Giant-order Portland stone pilasters framing all 3 bays across floors 1–3
    for uc_p, pw in ((0.36, 0.62), (3.45, 0.56), (7.43, 0.56), (L - 0.36, 0.62)):
        # Floors 1–2 giant-order pilaster
        mesh.pilaster(ox, oy, dx, dy, nx, ny, uc_p, z_gf_top, z_f2_top, width=pw, proj=0.19, m='trim', base_h=0.52, cap_h=0.46)
        # Floor 3 attic-order pilaster
        mesh.pilaster(ox, oy, dx, dy, nx, ny, uc_p, z_f2_top + 0.24, z_f3_top, width=pw * 0.92, proj=0.16, m='trim', base_h=0.30, cap_h=0.34)

    # Floor 1 (Piano Nobile: z = 17.30 .. 21.10 m)
    for bu0, bu1, wu0, wu1, is_center in bays:
        wz0 = z_gf_top + (0.42 if is_center else 0.72)
        wz1 = z_f1_top - 0.62
        _wall_with_opening(mesh, ox, oy, dx, dy, nx, ny, bu0, bu1, wu0, wu1, z_gf_top, z_f1_top, wz0, wz1, 'stone')
        mesh.recessed_window(
            ox, oy, dx, dy, nx, ny, wu0, wu1, wz0, wz1,
            reveal_m='trim', frame_m='ivory', glass_m='pane', sill_m='trim', lintel_m='trim',
            recess=0.25,
            mullions=2 if is_center else 1,
            transoms=2,
            sill_proj=0.16,
            lintel_h=0.24,
            lintel_proj=0.11,
            keystone=True,
            pediment='triangular' if is_center else 'cornice',
            balcony=True,
            iron_m='iron',
        )
        # Extra projecting stone balcony slab with console brackets on centre piano nobile bay
        if is_center:
            mesh.box_local('trim', ox, oy, dx, dy, nx, ny, wu0 - 0.28, wu1 + 0.28, 0.0, 0.62, wz0 - 0.22, wz0 + 0.02)
            for ub in (wu0 - 0.14, 0.5 * (wu0 + wu1), wu1 + 0.14):
                mesh.box_local('trim', ox, oy, dx, dy, nx, ny, ub - 0.11, ub + 0.11, 0.0, 0.46, wz0 - 0.56, wz0 - 0.22)
            _iron_railing(mesh, ox, oy, dx, dy, nx, ny, wu0 - 0.24, wu1 + 0.24, wz0 + 0.02, height=0.92, d_pos=0.56, m='iron')

    # Moulded string course between 1st and 2nd floor
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_f1_top - 0.18, m='trim', height=0.24, proj=0.20, steps=2, dentils=False)

    # Floor 2 (z = 21.10 .. 24.60 m)
    for bu0, bu1, wu0, wu1, is_center in bays:
        wz0 = z_f1_top + 0.70
        wz1 = z_f2_top - 0.62
        _wall_with_opening(mesh, ox, oy, dx, dy, nx, ny, bu0, bu1, wu0, wu1, z_f1_top, z_f2_top, wz0, wz1, 'stone')
        mesh.recessed_window(
            ox, oy, dx, dy, nx, ny, wu0, wu1, wz0, wz1,
            reveal_m='trim', frame_m='ivory', glass_m='pane', sill_m='trim', lintel_m='trim',
            recess=0.24,
            mullions=2 if is_center else 1,
            transoms=2,
            sill_proj=0.14,
            lintel_h=0.22,
            lintel_proj=0.10,
            keystone=True,
            pediment='cornice',
            balcony=False,
        )
        # Console sill brackets
        for ub in (wu0 + 0.12, wu1 - 0.12):
            mesh.box_local('trim', ox, oy, dx, dy, nx, ny, ub - 0.08, ub + 0.08, 0.0, 0.16, wz0 - 0.34, wz0 - 0.13)

    # Carved Edwardian cartouche in the spandrel above the 2nd-floor centre bay
    _cartouche(mesh, ox, oy, dx, dy, nx, ny, 0.5 * (4.15 + 6.73), z_f2_top - 0.18, width=0.92, height=0.68)

    # Projecting intermediate cornice between 2nd and 3rd floor
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_f2_top - 0.06, m='trim', height=0.30, proj=0.26, steps=2, dentils=False)

    # Floor 3 (z = 24.60 .. 28.00 m)
    for bu0, bu1, wu0, wu1, is_center in bays:
        wz0 = z_f2_top + 0.66
        wz1 = z_f3_top - 0.56
        _wall_with_opening(mesh, ox, oy, dx, dy, nx, ny, bu0, bu1, wu0, wu1, z_f2_top, z_f3_top, wz0, wz1, 'stone')
        mesh.recessed_window(
            ox, oy, dx, dy, nx, ny, wu0, wu1, wz0, wz1,
            reveal_m='trim', frame_m='ivory', glass_m='pane', sill_m='trim', lintel_m='trim',
            recess=0.23,
            mullions=2 if is_center else 1,
            transoms=1,
            sill_proj=0.14,
            lintel_h=0.20,
            lintel_proj=0.09,
            keystone=is_center,
            pediment=None,
            balcony=False,
        )

    # --- 3. MAIN CLASSICAL ENTABLATURE & DENTIL CORNICE (z = 28.00 .. 28.85 m) ---
    mesh.box_local('stone', ox, oy, dx, dy, nx, ny, 0.0, L, -0.32, 0.04, z_f3_top, z_cornice_top)
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_f3_top + 0.12, m='trim', height=0.73, proj=0.58, steps=4, dentils=True)

    # --- 4. 4TH FLOOR BALUSTRADED PENTHOUSE ATTIC (z = 28.85 .. 32.15 m) ---
    # Front pierced Portland stone balustrade along the main cornice edge (front balcony!)
    _balustrade(
        mesh, ox, oy, dx, dy, nx, ny,
        0.0, L, z_cornice_top, height=0.98, d_offset=0.10, m='trim',
        dies=(0.36, 3.45, 7.43, L - 0.36),
    )

    # Setback 4th-floor stone-faced attic wall (set back 0.48 m behind balustrade for front balcony)
    setback = 0.48
    sx = ox - setback * nx
    sy = oy - setback * ny
    # Balcony floor slab spanning from attic wall out to balustrade
    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, 0.0, L, -setback - 0.25, 0.14, z_cornice_top - 0.14, z_cornice_top + 0.02)

    for bu0, bu1, wu0, wu1, is_center in bays:
        wz0 = z_cornice_top + 0.14
        wz1 = z_f4_top - 0.56
        _wall_with_opening(mesh, sx, sy, dx, dy, nx, ny, bu0, bu1, wu0, wu1, z_cornice_top, z_f4_top, wz0, wz1, 'stone_warm', d_back=-0.28, d_front=0.0)
        mesh.recessed_window(
            sx, sy, dx, dy, nx, ny, wu0, wu1, wz0, wz1,
            reveal_m='trim', frame_m='ivory', glass_m='pane', sill_m='trim', lintel_m='trim',
            recess=0.22,
            mullions=2 if is_center else 1,
            transoms=2,
            sill_proj=0.10,
            lintel_h=0.18,
            lintel_proj=0.08,
            keystone=False,
            pediment=None,
            balcony=False,
        )

    # Moulded attic cornice at eave of 5th-floor mansard (z = 32.15 m)
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_f4_top - 0.32, m='trim', height=0.34, proj=0.26, steps=2, dentils=False)
    # Close the soffit gap between setback 4th-floor wall and the mansard eave at z_f4_top
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, 0.0, L, -setback - 0.30, 0.04, z_f4_top - 0.28, z_f4_top + 0.04)


def _build_lightwell_edge(
    mesh: ArchMesh,
    edge: dict,
    z_plinth_bot: float,
    floor_levels: list[tuple[float, float]],
    n_bays: int,
) -> None:
    """Build an exposed rear light-well elevation in warm London stock brick with recessed sash windows."""
    ox, oy = edge['p0']
    dx, dy = edge['dir']
    nx, ny = edge['normal']
    L = edge['length']
    z_top = floor_levels[-1][1]
    z_plinth_top = max(edge['z_ground_0'], edge['z_ground_1']) + 0.45

    # Granite/stone base plinth
    mesh.box_local('stone_dark', ox, oy, dx, dy, nx, ny, 0.0, L, -0.28, 0.06, z_plinth_bot, z_plinth_top)

    if n_bays <= 0:
        mesh.box_local('stock', ox, oy, dx, dy, nx, ny, 0.0, L, -0.28, 0.0, z_plinth_top, z_top)
    else:
        bay_w = L / n_bays
        for fi, (zlo, zhi) in enumerate(floor_levels):
            z_start = max(zlo, z_plinth_top) if fi == 0 else zlo
            if zhi <= z_start + 1.2:
                mesh.box_local('stock', ox, oy, dx, dy, nx, ny, 0.0, L, -0.28, 0.0, z_start, zhi)
                continue
            for bi in range(n_bays):
                bu0 = bi * bay_w
                bu1 = (bi + 1) * bay_w
                ww = min(1.48, bay_w * 0.56)
                uc = 0.5 * (bu0 + bu1)
                wu0, wu1 = uc - ww * 0.5, uc + ww * 0.5
                wz0 = z_start + (0.85 if fi == 0 else 0.72)
                wz1 = zhi - 0.55
                _wall_with_opening(mesh, ox, oy, dx, dy, nx, ny, bu0, bu1, wu0, wu1, z_start, zhi, wz0, wz1, 'stock')
                mesh.recessed_window(
                    ox, oy, dx, dy, nx, ny, wu0, wu1, wz0, wz1,
                    reveal_m='trim', frame_m='ivory', glass_m='pane', sill_m='trim', lintel_m='trim',
                    recess=0.20,
                    mullions=1,
                    transoms=1,
                    sill_proj=0.10,
                    lintel_h=0.18,
                    lintel_proj=0.06,
                    keystone=False,
                    pediment=None,
                    balcony=False,
                )

    # Subtle stone string courses at 1st and 3rd floor levels and coping at rear terrace eave
    for zs in (floor_levels[0][1], floor_levels[3][1]):
        mesh.box_local('trim', ox, oy, dx, dy, nx, ny, 0.0, L, -0.04, 0.09, zs - 0.10, zs + 0.08)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, 0.0, L, -0.32, 0.12, z_top - 0.18, z_top + 0.10)
    # Wrought-iron railings along the rear private roof terrace above the light well
    _iron_railing(mesh, ox, oy, dx, dy, nx, ny, 0.06, L - 0.06, z_top + 0.10, height=1.02, d_pos=-0.04, m='iron')


def build_refined(spec: dict) -> list:
    mesh = ArchMesh(spec['label'])

    poly_data = spec['polygons'][0]
    poly = sh.Polygon(poly_data['exterior'], poly_data.get('interiors', []))
    poly = sh.orient_polygons(poly)
    edges = poly_data['edges']

    z_ground_min = float(spec['z_ground_min'])
    z_plinth_bot = z_ground_min - 0.60  # 11.78 m — grounded solidly below sloped street

    # Floor elevations matching 6 storeys (GF + 1st–3rd lateral flats + 4th–5th duplex penthouse)
    # and LiDAR height profile (p50 = 34.68 m, p75 = 35.76 m, z_current_max = 36.05 m, p95 = 37.77 m)
    z_gf_top = 17.30       # 4.7 m ground floor
    z_f1_top = 21.10       # 3.8 m piano nobile
    z_f2_top = 24.60       # 3.5 m 2nd floor
    z_f3_top = 28.00       # 3.4 m 3rd floor
    z_cornice_top = 28.85  # 0.85 m main dentil cornice
    z_f4_top = 32.15       # 3.3 m 4th floor (lower duplex penthouse / front balcony)
    z_roof_top = 35.80     # 3.65 m 5th floor steep dark-slate mansard

    floor_levels = [
        (z_plinth_bot, z_gf_top),
        (z_gf_top, z_f1_top),
        (z_f1_top, z_f2_top),
        (z_f2_top, z_f3_top),
        (z_f3_top, z_f4_top),
    ]

    # 1. Inner watertight backing core inset by 0.34 m so no light leaks through window reveals
    inner_core = poly.buffer(-0.34, join_style=2)
    if not inner_core.is_empty:
        mesh.extrude_polygon_walls('umber', inner_core, z_plinth_bot, z_f4_top)
        mesh.cap_polygon('lead', inner_core, z_f4_top - 0.05)

    # Ground cap at base
    mesh.cap_polygon('concrete', poly, z_plinth_bot)

    # 2. Per-edge facade & party-wall articulation
    strand_edge = None
    for idx, edge in enumerate(edges):
        ox, oy = edge['p0']
        dx, dy = edge['dir']
        nx, ny = edge['normal']
        L = edge['length']

        if edge['is_party_wall']:
            # Clean London stock brick party wall — ZERO windows, ZERO outward protrusions
            mesh.box_local('stock', ox, oy, dx, dy, nx, ny, 0.0, L, -0.35, 0.0, z_plinth_bot, z_f4_top + 0.55)
            # Flush stone coping on top of party-wall parapet (stays strictly inside d <= 0.0)
            mesh.box_local('trim', ox, oy, dx, dy, nx, ny, 0.0, L, -0.38, 0.0, z_f4_top + 0.55, z_f4_top + 0.72)
        elif edge['nearest_street'] == 'Strand' and edge['street_dist'] < 3.0 and L > 6.0:
            # Principal Strand street elevation (Edge 1, 10.881 m)
            strand_edge = edge
            _build_strand_facade(
                mesh, edge,
                z_plinth_bot, z_gf_top, z_f1_top, z_f2_top, z_f3_top, z_cornice_top, z_f4_top,
            )
        else:
            # Exposed rear light-well / courtyard walls (Edges 4, 5, 6, 7)
            if L >= 5.5:
                n_bays = 2
            elif L >= 2.1:
                n_bays = 1
            else:
                n_bays = 0
            _build_lightwell_edge(mesh, edge, z_plinth_bot, floor_levels, n_bays)

    # 3. 5th-floor steep dark-slate mansard roof (z = 32.15 .. 35.80 m)
    # Inset slightly along party walls so parapet stays flush; mansard rises cleanly to 35.80 m
    mansard_base = poly.buffer(-0.08, join_style=2)
    inner_roof = mesh.mansard_roof(
        mansard_base, z_eave=z_f4_top, z_top=z_roof_top, inset=1.35,
        slope_m='slate_dark', cap_m='lead', parapet_m='trim', parapet_h=0.0,
    )

    # Standing-seam lead flashing ribs & dormers on Strand mansard slope
    if strand_edge is not None:
        ox, oy = strand_edge['p0']
        dx, dy = strand_edge['dir']
        nx, ny = strand_edge['normal']
        L = strand_edge['length']
        ang = atan2(dy, dx)

        # Shift dormer origin slightly inward so dormers sit cleanly in the sloped mansard
        d_shift = 0.42
        mx, my = ox - d_shift * nx, oy - d_shift * ny

        # 3 classical lead-cheeked dormer windows aligned with the 3 Strand facade bays
        dormer_specs = [
            (1.85, 1.38, 1.72),
            (5.44, 1.72, 1.88),  # Wider central dormer over tripartite bay
            (9.03, 1.38, 1.72),
        ]
        for uc, dw, dh in dormer_specs:
            mesh.dormer_window(
                mx, my, dx, dy, nx, ny,
                uc=uc, z0=z_f4_top + 0.55,
                width=dw, height=dh, depth=1.35,
                cheek_m='lead', frame_m='ivory', glass_m='pane', roof_m='lead',
            )

        # Lead ridge coping along front mansard brow
        mesh.box_local('lead', ox, oy, dx, dy, nx, ny, 1.20, L - 1.20, -1.52, -1.32, z_roof_top - 0.04, z_roof_top + 0.14)

        # Rear courtyard dormers on Edge 4 (6.78 m west-facing light-well slope)
        for edge in edges:
            if not edge['is_party_wall'] and edge is not strand_edge and edge['length'] >= 5.5:
                eox, eoy = edge['p0']
                edx, edy = edge['dir']
                enx, eny = edge['normal']
                emx, emy = eox - 0.40 * enx, eoy - 0.40 * eny
                for uc_r in (edge['length'] * 0.30, edge['length'] * 0.72):
                    mesh.dormer_window(
                        emx, emy, edx, edy, enx, eny,
                        uc=uc_r, z0=z_f4_top + 0.55,
                        width=1.22, height=1.55, depth=1.15,
                        cheek_m='lead', frame_m='ivory', glass_m='pane', roof_m='lead',
                    )

        # 4. Detailed Roofscape: glazed skylight lantern, chimneys with terracotta pots, plant screen
        # Compute interior roof anchor points along Strand direction (dx, dy) and inward normal (-nx, -ny)
        ix, iy = -nx, -ny  # inward from Strand toward rear

        # Central glazed roof lantern over penthouse & stair core
        lan_x = ox + 5.44 * dx + 5.40 * ix
        lan_y = oy + 5.44 * dy + 5.40 * iy
        if poly.contains(sh.Point(lan_x, lan_y)):
            # Lead curb base
            mesh.block('lead', lan_x, lan_y, z_roof_top, 2.85, 1.95, 0.38, ang)
            # Glazed lantern body
            mesh.block('skylight', lan_x, lan_y, z_roof_top + 0.38, 2.65, 1.75, 0.48, ang, top='skylight')
            # Iron ridge bar & mullions
            mesh.block('iron', lan_x, lan_y, z_roof_top + 0.86, 2.70, 0.12, 0.14, ang)
            for off in (-0.85, 0.0, 0.85):
                mesh.block('iron', lan_x + off * dx, lan_y + off * dy, z_roof_top + 0.38, 0.07, 1.80, 0.52, ang)

        # Twin London brick chimney stacks along East and West party walls (rising to ~37.3 m, matching lidar_p95 = 37.77 m)
        chim_w_x = ox + 0.88 * dx + 5.60 * ix
        chim_w_y = oy + 0.88 * dy + 5.60 * iy
        if poly.contains(sh.Point(chim_w_x, chim_w_y)):
            mesh.chimney_stack(
                chim_w_x, chim_w_y, z_f4_top + 1.80,
                l=2.10, w=0.82, h=2.75, ang=ang + 1.5707963,
                body_m='brick', cap_m='trim', pot_m='terracotta', n_pots=4,
            )

        chim_e_x = ox + (L - 0.88) * dx + 6.20 * ix
        chim_e_y = oy + (L - 0.88) * dy + 6.20 * iy
        if poly.contains(sh.Point(chim_e_x, chim_e_y)):
            mesh.chimney_stack(
                chim_e_x, chim_e_y, z_f4_top + 1.80,
                l=2.20, w=0.82, h=2.85, ang=ang + 1.5707963,
                body_m='brick', cap_m='trim', pot_m='terracotta', n_pots=4,
            )

        # Compact zinc/lead rooftop lift overrun & acoustic plant screen on the rear NE wing
        plant_x = ox + (L - 2.60) * dx + 14.80 * ix
        plant_y = oy + (L - 2.60) * dy + 14.80 * iy
        if poly.contains(sh.Point(plant_x, plant_y)):
            mesh.block('lead', plant_x, plant_y, z_roof_top, 2.40, 2.10, 1.15, ang, top='zinc')
            mesh.block('zinc', plant_x, plant_y, z_roof_top + 1.15, 2.50, 2.20, 0.10, ang)

    return mesh.to_payload()
