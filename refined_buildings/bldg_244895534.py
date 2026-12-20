"""Refined 3D architectural model for Building #18: The Wellington (351 Strand).

OSM ID: 244895534
Location: Corner of Strand and Wellington Street, Covent Garden, London WC2R 0HS
Real-world architecture: Built 1903 in Edwardian Neo-Gothic style.
- Ground floor: Polished Bon Accord Red granite piers & dark granite plinth,
  dark timber & bronze-trimmed traditional pub frontage, large warm-lit leaded
  windows, chamfered corner double-door entrance with hanging pub sign and
  exterior gas-style corner lantern.
- Upper floors (4 storeys above ground): Red brick facade with generous warm
  Portland/Bath stone dressings, rusticated corner quoins, grotesque stone
  corbels, tall leaded mullioned-and-transomed dining-room windows on 1st floor,
  projecting 2-storey chamfered corner oriel bay window, stepped string courses,
  dentilled main cornice, and Neo-Gothic gables/crenellated parapet.
- Roofscape: Steep dark slate mansard roof with lead-cheeked dormers, octagonal
  corner turret/cupola with copper-trimmed spirelet above the chamfered corner,
  red-brick chimney stacks with terracotta pots, and a central glazed roof lantern.
"""
from __future__ import annotations

from math import atan2, cos, hypot, pi, sin
import shapely.geometry as sg
import shapely as sh

from refined_buildings.common import ArchMesh


def _add_punched_wall_band(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    L: float,
    z0: float, z1: float,
    openings: list[tuple[float, float, float, float]],
    wall_m: str,
    wall_depth: float = 0.24,
) -> None:
    """Build an outer wall skin from d=-wall_depth..0 with true 3D punched window openings."""
    if not openings:
        mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny, 0.0, L, -wall_depth, 0.0, z0, z1)
        return

    openings_sorted = sorted(openings, key=lambda o: o[0])
    # Collect vertical segments across openings
    # Bottom spandrel (below lowest sill) and top spandrel (above highest head)
    min_wz0 = min(o[2] for o in openings_sorted)
    max_wz1 = max(o[3] for o in openings_sorted)

    if min_wz0 > z0 + 0.01:
        mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny, 0.0, L, -wall_depth, 0.0, z0, min_wz0)
    if z1 > max_wz1 + 0.01:
        mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny, 0.0, L, -wall_depth, 0.0, max_wz1, z1)

    # Piers between openings and individual sill/head infills if heights vary
    cursor = 0.0
    for u0, u1, wz0, wz1 in openings_sorted:
        if u0 > cursor + 0.01:
            mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny, cursor, u0, -wall_depth, 0.0, min_wz0, max_wz1)
        if wz0 > min_wz0 + 0.01:
            mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny, u0, u1, -wall_depth, 0.0, min_wz0, wz0)
        if max_wz1 > wz1 + 0.01:
            mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny, u0, u1, -wall_depth, 0.0, wz1, max_wz1)
        cursor = u1
    if L > cursor + 0.01:
        mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny, cursor, L, -wall_depth, 0.0, min_wz0, max_wz1)


def _add_corbel_brackets(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u_positions: list[float],
    z_top: float,
    m: str = 'stone_warm',
    width: float = 0.24,
    height: float = 0.36,
    proj: float = 0.28,
) -> None:
    """Stepped Edwardian Neo-Gothic grotesque corbel brackets beneath string courses/cornices."""
    hw = width * 0.5
    for uc in u_positions:
        # Upper wider block
        mesh.box_local(m, ox, oy, dx, dy, nx, ny, uc - hw, uc + hw, -0.02, proj, z_top - height * 0.42, z_top)
        # Middle sculpted step
        mesh.box_local(m, ox, oy, dx, dy, nx, ny, uc - hw * 0.82, uc + hw * 0.82, -0.02, proj * 0.72, z_top - height * 0.74, z_top - height * 0.42)
        # Lower tapered console
        mesh.box_local(m, ox, oy, dx, dy, nx, ny, uc - hw * 0.58, uc + hw * 0.58, -0.02, proj * 0.42, z_top - height, z_top - height * 0.74)


def _add_quoins(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u_edge: float,
    at_start: bool,
    z0: float, z1: float,
    m: str = 'stone_warm',
) -> None:
    """Alternating long-and-short rusticated stone quoins along an exposed building corner."""
    course_h = 0.42
    z = z0
    idx = 0
    while z < z1 - 0.10:
        zt = min(z + course_h - 0.03, z1)
        w = 0.46 if (idx % 2 == 0) else 0.28
        if at_start:
            u0, u1 = u_edge, u_edge + w
        else:
            u0, u1 = u_edge - w, u_edge
        mesh.box_local(m, ox, oy, dx, dy, nx, ny, u0, u1, -0.02, 0.065, z, zt)
        z += course_h
        idx += 1


