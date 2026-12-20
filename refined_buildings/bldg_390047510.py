"""Refined 3D architectural model for OSM 390047510:
190 Strand — Central Courtyard Block (Wren House / Milford House), London WC2R.

Designed by GRID Architects for St Edward (Berkeley Group).
Contemporary Beaux-Arts / Victorian English Baroque revival residential block in
warm sandstone and Portland stone with a dark granite plinth, rusticated ground-floor
colonnade and recessed bronze-and-glass entrance portals on Arundel Street and
Milford Lane, giant-order stone pilasters, deeply recessed bronze-mullioned grid
windows with Victorian-inspired decorative Juliet balconies, stepped dentil cornices,
and a two-tier dark slate & lead mansard/penthouse roofscape with dormers, skylight
lantern, and screened plant enclosure.
"""
from __future__ import annotations

from math import atan2, cos, hypot, sin
import shapely as sh
from shapely.geometry import Polygon

from refined_buildings.common import ArchMesh


def _bay_layout(length: float, target_pitch: float = 3.45, margin: float = 1.15) -> tuple[list[tuple[float, float]], list[float]]:
    """Compute symmetric window bay intervals [(u0, u1), ...] and pier centers along an edge."""
    usable = length - 2.0 * margin
    if usable < 1.3:
        return [], []
    n_bays = max(1, int(round(usable / target_pitch)))
    pitch = usable / n_bays
    win_w = min(2.05, max(1.15, pitch * 0.56))
    bays: list[tuple[float, float]] = []
    piers: list[float] = [margin * 0.5]
    for i in range(n_bays):
        uc = margin + (i + 0.5) * pitch
        bays.append((uc - 0.5 * win_w, uc + 0.5 * win_w))
        if i < n_bays - 1:
            piers.append(margin + (i + 1.0) * pitch)
    piers.append(length - margin * 0.5)
    return bays, piers


def _build_pierced_wall_band(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    length: float,
    z_floor: float, z_ceil: float,
    win_z0: float, win_z1: float,
    bays: list[tuple[float, float]],
    wall_m: str = 'stone_warm',
    depth: float = 0.24,
) -> None:
    """Build true 3D masonry spandrels and piers around recessed window openings (d in [-depth, 0])."""
    if win_z0 > z_floor + 0.02:
        mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny, 0.0, length, -depth, 0.0, z_floor, win_z0)
    if z_ceil > win_z1 + 0.02:
        mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny, 0.0, length, -depth, 0.0, win_z1, z_ceil)
    cursor = 0.0
    for u0, u1 in bays:
        if u0 > cursor + 0.02:
            mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny, cursor, u0, -depth, 0.0, win_z0, win_z1)
        cursor = u1
    if length > cursor + 0.02:
        mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny, cursor, length, -depth, 0.0, win_z0, win_z1)


def _add_bronze_juliet(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z0: float,
    sill_m: str = 'trim',
    metal_m: str = 'bronze',
    rail_m: str = 'iron',
) -> None:
    """Victorian-inspired decorative bronze & iron Juliet balcony."""
    w = u1 - u0
    mesh.box_local(sill_m, ox, oy, dx, dy, nx, ny, u0 - 0.14, u1 + 0.14, -0.02, 0.36, z0 - 0.16, z0 + 0.02)
    mesh.box_local(metal_m, ox, oy, dx, dy, nx, ny, u0 - 0.10, u1 + 0.10, 0.28, 0.34, z0 + 0.88, z0 + 0.94)
    mesh.box_local(metal_m, ox, oy, dx, dy, nx, ny, u0 - 0.10, u1 + 0.10, 0.29, 0.33, z0 + 0.06, z0 + 0.10)
    mesh.box_local(metal_m, ox, oy, dx, dy, nx, ny, u0 - 0.10, u0 - 0.05, 0.0, 0.33, z0 + 0.02, z0 + 0.92)
    mesh.box_local(metal_m, ox, oy, dx, dy, nx, ny, u1 + 0.05, u1 + 0.10, 0.0, 0.33, z0 + 0.02, z0 + 0.92)
    n_bars = max(4, min(6, int(w / 0.34)))
    for k in range(n_bars + 1):
        ub = (u0 - 0.04) + (w + 0.08) * k / n_bars
        mesh.box_local(rail_m, ox, oy, dx, dy, nx, ny, ub - 0.016, ub + 0.016, 0.29, 0.33, z0 + 0.08, z0 + 0.89)
    mesh.box_local(metal_m, ox, oy, dx, dy, nx, ny, u0 - 0.04, u1 + 0.04, 0.29, 0.33, z0 + 0.46, z0 + 0.51)


