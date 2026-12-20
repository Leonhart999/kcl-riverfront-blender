"""Refined 3D architectural model for Building #24: Novello Theatre (OSM 322465230).

Real-world building:
  Novello Theatre (opened 1905 as Waldorf Theatre; Strand Theatre 1909-2005),
  5 Aldwych, London WC2B 4LD (junction of Aldwych, Catherine Street & Tavistock Street).
  Architect: W.G.R. Sprague. Grade II listed (1971).
  Style: Edwardian Baroque / Lively Free Classicism of Beaux-Arts derivation.
  Symmetrical pair with the Aldwych Theatre flanking the Waldorf Hilton Hotel.

Key architectural features modeled:
  - Portland stone principal elevations along Aldwych and southern Catherine Street
    joined by the signature inset bowed 2-window corner entrance pavilion.
  - Ground & first-floor rusticated Portland stone podium with dark granite plinth
    adapting smoothly to the sloped Catherine Street and Tavistock Street grades.
  - Wraparound Edwardian iron, bronze, gold, and glazed theatre canopy/marquee
    over the curved corner entrance returning onto Aldwych and Catherine Street.
  - Arcaded first-floor windows with moulded architraves and projecting keystones.
  - Giant two-storey engaged Ionic half-columns (2nd-3rd floors) framing Venetian
    pedimented 2nd-floor windows with Juliet railings and 3rd-floor sash windows.
  - Bold stepped main entablature with dentil cornice, tall attic storey with
    street-facing Baroque pediments, blocking course, and Portland stone ball finials.
  - Ribbed lead/copper corner cupola/drum crowning the bowed corner pavilion.
  - Lower pilastered Catherine Street & Tavistock Street backstage/auditorium wing
    with London stock brick & Portland stone dressings and stage-door portal.
  - Exposed rear lightwell/courtyard elevations in functional stock brick with
    recessed multi-pane windows; party walls kept completely clean masonry.
  - Concealed slate/lead mansard roof with dormers, stage fly tower with smoke-vent
    lantern, brick chimney stacks with terracotta pots, and roof plant enclosures.
"""
from __future__ import annotations

from math import atan2, cos, hypot, pi, sin
import shapely as sh
from shapely.geometry import Point, Polygon

from refined_buildings.common import ArchMesh


# ---------------------------------------------------------------------------
# Geometric & architectural helpers
# ---------------------------------------------------------------------------

def _edge_frame(edge: dict) -> tuple[float, float, float, float, float, float, float]:
    """Return (ox, oy, dx, dy, nx, ny, length) for a spec edge."""
    ox, oy = float(edge['p0'][0]), float(edge['p0'][1])
    dx, dy = float(edge['dir'][0]), float(edge['dir'][1])
    nx, ny = float(edge['normal'][0]), float(edge['normal'][1])
    length = float(edge['length'])
    return ox, oy, dx, dy, nx, ny, length


def _z_ground_at(edge: dict, u: float) -> float:
    """Linearly interpolate ground elevation along an edge at parameter u in [0, length]."""
    L = max(1e-6, float(edge['length']))
    t = max(0.0, min(1.0, u / L))
    return float(edge['z_ground_0']) * (1.0 - t) + float(edge['z_ground_1']) * t


def _add_ball_finial(mesh: ArchMesh, x: float, y: float, z: float, scale: float = 1.0, m: str = 'trim') -> None:
    """Portland stone pedestal + sculpted Baroque ball finial."""
    s = scale
    mesh.block(m, x, y, z, 0.56 * s, 0.56 * s, 0.34 * s)
    mesh.block(m, x, y, z + 0.34 * s, 0.42 * s, 0.42 * s, 0.14 * s)
    # Multi-tier octagonal sphere approximation for ball finial
    mesh.cylinder(m, x, y, z + 0.48 * s, 0.12 * s, 0.22 * s, 0.14 * s, n=8)
    mesh.cylinder(m, x, y, z + 0.62 * s, 0.22 * s, 0.23 * s, 0.16 * s, n=8)
    mesh.cylinder(m, x, y, z + 0.78 * s, 0.23 * s, 0.14 * s, 0.14 * s, n=8)
    mesh.cylinder(m, x, y, z + 0.92 * s, 0.14 * s, 0.03 * s, 0.10 * s, n=8)


def _add_engaged_ionic_column(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    uc: float, z0: float, z1: float,
    radius: float = 0.28,
    m_shaft: str = 'stone',
    m_trim: str = 'trim',
) -> None:
    """Giant two-storey engaged Ionic half-column with plinth, shaft, volutes, and abacus."""
    cx = ox + uc * dx + (radius * 0.45) * nx
    cy = oy + uc * dy + (radius * 0.45) * ny
    ang = atan2(dy, dx)

    # Pedestal & Attic base
    mesh.box_local(m_trim, ox, oy, dx, dy, nx, ny, uc - radius * 1.25, uc + radius * 1.25, -0.02, radius * 1.55, z0, z0 + 0.52)
    mesh.cylinder(m_trim, cx, cy, z0 + 0.52, radius * 1.18, radius * 1.02, 0.22, n=10, ang=ang)

    # Tapered classical shaft
    shaft_z0 = z0 + 0.74
    shaft_z1 = z1 - 0.62
    if shaft_z1 > shaft_z0 + 0.4:
        mesh.cylinder(m_shaft, cx, cy, shaft_z0, radius, radius * 0.88, shaft_z1 - shaft_z0, n=10, ang=ang)

    # Necking ring, Ionic volute cushion, and projecting abacus
    mesh.cylinder(m_trim, cx, cy, shaft_z1, radius * 0.94, radius * 1.04, 0.14, n=10, ang=ang)
    # Left & right Ionic volute scrolls
    mesh.box_local(m_trim, ox, oy, dx, dy, nx, ny, uc - radius * 1.48, uc - radius * 0.72, 0.0, radius * 1.50, shaft_z1 + 0.08, shaft_z1 + 0.42)
    mesh.box_local(m_trim, ox, oy, dx, dy, nx, ny, uc + radius * 0.72, uc + radius * 1.48, 0.0, radius * 1.50, shaft_z1 + 0.08, shaft_z1 + 0.42)
    mesh.box_local(m_trim, ox, oy, dx, dy, nx, ny, uc - radius * 1.38, uc + radius * 1.38, -0.02, radius * 1.62, shaft_z1 + 0.40, z1)


