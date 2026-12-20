"""Refined architectural 3D model for Building #48 (OSM 161420159): BK News.

Real-world building:
  212 Strand (BK News), London WC2R 1AP — narrow 5-storey historic corner
  newsagent/tobacconist building opposite the Royal Courts of Justice, adjoining
  213 Strand (The George) near Essex Street and Devereux Court.
  Features a dark-timber and gold-trimmed Victorian corner shopfront wrapping
  the splayed Strand frontage (with recessed entrance, warm display glazing,
  fascia board, projecting shop cornice, and wrought-iron hanging "Cigars" sign),
  three storeys of red-brick upper facades with stone string courses, corner
  quoins, recessed multi-pane sash windows, and a dentilled main cornice, topped
  by a steep dark-slate mansard storey with lead-cheeked dormers, skylight, and
  a party-wall brick chimney stack with terracotta pots.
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


def _build_shopfront(
    mesh: ArchMesh,
    edge: dict,
    z_base: float,
    z_gf_top: float,
    is_main_strand: bool,
) -> None:
    """Traditional narrow Victorian corner newsagent shopfront wrapping Strand & corner return."""
    fr = _frame(edge)
    ox, oy, dx, dy, nx, ny, L = fr
    zg_hi = max(float(edge["z_ground_0"]), float(edge["z_ground_1"]))
    zg_lo = min(float(edge["z_ground_0"]), float(edge["z_ground_1"]))

    z_stall = zg_hi + 0.78
    z_fascia0 = z_gf_top - 0.68
    z_fascia1 = z_gf_top - 0.16

    # Grounded dark granite plinth & moulded timber stallriser cap
    _box(mesh, fr, "granite_dark", 0.0, L, -0.24, 0.05, z_base, z_stall)
    _box(mesh, fr, "shopfront_dark", 0.0, L, -0.02, 0.09, z_stall - 0.06, z_stall + 0.04)
    _box(mesh, fr, "gold", 0.04, L - 0.04, 0.04, 0.08, z_stall - 0.14, z_stall - 0.09)

    pil_w = 0.28
    if is_main_strand:
        # 3 pilasters: left wide display bay + right recessed shop doorway
        pil_us = [0.14, L - 1.38, L - 0.14]
        door_idx = 1
    else:
        # Splayed corner return: 2 end pilasters framing 1 wide display window
        pil_us = [0.14, L - 0.14]
        door_idx = -1

    for up in pil_us:
        hw = pil_w * 0.5
        _box(mesh, fr, "shopfront_dark", up - hw, up + hw, -0.24, 0.11, z_stall, z_fascia0)
        _box(mesh, fr, "granite_dark", up - hw - 0.03, up + hw + 0.03, 0.0, 0.14, z_base, z_stall + 0.08)
        _box(mesh, fr, "shopfront_dark", up - hw - 0.05, up + hw + 0.05, 0.0, 0.18, z_fascia0 - 0.24, z_fascia0)
        _box(mesh, fr, "gold", up - hw - 0.06, up + hw + 0.06, 0.10, 0.20, z_fascia0 - 0.08, z_fascia0 - 0.03)
        # Console bracket carrying shop cornice
        _box(mesh, fr, "shopfront_dark", up - 0.11, up + 0.11, 0.06, 0.24, z_fascia0, z_fascia1)
        _box(mesh, fr, "gold", up - 0.08, up + 0.08, 0.21, 0.26, z_fascia0 + 0.07, z_fascia1 - 0.07)

    for idx in range(len(pil_us) - 1):
        u0 = pil_us[idx] + pil_w * 0.5
        u1 = pil_us[idx + 1] - pil_w * 0.5
        bw = u1 - u0
        if idx == door_idx:
            z_step = zg_lo + 0.14
            z_dtop = z_fascia0 - 0.48
            du0, du1 = u0 + 0.08, u1 - 0.08
            # Door reveal cheeks & granite threshold step
            _box(mesh, fr, "shopfront_dark", u0, du0, -0.24, 0.05, z_base, z_fascia0)
            _box(mesh, fr, "shopfront_dark", du1, u1, -0.24, 0.05, z_base, z_fascia0)
            _box(mesh, fr, "granite_dark", du0 - 0.03, du1 + 0.03, -0.24, 0.10, z_base, z_step)
            # Recessed timber shop door with large glazed upper pane & brass kickplate/handle
            _box(mesh, fr, "timber_dark", du0, du1, -0.22, -0.15, z_step, z_dtop)
            _box(mesh, fr, "window_warm", du0 + 0.12, du1 - 0.12, -0.16, -0.12, z_step + 0.82, z_dtop - 0.14)
            _box(mesh, fr, "gold", du0 + 0.05, du1 - 0.05, -0.15, -0.12, z_step + 0.03, z_step + 0.18)
            _box(mesh, fr, "gold", du1 - 0.14, du1 - 0.09, -0.15, -0.09, z_step + 0.88, z_step + 1.06)
            # Transom bar & glazed fanlight
            _box(mesh, fr, "shopfront_dark", du0, du1, -0.20, 0.02, z_dtop, z_dtop + 0.09)
            _box(mesh, fr, "gold", du0, du1, -0.01, 0.04, z_dtop + 0.02, z_dtop + 0.07)
            _box(mesh, fr, "window_warm", du0 + 0.04, du1 - 0.04, -0.17, -0.12, z_dtop + 0.09, z_fascia0 - 0.04)
        else:
            zw0, zw1 = z_stall + 0.04, z_fascia0 - 0.04
            # Shop window surround + warm-lit display glazing
            _box(mesh, fr, "shopfront_dark", u0, u0 + 0.07, -0.22, 0.04, zw0, zw1)
            _box(mesh, fr, "shopfront_dark", u1 - 0.07, u1, -0.22, 0.04, zw0, zw1)
            _box(mesh, fr, "shopfront_dark", u0, u1, -0.22, 0.04, zw1 - 0.08, zw1)
            _box(mesh, fr, "window_warm", u0 + 0.07, u1 - 0.07, -0.18, -0.13, zw0, zw1 - 0.07)
            # Gold-trimmed inner shopfront bead
            _box(mesh, fr, "gold", u0 + 0.07, u0 + 0.11, -0.13, -0.08, zw0, zw1 - 0.07)
            _box(mesh, fr, "gold", u1 - 0.11, u1 - 0.07, -0.13, -0.08, zw0, zw1 - 0.07)
            _box(mesh, fr, "gold", u0 + 0.07, u1 - 0.07, -0.13, -0.08, zw0, zw0 + 0.04)
            _box(mesh, fr, "gold", u0 + 0.07, u1 - 0.07, -0.13, -0.08, zw1 - 0.11, zw1 - 0.07)
            # High transom rail + 2 slender brass-trimmed mullions
            z_tr = zw0 + (zw1 - zw0) * 0.74
            _box(mesh, fr, "shopfront_dark", u0 + 0.07, u1 - 0.07, -0.14, -0.06, z_tr - 0.035, z_tr + 0.035)
            _box(mesh, fr, "gold", u0 + 0.07, u1 - 0.07, -0.08, -0.04, z_tr - 0.015, z_tr + 0.015)
            for k in (1, 2):
                um = u0 + bw * k / 3.0
                _box(mesh, fr, "shopfront_dark", um - 0.025, um + 0.025, -0.14, -0.07, zw0, zw1 - 0.07)
                _box(mesh, fr, "gold", um - 0.012, um + 0.012, -0.08, -0.05, zw0, zw1 - 0.07)
            # Raised dark panel on stallriser
            _box(mesh, fr, "shopfront_dark", u0 + 0.10, u1 - 0.10, 0.04, 0.08, z_stall - 0.56, z_stall - 0.18)

    # Fascia board with gold borders & signage plaque
    _box(mesh, fr, "shopfront_dark", -0.04, L + 0.04, -0.24, 0.13, z_fascia0, z_fascia1)
    _box(mesh, fr, "gold", 0.12, L - 0.12, 0.11, 0.15, z_fascia0 + 0.05, z_fascia0 + 0.09)
    _box(mesh, fr, "gold", 0.12, L - 0.12, 0.11, 0.15, z_fascia1 - 0.09, z_fascia1 - 0.05)
    _box(mesh, fr, "gold", 0.38, L - 0.38, 0.12, 0.15, z_fascia0 + 0.18, z_fascia1 - 0.18)

    # Projecting shopfront cornice + lead flashing
    mesh.cornice_band(
        ox, oy, dx, dy, nx, ny, -0.04, L + 0.04, z_fascia1,
        m="shopfront_dark", height=0.20, proj=0.30, steps=2,
    )
    _box(mesh, fr, "lead", -0.08, L + 0.08, -0.02, 0.32, z_fascia1 + 0.20, z_fascia1 + 0.24)

    # Projecting wrought-iron "Cigars" / newsagent bracket sign near the Strand corner
    if is_main_strand:
        us = L - 0.42
        z_br = z_gf_top + 0.48
        _box(mesh, fr, "iron", us - 0.03, us + 0.03, 0.0, 0.92, z_br, z_br + 0.05)
        _box(mesh, fr, "iron", us - 0.025, us + 0.025, 0.0, 0.45, z_br - 0.28, z_br - 0.23)
        _box(mesh, fr, "shopfront_dark", us - 0.04, us + 0.04, 0.18, 0.84, z_br - 0.72, z_br - 0.06)
        _box(mesh, fr, "gold", us - 0.05, us + 0.05, 0.24, 0.78, z_br - 0.64, z_br - 0.14)


def _build_upper_street_facade(
    mesh: ArchMesh,
    edge: dict,
    z_gf_top: float,
    z_f1_top: float,
    z_f2_top: float,
    z_eave: float,
    is_main_strand: bool,
) -> None:
    """Three upper red-brick storeys with recessed sash windows, string courses, quoins & dentilled cornice."""
    fr = _frame(edge)
    ox, oy, dx, dy, nx, ny, L = fr

    bay_centers = [L * 0.29, L * 0.71] if is_main_strand else [L * 0.50]
    win_w = 1.12

    floors = [
        (z_gf_top, z_f1_top, z_gf_top + 0.64, z_f1_top - 0.60, "cornice", 2),
        (z_f1_top, z_f2_top, z_f1_top + 0.60, z_f2_top - 0.56, None, 2),
        (z_f2_top, z_eave, z_f2_top + 0.58, z_eave - 0.54, None, 1),
    ]
    for z_fl0, z_fl1, zw0, zw1, ped, n_trans in floors:
        # Lower & upper spandrel bands
        _box(mesh, fr, "brick_red", 0.0, L, -0.24, 0.0, z_fl0, zw0)
        _box(mesh, fr, "brick_red", 0.0, L, -0.24, 0.0, zw1, z_fl1)
        # Brick piers framing window openings (prevents z-fighting with recesses)
        edges_u = [0.0]
        for uc in bay_centers:
            edges_u.extend([uc - win_w * 0.5, uc + win_w * 0.5])
        edges_u.append(L)
        for i in range(0, len(edges_u), 2):
            _box(mesh, fr, "brick_red", edges_u[i], edges_u[i + 1], -0.24, 0.0, zw0, zw1)

        # True 3D recessed London sash windows
        for uc in bay_centers:
            u0, u1 = uc - win_w * 0.5, uc + win_w * 0.5
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny, u0, u1, zw0, zw1,
                reveal_m="stone_warm",
                frame_m="ivory",
                glass_m="pane",
                sill_m="stone_warm",
                lintel_m="stone_warm",
                recess=0.20,
                mullions=1,
                transoms=n_trans,
                sill_proj=0.14,
                lintel_h=0.22,
                lintel_proj=0.09,
                keystone=True,
                pediment=ped,
            )
            # Pair of stone sill corbel brackets
            for ub in (u0 + 0.08, u1 - 0.08):
                _box(mesh, fr, "stone_warm", ub - 0.06, ub + 0.06, 0.0, 0.12, zw0 - 0.26, zw0 - 0.12)

    # Horizontal warm stone string courses at 1st and 2nd floor transitions
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_gf_top, m="stone_warm", height=0.22, proj=0.14, steps=2)
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_f1_top - 0.08, m="stone_warm", height=0.18, proj=0.12, steps=2)
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_f2_top - 0.06, m="stone_warm", height=0.14, proj=0.10, steps=1)

    # Rusticated stone quoins along the exposed NW corner (u=L on main Strand, u=0 on splayed return)
    q_h = 0.42
    n_q = int((z_eave - z_gf_top - 0.36) / q_h)
    for k in range(n_q):
        zq0 = z_gf_top + 0.24 + k * q_h
        zq1 = zq0 + q_h - 0.04
        qw = 0.44 if (k % 2 == 0) else 0.28
        if is_main_strand:
            _box(mesh, fr, "stone_warm", L - qw, L + 0.03, -0.02, 0.05, zq0, zq1)
        else:
            _box(mesh, fr, "stone_warm", -0.03, qw, -0.02, 0.05, zq0, zq1)

    # Main dentilled stone cornice at eave level
    mesh.cornice_band(
        ox, oy, dx, dy, nx, ny, -0.04, L + 0.04, z_eave - 0.28,
        m="stone_warm", height=0.42, proj=0.38, steps=3, dentils=True,
    )


def _build_rear_facade(
    mesh: ArchMesh,
    edge: dict,
    z_base: float,
    z_gf_top: float,
    z_f1_top: float,
    z_f2_top: float,
    z_eave: float,
) -> None:
    """Simpler London stock brick rear facade facing the interior court with sash windows & downpipe."""
    fr = _frame(edge)
    ox, oy, dx, dy, nx, ny, L = fr
    zg_lo = min(float(edge["z_ground_0"]), float(edge["z_ground_1"]))

    # Ground floor: dark brick plinth + recessed timber service door + 1 rear sash window
    z_plinth = zg_lo + 0.72
    _box(mesh, fr, "brick_dark", 0.0, L, -0.24, 0.03, z_base, z_plinth)
    du0, du1 = 0.55, 1.50
    wu0, wu1 = 2.35, 3.55
    z_dtop = z_gf_top - 0.62
    zw_gf0, zw_gf1 = z_plinth + 0.22, z_gf_top - 0.58

    # Ground-floor wall around door & window
    _box(mesh, fr, "stock", 0.0, du0, -0.24, 0.0, z_plinth, z_gf_top)
    _box(mesh, fr, "stock", du1, wu0, -0.24, 0.0, z_plinth, z_gf_top)
    _box(mesh, fr, "stock", wu1, L, -0.24, 0.0, z_plinth, z_gf_top)
    _box(mesh, fr, "stock", du0, du1, -0.24, 0.0, z_dtop, z_gf_top)
    _box(mesh, fr, "stock", wu0, wu1, -0.24, 0.0, z_plinth, zw_gf0)
    _box(mesh, fr, "stock", wu0, wu1, -0.24, 0.0, zw_gf1, z_gf_top)

    # Recessed service door
    _box(mesh, fr, "timber_dark", du0, du1, -0.20, -0.12, zg_lo + 0.08, z_dtop)
    _box(mesh, fr, "stone_warm", du0 - 0.06, du1 + 0.06, -0.02, 0.06, z_dtop, z_dtop + 0.18)

    # Ground-floor rear sash window
    mesh.recessed_window(
        ox, oy, dx, dy, nx, ny, wu0, wu1, zw_gf0, zw_gf1,
        reveal_m="stone_warm", frame_m="ivory", glass_m="pane",
        sill_m="stone_warm", lintel_m="stone_warm",
        recess=0.18, mullions=1, transoms=1, sill_proj=0.10, lintel_h=0.18, lintel_proj=0.05,
    )

    # Upper 3 storeys: 2 simple recessed sash windows in London stock brick
    bay_centers = [L * 0.30, L * 0.70]
    win_w = 1.06
    floors = [
        (z_gf_top, z_f1_top, z_gf_top + 0.68, z_f1_top - 0.56),
        (z_f1_top, z_f2_top, z_f1_top + 0.64, z_f2_top - 0.54),
        (z_f2_top, z_eave, z_f2_top + 0.62, z_eave - 0.52),
    ]
    for z_fl0, z_fl1, zw0, zw1 in floors:
        _box(mesh, fr, "stock", 0.0, L, -0.24, 0.0, z_fl0, zw0)
        _box(mesh, fr, "stock", 0.0, L, -0.24, 0.0, zw1, z_fl1)
        edges_u = [0.0]
        for uc in bay_centers:
            edges_u.extend([uc - win_w * 0.5, uc + win_w * 0.5])
        edges_u.append(L)
        for i in range(0, len(edges_u), 2):
            _box(mesh, fr, "stock", edges_u[i], edges_u[i + 1], -0.24, 0.0, zw0, zw1)

        for uc in bay_centers:
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny, uc - win_w * 0.5, uc + win_w * 0.5, zw0, zw1,
                reveal_m="stone_warm", frame_m="ivory", glass_m="pane",
                sill_m="stone_warm", lintel_m="stone_warm",
                recess=0.18, mullions=1, transoms=1, sill_proj=0.10, lintel_h=0.18, lintel_proj=0.05,
            )

    # Simple cast-iron rainwater downpipe & hopper on rear elevation
    _box(mesh, fr, "iron", 0.16, 0.25, 0.0, 0.09, zg_lo, z_eave - 0.15)
    _box(mesh, fr, "iron", 0.10, 0.31, 0.0, 0.16, z_eave - 0.28, z_eave - 0.04)


def build_refined(spec: dict) -> list:
    mesh = ArchMesh(spec["label"])

    poly_spec = spec["polygons"][0]
    poly = sh.orient_polygons(sg.Polygon(poly_spec["exterior"], poly_spec.get("interiors", [])))
    edges = poly_spec["edges"]

    # Vertical levels calibrated to ground (12.10..12.19) and LiDAR (p50=26.95, p75=27.02, p95=27.64)
    z_base = float(spec["z_ground_min"]) - 1.50   # 10.60 m (1.5 m below lowest ground)
    z_gf_top = 15.65                              # ~3.5 m ground-floor shopfront
    z_f1_top = 18.75                              # 3.1 m 1st floor
    z_f2_top = 21.65                              # 2.9 m 2nd floor
    z_eave = 24.35                                # 2.7 m 3rd floor -> main cornice eave
    z_parapet = 24.90                             # parapet wall top (coping to 25.00)
    z_mansard_top = 27.02                         # 5th-level slate mansard cap matching lidar_p75

    # 1. Inner structural core (inset 0.22 m so recessed windows never z-fight)
    core_poly = poly.buffer(-0.22, join_style=2)
    mesh.extrude_polygon_walls("brick_dark", core_poly, z_base, z_eave)
    mesh.cap_polygon("concrete", core_poly, z_eave)

    # Classify non-party edges: Edge 3 (street_dist ~0.59) is primary Strand frontage,
    # Edge 4 (street_dist ~1.34) is splayed Strand corner return, Edge 1 (street_dist ~5.81) is rear court.
    for edge in edges:
        fr = _frame(edge)
        L = fr[6]
        if edge.get("is_party_wall", False):
            # Clean London stock brick party wall with flush stone coping, zero protrusions
            _box(mesh, fr, "stock", 0.0, L, -0.24, 0.0, z_base, z_parapet)
            _box(mesh, fr, "stone_warm", 0.0, L, -0.26, 0.01, z_parapet, z_parapet + 0.10)
        else:
            sdist = float(edge.get("street_dist", 99.0))
            if sdist < 3.0:
                is_main_strand = (L > 3.5)
                _build_shopfront(mesh, edge, z_base, z_gf_top, is_main_strand=is_main_strand)
                _build_upper_street_facade(
                    mesh, edge, z_gf_top, z_f1_top, z_f2_top, z_eave,
                    is_main_strand=is_main_strand,
                )
                # Brick & stone street parapet above dentilled cornice
                _box(mesh, fr, "brick_red", -0.02, L + 0.02, -0.28, 0.0, z_eave + 0.14, z_parapet)
                _box(mesh, fr, "stone_warm", -0.04, L + 0.04, -0.32, 0.06, z_parapet, z_parapet + 0.11)
            else:
                _build_rear_facade(mesh, edge, z_base, z_gf_top, z_f1_top, z_f2_top, z_eave)
                _box(mesh, fr, "stock", 0.0, L, -0.26, 0.0, z_eave, z_parapet)
                _box(mesh, fr, "stone_warm", -0.02, L + 0.02, -0.28, 0.03, z_parapet, z_parapet + 0.10)

    # 2. Fifth storey: steep dark-slate mansard roof with lead cap (inset 0.85 m fits compact 28.7 m^2 footprint)
    mesh.mansard_roof(
        poly,
        z_eave=z_eave + 0.20,
        z_top=z_mansard_top,
        inset=0.85,
        slope_m="slate_dark",
        cap_m="lead",
        parapet_m="stone_warm",
        parapet_h=0.0,
    )

    # 3. Lead-cheeked mansard dormer windows on non-party facades
    for edge in edges:
        if edge.get("is_party_wall", False):
            continue
        ox, oy, dx, dy, nx, ny, L = _frame(edge)
        sdist = float(edge.get("street_dist", 99.0))
        slope_in = 0.40
        d_ox = ox - slope_in * nx
        d_oy = oy - slope_in * ny
        if sdist < 3.0 and L > 3.5:
            dormer_us = (L * 0.29, L * 0.71)
        else:
            dormer_us = (L * 0.50,)
        for uc in dormer_us:
            mesh.dormer_window(
                d_ox, d_oy, dx, dy, nx, ny,
                uc=uc,
                z0=z_eave + 0.62,
                width=0.98,
                height=1.40,
                depth=0.88,
                cheek_m="lead",
                frame_m="ivory",
                glass_m="pane",
                roof_m="lead",
            )

    # 4. Roofscape: modest central glazed skylight & East party-wall brick chimney stack with terracotta pots
    cx, cy = float(poly.centroid.x), float(poly.centroid.y)
    # Align skylight with primary Strand frontage (longest non-party street edge)
    strand_edge = min(
        (e for e in edges if not e.get("is_party_wall", False)),
        key=lambda e: float(e.get("street_dist", 99.0)),
    )
    ang = atan2(float(strand_edge["dir"][1]), float(strand_edge["dir"][0]))
    mesh.block("lead", cx, cy, z_mansard_top, 1.35, 1.05, 0.22, ang)
    mesh.block("skylight", cx, cy, z_mansard_top + 0.22, 1.15, 0.85, 0.20, ang, top="skylight")

    # Historic brick chimney stack inset along the longest party wall (East wall adjoining 213 Strand)
    east_party = max(
        (e for e in edges if e.get("is_party_wall", False)),
        key=lambda e: float(e["length"]),
    )
    ox, oy, dx, dy, nx, ny, L = _frame(east_party)
    u_mid = L * 0.48
    ch_x = ox + u_mid * dx - 0.68 * nx
    ch_y = oy + u_mid * dy - 0.68 * ny
    ch_ang = atan2(dy, dx)
    mesh.chimney_stack(
        ch_x, ch_y, z_eave + 0.55,
        l=1.55, w=0.68, h=2.45,
        ang=ch_ang,
        body_m="brick",
        cap_m="stone_warm",
        pot_m="terracotta",
        n_pots=3,
    )

    return mesh.to_payload()
