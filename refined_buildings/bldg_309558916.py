"""Refined 3D architectural model for Building #16 (OSM ID: 309558916).

Real building: 265 Strand (historically Danes Inn House; former Covington & Burling LLP
London headquarters; now NYU London Academic Center), 265 Strand, London WC2R 1BH.
Location: North side of Strand directly opposite the Royal Courts of Justice, turning
the corner north along Clement's Inn with a recessed west-facing landscaped courtyard.

Architectural character:
- Eight-storey (plus basement) 2001 Neo-Classical / conservation-area London commercial
  building (sensitively refurbished by TTSP and Collins Construction for NYU London
  with full window replacement, enhanced Strand & Clement's Inn entrances, new slate
  mansard roof, and screened rooftop plant enclosure).
- Tripartite red-brick and Portland-stone elevation: dark granite sloped plinth hugging
  the 3.3m street rise from Strand (z ~ 10.7m) up Clement's Inn (z ~ 14.0m), rusticated
  Portland stone ground storey with tall bronze-framed entrance portals and projecting
  canopies, five upper storeys in red brick articulated by Portland stone pilasters,
  projecting string courses, deeply recessed multi-pane windows with sills/lintels/
  keystones and Juliet balconies on the piano nobile, bold dentilled main stone cornice,
  Portland stone attic storey with parapet balustrade, steep dark-slate and lead mansard
  roof with dormer windows, glazed roof lanterns, chimney stacks, and zinc/lead screened
  rooftop plant enclosure.
"""
from __future__ import annotations

from math import atan2, hypot
import shapely as sh
from shapely.geometry import Point, Polygon

from refined_buildings.common import ArchMesh


def _compact_recessed_window(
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
    """Compact true-3D recessed window for secondary and courtyard elevations."""
    w = u1 - u0
    h = z1 - z0
    if w < 0.42 or h < 0.55:
        return
    jt = min(0.075, w * 0.10)
    # Stone reveal jambs
    mesh.box_local(reveal_m, ox, oy, dx, dy, nx, ny, u0, u0 + jt, -recess, 0.03, z0, z1)
    mesh.box_local(reveal_m, ox, oy, dx, dy, nx, ny, u1 - jt, u1, -recess, 0.03, z0, z1)
    # Recessed glazing
    gd = -recess + 0.04
    mesh.box_local(glass_m, ox, oy, dx, dy, nx, ny, u0 + jt * 0.8, u1 - jt * 0.8, gd - 0.03, gd, z0, z1)
    # Central mullion & mid transom
    um = 0.5 * (u0 + u1)
    zm = z0 + h * 0.58
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, um - 0.025, um + 0.025, gd, gd + 0.05, z0, z1)
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, u0 + jt, u1 - jt, gd, gd + 0.05, zm - 0.025, zm + 0.025)
    # Projecting stone sill & lintel
    mesh.box_local(sill_m, ox, oy, dx, dy, nx, ny, u0 - 0.07, u1 + 0.07, -recess * 0.6, 0.13, z0 - 0.12, z0 + 0.02)
    mesh.box_local(lintel_m, ox, oy, dx, dy, nx, ny, u0 - 0.08, u1 + 0.08, -recess * 0.6, 0.09, z1, z1 + 0.19)
    if keystone:
        mesh.box_local(lintel_m, ox, oy, dx, dy, nx, ny, um - 0.11, um + 0.11, 0.0, 0.14, z1 - 0.03, z1 + 0.28)


def _add_rustication_bands(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z0: float, z1: float,
    m: str = 'stone_warm', course_h: float = 0.62, proj: float = 0.08,
) -> None:
    """Horizontal channelled rustication courses on Portland stone ground-floor piers."""
    if u1 - u0 < 0.30 or z1 - z0 < 0.70:
        return
    z = z0 + 0.08
    while z + course_h * 0.72 < z1:
        mesh.box_local(m, ox, oy, dx, dy, nx, ny, u0, u1, -0.01, proj, z, z + course_h * 0.74)
        z += course_h


