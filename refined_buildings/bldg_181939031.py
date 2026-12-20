"""Refined architectural 3D model for Building #65 (OSM 181939031): 14 Kingsway (Canada House).

Real-world & site profile:
- Location: East side of Kingsway near Portugal Street, WC2B (clipped northern wing of the
  1915 Trehearne & Norman Portland stone office block continuing 61 Aldwych northwards).
- Footprint: 1272.67 m^2 clipped polygon (south edge at Y ~ 341.81m is a completely flush
  seam against existing R255 61 Aldwych fabric; north edge at Y ~ 382.2..382.7m abuts
  5-storey 20 Kingsway / LSE KSW up to z ~ 42.65m; east-south edges abut LSE fabric).
- Massing & Elevation (8 storeys + setback roof storey, calibrated to EA LiDAR):
  - Foundation base: z_ground_min - 1.50m (15.99m); sidewalk thresholds at edge z_ground + 0.16m.
  - Ground & 1st floors: Dark granite plinth, channelled Portland stone rusticated piers,
    grand central 14 Kingsway arched entrance portal with bronze vestibule & canopy,
    secondary southern portal, and bronze-framed commercial shopfronts.
  - 2nd-5th floors: 4-storey giant-order fluted Portland stone pilasters, true pierced-wall
    recessed multi-pane office windows, piano-nobile pediments & cast-iron Juliet railings.
  - Main cornice & 6th-floor attic: Stepped dentil cornice, attic pilasters & recessed windows,
    stone balustraded parapet coping at z = 44.35m (matching Kingsway LiDAR edge ~44.3m).
  - 7th-floor slate mansard: Steep Welsh slate slopes (inset 3.0m West, 1.8m East; flush on
    South & North seams) with alternating pedimented/bow-headed lead dormers, lead deck at
    z = 48.70m (matching LiDAR terrace ~48.7m).
  - Setback 8th-floor penthouse & roof pavilion: Glazed/stone setback office storey to
    z = 51.85m / coping 52.10m (matching lidar_p50=51.08m .. lidar_p75=52.24m), topped by
    central acoustic-louvred HVAC plant, glazed skylight monitor, and party-wall chimney
    stacks reaching z = 53.25m (matching lidar_p95=53.32m).
"""
from __future__ import annotations

from math import atan2, hypot
from typing import Sequence
import shapely as sh
import shapely.geometry as sg

from refined_buildings.common import ArchMesh


def _edge_frame(edge: dict) -> tuple[float, float, float, float, float, float, float]:
    ox, oy = edge['p0']
    dx, dy = edge['dir']
    nx, ny = edge['normal']
    return float(ox), float(oy), float(dx), float(dy), float(nx), float(ny), float(edge['length'])


def _ground_at(edge: dict, u: float) -> float:
    L = max(1e-6, float(edge['length']))
    t = max(0.0, min(1.0, u / L))
    return float(edge['z_ground_0']) * (1.0 - t) + float(edge['z_ground_1']) * t


def _cornice_clipped(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z: float,
    m: str = 'trim',
    height: float = 0.62,
    proj: float = 0.56,
    steps: int = 3,
    dentils: bool = False,
    ext_start: float = 0.0,
    ext_end: float = 0.0,
) -> None:
    """Stepped classical cornice with explicit end extensions (0.0 at party seams)."""
    for k in range(steps):
        t0 = k / steps
        t1 = (k + 1) / steps
        p = proj * (0.35 + 0.65 * t1)
        e0 = p * ext_start
        e1 = p * ext_end
        mesh.box_local(
            m, ox, oy, dx, dy, nx, ny,
            u0 - e0, u1 + e1,
            -0.04, p,
            z + height * t0, z + height * t1,
        )
    if dentils and (u1 - u0) > 1.8:
        pitch = 0.42
        n = int((u1 - u0 - 0.30) / pitch)
        start = u0 + 0.5 * ((u1 - u0) - n * pitch)
        for i in range(n):
            ud = start + (i + 0.5) * pitch
            mesh.box_local(
                m, ox, oy, dx, dy, nx, ny,
                ud - 0.075, ud + 0.075,
                -0.01, proj * 0.52,
                z - 0.16, z + 0.01,
            )


def _add_pierced_storey(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    L: float,
    z_lo: float, z_hi: float,
    z_win_lo: float, z_win_hi: float,
    bays: Sequence[tuple[float, float]],
    wall_m: str = 'stone',
    wall_t: float = 0.46,
    reveal_m: str = 'trim',
    frame_m: str = 'ivory',
    glass_m: str = 'pane',
    sill_m: str = 'trim',
    lintel_m: str = 'trim',
    recess: float = 0.24,
    mullions: int = 2,
    transoms: int = 1,
    sill_proj: float = 0.14,
    lintel_h: float = 0.22,
    lintel_proj: float = 0.09,
    keystone: bool = False,
    pediment: str | None = None,
    balcony: bool = False,
    iron_m: str = 'iron',
    backing_m: str = 'shopfront_dark',
    flush_outer: bool = False,
) -> None:
    """Build a truly pierced masonry storey (piers + spandrels) with recessed 3D windows.

    Guarantees no solid wall face ever sits in front of window glass.
    If flush_outer is True, sills/lintels stay strictly within d <= 0.0 (for party-adjacent upper levels).
    """
    # Lower spandrel band across full length
    if z_win_lo > z_lo + 0.01:
        mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny, 0.0, L, -wall_t, 0.0, z_lo, z_win_lo)
    # Upper spandrel band across full length
    if z_hi > z_win_hi + 0.01:
        mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny, 0.0, L, -wall_t, 0.0, z_win_hi, z_hi)

    # Sort and clamp bays
    clean_bays = sorted((max(0.05, a), min(L - 0.05, b)) for a, b in bays if b - a > 0.35)
    cursor = 0.0
    for u0, u1 in clean_bays:
        if u0 > cursor + 0.01:
            mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny, cursor, u0, -wall_t, 0.0, z_win_lo, z_win_hi)
        # Dark interior backing strictly behind the recessed glass plane
        back_d1 = -recess - 0.02
        if back_d1 > -wall_t + 0.01:
            mesh.box_local(backing_m, ox, oy, dx, dy, nx, ny, u0, u1, -wall_t, back_d1, z_win_lo, z_win_hi)
        # Recessed 3D window inside the open masonry aperture
        win_ox = ox - (0.035 * nx if flush_outer else 0.0)
        win_oy = oy - (0.035 * ny if flush_outer else 0.0)
        mesh.recessed_window(
            win_ox, win_oy, dx, dy, nx, ny,
            u0, u1, z_win_lo, z_win_hi,
            reveal_m=reveal_m,
            frame_m=frame_m,
            glass_m=glass_m,
            sill_m=sill_m,
            lintel_m=lintel_m,
            recess=recess,
            mullions=mullions,
            transoms=transoms,
            sill_proj=0.0 if flush_outer else sill_proj,
            lintel_h=0.0 if flush_outer else lintel_h,
            lintel_proj=0.0 if flush_outer else lintel_proj,
            keystone=False if flush_outer else keystone,
            pediment=None if flush_outer else pediment,
            balcony=False if flush_outer else balcony,
            iron_m=iron_m,
        )
        cursor = u1

    if cursor < L - 0.01:
        mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny, cursor, L, -wall_t, 0.0, z_win_lo, z_win_hi)


