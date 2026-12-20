"""Refined 3D architectural model for Building #17 (OSM ID: 98485737).

Real building: 200 Strand (Yorkshire House, formerly Huddersfield House, 1958-59 by
W. Braxton Sinclair FRIBA) together with Essex Hall (1-6 Essex Street, reconstructed
1959) and the 199-203 Strand / 1 Milford Lane / Little Essex Street island block,
City of Westminster, London WC2R 1DJ / WC2R 1DP / WC2R 3HY.

Architectural character:
- Post-war Neo-Georgian / Neo-Classical commercial & legal chambers island block
  directly opposite the Royal Courts of Justice and St Clement Danes.
- Grounded on a dark granite plinth that steps cleanly with the 2.36 m street slope
  from the Strand / upper Milford Lane (z ~ 10.65-11.00 m) down toward Essex Street
  and Little Essex Street (z ~ 8.64-9.54 m), with basement lightwell iron railings
  along the lower southern and eastern frontages.
- Rusticated Portland stone ground-floor banking hall, dark bronze shopfronts,
  grand 200 Strand entrance portico with paired pilasters and Huddersfield coat-of-arms
  crest, formal Essex Hall entrance on Essex Street, and dark-timber tavern frontage
  at 1 Milford Lane.
- Portland stone first-floor piano nobile with pediments and wrought-iron Juliet
  balconies on the Strand frontage; full-height Portland stone chamfered corner
  pavilions with heraldic crests at Strand/Essex Street and Strand/Milford Lane.
- Warm red-brown brickwork on the 2nd and 3rd storeys framed by Portland stone
  corner quoins, bay pilasters, and recessed multi-pane sash windows with stone
  sills, flat-arch lintels, and keystones.
- Portland stone 4th-floor attic frieze crowned by a stepped dentil main cornice,
  balustraded stone parapet, dark-slate mansard 5th floor with lead-cheeked classical
  dormers, central glazed roof lantern, setback rooftop lift/plant pavilion, and
  brick chimney stacks with terracotta pots.
"""
from __future__ import annotations

from math import atan2
import shapely as sh

from refined_buildings.common import ArchMesh


def _wall_with_opening(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    bu0: float, bu1: float, wu0: float, wu1: float,
    z_lo: float, z_hi: float, wz0: float, wz1: float,
    wall_m: str,
    d_back: float = -0.25,
    d_front: float = 0.0,
) -> None:
    """Build true masonry piers and spandrels framing a recessed window opening."""
    # Bottom spandrel below window sill
    if wz0 > z_lo + 0.01:
        mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny, bu0, bu1, d_back, d_front, z_lo, wz0)
    # Top spandrel above window head
    if z_hi > wz1 + 0.01:
        mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny, bu0, bu1, d_back, d_front, wz1, z_hi)
    # Left pier
    if wu0 > bu0 + 0.01:
        mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny, bu0, wu0, d_back, d_front, wz0, wz1)
    # Right pier
    if bu1 > wu1 + 0.01:
        mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny, wu1, bu1, d_back, d_front, wz0, wz1)


def _heraldic_crest(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    uc: float, zc: float,
    width: float = 0.92,
    height: float = 0.86,
) -> None:
    """Carved Portland stone & gilt heraldic cartouche (Huddersfield ram's-head arms)."""
    hw = width * 0.5
    hh = height * 0.5
    # Moulded stone backing tablet
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, uc - hw, uc + hw, 0.0, 0.14, zc - hh, zc + hh)
    # Warm carved shield escutcheon
    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, uc - hw * 0.68, uc + hw * 0.68, 0.12, 0.21, zc - hh * 0.62, zc + hh * 0.45)
    # Gilt crest & ram's-head emblem highlight at top
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, uc - hw * 0.36, uc + hw * 0.36, 0.15, 0.24, zc + hh * 0.42, zc + hh * 0.82)
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, uc - hw * 0.44, uc + hw * 0.44, 0.19, 0.23, zc - hh * 0.18, zc + hh * 0.12)


