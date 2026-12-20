"""High-detail 3D architectural model for Milford House, 190 Strand (OSM ID: 390047507).

Real-world building:
  Milford House, part of the 190 Strand residential development (WC2R) designed by
  GRID Architects for St Edward / Berkeley Homes (WAF 2015 finalist, completed c. 2017-2018).
  Occupies the NE block along Milford Lane (East elevation) and faces the private
  residents' landscaped garden courtyard to the West.

Architectural language:
  - Contemporary Beaux-Arts / Neo-Classical interpretation inspired by the Strand & Aldwych
  - Portland stone-faced precast concrete pier-and-lintel grid with fluted pilasters
  - Dark granite plinth stepping cleanly along the sloped Milford Lane frontage
  - Rusticated double-height-proportioned classical ground storey with central bronze-canopied
    Milford House entrance portal and west garden colonnade
  - Deeply recessed vertical French-window bays with dark bronze mullions/transoms and
    signature laser-cut bronze filigree Juliet balustrades
  - Projecting stepped classical dentil cornice and stone parapet balustrade
  - Two-storey veil-like sloped bronze filigree mansard crown enclosing recessed glazed
    penthouse apartments and planted roof terraces, topped by a glazed roof lantern and
    louvered plant enclosure
"""
from __future__ import annotations

from math import atan2, hypot
import shapely.geometry as sg
import shapely as sh

from refined_buildings.common import ArchMesh


def _sloped_box(
    mesh: ArchMesh,
    mat: str,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float,
    d0_bot: float, d1_bot: float,
    d0_top: float, d1_top: float,
    z0: float, z1: float,
    top_m: str | None = None,
) -> None:
    """Create a sloped/sheared 3D prism in edge-local coordinates (for mansard ribs/fins)."""
    if u1 <= u0 + 1e-5 or z1 <= z0 + 1e-5:
        return

    def P(u: float, d: float, z: float) -> tuple[float, float, float]:
        return (ox + u * dx + d * nx, oy + u * dy + d * ny, z)

    a0, b0 = P(u0, d0_bot, z0), P(u1, d0_bot, z0)
    c0, e0 = P(u1, d1_bot, z0), P(u0, d1_bot, z0)
    a1, b1 = P(u0, d0_top, z1), P(u1, d0_top, z1)
    c1, e1 = P(u1, d1_top, z1), P(u0, d1_top, z1)

    cross = dx * ny - dy * nx
    if cross < 0:
        mesh.quad(mat, e0, c0, c1, e1)          # Front (+d)
        mesh.quad(mat, b0, a0, a1, b1)          # Back (-d)
        mesh.quad(mat, c0, b0, b1, c1)          # Right (+u)
        mesh.quad(mat, a0, e0, e1, a1)          # Left (-u)
        mesh.quad(top_m or mat, e1, c1, b1, a1) # Top (+z)
        mesh.quad(mat, a0, b0, c0, e0)          # Bottom (-z)
    else:
        mesh.quad(mat, c0, e0, e1, c1)
        mesh.quad(mat, a0, b0, b1, a1)
        mesh.quad(mat, b0, c0, c1, b1)
        mesh.quad(mat, e0, a0, a1, e1)
        mesh.quad(top_m or mat, a1, b1, c1, e1)
        mesh.quad(mat, e0, c0, b0, a0)


