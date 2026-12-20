"""High-detail architectural geometry for Duchy House (133 Strand / 2-4 Lancaster Place).

OSM ID: 148523755
Location: South-east corner of Strand and Lancaster Place (Waterloo Bridge approach),
immediately north of Somerset House New Wing, London WC2R 1HG.

Real-world architectural profile:
- Former Refuge Assurance Company London office (late-Victorian palazzo-style commercial
  corner building, now The Courtauld Institute of Art's Duchy House with Caffe Nero
  ground-floor retail on Lancaster Place).
- Red brick / terracotta upper facade ('red facade and white trim', palazzo style with
  engaged classical pillars, stone dressings, and a projecting upper-storey balcony)
  contrasting with the pale Portland stone of neighbouring Somerset House.
- Four main storeys (tall ground-floor shopfronts + Duchy House portal on Lancaster Place
  with carved beehive plaque detail, plus three classical upper storeys) topped by a
  stepped dentil main cornice, stone balustrade parapet, slate mansard attic storey with
  lead dormers, a domed corner pavilion over the curved Strand/Lancaster Place corner,
  central glazed roof lantern, and Victorian brick chimney stacks with terracotta pots.
- Clean unadorned London stock brick east party walls; stepped rear courtyard elevation
  accommodating the steep ground drop toward Somerset House / Savoy level.
"""
from __future__ import annotations

from math import atan2, cos, hypot, pi, sin
import shapely.geometry as sg
import shapely as sh

from refined_buildings.common import ArchMesh


def _emit_edge_wall_quad(
    mesh: ArchMesh,
    m: str,
    ox: float, oy: float,
    dx: float, dy: float,
    u0: float, u1: float,
    z0: float, z1: float,
) -> None:
    """Emit an outward-facing vertical wall quad at d=0 along a CCW polygon edge."""
    if u1 <= u0 + 1e-4 or z1 <= z0 + 1e-4:
        return
    p0 = (ox + u0 * dx, oy + u0 * dy, z0)
    p1 = (ox + u1 * dx, oy + u1 * dy, z0)
    p2 = (ox + u1 * dx, oy + u1 * dy, z1)
    p3 = (ox + u0 * dx, oy + u0 * dy, z1)
    mesh.quad(m, p0, p1, p2, p3)


def _emit_fenestrated_storey(
    mesh: ArchMesh,
    wall_m: str,
    ox: float, oy: float,
    dx: float, dy: float,
    nx: float, ny: float,
    length: float,
    z_bot: float, z_top: float,
    bays: list[tuple[float, float]],
    win_z0: float, win_z1: float,
    win_kwargs: dict,
) -> None:
    """Build a wall band with real physical openings for recessed 3D windows."""
    # Lower spandrel band
    _emit_edge_wall_quad(mesh, wall_m, ox, oy, dx, dy, 0.0, length, z_bot, win_z0)
    # Upper spandrel / head band
    _emit_edge_wall_quad(mesh, wall_m, ox, oy, dx, dy, 0.0, length, win_z1, z_top)

    # Vertical wall piers between window openings + recessed windows inside openings
    u_cursor = 0.0
    for u0, u1 in bays:
        u0 = max(0.05, u0)
        u1 = min(length - 0.05, u1)
        if u0 > u_cursor + 1e-3:
            _emit_edge_wall_quad(mesh, wall_m, ox, oy, dx, dy, u_cursor, u0, win_z0, win_z1)
        if u1 - u0 >= 0.40:
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny,
                u0, u1, win_z0, win_z1,
                **win_kwargs,
            )
        u_cursor = max(u_cursor, u1)

    if length > u_cursor + 1e-3:
        _emit_edge_wall_quad(mesh, wall_m, ox, oy, dx, dy, u_cursor, length, win_z0, win_z1)


def _compute_bays(length: float, margin: float, target_pitch: float, win_ratio: float = 0.54) -> list[tuple[float, float]]:
    """Compute evenly spaced window (u0, u1) intervals along an edge."""
    usable = length - 2.0 * margin
    if usable < 0.75:
        return []
    n = max(1, int(round(usable / target_pitch)))
    step = usable / n
    win_w = min(step * win_ratio, 1.55)
    win_w = max(win_w, min(0.75, step * 0.72))
    bays = []
    for i in range(n):
        uc = margin + (i + 0.5) * step
        bays.append((uc - 0.5 * win_w, uc + 0.5 * win_w))
    return bays