def _add_gothic_gable(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    uc: float,
    z_base: float,
    width: float = 3.2,
    height: float = 2.45,
    brick_m: str = 'brick_red',
    stone_m: str = 'stone_warm',
) -> None:
    """Stepped Edwardian Neo-Gothic gable rising above the main parapet with stone coping and finial."""
    n_steps = 5
    step_h = height / n_steps
    for k in range(n_steps):
        frac = 1.0 - (k / n_steps) * 0.82
        hw = 0.5 * width * frac
        zb = z_base + k * step_h
        zt = zb + step_h
        # Brick gable body
        mesh.box_local(brick_m, ox, oy, dx, dy, nx, ny, uc - hw, uc + hw, -0.34, 0.04, zb, zt)
        # Projecting stone coping ledge on each step
        mesh.box_local(stone_m, ox, oy, dx, dy, nx, ny, uc - hw - 0.08, uc + hw + 0.08, -0.38, 0.14, zt - 0.09, zt + 0.05)
        # Flanking stone kneeler/trim blocks
        mesh.box_local(stone_m, ox, oy, dx, dy, nx, ny, uc - hw - 0.04, uc - hw + 0.16, -0.02, 0.10, zb, zt)
        mesh.box_local(stone_m, ox, oy, dx, dy, nx, ny, uc + hw - 0.16, uc + hw + 0.04, -0.02, 0.10, zb, zt)

    # Small recessed lancet/oculus stone-framed relief in the gable face
    mesh.box_local(stone_m, ox, oy, dx, dy, nx, ny, uc - 0.34, uc + 0.34, -0.02, 0.09, z_base + 0.30, z_base + 1.25)
    mesh.box_local('pane', ox, oy, dx, dy, nx, ny, uc - 0.22, uc + 0.22, -0.05, 0.06, z_base + 0.42, z_base + 1.13)
    mesh.box_local('ivory', ox, oy, dx, dy, nx, ny, uc - 0.02, uc + 0.02, 0.04, 0.08, z_base + 0.42, z_base + 1.13)

    # Apex stone finial
    z_apex = z_base + height
    mesh.box_local(stone_m, ox, oy, dx, dy, nx, ny, uc - 0.18, uc + 0.18, -0.26, 0.10, z_apex, z_apex + 0.36)
    mesh.box_local(stone_m, ox, oy, dx, dy, nx, ny, uc - 0.10, uc + 0.10, -0.20, 0.06, z_apex + 0.36, z_apex + 0.68)


def _add_pub_ground_bay(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float,
    z_plinth: float, z_fascia_bot: float,
    is_door: bool = False,
) -> None:
    """Edwardian Victorian/Edwardian pub ground-floor window or doorway bay."""
    w = u1 - u0
    if w < 0.6:
        return

    recess = 0.22
    # Polished Bon Accord Red granite surround jambs
    mesh.box_local('terracotta_glazed', ox, oy, dx, dy, nx, ny, u0, u0 + 0.12, -recess, 0.06, z_plinth, z_fascia_bot)
    mesh.box_local('terracotta_glazed', ox, oy, dx, dy, nx, ny, u1 - 0.12, u1, -recess, 0.06, z_plinth, z_fascia_bot)
    mesh.box_local('terracotta_glazed', ox, oy, dx, dy, nx, ny, u0, u1, -recess, 0.06, z_fascia_bot - 0.14, z_fascia_bot)

    iu0, iu1 = u0 + 0.12, u1 - 0.12
    iw = iu1 - iu0
    gd = -recess + 0.05

    if is_door:
        # Dark timber pub double-door recessed with upper glazed panels and leaded fanlight
        z_transom = z_plinth + 2.30
        mesh.box_local('timber_dark', ox, oy, dx, dy, nx, ny, iu0, iu1, gd - 0.04, gd + 0.02, z_plinth - 0.45, z_transom)
        # Glazed upper door panels
        um = 0.5 * (iu0 + iu1)
        mesh.box_local('window_warm', ox, oy, dx, dy, nx, ny, iu0 + 0.14, um - 0.08, gd, gd + 0.04, z_plinth + 0.95, z_transom - 0.16)
        mesh.box_local('window_warm', ox, oy, dx, dy, nx, ny, um + 0.08, iu1 - 0.14, gd, gd + 0.04, z_plinth + 0.95, z_transom - 0.16)
        # Brass/gold door handles & kickplate
        mesh.box_local('gold', ox, oy, dx, dy, nx, ny, iu0 + 0.08, iu1 - 0.08, gd + 0.01, gd + 0.04, z_plinth - 0.40, z_plinth - 0.16)
        mesh.box_local('gold', ox, oy, dx, dy, nx, ny, um - 0.09, um - 0.04, gd + 0.02, gd + 0.07, z_plinth + 0.55, z_plinth + 0.85)
        mesh.box_local('gold', ox, oy, dx, dy, nx, ny, um + 0.04, um + 0.09, gd + 0.02, gd + 0.07, z_plinth + 0.55, z_plinth + 0.85)
        # Transom bar & illuminated fanlight
        mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, iu0, iu1, gd - 0.02, gd + 0.08, z_transom - 0.06, z_transom + 0.08)
        mesh.box_local('window_warm', ox, oy, dx, dy, nx, ny, iu0 + 0.06, iu1 - 0.06, gd - 0.02, gd + 0.03, z_transom + 0.08, z_fascia_bot - 0.14)
        # Vertical fanlight bars
        for k in range(1, 3):
            ub = iu0 + iw * k / 3.0
            mesh.box_local('timber_dark', ox, oy, dx, dy, nx, ny, ub - 0.02, ub + 0.02, gd + 0.01, gd + 0.06, z_transom + 0.08, z_fascia_bot - 0.14)
    else:
        # Timber & dark granite stallriser below large leaded pub window
        z_sill = z_plinth + 0.72
        mesh.box_local('timber_dark', ox, oy, dx, dy, nx, ny, iu0, iu1, -0.14, 0.02, z_plinth, z_sill)
        # Recessed panel moulding on stallriser
        mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, iu0 + 0.12, iu1 - 0.12, -0.02, 0.05, z_plinth + 0.12, z_sill - 0.12)
        # Projecting granite/stone sill
        mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, iu0 - 0.06, iu1 + 0.06, -0.08, 0.12, z_sill - 0.04, z_sill + 0.06)

        # Warm glowing etched/leaded pub glass
        mesh.box_local('window_warm', ox, oy, dx, dy, nx, ny, iu0 + 0.04, iu1 - 0.04, gd - 0.03, gd + 0.01, z_sill + 0.06, z_fascia_bot - 0.14)

        # Dark timber outer frame & Edwardian leaded mullions/transoms
        mesh.box_local('timber_dark', ox, oy, dx, dy, nx, ny, iu0, iu0 + 0.07, gd, gd + 0.07, z_sill + 0.06, z_fascia_bot - 0.14)
        mesh.box_local('timber_dark', ox, oy, dx, dy, nx, ny, iu1 - 0.07, iu1, gd, gd + 0.07, z_sill + 0.06, z_fascia_bot - 0.14)
        # Upper transom for leaded top lights
        z_tr = z_fascia_bot - 0.85
        mesh.box_local('timber_dark', ox, oy, dx, dy, nx, ny, iu0, iu1, gd, gd + 0.08, z_tr - 0.04, z_tr + 0.04)
        # Lower intermediate transom
        z_tr2 = z_sill + 0.95
        mesh.box_local('timber_dark', ox, oy, dx, dy, nx, ny, iu0, iu1, gd, gd + 0.06, z_tr2 - 0.025, z_tr2 + 0.025)
        # Vertical mullions
        n_mull = 2 if iw > 1.8 else 1
        for k in range(1, n_mull + 1):
            um = iu0 + iw * k / (n_mull + 1)
            mesh.box_local('timber_dark', ox, oy, dx, dy, nx, ny, um - 0.035, um + 0.035, gd, gd + 0.07, z_sill + 0.06, z_fascia_bot - 0.14)


