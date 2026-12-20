"""Refined architectural 3D model for Building #38 (OSM 161420166): Brunel the Sandwich Shop.

Real-world building:
  211 Strand (corner of Strand & Essex Street, near Devereux Court),
  Temple / Holborn, London WC2R 1AP.
  Narrow 4-storey + attic mansard (5 storeys total) historic Georgian/Victorian
  commercial townhouse on a faceted corner plot facing Strand and Essex Street.
  Features a traditional dark-painted timber London shopfront with granite stallriser,
  moulded pilasters, recessed glazed entrance and multi-pane display bays, gilded
  fascia signage and bracket lanterns; three upper storeys of warm red brick with
  stone string courses, recessed multi-pane sash windows with stone lintels, keystones,
  corbelled sills, and 1st-floor iron window guards; dentilled stone eave cornice
  and parapet; steep dark-slate mansard roof with lead-cheeked dormers, roof light,
  and a Victorian brick chimney stack with terracotta pots.
"""
from __future__ import annotations

from math import atan2
import shapely as sh
import shapely.geometry as sg

from refined_buildings.common import ArchMesh, VALID_MATERIALS


def _frame(edge: dict) -> tuple[float, float, float, float, float, float, float]:
    ox, oy = float(edge["p0"][0]), float(edge["p0"][1])
    dx, dy = float(edge["dir"][0]), float(edge["dir"][1])
    nx, ny = float(edge["normal"][0]), float(edge["normal"][1])
    return ox, oy, dx, dy, nx, ny, float(edge["length"])


def _box(
    mesh: ArchMesh,
    fr: tuple[float, float, float, float, float, float, float],
    m: str,
    u0: float,
    u1: float,
    d0: float,
    d1: float,
    z0: float,
    z1: float,
    **kw,
) -> None:
    ox, oy, dx, dy, nx, ny, _ = fr
    mesh.box_local(m, ox, oy, dx, dy, nx, ny, u0, u1, d0, d1, z0, z1, **kw)


