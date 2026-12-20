"""Refined 3D architectural model of 42 Tavistock Street, Covent Garden (London WC2E 7PB).

OSM ID: 670920485
Historic Name: 42 Tavistock Street (part of 40 & 42 Tavistock Street, formerly 1 York Street),
Grade II listed (Historic England Listing No. 1276087, built c. 1830-40).
Style: Late-Georgian / Early-Victorian London stock brick corner terrace shop-house at the
south-west junction of Tavistock Street and Catherine Street, Covent Garden.

Key architectural features:
- Grounded dark granite plinth/stallriser extending below lowest pavement datum (z_ground_min - 1.5m)
- Classic Covent Garden dark-painted timber wrap-around shopfront with splayed corner entrance,
  glazed fanlight, multi-pane display bays, console-bracketed pilasters, gold-ruled fascia,
  moulded cornice, and separate Catherine Street upper-floor stair entrance
- Three upper storeys of London stock brick with recessed multi-pane timber sash windows,
  projecting stone sills, gauged lintels with keystones, and wrought-iron first-floor window guards
- Stepped classical stone crowning cornice with dentils and coped brick parapet, cleanly
  terminating at the flush west and south party walls
- Steep dark Welsh slate mansard roof with lead-cheeked dormers aligned to the street bays,
  flat lead roof deck with standing seams and skylight, and London stock brick chimney stacks
  with stone caps and terracotta pots along the party walls
"""
from __future__ import annotations

from math import atan2, cos, sin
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
        if wz0 > z_lo + 0.02:
            mesh.box_local(m, ox, oy, dx, dy, nx, ny, u0c, u1c, d0, d1, z_lo, wz0)
        if z_hi > wz1 + 0.02:
            mesh.box_local(m, ox, oy, dx, dy, nx, ny, u0c, u1c, d0, d1, wz1, z_hi)
        u_cur = max(u_cur, u1c)

    if el > u_cur + 0.02:
        mesh.box_local(m, ox, oy, dx, dy, nx, ny, u_cur, el, d0, d1, z_lo, z_hi)


def _add_shopfront_pilaster(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    uc: float, z0: float, z_fascia_bot: float, z_cornice_bot: float,
    width: float = 0.28, proj: float = 0.14,
) -> None:
    """Traditional Covent Garden timber shopfront pilaster with plinth base and console bracket."""
    hw = width * 0.5
    # Granite base block
    mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, uc - hw - 0.02, uc + hw + 0.02, -0.02, proj + 0.03, z0, z0 + 0.55)
    # Dark painted timber shaft with recessed inner panel relief
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, uc - hw, uc + hw, -0.02, proj, z0 + 0.55, z_fascia_bot)
    if width >= 0.24:
        mesh.box_local('timber_dark', ox, oy, dx, dy, nx, ny, uc - hw * 0.55, uc + hw * 0.55, proj - 0.01, proj + 0.02, z0 + 0.72, z_fascia_bot - 0.18)
    # Moulded necking & projecting console corbel bracket flanking the fascia
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, uc - hw - 0.03, uc + hw + 0.03, -0.02, proj + 0.05, z_fascia_bot - 0.14, z_fascia_bot)
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, uc - hw * 0.85, uc + hw * 0.85, 0.0, proj + 0.11, z_fascia_bot, z_cornice_bot)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, uc - hw - 0.02, uc + hw + 0.02, 0.02, proj + 0.13, z_cornice_bot - 0.10, z_cornice_bot)


