"""Refined architectural model for Building #37 (OSM 1270930376): Savoy Hill House (National Trust London offices).

Real-world architectural profile:
- Address: Savoy Hill House, 7-10 Savoy Hill, London WC2R 0BU (directly behind IET London: Savoy Place,
  at the corner of Savoy Hill and Savoy Street).
- History: Built in 1880 by the Savoy Building Company (originally Lancaster House, later Savoy Mansions),
  famous as the BBC's Savoy Hill West Wing / 2LO studios (1923-1932), purchased by the IEE/IET in 1984,
  and refurbished as modern offices (2011 Gaunt Francis Architects; 2024 Cogent Building Consultancy)
  housing the National Trust's London offices and INTO on the 1st floor.
- Massing: 6-storey L-shaped Victorian/Edwardian red-brick and Portland stone commercial building
  (5 full masonry storeys + dark slate mansard attic and refurbished roof terrace) spanning the
  sloped Savoy Hill terrain (z_ground 3.33m SW to 5.84m NE; LiDAR p50=25.82m, p75=28.18m, p95=30.22m).
- Street Frontages (Savoy Hill North, Savoy Street East, Savoy Hill West):
  Dark granite plinth extending to z_ground_min - 1.5m (with lower-ground areaway windows on the
  sloped west facade), rusticated Portland stone ground floor with channelled ashlar and grand
  classical stone entrance portal on Savoy Hill (paired pilasters, recessed glazed double doors,
  fanlight, entablature, gilded fascia plaque, bronze wall lanterns), red-brick upper storeys with
  banded Portland stone corner piers, intermediate pilasters, stone stringcourses, recessed
  multi-pane Crittall-style windows with stone sills/lintels/keystones, pedimented 1st-floor
  piano nobile windows with Juliet ironwork, stepped dentil main cornice, and balustraded parapet.
- Rear Courtyard Elevations (South lightwell): London stock brick with red-brick flat arches,
  stone sills, multi-pane sash/Crittall windows, stone stringcourses, and cast-iron downpipes.
- Party Walls (South-West abutting Savoy Place & South-East abutting Savoy Street neighbour):
  Clean flush London stock-brick masonry with zero windows or protruding trim.
- Roofscape: Dark slate mansard with lead-clad dormers on street/courtyard faces, flat lead/gravel
  deck, central glazed atrium lantern, timber-decked roof terrace with glass/iron balustrade on the
  eastern wing, recessed zinc/steel MEPH plant enclosure on the western wing, and three brick
  chimney stacks with Portland stone caps and terracotta pots.
"""
from __future__ import annotations

from math import atan2, cos, sin
import shapely as sh
import shapely.geometry as sg

from refined_buildings.common import ArchMesh


def _add_wall_lantern(
    mesh: ArchMesh,
    ox: float, oy: float,
    dx: float, dy: float,
    nx: float, ny: float,
    uc: float,
    z_mount: float,
) -> None:
    """Bronze architectural wall lantern flanking the Savoy Hill main entrance."""
    mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, uc - 0.08, uc + 0.08, -0.02, 0.05, z_mount - 0.24, z_mount + 0.24)
    mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, uc - 0.03, uc + 0.03, 0.03, 0.30, z_mount + 0.14, z_mount + 0.19)
    mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, uc - 0.14, uc + 0.14, 0.14, 0.38, z_mount + 0.08, z_mount + 0.16)
    mesh.box_local('lamp_glow', ox, oy, dx, dy, nx, ny, uc - 0.10, uc + 0.10, 0.18, 0.34, z_mount - 0.22, z_mount + 0.08)
    mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, uc - 0.12, uc + 0.12, 0.16, 0.36, z_mount - 0.28, z_mount - 0.22)


