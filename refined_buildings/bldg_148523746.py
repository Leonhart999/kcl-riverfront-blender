"""Refined architectural 3D model for Building #15 (OSM ID: 148523746).

Real-world building: Wellington House, 125-130 Strand, London WC2R 0AP.
Location: Corner of Strand, Lancaster Place, and Savoy Street, immediately north
of Brettenham House, within the Savoy Conservation Area (Duchy of Lancaster Estate).
Style: Interwar (late 1920s / early 1930s) Stripped Classical / Neo-Classical
Portland stone commercial office building with dark granite plinth, ground-floor
retail shopfronts, giant-order pilasters, stepped dentilled main cornice, and a
set-back top-floor attic/mansard pavilion with wraparound roof terrace.
"""
from __future__ import annotations

from math import atan2, hypot
import shapely as sh
from shapely.geometry import Polygon

from refined_buildings.common import ArchMesh


def _edge_frame(edge: dict) -> tuple[float, float, float, float, float, float, float]:
    """Return (ox, oy, dx, dy, nx, ny, length) for a spec edge."""
    ox, oy = float(edge['p0'][0]), float(edge['p0'][1])
    dx, dy = float(edge['dir'][0]), float(edge['dir'][1])
    nx, ny = float(edge['normal'][0]), float(edge['normal'][1])
    length = float(edge['length'])
    return ox, oy, dx, dy, nx, ny, length


def _z_ground_at(edge: dict, u: float) -> float:
    """Linearly interpolate ground elevation along an edge at parameter u."""
    length = max(1e-6, float(edge['length']))
    t = max(0.0, min(1.0, u / length))
    return float(edge['z_ground_0']) * (1.0 - t) + float(edge['z_ground_1']) * t


def _compute_bays(length: float, margin: float = 0.72, target_pitch: float = 3.55,
                  win_ratio: float = 0.54) -> list[tuple[float, float, float]]:
    """Return list of (u0, u1, uc) window bay spans along an edge of given length."""
    usable = length - 2.0 * margin
    if usable < 1.35:
        if length >= 2.2:
            w = min(1.65, length * 0.52)
            uc = 0.5 * length
            return [(uc - 0.5 * w, uc + 0.5 * w, uc)]
        return []
    n_bays = max(1, int(round(usable / target_pitch)))
    pitch = usable / n_bays
    win_w = max(1.15, min(2.05, pitch * win_ratio))
    bays: list[tuple[float, float, float]] = []
    for i in range(n_bays):
        uc = margin + (i + 0.5) * pitch
        bays.append((uc - 0.5 * win_w, uc + 0.5 * win_w, uc))
    return bays