def _build_shopfront_bay(
    mesh: ArchMesh,
    ox: float, oy: float,
    dx: float, dy: float,
    nx: float, ny: float,
    u0: float, u1: float,
    z_pave: float, z_fascia_bot: float, z_gf_top: float,
    is_portal: bool = False,
) -> None:
    """Build a 3D recessed Victorian commercial shopfront or Duchy House entrance portal."""
    w = u1 - u0
    if w < 0.85:
        return

    recess = 0.28
    # Dark granite stallriser under shopfront (or stone threshold step for portal)
    z_stall = z_pave + (0.18 if is_portal else 0.78)
    mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, u0, u1, -recess, 0.04, z_pave - 0.4, z_stall)

    if is_portal:
        # Grand Duchy House / Refuge Assurance classical entrance portal on Lancaster Place
        # Recessed dark timber double doors + glazed fanlight + carved stone architrave & beehive plaque
        z_door_top = z_pave + 2.85
        z_fan_top = z_fascia_bot - 0.15
        # Deep stone reveal surround
        mesh.box_local('stone', ox, oy, dx, dy, nx, ny, u0, u0 + 0.18, -recess - 0.10, 0.08, z_stall, z_fascia_bot)
        mesh.box_local('stone', ox, oy, dx, dy, nx, ny, u1 - 0.18, u1, -recess - 0.10, 0.08, z_stall, z_fascia_bot)
        # Recessed timber double doors
        mesh.box_local('timber_dark', ox, oy, dx, dy, nx, ny, u0 + 0.16, u1 - 0.16, -recess - 0.06, -recess + 0.02, z_stall, z_door_top)
        # Central door meeting stile & brass kickplate/handles
        um = 0.5 * (u0 + u1)
        mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, um - 0.03, um + 0.03, -recess + 0.01, -recess + 0.05, z_stall, z_door_top)
        mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, u0 + 0.22, u1 - 0.22, -recess + 0.01, -recess + 0.04, z_stall, z_stall + 0.22)
        # Transom bar & glazed fanlight above door
        mesh.box_local('stone', ox, oy, dx, dy, nx, ny, u0 + 0.12, u1 - 0.12, -recess, 0.06, z_door_top, z_door_top + 0.16)
        mesh.box_local('window_warm', ox, oy, dx, dy, nx, ny, u0 + 0.18, u1 - 0.18, -recess - 0.02, -recess + 0.03, z_door_top + 0.16, z_fan_top)
        mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, um - 0.025, um + 0.025, -recess + 0.02, -recess + 0.06, z_door_top + 0.16, z_fan_top)
        # Classical pedimented stone entablature & carved beehive cartouche plaque above portal
        mesh.box_local('stone', ox, oy, dx, dy, nx, ny, u0 - 0.14, u1 + 0.14, -0.02, 0.24, z_fascia_bot, z_fascia_bot + 0.28)
        mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, um - 0.42, um + 0.42, 0.0, 0.18, z_fascia_bot + 0.28, z_gf_top - 0.12)
        # Sculpted beehive relief boss (gold/warm stone emblem)
        mesh.box_local('gold', ox, oy, dx, dy, nx, ny, um - 0.16, um + 0.16, 0.16, 0.23, z_fascia_bot + 0.38, z_gf_top - 0.22)
        mesh.box_local('stone', ox, oy, dx, dy, nx, ny, u0 - 0.18, u1 + 0.18, -0.02, 0.28, z_gf_top - 0.12, z_gf_top)
    else:
        # Victorian dark-framed shopfront (Caffe Nero / Strand retail)
        # Outer dark timber/bronze shopfront frame
        ft = 0.09
        mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u0, u0 + ft, -recess, 0.05, z_stall, z_fascia_bot)
        mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u1 - ft, u1, -recess, 0.05, z_stall, z_fascia_bot)
        mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u0, u1, -recess, 0.05, z_stall, z_stall + ft)
        mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u0, u1, -recess, 0.05, z_fascia_bot - ft, z_fascia_bot)
        # Recessed shop glazing (warm interior glow on ground floor)
        mesh.box_local('glass_clear', ox, oy, dx, dy, nx, ny, u0 + ft, u1 - ft, -recess + 0.02, -recess + 0.06, z_stall + ft, z_fascia_bot - ft)
        # Glazing transom & bronze mullions
        z_trans = z_fascia_bot - 0.65
        mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u0 + ft, u1 - ft, -recess + 0.04, -recess + 0.10, z_trans - 0.04, z_trans + 0.04)
        n_mull = max(1, int(w / 1.15))
        for k in range(1, n_mull):
            um = u0 + w * k / n_mull
            mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, um - 0.028, um + 0.028, -recess + 0.04, -recess + 0.10, z_stall + ft, z_fascia_bot - ft)
        # Sign fascia board + projecting cornice hood
        mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u0 - 0.04, u1 + 0.04, -0.02, 0.12, z_fascia_bot, z_gf_top - 0.18)
        mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, u0 + 0.18, u1 - 0.18, 0.10, 0.14, z_fascia_bot + 0.22, z_gf_top - 0.34)
        mesh.box_local('stone', ox, oy, dx, dy, nx, ny, u0 - 0.08, u1 + 0.08, -0.02, 0.22, z_gf_top - 0.18, z_gf_top)


