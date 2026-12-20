"""Refined 3D architectural model for Building #44 (OSM ID: 309585526).

Real building: Pethick-Lawrence House (formerly LSE Tower Three, building code PEL / TW3),
3 Clement's Inn, Westminster, London WC2A 2AZ (51.513958, -0.115748) — the northernmost
13-storey tower of the 1971 Clement's Inn (Mobil Court) three-tower complex, linked on its
SE party walls (edges 8-9) to Fawcett House (Tower Two, OSM 309585529) and overlooking
Clement's Inn to the east and Grange Court / LSE Square to the north-west. Renamed by LSE
in November 2018 to honour women's suffrage campaigner Emmeline Pethick-Lawrence.

Architectural character:
- 1971 British Late Modernist / Brutalist precast concrete university tower with a faceted
  15-edge chamfered polygonal footprint harmonizing with Fawcett House (309585529) and
  Pankhurst House (309585532).
- Grounded dark granite plinth extending down to z_ground_min - 1.50m (10.04m) and stepping
  cleanly across the 2.5m grade change between Clement's Inn (14.04m) and LSE Square (11.54m).
- Two-storey podium base with exposed structural concrete pilotis, deeply recessed
  dark-framed ground and first-floor glazing, cantilevered modernist steel/bronze entrance
  canopy with LSE red portal framing on Clement's Inn (edge 0), and a heavy overhanging
  precast concrete transfer fascia.
- 11-storey tower shaft (13 storeys total) articulated by full-height vertical precast
  concrete fins and corner piers, horizontal precast aggregate spandrel panels with
  chamfered drip sills and recessed shadow-gap channels, and deeply recessed dark-anodized
  modular ribbon windows with upper ventilation transoms.
- Clean flat concrete party walls on the SE link edges (edges 8 and 9) with zero windows
  or cross-boundary protrusions.
- Deep precast concrete crowning fascia and zinc-coped parapet (z = 57.80m, matching LiDAR
  p75 = 57.86m), gravel flat roof deck (z = 56.48m, matching LiDAR p50 = 56.37m), stepped
  two-tier rooftop plant enclosure & lift-motor penthouse (z = 58.62m, matching z_current_max
  = 58.58m / LiDAR p95 = 59.01m) with acoustic louvre screens, HVAC chillers, cylindrical
  exhaust fans, roof-access skylight, and perimeter fall-arrest handrail.
"""
from __future__ import annotations

from math import atan2, cos, hypot, sin
import shapely as sh
import shapely.geometry as sg

from refined_buildings.common import ArchMesh


def _safe_buffer(poly: sg.Polygon, dist: float) -> sg.Polygon | None:
    """Inset or offset a polygon safely, returning the largest valid Polygon or None."""
    g = poly.buffer(dist, join_style=2)
    if g.is_empty:
        return None
    if g.geom_type == 'Polygon':
        return g if g.area > 0.5 else None
    if g.geom_type == 'MultiPolygon':
        best = max(g.geoms, key=lambda p: p.area)
        return best if best.area > 0.5 else None
    return None


def _bay_count_for_length(L: float) -> int:
    """Choose modular 1970s precast bay count (~2.15-2.55m rhythm) for each faceted edge."""
    if L >= 11.5:
        return 5
    if L >= 8.8:
        return 4
    if L >= 6.2:
        return 3
    if L >= 3.4:
        return 2
    if L >= 1.5:
        return 1
    return 0


