"""Refined 3D architectural model of Aldwych House (71-91 Aldwych, London WC2B 4HN).

OSM ID: 2335558
Architect: Gunton & Gunton (1922-1926), with 2010s refurbishment and Sheppard Robson
rooftop pavilion extension.
Style: Monumental 1920s Beaux-Arts / Edwardian Neo-Classical Portland stone office
block with sweeping 65m curved frontage along Aldwych, dark granite plinth, rusticated
ground floor with arched entrance portal and bronze-framed shopfronts, giant-order
Doric pilasters across floors 1-4, dentilled main cornice, attic stone storey with
balustrade, two-storey slate mansard roof with two tiers of dormers, zinc/glazed
rooftop pavilion, central atrium skylight lantern, and stone/brick chimney stacks.
"""
from __future__ import annotations

from math import atan2, cos, hypot, pi, sin
import shapely as sh
from shapely.geometry import Polygon

from refined_buildings.common import ArchMesh


def _is_aldwych_edge(edge: dict) -> bool:
    """Return True if this non-party-wall edge is part of the main Aldwych frontage."""
    if edge['is_party_wall']:
        return False
    # Main curved Aldwych frontage faces SSW/SE with street_dist < 20m
    return edge.get('nearest_street') == 'Aldwych' and edge.get('street_dist', 99.0) < 20.0


def _recessed_window_secondary(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z0: float, z1: float,
    reveal_m: str = 'stone_warm',
    frame_m: str = 'ivory',
    glass_m: str = 'pane',
    sill_m: str = 'trim',
    lintel_m: str = 'trim',
    recess: float = 0.20,
    keystone: bool = False,
) -> None:
    """Compact true-3D recessed window for secondary/rear elevations (Clement's Inn & New Inn Passage)."""
    w = u1 - u0
    h = z1 - z0
    if w < 0.40 or h < 0.50:
        return
    jt = min(0.075, w * 0.10)
    # Recessed reveal jambs (head covered by projecting lintel)
    mesh.box_local(reveal_m, ox, oy, dx, dy, nx, ny, u0, u0 + jt, -recess, 0.03, z0, z1)
    mesh.box_local(reveal_m, ox, oy, dx, dy, nx, ny, u1 - jt, u1, -recess, 0.03, z0, z1)
    # Recessed glass plane
    gd = -recess + 0.04
    mesh.box_local(glass_m, ox, oy, dx, dy, nx, ny, u0 + jt * 0.8, u1 - jt * 0.8, gd - 0.03, gd, z0, z1)
    # Central mullion
    um = 0.5 * (u0 + u1)
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, um - 0.028, um + 0.028, gd, gd + 0.05, z0, z1)
    # Projecting stone sill & lintel
    mesh.box_local(sill_m, ox, oy, dx, dy, nx, ny, u0 - 0.07, u1 + 0.07, -recess, 0.12, z0 - 0.12, z0 + 0.02)
    mesh.box_local(lintel_m, ox, oy, dx, dy, nx, ny, u0 - 0.08, u1 + 0.08, -recess, 0.08, z1, z1 + 0.19)
    if keystone:
        mesh.box_local(lintel_m, ox, oy, dx, dy, nx, ny, um - 0.10, um + 0.10, 0.0, 0.13, z1 - 0.03, z1 + 0.28)


def _add_rustication_courses(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z0: float, z1: float,
    m: str = 'stone_warm', course_h: float = 0.52, proj: float = 0.065,
) -> None:
    """Horizontal channelled rustication bands on Beaux-Arts ground-floor piers."""
    if u1 - u0 < 0.35 or z1 - z0 < 0.6:
        return
    z = z0 + 0.08
    while z + course_h * 0.72 < z1:
        mesh.box_local(m, ox, oy, dx, dy, nx, ny, u0, u1, -0.01, proj, z, z + course_h * 0.76)
        z += course_h