def _add_entrance_portal(
    mesh: ArchMesh,
    ox: float, oy: float,
    dx: float, dy: float,
    nx: float, ny: float,
    uc: float,
    z_ground: float,
    z_plinth: float,
    z_gf_top: float,
) -> None:
    """Grand classical Portland stone entrance portal for 7-10 Savoy Hill (Savoy Hill House)."""
    half_w = 1.95
    door_hw = 1.18
    z_step = z_ground - 0.15
    z_door_top = z_gf_top - 0.72

    # Granite entrance steps & plinth surround
    mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, uc - half_w - 0.15, uc + half_w + 0.15, -0.10, 0.55, z_step - 0.80, z_step + 0.22)
    mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, uc - half_w, uc + half_w, -0.10, 0.38, z_step + 0.22, z_step + 0.40)

    # Projecting Portland stone portal surround & paired pilasters
    mesh.box_local('stone', ox, oy, dx, dy, nx, ny, uc - half_w, uc - door_hw, -0.05, 0.32, z_step + 0.40, z_gf_top - 0.45)
    mesh.box_local('stone', ox, oy, dx, dy, nx, ny, uc + door_hw, uc + half_w, -0.05, 0.32, z_step + 0.40, z_gf_top - 0.45)
    for side in (-1.0, 1.0):
        pu = uc + side * (door_hw + 0.38)
        mesh.pilaster(
            ox, oy, dx, dy, nx, ny, pu, z_step + 0.40, z_gf_top - 0.45,
            width=0.46, proj=0.42, m='trim', base_h=0.55, cap_h=0.38,
        )

    # Recessed dark-framed entrance vestibule, glazed double doors, and transom fanlight
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, uc - door_hw, uc + door_hw, -0.52, 0.04, z_step + 0.35, z_door_top)
    # Recessed door leaves & warm reception glazing
    mesh.box_local('window_warm', ox, oy, dx, dy, nx, ny, uc - door_hw + 0.14, uc + door_hw - 0.14, -0.46, -0.40, z_step + 0.78, z_door_top - 0.72)
    # Central door mullion & push-bar / kickplate
    mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, uc - 0.04, uc + 0.04, -0.42, -0.35, z_step + 0.40, z_door_top - 0.68)
    mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, uc - door_hw + 0.12, uc + door_hw - 0.12, -0.42, -0.36, z_step + 0.40, z_step + 0.78)
    # Transom bar & glazed fanlight
    mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, uc - door_hw, uc + door_hw, -0.44, -0.32, z_door_top - 0.74, z_door_top - 0.64)
    mesh.box_local('window_warm', ox, oy, dx, dy, nx, ny, uc - door_hw + 0.14, uc + door_hw - 0.14, -0.45, -0.38, z_door_top - 0.62, z_door_top - 0.10)
    for fm in (-0.42, 0.0, 0.42):
        mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, uc + fm - 0.025, uc + fm + 0.025, -0.41, -0.35, z_door_top - 0.64, z_door_top - 0.08)

    # Portal entablature, frieze with gilded "SAVOY HILL HOUSE" plaque, and projecting cornice hood
    mesh.box_local('stone', ox, oy, dx, dy, nx, ny, uc - half_w - 0.08, uc + half_w + 0.08, -0.02, 0.44, z_gf_top - 0.45, z_gf_top - 0.05)
    mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, uc - 1.25, uc + 1.25, 0.42, 0.47, z_gf_top - 0.38, z_gf_top - 0.12)
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, uc - 1.05, uc + 1.05, 0.46, 0.49, z_gf_top - 0.30, z_gf_top - 0.20)
    mesh.cornice_band(
        ox, oy, dx, dy, nx, ny, uc - half_w - 0.06, uc + half_w + 0.06, z_gf_top - 0.05,
        m='trim', height=0.28, proj=0.56, steps=3, dentils=True,
    )

    # Flanking bronze wall lanterns
    _add_wall_lantern(mesh, ox, oy, dx, dy, nx, ny, uc - half_w - 0.32, z_step + 2.35)
    _add_wall_lantern(mesh, ox, oy, dx, dy, nx, ny, uc + half_w + 0.32, z_step + 2.35)


def _compute_bays(L: float, margin_lo: float, margin_hi: float, target_pitch: float = 3.15) -> list[float]:
    """Compute evenly spaced bay centers along an edge of length L."""
    usable = L - margin_lo - margin_hi
    if usable < 1.8:
        return [0.5 * L]
    n = max(1, int(round(usable / target_pitch)))
    step = usable / n
    return [margin_lo + (i + 0.5) * step for i in range(n)]