def _modernist_window_bay(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z0: float, z1: float,
    glass_m: str = 'pane',
    frame_m: str = 'bronze',
    sill_m: str = 'stone_dark',
    recess: float = 0.24,
    add_mullion: bool = True,
) -> None:
    """Deeply recessed 1970s modernist ribbon-window bay with dark anodized framing."""
    w = u1 - u0
    h = z1 - z0
    if w < 0.40 or h < 0.60:
        return

    gd = -recess + 0.04
    # Recessed glass pane
    mesh.box_local(
        glass_m, ox, oy, dx, dy, nx, ny,
        u0 + 0.04, u1 - 0.04, gd - 0.03, gd, z0 + 0.04, z1 - 0.04,
    )

    # Dark anodized outer perimeter frame (jambs & head)
    ft = 0.055
    fd0, fd1 = gd, gd + 0.065
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, u0, u0 + ft, fd0, fd1, z0, z1)
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, u1 - ft, u1, fd0, fd1, z0, z1)
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, u0, u1, fd0, fd1, z1 - ft, z1)

    # Upper ventilation transom bar (~72% up the opening)
    zt = z0 + h * 0.72
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, u0 + ft, u1 - ft, fd0, fd1, zt - 0.028, zt + 0.028)

    # Secondary central vertical sub-mullion on wider bays
    if add_mullion and w >= 1.30:
        um = 0.5 * (u0 + u1)
        mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, um - 0.025, um + 0.025, fd0, fd1, z0 + 0.03, z1 - ft)

    # Dark stone/metal weather sill flashing
    mesh.box_local(
        sill_m, ox, oy, dx, dy, nx, ny,
        u0 - 0.02, u1 + 0.02, -recess + 0.02, 0.06, z0 - 0.07, z0 + 0.04,
    )


def _podium_glazing_bay(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z0: float, z1: float,
    glass_m: str = 'glass_clear',
    frame_m: str = 'shopfront_dark',
    recess: float = 0.36,
) -> None:
    """Deeply recessed ground-floor university lobby / shopfront glazing bay."""
    w = u1 - u0
    h = z1 - z0
    if w < 0.50 or h < 0.85:
        return

    gd = -recess + 0.05
    mesh.box_local(
        glass_m, ox, oy, dx, dy, nx, ny,
        u0 + 0.05, u1 - 0.05, gd - 0.03, gd, z0 + 0.05, z1 - 0.05,
    )

    # Heavy dark-framed jambs, head & kickplate
    ft = 0.07
    fd0, fd1 = gd, gd + 0.08
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, u0, u0 + ft, fd0, fd1, z0, z1)
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, u1 - ft, u1, fd0, fd1, z0, z1)
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, u0, u1, fd0, fd1, z1 - 0.10, z1)
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, u0, u1, fd0, fd1, z0, z0 + 0.14)

    # Primary transom bar at ~70% height
    zt = z0 + h * 0.70
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, u0 + ft, u1 - ft, fd0, fd1, zt - 0.035, zt + 0.035)

    # Intermediate mullions for wider bays
    n_sub = 2 if w > 2.4 else (1 if w > 1.25 else 0)
    for k in range(1, n_sub + 1):
        um = u0 + w * k / (n_sub + 1)
        mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, um - 0.03, um + 0.03, fd0, fd1, z0 + 0.14, z1 - 0.10)


