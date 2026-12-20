"""Refined 3D architectural model of 145-148 Strand (Strand Conservation Area, London WC2R).

OSM ID: 148523754
Location: (51.511312, -0.118538), south side of the Strand sloping down toward Lancaster Place.
Style: Late-Victorian / Edwardian Neo-Classical commercial and residential Strand block
(unlisted terrace of merit adjacent to Hotel Strand Continental, 143-145 Strand).
Features a tripartite Portland stone Strand frontage with a projecting 3-bay central pavilion
flanked by 2-bay recessed wings, dark timber/bronze ground-floor shopfronts and recessed
entrance portal above a dark granite plinth, giant-order Portland stone pilasters, pedimented
piano nobile windows with iron Juliet balconies, dentilled main cornice, classical attic storey
with pierced stone balustrade and central triangular pediment, London stock brick rear elevation
stepping down 4.5m to a full lower-ground storey facing Lancaster Place, steep slate mansard
roof with lead-clad dormers, glazed central studio skylight lantern, and brick chimney stacks
with terracotta pots.
"""
from __future__ import annotations

from math import atan2, cos, hypot, sin
import shapely as sh
from shapely.geometry import Polygon

from refined_buildings.common import ArchMesh


def _is_strand_front(edge: dict) -> bool:
    """Return True for non-party-wall edges forming the main Strand north frontage."""
    if edge['is_party_wall']:
        return False
    return edge.get('nearest_street') == 'Strand' and edge.get('street_dist', 99.0) < 12.0


def _is_rear_south(edge: dict) -> bool:
    """Return True for exposed rear/courtyard edges sloping toward Lancaster Place."""
    if edge['is_party_wall']:
        return False
    return not _is_strand_front(edge)


def _add_rustication(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z0: float, z1: float,
    m: str = 'stone_warm', course_h: float = 0.46, proj: float = 0.055,
) -> None:
    """Horizontal channelled rustication bands on stone piers."""
    if u1 - u0 < 0.25 or z1 - z0 < 0.50:
        return
    z = z0 + 0.06
    while z + course_h * 0.70 < z1:
        mesh.box_local(m, ox, oy, dx, dy, nx, ny, u0, u1, -0.01, proj, z, z + course_h * 0.74)
        z += course_h