def _add_grand_portal(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float,
    z_base: float, z_thresh: float, z_gf_top: float,
    is_primary: bool = True,
) -> None:
    """Build a deep recessed Edwardian Beaux-Arts stone & bronze entrance portal."""
    uc = 0.5 * (u0 + u1)
    w = u1 - u0
    hw = 0.5 * w
    vest_d = 0.85 if is_primary else 0.55

    # Threshold granite steps & floor slab at edge z_ground + 0.16
    mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, u0 - 0.12, u1 + 0.12, -vest_d, 0.24, z_base, z_thresh)
    if is_primary:
        mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, u0 - 0.06, u1 + 0.06, 0.24, 0.52, z_base, z_thresh - 0.06)

    # Vestibule side cheeks & soffit lining (open front, no wall covering doors)
    mesh.box_local('stone_dark', ox, oy, dx, dy, nx, ny, u0, u0 + 0.18, -vest_d, 0.04, z_thresh, z_gf_top - 0.42)
    mesh.box_local('stone_dark', ox, oy, dx, dy, nx, ny, u1 - 0.18, u1, -vest_d, 0.04, z_thresh, z_gf_top - 0.42)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, u0, u1, -vest_d, 0.04, z_gf_top - 0.52, z_gf_top - 0.38)
    # Dark interior backing behind vestibule
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u0, u1, -vest_d - 0.18, -vest_d, z_base, z_gf_top)

    # Recessed bronze double doors & sidelights
    door_z1 = z_thresh + 2.48
    fan_z0 = door_z1 + 0.14
    fan_z1 = z_gf_top - 0.52
    dd = -vest_d + 0.10

    # Bronze perimeter frame & transom bar
    mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, u0 + 0.18, u1 - 0.18, dd, dd + 0.09, door_z1, fan_z0)
    mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, uc - 0.04, uc + 0.04, dd, dd + 0.10, z_thresh, door_z1)
    # Door glazing (warm lobby glow)
    for side in (-1.0, 1.0):
        du0 = uc + (0.05 if side > 0 else -(hw - 0.24))
        du1 = uc + ((hw - 0.24) if side > 0 else -0.05)
        mesh.box_local('window_warm', ox, oy, dx, dy, nx, ny, du0, du1, dd - 0.02, dd + 0.03, z_thresh + 0.48, door_z1 - 0.06)
        mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, du0, du1, dd, dd + 0.08, z_thresh, z_thresh + 0.48)
        # Push bar
        mesh.box_local('gold', ox, oy, dx, dy, nx, ny, du0 + 0.14, du1 - 0.14, dd + 0.06, dd + 0.11, z_thresh + 1.05, z_thresh + 1.11)

    # Glazed fanlight with vertical bronze mullions
    if fan_z1 > fan_z0 + 0.20:
        mesh.box_local('window_warm', ox, oy, dx, dy, nx, ny, u0 + 0.20, u1 - 0.20, dd - 0.02, dd + 0.03, fan_z0, fan_z1)
        for frac in (-0.50, 0.0, 0.50):
            um = uc + frac * (hw - 0.25)
            mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, um - 0.028, um + 0.028, dd + 0.02, dd + 0.08, fan_z0, fan_z1)

    # Moulded stone architrave, projecting keystone, and bronze/glass canopy
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, u0 - 0.16, u1 + 0.16, -0.02, 0.34, z_gf_top - 0.42, z_gf_top - 0.04)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, uc - 0.22, uc + 0.22, 0.0, 0.44, z_gf_top - 0.52, z_gf_top + 0.12)

    if is_primary:
        # Projecting bronze & glass entrance canopy (well within 3m limit: 1.25m projection)
        cz = door_z1 + 0.10
        mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, u0 - 0.22, u1 + 0.22, 0.0, 1.22, cz, cz + 0.18)
        mesh.box_local('skylight', ox, oy, dx, dy, nx, ny, u0 - 0.10, u1 + 0.10, 0.12, 1.12, cz + 0.15, cz + 0.20)
        # Decorative gilded frieze bar on canopy face
        mesh.box_local('gold', ox, oy, dx, dy, nx, ny, u0 - 0.18, u1 + 0.18, 1.20, 1.25, cz + 0.06, cz + 0.12)
        # Flanking classical engaged columns framing the portal
        for side in (-1.0, 1.0):
            ux = uc + side * (hw + 0.22)
            mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, ux - 0.24, ux + 0.24, 0.0, 0.42, z_base, z_thresh + 0.82)
            mesh.box_local('stone', ox, oy, dx, dy, nx, ny, ux - 0.20, ux + 0.20, 0.0, 0.36, z_thresh + 0.82, z_gf_top - 0.38)
            mesh.box_local('trim', ox, oy, dx, dy, nx, ny, ux - 0.26, ux + 0.26, 0.0, 0.44, z_gf_top - 0.38, z_gf_top - 0.04)


def _add_shopfront_bay(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float,
    z_base: float, z_plinth: float, z_gf_top: float,
    glass_m: str = 'glass_clear',
) -> None:
    """Build a recessed Edwardian dark-bronze & granite ground-floor commercial shopfront."""
    recess = 0.26
    z_sf_lo = z_plinth + 0.12
    z_transom = z_gf_top - 1.22
    z_sf_hi = z_gf_top - 0.42

    # Dark granite stallriser & foundation down to z_base
    mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, u0 - 0.04, u1 + 0.04, -0.46, 0.10, z_base, z_plinth)
    mesh.box_local('stone_dark', ox, oy, dx, dy, nx, ny, u0 - 0.04, u1 + 0.04, -0.46, 0.14, z_plinth, z_sf_lo)
    # Interior backing behind shopfront glass
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u0, u1, -0.46, -recess - 0.02, z_sf_lo, z_gf_top)

    # Recessed main shopfront glazing & upper fanlight glazing
    gd = -recess + 0.04
    mesh.box_local(glass_m, ox, oy, dx, dy, nx, ny, u0 + 0.08, u1 - 0.08, gd - 0.03, gd, z_sf_lo + 0.06, z_transom - 0.06)
    mesh.box_local('pane', ox, oy, dx, dy, nx, ny, u0 + 0.08, u1 - 0.08, gd - 0.03, gd, z_transom + 0.14, z_sf_hi - 0.06)

    # Dark bronze perimeter frame, heavy transom fascia & vertical mullions
    fd0, fd1 = gd, gd + 0.08
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u0, u0 + 0.09, -recess, 0.03, z_sf_lo, z_sf_hi)
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u1 - 0.09, u1, -recess, 0.03, z_sf_lo, z_sf_hi)
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u0, u1, -recess, 0.08, z_transom - 0.06, z_transom + 0.16)
    mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, u0, u1, 0.04, 0.14, z_transom - 0.02, z_transom + 0.12)
    w = u1 - u0
    for i in (1, 2):
        um = u0 + w * i / 3.0
        mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, um - 0.028, um + 0.028, fd0, fd1, z_sf_lo + 0.04, z_sf_hi - 0.04)

    # Stone spandrel lintel above shopfront
    mesh.box_local('stone', ox, oy, dx, dy, nx, ny, u0, u1, -0.46, 0.0, z_sf_hi, z_gf_top)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, u0 - 0.04, u1 + 0.04, -0.02, 0.12, z_sf_hi - 0.04, z_sf_hi + 0.12)


