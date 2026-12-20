"""Refined architectural 3D model for 143 Strand — Hotel Strand Continental (OSM 372843086).

Historic late-Victorian / Edwardian Beaux-Arts & Queen Anne Revival Strand terrace building
(formerly Strand Imperial Hotel and home to the India Club from 1964 to 2023).
Six storeys: rusticated Portland stone ground floor with dark timber shopfronts and recessed
hotel entrance, four upper red-brick storeys with stone dressings, keystones, pediments,
wrought-iron Juliet balconies, heavy dentil cornice, stone balustraded parapet, and a steep
Welsh slate mansard roof with lead dormers, pedimented gable, skylight lantern, and brick
chimney stacks with terracotta pots.
"""
from __future__ import annotations
from math import atan2, hypot
import shapely as sh

from refined_buildings.common import ArchMesh


def _edge_frame(edge: dict) -> tuple[float, float, float, float, float, float, float]:
    """Return (ox, oy, dx, dy, nx, ny, length) for a spec edge."""
    ox, oy = float(edge['p0'][0]), float(edge['p0'][1])
    dx, dy = float(edge['dir'][0]), float(edge['dir'][1])
    nx, ny = float(edge['normal'][0]), float(edge['normal'][1])
    length = float(edge['length'])
    return ox, oy, dx, dy, nx, ny, length


def _pierced_storey_wall(
    mesh: ArchMesh,
    wall_m: str,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    length: float,
    z_floor: float, z_ceil: float,
    openings: list[tuple[float, float, float, float]],
    depth: float = 0.28,
) -> None:
    """Build a solid masonry wall band with true physical cutouts for openings (u0, u1, z0, z1)."""
    if not openings:
        mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny, 0.0, length, -depth, 0.0, z_floor, z_ceil)
        return

    openings_sorted = sorted(openings, key=lambda o: o[0])
    # Left end pier
    u_cursor = 0.0
    for u0, u1, z0, z1 in openings_sorted:
        if u0 > u_cursor + 1e-4:
            mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny, u_cursor, u0, -depth, 0.0, z_floor, z_ceil)
        # Spandrel below opening
        if z0 > z_floor + 1e-4:
            mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny, u0, u1, -depth, 0.0, z_floor, z0)
        # Header above opening
        if z_ceil > z1 + 1e-4:
            mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny, u0, u1, -depth, 0.0, z1, z_ceil)
        u_cursor = u1
    # Right end pier
    if length > u_cursor + 1e-4:
        mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny, u_cursor, length, -depth, 0.0, z_floor, z_ceil)


def _add_corner_quoins(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u_edge: float, is_left: bool,
    z0: float, z1: float,
    m: str = 'stone_warm',
) -> None:
    """Add alternating long-and-short rusticated stone quoins at a facade corner."""
    course_h = 0.44
    z = z0
    idx = 0
    while z < z1 - 0.12:
        zt = min(z + course_h - 0.04, z1)
        w = 0.42 if (idx % 2 == 0) else 0.28
        if is_left:
            mesh.box_local(m, ox, oy, dx, dy, nx, ny, u_edge, u_edge + w, -0.02, 0.06, z, zt)
        else:
            mesh.box_local(m, ox, oy, dx, dy, nx, ny, u_edge - w, u_edge, -0.02, 0.06, z, zt)
        z += course_h
        idx += 1


