"""High-detail architectural 3D model for Building #45 (OSM ID: 27163672).

Real landmark: Lyceum Theatre (Grade II* listed), 21 Wellington Street, WC2E 7RQ, London.
Location: Block bounded by Wellington Street (E), Exeter Street (N), Burleigh Street (W),
and Strand rear court (S) (51.51150, -0.12004).
Architecture:
- 1834 Samuel Beazley neoclassical Graeco-Roman theatre facade retaining its iconic giant
  hexastyle fluted Corinthian portico, entablature, and triangular pediment on Wellington Street,
  plus cast-iron and glass entrance marquee canopy.
- 1904 Bertie Crewe auditorium rebuild and 1996 Holohan Architects refurbishment & stage house.
- Cream stucco / Portland stone classical elevations along Wellington Street & Exeter Street
  with giant pilasters, rusticated ground floor, recessed arched/pedimented windows, dentil
  cornice, and stone balustrade parapet.
- London stock brick & stone-dressed stage house along Burleigh Street & south flank, crowned
  by the tall articulated stage fly tower rising to ~37.8m (matching lidar_p75=37.79m) with
  rooftop smoke-vent lantern and plant housings (~39.6m, matching lidar_p95=39.77m).
"""
from __future__ import annotations

from math import atan2, cos, hypot, pi, sin
import shapely as sh
import shapely.geometry as sg

from refined_buildings.common import ArchMesh


def _edge_frame(edge: dict) -> tuple[float, float, float, float, float, float, float]:
    """Return (ox, oy, dx, dy, nx, ny, length) for an edge."""
    p0 = edge['p0']
    ox, oy = float(p0[0]), float(p0[1])
    dx, dy = float(edge['dir'][0]), float(edge['dir'][1])
    nx, ny = float(edge['normal'][0]), float(edge['normal'][1])
    length = float(edge['length'])
    return ox, oy, dx, dy, nx, ny, length


def _make_edge_from_pts(p0: tuple[float, float], p1: tuple[float, float]) -> tuple[float, float, float, float, float, float, float]:
    """Return (ox, oy, dx, dy, nx, ny, length) for a CCW exterior segment p0 -> p1."""
    ox, oy = float(p0[0]), float(p0[1])
    vx, vy = float(p1[0]) - ox, float(p1[1]) - oy
    length = hypot(vx, vy)
    dx, dy = vx / length, vy / length
    # Outward normal for CCW polygon edge
    nx, ny = dy, -dx
    return ox, oy, dx, dy, nx, ny, length


def _build_pier_spandrel_wall(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    length: float,
    z0: float, z1: float,
    openings: list[tuple[float, float, float, float]],
    wall_m: str = 'render_cream',
    wall_depth: float = 0.30,
) -> None:
    """Build a solid outer wall layer (d = -wall_depth..0) pierced by real 3D window openings."""
    if not openings:
        mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny, 0.0, length, -wall_depth, 0.0, z0, z1)
        return

    bands: dict[tuple[float, float], list[tuple[float, float]]] = {}
    for u0, u1, wz0, wz1 in openings:
        u0_c = max(0.0, min(length, u0))
        u1_c = max(0.0, min(length, u1))
        wz0_c = max(z0, min(z1, wz0))
        wz1_c = max(z0, min(z1, wz1))
        if u1_c <= u0_c + 1e-4 or wz1_c <= wz0_c + 1e-4:
            continue
        key = (round(wz0_c, 3), round(wz1_c, 3))
        bands.setdefault(key, []).append((u0_c, u1_c))

    sorted_bands = sorted(bands.items(), key=lambda kv: kv[0][0])
    cur_z = z0
    for (wz0, wz1), spans in sorted_bands:
        if wz0 > cur_z + 1e-4:
            mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny, 0.0, length, -wall_depth, 0.0, cur_z, wz0)
        spans_sorted = sorted(spans, key=lambda s: s[0])
        cur_u = 0.0
        for u0, u1 in spans_sorted:
            if u0 > cur_u + 1e-4:
                mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny, cur_u, u0, -wall_depth, 0.0, wz0, wz1)
            cur_u = max(cur_u, u1)
        if cur_u < length - 1e-4:
            mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny, cur_u, length, -wall_depth, 0.0, wz0, wz1)
        cur_z = max(cur_z, wz1)

    if cur_z < z1 - 1e-4:
        mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny, 0.0, length, -wall_depth, 0.0, cur_z, z1)


def _add_rusticated_band(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z0: float, z1: float,
    m: str = 'stone_warm', proj: float = 0.09, course_h: float = 0.46,
) -> None:
    """Add horizontal rusticated stone courses across a ground-floor pier or wall panel."""
    if u1 - u0 < 0.25 or z1 - z0 < 0.4:
        return
    z = z0 + 0.06
    while z + course_h * 0.65 < z1 - 0.06:
        bh = min(course_h * 0.78, z1 - 0.06 - z)
        mesh.box_local(m, ox, oy, dx, dy, nx, ny, u0, u1, -0.02, proj, z, z + bh)
        z += course_h


def _add_parapet_balustrade(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z_eave: float, parapet_h: float = 1.15,
    pier_positions: list[float] | None = None,
    m: str = 'trim',
) -> None:
    """Build a classical stone balustrade parapet with solid dies and turned-style balusters."""
    # Base plinth
    mesh.box_local(m, ox, oy, dx, dy, nx, ny, u0, u1, -0.40, 0.06, z_eave, z_eave + 0.24)
    # Top coping rail
    mesh.box_local(m, ox, oy, dx, dy, nx, ny, u0 - 0.04, u1 + 0.04, -0.44, 0.12, z_eave + parapet_h - 0.18, z_eave + parapet_h)

    span = u1 - u0
    if span < 1.4:
        mesh.box_local(m, ox, oy, dx, dy, nx, ny, u0, u1, -0.36, 0.04, z_eave + 0.24, z_eave + parapet_h - 0.18)
        return

    # Determine solid die pier positions along the balustrade
    dies = [u0 + 0.24]
    if pier_positions:
        for pu in sorted(pier_positions):
            if u0 + 0.75 < pu < u1 - 0.75:
                dies.append(pu)
    dies.append(u1 - 0.24)

    die_hw = 0.26
    for du in dies:
        mesh.box_local(m, ox, oy, dx, dy, nx, ny, du - die_hw, du + die_hw, -0.40, 0.09, z_eave + 0.20, z_eave + parapet_h + 0.04)

    # Balusters between consecutive dies
    for a, b in zip(dies, dies[1:]):
        s0 = a + die_hw + 0.06
        s1 = b - die_hw - 0.06
        if s1 <= s0 + 0.25:
            continue
        nb = max(2, int((s1 - s0) / 0.30))
        for k in range(nb):
            ub = s0 + (s1 - s0) * (k + 0.5) / nb
            mesh.box_local(m, ox, oy, dx, dy, nx, ny, ub - 0.055, ub + 0.055, -0.26, -0.08, z_eave + 0.24, z_eave + parapet_h - 0.18)
            # Subtle belly swelling on each baluster
            zm = z_eave + 0.24 + (parapet_h - 0.42) * 0.42
            mesh.box_local(m, ox, oy, dx, dy, nx, ny, ub - 0.075, ub + 0.075, -0.28, -0.06, zm - 0.12, zm + 0.12)