def _build_balcony_segment(
    mesh: ArchMesh,
    ox: float, oy: float,
    dx: float, dy: float,
    nx: float, ny: float,
    u0: float, u1: float,
    z_deck: float,
    proj: float = 0.62,
) -> None:
    """Build Duchy House's signature high-level projecting classical stone balcony with iron railings."""
    if u1 - u0 < 0.6:
        return
    # Molded stone balcony slab supported by brackets/corbels
    mesh.box_local('stone', ox, oy, dx, dy, nx, ny, u0, u1, -0.02, proj, z_deck - 0.20, z_deck)
    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u0 + 0.04, u1 - 0.04, -0.02, proj * 0.72, z_deck - 0.34, z_deck - 0.20)
    # Corbel brackets under balcony slab
    n_corb = max(2, int((u1 - u0) / 1.45) + 1)
    for k in range(n_corb):
        uc = u0 + 0.18 + (u1 - u0 - 0.36) * k / max(1, n_corb - 1)
        mesh.box_local('stone', ox, oy, dx, dy, nx, ny, uc - 0.09, uc + 0.09, 0.0, proj * 0.85, z_deck - 0.56, z_deck - 0.20)
    # Stone corner pedestals + ornamental dark iron balustrade
    mesh.box_local('stone', ox, oy, dx, dy, nx, ny, u0, u0 + 0.28, proj - 0.24, proj, z_deck, z_deck + 0.98)
    mesh.box_local('stone', ox, oy, dx, dy, nx, ny, u1 - 0.28, u1, proj - 0.24, proj, z_deck, z_deck + 0.98)
    # Top & bottom iron rails
    mesh.box_local('iron', ox, oy, dx, dy, nx, ny, u0 + 0.24, u1 - 0.24, proj - 0.10, proj - 0.03, z_deck + 0.90, z_deck + 0.96)
    mesh.box_local('iron', ox, oy, dx, dy, nx, ny, u0 + 0.24, u1 - 0.24, proj - 0.10, proj - 0.03, z_deck + 0.06, z_deck + 0.11)
    # Baluster bars
    span = (u1 - u0) - 0.56
    if span > 0.25:
        nb = max(3, int(span / 0.24))
        for k in range(nb + 1):
            ub = (u0 + 0.28) + span * k / nb
            mesh.box_local('iron', ox, oy, dx, dy, nx, ny, ub - 0.016, ub + 0.016, proj - 0.09, proj - 0.04, z_deck + 0.10, z_deck + 0.92)


