"""Refined 3D architectural model for Building #36 (OSM ID: 428744489).

Real building: 46-48 Essex Street, Strand, London WC2R 3JF
  - Built 1884-1885 by architect H. Cowell Boyes for publishers Messrs. Seeley & Co.
    (The Portfolio art magazine); published in The Builder, 16 May 1885.
  - Current ground/basement occupier: Temple Brew House (microbrewery pub).
  - Architectural style: Late Victorian Queen Anne Revival / Old English commercial
    townhouse in red brick and warm stone patterned to echo half-timbering, with a
    dark timber & granite Victorian pub shopfront, four main storeys plus gabled
    attic floor, twin shaped Dutch/Flemish gables, steep slate roof, dormers, and
    tall brick chimney stacks with terracotta pots.
"""
from __future__ import annotations

from math import atan2
from shapely.geometry import Polygon

from refined_buildings.common import ArchMesh


def _edge_params(edge: dict) -> tuple[float, float, float, float, float, float, float]:
    ox, oy = edge['p0']
    dx, dy = edge['dir']
    nx, ny = edge['normal']
    return float(ox), float(oy), float(dx), float(dy), float(nx), float(ny), float(edge['length'])


def _build_shaped_gable(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    uc: float, width: float, z_base: float, z_peak: float,
    brick_m: str = 'brick_red',
    stone_m: str = 'stone_warm',
    frame_m: str = 'ivory',
    glass_m: str = 'pane',
) -> None:
    """Build a Victorian Queen Anne / Flemish stepped & pedimented gable on the street eave."""
    hw = width * 0.5
    h_tot = z_peak - z_base
    if h_tot < 1.2 or width < 2.2:
        return

    # 4 stepped courses forming a Dutch/Flemish gable silhouette with stone coping shoulders
    tiers = [
        (0.00, 0.34, 1.00),
        (0.34, 0.62, 0.80),
        (0.62, 0.84, 0.54),
        (0.84, 1.00, 0.28),
    ]
    for f0, f1, wf in tiers:
        za = z_base + h_tot * f0
        zb = z_base + h_tot * f1
        tw = hw * wf
        # Main red brick gable wall
        mesh.box_local(brick_m, ox, oy, dx, dy, nx, ny, uc - tw, uc + tw, -0.42, 0.04, za, zb)
        # Warm stone vertical edge coping strips & horizontal shoulder copings
        mesh.box_local(stone_m, ox, oy, dx, dy, nx, ny, uc - tw - 0.08, uc - tw + 0.14, -0.44, 0.10, za, zb + 0.08)
        mesh.box_local(stone_m, ox, oy, dx, dy, nx, ny, uc + tw - 0.14, uc + tw + 0.08, -0.44, 0.10, za, zb + 0.08)
        # Stepped coping cap at top of each tier
        mesh.box_local(stone_m, ox, oy, dx, dy, nx, ny, uc - tw - 0.10, uc + tw + 0.10, -0.45, 0.13, zb, zb + 0.10)

    # Half-timbered stone cross-framing inside gable tympanum
    z_mid = z_base + h_tot * 0.58
    mesh.box_local(stone_m, ox, oy, dx, dy, nx, ny, uc - hw * 0.78, uc + hw * 0.78, -0.02, 0.08, z_mid - 0.07, z_mid + 0.07)
    mesh.box_local(stone_m, ox, oy, dx, dy, nx, ny, uc - 0.08, uc + 0.08, -0.02, 0.08, z_mid + 0.05, z_peak - 0.12)

    # Pedimented cap & spherical stone finial at gable apex
    mesh.box_local(stone_m, ox, oy, dx, dy, nx, ny, uc - hw * 0.34, uc + hw * 0.34, -0.46, 0.15, z_peak, z_peak + 0.16)
    mesh.box_local(stone_m, ox, oy, dx, dy, nx, ny, uc - 0.14, uc + 0.14, -0.26, 0.02, z_peak + 0.16, z_peak + 0.44)
    # Finial orb (approximated with stepped octagonal cylinder)
    fx = ox + uc * dx - 0.12 * nx
    fy = oy + uc * dy - 0.12 * ny
    mesh.cylinder(stone_m, fx, fy, z_peak + 0.44, 0.15, 0.15, 0.24, n=8)
    mesh.cylinder(stone_m, fx, fy, z_peak + 0.68, 0.12, 0.02, 0.14, n=8)

    # Recessed attic window centered in the lower half of the gable
    win_hw = min(hw * 0.44, 0.85)
    mesh.recessed_window(
        ox, oy, dx, dy, nx, ny,
        uc - win_hw, uc + win_hw,
        z_base + 0.28, z_base + min(h_tot * 0.52, 1.75),
        reveal_m=stone_m, frame_m=frame_m, glass_m=glass_m,
        sill_m=stone_m, lintel_m=stone_m,
        recess=0.20, mullions=1, transoms=1,
        sill_proj=0.14, lintel_h=0.18, lintel_proj=0.10,
        keystone=True, pediment='cornice',
    )


