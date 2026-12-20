"""Refined 3D architectural model for Building #52 (OSM ID: 244884790).

Real-world building: 22 Devereux Court (Last Temple House), Temple, London WC2R 3JJ
(Grade II listed, NHLE 1356982; Strand Conservation Area).
Location: North side of the pedestrianised dog-leg of Devereux Court, immediately east
of 23 Devereux Court and west of 20 Devereux Court (The Devereux), backing north
toward the rear yards of the Essex Street terrace.

Architectural style: Late-17th-century Nicholas Barbon (1670s) four-storey-and-cellar
brick terraced townhouse, Georgian-refaced to match the former Grecian Coffee House
(2-bay south frontage, 4.93m wide x 5.25m deep).
- Ground floor (Devereux Court, south edge): Dark granite plinth grounded down to
  z_ground_min - 1.5m, warm London brick piers, classical recessed Georgian entrance
  doorcase (west bay) with Portland stone steps, pilasters, console brackets,
  projecting cornice hood, 6-panel dark timber door with brass hardware, and glazed
  fanlight; ground-floor Georgian sash window (east bay) fronted by cast-iron
  basement-area railings on a granite coping kerb.
- Upper floors (1st, 2nd & 3rd storeys): Warm London brick with rubbed red-brick
  vertical corner framing strips, prominent Portland stone plat bands (notably at the
  2nd floor, matching the historic refacing), gauged red-brick flat-arch lintels with
  projecting Portland stone keystones/centrepieces, and diminishing recessed double-hung
  Georgian timber sash windows (6-over-6 on 1st & 2nd floors with wrought-iron Juliet
  balconettes on the piano nobile 1st floor; shorter 3-over-6 sashes on the 3rd floor).
- Rear facade (north edge): London stock brick with dark stone plinth, rear timber
  service door, 2-bay recessed Georgian sash windows, cast-iron rainwater downpipe and
  lead hopper head, stepped stone cornice, and stock-brick parapet with stone coping.
- Party walls (west & east edges): Clean flush London stock brick with zero windows or
  outward projections, topped by raised London-Building-Act firebreak parapets with
  Portland stone coping.
- Crown & Mansard Roofscape: Stepped dentilled Portland stone main cornice, panelled
  brick parapet with stone coping, compact dark-slate mansard attic roof capped in lead
  at z=23.16m (matching lidar_p75=23.16m / z_current_max=23.15m), paired lead-cheeked
  dormer windows on front and rear slopes, central glazed roof skylight, and party-wall
  brick chimney stacks with oversailing stone caps and terracotta pots.
"""
from __future__ import annotations

from math import atan2
import shapely as sh
from shapely.geometry import Polygon

from refined_buildings.common import ArchMesh


def _add_wall_with_openings(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    length: float,
    z_bot: float, z_top: float,
    openings: list[tuple[float, float, float, float]],
    wall_m: str,
    thickness: float = 0.28,
) -> None:
    """Build a masonry facade panel (d=-thickness..0) with true 3D punched cutouts."""
    if not openings:
        mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny, 0.0, length, -thickness, 0.0, z_bot, z_top)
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
            inside = any(o[0] <= um <= o[1] and o[2] <= zm <= o[3] for o in openings)
            if not inside:
                mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny, ua, ub, -thickness, 0.0, za, zb)