def _build_street_facade(
    mesh: ArchMesh,
    edge: dict,
    edge_idx: int,
    z_base: float,
    z_plinth: float,
    z_gf_top: float,
    z_f1_top: float,
    z_f2_top: float,
    z_f3_top: float,
    z_f4_top: float,
    z_eave: float,
    party_lo: bool,
    party_hi: bool,
    has_main_entrance: bool = False,
) -> list[float]:
    """Build a formal Victorian/Edwardian red-brick and Portland stone street elevation.

    Returns the list of bay centers so mansard dormers can align cleanly above.
    """
    ox, oy = edge['p0']
    dx, dy = edge['dir']
    nx, ny = edge['normal']
    L = edge['length']
    zg0 = edge['z_ground_0']
    zg1 = edge['z_ground_1']

    # Trim edge extents slightly where adjacent to a party wall so no projection crosses the boundary
    u_lo = 0.16 if party_lo else 0.0
    u_hi = L - 0.16 if party_hi else L

    # 1. Dark granite foundation skirt & plinth (grounded down to z_base = z_ground_min - 1.5m)
    mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, u_lo, u_hi, -0.06, 0.12, z_base, z_plinth)
    mesh.box_local('stone_dark', ox, oy, dx, dy, nx, ny, u_lo, u_hi, -0.02, 0.16, z_plinth, z_plinth + 0.14)

    # 2. Rusticated Portland stone ground floor (z_plinth + 0.14 .. z_gf_top)
    z_gf_lo = z_plinth + 0.14
    mesh.box_local('stone', ox, oy, dx, dy, nx, ny, u_lo, u_hi, -0.06, 0.05, z_gf_lo, z_gf_top)
    # Horizontal rustication channel courses on ground floor
    zc = z_gf_lo + 0.25
    while zc < z_gf_top - 0.55:
        mesh.box_local('trim', ox, oy, dx, dy, nx, ny, u_lo + 0.04, u_hi - 0.04, 0.04, 0.09, zc, zc + 0.34)
        zc += 0.52

    # 3. Red-brick upper storeys backing plane (z_gf_top .. z_eave)
    mesh.box_local('brick_red', ox, oy, dx, dy, nx, ny, u_lo, u_hi, -0.06, 0.02, z_gf_top, z_eave)

    # 4. Banded Portland stone corner piers / quoins on upper storeys
    pier_w = 0.85
    pier_spans = []
    if not party_lo:
        pier_spans.append((0.0, pier_w))
    else:
        pier_spans.append((0.18, 0.18 + 0.65))
    if not party_hi:
        pier_spans.append((L - pier_w, L))
    else:
        pier_spans.append((L - 0.18 - 0.65, L - 0.18))

    for pu0, pu1 in pier_spans:
        mesh.box_local('stone', ox, oy, dx, dy, nx, ny, pu0, pu1, 0.0, 0.11, z_gf_top, z_f4_top)
        zq = z_gf_top + 0.28
        while zq < z_f4_top - 0.45:
            mesh.box_local('trim', ox, oy, dx, dy, nx, ny, pu0 + 0.02, pu1 - 0.02, 0.09, 0.16, zq, zq + 0.34)
            zq += 0.58

    # 5. Compute bay rhythm
    bays = _compute_bays(L, margin_lo=1.30, margin_hi=1.30, target_pitch=3.15)
    n_bays = len(bays)
    entrance_idx = n_bays // 2 if has_main_entrance else -1

    # Intermediate stone pilasters every 2 bays (and flanking the main entrance bay)
    if n_bays >= 4:
        for i in range(n_bays - 1):
            place = (i % 2 == 1) or (has_main_entrance and i in (entrance_idx - 1, entrance_idx))
            if place:
                up = 0.5 * (bays[i] + bays[i + 1])
                mesh.pilaster(
                    ox, oy, dx, dy, nx, ny, up, z_gf_top + 0.24, z_f4_top,
                    width=0.46, proj=0.13, m='stone', base_h=0.40, cap_h=0.36,
                )

    # 6. Lower-ground areaway windows where Savoy Hill terrain drops significantly (e.g. West facade)
    for i, uc in enumerate(bays):
        t = uc / max(L, 1e-3)
        zg_local = zg0 + t * (zg1 - zg0)
        if z_plinth - zg_local > 1.75:
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny, uc - 0.72, uc + 0.72,
                max(zg_local + 0.35, z_plinth - 1.65), z_plinth - 0.22,
                reveal_m='granite_dark', frame_m='shopfront_dark', glass_m='pane',
                sill_m='stone_dark', lintel_m='stone_dark', recess=0.22,
                mullions=1, transoms=1, sill_proj=0.12, lintel_h=0.18, lintel_proj=0.06,
            )

    # 7. Ground floor windows + optional Savoy Hill main entrance portal
    for i, uc in enumerate(bays):
        if i == entrance_idx:
            t = uc / max(L, 1e-3)
            zg_local = zg0 + t * (zg1 - zg0)
            _add_entrance_portal(mesh, ox, oy, dx, dy, nx, ny, uc, zg_local, z_plinth, z_gf_top)
        else:
            hw = 0.86
            gm = 'window_warm' if (i % 2 == 0) else 'pane'
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny, uc - hw, uc + hw, z_gf_lo + 0.55, z_gf_top - 0.55,
                reveal_m='stone', frame_m='shopfront_dark', glass_m=gm,
                sill_m='trim', lintel_m='trim', recess=0.26,
                mullions=2, transoms=2, sill_proj=0.16, lintel_h=0.26, lintel_proj=0.11,
                keystone=True, pediment='cornice',
            )

    # 8. Ground-to-1st-floor Portland stone stringcourse / cornice band
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, u_lo, u_hi, z_gf_top, m='trim', height=0.28, proj=0.28, steps=2, dentils=False)

    # 9. 1st Floor (Piano Nobile — National Trust London HQ floor): z_gf_top .. z_f1_top
    for i, uc in enumerate(bays):
        is_center = (i == entrance_idx) or (not has_main_entrance and i == n_bays // 2)
        hw = 0.82 if is_center else 0.76
        ped = 'triangular' if (is_center or i % 2 == 0) else 'cornice'
        gm = 'window_warm' if (i % 3 != 1) else 'pane'
        mesh.recessed_window(
            ox, oy, dx, dy, nx, ny, uc - hw, uc + hw, z_gf_top + 0.54, z_f1_top - 0.52,
            reveal_m='trim', frame_m='shopfront_dark', glass_m=gm,
            sill_m='stone', lintel_m='trim', recess=0.24,
            mullions=2, transoms=2, sill_proj=0.16, lintel_h=0.22, lintel_proj=0.10,
            keystone=(ped != 'triangular'), pediment=ped,
            balcony=is_center, iron_m='iron',
        )

    # 1st-to-2nd floor stone band course
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, u_lo, u_hi, z_f1_top, m='stone', height=0.20, proj=0.20, steps=2, dentils=False)

    # 10. 2nd Floor: z_f1_top .. z_f2_top
    for i, uc in enumerate(bays):
        hw = 0.75
        gm = 'window_warm' if ((i + edge_idx) % 4 == 0) else 'pane'
        mesh.recessed_window(
            ox, oy, dx, dy, nx, ny, uc - hw, uc + hw, z_f1_top + 0.48, z_f2_top - 0.44,
            reveal_m='trim', frame_m='shopfront_dark', glass_m=gm,
            sill_m='stone', lintel_m='trim', recess=0.22,
            mullions=2, transoms=2, sill_proj=0.14, lintel_h=0.20, lintel_proj=0.09,
            keystone=True, pediment='cornice',
        )

    # 2nd-to-3rd floor sill band
    mesh.box_local('stone', ox, oy, dx, dy, nx, ny, u_lo, u_hi, -0.02, 0.14, z_f2_top, z_f2_top + 0.16)

    # 11. 3rd Floor: z_f2_top .. z_f3_top
    for i, uc in enumerate(bays):
        hw = 0.74
        gm = 'window_warm' if ((i + edge_idx) % 5 == 0) else 'pane'
        mesh.recessed_window(
            ox, oy, dx, dy, nx, ny, uc - hw, uc + hw, z_f2_top + 0.42, z_f3_top - 0.40,
            reveal_m='trim', frame_m='shopfront_dark', glass_m=gm,
            sill_m='stone', lintel_m='trim', recess=0.20,
            mullions=1, transoms=2, sill_proj=0.13, lintel_h=0.19, lintel_proj=0.08,
            keystone=True,
        )

    # 3rd-to-4th floor stone stringcourse
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, u_lo, u_hi, z_f3_top, m='stone', height=0.20, proj=0.20, steps=2, dentils=False)

    # 12. 4th Floor (Top full masonry storey): z_f3_top .. z_f4_top
    for i, uc in enumerate(bays):
        hw = 0.72
        mesh.recessed_window(
            ox, oy, dx, dy, nx, ny, uc - hw, uc + hw, z_f3_top + 0.46, z_f4_top - 0.42,
            reveal_m='trim', frame_m='ivory', glass_m='pane',
            sill_m='stone', lintel_m='trim', recess=0.20,
            mullions=1, transoms=1, sill_proj=0.13, lintel_h=0.18, lintel_proj=0.08,
            keystone=False,
        )

    # 13. Bold Portland stone entablature frieze & stepped dentil main cornice (z_f4_top .. z_eave)
    mesh.box_local('stone', ox, oy, dx, dy, nx, ny, u_lo, u_hi, -0.02, 0.12, z_f4_top, z_f4_top + 0.36)
    mesh.cornice_band(
        ox, oy, dx, dy, nx, ny, u_lo + 0.08, u_hi - 0.08, z_f4_top + 0.36,
        m='trim', height=z_eave - (z_f4_top + 0.36), proj=0.44, steps=3, dentils=True,
    )

    # 14. Classical stone parapet with recessed balustrade panels above main cornice (z_eave .. z_eave + 0.80)
    z_par = z_eave + 0.78
    mesh.box_local('stone', ox, oy, dx, dy, nx, ny, u_lo, u_hi, -0.34, 0.08, z_eave, z_par)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, u_lo, u_hi, -0.38, 0.16, z_par, z_par + 0.14)
    # Recessed baluster bays aligned with window bays
    for uc in bays:
        pu0, pu1 = uc - 0.88, uc + 0.88
        if pu0 < u_lo + 0.35 or pu1 > u_hi - 0.35:
            continue
        mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, pu0, pu1, 0.04, 0.11, z_eave + 0.14, z_par - 0.08)
        for bi in range(5):
            bu = pu0 + 0.18 + bi * (pu1 - pu0 - 0.36) / 4.0
            mesh.box_local('trim', ox, oy, dx, dy, nx, ny, bu - 0.05, bu + 0.05, 0.06, 0.14, z_eave + 0.16, z_par - 0.10)

    # Raised central pedimented attic crest over the main Savoy Hill entrance
    if has_main_entrance and entrance_idx >= 0:
        ec = bays[entrance_idx]
        mesh.box_local('stone', ox, oy, dx, dy, nx, ny, ec - 1.95, ec + 1.95, -0.32, 0.14, z_par + 0.14, z_par + 0.68)
        mesh.box_local('trim', ox, oy, dx, dy, nx, ny, ec - 2.05, ec + 2.05, -0.34, 0.22, z_par + 0.68, z_par + 0.82)
        mesh.box_local('trim', ox, oy, dx, dy, nx, ny, ec - 1.45, ec + 1.45, -0.30, 0.20, z_par + 0.82, z_par + 1.08)
        mesh.box_local('trim', ox, oy, dx, dy, nx, ny, ec - 0.78, ec + 0.78, -0.28, 0.20, z_par + 1.08, z_par + 1.28)
        mesh.box_local('gold', ox, oy, dx, dy, nx, ny, ec - 0.85, ec + 0.85, 0.13, 0.18, z_par + 0.26, z_par + 0.56)

    return bays


