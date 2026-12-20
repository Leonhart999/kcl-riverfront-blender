"""Tavistock Street brick residential range (OSM 81071475), Covent Garden.

Part of the c.1900 London County Council rehousing terrace (Stirling and
Siddons Buildings site, Survey of London vol. 36) on the north side of the
eastern extension of Tavistock Street, backing onto the private passage behind
Theatre Royal, Drury Lane.

Geometry follows the exact skewed quadrilateral footprint:
- Edge 0 (West, 9.64 m): flush party wall against 81071477 (Fish Works).
- Edge 1 (South, 37.69 m): primary Tavistock Street facade with tripartite
  row divisions, two arched residential entrances, recessed sash windows,
  layered stone bands/cornice, and a stepped brick-and-iron forecourt wall
  kept strictly within the 3 m overhang envelope.
- Edge 2 (East, 9.41 m): exposed return onto the gated paved footway beside
  sibling apartment block 81071472, with two window bays and gate pier.
- Edge 3 (North, 36.71 m): exposed rear courtyard facade with matching
  stair-core entrances, staggered landing windows, and utility sashes.

Roof eave/ridge elevations (32.60-34.30 m) and chimney/tank stack positions
are grounded in EA 1 m LiDAR (p50=33.70, p75=34.25, p95=35.17). Fenestration,
entrances, dormers, and forecourt railings are inferred from period LCC
mansion-block conventions and OSM boundary lines.
"""
from __future__ import annotations

from math import atan2, cos, hypot, pi, sin
from refined_buildings.common import ArchMesh


def _join(mesh: ArchMesh, material: str, outer: list, inner: list) -> None:
    """Connect two corresponding outward-wound loops without a backing face."""
    n = len(outer)
    for i in range(n):
        mesh.quad(material, outer[i - 1], outer[i], inner[i], inner[i - 1])


def _interp_ground(edge: dict, u: float) -> float:
    """Linearly interpolate ground Z along an edge."""
    L = max(1e-6, float(edge['length']))
    t = max(0.0, min(1.0, u / L))
    return float(edge['z_ground_0']) * (1.0 - t) + float(edge['z_ground_1']) * t


