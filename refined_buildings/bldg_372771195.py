"""Refined 3D architectural model of Crompton House, 95 Aldwych, London WC2B 4JF.

OSM ID: 372771195
Style: Early-20th-century Edwardian / Interwar Neo-Classical Portland stone office
building (7 main storeys + 2-storey slate mansard = 9 storeys) on the north-east arc
of Aldwych in the Strand Conservation Area, adjacent to LSE's Clement House.

Key architectural features:
- Sloped dark granite plinth grounded cleanly below street level (Aldwych & Clement's Inn)
- Rusticated Portland stone ground floor with central monumental entrance portal
  (bronze canopy, arched fanlight, keystone) and flanking dark-framed commercial bays
- True 3D pierced masonry facades (no wall occlusion on recessed windows) with black-framed
  multi-pane metal windows, carved stone architraves, sills, pediments, and Juliet balconies
- Giant-order classical pilasters spanning Floors 2-5, dentilled main entablature cornice,
  6th-floor attic stone storey, and carved stone roof balustrade
- Two-storey Welsh slate mansard roof with two tiers of lead-cheeked dormers on exposed
  elevations, rooftop terrace with timber decking/planters & stair/lift pavilion, glazed
  stairwell skylight lantern, and London chimney stacks with terracotta pots
- Strictly clean party walls on adjoining SE and NW boundaries
"""
from __future__ import annotations

from math import atan2, hypot
import shapely as sh
from shapely.geometry import Polygon

from refined_buildings.common import ArchMesh


def _is_aldwych_edge(edge: dict) -> bool:
    """Return True if this non-party-wall edge is the principal Aldwych street facade."""
    if edge['is_party_wall']:
        return False
    return edge.get('nearest_street') == 'Aldwych' and edge.get('street_dist', 99.0) < 22.0


def _pierced_wall_band(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    el: float, z_lo: float, z_hi: float,
    openings: list[tuple[float, float, float, float]],
    wall_m: str = 'stone',
    depth: float = 0.28,
) -> None:
    """Build a solid masonry wall band from d=-depth to d=0 with true rectangular openings.

    Each opening is (u0, u1, oz0, oz1) strictly within [0, el] x [z_lo, z_hi].
    All openings in a storey band are sorted by u0 and non-overlapping.
    """
    if z_hi <= z_lo + 1e-4:
        return
    # Continuous inner backing plane behind openings is handled by recessed window/shopfront
    # elements; here we build full-depth piers and spandrels flush with d=0.
    ops = sorted(openings, key=lambda o: o[0])
    cur_u = 0.0
    for u0, u1, oz0, oz1 in ops:
        u0c = max(cur_u, u0)
        u1c = min(el, u1)
        if u0c > cur_u + 1e-3:
            mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny, cur_u, u0c, -depth, 0.0, z_lo, z_hi)
        if u1c > u0c + 1e-3:
            if oz0 > z_lo + 1e-3:
                mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny, u0c, u1c, -depth, 0.0, z_lo, oz0)
            if z_hi > oz1 + 1e-3:
                mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny, u0c, u1c, -depth, 0.0, oz1, z_hi)
        cur_u = max(cur_u, u1c)
    if el > cur_u + 1e-3:
        mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny, cur_u, el, -depth, 0.0, z_lo, z_hi)


def _add_rustication_courses(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z0: float, z1: float,
    m: str = 'stone_warm', course_h: float = 0.48, proj: float = 0.06,
) -> None:
    """Horizontal channelled rustication bands on ground-floor Portland stone piers."""
    if u1 - u0 < 0.25 or z1 - z0 < 0.55:
        return
    z = z0 + 0.06
    while z + course_h * 0.70 < z1:
        mesh.box_local(m, ox, oy, dx, dy, nx, ny, u0 + 0.02, u1 - 0.02, -0.01, proj, z, z + course_h * 0.74)
        z += course_h


