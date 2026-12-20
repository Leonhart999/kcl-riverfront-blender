"""Refined 3D architectural model for Building #27: Aldwych Theatre (OSM 148386208).

49 Aldwych / Drury Lane, London WC2B 4DF.
Grade II listed (NHLE 1210115) Edwardian Baroque / Beaux-Arts theatre designed by
W.G.R. Sprague and opened 23 December 1905 as the twin of the Novello Theatre.

Key real-world architectural features modeled:
- Portland stone main facades on Aldwych, the bowed Aldwych/Drury Lane corner pavilion,
  and the Drury Lane front return, transitioning to red brick with Portland stone
  dressings along the Drury Lane auditorium/stage wing and Tavistock Street rear.
- Sloped dark granite plinth grounded below z_ground_min (-0.6 m) following street slope.
- Rusticated stone ground-floor podium with recessed arched foyer portals and the
  wrapping cantilevered theatre marquee/canopy with illuminated fascia and gold/bronze trim.
- Arcaded 1st-floor (piano nobile) recessed windows with keystones and Juliet railings.
- Giant engaged Ionic order (pilasters/half-columns with bases and volute capitals)
  spanning the 2nd and 3rd floors, framing pedimented and architraved recessed sash windows.
- Stepped dentilled main cornice, pierced stone balustrade with pedestals/urns, and
  central Baroque broken-pediment cresting above the Aldwych front.
- Circular/12-sided Baroque stone drum, colonnettes, ribbed copper/verdigris corner dome,
  and gilded finial crowning the bowed corner pavilion (~37.55 m).
- Dark slate mansard roof with lead-cheeked dormers, rear red-brick & stone stage fly
  tower with pitched skylight lantern (~37.35 m), and brick chimney stacks with terracotta pots.
- Clean flush masonry on party walls (edges 0 and 3) with zero windows or overhangs.
"""
from __future__ import annotations

from math import atan2, cos, hypot, pi, sin
import shapely as sh
from shapely.geometry import Polygon, box

from refined_buildings.common import ArchMesh


def _interp_z(edge: dict, u: float) -> float:
    L = max(edge['length'], 1e-6)
    t = max(0.0, min(1.0, u / L))
    return edge['z_ground_0'] + (edge['z_ground_1'] - edge['z_ground_0']) * t


def _add_rustication(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z0: float, z1: float,
    m: str = 'stone',
    course_h: float = 0.42,
    proj: float = 0.06,
) -> None:
    """Horizontal rusticated ashlar stone courses on a ground-floor pier/wall."""
    if u1 - u0 < 0.25 or z1 - z0 < 0.35:
        return
    z = z0
    while z < z1 - 0.10:
        zt = min(z + course_h - 0.055, z1)
        if zt > z + 0.08:
            mesh.box_local(m, ox, oy, dx, dy, nx, ny, u0, u1, -0.01, proj, z, zt)
        z += course_h


def _add_arched_window(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z0: float, z1: float,
    reveal_m: str = 'trim',
    frame_m: str = 'ivory',
    glass_m: str = 'pane',
    sill_m: str = 'trim',
    recess: float = 0.24,
    mullions: int = 1,
    transoms: int = 2,
    balcony: bool = False,
) -> None:
    """Recessed 1st-floor arcaded window with stepped arch hood and bold keystone."""
    w = u1 - u0
    h = z1 - z0
    if w < 0.5 or h < 0.8:
        return
    # Main recessed window body
    mesh.recessed_window(
        ox, oy, dx, dy, nx, ny, u0, u1, z0, z1,
        reveal_m=reveal_m, frame_m=frame_m, glass_m=glass_m,
        sill_m=sill_m, lintel_m=reveal_m,
        recess=recess, mullions=mullions, transoms=transoms,
        sill_proj=0.16, lintel_h=0.14, lintel_proj=0.10,
        keystone=False, pediment=None, balcony=balcony, iron_m='iron',
    )
    # Stepped arch voussoir crown above window head
    um = 0.5 * (u0 + u1)
    hw = 0.5 * w
    # Impost blocks at springing line
    z_imp = z1 - 0.18
    mesh.box_local(reveal_m, ox, oy, dx, dy, nx, ny, u0 - 0.14, u0 + 0.06, -0.01, 0.13, z_imp, z_imp + 0.14)
    mesh.box_local(reveal_m, ox, oy, dx, dy, nx, ny, u1 - 0.06, u1 + 0.14, -0.01, 0.13, z_imp, z_imp + 0.14)
    # 3-step arched hood moulding
    mesh.box_local(reveal_m, ox, oy, dx, dy, nx, ny, u0 - 0.10, u1 + 0.10, -0.01, 0.12, z1 + 0.14, z1 + 0.28)
    mesh.box_local(reveal_m, ox, oy, dx, dy, nx, ny, um - hw * 0.72, um + hw * 0.72, -0.01, 0.13, z1 + 0.28, z1 + 0.42)
    mesh.box_local(reveal_m, ox, oy, dx, dy, nx, ny, um - hw * 0.40, um + hw * 0.40, -0.01, 0.14, z1 + 0.42, z1 + 0.52)
    # Bold projecting Baroque keystone
    mesh.box_local(reveal_m, ox, oy, dx, dy, nx, ny, um - 0.14, um + 0.14, 0.0, 0.20, z1 + 0.06, z1 + 0.58)


def _add_ionic_column_pilaster(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    uc: float, z0: float, z1: float,
    width: float = 0.62, proj: float = 0.28,
    m: str = 'stone', cap_m: str = 'trim',
) -> None:
    """Giant engaged Ionic half-column / pilaster with plinth base, shaft, and volute capital."""
    hw = width * 0.5
    # Plinth pedestal & moulded base
    mesh.box_local(cap_m, ox, oy, dx, dy, nx, ny, uc - hw - 0.09, uc + hw + 0.09, -0.02, proj + 0.08, z0, z0 + 0.42)
    mesh.box_local(cap_m, ox, oy, dx, dy, nx, ny, uc - hw - 0.05, uc + hw + 0.05, -0.02, proj + 0.05, z0 + 0.42, z0 + 0.60)
    # Engaged shaft (two-stepped profile to suggest cylindrical engagement)
    mesh.box_local(m, ox, oy, dx, dy, nx, ny, uc - hw, uc + hw, -0.02, proj * 0.72, z0 + 0.60, z1 - 0.58)
    mesh.box_local(m, ox, oy, dx, dy, nx, ny, uc - hw * 0.68, uc + hw * 0.68, proj * 0.68, proj, z0 + 0.60, z1 - 0.58)
    # Necking astragal
    mesh.box_local(cap_m, ox, oy, dx, dy, nx, ny, uc - hw - 0.04, uc + hw + 0.04, -0.02, proj + 0.04, z1 - 0.58, z1 - 0.46)
    # Ionic volute scroll cushions (left and right bolsters)
    mesh.box_local(cap_m, ox, oy, dx, dy, nx, ny, uc - hw - 0.14, uc - hw * 0.35, 0.0, proj + 0.11, z1 - 0.46, z1 - 0.16)
    mesh.box_local(cap_m, ox, oy, dx, dy, nx, ny, uc + hw * 0.35, uc + hw + 0.14, 0.0, proj + 0.11, z1 - 0.46, z1 - 0.16)
    mesh.box_local(cap_m, ox, oy, dx, dy, nx, ny, uc - hw * 0.45, uc + hw * 0.45, -0.02, proj + 0.06, z1 - 0.46, z1 - 0.16)
    # Moulded abacus
    mesh.box_local(cap_m, ox, oy, dx, dy, nx, ny, uc - hw - 0.12, uc + hw + 0.12, -0.02, proj + 0.10, z1 - 0.16, z1)