def _add_corinthian_column(
    mesh: ArchMesh,
    x: float, y: float, z0: float, z1: float,
    r_bot: float = 0.43, r_top: float = 0.37,
    ang: float = 0.0,
) -> None:
    """Build a monumental fluted Corinthian column with Attic base, tapered shaft, and acanthus capital."""
    h_tot = z1 - z0
    if h_tot < 3.0:
        return

    # 1. Square plinth & Attic base
    plinth_h = 0.34
    plinth_w = r_bot * 2.55
    mesh.block('trim', x, y, z0, plinth_w, plinth_w, plinth_h, ang)
    mesh.cylinder('trim', x, y, z0 + plinth_h, r_bot * 1.24, r_bot * 1.18, 0.16, n=16, ang=ang)
    mesh.cylinder('trim', x, y, z0 + plinth_h + 0.16, r_bot * 1.10, r_bot * 1.12, 0.12, n=16, ang=ang)
    mesh.cylinder('trim', x, y, z0 + plinth_h + 0.28, r_bot * 1.16, r_bot * 1.04, 0.13, n=16, ang=ang)

    z_shaft0 = z0 + plinth_h + 0.41
    cap_h = 1.28
    z_shaft1 = z1 - cap_h

    # 2. Entasis-tapered shaft (2-segment subtle entasis) + vertical fluting ribs
    z_mid = z_shaft0 + (z_shaft1 - z_shaft0) * 0.35
    r_mid = r_bot * 0.985
    mesh.cylinder('stone_warm', x, y, z_shaft0, r_bot, r_mid, z_mid - z_shaft0, n=16, ang=ang)
    mesh.cylinder('stone_warm', x, y, z_mid, r_mid, r_top, z_shaft1 - z_mid, n=16, ang=ang)

    # Subtle vertical flutes (12 crisp projecting fillets around circumference for shadow catch)
    n_ribs = 12
    rib_w = 0.042
    rib_d = 0.038
    for i in range(n_ribs):
        theta = ang + 2.0 * pi * i / n_ribs
        rx = x + (r_bot * 0.96) * cos(theta)
        ry = y + (r_bot * 0.96) * sin(theta)
        mesh.block('stone', rx, ry, z_shaft0 + 0.10, rib_d, rib_w, (z_shaft1 - z_shaft0) - 0.20, theta)

    # 3. Astragal necking collar
    mesh.cylinder('trim', x, y, z_shaft1 - 0.06, r_top * 1.08, r_top * 1.08, 0.10, n=16, ang=ang)

    # 4. Corinthian bell capital with double acanthus tiers, corner volutes, and moulded abacus
    z_c0 = z_shaft1 + 0.04
    # Lower acanthus leaf ring
    mesh.cylinder('trim', x, y, z_c0, r_top * 1.04, r_top * 1.22, 0.38, n=12, ang=ang)
    # Upper acanthus leaf ring
    mesh.cylinder('trim', x, y, z_c0 + 0.38, r_top * 1.18, r_top * 1.44, 0.46, n=12, ang=ang)
    # Four projecting diagonal volute scrolls at capital corners
    vol_r = r_top * 1.42
    for k in range(4):
        vt = ang + pi * 0.25 + k * pi * 0.5
        vx = x + vol_r * cos(vt)
        vy = y + vol_r * sin(vt)
        mesh.block('trim', vx, vy, z_c0 + 0.70, 0.24, 0.22, 0.28, vt)
    # Moulded square abacus slab
    ab_w = r_top * 3.15
    mesh.block('trim', x, y, z_c0 + 0.96, ab_w, ab_w, 0.16, ang)
    mesh.block('trim', x, y, z_c0 + 1.12, ab_w + 0.10, ab_w + 0.10, 0.12, ang)


