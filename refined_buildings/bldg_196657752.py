"""Refined 3D architectural model of Christopher's (18 Wellington Street, London WC2E 7DD).

OSM ID: 196657752
Historic Name: Former Victoria Club (Victoria Sporting Club), Grade II listed.
Architect: Charles Octavius Parnell (1863-1864).
Style: Opulent Venetian Renaissance / Victorian Baroque corner club-house at the
north-east junction of Wellington Street and Exeter Street, Covent Garden.

Key architectural features:
- Dark granite basement plinth adapting to the sloped Wellington/Exeter Street grade
- Channel-rusticated warm stone ground floor with tall round-arched windows, dark
  bronze frames, wrought-iron railings, and an enriched Ionic arched corner portal
- Piano nobile (first floor) featuring a projecting bowed Venetian (Serlian) window
  at the chamfered corner, flanked by round-arched Venetian Renaissance windows with
  keystones, coupled pilasters, and balustraded stone Juliet balconies
- Second floor with alternating triangular and segmental pedimented window architraves
- Third floor attic classical tier crowned by a deep dentilled and modillioned cornice
  and a continuous classical stone balustrade with die pedestals
- Steep dark Welsh slate mansard roof with lead-cheeked dormers aligned to the bays,
  a central glazed Victorian skylight lantern, and London stock brick chimney stacks
  with terracotta pots along the party walls
- Authentic simpler London stock brick rear/courtyard elevation and clean party walls
"""
from __future__ import annotations

from math import atan2, cos, hypot, pi, sin
import shapely as sh
from shapely.geometry import Polygon

from refined_buildings.common import ArchMesh


def _add_wall_with_openings(
    mesh: ArchMesh,
    m: str,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    el: float, z_lo: float, z_hi: float,
    openings: list[tuple[float, float, float, float]],
    d0: float = -0.24, d1: float = 0.0,
) -> None:
    """Build a masonry wall band from z_lo to z_hi along [0, el] pierced by rectangular openings."""
    if not openings:
        mesh.box_local(m, ox, oy, dx, dy, nx, ny, 0.0, el, d0, d1, z_lo, z_hi)
        return

    ops = sorted(openings, key=lambda o: o[0])
    u_cur = 0.0
    for u0, u1, wz0, wz1 in ops:
        u0c = max(0.0, u0)
        u1c = min(el, u1)
        if u0c > u_cur + 0.02:
            mesh.box_local(m, ox, oy, dx, dy, nx, ny, u_cur, u0c, d0, d1, z_lo, z_hi)
        # Sub-sill wall below opening
        if wz0 > z_lo + 0.02:
            mesh.box_local(m, ox, oy, dx, dy, nx, ny, u0c, u1c, d0, d1, z_lo, wz0)
        # Spandrel wall above opening
        if z_hi > wz1 + 0.02:
            mesh.box_local(m, ox, oy, dx, dy, nx, ny, u0c, u1c, d0, d1, wz1, z_hi)
        u_cur = max(u_cur, u1c)

    if el > u_cur + 0.02:
        mesh.box_local(m, ox, oy, dx, dy, nx, ny, u_cur, el, d0, d1, z_lo, z_hi)


def _add_rustication_pier(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z0: float, z1: float,
    m: str = 'stone_warm', course_h: float = 0.44, proj: float = 0.065,
) -> None:
    """Horizontal channel-jointed rusticated stone courses on ground-floor piers."""
    if u1 - u0 < 0.22 or z1 - z0 < 0.45:
        return
    z = z0 + 0.06
    while z + course_h * 0.72 <= z1:
        mesh.box_local(m, ox, oy, dx, dy, nx, ny, u0, u1, -0.01, proj, z, z + course_h * 0.78)
        z += course_h


def _add_ionic_pilaster(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    uc: float, z0: float, z1: float,
    width: float = 0.56, proj: float = 0.20, m: str = 'trim',
    enriched: bool = True,
) -> None:
    """Classical Ionic pilaster with Attic base, panelled shaft, and volute-style capital."""
    hw = width * 0.5
    base_h = min(0.46, (z1 - z0) * 0.12)
    cap_h = min(0.42, (z1 - z0) * 0.11)
    # Main shaft
    mesh.box_local(m, ox, oy, dx, dy, nx, ny, uc - hw, uc + hw, -0.02, proj, z0 + base_h, z1 - cap_h)
    # Stepped Attic base
    mesh.box_local(m, ox, oy, dx, dy, nx, ny, uc - hw - 0.08, uc + hw + 0.08, -0.02, proj + 0.08, z0, z0 + base_h * 0.55)
    mesh.box_local(m, ox, oy, dx, dy, nx, ny, uc - hw - 0.04, uc + hw + 0.04, -0.02, proj + 0.04, z0 + base_h * 0.55, z0 + base_h)
    # Ionic capital: necking, scroll volutes on left/right, and moulded abacus
    mesh.box_local(m, ox, oy, dx, dy, nx, ny, uc - hw - 0.03, uc + hw + 0.03, -0.02, proj + 0.04, z1 - cap_h, z1 - cap_h * 0.55)
    if enriched:
        # Left & right Ionic volute cushions
        vw = width * 0.22
        mesh.box_local(m, ox, oy, dx, dy, nx, ny, uc - hw - vw * 0.65, uc - hw + vw * 0.55, 0.0, proj + 0.11, z1 - cap_h * 0.68, z1 - cap_h * 0.26)
        mesh.box_local(m, ox, oy, dx, dy, nx, ny, uc + hw - vw * 0.55, uc + hw + vw * 0.65, 0.0, proj + 0.11, z1 - cap_h * 0.68, z1 - cap_h * 0.26)
    mesh.box_local(m, ox, oy, dx, dy, nx, ny, uc - hw - 0.09, uc + hw + 0.09, -0.02, proj + 0.10, z1 - cap_h * 0.28, z1)


