"""Refined 3D architectural model for The Waldorf Hilton, London (OSM ID: 484870412).

Real building: The Waldorf Hotel (now The Waldorf Hilton), 11-43 Aldwych, WC2B 4DD.
Architects: Alexander Marshall Mackenzie & A. G. R. Mackenzie (1905-1908), Grade II listed (NHLE 1357167).
Style: Edwardian Baroque / French Beaux-Arts ("Grand Manner" / Louis XVI Dixhuitieme).

Key authentic features modelled in 3D:
- 190-foot (57.8m) sweeping curved Portland stone frontage along Aldwych (15 bays total),
  composed of two 3-bay projecting/pilastered pavilion wings flanking a 9-bay central curve.
- Granite street plinth grounding cleanly below sloped Aldwych and Tavistock Street levels.
- Rusticated/channelled Portland stone ground + mezzanine podium with bronze/iron & glass
  entrance canopies at the central grand portal and both pavilion wing entrances.
- Two levels of ornate wrought-iron balustrades with gilt accents along the Aldwych curve.
- Colossal order of Ionic columns in antis spanning floors 2-4 across the central 9 bays,
  transitioning to giant pilasters across the 3-bay end pavilion wings.
- 5th-storey sculptural frieze with bas-relief panels between windows, crowned by a deep
  stepped dentil entablature, balustraded parapet, and classical stone urns.
- Recessed attic storey between wings; two-level stone attics on the pavilion wings crowned
  by square-plan French pavilion domes with lead ribs and gilt finials.
- Steep slate mansard roof with lead ridges and two tiers of dormers (pedimented stone
  lower tier + lead-framed oeil-de-boeuf upper tier).
- Central glazed Palm Court roof lantern, Edwardian chimney stacks with terracotta pots,
  and brick-and-Portland-stone Tavistock Street rear and side lightwell elevations.
- Clean masonry party walls with no windows or projecting cornices on abutting edges.
"""
from __future__ import annotations

from math import atan2, cos, hypot, pi, sin
import shapely.geometry as sg
import shapely as sh

from refined_buildings.common import ArchMesh


# ---------------------------------------------------------------------------
# Architectural helpers
# ---------------------------------------------------------------------------

def _add_ionic_column(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    uc: float, d_center: float, z0: float, z1: float,
    radius: float = 0.34,
    stone_m: str = 'stone',
    trim_m: str = 'trim',
) -> None:
    """Build a colossal-order Ionic column (plinth, Attic base, shaft, volute capital, abacus)."""
    cx = ox + uc * dx + d_center * nx
    cy = oy + uc * dy + d_center * ny
    ang = atan2(dy, dx)

    # Square plinth & moulded Attic base
    mesh.box_local(
        trim_m, ox, oy, dx, dy, nx, ny,
        uc - radius * 1.45, uc + radius * 1.45,
        d_center - radius * 1.45, d_center + radius * 1.45,
        z0, z0 + 0.42,
    )
    mesh.cylinder(trim_m, cx, cy, z0 + 0.42, radius * 1.24, radius * 1.12, 0.28, n=10, ang=ang)

    # Slightly entasis-tapered shaft
    shaft_z0 = z0 + 0.70
    shaft_z1 = z1 - 0.72
    if shaft_z1 > shaft_z0 + 0.5:
        mesh.cylinder(stone_m, cx, cy, shaft_z0, radius, radius * 0.89, shaft_z1 - shaft_z0, n=10, ang=ang)

    # Necking ring + Ionic volute cushion + moulded abacus
    mesh.cylinder(trim_m, cx, cy, shaft_z1, radius * 0.96, radius * 1.16, 0.24, n=10, ang=ang)
    # Volute scrolls projecting laterally along edge (u)
    mesh.box_local(
        trim_m, ox, oy, dx, dy, nx, ny,
        uc - radius * 1.55, uc + radius * 1.55,
        d_center - radius * 0.85, d_center + radius * 1.10,
        shaft_z1 + 0.22, shaft_z1 + 0.50,
    )
    # Abacus cap
    mesh.box_local(
        trim_m, ox, oy, dx, dy, nx, ny,
        uc - radius * 1.48, uc + radius * 1.48,
        d_center - radius * 1.35, d_center + radius * 1.35,
        z1 - 0.22, z1,
    )


def _add_urn_on_pedestal(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    uc: float, d_center: float, z0: float,
    m: str = 'trim',
) -> None:
    """Build a classical Edwardian Baroque stone urn on a pedestal along the entablature."""
    cx = ox + uc * dx + d_center * nx
    cy = oy + uc * dy + d_center * ny
    # Pedestal die
    mesh.box_local(m, ox, oy, dx, dy, nx, ny, uc - 0.30, uc + 0.30, d_center - 0.26, d_center + 0.26, z0, z0 + 0.52)
    mesh.box_local(m, ox, oy, dx, dy, nx, ny, uc - 0.35, uc + 0.35, d_center - 0.30, d_center + 0.30, z0 + 0.52, z0 + 0.64)
    # Urn foot, belly, neck, and finial
    mesh.cylinder(m, cx, cy, z0 + 0.64, 0.22, 0.14, 0.20, n=8)
    mesh.cylinder(m, cx, cy, z0 + 0.84, 0.16, 0.30, 0.36, n=8)
    mesh.cylinder(m, cx, cy, z0 + 1.20, 0.30, 0.15, 0.28, n=8)
    mesh.cylinder(m, cx, cy, z0 + 1.48, 0.16, 0.05, 0.22, n=8)


