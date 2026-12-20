"""Refined 3D architectural model for Building #32 (OSM ID: 244884789).

Real-world building: 43 Essex Street, London WC2R 3JF (Bates Solicitors).
Location: East side of Essex Street (between The Edgar Wallace at No. 40 and Strand),
backing onto Devereux Court.
Style: Late Georgian / Victorian 4-storey brick townhouse & chambers with traditional
dark-painted timber shopfront, 6-over-6 recessed timber sash windows, gauged red-brick
flat-arch lintels with stone keystones, dentilled stone cornice, brick parapet, and
slate mansard attic roof with lead-cheeked dormers and party-wall brick chimney stacks.
"""
from __future__ import annotations

from math import atan2, hypot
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
    thickness: float = 0.30,
) -> None:
    """Build a masonry facade panel with true 3D rectangular cutouts for windows/doors.

    Wall exterior sits at d=0, interior at d=-thickness.
    openings is a list of (u0, u1, z0, z1) in edge-local coordinates.
    """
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
            inside_opening = any(o[0] <= um <= o[1] and o[2] <= zm <= o[3] for o in openings)
            if not inside_opening:
                mesh.box_local(
                    wall_m, ox, oy, dx, dy, nx, ny,
                    ua, ub, -thickness, 0.0, za, zb,
                )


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
) -> None:
    """Build a detailed recessed Georgian 6-over-6 (or 3-over-3) timber sash window."""
    w = u1 - u0
    h = z1 - z0
    if w < 0.45 or h < 0.55:
        return

    recess = 0.24 if is_front else 0.20
    reveal_m = 'stone_warm' if is_front else 'trim'
    sill_m = 'stone_warm'
    lintel_m = 'brick_red' if is_front else 'brick'
    frame_m = 'ivory'
    glass_m = 'pane'

    # 1. Deep masonry/painted reveal surround (jambs, head, sill bed)
    jt = 0.055
    mesh.box_local(reveal_m, ox, oy, dx, dy, nx, ny, u0, u0 + jt, -recess, 0.015, z0, z1)
    mesh.box_local(reveal_m, ox, oy, dx, dy, nx, ny, u1 - jt, u1, -recess, 0.015, z0, z1)
    mesh.box_local(reveal_m, ox, oy, dx, dy, nx, ny, u0, u1, -recess, 0.015, z1 - jt, z1)
    mesh.box_local(reveal_m, ox, oy, dx, dy, nx, ny, u0, u1, -recess, 0.015, z0, z0 + jt)

    # 2. Recessed glass plane (upper sash slightly proud of lower sash like a real double-hung sash)
    z_mid = z0 + h * 0.50
    g_bot = -recess + 0.035
    g_top = -recess + 0.070
    mesh.box_local(glass_m, ox, oy, dx, dy, nx, ny, u0 + jt, u1 - jt, g_bot - 0.02, g_bot, z0 + jt, z_mid + 0.02)
    mesh.box_local(glass_m, ox, oy, dx, dy, nx, ny, u0 + jt, u1 - jt, g_top - 0.02, g_top, z_mid - 0.02, z1 - jt)

    # 3. Outer sash box frame
    ft = 0.055
    fd0, fd1 = g_top - 0.01, g_top + 0.05
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, u0 + jt, u0 + jt + ft, fd0, fd1, z0 + jt, z1 - jt)
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, u1 - jt - ft, u1 - jt, fd0, fd1, z0 + jt, z1 - jt)
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, u0 + jt, u1 - jt, fd0, fd1, z0 + jt, z0 + jt + ft)
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, u0 + jt, u1 - jt, fd0, fd1, z1 - jt - ft, z1 - jt)

    # Heavy central meeting rail
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, u0 + jt, u1 - jt, g_bot, fd1 + 0.01, z_mid - 0.032, z_mid + 0.032)

    # Fine Georgian glazing bars (upper and lower sashes)
    u_in0, u_in1 = u0 + jt + ft, u1 - jt - ft
    z_in0, z_in1 = z0 + jt + ft, z1 - jt - ft
    bar_w = 0.016
    for i in range(1, panes_x):
        um = u_in0 + (u_in1 - u_in0) * i / panes_x
        mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, um - bar_w, um + bar_w, g_top, g_top + 0.03, z_mid + 0.03, z_in1)
        mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, um - bar_w, um + bar_w, g_bot, g_bot + 0.03, z_in0, z_mid - 0.03)
    for j in range(1, panes_y_top):
        zm = z_mid + 0.03 + (z_in1 - (z_mid + 0.03)) * j / panes_y_top
        mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, u_in0, u_in1, g_top, g_top + 0.03, zm - bar_w, zm + bar_w)
    for j in range(1, panes_y_bot):
        zm = z_in0 + ((z_mid - 0.03) - z_in0) * j / panes_y_bot
        mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, u_in0, u_in1, g_bot, g_bot + 0.03, zm - bar_w, zm + bar_w)

    # 4. Projecting stone sill with subtle drip/corbel
    sill_proj = 0.14 if is_front else 0.10
    mesh.box_local(sill_m, ox, oy, dx, dy, nx, ny, u0 - 0.09, u1 + 0.09, -0.04, sill_proj, z0 - 0.13, z0 + 0.015)
    if is_front:
        # Sill end brackets
        mesh.box_local(sill_m, ox, oy, dx, dy, nx, ny, u0 - 0.07, u0 + 0.06, -0.02, sill_proj * 0.72, z0 - 0.22, z0 - 0.13)
        mesh.box_local(sill_m, ox, oy, dx, dy, nx, ny, u1 - 0.06, u1 + 0.07, -0.02, sill_proj * 0.72, z0 - 0.22, z0 - 0.13)

    # 5. Gauged flat-arch brick lintel (slightly splayed/wider than opening)
    lintel_h = 0.28 if is_front else 0.22
    lintel_proj = 0.045 if is_front else 0.03
    mesh.box_local(lintel_m, ox, oy, dx, dy, nx, ny, u0 - 0.10, u1 + 0.10, -0.02, lintel_proj, z1, z1 + lintel_h)

    # 6. Projecting Portland-stone keystone
    if with_keystone:
        um = 0.5 * (u0 + u1)
        mesh.box_local(
            'stone_warm', ox, oy, dx, dy, nx, ny,
            um - 0.11, um + 0.11, 0.0, lintel_proj + 0.065, z1 - 0.04, z1 + lintel_h + 0.08,
        )

    # 7. First-floor wrought-iron Juliet window guard / balconette
    if with_balconette:
        # Stone ledge extension
        mesh.box_local(sill_m, ox, oy, dx, dy, nx, ny, u0 - 0.12, u1 + 0.12, 0.0, 0.26, z0 - 0.14, z0 + 0.01)
        # Top and bottom iron rails
        rail_d0, rail_d1 = 0.20, 0.24
        mesh.box_local('iron', ox, oy, dx, dy, nx, ny, u0 - 0.10, u1 + 0.10, rail_d0, rail_d1, z0 + 0.58, z0 + 0.62)
        mesh.box_local('iron', ox, oy, dx, dy, nx, ny, u0 - 0.10, u1 + 0.10, rail_d0, rail_d1, z0 + 0.06, z0 + 0.10)
        # Side returns into wall
        mesh.box_local('iron', ox, oy, dx, dy, nx, ny, u0 - 0.10, u0 - 0.06, 0.0, rail_d1, z0 + 0.58, z0 + 0.62)
        mesh.box_local('iron', ox, oy, dx, dy, nx, ny, u1 + 0.06, u1 + 0.10, 0.0, rail_d1, z0 + 0.58, z0 + 0.62)
        # Vertical iron balusters
        nb = max(5, int((u1 - u0) / 0.16))
        for k in range(nb + 1):
            ub = (u0 - 0.06) + (w + 0.12) * k / nb
            mesh.box_local('iron', ox, oy, dx, dy, nx, ny, ub - 0.012, ub + 0.012, rail_d0 + 0.005, rail_d1 - 0.005, z0 + 0.01, z0 + 0.60)