def _add_shop_display_bay(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z_plinth_top: float, z_stall_top: float, z_fascia_bot: float,
    panes: int = 3,
) -> None:
    """Recessed multi-pane Georgian/Victorian shop display window with panelled stallriser."""
    w = u1 - u0
    if w < 0.50:
        return
    # Timber-panelled stallriser above granite plinth
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u0, u1, -0.14, 0.08, z_plinth_top, z_stall_top)
    mesh.box_local('timber_dark', ox, oy, dx, dy, nx, ny, u0 + 0.10, u1 - 0.10, 0.05, 0.10, z_plinth_top + 0.12, z_stall_top - 0.12)
    # Projecting timber sill
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u0 - 0.03, u1 + 0.03, -0.16, 0.15, z_stall_top - 0.06, z_stall_top + 0.05)

    # Recessed glazing plane
    z_g0 = z_stall_top + 0.05
    z_g1 = z_fascia_bot - 0.06
    z_transom = z_g1 - 0.56
    recess = 0.22
    gd = -recess + 0.04
    mesh.box_local('window_warm', ox, oy, dx, dy, nx, ny, u0 + 0.04, u1 - 0.04, gd - 0.03, gd, z_g0, z_g1)

    # Perimeter timber frame, transom bar, and vertical glazing mullions
    fd0, fd1 = gd, gd + 0.07
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u0, u0 + 0.06, -recess, 0.06, z_g0, z_g1)
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u1 - 0.06, u1, -recess, 0.06, z_g0, z_g1)
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u0, u1, -recess, 0.06, z_g1 - 0.06, z_g1)
    # Transom rail for upper fanlight strip
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u0 + 0.04, u1 - 0.04, fd0, fd1 + 0.02, z_transom - 0.035, z_transom + 0.035)
    for i in range(1, panes):
        um = u0 + w * i / panes
        mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, um - 0.028, um + 0.028, fd0, fd1, z_g0, z_g1)


def _add_shop_doorway(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, zg_min: float, z_floor: float, z_fascia_bot: float,
    is_corner: bool = False,
) -> None:
    """Recessed dark-timber shop or upper-stair entrance door with glazed fanlight and brass pull."""
    w = u1 - u0
    um = 0.5 * (u0 + u1)
    recess = 0.34 if is_corner else 0.28
    z_top = z_fascia_bot - 0.06
    z_transom = z_top - 0.58

    # Granite threshold step
    mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, u0 - 0.04, u1 + 0.04, -recess, 0.16, zg_min - 0.25, z_floor)
    # Deep jamb linings & transom bar
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u0, u0 + 0.07, -recess, 0.05, z_floor, z_top)
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u1 - 0.07, u1, -recess, 0.05, z_floor, z_top)
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u0, u1, -recess, 0.05, z_transom - 0.04, z_transom + 0.04)
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u0, u1, -recess, 0.05, z_top - 0.06, z_top)

    # Recessed panelled timber door + glazed upper vision panel + transom fanlight
    gd = -recess + 0.05
    mesh.box_local('timber_dark', ox, oy, dx, dy, nx, ny, u0 + 0.06, u1 - 0.06, gd - 0.04, gd, z_floor, z_floor + 0.96)
    mesh.box_local('window_warm', ox, oy, dx, dy, nx, ny, u0 + 0.12, u1 - 0.12, gd - 0.03, gd, z_floor + 0.96, z_transom - 0.04)
    mesh.box_local('window_warm', ox, oy, dx, dy, nx, ny, u0 + 0.07, u1 - 0.07, gd - 0.03, gd, z_transom + 0.04, z_top - 0.06)
    # Door frame stiles & brass/gold handle
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u0 + 0.06, u0 + 0.13, gd, gd + 0.03, z_floor, z_transom)
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u1 - 0.13, u1 - 0.06, gd, gd + 0.03, z_floor, z_transom)
    handle_u = um + w * 0.22
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, handle_u - 0.02, handle_u + 0.02, gd + 0.02, gd + 0.07, z_floor + 0.88, z_floor + 1.18)


