"""Refined 3D architectural model of Viola's Food & Wine (38 / 38A Tavistock Street, London WC2E 7PB).

OSM ID: 670350843
Historic Identity: 38 / 38A Tavistock Street, Covent Garden (formerly York Street until 1937).
Era & Listing: Early 18th-century four-storey Georgian mid-terrace house (Grade II listed
terrace, associated with early 19th-century ground-floor shopfront conversion).

Key architectural features:
- Grounded dark granite pavement plinth extending down to z_ground_min - 1.5m
- Traditional Covent Garden ground-floor timber shopfront on Tavistock Street with
  panelled stallriser, fluted dark timber pilasters, console brackets, fascia signboard
  with gilded trim, projecting shopfront cornice, café entrance, recessed residential
  side doorway with fanlight, multi-pane display bay, and sloped fabric café awning
- Three upper storeys of weathered London stock brick in a balanced 2-bay Georgian
  composition with recessed 6-over-6 and 3-over-6 sash windows, gauged red-brick
  flat-arch lintels, Portland stone keystones and sills, and first-floor iron window guards
- Classical Portland stone belt courses, dentilled crowning cornice, and brick parapet
  with stone coping
- Steep dark Welsh slate mansard roof rising to a lead flat deck (~lidar_p75 = 31.59m)
  with a pair of lead-cheeked dormer windows aligned to the front bays, central glazed
  roof skylight, flush party-wall fire-break parapets, and London stock brick chimney
  stacks with terracotta pots
- Strictly flush London stock brick party walls along the West, South (rear), and East edges
"""
from __future__ import annotations

from math import atan2, cos, sin
import shapely as sh
from shapely.geometry import Point, Polygon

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


def _add_georgian_sash_window(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z0: float, z1: float,
    glass_m: str = 'pane',
    mullions: int = 2,
    transoms: int = 2,
    keystone: bool = True,
    iron_guard: bool = False,
) -> None:
    """Recessed Georgian sash window with gauged red-brick flat arch, stone keystone, and sill."""
    mesh.recessed_window(
        ox, oy, dx, dy, nx, ny, u0, u1, z0, z1,
        reveal_m='ivory', frame_m='ivory', glass_m=glass_m,
        sill_m='trim', lintel_m='brick_red',
        recess=0.22, mullions=mullions, transoms=transoms,
        sill_proj=0.14, lintel_h=0.26, lintel_proj=0.04,
        keystone=False, pediment=None,
    )
    w = u1 - u0
    um = 0.5 * (u0 + u1)
    # Gauged brick flat-arch tapered voussoir ends (slightly wider at top)
    mesh.box_local('brick_red', ox, oy, dx, dy, nx, ny, u0 - 0.12, u1 + 0.12, -0.02, 0.045, z1 + 0.12, z1 + 0.28)
    if keystone:
        # Contrasting Portland stone central keystone
        mesh.box_local('trim', ox, oy, dx, dy, nx, ny, um - 0.11, um + 0.11, -0.01, 0.09, z1 - 0.03, z1 + 0.34)
    if iron_guard:
        # Traditional London Georgian wrought-iron window-box guard railing
        mesh.box_local('iron', ox, oy, dx, dy, nx, ny, u0 - 0.08, u1 + 0.08, 0.12, 0.17, z0 + 0.42, z0 + 0.47)
        mesh.box_local('iron', ox, oy, dx, dy, nx, ny, u0 - 0.08, u1 + 0.08, 0.12, 0.17, z0 + 0.08, z0 + 0.12)
        n_bars = max(5, int(w / 0.16))
        for k in range(n_bars + 1):
            ub = (u0 - 0.05) + (w + 0.10) * k / n_bars
            mesh.box_local('iron', ox, oy, dx, dy, nx, ny, ub - 0.012, ub + 0.012, 0.13, 0.16, z0 + 0.04, z0 + 0.46)


