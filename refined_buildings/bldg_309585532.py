"""Refined 3D architectural model for Building #23 (OSM ID: 309585532).

Real building: Fawcett House (formerly LSE Tower Two, building code FAW / TW2),
2 Clement's Inn, Westminster, London WC2A 2AZ — the central 13-storey tower of
the 1971 Clement's Inn three-tower complex (linked to Pankhurst House / Tower One
on the SE party wall and Pethick-Lawrence House / Tower Three on the NW party wall),
renamed by LSE on 23 November 2018 to honour women's suffrage campaigners.

Architectural character:
- 1970s British Late Modernist / Brutalist precast concrete university tower with
  distinctive twin chamfered-octagonal lobes joined by a recessed central waist.
- Sloped dark granite plinth anchored cleanly below lowest street level
  (z_ground_min - 0.60m), supporting a two-storey podium base with exposed
  structural concrete pilotis, deeply recessed dark-framed ground/first-floor
  glazing (campus frontage & pub/entrance bays), a projecting modernist entrance
  canopy on Clement's Inn, and a heavy overhanging precast concrete transfer fascia.
- 11-storey tower shaft (13 storeys total) articulated by continuous vertical
  precast concrete fins/mullions, deep horizontal precast concrete spandrel bands
  with dark recessed shadow-gap drip channels, and deeply recessed dark-bronze
  framed modular strip windows with ventilation transoms.
- Clean concrete party walls on the SE and NW link edges (zero windows or
  protrusions).
- Deep precast concrete crowning fascia and parapet (z ~ 57.8m, matching LiDAR
  p75 = 57.91m), gravel/felt flat roof deck, and setback rooftop Brutalist
  lift-motor & plant penthouse with louvred ventilation screens, chiller unit,
  and roof maintenance rails (z ~ 59.4m, matching LiDAR p95 = 59.53m).
"""
from __future__ import annotations

from math import atan2
import shapely as sh

from refined_buildings.common import ArchMesh


def _modernist_window_bay(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z0: float, z1: float,
    glass_m: str = 'pane',
    frame_m: str = 'bronze',
    sill_m: str = 'stone_dark',
    recess: float = 0.26,
    add_mullion: bool = True,
) -> None:
    """Deeply recessed 1970s modernist precast bay window with dark anodized framing."""
    w = u1 - u0
    h = z1 - z0
    if w < 0.45 or h < 0.65:
        return

    gd = -recess + 0.04
    # Recessed glass plane
    mesh.box_local(glass_m, ox, oy, dx, dy, nx, ny, u0 + 0.04, u1 - 0.04, gd - 0.03, gd, z0 + 0.04, z1 - 0.04)

    # Dark anodized outer perimeter frame (head, sill rail, jambs)
    ft = 0.055
    fd0, fd1 = gd, gd + 0.065
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, u0, u0 + ft, fd0, fd1, z0, z1)
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, u1 - ft, u1, fd0, fd1, z0, z1)
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, u0, u1, fd0, fd1, z1 - ft, z1)

    # Horizontal ventilation transom bar (~72% up the glazed opening)
    zt = z0 + h * 0.72
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, u0 + ft, u1 - ft, fd0, fd1, zt - 0.028, zt + 0.028)

    # Central vertical sub-mullion on wider bays
    if add_mullion and w >= 1.35:
        um = 0.5 * (u0 + u1)
        mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, um - 0.026, um + 0.026, fd0, fd1, z0 + 0.03, z1 - ft)

    # Recessed dark metal/stone weather sill flashing
    mesh.box_local(sill_m, ox, oy, dx, dy, nx, ny, u0 - 0.02, u1 + 0.02, -recess + 0.02, 0.06, z0 - 0.07, z0 + 0.04)


