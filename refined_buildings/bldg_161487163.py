"""Refined architectural model for Building #40 (OSM 161487163):
Savoy Strand (formerly Norman House), 105-109 Strand, London WC2R 0AA.

Real-world architectural profile:
- Address: 105-109 Strand, WC2R 0AA (southwest corner of Strand and Savoy Street,
  backing onto Savoy Row / Savoy Steps and Queen's Chapel of the Savoy, adjoining
  the Savoy Hotel / Savoy Buildings complex on its west party wall).
- Era & Style: Interwar Neo-Classical / Beaux-Arts commercial block built 1923-24
  by Trehearne & Norman for the Duchy of Lancaster, extensively refurbished and
  extended 2018-2022 by Orms Designers & Architects Ltd (glazing by Novum Structures).
- Massing & Levels:
  - Sloped site dropping ~4.1m from Strand (13.22m) down Savoy Street to Savoy Row
    (9.14m), with a deep granite/rusticated stone podium skirt extending to z_ground_min - 1.5.
  - Tall modernised ground-floor retail shopfronts along Strand and Savoy Street with
    dark Architecturally Exposed Steel (AES) framing, low-iron glazing, and recessed
    entrances beneath a bold Portland stone entablature.
  - 5-storey interwar Portland stone classical main body (Floors 1-5) articulated with
    giant-order fluted pilasters, rusticated corner piers, recessed multi-pane dark-framed
    windows, piano-nobile Juliet iron balustrades, string courses, dentil main cornice,
    and stone balustrade parapet (eave ~35.20m).
  - Rear Savoy Row elevation (south) in warm stone/stock brick with lower-ground
    rusticated base, stone bands, regular multi-pane sash/casement windows, and downpipes.
  - Two-storey stepped contemporary rooftop extension (Floors 6-7, z ~35.20m to 42.75m)
    with dark zinc/bronze mullions, full-height terrace glazing, perimeter communal roof
    terrace glass balustrades, and recessed rooftop acoustic plant screen (~43.35m)
    matching LiDAR (p50=40.70m, p75=42.45m, p95=43.42m, top=42.77m).
  - West party wall (Edge 19) kept clean and flush with zero windows or protruding trim.
"""
from __future__ import annotations

from math import atan2, cos, hypot, sin
import shapely as sh
import shapely.geometry as sg

from refined_buildings.common import ArchMesh


def _bay_centers(u_start: float, u_end: float, target_pitch: float, min_bays: int = 1) -> list[float]:
    span = u_end - u_start
    if span <= 0.8:
        return []
    n = max(min_bays, int(round(span / target_pitch)))
    step = span / n
    return [u_start + (i + 0.5) * step for i in range(n)]


