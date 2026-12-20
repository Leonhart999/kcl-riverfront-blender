"""High-detail architectural 3D model for Building #19 (OSM ID: 196659508).

Real building: 1-5 Catherine Street (Franco Manca Aldwych), WC2B 5JZ, London.
Location: Corner of Catherine Street, Exeter Street, and Aldwych (51.51209, -0.11948).
Style: Edwardian Baroque / Neo-Classical Portland stone corner commercial building
(c. 1905 Aldwych-Kingsway improvement period), 5 storeys (ground restaurant shopfront +
3 upper ashlar Portland stone storeys + 5th-storey dark slate mansard attic with dormers
and a crowned splayed corner pavilion).
"""
from __future__ import annotations

from math import atan2, cos, hypot, pi, sin
import shapely.geometry as sg
import shapely as sh

from refined_buildings.common import ArchMesh


def _edge_frame(edge: dict) -> tuple[float, float, float, float, float, float, float]:
    """Return (ox, oy, dx, dy, nx, ny, length) for an edge."""
    p0 = edge['p0']
    ox, oy = float(p0[0]), float(p0[1])
    dx, dy = float(edge['dir'][0]), float(edge['dir'][1])
    nx, ny = float(edge['normal'][0]), float(edge['normal'][1])
    length = float(edge['length'])
    return ox, oy, dx, dy, nx, ny, length


def _build_pier_spandrel_wall(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    length: float,
    z0: float, z1: float,
    openings: list[tuple[float, float, float, float]],
    wall_m: str = 'stone',
    wall_depth: float = 0.28,
) -> None:
    """Build a solid outer wall layer (d = -wall_depth..0) pierced by real 3D window openings.

    Each opening is (u0, u1, wz0, wz1). Openings are grouped by shared (wz0, wz1) rows.
    """
    if not openings:
        mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny, 0.0, length, -wall_depth, 0.0, z0, z1)
        return

    # Group openings into horizontal bands by (wz0, wz1)
    bands: dict[tuple[float, float], list[tuple[float, float]]] = {}
    for u0, u1, wz0, wz1 in openings:
        key = (round(wz0, 3), round(wz1, 3))
        bands.setdefault(key, []).append((u0, u1))

    sorted_bands = sorted(bands.items(), key=lambda kv: kv[0][0])
    cur_z = z0
    for (wz0, wz1), spans in sorted_bands:
        if wz0 > cur_z + 1e-4:
            mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny, 0.0, length, -wall_depth, 0.0, cur_z, wz0)
        spans_sorted = sorted(spans, key=lambda s: s[0])
        cur_u = 0.0
        for u0, u1 in spans_sorted:
            if u0 > cur_u + 1e-4:
                mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny, cur_u, u0, -wall_depth, 0.0, wz0, wz1)
            cur_u = max(cur_u, u1)
        if cur_u < length - 1e-4:
            mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny, cur_u, length, -wall_depth, 0.0, wz0, wz1)
        cur_z = max(cur_z, wz1)

    if cur_z < z1 - 1e-4:
        mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny, 0.0, length, -wall_depth, 0.0, cur_z, z1)


def _add_rusticated_pier(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    uc: float, width: float, z0: float, z1: float,
    m: str = 'stone_warm', proj: float = 0.14, course_h: float = 0.42,
) -> None:
    """Build a rusticated/banded Edwardian stone pier from z0 to z1."""
    hw = width * 0.5
    # Continuous core pier
    mesh.box_local(m, ox, oy, dx, dy, nx, ny, uc - hw, uc + hw, -0.02, proj * 0.55, z0, z1)
    # Alternating raised rustication blocks
    z = z0 + 0.08
    while z + course_h * 0.72 < z1 - 0.15:
        bh = min(course_h * 0.78, z1 - 0.12 - z)
        mesh.box_local(m, ox, oy, dx, dy, nx, ny, uc - hw - 0.03, uc + hw + 0.03, proj * 0.45, proj, z, z + bh)
        z += course_h