def _build_shopfront(
    mesh: ArchMesh,
    edge: dict,
    z_base: float,
    z_gf_top: float,
    has_door: bool,
    has_sign: bool,
) -> None:
    """Traditional London sandwich shop / cafe frontage along Strand and Essex Street corner edges."""
    fr = _frame(edge)
    ox, oy, dx, dy, nx, ny, L = fr
    zg_hi = max(float(edge["z_ground_0"]), float(edge["z_ground_1"]))
    zg_lo = min(float(edge["z_ground_0"]), float(edge["z_ground_1"]))

    z_stall = zg_hi + 0.78
    z_fascia0 = z_gf_top - 0.68
    z_fascia1 = z_gf_top - 0.16

    # Grounded dark granite plinth/stallriser extending to foundation + timber sill bead + gold trim
    _box(mesh, fr, "granite_dark", 0.0, L, -0.26, 0.05, z_base, z_stall)
    _box(mesh, fr, "shopfront_dark", 0.0, L, -0.02, 0.09, z_stall - 0.06, z_stall + 0.05)
    _box(mesh, fr, "gold", 0.04, L - 0.04, 0.04, 0.08, z_stall - 0.13, z_stall - 0.08)

    # Determine bay layout from edge length
    if L >= 3.6:
        pil_w = 0.34
        pil_us = [0.17, L * 0.44, L - 0.17]
        n_bays = 2
    else:
        pil_w = min(0.30, L * 0.16)
        pil_us = [pil_w * 0.5, L - pil_w * 0.5]
        n_bays = 1

    # Moulded timber pilasters with granite plinth blocks and console brackets
    for up in pil_us:
        hw = pil_w * 0.5
        _box(mesh, fr, "shopfront_dark", up - hw, up + hw, -0.26, 0.11, z_stall, z_fascia0)
        _box(mesh, fr, "granite_dark", up - hw - 0.03, up + hw + 0.03, 0.0, 0.14, z_base, z_stall + 0.08)
        _box(mesh, fr, "gold", up - hw - 0.02, up + hw + 0.02, 0.04, 0.14, z_fascia0 - 0.28, z_fascia0 - 0.23)
        _box(mesh, fr, "shopfront_dark", up - hw - 0.05, up + hw + 0.05, 0.0, 0.18, z_fascia0 - 0.23, z_fascia0)
        # Console bracket under shopfront cornice
        _box(mesh, fr, "shopfront_dark", up - 0.11, up + 0.11, 0.06, 0.25, z_fascia0, z_fascia1)
        _box(mesh, fr, "gold", up - 0.08, up + 0.08, 0.22, 0.27, z_fascia0 + 0.07, z_fascia1 - 0.07)

    # Shopfront bays: recessed glazed doorway (if has_door) and warm-lit multi-pane display windows
    for idx in range(n_bays):
        u0 = pil_us[idx] + pil_w * 0.5
        u1 = pil_us[idx + 1] - pil_w * 0.5
        bw = u1 - u0
        if bw < 0.45:
            continue

        if has_door and idx == 0:
            z_step = zg_lo + 0.14
            z_dtop = z_fascia0 - 0.52
            inset_u = min(0.20, bw * 0.14)
            du0, du1 = u0 + inset_u, u1 - inset_u
            dm = 0.5 * (du0 + du1)
            # Recessed entrance reveal cheeks and granite threshold step
            _box(mesh, fr, "shopfront_dark", u0, du0, -0.26, 0.05, z_base, z_fascia0)
            _box(mesh, fr, "shopfront_dark", du1, u1, -0.26, 0.05, z_base, z_fascia0)
            _box(mesh, fr, "granite_dark", du0 - 0.04, du1 + 0.04, -0.26, 0.10, z_base, z_step)
            # Recessed dark timber door with glazed upper panel and brass/gold kickplate & bar
            _box(mesh, fr, "timber_dark", du0, du1, -0.24, -0.16, z_step, z_dtop)
            _box(mesh, fr, "window_warm", du0 + 0.12, du1 - 0.12, -0.17, -0.13, z_step + 0.92, z_dtop - 0.12)
            _box(mesh, fr, "timber_dark", dm - 0.025, dm + 0.025, -0.14, -0.11, z_step + 0.92, z_dtop - 0.12)
            _box(mesh, fr, "gold", du0 + 0.06, du1 - 0.06, -0.16, -0.13, z_step + 0.04, z_step + 0.18)
            _box(mesh, fr, "gold", du0 + 0.14, du1 - 0.14, -0.16, -0.11, z_step + 0.80, z_step + 0.85)
            # Transom bar & glazed fanlight
            _box(mesh, fr, "shopfront_dark", du0, du1, -0.22, 0.02, z_dtop, z_dtop + 0.10)
            _box(mesh, fr, "gold", du0, du1, -0.02, 0.04, z_dtop + 0.025, z_dtop + 0.07)
            _box(mesh, fr, "window_warm", du0 + 0.04, du1 - 0.04, -0.18, -0.13, z_dtop + 0.10, z_fascia0 - 0.04)
        else:
            zw0, zw1 = z_stall + 0.05, z_fascia0 - 0.04
            # Outer timber surround + recessed warm-lit display glass
            _box(mesh, fr, "shopfront_dark", u0, u0 + 0.08, -0.24, 0.04, zw0, zw1)
            _box(mesh, fr, "shopfront_dark", u1 - 0.08, u1, -0.24, 0.04, zw0, zw1)
            _box(mesh, fr, "shopfront_dark", u0, u1, -0.24, 0.04, zw1 - 0.08, zw1)
            _box(mesh, fr, "window_warm", u0 + 0.07, u1 - 0.07, -0.20, -0.14, zw0, zw1 - 0.07)
            # Slim ivory/gold inner sash framing + transom + vertical mullions
            _box(mesh, fr, "ivory", u0 + 0.07, u0 + 0.11, -0.15, -0.09, zw0, zw1 - 0.07)
            _box(mesh, fr, "ivory", u1 - 0.11, u1 - 0.07, -0.15, -0.09, zw0, zw1 - 0.07)
            _box(mesh, fr, "ivory", u0 + 0.07, u1 - 0.07, -0.15, -0.09, zw0, zw0 + 0.045)
            z_tr = zw0 + (zw1 - zw0) * 0.74
            _box(mesh, fr, "shopfront_dark", u0 + 0.07, u1 - 0.07, -0.16, -0.07, z_tr - 0.035, z_tr + 0.035)
            _box(mesh, fr, "gold", u0 + 0.07, u1 - 0.07, -0.08, -0.05, z_tr - 0.015, z_tr + 0.015)
            n_mull = 2 if bw >= 1.65 else 1
            for k in range(1, n_mull + 1):
                um = u0 + bw * k / (n_mull + 1)
                _box(mesh, fr, "shopfront_dark", um - 0.025, um + 0.025, -0.16, -0.08, zw0, zw1 - 0.07)
                _box(mesh, fr, "ivory", um - 0.012, um + 0.012, -0.09, -0.06, zw0, zw1 - 0.07)
            # Raised recessed panel on stallriser
            if bw > 0.70:
                _box(mesh, fr, "shopfront_dark", u0 + 0.10, u1 - 0.10, 0.04, 0.075, z_stall - 0.56, z_stall - 0.17)

    # Continuous dark fascia board with gilded border rules and signage plaque
    _box(mesh, fr, "shopfront_dark", -0.03, L + 0.03, -0.26, 0.13, z_fascia0, z_fascia1)
    if L > 1.0:
        _box(mesh, fr, "gold", 0.10, L - 0.10, 0.11, 0.15, z_fascia0 + 0.045, z_fascia0 + 0.08)
        _box(mesh, fr, "gold", 0.10, L - 0.10, 0.11, 0.15, z_fascia1 - 0.08, z_fascia1 - 0.045)
        for idx in range(n_bays):
            u0 = pil_us[idx] + pil_w * 0.55
            u1 = pil_us[idx + 1] - pil_w * 0.55
            if u1 - u0 > 0.65:
                _box(mesh, fr, "gold", u0 + 0.15, u1 - 0.15, 0.12, 0.15, z_fascia0 + 0.17, z_fascia1 - 0.17)

    # Projecting shopfront cornice with lead flashing
    mesh.cornice_band(
        ox, oy, dx, dy, nx, ny, -0.04, L + 0.04, z_fascia1,
        m="shopfront_dark", height=0.20, proj=0.30, steps=2,
    )
    _box(mesh, fr, "lead", -0.06, L + 0.06, -0.02, 0.32, z_fascia1 + 0.20, z_fascia1 + 0.24)

    # Traditional wall lantern on main Strand frontage pilaster
    if len(pil_us) >= 3:
        up = pil_us[1]
        _box(mesh, fr, "iron", up - 0.025, up + 0.025, 0.11, 0.38, z_fascia0 - 0.24, z_fascia0 - 0.19)
        _box(mesh, fr, "lamp_glow", up - 0.085, up + 0.085, 0.24, 0.42, z_fascia0 - 0.50, z_fascia0 - 0.24)
        _box(mesh, fr, "iron", up - 0.11, up + 0.11, 0.22, 0.44, z_fascia0 - 0.24, z_fascia0 - 0.17)
        _box(mesh, fr, "iron", up - 0.07, up + 0.07, 0.26, 0.40, z_fascia0 - 0.55, z_fascia0 - 0.50)

    # Projecting wrought-iron cafe/sandwich shop hanging sign near Strand corner
    if has_sign and L > 1.5:
        us = L - 0.55
        z_br = z_gf_top + 0.42
        _box(mesh, fr, "iron", us - 0.03, us + 0.03, 0.0, 0.92, z_br, z_br + 0.05)
        _box(mesh, fr, "iron", us - 0.025, us + 0.025, 0.0, 0.44, z_br - 0.28, z_br - 0.23)
        _box(mesh, fr, "shopfront_dark", us - 0.04, us + 0.04, 0.20, 0.84, z_br - 0.78, z_br - 0.06)
        _box(mesh, fr, "gold", us - 0.05, us + 0.05, 0.24, 0.80, z_br - 0.72, z_br - 0.67)
        _box(mesh, fr, "gold", us - 0.05, us + 0.05, 0.24, 0.80, z_br - 0.15, z_br - 0.10)
        _box(mesh, fr, "gold", us - 0.05, us + 0.05, 0.34, 0.70, z_br - 0.56, z_br - 0.28)


