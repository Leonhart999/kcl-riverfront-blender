"""Refined architectural 3D model for Building #22 — 1 Kingsway (formerly Shell Corner / Crown House).

Location: Northwest junction of Kingsway & Aldwych, bounded by Drury Lane and Kean Street (WC2B 6AN).
OSM ID: 123314481
Original architects: Trehearne & Norman with Thomas Tait (1921–1922); forms the western half of
the monumental southern gateway to Kingsway (paired with 61 Aldwych / Adastral House).
2011 redevelopment: Sidell Gibson Architects (retained monumental Portland stone facades on
Kingsway, Aldwych, and front Drury Lane; rebuilt brick/stone elevations along Kean Street and rear
Drury Lane; landscaped rooftop courtyard and central domed octagonal penthouse pavilion; ground-floor
corner restaurant The Delaunay at 55 Aldwych with tall windows and dark green awnings).
"""
from __future__ import annotations
from math import atan2, cos, hypot, pi, sin
import shapely.geometry as sg
import shapely as sh

from refined_buildings.common import ArchMesh


def _edge_quad(mesh: ArchMesh, m: str, p0, p1, z0: float, z1: float, d: float = 0.0, nx: float = 0.0, ny: float = 0.0) -> None:
    """Emit an outward-facing vertical quad along a CCW polygon edge, optionally offset by d along normal."""
    if z1 <= z0 + 1e-4:
        return
    a = (p0[0] + d * nx, p0[1] + d * ny, z0)
    b = (p1[0] + d * nx, p1[1] + d * ny, z0)
    c = (p1[0] + d * nx, p1[1] + d * ny, z1)
    e = (p0[0] + d * nx, p0[1] + d * ny, z1)
    mesh.quad(m, a, b, c, e)


def _octagonal_pavilion(
    mesh: ArchMesh,
    cx: float,
    cy: float,
    z_base: float,
    radius: float,
    drum_h: float,
    dome_h: float,
) -> None:
    """Build the signature central domed octagonal penthouse pavilion on 1 Kingsway's roof."""
    n = 8
    ang0 = pi / 8.0
    pts = [(cx + radius * cos(ang0 + 2 * pi * i / n), cy + radius * sin(ang0 + 2 * pi * i / n)) for i in range(n)]

    # Stone base plinth & main octagonal drum
    mesh.cylinder('stone_warm', cx, cy, z_base, radius + 0.18, radius + 0.18, 0.45, n=n, ang=ang0, top_m='trim')
    mesh.cylinder('stone_warm', cx, cy, z_base + 0.45, radius, radius, drum_h - 0.45, n=n, ang=ang0, top_m='trim')

    # Recessed tall penthouse windows on all 8 octagonal faces
    for i in range(n):
        p0 = pts[i]
        p1 = pts[(i + 1) % n]
        L = hypot(p1[0] - p0[0], p1[1] - p0[1])
        if L < 1.2:
            continue
        dx, dy = (p1[0] - p0[0]) / L, (p1[1] - p0[1]) / L
        nx, ny = dy, -dx
        mesh.recessed_window(
            p0[0], p0[1], dx, dy, nx, ny,
            0.38, L - 0.38, z_base + 0.65, z_base + drum_h - 0.45,
            reveal_m='trim', frame_m='shopfront_dark', glass_m='glass_clear',
            sill_m='trim', lintel_m='trim', recess=0.16,
            mullions=1, transoms=1, sill_proj=0.10, lintel_h=0.14, lintel_proj=0.07,
        )

    # Octagonal cornice collar
    z_drum_top = z_base + drum_h
    mesh.cylinder('trim', cx, cy, z_drum_top - 0.10, radius + 0.28, radius + 0.34, 0.28, n=n, ang=ang0, top_m='lead')

    # Stepped/faceted octagonal lead/verdigris dome (3 smooth profile tiers + lantern finial)
    z0 = z_drum_top + 0.18
    tiers = [
        (0.00, 0.36, 1.00, 0.88),
        (0.36, 0.72, 0.88, 0.60),
        (0.72, 1.00, 0.60, 0.22),
    ]
    for f0, f1, r0, r1 in tiers:
        mesh.cylinder(
            'lead', cx, cy, z0 + dome_h * f0,
            radius * r0, radius * r1, dome_h * (f1 - f0),
            n=n, ang=ang0, top_m='lead',
        )
    # Bronze lantern cap & spirelet finial
    z_dome_top = z0 + dome_h
    mesh.cylinder('bronze', cx, cy, z_dome_top, radius * 0.20, radius * 0.14, 0.24, n=n, ang=ang0, top_m='bronze')
    mesh.cylinder('bronze', cx, cy, z_dome_top + 0.24, 0.08, 0.02, 0.30, n=8, top_m='gold')