def _podium_glazing_bay(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z0: float, z1: float,
    glass_m: str = 'glass_clear',
    frame_m: str = 'shopfront_dark',
    recess: float = 0.36,
) -> None:
    """Deeply recessed podium shopfront / university ground-floor glazing bay."""
    w = u1 - u0
    h = z1 - z0
    if w < 0.55 or h < 0.90:
        return

    gd = -recess + 0.05
    # Glazed plane
    mesh.box_local(glass_m, ox, oy, dx, dy, nx, ny, u0 + 0.05, u1 - 0.05, gd - 0.03, gd, z0 + 0.05, z1 - 0.05)

    # Heavy dark-framed jambs, head & kickplate
    ft = 0.07
    fd0, fd1 = gd, gd + 0.08
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, u0, u0 + ft, fd0, fd1, z0, z1)
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, u1 - ft, u1, fd0, fd1, z0, z1)
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, u0, u1, fd0, fd1, z1 - 0.10, z1)
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, u0, u1, fd0, fd1, z0, z0 + 0.14)

    # Transom bar at ~70% height
    zt = z0 + h * 0.70
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, u0 + ft, u1 - ft, fd0, fd1, zt - 0.035, zt + 0.035)

    # Intermediate mullions for wider podium bays
    n_sub = 2 if w > 2.4 else (1 if w > 1.3 else 0)
    for k in range(1, n_sub + 1):
        um = u0 + w * k / (n_sub + 1)
        mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, um - 0.03, um + 0.03, fd0, fd1, z0 + 0.14, z1 - 0.10)


def _bay_count_for_length(L: float) -> int:
    """Choose authentic modular bay count along each faceted tower edge."""
    if L >= 11.5:
        return 5
    if L >= 9.0:
        return 4
    if L >= 5.8:
        return 3
    if L >= 3.4:
        return 2
    if L >= 1.6:
        return 1
    return 0