def _add_rustication_bands(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z_lo: float, z_hi: float,
    pitch: float = 0.62, proj: float = 0.075, m: str = 'stone',
) -> None:
    """Horizontal rusticated ashlar stone courses across a podium zone."""
    if u1 - u0 < 0.4 or z_hi - z_lo < 0.5:
        return
    z = z_lo + 0.10
    while z + pitch * 0.68 <= z_hi:
        mesh.box_local(m, ox, oy, dx, dy, nx, ny, u0, u1, -0.01, proj, z, z + pitch * 0.68)
        z += pitch


def _add_arched_window(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z0: float, z1: float,
    reveal_m: str = 'trim', frame_m: str = 'ivory', glass_m: str = 'pane',
    sill_m: str = 'trim', arch_m: str = 'trim',
    mullions: int = 1, transoms: int = 1,
) -> None:
    """Recessed arched (arcaded) first-floor window with stepped voussoir crown & keystone."""
    w = u1 - u0
    h = z1 - z0
    if w < 0.5 or h < 0.8:
        return
    arch_h = min(0.55, w * 0.32)
    z_spring = z1 - arch_h

    # Main recessed rectangular body up to springline + upper recessed window
    mesh.recessed_window(
        ox, oy, dx, dy, nx, ny, u0, u1, z0, z1 - 0.10,
        reveal_m=reveal_m, frame_m=frame_m, glass_m=glass_m,
        sill_m=sill_m, lintel_m=arch_m,
        recess=0.24, mullions=mullions, transoms=transoms,
        sill_proj=0.16, lintel_h=0.0, lintel_proj=0.0,
    )

    # Stepped semicircular arch surround (3 stepped voussoir tiers + impost blocks + keystone)
    um = 0.5 * (u0 + u1)
    # Impost blocks at springline
    mesh.box_local(arch_m, ox, oy, dx, dy, nx, ny, u0 - 0.14, u0 + 0.04, 0.0, 0.14, z_spring - 0.10, z_spring + 0.06)
    mesh.box_local(arch_m, ox, oy, dx, dy, nx, ny, u1 - 0.04, u1 + 0.14, 0.0, 0.14, z_spring - 0.10, z_spring + 0.06)
    # Arch hood moulding steps
    mesh.box_local(arch_m, ox, oy, dx, dy, nx, ny, u0 - 0.10, u1 + 0.10, 0.0, 0.12, z1 - 0.14, z1 + 0.06)
    mesh.box_local(arch_m, ox, oy, dx, dy, nx, ny, u0 + w * 0.12, u1 - w * 0.12, 0.0, 0.13, z1 + 0.06, z1 + 0.22)
    mesh.box_local(arch_m, ox, oy, dx, dy, nx, ny, um - w * 0.22, um + w * 0.22, 0.0, 0.13, z1 + 0.22, z1 + 0.34)
    # Bold projecting Baroque keystone
    mesh.box_local(arch_m, ox, oy, dx, dy, nx, ny, um - 0.14, um + 0.14, 0.0, 0.22, z1 - 0.04, z1 + 0.44)


def _add_venetian_window(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z0: float, z1: float,
    m_trim: str = 'trim', m_warm: str = 'stone_warm',
) -> None:
    """Venetian-style 2nd-floor window with steep Baroque triangular pediment & Juliet balcony."""
    w = u1 - u0
    if w < 1.3:
        mesh.recessed_window(
            ox, oy, dx, dy, nx, ny, u0, u1, z0, z1,
            reveal_m=m_trim, frame_m='ivory', glass_m='pane',
            sill_m=m_trim, lintel_m=m_trim, recess=0.24,
            mullions=1, transoms=2, sill_proj=0.18, lintel_h=0.24, lintel_proj=0.12,
            keystone=True, pediment='triangular', balcony=True, iron_m='iron',
        )
        return

    # Flanking narrow sidelights + taller central arched light
    side_w = w * 0.23
    gap = 0.14
    cu0 = u0 + side_w + gap
    cu1 = u1 - side_w - gap

    # Sidelights
    mesh.recessed_window(
        ox, oy, dx, dy, nx, ny, u0, u0 + side_w, z0, z1 - 0.38,
        reveal_m=m_trim, frame_m='ivory', glass_m='pane',
        sill_m=m_trim, lintel_m=m_trim, recess=0.20,
        mullions=0, transoms=1, sill_proj=0.14, lintel_h=0.18, lintel_proj=0.10,
    )
    mesh.recessed_window(
        ox, oy, dx, dy, nx, ny, u1 - side_w, u1, z0, z1 - 0.38,
        reveal_m=m_trim, frame_m='ivory', glass_m='pane',
        sill_m=m_trim, lintel_m=m_trim, recess=0.20,
        mullions=0, transoms=1, sill_proj=0.14, lintel_h=0.18, lintel_proj=0.10,
    )

    # Small Ionic colonnettes dividing Venetian lights
    mesh.pilaster(ox, oy, dx, dy, nx, ny, cu0 - gap * 0.5, z0, z1 - 0.20, width=0.14, proj=0.13, m=m_trim, base_h=0.18, cap_h=0.18)
    mesh.pilaster(ox, oy, dx, dy, nx, ny, cu1 + gap * 0.5, z0, z1 - 0.20, width=0.14, proj=0.13, m=m_trim, base_h=0.18, cap_h=0.18)

    # Central tall light with steep Baroque pediment & Juliet railing
    mesh.recessed_window(
        ox, oy, dx, dy, nx, ny, cu0, cu1, z0, z1,
        reveal_m=m_trim, frame_m='ivory', glass_m='pane',
        sill_m=m_trim, lintel_m=m_trim, recess=0.26,
        mullions=1, transoms=2, sill_proj=0.18, lintel_h=0.22, lintel_proj=0.13,
        keystone=True, pediment='triangular', balcony=True, iron_m='iron',
    )

    # Steep outer Baroque pediment gable spanning the central bay
    um = 0.5 * (u0 + u1)
    cw = cu1 - cu0
    z_ped = z1 + 0.56
    mesh.box_local(m_warm, ox, oy, dx, dy, nx, ny, um - cw * 0.34, um + cw * 0.34, 0.0, 0.16, z_ped, z_ped + 0.22)
    mesh.box_local(m_trim, ox, oy, dx, dy, nx, ny, um - cw * 0.18, um + cw * 0.18, 0.0, 0.20, z_ped + 0.22, z_ped + 0.40)


