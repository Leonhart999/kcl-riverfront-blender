"""Refined architectural 3D model for 146 Strand (OSM ID: 148523757, Route Strand).

Real-world building: 146 Strand, London WC2R 1JD — a narrow 2-bay historic late-Victorian /
Edwardian London commercial terrace townhouse immediately west of Somerset House within the
Strand Conservation Area. Ground floor occupied by Route Strand (Mediterranean grab-and-go
cafe) with upper-floor residential suites behind a 4-storey red brick & Portland stone facade
crowned by a dentilled classical cornice, balustraded parapet, and a 2-dormer slate mansard
roof with skylight lantern and London brick chimney stacks.
"""
from __future__ import annotations

from math import atan2, hypot
import shapely.geometry as sg
import shapely as sh

from refined_buildings.common import ArchMesh


def _add_facade_wall_with_openings(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u_start: float, u_end: float,
    z_bot: float, z_top: float,
    openings: list[tuple[float, float, float, float]],
    wall_m: str,
    d_in: float = -0.26,
    d_out: float = 0.0,
) -> None:
    """Build a solid wall segment with true 3D cut-out apertures for recessed windows/doors.

    `openings` is a sorted list of (u0, u1, z0, z1) within [u_start, u_end] x [z_bot, z_top].
    """
    if not openings:
        mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny, u_start, u_end, d_in, d_out, z_bot, z_top)
        return

    openings = sorted(openings, key=lambda o: o[0])
    cur_u = u_start
    for u0, u1, z0, z1 in openings:
        if u0 > cur_u + 1e-4:
            mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny, cur_u, u0, d_in, d_out, z_bot, z_top)
        # Spandrel below opening
        if z0 > z_bot + 1e-4:
            mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny, u0, u1, d_in, d_out, z_bot, z0)
        # Spandrel above opening
        if z_top > z1 + 1e-4:
            mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny, u0, u1, d_in, d_out, z1, z_top)
        cur_u = u1

    if u_end > cur_u + 1e-4:
        mesh.box_local(wall_m, ox, oy, dx, dy, nx, ny, cur_u, u_end, d_in, d_out, z_bot, z_top)