def _corner_quoins(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u_start: float, u_end: float, z0: float, z1: float,
    m: str = 'trim',
    course_h: float = 0.78,
) -> None:
    """Alternating long-and-short Portland stone rusticated quoins on brick storeys."""
    w = u_end - u_start
    if w < 0.25 or z1 <= z0 + 0.3:
        return
    z = z0
    idx = 0
    while z < z1 - 0.12:
        zt = min(z1, z + course_h - 0.05)
        if idx % 2 == 0:
            mesh.box_local(m, ox, oy, dx, dy, nx, ny, u_start, u_end, -0.02, 0.07, z, zt)
        else:
            # Slightly narrower alternating quoin block
            inset = w * 0.22
            mesh.box_local(m, ox, oy, dx, dy, nx, ny, u_start + inset * 0.5, u_end - inset * 0.5, -0.02, 0.055, z, zt)
        z += course_h
        idx += 1


def _entrance_portico(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z_sill: float, z_top: float,
    grand: bool = True,
    with_crest: bool = False,
) -> None:
    """Neo-Classical Portland stone entrance portal with bronze doors and pediment."""
    w = u1 - u0
    uc = 0.5 * (u0 + u1)
    proj = 0.34 if grand else 0.24
    pw = 0.42 if grand else 0.32

    # Stone threshold steps
    mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, u0 - 0.12, u1 + 0.12, -0.10, proj + 0.22, z_sill - 0.35, z_sill)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, u0 - 0.04, u1 + 0.04, -0.10, proj + 0.08, z_sill, z_sill + 0.14)

    # Recessed doorway surround & bronze double doors with glazed fanlight
    dw = min(w - 2.0 * pw - 0.16, 2.30 if grand else 1.80)
    du0, du1 = uc - dw * 0.5, uc + dw * 0.5
    door_h = min(z_top - z_sill - 0.95, 2.75)
    z_door_lo = z_sill + 0.14
    z_door_hi = z_door_lo + door_h
    z_fan_hi = min(z_top - 0.48, z_door_hi + 0.65)

    # Flanking masonry jambs & lintel filling the bay
    _wall_with_opening(mesh, ox, oy, dx, dy, nx, ny, u0, u1, du0, du1, z_sill, z_top, z_door_lo, z_fan_hi, 'stone')
    # Deep doorway reveal
    mesh.box_local('stone_dark', ox, oy, dx, dy, nx, ny, du0, du0 + 0.10, -0.34, 0.02, z_door_lo, z_fan_hi)
    mesh.box_local('stone_dark', ox, oy, dx, dy, nx, ny, du1 - 0.10, du1, -0.34, 0.02, z_door_lo, z_fan_hi)
    # Bronze doors + central stile + transom + fanlight glazing
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, du0 + 0.08, du1 - 0.08, -0.34, -0.26, z_door_lo, z_door_hi)
    mesh.box_local('glass_clear', ox, oy, dx, dy, nx, ny, du0 + 0.22, uc - 0.07, -0.28, -0.22, z_door_lo + 0.45, z_door_hi - 0.18)
    mesh.box_local('glass_clear', ox, oy, dx, dy, nx, ny, uc + 0.07, du1 - 0.22, -0.28, -0.22, z_door_lo + 0.45, z_door_hi - 0.18)
    mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, uc - 0.045, uc + 0.045, -0.26, -0.19, z_door_lo, z_door_hi)
    mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, du0 + 0.08, du1 - 0.08, -0.26, -0.18, z_door_hi - 0.06, z_door_hi + 0.08)
    # Glazed overdoor fanlight
    mesh.box_local('window_warm', ox, oy, dx, dy, nx, ny, du0 + 0.12, du1 - 0.12, -0.30, -0.23, z_door_hi + 0.08, z_fan_hi - 0.08)
    mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, uc - 0.03, uc + 0.03, -0.24, -0.19, z_door_hi + 0.08, z_fan_hi - 0.08)

    # Flanking classical pilasters
    mesh.pilaster(ox, oy, dx, dy, nx, ny, du0 - pw * 0.55, z_sill, z_top - 0.30, width=pw, proj=proj, m='trim', base_h=0.45, cap_h=0.36)
    mesh.pilaster(ox, oy, dx, dy, nx, ny, du1 + pw * 0.55, z_sill, z_top - 0.30, width=pw, proj=proj, m='trim', base_h=0.45, cap_h=0.36)

    # Projecting entablature & triangular pediment over portico
    ent_u0 = du0 - pw - 0.14
    ent_u1 = du1 + pw + 0.14
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, ent_u0, ent_u1, -0.02, proj + 0.12, z_top - 0.34, z_top - 0.06)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, ent_u0 - 0.08, ent_u1 + 0.08, -0.02, proj + 0.22, z_top - 0.06, z_top + 0.12)
    ped_w = ent_u1 - ent_u0
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, ent_u0 + ped_w * 0.14, ent_u1 - ped_w * 0.14, 0.0, proj + 0.16, z_top + 0.12, z_top + 0.34)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, uc - ped_w * 0.18, uc + ped_w * 0.18, 0.0, proj + 0.16, z_top + 0.34, z_top + 0.52)

    if with_crest:
        _heraldic_crest(mesh, ox, oy, dx, dy, nx, ny, uc, z_top + 0.22, width=0.88, height=0.78)


