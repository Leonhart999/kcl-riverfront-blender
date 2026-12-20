"""26 Wellington Street, Covent Garden (corner of Wellington Street and Tavistock Street).

OSM ID: 196657758 (rank #72).
Historical context: Survey of London, vol. 36, pp. 226-229
(https://www.british-history.ac.uk/survey-london/vol36/pp226-229) records No. 26
as the corner plot built by Stephen Bird in uniformity with Nos. 20-24 Wellington
Street under Samuel Beazley's surveyorship (c. 1833-1835).
Ground-floor tenant address verified from https://www.plumewinebar.com/findus
("26 Wellington Street, Covent Garden, WC2E 7DD"); ground-floor division between
Plume (corner + north Wellington + Tavistock return) and Cafe 26 (south Wellington)
follows the local OSM retail polygons. Upper-floor joinery, colours, shopfront
mouldings, mansard dormers and roof furniture are inferred in keeping with the
adjacent terrace (#64 Aguamiel and #68 32 Tavistock Street) and fitted to the
1 m EA LiDAR surface (p50=33.41, p75=33.59, p95=34.33).
"""
from __future__ import annotations

from math import atan2, cos, hypot, pi, sin
import numpy as np
import shapely as sh
from shapely.geometry import Polygon

from refined_buildings.common import ArchMesh


class _Wall:
    """Edge-local frame for a CCW polygon edge (u along edge, d outward, z up)."""

    def __init__(self, mesh: ArchMesh, p0: tuple[float, float], p1: tuple[float, float]):
        self.mesh = mesh
        self.ox, self.oy = float(p0[0]), float(p0[1])
        dx, dy = float(p1[0]) - self.ox, float(p1[1]) - self.oy
        self.length = hypot(dx, dy)
        self.dx, self.dy = dx / self.length, dy / self.length
        self.nx, self.ny = self.dy, -self.dx
        self.axes = (self.ox, self.oy, self.dx, self.dy, self.nx, self.ny)

    def xy(self, u: float, d: float = 0.0) -> tuple[float, float]:
        return (
            self.ox + u * self.dx + d * self.nx,
            self.oy + u * self.dy + d * self.ny,
        )

    def pt(self, u: float, d: float, z: float) -> tuple[float, float, float]:
        x, y = self.xy(u, d)
        return (x, y, float(z))

    def rect(self, u0: float, u1: float, z0: float, z1: float, d: float = 0.0):
        return [
            self.pt(u0, d, z0),
            self.pt(u1, d, z0),
            self.pt(u1, d, z1),
            self.pt(u0, d, z1),
        ]

    def panel(self, mat: str, u0: float, u1: float, z0: float, z1: float, d: float = 0.0) -> None:
        if u1 > u0 + 1e-4 and z1 > z0 + 1e-4:
            self.mesh.face(mat, self.rect(u0, u1, z0, z1, d))

    def box(
        self,
        mat: str,
        u0: float,
        u1: float,
        d0: float,
        d1: float,
        z0: float,
        z1: float,
        top: str | None = None,
        front: str | None = None,
    ) -> None:
        self.mesh.box_local(mat, *self.axes, u0, u1, d0, d1, z0, z1, top_m=top, front_m=front)

    def surround(self, opening, layers, skip_bottom: bool = False):
        """Sweep a rectangular opening perimeter through reveals/frames (never capping the hole)."""
        u0, u1, z0, z1, d = opening
        ring = self.rect(u0, u1, z0, z1, d)
        for mat, inset, d_next in layers:
            u0, u1, z0, z1 = u0 + inset, u1 - inset, z0 + inset, z1 - inset
            inner = self.rect(u0, u1, z0, z1, d_next)
            for i in range(4):
                if skip_bottom and i == 1:
                    continue
                self.mesh.quad(mat, ring[i - 1], ring[i], inner[i], inner[i - 1])
            ring = inner
            d = d_next
        return (u0, u1, z0, z1, d)

    def course(self, mat: str, u0: float, u1: float, z: float, profile: list[tuple[float, float]]) -> None:
        """Sweep a 2D moulding profile (d, dz) along [u0, u1] with closed end caps."""
        if u1 <= u0 + 1e-4:
            return
        left = [self.pt(u0, d, z + dz) for d, dz in profile]
        right = [self.pt(u1, d, z + dz) for d, dz in profile]
        for i in range(1, len(left)):
            self.mesh.quad(mat, left[i - 1], right[i - 1], right[i], left[i])
        self.mesh.face(mat, left)
        self.mesh.face(mat, right[::-1])

    def light(self, opening, glass: str, frame: str, cols: int, rows: int) -> None:
        """Place recessed glass with proud glazing bars inside an already-open surround."""
        u0, u1, z0, z1, d = opening
        self.panel(glass, u0, u1, z0, z1, d)
        for i in range(1, cols):
            um = u0 + (u1 - u0) * i / cols
            self.box(frame, um - 0.013, um + 0.013, d - 0.002, d + 0.024, z0, z1)
        for j in range(1, rows):
            zm = z0 + (z1 - z0) * j / rows
            self.box(frame, u0, u1, d - 0.002, d + 0.026, zm - 0.013, zm + 0.013)

    def sash(
        self,
        u0: float,
        u1: float,
        z0: float,
        z1: float,
        *,
        cols: int = 3,
        rows_top: int = 2,
        rows_bot: int = 2,
        glass_top: str = 'glass',
        glass_bot: str = 'pane',
        reveal: str = 'render_cream',
        recess: float = 0.14,
    ) -> None:
        """True 3D recessed Georgian sliding sash window (no backing wall behind glass)."""
        op = self.surround((u0, u1, z0, z1, 0.0), [
            (reveal, 0.0, -recess),
            ('ivory', 0.044, -recess),
        ])
        l, r, b, t, d = op
        mid = 0.5 * (b + t)
        # Upper sash sits slightly proud of lower sash
        top_leaf = self.surround((l, r, mid, t, d), [
            ('trim', 0.008, d - 0.020),
            ('ivory', 0.032, d - 0.020),
            ('trim', 0.010, d - 0.042),
        ])
        self.light(top_leaf, glass_top, 'ivory', cols, rows_top)
        bot_leaf = self.surround((l, r, b, mid, d), [
            ('trim', 0.008, d - 0.052),
            ('ivory', 0.032, d - 0.052),
            ('trim', 0.010, d - 0.072),
        ])
        self.light(bot_leaf, glass_bot, 'ivory', cols, rows_bot)
        # Proud meeting rail
        self.box('ivory', l, r, d - 0.054, d + 0.004, mid - 0.024, mid + 0.024)

    def jack_arch(self, u0: float, u1: float, z: float, keystone: bool = True) -> None:
        """Splayed gauged-brick flat arch with optional projecting Portland stone keystone."""
        n = 9
        w = u1 - u0
        for i in range(n):
            s0, s1 = (i + 0.03) / n, (i + 0.97) / n
            b0 = u0 - 0.03 + (w + 0.06) * s0
            b1 = u0 - 0.03 + (w + 0.06) * s1
            t0 = u0 - 0.15 + (w + 0.30) * s0
            t1 = u0 - 0.15 + (w + 0.30) * s1
            is_key = keystone and i == n // 2
            h = 0.285 if is_key else 0.225
            d = 0.075 if is_key else 0.022
            mat = 'stone_warm' if is_key else ('brick_red' if i % 2 else 'brick')
            q_front = [self.pt(b0, d, z), self.pt(b1, d, z), self.pt(t1, d, z + h), self.pt(t0, d, z + h)]
            q_back = [self.pt(b0, 0.0, z), self.pt(b1, 0.0, z), self.pt(t1, 0.0, z + h), self.pt(t0, 0.0, z + h)]
            self.mesh.face(mat, q_front)
            for k in range(4):
                kn = (k + 1) % 4
                self.mesh.quad(mat, q_back[k], q_back[kn], q_front[kn], q_front[k])

    def juliet_guard(self, u0: float, u1: float, z: float) -> None:
        """Wrought-iron first-floor window guard with stone console brackets."""
        for u in (u0, u1):
            self.course('stone_warm', u - 0.07, u + 0.07, z - 0.36, [
                (0.0, 0.0), (0.10, 0.0), (0.24, 0.18), (0.24, 0.23), (0.0, 0.23),
            ])
            self.box('iron', u - 0.02, u + 0.02, -0.01, 0.32, z + 0.78, z + 0.82)
        self.box('iron', u0 - 0.04, u1 + 0.04, 0.28, 0.34, z + 0.76, z + 0.83)
        self.box('iron', u0 - 0.02, u1 + 0.02, 0.29, 0.33, z + 0.08, z + 0.12)
        nb = max(7, int((u1 - u0) / 0.14))
        for i in range(nb + 1):
            ux = u0 + (u1 - u0) * i / nb
            self.box('iron', ux - 0.013, ux + 0.013, 0.295, 0.325, z, z + 0.77)


