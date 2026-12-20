"""Refined architectural 3D model for Building #43 (OSM 670920470): Yori (15 Catherine Street).

Real-world building:
  YORI Korean Restaurant (Covent Garden), 15 Catherine Street, London WC2B 5JZ.
  Grade II listed (Historic England list entry 1209861, listed 1973).
  Mid-19th-century narrow (one-window-wide, ~4.3 m frontage) 4-storey plus
  mansard-attic Covent Garden mid-terrace townhouse with ground-floor restaurant
  shopfront, London stock brick upper facade, recessed sash windows with stone
  sills/corbels/keystones and 1st-floor Juliet balcony, dentilled main cornice,
  dark-slate mansard roof with lead-cheeked dormer, glazed roof lantern, and
  brick chimney stack with terracotta pots.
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


def _build_restaurant_shopfront(
    mesh: ArchMesh,
    edge: dict,
    z_base: float,
    z_gf_top: float,
) -> None:
    """Ground-floor Yori Korean restaurant frontage on Catherine Street."""
    fr = _frame(edge)
    ox, oy, dx, dy, nx, ny, L = fr
    zg_hi = max(float(edge["z_ground_0"]), float(edge["z_ground_1"]))
    zg_lo = min(float(edge["z_ground_0"]), float(edge["z_ground_1"]))

    z_stall = zg_hi + 0.78
    z_fascia0 = z_gf_top - 0.78
    z_fascia1 = z_gf_top - 0.22

    # Continuous dark granite plinth / stallriser extending down to z_base
    _box(mesh, fr, "granite_dark", 0.0, L, -0.26, 0.05, z_base, z_stall)
    _box(mesh, fr, "shopfront_dark", 0.0, L, -0.02, 0.09, z_stall - 0.06, z_stall + 0.05)

    # Three shopfront pilasters: left end, window/door divider, right end
    p_left = (0.02, 0.38)
    p_mid = (2.78, 3.04)
    p_right = (L - 0.38, L - 0.02)

    for u0, u1 in (p_left, p_mid, p_right):
        uc = 0.5 * (u0 + u1)
        hw = 0.5 * (u1 - u0)
        _box(mesh, fr, "shopfront_dark", u0, u1, -0.26, 0.11, z_stall, z_fascia0)
        _box(mesh, fr, "granite_dark", u0 - 0.02, u1 + 0.02, 0.0, 0.14, z_base, z_stall + 0.08)
        # Capital moulding
        _box(mesh, fr, "shopfront_dark", u0 - 0.04, u1 + 0.04, 0.0, 0.18, z_fascia0 - 0.22, z_fascia0)
        _box(mesh, fr, "gold", u0 - 0.04, u1 + 0.04, 0.10, 0.20, z_fascia0 - 0.08, z_fascia0 - 0.03)
        # Console bracket on outer pilasters flanking the fascia
        if (u0, u1) != p_mid:
            _box(mesh, fr, "shopfront_dark", uc - 0.13, uc + 0.13, 0.06, 0.26, z_fascia0, z_fascia1)
            _box(mesh, fr, "gold", uc - 0.09, uc + 0.09, 0.22, 0.28, z_fascia0 + 0.08, z_fascia1 - 0.08)

    # Left main bay: wide warm-lit restaurant display window
    wu0, wu1 = p_left[1], p_mid[0]
    bw = wu1 - wu0
    zw0, zw1 = z_stall + 0.05, z_fascia0 - 0.05

    # Timber stallriser panelling with warm brass bead
    _box(mesh, fr, "timber_dark", wu0 + 0.08, wu1 - 0.08, 0.04, 0.08, z_stall - 0.58, z_stall - 0.14)
    _box(mesh, fr, "gold", wu0 + 0.06, wu1 - 0.06, 0.05, 0.09, z_stall - 0.14, z_stall - 0.10)

    # Recessed glazing & surround frame
    _box(mesh, fr, "shopfront_dark", wu0, wu0 + 0.08, -0.24, 0.04, zw0, zw1)
    _box(mesh, fr, "shopfront_dark", wu1 - 0.08, wu1, -0.24, 0.04, zw0, zw1)
    _box(mesh, fr, "shopfront_dark", wu0, wu1, -0.24, 0.04, zw1 - 0.08, zw1)
    _box(mesh, fr, "window_warm", wu0 + 0.07, wu1 - 0.07, -0.20, -0.15, zw0, zw1 - 0.07)

    # Slender dark timber mullions & high fanlight transom bar
    z_tr = zw0 + (zw1 - zw0) * 0.76
    _box(mesh, fr, "timber_dark", wu0 + 0.07, wu1 - 0.07, -0.16, -0.07, z_tr - 0.04, z_tr + 0.04)
    _box(mesh, fr, "gold", wu0 + 0.07, wu1 - 0.07, -0.08, -0.05, z_tr - 0.015, z_tr + 0.015)
    for k in (1, 2):
        um = wu0 + bw * k / 3.0
        _box(mesh, fr, "timber_dark", um - 0.03, um + 0.03, -0.16, -0.08, zw0, zw1 - 0.07)

    # Right bay: recessed restaurant entrance with dark timber glazed door & fanlight
    du0, du1 = p_mid[1], p_right[0]
    z_step = zg_lo + 0.14
    z_dtop = z_fascia0 - 0.56
    # Side reveal cheeks & granite threshold step
    _box(mesh, fr, "shopfront_dark", du0, du0 + 0.07, -0.26, 0.04, z_base, z_fascia0)
    _box(mesh, fr, "shopfront_dark", du1 - 0.07, du1, -0.26, 0.04, z_base, z_fascia0)
    _box(mesh, fr, "granite_dark", du0, du1, -0.26, 0.10, z_base, z_step)
    # Recessed dark timber door leaf with tall warm-glazed pane & brass fittings
    _box(mesh, fr, "timber_dark", du0 + 0.06, du1 - 0.06, -0.24, -0.16, z_step, z_dtop)
    _box(mesh, fr, "window_warm", du0 + 0.16, du1 - 0.16, -0.17, -0.13, z_step + 0.85, z_dtop - 0.14)
    _box(mesh, fr, "gold", du0 + 0.10, du1 - 0.10, -0.16, -0.13, z_step + 0.04, z_step + 0.18)
    _box(mesh, fr, "gold", du0 + 0.12, du0 + 0.16, -0.16, -0.10, z_step + 0.90, z_step + 1.38)
    # Door transom & glazed fanlight above
    _box(mesh, fr, "shopfront_dark", du0 + 0.05, du1 - 0.05, -0.22, 0.02, z_dtop, z_dtop + 0.09)
    _box(mesh, fr, "window_warm", du0 + 0.08, du1 - 0.08, -0.18, -0.13, z_dtop + 0.09, z_fascia0 - 0.05)

    # Dark fascia board with brass rules and centered Yori signage plaque
    _box(mesh, fr, "shopfront_dark", -0.02, L + 0.02, -0.26, 0.14, z_fascia0, z_fascia1)
    _box(mesh, fr, "gold", 0.36, L - 0.36, 0.12, 0.16, z_fascia0 + 0.05, z_fascia0 + 0.085)
    _box(mesh, fr, "gold", 0.36, L - 0.36, 0.12, 0.16, z_fascia1 - 0.085, z_fascia1 - 0.05)
    # Central brass signage emblem/lettering band
    _box(mesh, fr, "gold", L * 0.28, L * 0.72, 0.13, 0.17, z_fascia0 + 0.18, z_fascia1 - 0.18)

    # Projecting shopfront cornice with lead flashing
    mesh.cornice_band(
        ox, oy, dx, dy, nx, ny,
        -0.02, L + 0.02, z_fascia1,
        m="shopfront_dark", height=0.22, proj=0.32, steps=2,
    )
    _box(mesh, fr, "lead", -0.04, L + 0.04, -0.02, 0.34, z_fascia1 + 0.22, z_fascia1 + 0.26)

    # Pair of exterior wall sconces on outer pilasters
    for uc in (0.5 * (p_left[0] + p_left[1]), 0.5 * (p_right[0] + p_right[1])):
        _box(mesh, fr, "iron", uc - 0.03, uc + 0.03, 0.10, 0.34, z_fascia0 - 0.34, z_fascia0 - 0.28)
        _box(mesh, fr, "lamp_glow", uc - 0.08, uc + 0.08, 0.20, 0.36, z_fascia0 - 0.56, z_fascia0 - 0.34)
        _box(mesh, fr, "iron", uc - 0.10, uc + 0.10, 0.18, 0.38, z_fascia0 - 0.34, z_fascia0 - 0.27)


def _build_upper_townhouse_facade(
    mesh: ArchMesh,
    edge: dict,
    z_gf_top: float,
    z_f1_top: float,
    z_f2_top: float,
    z_eave: float,
) -> None:
    """Three upper storeys of Grade II mid-19th-century 1-window-wide London stock brick townhouse."""
    fr = _frame(edge)
    ox, oy, dx, dy, nx, ny, L = fr
    uc = L * 0.50

    floors = [
        # (z_fl0, z_fl1, zw0, zw1, win_w, mullions, transoms, lintel_m, pediment, balcony)
        (z_gf_top, z_f1_top, z_gf_top + 0.66, z_f1_top - 0.66, 1.92, 2, 2, "stone_warm", "cornice", True),
        (z_f1_top, z_f2_top, z_f1_top + 0.66, z_f2_top - 0.62, 1.78, 2, 2, "brick_red", None, False),
        (z_f2_top, z_eave, z_f2_top + 0.66, z_eave - 0.72, 1.68, 2, 1, "brick_red", None, False),
    ]

    for z_fl0, z_fl1, zw0, zw1, win_w, mulls, trans, lintel_m, ped, balc in floors:
        u0 = uc - win_w * 0.5
        u1 = uc + win_w * 0.5
        # Brick spandrels below & above window opening
        _box(mesh, fr, "stock", 0.0, L, -0.26, 0.0, z_fl0, zw0)
        _box(mesh, fr, "stock", 0.0, L, -0.26, 0.0, zw1, z_fl1)
        # Flanking brick piers (prevents z-fighting with recessed window)
        _box(mesh, fr, "stock", 0.0, u0, -0.26, 0.0, zw0, zw1)
        _box(mesh, fr, "stock", u1, L, -0.26, 0.0, zw0, zw1)

        # True 3D recessed Victorian sash window
        mesh.recessed_window(
            ox, oy, dx, dy, nx, ny, u0, u1, zw0, zw1,
            reveal_m="stone_warm",
            frame_m="ivory",
            glass_m="pane",
            sill_m="stone_warm",
            lintel_m=lintel_m,
            recess=0.22,
            mullions=mulls,
            transoms=trans,
            sill_proj=0.15,
            lintel_h=0.26,
            lintel_proj=0.07,
            keystone=True,
            pediment=ped,
            balcony=balc,
            iron_m="iron",
        )
        # Pair of stone sill corbel brackets under each window
        for ub in (u0 + 0.08, u1 - 0.08):
            _box(mesh, fr, "stone_warm", ub - 0.07, ub + 0.07, 0.0, 0.14, zw0 - 0.28, zw0 - 0.12)

    # Moulded stone string courses between storeys
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_gf_top, m="stone_warm", height=0.22, proj=0.14, steps=2)
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_f1_top - 0.08, m="stone_warm", height=0.18, proj=0.12, steps=2)
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_f2_top - 0.08, m="stone_warm", height=0.16, proj=0.11, steps=2)

    # Projecting dentilled Portland/warm stone main cornice at eave level
    mesh.cornice_band(
        ox, oy, dx, dy, nx, ny,
        -0.02, L + 0.02, z_eave - 0.30,
        m="stone_warm", height=0.44, proj=0.38, steps=3, dentils=True,
    )


def build_refined(spec: dict) -> list:
    mesh = ArchMesh(spec["label"])

    poly_spec = spec["polygons"][0]
    poly = sh.orient_polygons(sg.Polygon(poly_spec["exterior"], poly_spec.get("interiors", [])))
    edges = poly_spec["edges"]

    # Vertical levels calibrated to ground (17.04..17.53) and LiDAR
    # (lidar_p50=33.02, z_current_max=34.74, lidar_p75=34.97, lidar_p95=36.69)
    z_base = float(spec["z_ground_min"]) - 1.50   # 15.54 m foundation
    z_gf_top = 21.35                              # ~4.2 m ground-floor restaurant
    z_f1_top = 24.85                              # 3.5 m 1st floor (piano nobile)
    z_f2_top = 28.15                              # 3.3 m 2nd floor
    z_eave = 31.35                                # 3.2 m 3rd floor -> main cornice eave
    z_mansard_top = 34.85                         # 5th/attic mansard level (~34.74..34.97)

    # 1. Recessed inner structural core so street-facing windows never z-fight
    core_poly = poly.buffer(-0.24, join_style=2)
    mesh.extrude_polygon_walls("brick_dark", core_poly, z_base, z_eave)
    mesh.cap_polygon("concrete", core_poly, z_eave)

    # 2. Street-facing Catherine Street facade vs clean party walls
    for edge in edges:
        fr = _frame(edge)
        L = fr[6]
        if edge.get("is_party_wall", False):
            # Flush London stock brick party wall with stone coping parapet (no overhangs)
            _box(mesh, fr, "stock", 0.0, L, -0.26, 0.0, z_base, z_eave + 0.64)
            _box(mesh, fr, "stone_warm", 0.0, L, -0.28, 0.0, z_eave + 0.64, z_eave + 0.74)
        else:
            _build_restaurant_shopfront(mesh, edge, z_base, z_gf_top)
            _build_upper_townhouse_facade(mesh, edge, z_gf_top, z_f1_top, z_f2_top, z_eave)

            # Street-side brick parapet & coping above main cornice
            _box(mesh, fr, "stock", 0.0, L, -0.30, 0.0, z_eave + 0.14, z_eave + 0.64)
            _box(mesh, fr, "stone_warm", -0.02, L + 0.02, -0.34, 0.05, z_eave + 0.64, z_eave + 0.76)

    # 3. Attic mansard roof (inset=0.95 keeps inner polygon well-formed on narrow 4.3 m plot)
    mesh.mansard_roof(
        poly,
        z_eave=z_eave + 0.20,
        z_top=z_mansard_top,
        inset=0.95,
        slope_m="slate_dark",
        cap_m="lead",
        parapet_m="stone_warm",
        parapet_h=0.0,
    )

    # 4. Central lead-cheeked dormer window on Catherine Street mansard slope
    for edge in edges:
        if edge.get("is_party_wall", False):
            continue
        ox, oy, dx, dy, nx, ny, L = _frame(edge)
        slope_in = 0.42
        d_ox = ox - slope_in * nx
        d_oy = oy - slope_in * ny
        mesh.dormer_window(
            d_ox, d_oy, dx, dy, nx, ny,
            uc=L * 0.50,
            z0=z_eave + 0.76,
            width=1.42,
            height=1.72,
            depth=1.22,
            cheek_m="lead",
            frame_m="ivory",
            glass_m="pane",
            roof_m="lead",
        )

    # 5. Roofscape: central glazed skylight & London brick chimney stack with terracotta pots
    # Align skylight with the longest party wall (south side, Edge 1)
    longest_party = max((e for e in edges if e.get("is_party_wall", False)), key=lambda e: float(e["length"]))
    ang = atan2(float(longest_party["dir"][1]), float(longest_party["dir"][0]))
    cx, cy = float(poly.centroid.x), float(poly.centroid.y)

    mesh.block("lead", cx, cy, z_mansard_top, 1.85, 1.15, 0.24, ang)
    mesh.block("skylight", cx, cy, z_mansard_top + 0.24, 1.62, 0.92, 0.34, ang, top="skylight")
    mesh.block("lead", cx, cy, z_mansard_top + 0.58, 1.10, 0.54, 0.12, ang)

    # Brick chimney stack inset cleanly along the south party wall (top ~36.17 m, matching lidar_p95=36.69)
    ox, oy, dx, dy, nx, ny, L = _frame(longest_party)
    u_ch = L * 0.46
    ch_x = ox + u_ch * dx - 0.68 * nx
    ch_y = oy + u_ch * dy - 0.68 * ny
    ch_ang = atan2(dy, dx)
    mesh.chimney_stack(
        ch_x, ch_y, z_eave + 0.30,
        l=1.85, w=0.76, h=3.55,
        ang=ch_ang,
        body_m="brick",
        cap_m="stone_warm",
        pot_m="terracotta",
        n_pots=4,
    )

    return mesh.to_payload()