def _build_side_ground_floor(
    mesh: ArchMesh,
    edge: dict,
    z_base: float,
    z_gf_top: float,
) -> None:
    """East side/courtyard ground floor (brick wall with granite plinth, service window, and recessed doorway)."""
    fr = _frame(edge)
    ox, oy, dx, dy, nx, ny, L = fr
    zg_hi = max(float(edge["z_ground_0"]), float(edge["z_ground_1"]))

    z_plinth = zg_hi + 0.72
    _box(mesh, fr, "granite_dark", 0.0, L, -0.26, 0.04, z_base, z_plinth)
    _box(mesh, fr, "stone_warm", 0.0, L, -0.02, 0.07, z_plinth, z_plinth + 0.10)

    # Two bays: recessed timber service door + recessed multi-pane side window
    bays = [(L * 0.28, 1.10, True), (L * 0.72, 1.24, False)]
    zw0 = z_plinth + 0.35
    zw1 = z_gf_top - 0.65

    # Upper spandrel above openings
    _box(mesh, fr, "brick_red", 0.0, L, -0.26, 0.0, zw1, z_gf_top)

    # Lower wall & piers around openings
    u_cur = 0.0
    for uc, bw, is_door in bays:
        u0, u1 = uc - bw * 0.5, uc + bw * 0.5
        _box(mesh, fr, "brick_red", u_cur, u0, -0.26, 0.0, z_plinth, zw1)
        if is_door:
            # Recessed timber service door with stone lintel
            _box(mesh, fr, "stone_warm", u0, u0 + 0.08, -0.24, 0.02, zg_hi, zw1)
            _box(mesh, fr, "stone_warm", u1 - 0.08, u1, -0.24, 0.02, zg_hi, zw1)
            _box(mesh, fr, "timber_dark", u0 + 0.07, u1 - 0.07, -0.22, -0.14, zg_hi, zw1 - 0.42)
            _box(mesh, fr, "window_warm", u0 + 0.08, u1 - 0.08, -0.19, -0.14, zw1 - 0.38, zw1 - 0.04)
            _box(mesh, fr, "stone_warm", u0 - 0.08, u1 + 0.08, -0.02, 0.09, zw1, zw1 + 0.22)
        else:
            _box(mesh, fr, "brick_red", u0, u1, -0.26, 0.0, z_plinth, zw0)
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny, u0, u1, zw0, zw1,
                reveal_m="stone_warm",
                frame_m="ivory",
                glass_m="window_warm",
                sill_m="stone_warm",
                lintel_m="stone_warm",
                recess=0.22,
                mullions=1,
                transoms=2,
                sill_proj=0.13,
                lintel_h=0.22,
                lintel_proj=0.09,
                keystone=True,
            )
        u_cur = u1
    _box(mesh, fr, "brick_red", u_cur, L, -0.26, 0.0, z_plinth, zw1)


