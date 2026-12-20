"""Refined 3D architectural model for Building #33: 45 Essex Street (Your Dental Practice).

OSM ID: 244884787
Location: 45 Essex Street, Temple, London WC2R 3JF (east side of Essex Street, backing toward Devereux Court)
Real-world architecture: Historic 4-storey + attic mansard London terraced brick townhouse
(late Georgian / early Victorian Strand-Temple terrace character, 2-bay street frontage).
- Ground floor: Dark granite plinth grounded into the Essex Street slope, channelled cream
  stucco rustication, recessed classical timber-and-glass entrance doorcase (south bay) with
  fluted Portland stone pilasters, entablature hood, glazed fanlight, stone entrance steps,
  and brass clinic nameplate; tall recessed Georgian 6-over-6 sash window (north bay) fronted
  by cast-iron basement-area railings on a granite coping kerb.
- Upper floors (1st to 3rd floors): Warm London stock brick facade with gauged red-brick
  flat arches, projecting Portland stone keystones, stone string courses, and recessed
  multi-pane sash windows showing classical Georgian vertical diminution: tall piano nobile
  1st-floor sashes with wrought-iron Juliet balconettes and cornice hoods, 2nd-floor sashes
  with keystones, and shorter 3rd-floor sashes above a continuous stone sill band.
- Crown & Roofscape: Bold stepped dentilled Portland stone main cornice, brick parapet with
  stone coping and rainwater downpipe/hopper, steep dark-slate mansard roof with two aligned
  lead-cheeked dormer windows facing Essex Street, central glazed roof skylight on the flat
  lead deck, and paired brick chimney stacks with oversailing stone caps and terracotta pots
  along the north and south party walls.
- Party walls (North, South, East/Rear): Clean masonry/brick with zero windows or outward
  protrusions.
"""
from __future__ import annotations

from math import atan2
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
    """Build an outer wall skin from d=-wall_depth..0 with true 3D punched window/door openings."""
    if not openings:
        mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny, 0.0, L, -wall_depth, 0.0, z0, z1)
        return

    openings_sorted = sorted(openings, key=lambda o: o[0])
    min_wz0 = min(o[2] for o in openings_sorted)
    max_wz1 = max(o[3] for o in openings_sorted)

    if min_wz0 > z0 + 0.01:
        mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny, 0.0, L, -wall_depth, 0.0, z0, min_wz0)
    if z1 > max_wz1 + 0.01:
        mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny, 0.0, L, -wall_depth, 0.0, max_wz1, z1)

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


def _add_rusticated_pier(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float,
    z0: float, z1: float,
    m: str = 'render_cream',
    course_h: float = 0.36,
    proj: float = 0.045,
) -> None:
    """Horizontal channelled stucco rustication blocks on a ground-floor pier."""
    if u1 - u0 < 0.12 or z1 - z0 < 0.20:
        return
    z = z0
    while z < z1 - 0.06:
        zt = min(z + course_h - 0.035, z1)
        mesh.box_local(m, ox, oy, dx, dy, nx, ny, u0, u1, -0.01, proj, z, zt)
        z += course_h


