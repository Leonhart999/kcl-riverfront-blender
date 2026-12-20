"""Refined architectural model for Brettenham House (OSM 183993052).

Real building: Brettenham House, 2-19 Lancaster Place, Westminster, London WC2E.
Architect: W. E. Hunt (1930-1932), refurbished 2024-2026.
Style: Monumental 1930s Interwar Art Deco Portland stone commercial landmark
flanking Waterloo Bridge opposite Somerset House.

Key architectural features modeled in true 3D:
- Dark granite base plinth grounded below sloped street levels (Savoy Place at
  z=2.82m vs Waterloo Bridge / Lancaster Place rising to z=5.18m).
- Lower ground / ground-floor rusticated Portland stone base with dark bronze
  Crittall shopfronts, twin monumental Lancaster Place entrances with stepped
  Art Deco bronze canopies and carved Westminster coats of arms, triple-height
  Savoy Street entrance, and southern Duchy of Lancaster heraldic portal facing
  Victoria Embankment and Waterloo Bridge.
- Seven upper office storeys articulated by full-height projecting fluted
  Portland stone piers, deeply recessed dark bronze Crittall windows with
  mullions/transoms, decorative bronze spandrel panels with geometric Art Deco
  ribs, projecting stone sills, and stepped stone string courses & main cornice.
- Clean masonry party walls on the north boundary (zero protruding trim/windows).
- Stepped-back 8th/9th-floor penthouse pavilion with paved landscaped terraces,
  planter boxes, and bronze balustrades overlooking the Thames, topped by a
  second recessed Art Deco roof plant & lift-motor tier with lead/zinc louvers,
  skylight lanterns, and a subtle bronze crown flagpole.
"""
from __future__ import annotations

from math import atan2, hypot
import shapely as sh
from shapely.geometry import Polygon

from refined_buildings.common import ArchMesh


def _quad_local(
    mesh: ArchMesh,
    m: str,
    ox: float, oy: float,
    dx: float, dy: float,
    nx: float, ny: float,
    u0: float, u1: float,
    d: float,
    z0: float, z1: float,
) -> None:
    """Emit a single outward-oriented quad parallel to an edge at offset d."""
    if u1 <= u0 + 1e-5 or z1 <= z0 + 1e-5:
        return

    def P(u: float, z: float):
        return (ox + u * dx + d * nx, oy + u * dy + d * ny, z)

    cross = dx * ny - dy * nx
    if cross < 0:
        mesh.quad(m, P(u0, z0), P(u1, z0), P(u1, z1), P(u0, z1))
    else:
        mesh.quad(m, P(u1, z0), P(u0, z0), P(u0, z1), P(u1, z1))


def _largest_poly(geom):
    if geom.is_empty:
        return None
    if geom.geom_type == 'Polygon':
        return sh.orient_polygons(geom)
    if geom.geom_type == 'MultiPolygon':
        best = max(geom.geoms, key=lambda g: g.area)
        return sh.orient_polygons(best)
    return None


def _add_heraldic_crest(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    uc: float, z_bot: float, width: float = 1.15, height: float = 1.25,
    base_d: float = 0.24,
) -> None:
    """Sculpted Art Deco Portland stone coat-of-arms cartouche with gold heraldic relief."""
    hw = width * 0.5
    # Stepped stone backing tablet
    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny,
                   uc - hw, uc + hw, base_d - 0.04, base_d + 0.14, z_bot, z_bot + height)
    # Upper stepped crest crown
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny,
                   uc - hw * 0.72, uc + hw * 0.72, base_d, base_d + 0.18,
                   z_bot + height, z_bot + height + 0.22)
    # Central shield & gold emblem
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny,
                   uc - hw * 0.42, uc + hw * 0.42, base_d + 0.12, base_d + 0.20,
                   z_bot + height * 0.22, z_bot + height * 0.78)