def _add_portico_pediment_and_entablature(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    length: float,
    portico_depth: float,
    z_entab0: float,
    z_entab1: float,
    z_apex: float,
) -> None:
    """Build the full classical Corinthian entablature, coffered soffit, triangular pediment, and pitched portico roof."""
    def P(u: float, d: float, z: float) -> tuple[float, float, float]:
        return (ox + u * dx + d * nx, oy + u * dy + d * ny, z)

    u_lo = -0.25
    u_hi = length + 0.25
    d_back = -portico_depth - 0.15
    d_front = 0.08

    # 1. Coffered portico soffit ceiling & solid entablature core
    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u_lo, u_hi, d_back, d_front, z_entab0, z_entab1)
    # Subtle coffered ceiling beams underneath portico
    n_coffers = 5
    for k in range(n_coffers):
        cu0 = 0.65 + (length - 1.30) * k / n_coffers
        cu1 = 0.65 + (length - 1.30) * (k + 1) / n_coffers
        mesh.box_local('trim', ox, oy, dx, dy, nx, ny, cu0 + 0.12, cu1 - 0.12, d_back + 0.45, -0.75, z_entab0 - 0.08, z_entab0 + 0.02)

    # 2. Three-tier stepped architrave, frieze with gilded accent band, and projecting dentil/modillion cornice
    z_arch1 = z_entab0 + 0.72
    z_frieze1 = z_arch1 + 0.92
    # Architrave fasciae (front + both sides)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, u_lo - 0.06, u_hi + 0.06, d_back, d_front + 0.10, z_entab0, z_entab0 + 0.34)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, u_lo - 0.12, u_hi + 0.12, d_back, d_front + 0.18, z_entab0 + 0.34, z_arch1)
    # Frieze fascia with recessed tablet & gold inscription trim bar on front
    mesh.box_local('stone', ox, oy, dx, dy, nx, ny, u_lo - 0.04, u_hi + 0.04, d_back, d_front + 0.10, z_arch1, z_frieze1)
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, 1.35, length - 1.35, d_front + 0.09, d_front + 0.15, z_arch1 + 0.24, z_arch1 + 0.66)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, u_lo - 0.16, u_hi + 0.16, d_back, d_front + 0.22, z_frieze1 - 0.08, z_frieze1 + 0.06)

    # Bold stepped horizontal cornice with dentil blocks along front & returns
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, u_lo, u_hi, z_frieze1, m='trim', height=z_entab1 - z_frieze1, proj=0.58, steps=3, dentils=True)
    # Side cornice returns (south u=u_lo, north u=u_hi)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, u_lo - 0.42, u_lo + 0.05, d_back, d_front + 0.50, z_frieze1 + 0.22, z_entab1)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, u_hi - 0.05, u_hi + 0.42, d_back, d_front + 0.50, z_frieze1 + 0.22, z_entab1)

    # 3. True 3D Triangular Pediment (recessed tympanum + raking cornice + pitched slate roof behind)
    um = length * 0.5
    ped_u0 = u_lo - 0.30
    ped_u1 = u_hi + 0.30
    d_tym = d_front + 0.02
    d_rake = d_front + 0.52
    z_ped0 = z_entab1
    z_tym_apex = z_apex - 0.36

    # Recessed triangular tympanum front face (+d)
    mesh.face('stone_warm', [P(ped_u0 + 0.55, d_tym, z_ped0), P(ped_u1 - 0.55, d_tym, z_ped0), P(um, d_tym, z_tym_apex)])
    # Back gable closing wall at d_back
    mesh.face('stone_warm', [P(ped_u1, d_back, z_ped0), P(ped_u0, d_back, z_ped0), P(um, d_back, z_apex)])

    # Sculptural medallion & wreath relief in centre of tympanum
    med_x, med_y, med_z = P(um, d_tym + 0.06, z_ped0 + (z_tym_apex - z_ped0) * 0.42)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, um - 0.95, um + 0.95, d_tym, d_tym + 0.16, med_z - 0.55, med_z + 0.55)
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, um - 0.62, um + 0.62, d_tym + 0.14, d_tym + 0.22, med_z - 0.36, med_z + 0.36)

    # Left and right raking cornice triangular frame beams (from eaves up to apex)
    rake_t = 0.42
    # Front-facing raking pediment fascia (left slope: ped_u0 -> um)
    mesh.quad(
        'trim',
        P(ped_u0, d_rake, z_ped0),
        P(um, d_rake, z_apex),
        P(um, d_rake, z_apex - rake_t),
        P(ped_u0 + 0.65, d_rake, z_ped0),
    )
    # Front-facing raking pediment fascia (right slope: um -> ped_u1)
    mesh.quad(
        'trim',
        P(um, d_rake, z_apex),
        P(ped_u1, d_rake, z_ped0),
        P(ped_u1 - 0.65, d_rake, z_ped0),
        P(um, d_rake, z_apex - rake_t),
    )
    # Under-soffits of raking cornice (connecting d_rake back to d_tym)
    mesh.quad(
        'trim',
        P(ped_u0 + 0.65, d_tym, z_ped0),
        P(ped_u0 + 0.65, d_rake, z_ped0),
        P(um, d_rake, z_apex - rake_t),
        P(um, d_tym, z_apex - rake_t),
    )
    mesh.quad(
        'trim',
        P(um, d_tym, z_apex - rake_t),
        P(um, d_rake, z_apex - rake_t),
        P(ped_u1 - 0.65, d_rake, z_ped0),
        P(ped_u1 - 0.65, d_tym, z_ped0),
    )

    # Pitched roof slopes behind the pediment (left & right slopes running from d_back to d_rake)
    # Left slope (+u normal pointing toward -u, +z)
    mesh.quad(
        'slate_dark',
        P(ped_u0, d_back, z_ped0),
        P(ped_u0, d_rake, z_ped0),
        P(um, d_rake, z_apex),
        P(um, d_back, z_apex),
    )
    # Right slope
    mesh.quad(
        'slate_dark',
        P(um, d_back, z_apex),
        P(um, d_rake, z_apex),
        P(ped_u1, d_rake, z_ped0),
        P(ped_u1, d_back, z_ped0),
    )
    # Lead ridge cap along pediment roof
    mesh.box_local('lead', ox, oy, dx, dy, nx, ny, um - 0.18, um + 0.18, d_back, d_rake + 0.04, z_apex - 0.06, z_apex + 0.12)

    # Classical acroteria pedestals at apex and corner eaves
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, um - 0.42, um + 0.42, d_tym, d_rake - 0.05, z_apex - 0.08, z_apex + 0.68)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, ped_u0 + 0.05, ped_u0 + 0.65, d_tym, d_rake - 0.08, z_ped0, z_ped0 + 0.56)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, ped_u1 - 0.65, ped_u1 - 0.05, d_tym, d_rake - 0.08, z_ped0, z_ped0 + 0.56)


