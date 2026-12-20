"""Refined 3D architectural model for Building #3 (OSM ID: 390047512).

Real-world building: Temple House, 190 Strand (13 Arundel Street, London WC2R 3DX).
Architect: GRID Architects for St Edward Homes (Berkeley Group), completed 2017.
Style: Contemporary Classical / Neo-Victorian London mansion block in handmade red brick
and Portland stone, complementing neighbouring Arundel House and the Temple district.

Footprint: Standalone 25.09m x 14.79m block bounded by Arundel Street (W),
Water Street (S & E), and Tweezers Alley (N). All 4 facades are exposed street fronts.
Height: 8 storeys (rusticated Portland stone ground floor over sloped dark granite plinth,
5 red-brick residential storeys with recessed bronze-framed windows and balconies,
stepped slate mansard 6th floor with dormers, and setback glazed 7th-floor penthouse
pavilion with stone-paved terraces), matching LiDAR p75=36.56m / p95=37.35m.
"""
from __future__ import annotations

from math import atan2, cos, hypot, sin
import shapely.geometry as sg
import shapely as sh

from refined_buildings.common import ArchMesh


def _edge_frame(edge: dict):
    ox, oy = edge['p0']
    dx, dy = edge['dir']
    nx, ny = edge['normal']
    L = float(edge['length'])
    zg0 = float(edge['z_ground_0'])
    zg1 = float(edge['z_ground_1'])
    return ox, oy, dx, dy, nx, ny, L, zg0, zg1


def _build_perforated_wall_band(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    L: float,
    z0: float, z1: float,
    openings: list[tuple[float, float, float, float]],
    wall_m: str,
    recess: float = 0.22,
    u_end_trim: float = 0.22,
) -> None:
    """Build true 3D masonry piers and spandrels around window openings (zero wall occlusion)."""
    u_max = max(0.0, L - u_end_trim)
    if not openings:
        mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny, 0.0, u_max, -recess, 0.0, z0, z1)
        return

    openings_sorted = sorted(openings, key=lambda o: o[0])
    # Assume common vertical band or handle per-opening sill/head spandrels cleanly
    cur_u = 0.0
    for u0, u1, wz0, wz1 in openings_sorted:
        if u0 > cur_u + 1e-4:
            mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny, cur_u, min(u0, u_max), -recess, 0.0, z0, z1)
        if wz0 > z0 + 1e-4:
            mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny, u0, min(u1, u_max), -recess, 0.0, z0, wz0)
        if z1 > wz1 + 1e-4:
            mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny, u0, min(u1, u_max), -recess, 0.0, wz1, z1)
        cur_u = max(cur_u, u1)
    if cur_u < u_max - 1e-4:
        mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny, cur_u, u_max, -recess, 0.0, z0, z1)


