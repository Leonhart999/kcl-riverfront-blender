"""Refined architectural 3D model for Building #39 (OSM 244884781): Daly's Wine Bar.

Real-world building:
  Daly's Wine Bar & Beer Hall, 210 Strand (main entrance on Essex Street, just south
  of the Strand opposite the Royal Courts of Justice), Temple / Aldwych, London WC2R 1AP.
  Listed 4-storey Victorian sandstone-dressed commercial/wine bar building with a high-ceiling
  ground-floor dark-timber and brass wine bar frontage, recessed sash windows with keystones,
  pediments, sill corbels, and Juliet balcony, dentilled main stone cornice, balustraded
  parapet, steep dark-slate mansard roof with lead-cheeked dormers, roof lantern, and
  brick chimney stacks with terracotta pots.
"""
from __future__ import annotations

from math import atan2
import shapely as sh
import shapely.geometry as sg

from refined_buildings.common import ArchMesh


def _frame(edge: dict) -> tuple[float, float, float, float, float, float, float]:
    ox, oy = float(edge["p0"][0]), float(edge["p0"][1])
    dx, dy = float(edge["dir"][0]), float(edge["dir"][1])
    nx, ny = float(edge["normal"][0]), float(edge["normal"][1])
    return ox, oy, dx, dy, nx, ny, float(edge["length"])


def _box(mesh: ArchMesh, fr, m: str, u0: float, u1: float, d0: float, d1: float, z0: float, z1: float, **kw) -> None:
    ox, oy, dx, dy, nx, ny, _ = fr
    mesh.box_local(m, ox, oy, dx, dy, nx, ny, u0, u1, d0, d1, z0, z1, **kw)