def _build_pub_lantern(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u: float, z: float,
) -> None:
    """Build a Victorian wrought-iron bracket and warm glowing pub lantern."""
    # Wall plate & horizontal bracket arm
    mesh.box_local('iron', ox, oy, dx, dy, nx, ny, u - 0.06, u + 0.06, 0.0, 0.05, z - 0.22, z + 0.18)
    mesh.box_local('iron', ox, oy, dx, dy, nx, ny, u - 0.025, u + 0.025, 0.04, 0.56, z + 0.06, z + 0.11)
    # Diagonal scroll strut
    mesh.box_local('iron', ox, oy, dx, dy, nx, ny, u - 0.02, u + 0.02, 0.04, 0.36, z - 0.16, z - 0.11)
    # Lantern housing
    lx = ox + u * dx + 0.50 * nx
    ly = oy + u * dy + 0.50 * ny
    mesh.cylinder('bronze', lx, ly, z - 0.32, 0.05, 0.14, 0.08, n=6)
    mesh.cylinder('lamp_glow', lx, ly, z - 0.24, 0.13, 0.16, 0.28, n=6)
    mesh.cylinder('bronze', lx, ly, z + 0.04, 0.19, 0.04, 0.16, n=6)


def _build_essex_street_facade(
    mesh: ArchMesh,
    edge: dict,
    z_base: float,
    floor_zs: list[float],
    z_eave: float,
    z_ridge: float,
) -> None:
    """Primary West facade facing Essex Street (15.1m wide, sloping down N->S).

    Features H. Cowell Boyes's 1884-85 red brick and warm stone facade patterned to
    echo half-timbering, above the Temple Brew House Victorian pub shopfront.
    """
    ox, oy, dx, dy, nx, ny, L = _edge_params(edge)
    z_g0 = float(edge['z_ground_0'])
    z_g1 = float(edge['z_ground_1'])
    z_gf, z_f1, z_f2, z_f3 = floor_zs

    # 1. Sloped dark granite plinth & basement zone (covers entire street slope cleanly)
    mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, 0.0, L, -0.05, 0.11, z_base, z_gf + 0.10)
    # Molded stone plinth capping band at ground-floor sill level
    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, 0.04, L - 0.04, -0.02, 0.15, z_gf + 0.08, z_gf + 0.24)

    # 2. 4-bay structural layout along 15.1m frontage
    #    Bay 0 (north, u=0.55..3.65): Arched stone entrance portal to 46 Essex Street + upper offices
    #    Bay 1-3 (u=3.65..14.55): Temple Brew House traditional 3-bay Victorian dark timber pub frontage
    bay_edges = [0.55, 3.85, 7.45, 11.05, L - 0.55]

    # Ground floor stone rusticated piers between bays
    pier_us = [0.30, 3.85, 7.45, 11.05, L - 0.30]
    for i, pu in enumerate(pier_us):
        pw = 0.52 if i in (0, 4) else 0.42
        mesh.pilaster(
            ox, oy, dx, dy, nx, ny,
            uc=pu, z0=z_gf + 0.22, z1=z_f1 - 0.05,
            width=pw, proj=0.22, m='stone_warm', base_h=0.45, cap_h=0.38,
        )
        # Rustication grooves / dark granite base blocks on piers
        mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, pu - pw * 0.54, pu + pw * 0.54, 0.0, 0.26, z_base, z_gf + 0.68)

    # Bay 0 (North): Recessed arched stone entrance doorway for 46 Essex Street
    u0, u1 = bay_edges[0] + 0.24, bay_edges[1] - 0.28
    um = 0.5 * (u0 + u1)
    # Deep doorway recess & paneled dark timber double door
    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u0 - 0.10, u1 + 0.10, -0.45, 0.12, z_gf + 0.10, z_f1 - 0.24)
    mesh.box_local('timber_dark', ox, oy, dx, dy, nx, ny, u0 + 0.18, u1 - 0.18, -0.42, -0.26, z_gf + 0.12, z_gf + 2.45)
    # Recessed glazed fanlight above entrance door
    mesh.box_local('window_warm', ox, oy, dx, dy, nx, ny, u0 + 0.20, u1 - 0.20, -0.38, -0.24, z_gf + 2.52, z_f1 - 0.50)
    mesh.box_local('ivory', ox, oy, dx, dy, nx, ny, u0 + 0.16, u1 - 0.16, -0.32, -0.20, z_gf + 2.44, z_gf + 2.54)
    mesh.box_local('ivory', ox, oy, dx, dy, nx, ny, um - 0.03, um + 0.03, -0.32, -0.20, z_gf + 2.52, z_f1 - 0.50)
    # Stepped arch hood & keystone
    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u0 - 0.12, u1 + 0.12, 0.0, 0.20, z_f1 - 0.46, z_f1 - 0.22)
    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, um - 0.16, um + 0.16, 0.0, 0.26, z_f1 - 0.50, z_f1 - 0.14)
    # Entrance step
    mesh.box_local('stone', ox, oy, dx, dy, nx, ny, u0, u1, 0.0, 0.36, z_base, z_gf + 0.10)

    # Bays 1-3: Temple Brew House traditional Victorian pub shopfront
    pub_u0 = bay_edges[1] + 0.22
    pub_u1 = bay_edges[4] - 0.22
    # Continuous dark painted timber fascia signboard with gold trim
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, pub_u0 - 0.24, pub_u1 + 0.24, -0.02, 0.24, z_f1 - 0.62, z_f1 - 0.04)
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, pub_u0 - 0.10, pub_u1 + 0.10, 0.22, 0.26, z_f1 - 0.54, z_f1 - 0.50)
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, pub_u0 - 0.10, pub_u1 + 0.10, 0.22, 0.26, z_f1 - 0.16, z_f1 - 0.12)
    # Projecting pub fascia cornice
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, pub_u0 - 0.18, pub_u1 + 0.18, z_f1 - 0.06, m='shopfront_dark', height=0.22, proj=0.34, steps=2)

    for b_idx in range(1, 4):
        bu0 = bay_edges[b_idx] + 0.24
        bu1 = bay_edges[b_idx + 1] - 0.24
        bw = bu1 - bu0
        # Dark timber stallriser below pub windows
        mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, bu0, bu1, -0.04, 0.14, z_gf + 0.20, z_gf + 0.96)
        # Raised timber wainscot panel on stallriser
        mesh.box_local('timber_dark', ox, oy, dx, dy, nx, ny, bu0 + 0.18, bu1 - 0.18, 0.12, 0.17, z_gf + 0.34, z_gf + 0.84)
        # Molded sill above stallriser
        mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, bu0 - 0.04, bu1 + 0.04, 0.0, 0.20, z_gf + 0.95, z_gf + 1.05)

        if b_idx == 2:
            # Central pub entrance bay (recessed double pub doors + flanking glazed sidelights)
            door_w = min(1.38, bw * 0.48)
            bm = 0.5 * (bu0 + bu1)
            mesh.box_local('timber_dark', ox, oy, dx, dy, nx, ny, bm - door_w * 0.5, bm + door_w * 0.5, -0.38, -0.22, z_gf + 0.22, z_gf + 2.38)
            mesh.box_local('window_warm', ox, oy, dx, dy, nx, ny, bm - door_w * 0.42, bm - 0.06, -0.24, -0.18, z_gf + 1.15, z_gf + 2.24)
            mesh.box_local('window_warm', ox, oy, dx, dy, nx, ny, bm + 0.06, bm + door_w * 0.42, -0.24, -0.18, z_gf + 1.15, z_gf + 2.24)
            # Upper transom lights across bay
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny,
                bu0 + 0.04, bu1 - 0.04, z_gf + 2.42, z_f1 - 0.66,
                reveal_m='shopfront_dark', frame_m='timber_dark', glass_m='window_warm',
                sill_m='shopfront_dark', lintel_m='shopfront_dark',
                recess=0.22, mullions=3, transoms=0, sill_proj=0.08, lintel_h=0.06, lintel_proj=0.08,
            )
            # Sidelights
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny,
                bu0 + 0.04, bm - door_w * 0.5 - 0.04, z_gf + 1.05, z_gf + 2.40,
                reveal_m='shopfront_dark', frame_m='timber_dark', glass_m='window_warm',
                sill_m='shopfront_dark', lintel_m='shopfront_dark',
                recess=0.22, mullions=0, transoms=1, sill_proj=0.0, lintel_h=0.0, lintel_proj=0.0,
            )
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny,
                bm + door_w * 0.5 + 0.04, bu1 - 0.04, z_gf + 1.05, z_gf + 2.40,
                reveal_m='shopfront_dark', frame_m='timber_dark', glass_m='window_warm',
                sill_m='shopfront_dark', lintel_m='shopfront_dark',
                recess=0.22, mullions=0, transoms=1, sill_proj=0.0, lintel_h=0.0, lintel_proj=0.0,
            )
        else:
            # Multi-pane warm-lit Victorian pub bow/casement window
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny,
                bu0 + 0.04, bu1 - 0.04, z_gf + 1.05, z_f1 - 0.66,
                reveal_m='shopfront_dark', frame_m='timber_dark', glass_m='window_warm',
                sill_m='shopfront_dark', lintel_m='shopfront_dark',
                recess=0.20, mullions=2, transoms=1, sill_proj=0.06, lintel_h=0.06, lintel_proj=0.08,
            )

        # Basement lightwell grilles & wrought-iron railings on the lower (south) sloped sidewalk
        u_mid = 0.5 * (bu0 + bu1)
        z_local_ground = z_g0 + (z_g1 - z_g0) * (u_mid / L)
        if z_gf - z_local_ground > 0.65:
            # Basement brewpub window peeking above sloped Essex Street pavement
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny,
                bu0 + 0.25, bu1 - 0.25, z_local_ground + 0.12, z_gf + 0.04,
                reveal_m='granite_dark', frame_m='iron', glass_m='window_warm',
                sill_m='granite_dark', lintel_m='granite_dark',
                recess=0.18, mullions=2, transoms=0, sill_proj=0.08, lintel_h=0.08, lintel_proj=0.06,
            )
            # Low cast-iron railing guarding the basement lightwell
            mesh.box_local('iron', ox, oy, dx, dy, nx, ny, bu0 + 0.10, bu1 - 0.10, 0.28, 0.33, z_local_ground + 0.82, z_local_ground + 0.87)
            for k in range(7):
                ru = bu0 + 0.14 + (bw - 0.28) * k / 6.0
                mesh.box_local('iron', ox, oy, dx, dy, nx, ny, ru - 0.015, ru + 0.015, 0.29, 0.32, z_local_ground - 0.05, z_local_ground + 0.85)

    # Victorian pub wall lanterns mounted on piers flanking the brewpub entrance
    for lu in (3.85, 7.45, 11.05):
        _build_pub_lantern(mesh, ox, oy, dx, dy, nx, ny, lu, z_f1 - 0.90)

    # 3. Bold Stone First-Floor String Course / Belt Course
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.12, L - 0.12, z_f1 + 0.02, m='stone_warm', height=0.34, proj=0.28, steps=2)

    # 4. Upper Storeys (1st, 2nd, 3rd floors): Red Brick + Signature Stone "Half-Timbered" Patterning
    #    Vertical stone framing strips along pier lines (creating Boyes's vertical timber-like bays)
    for pu in pier_us:
        sw = 0.34 if pu in (pier_us[0], pier_us[-1]) else 0.28
        mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, pu - sw * 0.5, pu + sw * 0.5, -0.02, 0.09, z_f1 + 0.34, z_eave)

    #    Horizontal stone string courses & sill bands (completing the half-timbered grid)
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.12, L - 0.12, z_f2 - 0.08, m='stone_warm', height=0.24, proj=0.20, steps=2)
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.12, L - 0.12, z_f3 - 0.08, m='stone_warm', height=0.24, proj=0.20, steps=2)

    #    1st Floor (Piano Nobile): Two projecting stone-framed canted/shallow bay windows in bays 1 & 2,
    #    and tall mullioned-and-transomed Queen Anne windows in bays 0 & 3
    for b_idx in range(4):
        bu0 = bay_edges[b_idx] + 0.36
        bu1 = bay_edges[b_idx + 1] - 0.36
        bm = 0.5 * (bu0 + bu1)

        # --- 1st Floor (z_f1 .. z_f2) ---
        if b_idx in (1, 2):
            # Shallow projecting Victorian stone/brick oriel bay window on molded corbels
            proj_d = 0.42
            # Corbelled stone base brackets
            mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, bu0 - 0.10, bu1 + 0.10, 0.0, proj_d + 0.06, z_f1 + 0.42, z_f1 + 0.64)
            mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, bu0 + 0.05, bu1 - 0.05, 0.0, proj_d * 0.72, z_f1 + 0.26, z_f1 + 0.42)
            # Apron wall under bay window (brick panel framed in stone)
            mesh.box_local('brick_red', ox, oy, dx, dy, nx, ny, bu0 - 0.04, bu1 + 0.04, 0.0, proj_d, z_f1 + 0.64, z_f1 + 1.18)
            mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, bu0 - 0.06, bu0 + 0.12, 0.0, proj_d + 0.03, z_f1 + 0.64, z_f2 - 0.12)
            mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, bu1 - 0.12, bu1 + 0.06, 0.0, proj_d + 0.03, z_f1 + 0.64, z_f2 - 0.12)
            # Stone sill & lintel of bay
            mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, bu0 - 0.10, bu1 + 0.10, 0.0, proj_d + 0.08, z_f1 + 1.16, z_f1 + 1.30)
            mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, bu0 - 0.12, bu1 + 0.12, 0.0, proj_d + 0.12, z_f2 - 0.34, z_f2 - 0.06)
            # Bay window glazing + stone mullions + transom bar
            mesh.box_local('window_warm' if b_idx == 1 else 'pane', ox, oy, dx, dy, nx, ny, bu0 + 0.12, bu1 - 0.12, proj_d - 0.14, proj_d - 0.06, z_f1 + 1.30, z_f2 - 0.34)
            # 2 stone mullions & 1 stone transom creating 6-light Victorian casement bay
            for k in (1, 2):
                um_k = bu0 + (bu1 - bu0) * k / 3.0
                mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, um_k - 0.055, um_k + 0.055, proj_d - 0.12, proj_d + 0.04, z_f1 + 1.30, z_f2 - 0.34)
            z_tr = z_f1 + 1.30 + (z_f2 - 0.34 - (z_f1 + 1.30)) * 0.68
            mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, bu0 + 0.06, bu1 - 0.06, proj_d - 0.12, proj_d + 0.04, z_tr - 0.055, z_tr + 0.055)
            # Fine ivory casement sub-frames
            mesh.box_local('ivory', ox, oy, dx, dy, nx, ny, bu0 + 0.12, bu1 - 0.12, proj_d - 0.08, proj_d - 0.02, z_f1 + 1.30, z_f1 + 1.36)
            mesh.box_local('ivory', ox, oy, dx, dy, nx, ny, bu0 + 0.12, bu1 - 0.12, proj_d - 0.08, proj_d - 0.02, z_f2 - 0.40, z_f2 - 0.34)
        else:
            # Outer bays: tall recessed stone-mullioned windows with triangular/cornice hood & stone apron
            mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, bu0 - 0.04, bu1 + 0.04, -0.02, 0.07, z_f1 + 0.56, z_f1 + 0.68)
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny,
                bu0, bu1, z_f1 + 0.88, z_f2 - 0.44,
                reveal_m='stone_warm', frame_m='ivory', glass_m='pane',
                sill_m='stone_warm', lintel_m='stone_warm',
                recess=0.24, mullions=2, transoms=1,
                sill_proj=0.16, lintel_h=0.22, lintel_proj=0.12,
                keystone=True, pediment='cornice',
            )

        # --- 2nd Floor (z_f2 .. z_f3): Paired mullioned windows framed by Boyes's stone half-timber grid ---
        # Decorative vertical stone mullion/post below sill echoing half-timbering
        mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, bm - 0.08, bm + 0.08, -0.02, 0.08, z_f2 + 0.14, z_f2 + 0.72)
        mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, bu0 - 0.14, bu0 - 0.02, -0.02, 0.08, z_f2 + 0.14, z_f3 - 0.08)
        mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, bu1 + 0.02, bu1 + 0.14, -0.02, 0.08, z_f2 + 0.14, z_f3 - 0.08)
        mesh.recessed_window(
            ox, oy, dx, dy, nx, ny,
            bu0, bu1, z_f2 + 0.74, z_f3 - 0.40,
            reveal_m='stone_warm', frame_m='ivory', glass_m='window_warm' if b_idx == 2 else 'pane',
            sill_m='stone_warm', lintel_m='stone_warm',
            recess=0.22, mullions=2, transoms=1,
            sill_proj=0.15, lintel_h=0.20, lintel_proj=0.10,
            keystone=True, pediment='cornice' if b_idx in (0, 3) else None,
        )

        # --- 3rd Floor (z_f3 .. z_eave): Denser stone strapwork / half-timbered panels + casement windows ---
        mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, bu0 - 0.14, bu0 - 0.02, -0.02, 0.08, z_f3 + 0.14, z_eave - 0.36)
        mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, bu1 + 0.02, bu1 + 0.14, -0.02, 0.08, z_f3 + 0.14, z_eave - 0.36)
        mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, bm - 0.07, bm + 0.07, -0.02, 0.08, z_f3 + 0.14, z_f3 + 0.66)
        mesh.recessed_window(
            ox, oy, dx, dy, nx, ny,
            bu0 + 0.08, bu1 - 0.08, z_f3 + 0.66, z_eave - 0.52,
            reveal_m='stone_warm', frame_m='ivory', glass_m='pane',
            sill_m='stone_warm', lintel_m='stone_warm',
            recess=0.20, mullions=2, transoms=1,
            sill_proj=0.13, lintel_h=0.18, lintel_proj=0.09,
            keystone=False,
        )

    # 5. Stepped Main Eaves Cornice with Dentils
    mesh.cornice_band(
        ox, oy, dx, dy, nx, ny, 0.12, L - 0.12, z_eave - 0.42,
        m='stone_warm', height=0.44, proj=0.38, steps=3, dentils=True,
    )

    # 6. Twin Queen Anne / Flemish Shaped Gables + Central Lead Dormer on the Roofline
    #    Left gable over bays 0-1, right gable over bays 2-3, dormer nestled between
    _build_shaped_gable(
        mesh, ox, oy, dx, dy, nx, ny,
        uc=3.85, width=4.60, z_base=z_eave, z_peak=z_ridge + 0.25,
    )
    _build_shaped_gable(
        mesh, ox, oy, dx, dy, nx, ny,
        uc=11.05, width=4.60, z_base=z_eave, z_peak=z_ridge + 0.25,
    )
    # Central lead-cheeked dormer window between the twin gables
    mesh.dormer_window(
        ox, oy, dx, dy, nx, ny,
        uc=7.45, z0=z_eave + 0.55, width=1.45, height=1.70, depth=1.55,
        cheek_m='lead', frame_m='ivory', glass_m='pane', roof_m='lead',
    )


