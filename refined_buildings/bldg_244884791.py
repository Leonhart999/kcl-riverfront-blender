"""Refined 3D architectural model for Building #35 (OSM ID: 244884791).

Real-world building: 42 Essex Street, Temple, London WC2R 3JF
(German Business Hub London / Konrad-Adenauer-Stiftung UK & Ireland Office).
Location: East side of Essex Street (between 43 Essex Street / Bates Solicitors
to the north and 40-41 Essex Street / The Edgar Wallace to the south), backing
onto Devereux Court.

Architectural style: Historic late Georgian / early Victorian 3+1 storey brick
terraced townhouse (part of Nicholas Barbon's 1670s-19th c. Essex Street terrace,
2-bay street frontage, 5.36m wide).
- Ground floor (Essex Street): Dark granite plinth grounded into the Essex Street
  slope, channelled cream stucco rustication, classical recessed 6-panel timber
  entrance doorcase (north bay) with Portland stone steps, fluted pilasters,
  console brackets, entablature hood, glazed Georgian fanlight, and polished brass
  office plaque; wide multi-pane timber-framed chambers window (south bay) fronted
  by cast-iron basement-area railings on a granite coping kerb.
- Upper floors (1st & 2nd storeys): Warm London brick facade with rubbed red-brick
  corner framing strips, gauged red-brick flat arches, projecting Portland stone
  keystones, stone string courses, and recessed 6-over-6 timber sash windows
  (tall piano nobile 1st-floor sashes with wrought-iron Juliet balconettes and
  stone cornice hoods; 2nd-floor sashes above a continuous stone sill band).
- Rear facade (Devereux Court) & exposed north rear return: London stock brick
  with dark stone plinth, rear service doorway with fanlight, recessed Georgian
  sash windows, staircase landing windows on the short north return, cast-iron
  rainwater downpipe and hopper head, stepped cornice, and brick parapet.
- Crown & Gabled Roofscape: Bold stepped dentilled Portland stone main cornice,
  panelled brick parapet with stone coping, authentic double-pitched dark slate
  gabled roof (ridge parallel to Essex Street, matching lidar_p75=22.24m) with
  lead ridge roll, raised London-Building-Act brick party-wall gable parapets
  with raking Portland stone coping, paired lead-cheeked dormer windows on both
  front and rear roof slopes, glazed rooflight, and two party-wall brick chimney
  stacks with oversailing stone caps and terracotta pots.
- Party walls (South & North): Clean flush London stock brick with zero windows
  or outward projections.
"""
from __future__ import annotations

from math import atan2, hypot
import shapely as sh
import shapely.geometry as sg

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


def _add_rusticated_pier(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float,
    z0: float, z1: float,
    m: str = 'render_cream',
    course_h: float = 0.34,
    proj: float = 0.045,
) -> None:
    """Horizontal channelled stucco rustication courses on a ground-floor pier."""
    if u1 - u0 < 0.12 or z1 - z0 < 0.20:
        return
    z = z0
    while z < z1 - 0.06:
        zt = min(z + course_h - 0.035, z1)
        mesh.box_local(m, ox, oy, dx, dy, nx, ny, u0, u1, -0.01, proj, z, zt)
        z += course_h


