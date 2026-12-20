"""Refined 3D architectural model for Building #8: 190 Strand (North Strand-Fronting Block).

Real building: 190 Strand (Gladstone House / Clement House northern Strand frontage),
London WC2R 1AB, designed by GRID Architects for St Edward / Berkeley (completed 2017).
Style: Contemporary Classical / Beaux-Arts inspired Portland stone & warm sandstone
7-storey main elevation with 2-storey bronze-filigree veiled slate mansard roof.

Key architectural features modeled:
- Dark granite plinth grounded cleanly to sloped Strand / Milford Lane / courtyard levels
- Tall ground-floor active retail & dining colonnade with recessed dark shopfronts,
  bronze transom/mullion glazing, rusticated Portland stone piers, and grand Strand portal
- 5-storey classical stone shaft (Storeys 2-6) with layered Portland stone piers,
  giant-order pilasters, deeply recessed French-window bays, stone sills/lintels/pediments,
  and signature laser-cut bronze filigree Juliet balconies & balustrades
- Storey 7 attic floor framed by paired pilasters beneath a deep stepped dentil cornice
  and classical stone-and-bronze parapet balustrade
- 2-storey mansard roof (roof:levels=2) in dark slate with projecting bronze filigree
  vertical ribs, 3D recessed dormer/loggia bays, stepped penthouse setback, glazed roof
  lantern, and louvred plant enclosure
- Clean unperforated south party wall respecting edge['is_party_wall']
"""
from __future__ import annotations

from math import atan2, hypot
import shapely.geometry as sg
import shapely as sh

from refined_buildings.common import ArchMesh


def _filigree_balcony(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z0: float,
    stone_m: str = 'trim', metal_m: str = 'bronze',
    proj: float = 0.44, rail_h: float = 0.92,
) -> None:
    """Build a projecting stone balcony slab with 190 Strand bronze filigree balustrade."""
    w = u1 - u0
    if w < 0.5:
        return
    # Stone balcony slab & bracketed soffit
    mesh.box_local(stone_m, ox, oy, dx, dy, nx, ny, u0 - 0.14, u1 + 0.14, -0.02, proj, z0 - 0.16, z0 + 0.02)
    mesh.box_local(stone_m, ox, oy, dx, dy, nx, ny, u0 - 0.08, u0 + 0.10, 0.0, proj * 0.72, z0 - 0.32, z0 - 0.16)
    mesh.box_local(stone_m, ox, oy, dx, dy, nx, ny, u1 - 0.10, u1 + 0.08, 0.0, proj * 0.72, z0 - 0.32, z0 - 0.16)

    # Top and bottom bronze rails (front + side returns)
    rd0, rd1 = proj - 0.07, proj - 0.01
    mesh.box_local(metal_m, ox, oy, dx, dy, nx, ny, u0 - 0.12, u1 + 0.12, rd0, rd1, z0 + rail_h - 0.06, z0 + rail_h)
    mesh.box_local(metal_m, ox, oy, dx, dy, nx, ny, u0 - 0.12, u1 + 0.12, rd0, rd1, z0 + 0.05, z0 + 0.11)
    # Side return rails
    mesh.box_local(metal_m, ox, oy, dx, dy, nx, ny, u0 - 0.12, u0 - 0.06, 0.0, rd1, z0 + rail_h - 0.06, z0 + rail_h)
    mesh.box_local(metal_m, ox, oy, dx, dy, nx, ny, u1 + 0.06, u1 + 0.12, 0.0, rd1, z0 + rail_h - 0.06, z0 + rail_h)

    # Vertical bronze filigree fins / stanchions (crisp architectural rhythm)
    n_fins = max(3, min(7, int(w / 0.34)))
    for k in range(n_fins + 1):
        ub = (u0 - 0.08) + (w + 0.16) * k / n_fins
        half_t = 0.026 if (k == 0 or k == n_fins) else 0.018
        mesh.box_local(metal_m, ox, oy, dx, dy, nx, ny, ub - half_t, ub + half_t, rd0 + 0.01, rd1 - 0.01, z0 + 0.02, z0 + rail_h - 0.04)