def _add_wellington_portico(
    mesh: ArchMesh,
    edge7: dict,
    v6: tuple[float, float],
    v9: tuple[float, float],
    z_base: float,
    z_street: float,
    z_entab0: float,
    z_entab1: float,
    z_apex: float,
) -> None:
    """Build the iconic 6-column giant Corinthian portico, recessed foyer wall, and glass/iron marquee."""
    ox, oy, dx, dy, nx, ny, length = _edge_frame(edge7)
    ang = atan2(dy, dx)
    portico_depth = 3.78

    # 1. Stepped Portland stone stylobate / grand portico podium from z_base to z_floor
    z_floor = z_street + 0.52
    mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, -0.35, length + 0.35, -portico_depth - 0.15, 0.28, z_base, z_street + 0.16)
    mesh.box_local('stone', ox, oy, dx, dy, nx, ny, -0.20, length + 0.20, -portico_depth - 0.15, 0.12, z_street + 0.16, z_street + 0.34)
    mesh.box_local('stone', ox, oy, dx, dy, nx, ny, -0.05, length + 0.05, -portico_depth - 0.15, -0.04, z_street + 0.34, z_floor)

    # 2. Six giant fluted Corinthian columns along Wellington Street front + 2 side return columns
    u_cols = [0.74 + (length - 1.48) * k / 5.0 for k in range(6)]
    d_front_col = -0.58
    for uc in u_cols:
        cx = ox + uc * dx + d_front_col * nx
        cy = oy + uc * dy + d_front_col * ny
        _add_corinthian_column(mesh, cx, cy, z_floor, z_entab0, r_bot=0.43, r_top=0.37, ang=ang)

    # Paired flank return columns on south (u=0.74) and north (u=length-0.74) portico returns
    for uc in (u_cols[0], u_cols[-1]):
        cx = ox + uc * dx + (-2.22) * nx
        cy = oy + uc * dy + (-2.22) * ny
        _add_corinthian_column(mesh, cx, cy, z_floor, z_entab0, r_bot=0.41, r_top=0.36, ang=ang)

    # 3. Recessed Theatre Foyer Facade along V6 -> V9 behind the colonnade
    fox, foy, fdx, fdy, fnx, fny, flen = _make_edge_from_pts(v6, v9)
    z_foyer_gf1 = 17.60
    z_foyer_f1_0, z_foyer_f1_1 = 18.80, 22.10
    z_foyer_f2_0, z_foyer_f2_1 = 22.90, 24.45

    # Foyer solid masonry wall pierced by 5 grand entrance bays & upper arched foyer windows
    f_margin = 0.70
    f_step = (flen - 2.0 * f_margin) / 5.0
    f_centers = [f_margin + (k + 0.5) * f_step for k in range(5)]
    f_openings: list[tuple[float, float, float, float]] = []
    for uc in f_centers:
        f_openings.append((uc - 0.78, uc + 0.78, z_floor + 0.05, z_foyer_gf1 - 0.55))
        f_openings.append((uc - 0.68, uc + 0.68, z_foyer_f1_0, z_foyer_f1_1))
        f_openings.append((uc - 0.58, uc + 0.58, z_foyer_f2_0, z_foyer_f2_1))

    mesh.box_local('granite_dark', fox, foy, fdx, fdy, fnx, fny, 0.0, flen, -0.35, 0.05, z_base, z_floor + 0.08)
    _build_pier_spandrel_wall(mesh, fox, foy, fdx, fdy, fnx, fny, flen, z_floor, z_entab1, f_openings, wall_m='render_cream', wall_depth=0.32)

    # Recessed grand theatre doors (warm interior glow, dark timber frames, brass handles) & upper foyer windows
    for uc in f_centers:
        # Ground entrance doorway
        u0, u1 = uc - 0.78, uc + 0.78
        mesh.box_local('shopfront_dark', fox, foy, fdx, fdy, fnx, fny, u0, u0 + 0.12, -0.34, 0.06, z_floor, z_foyer_gf1 - 0.55)
        mesh.box_local('shopfront_dark', fox, foy, fdx, fdy, fnx, fny, u1 - 0.12, u1, -0.34, 0.06, z_floor, z_foyer_gf1 - 0.55)
        mesh.box_local('shopfront_dark', fox, foy, fdx, fdy, fnx, fny, u0, u1, -0.34, 0.06, z_foyer_gf1 - 0.72, z_foyer_gf1 - 0.55)
        mesh.box_local('window_warm', fox, foy, fdx, fdy, fnx, fny, u0 + 0.10, u1 - 0.10, -0.30, -0.24, z_floor + 0.38, z_foyer_gf1 - 0.70)
        mesh.box_local('timber_dark', fox, foy, fdx, fdy, fnx, fny, u0 + 0.10, u1 - 0.10, -0.26, -0.20, z_floor, z_floor + 0.42)
        mesh.box_local('timber_dark', fox, foy, fdx, fdy, fnx, fny, uc - 0.035, uc + 0.035, -0.26, -0.20, z_floor, z_foyer_gf1 - 0.70)
        mesh.box_local('gold', fox, foy, fdx, fdy, fnx, fny, uc - 0.14, uc - 0.10, -0.20, -0.14, z_floor + 0.95, z_floor + 1.45)
        mesh.box_local('gold', fox, foy, fdx, fdy, fnx, fny, uc + 0.10, uc + 0.14, -0.20, -0.14, z_floor + 0.95, z_floor + 1.45)

        # Tall upper foyer windows (piano nobile + attic)
        mesh.recessed_window(
            fox, foy, fdx, fdy, fnx, fny, uc - 0.68, uc + 0.68, z_foyer_f1_0, z_foyer_f1_1,
            reveal_m='trim', frame_m='ivory', glass_m='window_warm', sill_m='trim', lintel_m='trim',
            recess=0.24, mullions=1, transoms=2, sill_proj=0.14, lintel_h=0.22, lintel_proj=0.10,
            keystone=True, pediment='cornice',
        )
        mesh.recessed_window(
            fox, foy, fdx, fdy, fnx, fny, uc - 0.58, uc + 0.58, z_foyer_f2_0, z_foyer_f2_1,
            reveal_m='trim', frame_m='ivory', glass_m='pane', sill_m='trim', lintel_m='trim',
            recess=0.20, mullions=1, transoms=1, sill_proj=0.12, lintel_h=0.18, lintel_proj=0.08,
        )

    # Matching giant Corinthian antae pilasters on the recessed foyer wall
    for k in range(6):
        pu = f_margin + k * f_step
        mesh.pilaster(fox, foy, fdx, fdy, fnx, fny, pu, z_floor, z_entab0, width=0.52, proj=0.18, m='trim', base_h=0.55, cap_h=0.65)
    mesh.cornice_band(fox, foy, fdx, fdy, fnx, fny, 0.0, flen, z_foyer_gf1 - 0.25, m='trim', height=0.35, proj=0.26, steps=2)

    # 4. Ornate West End Glass & Cast-Iron Theatre Entrance Marquee / Canopy
    # Spans across the portico bay and projects 1.15m forward of the colonnade toward Wellington Street
    z_can0 = 16.48
    z_can1 = 17.32
    # Main dark cast-iron canopy frame & illuminated soffit
    mesh.box_local('iron', ox, oy, dx, dy, nx, ny, 0.10, length - 0.10, -portico_depth, 1.15, z_can0, z_can0 + 0.16)
    mesh.box_local('window_warm', ox, oy, dx, dy, nx, ny, 0.45, length - 0.45, -portico_depth + 0.30, 0.90, z_can0 - 0.04, z_can0 + 0.02)
    # Glazed roof skylights set inside canopy frame
    mesh.box_local('glass_clear', ox, oy, dx, dy, nx, ny, 0.35, length - 0.35, -portico_depth + 0.20, 0.95, z_can0 + 0.16, z_can0 + 0.26)
    # Deep theatre marquee fascia board (front + sides) with gilded Art-Deco/Edwardian theatre trim
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, 0.05, length - 0.05, 0.98, 1.22, z_can0, z_can1)
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, 0.05, 0.24, -portico_depth, 1.22, z_can0, z_can1)
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, length - 0.24, length - 0.05, -portico_depth, 1.22, z_can0, z_can1)
    # Gilded marquee cornice & lower trim moldings + illuminated signboard panel
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, 0.0, length, 1.18, 1.28, z_can1 - 0.10, z_can1 + 0.06)
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, 0.0, length, 1.18, 1.26, z_can0 - 0.04, z_can0 + 0.08)
    mesh.box_local('window_warm', ox, oy, dx, dy, nx, ny, 0.85, length - 0.85, 1.21, 1.25, z_can0 + 0.16, z_can1 - 0.16)
    # Iron diagonal suspension tie-rods from columns to front marquee corners
    for uc in (u_cols[0], u_cols[2], u_cols[3], u_cols[-1]):
        mesh.box_local('iron', ox, oy, dx, dy, nx, ny, uc - 0.04, uc + 0.04, 0.0, 1.10, z_can1, z_can1 + 0.10)

    # 5. Entablature, coffered soffit, and triangular pediment crowning the portico
    _add_portico_pediment_and_entablature(
        mesh, ox, oy, dx, dy, nx, ny, length, portico_depth, z_entab0, z_entab1, z_apex
    )