def _build_shopfront_bay(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float,
    z_floor: float, z_head: float,
    is_entrance: bool = False,
) -> None:
    """Build a 3D recessed dark-bronze/granite ground-floor retail shopfront or portal."""
    w = u1 - u0
    if w < 1.1:
        return

    recess = 0.34 if is_entrance else 0.24
    # Polished dark granite stallriser (or recessed threshold for main entrance)
    if not is_entrance:
        mesh.box_local(
            'granite_dark', ox, oy, dx, dy, nx, ny,
            u0 - 0.04, u1 + 0.04, -recess, 0.08, z_floor - 0.35, z_floor + 0.68,
        )
        # Bronze sill rail atop stallriser
        mesh.box_local(
            'bronze', ox, oy, dx, dy, nx, ny,
            u0 - 0.02, u1 + 0.02, -recess + 0.04, 0.10, z_floor + 0.68, z_floor + 0.76,
        )
        z_glaze_lo = z_floor + 0.76
    else:
        # Entrance stone step & bronze threshold
        mesh.box_local(
            'granite_dark', ox, oy, dx, dy, nx, ny,
            u0 - 0.08, u1 + 0.08, -recess, 0.22, z_floor - 0.35, z_floor + 0.14,
        )
        # Projecting Art Deco / classical bronze entrance canopy
        mesh.box_local(
            'shopfront_dark', ox, oy, dx, dy, nx, ny,
            u0 - 0.25, u1 + 0.25, -0.02, 0.78, z_head - 0.52, z_head - 0.26,
            top_m='lead',
        )
        mesh.box_local(
            'bronze', ox, oy, dx, dy, nx, ny,
            u0 - 0.27, u1 + 0.27, 0.74, 0.82, z_head - 0.50, z_head - 0.28,
        )
        z_glaze_lo = z_floor + 0.14

    # Dark shopfront surround jambs & head fascia
    jt = 0.12
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u0, u0 + jt, -recess, 0.06, z_floor, z_head)
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u1 - jt, u1, -recess, 0.06, z_floor, z_head)
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u0 - 0.04, u1 + 0.04, -recess, 0.11, z_head - 0.58, z_head)
    # Bronze fascia trim strip
    mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, u0 - 0.05, u1 + 0.05, 0.08, 0.14, z_head - 0.60, z_head - 0.52)
    mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, u0 - 0.05, u1 + 0.05, 0.08, 0.14, z_head - 0.06, z_head + 0.02)

    # Recessed shopfront glazing (warm interior glow on retail / entrance)
    z_glaze_hi = z_head - 0.60
    if z_glaze_hi > z_glaze_lo + 0.5:
        gd = -recess + 0.05
        glass_m = 'window_warm' if is_entrance else 'glass_clear'
        mesh.box_local(
            glass_m, ox, oy, dx, dy, nx, ny,
            u0 + jt * 0.8, u1 - jt * 0.8, gd - 0.04, gd, z_glaze_lo, z_glaze_hi,
        )
        # Fine bronze mullions and upper fanlight transom
        z_transom = z_glaze_hi - 0.58
        if z_transom > z_glaze_lo + 0.8:
            mesh.box_local(
                'bronze', ox, oy, dx, dy, nx, ny,
                u0 + jt, u1 - jt, gd, gd + 0.07, z_transom - 0.03, z_transom + 0.03,
            )
        n_mull = 2 if w > 2.1 else 1
        for k in range(1, n_mull + 1):
            um = u0 + w * k / (n_mull + 1)
            mesh.box_local(
                'bronze', ox, oy, dx, dy, nx, ny,
                um - 0.025, um + 0.025, gd, gd + 0.07, z_glaze_lo, z_glaze_hi,
            )


def _build_rusticated_pier(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    uc: float, width: float, z0: float, z1: float,
    proj: float = 0.14,
) -> None:
    """Build a horizontally rusticated Portland stone pier with recessed mortar channels."""
    hw = width * 0.5
    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, uc - hw, uc + hw, -0.02, proj * 0.55, z0, z1)
    course_h = 0.56
    z = z0 + 0.08
    while z + course_h - 0.08 < z1:
        mesh.box_local(
            'stone', ox, oy, dx, dy, nx, ny,
            uc - hw - 0.02, uc + hw + 0.02, proj * 0.45, proj, z, z + course_h - 0.09,
        )
        z += course_h