def _add_classical_pilaster(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    uc: float, z0: float, z1: float,
    width: float = 0.64, proj: float = 0.20, m: str = 'trim',
) -> None:
    """Giant-order classical pilaster with Attic base, fluted-feel shaft, and stepped capital."""
    hw = width * 0.5
    # Shaft
    mesh.box_local(m, ox, oy, dx, dy, nx, ny, uc - hw, uc + hw, -0.02, proj, z0 + 0.48, z1 - 0.52)
    # Recessed inner shaft panel detail
    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, uc - hw * 0.55, uc + hw * 0.55, proj - 0.02, proj + 0.025, z0 + 0.65, z1 - 0.68)
    # Stepped Attic base
    mesh.box_local(m, ox, oy, dx, dy, nx, ny, uc - hw - 0.09, uc + hw + 0.09, -0.02, proj + 0.09, z0, z0 + 0.26)
    mesh.box_local(m, ox, oy, dx, dy, nx, ny, uc - hw - 0.04, uc + hw + 0.04, -0.02, proj + 0.04, z0 + 0.26, z0 + 0.48)
    # Stepped Ionic/Corinthian necking & abacus capital
    mesh.box_local(m, ox, oy, dx, dy, nx, ny, uc - hw - 0.04, uc + hw + 0.04, -0.02, proj + 0.05, z1 - 0.52, z1 - 0.28)
    mesh.box_local(m, ox, oy, dx, dy, nx, ny, uc - hw - 0.11, uc + hw + 0.11, -0.02, proj + 0.12, z1 - 0.28, z1)


def _add_entrance_portal(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z_lo: float, z_hi: float,
) -> None:
    """Monumental street-level entrance portal for 95 Aldwych with bronze canopy and fanlight."""
    w = u1 - u0
    h = z_hi - z_lo
    um = 0.5 * (u0 + u1)
    recess = 0.36
    ft = 0.12

    # Stone architrave surround & keystone
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, u0 - 0.14, u0 + 0.02, -recess, 0.12, z_lo, z_hi + 0.16)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, u1 - 0.02, u1 + 0.14, -recess, 0.12, z_lo, z_hi + 0.16)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, u0 - 0.16, u1 + 0.16, -recess, 0.14, z_hi, z_hi + 0.24)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, um - 0.18, um + 0.18, 0.0, 0.22, z_hi - 0.06, z_hi + 0.38)

    # Granite threshold step
    mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, u0 - 0.10, u1 + 0.10, -recess, 0.26, z_lo - 0.18, z_lo + 0.08)

    # Deep bronze/dark metal door frame & backing glazing
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u0, u0 + ft, -recess, 0.03, z_lo, z_hi)
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u1 - ft, u1, -recess, 0.03, z_lo, z_hi)
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u0, u1, -recess, 0.03, z_hi - ft, z_hi)

    # Glazed double lobby doors + illuminated interior warmth
    z_transom = z_lo + h * 0.72
    gd = -recess + 0.05
    mesh.box_local('window_warm', ox, oy, dx, dy, nx, ny, u0 + ft, u1 - ft, gd - 0.03, gd, z_lo + 0.08, z_hi - ft)
    # Bronze door stiles, meeting stile & kickplates
    mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, um - 0.045, um + 0.045, gd, gd + 0.07, z_lo + 0.08, z_transom)
    mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, u0 + ft, u1 - ft, gd, gd + 0.07, z_lo + 0.08, z_lo + 0.36)
    mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, u0 + ft, u1 - ft, gd, gd + 0.08, z_transom - 0.05, z_transom + 0.06)
    # Fanlight radial/vertical mullions above transom
    for frac in (0.28, 0.50, 0.72):
        uf = u0 + ft + (w - 2 * ft) * frac
        mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, uf - 0.025, uf + 0.025, gd, gd + 0.06, z_transom + 0.06, z_hi - ft)

    # Projecting classical bronze/dark metal entrance canopy with address fascia
    z_canopy = z_transom + 0.04
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u0 - 0.18, u1 + 0.18, -0.04, 0.78, z_canopy, z_canopy + 0.18, top_m='lead')
    mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, u0 - 0.20, u1 + 0.20, 0.74, 0.82, z_canopy + 0.02, z_canopy + 0.16)
    # Decorative gold/brass address plaque highlight on canopy front
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, um - 0.34, um + 0.34, 0.80, 0.84, z_canopy + 0.05, z_canopy + 0.13)
    # Side console brackets supporting canopy
    for ub in (u0 - 0.10, u1 + 0.10):
        mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, ub - 0.05, ub + 0.05, 0.0, 0.62, z_canopy - 0.26, z_canopy)