def _bronze_filigree_balustrade(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z0: float,
    proj: float = 0.24,
    height: float = 1.02,
    deep_balcony: bool = False,
) -> None:
    """Signature 190 Strand laser-cut bronze filigree Juliet or shallow balcony balustrade."""
    w = u1 - u0
    if w < 0.5:
        return
    d_out = 0.52 if deep_balcony else proj
    # Stone balcony / sill slab
    if deep_balcony:
        mesh.box_local('trim', ox, oy, dx, dy, nx, ny, u0 - 0.14, u1 + 0.14, -0.04, d_out + 0.05, z0 - 0.18, z0 + 0.02)
        # Side returns of deep balcony railing
        mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, u0 - 0.10, u0 - 0.04, 0.0, d_out, z0 + height - 0.06, z0 + height)
        mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, u1 + 0.04, u1 + 0.10, 0.0, d_out, z0 + height - 0.06, z0 + height)
        mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, u0 - 0.09, u0 - 0.05, d_out * 0.5 - 0.02, d_out * 0.5 + 0.02, z0 + 0.02, z0 + height - 0.05)
        mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, u1 + 0.05, u1 + 0.09, d_out * 0.5 - 0.02, d_out * 0.5 + 0.02, z0 + 0.02, z0 + height - 0.05)

    # Top and bottom bronze rails
    bu0, bu1 = u0 - 0.08, u1 + 0.08
    mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, bu0, bu1, d_out - 0.06, d_out, z0 + height - 0.06, z0 + height)
    mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, bu0, bu1, d_out - 0.05, d_out - 0.01, z0 + 0.04, z0 + 0.10)
    # Mid decorative filigree band
    z_mid = z0 + height * 0.52
    mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, bu0 + 0.04, bu1 - 0.04, d_out - 0.045, d_out - 0.015, z_mid - 0.02, z_mid + 0.02)

    # Vertical filigree mullions (lace-like vertical rhythm)
    n_bars = max(5, int(w / 0.28))
    for k in range(n_bars + 1):
        ub = bu0 + (bu1 - bu0) * k / n_bars
        thick = 0.024 if (k == 0 or k == n_bars or k == n_bars // 2) else 0.014
        mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, ub - thick, ub + thick, d_out - 0.05, d_out - 0.01, z0 + 0.04, z0 + height - 0.05)


