"""Refined architectural model for Building #26 (OSM 99952332): The Lyceum Tavern, 354 Strand.

Real-world architectural profile:
- Address: 354 Strand, London WC2R 0HS (mid-terrace pub beside the Lyceum Theatre / Wellington St).
- Era & Style: Edwardian / Late Victorian London pub terrace (rebuilt c. 1906, formerly Henekey's Wine Bar).
- Massing: 4 storeys + slate mansard loft over an L-shaped footprint (8.50m Strand frontage,
  16.73m depth along east party wall, rear courtyard/lightwell on north-west).
- Strand Frontage (South): Dark granite plinth, golden/dark-timber panelled traditional pub frontage
  with leaded/warm-glazed windows, recessed panelled doors, gilded fascia & cornice, two scrolled-iron
  white hanging lantern signs, hanging flower baskets, cream/off-white stucco upper storeys (3 bays)
  with banded stone piers, pedimented 1st-floor sash windows with Juliet ironwork, iconic projecting
  wooden barrel clock on wrought-iron bracket between 1st & 2nd floors, dentil main cornice, and
  classical parapet with central pedimented attic crest.
- Rear Courtyard Elevations (North/West): London stock brick with red-brick flat arches, stone sills,
  multi-pane sash windows, ground-floor pub courtyard conservatory entrance, and cast-iron downpipe.
- Party Walls (West & East): Clean flush stock-brick masonry with zero windows or protruding trim.
- Roofscape: Dark slate mansard with lead-clad dormers, flat lead deck, glazed roof lantern,
  kitchen extract housing, and twin brick chimney stacks with terracotta pots.
"""
from __future__ import annotations

from math import atan2, cos, hypot, pi, sin
import shapely.geometry as sg
import shapely as sh

from refined_buildings.common import ArchMesh


def _add_oriented_cylinder(
    mesh: ArchMesh,
    m: str,
    cx: float, cy: float, cz: float,
    ax: float, ay: float, az: float,
    bx: float, by: float, bz: float,
    r0: float, r1: float,
    half_len: float,
    n: int = 12,
    cap_m: str | None = None,
) -> None:
    """Build a cylinder along unit axis (ax, ay, az) with radial basis (bx, by, bz)."""
    # Orthogonal vector c = a x b
    kx = ay * bz - az * by
    ky = az * bx - ax * bz
    kz = ax * by - ay * bx

    def ring(t: float, r: float):
        pts = []
        for i in range(n):
            ang = 2.0 * pi * i / n
            ca, sa = cos(ang), sin(ang)
            px = cx + t * ax + r * (ca * bx + sa * kx)
            py = cy + t * ay + r * (ca * by + sa * ky)
            pz = cz + t * az + r * (ca * bz + sa * kz)
            pts.append((px, py, pz))
        return pts

    r_neg = ring(-half_len, r0)
    r_pos = ring(half_len, r1)
    for i in range(n):
        j = (i + 1) % n
        mesh.quad(m, r_neg[i], r_neg[j], r_pos[j], r_pos[i])
    if cap_m is not None:
        mesh.face(cap_m, list(reversed(r_neg)))
        mesh.face(cap_m, r_pos)


