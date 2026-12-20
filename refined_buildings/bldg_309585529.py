"""Refined 3D architectural model for OSM 309585529 — Fawcett House (LSE Tower Two).

Location: 2 Clement's Inn (Mobil Court), London WC2A 2AE (51.51381, -0.11541).
Architecture: 1971 Late Modernist 13-storey faceted university/office tower (central tower
of the linked 1-3 Clement's Inn Mobil Court complex), refurbished 2016-2018 by ArchitecturePLB.

Key architectural features:
- Faceted 15-edge chamfered polygonal tower footprint with clean masonry party walls
  connecting to Pankhurst House (Tower One, NW) and Pethick-Lawrence House (Tower Three, SE).
- Dark granite sloped ground plinth grounded at z_ground_min - 0.6m with structural concrete
  pilotis, recessed floor-to-ceiling ground glazing, and ArchitecturePLB's refurbished
  Clement's Inn showcase entrance featuring LSE signature red cladding surround, cantilevered
  steel/bronze entrance canopy, revolving door, and glazed cafe frontage.
- 11 typical upper tower storeys (levels 1-11) with projecting precast concrete horizontal
  spandrel panels, bevelled drip sills, dark recessed shadow-gap grooves, projecting vertical
  precast concrete fins/piers, and deeply recessed modular ribbon glazing with dark anodized
  aluminium frames, horizontal transoms, and subtle warm-lit interior office variation.
- Stepped precast concrete crown fascia and zinc-coped parapet above level 11.
- 13th-level stepped rooftop plant enclosure and lift-motor penthouse with acoustic louvre
  screens, HVAC chiller units, cylindrical exhaust fan cowls, roof access hatch, steel
  walkways, and perimeter safety handrail matching LiDAR p50/p75/p95 heights.
"""
from __future__ import annotations

from math import atan2, cos, hypot, pi, sin
import shapely.geometry as sg
import shapely as sh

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


