"""Refined architectural model for Building #42 (OSM 99952321): Burleigh House, 355-359 Strand.

Real-world architectural profile:
- Address: Burleigh House, 355-359 Strand, London WC2R 0HS (NE corner of Strand & Burleigh Street,
  immediately west of The Lyceum Tavern at 354 Strand and opposite Savoy Court / Savoy Hotel).
- Heritage & Era: Two Grade II listed retained street facades housing a reconstructed 6-storey
  commercial office building (refurbished by LSH Architects and White Red Architects with a
  communal rooftop terrace and screened rooftop plant):
  * 356-359 Strand (west ~24.45m of Strand + 18.79m Burleigh Street return, NHLE 1264303):
    Regency / Nash West Strand Improvements terrace (c. 1830) in cream stucco with giant-order
    classical pilasters spanning 1st & 2nd floors, moulded entablature with dentil cornice,
    3rd-floor attic storey with balustraded parapet, and dark granite/bronze ground-floor
    retail/restaurant shopfronts plus the main Burleigh House office reception entrance.
  * 355 Strand (east ~6.82m of Strand adjoining 354 Strand, NHLE 1264432): Late 18th-century
    Georgian 3-bay brick commercial townhouse front with dark-framed shopfront, gauged red-brick
    flat arches and stone keystones over recessed sash windows, stone cornice, and brick parapet.
- Rear Courtyard Elevations (North lightwells, Edges 3-10): London stock brick with recessed
  multi-pane office windows, stone sills, brick lintels, string courses, and cast-iron downpipes.
- Party Walls (East Edge 2 & North Edge 11): Clean flush stock-brick masonry with zero windows
  or protruding trim.
- Roofscape: 4th-floor dark slate mansard with lead-clad dormers, 5th-floor set-back glazed
  penthouse office and communal roof terrace with glazed balustrade and planters, central
  louvered plant screen & roof lantern (matching LiDAR p50=35.37m, p75=35.94m, top=36.90m),
  and party-wall brick chimney stacks with terracotta pots.
"""
from __future__ import annotations

from math import atan2, cos, hypot, sin
import shapely.geometry as sg
import shapely as sh

from refined_buildings.common import ArchMesh


def _safe_largest_poly(geom):
    if geom.is_empty:
        return None
    if geom.geom_type == 'Polygon':
        return sh.orient_polygons(geom)
    if geom.geom_type == 'MultiPolygon':
        best = max(geom.geoms, key=lambda g: g.area)
        return sh.orient_polygons(best)
    return None


def _add_canopy(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z_bot: float, proj: float = 0.85,
) -> None:
    """Bronze-framed glazed entrance canopy with tie-rods."""
    mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, u0, u1, -0.02, proj, z_bot, z_bot + 0.14)
    mesh.box_local('glass_clear', ox, oy, dx, dy, nx, ny, u0 + 0.12, u1 - 0.12, 0.06, proj - 0.08, z_bot + 0.04, z_bot + 0.11)
    for tu in (u0 + 0.24, u1 - 0.24):
        for k in range(3):
            t0, t1 = k / 3.0, (k + 1) / 3.0
            d0 = 0.02 + (proj - 0.14) * t0
            d1 = 0.02 + (proj - 0.14) * t1
            za = (z_bot + 0.62) - 0.48 * t1
            zb = (z_bot + 0.62) - 0.48 * t0 + 0.04
            mesh.box_local('iron', ox, oy, dx, dy, nx, ny, tu - 0.018, tu + 0.018, d0, d1, za, zb)