def _add_barrel_clock(
    mesh: ArchMesh,
    ox: float, oy: float,
    dx: float, dy: float,
    nx: float, ny: float,
    uc: float,
    z_mount: float,
) -> None:
    """Build the iconic projecting wooden barrel clock of the Lyceum Tavern (formerly Henekey's)."""
    # Wall mounting backplate
    mesh.box_local('iron', ox, oy, dx, dy, nx, ny, uc - 0.14, uc + 0.14, -0.02, 0.05, z_mount - 0.48, z_mount + 0.42)
    # Main horizontal wrought-iron cantilever arm
    mesh.box_local('iron', ox, oy, dx, dy, nx, ny, uc - 0.04, uc + 0.04, 0.02, 1.25, z_mount + 0.24, z_mount + 0.32)
    # Lower diagonal strut / scroll bracket (stepped segments)
    for step in range(4):
        t0 = step / 4.0
        t1 = (step + 1) / 4.0
        d0 = 0.04 + 0.90 * t0
        d1 = 0.04 + 0.90 * t1
        z0 = (z_mount - 0.42) + 0.66 * t0
        z1 = (z_mount - 0.42) + 0.66 * t1 + 0.05
        mesh.box_local('iron', ox, oy, dx, dy, nx, ny, uc - 0.03, uc + 0.03, d0, d1, z0, z1)
    # Hanging iron rods from arm to barrel
    for du in (-0.24, 0.24):
        mesh.box_local('iron', ox, oy, dx, dy, nx, ny, uc + du - 0.022, uc + du + 0.022, 0.80, 0.86, z_mount - 0.08, z_mount + 0.26)

    # Barrel center (oriented parallel to Strand so clock faces are readable along the street)
    bd = 0.83
    bz = z_mount - 0.32
    cx = ox + uc * dx + bd * nx
    cy = oy + uc * dy + bd * ny

    # Bulged wooden barrel (3 segments: left taper, middle belly, right taper)
    # Axis along (dx, dy, 0), radial basis (nx, ny, 0)
    _add_oriented_cylinder(mesh, 'timber_dark', cx, cy, bz, dx, dy, 0.0, nx, ny, 0.0, 0.31, 0.36, 0.18, n=12, cap_m=None)
    # Left end taper
    cx_l = cx - 0.27 * dx
    cy_l = cy - 0.27 * dy
    _add_oriented_cylinder(mesh, 'timber_dark', cx_l, cy_l, bz, dx, dy, 0.0, nx, ny, 0.0, 0.27, 0.31, 0.09, n=12, cap_m=None)
    # Right end taper
    cx_r = cx + 0.27 * dx
    cy_r = cy + 0.27 * dy
    _add_oriented_cylinder(mesh, 'timber_dark', cx_r, cy_r, bz, dx, dy, 0.0, nx, ny, 0.0, 0.31, 0.27, 0.09, n=12, cap_m=None)

    # Iron barrel hoops
    for off, rad in ((-0.26, 0.295), (-0.12, 0.355), (0.12, 0.355), (0.26, 0.295)):
        hx = cx + off * dx
        hy = cy + off * dy
        _add_oriented_cylinder(mesh, 'iron', hx, hy, bz, dx, dy, 0.0, nx, ny, 0.0, rad, rad, 0.025, n=12, cap_m=None)

    # Clock faces on both circular ends (gold bezel + ivory dial + iron hands)
    for side in (-1.0, 1.0):
        ex = cx + side * 0.365 * dx
        ey = cy + side * 0.365 * dy
        _add_oriented_cylinder(mesh, 'gold', ex, ey, bz, dx, dy, 0.0, nx, ny, 0.0, 0.26, 0.26, 0.015, n=12, cap_m='ivory')
        # Simple clock hands protruding slightly outside dial
        hd = side * 0.388
        mesh.box_local('iron', ox, oy, dx, dy, nx, ny, uc + hd - 0.012, uc + hd + 0.012, bd - 0.015, bd + 0.015, bz, bz + 0.16)
        mesh.box_local('iron', ox, oy, dx, dy, nx, ny, uc + hd - 0.012, uc + hd + 0.012, bd, bd + 0.12, bz - 0.015, bz + 0.015)


def _add_hanging_lantern(
    mesh: ArchMesh,
    ox: float, oy: float,
    dx: float, dy: float,
    nx: float, ny: float,
    uc: float,
    z_mount: float,
) -> None:
    """Victorian white-glazed pub lantern sign on scrolled black ironwork."""
    # Wall bracket & arm
    mesh.box_local('iron', ox, oy, dx, dy, nx, ny, uc - 0.06, uc + 0.06, -0.02, 0.04, z_mount - 0.22, z_mount + 0.22)
    mesh.box_local('iron', ox, oy, dx, dy, nx, ny, uc - 0.025, uc + 0.025, 0.02, 0.78, z_mount + 0.14, z_mount + 0.20)
    mesh.box_local('iron', ox, oy, dx, dy, nx, ny, uc - 0.02, uc + 0.02, 0.02, 0.45, z_mount - 0.16, z_mount - 0.11)
    # Lantern hood & finial
    mesh.box_local('iron', ox, oy, dx, dy, nx, ny, uc - 0.20, uc + 0.20, 0.44, 0.84, z_mount + 0.04, z_mount + 0.14)
    mesh.box_local('iron', ox, oy, dx, dy, nx, ny, uc - 0.11, uc + 0.11, 0.53, 0.75, z_mount + 0.14, z_mount + 0.25)
    # Glowing white glass lantern body
    mesh.box_local('lamp_glow', ox, oy, dx, dy, nx, ny, uc - 0.16, uc + 0.16, 0.48, 0.80, z_mount - 0.34, z_mount + 0.04)
    # Corner frame ribs & bottom cap
    for du in (-0.17, 0.17):
        for dd in (0.47, 0.81):
            mesh.box_local('iron', ox, oy, dx, dy, nx, ny, uc + du - 0.015, uc + du + 0.015, dd - 0.015, dd + 0.015, z_mount - 0.36, z_mount + 0.05)
    mesh.box_local('iron', ox, oy, dx, dy, nx, ny, uc - 0.14, uc + 0.14, 0.50, 0.78, z_mount - 0.41, z_mount - 0.34)