def _add_georgian_sash_window(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z0: float, z1: float,
    *,
    is_front: bool = True,
    with_balconette: bool = False,
    with_keystone: bool = True,
    panes_x: int = 3,
    panes_y_top: int = 2,
    panes_y_bot: int = 2,
    glass_m: str = 'pane',
) -> None:
    """Build a detailed recessed Georgian double-hung timber sash window."""
    w = u1 - u0
    h = z1 - z0
    if w < 0.42 or h < 0.55:
        return

    recess = 0.23 if is_front else 0.19
    reveal_m = 'stone_warm' if is_front else 'trim'
    sill_m = 'stone_warm'
    lintel_m = 'brick_red' if is_front else 'brick'
    frame_m = 'ivory'

    # 1. Recessed reveal surround (jambs, head, sill bed)
    jt = min(0.055, w * 0.08)
    mesh.box_local(reveal_m, ox, oy, dx, dy, nx, ny, u0, u0 + jt, -recess, 0.015, z0, z1)
    mesh.box_local(reveal_m, ox, oy, dx, dy, nx, ny, u1 - jt, u1, -recess, 0.015, z0, z1)
    mesh.box_local(reveal_m, ox, oy, dx, dy, nx, ny, u0, u1, -recess, 0.015, z1 - jt, z1)
    mesh.box_local(reveal_m, ox, oy, dx, dy, nx, ny, u0, u1, -recess, 0.015, z0, z0 + jt)

    # 2. Stepped double-hung glass planes (upper sash proud of lower sash)
    z_mid = z0 + h * 0.50
    g_bot = -recess + 0.035
    g_top = -recess + 0.068
    mesh.box_local(glass_m, ox, oy, dx, dy, nx, ny, u0 + jt, u1 - jt, g_bot - 0.02, g_bot, z0 + jt, z_mid + 0.02)
    mesh.box_local(glass_m, ox, oy, dx, dy, nx, ny, u0 + jt, u1 - jt, g_top - 0.02, g_top, z_mid - 0.02, z1 - jt)

    # 3. Outer timber sash box frame & central meeting rail
    ft = 0.05
    fd0, fd1 = g_top - 0.01, g_top + 0.048
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, u0 + jt, u0 + jt + ft, fd0, fd1, z0 + jt, z1 - jt)
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, u1 - jt - ft, u1 - jt, fd0, fd1, z0 + jt, z1 - jt)
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, u0 + jt, u1 - jt, fd0, fd1, z0 + jt, z0 + jt + ft)
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, u0 + jt, u1 - jt, fd0, fd1, z1 - jt - ft, z1 - jt)
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, u0 + jt, u1 - jt, g_bot, fd1 + 0.012, z_mid - 0.03, z_mid + 0.03)

    # 4. Fine Georgian glazing bars
    u_in0, u_in1 = u0 + jt + ft, u1 - jt - ft
    z_in0, z_in1 = z0 + jt + ft, z1 - jt - ft
    bar_w = 0.015
    for i in range(1, panes_x):
        um = u_in0 + (u_in1 - u_in0) * i / panes_x
        mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, um - bar_w, um + bar_w, g_top, g_top + 0.028, z_mid + 0.03, z_in1)
        mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, um - bar_w, um + bar_w, g_bot, g_bot + 0.028, z_in0, z_mid - 0.03)
    for j in range(1, panes_y_top):
        zm = z_mid + 0.03 + (z_in1 - (z_mid + 0.03)) * j / panes_y_top
        mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, u_in0, u_in1, g_top, g_top + 0.028, zm - bar_w, zm + bar_w)
    for j in range(1, panes_y_bot):
        zm = z_in0 + ((z_mid - 0.03) - z_in0) * j / panes_y_bot
        mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, u_in0, u_in1, g_bot, g_bot + 0.028, zm - bar_w, zm + bar_w)

    # 5. Projecting Portland stone sill + corbel brackets on front facade
    sill_proj = 0.14 if is_front else 0.10
    mesh.box_local(sill_m, ox, oy, dx, dy, nx, ny, u0 - 0.09, u1 + 0.09, -0.04, sill_proj, z0 - 0.13, z0 + 0.015)
    if is_front:
        mesh.box_local(sill_m, ox, oy, dx, dy, nx, ny, u0 - 0.07, u0 + 0.05, -0.02, sill_proj * 0.72, z0 - 0.21, z0 - 0.13)
        mesh.box_local(sill_m, ox, oy, dx, dy, nx, ny, u1 - 0.05, u1 + 0.07, -0.02, sill_proj * 0.72, z0 - 0.21, z0 - 0.13)

    # 6. Flattened gauged red-brick arch lintel
    lintel_h = 0.27 if is_front else 0.21
    lintel_proj = 0.045 if is_front else 0.03
    mesh.box_local(lintel_m, ox, oy, dx, dy, nx, ny, u0 - 0.10, u1 + 0.10, -0.02, lintel_proj, z1, z1 + lintel_h)

    # 7. Projecting Portland stone centrepiece / keystone (characteristic of 22 Devereux Court)
    if with_keystone:
        um = 0.5 * (u0 + u1)
        mesh.box_local(
            'stone_warm', ox, oy, dx, dy, nx, ny,
            um - 0.10, um + 0.10, 0.0, lintel_proj + 0.06, z1 - 0.03, z1 + lintel_h + 0.08,
        )
        mesh.box_local(
            'stone_warm', ox, oy, dx, dy, nx, ny,
            um - 0.13, um + 0.13, 0.0, lintel_proj + 0.08, z1 + lintel_h + 0.02, z1 + lintel_h + 0.11,
        )

    # 8. Optional piano-nobile wrought-iron Juliet balconette
    if with_balconette:
        mesh.box_local(sill_m, ox, oy, dx, dy, nx, ny, u0 - 0.12, u1 + 0.12, 0.0, 0.26, z0 - 0.14, z0 + 0.01)
        rail_d0, rail_d1 = 0.20, 0.24
        mesh.box_local('iron', ox, oy, dx, dy, nx, ny, u0 - 0.10, u1 + 0.10, rail_d0, rail_d1, z0 + 0.58, z0 + 0.62)
        mesh.box_local('iron', ox, oy, dx, dy, nx, ny, u0 - 0.10, u1 + 0.10, rail_d0, rail_d1, z0 + 0.06, z0 + 0.10)
        mesh.box_local('iron', ox, oy, dx, dy, nx, ny, u0 - 0.10, u0 - 0.06, 0.0, rail_d1, z0 + 0.58, z0 + 0.62)
        mesh.box_local('iron', ox, oy, dx, dy, nx, ny, u1 + 0.06, u1 + 0.10, 0.0, rail_d1, z0 + 0.58, z0 + 0.62)
        nb = max(5, int(w / 0.16))
        for k in range(nb + 1):
            ub = (u0 - 0.06) + (w + 0.12) * k / nb
            mesh.box_local('iron', ox, oy, dx, dy, nx, ny, ub - 0.012, ub + 0.012, rail_d0 + 0.005, rail_d1 - 0.005, z0 + 0.01, z0 + 0.60)