def _add_entrance_canopy(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z_bot: float,
    proj: float = 2.15,
    is_main: bool = True,
) -> None:
    """Build an Edwardian bronze/iron and glass hotel entrance canopy with gilded cresting."""
    # Deep iron fascia beam with recessed glazed roof panel
    fascia_h = 0.56 if is_main else 0.44
    mesh.box_local('iron', ox, oy, dx, dy, nx, ny, u0, u1, -0.04, proj, z_bot, z_bot + fascia_h, top_m='glass_clear')
    # Gilded classical trim bands along canopy valance
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, u0 - 0.03, u1 + 0.03, proj - 0.04, proj + 0.05, z_bot + 0.05, z_bot + 0.12)
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, u0 - 0.03, u1 + 0.03, proj - 0.04, proj + 0.05, z_bot + fascia_h - 0.10, z_bot + fascia_h - 0.03)
    # Decorative bronze cresting along front edge
    mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, u0, u1, proj - 0.06, proj + 0.03, z_bot + fascia_h, z_bot + fascia_h + 0.22)
    # Diagonal iron tie-rods back to the rusticated stone piers
    for u_tie in (u0 + 0.30, u1 - 0.30):
        mesh.box_local('iron', ox, oy, dx, dy, nx, ny, u_tie - 0.04, u_tie + 0.04, 0.0, proj * 0.85, z_bot + fascia_h + 0.12, z_bot + fascia_h + 0.20)
        # Bracket corbel underneath
        mesh.box_local('iron', ox, oy, dx, dy, nx, ny, u_tie - 0.06, u_tie + 0.06, 0.0, 0.65, z_bot - 0.55, z_bot)


def _add_ornate_balustrade(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z0: float,
    d_outer: float = 0.52,
    height: float = 0.96,
    with_stone_slab: bool = True,
) -> None:
    """Build a continuous Edwardian wrought-iron balcony railing with gilded medallions."""
    w = u1 - u0
    if w < 0.8:
        return
    if with_stone_slab:
        mesh.box_local('trim', ox, oy, dx, dy, nx, ny, u0, u1, -0.04, d_outer + 0.06, z0 - 0.18, z0)
    # Top and bottom iron rails
    mesh.box_local('iron', ox, oy, dx, dy, nx, ny, u0, u1, d_outer - 0.05, d_outer + 0.01, z0 + height - 0.06, z0 + height)
    mesh.box_local('iron', ox, oy, dx, dy, nx, ny, u0, u1, d_outer - 0.05, d_outer + 0.01, z0 + 0.08, z0 + 0.13)
    # Vertical balusters (kept clean and proportional for Cycles face budget)
    n_bars = max(3, int(w / 0.58))
    for k in range(n_bars + 1):
        ub = u0 + w * k / n_bars
        mesh.box_local('iron', ox, oy, dx, dy, nx, ny, ub - 0.018, ub + 0.018, d_outer - 0.04, d_outer, z0 + 0.02, z0 + height - 0.04)
    # Central gilt Louis XVI medallion accent
    um = 0.5 * (u0 + u1)
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, um - 0.18, um + 0.18, d_outer - 0.03, d_outer + 0.02, z0 + height * 0.35, z0 + height * 0.68)


def _add_oeil_de_boeuf_dormer(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    uc: float, z0: float,
    width: float = 1.15, height: float = 1.25, depth: float = 1.15,
) -> None:
    """Build an upper-tier lead-framed oeil-de-boeuf dormer on the steep mansard."""
    hw = width * 0.5
    # Lead dormer housing
    mesh.box_local('lead', ox, oy, dx, dy, nx, ny, uc - hw, uc + hw, -depth, 0.06, z0, z0 + height, top_m='lead')
    # Rounded/stepped lead hood on top
    mesh.box_local('lead', ox, oy, dx, dy, nx, ny, uc - hw * 0.78, uc + hw * 0.78, -depth * 0.85, 0.14, z0 + height, z0 + height + 0.22)
    mesh.box_local('lead', ox, oy, dx, dy, nx, ny, uc - hw * 0.45, uc + hw * 0.45, -depth * 0.6, 0.12, z0 + height + 0.22, z0 + height + 0.36)
    # Recessed oval-styled pane with dark/ivory cross-bar
    mesh.box_local('pane', ox, oy, dx, dy, nx, ny, uc - hw + 0.18, uc + hw - 0.18, 0.03, 0.09, z0 + 0.18, z0 + height - 0.16)
    mesh.box_local('ivory', ox, oy, dx, dy, nx, ny, uc - 0.025, uc + 0.025, 0.05, 0.11, z0 + 0.18, z0 + height - 0.16)
    mesh.box_local('ivory', ox, oy, dx, dy, nx, ny, uc - hw + 0.18, uc + hw - 0.18, 0.05, 0.11, z0 + height * 0.5 - 0.025, z0 + height * 0.5 + 0.025)