def _add_shopfront_bay(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float,
    z_base: float, z_stall: float, z_head: float,
    is_entrance: bool = False,
) -> None:
    """Build a detailed Franco Manca dark timber/charcoal restaurant shopfront bay."""
    w = u1 - u0
    if w < 0.8:
        return

    # Dark granite stallriser / plinth below shopfront glazing
    mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, u0 - 0.04, u1 + 0.04, -0.26, 0.08, z_base, z_stall)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, u0 - 0.06, u1 + 0.06, -0.04, 0.12, z_stall - 0.08, z_stall + 0.04)

    if is_entrance:
        # Deeply recessed corner restaurant entrance portal
        recess = 0.55
        # Dark shopfront surround & soffit
        mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u0, u0 + 0.16, -recess, 0.06, z_stall, z_head)
        mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u1 - 0.16, u1, -recess, 0.06, z_stall, z_head)
        mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u0, u1, -recess, 0.06, z_head - 0.16, z_head)
        # Entry threshold step
        mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, u0, u1, -recess, 0.10, z_base, z_stall - 0.55)
        # Double glazed doors recessed at d = -recess + 0.06
        dd0, dd1 = -recess + 0.04, -recess + 0.12
        z_door_bot = z_stall - 0.52
        z_transom = z_head - 0.62
        mesh.box_local('window_warm', ox, oy, dx, dy, nx, ny, u0 + 0.18, u1 - 0.18, dd0 - 0.03, dd0, z_door_bot + 0.35, z_head - 0.18)
        # Door stiles, bottom kickplate, transom bar, brass push handles
        mesh.box_local('timber_dark', ox, oy, dx, dy, nx, ny, u0 + 0.16, u1 - 0.16, dd0, dd1, z_door_bot, z_door_bot + 0.42)
        um = 0.5 * (u0 + u1)
        mesh.box_local('timber_dark', ox, oy, dx, dy, nx, ny, um - 0.04, um + 0.04, dd0, dd1, z_door_bot, z_transom)
        mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u0 + 0.16, u1 - 0.16, dd0, dd1 + 0.04, z_transom - 0.05, z_transom + 0.05)
        # Brass/gold door handles
        mesh.box_local('gold', ox, oy, dx, dy, nx, ny, um - 0.12, um - 0.09, dd1, dd1 + 0.06, z_door_bot + 0.95, z_door_bot + 1.35)
        mesh.box_local('gold', ox, oy, dx, dy, nx, ny, um + 0.09, um + 0.12, dd1, dd1 + 0.06, z_door_bot + 0.95, z_door_bot + 1.35)
    else:
        # Large recessed restaurant window with dark joinery and warm interior glow
        recess = 0.20
        mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u0, u0 + 0.11, -recess, 0.05, z_stall, z_head)
        mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u1 - 0.11, u1, -recess, 0.05, z_stall, z_head)
        mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u0, u1, -recess, 0.05, z_stall, z_stall + 0.10)
        mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u0, u1, -recess, 0.05, z_head - 0.12, z_head)

        gd = -recess + 0.04
        mesh.box_local('window_warm', ox, oy, dx, dy, nx, ny, u0 + 0.09, u1 - 0.09, gd - 0.03, gd, z_stall + 0.08, z_head - 0.10)
        # Fine dark mullions & upper transom
        z_tr = z_head - 0.58
        mesh.box_local('timber_dark', ox, oy, dx, dy, nx, ny, u0 + 0.10, u1 - 0.10, gd, gd + 0.06, z_tr - 0.03, z_tr + 0.03)
        n_mull = 2 if w > 1.85 else 1
        for k in range(1, n_mull + 1):
            um = u0 + w * k / (n_mull + 1)
            mesh.box_local('timber_dark', ox, oy, dx, dy, nx, ny, um - 0.028, um + 0.028, gd, gd + 0.06, z_stall + 0.08, z_head - 0.10)

    # Projecting dark shopfront fascia signboard with subtle gold trim line
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u0 - 0.05, u1 + 0.05, -0.04, 0.15, z_head, z_head + 0.54)
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, u0 + 0.06, u1 - 0.06, 0.14, 0.175, z_head + 0.07, z_head + 0.11)
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, u0 + 0.06, u1 - 0.06, 0.14, 0.175, z_head + 0.43, z_head + 0.47)

    # Subtle projecting restaurant awning / canopy hood
    aw_z0 = z_head - 0.06
    aw_z1 = z_head + 0.04
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u0 + 0.02, u1 - 0.02, 0.12, 0.68, aw_z0, aw_z1)
    # Front valance skirt
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u0 + 0.02, u1 - 0.02, 0.64, 0.69, aw_z0 - 0.18, aw_z0 + 0.01)
    # Iron side brackets
    mesh.box_local('iron', ox, oy, dx, dy, nx, ny, u0 + 0.06, u0 + 0.11, 0.05, 0.55, aw_z0 - 0.34, aw_z0)
    mesh.box_local('iron', ox, oy, dx, dy, nx, ny, u1 - 0.11, u1 - 0.06, 0.05, 0.55, aw_z0 - 0.34, aw_z0)