def _build_courtyard_facade(
    mesh: ArchMesh,
    edge: dict,
    edge_idx: int,
    z_base: float,
    z_plinth: float,
    z_gf_top: float,
    z_f1_top: float,
    z_f2_top: float,
    z_f3_top: float,
    z_f4_top: float,
    z_eave: float,
    party_lo: bool,
    party_hi: bool,
) -> list[float]:
    """Build authentic London stock-brick rear courtyard / lightwell elevations (Edges 2 & 3)."""
    ox, oy = edge['p0']
    dx, dy = edge['dir']
    nx, ny = edge['normal']
    L = edge['length']

    u_lo = 0.16 if party_lo else 0.0
    u_hi = L - 0.16 if party_hi else L

    # Dark brick/granite base plinth grounded down to z_base
    mesh.box_local('brick_dark', ox, oy, dx, dy, nx, ny, u_lo, u_hi, -0.05, 0.08, z_base, z_plinth)
    mesh.box_local('stone_dark', ox, oy, dx, dy, nx, ny, u_lo, u_hi, -0.02, 0.12, z_plinth, z_plinth + 0.12)

    bays = _compute_bays(L, margin_lo=1.50, margin_hi=1.50, target_pitch=3.20)
    hw = 0.68 if L > 10.0 else 0.62

    floor_bands = [
        (z_plinth + 0.55, z_gf_top - 0.55, 1, 2),
        (z_gf_top + 0.52, z_f1_top - 0.48, 1, 2),
        (z_f1_top + 0.48, z_f2_top - 0.44, 1, 2),
        (z_f2_top + 0.44, z_f3_top - 0.42, 1, 1),
        (z_f3_top + 0.44, z_f4_top - 0.42, 1, 1),
    ]
    for f_idx, (wz0, wz1, mul, trn) in enumerate(floor_bands):
        for b_idx, uc in enumerate(bays):
            gm = 'window_warm' if (f_idx == 1 and b_idx % 2 == 0) else 'pane'
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny, uc - hw, uc + hw, wz0, wz1,
                reveal_m='stock', frame_m='ivory', glass_m=gm,
                sill_m='stone', lintel_m='brick_red', recess=0.18,
                mullions=mul, transoms=trn, sill_proj=0.11, lintel_h=0.22, lintel_proj=0.04,
            )

    # Simple stone stringcourses and eave coping
    for z_band in (z_gf_top, z_f2_top):
        mesh.box_local('stone', ox, oy, dx, dy, nx, ny, u_lo, u_hi, -0.02, 0.09, z_band - 0.06, z_band + 0.10)
    mesh.box_local('stone', ox, oy, dx, dy, nx, ny, u_lo, u_hi, -0.02, 0.16, z_eave - 0.22, z_eave + 0.04)

    # Cast-iron rainwater downpipes on the long courtyard facade (Edge 3)
    if edge_idx == 3 and L > 12.0:
        for dp_u in (0.45, L - 0.55):
            px = ox + dp_u * dx + 0.09 * nx
            py = oy + dp_u * dy + 0.09 * ny
            mesh.cylinder('iron', px, py, z_base + 0.5, 0.06, 0.06, z_eave - z_base - 0.6, n=8)
            mesh.box_local('iron', ox, oy, dx, dy, nx, ny, dp_u - 0.15, dp_u + 0.15, 0.0, 0.22, z_eave - 0.60, z_eave - 0.25)

    return bays


