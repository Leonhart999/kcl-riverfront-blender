"""Refined architectural model for Building #50 (OSM 670986547): 9 Kingsway (Ingersoll House).

Real-world architectural profile:
- Address: 9 Kingsway (Ingersoll House, 7-9 Kingsway terrace), Holborn, London WC2B 6XF
  (west side of Kingsway, backing onto Kean Street, immediately south of Imperial House).
- Era & Style: Edwardian Beaux-Arts pale Portland stone commercial office block (c. 1905-1912),
  arranged over a ground floor and 8 upper floors (9 storeys total) with a slate mansard 7th
  floor and setback 8th-floor penthouse with private roof terrace.
- Footprint: 403.2 m^2 through-block rectangular terrace plot (~12.93m Kingsway frontage on East,
  ~13.35m Kean Street rear frontage on West, ~30.6-30.7m flush party walls on North & South).
- Kingsway Elevation (East, Principal Frontage): 5-bay symmetrical Beaux-Arts Portland stone
  composition over a dark granite plinth, 2-storey rusticated base with grand central arched
  entrance portal, bronze/glass canopy, and flanking retail shopfronts; 4-storey giant-order
  fluted pilasters (2nd-5th floors) with pedimented piano-nobile windows and Juliet ironwork;
  bold 4-step dentil main cornice; 6th-floor attic storey with balustraded stone parapet and
  central pedimented crest; 7th-floor dark slate mansard with 5 lead-clad dormers.
- Kean Street Elevation (West, Rear Frontage): Clean Edwardian commercial rear facade with
  granite plinth, private Kean Street entrance with iron canopy, 5-bay recessed multi-pane
  office windows with stone sills and lintels, string courses, rainwater downpipes, and 4
  mansard dormers.
- Party Walls (North & South): Flush London stock-brick masonry with zero windows or overhang.
- Roofscape: 7th-floor mansard lead deck (z ~ 47.35m, matching lidar_p50=47.41m), perimeter
  iron terrace balustrades, setback 8th-floor glazed/stone penthouse (z ~ 50.15m, matching
  lidar_p75=49.99m), central acoustic-louvred HVAC plant screen & lift overrun (z ~ 50.75m,
  matching top ~ 50.57m / lidar_p95=51.37m), and party-wall chimney stacks.
"""
from __future__ import annotations

from math import atan2, cos, hypot, sin
import shapely as sh
import shapely.geometry as sg

from refined_buildings.common import ArchMesh


def _interp_pt(p0: tuple[float, float], p1: tuple[float, float], t: float) -> tuple[float, float]:
    return (p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t)


def _edge_frame(edge: dict) -> tuple[float, float, float, float, float, float, float]:
    ox, oy = edge['p0']
    dx, dy = edge['dir']
    nx, ny = edge['normal']
    length = edge['length']
    return ox, oy, dx, dy, nx, ny, length


