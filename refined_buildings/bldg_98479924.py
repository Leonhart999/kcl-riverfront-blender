"""High-detail architectural 3D model for Building #41 (OSM ID: 98479924).

Real landmark: IET London: Savoy Place (2 Savoy Place, Victoria Embankment, WC2R 0BL).
Originally built 1886-1889 as the Medical Examination Hall by Stephen Salter and
H. Percy Adams; adapted 1909 by H. Percy Adams & Charles Holden; extended with an
upper storey and redesigned entrance in the late 1950s by Adams, Holden & Pearson;
and refurbished in 2015 by Pringle Richards Sharratt with the glazed rooftop
Johnson Roof Terrace & Riverside Room overlooking the River Thames.

Style: Victorian/Edwardian red brick & Portland stone riverside palace with a
rusticated Portland stone ground storey on a dark granite plinth, projecting corner
pavilions with bold Portland stone quoins, a grand central portico and crowning
pedimented gable facing Victoria Embankment, tall arched & pedimented windows,
steep dark slate roof with dormers and tall brick/stone chimneys, and the modern
glazed Johnson Roof Terrace pavilion on the south roof deck.
"""
from __future__ import annotations

from math import atan2, cos, pi, sin
import shapely as sh
import shapely.geometry as sg

from refined_buildings.common import ArchMesh


def _edge_frame(edge: dict) -> tuple[float, float, float, float, float, float, float]:
    """Return (ox, oy, dx, dy, nx, ny, length) for a polygon edge."""
    p0 = edge['p0']
    ox, oy = float(p0[0]), float(p0[1])
    dx, dy = float(edge['dir'][0]), float(edge['dir'][1])
    nx, ny = float(edge['normal'][0]), float(edge['normal'][1])
    length = float(edge['length'])
    return ox, oy, dx, dy, nx, ny, length


def _build_pier_spandrel_wall(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    length: float,
    z0: float, z1: float,
    openings: list[tuple[float, float, float, float]],
    wall_m: str = 'brick_red',
    wall_depth: float = 0.30,
    d_out: float = 0.0,
    u_start: float = 0.0,
    u_end: float | None = None,
) -> None:
    """Build a solid outer wall layer (d = d_out - wall_depth .. d_out) pierced by 3D openings."""
    ue = length if u_end is None else u_end
    if ue <= u_start + 1e-4 or z1 <= z0 + 1e-4:
        return
    d_in = d_out - wall_depth

    clipped: list[tuple[float, float, float, float]] = []
    for u0, u1, wz0, wz1 in openings:
        cu0, cu1 = max(u_start, u0), min(ue, u1)
        cz0, cz1 = max(z0, wz0), min(z1, wz1)
        if cu1 > cu0 + 1e-4 and cz1 > cz0 + 1e-4:
            clipped.append((cu0, cu1, cz0, cz1))

    if not clipped:
        mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny, u_start, ue, d_in, d_out, z0, z1)
        return

    bands: dict[tuple[float, float], list[tuple[float, float]]] = {}
    for u0, u1, wz0, wz1 in clipped:
        key = (round(wz0, 3), round(wz1, 3))
        bands.setdefault(key, []).append((u0, u1))

    sorted_bands = sorted(bands.items(), key=lambda kv: kv[0][0])
    cur_z = z0
    for (wz0, wz1), spans in sorted_bands:
        if wz0 > cur_z + 1e-4:
            mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny, u_start, ue, d_in, d_out, cur_z, wz0)
        spans_sorted = sorted(spans, key=lambda s: s[0])
        cur_u = u_start
        for u0, u1 in spans_sorted:
            if u0 > cur_u + 1e-4:
                mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny, cur_u, u0, d_in, d_out, wz0, wz1)
            cur_u = max(cur_u, u1)
        if cur_u < ue - 1e-4:
            mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny, cur_u, ue, d_in, d_out, wz0, wz1)
        cur_z = max(cur_z, wz1)

    if cur_z < z1 - 1e-4:
        mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny, u_start, ue, d_in, d_out, cur_z, z1)


def _add_rustication_courses(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z0: float, z1: float,
    d_base: float = 0.0, proj: float = 0.08, course_h: float = 0.44,
    m: str = 'stone_warm',
) -> None:
    """Add horizontal rusticated Portland stone ashlar bands across a ground-floor pier or wall span."""
    if u1 - u0 < 0.20 or z1 - z0 < 0.40:
        return
    z = z0 + 0.06
    while z + 0.20 < z1 - 0.08:
        bh = min(course_h * 0.80, z1 - 0.06 - z)
        mesh.box_local(m, ox, oy, dx, dy, nx, ny, u0, u1, d_base - 0.01, d_base + proj, z, z + bh)
        z += course_h


def _add_stone_quoins(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u_edge: float, inward_sign: float, z0: float, z1: float,
    d_base: float = 0.0, proj: float = 0.11,
    short_w: float = 0.48, long_w: float = 0.82, course_h: float = 0.46,
    m: str = 'stone',
) -> None:
    """Build alternating long-and-short Portland stone corner quoins up a brick elevation."""
    z = z0 + 0.04
    idx = 0
    while z + 0.22 < z1 - 0.04:
        w = long_w if (idx % 2 == 0) else short_w
        bh = min(course_h * 0.84, z1 - 0.04 - z)
        if inward_sign > 0:
            ua, ub = u_edge - 0.04, u_edge + w
        else:
            ua, ub = u_edge - w, u_edge + 0.04
        mesh.box_local(m, ox, oy, dx, dy, nx, ny, ua, ub, d_base - 0.02, d_base + proj, z, z + bh)
        z += course_h
        idx += 1