def _add_georgian_doorcase(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float,
    z_base: float, z_ground: float, z_door_top: float,
) -> None:
    """Classical Georgian recessed entrance doorcase with pilasters, hood, fanlight & brass fittings."""
    um = 0.5 * (u0 + u1)
    recess = 0.28
    z_thresh = z_ground + 0.28
    z_transom = z_thresh + 2.04

    # Portland stone entrance steps grounded down to z_base
    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u0 - 0.16, u1 + 0.16, -0.08, 0.46, z_base, z_ground + 0.14)
    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u0 - 0.12, u1 + 0.12, -0.20, 0.24, z_ground + 0.14, z_thresh)

    # Recessed stone reveal lining
    jt = 0.08
    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u0, u0 + jt, -recess, 0.04, z_thresh, z_door_top)
    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u1 - jt, u1, -recess, 0.04, z_thresh, z_door_top)
    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u0, u1, -recess, 0.04, z_door_top - jt, z_door_top)

    # Flanking classical Portland stone pilasters
    mesh.pilaster(ox, oy, dx, dy, nx, ny, u0 - 0.11, z_thresh, z_door_top + 0.08, width=0.24, proj=0.14, m='stone_warm', base_h=0.28, cap_h=0.20)
    mesh.pilaster(ox, oy, dx, dy, nx, ny, u1 + 0.11, z_thresh, z_door_top + 0.08, width=0.24, proj=0.14, m='stone_warm', base_h=0.28, cap_h=0.20)

    # Moulded stone entablature & projecting cornice hood with console brackets
    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u0 - 0.26, u1 + 0.26, -0.02, 0.18, z_door_top + 0.02, z_door_top + 0.20)
    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u0 - 0.34, u1 + 0.34, -0.02, 0.34, z_door_top + 0.20, z_door_top + 0.34)
    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u0 - 0.22, u0 - 0.07, 0.04, 0.25, z_door_top - 0.16, z_door_top + 0.20)
    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u1 + 0.07, u1 + 0.22, 0.04, 0.25, z_door_top - 0.16, z_door_top + 0.20)

    # Recessed 6-panel dark timber door
    iu0, iu1 = u0 + jt, u1 - jt
    gd = -recess + 0.05
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, iu0, iu1, gd - 0.05, gd + 0.02, z_thresh, z_transom)

    pw = (iu1 - iu0 - 0.20) * 0.5
    if pw > 0.11:
        for rz0, rz1 in (
            (z_thresh + 0.15, z_thresh + 0.62),
            (z_thresh + 0.74, z_thresh + 1.38),
            (z_thresh + 1.50, z_transom - 0.13),
        ):
            mesh.box_local('timber_dark', ox, oy, dx, dy, nx, ny, iu0 + 0.06, iu0 + 0.06 + pw, gd + 0.01, gd + 0.042, rz0, rz1)
            mesh.box_local('timber_dark', ox, oy, dx, dy, nx, ny, iu1 - 0.06 - pw, iu1 - 0.06, gd + 0.01, gd + 0.042, rz0, rz1)

    # Brass kickplate, letterbox, handle, knocker
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, iu0 + 0.04, iu1 - 0.04, gd + 0.02, gd + 0.04, z_thresh + 0.01, z_thresh + 0.12)
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, um - 0.10, um + 0.10, gd + 0.02, gd + 0.055, z_thresh + 0.88, z_thresh + 0.95)
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, iu1 - 0.15, iu1 - 0.09, gd + 0.02, gd + 0.08, z_thresh + 0.96, z_thresh + 1.10)
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, um - 0.035, um + 0.035, gd + 0.02, gd + 0.065, z_thresh + 1.34, z_thresh + 1.48)

    # Transom bar & warm-lit glazed Georgian fanlight
    mesh.box_local('ivory', ox, oy, dx, dy, nx, ny, iu0, iu1, gd - 0.02, gd + 0.08, z_transom - 0.05, z_transom + 0.055)
    fl_z0, fl_z1 = z_transom + 0.055, z_door_top - jt
    if fl_z1 > fl_z0 + 0.14:
        mesh.box_local('window_warm', ox, oy, dx, dy, nx, ny, iu0 + 0.03, iu1 - 0.03, gd - 0.02, gd + 0.03, fl_z0, fl_z1)
        for k in range(1, 4):
            ub = iu0 + (iu1 - iu0) * k / 4.0
            mesh.box_local('ivory', ox, oy, dx, dy, nx, ny, ub - 0.015, ub + 0.015, gd + 0.01, gd + 0.055, fl_z0, fl_z1)
        zm = 0.5 * (fl_z0 + fl_z1)
        mesh.box_local('ivory', ox, oy, dx, dy, nx, ny, iu0 + 0.03, iu1 - 0.03, gd + 0.01, gd + 0.055, zm - 0.015, zm + 0.015)

    # Small brass house plaque on pier to the right of the doorcase
    mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, u1 + 0.25, u1 + 0.50, 0.02, 0.055, z_thresh + 1.10, z_thresh + 1.46)
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, u1 + 0.28, u1 + 0.47, 0.05, 0.07, z_thresh + 1.13, z_thresh + 1.43)