def _add_doric_pilaster(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    uc: float, z0: float, z1: float,
    width: float = 0.78, proj: float = 0.24, m: str = 'trim',
) -> None:
    """Monumental Beaux-Arts giant-order Doric engaged pier/pilaster with stepped plinth and abacus capital."""
    hw = width * 0.5
    # Shaft
    mesh.box_local(m, ox, oy, dx, dy, nx, ny, uc - hw, uc + hw, -0.02, proj, z0 + 0.55, z1 - 0.55)
    # Stepped Attic base
    mesh.box_local(m, ox, oy, dx, dy, nx, ny, uc - hw - 0.10, uc + hw + 0.10, -0.02, proj + 0.10, z0, z0 + 0.32)
    mesh.box_local(m, ox, oy, dx, dy, nx, ny, uc - hw - 0.05, uc + hw + 0.05, -0.02, proj + 0.05, z0 + 0.32, z0 + 0.55)
    # Doric necking, echinus & abacus capital
    mesh.box_local(m, ox, oy, dx, dy, nx, ny, uc - hw - 0.04, uc + hw + 0.04, -0.02, proj + 0.05, z1 - 0.55, z1 - 0.32)
    mesh.box_local(m, ox, oy, dx, dy, nx, ny, uc - hw - 0.12, uc + hw + 0.12, -0.02, proj + 0.13, z1 - 0.32, z1)


def _add_shopfront_bay(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z_lo: float, z_hi: float,
    is_portal: bool = False,
) -> None:
    """Build a deep ground-floor commercial shopfront or monumental arched entrance portal."""
    w = u1 - u0
    h = z_hi - z_lo
    if w < 1.2 or h < 2.2:
        return
    um = 0.5 * (u0 + u1)
    recess = 0.38 if is_portal else 0.28

    # Deep bronze/dark surround frame
    ft = 0.14 if is_portal else 0.10
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u0, u0 + ft, -recess, 0.04, z_lo, z_hi)
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u1 - ft, u1, -recess, 0.04, z_lo, z_hi)
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u0, u1, -recess, 0.04, z_hi - ft, z_hi)

    # Low dark granite stallriser (unless full portal doors)
    z_glass_lo = z_lo + (0.15 if is_portal else 0.65)
    if not is_portal:
        mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, u0 + ft, u1 - ft, -recess * 0.4, 0.06, z_lo, z_glass_lo)

    # Recessed clear glazing
    gd = -recess + 0.05
    mesh.box_local('glass_clear', ox, oy, dx, dy, nx, ny, u0 + ft, u1 - ft, gd - 0.04, gd, z_glass_lo, z_hi - ft)

    # Bronze transom bar & vertical door/shopfront mullions
    z_transom = z_hi - max(0.85, h * 0.24)
    mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, u0 + ft, u1 - ft, gd, gd + 0.08, z_transom - 0.06, z_transom + 0.06)
    n_mul = 3 if w > 3.2 else 2
    for i in range(1, n_mul):
        ux = u0 + w * i / n_mul
        mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, ux - 0.035, ux + 0.035, gd, gd + 0.07, z_glass_lo, z_hi - ft)

    # Stone architrave / voussoir head & keystone
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, u0 - 0.14, u1 + 0.14, -0.02, 0.14, z_hi, z_hi + 0.32)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, um - 0.18, um + 0.18, 0.0, 0.22, z_hi - 0.08, z_hi + 0.46)

    if is_portal:
        # Monumental entrance canopy & flanking engaged stone columns
        mesh.box_local('trim', ox, oy, dx, dy, nx, ny, u0 - 0.55, u0 - 0.05, -0.02, 0.34, z_lo, z_hi + 0.32)
        mesh.box_local('trim', ox, oy, dx, dy, nx, ny, u1 + 0.05, u1 + 0.55, -0.02, 0.34, z_lo, z_hi + 0.32)
        # Projecting bronze & glass entrance canopy
        mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, u0 - 0.45, u1 + 0.45, 0.0, 0.95, z_transom - 0.04, z_transom + 0.22)
        mesh.box_local('skylight', ox, oy, dx, dy, nx, ny, u0 - 0.35, u1 + 0.35, 0.10, 0.88, z_transom + 0.22, z_transom + 0.28)