def _add_townhouse_doorcase(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float,
    z_ground: float, z_door_top: float,
) -> None:
    """Classical Georgian/Victorian recessed townhouse entrance with pilasters, fanlight, and steps."""
    w = u1 - u0
    um = 0.5 * (u0 + u1)
    recess = 0.26
    z_thresh = z_ground + 0.34
    z_transom = z_thresh + 2.18

    # Two Portland stone entrance steps projecting cleanly onto the pavement
    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u0 - 0.16, u1 + 0.16, -0.08, 0.48, z_ground - 0.35, z_ground + 0.17)
    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u0 - 0.12, u1 + 0.12, -0.18, 0.26, z_ground + 0.17, z_thresh)

    # Recessed stone reveal lining
    jt = 0.09
    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u0, u0 + jt, -recess, 0.04, z_thresh, z_door_top)
    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u1 - jt, u1, -recess, 0.04, z_thresh, z_door_top)
    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u0, u1, -recess, 0.04, z_door_top - jt, z_door_top)

    # Flanking classical pilasters with plinth bases and capitals
    mesh.pilaster(ox, oy, dx, dy, nx, ny, u0 - 0.12, z_thresh, z_door_top + 0.12, width=0.26, proj=0.14, m='stone_warm', base_h=0.32, cap_h=0.24)
    mesh.pilaster(ox, oy, dx, dy, nx, ny, u1 + 0.12, z_thresh, z_door_top + 0.12, width=0.26, proj=0.14, m='stone_warm', base_h=0.32, cap_h=0.24)

    # Projecting moulded stone entablature & door hood cornice
    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u0 - 0.28, u1 + 0.28, -0.02, 0.18, z_door_top + 0.04, z_door_top + 0.24)
    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u0 - 0.36, u1 + 0.36, -0.02, 0.32, z_door_top + 0.24, z_door_top + 0.38)
    # Small decorative console brackets beneath the door hood
    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u0 - 0.24, u0 - 0.08, 0.04, 0.26, z_door_top - 0.16, z_door_top + 0.24)
    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u1 + 0.08, u1 + 0.24, 0.04, 0.26, z_door_top - 0.16, z_door_top + 0.24)

    # Recessed 6-panel dark timber townhouse door
    iu0, iu1 = u0 + jt, u1 - jt
    gd = -recess + 0.05
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, iu0, iu1, gd - 0.04, gd + 0.02, z_thresh, z_transom)

    # Six raised door panels (2 columns x 3 rows)
    pw = (iu1 - iu0 - 0.24) * 0.5
    if pw > 0.12:
        row_spans = [
            (z_thresh + 0.16, z_thresh + 0.68),
            (z_thresh + 0.80, z_thresh + 1.48),
            (z_thresh + 1.60, z_transom - 0.14),
        ]
        for rz0, rz1 in row_spans:
            mesh.box_local('timber_dark', ox, oy, dx, dy, nx, ny, iu0 + 0.08, iu0 + 0.08 + pw, gd + 0.01, gd + 0.045, rz0, rz1)
            mesh.box_local('timber_dark', ox, oy, dx, dy, nx, ny, iu1 - 0.08 - pw, iu1 - 0.08, gd + 0.01, gd + 0.045, rz0, rz1)

    # Brass letterbox, doorknob, and knocker
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, um - 0.11, um + 0.11, gd + 0.02, gd + 0.055, z_thresh + 0.92, z_thresh + 0.99)
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, iu0 + 0.10, iu0 + 0.16, gd + 0.02, gd + 0.075, z_thresh + 1.00, z_thresh + 1.12)
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, um - 0.035, um + 0.035, gd + 0.02, gd + 0.065, z_thresh + 1.42, z_thresh + 1.56)

    # Transom bar & warm-lit Georgian fanlight
    mesh.box_local('ivory', ox, oy, dx, dy, nx, ny, iu0, iu1, gd - 0.02, gd + 0.08, z_transom - 0.05, z_transom + 0.06)
    fl_z0, fl_z1 = z_transom + 0.06, z_door_top - jt
    if fl_z1 > fl_z0 + 0.15:
        mesh.box_local('window_warm', ox, oy, dx, dy, nx, ny, iu0 + 0.03, iu1 - 0.03, gd - 0.02, gd + 0.03, fl_z0, fl_z1)
        # Fanlight mullions (radial/vertical glazing bars)
        for k in range(1, 4):
            ub = iu0 + (iu1 - iu0) * k / 4.0
            mesh.box_local('ivory', ox, oy, dx, dy, nx, ny, ub - 0.018, ub + 0.018, gd + 0.01, gd + 0.055, fl_z0, fl_z1)
        zm = 0.5 * (fl_z0 + fl_z1)
        mesh.box_local('ivory', ox, oy, dx, dy, nx, ny, iu0 + 0.03, iu1 - 0.03, gd + 0.01, gd + 0.055, zm - 0.018, zm + 0.018)

    # Small polished brass dental-practice plaque on the pier to the left of the door
    mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, u0 - 0.42, u0 - 0.16, 0.03, 0.06, z_thresh + 1.18, z_thresh + 1.52)
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, u0 - 0.39, u0 - 0.19, 0.055, 0.075, z_thresh + 1.21, z_thresh + 1.49)