def _add_french_pavilion_dome(
    mesh: ArchMesh,
    cx: float, cy: float, z_base: float,
    l: float, w: float, h: float, ang: float,
) -> None:
    """Build a square-plan Edwardian French pavilion dome with lead ribs and gilt finial."""
    # Stone attic drum / base cornice
    mesh.block('stone', cx, cy, z_base, l, w, 0.85, ang, top='trim')
    mesh.block('trim', cx, cy, z_base + 0.85, l + 0.36, w + 0.36, 0.32, ang)

    # Steeply curved French pavilion dome approximated by 5 diminishing slate tiers
    z_cur = z_base + 1.17
    dome_h = h - 2.35
    tiers = [
        (0.98, 0.90, 0.26),
        (0.90, 0.78, 0.24),
        (0.78, 0.62, 0.22),
        (0.62, 0.44, 0.16),
        (0.44, 0.28, 0.12),
    ]
    c, s = cos(ang), sin(ang)
    for s_bot, s_top, frac in tiers:
        th = dome_h * frac
        ring_b = [
            (cx + u * c - v * s, cy + u * s + v * c, z_cur)
            for u, v in ((-l * s_bot / 2, -w * s_bot / 2), (l * s_bot / 2, -w * s_bot / 2),
                         (l * s_bot / 2, w * s_bot / 2), (-l * s_bot / 2, w * s_bot / 2))
        ]
        ring_t = [
            (cx + u * c - v * s, cy + u * s + v * c, z_cur + th)
            for u, v in ((-l * s_top / 2, -w * s_top / 2), (l * s_top / 2, -w * s_top / 2),
                         (l * s_top / 2, w * s_top / 2), (-l * s_top / 2, w * s_top / 2))
        ]
        for i in range(4):
            j = (i + 1) % 4
            mesh.face('slate_dark', [ring_b[i], ring_b[j], ring_t[j], ring_t[i]])
        # Lead corner ribs at each tier midpoint
        for i in range(4):
            mx = 0.5 * (ring_b[i][0] + ring_t[i][0])
            my = 0.5 * (ring_b[i][1] + ring_t[i][1])
            mesh.block('lead', mx, my, z_cur, 0.22, 0.22, th, ang)
        z_cur += th

    # Top lead flat platform, ornamental iron/lead cresting, and gilt finial
    top_l, top_w = l * 0.30, w * 0.30
    mesh.block('lead', cx, cy, z_cur, top_l, top_w, 0.24, ang)
    mesh.block('iron', cx, cy, z_cur + 0.24, top_l * 0.85, top_w * 0.85, 0.42, ang, top='lead')
    mesh.cylinder('gold', cx, cy, z_cur + 0.66, 0.14, 0.03, 0.58, n=8)


def _add_palm_court_lantern(
    mesh: ArchMesh,
    cx: float, cy: float, z_roof: float,
    l: float, w: float, ang: float,
) -> None:
    """Build the iconic central top-lit Palm Court glazed roof lantern."""
    # Raised Portland stone / lead upstand kerb
    mesh.block('trim', cx, cy, z_roof, l, w, 0.75, ang)
    # Glazed vertical clerestory band
    mesh.block('skylight', cx, cy, z_roof + 0.75, l - 0.35, w - 0.35, 0.85, ang)
    # Pitched/hipped glazed roof above clerestory
    c, s = cos(ang), sin(ang)
    hl, hw = (l - 0.20) * 0.5, (w - 0.20) * 0.5
    z1 = z_roof + 1.60
    z2 = z_roof + 2.65
    base_pts = [
        (cx + u * c - v * s, cy + u * s + v * c, z1)
        for u, v in ((-hl, -hw), (hl, -hw), (hl, hw), (-hl, hw))
    ]
    ridge_half = max(0.5, hl - hw * 0.85)
    r0 = (cx - ridge_half * c, cy - ridge_half * s, z2)
    r1 = (cx + ridge_half * c, cy + ridge_half * s, z2)
    mesh.face('skylight', [base_pts[0], base_pts[1], r1, r0])
    mesh.face('skylight', [base_pts[2], base_pts[3], r0, r1])
    mesh.face('skylight', [base_pts[1], base_pts[2], r1])
    mesh.face('skylight', [base_pts[3], base_pts[0], r0])
    # Iron ridge bar & structural glazing ribs
    mesh.block('iron', cx, cy, z2 - 0.05, ridge_half * 2.05, 0.16, 0.16, ang)
    for k in range(-2, 3):
        u_rib = k * (hl * 0.38)
        rx = cx + u_rib * c
        ry = cy + u_rib * s
        mesh.block('iron', rx, ry, z_roof + 0.75, 0.10, w - 0.28, 0.90, ang)


# ---------------------------------------------------------------------------
# Facade builders
# ---------------------------------------------------------------------------