def _add_shopfront(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z_lo: float, z_hi: float,
    is_portal: bool = False,
    warm_lit: bool = True,
) -> None:
    """Build a deep 3D Strand commercial shopfront or recessed classical entrance portal."""
    w = u1 - u0
    h = z_hi - z_lo
    if w < 1.1 or h < 2.2:
        return
    um = 0.5 * (u0 + u1)
    recess = 0.40 if is_portal else 0.28
    ft = 0.12 if is_portal else 0.09
    frame_m = 'shopfront_dark' if not is_portal else 'timber_dark'
    glass_m = 'window_warm' if warm_lit else 'glass_clear'

    # Outer timber/bronze surround jambs & head
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, u0, u0 + ft, -recess, 0.05, z_lo, z_hi)
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, u1 - ft, u1, -recess, 0.05, z_lo, z_hi)
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, u0, u1, -recess, 0.05, z_hi - ft, z_hi)

    # Fascia signboard band with gold/bronze trim at top of shopfront
    fascia_h = min(0.62, h * 0.16)
    z_fascia_lo = z_hi - ft - fascia_h
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u0 + ft * 0.5, u1 - ft * 0.5, -0.04, 0.10, z_fascia_lo, z_hi - ft)
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, u0 + ft * 0.5, u1 - ft * 0.5, 0.08, 0.12, z_fascia_lo, z_fascia_lo + 0.05)
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, u0 + ft * 0.5, u1 - ft * 0.5, 0.08, 0.12, z_hi - ft - 0.05, z_hi - ft)
    # Projecting shopfront cornice cap
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, u0 - 0.08, u1 + 0.08, -0.02, 0.22, z_hi, z_hi + 0.14)

    # Stallriser or entrance threshold
    z_glass_lo = z_lo + (0.16 if is_portal else 0.68)
    if not is_portal:
        mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, u0 + ft, u1 - ft, -recess * 0.35, 0.06, z_lo, z_glass_lo)
        mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, u0 + ft, u1 - ft, -recess * 0.35, 0.08, z_glass_lo - 0.05, z_glass_lo + 0.02)
    else:
        # Stone threshold step & deep entrance reveals
        mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, u0, u1, -recess, 0.16, z_lo, z_lo + 0.16)

    # Recessed glazing plane
    gd = -recess + 0.05
    mesh.box_local(glass_m, ox, oy, dx, dy, nx, ny, u0 + ft, u1 - ft, gd - 0.03, gd, z_glass_lo, z_fascia_lo)

    # Transom bar & vertical mullions / double entrance doors
    z_transom = z_fascia_lo - 0.58
    mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, u0 + ft, u1 - ft, gd, gd + 0.07, z_transom - 0.035, z_transom + 0.035)
    if is_portal:
        # Double timber-and-bronze entrance doors with fanlight mullions
        mesh.box_local('timber_dark', ox, oy, dx, dy, nx, ny, u0 + ft, u1 - ft, gd, gd + 0.06, z_glass_lo, z_glass_lo + 0.85)
        mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, um - 0.04, um + 0.04, gd, gd + 0.08, z_glass_lo, z_fascia_lo)
        # Carved stone architrave & keystone above entrance portal
        mesh.box_local('trim', ox, oy, dx, dy, nx, ny, u0 - 0.14, u0 + 0.02, -0.02, 0.16, z_lo, z_hi + 0.14)
        mesh.box_local('trim', ox, oy, dx, dy, nx, ny, u1 - 0.02, u1 + 0.14, -0.02, 0.16, z_lo, z_hi + 0.14)
        mesh.box_local('trim', ox, oy, dx, dy, nx, ny, um - 0.18, um + 0.18, 0.0, 0.28, z_hi - 0.06, z_hi + 0.34)
    else:
        n_panes = max(2, int(round(w / 1.25)))
        for k in range(1, n_panes):
            uk = u0 + ft + (w - 2.0 * ft) * k / n_panes
            mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, uk - 0.03, uk + 0.03, gd, gd + 0.07, z_glass_lo, z_fascia_lo)


def _add_rear_sash_window(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z0: float, z1: float,
    glass_m: str = 'pane',
    recess: float = 0.20,
    lintel_m: str = 'brick_red',
    grille: bool = False,
) -> None:
    """Compact true-3D recessed sash window for London stock brick rear elevations."""
    w = u1 - u0
    h = z1 - z0
    if w < 0.45 or h < 0.55:
        return
    jt = min(0.075, w * 0.10)
    # Recessed reveal jambs
    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u0, u0 + jt, -recess, 0.02, z0, z1)
    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u1 - jt, u1, -recess, 0.02, z0, z1)
    # Recessed glass plane
    gd = -recess + 0.04
    mesh.box_local(glass_m, ox, oy, dx, dy, nx, ny, u0 + jt * 0.8, u1 - jt * 0.8, gd - 0.03, gd, z0, z1)
    # Sash meeting rail & central glazing bar
    um = 0.5 * (u0 + u1)
    zm = 0.5 * (z0 + z1)
    mesh.box_local('ivory', ox, oy, dx, dy, nx, ny, um - 0.024, um + 0.024, gd, gd + 0.05, z0, z1)
    mesh.box_local('ivory', ox, oy, dx, dy, nx, ny, u0 + jt, u1 - jt, gd, gd + 0.05, zm - 0.026, zm + 0.026)
    # Projecting Portland stone sill & gauged brick/stone lintel
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, u0 - 0.07, u1 + 0.07, -recess, 0.12, z0 - 0.13, z0 + 0.02)
    mesh.box_local(lintel_m, ox, oy, dx, dy, nx, ny, u0 - 0.06, u1 + 0.06, -recess, 0.06, z1, z1 + 0.24)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, um - 0.09, um + 0.09, 0.0, 0.10, z1 - 0.02, z1 + 0.28)
    if grille:
        mesh.box_local('iron', ox, oy, dx, dy, nx, ny, u0 + 0.04, u1 - 0.04, 0.03, 0.07, z0 + 0.35, z0 + 0.39)
        mesh.box_local('iron', ox, oy, dx, dy, nx, ny, u0 + 0.04, u1 - 0.04, 0.03, 0.07, z0 + 0.72, z0 + 0.76)