def _build_ground_floor_edge(
    mesh: ArchMesh,
    edge: dict,
    idx: int,
    z_base: float,
    z_gf_top: float,
    ext_start: float,
    ext_end: float,
    is_showcase_entrance: bool,
) -> None:
    """Build articulated ground floor: sloped dark granite plinth, pilotis, glazed frontage,
    and on the main Clement's Inn faces, the ArchitecturePLB red-framed showcase entrance."""
    ox, oy = edge['p0']
    dx, dy = edge['dir']
    nx, ny = edge['normal']
    L = float(edge['length'])
    zg0 = float(edge['z_ground_0'])
    zg1 = float(edge['z_ground_1'])
    zg_hi = max(zg0, zg1)

    # 1. Grounded dark granite plinth absorbing street slope
    z_plinth_top = zg_hi + 0.55 if not is_showcase_entrance else zg_hi + 0.18
    mesh.box_local(
        'granite_dark', ox, oy, dx, dy, nx, ny,
        -ext_start, L + ext_end, -0.05, 0.24, z_base, z_plinth_top,
        top_m='stone_dark',
    )

    # 2. Ground-floor soffit / transfer beam at z_gf_top
    z_beam_bot = z_gf_top - 0.62
    mesh.box_local(
        'concrete', ox, oy, dx, dy, nx, ny,
        -ext_start, L + ext_end, -0.02, 0.30, z_beam_bot, z_gf_top,
        top_m='trim',
    )
    # Recessed shadow slot under ground-floor transfer beam
    mesh.box_local(
        'stone_dark', ox, oy, dx, dy, nx, ny,
        0.0, L, -0.02, 0.14, z_beam_bot - 0.10, z_beam_bot,
    )

    # 3. Structural concrete perimeter pilotis / piers
    pier_w = 0.46
    n_bays = max(1, int(round(L / 2.85)))
    if L < 2.2:
        n_bays = 1

    # End piers (avoid protruding past party walls)
    if ext_start > 0.0:
        mesh.box_local(
            'concrete', ox, oy, dx, dy, nx, ny,
            -0.08, pier_w * 0.55, -0.02, 0.32, z_base, z_gf_top,
        )
    else:
        mesh.box_local(
            'concrete', ox, oy, dx, dy, nx, ny,
            0.0, pier_w * 0.60, -0.02, 0.26, z_base, z_gf_top,
        )

    if ext_end > 0.0:
        mesh.box_local(
            'concrete', ox, oy, dx, dy, nx, ny,
            L - pier_w * 0.55, L + 0.08, -0.02, 0.32, z_base, z_gf_top,
        )
    else:
        mesh.box_local(
            'concrete', ox, oy, dx, dy, nx, ny,
            L - pier_w * 0.60, L, -0.02, 0.26, z_base, z_gf_top,
        )

    # Intermediate pilotis columns
    bay_len = L / n_bays
    for k in range(1, n_bays):
        uc = k * bay_len
        mesh.box_local(
            'concrete', ox, oy, dx, dy, nx, ny,
            uc - pier_w * 0.42, uc + pier_w * 0.42, -0.02, 0.28, z_base, z_beam_bot,
        )
        # Subtle granite column base collar
        mesh.box_local(
            'granite_dark', ox, oy, dx, dy, nx, ny,
            uc - pier_w * 0.48, uc + pier_w * 0.48, -0.02, 0.32, z_base, zg_hi + 0.65,
        )

    # 4. Recessed ground-floor glazing & shopfront/lobby mullions
    z_glz_bot = z_plinth_top
    z_glz_top = z_beam_bot - 0.10
    if z_glz_top > z_glz_bot + 0.6:
        for k in range(n_bays):
            u0 = k * bay_len + (pier_w * 0.55 if k == 0 else pier_w * 0.42)
            u1 = (k + 1) * bay_len - (pier_w * 0.55 if k == n_bays - 1 else pier_w * 0.42)
            if u1 - u0 < 0.45:
                continue

            # Warm-lit lobby/cafe glass on Clement's Inn showcase edges, darker glass elsewhere
            glz_m = 'window_warm' if (is_showcase_entrance and (k % 2 == 0)) else 'glass_clear'
            mesh.box_local(
                glz_m, ox, oy, dx, dy, nx, ny,
                u0, u1, 0.01, 0.05, z_glz_bot, z_glz_top,
            )
            # Dark anodized shopfront top/bottom rails & transom
            mesh.box_local(
                'shopfront_dark', ox, oy, dx, dy, nx, ny,
                u0, u1, 0.04, 0.11, z_glz_bot, z_glz_bot + 0.09,
            )
            mesh.box_local(
                'shopfront_dark', ox, oy, dx, dy, nx, ny,
                u0, u1, 0.04, 0.11, z_glz_top - 0.09, z_glz_top,
            )
            z_tr = z_glz_bot + (z_glz_top - z_glz_bot) * 0.68
            mesh.box_local(
                'shopfront_dark', ox, oy, dx, dy, nx, ny,
                u0, u1, 0.04, 0.10, z_tr - 0.04, z_tr + 0.04,
            )
            # Central slender mullion
            um = 0.5 * (u0 + u1)
            mesh.box_local(
                'shopfront_dark', ox, oy, dx, dy, nx, ny,
                um - 0.035, um + 0.035, 0.04, 0.10, z_glz_bot, z_glz_top,
            )

    # 5. ArchitecturePLB refurbished showcase entrance on primary Clement's Inn facades
    if is_showcase_entrance and L >= 5.0:
        uc = 0.5 * L
        portal_hw = min(2.35, L * 0.36)
        u_lo = uc - portal_hw
        u_hi = uc + portal_hw

        # Bold LSE signature red architectural portal cladding frame
        frame_t = 0.30
        mesh.box_local(
            'red', ox, oy, dx, dy, nx, ny,
            u_lo - frame_t, u_lo, 0.02, 0.42, zg_hi - 0.1, z_beam_bot + 0.08,
        )
        mesh.box_local(
            'red', ox, oy, dx, dy, nx, ny,
            u_hi, u_hi + frame_t, 0.02, 0.42, zg_hi - 0.1, z_beam_bot + 0.08,
        )
        mesh.box_local(
            'red', ox, oy, dx, dy, nx, ny,
            u_lo - frame_t, u_hi + frame_t, 0.02, 0.44, z_beam_bot - 0.42, z_beam_bot + 0.12,
        )

        # Cantilevered steel/bronze entrance canopy with glazed soffit
        z_can = z_beam_bot - 0.36
        mesh.box_local(
            'iron', ox, oy, dx, dy, nx, ny,
            u_lo - 0.45, u_hi + 0.45, 0.25, 1.55, z_can, z_can + 0.18,
            top_m='zinc',
        )
        # Bronze fascia trim along front lip of canopy
        mesh.box_local(
            'bronze', ox, oy, dx, dy, nx, ny,
            u_lo - 0.46, u_hi + 0.46, 1.50, 1.59, z_can - 0.02, z_can + 0.20,
        )
        # Two diagonal/vertical steel tie-rods supporting canopy
        for ut in (u_lo + 0.25, u_hi - 0.25):
            mesh.box_local(
                'steel', ox, oy, dx, dy, nx, ny,
                ut - 0.03, ut + 0.03, 0.35, 1.35, z_can + 0.18, z_can + 0.25,
            )

        # Revolving entrance drum on the main NE showcase edge (edge 11)
        if idx == 11:
            drum_u = uc - 0.55
            drum_x = ox + drum_u * dx + 0.45 * nx
            drum_y = oy + drum_u * dy + 0.45 * ny
            mesh.cylinder('glass_clear', drum_x, drum_y, zg_hi - 0.05, 0.88, 0.88, 2.55, n=12, top_m='iron')
            mesh.cylinder('iron', drum_x, drum_y, zg_hi + 2.48, 0.92, 0.92, 0.18, n=12, top_m='zinc')


