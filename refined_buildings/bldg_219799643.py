"""Refined 3D architectural model for Building #30: Duchess Theatre (OSM ID 219799643).

Real building: Duchess Theatre, 3-5 Catherine Street, Covent Garden, London WC2B 5LA.
Architect: Ewen Barr (built 1928-1929 by F. G. Minter Ltd for Arthur Gibbons).
Listing: Grade II (NHLE 1391525, listed 7 July 2005).
Style: Neo-Tudor / Interwar Art Deco West End theatre.
Key exterior features:
  - Steel-framed structure clad in horizontal Portland stone ashlar panels on Catherine Street.
  - Three prominent two-storey projecting canted oriel bays on console brackets above a
    substantial horizontal signage plinth band.
  - Crittall metal casement windows across the canted bays and paired windows in the
    flanking north/south bays above the circle emergency exits.
  - Cast bronze and gilded heraldic spandrel panels between upper bay windows (Tudor Rose,
    portcullis, Fleur de Lys, Prince of Wales feathers, and DT initials).
  - Full-width theatre marquee/canopy raised at the centre over three pairs of double
    timber entrance doors and a tympanum featuring Arnold Auerbach's gilded crown and
    sunburst emblem.
  - Low stone parapet hiding the flat roof, skylight lantern, plant enclosure, and brick
    chimney stacks; London stock brick rear/courtyard elevations with Crittall windows.
"""
from __future__ import annotations

from math import atan2, cos, hypot, pi, sin
import shapely.geometry as sg
import shapely as sh

from refined_buildings.common import ArchMesh


# Street-facade edge indices along Catherine Street (South to North):
#   8: South flanking bay
#   9, 10, 11: Canted Bay 1 (south cheek, front, north cheek)
#   12: Pier between Bay 1 and Bay 2
#   13, 14, 15: Canted Bay 2 (centre - above raised canopy & sunburst tympanum)
#   16: Pier between Bay 2 and Bay 3
#   17, 18, 19: Canted Bay 3 (south cheek, front, north cheek)
#   20: North flanking bay
BAY_CHEEK_EDGES = {9, 11, 13, 15, 17, 19}
BAY_FRONT_EDGES = {10, 14, 18}
PIER_EDGES = {12, 16}
FLANK_STREET_EDGES = {8, 20}
STREET_EDGES = set(range(8, 21))


def _edge_frame(edge: dict) -> tuple[float, float, float, float, float, float, float]:
    p0 = edge['p0']
    dx, dy = edge['dir']
    nx, ny = edge['normal']
    return float(p0[0]), float(p0[1]), float(dx), float(dy), float(nx), float(ny), float(edge['length'])


def _add_wall_quad(
    mesh: ArchMesh,
    mat: str,
    p0: tuple[float, float],
    p1: tuple[float, float],
    z0_a: float,
    z0_b: float,
    z1_a: float,
    z1_b: float,
) -> None:
    """Outward-oriented quad along a CCW exterior polygon edge."""
    mesh.quad(
        mat,
        (p0[0], p0[1], z0_a),
        (p1[0], p1[1], z0_b),
        (p1[0], p1[1], z1_b),
        (p0[0], p0[1], z1_a),
    )


def _build_heraldic_spandrel(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z0: float, z1: float,
    is_front: bool = True,
) -> None:
    """Cast bronze and gilded heraldic spandrel panel between 1st and 2nd floor bay windows."""
    w = u1 - u0
    h = z1 - z0
    if w < 0.40 or h < 0.35:
        return
    # Dark cast-bronze backing plaque recessed slightly from stone trim
    mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, u0, u1, -0.02, 0.05, z0, z1)
    # Raised moulded border frame
    bt = 0.055
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, u0 - 0.03, u1 + 0.03, -0.02, 0.08, z1 - bt, z1 + 0.02)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, u0 - 0.03, u1 + 0.03, -0.02, 0.08, z0 - 0.02, z0 + bt)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, u0 - 0.02, u0 + bt, -0.02, 0.08, z0, z1)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, u1 - bt, u1 + 0.02, -0.02, 0.08, z0, z1)

    # Gilded sculptural relief emblems (Tudor Rose, portcullis, Fleur de Lys, Prince of Wales feathers, DT)
    zc = 0.5 * (z0 + z1)
    n_emblems = 3 if (is_front and w > 1.35) else 1
    for i in range(n_emblems):
        uc = u0 + w * (i + 0.5) / n_emblems
        ew = min(0.24, w / (n_emblems * 2.4))
        eh = min(0.24, h * 0.34)
        # Central gilded medallion / shield relief
        mesh.box_local('gold', ox, oy, dx, dy, nx, ny, uc - ew, uc + ew, 0.05, 0.095, zc - eh, zc + eh)
        # Inner stepped boss
        mesh.box_local('gold', ox, oy, dx, dy, nx, ny, uc - ew * 0.52, uc + ew * 0.52, 0.09, 0.12, zc - eh * 0.52, zc + eh * 0.52)


