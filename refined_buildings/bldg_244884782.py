"""Refined 3D architectural model for Building #34: 42 Essex Street (Temple, London WC2R 3JF).

OSM ID: 244884782
Location: East side of Essex Street (between The Edgar Wallace pub at No. 40-41
and 43 Essex Street, backing onto Devereux Court), Temple, London WC2R 3JE / 3JF.
Real-world architecture: Historic 4-storey + dormered mansard attic late-Victorian /
Edwardian Queen Anne Revival terraced brick legal/business office (now housing
the German Business Hub UK and allied offices).
- Ground floor (Essex Street): Dark granite plinth grounding cleanly across the
  sloped street, banded/rusticated warm Portland stone ground-floor frontage,
  classical recessed entrance portico on the north bay with Tuscan pilasters,
  console-bracketed hood, panelled dark timber door, brass kickplate & chambers
  plaque, glazed fanlight, and a tall mullioned ground-floor office window on
  the south bay fronted by black wrought-iron area railings.
- Upper floors (1st to 3rd floors, Essex Street): Deep maroon-red brickwork
  ('brick_dark' matching OSM building:colour=maroon) with warm Portland stone
  dressings, alternating corner quoins, 2-bay symmetrical deeply recessed sash
  windows with mullions/transoms, stone sills, keystones, triangular/cornice
  pediments, wrought-iron Juliet balconies on the 1st-floor piano nobile,
  moulded string courses, dentilled main cornice, brick-and-stone parapet with
  central shaped pediment crest.
- Rear elevation (Devereux Court courtyard): Exposed historic London brick
  elevation with 2-bay recessed sash windows, stone sills and lintels, ground-
  floor courtyard entrance & window, rainwater downpipe, and stone-coped parapet.
- Roofscape: Steep dark slate mansard roof with lead flat cap, paired lead-
  cheeked dormers on both street and courtyard slopes, central glazed stairwell
  skylight lantern, and tall brick chimney stacks with terracotta pots along
  the party walls.
"""
from __future__ import annotations

from math import atan2
import shapely as sh
import shapely.geometry as sg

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
    """Build an outer wall skin from d=-wall_depth..0 with true 3D punched openings."""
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


def _add_rusticated_stone_bands(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float,
    z0: float, z1: float,
    m: str = 'stone_warm',
    course_h: float = 0.34,
    proj: float = 0.045,
) -> None:
    """Horizontal rusticated Portland stone ashlar bands on the ground-floor piers."""
    if u1 - u0 < 0.12:
        return
    z = z0 + 0.04
    while z < z1 - 0.12:
        zt = min(z + course_h - 0.045, z1 - 0.04)
        mesh.box_local(m, ox, oy, dx, dy, nx, ny, u0, u1, -0.02, proj, z, zt)
        z += course_h


def _add_edge_quoins(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u_edge: float,
    at_start: bool,
    z0: float, z1: float,
    m: str = 'stone_warm',
) -> None:
    """Alternating long-and-short stone quoins framing the Essex Street terrace edges."""
    course_h = 0.38
    z = z0
    idx = 0
    while z < z1 - 0.10:
        zt = min(z + course_h - 0.03, z1)
        w = 0.34 if (idx % 2 == 0) else 0.20
        if at_start:
            u0, u1 = u_edge + 0.01, u_edge + 0.01 + w
        else:
            u0, u1 = u_edge - 0.01 - w, u_edge - 0.01
        mesh.box_local(m, ox, oy, dx, dy, nx, ny, u0, u1, -0.02, 0.055, z, zt)
        z += course_h
        idx += 1