def _add_ground_bay(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z_lo: float, z_hi: float,
    is_main: bool = True,
) -> None:
    """Recessed ground-floor commercial/office window bay with dark granite stallriser."""
    w = u1 - u0
    h = z_hi - z_lo
    recess = 0.26 if is_main else 0.22
    ft = 0.09
    z_stall = z_lo + (0.68 if is_main else 0.55)

    # Dark metal surround
    frame_m = 'shopfront_dark' if is_main else 'iron'
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, u0, u0 + ft, -recess, 0.03, z_lo, z_hi)
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, u1 - ft, u1, -recess, 0.03, z_lo, z_hi)
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, u0, u1, -recess, 0.03, z_hi - ft, z_hi)

    # Dark granite stallriser with stone sill
    mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, u0 + ft, u1 - ft, -recess * 0.45, 0.05, z_lo, z_stall)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, u0 - 0.05, u1 + 0.05, -0.02, 0.12, z_stall - 0.04, z_stall + 0.08)

    # Recessed glass & black/bronze mullions
    gd = -recess + 0.05
    glass_m = 'glass_clear' if is_main else 'pane'
    mesh.box_local(glass_m, ox, oy, dx, dy, nx, ny, u0 + ft, u1 - ft, gd - 0.03, gd, z_stall + 0.08, z_hi - ft)
    z_tr = z_stall + (z_hi - z_stall) * 0.72
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, u0 + ft, u1 - ft, gd, gd + 0.06, z_tr - 0.035, z_tr + 0.035)
    um = 0.5 * (u0 + u1)
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, um - 0.03, um + 0.03, gd, gd + 0.06, z_stall + 0.08, z_hi - ft)

    # Stone lintel & keystone on main facade
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, u0 - 0.08, u1 + 0.08, -0.02, 0.11 if is_main else 0.07, z_hi, z_hi + 0.20)
    if is_main:
        mesh.box_local('trim', ox, oy, dx, dy, nx, ny, um - 0.12, um + 0.12, 0.0, 0.16, z_hi - 0.04, z_hi + 0.30)


def _add_stone_balustrade(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z0: float, height: float = 0.98,
    pier_us: list[float] | None = None,
) -> None:
    """Classical Portland stone parapet balustrade with solid die piers and turned balusters."""
    if u1 - u0 < 1.0:
        return
    # Bottom plinth rail & top coping rail
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, u0, u1, -0.34, 0.14, z0, z0 + 0.18)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, u0 - 0.04, u1 + 0.04, -0.36, 0.18, z0 + height - 0.16, z0 + height)

    # Die piers aligned with facade pilasters/ends
    if not pier_us:
        pier_us = [u0 + 0.25, u1 - 0.25]
    pier_spans = []
    for up in pier_us:
        pu0 = max(u0, up - 0.30)
        pu1 = min(u1, up + 0.30)
        mesh.box_local('trim', ox, oy, dx, dy, nx, ny, pu0, pu1, -0.36, 0.18, z0, z0 + height + 0.06)
        pier_spans.append((pu0, pu1))

    # Balusters between die piers
    pier_spans.sort()
    segs = []
    cur = u0
    for pu0, pu1 in pier_spans:
        if pu0 > cur + 0.22:
            segs.append((cur, pu0))
        cur = max(cur, pu1)
    if u1 > cur + 0.22:
        segs.append((cur, u1))

    for sa, sb in segs:
        span = sb - sa
        nb = max(2, int(span / 0.28))
        for k in range(nb):
            ub = sa + (k + 0.5) * span / nb
            mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, ub - 0.045, ub + 0.045, -0.22, -0.06, z0 + 0.18, z0 + height - 0.16)