def _add_arched_window(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z0: float, z1: float,
    glass_m: str = 'window_warm',
    frame_m: str = 'ivory',
    reveal_m: str = 'stone_warm',
    trim_m: str = 'trim',
    recess: float = 0.22,
    mullions: int = 1,
    transoms: int = 2,
    balustrade: bool = False,
    iron_railing: bool = False,
) -> None:
    """Venetian Renaissance round-arched recessed window with stepped archivolt, keystone, and optional balustrade."""
    w = u1 - u0
    h = z1 - z0
    if w < 0.55 or h < 0.90:
        return
    um = 0.5 * (u0 + u1)
    r = w * 0.5
    z_spring = z1 - min(r * 0.78, h * 0.28)
    jt = min(0.09, w * 0.09)

    # Recessed reveal jambs & sill lining
    mesh.box_local(reveal_m, ox, oy, dx, dy, nx, ny, u0, u0 + jt, -recess, 0.03, z0, z1)
    mesh.box_local(reveal_m, ox, oy, dx, dy, nx, ny, u1 - jt, u1, -recess, 0.03, z0, z1)
    mesh.box_local(reveal_m, ox, oy, dx, dy, nx, ny, u0, u1, -recess, 0.03, z0, z0 + jt)

    # Recessed glass plane
    gd = -recess + 0.04
    mesh.box_local(glass_m, ox, oy, dx, dy, nx, ny, u0 + jt * 0.7, u1 - jt * 0.7, gd - 0.03, gd, z0 + jt * 0.7, z1 - 0.04)

    # Outer sash frame, mullions & transoms
    ft = 0.055
    fd0, fd1 = gd, gd + 0.055
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, u0 + jt, u0 + jt + ft, fd0, fd1, z0 + jt, z1 - 0.04)
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, u1 - jt - ft, u1 - jt, fd0, fd1, z0 + jt, z1 - 0.04)
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, u0 + jt, u1 - jt, fd0, fd1, z0 + jt, z0 + jt + ft)
    # Springing-line impost transom
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, u0 + jt, u1 - jt, fd0, fd1 + 0.02, z_spring - 0.035, z_spring + 0.035)
    for i in range(1, mullions + 1):
        um_i = u0 + w * i / (mullions + 1)
        mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, um_i - 0.024, um_i + 0.024, fd0, fd1, z0 + jt, z1 - 0.05)
    for j in range(1, transoms + 1):
        zm = z0 + (z_spring - z0) * j / (transoms + 1)
        mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, u0 + jt, u1 - jt, fd0, fd1, zm - 0.022, zm + 0.022)

    # Stepped semicircular stone spandrel corners & projecting archivolt voussoirs
    n_seg = 6
    arch_h = z1 - z_spring
    for k in range(n_seg):
        t0 = k / n_seg
        t1 = (k + 1) / n_seg
        ang0 = pi * t0
        ang1 = pi * t1
        # Inner arch edge at radius r_in, outer archivolt at r_out
        ang_m = 0.5 * (ang0 + ang1)
        u_in = um - cos(ang_m) * (r * 0.92)
        z_in = z_spring + sin(ang_m) * arch_h
        seg_w = max(0.14, (w / n_seg) * 1.15)
        # Moulded archivolt block
        mesh.box_local(trim_m, ox, oy, dx, dy, nx, ny, u_in - seg_w * 0.5, u_in + seg_w * 0.5, -0.02, 0.13, z_in - 0.04, z_in + 0.14)

    # Corner spandrel infill inside top corners so opening reads arched
    sp_w = w * 0.19
    sp_h = arch_h * 0.52
    mesh.box_local(reveal_m, ox, oy, dx, dy, nx, ny, u0, u0 + sp_w, -recess + 0.06, 0.02, z1 - sp_h, z1 + 0.02)
    mesh.box_local(reveal_m, ox, oy, dx, dy, nx, ny, u1 - sp_w, u1, -recess + 0.06, 0.02, z1 - sp_h, z1 + 0.02)

    # Impost blocks at springing line
    mesh.box_local(trim_m, ox, oy, dx, dy, nx, ny, u0 - 0.12, u0 + 0.04, -0.02, 0.14, z_spring - 0.08, z_spring + 0.08)
    mesh.box_local(trim_m, ox, oy, dx, dy, nx, ny, u1 - 0.04, u1 + 0.12, -0.02, 0.14, z_spring - 0.08, z_spring + 0.08)

    # Bold sculpted Venetian keystone
    mesh.box_local(trim_m, ox, oy, dx, dy, nx, ny, um - 0.13, um + 0.13, -0.01, 0.21, z1 - 0.06, z1 + 0.28)
    mesh.box_local(trim_m, ox, oy, dx, dy, nx, ny, um - 0.16, um + 0.16, 0.0, 0.24, z1 + 0.22, z1 + 0.30)

    # Projecting sill
    mesh.box_local(trim_m, ox, oy, dx, dy, nx, ny, u0 - 0.12, u1 + 0.12, -0.04, 0.16, z0 - 0.15, z0 + 0.02)

    # Optional classical stone Juliet balcony with balusters (Piano Nobile)
    if balustrade:
        bal_proj = 0.44
        # Moulded balcony slab & supporting corbel brackets
        mesh.box_local(trim_m, ox, oy, dx, dy, nx, ny, u0 - 0.18, u1 + 0.18, -0.02, bal_proj, z0 - 0.20, z0 + 0.02)
        for ub in (u0 - 0.06, u1 + 0.06):
            mesh.box_local(trim_m, ox, oy, dx, dy, nx, ny, ub - 0.10, ub + 0.10, 0.0, bal_proj * 0.82, z0 - 0.46, z0 - 0.20)
        # End die pedestals
        mesh.box_local(trim_m, ox, oy, dx, dy, nx, ny, u0 - 0.16, u0 + 0.04, 0.0, bal_proj - 0.02, z0 + 0.02, z0 + 0.76)
        mesh.box_local(trim_m, ox, oy, dx, dy, nx, ny, u1 - 0.04, u1 + 0.16, 0.0, bal_proj - 0.02, z0 + 0.02, z0 + 0.76)
        # Top coping rail
        mesh.box_local(trim_m, ox, oy, dx, dy, nx, ny, u0 - 0.18, u1 + 0.18, bal_proj - 0.15, bal_proj, z0 + 0.72, z0 + 0.82)
        # Turned/square stone balusters
        n_bal = max(4, int(w / 0.26))
        for k in range(n_bal):
            ub = (u0 + 0.10) + (w - 0.20) * (k + 0.5) / n_bal
            mesh.box_local(trim_m, ox, oy, dx, dy, nx, ny, ub - 0.042, ub + 0.042, bal_proj - 0.12, bal_proj - 0.03, z0 + 0.02, z0 + 0.72)

    # Optional wrought-iron ground-floor window guard railing
    if iron_railing:
        mesh.box_local('iron', ox, oy, dx, dy, nx, ny, u0 - 0.08, u1 + 0.08, 0.12, 0.17, z0 + 0.48, z0 + 0.53)
        n_bars = max(5, int(w / 0.19))
        for k in range(n_bars + 1):
            ub = u0 - 0.04 + (w + 0.08) * k / n_bars
            mesh.box_local('iron', ox, oy, dx, dy, nx, ny, ub - 0.013, ub + 0.013, 0.13, 0.16, z0 + 0.02, z0 + 0.50)