class _Wall:
    """Facade-local builder where +u runs p0->p1, +d is outward normal, +z up."""

    def __init__(self, mesh: ArchMesh, edge: dict):
        self.mesh = mesh
        self.edge = edge
        self.L = float(edge['length'])
        p0 = edge['p0']
        d = edge['dir']
        n = edge['normal']
        self.ox, self.oy = float(p0[0]), float(p0[1])
        self.dx, self.dy = float(d[0]), float(d[1])
        self.nx, self.ny = float(n[0]), float(n[1])
        self.frame = (self.ox, self.oy, self.dx, self.dy, self.nx, self.ny)

    def p(self, u: float, d: float, z: float) -> tuple[float, float, float]:
        return (
            self.ox + u * self.dx + d * self.nx,
            self.oy + u * self.dy + d * self.ny,
            z,
        )

    def box(
        self,
        m: str,
        u0: float,
        u1: float,
        d0: float,
        d1: float,
        z0: float,
        z1: float,
        **kw,
    ) -> None:
        self.mesh.box_local(m, *self.frame, u0, u1, d0, d1, z0, z1, **kw)

    def rect(self, u0: float, u1: float, z0: float, z1: float, d: float = 0.0) -> list:
        return [
            self.p(u0, d, z0),
            self.p(u1, d, z0),
            self.p(u1, d, z1),
            self.p(u0, d, z1),
        ]

    def panel(self, m: str, u0: float, u1: float, z0: float, z1: float, d: float = 0.0) -> None:
        if u1 > u0 + 1e-4 and z1 > z0 + 1e-4:
            self.mesh.face(m, self.rect(u0, u1, z0, z1, d))

    def wall(
        self,
        m: str,
        u0: float,
        u1: float,
        z0: float,
        z1: float,
        holes: list[tuple[float, float, float, float]],
        d: float = 0.0,
    ) -> None:
        """Emit pierced masonry panels via exact 2D vertical-strip subtraction."""
        active = []
        us = {u0, u1}
        for a, b, s, h in holes:
            aa = max(u0, a)
            bb = min(u1, b)
            ss = max(z0, s)
            hh = min(z1, h)
            if bb > aa + 1e-4 and hh > ss + 1e-4:
                active.append((aa, bb, ss, hh))
                us.add(aa)
                us.add(bb)
        u_sorted = sorted(us)
        for ua, ub in zip(u_sorted, u_sorted[1:]):
            if ub <= ua + 1e-4:
                continue
            um = 0.5 * (ua + ub)
            # Collect and merge z-intervals of holes covering this u-strip
            z_cuts = sorted((s, h) for a, b, s, h in active if a <= um <= b)
            z_cur = z0
            for s, h in z_cuts:
                if s > z_cur + 1e-4:
                    self.panel(m, ua, ub, z_cur, s, d)
                z_cur = max(z_cur, h)
            if z1 > z_cur + 1e-4:
                self.panel(m, ua, ub, z_cur, z1, d)

    def sash(
        self,
        u0: float,
        u1: float,
        z0: float,
        z1: float,
        glass: str,
        street: bool = True,
        keystone: bool = False,
        guard: bool = False,
        arch_head: bool = False,
        stair: bool = False,
    ) -> None:
        """True 3D recessed Edwardian sash window (never occluded by wall plane)."""
        w = u1 - u0
        h = z1 - z0
        if w < 0.35 or h < 0.45:
            return
        recess = 0.16 if street else 0.14
        edge = self.rect(u0, u1, z0, z1, 0.0)
        steps = (
            ('brick_dark', 0.0, recess),
            ('ivory', 0.055, recess),
            ('trim', 0.075, recess + 0.045),
        )
        for mat, inset, depth in steps:
            inner = self.rect(u0 + inset, u1 - inset, z0 + inset, z1 - inset, -depth)
            _join(self.mesh, mat, edge, inner)
            edge = inner

        gd = -(recess + 0.045)
        self.box(glass, u0 + 0.075, u1 - 0.075, gd - 0.025, gd, z0 + 0.075, z1 - 0.075)

        # Meeting rail & glazing bars
        mid = 0.5 * (z0 + z1)
        self.box('ivory', u0 + 0.055, u1 - 0.055, gd - 0.008, gd + 0.062, mid - 0.028, mid + 0.028)
        v_fracs = (0.5,) if w < 1.35 else (1.0 / 3.0, 2.0 / 3.0)
        for frac in v_fracs:
            um = u0 + w * frac
            self.box('ivory', um - 0.015, um + 0.015, gd - 0.006, gd + 0.032, z0 + 0.065, z1 - 0.065)
        if street or stair:
            for zbar in (0.5 * (z0 + mid), 0.5 * (mid + z1)):
                self.box('ivory', u0 + 0.065, u1 - 0.065, gd - 0.005, gd + 0.025, zbar - 0.013, zbar + 0.013)

        # Projecting stone sill
        sill_proj = 0.135 if street else 0.095
        sill_mat = 'stone_warm' if street else 'trim'
        self.box(sill_mat, u0 - 0.075, u1 + 0.075, -0.02, sill_proj, z0 - 0.115, z0 + 0.006)

        # Rubbed brick flat/cambered arch head
        head_h = 0.22 if street else 0.17
        head_d = 0.035 if street else 0.022
        if arch_head:
            # Slightly raised stone-and-brick flat lintel with key
            self.box('brick_red', u0 - 0.10, u1 + 0.10, 0.0, head_d, z1, z1 + head_h)
            uc = 0.5 * (u0 + u1)
            self.box('stone_warm', uc - 0.105, uc + 0.105, 0.01, head_d + 0.045, z1 - 0.015, z1 + head_h + 0.075)
        else:
            splay = 0.11 if street else 0.08
            pts_f = [
                self.p(u0, head_d, z1),
                self.p(u1, head_d, z1),
                self.p(u1 + splay, head_d, z1 + head_h),
                self.p(u0 - splay, head_d, z1 + head_h),
            ]
            pts_b = [
                self.p(u0, 0.0, z1),
                self.p(u1, 0.0, z1),
                self.p(u1 + splay, 0.0, z1 + head_h),
                self.p(u0 - splay, 0.0, z1 + head_h),
            ]
            self.mesh.face('brick_red' if street else 'brick', pts_f)
            _join(self.mesh, 'brick_dark', pts_b, pts_f)
            if keystone:
                uc = 0.5 * (u0 + u1)
                self.box('stone_warm', uc - 0.09, uc + 0.09, 0.01, head_d + 0.04, z1 - 0.01, z1 + head_h + 0.055)

        # Optional Juliet iron window guard or stair safety bars
        if guard:
            self.box('iron', u0 - 0.04, u1 + 0.04, 0.05, 0.11, z0 + 0.52, z0 + 0.56)
            self.box('iron', u0 - 0.04, u1 + 0.04, 0.05, 0.11, z0 + 0.06, z0 + 0.09)
            nb = max(4, int(w / 0.18))
            for k in range(nb + 1):
                ub = u0 + w * k / nb
                self.box('iron', ub - 0.012, ub + 0.012, 0.06, 0.10, z0 + 0.07, z0 + 0.54)

    def entrance_portal(
        self,
        uc: float,
        z_thresh: float,
        z_head: float,
        width: float = 1.56,
        street: bool = True,
    ) -> tuple[float, float, float, float]:
        """Build a recessed LCC arched/stone-dressed residential doorway.

        Returns the rectangular wall-opening bounds (u0, u1, z0, z1) so the
        pierced wall builder leaves a clean opening with zero occlusion.
        """
        hw = 0.5 * width
        u0, u1 = uc - hw, uc + hw
        recess = 0.42 if street else 0.30
        z_door_top = z_head - 0.62
        z_base_step = z_thresh - 0.42

        # Stone threshold & steps
        self.box('stone_dark', u0 - 0.18, u1 + 0.18, -recess, 0.36 if street else 0.24, z_base_step, z_thresh)
        if street:
            self.box('stone_warm', u0 - 0.14, u1 + 0.14, 0.18, 0.46, z_base_step, z_thresh - 0.16)

        # Recessed reveal lining (jambs + soffit)
        self.box('stone_warm' if street else 'trim', u0, u0 + 0.09, -recess, 0.02, z_thresh, z_head)
        self.box('stone_warm' if street else 'trim', u1 - 0.09, u1, -recess, 0.02, z_thresh, z_head)
        self.box('stone_warm' if street else 'trim', u0, u1, -recess, 0.02, z_head - 0.09, z_head)

        # Recessed panelled timber double door
        dd = -recess + 0.06
        self.box('timber_dark', u0 + 0.08, u1 - 0.08, dd - 0.06, dd, z_thresh, z_door_top)
        # Centre meeting stile & bronze kickplate
        self.box('bronze', uc - 0.022, uc + 0.022, dd, dd + 0.032, z_thresh + 0.02, z_door_top - 0.04)
        self.box('bronze', u0 + 0.10, u1 - 0.10, dd, dd + 0.024, z_thresh + 0.01, z_thresh + 0.16)
        for sign in (-1.0, 1.0):
            lc = uc + sign * (hw * 0.48)
            pw = hw * 0.32
            for lo, hi in ((0.26, 0.88), (1.02, z_door_top - z_thresh - 0.16)):
                if hi > lo + 0.15:
                    self.box('bronze', lc - pw, lc + pw, dd, dd + 0.025, z_thresh + lo, z_thresh + hi)
            self.box('gold', uc + sign * 0.09 - 0.018, uc + sign * 0.09 + 0.018, dd + 0.01, dd + 0.07, z_thresh + 0.94, z_thresh + 1.16)

        # Transom bar & glazed fanlight
        self.box('ivory', u0 + 0.08, u1 - 0.08, dd - 0.01, dd + 0.06, z_door_top - 0.04, z_door_top + 0.05)
        self.box('window_warm' if street else 'pane', u0 + 0.09, u1 - 0.09, dd - 0.04, dd, z_door_top + 0.05, z_head - 0.09)
        for frac in (1.0 / 3.0, 2.0 / 3.0):
            um = u0 + width * frac
            self.box('ivory', um - 0.016, um + 0.016, dd - 0.01, dd + 0.028, z_door_top + 0.05, z_head - 0.09)

        # Exterior stone surround / pilasters / stepped hood
        if street:
            self.box('stone_warm', u0 - 0.22, u0 + 0.02, 0.0, 0.14, z_thresh - 0.15, z_head + 0.10)
            self.box('stone_warm', u1 - 0.02, u1 + 0.22, 0.0, 0.14, z_thresh - 0.15, z_head + 0.10)
            self.box('stone_dark', u0 - 0.25, u0 + 0.04, 0.0, 0.18, z_base_step, z_thresh + 0.28)
            self.box('stone_dark', u1 - 0.04, u1 + 0.25, 0.0, 0.18, z_base_step, z_thresh + 0.28)
            # Stepped hood / cornice & keystone over entrance
            self.box('stone_warm', u0 - 0.26, u1 + 0.26, 0.0, 0.22, z_head + 0.02, z_head + 0.24)
            self.box('trim', u0 - 0.32, u1 + 0.32, 0.0, 0.30, z_head + 0.24, z_head + 0.36)
            self.box('stone', uc - 0.14, uc + 0.14, 0.02, 0.24, z_head - 0.06, z_head + 0.26)
        else:
            self.box('trim', u0 - 0.14, u1 + 0.14, 0.0, 0.12, z_head, z_head + 0.18)

        return (u0, u1, z_thresh, z_head)

    def cornice_profile(
        self,
        u0: float,
        u1: float,
        z0: float,
        m: str = 'stone_warm',
        steps: list[tuple[float, float]] | None = None,
    ) -> None:
        """Stepped horizontal cornice / string course without coplanar overlap."""
        if steps is None:
            steps = [(0.10, 0.10), (0.12, 0.20), (0.14, 0.32)]
        z = z0
        for h, proj in steps:
            self.box(m, u0, u1, 0.002, proj, z, z + h)
            z += h

    def downpipe(self, u: float, z0: float, z1: float) -> None:
        px, py, _ = self.p(u, 0.09, z0)
        self.mesh.cylinder('iron', px, py, z0, 0.048, 0.048, max(0.2, z1 - z0 - 0.24), 8)
        self.mesh.cylinder('iron', px, py, z1 - 0.25, 0.055, 0.14, 0.24, 8)
        n_br = max(3, int((z1 - z0) / 2.8))
        for i in range(n_br):
            zb = z0 + 0.6 + i * (z1 - z0 - 1.2) / max(1, n_br - 1)
            self.box('iron', u - 0.065, u + 0.065, 0.0, 0.145, zb, zb + 0.045)