def _add_classical_entrance(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float,
    z_step: float, z_head: float,
) -> None:
    """Victorian/Edwardian London chambers entrance doorcase with pilasters, hood, and fanlight."""
    w = u1 - u0
    um = 0.5 * (u0 + u1)
    recess = 0.24
    gd = -recess + 0.04

    # Portland stone entrance steps & threshold
    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u0 - 0.10, u1 + 0.10, -recess, 0.26, z_step - 0.65, z_step)
    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u0 - 0.16, u1 + 0.16, 0.26, 0.48, z_step - 0.65, z_step - 0.16)

    # Recessed stone reveal surround
    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u0, u0 + 0.10, -recess, 0.04, z_step, z_head)
    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u1 - 0.10, u1, -recess, 0.04, z_step, z_head)
    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u0, u1, -recess, 0.04, z_head - 0.12, z_head)

    # Flanking classical Tuscan pilasters + moulded capitals & bases
    pw = 0.22
    mesh.pilaster(ox, oy, dx, dy, nx, ny, u0 - pw * 0.45, z_step, z_head + 0.10, width=pw, proj=0.16, m='stone_warm', base_h=0.32, cap_h=0.26)
    mesh.pilaster(ox, oy, dx, dy, nx, ny, u1 + pw * 0.45, z_step, z_head + 0.10, width=pw, proj=0.16, m='stone_warm', base_h=0.32, cap_h=0.26)

    # Console brackets & projecting classical cornice hood over doorway
    for bu in (u0 - pw * 0.45, u1 + pw * 0.45):
        mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, bu - 0.09, bu + 0.09, 0.0, 0.30, z_head - 0.16, z_head + 0.10)
        mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, bu - 0.07, bu + 0.07, 0.0, 0.20, z_head - 0.34, z_head - 0.16)
    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u0 - pw - 0.06, u1 + pw + 0.06, -0.02, 0.26, z_head + 0.08, z_head + 0.24)
    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u0 - pw - 0.12, u1 + pw + 0.12, -0.02, 0.34, z_head + 0.24, z_head + 0.38)

    # Recessed dark timber panelled office door (z_step .. z_transom)
    iu0, iu1 = u0 + 0.10, u1 - 0.10
    z_transom = z_step + 2.18
    mesh.box_local('timber_dark', ox, oy, dx, dy, nx, ny, iu0, iu1, gd - 0.05, gd + 0.02, z_step, z_transom)
    # Raised lower timber door panels
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, iu0 + 0.14, um - 0.06, gd + 0.01, gd + 0.045, z_step + 0.26, z_step + 0.96)
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, um + 0.06, iu1 - 0.14, gd + 0.01, gd + 0.045, z_step + 0.26, z_step + 0.96)
    # Glazed upper door panels with warm interior light
    mesh.box_local('window_warm', ox, oy, dx, dy, nx, ny, iu0 + 0.14, um - 0.06, gd + 0.01, gd + 0.04, z_step + 1.12, z_transom - 0.16)
    mesh.box_local('window_warm', ox, oy, dx, dy, nx, ny, um + 0.06, iu1 - 0.14, gd + 0.01, gd + 0.04, z_step + 1.12, z_transom - 0.16)
    # Brass kickplate, letterbox & door furniture
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, iu0 + 0.06, iu1 - 0.06, gd + 0.01, gd + 0.04, z_step + 0.02, z_step + 0.18)
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, um - 0.14, um + 0.14, gd + 0.02, gd + 0.055, z_step + 0.98, z_step + 1.05)
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, iu1 - 0.18, iu1 - 0.11, gd + 0.02, gd + 0.075, z_step + 0.96, z_step + 1.14)

    # Transom bar & illuminated fanlight above door
    mesh.box_local('ivory', ox, oy, dx, dy, nx, ny, iu0, iu1, gd - 0.02, gd + 0.08, z_transom - 0.05, z_transom + 0.06)
    mesh.box_local('window_warm', ox, oy, dx, dy, nx, ny, iu0 + 0.04, iu1 - 0.04, gd - 0.02, gd + 0.03, z_transom + 0.06, z_head - 0.12)
    # Glazing bars in fanlight
    for frac in (0.28, 0.50, 0.72):
        ub = iu0 + (iu1 - iu0) * frac
        mesh.box_local('ivory', ox, oy, dx, dy, nx, ny, ub - 0.018, ub + 0.018, gd + 0.01, gd + 0.055, z_transom + 0.06, z_head - 0.12)

    # Classic London brass/bronze chambers name plaque beside the entrance
    px0 = u1 + pw + 0.06
    px1 = px0 + 0.24
    mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, px0, px1, 0.03, 0.07, z_step + 1.15, z_step + 1.72)
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, px0 + 0.025, px1 - 0.025, 0.06, 0.08, z_step + 1.18, z_step + 1.69)