def _add_segmental_pediment_window(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z0: float, z1: float,
    glass_m: str = 'pane',
) -> None:
    """Recessed second-floor classical window crowned by a segmental (curved) stone pediment."""
    mesh.recessed_window(
        ox, oy, dx, dy, nx, ny, u0, u1, z0, z1,
        reveal_m='render_cream', frame_m='ivory', glass_m=glass_m,
        sill_m='trim', lintel_m='trim',
        recess=0.22, mullions=1, transoms=2,
        sill_proj=0.16, lintel_h=0.20, lintel_proj=0.11,
        keystone=False, pediment=None,
    )
    w = u1 - u0
    um = 0.5 * (u0 + u1)
    # Sill corbel brackets
    for ub in (u0 + 0.06, u1 - 0.06):
        mesh.box_local('trim', ox, oy, dx, dy, nx, ny, ub - 0.07, ub + 0.07, 0.0, 0.14, z0 - 0.30, z0 - 0.13)
    # Segmental pediment (stepped curved crown)
    zb = z1 + 0.20
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, u0 - 0.15, u1 + 0.15, 0.0, 0.20, zb, zb + 0.09)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, u0 - 0.06, u1 + 0.06, 0.0, 0.22, zb + 0.09, zb + 0.22)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, u0 + w * 0.12, u1 - w * 0.12, 0.0, 0.23, zb + 0.22, zb + 0.34)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, um - w * 0.22, um + w * 0.22, 0.0, 0.24, zb + 0.34, zb + 0.42)


def _add_corner_portal(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    el: float, zg_min: float, z_gf0: float, z_gf1: float,
) -> None:
    """Signature chamfered-corner arched entrance portal with enriched Ionic order & steps."""
    um = el * 0.5
    door_w = min(1.56, el - 0.68)
    u0, u1 = um - door_w * 0.5, um + door_w * 0.5
    z_door_bot = z_gf0 - 0.20
    z_door_top = z_gf1 - 0.65
    z_transom = z_door_top - 0.72
    recess = 0.38

    # Granite entrance steps descending cleanly to sloped pavement
    n_steps = 3
    step_h = (z_door_bot - (zg_min - 0.25)) / n_steps
    for s in range(n_steps):
        zs0 = (zg_min - 0.25) + s * step_h
        zs1 = zs0 + step_h + 0.02
        proj = 0.72 - s * 0.22
        mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, u0 - 0.22, u1 + 0.22, -0.05, proj, zs0, zs1)

    # Deep dark surround & double panelled entrance doors
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u0, u0 + 0.10, -recess, 0.04, z_door_bot, z_door_top)
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u1 - 0.10, u1, -recess, 0.04, z_door_bot, z_door_top)
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u0, u1, -recess, 0.04, z_transom - 0.05, z_transom + 0.05)

    # Recessed timber/bronze double doors with glazed upper panels
    gd = -recess + 0.06
    mesh.box_local('timber_dark', ox, oy, dx, dy, nx, ny, u0 + 0.10, u1 - 0.10, gd - 0.04, gd, z_door_bot, z_door_bot + 1.05)
    mesh.box_local('window_warm', ox, oy, dx, dy, nx, ny, u0 + 0.14, u1 - 0.14, gd - 0.03, gd, z_door_bot + 1.05, z_door_top - 0.06)
    # Central door stile & brass/gold door pulls
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, um - 0.045, um + 0.045, gd, gd + 0.05, z_door_bot, z_transom)
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, um - 0.14, um - 0.10, gd + 0.04, gd + 0.09, z_door_bot + 0.92, z_door_bot + 1.24)
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, um + 0.10, um + 0.14, gd + 0.04, gd + 0.09, z_door_bot + 0.92, z_door_bot + 1.24)

    # Enriched arched archivolt & oversized Venetian keystone
    r = door_w * 0.5
    arch_h = z_door_top - z_transom
    for k in range(6):
        ang_m = pi * (k + 0.5) / 6.0
        u_in = um - cos(ang_m) * (r * 0.92)
        z_in = z_transom + sin(ang_m) * arch_h
        mesh.box_local('trim', ox, oy, dx, dy, nx, ny, u_in - 0.15, u_in + 0.15, -0.02, 0.16, z_in - 0.04, z_in + 0.14)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, um - 0.16, um + 0.16, 0.0, 0.26, z_door_top - 0.06, z_door_top + 0.34)

    # Flanking rusticated Ionic engaged columns/pilasters on the chamfered corner
    for uc in (0.24, el - 0.24):
        _add_ionic_pilaster(mesh, ox, oy, dx, dy, nx, ny, uc, z_gf0 - 0.10, z_gf1, width=0.46, proj=0.26, m='trim', enriched=True)
        # Engaged cylindrical Ionic shaft detail
        cx = ox + uc * dx + 0.22 * nx
        cy = oy + uc * dy + 0.22 * ny
        mesh.cylinder('stone_warm', cx, cy, z_gf0 + 0.35, 0.17, 0.155, (z_gf1 - z_gf0) - 0.80, n=10)

    # Refined Christopher's corner fascia sign plaque above portal
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, 0.14, el - 0.14, 0.02, 0.18, z_gf1 - 0.42, z_gf1 - 0.04)
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, 0.26, el - 0.26, 0.16, 0.20, z_gf1 - 0.38, z_gf1 - 0.34)
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, 0.26, el - 0.26, 0.16, 0.20, z_gf1 - 0.12, z_gf1 - 0.08)