def _build_console_brackets(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    L: float, z_bot: float, z_top: float,
    count: int = 2,
) -> None:
    """Stepped stone console brackets supporting the projecting canted oriel bays."""
    h = z_top - z_bot
    if L < 0.45 or h < 0.30:
        return
    positions = [0.22 * L, 0.78 * L] if count == 2 else [0.5 * L]
    bw = 0.24
    for uc in positions:
        # Three stepped corbel courses tapering downward
        mesh.box_local('trim', ox, oy, dx, dy, nx, ny, uc - bw * 0.55, uc + bw * 0.55, -0.02, 0.22, z_top - h * 0.32, z_top)
        mesh.box_local('trim', ox, oy, dx, dy, nx, ny, uc - bw * 0.46, uc + bw * 0.46, -0.02, 0.16, z_top - h * 0.68, z_top - h * 0.32)
        mesh.box_local('trim', ox, oy, dx, dy, nx, ny, uc - bw * 0.38, uc + bw * 0.38, -0.02, 0.10, z_bot, z_top - h * 0.68)


def _build_double_door(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z0: float, z1: float,
    is_main_entrance: bool = True,
) -> None:
    """Recessed double timber theatre entrance or circle emergency exit door."""
    w = u1 - u0
    h = z1 - z0
    if w < 0.90 or h < 1.80:
        return
    recess = 0.28 if is_main_entrance else 0.20
    # Dark stone/bronze doorcase surround
    surround_m = 'bronze' if is_main_entrance else 'stone_dark'
    mesh.box_local(surround_m, ox, oy, dx, dy, nx, ny, u0 - 0.10, u0 + 0.04, -recess, 0.08, z0, z1 + 0.12)
    mesh.box_local(surround_m, ox, oy, dx, dy, nx, ny, u1 - 0.04, u1 + 0.10, -recess, 0.08, z0, z1 + 0.12)
    mesh.box_local(surround_m, ox, oy, dx, dy, nx, ny, u0 - 0.12, u1 + 0.12, -recess, 0.10, z1, z1 + 0.18)

    # Double timber door leaves
    um = 0.5 * (u0 + u1)
    dd = -recess + 0.05
    mesh.box_local('timber_dark', ox, oy, dx, dy, nx, ny, u0 + 0.05, um - 0.02, dd, dd + 0.06, z0, z1 - 0.02)
    mesh.box_local('timber_dark', ox, oy, dx, dy, nx, ny, um + 0.02, u1 - 0.05, dd, dd + 0.06, z0, z1 - 0.02)
    # Bronze kickplates
    mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, u0 + 0.07, um - 0.04, dd + 0.05, dd + 0.075, z0 + 0.02, z0 + 0.28)
    mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, um + 0.04, u1 - 0.07, dd + 0.05, dd + 0.075, z0 + 0.02, z0 + 0.28)

    # Upper glazed vision panels & brass pull bars on main entrance doors
    if is_main_entrance:
        for lu0, lu1 in ((u0 + 0.14, um - 0.11), (um + 0.11, u1 - 0.14)):
            if lu1 > lu0 + 0.10:
                mesh.box_local('glass_clear', ox, oy, dx, dy, nx, ny, lu0, lu1, dd + 0.04, dd + 0.075, z0 + 1.05, z1 - 0.22)
        # Gold/brass door handles
        mesh.box_local('gold', ox, oy, dx, dy, nx, ny, um - 0.10, um - 0.06, dd + 0.06, dd + 0.12, z0 + 0.90, z0 + 1.32)
        mesh.box_local('gold', ox, oy, dx, dy, nx, ny, um + 0.06, um + 0.10, dd + 0.06, dd + 0.12, z0 + 0.90, z0 + 1.32)
    else:
        # Illuminated EXIT transom / brass push-bar on circle emergency exit
        mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, u0 + 0.12, u1 - 0.12, dd + 0.06, dd + 0.10, z0 + 0.95, z0 + 1.04)
        mesh.box_local('lamp_glow', ox, oy, dx, dy, nx, ny, um - 0.28, um + 0.28, -0.02, 0.06, z1 + 0.20, z1 + 0.42)