def _add_ground_portal(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z_lo: float, z_hi: float, z_street: float,
) -> None:
    """Grand Beaux-Arts recessed residential entrance portal with bronze canopy and granite steps."""
    z_pier_lo = min(z_lo, z_street - 0.30)
    mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, u0 - 0.16, u0 + 0.06, -0.34, 0.12, z_pier_lo, z_hi)
    mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, u1 - 0.06, u1 + 0.16, -0.34, 0.12, z_pier_lo, z_hi)
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u0 + 0.04, u1 - 0.04, -0.32, -0.26, z_lo + 0.08, z_hi - 0.10)
    mesh.box_local('glass_clear', ox, oy, dx, dy, nx, ny, u0 + 0.16, u1 - 0.16, -0.28, -0.22, z_lo + 0.16, z_hi - 0.22)
    um = 0.5 * (u0 + u1)
    mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, um - 0.04, um + 0.04, -0.25, -0.18, z_lo + 0.10, z_hi - 0.18)
    z_transom = z_lo + (z_hi - z_lo) * 0.68
    mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, u0 + 0.06, u1 - 0.06, -0.25, -0.16, z_transom - 0.05, z_transom + 0.05)
    mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, u0 - 0.24, u1 + 0.24, -0.04, 0.85, z_transom + 0.08, z_transom + 0.24)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, u0 - 0.22, u1 + 0.22, -0.02, 0.28, z_hi - 0.08, z_hi + 0.26)
    mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, u0 - 0.20, u1 + 0.20, -0.20, 0.52, z_pier_lo, z_lo + 0.10)
    if z_lo - z_street > 0.25:
        z_mid = 0.5 * (z_street + z_lo)
        mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, u0 - 0.22, u1 + 0.22, 0.48, 0.88, z_pier_lo, z_mid + 0.06)


def _add_ground_bay(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z0: float, z1: float,
    warm_lit: bool = False,
) -> None:
    """Tall ground-floor colonnaded / rusticated recessed bay with bronze framing."""
    mesh.recessed_window(
        ox, oy, dx, dy, nx, ny,
        u0, u1, z0, z1,
        reveal_m='stone_dark',
        frame_m='bronze',
        glass_m='window_warm' if warm_lit else 'glass_clear',
        sill_m='granite_dark',
        lintel_m='trim',
        recess=0.28,
        mullions=1,
        transoms=1,
        sill_proj=0.14,
        lintel_h=0.26,
        lintel_proj=0.12,
        keystone=True,
    )


