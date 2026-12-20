"""Refined 3D architectural model for Building #46 (OSM ID: 244884783).

Real-world building:
  22 Devereux Court (Sykes & Son Limited), Temple / Strand, London WC2R 3JJ / 3JF.
  Long-time historic premises of Sykes & Son Limited (founded 1759, London's oldest
  independent building contractor), adjoining the rear of 42 Essex Street (No. 42)
  and immediately east of The Edgar Wallace (40 Essex Street).
  Late-17th / Georgian 4-storey brick townhouse & heritage office chambers with
  1-storey dormered dark-slate mansard attic:
  - South frontage (Devereux Court): Dark granite base plinth grounded cleanly to
    z_ground_min - 1.5 m, banded warm Portland stone ground floor, recessed 6-panel
    Georgian timber entrance doorway with fluted pilasters, console-bracketed hood,
    glazed fanlight and brass company plaque, tall multi-pane ground-floor office
    window behind wrought-iron area railings; 3 upper storeys in London brick with
    2 symmetrical bays of deeply recessed 6-over-6 timber sash windows, gauged
    red-brick flat-arch lintels, Portland stone keystones & bracketed sills,
    first-floor wrought-iron Juliet balconettes, stone string courses, dentilled
    classical cornice, and stone-coped brick parapet.
  - North rear elevation (courtyard/lightwell): London stock brick with rear yard
    door, 2-bay recessed sash windows, cast-iron rainwater downpipe & hopper, and
    stone-coped parapet.
  - Party walls (West, East, and NW return abutting 42 Essex Street): Clean flush
    London stock brick walls with firebreak parapet upstands and stone coping.
  - Roofscape: Steep dark-slate mansard roof with flat lead deck, lead-cheeked
    dormers (2 front, 1 rear), central glazed stairwell skylight lantern, and
    party-wall brick chimney stacks with terracotta pots calibrated to LiDAR.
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
    thickness: float = 0.30,
) -> None:
    """Build a masonry facade panel (d = -thickness..0) with true 3D cutouts for openings."""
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
    glass_m: str = 'pane',
) -> None:
    """Build a recessed Georgian double-hung timber sash window with sill, lintel, and glazing bars."""
    w = u1 - u0
    h = z1 - z0
    if w < 0.40 or h < 0.50:
        return

    recess = 0.24 if is_front else 0.20
    reveal_m = 'stone_warm' if is_front else 'trim'
    sill_m = 'stone_warm'
    lintel_m = 'brick_red' if is_front else 'brick'
    frame_m = 'ivory'

    # 1. Masonry/painted reveal lining around opening
    jt = 0.055
    mesh.box_local(reveal_m, ox, oy, dx, dy, nx, ny, u0, u0 + jt, -recess, 0.015, z0, z1)
    mesh.box_local(reveal_m, ox, oy, dx, dy, nx, ny, u1 - jt, u1, -recess, 0.015, z0, z1)
    mesh.box_local(reveal_m, ox, oy, dx, dy, nx, ny, u0, u1, -recess, 0.015, z1 - jt, z1)
    mesh.box_local(reveal_m, ox, oy, dx, dy, nx, ny, u0, u1, -recess, 0.015, z0, z0 + jt)

    # 2. Recessed glass planes (upper sash slightly proud of lower sash)
    z_mid = z0 + h * 0.50
    g_bot = -recess + 0.035
    g_top = -recess + 0.070
    mesh.box_local(glass_m, ox, oy, dx, dy, nx, ny, u0 + jt, u1 - jt, g_bot - 0.02, g_bot, z0 + jt, z_mid + 0.02)
    mesh.box_local(glass_m, ox, oy, dx, dy, nx, ny, u0 + jt, u1 - jt, g_top - 0.02, g_top, z_mid - 0.02, z1 - jt)

    # 3. Outer timber sash box frame
    ft = 0.052
    fd0, fd1 = g_top - 0.01, g_top + 0.05
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, u0 + jt, u0 + jt + ft, fd0, fd1, z0 + jt, z1 - jt)
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, u1 - jt - ft, u1 - jt, fd0, fd1, z0 + jt, z1 - jt)
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, u0 + jt, u1 - jt, fd0, fd1, z0 + jt, z0 + jt + ft)
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, u0 + jt, u1 - jt, fd0, fd1, z1 - jt - ft, z1 - jt)

    # Central meeting rail
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, u0 + jt, u1 - jt, g_bot, fd1 + 0.01, z_mid - 0.030, z_mid + 0.030)

    # Georgian glazing bars
    u_in0, u_in1 = u0 + jt + ft, u1 - jt - ft
    z_in0, z_in1 = z0 + jt + ft, z1 - jt - ft
    bar_w = 0.015
    for i in range(1, panes_x):
        um = u_in0 + (u_in1 - u_in0) * i / panes_x
        mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, um - bar_w, um + bar_w, g_top, g_top + 0.028, z_mid + 0.028, z_in1)
        mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, um - bar_w, um + bar_w, g_bot, g_bot + 0.028, z_in0, z_mid - 0.028)
    for j in range(1, panes_y_top):
        zm = z_mid + 0.028 + (z_in1 - (z_mid + 0.028)) * j / panes_y_top
        mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, u_in0, u_in1, g_top, g_top + 0.028, zm - bar_w, zm + bar_w)
    for j in range(1, panes_y_bot):
        zm = z_in0 + ((z_mid - 0.028) - z_in0) * j / panes_y_bot
        mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, u_in0, u_in1, g_bot, g_bot + 0.028, zm - bar_w, zm + bar_w)

    # 4. Projecting stone sill + corbel brackets on front elevation
    sill_proj = 0.14 if is_front else 0.10
    mesh.box_local(sill_m, ox, oy, dx, dy, nx, ny, u0 - 0.09, u1 + 0.09, -0.04, sill_proj, z0 - 0.13, z0 + 0.015)
    if is_front:
        mesh.box_local(sill_m, ox, oy, dx, dy, nx, ny, u0 - 0.07, u0 + 0.06, -0.02, sill_proj * 0.72, z0 - 0.22, z0 - 0.13)
        mesh.box_local(sill_m, ox, oy, dx, dy, nx, ny, u1 - 0.06, u1 + 0.07, -0.02, sill_proj * 0.72, z0 - 0.22, z0 - 0.13)

    # 5. Gauged flat-arch brick lintel
    lintel_h = 0.26 if is_front else 0.20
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
        mesh.box_local(sill_m, ox, oy, dx, dy, nx, ny, u0 - 0.12, u1 + 0.12, 0.0, 0.26, z0 - 0.14, z0 + 0.01)
        rail_d0, rail_d1 = 0.20, 0.24
        mesh.box_local('iron', ox, oy, dx, dy, nx, ny, u0 - 0.10, u1 + 0.10, rail_d0, rail_d1, z0 + 0.58, z0 + 0.62)
        mesh.box_local('iron', ox, oy, dx, dy, nx, ny, u0 - 0.10, u1 + 0.10, rail_d0, rail_d1, z0 + 0.06, z0 + 0.10)
        mesh.box_local('iron', ox, oy, dx, dy, nx, ny, u0 - 0.10, u0 - 0.06, 0.0, rail_d1, z0 + 0.58, z0 + 0.62)
        mesh.box_local('iron', ox, oy, dx, dy, nx, ny, u1 + 0.06, u1 + 0.10, 0.0, rail_d1, z0 + 0.58, z0 + 0.62)
        nb = max(5, int((u1 - u0) / 0.16))
        for k in range(nb + 1):
            ub = (u0 - 0.06) + (w + 0.12) * k / nb
            mesh.box_local('iron', ox, oy, dx, dy, nx, ny, ub - 0.012, ub + 0.012, rail_d0 + 0.005, rail_d1 - 0.005, z0 + 0.01, z0 + 0.60)


def _add_georgian_front_ground_floor(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    length: float,
    z_base: float, z_ground_ref: float, z_gf_top: float,
) -> None:
    """Build the Georgian townhouse & heritage office ground floor on Devereux Court.

    Left bay: recessed 6-panel timber doorway with stone steps, fluted pilasters,
    console-bracketed classical cornice hood, glazed fanlight, and brass company plaque.
    Right bay: tall multi-pane Georgian office window over a banded Portland stone plinth
    fronted by wrought-iron basement area railings.
    """
    z_plinth_top = z_ground_ref + 0.42
    z_door_bot = z_ground_ref + 0.24
    z_door_top = z_ground_ref + 2.38
    z_fan_top = z_gf_top - 0.52

    du0, du1 = 0.62, 1.92
    wu0, wu1 = 2.68, length - 0.68
    wz0, wz1 = z_ground_ref + 0.88, z_gf_top - 0.56

    # 1. Dark granite plinth grounded cleanly to z_base (z_ground_min - 1.5 m)
    mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, 0.0, length, -0.30, 0.07, z_base, z_plinth_top)

    # 2. Ground-floor masonry wall with true 3D cutouts for doorway & office window
    _add_wall_with_openings(
        mesh, ox, oy, dx, dy, nx, ny, length,
        z_plinth_top, z_gf_top,
        [(du0, du1, z_door_bot, z_fan_top), (wu0, wu1, wz0, wz1)],
        wall_m='brick', thickness=0.30,
    )

    # 3. Subtle horizontal rusticated Portland stone ashlar banding across ground-floor piers
    course_h = 0.36
    z = z_plinth_top + 0.03
    while z < z_gf_top - 0.18:
        zt = min(z + course_h - 0.045, z_gf_top - 0.08)
        # Left pier
        mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, 0.0, du0 - 0.04, -0.02, 0.04, z, zt)
        # Center pier
        mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, du1 + 0.04, wu0 - 0.04, -0.02, 0.04, z, zt)
        # Right pier
        mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, wu1 + 0.04, length, -0.02, 0.04, z, zt)
        # Spandrel below window
        if zt <= wz0 - 0.14:
            mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, wu0 - 0.04, wu1 + 0.04, -0.02, 0.04, z, zt)
        z += course_h

    # 4. Classical Georgian recessed entrance doorway (left bay)
    d_rec = -0.36
    # Two projecting Portland stone entrance steps grounded to z_base
    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, du0 - 0.16, du1 + 0.16, d_rec, 0.34, z_base, z_ground_ref + 0.12)
    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, du0 - 0.12, du1 + 0.12, d_rec, 0.18, z_ground_ref + 0.12, z_door_bot)

    # Recessed doorway reveal cheeks & head soffit
    mesh.box_local('ivory', ox, oy, dx, dy, nx, ny, du0, du0 + 0.06, d_rec, 0.03, z_door_bot, z_fan_top)
    mesh.box_local('ivory', ox, oy, dx, dy, nx, ny, du1 - 0.06, du1, d_rec, 0.03, z_door_bot, z_fan_top)
    mesh.box_local('ivory', ox, oy, dx, dy, nx, ny, du0, du1, d_rec, 0.03, z_fan_top - 0.06, z_fan_top)

    # 6-panel dark timber entrance door
    mesh.box_local('timber_dark', ox, oy, dx, dy, nx, ny, du0 + 0.06, du1 - 0.06, d_rec - 0.06, d_rec + 0.02, z_door_bot, z_door_top)
    dw = (du1 - du0) - 0.12
    for col in range(2):
        pu0 = du0 + 0.13 + col * (dw * 0.46)
        pu1 = pu0 + dw * 0.38
        for pz0, pz1 in (
            (z_door_bot + 0.16, z_door_bot + 0.64),
            (z_door_bot + 0.76, z_door_bot + 1.38),
            (z_door_bot + 1.50, z_door_top - 0.12),
        ):
            mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, pu0, pu1, d_rec + 0.01, d_rec + 0.045, pz0, pz1)

    # Brass kickplate, letterbox & knob
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, du0 + 0.09, du1 - 0.09, d_rec + 0.02, d_rec + 0.04, z_door_bot + 0.02, z_door_bot + 0.13)
    um_d = 0.5 * (du0 + du1)
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, um_d - 0.11, um_d + 0.11, d_rec + 0.02, d_rec + 0.055, z_door_bot + 0.96, z_door_bot + 1.03)
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, du1 - 0.22, du1 - 0.15, d_rec + 0.02, d_rec + 0.085, z_door_bot + 1.02, z_door_bot + 1.12)

    # Transom bar & glazed Georgian fanlight with radial/vertical astragals
    mesh.box_local('ivory', ox, oy, dx, dy, nx, ny, du0 + 0.04, du1 - 0.04, d_rec, d_rec + 0.07, z_door_top, z_door_top + 0.08)
    mesh.box_local('window_warm', ox, oy, dx, dy, nx, ny, du0 + 0.07, du1 - 0.07, d_rec - 0.02, d_rec + 0.02, z_door_top + 0.08, z_fan_top - 0.06)
    for frac in (0.28, 0.50, 0.72):
        um = du0 + 0.07 + (du1 - du0 - 0.14) * frac
        mesh.box_local('ivory', ox, oy, dx, dy, nx, ny, um - 0.014, um + 0.014, d_rec + 0.01, d_rec + 0.045, z_door_top + 0.08, z_fan_top - 0.06)
    z_fan_mid = 0.5 * (z_door_top + 0.08 + z_fan_top - 0.06)
    mesh.box_local('ivory', ox, oy, dx, dy, nx, ny, du0 + 0.07, du1 - 0.07, d_rec + 0.01, d_rec + 0.045, z_fan_mid - 0.014, z_fan_mid + 0.014)

    # Flanking classical pilasters, carved console brackets & projecting doorcase cornice hood
    for uc_p in (du0 - 0.13, du1 + 0.13):
        mesh.pilaster(
            ox, oy, dx, dy, nx, ny,
            uc=uc_p, z0=z_door_bot, z1=z_fan_top + 0.08,
            width=0.22, proj=0.14, m='stone_warm', base_h=0.28, cap_h=0.22,
        )
        # Carved console bracket supporting projecting door hood
        mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, uc_p - 0.09, uc_p + 0.09, 0.10, 0.34, z_fan_top - 0.16, z_fan_top + 0.10)

    # Brass heritage company plaque ("Sykes & Son Ltd") mounted beside entrance
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, du1 + 0.30, du1 + 0.56, 0.035, 0.07, z_ground_ref + 1.32, z_ground_ref + 1.72)

    # Projecting classical cornice hood with stepped pediment crest & lead flashing
    mesh.cornice_band(
        ox, oy, dx, dy, nx, ny,
        du0 - 0.28, du1 + 0.28, z_fan_top + 0.08,
        m='stone_warm', height=0.24, proj=0.40, steps=3, dentils=False,
    )
    mesh.box_local('lead', ox, oy, dx, dy, nx, ny, du0 - 0.32, du1 + 0.32, 0.0, 0.42, z_fan_top + 0.32, z_fan_top + 0.36)

    # 5. Ground-floor Georgian office window (right bay) with warm interior glow
    _add_georgian_sash_window(
        mesh, ox, oy, dx, dy, nx, ny,
        wu0, wu1, wz0, wz1,
        is_front=True, with_balconette=False, with_keystone=True,
        panes_x=3, panes_y_top=2, panes_y_bot=2,
        glass_m='window_warm',
    )

    # Black wrought-iron Georgian area railings protecting the right window bay
    ru0, ru1 = wu0 - 0.20, wu1 + 0.20
    r_d0, r_d1 = 0.28, 0.33
    z_rail_top = z_ground_ref + 1.05
    # Low stone kerb under railings
    mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, ru0 - 0.04, ru1 + 0.04, 0.06, 0.38, z_base, z_ground_ref + 0.16)
    # Top and bottom horizontal rails + side returns
    mesh.box_local('iron', ox, oy, dx, dy, nx, ny, ru0, ru1, r_d0, r_d1, z_rail_top - 0.04, z_rail_top)
    mesh.box_local('iron', ox, oy, dx, dy, nx, ny, ru0, ru1, r_d0, r_d1, z_ground_ref + 0.24, z_ground_ref + 0.28)
    mesh.box_local('iron', ox, oy, dx, dy, nx, ny, ru0, ru0 + 0.04, 0.04, r_d1, z_rail_top - 0.04, z_rail_top)
    mesh.box_local('iron', ox, oy, dx, dy, nx, ny, ru1 - 0.04, ru1, 0.04, r_d1, z_rail_top - 0.04, z_rail_top)
    # Vertical iron spearhead railings
    n_bars = max(8, int((ru1 - ru0) / 0.16))
    for k in range(n_bars + 1):
        ub = ru0 + (ru1 - ru0) * k / n_bars
        mesh.box_local('iron', ox, oy, dx, dy, nx, ny, ub - 0.012, ub + 0.012, r_d0 + 0.008, r_d1 - 0.008, z_ground_ref + 0.16, z_rail_top + 0.08)


def _add_rear_ground_floor(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    length: float,
    z_base: float, z_ground_ref: float, z_gf_top: float,
) -> None:
    """Build the rear courtyard ground floor (3.56 m wide) with stone plinth, service door, and window."""
    mesh.box_local('stone_dark', ox, oy, dx, dy, nx, ny, 0.0, length, -0.30, 0.05, z_base, z_ground_ref + 0.34)

    door_u0, door_u1 = 0.42, 1.34
    door_z0, door_z1 = z_ground_ref + 0.06, z_ground_ref + 2.22
    win_u0, win_u1 = 1.92, length - 0.44
    win_z0, win_z1 = z_ground_ref + 0.82, z_gf_top - 0.56

    _add_wall_with_openings(
        mesh, ox, oy, dx, dy, nx, ny, length,
        z_ground_ref + 0.34, z_gf_top,
        [(door_u0, door_u1, door_z0, door_z1), (win_u0, win_u1, win_z0, win_z1)],
        wall_m='stock', thickness=0.30,
    )

    # Rear recessed timber service door
    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, door_u0 - 0.06, door_u1 + 0.06, -0.24, 0.06, z_base, door_z0 + 0.06)
    mesh.box_local('timber_dark', ox, oy, dx, dy, nx, ny, door_u0 + 0.04, door_u1 - 0.04, -0.22, -0.14, door_z0, door_z1 - 0.04)
    mesh.box_local('ivory', ox, oy, dx, dy, nx, ny, door_u0, door_u0 + 0.05, -0.22, 0.02, door_z0, door_z1)
    mesh.box_local('ivory', ox, oy, dx, dy, nx, ny, door_u1 - 0.05, door_u1, -0.22, 0.02, door_z0, door_z1)
    mesh.box_local('brick', ox, oy, dx, dy, nx, ny, door_u0 - 0.08, door_u1 + 0.08, -0.02, 0.04, door_z1, door_z1 + 0.20)

    # Rear ground office window
    _add_georgian_sash_window(
        mesh, ox, oy, dx, dy, nx, ny,
        win_u0, win_u1, win_z0, win_z1,
        is_front=False, with_balconette=False, with_keystone=False,
        panes_x=3, panes_y_top=2, panes_y_bot=2,
    )


def build_refined(spec: dict) -> list:
    """Build the refined architectural mesh payload for 22 Devereux Court / Sykes & Son Limited (OSM 244884783)."""
    mesh = ArchMesh(spec['label'])

    poly_data = spec['polygons'][0]
    poly = sh.orient_polygons(Polygon(poly_data['exterior'], poly_data.get('interiors', [])))
    edges = poly_data['edges']

    # Foundation extends down to z_ground_min - 1.5 m (7.22 m)
    z_base = float(spec['z_ground_min']) - 1.50

    # Identify front (Devereux Court, Edge 1) and rear courtyard (Edge 3) ground references
    front_edge = min(
        (e for e in edges if not e.get('is_party_wall', False)),
        key=lambda e: float(e.get('street_dist', 99.0)),
    )
    rear_edges = [e for e in edges if not e.get('is_party_wall', False) and e is not front_edge]
    z_g_front = min(float(front_edge['z_ground_0']), float(front_edge['z_ground_1']))
    z_g_rear = (
        min(float(rear_edges[0]['z_ground_0']), float(rear_edges[0]['z_ground_1']))
        if rear_edges else float(spec['z_ground_avg'])
    )

    # Georgian 4-storey diminishing floor heights + 1-storey mansard attic
    # Calibrated to LiDAR: lidar_p50=23.38, lidar_p75=23.50, lidar_p95=23.80, z_current_max=23.79
    z_gf_top = 12.40       # ~3.68 m ground floor
    z_f1_top = 15.65       # 3.25 m 1st floor (piano nobile)
    z_f2_top = 18.60       # 2.95 m 2nd floor
    z_eave = 21.30         # 2.70 m 3rd floor -> cornice eave
    z_parapet_top = 22.12  # brick parapet + stone coping
    z_mansard_base = 21.52 # mansard springing inside parapet
    z_mansard_top = 23.50  # flat lead roof deck (matches lidar_p75 = 23.50)

    # 1. Watertight dark inner structural core inset 0.30 m (eliminates light leaks at recessed windows)
    inner_core = poly.buffer(-0.30, join_style=2)
    if not inner_core.is_empty and inner_core.area > 1.0:
        mesh.extrude_polygon_walls('brick_dark', inner_core, z_base, z_mansard_base)
        mesh.cap_polygon('felt', inner_core, z_mansard_base)

    # 2. Perimeter elevations: front (Devereux Court), rear (courtyard), and clean party walls
    for edge in edges:
        ox, oy = float(edge['p0'][0]), float(edge['p0'][1])
        dx, dy = float(edge['dir'][0]), float(edge['dir'][1])
        nx, ny = float(edge['normal'][0]), float(edge['normal'][1])
        length = float(edge['length'])
        is_party = bool(edge.get('is_party_wall', False))

        if is_party:
            # Flush London stock brick party wall with firebreak parapet upstand & stone coping
            mesh.box_local('stock', ox, oy, dx, dy, nx, ny, 0.0, length, -0.32, 0.0, z_base, z_eave)
            mesh.box_local('stock', ox, oy, dx, dy, nx, ny, 0.0, length, -0.32, 0.0, z_eave, z_parapet_top + 0.14)
            mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, 0.0, length, -0.34, 0.01, z_parapet_top + 0.14, z_parapet_top + 0.24)
            continue

        if edge is front_edge:
            # --- FRONT FACADE (DEVEREUX COURT) ---
            _add_georgian_front_ground_floor(mesh, ox, oy, dx, dy, nx, ny, length, z_base, z_g_front, z_gf_top)

            # Upper 3 storeys: 2 symmetrical Georgian window bays
            bay_w = 1.24
            bay_centers = [length * 0.29, length * 0.71]
            floor_specs = [
                # (z0, z1, with_balconette, with_keystone, panes_y_top, panes_y_bot)
                (z_gf_top + 0.54, z_f1_top - 0.52, True, True, 2, 2),   # 1st floor piano nobile
                (z_f1_top + 0.54, z_f2_top - 0.50, False, True, 2, 2),  # 2nd floor
                (z_f2_top + 0.52, z_eave - 0.52, False, False, 1, 2),   # 3rd floor attic-scale sash
            ]
            openings = [
                (uc - bay_w * 0.5, uc + bay_w * 0.5, z0, z1)
                for z0, z1, _, _, _, _ in floor_specs
                for uc in bay_centers
            ]

            _add_wall_with_openings(
                mesh, ox, oy, dx, dy, nx, ny, length,
                z_gf_top, z_eave, openings, wall_m='brick', thickness=0.30,
            )

            # Rubbed red-brick vertical edge dressings framing the Georgian terrace facade
            mesh.box_local('brick_red', ox, oy, dx, dy, nx, ny, 0.0, 0.22, -0.02, 0.035, z_gf_top, z_eave)
            mesh.box_local('brick_red', ox, oy, dx, dy, nx, ny, length - 0.22, length, -0.02, 0.035, z_gf_top, z_eave)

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

            # Horizontal Portland stone platbands / string courses
            mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, -0.04, length + 0.04, -0.02, 0.13, z_gf_top - 0.04, z_gf_top + 0.16)
            mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, -0.03, length + 0.03, -0.02, 0.08, z_f1_top - 0.06, z_f1_top + 0.08)

            # Cast-iron rainwater downpipe and hopper head near right party boundary
            pipe_u = length - 0.15
            mesh.box_local('iron', ox, oy, dx, dy, nx, ny, pipe_u - 0.04, pipe_u + 0.04, 0.0, 0.10, z_g_front + 0.20, z_eave - 0.20)
            mesh.box_local('iron', ox, oy, dx, dy, nx, ny, pipe_u - 0.13, pipe_u + 0.13, 0.0, 0.20, z_eave - 0.36, z_eave - 0.10)

            # Stepped dentilled classical stone main cornice
            mesh.cornice_band(
                ox, oy, dx, dy, nx, ny,
                0.0, length, z_eave - 0.22,
                m='stone_warm', height=0.40, proj=0.34, steps=3, dentils=True,
            )

            # Brick parapet with projecting Portland stone coping
            mesh.box_local('brick', ox, oy, dx, dy, nx, ny, 0.0, length, -0.32, 0.02, z_eave + 0.18, z_parapet_top - 0.12)
            mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, -0.04, length + 0.04, -0.36, 0.08, z_parapet_top - 0.12, z_parapet_top)

        else:
            # --- REAR COURTYARD ELEVATION ---
            _add_rear_ground_floor(mesh, ox, oy, dx, dy, nx, ny, length, z_base, z_g_rear, z_gf_top)

            bay_w = min(1.02, length * 0.28)
            bay_centers = [length * 0.28, length * 0.72]
            rear_floors = [
                (z_gf_top + 0.54, z_f1_top - 0.56, 2, 2),
                (z_f1_top + 0.54, z_f2_top - 0.52, 2, 2),
                (z_f2_top + 0.52, z_eave - 0.56, 1, 2),
            ]
            openings_r = [
                (uc - bay_w * 0.5, uc + bay_w * 0.5, z0, z1)
                for z0, z1, _, _ in rear_floors
                for uc in bay_centers
            ]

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
                        panes_x=2,
                        panes_y_top=py_top,
                        panes_y_bot=py_bot,
                    )

            # Rear cast-iron rainwater downpipe and hopper head
            pipe_u = 0.18
            mesh.box_local('iron', ox, oy, dx, dy, nx, ny, pipe_u - 0.04, pipe_u + 0.04, 0.0, 0.10, z_g_rear + 0.20, z_eave - 0.16)
            mesh.box_local('iron', ox, oy, dx, dy, nx, ny, pipe_u - 0.12, pipe_u + 0.12, 0.0, 0.19, z_eave - 0.30, z_eave - 0.06)

            # Simpler rear stepped stone cornice & stock-brick parapet
            mesh.cornice_band(
                ox, oy, dx, dy, nx, ny,
                0.0, length, z_eave - 0.16,
                m='stone_warm', height=0.28, proj=0.20, steps=2, dentils=False,
            )
            mesh.box_local('stock', ox, oy, dx, dy, nx, ny, 0.0, length, -0.32, 0.0, z_eave + 0.12, z_parapet_top - 0.14)
            mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, -0.02, length + 0.02, -0.35, 0.05, z_parapet_top - 0.14, z_parapet_top - 0.02)

    # 3. Steep Dark-Slate Mansard Attic Roof (inset inside parapet perimeter)
    roof_base_poly = poly.buffer(-0.28, join_style=2)
    mesh.mansard_roof(
        roof_base_poly,
        z_eave=z_mansard_base,
        z_top=z_mansard_top,
        inset=1.12,
        slope_m='slate_dark',
        cap_m='lead',
        parapet_m='stone_warm',
        parapet_h=0.0,
    )

    # 4. Lead-cheeked mansard dormer windows (2 on front Devereux Court slope, 1 on rear courtyard slope)
    for edge in edges:
        if edge.get('is_party_wall', False):
            continue
        ox, oy = float(edge['p0'][0]), float(edge['p0'][1])
        dx, dy = float(edge['dir'][0]), float(edge['dir'][1])
        nx, ny = float(edge['normal'][0]), float(edge['normal'][1])
        length = float(edge['length'])
        dox = ox - 0.54 * nx
        doy = oy - 0.54 * ny
        if edge is front_edge:
            dormer_us = (length * 0.29, length * 0.71)
            d_w = 1.16
        else:
            dormer_us = (length * 0.50,)
            d_w = 1.10
        for uc in dormer_us:
            mesh.dormer_window(
                dox, doy, dx, dy, nx, ny,
                uc=uc,
                z0=z_mansard_base + 0.22,
                width=d_w,
                height=1.34,
                depth=1.02,
                cheek_m='lead',
                frame_m='ivory',
                glass_m='pane',
                roof_m='lead',
            )

    # 5. Glazed stairwell skylight lantern on flat lead roof deck (top ~ 23.79 m)
    cx, cy = float(poly.centroid.x), float(poly.centroid.y)
    # Align with long N-S party wall axis (Edge 0)
    e0 = edges[0]
    long_ang = atan2(float(e0['dir'][1]), float(e0['dir'][0]))
    mesh.block('lead', cx, cy, z_mansard_top, 2.15, 1.12, 0.16, ang=long_ang)
    mesh.block('skylight', cx, cy, z_mansard_top + 0.16, 1.96, 0.94, 0.10, ang=long_ang)
    mesh.block('ivory', cx, cy, z_mansard_top + 0.26, 2.02, 0.05, 0.03, ang=long_ang)

    # 6. Georgian London brick chimney stacks with terracotta pots along West & East party walls
    # Calibrated so pot tops sit cleanly near LiDAR p95 / z_current_max (~23.80-23.95 m)
    west_edge = edges[0]
    e_west_p0, e_west_p1 = west_edge['p0'], west_edge['p1']
    t_w = 0.44
    wx = e_west_p0[0] + (e_west_p1[0] - e_west_p0[0]) * t_w - 0.48 * west_edge['normal'][0]
    wy = e_west_p0[1] + (e_west_p1[1] - e_west_p0[1]) * t_w - 0.48 * west_edge['normal'][1]
    w_ang = atan2(float(west_edge['dir'][1]), float(west_edge['dir'][0]))
    mesh.chimney_stack(
        wx, wy, z_mansard_base + 0.18,
        l=1.85, w=0.70, h=1.52, ang=w_ang,
        body_m='brick', cap_m='stone_warm', pot_m='terracotta', n_pots=3,
    )

    east_edge = edges[2]
    e_east_p0, e_east_p1 = east_edge['p0'], east_edge['p1']
    t_e = 0.58
    ex = e_east_p0[0] + (e_east_p1[0] - e_east_p0[0]) * t_e - 0.48 * east_edge['normal'][0]
    ey = e_east_p0[1] + (e_east_p1[1] - e_east_p0[1]) * t_e - 0.48 * east_edge['normal'][1]
    e_ang = atan2(float(east_edge['dir'][1]), float(east_edge['dir'][0]))
    mesh.chimney_stack(
        ex, ey, z_mansard_base + 0.18,
        l=1.40, w=0.66, h=1.42, ang=e_ang,
        body_m='brick', cap_m='stone_warm', pot_m='terracotta', n_pots=2,
    )

    return mesh.to_payload()