def _add_area_railing(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float,
    z_ground: float,
) -> None:
    """Traditional black wrought-iron London street area railing fronting the ground-floor window."""
    if u1 - u0 < 0.6:
        return
    d_rail = 0.44
    z_kerb = z_ground + 0.16
    z_top = z_ground + 1.12
    # Low stone coping kerb
    mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, u0 - 0.04, u1 + 0.04, 0.34, d_rail + 0.08, z_ground - 0.50, z_kerb)
    # Top and bottom horizontal iron rails
    mesh.box_local('iron', ox, oy, dx, dy, nx, ny, u0, u1, d_rail - 0.025, d_rail + 0.025, z_top - 0.04, z_top)
    mesh.box_local('iron', ox, oy, dx, dy, nx, ny, u0, u1, d_rail - 0.02, d_rail + 0.02, z_kerb + 0.10, z_kerb + 0.14)
    # End return bars tying back to facade wall
    mesh.box_local('iron', ox, oy, dx, dy, nx, ny, u0 - 0.02, u0 + 0.02, 0.0, d_rail, z_top - 0.04, z_top)
    mesh.box_local('iron', ox, oy, dx, dy, nx, ny, u1 - 0.02, u1 + 0.02, 0.0, d_rail, z_top - 0.04, z_top)
    # Corner newel posts with finials
    for up in (u0, u1):
        mesh.box_local('iron', ox, oy, dx, dy, nx, ny, up - 0.032, up + 0.032, d_rail - 0.032, d_rail + 0.032, z_kerb, z_top + 0.12)
    # Vertical railing pickets
    n_bars = max(6, int((u1 - u0) / 0.17))
    for k in range(1, n_bars):
        ub = u0 + (u1 - u0) * k / n_bars
        mesh.box_local('iron', ox, oy, dx, dy, nx, ny, ub - 0.012, ub + 0.012, d_rail - 0.012, d_rail + 0.012, z_kerb, z_top + 0.06)


def _add_parapet_pediment(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    uc: float,
    z_base: float,
    width: float = 2.25,
    height: float = 0.82,
    brick_m: str = 'brick_dark',
    stone_m: str = 'stone_warm',
) -> None:
    """Shaped Queen Anne / Edwardian classical parapet pediment crest over the Essex Street front."""
    n_steps = 4
    step_h = height / n_steps
    for k in range(n_steps):
        frac = 1.0 - (k / n_steps) * 0.72
        hw = 0.5 * width * frac
        zb = z_base + k * step_h
        zt = zb + step_h
        mesh.box_local(brick_m, ox, oy, dx, dy, nx, ny, uc - hw, uc + hw, -0.32, 0.04, zb, zt)
        mesh.box_local(stone_m, ox, oy, dx, dy, nx, ny, uc - hw - 0.06, uc + hw + 0.06, -0.36, 0.12, zt - 0.07, zt + 0.04)
    # Central stone cartouche / finial
    mesh.box_local(stone_m, ox, oy, dx, dy, nx, ny, uc - 0.24, uc + 0.24, -0.02, 0.11, z_base + 0.12, z_base + height - 0.12)
    mesh.box_local(stone_m, ox, oy, dx, dy, nx, ny, uc - 0.12, uc + 0.12, -0.22, 0.08, z_base + height, z_base + height + 0.28)