def _add_balustrade_section(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z0: float, height: float = 1.12,
    m: str = 'trim', pier_m: str = 'stone',
    urns: bool = True,
) -> None:
    """Classical pierced stone balustrade with base plinth, coping rail, balusters, and piers."""
    L = u1 - u0
    if L < 0.5:
        return
    # Base plinth & top coping rail
    mesh.box_local(m, ox, oy, dx, dy, nx, ny, u0, u1, -0.34, 0.06, z0, z0 + 0.22)
    mesh.box_local(m, ox, oy, dx, dy, nx, ny, u0 - 0.04, u1 + 0.04, -0.38, 0.10, z0 + height - 0.18, z0 + height)
    # Divide into bays separated by stone pedestals
    n_bays = max(1, int(round(L / 3.8)))
    bay_w = L / n_bays
    for b in range(n_bays + 1):
        up = u0 + b * bay_w
        pw = 0.26 if (b == 0 or b == n_bays) else 0.32
        mesh.box_local(pier_m, ox, oy, dx, dy, nx, ny, up - pw, up + pw, -0.40, 0.12, z0, z0 + height + 0.10)
        if urns and (L > 2.5):
            # Classical stone finial / urn on pedestal
            px = ox + up * dx - 0.14 * nx
            py = oy + up * dy - 0.14 * ny
            mesh.cylinder(m, px, py, z0 + height + 0.10, 0.14, 0.09, 0.14, 8)
            mesh.cylinder(m, px, py, z0 + height + 0.24, 0.09, 0.17, 0.26, 8)
            mesh.cylinder(m, px, py, z0 + height + 0.50, 0.16, 0.04, 0.18, 8)
        if b < n_bays:
            bu0 = up + pw + 0.12
            bu1 = u0 + (b + 1) * bay_w - pw - 0.12
            if bu1 > bu0 + 0.2:
                nb = max(2, int((bu1 - bu0) / 0.32))
                for k in range(nb):
                    ub = bu0 + (k + 0.5) * (bu1 - bu0) / nb
                    mesh.box_local(m, ox, oy, dx, dy, nx, ny, ub - 0.055, ub + 0.055, -0.24, -0.04, z0 + 0.22, z0 + height - 0.18)


def _add_marquee_segment(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z_bot: float,
    proj: float = 1.75, fascia_h: float = 0.92,
    illuminated: bool = True,
) -> None:
    """Cantilevered Edwardian theatre canopy / marquee with dark iron frame, gold trim, and lit fascia."""
    if u1 - u0 < 0.35:
        return
    # Main canopy deck slab
    mesh.box_local('iron', ox, oy, dx, dy, nx, ny, u0 - 0.04, u1 + 0.04, -0.05, proj, z_bot, z_bot + 0.18, top_m='lead')
    # Illuminated soffit panel underneath
    mesh.box_local('lamp_glow', ox, oy, dx, dy, nx, ny, u0 + 0.08, u1 - 0.08, 0.18, proj - 0.18, z_bot - 0.03, z_bot)
    # Front fascia box
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u0 - 0.06, u1 + 0.06, proj - 0.16, proj + 0.04, z_bot + 0.08, z_bot + fascia_h)
    # Illuminated signage strip on front face
    if illuminated and (u1 - u0) > 0.6:
        mesh.box_local('lamp_glow', ox, oy, dx, dy, nx, ny, u0 + 0.12, u1 - 0.12, proj + 0.02, proj + 0.07, z_bot + 0.22, z_bot + fascia_h - 0.18)
    # Gilded/bronze top & bottom cornice bands on marquee
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, u0 - 0.08, u1 + 0.08, proj - 0.18, proj + 0.10, z_bot + fascia_h, z_bot + fascia_h + 0.11)
    mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, u0 - 0.08, u1 + 0.08, proj - 0.18, proj + 0.09, z_bot, z_bot + 0.09)
    # Ornamental cresting / ironwork brackets along top of marquee
    L = u1 - u0
    n_br = max(1, int(L / 2.2))
    for k in range(n_br):
        ub = u0 + (k + 0.5) * L / n_br
        # Diagonal suspension rod / bracket above canopy
        mesh.box_local('iron', ox, oy, dx, dy, nx, ny, ub - 0.03, ub + 0.03, 0.0, proj * 0.88, z_bot + fascia_h + 0.05, z_bot + fascia_h + 0.16)
        # Decorative scrolled cresting medallion on fascia top
        mesh.box_local('gold', ox, oy, dx, dy, nx, ny, ub - 0.18, ub + 0.18, proj - 0.06, proj + 0.08, z_bot + fascia_h + 0.11, z_bot + fascia_h + 0.30)


def _add_foyer_portal(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z0: float, z1: float,
    stone_m: str = 'stone', trim_m: str = 'trim',
    arched: bool = True,
) -> None:
    """Recessed theatre foyer entrance / box office door with bronze mullions and glazed panels."""
    w = u1 - u0
    h = z1 - z0
    if w < 0.7 or h < 1.6:
        return
    recess = 0.38
    # Deep stone jambs & head surround
    mesh.box_local(trim_m, ox, oy, dx, dy, nx, ny, u0, u0 + 0.12, -recess, 0.04, z0, z1)
    mesh.box_local(trim_m, ox, oy, dx, dy, nx, ny, u1 - 0.12, u1, -recess, 0.04, z0, z1)
    mesh.box_local(trim_m, ox, oy, dx, dy, nx, ny, u0, u1, -recess, 0.04, z1 - 0.12, z1)
    # Warm glazed interior glow behind entrance doors
    gd = -recess + 0.05
    mesh.box_local('window_warm', ox, oy, dx, dy, nx, ny, u0 + 0.12, u1 - 0.12, gd - 0.04, gd, z0 + 0.25, z1 - 0.12)
    # Dark kickplate & bronze/timber door frame
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u0 + 0.10, u1 - 0.10, gd, gd + 0.08, z0, z0 + 0.42)
    # Transom bar at door head (2.3m above threshold)
    z_tr = min(z0 + 2.35, z1 - 0.45)
    mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, u0 + 0.10, u1 - 0.10, gd, gd + 0.08, z_tr - 0.05, z_tr + 0.05)
    # Double door stiles
    um = 0.5 * (u0 + u1)
    mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, um - 0.045, um + 0.045, gd, gd + 0.08, z0 + 0.40, z1 - 0.12)
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, um - 0.16, um - 0.11, gd + 0.06, gd + 0.12, z0 + 1.0, z0 + 1.45)
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, um + 0.11, um + 0.16, gd + 0.06, gd + 0.12, z0 + 1.0, z0 + 1.45)
    # Optional arched voussoir crown
    if arched:
        mesh.box_local(trim_m, ox, oy, dx, dy, nx, ny, u0 - 0.12, u1 + 0.12, -0.01, 0.12, z1, z1 + 0.22)
        mesh.box_local(trim_m, ox, oy, dx, dy, nx, ny, um - 0.16, um + 0.16, 0.0, 0.18, z1 - 0.04, z1 + 0.34)


