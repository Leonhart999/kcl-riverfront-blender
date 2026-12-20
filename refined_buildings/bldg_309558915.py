"""Refined 3D architectural model for Building #11 (OSM ID: 309558915).

Real building: LSE Clement House (99-101 Aldwych, originally General Buildings,
London headquarters of General Accident, Fire & Life Assurance Corp. Ltd.),
situated on the convex eastern curve of Aldwych meeting the Strand, London WC2B 4JF.
Architect: Sir John James Burnet (with Thomas S. Tait; architectural sculpture by
Alfred Hodges), built 1909-1911. Grade II listed (NHLE 1066494).

Architectural character:
- Restrained Edwardian Beaux-Arts Neoclassical Portland stone ashlar facade
  curving in seven grand classical bays along Aldwych toward the Strand.
- Dark Belgian Petit Granit plinth stepping cleanly down the 2.6m Aldwych-to-Strand
  street slope, with recessed basement lightwell grilles on the lower eastern bays.
- Tall ground-floor colonnade featuring coupled Doric columns flanking the central
  deep-recessed bronze entrance portal and adjacent tall ground openings.
- Four upper main storeys in crisp Portland stone with channelled piers, dark-bronze
  framed casement windows, projecting sills on brackets, selective Juliet balustrades,
  and sculpted high-relief triangular pedimental groupings (Alfred Hodges) on the upper
  facade below a boldly projecting, dentilled main entablature.
- Recessed Portland stone attic storey behind a crowning parapet balustrade, topped
  by a steep dark-slate dormered mansard roof, central rotunda skylight lantern,
  stone-and-brick chimney stacks with terracotta pots, and discreet rear plant screen.
"""
from __future__ import annotations

from math import atan2, cos, hypot, sin
import shapely as sh

from refined_buildings.common import ArchMesh


def _doric_column(
    mesh: ArchMesh,
    x: float, y: float, z0: float, z1: float,
    radius: float = 0.23,
    m: str = 'trim',
    plinth_m: str = 'granite_dark',
) -> None:
    """Classical Edwardian Doric column with plinth, moulded base, tapered shaft, and abacus."""
    h = z1 - z0
    if h < 1.2:
        return
    plinth_h = 0.32
    base_h = 0.16
    cap_h = 0.28
    shaft_z0 = z0 + plinth_h + base_h
    shaft_h = max(0.4, h - plinth_h - base_h - cap_h)

    # Square stone plinth & moulded circular base
    mesh.block(plinth_m, x, y, z0, radius * 2.55, radius * 2.55, plinth_h)
    mesh.cylinder(m, x, y, z0 + plinth_h, radius * 1.24, radius * 1.12, base_h, n=10)
    # Slightly entasis-tapered shaft
    mesh.cylinder(m, x, y, shaft_z0, radius, radius * 0.88, shaft_h, n=10)
    # Echinus & square abacus capital
    ech_z = shaft_z0 + shaft_h
    mesh.cylinder(m, x, y, ech_z, radius * 0.90, radius * 1.18, cap_h * 0.55, n=10)
    mesh.block(m, x, y, ech_z + cap_h * 0.55, radius * 2.55, radius * 2.55, cap_h * 0.45)


def _sculpted_pediment_group(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    uc: float, z0: float, width: float,
    stone_m: str = 'trim',
    relief_m: str = 'stone_warm',
) -> None:
    """Triangular pediment with high-relief twin sculptural groupings (Alfred Hodges motif)."""
    hw = width * 0.5
    # Projecting pediment shelf / cornice bed
    mesh.box_local(stone_m, ox, oy, dx, dy, nx, ny, uc - hw - 0.14, uc + hw + 0.14, -0.02, 0.28, z0, z0 + 0.14)
    # Stepped triangular tympanum backing
    mesh.box_local(stone_m, ox, oy, dx, dy, nx, ny, uc - hw * 0.86, uc + hw * 0.86, -0.02, 0.20, z0 + 0.14, z0 + 0.36)
    mesh.box_local(stone_m, ox, oy, dx, dy, nx, ny, uc - hw * 0.58, uc + hw * 0.58, -0.02, 0.22, z0 + 0.36, z0 + 0.56)
    mesh.box_local(stone_m, ox, oy, dx, dy, nx, ny, uc - hw * 0.26, uc + hw * 0.26, -0.02, 0.24, z0 + 0.56, z0 + 0.74)
    # Twin high-relief carved figurative blocks + central cartouche in tympanum
    mesh.box_local(relief_m, ox, oy, dx, dy, nx, ny, uc - 0.14, uc + 0.14, 0.16, 0.30, z0 + 0.16, z0 + 0.58)
    for side in (-1.0, 1.0):
        uf = uc + side * (hw * 0.44)
        mesh.box_local(relief_m, ox, oy, dx, dy, nx, ny, uf - 0.16, uf + 0.16, 0.14, 0.27, z0 + 0.14, z0 + 0.42)