def _add_area_railings(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float,
    z_ground: float,
) -> None:
    """Traditional London townhouse cast-iron railings on a granite coping kerb."""
    if u1 - u0 < 0.6:
        return
    z_kerb_top = z_ground + 0.22
    z_rail_top = z_kerb_top + 1.02
    d_rail = 0.42

    # Granite coping kerb
    mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, u0, u1, 0.0, d_rail + 0.06, z_ground - 0.35, z_kerb_top)
    # Horizontal top and bottom iron rails
    mesh.box_local('iron', ox, oy, dx, dy, nx, ny, u0 + 0.02, u1 - 0.02, d_rail - 0.03, d_rail + 0.02, z_rail_top - 0.04, z_rail_top)
    mesh.box_local('iron', ox, oy, dx, dy, nx, ny, u0 + 0.02, u1 - 0.02, d_rail - 0.03, d_rail + 0.02, z_kerb_top + 0.12, z_kerb_top + 0.16)
    # Side return rails back to facade
    mesh.box_local('iron', ox, oy, dx, dy, nx, ny, u0 + 0.02, u0 + 0.07, 0.0, d_rail, z_rail_top - 0.04, z_rail_top)
    mesh.box_local('iron', ox, oy, dx, dy, nx, ny, u1 - 0.07, u1 - 0.02, 0.0, d_rail, z_rail_top - 0.04, z_rail_top)

    # Vertical spearhead railing bars
    n_bars = max(6, int((u1 - u0) / 0.17))
    for k in range(n_bars + 1):
        ub = (u0 + 0.05) + (u1 - u0 - 0.10) * k / n_bars
        is_post = (k == 0 or k == n_bars)
        hw = 0.026 if is_post else 0.013
        h_extra = 0.12 if is_post else 0.07
        mesh.box_local('iron', ox, oy, dx, dy, nx, ny, ub - hw, ub + hw, d_rail - hw, d_rail + hw, z_kerb_top, z_rail_top + h_extra)


def _add_gauged_brick_arch(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float,
    z_head: float,
    arch_h: float = 0.28,
) -> None:
    """London Georgian gauged red-brick flat lintel arch with central Portland stone keystone."""
    um = 0.5 * (u0 + u1)
    # Gauged red-brick flat arch slightly proud of the stock-brick facade
    mesh.box_local('brick_red', ox, oy, dx, dy, nx, ny, u0 - 0.10, u1 + 0.10, -0.02, 0.045, z_head, z_head + arch_h)
    # Projecting stepped stone keystone in center
    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, um - 0.10, um + 0.10, 0.0, 0.10, z_head - 0.03, z_head + arch_h + 0.08)
    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, um - 0.13, um + 0.13, 0.0, 0.12, z_head + arch_h + 0.02, z_head + arch_h + 0.11)


def _add_rainwater_downpipe(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u_pos: float,
    z_bot: float, z_top: float,
) -> None:
    """Traditional cast-iron/lead rainwater downpipe and hopper head on the street facade."""
    px = ox + u_pos * dx + 0.07 * nx
    py = oy + u_pos * dy + 0.07 * ny
    mesh.cylinder('iron', px, py, z_bot, 0.055, 0.055, z_top - z_bot, n=8)
    # Decorative hopper head just below the main cornice
    mesh.box_local('lead', ox, oy, dx, dy, nx, ny, u_pos - 0.14, u_pos + 0.14, 0.0, 0.18, z_top - 0.28, z_top + 0.04)
    mesh.box_local('lead', ox, oy, dx, dy, nx, ny, u_pos - 0.17, u_pos + 0.17, 0.0, 0.21, z_top - 0.04, z_top + 0.05)
    # Pipe brackets at floor intervals
    z = z_bot + 1.5
    while z < z_top - 0.6:
        mesh.box_local('iron', ox, oy, dx, dy, nx, ny, u_pos - 0.09, u_pos + 0.09, -0.01, 0.11, z, z + 0.05)
        z += 2.6