def _decorate_classical_street_facade(
    mesh: ArchMesh,
    edge: dict,
    z_base: float,
    z_gf_top: float,
    z_f1_w0: float, z_f1_w1: float, z_f1_top: float,
    z_f2_w0: float, z_f2_w1: float, z_f2_top: float,
    z_f3_w0: float, z_f3_w1: float,
    z_eave: float,
    n_bays: int,
    has_doors: bool = False,
) -> None:
    """Build a neoclassical cream-stucco & Portland-stone street elevation (Wellington / Exeter St)."""
    ox, oy, dx, dy, nx, ny, length = _edge_frame(edge)
    zg0 = float(edge.get('z_ground_0', 14.0))
    zg1 = float(edge.get('z_ground_1', 14.0))
    z_plinth_top = max(zg0, zg1) + 0.55

    if n_bays <= 0 or length < 2.2:
        # Narrow return / bevel wall: rusticated base, cream stucco upper, continuous cornices
        mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, 0.0, length, -0.32, 0.06, z_base, z_plinth_top)
        mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, 0.0, length, -0.30, 0.02, z_plinth_top, z_gf_top)
        _add_rusticated_band(mesh, ox, oy, dx, dy, nx, ny, 0.05, length - 0.05, z_plinth_top, z_gf_top - 0.25, m='stone_warm', proj=0.08)
        mesh.box_local('render_cream', ox, oy, dx, dy, nx, ny, 0.0, length, -0.30, 0.0, z_gf_top, z_eave)
        mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, length, z_gf_top - 0.30, m='trim', height=0.38, proj=0.26, steps=3)
        mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, length, z_f1_top - 0.14, m='trim', height=0.22, proj=0.16, steps=2)
        mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, length, z_eave - 0.62, m='trim', height=0.62, proj=0.48, steps=3, dentils=True)
        mesh.box_local('trim', ox, oy, dx, dy, nx, ny, 0.0, length, -0.40, 0.08, z_eave, z_eave + 1.15)
        return

    margin = min(1.05, length * 0.12)
    bay_step = (length - 2.0 * margin) / n_bays
    bay_centers = [margin + (k + 0.5) * bay_step for k in range(n_bays)]
    win_w = min(1.55, bay_step * 0.48)
    gf_w = min(1.85, bay_step * 0.56)

    # Ground-floor rusticated base with recessed theatre windows / poster cases / Exeter St access doors
    z_gf_w0 = max(z_plinth_top + 0.25, 16.55)
    z_gf_w1 = z_gf_top - 0.80
    gf_openings: list[tuple[float, float, float, float]] = []
    for k, uc in enumerate(bay_centers):
        if has_doors and (k == 1 or k == n_bays - 2):
            gf_openings.append((uc - gf_w * 0.5, uc + gf_w * 0.5, z_plinth_top - 0.35, z_gf_w1))
        else:
            gf_openings.append((uc - gf_w * 0.5, uc + gf_w * 0.5, z_gf_w0, z_gf_w1))

    # Stepped granite plinth extending cleanly below sloped street down to z_base
    mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, 0.0, length, -0.32, 0.08, z_base, z_plinth_top)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, -0.02, length + 0.02, -0.04, 0.12, z_plinth_top - 0.08, z_plinth_top + 0.06)
    _build_pier_spandrel_wall(mesh, ox, oy, dx, dy, nx, ny, length, z_plinth_top, z_gf_top, gf_openings, wall_m='stone_warm', wall_depth=0.30)

    # Rusticated piers between ground-floor openings
    pier_u = [0.0] + [margin + k * bay_step for k in range(1, n_bays)] + [length]
    for idx_p, pu in enumerate(pier_u):
        if idx_p == 0:
            _add_rusticated_band(mesh, ox, oy, dx, dy, nx, ny, 0.04, max(0.30, bay_centers[0] - gf_w * 0.5 - 0.08), z_plinth_top, z_gf_top - 0.32)
        elif idx_p == len(pier_u) - 1:
            _add_rusticated_band(mesh, ox, oy, dx, dy, nx, ny, min(length - 0.30, bay_centers[-1] + gf_w * 0.5 + 0.08), length - 0.04, z_plinth_top, z_gf_top - 0.32)
        else:
            pw = min(0.85, bay_step - gf_w - 0.16)
            if pw > 0.24:
                _add_rusticated_band(mesh, ox, oy, dx, dy, nx, ny, pu - pw * 0.5, pu + pw * 0.5, z_plinth_top, z_gf_top - 0.32)

    # Ground-floor windows, bronze/gold theatre poster frames, and Exeter Street recessed doors
    for k, uc in enumerate(bay_centers):
        u0, u1 = uc - gf_w * 0.5, uc + gf_w * 0.5
        if has_doors and (k == 1 or k == n_bays - 2):
            # Recessed theatre side entrance / stage-office doors with small iron canopy
            z_d0 = z_plinth_top - 0.35
            mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u0, u0 + 0.12, -0.34, 0.06, z_d0, z_gf_w1)
            mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u1 - 0.12, u1, -0.34, 0.06, z_d0, z_gf_w1)
            mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u0, u1, -0.34, 0.06, z_gf_w1 - 0.16, z_gf_w1)
            mesh.box_local('window_warm', ox, oy, dx, dy, nx, ny, u0 + 0.12, u1 - 0.12, -0.28, -0.22, z_d0 + 0.45, z_gf_w1 - 0.16)
            mesh.box_local('timber_dark', ox, oy, dx, dy, nx, ny, u0 + 0.12, u1 - 0.12, -0.24, -0.18, z_d0, z_d0 + 0.48)
            mesh.box_local('timber_dark', ox, oy, dx, dy, nx, ny, uc - 0.03, uc + 0.03, -0.24, -0.18, z_d0, z_gf_w1 - 0.16)
            # Small glazed iron hood over side entrance
            mesh.box_local('iron', ox, oy, dx, dy, nx, ny, u0 - 0.12, u1 + 0.12, 0.02, 0.88, z_gf_w1 + 0.04, z_gf_w1 + 0.18)
            mesh.box_local('glass_clear', ox, oy, dx, dy, nx, ny, u0, u1, 0.08, 0.80, z_gf_w1 + 0.18, z_gf_w1 + 0.24)
        else:
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny, u0, u1, z_gf_w0, z_gf_w1,
                reveal_m='trim', frame_m='shopfront_dark', glass_m='window_warm', sill_m='trim', lintel_m='trim',
                recess=0.24, mullions=1, transoms=1, sill_proj=0.14, lintel_h=0.24, lintel_proj=0.10, keystone=True,
            )

    # Upper storeys: cream stucco wall with recessed classical windows
    upper_openings: list[tuple[float, float, float, float]] = []
    for uc in bay_centers:
        u0, u1 = uc - win_w * 0.5, uc + win_w * 0.5
        upper_openings.append((u0, u1, z_f1_w0, z_f1_w1))
        upper_openings.append((u0, u1, z_f2_w0, z_f2_w1))
        upper_openings.append((u0, u1, z_f3_w0, z_f3_w1))

    _build_pier_spandrel_wall(mesh, ox, oy, dx, dy, nx, ny, length, z_gf_top, z_eave, upper_openings, wall_m='render_cream', wall_depth=0.30)

    for k, uc in enumerate(bay_centers):
        u0, u1 = uc - win_w * 0.5, uc + win_w * 0.5
        # 1st floor (Piano Nobile): alternating triangular/cornice pediments & Juliet iron balconies
        ped = 'triangular' if (k % 2 == 0) else 'cornice'
        mesh.recessed_window(
            ox, oy, dx, dy, nx, ny, u0, u1, z_f1_w0, z_f1_w1,
            reveal_m='trim', frame_m='ivory', glass_m='pane', sill_m='trim', lintel_m='trim',
            recess=0.24, mullions=1, transoms=2, sill_proj=0.16, lintel_h=0.22, lintel_proj=0.11,
            keystone=True, pediment=ped, balcony=True, iron_m='iron',
        )
        # 2nd floor: classical cornice hood
        mesh.recessed_window(
            ox, oy, dx, dy, nx, ny, u0, u1, z_f2_w0, z_f2_w1,
            reveal_m='trim', frame_m='ivory', glass_m='pane', sill_m='trim', lintel_m='trim',
            recess=0.22, mullions=1, transoms=1, sill_proj=0.14, lintel_h=0.20, lintel_proj=0.09,
            keystone=True, pediment='cornice',
        )
        # Attic / 3rd floor: compact classical square-ish windows below main cornice
        mesh.recessed_window(
            ox, oy, dx, dy, nx, ny, u0, u1, z_f3_w0, z_f3_w1,
            reveal_m='trim', frame_m='ivory', glass_m='pane', sill_m='trim', lintel_m='trim',
            recess=0.20, mullions=1, transoms=1, sill_proj=0.12, lintel_h=0.16, lintel_proj=0.08,
        )

    # Giant classical pilasters articulating every bay (1st-3rd storeys)
    pilaster_positions = [0.42] + [margin + k * bay_step for k in range(1, n_bays)] + [length - 0.42]
    for idx_p, pu in enumerate(pilaster_positions):
        is_end = (idx_p == 0 or idx_p == len(pilaster_positions) - 1)
        pw = 0.62 if is_end else min(0.46, max(0.32, (bay_step - win_w) * 0.42))
        mesh.pilaster(
            ox, oy, dx, dy, nx, ny, pu, z_gf_top, z_eave - 0.62,
            width=pw, proj=0.16 if is_end else 0.12, m='trim' if is_end else 'stone',
            base_h=0.45, cap_h=0.52,
        )

    # Continuous classical entablatures, string courses & main dentil cornice
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, length, z_gf_top - 0.30, m='trim', height=0.38, proj=0.28, steps=3)
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, length, z_f1_top - 0.14, m='trim', height=0.22, proj=0.16, steps=2)
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, length, z_f2_top - 0.12, m='trim', height=0.20, proj=0.14, steps=2)
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, length, z_eave - 0.62, m='trim', height=0.62, proj=0.50, steps=3, dentils=True)

    # Pierced classical stone balustrade parapet above main cornice
    _add_parapet_balustrade(mesh, ox, oy, dx, dy, nx, ny, 0.0, length, z_eave, parapet_h=1.18, pier_positions=pilaster_positions, m='trim')