def _bronze_casement_window(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z0: float, z1: float,
    d_wall: float = 0.0,
    recess: float = 0.28,
    reveal_m: str = 'stone_warm',
    frame_m: str = 'bronze',
    glass_m: str = 'pane',
    trim_m: str = 'trim',
    mullions: int = 2,
    transoms: int = 1,
    keystone: bool = False,
    cornice_hood: bool = False,
    sculpted_pediment: bool = False,
    balcony: bool = False,
) -> None:
    """Deeply recessed Edwardian Beaux-Arts Portland stone & dark-bronze casement window."""
    w = u1 - u0
    h = z1 - z0
    if w < 0.55 or h < 0.70:
        return

    jt = min(0.09, w * 0.08)
    d_back = d_wall - recess
    d_front = d_wall + 0.03

    # Stone reveal surround
    mesh.box_local(reveal_m, ox, oy, dx, dy, nx, ny, u0, u0 + jt, d_back, d_front, z0, z1)
    mesh.box_local(reveal_m, ox, oy, dx, dy, nx, ny, u1 - jt, u1, d_back, d_front, z0, z1)
    mesh.box_local(reveal_m, ox, oy, dx, dy, nx, ny, u0, u1, d_back, d_front, z1 - jt, z1)

    # Recessed glass plane
    gd = d_back + 0.05
    mesh.box_local(glass_m, ox, oy, dx, dy, nx, ny, u0 + jt * 0.8, u1 - jt * 0.8, gd - 0.03, gd, z0 + 0.02, z1 - jt * 0.8)

    # Dark bronze perimeter frame, mullions & transoms
    ft = 0.052
    fd0, fd1 = gd, gd + 0.06
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, u0 + jt, u0 + jt + ft, fd0, fd1, z0 + 0.02, z1 - jt)
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, u1 - jt - ft, u1 - jt, fd0, fd1, z0 + 0.02, z1 - jt)
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, u0 + jt, u1 - jt, fd0, fd1, z0 + 0.02, z0 + 0.02 + ft)
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, u0 + jt, u1 - jt, fd0, fd1, z1 - jt - ft, z1 - jt)

    for i in range(1, mullions + 1):
        um = u0 + w * i / (mullions + 1)
        mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, um - 0.024, um + 0.024, fd0, fd1, z0 + 0.02, z1 - jt)
    for j in range(1, transoms + 1):
        # Upper transom positioned at ~68% height for classic Edwardian proportion
        frac = 0.68 if transoms == 1 else j / (transoms + 1)
        zm = z0 + h * frac
        mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, u0 + jt, u1 - jt, fd0, fd1, zm - 0.025, zm + 0.025)

    # Projecting Portland stone sill + corbel brackets
    mesh.box_local(trim_m, ox, oy, dx, dy, nx, ny, u0 - 0.09, u1 + 0.09, d_wall - 0.04, d_wall + 0.16, z0 - 0.13, z0 + 0.02)
    for side in (-1.0, 1.0):
        ub = (u0 + 0.14) if side < 0 else (u1 - 0.14)
        mesh.box_local(trim_m, ox, oy, dx, dy, nx, ny, ub - 0.07, ub + 0.07, d_wall - 0.02, d_wall + 0.13, z0 - 0.28, z0 - 0.13)

    # Classical flat architrave lintel
    mesh.box_local(trim_m, ox, oy, dx, dy, nx, ny, u0 - 0.10, u1 + 0.10, d_wall - 0.02, d_wall + 0.10, z1, z1 + 0.22)

    if keystone:
        um = 0.5 * (u0 + u1)
        mesh.box_local(trim_m, ox, oy, dx, dy, nx, ny, um - 0.13, um + 0.13, d_wall, d_wall + 0.17, z1 - 0.05, z1 + 0.34)

    if cornice_hood:
        mesh.box_local(trim_m, ox, oy, dx, dy, nx, ny, u0 - 0.16, u1 + 0.16, d_wall - 0.02, d_wall + 0.22, z1 + 0.22, z1 + 0.36)

    if sculpted_pediment:
        _sculpted_pediment_group(mesh, ox, oy, dx, dy, nx, ny, 0.5 * (u0 + u1), z1 + 0.20, w + 0.16, stone_m=trim_m, relief_m='stone_warm')

    if balcony:
        mesh.box_local(trim_m, ox, oy, dx, dy, nx, ny, u0 - 0.12, u1 + 0.12, d_wall, d_wall + 0.38, z0 - 0.16, z0 + 0.02)
        mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, u0 - 0.08, u1 + 0.08, d_wall + 0.31, d_wall + 0.37, z0 + 0.86, z0 + 0.92)
        nb = max(4, min(7, int(w / 0.34)))
        for k in range(nb + 1):
            ub = (u0 - 0.04) + (w + 0.08) * k / nb
            mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, ub - 0.016, ub + 0.016, d_wall + 0.32, d_wall + 0.36, z0 + 0.02, z0 + 0.88)