def _build_exposed_facade(
    mesh: ArchMesh,
    edge: dict,
    z_base: float,
    z_gf_top: float,
    storey_heights: list[float],
    z_parapet_top: float,
    is_street_front: bool,
) -> list[tuple[float, float]]:
    """Build a full 3D Beaux-Arts / Neo-Classical facade along an exposed edge.

    Returns list of bay center u-coordinates for aligning upper mansard ribs.
    """
    ox, oy = edge['p0']
    dx, dy = edge['dir']
    nx, ny = edge['normal']
    L = edge['length']
    zg0, zg1 = edge['z_ground_0'], edge['z_ground_1']
    zg_hi = max(zg0, zg1)

    recess = 0.28
    wall_back = -0.34

    # Bay layout: 7 rhythmic bays on Milford Lane (22.55m), 5 bays on West courtyard (16.87m)
    n_bays = 7 if L > 20.0 else 5
    end_margin = 1.15 if L > 20.0 else 0.95
    usable = L - 2.0 * end_margin
    pitch = usable / n_bays
    win_w = min(1.88, pitch * 0.62)

    bay_centers = [end_margin + (i + 0.5) * pitch for i in range(n_bays)]
    bay_spans = [(uc - win_w * 0.5, uc + win_w * 0.5) for uc in bay_centers]

    # ------------------------------------------------------------------
    # 1. SOLID DARK GRANITE PLINTH & RUSTICATED GROUND FLOOR
    # ------------------------------------------------------------------
    z_plinth = zg_hi + 0.55  # Solid plinth coping above highest ground point on this edge
    # Sub-ground & sloped dark granite base
    mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, 0.0, L, wall_back, 0.06, z_base, z_plinth)
    # Moulded Portland stone plinth capping
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, -0.02, L + 0.02, -0.02, 0.11, z_plinth, z_plinth + 0.16)

    # Ground floor height: z_plinth + 0.16 .. z_gf_top
    z_gf0 = z_plinth + 0.16
    z_gf_win0 = z_gf0 + 0.35
    z_gf_win1 = z_gf_top - 0.58

    # Solid spandrel below and above ground-floor openings
    mesh.box_local('stone', ox, oy, dx, dy, nx, ny, 0.0, L, wall_back, 0.0, z_gf0, z_gf_win0)
    mesh.box_local('stone', ox, oy, dx, dy, nx, ny, 0.0, L, wall_back, 0.0, z_gf_win1, z_gf_top)

    # Ground-floor rusticated piers between openings
    prev_u = 0.0
    for idx, (u0, u1) in enumerate(bay_spans):
        is_portal = is_street_front and (idx == n_bays // 2)
        op_u0 = u0 - (0.18 if is_portal else 0.0)
        op_u1 = u1 + (0.18 if is_portal else 0.0)
        op_z0 = z_plinth - 0.45 if is_portal else z_gf_win0

        # Pier left of this opening
        if op_u0 > prev_u + 0.05:
            mesh.box_local('stone', ox, oy, dx, dy, nx, ny, prev_u, op_u0, wall_back, 0.0, z_gf_win0, z_gf_win1)
            # Horizontal rustication channel blocks on ground-floor stone piers
            n_rust = 5
            rh = (z_gf_win1 - z_gf_win0) / n_rust
            for r in range(n_rust):
                rz0 = z_gf_win0 + r * rh + 0.05
                rz1 = z_gf_win0 + (r + 1) * rh - 0.05
                mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, prev_u + 0.04, op_u0 - 0.04, 0.0, 0.07, rz0, rz1)

        if is_portal:
            # Grand Milford House residential entrance portal
            # Deep portal reveal & dark bronze double doors with tall glazed fanlight
            mesh.box_local('stone_dark', ox, oy, dx, dy, nx, ny, op_u0, op_u1, -0.55, -0.46, op_z0, z_gf_win1)
            mesh.box_local('window_warm', ox, oy, dx, dy, nx, ny, op_u0 + 0.14, op_u1 - 0.14, -0.46, -0.40, op_z0 + 0.15, z_gf_win1 - 0.10)
            # Bronze portal surround & transom/mullion
            um = 0.5 * (op_u0 + op_u1)
            mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, op_u0, op_u0 + 0.14, -0.48, 0.06, op_z0, z_gf_win1)
            mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, op_u1 - 0.14, op_u1, -0.48, 0.06, op_z0, z_gf_win1)
            mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, um - 0.04, um + 0.04, -0.44, -0.34, op_z0 + 0.10, z_gf_win1 - 0.10)
            mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, op_u0 + 0.10, op_u1 - 0.10, -0.44, -0.32, z_gf_win1 - 0.92, z_gf_win1 - 0.82)
            # Entrance granite steps
            mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, op_u0 - 0.25, op_u1 + 0.25, 0.0, 0.55, z_base, op_z0 + 0.08)
            # Cantilevered bronze & glass entrance canopy
            mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, op_u0 - 0.35, op_u1 + 0.35, -0.02, 1.05, z_gf_win1 - 0.16, z_gf_win1 + 0.08, top_m='lead')
            # Flanking fluted stone portal pilasters
            mesh.pilaster(ox, oy, dx, dy, nx, ny, op_u0 - 0.22, z_gf0, z_gf_top, width=0.42, proj=0.22, m='trim')
            mesh.pilaster(ox, oy, dx, dy, nx, ny, op_u1 + 0.22, z_gf0, z_gf_top, width=0.42, proj=0.22, m='trim')
        else:
            # Tall ground-floor townhouse window / garden colonnade French door
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny,
                op_u0, op_u1, z_gf_win0, z_gf_win1,
                reveal_m='stone_warm',
                frame_m='bronze',
                glass_m='window_warm' if (idx % 2 == 0) else 'pane',
                sill_m='trim',
                lintel_m='trim',
                recess=recess,
                mullions=2,
                transoms=2,
                sill_proj=0.14,
                lintel_h=0.26,
                lintel_proj=0.12,
                keystone=True,
                pediment='cornice',
            )
            # Low ground-floor protective bronze guardrail on street front
            if is_street_front:
                mesh.box_local('iron', ox, oy, dx, dy, nx, ny, op_u0 - 0.05, op_u1 + 0.05, 0.08, 0.12, z_gf_win0 + 0.32, z_gf_win0 + 0.36)
        prev_u = op_u1

    # Final right-hand ground-floor pier
    if L > prev_u + 0.05:
        mesh.box_local('stone', ox, oy, dx, dy, nx, ny, prev_u, L, wall_back, 0.0, z_gf_win0, z_gf_win1)
        n_rust = 5
        rh = (z_gf_win1 - z_gf_win0) / n_rust
        for r in range(n_rust):
            rz0 = z_gf_win0 + r * rh + 0.05
            rz1 = z_gf_win0 + (r + 1) * rh - 0.05
            mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, prev_u + 0.04, L - 0.04, 0.0, 0.07, rz0, rz1)

    # Strong classical string-course cornice crowning ground floor
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_gf_top - 0.12, m='trim', height=0.38, proj=0.32, steps=3, dentils=False)

    # ------------------------------------------------------------------
    # 2. UPPER RESIDENTIAL STOREYS (L1..L5) — BEAUX-ARTS STONE GRID + FILIGREE
    # ------------------------------------------------------------------
    z_cur = z_gf_top + 0.26
    for s_idx, sh_h in enumerate(storey_heights):
        z_next = z_cur + sh_h
        is_piano = (s_idx == 0)
        is_top_main = (s_idx == len(storey_heights) - 1)

        # Tall French-window opening proportions
        sill_h = 0.22 if is_piano else (0.32 if not is_top_main else 0.45)
        head_drop = 0.42 if is_piano else 0.38
        zw0 = z_cur + sill_h
        zw1 = z_next - head_drop

        # Solid Portland stone spandrel below and above windows
        mesh.box_local('stone', ox, oy, dx, dy, nx, ny, 0.0, L, wall_back, 0.0, z_cur, zw0)
        mesh.box_local('stone', ox, oy, dx, dy, nx, ny, 0.0, L, wall_back, 0.0, zw1, z_next)

        # Piers & deeply recessed windows
        prev_u = 0.0
        for b_idx, (u0, u1) in enumerate(bay_spans):
            if u0 > prev_u + 0.04:
                mesh.box_local('stone', ox, oy, dx, dy, nx, ny, prev_u, u0, wall_back, 0.0, zw0, zw1)

            # Recessed window with dark bronze frame/mullions and stone architrave
            glass_choice = 'window_warm' if ((s_idx + b_idx) % 5 == 0) else 'pane'
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny,
                u0, u1, zw0, zw1,
                reveal_m='stone_warm',
                frame_m='bronze',
                glass_m=glass_choice,
                sill_m='trim',
                lintel_m='trim',
                recess=recess,
                mullions=1,
                transoms=2 if not is_top_main else 1,
                sill_proj=0.14,
                lintel_h=0.22,
                lintel_proj=0.10,
                keystone=is_piano,
                pediment='cornice' if is_piano else None,
            )

            # Signature 190 Strand laser-cut bronze filigree Juliet / shallow balconies
            if not is_top_main:
                is_deep = (not is_street_front and b_idx in (1, 3)) or (is_street_front and s_idx == 2 and b_idx in (1, 3, 5))
                _bronze_filigree_balustrade(
                    mesh, ox, oy, dx, dy, nx, ny,
                    u0, u1, zw0,
                    proj=0.22,
                    height=1.00,
                    deep_balcony=is_deep,
                )
            prev_u = u1

        if L > prev_u + 0.04:
            mesh.box_local('stone', ox, oy, dx, dy, nx, ny, prev_u, L, wall_back, 0.0, zw0, zw1)

        # Secondary projecting stone string course below top main storey (L5)
        if s_idx == len(storey_heights) - 2:
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_next - 0.10, m='trim', height=0.24, proj=0.24, steps=2, dentils=False)

        z_cur = z_next

    z_main_top = z_cur

    # ------------------------------------------------------------------
    # 3. GIANT-ORDER PORTLAND STONE PILASTERS BETWEEN BAYS (L1..L5)
    # ------------------------------------------------------------------
    pil_positions = [0.48, L - 0.48]
    for i in range(len(bay_centers) - 1):
        pil_positions.append(0.5 * (bay_centers[i] + bay_centers[i + 1]))
    for up in pil_positions:
        is_corner = (up < 0.8 or up > L - 0.8)
        mesh.pilaster(
            ox, oy, dx, dy, nx, ny,
            up, z_gf_top + 0.26, z_main_top,
            width=0.68 if is_corner else 0.46,
            proj=0.18 if is_corner else 0.14,
            m='trim',
            base_h=0.45,
            cap_h=0.45,
        )

    # ------------------------------------------------------------------
    # 4. GRAND CLASSICAL ENTABLATURE, DENTIL CORNICE & STONE PARAPET
    # ------------------------------------------------------------------
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_main_top - 0.12, m='trim', height=0.52, proj=0.48, steps=3, dentils=True)

    # Stone parapet wall with recessed balustrade panels above cornice
    z_p0 = z_main_top + 0.40
    mesh.box_local('stone', ox, oy, dx, dy, nx, ny, 0.0, L, -0.32, 0.04, z_p0, z_parapet_top - 0.14)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, -0.04, L + 0.04, -0.36, 0.10, z_parapet_top - 0.14, z_parapet_top)
    # Parapet dies aligned over pilasters
    for up in pil_positions:
        mesh.box_local('trim', ox, oy, dx, dy, nx, ny, up - 0.30, up + 0.30, -0.34, 0.10, z_p0, z_parapet_top + 0.06)

    return bay_centers


