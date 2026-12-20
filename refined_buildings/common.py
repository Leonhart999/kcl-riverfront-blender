"""Shared high-detail architectural geometry builder for KCL Riverfront R256 refined buildings.

All coordinates are in the project metre grid (+X approx ENE, +Y NNW, +Z up).
Every face is outward-oriented (CCW when viewed from outside) and assigned a valid
material key from VALID_MATERIALS (matched in build_district.py).
"""
from __future__ import annotations
from math import atan2, cos, hypot, pi, sin
from typing import Callable, Iterable, Sequence
import numpy as np

# Materials supported by build_district.py (base R256 + extended architectural palette)
VALID_MATERIALS = {
    # Base R256 palette
    'ochre', 'paving', 'quay', 'deck', 'kerb', 'york', 'lane', 'asphalt', 'cycle',
    'bus_lane', 'yellow_line', 'cobble', 'plaza_pale', 'plaza_warm', 'soil',
    'lamp_glow', 'sig_red', 'sig_green',
    'lawn', 'pool', 'iron', 'steel', 'bronze', 'ballast', 'sleeper', 'red',
    'stone', 'chalk', 'sand', 'concrete', 'ivory', 'brick', 'stock', 'umber',
    'trim', 'glass', 'pane', 'azure', 'smoke', 'skylight',
    'slate', 'lead', 'zinc', 'felt', 'gravel', 'grey', 'roof_pale', 'terracotta', 'verdigris',
    'trunk', 'leaf0', 'leaf1', 'leaf2', 'leaf3', 'leaf4', 'leaf5',
    # Extended architectural materials (registered in build_district.py)
    'stone_warm', 'stone_dark', 'granite_dark', 'render_cream',
    'brick_red', 'brick_dark', 'terracotta_glazed',
    'slate_dark', 'copper', 'gold', 'shopfront_dark', 'timber_dark',
    'glass_clear', 'window_warm',
}