def _add_balustrade(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z0: float, h: float = 0.92,
    m: str = 'trim',
) -> None:
    """Classical pierced Portland stone balustrade with piers and coping rail."""
    length = u1 - u0
    if length < 1.0:
        return
    # Base plinth & top coping rail
    mesh.box_local(m, ox, oy, dx, dy, nx, ny, u0, u1, -0.30, 0.12, z0, z0 + 0.16)
    mesh.box_local(m, ox, oy, dx, dy, nx, ny, u0 - 0.04, u1 + 0.04, -0.32, 0.16, z0 + h - 0.15, z0 + h)
    # End solid piers
    pw = min(0.55, length * 0.15)
    mesh.box_local(m, ox, oy, dx, dy, nx, ny, u0, u0 + pw, -0.32, 0.15, z0, z0 + h + 0.06)
    mesh.box_local(m, ox, oy, dx, dy, nx, ny, u1 - pw, u1, -0.32, 0.15, z0, z0 + h + 0.06)
    # Balusters between piers
    inner_len = length - 2.0 * pw
    if inner_len > 0.5:
        n_bal = max(2, int(inner_len / 0.34))
        for k in range(n_bal):
            ub = (u0 + pw) + (k + 0.5) * inner_len / n_bal
            mesh.box_local(m, ox, oy, dx, dy, nx, ny, ub - 0.065, ub + 0.065, -0.22, 0.04, z0 + 0.16, z0 + h - 0.15)


def _add_central_pediment(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z_base: float,
    peak_h: float = 1.95, m: str = 'trim', tymp_m: str = 'stone_warm',
) -> None:
    """Stepped Neo-Classical triangular pediment crowning the central projecting Strand pavilion."""
    w = u1 - u0
    um = 0.5 * (u0 + u1)
    # Base architrave & stepped tympanum courses
    steps = 6
    for k in range(steps):
        t0 = k / steps
        t1 = (k + 1) / steps
        hw = (w * 0.48) * (1.0 - t0 * 0.88)
        zb = z_base + peak_h * t0
        zt = z_base + peak_h * t1
        # Recessed tympanum face
        mesh.box_local(tymp_m, ox, oy, dx, dy, nx, ny, um - hw, um + hw, -0.36, 0.06, zb, zt)
        # Raking cornice edge blocks
        mesh.box_local(m, ox, oy, dx, dy, nx, ny, um - hw - 0.16, um - hw + 0.14, -0.38, 0.24, zb, zt + 0.06)
        mesh.box_local(m, ox, oy, dx, dy, nx, ny, um + hw - 0.14, um + hw + 0.16, -0.38, 0.24, zb, zt + 0.06)
    # Apex acroterion plinth
    mesh.box_local(m, ox, oy, dx, dy, nx, ny, um - 0.32, um + 0.32, -0.38, 0.26, z_base + peak_h, z_base + peak_h + 0.32)
    # Circular medallion / oculus relief inside tympanum
    mesh.box_local(m, ox, oy, dx, dy, nx, ny, um - 0.42, um + 0.42, 0.04, 0.16, z_base + 0.35, z_base + 1.05)