def _add_corner_bowed_venetian_window(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    el: float, z0: float, z1: float,
) -> None:
    """Projecting bowed Venetian (Serlian) window on the chamfered corner piano nobile."""
    um = el * 0.5
    bay_w = min(2.15, el - 0.18)
    hw = bay_w * 0.5
    proj_side = 0.34
    proj_mid = 0.58

    # Carved stone corbelled console base supporting the bowed bay
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, um - hw, um + hw, -0.02, proj_side, z0 - 0.18, z0 + 0.06)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, um - hw * 0.65, um + hw * 0.65, proj_side - 0.04, proj_mid, z0 - 0.18, z0 + 0.06)
    for ub in (um - hw * 0.72, um, um + hw * 0.72):
        mesh.box_local('trim', ox, oy, dx, dy, nx, ny, ub - 0.12, ub + 0.12, 0.0, proj_mid * 0.85, z0 - 0.52, z0 - 0.18)

    # Solid & balustraded apron below sill
    z_sill = z0 + 0.72
    mesh.box_local('render_cream', ox, oy, dx, dy, nx, ny, um - hw, um + hw, -0.02, proj_side - 0.02, z0 + 0.06, z_sill)
    mesh.box_local('render_cream', ox, oy, dx, dy, nx, ny, um - hw * 0.62, um + hw * 0.62, proj_side - 0.04, proj_mid - 0.02, z0 + 0.06, z_sill)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, um - hw - 0.04, um + hw + 0.04, -0.02, proj_side + 0.06, z_sill - 0.08, z_sill + 0.04)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, um - hw * 0.66, um + hw * 0.66, proj_side, proj_mid + 0.06, z_sill - 0.08, z_sill + 0.04)

    # Central bowed arched light + flanking narrow Venetian side lights
    z_head = z1 - 0.42
    z_side_head = z_head - 0.45
    mid_hw = hw * 0.44
    # Central window glass & sash frame at proj_mid
    mesh.box_local('window_warm', ox, oy, dx, dy, nx, ny, um - mid_hw, um + mid_hw, proj_side, proj_mid - 0.04, z_sill + 0.04, z_head)
    mesh.box_local('ivory', ox, oy, dx, dy, nx, ny, um - 0.025, um + 0.025, proj_mid - 0.05, proj_mid + 0.01, z_sill + 0.04, z_head)
    mesh.box_local('ivory', ox, oy, dx, dy, nx, ny, um - mid_hw, um + mid_hw, proj_mid - 0.05, proj_mid + 0.01, z_side_head - 0.03, z_side_head + 0.03)
    # Flanking side lights
    mesh.box_local('window_warm', ox, oy, dx, dy, nx, ny, um - hw + 0.14, um - mid_hw - 0.10, 0.0, proj_side - 0.04, z_sill + 0.04, z_side_head)
    mesh.box_local('window_warm', ox, oy, dx, dy, nx, ny, um + mid_hw + 0.10, um + hw - 0.14, 0.0, proj_side - 0.04, z_sill + 0.04, z_side_head)

    # Four slender Ionic colonnettes framing the Serlian openings
    for uc, d_col in (
        (um - hw + 0.08, proj_side),
        (um - mid_hw - 0.05, proj_mid),
        (um + mid_hw + 0.05, proj_mid),
        (um + hw - 0.08, proj_side),
    ):
        cx = ox + uc * dx + (d_col - 0.02) * nx
        cy = oy + uc * dy + (d_col - 0.02) * ny
        mesh.cylinder('trim', cx, cy, z_sill + 0.04, 0.095, 0.085, z_side_head - (z_sill + 0.04), n=10)
        mesh.box_local('trim', ox, oy, dx, dy, nx, ny, uc - 0.13, uc + 0.13, d_col - 0.14, d_col + 0.10, z_side_head - 0.04, z_side_head + 0.12)

    # Stepped bowed entablature & arched keystone crowning the Venetian window
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, um - hw - 0.05, um + hw + 0.05, -0.02, proj_side + 0.08, z_side_head + 0.10, z_head + 0.14)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, um - mid_hw - 0.12, um + mid_hw + 0.12, proj_side, proj_mid + 0.10, z_head - 0.06, z_head + 0.24)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, um - 0.14, um + 0.14, proj_mid, proj_mid + 0.18, z_head - 0.02, z_head + 0.34)