def _add_traditional_shopfront(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    el: float, z_gf0: float, z_gf1: float,
) -> None:
    """Traditional Covent Garden timber shopfront for Viola's Food & Wine (38 / 38A Tavistock St)."""
    # Layout along 5.11m frontage:
    # - Left residential / side door (No. 38): u = 0.26 .. 1.24
    # - Main cafe display window bay (No. 38A): u = 1.54 .. 3.58
    # - Recessed cafe entrance door: u = 3.74 .. 4.78
    u_side0, u_side1 = 0.26, 1.24
    u_win0, u_win1 = 1.54, 3.58
    u_ent0, u_ent1 = 3.74, 4.78

    z_stall = z_gf0 + 0.72
    z_transom = z_gf0 + 2.38
    z_head = z_gf0 + 2.86
    z_fascia0 = z_head + 0.06
    z_fascia1 = z_gf1 - 0.18

    # Pierced dark timber shopfront surround backing
    ops = [
        (u_side0, u_side1, z_gf0, z_head),
        (u_win0, u_win1, z_stall, z_head),
        (u_ent0, u_ent1, z_gf0, z_head),
    ]
    _add_wall_with_openings(mesh, 'shopfront_dark', ox, oy, dx, dy, nx, ny, el, z_gf0, z_gf1, ops, d0=-0.24, d1=0.06)

    # 1. Left residential / side doorway (recessed panelled door + glazed fanlight)
    rec_side = 0.28
    gd_s = -rec_side + 0.05
    mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, u_side0 - 0.04, u_side1 + 0.04, -rec_side, 0.14, z_gf0 - 0.12, z_gf0 + 0.06)
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u_side0, u_side0 + 0.07, -rec_side, 0.08, z_gf0, z_head)
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u_side1 - 0.07, u_side1, -rec_side, 0.08, z_gf0, z_head)
    mesh.box_local('timber_dark', ox, oy, dx, dy, nx, ny, u_side0 + 0.07, u_side1 - 0.07, gd_s - 0.04, gd_s, z_gf0 + 0.06, z_transom - 0.04)
    # Recessed door panels & brass/gold door furniture
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u_side0 + 0.18, u_side1 - 0.18, gd_s, gd_s + 0.03, z_gf0 + 0.24, z_gf0 + 0.96)
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u_side0 + 0.18, u_side1 - 0.18, gd_s, gd_s + 0.03, z_gf0 + 1.14, z_transom - 0.22)
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, u_side1 - 0.22, u_side1 - 0.16, gd_s + 0.02, gd_s + 0.07, z_gf0 + 1.00, z_gf0 + 1.12)
    # Transom bar & fanlight glazing
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u_side0, u_side1, -rec_side, 0.08, z_transom - 0.05, z_transom + 0.05)
    mesh.box_local('window_warm', ox, oy, dx, dy, nx, ny, u_side0 + 0.07, u_side1 - 0.07, gd_s - 0.02, gd_s + 0.01, z_transom + 0.05, z_head - 0.04)
    um_s = 0.5 * (u_side0 + u_side1)
    mesh.box_local('ivory', ox, oy, dx, dy, nx, ny, um_s - 0.02, um_s + 0.02, gd_s, gd_s + 0.04, z_transom + 0.05, z_head - 0.04)

    # 2. Panelled stallriser & moulded window sill under main display bay
    mesh.box_local('timber_dark', ox, oy, dx, dy, nx, ny, u_win0 + 0.08, u_win1 - 0.08, 0.04, 0.09, z_gf0 + 0.14, z_stall - 0.12)
    um_w = 0.5 * (u_win0 + u_win1)
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, um_w - 0.04, um_w + 0.04, 0.04, 0.11, z_gf0 + 0.10, z_stall - 0.08)
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u_win0 - 0.04, u_win1 + 0.04, -0.02, 0.15, z_stall - 0.08, z_stall + 0.04)

    # 3. Main multi-pane cafe display window (warm interior glow + fine glazing mullions)
    rec_w = 0.18
    gd_w = -rec_w + 0.04
    mesh.box_local('window_warm', ox, oy, dx, dy, nx, ny, u_win0 + 0.04, u_win1 - 0.04, gd_w - 0.03, gd_w, z_stall + 0.04, z_head - 0.04)
    # Transom rail & 3-bay vertical mullions
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u_win0, u_win1, gd_w, gd_w + 0.06, z_transom - 0.04, z_transom + 0.04)
    for frac in (1 / 3, 2 / 3):
        um = u_win0 + (u_win1 - u_win0) * frac
        mesh.box_local('ivory', ox, oy, dx, dy, nx, ny, um - 0.025, um + 0.025, gd_w, gd_w + 0.05, z_stall + 0.04, z_head - 0.04)
    # Subtle horizontal glazing bar in lower display glass
    z_mid_bar = z_stall + (z_transom - z_stall) * 0.55
    mesh.box_local('ivory', ox, oy, dx, dy, nx, ny, u_win0 + 0.04, u_win1 - 0.04, gd_w, gd_w + 0.04, z_mid_bar - 0.018, z_mid_bar + 0.018)

    # 4. Recessed cafe entrance doorway (right side of shopfront)
    rec_e = 0.34
    gd_e = -rec_e + 0.05
    mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, u_ent0 - 0.04, u_ent1 + 0.04, -rec_e, 0.14, z_gf0 - 0.12, z_gf0 + 0.06)
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u_ent0, u_ent0 + 0.07, -rec_e, 0.08, z_gf0, z_head)
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u_ent1 - 0.07, u_ent1, -rec_e, 0.08, z_gf0, z_head)
    mesh.box_local('timber_dark', ox, oy, dx, dy, nx, ny, u_ent0 + 0.07, u_ent1 - 0.07, gd_e - 0.04, gd_e, z_gf0 + 0.06, z_stall + 0.12)
    mesh.box_local('window_warm', ox, oy, dx, dy, nx, ny, u_ent0 + 0.12, u_ent1 - 0.12, gd_e - 0.03, gd_e, z_stall + 0.12, z_head - 0.04)
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u_ent0, u_ent1, -rec_e, 0.08, z_transom - 0.04, z_transom + 0.04)
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, u_ent0 + 0.16, u_ent0 + 0.21, gd_e + 0.02, gd_e + 0.07, z_gf0 + 0.95, z_gf0 + 1.25)

    # 5. Panelled shopfront pilasters & console corbel brackets
    pil_positions = [0.13, 1.39, 3.66, el - 0.13]
    for up in pil_positions:
        mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, up - 0.11, up + 0.11, 0.0, 0.14, z_gf0, z_fascia0)
        # Base plinth block
        mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, up - 0.13, up + 0.13, 0.0, 0.17, z_gf0 - 0.05, z_gf0 + 0.32)
        # Carved console corbel bracket flanking the fascia board
        mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, up - 0.11, up + 0.11, 0.04, 0.25, z_fascia0 - 0.08, z_fascia1 + 0.04)
        mesh.box_local('trim', ox, oy, dx, dy, nx, ny, up - 0.12, up + 0.12, 0.06, 0.27, z_fascia1 - 0.06, z_fascia1 + 0.04)

    # 6. Fascia signboard with gilded trim lines & projecting moulded shopfront cornice
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, 0.04, el - 0.04, 0.02, 0.18, z_fascia0, z_fascia1)
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, 1.50, el - 0.26, 0.16, 0.20, z_fascia0 + 0.06, z_fascia0 + 0.095)
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, 1.50, el - 0.26, 0.16, 0.20, z_fascia1 - 0.095, z_fascia1 - 0.06)
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, el, z_fascia1, m='shopfront_dark', height=0.22, proj=0.34, steps=2, dentils=False)
    mesh.box_local('lead', ox, oy, dx, dy, nx, ny, -0.02, el + 0.02, 0.0, 0.36, z_fascia1 + 0.22, z_fascia1 + 0.26)

    # 7. Sloped traditional cafe awning over main display & entrance bays (No. 38A)
    aw_u0, aw_u1 = 1.46, 4.86
    aw_z_back = z_fascia0 - 0.02
    aw_z_front = z_fascia0 - 0.30
    aw_d0, aw_d1 = 0.06, 0.62

    def pt(u, d, z):
        return (ox + u * dx + d * nx, oy + u * dy + d * ny, z)

    # Sloped canopy top & underside
    mesh.quad('red', pt(aw_u0, aw_d0, aw_z_back), pt(aw_u1, aw_d0, aw_z_back), pt(aw_u1, aw_d1, aw_z_front), pt(aw_u0, aw_d1, aw_z_front))
    mesh.quad('ivory', pt(aw_u0, aw_d1, aw_z_front), pt(aw_u1, aw_d1, aw_z_front), pt(aw_u1, aw_d0, aw_z_back), pt(aw_u0, aw_d0, aw_z_back))
    # Front valance & iron side arms
    mesh.box_local('red', ox, oy, dx, dy, nx, ny, aw_u0, aw_u1, aw_d1 - 0.03, aw_d1 + 0.01, aw_z_front - 0.16, aw_z_front)
    mesh.box_local('ivory', ox, oy, dx, dy, nx, ny, aw_u0, aw_u1, aw_d1 - 0.02, aw_d1 + 0.015, aw_z_front - 0.18, aw_z_front - 0.15)
    for ua in (aw_u0 + 0.04, aw_u1 - 0.04):
        mesh.box_local('iron', ox, oy, dx, dy, nx, ny, ua - 0.018, ua + 0.018, 0.06, aw_d1, aw_z_front - 0.04, aw_z_front)