def _add_shopfront(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    L: float, z_base: float, z_street: float, z_gf_top: float,
) -> None:
    """Build the Victorian/Edwardian Strand ground-floor shopfront (Route Strand) and upper-floor entry."""
    # Dark granite plinth running below pavement level to prevent floating on sloped streets
    mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, 0.0, L, -0.30, 0.04, z_base, z_street + 0.14)

    # Flanking rusticated Portland stone pilasters framing the 5.07m plot
    pil_w = 0.42
    for uc in (pil_w * 0.5, L - pil_w * 0.5):
        # Granite plinth block
        mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, uc - pil_w * 0.5, uc + pil_w * 0.5, -0.26, 0.12, z_base, z_street + 0.58)
        # Rusticated stone shaft blocks
        n_courses = 5
        z_shaft0 = z_street + 0.58
        z_shaft1 = z_gf_top - 0.72
        ch = (z_shaft1 - z_shaft0) / n_courses
        for k in range(n_courses):
            mesh.box_local(
                'stone', ox, oy, dx, dy, nx, ny,
                uc - pil_w * 0.5, uc + pil_w * 0.5,
                -0.26, 0.10,
                z_shaft0 + k * ch + 0.02, z_shaft0 + (k + 1) * ch - 0.02,
            )
            # Recessed rustication joint
            mesh.box_local(
                'stone_warm', ox, oy, dx, dy, nx, ny,
                uc - pil_w * 0.48, uc + pil_w * 0.48,
                -0.26, 0.05,
                z_shaft0 + k * ch, z_shaft0 + k * ch + 0.025,
            )
        # Carved console bracket supporting the shopfront entablature
        mesh.box_local('trim', ox, oy, dx, dy, nx, ny, uc - 0.17, uc + 0.17, -0.02, 0.24, z_gf_top - 0.72, z_gf_top - 0.24)
        mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, uc - 0.14, uc + 0.14, 0.04, 0.28, z_gf_top - 0.48, z_gf_top - 0.24)

    # Inner span between flanking pilasters: u_in0 .. u_in1
    u_in0 = pil_w
    u_in1 = L - pil_w
    # Divider pilaster separating upper-floor residential entrance (left) from Route cafe shopfront (right)
    u_div0 = u_in0 + 1.08
    u_div1 = u_div0 + 0.24

    # Fascia entablature across full ground floor top
    z_fascia0 = z_gf_top - 0.72
    z_fascia1 = z_gf_top - 0.18
    # Dark painted timber fascia signboard
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u_in0 - 0.02, u_in1 + 0.02, -0.26, 0.14, z_fascia0, z_fascia1)
    # Subtle bronze/gold trim mouldings framing fascia signboard
    mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, u_in0 + 0.06, u_in1 - 0.06, 0.12, 0.165, z_fascia0 + 0.05, z_fascia0 + 0.09)
    mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, u_in0 + 0.06, u_in1 - 0.06, 0.12, 0.165, z_fascia1 - 0.09, z_fascia1 - 0.05)
    # Raised lettering bar representation (Route Strand fascia sign)
    u_mid_shop = 0.5 * (u_div1 + u_in1)
    mesh.box_local('ivory', ox, oy, dx, dy, nx, ny, u_mid_shop - 0.85, u_mid_shop + 0.85, 0.13, 0.175, z_fascia0 + 0.17, z_fascia1 - 0.17)
    # Projecting shopfront cornice cap
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_fascia1, m='trim', height=0.22, proj=0.30, steps=2, dentils=False)

    # Divider pier between residential door and cafe shopfront
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u_div0, u_div1, -0.26, 0.09, z_street, z_fascia0)
    mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, u_div0 - 0.01, u_div1 + 0.01, -0.26, 0.11, z_base, z_street + 0.58)

    # --- Left bay: Recessed residential / suites entrance door (146 Strand) ---
    u_d0 = u_in0 + 0.06
    u_d1 = u_div0 - 0.06
    z_door_top = z_street + 2.28
    # Stone threshold step
    mesh.box_local('stone', ox, oy, dx, dy, nx, ny, u_in0, u_div0, -0.34, 0.05, z_street, z_street + 0.14)
    # Recessed reveal jambs
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u_in0, u_d0, -0.34, 0.06, z_street + 0.14, z_fascia0)
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u_d1, u_div0, -0.34, 0.06, z_street + 0.14, z_fascia0)
    # Deeply recessed timber panelled door
    mesh.box_local('timber_dark', ox, oy, dx, dy, nx, ny, u_d0, u_d1, -0.34, -0.22, z_street + 0.14, z_door_top)
    # Raised door panels & brass/bronze kickplate + handle
    pw = (u_d1 - u_d0) * 0.34
    uc_d = 0.5 * (u_d0 + u_d1)
    for zp0, zp1 in ((z_street + 0.34, z_street + 1.05), (z_street + 1.18, z_street + 2.04)):
        mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, uc_d - pw - 0.04, uc_d - 0.04, -0.22, -0.19, zp0, zp1)
        mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, uc_d + 0.04, uc_d + pw + 0.04, -0.22, -0.19, zp0, zp1)
    mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, u_d0 + 0.04, u_d1 - 0.04, -0.22, -0.195, z_street + 0.15, z_street + 0.28)
    # Transom bar & glazed fanlight above residential door
    mesh.box_local('ivory', ox, oy, dx, dy, nx, ny, u_d0, u_d1, -0.32, -0.14, z_door_top, z_door_top + 0.09)
    mesh.box_local('glass_clear', ox, oy, dx, dy, nx, ny, u_d0, u_d1, -0.30, -0.24, z_door_top + 0.09, z_fascia0 - 0.06)
    mesh.box_local('ivory', ox, oy, dx, dy, nx, ny, uc_d - 0.02, uc_d + 0.02, -0.25, -0.21, z_door_top + 0.09, z_fascia0 - 0.06)

    # --- Right bay: Route Strand Cafe shopfront ---
    u_s0 = u_div1
    u_s1 = u_in1
    # Cafe entrance door on left third of shopfront, large display window on right two-thirds
    u_cafe_door1 = u_s0 + 0.96
    z_stall_top = z_street + 0.62
    z_transom = z_fascia0 - 0.56

    # Cafe entrance doorway (recessed)
    mesh.box_local('stone', ox, oy, dx, dy, nx, ny, u_s0, u_cafe_door1, -0.38, 0.04, z_street, z_street + 0.08)
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u_s0, u_s0 + 0.07, -0.36, 0.05, z_street + 0.08, z_fascia0)
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u_cafe_door1 - 0.07, u_cafe_door1, -0.36, 0.05, z_street + 0.08, z_fascia0)
    # Glazed cafe door with lower timber panel
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u_s0 + 0.07, u_cafe_door1 - 0.07, -0.36, -0.26, z_street + 0.08, z_stall_top)
    mesh.box_local('window_warm', ox, oy, dx, dy, nx, ny, u_s0 + 0.08, u_cafe_door1 - 0.08, -0.38, -0.33, z_stall_top, z_transom)
    mesh.box_local('glass_clear', ox, oy, dx, dy, nx, ny, u_s0 + 0.08, u_cafe_door1 - 0.08, -0.32, -0.28, z_stall_top, z_transom)
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u_s0 + 0.07, u_cafe_door1 - 0.07, -0.34, -0.22, z_transom, z_transom + 0.08)
    mesh.box_local('glass_clear', ox, oy, dx, dy, nx, ny, u_s0 + 0.07, u_cafe_door1 - 0.07, -0.32, -0.27, z_transom + 0.08, z_fascia0 - 0.05)

    # Display window stallriser & granite base
    mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, u_cafe_door1, u_s1, -0.28, 0.06, z_base, z_street + 0.22)
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u_cafe_door1, u_s1, -0.28, 0.05, z_street + 0.22, z_stall_top)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, u_cafe_door1 - 0.02, u_s1 + 0.02, -0.26, 0.09, z_stall_top - 0.06, z_stall_top + 0.02)

    # Warm cafe interior glow backing + clear glazing + slim Victorian mullions
    mesh.box_local('window_warm', ox, oy, dx, dy, nx, ny, u_cafe_door1 + 0.05, u_s1 - 0.05, -0.26, -0.20, z_stall_top + 0.02, z_fascia0 - 0.05)
    mesh.box_local('glass_clear', ox, oy, dx, dy, nx, ny, u_cafe_door1 + 0.05, u_s1 - 0.05, -0.16, -0.12, z_stall_top + 0.02, z_fascia0 - 0.05)
    # Transom bar across display window
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u_cafe_door1, u_s1, -0.18, 0.02, z_transom, z_transom + 0.08)
    # Slim vertical mullions dividing display window into 2 panes
    u_mull = 0.5 * (u_cafe_door1 + u_s1)
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u_mull - 0.035, u_mull + 0.035, -0.18, 0.02, z_stall_top, z_fascia0)
    # Small decorative upper transom glazing bars
    for k in (1, 2, 3):
        ut = u_cafe_door1 + (u_s1 - u_cafe_door1) * k / 4.0
        mesh.box_local('ivory', ox, oy, dx, dy, nx, ny, ut - 0.015, ut + 0.015, -0.14, -0.09, z_transom + 0.08, z_fascia0 - 0.05)

    # Compact sloped shopfront awning canopy over the cafe bay
    z_awn_top = z_fascia0 - 0.02
    z_awn_bot = z_fascia0 - 0.42
    d_awn = 0.52
    u_a0 = u_div1 + 0.04
    u_a1 = u_s1 - 0.04

    def P(u, d, z):
        return (ox + u * dx + d * nx, oy + u * dy + d * ny, z)

    # Top sloped awning cloth (outward normal points up & out)
    p00 = P(u_a0, 0.06, z_awn_top)
    p10 = P(u_a1, 0.06, z_awn_top)
    p11 = P(u_a1, d_awn, z_awn_bot)
    p01 = P(u_a0, d_awn, z_awn_bot)
    mesh.quad('shopfront_dark', p01, p11, p10, p00)
    # Underside of awning
    mesh.quad('shopfront_dark', p00, p10, p11, p01)
    # Front valance drop
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, u_a0, u_a1, d_awn - 0.02, d_awn + 0.01, z_awn_bot - 0.14, z_awn_bot)
    # Thin iron support arms
    for ua in (u_a0 + 0.04, u_a1 - 0.04):
        mesh.box_local('iron', ox, oy, dx, dy, nx, ny, ua - 0.015, ua + 0.015, 0.04, d_awn - 0.02, z_awn_bot - 0.04, z_awn_bot)


