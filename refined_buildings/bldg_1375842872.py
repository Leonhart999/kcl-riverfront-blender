"""Refined architectural model for 11-23 Essex Street & Essex Street Watergate Terrace (OSM 1375842872).

Real building complex: West side of Essex Street (Nos. 11-23, including Grade II listed
11, 14, and 19 Essex Street from Nicholas Barbon's c. 1676-1680 development, Standard House
at 12-13 Essex Street, and barristers' chambers at 20-23 Essex Street) together with the
1953 office building at 24-27 Essex Street incorporating the Grade II listed c. 1676
Essex Street Watergate closing the southern end of Essex Street, extending west to
Milford Lane and north to Little Essex Street (City of Westminster, London WC2R).

Architectural style: Mixed Late 17th-Century Restoration / Georgian & Interwar / Post-War
Neo-Georgian London legal chambers terrace in red brick, London stock brick, and Portland
stone with slate mansard roofs.

Key architectural features modeled in true 3D:
- Stepped dark granite and weathered stone plinth deeply grounded at z_ground_min - 0.6m
  to handle the 5.8m street slope from Little Essex Street (9.28m) down to southern
  Milford Lane (3.46m).
- Essex Street frontage (92.25m) articulated into 7 distinct terraced chambers plots
  varying between red brick, London stock brick, and Portland stone dressings, with
  rusticated stone ground bases, carved classical timber/stone doorcases with fanlights
  and consoles, stone quoins/pilasters between plots, recessed 6-over-6 Georgian sash
  windows with projecting sills, keystoned lintels, piano nobile pediments and wrought-iron
  Juliet railings, belt courses, and dentiled main cornices.
- Grade II listed Essex Street Watergate on the north-facing southern return (edge 16):
  fluted Corinthian Portland stone pilasters, recessed portal archway and stone steps,
  moulded archivolt with keystone, and classical entablature beneath the 1953 upper storeys.
- Little Essex Street corner frontage (30.5m) with rusticated stone ground floor, side
  portal, stone quoins, and red-brick Georgian upper bays.
- Milford Lane stepped rear mews/chambers elevations in London stock and red brick with
  exposed lower-ground arched service bays where the lane drops below Essex Street, plus
  white-framed sash windows and stone sills.
- Clean masonry party wall on the SE boundary (edge 15) with zero windows or protrusions.
- Sloped dark-slate mansard roof with stone parapet coping, lead-cheeked 3D dormer windows
  along all street/lane facades, glazed roof lanterns, screened lead plant box, and brick
  chimney stacks with stone caps and terracotta chimney pots.
"""
from __future__ import annotations

from math import atan2, hypot
import shapely as sh
from shapely.geometry import Polygon

from refined_buildings.common import ArchMesh


def _quad_local(
    mesh: ArchMesh,
    m: str,
    ox: float, oy: float,
    dx: float, dy: float,
    nx: float, ny: float,
    u0: float, u1: float,
    d: float,
    z0: float, z1: float,
) -> None:
    """Emit a single outward-oriented quad parallel to an edge at outward offset d."""
    if u1 <= u0 + 1e-5 or z1 <= z0 + 1e-5:
        return

    def P(u: float, z: float):
        return (ox + u * dx + d * nx, oy + u * dy + d * ny, z)

    cross = dx * ny - dy * nx
    if cross < 0:
        mesh.quad(m, P(u0, z0), P(u1, z0), P(u1, z1), P(u0, z1))
    else:
        mesh.quad(m, P(u1, z0), P(u0, z0), P(u0, z1), P(u1, z1))


def _largest_poly(geom):
    if geom.is_empty:
        return None
    if geom.geom_type == 'Polygon':
        return sh.orient_polygons(geom)
    if geom.geom_type == 'MultiPolygon':
        return sh.orient_polygons(max(geom.geoms, key=lambda g: g.area))
    return None