def _add_entrance_portal(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z_lo: float, z_hi: float,
    is_main_strand: bool = True,
) -> None:
    """Deeply recessed bronze-and-glass entrance portal with stone surround and canopy."""
    w = u1 - u0
    h = z_hi - z_lo
    if w < 1.4 or h < 2.2:
        return
    um = 0.5 * (u0 + u1)
    recess = 0.44 if is_main_strand else 0.34
    ft = 0.14

    # Flanking Portland stone engaged entrance piers
    pier_w = 0.48 if is_main_strand else 0.36
    pier_p = 0.30 if is_main_strand else 0.22
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, u0 - pier_w, u0, -0.02, pier_p, z_lo, z_hi + 0.32)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, u1, u1 + pier_w, -0.02, pier_p, z_lo, z_hi + 0.32)

    # Dark bronze portal surround
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u0, u0 + ft, -recess, 0.04, z_lo, z_hi)
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u1 - ft, u1, -recess, 0.04, z_lo, z_hi)
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u0, u1, -recess, 0.04, z_hi - ft, z_hi)

    # Recessed clear lobby glazing
    gd = -recess + 0.06
    mesh.box_local('glass_clear', ox, oy, dx, dy, nx, ny, u0 + ft, u1 - ft, gd - 0.04, gd, z_lo + 0.12, z_hi - ft)

    # Transom bar & revolving/double door bronze mullions
    z_transom = z_lo + min(h * 0.66, 3.15)
    mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, u0 + ft, u1 - ft, gd, gd + 0.09, z_transom - 0.06, z_transom + 0.06)
    n_mul = 3 if w > 3.0 else 2
    for i in range(1, n_mul):
        ux = u0 + w * i / n_mul
        mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, ux - 0.04, ux + 0.04, gd, gd + 0.08, z_lo + 0.12, z_hi - ft)

    # Projecting bronze & glass entrance canopy
    canopy_proj = 1.05 if is_main_strand else 0.78
    mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, u0 - 0.35, u1 + 0.35, 0.0, canopy_proj, z_transom - 0.04, z_transom + 0.18)
    mesh.box_local('skylight', ox, oy, dx, dy, nx, ny, u0 - 0.25, u1 + 0.25, 0.10, canopy_proj - 0.08, z_transom + 0.18, z_transom + 0.24)

    # Bold Portland stone entablature lintel & keystone over portal
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, u0 - pier_w - 0.08, u1 + pier_w + 0.08, -0.02, pier_p + 0.08, z_hi, z_hi + 0.36)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, um - 0.20, um + 0.20, 0.0, pier_p + 0.14, z_hi - 0.06, z_hi + 0.50)


def _add_gf_commercial_bay(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z_lo: float, z_hi: float,
    is_primary: bool = True,
) -> None:
    """Deep ground-floor stone-framed window / frontage bay with granite stallriser."""
    w = u1 - u0
    h = z_hi - z_lo
    if w < 0.9 or h < 1.35:
        return
    um = 0.5 * (u0 + u1)
    recess = 0.28 if is_primary else 0.22
    ft = 0.10

    # Bronze / dark-steel perimeter frame
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u0, u0 + ft, -recess, 0.04, z_lo, z_hi)
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u1 - ft, u1, -recess, 0.04, z_lo, z_hi)
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u0, u1, -recess, 0.04, z_hi - ft, z_hi)

    # Low dark granite stallriser
    z_stall = z_lo + min(0.60, h * 0.18)
    mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, u0 + ft, u1 - ft, -recess * 0.45, 0.06, z_lo, z_stall)

    # Recessed clear glazing
    gd = -recess + 0.05
    mesh.box_local('glass_clear', ox, oy, dx, dy, nx, ny, u0 + ft, u1 - ft, gd - 0.04, gd, z_stall, z_hi - ft)

    # Bronze transom & vertical mullions
    z_transom = z_hi - max(0.70, h * 0.25)
    mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, u0 + ft, u1 - ft, gd, gd + 0.07, z_transom - 0.05, z_transom + 0.05)
    n_mul = 2 if w > 2.1 else 1
    for i in range(1, n_mul + 1):
        ux = u0 + w * i / (n_mul + 1)
        mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, ux - 0.03, ux + 0.03, gd, gd + 0.06, z_stall, z_hi - ft)

    # Portland stone lintel & keystone
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, u0 - 0.12, u1 + 0.12, -0.02, 0.13, z_hi, z_hi + 0.26)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, um - 0.15, um + 0.15, 0.0, 0.19, z_hi - 0.05, z_hi + 0.36)