def _add_shopfront_fascia_and_cornice(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z_fascia_bot: float, z_cornice_bot: float, z_cornice_top: float,
) -> None:
    """Continuous dark fascia signboard with gold trim strips and moulded projecting shop cornice."""
    # Main fascia board
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u0, u1, -0.02, 0.16, z_fascia_bot, z_cornice_bot)
    # Subtle gold framing rules on fascia
    if u1 - u0 > 0.75:
        mesh.box_local('gold', ox, oy, dx, dy, nx, ny, u0 + 0.16, u1 - 0.16, 0.15, 0.18, z_fascia_bot + 0.07, z_fascia_bot + 0.10)
        mesh.box_local('gold', ox, oy, dx, dy, nx, ny, u0 + 0.16, u1 - 0.16, 0.15, 0.18, z_cornice_bot - 0.10, z_cornice_bot - 0.07)
    # Stepped projecting shopfront cornice with lead weather flashing
    h = z_cornice_top - z_cornice_bot
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u0, u1, -0.02, 0.24, z_cornice_bot, z_cornice_bot + h * 0.45)
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u0, u1, -0.02, 0.34, z_cornice_bot + h * 0.45, z_cornice_top - 0.05, top_m='lead')
    mesh.box_local('lead', ox, oy, dx, dy, nx, ny, u0, u1, -0.02, 0.36, z_cornice_top - 0.05, z_cornice_top)


def _add_window_guard(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z0: float,
) -> None:
    """Delicate Georgian/Regency black wrought-iron window guard railing on first-floor sashes."""
    w = u1 - u0
    if w < 0.55:
        return
    z_rail = z0 + 0.52
    mesh.box_local('iron', ox, oy, dx, dy, nx, ny, u0 - 0.04, u1 + 0.04, 0.10, 0.15, z_rail, z_rail + 0.04)
    mesh.box_local('iron', ox, oy, dx, dy, nx, ny, u0 - 0.04, u1 + 0.04, 0.10, 0.15, z0 + 0.06, z0 + 0.10)
    n_bars = max(4, int(w / 0.16))
    for k in range(n_bars + 1):
        ub = (u0 - 0.02) + (w + 0.04) * k / n_bars
        mesh.box_local('iron', ox, oy, dx, dy, nx, ny, ub - 0.011, ub + 0.011, 0.11, 0.14, z0 + 0.02, z_rail + 0.02)


def _add_clean_cornice(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    el: float, z: float,
    trim_start: bool, trim_end: bool,
    m: str = 'trim', height: float = 0.50, proj: float = 0.40, steps: int = 3, dentils: bool = True,
) -> None:
    """Stepped classical cornice that terminates cleanly flush against adjacent party walls."""
    for k in range(steps):
        t0 = k / steps
        t1 = (k + 1) / steps
        p = proj * (0.35 + 0.65 * t1)
        u0 = 0.0 if trim_start else -p * 0.25
        u1 = el if trim_end else el + p * 0.25
        mesh.box_local(m, ox, oy, dx, dy, nx, ny, u0, u1, -0.02, p, z + height * t0, z + height * t1)
    if dentils and el > 1.8:
        pitch = 0.34
        u_start = 0.18
        u_end = el - 0.18
        n = max(1, int((u_end - u_start) / pitch))
        for i in range(n):
            ud = u_start + (i + 0.5) * ((u_end - u_start) / n)
            mesh.box_local(m, ox, oy, dx, dy, nx, ny, ud - 0.065, ud + 0.065, 0.0, proj * 0.55, z - 0.12, z + 0.01)


def _add_skylight(
    mesh: ArchMesh, cx: float, cy: float, z_base: float,
    length: float, width: float, height: float, ang: float,
) -> None:
    """Compact hipped Victorian roof skylight with lead curb and iron glazing bars."""
    curb_h = 0.16
    mesh.block('lead', cx, cy, z_base, length, width, curb_h, ang)
    c, s = cos(ang), sin(ang)
    hl, hw = length * 0.46, width * 0.46
    rl, rw = length * 0.24, width * 0.05
    z0 = z_base + curb_h
    z1 = z_base + height

    def pt(u: float, v: float, z: float) -> tuple[float, float, float]:
        return (cx + u * c - v * s, cy + u * s + v * c, z)

    b0, b1, b2, b3 = pt(-hl, -hw, z0), pt(hl, -hw, z0), pt(hl, hw, z0), pt(-hl, hw, z0)
    t0, t1, t2, t3 = pt(-rl, -rw, z1), pt(rl, -rw, z1), pt(rl, rw, z1), pt(-rl, rw, z1)
    mesh.quad('skylight', b0, b1, t1, t0)
    mesh.quad('skylight', b1, b2, t2, t1)
    mesh.quad('skylight', b2, b3, t3, t2)
    mesh.quad('skylight', b3, b0, t0, t3)
    mesh.quad('lead', t0, t1, t2, t3)
    mesh.block('iron', cx, cy, z1, rl * 2.05, 0.06, 0.06, ang)