class ArchMesh:
    """High-precision indexed polygon mesh builder with architectural relief helpers."""

    def __init__(self, label: str):
        self.label = label
        self.v: list[tuple[float, float, float]] = []
        self.f: list[list[int]] = []
        self.material: list[int] = []
        self.palette: list[str] = []
        self._pal_idx: dict[str, int] = {}

    def _mid(self, m: str) -> int:
        if m not in VALID_MATERIALS:
            raise ValueError(f"Unknown material key '{m}'. Must be in VALID_MATERIALS.")
        idx = self._pal_idx.get(m)
        if idx is None:
            idx = len(self.palette)
            self.palette.append(m)
            self._pal_idx[m] = idx
        return idx

    def face(self, m: str, pts: Sequence[tuple[float, float, float]]) -> None:
        if len(pts) < 3:
            return
        mid = self._mid(m)
        j = len(self.v)
        self.v.extend((float(p[0]), float(p[1]), float(p[2])) for p in pts)
        self.f.append(list(range(j, j + len(pts))))
        self.material.append(mid)

    def quad(self, m: str, p0, p1, p2, p3) -> None:
        self.face(m, (p0, p1, p2, p3))

    def box_local(
        self,
        m: str,
        ox: float, oy: float,
        dx: float, dy: float,
        nx: float, ny: float,
        u0: float, u1: float,
        d0: float, d1: float,
        z0: float, z1: float,
        top_m: str | None = None,
        front_m: str | None = None,
    ) -> None:
        """Create an oriented 3D box in edge-local coordinates (u along edge, d along outward normal, z up)."""
        if u1 <= u0 + 1e-5 or d1 <= d0 + 1e-5 or z1 <= z0 + 1e-5:
            return
        def P(u, d, z):
            return (ox + u * dx + d * nx, oy + u * dy + d * ny, z)

        a0, b0, c0, e0 = P(u0, d0, z0), P(u1, d0, z0), P(u1, d1, z0), P(u0, d1, z0)
        a1, b1, c1, e1 = P(u0, d0, z1), P(u1, d0, z1), P(u1, d1, z1), P(u0, d1, z1)
        # Ensure outward orientation assuming (dx, dy) x (nx, ny) = -1 (standard CCW polygon edge where nx=dy, ny=-dx)
        cross = dx * ny - dy * nx
        if cross < 0:
            # Front (+d): e0 -> c0 -> c1 -> e1
            self.quad(front_m or m, e0, c0, c1, e1)
            # Back (-d): b0 -> a0 -> a1 -> b1
            self.quad(m, b0, a0, a1, b1)
            # Right (+u): c0 -> b0 -> b1 -> c1
            self.quad(m, c0, b0, b1, c1)
            # Left (-u): a0 -> e0 -> e1 -> a1
            self.quad(m, a0, e0, e1, a1)
            # Top (+z): e1 -> c1 -> b1 -> a1
            self.quad(top_m or m, e1, c1, b1, a1)
            # Bottom (-z): a0 -> b0 -> c0 -> e0
            self.quad(m, a0, b0, c0, e0)
        else:
            self.quad(front_m or m, c0, e0, e1, c1)
            self.quad(m, a0, b0, b1, a1)
            self.quad(m, b0, c0, c1, b1)
            self.quad(m, e0, a0, a1, e1)
            self.quad(top_m or m, a1, b1, c1, e1)
            self.quad(m, e0, c0, b0, a0)

    def block(self, m: str, x: float, y: float, z: float, l: float, w: float, h: float, ang: float = 0.0, top: str | None = None) -> None:
        c, s = cos(ang), sin(ang)
        ring = [(x + u * c - v * s, y + u * s + v * c) for u, v in ((-l / 2, -w / 2), (l / 2, -w / 2), (l / 2, w / 2), (-l / 2, w / 2))]
        self.face(top or m, [(i, j, z + h) for i, j in ring])
        self.face(m, [(i, j, z) for i, j in reversed(ring)])
        for a, b in zip(ring, ring[1:] + ring[:1]):
            self.face(m, [(a[0], a[1], z), (b[0], b[1], z), (b[0], b[1], z + h), (a[0], a[1], z + h)])

    def cylinder(self, m: str, x: float, y: float, z: float, r_bot: float, r_top: float, h: float, n: int = 12, ang: float = 0.0, top_m: str | None = None) -> None:
        def ring(rad, Z):
            return [(x + rad * cos(ang + 2 * pi * i / n), y + rad * sin(ang + 2 * pi * i / n), Z) for i in range(n)]
        a, b = ring(max(0.005, r_bot), z), ring(max(0.005, r_top), z + h)
        for i in range(n):
            self.face(m, [a[i - 1], a[i], b[i], b[i - 1]])
        if r_top > 0.01:
            self.face(top_m or m, b)

    def cap_polygon(self, m: str, poly, z: float | Callable[[float, float], float]) -> None:
        import shapely as sh
        if poly.is_empty or poly.area < 0.01:
            return
        for t in sh.constrained_delaunay_triangles(poly).geoms:
            a, b, c, _ = t.exterior.coords
            if not t.exterior.is_ccw:
                a, c = c, a
            self.face(m, [(x, y, z(x, y) if callable(z) else z) for x, y in (a, b, c)])

    def extrude_polygon_walls(self, m: str, poly, z_lo: float | Callable[[float, float], float], z_hi: float | Callable[[float, float], float]) -> None:
        import shapely as sh
        poly = sh.orient_polygons(poly)
        for ring in [poly.exterior, *poly.interiors]:
            pts = list(ring.coords)
            for a, b in zip(pts, pts[1:]):
                za, zb = (z_lo(*a), z_lo(*b)) if callable(z_lo) else (z_lo, z_lo)
                ta, tb = (z_hi(*a), z_hi(*b)) if callable(z_hi) else (z_hi, z_hi)
                self.face(m, [(a[0], a[1], za), (b[0], b[1], zb), (b[0], b[1], tb), (a[0], a[1], ta)])

    def recessed_window(
        self,
        ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
        u0: float, u1: float, z0: float, z1: float,
        reveal_m: str = 'trim',
        frame_m: str = 'ivory',
        glass_m: str = 'pane',
        sill_m: str = 'trim',
        lintel_m: str = 'trim',
        recess: float = 0.22,
        mullions: int = 1,
        transoms: int = 1,
        sill_proj: float = 0.14,
        lintel_h: float = 0.22,
        lintel_proj: float = 0.09,
        keystone: bool = False,
        pediment: str | None = None,
        balcony: bool = False,
        iron_m: str = 'iron',
    ) -> None:
        """Build a true 3D recessed window bay along a facade edge (wall sits at d=0, outward is +d)."""
        w = u1 - u0
        h = z1 - z0
        if w < 0.35 or h < 0.45:
            return

        # 1. Deep dark/stone reveal surround box sitting just behind wall plane (d = -recess .. 0.02)
        # Left/right jambs & head/sill lining
        jt = min(0.08, w * 0.10)
        self.box_local(reveal_m, ox, oy, dx, dy, nx, ny, u0, u0 + jt, -recess, 0.03, z0, z1)
        self.box_local(reveal_m, ox, oy, dx, dy, nx, ny, u1 - jt, u1, -recess, 0.03, z0, z1)
        self.box_local(reveal_m, ox, oy, dx, dy, nx, ny, u0, u1, -recess, 0.03, z1 - jt, z1)
        self.box_local(reveal_m, ox, oy, dx, dy, nx, ny, u0, u1, -recess, 0.03, z0, z0 + jt)

        # 2. Recessed glass plane at d = -recess + 0.04
        gd = -recess + 0.04
        self.box_local(glass_m, ox, oy, dx, dy, nx, ny, u0 + jt * 0.8, u1 - jt * 0.8, gd - 0.03, gd, z0 + jt * 0.8, z1 - jt * 0.8)

        # 3. Outer window frame & mullions/transoms protruding slightly from glass
        ft = 0.055
        fd0, fd1 = gd, gd + 0.055
        self.box_local(frame_m, ox, oy, dx, dy, nx, ny, u0 + jt, u0 + jt + ft, fd0, fd1, z0 + jt, z1 - jt)
        self.box_local(frame_m, ox, oy, dx, dy, nx, ny, u1 - jt - ft, u1 - jt, fd0, fd1, z0 + jt, z1 - jt)
        self.box_local(frame_m, ox, oy, dx, dy, nx, ny, u0 + jt, u1 - jt, fd0, fd1, z0 + jt, z0 + jt + ft)
        self.box_local(frame_m, ox, oy, dx, dy, nx, ny, u0 + jt, u1 - jt, fd0, fd1, z1 - jt - ft, z1 - jt)
        for i in range(1, mullions + 1):
            um = u0 + w * i / (mullions + 1)
            self.box_local(frame_m, ox, oy, dx, dy, nx, ny, um - 0.024, um + 0.024, fd0, fd1, z0 + jt, z1 - jt)
        for j in range(1, transoms + 1):
            zm = z0 + h * j / (transoms + 1)
            self.box_local(frame_m, ox, oy, dx, dy, nx, ny, u0 + jt, u1 - jt, fd0, fd1, zm - 0.026, zm + 0.026)

        # 4. Projecting stone sill
        if sill_proj > 0.01:
            self.box_local(sill_m, ox, oy, dx, dy, nx, ny, u0 - 0.08, u1 + 0.08, -0.04, sill_proj, z0 - 0.13, z0 + 0.02)

        # 5. Projecting lintel / architrave
        if lintel_h > 0.01:
            self.box_local(lintel_m, ox, oy, dx, dy, nx, ny, u0 - 0.09, u1 + 0.09, -0.02, lintel_proj, z1, z1 + lintel_h)

        # 6. Optional keystone
        if keystone:
            um = 0.5 * (u0 + u1)
            self.box_local(lintel_m, ox, oy, dx, dy, nx, ny, um - 0.12, um + 0.12, 0.0, lintel_proj + 0.06, z1 - 0.04, z1 + lintel_h + 0.12)

        # 7. Optional triangular or segmental pediment
        if pediment == 'triangular':
            um = 0.5 * (u0 + u1)
            self.box_local(lintel_m, ox, oy, dx, dy, nx, ny, u0 - 0.14, u1 + 0.14, 0.0, lintel_proj + 0.09, z1 + lintel_h, z1 + lintel_h + 0.10)
            self.box_local(lintel_m, ox, oy, dx, dy, nx, ny, u0 + w * 0.15, u1 - w * 0.15, 0.0, lintel_proj + 0.07, z1 + lintel_h + 0.10, z1 + lintel_h + 0.28)
            self.box_local(lintel_m, ox, oy, dx, dy, nx, ny, um - w * 0.14, um + w * 0.14, 0.0, lintel_proj + 0.07, z1 + lintel_h + 0.28, z1 + lintel_h + 0.42)
        elif pediment == 'cornice':
            self.box_local(lintel_m, ox, oy, dx, dy, nx, ny, u0 - 0.14, u1 + 0.14, 0.0, lintel_proj + 0.11, z1 + lintel_h, z1 + lintel_h + 0.13)

        # 8. Optional Juliet balcony / iron railing
        if balcony:
            self.box_local(sill_m, ox, oy, dx, dy, nx, ny, u0 - 0.12, u1 + 0.12, 0.0, 0.42, z0 - 0.16, z0 + 0.02)
            # Top rail
            self.box_local(iron_m, ox, oy, dx, dy, nx, ny, u0 - 0.10, u1 + 0.10, 0.34, 0.40, z0 + 0.86, z0 + 0.92)
            # Vertical bars
            nb = max(4, int(w / 0.22))
            for k in range(nb + 1):
                ub = (u0 - 0.06) + (w + 0.12) * k / nb
                self.box_local(iron_m, ox, oy, dx, dy, nx, ny, ub - 0.015, ub + 0.015, 0.35, 0.39, z0 + 0.02, z0 + 0.88)

    def cornice_band(
        self,
        ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
        u0: float, u1: float, z: float,
        m: str = 'trim',
        height: float = 0.45,
        proj: float = 0.38,
        steps: int = 3,
        dentils: bool = False,
    ) -> None:
        """Stepped classical cornice / string course along a facade edge."""
        for k in range(steps):
            t0 = k / steps
            t1 = (k + 1) / steps
            p = proj * (0.35 + 0.65 * t1)
            self.box_local(m, ox, oy, dx, dy, nx, ny, u0 - p * 0.3, u1 + p * 0.3, -0.02, p, z + height * t0, z + height * t1)
        if dentils and (u1 - u0) > 1.5:
            pitch = 0.36
            n = int((u1 - u0) / pitch)
            for i in range(n):
                ud = u0 + (i + 0.5) * pitch
                self.box_local(m, ox, oy, dx, dy, nx, ny, ud - 0.07, ud + 0.07, 0.0, proj * 0.55, z - 0.14, z + 0.01)

    def pilaster(
        self,
        ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
        uc: float, z0: float, z1: float,
        width: float = 0.55, proj: float = 0.18,
        m: str = 'trim', base_h: float = 0.45, cap_h: float = 0.40,
    ) -> None:
        hw = width * 0.5
        self.box_local(m, ox, oy, dx, dy, nx, ny, uc - hw, uc + hw, -0.02, proj, z0, z1)
        if base_h > 0:
            self.box_local(m, ox, oy, dx, dy, nx, ny, uc - hw - 0.06, uc + hw + 0.06, -0.02, proj + 0.07, z0, z0 + base_h)
        if cap_h > 0:
            self.box_local(m, ox, oy, dx, dy, nx, ny, uc - hw - 0.08, uc + hw + 0.08, -0.02, proj + 0.09, z1 - cap_h, z1)

    def dormer_window(
        self,
        ox: float, oy: float, dx: float, dy: float, nx: float, ny: float,
        uc: float, z0: float, width: float = 1.35, height: float = 1.65, depth: float = 1.35,
        cheek_m: str = 'lead', frame_m: str = 'ivory', glass_m: str = 'pane', roof_m: str = 'lead',
    ) -> None:
        """3D roof dormer projecting from a mansard or pitched roof slope."""
        hw = width * 0.5
        self.box_local(cheek_m, ox, oy, dx, dy, nx, ny, uc - hw, uc + hw, -depth, 0.08, z0, z0 + height, top_m=roof_m)
        # Stepped pediment/cap on top of dormer
        self.box_local(roof_m, ox, oy, dx, dy, nx, ny, uc - hw - 0.08, uc + hw + 0.08, -depth - 0.05, 0.16, z0 + height, z0 + height + 0.14)
        self.box_local(roof_m, ox, oy, dx, dy, nx, ny, uc - hw * 0.6, uc + hw * 0.6, -depth, 0.14, z0 + height + 0.14, z0 + height + 0.32)
        # Window on front of dormer
        self.box_local(glass_m, ox, oy, dx, dy, nx, ny, uc - hw + 0.16, uc + hw - 0.16, 0.04, 0.10, z0 + 0.16, z0 + height - 0.14)
        self.box_local(frame_m, ox, oy, dx, dy, nx, ny, uc - 0.025, uc + 0.025, 0.06, 0.12, z0 + 0.16, z0 + height - 0.14)
        self.box_local(frame_m, ox, oy, dx, dy, nx, ny, uc - hw + 0.16, uc + hw - 0.16, 0.06, 0.12, z0 + height * 0.5 - 0.025, z0 + height * 0.5 + 0.025)

    def chimney_stack(
        self, x: float, y: float, z_base: float,
        l: float = 1.8, w: float = 0.85, h: float = 2.6, ang: float = 0.0,
        body_m: str = 'brick', cap_m: str = 'trim', pot_m: str = 'terracotta', n_pots: int = 3,
    ) -> None:
        self.block(body_m, x, y, z_base, l, w, h, ang)
        self.block(cap_m, x, y, z_base + h, l + 0.24, w + 0.24, 0.22, ang)
        c, s = cos(ang), sin(ang)
        for i in range(n_pots):
            u = (-0.5 + (i + 0.5) / max(1, n_pots)) * (l * 0.72)
            self.cylinder(pot_m, x + u * c, y + u * s, z_base + h + 0.22, 0.12, 0.095, 0.55, 8)

    def mansard_roof(
        self, poly, z_eave: float, z_top: float, inset: float = 1.65,
        slope_m: str = 'slate', cap_m: str = 'lead', parapet_m: str = 'trim', parapet_h: float = 0.65,
    ) -> object:
        """Build a sloped mansard roof from poly at z_eave to inset inner polygon at z_top. Returns inner polygon."""
        import shapely as sh
        poly = sh.orient_polygons(poly)
        # Parapet coping around eave
        if parapet_h > 0.05:
            p_in = poly.buffer(-0.36, join_style=2)
            p_ring = poly.difference(p_in)
            if not p_ring.is_empty:
                self.extrude_polygon_walls(parapet_m, p_ring, z_eave - 0.05, z_eave + parapet_h)
                self.cap_polygon(parapet_m, p_ring, z_eave + parapet_h)

        inner = poly.buffer(-inset, join_style=2)
        if inner.is_empty or inner.area < 4.0:
            self.cap_polygon(cap_m, poly, z_eave)
            return poly

        # Connect exterior rings pairwise by projecting each outer vertex to nearest point on inner boundary
        inner_poly = inner if inner.geom_type == 'Polygon' else max(inner.geoms, key=lambda g: g.area)
        inner_poly = sh.orient_polygons(inner_poly)
        inner_line = inner_poly.exterior

        pts = list(poly.exterior.coords)
        for a, b in zip(pts, pts[1:]):
            pa = inner_line.interpolate(inner_line.project(sh.Point(a)))
            pb = inner_line.interpolate(inner_line.project(sh.Point(b)))
            self.face(slope_m, [(a[0], a[1], z_eave), (b[0], b[1], z_eave), (pb.x, pb.y, z_top), (pa.x, pa.y, z_top)])

        self.cap_polygon(cap_m, inner_poly, z_top)
        return inner_poly

    def to_payload(self) -> list:
        verts = np.asarray(self.v, dtype=float).round(3)
        if not verts.size or not np.all(np.isfinite(verts)):
            raise ValueError(f"Invalid or empty vertices in {self.label}")
        return [self.label, verts.tolist(), self.f, self.material, self.palette]