def _add_georgian_sash_window(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z0: float, z1: float,
    *,
    is_front: bool = True,
    with_balconette: bool = False,
    with_keystone: bool = True,
    with_hood: bool = False,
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

    recess = 0.24 if is_front else 0.20
    reveal_m = 'stone_warm' if is_front else 'trim'
    sill_m = 'stone_warm'
    lintel_m = 'brick_red' if is_front else 'brick'
    frame_m = 'ivory'

    # 1. Recessed reveal surround (jambs, head, sill bed)
    jt = min(0.06, w * 0.08)
    mesh.box_local(reveal_m, ox, oy, dx, dy, nx, ny, u0, u0 + jt, -recess, 0.015, z0, z1)
    mesh.box_local(reveal_m, ox, oy, dx, dy, nx, ny, u1 - jt, u1, -recess, 0.015, z0, z1)
    mesh.box_local(reveal_m, ox, oy, dx, dy, nx, ny, u0, u1, -recess, 0.015, z1 - jt, z1)
    mesh.box_local(reveal_m, ox, oy, dx, dy, nx, ny, u0, u1, -recess, 0.015, z0, z0 + jt)

    # 2. Stepped double-hung glass planes (upper sash slightly proud of lower sash)
    z_mid = z0 + h * 0.50
    g_bot = -recess + 0.035
    g_top = -recess + 0.070
    mesh.box_local(glass_m, ox, oy, dx, dy, nx, ny, u0 + jt, u1 - jt, g_bot - 0.02, g_bot, z0 + jt, z_mid + 0.02)
    mesh.box_local(glass_m, ox, oy, dx, dy, nx, ny, u0 + jt, u1 - jt, g_top - 0.02, g_top, z_mid - 0.02, z1 - jt)

    # 3. Outer timber sash box frame & central meeting rail
    ft = 0.052
    fd0, fd1 = g_top - 0.01, g_top + 0.048
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, u0 + jt, u0 + jt + ft, fd0, fd1, z0 + jt, z1 - jt)
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, u1 - jt - ft, u1 - jt, fd0, fd1, z0 + jt, z1 - jt)
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, u0 + jt, u1 - jt, fd0, fd1, z0 + jt, z0 + jt + ft)
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, u0 + jt, u1 - jt, fd0, fd1, z1 - jt - ft, z1 - jt)
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, u0 + jt, u1 - jt, g_bot, fd1 + 0.012, z_mid - 0.032, z_mid + 0.032)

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

    # 5. Projecting stone sill + corbel brackets on front facade
    sill_proj = 0.14 if is_front else 0.10
    mesh.box_local(sill_m, ox, oy, dx, dy, nx, ny, u0 - 0.09, u1 + 0.09, -0.04, sill_proj, z0 - 0.13, z0 + 0.015)
    if is_front:
        mesh.box_local(sill_m, ox, oy, dx, dy, nx, ny, u0 - 0.07, u0 + 0.06, -0.02, sill_proj * 0.72, z0 - 0.22, z0 - 0.13)
        mesh.box_local(sill_m, ox, oy, dx, dy, nx, ny, u1 - 0.06, u1 + 0.07, -0.02, sill_proj * 0.72, z0 - 0.22, z0 - 0.13)

    # 6. Gauged flat-arch brick lintel
    lintel_h = 0.28 if is_front else 0.22
    lintel_proj = 0.045 if is_front else 0.03
    mesh.box_local(lintel_m, ox, oy, dx, dy, nx, ny, u0 - 0.10, u1 + 0.10, -0.02, lintel_proj, z1, z1 + lintel_h)

    # 7. Projecting Portland stone keystone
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

    # 8. Optional piano-nobile projecting stone cornice hood
    if with_hood:
        mesh.box_local(
            'stone_warm', ox, oy, dx, dy, nx, ny,
            u0 - 0.16, u1 + 0.16, 0.0, 0.20, z1 + lintel_h + 0.02, z1 + lintel_h + 0.14,
        )

    # 9. Optional first-floor wrought-iron Juliet balconette
    if with_balconette:
        mesh.box_local(sill_m, ox, oy, dx, dy, nx, ny, u0 - 0.12, u1 + 0.12, 0.0, 0.28, z0 - 0.14, z0 + 0.01)
        rail_d0, rail_d1 = 0.21, 0.25
        mesh.box_local('iron', ox, oy, dx, dy, nx, ny, u0 - 0.10, u1 + 0.10, rail_d0, rail_d1, z0 + 0.62, z0 + 0.66)
        mesh.box_local('iron', ox, oy, dx, dy, nx, ny, u0 - 0.10, u1 + 0.10, rail_d0, rail_d1, z0 + 0.07, z0 + 0.11)
        mesh.box_local('iron', ox, oy, dx, dy, nx, ny, u0 - 0.10, u0 - 0.06, 0.0, rail_d1, z0 + 0.62, z0 + 0.66)
        mesh.box_local('iron', ox, oy, dx, dy, nx, ny, u1 + 0.06, u1 + 0.10, 0.0, rail_d1, z0 + 0.62, z0 + 0.66)
        nb = max(6, int(w / 0.16))
        for k in range(nb + 1):
            ub = (u0 - 0.06) + (w + 0.12) * k / nb
            mesh.box_local('iron', ox, oy, dx, dy, nx, ny, ub - 0.012, ub + 0.012, rail_d0 + 0.005, rail_d1 - 0.005, z0 + 0.01, z0 + 0.64)