def _add_flower_basket(
    mesh: ArchMesh,
    ox: float, oy: float,
    dx: float, dy: float,
    nx: float, ny: float,
    uc: float,
    z_mount: float,
) -> None:
    """Seasonal Victorian pub hanging flower basket."""
    mesh.box_local('iron', ox, oy, dx, dy, nx, ny, uc - 0.02, uc + 0.02, 0.0, 0.42, z_mount + 0.22, z_mount + 0.26)
    mesh.box_local('iron', ox, oy, dx, dy, nx, ny, uc - 0.015, uc + 0.015, 0.36, 0.40, z_mount - 0.02, z_mount + 0.24)
    bx = ox + uc * dx + 0.38 * nx
    by = oy + uc * dy + 0.38 * ny
    mesh.cylinder('timber_dark', bx, by, z_mount - 0.22, 0.10, 0.22, 0.20, n=8)
    mesh.cylinder('leaf1', bx, by, z_mount - 0.05, 0.24, 0.18, 0.18, n=8)
    mesh.cylinder('red', bx + 0.06 * dx, by + 0.06 * dy, z_mount + 0.04, 0.11, 0.07, 0.10, n=6)
    mesh.cylinder('red', bx - 0.07 * dx, by - 0.07 * dy, z_mount + 0.02, 0.10, 0.06, 0.10, n=6)