def _georgian_window(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z0: float, z1: float,
    surround_m: str = 'trim',
    frame_m: str = 'ivory',
    glass_m: str = 'pane',
    sill_m: str = 'trim',
    lintel_m: str = 'trim',
    base_d: float = 0.04,
    keystone: bool = False,
    pediment: str | None = None,
    balcony: bool = False,
    mullions: int = 1,
) -> None:
    """Lean true-3D recessed Georgian sash window sitting proud of core wall at base_d."""
    w = u1 - u0
    h = z1 - z0
    if w < 0.45 or h < 0.65:
        return

    # 1. Recessed glass plane sitting behind protruding jambs/sill/lintel
    gd = base_d + 0.02
    _quad_local(mesh, glass_m, ox, oy, dx, dy, nx, ny,
                u0 + 0.05, u1 - 0.05, gd, z0 + 0.05, z1 - 0.05)

    # 2. Raised window reveal jambs creating real 3D shadow recess
    jw = min(0.09, w * 0.10)
    rd1 = base_d + 0.16
    mesh.box_local(surround_m, ox, oy, dx, dy, nx, ny,
                   u0 - 0.02, u0 + jw, base_d - 0.02, rd1, z0, z1)
    mesh.box_local(surround_m, ox, oy, dx, dy, nx, ny,
                   u1 - jw, u1 + 0.02, base_d - 0.02, rd1, z0, z1)

    # 3. Sash meeting rail (transom) and glazing bar(s)
    fd0, fd1 = gd, gd + 0.045
    zm = z0 + h * 0.52
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny,
                   u0 + jw, u1 - jw, fd0, fd1, zm - 0.028, zm + 0.028)
    for i in range(1, mullions + 1):
        um = u0 + w * i / (mullions + 1)
        mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny,
                       um - 0.022, um + 0.022, fd0, fd1, z0 + 0.04, z1 - 0.04)

    # 4. Projecting Portland stone sill
    mesh.box_local(sill_m, ox, oy, dx, dy, nx, ny,
                   u0 - 0.08, u1 + 0.08, base_d - 0.02, base_d + 0.24, z0 - 0.13, z0 + 0.03)

    # 5. Projecting flat arch / stone lintel
    mesh.box_local(lintel_m, ox, oy, dx, dy, nx, ny,
                   u0 - 0.08, u1 + 0.08, base_d - 0.02, base_d + 0.19, z1 - 0.02, z1 + 0.22)

    # 6. Optional projecting keystone
    if keystone:
        um = 0.5 * (u0 + u1)
        mesh.box_local(sill_m, ox, oy, dx, dy, nx, ny,
                       um - 0.10, um + 0.10, base_d + 0.04, base_d + 0.25, z1 - 0.04, z1 + 0.30)

    # 7. Optional cornice hood or triangular pediment (piano nobile)
    if pediment == 'cornice':
        mesh.box_local(sill_m, ox, oy, dx, dy, nx, ny,
                       u0 - 0.14, u1 + 0.14, base_d + 0.02, base_d + 0.30, z1 + 0.22, z1 + 0.35)
    elif pediment == 'triangular':
        um = 0.5 * (u0 + u1)
        mesh.box_local(sill_m, ox, oy, dx, dy, nx, ny,
                       u0 - 0.14, u1 + 0.14, base_d + 0.02, base_d + 0.29, z1 + 0.22, z1 + 0.32)
        mesh.box_local(sill_m, ox, oy, dx, dy, nx, ny,
                       u0 + w * 0.16, u1 - w * 0.16, base_d + 0.02, base_d + 0.27, z1 + 0.32, z1 + 0.48)
        mesh.box_local(sill_m, ox, oy, dx, dy, nx, ny,
                       um - w * 0.15, um + w * 0.15, base_d + 0.02, base_d + 0.27, z1 + 0.48, z1 + 0.60)

    # 8. Optional wrought-iron Juliet balcony railing on 1st floor
    if balcony:
        mesh.box_local('iron', ox, oy, dx, dy, nx, ny,
                       u0 - 0.06, u1 + 0.06, base_d + 0.22, base_d + 0.27, z0 + 0.72, z0 + 0.78)
        for k in range(4):
            ub = u0 + w * (k + 0.5) / 4.0
            mesh.box_local('iron', ox, oy, dx, dy, nx, ny,
                           ub - 0.015, ub + 0.015, base_d + 0.23, base_d + 0.26, z0 + 0.03, z0 + 0.75)