def _add_townhouse_doorcase(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float,
    z_base: float, z_ground: float, z_door_top: float,
) -> None:
    """Classical Georgian/Victorian recessed entrance doorcase with pilasters, hood, fanlight & brass plaque."""
    um = 0.5 * (u0 + u1)
    recess = 0.28
    z_thresh = z_ground + 0.30
    z_transom = z_thresh + 2.12

    # Two Portland stone entrance steps grounded to z_base
    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u0 - 0.18, u1 + 0.18, -0.08, 0.50, z_base, z_ground + 0.15)
    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u0 - 0.14, u1 + 0.14, -0.20, 0.26, z_ground + 0.15, z_thresh)

    # Recessed stone reveal lining
    jt = 0.085
    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u0, u0 + jt, -recess, 0.04, z_thresh, z_door_top)
    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u1 - jt, u1, -recess, 0.04, z_thresh, z_door_top)
    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u0, u1, -recess, 0.04, z_door_top - jt, z_door_top)

    # Flanking classical Portland stone pilasters
    mesh.pilaster(ox, oy, dx, dy, nx, ny, u0 - 0.12, z_thresh, z_door_top + 0.10, width=0.26, proj=0.14, m='stone_warm', base_h=0.30, cap_h=0.22)
    mesh.pilaster(ox, oy, dx, dy, nx, ny, u1 + 0.12, z_thresh, z_door_top + 0.10, width=0.26, proj=0.14, m='stone_warm', base_h=0.30, cap_h=0.22)

    # Moulded stone entablature & projecting door hood cornice with console brackets
    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u0 - 0.28, u1 + 0.28, -0.02, 0.18, z_door_top + 0.02, z_door_top + 0.22)
    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u0 - 0.36, u1 + 0.36, -0.02, 0.34, z_door_top + 0.22, z_door_top + 0.36)
    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u0 - 0.24, u0 - 0.08, 0.04, 0.26, z_door_top - 0.16, z_door_top + 0.22)
    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u1 + 0.08, u1 + 0.24, 0.04, 0.26, z_door_top - 0.16, z_door_top + 0.22)

    # Recessed 6-panel dark timber door
    iu0, iu1 = u0 + jt, u1 - jt
    gd = -recess + 0.05
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, iu0, iu1, gd - 0.05, gd + 0.02, z_thresh, z_transom)

    pw = (iu1 - iu0 - 0.22) * 0.5
    if pw > 0.12:
        for rz0, rz1 in (
            (z_thresh + 0.16, z_thresh + 0.64),
            (z_thresh + 0.76, z_thresh + 1.42),
            (z_thresh + 1.54, z_transom - 0.14),
        ):
            mesh.box_local('timber_dark', ox, oy, dx, dy, nx, ny, iu0 + 0.07, iu0 + 0.07 + pw, gd + 0.01, gd + 0.045, rz0, rz1)
            mesh.box_local('timber_dark', ox, oy, dx, dy, nx, ny, iu1 - 0.07 - pw, iu1 - 0.07, gd + 0.01, gd + 0.045, rz0, rz1)

    # Brass kickplate, letterbox, handle, knocker
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, iu0 + 0.04, iu1 - 0.04, gd + 0.02, gd + 0.04, z_thresh + 0.01, z_thresh + 0.13)
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, um - 0.11, um + 0.11, gd + 0.02, gd + 0.055, z_thresh + 0.90, z_thresh + 0.97)
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, iu1 - 0.16, iu1 - 0.10, gd + 0.02, gd + 0.08, z_thresh + 0.98, z_thresh + 1.12)
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, um - 0.035, um + 0.035, gd + 0.02, gd + 0.065, z_thresh + 1.38, z_thresh + 1.52)

    # Transom bar & warm-lit glazed Georgian fanlight
    mesh.box_local('ivory', ox, oy, dx, dy, nx, ny, iu0, iu1, gd - 0.02, gd + 0.08, z_transom - 0.05, z_transom + 0.055)
    fl_z0, fl_z1 = z_transom + 0.055, z_door_top - jt
    if fl_z1 > fl_z0 + 0.14:
        mesh.box_local('window_warm', ox, oy, dx, dy, nx, ny, iu0 + 0.03, iu1 - 0.03, gd - 0.02, gd + 0.03, fl_z0, fl_z1)
        for k in range(1, 4):
            ub = iu0 + (iu1 - iu0) * k / 4.0
            mesh.box_local('ivory', ox, oy, dx, dy, nx, ny, ub - 0.016, ub + 0.016, gd + 0.01, gd + 0.055, fl_z0, fl_z1)
        zm = 0.5 * (fl_z0 + fl_z1)
        mesh.box_local('ivory', ox, oy, dx, dy, nx, ny, iu0 + 0.03, iu1 - 0.03, gd + 0.01, gd + 0.055, zm - 0.016, zm + 0.016)

    # Brass office nameplate plaque on pier to the right of the doorcase
    mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, u1 + 0.28, u1 + 0.56, 0.02, 0.06, z_thresh + 1.12, z_thresh + 1.52)
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, u1 + 0.31, u1 + 0.53, 0.055, 0.075, z_thresh + 1.15, z_thresh + 1.49)


def _add_area_railings(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float,
    z_base: float, z_ground: float,
) -> None:
    """Traditional London cast-iron basement-area railings on a granite coping kerb."""
    if u1 - u0 < 0.6:
        return
    z_kerb_top = z_ground + 0.24
    z_rail_top = z_kerb_top + 1.02
    d_rail = 0.44

    mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, u0, u1, 0.0, d_rail + 0.06, z_base, z_kerb_top)
    mesh.box_local('iron', ox, oy, dx, dy, nx, ny, u0 + 0.02, u1 - 0.02, d_rail - 0.03, d_rail + 0.02, z_rail_top - 0.04, z_rail_top)
    mesh.box_local('iron', ox, oy, dx, dy, nx, ny, u0 + 0.02, u1 - 0.02, d_rail - 0.03, d_rail + 0.02, z_kerb_top + 0.12, z_kerb_top + 0.16)
    mesh.box_local('iron', ox, oy, dx, dy, nx, ny, u0 + 0.02, u0 + 0.07, 0.0, d_rail, z_rail_top - 0.04, z_rail_top)
    mesh.box_local('iron', ox, oy, dx, dy, nx, ny, u1 - 0.07, u1 - 0.02, 0.0, d_rail, z_rail_top - 0.04, z_rail_top)

    n_bars = max(7, int((u1 - u0) / 0.16))
    for k in range(n_bars + 1):
        ub = (u0 + 0.05) + (u1 - u0 - 0.10) * k / n_bars
        is_post = (k == 0 or k == n_bars)
        hw = 0.025 if is_post else 0.012
        h_extra = 0.12 if is_post else 0.07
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
    mesh.cylinder('iron', px, py, z_bot, 0.052, 0.052, z_top - z_bot, n=8)
    mesh.box_local('lead', ox, oy, dx, dy, nx, ny, u_pos - 0.14, u_pos + 0.14, 0.0, 0.18, z_top - 0.28, z_top + 0.04)
    mesh.box_local('lead', ox, oy, dx, dy, nx, ny, u_pos - 0.17, u_pos + 0.17, 0.0, 0.21, z_top - 0.04, z_top + 0.05)
    z = z_bot + 1.4
    while z < z_top - 0.5:
        mesh.box_local('iron', ox, oy, dx, dy, nx, ny, u_pos - 0.09, u_pos + 0.09, -0.01, 0.11, z, z + 0.045)
        z += 2.4