def _miter_ring(pts: np.ndarray, normals: np.ndarray, insets: list[float]) -> np.ndarray:
    """Compute exact mitered polygon vertices for per-edge inward offsets."""
    n = len(pts)
    out = np.zeros((n, 2), dtype=float)
    for i in range(n):
        j = (i - 1) % n
        A = np.vstack([normals[j], normals[i]])
        b = np.array([
            np.dot(normals[j], pts[j]) - insets[j],
            np.dot(normals[i], pts[i]) - insets[i],
        ])
        out[i] = np.linalg.solve(A, b)
    return out


def _add_pierced_wall(
    w: _Wall,
    mat: str,
    z_lo: float,
    z_hi: float,
    openings: list[tuple[float, float, float, float]],
    d: float = 0.0,
) -> None:
    """Build a planar wall band pierced cleanly by non-overlapping rectangular openings."""
    if not openings:
        w.panel(mat, 0.0, w.length, z_lo, z_hi, d)
        return
    ops = sorted(openings, key=lambda o: o[0])
    u_cur = 0.0
    for u0, u1, oz0, oz1 in ops:
        if u0 > u_cur + 1e-4:
            w.panel(mat, u_cur, u0, z_lo, z_hi, d)
        if oz0 > z_lo + 1e-4:
            w.panel(mat, u0, u1, z_lo, oz0, d)
        if z_hi > oz1 + 1e-4:
            w.panel(mat, u0, u1, oz1, z_hi, d)
        u_cur = max(u_cur, u1)
    if w.length > u_cur + 1e-4:
        w.panel(mat, u_cur, w.length, z_lo, z_hi, d)


def _add_raised_panel(w: _Wall, mat: str, trim_m: str, u0: float, u1: float, z0: float, z1: float, d: float = 0.0) -> None:
    """Boolection-moulded timber stallriser or door panel."""
    if u1 <= u0 + 0.10 or z1 <= z0 + 0.10:
        return
    w.box(trim_m, u0, u1, d - 0.005, d + 0.024, z0, z1)
    w.box(mat, u0 + 0.045, u1 - 0.045, d + 0.020, d + 0.042, z0 + 0.045, z1 - 0.045)


def _add_shop_display_bay(
    w: _Wall,
    u0: float,
    u1: float,
    z_base: float,
    z_grade: float,
    z_stall: float,
    z_head: float,
    z_transom: float,
    paint: str,
    panel_m: str,
    glass_m: str,
    cols: int = 3,
) -> None:
    """Period Covent Garden shop display window with panelled stallriser and transom lights."""
    # Granite plinth below stallriser
    z_plinth = z_grade + 0.14
    w.panel('granite_dark', u0, u1, z_base, z_plinth)
    w.box('granite_dark', u0 - 0.01, u1 + 0.01, -0.01, 0.075, z_grade - 0.12, z_plinth)
    # Panelled timber stallriser
    w.panel(paint, u0, u1, z_plinth, z_stall)
    n_pan = max(2, int((u1 - u0) / 0.72))
    pw = (u1 - u0 - 0.14) / n_pan
    for k in range(n_pan):
        pu0 = u0 + 0.07 + k * pw + 0.04
        pu1 = u0 + 0.07 + (k + 1) * pw - 0.04
        _add_raised_panel(w, panel_m, paint, pu0, pu1, z_plinth + 0.08, z_stall - 0.10, d=0.0)
    # Moulded projecting timber sill
    w.course(paint, u0 - 0.04, u1 + 0.04, z_stall, [
        (0.0, -0.11), (0.09, -0.11), (0.16, -0.055), (0.16, 0.0), (0.0, 0.02),
    ])
    # Recessed display window opening
    recess = 0.24
    op = w.surround((u0, u1, z_stall, z_head, 0.0), [
        (paint, 0.0, -recess),
        (paint, 0.055, -recess),
    ])
    l, r, b, t, d = op
    # Horizontal transom rail
    w.box(paint, l - 0.01, r + 0.01, d - 0.015, d + 0.065, z_transom - 0.036, z_transom + 0.036)
    # Lower display panes (warm interior glow)
    w.light((l, r, b, z_transom - 0.036, d - 0.01), glass_m, paint, cols, 2)
    # Upper clerestory / transom panes
    w.light((l, r, z_transom + 0.036, t, d - 0.01), 'window_warm', 'ivory', cols * 2, 1)