def _projecting_balcony(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z_floor: float,
    depth: float = 0.62,
    rail_h: float = 1.02,
    slab_m: str = 'stone',
    pave_m: str = 'paving',
    rail_m: str = 'bronze',
) -> None:
    """Contemporary classical projecting balcony with stone slab, paving, and bronze railing."""
    # Molded stone balcony slab with stone-paved top
    mesh.box_local(slab_m, ox, oy, dx, dy, nx, ny, u0 - 0.16, u1 + 0.16, -0.02, depth, z_floor - 0.22, z_floor - 0.04)
    mesh.box_local(pave_m, ox, oy, dx, dy, nx, ny, u0 - 0.12, u1 + 0.12, 0.0, depth - 0.04, z_floor - 0.04, z_floor + 0.02)
    # Stone support corbels under slab
    for uc in (u0 + 0.08, u1 - 0.08):
        mesh.box_local(slab_m, ox, oy, dx, dy, nx, ny, uc - 0.10, uc + 0.10, -0.02, depth * 0.72, z_floor - 0.44, z_floor - 0.22)
    # Bronze handrail (front + two side returns)
    rz_top = z_floor + rail_h
    mesh.box_local(rail_m, ox, oy, dx, dy, nx, ny, u0 - 0.14, u1 + 0.14, depth - 0.06, depth, rz_top - 0.05, rz_top)
    mesh.box_local(rail_m, ox, oy, dx, dy, nx, ny, u0 - 0.14, u0 - 0.08, 0.0, depth, rz_top - 0.05, rz_top)
    mesh.box_local(rail_m, ox, oy, dx, dy, nx, ny, u1 + 0.08, u1 + 0.14, 0.0, depth, rz_top - 0.05, rz_top)
    # Bottom bronze rail
    mesh.box_local(rail_m, ox, oy, dx, dy, nx, ny, u0 - 0.12, u1 + 0.12, depth - 0.05, depth - 0.01, z_floor + 0.06, z_floor + 0.10)
    # Corner posts + vertical balusters
    w = (u1 + 0.12) - (u0 - 0.12)
    nb = max(5, int(w / 0.28))
    for k in range(nb + 1):
        ub = (u0 - 0.12) + w * k / nb
        thick = 0.026 if (k == 0 or k == nb) else 0.014
        mesh.box_local(rail_m, ox, oy, dx, dy, nx, ny, ub - thick, ub + thick, depth - 0.05, depth - 0.01, z_floor + 0.02, rz_top - 0.04)
    # Side balusters
    for us in (u0 - 0.11, u1 + 0.11):
        mesh.box_local(rail_m, ox, oy, dx, dy, nx, ny, us - 0.014, us + 0.014, depth * 0.48 - 0.014, depth * 0.48 + 0.014, z_floor + 0.02, rz_top - 0.04)


def _build_grand_oak_entrance(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z_thresh: float, z_top: float,
    recess: float = 0.22,
) -> None:
    """Grand 13 Arundel Street portal: Portland stone surround, bronze canopy, decorative oak doors."""
    uc = 0.5 * (u0 + u1)
    w = u1 - u0
    # Deep recessed stone portico lining
    mesh.box_local('stone', ox, oy, dx, dy, nx, ny, u0 - 0.24, u0 + 0.04, -recess - 0.18, 0.18, z_thresh, z_top + 0.20)
    mesh.box_local('stone', ox, oy, dx, dy, nx, ny, u1 - 0.04, u1 + 0.24, -recess - 0.18, 0.18, z_thresh, z_top + 0.20)
    mesh.box_local('stone', ox, oy, dx, dy, nx, ny, u0 - 0.28, u1 + 0.28, -recess - 0.18, 0.22, z_top - 0.05, z_top + 0.34)
    # Flanking classical pilasters framing the portal
    mesh.pilaster(ox, oy, dx, dy, nx, ny, u0 - 0.34, z_thresh, z_top + 0.34, width=0.42, proj=0.26, m='stone', base_h=0.55, cap_h=0.38)
    mesh.pilaster(ox, oy, dx, dy, nx, ny, u1 + 0.34, z_thresh, z_top + 0.34, width=0.42, proj=0.26, m='stone', base_h=0.55, cap_h=0.38)
    # Projecting bronze & stone entrance canopy
    mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, u0 - 0.46, u1 + 0.46, 0.14, 0.92, z_top + 0.12, z_top + 0.26)
    mesh.box_local('stone', ox, oy, dx, dy, nx, ny, u0 - 0.52, u1 + 0.52, 0.10, 0.98, z_top + 0.26, z_top + 0.44)
    # Granite entrance steps
    mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, u0 - 0.20, u1 + 0.20, -recess, 0.48, z_thresh - 0.36, z_thresh)
    mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, u0 - 0.28, u1 + 0.28, 0.48, 0.78, z_thresh - 0.36, z_thresh - 0.18)

    # Decorative dark oak double doors (echoing Arundel House)
    door_h = min(2.75, (z_top - z_thresh) * 0.72)
    z_door_top = z_thresh + door_h
    dd = -recess - 0.08
    # Backing door leaves
    mesh.box_local('timber_dark', ox, oy, dx, dy, nx, ny, u0 + 0.04, u1 - 0.04, dd - 0.08, dd, z_thresh, z_door_top)
    # Raised oak door panels & central meeting stile
    mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, uc - 0.03, uc + 0.03, dd, dd + 0.04, z_thresh, z_door_top)
    for side in (-1, 1):
        lu0 = uc + 0.08 if side > 0 else u0 + 0.12
        lu1 = u1 - 0.12 if side > 0 else uc - 0.08
        # Lower & upper recessed panel framing
        mesh.box_local('timber_dark', ox, oy, dx, dy, nx, ny, lu0, lu1, dd, dd + 0.035, z_thresh + 0.22, z_thresh + 1.05)
        mesh.box_local('timber_dark', ox, oy, dx, dy, nx, ny, lu0, lu1, dd, dd + 0.035, z_thresh + 1.25, z_door_top - 0.22)
        # Bronze pull handles
        hu = uc + side * 0.12
        mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, hu - 0.02, hu + 0.02, dd + 0.02, dd + 0.10, z_thresh + 0.95, z_thresh + 1.55)

    # Glazed bronze transom fanlight above oak doors
    mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, u0 + 0.04, u1 - 0.04, dd - 0.02, dd + 0.05, z_door_top, z_door_top + 0.08)
    mesh.box_local('window_warm', ox, oy, dx, dy, nx, ny, u0 + 0.06, u1 - 0.06, dd - 0.04, dd, z_door_top + 0.08, z_top - 0.05)
    for k in range(1, 4):
        um = u0 + w * k / 4.0
        mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, um - 0.022, um + 0.022, dd, dd + 0.045, z_door_top + 0.08, z_top - 0.05)