def _decorate_brick_stage_facade(
    mesh: ArchMesh,
    edge: dict,
    z_base: float,
    z_gf_top: float,
    z_f1_w0: float, z_f1_w1: float, z_f1_top: float,
    z_f2_w0: float, z_f2_w1: float, z_f2_top: float,
    z_f3_w0: float, z_f3_w1: float,
    z_eave: float,
    is_burleigh: bool = True,
) -> None:
    """Build the London stock-brick & Portland-stone theatre flank / stage-door elevation (Burleigh St / South)."""
    ox, oy, dx, dy, nx, ny, length = _edge_frame(edge)
    zg0 = float(edge.get('z_ground_0', 14.5))
    zg1 = float(edge.get('z_ground_1', 14.5))
    z_plinth_top = max(zg0, zg1) + 0.55

    n_bays = max(2, int(round(length / 4.2)))
    margin = 1.05
    bay_step = (length - 2.0 * margin) / n_bays
    bay_centers = [margin + (k + 0.5) * bay_step for k in range(n_bays)]
    win_w = min(1.48, bay_step * 0.44)

    # Ground plinth
    mesh.box_local('stone_dark', ox, oy, dx, dy, nx, ny, 0.0, length, -0.32, 0.06, z_base, z_plinth_top)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, 0.0, length, -0.04, 0.10, z_plinth_top - 0.06, z_plinth_top + 0.06)

    # Openings (Burleigh Street has stage door + dressing-room windows; south flank has sparser service windows)
    openings: list[tuple[float, float, float, float]] = []
    z_gf_w0 = max(z_plinth_top + 0.35, 16.50)
    z_gf_w1 = z_gf_top - 0.85

    for k, uc in enumerate(bay_centers):
        u0, u1 = uc - win_w * 0.5, uc + win_w * 0.5
        if is_burleigh and k == 1:
            # Stage door opening
            openings.append((uc - 0.95, uc + 0.95, z_plinth_top - 0.25, z_gf_w1))
        elif is_burleigh or (k % 2 == 0):
            openings.append((u0, u1, z_gf_w0, z_gf_w1))

        # Upper-level windows (tall recessed brick bays on Burleigh St, sparser on south service flank)
        if is_burleigh or (k % 2 == 0):
            openings.append((u0, u1, z_f1_w0, z_f1_w1))
            openings.append((u0, u1, z_f2_w0, z_f2_w1))
            openings.append((u0, u1, z_f3_w0, z_f3_w1))

    _build_pier_spandrel_wall(mesh, ox, oy, dx, dy, nx, ny, length, z_plinth_top, z_eave, openings, wall_m='stock', wall_depth=0.30)

    # Populate windows & Burleigh Street stage door
    for k, uc in enumerate(bay_centers):
        u0, u1 = uc - win_w * 0.5, uc + win_w * 0.5
        if is_burleigh and k == 1:
            z_d0 = z_plinth_top - 0.25
            mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, uc - 0.95, uc - 0.83, -0.32, 0.06, z_d0, z_gf_w1)
            mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, uc + 0.83, uc + 0.95, -0.32, 0.06, z_d0, z_gf_w1)
            mesh.box_local('timber_dark', ox, oy, dx, dy, nx, ny, uc - 0.83, uc + 0.83, -0.26, -0.18, z_d0, z_gf_w1 - 0.45)
            mesh.box_local('window_warm', ox, oy, dx, dy, nx, ny, uc - 0.80, uc + 0.80, -0.26, -0.20, z_gf_w1 - 0.45, z_gf_w1 - 0.08)
            # Cast-iron stage door canopy
            mesh.box_local('iron', ox, oy, dx, dy, nx, ny, uc - 1.15, uc + 1.15, 0.0, 0.85, z_gf_w1 + 0.05, z_gf_w1 + 0.18)
        elif is_burleigh or (k % 2 == 0):
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny, u0, u1, z_gf_w0, z_gf_w1,
                reveal_m='stock', frame_m='ivory', glass_m='pane', sill_m='trim', lintel_m='trim',
                recess=0.20, mullions=1, transoms=1, sill_proj=0.10, lintel_h=0.18, lintel_proj=0.06,
            )

        if is_burleigh or (k % 2 == 0):
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny, u0, u1, z_f1_w0, z_f1_w1,
                reveal_m='stock', frame_m='ivory', glass_m='pane', sill_m='trim', lintel_m='trim',
                recess=0.22, mullions=1, transoms=2, sill_proj=0.12, lintel_h=0.20, lintel_proj=0.07, keystone=is_burleigh,
            )
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny, u0, u1, z_f2_w0, z_f2_w1,
                reveal_m='stock', frame_m='ivory', glass_m='pane', sill_m='trim', lintel_m='trim',
                recess=0.20, mullions=1, transoms=1, sill_proj=0.11, lintel_h=0.18, lintel_proj=0.06,
            )
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny, u0, u1, z_f3_w0, z_f3_w1,
                reveal_m='stock', frame_m='ivory', glass_m='pane', sill_m='trim', lintel_m='trim',
                recess=0.18, mullions=1, transoms=1, sill_proj=0.10, lintel_h=0.16, lintel_proj=0.05,
            )

    # Brick structural pilasters & stone string courses
    for k in range(n_bays + 1):
        pu = margin + k * bay_step
        if 0.35 < pu < length - 0.35:
            mesh.pilaster(ox, oy, dx, dy, nx, ny, pu, z_plinth_top, z_eave - 0.40, width=0.50, proj=0.12, m='brick', base_h=0.35, cap_h=0.32)

    mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, length, z_gf_top - 0.22, m='trim', height=0.26, proj=0.16, steps=2)
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, length, z_f1_top - 0.12, m='trim', height=0.18, proj=0.12, steps=2)
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, length, z_eave - 0.42, m='trim', height=0.42, proj=0.30, steps=3, dentils=is_burleigh)

    # Brick parapet with stone coping
    mesh.box_local('stock', ox, oy, dx, dy, nx, ny, 0.0, length, -0.36, 0.02, z_eave, z_eave + 0.92)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, -0.02, length + 0.02, -0.40, 0.08, z_eave + 0.92, z_eave + 1.08)