def _rear_window(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z0: float, z1: float,
    glass_m: str = 'pane',
) -> None:
    """Crisp, lean recessed window for rear Clement's Inn & lightwell elevations."""
    w = u1 - u0
    h = z1 - z0
    if w < 0.50 or h < 0.70:
        return
    recess = 0.20
    jt = 0.07
    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u0, u0 + jt, -recess, 0.02, z0, z1)
    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u1 - jt, u1, -recess, 0.02, z0, z1)
    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u0, u1, -recess, 0.02, z1 - jt, z1)
    gd = -recess + 0.04
    mesh.box_local(glass_m, ox, oy, dx, dy, nx, ny, u0 + jt, u1 - jt, gd - 0.03, gd, z0 + 0.02, z1 - jt)
    um = 0.5 * (u0 + u1)
    zm = z0 + h * 0.62
    mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, um - 0.022, um + 0.022, gd, gd + 0.045, z0 + 0.02, z1 - jt)
    mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, u0 + jt, u1 - jt, gd, gd + 0.045, zm - 0.024, zm + 0.024)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, u0 - 0.06, u1 + 0.06, -0.02, 0.11, z0 - 0.11, z0 + 0.02)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, u0 - 0.06, u1 + 0.06, -0.02, 0.07, z1, z1 + 0.16)


def _mansard_dormer_at_offset(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    uc: float, z0: float, d_front: float, depth: float,
    width: float = 1.45, height: float = 2.05,
    pediment: bool = True,
    glass_m: str = 'pane',
) -> None:
    """Lead-clad Edwardian dormer projecting through the sloped slate mansard."""
    hw = width * 0.5
    d_back = d_front - depth
    # Lead dormer cheeks & flat top
    mesh.box_local('lead', ox, oy, dx, dy, nx, ny, uc - hw, uc + hw, d_back, d_front, z0, z0 + height, top_m='lead')
    # Pedimented / segmental lead roof hood
    mesh.box_local('lead', ox, oy, dx, dy, nx, ny, uc - hw - 0.10, uc + hw + 0.10, d_back - 0.05, d_front + 0.12, z0 + height, z0 + height + 0.15)
    if pediment:
        mesh.box_local('lead', ox, oy, dx, dy, nx, ny, uc - hw * 0.65, uc + hw * 0.65, d_back, d_front + 0.10, z0 + height + 0.15, z0 + height + 0.36)
        mesh.box_local('lead', ox, oy, dx, dy, nx, ny, uc - hw * 0.28, uc + hw * 0.28, d_back, d_front + 0.08, z0 + height + 0.36, z0 + height + 0.52)
    # Recessed dark-bronze dormer window
    mesh.box_local(glass_m, ox, oy, dx, dy, nx, ny, uc - hw + 0.16, uc + hw - 0.16, d_front - 0.04, d_front + 0.03, z0 + 0.16, z0 + height - 0.16)
    mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, uc - 0.025, uc + 0.025, d_front, d_front + 0.06, z0 + 0.16, z0 + height - 0.16)
    mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, uc - hw + 0.16, uc + hw - 0.16, d_front, d_front + 0.06, z0 + height * 0.56 - 0.025, z0 + height * 0.56 + 0.025)
    # Stone/lead sill
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, uc - hw - 0.05, uc + hw + 0.05, d_front - 0.02, d_front + 0.10, z0 + 0.04, z0 + 0.16)


