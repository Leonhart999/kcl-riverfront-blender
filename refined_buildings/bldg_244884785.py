"""Refined architectural 3D model for Building #31 (OSM 244884785): The Edgar Wallace.

Real-world building:
  The Edgar Wallace, 40 Essex Street (corner of Essex Street & Devereux Court),
  Temple / Aldwych, London WC2R 3JE.
  Late Victorian public house (rebuilt 1891 as The Essex Head, renamed 1975).
  4-storey corner brick-and-stone building with black-and-gold pub frontage,
  recessed sash windows, corner quoins, dentilled cornice, dark-slate mansard
  with lead-cheeked dormers, roof lantern, and brick chimney stacks.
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


def _build_pub_frontage(mesh: ArchMesh, edge: dict, z_base: float, z_gf_top: float, is_essex: bool) -> None:
    """Victorian black-and-gold pub ground floor with recessed entrance, warm windows, fascia, lanterns, and sign."""
    fr = _frame(edge)
    ox, oy, dx, dy, nx, ny, L = fr
    zg_hi = max(float(edge["z_ground_0"]), float(edge["z_ground_1"]))
    zg_lo = min(float(edge["z_ground_0"]), float(edge["z_ground_1"]))

    z_stall = zg_hi + 0.86
    z_fascia0 = z_gf_top - 0.74
    z_fascia1 = z_gf_top - 0.18

    # Grounded dark granite plinth/stallriser + moulded timber capping + gold bead
    _box(mesh, fr, "granite_dark", 0.0, L, -0.26, 0.05, z_base, z_stall)
    _box(mesh, fr, "shopfront_dark", 0.0, L, -0.02, 0.09, z_stall - 0.06, z_stall + 0.05)
    _box(mesh, fr, "gold", 0.04, L - 0.04, 0.04, 0.08, z_stall - 0.14, z_stall - 0.09)

    # 4 pilasters dividing the street frontage into 3 bays
    pil_w = 0.44
    pil_us = [0.22, L * 0.34, L * 0.66, L - 0.22]
    door_idx = 1 if is_essex else 2

    for up in pil_us:
        hw = pil_w * 0.5
        _box(mesh, fr, "shopfront_dark", up - hw, up + hw, -0.26, 0.12, z_stall, z_fascia0)
        _box(mesh, fr, "granite_dark", up - hw - 0.04, up + hw + 0.04, 0.0, 0.16, z_base, z_stall + 0.10)
        _box(mesh, fr, "gold", up - hw - 0.03, up + hw + 0.03, 0.04, 0.16, z_fascia0 - 0.32, z_fascia0 - 0.26)
        _box(mesh, fr, "shopfront_dark", up - hw - 0.06, up + hw + 0.06, 0.0, 0.20, z_fascia0 - 0.26, z_fascia0)
        _box(mesh, fr, "gold", up - hw - 0.07, up + hw + 0.07, 0.12, 0.22, z_fascia0 - 0.09, z_fascia0 - 0.03)
        # Console bracket supporting fascia cornice
        _box(mesh, fr, "shopfront_dark", up - 0.14, up + 0.14, 0.06, 0.28, z_fascia0, z_fascia1)
        _box(mesh, fr, "gold", up - 0.10, up + 0.10, 0.24, 0.30, z_fascia0 + 0.08, z_fascia1 - 0.08)

    # 3 bays: 2 multi-pane warm-lit pub windows + 1 recessed timber entrance
    for idx in range(3):
        u0 = pil_us[idx] + pil_w * 0.5
        u1 = pil_us[idx + 1] - pil_w * 0.5
        bw = u1 - u0
        if idx == door_idx:
            z_step = zg_lo + 0.16
            z_dtop = z_fascia0 - 0.56
            du0, du1 = u0 + 0.26, u1 - 0.26
            dm = 0.5 * (du0 + du1)
            # Side reveal cheeks & granite step
            _box(mesh, fr, "shopfront_dark", u0, du0, -0.26, 0.05, z_base, z_fascia0)
            _box(mesh, fr, "shopfront_dark", du1, u1, -0.26, 0.05, z_base, z_fascia0)
            _box(mesh, fr, "granite_dark", du0 - 0.04, du1 + 0.04, -0.26, 0.12, z_base, z_step)
            # Recessed timber pub doors with glazed upper panels & gold fittings
            _box(mesh, fr, "timber_dark", du0, du1, -0.24, -0.16, z_step, z_dtop)
            for pu0, pu1 in ((du0 + 0.11, dm - 0.05), (dm + 0.05, du1 - 0.11)):
                _box(mesh, fr, "window_warm", pu0, pu1, -0.17, -0.13, z_step + 1.05, z_dtop - 0.14)
            _box(mesh, fr, "gold", du0 + 0.06, du1 - 0.06, -0.16, -0.13, z_step + 0.04, z_step + 0.20)
            _box(mesh, fr, "gold", du0 + 0.14, du1 - 0.14, -0.16, -0.11, z_step + 0.90, z_step + 0.95)
            # Transom bar & glazed fanlight
            _box(mesh, fr, "shopfront_dark", du0, du1, -0.22, 0.02, z_dtop, z_dtop + 0.11)
            _box(mesh, fr, "gold", du0, du1, -0.02, 0.04, z_dtop + 0.03, z_dtop + 0.08)
            _box(mesh, fr, "window_warm", du0 + 0.04, du1 - 0.04, -0.18, -0.13, z_dtop + 0.11, z_fascia0 - 0.05)
            for k in (1, 2):
                um = du0 + (du1 - du0) * k / 3.0
                _box(mesh, fr, "gold", um - 0.02, um + 0.02, -0.14, -0.10, z_dtop + 0.11, z_fascia0 - 0.05)
        else:
            zw0, zw1 = z_stall + 0.05, z_fascia0 - 0.05
            # Outer black surround + recessed warm pub glass
            _box(mesh, fr, "shopfront_dark", u0, u0 + 0.09, -0.24, 0.04, zw0, zw1)
            _box(mesh, fr, "shopfront_dark", u1 - 0.09, u1, -0.24, 0.04, zw0, zw1)
            _box(mesh, fr, "shopfront_dark", u0, u1, -0.24, 0.04, zw1 - 0.09, zw1)
            _box(mesh, fr, "window_warm", u0 + 0.08, u1 - 0.08, -0.20, -0.15, zw0, zw1 - 0.08)
            # Gold-trimmed inner frame perimeter
            _box(mesh, fr, "gold", u0 + 0.08, u0 + 0.13, -0.15, -0.09, zw0, zw1 - 0.08)
            _box(mesh, fr, "gold", u1 - 0.13, u1 - 0.08, -0.15, -0.09, zw0, zw1 - 0.08)
            _box(mesh, fr, "gold", u0 + 0.08, u1 - 0.08, -0.15, -0.09, zw0, zw0 + 0.05)
            _box(mesh, fr, "gold", u0 + 0.08, u1 - 0.08, -0.15, -0.09, zw1 - 0.13, zw1 - 0.08)
            # Transom & 2 mullions
            z_tr = zw0 + (zw1 - zw0) * 0.72
            _box(mesh, fr, "shopfront_dark", u0 + 0.08, u1 - 0.08, -0.16, -0.07, z_tr - 0.04, z_tr + 0.04)
            _box(mesh, fr, "gold", u0 + 0.08, u1 - 0.08, -0.09, -0.05, z_tr - 0.018, z_tr + 0.018)
            for k in (1, 2):
                um = u0 + bw * k / 3.0
                _box(mesh, fr, "shopfront_dark", um - 0.03, um + 0.03, -0.16, -0.08, zw0, zw1 - 0.08)
                _box(mesh, fr, "gold", um - 0.014, um + 0.014, -0.09, -0.06, zw0, zw1 - 0.08)
            # Decorative raised panel on stallriser
            _box(mesh, fr, "shopfront_dark", u0 + 0.12, u1 - 0.12, 0.04, 0.08, z_stall - 0.62, z_stall - 0.18)

    # Deep black fascia board with gold upper/lower rules and pub lettering relief strip
    _box(mesh, fr, "shopfront_dark", -0.05, L + 0.05, -0.26, 0.14, z_fascia0, z_fascia1)
    _box(mesh, fr, "gold", 0.15, L - 0.15, 0.12, 0.16, z_fascia0 + 0.05, z_fascia0 + 0.09)
    _box(mesh, fr, "gold", 0.15, L - 0.15, 0.12, 0.16, z_fascia1 - 0.09, z_fascia1 - 0.05)
    # Gilded signage plaques across each bay on the fascia
    for idx in range(3):
        u0 = pil_us[idx] + pil_w * 0.6
        u1 = pil_us[idx + 1] - pil_w * 0.6
        _box(mesh, fr, "gold", u0 + 0.25, u1 - 0.25, 0.13, 0.16, z_fascia0 + 0.20, z_fascia1 - 0.20)

    # Projecting shopfront cornice over fascia
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, -0.05, L + 0.05, z_fascia1, m="shopfront_dark", height=0.22, proj=0.34, steps=2)
    _box(mesh, fr, "lead", -0.10, L + 0.10, -0.02, 0.36, z_fascia1 + 0.22, z_fascia1 + 0.26)

    # Victorian wall lanterns on middle pilasters
    for up in pil_us[1:3]:
        _box(mesh, fr, "iron", up - 0.03, up + 0.03, 0.12, 0.44, z_fascia0 - 0.28, z_fascia0 - 0.22)
        _box(mesh, fr, "lamp_glow", up - 0.10, up + 0.10, 0.28, 0.48, z_fascia0 - 0.56, z_fascia0 - 0.28)
        _box(mesh, fr, "iron", up - 0.13, up + 0.13, 0.25, 0.51, z_fascia0 - 0.28, z_fascia0 - 0.20)
        _box(mesh, fr, "iron", up - 0.08, up + 0.08, 0.30, 0.46, z_fascia0 - 0.62, z_fascia0 - 0.56)

    # Hanging pub sign on wrought-iron bracket near the Essex Street / Devereux Court corner
    if is_essex:
        us = L - 0.75
        z_br = z_gf_top + 0.55
        _box(mesh, fr, "iron", us - 0.04, us + 0.04, 0.0, 1.15, z_br, z_br + 0.06)
        _box(mesh, fr, "iron", us - 0.03, us + 0.03, 0.0, 0.55, z_br - 0.35, z_br - 0.29)
        _box(mesh, fr, "shopfront_dark", us - 0.05, us + 0.05, 0.22, 1.04, z_br - 0.92, z_br - 0.08)
        _box(mesh, fr, "gold", us - 0.06, us + 0.06, 0.26, 1.00, z_br - 0.86, z_br - 0.80)
        _box(mesh, fr, "gold", us - 0.06, us + 0.06, 0.26, 1.00, z_br - 0.18, z_br - 0.12)
        _box(mesh, fr, "gold", us - 0.06, us + 0.06, 0.36, 0.90, z_br - 0.68, z_br - 0.32)


def _build_upper_brick_facade(
    mesh: ArchMesh,
    edge: dict,
    z_gf_top: float,
    z_f1_top: float,
    z_eave: float,
    is_essex: bool,
) -> None:
    """Build 1st & 2nd floor Victorian red-brick facade with true recessed sash windows, quoins, and dentilled cornice."""
    fr = _frame(edge)
    ox, oy, dx, dy, nx, ny, L = fr

    # 3 evenly spaced window bays
    bay_centers = [L * 0.20, L * 0.50, L * 0.80]
    win_w = 1.48

    # Build brick piers & spandrel bands around window openings so recesses never z-fight
    floors = [
        (z_gf_top, z_f1_top, z_gf_top + 0.72, z_f1_top - 0.68, "cornice"),
        (z_f1_top, z_eave, z_f1_top + 0.68, z_eave - 0.66, None),
    ]
    for z_fl0, z_fl1, zw0, zw1, ped in floors:
        # Lower spandrel & upper head spandrel
        _box(mesh, fr, "brick_red", 0.0, L, -0.26, 0.0, z_fl0, zw0)
        _box(mesh, fr, "brick_red", 0.0, L, -0.26, 0.0, zw1, z_fl1)
        # Brick piers between windows
        edges_u = [0.0]
        for uc in bay_centers:
            edges_u.extend([uc - win_w * 0.5, uc + win_w * 0.5])
        edges_u.append(L)
        for i in range(0, len(edges_u), 2):
            _box(mesh, fr, "brick_red", edges_u[i], edges_u[i + 1], -0.26, 0.0, zw0, zw1)

        # True 3D recessed Victorian sash windows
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
                transoms=2,
                sill_proj=0.16,
                lintel_h=0.24,
                lintel_proj=0.10,
                keystone=True,
                pediment=ped,
            )
            # Pair of stone sill corbel brackets beneath each window
            for ub in (u0 + 0.08, u1 - 0.08):
                _box(mesh, fr, "stone_warm", ub - 0.07, ub + 0.07, 0.0, 0.14, zw0 - 0.30, zw0 - 0.12)

    # Horizontal Portland/warm stone string courses
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_gf_top, m="stone_warm", height=0.26, proj=0.16, steps=2)
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_f1_top - 0.10, m="stone_warm", height=0.22, proj=0.15, steps=2)

    # Rusticated stone quoins at the exposed SW corner (u=L on Essex St, u=0 on Devereux Ct)
    q_h = 0.44
    n_q = int((z_eave - z_gf_top - 0.40) / q_h)
    for k in range(n_q):
        zq0 = z_gf_top + 0.28 + k * q_h
        zq1 = zq0 + q_h - 0.04
        qw = 0.58 if (k % 2 == 0) else 0.36
        if is_essex:
            _box(mesh, fr, "stone_warm", L - qw, L + 0.04, -0.02, 0.06, zq0, zq1)
        else:
            _box(mesh, fr, "stone_warm", -0.04, qw, -0.02, 0.06, zq0, zq1)

    # Projecting main dentilled cornice at eave level
    mesh.cornice_band(
        ox, oy, dx, dy, nx, ny, -0.05, L + 0.05, z_eave - 0.32,
        m="stone_warm", height=0.46, proj=0.42, steps=3, dentils=True,
    )


def build_refined(spec: dict) -> list:
    mesh = ArchMesh(spec["label"])

    poly_spec = spec["polygons"][0]
    poly = sh.orient_polygons(sg.Polygon(poly_spec["exterior"], poly_spec.get("interiors", [])))
    edges = poly_spec["edges"]

    # Vertical levels calibrated to LiDAR (p50=21.60, p75=22.26, p95=23.42, z_current_max=22.33)
    z_base = float(spec["z_ground_min"]) - 0.60   # 7.95 m (cleanly grounded on sloped street)
    z_gf_top = 12.85                              # ~4.0 m ground-floor pub
    z_f1_top = 16.25                              # 3.4 m 1st floor
    z_eave = 19.55                                # 3.3 m 2nd floor -> cornice eave
    z_mansard_top = 22.32                         # 4th storey slate mansard (matches lidar_p75/z_current_max)

    # 1. Inner structural core (inset by 0.24m so street-facing recessed windows sit cleanly with zero z-fighting)
    core_poly = poly.buffer(-0.24, join_style=2)
    mesh.extrude_polygon_walls("brick_dark", core_poly, z_base, z_eave)
    mesh.cap_polygon("concrete", core_poly, z_eave)

    # 2. Street facades vs clean party walls
    for idx, edge in enumerate(edges):
        fr = _frame(edge)
        L = fr[6]
        if edge.get("is_party_wall", False):
            # Clean London stock brick party wall with no windows or protruding cornices
            _box(mesh, fr, "stock", 0.0, L, -0.26, 0.0, z_base, z_eave + 0.62)
            # Simple flush stone coping on top of party parapet
            _box(mesh, fr, "stone_warm", 0.0, L, -0.28, 0.02, z_eave + 0.62, z_eave + 0.72)
        else:
            is_essex = (edge.get("nearest_street") == "Essex Street")
            _build_pub_frontage(mesh, edge, z_base, z_gf_top, is_essex=is_essex)
            _build_upper_brick_facade(mesh, edge, z_gf_top, z_f1_top, z_eave, is_essex=is_essex)

            # Street-side brick-and-stone parapet above main cornice
            _box(mesh, fr, "brick_red", -0.02, L + 0.02, -0.32, 0.0, z_eave + 0.14, z_eave + 0.62)
            _box(mesh, fr, "stone_warm", -0.04, L + 0.04, -0.36, 0.06, z_eave + 0.62, z_eave + 0.74)

    # 3. Fourth storey: steep dark-slate mansard roof with lead cap
    inner_roof = mesh.mansard_roof(
        poly,
        z_eave=z_eave + 0.25,
        z_top=z_mansard_top,
        inset=1.35,
        slope_m="slate_dark",
        cap_m="lead",
        parapet_m="stone_warm",
        parapet_h=0.0,
    )

    # 4. Lead-cheeked mansard dormer windows on street facades only (3 per street edge)
    for edge in edges:
        if edge.get("is_party_wall", False):
            continue
        ox, oy, dx, dy, nx, ny, L = _frame(edge)
        # Shift dormer origin inward along normal onto the mansard slope
        slope_in = 0.55
        d_ox = ox - slope_in * nx
        d_oy = oy - slope_in * ny
        for uc in (L * 0.20, L * 0.50, L * 0.80):
            mesh.dormer_window(
                d_ox, d_oy, dx, dy, nx, ny,
                uc=uc,
                z0=z_eave + 0.68,
                width=1.28,
                height=1.52,
                depth=1.15,
                cheek_m="lead",
                frame_m="ivory",
                glass_m="pane",
                roof_m="lead",
            )

    # 5. Roofscape details: glazed roof lantern & Victorian brick chimney stacks with terracotta pots
    cx, cy = float(poly.centroid.x), float(poly.centroid.y)
    # Align roof elements with Essex Street edge orientation
    ang = atan2(float(edges[0]["dir"][1]), float(edges[0]["dir"][0]))

    # Central glazed roof lantern over stairwell
    mesh.block("lead", cx, cy, z_mansard_top, 2.4, 1.8, 0.35, ang)
    mesh.block("skylight", cx, cy, z_mansard_top + 0.35, 2.15, 1.55, 0.42, ang, top="skylight")
    mesh.block("lead", cx, cy, z_mansard_top + 0.77, 1.55, 0.95, 0.16, ang)

    # Two Victorian brick chimney stacks positioned inset along the East and North party walls
    for edge in edges:
        if not edge.get("is_party_wall", False):
            continue
        ox, oy, dx, dy, nx, ny, L = _frame(edge)
        u_mid = L * 0.52
        ch_x = ox + u_mid * dx - 0.85 * nx
        ch_y = oy + u_mid * dy - 0.85 * ny
        ch_ang = atan2(dy, dx)
        mesh.chimney_stack(
            ch_x, ch_y, z_eave + 0.50,
            l=1.95, w=0.82, h=2.65,
            ang=ch_ang,
            body_m="brick",
            cap_m="stone_warm",
            pot_m="terracotta",
            n_pots=4,
        )

    return mesh.to_payload()