def _build_wine_bar_frontage(
    mesh: ArchMesh,
    edge: dict,
    z_base: float,
    z_gf_top: float,
    n_bays: int = 3,
    door_idx: int | None = 0,
    with_sign: bool = False,
) -> None:
    """Victorian dark-timber, granite, and brass wine bar ground-floor frontage."""
    fr = _frame(edge)
    ox, oy, dx, dy, nx, ny, L = fr
    zg_hi = max(float(edge["z_ground_0"]), float(edge["z_ground_1"]))
    zg_lo = min(float(edge["z_ground_0"]), float(edge["z_ground_1"]))

    z_stall = zg_hi + 0.88
    z_fascia0 = z_gf_top - 0.78
    z_fascia1 = z_gf_top - 0.20

    # Grounded dark granite plinth/stallriser + moulded timber capping + brass bead
    _box(mesh, fr, "granite_dark", 0.0, L, -0.26, 0.05, z_base, z_stall)
    _box(mesh, fr, "timber_dark", 0.0, L, -0.02, 0.09, z_stall - 0.06, z_stall + 0.05)
    _box(mesh, fr, "gold", 0.04, L - 0.04, 0.04, 0.08, z_stall - 0.14, z_stall - 0.09)

    # Short return bay (e.g. 1.45m north Essex Street splay)
    if n_bays <= 1 or L < 2.5:
        _box(mesh, fr, "shopfront_dark", 0.0, L, -0.26, 0.06, z_stall, z_fascia0)
        if L >= 1.1:
            zw0, zw1 = z_stall + 0.14, z_fascia0 - 0.14
            _box(mesh, fr, "window_warm", 0.24, L - 0.24, -0.18, -0.10, zw0, zw1)
            _box(mesh, fr, "gold", 0.24, L - 0.24, -0.10, -0.05, zw0, zw0 + 0.05)
            _box(mesh, fr, "gold", 0.24, L - 0.24, -0.10, -0.05, zw1 - 0.05, zw1)
            _box(mesh, fr, "timber_dark", 0.0, 0.24, -0.24, 0.10, z_stall, z_fascia0)
            _box(mesh, fr, "timber_dark", L - 0.24, L, -0.24, 0.10, z_stall, z_fascia0)
        _box(mesh, fr, "shopfront_dark", -0.04, L + 0.04, -0.26, 0.14, z_fascia0, z_fascia1)
        _box(mesh, fr, "gold", 0.08, L - 0.08, 0.12, 0.16, z_fascia0 + 0.06, z_fascia0 + 0.10)
        _box(mesh, fr, "gold", 0.08, L - 0.08, 0.12, 0.16, z_fascia1 - 0.10, z_fascia1 - 0.06)
        mesh.cornice_band(ox, oy, dx, dy, nx, ny, -0.04, L + 0.04, z_fascia1, m="shopfront_dark", height=0.22, proj=0.32, steps=2)
        _box(mesh, fr, "lead", -0.08, L + 0.08, -0.02, 0.34, z_fascia1 + 0.22, z_fascia1 + 0.26)
        return

    # Pilasters dividing the frontage into n_bays
    pil_w = 0.42
    pil_us = [0.21 + (L - 0.42) * i / n_bays for i in range(n_bays + 1)]

    for up in pil_us:
        hw = pil_w * 0.5
        _box(mesh, fr, "shopfront_dark", up - hw, up + hw, -0.26, 0.12, z_stall, z_fascia0)
        _box(mesh, fr, "granite_dark", up - hw - 0.04, up + hw + 0.04, 0.0, 0.16, z_base, z_stall + 0.10)
        _box(mesh, fr, "gold", up - hw - 0.03, up + hw + 0.03, 0.04, 0.16, z_fascia0 - 0.32, z_fascia0 - 0.26)
        _box(mesh, fr, "timber_dark", up - hw - 0.06, up + hw + 0.06, 0.0, 0.20, z_fascia0 - 0.26, z_fascia0)
        _box(mesh, fr, "gold", up - hw - 0.07, up + hw + 0.07, 0.12, 0.22, z_fascia0 - 0.09, z_fascia0 - 0.03)
        # Console bracket supporting fascia cornice
        _box(mesh, fr, "shopfront_dark", up - 0.13, up + 0.13, 0.06, 0.28, z_fascia0, z_fascia1)
        _box(mesh, fr, "gold", up - 0.09, up + 0.09, 0.24, 0.30, z_fascia0 + 0.08, z_fascia1 - 0.08)

    # Bays: multi-pane warm-lit wine bar windows + recessed double entrance
    for idx in range(n_bays):
        u0 = pil_us[idx] + pil_w * 0.5
        u1 = pil_us[idx + 1] - pil_w * 0.5
        bw = u1 - u0
        if door_idx is not None and idx == door_idx:
            z_step = zg_lo + 0.18
            z_dtop = z_fascia0 - 0.62
            pad = min(0.24, bw * 0.14)
            du0, du1 = u0 + pad, u1 - pad
            dm = 0.5 * (du0 + du1)
            # Side reveal cheeks & granite threshold step
            _box(mesh, fr, "shopfront_dark", u0, du0, -0.26, 0.05, z_base, z_fascia0)
            _box(mesh, fr, "shopfront_dark", du1, u1, -0.26, 0.05, z_base, z_fascia0)
            _box(mesh, fr, "granite_dark", du0 - 0.04, du1 + 0.04, -0.26, 0.12, z_base, z_step)
            # Recessed mahogany double doors with glazed upper panels & brass hardware
            _box(mesh, fr, "timber_dark", du0, du1, -0.24, -0.16, z_step, z_dtop)
            for pu0, pu1 in ((du0 + 0.10, dm - 0.05), (dm + 0.05, du1 - 0.10)):
                _box(mesh, fr, "window_warm", pu0, pu1, -0.17, -0.13, z_step + 1.05, z_dtop - 0.14)
            _box(mesh, fr, "gold", du0 + 0.06, du1 - 0.06, -0.16, -0.13, z_step + 0.04, z_step + 0.20)
            _box(mesh, fr, "gold", du0 + 0.12, du1 - 0.12, -0.16, -0.11, z_step + 0.92, z_step + 0.97)
            # Transom bar & glazed fanlight
            _box(mesh, fr, "shopfront_dark", du0, du1, -0.22, 0.02, z_dtop, z_dtop + 0.11)
            _box(mesh, fr, "gold", du0, du1, -0.02, 0.04, z_dtop + 0.03, z_dtop + 0.08)
            _box(mesh, fr, "window_warm", du0 + 0.04, du1 - 0.04, -0.18, -0.13, z_dtop + 0.11, z_fascia0 - 0.05)
            for k in (1, 2):
                um = du0 + (du1 - du0) * k / 3.0
                _box(mesh, fr, "gold", um - 0.02, um + 0.02, -0.14, -0.10, z_dtop + 0.11, z_fascia0 - 0.05)
        else:
            zw0, zw1 = z_stall + 0.05, z_fascia0 - 0.05
            # Outer timber/dark surround + recessed warm wine bar glass
            _box(mesh, fr, "shopfront_dark", u0, u0 + 0.09, -0.24, 0.04, zw0, zw1)
            _box(mesh, fr, "shopfront_dark", u1 - 0.09, u1, -0.24, 0.04, zw0, zw1)
            _box(mesh, fr, "shopfront_dark", u0, u1, -0.24, 0.04, zw1 - 0.09, zw1)
            _box(mesh, fr, "window_warm", u0 + 0.08, u1 - 0.08, -0.20, -0.15, zw0, zw1 - 0.08)
            # Brass-trimmed inner perimeter
            _box(mesh, fr, "gold", u0 + 0.08, u0 + 0.13, -0.15, -0.09, zw0, zw1 - 0.08)
            _box(mesh, fr, "gold", u1 - 0.13, u1 - 0.08, -0.15, -0.09, zw0, zw1 - 0.08)
            _box(mesh, fr, "gold", u0 + 0.08, u1 - 0.08, -0.15, -0.09, zw0, zw0 + 0.05)
            _box(mesh, fr, "gold", u0 + 0.08, u1 - 0.08, -0.15, -0.09, zw1 - 0.13, zw1 - 0.08)
            # Transom & vertical mullions
            z_tr = zw0 + (zw1 - zw0) * 0.72
            _box(mesh, fr, "timber_dark", u0 + 0.08, u1 - 0.08, -0.16, -0.07, z_tr - 0.04, z_tr + 0.04)
            _box(mesh, fr, "gold", u0 + 0.08, u1 - 0.08, -0.09, -0.05, z_tr - 0.018, z_tr + 0.018)
            n_mull = 2 if bw > 1.7 else 1
            for k in range(1, n_mull + 1):
                um = u0 + bw * k / (n_mull + 1)
                _box(mesh, fr, "timber_dark", um - 0.03, um + 0.03, -0.16, -0.08, zw0, zw1 - 0.08)
                _box(mesh, fr, "gold", um - 0.014, um + 0.014, -0.09, -0.06, zw0, zw1 - 0.08)
            # Decorative recessed panel on stallriser
            _box(mesh, fr, "timber_dark", u0 + 0.12, u1 - 0.12, 0.04, 0.08, z_stall - 0.62, z_stall - 0.18)

    # Deep dark fascia board with gold upper/lower rules and gilded signage relief
    _box(mesh, fr, "shopfront_dark", -0.05, L + 0.05, -0.26, 0.14, z_fascia0, z_fascia1)
    _box(mesh, fr, "gold", 0.14, L - 0.14, 0.12, 0.16, z_fascia0 + 0.06, z_fascia0 + 0.10)
    _box(mesh, fr, "gold", 0.14, L - 0.14, 0.12, 0.16, z_fascia1 - 0.10, z_fascia1 - 0.06)
    for idx in range(n_bays):
        u0 = pil_us[idx] + pil_w * 0.6
        u1 = pil_us[idx + 1] - pil_w * 0.6
        if u1 - u0 > 0.65:
            _box(mesh, fr, "gold", u0 + 0.22, u1 - 0.22, 0.13, 0.16, z_fascia0 + 0.20, z_fascia1 - 0.20)

    # Projecting shopfront cornice + lead flashing
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, -0.05, L + 0.05, z_fascia1, m="shopfront_dark", height=0.22, proj=0.34, steps=2)
    _box(mesh, fr, "lead", -0.08, L + 0.08, -0.02, 0.36, z_fascia1 + 0.22, z_fascia1 + 0.26)

    # Traditional Victorian wall lanterns on interior pilasters
    for up in pil_us[1:-1]:
        _box(mesh, fr, "iron", up - 0.03, up + 0.03, 0.12, 0.44, z_fascia0 - 0.28, z_fascia0 - 0.22)
        _box(mesh, fr, "lamp_glow", up - 0.10, up + 0.10, 0.28, 0.48, z_fascia0 - 0.56, z_fascia0 - 0.28)
        _box(mesh, fr, "iron", up - 0.13, up + 0.13, 0.25, 0.51, z_fascia0 - 0.28, z_fascia0 - 0.20)
        _box(mesh, fr, "iron", up - 0.08, up + 0.08, 0.30, 0.46, z_fascia0 - 0.62, z_fascia0 - 0.56)

    # Projecting wrought-iron hanging sign near Strand end of Essex Street
    if with_sign:
        us = 0.72
        z_br = z_gf_top + 0.52
        _box(mesh, fr, "iron", us - 0.04, us + 0.04, 0.0, 1.10, z_br, z_br + 0.06)
        _box(mesh, fr, "iron", us - 0.03, us + 0.03, 0.0, 0.52, z_br - 0.34, z_br - 0.28)
        _box(mesh, fr, "shopfront_dark", us - 0.05, us + 0.05, 0.22, 1.00, z_br - 0.88, z_br - 0.08)
        _box(mesh, fr, "gold", us - 0.06, us + 0.06, 0.26, 0.96, z_br - 0.82, z_br - 0.76)
        _box(mesh, fr, "gold", us - 0.06, us + 0.06, 0.26, 0.96, z_br - 0.18, z_br - 0.12)
        _box(mesh, fr, "gold", us - 0.06, us + 0.06, 0.36, 0.86, z_br - 0.66, z_br - 0.32)