def _front_bay_centers(edge_idx: int, length: float) -> list[tuple[float, float, bool]]:
    """Return list of (u0, u1, is_central_portal) for the 7-bay curved Aldwych frontage.

    Distribution across the 4 front chord edges (total 31.45m):
      Edge 0 (5.43m): 1 west end pavilion bay  (Bay 1)
      Edge 1 (9.12m): 2 classical bays         (Bays 2-3)
      Edge 2 (10.19m): 2 wide bays, first is central entrance portal (Bays 4-5)
      Edge 3 (6.71m): 2 eastern bays           (Bays 6-7)
    """
    if edge_idx == 0:
        margin = 1.35
        return [(margin, length - margin, False)]
    if edge_idx == 1:
        n = 2
        pad = 0.72
        pitch = (length - 2 * pad) / n
        bw = min(2.35, pitch * 0.62)
        return [
            (pad + (i + 0.5) * pitch - bw * 0.5, pad + (i + 0.5) * pitch + bw * 0.5, False)
            for i in range(n)
        ]
    if edge_idx == 2:
        n = 2
        pad = 0.80
        pitch = (length - 2 * pad) / n
        bw = min(2.55, pitch * 0.62)
        return [
            (pad + (i + 0.5) * pitch - bw * 0.5, pad + (i + 0.5) * pitch + bw * 0.5, i == 0)
            for i in range(n)
        ]
    if edge_idx == 3:
        n = 2
        pad = 0.58
        pitch = (length - 2 * pad) / n
        bw = min(1.95, pitch * 0.64)
        return [
            (pad + (i + 0.5) * pitch - bw * 0.5, pad + (i + 0.5) * pitch + bw * 0.5, False)
            for i in range(n)
        ]
    return []