def _add_pitched_gabled_roof(
    mesh: ArchMesh,
    ext: list[list[float]],
    front_edge: dict,
    z_eave: float,
    z_ridge: float,
) -> tuple[tuple[float, float], tuple[float, float], float]:
    """Build a watertight pitched double-slope gabled slate roof with raised brick gable parapets.

    Ridge runs parallel to Essex Street (North-South), with West slope toward Essex Street
    and East slope toward Devereux Court, and brick party-wall gable ends on North & South.
    Returns (ridge_north_xy, ridge_south_xy, ridge_angle).
    """
    # Footprint vertices (CCW):
    # V0 = NW (Essex St), V1 = SW (Essex St), V2 = SE (Devereux Ct), V3 = NE, V4 = N step
    V0 = (float(ext[0][0]), float(ext[0][1]))
    V1 = (float(ext[1][0]), float(ext[1][1]))
    V2 = (float(ext[2][0]), float(ext[2][1]))
    V3 = (float(ext[3][0]), float(ext[3][1]))
    V4 = (float(ext[4][0]), float(ext[4][1]))

    # Inward unit vector pointing East (away from Essex Street)
    inx = -float(front_edge['normal'][0])
    iny = -float(front_edge['normal'][1])

    def depth(pt: tuple[float, float]) -> float:
        return (pt[0] - V0[0]) * inx + (pt[1] - V0[1]) * iny

    d4 = depth(V4)
    d3 = depth(V3)
    d2 = depth(V2)
    d_east_max = max(d2, d3)
    d_ridge = d_east_max * 0.49  # Ridge centered across plot depth (~5.7m from Essex St)

    # Intersect depth == d_ridge with North party wall (V0 -> V4) and South party wall (V1 -> V2)
    t_n = d_ridge / max(d4, 1e-4)
    rn = (V0[0] + t_n * (V4[0] - V0[0]), V0[1] + t_n * (V4[1] - V0[1]))
    t_s = d_ridge / max(d2, 1e-4)
    rs = (V1[0] + t_s * (V2[0] - V1[0]), V1[1] + t_s * (V2[1] - V1[1]))

    # Exact linear roof height function z_roof(pt) on West and East slopes
    def z_west(pt: tuple[float, float]) -> float:
        frac = max(0.0, min(1.0, depth(pt) / d_ridge))
        return z_eave + (z_ridge - z_eave) * frac

    def z_east(pt: tuple[float, float]) -> float:
        frac = max(0.0, min(1.0, (d_east_max - depth(pt)) / max(d_east_max - d_ridge, 1e-4)))
        return z_eave + (z_ridge - z_eave) * frac

    # 1. West slate roof slope (facing Essex Street): CCW from above = V0 -> V1 -> rs -> rn
    mesh.face('slate_dark', [
        (V0[0], V0[1], z_eave),
        (V1[0], V1[1], z_eave),
        (rs[0], rs[1], z_ridge),
        (rn[0], rn[1], z_ridge),
    ])

    # 2. East slate roof slope (facing Devereux Court): split cleanly into two planar facets
    # Facet A: rn -> rs -> V2 -> V3
    mesh.face('slate_dark', [
        (rn[0], rn[1], z_ridge),
        (rs[0], rs[1], z_ridge),
        (V2[0], V2[1], z_east(V2)),
        (V3[0], V3[1], z_east(V3)),
    ])
    # Facet B: rn -> V3 -> V4
    mesh.face('slate_dark', [
        (rn[0], rn[1], z_ridge),
        (V3[0], V3[1], z_east(V3)),
        (V4[0], V4[1], z_east(V4)),
    ])

    # 3. Lead ridge roll capping the apex from rn to rs
    rmx = 0.5 * (rn[0] + rs[0])
    rmy = 0.5 * (rn[1] + rs[1])
    ridge_len = hypot(rs[0] - rn[0], rs[1] - rn[1])
    ridge_ang = atan2(rs[1] - rn[1], rs[0] - rn[0])
    mesh.block('lead', rmx, rmy, z_ridge - 0.04, ridge_len + 0.16, 0.28, 0.20, ang=ridge_ang)

    # 4. Solid triangular brick gable walls on South (V1 -> V2) and North (V4 -> V0, plus V3 -> V4)
    # South gable wall (outward normal points South, matching edge V1 -> V2)
    mesh.face('stock', [
        (V1[0], V1[1], z_eave - 0.05),
        (V2[0], V2[1], z_eave - 0.05),
        (V2[0], V2[1], z_east(V2)),
        (rs[0], rs[1], z_ridge),
        (V1[0], V1[1], z_eave),
    ])
    # North gable wall along V4 -> V0 (outward normal points North)
    mesh.face('stock', [
        (V4[0], V4[1], z_eave - 0.05),
        (V0[0], V0[1], z_eave - 0.05),
        (V0[0], V0[1], z_eave),
        (rn[0], rn[1], z_ridge),
        (V4[0], V4[1], z_east(V4)),
    ])
    # Short North rear-return triangular spandrel along V3 -> V4 (outward normal points North)
    mesh.face('stock', [
        (V3[0], V3[1], z_eave - 0.05),
        (V4[0], V4[1], z_eave - 0.05),
        (V4[0], V4[1], z_east(V4)),
        (V3[0], V3[1], z_east(V3)),
    ])

    # 5. Raised London-Building-Act party-wall firebreak parapets & raking stone coping
    # Built as slim 0.30m thick brick upstands sitting flush inside the North & South party walls
    def _add_raking_parapet(p_a, z_a, p_b, z_b, in_nx, in_ny, wall_h=0.34):
        """Extrude a raking brick parapet + Portland stone coping strip along a gable slope."""
        th = 0.28
        a0 = (p_a[0], p_a[1], z_a - 0.05)
        b0 = (p_b[0], p_b[1], z_b - 0.05)
        a1 = (p_a[0], p_a[1], z_a + wall_h)
        b1 = (p_b[0], p_b[1], z_b + wall_h)
        ai0 = (p_a[0] + in_nx * th, p_a[1] + in_ny * th, z_a - 0.05)
        bi0 = (p_b[0] + in_nx * th, p_b[1] + in_ny * th, z_b - 0.05)
        ai1 = (p_a[0] + in_nx * th, p_a[1] + in_ny * th, z_a + wall_h)
        bi1 = (p_b[0] + in_nx * th, p_b[1] + in_ny * th, z_b + wall_h)

        # Brick parapet faces (outer, inner, top)
        mesh.quad('stock', a0, b0, b1, a1)
        mesh.quad('stock', bi0, ai0, ai1, bi1)
        mesh.quad('stone_warm', a1, b1, bi1, ai1)

        # Raking stone coping cap (0.10m high)
        c_h = 0.10
        a2 = (a1[0], a1[1], a1[2] + c_h)
        b2 = (b1[0], b1[1], b1[2] + c_h)
        ai2 = (ai1[0], ai1[1], ai1[2] + c_h)
        bi2 = (bi1[0], bi1[1], bi1[2] + c_h)
        mesh.quad('stone_warm', a1, b1, b2, a2)
        mesh.quad('stone_warm', bi1, ai1, ai2, bi2)
        mesh.quad('stone_warm', a2, b2, bi2, ai2)

    # South party wall inward normal (pointing North into building)
    s_dx, s_dy = V2[0] - V1[0], V2[1] - V1[1]
    s_len = hypot(s_dx, s_dy)
    s_in_nx, s_in_ny = -s_dy / s_len, s_dx / s_len
    _add_raking_parapet(V1, z_eave, rs, z_ridge, s_in_nx, s_in_ny)
    _add_raking_parapet(rs, z_ridge, V2, z_east(V2), s_in_nx, s_in_ny)

    # North party wall inward normal (pointing South into building)
    n_dx, n_dy = V0[0] - V4[0], V0[1] - V4[1]
    n_len = hypot(n_dx, n_dy)
    n_in_nx, n_in_ny = -n_dy / n_len, n_dx / n_len
    _add_raking_parapet(V4, z_east(V4), rn, z_ridge, n_in_nx, n_in_ny)
    _add_raking_parapet(rn, z_ridge, V0, z_eave, n_in_nx, n_in_ny)

    return rn, rs, ridge_ang