def _build_rear_ground_floor(
    mesh: ArchMesh,
    edge: dict,
    z_base: float,
    z_gf_top: float,
    n_bays: int = 2,
) -> None:
    """Rear/court-facing ground floor in London stock brick with stone plinth and recessed openings."""
    fr = _frame(edge)
    ox, oy, dx, dy, nx, ny, L = fr
    zg_hi = max(float(edge["z_ground_0"]), float(edge["z_ground_1"]))
    z_plinth = zg_hi + 0.85

    _box(mesh, fr, "stone_dark", 0.0, L, -0.26, 0.04, z_base, z_plinth)
    if L < 2.5:
        _box(mesh, fr, "stock", 0.0, L, -0.26, 0.0, z_plinth, z_gf_top)
        return

    zw0, zw1 = z_plinth + 0.25, z_gf_top - 0.55
    win_w = 1.20
    bay_centers = [L * (i + 0.5) / n_bays for i in range(n_bays)]

    _box(mesh, fr, "stock", 0.0, L, -0.26, 0.0, z_plinth, zw0)
    _box(mesh, fr, "stock", 0.0, L, -0.26, 0.0, zw1, z_gf_top)
    edges_u = [0.0]
    for uc in bay_centers:
        edges_u.extend([uc - win_w * 0.5, uc + win_w * 0.5])
    edges_u.append(L)
    for i in range(0, len(edges_u), 2):
        _box(mesh, fr, "stock", edges_u[i], edges_u[i + 1], -0.26, 0.0, zw0, zw1)

    for idx, uc in enumerate(bay_centers):
        u0, u1 = uc - win_w * 0.5, uc + win_w * 0.5
        if idx == 0:
            # Rear timber service door
            _box(mesh, fr, "timber_dark", u0, u1, -0.22, -0.14, zg_hi + 0.10, zw1)
            _box(mesh, fr, "stone_warm", u0 - 0.08, u1 + 0.08, -0.02, 0.08, zw1, zw1 + 0.22)
        else:
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny, u0, u1, zw0, zw1,
                reveal_m="stone_warm", frame_m="ivory", glass_m="pane",
                sill_m="stone_warm", lintel_m="stone_warm",
                recess=0.20, mullions=1, transoms=1,
                sill_proj=0.12, lintel_h=0.20, lintel_proj=0.07,
            )