def _add_baroque_pediment(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    uc: float, width: float, z0: float, height: float,
    m_trim: str = 'trim', m_tymp: str = 'stone_warm',
) -> None:
    """Monumental stepped Edwardian Baroque attic pediment with tympanum relief & finial."""
    hw = width * 0.5
    # Base raking cornice shelf
    mesh.box_local(m_trim, ox, oy, dx, dy, nx, ny, uc - hw - 0.25, uc + hw + 0.25, -0.35, 0.42, z0, z0 + 0.26)
    # Stepped triangular pediment massing
    steps = 5
    for k in range(steps):
        t0 = k / steps
        t1 = (k + 1) / steps
        w_k = hw * (1.0 - t0 * 0.86)
        za = z0 + 0.26 + (height - 0.26) * t0
        zb = z0 + 0.26 + (height - 0.26) * t1
        # Tympanum core
        mesh.box_local(m_tymp, ox, oy, dx, dy, nx, ny, uc - w_k, uc + w_k, -0.30, 0.16, za, zb)
        # Raking cornice edge blocks
        mesh.box_local(m_trim, ox, oy, dx, dy, nx, ny, uc - w_k - 0.16, uc - w_k + 0.16, -0.25, 0.34, za, zb + 0.08)
        mesh.box_local(m_trim, ox, oy, dx, dy, nx, ny, uc + w_k - 0.16, uc + w_k + 0.16, -0.25, 0.34, za, zb + 0.08)

    # Sculpted cartouche in tympanum
    mesh.box_local(m_trim, ox, oy, dx, dy, nx, ny, uc - 0.55, uc + 0.55, 0.10, 0.30, z0 + 0.42, z0 + height * 0.62)
    # Apex ball finial
    fx = ox + uc * dx + 0.05 * nx
    fy = oy + uc * dy + 0.05 * ny
    _add_ball_finial(mesh, fx, fy, z0 + height + 0.04, scale=1.05, m=m_trim)


def _add_canopy_segment(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z_bot: float, proj: float = 1.75,
    illuminated: bool = True,
) -> None:
    """Ornate Edwardian theatre marquee/canopy segment with iron frame, glass soffit, gold crest & tie-rods."""
    if u1 - u0 < 0.4:
        return
    # Dark wrought-iron / bronze structural fascia box
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u0 - 0.06, u1 + 0.06, -0.05, proj, z_bot, z_bot + 0.22, top_m='lead')
    # Glazed canopy skylight panels recessed slightly inside top frame
    mesh.box_local('glass_clear', ox, oy, dx, dy, nx, ny, u0 + 0.08, u1 - 0.08, 0.15, proj - 0.20, z_bot + 0.20, z_bot + 0.28)
    # Illuminated theatre marquee fascia band on front edge
    fascia_m = 'window_warm' if illuminated else 'render_cream'
    mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, u0 - 0.08, u1 + 0.08, proj - 0.12, proj + 0.06, z_bot - 0.04, z_bot + 0.72)
    mesh.box_local(fascia_m, ox, oy, dx, dy, nx, ny, u0 + 0.06, u1 - 0.06, proj, proj + 0.09, z_bot + 0.08, z_bot + 0.58)
    # Gilded Edwardian cresting rail along top of marquee
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, u0 - 0.04, u1 + 0.04, proj - 0.04, proj + 0.05, z_bot + 0.72, z_bot + 0.84)
    # Decorative vertical crest finials / lamp globes along canopy front
    n_fin = max(1, int((u1 - u0) / 1.4))
    for i in range(n_fin):
        uf = u0 + (u1 - u0) * (i + 0.5) / n_fin
        mesh.box_local('gold', ox, oy, dx, dy, nx, ny, uf - 0.05, uf + 0.05, proj - 0.04, proj + 0.06, z_bot + 0.84, z_bot + 1.02)
    # Diagonal iron suspension tie-rod brackets anchored into the first-floor pier
    if u1 - u0 > 1.8:
        for ut in (u0 + 0.45, u1 - 0.45):
            mesh.box_local('iron', ox, oy, dx, dy, nx, ny, ut - 0.03, ut + 0.03, 0.0, proj * 0.88, z_bot + 0.72, z_bot + 0.80)
            mesh.box_local('iron', ox, oy, dx, dy, nx, ny, ut - 0.04, ut + 0.04, 0.0, 0.18, z_bot + 1.65, z_bot + 1.85)


# ---------------------------------------------------------------------------
# Facade builders by architectural zone
# ---------------------------------------------------------------------------