def _build_kingsway_segment(
    mesh: ArchMesh,
    edge: dict,
    z_base: float,
    z_levels: dict[str, float],
    n_bays: int,
    portal_bay_idx: int | None,
    primary_portal: bool,
    ext_start: float,
    ext_end: float,
) -> None:
    """Build a monumental Edwardian Beaux-Arts Portland stone facade segment along Kingsway."""
    ox, oy, dx, dy, nx, ny, L = _edge_frame(edge)
    wall_t = 0.46

    z_plinth = z_levels['plinth']
    z_gf = z_levels['gf_top']
    z_f1 = z_levels['f1_top']
    z_f2 = z_levels['f2_top']
    z_f3 = z_levels['f3_top']
    z_f4 = z_levels['f4_top']
    z_f5 = z_levels['f5_top']
    z_corn = z_levels['cornice_top']
    z_eave = z_levels['eave']
    z_parapet = z_levels['parapet_top']

    # Symmetrical bay layout along segment length L
    end_margin = 0.78 if n_bays >= 6 else 0.56
    pitch = (L - 2.0 * end_margin) / n_bays
    bay_centers = [end_margin + (i + 0.5) * pitch for i in range(n_bays)]
    pier_centers = [end_margin + i * pitch for i in range(n_bays + 1)]

    # Ground-floor bay openings (wider for grand portals)
    gf_bays: list[tuple[float, float]] = []
    upper_bays: list[tuple[float, float]] = []
    attic_bays: list[tuple[float, float]] = []
    for i, uc in enumerate(bay_centers):
        hw_gf = min(pitch * 0.39, 1.38 if i == portal_bay_idx else 1.24)
        hw_up = min(pitch * 0.35, 1.14)
        hw_at = min(pitch * 0.31, 0.98)
        gf_bays.append((uc - hw_gf, uc + hw_gf))
        upper_bays.append((uc - hw_up, uc + hw_up))
        attic_bays.append((uc - hw_at, uc + hw_at))

    # 1. Ground Floor: solid piers between bays + portals / shopfronts
    cursor = 0.0
    for i, (u0, u1) in enumerate(gf_bays):
        if u0 > cursor + 0.01:
            # Solid granite plinth + rusticated stone pier
            mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, cursor, u0, -wall_t, 0.14, z_base, z_plinth)
            mesh.box_local('stone', ox, oy, dx, dy, nx, ny, cursor, u0, -wall_t, 0.08, z_plinth, z_gf)
            # Channelled rustication courses on ground piers
            zc = z_plinth + 0.18
            while zc < z_gf - 0.46:
                mesh.box_local('trim', ox, oy, dx, dy, nx, ny, cursor + 0.03, u0 - 0.03, 0.06, 0.15, zc, zc + 0.34)
                zc += 0.48
        if i == portal_bay_idx:
            z_thresh = _ground_at(edge, 0.5 * (u0 + u1)) + 0.16
            _add_grand_portal(mesh, ox, oy, dx, dy, nx, ny, u0, u1, z_base, z_thresh, z_gf, is_primary=primary_portal)
        else:
            _add_shopfront_bay(
                mesh, ox, oy, dx, dy, nx, ny, u0, u1,
                z_base, z_plinth, z_gf,
                glass_m='window_warm' if (i % 3 == 1) else 'glass_clear',
            )
        cursor = u1
    if cursor < L - 0.01:
        mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, cursor, L, -wall_t, 0.14, z_base, z_plinth)
        mesh.box_local('stone', ox, oy, dx, dy, nx, ny, cursor, L, -wall_t, 0.08, z_plinth, z_gf)
        zc = z_plinth + 0.18
        while zc < z_gf - 0.46:
            mesh.box_local('trim', ox, oy, dx, dy, nx, ny, cursor + 0.03, L - 0.03, 0.06, 0.15, zc, zc + 0.34)
            zc += 0.48

    # Ground-floor entablature / string band
    _cornice_clipped(
        mesh, ox, oy, dx, dy, nx, ny, 0.0, L, z_gf - 0.24,
        m='trim', height=0.28, proj=0.24, steps=2, dentils=False,
        ext_start=ext_start, ext_end=ext_end,
    )

    # 2. First Floor (Mezzanine / Rusticated Base)
    _add_pierced_storey(
        mesh, ox, oy, dx, dy, nx, ny, L,
        z_gf, z_f1, z_gf + 0.62, z_f1 - 0.48,
        upper_bays, wall_m='stone', wall_t=wall_t,
        recess=0.24, mullions=2, transoms=1,
        sill_proj=0.14, lintel_h=0.22, lintel_proj=0.10, keystone=True,
    )
    # Heavy 1st-floor belt cornice supporting giant-order pilasters
    _cornice_clipped(
        mesh, ox, oy, dx, dy, nx, ny, 0.0, L, z_f1 - 0.32,
        m='trim', height=0.36, proj=0.32, steps=2, dentils=False,
        ext_start=ext_start, ext_end=ext_end,
    )

    # 3. 2nd to 5th Floors (Giant-Order Portland Stone Shaft)
    storey_specs = [
        (z_f1, z_f2, 'triangular', True,  'pane'),        # 2nd floor piano nobile: pediments + Juliet railings
        (z_f2, z_f3, 'cornice',    False, 'glass_clear'), # 3rd floor
        (z_f3, z_f4, None,         False, 'pane'),        # 4th floor
        (z_f4, z_f5, None,         False, 'glass_clear'), # 5th floor
    ]
    for idx_s, (zs0, zs1, ped, balc, gm) in enumerate(storey_specs):
        _add_pierced_storey(
            mesh, ox, oy, dx, dy, nx, ny, L,
            zs0, zs1, zs0 + 0.62, zs1 - 0.56,
            upper_bays, wall_m='stone', wall_t=wall_t,
            recess=0.24, mullions=2, transoms=1,
            sill_proj=0.14, lintel_h=0.22, lintel_proj=0.10,
            keystone=(idx_s >= 2), pediment=ped, balcony=balc,
            glass_m=gm,
        )
        # Subtle recessed spandrel panel relief between 3rd-5th floor windows
        if idx_s >= 1:
            for u0, u1 in upper_bays:
                mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u0 + 0.06, u1 - 0.06, -0.02, 0.05, zs0 + 0.10, zs0 + 0.44)

    # Giant-order fluted pilasters spanning 2nd-5th floors (z_f1 .. z_f5)
    for pi, pc in enumerate(pier_centers):
        is_end = (pi == 0 or pi == len(pier_centers) - 1)
        is_portal_flank = (portal_bay_idx is not None and pi in (portal_bay_idx, portal_bay_idx + 1))
        pw = 0.68 if (is_end or is_portal_flank) else 0.54
        p_proj = 0.24 if (is_end or is_portal_flank) else 0.19
        # Clamp near seam ends so pilasters never protrude past u < 0 or u > L
        pu0 = max(0.02, pc - pw * 0.5)
        pu1 = min(L - 0.02, pc + pw * 0.5)
        mesh.box_local('stone', ox, oy, dx, dy, nx, ny, pu0, pu1, -0.02, p_proj, z_f1 + 0.04, z_f5)
        # Moulded plinth base & carved Corinthian-style stepped capital
        mesh.box_local('trim', ox, oy, dx, dy, nx, ny, max(0.0, pu0 - 0.06), min(L, pu1 + 0.06), -0.02, p_proj + 0.08, z_f1 + 0.04, z_f1 + 0.58)
        mesh.box_local('trim', ox, oy, dx, dy, nx, ny, max(0.0, pu0 - 0.08), min(L, pu1 + 0.08), -0.02, p_proj + 0.11, z_f5 - 0.52, z_f5)
        # Vertical flute ribs on pilaster face
        if pu1 - pu0 > 0.42:
            for f_off in (-0.12, 0.0, 0.12):
                uf = 0.5 * (pu0 + pu1) + f_off
                mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, uf - 0.022, uf + 0.022, p_proj - 0.01, p_proj + 0.035, z_f1 + 0.64, z_f5 - 0.58)

    # 4. Bold Stepped Classical Main Dentil Cornice (z_f5 .. z_corn)
    _cornice_clipped(
        mesh, ox, oy, dx, dy, nx, ny, 0.0, L, z_f5,
        m='trim', height=(z_corn - z_f5), proj=0.58, steps=3, dentils=True,
        ext_start=ext_start, ext_end=ext_end,
    )
    # Lead weather flashing atop main cornice
    mesh.box_local('lead', ox, oy, dx, dy, nx, ny, 0.0, L, 0.0, 0.60, z_corn, z_corn + 0.06)

    # 5. 6th Floor: Stone Attic Storey (z_corn .. z_eave)
    _add_pierced_storey(
        mesh, ox, oy, dx, dy, nx, ny, L,
        z_corn, z_eave, z_corn + 0.52, z_eave - 0.44,
        attic_bays, wall_m='stone', wall_t=wall_t,
        recess=0.22, mullions=2, transoms=1,
        sill_proj=0.12, lintel_h=0.18, lintel_proj=0.08, keystone=False,
        glass_m='pane',
    )
    # Squat attic piers aligned with giant order
    for pc in pier_centers:
        pu0 = max(0.02, pc - 0.28)
        pu1 = min(L - 0.02, pc + 0.28)
        mesh.box_local('trim', ox, oy, dx, dy, nx, ny, pu0, pu1, -0.02, 0.14, z_corn + 0.06, z_eave)

    # 6. Stone Balustraded Parapet & Coping (z_eave .. z_parapet)
    _cornice_clipped(
        mesh, ox, oy, dx, dy, nx, ny, 0.0, L, z_eave - 0.18,
        m='trim', height=0.24, proj=0.28, steps=2, dentils=False,
        ext_start=ext_start, ext_end=ext_end,
    )
    # Solid stone parapet plinth + coping with open baluster bays over windows
    mesh.box_local('stone', ox, oy, dx, dy, nx, ny, 0.0, L, -0.36, 0.06, z_eave + 0.06, z_eave + 0.26)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, 0.0, L, -0.40, 0.12, z_parapet - 0.16, z_parapet)
    cursor = 0.0
    for u0, u1 in attic_bays:
        # Solid parapet pedestal dies aligned with piers
        mesh.box_local('stone', ox, oy, dx, dy, nx, ny, cursor, u0, -0.36, 0.08, z_eave + 0.26, z_parapet - 0.16)
        # Balusters across bay
        nb = max(4, int((u1 - u0) / 0.34))
        for k in range(nb):
            ub = u0 + (u1 - u0) * (k + 0.5) / nb
            mesh.box_local('trim', ox, oy, dx, dy, nx, ny, ub - 0.055, ub + 0.055, -0.24, 0.02, z_eave + 0.26, z_parapet - 0.16)
        cursor = u1
    if cursor < L - 0.01:
        mesh.box_local('stone', ox, oy, dx, dy, nx, ny, cursor, L, -0.36, 0.08, z_eave + 0.26, z_parapet - 0.16)