def _build_poster_case(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z0: float, z1: float,
) -> None:
    """Illuminated West End theatre show-poster display cabinet in bronze frame."""
    if (u1 - u0) < 0.45 or (z1 - z0) < 0.70:
        return
    mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, u0, u1, -0.02, 0.10, z0, z1)
    mesh.box_local('window_warm', ox, oy, dx, dy, nx, ny, u0 + 0.07, u1 - 0.07, 0.08, 0.12, z0 + 0.07, z1 - 0.07)
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, u0 - 0.02, u1 + 0.02, 0.06, 0.13, z1 - 0.05, z1 + 0.04)


def _build_street_canopy_and_tympanum(
    mesh: ArchMesh,
    edges: list[dict],
    z_canopy_bot: float,
) -> None:
    """Build the full-width Catherine Street theatre marquee/canopy, raised central section,
    and Arnold Auerbach's gilded crown-and-sunburst tympanum.
    """
    # Straight baseline from south corner of edge 8 to north corner of edge 20
    p_south = edges[8]['p0']
    p_north = edges[20]['p1']
    vx = p_north[0] - p_south[0]
    vy = p_north[1] - p_south[1]
    L_tot = hypot(vx, vy)
    dx, dy = vx / L_tot, vy / L_tot
    # Outward normal pointing ENE into Catherine Street (CCW polygon -> nx=dy, ny=-dx)
    nx, ny = dy, -dx
    ox, oy = float(p_south[0]), float(p_south[1])

    # Canted bays project ~0.72m outward from this baseline, so canopy starts at d=0.0
    # and projects out to d=2.15m (1.43m clear of the canted bay fronts, well within 3.5m margin).
    canopy_d0 = -0.05
    canopy_d1 = 2.15
    canopy_h = 0.62
    z_canopy_top = z_canopy_bot + canopy_h

    # Locate the central section spanning Bay 1's north edge through Bay 3's south edge (~u=8.2 .. 15.8)
    u_mid = L_tot * 0.48
    u_raise0 = u_mid - 3.65
    u_raise1 = u_mid + 3.65

    # Left (south) and right (north) continuous canopy wings
    for wa, wb in ((0.15, u_raise0), (u_raise1, L_tot - 0.15)):
        # Main dark-painted steel/bronze canopy body
        mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, wa, wb, canopy_d0, canopy_d1, z_canopy_bot, z_canopy_top, top_m='lead')
        # Upper and lower gilded bronze fascia trim rails
        mesh.box_local('gold', ox, oy, dx, dy, nx, ny, wa - 0.04, wb + 0.04, canopy_d1 - 0.04, canopy_d1 + 0.07, z_canopy_top - 0.09, z_canopy_top + 0.03)
        mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, wa - 0.04, wb + 0.04, canopy_d1 - 0.04, canopy_d1 + 0.06, z_canopy_bot - 0.03, z_canopy_bot + 0.08)
        # Warm backlit theatre marquee fascia strip
        mesh.box_local('lamp_glow', ox, oy, dx, dy, nx, ny, wa + 0.18, wb - 0.18, canopy_d1 - 0.01, canopy_d1 + 0.04, z_canopy_bot + 0.14, z_canopy_top - 0.14)
        # Warm illuminated soffit recessed panels underneath canopy
        mesh.box_local('lamp_glow', ox, oy, dx, dy, nx, ny, wa + 0.30, wb - 0.30, 0.78, canopy_d1 - 0.22, z_canopy_bot - 0.03, z_canopy_bot + 0.01)

    # Raised central canopy over the three pairs of double entrance doors
    z_raise_bot = z_canopy_bot + 0.12
    z_raise_top = z_canopy_top + 0.42
    d_raise = canopy_d1 + 0.18
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u_raise0, u_raise1, canopy_d0, d_raise, z_raise_bot, z_raise_top, top_m='lead')
    # Stepped Art Deco / Neo-Tudor gilded crown cornice on raised marquee
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, u_raise0 - 0.08, u_raise1 + 0.08, d_raise - 0.05, d_raise + 0.09, z_raise_top - 0.10, z_raise_top + 0.05)
    mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, u_raise0 - 0.08, u_raise1 + 0.08, d_raise - 0.05, d_raise + 0.08, z_raise_bot - 0.03, z_raise_bot + 0.09)
    # Illuminated central "DUCHESS THEATRE" fascia band
    mesh.box_local('lamp_glow', ox, oy, dx, dy, nx, ny, u_raise0 + 0.22, u_raise1 - 0.22, d_raise - 0.01, d_raise + 0.05, z_raise_bot + 0.16, z_raise_top - 0.18)
    # Bright soffit downlight strip under central marquee
    mesh.box_local('lamp_glow', ox, oy, dx, dy, nx, ny, u_raise0 + 0.25, u_raise1 - 0.25, 0.80, d_raise - 0.25, z_raise_bot - 0.03, z_raise_bot + 0.01)

    # Central stepped Art Deco tympanum rising above the raised canopy with Arnold Auerbach's
    # gilded crown and sunburst emblem
    tymp_w = 2.60
    tymp_z0 = z_raise_top + 0.02
    tymp_z1 = z_raise_top + 0.92
    # Stepped stone & bronze tympanum backing
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u_mid - tymp_w * 0.5, u_mid + tymp_w * 0.5, d_raise - 0.24, d_raise + 0.02, tymp_z0, tymp_z0 + 0.48)
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u_mid - tymp_w * 0.36, u_mid + tymp_w * 0.36, d_raise - 0.22, d_raise + 0.02, tymp_z0 + 0.48, tymp_z0 + 0.76)
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, u_mid - tymp_w * 0.22, u_mid + tymp_w * 0.22, d_raise - 0.20, d_raise + 0.06, tymp_z0 + 0.76, tymp_z1)
    # Gilded sunburst radiating rays across the tympanum
    n_rays = 7
    for k in range(n_rays):
        frac = -1.0 + 2.0 * k / (n_rays - 1)
        ur = u_mid + frac * (tymp_w * 0.38)
        rh = 0.58 - abs(frac) * 0.22
        mesh.box_local('gold', ox, oy, dx, dy, nx, ny, ur - 0.045, ur + 0.045, d_raise + 0.02, d_raise + 0.10, tymp_z0 + 0.12, tymp_z0 + 0.12 + rh)
    # Central gilded crown emblem (base circlet + 3 finial points)
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, u_mid - 0.32, u_mid + 0.32, d_raise + 0.04, d_raise + 0.14, tymp_z0 + 0.22, tymp_z0 + 0.42)
    for du in (-0.22, 0.0, 0.22):
        mesh.box_local('gold', ox, oy, dx, dy, nx, ny, u_mid + du - 0.05, u_mid + du + 0.05, d_raise + 0.05, d_raise + 0.15, tymp_z0 + 0.42, tymp_z0 + 0.58)

    # Diagonal bronze tie-rods suspending canopy from the facade piers
    for u_rod in (2.2, u_raise0 - 0.4, u_raise1 + 0.4, L_tot - 2.6):
        mesh.box_local('iron', ox, oy, dx, dy, nx, ny, u_rod - 0.03, u_rod + 0.03, 0.70, canopy_d1 - 0.18, z_canopy_top, z_canopy_top + 0.10)