def _build_strand_facade(
    mesh: ArchMesh,
    edge: dict,
    z_base: float,
    z_gf_top: float,
    z_f1_top: float,
    z_f2_top: float,
    z_f3_top: float,
    z_eave: float,
) -> None:
    """Build the 31.27m Strand frontage: 356-359 Strand (Regency stucco) + 355 Strand (Georgian brick)."""
    ox, oy = edge['p0']
    dx, dy = edge['dir']
    nx, ny = edge['normal']
    L = edge['length']  # 31.274m

    # Architectural split between 356-359 Strand (west, Regency stucco) and 355 Strand (east, Georgian brick)
    u_split = 24.45
    z_plinth = 14.35
    z_sf_lo = z_plinth + 0.12
    z_sf_hi = z_gf_top - 0.85  # 17.35

    # =========================================================================
    # PART A: 356-359 STRAND (u = 0.0 .. 24.45m) — Regency Nash Stucco Terrace
    # =========================================================================

    # 1. Dark granite plinth extending down to z_base (wraps slightly at Burleigh St corner u=0)
    mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, -0.10, u_split, -0.06, 0.12, z_base, z_plinth)
    mesh.box_local('stone_dark', ox, oy, dx, dy, nx, ny, -0.12, u_split, -0.02, 0.16, z_plinth, z_sf_lo)

    # 2. Ground-floor dark bronze/granite shopfronts & Burleigh House office reception (z = 14.47 .. 17.35)
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, -0.04, u_split, -0.08, 0.06, z_sf_lo, z_sf_hi)

    # 8 structural bays along 356-359 Strand (bay width ~3.056m)
    n_bays_a = 8
    bay_w_a = u_split / n_bays_a
    bay_centers_a = [(i + 0.5) * bay_w_a for i in range(n_bays_a)]

    # Ground-floor rusticated stone/granite piers between bays
    for i in range(n_bays_a + 1):
        pu = i * bay_w_a
        pw = 0.28 if (i == 0 or i == n_bays_a) else 0.23
        u_lo = max(-0.08, pu - pw)
        u_hi = min(u_split, pu + pw)
        mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, u_lo, u_hi, -0.02, 0.22, z_base, z_sf_lo + 0.35)
        mesh.box_local('stone', ox, oy, dx, dy, nx, ny, u_lo, u_hi, -0.02, 0.20, z_sf_lo + 0.35, z_sf_hi)
        mesh.box_local('trim', ox, oy, dx, dy, nx, ny, u_lo - 0.02, u_hi + 0.02, 0.0, 0.25, z_sf_hi - 0.22, z_sf_hi + 0.06)

    # Populate ground-floor bays:
    # Bays 0-4 (u = 0..15.28): Restaurant & retail shopfronts (e.g. corner restaurant + Strand units)
    # Bay 5 (u = 15.28..18.34): Main Burleigh House office reception entrance with bronze portal & canopy
    # Bays 6-7 (u = 18.34..24.45): Retail shopfronts
    for i, uc in enumerate(bay_centers_a):
        bw0 = i * bay_w_a + 0.26
        bw1 = (i + 1) * bay_w_a - 0.26
        if i == 5:
            # Main office reception entrance: recessed dark lobby, bronze double doors, transom, canopy
            mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, bw0, bw1, -0.60, 0.14, z_base, z_plinth - 0.25)
            mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, bw0, bw1, -0.58, 0.06, z_plinth - 0.25, z_sf_hi)
            # Bronze portal surround
            mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, bw0, bw0 + 0.16, -0.52, 0.14, z_plinth - 0.25, z_sf_hi)
            mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, bw1 - 0.16, bw1, -0.52, 0.14, z_plinth - 0.25, z_sf_hi)
            mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, bw0, bw1, -0.52, 0.14, z_sf_hi - 0.18, z_sf_hi)
            # Recessed glazed double doors & warm lit lobby
            mesh.box_local('window_warm', ox, oy, dx, dy, nx, ny, bw0 + 0.20, bw1 - 0.20, -0.54, -0.46, z_plinth - 0.15, z_sf_hi - 0.22)
            mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, uc - 0.04, uc + 0.04, -0.48, -0.42, z_plinth - 0.15, z_sf_hi - 0.85)
            mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, bw0 + 0.18, bw1 - 0.18, -0.48, -0.40, z_sf_hi - 0.88, z_sf_hi - 0.78)
            _add_canopy(mesh, ox, oy, dx, dy, nx, ny, bw0 - 0.08, bw1 + 0.08, z_sf_hi - 0.12, proj=0.92)
        else:
            # Stallriser + large recessed shopfront display window (with entrance door in bay 2)
            mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, bw0, bw1, -0.02, 0.14, z_sf_lo, z_sf_lo + 0.58)
            mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, bw0 + 0.06, bw1 - 0.06, 0.11, 0.16, z_sf_lo + 0.10, z_sf_lo + 0.48)
            gm = 'window_warm' if i in (0, 1, 3, 6) else 'glass'
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny, bw0 + 0.04, bw1 - 0.04, z_sf_lo + 0.62, z_sf_hi - 0.12,
                reveal_m='shopfront_dark', frame_m='bronze', glass_m=gm,
                sill_m='granite_dark', lintel_m='shopfront_dark', recess=0.26,
                mullions=2, transoms=1, sill_proj=0.14, lintel_h=0.10, lintel_proj=0.08,
            )

    # Continuous dark fascia signband & projecting ground-floor entablature cornice
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, -0.08, u_split, -0.02, 0.22, z_sf_hi, z_sf_hi + 0.58)
    mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, 0.15, u_split - 0.15, 0.20, 0.25, z_sf_hi + 0.05, z_sf_hi + 0.10)
    mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, 0.15, u_split - 0.15, 0.20, 0.25, z_sf_hi + 0.48, z_sf_hi + 0.53)
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, -0.08, u_split, z_sf_hi + 0.58, m='trim', height=0.27, proj=0.34, steps=2, dentils=False)

    # 3. Upper cream stucco facade (1st, 2nd & 3rd floors: z = 18.20 .. 28.85)
    mesh.box_local('render_cream', ox, oy, dx, dy, nx, ny, -0.04, u_split, -0.08, 0.02, z_gf_top, z_eave)

    # Giant-order Regency pilasters spanning 1st & 2nd floors (z_gf_top .. z_f2_top - 0.42)
    z_entab = z_f2_top - 0.42  # 24.88m
    for i in range(n_bays_a + 1):
        pu = i * bay_w_a
        if i == 0:
            # Broad corner rusticated pier
            mesh.pilaster(ox, oy, dx, dy, nx, ny, 0.30, z_gf_top + 0.04, z_entab, width=0.64, proj=0.16, m='trim', base_h=0.42, cap_h=0.38)
        elif i == n_bays_a:
            mesh.pilaster(ox, oy, dx, dy, nx, ny, u_split - 0.26, z_gf_top + 0.04, z_entab, width=0.50, proj=0.14, m='trim', base_h=0.42, cap_h=0.38)
        else:
            pw = 0.52 if i in (2, 6) else 0.40
            mesh.pilaster(ox, oy, dx, dy, nx, ny, pu, z_gf_top + 0.04, z_entab, width=pw, proj=0.14, m='trim', base_h=0.40, cap_h=0.36)

    # 1st Floor (Piano Nobile: z_gf_top 18.20 .. z_f1_top 21.85)
    for i, uc in enumerate(bay_centers_a):
        ped = 'triangular' if i in (1, 4, 6) else 'cornice'
        gm = 'window_warm' if i in (1, 2, 5, 7) else 'pane'
        mesh.recessed_window(
            ox, oy, dx, dy, nx, ny, uc - 0.74, uc + 0.74, z_gf_top + 0.44, z_f1_top - 0.52,
            reveal_m='trim', frame_m='ivory', glass_m=gm,
            sill_m='stone', lintel_m='trim', recess=0.24,
            mullions=1, transoms=2, sill_proj=0.16, lintel_h=0.22, lintel_proj=0.11,
            keystone=(ped != 'triangular'), pediment=ped, balcony=True, iron_m='iron',
        )

    # Subtle 1st-to-2nd floor sill/string band
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, -0.06, u_split, -0.02, 0.14, z_f1_top - 0.06, z_f1_top + 0.16)

    # 2nd Floor (z_f1_top 21.85 .. z_entab 24.88)
    for i, uc in enumerate(bay_centers_a):
        gm = 'window_warm' if i in (0, 3, 6) else 'pane'
        mesh.recessed_window(
            ox, oy, dx, dy, nx, ny, uc - 0.70, uc + 0.70, z_f1_top + 0.42, z_entab - 0.36,
            reveal_m='trim', frame_m='ivory', glass_m=gm,
            sill_m='stone', lintel_m='trim', recess=0.22,
            mullions=1, transoms=2, sill_proj=0.14, lintel_h=0.20, lintel_proj=0.10,
            keystone=True, pediment='cornice', balcony=False,
        )

    # Bold Regency main entablature & dentil cornice above 2nd floor (z = 24.88 .. 25.40)
    mesh.box_local('stone', ox, oy, dx, dy, nx, ny, -0.08, u_split, -0.02, 0.12, z_entab, z_entab + 0.14)
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, -0.08, u_split, z_entab + 0.14, m='trim', height=0.40, proj=0.44, steps=3, dentils=True)

    # 3rd Floor (Attic storey above main cornice: z = 25.40 .. 28.40)
    for i, uc in enumerate(bay_centers_a):
        gm = 'pane' if i % 2 == 0 else 'window_warm'
        mesh.recessed_window(
            ox, oy, dx, dy, nx, ny, uc - 0.66, uc + 0.66, z_f2_top + 0.50, z_f3_top - 0.34,
            reveal_m='trim', frame_m='ivory', glass_m=gm,
            sill_m='stone', lintel_m='trim', recess=0.20,
            mullions=1, transoms=1, sill_proj=0.13, lintel_h=0.18, lintel_proj=0.08,
            keystone=False, pediment=None, balcony=False,
        )
        # Subtle attic pilaster strips between windows
        if i > 0:
            mesh.box_local('trim', ox, oy, dx, dy, nx, ny, i * bay_w_a - 0.18, i * bay_w_a + 0.18, 0.0, 0.09, z_f2_top + 0.10, z_f3_top + 0.02)

    # Attic cornice & classical balustraded parapet (z = 28.40 .. 29.70)
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, -0.08, u_split, z_f3_top, m='trim', height=z_eave - z_f3_top, proj=0.38, steps=3, dentils=False)
    z_par = z_eave + 0.78
    mesh.box_local('render_cream', ox, oy, dx, dy, nx, ny, -0.06, u_split, -0.32, 0.08, z_eave, z_par)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, -0.10, u_split + 0.02, -0.36, 0.16, z_par, z_par + 0.14)
    # Recessed balustrade panels per bay
    for i in range(n_bays_a):
        pu0 = i * bay_w_a + 0.45
        pu1 = (i + 1) * bay_w_a - 0.45
        mesh.box_local('stone', ox, oy, dx, dy, nx, ny, pu0, pu1, 0.04, 0.11, z_eave + 0.12, z_par - 0.10)
        for bi in range(5):
            bu = pu0 + 0.14 + bi * (pu1 - pu0 - 0.28) / 4.0
            mesh.box_local('trim', ox, oy, dx, dy, nx, ny, bu - 0.045, bu + 0.045, 0.06, 0.14, z_eave + 0.14, z_par - 0.12)

    # =========================================================================
    # PART B: 355 STRAND (u = 24.45 .. 31.274m) — Late 18th-C Georgian Brick
    # =========================================================================
    w_b = L - u_split  # 6.824m
    # Keep strictly <= L at east party wall (u = L)
    mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, u_split, L, -0.06, 0.10, z_base, z_plinth)
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u_split, L, -0.06, 0.06, z_plinth, z_sf_hi)

    # Traditional 3-bay dark-timber / granite Georgian-era retail shopfront
    for pu in (u_split + 0.18, u_split + w_b * 0.50, L - 0.18):
        mesh.box_local('timber_dark', ox, oy, dx, dy, nx, ny, max(u_split, pu - 0.18), min(L, pu + 0.18), -0.02, 0.18, z_plinth, z_sf_hi)
    for su0, su1 in ((u_split + 0.42, u_split + w_b * 0.50 - 0.22), (u_split + w_b * 0.50 + 0.22, L - 0.42)):
        mesh.box_local('timber_dark', ox, oy, dx, dy, nx, ny, su0, su1, -0.02, 0.12, z_plinth, z_plinth + 0.65)
        mesh.recessed_window(
            ox, oy, dx, dy, nx, ny, su0 + 0.04, su1 - 0.04, z_plinth + 0.68, z_sf_hi - 0.14,
            reveal_m='timber_dark', frame_m='timber_dark', glass_m='window_warm',
            sill_m='timber_dark', lintel_m='timber_dark', recess=0.22,
            mullions=1, transoms=1, sill_proj=0.12, lintel_h=0.10, lintel_proj=0.08,
        )
    # Shopfront fascia & moulded cornice
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u_split, L, -0.02, 0.20, z_sf_hi, z_sf_hi + 0.58)
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, u_split + 0.30, L - 0.30, 0.18, 0.23, z_sf_hi + 0.10, z_sf_hi + 0.14)
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, u_split + 0.30, L - 0.30, 0.18, 0.23, z_sf_hi + 0.44, z_sf_hi + 0.48)
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, u_split, L - 0.04, z_sf_hi + 0.58, m='timber_dark', height=0.27, proj=0.30, steps=2, dentils=False)

    # Upper Georgian brickwork (1st, 2nd & 3rd floors: z = 18.20 .. 28.85)
    mesh.box_local('brick', ox, oy, dx, dy, nx, ny, u_split, L, -0.08, 0.02, z_gf_top, z_eave)

    # 3 Georgian sash window bays
    bays_b = [u_split + w_b * (k + 0.5) / 3.0 for k in range(3)]
    floor_specs_b = [
        (z_gf_top + 0.46, z_f1_top - 0.52, 1, 2, True),
        (z_f1_top + 0.44, z_f2_top - 0.48, 1, 2, False),
        (z_f2_top + 0.48, z_f3_top - 0.36, 1, 1, False),
    ]
    for f_idx, (wz0, wz1, mul, trn, has_balc) in enumerate(floor_specs_b):
        for b_idx, uc in enumerate(bays_b):
            gm = 'window_warm' if (f_idx == 0 and b_idx == 1) else 'pane'
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny, uc - 0.56, uc + 0.56, wz0, wz1,
                reveal_m='brick_dark', frame_m='ivory', glass_m=gm,
                sill_m='stone', lintel_m='brick_red', recess=0.22,
                mullions=mul, transoms=trn, sill_proj=0.13, lintel_h=0.26, lintel_proj=0.06,
                keystone=True, pediment=None, balcony=has_balc, iron_m='iron',
            )
    # Stone string courses, cornice & brick parapet with stone coping
    mesh.box_local('stone', ox, oy, dx, dy, nx, ny, u_split, L, -0.02, 0.10, z_f1_top - 0.04, z_f1_top + 0.14)
    mesh.box_local('stone', ox, oy, dx, dy, nx, ny, u_split, L, -0.02, 0.12, z_f2_top - 0.04, z_f2_top + 0.16)
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, u_split, L - 0.06, z_f3_top, m='stone', height=z_eave - z_f3_top, proj=0.32, steps=2, dentils=False)
    mesh.box_local('brick', ox, oy, dx, dy, nx, ny, u_split, L, -0.32, 0.06, z_eave, z_eave + 0.72)
    mesh.box_local('stone', ox, oy, dx, dy, nx, ny, u_split, L, -0.36, 0.14, z_eave + 0.72, z_eave + 0.86)