def build_refined(spec: dict) -> list:
    """Build the refined 3D mesh payload for 190 Strand Central Courtyard Block (OSM 390047510)."""
    mesh = ArchMesh(spec['label'])

    poly_data = spec['polygons'][0]
    ext_coords = poly_data['exterior']
    poly = sh.orient_polygons(Polygon(ext_coords))
    edges = poly_data['edges']

    z_gmin = float(spec['z_ground_min'])
    z_gmax = float(spec['z_ground_max'])
    z_base = z_gmin - 0.60  # Cleanly grounded below lowest street slope

    # Vertical storey datum levels (7 main masonry storeys + 2 mansard/penthouse roof levels)
    # Target crown ~43.4-43.9m matching lidar_p75=42.92, lidar_p95=43.56, z_current_max=44.15
    z_plinth_top = z_gmax + 0.22          # ~12.15m (clears highest ground on north side)
    z_gf_top = z_plinth_top + 4.30        # ~16.45m (grand rusticated ground floor / Level 1)
    z_belt_top = z_gf_top + 0.40          # ~16.85m (first-floor classical cornice)

    # Levels 2 to 6 (5 full classical grid storeys at 3.50m each)
    n_mid_storeys = 5
    mid_h = 3.50
    z_mid_top = z_belt_top + n_mid_storeys * mid_h  # ~34.35m
    z_main_cornice_top = z_mid_top + 0.55           # ~34.90m

    # Level 7 (Attic classical stone storey beneath the mansard)
    z_eave = z_main_cornice_top + 3.05              # ~37.95m

    # Roof Level 8 (Lower slate mansard with dormers) & Level 9 (Upper setback penthouse)
    z_mansard1_top = z_eave + 2.80                  # ~40.75m
    z_penthouse_top = z_mansard1_top + 2.45         # ~43.20m

    # 1. Grounded Dark Granite Plinth (full footprint from z_base to z_plinth_top)
    mesh.extrude_polygon_walls('granite_dark', poly, z_base, z_plinth_top)

    # Watertight recessed inner core from z_plinth_top to z_eave (prevents any light leaks)
    core_poly = poly.buffer(-0.26, join_style=2)
    if core_poly.is_empty:
        core_poly = poly
    elif core_poly.geom_type != 'Polygon':
        core_poly = max(core_poly.geoms, key=lambda g: g.area)
    mesh.extrude_polygon_walls('stone_warm', core_poly, z_plinth_top, z_eave)

    # 2. Facade Articulation per Edge (respecting party walls)
    for idx, edge in enumerate(edges):
        p0 = edge['p0']
        length = float(edge['length'])
        dx, dy = float(edge['dir'][0]), float(edge['dir'][1])
        nx, ny = float(edge['normal'][0]), float(edge['normal'][1])
        ox, oy = float(p0[0]), float(p0[1])
        is_party = bool(edge.get('is_party_wall', False))
        zg0 = float(edge.get('z_ground_0', z_gmin))
        zg1 = float(edge.get('z_ground_1', z_gmin))

        if is_party:
            # Clean flush masonry party wall — NO windows, NO protruding cornices
            mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, 0.0, length, -0.28, 0.0, z_plinth_top, z_eave)
            continue

        # Exposed street or central courtyard elevation
        mesh.box_local('stone_dark', ox, oy, dx, dy, nx, ny, -0.02, length + 0.02, -0.02, 0.10, z_plinth_top - 0.18, z_plinth_top + 0.04)

        bays, piers = _bay_layout(length, target_pitch=3.45, margin=1.15 if length > 7.0 else 0.90)

        # --- Level 1: Rusticated Ground Floor + Entrance Portals ---
        gf_win_z0 = z_plinth_top + 0.55
        gf_win_z1 = z_gf_top - 0.55
        _build_pierced_wall_band(
            mesh, ox, oy, dx, dy, nx, ny, length,
            z_plinth_top, z_gf_top, gf_win_z0, gf_win_z1,
            bays, wall_m='stone_dark', depth=0.28,
        )
        # Rustication stone channels on ground-floor piers
        for pi_idx, up in enumerate(piers):
            pw = 0.72 if (pi_idx == 0 or pi_idx == len(piers) - 1) else 0.58
            for rz in range(5):
                z_band = z_plinth_top + 0.35 + rz * 0.78
                if z_band + 0.52 < z_gf_top:
                    mesh.box_local(
                        'stone_warm', ox, oy, dx, dy, nx, ny,
                        max(0.0, up - pw * 0.5), min(length, up + pw * 0.5),
                        -0.02, 0.09, z_band, z_band + 0.52,
                    )

        # Grand entrance portal on Arundel Street (Edge 0) and Milford Lane (Edge 4)
        portal_bay_idx = len(bays) // 2 if (idx in (0, 4) and len(bays) >= 3) else -1
        for bi, (u0, u1) in enumerate(bays):
            t_mid = 0.5 * (u0 + u1) / max(length, 1e-3)
            z_local_ground = zg0 + (zg1 - zg0) * t_mid
            if bi == portal_bay_idx:
                portal_z0 = max(z_local_ground + 0.10, z_plinth_top - 0.80)
                _add_ground_portal(mesh, ox, oy, dx, dy, nx, ny, u0, u1, portal_z0, gf_win_z1 + 0.15, z_local_ground)
            else:
                warm = ((idx + bi) % 3 == 0)
                _add_ground_bay(mesh, ox, oy, dx, dy, nx, ny, u0, u1, gf_win_z0, gf_win_z1, warm_lit=warm)

        # First-floor classical belt cornice
        mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, length, z_gf_top, m='trim', height=0.40, proj=0.30, steps=3, dentils=False)

        # --- Levels 2 to 6: Classical Beaux-Arts Stone & Bronze Grid ---
        for fl in range(n_mid_storeys):
            zf0 = z_belt_top + fl * mid_h
            zf1 = zf0 + mid_h
            if fl == 0:
                wz0 = zf0 + 0.38
                wz1 = zf1 - 0.42
            else:
                wz0 = zf0 + 0.52
                wz1 = zf1 - 0.45

            _build_pierced_wall_band(
                mesh, ox, oy, dx, dy, nx, ny, length,
                zf0, zf1, wz0, wz1,
                bays, wall_m='stone_warm', depth=0.26,
            )

            for bi, (u0, u1) in enumerate(bays):
                warm = ((idx * 7 + fl * 5 + bi * 3) % 5 == 0)
                has_juliet = (fl in (0, 2)) or (fl == 1 and bi % 2 == 1)
                ped = 'cornice' if fl == 0 else None
                key = (fl in (1, 4))
                mesh.recessed_window(
                    ox, oy, dx, dy, nx, ny,
                    u0, u1, wz0, wz1,
                    reveal_m='stone',
                    frame_m='bronze',
                    glass_m='window_warm' if warm else 'pane',
                    sill_m='trim',
                    lintel_m='trim',
                    recess=0.22,
                    mullions=1,
                    transoms=1,
                    sill_proj=0.13 if not has_juliet else 0.04,
                    lintel_h=0.20,
                    lintel_proj=0.10,
                    keystone=key,
                    pediment=ped,
                    balcony=False,
                )
                if has_juliet:
                    _add_bronze_juliet(mesh, ox, oy, dx, dy, nx, ny, u0, u1, wz0)

            # Mid-elevation subtle stone string course above Level 4
            if fl == 2:
                mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, length, zf1 - 0.12, m='trim', height=0.22, proj=0.18, steps=2, dentils=False)

        # Giant-order Portland stone pilasters defining the Beaux-Arts grid (Levels 2-6)
        for pi_idx, up in enumerate(piers):
            is_corner = (pi_idx == 0 or pi_idx == len(piers) - 1)
            mesh.pilaster(
                ox, oy, dx, dy, nx, ny,
                up, z_belt_top, z_mid_top,
                width=0.68 if is_corner else 0.48,
                proj=0.18 if is_corner else 0.14,
                m='trim', base_h=0.45, cap_h=0.42,
            )

        # Main crowning classical entablature & dentil cornice above Level 6
        mesh.cornice_band(
            ox, oy, dx, dy, nx, ny, 0.0, length, z_mid_top,
            m='trim', height=0.55, proj=0.46, steps=3, dentils=(length >= 10.0),
        )

        # --- Level 7: Attic Stone Storey ---
        attic_wz0 = z_main_cornice_top + 0.50
        attic_wz1 = z_eave - 0.48
        _build_pierced_wall_band(
            mesh, ox, oy, dx, dy, nx, ny, length,
            z_main_cornice_top, z_eave, attic_wz0, attic_wz1,
            bays, wall_m='stone', depth=0.26,
        )
        for bi, (u0, u1) in enumerate(bays):
            warm = ((idx + bi) % 4 == 1)
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny,
                u0, u1, attic_wz0, attic_wz1,
                reveal_m='trim',
                frame_m='bronze',
                glass_m='window_warm' if warm else 'pane',
                sill_m='trim',
                lintel_m='trim',
                recess=0.20,
                mullions=1,
                transoms=1,
                sill_proj=0.12,
                lintel_h=0.18,
                lintel_proj=0.09,
                keystone=False,
            )
        for pi_idx, up in enumerate(piers):
            mesh.pilaster(
                ox, oy, dx, dy, nx, ny,
                up, z_main_cornice_top, z_eave - 0.15,
                width=0.50, proj=0.12, m='trim', base_h=0.22, cap_h=0.22,
            )
        mesh.cornice_band(
            ox, oy, dx, dy, nx, ny, 0.0, length, z_eave - 0.25,
            m='trim', height=0.28, proj=0.26, steps=2, dentils=False,
        )

    # 3. Roofscape — Level 8: Steep Dark Slate Mansard Roof + Lead/Bronze Dormers
    mansard1_top_poly = mesh.mansard_roof(
        poly,
        z_eave=z_eave,
        z_top=z_mansard1_top,
        inset=1.45,
        slope_m='slate_dark',
        cap_m='lead',
        parapet_m='trim',
        parapet_h=0.62,
    )

    for idx, edge in enumerate(edges):
        if edge.get('is_party_wall', False):
            continue
        p0 = edge['p0']
        length = float(edge['length'])
        dx, dy = float(edge['dir'][0]), float(edge['dir'][1])
        nx, ny = float(edge['normal'][0]), float(edge['normal'][1])
        ox, oy = float(p0[0]), float(p0[1])
        bays, _ = _bay_layout(length, target_pitch=3.45, margin=1.15 if length > 7.0 else 0.90)
        d_in = -0.62
        dox = ox + d_in * nx
        doy = oy + d_in * ny
        for bi, (u0, u1) in enumerate(bays):
            uc = 0.5 * (u0 + u1)
            if uc < 1.8 or uc > length - 1.8:
                if len(bays) > 1:
                    continue
            mesh.dormer_window(
                dox, doy, dx, dy, nx, ny,
                uc=uc,
                z0=z_eave + 0.58,
                width=min(1.55, (u1 - u0) * 0.85),
                height=1.78,
                depth=1.25,
                cheek_m='lead',
                frame_m='bronze',
                glass_m='window_warm' if ((idx + bi) % 3 == 0) else 'pane',
                roof_m='zinc',
            )

    # 4. Roofscape — Level 9: Setback Penthouse Pavilion (Lead/Zinc & Bronze Glazing)
    pent_poly = mansard1_top_poly.buffer(-1.35, join_style=2)
    if not pent_poly.is_empty and pent_poly.area > 12.0:
        if pent_poly.geom_type != 'Polygon':
            pent_poly = max(pent_poly.geoms, key=lambda g: g.area)
        pent_poly = sh.orient_polygons(pent_poly)

        mesh.extrude_polygon_walls('zinc', pent_poly, z_mansard1_top, z_penthouse_top)

        p_coords = list(pent_poly.exterior.coords)
        for a, b in zip(p_coords, p_coords[1:]):
            seg_len = hypot(b[0] - a[0], b[1] - a[1])
            if seg_len < 3.0:
                continue
            sdx, sdy = (b[0] - a[0]) / seg_len, (b[1] - a[1]) / seg_len
            snx, sny = sdy, -sdx
            u_pad = 0.9
            mesh.box_local('pane', a[0], a[1], sdx, sdy, snx, sny, u_pad, seg_len - u_pad, -0.02, 0.06, z_mansard1_top + 0.35, z_penthouse_top - 0.38)
            n_mul = max(2, int((seg_len - 2.0 * u_pad) / 2.2))
            for k in range(n_mul + 1):
                um = u_pad + (seg_len - 2.0 * u_pad) * k / n_mul
                mesh.box_local('bronze', a[0], a[1], sdx, sdy, snx, sny, um - 0.04, um + 0.04, 0.0, 0.11, z_mansard1_top + 0.25, z_penthouse_top - 0.28)
            mesh.box_local('bronze', a[0], a[1], sdx, sdy, snx, sny, -0.20, seg_len + 0.20, -0.05, 0.32, z_penthouse_top - 0.24, z_penthouse_top + 0.08)

        pent_inner = pent_poly.buffer(-0.35, join_style=2)
        if not pent_inner.is_empty and pent_inner.area > 6.0:
            if pent_inner.geom_type != 'Polygon':
                pent_inner = max(pent_inner.geoms, key=lambda g: g.area)
            p_ring = pent_poly.difference(pent_inner)
            if not p_ring.is_empty:
                mesh.extrude_polygon_walls('lead', p_ring, z_penthouse_top, z_penthouse_top + 0.34)
                mesh.cap_polygon('lead', p_ring, z_penthouse_top + 0.34)
            mesh.cap_polygon('gravel', pent_inner, z_penthouse_top + 0.04)

            e0 = edges[0]
            ang = atan2(float(e0['dir'][1]), float(e0['dir'][0]))
            cx, cy = pent_inner.centroid.x, pent_inner.centroid.y
            if pent_inner.contains(sh.Point(cx, cy)):
                mesh.block('lead', cx, cy, z_penthouse_top + 0.04, 4.4, 2.4, 0.32, ang)
                mesh.block('skylight', cx, cy, z_penthouse_top + 0.36, 4.1, 2.1, 0.24, ang)
                mesh.block('bronze', cx, cy, z_penthouse_top + 0.60, 4.2, 0.14, 0.08, ang)
                mesh.block('bronze', cx, cy, z_penthouse_top + 0.60, 0.14, 2.2, 0.08, ang)

            px = cx - 4.8 * cos(ang) - 2.2 * sin(ang)
            py = cy - 4.8 * sin(ang) + 2.2 * cos(ang)
            if pent_inner.buffer(-1.2).contains(sh.Point(px, py)):
                mesh.block('steel', px, py, z_penthouse_top + 0.04, 3.8, 2.2, 0.68, ang, top='zinc')
                mesh.block('lead', px, py, z_penthouse_top + 0.72, 3.95, 2.35, 0.10, ang)
        else:
            mesh.cap_polygon('lead', pent_poly, z_penthouse_top)

    # 5. Architectural Stone & Lead Flue/Chimney Stacks near Party-Wall Spines
    safe_roof = mansard1_top_poly.buffer(-1.0, join_style=2)
    e0 = edges[0]
    ang_main = atan2(float(e0['dir'][1]), float(e0['dir'][0]))
    chimney_candidates = [
        (210.5, 90.0),
        (211.0, 106.5),
        (235.5, 97.5),
    ]
    for chx, chy in chimney_candidates:
        if not safe_roof.is_empty and safe_roof.contains(sh.Point(chx, chy)):
            mesh.chimney_stack(
                chx, chy, z_mansard1_top - 0.20,
                l=2.1, w=0.95, h=2.45, ang=ang_main,
                body_m='stone_warm', cap_m='trim', pot_m='lead', n_pots=3,
            )

    return mesh.to_payload()