def _add_corner_oriel_bay(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    L: float,
    z0: float, z1: float,
) -> None:
    """Two-storey projecting stone-and-brick corner oriel bay window on the chamfered corner."""
    u0, u1 = 0.22, L - 0.22
    if u1 - u0 < 1.0:
        return
    proj = 0.62

    # Stepped stone corbel base supporting the oriel bay (z0 - 0.75 .. z0)
    for k in range(4):
        frac = (k + 1) / 4.0
        zb = z0 - 0.72 + k * 0.18
        zt = zb + 0.18
        pad = 0.14 * (1.0 - frac)
        mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u0 + pad, u1 - pad, -0.04, proj * frac, zb, zt)

    # Oriel bay body spanning 1st & 2nd floors with recessed mullioned windows on each floor
    z_mid = 0.5 * (z0 + z1)
    for fl_z0, fl_z1, glass_m in ((z0, z_mid, 'window_warm'), (z_mid, z1, 'pane')):
        # Spandrel below window
        mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u0, u1, -0.04, proj, fl_z0, fl_z0 + 0.62)
        # Spandrel/lintel above window
        mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u0, u1, -0.04, proj, fl_z1 - 0.42, fl_z1)
        # Side stone piers of the bay
        mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u0, u0 + 0.24, -0.04, proj, fl_z0 + 0.62, fl_z1 - 0.42)
        mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u1 - 0.24, u1, -0.04, proj, fl_z0 + 0.62, fl_z1 - 0.42)
        # Recessed front glass inside the bay
        wu0, wu1 = u0 + 0.24, u1 - 0.24
        wz0, wz1 = fl_z0 + 0.62, fl_z1 - 0.42
        mesh.box_local(glass_m, ox, oy, dx, dy, nx, ny, wu0, wu1, proj - 0.16, proj - 0.08, wz0, wz1)
        # Stone mullions & transom
        um = 0.5 * (wu0 + wu1)
        mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, um - 0.05, um + 0.05, proj - 0.12, proj + 0.02, wz0, wz1)
        zm = wz0 + (wz1 - wz0) * 0.65
        mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, wu0, wu1, proj - 0.12, proj + 0.02, zm - 0.05, zm + 0.05)
        # Sash frame bars
        mesh.box_local('ivory', ox, oy, dx, dy, nx, ny, wu0, wu1, proj - 0.10, proj - 0.05, wz0, wz0 + 0.05)
        mesh.box_local('ivory', ox, oy, dx, dy, nx, ny, wu0, wu1, proj - 0.10, proj - 0.05, wz1 - 0.05, wz1)
        # Projecting sill
        mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u0 - 0.06, u1 + 0.06, proj - 0.04, proj + 0.10, wz0 - 0.10, wz0 + 0.02)

    # Moulded stone cornice and pierced stone parapet/balcony atop the oriel at z1
    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u0 - 0.10, u1 + 0.10, -0.04, proj + 0.16, z1, z1 + 0.24)
    # Corner balustrade piers & iron railing on top of oriel
    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u0 - 0.04, u0 + 0.22, proj - 0.12, proj + 0.10, z1 + 0.24, z1 + 1.05)
    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u1 - 0.22, u1 + 0.04, proj - 0.12, proj + 0.10, z1 + 0.24, z1 + 1.05)
    mesh.box_local('iron', ox, oy, dx, dy, nx, ny, u0 + 0.22, u1 - 0.22, proj + 0.02, proj + 0.07, z1 + 0.96, z1 + 1.02)
    for k in range(6):
        ub = (u0 + 0.30) + (u1 - u0 - 0.60) * k / 5.0
        mesh.box_local('iron', ox, oy, dx, dy, nx, ny, ub - 0.015, ub + 0.015, proj + 0.02, proj + 0.06, z1 + 0.24, z1 + 0.98)