def _add_traditional_shopfront(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    length: float,
    z_base: float, z_ground_ref: float, z_gf_top: float,
) -> None:
    """Build the authentic traditional timber shopfront of 43 Essex Street (Bates Solicitors).

    Left/north side: recessed 6-panel solicitor's entrance door with fanlight and brass hardware.
    Right/south side: classic multi-pane timber-framed bow/flat shop display window over a
    panelled stallriser, framed by fluted pilasters and a deep moulded fascia cornice.
    """
    sf_m = 'shopfront_dark'
    plinth_m = 'granite_dark'
    door_m = 'timber_dark'

    z_stall_top = z_ground_ref + 0.72
    z_win_top = z_gf_top - 0.62
    z_fascia_bot = z_gf_top - 0.62
    z_fascia_top = z_gf_top - 0.14

    # 1. Dark granite base plinth grounded down to z_base (absorbs street slope cleanly)
    mesh.box_local(plinth_m, ox, oy, dx, dy, nx, ny, 0.0, length, -0.30, 0.09, z_base, z_ground_ref + 0.22)

    # 2. Flanking & intermediate timber pilasters with base plinths and capitals/consoles
    pil_positions = [
        (0.04, 0.34),       # North outer pilaster
        (1.42, 1.70),       # Mullion pilaster separating door and shop window
        (length - 0.34, length - 0.04),  # South outer pilaster
    ]
    for u0, u1 in pil_positions:
        # Main shaft
        mesh.box_local(sf_m, ox, oy, dx, dy, nx, ny, u0, u1, -0.02, 0.14, z_ground_ref + 0.20, z_fascia_bot)
        # Fluted/recessed panel trim on shaft
        mesh.box_local(sf_m, ox, oy, dx, dy, nx, ny, u0 + 0.04, u1 - 0.04, 0.14, 0.165, z_ground_ref + 0.45, z_fascia_bot - 0.30)
        # Base pedestal
        mesh.box_local(plinth_m, ox, oy, dx, dy, nx, ny, u0 - 0.02, u1 + 0.02, -0.02, 0.17, z_base, z_ground_ref + 0.42)
        # Carved console bracket at top of pilaster supporting fascia cornice
        mesh.box_local(sf_m, ox, oy, dx, dy, nx, ny, u0 - 0.03, u1 + 0.03, 0.0, 0.22, z_fascia_bot - 0.22, z_fascia_bot + 0.04)
        mesh.box_local('gold', ox, oy, dx, dy, nx, ny, u0 + 0.04, u1 - 0.04, 0.21, 0.23, z_fascia_bot - 0.14, z_fascia_bot - 0.06)

    # 3. Recessed solicitor's entrance doorway (u = 0.34 .. 1.42)
    du0, du1 = 0.34, 1.42
    d_rec = -0.36
    # Stone threshold step
    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, du0 - 0.02, du1 + 0.02, d_rec, 0.14, z_base, z_ground_ref + 0.14)
    # Recessed doorway side cheeks & soffit
    mesh.box_local(sf_m, ox, oy, dx, dy, nx, ny, du0, du0 + 0.07, d_rec, 0.04, z_ground_ref + 0.14, z_win_top)
    mesh.box_local(sf_m, ox, oy, dx, dy, nx, ny, du1 - 0.07, du1, d_rec, 0.04, z_ground_ref + 0.14, z_win_top)
    mesh.box_local(sf_m, ox, oy, dx, dy, nx, ny, du0, du1, d_rec, 0.04, z_win_top - 0.07, z_win_top)
    # Door leaf (6-panel timber door)
    z_door_top = z_ground_ref + 2.28
    mesh.box_local(door_m, ox, oy, dx, dy, nx, ny, du0 + 0.07, du1 - 0.07, d_rec - 0.06, d_rec + 0.02, z_ground_ref + 0.14, z_door_top)
    # Raised timber panels on door (2 columns x 3 rows)
    dw = (du1 - du0) - 0.14
    for col in range(2):
        pu0 = du0 + 0.14 + col * (dw * 0.46)
        pu1 = pu0 + dw * 0.38
        for pz0, pz1 in (
            (z_ground_ref + 0.28, z_ground_ref + 0.78),
            (z_ground_ref + 0.90, z_ground_ref + 1.52),
            (z_ground_ref + 1.64, z_ground_ref + 2.14),
        ):
            mesh.box_local(sf_m, ox, oy, dx, dy, nx, ny, pu0, pu1, d_rec + 0.01, d_rec + 0.045, pz0, pz1)
    # Brass kickplate, handle & solicitor's plaque
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, du0 + 0.10, du1 - 0.10, d_rec + 0.02, d_rec + 0.04, z_ground_ref + 0.15, z_ground_ref + 0.26)
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, du1 - 0.24, du1 - 0.16, d_rec + 0.02, d_rec + 0.09, z_ground_ref + 1.08, z_ground_ref + 1.24)
    # Brass name plaque on north pilaster
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, 0.09, 0.29, 0.14, 0.175, z_ground_ref + 1.25, z_ground_ref + 1.68)

    # Transom bar & glazed fanlight above door
    mesh.box_local(sf_m, ox, oy, dx, dy, nx, ny, du0 + 0.05, du1 - 0.05, d_rec, d_rec + 0.08, z_door_top, z_door_top + 0.09)
    mesh.box_local('window_warm', ox, oy, dx, dy, nx, ny, du0 + 0.09, du1 - 0.09, d_rec - 0.02, d_rec + 0.02, z_door_top + 0.09, z_win_top - 0.07)
    # Fanlight radial/vertical glazing bars
    for frac in (0.33, 0.67):
        um = du0 + 0.09 + (du1 - du0 - 0.18) * frac
        mesh.box_local('ivory', ox, oy, dx, dy, nx, ny, um - 0.015, um + 0.015, d_rec + 0.01, d_rec + 0.045, z_door_top + 0.09, z_win_top - 0.07)

    # 4. Traditional multi-pane timber shop display window (u = 1.70 .. length - 0.34)
    wu0, wu1 = 1.70, length - 0.34
    # Panelled stallriser below window
    mesh.box_local(sf_m, ox, oy, dx, dy, nx, ny, wu0, wu1, -0.06, 0.11, z_ground_ref + 0.20, z_stall_top)
    # Recessed decorative stallriser panels (3 panels)
    sw = wu1 - wu0
    for k in range(3):
        pu0 = wu0 + 0.10 + k * (sw - 0.20) / 3.0 + 0.04
        pu1 = wu0 + 0.10 + (k + 1) * (sw - 0.20) / 3.0 - 0.04
        mesh.box_local('timber_dark', ox, oy, dx, dy, nx, ny, pu0, pu1, 0.11, 0.135, z_ground_ref + 0.28, z_stall_top - 0.08)
    # Projecting moulded timber shop window sill
    mesh.box_local(sf_m, ox, oy, dx, dy, nx, ny, wu0 - 0.03, wu1 + 0.03, -0.04, 0.19, z_stall_top - 0.04, z_stall_top + 0.07)

    # Glazed display bay (slightly recessed behind timber frame, warm interior backing)
    mesh.box_local('window_warm', ox, oy, dx, dy, nx, ny, wu0 + 0.06, wu1 - 0.06, -0.18, -0.14, z_stall_top + 0.07, z_win_top - 0.06)
    mesh.box_local('glass_clear', ox, oy, dx, dy, nx, ny, wu0 + 0.04, wu1 - 0.04, -0.03, 0.02, z_stall_top + 0.07, z_win_top - 0.06)

    # Outer timber window frame
    mesh.box_local(sf_m, ox, oy, dx, dy, nx, ny, wu0, wu0 + 0.07, -0.05, 0.11, z_stall_top + 0.07, z_win_top)
    mesh.box_local(sf_m, ox, oy, dx, dy, nx, ny, wu1 - 0.07, wu1, -0.05, 0.11, z_stall_top + 0.07, z_win_top)
    mesh.box_local(sf_m, ox, oy, dx, dy, nx, ny, wu0, wu1, -0.05, 0.11, z_win_top - 0.08, z_win_top)

    # Multi-pane Georgian/Victorian shopfront glazing bars (4 columns x 3 rows)
    n_cols, n_rows = 4, 3
    for i in range(1, n_cols):
        um = wu0 + 0.07 + (sw - 0.14) * i / n_cols
        mesh.box_local(sf_m, ox, oy, dx, dy, nx, ny, um - 0.024, um + 0.024, -0.02, 0.06, z_stall_top + 0.07, z_win_top - 0.08)
    for j in range(1, n_rows):
        zm = (z_stall_top + 0.07) + ((z_win_top - 0.08) - (z_stall_top + 0.07)) * j / n_rows
        mesh.box_local(sf_m, ox, oy, dx, dy, nx, ny, wu0 + 0.07, wu1 - 0.07, -0.02, 0.06, zm - 0.022, zm + 0.022)

    # 5. Deep timber fascia signboard + gold border line + stepped projecting cornice hood
    mesh.box_local(sf_m, ox, oy, dx, dy, nx, ny, 0.0, length, -0.04, 0.16, z_fascia_bot, z_fascia_top)
    # Subtle gold lettering/border strip on fascia
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, 0.32, length - 0.32, 0.155, 0.175, z_fascia_bot + 0.18, z_fascia_bot + 0.28)
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, 0.24, length - 0.24, 0.155, 0.17, z_fascia_bot + 0.05, z_fascia_bot + 0.075)
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, 0.24, length - 0.24, 0.155, 0.17, z_fascia_top - 0.075, z_fascia_top - 0.05)

    # Projecting shopfront cornice with lead flashing top
    mesh.cornice_band(
        ox, oy, dx, dy, nx, ny,
        0.0, length, z_fascia_top,
        m=sf_m, height=0.22, proj=0.34, steps=3, dentils=False,
    )
    mesh.box_local('lead', ox, oy, dx, dy, nx, ny, -0.06, length + 0.06, 0.0, 0.36, z_fascia_top + 0.22, z_fascia_top + 0.26)