def _build_east_rear_segment(
    mesh: ArchMesh,
    edge: dict,
    z_base: float,
    z_levels: dict[str, float],
    n_bays: int,
    has_service_door: bool,
    ext_start: float,
    ext_end: float,
) -> None:
    """Build the clean Edwardian commercial rear courtyard elevation along the East side."""
    ox, oy, dx, dy, nx, ny, L = _edge_frame(edge)
    wall_t = 0.42

    z_plinth = z_levels['plinth']
    z_gf = z_levels['gf_top']
    z_f1 = z_levels['f1_top']
    z_f2 = z_levels['f2_top']
    z_f3 = z_levels['f3_top']
    z_f4 = z_levels['f4_top']
    z_f5 = z_levels['f5_top']
    z_corn = z_levels['cornice_top']
    z_eave = z_levels['eave']
    z_parapet = z_levels['parapet_top']

    end_margin = 0.65 if n_bays >= 3 else 0.38
    pitch = (L - 2.0 * end_margin) / max(1, n_bays)
    bays = [(end_margin + (i + 0.5) * pitch - min(pitch * 0.34, 1.02),
             end_margin + (i + 0.5) * pitch + min(pitch * 0.34, 1.02))
            for i in range(n_bays)]

    # Ground floor: granite plinth + pierced rear windows / service entrance
    mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, 0.0, L, -wall_t, 0.08, z_base, z_plinth)
    if has_service_door and n_bays >= 3:
        door_idx = n_bays // 2
        du0, du1 = bays[door_idx]
        z_th = _ground_at(edge, 0.5 * (du0 + du1)) + 0.16
        # Build pierced ground floor for window bays only; leave service door bay clean
        gf_win_bays = [b for i, b in enumerate(bays) if i != door_idx]
        # Build piers and spandrels manually around both windows and door
        mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, 0.0, L, -wall_t, 0.0, z_gf - 0.52, z_gf)
        cursor = 0.0
        for i, (u0, u1) in enumerate(bays):
            if u0 > cursor + 0.01:
                mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, cursor, u0, -wall_t, 0.0, z_plinth, z_gf - 0.52)
            if i == door_idx:
                mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, u0 - 0.08, u1 + 0.08, -wall_t, 0.16, z_base, z_th)
                mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u0, u1, -wall_t, -0.26, z_th, z_gf - 0.52)
                mesh.box_local('timber_dark', ox, oy, dx, dy, nx, ny, u0 + 0.10, u1 - 0.10, -0.26, -0.14, z_th, z_th + 2.30)
                mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u0, u1, -wall_t, 0.0, z_th + 2.30, z_gf - 0.52)
                mesh.box_local('iron', ox, oy, dx, dy, nx, ny, u0 - 0.12, u1 + 0.12, 0.0, 0.62, z_th + 2.34, z_th + 2.44)
            else:
                mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u0, u1, -wall_t, 0.0, z_plinth, z_plinth + 0.45)
                mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u0, u1, -wall_t, -0.24, z_plinth + 0.45, z_gf - 0.52)
                mesh.recessed_window(
                    ox, oy, dx, dy, nx, ny, u0, u1, z_plinth + 0.45, z_gf - 0.52,
                    recess=0.22, mullions=2, transoms=1,
                    sill_proj=0.10, lintel_h=0.18, lintel_proj=0.06, glass_m='pane',
                )
            cursor = u1
        if cursor < L - 0.01:
            mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, cursor, L, -wall_t, 0.0, z_plinth, z_gf - 0.52)
    else:
        _add_pierced_storey(
            mesh, ox, oy, dx, dy, nx, ny, L,
            z_plinth, z_gf, z_plinth + 0.55, z_gf - 0.52,
            bays, wall_m='stone_warm', wall_t=wall_t,
            recess=0.22, mullions=1 if n_bays == 1 else 2, transoms=1,
            sill_proj=0.10, lintel_h=0.18, lintel_proj=0.06,
            glass_m='pane',
        )

    # Upper floors 1st..5th
    for zs0, zs1 in ((z_gf, z_f1), (z_f1, z_f2), (z_f2, z_f3), (z_f3, z_f4), (z_f4, z_f5)):
        _add_pierced_storey(
            mesh, ox, oy, dx, dy, nx, ny, L,
            zs0, zs1, zs0 + 0.62, zs1 - 0.52,
            bays, wall_m='stone_warm', wall_t=wall_t,
            recess=0.22, mullions=1 if n_bays == 1 else 2, transoms=1,
            sill_proj=0.10, lintel_h=0.18, lintel_proj=0.06,
            glass_m='pane',
        )

    # Rear string courses & cornice
    _cornice_clipped(
        mesh, ox, oy, dx, dy, nx, ny, 0.0, L, z_f1 - 0.24,
        m='trim', height=0.24, proj=0.18, steps=2, dentils=False,
        ext_start=ext_start, ext_end=ext_end,
    )
    _cornice_clipped(
        mesh, ox, oy, dx, dy, nx, ny, 0.0, L, z_f5,
        m='trim', height=(z_corn - z_f5), proj=0.30, steps=2, dentils=False,
        ext_start=ext_start, ext_end=ext_end,
    )

    # 6th-floor attic & solid stone parapet
    _add_pierced_storey(
        mesh, ox, oy, dx, dy, nx, ny, L,
        z_corn, z_eave, z_corn + 0.50, z_eave - 0.42,
        bays, wall_m='stone_warm', wall_t=wall_t,
        recess=0.20, mullions=1 if n_bays == 1 else 2, transoms=1,
        sill_proj=0.08, lintel_h=0.16, lintel_proj=0.05,
        glass_m='pane',
    )
    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, 0.0, L, -0.36, 0.04, z_eave, z_parapet - 0.14)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, 0.0, L, -0.40, 0.08, z_parapet - 0.14, z_parapet)