def _add_area_railings(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float,
    z_base: float, z_ground: float,
) -> None:
    """Traditional London cast-iron basement-area railings on a dark granite coping kerb."""
    if u1 - u0 < 0.6:
        return
    z_kerb_top = z_ground + 0.24
    z_rail_top = z_kerb_top + 1.00
    d_rail = 0.42

    mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, u0, u1, 0.0, d_rail + 0.05, z_base, z_kerb_top)
    mesh.box_local('iron', ox, oy, dx, dy, nx, ny, u0 + 0.02, u1 - 0.02, d_rail - 0.03, d_rail + 0.02, z_rail_top - 0.04, z_rail_top)
    mesh.box_local('iron', ox, oy, dx, dy, nx, ny, u0 + 0.02, u1 - 0.02, d_rail - 0.03, d_rail + 0.02, z_kerb_top + 0.12, z_kerb_top + 0.16)
    mesh.box_local('iron', ox, oy, dx, dy, nx, ny, u0 + 0.02, u0 + 0.07, 0.0, d_rail, z_rail_top - 0.04, z_rail_top)
    mesh.box_local('iron', ox, oy, dx, dy, nx, ny, u1 - 0.07, u1 - 0.02, 0.0, d_rail, z_rail_top - 0.04, z_rail_top)

    n_bars = max(7, int((u1 - u0) / 0.16))
    for k in range(n_bars + 1):
        ub = (u0 + 0.05) + (u1 - u0 - 0.10) * k / n_bars
        is_post = (k == 0 or k == n_bars)
        hw = 0.024 if is_post else 0.012
        h_extra = 0.11 if is_post else 0.065
        mesh.box_local('iron', ox, oy, dx, dy, nx, ny, ub - hw, ub + hw, d_rail - hw, d_rail + hw, z_kerb_top, z_rail_top + h_extra)