def _build_grand_front_facade(
    mesh: ArchMesh,
    edge: dict,
    z_base: float,
    z_gf_top: float,
    z_f1_top: float,
    z_f2_top: float,
    z_f3_top: float,
    z_entab_top: float,
    z_attic_top: float,
    z_parapet_top: float,
    canopy_at_start: bool,
    canopy_at_end: bool,
) -> None:
    """Build the 3-window-wide Portland stone principal facade (Aldwych or southern Catherine St)."""
    ox, oy, dx, dy, nx, ny, L = _edge_frame(edge)
    zg_mid = 0.5 * (float(edge['z_ground_0']) + float(edge['z_ground_1']))

    # 1. Dark granite plinth adapting to street grade
    z_plinth = max(float(edge['z_ground_0']), float(edge['z_ground_1'])) + 0.65
    mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, 0.0, L, -0.04, 0.12, z_base, z_plinth)

    # 2. Ground & 1st floor rusticated Portland stone podium
    _add_rustication_bands(mesh, ox, oy, dx, dy, nx, ny, 0.0, L, z_plinth, z_gf_top - 0.15, pitch=0.58, proj=0.08, m='stone')
    _add_rustication_bands(mesh, ox, oy, dx, dy, nx, ny, 0.0, L, z_gf_top + 0.20, z_f1_top - 0.20, pitch=0.60, proj=0.07, m='stone')

    # 3. Three symmetrical window bays framed by 4 giant Ionic half-columns
    margin = 1.15
    span = L - 2.0 * margin
    bay_w = span / 3.0
    col_us = [margin + i * bay_w for i in range(4)]

    # Ground-floor arched portals / display poster cases in each bay
    for i in range(3):
        u0 = col_us[i] + 0.42
        u1 = col_us[i + 1] - 0.42
        zg = _z_ground_at(edge, 0.5 * (u0 + u1))
        # Dark bronze & glazed theatre doors / poster vitrines
        mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u0 - 0.08, u1 + 0.08, -0.26, 0.08, zg, z_gf_top - 0.45)
        mesh.box_local('window_warm' if i == 1 else 'glass_clear', ox, oy, dx, dy, nx, ny, u0 + 0.10, u1 - 0.10, -0.22, -0.14, zg + 0.25, z_gf_top - 0.65)
        # Bronze mullions & transom
        um = 0.5 * (u0 + u1)
        mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, um - 0.04, um + 0.04, -0.16, -0.06, zg + 0.15, z_gf_top - 0.55)
        mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, u0 + 0.06, u1 - 0.06, -0.16, -0.06, z_gf_top - 1.35, z_gf_top - 1.25)
        # Moulded stone lintel & keystone over portal
        mesh.box_local('trim', ox, oy, dx, dy, nx, ny, u0 - 0.14, u1 + 0.14, 0.0, 0.16, z_gf_top - 0.45, z_gf_top - 0.18)
        mesh.box_local('trim', ox, oy, dx, dy, nx, ny, um - 0.15, um + 0.15, 0.0, 0.24, z_gf_top - 0.48, z_gf_top - 0.08)

    # Wraparound theatre canopy returning from the corner pavilion
    if canopy_at_start:
        _add_canopy_segment(mesh, ox, oy, dx, dy, nx, ny, 0.0, min(L - 0.6, L * 0.68), z_gf_top - 0.78, proj=1.75, illuminated=True)
    elif canopy_at_end:
        _add_canopy_segment(mesh, ox, oy, dx, dy, nx, ny, max(0.6, L * 0.32), L, z_gf_top - 0.78, proj=1.75, illuminated=True)

    # Ground-floor string course
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_gf_top - 0.12, m='trim', height=0.28, proj=0.20, steps=2)

    # First-floor arcaded windows
    for i in range(3):
        u0 = col_us[i] + 0.52
        u1 = col_us[i + 1] - 0.52
        _add_arched_window(
            mesh, ox, oy, dx, dy, nx, ny,
            u0, u1, z_gf_top + 0.65, z_f1_top - 0.52,
            reveal_m='trim', frame_m='ivory', glass_m='pane',
            sill_m='trim', arch_m='trim', mullions=1, transoms=1,
        )

    # Bold first-floor podium cornice
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_f1_top - 0.05, m='trim', height=0.52, proj=0.40, steps=3)

    # 4. Giant two-storey engaged Ionic half-columns (2nd & 3rd floors)
    for uc in col_us:
        _add_engaged_ionic_column(mesh, ox, oy, dx, dy, nx, ny, uc, z_f1_top + 0.45, z_f3_top, radius=0.30, m_shaft='stone', m_trim='trim')

    # End rusticated quoins / pilasters at outer corners
    mesh.pilaster(ox, oy, dx, dy, nx, ny, 0.35, z_f1_top + 0.45, z_f3_top, width=0.58, proj=0.16, m='trim', base_h=0.45, cap_h=0.40)
    mesh.pilaster(ox, oy, dx, dy, nx, ny, L - 0.35, z_f1_top + 0.45, z_f3_top, width=0.58, proj=0.16, m='trim', base_h=0.45, cap_h=0.40)

    # 2nd-floor Venetian-style windows with steep pediments & Juliet balconies
    for i in range(3):
        u0 = col_us[i] + 0.48
        u1 = col_us[i + 1] - 0.48
        _add_venetian_window(mesh, ox, oy, dx, dy, nx, ny, u0, u1, z_f1_top + 0.95, z_f2_top - 0.72)

    # 3rd-floor recessed Edwardian sash windows with decorative swag aprons below
    for i in range(3):
        u0 = col_us[i] + 0.58
        u1 = col_us[i + 1] - 0.58
        # Sculpted apron/swag panel under 3rd-floor sill
        mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u0 + 0.12, u1 - 0.12, 0.0, 0.10, z_f2_top + 0.10, z_f2_top + 0.48)
        mesh.recessed_window(
            ox, oy, dx, dy, nx, ny, u0, u1, z_f2_top + 0.62, z_f3_top - 0.55,
            reveal_m='trim', frame_m='ivory', glass_m='pane',
            sill_m='trim', lintel_m='trim', recess=0.22,
            mullions=1, transoms=1, sill_proj=0.15, lintel_h=0.22, lintel_proj=0.11,
            keystone=True, pediment='cornice',
        )

    # 5. Main Entablature (architrave, frieze, stepped dentil cornice)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, -0.05, L + 0.05, -0.02, 0.18, z_f3_top, z_f3_top + 0.24)
    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, 0.0, L, -0.02, 0.12, z_f3_top + 0.24, z_entab_top - 0.62)
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_entab_top - 0.62, m='trim', height=0.62, proj=0.54, steps=3, dentils=True)

    # 6. Tall Attic Storey with recessed attic windows, panelled piers & street-facing Baroque pediment
    for uc in col_us:
        mesh.pilaster(ox, oy, dx, dy, nx, ny, uc, z_entab_top, z_attic_top - 0.38, width=0.62, proj=0.18, m='trim', base_h=0.28, cap_h=0.26)
    for i in range(3):
        u0 = col_us[i] + 0.62
        u1 = col_us[i + 1] - 0.62
        mesh.recessed_window(
            ox, oy, dx, dy, nx, ny, u0, u1, z_entab_top + 0.48, z_attic_top - 0.68,
            reveal_m='trim', frame_m='ivory', glass_m='pane',
            sill_m='trim', lintel_m='trim', recess=0.20,
            mullions=1, transoms=0, sill_proj=0.12, lintel_h=0.18, lintel_proj=0.09,
            keystone=True,
        )

    # Attic cornice & blocking course
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_attic_top - 0.38, m='trim', height=0.38, proj=0.34, steps=2)
    mesh.box_local('stone', ox, oy, dx, dy, nx, ny, 0.0, L, -0.35, 0.10, z_attic_top, z_parapet_top, top_m='trim')

    # Monumental Baroque attic pediment centered on the 3-window front
    _add_baroque_pediment(mesh, ox, oy, dx, dy, nx, ny, L * 0.5, min(6.2, L * 0.52), z_attic_top - 0.05, 1.95)

    # Corner Portland stone ball finials on blocking course
    for uf in (0.45, L - 0.45):
        fx = ox + uf * dx - 0.12 * nx
        fy = oy + uf * dy - 0.12 * ny
        _add_ball_finial(mesh, fx, fy, z_parapet_top, scale=0.92, m='trim')