def _build_north_abutting_wall(
    mesh: ArchMesh,
    edge: dict,
    z_base: float,
    z_levels: dict[str, float],
) -> None:
    """Build North wall (Edge 9): completely flush against 5-storey 20 Kingsway below z=42.75m,
    with flush recessed high-level attic windows above 20 Kingsway's roofline."""
    ox, oy, dx, dy, nx, ny, L = _edge_frame(edge)
    wall_t = 0.42
    z_adj_roof = 42.75
    z_eave = z_levels['eave']
    z_parapet = z_levels['parapet_top']
    z_mansard = z_levels['mansard_top']

    # Flush party masonry below adjacent 20 Kingsway roof (d <= 0.0 strictly)
    mesh.box_local('stock', ox, oy, dx, dy, nx, ny, 0.0, L, -wall_t, 0.0, z_base, z_adj_roof)

    # Exposed upper stone attic band above 20 Kingsway (strictly flush outer face d <= 0.0)
    n_bays = 7
    margin = 3.6
    pitch = (L - 2.0 * margin) / n_bays
    bays = [(margin + (i + 0.5) * pitch - 0.85, margin + (i + 0.5) * pitch + 0.85) for i in range(n_bays)]
    _add_pierced_storey(
        mesh, ox, oy, dx, dy, nx, ny, L,
        z_adj_roof, z_parapet, z_adj_roof + 0.25, z_parapet - 0.35,
        bays, wall_m='stone', wall_t=wall_t,
        recess=0.22, mullions=1, transoms=0,
        glass_m='pane', flush_outer=True,
    )
    # Flush stone gable cheek up to mansard top (trimmed inward 3.0m from West, 1.8m from East)
    mesh.box_local('stone', ox, oy, dx, dy, nx, ny, 1.8, L - 3.0, -wall_t, 0.0, z_parapet, z_mansard)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, 1.8, L - 3.0, -0.44, 0.0, z_mansard, z_mansard + 0.18)