def _add_corner_turret(
    mesh: ArchMesh,
    cx: float, cy: float,
    z_eave: float,
    z_peak: float,
    radius: float = 1.18,
) -> None:
    """Octagonal Edwardian Neo-Gothic corner turret & slate/copper spirelet above the chamfered corner."""
    n = 8
    z_drum_top = z_eave + 2.35
    # Stone octagonal base drum
    mesh.cylinder('stone_warm', cx, cy, z_eave - 0.2, radius, radius, 0.75, n=n, ang=pi / 8)
    # Red brick & stone-trimmed upper turret drum
    mesh.cylinder('brick_red', cx, cy, z_eave + 0.55, radius * 0.94, radius * 0.94, z_drum_top - (z_eave + 0.55), n=n, ang=pi / 8)
    # Narrow Gothic lancet windows around the 8 faces of the turret
    for i in range(n):
        ang = pi / 8 + 2 * pi * i / n + pi / n
        nx, ny = cos(ang), sin(ang)
        dx, dy = -ny, nx
        px = cx + (radius * 0.92) * nx
        py = cy + (radius * 0.92) * ny
        mesh.box_local('stone_warm', px, py, dx, dy, nx, ny, -0.22, 0.22, -0.04, 0.08, z_eave + 0.85, z_drum_top - 0.28)
        mesh.box_local('pane', px, py, dx, dy, nx, ny, -0.13, 0.13, 0.02, 0.09, z_eave + 0.95, z_drum_top - 0.38)
        mesh.box_local('ivory', px, py, dx, dy, nx, ny, -0.02, 0.02, 0.06, 0.10, z_eave + 0.95, z_drum_top - 0.38)

    # Projecting stone cornice ring
    mesh.cylinder('stone_warm', cx, cy, z_drum_top, radius * 1.06, radius * 1.12, 0.28, n=n, ang=pi / 8)
    # Steep octagonal slate spirelet (two-stage bell-cast profile)
    z_spire0 = z_drum_top + 0.28
    z_spire_mid = z_spire0 + (z_peak - z_spire0) * 0.45
    mesh.cylinder('slate_dark', cx, cy, z_spire0, radius * 1.04, radius * 0.52, z_spire_mid - z_spire0, n=n, ang=pi / 8)
    mesh.cylinder('slate_dark', cx, cy, z_spire_mid, radius * 0.52, 0.08, (z_peak - 0.65) - z_spire_mid, n=n, ang=pi / 8)
    # Copper collar & gilt ball/spike finial
    mesh.cylinder('copper', cx, cy, z_peak - 0.68, 0.15, 0.08, 0.28, n=8)
    mesh.cylinder('gold', cx, cy, z_peak - 0.40, 0.12, 0.12, 0.14, n=8)
    mesh.cylinder('gold', cx, cy, z_peak - 0.26, 0.045, 0.015, 0.36, n=6)