def build_refined(spec: dict) -> list:
    """Construct the refined 3D mesh payload for 42 Tavistock Street (OSM 670920485)."""
    mesh = ArchMesh(spec['label'])

    poly_data = spec['polygons'][0]
    ext_coords = [(float(p[0]), float(p[1])) for p in poly_data['exterior']]
    poly = sh.orient_polygons(Polygon(ext_coords))
    edges = poly_data['edges']
    n_edges = len(edges)

    # Vertical datum levels calibrated to:
    # z_ground_min=17.25, z_ground_max=17.66, z_current_max=35.18,
    # lidar_p50=34.78, lidar_p75=35.29, lidar_p95=35.92
    zg_min = float(spec['z_ground_min'])
    z_base = zg_min - 1.50         # 15.75 m (foundation 1.5m below lowest ground)
    z_plinth_top = 17.85           # Top of dark granite street plinth
    z_stall_top = 18.55            # Top of shopfront panelled stallriser
    z_fascia_bot = 21.10           # Bottom of shopfront fascia signboard
    z_shop_c0 = 21.70              # Bottom of shopfront cornice
    z_shop_c1 = 22.05              # Top of shopfront cornice / 1st-floor sill datum

    z_f1_0 = 22.05                 # First floor (3.50m)
    z_f1_1 = 25.55
    z_f2_0 = 25.55                 # Second floor (3.30m)
    z_f2_1 = 28.85
    z_f3_0 = 28.85                 # Third floor (3.00m)
    z_f3_1 = 31.85

    z_cornice = 31.85              # Crowning cornice base (0.50m tall -> eave at 32.35m)
    z_eave = 32.35                 # Mansard eave datum
    z_parapet_top = 32.95          # Coped brick parapet top
    z_mansard_top = 35.18          # Lead flat roof deck (matches top=35.18, lidar_p75=35.29)

    # 1. Recessed watertight inner backing core (inset 0.24m) so all windows & shopfronts have true 3D depth
    core_poly = sh.orient_polygons(poly.buffer(-0.24, join_style=2))
    mesh.extrude_polygon_walls('granite_dark', core_poly, z_base, z_plinth_top)
    mesh.extrude_polygon_walls('stock', core_poly, z_plinth_top, z_eave)

    # 2. Build each perimeter facade edge
    dormer_specs: list[tuple[float, float, float, float, float, float, float, float]] = []

    for idx, edge in enumerate(edges):
        ox, oy = float(edge['p0'][0]), float(edge['p0'][1])
        dx, dy = float(edge['dir'][0]), float(edge['dir'][1])
        nx, ny = float(edge['normal'][0]), float(edge['normal'][1])
        el = float(edge['length'])
        e_zg0 = float(edge['z_ground_0'])
        e_zg1 = float(edge['z_ground_1'])

        if edge['is_party_wall']:
            # Clean flush London stock brick party wall with granite foundation & flush parapet
            mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, 0.0, el, -0.25, 0.0, z_base, z_plinth_top)
            mesh.box_local('stock', ox, oy, dx, dy, nx, ny, 0.0, el, -0.25, 0.0, z_plinth_top, z_parapet_top - 0.12)
            mesh.box_local('trim', ox, oy, dx, dy, nx, ny, 0.0, el, -0.26, 0.0, z_parapet_top - 0.12, z_parapet_top)
            continue

        prev_party = bool(edges[(idx - 1) % n_edges]['is_party_wall'])
        next_party = bool(edges[(idx + 1) % n_edges]['is_party_wall'])
        is_corner = el < 2.2

        # Grounded dark granite plinth along street edge
        mesh.box_local(
            'granite_dark', ox, oy, dx, dy, nx, ny,
            0.0 if prev_party else -0.02,
            el if next_party else el + 0.02,
            -0.25, 0.09, z_base, z_plinth_top,
        )

        # --- GROUND-FLOOR SHOPFRONT ---
        # Backing wall behind fascia/cornice zone
        mesh.box_local('stock', ox, oy, dx, dy, nx, ny, 0.0, el, -0.25, -0.02, z_fascia_bot, z_shop_c1)

        if is_corner:
            # Splayed corner entrance at Tavistock Street / Catherine Street junction (Edge 3, 1.451m)
            pil_w = 0.20
            door_u0 = pil_w
            door_u1 = el - pil_w
            _add_shop_doorway(
                mesh, ox, oy, dx, dy, nx, ny,
                door_u0, door_u1, min(e_zg0, e_zg1), z_plinth_top - 0.15, z_fascia_bot,
                is_corner=True,
            )
            _add_shopfront_pilaster(mesh, ox, oy, dx, dy, nx, ny, pil_w * 0.5, z_plinth_top, z_fascia_bot, z_shop_c0, width=pil_w, proj=0.13)
            _add_shopfront_pilaster(mesh, ox, oy, dx, dy, nx, ny, el - pil_w * 0.5, z_plinth_top, z_fascia_bot, z_shop_c0, width=pil_w, proj=0.13)
            _add_shopfront_fascia_and_cornice(mesh, ox, oy, dx, dy, nx, ny, -0.04, el + 0.04, z_fascia_bot, z_shop_c0, z_shop_c1)

        elif el >= 4.5:
            # Main Tavistock Street frontage (Edge 4, 5.154m): 2 generous multi-pane shop display bays
            u_left = 0.16
            u_mid = el * 0.5
            u_right = el - 0.16
            _add_shop_display_bay(mesh, ox, oy, dx, dy, nx, ny, u_left + 0.14, u_mid - 0.15, z_plinth_top, z_stall_top, z_fascia_bot, panes=3)
            _add_shop_display_bay(mesh, ox, oy, dx, dy, nx, ny, u_mid + 0.15, u_right - 0.14, z_plinth_top, z_stall_top, z_fascia_bot, panes=3)
            for up in (u_left, u_mid, u_right):
                _add_shopfront_pilaster(mesh, ox, oy, dx, dy, nx, ny, up, z_plinth_top, z_fascia_bot, z_shop_c0, width=0.28, proj=0.14)
            _add_shopfront_fascia_and_cornice(
                mesh, ox, oy, dx, dy, nx, ny,
                0.0 if prev_party else -0.04,
                el if next_party else el + 0.04,
                z_fascia_bot, z_shop_c0, z_shop_c1,
            )

        else:
            # Catherine Street return frontage (Edge 2, 3.623m): side stair door near party wall + wide shop display bay
            door_u0 = 0.22
            door_u1 = 1.12
            bay_u0 = 1.38
            bay_u1 = el - 0.18
            _add_shop_doorway(
                mesh, ox, oy, dx, dy, nx, ny,
                door_u0, door_u1, min(e_zg0, e_zg1), z_plinth_top - 0.12, z_fascia_bot,
                is_corner=False,
            )
            _add_shop_display_bay(mesh, ox, oy, dx, dy, nx, ny, bay_u0, bay_u1, z_plinth_top, z_stall_top, z_fascia_bot, panes=3)
            for up in (0.12, 1.25, el - 0.10):
                _add_shopfront_pilaster(mesh, ox, oy, dx, dy, nx, ny, up, z_plinth_top, z_fascia_bot, z_shop_c0, width=0.24, proj=0.14)
            _add_shopfront_fascia_and_cornice(
                mesh, ox, oy, dx, dy, nx, ny,
                0.0 if prev_party else -0.04,
                el if next_party else el + 0.04,
                z_fascia_bot, z_shop_c0, z_shop_c1,
            )

        # --- UPPER STOREYS (LONDON STOCK BRICK WITH RECESSED GEORGIAN SASH WINDOWS) ---
        if is_corner:
            bay_centers = [el * 0.5]
            w_f1 = min(0.80, el * 0.56)
            w_f2 = min(0.76, el * 0.53)
            w_f3 = min(0.72, el * 0.50)
        elif el >= 4.5:
            # Tavistock Street: 2 well-proportioned Georgian bays
            end_m = 0.54
            step = (el - 2.0 * end_m) / 2.0
            bay_centers = [end_m + 0.5 * step, end_m + 1.5 * step]
            w_f1 = min(1.16, step * 0.58)
            w_f2 = min(1.12, step * 0.56)
            w_f3 = min(1.06, step * 0.53)
        else:
            # Catherine Street: 2 compact terrace bays
            end_m = 0.36
            step = (el - 2.0 * end_m) / 2.0
            bay_centers = [end_m + 0.5 * step, end_m + 1.5 * step]
            w_f1 = min(0.92, step * 0.63)
            w_f2 = min(0.88, step * 0.60)
            w_f3 = min(0.84, step * 0.58)

        # First floor (Piano Nobile): tall 6-over-6 sash windows + wrought-iron window guards
        f1_ops = [(uc - w_f1 * 0.5, uc + w_f1 * 0.5, z_f1_0 + 0.52, z_f1_1 - 0.60) for uc in bay_centers]
        _add_wall_with_openings(mesh, 'stock', ox, oy, dx, dy, nx, ny, el, z_f1_0, z_f1_1, f1_ops)
        for u0, u1, wz0, wz1 in f1_ops:
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny, u0, u1, wz0, wz1,
                reveal_m='trim', frame_m='ivory', glass_m='window_warm',
                sill_m='trim', lintel_m='trim',
                recess=0.22, mullions=1, transoms=2,
                sill_proj=0.14, lintel_h=0.22, lintel_proj=0.08,
                keystone=True, pediment='cornice' if not is_corner else None,
            )
            _add_window_guard(mesh, ox, oy, dx, dy, nx, ny, u0, u1, wz0)

        # Subtle stone plat band between 1st and 2nd floor
        mesh.box_local(
            'trim', ox, oy, dx, dy, nx, ny,
            0.0 if prev_party else -0.02,
            el if next_party else el + 0.02,
            -0.02, 0.09, z_f1_1 - 0.09, z_f1_1 + 0.07,
        )

        # Second floor: classic Georgian sash windows with gauged lintels & keystones
        f2_ops = [(uc - w_f2 * 0.5, uc + w_f2 * 0.5, z_f2_0 + 0.50, z_f2_1 - 0.60) for uc in bay_centers]
        _add_wall_with_openings(mesh, 'stock', ox, oy, dx, dy, nx, ny, el, z_f2_0, z_f2_1, f2_ops)
        for u0, u1, wz0, wz1 in f2_ops:
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny, u0, u1, wz0, wz1,
                reveal_m='trim', frame_m='ivory', glass_m='pane',
                sill_m='trim', lintel_m='trim',
                recess=0.20, mullions=1, transoms=2,
                sill_proj=0.13, lintel_h=0.20, lintel_proj=0.07,
                keystone=True, pediment=None,
            )

        # Stone sill/string course between 2nd and 3rd floor
        mesh.box_local(
            'trim', ox, oy, dx, dy, nx, ny,
            0.0 if prev_party else -0.02,
            el if next_party else el + 0.02,
            -0.02, 0.10, z_f2_1 - 0.07, z_f2_1 + 0.08,
        )

        # Third floor (upper storey): shorter Georgian attic-proportioned sash windows
        f3_ops = [(uc - w_f3 * 0.5, uc + w_f3 * 0.5, z_f3_0 + 0.45, z_f3_1 - 0.68) for uc in bay_centers]
        _add_wall_with_openings(mesh, 'stock', ox, oy, dx, dy, nx, ny, el, z_f3_0, z_eave, f3_ops)
        for u0, u1, wz0, wz1 in f3_ops:
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny, u0, u1, wz0, wz1,
                reveal_m='trim', frame_m='ivory', glass_m='pane',
                sill_m='trim', lintel_m='trim',
                recess=0.19, mullions=1, transoms=1,
                sill_proj=0.12, lintel_h=0.18, lintel_proj=0.06,
                keystone=False, pediment=None,
            )

        # Crowning classical stone cornice (terminating flush at party walls) + coped brick parapet
        _add_clean_cornice(
            mesh, ox, oy, dx, dy, nx, ny, el, z_cornice,
            trim_start=prev_party, trim_end=next_party,
            m='trim', height=0.50, proj=0.38, steps=3, dentils=(el > 2.0),
        )
        mesh.box_local('stock', ox, oy, dx, dy, nx, ny, 0.0, el, -0.26, 0.02, z_eave, z_parapet_top - 0.12)
        mesh.box_local(
            'trim', ox, oy, dx, dy, nx, ny,
            0.0 if prev_party else -0.03,
            el if next_party else el + 0.03,
            -0.30, 0.07, z_parapet_top - 0.12, z_parapet_top,
        )

        # Register mansard dormer windows on Tavistock Street (2) and Catherine Street (1 central)
        if el >= 4.5:
            for uc in bay_centers:
                dormer_specs.append((ox, oy, dx, dy, nx, ny, uc, 1.12))
        elif el >= 3.0:
            dormer_specs.append((ox, oy, dx, dy, nx, ny, el * 0.5, 1.16))

    # 3. Steep dark Welsh slate mansard roof & flat lead deck (inset=0.82 preserves ~15m2 inner deck)
    inner_roof = mesh.mansard_roof(
        poly, z_eave=z_eave, z_top=z_mansard_top, inset=0.82,
        slope_m='slate_dark', cap_m='lead', parapet_m='stock', parapet_h=0.0,
    )

    # 4. Lead-cheeked mansard dormer windows emerging cleanly from the slate slope
    for ox, oy, dx, dy, nx, ny, uc, dw in dormer_specs:
        dox = ox - 0.44 * nx
        doy = oy - 0.44 * ny
        mesh.dormer_window(
            dox, doy, dx, dy, nx, ny, uc,
            z0=z_eave + 0.48, width=dw, height=1.52, depth=0.92,
            cheek_m='lead', frame_m='ivory', glass_m='pane', roof_m='lead',
        )

    # 5. Roofscape details: standing seams, compact skylight, and party-wall brick chimney stacks
    tav_edge = edges[4]
    roof_ang = atan2(float(tav_edge['dir'][1]), float(tav_edge['dir'][0]))
    rc = inner_roof.centroid
    cx, cy = float(rc.x), float(rc.y)

    # Compact glazed roof skylight on lead flat deck
    _add_skylight(mesh, cx, cy, z_mansard_top, length=1.85, width=1.15, height=0.44, ang=roof_ang)

    # Lead standing-seam roof ridges across flat deck
    ca, sa = cos(roof_ang), sin(roof_ang)
    for off_u in (-1.6, 1.6):
        px = cx + off_u * ca
        py = cy + off_u * sa
        if inner_roof.contains(sh.Point(px, py)):
            mesh.block('lead', px, py, z_mansard_top, 0.07, 1.5, 0.06, roof_ang)

    # London stock brick chimney stacks with oversailing stone caps & terracotta pots inside party walls
    # Calibrated so terracotta pots reach ~35.88m (matching lidar_p95=35.92m)
    for edge_idx, frac, stack_l, n_pots in ((0, 0.48, 1.65, 3), (1, 0.58, 1.75, 3)):
        pe = edges[edge_idx]
        pox, poy = float(pe['p0'][0]), float(pe['p0'][1])
        pdx, pdy = float(pe['dir'][0]), float(pe['dir'][1])
        pnx, pny = float(pe['normal'][0]), float(pe['normal'][1])
        pel = float(pe['length'])
        pang = atan2(pdy, pdx)
        u = pel * frac
        sx = pox + u * pdx - 0.68 * pnx
        sy = poy + u * pdy - 0.68 * pny
        if poly.contains(sh.Point(sx, sy)):
            mesh.chimney_stack(
                sx, sy, z_eave + 0.15,
                l=stack_l, w=0.68, h=2.62, ang=pang,
                body_m='stock', cap_m='trim', pot_m='terracotta', n_pots=n_pots,
            )

    return mesh.to_payload()