def _add_terraced_mansard_and_roofscape(
    mesh: ArchMesh,
    poly: sg.Polygon,
    front_edge: dict,
    z_eave: float,
    z_mansard_top: float,
    bay_centers: list[float],
) -> None:
    """Build a London terraced slate mansard roof (sloped front & rear, flush party-wall parapets),
    2 lead-cheeked dormers on the Strand slope, a central skylight lantern, and brick chimney stacks.
    """
    ox, oy = front_edge['p0']
    dx, dy = front_edge['dir']
    nx, ny = front_edge['normal']
    L = front_edge['length']
    ang = atan2(dy, dx)

    # Compute local (u, s) for every polygon vertex, where s = inward depth from Strand front edge
    pts = list(poly.exterior.coords)[:-1]
    s_vals = [-( (px - ox) * nx + (py - oy) * ny ) for px, py in pts]
    s_max = max(s_vals)

    # Helper to transform (u, s) -> (x, y)
    def xy(u: float, s: float) -> tuple[float, float]:
        return (ox + u * dx - s * nx, oy + u * dy - s * ny)

    # Build half-plane clip rectangle in (u, s) for the flat lead roof deck
    inset_front = 1.50
    inset_rear = 1.40
    clip_ring = [
        xy(-2.0, inset_front),
        xy(L + 2.0, inset_front),
        xy(L + 2.0, s_max - inset_rear),
        xy(-2.0, s_max - inset_rear),
    ]
    clip_poly = sh.orient_polygons(sg.Polygon(clip_ring))
    top_deck = poly.intersection(clip_poly)
    if top_deck.geom_type != 'Polygon':
        top_deck = max(top_deck.geoms, key=lambda g: g.area)
    top_deck = sh.orient_polygons(top_deck)

    # Cap the flat lead roof deck
    mesh.cap_polygon('lead', top_deck, z_mansard_top)

    # Find left/right x,y at s = 0.28 (behind parapet) and s = inset_front on poly boundary
    def slice_u_bounds(s_depth: float) -> tuple[float, float]:
        line = sg.LineString([xy(-2.0, s_depth), xy(L + 2.0, s_depth)])
        inter = poly.intersection(line)
        coords = list(inter.coords) if inter.geom_type == 'LineString' else [c for g in inter.geoms for c in g.coords]
        us = [(c[0] - ox) * dx + (c[1] - oy) * dy for c in coords]
        return min(us), max(us)

    # 1. Steep front slate mansard slope (s = 0.28 at z_eave -> s = inset_front at z_mansard_top)
    u_f0_lo, u_f1_lo = slice_u_bounds(0.28)
    u_f0_hi, u_f1_hi = slice_u_bounds(inset_front)
    pf_a = (*xy(u_f0_lo, 0.28), z_eave)
    pf_b = (*xy(u_f1_lo, 0.28), z_eave)
    pf_c = (*xy(u_f1_hi, inset_front), z_mansard_top)
    pf_d = (*xy(u_f0_hi, inset_front), z_mansard_top)
    # Outward normal faces +n (toward Strand) and +z (up)
    mesh.quad('slate_dark', pf_a, pf_b, pf_c, pf_d)

    # Lead ridge flashing along front mansard crest
    mesh.box_local('lead', ox, oy, dx, dy, nx, ny, u_f0_hi, u_f1_hi, -inset_front - 0.14, -inset_front + 0.06, z_mansard_top - 0.04, z_mansard_top + 0.07)

    # Lead gutter tray behind Strand front parapet
    mesh.box_local('lead', ox, oy, dx, dy, nx, ny, u_f0_lo, u_f1_lo, -0.34, -0.02, z_eave - 0.05, z_eave + 0.04)

    # 2. Rear slate mansard slope (s = s_max - inset_rear at z_mansard_top -> rear edge at z_eave)
    u_r0_hi, u_r1_hi = slice_u_bounds(s_max - inset_rear)
    u_r0_lo, u_r1_lo = slice_u_bounds(s_max - 0.25)
    pr_a = (*xy(u_r1_lo, s_max - 0.25), z_eave)
    pr_b = (*xy(u_r0_lo, s_max - 0.25), z_eave)
    pr_c = (*xy(u_r0_hi, s_max - inset_rear), z_mansard_top)
    pr_d = (*xy(u_r1_hi, s_max - inset_rear), z_mansard_top)
    mesh.quad('slate_dark', pr_a, pr_b, pr_c, pr_d)
    # Rear gutter cap
    mesh.box_local('lead', ox, oy, dx, dy, nx, ny, u_r0_lo, u_r1_lo, -(s_max - 0.02), -(s_max - 0.30), z_eave - 0.05, z_eave + 0.04)

    # 3. Raised party-wall parapet coping strips along west & east party walls (strictly inset inward, zero overhang!)
    # Left (East) and Right (West) edges of the plot rise as firebreak parapets to z_mansard_top + 0.38
    z_pw_top = z_mansard_top + 0.36
    # Use inset polygon ring minus front & rear strips
    p_in = poly.buffer(-0.32, join_style=2)
    p_ring = poly.difference(p_in)
    # Clip the perimeter ring to exclude the front 0.32m strip (which has its own balustraded parapet)
    side_clip = sh.orient_polygons(sg.Polygon([
        xy(-2.0, 0.30),
        xy(L + 2.0, 0.30),
        xy(L + 2.0, s_max + 2.0),
        xy(-2.0, s_max + 2.0),
    ]))
    pw_parapet = p_ring.intersection(side_clip)
    if not pw_parapet.is_empty:
        mesh.extrude_polygon_walls('stock', pw_parapet, z_eave - 0.05, z_pw_top)
        mesh.cap_polygon('trim', pw_parapet, z_pw_top)

    # 4. Two authentic lead-cheeked Victorian dormer windows on the Strand mansard slope
    ox_d = ox - 0.58 * nx
    oy_d = oy - 0.58 * ny
    for uc in bay_centers:
        # Place dormer emerging cleanly from the sloped mansard behind the front parapet
        mesh.dormer_window(
            ox_d, oy_d, dx, dy, nx, ny,
            uc=uc,
            z0=z_eave + 0.58,
            width=1.16,
            height=1.56,
            depth=0.98,
            cheek_m='lead',
            frame_m='ivory',
            glass_m='pane',
            roof_m='lead',
        )

    # 5. Central glazed Victorian roof skylight / stairwell lantern on the flat lead deck
    u_mid = 0.5 * L
    s_sky = 0.50 * s_max
    sky_u0, sky_u1 = u_mid - 1.05, u_mid + 1.05
    sky_s0, sky_s1 = s_sky - 1.65, s_sky + 1.65
    # Lead upstand kerb
    mesh.box_local('lead', ox, oy, dx, dy, nx, ny, sky_u0, sky_u1, -sky_s1, -sky_s0, z_mansard_top, z_mansard_top + 0.38)
    # Pitched glazed lantern ridge running along s (north-south)
    z_sky0 = z_mansard_top + 0.38
    z_sky1 = z_mansard_top + 0.92
    # Four glazed slopes + gable ends
    k00 = (*xy(sky_u0 + 0.06, sky_s0 + 0.06), z_sky0)
    k10 = (*xy(sky_u1 - 0.06, sky_s0 + 0.06), z_sky0)
    k11 = (*xy(sky_u1 - 0.06, sky_s1 - 0.06), z_sky0)
    k01 = (*xy(sky_u0 + 0.06, sky_s1 - 0.06), z_sky0)
    r0 = (*xy(u_mid, sky_s0 + 0.25), z_sky1)
    r1 = (*xy(u_mid, sky_s1 - 0.25), z_sky1)
    mesh.quad('skylight', k01, k00, r0, r1)
    mesh.quad('skylight', k10, k11, r1, r0)
    mesh.face('skylight', (k00, k10, r0))
    mesh.face('skylight', (k11, k01, r1))
    # Iron ridge cap & transverse glazing bars
    mesh.box_local('iron', ox, oy, dx, dy, nx, ny, u_mid - 0.04, u_mid + 0.04, -(sky_s1 - 0.22), -(sky_s0 + 0.22), z_sky1 - 0.02, z_sky1 + 0.05)
    for t in (0.25, 0.50, 0.75):
        sb = sky_s0 + 0.06 + t * (sky_s1 - sky_s0 - 0.12)
        mesh.box_local('iron', ox, oy, dx, dy, nx, ny, sky_u0 + 0.06, sky_u1 - 0.06, -sb - 0.02, -sb + 0.02, z_sky0, z_sky0 + 0.06)

    # 6. Small roof access hatch / plant louvre box toward the rear deck
    mesh.box_local('lead', ox, oy, dx, dy, nx, ny, u_mid - 0.65, u_mid + 0.65, -(s_max - 2.3), -(s_max - 3.6), z_mansard_top, z_mansard_top + 0.68)
    mesh.box_local('iron', ox, oy, dx, dy, nx, ny, u_mid - 0.58, u_mid + 0.58, -(s_max - 2.25), -(s_max - 2.32), z_mansard_top + 0.12, z_mansard_top + 0.56)

    # 7. Two authentic London brick chimney stacks with terracotta chimney pots along the party walls
    # Front-west chimney stack
    cx1, cy1 = xy(L - 0.68, 4.4)
    mesh.chimney_stack(
        cx1, cy1, z_mansard_top - 0.10,
        l=2.05, w=0.72, h=1.75,
        ang=ang + 1.5708,
        body_m='stock', cap_m='trim', pot_m='terracotta', n_pots=4,
    )
    # Rear-east chimney stack
    cx2, cy2 = xy(0.68, s_max - 4.2)
    mesh.chimney_stack(
        cx2, cy2, z_mansard_top - 0.10,
        l=1.75, w=0.68, h=1.55,
        ang=ang + 1.5708,
        body_m='stock', cap_m='trim', pot_m='terracotta', n_pots=3,
    )