def build_refined(spec: dict) -> list:
    """Generate high-detail Cycles-ready mesh payload for Wellington House (148523746)."""
    mesh = ArchMesh(spec['label'])

    poly_spec = spec['polygons'][0]
    ext_pts = [(float(p[0]), float(p[1])) for p in poly_spec['exterior']]
    poly = sh.orient_polygons(Polygon(ext_pts))
    edges = poly_spec['edges']

    # Vertical datum & storey schedule (grounded cleanly below z_ground_min)
    z_base = float(spec['z_ground_min']) - 0.60  # 2.22 m
    z_strand = 12.80                              # Strand pavement level (~12.4 - 12.95 m)
    z_gf_top = 17.20                              # Ground floor (4.40 m)
    z_f1_top = 20.80                              # 1st floor / piano nobile (3.60 m)
    # 2nd-5th floors: 4 storeys x 3.45 m = 13.80 m -> 34.60 m
    shaft_floors = [
        (20.80, 24.25),
        (24.25, 27.70),
        (27.70, 31.15),
        (31.15, 34.60),
    ]
    z_cornice = 34.60                             # Main stepped classical cornice with dentils
    z_attic_top = 38.20                           # 6th floor attic storey (3.60 m)
    z_parapet_top = 39.25                         # Street-facing stone parapet & coping
    z_penthouse_eave = 41.35                      # Set-back 7th-floor penthouse vertical wall top
    z_penthouse_top = 42.40                       # Mansard collar / flat lead roof (matches lidar_p75=42.21)

    # Identify party-wall adjacency for each edge so cornices never poke past party walls
    n_edges = len(edges)
    party_flags = [bool(e['is_party_wall']) for e in edges]

    # 1. Core extruded masonry shell (from z_base to z_attic_top)
    # Use clean Portland stone on street walls, plain weathered stone on party walls
    for idx, edge in enumerate(edges):
        ox, oy, dx, dy, nx, ny, L = _edge_frame(edge)
        p0 = (ox, oy)
        p1 = (ox + L * dx, oy + L * dy)
        if party_flags[idx]:
            # Clean party wall: lower dark masonry + upper plain stone render, zero windows/protrusions
            mesh.quad('stone_dark', (p0[0], p0[1], z_base), (p1[0], p1[1], z_base),
                      (p1[0], p1[1], z_strand), (p0[0], p0[1], z_strand))
            mesh.quad('stone_warm', (p0[0], p0[1], z_strand), (p1[0], p1[1], z_strand),
                      (p1[0], p1[1], z_attic_top), (p0[0], p0[1], z_attic_top))
        else:
            # Street/exposed wall shell divided into plinth, ground, shaft, attic bands
            mesh.quad('stone_warm', (p0[0], p0[1], z_base), (p1[0], p1[1], z_base),
                      (p1[0], p1[1], z_gf_top), (p0[0], p0[1], z_gf_top))
            mesh.quad('stone', (p0[0], p0[1], z_gf_top), (p1[0], p1[1], z_gf_top),
                      (p1[0], p1[1], z_attic_top), (p0[0], p0[1], z_attic_top))

    # 2. Architectural facade articulation on all non-party-wall edges
    lower_ground_levels = [
        (5.40, 8.90),
        (8.90, 12.60),
    ]

    for idx, edge in enumerate(edges):
        if party_flags[idx]:
            continue

        ox, oy, dx, dy, nx, ny, L = _edge_frame(edge)
        if L < 0.60:
            continue

        prev_party = party_flags[(idx - 1) % n_edges]
        next_party = party_flags[(idx + 1) % n_edges]
        u_trim_0 = 0.14 if prev_party else 0.0
        u_trim_1 = L - (0.14 if next_party else 0.0)

        street = edge.get('nearest_street', '')
        is_strand_or_corner = (street == 'Strand') or (idx in (8, 9, 10, 11, 12))
        zg0, zg1 = float(edge['z_ground_0']), float(edge['z_ground_1'])

        # 2a. Sloped dark granite plinth tracking the terrain along the street
        n_plinth_segs = max(1, int(round(L / 4.0)))
        for s in range(n_plinth_segs):
            su0 = u_trim_0 + (u_trim_1 - u_trim_0) * s / n_plinth_segs
            su1 = u_trim_0 + (u_trim_1 - u_trim_0) * (s + 1) / n_plinth_segs
            z_local = max(_z_ground_at(edge, su0), _z_ground_at(edge, su1))
            z_plinth_top = min(z_strand + 0.55, z_local + 0.65)
            mesh.box_local(
                'granite_dark', ox, oy, dx, dy, nx, ny,
                su0, su1, -0.02, 0.14, z_base, z_plinth_top,
            )

        # Compute regular window bays for this edge
        if L >= 11.0:
            bays = _compute_bays(L, margin=0.85, target_pitch=3.55, win_ratio=0.54)
        elif L >= 3.2:
            bays = _compute_bays(L, margin=0.55, target_pitch=3.40, win_ratio=0.52)
        else:
            bays = []

        # 2b. Lower-ground / sloped basement storeys (exposed on Lancaster Place & Savoy Place south)
        if min(zg0, zg1) < z_strand - 1.8 and bays:
            for lg_i, (z0_lg, z1_lg) in enumerate(lower_ground_levels):
                # Subtle rusticated stone horizontal band between lower-ground levels
                for b_i, (u0, u1, uc) in enumerate(bays):
                    z_loc_max = max(_z_ground_at(edge, u0), _z_ground_at(edge, u1))
                    if z0_lg + 0.55 >= z_loc_max + 0.35:
                        mesh.recessed_window(
                            ox, oy, dx, dy, nx, ny,
                            u0, u1, z0_lg + 0.55, z1_lg - 0.55,
                            reveal_m='stone_dark', frame_m='iron',
                            glass_m='pane' if (b_i + lg_i) % 3 else 'window_warm',
                            sill_m='trim', lintel_m='trim',
                            recess=0.26, mullions=1, transoms=1,
                            sill_proj=0.14, lintel_h=0.22, lintel_proj=0.10,
                            keystone=True,
                        )
                    elif z1_lg > z_loc_max + 0.40:
                        # Partially exposed rusticated masonry band above granite plinth
                        mesh.box_local(
                            'stone_warm', ox, oy, dx, dy, nx, ny,
                            u0 - 0.2, u1 + 0.2, -0.02, 0.10, z_loc_max + 0.45, z1_lg,
                        )

        # 2c. Strand-level ground floor (z_strand .. z_gf_top):
        # Shopfronts on Strand & curved NE corner + upper Lancaster Place / Savoy Street
        if bays:
            # Rusticated piers between bays and at ends
            pier_positions = [u_trim_0 + 0.36]
            for i in range(len(bays) - 1):
                pier_positions.append(0.5 * (bays[i][1] + bays[i + 1][0]))
            pier_positions.append(u_trim_1 - 0.36)

            for up in pier_positions:
                z_loc = _z_ground_at(edge, up)
                z_pier_lo = max(z_base + 0.4, min(z_strand, z_loc + 0.55))
                _build_rusticated_pier(
                    mesh, ox, oy, dx, dy, nx, ny,
                    up, width=0.68, z0=z_pier_lo, z1=z_gf_top, proj=0.16,
                )

            for b_i, (u0, u1, uc) in enumerate(bays):
                z_loc_avg = _z_ground_at(edge, uc)
                if is_strand_or_corner or z_loc_avg >= z_strand - 2.0:
                    # Principal corner entrance on Edge 8/9 (NE curved corner) or centre of Strand
                    is_ent = (idx in (8, 9)) or (idx == 11 and b_i == len(bays) // 2)
                    _build_shopfront_bay(
                        mesh, ox, oy, dx, dy, nx, ny,
                        u0 - 0.18, u1 + 0.18,
                        z_strand, z_gf_top - 0.18,
                        is_entrance=is_ent,
                    )
                else:
                    # Elevated commercial windows overlooking lower Lancaster Place / Savoy Place
                    mesh.recessed_window(
                        ox, oy, dx, dy, nx, ny,
                        u0, u1, z_strand + 0.65, z_gf_top - 0.55,
                        reveal_m='stone_dark', frame_m='shopfront_dark',
                        glass_m='pane' if b_i % 2 else 'window_warm',
                        sill_m='trim', lintel_m='trim',
                        recess=0.25, mullions=2, transoms=1,
                        sill_proj=0.15, lintel_h=0.24, lintel_proj=0.10,
                        keystone=True,
                    )
        elif L >= 1.4:
            # Narrow chamfered corner (e.g. Edge 12 at Strand / Savoy Street): rusticated corner quoin pier
            _build_rusticated_pier(
                mesh, ox, oy, dx, dy, nx, ny,
                0.5 * L, width=L * 0.72, z0=z_strand, z1=z_gf_top, proj=0.14,
            )

        # 2d. Projecting entablature / string course above ground floor (z = z_gf_top)
        mesh.cornice_band(
            ox, oy, dx, dy, nx, ny,
            u_trim_0, u_trim_1, z_gf_top - 0.05,
            m='trim', height=0.42, proj=0.32, steps=2, dentils=False,
        )

        # 2e. 1st Floor (Piano Nobile: z_gf_top .. z_f1_top) with balconies on principal Strand & corner bays
        if bays:
            for b_i, (u0, u1, uc) in enumerate(bays):
                has_balcony = is_strand_or_corner or (idx == 7 and b_i in (1, 3, 5))
                mesh.recessed_window(
                    ox, oy, dx, dy, nx, ny,
                    u0, u1, z_gf_top + 0.58, z_f1_top - 0.48,
                    reveal_m='stone_dark', frame_m='iron',
                    glass_m='window_warm' if (b_i + idx) % 3 == 0 else 'pane',
                    sill_m='trim', lintel_m='trim',
                    recess=0.26, mullions=2, transoms=1,
                    sill_proj=0.16, lintel_h=0.24, lintel_proj=0.11,
                    keystone=True,
                    pediment='cornice' if is_strand_or_corner else None,
                    balcony=has_balcony,
                    iron_m='bronze',
                )

        # Secondary belt course above 1st floor (z = z_f1_top)
        mesh.cornice_band(
            ox, oy, dx, dy, nx, ny,
            u_trim_0, u_trim_1, z_f1_top - 0.04,
            m='trim', height=0.28, proj=0.22, steps=2, dentils=False,
        )

        # 2f. Main Shaft (2nd to 5th Floors: z_f1_top .. z_cornice)
        # Giant-order classical Portland stone pilasters rising full height of the 4-storey shaft
        if bays:
            shaft_piers = [u_trim_0 + 0.34]
            for i in range(len(bays) - 1):
                shaft_piers.append(0.5 * (bays[i][1] + bays[i + 1][0]))
            shaft_piers.append(u_trim_1 - 0.34)
            for up in shaft_piers:
                mesh.pilaster(
                    ox, oy, dx, dy, nx, ny,
                    up, z_f1_top + 0.24, z_cornice - 0.05,
                    width=0.62, proj=0.20, m='trim', base_h=0.45, cap_h=0.52,
                )

            # Windows + decorative recessed bronze/stone spandrel panels between floors
            for fl_i, (zf0, zf1) in enumerate(shaft_floors):
                for b_i, (u0, u1, uc) in enumerate(bays):
                    # Recessed bronze-trimmed spandrel panel below sill on upper shaft floors
                    if fl_i > 0:
                        mesh.box_local(
                            'stone_dark', ox, oy, dx, dy, nx, ny,
                            u0 + 0.06, u1 - 0.06, -0.05, 0.05, zf0 - 0.18, zf0 + 0.42,
                        )
                        mesh.box_local(
                            'bronze', ox, oy, dx, dy, nx, ny,
                            u0 + 0.14, u1 - 0.14, 0.02, 0.07, zf0 + 0.02, zf0 + 0.26,
                        )
                    glass_m = 'window_warm' if (fl_i * 5 + b_i * 3 + idx) % 4 == 0 else 'pane'
                    mesh.recessed_window(
                        ox, oy, dx, dy, nx, ny,
                        u0, u1, zf0 + 0.56, zf1 - 0.44,
                        reveal_m='stone_dark', frame_m='iron',
                        glass_m=glass_m,
                        sill_m='trim', lintel_m='trim',
                        recess=0.24, mullions=1, transoms=1,
                        sill_proj=0.14, lintel_h=0.20, lintel_proj=0.09,
                        keystone=(fl_i == 0),
                    )
        elif L >= 1.4:
            # Corner pilaster treatment on narrow NW chamfer
            mesh.pilaster(
                ox, oy, dx, dy, nx, ny,
                0.5 * L, z_f1_top + 0.24, z_cornice - 0.05,
                width=L * 0.60, proj=0.18, m='trim', base_h=0.45, cap_h=0.52,
            )

        # 2g. Bold stepped main classical cornice with dentils at z = z_cornice
        mesh.cornice_band(
            ox, oy, dx, dy, nx, ny,
            u_trim_0, u_trim_1, z_cornice - 0.05,
            m='trim', height=0.62, proj=0.52, steps=3,
            dentils=(L >= 3.2),
        )

        # 2h. 6th Floor Attic Storey (z_cornice + 0.57 .. z_attic_top)
        if bays:
            for up in shaft_piers:
                mesh.pilaster(
                    ox, oy, dx, dy, nx, ny,
                    up, z_cornice + 0.57, z_attic_top,
                    width=0.56, proj=0.15, m='stone_warm', base_h=0.22, cap_h=0.24,
                )
            for b_i, (u0, u1, uc) in enumerate(bays):
                mesh.recessed_window(
                    ox, oy, dx, dy, nx, ny,
                    u0 + 0.06, u1 - 0.06, z_cornice + 1.05, z_attic_top - 0.42,
                    reveal_m='stone_dark', frame_m='iron',
                    glass_m='window_warm' if (b_i + idx) % 3 == 1 else 'pane',
                    sill_m='trim', lintel_m='trim',
                    recess=0.22, mullions=1, transoms=1,
                    sill_proj=0.12, lintel_h=0.18, lintel_proj=0.08,
                )

        # 2i. Crowning attic cornice + stone parapet wall with coping & balustrade accents
        mesh.cornice_band(
            ox, oy, dx, dy, nx, ny,
            u_trim_0, u_trim_1, z_attic_top - 0.05,
            m='trim', height=0.34, proj=0.32, steps=2, dentils=False,
        )
        # Solid stone parapet piers & coping up to z_parapet_top
        mesh.box_local(
            'stone', ox, oy, dx, dy, nx, ny,
            u_trim_0, u_trim_1, -0.34, 0.04, z_attic_top + 0.25, z_parapet_top - 0.14,
        )
        mesh.box_local(
            'trim', ox, oy, dx, dy, nx, ny,
            u_trim_0, u_trim_1, -0.38, 0.10, z_parapet_top - 0.14, z_parapet_top,
        )
        # Subtle bronze terrace guardrail rising slightly above parapet coping on street sides
        if L >= 3.2:
            mesh.box_local(
                'bronze', ox, oy, dx, dy, nx, ny,
                u_trim_0 + 0.25, u_trim_1 - 0.25, -0.20, -0.14, z_parapet_top + 0.34, z_parapet_top + 0.40,
            )
            n_posts = max(2, int(round(L / 2.2)))
            for k in range(n_posts + 1):
                up = (u_trim_0 + 0.25) + (u_trim_1 - u_trim_0 - 0.50) * k / n_posts
                mesh.box_local(
                    'iron', ox, oy, dx, dy, nx, ny,
                    up - 0.025, up + 0.025, -0.19, -0.15, z_parapet_top, z_parapet_top + 0.36,
                )

    # 3. Roof Terrace Deck & Set-Back 7th-Floor Penthouse / Mansard Pavilion
    # Cap main footprint at z_attic_top as paved roof terrace (matches Banyards "top floor with a terrace")
    mesh.cap_polygon('york', poly, z_attic_top + 0.25)

    # Set-back pavilion polygon inset 1.95 m from outer walls to form wraparound terrace
    pent_poly = poly.buffer(-1.95, join_style=2)
    if pent_poly.geom_type != 'Polygon':
        pent_poly = max(pent_poly.geoms, key=lambda g: g.area)
    pent_poly = sh.orient_polygons(pent_poly)

    # Extrude penthouse walls from terrace deck (z_attic_top + 0.25) to z_penthouse_eave
    mesh.extrude_polygon_walls('stone_warm', pent_poly, z_attic_top + 0.25, z_penthouse_eave)

    # Add glazed terrace doors / penthouse windows on street-facing sides of penthouse
    p_coords = list(pent_poly.exterior.coords)
    for pa, pb in zip(p_coords, p_coords[1:]):
        vx, vy = pb[0] - pa[0], pb[1] - pa[1]
        seg_l = hypot(vx, vy)
        if seg_l < 2.2:
            continue
        sdx, sdy = vx / seg_l, vy / seg_l
        snx, sny = sdy, -sdx  # CCW exterior -> outward normal
        # Skip south-facing party-wall side (normal pointing strongly -Y)
        if sny < -0.75:
            continue
        p_bays = _compute_bays(seg_l, margin=0.65, target_pitch=3.20, win_ratio=0.58)
        for u0, u1, uc in p_bays:
            mesh.recessed_window(
                pa[0], pa[1], sdx, sdy, snx, sny,
                u0, u1, z_attic_top + 0.65, z_penthouse_eave - 0.35,
                reveal_m='stone_dark', frame_m='iron', glass_m='glass_clear',
                sill_m='trim', lintel_m='trim',
                recess=0.18, mullions=1, transoms=1,
                sill_proj=0.10, lintel_h=0.16, lintel_proj=0.07,
            )

    # Sloped dark slate mansard crown atop penthouse up to z_penthouse_top (42.40 m)
    top_poly = mesh.mansard_roof(
        pent_poly,
        z_eave=z_penthouse_eave,
        z_top=z_penthouse_top,
        inset=0.85,
        slope_m='slate_dark',
        cap_m='lead',
        parapet_m='trim',
        parapet_h=0.22,
    )

    # Add dormers on the longer street-facing slopes of the mansard crown
    for pa, pb in zip(p_coords, p_coords[1:]):
        vx, vy = pb[0] - pa[0], pb[1] - pa[1]
        seg_l = hypot(vx, vy)
        if seg_l < 6.0:
            continue
        sdx, sdy = vx / seg_l, vy / seg_l
        snx, sny = sdy, -sdx
        if sny < -0.75:
            continue
        n_dorm = max(1, int(seg_l // 5.5))
        for k in range(n_dorm):
            uc = (k + 0.5) * seg_l / n_dorm
            mesh.dormer_window(
                pa[0], pa[1], sdx, sdy, snx, sny,
                uc, z_penthouse_eave + 0.05,
                width=1.25, height=0.92, depth=0.88,
                cheek_m='lead', frame_m='iron', glass_m='pane', roof_m='lead',
            )

    # 4. Authentic Roofscape: Central Glass Roof Lantern, Plant Enclosure, Chimney Stacks
    cx, cy = top_poly.centroid.x, top_poly.centroid.y
    # Align roof features with the main East Lancaster Place facade axis
    east_edge = edges[7]
    ang_main = atan2(float(east_edge['dir'][1]), float(east_edge['dir'][0]))

    # 4a. Central raised roof skylight / lantern (z = 42.40 .. 43.42 m)
    mesh.block('lead', cx, cy + 2.2, z_penthouse_top, 5.4, 3.6, 0.42, ang=ang_main)
    mesh.block('skylight', cx, cy + 2.2, z_penthouse_top + 0.42, 4.9, 3.1, 0.48, ang=ang_main)
    mesh.block('iron', cx, cy + 2.2, z_penthouse_top + 0.90, 5.05, 0.14, 0.12, ang=ang_main)
    for offset_u in (-1.5, 0.0, 1.5):
        mesh.block('iron', cx + offset_u * 0.02, cy + 2.2 + offset_u, z_penthouse_top + 0.42,
                   0.10, 3.18, 0.52, ang=ang_main)

    # 4b. Discreet set-back lift motor / mechanical plant housing on south-west core (z = 42.40 .. 43.65 m)
    mesh.block('stone_dark', cx - 2.6, cy - 4.2, z_penthouse_top, 4.8, 4.2, 1.15, ang=ang_main, top='lead')
    mesh.block('trim', cx - 2.6, cy - 4.2, z_penthouse_top + 1.15, 5.0, 4.4, 0.14, ang=ang_main, top='lead')

    # 4c. Two traditional Portland stone / dark-brick chimney stacks with terracotta pots along south core
    mesh.chimney_stack(
        cx + 3.4, cy - 6.8, z_penthouse_top - 0.10,
        l=2.1, w=0.90, h=1.35, ang=ang_main,
        body_m='stone_warm', cap_m='trim', pot_m='terracotta', n_pots=3,
    )
    mesh.chimney_stack(
        cx - 4.2, cy - 7.0, z_penthouse_top - 0.10,
        l=1.9, w=0.85, h=1.25, ang=ang_main,
        body_m='brick_dark', cap_m='trim', pot_m='terracotta', n_pots=3,
    )

    return mesh.to_payload()