def build_refined(spec: dict) -> list:
    mesh = ArchMesh(spec['label'])

    poly_data = spec['polygons'][0]
    ext_pts = [(float(p[0]), float(p[1])) for p in poly_data['exterior']]
    poly = sh.orient_polygons(sg.Polygon(ext_pts))
    edges = poly_data['edges']

    z_base = float(spec['z_ground_min']) - 0.60
    z_g_min = float(spec['z_ground_min'])
    z_target = float(spec.get('lidar_p75') or spec.get('z_current_max') or 35.1)

    # Elevation milestones (5 main storeys + 1 mansard roof level, matching lidar_p75 ~ 35.3m)
    z_plinth_top = z_g_min + 0.92          # ~13.31 (dark granite plinth)
    z_gf_fascia_bot = z_g_min + 3.86       # ~16.25 (pub fascia bottom)
    z_gf_top = z_g_min + 4.86              # ~17.25 (1st floor sill/entablature)
    z_f1_top = z_gf_top + 3.85             # ~21.10 (upstairs dining room — tall piano nobile)
    z_f2_top = z_f1_top + 3.55             # ~24.65 (2nd floor)
    z_f3_top = z_f2_top + 3.40             # ~28.05 (3rd floor)
    z_eave = z_f3_top + 3.25               # ~31.30 (4th floor top / main cornice)
    z_mansard_top = min(z_target - 0.15, z_eave + 3.75)  # ~35.05

    # 1. Inner watertight structural core (inset by 0.24m so street windows recess cleanly)
    wall_depth = 0.24
    inner_core = poly.buffer(-wall_depth, join_style=2)
    if inner_core.is_empty:
        inner_core = poly
    mesh.extrude_polygon_walls('brick_dark', inner_core, z_base, z_eave + 0.15)
    mesh.cap_polygon('brick_dark', inner_core, z_eave + 0.15)

    # Continuous dark granite plinth base ring along the exact footprint (prevents floating on sloped streets)
    plinth_ring = poly.difference(inner_core)
    if not plinth_ring.is_empty:
        mesh.extrude_polygon_walls('granite_dark', plinth_ring, z_base, z_plinth_top)
        mesh.cap_polygon('granite_dark', plinth_ring, z_plinth_top)

    # Identify key street edges
    # Edge 1: Strand (5.04m), Edge 2: Chamfered Corner (2.45m), Edge 3: Wellington Street (17.49m)
    # Edges 0 and 4: Party walls (keep completely clean masonry, zero windows or protruding cornices)
    corner_edge = None

    for idx, edge in enumerate(edges):
        ox, oy = float(edge['p0'][0]), float(edge['p0'][1])
        dx, dy = float(edge['dir'][0]), float(edge['dir'][1])
        nx, ny = float(edge['normal'][0]), float(edge['normal'][1])
        L = float(edge['length'])
        is_party = bool(edge['is_party_wall'])
        zg0 = float(edge['z_ground_0'])
        zg1 = float(edge['z_ground_1'])
        zg_edge = min(zg0, zg1)

        if is_party:
            # Clean masonry party wall flush at d=0 from z_plinth_top to z_eave
            mesh.box_local('brick_red', ox, oy, dx, dy, nx, ny, 0.0, L, -wall_depth - 0.02, 0.0, z_plinth_top, z_eave)
            continue

        # Determine edge role
        is_corner = L < 3.4
        is_strand = (not is_corner) and L < 8.0
        is_wellington = (not is_corner) and L >= 8.0
        if is_corner:
            corner_edge = edge

        # --- GROUND FLOOR: Edwardian Pub Frontage ---
        # Ground-floor granite plinth coping following street slope
        mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, -0.02, L + 0.02, -0.04, 0.07, z_base, z_plinth_top)

        if is_corner:
            # Chamfered corner main pub entrance
            pier_w = 0.34
            mesh.box_local('terracotta_glazed', ox, oy, dx, dy, nx, ny, 0.0, pier_w, -wall_depth, 0.08, z_plinth_top, z_gf_fascia_bot)
            mesh.box_local('terracotta_glazed', ox, oy, dx, dy, nx, ny, L - pier_w, L, -wall_depth, 0.08, z_plinth_top, z_gf_fascia_bot)
            _add_pub_ground_bay(mesh, ox, oy, dx, dy, nx, ny, pier_w, L - pier_w, z_plinth_top, z_gf_fascia_bot, is_door=True)

            # Hanging pub sign bracket & exterior gas-style corner lantern
            uc = 0.5 * L
            # Wrought-iron bracket projecting from corner fascia
            mesh.box_local('iron', ox, oy, dx, dy, nx, ny, uc - 0.03, uc + 0.03, 0.0, 0.92, z_gf_top - 0.32, z_gf_top - 0.25)
            mesh.box_local('iron', ox, oy, dx, dy, nx, ny, uc - 0.025, uc + 0.025, 0.0, 0.55, z_gf_top - 0.80, z_gf_top - 0.74)
            # Hanging signboard
            mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, uc - 0.04, uc + 0.04, 0.24, 0.86, z_gf_top - 1.10, z_gf_top - 0.36)
            mesh.box_local('gold', ox, oy, dx, dy, nx, ny, uc - 0.05, uc + 0.05, 0.22, 0.88, z_gf_top - 1.12, z_gf_top - 1.06)
            mesh.box_local('gold', ox, oy, dx, dy, nx, ny, uc - 0.05, uc + 0.05, 0.22, 0.88, z_gf_top - 0.40, z_gf_top - 0.34)
            # Classic exterior gas lantern above the corner doorway
            lx = ox + uc * dx + 0.48 * nx
            ly = oy + uc * dy + 0.48 * ny
            mesh.cylinder('lamp_glow', lx, ly, z_gf_fascia_bot - 0.52, 0.14, 0.18, 0.32, n=6)
            mesh.cylinder('iron', lx, ly, z_gf_fascia_bot - 0.20, 0.22, 0.05, 0.18, n=6)
            mesh.cylinder('iron', lx, ly, z_gf_fascia_bot - 0.62, 0.06, 0.12, 0.10, n=6)
        else:
            # Strand (2 bays) or Wellington Street (5 bays)
            n_bays = 2 if is_strand else 5
            end_pad = 0.52
            pier_w = 0.46
            usable = L - 2 * end_pad - (n_bays - 1) * pier_w
            bay_w = usable / n_bays

            # End piers (Bon Accord Red granite)
            mesh.box_local('terracotta_glazed', ox, oy, dx, dy, nx, ny, 0.0, end_pad, -wall_depth, 0.08, z_plinth_top, z_gf_fascia_bot)
            mesh.box_local('terracotta_glazed', ox, oy, dx, dy, nx, ny, L - end_pad, L, -wall_depth, 0.08, z_plinth_top, z_gf_fascia_bot)
            # Capitals & plinth bases on end piers
            mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, 0.0, end_pad + 0.04, -0.02, 0.14, z_gf_fascia_bot - 0.28, z_gf_fascia_bot)
            mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, L - end_pad - 0.04, L, -0.02, 0.14, z_gf_fascia_bot - 0.28, z_gf_fascia_bot)

            u_cur = end_pad
            for b in range(n_bays):
                bu0, bu1 = u_cur, u_cur + bay_w
                # Secondary side pub door on 4th bay of Wellington Street
                is_side_door = is_wellington and (b == 3)
                _add_pub_ground_bay(mesh, ox, oy, dx, dy, nx, ny, bu0, bu1, z_plinth_top, z_gf_fascia_bot, is_door=is_side_door)
                u_cur = bu1
                if b < n_bays - 1:
                    # Intermediate Bon Accord Red granite pier with stone capital
                    mesh.box_local('terracotta_glazed', ox, oy, dx, dy, nx, ny, u_cur, u_cur + pier_w, -wall_depth, 0.08, z_plinth_top, z_gf_fascia_bot)
                    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u_cur - 0.04, u_cur + pier_w + 0.04, -0.02, 0.14, z_gf_fascia_bot - 0.28, z_gf_fascia_bot)
                    u_cur += pier_w

        # Continuous dark pub fascia signboard with gold moulding & stone entablature cornice
        mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, 0.0, L, -wall_depth, 0.12, z_gf_fascia_bot, z_gf_top - 0.34)
        mesh.box_local('gold', ox, oy, dx, dy, nx, ny, 0.06, L - 0.06, 0.11, 0.145, z_gf_fascia_bot + 0.08, z_gf_fascia_bot + 0.14)
        mesh.box_local('gold', ox, oy, dx, dy, nx, ny, 0.06, L - 0.06, 0.11, 0.145, z_gf_top - 0.44, z_gf_top - 0.38)
        mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_gf_top - 0.34, m='stone_warm', height=0.34, proj=0.28, steps=3, dentils=False)

        # --- UPPER FLOORS (1st to 4th floors): Red Brick + Warm Stone Edwardian Neo-Gothic ---
        floors = [
            (z_gf_top, z_f1_top, 1),
            (z_f1_top, z_f2_top, 2),
            (z_f2_top, z_f3_top, 3),
            (z_f3_top, z_eave, 4),
        ]

        if is_corner:
            # Solid brick wall behind the 2-storey oriel on floors 1-2
            mesh.box_local('brick_red', ox, oy, dx, dy, nx, ny, 0.0, L, -wall_depth, 0.0, z_gf_top, z_f2_top)
            _add_corner_oriel_bay(mesh, ox, oy, dx, dy, nx, ny, L, z_gf_top, z_f2_top)

            # Floors 3 & 4 on the chamfered corner: recessed Neo-Gothic windows with stone surrounds
            for fl_z0, fl_z1, fl_idx in floors[2:]:
                wu0, wu1 = 0.48, L - 0.48
                wz0 = fl_z0 + (0.45 if fl_idx == 3 else 0.72)
                wz1 = fl_z1 - 0.58
                _add_punched_wall_band(mesh, ox, oy, dx, dy, nx, ny, L, fl_z0, fl_z1, [(wu0, wu1, wz0, wz1)], 'brick_red', wall_depth)
                mesh.recessed_window(
                    ox, oy, dx, dy, nx, ny, wu0, wu1, wz0, wz1,
                    reveal_m='stone_warm', frame_m='ivory', glass_m='pane',
                    sill_m='stone_warm', lintel_m='stone_warm',
                    recess=0.22, mullions=1, transoms=1,
                    sill_proj=0.14, lintel_h=0.24, lintel_proj=0.10,
                    keystone=True, pediment='cornice' if fl_idx == 3 else None,
                )
            # Stone string courses between upper floors on chamfered corner
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_f3_top - 0.20, m='stone_warm', height=0.20, proj=0.18, steps=2)
        else:
            # Strand (2 bays) or Wellington Street (5 bays)
            n_bays = 2 if is_strand else 5
            end_pad = 0.56
            pier_w = 0.52
            usable = L - 2 * end_pad - (n_bays - 1) * pier_w
            bay_w = usable / n_bays
            bay_spans = []
            u_cur = end_pad
            for b in range(n_bays):
                bay_spans.append((u_cur, u_cur + bay_w))
                u_cur += bay_w + pier_w

            # Exposed corner quoins (skip party-wall ends)
            # Edge 1 (Strand): start touches Edge 0 (party), end touches Edge 2 (corner)
            # Edge 3 (Wellington): start touches Edge 2 (corner), end touches Edge 4 (party)
            if is_strand:
                _add_quoins(mesh, ox, oy, dx, dy, nx, ny, L, at_start=False, z0=z_gf_top, z1=z_eave)
            if is_wellington:
                _add_quoins(mesh, ox, oy, dx, dy, nx, ny, 0.0, at_start=True, z0=z_gf_top, z1=z_eave)
                # Decorative intermediate stone pilasters dividing Wellington Street into 1-3-1 rhythm
                for p_idx in (0, 3):
                    pu = bay_spans[p_idx][1] + 0.5 * pier_w
                    mesh.pilaster(ox, oy, dx, dy, nx, ny, pu, z_gf_top, z_eave, width=0.44, proj=0.12, m='stone_warm', base_h=0.35, cap_h=0.38)

            for fl_z0, fl_z1, fl_idx in floors:
                fl_h = fl_z1 - fl_z0
                if fl_idx == 1:
                    # 1st floor: Tall leaded dining room windows with stone mullions/transoms & hood moulds
                    sill_off, head_off = 0.62, 0.56
                    glass_m = 'window_warm'
                    mullions, transoms = 2, 2
                    pediment = 'cornice'
                    keystone = True
                elif fl_idx == 2:
                    sill_off, head_off = 0.72, 0.54
                    glass_m = 'pane'
                    mullions, transoms = 1, 2
                    pediment = 'triangular'
                    keystone = True
                elif fl_idx == 3:
                    sill_off, head_off = 0.72, 0.54
                    glass_m = 'pane'
                    mullions, transoms = 1, 1
                    pediment = 'cornice'
                    keystone = True
                else:
                    sill_off, head_off = 0.68, 0.54
                    glass_m = 'pane'
                    mullions, transoms = 1, 1
                    pediment = None
                    keystone = False

                wz0 = fl_z0 + sill_off
                wz1 = fl_z1 - head_off
                openings = [(u0, u1, wz0, wz1) for (u0, u1) in bay_spans]
                _add_punched_wall_band(mesh, ox, oy, dx, dy, nx, ny, L, fl_z0, fl_z1, openings, 'brick_red', wall_depth)

                # Continuous stone sill band on 1st and 3rd floors
                if fl_idx in (1, 3):
                    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, 0.0, L, -0.02, 0.09, wz0 - 0.16, wz0 - 0.02)

                for (u0, u1) in bay_spans:
                    mesh.recessed_window(
                        ox, oy, dx, dy, nx, ny, u0, u1, wz0, wz1,
                        reveal_m='stone_warm', frame_m='ivory', glass_m=glass_m,
                        sill_m='stone_warm', lintel_m='stone_warm',
                        recess=0.22, mullions=mullions, transoms=transoms,
                        sill_proj=0.14, lintel_h=0.22, lintel_proj=0.09,
                        keystone=keystone, pediment=pediment,
                        balcony=(fl_idx == 1 and is_strand),
                    )

            # String courses & grotesque Neo-Gothic corbel brackets between upper storeys
            pier_centers = [0.5 * (bay_spans[i][1] + bay_spans[i + 1][0]) for i in range(len(bay_spans) - 1)]
            corbel_u = [0.32] + pier_centers + [L - 0.32]
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_f1_top - 0.26, m='stone_warm', height=0.26, proj=0.24, steps=2)
            _add_corbel_brackets(mesh, ox, oy, dx, dy, nx, ny, corbel_u, z_f1_top - 0.26, m='stone_warm', width=0.24, height=0.34, proj=0.24)
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_f2_top - 0.20, m='stone_warm', height=0.20, proj=0.18, steps=2)
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_f3_top - 0.18, m='stone_warm', height=0.18, proj=0.16, steps=2)

        # --- MAIN EAVE CORNICE & NEO-GOTHIC PARAPET / GABLES (street edges only) ---
        mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_eave - 0.42, m='stone_warm', height=0.42, proj=0.38, steps=3, dentils=True)
        # Parapet wall with stone coping along street edge
        parapet_h = 0.88
        mesh.box_local('brick_red', ox, oy, dx, dy, nx, ny, 0.0, L, -0.34, 0.02, z_eave, z_eave + parapet_h - 0.14)
        mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, -0.04, L + 0.04, -0.38, 0.10, z_eave + parapet_h - 0.14, z_eave + parapet_h)

        # Stepped Neo-Gothic gables on Strand (1 central gable) and Wellington Street (2 gables)
        if is_strand:
            _add_gothic_gable(mesh, ox, oy, dx, dy, nx, ny, uc=0.5 * L, z_base=z_eave + parapet_h - 0.10, width=3.1, height=2.30)
        elif is_wellington:
            _add_gothic_gable(mesh, ox, oy, dx, dy, nx, ny, uc=L * 0.26, z_base=z_eave + parapet_h - 0.10, width=3.2, height=2.35)
            _add_gothic_gable(mesh, ox, oy, dx, dy, nx, ny, uc=L * 0.74, z_base=z_eave + parapet_h - 0.10, width=3.2, height=2.35)

    # 2. Steep Dark Slate Mansard Roof + Flat Lead Cap (z_eave -> z_mansard_top)
    roof_inset = 1.38
    inner_roof = mesh.mansard_roof(
        poly,
        z_eave=z_eave + 0.05,
        z_top=z_mansard_top,
        inset=roof_inset,
        slope_m='slate_dark',
        cap_m='lead',
        parapet_m='stone_warm',
        parapet_h=0.55,
    )

    # 3. Dormer Windows projecting from the mansard slope along Wellington Street & Strand
    for edge in edges:
        if edge['is_party_wall']:
            continue
        L = float(edge['length'])
        if L < 3.4:
            continue
        ox, oy = float(edge['p0'][0]), float(edge['p0'][1])
        dx, dy = float(edge['dir'][0]), float(edge['dir'][1])
        nx, ny = float(edge['normal'][0]), float(edge['normal'][1])
        # Place dormers tucked into the mansard slope (offset inward by 0.55m along -normal)
        dox = ox - 0.55 * nx
        doy = oy - 0.55 * ny
        if L >= 8.0:
            # Wellington Street: 4 dormers positioned between and flanking the gables
            for frac in (0.11, 0.42, 0.58, 0.89):
                mesh.dormer_window(
                    dox, doy, dx, dy, nx, ny,
                    uc=L * frac, z0=z_eave + 1.05,
                    width=1.25, height=1.55, depth=1.15,
                    cheek_m='lead', frame_m='ivory', glass_m='pane', roof_m='lead',
                )

    # 4. Iconic Octagonal Corner Turret / Cupola above the Chamfered Corner (Strand & Wellington St)
    if corner_edge is not None:
        c_ox = 0.5 * (float(corner_edge['p0'][0]) + float(corner_edge['p1'][0]))
        c_oy = 0.5 * (float(corner_edge['p0'][1]) + float(corner_edge['p1'][1]))
        c_nx, c_ny = float(corner_edge['normal'][0]), float(corner_edge['normal'][1])
        # Center the turret slightly inset from the chamfered corner face
        tx = c_ox - 0.85 * c_nx
        ty = c_oy - 0.85 * c_ny
        z_turret_peak = max(z_mansard_top + 1.25, float(spec.get('lidar_p95') or 36.3))
        _add_corner_turret(mesh, tx, ty, z_eave=z_eave, z_peak=z_turret_peak, radius=1.15)

    # 5. Tall Red-Brick Chimney Stacks with Terracotta Pots along Party Walls
    # Place 2 chimney stacks near the West party wall (Edge 0) and 1 near the North party wall (Edge 4)
    west_edge = edges[0]
    w_ox, w_oy = float(west_edge['p0'][0]), float(west_edge['p0'][1])
    w_dx, w_dy = float(west_edge['dir'][0]), float(west_edge['dir'][1])
    w_nx, w_ny = float(west_edge['normal'][0]), float(west_edge['normal'][1])
    w_ang = atan2(w_dy, w_dx)
    for frac in (0.28, 0.68):
        cx = w_ox + (west_edge['length'] * frac) * w_dx - 0.72 * w_nx
        cy = w_oy + (west_edge['length'] * frac) * w_dy - 0.72 * w_ny
        mesh.chimney_stack(
            cx, cy, z_base=z_eave + 1.65,
            l=1.95, w=0.78, h=2.55, ang=w_ang,
            body_m='brick_red', cap_m='stone_warm', pot_m='terracotta', n_pots=4,
        )

    north_edge = edges[4]
    n_ox, n_oy = float(north_edge['p0'][0]), float(north_edge['p0'][1])
    n_dx, n_dy = float(north_edge['dir'][0]), float(north_edge['dir'][1])
    n_nx, n_ny = float(north_edge['normal'][0]), float(north_edge['normal'][1])
    n_ang = atan2(n_dy, n_dx)
    ncx = n_ox + (north_edge['length'] * 0.52) * n_dx - 0.75 * n_nx
    ncy = n_oy + (north_edge['length'] * 0.52) * n_dy - 0.75 * n_ny
    mesh.chimney_stack(
        ncx, ncy, z_base=z_eave + 1.65,
        l=1.65, w=0.75, h=2.45, ang=n_ang,
        body_m='brick_red', cap_m='stone_warm', pot_m='terracotta', n_pots=3,
    )

    # 6. Central Glazed Roof Skylight / Lantern on the flat lead roof deck
    if hasattr(inner_roof, 'representative_point') and not inner_roof.is_empty:
        rp = inner_roof.centroid
        # Kerb + glazed lantern aligned with the building's long axis
        mesh.block('lead', rp.x, rp.y, z_mansard_top, 3.6, 1.35, 0.35, ang=w_ang)
        mesh.block('skylight', rp.x, rp.y, z_mansard_top + 0.35, 3.3, 1.10, 0.42, ang=w_ang)
        mesh.block('lead', rp.x, rp.y, z_mansard_top + 0.77, 3.45, 0.18, 0.08, ang=w_ang)

    return mesh.to_payload()