def _add_entrance_portal(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    uc: float, width: float, z_ground: float, z_top: float,
    triple_height: bool = False,
) -> None:
    """Monumental 1930s Art Deco entrance portal with bronze canopy, recessed doors, and crest."""
    hw = width * 0.5
    z_floor = z_ground - 0.10
    z_canopy = min(z_top - 1.55, z_ground + (4.2 if not triple_height else 4.6))

    # Flanking stepped dark granite & Portland stone portal jambs
    jamb_w = 0.58
    mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny,
                   uc - hw - jamb_w, uc - hw, -0.02, 0.42, z_floor, z_ground + 2.4)
    mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny,
                   uc + hw, uc + hw + jamb_w, -0.02, 0.42, z_floor, z_ground + 2.4)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny,
                   uc - hw - jamb_w, uc - hw, -0.02, 0.40, z_ground + 2.4, z_top)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny,
                   uc + hw, uc + hw + jamb_w, -0.02, 0.40, z_ground + 2.4, z_top)

    # Outer stepped fluted stone cheek piers
    mesh.box_local('stone', ox, oy, dx, dy, nx, ny,
                   uc - hw - jamb_w - 0.28, uc - hw - jamb_w, -0.02, 0.30, z_floor, z_top + 0.35)
    mesh.box_local('stone', ox, oy, dx, dy, nx, ny,
                   uc + hw + jamb_w, uc + hw + jamb_w + 0.28, -0.02, 0.30, z_floor, z_top + 0.35)

    # Recessed dark bronze & clear glass entrance screen
    _quad_local(mesh, 'glass_clear', ox, oy, dx, dy, nx, ny,
                uc - hw + 0.06, uc + hw - 0.06, 0.04, z_floor + 0.10, z_top - 0.15)
    # Bronze door surround & vertical mullions
    mesh.box_local('bronze', ox, oy, dx, dy, nx, ny,
                   uc - hw, uc + hw, 0.03, 0.16, z_canopy - 0.16, z_canopy + 0.02)
    for frac in (-0.33, 0.0, 0.33):
        um = uc + frac * width
        mesh.box_local('bronze', ox, oy, dx, dy, nx, ny,
                       um - 0.045, um + 0.045, 0.04, 0.15, z_floor + 0.10, z_top - 0.15)
    # Decorative Art Deco bronze fanlight / transom bars above canopy
    if z_top - z_canopy > 1.2:
        zm = 0.5 * (z_canopy + z_top)
        mesh.box_local('bronze', ox, oy, dx, dy, nx, ny,
                       uc - hw, uc + hw, 0.04, 0.14, zm - 0.04, zm + 0.04)

    # Projecting stepped Art Deco bronze canopy / marquee
    mesh.box_local('bronze', ox, oy, dx, dy, nx, ny,
                   uc - hw - 0.35, uc + hw + 0.35, 0.0, 1.35, z_canopy, z_canopy + 0.26)
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny,
                   uc - hw - 0.30, uc + hw + 0.30, 1.28, 1.40, z_canopy + 0.06, z_canopy + 0.20)

    # Heavy stepped stone entablature lintel above portal
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny,
                   uc - hw - jamb_w - 0.12, uc + hw + jamb_w + 0.12, -0.02, 0.44, z_top - 0.28, z_top + 0.30)

    # Carved coat of arms above portal
    _add_heraldic_crest(mesh, ox, oy, dx, dy, nx, ny, uc, z_top + 0.32, width=1.18, height=1.22, base_d=0.28)