def _build_devereux_rear_facade(
    mesh: ArchMesh,
    edge: dict,
    z_base: float,
    floor_zs: list[float],
    z_eave: float,
) -> None:
    """Exposed East rear / courtyard elevation facing Devereux Court (14.6m wide).

    London stock brick with red brick quoins/bands, projecting stair/service bay,
    deeply recessed Victorian sash windows, stone sills/lintels, and roof dormers.
    """
    ox, oy, dx, dy, nx, ny, L = _edge_params(edge)
    z_gf, z_f1, z_f2, z_f3 = floor_zs

    # Clean London stock brick cladding panel over the east wall (contrasting with red-brick street front)
    mesh.box_local('stock', ox, oy, dx, dy, nx, ny, 0.10, L - 0.10, -0.06, 0.02, z_gf, z_eave)
    # Dark granite / stone base plinth
    mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, 0.0, L, -0.04, 0.08, z_base, z_gf + 0.15)
    # Red brick horizontal string courses matching floor levels
    for z_band in (z_f1, z_f2, z_f3):
        mesh.box_local('brick_red', ox, oy, dx, dy, nx, ny, 0.08, L - 0.08, -0.02, 0.08, z_band - 0.10, z_band + 0.14)

    # 4 regular rear window bays (u = 1.0 .. L-1.0)
    n_bays = 4
    margin = 1.15
    pitch = (L - 2.0 * margin) / n_bays
    for b_idx in range(n_bays):
        uc = margin + (b_idx + 0.5) * pitch
        hw = min(0.82, pitch * 0.28)

        # Ground floor rear service/pub courtyard windows (or rear fire/delivery door in bay 0)
        if b_idx == 0:
            mesh.box_local('timber_dark', ox, oy, dx, dy, nx, ny, uc - 0.65, uc + 0.65, -0.22, -0.04, z_gf + 0.10, z_gf + 2.45)
            mesh.box_local('stone', ox, oy, dx, dy, nx, ny, uc - 0.78, uc + 0.78, -0.04, 0.10, z_gf + 2.45, z_gf + 2.68)
        else:
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny,
                uc - hw, uc + hw, z_gf + 0.85, z_f1 - 0.55,
                reveal_m='brick_red', frame_m='ivory', glass_m='window_warm' if b_idx == 2 else 'pane',
                sill_m='stone', lintel_m='brick_red',
                recess=0.20, mullions=1, transoms=1, sill_proj=0.12, lintel_h=0.20, lintel_proj=0.06,
            )

        # 1st, 2nd, 3rd floor rear sash windows
        storey_specs = [
            (z_f1 + 0.82, z_f2 - 0.48, 1, 2),
            (z_f2 + 0.76, z_f3 - 0.44, 1, 1),
            (z_f3 + 0.68, z_eave - 0.52, 1, 1),
        ]
        for za, zb, muls, trs in storey_specs:
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny,
                uc - hw, uc + hw, za, zb,
                reveal_m='brick_red', frame_m='ivory', glass_m='pane',
                sill_m='stone', lintel_m='stone',
                recess=0.20, mullions=muls, transoms=trs,
                sill_proj=0.12, lintel_h=0.18, lintel_proj=0.07,
            )

        # Rear roof dormers on the east mansard slope (bays 1 and 2)
        if b_idx in (1, 2):
            mesh.dormer_window(
                ox, oy, dx, dy, nx, ny,
                uc=uc, z0=z_eave + 0.48, width=1.30, height=1.55, depth=1.50,
                cheek_m='lead', frame_m='ivory', glass_m='pane', roof_m='lead',
            )

    # Rear stone eaves cornice (modest, no dentils)
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.12, L - 0.12, z_eave - 0.30, m='stone', height=0.30, proj=0.22, steps=2)