def _build_classical_street_facade(
    mesh: ArchMesh,
    edge: dict,
    z_base: float,
    z_gf_lo: float,
    floor_zs: list[float],
    z_eave: float,
    is_strand_main: bool = False,
    trim_end_margin_right: float = 0.0,
    trim_end_margin_left: float = 0.0,
    has_lower_ground: bool = False,
) -> None:
    """Build interwar Portland stone classical frontage with modernised AES retail shopfronts."""
    ox, oy = edge['p0']
    dx, dy = edge['dir']
    nx, ny = edge['normal']
    L = edge['length']
    z_g0 = edge['z_ground_0']
    z_g1 = edge['z_ground_1']

    u_lo_trim = trim_end_margin_left
    u_hi_trim = L - trim_end_margin_right

    z_gf_top = floor_zs[0]      # 18.00
    z_f1_top = floor_zs[1]      # 21.60
    z_f2_top = floor_zs[2]      # 25.00
    z_f3_top = floor_zs[3]      # 28.40
    z_f4_top = floor_zs[4]      # 31.80
    z_f5_top = z_eave           # 35.20

    # 1. Dark granite plinth / sloped podium base grounded to z_base
    mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, 0.0, L, -0.06, 0.12, z_base, z_gf_lo + 0.35)
    mesh.box_local(
        'stone_dark', ox, oy, dx, dy, nx, ny,
        u_lo_trim, u_hi_trim, -0.02, 0.16, z_gf_lo + 0.35, z_gf_lo + 0.48,
    )

    # Sloped lower-ground openings on Savoy Street (south end drops ~1.7m below Strand)
    if has_lower_ground and L > 10.0:
        for lg_u in (2.3, 5.2, 8.1):
            local_g = z_g0 + (z_g1 - z_g0) * (lg_u / L)
            if z_gf_lo - local_g > 1.25:
                mesh.recessed_window(
                    ox, oy, dx, dy, nx, ny,
                    lg_u - 0.85, lg_u + 0.85,
                    max(z_base + 0.5, local_g + 0.25), z_gf_lo + 0.10,
                    reveal_m='granite_dark', frame_m='shopfront_dark', glass_m='pane',
                    sill_m='stone_dark', lintel_m='stone_dark',
                    recess=0.20, mullions=2, transoms=0,
                    sill_proj=0.10, lintel_h=0.18, lintel_proj=0.06,
                )

    # 2. Ground-floor modernised AES glazed retail shopfronts (Orms / Novum Structures)
    z_sf_lo = z_gf_lo + 0.48
    z_sf_hi = z_gf_top - 0.88
    mesh.box_local('stone', ox, oy, dx, dy, nx, ny, 0.0, L, -0.06, 0.04, z_sf_lo, z_gf_top)

    # Compute rhythmic structural bays
    margin_l = max(0.85, trim_end_margin_left + 0.55)
    margin_r = max(0.85, trim_end_margin_right + 0.55)
    pitch = 3.25 if is_strand_main else 3.15
    bays = _bay_centers(margin_l, L - margin_r, pitch, min_bays=2)
    n_bays = len(bays)
    bay_w = (L - margin_l - margin_r) / max(1, n_bays)

    # Ground-floor rusticated stone piers between bays
    pier_us = [margin_l - 0.42]
    for i in range(n_bays - 1):
        pier_us.append(0.5 * (bays[i] + bays[i + 1]))
    pier_us.append(L - margin_r + 0.42)

    for idx_p, pu in enumerate(pier_us):
        pw = 0.72 if (idx_p == 0 or idx_p == len(pier_us) - 1) else 0.54
        hw = pw * 0.5
        if pu - hw < 0.0 or pu + hw > L:
            continue
        mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, pu - hw - 0.04, pu + hw + 0.04, 0.0, 0.24, z_base, z_sf_lo + 0.45)
        mesh.box_local('stone', ox, oy, dx, dy, nx, ny, pu - hw, pu + hw, 0.0, 0.22, z_sf_lo + 0.45, z_sf_hi + 0.12)
        # Rustication channels on pier
        zc = z_sf_lo + 0.85
        while zc < z_sf_hi - 0.25:
            mesh.box_local('trim', ox, oy, dx, dy, nx, ny, pu - hw + 0.02, pu + hw - 0.02, 0.20, 0.26, zc, zc + 0.34)
            zc += 0.56

    # Modern dark-steel AES shopfront bays & recessed entrance portal
    portal_idx = n_bays // 2 if is_strand_main else -1
    for i, uc in enumerate(bays):
        hw = min(bay_w * 0.41, 1.32)
        if i == portal_idx:
            # Grand recessed Strand office reception / commercial entrance
            mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, uc - hw - 0.06, uc + hw + 0.06, -0.58, 0.10, z_gf_lo, z_sf_hi + 0.06)
            mesh.box_local('glass_clear', ox, oy, dx, dy, nx, ny, uc - hw + 0.12, uc + hw - 0.12, -0.52, -0.44, z_gf_lo + 0.12, z_sf_hi - 0.12)
            # Slender bronze/gold vertical entrance fins & canopy
            for fu in (uc - hw + 0.10, uc - 0.35, uc + 0.35, uc + hw - 0.10):
                mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, fu - 0.035, fu + 0.035, -0.48, -0.36, z_gf_lo + 0.10, z_sf_hi - 0.10)
            mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, uc - hw - 0.14, uc + hw + 0.14, 0.0, 0.85, z_sf_hi - 0.10, z_sf_hi + 0.08)
            mesh.box_local('glass_clear', ox, oy, dx, dy, nx, ny, uc - hw - 0.06, uc + hw + 0.06, 0.06, 0.78, z_sf_hi + 0.08, z_sf_hi + 0.13)
        else:
            # Tall low-iron AES shopfront glazing with dark-steel transom & stallriser
            mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, uc - hw, uc + hw, 0.0, 0.14, z_sf_lo, z_sf_lo + 0.42)
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny,
                uc - hw, uc + hw, z_sf_lo + 0.42, z_sf_hi,
                reveal_m='shopfront_dark', frame_m='shopfront_dark',
                glass_m='window_warm' if (i % 2 == 0) else 'glass_clear',
                sill_m='granite_dark', lintel_m='shopfront_dark',
                recess=0.28, mullions=2, transoms=1,
                sill_proj=0.14, lintel_h=0.14, lintel_proj=0.10,
            )

    # Ground-floor dark fascia band & projecting Portland stone entablature cornice
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u_lo_trim, u_hi_trim, 0.0, 0.22, z_sf_hi + 0.06, z_sf_hi + 0.52)
    mesh.cornice_band(
        ox, oy, dx, dy, nx, ny, u_lo_trim, u_hi_trim, z_sf_hi + 0.52,
        m='trim', height=z_gf_top - (z_sf_hi + 0.52), proj=0.36, steps=3, dentils=False,
    )

    # 3. Main Portland stone classical body (Floors 1-5: z = 18.00 .. 35.20)
    mesh.box_local('stone', ox, oy, dx, dy, nx, ny, 0.0, L, -0.06, 0.03, z_gf_top, z_f5_top)

    # Giant-order fluted classical pilasters spanning Floors 1-4 (z = 18.00 .. 31.80)
    for idx_p, pu in enumerate(pier_us):
        is_end = (idx_p == 0 or idx_p == len(pier_us) - 1)
        pw = 0.78 if is_end else 0.58
        if pu - pw * 0.5 < u_lo_trim or pu + pw * 0.5 > u_hi_trim:
            continue
        mesh.pilaster(
            ox, oy, dx, dy, nx, ny, pu,
            z_gf_top + 0.04, z_f4_top - 0.12,
            width=pw, proj=0.19 if is_end else 0.15,
            m='stone_warm', base_h=0.55, cap_h=0.52,
        )
        # Subtle vertical fluting ribs on giant pilasters
        for fl in (-0.14, 0.0, 0.14):
            mesh.box_local(
                'trim', ox, oy, dx, dy, nx, ny,
                pu + fl - 0.025, pu + fl + 0.025,
                0.14, 0.21 if is_end else 0.18,
                z_gf_top + 0.72, z_f4_top - 0.75,
            )

    # Recessed classical fenestration across Floors 1-5
    floor_specs = [
        # (z0, z1, mullions, transoms, pediment, balcony, keystone)
        (z_gf_top + 0.36, z_f1_top - 0.48, 2, 2, 'cornice', True, True),     # Floor 1 (Piano Nobile)
        (z_f1_top + 0.46, z_f2_top - 0.42, 2, 2, None, False, True),         # Floor 2
        (z_f2_top + 0.44, z_f3_top - 0.42, 2, 2, None, False, False),        # Floor 3
        (z_f3_top + 0.44, z_f4_top - 0.44, 2, 1, 'cornice', False, True),    # Floor 4
        (z_f4_top + 0.52, z_f5_top - 0.68, 2, 1, None, True, False),         # Floor 5 (Attic)
    ]

    for f_idx, (wz0, wz1, mul, trn, ped, balc, ks) in enumerate(floor_specs):
        for b_idx, uc in enumerate(bays):
            hw = min(bay_w * 0.35, 1.02)
            # Subtle decorative spandrel panel between 2nd/3rd and 3rd/4th floor windows
            if f_idx in (1, 2):
                mesh.box_local(
                    'stone_dark', ox, oy, dx, dy, nx, ny,
                    uc - hw + 0.06, uc + hw - 0.06, 0.0, 0.08,
                    wz0 - 0.42, wz0 - 0.14,
                )
            # Alternate subtle warm interior office glow
            gm = 'window_warm' if ((f_idx + b_idx) % 4 == 1) else 'pane'
            # Center bay on Strand gets a triangular pediment on Piano Nobile
            use_ped = 'triangular' if (is_strand_main and f_idx == 0 and b_idx == portal_idx) else ped
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny,
                uc - hw, uc + hw, wz0, wz1,
                reveal_m='trim', frame_m='shopfront_dark', glass_m=gm,
                sill_m='trim', lintel_m='trim',
                recess=0.24, mullions=mul, transoms=trn,
                sill_proj=0.15, lintel_h=0.22, lintel_proj=0.10,
                keystone=ks, pediment=use_ped, balcony=balc, iron_m='iron',
            )

    # Horizontal string courses & entablatures
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, u_lo_trim, u_hi_trim, z_f1_top - 0.08, m='trim', height=0.22, proj=0.22, steps=2, dentils=False)
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, u_lo_trim, u_hi_trim, z_f4_top - 0.16, m='trim', height=0.38, proj=0.34, steps=3, dentils=False)

    # 4. Bold classical dentil main cornice at 5th-floor eave (z = 34.68 .. 35.20)
    mesh.cornice_band(
        ox, oy, dx, dy, nx, ny, u_lo_trim, u_hi_trim, z_f5_top - 0.52,
        m='trim', height=0.52, proj=0.46, steps=3, dentils=True,
    )

    # 5. Classical stone balustrade parapet (z = 35.20 .. 36.22)
    z_par_top = z_f5_top + 1.02
    mesh.box_local('stone', ox, oy, dx, dy, nx, ny, u_lo_trim, u_hi_trim, -0.34, 0.10, z_f5_top, z_f5_top + 0.24)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, u_lo_trim, u_hi_trim, -0.36, 0.16, z_par_top - 0.16, z_par_top)
    # Stone parapet dies aligned with pilasters + baluster panels between them
    for pu in pier_us:
        if pu - 0.34 >= u_lo_trim and pu + 0.34 <= u_hi_trim:
            mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, pu - 0.32, pu + 0.32, -0.32, 0.14, z_f5_top, z_par_top + 0.08)
    for i in range(len(pier_us) - 1):
        bu0 = max(u_lo_trim, pier_us[i] + 0.34)
        bu1 = min(u_hi_trim, pier_us[i + 1] - 0.34)
        if bu1 - bu0 > 0.6:
            # Backing parapet panel
            mesh.box_local('stone_dark', ox, oy, dx, dy, nx, ny, bu0, bu1, -0.28, 0.02, z_f5_top + 0.24, z_par_top - 0.16)
            nb = max(3, int((bu1 - bu0) / 0.36))
            for k in range(nb):
                bu = bu0 + (k + 0.5) * (bu1 - bu0) / nb
                mesh.box_local('trim', ox, oy, dx, dy, nx, ny, bu - 0.06, bu + 0.06, 0.02, 0.13, z_f5_top + 0.24, z_par_top - 0.16)