def _build_forecourt(
    mesh: ArchMesh,
    front: _Wall,
    z_base: float,
    gate_centers: list[float],
) -> None:
    """Build stepped brick-and-iron forecourt boundary wall within 3.0 m of Edge 1.

    OSM fence 670920458 runs along the front of 81071475 from u=0 to u=36.1
    (returning to the facade at u=36.1, leaving the east end clear for the
    gated footway). To stay strictly inside the 3.0 m overhang limit and clear
    of 81071477 at u<=0, the boundary wall starts at u=0.20 (d=2.45) and tapers
    smoothly to u=35.85 (d=1.95), then returns cleanly to the facade.
    """
    u_start, u_end = 0.55, 36.45
    d_start, d_end = 2.40, 1.95

    def d_at(u: float) -> float:
        t = (u - u_start) / (u_end - u_start)
        return d_start * (1.0 - t) + d_end * t

    # Paved forecourt apron following the sloping street datum (+0.16)
    n_seg = 12
    for i in range(n_seg):
        ua = u_start + (u_end - u_start) * i / n_seg
        ub = u_start + (u_end - u_start) * (i + 1) / n_seg
        za = _interp_ground(front.edge, ua) + 0.16
        zb = _interp_ground(front.edge, ub) + 0.16
        da, db = d_at(ua), d_at(ub)
        # Top paving quad (CCW upward)
        p0 = front.p(ua, 0.0, za)
        p1 = front.p(ub, 0.0, zb)
        p2 = front.p(ub, db, zb)
        p3 = front.p(ua, da, za)
        mesh.quad('york', p0, p3, p2, p1)
        # Outer apron skirt down to foundation so forecourt never floats
        mesh.quad(
            'stone_dark',
            front.p(ua, da, z_base),
            front.p(ub, db, z_base),
            front.p(ub, db, zb),
            front.p(ua, da, za),
        )

    # Compute wall spans between gate openings
    gate_hw = 0.96
    spans = []
    cur = u_start
    for gc in sorted(gate_centers):
        if gc - gate_hw > cur + 0.35:
            spans.append((cur, gc - gate_hw))
        cur = gc + gate_hw
    if u_end > cur + 0.35:
        spans.append((cur, u_end))

    wall_t = 0.26
    for sa, sb in spans:
        # Subdivide long spans into ~3.5 m stepped sections to follow street slope
        n_sub = max(1, int(round((sb - sa) / 3.6)))
        for k in range(n_sub):
            ua = sa + (sb - sa) * k / n_sub
            ub = sa + (sb - sa) * (k + 1) / n_sub
            um = 0.5 * (ua + ub)
            gz = _interp_ground(front.edge, um) + 0.16
            # Approximate oriented segment along the tapered line
            pa = front.p(ua, d_at(ua), 0.0)
            pb = front.p(ub, d_at(ub), 0.0)
            seg_len = hypot(pb[0] - pa[0], pb[1] - pa[1])
            if seg_len < 0.2:
                continue
            sdx = (pb[0] - pa[0]) / seg_len
            sdy = (pb[1] - pa[1]) / seg_len
            snx, sny = sdy, -sdx
            # Low plinth + brick dwarf wall + stone coping
            mesh.box_local('stone_dark', pa[0], pa[1], sdx, sdy, snx, sny, 0.0, seg_len, -wall_t, 0.02, z_base, gz + 0.24)
            mesh.box_local('brick_red', pa[0], pa[1], sdx, sdy, snx, sny, 0.0, seg_len, -wall_t + 0.02, 0.0, gz + 0.24, gz + 0.74)
            mesh.box_local('stone_warm', pa[0], pa[1], sdx, sdy, snx, sny, -0.02, seg_len + 0.02, -wall_t - 0.03, 0.04, gz + 0.74, gz + 0.86)
            # Cast-iron top/bottom rails and vertical spear bars
            z_r0, z_r1 = gz + 0.86, gz + 1.66
            mesh.box_local('iron', pa[0], pa[1], sdx, sdy, snx, sny, 0.0, seg_len, -0.15, -0.10, z_r0 + 0.06, z_r0 + 0.10)
            mesh.box_local('iron', pa[0], pa[1], sdx, sdy, snx, sny, 0.0, seg_len, -0.15, -0.10, z_r1 - 0.05, z_r1)
            n_bars = max(3, int(seg_len / 0.22))
            for bi in range(1, n_bars):
                ub_bar = seg_len * bi / n_bars
                mesh.box_local('iron', pa[0], pa[1], sdx, sdy, snx, sny, ub_bar - 0.012, ub_bar + 0.012, -0.14, -0.11, z_r0, z_r1 + 0.07)

    # Gate piers & end piers (brick + stepped stone caps)
    pier_us = [u_start, u_end]
    for gc in gate_centers:
        pier_us.extend([gc - gate_hw, gc + gate_hw])
    for pu in pier_us:
        gz = _interp_ground(front.edge, pu) + 0.16
        pd = d_at(pu)
        front.box('stone_dark', pu - 0.24, pu + 0.24, pd - 0.36, pd + 0.08, z_base, gz + 0.30)
        front.box('brick_red', pu - 0.21, pu + 0.21, pd - 0.33, pd + 0.05, gz + 0.30, gz + 1.62)
        front.box('stone_warm', pu - 0.26, pu + 0.26, pd - 0.38, pd + 0.10, gz + 1.62, gz + 1.78)
        front.box('stone', pu - 0.18, pu + 0.18, pd - 0.30, pd + 0.02, gz + 1.78, gz + 1.90)

    # East return wall back to facade at u_end (leaving east passage clear)
    gz_e = _interp_ground(front.edge, u_end) + 0.16
    front.box('stone_dark', u_end - 0.22, u_end + 0.04, 0.0, d_end - 0.32, z_base, gz_e + 0.26)
    front.box('brick_red', u_end - 0.20, u_end + 0.02, 0.0, d_end - 0.32, gz_e + 0.26, gz_e + 0.74)
    front.box('stone_warm', u_end - 0.23, u_end + 0.05, 0.0, d_end - 0.30, gz_e + 0.74, gz_e + 0.86)
    front.box('iron', u_end - 0.12, u_end - 0.07, 0.04, d_end - 0.34, gz_e + 1.61, gz_e + 1.66)
    for k in range(1, 7):
        dd = (d_end - 0.36) * k / 7.0
        front.box('iron', u_end - 0.11, u_end - 0.08, dd - 0.012, dd + 0.012, gz_e + 0.86, gz_e + 1.72)