def _add_edwardian_dormer(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    uc: float, z0: float,
    d_front: float,
    width: float = 1.68,
    height: float = 2.05,
    depth: float = 1.85,
    triangular: bool = False,
) -> None:
    """Build a crisp lead-clad Edwardian dormer projecting from the mansard slope."""
    hw = 0.5 * width
    # Dormer cheeks & roof body receding into mansard slope
    mesh.box_local('lead', ox, oy, dx, dy, nx, ny, uc - hw, uc + hw, d_front - depth, d_front, z0, z0 + height, top_m='lead')
    # Alternating shallow triangular pediment or arched/stepped bow cap
    mesh.box_local('lead', ox, oy, dx, dy, nx, ny, uc - hw - 0.09, uc + hw + 0.09, d_front - depth - 0.04, d_front + 0.12, z0 + height, z0 + height + 0.14)
    if triangular:
        mesh.box_local('lead', ox, oy, dx, dy, nx, ny, uc - hw * 0.68, uc + hw * 0.68, d_front - depth, d_front + 0.10, z0 + height + 0.14, z0 + height + 0.32)
        mesh.box_local('lead', ox, oy, dx, dy, nx, ny, uc - hw * 0.34, uc + hw * 0.34, d_front - depth, d_front + 0.08, z0 + height + 0.32, z0 + height + 0.48)
    else:
        mesh.box_local('lead', ox, oy, dx, dy, nx, ny, uc - hw * 0.78, uc + hw * 0.78, d_front - depth, d_front + 0.10, z0 + height + 0.14, z0 + height + 0.28)
    # Recessed dormer window glass + ivory mullions (sitting cleanly in front of dormer front face)
    mesh.box_local('pane', ox, oy, dx, dy, nx, ny, uc - hw + 0.16, uc + hw - 0.16, d_front - 0.01, d_front + 0.05, z0 + 0.16, z0 + height - 0.14)
    mesh.box_local('ivory', ox, oy, dx, dy, nx, ny, uc - 0.025, uc + 0.025, d_front + 0.02, d_front + 0.08, z0 + 0.16, z0 + height - 0.14)
    mesh.box_local('ivory', ox, oy, dx, dy, nx, ny, uc - hw + 0.16, uc + hw - 0.16, d_front + 0.02, d_front + 0.08, z0 + height * 0.50 - 0.025, z0 + height * 0.50 + 0.025)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, uc - hw - 0.04, uc + hw + 0.04, d_front - 0.04, d_front + 0.10, z0 - 0.08, z0 + 0.04)