def build_refined(spec: dict) -> list:
    """Build the refined 3D architectural mesh payload for 42 Essex Street (OSM 244884791)."""
    mesh = ArchMesh(spec['label'])

    poly_data = spec['polygons'][0]
    ext = poly_data['exterior']
    poly = sh.orient_polygons(sg.Polygon([(float(p[0]), float(p[1])) for p in ext]))
    edges = poly_data['edges']

    z_g_min = float(spec['z_ground_min'])        # 9.14
    z_base = z_g_min - 0.60                      # 8.54 (grounded below lowest street point)
    z_target = float(spec.get('lidar_p75') or spec.get('z_current_max') or 22.24)

    # Elevation schedule for a 3-storey + 1-storey gabled attic London brick townhouse
    # Ground floor: 9.14 -> 13.05 (~3.9m with granite plinth & entablature)
    # 1st floor (piano nobile): 13.05 -> 16.45 (3.40m)
    # 2nd floor: 16.45 -> 19.55 (3.10m)
    # Main cornice & parapet: 19.55 -> 20.30
    # Gabled slate roof: eave 19.65 -> ridge 22.24 (exact match to lidar_p75=22.24)
    # Party-wall chimney stacks + terracotta pots: up to ~23.3m (matches lidar_p95=22.76)
    z_plinth_top = 10.12
    z_gf_top = 13.05
    z_f1_top = 16.45
    z_eave = 19.55
    z_parapet_top = 20.30
    z_roof_eave = 19.62
    z_ridge = min(max(z_target, 21.95), 22.35)

    wall_depth = 0.28

    # 1. Watertight inner dark structural core inset by wall_depth (prevents any light leaks at recessed windows)
    inner_core = poly.buffer(-wall_depth, join_style=2)
    if inner_core.is_empty or inner_core.area < 1.0:
        inner_core = poly
    mesh.extrude_polygon_walls('brick_dark', inner_core, z_base, z_roof_eave)
    mesh.cap_polygon('felt', inner_core, z_roof_eave)

    front_edge = edges[0]
    rear_edge = edges[2]

    # 2. Build each perimeter wall according to its real-world role
    for idx, edge in enumerate(edges):
        ox, oy = float(edge['p0'][0]), float(edge['p0'][1])
        dx, dy = float(edge['dir'][0]), float(edge['dir'][1])
        nx, ny = float(edge['normal'][0]), float(edge['normal'][1])
        L = float(edge['length'])
        is_party = bool(edge['is_party_wall'])
        street = edge.get('nearest_street', '')
        zg_edge = min(float(edge['z_ground_0']), float(edge['z_ground_1']))

        if is_party:
            # South & North party walls: clean flush London stock brick, zero windows or outward projections
            mesh.box_local('stock', ox, oy, dx, dy, nx, ny, 0.0, L, -wall_depth - 0.02, 0.0, z_base, z_roof_eave)
            continue

        is_front = (street == 'Essex Street' and edge.get('street_dist', 99.0) < 6.0)
        is_rear_main = (not is_front and L > 3.5)

        if is_front:
            # --- FRONT FACADE ON ESSEX STREET (L = 5.362m, 2 symmetrical upper bays) ---
            bay_w = 1.32
            bays = [
                (L * 0.29 - bay_w * 0.5, L * 0.29 + bay_w * 0.5),  # North bay
                (L * 0.71 - bay_w * 0.5, L * 0.71 + bay_w * 0.5),  # South bay
            ]

            # Ground floor: dark granite plinth grounded to z_base + rusticated cream stucco
            mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, -0.01, L + 0.01, -wall_depth, 0.06, z_base, z_plinth_top)

            z_gf_band = z_gf_top - 0.28
            # North bay: classical recessed entrance doorcase
            door_u0, door_u1 = 0.62, 1.88
            door_z0 = zg_edge + 0.30
            door_z1 = z_gf_band - 0.38
            # South bay: wide multi-pane Georgian chambers ground window
            gwin_u0, gwin_u1 = 2.62, 4.68
            gwin_z0 = z_plinth_top + 0.32
            gwin_z1 = z_gf_band - 0.36

            gf_openings = [
                (door_u0, door_u1, max(z_plinth_top, door_z0), door_z1),
                (gwin_u0, gwin_u1, gwin_z0, gwin_z1),
            ]
            _add_wall_with_openings(
                mesh, ox, oy, dx, dy, nx, ny, L,
                z_plinth_top, z_gf_band, gf_openings,
                wall_m='render_cream', thickness=wall_depth,
            )

            # Channelled stucco rustication on ground-floor piers
            _add_rusticated_pier(mesh, ox, oy, dx, dy, nx, ny, 0.02, door_u0 - 0.26, z_plinth_top + 0.04, z_gf_band - 0.04)
            _add_rusticated_pier(mesh, ox, oy, dx, dy, nx, ny, door_u1 + 0.26, gwin_u0 - 0.06, z_plinth_top + 0.04, z_gf_band - 0.04)
            _add_rusticated_pier(mesh, ox, oy, dx, dy, nx, ny, gwin_u1 + 0.06, L - 0.02, z_plinth_top + 0.04, z_gf_band - 0.04)

            # Classical townhouse doorcase (north bay)
            _add_townhouse_doorcase(mesh, ox, oy, dx, dy, nx, ny, door_u0, door_u1, z_base, zg_edge, door_z1)

            # Wide multi-pane ground-floor chambers window (south bay) + cast-iron area railings
            _add_georgian_sash_window(
                mesh, ox, oy, dx, dy, nx, ny, gwin_u0, gwin_u1, gwin_z0, gwin_z1,
                is_front=True, with_balconette=False, with_keystone=True, with_hood=False,
                panes_x=4, panes_y_top=2, panes_y_bot=2, glass_m='window_warm',
            )
            _add_area_railings(mesh, ox, oy, dx, dy, nx, ny, gwin_u0 - 0.16, L - 0.12, z_base, zg_edge)

            # Projecting Portland stone platband separating ground floor from brick upper storeys
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_gf_band, m='stone_warm', height=0.28, proj=0.22, steps=2)

            # --- UPPER 2 STOREYS (1st & 2nd floors): London Brick + Gauged Red-Brick Flat Arches ---
            upper_floors = [
                # (z0, z1, sill_off, head_off, balc, hood, py_top, py_bot, glass_m)
                (z_gf_top, z_f1_top, 0.48, 0.56, True, True, 2, 2, 'window_warm'),  # 1st floor piano nobile
                (z_f1_top, z_eave, 0.56, 0.58, False, False, 2, 2, 'pane'),         # 2nd floor
            ]

            for fl_z0, fl_z1, s_off, h_off, has_balc, has_hood, py_t, py_b, g_m in upper_floors:
                wz0 = fl_z0 + s_off
                wz1 = fl_z1 - h_off
                openings = [(u0, u1, wz0, wz1) for (u0, u1) in bays]
                _add_wall_with_openings(
                    mesh, ox, oy, dx, dy, nx, ny, L,
                    fl_z0, fl_z1, openings, wall_m='brick', thickness=wall_depth,
                )
                for (u0, u1) in bays:
                    _add_georgian_sash_window(
                        mesh, ox, oy, dx, dy, nx, ny, u0, u1, wz0, wz1,
                        is_front=True, with_balconette=has_balc, with_keystone=True, with_hood=has_hood,
                        panes_x=3, panes_y_top=py_t, panes_y_bot=py_b, glass_m=g_m,
                    )

            # Rubbed red-brick vertical corner framing strips
            mesh.box_local('brick_red', ox, oy, dx, dy, nx, ny, 0.0, 0.24, -0.02, 0.032, z_gf_top, z_eave)
            mesh.box_local('brick_red', ox, oy, dx, dy, nx, ny, L - 0.24, L, -0.02, 0.032, z_gf_top, z_eave)

            # Portland stone string course between 1st & 2nd floors + continuous 2nd-floor sill band
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_f1_top - 0.16, m='stone_warm', height=0.18, proj=0.15, steps=2)
            mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, 0.0, L, -0.02, 0.08, z_f1_top + 0.42, z_f1_top + 0.55)

            # Rainwater downpipe & hopper head near south party boundary
            _add_rainwater_downpipe(mesh, ox, oy, dx, dy, nx, ny, u_pos=L - 0.22, z_bot=z_plinth_top, z_top=z_eave - 0.40)

            # Bold stepped dentilled Portland stone main cornice + panelled brick parapet with stone coping
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_eave - 0.40, m='stone_warm', height=0.40, proj=0.38, steps=3, dentils=True)
            mesh.box_local('brick', ox, oy, dx, dy, nx, ny, 0.0, L, -0.34, 0.02, z_eave, z_parapet_top - 0.13)
            for (u0, u1) in bays:
                mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u0, u1, 0.01, 0.048, z_eave + 0.14, z_parapet_top - 0.22)
            mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, -0.04, L + 0.04, -0.38, 0.10, z_parapet_top - 0.13, z_parapet_top)

        elif is_rear_main:
            # --- REAR FACADE FACING DEVEREUX COURT (L = 4.987m, 2 bays) ---
            mesh.box_local('stone_dark', ox, oy, dx, dy, nx, ny, 0.0, L, -wall_depth, 0.05, z_base, z_plinth_top)

            # Ground floor: rear service door + rear office sash window
            r_door_u0, r_door_u1 = 0.68, 1.66
            r_door_z0, r_door_z1 = zg_edge + 0.12, z_gf_top - 0.52
            r_win_u0, r_win_u1 = 2.45, 4.10
            r_win_z0, r_win_z1 = z_plinth_top + 0.36, z_gf_top - 0.45

            _add_wall_with_openings(
                mesh, ox, oy, dx, dy, nx, ny, L,
                z_plinth_top, z_gf_top,
                [(r_door_u0, r_door_u1, max(z_plinth_top, r_door_z0), r_door_z1), (r_win_u0, r_win_u1, r_win_z0, r_win_z1)],
                wall_m='stock', thickness=wall_depth,
            )

            # Recessed rear timber door + stone threshold & brick lintel
            mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, r_door_u0 - 0.06, r_door_u1 + 0.06, -0.24, 0.08, z_base, r_door_z0 + 0.08)
            mesh.box_local('timber_dark', ox, oy, dx, dy, nx, ny, r_door_u0 + 0.05, r_door_u1 - 0.05, -0.22, -0.14, r_door_z0, r_door_z1 - 0.04)
            mesh.box_local('ivory', ox, oy, dx, dy, nx, ny, r_door_u0, r_door_u0 + 0.05, -0.22, 0.02, r_door_z0, r_door_z1)
            mesh.box_local('ivory', ox, oy, dx, dy, nx, ny, r_door_u1 - 0.05, r_door_u1, -0.22, 0.02, r_door_z0, r_door_z1)
            mesh.box_local('brick', ox, oy, dx, dy, nx, ny, r_door_u0 - 0.08, r_door_u1 + 0.08, -0.02, 0.04, r_door_z1, r_door_z1 + 0.22)

            _add_georgian_sash_window(
                mesh, ox, oy, dx, dy, nx, ny, r_win_u0, r_win_u1, r_win_z0, r_win_z1,
                is_front=False, with_balconette=False, with_keystone=False,
                panes_x=3, panes_y_top=2, panes_y_bot=2, glass_m='pane',
            )

            # Rear upper 2 storeys: 2 symmetrical bays of London stock brick & recessed sashes
            r_bay_w = 1.18
            r_bays = [
                (L * 0.29 - r_bay_w * 0.5, L * 0.29 + r_bay_w * 0.5),
                (L * 0.71 - r_bay_w * 0.5, L * 0.71 + r_bay_w * 0.5),
            ]
            for fl_z0, fl_z1, s_off, h_off in (
                (z_gf_top, z_f1_top, 0.52, 0.56),
                (z_f1_top, z_eave, 0.56, 0.58),
            ):
                wz0, wz1 = fl_z0 + s_off, fl_z1 - h_off
                openings_r = [(u0, u1, wz0, wz1) for (u0, u1) in r_bays]
                _add_wall_with_openings(
                    mesh, ox, oy, dx, dy, nx, ny, L,
                    fl_z0, fl_z1, openings_r, wall_m='stock', thickness=wall_depth,
                )
                for (u0, u1) in r_bays:
                    _add_georgian_sash_window(
                        mesh, ox, oy, dx, dy, nx, ny, u0, u1, wz0, wz1,
                        is_front=False, with_balconette=False, with_keystone=False,
                        panes_x=3, panes_y_top=2, panes_y_bot=2, glass_m='pane',
                    )

            # Rear rainwater downpipe & hopper head
            _add_rainwater_downpipe(mesh, ox, oy, dx, dy, nx, ny, u_pos=0.22, z_bot=z_plinth_top, z_top=z_eave - 0.22)

            # Rear stepped stone cornice & stock-brick parapet with coping
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_eave - 0.24, m='stone_warm', height=0.28, proj=0.22, steps=2, dentils=False)
            mesh.box_local('stock', ox, oy, dx, dy, nx, ny, 0.0, L, -0.32, 0.0, z_eave + 0.04, z_parapet_top - 0.16)
            mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, -0.03, L + 0.03, -0.35, 0.06, z_parapet_top - 0.16, z_parapet_top - 0.04)

        else:
            # --- SHORT EXPOSED NORTH REAR-RETURN WALL (Edge 3, L = 1.962m) ---
            mesh.box_local('stone_dark', ox, oy, dx, dy, nx, ny, 0.0, L, -wall_depth, 0.05, z_base, z_plinth_top)
            # Narrow Georgian staircase landing windows on 1st and 2nd floors
            sw_u0, sw_u1 = L * 0.5 - 0.42, L * 0.5 + 0.42
            side_openings = [
                (sw_u0, sw_u1, z_gf_top + 0.65, z_f1_top - 0.72),
                (sw_u0, sw_u1, z_f1_top + 0.65, z_eave - 0.72),
            ]
            _add_wall_with_openings(
                mesh, ox, oy, dx, dy, nx, ny, L,
                z_plinth_top, z_eave, side_openings,
                wall_m='stock', thickness=wall_depth,
            )
            for (u0, u1, wz0, wz1) in side_openings:
                _add_georgian_sash_window(
                    mesh, ox, oy, dx, dy, nx, ny, u0, u1, wz0, wz1,
                    is_front=False, with_balconette=False, with_keystone=False,
                    panes_x=2, panes_y_top=2, panes_y_bot=2, glass_m='pane',
                )
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_eave - 0.24, m='stone_warm', height=0.28, proj=0.18, steps=2, dentils=False)
            mesh.box_local('stock', ox, oy, dx, dy, nx, ny, 0.0, L, -0.32, 0.0, z_eave + 0.04, z_parapet_top - 0.16)
            mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, -0.02, L + 0.02, -0.35, 0.05, z_parapet_top - 0.16, z_parapet_top - 0.04)

    # 3. Authentic Double-Pitched Gabled Slate Roof (z_roof_eave -> z_ridge)
    rn, rs, ridge_ang = _add_pitched_gabled_roof(mesh, ext, front_edge, z_roof_eave, z_ridge)

    # 4. Paired Lead-Cheeked Attic Dormer Windows on Front (Essex St) and Rear (Devereux Ct) Roof Slopes
    for edge in (front_edge, rear_edge):
        ox, oy = float(edge['p0'][0]), float(edge['p0'][1])
        dx, dy = float(edge['dir'][0]), float(edge['dir'][1])
        nx, ny = float(edge['normal'][0]), float(edge['normal'][1])
        L = float(edge['length'])
        # Inset ~1.35m from the facade plane so dormers emerge cleanly out of the pitched slate slope
        dox = ox - 1.35 * nx
        doy = oy - 1.35 * ny
        for uc in (L * 0.29, L * 0.71):
            mesh.dormer_window(
                dox, doy, dx, dy, nx, ny,
                uc=uc,
                z0=z_roof_eave + 0.42,
                width=1.18,
                height=1.42,
                depth=1.55,
                cheek_m='lead',
                frame_m='ivory',
                glass_m='pane',
                roof_m='lead',
            )

    # 5. Glazed Conservation Rooflight near the ridge on the rear slope
    in_east_x = -float(front_edge['normal'][0])
    in_east_y = -float(front_edge['normal'][1])
    rmx = 0.5 * (rn[0] + rs[0]) + 1.15 * in_east_x
    rmy = 0.5 * (rn[1] + rs[1]) + 1.15 * in_east_y
    mesh.block('lead', rmx, rmy, z_ridge - 0.62, 1.55, 0.96, 0.22, ang=ridge_ang)
    mesh.block('skylight', rmx, rmy, z_ridge - 0.40, 1.36, 0.78, 0.12, ang=ridge_ang)

    # 6. Authentic London Terraced Brick Chimney Stacks with Terracotta Pots on Both Party-Wall Gables
    # South party wall (Edge 1) main chimney stack (3 terracotta pots)
    e_s = edges[1]
    s_ang = atan2(float(e_s['dir'][1]), float(e_s['dir'][0]))
    s_x = rs[0] - 0.48 * float(e_s['normal'][0]) - 0.45 * float(e_s['dir'][0])
    s_y = rs[1] - 0.48 * float(e_s['normal'][1]) - 0.45 * float(e_s['dir'][1])
    mesh.chimney_stack(
        s_x, s_y, z_base=z_roof_eave + 1.05,
        l=1.75, w=0.68, h=2.15, ang=s_ang,
        body_m='brick', cap_m='stone_warm', pot_m='terracotta', n_pots=3,
    )

    # North party wall (Edge 4) secondary chimney stack (2 terracotta pots)
    e_n = edges[4]
    n_ang = atan2(float(e_n['dir'][1]), float(e_n['dir'][0]))
    n_x = rn[0] - 0.48 * float(e_n['normal'][0]) - 0.35 * float(e_n['dir'][0])
    n_y = rn[1] - 0.48 * float(e_n['normal'][1]) - 0.35 * float(e_n['dir'][1])
    mesh.chimney_stack(
        n_x, n_y, z_base=z_roof_eave + 1.05,
        l=1.35, w=0.66, h=1.95, ang=n_ang,
        body_m='brick', cap_m='stone_warm', pot_m='terracotta', n_pots=2,
    )

    return mesh.to_payload()