def _arched_recessed_window(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z0: float, z1: float,
    d_out: float = 0.0,
    reveal_m: str = 'trim',
    frame_m: str = 'ivory',
    glass_m: str = 'pane',
    sill_m: str = 'trim',
    arch_m: str = 'stone',
    recess: float = 0.26,
    mullions: int = 1,
    transoms: int = 2,
    balcony: bool = False,
    stone_balustrade: bool = False,
) -> None:
    """Build a tall Victorian/Edwardian round-arched recessed window with stone voussoirs and keystone."""
    w = u1 - u0
    h = z1 - z0
    if w < 0.55 or h < 0.90:
        return
    um = 0.5 * (u0 + u1)
    hw = 0.5 * w
    arch_r = min(hw, h * 0.28)
    z_spring = z1 - arch_r

    # 1. Jambs, sill reveal, and stepped arched reveal spandrels
    jt = min(0.09, w * 0.08)
    d_in = d_out - recess
    mesh.box_local(reveal_m, ox, oy, dx, dy, nx, ny, u0, u0 + jt, d_in, d_out + 0.03, z0, z1)
    mesh.box_local(reveal_m, ox, oy, dx, dy, nx, ny, u1 - jt, u1, d_in, d_out + 0.03, z0, z1)
    mesh.box_local(reveal_m, ox, oy, dx, dy, nx, ny, u0, u1, d_in, d_out + 0.03, z0, z0 + jt)

    # Stepped spandrel corners forming the semicircular arch opening
    n_arc = 5
    for k in range(n_arc):
        t0 = k / n_arc
        t1 = (k + 1) / n_arc
        ang = pi * 0.5 * (t0 + t1) * 0.5
        za = z_spring + arch_r * sin(pi * 0.5 * t0)
        zb = z_spring + arch_r * sin(pi * 0.5 * t1)
        span_in = hw * cos(ang)
        if hw - span_in > 0.04:
            mesh.box_local(arch_m, ox, oy, dx, dy, nx, ny, u0, um - span_in, d_in, d_out + 0.05, za, zb)
            mesh.box_local(arch_m, ox, oy, dx, dy, nx, ny, um + span_in, u1, d_in, d_out + 0.05, za, zb)

    # 2. Recessed glazing plane
    gd = d_in + 0.04
    mesh.box_local(glass_m, ox, oy, dx, dy, nx, ny, u0 + jt * 0.7, u1 - jt * 0.7, gd - 0.03, gd, z0 + jt * 0.7, z1 - jt * 0.5)

    # 3. Mullions, transoms, and semicircular impost/fanlight bar
    fd0, fd1 = gd, gd + 0.055
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, u0 + jt, u1 - jt, fd0, fd1, z_spring - 0.035, z_spring + 0.035)
    for i in range(1, mullions + 1):
        u_m = u0 + w * i / (mullions + 1)
        mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, u_m - 0.026, u_m + 0.026, fd0, fd1, z0 + jt, z1 - jt * 0.6)
    for j in range(1, transoms + 1):
        z_m = z0 + (z_spring - z0) * j / (transoms + 1)
        mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, u0 + jt, u1 - jt, fd0, fd1, z_m - 0.025, z_m + 0.025)

    # 4. Projecting Portland stone sill with console brackets
    mesh.box_local(sill_m, ox, oy, dx, dy, nx, ny, u0 - 0.12, u1 + 0.12, d_out - 0.04, d_out + 0.18, z0 - 0.16, z0 + 0.03)
    mesh.box_local(sill_m, ox, oy, dx, dy, nx, ny, u0 - 0.06, u0 + 0.12, d_out - 0.02, d_out + 0.14, z0 - 0.34, z0 - 0.16)
    mesh.box_local(sill_m, ox, oy, dx, dy, nx, ny, u1 - 0.12, u1 + 0.06, d_out - 0.02, d_out + 0.14, z0 - 0.34, z0 - 0.16)

    # 5. Projecting stone impost blocks + stepped archivolts + bold keystone
    mesh.box_local(arch_m, ox, oy, dx, dy, nx, ny, u0 - 0.14, u0 + 0.06, d_out - 0.02, d_out + 0.13, z_spring - 0.08, z_spring + 0.08)
    mesh.box_local(arch_m, ox, oy, dx, dy, nx, ny, u1 - 0.06, u1 + 0.14, d_out - 0.02, d_out + 0.13, z_spring - 0.08, z_spring + 0.08)
    # Arch crown ring
    mesh.box_local(arch_m, ox, oy, dx, dy, nx, ny, u0 - 0.10, u1 + 0.10, d_out - 0.02, d_out + 0.10, z1, z1 + 0.16)
    # Prominent Portland stone keystone
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, um - 0.14, um + 0.14, d_out, d_out + 0.19, z1 - 0.10, z1 + 0.28)

    # 6. Optional stone or iron balcony
    if stone_balustrade:
        bd = 0.56
        mesh.box_local('trim', ox, oy, dx, dy, nx, ny, u0 - 0.18, u1 + 0.18, d_out - 0.02, d_out + bd, z0 - 0.20, z0 + 0.02)
        mesh.box_local('trim', ox, oy, dx, dy, nx, ny, u0 - 0.16, u1 + 0.16, d_out + bd - 0.14, d_out + bd, z0 + 0.78, z0 + 0.90)
        mesh.box_local('trim', ox, oy, dx, dy, nx, ny, u0 - 0.16, u0 + 0.04, d_out, d_out + bd, z0 + 0.02, z0 + 0.90)
        mesh.box_local('trim', ox, oy, dx, dy, nx, ny, u1 - 0.04, u1 + 0.16, d_out, d_out + bd, z0 + 0.02, z0 + 0.90)
        nb = max(4, int(w / 0.24))
        for k in range(nb):
            ub = u0 + 0.08 + (w - 0.16) * (k + 0.5) / nb
            mesh.box_local('trim', ox, oy, dx, dy, nx, ny, ub - 0.04, ub + 0.04, d_out + bd - 0.12, d_out + bd - 0.02, z0 + 0.02, z0 + 0.78)
    elif balcony:
        mesh.box_local('trim', ox, oy, dx, dy, nx, ny, u0 - 0.14, u1 + 0.14, d_out - 0.02, d_out + 0.44, z0 - 0.16, z0 + 0.02)
        mesh.box_local('iron', ox, oy, dx, dy, nx, ny, u0 - 0.12, u1 + 0.12, d_out + 0.36, d_out + 0.42, z0 + 0.86, z0 + 0.92)
        nb = max(5, int(w / 0.20))
        for k in range(nb + 1):
            ub = (u0 - 0.08) + (w + 0.16) * k / nb
            mesh.box_local('iron', ox, oy, dx, dy, nx, ny, ub - 0.015, ub + 0.015, d_out + 0.37, d_out + 0.41, z0 + 0.02, z0 + 0.88)


def _add_parapet_balustrade(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z_eave: float, parapet_h: float = 0.90,
    d_out: float = 0.0, m: str = 'trim',
) -> None:
    """Build a classical Portland stone balustraded parapet divided by solid dies."""
    if u1 - u0 < 0.6:
        return
    mesh.box_local(m, ox, oy, dx, dy, nx, ny, u0, u1, d_out - 0.38, d_out + 0.08, z_eave, z_eave + 0.20)
    mesh.box_local(m, ox, oy, dx, dy, nx, ny, u0 - 0.04, u1 + 0.04, d_out - 0.40, d_out + 0.12, z_eave + parapet_h - 0.16, z_eave + parapet_h)

    span = u1 - u0
    n_sec = max(1, int(round(span / 4.6)))
    sec_w = span / n_sec
    die_w = 0.50

    for i in range(n_sec + 1):
        ud = u0 + i * sec_w
        da = max(u0, ud - die_w * 0.5)
        db = min(u1, ud + die_w * 0.5)
        mesh.box_local(m, ox, oy, dx, dy, nx, ny, da, db, d_out - 0.38, d_out + 0.10, z_eave + 0.18, z_eave + parapet_h + 0.08)

    for i in range(n_sec):
        ia = u0 + i * sec_w + die_w * 0.5 + 0.08
        ib = u0 + (i + 1) * sec_w - die_w * 0.5 - 0.08
        if ib > ia + 0.35:
            nb = max(3, int((ib - ia) / 0.28))
            for k in range(nb):
                ub = ia + (ib - ia) * (k + 0.5) / nb
                mesh.box_local(m, ox, oy, dx, dy, nx, ny, ub - 0.048, ub + 0.048, d_out - 0.24, d_out - 0.06, z_eave + 0.20, z_eave + parapet_h - 0.16)