def _shopfront_bay(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    bu0: float, bu1: float, z_lo: float, z_hi: float,
    frame_m: str = 'shopfront_dark',
    accent_m: str = 'bronze',
    glass_m: str = 'glass_clear',
) -> None:
    """Classical ground-floor banking-hall / shopfront / tavern bay with rusticated piers."""
    w = bu1 - bu0
    pad = min(0.34, w * 0.12)
    wu0, wu1 = bu0 + pad, bu1 - pad
    z_stall = z_lo + 0.62
    z_head = z_hi - 0.42
    _wall_with_opening(mesh, ox, oy, dx, dy, nx, ny, bu0, bu1, wu0, wu1, z_lo, z_hi, z_stall, z_head, 'stone')
    # Stallriser panel in dark granite / timber
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, wu0 - 0.03, wu1 + 0.03, -0.18, 0.05, z_lo, z_stall)
    # Recessed display glazing
    mesh.box_local(glass_m, ox, oy, dx, dy, nx, ny, wu0 + 0.08, wu1 - 0.08, -0.22, -0.16, z_stall + 0.06, z_head - 0.08)
    # Shopfront surround & mullions
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, wu0, wu0 + 0.10, -0.20, 0.04, z_stall, z_head)
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, wu1 - 0.10, wu1, -0.20, 0.04, z_stall, z_head)
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, wu0, wu1, -0.20, 0.04, z_stall, z_stall + 0.09)
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, wu0, wu1, -0.20, 0.06, z_head - 0.14, z_head + 0.18)
    # Vertical bronze/timber mullions & upper transom
    n_div = 2 if (wu1 - wu0) > 2.2 else 1
    for i in range(1, n_div + 1):
        um = wu0 + (wu1 - wu0) * i / (n_div + 1)
        mesh.box_local(accent_m, ox, oy, dx, dy, nx, ny, um - 0.03, um + 0.03, -0.17, -0.09, z_stall + 0.06, z_head - 0.10)
    z_tr = z_stall + (z_head - z_stall) * 0.76
    mesh.box_local(accent_m, ox, oy, dx, dy, nx, ny, wu0 + 0.08, wu1 - 0.08, -0.17, -0.09, z_tr - 0.03, z_tr + 0.03)
    # Fascia cornice molding
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, bu0 + 0.05, bu1 - 0.05, -0.02, 0.12, z_head + 0.16, z_head + 0.30)


def _lightwell_railing(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z_ground: float,
) -> None:
    """Traditional London cast-iron basement lightwell railing along sloped streets."""
    w = u1 - u0
    if w < 0.8:
        return
    z_kerb = z_ground + 0.18
    z_top = z_kerb + 0.92
    # Low Portland stone kerb
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, u0, u1, 0.02, 0.24, z_ground - 0.15, z_kerb)
    # Top and bottom iron rails
    mesh.box_local('iron', ox, oy, dx, dy, nx, ny, u0, u1, 0.16, 0.22, z_top - 0.05, z_top)
    mesh.box_local('iron', ox, oy, dx, dy, nx, ny, u0, u1, 0.16, 0.22, z_kerb + 0.06, z_kerb + 0.10)
    # Vertical balusters (kept clean and proportional)
    nb = max(3, min(5, int(w / 0.62)))
    for k in range(nb + 1):
        ub = u0 + w * k / nb
        t = 0.022 if k in (0, nb) else 0.014
        mesh.box_local('iron', ox, oy, dx, dy, nx, ny, ub - t, ub + t, 0.17, 0.21, z_kerb, z_top)