def _build_aldwych_edge(
    mesh: ArchMesh,
    edge: dict,
    s_start: float,
    s_total: float,
    z_base: float,
    z_g1: float,
    z_podium: float,
    z_f2: float,
    z_f3: float,
    z_f4: float,
    z_frieze_top: float,
    z_entab_top: float,
    z_attic_top: float,
    z_mansard_top: float,
) -> None:
    """Build a segment of the curved 15-bay Portland stone Aldwych grand frontage."""
    p0 = edge['p0']
    ox, oy = p0[0], p0[1]
    dx, dy = edge['dir']
    nx, ny = edge['normal']
    L = edge['length']
    zg0 = edge['z_ground_0']
    zg1 = edge['z_ground_1']
    zg_mid = 0.5 * (zg0 + zg1)

    # Dark Aberdeen/Cornish granite street plinth following local ground slope
    mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, 0.0, L, -0.02, 0.14, z_base, zg_mid + 1.05)

    # Rusticated channelled Portland stone horizontal joints across Ground + Mezzanine podium
    z_joint = zg_mid + 1.45
    while z_joint < z_podium - 0.45:
        mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, 0.0, L, -0.01, 0.08, z_joint, z_joint + 0.12)
        z_joint += 0.68

    # Bold podium string course / balcony cornice at z_podium
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_podium - 0.35, m='trim', height=0.42, proj=0.44, steps=3, dentils=False)
    # Secondary string course above mezzanine base
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_g1 - 0.18, m='trim', height=0.22, proj=0.18, steps=2, dentils=False)

    # Architrave band above colossal order (z_f4)
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_f4 - 0.25, m='trim', height=0.38, proj=0.32, steps=2, dentils=False)

    # Deep stepped main entablature & dentil cornice above 5th-storey frieze
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_frieze_top, m='trim', height=0.68, proj=0.58, steps=3, dentils=True)

    # Parapet balustrade above main entablature
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, 0.0, L, -0.02, 0.20, z_entab_top, z_entab_top + 0.92)

    # Determine bay count for this facet (targeting ~3.7-3.9m per bay -> 15 bays across 57.8m)
    n_bays = max(2, int(round(L / 3.85)))
    bay_w = L / n_bays
    pavilion_span = 11.6  # West and East 3-bay pavilion wings

    for bi in range(n_bays):
        u_bay0 = bi * bay_w
        u_bay1 = (bi + 1) * bay_w
        uc = 0.5 * (u_bay0 + u_bay1)
        s_center = s_start + uc

        is_west_pav = s_center < pavilion_span
        is_east_pav = s_center > (s_total - pavilion_span)
        is_pavilion = is_west_pav or is_east_pav
        is_central_portal = abs(s_center - 0.5 * s_total) < 2.2
        is_west_portal = abs(s_center - 5.8) < 2.0
        is_east_portal = abs(s_center - (s_total - 5.8)) < 2.0

        win_hw = min(0.95, bay_w * 0.27)
        u0, u1 = uc - win_hw, uc + win_hw

        # --- Ground floor & Entrances ---
        if is_central_portal or is_west_portal or is_east_portal:
            # Grand canopied doorway portal
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny, u0 - 0.15, u1 + 0.15, zg_mid + 0.10, z_g1 - 0.35,
                reveal_m='trim', frame_m='bronze', glass_m='window_warm',
                sill_m='granite_dark', lintel_m='trim', recess=0.38,
                mullions=2, transoms=1, sill_proj=0.05, lintel_h=0.28, lintel_proj=0.14, keystone=True,
            )
            _add_entrance_canopy(
                mesh, ox, oy, dx, dy, nx, ny,
                u_bay0 + 0.15, u_bay1 - 0.15, z_g1 - 0.42,
                proj=2.25 if is_central_portal else 1.75,
                is_main=is_central_portal,
            )
        else:
            # Tall arched/headed hotel lounge & dining room windows in rusticated podium
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny, u0, u1, zg_mid + 1.05, z_g1 - 0.38,
                reveal_m='stone_warm', frame_m='timber_dark', glass_m='window_warm',
                sill_m='trim', lintel_m='trim', recess=0.28,
                mullions=1, transoms=2, sill_proj=0.14, lintel_h=0.26, lintel_proj=0.12, keystone=True,
            )

        # --- Mezzanine floor ---
        mesh.recessed_window(
            ox, oy, dx, dy, nx, ny, u0 + 0.06, u1 - 0.06, z_g1 + 0.35, z_podium - 0.55,
            reveal_m='stone_warm', frame_m='ivory', glass_m='pane',
            sill_m='trim', lintel_m='trim', recess=0.24,
            mullions=1, transoms=1, sill_proj=0.12, lintel_h=0.18, lintel_proj=0.08, keystone=True,
        )

        # --- Ornate wrought-iron balcony railing at Floor 2 (piano nobile) ---
        _add_ornate_balustrade(
            mesh, ox, oy, dx, dy, nx, ny,
            u_bay0 + 0.20, u_bay1 - 0.20, z_podium + 0.08,
            d_outer=0.52, height=0.95, with_stone_slab=False,
        )

        # --- Floor 2 (Piano Nobile) ---
        mesh.recessed_window(
            ox, oy, dx, dy, nx, ny, u0, u1, z_podium + 0.32, z_f2 - 0.58,
            reveal_m='trim', frame_m='ivory', glass_m='pane',
            sill_m='trim', lintel_m='trim', recess=0.26,
            mullions=1, transoms=2, sill_proj=0.14, lintel_h=0.24, lintel_proj=0.12,
            pediment='triangular' if (is_pavilion or bi % 2 == 0) else 'cornice',
        )

        # --- Floor 3 (with second level of ornate iron balcony railings!) ---
        mesh.recessed_window(
            ox, oy, dx, dy, nx, ny, u0, u1, z_f2 + 0.52, z_f3 - 0.52,
            reveal_m='trim', frame_m='ivory', glass_m='pane',
            sill_m='trim', lintel_m='trim', recess=0.24,
            mullions=1, transoms=1, sill_proj=0.14, lintel_h=0.22, lintel_proj=0.10,
            pediment='cornice',
        )
        _add_ornate_balustrade(
            mesh, ox, oy, dx, dy, nx, ny,
            u0 - 0.12, u1 + 0.12, z_f2 + 0.52,
            d_outer=0.40, height=0.82, with_stone_slab=True,
        )

        # --- Floor 4 ---
        mesh.recessed_window(
            ox, oy, dx, dy, nx, ny, u0, u1, z_f3 + 0.52, z_f4 - 0.52,
            reveal_m='trim', frame_m='ivory', glass_m='pane',
            sill_m='trim', lintel_m='trim', recess=0.24,
            mullions=1, transoms=1, sill_proj=0.12, lintel_h=0.20, lintel_proj=0.09,
            keystone=True,
        )

        # --- Floor 5 (Sculptural Frieze Level) ---
        mesh.recessed_window(
            ox, oy, dx, dy, nx, ny, u0 + 0.08, u1 - 0.08, z_f4 + 0.55, z_frieze_top - 0.45,
            reveal_m='trim', frame_m='ivory', glass_m='pane',
            sill_m='trim', lintel_m='trim', recess=0.22,
            mullions=1, transoms=1, sill_proj=0.10, lintel_h=0.16, lintel_proj=0.08,
        )

        # --- Pier articulation between bays: Colossal Ionic columns (center) vs Giant pilasters (pavilion wings) ---
        u_pier = u_bay0
        if bi > 0:
            if is_pavilion:
                mesh.pilaster(
                    ox, oy, dx, dy, nx, ny, u_pier, z_podium, z_f4,
                    width=0.72, proj=0.24, m='trim', base_h=0.55, cap_h=0.52,
                )
            else:
                _add_ionic_column(
                    mesh, ox, oy, dx, dy, nx, ny, u_pier, 0.34, z_podium, z_f4,
                    radius=0.32, stone_m='stone', trim_m='trim',
                )
            # Bas-relief cherub sculptural panel on the 5th-storey frieze pier
            mesh.box_local(
                'stone_warm', ox, oy, dx, dy, nx, ny,
                u_pier - 0.44, u_pier + 0.44, 0.0, 0.12,
                z_f4 + 0.65, z_frieze_top - 0.55,
            )
            mesh.box_local(
                'trim', ox, oy, dx, dy, nx, ny,
                u_pier - 0.30, u_pier + 0.30, 0.08, 0.18,
                z_f4 + 0.90, z_frieze_top - 0.80,
            )
            # Classical stone urn crowning the main entablature above pier
            if bi % 2 == 1 or is_pavilion:
                _add_urn_on_pedestal(mesh, ox, oy, dx, dy, nx, ny, u_pier, 0.24, z_entab_top + 0.92, m='trim')

        # --- Attic storey (Floor 6) & Two Tiers of Mansard Dormers ---
        if is_pavilion:
            # Pavilion wings carry a prominent two-level Portland stone attic flush with the facade
            mesh.box_local('stone', ox, oy, dx, dy, nx, ny, u_bay0, u_bay1, -0.45, 0.06, z_entab_top, z_attic_top + 0.80)
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny, u0 + 0.08, u1 - 0.08, z_entab_top + 1.15, z_attic_top + 0.15,
                reveal_m='trim', frame_m='ivory', glass_m='pane',
                sill_m='trim', lintel_m='trim', recess=0.20,
                mullions=1, transoms=1, sill_proj=0.10, lintel_h=0.18, lintel_proj=0.10,
                pediment='triangular',
            )
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, u_bay0, u_bay1, z_attic_top + 0.55, m='trim', height=0.35, proj=0.28, steps=2)
        else:
            # Central bays: recessed attic behind parapet + 2 tiers of mansard dormers
            # Lower tier: pedimented stone dormer
            d_ox = ox - 0.85 * nx
            d_oy = oy - 0.85 * ny
            mesh.dormer_window(
                d_ox, d_oy, dx, dy, nx, ny, uc, z_attic_top + 0.20,
                width=1.45, height=1.85, depth=1.35,
                cheek_m='trim', frame_m='ivory', glass_m='pane', roof_m='trim',
            )
            # Upper tier: lead-framed oeil-de-boeuf dormer
            d2_ox = ox - 1.65 * nx
            d2_oy = oy - 1.65 * ny
            _add_oeil_de_boeuf_dormer(
                mesh, d2_ox, d2_oy, dx, dy, nx, ny, uc, z_attic_top + 2.65,
                width=1.12, height=1.22, depth=1.15,
            )

    # End pilasters at facet corners
    for u_end in (0.38, L - 0.38):
        mesh.pilaster(ox, oy, dx, dy, nx, ny, u_end, z_podium, z_f4, width=0.68, proj=0.22, m='trim', base_h=0.50, cap_h=0.45)