def _classical_doorcase(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    uc: float, z_ground: float, z_head: float,
    door_m: str = 'timber_dark',
    trim_m: str = 'ivory',
    base_d: float = 0.05,
) -> None:
    """Georgian chambers entrance with carved console brackets, hood, panelled door & fanlight."""
    w = 1.60
    hw = w * 0.5
    z0 = z_ground - 0.08
    z_top = min(z_head, z_ground + 3.15)
    if z_top - z0 < 2.1:
        return

    # Stone threshold steps
    mesh.box_local('stone', ox, oy, dx, dy, nx, ny,
                   uc - hw - 0.24, uc + hw + 0.24, base_d - 0.02, base_d + 0.42, z0, z_ground + 0.20)
    # Recessed dark timber panelled door + glazed fanlight transom above
    z_fan = z_top - 0.65
    _quad_local(mesh, door_m, ox, oy, dx, dy, nx, ny,
                uc - hw + 0.12, uc + hw - 0.12, base_d + 0.03, z_ground + 0.20, z_fan)
    _quad_local(mesh, 'window_warm', ox, oy, dx, dy, nx, ny,
                uc - hw + 0.14, uc + hw - 0.14, base_d + 0.04, z_fan + 0.04, z_top - 0.10)
    # Transom bar
    mesh.box_local(trim_m, ox, oy, dx, dy, nx, ny,
                   uc - hw, uc + hw, base_d + 0.02, base_d + 0.18, z_fan - 0.04, z_fan + 0.06)
    # Flanking fluted pilasters / architrave jambs
    for sgn in (-1.0, 1.0):
        uj0 = uc + sgn * hw - (0.20 if sgn < 0 else 0.0)
        uj1 = uj0 + 0.20
        mesh.box_local(trim_m, ox, oy, dx, dy, nx, ny,
                       uj0, uj1, base_d - 0.02, base_d + 0.24, z_ground + 0.18, z_top + 0.06)
        # Carved console bracket under hood
        mesh.box_local(trim_m, ox, oy, dx, dy, nx, ny,
                       uj0 + 0.02, uj1 - 0.02, base_d + 0.22, base_d + 0.46, z_top - 0.46, z_top + 0.04)
    # Projecting classical cornice hood
    mesh.box_local(trim_m, ox, oy, dx, dy, nx, ny,
                   uc - hw - 0.34, uc + hw + 0.34, base_d - 0.02, base_d + 0.56, z_top + 0.04, z_top + 0.26)
    mesh.box_local('lead', ox, oy, dx, dy, nx, ny,
                   uc - hw - 0.28, uc + hw + 0.28, base_d, base_d + 0.52, z_top + 0.26, z_top + 0.34)


def _essex_watergate_facade(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    length: float, z_base: float, z_ground: float, z_f1: float,
    floor_zs: list[float], z_eave: float, z_parapet: float,
) -> None:
    """Build the Grade II listed c. 1676 Essex Street Watergate + 1953 office facade above (edge 16)."""
    uc = 0.5 * length
    # Full Portland stone ashlar facing over the Watergate lower storeys
    mesh.box_local('stone', ox, oy, dx, dy, nx, ny,
                   0.0, length, -0.02, 0.12, z_base, z_f1 + 0.40)

    # Central triumphal archway opening leading down to Milford Lane steps
    arch_hw = 1.65
    z_arch_top = z_ground + 3.65
    # Deep dark recessed archway passage & stone steps
    _quad_local(mesh, 'shopfront_dark', ox, oy, dx, dy, nx, ny,
                uc - arch_hw, uc + arch_hw, 0.13, z_ground - 0.10, z_arch_top)
    # Three descending stone steps inside threshold
    for st in range(3):
        mesh.box_local('york', ox, oy, dx, dy, nx, ny,
                       uc - arch_hw, uc + arch_hw, 0.12, 0.48 - st * 0.10,
                       z_ground - 0.35 + st * 0.14, z_ground - 0.20 + st * 0.14)

    # Fluted Corinthian Portland stone pilasters flanking the Watergate arch
    for sgn in (-1.0, 1.0):
        px = uc + sgn * (arch_hw + 0.48)
        mesh.pilaster(ox, oy, dx, dy, nx, ny, px, z_ground - 0.10, z_f1 - 0.15,
                      width=0.72, proj=0.36, m='trim', base_h=0.55, cap_h=0.52)
        # Outer paired pilaster framing the triumphal composition
        px2 = uc + sgn * (arch_hw + 1.55)
        if 0.35 < px2 < length - 0.35:
            mesh.pilaster(ox, oy, dx, dy, nx, ny, px2, z_ground - 0.10, z_f1 - 0.15,
                          width=0.58, proj=0.28, m='stone_warm', base_h=0.50, cap_h=0.45)

    # Moulded archivolt lintel & oversized projecting keystone
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny,
                   uc - arch_hw - 0.25, uc + arch_hw + 0.25, 0.10, 0.32, z_arch_top - 0.05, z_arch_top + 0.38)
    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny,
                   uc - 0.26, uc + 0.26, 0.14, 0.42, z_arch_top - 0.14, z_arch_top + 0.56)

    # Monumental classical Watergate entablature & projecting cornice
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, length, z_f1 - 0.15,
                      m='trim', height=0.68, proj=0.52, steps=3, dentils=True)

    # 1953 Neo-Georgian office storeys rising above the restored Watergate
    mesh.box_local('brick_red', ox, oy, dx, dy, nx, ny,
                   0.0, length, -0.02, 0.08, z_f1 + 0.50, z_eave)
    # Corner Portland stone quoins
    for qx in (0.32, length - 0.32):
        mesh.box_local('trim', ox, oy, dx, dy, nx, ny,
                       qx - 0.30, qx + 0.30, 0.04, 0.18, z_f1 + 0.50, z_eave)

    # 3 symmetrical Neo-Georgian window bays per upper floor
    for fi, (zf0, zf1) in enumerate(zip(floor_zs[:-1], floor_zs[1:])):
        w_z0 = zf0 + 0.72
        w_z1 = zf1 - 0.50
        for bi, frac in enumerate((0.22, 0.50, 0.78)):
            bu = frac * length
            is_warm = (bi == 1 and fi in (0, 2))
            _georgian_window(
                mesh, ox, oy, dx, dy, nx, ny,
                u0=bu - 0.72, u1=bu + 0.72, z0=w_z0, z1=w_z1,
                surround_m='trim', frame_m='ivory',
                glass_m='window_warm' if is_warm else 'pane',
                sill_m='trim', lintel_m='trim',
                base_d=0.08,
                keystone=(fi == 0),
                pediment='cornice' if (fi == 0 and bi == 1) else None,
                balcony=(fi == 0 and bi == 1),
                mullions=1,
            )

    # Main cornice & parapet coping
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, length, z_eave - 0.12,
                      m='trim', height=0.52, proj=0.44, steps=3, dentils=True)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny,
                   -0.08, length + 0.08, -0.02, 0.28, z_parapet - 0.18, z_parapet + 0.06)