def _build_bowed_corner_pavilion(
    mesh: ArchMesh,
    bow_edges: list[dict],
    z_base: float,
    z_gf_top: float,
    z_f1_top: float,
    z_f2_top: float,
    z_f3_top: float,
    z_entab_top: float,
    z_attic_top: float,
    z_parapet_top: float,
) -> tuple[float, float]:
    """Build the signature curved 2-window corner entrance pavilion & ribbed Baroque cupola."""
    # Compute approximate center of the bowed drum from its segment midpoints & inward normals
    cx_acc, cy_acc, count = 0.0, 0.0, 0
    for e in bow_edges:
        ox, oy, dx, dy, nx, ny, L = _edge_frame(e)
        mx = ox + 0.5 * L * dx
        my = oy + 0.5 * L * dy
        # Radius of curvature is ~4.3m inward along -n
        cx_acc += mx - 4.3 * nx
        cy_acc += my - 4.3 * ny
        count += 1
    cx = cx_acc / max(1, count)
    cy = cy_acc / max(1, count)

    n_seg = len(bow_edges)
    # Place giant engaged Ionic columns at indices 1, 4, 7 (framing 2 curved grand bays!)
    col_segs = {1, 4, 7}
    win_segs = {2, 3, 5, 6}

    for idx, e in enumerate(bow_edges):
        ox, oy, dx, dy, nx, ny, L = _edge_frame(e)
        zg = 0.5 * (float(e['z_ground_0']) + float(e['z_ground_1']))
        z_plinth = zg + 0.55

        # Granite plinth
        mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, -0.04, L + 0.04, -0.04, 0.12, z_base, z_plinth)

        # Ground-floor grand curved theatre entrance doors (central 5 segments)
        if 2 <= idx <= 6:
            mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, 0.02, L - 0.02, -0.28, 0.06, zg, z_gf_top - 0.55)
            mesh.box_local('window_warm', ox, oy, dx, dy, nx, ny, 0.14, L - 0.14, -0.22, -0.14, zg + 0.20, z_gf_top - 0.72)
            mesh.box_local('gold', ox, oy, dx, dy, nx, ny, 0.04, L - 0.04, -0.14, -0.06, z_gf_top - 1.32, z_gf_top - 1.24)
        else:
            _add_rustication_bands(mesh, ox, oy, dx, dy, nx, ny, 0.0, L, z_plinth, z_gf_top - 0.15, pitch=0.58, proj=0.08, m='stone')

        # Continuous curved wraparound Edwardian theatre canopy across the entire bow!
        _add_canopy_segment(mesh, ox, oy, dx, dy, nx, ny, -0.08, L + 0.08, z_gf_top - 0.78, proj=1.82, illuminated=True)

        # Ground-floor string course & 1st-floor rustication
        mesh.cornice_band(ox, oy, dx, dy, nx, ny, -0.04, L + 0.04, z_gf_top - 0.12, m='trim', height=0.28, proj=0.22, steps=2)
        _add_rustication_bands(mesh, ox, oy, dx, dy, nx, ny, 0.0, L, z_gf_top + 0.20, z_f1_top - 0.20, pitch=0.60, proj=0.07, m='stone')

        # 1st-floor arcaded windows on curved pavilion bays
        if idx in win_segs:
            _add_arched_window(
                mesh, ox, oy, dx, dy, nx, ny,
                0.10, L - 0.10, z_gf_top + 0.65, z_f1_top - 0.55,
                reveal_m='trim', frame_m='ivory', glass_m='pane',
                sill_m='trim', arch_m='trim', mullions=0, transoms=1,
            )

        # 1st-floor podium cornice
        mesh.cornice_band(ox, oy, dx, dy, nx, ny, -0.05, L + 0.05, z_f1_top - 0.05, m='trim', height=0.52, proj=0.42, steps=3)

        # 2nd & 3rd floor giant engaged Ionic columns & recessed curved windows
        if idx in col_segs:
            _add_engaged_ionic_column(mesh, ox, oy, dx, dy, nx, ny, L * 0.5, z_f1_top + 0.45, z_f3_top, radius=0.28, m_shaft='stone', m_trim='trim')
        elif idx in win_segs:
            # 2nd-floor tall window with Juliet balcony & pediment
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny, 0.10, L - 0.10, z_f1_top + 0.95, z_f2_top - 0.75,
                reveal_m='trim', frame_m='ivory', glass_m='pane',
                sill_m='trim', lintel_m='trim', recess=0.22,
                mullions=0, transoms=2, sill_proj=0.16, lintel_h=0.22, lintel_proj=0.12,
                keystone=True, pediment='cornice', balcony=True, iron_m='iron',
            )
            # 3rd-floor window
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny, 0.12, L - 0.12, z_f2_top + 0.62, z_f3_top - 0.55,
                reveal_m='trim', frame_m='ivory', glass_m='pane',
                sill_m='trim', lintel_m='trim', recess=0.20,
                mullions=0, transoms=1, sill_proj=0.14, lintel_h=0.20, lintel_proj=0.10,
                keystone=True,
            )

        # Main entablature & dentil cornice curving around the bow
        mesh.box_local('trim', ox, oy, dx, dy, nx, ny, -0.06, L + 0.06, -0.02, 0.18, z_f3_top, z_f3_top + 0.24)
        mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, -0.04, L + 0.04, -0.02, 0.12, z_f3_top + 0.24, z_entab_top - 0.62)
        mesh.cornice_band(ox, oy, dx, dy, nx, ny, -0.06, L + 0.06, z_entab_top - 0.62, m='trim', height=0.62, proj=0.54, steps=3, dentils=True)

        # Attic storey on curved pavilion
        if idx in col_segs:
            mesh.pilaster(ox, oy, dx, dy, nx, ny, L * 0.5, z_entab_top, z_attic_top - 0.38, width=0.52, proj=0.18, m='trim', base_h=0.26, cap_h=0.24)
        elif idx in win_segs:
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny, 0.14, L - 0.14, z_entab_top + 0.50, z_attic_top - 0.68,
                reveal_m='trim', frame_m='ivory', glass_m='pane',
                sill_m='trim', lintel_m='trim', recess=0.18,
                mullions=0, transoms=0, sill_proj=0.12, lintel_h=0.16, lintel_proj=0.09,
            )
        mesh.cornice_band(ox, oy, dx, dy, nx, ny, -0.05, L + 0.05, z_attic_top - 0.38, m='trim', height=0.38, proj=0.34, steps=2)
        mesh.box_local('stone', ox, oy, dx, dy, nx, ny, -0.04, L + 0.04, -0.35, 0.10, z_attic_top, z_parapet_top + 0.15, top_m='trim')

        # Ball finials above the 3 main curved pavilion piers
        if idx in col_segs:
            fx = ox + (L * 0.5) * dx - 0.10 * nx
            fy = oy + (L * 0.5) * dy - 0.10 * ny
            _add_ball_finial(mesh, fx, fy, z_parapet_top + 0.15, scale=0.95, m='trim')

    # Signature Edwardian Baroque corner drum & ribbed lead/verdigris cupola rising over the bowed pavilion
    # Position safely inset at (cx, cy)
    z_drum = z_parapet_top - 0.10
    mesh.cylinder('stone', cx, cy, z_drum, 3.25, 3.20, 1.05, n=14, top_m='trim')
    mesh.cylinder('trim', cx, cy, z_drum + 1.05, 3.38, 3.38, 0.22, n=14, top_m='lead')
    # Stepped Baroque dome profile in weathered lead/slate with gilded lantern finial
    mesh.cylinder('lead', cx, cy, z_drum + 1.27, 3.12, 2.75, 0.65, n=14)
    mesh.cylinder('lead', cx, cy, z_drum + 1.92, 2.75, 2.05, 0.58, n=14)
    mesh.cylinder('lead', cx, cy, z_drum + 2.50, 2.05, 1.15, 0.42, n=14)
    mesh.cylinder('trim', cx, cy, z_drum + 2.92, 0.85, 0.78, 0.48, n=10, top_m='lead')
    mesh.cylinder('gold', cx, cy, z_drum + 3.40, 0.28, 0.04, 0.65, n=8)

    return cx, cy