def _add_dormer_detailed(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    uc: float, z0: float, width: float = 1.45, height: float = 1.75, depth: float = 1.40,
    is_main: bool = True, warm: bool = False,
) -> None:
    """Classical lead-cheeked mansard dormer with dark-framed multi-pane window and pediment."""
    hw = width * 0.5
    cheek_m = 'lead'
    roof_m = 'lead'
    frame_m = 'iron'
    glass_m = 'window_warm' if warm else 'pane'

    # Dormer body box
    mesh.box_local(cheek_m, ox, oy, dx, dy, nx, ny, uc - hw, uc + hw, -depth, 0.08, z0, z0 + height, top_m=roof_m)
    # Stone/lead sill
    mesh.box_local('trim' if is_main else 'lead', ox, oy, dx, dy, nx, ny, uc - hw - 0.06, uc + hw + 0.06, -0.05, 0.16, z0 - 0.09, z0 + 0.04)
    # Classical cornice & stepped triangular pediment cap
    mesh.box_local(roof_m, ox, oy, dx, dy, nx, ny, uc - hw - 0.10, uc + hw + 0.10, -depth - 0.04, 0.18, z0 + height, z0 + height + 0.12)
    if is_main:
        mesh.box_local(roof_m, ox, oy, dx, dy, nx, ny, uc - hw * 0.70, uc + hw * 0.70, -depth, 0.16, z0 + height + 0.12, z0 + height + 0.28)
        mesh.box_local(roof_m, ox, oy, dx, dy, nx, ny, uc - hw * 0.35, uc + hw * 0.35, -depth, 0.15, z0 + height + 0.28, z0 + height + 0.42)
    else:
        mesh.box_local(roof_m, ox, oy, dx, dy, nx, ny, uc - hw * 0.85, uc + hw * 0.85, -depth, 0.14, z0 + height + 0.12, z0 + height + 0.24)

    # Recessed dormer window glass & dark metal cross-frames
    mesh.box_local(glass_m, ox, oy, dx, dy, nx, ny, uc - hw + 0.14, uc + hw - 0.14, 0.04, 0.09, z0 + 0.14, z0 + height - 0.12)
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, uc - hw + 0.12, uc - hw + 0.18, 0.06, 0.12, z0 + 0.12, z0 + height - 0.10)
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, uc + hw - 0.18, uc + hw - 0.12, 0.06, 0.12, z0 + 0.12, z0 + height - 0.10)
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, uc - 0.025, uc + 0.025, 0.06, 0.12, z0 + 0.14, z0 + height - 0.12)
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, uc - hw + 0.14, uc + hw - 0.14, 0.06, 0.12, z0 + height * 0.52 - 0.025, z0 + height * 0.52 + 0.025)