def _add_shop_door_bay(
    w: _Wall,
    u0: float,
    u1: float,
    z_base: float,
    z_sill: float,
    z_head: float,
    z_transom: float,
    paint: str,
    door_m: str,
    is_residential: bool = False,
) -> None:
    """Recessed period street doorway with granite threshold step and glazed fanlight."""
    recess = 0.34 if not is_residential else 0.28
    # Granite threshold step extending to z_base
    w.panel('granite_dark', u0, u1, z_base, z_sill)
    w.box('granite_dark', u0 - 0.04, u1 + 0.04, -recess - 0.04, 0.20, z_sill - 0.28, z_sill, top='stone_dark')
    # Recessed reveal & outer frame (bottom open onto granite threshold)
    op = w.surround((u0, u1, z_sill, z_head, 0.0), [
        (paint, 0.0, -recess),
        (paint, 0.06, -recess),
    ], skip_bottom=True)
    l, r, b, t, d = op
    # Transom bar
    w.box(paint, l - 0.01, r + 0.01, d - 0.015, d + 0.065, z_transom - 0.04, z_transom + 0.04)
    # Fanlight above transom
    w.light((l, r, z_transom + 0.04, t, d - 0.01), 'window_warm', 'ivory', 2, 1)
    # Door leaf
    um = 0.5 * (l + r)
    if is_residential:
        # 6-panel Georgian front door
        w.panel(door_m, l, r, b, z_transom - 0.04, d)
        for z_lo, z_hi in ((b + 0.14, b + 0.64), (b + 0.78, b + 1.48), (b + 1.60, z_transom - 0.14)):
            _add_raised_panel(w, door_m, paint, l + 0.06, um - 0.03, z_lo, z_hi, d=d)
            _add_raised_panel(w, door_m, paint, um + 0.03, r - 0.06, z_lo, z_hi, d=d)
        # Brass letterplate & knob
        w.box('gold', um - 0.11, um + 0.11, d, d + 0.032, b + 0.69, b + 0.74)
        w.box('gold', r - 0.16, r - 0.09, d, d + 0.042, b + 0.92, b + 1.00)
    else:
        # Half-glazed shop entrance door with kickplate & brass pull handle
        z_mid = b + 0.74
        w.panel(door_m, l, r, b, z_mid, d)
        w.box('bronze', l, r, d - 0.005, d + 0.025, b + 0.02, b + 0.14)
        _add_raised_panel(w, door_m, paint, l + 0.06, r - 0.06, b + 0.18, z_mid - 0.08, d=d)
        w.box(paint, l, r, d - 0.01, d + 0.04, z_mid - 0.03, z_mid + 0.03)
        w.light((l, r, z_mid + 0.03, z_transom - 0.04, d - 0.01), 'window_warm', paint, 2, 2)
        w.box('gold', l + 0.09, l + 0.13, d, d + 0.065, b + 0.88, b + 1.28)


def _add_pilaster(w: _Wall, uc: float, z0: float, z1: float, paint: str, width: float = 0.24) -> None:
    """Classical fluted shopfront pilaster with granite plinth block and console bracket."""
    hw = 0.5 * width
    w.box('granite_dark', uc - hw - 0.02, uc + hw + 0.02, -0.01, 0.13, z0 - 0.14, z0 + 0.34)
    w.box(paint, uc - hw, uc + hw, -0.01, 0.11, z0 + 0.34, z1)
    # Recessed flute panel
    w.box('timber_dark' if paint == 'shopfront_dark' else 'brick_dark',
          uc - hw * 0.48, uc + hw * 0.48, 0.105, 0.125, z0 + 0.46, z1 - 0.22)
    # Capital & console bracket supporting shopfront cornice
    w.course(paint, uc - hw - 0.03, uc + hw + 0.03, z1 - 0.20, [
        (0.0, 0.0), (0.12, 0.0), (0.17, 0.12), (0.21, 0.20), (0.0, 0.20),
    ])


def _add_shop_fascia(
    w: _Wall,
    u0: float,
    u1: float,
    z_head: float,
    z_top: float,
    paint: str,
    accent: str = 'gold',
    cornice_m: str = 'trim',
) -> None:
    """Deep period fascia board, double gilded border rails, and projecting cornice."""
    z_fascia_top = z_top - 0.24
    w.panel(paint, u0, u1, z_head, z_top)
    w.box(paint, u0 + 0.02, u1 - 0.02, 0.0, 0.14, z_head, z_fascia_top)
    w.box(accent, u0 + 0.14, u1 - 0.14, 0.135, 0.162, z_head + 0.06, z_head + 0.095)
    w.box(accent, u0 + 0.14, u1 - 0.14, 0.135, 0.162, z_fascia_top - 0.095, z_fascia_top - 0.06)
    # Projecting shopfront cornice
    w.course(cornice_m, u0, u1, z_fascia_top, [
        (0.0, 0.0), (0.18, 0.0), (0.22, 0.07), (0.31, 0.12), (0.31, 0.20), (0.05, 0.24), (0.0, 0.24),
    ])