def _add_stage_fly_tower(
    mesh: ArchMesh,
    poly_main: sg.Polygon,
    ang_main: float,
    z_eave: float,
    z_fly_top: float,
) -> None:
    """Build the monumental articulated Lyceum stage fly tower on the western half of the site."""
    # Locate the stage fly tower cleanly on the western (Burleigh Street) half of the theatre,
    # strictly clipped inside poly_main inset by 2.0m so it never breaches any street facade.
    safe_poly = poly_main.buffer(-2.0, join_style=2)
    if safe_poly.is_empty:
        return

    # Oriented bounding box in the theatre's natural axis (aligned with Exeter Street)
    c, s = cos(ang_main), sin(ang_main)
    cx_fly, cy_fly = -232.0, 183.5
    # Rectangular stage house footprint ~19.5m (E-W) x 24.5m (N-S) rotated by ang_main
    hl, hw = 9.75, 12.25
    rect_pts = [
        (cx_fly + u * c - v * s, cy_fly + u * s + v * c)
        for u, v in ((-hl, -hw), (hl, -hw), (hl, hw), (-hl, hw))
    ]
    fly_poly = safe_poly.intersection(sg.Polygon(rect_pts))
    if fly_poly.is_empty or fly_poly.area < 40.0:
        return
    if fly_poly.geom_type != 'Polygon':
        fly_poly = max(fly_poly.geoms, key=lambda g: g.area)
    fly_poly = sh.orient_polygons(fly_poly)

    z0 = z_eave - 0.50
    z_band1 = z_eave + 4.40
    z_band2 = z_fly_top - 1.70
    z_cornice = z_fly_top - 0.45

    # Core stage fly tower walls & roof deck
    mesh.extrude_polygon_walls('stock', fly_poly, z0, z_fly_top)
    mesh.cap_polygon('lead', fly_poly, z_fly_top)

    # Articulate every face of the fly tower with corner pilasters, recessed blind bays, stone bands, and louver clerestory
    pts = list(fly_poly.exterior.coords)
    for a, b in zip(pts, pts[1:]):
        ox, oy, dx, dy, nx, ny, length = _make_edge_from_pts(a, b)
        if length < 2.5:
            continue

        # Horizontal Portland stone belt courses & top cornice
        mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, length, z_band1, m='trim', height=0.34, proj=0.20, steps=2)
        mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, length, z_band2, m='trim', height=0.28, proj=0.18, steps=2)
        mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, length, z_cornice, m='trim', height=0.48, proj=0.34, steps=3)

        # Brick & stone pilasters dividing the fly tower into monumental vertical bays
        n_b = max(2, int(round(length / 4.8)))
        for k in range(n_b + 1):
            pu = length * k / n_b
            pw = 0.72 if (k == 0 or k == n_b) else 0.52
            pu_c = max(pw * 0.5, min(length - pw * 0.5, pu))
            mesh.pilaster(ox, oy, dx, dy, nx, ny, pu_c, z_eave, z_cornice, width=pw, proj=0.18, m='stone' if (k == 0 or k == n_b) else 'brick', base_h=0.45, cap_h=0.40)

        # Upper clerestory smoke-vent louver panels between pilasters
        for k in range(n_b):
            u0 = length * k / n_b + 0.65
            u1 = length * (k + 1) / n_b - 0.65
            if u1 - u0 > 1.2:
                mesh.box_local('iron', ox, oy, dx, dy, nx, ny, u0, u1, -0.04, 0.08, z_band2 + 0.36, z_cornice - 0.18)
                # Horizontal louver slats
                for lv in range(3):
                    zl = z_band2 + 0.52 + lv * 0.24
                    if zl < z_cornice - 0.22:
                        mesh.box_local('steel', ox, oy, dx, dy, nx, ny, u0 + 0.08, u1 - 0.08, 0.06, 0.13, zl, zl + 0.07)

        # Parapet coping around fly tower roof
        mesh.box_local('trim', ox, oy, dx, dy, nx, ny, 0.0, length, -0.34, 0.06, z_fly_top, z_fly_top + 0.52)

    # Rooftop smoke-vent lantern / gridiron monitor & HVAC plant housings (peak ~39.55m, matching lidar_p95=39.77m)
    fcx, fcy = float(fly_poly.centroid.x), float(fly_poly.centroid.y)
    # Central stage gridiron smoke-vent lantern
    mesh.block('zinc', fcx, fcy, z_fly_top, 8.2, 6.4, 1.15, ang_main, top='lead')
    mesh.block('skylight', fcx, fcy, z_fly_top + 1.15, 7.6, 5.8, 0.42, ang_main, top='lead')
    mesh.block('iron', fcx, fcy, z_fly_top + 1.57, 7.8, 0.22, 0.18, ang_main)
    # Flanking louvered rooftop plant enclosures
    px_off = 5.4
    mesh.block('steel', fcx - px_off * s, fcy + px_off * c, z_fly_top, 4.4, 2.8, 1.35, ang_main, top='zinc')
    mesh.block('steel', fcx + px_off * s, fcy - px_off * c, z_fly_top, 4.2, 2.6, 1.25, ang_main, top='zinc')