def _add_rainwater_downpipe(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u_pos: float,
    z_bot: float, z_top: float,
) -> None:
    """Traditional cast-iron rainwater downpipe and lead hopper head."""
    px = ox + u_pos * dx + 0.07 * nx
    py = oy + u_pos * dy + 0.07 * ny
    mesh.cylinder('iron', px, py, z_bot, 0.05, 0.05, z_top - z_bot, n=8)
    mesh.box_local('lead', ox, oy, dx, dy, nx, ny, u_pos - 0.13, u_pos + 0.13, 0.0, 0.17, z_top - 0.26, z_top + 0.04)
    mesh.box_local('lead', ox, oy, dx, dy, nx, ny, u_pos - 0.16, u_pos + 0.16, 0.0, 0.20, z_top - 0.04, z_top + 0.05)
    z = z_bot + 1.4
    while z < z_top - 0.5:
        mesh.box_local('iron', ox, oy, dx, dy, nx, ny, u_pos - 0.085, u_pos + 0.085, -0.01, 0.105, z, z + 0.045)
        z += 2.4


def build_refined(spec: dict) -> list:
    """Build the refined 3D architectural mesh payload for 22 Devereux Court (OSM 244884790)."""
    mesh = ArchMesh(spec['label'])

    poly_data = spec['polygons'][0]
    ext = poly_data['exterior']
    poly = sh.orient_polygons(Polygon([(float(p[0]), float(p[1])) for p in ext]))
    edges = poly_data['edges']

    z_g_min = float(spec['z_ground_min'])        # 8.80
    z_base = z_g_min - 1.50                      # 7.30 (foundation extended 1.5m below lowest ground)
    z_target = float(spec.get('lidar_p75') or spec.get('z_current_max') or 23.16)

    # Classic Georgian 4-storey diminishing floor heights matching LiDAR top (~23.16m):
    # Plinth: z_base (7.30) -> 9.85
    # Ground floor: 8.80 -> 12.45 (3.65m)
    # 1st floor (piano nobile): 12.45 -> 15.70 (3.25m)
    # 2nd floor (stone plat band): 15.70 -> 18.65 (2.95m)
    # 3rd floor (attic-scale): 18.65 -> 21.25 (2.60m)
    # Dentilled main cornice & panelled brick parapet: 21.25 -> 22.06
    # Slate mansard attic roof: 21.45 -> 23.16 (exact match to lidar_p75=23.16 / z_current_max=23.15)
    z_plinth_top = 9.85
    z_gf_top = 12.45
    z_f1_top = 15.70
    z_f2_top = 18.65
    z_eave = 21.25
    z_parapet_top = 22.06
    z_mansard_base = 21.45
    z_mansard_top = min(max(z_target, 23.05), 23.25)

    wall_depth = 0.28

    # 1. Watertight inner dark structural core inset by wall_depth
    inner_core = poly.buffer(-wall_depth, join_style=2)
    if inner_core.is_empty or inner_core.area < 1.0:
        inner_core = poly
    mesh.extrude_polygon_walls('brick_dark', inner_core, z_base, z_mansard_base)
    mesh.cap_polygon('felt', inner_core, z_mansard_base)

    # Identify front (closest non-party edge to Devereux Court) vs rear non-party edge
    non_party_indices = [i for i, e in enumerate(edges) if not e['is_party_wall']]
    front_idx = min(non_party_indices, key=lambda i: float(edges[i].get('street_dist', 99.0)))

    # 2. Build perimeter walls according to role
    for idx, edge in enumerate(edges):
        ox, oy = float(edge['p0'][0]), float(edge['p0'][1])
        dx, dy = float(edge['dir'][0]), float(edge['dir'][1])
        nx, ny = float(edge['normal'][0]), float(edge['normal'][1])
        length = float(edge['length'])
        is_party = bool(edge['is_party_wall'])
        zg_edge = min(float(edge['z_ground_0']), float(edge['z_ground_1']))

        if is_party:
            # West & East party walls: flush London stock brick, zero windows or outward projections
            mesh.box_local('stock', ox, oy, dx, dy, nx, ny, 0.0, length, -wall_depth - 0.02, 0.0, z_base, z_eave)
            # Raised London-Building-Act party-wall firebreak parapet with stone coping
            mesh.box_local('stock', ox, oy, dx, dy, nx, ny, 0.0, length, -wall_depth - 0.02, 0.0, z_eave, z_parapet_top + 0.14)
            mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, 0.0, length, -wall_depth - 0.04, 0.0, z_parapet_top + 0.14, z_parapet_top + 0.25)
            continue

        if idx == front_idx:
            # --- FRONT FACADE ON DEVEREUX COURT (South edge, L=4.926m, 2 symmetrical bays) ---
            # Dark granite plinth grounded down to z_base
            mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, -0.01, length + 0.01, -wall_depth, 0.06, z_base, z_plinth_top)

            z_gf_band = z_gf_top - 0.24
            # West bay: classical Georgian recessed entrance doorcase
            door_u0, door_u1 = 0.74, 1.88
            door_z0 = zg_edge + 0.28
            door_z1 = z_gf_band - 0.36
            # East bay: ground-floor Georgian sash window + cast-iron area railings
            gwin_u0, gwin_u1 = 2.68, 4.18
            gwin_z0 = z_plinth_top + 0.34
            gwin_z1 = z_gf_band - 0.34

            gf_openings = [
                (door_u0, door_u1, max(z_plinth_top, door_z0), door_z1),
                (gwin_u0, gwin_u1, gwin_z0, gwin_z1),
            ]
            _add_wall_with_openings(
                mesh, ox, oy, dx, dy, nx, ny, length,
                z_plinth_top, z_gf_band, gf_openings,
                wall_m='brick', thickness=wall_depth,
            )

            _add_georgian_doorcase(mesh, ox, oy, dx, dy, nx, ny, door_u0, door_u1, z_base, zg_edge, door_z1)
            _add_georgian_sash_window(
                mesh, ox, oy, dx, dy, nx, ny, gwin_u0, gwin_u1, gwin_z0, gwin_z1,
                is_front=True, with_balconette=False, with_keystone=True,
                panes_x=3, panes_y_top=2, panes_y_bot=2, glass_m='window_warm',
            )
            _add_area_railings(mesh, ox, oy, dx, dy, nx, ny, gwin_u0 - 0.16, length - 0.14, z_base, zg_edge)

            # First Portland stone plat band separating ground floor from 1st floor
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, length, z_gf_band, m='stone_warm', height=0.24, proj=0.18, steps=2)

            # Upper 3 storeys: 2 symmetrical bays of diminishing Georgian sashes
            bay_w = 1.18
            bays = [
                (length * 0.30 - bay_w * 0.5, length * 0.30 + bay_w * 0.5),
                (length * 0.70 - bay_w * 0.5, length * 0.70 + bay_w * 0.5),
            ]
            upper_floors = [
                # (z0, z1, sill_off, head_off, balc, keystone, py_top, py_bot, glass_m)
                (z_gf_top, z_f1_top, 0.50, 0.54, True, True, 2, 2, 'window_warm'),   # 1st floor piano nobile
                (z_f1_top, z_f2_top, 0.54, 0.52, False, True, 2, 2, 'pane'),         # 2nd floor
                (z_f2_top, z_eave, 0.52, 0.54, False, True, 1, 2, 'pane'),           # 3rd floor attic-scale
            ]

            for fl_z0, fl_z1, s_off, h_off, has_balc, has_key, py_t, py_b, g_m in upper_floors:
                wz0 = fl_z0 + s_off
                wz1 = fl_z1 - h_off
                openings = [(u0, u1, wz0, wz1) for (u0, u1) in bays]
                _add_wall_with_openings(
                    mesh, ox, oy, dx, dy, nx, ny, length,
                    fl_z0, fl_z1, openings, wall_m='brick', thickness=wall_depth,
                )
                for (u0, u1) in bays:
                    _add_georgian_sash_window(
                        mesh, ox, oy, dx, dy, nx, ny, u0, u1, wz0, wz1,
                        is_front=True, with_balconette=has_balc, with_keystone=has_key,
                        panes_x=3, panes_y_top=py_t, panes_y_bot=py_b, glass_m=g_m,
                    )

            # Rubbed red-brick vertical corner framing strips
            mesh.box_local('brick_red', ox, oy, dx, dy, nx, ny, 0.0, 0.22, -0.02, 0.032, z_plinth_top, z_eave)
            mesh.box_local('brick_red', ox, oy, dx, dy, nx, ny, length - 0.22, length, -0.02, 0.032, z_plinth_top, z_eave)

            # Prominent Portland stone plat band at 2nd floor (historic refacing detail) + 3rd floor string course
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, length, z_f1_top - 0.14, m='stone_warm', height=0.22, proj=0.16, steps=2)
            mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, -0.02, length + 0.02, -0.02, 0.09, z_f2_top - 0.08, z_f2_top + 0.08)

            # Rainwater downpipe near east party boundary
            _add_rainwater_downpipe(mesh, ox, oy, dx, dy, nx, ny, u_pos=length - 0.18, z_bot=z_plinth_top, z_top=z_eave - 0.36)

            # Stepped dentilled Portland stone main cornice + panelled brick parapet with stone coping
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, length, z_eave - 0.34, m='stone_warm', height=0.38, proj=0.34, steps=3, dentils=True)
            mesh.box_local('brick', ox, oy, dx, dy, nx, ny, 0.0, length, -0.32, 0.02, z_eave + 0.04, z_parapet_top - 0.12)
            for (u0, u1) in bays:
                mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u0, u1, 0.01, 0.045, z_eave + 0.16, z_parapet_top - 0.22)
            mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, -0.04, length + 0.04, -0.36, 0.09, z_parapet_top - 0.12, z_parapet_top)

        else:
            # --- REAR FACADE (North edge, L=4.943m, 2 bays in London stock brick) ---
            mesh.box_local('stone_dark', ox, oy, dx, dy, nx, ny, 0.0, length, -wall_depth, 0.05, z_base, z_plinth_top)

            # Ground floor: rear service door + rear sash window
            r_door_u0, r_door_u1 = 0.68, 1.64
            r_door_z0, r_door_z1 = zg_edge + 0.10, z_gf_top - 0.48
            r_win_u0, r_win_u1 = 2.52, 4.04
            r_win_z0, r_win_z1 = z_plinth_top + 0.36, z_gf_top - 0.44

            _add_wall_with_openings(
                mesh, ox, oy, dx, dy, nx, ny, length,
                z_plinth_top, z_gf_top,
                [(r_door_u0, r_door_u1, max(z_plinth_top, r_door_z0), r_door_z1), (r_win_u0, r_win_u1, r_win_z0, r_win_z1)],
                wall_m='stock', thickness=wall_depth,
            )

            # Rear recessed timber service door
            mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, r_door_u0 - 0.06, r_door_u1 + 0.06, -0.24, 0.07, z_base, r_door_z0 + 0.08)
            mesh.box_local('timber_dark', ox, oy, dx, dy, nx, ny, r_door_u0 + 0.05, r_door_u1 - 0.05, -0.22, -0.14, r_door_z0, r_door_z1 - 0.04)
            mesh.box_local('ivory', ox, oy, dx, dy, nx, ny, r_door_u0, r_door_u0 + 0.05, -0.22, 0.02, r_door_z0, r_door_z1)
            mesh.box_local('ivory', ox, oy, dx, dy, nx, ny, r_door_u1 - 0.05, r_door_u1, -0.22, 0.02, r_door_z0, r_door_z1)
            mesh.box_local('brick', ox, oy, dx, dy, nx, ny, r_door_u0 - 0.08, r_door_u1 + 0.08, -0.02, 0.04, r_door_z1, r_door_z1 + 0.21)

            _add_georgian_sash_window(
                mesh, ox, oy, dx, dy, nx, ny, r_win_u0, r_win_u1, r_win_z0, r_win_z1,
                is_front=False, with_balconette=False, with_keystone=False,
                panes_x=3, panes_y_top=2, panes_y_bot=2, glass_m='pane',
            )

            # Rear upper 3 storeys
            r_bay_w = 1.12
            r_bays = [
                (length * 0.30 - r_bay_w * 0.5, length * 0.30 + r_bay_w * 0.5),
                (length * 0.70 - r_bay_w * 0.5, length * 0.70 + r_bay_w * 0.5),
            ]
            for fl_z0, fl_z1, s_off, h_off, py_t in (
                (z_gf_top, z_f1_top, 0.52, 0.56, 2),
                (z_f1_top, z_f2_top, 0.54, 0.54, 2),
                (z_f2_top, z_eave, 0.52, 0.56, 1),
            ):
                wz0, wz1 = fl_z0 + s_off, fl_z1 - h_off
                openings_r = [(u0, u1, wz0, wz1) for (u0, u1) in r_bays]
                _add_wall_with_openings(
                    mesh, ox, oy, dx, dy, nx, ny, length,
                    fl_z0, fl_z1, openings_r, wall_m='stock', thickness=wall_depth,
                )
                for (u0, u1) in r_bays:
                    _add_georgian_sash_window(
                        mesh, ox, oy, dx, dy, nx, ny, u0, u1, wz0, wz1,
                        is_front=False, with_balconette=False, with_keystone=False,
                        panes_x=3, panes_y_top=py_t, panes_y_bot=2, glass_m='pane',
                    )

            # Rear rainwater downpipe & lead hopper head
            _add_rainwater_downpipe(mesh, ox, oy, dx, dy, nx, ny, u_pos=0.22, z_bot=z_plinth_top, z_top=z_eave - 0.20)

            # Rear stepped stone cornice & stock-brick parapet with coping
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, length, z_eave - 0.22, m='stone_warm', height=0.26, proj=0.20, steps=2, dentils=False)
            mesh.box_local('stock', ox, oy, dx, dy, nx, ny, 0.0, length, -0.32, 0.0, z_eave + 0.04, z_parapet_top - 0.14)
            mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, -0.02, length + 0.02, -0.35, 0.05, z_parapet_top - 0.14, z_parapet_top - 0.03)

    # 3. Compact Dark-Slate Mansard Attic Roof (inset inside parapet perimeter, matching lidar_p75=23.16m)
    roof_base_poly = poly.buffer(-0.28, join_style=2)
    mesh.mansard_roof(
        roof_base_poly,
        z_eave=z_mansard_base,
        z_top=z_mansard_top,
        inset=0.85,
        slope_m='slate_dark',
        cap_m='lead',
        parapet_m='stone_warm',
        parapet_h=0.0,  # Parapets built cleanly per-edge above
    )

    # 4. Paired Lead-Cheeked Mansard Dormer Windows on Front (South) and Rear (North) Slopes
    for idx in non_party_indices:
        edge = edges[idx]
        ox, oy = float(edge['p0'][0]), float(edge['p0'][1])
        dx, dy = float(edge['dir'][0]), float(edge['dir'][1])
        nx, ny = float(edge['normal'][0]), float(edge['normal'][1])
        length = float(edge['length'])
        dox = ox - 0.48 * nx
        doy = oy - 0.48 * ny
        for uc in (length * 0.30, length * 0.70):
            mesh.dormer_window(
                dox, doy, dx, dy, nx, ny,
                uc=uc,
                z0=z_mansard_base + 0.16,
                width=1.02,
                height=1.24,
                depth=0.90,
                cheek_m='lead',
                frame_m='ivory',
                glass_m='pane',
                roof_m='lead',
            )

    # 5. Compact Glazed Roof Skylight on the Flat Lead Deck
    cx, cy = float(poly.centroid.x), float(poly.centroid.y)
    front_edge = edges[front_idx]
    front_ang = atan2(float(front_edge['dir'][1]), float(front_edge['dir'][0]))
    mesh.block('lead', cx, cy, z_mansard_top, 1.45, 0.85, 0.18, ang=front_ang)
    mesh.block('skylight', cx, cy, z_mansard_top + 0.18, 1.28, 0.70, 0.11, ang=front_ang)
    mesh.block('ivory', cx, cy, z_mansard_top + 0.29, 1.32, 0.05, 0.04, ang=front_ang)

    # 6. Authentic Georgian Party-Wall Brick Chimney Stacks with Terracotta Pots
    party_edges = [e for e in edges if e['is_party_wall']]
    if len(party_edges) >= 1:
        e_w = party_edges[0]
        p0, p1 = e_w['p0'], e_w['p1']
        t_w = 0.48
        wx = p0[0] + (p1[0] - p0[0]) * t_w - 0.42 * e_w['normal'][0]
        wy = p0[1] + (p1[1] - p0[1]) * t_w - 0.42 * e_w['normal'][1]
        w_ang = atan2(float(e_w['dir'][1]), float(e_w['dir'][0]))
        mesh.chimney_stack(
            wx, wy, z_base=z_mansard_base + 0.15,
            l=1.55, w=0.62, h=1.85, ang=w_ang,
            body_m='brick', cap_m='stone_warm', pot_m='terracotta', n_pots=3,
        )
    if len(party_edges) >= 2:
        e_e = party_edges[1]
        p0, p1 = e_e['p0'], e_e['p1']
        t_e = 0.56
        ex = p0[0] + (p1[0] - p0[0]) * t_e - 0.42 * e_e['normal'][0]
        ey = p0[1] + (p1[1] - p0[1]) * t_e - 0.42 * e_e['normal'][1]
        e_ang = atan2(float(e_e['dir'][1]), float(e_e['dir'][0]))
        mesh.chimney_stack(
            ex, ey, z_base=z_mansard_base + 0.15,
            l=1.18, w=0.58, h=1.70, ang=e_ang,
            body_m='brick', cap_m='stone_warm', pot_m='terracotta', n_pots=2,
        )

    return mesh.to_payload()