def _build_upper_facade(
    mesh: ArchMesh,
    edge: dict,
    z_gf_top: float,
    z_f1_top: float,
    z_f2_top: float,
    z_eave: float,
    is_primary: bool,
    quoin_start: bool = False,
    quoin_end: bool = False,
) -> None:
    """Three upper storeys (1st, 2nd, 3rd floor) of London brick with recessed sash windows and stone dress."""
    fr = _frame(edge)
    ox, oy, dx, dy, nx, ny, L = fr

    if L >= 3.6:
        bay_centers = [L * 0.28, L * 0.72]
        win_w = min(1.24, L * 0.29)
    elif L >= 2.2:
        bay_centers = [L * 0.50]
        win_w = min(1.28, L * 0.48)
    else:
        bay_centers = [L * 0.50]
        win_w = min(0.92, L * 0.54)

    floors = [
        (z_gf_top, z_f1_top, z_gf_top + 0.62, z_f1_top - 0.58, "cornice" if is_primary else None, is_primary, 2),
        (z_f1_top, z_f2_top, z_f1_top + 0.58, z_f2_top - 0.54, None, False, 2),
        (z_f2_top, z_eave, z_f2_top + 0.54, z_eave - 0.54, None, False, 1),
    ]

    for z_fl0, z_fl1, zw0, zw1, ped, has_balcony, transoms in floors:
        # Lower spandrel and upper head spandrel
        _box(mesh, fr, "brick_red", 0.0, L, -0.26, 0.0, z_fl0, zw0)
        _box(mesh, fr, "brick_red", 0.0, L, -0.26, 0.0, zw1, z_fl1)

        # Brick piers between windows
        edges_u = [0.0]
        for uc in bay_centers:
            edges_u.extend([uc - win_w * 0.5, uc + win_w * 0.5])
        edges_u.append(L)
        for i in range(0, len(edges_u), 2):
            _box(mesh, fr, "brick_red", edges_u[i], edges_u[i + 1], -0.26, 0.0, zw0, zw1)

        # True 3D recessed multi-pane sash windows
        for uc in bay_centers:
            u0, u1 = uc - win_w * 0.5, uc + win_w * 0.5
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny, u0, u1, zw0, zw1,
                reveal_m="stone_warm",
                frame_m="ivory",
                glass_m="pane",
                sill_m="stone_warm",
                lintel_m="stone_warm",
                recess=0.22,
                mullions=1,
                transoms=transoms,
                sill_proj=0.14,
                lintel_h=0.22,
                lintel_proj=0.09,
                keystone=True,
                pediment=ped,
                balcony=has_balcony,
                iron_m="iron",
            )
            # Stone sill corbel brackets under non-balcony windows
            if not has_balcony:
                for ub in (u0 + 0.08, u1 - 0.08):
                    _box(mesh, fr, "stone_warm", ub - 0.06, ub + 0.06, 0.0, 0.12, zw0 - 0.25, zw0 - 0.11)

    # Horizontal warm stone string courses separating storeys
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_gf_top, m="stone_warm", height=0.24, proj=0.14, steps=2)
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_f1_top - 0.08, m="stone_warm", height=0.18, proj=0.12, steps=2)
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_f2_top - 0.06, m="stone_warm", height=0.16, proj=0.10, steps=2)

    # Rusticated corner stone quoins on exposed corners
    if quoin_start or quoin_end:
        q_h = 0.42
        n_q = int((z_eave - z_gf_top - 0.36) / q_h)
        for k in range(n_q):
            zq0 = z_gf_top + 0.26 + k * q_h
            zq1 = zq0 + q_h - 0.04
            qw = min(0.42, L * 0.22) if (k % 2 == 0) else min(0.26, L * 0.14)
            if quoin_start:
                _box(mesh, fr, "stone_warm", -0.02, qw, -0.02, 0.05, zq0, zq1)
            if quoin_end:
                _box(mesh, fr, "stone_warm", L - qw, L + 0.02, -0.02, 0.05, zq0, zq1)

    # Projecting dentilled stone eave cornice
    mesh.cornice_band(
        ox, oy, dx, dy, nx, ny, -0.04, L + 0.04, z_eave - 0.30,
        m="stone_warm", height=0.42, proj=0.36, steps=3, dentils=is_primary,
    )

    # Brick-and-stone street parapet above main cornice
    _box(mesh, fr, "brick_red", -0.02, L + 0.02, -0.30, 0.0, z_eave + 0.12, z_eave + 0.56)
    _box(mesh, fr, "stone_warm", -0.04, L + 0.04, -0.34, 0.06, z_eave + 0.56, z_eave + 0.68)