def _add_balustrade_section(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z0: float, height: float = 0.95, m: str = 'trim',
) -> None:
    """Classical Portland stone roof balustrade with coping rail, base plinth, and piers."""
    span = u1 - u0
    if span < 0.8:
        return
    # Base rail and top coping
    mesh.box_local(m, ox, oy, dx, dy, nx, ny, u0, u1, -0.28, 0.12, z0, z0 + 0.20)
    mesh.box_local(m, ox, oy, dx, dy, nx, ny, u0, u1, -0.32, 0.16, z0 + height - 0.18, z0 + height)
    # Recessed stone screen behind balusters
    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u0 + 0.1, u1 - 0.1, -0.26, -0.10, z0 + 0.20, z0 + height - 0.18)
    # Solid die piers every ~3.5m
    n_piers = max(2, int(round(span / 3.6)) + 1)
    for i in range(n_piers):
        up = u0 + span * i / (n_piers - 1)
        pu0 = max(u0, up - 0.26)
        pu1 = min(u1, up + 0.26)
        mesh.box_local(m, ox, oy, dx, dy, nx, ny, pu0, pu1, -0.30, 0.18, z0, z0 + height + 0.08)


def build_refined(spec: dict) -> list:
    """Construct the refined 3D mesh payload for Aldwych House (OSM 2335558)."""
    mesh = ArchMesh(spec['label'])

    poly_data = spec['polygons'][0]
    ext_coords = [(float(p[0]), float(p[1])) for p in poly_data['exterior']]
    int_coords = [[(float(p[0]), float(p[1])) for p in ring] for ring in poly_data.get('interiors', [])]
    poly = sh.orient_polygons(Polygon(ext_coords, int_coords))
    poly_outer = sh.orient_polygons(Polygon(ext_coords))

    edges = poly_data['edges']

    # Vertical datum levels (calibrated to z_ground_min=12.55, z_ground_max=16.82, lidar_p75=48.23)
    z_base = float(spec['z_ground_min']) - 0.60  # 11.95 m (cleanly grounded below lowest street)
    z_gf_top = 21.80        # Top of rusticated ground storey & entablature
    z_band_1 = 22.35        # Piano nobile floor datum (start of giant Doric order)
    # Four monumental upper storeys (Floors 1-4) @ 3.45m each -> 22.35 to 36.15
    floor_h = 3.45
    z_floors = [z_band_1 + i * floor_h for i in range(5)]  # 22.35, 25.80, 29.25, 32.70, 36.15
    z_main_cornice = z_floors[4]  # 36.15 m
    z_attic_base = z_main_cornice + 0.85  # 37.00 m
    z_eave = 41.00          # Top of 5th (attic) stone storey / base of mansard
    z_mansard_top = 46.85   # Top of 2-storey slate mansard roof
    z_pavilion_top = 48.95  # Sheppard Robson zinc/glazed rooftop pavilion (~lidar_p75=48.23)

    # 1. Core masonry volume (exterior + interior lightwell walls)
    # Dark granite foundation plinth up to 17.4m, Portland stone above
    z_plinth_core = float(spec['z_ground_max']) + 0.35  # 17.17 m
    mesh.extrude_polygon_walls('granite_dark', poly, z_base, z_plinth_core)
    mesh.extrude_polygon_walls('stone', poly, z_plinth_core, z_eave)

    # Cap courtyard floor at bottom of interior lightwell so no hole shows through
    if int_coords:
        court_poly = sh.orient_polygons(Polygon(int_coords[0]))
        mesh.cap_polygon('paving', court_poly, z_base + 1.2)
        # Add subtle courtyard windows on interior lightwell walls (Floors 1-5)
        c_pts = list(court_poly.exterior.coords)
        for a, b in zip(c_pts, c_pts[1:]):
            el = hypot(b[0] - a[0], b[1] - a[1])
            if el < 3.0:
                continue
            dx = (b[0] - a[0]) / el
            dy = (b[1] - a[1]) / el
            # Interior ring faces INWARD into courtyard: normal is (-dy, dx) for CCW court_poly
            nx, ny = -dy, dx
            n_bays = max(1, int(el / 3.4))
            margin = 0.65
            step = (el - 2 * margin) / n_bays
            for fl_z in z_floors[:4] + [z_attic_base]:
                win_h = 2.05 if fl_z < z_attic_base else 1.85
                for bi in range(n_bays):
                    uc = margin + (bi + 0.5) * step
                    hw = min(0.72, step * 0.34)
                    # Simple recessed courtyard glass & sill
                    mesh.box_local('pane', a[0], a[1], dx, dy, nx, ny, uc - hw, uc + hw, -0.06, 0.04, fl_z + 0.65, fl_z + 0.65 + win_h)
                    mesh.box_local('trim', a[0], a[1], dx, dy, nx, ny, uc - hw - 0.06, uc + hw + 0.06, 0.0, 0.09, fl_z + 0.55, fl_z + 0.67)

    # 2. Facade architectural articulation along every non-party-wall exterior edge
    for idx, edge in enumerate(edges):
        if edge['is_party_wall']:
            continue

        ox, oy = float(edge['p0'][0]), float(edge['p0'][1])
        dx, dy = float(edge['dir'][0]), float(edge['dir'][1])
        nx, ny = float(edge['normal'][0]), float(edge['normal'][1])
        el = float(edge['length'])
        zg0 = float(edge['z_ground_0'])
        zg1 = float(edge['z_ground_1'])
        zg_hi = max(zg0, zg1)
        is_main = _is_aldwych_edge(edge)

        # Sloped dark granite plinth & water-table molding adapting to street slope
        plinth_z = max(zg_hi + 0.45, 16.20 if is_main else zg_hi + 0.35)
        mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, 0.0, el, -0.02, 0.08, z_base, plinth_z)
        mesh.box_local('stone_dark', ox, oy, dx, dy, nx, ny, -0.02, el + 0.02, -0.02, 0.13, plinth_z, plinth_z + 0.24)

        # Horizontal string courses & entablatures on all exposed edges
        # Ground-floor entablature / rustication cornice
        mesh.cornice_band(
            ox, oy, dx, dy, nx, ny, 0.0, el, z_gf_top,
            m='trim', height=0.52, proj=0.34 if is_main else 0.22, steps=2, dentils=False,
        )
        # Subtle mid-level sill band at 4th floor
        mesh.cornice_band(
            ox, oy, dx, dy, nx, ny, 0.0, el, z_floors[3] - 0.15,
            m='trim', height=0.22, proj=0.14 if is_main else 0.10, steps=1, dentils=False,
        )
        # Monumental main classical cornice at z_main_cornice (dentils on Aldwych)
        mesh.cornice_band(
            ox, oy, dx, dy, nx, ny, 0.0, el, z_main_cornice,
            m='trim', height=0.78 if is_main else 0.58,
            proj=0.54 if is_main else 0.34,
            steps=3, dentils=(is_main and el > 4.0),
        )
        # Attic eave cornice at z_eave
        mesh.cornice_band(
            ox, oy, dx, dy, nx, ny, 0.0, el, z_eave - 0.36,
            m='trim', height=0.36, proj=0.28 if is_main else 0.20, steps=2, dentils=False,
        )

        # Roof balustrade on Aldwych and main street edges (New Inn Passage & Clement's Inn)
        if el >= 3.0:
            _add_balustrade_section(mesh, ox, oy, dx, dy, nx, ny, 0.05, el - 0.05, z_eave, height=0.92 if is_main else 0.72)

        # Skip window/bay subdivision on tiny structural jogs
        if el < 2.6:
            continue

        # Determine bay rhythm
        target_pitch = 4.05 if is_main else 4.35
        n_bays = max(1, int(round((el - 0.8) / target_pitch)))
        margin = 0.60 if is_main else 0.55
        step = (el - 2.0 * margin) / n_bays

        # Giant-order Doric pilasters on Aldwych (between bays & at ends)
        if is_main:
            for pi_idx in range(n_bays + 1):
                up = margin + pi_idx * step
                _add_doric_pilaster(
                    mesh, ox, oy, dx, dy, nx, ny,
                    uc=up, z0=z_band_1, z1=z_main_cornice,
                    width=0.74 if (pi_idx == 0 or pi_idx == n_bays) else 0.64,
                    proj=0.22, m='trim',
                )
            # Ground-floor rusticated stone piers between shopfront bays
            for pi_idx in range(n_bays + 1):
                up = margin + pi_idx * step
                pw = 0.52 if (pi_idx == 0 or pi_idx == n_bays) else 0.44
                _add_rustication_courses(
                    mesh, ox, oy, dx, dy, nx, ny,
                    max(0.0, up - pw), min(el, up + pw),
                    plinth_z + 0.24, z_gf_top - 0.15,
                    m='stone_warm', course_h=0.68, proj=0.09,
                )
        else:
            # Corner & rhythm pilasters on Clement's Inn / New Inn Passage
            mesh.pilaster(ox, oy, dx, dy, nx, ny, 0.35, z_band_1, z_main_cornice, width=0.52, proj=0.14, m='trim')
            mesh.pilaster(ox, oy, dx, dy, nx, ny, el - 0.35, z_band_1, z_main_cornice, width=0.52, proj=0.14, m='trim')
            if n_bays >= 4:
                for pi_idx in range(2, n_bays, 2):
                    up = margin + pi_idx * step
                    mesh.pilaster(ox, oy, dx, dy, nx, ny, up, z_band_1, z_main_cornice, width=0.44, proj=0.12, m='trim')

        # Populate each bay vertically
        for bi in range(n_bays):
            uc = margin + (bi + 0.5) * step
            # Local ground elevation at bay center
            t_u = uc / el
            zg_bay = zg0 + (zg1 - zg0) * t_u

            # --- Ground Floor ---
            if is_main:
                # Edge 5 (center of Aldwych crescent) center bay gets the monumental arched entrance portal
                is_portal = (idx == 5 and bi == n_bays // 2)
                bay_hw = min(step * 0.39, 1.48 if is_portal else 1.32)
                gf_lo = max(zg_bay + 0.08, z_base + 0.6)
                gf_hi = z_gf_top - 0.55
                _add_shopfront_bay(
                    mesh, ox, oy, dx, dy, nx, ny,
                    uc - bay_hw, uc + bay_hw, gf_lo, gf_hi,
                    is_portal=is_portal,
                )
            else:
                # Secondary street ground floor: rusticated stone base with recessed ground-floor windows
                gf_lo = max(zg_bay + 0.95, plinth_z + 0.35)
                gf_hi = z_gf_top - 0.65
                if gf_hi - gf_lo > 1.35:
                    win_hw = min(step * 0.32, 0.95)
                    _recessed_window_secondary(
                        mesh, ox, oy, dx, dy, nx, ny,
                        uc - win_hw, uc + win_hw, gf_lo, gf_hi,
                        reveal_m='stone_warm', frame_m='shopfront_dark', glass_m='pane',
                        sill_m='trim', lintel_m='trim', recess=0.20, keystone=True,
                    )

            # --- Upper Stone Storeys (Floors 1-4) ---
            for fi in range(4):
                fz0 = z_floors[fi]
                # Piano nobile (Floor 1) is slightly taller & grander
                if fi == 0:
                    w_z0 = fz0 + 0.55
                    w_z1 = fz0 + 2.85
                elif fi == 3:
                    w_z0 = fz0 + 0.65
                    w_z1 = fz0 + 2.65
                else:
                    w_z0 = fz0 + 0.62
                    w_z1 = fz0 + 2.72

                glass_m = 'window_warm' if ((idx + bi + fi) % 7 == 0) else 'pane'

                if is_main:
                    win_hw = min(step * 0.30, 1.06)
                    mesh.recessed_window(
                        ox, oy, dx, dy, nx, ny,
                        uc - win_hw, uc + win_hw, w_z0, w_z1,
                        reveal_m='stone_warm',
                        frame_m='ivory',
                        glass_m=glass_m,
                        sill_m='trim',
                        lintel_m='trim',
                        recess=0.24,
                        mullions=2 if fi == 0 else 1,
                        transoms=2 if fi == 0 else 1,
                        sill_proj=0.15,
                        lintel_h=0.24 if fi == 0 else 0.20,
                        lintel_proj=0.10,
                        keystone=(fi in (1, 2)),
                        pediment=('cornice' if fi == 0 else None),
                        balcony=(fi == 0 and (bi % 2 == 0)),
                        iron_m='iron',
                    )
                else:
                    win_hw = min(step * 0.30, 0.92)
                    _recessed_window_secondary(
                        mesh, ox, oy, dx, dy, nx, ny,
                        uc - win_hw, uc + win_hw, w_z0, w_z1,
                        reveal_m='stone_warm',
                        frame_m='ivory',
                        glass_m=glass_m,
                        sill_m='trim',
                        lintel_m='trim',
                        recess=0.20,
                        keystone=(fi == 0),
                    )

            # --- Attic Stone Storey (Floor 5: z_attic_base to z_eave) ---
            att_z0 = z_attic_base + 0.55
            att_z1 = z_eave - 0.78
            if is_main:
                win_hw = min(step * 0.29, 0.94)
                mesh.recessed_window(
                    ox, oy, dx, dy, nx, ny,
                    uc - win_hw, uc + win_hw, att_z0, att_z1,
                    reveal_m='stone_warm',
                    frame_m='ivory',
                    glass_m='pane',
                    sill_m='trim',
                    lintel_m='trim',
                    recess=0.20,
                    mullions=1,
                    transoms=1,
                    sill_proj=0.12,
                    lintel_h=0.18,
                    lintel_proj=0.08,
                    keystone=False,
                    pediment=None,
                    balcony=False,
                )
            else:
                win_hw = min(step * 0.28, 0.85)
                _recessed_window_secondary(
                    mesh, ox, oy, dx, dy, nx, ny,
                    uc - win_hw, uc + win_hw, att_z0, att_z1,
                    reveal_m='stone_warm', frame_m='ivory', glass_m='pane',
                    sill_m='trim', lintel_m='trim', recess=0.18,
                )

    # 3. Two-storey steep slate mansard roof (z_eave=41.00 -> z_mansard_top=46.85)
    mansard_inset = 2.50
    inner_roof = mesh.mansard_roof(
        poly_outer,
        z_eave=z_eave,
        z_top=z_mansard_top,
        inset=mansard_inset,
        slope_m='slate_dark',
        cap_m='lead',
        parapet_m='trim',
        parapet_h=0.55,
    )

    # Lead ridge/kerb roll along the mansard crown
    if inner_roof is not None and not inner_roof.is_empty and inner_roof.area > 10.0:
        crown_in = inner_roof.buffer(-0.28, join_style=2)
        crown_ring = inner_roof.difference(crown_in)
        if not crown_ring.is_empty:
            mesh.extrude_polygon_walls('lead', crown_ring, z_mansard_top - 0.05, z_mansard_top + 0.28)
            mesh.cap_polygon('lead', crown_ring, z_mansard_top + 0.28)

    # 4. Two tiers of 3D mansard dormer windows along non-party-wall street slopes
    for idx, edge in enumerate(edges):
        if edge['is_party_wall']:
            continue
        el = float(edge['length'])
        if el < 4.5:
            continue
        ox, oy = float(edge['p0'][0]), float(edge['p0'][1])
        dx, dy = float(edge['dir'][0]), float(edge['dir'][1])
        nx, ny = float(edge['normal'][0]), float(edge['normal'][1])
        is_main = _is_aldwych_edge(edge)

        target_pitch = 4.20 if is_main else 5.20
        n_bays = max(1, int(round((el - 1.4) / target_pitch)))
        margin = 1.20 if is_main else 1.35
        step = (el - 2.0 * margin) / n_bays

        # Lower mansard dormers (Floor 6) at z = 41.65 (inset ~0.45m from eave)
        # Upper mansard dormers (Floor 7) at z = 44.30 (inset ~1.45m from eave)
        for bi in range(n_bays):
            uc = margin + (bi + 0.5) * step
            # Tier 1 dormer (shifted inward along -normal to sit on lower mansard slope)
            d1_ox = ox - nx * 0.45
            d1_oy = oy - ny * 0.45
            mesh.dormer_window(
                d1_ox, d1_oy, dx, dy, nx, ny,
                uc=uc, z0=z_eave + 0.65,
                width=1.42 if is_main else 1.25,
                height=1.80,
                depth=1.45,
                cheek_m='lead',
                frame_m='ivory',
                glass_m='pane',
                roof_m='lead',
            )
            # Tier 2 dormer on main Aldwych frontage and alternating bays on secondary streets
            if is_main or (bi % 2 == 0):
                d2_ox = ox - nx * 1.45
                d2_oy = oy - ny * 1.45
                mesh.dormer_window(
                    d2_ox, d2_oy, dx, dy, nx, ny,
                    uc=uc, z0=z_eave + 3.25,
                    width=1.18 if is_main else 1.05,
                    height=1.42,
                    depth=1.20,
                    cheek_m='lead',
                    frame_m='ivory',
                    glass_m='pane',
                    roof_m='slate',
                )

    # 5. Rooftop Sheppard Robson zinc & glazed pavilion extension + atrium skylight + chimneys
    # 5a. Central glazed atrium skylight lantern directly over interior lightwell
    if int_coords:
        court_poly = sh.orient_polygons(Polygon(int_coords[0]))
        cx, cy = court_poly.centroid.x, court_poly.centroid.y
        # Base kerb around skylight
        mesh.extrude_polygon_walls('zinc', court_poly, z_mansard_top - 0.05, z_mansard_top + 0.65)
        # Sloped glazed lantern roof rising 1.4m above kerb
        court_in = court_poly.buffer(-1.8, join_style=2)
        if not court_in.is_empty and court_in.area > 2.0:
            c_in = court_in if court_in.geom_type == 'Polygon' else max(court_in.geoms, key=lambda g: g.area)
            c_in = sh.orient_polygons(c_in)
            c_in_line = c_in.exterior
            c_pts = list(court_poly.exterior.coords)
            for a, b in zip(c_pts, c_pts[1:]):
                pa = c_in_line.interpolate(c_in_line.project(sh.Point(a)))
                pb = c_in_line.interpolate(c_in_line.project(sh.Point(b)))
                mesh.face('skylight', [
                    (a[0], a[1], z_mansard_top + 0.65),
                    (b[0], b[1], z_mansard_top + 0.65),
                    (pb.x, pb.y, z_mansard_top + 1.85),
                    (pa.x, pa.y, z_mansard_top + 1.85),
                ])
            mesh.cap_polygon('skylight', c_in, z_mansard_top + 1.85)
        else:
            mesh.cap_polygon('skylight', court_poly, z_mansard_top + 0.75)

    # 5b. Sheppard Robson folded-zinc & glazed rooftop pavilion set back on the roof deck
    if inner_roof is not None and not inner_roof.is_empty:
        pav_poly = inner_roof.buffer(-3.2, join_style=2)
        if int_coords:
            court_buf = Polygon(int_coords[0]).buffer(1.4, join_style=2)
            pav_poly = pav_poly.difference(court_buf)
        if not pav_poly.is_empty:
            pav_parts = [pav_poly] if pav_poly.geom_type == 'Polygon' else list(pav_poly.geoms)
            for part in pav_parts:
                if part.area < 25.0:
                    continue
                part = sh.orient_polygons(part)
                # Glazed perimeter ribbon & overhanging folded zinc roof canopy
                mesh.extrude_polygon_walls('glass_clear', part, z_mansard_top, z_pavilion_top - 0.45)
                mesh.extrude_polygon_walls('zinc', part, z_pavilion_top - 0.45, z_pavilion_top)
                mesh.cap_polygon('zinc', part, z_pavilion_top)
                # Mullion fins around pavilion perimeter
                p_pts = list(part.exterior.coords)
                for a, b in zip(p_pts, p_pts[1:]):
                    pl = hypot(b[0] - a[0], b[1] - a[1])
                    if pl < 2.0:
                        continue
                    pdx, pdy = (b[0] - a[0]) / pl, (b[1] - a[1]) / pl
                    pnx, pny = pdy, -pdx
                    nf = max(1, int(pl / 2.8))
                    for k in range(1, nf):
                        uf = pl * k / nf
                        mesh.box_local('steel', a[0], a[1], pdx, pdy, pnx, pny, uf - 0.05, uf + 0.05, -0.02, 0.14, z_mansard_top, z_pavilion_top)

    # 5c. Authentic Portland stone / brick chimney stacks with terracotta pots along mansard crown
    chimney_specs = [
        # Along SE & W party-wall sides and NE/NW roof corners (safely inside inner_roof)
        (114.0, 286.0, 0.48),
        (124.5, 299.0, 0.56),
        (145.5, 307.5, -1.05),
        (158.0, 283.0, -1.05),
        (159.5, 260.0, 0.78),
        (143.0, 263.0, -0.68),
    ]
    for ch_x, ch_y, ch_ang in chimney_specs:
        if poly_outer.contains(sh.Point(ch_x, ch_y)):
            mesh.chimney_stack(
                ch_x, ch_y, z_mansard_top - 0.35,
                l=2.1, w=0.95, h=2.15, ang=ch_ang,
                body_m='stone_warm', cap_m='trim', pot_m='terracotta', n_pots=3,
            )

    return mesh.to_payload()