def build_refined(spec: dict) -> list:
    mesh = ArchMesh(spec['label'])
    poly_spec = spec['polygons'][0]
    ext_pts = poly_spec['exterior']
    poly = sh.orient_polygons(sg.Polygon(ext_pts))
    edges = poly_spec['edges']
    n_edges = len(edges)

    # Vertical datum anchored to sloped Savoy Hill terrain & LiDAR:
    # z_ground = [3.33, 5.84], lidar_p50 = 25.82, lidar_p75 = 28.18, lidar_p95 = 30.22, current_max = 27.87
    z_base = spec['z_ground_min'] - 1.50  # 1.83m (deep foundation skirt below lowest terrain)
    z_plinth = 6.20
    z_gf_top = 10.30
    z_f1_top = 13.90
    z_f2_top = 17.30
    z_f3_top = 20.60
    z_f4_top = 23.95
    z_eave = 24.85
    z_roof_top = 27.95

    # 1. Core massing shell: London stock brick from z_base to z_eave.
    # Party walls (Edges 1 & 4) remain completely flush stock brick with zero protrusions.
    mesh.extrude_polygon_walls('stock', poly, z_base, z_eave)

    # 2. Articulate every non-party-wall edge and collect dormer bay alignments
    dormer_specs: list[tuple[dict, list[float], bool]] = []
    for idx, edge in enumerate(edges):
        if edge['is_party_wall']:
            continue
        party_lo = edges[(idx - 1) % n_edges]['is_party_wall']
        party_hi = edges[(idx + 1) % n_edges]['is_party_wall']

        # Street elevations: Edge 0 (West Savoy Hill), Edge 5 (East Savoy Street),
        # Edge 6 (North Savoy Hill main entrance), Edge 7 (North Savoy Hill west section)
        if edge['street_dist'] < 18.0:
            is_main_front = (idx == 6)
            bays = _build_street_facade(
                mesh, edge, idx,
                z_base, z_plinth, z_gf_top, z_f1_top, z_f2_top, z_f3_top, z_f4_top, z_eave,
                party_lo=party_lo, party_hi=party_hi,
                has_main_entrance=is_main_front,
            )
            dormer_specs.append((edge, bays, is_main_front))
        else:
            bays = _build_courtyard_facade(
                mesh, edge, idx,
                z_base, z_plinth, z_gf_top, z_f1_top, z_f2_top, z_f3_top, z_f4_top, z_eave,
                party_lo=party_lo, party_hi=party_hi,
            )
            if edge['length'] > 10.0:
                dormer_specs.append((edge, bays, False))

    # 3. Dark slate mansard attic storey (z_eave=24.85 .. z_roof_top=27.95) + flat lead deck
    mesh.mansard_roof(
        poly, z_eave, z_roof_top, inset=1.45,
        slope_m='slate_dark', cap_m='lead', parapet_m='stone', parapet_h=0.62,
    )

    # 4. Lead-clad mansard dormer windows aligned with bays on non-party-wall faces
    for edge, bays, is_main_front in dormer_specs:
        ox, oy = edge['p0']
        dx, dy = edge['dir']
        nx, ny = edge['normal']
        center_idx = len(bays) // 2 if is_main_front else -1
        for i, uc in enumerate(bays):
            # Skip dormer directly behind the raised central pediment crest on Edge 6
            if i == center_idx:
                continue
            dox = ox - 0.74 * nx
            doy = oy - 0.74 * ny
            mesh.dormer_window(
                dox, doy, dx, dy, nx, ny, uc, z_eave + 0.45,
                width=1.45, height=1.78, depth=1.35,
                cheek_m='lead', frame_m='ivory', glass_m='pane', roof_m='lead',
            )

    # 5. Rooftop structures on the flat lead deck (z_roof_top = 27.95 .. ~30.20, matching lidar_p95 = 30.22)
    # Use Edge 6 (Savoy Hill North) orientation as primary building axis
    north_edge = edges[6]
    ndx, ndy = north_edge['dir']
    roof_ang = atan2(-ndy, -ndx)  # along +X east-west building axis

    # 5a. Central glazed atrium skylight / roof lantern (above main Savoy Hill range)
    lat_x, lat_y = -230.5, 43.4
    mesh.block('lead', lat_x, lat_y, z_roof_top, 7.20, 3.60, 0.36, roof_ang)
    mesh.block('skylight', lat_x, lat_y, z_roof_top + 0.36, 6.70, 3.15, 0.56, roof_ang, top='skylight')
    mesh.block('iron', lat_x, lat_y, z_roof_top + 0.92, 6.85, 0.14, 0.10, roof_ang)
    for lu in (-2.4, -0.8, 0.8, 2.4):
        rx = lat_x + lu * cos(roof_ang)
        ry = lat_y + lu * sin(roof_ang)
        mesh.block('iron', rx, ry, z_roof_top + 0.36, 0.08, 3.25, 0.58, roof_ang)

    # 5b. Refurbished timber-decked roof terrace on the eastern wing (Savoy Street side)
    ter_x, ter_y = -218.2, 43.9
    ter_l, ter_w = 8.40, 6.40
    mesh.block('deck', ter_x, ter_y, z_roof_top, ter_l, ter_w, 0.12, roof_ang, top='deck')
    # Perimeter glass & dark-iron terrace balustrade (4 sides)
    ca, sa = cos(roof_ang), sin(roof_ang)
    for side in (-1.0, 1.0):
        # Long edges (North & South of terrace)
        bx = ter_x - side * (ter_w * 0.5 - 0.08) * sa
        by = ter_y + side * (ter_w * 0.5 - 0.08) * ca
        mesh.block('glass_clear', bx, by, z_roof_top + 0.12, ter_l - 0.16, 0.06, 1.02, roof_ang)
        mesh.block('iron', bx, by, z_roof_top + 1.14, ter_l, 0.09, 0.06, roof_ang)
        # Short edges (East & West of terrace)
        sx = ter_x + side * (ter_l * 0.5 - 0.08) * ca
        sy = ter_y + side * (ter_l * 0.5 - 0.08) * sa
        mesh.block('glass_clear', sx, sy, z_roof_top + 0.12, 0.06, ter_w - 0.16, 1.02, roof_ang)
        mesh.block('iron', sx, sy, z_roof_top + 1.14, 0.09, ter_w, 0.06, roof_ang)
    # Low terrace planter boxes with greenery
    for pu in (-3.2, 3.2):
        px = ter_x + pu * ca - 2.35 * sa
        py = ter_y + pu * sa + 2.35 * ca
        mesh.block('stone_dark', px, py, z_roof_top + 0.12, 1.50, 0.65, 0.52, roof_ang)
        mesh.block('leaf2', px, py, z_roof_top + 0.64, 1.32, 0.48, 0.36, roof_ang)

    # 5c. Recessed rooftop MEPH plant enclosure & louvred screen on the deeper West Wing
    pl_x, pl_y = -246.2, 38.6
    mesh.block('zinc', pl_x, pl_y, z_roof_top, 7.60, 8.20, 1.75, roof_ang, top='gravel')
    mesh.block('steel', pl_x, pl_y, z_roof_top + 1.75, 7.80, 8.40, 0.12, roof_ang, top='lead')
    # Rooftop air-handling units & extract flues rising gently inside plant screen
    mesh.block('grey', pl_x - 1.6 * ca, pl_y - 1.6 * sa, z_roof_top + 1.75, 2.40, 1.80, 0.42, roof_ang)
    mesh.cylinder('steel', pl_x + 2.1 * ca, pl_y + 2.1 * sa, z_roof_top + 1.75, 0.28, 0.25, 0.52, n=10)

    # 5d. Three Victorian brick chimney stacks inset along the party wall spines (top ~ 30.15m)
    # Stack 1: South-west party wall spine (Edge 1)
    e1 = edges[1]
    e1_ox, e1_oy = e1['p0']
    e1_dx, e1_dy = e1['dir']
    e1_nx, e1_ny = e1['normal']
    e1_ang = atan2(e1_dy, e1_dx)
    c1_x = e1_ox + 6.70 * e1_dx - 1.85 * e1_nx
    c1_y = e1_oy + 6.70 * e1_dy - 1.85 * e1_ny
    mesh.chimney_stack(
        c1_x, c1_y, z_roof_top - 0.15,
        l=2.60, w=0.92, h=1.75, ang=e1_ang,
        body_m='brick_red', cap_m='stone', pot_m='terracotta', n_pots=4,
    )

    # Stack 2: South-east party wall spine (Edge 4)
    e4 = edges[4]
    e4_ox, e4_oy = e4['p0']
    e4_dx, e4_dy = e4['dir']
    e4_nx, e4_ny = e4['normal']
    e4_ang = atan2(e4_dy, e4_dx)
    c2_x = e4_ox + 3.80 * e4_dx - 1.85 * e4_nx
    c2_y = e4_oy + 3.80 * e4_dy - 1.85 * e4_ny
    mesh.chimney_stack(
        c2_x, c2_y, z_roof_top - 0.15,
        l=2.20, w=0.88, h=1.70, ang=e4_ang,
        body_m='brick_red', cap_m='stone', pot_m='terracotta', n_pots=3,
    )

    # Stack 3: Central-west spine stack near junction of West Wing and main range
    mesh.chimney_stack(
        -240.8, 46.2, z_roof_top - 0.15,
        l=2.30, w=0.88, h=1.65, ang=roof_ang,
        body_m='brick_red', cap_m='stone', pot_m='terracotta', n_pots=4,
    )

    return mesh.to_payload()