def _shopfront_bay(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z_base: float, z_ground: float, z_top: float,
    is_portal: bool = False,
) -> None:
    """Build a recessed ground-floor retail shopfront or grand Strand entrance portal."""
    w = u1 - u0
    if w < 0.8:
        return
    recess = 0.42 if is_portal else 0.30
    # Deep stone reveals flanking the bay
    mesh.box_local('stone', ox, oy, dx, dy, nx, ny, u0, u0 + 0.14, -recess, 0.04, z_base, z_top)
    mesh.box_local('stone', ox, oy, dx, dy, nx, ny, u1 - 0.14, u1, -recess, 0.04, z_base, z_top)
    # Stone lintel & fascia over bay
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, u0 - 0.06, u1 + 0.06, -recess, 0.10, z_top - 0.42, z_top)
    # Recessed dark shopfront fascia sign band
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u0 + 0.12, u1 - 0.12, -recess + 0.08, -0.02, z_top - 0.92, z_top - 0.42)
    mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, u0 + 0.12, u1 - 0.12, -0.04, 0.03, z_top - 0.96, z_top - 0.90)

    if is_portal:
        # Grand Strand entrance portal: granite threshold, bronze double doors, tall transom fanlight
        z_thresh = z_ground + 0.04
        mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, u0 + 0.08, u1 - 0.08, -recess, 0.24, z_base, z_thresh)
        # Bronze portal canopy projecting over entrance
        mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, u0 - 0.24, u1 + 0.24, -0.05, 0.88, z_top - 1.15, z_top - 0.95)
        mesh.box_local('glass_clear', ox, oy, dx, dy, nx, ny, u0 - 0.16, u1 + 0.16, 0.05, 0.80, z_top - 0.96, z_top - 0.91)
        # Recessed glass & bronze door assembly
        gd = -recess + 0.06
        mesh.box_local('glass_clear', ox, oy, dx, dy, nx, ny, u0 + 0.16, u1 - 0.16, gd - 0.03, gd, z_thresh, z_top - 0.94)
        # Bronze door stiles & transom bar
        um = 0.5 * (u0 + u1)
        mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, um - 0.04, um + 0.04, gd, gd + 0.07, z_thresh, z_top - 0.94)
        mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, u0 + 0.14, u1 - 0.14, gd, gd + 0.07, z_thresh + 2.45, z_thresh + 2.55)
        mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, u0 + 0.14, u0 + 0.22, gd, gd + 0.07, z_thresh, z_top - 0.94)
        mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, u1 - 0.22, u1 - 0.14, gd, gd + 0.07, z_thresh, z_top - 0.94)
    else:
        # Dark granite stallriser grounded cleanly into slope
        z_sill = max(z_ground + 0.58, 11.25)
        mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, u0 + 0.08, u1 - 0.08, -recess, 0.08, z_base, z_sill)
        # Recessed shopfront glazing
        gd = -recess + 0.06
        mesh.box_local('glass_clear', ox, oy, dx, dy, nx, ny, u0 + 0.16, u1 - 0.16, gd - 0.03, gd, z_sill, z_top - 0.94)
        # Dark bronze/metal shopfront mullions & transom
        mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u0 + 0.14, u1 - 0.14, gd, gd + 0.06, z_sill, z_sill + 0.08)
        mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u0 + 0.14, u1 - 0.14, gd, gd + 0.06, z_top - 1.55, z_top - 1.47)
        if w > 1.7:
            um = 0.5 * (u0 + u1)
            mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, um - 0.03, um + 0.03, gd, gd + 0.06, z_sill, z_top - 0.94)


def _mansard_tier_with_party_wall(
    mesh: ArchMesh,
    poly: sg.Polygon,
    party_edge_indices: set[int],
    z_lo: float,
    z_hi: float,
    inset: float,
    slope_m: str = 'slate_dark',
    cap_m: str = 'lead',
) -> sg.Polygon:
    """Build a sloped mansard tier while keeping party-wall edges vertical/clean (no outward overhang)."""
    poly = sh.orient_polygons(poly)
    inner = poly.buffer(-inset, join_style=2)
    if inner.is_empty or inner.area < 4.0:
        mesh.cap_polygon(cap_m, poly, z_lo)
        return poly

    inner_poly = inner if inner.geom_type == 'Polygon' else max(inner.geoms, key=lambda g: g.area)
    inner_poly = sh.orient_polygons(inner_poly)
    inner_line = inner_poly.exterior

    pts = list(poly.exterior.coords)
    for idx, (a, b) in enumerate(zip(pts, pts[1:])):
        pa = inner_line.interpolate(inner_line.project(sg.Point(a)))
        pb = inner_line.interpolate(inner_line.project(sg.Point(b)))
        m = 'stone_dark' if idx in party_edge_indices else slope_m
        mesh.face(m, [(a[0], a[1], z_lo), (b[0], b[1], z_lo), (pb.x, pb.y, z_hi), (pa.x, pa.y, z_hi)])

    mesh.cap_polygon(cap_m, inner_poly, z_hi)
    return inner_poly