def _build_corner_wrap(
    mesh: ArchMesh,
    edge: dict,
    z_base: float,
    z_gf_lo: float,
    floor_zs: list[float],
    z_eave: float,
    stone_m: str = 'stone',
) -> None:
    """Wrap granite plinth, classical bands, main cornice, and parapet cleanly around short chamfered corner edges."""
    ox, oy = edge['p0']
    dx, dy = edge['dir']
    nx, ny = edge['normal']
    L = edge['length']
    z_gf_top = floor_zs[0]
    z_f1_top = floor_zs[1]
    z_f4_top = floor_zs[4]

    # Granite plinth
    mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, -0.02, L + 0.02, -0.06, 0.12, z_base, z_gf_lo + 0.35)
    mesh.box_local('stone_dark', ox, oy, dx, dy, nx, ny, -0.02, L + 0.02, -0.02, 0.16, z_gf_lo + 0.35, z_gf_lo + 0.48)
    # Stone shaft
    mesh.box_local(stone_m, ox, oy, dx, dy, nx, ny, -0.01, L + 0.01, -0.06, 0.04, z_gf_lo + 0.48, z_eave)
    # Matching horizontal cornices & parapet
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, -0.02, L + 0.02, 0.0, 0.22, z_gf_top - 0.82, z_gf_top - 0.36)
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_gf_top - 0.36, m='trim', height=0.36, proj=0.34, steps=2, dentils=False)
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_f1_top - 0.08, m='trim', height=0.22, proj=0.22, steps=2, dentils=False)
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_f4_top - 0.16, m='trim', height=0.38, proj=0.32, steps=2, dentils=False)
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_eave - 0.52, m='trim', height=0.52, proj=0.44, steps=3, dentils=False)
    mesh.box_local('stone', ox, oy, dx, dy, nx, ny, -0.02, L + 0.02, -0.32, 0.12, z_eave, z_eave + 0.90)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, -0.04, L + 0.04, -0.34, 0.16, z_eave + 0.88, z_eave + 1.04)