def _build_roofscape(
    mesh: ArchMesh,
    poly: sg.Polygon,
    edges: list[dict],
    z_roof: float,
    z_parapet: float,
    z_plant_t1: float,
    z_plant_t2: float,
) -> None:
    """Build flat gravel roof deck, parapet upstand, two-tier Brutalist plant penthouse,
    acoustic louvre screens, HVAC chillers, exhaust cowls, skylight, and safety handrail."""
    inner_deck = _safe_buffer(poly, -0.40)
    if inner_deck is not None:
        parapet_ring = poly.difference(inner_deck)
        if not parapet_ring.is_empty:
            mesh.extrude_polygon_walls('concrete', parapet_ring, z_roof, z_parapet)
            mesh.cap_polygon('zinc', parapet_ring, z_parapet)
        mesh.cap_polygon('gravel', inner_deck, z_roof)
    else:
        inner_deck = poly
        mesh.cap_polygon('gravel', poly, z_roof)

    # Align rooftop mechanical equipment with the primary western/eastern tower axis (edge 14)
    e_axis = edges[14]
    dx_l, dy_l = float(e_axis['dir'][0]), float(e_axis['dir'][1])
    ang = atan2(dy_l, dx_l)
    ca, sa = cos(ang), sin(ang)

    # 1. Lower stepped plant / acoustic screen tier
    plant_poly = _safe_buffer(poly, -2.55)
    if plant_poly is not None:
        mesh.extrude_polygon_walls('concrete', plant_poly, z_roof, z_plant_t1)
        mesh.cap_polygon('felt', plant_poly, z_plant_t1)

        pts = list(sh.orient_polygons(plant_poly).exterior.coords)
        for a, b in zip(pts, pts[1:]):
            el = hypot(b[0] - a[0], b[1] - a[1])
            if el < 1.1:
                continue
            edx, edy = (b[0] - a[0]) / el, (b[1] - a[1]) / el
            enx, eny = edy, -edx
            # Zinc coping rim
            mesh.box_local(
                'zinc', a[0], a[1], edx, edy, enx, eny,
                -0.05, el + 0.05, -0.04, 0.14, z_plant_t1 - 0.12, z_plant_t1 + 0.05,
            )
            # Dark recessed louvre backing & horizontal steel blades
            mesh.box_local(
                'iron', a[0], a[1], edx, edy, enx, eny,
                0.22, el - 0.22, 0.0, 0.05, z_roof + 0.30, z_plant_t1 - 0.22,
            )
            for k in range(3):
                zl = z_roof + 0.44 + k * 0.34
                if zl + 0.08 < z_plant_t1 - 0.18:
                    mesh.box_local(
                        'steel', a[0], a[1], edx, edy, enx, eny,
                        0.25, el - 0.25, 0.04, 0.13, zl, zl + 0.07,
                    )

    # 2. Upper central lift-motor & primary AHU penthouse core
    core_poly = _safe_buffer(poly, -4.35)
    if core_poly is not None and z_plant_t2 > z_plant_t1 + 0.25:
        mesh.extrude_polygon_walls('concrete', core_poly, z_plant_t1, z_plant_t2)
        mesh.cap_polygon('zinc', core_poly, z_plant_t2)
        pts2 = list(sh.orient_polygons(core_poly).exterior.coords)
        for a, b in zip(pts2, pts2[1:]):
            el = hypot(b[0] - a[0], b[1] - a[1])
            if el < 0.75:
                continue
            edx, edy = (b[0] - a[0]) / el, (b[1] - a[1]) / el
            enx, eny = edy, -edx
            mesh.box_local(
                'zinc', a[0], a[1], edx, edy, enx, eny,
                -0.04, el + 0.04, -0.04, 0.10, z_plant_t2 - 0.12, z_plant_t2 + 0.04,
            )
        cx, cy = core_poly.representative_point().x, core_poly.representative_point().y
        z_mech = z_plant_t2
    elif plant_poly is not None:
        cx, cy = plant_poly.representative_point().x, plant_poly.representative_point().y
        z_mech = z_plant_t1
    else:
        cx, cy = poly.centroid.x, poly.centroid.y
        z_mech = z_roof

    # 3. Rooftop HVAC chiller housings with cylindrical exhaust fan cowls
    safe_zone = poly.buffer(-2.0)
    for du, dv, l_u, w_v, h_u in (
        (-2.6, 0.3, 2.8, 1.5, 0.42),
        (2.5, -0.4, 2.5, 1.4, 0.38),
    ):
        ux = cx + du * ca - dv * sa
        uy = cy + du * sa + dv * ca
        if safe_zone.contains(sg.Point(ux, uy)):
            mesh.block('steel', ux, uy, z_mech, l_u, w_v, h_u, ang=ang, top='zinc')
            for fu in (-0.65, 0.65):
                fx = ux + fu * ca
                fy = uy + fu * sa
                mesh.cylinder('iron', fx, fy, z_mech + h_u, 0.34, 0.30, 0.16, n=10, top_m='steel')

    # Rooftop stair-access skylight hatch on penthouse roof
    mesh.block('bronze', cx, cy, z_mech, 2.2, 1.5, 0.22, ang=ang)
    mesh.block('skylight', cx, cy, z_mech + 0.22, 1.9, 1.2, 0.16, ang=ang, top='skylight')

    # Secondary AHU / extract housing on north and south roof lobes (on main roof deck)
    for along_off in (-8.5, 8.5):
        ux = poly.centroid.x + along_off * ca
        uy = poly.centroid.y + along_off * sa
        if inner_deck.buffer(-1.8).contains(sg.Point(ux, uy)):
            mesh.block('steel', ux, uy, z_roof, 3.0, 1.9, 1.25, ang=ang, top='zinc')
            mesh.block('iron', ux, uy, z_roof + 1.25, 2.7, 1.6, 0.18, ang=ang)
            for f_off in (-0.65, 0.65):
                fx = ux + f_off * ca
                fy = uy + f_off * sa
                mesh.cylinder('iron', fx, fy, z_roof + 1.43, 0.44, 0.40, 0.20, n=10, top_m='steel')

    # 4. Perimeter rooftop fall-arrest safety handrail inset 0.95m from parapet
    rail_poly = _safe_buffer(poly, -0.95)
    if rail_poly is not None:
        pts_r = list(sh.orient_polygons(rail_poly).exterior.coords)
        z_rail_top = z_parapet + 0.42
        for a, b in zip(pts_r, pts_r[1:]):
            el = hypot(b[0] - a[0], b[1] - a[1])
            if el < 1.0:
                continue
            edx, edy = (b[0] - a[0]) / el, (b[1] - a[1]) / el
            enx, eny = edy, -edx
            mesh.box_local('steel', a[0], a[1], edx, edy, enx, eny, 0.0, el, -0.02, 0.02, z_rail_top - 0.04, z_rail_top)
            mesh.box_local('steel', a[0], a[1], edx, edy, enx, eny, 0.0, el, -0.02, 0.02, z_rail_top - 0.46, z_rail_top - 0.42)
            n_posts = max(2, int(el / 2.8) + 1)
            for ip in range(n_posts):
                up = el * ip / max(1, n_posts - 1)
                mesh.box_local('steel', a[0], a[1], edx, edy, enx, eny, up - 0.02, up + 0.02, -0.02, 0.02, z_roof, z_rail_top)