def _build_burleigh_facade(
    mesh: ArchMesh,
    edge: dict,
    z_base: float,
    z_gf_top: float,
    z_f1_top: float,
    z_f2_top: float,
    z_f3_top: float,
    z_eave: float,
) -> None:
    """Build the 18.79m Burleigh Street return facade (Edge 0, Regency cream stucco, 5 bays)."""
    ox, oy = edge['p0']
    dx, dy = edge['dir']
    nx, ny = edge['normal']
    L = edge['length']  # 18.788m (u=0 is north party wall Edge 11; u=L is Strand corner)

    z_plinth = 14.70
    z_sf_lo = z_plinth + 0.12
    z_sf_hi = z_gf_top - 0.85  # 17.35

    # 1. Dark granite plinth (flush at u=0 north party wall, wraps slightly at u=L Strand corner)
    mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, 0.0, L + 0.10, -0.06, 0.12, z_base, z_plinth)
    mesh.box_local('stone_dark', ox, oy, dx, dy, nx, ny, 0.0, L + 0.12, -0.02, 0.16, z_plinth, z_sf_lo)

    # 2. Ground-floor commercial return & secondary service/office entrance
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, 0.0, L + 0.04, -0.08, 0.06, z_sf_lo, z_sf_hi)

    n_bays = 5
    bay_w = L / n_bays
    bay_centers = [(i + 0.5) * bay_w for i in range(n_bays)]

    for i in range(n_bays + 1):
        pu = i * bay_w
        pw = 0.28 if (i == 0 or i == n_bays) else 0.23
        u_lo = max(0.0, pu - pw)
        u_hi = min(L + 0.08, pu + pw)
        mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, u_lo, u_hi, -0.02, 0.22, z_base, z_sf_lo + 0.35)
        mesh.box_local('stone', ox, oy, dx, dy, nx, ny, u_lo, u_hi, -0.02, 0.20, z_sf_lo + 0.35, z_sf_hi)
        mesh.box_local('trim', ox, oy, dx, dy, nx, ny, max(0.0, u_lo - 0.02), min(L + 0.10, u_hi + 0.02), 0.0, 0.25, z_sf_hi - 0.22, z_sf_hi + 0.06)

    for i, uc in enumerate(bay_centers):
        bw0 = i * bay_w + 0.28
        bw1 = (i + 1) * bay_w - 0.28
        if i == 1:
            # Secondary Burleigh Street commercial/service doorway
            mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, bw0, bw1, -0.45, 0.06, z_base, z_sf_hi)
            mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, bw0 + 0.10, bw1 - 0.10, -0.40, -0.34, z_plinth - 0.10, z_sf_hi - 0.72)
            mesh.box_local('window_warm', ox, oy, dx, dy, nx, ny, bw0 + 0.14, bw1 - 0.14, -0.40, -0.32, z_sf_hi - 0.66, z_sf_hi - 0.16)
        else:
            mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, bw0, bw1, -0.02, 0.14, z_sf_lo, z_sf_lo + 0.58)
            gm = 'window_warm' if i >= 3 else 'glass'
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny, bw0 + 0.04, bw1 - 0.04, z_sf_lo + 0.62, z_sf_hi - 0.12,
                reveal_m='shopfront_dark', frame_m='bronze', glass_m=gm,
                sill_m='granite_dark', lintel_m='shopfront_dark', recess=0.24,
                mullions=2, transoms=1, sill_proj=0.14, lintel_h=0.10, lintel_proj=0.08,
            )

    # Fascia & ground-floor cornice
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, 0.0, L + 0.08, -0.02, 0.22, z_sf_hi, z_sf_hi + 0.58)
    mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, 0.15, L - 0.10, 0.20, 0.25, z_sf_hi + 0.05, z_sf_hi + 0.10)
    mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, 0.15, L - 0.10, 0.20, 0.25, z_sf_hi + 0.48, z_sf_hi + 0.53)
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.06, L + 0.08, z_sf_hi + 0.58, m='trim', height=0.27, proj=0.34, steps=2, dentils=False)

    # 3. Upper cream stucco facade matching 356-359 Strand
    mesh.box_local('render_cream', ox, oy, dx, dy, nx, ny, 0.0, L + 0.04, -0.08, 0.02, z_gf_top, z_eave)

    z_entab = z_f2_top - 0.42
    for i in range(n_bays + 1):
        pu = i * bay_w
        if i == 0:
            mesh.pilaster(ox, oy, dx, dy, nx, ny, 0.28, z_gf_top + 0.04, z_entab, width=0.52, proj=0.14, m='trim', base_h=0.40, cap_h=0.36)
        elif i == n_bays:
            mesh.pilaster(ox, oy, dx, dy, nx, ny, L - 0.30, z_gf_top + 0.04, z_entab, width=0.64, proj=0.16, m='trim', base_h=0.42, cap_h=0.38)
        else:
            mesh.pilaster(ox, oy, dx, dy, nx, ny, pu, z_gf_top + 0.04, z_entab, width=0.44, proj=0.14, m='trim', base_h=0.40, cap_h=0.36)

    # 1st Floor (Piano Nobile)
    for i, uc in enumerate(bay_centers):
        ped = 'triangular' if i == 2 else 'cornice'
        gm = 'window_warm' if i in (2, 4) else 'pane'
        mesh.recessed_window(
            ox, oy, dx, dy, nx, ny, uc - 0.78, uc + 0.78, z_gf_top + 0.44, z_f1_top - 0.52,
            reveal_m='trim', frame_m='ivory', glass_m=gm,
            sill_m='stone', lintel_m='trim', recess=0.24,
            mullions=1, transoms=2, sill_proj=0.16, lintel_h=0.22, lintel_proj=0.11,
            keystone=(ped != 'triangular'), pediment=ped, balcony=True, iron_m='iron',
        )

    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, 0.0, L + 0.06, -0.02, 0.14, z_f1_top - 0.06, z_f1_top + 0.16)

    # 2nd Floor
    for i, uc in enumerate(bay_centers):
        gm = 'window_warm' if i in (1, 3) else 'pane'
        mesh.recessed_window(
            ox, oy, dx, dy, nx, ny, uc - 0.74, uc + 0.74, z_f1_top + 0.42, z_entab - 0.36,
            reveal_m='trim', frame_m='ivory', glass_m=gm,
            sill_m='stone', lintel_m='trim', recess=0.22,
            mullions=1, transoms=2, sill_proj=0.14, lintel_h=0.20, lintel_proj=0.10,
            keystone=True, pediment='cornice', balcony=False,
        )

    # Main entablature & dentil cornice above 2nd floor
    mesh.box_local('stone', ox, oy, dx, dy, nx, ny, 0.0, L + 0.08, -0.02, 0.12, z_entab, z_entab + 0.14)
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.10, L + 0.08, z_entab + 0.14, m='trim', height=0.40, proj=0.44, steps=3, dentils=True)

    # 3rd Floor (Attic storey)
    for i, uc in enumerate(bay_centers):
        mesh.recessed_window(
            ox, oy, dx, dy, nx, ny, uc - 0.68, uc + 0.68, z_f2_top + 0.50, z_f3_top - 0.34,
            reveal_m='trim', frame_m='ivory', glass_m='pane',
            sill_m='stone', lintel_m='trim', recess=0.20,
            mullions=1, transoms=1, sill_proj=0.13, lintel_h=0.18, lintel_proj=0.08,
            keystone=False, pediment=None, balcony=False,
        )
        if i > 0:
            mesh.box_local('trim', ox, oy, dx, dy, nx, ny, i * bay_w - 0.18, i * bay_w + 0.18, 0.0, 0.09, z_f2_top + 0.10, z_f3_top + 0.02)

    # Attic cornice & classical balustraded parapet
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.10, L + 0.08, z_f3_top, m='trim', height=z_eave - z_f3_top, proj=0.38, steps=3, dentils=False)
    z_par = z_eave + 0.78
    mesh.box_local('render_cream', ox, oy, dx, dy, nx, ny, 0.0, L + 0.06, -0.32, 0.08, z_eave, z_par)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, 0.0, L + 0.10, -0.36, 0.16, z_par, z_par + 0.14)
    for i in range(n_bays):
        pu0 = i * bay_w + 0.50
        pu1 = (i + 1) * bay_w - 0.50
        mesh.box_local('stone', ox, oy, dx, dy, nx, ny, pu0, pu1, 0.04, 0.11, z_eave + 0.12, z_par - 0.10)
        for bi in range(5):
            bu = pu0 + 0.15 + bi * (pu1 - pu0 - 0.30) / 4.0
            mesh.box_local('trim', ox, oy, dx, dy, nx, ny, bu - 0.045, bu + 0.045, 0.06, 0.14, z_eave + 0.14, z_par - 0.12)