def build_refined(spec: dict) -> list:
    """Build high-detail 3D mesh payload for Temple House, 190 Strand (OSM 390047512)."""
    mesh = ArchMesh(spec['label'])

    poly_spec = spec['polygons'][0]
    ext_pts = poly_spec['exterior']
    poly = sh.orient_polygons(sg.Polygon(ext_pts))
    edges = poly_spec['edges']

    # Elevation datums (anchored to sloped London streets & LiDAR p75=36.56 / p95=37.35)
    z_base = round(spec['z_ground_min'] - 0.60, 3)   # 3.52 m (never floats on sloped street)
    z_gf_bot = 6.50                                   # Ground-floor datum above upper Arundel St
    z_gf_top = 11.10                                  # Ground-floor Portland stone top (4.60 m)
    z_belt_top = 11.55                                # First-floor stone cornice band
    floor_h = 3.50                                    # 5 main red-brick residential storeys
    n_brick_floors = 5
    z_brick_top = z_belt_top + n_brick_floors * floor_h  # 29.05 m
    z_cornice_top = 29.85                             # Main dentilled Portland stone cornice
    z_parapet_top = 30.80                             # Stone parapet + bronze rail
    z_mansard_top = 33.45                             # 6th-floor slate mansard + dormers
    z_pent_top = 36.45                                # 7th-floor setback penthouse (near lidar_p75=36.56)

    recess = 0.22

    # 1. Inner structural core (inset by window recess) so all window openings have genuine 3D depth
    core_poly = sh.orient_polygons(poly.buffer(-recess, join_style=2))
    mesh.extrude_polygon_walls('stone_dark', core_poly, z_base, z_gf_top)
    mesh.extrude_polygon_walls('brick_dark', core_poly, z_gf_top, z_cornice_top)
    mesh.cap_polygon('paving', poly, z_cornice_top)

    # 2. Build all 4 exposed street facades
    for ei, edge in enumerate(edges):
        ox, oy, dx, dy, nx, ny, L, zg0, zg1 = _edge_frame(edge)
        is_long = L > 20.0
        is_arundel = (ei == 0)
        is_water_south = (ei == 1)

        # Bay layout: 7 bays on 25.09m Arundel/Water E edges; 4 bays on 14.79m Water S / Tweezers Alley edges
        n_bays = 7 if is_long else 4
        end_pier = 1.25 if is_long else 1.15
        pitch = (L - 2.0 * end_pier) / n_bays
        win_w = min(1.88, pitch * 0.58)
        bay_centers = [end_pier + (i + 0.5) * pitch for i in range(n_bays)]

        # --- A. Sloped Dark Granite Plinth & Lower-Ground Stone Socle (z_base .. z_gf_bot) ---
        # Stepped dark granite base following street slope cleanly
        n_steps = 6 if is_long else 4
        for s in range(n_steps):
            su0 = L * s / n_steps
            su1 = L * (s + 1) / n_steps
            if s == n_steps - 1:
                su1 = max(su0 + 0.05, L - recess)
            zg_mid = zg0 + (zg1 - zg0) * ((s + 0.5) / n_steps)
            z_gran_top = min(z_gf_bot - 0.15, zg_mid + 0.62)
            mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, su0, su1, -recess, 0.07, z_base, z_gran_top)
            if z_gf_bot > z_gran_top + 0.05:
                mesh.box_local('stone', ox, oy, dx, dy, nx, ny, su0, su1, -recess, 0.02, z_gran_top, z_gf_bot)

        # Lower-ground / semi-basement recessed grilles on sloped lower Water Street sections
        for bi, uc in enumerate(bay_centers):
            t_u = uc / L
            zg_here = zg0 + (zg1 - zg0) * t_u
            if z_gf_bot - zg_here > 1.55:
                lg_z0 = zg_here + 0.45
                lg_z1 = z_gf_bot - 0.30
                mesh.box_local('stone_dark', ox, oy, dx, dy, nx, ny, uc - win_w * 0.42, uc + win_w * 0.42, -0.02, 0.05, lg_z0, lg_z1)
                mesh.box_local('iron', ox, oy, dx, dy, nx, ny, uc - win_w * 0.44, uc + win_w * 0.44, 0.03, 0.08, lg_z0, lg_z0 + 0.06)
                mesh.box_local('iron', ox, oy, dx, dy, nx, ny, uc - win_w * 0.44, uc + win_w * 0.44, 0.03, 0.08, lg_z1 - 0.06, lg_z1)
                for k in range(5):
                    ub = (uc - win_w * 0.36) + (win_w * 0.72) * k / 4.0
                    mesh.box_local('iron', ox, oy, dx, dy, nx, ny, ub - 0.018, ub + 0.018, 0.04, 0.08, lg_z0, lg_z1)

        # --- B. Ground Floor: Rusticated Portland Stone Base (z_gf_bot .. z_gf_top) ---
        gf_openings = []
        portal_bay = 3 if is_arundel else -1
        for bi, uc in enumerate(bay_centers):
            if bi == portal_bay:
                pu0, pu1 = uc - 1.18, uc + 1.18
                gf_openings.append((pu0, pu1, z_gf_bot + 0.02, z_gf_top - 0.45))
            else:
                gf_openings.append((uc - win_w * 0.5, uc + win_w * 0.5, z_gf_bot + 0.72, z_gf_top - 0.62))

        _build_perforated_wall_band(
            mesh, ox, oy, dx, dy, nx, ny, L,
            z_gf_bot, z_gf_top, gf_openings,
            wall_m='stone', recess=recess, u_end_trim=recess,
        )

        # Horizontal rustication channel bands on the stone ground floor
        for rz in (z_gf_bot + 0.55, z_gf_bot + 1.45, z_gf_bot + 2.35, z_gf_bot + 3.25, z_gf_bot + 4.10):
            # Apply across piers only (short projecting stone rustication blocks between bays)
            pier_spans = [(0.0, gf_openings[0][0] - 0.08)]
            for k in range(len(gf_openings) - 1):
                pier_spans.append((gf_openings[k][1] + 0.08, gf_openings[k + 1][0] - 0.08))
            pier_spans.append((gf_openings[-1][1] + 0.08, L - recess))
            for ps0, ps1 in pier_spans:
                if ps1 > ps0 + 0.25:
                    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, ps0, ps1, -0.01, 0.055, rz, rz + 0.14)

        # Ground-floor classical pilasters at corners and flanking center
        mesh.pilaster(ox, oy, dx, dy, nx, ny, 0.42, z_gf_bot, z_gf_top, width=0.68, proj=0.14, m='stone', base_h=0.50, cap_h=0.35)
        mesh.pilaster(ox, oy, dx, dy, nx, ny, L - 0.42, z_gf_bot, z_gf_top, width=0.68, proj=0.14, m='stone', base_h=0.50, cap_h=0.35)

        # Ground-floor windows & grand oak portal on Arundel Street
        for bi, (u0, u1, wz0, wz1) in enumerate(gf_openings):
            if bi == portal_bay:
                _build_grand_oak_entrance(mesh, ox, oy, dx, dy, nx, ny, u0, u1, z_gf_bot, wz1, recess=recess)
            else:
                g_mat = 'window_warm' if (bi % 3 == 1) else 'glass_clear'
                mesh.recessed_window(
                    ox, oy, dx, dy, nx, ny,
                    u0, u1, wz0, wz1,
                    reveal_m='stone', frame_m='bronze', glass_m=g_mat,
                    sill_m='stone', lintel_m='stone',
                    recess=recess, mullions=1, transoms=2,
                    sill_proj=0.14, lintel_h=0.26, lintel_proj=0.10,
                    keystone=True,
                )

        # First-floor projecting Portland stone belt course / cornice
        mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_gf_top, m='stone', height=0.45, proj=0.30, steps=3, dentils=False)

        # --- C. Upper 5 Storeys: Handmade Red Brick & Portland Stone Articulation ---
        for fl in range(n_brick_floors):
            fl_z0 = z_belt_top + fl * floor_h
            fl_z1 = fl_z0 + floor_h
            # Tall contemporary classical residential windows (piano nobile slightly taller)
            sill_off = 0.46 if fl == 0 else 0.56
            head_off = 0.46 if fl == 0 else 0.50
            wz0 = fl_z0 + sill_off
            wz1 = fl_z1 - head_off

            fl_openings = [(uc - win_w * 0.5, uc + win_w * 0.5, wz0, wz1) for uc in bay_centers]
            _build_perforated_wall_band(
                mesh, ox, oy, dx, dy, nx, ny, L,
                fl_z0, fl_z1, fl_openings,
                wall_m='brick_red', recess=recess, u_end_trim=recess,
            )

            # Subtle Portland stone corner quoins on alternating courses
            for qk in range(3):
                qz0 = fl_z0 + 0.18 + qk * 1.12
                qz1 = min(fl_z1 - 0.10, qz0 + 0.52)
                ql = 0.68 if (qk % 2 == 0) else 0.46
                mesh.box_local('stone', ox, oy, dx, dy, nx, ny, 0.0, ql, -0.01, 0.05, qz0, qz1)
                mesh.box_local('stone', ox, oy, dx, dy, nx, ny, L - ql, L, -0.01, 0.05, qz0, qz1)

            # Brick vertical piers / relief pilasters between bay groups (2-3-2 on long, 1-2-1 on short)
            dividers = [bay_centers[1] + 0.5 * pitch, bay_centers[4] + 0.5 * pitch] if is_long else [bay_centers[0] + 0.5 * pitch, bay_centers[2] + 0.5 * pitch]
            for ud in dividers:
                mesh.box_local('stone', ox, oy, dx, dy, nx, ny, ud - 0.16, ud + 0.16, -0.01, 0.07, fl_z0, fl_z1)

            # Windows & balconies
            for bi, (u0, u1, w_z0, w_z1) in enumerate(fl_openings):
                has_proj_balcony = (
                    (fl in (1, 3) and is_long and bi in (1, 3, 5))
                    or (fl in (1, 3) and is_water_south and bi in (1, 2))
                )
                has_juliet = (fl == 0) or (fl == 2 and (bi % 2 == 0))
                ped = 'cornice' if fl == 0 else None
                g_mat = 'window_warm' if ((fl * 5 + bi + ei) % 7 == 0) else 'pane'

                mesh.recessed_window(
                    ox, oy, dx, dy, nx, ny,
                    u0, u1, w_z0, w_z1,
                    reveal_m='stone', frame_m='bronze', glass_m=g_mat,
                    sill_m='stone', lintel_m='stone',
                    recess=recess, mullions=1, transoms=2,
                    sill_proj=0.13, lintel_h=0.22, lintel_proj=0.09,
                    keystone=(fl in (0, 4)),
                    pediment=ped,
                    balcony=has_juliet and not has_proj_balcony,
                    iron_m='bronze',
                )
                if has_proj_balcony:
                    _projecting_balcony(mesh, ox, oy, dx, dy, nx, ny, u0, u1, w_z0 - 0.04, depth=0.58, rail_h=1.00)

            # Portland stone string course above Floor 3 (before top brick attic storey Floor 4)
            if fl == 3:
                mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, fl_z1 - 0.12, m='stone', height=0.28, proj=0.20, steps=2, dentils=False)

        # --- D. Main Entablature Cornice (Dentilled Portland Stone) & Parapet ---
        mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_brick_top, m='stone', height=0.80, proj=0.46, steps=3, dentils=True)

        # Solid stone parapet wall + corner stone piers + bronze terrace railing above cornice
        mesh.box_local('stone', ox, oy, dx, dy, nx, ny, 0.0, L - 0.30, -0.34, 0.04, z_cornice_top, z_cornice_top + 0.56)
        mesh.box_local('stone', ox, oy, dx, dy, nx, ny, -0.04, L + 0.04, -0.38, 0.08, z_cornice_top + 0.56, z_cornice_top + 0.68)
        # Bronze top balustrade rail above low stone parapet for the 6th-floor terrace
        mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, 0.25, L - 0.25, -0.20, -0.14, z_parapet_top - 0.05, z_parapet_top)
        n_posts = 8 if is_long else 5
        for pk in range(n_posts + 1):
            up = 0.40 + (L - 0.80) * pk / n_posts
            mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, up - 0.025, up + 0.025, -0.20, -0.14, z_cornice_top + 0.66, z_parapet_top - 0.04)

    # 3. Level 6: Setback Slate Mansard Storey with Lead & Bronze Dormer Windows (z=29.85..33.45)
    mansard_base = sh.orient_polygons(poly.buffer(-0.95, join_style=2))
    mansard_top = mesh.mansard_roof(
        mansard_base,
        z_eave=z_cornice_top,
        z_top=z_mansard_top,
        inset=0.85,
        slope_m='slate_dark',
        cap_m='paving',
        parapet_m='lead',
        parapet_h=0.22,
    )

    # Place dormers along all 4 sides of the mansard aligned with the facade bays
    m_pts = list(mansard_base.exterior.coords)
    for mi in range(len(m_pts) - 1):
        a, b = m_pts[mi], m_pts[mi + 1]
        vx, vy = b[0] - a[0], b[1] - a[1]
        ml = hypot(vx, vy)
        if ml < 4.0:
            continue
        mdx, mdy = vx / ml, vy / ml
        # Outward normal for CCW polygon
        mnx, mny = mdy, -mdx
        n_dorm = 5 if ml > 18.0 else 3
        d_pad = 1.65
        d_pitch = (ml - 2.0 * d_pad) / n_dorm
        for k in range(n_dorm):
            uc = d_pad + (k + 0.5) * d_pitch
            mesh.dormer_window(
                a[0], a[1], mdx, mdy, mnx, mny,
                uc=uc,
                z0=z_cornice_top + 0.55,
                width=1.55,
                height=2.15,
                depth=1.15,
                cheek_m='lead',
                frame_m='bronze',
                glass_m='pane',
                roof_m='lead',
            )

    # 4. Level 7: Setback Contemporary Penthouse Pavilion & Stone Terrace (z=33.45..36.45)
    pent_poly = sh.orient_polygons(poly.buffer(-2.65, join_style=2))
    if not pent_poly.is_empty and pent_poly.area > 20.0:
        # Penthouse terrace bronze balustrade around mansard_top perimeter
        mt_pts = list(mansard_top.exterior.coords)
        for ti in range(len(mt_pts) - 1):
            a, b = mt_pts[ti], mt_pts[ti + 1]
            vx, vy = b[0] - a[0], b[1] - a[1]
            tl = hypot(vx, vy)
            if tl < 2.0:
                continue
            tdx, tdy = vx / tl, vy / tl
            tnx, tny = tdy, -tdx
            mesh.box_local('bronze', a[0], a[1], tdx, tdy, tnx, tny, 0.0, tl, -0.18, -0.12, z_mansard_top + 0.92, z_mansard_top + 0.98)
            mesh.box_local('glass_clear', a[0], a[1], tdx, tdy, tnx, tny, 0.08, tl - 0.08, -0.17, -0.13, z_mansard_top + 0.22, z_mansard_top + 0.92)

        # Penthouse core & glazing
        pent_core = sh.orient_polygons(pent_poly.buffer(-0.18, join_style=2))
        mesh.extrude_polygon_walls('lead', pent_core, z_mansard_top, z_pent_top - 0.25)

        p_pts = list(pent_poly.exterior.coords)
        for pi in range(len(p_pts) - 1):
            a, b = p_pts[pi], p_pts[pi + 1]
            vx, vy = b[0] - a[0], b[1] - a[1]
            pl = hypot(vx, vy)
            if pl < 2.0:
                continue
            pdx, pdy = vx / pl, vy / pl
            pnx, pny = pdy, -pdx
            # Lead/zinc corner piers
            mesh.box_local('lead', a[0], a[1], pdx, pdy, pnx, pny, 0.0, 0.85, -0.18, 0.04, z_mansard_top, z_pent_top - 0.22)
            mesh.box_local('lead', a[0], a[1], pdx, pdy, pnx, pny, pl - 0.85, pl, -0.18, 0.04, z_mansard_top, z_pent_top - 0.22)
            # Floor-to-ceiling penthouse curtain glazing with bronze mullions
            n_panes = max(3, int((pl - 1.70) / 1.85))
            mesh.box_local('glass_clear', a[0], a[1], pdx, pdy, pnx, pny, 0.85, pl - 0.85, -0.14, -0.08, z_mansard_top + 0.16, z_pent_top - 0.34)
            mesh.box_local('bronze', a[0], a[1], pdx, pdy, pnx, pny, 0.85, pl - 0.85, -0.14, -0.02, z_mansard_top, z_mansard_top + 0.16)
            mesh.box_local('bronze', a[0], a[1], pdx, pdy, pnx, pny, 0.85, pl - 0.85, -0.14, -0.02, z_pent_top - 0.34, z_pent_top - 0.22)
            for k in range(n_panes + 1):
                um = 0.85 + (pl - 1.70) * k / n_panes
                mesh.box_local('bronze', a[0], a[1], pdx, pdy, pnx, pny, um - 0.04, um + 0.04, -0.14, 0.02, z_mansard_top, z_pent_top - 0.22)

        # Projecting zinc penthouse roof overhang & flat roof membrane
        pent_over = sh.orient_polygons(pent_poly.buffer(0.32, join_style=2))
        mesh.extrude_polygon_walls('zinc', pent_over, z_pent_top - 0.24, z_pent_top)
        mesh.cap_polygon('grey', pent_over, z_pent_top)

    # 5. Rooftop Architecture (Lift Overrun/Plant Screen, Skylight Lanterns, Classical Chimneys)
    cx, cy = spec['center_xy']
    # Align rooftop blocks with the building's long axis (Edge 0 direction)
    e0 = edges[0]
    ang = atan2(e0['dir'][1], e0['dir'][0])
    c_a, s_a = cos(ang), sin(ang)

    # Central zinc acoustic plant & lift overrun enclosure (reaches z=37.25m, matching lidar_p95=37.35m)
    mesh.block('zinc', cx, cy, z_pent_top, 5.2, 3.2, 0.78, ang=ang, top='grey')
    mesh.block('lead', cx, cy, z_pent_top + 0.78, 5.36, 3.36, 0.10, ang=ang)

    # Two architectural skylight roof lanterns flanking the central plant enclosure
    for offset in (-5.2, 5.2):
        lx = cx + offset * c_a
        ly = cy + offset * s_a
        mesh.block('bronze', lx, ly, z_pent_top, 2.6, 1.9, 0.24, ang=ang)
        mesh.block('skylight', lx, ly, z_pent_top + 0.24, 2.35, 1.65, 0.22, ang=ang)

    # Pair of contemporary classical brick & Portland stone chimney/flue stacks
    for offset in (-7.6, 7.6):
        sx = cx + offset * c_a
        sy = cy + offset * s_a
        mesh.chimney_stack(
            sx, sy, z_pent_top - 0.10,
            l=1.55, w=0.72, h=0.55, ang=ang + 1.5708,
            body_m='brick_red', cap_m='stone', pot_m='terracotta', n_pots=3,
        )

    return mesh.to_payload()