def _build_upper_tower_edge(
    mesh: ArchMesh,
    edge: dict,
    idx: int,
    z_gf_top: float,
    n_floors: int,
    floor_h: float,
    ext_start: float,
    ext_end: float,
) -> None:
    """Build 1971 Late Modernist precast concrete spandrel + vertical fin + recessed ribbon
    glazing facade along an exposed tower edge."""
    ox, oy = edge['p0']
    dx, dy = edge['dir']
    nx, ny = edge['normal']
    L = float(edge['length'])
    z_shaft_top = z_gf_top + n_floors * floor_h

    # Bay division for vertical precast fins (target ~2.15m modernist module)
    n_bays = max(1, int(round(L / 2.15)))
    bay_w = L / n_bays

    # 1. Full-height corner structural piers (strong vertical framing of faceted tower corners)
    corner_w = 0.42
    if ext_start > 0.0:
        mesh.box_local(
            'concrete', ox, oy, dx, dy, nx, ny,
            -0.10, corner_w * 0.65, -0.02, 0.30, z_gf_top, z_shaft_top,
        )
    else:
        mesh.box_local(
            'concrete', ox, oy, dx, dy, nx, ny,
            0.0, corner_w * 0.65, -0.02, 0.26, z_gf_top, z_shaft_top,
        )

    if ext_end > 0.0:
        mesh.box_local(
            'concrete', ox, oy, dx, dy, nx, ny,
            L - corner_w * 0.65, L + 0.10, -0.02, 0.30, z_gf_top, z_shaft_top,
        )
    else:
        mesh.box_local(
            'concrete', ox, oy, dx, dy, nx, ny,
            L - corner_w * 0.65, L, -0.02, 0.26, z_gf_top, z_shaft_top,
        )

    # 2. Full-height projecting vertical precast concrete structural fins between bays
    fin_w = 0.24
    for k in range(1, n_bays):
        uc = k * bay_w
        mesh.box_local(
            'concrete', ox, oy, dx, dy, nx, ny,
            uc - fin_w * 0.5, uc + fin_w * 0.5, 0.0, 0.28, z_gf_top, z_shaft_top,
        )

    # 3. Floor-by-floor horizontal precast spandrels, drip sills, shadow grooves, and recessed glazing
    spandrel_h = 1.18
    win_h = floor_h - spandrel_h  # ~2.07m window opening height

    for fl in range(n_floors):
        z_fl = z_gf_top + fl * floor_h
        z_sp_top = z_fl + spandrel_h
        z_win_top = z_fl + floor_h

        # Recessed dark shadow-gap reveal at base of each spandrel
        mesh.box_local(
            'stone_dark', ox, oy, dx, dy, nx, ny,
            -ext_start * 0.5, L + ext_end * 0.5, 0.0, 0.14, z_fl, z_fl + 0.10,
        )

        # Main precast concrete horizontal spandrel band (warm light aggregate concrete)
        mesh.box_local(
            'concrete', ox, oy, dx, dy, nx, ny,
            -ext_start, L + ext_end, 0.0, 0.23, z_fl + 0.10, z_sp_top - 0.12,
        )

        # Projecting chamfered/drip precast sill coping at top of spandrel
        mesh.box_local(
            'trim', ox, oy, dx, dy, nx, ny,
            -ext_start, L + ext_end, 0.0, 0.29, z_sp_top - 0.12, z_sp_top,
        )

        # Continuous dark anodized aluminium ribbon-window head, sill & transom rails (recessed at d=0.05..0.11)
        u_rail_0 = corner_w * 0.65
        u_rail_1 = L - corner_w * 0.65
        if u_rail_1 > u_rail_0 + 0.35:
            # Sill frame
            mesh.box_local(
                'iron', ox, oy, dx, dy, nx, ny,
                u_rail_0, u_rail_1, 0.04, 0.11, z_sp_top, z_sp_top + 0.065,
            )
            # Head frame
            mesh.box_local(
                'iron', ox, oy, dx, dy, nx, ny,
                u_rail_0, u_rail_1, 0.04, 0.11, z_win_top - 0.065, z_win_top,
            )
            # Upper ventilator transom bar (characteristic 1970s office window proportion)
            z_tr = z_sp_top + win_h * 0.72
            mesh.box_local(
                'iron', ox, oy, dx, dy, nx, ny,
                u_rail_0, u_rail_1, 0.04, 0.10, z_tr - 0.032, z_tr + 0.032,
            )

            # Per-bay deeply recessed glazing & secondary slim metal mullion
            for k in range(n_bays):
                bu0 = max(u_rail_0, k * bay_w + (0.0 if k == 0 else fin_w * 0.5))
                bu1 = min(u_rail_1, (k + 1) * bay_w - (0.0 if k == n_bays - 1 else fin_w * 0.5))
                if bu1 - bu0 < 0.30:
                    continue

                # Deterministic subtle interior lighting variation across academic offices
                h_val = (idx * 37 + fl * 19 + k * 13) % 17
                if h_val in (2, 9):
                    glass_m = 'window_warm'
                elif h_val in (5, 11, 14):
                    glass_m = 'glass'
                else:
                    glass_m = 'pane'

                mesh.box_local(
                    glass_m, ox, oy, dx, dy, nx, ny,
                    bu0, bu1, 0.01, 0.045, z_sp_top + 0.06, z_win_top - 0.06,
                )

                # Secondary slim vertical dark-aluminium mullion inside wide bays
                if bu1 - bu0 >= 1.25:
                    um = 0.5 * (bu0 + bu1)
                    mesh.box_local(
                        'iron', ox, oy, dx, dy, nx, ny,
                        um - 0.025, um + 0.025, 0.045, 0.105, z_sp_top + 0.06, z_win_top - 0.06,
                    )

    # 4. Crown fascia & parapet cornice above top floor
    z_crown_0 = z_shaft_top
    z_crown_1 = z_shaft_top + 1.25
    # Shadow groove
    mesh.box_local(
        'stone_dark', ox, oy, dx, dy, nx, ny,
        -ext_start * 0.5, L + ext_end * 0.5, 0.0, 0.16, z_crown_0, z_crown_0 + 0.14,
    )
    # Deep precast concrete parapet fascia
    mesh.box_local(
        'concrete', ox, oy, dx, dy, nx, ny,
        -ext_start, L + ext_end, 0.0, 0.28, z_crown_0 + 0.14, z_crown_1 - 0.16,
    )
    # Stepped trim/zinc coping at top of parapet
    mesh.box_local(
        'trim', ox, oy, dx, dy, nx, ny,
        -ext_start, L + ext_end, -0.04, 0.34, z_crown_1 - 0.16, z_crown_1 - 0.04,
    )
    mesh.box_local(
        'zinc', ox, oy, dx, dy, nx, ny,
        -ext_start, L + ext_end, -0.32, 0.35, z_crown_1 - 0.04, z_crown_1 + 0.04,
    )