def _build_rear_lightwell_facade(
    mesh: ArchMesh,
    edge: dict,
    edge_idx: int,
    z_base: float,
    z_gf_top: float,
    z_f1_top: float,
    z_f2_top: float,
    z_f3_top: float,
    z_eave: float,
) -> None:
    """Build authentic London stock-brick rear courtyard / lightwell elevations (Edges 3-10)."""
    ox, oy = edge['p0']
    dx, dy = edge['dir']
    nx, ny = edge['normal']
    L = edge['length']

    z_plinth = max(edge['z_ground_0'], edge['z_ground_1']) + 0.35
    mesh.box_local('brick_dark', ox, oy, dx, dy, nx, ny, 0.0, L, -0.05, 0.05, z_base, z_plinth)

    # Window bay layout adapted to each stepped lightwell edge length
    if L >= 7.5:
        bays = [L * 0.22, L * 0.50, L * 0.78]
        hw = 0.62
    elif L >= 4.6:
        bays = [L * 0.30, L * 0.70]
        hw = 0.58
    elif L >= 2.8:
        bays = [L * 0.50]
        hw = 0.54
    else:
        bays = []
        hw = 0.0

    floors = [
        (z_plinth + 0.65, z_gf_top - 0.55, 1, 1),
        (z_gf_top + 0.48, z_f1_top - 0.48, 1, 2),
        (z_f1_top + 0.46, z_f2_top - 0.46, 1, 2),
        (z_f2_top + 0.46, z_f3_top - 0.38, 1, 1),
    ]
    for f_idx, (wz0, wz1, mul, trn) in enumerate(floors):
        for b_idx, uc in enumerate(bays):
            gm = 'window_warm' if ((edge_idx + f_idx + b_idx) % 5 == 0) else 'pane'
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny, uc - hw, uc + hw, wz0, wz1,
                reveal_m='stock', frame_m='ivory', glass_m=gm,
                sill_m='stone', lintel_m='brick_red', recess=0.16,
                mullions=mul, transoms=trn, sill_proj=0.10, lintel_h=0.20, lintel_proj=0.04,
            )

    # Subtle stone string course & eave coping
    mesh.box_local('stone', ox, oy, dx, dy, nx, ny, 0.0, L, -0.02, 0.08, z_gf_top - 0.06, z_gf_top + 0.10)
    mesh.box_local('stone', ox, oy, dx, dy, nx, ny, 0.0, L, -0.02, 0.12, z_eave - 0.16, z_eave + 0.04)

    # Cast-iron rainwater downpipes on two key lightwell returns
    if edge_idx in (3, 7):
        dp_u = 0.32
        px = ox + dp_u * dx + 0.08 * nx
        py = oy + dp_u * dy + 0.08 * ny
        mesh.cylinder('iron', px, py, z_base + 0.5, 0.055, 0.055, z_eave - z_base - 0.6, n=8)
        mesh.box_local('iron', ox, oy, dx, dy, nx, ny, dp_u - 0.13, dp_u + 0.13, 0.0, 0.20, z_eave - 0.52, z_eave - 0.22)