def _add_pedimented_gable(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    uc: float, width: float, z_base: float, height: float,
    d_out: float = 0.0,
    wall_m: str = 'brick_red', trim_m: str = 'stone',
    has_window: bool = True,
) -> None:
    """Build a Victorian/Edwardian stepped classical pedimented attic gable rising above the cornice."""
    hw = width * 0.5
    z_mid = z_base + height * 0.52

    # Lower rectangular attic wall + flanking stone scroll piers
    mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny, uc - hw, uc + hw, d_out - 0.52, d_out + 0.06, z_base, z_mid)
    mesh.box_local(trim_m, ox, oy, dx, dy, nx, ny, uc - hw - 0.10, uc - hw + 0.52, d_out - 0.54, d_out + 0.18, z_base, z_mid + 0.12)
    mesh.box_local(trim_m, ox, oy, dx, dy, nx, ny, uc + hw - 0.52, uc + hw + 0.10, d_out - 0.54, d_out + 0.18, z_base, z_mid + 0.12)

    if has_window and width >= 3.2:
        ww = min(1.75, width * 0.32)
        mesh.box_local('pane', ox, oy, dx, dy, nx, ny, uc - ww * 0.5, uc + ww * 0.5, d_out - 0.06, d_out + 0.08, z_base + 0.32, z_mid - 0.12)
        mesh.box_local('ivory', ox, oy, dx, dy, nx, ny, uc - 0.03, uc + 0.03, d_out + 0.06, d_out + 0.12, z_base + 0.32, z_mid - 0.12)
        mesh.box_local('ivory', ox, oy, dx, dy, nx, ny, uc - ww * 0.5, uc + ww * 0.5, d_out + 0.06, d_out + 0.12, z_base + 0.32 + (z_mid - z_base - 0.44) * 0.5, z_base + 0.38 + (z_mid - z_base - 0.44) * 0.5)
        mesh.box_local(trim_m, ox, oy, dx, dy, nx, ny, uc - ww * 0.5 - 0.14, uc + ww * 0.5 + 0.14, d_out, d_out + 0.16, z_base + 0.18, z_base + 0.32)
        mesh.box_local(trim_m, ox, oy, dx, dy, nx, ny, uc - ww * 0.5 - 0.14, uc + ww * 0.5 + 0.14, d_out, d_out + 0.16, z_mid - 0.12, z_mid + 0.04)

    # Horizontal entablature bar at gable pediment base
    mesh.box_local(trim_m, ox, oy, dx, dy, nx, ny, uc - hw - 0.22, uc + hw + 0.22, d_out - 0.54, d_out + 0.28, z_mid, z_mid + 0.24)

    # Stepped triangular pediment tympanum & raking cornice
    n_steps = 5
    z_ped0 = z_mid + 0.24
    ped_h = (z_base + height) - z_ped0
    for k in range(n_steps):
        t0 = k / n_steps
        t1 = (k + 1) / n_steps
        w_cur = hw * (1.0 - t0 * 0.88)
        za = z_ped0 + ped_h * t0
        zb = z_ped0 + ped_h * t1
        # Inner brick tympanum + stone raking edge
        mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny, uc - w_cur * 0.85, uc + w_cur * 0.85, d_out - 0.48, d_out + 0.04, za, zb)
        mesh.box_local(trim_m, ox, oy, dx, dy, nx, ny, uc - w_cur - 0.12, uc + w_cur + 0.12, d_out - 0.50, d_out + 0.24, za, zb)

    # Finial pedestal & stone urn/ball finial at apex
    z_apex = z_base + height
    mesh.box_local(trim_m, ox, oy, dx, dy, nx, ny, uc - 0.34, uc + 0.34, d_out - 0.30, d_out + 0.22, z_apex, z_apex + 0.34)
    fx = ox + uc * dx + (d_out - 0.04) * nx
    fy = oy + uc * dy + (d_out - 0.04) * ny
    mesh.cylinder('trim', fx, fy, z_apex + 0.34, 0.18, 0.05, 0.36, n=8)


def _add_south_entrance_portico(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u_left: float, u_right: float,
    z_base: float, z_plinth: float, z_gf_top: float,
) -> None:
    """Build the grand 3-bay Portland stone projecting entrance portico on the Victoria Embankment facade."""
    um = 0.5 * (u_left + u_right)
    pw = u_right - u_left
    proj = 1.45

    # Granite plinth & grand entrance steps leading up to Savoy Place lobby
    mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, u_left - 0.35, u_right + 0.35, -0.30, proj + 0.18, z_base, z_plinth - 0.45)
    # 3 broad entrance steps in front of central portal
    mesh.box_local('stone', ox, oy, dx, dy, nx, ny, u_left + 0.30, u_right - 0.30, proj + 0.18, proj + 0.56, z_base, z_plinth - 0.62)
    mesh.box_local('stone', ox, oy, dx, dy, nx, ny, u_left + 0.15, u_right - 0.15, proj + 0.18, proj + 0.38, z_plinth - 0.62, z_plinth - 0.44)
    # Portico terrace deck
    mesh.box_local('stone', ox, oy, dx, dy, nx, ny, u_left - 0.28, u_right + 0.28, -0.20, proj + 0.16, z_plinth - 0.45, z_plinth - 0.18)

    # Recessed glazed main entrance doors & bronze-framed Savoy Place lobby vestibule
    z_door0 = z_plinth - 0.18
    z_door1 = z_gf_top - 1.15
    door_w = min(4.20, pw * 0.44)
    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u_left, u_right, -0.52, -0.18, z_door0, z_gf_top - 0.85)
    mesh.box_local('window_warm', ox, oy, dx, dy, nx, ny, um - door_w * 0.5, um + door_w * 0.5, -0.22, -0.14, z_door0 + 0.06, z_door1)
    # Bronze/dark metal entrance frames & double revolving/swing door mullions
    for k in range(5):
        u_m = (um - door_w * 0.5) + door_w * k / 4.0
        mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, u_m - 0.045, u_m + 0.045, -0.16, -0.06, z_door0 + 0.04, z_door1)
    mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, um - door_w * 0.5 - 0.08, um + door_w * 0.5 + 0.08, -0.18, -0.04, z_door1 - 0.90, z_door1 - 0.78)
    mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, um - door_w * 0.5 - 0.08, um + door_w * 0.5 + 0.08, -0.18, -0.04, z_door1 - 0.08, z_door1 + 0.08)
    # Gold/brass architectural fascia bar ("IET LONDON: SAVOY PLACE")
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, um - door_w * 0.38, um + door_w * 0.38, proj + 0.04, proj + 0.09, z_gf_top - 0.58, z_gf_top - 0.44)

    # 4 monumental classical Portland stone piers/columns along the portico front
    col_z0 = z_plinth - 0.18
    col_z1 = z_gf_top - 0.92
    col_us = [
        u_left + 0.35,
        u_left + pw * 0.33,
        u_right - pw * 0.33,
        u_right - 0.35,
    ]
    for cu in col_us:
        # Square pedestal base
        mesh.box_local('stone', ox, oy, dx, dy, nx, ny, cu - 0.42, cu + 0.42, proj - 0.42, proj + 0.14, col_z0, col_z0 + 0.52)
        # Cylindrical classical column shaft
        cx = ox + cu * dx + (proj - 0.14) * nx
        cy = oy + cu * dy + (proj - 0.14) * ny
        mesh.cylinder('stone', cx, cy, col_z0 + 0.52, 0.30, 0.27, col_z1 - col_z0 - 0.92, n=12)
        # Capital & abacus
        mesh.box_local('trim', ox, oy, dx, dy, nx, ny, cu - 0.44, cu + 0.44, proj - 0.44, proj + 0.16, col_z1 - 0.40, col_z1)

    # Engaged rear stone return pilasters at portico sides
    mesh.box_local('stone', ox, oy, dx, dy, nx, ny, u_left - 0.18, u_left + 0.40, -0.10, proj - 0.20, col_z0, col_z1)
    mesh.box_local('stone', ox, oy, dx, dy, nx, ny, u_right - 0.40, u_right + 0.18, -0.10, proj - 0.20, col_z0, col_z1)

    # Heavy projecting Portland stone portico entablature, frieze & cornice
    mesh.box_local('stone', ox, oy, dx, dy, nx, ny, u_left - 0.28, u_right + 0.28, -0.12, proj + 0.18, col_z1, z_gf_top - 0.26)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, u_left - 0.42, u_right + 0.42, -0.12, proj + 0.36, z_gf_top - 0.26, z_gf_top + 0.04)

    # Piano Nobile stone balustraded balcony crowning the portico roof
    z_bal0 = z_gf_top + 0.04
    z_bal1 = z_bal0 + 0.96
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, u_left - 0.26, u_right + 0.26, proj - 0.16, proj + 0.18, z_bal0, z_bal0 + 0.18)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, u_left - 0.30, u_right + 0.30, proj - 0.18, proj + 0.22, z_bal1 - 0.16, z_bal1)
    # Side return rails
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, u_left - 0.26, u_left + 0.10, -0.08, proj + 0.18, z_bal0, z_bal1)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, u_right - 0.10, u_right + 0.26, -0.08, proj + 0.18, z_bal0, z_bal1)
    # Intermediate dies & balusters
    for cu in col_us:
        mesh.box_local('trim', ox, oy, dx, dy, nx, ny, cu - 0.24, cu + 0.24, proj - 0.18, proj + 0.20, z_bal0, z_bal1 + 0.06)
    nb = max(12, int((pw - 0.6) / 0.28))
    for k in range(nb):
        ub = (u_left + 0.30) + (pw - 0.60) * (k + 0.5) / nb
        mesh.box_local('trim', ox, oy, dx, dy, nx, ny, ub - 0.045, ub + 0.045, proj - 0.08, proj + 0.08, z_bal0 + 0.18, z_bal1 - 0.16)