def _build_upper_facade(
    mesh: ArchMesh,
    edge: dict,
    z_floors: list[tuple[float, float]],
    wall_m: str,
    trim_m: str,
    bay_centers: list[float],
    win_w: float,
    is_primary: bool = True,
    quoins_left: bool = False,
    quoins_right: bool = False,
) -> None:
    """Build 3 upper storeys (1st, 2nd, 3rd floors) with recessed sash windows, stringcourses, quoins, and main cornice."""
    fr = _frame(edge)
    ox, oy, dx, dy, nx, ny, L = fr
    z_gf_top = z_floors[0][0]
    z_eave = z_floors[-1][1]

    for fl_idx, (z_fl0, z_fl1) in enumerate(z_floors):
        fl_h = z_fl1 - z_fl0
        zw0 = z_fl0 + (0.68 if fl_idx == 0 else 0.64)
        zw1 = z_fl1 - (0.66 if fl_idx == 0 else 0.58)
        if zw1 - zw0 < 1.1:
            zw0, zw1 = z_fl0 + 0.52, z_fl1 - 0.52

        # Wall spandrels and piers around true window openings
        _box(mesh, fr, wall_m, 0.0, L, -0.26, 0.0, z_fl0, zw0)
        _box(mesh, fr, wall_m, 0.0, L, -0.26, 0.0, zw1, z_fl1)
        edges_u = [0.0]
        for uc in bay_centers:
            edges_u.extend([uc - win_w * 0.5, uc + win_w * 0.5])
        edges_u.append(L)
        for i in range(0, len(edges_u), 2):
            _box(mesh, fr, wall_m, edges_u[i], edges_u[i + 1], -0.26, 0.0, zw0, zw1)

        # Recessed Victorian/Edwardian sash windows
        for b_idx, uc in enumerate(bay_centers):
            u0, u1 = uc - win_w * 0.5, uc + win_w * 0.5
            is_center = is_primary and len(bay_centers) == 3 and b_idx == 1
            if is_primary:
                if fl_idx == 0:
                    ped = "triangular" if is_center else "cornice"
                    balc = is_center
                    trans = 2
                elif fl_idx == 1:
                    ped = "cornice"
                    balc = False
                    trans = 2
                else:
                    ped = None
                    balc = False
                    trans = 1
            else:
                ped = None
                balc = False
                trans = 1

            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny, u0, u1, zw0, zw1,
                reveal_m=trim_m,
                frame_m="ivory",
                glass_m="pane",
                sill_m=trim_m,
                lintel_m=trim_m,
                recess=0.22,
                mullions=1 if win_w >= 0.95 else 0,
                transoms=trans,
                sill_proj=0.16 if is_primary else 0.12,
                lintel_h=0.24 if is_primary else 0.20,
                lintel_proj=0.10 if is_primary else 0.07,
                keystone=is_primary,
                pediment=ped,
                balcony=balc,
            )
            # Stone sill corbel brackets on primary facades
            if is_primary and not balc:
                for ub in (u0 + 0.08, u1 - 0.08):
                    _box(mesh, fr, trim_m, ub - 0.07, ub + 0.07, 0.0, 0.14, zw0 - 0.28, zw0 - 0.12)

        # Horizontal stringcourse at each floor division
        if fl_idx == 0:
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_fl0, m=trim_m, height=0.26, proj=0.16, steps=2)
        else:
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_fl0 - 0.08, m=trim_m, height=0.20, proj=0.14 if is_primary else 0.10, steps=2)

    # Vertical pilasters framing primary Essex Street facade bays
    if is_primary and L > 6.5:
        for up in (0.30, L - 0.30):
            mesh.pilaster(ox, oy, dx, dy, nx, ny, up, z_gf_top + 0.26, z_eave - 0.36, width=0.52, proj=0.14, m=trim_m, base_h=0.40, cap_h=0.38)

    # Rusticated stone quoins at exposed corners
    if quoins_left or quoins_right:
        q_h = 0.44
        n_q = int((z_eave - z_gf_top - 0.42) / q_h)
        for k in range(n_q):
            zq0 = z_gf_top + 0.28 + k * q_h
            zq1 = zq0 + q_h - 0.04
            qw = 0.48 if (k % 2 == 0) else 0.30
            if quoins_left:
                _box(mesh, fr, trim_m, -0.03, qw, -0.02, 0.06, zq0, zq1)
            if quoins_right:
                _box(mesh, fr, trim_m, L - qw, L + 0.03, -0.02, 0.06, zq0, zq1)

    # Main projecting cornice at eave level
    mesh.cornice_band(
        ox, oy, dx, dy, nx, ny, -0.05, L + 0.05, z_eave - 0.32,
        m=trim_m,
        height=0.46 if is_primary else 0.34,
        proj=0.42 if is_primary else 0.26,
        steps=3 if is_primary else 2,
        dentils=is_primary and L > 2.5,
    )

    # Street-side stone parapet wall + coping above main cornice
    par_h = 0.64 if is_primary else 0.50
    _box(mesh, fr, wall_m, -0.02, L + 0.02, -0.32, 0.0, z_eave + 0.14, z_eave + par_h)
    _box(mesh, fr, trim_m, -0.04, L + 0.04, -0.36, 0.06, z_eave + par_h, z_eave + par_h + 0.12)
    # Recessed balustrade panels along primary street parapets
    if is_primary and L > 4.0:
        for uc in bay_centers:
            _box(mesh, fr, "stone_dark", uc - win_w * 0.48, uc + win_w * 0.48, -0.06, 0.02, z_eave + 0.22, z_eave + par_h - 0.06)