def _build_kingsway_facade(
    mesh: ArchMesh,
    edge: dict,
    z_base: float,
    z_floors: dict[str, float],
) -> None:
    """Build the ornate 5-bay Edwardian Beaux-Arts Portland stone Kingsway frontage (East)."""
    ox, oy, dx, dy, nx, ny, L = _edge_frame(edge)

    z_plinth = z_floors['plinth_east']
    z_gf = z_floors['gf_top']
    z_f1 = z_floors['f1_top']
    z_f2 = z_floors['f2_top']
    z_f3 = z_floors['f3_top']
    z_f4 = z_floors['f4_top']
    z_f5 = z_floors['f5_top']
    z_cornice = z_floors['main_cornice_top']
    z_eave = z_floors['eave']

    # 5-bay symmetrical layout across L ~ 12.934m
    # Corner piers: [0.0, 0.92] and [L-0.92, L]
    # Center portal bay is wider; 2 symmetrical bays on each side
    bay_centers = [1.92, 3.82, L * 0.50, L - 3.82, L - 1.92]
    bay_hw = [0.68, 0.68, 1.05, 0.68, 0.68]
    pier_centers = [0.46, 2.87, 4.92, L - 4.92, L - 2.87, L - 0.46]

    # 1. Portland stone cladding skin over the entire Kingsway elevation
    mesh.box_local('stone', ox, oy, dx, dy, nx, ny, 0.0, L, -0.06, 0.03, z_base, z_eave)

    # 2. Dark granite plinth extending down to foundation (z_base .. z_plinth)
    mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, -0.02, L + 0.02, -0.04, 0.14, z_base, z_plinth)
    mesh.box_local('stone_dark', ox, oy, dx, dy, nx, ny, -0.02, L + 0.02, -0.02, 0.18, z_plinth, z_plinth + 0.14)

    # 3. Ground Floor: Rusticated piers, grand central arched entrance portal & flanking shopfronts
    z_sf_lo = z_plinth + 0.14
    z_sf_hi = z_gf - 0.58

    # Rusticated channelled ground-floor stone piers
    for idx, pc in enumerate(pier_centers):
        hw = 0.48 if idx in (0, 5) else (0.42 if idx in (2, 3) else 0.30)
        mesh.box_local('stone', ox, oy, dx, dy, nx, ny, pc - hw, pc + hw, 0.0, 0.18, z_plinth, z_f1)
        # Coursed ashlar rustication blocks on ground & 1st floor piers
        zc = z_sf_lo + 0.12
        while zc < z_f1 - 0.50:
            mesh.box_local('trim', ox, oy, dx, dy, nx, ny, pc - hw + 0.02, pc + hw - 0.02, 0.16, 0.24, zc, zc + 0.36)
            zc += 0.52

    # Grand Central Entrance Portal (Bay 2: u = bay_centers[2] +/- 1.12)
    uc_mid = bay_centers[2]
    # Deep recessed bronze/granite entrance vestibule
    mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, uc_mid - 1.18, uc_mid + 1.18, -0.75, 0.05, z_base, z_sf_hi + 0.20)
    # Recessed double glazed bronze doors
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, uc_mid - 0.96, uc_mid + 0.96, -0.68, -0.58, z_plinth - 0.85, z_sf_hi - 0.85)
    for side in (-1.0, 1.0):
        du0 = uc_mid + (0.06 if side > 0 else -0.86)
        du1 = uc_mid + (0.86 if side > 0 else -0.06)
        mesh.box_local('window_warm', ox, oy, dx, dy, nx, ny, du0, du1, -0.62, -0.54, z_plinth - 0.35, z_sf_hi - 1.02)
        mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, du0, du1, -0.58, -0.52, z_plinth - 0.85, z_plinth - 0.55)
    # Fanlight glazing above entrance doors
    mesh.box_local('window_warm', ox, oy, dx, dy, nx, ny, uc_mid - 0.96, uc_mid + 0.96, -0.62, -0.54, z_sf_hi - 0.72, z_sf_hi + 0.06)
    for fm in (-0.34, 0.34):
        mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, uc_mid + fm - 0.03, uc_mid + fm + 0.03, -0.56, -0.50, z_sf_hi - 0.72, z_sf_hi + 0.06)
    # Moulded stone architrave & bold projecting keystone over entrance
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, uc_mid - 1.24, uc_mid + 1.24, 0.0, 0.30, z_sf_hi + 0.08, z_sf_hi + 0.36)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, uc_mid - 0.24, uc_mid + 0.24, 0.0, 0.42, z_sf_hi - 0.06, z_sf_hi + 0.56)
    # Gilded address/name plaque ("9 KINGSWAY")
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, uc_mid - 0.88, uc_mid + 0.88, 0.24, 0.31, z_sf_hi + 0.12, z_sf_hi + 0.32)
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, uc_mid - 0.68, uc_mid + 0.68, 0.29, 0.34, z_sf_hi + 0.18, z_sf_hi + 0.27)
    # Projecting wrought-iron & glass entrance canopy (projects 1.10m, well inside 3.0m limit)
    z_canopy = z_sf_hi - 0.82
    mesh.box_local('iron', ox, oy, dx, dy, nx, ny, uc_mid - 1.22, uc_mid + 1.22, 0.0, 1.12, z_canopy, z_canopy + 0.14)
    mesh.box_local('glass_clear', ox, oy, dx, dy, nx, ny, uc_mid - 1.10, uc_mid + 1.10, 0.08, 1.02, z_canopy + 0.11, z_canopy + 0.16)
    # Diagonal iron tie-rods supporting canopy
    for side in (-1.0, 1.0):
        ru = uc_mid + side * 1.12
        for k in range(3):
            t0, t1 = k / 3.0, (k + 1) / 3.0
            mesh.box_local(
                'iron', ox, oy, dx, dy, nx, ny,
                ru - 0.025, ru + 0.025,
                0.04 + 0.92 * t0, 0.04 + 0.92 * t1,
                z_canopy + 0.95 - 0.80 * t1, z_canopy + 0.95 - 0.80 * t0 + 0.04,
            )

    # Flanking Ground-Floor Commercial Shopfronts (Bays 0, 1, 3, 4)
    for b_idx in (0, 1, 3, 4):
        uc = bay_centers[b_idx]
        hw = 0.74
        # Granite stallriser
        mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, uc - hw, uc + hw, 0.0, 0.12, z_plinth, z_sf_lo + 0.62)
        # Recessed bronze-framed shopfront display window
        mesh.recessed_window(
            ox, oy, dx, dy, nx, ny, uc - hw, uc + hw, z_sf_lo + 0.65, z_sf_hi - 0.04,
            reveal_m='stone_dark', frame_m='shopfront_dark', glass_m='window_warm',
            sill_m='granite_dark', lintel_m='shopfront_dark', recess=0.30,
            mullions=1, transoms=1, sill_proj=0.14, lintel_h=0.22, lintel_proj=0.14,
        )
        # Subtle gold shopfront fascia trim bar
        mesh.box_local('gold', ox, oy, dx, dy, nx, ny, uc - hw + 0.06, uc + hw - 0.06, 0.12, 0.17, z_sf_hi + 0.06, z_sf_hi + 0.12)

    # Ground-to-1st floor moulded stone band course
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_gf - 0.24, m='trim', height=0.28, proj=0.26, steps=2, dentils=False)

    # 4. 1st Floor (Rusticated Mezzanine Base: z_gf .. z_f1)
    for b_idx, (uc, hw) in enumerate(zip(bay_centers, bay_hw)):
        mul = 2 if b_idx == 2 else 1
        gm = 'window_warm' if b_idx in (1, 2) else 'pane'
        mesh.recessed_window(
            ox, oy, dx, dy, nx, ny, uc - hw, uc + hw, z_gf + 0.45, z_f1 - 0.62,
            reveal_m='trim', frame_m='shopfront_dark', glass_m=gm,
            sill_m='trim', lintel_m='trim', recess=0.26,
            mullions=mul, transoms=1, sill_proj=0.16, lintel_h=0.24, lintel_proj=0.12,
            keystone=True, pediment=None, balcony=False,
        )

    # Bold projecting 1st-floor Beaux-Arts entablature / balcony cornice
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_f1 - 0.42, m='trim', height=0.46, proj=0.48, steps=3, dentils=True)

    # 5. Giant-Order Fluted Pilasters rising through 2nd-5th floors (z_f1 .. z_f5)
    for idx, pc in enumerate(pier_centers):
        pw = 0.78 if idx in (0, 5) else (0.72 if idx in (2, 3) else 0.56)
        proj = 0.26 if idx in (0, 2, 3, 5) else 0.20
        mesh.pilaster(
            ox, oy, dx, dy, nx, ny, pc, z_f1 + 0.04, z_f5 - 0.02,
            width=pw, proj=proj, m='trim', base_h=0.58, cap_h=0.62,
        )
        # Fluting channels / vertical ribs on major pilasters
        for fl in (-pw * 0.26, 0.0, pw * 0.26):
            mesh.box_local(
                'stone_warm', ox, oy, dx, dy, nx, ny,
                pc + fl - 0.04, pc + fl + 0.04, proj - 0.03, proj + 0.03,
                z_f1 + 0.66, z_f5 - 0.68,
            )
        # Subtle bronze/stone capital necking band
        mesh.box_local(
            'stone_dark', ox, oy, dx, dy, nx, ny,
            pc - pw * 0.54, pc + pw * 0.54, proj - 0.02, proj + 0.08,
            z_f5 - 0.72, z_f5 - 0.62,
        )

    # 6. 2nd Floor (Piano Nobile: z_f1 .. z_f2) with pediments & Juliet ironwork
    for b_idx, (uc, hw) in enumerate(zip(bay_centers, bay_hw)):
        mul = 2 if b_idx == 2 else 1
        ped = 'triangular' if b_idx == 2 else 'cornice'
        gm = 'window_warm' if b_idx in (0, 2, 4) else 'pane'
        mesh.recessed_window(
            ox, oy, dx, dy, nx, ny, uc - hw, uc + hw, z_f1 + 0.36, z_f2 - 0.62,
            reveal_m='trim', frame_m='ivory', glass_m=gm,
            sill_m='trim', lintel_m='trim', recess=0.28,
            mullions=mul, transoms=2, sill_proj=0.18, lintel_h=0.24, lintel_proj=0.12,
            keystone=(b_idx != 2), pediment=ped, balcony=True, iron_m='iron',
        )

    # Subtle 2nd-to-3rd floor sill band
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_f2 - 0.16, m='trim', height=0.20, proj=0.20, steps=2, dentils=False)

    # 7. 3rd, 4th, and 5th Floors (Main Giant-Order Office Shaft)
    shaft_floors = [
        (z_f2, z_f3, (1, 3)),
        (z_f3, z_f4, (2, 4)),
        (z_f4, z_f5, (0, 2)),
    ]
    for f_i, (za, zb, warm_bays) in enumerate(shaft_floors):
        for b_idx, (uc, hw) in enumerate(zip(bay_centers, bay_hw)):
            mul = 2 if b_idx == 2 else 1
            gm = 'window_warm' if b_idx in warm_bays else 'pane'
            # Recessed bronze/stone spandrel panel below window for Edwardian vertical bay continuity
            mesh.box_local('stone_dark', ox, oy, dx, dy, nx, ny, uc - hw + 0.04, uc + hw - 0.04, -0.02, 0.09, za + 0.04, za + 0.42)
            mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, uc - hw + 0.14, uc + hw - 0.14, 0.07, 0.12, za + 0.12, za + 0.34)
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny, uc - hw, uc + hw, za + 0.46, zb - 0.46,
                reveal_m='trim', frame_m='ivory', glass_m=gm,
                sill_m='trim', lintel_m='trim', recess=0.25,
                mullions=mul, transoms=1, sill_proj=0.15, lintel_h=0.22, lintel_proj=0.10,
                keystone=(f_i == 2 or b_idx == 2), pediment='cornice' if (f_i == 0 and b_idx == 2) else None,
                balcony=False,
            )
        if f_i < 2:
            mesh.box_local('trim', ox, oy, dx, dy, nx, ny, 0.0, L, -0.02, 0.14, zb - 0.14, zb + 0.04)

    # 8. Monumental Projecting Beaux-Arts Dentil Main Cornice (z_f5 .. z_cornice)
    mesh.cornice_band(
        ox, oy, dx, dy, nx, ny, 0.0, L, z_f5,
        m='trim', height=z_cornice - z_f5, proj=0.65, steps=4, dentils=True,
    )

    # 9. 6th Floor Classical Attic Storey (z_cornice .. z_eave)
    for idx, pc in enumerate(pier_centers):
        pw = 0.74 if idx in (0, 5) else 0.50
        mesh.pilaster(
            ox, oy, dx, dy, nx, ny, pc, z_cornice, z_eave - 0.32,
            width=pw, proj=0.16, m='trim', base_h=0.28, cap_h=0.28,
        )
    for b_idx, (uc, hw) in enumerate(zip(bay_centers, bay_hw)):
        mul = 2 if b_idx == 2 else 1
        gm = 'window_warm' if b_idx == 2 else 'pane'
        mesh.recessed_window(
            ox, oy, dx, dy, nx, ny, uc - hw * 0.94, uc + hw * 0.94, z_cornice + 0.42, z_eave - 0.56,
            reveal_m='trim', frame_m='ivory', glass_m=gm,
            sill_m='trim', lintel_m='trim', recess=0.22,
            mullions=mul, transoms=1, sill_proj=0.14, lintel_h=0.20, lintel_proj=0.09,
            keystone=True, pediment=None, balcony=False,
        )

    # Attic crowning cornice
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_eave - 0.34, m='trim', height=0.34, proj=0.36, steps=3, dentils=False)

    # 10. Classical Stone Balustraded Parapet & Central Edwardian Pedimented Crest (z_eave .. z_eave+2.15)
    z_par_top = z_eave + 0.92
    # Continuous solid lower plinth rail & upper coping
    mesh.box_local('stone', ox, oy, dx, dy, nx, ny, 0.0, L, -0.34, 0.12, z_eave, z_eave + 0.24)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, -0.04, L + 0.04, -0.38, 0.20, z_par_top - 0.14, z_par_top + 0.04)

    # Solid parapet piers aligned with pilasters
    for idx, pc in enumerate(pier_centers):
        hw = 0.46 if idx in (0, 5) else 0.34
        mesh.box_local('stone', ox, oy, dx, dy, nx, ny, pc - hw, pc + hw, -0.34, 0.18, z_eave, z_par_top + 0.16)
        if idx in (0, 5):
            # Corner stone urn / finial pedestals
            fx = ox + pc * dx - 0.08 * nx
            fy = oy + pc * dy - 0.08 * ny
            mesh.cylinder('trim', fx, fy, z_par_top + 0.16, 0.22, 0.14, 0.42, n=10)

    # Turned stone balusters across the flanking bays
    for b_idx in (0, 1, 3, 4):
        u0 = bay_centers[b_idx] - 0.76
        u1 = bay_centers[b_idx] + 0.76
        n_bal = 6
        for k in range(n_bal):
            bu = u0 + (u1 - u0) * (k + 0.5) / n_bal
            mesh.box_local('trim', ox, oy, dx, dy, nx, ny, bu - 0.06, bu + 0.06, -0.18, 0.10, z_eave + 0.22, z_par_top - 0.12)

    # Central raised Edwardian pedimented attic crest over entrance axis
    mesh.box_local('stone', ox, oy, dx, dy, nx, ny, uc_mid - 1.72, uc_mid + 1.72, -0.34, 0.16, z_eave, z_par_top + 0.65)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, uc_mid - 1.80, uc_mid + 1.80, -0.36, 0.24, z_par_top + 0.65, z_par_top + 0.79)
    # Stepped triangular pediment apex
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, uc_mid - 1.25, uc_mid + 1.25, -0.32, 0.22, z_par_top + 0.79, z_par_top + 1.05)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, uc_mid - 0.68, uc_mid + 0.68, -0.30, 0.20, z_par_top + 1.05, z_par_top + 1.26)
    # Decorative stone & gilded cartouche tablet on crest
    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, uc_mid - 0.72, uc_mid + 0.72, 0.14, 0.22, z_par_top + 0.04, z_par_top + 0.56)
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, uc_mid - 0.44, uc_mid + 0.44, 0.20, 0.25, z_par_top + 0.16, z_par_top + 0.44)