def build_refined(spec: dict) -> list:
    """Construct the refined 3D mesh payload for Crompton House, 95 Aldwych (OSM 372771195)."""
    mesh = ArchMesh(spec['label'])

    poly_data = spec['polygons'][0]
    ext_coords = [(float(p[0]), float(p[1])) for p in poly_data['exterior']]
    poly = sh.orient_polygons(Polygon(ext_coords))
    edges = poly_data['edges']

    # Vertical datum levels calibrated to z_ground_min=12.63, z_ground_max=13.95,
    # z_current_max=44.3, lidar_p75=44.4, lidar_p95=46.89
    z_base = float(spec['z_ground_min']) - 0.60  # 12.03 m (grounded below lowest street)
    z_gf_datum = 13.80     # Aldwych street datum
    z_gf_top = 18.30       # Top of rusticated ground storey (4.50 m)
    z_fl1_top = 21.85      # Top of 1st floor / piano nobile (3.55 m)
    z_fl2_top = 25.15      # Top of 2nd floor (3.30 m)
    z_fl3_top = 28.45      # Top of 3rd floor (3.30 m)
    z_fl4_top = 31.75      # Top of 4th floor (3.30 m)
    z_fl5_top = 35.05      # Top of 5th floor / main entablature cornice (3.30 m)
    z_eave = 38.65         # Top of 6th floor / attic stone storey (3.60 m)

    # 2-storey Welsh slate mansard roof (Levels 7 & 8)
    z_mansard_mid = 41.65  # Top of lower mansard slope (Level 7)
    z_mansard_top = 44.35  # Top of upper mansard flat deck (Level 8, matches lidar_p75=44.4)

    upper_floors = [
        (1, z_gf_top, z_fl1_top),
        (2, z_fl1_top, z_fl2_top),
        (3, z_fl2_top, z_fl3_top),
        (4, z_fl3_top, z_fl4_top),
        (5, z_fl4_top, z_fl5_top),
        (6, z_fl5_top, z_eave),
    ]

    # 1. Ground slab cap & clean party walls
    mesh.cap_polygon('granite_dark', poly, z_base)
    for edge in edges:
        if not edge['is_party_wall']:
            continue
        ox, oy = float(edge['p0'][0]), float(edge['p0'][1])
        dx, dy = float(edge['dir'][0]), float(edge['dir'][1])
        nx, ny = float(edge['normal'][0]), float(edge['normal'][1])
        el = float(edge['length'])
        zg_hi = max(float(edge['z_ground_0']), float(edge['z_ground_1']))
        z_plinth = zg_hi + 0.55

        # Clean flush party wall (granite base + warm stone masonry, zero protrusions)
        p0 = (ox, oy)
        p1 = (ox + el * dx, oy + el * dy)
        mesh.quad('granite_dark', (p0[0], p0[1], z_base), (p1[0], p1[1], z_base), (p1[0], p1[1], z_plinth), (p0[0], p0[1], z_plinth))
        mesh.quad('stone_warm', (p0[0], p0[1], z_plinth), (p1[0], p1[1], z_plinth), (p1[0], p1[1], z_eave), (p0[0], p0[1], z_eave))
        # Flush stone coping wall extending slightly above eave to enclose mansard party edge
        mesh.box_local('trim', ox, oy, dx, dy, nx, ny, 0.0, el, -0.36, 0.0, z_eave, z_eave + 0.85)

    # 2. Exposed Facades (Edge 0 Aldwych front & Edge 2 Clement's Inn rear)
    for edge in edges:
        if edge['is_party_wall']:
            continue
        ox, oy = float(edge['p0'][0]), float(edge['p0'][1])
        dx, dy = float(edge['dir'][0]), float(edge['dir'][1])
        nx, ny = float(edge['normal'][0]), float(edge['normal'][1])
        el = float(edge['length'])
        zg0 = float(edge['z_ground_0'])
        zg1 = float(edge['z_ground_1'])
        zg_lo = min(zg0, zg1)
        zg_hi = max(zg0, zg1)
        is_main = _is_aldwych_edge(edge)

        # Sloped dark granite plinth base along street edge
        z_plinth_top = zg_hi + 0.42
        mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, 0.0, el, -0.28, 0.05, z_base, z_plinth_top)
        # Sloped plinth coping moulding
        mesh.box_local('trim', ox, oy, dx, dy, nx, ny, 0.0, el, -0.02, 0.09, z_plinth_top - 0.04, z_plinth_top + 0.08)

        # Symmetrical 5-bay layout across ~15.5m (Aldwych) and ~15.9m (Clement's Inn)
        n_bays = 5
        margin = 1.15 if is_main else 1.10
        bay_step = (el - 2.0 * margin) / n_bays
        bay_centers = [margin + (i + 0.5) * bay_step for i in range(n_bays)]

        # --- Ground Floor (z_plinth_top .. z_gf_top) ---
        gf_openings = []
        gf_win_lo = max(zg_hi + 0.05, z_gf_datum) if is_main else (zg_hi + 0.20)
        gf_win_hi = z_gf_top - 0.72
        for bi, uc in enumerate(bay_centers):
            is_portal = is_main and (bi == 2)
            hw = min(1.08, bay_step * 0.40) if is_portal else min(0.92, bay_step * 0.34)
            oz0 = (zg_lo + 0.02) if is_portal else gf_win_lo
            oz1 = (z_gf_top - 0.55) if is_portal else gf_win_hi
            gf_openings.append((uc - hw, uc + hw, oz0, oz1))

        # Pierced Portland stone ground-floor masonry wall
        _pierced_wall_band(
            mesh, ox, oy, dx, dy, nx, ny, el,
            z_plinth_top, z_gf_top, gf_openings,
            wall_m='stone', depth=0.38 if is_main else 0.28,
        )

        # Ground-floor rustication courses on piers between openings
        pier_intervals = []
        prev_u = 0.0
        for u0, u1, _, _ in gf_openings:
            if u0 > prev_u + 0.20:
                pier_intervals.append((prev_u, u0))
            prev_u = u1
        if el > prev_u + 0.20:
            pier_intervals.append((prev_u, el))
        for pu0, pu1 in pier_intervals:
            _add_rustication_courses(
                mesh, ox, oy, dx, dy, nx, ny, pu0, pu1,
                z_plinth_top + 0.12, z_gf_top - 0.22,
                m='stone_warm', course_h=0.46 if is_main else 0.52, proj=0.065 if is_main else 0.04,
            )

        # Populate ground-floor portal & commercial/office bays
        for bi, (u0, u1, oz0, oz1) in enumerate(gf_openings):
            if is_main and bi == 2:
                _add_entrance_portal(mesh, ox, oy, dx, dy, nx, ny, u0, u1, oz0, oz1)
            else:
                _add_ground_bay(mesh, ox, oy, dx, dy, nx, ny, u0, u1, oz0, oz1, is_main=is_main)

        # Ground-floor entablature / string course at z_gf_top
        mesh.cornice_band(
            ox, oy, dx, dy, nx, ny, 0.0, el, z_gf_top - 0.12,
            m='trim', height=0.38 if is_main else 0.26, proj=0.30 if is_main else 0.16,
            steps=3 if is_main else 2, dentils=False,
        )

        # --- Upper Storeys (Floors 1 to 6) ---
        for fl_idx, z_lo, z_hi in upper_floors:
            fh = z_hi - z_lo
            win_sill_off = 0.68 if fl_idx == 1 else (0.78 if fl_idx == 6 else 0.72)
            win_head_off = 0.62 if fl_idx == 1 else (0.72 if fl_idx == 6 else 0.56)
            wz0 = z_lo + win_sill_off
            wz1 = z_hi - win_head_off

            fl_openings = []
            for bi, uc in enumerate(bay_centers):
                hw = min(0.84, bay_step * 0.31) if is_main else min(0.76, bay_step * 0.29)
                if fl_idx == 6:
                    hw *= 0.92  # Slightly tighter attic windows
                fl_openings.append((uc - hw, uc + hw, wz0, wz1))

            # True pierced Portland stone wall band
            _pierced_wall_band(
                mesh, ox, oy, dx, dy, nx, ny, el,
                z_lo, z_hi, fl_openings,
                wall_m='stone', depth=0.28,
            )

            # Recessed black-framed multi-pane windows
            for bi, (u0, u1, oz0, oz1) in enumerate(fl_openings):
                # Subtle warm interior lighting on select office bays
                is_warm = ((fl_idx * 7 + bi * 3) % 5 == 0)
                glass_m = 'window_warm' if is_warm else ('glass_clear' if is_main and fl_idx == 1 else 'pane')

                if is_main:
                    ped = None
                    if fl_idx == 1:
                        ped = 'triangular' if bi in (0, 2, 4) else 'cornice'
                    elif fl_idx == 2 and bi == 2:
                        ped = 'cornice'
                    balcony = (fl_idx == 1 and bi in (1, 2, 3))
                    keystone = (fl_idx in (2, 5))
                    mesh.recessed_window(
                        ox, oy, dx, dy, nx, ny, u0, u1, oz0, oz1,
                        reveal_m='stone_warm', frame_m='iron', glass_m=glass_m,
                        sill_m='trim', lintel_m='trim',
                        recess=0.23,
                        mullions=2, transoms=1 if fl_idx == 6 else 2,
                        sill_proj=0.14, lintel_h=0.22, lintel_proj=0.10,
                        keystone=keystone, pediment=ped, balcony=balcony, iron_m='iron',
                    )
                else:
                    mesh.recessed_window(
                        ox, oy, dx, dy, nx, ny, u0, u1, oz0, oz1,
                        reveal_m='stone_warm', frame_m='iron', glass_m=glass_m,
                        sill_m='trim', lintel_m='trim',
                        recess=0.20,
                        mullions=1, transoms=1 if fl_idx == 6 else 2,
                        sill_proj=0.10, lintel_h=0.17, lintel_proj=0.06,
                        keystone=(fl_idx == 1), pediment=None, balcony=False,
                    )

        # --- Classical Vertical Articulation & Cornices ---
        if is_main:
            # Belt course separating Piano Nobile (Floor 1) from Giant Order (Floors 2-5)
            mesh.cornice_band(
                ox, oy, dx, dy, nx, ny, 0.0, el, z_fl1_top - 0.10,
                m='trim', height=0.30, proj=0.24, steps=2, dentils=False,
            )

            # Giant-order pilasters spanning Floors 2-5 (between bays & framing end piers)
            pilaster_us = [0.48] + [margin + i * bay_step for i in range(1, n_bays)] + [el - 0.48]
            for pi, up in enumerate(pilaster_us):
                is_end = (pi == 0 or pi == len(pilaster_us) - 1)
                _add_classical_pilaster(
                    mesh, ox, oy, dx, dy, nx, ny, up, z_fl1_top + 0.12, z_fl5_top - 0.10,
                    width=0.72 if is_end else 0.54, proj=0.22 if is_end else 0.18, m='trim',
                )
                # Matching stub pilasters on 6th-floor attic storey
                mesh.pilaster(
                    ox, oy, dx, dy, nx, ny, up, z_fl5_top + 0.56, z_eave - 0.08,
                    width=0.68 if is_end else 0.48, proj=0.16 if is_end else 0.13,
                    m='trim', base_h=0.22, cap_h=0.24,
                )

            # Grand dentilled main entablature cornice at top of 5th floor
            mesh.cornice_band(
                ox, oy, dx, dy, nx, ny, 0.0, el, z_fl5_top - 0.08,
                m='trim', height=0.64, proj=0.50, steps=4, dentils=True,
            )

            # Upper attic cornice at eave (z_eave)
            mesh.cornice_band(
                ox, oy, dx, dy, nx, ny, 0.0, el, z_eave - 0.12,
                m='trim', height=0.40, proj=0.34, steps=3, dentils=False,
            )

            # Carved Portland stone roof balustrade along Aldwych frontage
            _add_stone_balustrade(
                mesh, ox, oy, dx, dy, nx, ny, 0.0, el, z_eave + 0.28,
                height=0.96, pier_us=pilaster_us,
            )
        else:
            # Rear Clement's Inn horizontal string courses & simple eave cornice + parapet
            mesh.cornice_band(
                ox, oy, dx, dy, nx, ny, 0.0, el, z_fl1_top - 0.08,
                m='trim', height=0.20, proj=0.12, steps=2, dentils=False,
            )
            mesh.cornice_band(
                ox, oy, dx, dy, nx, ny, 0.0, el, z_fl5_top - 0.08,
                m='trim', height=0.32, proj=0.22, steps=2, dentils=False,
            )
            mesh.cornice_band(
                ox, oy, dx, dy, nx, ny, 0.0, el, z_eave - 0.10,
                m='trim', height=0.30, proj=0.20, steps=2, dentils=False,
            )
            # Clean stone parapet along rear eave
            mesh.box_local('trim', ox, oy, dx, dy, nx, ny, 0.0, el, -0.34, 0.08, z_eave + 0.18, z_eave + 0.92)

    # 3. Two-Storey Welsh Slate Mansard Roof (Levels 7 & 8)
    # Lower mansard slope (z_eave -> z_mansard_mid, inset 1.15m)
    mid_poly = mesh.mansard_roof(
        poly, z_eave, z_mansard_mid, inset=1.15,
        slope_m='slate_dark', cap_m='lead', parapet_m='trim', parapet_h=0.0,
    )
    # Horizontal lead kerb/flashing band between lower and upper mansard tiers
    if not mid_poly.is_empty and mid_poly.area > 12.0:
        kerb_in = mid_poly.buffer(-0.22, join_style=2)
        kerb_ring = mid_poly.difference(kerb_in)
        if not kerb_ring.is_empty:
            mesh.extrude_polygon_walls('lead', kerb_ring, z_mansard_mid - 0.06, z_mansard_mid + 0.16)
            mesh.cap_polygon('lead', kerb_ring, z_mansard_mid + 0.16)

    # Upper mansard slope (z_mansard_mid -> z_mansard_top, inset another 1.25m)
    top_poly = mesh.mansard_roof(
        mid_poly, z_mansard_mid + 0.10, z_mansard_top, inset=1.25,
        slope_m='slate', cap_m='felt', parapet_m='lead', parapet_h=0.26,
    )

    # 4. Two Tiers of Mansard Dormers on Exposed Front (Aldwych) & Rear (Clement's Inn) Slopes
    for edge in edges:
        if edge['is_party_wall']:
            continue
        ox, oy = float(edge['p0'][0]), float(edge['p0'][1])
        dx, dy = float(edge['dir'][0]), float(edge['dir'][1])
        nx, ny = float(edge['normal'][0]), float(edge['normal'][1])
        el = float(edge['length'])
        is_main = _is_aldwych_edge(edge)

        # Lower tier (Level 7): 5 dormers aligned over the 5 facade bays
        margin = 1.15 if is_main else 1.10
        bay_step = (el - 2.0 * margin) / 5.0
        shift_lo = 0.42
        ox_lo, oy_lo = ox - shift_lo * nx, oy - shift_lo * ny
        for bi in range(5):
            uc = margin + (bi + 0.5) * bay_step
            _add_dormer_detailed(
                mesh, ox_lo, oy_lo, dx, dy, nx, ny,
                uc=uc, z0=z_eave + 0.62,
                width=1.42 if is_main else 1.28,
                height=1.78 if is_main else 1.62,
                depth=1.35,
                is_main=is_main,
                warm=(bi == 2 and is_main),
            )

        # Upper tier (Level 8): 3 dormers centered over bays 1, 2, 3
        shift_hi = 1.62
        ox_hi, oy_hi = ox - shift_hi * nx, oy - shift_hi * ny
        for bi in (1, 2, 3):
            uc = margin + (bi + 0.5) * bay_step
            _add_dormer_detailed(
                mesh, ox_hi, oy_hi, dx, dy, nx, ny,
                uc=uc, z0=z_mansard_mid + 0.42,
                width=1.26 if is_main else 1.16,
                height=1.48 if is_main else 1.38,
                depth=1.25,
                is_main=is_main,
                warm=(bi == 2 and not is_main),
            )

    # 5. Rooftop Architecture: Stair/Lift Pavilion, Roof Terrace, Skylight Lantern & Chimneys
    # Align rooftop structures with the principal Aldwych edge orientation
    main_edge = next((e for e in edges if _is_aldwych_edge(e)), edges[0])
    ang = atan2(float(main_edge['dir'][1]), float(main_edge['dir'][0]))
    cx, cy = float(top_poly.centroid.x), float(top_poly.centroid.y)
    # Outward normal of Aldwych edge points SW; -normal points NE (toward rear of roof)
    mnx, mny = float(main_edge['normal'][0]), float(main_edge['normal'][1])
    mdx, mdy = float(main_edge['dir'][0]), float(main_edge['dir'][1])

    # 5a. Roof-level stair/lift enclosure & plant housing (rear-center, rising to 46.55m ~ lidar_p95=46.89)
    px, py = cx - 4.2 * mnx + 0.4 * mdx, cy - 4.2 * mny + 0.4 * mdy
    mesh.block('lead', px, py, z_mansard_top, 6.2, 4.4, 2.05, ang, top='zinc')
    mesh.block('zinc', px, py, z_mansard_top + 2.05, 6.45, 4.65, 0.18, ang)
    # Clerestory glazing band on SW face of stair enclosure facing the terrace
    mesh.block('glass_clear', px + 2.18 * mnx, py + 2.18 * mny, z_mansard_top + 0.95, 4.6, 0.14, 0.82, ang)
    # Plant louvre unit beside stair enclosure
    lx, ly = cx - 4.2 * mnx - 4.2 * mdx, cy - 4.2 * mny - 4.2 * mdy
    mesh.block('zinc', lx, ly, z_mansard_top, 2.4, 2.2, 1.35, ang, top='lead')

    # 5b. Glazed central stairwell skylight lantern
    sx, sy = cx + 0.4 * mnx - 2.4 * mdx, cy + 0.4 * mny - 2.4 * mdy
    mesh.block('lead', sx, sy, z_mansard_top, 3.2, 2.4, 0.42, ang)
    mesh.block('skylight', sx, sy, z_mansard_top + 0.42, 2.9, 2.1, 0.52, ang, top='skylight')
    mesh.block('iron', sx, sy, z_mansard_top + 0.94, 3.0, 0.14, 0.08, ang)

    # 5c. Approved rooftop terrace on front half of flat roof (timber decking, planters & railing)
    tx, ty = cx + 3.6 * mnx + 0.3 * mdx, cy + 3.6 * mny + 0.3 * mdy
    mesh.block('timber_dark', tx, ty, z_mansard_top, 7.6, 4.8, 0.16, ang)
    # Timber perimeter planter screens on flanks of terrace
    mesh.block('timber_dark', tx - 3.65 * mdx, ty - 3.65 * mdy, z_mansard_top + 0.16, 0.45, 4.6, 0.95, ang, top='lawn')
    mesh.block('timber_dark', tx + 3.65 * mdx, ty + 3.65 * mdy, z_mansard_top + 0.16, 0.45, 4.6, 0.95, ang, top='lawn')
    # Front iron guardrail along Aldwych edge of roof terrace
    rx, ry = tx + 2.35 * mnx, ty + 2.35 * mny
    mesh.block('iron', rx, ry, z_mansard_top + 1.05, 7.4, 0.06, 0.06, ang)
    for k in range(-3, 4):
        mesh.block('iron', rx + k * 1.15 * mdx, ry + k * 1.15 * mdy, z_mansard_top + 0.16, 0.06, 0.06, 0.90, ang)

    # 5d. Two London stone/brick chimney stacks with terracotta pots along party-wall flanks
    # SE party wall chimney (Edge 1) & NW party wall chimney (Edge 4)
    for e_idx in (1, 4):
        pe = edges[e_idx]
        p_ox, p_oy = float(pe['p0'][0]), float(pe['p0'][1])
        p_dx, p_dy = float(pe['dir'][0]), float(pe['dir'][1])
        p_nx, p_ny = float(pe['normal'][0]), float(pe['normal'][1])
        p_el = float(pe['length'])
        p_ang = atan2(p_dy, p_dx)
        # Position stack cleanly 1.1m inside party wall at ~45% along its length
        u_ch = p_el * 0.45
        ch_x = p_ox + u_ch * p_dx - 1.05 * p_nx
        ch_y = p_oy + u_ch * p_dy - 1.05 * p_ny
        mesh.chimney_stack(
            ch_x, ch_y, z_eave + 0.40,
            l=2.4, w=0.95, h=7.45, ang=p_ang,
            body_m='stone_warm', cap_m='trim', pot_m='terracotta', n_pots=4,
        )

    return mesh.to_payload()