def _build_penthouse_glazing(
    mesh: ArchMesh,
    pent_poly,
    z_lo: float,
    z_hi: float,
) -> None:
    """Articulate the 5th-floor set-back modern glazed office penthouse with bronze mullions & coping."""
    pts = list(pent_poly.exterior.coords)
    for a, b in zip(pts, pts[1:]):
        vx, vy = b[0] - a[0], b[1] - a[1]
        L = hypot(vx, vy)
        if L < 1.8:
            continue
        dx, dy = vx / L, vy / L
        nx, ny = dy, -dx  # outward normal for CCW ring
        # Continuous bronze fascia coping & spandrel
        mesh.box_local('bronze', a[0], a[1], dx, dy, nx, ny, 0.0, L, -0.04, 0.10, z_hi - 0.34, z_hi + 0.08)
        mesh.box_local('stone_dark', a[0], a[1], dx, dy, nx, ny, 0.0, L, -0.04, 0.08, z_lo, z_lo + 0.34)
        # Curtain-wall glazing bays along long elevations
        n_panes = max(1, int(L / 2.2))
        pw = L / n_panes
        for k in range(n_panes):
            u0 = k * pw + 0.12
            u1 = (k + 1) * pw - 0.12
            if u1 - u0 < 0.6:
                continue
            gm = 'window_warm' if (k % 3 == 1) else 'glass'
            mesh.box_local(gm, a[0], a[1], dx, dy, nx, ny, u0, u1, -0.02, 0.05, z_lo + 0.34, z_hi - 0.34)
            mesh.box_local('bronze', a[0], a[1], dx, dy, nx, ny, u0 - 0.06, u0 + 0.06, 0.0, 0.11, z_lo + 0.30, z_hi - 0.30)
            mesh.box_local('bronze', a[0], a[1], dx, dy, nx, ny, u1 - 0.06, u1 + 0.06, 0.0, 0.11, z_lo + 0.30, z_hi - 0.30)