def _build_strand_ground_floor(
    mesh: ArchMesh,
    edge: dict,
    z_base: float,
    z_ground: float,
    z_gf_top: float,
    is_hotel_entrance_bay: bool,
) -> None:
    """Build detailed Victorian Strand ground floor: dark granite plinth, rusticated stone piers,
    traditional dark-timber shopfront, recessed hotel/India Club entrance, and fascia cornice."""
    ox, oy, dx, dy, nx, ny, L = _edge_frame(edge)
    wall_d = 0.34

    # Below-grade solid foundation plinth down to z_base
    mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, 0.0, L, -wall_d, 0.05, z_base, z_ground + 0.12)

    # Rusticated outer corner piers
    pier_w = 0.56
    fascia_z0 = z_gf_top - 0.88
    fascia_z1 = z_gf_top - 0.28

    if is_hotel_entrance_bay:
        # West Strand bay (~5.99m): left hotel/India Club entrance + right traditional shopfront
        door_u0, door_u1 = 0.62, 2.02
        shop_u0, shop_u1 = 2.48, L - 0.58
        openings = [
            (door_u0, door_u1, z_ground + 0.05, fascia_z0 - 0.06),
            (shop_u0, shop_u1, z_ground + 0.58, fascia_z0 - 0.06),
        ]
        _pierced_storey_wall(mesh, 'stone_warm', ox, oy, dx, dy, nx, ny, L, z_ground, z_gf_top, openings, depth=wall_d)

        # Dark granite plinth on piers & stallriser
        mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, 0.0, door_u0, -0.02, 0.07, z_ground, z_ground + 0.60)
        mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, door_u1, shop_u0, -0.02, 0.07, z_ground, z_ground + 0.60)
        mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, shop_u0, shop_u1, -0.02, 0.06, z_ground, z_ground + 0.58)
        mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, shop_u1, L, -0.02, 0.07, z_ground, z_ground + 0.60)

        # Rusticated stone pilasters framing entrance and shopfront
        mesh.pilaster(ox, oy, dx, dy, nx, ny, pier_w * 0.5, z_ground + 0.58, fascia_z0, width=pier_w, proj=0.14, m='stone_warm', base_h=0.30, cap_h=0.34)
        mesh.pilaster(ox, oy, dx, dy, nx, ny, 0.5 * (door_u1 + shop_u0), z_ground + 0.58, fascia_z0, width=0.44, proj=0.14, m='stone_warm', base_h=0.30, cap_h=0.34)
        mesh.pilaster(ox, oy, dx, dy, nx, ny, L - pier_w * 0.5, z_ground + 0.58, fascia_z0, width=pier_w, proj=0.14, m='stone_warm', base_h=0.30, cap_h=0.34)

        # Recessed Hotel Strand Continental & India Club doorway
        d_rec = -0.30
        mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, door_u0, door_u0 + 0.08, d_rec, 0.04, z_ground, fascia_z0)
        mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, door_u1 - 0.08, door_u1, d_rec, 0.04, z_ground, fascia_z0)
        # Double timber door leaves + warm glazed fanlight above transom
        door_top = z_ground + 2.38
        mesh.box_local('timber_dark', ox, oy, dx, dy, nx, ny, door_u0 + 0.08, door_u1 - 0.08, d_rec, d_rec + 0.08, z_ground + 0.05, door_top)
        # Raised door panels & brass kickplate
        mid_d = 0.5 * (door_u0 + door_u1)
        mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, door_u0 + 0.16, mid_d - 0.04, d_rec + 0.07, d_rec + 0.11, z_ground + 0.35, door_top - 0.15)
        mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, mid_d + 0.04, door_u1 - 0.16, d_rec + 0.07, d_rec + 0.11, z_ground + 0.35, door_top - 0.15)
        mesh.box_local('gold', ox, oy, dx, dy, nx, ny, door_u0 + 0.10, door_u1 - 0.10, d_rec + 0.08, d_rec + 0.11, z_ground + 0.06, z_ground + 0.22)
        # Transom bar & warm fanlight
        mesh.box_local('ivory', ox, oy, dx, dy, nx, ny, door_u0 + 0.06, door_u1 - 0.06, d_rec + 0.02, d_rec + 0.12, door_top, door_top + 0.10)
        mesh.box_local('window_warm', ox, oy, dx, dy, nx, ny, door_u0 + 0.08, door_u1 - 0.08, d_rec + 0.02, d_rec + 0.07, door_top + 0.10, fascia_z0 - 0.08)
        mesh.box_local('ivory', ox, oy, dx, dy, nx, ny, mid_d - 0.025, mid_d + 0.025, d_rec + 0.06, d_rec + 0.11, door_top + 0.10, fascia_z0 - 0.08)
        # Projecting stone keystone over entrance
        mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, mid_d - 0.14, mid_d + 0.14, 0.0, 0.18, fascia_z0 - 0.12, fascia_z0 + 0.18)

        # Iconic hanging wooden sign bracket for India Club / Hotel Strand Continental
        bracket_u = door_u1 + 0.14
        mesh.box_local('iron', ox, oy, dx, dy, nx, ny, bracket_u - 0.03, bracket_u + 0.03, 0.0, 0.88, fascia_z0 - 0.04, fascia_z0 + 0.03)
        mesh.box_local('timber_dark', ox, oy, dx, dy, nx, ny, bracket_u - 0.03, bracket_u + 0.03, 0.16, 0.82, fascia_z0 - 0.54, fascia_z0 - 0.06)
        mesh.box_local('gold', ox, oy, dx, dy, nx, ny, bracket_u - 0.04, bracket_u + 0.04, 0.20, 0.78, fascia_z0 - 0.48, fascia_z0 - 0.12)

        # Right-hand traditional Victorian shopfront
        _add_shopfront_unit(mesh, ox, oy, dx, dy, nx, ny, shop_u0, shop_u1, z_ground + 0.58, fascia_z0 - 0.06, n_panes=3)
    else:
        # East Strand bay (~5.47m): wide traditional Victorian shopfront + side service door
        shop_u0, shop_u1 = 0.56, L - 1.52
        door_u0, door_u1 = L - 1.32, L - 0.48
        openings = [
            (shop_u0, shop_u1, z_ground + 0.58, fascia_z0 - 0.06),
            (door_u0, door_u1, z_ground + 0.05, fascia_z0 - 0.06),
        ]
        _pierced_storey_wall(mesh, 'stone_warm', ox, oy, dx, dy, nx, ny, L, z_ground, z_gf_top, openings, depth=wall_d)

        # Dark granite plinth & stallriser
        mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, 0.0, shop_u0, -0.02, 0.07, z_ground, z_ground + 0.60)
        mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, shop_u0, shop_u1, -0.02, 0.06, z_ground, z_ground + 0.58)
        mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, shop_u1, door_u0, -0.02, 0.07, z_ground, z_ground + 0.60)
        mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, door_u1, L, -0.02, 0.07, z_ground, z_ground + 0.60)

        # Rusticated stone pilasters
        mesh.pilaster(ox, oy, dx, dy, nx, ny, 0.28, z_ground + 0.58, fascia_z0, width=0.52, proj=0.14, m='stone_warm', base_h=0.30, cap_h=0.34)
        mesh.pilaster(ox, oy, dx, dy, nx, ny, 0.5 * (shop_u1 + door_u0), z_ground + 0.58, fascia_z0, width=0.22, proj=0.12, m='stone_warm', base_h=0.24, cap_h=0.28)
        mesh.pilaster(ox, oy, dx, dy, nx, ny, L - 0.24, z_ground + 0.58, fascia_z0, width=0.46, proj=0.14, m='stone_warm', base_h=0.30, cap_h=0.34)

        _add_shopfront_unit(mesh, ox, oy, dx, dy, nx, ny, shop_u0, shop_u1, z_ground + 0.58, fascia_z0 - 0.06, n_panes=3)

        # Recessed side door
        d_rec = -0.26
        mesh.box_local('timber_dark', ox, oy, dx, dy, nx, ny, door_u0 + 0.05, door_u1 - 0.05, d_rec, d_rec + 0.08, z_ground + 0.05, z_ground + 2.35)
        mesh.box_local('pane', ox, oy, dx, dy, nx, ny, door_u0 + 0.06, door_u1 - 0.06, d_rec + 0.02, d_rec + 0.07, z_ground + 2.42, fascia_z0 - 0.08)

    # Dark fascia signboard band with gilt moulding rails
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, 0.16, L - 0.16, -0.02, 0.14, fascia_z0, fascia_z1)
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, 0.24, L - 0.24, 0.12, 0.16, fascia_z0 + 0.07, fascia_z0 + 0.12)
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, 0.24, L - 0.24, 0.12, 0.16, fascia_z1 - 0.12, fascia_z1 - 0.07)

    # Projecting ground-floor entablature cornice
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, fascia_z1, m='stone_warm', height=0.34, proj=0.34, steps=3, dentils=False)