def build_refined(spec: dict) -> list:
    mesh = ArchMesh(spec['label'])

    poly_data = spec['polygons'][0]
    ext = poly_data['exterior']
    poly = sh.orient_polygons(sh.Polygon(ext))
    edges = poly_data['edges']

    # Vertical datum anchored to terrain slope & LiDAR heights (p75=46.14m, p95=48.19m)
    z_g_min = float(spec['z_ground_min'])   # 11.05m (east Strand corner)
    z_base = z_g_min - 0.60                 # 10.45m (solidly grounded below street)
    z_plinth_top = 13.85                    # Dark granite plinth datum above west Aldwych (13.66m)
    z_gf_top = 19.25                        # Tall ground-floor Doric colonnade (5.40m)
    z_gf_band_top = 19.80                   # Ground-floor entablature / string course

    # Four main upper storeys (Floors 2-5): 4 x 3.80m = 15.20m -> z = 35.00m
    floor_h = 3.80
    floor_zs = [z_gf_band_top + i * floor_h for i in range(4)]  # 19.80, 23.60, 27.40, 31.20
    z_main_top = z_gf_band_top + 4 * floor_h                     # 35.00m
    z_entab_top = 36.35                                          # Primary classical entablature & cornice

    # Recessed 6th (attic) storey behind parapet balustrade
    z_attic_top = 40.65                                          # 4.30m attic storey
    z_mansard_eave = 40.85                                       # Attic cornice / mansard springline
    z_mansard_top = 46.05                                        # Slate mansard crown (matches lidar_p75=46.14m)

    # 1. Core massing: dark granite plinth + Portland stone main body
    mesh.extrude_polygon_walls('granite_dark', poly, z_base, z_plinth_top)
    mesh.extrude_polygon_walls('stone', poly, z_plinth_top, z_entab_top)

    # Cap main roof ledge at z_entab_top (supports recessed attic setback)
    mesh.cap_polygon('lead', poly, z_entab_top)

    # 2. Recessed attic storey (inset 0.55m for authentic Beaux-Arts stepped skyline)
    attic_inset = 0.55
    attic_raw = poly.buffer(-attic_inset, join_style=2)
    attic_poly = attic_raw if attic_raw.geom_type == 'Polygon' else max(attic_raw.geoms, key=lambda g: g.area)
    attic_poly = sh.orient_polygons(attic_poly)

    mesh.extrude_polygon_walls('stone', attic_poly, z_entab_top, z_mansard_eave)

    # 3. Steep dark-slate mansard roof with lead flat deck & stone coping parapet
    roof_deck = mesh.mansard_roof(
        attic_poly,
        z_eave=z_mansard_eave,
        z_top=z_mansard_top,
        inset=1.85,
        slope_m='slate_dark',
        cap_m='lead',
        parapet_m='trim',
        parapet_h=0.50,
    )

    # Identify front curved Aldwych/Strand edges vs. rear/courtyard exposed edges
    front_indices = {0, 1, 2, 3}

    # 4. Detailed facade articulation on every non-party-wall edge
    for idx, edge in enumerate(edges):
        if edge['is_party_wall']:
            # Keep party walls strictly clean masonry with zero protrusions or openings
            continue

        ox, oy = edge['p0']
        dx, dy = edge['dir']
        nx, ny = edge['normal']
        L = float(edge['length'])
        zg0 = float(edge['z_ground_0'])
        zg1 = float(edge['z_ground_1'])
        zg_mid = 0.5 * (zg0 + zg1)

        if idx in front_indices:
            # --- FRONT CURVED ALDWYCH / STRAND PORTLAND STONE FACADE ---
            bays = _front_bay_centers(idx, L)

            # Dark Belgian Petit Granit plinth moulding band & sloped basement lightwells
            mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, 0.0, L, -0.02, 0.14, z_plinth_top - 0.24, z_plinth_top + 0.04)
            # Where street slopes down below z=12.6m (eastern Aldwych/Strand), add dark-bronze basement grille windows
            if zg_mid < 12.65:
                for u0, u1, is_portal in bays:
                    if not is_portal:
                        z_bm_lo = max(zg_mid + 0.25, z_base + 0.85)
                        z_bm_hi = z_plinth_top - 0.32
                        if z_bm_hi - z_bm_lo > 0.55:
                            mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u0 + 0.15, u1 - 0.15, -0.18, 0.04, z_bm_lo, z_bm_hi)
                            for k in range(1, 4):
                                ub = (u0 + 0.15) + (u1 - u0 - 0.30) * k / 4.0
                                mesh.box_local('iron', ox, oy, dx, dy, nx, ny, ub - 0.02, ub + 0.02, 0.02, 0.08, z_bm_lo, z_bm_hi)

            # Rusticated horizontal stone courses on ground-floor piers
            for rz in (14.75, 15.65, 16.55, 17.45, 18.35):
                mesh.box_local('trim', ox, oy, dx, dy, nx, ny, 0.0, L, -0.01, 0.07, rz, rz + 0.08)

            # Ground-floor colonnade: recessed bronze openings flanked by coupled Doric columns
            col_d = 0.44  # Column centerstands proud of recessed ground wall
            for u0, u1, is_portal in bays:
                uc = 0.5 * (u0 + u1)
                bw = u1 - u0
                if is_portal:
                    # Grand central entrance portal (99 Aldwych)
                    z_door_lo = max(zg_mid - 0.10, z_base + 0.35)
                    # Stone entrance steps bridging street slope to portal threshold
                    mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, u0 - 0.25, u1 + 0.25, 0.0, 0.65, z_base, z_plinth_top - 0.25)
                    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, u0 - 0.15, u1 + 0.15, 0.0, 0.45, z_plinth_top - 0.25, z_plinth_top)
                    # Deep dark-bronze portal reveal & glazed double doors + ornate fanlight
                    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u0, u1, -0.58, 0.02, z_plinth_top, z_gf_top - 0.45)
                    mesh.box_local('glass_clear', ox, oy, dx, dy, nx, ny, u0 + 0.18, u1 - 0.18, -0.50, -0.44, z_plinth_top + 0.10, z_gf_top - 0.65)
                    # Bronze door transom & central meeting stile + fanlight verticals
                    z_tr = z_plinth_top + 3.15
                    mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, u0 + 0.12, u1 - 0.12, -0.45, -0.35, z_tr - 0.06, z_tr + 0.06)
                    mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, uc - 0.05, uc + 0.05, -0.45, -0.35, z_plinth_top, z_gf_top - 0.60)
                    for side in (-1.0, 1.0):
                        uf = uc + side * (bw * 0.26)
                        mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, uf - 0.03, uf + 0.03, -0.45, -0.37, z_tr, z_gf_top - 0.60)
                    # Heavy moulded portal architrave & carved stone cartouche above entrance
                    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, u0 - 0.22, u1 + 0.22, -0.02, 0.26, z_gf_top - 0.45, z_gf_top)
                    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, uc - 0.42, uc + 0.42, 0.14, 0.34, z_gf_top - 0.55, z_gf_top + 0.15)
                else:
                    # Tall dark-bronze ground-floor office/colonnade window
                    _bronze_casement_window(
                        mesh, ox, oy, dx, dy, nx, ny,
                        u0, u1, z_plinth_top + 0.12, z_gf_top - 0.45,
                        d_wall=0.0, recess=0.45,
                        reveal_m='stone_warm', frame_m='bronze', glass_m='pane', trim_m='trim',
                        mullions=2, transoms=2, keystone=True,
                    )

                # Coupled Doric columns flanking each ground-floor opening
                for side in (-1.0, 1.0):
                    u_col_in = (u0 - 0.28) if side < 0 else (u1 + 0.28)
                    u_col_out = (u0 - 0.82) if side < 0 else (u1 + 0.82)
                    for uc_col in (u_col_in, u_col_out):
                        if 0.25 <= uc_col <= L - 0.25:
                            cx = ox + uc_col * dx + col_d * nx
                            cy = oy + uc_col * dy + col_d * ny
                            _doric_column(mesh, cx, cy, z_plinth_top, z_gf_top - 0.12, radius=0.21, m='trim', plinth_m='granite_dark')

            # Ground-floor entablature / projecting cornice band
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_gf_top, m='trim', height=0.55, proj=0.44, steps=3, dentils=False)

            # Giant classical vertical stone pilasters framing the bays on Floors 2-5
            pil_us = [0.22, L - 0.22]
            if len(bays) >= 2:
                for b_a, b_b in zip(bays, bays[1:]):
                    pil_us.append(0.5 * (b_a[1] + b_b[0]))
            for up in pil_us:
                mesh.pilaster(ox, oy, dx, dy, nx, ny, up, z_gf_band_top, z_main_top, width=0.58, proj=0.18, m='trim', base_h=0.45, cap_h=0.48)

            # Continuous sill string courses at Piano Nobile (Floor 2) & Floor 5
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, floor_zs[0] + 0.50, m='trim', height=0.18, proj=0.16, steps=2)
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, floor_zs[3] - 0.10, m='trim', height=0.24, proj=0.22, steps=2)

            # Upper-floor bronze casement windows (Floors 2, 3, 4, 5)
            for fi, zf in enumerate(floor_zs):
                wz0 = zf + 0.68
                wz1 = zf + (2.98 if fi == 0 else 2.86)
                for bi, (u0, u1, is_portal) in enumerate(bays):
                    # Warm subtle lighting variation on select academic rooms
                    g_m = 'window_warm' if ((idx + fi + bi) % 5 == 0) else 'pane'
                    _bronze_casement_window(
                        mesh, ox, oy, dx, dy, nx, ny,
                        u0, u1, wz0, wz1,
                        d_wall=0.0, recess=0.28,
                        reveal_m='stone_warm', frame_m='bronze', glass_m=g_m, trim_m='trim',
                        mullions=2 if (u1 - u0) > 1.85 else 1,
                        transoms=1,
                        keystone=(fi in (0, 2)),
                        cornice_hood=(fi == 0),
                        sculpted_pediment=(fi == 2 and (is_portal or idx in (0, 3))),
                        balcony=(fi == 0 and (is_portal or bi == 0)),
                    )

            # Bold crisply profiled primary main entablature with dentils (z = 35.00 .. 36.35m)
            mesh.box_local('trim', ox, oy, dx, dy, nx, ny, -0.08, L + 0.08, -0.02, 0.22, z_main_top, z_main_top + 0.30)
            mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, -0.04, L + 0.04, -0.02, 0.16, z_main_top + 0.30, z_main_top + 0.78)
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_main_top + 0.78, m='trim', height=0.57, proj=0.62, steps=3, dentils=True)

            # Crowning stone parapet balustrade along outer edge in front of recessed attic
            mesh.box_local('trim', ox, oy, dx, dy, nx, ny, 0.0, L, -0.28, 0.04, z_entab_top, z_entab_top + 0.92)
            mesh.box_local('trim', ox, oy, dx, dy, nx, ny, -0.04, L + 0.04, -0.34, 0.10, z_entab_top + 0.92, z_entab_top + 1.08)

            # Recessed 6th (attic) storey windows & pilasters (at d = -attic_inset = -0.55m)
            for u0, u1, _ in bays:
                # Trim bay slightly to stay safely within inset edge endpoints
                au0 = max(0.45, u0)
                au1 = min(L - 0.45, u1)
                if au1 - au0 >= 0.85:
                    _bronze_casement_window(
                        mesh, ox, oy, dx, dy, nx, ny,
                        au0, au1, z_entab_top + 1.15, z_attic_top - 0.45,
                        d_wall=-attic_inset, recess=0.22,
                        reveal_m='stone_warm', frame_m='bronze', glass_m='pane', trim_m='trim',
                        mullions=1, transoms=1,
                    )
                    # Lead-clad pedimental dormer window on slate mansard aligned with bay
                    _mansard_dormer_at_offset(
                        mesh, ox, oy, dx, dy, nx, ny,
                        uc=0.5 * (au0 + au1),
                        z0=z_mansard_eave + 0.48,
                        d_front=-attic_inset - 0.25,
                        depth=1.55,
                        width=min(1.55, (au1 - au0) * 0.78),
                        height=2.15,
                        pediment=True,
                        glass_m='pane',
                    )

            # Secondary attic cornice along inset attic top
            mesh.cornice_band(
                ox - attic_inset * nx, oy - attic_inset * ny, dx, dy, nx, ny,
                0.20, L - 0.20, z_attic_top, m='trim', height=0.28, proj=0.26, steps=2,
            )

        else:
            # --- REAR (CLEMENT'S INN) & COURTYARD / LIGHTWELL ELEVATIONS ---
            # Simple stone plinth cap & string courses
            mesh.box_local('trim', ox, oy, dx, dy, nx, ny, 0.0, L, -0.02, 0.08, z_plinth_top - 0.12, z_plinth_top + 0.04)
            mesh.box_local('trim', ox, oy, dx, dy, nx, ny, 0.0, L, -0.02, 0.10, z_gf_top, z_gf_top + 0.26)

            if L >= 2.2:
                # Rear cornice & parapet coping
                mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_main_top + 0.85, m='trim', height=0.45, proj=0.30, steps=2)
                mesh.box_local('trim', ox, oy, dx, dy, nx, ny, 0.0, L, -0.24, 0.04, z_entab_top, z_entab_top + 0.78)

                # Regular rear window grid
                pad = 0.55 if L > 4.0 else 0.35
                usable = L - 2.0 * pad
                n_rear = max(1, int(usable / 2.65))
                pitch = usable / n_rear
                rw = min(1.55, pitch * 0.62)

                # Ground + 4 main floors on rear
                rear_levels = [(z_plinth_top + 1.05, z_gf_top - 0.70)] + [
                    (zf + 0.72, zf + 2.75) for zf in floor_zs
                ]
                for fi, (rz0, rz1) in enumerate(rear_levels):
                    for bi in range(n_rear):
                        uc = pad + (bi + 0.5) * pitch
                        gm = 'window_warm' if ((idx + fi + bi) % 7 == 0) else 'pane'
                        _rear_window(mesh, ox, oy, dx, dy, nx, ny, uc - rw * 0.5, uc + rw * 0.5, rz0, rz1, glass_m=gm)

                # Rear attic windows & dormers on wider Clement's Inn elevations
                if L >= 6.5:
                    for bi in range(n_rear):
                        uc = pad + (bi + 0.5) * pitch
                        if 0.8 <= uc <= L - 0.8:
                            _bronze_casement_window(
                                mesh, ox, oy, dx, dy, nx, ny,
                                uc - rw * 0.45, uc + rw * 0.45,
                                z_entab_top + 1.10, z_attic_top - 0.50,
                                d_wall=-attic_inset, recess=0.18,
                                reveal_m='stone_warm', frame_m='bronze', glass_m='pane', trim_m='trim',
                                mullions=1, transoms=1,
                            )
                            _mansard_dormer_at_offset(
                                mesh, ox, oy, dx, dy, nx, ny,
                                uc=uc,
                                z0=z_mansard_eave + 0.50,
                                d_front=-attic_inset - 0.25,
                                depth=1.50,
                                width=1.25,
                                height=1.95,
                                pediment=False,
                                glass_m='pane',
                            )

    # 5. Rooftop architectural features (calibrated to lidar_p95 = 48.19m)
    # Compute principal orientation from Aldwych chord (Edge 1/2)
    e2 = edges[2]
    main_ang = atan2(e2['dir'][1], e2['dir'][0])
    rc = roof_deck.representative_point()
    cx, cy = float(rc.x), float(rc.y)

    # 5a. Central rotunda skylight lantern (echoing Burnet's famous central spiral-stair rotunda)
    lantern_base = z_mansard_top
    mesh.cylinder('trim', cx, cy, lantern_base, 3.10, 3.10, 0.55, n=12)
    mesh.cylinder('skylight', cx, cy, lantern_base + 0.55, 2.85, 2.55, 0.75, n=12, top_m='skylight')
    mesh.cylinder('lead', cx, cy, lantern_base + 1.30, 2.58, 0.45, 0.60, n=12, top_m='lead')
    # Fine bronze lantern ribs
    for k in range(6):
        ang_k = main_ang + k * (3.14159265 / 3.0)
        rx = cx + 2.75 * cos(ang_k)
        ry = cy + 2.75 * sin(ang_k)
        mesh.block('bronze', rx, ry, lantern_base + 0.55, 0.10, 0.14, 0.78, ang_k)

    # 5b. Discreet louvered LSE rooftop plant screen tucked toward rear NE of roof deck
    plant_pt = (cx + 4.8, cy + 5.2)
    if roof_deck.buffer(-1.8).contains(sh.Point(plant_pt)):
        mesh.block('grey', plant_pt[0], plant_pt[1], z_mansard_top, 5.2, 3.2, 1.55, main_ang, top='lead')
        mesh.block('steel', plant_pt[0], plant_pt[1], z_mansard_top + 1.55, 5.35, 3.35, 0.12, main_ang)

    # 5c. Tall Edwardian Portland stone chimney stacks with terracotta pots along party-wall edges
    west_e = edges[12]
    east_e = edges[4]
    chimney_specs = [
        # Two stacks along West party wall (Edge 12)
        (0.28, west_e, 3),
        (0.68, west_e, 4),
        # Two stacks along East party wall (Edge 4)
        (0.32, east_e, 3),
        (0.72, east_e, 3),
    ]
    for frac, ce, n_pots in chimney_specs:
        px0, py0 = ce['p0']
        cdx, cdy = ce['dir']
        cnx, cny = ce['normal']
        cL = float(ce['length'])
        # Inset 3.1m inside party wall so stack sits cleanly on roof deck / upper mansard shoulder
        sx = px0 + (frac * cL) * cdx - 3.1 * cnx
        sy = py0 + (frac * cL) * cdy - 3.1 * cny
        if poly.buffer(-1.2).contains(sh.Point(sx, sy)):
            c_ang = atan2(cdy, cdx)
            mesh.chimney_stack(
                sx, sy, z_mansard_top - 0.65,
                l=2.15, w=0.92, h=2.05, ang=c_ang,
                body_m='stone', cap_m='trim', pot_m='terracotta', n_pots=n_pots,
            )

    return mesh.to_payload()