def build_refined(spec: dict) -> list:
    mesh = ArchMesh(spec['label'])

    poly_data = spec['polygons'][0]
    ext_pts = [tuple(p) for p in poly_data['exterior']]
    poly = sh.orient_polygons(sg.Polygon(ext_pts))
    edges = poly_data['edges']

    z_gmin = float(spec['z_ground_min'])
    z_base = z_gmin - 0.60  # Grounded below lowest street level so it never floats

    # Vertical architectural datum levels (10 storeys total, matching lidar_p50=50.84, p75=54.36, p95=55.30)
    z_gf_top = 22.40        # Floor 0: Grand rusticated commercial / The Delaunay ground floor
    z_band1_top = 23.00     # First entablature / string course
    z_mez_top = 26.55       # Floor 1: Mezzanine / piano nobile base
    z_ped_top = 26.95       # Giant order pedestal band
    # Floors 2, 3, 4, 5: 4-storey Giant Order classical shaft (3.60m each)
    shaft_floors = [
        (26.95, 30.55),
        (30.55, 34.15),
        (34.15, 37.75),
        (37.75, 41.35),
    ]
    z_shaft_top = 41.35
    z_cornice_top = 42.35   # Main classical entablature & dentil cornice
    z_attic_top = 46.15     # Floor 6: Stone attic storey behind balustrade
    z_parapet_top = 47.25   # Main stone parapet
    z_mansard_top = 50.95   # Floors 7–8: Sloped slate/lead mansard with dormers (~lidar_p50)
    z_pent_top = 54.05      # Floors 9–10: Setback rooftop penthouse ring (~lidar_p75)

    # Classify each edge by real-world architectural treatment
    # Edges 2, 3, 4: Aldwych & Drury/Aldwych corner (The Delaunay + retained Portland stone)
    # Edge 5: Grand Aldwych/Kingsway corner (Shell Corner centerpiece, retained Portland stone)
    # Edge 6: Kingsway frontage (retained Portland stone + main 1 Kingsway office portal)
    # Edge 1: Drury Lane (south half retained Portland stone + Delaunay side; north half 2011 brick/stone)
    # Edges 0, 8, 9, 10: Kean Street & Drury/Kean corner (2011 rebuilt warm brick & stone elevation)
    # Edge 7: North party wall (clean masonry, ZERO windows/cornices)

    for idx, edge in enumerate(edges):
        p0 = edge['p0']
        p1 = edge['p1']
        L = float(edge['length'])
        dx, dy = float(edge['dir'][0]), float(edge['dir'][1])
        nx, ny = float(edge['normal'][0]), float(edge['normal'][1])
        zg0 = float(edge['z_ground_0'])
        zg1 = float(edge['z_ground_1'])
        zg_avg = 0.5 * (zg0 + zg1)
        is_party = bool(edge['is_party_wall'])
        street = edge.get('nearest_street', '')

        # Party wall: completely clean masonry, no windows or projecting cornices
        if is_party:
            _edge_quad(mesh, 'stone_dark', p0, p1, z_base, z_parapet_top)
            continue

        is_principal_stone = idx in (2, 3, 4, 5, 6)
        is_drury_mixed = (idx == 1)
        is_kean_brick = idx in (0, 8, 9, 10)
        is_delaunay_front = idx in (2, 3)
        is_shell_corner = (idx == 5)
        is_kingsway = (idx == 6)

        ox, oy = p0[0], p0[1]

        # 1. Sloped dark granite plinth hugging the exact street slope
        z_plinth_0 = zg0 + 0.75
        z_plinth_1 = zg1 + 0.75
        # Solid backing wall from z_base to z_parapet_top
        if is_principal_stone:
            _edge_quad(mesh, 'stone_warm', p0, p1, z_base, z_parapet_top)
        elif is_drury_mixed:
            # Split Drury Lane: north 45% is 2011 warm brick extension, south 55% is retained Portland stone
            split_t = 0.45
            pm = (p0[0] + split_t * L * dx, p0[1] + split_t * L * dy)
            _edge_quad(mesh, 'brick', p0, pm, z_base, z_attic_top)
            _edge_quad(mesh, 'stone_warm', p0, pm, z_attic_top, z_parapet_top)
            _edge_quad(mesh, 'stone_warm', pm, p1, z_base, z_parapet_top)
        else:
            # Kean Street 2011 rebuilt warm brick with Portland stone base & attic band
            _edge_quad(mesh, 'stone_warm', p0, p1, z_base, z_band1_top)
            _edge_quad(mesh, 'brick', p0, p1, z_band1_top, z_cornice_top)
            _edge_quad(mesh, 'stone_warm', p0, p1, z_cornice_top, z_parapet_top)

        # Projecting granite plinth strip following street slope
        plinth_pts = [
            (p0[0] + 0.08 * nx, p0[1] + 0.08 * ny, z_base),
            (p1[0] + 0.08 * nx, p1[1] + 0.08 * ny, z_base),
            (p1[0] + 0.08 * nx, p1[1] + 0.08 * ny, z_plinth_1),
            (p0[0] + 0.08 * nx, p0[1] + 0.08 * ny, z_plinth_0),
        ]
        mesh.quad('granite_dark', *plinth_pts)
        # Plinth top bevel
        mesh.quad(
            'granite_dark',
            (p0[0] + 0.08 * nx, p0[1] + 0.08 * ny, z_plinth_0),
            (p1[0] + 0.08 * nx, p1[1] + 0.08 * ny, z_plinth_1),
            (p1[0], p1[1], z_plinth_1 + 0.06),
            (p0[0], p0[1], z_plinth_0 + 0.06),
        )

        # Skip window bays on very short chamfer edges (< 3.5m), add clean rusticated quoins & cornice
        if L < 3.5:
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_gf_top, m='trim', height=0.45, proj=0.22, steps=2)
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_shaft_top, m='trim', height=0.65, proj=0.35, steps=3)
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_attic_top, m='trim', height=0.32, proj=0.22, steps=2)
            continue

        # Determine classical bay layout for this edge
        if idx == 2:
            # Drury Lane / Aldwych corner (4.48m): 1 grand columned corner entrance bay (The Delaunay)
            n_bays = 1
            margin_u = 0.65
        elif is_shell_corner:
            # 19.58m grand Aldwych/Kingsway centerpiece: 5 symmetrical classical bays
            n_bays = 5
            margin_u = 1.25
        elif idx in (3, 4):
            # Aldwych curved segments (~13m): 3 generous bays each
            n_bays = 3
            margin_u = 1.05
        elif is_kingsway:
            # 28.91m Kingsway facade: 5 monumental bays (center bay = main 1 Kingsway portal)
            n_bays = 5
            margin_u = 1.65
        elif is_drury_mixed:
            # 30.34m Drury Lane: 5 wide bays (north 2 brick/stone, south 3 retained stone)
            n_bays = 5
            margin_u = 1.65
        elif idx == 9:
            # 10.12m Kean Street: 2 wide bays
            n_bays = 2
            margin_u = 1.05
        else:
            # 22.31m Kean Street: 4 wide bays
            n_bays = 4
            margin_u = 1.35

        span = L - 2.0 * margin_u
        bay_w = span / n_bays
        win_w = min(bay_w * 0.58, 2.35)

        # 2. Horizontal classical string courses, main entablature & attic cornice
        if is_principal_stone or is_drury_mixed:
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_gf_top, m='trim', height=0.58, proj=0.36, steps=3)
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_mez_top, m='trim', height=0.36, proj=0.26, steps=2)
            mesh.cornice_band(
                ox, oy, dx, dy, nx, ny, 0.0, L, z_shaft_top,
                m='trim', height=0.95, proj=0.62 if is_principal_stone else 0.48,
                steps=3, dentils=(idx in (3, 4, 5)),
            )
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_attic_top, m='trim', height=0.42, proj=0.32, steps=2)
        else:
            # Cleaner contemporary-classical stone bands on Kean Street
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_gf_top, m='trim', height=0.42, proj=0.22, steps=2)
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_mez_top, m='trim', height=0.24, proj=0.16, steps=2)
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_shaft_top, m='trim', height=0.68, proj=0.36, steps=3)
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_attic_top, m='trim', height=0.30, proj=0.22, steps=2)

        # 3. Rusticated ground-floor horizontal ashlar bands on principal stone facades
        if is_principal_stone or is_drury_mixed:
            u_rust_start = 0.45 * L if is_drury_mixed else 0.0
            for rz in (zg_avg + 1.15, zg_avg + 2.05, zg_avg + 2.95, zg_avg + 3.85):
                if rz < z_gf_top - 0.35:
                    mesh.box_local('stone', ox, oy, dx, dy, nx, ny, u_rust_start, L, 0.0, 0.07, rz, rz + 0.14)

        # 4. Giant Order engaged pilasters / columns spanning Floors 2–5 (and flanking piers)
        for bi in range(n_bays + 1):
            up = margin_u + bi * bay_w
            is_end_pier = (bi == 0 or bi == n_bays)
            if is_principal_stone or (is_drury_mixed and up >= 0.43 * L):
                # Ground floor rusticated pier
                mesh.pilaster(
                    ox, oy, dx, dy, nx, ny, up, zg_avg + 0.70, z_gf_top,
                    width=0.78 if is_end_pier else 0.62, proj=0.18 if is_end_pier else 0.14,
                    m='stone', base_h=0.55, cap_h=0.35,
                )
                # Giant Order shaft pilaster (Floors 2–5)
                p_width = 0.86 if (is_shell_corner and is_end_pier) else (0.72 if is_end_pier else 0.56)
                p_proj = 0.32 if is_shell_corner else (0.26 if is_principal_stone else 0.18)
                mesh.pilaster(
                    ox, oy, dx, dy, nx, ny, up, z_ped_top, z_shaft_top,
                    width=p_width, proj=p_proj, m='trim', base_h=0.65, cap_h=0.75,
                )
                # Attic storey pilaster (Floor 6)
                mesh.pilaster(
                    ox, oy, dx, dy, nx, ny, up, z_cornice_top, z_attic_top,
                    width=p_width * 0.85, proj=p_proj * 0.7, m='trim', base_h=0.25, cap_h=0.28,
                )
            else:
                # Brick/stone pier articulation on Kean Street & north Drury Lane
                mesh.pilaster(
                    ox, oy, dx, dy, nx, ny, up, z_ped_top, z_shaft_top,
                    width=0.48, proj=0.10, m='stone_warm', base_h=0.30, cap_h=0.30,
                )

        # 5. Per-bay Ground Floor, Mezzanine, Shaft, Attic, and Roof Dormer Fenestration
        for bi in range(n_bays):
            uc = margin_u + (bi + 0.5) * bay_w
            u0 = uc - win_w * 0.5
            u1 = uc + win_w * 0.5
            t_along = uc / L
            z_g_here = zg0 + t_along * (zg1 - zg0)
            in_stone_zone = is_principal_stone or (is_drury_mixed and t_along >= 0.45)

            # --- GROUND FLOOR (Floor 0) ---
            gf_z0 = z_g_here + 0.55
            gf_z1 = z_gf_top - 0.55
            is_center_portal = (
                (is_shell_corner and bi == 2)
                or (is_kingsway and bi in (2, 3) and bi == 2)
                or (idx == 2 and bi == 0)
            )
            if is_center_portal:
                # Monumental recessed entrance portal with bronze canopy & warm glazed lobby
                pw = min(bay_w * 0.72, 2.85)
                pu0, pu1 = uc - pw * 0.5, uc + pw * 0.5
                mesh.recessed_window(
                    ox, oy, dx, dy, nx, ny, pu0, pu1, z_g_here + 0.05, gf_z1 + 0.15,
                    reveal_m='trim', frame_m='bronze', glass_m='window_warm',
                    sill_m='granite_dark', lintel_m='trim', recess=0.45,
                    mullions=2, transoms=1, sill_proj=0.18, lintel_h=0.32, lintel_proj=0.16,
                    keystone=True,
                )
                # Projecting bronze entrance canopy / marquee
                mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, pu0 - 0.25, pu1 + 0.25, 0.0, 1.15, gf_z1 - 0.85, gf_z1 - 0.55, top_m='lead')
                mesh.box_local('gold', ox, oy, dx, dy, nx, ny, pu0 - 0.20, pu1 + 0.20, 1.12, 1.19, gf_z1 - 0.80, gf_z1 - 0.62)
            elif is_delaunay_front or (is_drury_mixed and bi >= 3):
                # The Delaunay grand European café-restaurant tall windows & dark green awnings
                mesh.recessed_window(
                    ox, oy, dx, dy, nx, ny, u0 - 0.10, u1 + 0.10, gf_z0 + 0.15, gf_z1,
                    reveal_m='shopfront_dark', frame_m='bronze', glass_m='window_warm',
                    sill_m='granite_dark', lintel_m='trim', recess=0.30,
                    mullions=2, transoms=1, sill_proj=0.12, lintel_h=0.26, lintel_proj=0.10,
                    keystone=True,
                )
                # Iconic dark green sloped awning with brass valance bar
                mesh.box_local('leaf0', ox, oy, dx, dy, nx, ny, u0 - 0.16, u1 + 0.16, 0.0, 0.85, gf_z1 - 0.95, gf_z1 - 0.58)
                mesh.box_local('leaf0', ox, oy, dx, dy, nx, ny, u0 - 0.16, u1 + 0.16, 0.72, 0.88, gf_z1 - 1.16, gf_z1 - 0.92)
                mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, u0 - 0.16, u1 + 0.16, 0.85, 0.90, gf_z1 - 0.64, gf_z1 - 0.56)
            else:
                # Standard rusticated commercial ground-floor bay
                mesh.recessed_window(
                    ox, oy, dx, dy, nx, ny, u0, u1, gf_z0 + 0.25, gf_z1 - 0.10,
                    reveal_m='trim' if in_stone_zone else 'stone_warm',
                    frame_m='shopfront_dark', glass_m='pane',
                    sill_m='granite_dark', lintel_m='trim', recess=0.28,
                    mullions=2, transoms=1, sill_proj=0.12, lintel_h=0.24, lintel_proj=0.10,
                    keystone=in_stone_zone,
                )

            # --- FLOOR 1 (Mezzanine / Piano Nobile) ---
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny, u0, u1, z_band1_top + 0.55, z_mez_top - 0.45,
                reveal_m='trim' if in_stone_zone else 'stone_warm',
                frame_m='shopfront_dark', glass_m='pane',
                sill_m='trim', lintel_m='trim', recess=0.24,
                mullions=1, transoms=0, sill_proj=0.14, lintel_h=0.22, lintel_proj=0.10,
                keystone=in_stone_zone,
                balcony=(is_shell_corner or (idx in (2, 3, 4) and bi == 1)),
                iron_m='bronze',
            )

            # --- FLOORS 2, 3, 4, 5 (Giant Order Classical Shaft) ---
            for fi, (fz0, fz1) in enumerate(shaft_floors):
                wz0 = fz0 + 0.65
                wz1 = fz1 - 0.50
                ped_type = None
                if is_shell_corner and fi == 0 and bi == 2:
                    ped_type = 'triangular'
                elif is_principal_stone and fi == 0:
                    ped_type = 'cornice'

                mesh.recessed_window(
                    ox, oy, dx, dy, nx, ny, u0, u1, wz0, wz1,
                    reveal_m='trim' if in_stone_zone else 'stone_warm',
                    frame_m='shopfront_dark', glass_m='pane',
                    sill_m='trim', lintel_m='trim', recess=0.24,
                    mullions=1, transoms=0, sill_proj=0.14, lintel_h=0.20, lintel_proj=0.09,
                    keystone=(in_stone_zone and fi == 3),
                    pediment=ped_type,
                )
                # Decorative dark bronze spandrel panel linking shaft floors vertically
                if in_stone_zone and fi < 3:
                    mesh.box_local(
                        'bronze', ox, oy, dx, dy, nx, ny,
                        u0 + 0.14, u1 - 0.14, -0.02, 0.08,
                        fz1 - 0.34, fz1 + 0.44,
                    )

            # --- FLOOR 6 (Attic Storey behind Balustrade) ---
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny, u0 + 0.06, u1 - 0.06, z_cornice_top + 0.65, z_attic_top - 0.50,
                reveal_m='trim', frame_m='shopfront_dark', glass_m='pane',
                sill_m='trim', lintel_m='trim', recess=0.22,
                mullions=1, transoms=0, sill_proj=0.12, lintel_h=0.18, lintel_proj=0.08,
            )

            # Stone balustrade block / parapet dies along main cornice on principal facades
            if is_principal_stone:
                mesh.box_local('trim', ox, oy, dx, dy, nx, ny, u0 - 0.06, u1 + 0.06, 0.08, 0.34, z_cornice_top, z_cornice_top + 0.16)
                mesh.box_local('trim', ox, oy, dx, dy, nx, ny, u0 - 0.06, u1 + 0.06, 0.10, 0.32, z_cornice_top + 0.72, z_cornice_top + 0.88)
                for bk in range(3):
                    ub = u0 + (u1 - u0) * (bk + 0.5) / 3.0
                    mesh.box_local('stone', ox, oy, dx, dy, nx, ny, ub - 0.07, ub + 0.07, 0.14, 0.28, z_cornice_top + 0.16, z_cornice_top + 0.72)

            # --- FLOORS 7–8 (Mansard Dormer Windows aligned with bays) ---
            if not (is_shell_corner and bi == 2):
                # Dormer sits slightly inset on the mansard slope
                d_inset_x = ox - 0.45 * nx
                d_inset_y = oy - 0.45 * ny
                mesh.dormer_window(
                    d_inset_x, d_inset_y, dx, dy, nx, ny,
                    uc, z_parapet_top + 0.30,
                    width=min(win_w * 0.82, 1.55), height=1.85, depth=1.55,
                    cheek_m='lead', frame_m='shopfront_dark', glass_m='pane', roof_m='lead',
                )

        # 6. Monumental Crown Pediment / Attic Gable on Shell Corner (Edge 5) & Aldwych (Edge 3/4)
        if is_shell_corner:
            uc_mid = L * 0.5
            # Stepped Beaux-Arts stone pediment crowning the Aldwych/Kingsway gateway
            mesh.box_local('trim', ox, oy, dx, dy, nx, ny, uc_mid - 4.4, uc_mid + 4.4, -0.35, 0.36, z_parapet_top, z_parapet_top + 0.70)
            mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, uc_mid - 3.6, uc_mid + 3.6, -0.30, 0.28, z_parapet_top + 0.70, z_parapet_top + 1.65)
            mesh.box_local('trim', ox, oy, dx, dy, nx, ny, uc_mid - 2.6, uc_mid + 2.6, -0.25, 0.34, z_parapet_top + 1.65, z_parapet_top + 2.35)
            mesh.box_local('trim', ox, oy, dx, dy, nx, ny, uc_mid - 1.4, uc_mid + 1.4, -0.20, 0.30, z_parapet_top + 2.35, z_parapet_top + 2.95)
            # Decorative sculptural crest / cartouche
            mesh.box_local('gold', ox, oy, dx, dy, nx, ny, uc_mid - 0.55, uc_mid + 0.55, 0.25, 0.42, z_parapet_top + 0.95, z_parapet_top + 1.55)

    # 7. Sloped Mansard Roof (Floors 7–8: 47.25m to 50.95m)
    inner_mansard = mesh.mansard_roof(
        poly, z_eave=z_parapet_top, z_top=z_mansard_top,
        inset=2.05, slope_m='slate_dark', cap_m='gravel',
        parapet_m='trim', parapet_h=0.55,
    )

    # 8. Floors 9–10: Setback Rooftop Penthouse Ring framing a Landscaped Courtyard (Sidell Gibson 2011)
    if inner_mansard is not None and not inner_mansard.is_empty and inner_mansard.area > 120.0:
        pent_outer = inner_mansard.buffer(-1.85, join_style=2)
        if pent_outer.geom_type != 'Polygon':
            pent_outer = max(pent_outer.geoms, key=lambda g: g.area)
        pent_outer = sh.orient_polygons(pent_outer)

        # Courtyard opening in center of the setback penthouse floor
        court_poly = pent_outer.buffer(-5.20, join_style=2)
        if not court_poly.is_empty and court_poly.area > 30.0:
            if court_poly.geom_type != 'Polygon':
                court_poly = max(court_poly.geoms, key=lambda g: g.area)
            pent_ring = pent_outer.difference(court_poly)
            mesh.extrude_polygon_walls('stone_warm', pent_ring, z_mansard_top, z_pent_top)
            mesh.cap_polygon('lead', pent_ring, z_pent_top)

            # Setback penthouse roof coping & continuous bronze-mullioned glazing band
            pent_pts = list(pent_outer.exterior.coords)
            for a, b in zip(pent_pts, pent_pts[1:]):
                L = hypot(b[0] - a[0], b[1] - a[1])
                if L < 3.0:
                    continue
                dx, dy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
                nx, ny = dy, -dx
                # Skip north edge closest to party wall
                if ny > 0.85:
                    continue
                # Continuous bronze fascia at penthouse roof
                mesh.box_local('bronze', a[0], a[1], dx, dy, nx, ny, 0.0, L, -0.05, 0.25, z_pent_top - 0.22, z_pent_top + 0.08)
                n_pb = max(1, int((L - 1.6) / 5.2))
                pw = (L - 1.6) / n_pb
                for k in range(n_pb):
                    u0 = 0.8 + k * pw + 0.30
                    u1 = 0.8 + (k + 1) * pw - 0.30
                    mesh.recessed_window(
                        a[0], a[1], dx, dy, nx, ny, u0, u1, z_mansard_top + 0.35, z_pent_top - 0.35,
                        reveal_m='bronze', frame_m='shopfront_dark', glass_m='glass_clear',
                        sill_m='trim', lintel_m='bronze', recess=0.16,
                        mullions=1, transoms=0, sill_proj=0.08, lintel_h=0.12, lintel_proj=0.06,
                    )

            # Landscaped rooftop courtyard garden inside the penthouse ring
            mesh.cap_polygon('plaza_warm', court_poly, z_mansard_top + 0.12)
            lawn_patch = court_poly.buffer(-1.2, join_style=2)
            if not lawn_patch.is_empty and lawn_patch.area > 6.0:
                mesh.cap_polygon('lawn', lawn_patch, z_mansard_top + 0.18)

            # Signature Central Domed Octagonal Penthouse Pavilion (rises to ~55.3m, matching lidar_p95=55.3)
            c_pt = court_poly.representative_point()
            _octagonal_pavilion(
                mesh,
                cx=c_pt.x, cy=c_pt.y,
                z_base=z_mansard_top + 0.15,
                radius=4.15,
                drum_h=2.15,
                dome_h=1.35,
            )
        else:
            mesh.extrude_polygon_walls('stone_warm', pent_outer, z_mansard_top, z_pent_top)
            mesh.cap_polygon('lead', pent_outer, z_pent_top)
            c_pt = pent_outer.representative_point()
            _octagonal_pavilion(mesh, c_pt.x, c_pt.y, z_pent_top, radius=3.8, drum_h=1.8, dome_h=1.4)

    # 9. Classical Stone Chimney Stacks & Screened Rooftop Plant Enclosure near North Party Wall
    # Two grand Portland stone chimney stacks on the north/west wing
    mesh.chimney_stack(-12.5, 338.8, z_mansard_top - 0.3, l=2.6, w=1.05, h=3.2, ang=0.0, body_m='stone_warm', cap_m='trim', pot_m='terracotta', n_pots=3)
    mesh.chimney_stack(3.2, 338.8, z_mansard_top - 0.3, l=2.6, w=1.05, h=3.2, ang=0.0, body_m='stone_warm', cap_m='trim', pot_m='terracotta', n_pots=3)
    mesh.chimney_stack(-40.5, 319.5, z_mansard_top - 0.3, l=2.2, w=0.95, h=2.8, ang=-0.96, body_m='brick', cap_m='trim', pot_m='terracotta', n_pots=3)

    # Screened acoustic plant louver enclosure tucked back near the north party wall
    mesh.block('steel', -4.5, 336.5, z_pent_top, 7.5, 3.2, 1.05, ang=0.0, top='lead')
    mesh.block('lead', -4.5, 336.5, z_pent_top + 1.05, 7.7, 3.4, 0.14, ang=0.0)

    return mesh.to_payload()
