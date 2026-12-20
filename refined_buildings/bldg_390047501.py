"""Refined 3D architectural model for Building #10 (OSM ID: 390047501).

Real building: Temple House & Milford House (SE residential block of 190 Strand),
bounded by Milford Lane (east), Tweezers Alley (south), and the internal landscaped
courtyard of 190 Strand (north-west), Westminster, London WC2R 3DX / 3LD.
Architect: GRID Architects (for St Edward / Berkeley Group, completed 2017).

Architectural character:
- Contemporary Neo-Classical / Beaux-Arts-inspired London residential block
  responding to the Strand Conservation Area.
- Dark granite plinth stepping cleanly with the 3.5m street slope from Tweezers
  Alley (z ~ 5.7m) up Milford Lane (z ~ 8.6-9.2m), with recessed vehicular ramp
  portal on Tweezers Alley and tall stone-colonnaded piano nobile ground storey.
- Layered Portland stone structural grid (projecting vertical pilasters, moulded
  spandrel bands, stepped string courses, and dentilled main crowning cornice)
  shifting to warmer stone/brick infill along the quiet courtyard elevations.
- Deeply recessed floor-to-ceiling bronze-framed glazing with signature laser-cut
  bronze filigree Juliet balconies and inset loggia balustrades.
- Sculptural two-storey dark-slate and bronze-filigree mansard crown veiling
  penthouse terraces, topped by setback rooftop skylights and discreet plant screens.
"""
from __future__ import annotations

from math import atan2, hypot
import shapely as sh

from refined_buildings.common import ArchMesh


def _filigree_balcony(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z0: float,
    proj: float = 0.36,
    height: float = 1.02,
    slab_m: str = 'trim',
    metal_m: str = 'bronze',
) -> None:
    """Signature 190 Strand bronze filigree Juliet/projecting balustrade."""
    w = u1 - u0
    if w < 0.6:
        return
    # Moulded stone balcony slab
    mesh.box_local(slab_m, ox, oy, dx, dy, nx, ny, u0 - 0.08, u1 + 0.08, -0.04, proj, z0 - 0.14, z0 + 0.02)
    # Top and bottom bronze rails
    d_in = proj - 0.07
    d_out = proj - 0.01
    mesh.box_local(metal_m, ox, oy, dx, dy, nx, ny, u0 - 0.04, u1 + 0.04, d_in, d_out, z0 + height - 0.06, z0 + height)
    mesh.box_local(metal_m, ox, oy, dx, dy, nx, ny, u0 - 0.04, u1 + 0.04, d_in, d_out, z0 + 0.04, z0 + 0.09)
    # Mid decorative horizontal filigree bar
    mesh.box_local(metal_m, ox, oy, dx, dy, nx, ny, u0 - 0.02, u1 + 0.02, d_in + 0.01, d_out - 0.01, z0 + height * 0.52, z0 + height * 0.56)
    # Side return rails
    mesh.box_local(metal_m, ox, oy, dx, dy, nx, ny, u0 - 0.04, u0 + 0.02, 0.0, d_out, z0 + height - 0.06, z0 + height)
    mesh.box_local(metal_m, ox, oy, dx, dy, nx, ny, u1 - 0.02, u1 + 0.04, 0.0, d_out, z0 + height - 0.06, z0 + height)
    # Vertical filigree fins (spaced cleanly to keep face count balanced)
    n_bars = max(4, min(7, int(w / 0.42)))
    for k in range(n_bars + 1):
        ub = u0 + w * k / n_bars
        half_t = 0.024 if k in (0, n_bars) else 0.016
        mesh.box_local(metal_m, ox, oy, dx, dy, nx, ny, ub - half_t, ub + half_t, d_in + 0.01, d_out - 0.01, z0 + 0.05, z0 + height - 0.05)