def _build_kean_street_facade(
    mesh: ArchMesh,
    edge: dict,
    z_base: float,
    z_floors: dict[str, float],
) -> None:
    """Build the clean Edwardian commercial Kean Street rear frontage (West, 13.35m wide)."""
    ox, oy, dx, dy, nx, ny, L = _edge_frame(edge)

    z_plinth = z_floors['plinth_west']
    z_gf = z_floors['gf_top']
    z_f1 = z_floors['f1_top']
    z_f2 = z_floors['f2_top']
    z_f3 = z_floors['f3_top']
    z_f4 = z_floors['f4_top']
    z_f5 = z_floors['f5_top']
    z_cornice = z_floors['main_cornice_top']
    z_eave = z_floors['eave']

    # 5 regular rear bays across L ~ 13.351m
    bay_centers = [1.85, 4.26, L * 0.50, L - 4.26, L - 1.85]
    hw = 0.68

    # 1. Ground-floor stone-dressed base + warm stock-brick upper rear facade
    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, 0.0, L, -0.06, 0.03, z_base, z_gf)
    mesh.box_local('stock', ox, oy, dx, dy, nx, ny, 0.0, L, -0.06, 0.02, z_gf, z_eave)

    # Dark granite plinth clearing Kean Street ground (~18.48m)
    mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, -0.02, L + 0.02, -0.04, 0.10, z_base, z_plinth)
    mesh.box_local('stone_dark', ox, oy, dx, dy, nx, ny, -0.02, L + 0.02, -0.02, 0.14, z_plinth, z_plinth + 0.12)

    # End framing stone pier strips
    for pu0, pu1 in ((0.0, 0.72), (L - 0.72, L)):
        mesh.box_local('stone', ox, oy, dx, dy, nx, ny, pu0, pu1, 0.0, 0.10, z_plinth, z_eave)

    # 2. Ground Floor: Private Kean Street entrance (central bay) + flanking service/office bays
    uc_ent = bay_centers[2]
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, uc_ent - 0.85, uc_ent + 0.85, -0.48, 0.06, z_base, z_gf - 0.58)
    mesh.box_local('window_warm', ox, oy, dx, dy, nx, ny, uc_ent - 0.66, uc_ent + 0.66, -0.42, -0.36, z_plinth - 0.25, z_gf - 1.15)
    mesh.box_local('window_warm', ox, oy, dx, dy, nx, ny, uc_ent - 0.66, uc_ent + 0.66, -0.42, -0.36, z_gf - 1.05, z_gf - 0.68)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, uc_ent - 0.96, uc_ent + 0.96, 0.0, 0.18, z_gf - 0.62, z_gf - 0.40)
    # Small projecting iron & glass rear entrance canopy
    mesh.box_local('iron', ox, oy, dx, dy, nx, ny, uc_ent - 0.95, uc_ent + 0.95, 0.0, 0.82, z_gf - 0.68, z_gf - 0.56)
    mesh.box_local('glass_clear', ox, oy, dx, dy, nx, ny, uc_ent - 0.86, uc_ent + 0.86, 0.06, 0.74, z_gf - 0.58, z_gf - 0.53)

    for b_idx in (0, 1, 3, 4):
        uc = bay_centers[b_idx]
        mesh.recessed_window(
            ox, oy, dx, dy, nx, ny, uc - hw, uc + hw, z_plinth + 0.48, z_gf - 0.55,
            reveal_m='stone', frame_m='shopfront_dark', glass_m='pane',
            sill_m='stone', lintel_m='trim', recess=0.22,
            mullions=1, transoms=1, sill_proj=0.12, lintel_h=0.22, lintel_proj=0.08,
        )

    # Ground-floor stone string course
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_gf - 0.20, m='stone', height=0.24, proj=0.20, steps=2, dentils=False)

    # 3. Upper Floors (1st to 6th floors): Regular recessed multi-pane office windows
    upper_bands = [
        (z_gf, z_f1, (1, 3)),
        (z_f1, z_f2, (0, 2)),
        (z_f2, z_f3, (2, 4)),
        (z_f3, z_f4, (1,)),
        (z_f4, z_f5, (3,)),
        (z_cornice, z_eave, (2,)),
    ]
    for f_i, (za, zb, warm_bays) in enumerate(upper_bands):
        for b_idx, uc in enumerate(bay_centers):
            gm = 'window_warm' if b_idx in warm_bays else 'pane'
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny, uc - hw, uc + hw, za + 0.48, zb - 0.46,
                reveal_m='stone', frame_m='ivory', glass_m=gm,
                sill_m='stone', lintel_m='stone', recess=0.20,
                mullions=1, transoms=1, sill_proj=0.12, lintel_h=0.22, lintel_proj=0.06,
                keystone=(f_i == 0), pediment=None, balcony=False,
            )

    # Intermediate stone string courses & rear cornice
    mesh.box_local('stone', ox, oy, dx, dy, nx, ny, 0.0, L, -0.02, 0.16, z_f1 - 0.22, z_f1 + 0.02)
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_f5, m='stone', height=z_cornice - z_f5, proj=0.34, steps=3, dentils=False)
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_eave - 0.26, m='stone', height=0.26, proj=0.24, steps=2, dentils=False)

    # Rear stone parapet coping
    mesh.box_local('stock', ox, oy, dx, dy, nx, ny, 0.0, L, -0.32, 0.06, z_eave, z_eave + 0.78)
    mesh.box_local('stone', ox, oy, dx, dy, nx, ny, -0.02, L + 0.02, -0.36, 0.14, z_eave + 0.78, z_eave + 0.92)

    # Twin cast-iron rainwater downpipes with hopper heads near rear corners
    for dp_u in (0.42, L - 0.42):
        px = ox + dp_u * dx + 0.12 * nx
        py = oy + dp_u * dy + 0.12 * ny
        mesh.cylinder('iron', px, py, z_base + 0.50, 0.06, 0.06, z_eave - z_base - 0.75, n=8)
        mesh.box_local('iron', ox, oy, dx, dy, nx, ny, dp_u - 0.16, dp_u + 0.16, 0.02, 0.24, z_eave - 0.62, z_eave - 0.26)