def _add_corner_entrance(
    mesh: ArchMesh,
    p5: tuple[float, float],
    p0: tuple[float, float],
    p1: tuple[float, float],
    z_base: float,
    z_grade: float,
    z_head: float,
    z_f1: float,
) -> None:
    """True recessed splayed corner entrance spanning Edges 5 and 0 at Wellington/Tavistock."""
    # Chord across the two short corner facets (length ~1.62 m)
    w_chord = _Wall(mesh, p5, p1)
    # Outer corner vertex p0 sits ~0.155 m outward from the chord
    z_sill = z_grade + 0.16
    z_transom = z_head - 0.56
    L = w_chord.length

    # Solid granite step base following both actual footprint edges (p5->p0->p1)
    for a, b in ((p5, p0), (p0, p1)):
        wf = _Wall(mesh, a, b)
        wf.panel('granite_dark', 0.0, wf.length, z_base, z_sill)
    # Horizontal granite threshold landing filling the corner splay + inner recess
    recess = 0.36
    q5 = w_chord.xy(0.14, -recess)
    q1 = w_chord.xy(L - 0.14, -recess)
    c5 = w_chord.xy(0.14, 0.0)
    c1 = w_chord.xy(L - 0.14, 0.0)
    # Threshold floor cap
    mesh.face('stone_dark', [(*p5, z_sill), (*p0, z_sill), (*p1, z_sill), (*c1, z_sill), (*q1, z_sill), (*q5, z_sill), (*c5, z_sill)])
    # Soffit ceiling cap above recessed doorway
    mesh.face('shopfront_dark', [(*c5, z_head), (*q5, z_head), (*q1, z_head), (*c1, z_head), (*p1, z_head), (*p0, z_head), (*p5, z_head)])

    # Side reveals & narrow outer piers on the corner chord
    for a, b in ((p5, c5), (c1, p1)):
        wp = _Wall(mesh, a, b)
        wp.panel('shopfront_dark', 0.0, wp.length, z_sill, z_head)
    # Left & right splayed jamb walls into the recess
    mesh.quad('shopfront_dark', (*c5, z_sill), (*q5, z_sill), (*q5, z_head), (*c5, z_head))
    mesh.quad('shopfront_dark', (*q1, z_sill), (*c1, z_sill), (*c1, z_head), (*q1, z_head))

    # Recessed corner double-leaf entrance door & fanlight set at d = -recess
    w_door = _Wall(mesh, q5, q1)
    dw = w_door.length
    # Outer door frame
    w_door.box('shopfront_dark', 0.0, 0.06, -0.04, 0.05, z_sill, z_head)
    w_door.box('shopfront_dark', dw - 0.06, dw, -0.04, 0.05, z_sill, z_head)
    w_door.box('shopfront_dark', 0.0, dw, -0.04, 0.06, z_transom - 0.04, z_transom + 0.04)
    # Glazed fanlight
    w_door.light((0.06, dw - 0.06, z_transom + 0.04, z_head - 0.04, -0.01), 'window_warm', 'ivory', 3, 1)
    # Double half-glazed heritage doors (dark charcoal timber + bronze kickplates + gold handles)
    dm = 0.5 * dw
    z_mid = z_sill + 0.78
    w_door.panel('timber_dark', 0.06, dw - 0.06, z_sill, z_mid, 0.0)
    w_door.box('bronze', 0.06, dw - 0.06, -0.005, 0.025, z_sill + 0.02, z_sill + 0.15)
    _add_raised_panel(w_door, 'timber_dark', 'shopfront_dark', 0.11, dm - 0.05, z_sill + 0.20, z_mid - 0.08, d=0.0)
    _add_raised_panel(w_door, 'timber_dark', 'shopfront_dark', dm + 0.05, dw - 0.11, z_sill + 0.20, z_mid - 0.08, d=0.0)
    # Central meeting stile
    w_door.box('shopfront_dark', dm - 0.032, dm + 0.032, -0.02, 0.04, z_sill, z_transom - 0.04)
    # Glazed upper leaves
    w_door.light((0.08, dm - 0.032, z_mid + 0.02, z_transom - 0.04, -0.01), 'window_warm', 'shopfront_dark', 1, 2)
    w_door.light((dm + 0.032, dw - 0.08, z_mid + 0.02, z_transom - 0.04, -0.01), 'window_warm', 'shopfront_dark', 1, 2)
    # Pair of brass pull handles
    w_door.box('gold', dm - 0.09, dm - 0.055, 0.0, 0.065, z_sill + 0.90, z_sill + 1.32)
    w_door.box('gold', dm + 0.055, dm + 0.09, 0.0, 0.065, z_sill + 0.90, z_sill + 1.32)

    # Corner fascia & cornice wrapping faithfully along both actual footprint edges (p5->p0 and p0->p1)
    for a, b in ((p5, p0), (p0, p1)):
        wf = _Wall(mesh, a, b)
        _add_shop_fascia(wf, 0.0, wf.length, z_head, z_f1, 'shopfront_dark', accent='gold', cornice_m='trim')


def _add_dormer_in_slope(
    mesh: ArchMesh,
    w_edge: _Wall,
    uc: float,
    width: float,
    d_toe: float,
    z_toe: float,
    d_top: float,
    z_top: float,
    z_sill: float,
    z_head: float,
) -> tuple[float, float, float, float]:
    """Build a lead-cheeked pedimented period dormer projecting from a mansard slope.

    Returns (u0, u1, t_sill, t_head) so the caller cuts the slate slope cleanly around it.
    """
    hw = 0.5 * width
    u0, u1 = uc - hw, uc + hw
    # Fractional position up the mansard slope for sill and head
    frac_sill = (z_sill - z_toe) / (z_top - z_toe)
    frac_head = (z_head - z_toe) / (z_top - z_toe)
    d_front = d_toe + (d_top - d_toe) * frac_sill
    d_back = d_toe + (d_top - d_toe) * frac_head

    # Dormer front face plane sits at outward offset -d_front (inward distance d_front)
    p_l = w_edge.xy(u0, -d_front)
    p_r = w_edge.xy(u1, -d_front)
    wf = _Wall(mesh, p_l, p_r)

    # Lead surround frame on front face & recessed 2x2 ivory sash window
    margin = 0.10
    wf.panel('lead', 0.0, margin, z_sill, z_head)
    wf.panel('lead', width - margin, width, z_sill, z_head)
    wf.panel('lead', margin, width - margin, z_sill, z_sill + 0.09)
    wf.panel('lead', margin, width - margin, z_head - 0.09, z_head)
    wf.sash(
        margin, width - margin, z_sill + 0.09, z_head - 0.09,
        cols=2, rows_top=1, rows_bot=1,
        glass_top='glass', glass_bot='pane', reveal='lead', recess=0.07,
    )
    # Projecting lead sill apron
    wf.box('zinc', -0.04, width + 0.04, -0.02, 0.08, z_sill - 0.04, z_sill + 0.03)

    # Triangular lead cheeks tapering cleanly to the mansard slope at d_back
    depth = d_back - d_front
    for side_u, flip in ((0.0, False), (width, True)):
        tri = [
            wf.pt(side_u, 0.0, z_sill),
            wf.pt(side_u, 0.0, z_head),
            wf.pt(side_u, -depth, z_head),
        ]
        mesh.face('lead', tri if not flip else tri[::-1])

    # Classical cornice & low triangular pediment hood over the dormer
    wf.box('lead', -0.06, width + 0.06, -depth - 0.06, 0.11, z_head, z_head + 0.08, top='zinc')
    # Triangular pediment front & back tympanum + two sloped lead roof planes
    peak_z = z_head + 0.28
    ym = 0.5 * width
    fl = wf.pt(-0.07, 0.10, z_head + 0.08)
    fr = wf.pt(width + 0.07, 0.10, z_head + 0.08)
    fp = wf.pt(ym, 0.10, peak_z)
    bl = wf.pt(-0.07, -depth - 0.06, z_head + 0.08)
    br = wf.pt(width + 0.07, -depth - 0.06, z_head + 0.08)
    bp = wf.pt(ym, -depth - 0.06, peak_z)
    mesh.face('lead', [fl, fr, fp])
    mesh.face('lead', [br, bl, bp])
    mesh.quad('zinc', fl, fp, bp, bl)
    mesh.quad('zinc', fp, fr, br, bp)

    return (u0, u1, frac_sill, frac_head)