def _populate_essex_street_terrace(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    length: float, zg0: float, zg1: float, z_base: float,
    z_f1: float, floor_zs: list[float], z_eave: float, z_parapet: float,
) -> None:
    """Articulate the 92.25m Essex Street frontage (Nos. 11-23) into 7 authentic London chambers plots."""
    # Plot definitions running South (u=0, No. 23) -> North (u=92.25, No. 11)
    # Each tuple: (u_start, u_end, wall_m, base_m, trim_m, door_m, n_bays, has_pediments, has_balconies)
    plots = [
        (0.00,  13.20, 'brick_red',  'stone',      'trim',       'timber_dark', 4, True,  True),   # 22-23 Essex St (Barristers' Chambers)
        (13.20, 26.50, 'brick',      'stone_warm', 'trim',       'shopfront_dark', 4, False, True), # 20-21 Essex St (Historic Chambers)
        (26.50, 38.50, 'brick_red',  'brick_red',  'ivory',      'timber_dark', 4, True,  False),  # 19 Essex St (Grade II 1682 Barbon House)
        (38.50, 52.00, 'stock',      'stone',      'trim',       'timber_dark', 4, False, True),   # 16-18 Essex St (Georgian Chambers)
        (52.00, 64.50, 'brick',      'brick',      'ivory',      'timber_dark', 4, True,  False),  # 14-15 Essex St (Grade II 1676 Barbon House)
        (64.50, 79.00, 'stone',      'stone_warm', 'trim',       'bronze',      5, True,  True),   # 12-13 Essex St (Standard House 1929)
        (79.00, length,'brick_red',  'stone',      'trim',       'timber_dark', 4, True,  False),  # 11 Essex St (Grade II Corner House)
    ]

    for pi, (u0, u1, wall_m, base_m, trim_m, door_m, n_bays, has_ped, has_balc) in enumerate(plots):
        pw = u1 - u0
        # Local ground slope across this plot
        z_g_start = zg0 + (zg1 - zg0) * (u0 / length)
        z_g_end = zg0 + (zg1 - zg0) * (u1 / length)
        z_g_mid = 0.5 * (z_g_start + z_g_end)

        # Dark granite plinth following local street slope
        mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny,
                       u0 - 0.04, u1 + 0.04, -0.02, 0.20, z_base, max(z_g_start, z_g_end) + 0.65)

        # Ground-floor facade facing (rusticated stone or brick)
        mesh.box_local(base_m, ox, oy, dx, dy, nx, ny,
                       u0, u1, -0.02, 0.08, max(z_g_start, z_g_end) + 0.62, z_f1)
        # Upper-storey facade facing giving authentic plot-by-plot colour rhythm
        mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny,
                       u0, u1, -0.02, 0.05, z_f1, z_eave)

        # Vertical stone party-line pilaster / quoin strip separating adjacent houses
        mesh.pilaster(ox, oy, dx, dy, nx, ny, u0 + 0.22, z_g_start + 0.60, z_eave,
                      width=0.44, proj=0.16, m=trim_m, base_h=0.35, cap_h=0.35)
        if pi == len(plots) - 1:
            mesh.pilaster(ox, oy, dx, dy, nx, ny, u1 - 0.22, z_g_end + 0.60, z_eave,
                          width=0.44, proj=0.16, m=trim_m, base_h=0.35, cap_h=0.35)

        # Plot-specific belt course above ground floor & 3rd-floor string course
        mesh.cornice_band(ox, oy, dx, dy, nx, ny, u0, u1, z_f1 - 0.16,
                          m=trim_m, height=0.34, proj=0.26, steps=2, dentils=False)
        mesh.box_local(trim_m, ox, oy, dx, dy, nx, ny,
                       u0, u1, 0.0, 0.18, floor_zs[2] - 0.12, floor_zs[2] + 0.10)

        # Main stepped cornice with dentils & parapet coping
        mesh.cornice_band(ox, oy, dx, dy, nx, ny, u0, u1, z_eave - 0.14,
                          m=trim_m, height=0.52, proj=0.44, steps=3, dentils=(pi % 2 == 0))
        mesh.box_local(trim_m, ox, oy, dx, dy, nx, ny,
                       u0 - 0.06, u1 + 0.06, -0.02, 0.28, z_parapet - 0.18, z_parapet + 0.06)

        # Window bays across plot
        margin = 0.78
        usable = pw - 2.0 * margin
        bay_w = usable / n_bays
        door_bay = n_bays // 2 if pi % 2 == 0 else 0

        for bi in range(n_bays):
            bu0 = u0 + margin + bi * bay_w
            bu1 = bu0 + bay_w
            uc = 0.5 * (bu0 + bu1)
            win_hw = min(0.76, bay_w * 0.34)
            z_g_bay = zg0 + (zg1 - zg0) * (uc / length)

            # Ground floor: classical entrance doorcase or tall recessed ground window
            if bi == door_bay:
                _classical_doorcase(mesh, ox, oy, dx, dy, nx, ny,
                                    uc=uc, z_ground=z_g_bay, z_head=z_f1 - 0.35,
                                    door_m=door_m, trim_m=trim_m, base_d=0.08)
            else:
                gw_z0 = z_g_bay + 0.92
                gw_z1 = z_f1 - 0.55
                if gw_z1 - gw_z0 > 1.05:
                    _georgian_window(
                        mesh, ox, oy, dx, dy, nx, ny,
                        u0=uc - win_hw, u1=uc + win_hw, z0=gw_z0, z1=gw_z1,
                        surround_m=trim_m, frame_m='ivory',
                        glass_m='glass_clear', sill_m=trim_m, lintel_m=trim_m,
                        base_d=0.08, keystone=True, mullions=1,
                    )

            # 4 upper storeys (Floors 1..4)
            for fi, (zf0, zf1) in enumerate(zip(floor_zs[:-1], floor_zs[1:])):
                # Classical Georgian proportion: tallest on 1st floor piano nobile, shorter toward attic
                sill_off = 0.58 if fi == 0 else (0.72 if fi < 3 else 0.78)
                head_off = 0.42 if fi == 0 else (0.48 if fi < 3 else 0.54)
                w_z0 = zf0 + sill_off
                w_z1 = zf1 - head_off
                is_warm = ((pi * 19 + bi * 11 + fi * 7) % 9) in (0, 4)

                ped = None
                if fi == 0 and has_ped:
                    ped = 'triangular' if (bi == door_bay) else 'cornice'

                _georgian_window(
                    mesh, ox, oy, dx, dy, nx, ny,
                    u0=uc - win_hw, u1=uc + win_hw, z0=w_z0, z1=w_z1,
                    surround_m=trim_m, frame_m='ivory',
                    glass_m='window_warm' if is_warm else 'pane',
                    sill_m=trim_m, lintel_m=trim_m,
                    base_d=0.05,
                    keystone=(fi in (0, 1)),
                    pediment=ped,
                    balcony=(fi == 0 and has_balc),
                    mullions=1,
                )