def _build_pilastered_wing_facade(
    mesh: ArchMesh,
    edge: dict,
    z_base: float,
    z_gf_top: float,
    z_f1_top: float,
    z_f2_top: float,
    z_f3_top: float,
    z_entab_top: float,
    z_wing_parapet: float,
    is_catherine_st: bool = True,
) -> None:
    """Build the lower wing with giant pilasters extending down Catherine St & Tavistock St."""
    ox, oy, dx, dy, nx, ny, L = _edge_frame(edge)
    n_bays = max(2, int(round(L / 4.2)))
    margin = 0.95
    bay_w = (L - 2.0 * margin) / n_bays
    pier_us = [margin + i * bay_w for i in range(n_bays + 1)]

    # Sloped dark granite plinth in segments so it hugs the street grade cleanly
    for i in range(n_bays):
        ua = 0.0 if i == 0 else pier_us[i]
        ub = L if i == n_bays - 1 else pier_us[i + 1]
        zg_hi = max(_z_ground_at(edge, ua), _z_ground_at(edge, ub))
        mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, ua, ub, -0.04, 0.11, z_base, zg_hi + 0.65)

    # Rusticated ground-floor base in Portland stone / warm stone
    z_rust_lo = max(float(edge['z_ground_0']), float(edge['z_ground_1'])) + 0.55
    _add_rustication_bands(mesh, ox, oy, dx, dy, nx, ny, 0.0, L, z_rust_lo, z_gf_top - 0.12, pitch=0.60, proj=0.06, m='stone')

    # Ground-floor exits, poster frames, and Tavistock Street stage-door portal
    for i in range(n_bays):
        u0 = pier_us[i] + 0.55
        u1 = pier_us[i + 1] - 0.55
        if u1 - u0 < 0.8:
            continue
        zg = _z_ground_at(edge, 0.5 * (u0 + u1))
        if (not is_catherine_st) and i == n_bays // 2:
            # Stage Door rusticated portal on Tavistock Street
            mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u0, u1, -0.24, 0.06, zg, z_gf_top - 0.50)
            mesh.box_local('timber_dark', ox, oy, dx, dy, nx, ny, u0 + 0.18, u1 - 0.18, -0.20, -0.10, zg + 0.05, z_gf_top - 0.85)
            mesh.box_local('window_warm', ox, oy, dx, dy, nx, ny, u0 + 0.22, u1 - 0.22, -0.18, -0.10, z_gf_top - 0.80, z_gf_top - 0.56)
            mesh.box_local('trim', ox, oy, dx, dy, nx, ny, u0 - 0.14, u1 + 0.14, 0.0, 0.16, z_gf_top - 0.50, z_gf_top - 0.22)
        elif i % 2 == 0:
            # Secondary theatre exit / barred basement/ground window
            mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u0 + 0.15, u1 - 0.15, -0.20, 0.05, zg + 0.10, z_gf_top - 0.65)
            mesh.box_local('trim', ox, oy, dx, dy, nx, ny, u0 + 0.05, u1 - 0.05, 0.0, 0.12, z_gf_top - 0.65, z_gf_top - 0.42)
        else:
            # Recessed theatre poster / blind rusticated panel
            mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, u0 + 0.10, u1 - 0.10, -0.06, 0.06, zg + 0.70, z_gf_top - 0.65)

    # Ground-floor string course
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_gf_top - 0.10, m='trim', height=0.24, proj=0.18, steps=2)

    # First-floor podium cornice
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_f1_top - 0.05, m='trim', height=0.42, proj=0.32, steps=2)

    # Giant pilasters spanning 1st-3rd floors (signature Historic England "lower wing with large pilasters")
    for uc in pier_us:
        mesh.pilaster(ox, oy, dx, dy, nx, ny, uc, z_gf_top + 0.14, z_f3_top, width=0.68, proj=0.20, m='trim', base_h=0.50, cap_h=0.46)

    # Upper-floor windows (1st, 2nd, 3rd floors) in each bay
    # On Catherine Street, the auditorium flank has blind/recessed Classical niches alternating with windows
    for i in range(n_bays):
        u0 = pier_us[i] + 0.68
        u1 = pier_us[i + 1] - 0.68
        if u1 - u0 < 0.75:
            continue

        # 1st floor: arched window
        _add_arched_window(
            mesh, ox, oy, dx, dy, nx, ny,
            u0, u1, z_gf_top + 0.65, z_f1_top - 0.55,
            reveal_m='trim', frame_m='ivory', glass_m='pane',
            sill_m='trim', arch_m='trim', mullions=1, transoms=1,
        )

        # 2nd floor: tall sash window with cornice pediment & keystone
        mesh.recessed_window(
            ox, oy, dx, dy, nx, ny, u0, u1, z_f1_top + 0.85, z_f2_top - 0.65,
            reveal_m='trim', frame_m='ivory', glass_m='pane',
            sill_m='trim', lintel_m='trim', recess=0.22,
            mullions=1, transoms=2, sill_proj=0.15, lintel_h=0.22, lintel_proj=0.11,
            keystone=True, pediment='cornice',
        )

        # 3rd floor: recessed Edwardian sash window
        mesh.recessed_window(
            ox, oy, dx, dy, nx, ny, u0 + 0.08, u1 - 0.08, z_f2_top + 0.65, z_f3_top - 0.55,
            reveal_m='trim', frame_m='ivory', glass_m='pane',
            sill_m='trim', lintel_m='trim', recess=0.20,
            mullions=1, transoms=1, sill_proj=0.13, lintel_h=0.20, lintel_proj=0.09,
            keystone=True,
        )

    # Main entablature & dentil cornice along the wing
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, 0.0, L, -0.02, 0.16, z_f3_top, z_f3_top + 0.22)
    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, 0.0, L, -0.02, 0.10, z_f3_top + 0.22, z_entab_top - 0.54)
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_entab_top - 0.54, m='trim', height=0.54, proj=0.44, steps=3, dentils=True)

    # Lower wing parapet wall with coping & periodic ball finials
    mesh.box_local('stone', ox, oy, dx, dy, nx, ny, 0.0, L, -0.35, 0.08, z_entab_top, z_wing_parapet, top_m='trim')
    for idx, uc in enumerate(pier_us):
        if idx == 0 or idx == len(pier_us) - 1 or idx % 2 == 0:
            fx = ox + uc * dx - 0.12 * nx
            fy = oy + uc * dy - 0.12 * ny
            _add_ball_finial(mesh, fx, fy, z_wing_parapet, scale=0.78, m='trim')