def _add_shopfront_unit(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z0: float, z1: float,
    n_panes: int = 3,
) -> None:
    """Build a recessed dark-timber Victorian shopfront window with mullions and upper transom lights."""
    w = u1 - u0
    d_glass = -0.22
    transom_z = z1 - 0.58

    # Shopfront timber surround
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u0, u0 + 0.09, -0.26, 0.06, z0, z1)
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u1 - 0.09, u1, -0.26, 0.06, z0, z1)
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u0, u1, -0.26, 0.08, z0, z0 + 0.09)
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u0, u1, -0.26, 0.06, z1 - 0.08, z1)

    # Display glass & warm interior glow
    mesh.box_local('glass_clear', ox, oy, dx, dy, nx, ny, u0 + 0.08, u1 - 0.08, d_glass - 0.03, d_glass, z0 + 0.08, transom_z)
    mesh.box_local('window_warm', ox, oy, dx, dy, nx, ny, u0 + 0.08, u1 - 0.08, d_glass - 0.03, d_glass, transom_z + 0.07, z1 - 0.07)

    # Transom rail & vertical mullions
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u0 + 0.06, u1 - 0.06, d_glass, d_glass + 0.09, transom_z, transom_z + 0.08)
    for i in range(1, n_panes):
        um = u0 + w * i / n_panes
        mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, um - 0.035, um + 0.035, d_glass, d_glass + 0.09, z0 + 0.08, z1 - 0.07)