def _build_filigree_mansard_veil(
    mesh: ArchMesh,
    edge: dict,
    bay_centers: list[float],
    z_bot: float,
    z_top: float,
    d_bot: float = -0.20,
    d_top: float = -1.20,
) -> None:
    """Build 190 Strand's signature sloped laser-cut bronze filigree mansard veil."""
    ox, oy = edge['p0']
    dx, dy = edge['dir']
    nx, ny = edge['normal']
    L = edge['length']
    z_mid = 0.5 * (z_bot + z_top)
    d_mid = 0.5 * (d_bot + d_top)

    # Continuous sloped bronze eaves, mid-transom, and crown cornice rails
    _sloped_box(mesh, 'bronze', ox, oy, dx, dy, nx, ny, 0.10, L - 0.10, d_bot - 0.08, d_bot + 0.04, d_bot - 0.12, d_bot, z_bot, z_bot + 0.18)
    _sloped_box(mesh, 'bronze', ox, oy, dx, dy, nx, ny, 0.15, L - 0.15, d_mid - 0.08, d_mid + 0.05, d_mid - 0.12, d_mid + 0.01, z_mid - 0.10, z_mid + 0.12)
    _sloped_box(mesh, 'bronze', ox, oy, dx, dy, nx, ny, 0.20, L - 0.20, d_top - 0.06, d_top + 0.08, d_top - 0.10, d_top + 0.10, z_top - 0.22, z_top)

    # Structural sloped bronze ribs aligned with piers below
    rib_us = [0.22, L - 0.22]
    for i in range(len(bay_centers) - 1):
        rib_us.append(0.5 * (bay_centers[i] + bay_centers[i + 1]))
    rib_us.sort()

    for ur in rib_us:
        _sloped_box(
            mesh, 'bronze', ox, oy, dx, dy, nx, ny,
            ur - 0.11, ur + 0.11,
            d_bot - 0.12, d_bot + 0.03,
            d_top - 0.12, d_top + 0.03,
            z_bot, z_top,
        )

    # Fine vertical filigree screen fins in the spandrel & flanking zones of each bay
    for i in range(len(rib_us) - 1):
        ua, ub = rib_us[i] + 0.14, rib_us[i + 1] - 0.14
        span = ub - ua
        if span < 0.6:
            continue
        # Leave central terrace aperture open on lower mansard storey; fine filigree veil across upper storey & side cheeks
        open_u0 = ua + span * 0.20
        open_u1 = ub - span * 0.20
        # Side filigree fins (full height)
        for uf in (ua + 0.12, ua + 0.32, ub - 0.32, ub - 0.12):
            if ua < uf < ub:
                _sloped_box(
                    mesh, 'bronze', ox, oy, dx, dy, nx, ny,
                    uf - 0.025, uf + 0.025,
                    d_bot - 0.06, d_bot + 0.01,
                    d_top - 0.06, d_top + 0.01,
                    z_bot + 0.16, z_top - 0.20,
                )
        # Upper mansard filigree veil fins across full bay width (veil to upper roof terrace)
        n_fins = max(4, int((open_u1 - open_u0) / 0.38))
        for k in range(n_fins + 1):
            uf = open_u0 + (open_u1 - open_u0) * k / n_fins
            _sloped_box(
                mesh, 'bronze', ox, oy, dx, dy, nx, ny,
                uf - 0.02, uf + 0.02,
                d_mid - 0.05, d_mid + 0.01,
                d_top - 0.05, d_top + 0.01,
                z_mid + 0.10, z_top - 0.20,
            )
        # Terrace planter trough tucked just behind parapet
        mesh.box_local('stone_dark', ox, oy, dx, dy, nx, ny, open_u0, open_u1, -1.15, -0.42, z_bot - 0.20, z_bot + 0.28)
        mesh.box_local('lawn', ox, oy, dx, dy, nx, ny, open_u0 + 0.06, open_u1 - 0.06, -1.09, -0.48, z_bot + 0.26, z_bot + 0.42)