def _build_tavistock_edge(
    mesh: ArchMesh,
    edge: dict,
    z_base: float,
    z_g1: float,
    z_podium: float,
    z_f2: float,
    z_f3: float,
    z_f4: float,
    z_frieze_top: float,
    z_entab_top: float,
    z_attic_top: float,
) -> None:
    """Build the 60m rear elevation facing Tavistock Street (London brick + Portland stone dressings)."""
    p0 = edge['p0']
    ox, oy = p0[0], p0[1]
    dx, dy = edge['dir']
    nx, ny = edge['normal']
    L = edge['length']
    zg_mid = 0.5 * (edge['z_ground_0'] + edge['z_ground_1'])

    # Granite plinth + Portland stone ground/mezzanine podium base
    mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, 0.0, L, -0.02, 0.12, z_base, zg_mid + 0.90)
    mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, 0.0, L, -0.02, 0.06, zg_mid + 0.90, z_podium)

    # Horizontal stone string courses and main rear cornice
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_podium - 0.25, m='trim', height=0.30, proj=0.28, steps=2)
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_f4 - 0.18, m='trim', height=0.24, proj=0.20, steps=2)
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_frieze_top, m='trim', height=0.50, proj=0.42, steps=3, dentils=False)
    # Stone parapet coping
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, 0.0, L, -0.02, 0.16, z_entab_top, z_entab_top + 0.72)

    # 13 regular Edwardian bays along the 60m Tavistock Street elevation
    n_bays = 13
    bay_w = L / n_bays
    floor_bands = [
        (z_podium + 0.45, z_f2 - 0.50, 'cornice'),
        (z_f2 + 0.50, z_f3 - 0.50, None),
        (z_f3 + 0.50, z_f4 - 0.50, None),
        (z_f4 + 0.55, z_frieze_top - 0.45, None),
    ]

    for bi in range(n_bays):
        uc = (bi + 0.5) * bay_w
        u0, u1 = uc - 0.85, uc + 0.85

        # Ground-floor service / staff / bar entrance windows
        if bi == 6:
            # Rear carriage / service archway
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny, u0 - 0.35, u1 + 0.35, zg_mid + 0.05, z_g1 + 0.20,
                reveal_m='trim', frame_m='shopfront_dark', glass_m='window_warm',
                sill_m='granite_dark', lintel_m='trim', recess=0.35,
                mullions=1, transoms=1, sill_proj=0.04, lintel_h=0.28, lintel_proj=0.14, keystone=True,
            )
        else:
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny, u0, u1, zg_mid + 0.95, z_g1 - 0.25,
                reveal_m='trim', frame_m='timber_dark', glass_m='pane',
                sill_m='trim', lintel_m='trim', recess=0.24,
                mullions=1, transoms=0, sill_proj=0.12, lintel_h=0.20, lintel_proj=0.09, keystone=True,
            )

        # Mezzanine window
        mesh.recessed_window(
            ox, oy, dx, dy, nx, ny, u0 + 0.05, u1 - 0.05, z_g1 + 0.35, z_podium - 0.45,
            reveal_m='trim', frame_m='ivory', glass_m='pane',
            sill_m='trim', lintel_m='trim', recess=0.20,
            mullions=1, transoms=0, sill_proj=0.10, lintel_h=0.16, lintel_proj=0.07,
        )

        # Upper brick floors (Floors 2-5) with Portland stone dressings
        for zb, zt, ped in floor_bands:
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny, u0, u1, zb, zt,
                reveal_m='trim', frame_m='ivory', glass_m='pane',
                sill_m='trim', lintel_m='trim', recess=0.22,
                mullions=1, transoms=1, sill_proj=0.12, lintel_h=0.18, lintel_proj=0.08,
                keystone=(ped is None), pediment=ped,
            )

        # End bay stone quoins / pilasters framing the Tavistock elevation
        if bi in (0, 3, 9, 12):
            u_pil = bi * bay_w + (0.35 if bi == 0 else (bay_w - 0.35 if bi == 12 else 0.0))
            mesh.pilaster(ox, oy, dx, dy, nx, ny, u_pil, z_podium, z_f4, width=0.58, proj=0.14, m='trim', base_h=0.40, cap_h=0.35)

        # Mansard dormers on Tavistock side (alternating bays to keep clean rhythm & face budget)
        if bi % 2 == 0:
            d_ox = ox - 0.85 * nx
            d_oy = oy - 0.85 * ny
            mesh.dormer_window(
                d_ox, d_oy, dx, dy, nx, ny, uc, z_attic_top + 0.25,
                width=1.35, height=1.75, depth=1.25,
                cheek_m='lead', frame_m='ivory', glass_m='pane', roof_m='lead',
            )