def _build_savoy_row_rear_facade(
    mesh: ArchMesh,
    edge: dict,
    z_base: float,
    z_gf_lo: float,
    floor_zs: list[float],
    z_eave: float,
) -> None:
    """Build the 29.65m south elevation facing Savoy Row & Queen's Chapel of the Savoy."""
    ox, oy = edge['p0']
    dx, dy = edge['dir']
    nx, ny = edge['normal']
    L = edge['length']
    z_g0 = edge['z_ground_0']
    z_g1 = edge['z_ground_1']

    z_gf_top = floor_zs[0]
    z_f1_top = floor_zs[1]
    z_f2_top = floor_zs[2]
    z_f3_top = floor_zs[3]
    z_f4_top = floor_zs[4]

    # 1. Deep rusticated granite & stone lower-ground base (z_base .. z_gf_lo + 0.45)
    mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, 0.0, L, -0.06, 0.12, z_base, z_gf_lo + 0.35)
    mesh.box_local('stone_dark', ox, oy, dx, dy, nx, ny, 0.0, L, -0.02, 0.15, z_gf_lo + 0.35, z_gf_lo + 0.48)

    # Main rear masonry wall in warm London stock brick / pale stone (z_gf_lo + 0.48 .. z_eave)
    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, 0.0, L, -0.06, 0.03, z_gf_lo + 0.48, z_eave)

    # 9 rhythmic structural bays along the 29.65m Savoy Row elevation
    bays = _bay_centers(1.45, L - 1.45, 3.05, min_bays=8)
    hw = 0.86

    # Lower-ground / Savoy Row street-level service & studio bays (visible because Savoy Row is ~3.5m below Strand)
    for b_idx, uc in enumerate(bays):
        local_g = z_g0 + (z_g1 - z_g0) * (uc / L)
        wz0 = max(z_base + 0.65, local_g + 0.35)
        wz1 = z_gf_lo + 0.12
        if wz1 - wz0 > 1.10:
            if b_idx == 1:
                # Recessed service / loading bay entrance
                mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, uc - 1.05, uc + 1.05, -0.38, 0.12, z_base + 0.2, wz1 + 0.10)
                mesh.box_local('iron', ox, oy, dx, dy, nx, ny, uc - 0.96, uc + 0.96, -0.34, -0.26, local_g - 0.1, wz1 - 0.10)
            else:
                mesh.recessed_window(
                    ox, oy, dx, dy, nx, ny,
                    uc - hw, uc + hw, wz0, wz1,
                    reveal_m='granite_dark', frame_m='shopfront_dark', glass_m='pane',
                    sill_m='stone_dark', lintel_m='stone_dark',
                    recess=0.20, mullions=2, transoms=1,
                    sill_proj=0.10, lintel_h=0.18, lintel_proj=0.06,
                )

    # Ground + 5 upper storeys on Savoy Row
    rear_floors = [
        (z_gf_lo + 0.95, z_gf_top - 0.55, 2, 2),
        (z_gf_top + 0.48, z_f1_top - 0.46, 2, 2),
        (z_f1_top + 0.46, z_f2_top - 0.44, 2, 1),
        (z_f2_top + 0.46, z_f3_top - 0.44, 2, 1),
        (z_f3_top + 0.46, z_f4_top - 0.44, 2, 1),
        (z_f4_top + 0.50, z_eave - 0.62, 2, 1),
    ]
    for f_idx, (wz0, wz1, mul, trn) in enumerate(rear_floors):
        for b_idx, uc in enumerate(bays):
            gm = 'window_warm' if ((f_idx * 3 + b_idx) % 5 == 0) else 'pane'
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny,
                uc - hw, uc + hw, wz0, wz1,
                reveal_m='stone', frame_m='shopfront_dark', glass_m=gm,
                sill_m='trim', lintel_m='trim',
                recess=0.20, mullions=mul, transoms=trn,
                sill_proj=0.12, lintel_h=0.20, lintel_proj=0.06,
                keystone=(f_idx in (0, 1)),
            )

    # Flat rear stone pilasters dividing the elevation into 3-bay groups
    for pu in (0.60, L * 0.333, L * 0.667, L - 0.60):
        mesh.pilaster(
            ox, oy, dx, dy, nx, ny, pu,
            z_gf_lo + 0.48, z_eave - 0.35,
            width=0.52, proj=0.10, m='stone', base_h=0.35, cap_h=0.30,
        )

    # Stone string courses & rear cornice + parapet
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, 0.0, L, -0.02, 0.14, z_gf_top - 0.12, z_gf_top + 0.10)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, 0.0, L, -0.02, 0.14, z_f4_top - 0.12, z_f4_top + 0.12)
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_eave - 0.38, m='trim', height=0.38, proj=0.28, steps=2, dentils=False)
    mesh.box_local('stone', ox, oy, dx, dy, nx, ny, 0.0, L, -0.30, 0.08, z_eave, z_eave + 0.88)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, -0.02, L + 0.02, -0.34, 0.14, z_eave + 0.86, z_eave + 1.00)

    # Cast-iron rainwater downpipes with hopper heads
    for dp_u in (0.95, L * 0.50, L - 0.95):
        px = ox + dp_u * dx + 0.09 * nx
        py = oy + dp_u * dy + 0.09 * ny
        mesh.cylinder('iron', px, py, z_base + 0.5, 0.06, 0.06, z_eave - z_base - 0.7, n=8)
        mesh.box_local('iron', ox, oy, dx, dy, nx, ny, dp_u - 0.15, dp_u + 0.15, 0.0, 0.22, z_eave - 0.58, z_eave - 0.25)