def _add_parapet_balustrade(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z_eave: float, parapet_h: float = 0.78,
    m: str = 'trim',
) -> None:
    """Build a classical Portland stone parapet with pierced baluster panels between solid dies."""
    # Base plinth of parapet
    mesh.box_local(m, ox, oy, dx, dy, nx, ny, u0, u1, -0.34, 0.06, z_eave, z_eave + 0.18)
    # Top coping rail
    mesh.box_local(m, ox, oy, dx, dy, nx, ny, u0 - 0.04, u1 + 0.04, -0.36, 0.10, z_eave + parapet_h - 0.14, z_eave + parapet_h)

    span = u1 - u0
    if span < 1.2:
        mesh.box_local(m, ox, oy, dx, dy, nx, ny, u0, u1, -0.32, 0.04, z_eave + 0.18, z_eave + parapet_h - 0.14)
        return

    # End piers
    pw = 0.34
    mesh.box_local(m, ox, oy, dx, dy, nx, ny, u0, u0 + pw, -0.34, 0.07, z_eave + 0.16, z_eave + parapet_h)
    mesh.box_local(m, ox, oy, dx, dy, nx, ny, u1 - pw, u1, -0.34, 0.07, z_eave + 0.16, z_eave + parapet_h)

    # Balusters along the inner span
    inner0 = u0 + pw + 0.08
    inner1 = u1 - pw - 0.08
    if inner1 > inner0 + 0.3:
        nb = max(3, int((inner1 - inner0) / 0.28))
        for k in range(nb):
            ub = inner0 + (inner1 - inner0) * (k + 0.5) / nb
            mesh.box_local(m, ox, oy, dx, dy, nx, ny, ub - 0.045, ub + 0.045, -0.22, -0.06, z_eave + 0.18, z_eave + parapet_h - 0.14)


def _add_corner_crown_and_cupola(
    mesh: ArchMesh,
    edge: dict,
    z_eave: float,
    z_mansard_top: float,
) -> None:
    """Build an Edwardian Baroque stone attic gable and octagonal lead/copper cupola over the splayed corner."""
    ox, oy, dx, dy, nx, ny, length = _edge_frame(edge)
    um = length * 0.5

    # Raised Portland stone attic pediment/gable wall rising above the splayed corner eave
    gw = min(length * 0.92, 2.55)
    hw = gw * 0.5
    z_g0 = z_eave
    z_g1 = z_eave + 2.45
    # Flanking scroll piers
    mesh.box_local('stone', ox, oy, dx, dy, nx, ny, um - hw, um - hw + 0.44, -0.42, 0.14, z_g0, z_g1)
    mesh.box_local('stone', ox, oy, dx, dy, nx, ny, um + hw - 0.44, um + hw, -0.42, 0.14, z_g0, z_g1)
    # Recessed attic window between piers
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, um - hw + 0.44, um + hw - 0.44, -0.42, 0.06, z_g0, z_g0 + 0.48)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, um - hw + 0.44, um + hw - 0.44, -0.42, 0.06, z_g1 - 0.34, z_g1)
    mesh.recessed_window(
        ox, oy, dx, dy, nx, ny,
        um - hw + 0.46, um + hw - 0.46, z_g0 + 0.48, z_g1 - 0.34,
        reveal_m='trim', frame_m='ivory', glass_m='pane', sill_m='trim', lintel_m='trim',
        recess=0.22, mullions=1, transoms=1, sill_proj=0.14, lintel_h=0.18, lintel_proj=0.10, keystone=True,
    )
    # Stepped classical pediment cap crowning the corner gable
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, um - hw - 0.12, um + hw + 0.12, -0.44, 0.24, z_g1, z_g1 + 0.18)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, um - hw * 0.72, um + hw * 0.72, -0.40, 0.20, z_g1 + 0.18, z_g1 + 0.42)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, um - hw * 0.36, um + hw * 0.36, -0.36, 0.18, z_g1 + 0.42, z_g1 + 0.64)

    # Compact octagonal Edwardian corner turret / cupola set slightly behind the splayed corner
    cx = ox + um * dx - 1.15 * nx
    cy = oy + um * dy - 1.15 * ny
    ang = atan2(dy, dx)
    # Stone octagonal drum base rising from mansard level
    mesh.cylinder('trim', cx, cy, z_mansard_top - 0.60, 1.02, 0.98, 1.05, n=8, ang=ang, top_m='trim')
    # Cornice ring on drum
    mesh.cylinder('trim', cx, cy, z_mansard_top + 0.42, 1.10, 1.08, 0.14, n=8, ang=ang, top_m='trim')
    # Stepped ogee/bell-shaped lead & verdigris copper dome
    mesh.cylinder('lead', cx, cy, z_mansard_top + 0.56, 0.95, 0.72, 0.52, n=8, ang=ang, top_m='lead')
    mesh.cylinder('verdigris', cx, cy, z_mansard_top + 1.08, 0.72, 0.36, 0.48, n=8, ang=ang, top_m='verdigris')
    mesh.cylinder('copper', cx, cy, z_mansard_top + 1.56, 0.36, 0.10, 0.28, n=8, ang=ang, top_m='copper')
    # Subtle brass/gold finial spirelet (top ~37.15m, matching lidar_p95 36.83m)
    mesh.cylinder('gold', cx, cy, z_mansard_top + 1.84, 0.08, 0.02, 0.38, n=8, ang=ang, top_m='gold')