def build_refined(spec: dict) -> list:
    mesh = ArchMesh(spec['label'])

    poly_data = spec['polygons'][0]
    poly = sh.orient_polygons(sh.Polygon(poly_data['exterior'], poly_data.get('interiors', [])))
    edges = poly_data['edges']

    # Vertical datum anchored to ground slope and LiDAR (p50=25.27, p75=27.90, p95=30.77, z_current_max=29.09)
    z_g_min = float(spec['z_ground_min'])   # 8.64
    z_base = z_g_min - 0.60                 # 8.04 (solid underground grounding)

    z_gf_lo = 10.80                         # Ground-floor datum (above Strand 10.65)
    z_gf_hi = 14.80                         # Top of Portland stone ground floor (4.0m)
    z_belt1_hi = 15.14                      # Podium belt course top

    z_f1_lo = z_belt1_hi                    # 1st floor (Portland stone piano nobile)
    z_f1_hi = 18.14                         # 3.0m
    z_belt2_hi = 18.40                      # String course dividing stone base from brick shaft

    z_f2_lo = z_belt2_hi                    # 2nd floor (red-brown brick + stone dressings)
    z_f2_hi = 21.10                         # 2.7m
    z_f3_lo = z_f2_hi                       # 3rd floor (red-brown brick + stone dressings)
    z_f3_hi = 23.70                         # 2.6m

    z_f4_lo = z_f3_hi                       # 4th floor (Portland stone attic frieze)
    z_f4_hi = 26.00                         # 2.3m -> main cornice at z = 26.00
    z_eave = 26.48                          # Top of stepped dentil cornice
    z_mansard_top = 29.10                   # Mansard flat roof (matches z_current_max=29.09)

    # 1. Recessed structural core so all recessed windows sit inside genuine 3D masonry openings
    core_poly = poly.buffer(-0.24, join_style=2)
    if core_poly.is_empty or core_poly.geom_type != 'Polygon':
        core_poly = poly
    mesh.extrude_polygon_walls('granite_dark', poly, z_base, z_gf_lo)
    mesh.extrude_polygon_walls('stone_dark', core_poly, z_gf_lo, z_eave)

    # 2. Dress every exposed street facade edge (all 13 edges are exposed island frontages)
    for ei, edge in enumerate(edges):
        if edge.get('is_party_wall'):
            continue

        ox, oy = float(edge['p0'][0]), float(edge['p0'][1])
        dx, dy = float(edge['dir'][0]), float(edge['dir'][1])
        nx, ny = float(edge['normal'][0]), float(edge['normal'][1])
        L = float(edge['length'])
        zg0 = float(edge['z_ground_0'])
        zg1 = float(edge['z_ground_1'])
        street = str(edge.get('nearest_street', ''))

        is_chamfer = (ei in (9, 12))
        is_court_return = (ei in (3, 5))
        is_strand = (ei in (10, 11))
        is_essex = (ei in (7, 8))
        is_milford = (ei in (0, 1))
        is_little_essex = (ei in (2, 4, 6))

        # Edge-specific bay counts matched to classical 1950s Strand proportions (~3.6-4.2m pitch)
        if is_chamfer or is_court_return:
            n_bays = 1
            end_margin = 0.28
        elif L > 35.0:
            n_bays = 8
            end_margin = 0.90
        elif L > 25.0:
            n_bays = 6
            end_margin = 0.85
        elif L > 16.0:
            n_bays = 4
            end_margin = 0.80
        elif L > 14.0:
            n_bays = 4 if is_strand else 3
            end_margin = 0.75
        elif L > 12.5:
            n_bays = 3
            end_margin = 0.75
        elif L > 9.5:
            n_bays = 2
            end_margin = 0.70
        else:
            n_bays = 2
            end_margin = 0.60

        usable = max(0.8, L - 2.0 * end_margin)
        pitch = usable / n_bays

        # Fill end-margin corner strips from ground floor to eave
        mid_wall_m = 'stone' if is_chamfer else 'brick_red'
        for u_a, u_b in ((0.0, end_margin), (L - end_margin, L)):
            mesh.box_local('stone', ox, oy, dx, dy, nx, ny, u_a, u_b, -0.25, 0.0, z_gf_lo, z_f1_hi)
            mesh.box_local(mid_wall_m, ox, oy, dx, dy, nx, ny, u_a, u_b, -0.25, 0.0, z_f2_lo, z_f3_hi)
            mesh.box_local('stone', ox, oy, dx, dy, nx, ny, u_a, u_b, -0.25, 0.0, z_f4_lo, z_f4_hi)
            if not is_chamfer and not is_court_return:
                _corner_quoins(mesh, ox, oy, dx, dy, nx, ny, u_a, u_b, z_f2_lo + 0.06, z_f3_hi - 0.06, m='trim')

        # Projecting granite plinth cap & sloped lower-ground articulation
        for bi in range(n_bays):
            bu0 = end_margin + bi * pitch
            bu1 = bu0 + pitch
            buc = 0.5 * (bu0 + bu1)
            t = buc / max(L, 1e-4)
            zg_local = zg0 + (zg1 - zg0) * t
            plinth_top = max(z_g_min + 0.45, min(z_gf_lo, zg_local + 0.42))

            mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, bu0 - 0.03, bu1 + 0.03, -0.02, 0.14, z_base, plinth_top)

            # On sloped lower streets (Essex St south, Milford Ln south, Little Essex St),
            # articulate the exposed lower-ground basement zone with stone band & lightwell railings
            exposed_lg = z_gf_lo - plinth_top
            if exposed_lg > 0.70 and not is_court_return:
                mesh.box_local('stone', ox, oy, dx, dy, nx, ny, bu0, bu1, -0.02, 0.08, plinth_top, z_gf_lo)
                if exposed_lg > 1.05 and (is_essex or is_milford or is_little_essex):
                    bw = min(1.35, pitch * 0.48)
                    mesh.box_local('stone_dark', ox, oy, dx, dy, nx, ny, buc - bw * 0.5, buc + bw * 0.5, -0.10, 0.09, plinth_top + 0.12, z_gf_lo - 0.18)
                    mesh.box_local('pane', ox, oy, dx, dy, nx, ny, buc - bw * 0.42, buc + bw * 0.42, -0.05, 0.10, plinth_top + 0.18, z_gf_lo - 0.24)
                    _lightwell_railing(mesh, ox, oy, dx, dy, nx, ny, bu0 + 0.12, bu1 - 0.12, zg_local)

        # Horizontal Portland stone mouldings & cornices along the full edge
        mesh.box_local('trim', ox, oy, dx, dy, nx, ny, -0.04, L + 0.04, -0.25, 0.16, z_gf_lo - 0.16, z_gf_lo + 0.04)
        mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_gf_hi, m='trim', height=z_belt1_hi - z_gf_hi, proj=0.26, steps=2, dentils=False)
        mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_f1_hi, m='trim', height=z_belt2_hi - z_f1_hi, proj=0.20, steps=2, dentils=False)
        mesh.box_local('trim', ox, oy, dx, dy, nx, ny, -0.03, L + 0.03, -0.02, 0.16, z_f3_hi - 0.08, z_f3_hi + 0.12)

        # Grand stepped classical main cornice (with dentils on principal Strand & chamfered corner edges)
        use_dentils = (is_strand or is_chamfer)
        mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_f4_hi, m='trim', height=z_eave - z_f4_hi, proj=0.40 if not is_court_return else 0.26, steps=3, dentils=use_dentils)

        # Full-height classical Portland stone pilasters dividing principal bays on Strand & Essex Street
        if is_strand or is_essex:
            for bi in range(n_bays + 1):
                up = end_margin + bi * pitch
                # Accentuate rhythm on Strand (every bay) and Essex St (every 2 bays + ends)
                if is_strand or bi in (0, n_bays) or (bi % 2 == 0):
                    mesh.pilaster(ox, oy, dx, dy, nx, ny, up, z_gf_lo, z_gf_hi, width=0.46, proj=0.14, m='trim', base_h=0.35, cap_h=0.28)
                    if is_strand or bi in (0, n_bays):
                        mesh.pilaster(ox, oy, dx, dy, nx, ny, up, z_f1_lo, z_f4_hi, width=0.42, proj=0.12, m='trim', base_h=0.32, cap_h=0.34)

        # Ground-floor & upper-floor bay articulation
        for bi in range(n_bays):
            bu0 = end_margin + bi * pitch
            bu1 = bu0 + pitch
            buc = 0.5 * (bu0 + bu1)
            win_w = min(1.72, pitch * 0.56) if not is_court_return else min(1.15, pitch * 0.52)
            wu0, wu1 = buc - win_w * 0.5, buc + win_w * 0.5

            # --- GROUND FLOOR (z_gf_lo .. z_gf_hi) ---
            if ei == 10 and bi == 1:
                # Principal 200 Strand / Yorkshire House Neo-Classical Entrance Portico
                _entrance_portico(mesh, ox, oy, dx, dy, nx, ny, bu0, bu1, z_gf_lo, z_gf_hi, grand=True, with_crest=True)
            elif ei == 7 and bi == 4:
                # Formal Essex Hall (1-6 Essex Street) Entrance Portico
                _entrance_portico(mesh, ox, oy, dx, dy, nx, ny, bu0, bu1, z_gf_lo, z_gf_hi, grand=True, with_crest=False)
            elif ei == 4 and bi == 1:
                # Little Essex Street rear chambers entrance
                _entrance_portico(mesh, ox, oy, dx, dy, nx, ny, bu0, bu1, z_gf_lo, z_gf_hi, grand=False, with_crest=False)
            elif is_strand or ei == 8:
                # Grand Strand / upper Essex St bronze-framed banking hall & shopfronts
                g_m = 'window_warm' if (bi % 2 == 0) else 'glass_clear'
                _shopfront_bay(mesh, ox, oy, dx, dy, nx, ny, bu0, bu1, z_gf_lo, z_gf_hi, frame_m='shopfront_dark', accent_m='bronze', glass_m=g_m)
            elif ei == 1 and bi in (3, 4):
                # 1 Milford Lane / Temple Bar dark-timber tavern frontage
                _shopfront_bay(mesh, ox, oy, dx, dy, nx, ny, bu0, bu1, z_gf_lo, z_gf_hi, frame_m='timber_dark', accent_m='bronze', glass_m='window_warm')
            elif is_chamfer:
                # Chamfered corner bronze & stone showcase portal
                _shopfront_bay(mesh, ox, oy, dx, dy, nx, ny, bu0, bu1, z_gf_lo, z_gf_hi, frame_m='shopfront_dark', accent_m='bronze', glass_m='window_warm')
            else:
                # Rusticated Portland stone legal chambers ground-floor tall sash window
                gw0, gw1 = z_gf_lo + 0.72, z_gf_hi - 0.56
                _wall_with_opening(mesh, ox, oy, dx, dy, nx, ny, bu0, bu1, wu0, wu1, z_gf_lo, z_gf_hi, gw0, gw1, 'stone')
                mesh.recessed_window(
                    ox, oy, dx, dy, nx, ny, wu0, wu1, gw0, gw1,
                    reveal_m='trim', frame_m='ivory', glass_m='window_warm' if (bi % 3 == 0) else 'pane',
                    sill_m='trim', lintel_m='trim', recess=0.22,
                    mullions=1, transoms=1, sill_proj=0.14, lintel_h=0.24, lintel_proj=0.10, keystone=True,
                )

            # --- 1ST FLOOR: Portland Stone Piano Nobile (z_f1_lo .. z_f1_hi) ---
            f1_w0, f1_w1 = z_f1_lo + 0.42, z_f1_hi - 0.52
            _wall_with_opening(mesh, ox, oy, dx, dy, nx, ny, bu0, bu1, wu0, wu1, z_f1_lo, z_f1_hi, f1_w0, f1_w1, 'stone')
            ped_1 = None
            if is_strand:
                ped_1 = 'triangular' if (bi % 2 == 1) else 'cornice'
            elif is_chamfer:
                ped_1 = 'triangular'
            elif is_essex and bi % 2 == 0:
                ped_1 = 'cornice'
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny, wu0, wu1, f1_w0, f1_w1,
                reveal_m='trim', frame_m='ivory', glass_m='pane',
                sill_m='trim', lintel_m='trim', recess=0.22,
                mullions=1, transoms=1, sill_proj=0.14, lintel_h=0.22, lintel_proj=0.10,
                keystone=(not ped_1), pediment=ped_1,
                balcony=((is_strand and bi % 2 == 1) or is_chamfer), iron_m='iron',
            )
            # Iconic Huddersfield ram's-head coat of arms on chamfered Strand corners
            if is_chamfer:
                _heraldic_crest(mesh, ox, oy, dx, dy, nx, ny, buc, z_f1_hi + 0.08, width=0.86, height=0.78)

            # --- 2ND FLOOR: Warm Red-Brown Brick with Stone Keystones (z_f2_lo .. z_f2_hi) ---
            f2_w0, f2_w1 = z_f2_lo + 0.44, z_f2_hi - 0.46
            _wall_with_opening(mesh, ox, oy, dx, dy, nx, ny, bu0, bu1, wu0, wu1, z_f2_lo, z_f2_hi, f2_w0, f2_w1, mid_wall_m)
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny, wu0, wu1, f2_w0, f2_w1,
                reveal_m='trim', frame_m='ivory', glass_m='pane',
                sill_m='trim', lintel_m='trim', recess=0.22,
                mullions=1, transoms=(1 if (is_strand or is_essex or is_chamfer) else 0),
                sill_proj=0.13, lintel_h=0.20, lintel_proj=0.08,
                keystone=(is_strand or is_essex or is_chamfer),
            )

            # --- 3RD FLOOR: Warm Red-Brown Brick Shaft (z_f3_lo .. z_f3_hi) ---
            f3_w0, f3_w1 = z_f3_lo + 0.42, z_f3_hi - 0.44
            _wall_with_opening(mesh, ox, oy, dx, dy, nx, ny, bu0, bu1, wu0, wu1, z_f3_lo, z_f3_hi, f3_w0, f3_w1, mid_wall_m)
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny, wu0, wu1, f3_w0, f3_w1,
                reveal_m='trim', frame_m='ivory', glass_m='pane',
                sill_m='trim', lintel_m='trim', recess=0.22,
                mullions=1, transoms=(1 if (is_strand or is_essex or is_chamfer) else 0),
                sill_proj=0.12, lintel_h=0.18, lintel_proj=0.07,
                keystone=(is_strand or is_chamfer),
            )

            # --- 4TH FLOOR: Portland Stone Attic Frieze (z_f4_lo .. z_f4_hi) ---
            f4_w0, f4_w1 = z_f4_lo + 0.42, z_f4_hi - 0.36
            _wall_with_opening(mesh, ox, oy, dx, dy, nx, ny, bu0, bu1, wu0, wu1, z_f4_lo, z_f4_hi, f4_w0, f4_w1, 'stone')
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny, wu0, wu1, f4_w0, f4_w1,
                reveal_m='trim', frame_m='ivory', glass_m='pane',
                sill_m='trim', lintel_m='trim', recess=0.20,
                mullions=(1 if (is_strand or is_essex or is_chamfer) else 0), transoms=0,
                sill_proj=0.11, lintel_h=0.0, lintel_proj=0.0,
            )

        # Crowning stone pediment / blocking course on the two chamfered Strand corners
        if is_chamfer:
            mesh.box_local('trim', ox, oy, dx, dy, nx, ny, 0.10, L - 0.10, -0.20, 0.20, z_eave, z_eave + 1.05)
            mesh.box_local('trim', ox, oy, dx, dy, nx, ny, L * 0.22, L * 0.78, -0.18, 0.22, z_eave + 1.05, z_eave + 1.50)

    # 3. Sloped dark-slate mansard 5th floor + Portland stone parapet coping
    inner_roof = mesh.mansard_roof(
        poly,
        z_eave=z_eave,
        z_top=z_mansard_top,
        inset=1.60,
        slope_m='slate_dark',
        cap_m='lead',
        parapet_m='trim',
        parapet_h=0.64,
    )

    # 4. Classical lead-cheeked dormer windows projecting from the mansard slope
    for ei, edge in enumerate(edges):
        if edge.get('is_party_wall') or ei in (3, 5, 9, 12):
            continue
        ox, oy = float(edge['p0'][0]), float(edge['p0'][1])
        dx, dy = float(edge['dir'][0]), float(edge['dir'][1])
        nx, ny = float(edge['normal'][0]), float(edge['normal'][1])
        L = float(edge['length'])
        if L < 7.0:
            continue

        # Place dormers along the mansard face inset slightly from the outer eave
        d_ox = ox - nx * 0.92
        d_oy = oy - ny * 0.92
        margin_d = 2.0
        usable_d = L - 2.0 * margin_d
        if usable_d < 1.8:
            continue
        n_dormers = max(1, min(5, int(round(usable_d / 6.2))))
        pitch_d = usable_d / n_dormers
        for di in range(n_dormers):
            uc = margin_d + (di + 0.5) * pitch_d
            mesh.dormer_window(
                d_ox, d_oy, dx, dy, nx, ny,
                uc=uc, z0=z_eave + 0.56,
                width=1.42, height=1.65, depth=1.25,
                cheek_m='lead', frame_m='ivory', glass_m='pane', roof_m='lead',
            )

    # 5. Authentic rooftop architecture on the flat lead roof (z = 29.10m, LiDAR p95 = 30.77m)
    # Orient rooftop elements cleanly along the building's Essex Street primary axis
    e7_dx, e7_dy = float(edges[7]['dir'][0]), float(edges[7]['dir'][1])
    roof_ang = atan2(e7_dy, e7_dx)
    cx, cy = float(poly.centroid.x), float(poly.centroid.y)

    # Central glazed atrium skylight lantern with lead kerb & glazing bars
    lantern_l, lantern_w = 9.2, 5.0
    mesh.block('lead', cx, cy - 1.5, z_mansard_top, lantern_l + 0.6, lantern_w + 0.6, 0.45, roof_ang)
    mesh.block('skylight', cx, cy - 1.5, z_mansard_top + 0.45, lantern_l, lantern_w, 0.55, roof_ang, top='skylight')
    mesh.block('lead', cx, cy - 1.5, z_mansard_top + 1.00, lantern_l * 0.85, 0.24, 0.25, roof_ang)

    # Set-back lift overrun & discreet plant screen on the northern half toward Strand
    plant_x, plant_y = cx - 1.2, cy + 10.5
    mesh.block('stone_dark', plant_x, plant_y, z_mansard_top, 6.2, 4.6, 0.40, roof_ang)
    mesh.block('zinc', plant_x, plant_y, z_mansard_top + 0.40, 5.8, 4.2, 1.05, roof_ang, top='lead')

    # Secondary small stairhead penthouse on the southern spine
    stair_x, stair_y = cx + 0.6, cy - 12.0
    mesh.block('lead', stair_x, stair_y, z_mansard_top, 4.4, 3.6, 1.15, roof_ang, top='lead')

    # Authentic brick & Portland stone chimney stacks with terracotta pots
    chimney_pts = [
        (cx - 7.5, cy + 14.0),   # NW (Strand / Milford Lane)
        (cx + 6.5, cy + 15.5),   # NE (Strand / Essex Street)
        (cx + 8.5, cy + 1.5),    # E mid (Essex Hall)
        (cx + 9.2, cy - 13.5),   # SE (Essex St / Little Essex St)
        (cx - 8.2, cy - 1.0),    # W mid (Milford Lane)
        (cx - 7.8, cy - 15.0),   # SW (Milford Ln / Little Essex St)
    ]
    for ch_x, ch_y in chimney_pts:
        if inner_roof.contains(sh.Point(ch_x, ch_y)):
            mesh.chimney_stack(
                ch_x, ch_y, z_mansard_top - 0.15,
                l=2.0, w=0.90, h=1.55, ang=roof_ang,
                body_m='brick', cap_m='trim', pot_m='terracotta', n_pots=3,
            )

    return mesh.to_payload()