def build_refined(spec: dict) -> list:
    mesh = ArchMesh(spec['label'])

    poly_data = spec['polygons'][0]
    ext_pts = [(float(p[0]), float(p[1])) for p in poly_data['exterior']]
    poly = sh.orient_polygons(sg.Polygon(ext_pts))
    edges = poly_data['edges']

    z_g_min = float(spec['z_ground_min'])         # 9.72
    z_base = z_g_min - 0.60                       # 9.12 (grounded below lowest street point)
    z_target = float(spec.get('lidar_p75') or spec.get('z_current_max') or 26.76)

    # Elevation milestones for a 4-storey + attic mansard London terraced townhouse (~17m total)
    z_plinth_top = z_g_min + 0.72                 # ~10.44
    z_gf_top = z_g_min + 3.98                     # ~13.70 (ground floor + entablature band)
    z_f1_top = z_gf_top + 3.60                    # ~17.30 (1st floor piano nobile)
    z_f2_top = z_f1_top + 3.30                    # ~20.60 (2nd floor)
    z_eave = z_f2_top + 3.02                      # ~23.62 (3rd floor / main cornice)
    z_mansard_top = min(z_target - 0.08, z_eave + 3.05)  # ~26.67 (matches lidar_p75 = 26.76)

    # 1. Watertight inner structural core (inset by 0.24m so front windows recess cleanly)
    wall_depth = 0.24
    inner_core = poly.buffer(-wall_depth, join_style=2)
    if inner_core.is_empty:
        inner_core = poly
    mesh.extrude_polygon_walls('brick_dark', inner_core, z_base, z_eave + 0.12)
    mesh.cap_polygon('brick_dark', inner_core, z_eave + 0.12)

    # Continuous dark granite plinth base ring along the exact footprint
    plinth_ring = poly.difference(inner_core)
    if not plinth_ring.is_empty:
        mesh.extrude_polygon_walls('granite_dark', plinth_ring, z_base, z_plinth_top)
        mesh.cap_polygon('granite_dark', plinth_ring, z_plinth_top)

    street_edge = None

    for edge in edges:
        ox, oy = float(edge['p0'][0]), float(edge['p0'][1])
        dx, dy = float(edge['dir'][0]), float(edge['dir'][1])
        nx, ny = float(edge['normal'][0]), float(edge['normal'][1])
        L = float(edge['length'])
        is_party = bool(edge['is_party_wall'])
        zg_edge = min(float(edge['z_ground_0']), float(edge['z_ground_1']))

        if is_party:
            # Party walls (North, South, East/Rear): completely clean flush brick masonry, zero windows or projections
            mesh.box_local('brick', ox, oy, dx, dy, nx, ny, 0.0, L, -wall_depth - 0.02, 0.0, z_plinth_top, z_eave)
            continue

        street_edge = edge

        # --- ESSEX STREET FRONTAGE (L = 4.82m, 2-bay historic London brick townhouse) ---
        # Bay layout: North bay (left, u ~ 0.62..2.02) and South bay (right, u ~ 2.74..4.14)
        bay0 = (0.62, 2.02)
        bay1 = (2.74, 4.14)
        bays = [bay0, bay1]

        # Ground floor: dark granite plinth band + cream stucco rusticated wall with punched openings
        mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, -0.01, L + 0.01, -0.04, 0.05, z_base, z_plinth_top)

        # Ground-floor punched stucco wall (z_plinth_top to z_gf_top - 0.28)
        z_gf_band = z_gf_top - 0.28
        gf_win_z0 = z_plinth_top + 0.40
        gf_win_z1 = z_gf_band - 0.42
        gf_door_u0, gf_door_u1 = bay1[0] + 0.08, bay1[1] - 0.08
        gf_door_z0 = zg_edge + 0.34
        gf_door_z1 = z_gf_band - 0.42

        gf_openings = [
            (bay0[0], bay0[1], gf_win_z0, gf_win_z1),
            (gf_door_u0, gf_door_u1, max(z_plinth_top, gf_door_z0), gf_door_z1),
        ]
        _add_punched_wall_band(mesh, ox, oy, dx, dy, nx, ny, L, z_plinth_top, z_gf_band, gf_openings, 'render_cream', wall_depth)

        # Horizontal channelled rustication on the ground-floor piers
        _add_rusticated_pier(mesh, ox, oy, dx, dy, nx, ny, 0.02, bay0[0] - 0.04, z_plinth_top + 0.04, z_gf_band - 0.04)
        _add_rusticated_pier(mesh, ox, oy, dx, dy, nx, ny, bay0[1] + 0.04, gf_door_u0 - 0.26, z_plinth_top + 0.04, z_gf_band - 0.04)
        _add_rusticated_pier(mesh, ox, oy, dx, dy, nx, ny, gf_door_u1 + 0.26, L - 0.02, z_plinth_top + 0.04, z_gf_band - 0.04)

        # Ground-floor North bay: tall Georgian 6-over-6 sash window with stone surround & area railings
        mesh.recessed_window(
            ox, oy, dx, dy, nx, ny, bay0[0], bay0[1], gf_win_z0, gf_win_z1,
            reveal_m='stone_warm', frame_m='ivory', glass_m='window_warm',
            sill_m='stone_warm', lintel_m='stone_warm',
            recess=0.22, mullions=2, transoms=2,
            sill_proj=0.14, lintel_h=0.22, lintel_proj=0.08,
            keystone=True, pediment=None,
        )
        _add_area_railings(mesh, ox, oy, dx, dy, nx, ny, 0.14, bay0[1] + 0.26, zg_edge)

        # Ground-floor South bay: classical townhouse entrance doorcase with pilasters, fanlight & steps
        _add_townhouse_doorcase(mesh, ox, oy, dx, dy, nx, ny, gf_door_u0, gf_door_u1, zg_edge, gf_door_z1)

        # Projecting Portland stone platband / belt course separating ground floor from brick upper storeys
        mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_gf_band, m='stone_warm', height=0.28, proj=0.22, steps=2)

        # --- UPPER FLOORS (1st, 2nd, 3rd floors): London Stock Brick + Gauged Red Brick Arches ---
        upper_floors = [
            (z_gf_top, z_f1_top, 1),
            (z_f1_top, z_f2_top, 2),
            (z_f2_top, z_eave, 3),
        ]

        for fl_z0, fl_z1, fl_idx in upper_floors:
            if fl_idx == 1:
                # 1st floor (piano nobile): tall elegant sash windows with Juliet balconettes & cornice hoods
                sill_off, head_off = 0.50, 0.56
                mullions, transoms = 2, 2
                glass_m = 'window_warm'
                pediment = 'cornice'
                has_balcony = True
            elif fl_idx == 2:
                # 2nd floor: well-proportioned Georgian 6-over-6 sashes
                sill_off, head_off = 0.64, 0.56
                mullions, transoms = 2, 2
                glass_m = 'pane'
                pediment = None
                has_balcony = False
            else:
                # 3rd floor: shorter attic-proportion sashes below the main cornice
                sill_off, head_off = 0.62, 0.62
                mullions, transoms = 2, 1
                glass_m = 'pane'
                pediment = None
                has_balcony = False

            wz0 = fl_z0 + sill_off
            wz1 = fl_z1 - head_off
            openings = [(u0, u1, wz0, wz1) for (u0, u1) in bays]
            _add_punched_wall_band(mesh, ox, oy, dx, dy, nx, ny, L, fl_z0, fl_z1, openings, 'brick', wall_depth)

            # Subtle continuous stone sill band on 3rd floor
            if fl_idx == 3:
                mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, 0.0, L, -0.02, 0.09, wz0 - 0.14, wz0 - 0.01)

            for (u0, u1) in bays:
                mesh.recessed_window(
                    ox, oy, dx, dy, nx, ny, u0, u1, wz0, wz1,
                    reveal_m='stone_warm', frame_m='ivory', glass_m=glass_m,
                    sill_m='stone_warm', lintel_m='stone_warm',
                    recess=0.22, mullions=mullions, transoms=transoms,
                    sill_proj=0.14, lintel_h=0.0, lintel_proj=0.0,
                    keystone=False, pediment=None,
                    balcony=has_balcony, iron_m='iron',
                )
                # Authentic London gauged red-brick flat arch + projecting Portland stone keystone
                _add_gauged_brick_arch(mesh, ox, oy, dx, dy, nx, ny, u0, u1, wz1, arch_h=0.28)
                # Cornice hood mould on 1st-floor piano nobile windows
                if pediment == 'cornice':
                    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u0 - 0.14, u1 + 0.14, 0.0, 0.18, wz1 + 0.28, wz1 + 0.40)

        # Subtle Portland stone string courses between 1st/2nd and 2nd/3rd floors
        mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_f1_top - 0.18, m='stone_warm', height=0.18, proj=0.14, steps=2)
        mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_f2_top - 0.15, m='stone_warm', height=0.15, proj=0.12, steps=2)

        # Rainwater downpipe & hopper head near the north party boundary
        _add_rainwater_downpipe(mesh, ox, oy, dx, dy, nx, ny, u_pos=0.22, z_bot=z_plinth_top, z_top=z_eave - 0.42)

        # --- MAIN CLASSICAL DENTILLED CORNICE & BRICK PARAPET (street edge only) ---
        mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_eave - 0.42, m='stone_warm', height=0.42, proj=0.38, steps=3, dentils=True)

        # Brick parapet wall with recessed panels and projecting Portland stone coping
        parapet_h = 0.86
        mesh.box_local('brick', ox, oy, dx, dy, nx, ny, 0.0, L, -0.34, 0.02, z_eave, z_eave + parapet_h - 0.14)
        for (u0, u1) in bays:
            mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u0, u1, 0.01, 0.05, z_eave + 0.14, z_eave + parapet_h - 0.24)
        mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, -0.03, L + 0.03, -0.38, 0.10, z_eave + parapet_h - 0.14, z_eave + parapet_h)

    # 2. Steep Dark Slate Mansard Roof + Flat Lead Cap (z_eave -> z_mansard_top)
    inner_roof = mesh.mansard_roof(
        poly,
        z_eave=z_eave + 0.04,
        z_top=z_mansard_top,
        inset=1.12,
        slope_m='slate_dark',
        cap_m='lead',
        parapet_m='brick',
        parapet_h=0.52,
    )

    # 3. Two Aligned Lead-Cheeked Dormer Windows Facing Essex Street
    if street_edge is not None:
        ox, oy = float(street_edge['p0'][0]), float(street_edge['p0'][1])
        dx, dy = float(street_edge['dir'][0]), float(street_edge['dir'][1])
        nx, ny = float(street_edge['normal'][0]), float(street_edge['normal'][1])
        dox = ox - 0.46 * nx
        doy = oy - 0.46 * ny
        for uc in (1.32, 3.44):
            mesh.dormer_window(
                dox, doy, dx, dy, nx, ny,
                uc=uc, z0=z_eave + 0.92,
                width=1.24, height=1.52, depth=1.05,
                cheek_m='lead', frame_m='ivory', glass_m='pane', roof_m='lead',
            )

    # 4. Paired London Brick Chimney Stacks with Terracotta Pots along North & South Party Walls
    # Edge 1 = South party wall (L=9.62m), Edge 3 = North party wall (L=9.57m)
    south_edge = edges[1]
    s_ox, s_oy = float(south_edge['p0'][0]), float(south_edge['p0'][1])
    s_dx, s_dy = float(south_edge['dir'][0]), float(south_edge['dir'][1])
    s_nx, s_ny = float(south_edge['normal'][0]), float(south_edge['normal'][1])
    s_ang = atan2(s_dy, s_dx)
    scx = s_ox + (float(south_edge['length']) * 0.46) * s_dx - 0.58 * s_nx
    scy = s_oy + (float(south_edge['length']) * 0.46) * s_dy - 0.58 * s_ny
    mesh.chimney_stack(
        scx, scy, z_base=z_eave + 1.30,
        l=1.55, w=0.68, h=2.05, ang=s_ang,
        body_m='brick', cap_m='stone_warm', pot_m='terracotta', n_pots=3,
    )

    north_edge = edges[3]
    n_ox, n_oy = float(north_edge['p0'][0]), float(north_edge['p0'][1])
    n_dx, n_dy = float(north_edge['dir'][0]), float(north_edge['dir'][1])
    n_nx, n_ny = float(north_edge['normal'][0]), float(north_edge['normal'][1])
    n_ang = atan2(n_dy, n_dx)
    ncx = n_ox + (float(north_edge['length']) * 0.54) * n_dx - 0.58 * n_nx
    ncy = n_oy + (float(north_edge['length']) * 0.54) * n_dy - 0.58 * n_ny
    mesh.chimney_stack(
        ncx, ncy, z_base=z_eave + 1.30,
        l=1.45, w=0.66, h=1.95, ang=n_ang,
        body_m='brick', cap_m='stone_warm', pot_m='terracotta', n_pots=3,
    )

    # 5. Glazed Roof Skylight / Lantern & Lead Roof Access Hatch on the Flat Lead Deck
    if hasattr(inner_roof, 'centroid') and not inner_roof.is_empty:
        rp = inner_roof.centroid
        # Central skylight lantern aligned with the plot's east-west depth axis
        mesh.block('lead', rp.x, rp.y, z_mansard_top, 2.25, 1.05, 0.28, ang=s_ang)
        mesh.block('skylight', rp.x, rp.y, z_mansard_top + 0.28, 2.02, 0.84, 0.34, ang=s_ang)
        mesh.block('lead', rp.x, rp.y, z_mansard_top + 0.62, 2.12, 0.14, 0.08, ang=s_ang)
        # Rear roof access hatch / plant vent box
        hx = rp.x + 2.10 * s_dx
        hy = rp.y + 2.10 * s_dy
        mesh.block('lead', hx, hy, z_mansard_top, 0.95, 0.80, 0.32, ang=s_ang)

    return mesh.to_payload()
