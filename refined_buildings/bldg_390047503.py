"""Refined architectural 3D model for Building #5 (OSM ID: 390047503).

Real-world building: 190 Strand — Temple House / Gladstone House (Arundel Street block),
City of Westminster, London WC2R (51.512096, -0.113767).
Architect: GRID Architects for St Edward Homes (Berkeley Group), completed 2017.
Style: Contemporary Neo-Classical / Beaux-Arts-inspired luxury residential block in warm
Portland/sandstone ashlar with dark granite plinth, double-height rusticated base,
giant-order classical pilasters, recessed bronze-framed glazing, signature laser-cut
bronze Juliet balconies, deep dentil cornice, and two stepped zinc/glazed penthouse
roof storeys with perimeter terraces and roof lantern.
"""
from __future__ import annotations

from math import atan2, hypot
import shapely.geometry as sg
import shapely as sh

from refined_buildings.common import ArchMesh


def _offset_polygon_selective(
    edges: list[dict],
    inset_exposed: float,
    inset_party: float = 0.0,
) -> sg.Polygon:
    """Inset polygon edges selectively: exposed edges by inset_exposed, party walls by inset_party."""
    n = len(edges)
    orig = sh.orient_polygons(sg.Polygon([e['p0'] for e in edges]))
    lines = []
    for e in edges:
        off = inset_party if e['is_party_wall'] else inset_exposed
        nx, ny = e['normal']
        px, py = e['p0'][0] - off * nx, e['p0'][1] - off * ny
        qx, qy = e['p1'][0] - off * nx, e['p1'][1] - off * ny
        dx, dy = e['dir']
        lines.append((px, py, qx, qy, dx, dy))

    pts = []
    for i in range(n):
        x1, y1, qx1, qy1, dx1, dy1 = lines[(i - 1) % n]
        x2, y2, _, _, dx2, dy2 = lines[i]
        det = dx1 * dy2 - dy1 * dx2
        if abs(det) < 0.25:
            # Nearly parallel / collinear split edge: emit clean perpendicular jog
            pts.append((qx1, qy1))
            if hypot(x2 - qx1, y2 - qy1) > 1e-3:
                pts.append((x2, y2))
        else:
            rx, ry = x2 - x1, y2 - y1
            t = (rx * dy2 - ry * dx2) / det
            pts.append((x1 + t * dx1, y1 + t * dy1))

    poly = sg.Polygon(pts)
    if not poly.is_valid:
        poly = poly.buffer(0)
    poly = poly.intersection(orig)
    if poly.geom_type != 'Polygon':
        poly = max((g for g in getattr(poly, 'geoms', []) if g.geom_type == 'Polygon'), key=lambda g: g.area)
    if poly.is_empty or poly.area < 4.0:
        poly = orig.buffer(-min(inset_exposed, 1.0), join_style=2)
    return sh.orient_polygons(poly)


def _edge_frame(edge: dict) -> tuple[float, float, float, float, float, float, float]:
    ox, oy = edge['p0']
    dx, dy = edge['dir']
    nx, ny = edge['normal']
    length = edge['length']
    return ox, oy, dx, dy, nx, ny, length


def _build_facade_wall_with_openings(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    length: float,
    z_bot: float, z_top: float,
    bays: list[tuple[float, float]],
    win_z0: float, win_z1: float,
    wall_m: str,
    skin_depth: float = 0.30,
) -> None:
    """Build a true 3D stone facade skin (d = -skin_depth .. 0) with cut-out window apertures."""
    # Lower spandrel (below window sill)
    if win_z0 > z_bot + 0.02:
        mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny, 0.0, length, -skin_depth, 0.0, z_bot, win_z0)
    # Upper spandrel (above window head)
    if z_top > win_z1 + 0.02:
        mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny, 0.0, length, -skin_depth, 0.0, win_z1, z_top)
    # Vertical piers between window bays
    cursor = 0.0
    for u0, u1 in bays:
        if u0 > cursor + 0.02:
            mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny, cursor, u0, -skin_depth, 0.0, win_z0, win_z1)
        cursor = max(cursor, u1)
    if length > cursor + 0.02:
        mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny, cursor, length, -skin_depth, 0.0, win_z0, win_z1)