def _add_crowning_cornice_and_balustrade(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    el: float, z_cornice: float,
    pedestal_positions: list[float],
    with_modillions: bool = True,
) -> None:
    """Victorian Baroque crowning cornice with dentils, modillion brackets, and stone balustrade."""
    # Frieze & architrave band
    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, -0.04, el + 0.04, -0.02, 0.14, z_cornice - 0.36, z_cornice)
    # Stepped crowning cornice with dentils
    mesh.cornice_band(
        ox, oy, dx, dy, nx, ny, 0.0, el, z_cornice,
        m='trim', height=0.66, proj=0.58, steps=3, dentils=(el > 2.0),
    )
    # Projecting modillion brackets beneath the upper corona
    if with_modillions and el > 1.8:
        pitch = 0.72
        n_mod = max(2, int(el / pitch))
        for i in range(n_mod):
            um = (i + 0.5) * (el / n_mod)
            mesh.box_local('trim', ox, oy, dx, dy, nx, ny, um - 0.085, um + 0.085, 0.05, 0.44, z_cornice + 0.16, z_cornice + 0.40)

    # Classical stone balustrade atop cornice (z_cornice + 0.66 .. z_cornice + 1.54)
    zb0 = z_cornice + 0.66
    zb1 = zb0 + 0.88
    # Continuous plinth & top moulded coping rail
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, 0.0, el, -0.26, 0.12, zb0, zb0 + 0.18)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, -0.04, el + 0.04, -0.28, 0.16, zb1 - 0.14, zb1)

    # Solid die pedestals at bay piers and ends
    peds = sorted(set([0.22, el - 0.22] + [p for p in pedestal_positions if 0.55 < p < el - 0.55]))
    ped_hw = 0.24
    for up in peds:
        mesh.box_local('trim', ox, oy, dx, dy, nx, ny, max(0.0, up - ped_hw), min(el, up + ped_hw), -0.28, 0.14, zb0 + 0.16, zb1 - 0.12)

    # Stone balusters in spans between die pedestals
    for p_left, p_right in zip(peds, peds[1:]):
        s0 = p_left + ped_hw + 0.06
        s1 = p_right - ped_hw - 0.06
        span = s1 - s0
        if span < 0.28:
            continue
        n_bal = max(2, int(span / 0.28))
        for k in range(n_bal):
            ub = s0 + span * (k + 0.5) / n_bal
            mesh.box_local('trim', ox, oy, dx, dy, nx, ny, ub - 0.045, ub + 0.045, -0.14, 0.02, zb0 + 0.18, zb1 - 0.14)


def _add_roof_lantern(
    mesh: ArchMesh, cx: float, cy: float, z_base: float,
    length: float, width: float, height: float, ang: float,
) -> None:
    """Glazed Victorian hipped skylight lantern with lead curb and iron mullions."""
    # Lead-clad curb
    curb_h = 0.26
    mesh.block('lead', cx, cy, z_base, length, width, curb_h, ang)
    # Glazed hipped lantern frustum (4 sloped skylight faces + ridge cap)
    c, s = cos(ang), sin(ang)
    hl, hw = length * 0.47, width * 0.47
    rl, rw = length * 0.26, width * 0.06
    z0 = z_base + curb_h
    z1 = z_base + height

    def pt(u, v, z):
        return (cx + u * c - v * s, cy + u * s + v * c, z)

    b0, b1, b2, b3 = pt(-hl, -hw, z0), pt(hl, -hw, z0), pt(hl, hw, z0), pt(-hl, hw, z0)
    t0, t1, t2, t3 = pt(-rl, -rw, z1), pt(rl, -rw, z1), pt(rl, rw, z1), pt(-rl, rw, z1)
    mesh.quad('skylight', b0, b1, t1, t0)
    mesh.quad('skylight', b1, b2, t2, t1)
    mesh.quad('skylight', b2, b3, t3, t2)
    mesh.quad('skylight', b3, b0, t0, t3)
    mesh.quad('lead', t0, t1, t2, t3)
    # Iron glazing bars along the length
    for k in range(-2, 3):
        uk = k * (hl * 0.38)
        mesh.block('iron', cx + uk * c, cy + uk * s, z0, 0.055, width * 0.94, height - curb_h - 0.04, ang)
    # Decorative ridge cresting
    mesh.block('iron', cx, cy, z1, rl * 2.05, 0.09, 0.11, ang)