def _add_deco_window(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z0: float, z1: float,
    glass_m: str = 'pane',
    spandrel_z0: float | None = None,
    mullions: int = 2,
    transoms: int = 1,
    balcony: bool = False,
) -> None:
    """True 3D Art Deco recessed Crittall bronze window with projecting sill & spandrel."""
    w = u1 - u0
    h = z1 - z0
    if w < 0.6 or h < 0.8:
        return

    # 1. Recessed glass quad sitting at d=0.04 (behind projecting piers at d=0.28..0.34)
    _quad_local(mesh, glass_m, ox, oy, dx, dy, nx, ny, u0 + 0.04, u1 - 0.04, 0.04, z0 + 0.04, z1 - 0.04)

    # 2. Crittall dark bronze mullions & transoms (protruding in front of glass)
    for i in range(1, mullions + 1):
        um = u0 + w * i / (mullions + 1)
        mesh.box_local('bronze', ox, oy, dx, dy, nx, ny,
                       um - 0.028, um + 0.028, 0.04, 0.10, z0 + 0.04, z1 - 0.04)
    for j in range(1, transoms + 1):
        zm = z0 + h * j / (transoms + 1)
        mesh.box_local('bronze', ox, oy, dx, dy, nx, ny,
                       u0 + 0.04, u1 - 0.04, 0.04, 0.10, zm - 0.028, zm + 0.028)

    # 3. Projecting Portland stone sill
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny,
                   u0 - 0.04, u1 + 0.04, 0.0, 0.30, z0 - 0.14, z0 + 0.04)

    # 4. Recessed dark bronze Art Deco spandrel panel below sill
    if spandrel_z0 is not None and (z0 - 0.14) - spandrel_z0 > 0.25:
        mesh.box_local('bronze', ox, oy, dx, dy, nx, ny,
                       u0 + 0.02, u1 - 0.02, 0.02, 0.15, spandrel_z0, z0 - 0.14)

    # 5. Optional bronze Art Deco Juliet railing on 1st floor piano nobile
    if balcony:
        mesh.box_local('bronze', ox, oy, dx, dy, nx, ny,
                       u0 + 0.02, u1 - 0.02, 0.24, 0.31, z0 + 0.68, z0 + 0.76)
        for k in range(3):
            ub = u0 + w * (k + 1) / 4.0
            mesh.box_local('bronze', ox, oy, dx, dy, nx, ny,
                           ub - 0.02, ub + 0.02, 0.25, 0.30, z0 + 0.04, z0 + 0.72)


def _add_ground_shopfront(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z_plinth_top: float, z_head: float,
) -> None:
    """Ground / lower-ground Art Deco bronze-framed commercial window."""
    if u1 - u0 < 0.7 or z_head - z_plinth_top < 1.2:
        return
    _quad_local(mesh, 'glass_clear', ox, oy, dx, dy, nx, ny,
                u0 + 0.05, u1 - 0.05, 0.04, z_plinth_top + 0.05, z_head - 0.05)
    # Dark shopfront bronze transom & centre mullion
    um = 0.5 * (u0 + u1)
    zt = z_head - 0.75
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny,
                   um - 0.04, um + 0.04, 0.04, 0.13, z_plinth_top + 0.04, z_head - 0.04)
    if zt > z_plinth_top + 0.8:
        mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny,
                       u0 + 0.04, u1 - 0.04, 0.04, 0.14, zt - 0.045, zt + 0.045)
    # Stone sill & lintel
    mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny,
                   u0 - 0.04, u1 + 0.04, 0.0, 0.30, z_plinth_top - 0.16, z_plinth_top + 0.05)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny,
                   u0 - 0.04, u1 + 0.04, 0.0, 0.28, z_head - 0.04, z_head + 0.18)