def _build_roof(
    mesh: ArchMesh,
    poly_spec: dict,
    front: _Wall,
    z_eave: float,
    z_parapet: float,
    z_ridge: float,
) -> None:
    """Build watertight pitched slate roof, flush west gable, dormers, and LiDAR stacks."""
    # Exact exterior vertices: P0=NW, P1=SW, P2=SE, P3=NE
    ext = poly_spec['exterior']
    P0 = (float(ext[0][0]), float(ext[0][1]))
    P1 = (float(ext[1][0]), float(ext[1][1]))
    P2 = (float(ext[2][0]), float(ext[2][1]))
    P3 = (float(ext[3][0]), float(ext[3][1]))

    def lerp2(a: tuple[float, float], b: tuple[float, float], t: float) -> tuple[float, float]:
        return (a[0] * (1.0 - t) + b[0] * t, a[1] * (1.0 - t) + b[1] * t)

    # Inner parapet ring along exposed edges (Edges 1, 2, 3) and flush west party parapet (Edge 0)
    # Using bilinear inset on the quad guarantees exact watertight corner miters.
    t_par = 0.036  # ~0.34 m wall thickness across ~9.5 m depth
    s_par_e = 0.010  # ~0.37 m at east end
    s_par_w = 0.010  # ~0.37 m inside west party wall

    Q0 = lerp2(lerp2(P0, P3, s_par_w), lerp2(P1, P2, s_par_w), t_par)
    Q1 = lerp2(lerp2(P0, P3, s_par_w), lerp2(P1, P2, s_par_w), 1.0 - t_par)
    Q2 = lerp2(lerp2(P0, P3, 1.0 - s_par_e), lerp2(P1, P2, 1.0 - s_par_e), 1.0 - t_par)
    Q3 = lerp2(lerp2(P0, P3, 1.0 - s_par_e), lerp2(P1, P2, 1.0 - s_par_e), t_par)

    outer_pts = [P0, P1, P2, P3]
    inner_pts = [Q0, Q1, Q2, Q3]
    # Parapet coping top & inner parapet wall down to gutter level (z_eave)
    for i in range(4):
        j = (i + 1) % 4
        # Parapet top coping (CCW upward: Pi -> Pj -> Qj -> Qi)
        mesh.quad(
            'stone_warm',
            (outer_pts[i][0], outer_pts[i][1], z_parapet),
            (outer_pts[j][0], outer_pts[j][1], z_parapet),
            (inner_pts[j][0], inner_pts[j][1], z_parapet),
            (inner_pts[i][0], inner_pts[i][1], z_parapet),
        )
        # Inner face of parapet (facing inward toward roof valley)
        mesh.quad(
            'brick_dark',
            (inner_pts[j][0], inner_pts[j][1], z_eave - 0.05),
            (inner_pts[i][0], inner_pts[i][1], z_eave - 0.05),
            (inner_pts[i][0], inner_pts[i][1], z_parapet),
            (inner_pts[j][0], inner_pts[j][1], z_parapet),
        )

    # Pitched slate roof from inner gutter ring (Q0..Q3) at z_eave to flat lead ridge deck (R0..R3) at z_ridge.
    # West end terminates flush against the west party wall (s_w = s_par_w), east end hips inward (s_e = 0.075).
    t_r0, t_r1 = 0.39, 0.61
    s_rw, s_re = s_par_w, 0.078
    R0 = lerp2(lerp2(P0, P3, s_rw), lerp2(P1, P2, s_rw), t_r0)
    R1 = lerp2(lerp2(P0, P3, s_rw), lerp2(P1, P2, s_rw), t_r1)
    R2 = lerp2(lerp2(P0, P3, 1.0 - s_re), lerp2(P1, P2, 1.0 - s_re), t_r1)
    R3 = lerp2(lerp2(P0, P3, 1.0 - s_re), lerp2(P1, P2, 1.0 - s_re), t_r0)

    # 3 sloped slate faces (South front, East hip, North rear) + West vertical gable
    # South slope: Q1 -> Q2 -> R2 -> R1 (outward CCW)
    mesh.quad(
        'slate',
        (Q1[0], Q1[1], z_eave),
        (Q2[0], Q2[1], z_eave),
        (R2[0], R2[1], z_ridge),
        (R1[0], R1[1], z_ridge),
    )
    # East hip slope: Q2 -> Q3 -> R3 -> R2
    mesh.quad(
        'slate_dark',
        (Q2[0], Q2[1], z_eave),
        (Q3[0], Q3[1], z_eave),
        (R3[0], R3[1], z_ridge),
        (R2[0], R2[1], z_ridge),
    )
    # North slope: Q3 -> Q0 -> R0 -> R3
    mesh.quad(
        'slate',
        (Q3[0], Q3[1], z_eave),
        (Q0[0], Q0[1], z_eave),
        (R0[0], R0[1], z_ridge),
        (R3[0], R3[1], z_ridge),
    )
    # West gable wall (flush inside west party wall): Q0 -> Q1 -> R1 -> R0
    mesh.quad(
        'brick',
        (Q0[0], Q0[1], z_eave),
        (Q1[0], Q1[1], z_eave),
        (R1[0], R1[1], z_ridge),
        (R0[0], R0[1], z_ridge),
    )
    # Flush outer west gable face along P0-P1 up to the ridge line (zero overhang past Edge 0)
    W0 = lerp2(P0, P1, t_r0)
    W1 = lerp2(P0, P1, t_r1)
    mesh.quad(
        'brick',
        (P0[0], P0[1], z_parapet),
        (P1[0], P1[1], z_parapet),
        (W1[0], W1[1], z_ridge + 0.18),
        (W0[0], W0[1], z_ridge + 0.18),
    )
    # West party gable coping (sloped caps & ridge cap)
    mesh.quad(
        'trim',
        (P0[0], P0[1], z_parapet),
        (W0[0], W0[1], z_ridge + 0.18),
        (R0[0], R0[1], z_ridge + 0.18),
        (Q0[0], Q0[1], z_parapet),
    )
    mesh.quad(
        'trim',
        (W0[0], W0[1], z_ridge + 0.18),
        (W1[0], W1[1], z_ridge + 0.18),
        (R1[0], R1[1], z_ridge + 0.18),
        (R0[0], R0[1], z_ridge + 0.18),
    )
    mesh.quad(
        'trim',
        (W1[0], W1[1], z_ridge + 0.18),
        (P1[0], P1[1], z_parapet),
        (Q1[0], Q1[1], z_parapet),
        (R1[0], R1[1], z_ridge + 0.18),
    )

    # Flat lead ridge deck (CCW upward: R0 -> R1 -> R2 -> R3)
    mesh.quad(
        'lead',
        (R0[0], R0[1], z_ridge),
        (R1[0], R1[1], z_ridge),
        (R2[0], R2[1], z_ridge),
        (R3[0], R3[1], z_ridge),
    )

    # Raised lead ridge roll bars along front and rear roof breaks
    ang = atan2(front.dy, front.dx)
    for A, B in ((R1, R2), (R0, R3)):
        mx, my = 0.5 * (A[0] + B[0]), 0.5 * (A[1] + B[1])
        seg_l = hypot(B[0] - A[0], B[1] - A[1])
        mesh.block('lead', mx, my, z_ridge - 0.02, seg_l, 0.16, 0.12, ang)

    # Helper to place roof features in building (u along front, v inward from front)
    def pt_uv(u: float, v: float) -> tuple[float, float]:
        return (
            front.ox + u * front.dx - v * front.nx,
            front.oy + u * front.dy - v * front.ny,
        )

    # Central ridge tank / stair-overrun housing matching LiDAR cluster at u=17.5..19.5, v=4.0..5.5 (Z~35.5)
    tx, ty = pt_uv(18.75, 4.75)
    mesh.block('brick_dark', tx, ty, z_ridge - 0.15, 2.75, 1.95, 1.05, ang, top='lead')
    mesh.block('trim', tx, ty, z_ridge + 0.90, 2.92, 2.12, 0.14, ang)
    mesh.block('lead', tx, ty, z_ridge + 1.04, 2.65, 1.85, 0.16, ang)

    # Chimney stacks grounded in EA 1 m LiDAR elevated returns (Z ~ 35.1-35.8)
    # West party stack kept inset inside Edge 0 (u >= 1.0)
    stacks = [
        # (u, v, length, width, top_z, n_pots)
        (1.65, 5.20, 1.50, 0.78, 35.25, 3),
        (4.15, 2.25, 1.55, 0.75, 35.30, 3),
        (6.75, 7.65, 1.50, 0.75, 35.05, 2),
        (13.45, 2.40, 1.70, 0.80, 35.35, 3),
        (12.60, 7.55, 1.55, 0.76, 35.15, 3),
        (24.30, 2.35, 1.70, 0.80, 35.35, 3),
        (25.35, 7.55, 1.55, 0.76, 35.15, 3),
        (32.85, 2.10, 1.55, 0.75, 35.20, 3),
    ]
    for su, sv, sl, sw, top_z, n_pots in stacks:
        sx, sy = pt_uv(su, sv)
        z_sbase = z_eave + 0.45
        h_body = max(0.8, top_z - 0.65 - z_sbase)
        mesh.chimney_stack(
            sx, sy, z_sbase,
            l=sl, w=sw, h=h_body, ang=ang,
            body_m='brick', cap_m='trim', pot_m='terracotta', n_pots=n_pots,
        )

    # Lead-cheeked residential dormers on front and rear slopes
    front_dormer_us = [3.2, 8.1, 16.3, 21.3, 29.4, 34.1]
    for du in front_dormer_us:
        px, py = pt_uv(du, 1.55)
        mesh.dormer_window(
            px, py, front.dx, front.dy, front.nx, front.ny,
            0.0, z_eave + 0.25, width=1.18, height=1.22, depth=1.55,
            cheek_m='lead', frame_m='ivory', glass_m='pane', roof_m='slate_dark',
        )
    rear_dormer_us = [5.8, 16.5, 21.1, 31.2]
    for du in rear_dormer_us:
        px, py = pt_uv(du, 7.85)
        mesh.dormer_window(
            px, py, -front.dx, -front.dy, -front.nx, -front.ny,
            0.0, z_eave + 0.25, width=1.12, height=1.16, depth=1.50,
            cheek_m='lead', frame_m='ivory', glass_m='smoke', roof_m='slate_dark',
        )