def _build_strand_upper_facade(
    mesh: ArchMesh,
    edge: dict,
    floors: list[tuple[float, float, dict]],
    z_eave: float,
    z_parapet: float,
) -> list[float]:
    """Build 4 red-brick upper storeys with true recessed sash windows, stone dressings,
    quoins, dentil cornice, and balustraded parapet. Returns bay center u-coordinates for dormers."""
    ox, oy, dx, dy, nx, ny, L = _edge_frame(edge)
    n_bays = 3
    margin = 0.56
    bay_pitch = (L - 2.0 * margin) / n_bays
    bay_centers = [margin + (i + 0.5) * bay_pitch for i in range(n_bays)]

    for floor_idx, (zf, zc, cfg) in enumerate(floors):
        fh = zc - zf
        win_w = min(1.06, bay_pitch * 0.62)
        win_z0 = zf + cfg['sill_off']
        win_z1 = zc - cfg['head_off']

        openings = [(uc - win_w * 0.5, uc + win_w * 0.5, win_z0, win_z1) for uc in bay_centers]
        _pierced_storey_wall(mesh, 'brick_red', ox, oy, dx, dy, nx, ny, L, zf, zc, openings, depth=0.28)

        # Rusticated stone corner quoins on left and right edges
        _add_corner_quoins(mesh, ox, oy, dx, dy, nx, ny, 0.0, True, zf, zc, m='stone_warm')
        _add_corner_quoins(mesh, ox, oy, dx, dy, nx, ny, L, False, zf, zc, m='stone_warm')

        # Recessed Victorian sash windows with stone dressings
        for bi, uc in enumerate(bay_centers):
            u0, u1 = uc - win_w * 0.5, uc + win_w * 0.5
            # Warm interior glow on select 1st/2nd floor India Club windows
            glass_m = 'window_warm' if (floor_idx in (0, 1) and (bi + floor_idx) % 2 == 0) else 'pane'
            ped = cfg.get('pediment')
            if ped == 'alternating':
                ped = 'triangular' if bi == 1 else 'cornice'

            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny,
                u0, u1, win_z0, win_z1,
                reveal_m='stone_warm',
                frame_m='ivory',
                glass_m=glass_m,
                sill_m='stone_warm',
                lintel_m='stone_warm',
                recess=0.24,
                mullions=1,
                transoms=cfg['transoms'],
                sill_proj=0.16,
                lintel_h=cfg['lintel_h'],
                lintel_proj=0.11,
                keystone=cfg['keystone'],
                pediment=ped,
                balcony=cfg['balcony'],
                iron_m='iron',
            )
            # Moulded stone apron panels beneath 1st & 2nd floor sills
            if floor_idx in (0, 1):
                mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u0 + 0.04, u1 - 0.04, -0.02, 0.08, zf + 0.18, win_z0 - 0.13)

        # Continuous projecting stone string courses between storeys
        if cfg.get('string_course', False):
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, zc - 0.18, m='stone_warm', height=0.22, proj=0.18, steps=2, dentils=False)

    # Heavy stepped classical main cornice with dentils at eave
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_eave - 0.52, m='stone_warm', height=0.56, proj=0.48, steps=4, dentils=True)

    # Stone parapet & balustraded attic screen along Strand frontage
    par_h = z_parapet - z_eave
    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, 0.0, L, -0.34, 0.08, z_eave, z_eave + 0.24)
    # Corner and bay-dividing stone dies
    die_positions = [0.24, L - 0.24] + [0.5 * (bay_centers[i] + bay_centers[i + 1]) for i in range(n_bays - 1)]
    for ud in die_positions:
        mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, ud - 0.22, ud + 0.22, -0.32, 0.10, z_eave + 0.20, z_parapet)
    # Balusters between dies
    for uc in bay_centers:
        bu0, bu1 = uc - bay_pitch * 0.34, uc + bay_pitch * 0.34
        nb = 5
        for k in range(nb):
            ub = bu0 + (bu1 - bu0) * (k + 0.5) / nb
            mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, ub - 0.045, ub + 0.045, -0.22, 0.02, z_eave + 0.24, z_parapet - 0.16)
    # Continuous coping rail on top of balustrade
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, -0.04, L + 0.04, -0.36, 0.14, z_parapet - 0.16, z_parapet + 0.04)

    return bay_centers