def _add_sloped_band_with_cutouts(
    mesh: ArchMesh,
    a0: tuple[float, float],
    b0: tuple[float, float],
    a1: tuple[float, float],
    b1: tuple[float, float],
    z0: float,
    z1: float,
    w_edge: _Wall,
    cutouts: list[tuple[float, float, float, float]],
    mat: str = 'slate_dark',
) -> None:
    """Build a planar mansard slope quad, cleanly split around any dormer cutouts."""
    if not cutouts:
        mesh.quad(mat, (*a0, z0), (*b0, z0), (*b1, z1), (*a1, z1))
        return

    # Parameterize slope edges by u along w_edge
    u_a0 = (a0[0] - w_edge.ox) * w_edge.dx + (a0[1] - w_edge.oy) * w_edge.dy
    u_b0 = (b0[0] - w_edge.ox) * w_edge.dx + (b0[1] - w_edge.oy) * w_edge.dy
    u_a1 = (a1[0] - w_edge.ox) * w_edge.dx + (a1[1] - w_edge.oy) * w_edge.dy
    u_b1 = (b1[0] - w_edge.ox) * w_edge.dx + (b1[1] - w_edge.oy) * w_edge.dy

    def pt_slope(u: float, frac: float) -> tuple[float, float, float]:
        # Linear interpolation between bottom and top edges at given u and slope fraction
        s0 = (u - u_a0) / (u_b0 - u_a0)
        s1 = (u - u_a1) / (u_b1 - u_a1)
        xb = a0[0] + (b0[0] - a0[0]) * s0
        yb = a0[1] + (b0[1] - a0[1]) * s0
        xt = a1[0] + (b1[0] - a1[0]) * s1
        yt = a1[1] + (b1[1] - a1[1]) * s1
        return (
            xb + (xt - xb) * frac,
            yb + (yt - yb) * frac,
            z0 + (z1 - z0) * frac,
        )

    # All dormers share the same frac_sill and frac_head; emit bottom strip, side piers, top strip
    cutouts_sorted = sorted(cutouts, key=lambda c: c[0])
    f_lo = cutouts_sorted[0][2]
    f_hi = cutouts_sorted[0][3]

    # Bottom continuous slate strip below dormers
    bl0 = (*a0, z0)
    br0 = (*b0, z0)
    bl1 = (a0[0] + (a1[0] - a0[0]) * f_lo, a0[1] + (a1[1] - a0[1]) * f_lo, z0 + (z1 - z0) * f_lo)
    br1 = (b0[0] + (b1[0] - b0[0]) * f_lo, b0[1] + (b1[1] - b0[1]) * f_lo, z0 + (z1 - z0) * f_lo)
    mesh.quad(mat, bl0, br0, br1, bl1)

    # Top continuous slate strip above dormers (if any)
    tl0 = (a0[0] + (a1[0] - a0[0]) * f_hi, a0[1] + (a1[1] - a0[1]) * f_hi, z0 + (z1 - z0) * f_hi)
    tr0 = (b0[0] + (b1[0] - b0[0]) * f_hi, b0[1] + (b1[1] - b0[1]) * f_hi, z0 + (z1 - z0) * f_hi)
    tl1 = (*a1, z1)
    tr1 = (*b1, z1)
    if 1.0 - f_hi > 1e-4:
        mesh.quad(mat, tl0, tr0, tr1, tl1)

    # Middle band pierced by dormer cutouts
    p_cur_lo = bl1
    p_cur_hi = tl0
    for u0, u1, _, _ in cutouts_sorted:
        p0_lo = pt_slope(u0, f_lo)
        p0_hi = pt_slope(u0, f_hi)
        mesh.quad(mat, p_cur_lo, p0_lo, p0_hi, p_cur_hi)
        p_cur_lo = pt_slope(u1, f_lo)
        p_cur_hi = pt_slope(u1, f_hi)
    mesh.quad(mat, p_cur_lo, br1, tr0, p_cur_hi)


def _add_skylight(
    mesh: ArchMesh,
    cx: float,
    cy: float,
    z_deck: float,
    length: float,
    width: float,
    height: float,
    ang: float,
) -> None:
    """Victorian hipped glazed rooflight lantern on the flat lead roof deck."""
    curb_h = 0.16
    mesh.block('lead', cx, cy, z_deck, length, width, curb_h, ang)
    c, s = cos(ang), sin(ang)
    hl, hw = length * 0.45, width * 0.45
    rl, rw = length * 0.22, width * 0.04
    z0, z1 = z_deck + curb_h, z_deck + height

    def pt(u: float, v: float, z: float) -> tuple[float, float, float]:
        return (cx + u * c - v * s, cy + u * s + v * c, z)

    b0, b1, b2, b3 = pt(-hl, -hw, z0), pt(hl, -hw, z0), pt(hl, hw, z0), pt(-hl, hw, z0)
    t0, t1, t2, t3 = pt(-rl, -rw, z1), pt(rl, -rw, z1), pt(rl, rw, z1), pt(-rl, rw, z1)
    mesh.quad('skylight', b0, b1, t1, t0)
    mesh.quad('skylight', b1, b2, t2, t1)
    mesh.quad('skylight', b2, b3, t3, t2)
    mesh.quad('skylight', b3, b0, t0, t3)
    mesh.quad('lead', t0, t1, t2, t3)
    # Ridge capping bar
    mesh.block('iron', cx, cy, z1 - 0.02, rl * 2.1, 0.07, 0.06, ang)