def build_refined(spec: dict) -> list:
    """Build detailed Ring-3/4 mesh for OSM 81071475 (Tavistock Street residential)."""
    mesh = ArchMesh(spec['label'])
    poly_spec = spec['polygons'][0]
    edges = poly_spec['edges']

    z_gmin = float(spec['z_ground_min'])
    z_base = round(z_gmin - 1.55, 3)  # 16.64, safely <= z_ground_min - 1.50

    # Absolute vertical levels (5 storeys matching sibling 81071472 & EA LiDAR)
    # Ground/plinth -> 1st -> 2nd -> 3rd -> 4th -> parapet -> pitched roof
    floors = [
        (18.65, 21.75),  # Ground floor (3.10 m)
        (21.75, 24.50),  # 1st floor (2.75 m)
        (24.50, 27.25),  # 2nd floor (2.75 m)
        (27.25, 30.00),  # 3rd floor (2.75 m)
        (30.00, 32.65),  # 4th floor (2.65 m)
    ]
    z_eave = 32.60
    z_parapet = 33.32
    z_ridge = 34.30

    glass_cycle = ('pane', 'smoke', 'pane', 'window_warm', 'pane', 'glass_clear')

    # Edge indices: 0=West party, 1=South front, 2=East return, 3=North rear
    west = _Wall(mesh, edges[0])
    front = _Wall(mesh, edges[1])
    east = _Wall(mesh, edges[2])
    rear = _Wall(mesh, edges[3])

    # ------------------------------------------------------------------
    # 1. Edge 0: West Party Wall (is_party_wall=True, flush, zero overhang)
    # ------------------------------------------------------------------
    west.panel('brick', 0.0, west.L, z_base, z_parapet, d=0.0)

    # ------------------------------------------------------------------
    # 2. Edge 1: South Front Facade (37.69 m, Tavistock Street)
    # Tripartite 3 + [stair/entrance] + 3 + [stair/entrance] + 3 rhythm
    # ------------------------------------------------------------------
    L1 = front.L  # 37.690 m
    # Two residential stair-core/entrance axes dividing the 37.7 m range
    stair1_u = 12.56
    stair2_u = 25.13
    # 9 residential window bay centers (3 in west wing, 3 in center, 3 in east)
    front_wing_bays = [
        2.15, 5.45, 8.75,     # West section (3 bays)
        15.65, 18.85, 22.05,  # Central section (3 bays)
        28.95, 32.25, 35.40,  # East section (3 bays)
    ]

    front_holes: list[tuple[float, float, float, float]] = []

    # Ground-floor entrances at the two stair-core axes
    for idx_e, eu in enumerate((stair1_u, stair2_u)):
        z_th = _interp_ground(front.edge, eu) + 0.16
        hole = front.entrance_portal(eu, z_th, z_th + 2.72, width=1.60, street=True)
        front_holes.append(hole)

    # Residential windows across all 5 storeys
    for fi, (zf0, zf1) in enumerate(floors):
        fh = zf1 - zf0
        sill = zf0 + (0.62 if fi == 0 else 0.72)
        head = zf1 - (0.48 if fi == 4 else 0.42)
        win_w = 1.42 if fi in (0, 1) else (1.36 if fi in (2, 3) else 1.24)
        for bi, bu in enumerate(front_wing_bays):
            is_center_wing = 3 <= bi <= 5
            hw = 0.5 * win_w
            u0, u1 = bu - hw, bu + hw
            front_holes.append((u0, u1, sill, head))
            gmat = glass_cycle[(fi * 5 + bi * 3) % len(glass_cycle)]
            front.sash(
                u0, u1, sill, head, gmat,
                street=True,
                keystone=(fi == 1 or (is_center_wing and fi == 2)),
                guard=(fi == 1 and is_center_wing),
                arch_head=(fi == 0 or (fi == 1 and is_center_wing)),
            )

        # Staggered stair-core windows above the two entrances (floors 1..4)
        if fi >= 1:
            st_sill = zf0 + 0.28
            st_head = zf1 - 0.58
            for si, su in enumerate((stair1_u, stair2_u)):
                hw = 0.56
                front_holes.append((su - hw, su + hw, st_sill, st_head))
                front.sash(
                    su - hw, su + hw, st_sill, st_head, 'glass_clear',
                    street=True, keystone=(fi == 2), guard=True, stair=True,
                )

    # Pierced masonry bands on front facade:
    # Lower granite/dark-stone plinth (z_base .. 19.20), dark brick ground dado (19.20 .. 21.75),
    # red brick upper storeys (21.75 .. 32.65), and brick parapet (32.65 .. 33.32)
    front.wall('stone_dark', 0.0, L1, z_base, 19.20, front_holes, d=0.0)
    front.wall('brick_dark', 0.0, L1, 19.20, 21.75, front_holes, d=0.0)
    front.wall('brick_red', 0.0, L1, 21.75, 32.65, front_holes, d=0.0)
    front.wall('brick_red', 0.0, L1, 32.65, z_parapet, [], d=0.0)

    # Stepped stone bands & main cornice (kept >=0.02 from west party wall u=0)
    # Ground-to-1st belt course
    front.cornice_profile(0.02, L1 + 0.10, 21.62, m='stone_warm', steps=[(0.12, 0.08), (0.14, 0.14)])
    # 2nd-to-3rd continuous sill/string band
    front.cornice_profile(0.02, L1 + 0.08, 27.14, m='stone_warm', steps=[(0.10, 0.07), (0.11, 0.12)])
    # Main stepped classical cornice at 4th-floor eave
    front.cornice_profile(
        0.02, L1 + 0.24, 32.42, m='stone_warm',
        steps=[(0.10, 0.10), (0.11, 0.18), (0.12, 0.28), (0.10, 0.34)],
    )
    # Parapet coping overhang along Tavistock Street
    front.box('stone_warm', 0.02, L1 + 0.10, -0.02, 0.12, z_parapet, z_parapet + 0.12)

    # Tripartite vertical articulation: shallow brick-and-stone pilaster piers flanking the two stair bays
    for pu in (11.10, 14.02, 23.67, 26.59):
        front.box('brick_dark', pu - 0.22, pu + 0.22, 0.002, 0.075, 21.88, 32.42)
        front.box('stone_warm', pu - 0.26, pu + 0.26, 0.002, 0.11, 32.85, z_parapet + 0.34)
        front.box('stone', pu - 0.30, pu + 0.30, 0.002, 0.14, z_parapet + 0.34, z_parapet + 0.44)

    # Raised stepped central parapet frontispiece over central 3-bay wing
    front.box('brick_red', 14.65, 23.05, -0.34, 0.04, z_parapet, z_parapet + 0.42)
    front.box('stone_warm', 14.55, 23.15, -0.36, 0.12, z_parapet + 0.42, z_parapet + 0.56)
    front.box('brick_red', 16.40, 21.30, -0.34, 0.05, z_parapet + 0.56, z_parapet + 0.88)
    front.box('stone_warm', 16.28, 21.42, -0.36, 0.14, z_parapet + 0.88, z_parapet + 1.02)

    # Rusticated stone corner quoins at the exposed SE corner (u = L1)
    for qi in range(13):
        zq = 19.35 + qi * 0.98
        if zq + 0.44 < 32.38:
            qw = 0.58 if qi % 2 == 0 else 0.36
            front.box('stone_warm', L1 - qw, L1 + 0.04, 0.002, 0.06, zq, zq + 0.44)

    # Rainwater downpipes on front elevation at section boundaries
    front.downpipe(10.65, 19.20, 32.42)
    front.downpipe(27.05, 19.20, 32.42)

    # Forecourt boundary wall, stone piers & iron railings (within 3 m envelope)
    _build_forecourt(mesh, front, z_base, [stair1_u, stair2_u])

    # ------------------------------------------------------------------
    # 3. Edge 2: East Return Facade (9.41 m, facing gated footway)
    # ------------------------------------------------------------------
    L2 = east.L  # 9.408 m
    east_bays = [2.80, 6.60]
    east_holes: list[tuple[float, float, float, float]] = []

    for fi, (zf0, zf1) in enumerate(floors):
        sill = zf0 + (0.72 if fi == 0 else 0.76)
        head = zf1 - (0.50 if fi == 4 else 0.44)
        win_w = 1.24 if fi < 4 else 1.14
        for bi, bu in enumerate(east_bays):
            hw = 0.5 * win_w
            east_holes.append((bu - hw, bu + hw, sill, head))
            gmat = glass_cycle[(fi * 3 + bi + 2) % len(glass_cycle)]
            east.sash(bu - hw, bu + hw, sill, head, gmat, street=(bi == 0), keystone=(fi == 1 and bi == 0))

    east.wall('stone_dark', 0.0, L2, z_base, 19.35, east_holes, d=0.0)
    east.wall('brick_dark', 0.0, L2, 19.35, 21.75, east_holes, d=0.0)
    east.wall('brick_red', 0.0, L2, 21.75, 32.65, east_holes, d=0.0)
    east.wall('brick_red', 0.0, L2, 32.65, z_parapet, [], d=0.0)

    # Wrapping string courses & main cornice on east return
    east.cornice_profile(-0.08, L2 + 0.06, 21.62, m='stone_warm', steps=[(0.12, 0.08), (0.14, 0.14)])
    east.cornice_profile(-0.06, L2 + 0.06, 27.14, m='stone_warm', steps=[(0.10, 0.07), (0.11, 0.12)])
    east.cornice_profile(
        -0.14, L2 + 0.12, 32.42, m='stone_warm',
        steps=[(0.10, 0.10), (0.11, 0.18), (0.12, 0.26)],
    )
    east.box('stone_warm', -0.06, L2 + 0.06, -0.02, 0.11, z_parapet, z_parapet + 0.12)

    # Return quoins at SE corner (u = 0 on east face)
    for qi in range(13):
        zq = 19.35 + qi * 0.98
        if zq + 0.44 < 32.38:
            qw = 0.36 if qi % 2 == 0 else 0.58
            east.box('stone_warm', -0.04, qw, 0.002, 0.06, zq, zq + 0.44)

    # Gate pier marking the west jamb of the gated footway (OSM 670920459)
    gz_gate = _interp_ground(east.edge, 0.25) + 0.16
    east.box('stone_dark', 0.0, 0.48, 0.0, 0.52, z_base, gz_gate + 0.32)
    east.box('brick_red', 0.02, 0.46, 0.0, 0.48, gz_gate + 0.32, gz_gate + 2.05)
    east.box('stone_warm', -0.02, 0.52, 0.0, 0.54, gz_gate + 2.05, gz_gate + 2.22)
    # Short iron gate wing (half-open/jamb frame, staying <= 0.85 m so footway stays clear)
    east.box('iron', 0.22, 0.28, 0.48, 0.92, gz_gate + 0.18, gz_gate + 0.23)
    east.box('iron', 0.22, 0.28, 0.48, 0.92, gz_gate + 1.85, gz_gate + 1.90)
    for bk in range(3):
        bd = 0.58 + bk * 0.14
        east.box('iron', 0.23, 0.27, bd - 0.015, bd + 0.015, gz_gate + 0.18, gz_gate + 1.98)

    # ------------------------------------------------------------------
    # 4. Edge 3: North Rear Courtyard Facade (36.71 m, facing Theatre Royal)
    # ------------------------------------------------------------------
    L3 = rear.L  # 36.713 m
    # Rear u runs East->West, so stair cores mirror front stair1/stair2
    rear_stair_e = 12.15
    rear_stair_w = 24.55
    rear_wing_bays = [
        2.35, 5.55, 8.75,     # East wing rear (3 bays)
        15.25, 18.35, 21.45,  # Center wing rear (3 bays)
        27.85, 30.95, 34.05,  # West wing rear (3 bays)
    ]
    rear_holes: list[tuple[float, float, float, float]] = []

    # Two recessed courtyard entrances at the rear of the stair cores
    for ru in (rear_stair_e, rear_stair_w):
        z_th = _interp_ground(rear.edge, ru) + 0.16
        hole = rear.entrance_portal(ru, z_th, z_th + 2.52, width=1.42, street=False)
        rear_holes.append(hole)

    for fi, (zf0, zf1) in enumerate(floors):
        sill = zf0 + (0.72 if fi == 0 else 0.78)
        head = zf1 - (0.50 if fi == 4 else 0.46)
        for bi, bu in enumerate(rear_wing_bays):
            # Alternate main living/bedroom sashes with narrower utility sashes
            win_w = 1.12 if (bi % 3 == 1) else 1.32
            if fi == 4:
                win_w -= 0.08
            hw = 0.5 * win_w
            rear_holes.append((bu - hw, bu + hw, sill, head))
            gmat = glass_cycle[(fi * 4 + bi * 2 + 1) % len(glass_cycle)]
            rear.sash(bu - hw, bu + hw, sill, head, gmat, street=False)

        # Staggered courtyard staircase windows above rear doors
        if fi >= 1:
            st_sill = zf0 + 0.30
            st_head = zf1 - 0.56
            for ru in (rear_stair_e, rear_stair_w):
                hw = 0.54
                rear_holes.append((ru - hw, ru + hw, st_sill, st_head))
                rear.sash(ru - hw, ru + hw, st_sill, st_head, 'glass_clear', street=False, guard=True, stair=True)

    rear.wall('stone_dark', 0.0, L3, z_base, 19.25, rear_holes, d=0.0)
    rear.wall('brick_dark', 0.0, L3, 19.25, 21.75, rear_holes, d=0.0)
    rear.wall('brick', 0.0, L3, 21.75, 32.65, rear_holes, d=0.0)
    rear.wall('brick', 0.0, L3, 32.65, z_parapet, [], d=0.0)

    # Plainer rear string courses & eaves band (kept clear of west party wall at u = L3)
    rear.cornice_profile(-0.06, L3 - 0.02, 21.64, m='trim', steps=[(0.12, 0.07)])
    rear.cornice_profile(-0.06, L3 - 0.02, 27.16, m='trim', steps=[(0.10, 0.06)])
    rear.cornice_profile(-0.10, L3 - 0.02, 32.48, m='trim', steps=[(0.10, 0.09), (0.12, 0.16)])
    rear.box('trim', -0.06, L3 - 0.02, -0.02, 0.09, z_parapet, z_parapet + 0.10)

    # Rear rainwater downpipes
    rear.downpipe(10.65, 19.25, 32.48)
    rear.downpipe(23.15, 19.25, 32.48)
    rear.downpipe(35.45, 19.25, 32.48)

    # ------------------------------------------------------------------
    # 5. Watertight Pitched Slate Roof, Dormers & LiDAR-Grounded Stacks
    # ------------------------------------------------------------------
    _build_roof(mesh, poly_spec, front, z_eave, z_parapet, z_ridge)

    return mesh.to_payload()