def _build_catherine_street_facade(
    mesh: ArchMesh,
    edges: list[dict],
    z_base: float,
    z_canopy_bot: float,
    z_plinth_top: float,
    z_f1_sill: float,
    z_f1_head: float,
    z_f2_sill: float,
    z_f2_head: float,
    z_cornice: float,
    z_parapet: float,
) -> None:
    """Build the Grade II listed Portland stone Neo-Tudor / Art Deco Catherine Street facade."""
    for idx in range(8, 21):
        edge = edges[idx]
        ox, oy, dx, dy, nx, ny, L = _edge_frame(edge)
        zg0, zg1 = float(edge['z_ground_0']), float(edge['z_ground_1'])
        zg_hi = max(zg0, zg1)

        # 1. Grounded dark granite plinth along sloped street level
        _add_wall_quad(mesh, 'granite_dark', edge['p0'], edge['p1'], z_base, z_base, zg0 + 0.65, zg1 + 0.65)
        # 2. Main Portland stone ashlar wall from plinth up to parapet
        _add_wall_quad(mesh, 'stone', edge['p0'], edge['p1'], zg0 + 0.65, zg1 + 0.65, z_parapet, z_parapet)

        # 3. Substantial horizontal signage plinth band linking the bays just above the canopy
        mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, -0.02, L + 0.02, -0.02, 0.10, z_canopy_bot + 0.55, z_plinth_top)
        mesh.box_local('trim', ox, oy, dx, dy, nx, ny, -0.03, L + 0.03, -0.02, 0.14, z_plinth_top - 0.14, z_plinth_top + 0.04)

        # 4. Stepped upper cornice & low parapet coping along the entire street frontage
        mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_cornice, m='trim', height=0.42, proj=0.34, steps=3, dentils=(idx in BAY_FRONT_EDGES or idx in FLANK_STREET_EDGES))
        mesh.box_local('trim', ox, oy, dx, dy, nx, ny, -0.04, L + 0.04, -0.32, 0.16, z_parapet - 0.14, z_parapet + 0.06)

        # 5. Edge-specific architectural articulation
        if idx in BAY_FRONT_EDGES:
            # Console brackets supporting the canted bay
            _build_console_brackets(mesh, ox, oy, dx, dy, nx, ny, L, z_canopy_bot + 0.62, z_plinth_top - 0.14, count=2)
            # Ground-floor central entrance doors (Bay 1, 2, 3 fronts sit right over the foyer entrance zone)
            door_z0 = zg_hi
            door_z1 = min(z_canopy_bot - 0.15, door_z0 + 2.75)
            margin_d = max(0.18, (L - 1.55) * 0.5)
            if L - 2 * margin_d >= 1.15:
                _build_double_door(mesh, ox, oy, dx, dy, nx, ny, margin_d, L - margin_d, door_z0, door_z1, is_main_entrance=True)

            # Two-storey Crittall casement windows with dark metal mullions & transoms
            wm = 0.22
            n_mull = 2 if L >= 2.0 else 1
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny, wm, L - wm, z_f1_sill, z_f1_head,
                reveal_m='trim', frame_m='iron', glass_m='window_warm', sill_m='trim', lintel_m='trim',
                recess=0.20, mullions=n_mull, transoms=2, sill_proj=0.14, lintel_h=0.18, lintel_proj=0.08,
            )
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny, wm, L - wm, z_f2_sill, z_f2_head,
                reveal_m='trim', frame_m='iron', glass_m='pane', sill_m='trim', lintel_m='trim',
                recess=0.20, mullions=n_mull, transoms=2, sill_proj=0.14, lintel_h=0.20, lintel_proj=0.10,
                pediment='cornice',
            )
            # Cast bronze & gilded heraldic spandrel panel between 1st and 2nd floors
            _build_heraldic_spandrel(mesh, ox, oy, dx, dy, nx, ny, wm, L - wm, z_f1_head + 0.20, z_f2_sill - 0.16, is_front=True)

            # Subtle stepped central parapet crest over Bay 2 (centre)
            if idx == 14:
                mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, 0.10, L - 0.10, -0.28, 0.10, z_parapet + 0.04, z_parapet + 0.42)
                mesh.box_local('trim', ox, oy, dx, dy, nx, ny, 0.04, L - 0.04, -0.30, 0.16, z_parapet + 0.42, z_parapet + 0.56)

        elif idx in BAY_CHEEK_EDGES:
            # Single console bracket under each canted bay cheek
            _build_console_brackets(mesh, ox, oy, dx, dy, nx, ny, L, z_canopy_bot + 0.62, z_plinth_top - 0.14, count=1)
            # Narrow Crittall casement windows on both upper floors
            wm = 0.18
            if L - 2 * wm >= 0.45:
                mesh.recessed_window(
                    ox, oy, dx, dy, nx, ny, wm, L - wm, z_f1_sill, z_f1_head,
                    reveal_m='trim', frame_m='iron', glass_m='window_warm', sill_m='trim', lintel_m='trim',
                    recess=0.16, mullions=0, transoms=2, sill_proj=0.11, lintel_h=0.16, lintel_proj=0.06,
                )
                mesh.recessed_window(
                    ox, oy, dx, dy, nx, ny, wm, L - wm, z_f2_sill, z_f2_head,
                    reveal_m='trim', frame_m='iron', glass_m='pane', sill_m='trim', lintel_m='trim',
                    recess=0.16, mullions=0, transoms=2, sill_proj=0.11, lintel_h=0.18, lintel_proj=0.07,
                )
                _build_heraldic_spandrel(mesh, ox, oy, dx, dy, nx, ny, wm, L - wm, z_f1_head + 0.20, z_f2_sill - 0.16, is_front=False)

        elif idx in PIER_EDGES:
            # Horizontal Portland stone panel ashlar courses between the canted bays
            for z_band in (22.30, 23.40, 24.50, 25.60, 26.70, 27.80):
                mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, 0.06, L - 0.06, -0.01, 0.055, z_band, z_band + 0.12)
            # Ground-floor illuminated theatre poster display cabinet between entrance doors
            _build_poster_case(mesh, ox, oy, dx, dy, nx, ny, 0.35, L - 0.35, zg_hi + 0.85, min(z_canopy_bot - 0.25, zg_hi + 2.55))

        elif idx in FLANK_STREET_EDGES:
            # Flanking south (edge 8, L=4.11m) and north (edge 20, L=6.11m) bays:
            # Horizontal ashlar courses & end pilasters
            mesh.pilaster(ox, oy, dx, dy, nx, ny, 0.32 if idx == 8 else L - 0.32, zg_hi + 0.55, z_cornice, width=0.56, proj=0.14, m='stone_warm', base_h=0.45, cap_h=0.35)
            for z_band in (22.30, 23.60, 25.00, 26.40, 27.70):
                mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, 0.08, L - 0.08, -0.01, 0.045, z_band, z_band + 0.10)

            # Ground floor: circle emergency exit double doors + illuminated poster case
            door_z0 = zg_hi
            door_z1 = min(z_canopy_bot - 0.20, door_z0 + 2.60)
            if idx == 8:
                _build_double_door(mesh, ox, oy, dx, dy, nx, ny, 0.75, 2.25, door_z0, door_z1, is_main_entrance=False)
                _build_poster_case(mesh, ox, oy, dx, dy, nx, ny, 2.55, 3.65, zg_hi + 0.85, min(z_canopy_bot - 0.30, zg_hi + 2.45))
            else:
                _build_poster_case(mesh, ox, oy, dx, dy, nx, ny, 0.55, 1.85, zg_hi + 0.85, min(z_canopy_bot - 0.30, zg_hi + 2.45))
                _build_double_door(mesh, ox, oy, dx, dy, nx, ny, 2.25, 3.85, door_z0, door_z1, is_main_entrance=False)
                _build_poster_case(mesh, ox, oy, dx, dy, nx, ny, 4.20, 5.40, zg_hi + 0.85, min(z_canopy_bot - 0.30, zg_hi + 2.45))

            # Paired Crittall casement windows on 1st and 2nd floors above the circle exits
            u_start = 0.75 if idx == 8 else 1.05
            u_end = L - 0.55 if idx == 8 else L - 1.05
            span = u_end - u_start
            gap = 0.36
            win_w = (span - gap) * 0.5
            for w_idx in range(2):
                wu0 = u_start + w_idx * (win_w + gap)
                wu1 = wu0 + win_w
                mesh.recessed_window(
                    ox, oy, dx, dy, nx, ny, wu0, wu1, z_f1_sill + 0.10, z_f1_head - 0.05,
                    reveal_m='trim', frame_m='iron', glass_m='window_warm', sill_m='trim', lintel_m='trim',
                    recess=0.22, mullions=1, transoms=2, sill_proj=0.14, lintel_h=0.20, lintel_proj=0.08,
                )
                mesh.recessed_window(
                    ox, oy, dx, dy, nx, ny, wu0, wu1, z_f2_sill + 0.05, z_f2_head - 0.05,
                    reveal_m='trim', frame_m='iron', glass_m='pane', sill_m='trim', lintel_m='trim',
                    recess=0.22, mullions=1, transoms=2, sill_proj=0.14, lintel_h=0.22, lintel_proj=0.10,
                    pediment='cornice',
                )

    # Full-width Catherine Street theatre marquee / canopy + raised central section + sunburst tympanum
    _build_street_canopy_and_tympanum(mesh, edges, z_canopy_bot)