def _build_roof_terrace_railing(
    mesh: ArchMesh,
    terrace_poly,
    z_deck: float,
    h: float = 1.08,
) -> None:
    """Glazed communal roof terrace balustrade along the 5th-floor terrace perimeter."""
    pts = list(terrace_poly.exterior.coords)
    for a, b in zip(pts, pts[1:]):
        vx, vy = b[0] - a[0], b[1] - a[1]
        L = hypot(vx, vy)
        if L < 1.2:
            continue
        dx, dy = vx / L, vy / L
        nx, ny = dy, -dx
        # Glass infill & steel handrail
        mesh.box_local('glass_clear', a[0], a[1], dx, dy, nx, ny, 0.05, L - 0.05, -0.03, 0.02, z_deck + 0.12, z_deck + h - 0.06)
        mesh.box_local('steel', a[0], a[1], dx, dy, nx, ny, 0.0, L, -0.04, 0.04, z_deck + h - 0.06, z_deck + h)
        # Balustrade posts every ~1.8m
        n_posts = max(2, int(L / 1.8) + 1)
        for k in range(n_posts):
            up = L * k / (n_posts - 1)
            mesh.box_local('steel', a[0], a[1], dx, dy, nx, ny, up - 0.03, up + 0.03, -0.04, 0.04, z_deck, z_deck + h)