def _build_rear_courtyard_facade(
    mesh: ArchMesh,
    edge: dict,
    z_base: float,
    z_gf_top: float,
    floors: list[tuple[float, float, dict]],
    z_eave: float,
) -> list[float]:
    """Build exposed rear courtyard facade (Edge 1) in London stock brick with simpler Victorian sash windows."""
    ox, oy, dx, dy, nx, ny, L = _edge_frame(edge)
    zg_lo = min(float(edge['z_ground_0']), float(edge['z_ground_1']))
    zg_hi = max(float(edge['z_ground_0']), float(edge['z_ground_1']))

    # Foundation plinth down to z_base
    mesh.box_local('stone_dark', ox, oy, dx, dy, nx, ny, 0.0, L, -0.28, 0.04, z_base, zg_hi + 0.10)

    # Ground floor rear service door + window
    gf_openings = [
        (0.65, 1.75, zg_hi + 0.10, zg_hi + 2.55),
        (2.55, 4.15, zg_hi + 0.95, zg_hi + 2.85),
    ]
    _pierced_storey_wall(mesh, 'stock', ox, oy, dx, dy, nx, ny, L, zg_lo, z_gf_top, gf_openings, depth=0.28)
    mesh.box_local('timber_dark', ox, oy, dx, dy, nx, ny, 0.70, 1.70, -0.24, -0.16, zg_hi + 0.10, zg_hi + 2.50)
    mesh.recessed_window(
        ox, oy, dx, dy, nx, ny,
        2.55, 4.15, zg_hi + 0.95, zg_hi + 2.85,
        reveal_m='trim', frame_m='ivory', glass_m='pane', sill_m='trim', lintel_m='trim',
        recess=0.20, mullions=1, transoms=1, sill_proj=0.10, lintel_h=0.18, lintel_proj=0.06,
    )

    # 4 upper storeys: 2 symmetrical bays of Victorian sash windows in stock brick
    bay_centers = [L * 0.29, L * 0.71]
    for zf, zc, cfg in floors:
        win_w = 1.24
        win_z0 = zf + cfg['sill_off']
        win_z1 = zc - cfg['head_off']
        openings = [(uc - win_w * 0.5, uc + win_w * 0.5, win_z0, win_z1) for uc in bay_centers]
        _pierced_storey_wall(mesh, 'stock', ox, oy, dx, dy, nx, ny, L, zf, zc, openings, depth=0.28)
        for uc in bay_centers:
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny,
                uc - win_w * 0.5, uc + win_w * 0.5, win_z0, win_z1,
                reveal_m='trim', frame_m='ivory', glass_m='pane', sill_m='trim', lintel_m='trim',
                recess=0.20, mullions=1, transoms=cfg['transoms'],
                sill_proj=0.10, lintel_h=0.18, lintel_proj=0.06, keystone=False,
            )

    # Simple stone eave cornice on rear elevation
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_eave - 0.30, m='trim', height=0.32, proj=0.22, steps=2, dentils=False)
    return bay_centers