def _add_north_entrance_portal(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    uc: float, z_base: float, z_plinth: float, z_gf_top: float,
) -> None:
    """Build a dignified secondary Portland stone & bronze-canopy entrance on the north Savoy Hill/Place facade."""
    hw = 2.05
    u0, u1 = uc - hw, uc + hw
    z_door0 = z_plinth - 0.55
    z_door1 = z_gf_top - 0.95

    # Stone surround & threshold
    mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, u0 - 0.25, u1 + 0.25, -0.35, 0.55, z_base, z_door0)
    mesh.box_local('stone', ox, oy, dx, dy, nx, ny, u0 - 0.32, u0 + 0.18, -0.35, 0.22, z_door0, z_gf_top - 0.15)
    mesh.box_local('stone', ox, oy, dx, dy, nx, ny, u1 - 0.18, u1 + 0.32, -0.35, 0.22, z_door0, z_gf_top - 0.15)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, u0 - 0.38, u1 + 0.38, -0.35, 0.28, z_door1, z_gf_top - 0.12)

    # Recessed glazed double doors
    mesh.box_local('window_warm', ox, oy, dx, dy, nx, ny, u0 + 0.16, u1 - 0.16, -0.34, -0.26, z_door0 + 0.05, z_door1)
    mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, uc - 0.04, uc + 0.04, -0.28, -0.18, z_door0 + 0.05, z_door1)
    mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, u0 + 0.16, u1 - 0.16, -0.28, -0.18, z_door1 - 0.82, z_door1 - 0.72)

    # Slim bronze & glass entrance canopy
    mesh.box_local('steel', ox, oy, dx, dy, nx, ny, u0 - 0.15, u1 + 0.15, 0.10, 1.15, z_door1 - 0.12, z_door1 + 0.02)
    mesh.box_local('glass_clear', ox, oy, dx, dy, nx, ny, u0 - 0.06, u1 + 0.06, 0.16, 1.08, z_door1 + 0.02, z_door1 + 0.06)


def _build_johnson_roof_terrace_pavilion(
    mesh: ArchMesh,
    edge_south: dict,
    poly: sg.Polygon,
    z_deck: float,
    z_top: float,
) -> None:
    """Build the iconic 2015 Johnson Roof Terrace & glazed Riverside Room pavilion overlooking the Thames.

    Positioned inside the south/riverfront half of the roof deck, strictly inside the
    building footprint, with timber decking, frameless glass balustrades, and a sleek
    glazed curtain-wall pavilion with dark steel mullions and overhanging zinc canopy.
    """
    ox, oy, dx, dy, nx, ny, length = _edge_frame(edge_south)
    # Inward direction from South Embankment facade is (-nx, -ny)
    ix, iy = -nx, -ny
    ang = atan2(dy, dx)

    # Local helper: (u along south edge, v inward from south edge) -> (x, y)
    def xy(u: float, v: float) -> tuple[float, float]:
        return (ox + u * dx + v * ix, oy + u * dy + v * iy)

    u_mid = length * 0.5
    terrace_len = min(29.0, length - 11.0)
    terrace_v0 = 3.25   # Just behind the south mansard brow
    terrace_v1 = 8.40   # Open-air Johnson Roof Terrace depth (~5.15m)
    pav_v0 = 8.20       # Glazed Riverside Room front wall
    pav_v1 = 17.60      # Glazed pavilion depth (~9.4m)
    pav_len = min(24.5, length - 15.0)

    # 1. Open-air Johnson Roof Terrace timber decking platform
    tx, ty = xy(u_mid, 0.5 * (terrace_v0 + terrace_v1))
    mesh.block('deck', tx, ty, z_deck, terrace_len, terrace_v1 - terrace_v0, 0.14, ang, top='deck')

    # Frameless glass balustrade with dark steel top rail along south & side terrace edges
    z_rail0 = z_deck + 0.14
    z_rail1 = z_rail0 + 1.15
    u_t0, u_t1 = u_mid - terrace_len * 0.5, u_mid + terrace_len * 0.5
    # South balustrade (facing River Thames)
    mesh.box_local('glass_clear', ox, oy, dx, dy, nx, ny, u_t0, u_t1, -terrace_v0 - 0.06, -terrace_v0, z_rail0, z_rail1 - 0.05)
    mesh.box_local('steel', ox, oy, dx, dy, nx, ny, u_t0 - 0.04, u_t1 + 0.04, -terrace_v0 - 0.08, -terrace_v0 + 0.02, z_rail1 - 0.05, z_rail1)
    # Balustrade posts
    n_posts = 11
    for k in range(n_posts + 1):
        up = u_t0 + (u_t1 - u_t0) * k / n_posts
        mesh.box_local('steel', ox, oy, dx, dy, nx, ny, up - 0.03, up + 0.03, -terrace_v0 - 0.09, -terrace_v0 + 0.02, z_rail0, z_rail1)
    # West & East terrace glass side screens
    mesh.box_local('glass_clear', ox, oy, dx, dy, nx, ny, u_t0, u_t0 + 0.06, -terrace_v1, -terrace_v0, z_rail0, z_rail1 - 0.05)
    mesh.box_local('glass_clear', ox, oy, dx, dy, nx, ny, u_t1 - 0.06, u_t1, -terrace_v1, -terrace_v0, z_rail0, z_rail1 - 0.05)
    mesh.box_local('steel', ox, oy, dx, dy, nx, ny, u_t0 - 0.02, u_t0 + 0.08, -terrace_v1, -terrace_v0, z_rail1 - 0.05, z_rail1)
    mesh.box_local('steel', ox, oy, dx, dy, nx, ny, u_t1 - 0.08, u_t1 + 0.02, -terrace_v1, -terrace_v0, z_rail1 - 0.05, z_rail1)

    # 2. Modern Glazed Riverside Room Pavilion (recessed behind terrace, rising to z_top ~ 28.48m)
    px, py = xy(u_mid, 0.5 * (pav_v0 + pav_v1))
    pav_w = pav_v1 - pav_v0
    z_pav0 = z_deck + 0.14
    z_canopy0 = z_top - 0.28
    # Interior warm-lit glazed core
    mesh.block('window_warm', px, py, z_pav0, pav_len - 0.30, pav_w - 0.30, z_canopy0 - z_pav0, ang, top='zinc')
    # Dark steel plinth base & sleek overhanging zinc/lead roof canopy
    mesh.block('steel', px, py, z_pav0, pav_len + 0.10, pav_w + 0.10, 0.20, ang)
    mesh.block('zinc', px, py, z_canopy0, pav_len + 1.30, pav_w + 1.80, 0.28, ang, top='lead')
    mesh.block('steel', px, py, z_canopy0 - 0.05, pav_len + 1.34, pav_w + 1.84, 0.08, ang)

    # Vertical dark steel curtain-wall mullions along south & north pavilion faces
    u_p0, u_p1 = u_mid - pav_len * 0.5, u_mid + pav_len * 0.5
    n_mull = 10
    for k in range(n_mull + 1):
        um_k = u_p0 + pav_len * k / n_mull
        # South curtain wall mullions
        mesh.box_local('steel', ox, oy, dx, dy, nx, ny, um_k - 0.05, um_k + 0.05, -pav_v0 - 0.10, -pav_v0 + 0.12, z_pav0, z_canopy0)
        # North curtain wall mullions
        mesh.box_local('steel', ox, oy, dx, dy, nx, ny, um_k - 0.05, um_k + 0.05, -pav_v1 - 0.12, -pav_v1 + 0.10, z_pav0, z_canopy0)
    # Side mullions
    for k in range(5):
        vk = pav_v0 + pav_w * k / 4.0
        mesh.box_local('steel', ox, oy, dx, dy, nx, ny, u_p0 - 0.10, u_p0 + 0.10, -vk - 0.05, -vk + 0.05, z_pav0, z_canopy0)
        mesh.box_local('steel', ox, oy, dx, dy, nx, ny, u_p1 - 0.10, u_p1 + 0.10, -vk - 0.05, -vk + 0.05, z_pav0, z_canopy0)
    # Horizontal mid-transom bar around pavilion
    z_tr = z_pav0 + (z_canopy0 - z_pav0) * 0.68
    mesh.box_local('steel', ox, oy, dx, dy, nx, ny, u_p0 - 0.06, u_p1 + 0.06, -pav_v0 - 0.08, -pav_v0 + 0.08, z_tr - 0.04, z_tr + 0.04)

    # 3. Glazed central stairwell roof lantern & discreet zinc plant screen on north half of roof
    lx, ly = xy(u_mid - 2.0, 22.8)
    if poly.buffer(-3.5).contains(sg.Point(lx, ly)):
        mesh.block('lead', lx, ly, z_deck, 9.2, 4.4, 0.34, ang)
        mesh.block('skylight', lx, ly, z_deck + 0.34, 8.6, 3.8, 0.72, ang)
        mesh.block('steel', lx, ly, z_deck + 1.06, 8.7, 0.14, 0.10, ang)
        for k in range(-3, 4):
            bx = lx + k * 1.25 * dx
            by = ly + k * 1.25 * dy
            mesh.block('steel', bx, by, z_deck + 0.34, 0.09, 3.88, 0.76, ang)

    plx, ply = xy(u_mid + 10.5, 24.5)
    if poly.buffer(-3.2).contains(sg.Point(plx, ply)):
        mesh.block('zinc', plx, ply, z_deck, 6.4, 3.8, 1.35, ang, top='steel')
        mesh.block('steel', plx, ply, z_deck + 1.35, 6.5, 3.9, 0.10, ang)