def _build_roofscape(
    mesh: ArchMesh,
    poly: sg.Polygon,
    z_roof_deck: float,
    z_parapet_top: float,
    z_target_max: float,
) -> None:
    """Build authentic 13th-level stepped rooftop plant enclosure, lift-motor penthouse,
    acoustic louvre screens, HVAC chillers, exhaust cowls, and perimeter safety rails."""
    # 1. Main roof gravel deck and inner parapet return wall
    inner_deck = _safe_buffer(poly, -0.36)
    if inner_deck is not None:
        parapet_ring = poly.difference(inner_deck)
        if not parapet_ring.is_empty:
            mesh.extrude_polygon_walls('concrete', parapet_ring, z_roof_deck, z_parapet_top)
            mesh.cap_polygon('zinc', parapet_ring, z_parapet_top)
        mesh.cap_polygon('gravel', inner_deck, z_roof_deck)
    else:
        mesh.cap_polygon('gravel', poly, z_roof_deck)

    # 2. Stepped 13th-level lower plant/acoustic screen tier (matches lidar_p50 ~56.76m)
    z_tier1_top = min(z_roof_deck + 2.45, z_target_max - 1.55)
    plant_poly = _safe_buffer(poly, -2.45)
    if plant_poly is not None:
        mesh.extrude_polygon_walls('concrete', plant_poly, z_roof_deck, z_tier1_top)
        mesh.cap_polygon('felt', plant_poly, z_tier1_top)

        # Horizontal acoustic louvre slats & zinc coping around lower plant enclosure
        pts = list(sh.orient_polygons(plant_poly).exterior.coords)
        for a, b in zip(pts, pts[1:]):
            el = hypot(b[0] - a[0], b[1] - a[1])
            if el < 1.2:
                continue
            edx, edy = (b[0] - a[0]) / el, (b[1] - a[1]) / el
            enx, eny = edy, -edx
            # Coping cap
            mesh.box_local(
                'zinc', a[0], a[1], edx, edy, enx, eny,
                -0.06, el + 0.06, -0.04, 0.14, z_tier1_top - 0.12, z_tier1_top + 0.06,
            )
            # Recessed dark backing + 3 horizontal louvre blades
            mesh.box_local(
                'iron', a[0], a[1], edx, edy, enx, eny,
                0.25, el - 0.25, 0.0, 0.05, z_roof_deck + 0.45, z_tier1_top - 0.25,
            )
            for k in range(4):
                zl = z_roof_deck + 0.62 + k * 0.40
                if zl + 0.10 < z_tier1_top - 0.20:
                    mesh.box_local(
                        'steel', a[0], a[1], edx, edy, enx, eny,
                        0.28, el - 0.28, 0.04, 0.14, zl, zl + 0.08,
                    )

    # 3. Upper central lift-motor & primary AHU penthouse (matches z_current_max ~58.77m / lidar_p95 ~59.03m)
    z_tier2_top = z_target_max - 0.12
    core_poly = _safe_buffer(poly, -4.55)
    if core_poly is not None and z_tier2_top > z_tier1_top + 0.5:
        mesh.extrude_polygon_walls('concrete', core_poly, z_tier1_top, z_tier2_top)
        mesh.cap_polygon('zinc', core_poly, z_tier2_top)
        # Parapet trim band around top of lift penthouse
        pts2 = list(sh.orient_polygons(core_poly).exterior.coords)
        for a, b in zip(pts2, pts2[1:]):
            el = hypot(b[0] - a[0], b[1] - a[1])
            if el < 0.8:
                continue
            edx, edy = (b[0] - a[0]) / el, (b[1] - a[1]) / el
            enx, eny = edy, -edx
            mesh.box_local(
                'zinc', a[0], a[1], edx, edy, enx, eny,
                -0.05, el + 0.05, -0.04, 0.12, z_tier2_top - 0.14, z_tier2_top + 0.06,
            )

    # 4. Rooftop mechanical units, cylindrical exhaust fan cowls, and telecom/flue accents
    # Place inside core_poly or plant_poly centroid using oriented axis of main south facade
    cx, cy = poly.representative_point().x, poly.representative_point().y
    if core_poly is not None:
        cx, cy = core_poly.representative_point().x, core_poly.representative_point().y
        z_mech = z_tier2_top
    elif plant_poly is not None:
        cx, cy = plant_poly.representative_point().x, plant_poly.representative_point().y
        z_mech = z_tier1_top
    else:
        z_mech = z_roof_deck

    ang = atan2(-0.24855, 0.96862)  # aligned with main south facade axis
    ca, sa = cos(ang), sin(ang)

    # Two HVAC chiller/AHU housings on the upper roof
    for du, dv, l_u, w_v, h_u in (
        (-2.2, 0.4, 2.8, 1.4, 0.65),
        (2.0, -0.5, 2.4, 1.3, 0.58),
    ):
        ux = cx + du * ca - dv * sa
        uy = cy + du * sa + dv * ca
        if poly.buffer(-1.8).contains(sg.Point(ux, uy)):
            mesh.block('steel', ux, uy, z_mech, l_u, w_v, h_u, ang=ang, top='zinc')
            # Fan shroud cylinders on top of unit
            for fu in (-0.6, 0.6):
                fx = ux + fu * ca
                fy = uy + fu * sa
                mesh.cylinder('iron', fx, fy, z_mech + h_u, 0.34, 0.30, 0.22, n=10, top_m='steel')

    # Vertical stainless exhaust flue & comms pole
    fx = cx + 0.2 * ca - 1.2 * sa
    fy = cy + 0.2 * sa + 1.2 * ca
    if poly.buffer(-2.0).contains(sg.Point(fx, fy)):
        mesh.cylinder('steel', fx, fy, z_mech, 0.22, 0.20, 1.15, n=10, top_m='iron')

    # Maintenance roof-access skylight/hatch on lower plant terrace
    if plant_poly is not None:
        hx = cx - 4.2 * ca + 1.4 * sa
        hy = cy - 4.2 * sa - 1.4 * ca
        if plant_poly.buffer(-0.8).contains(sg.Point(hx, hy)):
            mesh.block('iron', hx, hy, z_tier1_top, 1.8, 1.2, 0.35, ang=ang, top='skylight')

    # 5. Perimeter rooftop fall-arrest safety handrail inset 0.9m from parapet
    rail_poly = _safe_buffer(poly, -0.95)
    if rail_poly is not None:
        pts_r = list(sh.orient_polygons(rail_poly).exterior.coords)
        z_rail_base = z_roof_deck
        z_rail_top = z_parapet_top + 0.45
        for a, b in zip(pts_r, pts_r[1:]):
            el = hypot(b[0] - a[0], b[1] - a[1])
            if el < 1.0:
                continue
            edx, edy = (b[0] - a[0]) / el, (b[1] - a[1]) / el
            enx, eny = edy, -edx
            # Top & mid horizontal rails
            mesh.box_local('steel', a[0], a[1], edx, edy, enx, eny, 0.0, el, -0.02, 0.02, z_rail_top - 0.04, z_rail_top)
            mesh.box_local('steel', a[0], a[1], edx, edy, enx, eny, 0.0, el, -0.02, 0.02, z_rail_top - 0.48, z_rail_top - 0.44)
            # Stanchion posts every ~2.8m
            n_posts = max(2, int(el / 2.8) + 1)
            for ip in range(n_posts):
                up = el * ip / max(1, n_posts - 1)
                mesh.box_local('steel', a[0], a[1], edx, edy, enx, eny, up - 0.02, up + 0.02, -0.02, 0.02, z_rail_base, z_rail_top)