def _add_rear_ground_floor(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    length: float,
    z_base: float, z_ground_ref: float, z_gf_top: float,
) -> None:
    """Build the rear courtyard (Devereux Court) ground floor with plinth, service door, and office window."""
    # Rear dark stone plinth grounded to z_base
    mesh.box_local('stone_dark', ox, oy, dx, dy, nx, ny, 0.0, length, -0.30, 0.05, z_base, z_ground_ref + 0.35)

    # Openings: left service door, right rear office sash window
    door_u0, door_u1 = 0.72, 1.72
    door_z0, door_z1 = z_ground_ref + 0.05, z_ground_ref + 2.28
    win_u0, win_u1 = 2.65, 4.15
    win_z0, win_z1 = z_ground_ref + 0.85, z_ground_ref + 2.55

    _add_wall_with_openings(
        mesh, ox, oy, dx, dy, nx, ny, length,
        z_ground_ref + 0.35, z_gf_top,
        [(door_u0, door_u1, door_z0, door_z1), (win_u0, win_u1, win_z0, win_z1)],
        wall_m='stock', thickness=0.30,
    )

    # Rear recessed timber service door
    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, door_u0 - 0.06, door_u1 + 0.06, -0.24, 0.06, z_base, door_z0 + 0.08)
    mesh.box_local('timber_dark', ox, oy, dx, dy, nx, ny, door_u0 + 0.04, door_u1 - 0.04, -0.22, -0.14, door_z0, door_z1 - 0.04)
    mesh.box_local('ivory', ox, oy, dx, dy, nx, ny, door_u0, door_u0 + 0.05, -0.22, 0.02, door_z0, door_z1)
    mesh.box_local('ivory', ox, oy, dx, dy, nx, ny, door_u1 - 0.05, door_u1, -0.22, 0.02, door_z0, door_z1)
    mesh.box_local('brick', ox, oy, dx, dy, nx, ny, door_u0 - 0.08, door_u1 + 0.08, -0.02, 0.04, door_z1, door_z1 + 0.22)

    # Rear ground office window
    _add_georgian_sash_window(
        mesh, ox, oy, dx, dy, nx, ny,
        win_u0, win_u1, win_z0, win_z1,
        is_front=False, with_balconette=False, with_keystone=False,
        panes_x=3, panes_y_top=2, panes_y_bot=2,
    )