def _build_setback_pavilion(
    mesh: ArchMesh,
    poly_in,
    z0: float,
    z1: float,
    wall_m: str = 'zinc',
    frame_m: str = 'shopfront_dark',
    coping_m: str = 'lead',
    add_terrace_rail: bool = False,
    terrace_poly=None,
) -> None:
    """Build a contemporary Orms-style stepped rooftop office pavilion with dark-metal fins & glazing."""
    poly_in = sh.orient_polygons(poly_in)
    # Core structural backing & flat roof deck
    mesh.extrude_polygon_walls(wall_m, poly_in, z0, z1)
    mesh.cap_polygon('gravel', poly_in, z1)

    # Perimeter coping parapet on top of setback level
    cop_in = poly_in.buffer(-0.32, join_style=2)
    if not cop_in.is_empty:
        cop_ring = poly_in.difference(cop_in)
        if not cop_ring.is_empty:
            mesh.extrude_polygon_walls(coping_m, cop_ring, z1 - 0.02, z1 + 0.28)
            mesh.cap_polygon(coping_m, cop_ring, z1 + 0.28)

    # Articulate every long edge of the setback pavilion with full-height curtain glazing & bronze/zinc mullions
    pts = list(poly_in.exterior.coords)
    for idx_e, (a, b) in enumerate(zip(pts, pts[1:])):
        L = hypot(b[0] - a[0], b[1] - a[1])
        if L < 2.2:
            continue
        dx, dy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        nx, ny = dy, -dx
        ox, oy = a

        # Dark zinc spandrel & head beam
        mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny, 0.0, L, -0.02, 0.10, z0, z0 + 0.42)
        mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny, 0.0, L, -0.02, 0.12, z1 - 0.36, z1 + 0.04)

        # Full-height contemporary architectural glazing bays
        bays = _bay_centers(0.55, L - 0.55, 2.35, min_bays=1)
        bay_w = (L - 1.10) / max(1, len(bays))
        for b_idx, uc in enumerate(bays):
            hw = min(bay_w * 0.42, 0.96)
            gm = 'window_warm' if ((idx_e + b_idx) % 3 == 0) else 'glass_clear'
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny,
                uc - hw, uc + hw, z0 + 0.42, z1 - 0.36,
                reveal_m=frame_m, frame_m=frame_m, glass_m=gm,
                sill_m=coping_m, lintel_m=coping_m,
                recess=0.16, mullions=1, transoms=1,
                sill_proj=0.09, lintel_h=0.12, lintel_proj=0.10,
            )
            # Slender vertical AES architectural fin on bay divider
            fu = uc + bay_w * 0.5
            if fu < L - 0.35:
                mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, fu - 0.055, fu + 0.055, 0.0, 0.22, z0 + 0.04, z1 - 0.04)

    # Optional perimeter glass balustrade for communal rooftop terrace
    if add_terrace_rail and terrace_poly is not None:
        t_poly = sh.orient_polygons(terrace_poly)
        t_pts = list(t_poly.exterior.coords)
        for a, b in zip(t_pts, t_pts[1:]):
            L = hypot(b[0] - a[0], b[1] - a[1])
            if L < 1.5:
                continue
            dx, dy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
            nx, ny = dy, -dx
            ox, oy = a
            # Subtle glass screen & bronze handrail on terrace edge
            mesh.box_local('glass_clear', ox, oy, dx, dy, nx, ny, 0.15, L - 0.15, -0.02, 0.03, z0 + 0.88, z0 + 1.38)
            mesh.box_local('iron', ox, oy, dx, dy, nx, ny, 0.10, L - 0.10, -0.04, 0.05, z0 + 1.38, z0 + 1.44)