def build_refined(spec: dict) -> list:
    """Build refined 3D geometry for OSM 309585529 (Fawcett House / LSE Tower Two)."""
    mesh = ArchMesh(spec['label'])

    poly_data = spec['polygons'][0]
    ext_coords = poly_data['exterior']
    poly = sh.orient_polygons(sg.Polygon(ext_coords))
    edges = poly_data['edges']
    n_edges = len(edges)

    z_ground_min = float(spec['z_ground_min'])
    z_ground_max = float(spec['z_ground_max'])
    z_target_max = float(spec['z_current_max'])  # 58.77m (matches lidar_p75=57.95, lidar_p95=59.03)

    # Vertical datum levels
    z_base = z_ground_min - 0.60         # 12.19m (cleanly grounded below lowest street grade)
    z_gf_top = z_ground_max + 4.35       # 18.47m (tall refurbished ground floor)
    n_upper_floors = 11                  # Ground + 11 typical upper floors + 13th-level rooftop plant = 13 storeys
    floor_h = 3.24                       # 11 * 3.24 = 35.64m -> z_shaft_top = 54.11m
    z_shaft_top = z_gf_top + n_upper_floors * floor_h
    z_roof_deck = z_shaft_top + 0.20     # 54.31m
    z_parapet_top = z_shaft_top + 1.25   # 55.36m

    # 1. Watertight structural core extrusion (all walls from z_base to z_parapet_top)
    # Party walls remain clean flat concrete; exposed walls serve as the dark recessed backing
    # behind the projecting precast concrete spandrels, fins, and glazing planes.
    for i, edge in enumerate(edges):
        p0 = edge['p0']
        p1 = edge['p1']
        is_party = bool(edge.get('is_party_wall', False))
        wall_m = 'concrete' if is_party else 'stone_dark'
        mesh.quad(
            wall_m,
            (p0[0], p0[1], z_base),
            (p1[0], p1[1], z_base),
            (p1[0], p1[1], z_parapet_top),
            (p0[0], p0[1], z_parapet_top),
        )

    # Bottom cap to keep volume closed
    mesh.cap_polygon('concrete', poly, z_base)

    # 2. Architectural articulation on all non-party-wall edges
    # Edges 8 (5.54m, NE, dist 3.57m) and 11 (6.94m, NE, dist 3.20m) are the primary
    # Clement's Inn street-facing frontages hosting ArchitecturePLB's refurbished showcase entrance.
    showcase_edges = {8, 11}

    for i, edge in enumerate(edges):
        if edge.get('is_party_wall', False):
            continue

        prev_party = bool(edges[(i - 1) % n_edges].get('is_party_wall', False))
        next_party = bool(edges[(i + 1) % n_edges].get('is_party_wall', False))
        ext_start = 0.0 if prev_party else 0.12
        ext_end = 0.0 if next_party else 0.12

        _build_ground_floor_edge(
            mesh,
            edge,
            idx=i,
            z_base=z_base,
            z_gf_top=z_gf_top,
            ext_start=ext_start,
            ext_end=ext_end,
            is_showcase_entrance=(i in showcase_edges),
        )

        _build_upper_tower_edge(
            mesh,
            edge,
            idx=i,
            z_gf_top=z_gf_top,
            n_floors=n_upper_floors,
            floor_h=floor_h,
            ext_start=ext_start,
            ext_end=ext_end,
        )

    # 3. 13th-level stepped rooftop plant enclosure, lift penthouse & mechanical roofscape
    _build_roofscape(
        mesh,
        poly=poly,
        z_roof_deck=z_roof_deck,
        z_parapet_top=z_parapet_top,
        z_target_max=z_target_max,
    )

    return mesh.to_payload()