def build_refined(spec: dict) -> list:
    """Build Milford House (190 Strand, OSM 390047507) high-detail architectural mesh."""
    mesh = ArchMesh(spec['label'])

    poly_spec = spec['polygons'][0]
    poly = sh.orient_polygons(sg.Polygon(poly_spec['exterior'], poly_spec.get('interiors', [])))
    edges = poly_spec['edges']

    # Vertical datum & storey schedule (grounded cleanly below lowest sloped street point)
    z_base = spec['z_ground_min'] - 0.60  # 9.50m
    z_gf_top = 15.80                      # Tall classical rusticated ground storey
    storey_heights = [3.45, 3.35, 3.35, 3.35, 3.25]  # L1..L5 -> 16.75m total
    z_main_top = z_gf_top + 0.26 + sum(storey_heights)  # 32.81m
    z_parapet_top = z_main_top + 1.15     # 33.96m
    z_mansard_top = 40.30                 # 2-storey bronze filigree mansard crown (L6..L7)
    z_pent_roof = 40.25                   # Main flat roof deck

    # ------------------------------------------------------------------
    # 1. PARTY WALLS (clean masonry, zero windows or protruding cornices)
    #    & EXPOSED FACADES (Milford Lane East & Garden Courtyard West)
    # ------------------------------------------------------------------
    exposed_info = []
    for e in edges:
        if e['is_party_wall']:
            ox, oy = e['p0']
            px, py = e['p1']
            # Clean stone/render party wall flush with footprint edge from z_base to z_parapet_top
            mesh.quad(
                'stone_warm',
                (ox, oy, z_base), (px, py, z_base),
                (px, py, z_parapet_top), (ox, oy, z_parapet_top),
            )
            # Clean stone parapet coping flush inside party wall
            dx, dy = e['dir']
            nx, ny = e['normal']
            mesh.box_local('stone', ox, oy, dx, dy, nx, ny, 0.0, e['length'], -0.35, 0.0, z_parapet_top - 0.12, z_parapet_top)
        else:
            is_street_front = (e.get('nearest_street') == 'Milford Lane' and e.get('street_dist', 99.0) < 12.0)
            bay_centers = _build_exposed_facade(
                mesh, e, z_base, z_gf_top, storey_heights, z_parapet_top, is_street_front
            )
            exposed_info.append((e, bay_centers))

    # Solid bottom cap & terrace-level deck slab at z_main_top + 0.55
    z_terrace = z_main_top + 0.55
    mesh.cap_polygon('gravel', poly, z_terrace)

    # ------------------------------------------------------------------
    # 2. RECESSED 2-STOREY PENTHOUSE CORE (L6 & L7) BEHIND FILIGREE VEIL
    # ------------------------------------------------------------------
    pent_inset = 1.45
    pent_raw = poly.buffer(-pent_inset, join_style=2)
    pent_poly = pent_raw if pent_raw.geom_type == 'Polygon' else max(pent_raw.geoms, key=lambda g: g.area)
    pent_poly = sh.orient_polygons(pent_poly)

    # Build penthouse perimeter walls with glazed bronze-framed facades on exposed sides
    pent_pts = list(pent_poly.exterior.coords)
    for a, b in zip(pent_pts, pent_pts[1:]):
        seg_l = hypot(b[0] - a[0], b[1] - a[1])
        if seg_l < 0.2:
            continue
        dx = (b[0] - a[0]) / seg_l
        dy = (b[1] - a[1]) / seg_l
        nx, ny = dy, -dx
        # Check if this penthouse edge faces an exposed side (East/Milford Lane or West/Courtyard)
        is_exposed_pent = abs(nx) > 0.7
        if is_exposed_pent:
            # Two-storey floor-to-ceiling bronze-framed penthouse glazing
            mesh.box_local('pane', a[0], a[1], dx, dy, nx, ny, 0.0, seg_l, -0.24, -0.02, z_terrace, z_pent_roof)
            # Intermediate slab fascia & top bronze head beam
            z_p_mid = 0.5 * (z_terrace + z_pent_roof)
            mesh.box_local('bronze', a[0], a[1], dx, dy, nx, ny, -0.02, seg_l + 0.02, -0.26, 0.06, z_p_mid - 0.16, z_p_mid + 0.16)
            mesh.box_local('bronze', a[0], a[1], dx, dy, nx, ny, -0.02, seg_l + 0.02, -0.26, 0.06, z_pent_roof - 0.22, z_pent_roof)
            # Vertical bronze mullions & stone-clad piers
            n_mull = max(4, int(seg_l / 2.2))
            for k in range(n_mull + 1):
                um = seg_l * k / n_mull
                is_pier = (k == 0 or k == n_mull or k % 2 == 0)
                w_m = 0.22 if is_pier else 0.05
                mat_m = 'stone_warm' if is_pier else 'bronze'
                mesh.box_local(mat_m, a[0], a[1], dx, dy, nx, ny, max(0.0, um - w_m), min(seg_l, um + w_m), -0.26, 0.04, z_terrace, z_pent_roof)
        else:
            # Clean slate/lead mansard enclosure on party-wall sides
            mesh.quad(
                'slate_dark',
                (a[0], a[1], z_terrace), (b[0], b[1], z_terrace),
                (b[0], b[1], z_pent_roof), (a[0], a[1], z_pent_roof),
            )

    # Sloped slate/lead mansard cheeks on party-wall sides connecting outer parapet to penthouse roof
    outer_pts = list(poly.exterior.coords)
    pent_line = pent_poly.exterior
    for e in edges:
        if e['is_party_wall']:
            a, b = e['p0'], e['p1']
            pa = pent_line.interpolate(pent_line.project(sg.Point(a)))
            pb = pent_line.interpolate(pent_line.project(sg.Point(b)))
            mesh.face(
                'slate_dark',
                [(a[0], a[1], z_parapet_top - 0.15), (b[0], b[1], z_parapet_top - 0.15),
                 (pb.x, pb.y, z_pent_roof), (pa.x, pa.y, z_pent_roof)],
            )

    # Signature 190 Strand bronze filigree mansard veil on exposed facades
    for e, bay_centers in exposed_info:
        _build_filigree_mansard_veil(
            mesh, e, bay_centers,
            z_bot=z_parapet_top - 0.12,
            z_top=z_mansard_top,
            d_bot=-0.20,
            d_top=-1.20,
        )

    # ------------------------------------------------------------------
    # 3. ROOFSCAPE: LEAD ROOF DECK, GLAZED SKYLIGHT LANTERN & PLANT SCREEN
    # ------------------------------------------------------------------
    mesh.cap_polygon('lead', pent_poly, z_pent_roof)

    # Low roof coping parapet around pent_poly
    pent_in = pent_poly.buffer(-0.35, join_style=2)
    if not pent_in.is_empty and pent_in.area > 10.0:
        coping_ring = pent_poly.difference(pent_in)
        if not coping_ring.is_empty:
            mesh.extrude_polygon_walls('bronze', coping_ring, z_pent_roof - 0.02, z_pent_roof + 0.42)
            mesh.cap_polygon('lead', coping_ring, z_pent_roof + 0.42)

    # Align rooftop elements with the building's Milford Lane axis
    e_ref = max(edges, key=lambda item: item['length'])
    roof_ang = atan2(e_ref['dir'][1], e_ref['dir'][0])
    cx, cy = pent_poly.centroid.x, pent_poly.centroid.y

    # Recessed louvered acoustic plant enclosure (matching LiDAR p75=41.15 .. p95=42.44)
    px_off = cx + 2.8 * (e_ref['dir'][0]) - 1.2 * (e_ref['normal'][0])
    py_off = cy + 2.8 * (e_ref['dir'][1]) - 1.2 * (e_ref['normal'][1])
    if pent_poly.contains(sg.Point(px_off, py_off)):
        pl, pw, ph = 6.8, 4.2, 1.55
        mesh.block('zinc', px_off, py_off, z_pent_roof, pl, pw, ph, roof_ang, top='lead')
        # Horizontal bronze louvre bands around plant screen
        for k in range(3):
            mesh.block('bronze', px_off, py_off, z_pent_roof + 0.28 + k * 0.40, pl + 0.12, pw + 0.12, 0.14, roof_ang)

    # Glazed penthouse atrium skylight lantern
    sx_off = cx - 4.2 * (e_ref['dir'][0]) + 1.0 * (e_ref['normal'][0])
    sy_off = cy - 4.2 * (e_ref['dir'][1]) + 1.0 * (e_ref['normal'][1])
    if pent_poly.contains(sg.Point(sx_off, sy_off)):
        mesh.block('bronze', sx_off, sy_off, z_pent_roof, 4.8, 3.0, 0.35, roof_ang)
        mesh.block('skylight', sx_off, sy_off, z_pent_roof + 0.35, 4.4, 2.6, 0.65, roof_ang, top='glass_clear')
        mesh.block('bronze', sx_off, sy_off, z_pent_roof + 0.98, 4.6, 0.14, 0.10, roof_ang)
        mesh.block('bronze', sx_off, sy_off, z_pent_roof + 0.98, 0.14, 2.8, 0.10, roof_ang)

    # Compact rooftop maintenance / lift overrun & flue cowls
    lx_off = cx - 0.4 * (e_ref['dir'][0]) + 3.2 * (e_ref['normal'][0])
    ly_off = cy - 0.4 * (e_ref['dir'][1]) + 3.2 * (e_ref['normal'][1])
    if pent_poly.contains(sg.Point(lx_off, ly_off)):
        mesh.block('lead', lx_off, ly_off, z_pent_roof, 2.8, 2.2, 1.35, roof_ang, top='zinc')
        mesh.cylinder('steel', lx_off + 1.6, ly_off, z_pent_roof, 0.20, 0.18, 1.10, n=10)
        mesh.cylinder('steel', lx_off + 2.3, ly_off, z_pent_roof, 0.18, 0.16, 0.95, n=10)

    return mesh.to_payload()