def _build_rear_and_party_walls(
    mesh: ArchMesh,
    edges: list[dict],
    z_base: float,
    z_cornice: float,
    z_parapet: float,
) -> None:
    """Build exposed London stock brick courtyard/alley flanks and clean masonry party walls."""
    z_party_top = z_parapet - 0.25
    for idx, edge in enumerate(edges):
        if idx in STREET_EDGES:
            continue
        ox, oy, dx, dy, nx, ny, L = _edge_frame(edge)
        zg0, zg1 = float(edge['z_ground_0']), float(edge['z_ground_1'])
        zg_hi = max(zg0, zg1)

        if edge['is_party_wall']:
            # Clean party wall masonry: zero windows, zero protruding cornices
            _add_wall_quad(mesh, 'stock', edge['p0'], edge['p1'], z_base, z_base, z_party_top, z_party_top)
            continue

        # Exposed rear/courtyard walls (edges 0, 4, 5, 6, 24, 26)
        _add_wall_quad(mesh, 'brick_dark', edge['p0'], edge['p1'], z_base, z_base, zg0 + 0.70, zg1 + 0.70)
        _add_wall_quad(mesh, 'stock', edge['p0'], edge['p1'], zg0 + 0.70, zg1 + 0.70, z_parapet - 0.10, z_parapet - 0.10)

        # Stone parapet coping on exposed rear walls
        mesh.box_local('trim', ox, oy, dx, dy, nx, ny, -0.02, L + 0.02, -0.28, 0.10, z_parapet - 0.22, z_parapet - 0.06)

        if L >= 10.0:
            # Long south auditorium/dressing-room flank wall (edge 5, L=19.07m):
            # Brick pilasters dividing the flank into 5 structural bays + stone string course
            n_bays = 5
            bay_len = (L - 1.20) / n_bays
            mesh.box_local('trim', ox, oy, dx, dy, nx, ny, 0.0, L, -0.02, 0.10, 21.80, 22.05)
            mesh.box_local('trim', ox, oy, dx, dy, nx, ny, 0.0, L, -0.02, 0.12, z_cornice + 0.05, z_cornice + 0.30)
            for b in range(n_bays + 1):
                up = 0.60 + b * bay_len
                mesh.pilaster(ox, oy, dx, dy, nx, ny, up, zg_hi + 0.60, z_cornice + 0.05, width=0.48, proj=0.14, m='brick', base_h=0.35, cap_h=0.25)
            # Upper-floor Crittall dressing-room windows in each bay
            for b in range(n_bays):
                uc = 0.60 + (b + 0.5) * bay_len
                hw = min(0.72, bay_len * 0.28)
                mesh.recessed_window(
                    ox, oy, dx, dy, nx, ny, uc - hw, uc + hw, 22.65, 24.85,
                    reveal_m='brick_dark', frame_m='iron', glass_m='pane', sill_m='trim', lintel_m='trim',
                    recess=0.18, mullions=1, transoms=2, sill_proj=0.10, lintel_h=0.18, lintel_proj=0.05,
                )
                mesh.recessed_window(
                    ox, oy, dx, dy, nx, ny, uc - hw, uc + hw, 25.65, 27.65,
                    reveal_m='brick_dark', frame_m='iron', glass_m='pane', sill_m='trim', lintel_m='trim',
                    recess=0.18, mullions=1, transoms=1, sill_proj=0.10, lintel_h=0.18, lintel_proj=0.05,
                )
        elif L >= 3.0:
            # Medium exposed courtyard walls (edges 0, 4, 6): modest stair/utility Crittall windows
            mesh.box_local('trim', ox, oy, dx, dy, nx, ny, 0.0, L, -0.02, 0.09, z_cornice + 0.05, z_cornice + 0.26)
            n_w = 2 if L >= 5.0 else 1
            for k in range(n_w):
                uc = L * (k + 0.5) / n_w
                hw = 0.52
                if uc - hw > 0.35 and uc + hw < L - 0.35:
                    for z0, z1 in ((22.80, 24.70), (25.70, 27.50)):
                        mesh.recessed_window(
                            ox, oy, dx, dy, nx, ny, uc - hw, uc + hw, z0, z1,
                            reveal_m='brick_dark', frame_m='iron', glass_m='pane', sill_m='trim', lintel_m='trim',
                            recess=0.16, mullions=1, transoms=1, sill_proj=0.09, lintel_h=0.16, lintel_proj=0.04,
                        )