def build_refined(spec: dict) -> list:
    """Build high-detail 3D mesh for 145-148 Strand (OSM 148523754)."""
    mesh = ArchMesh(spec['label'])

    poly_data = spec['polygons'][0]
    ext_pts = poly_data['exterior']
    poly = sh.orient_polygons(Polygon(ext_pts))
    edges = poly_data['edges']

    # Vertical datum anchored to ground & LiDAR (lidar_p50=36.44, p75=37.85, p95=38.22, max=38.98)
    z_base = spec['z_ground_min'] - 0.60   # 6.86m (cleanly grounded below SW Lancaster Place slope)
    z_strand = spec['z_ground_max']        # 12.01m (Strand pavement level)
    z_eave = 33.80                         # Top of 5th (attic) storey above Strand
    z_mansard_top = 37.55                  # Flat lead roof deck (matches lidar_p75 ~ 37.85)

    # Storey floor-to-floor levels above Strand (6 full storeys + 7th mansard attic)
    # Ground shopfront: 12.01 .. 16.40 (4.39m)
    # 1st (piano nobile): 16.40 .. 20.15 (3.75m)
    # 2nd: 20.15 .. 23.65 (3.50m)
    # 3rd: 23.65 .. 27.05 (3.40m)
    # 4th: 27.05 .. 30.35 (3.30m)
    # 5th (attic): 30.35 .. 33.80 (3.45m)
    upper_floors = [
        (16.40, 20.15, 0.62, 0.55, True),   # 1st floor: piano nobile (tallest)
        (20.15, 23.65, 0.68, 0.52, False),  # 2nd floor
        (23.65, 27.05, 0.68, 0.50, False),  # 3rd floor
        (27.05, 30.35, 0.66, 0.48, False),  # 4th floor
        (30.35, 33.80, 0.78, 0.62, False),  # 5th floor: attic storey above main cornice
    ]

    # 1. Main Structural Wall Shell (per-edge material: Portland stone on Strand, stock brick on rear/party)
    for edge in edges:
        p0, p1 = edge['p0'], edge['p1']
        if _is_strand_front(edge):
            wall_m = 'stone_warm'
        elif edge['is_party_wall']:
            wall_m = 'stock'
        else:
            wall_m = 'stock'
        mesh.quad(
            wall_m,
            (p0[0], p0[1], z_base),
            (p1[0], p1[1], z_base),
            (p1[0], p1[1], z_eave),
            (p0[0], p0[1], z_eave),
        )

    # Bottom cap so mesh is closed underneath
    mesh.cap_polygon('granite_dark', poly, z_base)

    # 2. Architectural Articulation on All Non-Party-Wall Edges
    for ei, edge in enumerate(edges):
        if edge['is_party_wall']:
            continue

        ox, oy = edge['p0']
        dx, dy = edge['dir']
        nx, ny = edge['normal']
        length = edge['length']
        zg0 = edge['z_ground_0']
        zg1 = edge['z_ground_1']
        zg_min = min(zg0, zg1)

        if _is_strand_front(edge):
            # --- STRAND MAIN FRONTAGE (Tripartite Portland Stone Neo-Classical) ---
            # Dark granite plinth anchored cleanly below pavement
            mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, -0.04, length + 0.04, -0.04, 0.09, z_base, z_strand + 0.58)

            # Classify Strand sub-facade:
            # Central projecting pavilion (len ~7.03m), East/West wings (~4.6-4.7m), Pavilion returns (~2.0-2.3m)
            is_central = length > 6.0
            is_wing = 3.5 <= length <= 6.0
            is_return = 1.6 <= length < 3.5

            # Ground Floor (z = 12.01 .. 16.40)
            if is_central:
                # Rusticated end piers + central entrance portal flanked by two commercial shopfronts
                pier_w = 0.62
                _add_rustication(mesh, ox, oy, dx, dy, nx, ny, 0.0, pier_w, z_strand + 0.58, 16.20)
                _add_rustication(mesh, ox, oy, dx, dy, nx, ny, length - pier_w, length, z_strand + 0.58, 16.20)
                # Divide inner span into Left Shop | Center Portal | Right Shop
                u_in0, u_in1 = pier_w + 0.05, length - pier_w - 0.05
                span = u_in1 - u_in0
                w_side = span * 0.31
                w_gap = 0.24
                _add_shopfront(mesh, ox, oy, dx, dy, nx, ny, u_in0, u_in0 + w_side, z_strand, 16.12, is_portal=False, warm_lit=True)
                _add_rustication(mesh, ox, oy, dx, dy, nx, ny, u_in0 + w_side, u_in0 + w_side + w_gap, z_strand + 0.58, 16.20)
                _add_shopfront(mesh, ox, oy, dx, dy, nx, ny, u_in0 + w_side + w_gap, u_in1 - w_side - w_gap, z_strand, 16.18, is_portal=True, warm_lit=True)
                _add_rustication(mesh, ox, oy, dx, dy, nx, ny, u_in1 - w_side - w_gap, u_in1 - w_side, z_strand + 0.58, 16.20)
                _add_shopfront(mesh, ox, oy, dx, dy, nx, ny, u_in1 - w_side, u_in1, z_strand, 16.12, is_portal=False, warm_lit=False)
            elif is_wing:
                # Flanking Strand shopfront (Pizza Express / Route Strand / Thai Square)
                pier_w = 0.56
                _add_rustication(mesh, ox, oy, dx, dy, nx, ny, 0.0, pier_w, z_strand + 0.58, 16.20)
                _add_rustication(mesh, ox, oy, dx, dy, nx, ny, length - pier_w, length, z_strand + 0.58, 16.20)
                _add_shopfront(mesh, ox, oy, dx, dy, nx, ny, pier_w + 0.04, length - pier_w - 0.04, z_strand, 16.12, is_portal=False, warm_lit=(ei == 7))
            elif is_return:
                # Rusticated stone side return of projecting pavilion
                _add_rustication(mesh, ox, oy, dx, dy, nx, ny, 0.05, length - 0.05, z_strand + 0.58, 16.20)

            # Ground-to-1st-floor entablature / string course
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, length, 16.24, m='trim', height=0.34, proj=0.26, steps=2)

            # Giant-Order Portland Stone Pilasters (1st through 4th floor: z = 16.58 .. 30.25)
            if is_central:
                for uc in (0.34, length * 0.35, length * 0.65, length - 0.34):
                    mesh.pilaster(ox, oy, dx, dy, nx, ny, uc, 16.58, 30.22, width=0.52, proj=0.18, m='trim', base_h=0.48, cap_h=0.45)
            elif is_wing:
                for uc in (0.32, length - 0.32):
                    mesh.pilaster(ox, oy, dx, dy, nx, ny, uc, 16.58, 30.22, width=0.48, proj=0.15, m='trim', base_h=0.44, cap_h=0.42)
            elif is_return:
                mesh.pilaster(ox, oy, dx, dy, nx, ny, 0.24, 16.58, 30.22, width=0.36, proj=0.12, m='trim', base_h=0.40, cap_h=0.38)
                mesh.pilaster(ox, oy, dx, dy, nx, ny, length - 0.24, 16.58, 30.22, width=0.36, proj=0.12, m='trim', base_h=0.40, cap_h=0.38)

            # Upper-Floor Recessed Windows (Floors 1 to 5)
            if is_central:
                # 3 rhythmic bays between the 4 giant pilasters
                bay_bounds = [
                    (0.76, length * 0.35 - 0.38),
                    (length * 0.35 + 0.38, length * 0.65 - 0.38),
                    (length * 0.65 + 0.38, length - 0.76),
                ]
            elif is_wing:
                # 2 rhythmic bays between corner pilasters
                mid = 0.5 * length
                bay_bounds = [
                    (0.68, mid - 0.22),
                    (mid + 0.22, length - 0.68),
                ]
            elif is_return:
                bay_bounds = [(0.52, length - 0.52)]
            else:
                bay_bounds = []

            for fi, (zf0, zf1, sill_off, head_off, is_pn) in enumerate(upper_floors):
                zw0 = zf0 + sill_off
                zw1 = zf1 - head_off
                for bi, (bu0, bu1) in enumerate(bay_bounds):
                    # Alternate warm interior glow on select bays for realism
                    warm = ((fi + bi + ei) % 5 == 0)
                    glass_m = 'window_warm' if warm else 'pane'
                    if is_pn:
                        ped = 'triangular' if (is_central and bi == 1) else 'cornice'
                        bal = is_central
                        ks = True
                        tr = 2
                    elif fi == 1:
                        ped = 'cornice' if is_central else None
                        bal = False
                        ks = True
                        tr = 1
                    elif fi == 4:
                        # Attic storey windows: crisp surrounds without heavy pediments
                        ped = None
                        bal = False
                        ks = False
                        tr = 1
                    else:
                        ped = None
                        bal = False
                        ks = is_central
                        tr = 1

                    mesh.recessed_window(
                        ox, oy, dx, dy, nx, ny,
                        bu0, bu1, zw0, zw1,
                        reveal_m='stone_warm',
                        frame_m='ivory',
                        glass_m=glass_m,
                        sill_m='trim',
                        lintel_m='trim',
                        recess=0.24 if is_central else 0.21,
                        mullions=1,
                        transoms=tr,
                        sill_proj=0.15 if is_pn else 0.12,
                        lintel_h=0.24 if is_pn else 0.19,
                        lintel_proj=0.11 if is_pn else 0.08,
                        keystone=ks,
                        pediment=ped,
                        balcony=bal,
                        iron_m='iron',
                    )

            # Intermediate belt string course above 3rd floor
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, length, 26.96, m='trim', height=0.26, proj=0.20, steps=2)

            # Grand Dentilled Main Cornice above 4th floor (z = 30.22)
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, length, 30.22, m='trim', height=0.52, proj=0.44, steps=3, dentils=(length > 3.0))

            # Upper Attic Coping Cornice (z = 33.72)
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, length, 33.72, m='trim', height=0.34, proj=0.30, steps=2)

            # Pierced Classical Stone Balustrade along Strand Parapet (z = 34.06 .. 34.98)
            if is_central:
                # Flanking balustrade sections + crowning triangular pediment in center
                _add_balustrade(mesh, ox, oy, dx, dy, nx, ny, 0.0, 1.35, 34.06, h=0.90)
                _add_balustrade(mesh, ox, oy, dx, dy, nx, ny, length - 1.35, length, 34.06, h=0.90)
                _add_central_pediment(mesh, ox, oy, dx, dy, nx, ny, 1.15, length - 1.15, 34.06, peak_h=1.95)
            elif length >= 1.8:
                _add_balustrade(mesh, ox, oy, dx, dy, nx, ny, 0.0, length, 34.06, h=0.90)

        elif _is_rear_south(edge):
            # --- SOUTH / REAR ELEVATION (London Stock Brick sloping toward Lancaster Place) ---
            # Dark granite plinth following sloped rear terrain + rusticated lower-ground base up to z_strand
            mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, -0.02, length + 0.02, -0.04, 0.08, z_base, zg_min + 0.90)
            mesh.box_local('stone_dark', ox, oy, dx, dy, nx, ny, -0.02, length + 0.02, -0.02, 0.05, zg_min + 0.90, z_strand)
            # Stone string course at Strand datum (separating lower-ground stone base from stock brick upper walls)
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, length, z_strand - 0.14, m='trim', height=0.22, proj=0.14, steps=2)

            if length < 1.5:
                # Short chamfer/step edges: clean string courses & eave cornice only
                mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, length, 30.22, m='trim', height=0.24, proj=0.16, steps=2)
                mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, length, 33.72, m='trim', height=0.28, proj=0.22, steps=2)
                continue

            # Determine rear window bays
            if length > 10.0:
                # Main 15.78m rear elevation: 6 balanced brick bays with projecting brick pilasters
                n_bays = 6
                margin = 0.85
                pitch = (length - 2.0 * margin) / n_bays
                bays = [(margin + k * pitch + 0.34, margin + (k + 1) * pitch - 0.34) for k in range(n_bays)]
                # Subtle brick pilaster strips dividing into 2-bay groups
                for up in (0.35, margin + 2 * pitch, margin + 4 * pitch, length - 0.35):
                    mesh.box_local('brick_dark', ox, oy, dx, dy, nx, ny, up - 0.22, up + 0.22, -0.02, 0.08, z_strand, 33.72)
            elif length >= 3.2:
                # SW projection (3.86m): 1 wide bay
                bays = [(1.10, length - 1.10)]
            else:
                # Splayed SE corner (1.88m): 1 narrow staircase window column
                bays = [(0.45, length - 0.45)]

            # Lower-Ground / Basement windows (z = 8.95 .. 11.25) where ground is below 8.5m
            if zg_min < 8.6:
                for bi, (bu0, bu1) in enumerate(bays):
                    if length > 10.0 and bi == 2:
                        # Recessed rear service / delivery doorway
                        mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, bu0, bu1, -0.30, 0.04, zg_min, 11.35)
                        mesh.box_local('trim', ox, oy, dx, dy, nx, ny, bu0 - 0.10, bu1 + 0.10, -0.02, 0.12, 11.35, 11.62)
                    else:
                        _add_rear_sash_window(mesh, ox, oy, dx, dy, nx, ny, bu0, bu1, 9.05, 11.15, glass_m='pane', lintel_m='trim', grille=True)

            # Ground (Strand-level) + 5 Upper Storeys on rear brick elevation
            rear_floors = [
                (12.01, 16.40, 0.85, 0.65),
                (16.40, 20.15, 0.72, 0.58),
                (20.15, 23.65, 0.72, 0.55),
                (23.65, 27.05, 0.70, 0.55),
                (27.05, 30.35, 0.70, 0.52),
                (30.35, 33.80, 0.80, 0.65),
            ]
            for fi, (zf0, zf1, s_off, h_off) in enumerate(rear_floors):
                zw0, zw1 = zf0 + s_off, zf1 - h_off
                for bi, (bu0, bu1) in enumerate(bays):
                    warm = ((fi * 3 + bi) % 7 == 0)
                    _add_rear_sash_window(
                        mesh, ox, oy, dx, dy, nx, ny,
                        bu0, bu1, zw0, zw1,
                        glass_m='window_warm' if warm else 'pane',
                        lintel_m='brick_red' if fi < 5 else 'trim',
                    )

            # Brick/stone string courses & rear eave cornice
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, length, 16.24, m='trim', height=0.22, proj=0.14, steps=2)
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, length, 30.22, m='trim', height=0.28, proj=0.20, steps=2)
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, length, 33.72, m='trim', height=0.34, proj=0.28, steps=2)

    # 3. Steep Slate Mansard Roof (7th Storey Attic: z = 34.00 .. 37.55)
    inner_roof = mesh.mansard_roof(
        poly,
        z_eave=34.00,
        z_top=z_mansard_top,
        inset=1.75,
        slope_m='slate_dark',
        cap_m='lead',
        parapet_m='trim',
        parapet_h=0.52,
    )

    # 4. Lead-Clad Dormer Windows Along Mansard Slopes (Strand & Rear South — NEVER on Party Walls!)
    for ei, edge in enumerate(edges):
        if edge['is_party_wall']:
            continue
        ox, oy = edge['p0']
        dx, dy = edge['dir']
        nx, ny = edge['normal']
        length = edge['length']

        # Inset dormer start slightly inward along the mansard slope (-nx, -ny)
        inset_d = 0.72
        dox = ox - nx * inset_d
        doy = oy - ny * inset_d

        if _is_strand_front(edge):
            if length > 6.0:
                # 3 dormers on central pavilion slope
                for uc in (1.55, length * 0.50, length - 1.55):
                    mesh.dormer_window(dox, doy, dx, dy, nx, ny, uc, 34.65, width=1.25, height=1.85, depth=1.25, cheek_m='lead', frame_m='ivory', glass_m='pane', roof_m='lead')
            elif length >= 4.0:
                # 2 dormers on each flanking Strand wing
                for uc in (1.35, length - 1.35):
                    mesh.dormer_window(dox, doy, dx, dy, nx, ny, uc, 34.65, width=1.18, height=1.80, depth=1.20, cheek_m='lead', frame_m='ivory', glass_m='pane', roof_m='lead')
        elif _is_rear_south(edge):
            if length > 10.0:
                # 5 dormers across rear south mansard slope
                for k in range(5):
                    uc = 2.0 + k * (length - 4.0) / 4.0
                    mesh.dormer_window(dox, doy, dx, dy, nx, ny, uc, 34.65, width=1.20, height=1.75, depth=1.20, cheek_m='lead', frame_m='ivory', glass_m='pane', roof_m='lead')
            elif length >= 3.4:
                mesh.dormer_window(dox, doy, dx, dy, nx, ny, length * 0.5, 34.65, width=1.15, height=1.70, depth=1.15, cheek_m='lead', frame_m='ivory', glass_m='pane', roof_m='lead')

    # 5. Detailed Roofscape: Glazed Studio Skylight Lantern, Lift/Plant Housing & Brick Chimney Stacks
    # Compute principal alignment angle from main rear edge (Edge 4) / Strand frontage
    cx, cy = inner_roof.centroid.x, inner_roof.centroid.y
    roof_ang = atan2(-0.086, -0.9963) + 3.141592653589793  # aligned roughly with Strand E-W axis

    # Central pitched/stepped glazed studio skylight lantern (historic Strand photographic studio roof feature)
    mesh.block('lead', cx, cy + 1.5, z_mansard_top, 5.4, 3.2, 0.35, roof_ang, top='lead')
    mesh.block('skylight', cx, cy + 1.5, z_mansard_top + 0.35, 5.0, 2.8, 0.42, roof_ang, top='skylight')
    mesh.block('lead', cx, cy + 1.5, z_mansard_top + 0.77, 5.1, 0.22, 0.14, roof_ang, top='lead')
    for u_bar in (-2.0, -1.0, 0.0, 1.0, 2.0):
        bx = cx + u_bar * cos(roof_ang)
        by = (cy + 1.5) + u_bar * sin(roof_ang)
        mesh.block('lead', bx, by, z_mansard_top + 0.36, 0.10, 2.86, 0.44, roof_ang)

    # Compact rooftop lift overrun & plant enclosure set back on south side of flat roof
    mesh.block('stone_dark', cx + 2.8, cy - 4.2, z_mansard_top, 3.6, 2.6, 1.05, roof_ang, top='lead')
    mesh.block('zinc', cx - 2.6, cy - 4.5, z_mansard_top, 2.4, 1.8, 0.75, roof_ang, top='zinc')

    # Three authentic London brick chimney stacks with stone cornices & terracotta pots along party-wall edges
    # Placed safely inside the footprint (matching lidar_p95=38.22 / z_current_max=38.98)
    chimney_specs = [
        (-121.6, 129.5, 2.2, 0.90, 1.15, 4),  # East party-wall front stack
        (-120.8, 118.2, 2.0, 0.85, 1.05, 3),  # East party-wall rear stack
        (-135.2, 128.5, 2.2, 0.90, 1.15, 4),  # West party-wall front stack
        (-137.8, 116.5, 1.9, 0.85, 1.05, 3),  # West party-wall rear stack
    ]
    for ch_x, ch_y, ch_l, ch_w, ch_h, n_pots in chimney_specs:
        mesh.chimney_stack(
            ch_x, ch_y, z_mansard_top - 0.10,
            l=ch_l, w=ch_w, h=ch_h,
            ang=roof_ang + 1.5707963267948966,
            body_m='brick', cap_m='trim', pot_m='terracotta', n_pots=n_pots,
        )

    return mesh.to_payload()