def _build_stepped_mansard_and_penthouse(
    mesh: ArchMesh,
    edges: list[dict],
    z_eave: float,
    z_mansard_top: float,
    z_penthouse_top: float,
) -> None:
    """Build the 7th-floor slate mansard with dormers, 8th-floor terrace penthouse, and roof plant."""
    # Extract the 4 corners of the rectangular footprint:
    # Edge 0 (West, Kean St): p0 = NW, p1 = SW
    # Edge 1 (South, Party):  p0 = SW, p1 = SE
    # Edge 2 (East, Kingsway): p0 = SE, p1 = NE
    # Edge 3 (North, Party):  p0 = NE, p1 = NW
    nw = tuple(edges[0]['p0'])
    sw = tuple(edges[0]['p1'])
    se = tuple(edges[2]['p0'])
    ne = tuple(edges[2]['p1'])

    # Local unit vectors across the footprint
    east_edge = edges[2]
    west_edge = edges[0]
    e_ox, e_oy, e_dx, e_dy, e_nx, e_ny, e_L = _edge_frame(east_edge)
    w_ox, w_oy, w_dx, w_dy, w_nx, w_ny, w_L = _edge_frame(west_edge)

    # 1. 7th-floor Slate Mansard (sloping inward 1.65m on Kingsway & Kean St; flush party-wall cheeks)
    depth_s = hypot(se[0] - sw[0], se[1] - sw[1])
    depth_n = hypot(ne[0] - nw[0], ne[1] - nw[1])
    t_ew = 1.65 / max(1.0, 0.5 * (depth_s + depth_n))

    # Top ring of mansard (inset along E-W only, flush on N-S party walls)
    m_nw = _interp_pt(nw, ne, t_ew)
    m_ne = _interp_pt(ne, nw, t_ew)
    m_sw = _interp_pt(sw, se, t_ew)
    m_se = _interp_pt(se, sw, t_ew)

    # West mansard slope (facing Kean St, outward normal ~ -X)
    mesh.quad('slate_dark', (nw[0], nw[1], z_eave), (sw[0], sw[1], z_eave), (m_sw[0], m_sw[1], z_mansard_top), (m_nw[0], m_nw[1], z_mansard_top))
    # East mansard slope (facing Kingsway, outward normal ~ +X)
    mesh.quad('slate_dark', (se[0], se[1], z_eave), (ne[0], ne[1], z_eave), (m_ne[0], m_ne[1], z_mansard_top), (m_se[0], m_se[1], z_mansard_top))

    # South & North flush party-wall mansard gable cheeks (zero overhang beyond party wall)
    mesh.quad('stock', (sw[0], sw[1], z_eave), (se[0], se[1], z_eave), (m_se[0], m_se[1], z_mansard_top), (m_sw[0], m_sw[1], z_mansard_top))
    mesh.quad('stock', (ne[0], ne[1], z_eave), (nw[0], nw[1], z_eave), (m_nw[0], m_nw[1], z_mansard_top), (m_ne[0], m_ne[1], z_mansard_top))

    # Stone coping along top of North & South party-wall cheeks (inward only)
    for edge_pw in (edges[1], edges[3]):
        pox, poy, pdx, pdy, pnx, pny, pL = _edge_frame(edge_pw)
        mesh.box_local('stone', pox, poy, pdx, pdy, pnx, pny, 1.55, pL - 1.55, -0.34, 0.0, z_mansard_top, z_mansard_top + 0.32)

    # Flat lead deck on top of 7th-floor mansard (z = z_mansard_top ~ 47.35m, matches lidar_p50=47.41m)
    mansard_top_poly = sh.orient_polygons(sg.Polygon([m_nw, m_sw, m_se, m_ne]))
    mesh.cap_polygon('lead', mansard_top_poly, z_mansard_top)

    # 2. Lead-clad Edwardian Dormer Windows along Kingsway (5 bays) and Kean St (4 bays)
    east_bays = [1.92, 3.82, e_L * 0.50, e_L - 3.82, e_L - 1.92]
    for b_idx, uc in enumerate(east_bays):
        dw = 1.65 if b_idx == 2 else 1.28
        dox = e_ox - 0.85 * e_nx
        doy = e_oy - 0.85 * e_ny
        mesh.dormer_window(
            dox, doy, e_dx, e_dy, e_nx, e_ny, uc, z_eave + 0.55,
            width=dw, height=1.85, depth=1.25,
            cheek_m='lead', frame_m='ivory', glass_m='window_warm' if b_idx == 2 else 'pane', roof_m='lead',
        )

    west_bays = [2.15, 5.15, w_L - 5.15, w_L - 2.15]
    for uc in west_bays:
        dox = w_ox - 0.85 * w_nx
        doy = w_oy - 0.85 * w_ny
        mesh.dormer_window(
            dox, doy, w_dx, w_dy, w_nx, w_ny, uc, z_eave + 0.55,
            width=1.25, height=1.75, depth=1.20,
            cheek_m='lead', frame_m='ivory', glass_m='pane', roof_m='lead',
        )

    # 3. 8th-Floor Terrace Perimeter Iron Balustrades along Kingsway & Kean Street roof edges
    for (ox, oy, dx, dy, nx, ny, L_e) in (
        (e_ox - 1.72 * e_nx, e_oy - 1.72 * e_ny, e_dx, e_dy, e_nx, e_ny, e_L),
        (w_ox - 1.72 * w_nx, w_oy - 1.72 * w_ny, w_dx, w_dy, w_nx, w_ny, w_L),
    ):
        # Top and bottom iron rails
        mesh.box_local('iron', ox, oy, dx, dy, nx, ny, 0.45, L_e - 0.45, -0.05, 0.05, z_mansard_top + 0.96, z_mansard_top + 1.04)
        mesh.box_local('iron', ox, oy, dx, dy, nx, ny, 0.45, L_e - 0.45, -0.04, 0.04, z_mansard_top + 0.08, z_mansard_top + 0.14)
        n_posts = max(12, int((L_e - 0.90) / 0.55))
        for k in range(n_posts + 1):
            pu = 0.45 + (L_e - 0.90) * k / n_posts
            mesh.box_local('iron', ox, oy, dx, dy, nx, ny, pu - 0.02, pu + 0.02, -0.03, 0.03, z_mansard_top, z_mansard_top + 1.00)

    # 4. 8th-Floor Setback Penthouse Pavilion (z_mansard_top .. z_penthouse_top ~ 50.15m)
    # Inset 3.85m from Kingsway & Kean St (creating private 8th-floor terraces), 1.35m from party walls
    base_poly = sh.orient_polygons(sg.Polygon([nw, sw, se, ne]))
    # Build clean oriented rectangle for the setback pavilion using the East-West axis
    cx = 0.25 * (nw[0] + sw[0] + se[0] + ne[0])
    cy = 0.25 * (nw[1] + sw[1] + se[1] + ne[1])
    ang = atan2(e_dy, e_dx)  # along Kingsway (+Y approx)
    # Axis u_ns along (cos(ang), sin(ang)), axis v_ew along (sin(ang), -cos(ang)) = outward East
    pav_w_ns = min(e_L, w_L) - 2.60   # ~10.3m N-S
    pav_l_ew = min(depth_s, depth_n) - 7.60  # ~23.0m E-W

    # Main penthouse structural stone core
    mesh.block('stone', cx, cy, z_mansard_top, pav_w_ns, pav_l_ew, z_penthouse_top - z_mansard_top, ang, top='lead')
    # Projecting dark zinc/lead roof fascia overhang & parapet (z = 50.05 .. 50.38, matching lidar_p75=49.99)
    mesh.block('zinc', cx, cy, z_penthouse_top - 0.10, pav_w_ns + 0.55, pav_l_ew + 0.55, 0.34, ang, top='lead')

    # Wraparound recessed penthouse glazing bands on East & West terrace faces
    # East face of pavilion sits at +pav_l_ew/2 along (e_nx, e_ny)
    for side_sign, face_nx, face_ny, face_dx, face_dy in (
        (1.0, e_nx, e_ny, e_dx, e_dy),
        (-1.0, w_nx, w_ny, w_dx, w_dy),
    ):
        fx = cx + (pav_l_ew * 0.50) * face_nx - (pav_w_ns * 0.50) * face_dx
        fy = cy + (pav_l_ew * 0.50) * face_ny - (pav_w_ns * 0.50) * face_dy
        n_pbays = 4
        pbay_w = (pav_w_ns - 1.20) / n_pbays
        for k in range(n_pbays):
            pu0 = 0.60 + k * pbay_w + 0.14
            pu1 = 0.60 + (k + 1) * pbay_w - 0.14
            mesh.recessed_window(
                fx, fy, face_dx, face_dy, face_nx, face_ny,
                pu0, pu1, z_mansard_top + 0.32, z_penthouse_top - 0.32,
                reveal_m='stone_dark', frame_m='shopfront_dark',
                glass_m='window_warm' if (side_sign > 0 and k in (1, 2)) else 'pane',
                sill_m='trim', lintel_m='trim', recess=0.18,
                mullions=1, transoms=1, sill_proj=0.10, lintel_h=0.14, lintel_proj=0.06,
            )

    # 5. Rooftop Lift Motor Overrun, Acoustic HVAC Plant Screen & Party-Wall Chimneys (peak ~ 50.85m)
    z_roof_deck = z_penthouse_top + 0.24  # 50.39m
    # Central lift overrun & stair bulkhead (peaking at 50.95m, between top=50.57 and lidar_p95=51.37)
    mesh.block('concrete', cx, cy, z_roof_deck, 4.60, 5.40, 0.58, ang, top='lead')
    mesh.block('zinc', cx, cy, z_roof_deck + 0.58, 4.80, 5.60, 0.10, ang, top='lead')

    # Louvred HVAC acoustic plant enclosure west of lift core
    hx = cx - 6.20 * e_nx
    hy = cy - 6.20 * e_ny
    mesh.block('zinc', hx, hy, z_roof_deck, 5.20, 4.80, 0.48, ang, top='gravel')
    # Metallic chiller/AHU louvre units inside screen
    mesh.block('steel', hx + 1.10 * e_dx, hy + 1.10 * e_dy, z_roof_deck + 0.10, 1.50, 2.80, 0.42, ang, top='zinc')
    mesh.block('steel', hx - 1.10 * e_dx, hy - 1.10 * e_dy, z_roof_deck + 0.10, 1.50, 2.80, 0.42, ang, top='zinc')

    # Glazed rooftop atrium/stair skylight east of lift core
    sx = cx + 6.00 * e_nx
    sy = cy + 6.00 * e_ny
    mesh.block('lead', sx, sy, z_roof_deck, 4.20, 3.60, 0.22, ang)
    mesh.block('skylight', sx, sy, z_roof_deck + 0.22, 3.85, 3.25, 0.28, ang, top='skylight')

    # Traditional brick/stone party-wall chimney stacks (tucked well inside North & South party walls)
    for edge_pw, frac in ((edges[1], 0.32), (edges[3], 0.68)):
        pox, poy, pdx, pdy, pnx, pny, pL = _edge_frame(edge_pw)
        ch_x = pox + (pL * frac) * pdx - 0.68 * pnx
        ch_y = poy + (pL * frac) * pdy - 0.68 * pny
        ch_ang = atan2(pdy, pdx)
        mesh.chimney_stack(
            ch_x, ch_y, z_mansard_top - 0.05,
            l=2.40, w=0.88, h=2.85, ang=ch_ang,
            body_m='stock', cap_m='stone', pot_m='terracotta', n_pots=4,
        )