def build_refined(spec: dict) -> list:
    mesh = ArchMesh(spec['label'])
    poly_spec = spec['polygons'][0]
    ext_pts = poly_spec['exterior']
    poly = sh.orient_polygons(sg.Polygon(ext_pts))
    edges = poly_spec['edges']

    # Vertical datum anchored to ground & LiDAR (z_ground_min=13.42, p50=35.37, p75=35.94, top=36.90, p95=37.31)
    z_base = spec['z_ground_min'] - 1.50  # 11.92m
    z_gf_top = 18.20
    z_f1_top = 21.85
    z_f2_top = 25.30
    z_f3_top = 28.40
    z_eave = 28.85
    z_m1_top = 32.10   # 4th-floor mansard top / 5th-floor communal roof terrace deck
    z_m2_top = 35.55   # 5th-floor penthouse office roof deck (matches lidar_p50=35.37)
    z_par_top = 35.95  # Penthouse parapet coping (matches lidar_p75=35.94)

    # 1. Core massing shell: London stock brick walls from z_base to z_eave.
    # Party walls (Edge 2 East & Edge 11 North) stay clean flush stock brick.
    mesh.extrude_polygon_walls('stock', poly, z_base, z_eave)

    # 2. Articulate all non-party-wall edges
    for idx, edge in enumerate(edges):
        if edge['is_party_wall']:
            continue
        if idx == 1:
            _build_strand_facade(
                mesh, edge, z_base, z_gf_top, z_f1_top, z_f2_top, z_f3_top, z_eave
            )
        elif idx == 0:
            _build_burleigh_facade(
                mesh, edge, z_base, z_gf_top, z_f1_top, z_f2_top, z_f3_top, z_eave
            )
        else:
            _build_rear_lightwell_facade(
                mesh, edge, idx, z_base, z_gf_top, z_f1_top, z_f2_top, z_f3_top, z_eave
            )

    # 3. 4th-floor dark slate mansard roof (z_eave=28.85 -> z_m1_top=32.10)
    inner_m1 = mesh.mansard_roof(
        poly, z_eave, z_m1_top, inset=1.35,
        slope_m='slate_dark', cap_m='lead', parapet_m='stone', parapet_h=0.58,
    )

    # 4. Lead-clad mansard dormers along Strand (Edge 1) and Burleigh Street (Edge 0)
    strand_edge = edges[1]
    sox, soy = strand_edge['p0']
    sdx, sdy = strand_edge['dir']
    snx, sny = strand_edge['normal']
    strand_ang = atan2(sdy, sdx)

    # 8 dormers on 356-359 Strand + 3 dormers on 355 Strand
    u_split = 24.45
    bay_w_a = u_split / 8.0
    dormer_u_strand = [(i + 0.5) * bay_w_a for i in range(8)] + [
        u_split + (strand_edge['length'] - u_split) * (k + 0.5) / 3.0 for k in range(3)
    ]
    for du in dormer_u_strand:
        mesh.dormer_window(
            sox - 0.68 * snx, soy - 0.68 * sny, sdx, sdy, snx, sny,
            du, z_eave + 0.25,
            width=1.32, height=1.82, depth=1.25,
            cheek_m='lead', frame_m='ivory', glass_m='pane', roof_m='lead',
        )

    burleigh_edge = edges[0]
    box, boy = burleigh_edge['p0']
    bdx, bdy = burleigh_edge['dir']
    bnx, bny = burleigh_edge['normal']
    bay_w_b = burleigh_edge['length'] / 5.0
    for i in range(5):
        du = (i + 0.5) * bay_w_b
        mesh.dormer_window(
            box - 0.68 * bnx, boy - 0.68 * bny, bdx, bdy, bnx, bny,
            du, z_eave + 0.25,
            width=1.36, height=1.82, depth=1.25,
            cheek_m='lead', frame_m='ivory', glass_m='pane', roof_m='lead',
        )

    # 5. 5th-floor set-back glazed penthouse office & communal roof terrace (z_m1_top=32.10 -> z_m2_top=35.55)
    # Terrace decking ring on top of inner_m1 + glazed balustrade near outer mansard edge
    terrace_rail_poly = _safe_largest_poly(poly.buffer(-1.60, join_style=2))
    if terrace_rail_poly is not None and terrace_rail_poly.area > 20.0:
        mesh.cap_polygon('york', terrace_rail_poly, z_m1_top + 0.04)
        _build_roof_terrace_railing(mesh, terrace_rail_poly, z_m1_top + 0.04, h=1.08)

    pent_poly = _safe_largest_poly(poly.buffer(-2.85, join_style=2))
    if pent_poly is not None and pent_poly.area > 20.0:
        mesh.extrude_polygon_walls('slate_dark', pent_poly, z_m1_top, z_m2_top)
        _build_penthouse_glazing(mesh, pent_poly, z_m1_top, z_m2_top)
        # Penthouse roof slab & parapet coping (reaches z_par_top = 35.95, matching lidar_p75=35.94)
        mesh.cap_polygon('gravel', pent_poly, z_m2_top)
        p_in = pent_poly.buffer(-0.36, join_style=2)
        p_ring = pent_poly.difference(p_in)
        if not p_ring.is_empty:
            mesh.extrude_polygon_walls('lead', p_ring, z_m2_top, z_par_top)
            mesh.cap_polygon('lead', p_ring, z_par_top)

    # Communal roof terrace planters along the Strand-facing terrace edge (u = 4..26m, inset ~2.2m from Strand)
    for pu in (5.0, 10.5, 16.0, 21.5, 26.5):
        px = sox + pu * sdx - 2.15 * snx
        py = soy + pu * sdy - 2.15 * sny
        mesh.block('timber_dark', px, py, z_m1_top + 0.04, 1.85, 0.58, 0.52, strand_ang, top='soil')
        for lu in (-0.52, 0.0, 0.52):
            mesh.cylinder('leaf2', px + lu * sdx, py + lu * sdy, z_m1_top + 0.54, 0.24, 0.16, 0.42, n=7)

    # 6. Rooftop mechanical plant screen, glazed atrium skylight & lift overrun (rising to z ~ 36.90m)
    # Central-west plant enclosure (strictly inside pent_poly)
    c1x = sox + 10.5 * sdx - 7.8 * snx
    c1y = soy + 10.5 * sdy - 7.8 * sny
    mesh.block('zinc', c1x, c1y, z_m2_top, 7.60, 4.40, 1.32, strand_ang, top='lead')
    # Louvered screening bands around plant enclosure
    for lz in (z_m2_top + 0.25, z_m2_top + 0.55, z_m2_top + 0.85, z_m2_top + 1.12):
        mesh.block('steel', c1x, c1y, lz, 7.72, 4.52, 0.08, strand_ang)
    # Twin AHU condensers inside/beside plant enclosure
    for du in (-1.8, 1.8):
        ax = c1x + du * sdx
        ay = c1y + du * sdy
        mesh.cylinder('steel', ax, ay, z_m2_top + 1.32, 0.45, 0.45, 0.18, n=10)

    # Central-east glazed roof lantern / atrium skylight & lift overrun (z_m2_top .. 36.88m)
    c2x = sox + 20.8 * sdx - 6.8 * snx
    c2y = soy + 20.8 * sdy - 6.8 * sny
    mesh.block('lead', c2x, c2y, z_m2_top, 5.20, 3.20, 0.45, strand_ang)
    mesh.block('skylight', c2x, c2y, z_m2_top + 0.45, 4.85, 2.85, 0.65, strand_ang, top='skylight')
    mesh.block('iron', c2x, c2y, z_m2_top + 1.10, 4.95, 0.14, 0.09, strand_ang)
    for lu in (-1.6, 0.0, 1.6):
        mesh.block('iron', c2x + lu * sdx, c2y + lu * sdy, z_m2_top + 0.45, 0.08, 2.95, 0.68, strand_ang)

    # Lift motor room / stair overrun beside east core (tops at 36.90m matching z_current_max)
    c3x = sox + 26.2 * sdx - 6.0 * snx
    c3y = soy + 26.2 * sdy - 6.0 * sny
    mesh.block('zinc', c3x, c3y, z_m2_top, 3.40, 2.80, 1.35, strand_ang, top='lead')

    # 7. Historic brick chimney stacks along East (Edge 2) and North (Edge 11) party walls
    east_edge = edges[2]
    eox, eoy = east_edge['p0']
    edx, edy = east_edge['dir']
    enx, eny = east_edge['normal']
    east_ang = atan2(edy, edx)
    ec_x = eox + 5.60 * edx - 0.68 * enx
    ec_y = eoy + 5.60 * edy - 0.68 * eny
    mesh.chimney_stack(
        ec_x, ec_y, z_m1_top - 0.10,
        l=2.20, w=0.85, h=3.85, ang=east_ang,
        body_m='brick', cap_m='stone', pot_m='terracotta', n_pots=4,
    )

    north_edge = edges[11]
    nox, noy = north_edge['p0']
    ndx, ndy = north_edge['dir']
    nnx, nny = north_edge['normal']
    north_ang = atan2(ndy, ndx)
    nc_x = nox + 3.60 * ndx - 0.68 * nnx
    nc_y = noy + 3.60 * ndy - 0.68 * nny
    mesh.chimney_stack(
        nc_x, nc_y, z_m1_top - 0.10,
        l=2.10, w=0.85, h=3.80, ang=north_ang,
        body_m='stock', cap_m='stone', pot_m='terracotta', n_pots=4,
    )

    return mesh.to_payload()