def build_refined(spec: dict) -> list:
    mesh = ArchMesh(spec['label'])

    poly_data = spec['polygons'][0]
    ext_pts = [(float(p[0]), float(p[1])) for p in poly_data['exterior']]
    poly = sh.orient_polygons(sg.Polygon(ext_pts))
    edges = poly_data['edges']

    z_g_min = float(spec['z_ground_min'])
    z_base = z_g_min - 0.60
    z_target = float(spec.get('lidar_p75') or spec.get('z_current_max') or 23.96)

    # Elevation milestones (4 full storeys + dormered mansard attic matching lidar_p75 ~ 23.96m)
    z_plinth_top = z_g_min + 0.85            # ~9.78m (dark granite plinth)
    z_gf_top = z_g_min + 3.85                # ~12.78m (ground floor entablature)
    z_f1_top = z_gf_top + 3.25               # ~16.03m (1st floor piano nobile)
    z_f2_top = z_f1_top + 2.95               # ~18.98m (2nd floor)
    z_eave = z_f2_top + 2.65                 # ~21.63m (3rd floor / main eave cornice)
    z_parapet_top = z_eave + 0.78            # ~22.41m (parapet coping)
    z_mansard_top = min(z_target - 0.06, z_eave + 2.35)  # ~23.90m (mansard lead deck)

    wall_depth = 0.24

    # 1. Inner watertight structural core (inset by wall_depth so street/courtyard windows recess cleanly)
    inner_core = poly.buffer(-wall_depth, join_style=2)
    if inner_core.is_empty:
        inner_core = poly
    mesh.extrude_polygon_walls('brick_dark', inner_core, z_base, z_eave + 0.12)
    mesh.cap_polygon('brick_dark', inner_core, z_eave + 0.12)

    # Continuous dark granite plinth base ring along exact footprint (prevents floating on sloped ground)
    plinth_ring = poly.difference(inner_core)
    if not plinth_ring.is_empty:
        mesh.extrude_polygon_walls('granite_dark', plinth_ring, z_base, z_plinth_top)
        mesh.cap_polygon('granite_dark', plinth_ring, z_plinth_top)

    # 2. Facade articulation by edge role
    for idx, edge in enumerate(edges):
        ox, oy = float(edge['p0'][0]), float(edge['p0'][1])
        dx, dy = float(edge['dir'][0]), float(edge['dir'][1])
        nx, ny = float(edge['normal'][0]), float(edge['normal'][1])
        L = float(edge['length'])
        is_party = bool(edge['is_party_wall'])
        street = str(edge.get('nearest_street') or '')
        zg0 = float(edge['z_ground_0'])
        zg1 = float(edge['z_ground_1'])
        zg_avg = 0.5 * (zg0 + zg1)

        if is_party:
            # Clean masonry party wall flush at d=0 up to parapet coping (zero windows or protruding cornices)
            mesh.box_local('brick_dark', ox, oy, dx, dy, nx, ny, 0.0, L, -wall_depth - 0.02, 0.0, z_plinth_top, z_parapet_top)
            mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, 0.0, L, -0.34, 0.0, z_parapet_top, z_parapet_top + 0.12)
            continue

        is_front = ('Essex Street' in street) and (float(edge.get('street_dist', 99.0)) < 8.0)

        if is_front:
            # --- FRONT ELEVATION (Essex Street, L ~ 4.755m) ---
            # Dark granite plinth with stepped stone base moulding
            mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, -0.01, L + 0.01, -0.04, 0.06, z_base, z_plinth_top)
            mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, -0.01, L + 0.01, -0.02, 0.09, z_plinth_top - 0.12, z_plinth_top + 0.05)

            # Ground floor: rusticated Portland stone frontage with entrance door (north bay) & office window (south bay)
            door_u0, door_u1 = 0.44, 1.72
            win_u0, win_u1 = 2.38, 4.26
            gf_win_z0 = z_plinth_top + 0.24
            gf_win_z1 = z_gf_top - 0.58
            gf_door_z0 = zg0 + 0.12
            gf_door_z1 = z_gf_top - 0.52

            gf_openings = [
                (door_u0, door_u1, z_plinth_top, gf_door_z1),
                (win_u0, win_u1, gf_win_z0, gf_win_z1),
            ]
            _add_punched_wall_band(mesh, ox, oy, dx, dy, nx, ny, L, z_plinth_top, z_gf_top - 0.30, gf_openings, 'stone_warm', wall_depth)

            # Horizontal rustication channels across the ground-floor stone piers
            _add_rusticated_stone_bands(mesh, ox, oy, dx, dy, nx, ny, 0.02, door_u0 - 0.10, z_plinth_top, z_gf_top - 0.34)
            _add_rusticated_stone_bands(mesh, ox, oy, dx, dy, nx, ny, door_u1 + 0.16, win_u0 - 0.06, z_plinth_top, z_gf_top - 0.34)
            _add_rusticated_stone_bands(mesh, ox, oy, dx, dy, nx, ny, win_u1 + 0.06, L - 0.02, z_plinth_top, z_gf_top - 0.34)

            # Classical chambers entrance portico on north bay
            _add_classical_entrance(mesh, ox, oy, dx, dy, nx, ny, door_u0, door_u1, z_step=gf_door_z0, z_head=gf_door_z1)

            # Recessed tripartite ground-floor office window on south bay + wrought-iron area railing
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny, win_u0, win_u1, gf_win_z0, gf_win_z1,
                reveal_m='stone_warm', frame_m='ivory', glass_m='window_warm',
                sill_m='stone_warm', lintel_m='stone_warm',
                recess=0.22, mullions=2, transoms=1,
                sill_proj=0.14, lintel_h=0.24, lintel_proj=0.09,
                keystone=True, pediment='cornice',
            )
            _add_area_railing(mesh, ox, oy, dx, dy, nx, ny, win_u0 - 0.14, win_u1 + 0.14, z_ground=zg1)

            # Ground-floor moulded stone entablature cornice
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_gf_top - 0.32, m='stone_warm', height=0.32, proj=0.26, steps=3, dentils=False)

            # Upper floors (1st, 2nd, 3rd): Deep maroon-red brick with 2 symmetrical recessed sash bays
            bay_spans = [(0.58, 2.04), (2.72, 4.18)]
            _add_edge_quoins(mesh, ox, oy, dx, dy, nx, ny, 0.0, at_start=True, z0=z_gf_top, z1=z_eave - 0.38)
            _add_edge_quoins(mesh, ox, oy, dx, dy, nx, ny, L, at_start=False, z0=z_gf_top, z1=z_eave - 0.38)

            upper_floors = [
                (z_gf_top, z_f1_top, 1, 0.42, 0.52, 'window_warm', 1, 2, 'triangular', True, True),
                (z_f1_top, z_f2_top, 2, 0.62, 0.48, 'pane', 1, 2, 'cornice', True, False),
                (z_f2_top, z_eave, 3, 0.58, 0.56, 'pane', 1, 1, None, True, False),
            ]
            for fl_z0, fl_z1, fl_idx, sill_off, head_off, glass_m, mull, trans, ped, keyst, balc in upper_floors:
                wz0 = fl_z0 + sill_off
                wz1 = fl_z1 - head_off
                openings = [(u0, u1, wz0, wz1) for (u0, u1) in bay_spans]
                _add_punched_wall_band(mesh, ox, oy, dx, dy, nx, ny, L, fl_z0, fl_z1, openings, 'brick_dark', wall_depth)

                # Continuous stone sill band on 2nd and 3rd floors
                if fl_idx >= 2:
                    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, 0.0, L, -0.02, 0.08, wz0 - 0.14, wz0 - 0.01)

                for (u0, u1) in bay_spans:
                    # Gauged-red-brick relieving arch accents above 3rd-floor windows, warm stone on 1st & 2nd
                    lintel_m = 'brick_red' if fl_idx == 3 else 'stone_warm'
                    mesh.recessed_window(
                        ox, oy, dx, dy, nx, ny, u0, u1, wz0, wz1,
                        reveal_m='stone_warm', frame_m='ivory', glass_m=glass_m,
                        sill_m='stone_warm', lintel_m=lintel_m,
                        recess=0.22, mullions=mull, transoms=trans,
                        sill_proj=0.14, lintel_h=0.22, lintel_proj=0.09,
                        keystone=keyst, pediment=ped,
                        balcony=balc, iron_m='iron',
                    )

            # Moulded stone string courses between upper storeys
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_f1_top - 0.22, m='stone_warm', height=0.22, proj=0.20, steps=2)
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_f2_top - 0.16, m='stone_warm', height=0.16, proj=0.14, steps=2)

            # Main stepped dentilled Portland stone eave cornice
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_eave - 0.38, m='stone_warm', height=0.38, proj=0.34, steps=3, dentils=True)

            # Brick-and-stone parapet with decorative recessed stone panels & central Queen Anne pediment crest
            mesh.box_local('brick_dark', ox, oy, dx, dy, nx, ny, 0.0, L, -0.32, 0.02, z_eave, z_parapet_top - 0.12)
            for (u0, u1) in bay_spans:
                mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u0 + 0.08, u1 - 0.08, 0.0, 0.06, z_eave + 0.14, z_parapet_top - 0.22)
            mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, -0.02, L + 0.02, -0.36, 0.10, z_parapet_top - 0.12, z_parapet_top)
            _add_parapet_pediment(mesh, ox, oy, dx, dy, nx, ny, uc=0.5 * L, z_base=z_parapet_top - 0.04, width=2.20, height=0.78)

        else:
            # --- REAR COURTYARD ELEVATION (facing Devereux Court, L ~ 4.804m) ---
            # Traditional historic London stock / dark brick rear facade
            mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, 0.0, L, -0.04, 0.04, z_base, z_plinth_top)

            rear_bays = [(0.62, 2.02), (2.78, 4.18)]

            # Rear ground floor: service door (left) + courtyard window (right)
            rd_u0, rd_u1 = 0.72, 1.88
            rw_u0, rw_u1 = 2.74, 4.18
            gf_openings = [
                (rd_u0, rd_u1, z_plinth_top, z_gf_top - 0.56),
                (rw_u0, rw_u1, z_plinth_top + 0.36, z_gf_top - 0.56),
            ]
            _add_punched_wall_band(mesh, ox, oy, dx, dy, nx, ny, L, z_plinth_top, z_gf_top, gf_openings, 'stock', wall_depth)
            # Rear recessed timber service door
            gd = -0.20
            mesh.box_local('timber_dark', ox, oy, dx, dy, nx, ny, rd_u0 + 0.06, rd_u1 - 0.06, gd - 0.04, gd + 0.02, z_plinth_top, z_gf_top - 0.92)
            mesh.box_local('pane', ox, oy, dx, dy, nx, ny, rd_u0 + 0.08, rd_u1 - 0.08, gd - 0.02, gd + 0.03, z_gf_top - 0.88, z_gf_top - 0.58)
            mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, rd_u0 - 0.06, rd_u1 + 0.06, -0.02, 0.06, z_gf_top - 0.56, z_gf_top - 0.36)
            # Rear ground window
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny, rw_u0, rw_u1, z_plinth_top + 0.36, z_gf_top - 0.56,
                reveal_m='trim', frame_m='ivory', glass_m='pane',
                sill_m='trim', lintel_m='brick_red',
                recess=0.20, mullions=1, transoms=1,
                sill_proj=0.10, lintel_h=0.20, lintel_proj=0.05,
            )

            # Rear upper floors (1st, 2nd, 3rd): London stock brick with recessed sash windows
            rear_floors = [
                (z_gf_top, z_f1_top, 0.62, 0.54, 1, 2),
                (z_f1_top, z_f2_top, 0.62, 0.50, 1, 1),
                (z_f2_top, z_eave, 0.58, 0.52, 1, 1),
            ]
            for fl_z0, fl_z1, sill_off, head_off, mull, trans in rear_floors:
                wz0 = fl_z0 + sill_off
                wz1 = fl_z1 - head_off
                openings = [(u0, u1, wz0, wz1) for (u0, u1) in rear_bays]
                _add_punched_wall_band(mesh, ox, oy, dx, dy, nx, ny, L, fl_z0, fl_z1, openings, 'stock', wall_depth)
                for (u0, u1) in rear_bays:
                    mesh.recessed_window(
                        ox, oy, dx, dy, nx, ny, u0, u1, wz0, wz1,
                        reveal_m='trim', frame_m='ivory', glass_m='pane',
                        sill_m='trim', lintel_m='brick_red',
                        recess=0.20, mullions=mull, transoms=trans,
                        sill_proj=0.10, lintel_h=0.20, lintel_proj=0.04,
                    )

            # Cast-iron rainwater downpipe & hopper on the rear facade
            dp_u = 0.28
            mesh.box_local('iron', ox, oy, dx, dy, nx, ny, dp_u - 0.045, dp_u + 0.045, 0.0, 0.10, zg_avg, z_eave - 0.15)
            mesh.box_local('iron', ox, oy, dx, dy, nx, ny, dp_u - 0.14, dp_u + 0.14, 0.0, 0.18, z_eave - 0.36, z_eave - 0.10)

            # Simple rear stone string course & brick parapet with coping
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_eave - 0.22, m='trim', height=0.22, proj=0.16, steps=2)
            mesh.box_local('stock', ox, oy, dx, dy, nx, ny, 0.0, L, -0.32, 0.0, z_eave, z_parapet_top - 0.12)
            mesh.box_local('trim', ox, oy, dx, dy, nx, ny, 0.0, L, -0.34, 0.06, z_parapet_top - 0.12, z_parapet_top)

    # 3. Steep Dark Slate Mansard Roof + Flat Lead Cap (z_eave -> z_mansard_top ~ 23.90m)
    inner_roof = mesh.mansard_roof(
        poly,
        z_eave=z_eave + 0.05,
        z_top=z_mansard_top,
        inset=1.12,
        slope_m='slate_dark',
        cap_m='lead',
        parapet_m='stone_warm',
        parapet_h=0.45,
    )

    # 4. Paired Lead-Cheeked Mansard Dormers on Front (Essex Street) and Rear (Devereux Court)
    for edge in edges:
        if edge['is_party_wall']:
            continue
        ox, oy = float(edge['p0'][0]), float(edge['p0'][1])
        dx, dy = float(edge['dir'][0]), float(edge['dir'][1])
        nx, ny = float(edge['normal'][0]), float(edge['normal'][1])
        L = float(edge['length'])
        # Inset dormers cleanly into the mansard slope
        dox = ox - 0.46 * nx
        doy = oy - 0.46 * ny
        for uc in (L * 0.28, L * 0.72):
            mesh.dormer_window(
                dox, doy, dx, dy, nx, ny,
                uc=uc, z0=z_eave + 0.56,
                width=1.18, height=1.34, depth=0.98,
                cheek_m='lead', frame_m='ivory', glass_m='pane', roof_m='lead',
            )

    # 5. Tall Brick Chimney Stacks with Terracotta Pots along North & South Party Walls
    north_edge = edges[4]
    n_ox, n_oy = float(north_edge['p0'][0]), float(north_edge['p0'][1])
    n_dx, n_dy = float(north_edge['dir'][0]), float(north_edge['dir'][1])
    n_nx, n_ny = float(north_edge['normal'][0]), float(north_edge['normal'][1])
    n_ang = atan2(n_dy, n_dx)
    # Front-half chimney stack along North party wall
    cx1 = n_ox + (north_edge['length'] * 0.68) * n_dx - 0.62 * n_nx
    cy1 = n_oy + (north_edge['length'] * 0.68) * n_dy - 0.62 * n_ny
    mesh.chimney_stack(
        cx1, cy1, z_base=z_eave + 0.90,
        l=1.55, w=0.68, h=2.05, ang=n_ang,
        body_m='brick_dark', cap_m='stone_warm', pot_m='terracotta', n_pots=3,
    )

    south_edge = edges[1]
    s_ox, s_oy = float(south_edge['p0'][0]), float(south_edge['p0'][1])
    s_dx, s_dy = float(south_edge['dir'][0]), float(south_edge['dir'][1])
    s_nx, s_ny = float(south_edge['normal'][0]), float(south_edge['normal'][1])
    s_ang = atan2(s_dy, s_dx)
    # Rear-half chimney stack along South party wall
    cx2 = s_ox + (south_edge['length'] * 0.72) * s_dx - 0.62 * s_nx
    cy2 = s_oy + (south_edge['length'] * 0.72) * s_dy - 0.62 * s_ny
    mesh.chimney_stack(
        cx2, cy2, z_base=z_eave + 0.90,
        l=1.45, w=0.66, h=1.95, ang=s_ang,
        body_m='brick_dark', cap_m='stone_warm', pot_m='terracotta', n_pots=3,
    )

    # 6. Central Glazed Stairwell Skylight Lantern & Low Lead Service Enclosure on Flat Roof Deck
    if hasattr(inner_roof, 'centroid') and not inner_roof.is_empty:
        rp = inner_roof.centroid
        # Glazed skylight lantern over central stairwell
        mesh.block('lead', rp.x, rp.y, z_mansard_top, 2.35, 1.15, 0.28, ang=n_ang)
        mesh.block('skylight', rp.x, rp.y, z_mansard_top + 0.28, 2.15, 0.95, 0.34, ang=n_ang)
        mesh.block('lead', rp.x, rp.y, z_mansard_top + 0.62, 2.24, 0.14, 0.06, ang=n_ang)

        # Low lead-clad plant/tank box tucked toward the rear
        px = rp.x - 2.35 * n_dx
        py = rp.y - 2.35 * n_dy
        mesh.block('lead', px, py, z_mansard_top, 1.35, 0.92, 0.62, ang=n_ang, top='zinc')

    return mesh.to_payload()