def build_refined(spec: dict) -> list:
    """Construct the high-detail 3D mesh for 46-48 Essex Street (Temple Brew House)."""
    mesh = ArchMesh(spec['label'])

    poly_data = spec['polygons'][0]
    poly = Polygon(poly_data['exterior'], poly_data.get('interiors', []))
    edges = poly_data['edges']

    # Vertical levels grounded cleanly below z_ground_min and matched to LiDAR p75 (~28.37m)
    z_base = float(spec['z_ground_min']) - 0.60   # 9.32m (below lowest pavement on sloped Essex Street)
    z_gf = 11.65                                   # Ground floor datum (above north pavement 11.54m)
    z_f1 = 15.45                                   # 1st floor (3.80m ground floor pub/shopfront height)
    z_f2 = 19.05                                   # 2nd floor (3.60m piano nobile)
    z_f3 = 22.35                                   # 3rd floor (3.30m)
    z_eave = 25.35                                 # Main eaves cornice (3.00m 3rd floor)
    z_ridge = 28.45                                # Steep slate mansard/attic top (matches lidar_p75=28.37m)
    floor_zs = [z_gf, z_f1, z_f2, z_f3]

    # 1. Main Structural Core: Red brick shell extruded cleanly from z_base to z_eave
    #    (Party walls stay completely clean red brick with no windows or protruding mouldings)
    mesh.extrude_polygon_walls('brick_red', poly, z_base, z_eave)

    # 2. Articulated Facades on non-party-wall edges
    for edge in edges:
        if edge.get('is_party_wall'):
            # Clean inward party-wall parapet wall rising slightly above eaves (no outward protrusion)
            ox, oy, dx, dy, nx, ny, L = _edge_params(edge)
            mesh.box_local('brick_red', ox, oy, dx, dy, nx, ny, 0.0, L, -0.38, 0.0, z_eave, z_eave + 1.05)
            mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, 0.0, L, -0.40, 0.0, z_eave + 1.05, z_eave + 1.18)
            continue

        street = edge.get('nearest_street', '')
        if street == 'Essex Street':
            _build_essex_street_facade(mesh, edge, z_base, floor_zs, z_eave, z_ridge)
        else:
            _build_devereux_rear_facade(mesh, edge, z_base, floor_zs, z_eave)

    # 3. Steep Victorian Dark Slate Mansard Roof + Lead Flat Top
    inner_poly = mesh.mansard_roof(
        poly,
        z_eave=z_eave,
        z_top=z_ridge,
        inset=1.65,
        slope_m='slate_dark',
        cap_m='lead',
        parapet_m='stone_warm',
        parapet_h=0.55,
    )

    # 4. Rooftop Architectural Details: Glazed Skylight Lantern & Tall Victorian Brick Chimney Stacks
    #    Compute building main orientation from Essex Street edge
    west_edge = next((e for e in edges if e.get('nearest_street') == 'Essex Street'), edges[0])
    ang = atan2(west_edge['dir'][1], west_edge['dir'][0])

    cx, cy = inner_poly.centroid.x, inner_poly.centroid.y

    # Central pitched/stepped glazed rooftop skylight lantern
    mesh.block('lead', cx, cy, z_ridge, 3.6, 2.0, 0.35, ang)
    mesh.block('skylight', cx, cy, z_ridge + 0.35, 3.2, 1.65, 0.42, ang, top='skylight')
    mesh.block('lead', cx, cy, z_ridge + 0.77, 3.3, 0.14, 0.10, ang)

    # Two tall Victorian red-brick chimney stacks with stone caps & terracotta pots
    # positioned safely inside the north and south party-wall ends
    party_edges = [e for e in edges if e.get('is_party_wall')]
    for pe in party_edges:
        ox, oy, dx, dy, nx, ny, L = _edge_params(pe)
        # Place chimney stack inset 0.85m inward from party wall, centered along its width
        ch_x = ox + 0.48 * L * dx - 0.85 * nx
        ch_y = oy + 0.48 * L * dy - 0.85 * ny
        ch_ang = atan2(dy, dx)
        mesh.chimney_stack(
            ch_x, ch_y, z_eave + 1.0,
            l=2.30, w=0.82, h=3.20, ang=ch_ang,
            body_m='brick_red', cap_m='stone_warm', pot_m='terracotta', n_pots=4,
        )

    return mesh.to_payload()