def _build_strand_facade(
    mesh: ArchMesh,
    edge: dict,
    z_base: float,
    z_gf_top: float,
    z_f1_top: float,
    z_f2_top: float,
    z_f3_top: float,
    z_eave: float,
) -> None:
    """Build the ornate Strand street elevation (Edge 1, 8.50m wide)."""
    ox, oy = edge['p0']
    dx, dy = edge['dir']
    nx, ny = edge['normal']
    L = edge['length']

    # 1. Dark granite plinth grounded below z_ground_min (handles Strand slope cleanly)
    z_plinth_top = 13.75
    mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, -0.02, L + 0.02, -0.04, 0.10, z_base, z_plinth_top)
    # Moulded plinth capping ledge
    mesh.box_local('stone_dark', ox, oy, dx, dy, nx, ny, -0.02, L + 0.02, -0.02, 0.14, z_plinth_top, z_plinth_top + 0.12)

    # 2. Ground-floor Edwardian timber-panelled pub frontage (z = 13.87 .. 17.25)
    z_sf_lo = z_plinth_top + 0.12
    z_sf_hi = z_gf_top - 0.90  # 17.25
    # Backing timber shopfront surround
    mesh.box_local('timber_dark', ox, oy, dx, dy, nx, ny, 0.0, L, -0.06, 0.06, z_sf_lo, z_sf_hi)

    # Four fluted timber pilasters with granite bases and gilded capitals
    pilaster_u = [0.22, 2.85, 5.65, L - 0.22]
    for uc in pilaster_u:
        mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, uc - 0.24, uc + 0.24, 0.0, 0.24, z_base, z_sf_lo + 0.35)
        mesh.box_local('timber_dark', ox, oy, dx, dy, nx, ny, uc - 0.21, uc + 0.21, 0.0, 0.20, z_sf_lo + 0.35, z_sf_hi - 0.32)
        # Fluting ribs
        for fl in (-0.11, 0.0, 0.11):
            mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, uc + fl - 0.025, uc + fl + 0.025, 0.18, 0.23, z_sf_lo + 0.45, z_sf_hi - 0.40)
        # Gilded capital & console bracket
        mesh.box_local('gold', ox, oy, dx, dy, nx, ny, uc - 0.25, uc + 0.25, 0.0, 0.27, z_sf_hi - 0.32, z_sf_hi - 0.04)
        mesh.box_local('timber_dark', ox, oy, dx, dy, nx, ny, uc - 0.26, uc + 0.26, 0.0, 0.30, z_sf_hi - 0.04, z_sf_hi + 0.12)

    # Left bay (u = 0.45 .. 2.62): Main pub entrance door (left) + leaded pub window (right)
    # Recessed doorway
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, 0.52, 1.50, -0.45, 0.06, z_base, z_sf_hi - 0.08)
    mesh.box_local('timber_dark', ox, oy, dx, dy, nx, ny, 0.60, 1.42, -0.42, -0.34, z_plinth_top - 0.15, z_sf_hi - 0.65)
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, 0.64, 1.38, -0.35, -0.32, z_plinth_top - 0.12, z_plinth_top + 0.10)  # brass kickplate
    mesh.box_local('window_warm', ox, oy, dx, dy, nx, ny, 0.70, 1.32, -0.36, -0.31, z_sf_lo + 1.05, z_sf_hi - 0.78)
    # Fanlight over door
    mesh.box_local('window_warm', ox, oy, dx, dy, nx, ny, 0.60, 1.42, -0.36, -0.30, z_sf_hi - 0.58, z_sf_hi - 0.16)
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, 0.56, 1.46, -0.38, -0.26, z_sf_hi - 0.65, z_sf_hi - 0.58)

    # Left bay pub window + timber stallriser
    mesh.box_local('timber_dark', ox, oy, dx, dy, nx, ny, 1.58, 2.58, 0.0, 0.14, z_sf_lo, z_sf_lo + 0.82)
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, 1.66, 2.50, 0.12, 0.16, z_sf_lo + 0.12, z_sf_lo + 0.70)
    mesh.recessed_window(
        ox, oy, dx, dy, nx, ny, 1.60, 2.56, z_sf_lo + 0.85, z_sf_hi - 0.16,
        reveal_m='timber_dark', frame_m='timber_dark', glass_m='window_warm',
        sill_m='timber_dark', lintel_m='timber_dark', recess=0.22,
        mullions=1, transoms=2, sill_proj=0.16, lintel_h=0.10, lintel_proj=0.10,
    )

    # Center bay (u = 3.08 .. 5.42): Grand tripartite pub window with gilded stallriser panels
    mesh.box_local('timber_dark', ox, oy, dx, dy, nx, ny, 3.08, 5.42, 0.0, 0.14, z_sf_lo, z_sf_lo + 0.82)
    for pu0, pu1 in ((3.20, 3.82), (3.94, 4.56), (4.68, 5.30)):
        mesh.box_local('gold', ox, oy, dx, dy, nx, ny, pu0, pu1, 0.12, 0.16, z_sf_lo + 0.12, z_sf_lo + 0.70)
    mesh.recessed_window(
        ox, oy, dx, dy, nx, ny, 3.12, 5.38, z_sf_lo + 0.85, z_sf_hi - 0.16,
        reveal_m='timber_dark', frame_m='timber_dark', glass_m='window_warm',
        sill_m='timber_dark', lintel_m='timber_dark', recess=0.24,
        mullions=2, transoms=2, sill_proj=0.18, lintel_h=0.10, lintel_proj=0.10,
    )

    # Right bay (u = 5.88 .. 8.05): Pub window (left) + recessed saloon entrance (right)
    mesh.box_local('timber_dark', ox, oy, dx, dy, nx, ny, 5.92, 6.92, 0.0, 0.14, z_sf_lo, z_sf_lo + 0.82)
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, 6.00, 6.84, 0.12, 0.16, z_sf_lo + 0.12, z_sf_lo + 0.70)
    mesh.recessed_window(
        ox, oy, dx, dy, nx, ny, 5.94, 6.90, z_sf_lo + 0.85, z_sf_hi - 0.16,
        reveal_m='timber_dark', frame_m='timber_dark', glass_m='window_warm',
        sill_m='timber_dark', lintel_m='timber_dark', recess=0.22,
        mullions=1, transoms=2, sill_proj=0.16, lintel_h=0.10, lintel_proj=0.10,
    )
    # Recessed saloon door
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, 7.00, 7.98, -0.45, 0.06, z_base, z_sf_hi - 0.08)
    mesh.box_local('timber_dark', ox, oy, dx, dy, nx, ny, 7.08, 7.90, -0.42, -0.34, z_plinth_top - 0.55, z_sf_hi - 0.65)
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, 7.12, 7.86, -0.35, -0.32, z_plinth_top - 0.52, z_plinth_top - 0.30)
    mesh.box_local('window_warm', ox, oy, dx, dy, nx, ny, 7.18, 7.80, -0.36, -0.31, z_sf_lo + 1.05, z_sf_hi - 0.78)
    mesh.box_local('window_warm', ox, oy, dx, dy, nx, ny, 7.08, 7.90, -0.36, -0.30, z_sf_hi - 0.58, z_sf_hi - 0.16)
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, 7.04, 7.94, -0.38, -0.26, z_sf_hi - 0.65, z_sf_hi - 0.58)

    # 3. Bold pub fascia signboard ("LYCEUM TAVERN") & projecting cornice hood (z = 17.25 .. 18.15)
    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, -0.02, L + 0.02, 0.0, 0.24, z_sf_hi, z_sf_hi + 0.62)
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, 0.35, L - 0.35, 0.22, 0.27, z_sf_hi + 0.06, z_sf_hi + 0.11)
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, 0.35, L - 0.35, 0.22, 0.27, z_sf_hi + 0.52, z_sf_hi + 0.57)
    # Stylized gilded fascia lettering blocks ("LYCEUM TAVERN")
    for idx in range(13):
        lu = 1.65 + idx * 0.41
        if idx == 6:
            continue
        mesh.box_local('gold', ox, oy, dx, dy, nx, ny, lu, lu + 0.24, 0.23, 0.28, z_sf_hi + 0.18, z_sf_hi + 0.45)

    # Projecting pub shopfront cornice hood
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_sf_hi + 0.62, m='timber_dark', height=0.28, proj=0.40, steps=3, dentils=False)

    # Victorian hanging lantern signs (two white lanterns on scrolled black ironwork)
    _add_hanging_lantern(mesh, ox, oy, dx, dy, nx, ny, 1.55, z_sf_hi + 0.42)
    _add_hanging_lantern(mesh, ox, oy, dx, dy, nx, ny, L - 1.55, z_sf_hi + 0.42)

    # Seasonal hanging flower baskets along the pub frontage
    for fb_u in (2.85, 4.25, 5.65):
        _add_flower_basket(mesh, ox, oy, dx, dy, nx, ny, fb_u, z_sf_hi - 0.12)

    # 4. Upper-floor cream stucco wall & classical articulation (z = 18.15 .. 26.95)
    # Flush cream render facade plane covering upper storeys
    mesh.box_local('render_cream', ox, oy, dx, dy, nx, ny, 0.0, L, -0.08, 0.02, z_gf_top, z_eave)

    # Flanking banded/rusticated stone corner piers (u = 0.0 .. 0.58 and L-0.58 .. L)
    for pu0, pu1 in ((0.0, 0.58), (L - 0.58, L)):
        mesh.box_local('stone', ox, oy, dx, dy, nx, ny, pu0, pu1, 0.0, 0.12, z_gf_top, z_eave - 0.48)
        # Rustication courses
        zc = z_gf_top + 0.35
        while zc < z_eave - 0.65:
            mesh.box_local('trim', ox, oy, dx, dy, nx, ny, pu0 + 0.02, pu1 - 0.02, 0.10, 0.17, zc, zc + 0.32)
            zc += 0.54

    # Slender intermediate pilasters framing the 3 bays
    for ip_u in (2.85, 5.65):
        mesh.pilaster(ox, oy, dx, dy, nx, ny, ip_u, z_gf_top + 0.05, z_eave - 0.48, width=0.42, proj=0.11, m='trim', base_h=0.35, cap_h=0.32)

    bay_centers = [1.72, 4.25, 6.78]

    # 1st Floor (Piano Nobile): z_gf_top (18.15) .. z_f1_top (21.15)
    for i, uc in enumerate(bay_centers):
        hw = 0.78 if i == 1 else 0.72
        ped = 'triangular' if i == 1 else 'cornice'
        gm = 'window_warm' if i != 0 else 'pane'
        mesh.recessed_window(
            ox, oy, dx, dy, nx, ny, uc - hw, uc + hw, z_gf_top + 0.38, z_f1_top - 0.48,
            reveal_m='trim', frame_m='ivory', glass_m=gm,
            sill_m='stone', lintel_m='trim', recess=0.24,
            mullions=1, transoms=2, sill_proj=0.16, lintel_h=0.22, lintel_proj=0.10,
            keystone=(i != 1), pediment=ped, balcony=True, iron_m='iron',
        )

    # Signature hanging wooden barrel clock mounted on the right-center pier between 1st & 2nd floor
    _add_barrel_clock(mesh, ox, oy, dx, dy, nx, ny, 5.65, z_f1_top + 0.08)

    # 1st-to-2nd floor string course
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_f1_top, m='trim', height=0.22, proj=0.22, steps=2, dentils=False)

    # 2nd Floor: z_f1_top + 0.22 (21.37) .. z_f2_top (24.05)
    for i, uc in enumerate(bay_centers):
        hw = 0.72 if i == 1 else 0.68
        gm = 'pane' if i != 2 else 'window_warm'
        mesh.recessed_window(
            ox, oy, dx, dy, nx, ny, uc - hw, uc + hw, z_f1_top + 0.56, z_f2_top - 0.42,
            reveal_m='trim', frame_m='ivory', glass_m=gm,
            sill_m='stone', lintel_m='trim', recess=0.22,
            mullions=1, transoms=1, sill_proj=0.14, lintel_h=0.20, lintel_proj=0.09,
            keystone=True, pediment='cornice', balcony=False,
        )

    # 2nd-to-3rd floor sill/string course
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_f2_top, m='trim', height=0.18, proj=0.18, steps=2, dentils=False)

    # 3rd Floor: z_f2_top + 0.18 (24.23) .. z_f3_top (26.47)
    for i, uc in enumerate(bay_centers):
        hw = 0.68 if i == 1 else 0.64
        mesh.recessed_window(
            ox, oy, dx, dy, nx, ny, uc - hw, uc + hw, z_f2_top + 0.44, z_f3_top - 0.36,
            reveal_m='trim', frame_m='ivory', glass_m='pane',
            sill_m='stone', lintel_m='trim', recess=0.20,
            mullions=1, transoms=1, sill_proj=0.13, lintel_h=0.18, lintel_proj=0.08,
            keystone=True, pediment=None, balcony=False,
        )

    # 5. Bold stepped dentil main cornice (z = 26.47 .. 26.95)
    mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_f3_top, m='trim', height=z_eave - z_f3_top, proj=0.42, steps=3, dentils=True)

    # 6. Classical parapet wall + central Edwardian pedimented attic crest (z = 26.95 .. 28.45)
    z_par_top = z_eave + 0.72
    mesh.box_local('render_cream', ox, oy, dx, dy, nx, ny, 0.0, L, -0.30, 0.08, z_eave, z_par_top)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, -0.04, L + 0.04, -0.34, 0.16, z_par_top, z_par_top + 0.14)
    # Recessed balustrade panels on flanking parapet sections
    for pu0, pu1 in ((0.75, 2.55), (5.95, 7.75)):
        mesh.box_local('stone', ox, oy, dx, dy, nx, ny, pu0, pu1, 0.04, 0.12, z_eave + 0.12, z_par_top - 0.08)
        for bi in range(6):
            bu = pu0 + 0.15 + bi * (pu1 - pu0 - 0.30) / 5.0
            mesh.box_local('trim', ox, oy, dx, dy, nx, ny, bu - 0.05, bu + 0.05, 0.06, 0.15, z_eave + 0.14, z_par_top - 0.10)

    # Corner stone pedestals & ball finials
    for fu in (0.28, L - 0.28):
        mesh.box_local('stone', ox, oy, dx, dy, nx, ny, fu - 0.26, fu + 0.26, -0.26, 0.16, z_eave, z_par_top + 0.32)
        fx = ox + fu * dx - 0.05 * nx
        fy = oy + fu * dy - 0.05 * ny
        mesh.cylinder('trim', fx, fy, z_par_top + 0.32, 0.14, 0.10, 0.28, n=8)

    # Central raised Edwardian attic tablet & stepped pediment (u = 2.65 .. 5.85)
    mesh.box_local('render_cream', ox, oy, dx, dy, nx, ny, 2.65, 5.85, -0.28, 0.12, z_par_top, z_par_top + 0.52)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, 2.58, 5.92, -0.30, 0.18, z_par_top + 0.52, z_par_top + 0.64)
    # Stepped triangular pediment apex
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, 3.10, 5.40, -0.26, 0.16, z_par_top + 0.64, z_par_top + 0.86)
    mesh.box_local('trim', ox, oy, dx, dy, nx, ny, 3.65, 4.85, -0.24, 0.16, z_par_top + 0.86, z_par_top + 1.04)
    # Decorative gilded date/crest plaque on attic tablet
    mesh.box_local('gold', ox, oy, dx, dy, nx, ny, 3.70, 4.80, 0.11, 0.16, z_par_top + 0.12, z_par_top + 0.42)