def build_refined(spec: dict) -> list:
    mesh = ArchMesh(spec['label'])

    poly_spec = spec['polygons'][0]
    ext_pts = [tuple(p) for p in poly_spec['exterior']]
    poly = sh.orient_polygons(sg.Polygon(ext_pts))
    edges = poly_spec['edges']

    # Vertical datum anchored to ground min and LiDAR p75 (39.66m) / p95 (40.23m)
    z_g_min = float(spec['z_ground_min'])   # 10.65
    z_base = z_g_min - 0.60                 # 10.05 (grounded cleanly below lowest street)
    z_gf_top = 15.65                        # Tall 5.0m ground-floor active retail & portal
    z_entab1_top = 16.20                    # First-floor classical entablature / string course

    # Storeys 2-6 (5 main classical stone storeys, 3.0m each -> 16.20 to 31.20)
    shaft_floors = [
        (16.20, 19.35),  # Storey 2 (Piano Nobile - slightly taller 3.15m)
        (19.35, 22.35),  # Storey 3
        (22.35, 25.35),  # Storey 4
        (25.35, 28.35),  # Storey 5
        (28.35, 31.25),  # Storey 6
    ]
    z_shaft_top = 31.25
    # Storey 7 (Attic stone storey below main dentil cornice -> 31.25 to 34.10)
    z_eave = 34.10

    # 2-storey mansard roof (roof:levels = 2 -> 34.10 to 39.60, matching lidar_p75=39.66)
    z_mansard_mid = 36.95
    z_mansard_top = 39.60

    # 1. Core extruded building masonry shell (from z_base to z_eave)
    # Build edge-by-edge so party wall gets clean masonry and street walls get warm Portland stone
    party_edge_indices = {i for i, e in enumerate(edges) if e.get('is_party_wall', False)}

    for idx, e in enumerate(edges):
        x0, y0 = e['p0']
        x1, y1 = e['p1']
        if e.get('is_party_wall', False):
            # Clean unperforated party wall masonry
            mesh.quad('stone_dark', (x0, y0, z_base), (x1, y1, z_base), (x1, y1, z_eave), (x0, y0, z_eave))
        else:
            # Ground-floor dark granite base strip + warm Portland stone shaft
            mesh.quad('granite_dark', (x0, y0, z_base), (x1, y1, z_base), (x1, y1, z_g_min + 0.55), (x0, y0, z_g_min + 0.55))
            mesh.quad('stone_warm', (x0, y0, z_g_min + 0.55), (x1, y1, z_g_min + 0.55), (x1, y1, z_eave), (x0, y0, z_eave))

    # Ground-floor underside cap & eave deck cap (closes shell cleanly)
    mesh.cap_polygon('stone_dark', poly, z_base)

    # Identify the primary Strand edges (north-facing curved frontage, edges with normal.y > 0.8)
    strand_edge_indices = [
        i for i, e in enumerate(edges)
        if not e.get('is_party_wall', False) and e['normal'][1] > 0.8
    ]
    # Pick the longest Strand edge for the grand central entrance portal
    portal_edge_idx = max(strand_edge_indices, key=lambda i: edges[i]['length']) if strand_edge_indices else -1

    # 2. Facade architectural articulation on all non-party edges
    for idx, e in enumerate(edges):
        if e.get('is_party_wall', False):
            continue

        ox, oy = e['p0']
        dx, dy = e['dir']
        nx, ny = e['normal']
        L = float(e['length'])
        zg0 = float(e.get('z_ground_0', z_g_min))
        zg1 = float(e.get('z_ground_1', z_g_min))
        is_strand = idx in strand_edge_indices
        is_milford = e.get('nearest_street') == 'Milford Lane'
        is_primary = is_strand or is_milford

        # Compute classical bay layout along edge
        margin = 0.85 if L > 10.0 else 0.65
        usable = L - 2.0 * margin
        if usable < 1.8:
            continue
        target_pitch = 3.15 if is_primary else 3.65
        n_bays = max(2, int(round(usable / target_pitch)))
        pitch = usable / n_bays
        bay_w = min(2.05 if is_primary else 1.85, pitch * 0.62)

        # Corner / edge-end rusticated stone piers (keep inset slightly at corners to avoid ugly spikes)
        for u_pier in (0.38, L - 0.38):
            mesh.pilaster(ox, oy, dx, dy, nx, ny, u_pier, z_base, z_gf_top, width=0.68, proj=0.16, m='stone', base_h=0.55, cap_h=0.35)
            mesh.pilaster(ox, oy, dx, dy, nx, ny, u_pier, z_entab1_top, z_shaft_top, width=0.62, proj=0.18, m='trim', base_h=0.40, cap_h=0.42)
            mesh.pilaster(ox, oy, dx, dy, nx, ny, u_pier, z_shaft_top, z_eave - 0.35, width=0.58, proj=0.16, m='trim', base_h=0.25, cap_h=0.30)

        # Horizontal classical entablatures, string courses, and main dentil cornice
        # Ground-floor plinth moulding
        mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, 0.0, L, -0.02, 0.12, z_base, max(zg0, zg1) + 0.32)
        # First-floor entablature cornice (between Ground Floor and Piano Nobile)
        mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_gf_top, m='trim', height=0.55, proj=0.32, steps=2, dentils=False)
        # Subtle bronze shadow-line accent beneath 1st-floor cornice
        mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, 0.1, L - 0.1, 0.0, 0.14, z_gf_top - 0.08, z_gf_top)

        # Intermediate stone string course above Storey 5 (at z=28.35)
        mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, 28.25, m='trim', height=0.26, proj=0.22, steps=2, dentils=False)
        # Bold classical entablature below Storey 7 attic (at z=31.15)
        mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_shaft_top - 0.15, m='trim', height=0.40, proj=0.34, steps=2, dentils=False)

        # Grand stepped main classical cornice with dentils at eave (z = 33.65 .. 34.15)
        mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_eave - 0.45, m='trim', height=0.50, proj=0.48, steps=3, dentils=is_primary)

        # Classical parapet wall & bronze balustrade rail above eave (z = 34.10 .. 34.90)
        mesh.box_local('trim', ox, oy, dx, dy, nx, ny, 0.0, L, -0.34, 0.06, z_eave, z_eave + 0.52)
        mesh.box_local('stone', ox, oy, dx, dy, nx, ny, 0.0, L, -0.38, 0.12, z_eave + 0.52, z_eave + 0.66)
        mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, 0.15, L - 0.15, -0.10, 0.02, z_eave + 0.84, z_eave + 0.92)

        # Ground-floor bays + intermediate rusticated piers
        for b in range(n_bays):
            uc = margin + (b + 0.5) * pitch
            u0 = uc - bay_w * 0.52
            u1 = uc + bay_w * 0.52
            z_g_local = zg0 + (zg1 - zg0) * (uc / L)
            is_portal = (idx == portal_edge_idx and b == n_bays // 2)

            _shopfront_bay(
                mesh, ox, oy, dx, dy, nx, ny,
                u0, u1, z_base, z_g_local, z_gf_top - 0.05,
                is_portal=is_portal,
            )

            # Intermediate classical piers between bays (Ground + Giant-order Shaft + Attic)
            if b < n_bays - 1:
                u_mid = margin + (b + 1.0) * pitch
                mesh.pilaster(ox, oy, dx, dy, nx, ny, u_mid, z_base, z_gf_top, width=0.52, proj=0.14, m='stone', base_h=0.45, cap_h=0.30)
                # Rusticated horizontal stone banding on ground-floor piers
                for rz in (12.15, 13.05, 13.95, 14.85):
                    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, u_mid - 0.30, u_mid + 0.30, 0.0, 0.18, rz, rz + 0.14)
                # Giant-order layered Portland stone pilaster spanning Storeys 2-6
                mesh.pilaster(ox, oy, dx, dy, nx, ny, u_mid, z_entab1_top, z_shaft_top - 0.15, width=0.48, proj=0.16, m='trim', base_h=0.35, cap_h=0.38)
                # Attic pilaster on Storey 7
                mesh.pilaster(ox, oy, dx, dy, nx, ny, u_mid, z_shaft_top + 0.25, z_eave - 0.45, width=0.46, proj=0.14, m='trim', base_h=0.22, cap_h=0.26)

            # Upper-floor windows: Storeys 2-6
            for fi, (fz0, fz1) in enumerate(shaft_floors):
                fh = fz1 - fz0
                wz0 = fz0 + (0.28 if (is_primary and fi in (0, 2, 4)) else 0.58)
                wz1 = fz1 - 0.42
                wu0 = uc - bay_w * 0.46
                wu1 = uc + bay_w * 0.46

                # Subtle warm interior glow on select bays for architectural depth
                glass_m = 'window_warm' if ((idx + b * 3 + fi * 5) % 9 == 0) else 'pane'
                ped = 'triangular' if (fi == 0 and is_strand and b % 2 == 0) else ('cornice' if (fi == 0 and is_primary) else None)

                mesh.recessed_window(
                    ox, oy, dx, dy, nx, ny,
                    wu0, wu1, wz0, wz1,
                    reveal_m='stone',
                    frame_m='bronze',
                    glass_m=glass_m,
                    sill_m='trim',
                    lintel_m='trim',
                    recess=0.26 if is_primary else 0.20,
                    mullions=1,
                    transoms=1,
                    sill_proj=0.13,
                    lintel_h=0.22 if fi == 0 else 0.18,
                    lintel_proj=0.10,
                    keystone=(fi == 0 and is_primary),
                    pediment=ped,
                    balcony=False,
                )

                # Signature 190 Strand laser-cut bronze filigree balconies on Piano Nobile & rhythmic upper bays
                if is_primary and (fi == 0 or (fi in (2, 4) and (b % 2 == 0 or is_strand))):
                    _filigree_balcony(
                        mesh, ox, oy, dx, dy, nx, ny,
                        wu0, wu1, wz0,
                        stone_m='trim', metal_m='bronze',
                        proj=0.44 if fi == 0 else 0.34,
                        rail_h=0.90,
                    )

            # Storey 7 (Attic floor below main cornice)
            awz0 = z_shaft_top + 0.55
            awz1 = z_eave - 0.62
            wu0 = uc - bay_w * 0.44
            wu1 = uc + bay_w * 0.44
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny,
                wu0, wu1, awz0, awz1,
                reveal_m='stone',
                frame_m='bronze',
                glass_m='window_warm' if ((idx + b) % 7 == 0) else 'pane',
                sill_m='trim',
                lintel_m='trim',
                recess=0.22,
                mullions=1,
                transoms=1,
                sill_proj=0.11,
                lintel_h=0.14,
                lintel_proj=0.07,
                keystone=False,
                pediment=None,
                balcony=False,
            )

    # 3. 2-Storey Signature Mansard Roof (roof:levels = 2) with Bronze Filigree Veil & Dormers
    # Tier 1 mansard: z_eave (34.10) -> z_mansard_mid (36.95), inset 0.95m
    mid_poly = _mansard_tier_with_party_wall(
        mesh, poly, party_edge_indices,
        z_eave, z_mansard_mid, inset=0.95,
        slope_m='slate_dark', cap_m='lead',
    )

    # Tier 2 mansard (penthouse setback): z_mansard_mid (36.95) -> z_mansard_top (39.60), inset additional 1.35m
    top_poly = _mansard_tier_with_party_wall(
        mesh, mid_poly, party_edge_indices,
        z_mansard_mid, z_mansard_top, inset=1.35,
        slope_m='slate_dark', cap_m='lead',
    )

    # 4. Mansard Dormer Windows & Signature Bronze Filigree Roof Veil along exposed slopes
    # Tier 1 dormers + bronze filigree vertical ribs (GRID Architects signature detail)
    for idx, e in enumerate(edges):
        if e.get('is_party_wall', False):
            continue
        ox, oy = e['p0']
        dx, dy = e['dir']
        nx, ny = e['normal']
        L = float(e['length'])
        is_primary = (idx in strand_edge_indices) or (e.get('nearest_street') == 'Milford Lane')

        margin = 1.25 if L > 10.0 else 1.05
        usable = L - 2.0 * margin
        if usable < 2.2:
            continue
        pitch = 3.25 if is_primary else 3.85
        n_dorm = max(2, int(round(usable / pitch)))
        actual_pitch = usable / n_dorm

        # Anchor dormers slightly back from outer wall plane along mansard slope
        slope_ox = ox - 0.52 * nx
        slope_oy = oy - 0.52 * ny

        # Continuous bronze filigree fascia band at mansard mid-cornice
        mesh.box_local('bronze', slope_ox, slope_oy, dx, dy, nx, ny, 0.3, L - 0.3, -0.52, -0.34, z_mansard_mid - 0.14, z_mansard_mid + 0.08)

        for d_i in range(n_dorm):
            uc = margin + (d_i + 0.5) * actual_pitch
            mesh.dormer_window(
                slope_ox, slope_oy, dx, dy, nx, ny,
                uc=uc, z0=z_eave + 0.55,
                width=1.45 if is_primary else 1.30,
                height=1.80, depth=1.15,
                cheek_m='lead', frame_m='bronze',
                glass_m='window_warm' if ((idx + d_i) % 5 == 0) else 'pane',
                roof_m='bronze',
            )
            # Vertical bronze filigree veil ribs between dormers
            if is_primary and d_i < n_dorm - 1:
                u_rib = margin + (d_i + 1.0) * actual_pitch
                mesh.box_local('bronze', slope_ox, slope_oy, dx, dy, nx, ny, u_rib - 0.06, u_rib + 0.06, -0.15, 0.10, z_eave + 0.50, z_mansard_mid - 0.10)

    # Tier 2 penthouse dormers along mid_poly exposed edges (facing Strand & Milford Lane)
    mid_pts = list(mid_poly.exterior.coords)
    for idx, (a, b) in enumerate(zip(mid_pts, mid_pts[1:])):
        if idx in party_edge_indices:
            continue
        vx, vy = b[0] - a[0], b[1] - a[1]
        L2 = hypot(vx, vy)
        if L2 < 4.5:
            continue
        dx2, dy2 = vx / L2, vy / L2
        nx2, ny2 = dy2, -dx2
        # Only place penthouse dormers on Strand / Milford / West exposed slopes
        slope2_ox = a[0] - 0.65 * nx2
        slope2_oy = a[1] - 0.65 * ny2
        n_p = max(1, int(round((L2 - 2.4) / 4.2)))
        step2 = (L2 - 2.4) / max(1, n_p)
        for k in range(n_p):
            uc = 1.2 + (k + 0.5) * step2
            mesh.dormer_window(
                slope2_ox, slope2_oy, dx2, dy2, nx2, ny2,
                uc=uc, z0=z_mansard_mid + 0.35,
                width=1.55, height=1.55, depth=1.10,
                cheek_m='lead', frame_m='bronze',
                glass_m='pane', roof_m='lead',
            )

    # 5. Roofscape Details on Flat Lead Roof Deck (z = 39.60, staying <= 40.30 matching lidar_p95=40.23)
    if not top_poly.is_empty and top_poly.area > 30.0:
        # Roof perimeter coping
        coping_in = top_poly.buffer(-0.32, join_style=2)
        if not coping_in.is_empty:
            coping_ring = top_poly.difference(coping_in)
            mesh.extrude_polygon_walls('lead', coping_ring, z_mansard_top - 0.05, z_mansard_top + 0.28)
            mesh.cap_polygon('lead', coping_ring, z_mansard_top + 0.28)

        # Compute orientation aligned with south party wall for clean roof equipment alignment
        p_edge = edges[1]
        ang = atan2(p_edge['dir'][1], p_edge['dir'][0])
        rp = top_poly.representative_point()
        cx, cy = rp.x, rp.y

        # Glazed architectural roof lantern / skylight near center of top deck (top at 40.18m)
        if top_poly.contains(sg.Point(cx, cy)):
            mesh.block('bronze', cx, cy, z_mansard_top, 6.2, 2.8, 0.32, ang, top='skylight')
            mesh.block('skylight', cx, cy, z_mansard_top + 0.32, 5.4, 2.1, 0.24, ang, top='skylight')
            # Bronze skylight ridge & cross ribs
            mesh.block('bronze', cx, cy, z_mansard_top + 0.54, 5.5, 0.14, 0.08, ang)

        # Louvred bronze/lead mechanical plant screen offset cleanly along roof axis (top at 40.25m)
        px = cx + 9.0 * p_edge['dir'][0]
        py = cy + 9.0 * p_edge['dir'][1]
        if top_poly.buffer(-1.2).contains(sg.Point(px, py)):
            mesh.block('lead', px, py, z_mansard_top, 6.5, 3.2, 0.65, ang, top='gravel')
            mesh.block('bronze', px, py, z_mansard_top + 0.55, 6.7, 3.4, 0.10, ang)

        # Secondary low roof access bulkhead on west side (top at 40.22m)
        bx = cx - 9.5 * p_edge['dir'][0]
        by = cy - 9.5 * p_edge['dir'][1]
        if top_poly.buffer(-1.2).contains(sg.Point(bx, by)):
            mesh.block('lead', bx, by, z_mansard_top, 4.4, 2.6, 0.60, ang, top='lead')
            mesh.block('bronze', bx, by, z_mansard_top + 0.52, 4.6, 2.8, 0.08, ang)

    return mesh.to_payload()