def _strand_window_bay(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    u0: float, u1: float, z0: float, z1: float,
    reveal_m: str = 'stone_warm',
    frame_m: str = 'bronze',
    glass_m: str = 'pane',
    trim_m: str = 'trim',
    recess: float = 0.26,
    with_balcony: bool = False,
    double_mullion: bool = False,
) -> None:
    """Deeply recessed floor-to-ceiling 190 Strand stone-and-bronze window bay."""
    w = u1 - u0
    h = z1 - z0
    if w < 0.7 or h < 1.1:
        return

    # Stone reveal jambs & head
    jt = 0.09
    mesh.box_local(reveal_m, ox, oy, dx, dy, nx, ny, u0, u0 + jt, -recess, 0.03, z0, z1)
    mesh.box_local(reveal_m, ox, oy, dx, dy, nx, ny, u1 - jt, u1, -recess, 0.03, z0, z1)
    mesh.box_local(reveal_m, ox, oy, dx, dy, nx, ny, u0, u1, -recess, 0.03, z1 - jt, z1)
    mesh.box_local(trim_m, ox, oy, dx, dy, nx, ny, u0 - 0.06, u1 + 0.06, -recess * 0.5, 0.12, z0 - 0.11, z0 + 0.02)

    # Recessed glass plane
    gd = -recess + 0.05
    mesh.box_local(glass_m, ox, oy, dx, dy, nx, ny, u0 + jt * 0.85, u1 - jt * 0.85, gd - 0.03, gd, z0 + 0.02, z1 - jt * 0.85)

    # Dark bronze perimeter frame & mullions
    ft = 0.055
    fd0, fd1 = gd, gd + 0.065
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, u0 + jt, u0 + jt + ft, fd0, fd1, z0 + 0.02, z1 - jt)
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, u1 - jt - ft, u1 - jt, fd0, fd1, z0 + 0.02, z1 - jt)
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, u0 + jt, u1 - jt, fd0, fd1, z1 - jt - ft, z1 - jt)

    mullion_count = 2 if (double_mullion and w > 2.2) else 1
    for m_i in range(1, mullion_count + 1):
        um = u0 + w * m_i / (mullion_count + 1)
        mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, um - 0.028, um + 0.028, fd0, fd1, z0 + 0.02, z1 - jt)

    # Upper transom bar (classic Strand proportion ~75% up the opening)
    zt = z0 + h * 0.74
    mesh.box_local(frame_m, ox, oy, dx, dy, nx, ny, u0 + jt, u1 - jt, fd0, fd1, zt - 0.028, zt + 0.028)

    # Projecting stone lintel / architrave
    mesh.box_local(trim_m, ox, oy, dx, dy, nx, ny, u0 - 0.07, u1 + 0.07, -0.02, 0.10, z1, z1 + 0.20)

    if with_balcony:
        _filigree_balcony(mesh, ox, oy, dx, dy, nx, ny, u0 + 0.04, u1 - 0.04, z0, proj=0.34, height=0.98, slab_m=trim_m, metal_m=frame_m)


def _mansard_filigree_dormer(
    mesh: ArchMesh,
    ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
    uc: float, z0: float, width: float, height: float,
    depth_in: float = 1.65,
    proj_out: float = 0.05,
    glass_m: str = 'pane',
) -> None:
    """Penthouse terrace dormer veiled by 190 Strand bronze filigree fins."""
    hw = width * 0.5
    # Lead-clad cheek enclosure projecting through mansard slope
    mesh.box_local('lead', ox, oy, dx, dy, nx, ny, uc - hw, uc + hw, -depth_in, proj_out, z0, z0 + height, top_m='lead')
    # Dark bronze cornice cap over dormer
    mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, uc - hw - 0.09, uc + hw + 0.09, -depth_in - 0.05, proj_out + 0.14, z0 + height, z0 + height + 0.16)
    # Recessed penthouse glazing
    mesh.box_local(glass_m, ox, oy, dx, dy, nx, ny, uc - hw + 0.16, uc + hw - 0.16, proj_out - 0.08, proj_out + 0.02, z0 + 0.12, z0 + height - 0.12)
    # Vertical bronze mullions & filigree terrace balustrade
    mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, uc - 0.028, uc + 0.028, proj_out - 0.02, proj_out + 0.05, z0 + 0.12, z0 + height - 0.12)
    mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, uc - hw + 0.14, uc + hw - 0.14, proj_out + 0.02, proj_out + 0.07, z0 + 0.96, z0 + 1.02)
    # Flanking bronze filigree veil fins
    for side in (-1.0, 1.0):
        uf = uc + side * (hw - 0.08)
        mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, uf - 0.04, uf + 0.04, proj_out - 0.04, proj_out + 0.10, z0, z0 + height)