def build_refined(spec: dict) -> list:
    """Build refined 3D geometry for OSM 309585526 (Pethick-Lawrence House / LSE Tower Three)."""
    mesh = ArchMesh(spec['label'])

    poly_data = spec['polygons'][0]
    ext = poly_data['exterior']
    poly = sh.orient_polygons(sg.Polygon(ext))
    edges = poly_data['edges']
    n_edges = len(edges)

    z_g_min = float(spec['z_ground_min'])    # 11.54m
    z_base = z_g_min - 1.50                  # 10.04m (extended foundation down to z_ground_min - 1.5)

    # 13-storey vertical elevation schedule calibrated to LiDAR & harmonized with Fawcett/Pankhurst:
    # lidar_p50 = 56.37m, lidar_p75 = 57.86m, z_current_max = 58.58m, lidar_p95 = 59.01m
    z_g_top = 18.20                          # Ground floor ceiling (absorbs 11.54-14.04m site slope)
    z_podium_top = 21.50                     # 1st floor podium top (2 storeys: G + 1)
    n_tower_floors = 11                      # Floors 2..12 -> 13 storeys total
    fl_h = 3.18                              # 11 * 3.18 = 34.98m
    z_roof = z_podium_top + n_tower_floors * fl_h  # 56.48m (matches LiDAR p50 = 56.37m)
    z_parapet = z_roof + 1.32                      # 57.80m (matches LiDAR p75 = 57.86m)
    z_plant_t1 = 57.96                             # Lower acoustic-louvre plant tier
    z_plant_t2 = 58.62                             # Central lift-motor penthouse (matches top ~58.58m)

    # 1. Watertight core structural extrusion (clean flat concrete on party walls,
    # dark recessed backing on exposed walls behind precast concrete fins & spandrels)
    for edge in edges:
        p0 = edge['p0']
        p1 = edge['p1']
        is_party = bool(edge.get('is_party_wall', False))
        wall_m = 'concrete' if is_party else 'stone_dark'
        mesh.quad(
            wall_m,
            (p0[0], p0[1], z_base),
            (p1[0], p1[1], z_base),
            (p1[0], p1[1], z_parapet),
            (p0[0], p0[1], z_parapet),
        )
    mesh.cap_polygon('concrete', poly, z_base)

    # 2. Architectural articulation on all exposed (non-party-wall) edges
    # Edge 0 (9.55m, NE, dist 4.28m) is the primary Clement's Inn showcase entrance frontage;
    # Edge 14 (8.07m, E, dist 6.57m) and Edge 11 (5.95m, NE, dist 9.49m) also front Clement's Inn;
    # Edge 1 (13.12m, NW) and Edge 4 (13.60m, W) front Grange Court / LSE Square.
    for ei, edge in enumerate(edges):
        if edge.get('is_party_wall', False):
            continue

        ox, oy = float(edge['p0'][0]), float(edge['p0'][1])
        dx, dy = float(edge['dir'][0]), float(edge['dir'][1])
        nx, ny = float(edge['normal'][0]), float(edge['normal'][1])
        L = float(edge['length'])
        zg0 = float(edge['z_ground_0'])
        zg1 = float(edge['z_ground_1'])
        street_dist = float(edge.get('street_dist', 15.0))

        prev_party = bool(edges[(ei - 1) % n_edges].get('is_party_wall', False))
        next_party = bool(edges[(ei + 1) % n_edges].get('is_party_wall', False))

        # Slight clearance next to party walls so projections never cross the shared wall plane
        u_lo = 0.08 if prev_party else 0.0
        u_hi = L - (0.08 if next_party else 0.0)

        is_clements_inn = street_dist < 10.5
        is_plaza_front = ei in (1, 4)
        n_bays = _bay_count_for_length(L)

        # Very short step jog (e.g. edge 3, 0.82m): clean structural concrete bands only
        if n_bays == 0:
            zg_mid = 0.5 * (zg0 + zg1)
            mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, u_lo, u_hi, -0.02, 0.16, z_base, zg_mid + 0.50)
            mesh.box_local('concrete', ox, oy, dx, dy, nx, ny, u_lo, u_hi, -0.02, 0.20, zg_mid + 0.50, z_podium_top)
            mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u_lo, u_hi, -0.02, 0.34, z_podium_top - 0.28, z_podium_top + 0.24)
            mesh.box_local('concrete', ox, oy, dx, dy, nx, ny, u_lo, u_hi, -0.02, 0.22, z_podium_top + 0.24, z_roof)
            mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u_lo, u_hi, -0.02, 0.32, z_roof - 0.06, z_parapet - 0.14)
            mesh.box_local('zinc', ox, oy, dx, dy, nx, ny, u_lo, u_hi, -0.06, 0.35, z_parapet - 0.14, z_parapet)
            continue

        corner_w = 0.42 if L >= 5.5 else 0.26
        usable = (u_hi - u_lo) - 2.0 * corner_w
        if usable < 0.7:
            corner_w = 0.16
            usable = (u_hi - u_lo) - 2.0 * corner_w
        pitch = usable / n_bays

        # --- A. Sloped Dark Granite Plinth & Two-Storey Podium (z_base .. z_podium_top) ---
        for bi in range(n_bays + 1):
            up = u_lo + corner_w + bi * pitch
            pw = 0.44 if bi in (0, n_bays) else 0.34
            mesh.box_local(
                'concrete', ox, oy, dx, dy, nx, ny,
                up - pw * 0.5, up + pw * 0.5, -0.02, 0.28, z_base, z_podium_top - 0.28,
            )

        for bi in range(n_bays):
            bu0 = u_lo + corner_w + bi * pitch
            bu1 = bu0 + pitch
            buc = 0.5 * (bu0 + bu1)
            t = buc / max(L, 1e-4)
            zg_local = zg0 + (zg1 - zg0) * t
            plinth_top = max(z_g_min + 0.35, zg_local + 0.38)

            # Sloped granite plinth base hugging Clement's Inn / Grange Court / LSE Square grade
            mesh.box_local(
                'granite_dark', ox, oy, dx, dy, nx, ny,
                bu0 - 0.04, bu1 + 0.04, -0.02, 0.18, z_base, plinth_top,
                top_m='stone_dark',
            )

            wu0 = bu0 + 0.20
            wu1 = bu1 - 0.20
            is_entrance_bay = (ei == 0 and bi in (1, 2))
            if is_entrance_bay or ((is_clements_inn or is_plaza_front) and bi % 2 == 0):
                gf_glass = 'window_warm'
            else:
                gf_glass = 'glass_clear'

            # Ground-floor deeply recessed glazing (double-height impression on lower LSE Square side)
            _podium_glazing_bay(
                mesh, ox, oy, dx, dy, nx, ny,
                wu0, wu1, plinth_top + 0.08, z_g_top - 0.36,
                glass_m=gf_glass, frame_m='shopfront_dark', recess=0.36,
            )

            # First-floor podium glazing
            f1_glass = 'window_warm' if ((is_clements_inn or is_plaza_front) and (bi + ei) % 3 == 0) else 'pane'
            _modernist_window_bay(
                mesh, ox, oy, dx, dy, nx, ny,
                wu0, wu1, z_g_top + 0.46, z_podium_top - 0.44,
                glass_m=f1_glass, frame_m='bronze', sill_m='stone_dark',
                recess=0.28, add_mullion=(wu1 - wu0 >= 1.40),
            )

        # Ground-to-first-floor concrete slab fascia
        mesh.box_local(
            'stone_warm', ox, oy, dx, dy, nx, ny,
            u_lo, u_hi, -0.02, 0.25, z_g_top - 0.32, z_g_top + 0.40,
        )

        # Primary Clement's Inn entrance portal & cantilevered canopy (edge 0)
        if ei == 0 and n_bays >= 4:
            can_u0 = u_lo + corner_w + 1.0 * pitch - 0.24
            can_u1 = u_lo + corner_w + 3.0 * pitch + 0.24
            zg_ent = max(zg0, zg1)
            # LSE signature red portal surround frame (matching Clement's Inn refurbishment)
            mesh.box_local('red', ox, oy, dx, dy, nx, ny, can_u0 - 0.24, can_u0, 0.02, 0.40, zg_ent - 0.10, z_g_top - 0.30)
            mesh.box_local('red', ox, oy, dx, dy, nx, ny, can_u1, can_u1 + 0.24, 0.02, 0.40, zg_ent - 0.10, z_g_top - 0.30)
            mesh.box_local('red', ox, oy, dx, dy, nx, ny, can_u0 - 0.24, can_u1 + 0.24, 0.02, 0.42, z_g_top - 0.64, z_g_top - 0.28)
            # Cantilevered modernist concrete/steel entrance canopy with bronze front fascia
            mesh.box_local(
                'concrete', ox, oy, dx, dy, nx, ny,
                can_u0 - 0.12, can_u1 + 0.12, -0.02, 1.35, z_g_top - 0.34, z_g_top - 0.06,
                top_m='zinc',
            )
            mesh.box_local(
                'bronze', ox, oy, dx, dy, nx, ny,
                can_u0 - 0.15, can_u1 + 0.15, 1.28, 1.40, z_g_top - 0.36, z_g_top - 0.04,
            )

        # Secondary projecting canopy hood on LSE Square / Grange Court plaza frontage (edge 1)
        if ei == 1 and n_bays >= 4:
            can_u0 = u_lo + corner_w + 1.5 * pitch
            can_u1 = u_lo + corner_w + 3.5 * pitch
            mesh.box_local(
                'iron', ox, oy, dx, dy, nx, ny,
                can_u0, can_u1, -0.02, 1.05, z_g_top - 0.34, z_g_top - 0.12,
                top_m='zinc',
            )
            mesh.box_local(
                'bronze', ox, oy, dx, dy, nx, ny,
                can_u0 - 0.03, can_u1 + 0.03, 0.98, 1.09, z_g_top - 0.36, z_g_top - 0.10,
            )

        # Heavy overhanging 1970s precast concrete podium transfer cornice (z_podium_top)
        mesh.box_local('stone_dark', ox, oy, dx, dy, nx, ny, u_lo, u_hi, -0.02, 0.20, z_podium_top - 0.44, z_podium_top - 0.28)
        mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u_lo, u_hi, -0.02, 0.38, z_podium_top - 0.28, z_podium_top + 0.26, top_m='trim')

        # --- B. 11-Storey Precast Concrete Tower Shaft (z_podium_top .. z_roof) ---
        # Continuous full-height corner concrete piers and vertical precast concrete fins
        mesh.box_local('concrete', ox, oy, dx, dy, nx, ny, u_lo, u_lo + corner_w, -0.02, 0.25, z_podium_top + 0.24, z_roof)
        mesh.box_local('concrete', ox, oy, dx, dy, nx, ny, u_hi - corner_w, u_hi, -0.02, 0.25, z_podium_top + 0.24, z_roof)
        for bi in range(1, n_bays):
            uf = u_lo + corner_w + bi * pitch
            mesh.box_local('trim', ox, oy, dx, dy, nx, ny, uf - 0.13, uf + 0.13, -0.02, 0.28, z_podium_top + 0.24, z_roof)

        # Floor-by-floor projecting precast spandrel bands + shadow reveals + recessed strip windows
        for fi in range(n_tower_floors):
            zf0 = z_podium_top + fi * fl_h
            zf1 = zf0 + fl_h
            win_z0 = zf0 + 0.94
            win_z1 = zf1 - 0.26

            if fi > 0:
                # Recessed dark shadow-gap drip channel beneath each spandrel
                mesh.box_local('stone_dark', ox, oy, dx, dy, nx, ny, u_lo, u_hi, -0.02, 0.11, zf0 - 0.24, zf0 - 0.10)
                # Projecting precast concrete floor spandrel apron
                mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u_lo, u_hi, -0.02, 0.24, zf0 - 0.10, zf0 + 0.80)
                # Chamfered precast drip sill coping
                mesh.box_local('trim', ox, oy, dx, dy, nx, ny, u_lo, u_hi, -0.02, 0.29, zf0 + 0.80, zf0 + 0.90)
            else:
                mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u_lo, u_hi, -0.02, 0.23, zf0 + 0.26, zf0 + 0.80)
                mesh.box_local('trim', ox, oy, dx, dy, nx, ny, u_lo, u_hi, -0.02, 0.28, zf0 + 0.80, zf0 + 0.90)

            for bi in range(n_bays):
                bu0 = u_lo + corner_w + bi * pitch + (0.14 if bi > 0 else 0.04)
                bu1 = u_lo + corner_w + (bi + 1) * pitch - (0.14 if bi < n_bays - 1 else 0.04)

                h_seed = (fi * 17 + bi * 11 + ei * 7) % 13
                if h_seed in (1, 7):
                    g_m = 'window_warm'
                elif h_seed in (4, 10):
                    g_m = 'smoke'
                else:
                    g_m = 'pane'

                _modernist_window_bay(
                    mesh, ox, oy, dx, dy, nx, ny,
                    bu0, bu1, win_z0, win_z1,
                    glass_m=g_m, frame_m='bronze', sill_m='stone_dark',
                    recess=0.24, add_mullion=(bu1 - bu0 >= 1.30),
                )

        # --- C. Crowning Precast Concrete Fascia & Zinc-Coped Parapet (z_roof .. z_parapet) ---
        mesh.box_local('stone_dark', ox, oy, dx, dy, nx, ny, u_lo, u_hi, -0.02, 0.13, z_roof - 0.26, z_roof - 0.06)
        mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u_lo, u_hi, -0.02, 0.34, z_roof - 0.06, z_parapet - 0.14)
        mesh.box_local('zinc', ox, oy, dx, dy, nx, ny, u_lo, u_hi, -0.06, 0.37, z_parapet - 0.14, z_parapet)

    # 3. Flat Modernist Roof Deck, Parapet Upstand & Stepped Rooftop Mechanical Penthouse
    _build_roofscape(
        mesh,
        poly=poly,
        edges=edges,
        z_roof=z_roof,
        z_parapet=z_parapet,
        z_plant_t1=z_plant_t1,
        z_plant_t2=z_plant_t2,
    )

    return mesh.to_payload()