def _build_rear_courtyard_facade(
    mesh: ArchMesh,
    edge: dict,
    edge_idx: int,
    z_base: float,
    z_gf_top: float,
    z_f1_top: float,
    z_f2_top: float,
    z_f3_top: float,
    z_eave: float,
) -> None:
    """Build authentic London stock-brick rear/courtyard elevation (Edges 3, 4, 5)."""
    ox, oy = edge['p0']
    dx, dy = edge['dir']
    nx, ny = edge['normal']
    L = edge['length']

    # Dark brick plinth grounded at z_base
    z_plinth = max(edge['z_ground_0'], edge['z_ground_1']) + 0.35
    mesh.box_local('brick_dark', ox, oy, dx, dy, nx, ny, 0.0, L, -0.05, 0.06, z_base, z_plinth)

    # Determine window bay centers for this rear edge
    if L >= 4.8:
        bays = [L * 0.30, L * 0.70]
        hw = 0.58
    else:
        bays = [L * 0.50]
        hw = 0.56

    # Ground floor rear courtyard pub windows / door
    if edge_idx == 4:
        # Rear pub courtyard doorway + glazed conservatory lean-to canopy
        mesh.recessed_window(
            ox, oy, dx, dy, nx, ny, 0.90, 2.30, z_plinth + 0.15, z_gf_top - 0.65,
            reveal_m='brick_dark', frame_m='timber_dark', glass_m='window_warm',
            sill_m='stone', lintel_m='brick_red', recess=0.18,
            mullions=1, transoms=2, sill_proj=0.08, lintel_h=0.22, lintel_proj=0.04,
        )
        mesh.recessed_window(
            ox, oy, dx, dy, nx, ny, 3.15, 4.65, z_plinth + 0.55, z_gf_top - 0.65,
            reveal_m='brick_dark', frame_m='timber_dark', glass_m='window_warm',
            sill_m='stone', lintel_m='brick_red', recess=0.18,
            mullions=1, transoms=1, sill_proj=0.10, lintel_h=0.22, lintel_proj=0.04,
        )
        # Small glazed courtyard canopy over doorway
        mesh.box_local('iron', ox, oy, dx, dy, nx, ny, 0.75, 2.45, 0.0, 0.95, z_gf_top - 0.55, z_gf_top - 0.45)
        mesh.box_local('glass_clear', ox, oy, dx, dy, nx, ny, 0.82, 2.38, 0.04, 0.90, z_gf_top - 0.46, z_gf_top - 0.41)
    else:
        for uc in bays:
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny, uc - hw, uc + hw, z_plinth + 0.65, z_gf_top - 0.65,
                reveal_m='brick_dark', frame_m='ivory', glass_m='pane',
                sill_m='stone', lintel_m='brick_red', recess=0.16,
                mullions=1, transoms=1, sill_proj=0.10, lintel_h=0.20, lintel_proj=0.04,
            )

    # Upper floors (1st, 2nd, 3rd): London stock brick with red-brick flat arches & stone sills
    floors = [
        (z_gf_top + 0.45, z_f1_top - 0.45, 1, 2),
        (z_f1_top + 0.50, z_f2_top - 0.42, 1, 1),
        (z_f2_top + 0.42, z_f3_top - 0.38, 1, 1),
    ]
    for f_idx, (wz0, wz1, mul, trn) in enumerate(floors):
        for b_idx, uc in enumerate(bays):
            gm = 'window_warm' if (f_idx == 0 and b_idx == 0) else 'pane'
            mesh.recessed_window(
                ox, oy, dx, dy, nx, ny, uc - hw, uc + hw, wz0, wz1,
                reveal_m='stock', frame_m='ivory', glass_m=gm,
                sill_m='stone', lintel_m='brick_red', recess=0.18,
                mullions=mul, transoms=trn, sill_proj=0.11, lintel_h=0.22, lintel_proj=0.04,
            )

    # Subtle stone string courses & simple stone coping at eave
    mesh.box_local('stone', ox, oy, dx, dy, nx, ny, 0.0, L, -0.02, 0.09, z_gf_top - 0.08, z_gf_top + 0.10)
    mesh.box_local('stone', ox, oy, dx, dy, nx, ny, 0.0, L, -0.02, 0.14, z_eave - 0.18, z_eave + 0.04)

    # Cast-iron rainwater downpipe with hopper head near inner courtyard corner on Edge 4
    if edge_idx == 4:
        dp_u = L - 0.28
        px = ox + dp_u * dx + 0.09 * nx
        py = oy + dp_u * dy + 0.09 * ny
        mesh.cylinder('iron', px, py, z_base + 0.4, 0.055, 0.055, z_eave - z_base - 0.5, n=8)
        mesh.box_local('iron', ox, oy, dx, dy, nx, ny, dp_u - 0.14, dp_u + 0.14, 0.0, 0.22, z_eave - 0.55, z_eave - 0.22)