def build_refined(spec: dict) -> list:
    mesh = ArchMesh(spec['label'])

    poly_data = spec['polygons'][0]
    ext = poly_data['exterior']
    poly = sh.orient_polygons(sh.Polygon(ext))
    edges = poly_data['edges']
    n_edges = len(edges)

    z_g_min = float(spec['z_ground_min'])
    z_base = z_g_min - 0.60  # 12.34m, grounded solidly below lowest street level

    # 13-storey vertical elevation schedule calibrated to LiDAR:
    # lidar_p50 = 56.62m, lidar_p75 = 57.91m, z_current_max = 58.74m, lidar_p95 = 59.53m
    z_g_top = 18.00           # Ground floor ceiling (~3.9-5.0m clear over sloped street)
    z_podium_top = 21.40      # 1st floor podium top (2 storeys: G + 1)
    n_tower_floors = 11       # Floors 2..12 -> 13 storeys total
    fl_h = 3.20               # 11 * 3.20 = 35.20m
    z_roof = z_podium_top + n_tower_floors * fl_h   # 56.60m (matches LiDAR p50 = 56.62m)
    z_parapet = z_roof + 1.20                       # 57.80m (matches LiDAR p75 = 57.91m)
    z_plant_top = 59.35                             # Setback lift/plant penthouse (matches p95 = 59.53m)

    # 1. Core structural massing (solid grounded plinth + concrete body; keeps party walls clean)
    mesh.extrude_polygon_walls('granite_dark', poly, z_base, z_g_min + 0.50)
    mesh.extrude_polygon_walls('concrete', poly, z_g_min + 0.50, z_parapet)

    # 2. Facade articulation on all exposed (non-party-wall) edges
    for ei, edge in enumerate(edges):
        if edge.get('is_party_wall'):
            continue

        ox, oy = float(edge['p0'][0]), float(edge['p0'][1])
        dx, dy = float(edge['dir'][0]), float(edge['dir'][1])
        nx, ny = float(edge['normal'][0]), float(edge['normal'][1])
        L = float(edge['length'])
        zg0 = float(edge['z_ground_0'])
        zg1 = float(edge['z_ground_1'])
        street_dist = float(edge.get('street_dist', 15.0))

        prev_party = bool(edges[(ei - 1) % n_edges].get('is_party_wall'))
        next_party = bool(edges[(ei + 1) % n_edges].get('is_party_wall'))

        # Slight end clearance next to party walls so projections never cross the party-wall plane
        u_pad0 = 0.10 if prev_party else 0.0
        u_pad1 = 0.10 if next_party else 0.0
        u_lo = u_pad0
        u_hi = L - u_pad1

        is_clements_inn = street_dist < 10.5   # Primary East / NE street elevations (edges 13, 14, 15)
        n_bays = _bay_count_for_length(L)

        # Narrow step edge (e.g. 0.98m waist jog): clean structural concrete corner & plinth only
        if n_bays == 0:
            zg_mid = 0.5 * (zg0 + zg1)
            mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, u_lo, u_hi, -0.02, 0.14, z_base, zg_mid + 0.55)
            mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u_lo, u_hi, -0.02, 0.16, z_podium_top - 0.35, z_podium_top + 0.18)
            mesh.box_local('concrete', ox, oy, dx, dy, nx, ny, u_lo, u_hi, -0.02, 0.18, z_roof - 0.10, z_parapet)
            continue

        # Corner framing precast concrete piers (full height above podium, plus heavy podium pilotis)
        corner_w = 0.42 if L >= 5.5 else 0.28
        usable = (u_hi - u_lo) - 2.0 * corner_w
        if usable < 0.7:
            corner_w = 0.18
            usable = (u_hi - u_lo) - 2.0 * corner_w
        pitch = usable / n_bays

        # --- A. Sloped Dark Granite Plinth & Two-Storey Podium (z_base .. z_podium_top) ---
        # Ground-floor structural concrete pilotis at corners and bay divisions
        for bi in range(n_bays + 1):
            up = u_lo + corner_w + bi * pitch
            pw = 0.44 if bi in (0, n_bays) else 0.34
            mesh.box_local('concrete', ox, oy, dx, dy, nx, ny, up - pw * 0.5, up + pw * 0.5, -0.02, 0.26, z_base, z_podium_top - 0.30)

        for bi in range(n_bays):
            bu0 = u_lo + corner_w + bi * pitch
            bu1 = bu0 + pitch
            buc = 0.5 * (bu0 + bu1)
            t = buc / max(L, 1e-4)
            zg_local = zg0 + (zg1 - zg0) * t
            plinth_top = max(z_g_min + 0.40, zg_local + 0.42)

            # Sloped granite plinth base hugging Clement's Inn / courtyard grade
            mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, bu0 - 0.04, bu1 + 0.04, -0.02, 0.16, z_base, plinth_top)

            # Ground-floor recessed glazing (warm-lit campus entrance / pub bays on Clement's Inn)
            wu0 = bu0 + 0.20
            wu1 = bu1 - 0.20
            is_entrance = (ei == 13 and bi in (1, 2))
            gf_glass = 'window_warm' if (is_entrance or (is_clements_inn and bi % 2 == 0)) else 'glass_clear'
            _podium_glazing_bay(
                mesh, ox, oy, dx, dy, nx, ny,
                wu0, wu1, plinth_top + 0.08, z_g_top - 0.38,
                glass_m=gf_glass, frame_m='shopfront_dark', recess=0.38,
            )

            # First-floor podium glazing (recessed behind structural piers)
            f1_glass = 'window_warm' if (is_clements_inn and (bi + ei) % 3 == 0) else 'pane'
            _modernist_window_bay(
                mesh, ox, oy, dx, dy, nx, ny,
                wu0, wu1, z_g_top + 0.48, z_podium_top - 0.46,
                glass_m=f1_glass, frame_m='bronze', sill_m='stone_dark',
                recess=0.30, add_mullion=(wu1 - wu0 >= 1.45),
            )

        # Ground-to-first-floor concrete slab fascia
        mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u_lo, u_hi, -0.02, 0.24, z_g_top - 0.32, z_g_top + 0.42)

        # Projecting modernist concrete & bronze entrance canopy on main Clement's Inn frontage (edge 13)
        if ei == 13 and n_bays >= 4:
            can_u0 = u_lo + corner_w + 1.0 * pitch - 0.22
            can_u1 = u_lo + corner_w + 3.0 * pitch + 0.22
            mesh.box_local('concrete', ox, oy, dx, dy, nx, ny, can_u0, can_u1, -0.04, 1.25, z_g_top - 0.34, z_g_top - 0.04, top_m='zinc')
            mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, can_u0 - 0.03, can_u1 + 0.03, 1.18, 1.30, z_g_top - 0.36, z_g_top - 0.02)

        # Heavy overhanging 1970s precast concrete podium transfer cornice (z_podium_top)
        mesh.box_local('stone_dark', ox, oy, dx, dy, nx, ny, u_lo, u_hi, -0.02, 0.20, z_podium_top - 0.44, z_podium_top - 0.28)
        mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u_lo, u_hi, -0.02, 0.38, z_podium_top - 0.28, z_podium_top + 0.26, top_m='trim')

        # --- B. 11-Storey Precast Concrete Tower Shaft (z_podium_top .. z_roof) ---
        # Continuous full-height vertical precast concrete fins (signature Clement's Inn rhythm)
        mesh.box_local('concrete', ox, oy, dx, dy, nx, ny, u_lo, u_lo + corner_w, -0.02, 0.24, z_podium_top + 0.24, z_roof)
        mesh.box_local('concrete', ox, oy, dx, dy, nx, ny, u_hi - corner_w, u_hi, -0.02, 0.24, z_podium_top + 0.24, z_roof)
        for bi in range(1, n_bays):
            uf = u_lo + corner_w + bi * pitch
            mesh.box_local('trim', ox, oy, dx, dy, nx, ny, uf - 0.13, uf + 0.13, -0.02, 0.28, z_podium_top + 0.24, z_roof)

        # Floor-by-floor projecting precast spandrel bands + recessed shadow reveals + strip windows
        for fi in range(n_tower_floors):
            zf0 = z_podium_top + fi * fl_h
            zf1 = zf0 + fl_h
            win_z0 = zf0 + 0.92
            win_z1 = zf1 - 0.28

            # Horizontal precast concrete spandrel panel (warm-pale aggregate concrete)
            if fi > 0:
                # Recessed shadow-gap drip channel beneath each spandrel
                mesh.box_local('stone_dark', ox, oy, dx, dy, nx, ny, u_lo, u_hi, -0.02, 0.10, zf0 - 0.26, zf0 - 0.10)
                # Projecting precast concrete floor spandrel apron
                mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u_lo, u_hi, -0.02, 0.24, zf0 - 0.10, zf0 + 0.88)
            else:
                # Apron above podium transfer slab
                mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u_lo, u_hi, -0.02, 0.22, zf0 + 0.26, zf0 + 0.88)

            # Recessed modular strip windows between vertical precast fins
            for bi in range(n_bays):
                bu0 = u_lo + corner_w + bi * pitch + (0.14 if bi > 0 else 0.04)
                bu1 = u_lo + corner_w + (bi + 1) * pitch - (0.14 if bi < n_bays - 1 else 0.04)

                # Realistic variation of dark academic office glass, subtle smoke reflection, and warm-lit rooms
                h_seed = (fi * 13 + bi * 7 + ei * 5) % 11
                if h_seed in (0, 6):
                    g_m = 'window_warm'
                elif h_seed in (3, 8):
                    g_m = 'smoke'
                else:
                    g_m = 'pane'

                _modernist_window_bay(
                    mesh, ox, oy, dx, dy, nx, ny,
                    bu0, bu1, win_z0, win_z1,
                    glass_m=g_m, frame_m='bronze', sill_m='stone_dark',
                    recess=0.25, add_mullion=(bu1 - bu0 >= 1.35),
                )

        # --- C. Crowning Precast Concrete Fascia & Parapet (z_roof .. z_parapet) ---
        # Deep shadow reveal under roof fascia
        mesh.box_local('stone_dark', ox, oy, dx, dy, nx, ny, u_lo, u_hi, -0.02, 0.12, z_roof - 0.28, z_roof - 0.06)
        # Bold overhanging 1970s precast crowning fascia band
        mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u_lo, u_hi, -0.02, 0.34, z_roof - 0.06, z_parapet - 0.14)
        # Metal/zinc weather coping along top of parapet
        mesh.box_local('zinc', ox, oy, dx, dy, nx, ny, u_lo, u_hi, -0.06, 0.37, z_parapet - 0.14, z_parapet)

    # 3. Flat Modernist Roof Deck, Parapet Upstand & Brutalist Rooftop Plant Penthouse
    parapet_inner = poly.buffer(-0.42, join_style=2)
    if not parapet_inner.is_empty and parapet_inner.area > 15.0:
        inner_poly = parapet_inner if parapet_inner.geom_type == 'Polygon' else max(parapet_inner.geoms, key=lambda g: g.area)
        parapet_ring = poly.difference(inner_poly)
        if not parapet_ring.is_empty:
            mesh.extrude_polygon_walls('concrete', parapet_ring, z_roof, z_parapet)
            mesh.cap_polygon('zinc', parapet_ring, z_parapet)
        # Main gravel/felt flat roof deck
        mesh.cap_polygon('gravel', inner_poly, z_roof)
    else:
        inner_poly = poly
        mesh.cap_polygon('gravel', poly, z_roof)

    # Align rooftop mechanical structures with the tower's primary longitudinal axis (edge 13)
    e_long = edges[13]
    dx_l, dy_l = float(e_long['dir'][0]), float(e_long['dir'][1])
    nx_l, ny_l = float(e_long['normal'][0]), float(e_long['normal'][1])
    ang_l = atan2(dy_l, dx_l)
    cx, cy = poly.centroid.x, poly.centroid.y

    # Central Brutalist lift-motor & plant penthouse (set back safely inside roof deck)
    plant_poly = inner_poly.buffer(-2.6, join_style=2)
    if not plant_poly.is_empty and plant_poly.area > 20.0:
        p_core = plant_poly if plant_poly.geom_type == 'Polygon' else max(plant_poly.geoms, key=lambda g: g.area)
        mesh.extrude_polygon_walls('concrete', p_core, z_roof, z_plant_top - 0.12)
        mesh.cap_polygon('felt', p_core, z_plant_top - 0.12)
        # Zinc coping rim on plant penthouse
        p_rim_in = p_core.buffer(-0.25, join_style=2)
        if not p_rim_in.is_empty:
            p_rim = p_core.difference(p_rim_in)
            mesh.extrude_polygon_walls('zinc', p_rim, z_plant_top - 0.14, z_plant_top)
            mesh.cap_polygon('zinc', p_rim, z_plant_top)

        # Louvred ventilation plant screens on east & west faces of the penthouse core
        pcx, pcy = p_core.centroid.x, p_core.centroid.y
        for side in (-1.0, 1.0):
            # Project short louvre housing strip along penthouse flank if inside roof
            lx = pcx + side * 2.4 * nx_l
            ly = pcy + side * 2.4 * ny_l
            if inner_poly.contains(sh.Point(lx, ly)):
                mesh.block('iron', lx, ly, z_roof + 0.45, 5.2, 0.35, 1.55, ang=ang_l, top='steel')
    else:
        # Fallback oriented penthouse block centered on roof
        mesh.block('concrete', cx, cy, z_roof, 11.5, 6.2, z_plant_top - z_roof - 0.12, ang=ang_l, top='felt')
        mesh.block('zinc', cx, cy, z_plant_top - 0.12, 11.7, 6.4, 0.12, ang=ang_l)

    # Rooftop AHU / chiller plant housings & extract cowls on north and south roof lobes
    for along_off in (-8.5, 8.2):
        ux = cx + along_off * dx_l
        uy = cy + along_off * dy_l
        if inner_poly.buffer(-1.8).contains(sh.Point(ux, uy)):
            mesh.block('steel', ux, uy, z_roof, 3.4, 2.2, 1.35, ang=ang_l, top='zinc')
            mesh.block('iron', ux, uy, z_roof + 1.35, 3.1, 1.9, 0.22, ang=ang_l)
            # Twin circular exhaust fans on chiller unit
            for f_off in (-0.75, 0.75):
                fx = ux + f_off * dx_l
                fy = uy + f_off * dy_l
                mesh.cylinder('iron', fx, fy, z_roof + 1.57, 0.52, 0.48, 0.24, n=10, top_m='steel')

    # Rooftop stair-access skylight / smoke-vent dome on the penthouse roof
    mesh.block('bronze', cx, cy, z_plant_top - 0.12, 2.6, 1.8, 0.28, ang=ang_l)
    mesh.block('skylight', cx, cy, z_plant_top + 0.16, 2.3, 1.5, 0.24, ang=ang_l, top='skylight')

    return mesh.to_payload()