def _add_strand_gable_crest(
    mesh: ArchMesh,
    edge: dict,
    z_parapet: float,
    z_peak: float,
) -> None:
    """Add an Edwardian stone-dressed pedimented central gable rising from the Strand parapet."""
    ox, oy, dx, dy, nx, ny, L = _edge_frame(edge)
    uc = L * 0.5
    gw = min(2.35, L * 0.44)
    hw = gw * 0.5
    h = z_peak - z_parapet
    if h < 0.8:
        return

    # Stepped red-brick gable wall inset slightly behind parapet plane
    n_steps = 5
    for k in range(n_steps):
        t0 = k / n_steps
        t1 = (k + 1) / n_steps
        w_step = hw * (1.0 - 0.78 * t0)
        z0 = z_parapet + h * t0
        z1 = z_parapet + h * t1
        mesh.box_local('brick_red', ox, oy, dx, dy, nx, ny, uc - w_step, uc + w_step, -0.44, -0.06, z0, z1)
        # Stone coping shoulders
        mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, uc - w_step - 0.12, uc - w_step + 0.04, -0.46, 0.02, z0, z1 + 0.08)
        mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, uc + w_step - 0.04, uc + w_step + 0.12, -0.46, 0.02, z0, z1 + 0.08)

    # Stone apex finial pediment block
    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, uc - 0.34, uc + 0.34, -0.46, 0.06, z_peak - 0.16, z_peak + 0.24)
    # Recessed attic oculus/gable window
    mesh.recessed_window(
        ox, oy, dx, dy, nx, ny,
        uc - 0.46, uc + 0.46, z_parapet + 0.25, z_parapet + h * 0.62,
        reveal_m='stone_warm', frame_m='ivory', glass_m='pane', sill_m='stone_warm', lintel_m='stone_warm',
        recess=0.18, mullions=1, transoms=1, sill_proj=0.10, lintel_h=0.14, lintel_proj=0.08, keystone=True,
    )