def _build_roofscape(
    mesh: ArchMesh,
    poly: sg.Polygon,
    z_roof: float,
    z_parapet: float,
) -> None:
    """Build recessed flat roof deck, parapet backing, auditorium skylight lantern, HVAC plant,
    and brick chimney stacks (hidden from street level, matching LiDAR p50/p75/p95).
    """
    # Inner parapet ring and recessed flat roof deck
    inner = poly.buffer(-0.36, join_style=2)
    if inner.is_empty:
        mesh.cap_polygon('felt', poly, z_roof)
        return
    if inner.geom_type != 'Polygon':
        inner = max(inner.geoms, key=lambda g: g.area)
    inner = sh.orient_polygons(inner)

    parapet_ring = poly.difference(inner)
    if not parapet_ring.is_empty:
        # Top cap of parapet wall and inner parapet drop down to roof deck
        if parapet_ring.geom_type == 'Polygon':
            mesh.cap_polygon('lead', parapet_ring, z_parapet - 0.25)
        else:
            for g in parapet_ring.geoms:
                if g.area > 0.05:
                    mesh.cap_polygon('lead', g, z_parapet - 0.25)
        # Inner vertical parapet face pointing inward (reverse ring orientation)
        pts = list(inner.exterior.coords)
        for a, b in zip(pts, pts[1:]):
            mesh.quad(
                'stock',
                (b[0], b[1], z_roof),
                (a[0], a[1], z_roof),
                (a[0], a[1], z_parapet - 0.25),
                (b[0], b[1], z_parapet - 0.25),
            )

    # Main flat bituminous/gravel roof deck
    mesh.cap_polygon('felt', inner, z_roof)

    # Compute principal auditorium roof orientation from south flank edge direction
    # Center of auditorium mass is around (-168.5, 242.5)
    roof_ang = atan2(0.13477, 0.99088)

    # 1. Raised auditorium roof monitor & glazed skylight lantern (set back inside footprint)
    lantern_cx, lantern_cy = -167.2, 243.4
    if inner.buffer(-2.2).contains(sg.Point(lantern_cx, lantern_cy)):
        # Lead-clad curb + pitched/stepped glazed lantern
        mesh.block('lead', lantern_cx, lantern_cy, z_roof, 6.2, 3.4, 0.85, roof_ang, top='zinc')
        mesh.block('skylight', lantern_cx, lantern_cy, z_roof + 0.85, 5.6, 2.8, 0.42, roof_ang, top='skylight')
        mesh.block('iron', lantern_cx, lantern_cy, z_roof + 1.27, 5.7, 0.16, 0.12, roof_ang)
        # Cross glazing bars across skylight
        c, s = cos(roof_ang), sin(roof_ang)
        for du in (-2.0, -1.0, 0.0, 1.0, 2.0):
            mesh.block('iron', lantern_cx + du * c, lantern_cy + du * s, z_roof + 0.85, 0.10, 2.86, 0.46, roof_ang)

    # 2. Compact stagehouse/ventilation plant enclosure toward west rear
    plant_cx, plant_cy = -178.0, 239.2
    if inner.buffer(-1.4).contains(sg.Point(plant_cx, plant_cy)):
        mesh.block('grey', plant_cx, plant_cy, z_roof, 4.4, 3.2, 1.55, roof_ang, top='zinc')
        # Louvred extract cowls on top of plant room
        c, s = cos(roof_ang), sin(roof_ang)
        for du in (-1.1, 1.1):
            mesh.block('zinc', plant_cx + du * c, plant_cy + du * s, z_roof + 1.55, 1.1, 1.2, 0.42, roof_ang)

    # 3. Two brick chimney stacks with terracotta pots near north/south party edges
    for cx, cy, n_pots in ((-167.5, 250.6, 3), (-181.2, 234.8, 2)):
        if inner.buffer(-0.9).contains(sg.Point(cx, cy)):
            mesh.chimney_stack(cx, cy, z_roof, l=1.65, w=0.80, h=1.25, ang=roof_ang, body_m='brick', cap_m='trim', pot_m='terracotta', n_pots=n_pots)