def _populate_secondary_facade(
    mesh: ArchMesh,
    ei: int,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    length: float, zg0: float, zg1: float, z_base: float,
    z_lg_top: float, z_f1: float, floor_zs: list[float],
    z_eave: float, z_parapet: float,
    street: str,
) -> None:
    """Articulate Little Essex Street (north), Milford Lane (west), and South Milford Lane edges."""
    is_little_essex = ('Little Essex' in street) or (ei == 18)
    is_south_wing = ei in (10, 11, 13, 14)

    # Material scheme per elevation
    if is_little_essex:
        wall_m, base_m, trim_m = 'brick_red', 'stone', 'trim'
    elif is_south_wing:
        wall_m, base_m, trim_m = 'brick_red', 'stone_warm', 'trim'
    else:
        # Milford Lane rear mews/chambers: alternating London stock brick & red brick
        wall_m = 'stock' if (ei % 2 == 0) else 'brick'
        base_m = 'stone_dark' if zg1 < 6.0 else 'brick_dark'
        trim_m = 'trim'

    # Stepped dark granite plinth
    z_plinth_hi = max(zg0, zg1) + 0.72
    mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny,
                   -0.05, length + 0.05, -0.02, 0.18, z_base, z_plinth_hi)

    # Ground-floor facing & upper brick facing
    mesh.box_local(base_m, ox, oy, dx, dy, nx, ny,
                   0.0, length, -0.02, 0.06, z_plinth_hi, z_f1)
    mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny,
                   0.0, length, -0.02, 0.04, z_f1, z_eave)

    # Belt course above ground floor + main cornice + parapet coping
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, length, z_f1 - 0.16,
                      m=trim_m, height=0.30, proj=0.22, steps=2, dentils=False)
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, length, z_eave - 0.12,
                      m=trim_m, height=0.44, proj=0.36, steps=3, dentils=is_little_essex)
    mesh.box_local(trim_m, ox, oy, dx, dy, nx, ny,
                   -0.06, length + 0.06, -0.02, 0.24, z_parapet - 0.16, z_parapet + 0.05)

    # Short jog edges: clean stone quoins and cornice wrap only
    if length < 2.85:
        return

    # Corner stone quoins on principal Little Essex & South Wing edges
    if is_little_essex or is_south_wing:
        for qx in (0.28, length - 0.28):
            mesh.box_local(trim_m, ox, oy, dx, dy, nx, ny,
                           qx - 0.26, qx + 0.26, 0.02, 0.15, z_plinth_hi, z_eave)

    # Bay layout
    margin = min(1.05, length * 0.14)
    usable = length - 2.0 * margin
    pitch = 3.25 if is_little_essex else 3.55
    n_bays = max(1, int(round(usable / pitch)))
    bay_w = usable / n_bays
    door_bay = (n_bays // 2) if (is_little_essex and n_bays >= 5) else (-1)

    for bi in range(n_bays):
        bu0 = margin + bi * bay_w
        bu1 = bu0 + bay_w
        uc = 0.5 * (bu0 + bu1)
        win_hw = min(0.74, bay_w * 0.33)
        z_g_bay = zg0 + (zg1 - zg0) * (uc / max(length, 1e-5))

        # Lower ground & ground-floor articulation handling Milford Lane slope
        if bi == door_bay:
            _classical_doorcase(mesh, ox, oy, dx, dy, nx, ny,
                                uc=uc, z_ground=z_g_bay, z_head=z_f1 - 0.35,
                                door_m='timber_dark', trim_m=trim_m, base_d=0.06)
        elif ei == 14 and bi == n_bays // 2:
            # Southern Watergate stair exit onto Milford Lane / Temple Place
            _classical_doorcase(mesh, ox, oy, dx, dy, nx, ny,
                                uc=uc, z_ground=z_g_bay, z_head=z_lg_top - 0.25,
                                door_m='shopfront_dark', trim_m='stone', base_d=0.06)
        else:
            # If Milford Lane ground is low (< 5.8m), show exposed lower-ground mews window + upper ground window
            if z_g_bay < 5.6 and (z_lg_top - z_g_bay) > 2.2:
                _georgian_window(
                    mesh, ox, oy, dx, dy, nx, ny,
                    u0=uc - win_hw, u1=uc + win_hw,
                    z0=z_g_bay + 0.85, z1=z_lg_top - 0.45,
                    surround_m=trim_m, frame_m='ivory', glass_m='smoke',
                    sill_m=trim_m, lintel_m=trim_m, base_d=0.06, mullions=1,
                )
                # String band separating lower ground from Essex-Street ground level
                mesh.box_local(trim_m, ox, oy, dx, dy, nx, ny,
                               bu0, bu1, 0.0, 0.16, z_lg_top - 0.14, z_lg_top + 0.08)
                _georgian_window(
                    mesh, ox, oy, dx, dy, nx, ny,
                    u0=uc - win_hw, u1=uc + win_hw,
                    z0=z_lg_top + 0.72, z1=z_f1 - 0.52,
                    surround_m=trim_m, frame_m='ivory', glass_m='pane',
                    sill_m=trim_m, lintel_m=trim_m, base_d=0.06, mullions=1,
                )
            else:
                gw_z0 = z_g_bay + 0.90
                gw_z1 = z_f1 - 0.55
                if gw_z1 - gw_z0 > 1.05:
                    _georgian_window(
                        mesh, ox, oy, dx, dy, nx, ny,
                        u0=uc - win_hw, u1=uc + win_hw, z0=gw_z0, z1=gw_z1,
                        surround_m=trim_m, frame_m='ivory',
                        glass_m='glass_clear' if is_little_essex else 'pane',
                        sill_m=trim_m, lintel_m=trim_m, base_d=0.06,
                        keystone=is_little_essex, mullions=1,
                    )

        # 4 upper storeys (Floors 1..4)
        for fi, (zf0, zf1) in enumerate(zip(floor_zs[:-1], floor_zs[1:])):
            w_z0 = zf0 + (0.65 if fi == 0 else 0.74)
            w_z1 = zf1 - (0.45 if fi == 0 else 0.52)
            is_warm = ((ei * 23 + bi * 13 + fi * 5) % 11) in (0, 6)
            _georgian_window(
                mesh, ox, oy, dx, dy, nx, ny,
                u0=uc - win_hw, u1=uc + win_hw, z0=w_z0, z1=w_z1,
                surround_m=trim_m, frame_m='ivory',
                glass_m='window_warm' if is_warm else 'pane',
                sill_m=trim_m, lintel_m=trim_m,
                base_d=0.04,
                keystone=(is_little_essex and fi == 0),
                pediment='cornice' if (is_little_essex and fi == 0 and bi % 2 == 1) else None,
                balcony=(is_little_essex and fi == 0 and bi == door_bay),
                mullions=1,
            )


def build_refined(spec: dict) -> list:
    mesh = ArchMesh(spec['label'])

    poly_data = spec['polygons'][0]
    ext_coords = poly_data['exterior']
    edges = poly_data['edges']
    foot_poly = sh.orient_polygons(Polygon(ext_coords))

    # Vertical datums calibrated to sloped ground (3.46m..9.28m) & LiDAR (p50=25.05, p75=28.93, p95=33.67)
    z_base = spec['z_ground_min'] - 0.60   # 2.86m (cleanly grounded on Milford Lane)
    z_lg_top = 7.45                        # Lower ground / southern Essex St threshold datum
    z_f1 = 11.50                           # 1st floor piano nobile belt datum
    floor_zs = [z_f1, 15.05, 18.45, 21.70, 24.85]  # 4 upper storeys
    z_eave = floor_zs[-1]                  # 24.85m (matches lidar_p50 = 25.05m)
    z_parapet = z_eave + 0.90              # 25.75m
    z_mansard_top = 28.55                  # Matches z_current_max (28.6m) & lidar_p75 (28.93m)

    # 1. Core masonry volume from deeply grounded base to eave
    mesh.extrude_polygon_walls('brick', foot_poly, z_base, z_eave)

    # 2. Articulated street & lane facades (respecting party wall on edge 15)
    for ei, edge in enumerate(edges):
        if edge['is_party_wall']:
            # Keep SE party wall clean masonry with zero windows or protruding cornices
            continue

        ox, oy = edge['p0']
        dx, dy = edge['dir']
        nx, ny = edge['normal']
        length = float(edge['length'])
        zg0 = float(edge['z_ground_0'])
        zg1 = float(edge['z_ground_1'])
        street = edge.get('nearest_street', '')

        if ei == 17:
            # Principal 92.25m Essex Street terrace (Nos. 11-23)
            _populate_essex_street_terrace(
                mesh, ox, oy, dx, dy, nx, ny, length, zg0, zg1,
                z_base, z_f1, floor_zs, z_eave, z_parapet,
            )
        elif ei == 16:
            # North-facing Essex Street Watergate & 1953 office wing above
            _essex_watergate_facade(
                mesh, ox, oy, dx, dy, nx, ny, length,
                z_base, 0.5 * (zg0 + zg1), z_f1, floor_zs, z_eave, z_parapet,
            )
        else:
            # Little Essex Street, Milford Lane, and South Milford Lane elevations
            _populate_secondary_facade(
                mesh, ei, ox, oy, dx, dy, nx, ny, length, zg0, zg1,
                z_base, z_lg_top, z_f1, floor_zs, z_eave, z_parapet, street,
            )

    # 3. Sloped dark-slate mansard roof with stone parapet coping & lead upper deck
    inner_poly = mesh.mansard_roof(
        foot_poly,
        z_eave=z_eave,
        z_top=z_mansard_top,
        inset=1.65,
        slope_m='slate_dark',
        cap_m='lead',
        parapet_m='trim',
        parapet_h=z_parapet - z_eave,
    )

    # 4. 3D Lead-cheeked mansard dormer windows along exposed street & lane slopes
    for ei, edge in enumerate(edges):
        if edge['is_party_wall']:
            continue
        length = float(edge['length'])
        if length < 5.5:
            continue
        ox, oy = edge['p0']
        dx, dy = edge['dir']
        nx, ny = edge['normal']

        # Inset dormer front slightly behind eave parapet into the mansard slope
        d_ox = ox - 0.55 * nx
        d_oy = oy - 0.55 * ny
        d_pitch = 3.85 if ei in (17, 18) else 4.60
        margin = 1.90
        usable = length - 2.0 * margin
        if usable < 1.5:
            continue
        n_dorm = max(1, int(round(usable / d_pitch)))
        step = usable / n_dorm
        for di in range(n_dorm):
            uc = margin + (di + 0.5) * step
            mesh.dormer_window(
                d_ox, d_oy, dx, dy, nx, ny,
                uc=uc, z0=z_eave + 0.72,
                width=1.32, height=1.62, depth=1.25,
                cheek_m='lead', frame_m='ivory',
                glass_m='window_warm' if ((ei + di) % 7 == 0) else 'pane',
                roof_m='lead',
            )

    # 5. Authentic London chambers roofscape: brick chimney stacks with terracotta pots,
    #    glazed roof lanterns, and a discreet screened plant enclosure on the lead deck
    deck_poly = _largest_poly(inner_poly) if inner_poly is not None else None
    if deck_poly is not None and deck_poly.area > 30.0:
        # Axis angle aligned with Essex Street (edge 17: dir = [-0.08354, 0.9965])
        essex_ang = atan2(0.9965, -0.08354)

        # Brick chimney stacks placed along historic terrace party-wall lines
        # Interpolate along the spine between Essex Street and Milford Lane
        chimney_specs = [
            (283.5, 86.0, 2.2, 0.90, 2.35, 4),  # 11 Essex St
            (285.2, 71.0, 2.3, 0.95, 2.45, 4),  # 12-13 Standard House
            (286.2, 57.5, 2.1, 0.90, 2.30, 3),  # 14-15 Essex St
            (287.5, 44.0, 2.1, 0.90, 2.30, 3),  # 16-18 Essex St
            (288.5, 31.0, 2.2, 0.90, 2.35, 4),  # 19 Essex St
            (289.8, 17.5, 2.1, 0.90, 2.30, 3),  # 20-21 Essex St
            (291.5,  5.5, 2.2, 0.92, 2.40, 4),  # 22-23 Essex St / Watergate
            (267.0, 82.0, 2.0, 0.88, 2.25, 3),  # Little Essex / Milford corner
        ]
        safe_deck = deck_poly.buffer(-1.1)
        for cx, cy, cl, cw, ch, npots in chimney_specs:
            if safe_deck.contains(sh.Point(cx, cy)):
                mesh.chimney_stack(
                    cx, cy, z_mansard_top - 0.10,
                    l=cl, w=cw, h=ch, ang=essex_ang,
                    body_m='brick_red', cap_m='trim', pot_m='terracotta', n_pots=npots,
                )

        # Glazed skylight lanterns lighting chambers stairwells along the central spine
        lantern_coords = [
            (275.5, 80.5, 5.2, 2.6),
            (278.5, 62.0, 4.8, 2.4),
            (282.5, 37.5, 4.8, 2.4),
            (285.5, 14.5, 4.5, 2.2),
        ]
        for lx, ly, ll, lw in lantern_coords:
            if deck_poly.buffer(-2.2).contains(sh.Point(lx, ly)):
                mesh.block('lead', lx, ly, z_mansard_top, ll, lw, 0.34, ang=essex_ang)
                mesh.block('skylight', lx, ly, z_mansard_top + 0.34, ll - 0.45, lw - 0.45, 0.30, ang=essex_ang)
                mesh.block('lead', lx, ly, z_mansard_top + 0.64, ll - 0.85, lw - 0.85, 0.14, ang=essex_ang)

        # Discreet lead/zinc mechanical & lift-motor housing set well back in the north-central roof
        plant_pt = sh.Point(276.0, 71.0)
        if deck_poly.buffer(-2.8).contains(plant_pt):
            mesh.block('zinc', 276.0, 71.0, z_mansard_top, 6.4, 3.6, 1.55, ang=essex_ang, top='lead')
            mesh.block('lead', 276.0, 71.0, z_mansard_top + 1.55, 6.6, 3.8, 0.16, ang=essex_ang)

    return mesh.to_payload()
