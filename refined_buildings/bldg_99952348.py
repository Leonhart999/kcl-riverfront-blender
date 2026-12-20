"""Refined 3D architectural model of Champagne + Fromage (22 Wellington Street, London WC2E 7DD).

OSM ID: 99952348
Historic Context: Part of the Grade II listed late-Georgian / early-Victorian terrace
at Nos. 20-26 Wellington Street, Covent Garden, designed by Samuel Beazley (1833-1835).
Ground-floor occupant: Champagne + Fromage (French bistro and fromagerie).

Key architectural features:
- Grounded dark granite plinth/stallriser adapting to the sloped Wellington Street grade,
  with foundation extending down to z_ground_min - 1.5m
- Traditional Parisian/London bistro shopfront in dark timber and iron framing across the
  6.85m Wellington Street frontage: panelled stallboards, warm-glazed multi-pane display
  windows, recessed glazed timber entrance door with fanlight and granite step, slender
  shopfront pilasters, deep fascia signband with gold moulding rails, carved console
  brackets, projecting shopfront cornice, and a subtle sloped bistro awning hood
- Three-bay red brick upper facade (first to third floors) with stone dressings:
  - First floor (piano nobile): tall recessed 6-over-6 sash windows with corbelled stone
    sills, moulded stone architraves, cornice lintels with keystones, and wrought-iron
    Juliet balconies
  - Second floor: recessed sash windows with projecting stone sills, flat stone lintels
    with raised keystones, and subtle corner stone quoins
  - Third floor: proportioned attic sash windows over a continuous stone sill band
- Classical dentilled crowning stone cornice and brick-and-stone front parapet
- Steep dark Welsh slate mansard roof reaching LiDAR top (~35.10m) with three lead-cheeked
  front dormers, two rear dormers, a glazed lead-curbed roof skylight, standing-seam lead
  ribs, and London stock brick chimney stacks with stone caps and terracotta pots
- Authentic London stock brick rear courtyard elevations with recessed sash windows and
  strictly flush party walls abutting Nos. 20 and 24 Wellington Street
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


def _add_quoin_strip(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u_edge: float, is_left: bool, z0: float, z1: float,
    m: str = 'stone_warm', course_h: float = 0.42, proj: float = 0.045,
) -> None:
    """Alternating long-and-short stone quoin blocks along a party-wall edge of the brick facade."""
    z = z0 + 0.06
    idx = 0
    while z + course_h * 0.80 <= z1:
        w = 0.34 if (idx % 2 == 0) else 0.22
        u0 = u_edge if is_left else (u_edge - w)
        u1 = (u_edge + w) if is_left else u_edge
        mesh.box_local(m, ox, oy, dx, dy, nx, ny, u0, u1, -0.01, proj, z, z + course_h * 0.82)
        z += course_h
        idx += 1


def _add_bistro_shopfront(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    el: float, z_base: float, z_gf0: float, z_gf1: float,
) -> None:
    """Traditional dark-timber and iron French bistro shopfront for Champagne + Fromage."""
    # Layout along 6.85m Wellington Street frontage:
    # - End masonry/timber piers: [0.0, 0.36] and [el - 0.36, el]
    # - Two wide bistro display windows on north/middle portion + recessed entrance door on south end
    pier_w = 0.36
    u_in0 = pier_w
    u_in1 = el - pier_w
    inner_w = u_in1 - u_in0

    # Divide inner span into: Display Bay 1 (36%), Display Bay 2 (36%), Recessed Entrance Door (28%)
    door_w = min(1.52, inner_w * 0.27)
    u_door0 = u_in1 - door_w
    u_door1 = u_in1
    win_span = u_door0 - u_in0
    mull_w = 0.16
    win_w = (win_span - mull_w) * 0.5
    win1 = (u_in0, u_in0 + win_w)
    win2 = (u_in0 + win_w + mull_w, u_door0)

    # Vertical subdivisions of the shopfront
    z_stall_top = z_gf0 + 0.72       # Top of granite plinth + panelled dark timber stallriser
    z_fascia_bot = z_gf1 - 0.92      # Bottom of deep fascia signband
    z_fascia_top = z_gf1 - 0.24      # Top of fascia signband (cornice sits above)
    z_transom = z_fascia_bot - 0.52  # Upper fanlight/transom rail across display & door

    # 1. Flanking stone/timber end piers & rusticated bases
    for pu0, pu1 in ((0.0, pier_w), (el - pier_w, el)):
        mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, pu0, pu1, -0.24, 0.10, z_base, z_gf0 + 0.32)
        mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, pu0, pu1, -0.24, 0.08, z_gf0 + 0.32, z_fascia_bot)
        # Carved timber/stone console corbel bracket flanking the fascia signboard
        mesh.box_local('trim', ox, oy, dx, dy, nx, ny, pu0 + 0.03, pu1 - 0.03, 0.02, 0.24, z_fascia_bot - 0.14, z_fascia_top + 0.04)
        mesh.box_local('trim', ox, oy, dx, dy, nx, ny, pu0 + 0.05, pu1 - 0.05, 0.04, 0.18, z_fascia_bot - 0.44, z_fascia_bot - 0.14)

    # 2. Central slender dark-iron/timber pilasters separating display windows and entrance
    for uc in (win1[1] + mull_w * 0.5, u_door0):
        mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, uc - 0.09, uc + 0.09, -0.20, 0.10, z_base, z_gf0 + 0.26)
        mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, uc - 0.08, uc + 0.08, -0.20, 0.11, z_gf0 + 0.26, z_fascia_bot)
        # Subtle capital moulding at top of slender pilaster
        mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, uc - 0.11, uc + 0.11, -0.02, 0.15, z_fascia_bot - 0.16, z_fascia_bot)

    # 3. Display windows (dark granite base + recessed panelled stallboard + warm-lit multi-pane bistro glazing)
    recess_win = 0.18
    for wu0, wu1 in (win1, win2):
        # Dark granite lower plinth under stallboard
        mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, wu0, wu1, -0.24, 0.08, z_base, z_gf0 + 0.24)
        # Panelled dark timber stallboard with raised moulding frame
        mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, wu0, wu1, -0.24, 0.05, z_gf0 + 0.24, z_stall_top)
        mesh.box_local('timber_dark', ox, oy, dx, dy, nx, ny, wu0 + 0.12, wu1 - 0.12, 0.04, 0.09, z_gf0 + 0.34, z_stall_top - 0.10)
        # Projecting timber sill ledge
        mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, wu0 - 0.02, wu1 + 0.02, -0.18, 0.13, z_stall_top - 0.05, z_stall_top + 0.05)

        # Warm interior display glass plane
        gd = -recess_win + 0.04
        mesh.box_local('window_warm', ox, oy, dx, dy, nx, ny, wu0 + 0.06, wu1 - 0.06, gd - 0.03, gd, z_stall_top + 0.05, z_fascia_bot - 0.05)

        # Dark iron/timber surround, transom bar, and fine French bistro glazing bars (3 panes wide x 2 panes below transom)
        fd0, fd1 = gd, gd + 0.055
        mesh.box_local('iron', ox, oy, dx, dy, nx, ny, wu0, wu0 + 0.06, -recess_win, 0.06, z_stall_top + 0.05, z_fascia_bot)
        mesh.box_local('iron', ox, oy, dx, dy, nx, ny, wu1 - 0.06, wu1, -recess_win, 0.06, z_stall_top + 0.05, z_fascia_bot)
        mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, wu0, wu1, -recess_win, 0.08, z_transom - 0.045, z_transom + 0.045)
        w_span = wu1 - wu0
        for k in (1, 2):
            um = wu0 + w_span * k / 3.0
            mesh.box_local('iron', ox, oy, dx, dy, nx, ny, um - 0.022, um + 0.022, fd0, fd1, z_stall_top + 0.05, z_fascia_bot - 0.04)
        z_mid = 0.5 * (z_stall_top + 0.05 + z_transom)
        mesh.box_local('iron', ox, oy, dx, dy, nx, ny, wu0 + 0.05, wu1 - 0.05, fd0, fd1, z_mid - 0.02, z_mid + 0.02)

    # 4. Recessed bistro entrance doorway (south bay)
    door_recess = 0.42
    # Granite threshold step
    mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, u_door0, u_door1, -door_recess, 0.18, z_base, z_gf0 - 0.02)
    # Recessed dark timber doorway reveal cheeks & soffit
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u_door0, u_door0 + 0.08, -door_recess, 0.06, z_gf0 - 0.02, z_fascia_bot)
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u_door1 - 0.08, u_door1, -door_recess, 0.06, z_gf0 - 0.02, z_fascia_bot)
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u_door0, u_door1, -door_recess, 0.06, z_fascia_bot - 0.08, z_fascia_bot)
    # Recessed glazed timber door + brass handle + glazed fanlight
    dd = -door_recess + 0.06
    mesh.box_local('timber_dark', ox, oy, dx, dy, nx, ny, u_door0 + 0.08, u_door1 - 0.08, dd - 0.04, dd, z_gf0 - 0.02, z_gf0 + 0.88)
    mesh.box_local('window_warm', ox, oy, dx, dy, nx, ny, u_door0 + 0.14, u_door1 - 0.14, dd - 0.03, dd, z_gf0 + 0.88, z_fascia_bot - 0.08)
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u_door0 + 0.08, u_door1 - 0.08, dd, dd + 0.05, z_transom - 0.045, z_transom + 0.045)
    # Vertical door frame stiles & gold pull handle
    um_d = 0.5 * (u_door0 + u_door1)
    mesh.box_local('timber_dark', ox, oy, dx, dy, nx, ny, um_d - 0.03, um_d + 0.03, dd, dd + 0.04, z_gf0, z_transom)
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, u_door0 + 0.24, u_door0 + 0.29, dd + 0.03, dd + 0.08, z_gf0 + 0.88, z_gf0 + 1.18)

    # 5. Deep dark shopfront fascia signband with gold border rails
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, pier_w - 0.02, el - pier_w + 0.02, -0.18, 0.16, z_fascia_bot, z_fascia_top)
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, pier_w + 0.14, el - pier_w - 0.14, 0.15, 0.185, z_fascia_bot + 0.07, z_fascia_bot + 0.105)
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, pier_w + 0.14, el - pier_w - 0.14, 0.15, 0.185, z_fascia_top - 0.105, z_fascia_top - 0.07)

    # 6. Retracted bistro awning box & subtle sloped canopy overhang above display windows
    mesh.box_local('timber_dark', ox, oy, dx, dy, nx, ny, pier_w + 0.04, el - pier_w - 0.04, 0.14, 0.34, z_fascia_bot - 0.04, z_fascia_bot + 0.12)
    # Sloped dark-fabric/iron awning valence projecting ~0.48m
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, pier_w + 0.08, el - pier_w - 0.08, 0.30, 0.48, z_fascia_bot - 0.18, z_fascia_bot - 0.02)

    # 7. Projecting moulded shopfront cornice separating ground floor from first-floor brickwork
    mesh.cornice_band(
        ox, oy, dx, dy, nx, ny, 0.0, el, z_fascia_top,
        m='trim', height=0.28, proj=0.34, steps=3, dentils=False,
    )


def _add_roof_skylight(
    mesh: ArchMesh, cx: float, cy: float, z_base: float,
    length: float, width: float, height: float, ang: float,
) -> None:
    """Compact glazed Victorian hipped skylight with lead curb and iron glazing bars."""
    curb_h = 0.22
    mesh.block('lead', cx, cy, z_base, length, width, curb_h, ang)
    c, s = cos(ang), sin(ang)
    hl, hw = length * 0.47, width * 0.47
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
    for k in (-1, 0, 1):
        uk = k * (hl * 0.45)
        mesh.block('iron', cx + uk * c, cy + uk * s, z0, 0.05, width * 0.94, height - curb_h - 0.03, ang)


def build_refined(spec: dict) -> list:
    """Construct the refined 3D mesh payload for 22 Wellington Street (OSM 99952348)."""
    mesh = ArchMesh(spec['label'])

    poly_data = spec['polygons'][0]
    ext_coords = [(float(p[0]), float(p[1])) for p in poly_data['exterior']]
    poly = sh.orient_polygons(Polygon(ext_coords))
    edges = poly_data['edges']

    # Vertical datum levels calibrated to spec:
    # z_ground_min=17.20, z_ground_max=17.54, z_current_max=35.10, lidar_p75=35.11, lidar_p95=35.64
    z_base = float(spec['z_ground_min']) - 1.50    # 15.70 m (deep grounded foundation)
    z_gf0 = 17.60                                  # Ground-floor shopfront datum
    z_gf1 = 21.65                                  # Top of shopfront cornice (4.05m ground storey)
    z_f1_0 = 21.85                                 # First floor (piano nobile) datum
    z_f1_1 = 25.45                                 # 3.60m tall first floor
    z_f2_0 = 25.60                                 # Second floor datum
    z_f2_1 = 28.90                                 # 3.30m tall second floor
    z_f3_0 = 29.00                                 # Third floor attic storey datum
    z_f3_1 = 31.85                                 # 2.85m tall third floor
    z_cornice = 31.85                              # Main crowning cornice base (top at 32.35m)
    z_eave = 32.35                                 # Mansard eave datum
    z_mansard_top = 35.10                          # Flat lead roof deck (matches top=35.10, lidar_p75=35.11)

    # 1. Recessed watertight inner backing core (inset 0.24m) so all windows are genuine 3D recesses
    core_poly = sh.orient_polygons(poly.buffer(-0.24, join_style=2))
    mesh.extrude_polygon_walls('granite_dark', core_poly, z_base, z_gf0)
    mesh.extrude_polygon_walls('stock', core_poly, z_gf0, z_eave)

    # 2. Build perimeter elevations by edge classification:
    #    - Edge 0 (6.85m): Wellington Street primary facade (non-party, street_dist=7.98)
    #    - Edges 1, 2, 5: Party walls (strictly flush, no openings or projections)
    #    - Edges 3 (2.31m) & 4 (4.25m): Rear courtyard elevations (London stock brick)
    dormer_specs: list[tuple[float, float, float, float, float, float, float, float]] = []

    for edge in edges:
        ox, oy = float(edge['p0'][0]), float(edge['p0'][1])
        dx, dy = float(edge['dir'][0]), float(edge['dir'][1])
        nx, ny = float(edge['normal'][0]), float(edge['normal'][1])
        el = float(edge['length'])

        if edge['is_party_wall']:
            # Clean flush London stock brick party wall (strictly inside d <= 0.0)
            mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, 0.0, el, -0.25, 0.0, z_base, z_gf0)
            mesh.box_local('stock', ox, oy, dx, dy, nx, ny, 0.0, el, -0.25, 0.0, z_gf0, z_eave)
            # Raised flush brick party-wall firewall parapet + stone coping along roof edge
            mesh.box_local('stock', ox, oy, dx, dy, nx, ny, 0.0, el, -0.32, 0.0, z_eave, z_eave + 0.72)
            mesh.box_local('trim', ox, oy, dx, dy, nx, ny, 0.0, el, -0.34, 0.0, z_eave + 0.72, z_eave + 0.82)
            continue

        is_street = (float(edge.get('street_dist', 99.0)) < 11.0)

        if is_street:
            # --- WELLINGTON STREET PRIMARY FACADE (3 BAYS, RED BRICK + STONE DRESSINGS) ---
            _add_bistro_shopfront(mesh, ox, oy, dx, dy, nx, ny, el, z_base, z_gf0, z_gf1)

            # Three symmetrical Georgian/early-Victorian upper bays across 6.85m frontage
            n_bays = 3
            end_margin = 0.56
            bay_step = (el - 2.0 * end_margin) / n_bays
            bay_centers = [end_margin + (bi + 0.5) * bay_step for bi in range(n_bays)]

            # Continuous stone sill band at base of first floor
            mesh.box_local('trim', ox, oy, dx, dy, nx, ny, 0.0, el, -0.02, 0.12, z_gf1, z_f1_0)

            # First Floor (Piano Nobile): tall 6-over-6 sash windows with cornice lintels, keystones & Juliet balconies
            f1_w = min(1.18, bay_step * 0.62)
            f1_ops = [(uc - f1_w * 0.5, uc + f1_w * 0.5, z_f1_0 + 0.34, z_f1_1 - 0.52) for uc in bay_centers]
            _add_wall_with_openings(mesh, 'brick_red', ox, oy, dx, dy, nx, ny, el, z_f1_0, z_f1_1, f1_ops)
            for u0, u1, wz0, wz1 in f1_ops:
                mesh.recessed_window(
                    ox, oy, dx, dy, nx, ny, u0, u1, wz0, wz1,
                    reveal_m='stone_warm', frame_m='ivory', glass_m='window_warm',
                    sill_m='trim', lintel_m='trim',
                    recess=0.22, mullions=1, transoms=2,
                    sill_proj=0.14, lintel_h=0.22, lintel_proj=0.10,
                    keystone=True, pediment='cornice', balcony=True, iron_m='iron',
                )
                # Corbelled stone sill brackets beneath Juliet balcony
                for ub in (u0 + 0.04, u1 - 0.04):
                    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, ub - 0.06, ub + 0.06, 0.0, 0.24, wz0 - 0.36, wz0 - 0.16)

            # Second-floor stone plat band / string course
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, el, z_f1_1 - 0.05, m='trim', height=0.22, proj=0.16, steps=2, dentils=False)

            # Second Floor: tall Georgian sash windows with stone dressings & keystones
            f2_w = min(1.14, bay_step * 0.60)
            f2_ops = [(uc - f2_w * 0.5, uc + f2_w * 0.5, z_f2_0 + 0.42, z_f2_1 - 0.52) for uc in bay_centers]
            _add_wall_with_openings(mesh, 'brick_red', ox, oy, dx, dy, nx, ny, el, z_f2_0, z_f2_1, f2_ops)
            for u0, u1, wz0, wz1 in f2_ops:
                mesh.recessed_window(
                    ox, oy, dx, dy, nx, ny, u0, u1, wz0, wz1,
                    reveal_m='stone_warm', frame_m='ivory', glass_m='pane',
                    sill_m='trim', lintel_m='trim',
                    recess=0.22, mullions=1, transoms=2,
                    sill_proj=0.14, lintel_h=0.22, lintel_proj=0.09,
                    keystone=True, pediment=None, balcony=False,
                )

            # Third-floor continuous stone sill belt
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, el, z_f2_1 - 0.04, m='trim', height=0.18, proj=0.13, steps=2, dentils=False)

            # Third Floor (Attic storey below cornice): slightly shorter sash windows
            f3_w = min(1.10, bay_step * 0.58)
            f3_ops = [(uc - f3_w * 0.5, uc + f3_w * 0.5, z_f3_0 + 0.36, z_f3_1 - 0.50) for uc in bay_centers]
            _add_wall_with_openings(mesh, 'brick_red', ox, oy, dx, dy, nx, ny, el, z_f3_0, z_eave, f3_ops)
            for u0, u1, wz0, wz1 in f3_ops:
                mesh.recessed_window(
                    ox, oy, dx, dy, nx, ny, u0, u1, wz0, wz1,
                    reveal_m='stone_warm', frame_m='ivory', glass_m='pane',
                    sill_m='trim', lintel_m='trim',
                    recess=0.20, mullions=1, transoms=1,
                    sill_proj=0.13, lintel_h=0.18, lintel_proj=0.08,
                    keystone=False, pediment=None, balcony=False,
                )

            # Stone quoin strips framing the left and right edges of the red-brick upper facade
            _add_quoin_strip(mesh, ox, oy, dx, dy, nx, ny, 0.0, True, z_f1_0, z_cornice - 0.08)
            _add_quoin_strip(mesh, ox, oy, dx, dy, nx, ny, el, False, z_f1_0, z_cornice - 0.08)

            # Bold classical dentilled crowning cornice & brick-and-stone parapet
            mesh.cornice_band(
                ox, oy, dx, dy, nx, ny, 0.0, el, z_cornice,
                m='trim', height=0.50, proj=0.44, steps=3, dentils=True,
            )
            mesh.box_local('brick_red', ox, oy, dx, dy, nx, ny, 0.0, el, -0.28, 0.04, z_eave, z_eave + 0.58)
            mesh.box_local('trim', ox, oy, dx, dy, nx, ny, -0.02, el + 0.02, -0.32, 0.10, z_eave + 0.58, z_eave + 0.72)

            # Register 3 front mansard dormers aligned to the 3 bays
            for uc in bay_centers:
                dormer_specs.append((ox, oy, dx, dy, nx, ny, uc, 1.12))
            continue

        # --- REAR COURTYARD ELEVATIONS (LONDON STOCK BRICK WITH RECESSED SASH WINDOWS) ---
        mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, 0.0, el, -0.25, 0.04, z_base, z_gf0)

        n_bays = 2 if el >= 3.5 else 1
        end_margin = 0.52 if n_bays == 2 else 0.45
        bay_step = (el - 2.0 * end_margin) / n_bays
        bay_centers = [end_margin + (bi + 0.5) * bay_step for bi in range(n_bays)]
        r_win_w = min(1.06, bay_step * 0.56)

        floor_bands = [
            (z_gf0, z_gf1, z_gf0 + 0.80, z_gf1 - 0.65),
            (z_gf1, z_f1_1, z_f1_0 + 0.45, z_f1_1 - 0.55),
            (z_f1_1, z_f2_1, z_f2_0 + 0.45, z_f2_1 - 0.55),
            (z_f2_1, z_eave, z_f3_0 + 0.40, z_f3_1 - 0.50),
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
                    sill_proj=0.10, lintel_h=0.16, lintel_proj=0.05,
                    keystone=False, pediment=None,
                )

        # Simple rear string course & brick parapet with stone coping
        mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, el, z_gf1 - 0.05, m='trim', height=0.18, proj=0.09, steps=1, dentils=False)
        mesh.box_local('stock', ox, oy, dx, dy, nx, ny, 0.0, el, -0.26, 0.02, z_eave, z_eave + 0.52)
        mesh.box_local('trim', ox, oy, dx, dy, nx, ny, -0.01, el + 0.01, -0.30, 0.06, z_eave + 0.52, z_eave + 0.64)

        # Register 2 rear mansard dormers on the main 4.25m rear elevation
        if el >= 3.5:
            for uc in bay_centers:
                dormer_specs.append((ox, oy, dx, dy, nx, ny, uc, 0.96))

    # 3. Steep dark Welsh slate mansard roof & flat lead roof deck (top = 35.10m matching LiDAR p75=35.11m)
    inner_roof = mesh.mansard_roof(
        poly, z_eave=z_eave, z_top=z_mansard_top, inset=1.25,
        slope_m='slate_dark', cap_m='lead', parapet_m='stock', parapet_h=0.35,
    )

    # 4. Lead-cheeked mansard dormer windows emerging from front & rear slate slopes
    for ox, oy, dx, dy, nx, ny, uc, dw in dormer_specs:
        dox = ox - 0.56 * nx
        doy = oy - 0.56 * ny
        mesh.dormer_window(
            dox, doy, dx, dy, nx, ny, uc,
            z0=z_eave + 0.36, width=dw, height=1.52, depth=1.10,
            cheek_m='lead', frame_m='ivory', glass_m='pane', roof_m='lead',
        )

    # 5. Roofscape details on flat lead deck: glazed skylight, standing seams & party-wall chimney stacks
    pw_edge = edges[1]
    roof_ang = atan2(float(pw_edge['dir'][1]), float(pw_edge['dir'][0]))
    rc = inner_roof.centroid
    cx, cy = float(rc.x), float(rc.y)

    # Central Victorian glazed roof skylight
    _add_roof_skylight(mesh, cx, cy, z_mansard_top, length=2.40, width=1.45, height=0.52, ang=roof_ang)

    # Subtle lead standing-seam ribs on the flat roof deck
    ca, sa = cos(roof_ang), sin(roof_ang)
    for off_u in (-2.4, -1.5, 1.5, 2.4):
        px = cx + off_u * ca
        py = cy + off_u * sa
        if inner_roof.contains(sh.Point(px, py)):
            mesh.block('lead', px, py, z_mansard_top, 0.07, 2.2, 0.06, roof_ang)

    # Two traditional London stock brick chimney stacks with stone caps & terracotta pots along party walls
    # Top of pots: (z_eave + 0.20) + 2.35 + 0.22 + 0.55 = 35.67m (~lidar_p95 = 35.64m)
    for edge_idx, frac, n_pots in ((1, 0.36, 3), (5, 0.62, 3)):
        pe = edges[edge_idx]
        pox, poy = float(pe['p0'][0]), float(pe['p0'][1])
        pdx, pdy = float(pe['dir'][0]), float(pe['dir'][1])
        pnx, pny = float(pe['normal'][0]), float(pe['normal'][1])
        pel = float(pe['length'])
        pang = atan2(pdy, pdx)
        u = pel * frac
        # Offset inward by 0.72m from party wall so stack sits solidly within footprint
        sx = pox + u * pdx - 0.72 * pnx
        sy = poy + u * pdy - 0.72 * pny
        if poly.contains(sh.Point(sx, sy)):
            mesh.chimney_stack(
                sx, sy, z_eave + 0.20,
                l=1.65, w=0.72, h=2.35, ang=pang,
                body_m='stock', cap_m='trim', pot_m='terracotta', n_pots=n_pots,
            )

    return mesh.to_payload()