def build_refined(spec: dict) -> list:
    """Build the refined architectural mesh for 146 Strand (OSM ID 148523757)."""
    mesh = ArchMesh(spec['label'])

    poly_spec = spec['polygons'][0]
    poly = sh.orient_polygons(sg.Polygon(poly_spec['exterior'], poly_spec.get('interiors', [])))
    edges = poly_spec['edges']

    # Locate the Strand street-facing edge (is_party_wall == False)
    street_edges = [e for e in edges if not e.get('is_party_wall', False)]
    if not street_edges:
        street_edges = [max(edges, key=lambda e: e['length'])]
    front_edge = street_edges[0]

    # Elevations grounded cleanly below z_ground_min so plinth never floats on slopes
    z_base = float(spec['z_ground_min']) - 0.60
    z_street = float(min(front_edge['z_ground_0'], front_edge['z_ground_1']))

    # Storey schedule calibrated to match lidar_p75 (~31.78m) and z_current_max (~30.84m)
    z_gf_top = z_street + 3.84      # 15.85m (Ground floor shopfront: Route Strand)
    z_f1_top = z_gf_top + 3.50      # 19.35m (1st floor piano nobile)
    z_f2_top = z_f1_top + 3.20      # 22.55m (2nd floor)
    z_f3_top = z_f2_top + 3.00      # 25.55m (3rd floor)
    z_f4_top = z_f3_top + 2.90      # 28.45m (4th floor beneath main cornice)
    z_eave = z_f4_top + 0.42        # 28.87m (top of main cornice)
    z_mansard_top = z_eave + 2.78   # 31.65m (matches lidar_p75 = 31.78m)

    # 1. Clean masonry party walls (ZERO windows, ZERO protruding cornices on party walls)
    for e in edges:
        if e.get('is_party_wall', False):
            p0, p1 = e['p0'], e['p1']
            mesh.quad(
                'stock',
                (p0[0], p0[1], z_base),
                (p1[0], p1[1], z_base),
                (p1[0], p1[1], z_eave),
                (p0[0], p0[1], z_eave),
            )

    # Solid bottom cap at z_base for watertightness
    mesh.cap_polygon('granite_dark', poly, z_base)

    # 2. Strand Street Facade (5.073m wide, facing NNW onto the Strand)
    ox, oy = front_edge['p0']
    dx, dy = front_edge['dir']
    nx, ny = front_edge['normal']
    L = front_edge['length']

    # Solid recessed inner backing wall at d = -0.38 .. -0.28 behind the entire facade (prevents light leaks)
    mesh.box_local('stone_dark', ox, oy, dx, dy, nx, ny, 0.05, L - 0.05, -0.40, -0.28, z_base, z_eave)

    # Ground Floor Shopfront (Route Strand + residential entrance)
    _add_shopfront(mesh, ox, oy, dx, dy, nx, ny, L, z_base, z_street, z_gf_top)

    # Two-bay upper window layout centered symmetrically on the 5.073m Strand facade
    bay_w = 1.24
    bay_centers = [L * 0.305, L * 0.695]
    bay_spans = [(uc - bay_w * 0.5, uc + bay_w * 0.5) for uc in bay_centers]

    # Upper storey definitions: (z_lo, z_hi, win_bot_off, win_top_off, mullions, transoms, keystone, pediment, balcony)
    storeys = [
        (z_gf_top, z_f1_top, 0.42, 0.54, 1, 2, True,  'triangular', True),   # 1st floor: piano nobile + Juliet balconies
        (z_f1_top, z_f2_top, 0.66, 0.48, 1, 1, True,  'cornice',    False),  # 2nd floor: cornice-hooded sashes
        (z_f2_top, z_f3_top, 0.64, 0.44, 1, 1, True,  None,         False),  # 3rd floor: keystoned sashes + continuous sill band
        (z_f3_top, z_f4_top, 0.62, 0.46, 1, 1, False, None,         False),  # 4th floor: attic-story sashes below main cornice
    ]

    for idx, (z_lo, z_hi, wb, wt, mulls, trans, ks, ped, balc) in enumerate(storeys):
        wz0 = z_lo + wb
        wz1 = z_hi - wt
        openings = [(u0, u1, wz0, wz1) for u0, u1 in bay_spans]
        # Warm London red brick facade wall with true 3D apertures
        _add_facade_wall_with_openings(
            mesh, ox, oy, dx, dy, nx, ny,
            0.0, L, z_lo, z_hi,
            openings, wall_m='brick_red', d_in=-0.26, d_out=0.0,
        )
        # True 3D recessed sash windows inside each aperture
        for u0, u1 in bay_spans:
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny,
                u0=u0, u1=u1, z0=wz0, z1=wz1,
                reveal_m='trim',
                frame_m='ivory',
                glass_m='pane',
                sill_m='trim',
                lintel_m='trim',
                recess=0.22,
                mullions=mulls,
                transoms=trans,
                sill_proj=0.14 if not balc else 0.16,
                lintel_h=0.20,
                lintel_proj=0.09,
                keystone=ks,
                pediment=ped,
                balcony=balc,
                iron_m='iron',
            )

        # Horizontal Portland stone string courses / sill bands
        if idx == 0:
            # Moulded belt course at top of 1st floor
            mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_hi - 0.14, m='trim', height=0.20, proj=0.18, steps=2)
        elif idx == 2:
            # Continuous stone sill band across 3rd floor
            mesh.box_local('stone', ox, oy, dx, dy, nx, ny, 0.0, L, -0.02, 0.11, wz0 - 0.15, wz0 - 0.01)

    # Flanking vertical rusticated Portland stone quoin strips framing the red brick upper facade
    q_h = 0.42
    z_q = z_gf_top
    course = 0
    while z_q < z_f4_top - 0.10:
        z_qn = min(z_q + q_h - 0.02, z_f4_top)
        qw = 0.36 if (course % 2 == 0) else 0.24
        mesh.box_local('stone', ox, oy, dx, dy, nx, ny, 0.0, qw, -0.02, 0.06, z_q, z_qn)
        mesh.box_local('stone', ox, oy, dx, dy, nx, ny, L - qw, L, -0.02, 0.06, z_q, z_qn)
        z_q += q_h
        course += 1

    # 3. Crowning stepped classical main cornice with dentils & balustraded Strand parapet
    mesh.cornice_band(
        ox, oy, dx, dy, nx, ny,
        0.0, L, z_f4_top - 0.05,
        m='trim', height=0.47, proj=0.40, steps=3, dentils=True,
    )
    # Stone parapet pedestals (left, center, right) + recessed balustrade panels
    z_par0 = z_eave
    z_par1 = z_eave + 0.72
    # Solid lower parapet plinth
    mesh.box_local('stone', ox, oy, dx, dy, nx, ny, 0.0, L, -0.30, 0.04, z_par0, z_par0 + 0.16)
    # Coping rail on top
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, -0.02, L + 0.02, -0.34, 0.09, z_par1 - 0.12, z_par1)
    # Three stone parapet piers (left, center, right)
    pier_spans = [(0.0, 0.46), (L * 0.5 - 0.24, L * 0.5 + 0.24), (L - 0.46, L)]
    for pu0, pu1 in pier_spans:
        mesh.box_local('stone', ox, oy, dx, dy, nx, ny, pu0, pu1, -0.30, 0.06, z_par0 + 0.16, z_par1 - 0.12)
    # Balusters in the two open balustrade bays aligned over the window bays
    for (b0, b1) in ((0.46, L * 0.5 - 0.24), (L * 0.5 + 0.24, L - 0.46)):
        n_bal = 6
        for k in range(n_bal):
            ub = b0 + (b1 - b0) * (k + 0.5) / n_bal
            mesh.box_local('stone_warm', ox, oy, dx, dy, nx, ny, ub - 0.055, ub + 0.055, -0.22, -0.04, z_par0 + 0.16, z_par1 - 0.12)

    # 4. Terraced slate mansard roof, 2 dormers, central skylight lantern, and London brick chimneys
    _add_terraced_mansard_and_roofscape(
        mesh, poly, front_edge,
        z_eave=z_eave,
        z_mansard_top=z_mansard_top,
        bay_centers=bay_centers,
    )

    return mesh.to_payload()