def build_refined(spec: dict) -> list:
    """Build high-detail 3D mesh for the Lyceum Theatre (21 Wellington Street, London)."""
    mesh = ArchMesh(spec['label'])

    poly_spec = spec['polygons'][0]
    ext_pts = poly_spec['exterior']
    edges = poly_spec['edges']

    # Separate the projecting Wellington Street Corinthian portico (V6-V7-V8-V9) from the main building mass
    # Exterior ring has 13 unique vertices V0..V12 (ext_pts[13] == ext_pts[0]).
    v6 = (float(ext_pts[6][0]), float(ext_pts[6][1]))
    v9 = (float(ext_pts[9][0]), float(ext_pts[9][1]))
    main_pts = [tuple(ext_pts[i]) for i in (0, 1, 2, 3, 4, 5, 6, 9, 10, 11, 12)]
    poly_main = sh.orient_polygons(sg.Polygon(main_pts))

    # Grounding & storey elevation schedule
    # Sloped site: z_ground_min=12.42 (Wellington St) .. z_ground_max=16.17 (Exeter St)
    # LiDAR: p50=32.06 (auditorium roof), p75=37.79 (stage fly tower), p95=39.77 (fly tower lantern/plant)
    z_base = float(spec['z_ground_min']) - 1.50   # 10.92m (strictly <= z_ground_min - 1.5)
    z_street_wellington = float(spec['z_ground_min'])  # 12.42m

    z_gf_top = 18.25                              # Top of rusticated ground storey / portico marquee datum
    z_f1_w0, z_f1_w1 = 19.05, 21.75               # 1st floor (Piano Nobile) tall classical windows
    z_f1_top = 22.45
    z_f2_w0, z_f2_w1 = 23.10, 25.15               # 2nd floor windows
    z_f2_top = 25.65
    z_f3_w0, z_f3_w1 = 25.95, 26.85               # Attic / 3rd floor frieze windows below main cornice
    z_eave = 27.60                                # Main neoclassical cornice top (aligns with portico entablature)

    # Portico vertical proportions
    z_portico_entab0 = 25.10                      # Top of Corinthian capitals / bottom of architrave
    z_portico_entab1 = z_eave                     # 27.60m top of portico cornice
    z_portico_apex = 30.70                        # Pediment apex

    # Roof & Fly Tower elevations
    z_aud_ridge = 32.15                           # Auditorium hipped roof deck (matches lidar_p50=32.06m)
    z_fly_top = 37.80                             # Stage fly tower main parapet/deck (matches lidar_p75=37.79m)

    # 1. Inner structural masonry core for main building (inset 0.30m for true 3D window depth)
    inner_core = poly_main.buffer(-0.30, join_style=2)
    if not inner_core.is_empty:
        inner_core = sh.orient_polygons(inner_core)
        mesh.extrude_polygon_walls('stone_dark', inner_core, z_base, z_eave)
        mesh.cap_polygon('lead', inner_core, z_eave)

    # 2. Iconic Giant Hexastyle Corinthian Portico on Wellington Street (Edges 6, 7, 8)
    _add_wellington_portico(
        mesh,
        edge7=edges[7],
        v6=v6,
        v9=v9,
        z_base=z_base,
        z_street=z_street_wellington,
        z_entab0=z_portico_entab0,
        z_entab1=z_portico_entab1,
        z_apex=z_portico_apex,
    )

    # 3. Decorate every remaining perimeter edge of the main building
    for idx, edge in enumerate(edges):
        # Skip the 3 portico projection edges (already built as open colonnade)
        if idx in (6, 7, 8):
            continue

        ox, oy, dx, dy, nx, ny, length = _edge_frame(edge)
        is_party = bool(edge.get('is_party_wall', False))

        if is_party:
            # Edge 2 (7.16m): clean flush party wall against Strand-fronting neighbour
            mesh.box_local('stock', ox, oy, dx, dy, nx, ny, 0.0, length, -0.32, 0.0, z_base, z_eave)
            mesh.box_local('trim', ox, oy, dx, dy, nx, ny, 0.0, length, -0.36, 0.0, z_eave, z_eave + 0.85)
            continue

        if idx in (0, 1):
            # Burleigh Street (west elevation, 11.69m + 25.51m): brick & stone stage-house facade
            _decorate_brick_stage_facade(
                mesh, edge, z_base, z_gf_top,
                z_f1_w0, z_f1_w1, z_f1_top,
                z_f2_w0, z_f2_w1, z_f2_top,
                z_f3_w0, z_f3_w1, z_eave,
                is_burleigh=True,
            )
        elif idx == 3:
            # South rear elevation facing Strand lightwell/court (48.67m)
            _decorate_brick_stage_facade(
                mesh, edge, z_base, z_gf_top,
                z_f1_w0, z_f1_w1, z_f1_top,
                z_f2_w0, z_f2_w1, z_f2_top,
                z_f3_w0, z_f3_w1, z_eave,
                is_burleigh=False,
            )
        elif idx in (4, 5, 11):
            # Short Wellington St south return & Exeter St corner bevel
            _decorate_classical_street_facade(
                mesh, edge, z_base, z_gf_top,
                z_f1_w0, z_f1_w1, z_f1_top,
                z_f2_w0, z_f2_w1, z_f2_top,
                z_f3_w0, z_f3_w1, z_eave,
                n_bays=0,
            )
        elif idx == 9:
            # Wellington Street north wing beside portico (5.96m -> 2 bays)
            _decorate_classical_street_facade(
                mesh, edge, z_base, z_gf_top,
                z_f1_w0, z_f1_w1, z_f1_top,
                z_f2_w0, z_f2_w1, z_f2_top,
                z_f3_w0, z_f3_w1, z_eave,
                n_bays=2,
            )
        elif idx == 10:
            # Splayed Wellington / Exeter Street NE corner pavilion (16.00m -> 4 grand bays)
            _decorate_classical_street_facade(
                mesh, edge, z_base, z_gf_top,
                z_f1_w0, z_f1_w1, z_f1_top,
                z_f2_w0, z_f2_w1, z_f2_top,
                z_f3_w0, z_f3_w1, z_eave,
                n_bays=4,
                has_doors=True,
            )
        elif idx == 12:
            # Exeter Street long north elevation (46.14m -> 11 classical bays with theatre entrances)
            _decorate_classical_street_facade(
                mesh, edge, z_base, z_gf_top,
                z_f1_w0, z_f1_w1, z_f1_top,
                z_f2_w0, z_f2_w1, z_f2_top,
                z_f3_w0, z_f3_w1, z_eave,
                n_bays=11,
                has_doors=True,
            )

    # 4. Auditorium pitched/hipped dark slate roof over the main theatre footprint (z = 27.60 .. 32.15m)
    mesh.mansard_roof(
        poly_main,
        z_eave=z_eave,
        z_top=z_aud_ridge,
        inset=3.80,
        slope_m='slate_dark',
        cap_m='lead',
        parapet_m='trim',
        parapet_h=0.0,  # Parapets & balustrades are already articulated per-edge above
    )

    # Auditorium glazed roof lantern / ventilation cupola on eastern half of auditorium roof
    ang_exeter = atan2(float(edges[12]['dir'][1]), float(edges[12]['dir'][0]))
    aud_x, aud_y = -205.5, 185.0
    if poly_main.buffer(-4.0).contains(sg.Point(aud_x, aud_y)):
        mesh.block('lead', aud_x, aud_y, z_aud_ridge, 7.2, 4.6, 0.55, ang_exeter)
        mesh.block('skylight', aud_x, aud_y, z_aud_ridge + 0.55, 6.6, 4.0, 0.58, ang_exeter, top='lead')
        mesh.block('iron', aud_x, aud_y, z_aud_ridge + 1.13, 6.8, 0.16, 0.12, ang_exeter)

    # 5. Monumental Articulated Stage Fly Tower on western half (z = 27.60 .. 37.80m, lantern to 39.55m)
    _add_stage_fly_tower(mesh, poly_main, ang_exeter, z_eave=z_eave, z_fly_top=z_fly_top)

    # 6. Traditional London brick chimney stacks along the south & east auditorium roof perimeter
    ch1_x, ch1_y = -196.5, 174.5
    if poly_main.buffer(-2.0).contains(sg.Point(ch1_x, ch1_y)):
        mesh.chimney_stack(ch1_x, ch1_y, z_aud_ridge - 0.60, l=2.4, w=0.95, h=2.4, ang=ang_exeter, body_m='stock', cap_m='trim', pot_m='terracotta', n_pots=4)

    ch2_x, ch2_y = -211.0, 200.5
    if poly_main.buffer(-2.0).contains(sg.Point(ch2_x, ch2_y)):
        mesh.chimney_stack(ch2_x, ch2_y, z_aud_ridge - 0.60, l=2.2, w=0.90, h=2.2, ang=ang_exeter, body_m='stock', cap_m='trim', pot_m='terracotta', n_pots=3)

    return mesh.to_payload()