def build_refined(spec: dict) -> list:
    mesh = ArchMesh(spec['label'])
    poly_spec = spec['polygons'][0]
    ext_pts = poly_spec['exterior']
    poly = sh.orient_polygons(sg.Polygon(ext_pts))
    edges = poly_spec['edges']

    # Vertical datum:
    # - Foundation skirt extends strictly to z_ground_min - 1.5 (9.14 - 1.5 = 7.64m)
    #   to ground the building cleanly along sloped Savoy Street & Savoy Row.
    # - Main classical Portland stone body rises to z_eave = 35.20m (GF + 5 upper storeys).
    # - Two-storey Orms stepped rooftop extension rises to 42.45m (coping 42.73m),
    #   with rooftop plant screen reaching 43.35m (matching lidar_p75=42.45, top=42.77, p95=43.42).
    z_base = spec['z_ground_min'] - 1.50   # 7.64m
    z_gf_lo = 13.25
    floor_zs = [
        18.00,  # Ground floor top (tall retail shopfronts + entablature)
        21.60,  # 1st floor top (Piano Nobile)
        25.00,  # 2nd floor top
        28.40,  # 3rd floor top
        31.80,  # 4th floor top
    ]
    z_eave = 35.20
    z_s1_top = 38.90
    z_s2_top = 42.45

    # 1. Core massing shell from z_base to z_eave.
    # West party wall (Edge 19) stays completely flush masonry with zero trim/windows.
    mesh.extrude_polygon_walls('stock', poly, z_base, z_eave)
    mesh.cap_polygon('paving', poly, z_eave)

    # 2. Articulate every non-party-wall edge around the 20-edge footprint
    for idx, edge in enumerate(edges):
        if edge['is_party_wall']:
            continue
        L = edge['length']
        street = edge.get('nearest_street', '')

        if idx == 18:
            # Main Strand North frontage (22.21m; right end u=L abuts west party wall)
            _build_classical_street_facade(
                mesh, edge, z_base, z_gf_lo, floor_zs, z_eave,
                is_strand_main=True,
                trim_end_margin_right=0.22,
                trim_end_margin_left=0.0,
                has_lower_ground=False,
            )
        elif idx == 14:
            # East Strand corner pavilion frontage (7.28m)
            _build_classical_street_facade(
                mesh, edge, z_base, z_gf_lo, floor_zs, z_eave,
                is_strand_main=False,
                trim_end_margin_right=0.0,
                trim_end_margin_left=0.0,
                has_lower_ground=False,
            )
        elif idx == 9:
            # Savoy Street / Savoy Place East frontage (16.83m, sloped down towards Embankment)
            _build_classical_street_facade(
                mesh, edge, z_base, z_gf_lo, floor_zs, z_eave,
                is_strand_main=False,
                trim_end_margin_right=0.0,
                trim_end_margin_left=0.0,
                has_lower_ground=True,
            )
        elif idx == 5:
            # Savoy Row South rear frontage (29.65m, sloped, overlooking Queen's Chapel of the Savoy)
            _build_savoy_row_rear_facade(
                mesh, edge, z_base, z_gf_lo, floor_zs, z_eave,
            )
        elif idx == 15:
            # 2.39m return step-in on Strand between Edge 14 and Edge 18
            _build_corner_wrap(mesh, edge, z_base, z_gf_lo, floor_zs, z_eave, stone_m='stone')
            # Add a single narrow classical window per upper floor on the 2.39m return
            ox, oy = edge['p0']
            dx, dy = edge['dir']
            nx, ny = edge['normal']
            uc = L * 0.5
            for f_i, (zf0, zf1) in enumerate([
                (floor_zs[0] + 0.42, floor_zs[1] - 0.50),
                (floor_zs[1] + 0.48, floor_zs[2] - 0.44),
                (floor_zs[2] + 0.46, floor_zs[3] - 0.44),
                (floor_zs[3] + 0.46, floor_zs[4] - 0.46),
                (floor_zs[4] + 0.52, z_eave - 0.68),
            ]):
                mesh.recessed_window(
                    ox, oy, dx, dy, nx, ny,
                    uc - 0.54, uc + 0.54, zf0, zf1,
                    reveal_m='trim', frame_m='shopfront_dark', glass_m='pane',
                    sill_m='trim', lintel_m='trim', recess=0.20,
                    mullions=1, transoms=1, sill_proj=0.12, lintel_h=0.18, lintel_proj=0.08,
                )
        else:
            # Short chamfered/rounded corner segments (SW 0-4, SE 6-8, NE 10-13, Strand fillet 16-17)
            s_mat = 'stone' if street in ('Strand', 'Savoy Place') else 'stone_warm'
            _build_corner_wrap(mesh, edge, z_base, z_gf_lo, floor_zs, z_eave, stone_m=s_mat)

    # 3. Two-storey stepped contemporary rooftop extension (Orms refurbishment, Floors 6 & 7)
    s1_poly = poly.buffer(-1.45, join_style=2)
    if s1_poly.geom_type == 'MultiPolygon':
        s1_poly = max(s1_poly.geoms, key=lambda g: g.area)
    terrace_ring_poly = poly.buffer(-0.45, join_style=2)
    if terrace_ring_poly.geom_type == 'MultiPolygon':
        terrace_ring_poly = max(terrace_ring_poly.geoms, key=lambda g: g.area)

    if not s1_poly.is_empty and s1_poly.area > 30.0:
        _build_setback_pavilion(
            mesh, s1_poly, z_eave, z_s1_top,
            wall_m='zinc', frame_m='shopfront_dark', coping_m='lead',
            add_terrace_rail=True, terrace_poly=terrace_ring_poly,
        )

    s2_poly = poly.buffer(-2.75, join_style=2)
    if s2_poly.geom_type == 'MultiPolygon':
        s2_poly = max(s2_poly.geoms, key=lambda g: g.area)
    if not s2_poly.is_empty and s2_poly.area > 20.0:
        _build_setback_pavilion(
            mesh, s2_poly, z_s1_top, z_s2_top,
            wall_m='slate_dark', frame_m='shopfront_dark', coping_m='zinc',
            add_terrace_rail=False,
        )

    # 4. Rooftop acoustic plant screen, lift overrun, and skylights (reaching ~43.35m, matching lidar_p95=43.42m)
    strand_edge = edges[18]
    ang = atan2(strand_edge['dir'][1], strand_edge['dir'][0])
    ca, sa = cos(ang), sin(ang)
    # Center of upper roof deck
    rp = s2_poly.representative_point() if (not s2_poly.is_empty) else poly.representative_point()
    cx, cy = rp.x, rp.y

    # Main louvred acoustic plant enclosure (west-center of upper roof)
    px1 = cx + 2.8 * ca
    py1 = cy + 2.8 * sa
    mesh.block('zinc', px1, py1, z_s2_top, 7.6, 4.2, 0.90, ang, top='lead')
    # Louvred steel slats around plant enclosure
    for lz in (0.22, 0.48, 0.72):
        mesh.block('steel', px1, py1, z_s2_top + lz, 7.72, 4.32, 0.08, ang)
    # Lift motor overrun core rising cleanly inside plant screen
    mesh.block('stone_dark', px1 + 1.4 * ca, py1 + 1.4 * sa, z_s2_top, 2.8, 2.4, 0.95, ang, top='lead')

    # Twin glazed office atrium skylights (east-center of upper roof)
    for off_u in (-3.6, -7.2):
        sx = cx + off_u * ca
        sy = cy + off_u * sa
        if s2_poly.contains(sg.Point(sx, sy)):
            mesh.block('lead', sx, sy, z_s2_top, 2.6, 2.2, 0.24, ang)
            mesh.block('skylight', sx, sy, z_s2_top + 0.24, 2.35, 1.95, 0.32, ang, top='skylight')
            mesh.block('iron', sx, sy, z_s2_top + 0.56, 2.42, 0.10, 0.06, ang)

    return mesh.to_payload()
