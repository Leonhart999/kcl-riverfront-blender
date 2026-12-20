"""Refined 3D architectural model of 20 Wellington Street, Covent Garden, London WC2E 7DD.

OSM ID: 196657754
Historic Name: Part of 20-26 (even) Wellington Street, Grade II listed (Historic England 1239737).
Architect: Samuel Beazley (1833-1835).
Style: Late-Georgian / William IV London terrace townhouse and commercial shopfront on the
east side of Wellington Street, immediately north of 18 Wellington Street (Christopher's).

Key architectural features:
- Deep dark-granite foundation plinth extending to z_ground_min - 1.5m along the sloped grade
- Traditional Covent Garden ground-floor timber shopfront (Ikkan Sushi) with panelled
  stallriser, multi-pane display window, recessed shop door, separate upper-floor street
  entrance with fanlight, fluted pilasters, gilded fascia board, and projecting cornice
- Three-bay London stock brick upper facade (first, second, and third storeys) with true
  3D recessed 6-over-6 Georgian sash windows, Portland stone sills, flat lintels with
  keystones, continuous first-floor sill band, and wrought-iron Juliet balcony railings
- Classical dentilled stone crowning cornice and brick-and-stone street parapet
- Steep dark Welsh slate mansard roof calibrated to LiDAR (~34.82m deck) with two
  lead-cheeked dormers, a central glazed rooflight lantern, standing-seam lead ribs,
  and London stock brick chimney stacks with terracotta pots along the party walls
- Clean flush masonry party walls along all three shared boundaries (Edges 1, 2, 3)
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


def _add_georgian_shopfront(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    el: float, z_base: float, z_gf0: float, z_gf1: float,
) -> None:
    """Traditional Covent Garden ground-floor shopfront with upper-floor entrance and display bay."""
    # Layout along 6.30m Wellington Street frontage:
    # - Left (north) bay: residential/upper-floor panelled street door with fanlight
    # - Center bay: wide multi-pane shop display window over panelled stallriser
    # - Right (south) bay: recessed shop entrance door with glazed upper panel and transom
    z_fascia_bot = z_gf1 - 0.68
    z_fascia_top = z_gf1 - 0.16
    z_stall_top = z_gf0 + 0.72
    z_win_top = z_fascia_bot - 0.08
    z_transom = z_win_top - 0.56

    res_u0, res_u1 = 0.24, 1.24
    disp_u0, disp_u1 = 1.54, 4.66
    shop_u0, shop_u1 = 4.94, el - 0.24

    # Pierced ground-floor masonry backing wall around the three shopfront openings
    gf_ops = [
        (res_u0, res_u1, z_gf0 - 0.22, z_win_top),
        (disp_u0, disp_u1, z_stall_top, z_win_top),
        (shop_u0, shop_u1, z_gf0 - 0.22, z_win_top),
    ]
    _add_wall_with_openings(mesh, 'shopfront_dark', ox, oy, dx, dy, nx, ny, el, z_gf0, z_gf1, gf_ops, d0=-0.24, d1=0.04)

    # 1. Upper-floor street entrance (north bay): recessed panelled timber door + fanlight
    recess_door = 0.30
    gd_res = -recess_door + 0.06
    # Granite threshold step
    mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, res_u0 - 0.06, res_u1 + 0.06, -recess_door, 0.22, z_base, z_gf0 - 0.18)
    # Recessed jambs & transom bar
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, res_u0, res_u0 + 0.08, -recess_door, 0.06, z_gf0 - 0.22, z_win_top)
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, res_u1 - 0.08, res_u1, -recess_door, 0.06, z_gf0 - 0.22, z_win_top)
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, res_u0, res_u1, -recess_door, 0.08, z_transom - 0.05, z_transom + 0.05)
    # Six-panel Georgian timber door
    mesh.box_local('timber_dark', ox, oy, dx, dy, nx, ny, res_u0 + 0.08, res_u1 - 0.08, gd_res - 0.04, gd_res, z_gf0 - 0.20, z_transom - 0.05)
    # Door brass knob & letterplate accent
    res_um = 0.5 * (res_u0 + res_u1)
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, res_u1 - 0.24, res_u1 - 0.16, gd_res, gd_res + 0.04, z_gf0 + 0.78, z_gf0 + 0.88)
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, res_um - 0.14, res_um + 0.14, gd_res, gd_res + 0.03, z_gf0 + 0.68, z_gf0 + 0.75)
    # Glazed fanlight above transom
    mesh.box_local('window_warm', ox, oy, dx, dy, nx, ny, res_u0 + 0.09, res_u1 - 0.09, gd_res - 0.02, gd_res + 0.01, z_transom + 0.05, z_win_top - 0.05)
    mesh.box_local('ivory', ox, oy, dx, dy, nx, ny, res_um - 0.02, res_um + 0.02, gd_res, gd_res + 0.03, z_transom + 0.05, z_win_top - 0.05)

    # 2. Central multi-pane shop display window & panelled timber stallriser
    # Panelled stallriser below display sill
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, disp_u0 - 0.04, disp_u1 + 0.04, -0.02, 0.09, z_gf0, z_stall_top)
    # Recessed decorative stallriser panels (3 panels)
    n_panels = 3
    pw = (disp_u1 - disp_u0 - 0.24) / n_panels
    for k in range(n_panels):
        pu0 = disp_u0 + 0.12 + k * pw + 0.05
        pu1 = disp_u0 + 0.12 + (k + 1) * pw - 0.05
        mesh.box_local('timber_dark', ox, oy, dx, dy, nx, ny, pu0, pu1, 0.08, 0.115, z_gf0 + 0.14, z_stall_top - 0.14)
    # Projecting moulded display sill
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, disp_u0 - 0.08, disp_u1 + 0.08, -0.04, 0.16, z_stall_top - 0.07, z_stall_top + 0.04)

    # Recessed shopfront glass & slender Victorian/Georgian mullions + transom lights
    recess_disp = 0.20
    gd_disp = -recess_disp + 0.05
    mesh.box_local('window_warm', ox, oy, dx, dy, nx, ny, disp_u0 + 0.06, disp_u1 - 0.06, gd_disp - 0.03, gd_disp, z_stall_top + 0.04, z_win_top - 0.04)
    # Outer display frame
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, disp_u0, disp_u0 + 0.07, -recess_disp, 0.08, z_stall_top, z_win_top)
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, disp_u1 - 0.07, disp_u1, -recess_disp, 0.08, z_stall_top, z_win_top)
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, disp_u0, disp_u1, -recess_disp, 0.08, z_win_top - 0.07, z_win_top)
    # Horizontal transom rail & 3 vertical glazing mullions
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, disp_u0 + 0.06, disp_u1 - 0.06, gd_disp, gd_disp + 0.06, z_transom - 0.035, z_transom + 0.035)
    for k in range(1, 4):
        um = disp_u0 + (disp_u1 - disp_u0) * k / 4.0
        mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, um - 0.025, um + 0.025, gd_disp, gd_disp + 0.055, z_stall_top + 0.04, z_win_top - 0.05)

    # 3. Recessed shop entrance doorway (south bay)
    recess_shop = 0.34
    gd_shop = -recess_shop + 0.06
    mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, shop_u0 - 0.06, shop_u1 + 0.06, -recess_shop, 0.22, z_base, z_gf0 - 0.18)
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, shop_u0, shop_u0 + 0.08, -recess_shop, 0.06, z_gf0 - 0.22, z_win_top)
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, shop_u1 - 0.08, shop_u1, -recess_shop, 0.06, z_gf0 - 0.22, z_win_top)
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, shop_u0, shop_u1, -recess_shop, 0.08, z_transom - 0.05, z_transom + 0.05)
    # Lower solid kick panel + glazed upper shop door + gold pull handle
    mesh.box_local('timber_dark', ox, oy, dx, dy, nx, ny, shop_u0 + 0.08, shop_u1 - 0.08, gd_shop - 0.04, gd_shop, z_gf0 - 0.20, z_gf0 + 0.72)
    mesh.box_local('window_warm', ox, oy, dx, dy, nx, ny, shop_u0 + 0.11, shop_u1 - 0.11, gd_shop - 0.03, gd_shop, z_gf0 + 0.72, z_win_top - 0.05)
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, shop_u0 + 0.18, shop_u0 + 0.22, gd_shop, gd_shop + 0.05, z_gf0 + 0.85, z_gf0 + 1.22)

    # 4. Classical fluted shopfront pilasters framing the bays
    pilaster_us = [0.12, 1.39, 4.80, el - 0.12]
    for up in pilaster_us:
        mesh.pilaster(
            ox, oy, dx, dy, nx, ny, up, z_gf0, z_fascia_bot + 0.04,
            width=0.24, proj=0.14, m='shopfront_dark', base_h=0.34, cap_h=0.28,
        )
        # Decorative corbel console bracket at top of each pilaster
        mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, up - 0.12, up + 0.12, 0.04, 0.24, z_fascia_bot - 0.04, z_fascia_top)

    # 5. Deep traditional fascia signboard with gilded trim & projecting shopfront cornice
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, 0.02, el - 0.02, 0.0, 0.16, z_fascia_bot, z_fascia_top)
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, 0.26, el - 0.26, 0.15, 0.185, z_fascia_bot + 0.06, z_fascia_bot + 0.10)
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, 0.26, el - 0.26, 0.15, 0.185, z_fascia_top - 0.10, z_fascia_top - 0.06)
    mesh.cornice_band(
        ox, oy, dx, dy, nx, ny, 0.0, el, z_fascia_top,
        m='trim', height=0.30, proj=0.32, steps=3, dentils=False,
    )


def _add_roof_skylight(
    mesh: ArchMesh, cx: float, cy: float, z_base: float,
    length: float, width: float, height: float, ang: float,
) -> None:
    """Compact Victorian hipped glazed rooflight lantern on the flat lead roof deck."""
    curb_h = 0.18
    mesh.block('lead', cx, cy, z_base, length, width, curb_h, ang)
    c, s = cos(ang), sin(ang)
    hl, hw = length * 0.46, width * 0.46
    rl, rw = length * 0.24, width * 0.06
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
    for k in (-1, 0, 1):
        uk = k * (hl * 0.45)
        mesh.block('iron', cx + uk * c, cy + uk * s, z0, 0.045, width * 0.92, height - curb_h - 0.03, ang)


def build_refined(spec: dict) -> list:
    """Construct the refined 3D mesh payload for 20 Wellington Street (OSM 196657754)."""
    mesh = ArchMesh(spec['label'])

    poly_data = spec['polygons'][0]
    ext_coords = [(float(p[0]), float(p[1])) for p in poly_data['exterior']]
    poly = sh.orient_polygons(Polygon(ext_coords))
    edges = poly_data['edges']

    # Vertical datum levels calibrated to:
    # z_ground_min=17.02, z_ground_max=17.29, z_current_max=34.78, lidar_p75=34.86, lidar_p95=35.72
    z_base = float(spec['z_ground_min']) - 1.50    # 15.52 m (deep foundation below lowest ground)
    z_plinth_top = 17.52                           # Top of dark granite basement plinth
    z_gf0 = z_plinth_top                           # 17.52 m
    z_gf1 = 21.48                                  # 21.48 m (3.96m ground-floor shopfront storey)
    z_f1_0 = 21.62                                 # 21.62 m (first floor / piano nobile datum)
    z_f1_1 = 25.32                                 # 25.32 m (3.70m piano nobile)
    z_f2_0 = 25.44                                 # 25.44 m (second floor datum)
    z_f2_1 = 28.84                                 # 28.84 m (3.40m second floor)
    z_f3_0 = 28.94                                 # 28.94 m (third floor datum)
    z_f3_1 = 31.86                                 # 31.86 m (2.92m third floor)
    z_cornice = 31.86                              # Main classical cornice base
    z_eave = 32.34                                 # Mansard eave & parapet base (cornice top)
    z_mansard_top = 34.82                          # Flat lead roof deck (~top=34.78, lidar_p75=34.86)

    # 1. Recessed watertight inner backing core (inset 0.24m) so every window is a true 3D recess
    core_poly = sh.orient_polygons(poly.buffer(-0.24, join_style=2))
    mesh.extrude_polygon_walls('stone_dark', core_poly, z_base, z_plinth_top)
    mesh.extrude_polygon_walls('stock', core_poly, z_plinth_top, z_eave)

    dormer_specs: list[tuple[float, float, float, float, float, float, float]] = []
    front_edge = edges[0]

    # 2. Build perimeter elevations, keeping all is_party_wall edges completely clean & flush
    for edge in edges:
        ox, oy = float(edge['p0'][0]), float(edge['p0'][1])
        dx, dy = float(edge['dir'][0]), float(edge['dir'][1])
        nx, ny = float(edge['normal'][0]), float(edge['normal'][1])
        el = float(edge['length'])

        if edge['is_party_wall']:
            # Clean flush London stock brick party wall (no windows, no overhanging cornices)
            mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, 0.0, el, -0.25, 0.0, z_base, z_plinth_top)
            mesh.box_local('stock', ox, oy, dx, dy, nx, ny, 0.0, el, -0.25, 0.0, z_plinth_top, z_eave)
            continue

        front_edge = edge

        # Grounded dark granite basement plinth along sloped Wellington Street frontage
        mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, -0.02, el + 0.02, -0.25, 0.08, z_base, z_plinth_top - 0.14)
        mesh.box_local('stone_dark', ox, oy, dx, dy, nx, ny, -0.02, el + 0.02, -0.25, 0.12, z_plinth_top - 0.14, z_plinth_top)

        # Ground floor: traditional Covent Garden shopfront
        _add_georgian_shopfront(mesh, ox, oy, dx, dy, nx, ny, el, z_base, z_gf0, z_gf1)

        # Three-bay Georgian upper facade layout across 6.303m Wellington Street frontage
        n_bays = 3
        end_margin = 0.44
        bay_step = (el - 2.0 * end_margin) / n_bays
        bay_centers = [end_margin + (bi + 0.5) * bay_step for bi in range(n_bays)]

        # First floor (Piano Nobile): tall 6-over-6 Georgian sash windows with Juliet balconies
        f1_win_w = min(1.12, bay_step * 0.62)
        f1_ops = [(uc - f1_win_w * 0.5, uc + f1_win_w * 0.5, z_f1_0 + 0.42, z_f1_1 - 0.60) for uc in bay_centers]
        _add_wall_with_openings(mesh, 'stock', ox, oy, dx, dy, nx, ny, el, z_f1_0, z_f1_1, f1_ops)
        for u0, u1, wz0, wz1 in f1_ops:
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny, u0, u1, wz0, wz1,
                reveal_m='render_cream', frame_m='ivory', glass_m='window_warm',
                sill_m='trim', lintel_m='trim',
                recess=0.22, mullions=1, transoms=2,
                sill_proj=0.14, lintel_h=0.22, lintel_proj=0.10,
                keystone=True, pediment='cornice', balcony=True, iron_m='iron',
            )

        # Subtle Portland stone string course between first and second floors
        mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, el, z_f1_1 - 0.06, m='trim', height=0.20, proj=0.16, steps=2, dentils=False)

        # Second floor: classic Georgian recessed sash windows with stone sills & keyed lintels
        f2_win_w = min(1.08, bay_step * 0.60)
        f2_ops = [(uc - f2_win_w * 0.5, uc + f2_win_w * 0.5, z_f2_0 + 0.48, z_f2_1 - 0.58) for uc in bay_centers]
        _add_wall_with_openings(mesh, 'stock', ox, oy, dx, dy, nx, ny, el, z_f2_0, z_f2_1, f2_ops)
        for u0, u1, wz0, wz1 in f2_ops:
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny, u0, u1, wz0, wz1,
                reveal_m='render_cream', frame_m='ivory', glass_m='pane',
                sill_m='trim', lintel_m='trim',
                recess=0.22, mullions=1, transoms=2,
                sill_proj=0.13, lintel_h=0.20, lintel_proj=0.08,
                keystone=True, pediment=None, balcony=False,
            )

        # Third-floor sill belt
        mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, el, z_f2_1 - 0.04, m='trim', height=0.14, proj=0.10, steps=1, dentils=False)

        # Third floor: shorter Georgian attic-tier sash windows beneath the main cornice
        f3_win_w = min(1.02, bay_step * 0.57)
        f3_ops = [(uc - f3_win_w * 0.5, uc + f3_win_w * 0.5, z_f3_0 + 0.44, z_f3_1 - 0.48) for uc in bay_centers]
        _add_wall_with_openings(mesh, 'stock', ox, oy, dx, dy, nx, ny, el, z_f3_0, z_eave, f3_ops)
        for u0, u1, wz0, wz1 in f3_ops:
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny, u0, u1, wz0, wz1,
                reveal_m='render_cream', frame_m='ivory', glass_m='pane',
                sill_m='trim', lintel_m='trim',
                recess=0.20, mullions=1, transoms=1,
                sill_proj=0.12, lintel_h=0.18, lintel_proj=0.07,
                keystone=False, pediment=None, balcony=False,
            )

        # Main classical dentilled stone crowning cornice & front parapet coping
        mesh.cornice_band(
            ox, oy, dx, dy, nx, ny, 0.0, el, z_cornice,
            m='trim', height=0.48, proj=0.42, steps=3, dentils=True,
        )
        # Front brick parapet & Portland stone coping rail
        mesh.box_local('stock', ox, oy, dx, dy, nx, ny, 0.0, el, -0.34, 0.02, z_eave, z_eave + 0.58)
        mesh.box_local('trim', ox, oy, dx, dy, nx, ny, -0.02, el + 0.02, -0.38, 0.08, z_eave + 0.58, z_eave + 0.72)

        # Register two well-spaced lead-cheeked mansard dormers safely inset from party walls
        for frac in (0.31, 0.69):
            dormer_specs.append((ox, oy, dx, dy, nx, ny, el * frac))

    # 3. Steep dark Welsh slate mansard roof & lead flat deck (~34.82m)
    inner_roof = mesh.mansard_roof(
        poly, z_eave=z_eave, z_top=z_mansard_top, inset=1.25,
        slope_m='slate_dark', cap_m='lead', parapet_m='stock', parapet_h=0.52,
    )

    # 4. Lead-cheeked mansard dormer windows emerging from the Wellington Street roof slope
    for ox, oy, dx, dy, nx, ny, uc in dormer_specs:
        dox = ox - 0.58 * nx
        doy = oy - 0.58 * ny
        mesh.dormer_window(
            dox, doy, dx, dy, nx, ny, uc,
            z0=z_eave + 0.42, width=1.18, height=1.52, depth=1.12,
            cheek_m='lead', frame_m='ivory', glass_m='pane', roof_m='lead',
        )

    # 5. Roofscape details: glazed rooflight lantern, standing-seam lead ribs & party-wall chimneys
    roof_ang = atan2(float(front_edge['dir'][1]), float(front_edge['dir'][0]))
    rc = inner_roof.centroid
    cx, cy = float(rc.x), float(rc.y)

    # Central glazed Victorian rooflight lantern
    _add_roof_skylight(mesh, cx, cy, z_mansard_top, length=2.20, width=1.55, height=0.52, ang=roof_ang)

    # Subtle lead standing-seam ribs along the flat deck
    ca, sa = cos(roof_ang), sin(roof_ang)
    for off_v in (-2.2, 2.2):
        px = cx - off_v * sa
        py = cy + off_v * ca
        if inner_roof.contains(sh.Point(px, py)):
            mesh.block('lead', px, py, z_mansard_top, 2.40, 0.08, 0.07, roof_ang)

    # Two London stock brick chimney stacks with stone caps & terracotta pots along party walls
    # Edge 1 (SSE party wall shared with 18 Wellington St) and Edge 3 (NNW party wall shared with 22 Wellington St)
    for edge_idx, frac, n_pots in ((1, 0.58, 3), (3, 0.44, 3)):
        pe = edges[edge_idx]
        pox, poy = float(pe['p0'][0]), float(pe['p0'][1])
        pdx, pdy = float(pe['dir'][0]), float(pe['dir'][1])
        pnx, pny = float(pe['normal'][0]), float(pe['normal'][1])
        pel = float(pe['length'])
        pang = atan2(pdy, pdx)
        u = pel * frac
        # Offset inward by 0.65m from party wall so stack sits cleanly inside the footprint
        sx = pox + u * pdx - 0.65 * pnx
        sy = poy + u * pdy - 0.65 * pny
        if poly.contains(sh.Point(sx, sy)):
            mesh.chimney_stack(
                sx, sy, z_eave + 0.35,
                l=1.75, w=0.72, h=2.75, ang=pang,
                body_m='stock', cap_m='trim', pot_m='terracotta', n_pots=n_pots,
            )

    return mesh.to_payload()