def build_refined(spec: dict) -> list:
    """Construct the refined 3D mesh payload for Christopher's (18 Wellington Street, OSM 196657752)."""
    mesh = ArchMesh(spec['label'])

    poly_data = spec['polygons'][0]
    ext_coords = [(float(p[0]), float(p[1])) for p in poly_data['exterior']]
    poly = sh.orient_polygons(Polygon(ext_coords))
    edges = poly_data['edges']

    # Vertical datum levels (calibrated to z_ground_min=16.01, z_ground_max=17.06,
    # z_current_max=38.29, lidar_p75=37.60, lidar_p95=38.47)
    z_base = float(spec['z_ground_min']) - 0.60   # 15.41 m (grounded cleanly below lowest street)
    z_plinth_top = 17.45                           # Top of dark granite basement plinth
    z_gf0 = z_plinth_top                           # 17.45 m
    z_gf1 = 22.15                                  # 22.15 m (4.70m rusticated ground storey)
    z_f1_0 = 22.55                                 # 22.55 m (piano nobile floor datum)
    z_f1_1 = 27.15                                 # 27.15 m (4.60m grand piano nobile)
    z_f2_0 = 27.45                                 # 27.45 m (second floor datum)
    z_f2_1 = 31.35                                 # 31.35 m (3.90m pedimented second floor)
    z_f3_0 = 31.55                                 # 31.55 m (third floor attic tier datum)
    z_f3_1 = 34.45                                 # 34.45 m (2.90m upper classical storey)
    z_cornice = 34.39                              # Crowning cornice base (top at 35.05m)
    z_eave = 35.05                                 # Mansard eave & balustrade base
    z_mansard_top = 37.65                          # Flat lead roof deck (~lidar_p75=37.60)

    # 1. Recessed watertight inner backing core (inset 0.24m) so all window openings are true 3D recesses
    core_poly = sh.orient_polygons(poly.buffer(-0.24, join_style=2))
    mesh.extrude_polygon_walls('stone_dark', core_poly, z_base, z_plinth_top)
    mesh.extrude_polygon_walls('stock', core_poly, z_plinth_top, z_eave)

    # 2. Classify edges:
    #    - Street frontages: Edge 0 (Wellington St, ~10.6m), Edge 1 (Corner, ~2.45m), Edge 2 (Exeter St, ~24.3m)
    #    - Rear courtyard wall: Edge 4 (~13.5m, non-party, street_dist > 14m)
    #    - Party walls: Edge 3 (~10.5m) and Edge 5 (~17.0m)
    dormer_specs: list[tuple[float, float, float, float, float, float, float]] = []

    for idx, edge in enumerate(edges):
        ox, oy = float(edge['p0'][0]), float(edge['p0'][1])
        dx, dy = float(edge['dir'][0]), float(edge['dir'][1])
        nx, ny = float(edge['normal'][0]), float(edge['normal'][1])
        el = float(edge['length'])
        zg0 = float(edge['z_ground_0'])
        zg1 = float(edge['z_ground_1'])

        if edge['is_party_wall']:
            # Clean flush London stock brick party wall (no windows, no protruding cornices)
            mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, 0.0, el, -0.25, 0.0, z_base, z_plinth_top)
            mesh.box_local('stock', ox, oy, dx, dy, nx, ny, 0.0, el, -0.25, 0.0, z_plinth_top, z_eave)
            continue

        is_corner = (el < 4.0 and float(edge.get('street_dist', 99.0)) < 10.0)
        is_street = (float(edge.get('street_dist', 99.0)) < 10.0)

        # Grounded dark granite basement plinth & water-table moulding (adapts to street slope)
        plinth_proj = 0.10 if is_street else 0.06
        mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, -0.02, el + 0.02, -0.25, plinth_proj, z_base, z_plinth_top - 0.16)
        mesh.box_local('stone_dark', ox, oy, dx, dy, nx, ny, -0.03, el + 0.03, -0.25, plinth_proj + 0.05, z_plinth_top - 0.16, z_plinth_top)

        if is_corner:
            # --- SIGNATURE CHAMFERED CORNER (WELLINGTON ST / EXETER ST) ---
            # Pierced wall bands around corner portal & upper windows
            um = el * 0.5
            door_hw = min(0.78, el * 0.34)
            _add_wall_with_openings(
                mesh, 'stone_warm', ox, oy, dx, dy, nx, ny, el, z_gf0, z_gf1,
                [(um - door_hw, um + door_hw, z_gf0 - 0.20, z_gf1 - 0.65)],
            )
            _add_corner_portal(mesh, ox, oy, dx, dy, nx, ny, el, min(zg0, zg1), z_gf0, z_gf1)

            # First-floor entablature
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, el, z_gf1 - 0.06, m='trim', height=0.46, proj=0.38, steps=3, dentils=False)

            # Piano nobile: solid backing + projecting bowed Venetian (Serlian) window
            mesh.box_local('render_cream', ox, oy, dx, dy, nx, ny, 0.0, el, -0.25, 0.0, z_f1_0, z_f1_1)
            _add_corner_bowed_venetian_window(mesh, ox, oy, dx, dy, nx, ny, el, z_f1_0, z_f1_1)

            # Second-floor string course
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, el, z_f1_1 - 0.08, m='trim', height=0.38, proj=0.26, steps=2, dentils=False)

            # Second floor: focal segmental-pedimented window flanked by pilasters
            w2_hw = min(0.62, el * 0.27)
            _add_wall_with_openings(
                mesh, 'render_cream', ox, oy, dx, dy, nx, ny, el, z_f2_0, z_f2_1,
                [(um - w2_hw, um + w2_hw, z_f2_0 + 0.52, z_f2_1 - 0.92)],
            )
            _add_segmental_pediment_window(mesh, ox, oy, dx, dy, nx, ny, um - w2_hw, um + w2_hw, z_f2_0 + 0.52, z_f2_1 - 0.92)
            for uc in (0.20, el - 0.20):
                _add_ionic_pilaster(mesh, ox, oy, dx, dy, nx, ny, uc, z_f2_0, z_f2_1, width=0.36, proj=0.16, enriched=False)

            # Third-floor sill belt
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, el, z_f2_1 - 0.06, m='trim', height=0.26, proj=0.18, steps=2, dentils=False)

            # Third floor attic window
            w3_hw = min(0.56, el * 0.25)
            _add_wall_with_openings(
                mesh, 'render_cream', ox, oy, dx, dy, nx, ny, el, z_f3_0, z_eave,
                [(um - w3_hw, um + w3_hw, z_f3_0 + 0.42, z_f3_1 - 0.56)],
            )
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny, um - w3_hw, um + w3_hw, z_f3_0 + 0.42, z_f3_1 - 0.56,
                reveal_m='render_cream', frame_m='ivory', glass_m='pane',
                sill_m='trim', lintel_m='trim', recess=0.20, mullions=1, transoms=1,
                sill_proj=0.14, lintel_h=0.18, lintel_proj=0.09, keystone=True,
            )
            for uc in (0.20, el - 0.20):
                mesh.pilaster(ox, oy, dx, dy, nx, ny, uc, z_f3_0, z_cornice - 0.32, width=0.34, proj=0.14, m='trim', base_h=0.22, cap_h=0.24)

            # Crowning cornice & balustrade on corner
            _add_crowning_cornice_and_balustrade(mesh, ox, oy, dx, dy, nx, ny, el, z_cornice, [0.22, el - 0.22], with_modillions=True)
            dormer_specs.append((ox, oy, dx, dy, nx, ny, um))
            continue

        if is_street:
            # --- MAIN STREET ELEVATIONS: WELLINGTON STREET (3 bays) & EXETER STREET (7 bays) ---
            n_bays = 3 if el < 15.0 else 7
            end_margin = 0.62
            bay_step = (el - 2.0 * end_margin) / n_bays
            bay_centers = [end_margin + (bi + 0.5) * bay_step for bi in range(n_bays)]
            pier_positions = [end_margin * 0.5] + [end_margin + bi * bay_step for bi in range(1, n_bays)] + [el - end_margin * 0.5]

            # Ground floor openings (tall arched windows, plus arched side doorway on easternmost Exeter St bay)
            gf_win_w = min(1.88, bay_step * 0.58)
            gf_ops = []
            for bi, uc in enumerate(bay_centers):
                is_side_door = (n_bays == 7 and bi == 6)
                wz0 = z_gf0 - 0.15 if is_side_door else z_gf0 + 0.58
                wz1 = z_gf1 - 0.72
                gf_ops.append((uc - gf_win_w * 0.5, uc + gf_win_w * 0.5, wz0, wz1))
            _add_wall_with_openings(mesh, 'stone_warm', ox, oy, dx, dy, nx, ny, el, z_gf0, z_gf1, gf_ops)

            # Rusticated piers between ground-floor openings
            u_prev = 0.0
            for u0, u1, _, _ in gf_ops:
                _add_rustication_pier(mesh, ox, oy, dx, dy, nx, ny, u_prev + 0.04, u0 - 0.04, z_gf0 + 0.04, z_gf1 - 0.22)
                u_prev = u1
            _add_rustication_pier(mesh, ox, oy, dx, dy, nx, ny, u_prev + 0.04, el - 0.04, z_gf0 + 0.04, z_gf1 - 0.22)

            # Ground floor windows / side portal & Ionic pilasters
            for bi, (u0, u1, wz0, wz1) in enumerate(gf_ops):
                is_side_door = (n_bays == 7 and bi == 6)
                if is_side_door:
                    _add_arched_window(
                        mesh, ox, oy, dx, dy, nx, ny, u0, u1, wz0, wz1,
                        glass_m='timber_dark', frame_m='shopfront_dark',
                        reveal_m='stone_warm', trim_m='trim',
                        recess=0.28, mullions=1, transoms=1, balustrade=False, iron_railing=False,
                    )
                else:
                    _add_arched_window(
                        mesh, ox, oy, dx, dy, nx, ny, u0, u1, wz0, wz1,
                        glass_m='window_warm', frame_m='shopfront_dark',
                        reveal_m='stone_warm', trim_m='trim',
                        recess=0.24, mullions=1, transoms=2, balustrade=False, iron_railing=True,
                    )
            for up in pier_positions:
                _add_ionic_pilaster(mesh, ox, oy, dx, dy, nx, ny, up, z_gf0, z_gf1 - 0.08, width=0.52, proj=0.18, m='trim', enriched=True)

            # First-floor entablature / string course
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, el, z_gf1 - 0.06, m='trim', height=0.46, proj=0.36, steps=3, dentils=False)

            # Piano Nobile (First Floor): round-arched Venetian Renaissance windows + Juliet balconies + pilasters
            f1_win_w = min(1.76, bay_step * 0.54)
            f1_ops = [(uc - f1_win_w * 0.5, uc + f1_win_w * 0.5, z_f1_0 + 0.56, z_f1_1 - 0.68) for uc in bay_centers]
            _add_wall_with_openings(mesh, 'render_cream', ox, oy, dx, dy, nx, ny, el, z_f1_0, z_f1_1, f1_ops)
            for u0, u1, wz0, wz1 in f1_ops:
                _add_arched_window(
                    mesh, ox, oy, dx, dy, nx, ny, u0, u1, wz0, wz1,
                    glass_m='window_warm', frame_m='ivory',
                    reveal_m='render_cream', trim_m='trim',
                    recess=0.22, mullions=1, transoms=2, balustrade=True, iron_railing=False,
                )
            for up in pier_positions:
                _add_ionic_pilaster(mesh, ox, oy, dx, dy, nx, ny, up, z_f1_0, z_f1_1 - 0.06, width=0.54, proj=0.20, m='trim', enriched=True)

            # Second-floor string course
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, el, z_f1_1 - 0.08, m='trim', height=0.38, proj=0.26, steps=2, dentils=False)

            # Second Floor: alternating triangular & segmental pedimented sash windows
            f2_win_w = min(1.56, bay_step * 0.48)
            f2_ops = [(uc - f2_win_w * 0.5, uc + f2_win_w * 0.5, z_f2_0 + 0.52, z_f2_1 - 0.92) for uc in bay_centers]
            _add_wall_with_openings(mesh, 'render_cream', ox, oy, dx, dy, nx, ny, el, z_f2_0, z_f2_1, f2_ops)
            for bi, (u0, u1, wz0, wz1) in enumerate(f2_ops):
                if bi % 2 == 0:
                    mesh.recessed_window(
                        ox, oy, dx, dy, nx, ny, u0, u1, wz0, wz1,
                        reveal_m='render_cream', frame_m='ivory', glass_m='pane',
                        sill_m='trim', lintel_m='trim',
                        recess=0.22, mullions=1, transoms=2,
                        sill_proj=0.16, lintel_h=0.20, lintel_proj=0.11,
                        keystone=False, pediment='triangular',
                    )
                    # Sill corbel brackets
                    for ub in (u0 + 0.06, u1 - 0.06):
                        mesh.box_local('trim', ox, oy, dx, dy, nx, ny, ub - 0.07, ub + 0.07, 0.0, 0.14, wz0 - 0.30, wz0 - 0.13)
                else:
                    _add_segmental_pediment_window(mesh, ox, oy, dx, dy, nx, ny, u0, u1, wz0, wz1, glass_m='pane')
            for up in pier_positions:
                _add_ionic_pilaster(mesh, ox, oy, dx, dy, nx, ny, up, z_f2_0, z_f2_1 - 0.04, width=0.46, proj=0.16, m='trim', enriched=False)

            # Third-floor sill belt
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, el, z_f2_1 - 0.06, m='trim', height=0.26, proj=0.18, steps=2, dentils=False)

            # Third Floor (Upper Classical / Attic Tier)
            f3_win_w = min(1.42, bay_step * 0.44)
            f3_ops = [(uc - f3_win_w * 0.5, uc + f3_win_w * 0.5, z_f3_0 + 0.42, z_f3_1 - 0.56) for uc in bay_centers]
            _add_wall_with_openings(mesh, 'render_cream', ox, oy, dx, dy, nx, ny, el, z_f3_0, z_eave, f3_ops)
            for u0, u1, wz0, wz1 in f3_ops:
                mesh.recessed_window(
                    ox, oy, dx, dy, nx, ny, u0, u1, wz0, wz1,
                    reveal_m='render_cream', frame_m='ivory', glass_m='pane',
                    sill_m='trim', lintel_m='trim',
                    recess=0.20, mullions=1, transoms=1,
                    sill_proj=0.14, lintel_h=0.18, lintel_proj=0.09,
                    keystone=True, pediment=None,
                )
            for up in pier_positions:
                mesh.pilaster(ox, oy, dx, dy, nx, ny, up, z_f3_0, z_cornice - 0.32, width=0.42, proj=0.14, m='trim', base_h=0.22, cap_h=0.24)

            # Crowning cornice (dentils + modillions) & classical stone balustrade
            _add_crowning_cornice_and_balustrade(mesh, ox, oy, dx, dy, nx, ny, el, z_cornice, pier_positions, with_modillions=True)

            # Register mansard dormers aligned with the bays
            for uc in bay_centers:
                dormer_specs.append((ox, oy, dx, dy, nx, ny, uc))
            continue

        # --- REAR / COURTYARD ELEVATION (Edge 4: London stock brick with recessed sash windows) ---
        n_bays = max(3, int(el / 3.1))
        end_margin = 0.85
        bay_step = (el - 2.0 * end_margin) / n_bays
        bay_centers = [end_margin + (bi + 0.5) * bay_step for bi in range(n_bays)]
        r_win_w = min(1.36, bay_step * 0.46)

        floor_bands = [
            (z_gf0, z_gf1, z_gf0 + 0.75, z_gf1 - 0.70),
            (z_gf1, z_f1_1, z_f1_0 + 0.65, z_f1_1 - 0.65),
            (z_f1_1, z_f2_1, z_f2_0 + 0.55, z_f2_1 - 0.65),
            (z_f2_1, z_eave, z_f3_0 + 0.45, z_f3_1 - 0.55),
        ]
        for z_lo, z_hi, wz0, wz1 in floor_bands:
            ops = [(uc - r_win_w * 0.5, uc + r_win_w * 0.5, wz0, wz1) for uc in bay_centers]
            _add_wall_with_openings(mesh, 'stock', ox, oy, dx, dy, nx, ny, el, z_lo, z_hi, ops)
            for u0, u1, oz0, oz1 in ops:
                mesh.recessed_window(
                    ox, oy, dx, dy, nx, ny, u0, u1, oz0, oz1,
                    reveal_m='stock', frame_m='ivory', glass_m='pane',
                    sill_m='trim', lintel_m='trim',
                    recess=0.18, mullions=1, transoms=1,
                    sill_proj=0.11, lintel_h=0.18, lintel_proj=0.06,
                    keystone=False, pediment=None,
                )
        # Simple rear stone string course & brick/stone parapet coping
        mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, el, z_gf1 - 0.05, m='trim', height=0.22, proj=0.12, steps=1, dentils=False)
        mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, el, z_eave - 0.24, m='trim', height=0.24, proj=0.16, steps=2, dentils=False)
        mesh.box_local('stock', ox, oy, dx, dy, nx, ny, 0.0, el, -0.28, 0.02, z_eave, z_eave + 0.58)
        mesh.box_local('trim', ox, oy, dx, dy, nx, ny, -0.02, el + 0.02, -0.32, 0.06, z_eave + 0.58, z_eave + 0.70)

    # 3. Steep dark Welsh slate mansard roof & lead flat deck
    inner_roof = mesh.mansard_roof(
        poly, z_eave=z_eave, z_top=z_mansard_top, inset=1.55,
        slope_m='slate_dark', cap_m='lead', parapet_m='stock', parapet_h=0.42,
    )

    # 4. Lead-cheeked mansard dormer windows emerging from the sloped street mansard faces
    for ox, oy, dx, dy, nx, ny, uc in dormer_specs:
        # Offset origin inward by 0.68m along -normal so dormer emerges authentically from the mansard slope
        dox = ox - 0.68 * nx
        doy = oy - 0.68 * ny
        mesh.dormer_window(
            dox, doy, dx, dy, nx, ny, uc,
            z0=z_eave + 0.35, width=1.28, height=1.62, depth=1.25,
            cheek_m='lead', frame_m='ivory', glass_m='pane', roof_m='lead',
        )

    # 5. Roofscape details on inner lead flat deck: standing seams, glazed skylight lantern & chimneys
    # Main axis orientation aligned with Exeter Street (Edge 2)
    ex_edge = edges[2]
    roof_ang = atan2(float(ex_edge['dir'][1]), float(ex_edge['dir'][0]))
    rc = inner_roof.centroid
    cx, cy = float(rc.x), float(rc.y)

    # Central Victorian glazed roof lantern illuminating the oval stairwell & upper hall
    _add_roof_lantern(mesh, cx, cy, z_mansard_top, length=5.2, width=2.8, height=0.78, ang=roof_ang)

    # Subtle lead standing-seam roof ridges across the flat deck
    ca, sa = cos(roof_ang), sin(roof_ang)
    for off_u in (-6.0, -3.5, 3.5, 6.0):
        px = cx + off_u * ca
        py = cy + off_u * sa
        if inner_roof.contains(sh.Point(px, py)):
            mesh.block('lead', px, py, z_mansard_top, 0.09, 3.6, 0.08, roof_ang)

    # Three Victorian London stock brick chimney stacks with stone caps & terracotta pots along party walls
    # Positioned safely inside Party Wall 3 (East) and Party Wall 5 (North-West)
    for edge_idx, fracs, n_pots in ((3, (0.35, 0.72), 4), (5, (0.32, 0.68), 4)):
        pe = edges[edge_idx]
        pox, poy = float(pe['p0'][0]), float(pe['p0'][1])
        pdx, pdy = float(pe['dir'][0]), float(pe['dir'][1])
        pnx, pny = float(pe['normal'][0]), float(pe['normal'][1])
        pel = float(pe['length'])
        pang = atan2(pdy, pdx)
        for frac in fracs:
            u = pel * frac
            # Offset inward by 0.95m from party wall so stack sits solidly on roof without overhang
            sx = pox + u * pdx - 0.95 * pnx
            sy = poy + u * pdy - 0.95 * pny
            if poly.contains(sh.Point(sx, sy)):
                mesh.chimney_stack(
                    sx, sy, z_eave + 0.20,
                    l=2.10, w=0.82, h=2.65, ang=pang,
                    body_m='stock', cap_m='trim', pot_m='terracotta', n_pots=n_pots,
                )

    return mesh.to_payload()