def build_refined(spec: dict) -> list:
    mesh = ArchMesh(spec['label'])
    poly_spec = spec['polygons'][0]
    edges = poly_spec['edges']
    poly = sg.Polygon(poly_spec['exterior'])
    poly = sh.orient_polygons(poly)

    # Elevations grounded to spec LiDAR & street levels:
    # z_ground_min=15.98, z_ground_max=17.53, lidar_p50=28.93, lidar_p75=29.79, z_current_max=30.87
    z_base = float(spec['z_ground_min']) - 0.60   # 15.38m (grounded below lowest street point)
    z_canopy_bot = 20.35                           # ~3.8m above Catherine St avg
    z_plinth_top = 21.95                           # top of signage plinth band & console brackets
    z_f1_sill = 22.15
    z_f1_head = 24.85
    z_f2_sill = 25.65
    z_f2_head = 28.05
    z_cornice = 28.42
    z_parapet = 29.60                              # matches lidar_p75 (29.79m)
    z_roof = 28.92                                 # recessed flat roof matches lidar_p50 (28.93m)

    # 1. Grounded bottom cap so mesh is closed underneath
    mesh.cap_polygon('stone_dark', poly, z_base)

    # 2. Catherine Street Grade II listed Neo-Tudor / Art Deco Portland stone facade
    _build_catherine_street_facade(
        mesh, edges, z_base, z_canopy_bot, z_plinth_top,
        z_f1_sill, z_f1_head, z_f2_sill, z_f2_head, z_cornice, z_parapet,
    )

    # 3. Exposed London stock brick courtyard/alley flanks & clean masonry party walls
    _build_rear_and_party_walls(mesh, edges, z_base, z_cornice, z_parapet)

    # 4. Recessed flat roofscape with skylight lantern, ventilation plant, and brick chimneys
    _build_roofscape(mesh, poly, z_roof, z_parapet)

    return mesh.to_payload()
