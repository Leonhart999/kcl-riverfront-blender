"""Refined 3D architectural model of a Covent Garden Georgian/Victorian brick townhouse & shopfront.

OSM ID: 196659509
Label: "10 London | 196659509 Band:"
Location: South side of Tavistock Street (between Wellington Street and Catherine Street),
Covent Garden, London WC2E (51.512222, -0.119916).
Style: Narrow 4-storey London stock brick terraced townhouse with traditional timber-framed
ground-floor shopfront, recessed multi-pane sash windows with rubbed-brick flat arches and
stone keystones, dentilled cornice, brick parapet, and Welsh slate mansard roof with lead-cheeked
dormers and party-wall brick chimney stacks.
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


def _add_traditional_shopfront(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    el: float, z_base: float, z_street: float, z_gf1: float,
) -> None:
    """Traditional Covent Garden timber-framed shopfront with recessed entrance, fascia & cornice."""
    # Deep dark granite plinth/foundation extending below lowest street grade
    z_stall_top = z_street + 0.64
    z_fascia_bot = z_gf1 - 0.72
    z_fascia_top = z_gf1 - 0.16
    z_transom = z_fascia_bot - 0.44

    # Layout across 4.33m frontage: left display window + right recessed doorway
    win_u0 = 0.28
    win_u1 = el - 1.38
    door_u0 = el - 1.18
    door_u1 = el - 0.26

    # Solid masonry piers at outer edges & mullion pier between window and doorway
    mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, 0.0, el, -0.26, 0.08, z_base, z_street + 0.12)
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, 0.0, win_u0, -0.24, 0.08, z_street + 0.10, z_fascia_bot)
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, win_u1, door_u0, -0.24, 0.08, z_street + 0.10, z_fascia_bot)
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, door_u1, el, -0.24, 0.08, z_street + 0.10, z_fascia_bot)

    # Display window stallriser (panelled timber over granite plinth)
    mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, win_u0, win_u1, -0.22, 0.06, z_street + 0.10, z_street + 0.28)
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, win_u0, win_u1, -0.22, 0.05, z_street + 0.28, z_stall_top)
    # Recessed decorative stallriser panel moulding
    mesh.box_local('timber_dark', ox, oy, dx, dy, nx, ny, win_u0 + 0.12, win_u1 - 0.12, 0.02, 0.07, z_street + 0.34, z_stall_top - 0.07)
    # Projecting window sill ledge
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, win_u0 - 0.04, win_u1 + 0.04, -0.18, 0.12, z_stall_top - 0.04, z_stall_top + 0.05)

    # Recessed glazed display window (3-bay Victorian timber mullions + upper transom lights)
    gd = -0.18
    mesh.box_local('window_warm', ox, oy, dx, dy, nx, ny, win_u0 + 0.04, win_u1 - 0.04, gd - 0.03, gd, z_stall_top + 0.05, z_fascia_bot - 0.04)
    # Transom rail
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, win_u0, win_u1, gd, 0.04, z_transom - 0.045, z_transom + 0.045)
    # Vertical glazing mullions
    w_disp = win_u1 - win_u0
    for k in (1, 2):
        um = win_u0 + w_disp * k / 3.0
        mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, um - 0.035, um + 0.035, gd, 0.03, z_stall_top + 0.05, z_fascia_bot - 0.04)
    # Fine upper transom glazing bars
    for k in range(1, 6):
        um = win_u0 + w_disp * k / 6.0
        mesh.box_local('ivory', ox, oy, dx, dy, nx, ny, um - 0.015, um + 0.015, gd, gd + 0.04, z_transom + 0.04, z_fascia_bot - 0.04)

    # Recessed shop entrance doorway on right
    door_recess = 0.36
    # Granite entrance threshold step
    mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, door_u0 - 0.04, door_u1 + 0.04, -door_recess, 0.14, z_base, z_street + 0.08)
    # Recessed side reveals
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, door_u0, door_u0 + 0.07, -door_recess, 0.05, z_street + 0.08, z_fascia_bot)
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, door_u1 - 0.07, door_u1, -door_recess, 0.05, z_street + 0.08, z_fascia_bot)
    # Door transom & glazed fanlight
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, door_u0, door_u1, -door_recess, 0.03, z_transom - 0.045, z_transom + 0.045)
    mesh.box_local('window_warm', ox, oy, dx, dy, nx, ny, door_u0 + 0.06, door_u1 - 0.06, -door_recess + 0.03, -door_recess + 0.06, z_transom + 0.04, z_fascia_bot - 0.05)
    # Timber panelled door with glazed upper half & brass pull
    dd = -door_recess + 0.05
    mesh.box_local('timber_dark', ox, oy, dx, dy, nx, ny, door_u0 + 0.06, door_u1 - 0.06, dd - 0.04, dd, z_street + 0.08, z_street + 1.05)
    mesh.box_local('window_warm', ox, oy, dx, dy, nx, ny, door_u0 + 0.12, door_u1 - 0.12, dd - 0.03, dd, z_street + 1.05, z_transom - 0.05)
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, door_u0 + 0.06, door_u0 + 0.13, dd, dd + 0.04, z_street + 1.05, z_transom - 0.05)
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, door_u1 - 0.13, door_u1 - 0.06, dd, dd + 0.04, z_street + 1.05, z_transom - 0.05)
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, door_u0 + 0.16, door_u0 + 0.20, dd + 0.02, dd + 0.07, z_street + 0.92, z_street + 1.20)

    # Fluted/moulded shopfront pilasters with capitals & carved console brackets flanking fascia
    for up in (0.14, 0.5 * (win_u1 + door_u0), el - 0.14):
        mesh.pilaster(
            ox, oy, dx, dy, nx, ny, up, z_street + 0.12, z_fascia_bot,
            width=0.20, proj=0.14, m='shopfront_dark', base_h=0.28, cap_h=0.22,
        )
    # End corbel consoles framing the fascia board
    for up in (0.14, el - 0.14):
        mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, up - 0.12, up + 0.12, 0.0, 0.24, z_fascia_bot, z_fascia_top + 0.04)
        mesh.box_local('trim', ox, oy, dx, dy, nx, ny, up - 0.09, up + 0.09, 0.18, 0.26, z_fascia_bot + 0.06, z_fascia_top - 0.04)

    # Shopfront fascia signboard with subtle gold pinstripe trim
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, 0.0, el, -0.24, 0.15, z_fascia_bot, z_fascia_top)
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, 0.34, el - 0.34, 0.14, 0.17, z_fascia_bot + 0.08, z_fascia_bot + 0.115)
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, 0.34, el - 0.34, 0.14, 0.17, z_fascia_top - 0.115, z_fascia_top - 0.08)

    # Projecting shopfront cornice & lead flashing cap
    mesh.cornice_band(
        ox, oy, dx, dy, nx, ny, 0.0, el, z_fascia_top,
        m='shopfront_dark', height=0.20, proj=0.34, steps=2, dentils=False,
    )
    mesh.box_local('lead', ox, oy, dx, dy, nx, ny, -0.02, el + 0.02, -0.04, 0.36, z_fascia_top + 0.18, z_fascia_top + 0.23)


def _add_georgian_sash_window(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z0: float, z1: float,
    mullions: int = 1, transoms: int = 2,
    iron_guard: bool = False,
    keystone: bool = True,
    glass_m: str = 'pane',
) -> None:
    """Recessed Georgian/Victorian brick-facade sash window with rubbed-brick flat arch & stone sill."""
    mesh.recessed_window(
        ox, oy, dx, dy, nx, ny, u0, u1, z0, z1,
        reveal_m='ivory', frame_m='ivory', glass_m=glass_m,
        sill_m='trim', lintel_m='brick_red',
        recess=0.20, mullions=mullions, transoms=transoms,
        sill_proj=0.14, lintel_h=0.26, lintel_proj=0.04,
        keystone=False, pediment=None,
    )
    # Stone keystone centred in the gauged brick flat-arch lintel
    if keystone:
        um = 0.5 * (u0 + u1)
        mesh.box_local('trim', ox, oy, dx, dy, nx, ny, um - 0.10, um + 0.10, -0.01, 0.09, z1 - 0.02, z1 + 0.31)
    # Optional Georgian wrought-iron low window guard / Juliet railing (1st floor)
    if iron_guard:
        w = u1 - u0
        mesh.box_local('iron', ox, oy, dx, dy, nx, ny, u0 - 0.06, u1 + 0.06, 0.12, 0.16, z0 + 0.56, z0 + 0.60)
        mesh.box_local('iron', ox, oy, dx, dy, nx, ny, u0 - 0.06, u1 + 0.06, 0.12, 0.16, z0 + 0.08, z0 + 0.11)
        n_bars = max(5, int(w / 0.16))
        for k in range(n_bars + 1):
            ub = (u0 - 0.04) + (w + 0.08) * k / n_bars
            mesh.box_local('iron', ox, oy, dx, dy, nx, ny, ub - 0.012, ub + 0.012, 0.125, 0.155, z0 + 0.02, z0 + 0.58)


def _add_roof_skylight(
    mesh: ArchMesh, cx: float, cy: float, z_base: float,
    length: float, width: float, height: float, ang: float,
) -> None:
    """Small glazed Victorian roof skylight with lead curb on the flat mansard deck."""
    curb_h = 0.16
    mesh.block('lead', cx, cy, z_base, length, width, curb_h, ang)
    c, s = cos(ang), sin(ang)
    hl, hw = length * 0.46, width * 0.46
    rl, rw = length * 0.25, width * 0.08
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
    mesh.block('iron', cx, cy, z1, rl * 2.0, 0.06, 0.06, ang)


def build_refined(spec: dict) -> list:
    """Construct the refined 3D mesh payload for 196659509 (Tavistock Street townhouse/shopfront)."""
    mesh = ArchMesh(spec['label'])

    poly_data = spec['polygons'][0]
    ext_coords = [(float(p[0]), float(p[1])) for p in poly_data['exterior']]
    poly = sh.orient_polygons(Polygon(ext_coords))
    edges = poly_data['edges']

    # Vertical datum levels (calibrated to z_ground_min=17.15, z_ground_max=17.78,
    # z_current_max=32.32, lidar_p50=32.06, lidar_p75=32.45, lidar_p95=33.43)
    z_base = float(spec['z_ground_min']) - 1.50   # 15.65 m (foundation >= 1.5m below z_ground_min)
    z_street = float(spec['z_ground_max'])         # 17.78 m (Tavistock Street pavement level)
    z_gf1 = 21.55                                  # Top of traditional ground-floor shopfront
    z_f1_0 = z_gf1                                 # 21.55 m (first floor / piano nobile)
    z_f1_1 = 24.75                                 # 24.75 m (3.20m first floor)
    z_f2_0 = z_f1_1                                # 24.75 m (second floor)
    z_f2_1 = 27.65                                 # 27.65 m (2.90m second floor)
    z_f3_0 = z_f2_1                                # 27.65 m (third floor)
    z_f3_1 = 30.20                                 # 30.20 m (2.55m top masonry storey)
    z_cornice = 30.00                              # Crowning cornice base (top at 30.38m)
    z_eave = 30.38                                 # Mansard roof eave level
    z_mansard_top = 32.42                          # Flat lead mansard roof deck (~lidar_p75=32.45)

    # 1. Recessed watertight inner backing core (inset 0.24m) for true 3D window recesses
    core_poly = sh.orient_polygons(poly.buffer(-0.24, join_style=2))
    mesh.extrude_polygon_walls('granite_dark', core_poly, z_base, z_street + 0.15)
    mesh.extrude_polygon_walls('stock', core_poly, z_street + 0.15, z_eave)

    # 2. Build facades & clean party walls
    dormer_specs: list[tuple[float, float, float, float, float, float, float]] = []

    for edge in edges:
        ox, oy = float(edge['p0'][0]), float(edge['p0'][1])
        dx, dy = float(edge['dir'][0]), float(edge['dir'][1])
        nx, ny = float(edge['normal'][0]), float(edge['normal'][1])
        el = float(edge['length'])
        zg0 = float(edge['z_ground_0'])
        zg1 = float(edge['z_ground_1'])

        if edge['is_party_wall']:
            # Clean flush London stock brick party wall (strictly inside footprint, d1=0.0)
            mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, 0.0, el, -0.26, 0.0, z_base, z_street + 0.15)
            mesh.box_local('stock', ox, oy, dx, dy, nx, ny, 0.0, el, -0.26, 0.0, z_street + 0.15, z_eave)
            # Fire-wall brick parapet rising cleanly along party edge above eave
            mesh.box_local('stock', ox, oy, dx, dy, nx, ny, 0.0, el, -0.28, 0.0, z_eave, z_eave + 0.52)
            mesh.box_local('trim', ox, oy, dx, dy, nx, ny, 0.0, el, -0.30, 0.0, z_eave + 0.52, z_eave + 0.62)
            continue

        is_street = (float(edge.get('street_dist', 99.0)) < 10.0 and el > 2.5)

        if is_street:
            # --- TAVISTOCK STREET FRONTAGE (Edge 6, ~4.33m wide, 2 classical bays) ---
            _add_traditional_shopfront(mesh, ox, oy, dx, dy, nx, ny, el, z_base, min(zg0, zg1), z_gf1)

            # 2-bay Georgian window layout
            n_bays = 2
            end_margin = 0.42
            bay_step = (el - 2.0 * end_margin) / n_bays
            bay_centers = [end_margin + (bi + 0.5) * bay_step for bi in range(n_bays)]

            # Continuous stone sill band at 1st floor above shopfront cornice
            mesh.box_local('trim', ox, oy, dx, dy, nx, ny, -0.02, el + 0.02, -0.04, 0.12, z_f1_0 + 0.04, z_f1_0 + 0.22)

            # First Floor (Piano Nobile): tall 6-over-6 sash windows + wrought-iron window guards
            w1 = min(1.08, bay_step * 0.62)
            f1_ops = [(uc - w1 * 0.5, uc + w1 * 0.5, z_f1_0 + 0.52, z_f1_1 - 0.56) for uc in bay_centers]
            _add_wall_with_openings(mesh, 'stock', ox, oy, dx, dy, nx, ny, el, z_f1_0, z_f1_1, f1_ops)
            for u0, u1, wz0, wz1 in f1_ops:
                _add_georgian_sash_window(
                    mesh, ox, oy, dx, dy, nx, ny, u0, u1, wz0, wz1,
                    mullions=1, transoms=2, iron_guard=True, keystone=True, glass_m='window_warm',
                )

            # Second-floor subtle stone string course
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, el, z_f1_1 - 0.08, m='trim', height=0.18, proj=0.12, steps=2, dentils=False)

            # Second Floor: Georgian sash windows with rubbed-brick flat arches & keystones
            w2 = min(1.04, bay_step * 0.60)
            f2_ops = [(uc - w2 * 0.5, uc + w2 * 0.5, z_f2_0 + 0.50, z_f2_1 - 0.54) for uc in bay_centers]
            _add_wall_with_openings(mesh, 'stock', ox, oy, dx, dy, nx, ny, el, z_f2_0, z_f2_1, f2_ops)
            for u0, u1, wz0, wz1 in f2_ops:
                _add_georgian_sash_window(
                    mesh, ox, oy, dx, dy, nx, ny, u0, u1, wz0, wz1,
                    mullions=1, transoms=1, iron_guard=False, keystone=True, glass_m='pane',
                )

            # Third Floor: slightly shorter attic-proportion Georgian sash windows
            w3 = min(0.98, bay_step * 0.56)
            f3_ops = [(uc - w3 * 0.5, uc + w3 * 0.5, z_f3_0 + 0.44, z_f3_1 - 0.52) for uc in bay_centers]
            _add_wall_with_openings(mesh, 'stock', ox, oy, dx, dy, nx, ny, el, z_f3_0, z_eave, f3_ops)
            for u0, u1, wz0, wz1 in f3_ops:
                _add_georgian_sash_window(
                    mesh, ox, oy, dx, dy, nx, ny, u0, u1, wz0, wz1,
                    mullions=1, transoms=1, iron_guard=False, keystone=False, glass_m='pane',
                )

            # Classical dentilled stone crowning cornice & brick parapet with Portland stone coping
            mesh.cornice_band(
                ox, oy, dx, dy, nx, ny, 0.0, el, z_cornice,
                m='trim', height=0.38, proj=0.36, steps=3, dentils=True,
            )
            mesh.box_local('stock', ox, oy, dx, dy, nx, ny, 0.0, el, -0.26, 0.04, z_eave, z_eave + 0.54)
            mesh.box_local('trim', ox, oy, dx, dy, nx, ny, -0.03, el + 0.03, -0.30, 0.10, z_eave + 0.54, z_eave + 0.66)

            for uc in bay_centers:
                dormer_specs.append((ox, oy, dx, dy, nx, ny, uc))
            continue

        # --- REAR LIGHTWELL RETURN (Edge 1, ~1.83m wide, non-party) ---
        mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, 0.0, el, -0.26, 0.05, z_base, z_street + 0.15)
        mesh.box_local('stock', ox, oy, dx, dy, nx, ny, 0.0, el, -0.24, 0.0, z_street + 0.15, z_gf1)
        um = el * 0.5
        rw = min(0.86, el * 0.50)
        rear_bands = [
            (z_f1_0, z_f1_1, z_f1_0 + 0.58, z_f1_1 - 0.58),
            (z_f2_0, z_f2_1, z_f2_0 + 0.54, z_f2_1 - 0.56),
            (z_f3_0, z_eave, z_f3_0 + 0.48, z_f3_1 - 0.52),
        ]
        for z_lo, z_hi, wz0, wz1 in rear_bands:
            ops = [(um - rw * 0.5, um + rw * 0.5, wz0, wz1)]
            _add_wall_with_openings(mesh, 'stock', ox, oy, dx, dy, nx, ny, el, z_lo, z_hi, ops)
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny, um - rw * 0.5, um + rw * 0.5, wz0, wz1,
                reveal_m='stock', frame_m='ivory', glass_m='pane',
                sill_m='trim', lintel_m='brick_red',
                recess=0.18, mullions=1, transoms=1,
                sill_proj=0.09, lintel_h=0.20, lintel_proj=0.04,
                keystone=False, pediment=None,
            )
        mesh.box_local('stock', ox, oy, dx, dy, nx, ny, 0.0, el, -0.26, 0.02, z_eave, z_eave + 0.46)
        mesh.box_local('trim', ox, oy, dx, dy, nx, ny, -0.02, el + 0.02, -0.28, 0.06, z_eave + 0.46, z_eave + 0.56)

    # 3. Steep dark Welsh slate mansard roof & lead flat deck (narrow inset suited to 4.3m townhouse)
    inner_roof = mesh.mansard_roof(
        poly, z_eave=z_eave, z_top=z_mansard_top, inset=1.05,
        slope_m='slate_dark', cap_m='lead', parapet_m='stock', parapet_h=0.32,
    )

    # 4. Lead-cheeked mansard dormers emerging from the Tavistock Street roof slope
    for ox, oy, dx, dy, nx, ny, uc in dormer_specs:
        dox = ox - 0.50 * nx
        doy = oy - 0.50 * ny
        mesh.dormer_window(
            dox, doy, dx, dy, nx, ny, uc,
            z0=z_eave + 0.30, width=1.02, height=1.38, depth=0.95,
            cheek_m='lead', frame_m='ivory', glass_m='pane', roof_m='lead',
        )

    # 5. Roofscape details: central glazed skylight & party-wall London stock brick chimney stacks
    long_edge = edges[0]
    roof_ang = atan2(float(long_edge['dir'][1]), float(long_edge['dir'][0]))
    rc = inner_roof.centroid
    cx, cy = float(rc.x), float(rc.y)
    if inner_roof.contains(sh.Point(cx, cy)):
        _add_roof_skylight(mesh, cx, cy, z_mansard_top, length=2.4, width=1.15, height=0.42, ang=roof_ang)

    # Two brick chimney stacks with stone caps & terracotta pots along West (Edge 0) and East (Edge 5) party walls
    for edge_idx, frac, n_pots in ((0, 0.32, 3), (5, 0.62, 3)):
        pe = edges[edge_idx]
        pox, poy = float(pe['p0'][0]), float(pe['p0'][1])
        pdx, pdy = float(pe['dir'][0]), float(pe['dir'][1])
        pnx, pny = float(pe['normal'][0]), float(pe['normal'][1])
        pel = float(pe['length'])
        pang = atan2(pdy, pdx)
        u = pel * frac
        # Offset inward by 0.68m from party wall so stack sits solidly inside footprint
        sx = pox + u * pdx - 0.68 * pnx
        sy = poy + u * pdy - 0.68 * pny
        if poly.contains(sh.Point(sx, sy)):
            mesh.chimney_stack(
                sx, sy, z_eave + 0.15,
                l=1.55, w=0.68, h=2.15, ang=pang,
                body_m='stock', cap_m='trim', pot_m='terracotta', n_pots=n_pots,
            )

    return mesh.to_payload()