def build_refined(spec: dict) -> list:
    mesh = ArchMesh(spec['label'])
    poly_spec = spec['polygons'][0]
    ext_pts = poly_spec['exterior']
    poly = sh.orient_polygons(sg.Polygon(ext_pts))
    edges = poly_spec['edges']

    # Vertical datum anchored to ground & LiDAR (lidar_p50=26.98, p75=27.51, p95=31.76)
    z_base = spec['z_ground_min'] - 0.60  # 12.03m
    z_gf_top = 18.15
    z_f1_top = 21.15
    z_f2_top = 24.05
    z_f3_top = 26.47
    z_eave = 26.95
    z_roof_top = 28.85

    # 1. Core massing shell: extrude stock brick walls for entire footprint from z_base to z_eave.
    # Party walls (Edges 0 & 2) remain clean flush stock brick; Strand facade (Edge 1) gets
    # cream render & timber pub frontage layered cleanly onto it.
    mesh.extrude_polygon_walls('stock', poly, z_base, z_eave)

    # 2. Articulate each non-party-wall edge
    for idx, edge in enumerate(edges):
        if edge['is_party_wall']:
            continue
        if edge['street_dist'] < 3.0 and edge['length'] > 6.0:
            # Main Strand frontage (Edge 1)
            _build_strand_facade(
                mesh, edge, z_base, z_gf_top, z_f1_top, z_f2_top, z_f3_top, z_eave
            )
        else:
            # Rear courtyard / lightwell facades (Edges 3, 4, 5)
            _build_rear_courtyard_facade(
                mesh, edge, idx, z_base, z_gf_top, z_f1_top, z_f2_top, z_f3_top, z_eave
            )

    # 3. Slate mansard roof + flat lead deck + stone parapet coping
    inner_roof = mesh.mansard_roof(
        poly, z_eave, z_roof_top, inset=1.25,
        slope_m='slate_dark', cap_m='lead', parapet_m='stone', parapet_h=0.52,
    )

    # 4. Mansard dormer windows on Strand front (Edge 1) and Rear wing (Edge 3)
    strand_edge = edges[1]
    sox, soy = strand_edge['p0']
    sdx, sdy = strand_edge['dir']
    snx, sny = strand_edge['normal']
    # Place two dormers inset 0.65m into the mansard slope, flanking the central attic pediment
    for du in (1.72, 6.78):
        dox = sox - 0.62 * snx
        doy = soy - 0.62 * sny
        mesh.dormer_window(
            dox, doy, sdx, sdy, snx, sny, du, z_eave + 0.12,
            width=1.32, height=1.52, depth=1.15,
            cheek_m='lead', frame_m='ivory', glass_m='pane', roof_m='lead',
        )

    rear_edge = edges[3]
    rox, roy = rear_edge['p0']
    rdx, rdy = rear_edge['dir']
    rnx, rny = rear_edge['normal']
    mesh.dormer_window(
        rox - 0.62 * rnx, roy - 0.62 * rny, rdx, rdy, rnx, rny,
        rear_edge['length'] * 0.50, z_eave + 0.12,
        width=1.35, height=1.45, depth=1.10,
        cheek_m='lead', frame_m='ivory', glass_m='pane', roof_m='lead',
    )

    # 5. Roofscape details: glazed roof lantern, pub kitchen extract unit, and twin chimney stacks
    strand_ang = atan2(sdy, sdx)
    # Front-center roof lantern on flat lead deck
    # Compute point ~5.2m back from Strand midpoint
    mid_sx = sox + 4.25 * sdx - 5.20 * snx
    mid_sy = soy + 4.25 * sdy - 5.20 * sny
    mesh.block('lead', mid_sx, mid_sy, z_roof_top, 3.20, 2.10, 0.34, strand_ang)
    mesh.block('skylight', mid_sx, mid_sy, z_roof_top + 0.34, 2.95, 1.85, 0.42, strand_ang, top='skylight')
    mesh.block('iron', mid_sx, mid_sy, z_roof_top + 0.76, 3.05, 0.12, 0.08, strand_ang)
    for lu in (-0.95, 0.0, 0.95):
        lx = mid_sx + lu * cos(strand_ang)
        ly = mid_sy + lu * sin(strand_ang)
        mesh.block('iron', lx, ly, z_roof_top + 0.34, 0.07, 1.92, 0.45, strand_ang)

    # Rear rooftop pub extract housing & flue (tucked on rear wing flat deck)
    ex_x = rox + 2.55 * rdx - 2.40 * rnx
    ex_y = roy + 2.55 * rdy - 2.40 * rny
    mesh.block('zinc', ex_x, ex_y, z_roof_top, 1.65, 1.25, 0.95, strand_ang, top='lead')
    mesh.cylinder('steel', ex_x + 0.55 * cos(strand_ang), ex_y + 0.55 * sin(strand_ang), z_roof_top + 0.95, 0.20, 0.18, 0.75, n=10)

    # Twin brick chimney stacks along west and east party walls (matching lidar_p95 ~ 31.76m)
    west_edge = edges[0]
    wox, woy = west_edge['p0']
    wdx, wdy = west_edge['dir']
    wnx, wny = west_edge['normal']
    west_ang = atan2(wdy, wdx)
    # West chimney stack (inset 0.65m inside west party wall, near mid-depth)
    wc_x = wox + 5.80 * wdx - 0.65 * wnx
    wc_y = woy + 5.80 * wdy - 0.65 * wny
    mesh.chimney_stack(
        wc_x, wc_y, z_eave - 0.10,
        l=2.10, w=0.82, h=3.20, ang=west_ang,
        body_m='stock', cap_m='stone', pot_m='terracotta', n_pots=4,
    )

    east_edge = edges[2]
    eox, eoy = east_edge['p0']
    edx, edy = east_edge['dir']
    enx, eny = east_edge['normal']
    east_ang = atan2(edy, edx)
    # East chimney stack (inset 0.65m inside east party wall, ~7.5m back from Strand)
    ec_x = eox + 7.50 * edx - 0.65 * enx
    ec_y = eoy + 7.50 * edy - 0.65 * eny
    mesh.chimney_stack(
        ec_x, ec_y, z_eave - 0.10,
        l=1.90, w=0.82, h=3.05, ang=east_ang,
        body_m='brick_dark', cap_m='stone', pot_m='terracotta', n_pots=3,
    )

    return mesh.to_payload()