def _add_baroque_corner_dome(mesh: ArchMesh, cx: float, cy: float, z_base_drum: float) -> None:
    """Baroque circular/12-sided Portland stone drum, colonnettes, ribbed copper dome & finial."""
    n = 12
    r_base = 3.25
    # Square-to-round stone plinth base inside corner
    mesh.cylinder('stone', cx, cy, z_base_drum - 0.2, r_base + 0.25, r_base + 0.15, 0.85, n, top_m='trim')
    # Drum main body (z_base_drum + 0.65 .. + 3.05)
    z_d0 = z_base_drum + 0.65
    h_drum = 2.40
    mesh.cylinder('stone', cx, cy, z_d0, r_base - 0.10, r_base - 0.10, h_drum, n, top_m='trim')
    # Engaged colonnettes & dark recessed oculus/niche panels around drum
    for i in range(n):
        ang = 2.0 * pi * i / n
        ca, sa = cos(ang), sin(ang)
        mesh.cylinder('trim', cx + (r_base - 0.02) * ca, cy + (r_base - 0.02) * sa, z_d0 + 0.10, 0.16, 0.15, h_drum - 0.20, 8)
        # Recessed dark oval/tall window between pairs of colonnettes
        ang_mid = 2.0 * pi * (i + 0.5) / n
        mx = cx + (r_base - 0.08) * cos(ang_mid)
        my = cy + (r_base - 0.08) * sin(ang_mid)
        mesh.block('pane', mx, my, z_d0 + 0.45, 0.18, 0.58, 1.35, ang=ang_mid)
    # Stepped drum cornice ring
    z_c = z_d0 + h_drum
    mesh.cylinder('trim', cx, cy, z_c, r_base + 0.05, r_base + 0.22, 0.28, n, top_m='trim')
    mesh.cylinder('trim', cx, cy, z_c + 0.28, r_base + 0.22, r_base + 0.24, 0.18, n, top_m='lead')
    # Ribbed copper / verdigris ogee-saucer Baroque dome profile
    z_dome0 = z_c + 0.46
    dome_profile = [
        (r_base - 0.05, 0.00),
        (r_base - 0.18, 0.45),
        (r_base - 0.52, 0.92),
        (r_base - 1.10, 1.38),
        (r_base - 1.85, 1.78),
        (0.75, 2.05),
    ]
    for (r0, dz0), (r1, dz1) in zip(dome_profile, dome_profile[1:]):
        mesh.cylinder('verdigris', cx, cy, z_dome0 + dz0, r0, r1, dz1 - dz0, n, top_m='copper')
    # Raised copper ribs on the dome
    for i in range(0, n, 2):
        ang = 2.0 * pi * i / n
        for (r0, dz0), (r1, dz1) in zip(dome_profile[:-1], dome_profile[1:-1]):
            rm = 0.5 * (r0 + r1) + 0.04
            zm = z_dome0 + 0.5 * (dz0 + dz1)
            mesh.block('copper', cx + rm * cos(ang), cy + rm * sin(ang), zm - 0.18, 0.14, 0.14, 0.42, ang=ang)
    # Crown lantern & gilded Baroque finial (~37.55 m peak)
    z_lan = z_dome0 + 2.05
    mesh.cylinder('trim', cx, cy, z_lan, 0.72, 0.65, 0.22, 8)
    mesh.cylinder('copper', cx, cy, z_lan + 0.22, 0.52, 0.35, 0.42, 8)
    mesh.cylinder('gold', cx, cy, z_lan + 0.64, 0.22, 0.04, 0.45, 8)