def build_refined(spec: dict) -> list:
    """Build museum-grade 3D architectural mesh for IET London: Savoy Place (OSM 98479924)."""
    mesh = ArchMesh(spec['label'])

    poly_spec = spec['polygons'][0]
    ext_pts = poly_spec['exterior']
    edges = poly_spec['edges']
    poly = sh.orient_polygons(sg.Polygon(ext_pts))

    # Grounding & vertical storey schedule calibrated to:
    # z_ground_min=3.08, z_ground_max=4.83, z_current_max=28.48, lidar_p75=27.29, lidar_p95=29.05
    z_base = float(spec['z_ground_min']) - 1.50   # ~1.58m deep foundation below lowest grade
    z_plinth = 5.15                               # Dark granite plinth top (cleanly above 4.83m Savoy St max)
    z_gf_w0, z_gf_w1 = 5.75, 8.85                 # Rusticated Portland stone ground storey tall arched windows
    z_gf_top = 9.90                               # Ground-floor entablature / 1st floor Piano Nobile datum

    z_f1_w0, z_f1_w1 = 10.65, 13.75               # 1st floor (Piano Nobile) grand tall arched windows
    z_f1_top = 14.55                              # 1st-to-2nd Portland stone belt course

    z_f2_w0, z_f2_w1 = 15.25, 18.00               # 2nd floor red-brick & stone windows
    z_f2_top = 18.85                              # 2nd-to-3rd Portland stone string course

    z_f3_w0, z_f3_w1 = 19.50, 21.85               # 3rd floor upper stone-dressed storey (1950s top storey)
    z_eave = 22.85                                # Heavy dentil main cornice top / roof eave
    z_parapet_h = 0.90                            # Pierced stone balustraded parapet (top 23.75m)

    z_roof_deck = 26.25                           # Top of steep dark slate perimeter mansard/pitched roof
    z_pavilion_top = 28.48                        # Glazed Johnson Roof Terrace pavilion canopy (= z_current_max)

    # 1. Inner structural core (inset 0.32m so every recessed window has true 3D depth with zero leaks)
    inner_core = poly.buffer(-0.32, join_style=2)
    if not inner_core.is_empty:
        inner_core = sh.orient_polygons(inner_core)
        mesh.extrude_polygon_walls('stone_dark', inner_core, z_base, z_eave)
        mesh.cap_polygon('lead', inner_core, z_eave)

    # Collect dormer placements along pitched slate slopes: list of (edge, bay_centers)
    dormer_specs: list[tuple[dict, list[float]]] = []

    for idx, edge in enumerate(edges):
        ox, oy, dx, dy, nx, ny, length = _edge_frame(edge)
        is_party = bool(edge.get('is_party_wall', False))

        # --- Party wall (Edge 3: 7.62m NE stub adjoining Savoy Hill House) ---
        if is_party:
            mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, 0.0, length, -0.34, 0.0, z_base, z_plinth)
            mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, 0.0, length, -0.34, 0.0, z_plinth, z_gf_top)
            mesh.box_local('brick', ox, oy, dx, dy, nx, ny, 0.0, length, -0.34, 0.0, z_gf_top, z_eave)
            # Flush masonry party parapet
            mesh.box_local('trim', ox, oy, dx, dy, nx, ny, 0.0, length, -0.36, 0.0, z_eave, z_eave + 0.65)
            continue

        # --- Short NE courtyard return (Edge 4: 6.05m west-facing inner wing wall) ---
        if idx == 4 or length < 8.0:
            # Keep 0.85m clearance at u=length (concave reflex corner with Edge 5)
            u_a, u_b = 0.70, length - 0.95
            uc = 0.5 * (u_a + u_b)
            win_w = min(1.55, (u_b - u_a) * 0.42)
            openings_gf = [(uc - win_w * 0.5, uc + win_w * 0.5, z_gf_w0, z_gf_w1 - 0.15)]
            openings_up = [
                (uc - win_w * 0.5, uc + win_w * 0.5, z_f1_w0, z_f1_w1 - 0.15),
                (uc - win_w * 0.5, uc + win_w * 0.5, z_f2_w0, z_f2_w1),
                (uc - win_w * 0.5, uc + win_w * 0.5, z_f3_w0, z_f3_w1),
            ]
            mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, 0.0, length, -0.32, 0.06, z_base, z_plinth)
            _build_pier_spandrel_wall(mesh, ox, oy, dx, dy, nx, ny, length, z_plinth, z_gf_top, openings_gf, wall_m='stone_warm', wall_depth=0.32)
            _build_pier_spandrel_wall(mesh, ox, oy, dx, dy, nx, ny, length, z_gf_top, z_eave, openings_up, wall_m='brick_red', wall_depth=0.32)
            for u0, u1, wz0, wz1 in openings_gf + openings_up:
                mesh.recessed_window(
                    ox, oy, dx, dy, nx, ny, u0, u1, wz0, wz1,
                    reveal_m='trim', frame_m='ivory', glass_m='pane', sill_m='trim', lintel_m='stone',
                    recess=0.22, mullions=1, transoms=1, sill_proj=0.14, lintel_h=0.20, lintel_proj=0.08, keystone=True,
                )
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, length - 0.40, z_gf_top - 0.30, m='trim', height=0.34, proj=0.22, steps=2)
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, length - 0.40, z_f1_top - 0.14, m='trim', height=0.22, proj=0.16, steps=2)
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, length - 0.40, z_f2_top - 0.12, m='trim', height=0.20, proj=0.14, steps=2)
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, length - 0.40, z_eave - 0.48, m='trim', height=0.48, proj=0.36, steps=3, dentils=True)
            mesh.box_local('trim', ox, oy, dx, dy, nx, ny, 0.0, length, -0.36, 0.04, z_eave, z_eave + 0.78)
            continue

        # --- Classify the four principal elevations ---
        is_south = (idx == 1)  # 41.96m Victoria Embankment / Savoy Place grand riverside front
        is_east = (idx == 2)   # 40.74m Savoy Street east elevation
        is_west = (idx == 0)   # 34.62m Savoy Hill west elevation
        is_north = (idx == 5)  # 35.16m Savoy Place / Savoy Hill north elevation

        if is_south:
            # 9-bay symmetrical riverside palace:
            # Bays 0-1 (West Pavilion, projecting +0.42m), Bays 2-6 (5-bay central range with 3-bay portico),
            # Bays 7-8 (East Pavilion, projecting +0.42m)
            n_bays = 9
            end_margin = 1.65
            bay_step = (length - 2.0 * end_margin) / n_bays
            bay_centers = [end_margin + (b + 0.5) * bay_step for b in range(n_bays)]
            win_w = min(2.05, bay_step * 0.48)
            pav_proj = 0.42
            w_pav_end = end_margin + 2.0 * bay_step
            e_pav_start = length - end_margin - 2.0 * bay_step

            # 1. Continuous granite plinth & projecting pavilion plinths
            mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, 0.0, length, -0.32, 0.10, z_base, z_plinth)
            mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, 0.0, w_pav_end, 0.0, pav_proj + 0.08, z_base, z_plinth)
            mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, e_pav_start, length, 0.0, pav_proj + 0.08, z_base, z_plinth)
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, length, z_plinth - 0.18, m='stone', height=0.22, proj=0.18, steps=2)

            # 2. Ground storey (rusticated Portland stone) — central 3 bays (3, 4, 5) occupied by grand portico
            gf_openings_central: list[tuple[float, float, float, float]] = []
            gf_openings_wpav: list[tuple[float, float, float, float]] = []
            gf_openings_epav: list[tuple[float, float, float, float]] = []
            for b, uc in enumerate(bay_centers):
                u0, u1 = uc - win_w * 0.5, uc + win_w * 0.5
                if b in (0, 1):
                    gf_openings_wpav.append((u0, u1, z_gf_w0, z_gf_w1))
                elif b in (7, 8):
                    gf_openings_epav.append((u0, u1, z_gf_w0, z_gf_w1))
                elif b in (2, 6):
                    gf_openings_central.append((u0, u1, z_gf_w0, z_gf_w1))

            # Build rusticated ground walls (central plane at d=0, pavilions projecting to d=+pav_proj)
            _build_pier_spandrel_wall(mesh, ox, oy, dx, dy, nx, ny, length, z_plinth, z_gf_top, gf_openings_central, wall_m='stone_warm', wall_depth=0.34, d_out=0.0, u_start=w_pav_end, u_end=e_pav_start)
            _build_pier_spandrel_wall(mesh, ox, oy, dx, dy, nx, ny, length, z_plinth, z_gf_top, gf_openings_wpav, wall_m='stone_warm', wall_depth=0.34 + pav_proj, d_out=pav_proj, u_start=0.0, u_end=w_pav_end)
            _build_pier_spandrel_wall(mesh, ox, oy, dx, dy, nx, ny, length, z_plinth, z_gf_top, gf_openings_epav, wall_m='stone_warm', wall_depth=0.34 + pav_proj, d_out=pav_proj, u_start=e_pav_start, u_end=length)

            # Rustication courses across ground piers
            _add_rustication_courses(mesh, ox, oy, dx, dy, nx, ny, 0.0, bay_centers[0] - win_w * 0.5 - 0.14, z_plinth, z_gf_top - 0.35, d_base=pav_proj, proj=0.08)
            _add_rustication_courses(mesh, ox, oy, dx, dy, nx, ny, bay_centers[0] + win_w * 0.5 + 0.14, bay_centers[1] - win_w * 0.5 - 0.14, z_plinth, z_gf_top - 0.35, d_base=pav_proj, proj=0.08)
            _add_rustication_courses(mesh, ox, oy, dx, dy, nx, ny, bay_centers[1] + win_w * 0.5 + 0.14, w_pav_end, z_plinth, z_gf_top - 0.35, d_base=pav_proj, proj=0.08)
            _add_rustication_courses(mesh, ox, oy, dx, dy, nx, ny, e_pav_start, bay_centers[7] - win_w * 0.5 - 0.14, z_plinth, z_gf_top - 0.35, d_base=pav_proj, proj=0.08)
            _add_rustication_courses(mesh, ox, oy, dx, dy, nx, ny, bay_centers[7] + win_w * 0.5 + 0.14, bay_centers[8] - win_w * 0.5 - 0.14, z_plinth, z_gf_top - 0.35, d_base=pav_proj, proj=0.08)
            _add_rustication_courses(mesh, ox, oy, dx, dy, nx, ny, bay_centers[8] + win_w * 0.5 + 0.14, length, z_plinth, z_gf_top - 0.35, d_base=pav_proj, proj=0.08)

            # Ground floor arched windows
            for u0, u1, wz0, wz1 in gf_openings_wpav + gf_openings_epav:
                _arched_recessed_window(mesh, ox, oy, dx, dy, nx, ny, u0, u1, wz0, wz1, d_out=pav_proj, glass_m='window_warm', arch_m='stone')
            for u0, u1, wz0, wz1 in gf_openings_central:
                _arched_recessed_window(mesh, ox, oy, dx, dy, nx, ny, u0, u1, wz0, wz1, d_out=0.0, glass_m='window_warm', arch_m='stone')

            # Monumental central 3-bay Portland stone portico (spanning bays 3, 4, 5)
            portico_u0 = bay_centers[3] - bay_step * 0.52
            portico_u1 = bay_centers[5] + bay_step * 0.52
            _add_south_entrance_portico(mesh, ox, oy, dx, dy, nx, ny, portico_u0, portico_u1, z_base, z_plinth, z_gf_top)

            # 3. Upper storeys: 1st & 2nd floors in rich red brick + 3rd floor in unified Portland stone & brick
            for seg_start, seg_end, d_face, seg_bays in (
                (0.0, w_pav_end, pav_proj, [0, 1]),
                (w_pav_end, e_pav_start, 0.0, [2, 3, 4, 5, 6]),
                (e_pav_start, length, pav_proj, [7, 8]),
            ):
                op_brick: list[tuple[float, float, float, float]] = []
                op_top: list[tuple[float, float, float, float]] = []
                for b in seg_bays:
                    uc = bay_centers[b]
                    u0, u1 = uc - win_w * 0.5, uc + win_w * 0.5
                    op_brick.append((u0, u1, z_f1_w0, z_f1_w1))
                    op_brick.append((u0, u1, z_f2_w0, z_f2_w1))
                    op_top.append((u0, u1, z_f3_w0, z_f3_w1))

                _build_pier_spandrel_wall(mesh, ox, oy, dx, dy, nx, ny, length, z_gf_top, z_f2_top, op_brick, wall_m='brick_red', wall_depth=0.34 + d_face, d_out=d_face, u_start=seg_start, u_end=seg_end)
                _build_pier_spandrel_wall(mesh, ox, oy, dx, dy, nx, ny, length, z_f2_top, z_eave, op_top, wall_m='stone', wall_depth=0.34 + d_face, d_out=d_face, u_start=seg_start, u_end=seg_end)

                # Recessed windows with classical Victorian/Edwardian hierarchy
                ox_f, oy_f = ox + d_face * nx, oy + d_face * ny
                for b in seg_bays:
                    uc = bay_centers[b]
                    u0, u1 = uc - win_w * 0.5, uc + win_w * 0.5
                    is_pav = b in (0, 1, 7, 8)
                    # 1st floor (Piano Nobile): grand arched windows; stone balconies on corner wings
                    _arched_recessed_window(
                        mesh, ox, oy, dx, dy, nx, ny, u0, u1, z_f1_w0, z_f1_w1,
                        d_out=d_face, glass_m='window_warm' if b in (3, 4, 5) else 'pane',
                        arch_m='trim', mullions=2, transoms=2,
                        stone_balustrade=is_pav, balcony=(b in (2, 6)),
                    )
                    # 2nd floor: pedimented stone-dressed sash windows
                    ped = 'triangular' if (b in (0, 1, 4, 7, 8)) else 'cornice'
                    mesh.recessed_window(
                        ox_f, oy_f, dx, dy, nx, ny, u0, u1, z_f2_w0, z_f2_w1,
                        reveal_m='trim', frame_m='ivory', glass_m='pane', sill_m='trim', lintel_m='stone',
                        recess=0.24, mullions=2, transoms=1, sill_proj=0.16,
                        lintel_h=0.24, lintel_proj=0.12, keystone=True, pediment=ped,
                    )
                    # 3rd floor: upper stone storey windows with crisp keystones
                    mesh.recessed_window(
                        ox_f, oy_f, dx, dy, nx, ny, u0, u1, z_f3_w0, z_f3_w1,
                        reveal_m='trim', frame_m='ivory', glass_m='pane', sill_m='trim', lintel_m='trim',
                        recess=0.22, mullions=1, transoms=1, sill_proj=0.14,
                        lintel_h=0.20, lintel_proj=0.10, keystone=True,
                    )

                # Horizontal Portland stone cornices & string courses on each plane
                mesh.cornice_band(ox_f, oy_f, dx, dy, nx, ny, seg_start, seg_end, z_gf_top - 0.34, m='trim', height=0.40, proj=0.34, steps=3)
                mesh.cornice_band(ox_f, oy_f, dx, dy, nx, ny, seg_start, seg_end, z_f1_top - 0.18, m='trim', height=0.28, proj=0.22, steps=2)
                mesh.cornice_band(ox_f, oy_f, dx, dy, nx, ny, seg_start, seg_end, z_f2_top - 0.20, m='trim', height=0.32, proj=0.28, steps=3)
                mesh.cornice_band(ox_f, oy_f, dx, dy, nx, ny, seg_start, seg_end, z_eave - 0.62, m='trim', height=0.62, proj=0.52, steps=3, dentils=True)

                # Pierced stone balustrade parapet
                _add_parapet_balustrade(mesh, ox, oy, dx, dy, nx, ny, seg_start, seg_end, z_eave, parapet_h=z_parapet_h, d_out=d_face, m='trim')

            # Bold Portland stone quoins on all four vertical edges of the two projecting corner pavilions
            _add_stone_quoins(mesh, ox, oy, dx, dy, nx, ny, 0.0, +1.0, z_gf_top, z_f2_top, d_base=pav_proj, proj=0.12)
            _add_stone_quoins(mesh, ox, oy, dx, dy, nx, ny, w_pav_end, -1.0, z_gf_top, z_f2_top, d_base=pav_proj, proj=0.12)
            _add_stone_quoins(mesh, ox, oy, dx, dy, nx, ny, e_pav_start, +1.0, z_gf_top, z_f2_top, d_base=pav_proj, proj=0.12)
            _add_stone_quoins(mesh, ox, oy, dx, dy, nx, ny, length, -1.0, z_gf_top, z_f2_top, d_base=pav_proj, proj=0.12)

            # Giant-order Portland stone pilasters flanking the central 3 bays (bays 3, 4, 5)
            for pu in (portico_u0 + 0.15, bay_centers[3] + bay_step * 0.5, bay_centers[4] + bay_step * 0.5, portico_u1 - 0.15):
                mesh.pilaster(ox, oy, dx, dy, nx, ny, pu, z_gf_top, z_eave - 0.62, width=0.56, proj=0.20, m='stone', base_h=0.45, cap_h=0.50)

            # Signature crowning gables on South Embankment facade:
            # Grand central pedimented gable (above bays 3-5) + twin corner pavilion gables
            _add_pedimented_gable(mesh, ox, oy, dx, dy, nx, ny, bay_centers[4], width=bay_step * 2.25, z_base=z_eave, height=3.45, d_out=0.10, wall_m='stone', trim_m='trim', has_window=True)
            _add_pedimented_gable(mesh, ox, oy, dx, dy, nx, ny, 0.5 * (bay_centers[0] + bay_centers[1]), width=bay_step * 1.55, z_base=z_eave, height=2.55, d_out=pav_proj, wall_m='brick_red', trim_m='stone', has_window=True)
            _add_pedimented_gable(mesh, ox, oy, dx, dy, nx, ny, 0.5 * (bay_centers[7] + bay_centers[8]), width=bay_step * 1.55, z_base=z_eave, height=2.55, d_out=pav_proj, wall_m='brick_red', trim_m='stone', has_window=True)

            # Dormers on bays 2 & 6 flanking the central gable
            dormer_specs.append((edge, [bay_centers[2], bay_centers[6]]))
            continue

        # --- East (Savoy St, 40.74m -> 9 bays), West (Savoy Hill, 34.62m -> 7 bays), North (35.16m -> 7 bays) ---
        n_bays = 9 if is_east else 7
        # Keep clean clearance from concave corner at u=0 of North edge (Edge 5)
        u_margin_start = 1.85 if is_north else 1.55
        u_margin_end = 1.55
        bay_step = (length - u_margin_start - u_margin_end) / n_bays
        bay_centers = [u_margin_start + (b + 0.5) * bay_step for b in range(n_bays)]
        win_w = min(1.95, bay_step * 0.48)

        # Dark granite plinth (handles Savoy Street's 1.7m northward slope seamlessly)
        mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, 0.0, length, -0.32, 0.09, z_base, z_plinth)
        mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.35 if is_north else 0.0, length, z_plinth - 0.16, m='stone', height=0.20, proj=0.16, steps=2)

        # Ground floor openings (skip center bay on North if north entrance portal is placed there)
        center_b = n_bays // 2
        gf_openings: list[tuple[float, float, float, float]] = []
        op_brick: list[tuple[float, float, float, float]] = []
        op_top: list[tuple[float, float, float, float]] = []
        for b, uc in enumerate(bay_centers):
            u0, u1 = uc - win_w * 0.5, uc + win_w * 0.5
            if not (is_north and b == center_b):
                gf_openings.append((u0, u1, z_gf_w0, z_gf_w1))
            op_brick.append((u0, u1, z_f1_w0, z_f1_w1))
            op_brick.append((u0, u1, z_f2_w0, z_f2_w1))
            op_top.append((u0, u1, z_f3_w0, z_f3_w1))

        # Rusticated Portland stone ground storey
        _build_pier_spandrel_wall(mesh, ox, oy, dx, dy, nx, ny, length, z_plinth, z_gf_top, gf_openings, wall_m='stone_warm', wall_depth=0.32)
        # Rustication bands on end piers
        _add_rustication_courses(mesh, ox, oy, dx, dy, nx, ny, 0.0, bay_centers[0] - win_w * 0.5 - 0.14, z_plinth, z_gf_top - 0.34, d_base=0.0, proj=0.07)
        _add_rustication_courses(mesh, ox, oy, dx, dy, nx, ny, bay_centers[-1] + win_w * 0.5 + 0.14, length, z_plinth, z_gf_top - 0.34, d_base=0.0, proj=0.07)

        # Red brick 1st & 2nd storeys + Portland stone 3rd storey
        _build_pier_spandrel_wall(mesh, ox, oy, dx, dy, nx, ny, length, z_gf_top, z_f2_top, op_brick, wall_m='brick_red', wall_depth=0.32)
        _build_pier_spandrel_wall(mesh, ox, oy, dx, dy, nx, ny, length, z_f2_top, z_eave, op_top, wall_m='stone', wall_depth=0.32)

        # North Savoy Hill/Place secondary entrance portal
        if is_north:
            _add_north_entrance_portal(mesh, ox, oy, dx, dy, nx, ny, bay_centers[center_b], z_base, z_plinth, z_gf_top)

        # Windows on all 4 storeys
        for b, uc in enumerate(bay_centers):
            u0, u1 = uc - win_w * 0.5, uc + win_w * 0.5
            is_end = (b == 0 or b == n_bays - 1)
            is_center_grp = abs(b - center_b) <= 1

            # Ground floor window
            if not (is_north and b == center_b):
                if is_east or is_west:
                    _arched_recessed_window(mesh, ox, oy, dx, dy, nx, ny, u0, u1, z_gf_w0, z_gf_w1, d_out=0.0, glass_m='pane', arch_m='stone', mullions=1, transoms=1)
                else:
                    mesh.recessed_window(
                        ox, oy, dx, dy, nx, ny, u0, u1, z_gf_w0, z_gf_w1,
                        reveal_m='trim', frame_m='ivory', glass_m='pane', sill_m='trim', lintel_m='stone',
                        recess=0.22, mullions=1, transoms=1, sill_proj=0.14, lintel_h=0.22, lintel_proj=0.10, keystone=True,
                    )

            # 1st floor (Piano Nobile): arched windows on East/West; pedimented tall windows on North
            if is_east or is_west:
                _arched_recessed_window(
                    mesh, ox, oy, dx, dy, nx, ny, u0, u1, z_f1_w0, z_f1_w1,
                    d_out=0.0, glass_m='pane', arch_m='trim', mullions=2, transoms=2,
                    balcony=(is_end or b == center_b),
                )
            else:
                mesh.recessed_window(
                    ox, oy, dx, dy, nx, ny, u0, u1, z_f1_w0, z_f1_w1,
                    reveal_m='trim', frame_m='ivory', glass_m='pane', sill_m='trim', lintel_m='stone',
                    recess=0.22, mullions=1, transoms=2, sill_proj=0.14, lintel_h=0.22, lintel_proj=0.10,
                    keystone=True, pediment='triangular' if (b == center_b) else 'cornice',
                )

            # 2nd floor windows
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny, u0, u1, z_f2_w0, z_f2_w1,
                reveal_m='trim', frame_m='ivory', glass_m='pane', sill_m='trim', lintel_m='stone',
                recess=0.22, mullions=1, transoms=1, sill_proj=0.14, lintel_h=0.22, lintel_proj=0.09,
                keystone=True, pediment='cornice' if is_center_grp else None,
            )

            # 3rd floor stone storey windows
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny, u0, u1, z_f3_w0, z_f3_w1,
                reveal_m='trim', frame_m='ivory', glass_m='pane', sill_m='trim', lintel_m='trim',
                recess=0.20, mullions=1, transoms=1, sill_proj=0.12, lintel_h=0.18, lintel_proj=0.08,
                keystone=True,
            )

        # Portland stone corner quoins at exposed convex ends
        if not is_north:
            _add_stone_quoins(mesh, ox, oy, dx, dy, nx, ny, 0.0, +1.0, z_gf_top, z_f2_top, d_base=0.0, proj=0.11)
        _add_stone_quoins(mesh, ox, oy, dx, dy, nx, ny, length, -1.0, z_gf_top, z_f2_top, d_base=0.0, proj=0.11)

        # Classical giant-order Portland stone pilasters framing the central 3 bays
        p_left = bay_centers[center_b - 1] - bay_step * 0.50
        p_right = bay_centers[center_b + 1] + bay_step * 0.50
        mesh.pilaster(ox, oy, dx, dy, nx, ny, p_left, z_gf_top, z_eave - 0.56, width=0.50, proj=0.16, m='stone', base_h=0.40, cap_h=0.44)
        mesh.pilaster(ox, oy, dx, dy, nx, ny, p_right, z_gf_top, z_eave - 0.56, width=0.50, proj=0.16, m='stone', base_h=0.40, cap_h=0.44)

        # Continuous Portland stone string courses, entablatures & dentil main cornice
        c_u0 = 0.55 if is_north else 0.0
        mesh.cornice_band(ox, oy, dx, dy, nx, ny, c_u0, length, z_gf_top - 0.34, m='trim', height=0.38, proj=0.30, steps=3)
        mesh.cornice_band(ox, oy, dx, dy, nx, ny, c_u0, length, z_f1_top - 0.16, m='trim', height=0.26, proj=0.20, steps=2)
        mesh.cornice_band(ox, oy, dx, dy, nx, ny, c_u0, length, z_f2_top - 0.18, m='trim', height=0.28, proj=0.24, steps=3)
        mesh.cornice_band(ox, oy, dx, dy, nx, ny, c_u0, length, z_eave - 0.58, m='trim', height=0.58, proj=0.46, steps=3, dentils=True)

        # Balustraded stone parapet
        _add_parapet_balustrade(mesh, ox, oy, dx, dy, nx, ny, c_u0, length, z_eave, parapet_h=z_parapet_h, d_out=0.0, m='trim')

        # Central pedimented gable on East (Savoy Street) and West (Savoy Hill) elevations
        if is_east or is_west:
            _add_pedimented_gable(mesh, ox, oy, dx, dy, nx, ny, bay_centers[center_b], width=bay_step * 1.85, z_base=z_eave, height=2.65, d_out=0.06, wall_m='brick_red', trim_m='stone', has_window=True)
            # Dormers on flanking bays
            flank_bays = [bay_centers[b] for b in range(1, n_bays - 1) if abs(b - center_b) >= 2]
            dormer_specs.append((edge, flank_bays))
        else:
            # North elevation dormers on alternate bays
            dormer_specs.append((edge, [bay_centers[1], bay_centers[3], bay_centers[5]]))

    # 2. Steep pitched dark slate perimeter roof (mansard/hipped slope from z_eave=22.85 to z_roof_deck=26.25)
    mesh.mansard_roof(
        poly,
        z_eave=z_eave,
        z_top=z_roof_deck,
        inset=3.05,
        slope_m='slate_dark',
        cap_m='lead',
        parapet_m='trim',
        parapet_h=0.0,  # Parapets & balustrades are articulated per-edge above
    )

    # 3. Lead-cheeked Victorian/Edwardian roof dormers aligned with facade bays
    for edge, centers in dormer_specs:
        ox, oy, dx, dy, nx, ny, _ = _edge_frame(edge)
        d_inset = 0.85
        dox = ox - d_inset * nx
        doy = oy - d_inset * ny
        for uc in centers:
            mesh.dormer_window(
                dox, doy, dx, dy, nx, ny,
                uc=uc, z0=z_eave + 0.72,
                width=1.42, height=1.82, depth=1.65,
                cheek_m='lead', frame_m='ivory', glass_m='pane', roof_m='lead',
            )

    # 4. Iconic 2015 Johnson Roof Terrace & Modern Glazed Riverside Room Pavilion
    _build_johnson_roof_terrace_pavilion(mesh, edges[1], poly, z_deck=z_roof_deck, z_top=z_pavilion_top)

    # 5. Tall Victorian/Edwardian red-brick & Portland stone chimney stacks with terracotta pots
    # Placed symmetrically along the East and West roof flanks (rising to ~28.80m, matching lidar_p95=29.05m)
    e_south = edges[1]
    sox, soy, sdx, sdy, snx, sny, slen = _edge_frame(e_south)
    ang_ew = atan2(sdy, sdx)
    ang_ns = ang_ew + pi * 0.5

    chimney_specs = [
        # (u_along_south, v_inward_from_south, ang, length, width, height, n_pots)
        (4.6, 5.2, ang_ns, 2.35, 0.92, 2.35, 4),          # SW Pavilion chimney
        (slen - 4.6, 5.2, ang_ns, 2.35, 0.92, 2.35, 4),   # SE Pavilion chimney
        (4.6, 22.5, ang_ns, 2.15, 0.88, 2.25, 4),         # NW Flank chimney
        (slen - 4.6, 23.0, ang_ns, 2.15, 0.88, 2.25, 4),  # NE Flank chimney
        (slen * 0.5 - 8.5, 28.0, ang_ew, 2.20, 0.86, 2.20, 4),  # North ridge west chimney
        (slen * 0.5 + 8.5, 28.0, ang_ew, 2.20, 0.86, 2.20, 4),  # North ridge east chimney
    ]
    inner_safe = poly.buffer(-2.6)
    for cu, cv, cang, cl, cw, ch, npots in chimney_specs:
        cx = sox + cu * sdx - cv * snx
        cy = soy + cu * sdy - cv * sny
        if inner_safe.contains(sg.Point(cx, cy)):
            mesh.chimney_stack(
                cx, cy, z_roof_deck - 0.55,
                l=cl, w=cw, h=ch, ang=cang,
                body_m='brick_red', cap_m='trim', pot_m='terracotta', n_pots=npots,
            )

    return mesh.to_payload()