def build_refined(spec: dict) -> list:
    mesh = ArchMesh(spec['label'])

    poly_data = spec['polygons'][0]
    ext = poly_data['exterior']
    poly = sh.orient_polygons(sh.Polygon(ext))
    edges = poly_data['edges']

    z_g_min = float(spec['z_ground_min'])
    z_base = z_g_min - 0.60  # ~5.09m, grounded solidly below lowest street level

    # Target heights anchored to LiDAR (p75=39.66, p95=40.31, z_current_max=40.87)
    z_lg_top = 9.55          # Top of lower-ground / sloped plinth zone
    z_ug_top = 13.55         # Top of upper-ground piano nobile colonnade (4.0m)
    n_main_floors = 6        # 6 residential floors in the Portland stone body
    fl_h = 3.18              # 6 * 3.18 = 19.08m -> main cornice at z = 32.63m
    z_eave = z_ug_top + n_main_floors * fl_h   # 32.63m
    z_cornice_top = z_eave + 0.72              # 33.35m
    z_mansard_top = 39.25                      # Two-storey filigree mansard crown
    z_crown_top = 40.45                        # Setback penthouse lantern & plant screen

    # 1. Core massing: solid grounded plinth + main stone body (zero floating, clean party walls)
    mesh.extrude_polygon_walls('granite_dark', poly, z_base, z_lg_top)
    mesh.extrude_polygon_walls('stone', poly, z_lg_top, z_eave)

    # Paint party-wall faces cleanly and dress all exposed street/courtyard edges
    for ei, edge in enumerate(edges):
        if edge.get('is_party_wall'):
            continue

        ox, oy = float(edge['p0'][0]), float(edge['p0'][1])
        dx, dy = float(edge['dir'][0]), float(edge['dir'][1])
        nx, ny = float(edge['normal'][0]), float(edge['normal'][1])
        L = float(edge['length'])
        zg0 = float(edge['z_ground_0'])
        zg1 = float(edge['z_ground_1'])
        street_dist = float(edge.get('street_dist', 10.0))

        # Courtyard edges (4, 5) are quieter secondary elevations with warmer stone/stock accents
        is_courtyard = street_dist > 16.0
        is_tweezers = (ei == 1)
        is_milford = (ei == 2)

        pier_m = 'stone_warm' if is_courtyard else 'stone'
        trim_m = 'trim'
        spandrel_m = 'stock' if is_courtyard else 'stone_warm'

        # Corner framing piers extending full height from plinth to cornice
        corner_w = 0.95 if L > 20.0 else 0.75
        mesh.box_local(pier_m, ox, oy, dx, dy, nx, ny, 0.0, corner_w, -0.02, 0.14, z_lg_top, z_eave)
        mesh.box_local(pier_m, ox, oy, dx, dy, nx, ny, L - corner_w, L, -0.02, 0.14, z_lg_top, z_eave)

        # Compute regular classical bay rhythm
        usable = L - 2.0 * corner_w
        if L > 28.0:
            n_bays = 7
        elif L > 14.5:
            n_bays = 3
        else:
            n_bays = 3
        pitch = usable / n_bays
        win_w = min(2.65, pitch * 0.64)

        # 2. Sloped dark granite plinth & lower-ground articulation (z_base .. z_lg_top)
        # Step plinth cap gently along each bay to hug sloped London streets cleanly
        for bi in range(n_bays):
            bu0 = corner_w + bi * pitch
            bu1 = bu0 + pitch
            buc = 0.5 * (bu0 + bu1)
            t = buc / max(L, 1e-4)
            zg_local = zg0 + (zg1 - zg0) * t
            plinth_cap = max(z_g_min + 0.55, min(z_lg_top - 0.15, zg_local + 0.55))

            # Projecting granite plinth course
            mesh.box_local('granite_dark', ox, oy, dx, dy, nx, ny, bu0 - 0.04, bu1 + 0.04, -0.02, 0.16, z_base, plinth_cap)

            # Exposed lower-ground height above local street level
            exposed_h = z_lg_top - plinth_cap
            if exposed_h >= 1.65:
                # Rusticated Portland stone lower-ground wall band
                mesh.box_local('stone_dark', ox, oy, dx, dy, nx, ny, bu0, bu1, -0.02, 0.10, plinth_cap, z_lg_top)

                # Tweezers Alley real vehicular ramp portal in bays 1-2
                if is_tweezers and bi == 1:
                    portal_u0 = bu0 + 0.20
                    portal_u1 = bu1 + pitch * 0.65
                    mesh.box_local('shopfront_dark', ox, oy, dx, dy, nx, ny, portal_u0, portal_u1, -0.35, 0.05, plinth_cap - 0.45, z_lg_top - 0.35)
                    mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, portal_u0 - 0.10, portal_u1 + 0.10, 0.0, 0.18, z_lg_top - 0.45, z_lg_top - 0.15)
                elif is_tweezers and bi == 2:
                    # Covered by the wide Tweezers Alley vehicular ramp portal from bi == 1
                    pass
                else:
                    # Recessed lower-ground residential / lobby / service bay
                    wu0 = buc - win_w * 0.46
                    wu1 = buc + win_w * 0.46
                    _strand_window_bay(
                        mesh, ox, oy, dx, dy, nx, ny,
                        wu0, wu1, plinth_cap + 0.18, z_lg_top - 0.30,
                        reveal_m='stone_dark', frame_m='bronze', glass_m='shopfront_dark' if is_tweezers else 'pane',
                        trim_m='trim', recess=0.28, with_balcony=False, double_mullion=False,
                    )
            else:
                # Uphill segment (e.g. north Milford Lane & courtyard): clean rusticated stone base
                mesh.box_local('stone_dark', ox, oy, dx, dy, nx, ny, bu0, bu1, -0.02, 0.12, plinth_cap, z_lg_top)

        # Continuous projecting plinth band at z_lg_top
        mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_lg_top - 0.14, m=trim_m, height=0.28, proj=0.22, steps=2, dentils=False)

        # 3. Upper-Ground Piano Nobile Colonnade (z_lg_top .. z_ug_top)
        for bi in range(n_bays + 1):
            up = corner_w + bi * pitch
            # Classical stone colonnade piers
            mesh.pilaster(ox, oy, dx, dy, nx, ny, up, z_lg_top + 0.14, z_ug_top - 0.15, width=0.68, proj=0.22, m=pier_m, base_h=0.42, cap_h=0.38)

        for bi in range(n_bays):
            buc = corner_w + (bi + 0.5) * pitch
            wu0 = buc - win_w * 0.52
            wu1 = buc + win_w * 0.52
            # Tall lobby / colonnade glazing; main entrance canopy on central Milford Lane bay
            is_lobby = (is_milford and bi == 3) or (ei == 3 and bi == 1)
            glass_m = 'window_warm' if is_lobby else 'glass_clear'
            _strand_window_bay(
                mesh, ox, oy, dx, dy, nx, ny,
                wu0, wu1, z_lg_top + 0.25, z_ug_top - 0.38,
                reveal_m=pier_m, frame_m='bronze', glass_m=glass_m,
                trim_m=trim_m, recess=0.34, with_balcony=False, double_mullion=True,
            )
            if is_lobby:
                # Projecting bronze entrance canopy
                mesh.box_local('bronze', ox, oy, dx, dy, nx, ny, wu0 - 0.28, wu1 + 0.28, -0.04, 1.05, z_ug_top - 0.42, z_ug_top - 0.22)

        # Bold first-floor entablature cornice separating colonnade base from residential body
        mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, z_ug_top - 0.18, m=trim_m, height=0.40, proj=0.32, steps=3, dentils=False)

        # 4. Main Residential Body: 6 Storeys of Layered Stone Grid + Bronze Filigree Balconies
        # Vertical stone pilasters between bays spanning all 6 storeys
        for bi in range(n_bays + 1):
            up = corner_w + bi * pitch
            mesh.pilaster(ox, oy, dx, dy, nx, ny, up, z_ug_top + 0.22, z_eave - 0.05, width=0.52, proj=0.15, m=pier_m, base_h=0.30, cap_h=0.35)

        for fi in range(n_main_floors):
            zf0 = z_ug_top + fi * fl_h
            zf1 = zf0 + fl_h
            win_z0 = zf0 + 0.32
            win_z1 = zf1 - 0.48

            # Horizontal spandrel band between floors
            if fi > 0:
                mesh.box_local(spandrel_m, ox, oy, dx, dy, nx, ny, corner_w, L - corner_w, -0.01, 0.08, zf0 - 0.16, zf0 + 0.20)

            # Mid-height classical string course after 3rd residential floor
            if fi == 3:
                mesh.cornice_band(ox, oy, dx, dy, nx, ny, 0.0, L, zf0 - 0.14, m=trim_m, height=0.30, proj=0.24, steps=2, dentils=False)

            for bi in range(n_bays):
                buc = corner_w + (bi + 0.5) * pitch
                wu0 = buc - win_w * 0.5
                wu1 = buc + win_w * 0.5

                # Alternating warm/cool glass subtly for realistic inhabited London apartments
                g_m = 'window_warm' if ((fi + bi + ei) % 7 == 0) else 'pane'
                # Signature bronze filigree Juliet balconies on primary street elevations & upper floors
                has_balc = (
                    (not is_courtyard and fi in (1, 2, 4, 5) and ((bi + fi) % 2 == 0 or bi in (1, n_bays - 2)))
                    or (is_courtyard and fi in (2, 4) and bi == 1)
                )
                _strand_window_bay(
                    mesh, ox, oy, dx, dy, nx, ny,
                    wu0, wu1, win_z0, win_z1,
                    reveal_m=pier_m, frame_m='bronze', glass_m=g_m,
                    trim_m=trim_m, recess=0.25, with_balcony=has_balc,
                    double_mullion=(win_w > 2.3),
                )

        # 5. Main Crowning Classical Cornice with Dentils (z_eave .. z_cornice_top)
        mesh.cornice_band(
            ox, oy, dx, dy, nx, ny, 0.0, L, z_eave - 0.05,
            m=trim_m, height=0.58, proj=0.44, steps=3,
            dentils=(not is_courtyard and L > 14.0),
        )

    # 6. Sculptural Two-Storey Mansard Roof & Bronze Filigree Penthouse Crown (z_cornice_top .. z_mansard_top)
    inner_roof = mesh.mansard_roof(
        poly,
        z_eave=z_cornice_top,
        z_top=z_mansard_top,
        inset=1.80,
        slope_m='slate_dark',
        cap_m='lead',
        parapet_m='trim',
        parapet_h=0.72,
    )

    # Place penthouse terrace dormers and signature bronze filigree veil screens along exposed mansard slopes
    for ei, edge in enumerate(edges):
        if edge.get('is_party_wall'):
            continue

        ox, oy = float(edge['p0'][0]), float(edge['p0'][1])
        dx, dy = float(edge['dir'][0]), float(edge['dir'][1])
        nx, ny = float(edge['normal'][0]), float(edge['normal'][1])
        L = float(edge['length'])
        is_courtyard = float(edge.get('street_dist', 10.0)) > 16.0

        # Shift dormer origin inward onto the lower mansard slope
        slope_in_1 = 0.72
        ox1 = ox - nx * slope_in_1
        oy1 = oy - ny * slope_in_1

        margin_u = 2.6 if L > 20.0 else 2.2
        usable = L - 2.0 * margin_u
        if usable < 2.0:
            continue

        n_dormers = 5 if L > 28.0 else 2
        dpitch = usable / n_dormers
        dw = min(2.35, dpitch * 0.56)

        # Lower penthouse level dormers (z = 33.9 .. 36.4)
        for di in range(n_dormers):
            uc = margin_u + (di + 0.5) * dpitch
            _mansard_filigree_dormer(
                mesh, ox1, oy1, dx, dy, nx, ny,
                uc=uc, z0=z_cornice_top + 0.55, width=dw, height=2.35,
                depth_in=1.45, proj_out=0.10,
                glass_m='window_warm' if (di + ei) % 3 == 0 else 'pane',
            )

        # Upper penthouse terrace bronze filigree veil band (z = 36.6 .. 38.9)
        if not is_courtyard:
            slope_in_2 = 1.45
            ox2 = ox - nx * slope_in_2
            oy2 = oy - ny * slope_in_2
            u_start = margin_u + 0.3
            u_end = L - margin_u - 0.3
            if u_end > u_start + 2.0:
                # Top & bottom bronze filigree veil rails across the upper mansard
                mesh.box_local('bronze', ox2, oy2, dx, dy, nx, ny, u_start, u_end, -0.10, 0.08, z_mansard_top - 0.30, z_mansard_top - 0.16)
                mesh.box_local('bronze', ox2, oy2, dx, dy, nx, ny, u_start, u_end, -0.10, 0.08, z_cornice_top + 3.25, z_cornice_top + 3.38)
                n_fins = max(5, min(14, int((u_end - u_start) / 1.8)))
                for fi_k in range(n_fins + 1):
                    uf = u_start + (u_end - u_start) * fi_k / n_fins
                    mesh.box_local('bronze', ox2, oy2, dx, dy, nx, ny, uf - 0.035, uf + 0.035, -0.08, 0.07, z_cornice_top + 3.28, z_mansard_top - 0.18)

    # 7. Rooftop Penthouse Lanterns, Glazed Skylights & Screened Plant Enclosure (z_mansard_top .. z_crown_top)
    if inner_roof is not None and not inner_roof.is_empty:
        # Step inward further for rooftop enclosure so it sits cleanly inside the mansard deck
        core_roof = inner_roof.buffer(-2.1, join_style=2)
        if not core_roof.is_empty and core_roof.area > 12.0:
            core_poly = core_roof if core_roof.geom_type == 'Polygon' else max(core_roof.geoms, key=lambda g: g.area)
            mesh.extrude_polygon_walls('lead', core_poly, z_mansard_top - 0.05, z_crown_top - 0.15)
            mesh.cap_polygon('gravel', core_poly, z_crown_top - 0.15)
            # Subtle bronze coping rim around the rooftop plant screen
            rim_in = core_poly.buffer(-0.28, join_style=2)
            if not rim_in.is_empty:
                rim = core_poly.difference(rim_in)
                mesh.extrude_polygon_walls('bronze', rim, z_crown_top - 0.18, z_crown_top)
                mesh.cap_polygon('bronze', rim, z_crown_top)

        # Compute orientation aligned with Milford Lane edge (edge 2)
        e_ref = edges[2]
        ang = atan2(float(e_ref['dir'][1]), float(e_ref['dir'][0]))
        cx, cy = inner_roof.centroid.x, inner_roof.centroid.y

        # Two contemporary glazed roof lanterns on the penthouse deck
        for offset_l in (-5.5, 4.5):
            lx = cx + offset_l * float(e_ref['dir'][0])
            ly = cy + offset_l * float(e_ref['dir'][1])
            if inner_roof.contains(sh.Point(lx, ly)):
                mesh.block('bronze', lx, ly, z_mansard_top, 3.6, 2.2, 0.45, ang=ang)
                mesh.block('skylight', lx, ly, z_mansard_top + 0.45, 3.3, 1.9, 0.35, ang=ang, top='skylight')

        # Discreet rooftop architectural flue / extract housing
        fx = cx - 1.5 * float(e_ref['normal'][0])
        fy = cy - 1.5 * float(e_ref['normal'][1])
        if inner_roof.contains(sh.Point(fx, fy)):
            mesh.block('lead', fx, fy, z_crown_top - 0.15, 2.4, 1.4, 0.45, ang=ang, top='zinc')

    return mesh.to_payload()