def _add_stage_fly_tower(mesh: ArchMesh, poly: Polygon, z_roof: float, z_fly_top: float) -> None:
    """Rear brick & Portland stone stage fly tower over the NW third of the footprint."""
    # Clip an oriented bounding box covering the NW rear section strictly inside poly.buffer(-1.3)
    safe_inner = poly.buffer(-1.35, join_style=2)
    if safe_inner.is_empty:
        return
    # Footprint runs roughly along (-0.575, 0.818) from Aldwych (y~283) to Tavistock St (y~338).
    # Create an oriented polygon covering the NW rear ~14 m of the theatre (stage house).
    # Rear corner near Tavistock St is around (-76.84, 338.85) to (-92.44, 325.41), midpoint (-84.64, 332.13)
    ux, uy = -0.575, 0.818   # along building length toward Tavistock St
    vx, vy = -uy, ux         # perpendicular across width
    cx, cy = -77.2, 324.8    # center of stage fly tower
    hl, hw = 7.2, 8.8        # 14.4 m x 17.6 m box
    fly_box = Polygon([
        (cx - hl * ux - hw * vx, cy - hl * uy - hw * vy),
        (cx + hl * ux - hw * vx, cy + hl * uy - hw * vy),
        (cx + hl * ux + hw * vx, cy + hl * uy + hw * vy),
        (cx - hl * ux + hw * vx, cy - hl * uy + hw * vy),
    ])
    fly_poly = safe_inner.intersection(fly_box)
    if fly_poly.is_empty or fly_poly.area < 25.0:
        return
    if fly_poly.geom_type != 'Polygon':
        fly_poly = max(fly_poly.geoms, key=lambda g: g.area)
    fly_poly = sh.orient_polygons(fly_poly)

    z0 = z_roof - 0.6
    # Main red-brick fly tower walls
    mesh.extrude_polygon_walls('brick_red', fly_poly, z0, z_fly_top)
    # Stone string band and top cornice coping around fly tower
    pts = list(fly_poly.exterior.coords)
    for a, b in zip(pts, pts[1:]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = hypot(dx, dy)
        if L < 0.8:
            continue
        dx /= L
        dy /= L
        nx, ny = dy, -dx
        mesh.cornice_band(a[0], a[1], dx, dy, nx, ny, 0.0, L, z_fly_top - 0.35, m='trim', height=0.36, proj=0.22, steps=2, dentils=False)
        # Corner pilasters on fly tower
        if L > 3.5:
            mesh.pilaster(a[0], a[1], dx, dy, nx, ny, 0.45, z_roof, z_fly_top - 0.35, width=0.55, proj=0.12, m='stone', base_h=0.0, cap_h=0.25)
            mesh.pilaster(a[0], a[1], dx, dy, nx, ny, L - 0.45, z_roof, z_fly_top - 0.35, width=0.55, proj=0.12, m='stone', base_h=0.0, cap_h=0.25)
            # Clerestory stage-ventilation louvres / windows near top
            n_v = max(2, int((L - 2.0) / 3.2))
            for k in range(n_v):
                uv = 1.0 + (k + 0.5) * (L - 2.0) / n_v
                mesh.box_local('shopfront_dark', a[0], a[1], dx, dy, nx, ny, uv - 0.65, uv + 0.65, -0.02, 0.06, z_fly_top - 1.55, z_fly_top - 0.72)
                mesh.box_local('trim', a[0], a[1], dx, dy, nx, ny, uv - 0.72, uv + 0.72, -0.01, 0.11, z_fly_top - 1.65, z_fly_top - 1.54)
                mesh.box_local('trim', a[0], a[1], dx, dy, nx, ny, uv - 0.72, uv + 0.72, -0.01, 0.11, z_fly_top - 0.73, z_fly_top - 0.62)

    # Low parapet & flat lead cap on fly tower
    fly_in = fly_poly.buffer(-0.35, join_style=2)
    if not fly_in.is_empty:
        p_ring = fly_poly.difference(fly_in)
        if not p_ring.is_empty:
            mesh.extrude_polygon_walls('trim', p_ring, z_fly_top, z_fly_top + 0.42)
            mesh.cap_polygon('trim', p_ring, z_fly_top + 0.42)
        mesh.cap_polygon('lead', fly_in, z_fly_top)
        # Central stage-smoke-vent pitched skylight lantern (~37.35 m)
        c_pt = fly_in.representative_point()
        ang = atan2(uy, ux)
        mesh.block('lead', c_pt.x, c_pt.y, z_fly_top, 6.2, 4.0, 0.55, ang=ang, top='skylight')
        mesh.block('skylight', c_pt.x, c_pt.y, z_fly_top + 0.55, 5.4, 2.4, 0.25, ang=ang, top='skylight')
    else:
        mesh.cap_polygon('lead', fly_poly, z_fly_top)


def build_refined(spec: dict) -> list:
    mesh = ArchMesh(spec['label'])
    poly_data = spec['polygons'][0]
    poly = sh.orient_polygons(Polygon(poly_data['exterior']))
    edges = poly_data['edges']

    # Vertical datum levels (anchored to spec LiDAR: p50=31.31, p75=34.05, p95=37.01, max=37.57)
    z_base = spec['z_ground_min'] - 0.60   # 16.17 m (well below lowest street grade)
    z_gf_top = 22.05                        # Ground floor podium top (~4.5m above avg ground)
    z_f1_top = 25.45                        # 1st floor (arcaded piano nobile) top
    z_f2_top = 28.60                        # 2nd floor top (lower half of giant Ionic order)
    z_eave = 31.65                          # 3rd floor top / main entablature & cornice
    z_parapet = 32.80                       # Main balustrade / parapet height
    z_mansard_top = 34.25                   # Slate mansard roof cap (matches lidar_p75=34.05)
    z_fly_top = 36.65                       # Rear stage fly tower main parapet (lantern to ~37.45)

    # Edge classification based on exact Aldwych Theatre footprint geometry
    # 0, 3: Party walls (clean flush masonry, zero windows or overhangs)
    # 4: Aldwych main front (15.95 m, Portland stone)
    # 5..9: Bowed Aldwych/Drury Lane corner pavilion (~6.3 m arc, Portland stone)
    # 10: Drury Lane front stone return (12.36 m, Portland stone)
    # 11: Drury Lane long elevation (40.70 m: 0..13.5 m auditorium brick+stone, 13.5..40.7 m stage/dressing rooms)
    # 12: Tavistock Street rear stage house (20.60 m, red brick + stone)
    # 1: SW courtyard/alley elevation (24.57 m, London stock/brick)
    # 2: Short exposed step-out (1.56 m, Portland stone)

    # 1. Main Perimeter Walls (grounded at z_base to z_eave)
    for idx, edge in enumerate(edges):
        p0, p1 = edge['p0'], edge['p1']
        L = edge['length']
        dx, dy = edge['dir']
        nx, ny = edge['normal']
        ox, oy = p0[0], p0[1]

        if edge['is_party_wall']:
            wall_m = 'stone_warm' if idx == 3 else 'stock'
            mesh.quad(wall_m, (p0[0], p0[1], z_base), (p1[0], p1[1], z_base), (p1[0], p1[1], z_eave), (p0[0], p0[1], z_eave))
            # Low flush parapet on party wall (zero outward overhang)
            mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny, 0.0, L, -0.35, 0.0, z_eave, z_eave + 0.55)
            continue

        # Determine primary wall material per elevation
        if idx in (2, 4, 5, 6, 7, 8, 9, 10):
            # Grand Portland stone frontages
            mesh.quad('stone', (p0[0], p0[1], z_base), (p1[0], p1[1], z_base), (p1[0], p1[1], z_eave), (p0[0], p0[1], z_eave))
        elif idx == 11:
            # Drury Lane long elevation: stone podium below z_gf_top, red brick above
            mesh.quad('stone', (p0[0], p0[1], z_base), (p1[0], p1[1], z_base), (p1[0], p1[1], z_gf_top), (p0[0], p0[1], z_gf_top))
            mesh.quad('brick_red', (p0[0], p0[1], z_gf_top), (p1[0], p1[1], z_gf_top), (p1[0], p1[1], z_eave), (p0[0], p0[1], z_eave))
        elif idx == 12:
            # Tavistock Street rear: stone plinth/base, red brick upper
            mesh.quad('stone_warm', (p0[0], p0[1], z_base), (p1[0], p1[1], z_base), (p1[0], p1[1], z_gf_top), (p0[0], p0[1], z_gf_top))
            mesh.quad('brick_red', (p0[0], p0[1], z_gf_top), (p1[0], p1[1], z_gf_top), (p1[0], p1[1], z_eave), (p0[0], p0[1], z_eave))
        else:
            # Edge 1 (SW alley/lightwell): London stock brick
            mesh.quad('stock', (p0[0], p0[1], z_base), (p1[0], p1[1], z_base), (p1[0], p1[1], z_eave), (p0[0], p0[1], z_eave))

        # Grounded sloped dark granite plinth along every exposed edge
        n_pl = max(1, int(L / 4.0))
        for k in range(n_pl):
            u0 = L * k / n_pl
            u1 = L * (k + 1) / n_pl
            zg_mid = _interp_z(edge, 0.5 * (u0 + u1))
            mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, u0, u1, -0.02, 0.09, z_base, zg_mid + 0.72)

        # ------------------------------------------------------------------
        # EDGE 4: MAIN ALDWYCH FACADE (15.95 m, Edwardian Baroque Portland Stone)
        # ------------------------------------------------------------------
        if idx == 4:
            # 4 grand bays across 15.95 m (margins 1.15 m each side)
            n_bays = 4
            m_side = 1.10
            bay_w = (L - 2 * m_side) / n_bays
            # Rusticated ground-floor piers & recessed foyer/exit portals
            _add_rustication(mesh, ox, oy, dx, dy, nx, ny, 0.0, m_side + 0.15, _interp_z(edge, 0.5) + 0.72, z_gf_top - 0.15, m='stone')
            _add_rustication(mesh, ox, oy, dx, dy, nx, ny, L - m_side - 0.15, L, _interp_z(edge, L - 0.5) + 0.72, z_gf_top - 0.15, m='stone')
            for b in range(n_bays):
                bu0 = m_side + b * bay_w
                bu1 = bu0 + bay_w
                uc = 0.5 * (bu0 + bu1)
                zg = _interp_z(edge, uc)
                # Pier between bays
                if b > 0:
                    _add_rustication(mesh, ox, oy, dx, dy, nx, ny, bu0 - 0.42, bu0 + 0.42, zg + 0.72, z_gf_top - 0.15, m='stone')
                # Ground floor portal (foyer / theatre poster & entrance arches)
                _add_foyer_portal(mesh, ox, oy, dx, dy, nx, ny, uc - 1.05, uc + 1.05, zg + 0.05, z_gf_top - 0.65, arched=True)
                # 1st floor: Arcaded piano nobile windows with keystones & Juliet balconies
                _add_arched_window(
                    mesh, ox, oy, dx, dy, nx, ny, uc - 0.92, uc + 0.92, z_gf_top + 0.58, z_f1_top - 0.68,
                    reveal_m='trim', frame_m='ivory', glass_m='pane', sill_m='trim',
                    recess=0.25, mullions=1, transoms=2, balcony=True,
                )
                # 2nd floor: Tall recessed sash windows with triangular pediments
                mesh.recessed_window(
                    ox, oy, dx, dy, nx, ny, uc - 0.88, uc + 0.88, z_f1_top + 0.55, z_f2_top - 0.65,
                    reveal_m='trim', frame_m='ivory', glass_m='pane', sill_m='trim', lintel_m='trim',
                    recess=0.24, mullions=1, transoms=2, sill_proj=0.16, lintel_h=0.22, lintel_proj=0.12,
                    keystone=False, pediment='triangular', balcony=False,
                )
                # 3rd floor: Recessed attic/upper windows under main entablature
                mesh.recessed_window(
                    ox, oy, dx, dy, nx, ny, uc - 0.82, uc + 0.82, z_f2_top + 0.42, z_eave - 0.78,
                    reveal_m='trim', frame_m='ivory', glass_m='pane', sill_m='trim', lintel_m='trim',
                    recess=0.22, mullions=1, transoms=1, sill_proj=0.14, lintel_h=0.20, lintel_proj=0.10,
                    keystone=True, pediment='cornice', balcony=False,
                )

            # Giant engaged Ionic order spanning floors 2 & 3 (between and flanking bays)
            for b in range(n_bays + 1):
                up = m_side + b * bay_w
                if b == 0:
                    up = 0.62
                elif b == n_bays:
                    up = L - 0.62
                _add_ionic_column_pilaster(mesh, ox, oy, dx, dy, nx, ny, up, z_f1_top + 0.25, z_eave - 0.52, width=0.66, proj=0.30)

            # Wrapping theatre marquee / canopy along Aldwych front (starting 1.6 m from party wall to corner)
            _add_marquee_segment(mesh, ox, oy, dx, dy, nx, ny, 1.8, L, z_gf_top - 1.15, proj=1.75, fascia_h=0.95, illuminated=True)

            # Horizontal string courses & bold dentilled main entablature cornice
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_gf_top - 0.12, m='trim', height=0.36, proj=0.28, steps=2, dentils=False)
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_f1_top - 0.10, m='trim', height=0.42, proj=0.36, steps=3, dentils=False)
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_eave - 0.48, m='trim', height=0.56, proj=0.52, steps=3, dentils=True)

            # Classical pierced balustrade & central Baroque broken-pediment cresting
            _add_balustrade_section(mesh, ox, oy, dx, dy, nx, ny, 0.25, L - 0.25, z_eave + 0.06, height=1.12, urns=True)
            # Central sculpted pedimented attic cresting over middle two bays
            um = 0.5 * L
            mesh.box_local('stone', ox, oy, dx, dy, nx, ny, um - 3.2, um + 3.2, -0.42, 0.14, z_eave + 0.06, z_parapet + 0.75)
            mesh.box_local('trim', ox, oy, dx, dy, nx, ny, um - 3.4, um + 3.4, -0.45, 0.24, z_parapet + 0.75, z_parapet + 0.96)
            mesh.box_local('stone', ox, oy, dx, dy, nx, ny, um - 2.1, um + 2.1, -0.42, 0.18, z_parapet + 0.96, z_parapet + 1.55)
            mesh.box_local('trim', ox, oy, dx, dy, nx, ny, um - 1.1, um + 1.1, -0.40, 0.22, z_parapet + 1.55, z_parapet + 2.02)

        # ------------------------------------------------------------------
        # EDGES 5..9: BOWED CORNER ENTRANCE PAVILION (Aldwych & Drury Lane)
        # ------------------------------------------------------------------
        elif idx in (5, 6, 7, 8, 9):
            uc = 0.5 * L
            zg = _interp_z(edge, uc)
            # Continuous curved theatre canopy / marquee around the entire corner
            _add_marquee_segment(mesh, ox, oy, dx, dy, nx, ny, 0.0, L, z_gf_top - 1.15, proj=1.80, fascia_h=0.95, illuminated=True)
            # Ground-floor recessed corner foyer portals on wider arc facets
            if L >= 1.15:
                _add_foyer_portal(mesh, ox, oy, dx, dy, nx, ny, 0.12, L - 0.12, zg + 0.04, z_gf_top - 0.68, arched=False)
                # 1st floor arcaded corner windows
                _add_arched_window(
                    mesh, ox, oy, dx, dy, nx, ny, 0.14, L - 0.14, z_gf_top + 0.58, z_f1_top - 0.68,
                    reveal_m='trim', frame_m='ivory', glass_m='pane', sill_m='trim',
                    recess=0.22, mullions=1, transoms=2, balcony=False,
                )
                # 2nd & 3rd floor tall recessed corner windows
                mesh.recessed_window(
                    ox, oy, dx, dy, nx, ny, 0.14, L - 0.14, z_f1_top + 0.55, z_f2_top - 0.65,
                    reveal_m='trim', frame_m='ivory', glass_m='pane', sill_m='trim', lintel_m='trim',
                    recess=0.22, mullions=0, transoms=2, sill_proj=0.14, lintel_h=0.20, lintel_proj=0.10,
                    keystone=True, pediment='cornice', balcony=False,
                )
                mesh.recessed_window(
                    ox, oy, dx, dy, nx, ny, 0.16, L - 0.16, z_f2_top + 0.42, z_eave - 0.78,
                    reveal_m='trim', frame_m='ivory', glass_m='pane', sill_m='trim', lintel_m='trim',
                    recess=0.20, mullions=0, transoms=1, sill_proj=0.12, lintel_h=0.18, lintel_proj=0.09,
                    keystone=False, pediment=None, balcony=False,
                )
            else:
                # Narrower corner facets get giant engaged Ionic columns & rusticated piers
                _add_rustication(mesh, ox, oy, dx, dy, nx, ny, 0.0, L, zg + 0.72, z_gf_top - 0.15, m='stone')
                _add_ionic_column_pilaster(mesh, ox, oy, dx, dy, nx, ny, uc, z_f1_top + 0.25, z_eave - 0.52, width=0.58, proj=0.30)

            # Continuous curved string courses, dentilled cornice & stone balustrade
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_gf_top - 0.12, m='trim', height=0.36, proj=0.28, steps=2, dentils=False)
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_f1_top - 0.10, m='trim', height=0.42, proj=0.36, steps=3, dentils=False)
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_eave - 0.48, m='trim', height=0.56, proj=0.52, steps=3, dentils=True)
            _add_balustrade_section(mesh, ox, oy, dx, dy, nx, ny, 0.0, L, z_eave + 0.06, height=1.12, urns=(idx in (5, 7, 9)))

        # ------------------------------------------------------------------
        # EDGE 10: DRURY LANE FRONT PAVILION RETURN (12.36 m, Portland Stone)
        # ------------------------------------------------------------------
        elif idx == 10:
            n_bays = 3
            m_side = 1.05
            bay_w = (L - 2 * m_side) / n_bays
            _add_rustication(mesh, ox, oy, dx, dy, nx, ny, 0.0, m_side + 0.15, _interp_z(edge, 0.5) + 0.72, z_gf_top - 0.15, m='stone')
            _add_rustication(mesh, ox, oy, dx, dy, nx, ny, L - m_side - 0.15, L, _interp_z(edge, L - 0.5) + 0.72, z_gf_top - 0.15, m='stone')
            for b in range(n_bays):
                bu0 = m_side + b * bay_w
                bu1 = bu0 + bay_w
                uc = 0.5 * (bu0 + bu1)
                zg = _interp_z(edge, uc)
                if b > 0:
                    _add_rustication(mesh, ox, oy, dx, dy, nx, ny, bu0 - 0.40, bu0 + 0.40, zg + 0.72, z_gf_top - 0.15, m='stone')
                _add_foyer_portal(mesh, ox, oy, dx, dy, nx, ny, uc - 0.98, uc + 0.98, zg + 0.05, z_gf_top - 0.65, arched=True)
                _add_arched_window(
                    mesh, ox, oy, dx, dy, nx, ny, uc - 0.88, uc + 0.88, z_gf_top + 0.58, z_f1_top - 0.68,
                    reveal_m='trim', frame_m='ivory', glass_m='pane', sill_m='trim',
                    recess=0.24, mullions=1, transoms=2, balcony=True,
                )
                mesh.recessed_window(
                    ox, oy, dx, dy, nx, ny, uc - 0.84, uc + 0.84, z_f1_top + 0.55, z_f2_top - 0.65,
                    reveal_m='trim', frame_m='ivory', glass_m='pane', sill_m='trim', lintel_m='trim',
                    recess=0.24, mullions=1, transoms=2, sill_proj=0.16, lintel_h=0.22, lintel_proj=0.12,
                    keystone=False, pediment='triangular', balcony=False,
                )
                mesh.recessed_window(
                    ox, oy, dx, dy, nx, ny, uc - 0.80, uc + 0.80, z_f2_top + 0.42, z_eave - 0.78,
                    reveal_m='trim', frame_m='ivory', glass_m='pane', sill_m='trim', lintel_m='trim',
                    recess=0.22, mullions=1, transoms=1, sill_proj=0.14, lintel_h=0.20, lintel_proj=0.10,
                    keystone=True, pediment='cornice', balcony=False,
                )

            for b in range(n_bays + 1):
                up = 0.58 if b == 0 else (L - 0.58 if b == n_bays else m_side + b * bay_w)
                _add_ionic_column_pilaster(mesh, ox, oy, dx, dy, nx, ny, up, z_f1_top + 0.25, z_eave - 0.52, width=0.64, proj=0.28)

            # Canopy returns ~7.2 m onto Drury Lane from the corner
            _add_marquee_segment(mesh, ox, oy, dx, dy, nx, ny, 0.0, 7.2, z_gf_top - 1.15, proj=1.70, fascia_h=0.95, illuminated=True)

            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_gf_top - 0.12, m='trim', height=0.36, proj=0.28, steps=2, dentils=False)
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_f1_top - 0.10, m='trim', height=0.42, proj=0.36, steps=3, dentils=False)
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_eave - 0.48, m='trim', height=0.56, proj=0.52, steps=3, dentils=True)
            _add_balustrade_section(mesh, ox, oy, dx, dy, nx, ny, 0.15, L - 0.15, z_eave + 0.06, height=1.12, urns=True)

        # ------------------------------------------------------------------
        # EDGE 11: DRURY LANE LONG ELEVATION (40.70 m, Auditorium + Stage House)
        # ------------------------------------------------------------------
        elif idx == 11:
            # 11 bays across 40.70 m: bays 0..3 = auditorium wing (ornate brick+stone),
            # bays 4..10 = stage house & dressing rooms (brick + stone dressings, stage door)
            n_bays = 11
            m_side = 1.25
            bay_w = (L - 2 * m_side) / n_bays
            for b in range(n_bays):
                bu0 = m_side + b * bay_w
                bu1 = bu0 + bay_w
                uc = 0.5 * (bu0 + bu1)
                zg = _interp_z(edge, uc)
                is_aud = (b < 4)

                # Ground floor articulation
                if b in (0, 2, 7):
                    # Dress circle / stalls exit portals & Stage Door (bay 7)
                    _add_foyer_portal(mesh, ox, oy, dx, dy, nx, ny, uc - 0.92, uc + 0.92, zg + 0.05, min(z_gf_top - 0.55, zg + 3.15), arched=True)
                    if b == 7:
                        # Stage Door small bronze/iron canopy & warm lamp
                        _add_marquee_segment(mesh, ox, oy, dx, dy, nx, ny, uc - 1.35, uc + 1.35, min(z_gf_top - 0.70, zg + 2.85), proj=1.05, fascia_h=0.42, illuminated=True)
                elif b in (1, 3, 5, 9):
                    # Recessed ground-floor theatre poster / service windows
                    mesh.recessed_window(
                        ox, oy, dx, dy, nx, ny, uc - 0.78, uc + 0.78, zg + 0.95, z_gf_top - 0.62,
                        reveal_m='trim', frame_m='shopfront_dark', glass_m='pane', sill_m='trim', lintel_m='trim',
                        recess=0.22, mullions=1, transoms=1, sill_proj=0.12, lintel_h=0.20, lintel_proj=0.09, keystone=True,
                    )
                else:
                    # Rusticated stone pier panel on blank auditorium/stage wall bays
                    _add_rustication(mesh, ox, oy, dx, dy, nx, ny, bu0 + 0.25, bu1 - 0.25, zg + 0.72, z_gf_top - 0.18, m='stone')

                # Upper-floor windows: rich rhythm on auditorium & dressing room bays (skip 1 blank stage wall bay 5 for authenticity)
                if is_aud:
                    _add_arched_window(
                        mesh, ox, oy, dx, dy, nx, ny, uc - 0.80, uc + 0.80, z_gf_top + 0.58, z_f1_top - 0.68,
                        reveal_m='trim', frame_m='ivory', glass_m='pane', sill_m='trim',
                        recess=0.22, mullions=1, transoms=2, balcony=False,
                    )
                    mesh.recessed_window(
                        ox, oy, dx, dy, nx, ny, uc - 0.78, uc + 0.78, z_f1_top + 0.55, z_f2_top - 0.65,
                        reveal_m='trim', frame_m='ivory', glass_m='pane', sill_m='trim', lintel_m='trim',
                        recess=0.22, mullions=1, transoms=2, sill_proj=0.14, lintel_h=0.20, lintel_proj=0.10,
                        keystone=True, pediment='cornice',
                    )
                    mesh.recessed_window(
                        ox, oy, dx, dy, nx, ny, uc - 0.74, uc + 0.74, z_f2_top + 0.42, z_eave - 0.78,
                        reveal_m='trim', frame_m='ivory', glass_m='pane', sill_m='trim', lintel_m='trim',
                        recess=0.20, mullions=1, transoms=1, sill_proj=0.12, lintel_h=0.18, lintel_proj=0.08,
                    )
                elif b != 5:
                    # Dressing-room / backstage multi-pane sash windows in red brick wall with stone dressings
                    for (wz0, wz1, tr) in (
                        (z_gf_top + 0.65, z_f1_top - 0.65, 2),
                        (z_f1_top + 0.58, z_f2_top - 0.62, 2),
                        (z_f2_top + 0.45, z_eave - 0.78, 1),
                    ):
                        mesh.recessed_window(
                            ox, oy, dx, dy, nx, ny, uc - 0.68, uc + 0.68, wz0, wz1,
                            reveal_m='trim', frame_m='ivory', glass_m='pane', sill_m='trim', lintel_m='trim',
                            recess=0.20, mullions=1, transoms=tr, sill_proj=0.13, lintel_h=0.18, lintel_proj=0.08,
                            keystone=(wz0 < z_f1_top),
                        )

            # Vertical stone pilasters dividing the long Drury Lane facade into classical bays
            for b in range(n_bays + 1):
                up = 0.65 if b == 0 else (L - 0.65 if b == n_bays else m_side + b * bay_w)
                if b <= 4 or b in (6, 8, 10, n_bays):
                    mesh.pilaster(ox, oy, dx, dy, nx, ny, up, z_gf_top + 0.22, z_eave - 0.48, width=0.58, proj=0.18, m='stone', base_h=0.40, cap_h=0.42)

            # Continuous stone string courses & stepped dentilled cornice
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_gf_top - 0.12, m='trim', height=0.34, proj=0.24, steps=2, dentils=False)
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_f1_top - 0.08, m='trim', height=0.26, proj=0.18, steps=2, dentils=False)
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_eave - 0.46, m='trim', height=0.52, proj=0.44, steps=3, dentils=True)

            # Pierced balustrade on auditorium section, brick & stone coping parapet on stage house
            u_split = m_side + 4 * bay_w
            _add_balustrade_section(mesh, ox, oy, dx, dy, nx, ny, 0.15, u_split, z_eave + 0.06, height=1.08, urns=True)
            mesh.box_local('brick_red', ox, oy, dx, dy, nx, ny, u_split, L, -0.36, 0.04, z_eave + 0.06, z_eave + 0.96)
            mesh.box_local('trim', ox, oy, dx, dy, nx, ny, u_split - 0.04, L + 0.04, -0.40, 0.10, z_eave + 0.96, z_eave + 1.14)

        # ------------------------------------------------------------------
        # EDGE 12: TAVISTOCK STREET REAR STAGE-HOUSE ELEVATION (20.60 m)
        # ------------------------------------------------------------------
        elif idx == 12:
            n_bays = 5
            m_side = 1.40
            bay_w = (L - 2 * m_side) / n_bays
            for b in range(n_bays):
                bu0 = m_side + b * bay_w
                bu1 = bu0 + bay_w
                uc = 0.5 * (bu0 + bu1)
                zg = _interp_z(edge, uc)
                # Ground floor: scene dock / service doors on bays 1 & 3, windows on others
                if b in (1, 3):
                    mesh.box_local('timber_dark', ox, oy, dx, dy, nx, ny, uc - 0.95, uc + 0.95, -0.18, 0.02, zg + 0.05, z_gf_top - 0.45)
                    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, uc - 1.05, uc + 1.05, -0.02, 0.12, z_gf_top - 0.45, z_gf_top - 0.22)
                else:
                    mesh.recessed_window(
                        ox, oy, dx, dy, nx, ny, uc - 0.72, uc + 0.72, zg + 0.85, z_gf_top - 0.55,
                        reveal_m='trim', frame_m='ivory', glass_m='pane', sill_m='trim', lintel_m='trim',
                        recess=0.20, mullions=1, transoms=1, sill_proj=0.12, lintel_h=0.18, lintel_proj=0.08,
                    )
                # Upper dressing-room windows
                for (wz0, wz1, tr) in (
                    (z_gf_top + 0.65, z_f1_top - 0.65, 2),
                    (z_f1_top + 0.58, z_f2_top - 0.62, 2),
                    (z_f2_top + 0.45, z_eave - 0.78, 1),
                ):
                    mesh.recessed_window(
                        ox, oy, dx, dy, nx, ny, uc - 0.70, uc + 0.70, wz0, wz1,
                        reveal_m='trim', frame_m='ivory', glass_m='pane', sill_m='trim', lintel_m='trim',
                        recess=0.20, mullions=1, transoms=tr, sill_proj=0.12, lintel_h=0.18, lintel_proj=0.08,
                    )
            for b in range(n_bays + 1):
                up = 0.70 if b == 0 else (L - 0.70 if b == n_bays else m_side + b * bay_w)
                mesh.pilaster(ox, oy, dx, dy, nx, ny, up, z_gf_top + 0.20, z_eave - 0.44, width=0.56, proj=0.16, m='stone_warm', base_h=0.35, cap_h=0.35)
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_gf_top - 0.12, m='trim', height=0.30, proj=0.20, steps=2, dentils=False)
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_f1_top - 0.08, m='trim', height=0.24, proj=0.15, steps=2, dentils=False)
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_eave - 0.42, m='trim', height=0.46, proj=0.36, steps=3, dentils=False)
            mesh.box_local('brick_red', ox, oy, dx, dy, nx, ny, 0.0, L, -0.36, 0.04, z_eave + 0.04, z_eave + 0.92)
            mesh.box_local('trim', ox, oy, dx, dy, nx, ny, -0.04, L + 0.04, -0.40, 0.10, z_eave + 0.92, z_eave + 1.10)

        # ------------------------------------------------------------------
        # EDGE 1: SW COURTYARD / ALLEY SIDE (24.57 m, Stock Brick, Modest Windows)
        # ------------------------------------------------------------------
        elif idx == 1:
            n_bays = 6
            m_side = 1.60
            bay_w = (L - 2 * m_side) / n_bays
            for b in range(n_bays):
                uc = m_side + (b + 0.5) * bay_w
                for (wz0, wz1, tr) in (
                    (z_gf_top + 0.70, z_f1_top - 0.70, 1),
                    (z_f1_top + 0.62, z_f2_top - 0.68, 1),
                    (z_f2_top + 0.50, z_eave - 0.82, 1),
                ):
                    mesh.recessed_window(
                        ox, oy, dx, dy, nx, ny, uc - 0.62, uc + 0.62, wz0, wz1,
                        reveal_m='stone_warm', frame_m='ivory', glass_m='pane', sill_m='trim', lintel_m='trim',
                        recess=0.16, mullions=1, transoms=tr, sill_proj=0.09, lintel_h=0.15, lintel_proj=0.06,
                    )
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_gf_top - 0.10, m='trim', height=0.22, proj=0.12, steps=1, dentils=False)
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_eave - 0.30, m='trim', height=0.34, proj=0.20, steps=2, dentils=False)
            mesh.box_local('stock', ox, oy, dx, dy, nx, ny, 0.0, L, -0.34, 0.02, z_eave + 0.04, z_eave + 0.78)
            mesh.box_local('trim', ox, oy, dx, dy, nx, ny, 0.0, L, -0.38, 0.06, z_eave + 0.78, z_eave + 0.94)

        # ------------------------------------------------------------------
        # EDGE 2: SHORT STEP-OUT (1.56 m, Portland Stone)
        # ------------------------------------------------------------------
        elif idx == 2:
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_gf_top - 0.12, m='trim', height=0.34, proj=0.22, steps=2, dentils=False)
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_eave - 0.44, m='trim', height=0.46, proj=0.36, steps=2, dentils=False)
            mesh.box_local('stone', ox, oy, dx, dy, nx, ny, 0.0, L, -0.34, 0.04, z_eave + 0.04, z_eave + 0.92)

    # 2. Mansard Roof (slate_dark slopes + flat lead cap, no duplicate parapet since per-edge balustrades built)
    inner_roof = mesh.mansard_roof(
        poly, z_eave=z_eave + 0.12, z_top=z_mansard_top, inset=1.75,
        slope_m='slate_dark', cap_m='lead', parapet_m='trim', parapet_h=0.0,
    )

    # 3. Lead-Cheeked Mansard Dormer Windows along Aldwych, Drury Lane front, and Auditorium
    for idx in (4, 10, 11):
        edge = edges[idx]
        p0 = edge['p0']
        L = edge['length']
        dx, dy = edge['dir']
        nx, ny = edge['normal']
        ox, oy = p0[0] - 0.82 * nx, p0[1] - 0.82 * ny
        if idx == 4:
            # 2 dormers flanking the central Baroque attic cresting
            for uc in (3.0, L - 3.0):
                mesh.dormer_window(ox, oy, dx, dy, nx, ny, uc, z_eave + 0.55, width=1.40, height=1.65, depth=1.20, cheek_m='lead', frame_m='ivory', glass_m='pane', roof_m='lead')
        elif idx == 10:
            for uc in (2.8, 6.2, 9.6):
                mesh.dormer_window(ox, oy, dx, dy, nx, ny, uc, z_eave + 0.55, width=1.35, height=1.65, depth=1.20, cheek_m='lead', frame_m='ivory', glass_m='pane', roof_m='lead')
        elif idx == 11:
            # 4 dormers along auditorium mansard section (u = 2.8 .. 14.2)
            for uc in (3.0, 6.6, 10.2, 13.8):
                mesh.dormer_window(ox, oy, dx, dy, nx, ny, uc, z_eave + 0.55, width=1.30, height=1.55, depth=1.15, cheek_m='lead', frame_m='ivory', glass_m='pane', roof_m='lead')

    # 4. Baroque Bowed-Corner Pavilion Drum & Copper/Verdigris Dome (~37.55 m peak)
    # Center sits cleanly inside the bowed corner arc (edges 5..9)
    _add_baroque_corner_dome(mesh, cx=-49.35, cy=293.05, z_base_drum=z_eave + 0.10)

    # 5. Rear Red-Brick & Portland Stone Stage Fly Tower + Pitched Skylight Lantern
    _add_stage_fly_tower(mesh, poly, z_roof=z_mansard_top, z_fly_top=z_fly_top)

    # 6. Auditorium Roof Lantern, Plant Enclosure & Brick Chimney Stacks with Terracotta Pots
    # Building axis angle (along Drury Lane edge 11)
    ang_bldg = atan2(edges[11]['dir'][1], edges[11]['dir'][0])
    # Raised auditorium skylight lantern on central lead roof
    if not inner_roof.is_empty:
        aud_x, aud_y = -62.5, 305.5
        if poly.buffer(-3.0).contains(sh.Point(aud_x, aud_y)):
            mesh.block('lead', aud_x, aud_y, z_mansard_top, 7.2, 4.4, 0.72, ang=ang_bldg, top='skylight')
            mesh.block('skylight', aud_x, aud_y, z_mansard_top + 0.72, 6.2, 2.8, 0.32, ang=ang_bldg, top='skylight')
        # Rooftop HVAC / plant acoustic screen behind auditorium lantern
        plant_x, plant_y = -68.0, 313.0
        if poly.buffer(-2.5).contains(sh.Point(plant_x, plant_y)):
            mesh.block('zinc', plant_x, plant_y, z_mansard_top, 4.8, 3.2, 1.35, ang=ang_bldg, top='lead')
            mesh.block('iron', plant_x, plant_y, z_mansard_top + 0.25, 5.0, 3.4, 0.14, ang=ang_bldg)
            mesh.block('iron', plant_x, plant_y, z_mansard_top + 0.85, 5.0, 3.4, 0.14, ang=ang_bldg)

    # Brick chimney stacks with Portland stone caps and terracotta chimney pots
    chimney_spots = [
        (-61.0, 290.0, 2.2, 0.90, 2.5, 3),   # Near SW party wall behind Aldwych front
        (-74.0, 309.0, 2.0, 0.85, 2.4, 3),   # Along SW alley side
        (-60.5, 310.5, 1.8, 0.85, 2.2, 2),   # Along Drury Lane mid-roof
    ]
    for cx, cy, cl, cw, ch, npots in chimney_spots:
        if poly.buffer(-1.8).contains(sh.Point(cx, cy)):
            mesh.chimney_stack(
                cx, cy, z_mansard_top - 0.4,
                l=cl, w=cw, h=ch, ang=ang_bldg,
                body_m='brick_red', cap_m='trim', pot_m='terracotta', n_pots=npots,
            )

    return mesh.to_payload()