def build_refined(spec: dict) -> list:
    """Build the refined architectural mesh payload for 43 Essex Street (OSM 244884789)."""
    mesh = ArchMesh(spec['label'])

    poly_data = spec['polygons'][0]
    ext = poly_data['exterior']
    poly = sh.orient_polygons(Polygon(ext))
    edges = poly_data['edges']

    z_base = spec['z_ground_min'] - 0.60
    z_g_front = min(edges[0]['z_ground_0'], edges[0]['z_ground_1'])
    z_g_rear = min(edges[2]['z_ground_0'], edges[2]['z_ground_1'])

    # Classic Georgian 4-storey diminishing floor heights
    # Ground floor: 9.45 -> 13.15 (3.70m)
    # 1st floor (piano nobile): 13.15 -> 16.35 (3.20m)
    # 2nd floor: 16.35 -> 19.25 (2.90m)
    # 3rd floor: 19.25 -> 21.85 (2.60m)
    # Cornice + parapet: 21.85 -> 22.70
    # Slate mansard attic: 22.10 -> 24.05 (matches lidar_p75=23.63 / z_current_max=23.65)
    # Chimney stacks with terracotta pots: up to ~25.75 (matches lidar_p95=25.93)
    z_gf_top = 13.15
    z_f1_top = 16.35
    z_f2_top = 19.25
    z_eave = 21.85
    z_parapet_top = 22.72
    z_mansard_base = 22.05
    z_mansard_top = 24.05

    # 1. Watertight dark inner structural core inset by 0.30m (prevents any light leaks at recessed openings)
    inner_core = poly.buffer(-0.30, join_style=2)
    if not inner_core.is_empty and inner_core.area > 1.0:
        mesh.extrude_polygon_walls('brick_dark', inner_core, z_base, z_mansard_base)
        mesh.cap_polygon('felt', inner_core, z_mansard_base)

    # 2. Identify front (Essex Street), rear (Devereux Court), and party walls
    for idx, edge in enumerate(edges):
        p0 = edge['p0']
        ox, oy = float(p0[0]), float(p0[1])
        dx, dy = float(edge['dir'][0]), float(edge['dir'][1])
        nx, ny = float(edge['normal'][0]), float(edge['normal'][1])
        length = float(edge['length'])
        is_party = bool(edge['is_party_wall'])
        street = edge.get('nearest_street', '')

        if is_party:
            # Clean London stock brick party wall (no windows, no protruding cornices)
            mesh.box_local('stock', ox, oy, dx, dy, nx, ny, 0.0, length, -0.32, 0.0, z_base, z_eave)
            # Raised party-wall firebreak parapet upstand along roof edge with stone coping
            mesh.box_local('stock', ox, oy, dx, dy, nx, ny, 0.0, length, -0.32, 0.0, z_eave, z_parapet_top + 0.15)
            mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, 0.0, length, -0.34, 0.02, z_parapet_top + 0.15, z_parapet_top + 0.27)
            continue

        is_front = (street == 'Essex Street' and edge.get('street_dist', 99.0) < 6.0)

        if is_front:
            # --- FRONT FACADE (ESSEX STREET) ---
            _add_traditional_shopfront(mesh, ox, oy, dx, dy, nx, ny, length, z_base, z_g_front, z_gf_top)

            # Upper 3 storeys: 2 symmetrical Georgian window bays
            bay_w = 1.24
            bay_centers = [length * 0.30, length * 0.70]
            openings: list[tuple[float, float, float, float]] = []

            # Floor window vertical bounds (diminishing Georgian hierarchy)
            floor_specs = [
                # (z0, z1, with_balconette, with_keystone, panes_y_top, panes_y_bot)
                (z_gf_top + 0.55, z_f1_top - 0.55, True, True, 2, 2),   # 1st floor tall piano nobile
                (z_f1_top + 0.58, z_f2_top - 0.52, False, True, 2, 2),  # 2nd floor
                (z_f2_top + 0.55, z_eave - 0.55, False, False, 1, 2),   # 3rd floor shorter attic-scale sash
            ]

            for z0, z1, _, _, _, _ in floor_specs:
                for uc in bay_centers:
                    openings.append((uc - bay_w * 0.5, uc + bay_w * 0.5, z0, z1))

            # Build brick facade wall with real cutouts
            _add_wall_with_openings(
                mesh, ox, oy, dx, dy, nx, ny, length,
                z_gf_top, z_eave, openings, wall_m='brick', thickness=0.30,
            )

            # Subtle rubbed-brick corner framing strips (quoin-like vertical pilasters)
            mesh.box_local('brick_red', ox, oy, dx, dy, nx, ny, 0.0, 0.24, -0.02, 0.035, z_gf_top, z_eave)
            mesh.box_local('brick_red', ox, oy, dx, dy, nx, ny, length - 0.24, length, -0.02, 0.035, z_gf_top, z_eave)

            # Insert recessed Georgian sash windows
            for z0, z1, has_balc, has_key, py_top, py_bot in floor_specs:
                for uc in bay_centers:
                    _add_georgian_sash_window(
                        mesh, ox, oy, dx, dy, nx, ny,
                        uc - bay_w * 0.5, uc + bay_w * 0.5, z0, z1,
                        is_front=True,
                        with_balconette=has_balc,
                        with_keystone=has_key,
                        panes_x=3,
                        panes_y_top=py_top,
                        panes_y_bot=py_bot,
                    )

            # Stone string courses between upper storeys
            mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, -0.04, length + 0.04, -0.02, 0.12, z_gf_top + 0.08, z_gf_top + 0.24)
            mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, -0.03, length + 0.03, -0.02, 0.08, z_f1_top - 0.06, z_f1_top + 0.08)

            # Stepped dentilled classical Portland-stone main cornice at eave
            mesh.cornice_band(
                ox, oy, dx, dy, nx, ny,
                0.0, length, z_eave - 0.22,
                m='stone_warm', height=0.40, proj=0.34, steps=3, dentils=True,
            )

            # Brick parapet with stone coping above cornice
            mesh.box_local('brick', ox, oy, dx, dy, nx, ny, 0.0, length, -0.32, 0.02, z_eave + 0.18, z_parapet_top - 0.12)
            mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, -0.04, length + 0.04, -0.36, 0.08, z_parapet_top - 0.12, z_parapet_top)

        else:
            # --- REAR FACADE (DEVEREUX COURT) ---
            _add_rear_ground_floor(mesh, ox, oy, dx, dy, nx, ny, length, z_base, z_g_rear, z_gf_top)

            bay_w = 1.18
            bay_centers = [length * 0.30, length * 0.70]
            openings_r: list[tuple[float, float, float, float]] = []
            rear_floors = [
                (z_gf_top + 0.55, z_f1_top - 0.58, 2, 2),
                (z_f1_top + 0.58, z_f2_top - 0.54, 2, 2),
                (z_f2_top + 0.55, z_eave - 0.58, 1, 2),
            ]
            for z0, z1, _, _ in rear_floors:
                for uc in bay_centers:
                    openings_r.append((uc - bay_w * 0.5, uc + bay_w * 0.5, z0, z1))

            _add_wall_with_openings(
                mesh, ox, oy, dx, dy, nx, ny, length,
                z_gf_top, z_eave, openings_r, wall_m='stock', thickness=0.30,
            )

            for z0, z1, py_top, py_bot in rear_floors:
                for uc in bay_centers:
                    _add_georgian_sash_window(
                        mesh, ox, oy, dx, dy, nx, ny,
                        uc - bay_w * 0.5, uc + bay_w * 0.5, z0, z1,
                        is_front=False,
                        with_balconette=False,
                        with_keystone=False,
                        panes_x=3,
                        panes_y_top=py_top,
                        panes_y_bot=py_bot,
                    )

            # Rear cast-iron rainwater downpipe and hopper head
            pipe_u = 0.22
            mesh.box_local('iron', ox, oy, dx, dy, nx, ny, pipe_u - 0.045, pipe_u + 0.045, 0.0, 0.11, z_base + 0.4, z_eave - 0.15)
            mesh.box_local('iron', ox, oy, dx, dy, nx, ny, pipe_u - 0.14, pipe_u + 0.14, 0.0, 0.22, z_eave - 0.32, z_eave - 0.04)

            # Simpler rear stepped cornice & brick parapet
            mesh.cornice_band(
                ox, oy, dx, dy, nx, ny,
                0.0, length, z_eave - 0.16,
                m='stone_warm', height=0.28, proj=0.22, steps=2, dentils=False,
            )
            mesh.box_local('stock', ox, oy, dx, dy, nx, ny, 0.0, length, -0.32, 0.0, z_eave + 0.12, z_parapet_top - 0.14)
            mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, -0.02, length + 0.02, -0.35, 0.05, z_parapet_top - 0.14, z_parapet_top - 0.02)

    # 3. Slate Mansard Attic Roof (inset inside the parapet perimeter)
    roof_base_poly = poly.buffer(-0.28, join_style=2)
    inner_roof = mesh.mansard_roof(
        roof_base_poly,
        z_eave=z_mansard_base,
        z_top=z_mansard_top,
        inset=1.15,
        slope_m='slate_dark',
        cap_m='lead',
        parapet_m='stone_warm',
        parapet_h=0.0,  # Parapets already built cleanly per-edge above
    )

    # 4. Lead-cheeked mansard dormer windows on front (Essex Street) and rear (Devereux Court) slopes
    for edge in edges:
        if edge['is_party_wall']:
            continue
        p0 = edge['p0']
        ox, oy = float(p0[0]), float(p0[1])
        dx, dy = float(edge['dir'][0]), float(edge['dir'][1])
        nx, ny = float(edge['normal'][0]), float(edge['normal'][1])
        length = float(edge['length'])
        # Dormers sit inset by 0.55m from the facade plane so they emerge cleanly out of the mansard slope
        dox = ox - 0.55 * nx
        doy = oy - 0.55 * ny
        for uc in (length * 0.30, length * 0.70):
            mesh.dormer_window(
                dox, doy, dx, dy, nx, ny,
                uc=uc,
                z0=z_mansard_base + 0.20,
                width=1.18,
                height=1.42,
                depth=1.05,
                cheek_m='lead',
                frame_m='ivory',
                glass_m='pane',
                roof_m='lead',
            )

    # 5. Glazed roof lantern / skylight on the flat lead roof deck
    cx, cy = float(poly.centroid.x), float(poly.centroid.y)
    # Align roof features with the long axis of the building (Edge 1 direction)
    e1 = edges[1]
    long_ang = atan2(float(e1['dir'][1]), float(e1['dir'][0]))
    # Skylight kerb + glazed top + mullions
    mesh.block('lead', cx, cy, z_mansard_top, 2.20, 1.15, 0.24, ang=long_ang)
    mesh.block('skylight', cx, cy, z_mansard_top + 0.24, 2.00, 0.96, 0.14, ang=long_ang)
    mesh.block('ivory', cx, cy, z_mansard_top + 0.38, 2.06, 0.06, 0.05, ang=long_ang)

    # 6. Authentic London terrace brick chimney stacks with terracotta pots along party walls
    # North party wall (Edge 3) main stack (3 terracotta pots)
    e3 = edges[3]
    p3_0, p3_1 = e3['p0'], e3['p1']
    # Place 35% along from east end (or 65% from front), inset 0.45m inside north party wall
    t_n = 0.48
    n_x = p3_0[0] + (p3_1[0] - p3_0[0]) * t_n - 0.48 * e3['normal'][0]
    n_y = p3_0[1] + (p3_1[1] - p3_0[1]) * t_n - 0.48 * e3['normal'][1]
    n_ang = atan2(float(e3['dir'][1]), float(e3['dir'][0]))
    mesh.chimney_stack(
        n_x, n_y, z_mansard_base + 0.2,
        l=1.95, w=0.72, h=2.75, ang=n_ang,
        body_m='brick', cap_m='stone_warm', pot_m='terracotta', n_pots=3,
    )

    # South party wall (Edge 1) secondary stack (2 terracotta pots)
    p1_0, p1_1 = e1['p0'], e1['p1']
    t_s = 0.62
    s_x = p1_0[0] + (p1_1[0] - p1_0[0]) * t_s - 0.48 * e1['normal'][0]
    s_y = p1_0[1] + (p1_1[1] - p1_0[1]) * t_s - 0.48 * e1['normal'][1]
    s_ang = atan2(float(e1['dir'][1]), float(e1['dir'][0]))
    mesh.chimney_stack(
        s_x, s_y, z_mansard_base + 0.2,
        l=1.45, w=0.68, h=2.45, ang=s_ang,
        body_m='brick', cap_m='stone_warm', pot_m='terracotta', n_pots=2,
    )

    return mesh.to_payload()