def build_refined(spec: dict) -> list:
    mesh = ArchMesh(spec["label"])

    poly_spec = spec["polygons"][0]
    poly = sh.orient_polygons(sg.Polygon(poly_spec["exterior"], poly_spec.get("interiors", [])))
    edges = poly_spec["edges"]

    # Vertical levels calibrated to LiDAR (p50=27.82, p75=27.90, p95=29.30, z_current_max=28.55)
    # Foundation extends to z_ground_min - 1.5 (10.04 m)
    z_base = float(spec["z_ground_min"]) - 1.50
    z_gf_top = 16.20       # ~4.2 m high-ceiling Victorian wine bar ground floor
    z_f1_top = 19.65       # 3.45 m 1st floor (piano nobile)
    z_f2_top = 22.90       # 3.25 m 2nd floor
    z_eave = 25.95         # 3.05 m 3rd floor -> main dentilled cornice eave
    z_mansard_top = 28.55  # 5th/attic steep slate mansard matching z_current_max=28.55

    z_floors = [
        (z_gf_top, z_f1_top),
        (z_f1_top, z_f2_top),
        (z_f2_top, z_eave),
    ]

    # 1. Inner structural core (inset 0.24m so recessed windows sit cleanly without z-fighting)
    core_poly = poly.buffer(-0.24, join_style=2)
    mesh.extrude_polygon_walls("stone_dark", core_poly, z_base, z_eave)
    mesh.cap_polygon("concrete", core_poly, z_eave)

    # 2. Facades vs clean party walls
    # Edge roles for 244884781:
    #   0: 1.45m W (Essex St short north return)      - street primary
    #   1: 8.47m W (Essex St main Daly's frontage)    - street primary
    #   2: 9.69m S                                    - party wall
    #   3: 5.54m E (Devereux Ct rear court)           - rear court
    #   4: 2.22m S-facing E return (Devereux Ct)      - rear court return
    #   5: 4.32m E                                    - party wall
    #   6: 4.92m N (Strand-facing secondary frontage) - street primary
    #   7: 6.89m N                                    - party wall
    for idx, edge in enumerate(edges):
        fr = _frame(edge)
        L = fr[6]
        if edge.get("is_party_wall", False):
            # Clean London stock brick party wall with flush parapet coping
            _box(mesh, fr, "stock", 0.0, L, -0.26, 0.0, z_base, z_eave + 0.64)
            _box(mesh, fr, "stone_warm", 0.0, L, -0.28, 0.02, z_eave + 0.64, z_eave + 0.74)
            continue

        street = edge.get("nearest_street", "")
        if street == "Essex Street" and L > 5.0:
            # Main Essex Street wine bar facade (3 bays)
            _build_wine_bar_frontage(mesh, edge, z_base, z_gf_top, n_bays=3, door_idx=0, with_sign=True)
            _build_upper_facade(
                mesh, edge, z_floors,
                wall_m="sand", trim_m="stone_warm",
                bay_centers=[L * 0.20, L * 0.50, L * 0.80],
                win_w=1.40,
                is_primary=True,
                quoins_left=True, quoins_right=False,
            )
        elif street == "Essex Street":
            # Short 1.45m Essex Street northern return
            _build_wine_bar_frontage(mesh, edge, z_base, z_gf_top, n_bays=1, door_idx=None, with_sign=False)
            _build_upper_facade(
                mesh, edge, z_floors,
                wall_m="sand", trim_m="stone_warm",
                bay_centers=[L * 0.50],
                win_w=0.68,
                is_primary=True,
                quoins_left=False, quoins_right=True,
            )
        elif street == "Strand":
            # North-facing 4.92m Strand secondary frontage (2 bays)
            _build_wine_bar_frontage(mesh, edge, z_base, z_gf_top, n_bays=2, door_idx=1, with_sign=False)
            _build_upper_facade(
                mesh, edge, z_floors,
                wall_m="sand", trim_m="stone_warm",
                bay_centers=[L * 0.29, L * 0.71],
                win_w=1.24,
                is_primary=True,
                quoins_left=False, quoins_right=False,
            )
        else:
            # Devereux Court rear/lightwell elevations (Edges 3 & 4)
            if L > 4.0:
                _build_rear_ground_floor(mesh, edge, z_base, z_gf_top, n_bays=2)
                _build_upper_facade(
                    mesh, edge, z_floors,
                    wall_m="stock", trim_m="stone_warm",
                    bay_centers=[L * 0.30, L * 0.70],
                    win_w=1.22,
                    is_primary=False,
                )
            else:
                _build_rear_ground_floor(mesh, edge, z_base, z_gf_top, n_bays=1)
                _build_upper_facade(
                    mesh, edge, z_floors,
                    wall_m="stock", trim_m="stone_warm",
                    bay_centers=[L * 0.50],
                    win_w=0.92,
                    is_primary=False,
                )

    # 3. Steep dark-slate mansard roof with flat lead crown
    mesh.mansard_roof(
        poly,
        z_eave=z_eave + 0.25,
        z_top=z_mansard_top,
        inset=1.35,
        slope_m="slate_dark",
        cap_m="lead",
        parapet_m="stone_warm",
        parapet_h=0.0,
    )

    # 4. Lead-cheeked mansard dormer windows on non-party facades long enough to host them
    for edge in edges:
        if edge.get("is_party_wall", False):
            continue
        ox, oy, dx, dy, nx, ny, L = _frame(edge)
        if L < 3.5:
            continue
        slope_in = 0.55
        d_ox = ox - slope_in * nx
        d_oy = oy - slope_in * ny
        if L > 7.0:
            dormer_us = [L * 0.20, L * 0.50, L * 0.80]
            dw = 1.24
        else:
            dormer_us = [L * 0.30, L * 0.70]
            dw = 1.12
        for uc in dormer_us:
            mesh.dormer_window(
                d_ox, d_oy, dx, dy, nx, ny,
                uc=uc,
                z0=z_eave + 0.66,
                width=dw,
                height=1.46,
                depth=1.10,
                cheek_m="lead",
                frame_m="ivory",
                glass_m="pane",
                roof_m="lead",
            )

    # 5. Roofscape details: glazed roof lantern & Victorian brick chimney stacks with terracotta pots
    cx, cy = float(poly.centroid.x), float(poly.centroid.y)
    # Align roof lantern with main Essex Street edge (Edge 1)
    ang = atan2(float(edges[1]["dir"][1]), float(edges[1]["dir"][0]))
    mesh.block("lead", cx, cy, z_mansard_top, 2.35, 1.75, 0.30, ang)
    mesh.block("skylight", cx, cy, z_mansard_top + 0.30, 2.10, 1.50, 0.36, ang, top="skylight")
    mesh.block("lead", cx, cy, z_mansard_top + 0.66, 1.50, 0.90, 0.14, ang)

    # Two brick-and-stone chimney stacks inset along the South and North party walls (Edges 2 and 7)
    for edge in edges:
        if not edge.get("is_party_wall", False):
            continue
        ox, oy, dx, dy, nx, ny, L = _frame(edge)
        if L < 5.5:
            continue
        u_mid = L * 0.52
        ch_x = ox + u_mid * dx - 0.85 * nx
        ch_y = oy + u_mid * dy - 0.85 * ny
        ch_ang = atan2(dy, dx)
        mesh.chimney_stack(
            ch_x, ch_y, z_eave + 0.45,
            l=1.90, w=0.80, h=2.25,
            ang=ch_ang,
            body_m="brick",
            cap_m="stone_warm",
            pot_m="terracotta",
            n_pots=4,
        )

    return mesh.to_payload()