def _compute_bays(
    length: float,
    n_bays: int,
    end_margin_0: float,
    end_margin_1: float,
    win_ratio: float = 0.56,
) -> list[tuple[float, float]]:
    """Compute symmetric window bay intervals (u0, u1) along an edge."""
    usable = length - end_margin_0 - end_margin_1
    if usable < 1.5 or n_bays < 1:
        return []
    pitch = usable / n_bays
    win_w = min(2.35, max(1.15, pitch * win_ratio))
    bays = []
    for i in range(n_bays):
        uc = end_margin_0 + (i + 0.5) * pitch
        bays.append((uc - win_w * 0.5, uc + win_w * 0.5))
    return bays


def _build_ground_podium_edge(
    mesh: ArchMesh,
    edge: dict,
    prev_party: bool,
    next_party: bool,
    z_base: float,
    z_podium_top: float,
    n_bays: int,
    is_main_street: bool,
    skin_depth: float = 0.30,
) -> None:
    """Build sloped granite plinth, rusticated sandstone ground-floor podium, and portals."""
    ox, oy, dx, dy, nx, ny, L = _edge_frame(edge)
    zg0 = edge['z_ground_0']
    zg1 = edge['z_ground_1']

    # Respect party-wall corners (no overhang past party-wall junctions)
    u_ext0 = 0.06 if prev_party else -0.06
    u_ext1 = L - 0.06 if next_party else L + 0.06

    # 1. Stepped dark granite plinth following sloped ground from z_base to zg(u) + 0.85
    n_steps = max(4, int(L / 4.2))
    for i in range(n_steps):
        u0 = L * i / n_steps
        u1 = L * (i + 1) / n_steps
        um = 0.5 * (u0 + u1)
        zg_m = zg0 + (zg1 - zg0) * (um / L)
        z_plinth_top = max(z_base + 0.8, zg_m + 0.85)
        mesh.box_local(
            'granite_dark', ox, oy, dx, dy, nx, ny,
            u0, u1, -skin_depth, 0.14, z_base, z_plinth_top,
        )
        # Bevelled granite plinth cap
        mesh.box_local(
            'stone_dark', ox, oy, dx, dy, nx, ny,
            u0, u1, 0.0, 0.17, z_plinth_top, z_plinth_top + 0.12,
        )

    # 2. Ground-floor bays (recessed bronze-framed residential/lobby portals & arched-feel tall openings)
    m0 = 1.65 if not prev_party else 1.85
    m1 = 1.65 if not next_party else 1.85
    bays = _compute_bays(L, n_bays, m0, m1, win_ratio=0.58)

    # Build rusticated ground-floor facade skin around tall ground openings
    # Each bay's sill adapts to local sloped ground
    z_lintel = z_podium_top - 0.95
    # Upper ground-floor spandrel band
    mesh.box_local('stone', ox, oy, dx, dy, nx, ny, 0.0, L, -skin_depth, 0.0, z_lintel, z_podium_top)

    cursor = 0.0
    for idx, (u0, u1) in enumerate(bays):
        # Solid pier from cursor to u0
        if u0 > cursor + 0.02:
            mesh.box_local('stone', ox, oy, dx, dy, nx, ny, cursor, u0, -skin_depth, 0.0, z_base, z_lintel)
        um = 0.5 * (u0 + u1)
        zg_local = zg0 + (zg1 - zg0) * (um / L)

        # Center bay on Arundel Street is the main recessed residential entrance lobby
        is_entrance = is_main_street and (idx == n_bays // 2)
        if is_entrance:
            z_op0 = max(z_base + 0.4, zg_local - 0.15)
        else:
            z_op0 = max(z_base + 0.8, zg_local + 0.95)

        # Lower spandrel under window bay down to z_base
        if z_op0 > z_base + 0.02:
            mesh.box_local('stone', ox, oy, dx, dy, nx, ny, u0, u1, -skin_depth, 0.0, z_base, z_op0)

        # Recessed ground-floor glazing / entrance portal
        w = u1 - u0
        recess = 0.42 if is_entrance else 0.28
        # Dark stone reveal lining
        jt = 0.09
        mesh.box_local('stone_dark', ox, oy, dx, dy, nx, ny, u0, u0 + jt, -recess, 0.04, z_op0, z_lintel)
        mesh.box_local('stone_dark', ox, oy, dx, dy, nx, ny, u1 - jt, u1, -recess, 0.04, z_op0, z_lintel)
        mesh.box_local('stone_dark', ox, oy, dx, dy, nx, ny, u0, u1, -recess, 0.04, z_lintel - jt, z_lintel)

        # Glazing & bronze mullion/transom screen
        gd = -recess + 0.05
        glass_m = 'window_warm' if is_entrance else 'glass_clear'
        mesh.box_local(glass_m, ox, oy, dx, dy, nx, ny, u0 + jt, u1 - jt, gd - 0.03, gd, z_op0 + 0.06, z_lintel - jt)
        # Bronze outer frame & transom bar
        mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, u0 + jt, u0 + jt + 0.07, gd, gd + 0.07, z_op0, z_lintel - jt)
        mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, u1 - jt - 0.07, u1 - jt, gd, gd + 0.07, z_op0, z_lintel - jt)
        z_transom = z_lintel - 1.05
        if z_transom > z_op0 + 1.2:
            mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, u0 + jt, u1 - jt, gd, gd + 0.08, z_transom - 0.04, z_transom + 0.04)
        # Vertical bronze mullions
        n_mull = 2 if w > 2.0 else 1
        for k in range(1, n_mull + 1):
            um_bar = u0 + w * k / (n_mull + 1)
            mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, um_bar - 0.03, um_bar + 0.03, gd, gd + 0.07, z_op0, z_lintel - jt)

        # Projecting stone sill & lintel
        if not is_entrance:
            mesh.box_local('trim', ox, oy, dx, dy, nx, ny, u0 - 0.10, u1 + 0.10, -0.04, 0.16, z_op0 - 0.15, z_op0 + 0.02)
        else:
            # Projecting bronze entrance canopy over main Arundel Street lobby
            mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, u0 - 0.35, u1 + 0.35, -0.02, 1.15, z_transom - 0.08, z_transom + 0.12)
            # Flanking classical entrance columns/pilasters
            mesh.pilaster(ox, oy, dx, dy, nx, ny, u0 - 0.28, z_op0, z_podium_top - 0.15, width=0.46, proj=0.26, m='trim')
            mesh.pilaster(ox, oy, dx, dy, nx, ny, u1 + 0.28, z_op0, z_podium_top - 0.15, width=0.46, proj=0.26, m='trim')

        # Heavy ground-floor lintel with keystone
        mesh.box_local('trim', ox, oy, dx, dy, nx, ny, u0 - 0.12, u1 + 0.12, -0.02, 0.14, z_lintel, z_lintel + 0.32)
        mesh.box_local('trim', ox, oy, dx, dy, nx, ny, um - 0.16, um + 0.16, 0.0, 0.22, z_lintel - 0.06, z_lintel + 0.44)

        cursor = u1

    if L > cursor + 0.02:
        mesh.box_local('stone', ox, oy, dx, dy, nx, ny, cursor, L, -skin_depth, 0.0, z_base, z_lintel)

    # 3. Rusticated ashlar piers & horizontal rustication channels on podium piers
    pier_centers = [0.75]
    for i in range(len(bays) - 1):
        pier_centers.append(0.5 * (bays[i][1] + bays[i + 1][0]))
    pier_centers.append(L - 0.75)

    for idx_p, uc in enumerate(pier_centers):
        if idx_p == 0 and prev_party:
            uc = 0.85
        if idx_p == len(pier_centers) - 1 and next_party:
            uc = L - 0.85
        pw = 0.95 if idx_p in (0, len(pier_centers) - 1) else 0.68
        zg_p = zg0 + (zg1 - zg0) * (uc / L)
        z_rust_lo = max(z_base + 1.0, zg_p + 0.95)
        # Rusticated ashlar blocks stacked vertically with recessed joints
        z_cur = z_rust_lo
        course_h = 0.56
        gap = 0.07
        while z_cur + course_h <= z_podium_top - 0.25:
            mesh.box_local(
                'stone', ox, oy, dx, dy, nx, ny,
                uc - pw * 0.5, uc + pw * 0.5,
                0.0, 0.11,
                z_cur, z_cur + course_h - gap,
            )
            z_cur += course_h

    # 4. Ground-floor entablature / projecting belt cornice at z_podium_top
    mesh.cornice_band(
        ox, oy, dx, dy, nx, ny,
        u_ext0, u_ext1, z_podium_top - 0.12,
        m='trim', height=0.44, proj=0.34, steps=3, dentils=False,
    )