def build_refined(spec: dict) -> list:
    mesh = ArchMesh(spec['label'])

    poly_data = spec['polygons'][0]
    ext_coords = poly_data['exterior']
    edges = poly_data['edges']
    foot_poly = sh.orient_polygons(Polygon(ext_coords))

    # Vertical datum levels calibrated to ground elevations & LiDAR (p50=43.43, p75=45.84, p95=47.66)
    z_base = spec['z_ground_min'] - 0.60   # 2.22m (deeply grounded on sloped London streets)
    z_lg_top = 6.20                        # Lower ground top / Lancaster Place plinth level
    z_gf_top = 11.20                       # Ground floor top
    z_belt_top = 12.10                     # 1st floor Art Deco belt course top

    # 7 upper office storeys (Floors 1..7)
    n_shaft_floors = 7
    floor_h = 4.15
    shaft_z = [z_belt_top + i * floor_h for i in range(n_shaft_floors + 1)]
    z_cornice = shaft_z[-1]                # 41.15m
    z_parapet = z_cornice + 1.20           # 42.35m (main Portland stone parapet)

    # Stepped-back 8th/9th floor penthouse pavilion + landscaped terraces
    z_attic_top = 45.25                    # Matches z_current_max (45.29) & lidar_p75 (45.84)
    z_attic_parapet = 45.75
    # Second recessed Art Deco roof plant / lift-motor penthouse
    z_plant_top = 46.55                    # Matches lidar_p75 (45.84) & lidar_p95 (47.66)

    # 1. Core masonry volume (Portland stone from z_base to z_parapet)
    mesh.extrude_polygon_walls('stone', foot_poly, z_base, z_parapet)
    mesh.cap_polygon('paving', foot_poly, z_cornice + 0.15)

    # Perimeter parapet wall on roof deck
    parapet_in = _largest_poly(foot_poly.buffer(-0.48, join_style=2))
    if parapet_in is not None:
        parapet_ring = foot_poly.difference(parapet_in)
        if not parapet_ring.is_empty:
            mesh.extrude_polygon_walls('trim', parapet_ring, z_cornice + 0.15, z_parapet)
            mesh.cap_polygon('trim', parapet_ring, z_parapet)

    # 2. Facade articulation along every non-party edge
    for ei, edge in enumerate(edges):
        if edge['is_party_wall']:
            # Keep party walls clean Portland stone masonry with zero protrusions or windows
            continue

        ox, oy = edge['p0']
        dx, dy = edge['dir']
        nx, ny = edge['normal']
        length = float(edge['length'])
        zg0 = float(edge['z_ground_0'])
        zg1 = float(edge['z_ground_1'])
        street = edge.get('nearest_street', '')

        # Dark granite plinth following local ground slope
        z_plinth_hi = max(zg0, zg1) + 0.95
        mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny,
                       -0.06, length + 0.06, -0.02, 0.24, z_base, z_plinth_hi)

        # Horizontal Art Deco Portland stone belt courses & main stepped cornice
        # 1st floor entablature band
        mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, length, z_gf_top,
                          m='trim', height=0.88, proj=0.36, steps=2, dentils=False)
        # Mid-height 5th-floor string course (between floors 4 and 5)
        mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, length, shaft_z[4] - 0.22,
                          m='trim', height=0.34, proj=0.28, steps=2, dentils=False)
        # Monumental stepped Art Deco main cornice at top of 7th floor
        mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, length, z_cornice - 0.10,
                          m='trim', height=0.72, proj=0.52, steps=3, dentils=False)
        # Top parapet coping stone
        mesh.box_local('trim', ox, oy, dx, dy, nx, ny,
                       -0.12, length + 0.12, -0.02, 0.36, z_parapet - 0.22, z_parapet + 0.08)

        # Short jog edges: clean rusticated stone wrap + corner pier only
        if length < 3.2:
            mesh.box_local('stone', ox, oy, dx, dy, nx, ny,
                           0.0, length, -0.02, 0.22, z_plinth_hi, z_gf_top)
            continue

        # Determine bay rhythm (classic 1930s Art Deco ~3.7-4.0m bay pitch)
        corner_margin = min(1.55, length * 0.12)
        usable = length - 2.0 * corner_margin
        n_bays = max(1, int(round(usable / 3.85)))
        bay_w = usable / n_bays

        # Corner monumental Art Deco piers (full height)
        for uc_end in (corner_margin * 0.5, length - corner_margin * 0.5):
            pw = max(0.75, corner_margin * 0.92)
            mesh.box_local('stone', ox, oy, dx, dy, nx, ny,
                           uc_end - pw * 0.5, uc_end + pw * 0.5, -0.02, 0.30, z_plinth_hi, z_parapet)
            # Fluted Art Deco vertical fin on corner pier
            mesh.box_local('trim', ox, oy, dx, dy, nx, ny,
                           uc_end - pw * 0.22, uc_end + pw * 0.22, 0.28, 0.38, z_belt_top, z_cornice - 0.10)

        # Identify entrance bays on key facades
        entrance_bays: dict[int, bool] = {}  # bay_idx -> triple_height
        if ei == 11 and n_bays >= 12:
            # Lancaster Place: twin monumental entrances with Westminster crests
            entrance_bays[n_bays // 3] = False
            entrance_bays[(2 * n_bays) // 3] = False
        elif ei == 7 and n_bays >= 3:
            # Victoria Embankment (South): central Duchy of Lancaster portal
            entrance_bays[n_bays // 2] = True
        elif ei == 2 and n_bays >= 6:
            # Savoy Street / Place (West): triple-height VIP/amenity entrance
            entrance_bays[n_bays // 2] = True

        # Intermediate full-height projecting Portland stone piers between bays
        for i in range(n_bays + 1):
            up = corner_margin + i * bay_w
            is_accent = (i % 3 == 0) or (ei == 7)
            pier_w = 0.86 if is_accent else 0.72
            pier_d = 0.32 if is_accent else 0.26

            # Lower rusticated base pier
            mesh.box_local('stone', ox, oy, dx, dy, nx, ny,
                           up - pier_w * 0.54, up + pier_w * 0.54, -0.02, pier_d + 0.04, z_plinth_hi, z_gf_top)
            # Upper continuous vertical Art Deco pier
            mesh.box_local('stone', ox, oy, dx, dy, nx, ny,
                           up - pier_w * 0.5, up + pier_w * 0.5, -0.02, pier_d, z_belt_top, z_cornice)
            # Stepped Art Deco vertical fin & capital block on accentuated piers
            if is_accent:
                mesh.box_local('trim', ox, oy, dx, dy, nx, ny,
                               up - pier_w * 0.20, up + pier_w * 0.20, pier_d - 0.02, pier_d + 0.08,
                               z_belt_top + 0.30, z_cornice - 0.20)
                # Stepped Art Deco parapet finial block above main cornice
                mesh.box_local('trim', ox, oy, dx, dy, nx, ny,
                               up - pier_w * 0.42, up + pier_w * 0.42, -0.02, 0.42,
                               z_parapet, z_parapet + 0.42)

        # Populate each bay: ground/lower-ground + 7 upper office storeys
        for bi in range(n_bays):
            u_left = corner_margin + bi * bay_w
            u_right = u_left + bay_w
            uc = 0.5 * (u_left + u_right)
            win_u0 = u_left + 0.44
            win_u1 = u_right - 0.44

            # Local ground elevation at bay centre
            t_mid = uc / max(length, 1e-5)
            z_g_local = zg0 + (zg1 - zg0) * t_mid

            # Ground / Lower Ground articulation
            if bi in entrance_bays:
                _add_entrance_portal(
                    mesh, ox, oy, dx, dy, nx, ny,
                    uc=uc,
                    width=min(bay_w - 0.80, 3.0),
                    z_ground=z_g_local,
                    z_top=z_gf_top,
                    triple_height=entrance_bays[bi],
                )
            else:
                # If ground is low (Savoy Place / Embankment z=2.82), expose both Lower Ground & Ground windows
                if z_g_local < 3.6:
                    _add_ground_shopfront(mesh, ox, oy, dx, dy, nx, ny,
                                          win_u0, win_u1, z_g_local + 0.65, z_lg_top - 0.35)
                    # Rusticated stone transom band between Lower Ground & Ground
                    mesh.box_local('trim', ox, oy, dx, dy, nx, ny,
                                   u_left, u_right, -0.02, 0.28, z_lg_top - 0.35, z_lg_top + 0.25)
                    _add_ground_shopfront(mesh, ox, oy, dx, dy, nx, ny,
                                          win_u0, win_u1, z_lg_top + 0.40, z_gf_top - 0.40)
                else:
                    # Lancaster Place / Waterloo Bridge elevated frontage: single tall monumental ground floor
                    _add_ground_shopfront(mesh, ox, oy, dx, dy, nx, ny,
                                          win_u0, win_u1, z_g_local + 0.85, z_gf_top - 0.40)

            # 7 upper office storeys (Floors 1..7)
            for fi in range(n_shaft_floors):
                z_fl0 = shaft_z[fi]
                z_fl1 = shaft_z[fi + 1]
                w_z0 = z_fl0 + 0.92
                w_z1 = z_fl1 - 0.38
                if fi == 0:
                    # Taller piano nobile windows on 1st floor
                    w_z0 = z_fl0 + 0.65
                    w_z1 = z_fl1 - 0.32

                # Deterministic subtle warm interior office lighting variation (~18%)
                is_warm = ((ei * 31 + bi * 17 + fi * 13) % 11) in (0, 5)
                glass_m = 'window_warm' if is_warm else 'pane'

                _add_deco_window(
                    mesh, ox, oy, dx, dy, nx, ny,
                    u0=win_u0, u1=win_u1, z0=w_z0, z1=w_z1,
                    glass_m=glass_m,
                    spandrel_z0=(z_fl0 + 0.05) if fi > 0 else None,
                    mullions=2 if (win_u1 - win_u0) > 2.2 else 1,
                    transoms=1,
                    balcony=(fi == 0),
                )

        # Central stepped Art Deco parapet crown on Lancaster Place & South Embankment fronts
        if ei in (7, 11) and length > 14.0:
            uc_mid = 0.5 * length
            cw = min(11.0, length * 0.42)
            mesh.box_local('trim', ox, oy, dx, dy, nx, ny,
                           uc_mid - cw * 0.5, uc_mid + cw * 0.5, -0.02, 0.40,
                           z_parapet, z_parapet + 0.72)
            mesh.box_local('trim', ox, oy, dx, dy, nx, ny,
                           uc_mid - cw * 0.28, uc_mid + cw * 0.28, -0.02, 0.44,
                           z_parapet + 0.72, z_parapet + 1.25)

    # 3. Stepped-back 8th/9th-floor penthouse pavilion & landscaped terraces
    attic_poly = _largest_poly(foot_poly.buffer(-2.55, join_style=2))
    if attic_poly is not None and attic_poly.area > 60.0:
        mesh.extrude_polygon_walls('stone', attic_poly, z_cornice + 0.15, z_attic_top)
        mesh.cap_polygon('gravel', attic_poly, z_attic_top)

        # Attic parapet coping
        attic_in = _largest_poly(attic_poly.buffer(-0.42, join_style=2))
        if attic_in is not None:
            a_ring = attic_poly.difference(attic_in)
            if not a_ring.is_empty:
                mesh.extrude_polygon_walls('trim', a_ring, z_attic_top, z_attic_parapet)
                mesh.cap_polygon('trim', a_ring, z_attic_parapet)

        # Attic windows, bronze terrace balustrades & landscaped planter boxes
        a_pts = list(attic_poly.exterior.coords)
        for p0, p1 in zip(a_pts, a_pts[1:]):
            elen = hypot(p1[0] - p0[0], p1[1] - p0[1])
            if elen < 3.0:
                continue
            edx = (p1[0] - p0[0]) / elen
            edy = (p1[1] - p0[1]) / elen
            enx, eny = edy, -edx
            # Skip north party-wall side (normal pointing +Y)
            if eny > 0.85:
                continue

            # Attic cornice band
            mesh.box_local('trim', p0[0], p0[1], edx, edy, enx, eny,
                           -0.08, elen + 0.08, -0.02, 0.28, z_attic_top - 0.15, z_attic_top + 0.18)

            n_abays = max(1, int(round((elen - 1.6) / 3.8)))
            abw = (elen - 1.6) / n_abays
            for ai in range(n_abays):
                au0 = 0.8 + ai * abw + 0.35
                au1 = 0.8 + (ai + 1) * abw - 0.35
                _add_deco_window(
                    mesh, p0[0], p0[1], edx, edy, enx, eny,
                    u0=au0, u1=au1, z0=z_cornice + 0.75, z1=z_attic_top - 0.45,
                    glass_m='pane', spandrel_z0=None, mullions=1, transoms=1, balcony=False,
                )
                # Landscaped terrace planter box & greenery on wider terrace edges
                if ai % 2 == 0 and elen > 10.0:
                    puc = 0.5 * (au0 + au1)
                    mesh.box_local('stone_warm', p0[0], p0[1], edx, edy, enx, eny,
                                   puc - 0.95, puc + 0.95, 0.95, 1.65, z_cornice + 0.15, z_cornice + 0.78)
                    mesh.box_local('leaf1' if ai % 4 == 0 else 'leaf2',
                                   p0[0], p0[1], edx, edy, enx, eny,
                                   puc - 0.82, puc + 0.82, 1.05, 1.55, z_cornice + 0.75, z_cornice + 1.38)

            # Bronze terrace guardrail along outer edge of terrace
            mesh.box_local('bronze', p0[0], p0[1], edx, edy, enx, eny,
                           0.4, elen - 0.4, 1.92, 1.98, z_parapet + 0.02, z_parapet + 0.10)

    # 4. Second stepped-back tier: recessed Art Deco roof plant & lift-motor penthouse
    plant_poly = _largest_poly(foot_poly.buffer(-4.85, join_style=2))
    if plant_poly is not None and plant_poly.area > 30.0:
        mesh.extrude_polygon_walls('stone', plant_poly, z_attic_top, z_plant_top)
        mesh.cap_polygon('lead', plant_poly, z_plant_top)

        # Stepped lead/zinc capping & louver strips around roof plant tier
        p_pts = list(plant_poly.exterior.coords)
        for p0, p1 in zip(p_pts, p_pts[1:]):
            elen = hypot(p1[0] - p0[0], p1[1] - p0[1])
            if elen < 3.0:
                continue
            edx = (p1[0] - p0[0]) / elen
            edy = (p1[1] - p0[1]) / elen
            enx, eny = edy, -edx
            mesh.box_local('trim', p0[0], p0[1], edx, edy, enx, eny,
                           -0.06, elen + 0.06, -0.02, 0.22, z_plant_top - 0.18, z_plant_top + 0.12)
            # Recessed dark zinc mechanical louvers
            mesh.box_local('zinc', p0[0], p0[1], edx, edy, enx, eny,
                           1.0, elen - 1.0, -0.01, 0.08, z_attic_top + 0.45, z_plant_top - 0.40)

        # Roof skylights & mechanical penthouse lanterns along central spine
        minx, miny, maxx, maxy = plant_poly.bounds
        cx = 0.5 * (minx + maxx)
        # Align spine angle with long Lancaster Place axis (~93.7 deg)
        spine_ang = atan2(96.48, -6.206)
        for frac in (0.22, 0.50, 0.78):
            sy = miny + (maxy - miny) * frac
            sx = cx + (sy - 0.5 * (miny + maxy)) * (-0.064)
            pt = sh.Point(sx, sy)
            if plant_poly.buffer(-1.2).contains(pt):
                # Raised skylight lantern curb + glazed top
                mesh.block('lead', sx, sy, z_plant_top, 6.2, 2.8, 0.32, ang=spine_ang)
                mesh.block('skylight', sx, sy, z_plant_top + 0.32, 5.6, 2.2, 0.24, ang=spine_ang)

        # Subtle Art Deco bronze finial on southern riverfront crown
        south_y = miny + 2.2
        south_x = cx + (south_y - 0.5 * (miny + maxy)) * (-0.064)
        if plant_poly.contains(sh.Point(south_x, south_y)):
            mesh.cylinder('trim', south_x, south_y, z_plant_top, 0.28, 0.18, 0.30, n=8)
            mesh.cylinder('bronze', south_x, south_y, z_plant_top + 0.30, 0.055, 0.025, 0.55, n=8)

    return mesh.to_payload()