def _add_parapet_balustrade(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z0: float, height: float = 0.85,
) -> None:
    """Portland stone roof parapet balustrade with coping rail and spaced piers."""
    span = u1 - u0
    if span < 1.2:
        return
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, u0, u1, -0.26, 0.10, z0, z0 + 0.18)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, u0, u1, -0.30, 0.14, z0 + height - 0.16, z0 + height)
    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u0 + 0.08, u1 - 0.08, -0.24, -0.08, z0 + 0.18, z0 + height - 0.16)
    n_piers = max(2, int(round(span / 3.8)) + 1)
    for i in range(n_piers):
        up = u0 + span * i / (n_piers - 1)
        pu0 = max(u0, up - 0.24)
        pu1 = min(u1, up + 0.24)
        mesh.box_local('trim', ox, oy, dx, dy, nx, ny, pu0, pu1, -0.28, 0.16, z0, z0 + height + 0.07)


def build_refined(spec: dict) -> list:
    """Construct the refined 3D mesh payload for 265 Strand (OSM 309558916)."""
    mesh = ArchMesh(spec['label'])

    poly_data = spec['polygons'][0]
    ext_coords = [(float(p[0]), float(p[1])) for p in poly_data['exterior']]
    poly = sh.orient_polygons(Polygon(ext_coords))
    edges = poly_data['edges']

    # Vertical datum levels calibrated to z_ground_min=10.68, z_ground_max=14.00,
    # lidar_p75=41.54, z_current_max=42.72 (8 storeys above ground + rooftop plant)
    z_base = float(spec['z_ground_min']) - 0.60  # 10.08m (solidly below lowest Strand kerb)
    z_plinth_core = float(spec['z_ground_max']) + 0.30  # 14.30m
    z_gf_top = 17.40        # Top of Portland stone rusticated ground storey
    z_band_1 = 17.85        # Floor 1 (piano nobile) datum
    # Floors 1-5 in red brick with Portland stone dressings: 17.85 -> 34.35
    fl_heights = [3.45, 3.30, 3.30, 3.25, 3.20]
    z_floors = [z_band_1]
    for fh in fl_heights:
        z_floors.append(z_floors[-1] + fh)
    z_main_cornice = z_floors[-1]  # 34.35m
    z_attic_base = z_main_cornice + 0.65  # 35.00m
    z_eave = 37.85          # Top of Floor 6 Portland stone attic storey / mansard eave
    z_mansard_top = 41.55   # Top of Floor 7 dark-slate mansard (~lidar_p75=41.54m)
    z_plant_top = 43.10     # Setback rooftop plant screen (~z_current_max=42.72m)

    # 1. Core tripartite masonry shell (clean on party walls, dressed on exposed edges)
    mesh.extrude_polygon_walls('granite_dark', poly, z_base, z_plinth_core)
    mesh.extrude_polygon_walls('stone', poly, z_plinth_core, z_gf_top)
    mesh.extrude_polygon_walls('brick_red', poly, z_gf_top, z_main_cornice)
    mesh.extrude_polygon_walls('stone', poly, z_main_cornice, z_eave)

    # Classify exposed edges:
    # Primary Strand & Clement's Inn facades: edges 11, 12 (Strand), 16 (Clement's Inn E), 17 (NE chamfer)
    # Secondary street facades: edges 13, 14, 15, 18, 19, 20, 21, 22, 24, 25
    # West courtyard facades: edges 1..9
    primary_street_ids = {11, 12, 16, 17}
    courtyard_ids = {1, 2, 3, 4, 5, 6, 7, 8, 9}

    # 2. Facade architectural articulation on every non-party-wall edge
    for idx, edge in enumerate(edges):
        if edge.get('is_party_wall'):
            continue

        ox, oy = float(edge['p0'][0]), float(edge['p0'][1])
        dx, dy = float(edge['dir'][0]), float(edge['dir'][1])
        nx, ny = float(edge['normal'][0]), float(edge['normal'][1])
        el = float(edge['length'])
        zg0 = float(edge['z_ground_0'])
        zg1 = float(edge['z_ground_1'])
        zg_hi = max(zg0, zg1)

        is_primary = idx in primary_street_ids
        is_courtyard = idx in courtyard_ids

        # Sloped dark granite plinth & stone water-table coping adapting to street slope
        plinth_z = min(z_gf_top - 1.4, zg_hi + 0.55)
        mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, 0.0, el, -0.02, 0.09, z_base, plinth_z)
        mesh.box_local('stone_dark', ox, oy, dx, dy, nx, ny, -0.02, el + 0.02, -0.02, 0.14, plinth_z, plinth_z + 0.22)

        # Horizontal Portland stone string courses & entablatures
        # Ground-floor entablature belt course separating stone base from red brick shaft
        mesh.cornice_band(
            ox, oy, dx, dy, nx, ny, 0.0, el, z_gf_top - 0.08,
            m='trim', height=0.48, proj=0.32 if is_primary else 0.20, steps=2, dentils=False,
        )
        # Piano nobile sill/string band at top of Floor 1
        mesh.cornice_band(
            ox, oy, dx, dy, nx, ny, 0.0, el, z_floors[1] - 0.14,
            m='trim', height=0.24, proj=0.18 if is_primary else 0.11, steps=1, dentils=False,
        )
        # Upper mid-shaft stone band at top of Floor 3
        mesh.cornice_band(
            ox, oy, dx, dy, nx, ny, 0.0, el, z_floors[3] - 0.12,
            m='trim', height=0.20, proj=0.15 if is_primary else 0.09, steps=1, dentils=False,
        )
        # Bold stepped Portland stone main cornice at Floor 5 / Attic transition
        mesh.cornice_band(
            ox, oy, dx, dy, nx, ny, 0.0, el, z_main_cornice,
            m='trim', height=0.64 if is_primary else 0.48,
            proj=0.46 if is_primary else 0.28,
            steps=3, dentils=(is_primary and el > 5.0),
        )
        # Attic eave cornice at z_eave
        mesh.cornice_band(
            ox, oy, dx, dy, nx, ny, 0.0, el, z_eave - 0.30,
            m='trim', height=0.30, proj=0.24 if is_primary else 0.16, steps=2, dentils=False,
        )

        # Portland stone roof parapet balustrade on street edges
        if not is_courtyard and el >= 3.2:
            _add_parapet_balustrade(mesh, ox, oy, dx, dy, nx, ny, 0.06, el - 0.06, z_eave, height=0.82 if is_primary else 0.65)

        # Skip window subdivision on tiny structural jogs < 2.6m
        if el < 2.6:
            # Dress narrow jog corners with a clean stone pilaster strip
            if el >= 1.2:
                mesh.pilaster(ox, oy, dx, dy, nx, ny, el * 0.5, z_band_1, z_main_cornice, width=min(0.55, el * 0.45), proj=0.12, m='trim')
            continue

        # Bay rhythm calculation
        if idx == 12:      # Main Strand facade (24.30m)
            n_bays = 6
        elif idx == 16:    # Main Clement's Inn East facade (33.15m)
            n_bays = 8
        elif idx == 17:    # NE Chamfered Corner (11.40m)
            n_bays = 3
        elif idx == 5:     # Long West Courtyard Spine (17.61m)
            n_bays = 5
        else:
            target_pitch = 3.85 if is_primary else 3.65
            n_bays = max(1, int(round((el - 0.7) / target_pitch)))

        margin = 0.65 if is_primary else (0.50 if el > 5.0 else 0.35)
        step = (el - 2.0 * margin) / n_bays

        # Vertical Portland stone pilasters framing bays on primary & major secondary elevations
        if is_primary:
            for pi_idx in range(n_bays + 1):
                up = margin + pi_idx * step
                pw = 0.66 if (pi_idx == 0 or pi_idx == n_bays) else 0.52
                mesh.pilaster(
                    ox, oy, dx, dy, nx, ny,
                    uc=up, z0=z_band_1, z1=z_main_cornice,
                    width=pw, proj=0.18, m='trim', base_h=0.40, cap_h=0.38,
                )
                # Rusticated Portland stone ground-floor piers between portals/shopfronts
                gpw = 0.44 if (pi_idx == 0 or pi_idx == n_bays) else 0.36
                _add_rustication_bands(
                    mesh, ox, oy, dx, dy, nx, ny,
                    max(0.0, up - gpw), min(el, up + gpw),
                    plinth_z + 0.22, z_gf_top - 0.12,
                    m='stone_warm', course_h=0.62, proj=0.08,
                )
        elif el >= 4.2:
            # Corner & rhythmic stone pilasters on secondary streets and courtyard
            mesh.pilaster(ox, oy, dx, dy, nx, ny, 0.30, z_band_1, z_main_cornice, width=0.46, proj=0.13, m='trim')
            mesh.pilaster(ox, oy, dx, dy, nx, ny, el - 0.30, z_band_1, z_main_cornice, width=0.46, proj=0.13, m='trim')
            if n_bays >= 4:
                for pi_idx in range(2, n_bays, 2):
                    up = margin + pi_idx * step
                    mesh.pilaster(ox, oy, dx, dy, nx, ny, up, z_band_1, z_main_cornice, width=0.38, proj=0.11, m='trim')

        # Populate each bay across all 6 main masonry storeys (Ground + Floors 1-5 + Floor 6 Attic)
        for bi in range(n_bays):
            uc = margin + (bi + 0.5) * step
            t_u = uc / el
            zg_bay = zg0 + (zg1 - zg0) * t_u

            # --- Ground Storey (z_base .. z_gf_top) ---
            gf_lo = max(zg_bay + 0.12, z_base + 0.60)
            gf_hi = z_gf_top - 0.52

            # Main Strand entrance portal (center of Edge 12) & secondary Clement's Inn entrance (Edge 16 bay 4)
            is_strand_portal = (idx == 12 and bi == 2)
            is_clements_portal = (idx == 16 and bi == 4)

            if is_strand_portal:
                # Grand wider central Strand entrance portal
                portal_hw = min(step * 0.44, 1.55)
                _add_entrance_portal(mesh, ox, oy, dx, dy, nx, ny, uc - portal_hw, uc + portal_hw, gf_lo, gf_hi, is_main_strand=True)
            elif is_clements_portal:
                portal_hw = min(step * 0.42, 1.40)
                _add_entrance_portal(mesh, ox, oy, dx, dy, nx, ny, uc - portal_hw, uc + portal_hw, gf_lo, gf_hi, is_main_strand=False)
            elif is_primary:
                bay_hw = min(step * 0.36, 1.25)
                _add_gf_commercial_bay(mesh, ox, oy, dx, dy, nx, ny, uc - bay_hw, uc + bay_hw, gf_lo, gf_hi, is_primary=True)
            else:
                gf_win_lo = max(zg_bay + 0.80, plinth_z + 0.30)
                if gf_hi - gf_win_lo > 1.20:
                    bay_hw = min(step * 0.32, 0.96)
                    _compact_recessed_window(
                        mesh, ox, oy, dx, dy, nx, ny,
                        uc - bay_hw, uc + bay_hw, gf_win_lo, gf_hi - 0.10,
                        reveal_m='stone_warm', frame_m='shopfront_dark', glass_m='glass_clear',
                        sill_m='trim', lintel_m='trim', recess=0.20, keystone=True,
                    )

            # --- Upper Red-Brick Shaft Storeys (Floors 1-5) ---
            for fi in range(5):
                fz0 = z_floors[fi]
                fz1 = z_floors[fi + 1]
                fh = fz1 - fz0
                w_z0 = fz0 + (0.48 if fi == 0 else 0.58)
                w_z1 = fz1 - (0.58 if fi == 0 else 0.62)

                glass_m = 'window_warm' if ((idx * 3 + bi * 2 + fi) % 8 == 0) else 'pane'

                if is_primary:
                    win_hw = min(step * 0.31, 1.02)
                    # Feature pediment & Juliet balcony on Floor 1 piano nobile
                    is_feature_bay = (fi == 0) and (
                        (idx == 12 and bi in (1, 2, 3, 4))
                        or (idx == 17 and bi == 1)
                        or (idx == 16 and bi in (1, 3, 4, 6))
                    )
                    ped = 'triangular' if (fi == 0 and ((idx == 12 and bi == 2) or (idx == 17 and bi == 1) or (idx == 16 and bi == 4))) else ('cornice' if fi == 0 else None)
                    mesh.recessed_window(
                        ox, oy, dx, dy, nx, ny,
                        uc - win_hw, uc + win_hw, w_z0, w_z1,
                        reveal_m='stone_warm',
                        frame_m='ivory',
                        glass_m=glass_m,
                        sill_m='trim',
                        lintel_m='trim',
                        recess=0.23,
                        mullions=2 if fi == 0 else 1,
                        transoms=2 if fi == 0 else 1,
                        sill_proj=0.14,
                        lintel_h=0.22 if fi == 0 else 0.19,
                        lintel_proj=0.10,
                        keystone=(fi in (1, 2)),
                        pediment=ped,
                        balcony=is_feature_bay,
                        iron_m='iron',
                    )
                else:
                    win_hw = min(step * 0.30, 0.88)
                    _compact_recessed_window(
                        mesh, ox, oy, dx, dy, nx, ny,
                        uc - win_hw, uc + win_hw, w_z0, w_z1,
                        reveal_m='stone_warm',
                        frame_m='ivory',
                        glass_m=glass_m,
                        sill_m='trim',
                        lintel_m='trim',
                        recess=0.19,
                        keystone=(fi == 0),
                    )

            # --- Attic Portland Stone Storey (Floor 6: z_attic_base .. z_eave) ---
            att_z0 = z_attic_base + 0.45
            att_z1 = z_eave - 0.62
            if att_z1 - att_z0 > 1.0:
                win_hw = min(step * 0.28, 0.86 if is_primary else 0.78)
                _compact_recessed_window(
                    mesh, ox, oy, dx, dy, nx, ny,
                    uc - win_hw, uc + win_hw, att_z0, att_z1,
                    reveal_m='stone_warm',
                    frame_m='ivory',
                    glass_m='pane',
                    sill_m='trim',
                    lintel_m='trim',
                    recess=0.18,
                    keystone=False,
                )

    # 3. Steep Dark-Slate & Lead Mansard Roof (Floor 7: z_eave=37.85 -> z_mansard_top=41.55)
    mansard_inset = 1.75
    inner_roof = mesh.mansard_roof(
        poly,
        z_eave=z_eave,
        z_top=z_mansard_top,
        inset=mansard_inset,
        slope_m='slate_dark',
        cap_m='lead',
        parapet_m='trim',
        parapet_h=0.45,
    )

    # Lead crown roll along mansard top rim
    if inner_roof is not None and not inner_roof.is_empty and inner_roof.area > 12.0:
        crown_in = inner_roof.buffer(-0.26, join_style=2)
        if not crown_in.is_empty:
            crown_ring = inner_roof.difference(crown_in)
            if not crown_ring.is_empty:
                mesh.extrude_polygon_walls('lead', crown_ring, z_mansard_top - 0.05, z_mansard_top + 0.24)
                mesh.cap_polygon('lead', crown_ring, z_mansard_top + 0.24)

    # 4. 3D Lead-Cheeked Mansard Dormer Windows along exposed street & courtyard slopes
    for idx, edge in enumerate(edges):
        if edge.get('is_party_wall'):
            continue
        el = float(edge['length'])
        if el < 5.5:
            continue

        ox, oy = float(edge['p0'][0]), float(edge['p0'][1])
        dx, dy = float(edge['dir'][0]), float(edge['dir'][1])
        nx, ny = float(edge['normal'][0]), float(edge['normal'][1])
        is_primary = idx in primary_street_ids

        # Shift dormer origin inward along -normal to sit squarely on the mansard slope
        d_ox = ox - nx * 0.62
        d_oy = oy - ny * 0.62

        margin = 1.60 if is_primary else 1.85
        usable = el - 2.0 * margin
        if usable < 1.8:
            continue
        pitch = 4.20 if is_primary else 4.80
        n_dormers = max(1, int(round(usable / pitch)))
        step = usable / n_dormers

        for di in range(n_dormers):
            uc = margin + (di + 0.5) * step
            mesh.dormer_window(
                d_ox, d_oy, dx, dy, nx, ny,
                uc=uc, z0=z_eave + 0.62,
                width=1.42 if is_primary else 1.24,
                height=1.95,
                depth=1.45,
                cheek_m='lead',
                frame_m='ivory',
                glass_m='window_warm' if (idx + di) % 5 == 0 else 'pane',
                roof_m='lead',
            )

    # 5. Rooftop Screened Plant Enclosure, Glazed Skylight Lanterns & Brick/Stone Chimneys
    # Reference angle aligned with Clement's Inn East facade (Edge 16)
    e_east = edges[16]
    ang_east = atan2(float(e_east['dir'][1]), float(e_east['dir'][0]))
    e_strand = edges[12]
    ang_strand = atan2(float(e_strand['dir'][1]), float(e_strand['dir'][0]))

    if inner_roof is not None and not inner_roof.is_empty:
        # 5a. Setback acoustic plant screen (matching 2024 Westminster planning approval)
        plant_poly = inner_roof.buffer(-2.6, join_style=2)
        if not plant_poly.is_empty:
            parts = [plant_poly] if plant_poly.geom_type == 'Polygon' else list(plant_poly.geoms)
            for part in parts:
                if part.area < 20.0:
                    continue
                part = sh.orient_polygons(part)
                mesh.extrude_polygon_walls('zinc', part, z_mansard_top - 0.05, z_plant_top - 0.12)
                mesh.cap_polygon('gravel', part, z_plant_top - 0.12)
                # Top dark steel coping rim around plant screen
                rim_in = part.buffer(-0.24, join_style=2)
                if not rim_in.is_empty:
                    rim = part.difference(rim_in)
                    mesh.extrude_polygon_walls('steel', rim, z_plant_top - 0.15, z_plant_top)
                    mesh.cap_polygon('steel', rim, z_plant_top)

        # 5b. Glazed roof lanterns / atrium skylights over east spine and Strand wing
        lantern_specs = [
            (220.5, 234.0, 5.2, 2.4, ang_east),
            (218.5, 249.0, 4.0, 2.2, ang_east),
            (210.0, 217.5, 4.4, 2.2, ang_strand),
        ]
        for lx, ly, ll, lw, lang in lantern_specs:
            if inner_roof.contains(Point(lx, ly)):
                mesh.block('lead', lx, ly, z_mansard_top, ll, lw, 0.42, ang=lang)
                mesh.block('skylight', lx, ly, z_mansard_top + 0.42, ll - 0.35, lw - 0.35, 0.45, ang=lang, top='skylight')

        # 5c. Brick & Portland-stone chimney stacks with terracotta pots along party/inner roof lines
        chimney_specs = [
            (201.0, 217.5, ang_strand),
            (221.5, 222.0, ang_east),
            (221.0, 255.0, ang_east),
            (206.5, 250.5, ang_strand),
        ]
        for cx, cy, cang in chimney_specs:
            if inner_roof.contains(Point(cx, cy)):
                mesh.chimney_stack(
                    cx, cy, z_mansard_top - 0.25,
                    l=1.9, w=0.88, h=1.85, ang=cang,
                    body_m='brick_red', cap_m='trim', pot_m='terracotta', n_pots=3,
                )

    return mesh.to_payload()