def _build_courtyard_back_facade(
    mesh: ArchMesh,
    edge: dict,
    z_base: float,
    z_gf_top: float,
    z_f1_top: float,
    z_f2_top: float,
    z_f3_top: float,
    z_entab_top: float,
) -> None:
    """Exposed rear lightwell/courtyard elevation in London stock brick with functional sash windows."""
    ox, oy, dx, dy, nx, ny, L = _edge_frame(edge)
    if L < 2.2:
        return

    # Subtle brick-and-stone string courses
    mesh.box_local('stone_dark', ox, oy, dx, dy, nx, ny, 0.0, L, -0.02, 0.08, z_base, max(float(edge['z_ground_0']), float(edge['z_ground_1'])) + 0.5)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, 0.0, L, -0.02, 0.09, z_f1_top - 0.05, z_f1_top + 0.18)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, 0.0, L, -0.02, 0.12, z_entab_top - 0.25, z_entab_top + 0.05)

    n_bays = max(1, int(L / 3.4))
    margin = 0.85
    if L - 2.0 * margin < 1.0:
        return
    bay_w = (L - 2.0 * margin) / n_bays
    floor_bands = [
        (z_gf_top + 0.70, z_f1_top - 0.55),
        (z_f1_top + 0.75, z_f2_top - 0.60),
        (z_f2_top + 0.65, z_f3_top - 0.55),
    ]
    for i in range(n_bays):
        uc = margin + (i + 0.5) * bay_w
        hw = min(0.72, bay_w * 0.30)
        for z0, z1 in floor_bands:
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny, uc - hw, uc + hw, z0, z1,
                reveal_m='stock', frame_m='ivory', glass_m='smoke',
                sill_m='trim', lintel_m='trim', recess=0.18,
                mullions=1, transoms=1, sill_proj=0.10, lintel_h=0.16, lintel_proj=0.06,
            )


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def build_refined(spec: dict) -> list:
    """Build the refined 3D mesh payload for the Novello Theatre (OSM 322465230)."""
    mesh = ArchMesh(spec['label'])
    poly_data = spec['polygons'][0]
    poly = sh.orient_polygons(Polygon(poly_data['exterior'], poly_data['interiors']))
    edges = poly_data['edges']

    # Vertical datum anchored below lowest street elevation so plinth never floats
    z_base = float(spec['z_ground_min']) - 0.60  # 14.75 m
    z_gf_top = 20.15       # Ground floor top (~4.8m at Aldwych corner, ~2.6m at Tavistock St)
    z_f1_top = 24.15       # First floor (arcaded rusticated podium)
    z_f2_top = 28.45       # Second floor (Venetian pedimented windows)
    z_f3_top = 31.85       # Third floor (upper giant Ionic order)
    z_entab_top = 32.95    # Main entablature & dentil cornice top
    z_attic_top = 35.85    # Tall attic storey cornice (front block & corner pavilion)
    z_parapet_top = 36.60  # Front blocking course top (pediments rise to ~37.8m, cupola to ~40.1m)
    z_wing_parapet = 34.45 # Lower Catherine St / Tavistock St wing parapet

    # Classify edges of OSM 322465230:
    #   Edge 0:        Long Catherine Street northern wing (33.99 m)
    #   Edge 1:        Southern Catherine Street 3-window grand front (11.98 m)
    #   Edges 2..12:   Inset bowed corner entrance pavilion (Aldwych / Catherine St junction)
    #   Edge 13:       Aldwych 3-window grand front (14.51 m)
    #   Edge 14:       Party wall adjoining Waldorf Hotel (7.67 m)
    #   Edges 15..19:  Exposed rear lightwell / service courtyard
    #   Edges 20..21:  Party walls on north-east rear
    #   Edges 22..23:  Tavistock Street wing (14.03 m + 8.39 m)

    # 1. Build clean watertight structural wall shell per edge (differentiating stone front vs stock-brick courtyard/party)
    for idx, e in enumerate(edges):
        p0, p1 = e['p0'], e['p1']
        is_pw = bool(e['is_party_wall'])
        if is_pw:
            wall_m = 'stock'
            z_top = z_wing_parapet
        elif idx in (1, 13) or (2 <= idx <= 12):
            wall_m = 'stone'
            z_top = z_attic_top
        elif idx in (0, 22, 23):
            wall_m = 'stone'
            z_top = z_entab_top
        else:
            # Rear courtyard lightwell walls (15..19)
            wall_m = 'stock'
            z_top = z_entab_top

        mesh.quad(
            wall_m,
            (p0[0], p0[1], z_base),
            (p1[0], p1[1], z_base),
            (p1[0], p1[1], z_top),
            (p0[0], p0[1], z_top),
        )

    # Bottom cap for solid geometry
    mesh.cap_polygon('stone_dark', poly, z_base)

    # 2. Detailed architectural facades on all non-party edges
    # Edge 1: Southern Catherine Street 3-window Portland stone grand front (canopy returns at p1 end near corner)
    _build_grand_front_facade(
        mesh, edges[1],
        z_base, z_gf_top, z_f1_top, z_f2_top, z_f3_top, z_entab_top, z_attic_top, z_parapet_top,
        canopy_at_start=False, canopy_at_end=True,
    )

    # Edge 13: Aldwych 3-window Portland stone grand front (canopy returns at p0 start near corner)
    _build_grand_front_facade(
        mesh, edges[13],
        z_base, z_gf_top, z_f1_top, z_f2_top, z_f3_top, z_entab_top, z_attic_top, z_parapet_top,
        canopy_at_start=True, canopy_at_end=False,
    )

    # Edges 3..11: Signature inset bowed corner entrance pavilion (+ subtle corner returns on edges 2 & 12)
    bow_edges = edges[3:12]
    bow_cx, bow_cy = _build_bowed_corner_pavilion(
        mesh, bow_edges,
        z_base, z_gf_top, z_f1_top, z_f2_top, z_f3_top, z_entab_top, z_attic_top, z_parapet_top,
    )
    for idx in (2, 12):
        ox, oy, dx, dy, nx, ny, L = _edge_frame(edges[idx])
        mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_f1_top - 0.05, m='trim', height=0.52, proj=0.30, steps=2)
        mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_entab_top - 0.62, m='trim', height=0.62, proj=0.38, steps=3)
        mesh.box_local('stone', ox, oy, dx, dy, nx, ny, 0.0, L, -0.35, 0.08, z_attic_top, z_parapet_top, top_m='trim')

    # Edge 0: Catherine Street lower pilastered wing
    _build_pilastered_wing_facade(
        mesh, edges[0],
        z_base, z_gf_top, z_f1_top, z_f2_top, z_f3_top, z_entab_top, z_wing_parapet,
        is_catherine_st=True,
    )

    # Edges 22..23: Tavistock Street pilastered backstage/stage-door wing
    for idx in (22, 23):
        _build_pilastered_wing_facade(
            mesh, edges[idx],
            z_base, z_gf_top, z_f1_top, z_f2_top, z_f3_top, z_entab_top, z_wing_parapet,
            is_catherine_st=False,
        )

    # Edges 15..19: Exposed rear lightwell / courtyard elevations
    for idx in range(15, 20):
        _build_courtyard_back_facade(
            mesh, edges[idx],
            z_base, z_gf_top, z_f1_top, z_f2_top, z_f3_top, z_entab_top,
        )

    # 3. Concealed Mansard Roofscape, Stage Fly Tower, Dormers, Skylights & Chimneys
    # Base concealed roof deck & slate mansard slope rising from z_entab_top to z_roof_top
    z_roof_top = 35.80
    inner_roof = mesh.mansard_roof(
        poly, z_eave=z_entab_top, z_top=z_roof_top, inset=2.10,
        slope_m='slate', cap_m='lead', parapet_m='trim', parapet_h=0.0,
    )

    # Lead-clad mansard dormers set behind the lower Catherine Street & Tavistock Street parapets
    for idx in (0, 22, 23):
        ox, oy, dx, dy, nx, ny, L = _edge_frame(edges[idx])
        n_dorm = max(2, int(L / 5.5))
        for k in range(n_dorm):
            ud = 2.0 + (L - 4.0) * (k + 0.5) / n_dorm
            # Push dormer back onto the mansard slope by offsetting origin inward
            mesh.dormer_window(
                ox - 0.95 * nx, oy - 0.95 * ny, dx, dy, nx, ny,
                uc=ud, z0=z_entab_top + 0.45, width=1.40, height=1.70, depth=1.35,
                cheek_m='lead', frame_m='ivory', glass_m='pane', roof_m='lead',
            )

    # Principal theatre axis orientation (aligned with Catherine Street edge 0)
    ang_main = atan2(float(edges[0]['dir'][1]), float(edges[0]['dir'][0]))

    # Authentic Stage Fly Tower (rising inside the northern/central auditorium-stage zone, strictly inside inner_roof)
    # Candidate center around (-138.0, 267.0) inside the wide northern half of the footprint
    fly_x, fly_y = -139.0, 267.5
    if not inner_roof.contains(Point(fly_x, fly_y)):
        rp = inner_roof.representative_point()
        fly_x, fly_y = rp.x, rp.y
    fly_l, fly_w, fly_h = 11.5, 9.2, 2.55
    # Verify corners stay inside main polygon before placing full size
    c_a, s_a = cos(ang_main), sin(ang_main)
    def _fits_in_poly(cx: float, cy: float, l: float, w: float, ang: float, target_poly) -> bool:
        ca, sa = cos(ang), sin(ang)
        for u in (-l * 0.5, l * 0.5):
            for v in (-w * 0.5, w * 0.5):
                if not target_poly.contains(Point(cx + u * ca - v * sa, cy + u * sa + v * ca)):
                    return False
        return True

    if not _fits_in_poly(fly_x, fly_y, fly_l, fly_w, ang_main, poly.buffer(-1.2)):
        fly_l, fly_w = 8.5, 7.0
    if _fits_in_poly(fly_x, fly_y, fly_l, fly_w, ang_main, poly.buffer(-0.8)):
        # Brick & stone fly tower body
        mesh.block('stock', fly_x, fly_y, z_roof_top - 0.2, fly_l, fly_w, fly_h, ang_main, top='lead')
        # Stone coping band around fly tower top
        mesh.block('trim', fly_x, fly_y, z_roof_top + fly_h - 0.2, fly_l + 0.30, fly_w + 0.30, 0.24, ang_main, top='trim')
        # Raised pitched/stepped stage smoke-vent skylight lantern on fly tower
        mesh.block('lead', fly_x, fly_y, z_roof_top + fly_h + 0.04, fly_l * 0.56, fly_w * 0.48, 0.72, ang_main, top='skylight')
        mesh.block('skylight', fly_x, fly_y, z_roof_top + fly_h + 0.76, fly_l * 0.44, fly_w * 0.36, 0.26, ang_main, top='lead')

    # Auditorium glazed roof lantern over central-south auditorium dome (between bow and fly tower)
    aud_x, aud_y = -128.5, 249.0
    if _fits_in_poly(aud_x, aud_y, 5.2, 4.2, ang_main, poly.buffer(-1.2)):
        mesh.block('trim', aud_x, aud_y, z_roof_top - 0.1, 5.2, 4.2, 0.55, ang_main, top='lead')
        mesh.block('skylight', aud_x, aud_y, z_roof_top + 0.45, 4.4, 3.4, 0.52, ang_main, top='lead')

    # Brick & Portland stone chimney stacks with terracotta pots (placed safely inside roof)
    chimney_candidates = [
        (-131.5, 276.5),
        (-146.5, 272.5),
        (-121.0, 249.5),
    ]
    for ch_x, ch_y in chimney_candidates:
        if poly.buffer(-1.4).contains(Point(ch_x, ch_y)):
            mesh.chimney_stack(
                ch_x, ch_y, z_roof_top - 0.2,
                l=2.1, w=0.95, h=2.55, ang=ang_main,
                body_m='brick', cap_m='trim', pot_m='terracotta', n_pots=3,
            )

    # Discreet rooftop ventilation / HVAC plant enclosures in zinc/grey
    plant_candidates = [
        (-134.0, 258.0, 3.2, 2.0, 1.15),
        (-145.0, 265.0, 2.8, 1.8, 1.05),
    ]
    for px, py, pl, pw, ph in plant_candidates:
        if _fits_in_poly(px, py, pl, pw, ang_main, poly.buffer(-1.5)):
            mesh.block('zinc', px, py, z_roof_top - 0.1, pl, pw, ph, ang_main, top='grey')

    return mesh.to_payload()