def _build_upper_facade_edge(
    mesh: ArchMesh,
    edge: dict,
    prev_party: bool,
    next_party: bool,
    z_podium_top: float,
    floor_h: float,
    n_floors: int,
    n_bays: int,
    is_main_street: bool,
    skin_depth: float = 0.30,
) -> float:
    """Build Levels 2..7 warm sandstone classical facade with giant pilasters, filigree balconies & dentil cornice."""
    ox, oy, dx, dy, nx, ny, L = _edge_frame(edge)
    u_ext0 = 0.06 if prev_party else -0.06
    u_ext1 = L - 0.06 if next_party else L + 0.06

    m0 = 1.65 if not prev_party else 1.85
    m1 = 1.65 if not next_party else 1.85
    bays = _compute_bays(L, n_bays, m0, m1, win_ratio=0.56)

    z_eave = z_podium_top + n_floors * floor_h

    for fl in range(n_floors):
        z_fl0 = z_podium_top + fl * floor_h
        z_fl1 = z_fl0 + floor_h
        is_piano_nobile = (fl == 0)
        is_attic = (fl == n_floors - 1)

        if is_piano_nobile:
            win_z0 = z_fl0 + 0.42
            win_z1 = z_fl1 - 0.58
        elif is_attic:
            win_z0 = z_fl0 + 0.65
            win_z1 = z_fl1 - 0.62
        else:
            win_z0 = z_fl0 + 0.52
            win_z1 = z_fl1 - 0.56

        # Solid warm sandstone wall skin with cut-out window apertures
        _build_facade_wall_with_openings(
            mesh, ox, oy, dx, dy, nx, ny, L,
            z_fl0, z_fl1, bays, win_z0, win_z1,
            wall_m='stone_warm', skin_depth=skin_depth,
        )

        # Recessed windows with bronze frames & selective filigree Juliet balconies
        for b_idx, (u0, u1) in enumerate(bays):
            # Subtle warm interior lit variation on a curated subset of windows
            lit = ((fl * 3 + b_idx * 5) % 7 == 0)
            glass_m = 'window_warm' if lit else 'pane'

            # 190 Strand signature bronze Juliet balconies on piano nobile, Level 4, and Level 6
            has_balcony = (
                is_piano_nobile
                or (fl == 2 and (b_idx % 2 == 0 or not is_main_street))
                or (fl == 4 and is_main_street)
            )
            pediment = None
            if is_piano_nobile and is_main_street and b_idx in (0, n_bays // 2, n_bays - 1):
                pediment = 'cornice'
            elif fl == 2 and b_idx == n_bays // 2:
                pediment = 'cornice'

            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny,
                u0, u1, win_z0, win_z1,
                reveal_m='stone_dark',
                frame_m='bronze',
                glass_m=glass_m,
                sill_m='trim',
                lintel_m='trim',
                recess=0.24,
                mullions=1,
                transoms=1 if is_attic else 2,
                sill_proj=0.14,
                lintel_h=0.22 if not is_attic else 0.18,
                lintel_proj=0.10,
                keystone=(is_piano_nobile or is_attic),
                pediment=pediment,
                balcony=has_balcony,
                iron_m='bronze',
            )

        # Intermediate classical string courses (above piano nobile & below attic storey)
        if fl == 0:
            mesh.cornice_band(
                ox, oy, dx, dy, nx, ny,
                u_ext0, u_ext1, z_fl1 - 0.10,
                m='trim', height=0.24, proj=0.20, steps=2, dentils=False,
            )
        elif fl == n_floors - 2:
            # Entablature band below attic storey (Level 7)
            mesh.cornice_band(
                ox, oy, dx, dy, nx, ny,
                u_ext0, u_ext1, z_fl1 - 0.14,
                m='trim', height=0.34, proj=0.28, steps=3, dentils=False,
            )

    # Giant-order classical sandstone pilasters spanning Levels 2..6 (below attic cornice)
    z_pil_lo = z_podium_top + 0.30
    z_pil_hi = z_podium_top + (n_floors - 1) * floor_h - 0.14
    pier_centers = [0.78]
    for i in range(len(bays) - 1):
        pier_centers.append(0.5 * (bays[i][1] + bays[i + 1][0]))
    pier_centers.append(L - 0.78)

    for idx_p, uc in enumerate(pier_centers):
        if idx_p == 0 and prev_party:
            uc = 0.88
        if idx_p == len(pier_centers) - 1 and next_party:
            uc = L - 0.88
        is_corner = idx_p in (0, len(pier_centers) - 1)
        # Emphasize corners and alternating/grouped classical rhythm
        pw = 0.82 if is_corner else 0.56
        proj = 0.22 if is_corner else 0.16
        mesh.pilaster(
            ox, oy, dx, dy, nx, ny, uc, z_pil_lo, z_pil_hi,
            width=pw, proj=proj, m='stone', base_h=0.55, cap_h=0.52,
        )
        # Attic-level short pilasters aligned above giant-order piers
        mesh.pilaster(
            ox, oy, dx, dy, nx, ny, uc, z_pil_hi + 0.34, z_eave - 0.05,
            width=pw * 0.92, proj=proj * 0.85, m='stone', base_h=0.20, cap_h=0.24,
        )

    # Deep stepped main classical cornice with dentils at z_eave
    mesh.cornice_band(
        ox, oy, dx, dy, nx, ny,
        u_ext0, u_ext1, z_eave - 0.05,
        m='trim', height=0.60, proj=0.46, steps=4, dentils=True,
    )

    # Stone parapet piers + bronze railing balustrade along roof terrace edge
    z_para0 = z_eave + 0.55
    z_para1 = z_para0 + 0.92
    # Solid lower stone plinth of parapet
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, u_ext0, u_ext1, -0.34, 0.06, z_para0, z_para0 + 0.32)
    # Stone parapet piers aligned with pilasters
    for idx_p, uc in enumerate(pier_centers):
        if idx_p == 0 and prev_party:
            uc = 0.88
        if idx_p == len(pier_centers) - 1 and next_party:
            uc = L - 0.88
        mesh.box_local('trim', ox, oy, dx, dy, nx, ny, uc - 0.32, uc + 0.32, -0.36, 0.08, z_para0 + 0.32, z_para1 + 0.08)
        mesh.box_local('stone', ox, oy, dx, dy, nx, ny, uc - 0.36, uc + 0.36, -0.38, 0.10, z_para1 + 0.08, z_para1 + 0.16)
    # Continuous bronze top & mid handrail between piers
    mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, u_ext0 + 0.20, u_ext1 - 0.20, -0.18, -0.10, z_para1 - 0.06, z_para1)
    mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, u_ext0 + 0.20, u_ext1 - 0.20, -0.17, -0.11, z_para0 + 0.62, z_para0 + 0.66)

    return z_eave + 0.55