def _add_roof_skylight(
    mesh: ArchMesh, cx: float, cy: float, z_base: float,
    length: float, width: float, height: float, ang: float,
) -> None:
    """Lead-curbed pitched Georgian/Victorian skylight on the flat roof deck."""
    curb_h = 0.16
    mesh.block('lead', cx, cy, z_base, length, width, curb_h, ang)
    c, s = cos(ang), sin(ang)
    hl, hw = length * 0.46, width * 0.46
    rl = length * 0.34
    z0 = z_base + curb_h
    z1 = z_base + height

    def pt(u, v, z):
        return (cx + u * c - v * s, cy + u * s + v * c, z)

    b0, b1, b2, b3 = pt(-hl, -hw, z0), pt(hl, -hw, z0), pt(hl, hw, z0), pt(-hl, hw, z0)
    t0, t1 = pt(-rl, 0.0, z1), pt(rl, 0.0, z1)
    mesh.quad('skylight', b0, b1, t1, t0)
    mesh.quad('skylight', b2, b3, t0, t1)
    mesh.face('skylight', (b1, b2, t1))
    mesh.face('skylight', (b3, b0, t0))
    mesh.block('iron', cx, cy, z1 - 0.02, rl * 2.04, 0.06, 0.06, ang)


def build_refined(spec: dict) -> list:
    """Construct the refined 3D mesh payload for Viola's Food & Wine (38/38A Tavistock St, OSM 670350843)."""
    mesh = ArchMesh(spec['label'])

    poly_data = spec['polygons'][0]
    ext_coords = [(float(p[0]), float(p[1])) for p in poly_data['exterior']]
    poly = sh.orient_polygons(Polygon(ext_coords))
    edges = poly_data['edges']

    # Vertical datum levels calibrated to:
    # z_ground_min=17.33, z_ground_max=17.89, z_current_max=31.79,
    # lidar_p50=31.06, lidar_p75=31.59, lidar_p95=32.08
    z_base = float(spec['z_ground_min']) - 1.50   # 15.83 m (deep grounded foundation)
    z_gf0 = 17.70                                 # Street-level shopfront datum
    z_gf1 = 21.35                                 # 3.65 m traditional ground-floor shopfront
    z_f1_0 = z_gf1                                # 21.35 m (1st floor piano nobile)
    z_f1_1 = 24.55                                # 3.20 m tall Georgian 1st storey
    z_f2_0 = z_f1_1                               # 24.55 m (2nd floor)
    z_f2_1 = 27.35                                # 2.80 m Georgian 2nd storey
    z_f3_0 = z_f2_1                               # 27.35 m (3rd floor upper storey)
    z_eave = 29.88                                # 2.53 m 3rd storey + crowning cornice top
    z_parapet_top = 30.48                         # Front parapet coping height
    z_roof_top = 31.58                            # Lead flat mansard deck (~lidar_p75=31.59)

    # 1. Recessed watertight inner backing core (inset 0.24m) so all windows are true 3D recesses
    core_poly = sh.orient_polygons(poly.buffer(-0.24, join_style=2))
    mesh.extrude_polygon_walls('granite_dark', core_poly, z_base, z_gf0)
    mesh.extrude_polygon_walls('stock', core_poly, z_gf0, z_eave)

    dormer_specs: list[tuple[float, float, float, float, float, float, float]] = []
    front_edge = None

    # 2. Build perimeter elevations respecting is_party_wall strictly
    for edge in edges:
        ox, oy = float(edge['p0'][0]), float(edge['p0'][1])
        dx, dy = float(edge['dir'][0]), float(edge['dir'][1])
        nx, ny = float(edge['normal'][0]), float(edge['normal'][1])
        el = float(edge['length'])

        if edge['is_party_wall']:
            # Clean flush London stock brick party wall (zero overhang)
            mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, 0.0, el, -0.25, 0.0, z_base, z_gf0)
            mesh.box_local('stock', ox, oy, dx, dy, nx, ny, 0.0, el, -0.25, 0.0, z_gf0, z_eave)
            # Flush fire-break party parapet wall rising beside the mansard slope (inset inside footprint)
            if el > 8.0:
                mesh.box_local('stock', ox, oy, dx, dy, nx, ny, 0.35, el - 0.35, -0.28, 0.0, z_eave, z_roof_top - 0.06)
                mesh.box_local('trim', ox, oy, dx, dy, nx, ny, 0.35, el - 0.35, -0.30, 0.0, z_roof_top - 0.06, z_roof_top + 0.04)
            else:
                mesh.box_local('stock', ox, oy, dx, dy, nx, ny, 0.0, el, -0.28, 0.0, z_eave, z_eave + 0.52)
                mesh.box_local('trim', ox, oy, dx, dy, nx, ny, 0.0, el, -0.30, 0.0, z_eave + 0.52, z_eave + 0.62)
            continue

        # --- MAIN TAVISTOCK STREET FRONTAGE (Edge 3, ~5.11m wide, 2 Georgian bays) ---
        front_edge = edge

        # Grounded dark granite pavement plinth
        mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, -0.02, el + 0.02, -0.25, 0.08, z_base, z_gf0 + 0.06)

        # Ground floor: traditional Covent Garden timber shopfront (Viola's Food & Wine)
        _add_traditional_shopfront(mesh, ox, oy, dx, dy, nx, ny, el, z_gf0, z_gf1)

        # 2-bay Georgian upper window layout
        bay_centers = [el * 0.30, el * 0.70]

        # First floor (Piano Nobile): tall 6-over-6 Georgian sash windows with iron guards
        f1_w = 1.18
        f1_ops = [(uc - f1_w * 0.5, uc + f1_w * 0.5, z_f1_0 + 0.66, z_f1_1 - 0.48) for uc in bay_centers]
        _add_wall_with_openings(mesh, 'stock', ox, oy, dx, dy, nx, ny, el, z_f1_0, z_f1_1, f1_ops)
        mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, el, z_f1_0, m='trim', height=0.18, proj=0.14, steps=1, dentils=False)
        for u0, u1, wz0, wz1 in f1_ops:
            _add_georgian_sash_window(
                mesh, ox, oy, dx, dy, nx, ny, u0, u1, wz0, wz1,
                glass_m='window_warm', mullions=2, transoms=3, keystone=True, iron_guard=True,
            )

        # Second floor: classic 6-over-6 Georgian sash windows
        f2_w = 1.14
        f2_ops = [(uc - f2_w * 0.5, uc + f2_w * 0.5, z_f2_0 + 0.54, z_f2_1 - 0.46) for uc in bay_centers]
        _add_wall_with_openings(mesh, 'stock', ox, oy, dx, dy, nx, ny, el, z_f2_0, z_f2_1, f2_ops)
        mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, el, z_f2_0 - 0.02, m='trim', height=0.15, proj=0.11, steps=1, dentils=False)
        for u0, u1, wz0, wz1 in f2_ops:
            _add_georgian_sash_window(
                mesh, ox, oy, dx, dy, nx, ny, u0, u1, wz0, wz1,
                glass_m='pane', mullions=2, transoms=2, keystone=True, iron_guard=False,
            )

        # Third floor: compact Georgian upper-storey sash windows
        f3_w = 1.08
        f3_ops = [(uc - f3_w * 0.5, uc + f3_w * 0.5, z_f3_0 + 0.46, z_eave - 0.68) for uc in bay_centers]
        _add_wall_with_openings(mesh, 'stock', ox, oy, dx, dy, nx, ny, el, z_f3_0, z_eave, f3_ops)
        mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, el, z_f3_0 - 0.02, m='trim', height=0.13, proj=0.09, steps=1, dentils=False)
        for u0, u1, wz0, wz1 in f3_ops:
            _add_georgian_sash_window(
                mesh, ox, oy, dx, dy, nx, ny, u0, u1, wz0, wz1,
                glass_m='pane', mullions=2, transoms=1, keystone=False, iron_guard=False,
            )

        # Crowning classical stone cornice with dentils + brick parapet & stone coping
        mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, el, z_eave - 0.42, m='trim', height=0.42, proj=0.40, steps=3, dentils=True)
        mesh.box_local('stock', ox, oy, dx, dy, nx, ny, 0.0, el, -0.28, 0.02, z_eave, z_parapet_top - 0.12)
        mesh.box_local('trim', ox, oy, dx, dy, nx, ny, -0.02, el + 0.02, -0.32, 0.07, z_parapet_top - 0.12, z_parapet_top)

        # Pair of mansard dormer windows aligned with the two Tavistock Street bays
        for uc in bay_centers:
            dormer_specs.append((ox, oy, dx, dy, nx, ny, uc))

    # 3. Steep dark Welsh slate mansard roof rising to flat lead deck (~lidar_p75 = 31.59m)
    inner_roof = mesh.mansard_roof(
        poly, z_eave=z_eave, z_top=z_roof_top, inset=1.22,
        slope_m='slate_dark', cap_m='lead', parapet_m='stock', parapet_h=0.0,
    )

    # 4. Pair of lead-cheeked Georgian dormer windows on the front mansard slope
    for ox, oy, dx, dy, nx, ny, uc in dormer_specs:
        dox = ox - 0.62 * nx
        doy = oy - 0.62 * ny
        mesh.dormer_window(
            dox, doy, dx, dy, nx, ny, uc,
            z0=z_eave + 0.24, width=1.02, height=1.24, depth=1.12,
            cheek_m='lead', frame_m='ivory', glass_m='pane', roof_m='lead',
        )

    # 5. Roofscape details: central pitched skylight, lead standing seams, and party-wall chimneys
    long_edge = edges[0]
    roof_ang = atan2(float(long_edge['dir'][1]), float(long_edge['dir'][0]))
    ca, sa = cos(roof_ang), sin(roof_ang)
    rc = inner_roof.centroid
    cx, cy = float(rc.x), float(rc.y)

    # Central glazed skylight illuminating the Georgian stair core
    _add_roof_skylight(mesh, cx, cy, z_roof_top, length=2.40, width=1.35, height=0.38, ang=roof_ang)

    # Subtle lead standing-seam ridges across the flat deck
    for off_u in (-3.2, -1.8, 1.8, 3.2):
        px = cx + off_u * ca
        py = cy + off_u * sa
        if inner_roof.contains(Point(px, py)):
            mesh.block('lead', px, py, z_roof_top, 0.08, 1.80, 0.06, roof_ang)

    # Two authentic London stock brick chimney stacks with stone caps & terracotta pots
    # Placed safely inset inside West (Edge 0) and East (Edge 2) party walls (zero overhang)
    for edge_idx, frac, n_pots in ((0, 0.28, 3), (2, 0.30, 3)):
        pe = edges[edge_idx]
        pox, poy = float(pe['p0'][0]), float(pe['p0'][1])
        pdx, pdy = float(pe['dir'][0]), float(pe['dir'][1])
        pnx, pny = float(pe['normal'][0]), float(pe['normal'][1])
        pel = float(pe['length'])
        pang = atan2(pdy, pdx)
        u = pel * frac
        sx = pox + u * pdx - 0.56 * pnx
        sy = poy + u * pdy - 0.56 * pny
        if poly.contains(Point(sx, sy)):
            mesh.chimney_stack(
                sx, sy, z_eave + 0.12,
                l=1.45, w=0.62, h=1.22, ang=pang,
                body_m='stock', cap_m='trim', pot_m='terracotta', n_pots=n_pots,
            )

    return mesh.to_payload()