def build_refined(spec: dict) -> list:
    mesh = ArchMesh(spec['label'])
    poly_spec = spec['polygons'][0]
    ext_pts = poly_spec['exterior']
    poly = sh.orient_polygons(sg.Polygon(ext_pts))
    edges = poly_spec['edges']

    # Vertical datum anchored to ground (17.57..18.48m) & LiDAR (p50=47.41, p75=49.99, top=50.57, p95=51.37)
    z_base = spec['z_ground_min'] - 1.50  # 16.07m foundation depth
    z_floors = {
        'plinth_east': 18.60,
        'plinth_west': 19.25,
        'gf_top': 22.40,
        'f1_top': 25.85,
        'f2_top': 29.65,
        'f3_top': 33.10,
        'f4_top': 36.55,
        'f5_top': 40.00,
        'main_cornice_top': 40.75,
        'eave': 44.05,
    }
    z_eave = z_floors['eave']
    z_mansard_top = 47.35      # Matches lidar_p50 = 47.41m
    z_penthouse_top = 50.15    # Penthouse parapet 50.39m, roof plant ~ 51.07m (top ~ 50.57, p75 ~ 49.99, p95 ~ 51.37)

    # 1. Core massing shell: flush London stock-brick masonry from foundation to 6th-floor eave.
    # Party walls (Edges 1 & 3) stay completely clean and flush with zero protruding trim.
    mesh.extrude_polygon_walls('stock', poly, z_base, z_eave)

    # 2. Articulate exposed street elevations while strictly respecting party walls
    for edge in edges:
        if edge['is_party_wall']:
            continue
        street = edge.get('nearest_street', '')
        if 'Kingsway' in street:
            _build_kingsway_facade(mesh, edge, z_base, z_floors)
        else:
            _build_kean_street_facade(mesh, edge, z_base, z_floors)

    # 3. 7th-floor dark slate mansard with dormers, 8th-floor terrace penthouse & roof plant
    _build_stepped_mansard_and_penthouse(mesh, edges, z_eave, z_mansard_top, z_penthouse_top)

    return mesh.to_payload()