def _build_courtyard_edge(
    mesh: ArchMesh,
    edge: dict,
    z_podium: float,
    z_f2: float,
    z_f3: float,
    z_f4: float,
    z_frieze_top: float,
) -> None:
    """Build recessed sash windows and modest stone bands on exposed side lightwell edges."""
    p0 = edge['p0']
    ox, oy = p0[0], p0[1]
    dx, dy = edge['dir']
    nx, ny = edge['normal']
    L = edge['length']
    if L < 3.5:
        return

    # Modest flush-ish stone sill bands
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.2, L - 0.2, z_podium - 0.15, m='trim', height=0.22, proj=0.12, steps=1)
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.2, L - 0.2, z_frieze_top, m='trim', height=0.30, proj=0.16, steps=2)

    n_bays = max(1, int(L / 5.0))
    bay_w = L / n_bays
    floor_bands = [
        (z_podium + 0.55, z_f2 - 0.55),
        (z_f2 + 0.55, z_f3 - 0.55),
        (z_f3 + 0.55, z_f4 - 0.55),
        (z_f4 + 0.60, z_frieze_top - 0.50),
    ]
    for bi in range(n_bays):
        uc = (bi + 0.5) * bay_w
        if uc < 1.1 or uc > L - 1.1:
            continue
        u0, u1 = uc - 0.72, uc + 0.72
        for zb, zt in floor_bands:
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny, u0, u1, zb, zt,
                reveal_m='trim', frame_m='ivory', glass_m='pane',
                sill_m='trim', lintel_m='trim', recess=0.18,
                mullions=1, transoms=0, sill_proj=0.08, lintel_h=0.14, lintel_proj=0.06,
            )


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def build_refined(spec: dict) -> list:
    """Build the refined ArchMesh payload for The Waldorf Hilton, London (OSM 484870412)."""
    mesh = ArchMesh(spec['label'])

    poly_spec = spec['polygons'][0]
    ext_pts = poly_spec['exterior']
    edges = poly_spec['edges']
    poly = sh.orient_polygons(sg.Polygon(ext_pts))

    # Vertical datum levels anchored to ground & LiDAR (p50=46.4, p75=48.83, p95=50.69, z_max=50.30)
    z_base = spec['z_ground_min'] - 0.60     # 15.09m (cleanly grounded on sloped streets)
    z_g1 = 21.60                             # Top of tall ground floor (~5.5m above Aldwych)
    z_podium = 25.00                         # Top of channelled ground+mezzanine podium
    z_f2 = 28.80                             # Floor 2 (piano nobile)
    z_f3 = 32.40                             # Floor 3
    z_f4 = 36.00                             # Floor 4 (top of colossal Ionic order)
    z_frieze_top = 39.50                     # Top of 5th-storey sculptural frieze
    z_entab_top = 40.18                      # Top of main entablature cornice
    z_attic_top = 43.60                      # Eave of steep slate mansard roof
    z_mansard_top = 49.40                    # Flat lead roof deck (matches lidar_p75=48.83 / p95=50.69)

    # Identify edge roles
    # Edges 5, 6, 7, 8, 9 form the 57.8m curving Aldwych frontage
    aldwych_indices = {5, 6, 7, 8, 9}
    tavistock_idx = 15

    # 1. Build base structural shell walls per edge with authentic front/rear material split
    #    - Aldwych curving frontage (edges 5..9): Portland stone ('stone')
    #    - Party walls (edges 0, 4, 10, 14): clean London stock/warm masonry ('stone_warm' / 'brick')
    #    - Tavistock Street rear & side lightwells: London brick ('brick') above stone base
    for ei, edge in enumerate(edges):
        p0, p1 = edge['p0'], edge['p1']
        if ei in aldwych_indices:
            wall_m = 'stone'
            top_z = z_entab_top
        elif edge['is_party_wall']:
            wall_m = 'stone_warm'
            top_z = z_attic_top
        else:
            wall_m = 'brick'
            top_z = z_entab_top
        mesh.face(wall_m, [
            (p0[0], p0[1], z_base),
            (p1[0], p1[1], z_base),
            (p1[0], p1[1], top_z),
            (p0[0], p0[1], top_z),
        ])

    # Recessed attic storey wall between z_entab_top and z_attic_top (set back 0.45m from street facades)
    attic_poly = poly.buffer(-0.45, join_style=2)
    if attic_poly.is_empty:
        attic_poly = poly
    mesh.extrude_polygon_walls('stone', attic_poly, z_entab_top - 0.05, z_attic_top)
    mesh.cap_polygon('lead', poly, z_entab_top)

    # 2. Build detailed Aldwych curved frontage (15 bays across edges 5..9)
    s_total = sum(edges[i]['length'] for i in sorted(aldwych_indices))
    s_cur = 0.0
    for ei in sorted(aldwych_indices):
        _build_aldwych_edge(
            mesh, edges[ei], s_cur, s_total,
            z_base, z_g1, z_podium, z_f2, z_f3, z_f4,
            z_frieze_top, z_entab_top, z_attic_top, z_mansard_top,
        )
        s_cur += edges[ei]['length']

    # 3. Build detailed Tavistock Street rear elevation (edge 15)
    _build_tavistock_edge(
        mesh, edges[tavistock_idx],
        z_base, z_g1, z_podium, z_f2, z_f3, z_f4,
        z_frieze_top, z_entab_top, z_attic_top,
    )

    # 4. Build exposed side lightwell / courtyard elevations (non-party, non-Aldwych, non-Tavistock)
    for ei, edge in enumerate(edges):
        if ei in aldwych_indices or ei == tavistock_idx or edge['is_party_wall']:
            continue
        _build_courtyard_edge(mesh, edge, z_podium, z_f2, z_f3, z_f4, z_frieze_top)

    # 5. Steep Slate Mansard Roof with lead ridges and parapet coping
    inner_roof = mesh.mansard_roof(
        attic_poly, z_attic_top, z_mansard_top,
        inset=2.25, slope_m='slate', cap_m='lead', parapet_m='trim', parapet_h=0.35,
    )

    # Lead ridge coping trim around the top edge of the mansard
    if hasattr(inner_roof, 'exterior') and not inner_roof.is_empty:
        r_pts = list(inner_roof.exterior.coords)
        for a, b in zip(r_pts, r_pts[1:]):
            seg_l = hypot(b[0] - a[0], b[1] - a[1])
            if seg_l > 0.5:
                mx, my = 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])
                ang = atan2(b[1] - a[1], b[0] - a[0])
                mesh.block('lead', mx, my, z_mansard_top, seg_l, 0.24, 0.22, ang)

    # 6. Two Square-Plan French Pavilion Domes crowning the West & East Aldwych pavilion wings
    #    West pavilion wing centered behind Edge 5 / Edge 6 corner, inset ~5.2m into building
    e5 = edges[5]
    w_ang = atan2(e5['dir'][1], e5['dir'][0])
    w_cx = e5['p0'][0] + 5.2 * e5['dir'][0] - 5.2 * e5['normal'][0]
    w_cy = e5['p0'][1] + 5.2 * e5['dir'][1] - 5.2 * e5['normal'][1]
    _add_french_pavilion_dome(mesh, w_cx, w_cy, z_attic_top + 0.55, l=8.4, w=7.6, h=6.6, ang=w_ang)

    #    East pavilion wing centered near the eastern 11m of Edge 9, inset ~5.2m into building
    e9 = edges[9]
    e_ang = atan2(e9['dir'][1], e9['dir'][0])
    e_cx = e9['p1'][0] - 5.6 * e9['dir'][0] - 5.2 * e9['normal'][0]
    e_cy = e9['p1'][1] - 5.6 * e9['dir'][1] - 5.2 * e9['normal'][1]
    _add_french_pavilion_dome(mesh, e_cx, e_cy, z_attic_top + 0.55, l=8.4, w=7.6, h=6.6, ang=e_ang)

    # 7. Central Top-Lit Palm Court Glazed Roof Lantern (inside flat lead roof deck)
    c_pt = poly.representative_point()
    e7 = edges[7]
    c_ang = atan2(e7['dir'][1], e7['dir'][0])
    _add_palm_court_lantern(mesh, c_pt.x, c_pt.y, z_mansard_top, l=15.5, w=9.2, ang=c_ang)

    # 8. Authentic Edwardian Chimney Stacks with Terracotta Pots + Discreet Roof Plant Enclosures
    e15 = edges[15]
    t_ang = atan2(e15['dir'][1], e15['dir'][0])
    chimney_fracs = (0.18, 0.42, 0.62, 0.84)
    for frac in chimney_fracs:
        u_ch = frac * e15['length']
        chx = e15['p0'][0] + u_ch * e15['dir'][0] - 5.5 * e15['normal'][0]
        chy = e15['p0'][1] + u_ch * e15['dir'][1] - 5.5 * e15['normal'][1]
        if poly.contains(sg.Point(chx, chy)):
            mesh.chimney_stack(
                chx, chy, z_mansard_top - 0.15,
                l=2.4, w=1.05, h=2.55, ang=t_ang,
                body_m='brick', cap_m='trim', pot_m='terracotta', n_pots=4,
            )

    # Discreet louvered hotel HVAC plant screens flanking the Palm Court lantern on the flat roof
    for side in (-1.0, 1.0):
        px = c_pt.x + side * 14.5 * cos(c_ang) - 2.0 * sin(c_ang)
        py = c_pt.y + side * 14.5 * sin(c_ang) + 2.0 * cos(c_ang)
        if poly.contains(sg.Point(px, py)):
            mesh.block('zinc', px, py, z_mansard_top, 5.4, 3.6, 1.75, c_ang, top='lead')
            mesh.block('iron', px, py, z_mansard_top + 0.35, 5.52, 3.72, 1.05, c_ang, top='zinc')

    return mesh.to_payload()