def build_refined(spec: dict) -> list:
    """Build high-detail 3D mesh payload for Duchy House (OSM 148523755)."""
    mesh = ArchMesh(spec['label'])

    poly_data = spec['polygons'][0]
    ext_pts = poly_data['exterior']
    edges = poly_data['edges']
    poly = sh.orient_polygons(sg.Polygon(ext_pts))

    # Grounding and vertical datum aligned to Strand/Lancaster Place pavement & LiDAR heights
    # spec: z_ground_min=6.16, z_ground_max=12.01, lidar_p50=31.33, lidar_p75=33.02, lidar_p95=34.34
    z_base = spec['z_ground_min'] - 0.60   # 5.56m — solidly grounded below lowest rear courtyard
    z_pave = 11.88                         # Main street datum along Strand & Lancaster Place
    z_gf_top = 16.65                       # Tall ground-floor commercial + mezzanine fascia (4.77m)
    z_f1_top = 20.80                       # 1st floor piano nobile (4.15m)
    z_f2_top = 24.65                       # 2nd floor classical storey (3.85m)
    z_f3_top = 28.40                       # 3rd floor upper palazzo storey with high balcony (3.75m)
    z_eave = 29.05                         # Main entablature / cornice top
    z_parapet = 29.85                      # Balustrade parapet coping
    z_mansard_top = 32.85                  # Mansard attic top (matches lidar_p75=33.02)

    # Classify edges by real-world architectural role:
    # - Party walls: edge['is_party_wall'] == True (East walls: edges 5, 6, 7)
    # - Curved NW corner: short facets (length < 3.0m) facing N/W at Strand-Lancaster Place junction (edges 10-13)
    # - Primary street facades: West Lancaster Place (edges 0, 1) and North Strand (edges 8, 9)
    # - Rear courtyard / lightwell facades: South / inner recess facing Somerset House (edges 2, 3, 4)
    street_front_indices: set[int] = set()
    corner_indices: set[int] = set()
    rear_indices: set[int] = set()
    party_indices: set[int] = set()

    for idx, e in enumerate(edges):
        if e['is_party_wall']:
            party_indices.add(idx)
            continue
        nx, ny = e['normal']
        length = e['length']
        # Curved NW corner facets have nx < -0.25 and ny > 0.30 and short length
        if nx < -0.25 and ny > 0.30 and length < 3.2:
            corner_indices.add(idx)
        # Main street facades: West (Lancaster Place, nx < -0.7) or North (Strand, ny > 0.7)
        elif nx < -0.70 or ny > 0.70:
            street_front_indices.add(idx)
        else:
            rear_indices.add(idx)

    # -------------------------------------------------------------------------
    # 1. SOLID GROUNDED PLINTH & STRUCTURAL LOWER BASE (z_base .. z_pave)
    # -------------------------------------------------------------------------
    for idx, e in enumerate(edges):
        ox, oy = e['p0']
        dx, dy = e['dir']
        nx, ny = e['normal']
        length = e['length']
        zg0 = e['z_ground_0']
        zg1 = e['z_ground_1']
        zg_min_e = min(zg0, zg1)

        if idx in party_indices:
            # Clean London stock brick party wall full height from z_base to z_eave
            _emit_edge_wall_quad(mesh, 'stock', ox, oy, dx, dy, 0.0, length, z_base, z_eave)
            continue

        if idx in street_front_indices or idx in corner_indices:
            # Dark granite plinth grounded down to z_base, rising slightly above street slope
            _emit_edge_wall_quad(mesh, 'granite_dark', ox, oy, dx, dy, 0.0, length, z_base, z_pave)
            mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, 0.0, length, -0.02, 0.08, z_pave - 0.50, z_pave + 0.12)
        else:
            # Rear courtyard / lightwell edges where ground drops steeply (11.77m -> 6.16m)
            # Solid dark granite footing + lower-ground stock brick basement wall
            _emit_edge_wall_quad(mesh, 'granite_dark', ox, oy, dx, dy, 0.0, length, z_base, zg_min_e + 0.45)
            # Lower-ground rear storey (from zg_min_e + 0.45 to z_pave)
            if length >= 5.0 and zg_min_e < z_pave - 2.4:
                # Exposed lower-ground rear bays (only on the low-ground half of edge 2, or full edge 4)
                lg_bays = []
                if zg0 > zg1 + 2.0:
                    # Sloped edge 2: only put lower-ground windows on the low-ground eastern portion
                    u_start = length * 0.58
                    lg_bays = _compute_bays(length - u_start, 0.65, 2.35, 0.50)
                    lg_bays = [(u0 + u_start, u1 + u_start) for u0, u1 in lg_bays]
                else:
                    lg_bays = _compute_bays(length, 0.85, 2.45, 0.50)
                _emit_fenestrated_storey(
                    mesh, 'stock', ox, oy, dx, dy, nx, ny, length,
                    zg_min_e + 0.45, z_pave,
                    lg_bays, max(zg_min_e + 1.0, z_pave - 3.0), z_pave - 0.75,
                    dict(
                        reveal_m='stone_dark', frame_m='ivory', glass_m='pane',
                        sill_m='stone', lintel_m='stone', recess=0.18,
                        mullions=1, transoms=1, sill_proj=0.10, lintel_h=0.18, lintel_proj=0.05,
                    ),
                )
            else:
                _emit_edge_wall_quad(mesh, 'stock', ox, oy, dx, dy, 0.0, length, zg_min_e + 0.45, z_pave)

    # -------------------------------------------------------------------------
    # 2. GROUND FLOOR (z_pave .. z_gf_top) — Rusticated Stone Piers, Shopfronts, Portal
    # -------------------------------------------------------------------------
    for idx, e in enumerate(edges):
        if idx in party_indices:
            continue
        ox, oy = e['p0']
        dx, dy = e['dir']
        nx, ny = e['normal']
        length = e['length']
        z_fascia_bot = z_gf_top - 0.88

        if idx in street_front_indices:
            # Compute shopfront / portal bays separated by rusticated Portland stone piers
            margin = 0.68
            if length > 10.0:
                n_bays = 4 if length > 13.0 else 3
            else:
                n_bays = max(1, int(round((length - 2 * margin) / 3.2)))
            pier_w = 0.72
            usable = length - 2 * margin - (n_bays - 1) * pier_w
            bay_w = usable / n_bays if n_bays > 0 else 0.0

            # Backing masonry behind piers & above fascia
            _emit_edge_wall_quad(mesh, 'stone', ox, oy, dx, dy, 0.0, length, z_fascia_bot, z_gf_top)
            u_cur = 0.0
            for b in range(n_bays):
                u0 = margin + b * (bay_w + pier_w)
                u1 = u0 + bay_w
                # Rusticated stone pier to the left of bay
                _emit_edge_wall_quad(mesh, 'stone', ox, oy, dx, dy, u_cur, u0, z_pave, z_fascia_bot)
                # Projecting rusticated stone pier relief blocks
                pc = 0.5 * (u_cur + u0)
                pw = max(0.35, (u0 - u_cur) - 0.08)
                mesh.pilaster(ox, oy, dx, dy, nx, ny, pc, z_pave, z_gf_top, width=pw, proj=0.14, m='stone', base_h=0.65, cap_h=0.38)
                # Horizontal rustication grooves/bands on pier
                for rz in (z_pave + 1.25, z_pave + 2.05, z_pave + 2.85, z_pave + 3.60):
                    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, pc - pw * 0.52, pc + pw * 0.52, 0.04, 0.17, rz, rz + 0.14)

                # On Edge 1 (Lancaster Place, length 14.24m), make the southernmost bay (b == n_bays - 1)
                # the grand Duchy House / Refuge Assurance entrance portal with carved beehive plaque!
                is_portal = (idx == 1 and b == n_bays - 1)
                _build_shopfront_bay(mesh, ox, oy, dx, dy, nx, ny, u0, u1, z_pave, z_fascia_bot, z_gf_top, is_portal=is_portal)
                u_cur = u1

            # Final right-hand stone pier
            _emit_edge_wall_quad(mesh, 'stone', ox, oy, dx, dy, u_cur, length, z_pave, z_fascia_bot)
            pc = 0.5 * (u_cur + length)
            pw = max(0.35, (length - u_cur) - 0.08)
            mesh.pilaster(ox, oy, dx, dy, nx, ny, pc, z_pave, z_gf_top, width=pw, proj=0.14, m='stone', base_h=0.65, cap_h=0.38)

            # Ground-floor entablature / string course separating stone base from red brick upper palazzo
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, length, z_gf_top - 0.10, m='stone', height=0.36, proj=0.28, steps=2)

        elif idx in corner_indices:
            # Curved NW corner ground floor: glazed corner shopfront (Caffe Nero corner) + stone piers
            _emit_edge_wall_quad(mesh, 'stone', ox, oy, dx, dy, 0.0, length, z_fascia_bot, z_gf_top)
            if length >= 1.35:
                u0, u1 = 0.24, length - 0.24
                _emit_edge_wall_quad(mesh, 'stone', ox, oy, dx, dy, 0.0, u0, z_pave, z_fascia_bot)
                _emit_edge_wall_quad(mesh, 'stone', ox, oy, dx, dy, u1, length, z_pave, z_fascia_bot)
                _build_shopfront_bay(mesh, ox, oy, dx, dy, nx, ny, u0, u1, z_pave, z_fascia_bot, z_gf_top, is_portal=False)
                # Corner facet framing pilaster
                mesh.pilaster(ox, oy, dx, dy, nx, ny, 0.10, z_pave, z_gf_top, width=0.26, proj=0.14, m='stone', base_h=0.60, cap_h=0.34)
            else:
                _emit_edge_wall_quad(mesh, 'stone', ox, oy, dx, dy, 0.0, length, z_pave, z_gf_top)
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, length, z_gf_top - 0.10, m='stone', height=0.36, proj=0.28, steps=2)

        elif idx in rear_indices:
            # Rear ground-floor London stock brick elevation with utilitarian sash windows
            if length >= 4.0:
                bays = _compute_bays(length, 0.90, 2.50, 0.50)
                _emit_fenestrated_storey(
                    mesh, 'stock', ox, oy, dx, dy, nx, ny, length,
                    z_pave, z_gf_top, bays, z_pave + 1.10, z_gf_top - 0.95,
                    dict(
                        reveal_m='stone_dark', frame_m='ivory', glass_m='pane',
                        sill_m='stone', lintel_m='stone', recess=0.18,
                        mullions=1, transoms=1, sill_proj=0.10, lintel_h=0.18, lintel_proj=0.05,
                    ),
                )
            else:
                _emit_edge_wall_quad(mesh, 'stock', ox, oy, dx, dy, 0.0, length, z_pave, z_gf_top)

    # -------------------------------------------------------------------------
    # 3. UPPER PALAZZO STOREYS (1st, 2nd, 3rd Floors: z_gf_top .. z_eave)
    #    Red brick / terracotta walling + pale Portland stone engaged pillars,
    #    pedimented/corniced recessed windows, continuous high balcony on 3rd floor,
    #    and grand stepped dentil main cornice.
    # -------------------------------------------------------------------------
    storeys = [
        # (level_num, z_bot, z_top, win_pad_bot, win_pad_top, pediment, keystone, juliet)
        (1, z_gf_top, z_f1_top, 0.82, 0.85, 'triangular', True,  False),  # 1st floor piano nobile
        (2, z_f1_top, z_f2_top, 0.78, 0.78, 'cornice',    True,  False),  # 2nd floor classical
        (3, z_f2_top, z_f3_top, 0.42, 0.75, 'cornice',    False, False),  # 3rd floor behind high balcony
    ]

    for idx, e in enumerate(edges):
        if idx in party_indices:
            continue
        ox, oy = e['p0']
        dx, dy = e['dir']
        nx, ny = e['normal']
        length = e['length']

        if idx in street_front_indices:
            bays = _compute_bays(length, margin=0.82, target_pitch=2.85, win_ratio=0.52)

            for lvl, zb, zt, pb, pt, ped, ks, bal in storeys:
                _emit_fenestrated_storey(
                    mesh, 'brick_red', ox, oy, dx, dy, nx, ny, length,
                    zb, zt, bays, zb + pb, zt - pt,
                    dict(
                        reveal_m='stone', frame_m='ivory', glass_m='pane',
                        sill_m='stone', lintel_m='stone', recess=0.22,
                        mullions=1, transoms=2 if lvl == 1 else 1,
                        sill_proj=0.16, lintel_h=0.22, lintel_proj=0.11,
                        keystone=ks, pediment=ped, balcony=bal,
                    ),
                )

                # Engaged classical pillars / pilasters between every window bay ('many pillars')
                if bays:
                    pillar_us = [0.42]
                    for b_i in range(len(bays) - 1):
                        pillar_us.append(0.5 * (bays[b_i][1] + bays[b_i + 1][0]))
                    pillar_us.append(length - 0.42)
                    for up in pillar_us:
                        mesh.pilaster(
                            ox, oy, dx, dy, nx, ny, up,
                            zb + 0.05, zt - 0.05,
                            width=0.46, proj=0.20, m='stone',
                            base_h=0.34, cap_h=0.36,
                        )
                        # Terracotta/warm stone decorative medallion/band between floors
                        mesh.box_local('terracotta_glazed', ox, oy, dx, dy, nx, ny, up - 0.24, up + 0.24, 0.0, 0.14, zt - 0.22, zt + 0.06)

                # String courses between storeys
                if lvl == 1:
                    mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, length, zt - 0.08, m='stone', height=0.28, proj=0.22, steps=2)
                elif lvl == 2:
                    # Continuous high-level projecting classical balcony at the base of the 3rd floor!
                    _build_balcony_segment(mesh, ox, oy, dx, dy, nx, ny, 0.06, length - 0.06, zt + 0.08, proj=0.62)

            # Attic frieze band (z_f3_top .. z_eave) + grand stepped dentil main cornice
            _emit_edge_wall_quad(mesh, 'stone_warm', ox, oy, dx, dy, 0.0, length, z_f3_top, z_eave)
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, length, z_eave - 0.36, m='stone', height=0.52, proj=0.48, steps=3, dentils=True)

        elif idx in corner_indices:
            # Curved NW corner pavilion facets: single tall recessed bay per facet framed by engaged columns
            bays = [(0.34, length - 0.34)] if length >= 1.20 else []
            for lvl, zb, zt, pb, pt, ped, ks, bal in storeys:
                _emit_fenestrated_storey(
                    mesh, 'brick_red', ox, oy, dx, dy, nx, ny, length,
                    zb, zt, bays, zb + pb, zt - pt,
                    dict(
                        reveal_m='stone', frame_m='ivory', glass_m='pane',
                        sill_m='stone', lintel_m='stone', recess=0.20,
                        mullions=1, transoms=2 if lvl == 1 else 1,
                        sill_proj=0.14, lintel_h=0.20, lintel_proj=0.10,
                        keystone=ks, pediment=ped, balcony=False,
                    ),
                )
                # Engaged classical column/pilaster at each facet vertex
                mesh.pilaster(ox, oy, dx, dy, nx, ny, 0.14, zb + 0.05, zt - 0.05, width=0.30, proj=0.18, m='stone', base_h=0.30, cap_h=0.32)
                if lvl == 1:
                    mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, length, zt - 0.08, m='stone', height=0.28, proj=0.22, steps=2)
                elif lvl == 2:
                    _build_balcony_segment(mesh, ox, oy, dx, dy, nx, ny, 0.02, length - 0.02, zt + 0.08, proj=0.54)

            _emit_edge_wall_quad(mesh, 'stone_warm', ox, oy, dx, dy, 0.0, length, z_f3_top, z_eave)
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, length, z_eave - 0.36, m='stone', height=0.52, proj=0.46, steps=3, dentils=False)

        elif idx in rear_indices:
            # Rear courtyard elevation in warm London stock/red brick with simpler recessed sash windows
            bays = _compute_bays(length, margin=0.85, target_pitch=2.55, win_ratio=0.48) if length >= 4.0 else []
            for lvl, zb, zt, pb, pt, _ped, _ks, _bal in storeys:
                if bays:
                    _emit_fenestrated_storey(
                        mesh, 'brick', ox, oy, dx, dy, nx, ny, length,
                        zb, zt, bays, zb + 0.85, zt - 0.82,
                        dict(
                            reveal_m='stone_dark', frame_m='ivory', glass_m='pane',
                            sill_m='stone', lintel_m='stone', recess=0.18,
                            mullions=1, transoms=1, sill_proj=0.10, lintel_h=0.18, lintel_proj=0.05,
                        ),
                    )
                else:
                    _emit_edge_wall_quad(mesh, 'brick', ox, oy, dx, dy, 0.0, length, zb, zt)
            _emit_edge_wall_quad(mesh, 'brick', ox, oy, dx, dy, 0.0, length, z_f3_top, z_eave)
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, length, z_eave - 0.20, m='stone', height=0.24, proj=0.18, steps=2)

    # -------------------------------------------------------------------------
    # 4. ROOFSCAPE: Stone Balustrade Parapet, Slate Mansard Attic + Dormers,
    #    NW Corner Domed Pavilion Turret, Glazed Roof Lantern, Chimneys
    # -------------------------------------------------------------------------
    # Sloped dark slate mansard roof with stone parapet coping
    inner_roof = mesh.mansard_roof(
        poly,
        z_eave=z_eave,
        z_top=z_mansard_top,
        inset=1.75,
        slope_m='slate_dark',
        cap_m='lead',
        parapet_m='stone',
        parapet_h=z_parapet - z_eave,
    )

    # Classical stone balustrade piers along street-facing parapet edges
    for idx in street_front_indices:
        e = edges[idx]
        ox, oy = e['p0']
        dx, dy = e['dir']
        nx, ny = e['normal']
        length = e['length']
        n_piers = max(2, int(length / 3.0) + 1)
        for k in range(n_piers):
            up = 0.45 + (length - 0.90) * k / max(1, n_piers - 1)
            mesh.box_local('stone', ox, oy, dx, dy, nx, ny, up - 0.24, up + 0.24, -0.36, 0.06, z_eave, z_parapet + 0.24)
            mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, up - 0.14, up + 0.14, -0.26, -0.04, z_parapet + 0.24, z_parapet + 0.42)

    # Lead-clad attic dormer windows emerging from the mansard slope on street & rear faces
    for idx, e in enumerate(edges):
        if idx in party_indices:
            continue
        ox, oy = e['p0']
        dx, dy = e['dir']
        nx, ny = e['normal']
        length = e['length']
        if idx in street_front_indices:
            bays = _compute_bays(length, margin=1.10, target_pitch=3.20, win_ratio=0.46)
            for u0, u1 in bays:
                uc = 0.5 * (u0 + u1)
                # Shift dormer slightly inward (-0.65m along normal) so it sits authentically on the mansard slope
                d_ox = ox - 0.65 * nx
                d_oy = oy - 0.65 * ny
                mesh.dormer_window(
                    d_ox, d_oy, dx, dy, nx, ny,
                    uc=uc, z0=z_parapet - 0.05,
                    width=1.28, height=1.72, depth=1.35,
                    cheek_m='lead', frame_m='ivory', glass_m='pane', roof_m='lead',
                )
        elif idx in rear_indices and length >= 6.0:
            bays = _compute_bays(length, margin=1.35, target_pitch=3.60, win_ratio=0.44)
            for u0, u1 in bays:
                uc = 0.5 * (u0 + u1)
                d_ox = ox - 0.70 * nx
                d_oy = oy - 0.70 * ny
                mesh.dormer_window(
                    d_ox, d_oy, dx, dy, nx, ny,
                    uc=uc, z0=z_parapet,
                    width=1.18, height=1.55, depth=1.25,
                    cheek_m='lead', frame_m='ivory', glass_m='pane', roof_m='slate_dark',
                )

    # NW Corner Domed Pavilion / Cupola Turret crowning the Strand / Lancaster Place junction
    # Center slightly inside the curved NW corner (edges 10-13 span x=-153.85..-159.17, y=131.77..126.89)
    turret_x, turret_y = -155.15, 127.65
    if poly.contains(sg.Point(turret_x, turret_y)):
        # Octagonal stone drum rising from mansard level
        mesh.cylinder('stone', turret_x, turret_y, z_eave + 0.5, 2.35, 2.35, 3.10, n=12, top_m='stone')
        mesh.cylinder('stone_warm', turret_x, turret_y, z_eave + 3.60, 2.48, 2.48, 0.28, n=12, top_m='stone')
        # Stepped verdigris copper dome cap (reaches ~34.45m, closely matching lidar_p95=34.34m)
        mesh.cylinder('verdigris', turret_x, turret_y, z_eave + 3.88, 2.28, 1.55, 0.85, n=12, top_m='verdigris')
        mesh.cylinder('verdigris', turret_x, turret_y, z_eave + 4.73, 1.55, 0.45, 0.62, n=12, top_m='verdigris')
        mesh.cylinder('gold', turret_x, turret_y, z_eave + 5.35, 0.14, 0.04, 0.65, n=8, top_m='gold')

    # Central Victorian glazed roof lantern / skylight on the flat lead roof deck
    cx, cy = spec['center_xy']
    # Compute primary roof axis angle from Strand edge (edge 9)
    ang_strand = atan2(edges[9]['dir'][1], edges[9]['dir'][0])
    lantern_pt = sg.Point(cx + 0.5, cy + 0.5)
    if not inner_roof.is_empty and inner_roof.contains(lantern_pt):
        lx, ly = lantern_pt.x, lantern_pt.y
        # Curb base
        mesh.block('lead', lx, ly, z_mansard_top, 5.2, 2.8, 0.48, ang=ang_strand)
        # Glazed lantern sides & pitched skylight cap
        mesh.block('skylight', lx, ly, z_mansard_top + 0.48, 4.8, 2.4, 0.55, ang=ang_strand, top='skylight')
        mesh.block('iron', lx, ly, z_mansard_top + 1.03, 4.9, 0.14, 0.12, ang=ang_strand)
        # Transverse glazing bars
        c_a, s_a = cos(ang_strand), sin(ang_strand)
        for t in (-1.6, -0.55, 0.55, 1.6):
            mesh.block('iron', lx + t * c_a, ly + t * s_a, z_mansard_top + 0.48, 0.08, 2.46, 0.58, ang=ang_strand)

    # Rooftop stair/lift access penthouse (discreet lead-clad housing toward rear)
    plant_pt = sg.Point(-146.5, 114.8)
    if not inner_roof.is_empty and inner_roof.contains(plant_pt):
        mesh.block('lead', plant_pt.x, plant_pt.y, z_mansard_top, 3.2, 2.2, 1.35, ang=ang_strand, top='gravel')
        mesh.block('grey', plant_pt.x, plant_pt.y, z_mansard_top + 1.35, 3.32, 2.32, 0.12, ang=ang_strand)

    # Authentic Victorian brick chimney stacks with stone caps and terracotta pots along party/inner edges
    chimney_specs = [
        (-139.2, 129.5, 2.2, 0.90, 1.65, ang_strand + pi / 2, 4),
        (-141.8, 116.5, 2.0, 0.85, 1.55, ang_strand + pi / 2, 3),
        (-153.8, 112.5, 1.8, 0.85, 1.45, ang_strand,          3),
    ]
    for ch_x, ch_y, ch_l, ch_w, ch_h, ch_ang, n_pots in chimney_specs:
        if poly.buffer(-0.6).contains(sg.Point(ch_x, ch_y)):
            mesh.chimney_stack(
                ch_x, ch_y, z_mansard_top - 0.15,
                l=ch_l, w=ch_w, h=ch_h, ang=ch_ang,
                body_m='brick_red', cap_m='stone', pot_m='terracotta', n_pots=n_pots,
            )

    return mesh.to_payload()