def build_refined(spec: dict) -> list:
    assert "brick_red" in VALID_MATERIALS and "shopfront_dark" in VALID_MATERIALS
    mesh = ArchMesh(spec["label"])

    poly_spec = spec["polygons"][0]
    poly = sh.orient_polygons(sg.Polygon(poly_spec["exterior"], poly_spec.get("interiors", [])))
    edges = poly_spec["edges"]

    # Vertical levels calibrated to ground (12.15..12.25) and LiDAR (p50=26.58, p75=27.08, p95=27.75, top=26.82)
    z_base = float(spec["z_ground_min"]) - 1.50   # 10.65 m (deep foundation below street)
    z_gf_top = 15.85                              # ~3.65 m ground-floor sandwich shop
    z_f1_top = 18.95                              # 3.10 m 1st floor
    z_f2_top = 21.85                              # 2.90 m 2nd floor
    z_eave = 24.55                                # 2.70 m 3rd floor -> dentilled cornice & parapet
    z_mansard_top = 27.02                         # 4th-storey steep slate mansard (matches lidar_p75=27.08)

    # 1. Inset structural core (inset 0.24 m so recessed windows & shopfront never z-fight)
    core_poly = poly.buffer(-0.24, join_style=2)
    mesh.extrude_polygon_walls("brick_dark", core_poly, z_base, z_eave)
    mesh.cap_polygon("concrete", core_poly, z_eave)

    # 2. Facades vs clean party walls
    # Edge roles for 211 Strand (OSM 161420166):
    #   0: West return on Essex St (1.71 m, street)
    #   1: South party wall (6.89 m, party)
    #   2: East elevation toward courtyard/Devereux Ct (4.30 m, exposed)
    #   3: NE party wall adjoining 212 Strand (3.35 m, party)
    #   4: NW primary Strand frontage (4.12 m, street)
    #   5: WNW Strand/Essex St corner frontage (2.76 m, street)
    for idx, edge in enumerate(edges):
        fr = _frame(edge)
        L = fr[6]
        if edge.get("is_party_wall", False):
            # Clean London stock brick party wall with flush coping, no windows or protrusions
            _box(mesh, fr, "stock", 0.0, L, -0.26, 0.0, z_base, z_eave + 0.58)
            _box(mesh, fr, "stone_warm", 0.0, L, -0.28, 0.02, z_eave + 0.58, z_eave + 0.68)
        else:
            is_east_side = (idx == 2)
            if is_east_side:
                _build_side_ground_floor(mesh, edge, z_base, z_gf_top)
                _build_upper_facade(
                    mesh, edge, z_gf_top, z_f1_top, z_f2_top, z_eave,
                    is_primary=False, quoin_start=False, quoin_end=False,
                )
            else:
                # Continuous Strand / Essex Street corner shopfront
                has_door = (idx == 4)
                has_sign = (idx == 4)
                _build_shopfront(mesh, edge, z_base, z_gf_top, has_door=has_door, has_sign=has_sign)
                _build_upper_facade(
                    mesh, edge, z_gf_top, z_f1_top, z_f2_top, z_eave,
                    is_primary=(idx in (4, 5)),
                    quoin_start=(idx == 5),
                    quoin_end=(idx == 4),
                )

    # 3. Attic storey: steep dark-slate mansard roof with flat lead cap
    mesh.mansard_roof(
        poly,
        z_eave=z_eave + 0.22,
        z_top=z_mansard_top,
        inset=0.95,
        slope_m="slate_dark",
        cap_m="lead",
        parapet_m="stone_warm",
        parapet_h=0.0,
    )

    # 4. Lead-cheeked mansard dormer windows on street & exposed facades (skip party walls & narrow 1.7m edge)
    for idx, edge in enumerate(edges):
        if edge.get("is_party_wall", False):
            continue
        ox, oy, dx, dy, nx, ny, L = _frame(edge)
        if L < 2.2:
            continue
        slope_in = 0.42
        d_ox = ox - slope_in * nx
        d_oy = oy - slope_in * ny
        if L >= 3.8:
            dormer_us = [L * 0.29, L * 0.71]
            dw = 1.08
        else:
            dormer_us = [L * 0.50]
            dw = 1.05
        for uc in dormer_us:
            mesh.dormer_window(
                d_ox, d_oy, dx, dy, nx, ny,
                uc=uc,
                z0=z_eave + 0.62,
                width=dw,
                height=1.38,
                depth=0.95,
                cheek_m="lead",
                frame_m="ivory",
                glass_m="pane",
                roof_m="lead",
            )

    # 5. Roofscape details: low glazed roof light + Victorian brick chimney stack along South party wall
    cx, cy = float(poly.centroid.x), float(poly.centroid.y)
    # Align roof features with the South party wall orientation
    south_edge = edges[1]
    ang = atan2(float(south_edge["dir"][1]), float(south_edge["dir"][0]))

    # Compact glazed roof lantern over stairwell
    mesh.block("lead", cx, cy + 0.25, z_mansard_top, 1.55, 1.10, 0.24, ang)
    mesh.block("skylight", cx, cy + 0.25, z_mansard_top + 0.24, 1.35, 0.90, 0.28, ang, top="skylight")
    mesh.block("lead", cx, cy + 0.25, z_mansard_top + 0.52, 0.95, 0.55, 0.12, ang)

    # Victorian brick chimney stack with stone cap & 4 terracotta pots inset along South party wall
    sox, soy, sdx, sdy, snx, sny, sL = _frame(south_edge)
    ch_x = sox + (sL * 0.54) * sdx - 0.65 * snx
    ch_y = soy + (sL * 0.54) * sdy - 0.65 * sny
    mesh.chimney_stack(
        ch_x, ch_y, z_eave + 0.45,
        l=1.75, w=0.72, h=2.05,
        ang=ang,
        body_m="brick",
        cap_m="stone_warm",
        pot_m="terracotta",
        n_pots=4,
    )

    return mesh.to_payload()