def _build_penthouse_storey(
    mesh: ArchMesh,
    poly: sg.Polygon,
    orig_edges: list[dict],
    z0: float,
    z1: float,
    wall_m: str = 'zinc',
    frame_m: str = 'bronze',
    roof_m: str = 'slate_dark',
    add_balustrade: bool = True,
) -> None:
    """Build a stepped penthouse/mansard-style roof storey with dark zinc piers & tall bronze glazing."""
    poly = sh.orient_polygons(poly)
    pts = list(poly.exterior.coords)
    n_edges = len(pts) - 1
    party_lines = [sg.LineString([e['p0'], e['p1']]) for e in orig_edges if e['is_party_wall']]

    # Inner airtight backing core inset by 0.22 m
    core = poly.buffer(-0.22, join_style=2)
    if not core.is_empty and core.area > 4.0:
        mesh.extrude_polygon_walls('slate_dark', core, z0, z1)

    for i in range(n_edges):
        p0, p1 = pts[i], pts[i + 1]
        vx, vy = p1[0] - p0[0], p1[1] - p0[1]
        L = hypot(vx, vy)
        if L < 0.2:
            continue
        dx, dy = vx / L, vy / L
        nx, ny = dy, -dx  # CCW exterior outward normal
        mid_pt = sg.Point(0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1]))
        is_party = L < 2.2 or any(mid_pt.distance(pl) < 1.2 for pl in party_lines)

        if is_party:
            mesh.box_local(wall_m, p0[0], p0[1], dx, dy, nx, ny, 0.0, L, -0.24, 0.0, z0, z1)
            continue

        # Exposed penthouse elevation: continuous bronze-framed glazed bays between zinc/lead piers
        n_bays = max(2, int(round(L / 4.0)))
        bays = _compute_bays(L, n_bays, 1.0, 1.0, win_ratio=0.68)
        win_z0 = z0 + 0.28
        win_z1 = z1 - 0.36

        _build_facade_wall_with_openings(
            mesh, p0[0], p0[1], dx, dy, nx, ny, L,
            z0, z1, bays, win_z0, win_z1,
            wall_m=wall_m, skin_depth=0.22,
        )

        for b_idx, (u0, u1) in enumerate(bays):
            lit = ((b_idx + int(z0)) % 4 == 0)
            mesh.recessed_window(
                p0[0], p0[1], dx, dy, nx, ny,
                u0, u1, win_z0, win_z1,
                reveal_m='slate_dark',
                frame_m=frame_m,
                glass_m='window_warm' if lit else 'glass_clear',
                sill_m=wall_m,
                lintel_m=wall_m,
                recess=0.18,
                mullions=2 if (u1 - u0) > 2.0 else 1,
                transoms=1,
                sill_proj=0.08,
                lintel_h=0.12,
                lintel_proj=0.06,
                keystone=False,
                pediment=None,
                balcony=False,
            )

        # Slender bronze/zinc projecting cornice overhang on exposed sides
        mesh.box_local(
            frame_m, p0[0], p0[1], dx, dy, nx, ny,
            -0.05, L + 0.05, -0.22, 0.24, z1 - 0.14, z1 + 0.06,
        )

        # Perimeter terrace balustrade just outside the penthouse if requested
        if add_balustrade:
            mesh.box_local(
                frame_m, p0[0], p0[1], dx, dy, nx, ny,
                0.3, L - 0.3, 0.85, 0.91, z0 + 0.92, z0 + 0.98,
            )
            n_posts = max(3, int(L / 2.2))
            for k in range(n_posts + 1):
                up = 0.3 + (L - 0.6) * k / n_posts
                mesh.box_local(
                    frame_m, p0[0], p0[1], dx, dy, nx, ny,
                    up - 0.025, up + 0.025, 0.85, 0.91, z0, z0 + 0.96,
                )

    # Cap roof slab of this penthouse storey
    mesh.cap_polygon(roof_m, poly, z1 + 0.06)