def _build_roofscape(
    mesh: ArchMesh,
    poly: sg.Polygon,
    edges: list[dict],
    z_levels: dict[str, float],
) -> None:
    """Build watertight mansard roof, setback 8th-floor penthouse, and LiDAR-matched roof plant."""
    z_eave = z_levels['eave']
    z_mansard = z_levels['mansard_top']
    z_pent = z_levels['penthouse_top']
    z_plant = z_levels['plant_top']

    # 1. Watertight sub-roof deck at z_eave across the full polygon (eliminates any concave corner gap)
    mesh.cap_polygon('lead', poly, z_eave)

    # 2. Compute mansard top polygon: inset 3.0m from Kingsway West, 1.8m from East rear,
    #    flush along South (Edge 1), East-South party walls (Edges 2-4), and North (Edge 9).
    e_south = edges[1]
    e_north = edges[9]
    e_west_n = edges[10]
    e_west_s = edges[0]
    e_east_s = edges[7]
    e_east_n = edges[8]

    def _inset_halfplane(edge: dict, inset_m: float) -> sg.Polygon:
        ox, oy, dx, dy, nx, ny, L = _edge_frame(edge)
        # Keep everything on the inward (-normal) side of the line shifted inward by inset_m
        px, py = ox - nx * inset_m, oy - ny * inset_m
        far = 200.0
        pts = [
            (px - dx * far, py - dy * far),
            (px + dx * far, py + dy * far),
            (px + dx * far - nx * far, py + dy * far - ny * far),
            (px - dx * far - nx * far, py - dy * far - ny * far),
        ]
        return sg.Polygon(pts)

    mansard_top = poly
    for e_in, dist in ((e_west_n, 3.0), (e_west_s, 3.0), (e_east_s, 1.8), (e_east_n, 1.8)):
        mansard_top = mansard_top.intersection(_inset_halfplane(e_in, dist))
    if mansard_top.geom_type != 'Polygon':
        mansard_top = max((g for g in mansard_top.geoms if g.geom_type == 'Polygon'), key=lambda g: g.area)
    mansard_top = sh.orient_polygons(mansard_top)

    # Extrude mansard core walls slightly inset from parapet top to mansard deck
    # (prevents coplanar z-fighting with party walls and avoids occluding North attic windows)
    mansard_core = mansard_top.buffer(-0.08, join_style=2)
    if not mansard_core.is_empty:
        mesh.extrude_polygon_walls('slate_dark', mansard_core, z_levels['parapet_top'], z_mansard)
    mesh.cap_polygon('lead', mansard_top, z_mansard)

    # Raised lead/stone coping rim around mansard flat deck
    rim_in = mansard_top.buffer(-0.34, join_style=2)
    if not rim_in.is_empty:
        rim = mansard_top.difference(rim_in)
        mesh.extrude_polygon_walls('lead', rim, z_mansard - 0.02, z_mansard + 0.24)
        mesh.cap_polygon('lead', rim, z_mansard + 0.24)

    # Sloped Welsh slate mansard planes on Kingsway West (Edges 10 & 0) and East Rear (Edges 7 & 8)
    for edge, inset_m, n_dormers in (
        (e_west_n, 3.0, 9),
        (e_west_s, 3.0, 2),
        (e_east_s, 1.8, 5),
        (e_east_n, 1.8, 3),
    ):
        ox, oy, dx, dy, nx, ny, L = _edge_frame(edge)
        p00 = (ox, oy, z_eave)
        p10 = (ox + dx * L, oy + dy * L, z_eave)
        p11 = (ox + dx * L - nx * inset_m, oy + dy * L - ny * inset_m, z_mansard)
        p01 = (ox - nx * inset_m, oy - ny * inset_m, z_mansard)
        mesh.quad('slate', p00, p10, p11, p01)

        # Lead ridge flashing along top of mansard slope
        mesh.box_local('lead', ox, oy, dx, dy, nx, ny, 0.0, L, -inset_m - 0.10, -inset_m + 0.14, z_mansard - 0.05, z_mansard + 0.18)

        # Edwardian lead-clad dormers aligned with facade bays
        end_margin = 0.78 if n_dormers >= 6 else (0.56 if inset_m > 2.5 else 0.65)
        pitch = (L - 2.0 * end_margin) / n_dormers
        z_d0 = z_eave + 1.05
        d_front = -inset_m * ((z_d0 - z_eave) / (z_mansard - z_eave)) + 0.18
        for i in range(n_dormers):
            uc = end_margin + (i + 0.5) * pitch
            _add_edwardian_dormer(
                mesh, ox, oy, dx, dy, nx, ny,
                uc, z_d0, d_front=d_front,
                width=min(1.62, pitch * 0.48),
                height=2.15,
                depth=1.85 if inset_m > 2.5 else 1.30,
                triangular=(i % 2 == 1),
            )

        # Cast-iron mansard terrace railing along Kingsway mansard ridge
        if inset_m > 2.5:
            mesh.box_local('iron', ox, oy, dx, dy, nx, ny, 0.25, L - 0.25, -inset_m - 0.04, -inset_m + 0.04, z_mansard + 0.92, z_mansard + 0.98)
            n_posts = max(3, int(L / 2.2))
            for k in range(n_posts + 1):
                up = 0.25 + (L - 0.50) * k / n_posts
                mesh.box_local('iron', ox, oy, dx, dy, nx, ny, up - 0.025, up + 0.025, -inset_m - 0.03, -inset_m + 0.03, z_mansard + 0.18, z_mansard + 0.95)

    # Flush vertical triangular/trapezoidal gable cheeks closing the mansard slope ends at South & North seams
    # South seam (Edge 1): close West slope triangle from x=39.866..42.866
    sx0, sy0 = e_south['p0']
    sdx, sdy = e_south['dir']
    mesh.face('stone', [
        (sx0, sy0, z_eave),
        (sx0 + sdx * 3.05, sy0 + sdy * 3.05, z_eave),
        (sx0 + sdx * 3.05, sy0 + sdy * 3.05, z_mansard),
    ])
    # North seam (Edge 9): close East & West slope triangles flush at d = 0
    nx0, ny0 = e_north['p0']
    ndx, ndy = e_north['dir']
    nL = float(e_north['length'])
    mesh.face('stone', [
        (nx0, ny0, z_eave),
        (nx0 + ndx * 1.85, ny0 + ndy * 1.85, z_eave),
        (nx0 + ndx * 1.85, ny0 + ndy * 1.85, z_mansard),
    ])
    mesh.face('stone', [
        (nx0 + ndx * (nL - 3.05), ny0 + ndy * (nL - 3.05), z_eave),
        (nx0 + ndx * nL, ny0 + ndy * nL, z_eave),
        (nx0 + ndx * (nL - 3.05), ny0 + ndy * (nL - 3.05), z_mansard),
    ])

    # 3. Setback 8th-Floor Office Penthouse (z_mansard .. z_pent = 51.85m, coping 52.10m)
    #    Matches LiDAR step-up at x ~ 48..69, y ~ 342.4..378.5 (lidar_p50=51.08 .. lidar_p75=52.24)
    pent_box = sg.box(47.8, 342.5, 68.4, 378.2)
    pent_poly = mansard_top.buffer(-0.45, join_style=2).intersection(pent_box)
    if pent_poly.geom_type != 'Polygon':
        pent_poly = max((g for g in pent_poly.geoms if g.geom_type == 'Polygon'), key=lambda g: g.area)
    pent_poly = sh.orient_polygons(pent_poly)

    # Build penthouse with pierced ribbon glazing on West, North & East, solid stone on South
    p_coords = list(pent_poly.exterior.coords)
    for a, b in zip(p_coords, p_coords[1:]):
        seg_L = hypot(b[0] - a[0], b[1] - a[1])
        if seg_L < 0.5:
            continue
        sdx, sdy = (b[0] - a[0]) / seg_L, (b[1] - a[1]) / seg_L
        snx, sny = sdy, -sdx
        # South face near party wall stays solid stone; other 3 faces get glazed penthouse bays
        if sny < -0.7:
            mesh.box_local('stone', a[0], a[1], sdx, sdy, snx, sny, 0.0, seg_L, -0.35, 0.0, z_mansard, z_pent)
        else:
            nb = max(2, int(seg_L / 3.2))
            m_end = 0.70
            pt = (seg_L - 2.0 * m_end) / nb
            pbays = [(m_end + (i + 0.5) * pt - min(pt * 0.38, 1.15),
                      m_end + (i + 0.5) * pt + min(pt * 0.38, 1.15))
                     for i in range(nb)]
            _add_pierced_storey(
                mesh, a[0], a[1], sdx, sdy, snx, sny, seg_L,
                z_mansard, z_pent, z_mansard + 0.42, z_pent - 0.34,
                pbays, wall_m='stone_warm', wall_t=0.36,
                reveal_m='zinc', frame_m='iron', glass_m='glass_clear',
                sill_m='zinc', lintel_m='zinc',
                recess=0.16, mullions=2, transoms=0,
                sill_proj=0.06, lintel_h=0.12, lintel_proj=0.06,
            )

    # Penthouse flat gravel/felt roof & parapet coping (z_pent .. 52.10m)
    mesh.cap_polygon('gravel', pent_poly, z_pent)
    p_rim_in = pent_poly.buffer(-0.32, join_style=2)
    if not p_rim_in.is_empty:
        p_rim = pent_poly.difference(p_rim_in)
        mesh.extrude_polygon_walls('trim', p_rim, z_pent - 0.02, z_pent + 0.25)
        mesh.cap_polygon('lead', p_rim, z_pent + 0.25)

    # 4. Central Elevated Roof Plant & Atrium Skylight Pavilion (reaches z_plant = 53.25m, matching lidar_p95=53.32m)
    ang = atan2(e_west_n['dir'][1], e_west_n['dir'][0])  # aligned with Kingsway axis
    # Acoustic-louvred HVAC plant screen & lift overrun (matching LiDAR high plateau x=55..61, y=346..368)
    mesh.block('lead', 58.2, 355.0, z_pent, 14.5, 6.2, z_plant - z_pent, ang, top='zinc')
    # Louvre slats along west & east flanks of plant enclosure
    for side in (-1.0, 1.0):
        px = 58.2 + side * 3.12
        for zk in range(4):
            mesh.block('iron', px, 355.0, z_pent + 0.22 + zk * 0.28, 13.8, 0.08, 0.10, ang)
    # Glazed roof lantern / atrium skylight monitor to the north of the plant screen
    mesh.block('zinc', 58.2, 369.5, z_pent, 9.2, 5.4, 0.45, ang, top='skylight')
    mesh.block('skylight', 58.2, 369.5, z_pent + 0.45, 8.6, 4.8, 0.55, ang, top='skylight')
    for k in range(-3, 4):
        mesh.block('iron', 58.2, 369.5 + k * 1.25, z_pent + 0.45, 0.06, 4.9, 0.58, ang)

    # Secondary east roof plant box (matching LiDAR ~52.2m at x=64..67, y=358..372)
    mesh.block('lead', 65.4, 363.5, z_pent, 9.0, 2.8, 0.72, ang, top='zinc')

    # Classical Portland stone chimney stacks near South & North party walls (z <= 53.25m)
    mesh.chimney_stack(51.5, 344.2, z_pent, l=2.4, w=1.05, h=0.62, ang=0.0, body_m='stone', cap_m='trim', pot_m='terracotta', n_pots=4)
    mesh.chimney_stack(64.5, 344.2, z_pent, l=2.2, w=1.00, h=0.62, ang=0.0, body_m='stone', cap_m='trim', pot_m='terracotta', n_pots=3)
    mesh.chimney_stack(51.5, 376.2, z_pent, l=2.2, w=1.00, h=0.58, ang=0.0, body_m='stone', cap_m='trim', pot_m='terracotta', n_pots=3)