def build_refined(spec: dict) -> list:
    """Build the refined 3D architectural mesh for 26 Wellington Street (OSM 196657758)."""
    mesh = ArchMesh(spec['label'])
    lot = spec['polygons'][0]
    ext = lot['exterior'][:-1]
    edges = lot['edges']
    pts = np.asarray(ext, dtype=float)
    n_edges = len(ext)

    # Precompute edge objects and unit outward normals
    walls = [_Wall(mesh, ext[i], ext[(i + 1) % n_edges]) for i in range(n_edges)]
    normals = np.asarray([[w.nx, w.ny] for w in walls], dtype=float)

    # Vertical datums calibrated to:
    # z_ground_min=17.76, z_ground_max=18.05, lidar_p50=33.41, lidar_p75=33.59, lidar_p95=34.33
    # Harmonized with south neighbor #64 (24 Wellington St) along the uniform Beazley terrace.
    z_base = float(spec['z_ground_min']) - 1.50   # 16.26 m
    z_f1 = 21.90                                  # Ground shopfront entablature top
    z_f2 = 25.54                                  # First-floor top (aligned with #64)
    z_f3 = 28.94                                  # Second-floor top (aligned with #64)
    z_cornice_bot = 31.46                         # Crowning classical cornice soffit
    z_cornice_top = 31.94                         # Parapet base
    z_parapet_top = 32.42                         # Street parapet coping top
    z_gutter = 31.98                              # Lead box gutter behind street parapet
    z_roof_deck = 33.55                           # Flat lead roof deck (between p50=33.41 and p75=33.59)
    z_party_coping = 33.77                        # Low flush brick firebreak parapet on party walls
    z_chimney_top = float(spec['lidar_p95'])      # 34.33 m (terracotta pot rims)

    # 0. Watertight downward-facing foundation base cap at z_base
    footprint = sh.orient_polygons(Polygon(ext))
    for tri in sh.constrained_delaunay_triangles(footprint).geoms:
        ring = sh.orient_polygons(tri, exterior_cw=True).exterior
        mesh.face('granite_dark', [(x, y, z_base) for x, y in list(ring.coords)[:-1]])

    # Precompute mitered roof rings so party-wall gables match the parapet, gutter & mansard slope exactly
    d_par_in = [0.28, 0.28, 0.0, 0.0, 0.28, 0.28]
    d_toe = [0.52, 0.52, 0.0, 0.0, 0.52, 0.52]
    d_top = [1.50, 1.10, 0.0, 0.0, 1.45, 1.52]
    r_out = pts
    r_par = _miter_ring(pts, normals, d_par_in)
    r_toe = _miter_ring(pts, normals, d_toe)
    r_top = _miter_ring(pts, normals, d_top)

    # 1. Clean flush party walls (Edges 2 and 3) terminating along the exact roof & parapet profile
    for idx in (2, 3):
        w = walls[idx]
        w.panel('granite_dark', 0.0, w.length, z_base, z_f1)
        w.panel('stock', 0.0, w.length, z_f1, z_gutter)
    # Edge 2 (P[2] -> P[3]): parapet end -> gutter -> mansard gable -> deck firebreak
    mesh.quad('stock', (*r_out[2], z_gutter), (*r_par[2], z_gutter),
              (*r_par[2], z_parapet_top), (*r_out[2], z_parapet_top))
    mesh.face('stock', [(*r_toe[2], z_gutter), (*r_top[2], z_gutter), (*r_top[2], z_roof_deck)])
    mesh.quad('stock', (*r_top[2], z_gutter), (*r_top[3], z_gutter),
              (*r_top[3], z_party_coping), (*r_top[2], z_party_coping))
    # Edge 3 (P[3] -> P[4]): deck firebreak -> mansard gable -> gutter -> parapet end
    mesh.quad('stock', (*r_top[3], z_gutter), (*r_top[4], z_gutter),
              (*r_top[4], z_party_coping), (*r_top[3], z_party_coping))
    mesh.face('stock', [(*r_top[4], z_gutter), (*r_toe[4], z_gutter), (*r_top[4], z_roof_deck)])
    mesh.quad('stock', (*r_par[4], z_gutter), (*r_out[4], z_gutter),
              (*r_out[4], z_parapet_top), (*r_par[4], z_parapet_top))

    # 2. Ground-floor period shopfronts & recessed corner entrance
    # Edge 5 (p5->p0) + Edge 0 (p0->p1): splayed corner entrance for Plume
    z_corner_grade = 0.5 * (edges[5]['z_ground_1'] + edges[0]['z_ground_0'])
    z_shop_head = z_f1 - 0.92  # 20.98 m
    z_transom = z_shop_head - 0.54

    _add_corner_entrance(
        mesh, ext[5], ext[0], ext[1],
        z_base=z_base, z_grade=z_corner_grade, z_head=z_shop_head, z_f1=z_f1,
    )

    # Edge 1 (Wellington Street, length 9.676 m):
    # Plume (u = 0.0 .. 6.04 m) + Cafe 26 (u = 6.04 .. 9.676 m)
    w_well = walls[1]
    e_well = edges[1]
    def well_grade(u: float) -> float:
        return e_well['z_ground_0'] + (e_well['z_ground_1'] - e_well['z_ground_0']) * (u / w_well.length)

    u_split = 6.04
    # Plume Wellington frontage: 2 wide multi-pane display bays
    p_bays = [(0.34, 2.86), (3.16, 5.72)]
    p_pilasters = [0.16, 3.01, 5.88]
    # Pierced dark backing surround along Plume frontage
    for a, b in ((0.0, 0.34), (2.86, 3.16), (5.72, u_split)):
        w_well.panel('granite_dark', a, b, z_base, well_grade(0.5 * (a + b)) + 0.14)
        w_well.panel('shopfront_dark', a, b, well_grade(0.5 * (a + b)) + 0.14, z_shop_head)
    for u0, u1 in p_bays:
        g_mid = well_grade(0.5 * (u0 + u1))
        _add_shop_display_bay(
            w_well, u0, u1, z_base, g_mid, g_mid + 0.88, z_shop_head, z_transom,
            paint='shopfront_dark', panel_m='timber_dark', glass_m='window_warm', cols=3,
        )
    for up in p_pilasters:
        _add_pilaster(w_well, up, well_grade(up) + 0.14, z_shop_head, 'shopfront_dark', width=0.24)
    _add_shop_fascia(w_well, 0.0, u_split, z_shop_head, z_f1, 'shopfront_dark', accent='gold', cornice_m='trim')

    # Cafe 26 Wellington frontage (u = 6.04 .. 9.676 m): warm umber/cream period cafe front
    c_disp = (6.30, 8.22)
    c_door = (8.50, 9.42)
    c_pilasters = [6.16, 8.36, w_well.length - 0.14]
    for a, b in ((u_split, c_disp[0]), (c_disp[1], c_door[0]), (c_door[1], w_well.length)):
        w_well.panel('granite_dark', a, b, z_base, well_grade(0.5 * (a + b)) + 0.14)
        w_well.panel('umber', a, b, well_grade(0.5 * (a + b)) + 0.14, z_shop_head)
    g_cdisp = well_grade(0.5 * (c_disp[0] + c_disp[1]))
    _add_shop_display_bay(
        w_well, c_disp[0], c_disp[1], z_base, g_cdisp, g_cdisp + 0.86, z_shop_head, z_transom,
        paint='umber', panel_m='render_cream', glass_m='window_warm', cols=2,
    )
    g_cdoor = well_grade(0.5 * (c_door[0] + c_door[1]))
    _add_shop_door_bay(
        w_well, c_door[0], c_door[1], z_base, g_cdoor + 0.16, z_shop_head, z_transom,
        paint='umber', door_m='timber_dark', is_residential=False,
    )
    for up in c_pilasters:
        _add_pilaster(w_well, up, well_grade(up) + 0.14, z_shop_head, 'umber', width=0.22)
    # Stop Cafe 26 cornice 0.04 m short of party wall #64
    _add_shop_fascia(w_well, u_split, w_well.length - 0.04, z_shop_head, z_f1, 'umber', accent='bronze', cornice_m='stone_warm')
    w_well.panel('umber', w_well.length - 0.04, w_well.length, z_shop_head, z_f1)

    # Edge 4 (Tavistock Street, length 5.662 m):
    # East bay (u = 0.24 .. 1.20): upper-floor Georgian front door; West bays: 2 Plume return windows
    w_tav = walls[4]
    e_tav = edges[4]
    def tav_grade(u: float) -> float:
        return e_tav['z_ground_0'] + (e_tav['z_ground_1'] - e_tav['z_ground_0']) * (u / w_tav.length)

    t_door = (0.26, 1.18)
    t_bays = [(1.50, 3.36), (3.64, 5.40)]
    t_pilasters = [0.14, 1.34, 3.50, w_tav.length - 0.14]
    for a, b in ((0.0, t_door[0]), (t_door[1], t_bays[0][0]), (t_bays[0][1], t_bays[1][0]), (t_bays[1][1], w_tav.length)):
        w_tav.panel('granite_dark', a, b, z_base, tav_grade(0.5 * (a + b)) + 0.14)
        w_tav.panel('shopfront_dark', a, b, tav_grade(0.5 * (a + b)) + 0.14, z_shop_head)
    g_tdoor = tav_grade(0.5 * (t_door[0] + t_door[1]))
    _add_shop_door_bay(
        w_tav, t_door[0], t_door[1], z_base, g_tdoor + 0.16, z_shop_head, z_transom,
        paint='shopfront_dark', door_m='timber_dark', is_residential=True,
    )
    for u0, u1 in t_bays:
        g_mid = tav_grade(0.5 * (u0 + u1))
        _add_shop_display_bay(
            w_tav, u0, u1, z_base, g_mid, g_mid + 0.88, z_shop_head, z_transom,
            paint='shopfront_dark', panel_m='timber_dark', glass_m='window_warm', cols=2,
        )
    for up in t_pilasters:
        _add_pilaster(w_tav, up, tav_grade(up) + 0.14, z_shop_head, 'shopfront_dark', width=0.22)
    # Start fascia/cornice 0.04 m clear of party wall #68
    w_tav.panel('shopfront_dark', 0.0, 0.04, z_shop_head, z_f1)
    _add_shop_fascia(w_tav, 0.04, w_tav.length, z_shop_head, z_f1, 'shopfront_dark', accent='gold', cornice_m='trim')

    # 3. Upper three London stock brick storeys on street elevations
    # Wellington Street: 4 bays; Tavistock Street: 2 bays; Splayed corner: dressed brick piers
    street_bays = {
        1: [1.34, 3.68, 6.02, 8.36],
        4: [1.62, 4.04],
    }
    storey_specs = [
        # (z_lo, z_hi, z_sill, z_head, win_w, cols, rows_top, rows_bot, glass_top, glass_bot, guard, keystone)
        (z_f1, z_f2, 22.34, 24.94, 1.20, 3, 2, 2, 'glass', 'window_warm', True, True),
        (z_f2, z_f3, 26.02, 28.34, 1.16, 3, 2, 2, 'glass', 'pane', False, True),
        (z_f3, z_cornice_top, 29.38, 31.14, 1.12, 3, 1, 2, 'glass', 'pane', False, False),
    ]

    for idx in (1, 4):
        w = walls[idx]
        bays = street_bays[idx]
        for z_lo, z_hi, z_sill, z_head, ww, cols, rt, rb, gt, gb, guard, keystone in storey_specs:
            ops = [(uc - 0.5 * ww, uc + 0.5 * ww, z_sill, z_head) for uc in bays]
            _add_pierced_wall(w, 'stock', z_lo, z_hi, ops)
            for u0, u1, oz0, oz1 in ops:
                w.sash(u0, u1, oz0, oz1, cols=cols, rows_top=rt, rows_bot=rb, glass_top=gt, glass_bot=gb)
                w.box('trim', u0 - 0.10, u1 + 0.10, -0.02, 0.36 if guard else 0.14, oz0 - 0.13, oz0 + 0.015)
                if guard:
                    w.juliet_guard(u0, u1, oz0)
                w.jack_arch(u0, u1, oz1, keystone=keystone)

        # String courses, crowning dentilled cornice & street parapet
        u_start = 0.04 if idx == 4 else 0.0
        u_end = w.length - 0.04 if idx == 1 else w.length
        for z_band in (25.44, 28.86):
            w.course('trim', u_start, u_end, z_band, [
                (0.0, 0.0), (0.09, 0.0), (0.13, 0.05), (0.13, 0.13), (0.0, 0.15),
            ])
        # Crowning classical stone cornice with dentils
        w.course('stone_warm', u_start, u_end, z_cornice_bot, [
            (0.0, 0.0), (0.11, 0.0), (0.15, 0.09), (0.17, 0.22),
            (0.34, 0.24), (0.38, 0.34), (0.38, 0.44), (0.0, 0.48),
        ])
        n_dent = max(4, int((u_end - u_start) / 0.34))
        for k in range(n_dent):
            ud = u_start + (u_end - u_start) * (k + 0.5) / n_dent
            w.box('trim', ud - 0.065, ud + 0.065, 0.09, 0.24, z_cornice_bot + 0.10, z_cornice_bot + 0.22)
        # Brick parapet & Portland stone coping
        w.panel('stock', 0.0, w.length, z_cornice_top, z_parapet_top - 0.10)
        w.panel('trim', 0.0, w.length, z_parapet_top - 0.10, z_parapet_top)
        w.course('trim', u_start, u_end, z_parapet_top - 0.10, [
            (0.0, 0.0), (0.09, 0.0), (0.09, 0.075), (0.0, 0.10),
        ])

    # Splayed corner upper walls (Edges 5 and 0): dressed London stock brick with wrapped bands & quoins
    for idx in (5, 0):
        w = walls[idx]
        w.panel('stock', 0.0, w.length, z_f1, z_parapet_top - 0.10)
        w.panel('trim', 0.0, w.length, z_parapet_top - 0.10, z_parapet_top)
        # Subtle stone corner quoins on the upper floors for corner articulation
        for zq in np.arange(z_f1 + 0.20, z_cornice_bot - 0.35, 0.56):
            w.box('stone_warm', 0.06, w.length - 0.06, 0.0, 0.025, float(zq), float(zq) + 0.26)
        for z_band in (25.44, 28.86):
            w.course('trim', 0.0, w.length, z_band, [
                (0.0, 0.0), (0.09, 0.0), (0.13, 0.05), (0.13, 0.13), (0.0, 0.15),
            ])
        w.course('stone_warm', 0.0, w.length, z_cornice_bot, [
            (0.0, 0.0), (0.11, 0.0), (0.15, 0.09), (0.17, 0.22),
            (0.34, 0.24), (0.38, 0.34), (0.38, 0.44), (0.0, 0.48),
        ])
        w.course('trim', 0.0, w.length, z_parapet_top - 0.10, [
            (0.0, 0.0), (0.09, 0.0), (0.09, 0.075), (0.0, 0.10),
        ])

    # Cast-iron rainwater downpipe tucked inside the south edge of Wellington Street
    rx, ry = w_well.xy(w_well.length - 0.12, 0.065)
    mesh.cylinder('iron', rx, ry, well_grade(w_well.length - 0.12), 0.045, 0.045, z_cornice_bot - well_grade(w_well.length - 0.12), 8)
    w_well.box('iron', w_well.length - 0.24, w_well.length - 0.05, 0.0, 0.16, z_cornice_bot - 0.26, z_cornice_bot - 0.02)

    # 4. Exact mitered mansard roof, parapet gutter, dormers & flat lead roof deck
    # Street parapet top coping, inner parapet drop, and lead box gutter (Edges 4, 5, 0, 1)
    for i in (4, 5, 0, 1):
        jn = (i + 1) % n_edges
        # Parapet top cap
        mesh.quad('trim', (*r_out[i], z_parapet_top), (*r_out[jn], z_parapet_top),
                  (*r_par[jn], z_parapet_top), (*r_par[i], z_parapet_top))
        # Inner parapet wall dropping to lead gutter
        mesh.quad('stock', (*r_par[i], z_parapet_top), (*r_par[jn], z_parapet_top),
                  (*r_par[jn], z_gutter), (*r_par[i], z_gutter))
        # Flat lead gutter floor
        mesh.quad('lead', (*r_par[i], z_gutter), (*r_par[jn], z_gutter),
                  (*r_toe[jn], z_gutter), (*r_toe[i], z_gutter))

    # Dormers cut into the Wellington Street (3) and Tavistock Street (2) mansard slopes
    z_dorm_sill = 32.28
    z_dorm_head = 33.48
    dormer_cutouts: dict[int, list[tuple[float, float, float, float]]] = {1: [], 4: []}
    for uc in (2.25, 5.10, 7.95):
        dormer_cutouts[1].append(_add_dormer_in_slope(
            mesh, walls[1], uc, width=1.14,
            d_toe=d_toe[1], z_toe=z_gutter, d_top=d_top[1], z_top=z_roof_deck,
            z_sill=z_dorm_sill, z_head=z_dorm_head,
        ))
    for uc in (1.55, 3.65):
        dormer_cutouts[4].append(_add_dormer_in_slope(
            mesh, walls[4], uc, width=1.04,
            d_toe=d_toe[4], z_toe=z_gutter, d_top=d_top[4], z_top=z_roof_deck,
            z_sill=z_dorm_sill, z_head=z_dorm_head,
        ))

    # Sloped dark Welsh slate mansard faces (Edges 4, 5, 0, 1)
    for i in (4, 5, 0, 1):
        jn = (i + 1) % n_edges
        _add_sloped_band_with_cutouts(
            mesh, tuple(r_toe[i]), tuple(r_toe[jn]), tuple(r_top[i]), tuple(r_top[jn]),
            z_gutter, z_roof_deck, walls[i], dormer_cutouts.get(i, []), mat='slate_dark',
        )

    # Flat lead roof deck capping r_top at z_roof_deck
    deck_poly = sh.orient_polygons(Polygon(r_top))
    mesh.cap_polygon('lead', deck_poly, z_roof_deck)

    # Flush party-wall firebreak parapets along Edges 2 and 3 (extending inward only, never outward)
    d_fire = [1.50, 1.10, 0.24, 0.24, 1.45, 1.52]
    r_fire = _miter_ring(pts, normals, d_fire)
    for i in (2, 3):
        jn = (i + 1) % n_edges
        # Top coping of firebreak parapet
        mesh.quad('stone_dark', (*r_top[i], z_party_coping), (*r_top[jn], z_party_coping),
                  (*r_fire[jn], z_party_coping), (*r_fire[i], z_party_coping))
        # Inner face dropping to lead roof deck
        mesh.quad('lead', (*r_fire[i], z_party_coping), (*r_fire[jn], z_party_coping),
                  (*r_fire[jn], z_roof_deck), (*r_fire[i], z_roof_deck))
    # Close the two small exposed end-caps where the firebreak meets the street mansard edges
    # At P[2] (between Edge 1 and Edge 2): r_top[2] -> r_fire[2]
    mesh.quad('lead', (*r_top[2], z_roof_deck), (*r_fire[2], z_roof_deck),
              (*r_fire[2], z_party_coping), (*r_top[2], z_party_coping))
    # At P[4] (between Edge 3 and Edge 4): r_fire[4] -> r_top[4]
    mesh.quad('lead', (*r_fire[4], z_roof_deck), (*r_top[4], z_roof_deck),
              (*r_top[4], z_party_coping), (*r_fire[4], z_party_coping))

    # 5. Roof furniture: standing-seam zinc ribs, glazed skylight lantern & party-wall chimney stacks
    roof_ang = atan2(walls[1].dy, walls[1].dx)
    rc = deck_poly.centroid
    _add_skylight(mesh, float(rc.x), float(rc.y), z_roof_deck, length=2.10, width=1.35, height=0.48, ang=roof_ang)

    # Standing-seam zinc ribs along the lead deck (clipped inside deck_poly)
    w_party3 = walls[3]
    for u_rib in (1.4, 2.8, 4.2, 5.6, 7.0, 8.0):
        p_a = w_party3.xy(u_rib, -0.35)
        p_b = w_party3.xy(u_rib, -2.8)
        seg = sh.LineString([p_a, p_b]).intersection(deck_poly.buffer(-0.20))
        if not seg.is_empty and seg.geom_type == 'LineString' and seg.length > 0.6:
            c0, c1 = seg.coords[0], seg.coords[-1]
            wr = _Wall(mesh, c0, c1)
            wr.box('zinc', 0.0, wr.length, -0.02, 0.02, z_roof_deck, z_roof_deck + 0.045)

    # Two London stock brick chimney stacks tucked cleanly inside east party wall (Edge 3)
    # Matching the LiDAR high returns (34.2-34.6 m) along the east party line
    ang_p3 = atan2(w_party3.dy, w_party3.dx)
    for u_ch, length_ch, n_pots in ((1.65, 1.50, 3), (5.60, 1.85, 4)):
        cx_ch, cy_ch = w_party3.xy(u_ch, -0.52)
        h_body = z_chimney_top - z_roof_deck - 0.62
        mesh.block('stock', cx_ch, cy_ch, z_roof_deck - 0.05, length_ch, 0.68, h_body + 0.05, ang_p3)
        mesh.block('brick', cx_ch, cy_ch, z_roof_deck + h_body, length_ch + 0.08, 0.76, 0.10, ang_p3)
        mesh.block('trim', cx_ch, cy_ch, z_roof_deck + h_body + 0.10, length_ch + 0.14, 0.82, 0.12, ang_p3)
        c3, s3 = cos(ang_p3), sin(ang_p3)
        for k in range(n_pots):
            du = (-0.5 + (k + 0.5) / n_pots) * (length_ch * 0.72)
            px, py = cx_ch + du * c3, cy_ch + du * s3
            mesh.cylinder('terracotta', px, py, z_roof_deck + h_body + 0.22, 0.12, 0.095, 0.34, 9)
            mesh.cylinder('terracotta_glazed', px, py, z_chimney_top - 0.06, 0.11, 0.115, 0.06, 9, top_m='umber')

    return mesh.to_payload()