def build_refined(spec: dict) -> list:
    """Build high-detail mesh payload for 143 Strand (Hotel Strand Continental)."""
    mesh = ArchMesh(spec['label'])
    pinfo = spec['polygons'][0]
    poly = sh.orient_polygons(sh.Polygon(pinfo['exterior'], pinfo.get('interiors', [])))
    edges = pinfo['edges']

    z_base = float(spec['z_ground_min']) - 0.60   # 10.85 m — grounded below lowest terrain
    z_strand = 12.01                               # Strand sidewalk datum
    z_gf_top = 16.35                               # 4.34 m ground floor

    # 4 upper main masonry storeys (1st..4th floors) up to eave at 30.85 m
    floors = [
        (16.35, 20.15, {'sill_off': 0.80, 'head_off': 0.65, 'transoms': 2, 'lintel_h': 0.22, 'keystone': True,  'pediment': 'alternating', 'balcony': True,  'string_course': True}),
        (20.15, 23.75, {'sill_off': 0.76, 'head_off': 0.60, 'transoms': 2, 'lintel_h': 0.20, 'keystone': True,  'pediment': 'cornice',     'balcony': False, 'string_course': True}),
        (23.75, 27.20, {'sill_off': 0.74, 'head_off': 0.56, 'transoms': 1, 'lintel_h': 0.18, 'keystone': True,  'pediment': None,          'balcony': False, 'string_course': False}),
        (27.20, 30.85, {'sill_off': 0.72, 'head_off': 0.68, 'transoms': 1, 'lintel_h': 0.16, 'keystone': False, 'pediment': None,          'balcony': False, 'string_course': False}),
    ]
    z_eave = 30.85
    z_parapet = 31.70
    z_mansard_top = 34.55  # Matches lidar_p50 = 34.53 m

    # Identify Strand-facing edges (north-facing, non-party-wall, street_dist < 8m)
    strand_edges: list[tuple[int, dict]] = []
    rear_edges: list[tuple[int, dict]] = []

    for idx, edge in enumerate(edges):
        ox, oy, dx, dy, nx, ny, L = _edge_frame(edge)
        if edge['is_party_wall']:
            # Clean London stock brick party wall with zero windows or protrusions
            p0, p1 = edge['p0'], edge['p1']
            mesh.quad('stock', (p0[0], p0[1], z_base), (p1[0], p1[1], z_base), (p1[0], p1[1], z_eave), (p0[0], p0[1], z_eave))
        elif L < 1.5:
            # Short 0.785m return cheek between east and west Strand bays: stone ground + red brick upper + matching bands
            mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, 0.0, L, -0.28, 0.04, z_base, z_strand + 0.60)
            mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, 0.0, L, -0.28, 0.0, z_strand + 0.60, z_gf_top)
            mesh.box_local('brick_red', ox, oy, dx, dy, nx, ny, 0.0, L, -0.28, 0.0, z_gf_top, z_eave)
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_gf_top - 0.28, m='stone_warm', height=0.34, proj=0.22, steps=2)
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_eave - 0.52, m='stone_warm', height=0.56, proj=0.32, steps=3)
            mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, 0.0, L, -0.32, 0.08, z_eave, z_parapet)
        elif float(edge['street_dist']) < 10.0 and ny > 0.5:
            strand_edges.append((idx, edge))
        else:
            rear_edges.append((idx, edge))

    # Build Strand street-facing facades (East bay & West hotel-entrance bay)
    strand_dormer_specs: list[tuple[dict, list[float]]] = []
    # West bay has smaller center x (more negative x)
    west_idx = min(strand_edges, key=lambda it: 0.5 * (it[1]['p0'][0] + it[1]['p1'][0]))[0] if strand_edges else -1
    for idx, edge in strand_edges:
        is_west_entrance = (idx == west_idx)
        _build_strand_ground_floor(mesh, edge, z_base, z_strand, z_gf_top, is_hotel_entrance_bay=is_west_entrance)
        bays = _build_strand_upper_facade(mesh, edge, floors, z_eave, z_parapet)
        strand_dormer_specs.append((edge, bays))

    # Build rear courtyard facade
    rear_dormer_specs: list[tuple[dict, list[float]]] = []
    for _, edge in rear_edges:
        bays = _build_rear_courtyard_facade(mesh, edge, z_base, z_gf_top, floors, z_eave)
        rear_dormer_specs.append((edge, bays))

    # Close bottom of footprint cleanly at z_base
    mesh.cap_polygon('stone_dark', poly, z_base)

    # Steep Welsh slate mansard roof (5th attic storey: 30.85 -> 34.55 m) with lead flat crown
    inner_roof = mesh.mansard_roof(
        poly, z_eave=z_eave, z_top=z_mansard_top, inset=1.45,
        slope_m='slate_dark', cap_m='lead', parapet_m='trim', parapet_h=0.55,
    )

    # Add lead-clad dormer windows on Strand mansard slopes + central gable on west entrance bay
    for edge, bays in strand_dormer_specs:
        ox, oy, dx, dy, nx, ny, _ = _edge_frame(edge)
        # Shift dormer origin slightly inward onto the mansard slope plane
        d_in = -0.68
        dox, doy = ox + d_in * nx, oy + d_in * ny
        is_west = (edge is dict(strand_edges).get(west_idx))
        for bi, uc in enumerate(bays):
            if is_west and bi == 1:
                continue  # Central bay of west facade gets the stone-dressed gable crest
            mesh.dormer_window(
                dox, doy, dx, dy, nx, ny,
                uc=uc, z0=z_parapet + 0.12, width=1.18, height=1.82, depth=1.15,
                cheek_m='lead', frame_m='ivory', glass_m='pane', roof_m='lead',
            )
        if is_west:
            _add_strand_gable_crest(mesh, edge, z_parapet, z_peak=35.45)

    # Rear mansard dormers
    for edge, bays in rear_dormer_specs:
        ox, oy, dx, dy, nx, ny, _ = _edge_frame(edge)
        d_in = -0.68
        dox, doy = ox + d_in * nx, oy + d_in * ny
        for uc in bays:
            mesh.dormer_window(
                dox, doy, dx, dy, nx, ny,
                uc=uc, z0=z_eave + 0.65, width=1.15, height=1.65, depth=1.10,
                cheek_m='lead', frame_m='ivory', glass_m='pane', roof_m='lead',
            )

    # Upper pitched/stepped attic lantern & roof plant enclosure (reaches ~36.25 m, matching lidar_p75=36.28 / z_current_max=36.38)
    cx, cy = float(poly.centroid.x), float(poly.centroid.y)
    # Determine main building axis angle from east party wall (Edge 3)
    axis_ang = atan2(edges[3]['dir'][1], edges[3]['dir'][0])

    # Central stepped lead-clad attic housing / stairwell bulk
    upper_poly = inner_roof.buffer(-1.05, join_style=2)
    if not upper_poly.is_empty and upper_poly.area > 12.0:
        z_upper_top = 36.15
        mesh.extrude_polygon_walls('slate', upper_poly, z_mansard_top - 0.05, z_upper_top)
        mesh.cap_polygon('lead', upper_poly, z_upper_top)
        # Parapet coping around upper roof tier
        up_in = upper_poly.buffer(-0.24, join_style=2)
        up_ring = upper_poly.difference(up_in)
        if not up_ring.is_empty:
            mesh.extrude_polygon_walls('lead', up_ring, z_upper_top, z_upper_top + 0.22)
            mesh.cap_polygon('lead', up_ring, z_upper_top + 0.22)
        # Glazed Victorian stairwell skylight lantern on top
        lc = upper_poly.centroid
        mesh.block('lead', lc.x, lc.y, z_upper_top, 3.2, 1.8, 0.22, axis_ang)
        mesh.block('skylight', lc.x, lc.y, z_upper_top + 0.22, 2.9, 1.5, 0.32, axis_ang)
        mesh.block('lead', lc.x, lc.y, z_upper_top + 0.54, 3.0, 0.16, 0.10, axis_ang)
    else:
        mesh.block('slate', cx, cy, z_mansard_top, 5.4, 3.2, 1.65, axis_ang, top='lead')
        mesh.block('skylight', cx, cy, z_mansard_top + 1.65, 2.8, 1.5, 0.35, axis_ang)

    # Authentic Victorian brick chimney stacks inset along west and east party walls (reaching ~37.0 m, matching lidar_p95=37.05)
    # West party wall (Edge 0): inset 0.65m inward (-normal)
    e0 = edges[0]
    for frac in (0.30, 0.70):
        px = e0['p0'][0] + frac * (e0['p1'][0] - e0['p0'][0]) - 0.65 * e0['normal'][0]
        py = e0['p0'][1] + frac * (e0['p1'][1] - e0['p0'][1]) - 0.65 * e0['normal'][1]
        ang0 = atan2(e0['dir'][1], e0['dir'][0])
        mesh.chimney_stack(px, py, z_mansard_top - 0.30, l=2.10, w=0.80, h=2.05, ang=ang0, body_m='brick_red', cap_m='trim', pot_m='terracotta', n_pots=4)

    # East party wall (Edge 3): inset 0.65m inward (-normal)
    e3 = edges[3]
    for frac in (0.32, 0.68):
        px = e3['p0'][0] + frac * (e3['p1'][0] - e3['p0'][0]) - 0.65 * e3['normal'][0]
        py = e3['p0'][1] + frac * (e3['p1'][1] - e3['p0'][1]) - 0.65 * e3['normal'][1]
        ang3 = atan2(e3['dir'][1], e3['dir'][0])
        mesh.chimney_stack(px, py, z_mansard_top - 0.30, l=2.10, w=0.80, h=2.05, ang=ang3, body_m='brick_red', cap_m='trim', pot_m='terracotta', n_pots=4)

    return mesh.to_payload()