def build_refined(spec: dict) -> list:
    """Build Building #65 (OSM 181939031, 14 Kingsway / Canada House) as an ArchMesh payload."""
    mesh = ArchMesh(spec['label'])
    pspec = spec['polygons'][0]
    poly = sh.orient_polygons(sg.Polygon(pspec['exterior']))
    edges = pspec['edges']

    z_gmin = float(spec['z_ground_min'])
    z_gmax = float(spec['z_ground_max'])
    z_base = round(z_gmin - 1.50, 3)

    # Absolute vertical schedule calibrated to ground (17.49..17.96m) & EA LiDAR
    # (p50=51.08, p75=52.24, p95=53.32; Kingsway eave/parapet ~44.3m; mansard deck ~48.7m)
    z_levels = {
        'plinth': round(z_gmax + 0.80, 3),     # 18.76m
        'gf_top': 22.55,                        # Ground floor (4.77m)
        'f1_top': 25.85,                        # 1st floor mezzanine (3.30m)
        'f2_top': 29.25,                        # 2nd floor piano nobile (3.40m)
        'f3_top': 32.55,                        # 3rd floor (3.30m)
        'f4_top': 35.85,                        # 4th floor (3.30m)
        'f5_top': 39.15,                        # 5th floor (3.30m)
        'cornice_top': 39.85,                   # Main dentil cornice (0.70m)
        'eave': 43.35,                          # 6th floor stone attic (3.50m)
        'parapet_top': 44.35,                   # Balustraded parapet coping (~44.3m LiDAR)
        'mansard_top': 48.70,                   # 7th floor slate mansard deck (~48.7m LiDAR)
        'penthouse_top': 51.85,                 # 8th floor setback roof storey (coping 52.10m)
        'plant_top': 53.25,                     # Central plant pavilion (matches p95=53.32m)
    }

    # Build each perimeter edge according to its architectural & party-wall role
    for idx, edge in enumerate(edges):
        ox, oy, dx, dy, nx, ny, L = _edge_frame(edge)
        if idx == 10:
            # Principal Kingsway West frontage (32.37m, 9 bays, grand central portal at bay 4)
            # ext_start=0.0 at North seam (meets Edge 9), ext_end=0.15 at mild bend to Edge 0
            _build_kingsway_segment(
                mesh, edge, z_base, z_levels,
                n_bays=9, portal_bay_idx=4, primary_portal=True,
                ext_start=0.0, ext_end=0.15,
            )
        elif idx == 0:
            # Southern Kingsway West continuation (8.53m, 2 bays, flush south seam at u=L)
            _build_kingsway_segment(
                mesh, edge, z_base, z_levels,
                n_bays=2, portal_bay_idx=None, primary_portal=False,
                ext_start=0.15, ext_end=0.0,
            )
        elif idx == 1:
            # Completely flush South seam against existing R255 61 Aldwych fabric (d <= 0.0)
            mesh.box_local('stone', ox, oy, dx, dy, nx, ny, 0.0, L, -0.45, 0.0, z_base, z_levels['eave'])
            # Flush upper gable cheek up to mansard top (trimmed inward 3.0m from West slope)
            mesh.box_local('stone', ox, oy, dx, dy, nx, ny, 3.0, L, -0.45, 0.0, z_levels['eave'], z_levels['mansard_top'])
            mesh.box_local('trim', ox, oy, dx, dy, nx, ny, 3.0, L, -0.45, 0.0, z_levels['mansard_top'], z_levels['mansard_top'] + 0.18)
        elif idx in (2, 3, 4):
            # Flush East-South party walls abutting LSE fabric (d <= 0.0)
            mesh.box_local('stock', ox, oy, dx, dy, nx, ny, 0.0, L, -0.42, 0.0, z_base, z_levels['mansard_top'])
        elif idx == 5:
            # East rear notch return (2.73m, 1 bay)
            _build_east_rear_segment(
                mesh, edge, z_base, z_levels,
                n_bays=1, has_service_door=False, ext_start=0.0, ext_end=0.0,
            )
        elif idx == 6:
            # Short south-facing step of East rear notch (1.79m, solid stone cheek with bands)
            mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, 0.0, L, -0.42, 0.06, z_base, z_levels['plinth'])
            mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, 0.0, L, -0.42, 0.0, z_levels['plinth'], z_levels['parapet_top'])
            _cornice_clipped(mesh, ox, oy, dx, dy, nx, ny, 0.0, L, z_levels['f5_top'], m='trim', height=0.70, proj=0.22, steps=2)
        elif idx == 7:
            # East rear courtyard facade south stretch (16.91m, 5 bays + service entrance)
            _build_east_rear_segment(
                mesh, edge, z_base, z_levels,
                n_bays=5, has_service_door=True, ext_start=0.0, ext_end=0.10,
            )
        elif idx == 8:
            # East rear courtyard facade north stretch (11.88m, 3 bays, flush at North seam)
            _build_east_rear_segment(
                mesh, edge, z_base, z_levels,
                n_bays=3, has_service_door=False, ext_start=0.10, ext_end=0.0,
            )
        elif idx == 9:
            # North wall abutting 5-storey 20 Kingsway (flush below z=42.75m, attic windows above)
            _build_north_abutting_wall(mesh, edge, z_base, z_levels)

    # Watertight bottom foundation cap + mansard, penthouse & roof plant
    mesh.cap_polygon('concrete', poly, z_base)
    _build_roofscape(mesh, poly, edges, z_levels)

    # Clamp any tiny miter-corner overshoot against flush party/abutting walls (Edges 1, 2, 3, 4, 9)
    # so the South seam and neighboring party walls remain mathematically flush (<= 0.000m).
    for ei in (1, 2, 3, 4, 9):
        e = edges[ei]
        p0x, p0y = float(e['p0'][0]), float(e['p0'][1])
        edx, edy = float(e['dir'][0]), float(e['dir'][1])
        enx, eny = float(e['normal'][0]), float(e['normal'][1])
        eL = float(e['length'])
        u_pad = 0.65 if eL > 5.0 else 0.05
        new_v = []
        for vx, vy, vz in mesh.v:
            rx, ry = vx - p0x, vy - p0y
            u = rx * edx + ry * edy
            dn = rx * enx + ry * eny
            if -u_pad <= u <= eL + u_pad and dn > 0.0:
                vx -= dn * enx
                vy -= dn * eny
            new_v.append((vx, vy, vz))
        mesh.v = new_v

    return mesh.to_payload()