def build_refined(spec: dict) -> list:
    """Build high-detail refined ArchMesh payload for 190 Strand (OSM 390047503)."""
    mesh = ArchMesh(spec['label'])
    poly_spec = spec['polygons'][0]
    edges = poly_spec['edges']
    n_edges = len(edges)
    party_flags = [bool(e['is_party_wall']) for e in edges]

    z_base = round(spec['z_ground_min'] - 0.6, 3)  # ~5.06 m (grounded cleanly below lowest grade)
    z_podium_top = 14.20   # Top of double-height rusticated ground podium
    floor_h = 3.60         # 6 upper storeys (Levels 2-7): 14.20 -> 35.80 m
    n_upper_floors = 6
    z_eave = z_podium_top + n_upper_floors * floor_h  # 35.80 m
    z_main_roof = z_eave + 0.55                       # 36.35 m (top of main cornice)

    # 1. Core massing polygon (inset 0.30 m on exposed facades so recessed windows sit in true 3D openings,
    #    flush 0.0 m on party walls so party walls remain clean masonry with zero overhang)
    skin_depth = 0.30
    core_poly = _offset_polygon_selective(edges, inset_exposed=skin_depth, inset_party=0.0)
    mesh.extrude_polygon_walls('stone_warm', core_poly, z_base, z_main_roof)
    # Main terrace deck at z_main_roof
    orig_poly = sh.orient_polygons(sg.Polygon(poly_spec['exterior']))
    mesh.cap_polygon('gravel', orig_poly, z_main_roof)

    # Flush party-wall parapet coping (no overhang!)
    for e in edges:
        if e['is_party_wall']:
            ox, oy, dx, dy, nx, ny, L = _edge_frame(e)
            mesh.box_local('stone', ox, oy, dx, dy, nx, ny, 0.0, L, -0.35, 0.0, z_main_roof, z_main_roof + 0.72)

    # 2. Articulated street & courtyard elevations (Arundel Street, Tweezers Alley, Courtyard)
    for i, e in enumerate(edges):
        if e['is_party_wall']:
            continue
        prev_party = edges[(i - 1) % n_edges]['is_party_wall']
        next_party = edges[(i + 1) % n_edges]['is_party_wall']
        L = e['length']

        # Determine authentic bay count based on facade length
        if L >= 28.0:
            n_bays = 7
        elif L >= 20.0:
            n_bays = 5
        elif L >= 12.0:
            n_bays = 3
        else:
            n_bays = max(1, int(round(L / 4.2)))

        is_main_street = (e.get('nearest_street') == 'Arundel Street' and L > 25.0)

        _build_ground_podium_edge(
            mesh, e, prev_party, next_party,
            z_base=z_base,
            z_podium_top=z_podium_top,
            n_bays=n_bays,
            is_main_street=is_main_street,
            skin_depth=skin_depth,
        )
        _build_upper_facade_edge(
            mesh, e, prev_party, next_party,
            z_podium_top=z_podium_top,
            floor_h=floor_h,
            n_floors=n_upper_floors,
            n_bays=n_bays,
            is_main_street=is_main_street,
            skin_depth=skin_depth,
        )

    # 3. Roof Level 1 (Level 8 stepped zinc & bronze-glazed penthouse storey: 36.35 -> 39.75 m)
    z_roof1_top = 39.75
    pent1_poly = _offset_polygon_selective(edges, inset_exposed=1.55, inset_party=0.25)
    _build_penthouse_storey(
        mesh, pent1_poly, edges,
        z0=z_main_roof, z1=z_roof1_top,
        wall_m='zinc', frame_m='bronze', roof_m='gravel',
        add_balustrade=False,
    )

    # 4. Roof Level 2 (Level 9 crowning penthouse pavilion: 39.81 -> 42.95 m, matching lidar_p75 = 42.91 m)
    z_roof2_top = 42.95
    pent2_poly = _offset_polygon_selective(edges, inset_exposed=3.20, inset_party=0.85)
    _build_penthouse_storey(
        mesh, pent2_poly, edges,
        z0=z_roof1_top + 0.06, z1=z_roof2_top,
        wall_m='slate_dark', frame_m='bronze', roof_m='lead',
        add_balustrade=True,
    )

    # 5. Roofscape details: architectural roof lantern / skylight & louvred MEP plant screen
    #    Peak at ~43.95 m matching lidar_p95 = 43.62 m and z_current_max = 44.14 m
    cx, cy = pent2_poly.centroid.x, pent2_poly.centroid.y
    # Align roof features with the main Arundel Street axis
    ang = atan2(edges[0]['dir'][1], edges[0]['dir'][0])

    # Architectural skylight / roof lantern (south-central roof)
    c_ang = edges[0]['dir'][0]
    s_ang = edges[0]['dir'][1]
    lx, ly = cx + 3.2 * c_ang, cy + 3.2 * s_ang
    mesh.block('bronze', lx, ly, z_roof2_top + 0.06, 5.4, 3.2, 0.34, ang)
    mesh.block('skylight', lx, ly, z_roof2_top + 0.40, 4.9, 2.7, 0.48, ang, top='skylight')
    # Skylight ridge & ribs
    mesh.block('bronze', lx, ly, z_roof2_top + 0.88, 5.0, 0.14, 0.10, ang)

    # Screened rooftop MEP / lift overrun enclosure (north-central roof)
    px, py = cx - 4.2 * c_ang, cy - 4.2 * s_ang
    mesh.block('zinc', px, py, z_roof2_top + 0.06, 6.2, 4.4, 0.94, ang, top='lead')
    mesh.block('grey', px, py, z_roof2_top + 1.00, 5.6, 3.8, 0.12, ang)

    return mesh.to_payload()