def build_refined(spec: dict) -> list:
    """Build high-detail 3D mesh for 1-5 Catherine Street (Franco Manca Aldwych)."""
    mesh = ArchMesh(spec['label'])

    poly_spec = spec['polygons'][0]
    ext_pts = poly_spec['exterior']
    edges = poly_spec['edges']
    poly = sh.orient_polygons(sg.Polygon(ext_pts))

    # Grounding and vertical storey schedule (calibrated to z_current_max=34.83, lidar_p75=35.36, lidar_p95=36.83)
    z_base = float(spec['z_ground_min']) - 0.60   # ~14.92m (cleanly below lowest street level)
    z_stall = 16.65                               # Uniform horizontal shopfront stallriser top above sloped streets
    z_gf_head = 19.65                             # Top of ground-floor shopfront glazing
    z_gf_top = 20.50                              # Top of ground-floor entablature / 1st floor datum

    z_f1_w0, z_f1_w1 = 21.15, 23.60               # 1st floor (Piano Nobile) tall windows
    z_f1_top = 24.35                              # 1st-to-2nd string course

    z_f2_w0, z_f2_w1 = 25.00, 27.25               # 2nd floor windows
    z_f2_top = 28.00                              # 2nd-to-3rd belt course

    z_f3_w0, z_f3_w1 = 28.60, 30.65               # 3rd floor windows
    z_eave = 31.70                                # Main cornice top / mansard eave
    z_mansard_top = 34.95                         # Flat mansard deck (within 0.4m of z_current_max=34.83 & lidar_p75=35.36)

    # 1. Inner structural core (inset 0.28m so all recessed windows have true 3D depth with zero gaps)
    inner_core = poly.buffer(-0.28, join_style=2)
    if not inner_core.is_empty:
        inner_core = sh.orient_polygons(inner_core)
        mesh.extrude_polygon_walls('stone_dark', inner_core, z_base, z_eave)
        mesh.cap_polygon('lead', inner_core, z_eave)

    # 2. Facade walls, shopfronts, windows, pilasters, cornices & parapets per edge
    dormer_specs: list[tuple[dict, list[float]]] = []

    for idx, edge in enumerate(edges):
        ox, oy, dx, dy, nx, ny, length = _edge_frame(edge)
        is_party = bool(edge.get('is_party_wall', False))

        if is_party:
            # Clean masonry party wall — NO windows, NO protruding cornices
            mesh.box_local('stone', ox, oy, dx, dy, nx, ny, 0.0, length, -0.30, 0.0, z_base, z_eave)
            # Modest party-wall parapet flush with wall plane
            mesh.box_local('trim', ox, oy, dx, dy, nx, ny, 0.0, length, -0.34, 0.0, z_eave, z_eave + 0.55)
            continue

        # Classify exposed edge:
        # Edge 1 (Exeter St, 12.67m) & Edge 3 (Catherine St, 9.16m): main street elevations
        # Edge 2 (Splayed corner, 2.83m): signature Edwardian corner entrance & pavilion bay
        # Edge 5 (Rear north courtyard/lightwell, 4.45m): secondary London stock brick rear elevation
        is_corner = (idx == 2) or (length < 3.5 and edge.get('street_dist', 99.0) < 10.0)
        is_rear = (idx == 5) or (edge.get('street_dist', 0.0) > 12.0)

        if is_rear:
            # Rear courtyard / lightwell facade in London stock brick with simpler sash windows
            n_bays = max(1, min(3, int(round(length / 2.2))))
            margin_u = 0.55
            bay_step = (length - 2.0 * margin_u) / n_bays
            win_w = min(1.20, bay_step * 0.56)

            openings: list[tuple[float, float, float, float]] = []
            bay_centers: list[float] = []
            for b in range(n_bays):
                uc = margin_u + (b + 0.5) * bay_step
                bay_centers.append(uc)
                for wz0, wz1 in ((17.40, 19.35), (z_f1_w0, z_f1_w1 - 0.15), (z_f2_w0, z_f2_w1 - 0.10), (z_f3_w0, z_f3_w1 - 0.10)):
                    openings.append((uc - win_w * 0.5, uc + win_w * 0.5, wz0, wz1))

            # Dark plinth base + stock brick wall with real openings
            mesh.box_local('stone_dark', ox, oy, dx, dy, nx, ny, 0.0, length, -0.28, 0.04, z_base, z_stall)
            _build_pier_spandrel_wall(mesh, ox, oy, dx, dy, nx, ny, length, z_stall, z_eave, openings, wall_m='stock', wall_depth=0.28)

            # Simple rear recessed sash windows
            for u0, u1, wz0, wz1 in openings:
                mesh.recessed_window(
                    ox, oy, dx, dy, nx, ny, u0, u1, wz0, wz1,
                    reveal_m='stock', frame_m='ivory', glass_m='pane', sill_m='trim', lintel_m='trim',
                    recess=0.18, mullions=1, transoms=1, sill_proj=0.10, lintel_h=0.16, lintel_proj=0.05,
                )

            # Simple rear string courses & coping parapet
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, length, z_gf_top - 0.10, m='trim', height=0.20, proj=0.12, steps=2)
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, length, z_eave - 0.25, m='trim', height=0.25, proj=0.18, steps=2)
            mesh.box_local('stock', ox, oy, dx, dy, nx, ny, 0.0, length, -0.34, 0.02, z_eave, z_eave + 0.62)
            mesh.box_local('trim', ox, oy, dx, dy, nx, ny, -0.02, length + 0.02, -0.36, 0.06, z_eave + 0.62, z_eave + 0.72)
            continue

        if is_corner:
            # Splayed Edwardian corner entrance bay (facing Aldwych / Exeter St / Catherine St junction)
            uc = length * 0.5
            win_w = min(1.38, length * 0.50)
            u0, u1 = uc - win_w * 0.5, uc + win_w * 0.5
            gf_u0, gf_u1 = max(0.32, uc - 0.92), min(length - 0.32, uc + 0.92)

            # Ground floor piers & recessed Franco Manca corner entrance
            mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, 0.0, gf_u0, -0.28, 0.0, z_base, z_gf_top)
            mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, gf_u1, length, -0.28, 0.0, z_base, z_gf_top)
            mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, gf_u0, gf_u1, -0.28, 0.0, z_gf_head, z_gf_top)
            _add_shopfront_bay(mesh, ox, oy, dx, dy, nx, ny, gf_u0, gf_u1, z_base, z_stall, z_gf_head, is_entrance=True)

            # Rusticated flanking corner piers on ground floor
            _add_rusticated_pier(mesh, ox, oy, dx, dy, nx, ny, 0.20, 0.42, z_stall, z_gf_top - 0.15, m='stone_warm', proj=0.14)
            _add_rusticated_pier(mesh, ox, oy, dx, dy, nx, ny, length - 0.20, 0.42, z_stall, z_gf_top - 0.15, m='stone_warm', proj=0.14)

            # Upper-floor wall with real window openings
            upper_openings = [
                (u0, u1, z_f1_w0, z_f1_w1),
                (u0, u1, z_f2_w0, z_f2_w1),
                (u0, u1, z_f3_w0, z_f3_w1),
            ]
            _build_pier_spandrel_wall(mesh, ox, oy, dx, dy, nx, ny, length, z_gf_top, z_eave, upper_openings, wall_m='stone', wall_depth=0.28)

            # Giant order Portland stone corner pilasters framing the splayed bay (1st-3rd floors)
            mesh.pilaster(ox, oy, dx, dy, nx, ny, 0.24, z_gf_top, z_eave - 0.55, width=0.44, proj=0.16, m='trim', base_h=0.40, cap_h=0.45)
            mesh.pilaster(ox, oy, dx, dy, nx, ny, length - 0.24, z_gf_top, z_eave - 0.55, width=0.44, proj=0.16, m='trim', base_h=0.40, cap_h=0.45)

            # 1st floor corner window: projecting stone balcony + iron railing + triangular pediment
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny, u0, u1, z_f1_w0, z_f1_w1,
                reveal_m='trim', frame_m='ivory', glass_m='pane', sill_m='trim', lintel_m='trim',
                recess=0.24, mullions=1, transoms=2, sill_proj=0.16, lintel_h=0.22, lintel_proj=0.11,
                keystone=True, pediment='triangular', balcony=True, iron_m='iron',
            )
            # 2nd floor corner window: cornice hood + keystone
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny, u0, u1, z_f2_w0, z_f2_w1,
                reveal_m='trim', frame_m='ivory', glass_m='pane', sill_m='trim', lintel_m='trim',
                recess=0.22, mullions=1, transoms=1, sill_proj=0.14, lintel_h=0.22, lintel_proj=0.10,
                keystone=True, pediment='cornice',
            )
            # 3rd floor corner window: keystone architrave
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny, u0, u1, z_f3_w0, z_f3_w1,
                reveal_m='trim', frame_m='ivory', glass_m='pane', sill_m='trim', lintel_m='trim',
                recess=0.20, mullions=1, transoms=1, sill_proj=0.12, lintel_h=0.20, lintel_proj=0.09,
                keystone=True,
            )

            # Continuous horizontal cornices & string courses wrapping the splayed corner
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, length, z_gf_top - 0.28, m='trim', height=0.34, proj=0.28, steps=3)
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, length, z_f1_top - 0.14, m='trim', height=0.24, proj=0.18, steps=2)
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, length, z_f2_top - 0.12, m='trim', height=0.20, proj=0.14, steps=2)
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, length, z_eave - 0.56, m='trim', height=0.56, proj=0.46, steps=3, dentils=True)

            # Signature Edwardian corner gable & octagonal cupola
            _add_corner_crown_and_cupola(mesh, edge, z_eave, z_mansard_top)
            continue

        # Primary street elevations: Edge 1 (Exeter Street, 12.67m -> 4 bays) & Edge 3 (Catherine Street, 9.16m -> 3 bays)
        n_bays = 4 if length > 10.5 else 3
        end_margin = 0.72
        bay_step = (length - 2.0 * end_margin) / n_bays
        win_w = min(1.42, bay_step * 0.52)
        shop_w = min(2.15, bay_step * 0.74)

        bay_centers = [end_margin + (b + 0.5) * bay_step for b in range(n_bays)]
        dormer_specs.append((edge, bay_centers))

        # --- Ground floor: rusticated Portland stone piers + Franco Manca dark shopfront bays ---
        gf_openings: list[tuple[float, float, float, float]] = []
        for uc in bay_centers:
            gf_openings.append((uc - shop_w * 0.5, uc + shop_w * 0.5, z_stall, z_gf_head))

        # Continuous dark granite base plinth beneath piers
        mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, 0.0, length, -0.28, 0.07, z_base, z_stall)
        _build_pier_spandrel_wall(mesh, ox, oy, dx, dy, nx, ny, length, z_stall, z_gf_top, gf_openings, wall_m='stone_warm', wall_depth=0.28)

        # Shopfront windows & awnings
        for uc in bay_centers:
            _add_shopfront_bay(mesh, ox, oy, dx, dy, nx, ny, uc - shop_w * 0.5, uc + shop_w * 0.5, z_base, z_stall, z_gf_head, is_entrance=False)

        # Rusticated stone piers between and flanking shopfront bays
        pier_centers = [0.34] + [end_margin + b * bay_step for b in range(1, n_bays)] + [length - 0.34]
        for pc in pier_centers:
            pw = 0.62 if (pc < 0.5 or pc > length - 0.5) else min(0.56, bay_step - shop_w - 0.08)
            if pw >= 0.28:
                _add_rusticated_pier(mesh, ox, oy, dx, dy, nx, ny, pc, pw, z_stall, z_gf_top - 0.28, m='stone_warm', proj=0.14)

        # --- Upper 3 stone storeys (Portland stone ashlar with recessed sash windows) ---
        upper_openings: list[tuple[float, float, float, float]] = []
        for uc in bay_centers:
            u0, u1 = uc - win_w * 0.5, uc + win_w * 0.5
            upper_openings.append((u0, u1, z_f1_w0, z_f1_w1))
            upper_openings.append((u0, u1, z_f2_w0, z_f2_w1))
            upper_openings.append((u0, u1, z_f3_w0, z_f3_w1))

        _build_pier_spandrel_wall(mesh, ox, oy, dx, dy, nx, ny, length, z_gf_top, z_eave, upper_openings, wall_m='stone', wall_depth=0.28)

        # Recessed windows with storey-differentiated Edwardian classical hierarchy
        for b_idx, uc in enumerate(bay_centers):
            u0, u1 = uc - win_w * 0.5, uc + win_w * 0.5
            # 1st floor (Piano Nobile): alternating triangular/cornice pediments + Juliet iron balconies
            ped_f1 = 'triangular' if (b_idx % 2 == 0) else 'cornice'
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny, u0, u1, z_f1_w0, z_f1_w1,
                reveal_m='trim', frame_m='ivory', glass_m='pane', sill_m='trim', lintel_m='trim',
                recess=0.23, mullions=1, transoms=2, sill_proj=0.15, lintel_h=0.22, lintel_proj=0.10,
                keystone=True, pediment=ped_f1, balcony=True, iron_m='iron',
            )
            # 2nd floor: cornice hood + keystone
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny, u0, u1, z_f2_w0, z_f2_w1,
                reveal_m='trim', frame_m='ivory', glass_m='pane', sill_m='trim', lintel_m='trim',
                recess=0.22, mullions=1, transoms=1, sill_proj=0.14, lintel_h=0.21, lintel_proj=0.09,
                keystone=True, pediment='cornice',
            )
            # 3rd floor: flat-arched keystone surround
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny, u0, u1, z_f3_w0, z_f3_w1,
                reveal_m='trim', frame_m='ivory', glass_m='pane', sill_m='trim', lintel_m='trim',
                recess=0.20, mullions=1, transoms=1, sill_proj=0.12, lintel_h=0.19, lintel_proj=0.08,
                keystone=True,
            )

        # Classical giant-order Portland stone pilasters framing the ends & central rhythm
        mesh.pilaster(ox, oy, dx, dy, nx, ny, 0.36, z_gf_top, z_eave - 0.56, width=0.52, proj=0.15, m='trim', base_h=0.40, cap_h=0.45)
        mesh.pilaster(ox, oy, dx, dy, nx, ny, length - 0.36, z_gf_top, z_eave - 0.56, width=0.52, proj=0.15, m='trim', base_h=0.40, cap_h=0.45)
        for b in range(1, n_bays):
            pc = end_margin + b * bay_step
            mesh.pilaster(ox, oy, dx, dy, nx, ny, pc, z_gf_top, z_eave - 0.56, width=0.38, proj=0.11, m='stone_warm', base_h=0.32, cap_h=0.36)

        # Horizontal entablatures, string courses & stepped main dentil cornice
        mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, length, z_gf_top - 0.28, m='trim', height=0.34, proj=0.28, steps=3)
        mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, length, z_f1_top - 0.14, m='trim', height=0.24, proj=0.18, steps=2)
        mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, length, z_f2_top - 0.12, m='trim', height=0.20, proj=0.14, steps=2)
        mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, length, z_eave - 0.56, m='trim', height=0.56, proj=0.46, steps=3, dentils=True)

        # Pierced classical stone balustrade parapet above main cornice
        _add_parapet_balustrade(mesh, ox, oy, dx, dy, nx, ny, 0.0, length, z_eave, parapet_h=0.78, m='trim')

    # 3. 5th-storey dark slate mansard roof with flat lead deck
    inner_roof = mesh.mansard_roof(
        poly,
        z_eave=z_eave,
        z_top=z_mansard_top,
        inset=1.55,
        slope_m='slate_dark',
        cap_m='lead',
        parapet_m='trim',
        parapet_h=0.0,  # Parapets & balustrades are already articulated per-edge above
    )

    # 4. Lead-clad mansard dormer windows aligned with every street window bay
    for edge, bay_centers in dormer_specs:
        ox, oy, dx, dy, nx, ny, _ = _edge_frame(edge)
        # Dormer front sits inset slightly from eave into the mansard slope
        d_inset = 0.52
        dox = ox - d_inset * nx
        doy = oy - d_inset * ny
        for uc in bay_centers:
            mesh.dormer_window(
                dox, doy, dx, dy, nx, ny,
                uc=uc, z0=z_eave + 0.58,
                width=1.28, height=1.72, depth=1.35,
                cheek_m='lead', frame_m='ivory', glass_m='pane', roof_m='lead',
            )

    # 5. Authentic London roofscape: brick/stone chimney stacks with terracotta pots, central skylight, plant screen
    cx, cy = float(poly.centroid.x), float(poly.centroid.y)
    # Primary building axis angle from Exeter Street edge (Edge 1)
    ang_main = atan2(float(edges[1]['dir'][1]), float(edges[1]['dir'][0]))

    # Central glazed stairwell skylight / roof lantern on the flat lead roof
    mesh.block('lead', cx + 0.2, cy - 0.3, z_mansard_top, 2.8, 1.9, 0.32, ang_main)
    mesh.block('skylight', cx + 0.2, cy - 0.3, z_mansard_top + 0.32, 2.5, 1.6, 0.36, ang_main)
    mesh.block('iron', cx + 0.2, cy - 0.3, z_mansard_top + 0.68, 2.58, 0.10, 0.08, ang_main)

    # Chimney stack 1 along west party wall (Edge 0)
    e0 = edges[0]
    ch1_x = 0.5 * (e0['p0'][0] + e0['p1'][0]) - 0.85 * e0['normal'][0]
    ch1_y = 0.5 * (e0['p0'][1] + e0['p1'][1]) - 0.85 * e0['normal'][1]
    ch1_ang = atan2(float(e0['dir'][1]), float(e0['dir'][0]))
    mesh.chimney_stack(ch1_x, ch1_y, z_mansard_top - 0.50, l=2.10, w=0.78, h=2.15, ang=ch1_ang, body_m='stock', cap_m='trim', pot_m='terracotta', n_pots=4)

    # Chimney stack 2 along north party wall (Edge 4)
    e4 = edges[4]
    ch2_x = 0.5 * (e4['p0'][0] + e4['p1'][0]) - 0.85 * e4['normal'][0]
    ch2_y = 0.5 * (e4['p0'][1] + e4['p1'][1]) - 0.85 * e4['normal'][1]
    ch2_ang = atan2(float(e4['dir'][1]), float(e4['dir'][0]))
    mesh.chimney_stack(ch2_x, ch2_y, z_mansard_top - 0.50, l=1.80, w=0.74, h=2.05, ang=ch2_ang, body_m='stock', cap_m='trim', pot_m='terracotta', n_pots=3)

    # Discreet rooftop kitchen extraction / plant enclosure tucked near rear courtyard edge
    e5 = edges[5]
    pl_x = 0.5 * (e5['p0'][0] + e5['p1'][0]) - 1.55 * e5['normal'][0]
    pl_y = 0.5 * (e5['p0'][1] + e5['p1'][1]) - 1.55 * e5['normal'][1]
    mesh.block('zinc', pl_x, pl_y, z_mansard_top, 1.9, 1.25, 0.95, ang_main, top='steel')
    mesh.cylinder('steel', pl_x + 0.55, pl_y, z_mansard_top + 0.95, 0.18, 0.16, 0.45, n=10)

    return mesh.to_payload()
