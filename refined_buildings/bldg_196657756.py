"""The paired Tavistock Street houses, one OSM outline, two double-pile roofs.

Survey of London, vol. 36, 'The former York Street', pp. 196-199:
https://www.british-history.ac.uk/survey-london/vol36/pp196-199
https://www.english-heritage.org.uk/visit/blue-plaques/thomas-de-quincey/

The three-light elevations, attic arches, shop divisions and iron guards follow
that account, not a claim about current tenants. The second shop's layout,
colours, joinery and rear openings are inferred. Roof breaks and the two low
rear roofs are fitted to the 1 m surface in street-local coordinates.
"""
from math import atan2, cos, hypot, pi, sin, sqrt

import shapely as sh

from refined_buildings.common import ArchMesh


def _rect(a, b, lo, hi):
    return [(a, lo), (b, lo), (b, hi), (a, hi)]


class _Front:
    """CCW edge; section coordinates are (along, height), positive depth out."""

    def __init__(self, mesh, start, end):
        self.mesh = mesh
        self.x, self.y = start
        dx, dy = end[0] - self.x, end[1] - self.y
        self.length = hypot(dx, dy)
        self.dx, self.dy = dx / self.length, dy / self.length
        self.axes = (self.x, self.y, self.dx, self.dy, self.dy, -self.dx)

    def p(self, u, z, d=0):
        return (self.x + u*self.dx + d*self.dy, self.y + u*self.dy - d*self.dx, z)

    def uv(self, point):
        x, y = point[0] - self.x, point[1] - self.y
        return (x*self.dx + y*self.dy, y*self.dx - x*self.dy)

    def face(self, mat, loop, d=0):
        self.mesh.face(mat, [self.p(u, z, d) for u, z in loop])

    def wall(self, mat, lo, hi, holes=()):
        outline = _rect(0, self.length, lo, hi)
        if not holes:
            self.face(mat, outline)
            return
        panel = sh.Polygon(outline, holes)
        for t in sh.constrained_delaunay_triangles(panel).geoms:
            self.face(mat, list(sh.orient_polygons(t).exterior.coords)[:-1])

    def join(self, mat, loop, d0, d1, inner=None, skip_floor=False):
        # Receding depth produces inward-facing jambs; advancing makes relief.
        inner = inner if inner is not None else loop
        for i in range(int(skip_floor), len(loop)):
            j = (i + 1) % len(loop)
            self.mesh.quad(mat, self.p(*loop[i], d0), self.p(*loop[j], d0),
                           self.p(*inner[j], d1), self.p(*inner[i], d1))

    def box(self, mat, a, b, lo, hi, back, front):
        self.mesh.box_local(mat, *self.axes, a, b, back, front, lo, hi)

    def mould(self, mat, a, b, z, profile):
        """Sweep the visible section of a sill, cornice or abacus along u."""
        left = [self.p(a, z+h, d) for d, h in profile]
        right = [self.p(b, z+h, d) for d, h in profile]
        for i in range(1, len(left)):
            self.mesh.quad(mat, left[i-1], right[i-1], right[i], left[i])
        self.mesh.face(mat, left)
        self.mesh.face(mat, right[::-1])


def _head(c, half, z, rise):
    if not rise:
        return [(c+half, z), (c-half, z)]
    radius = (half**2 + rise**2) / (2*rise)
    return [(c+x, z + rise + sqrt(radius**2 - x*x) - radius)
            for x in (half*i/4 for i in range(4, -5, -1))]


def _arch(w, c, half, spring, rise):
    # The shallow segmental heads follow the opening, not a straight lintel
    # superimposed on an arch. Flat arches use splayed gauged brick ends.
    if rise:
        low = _head(c, half, spring, rise)
        high = _head(c, half+.112, spring+.19, rise)
    else:
        low = [(c+half*(1-2*i/7), spring) for i in range(8)]
        high = [(c+(half+.112)*(1-2*i/7), spring+.19) for i in range(8)]
    for i in range(1, len(low)):
        # Top edges run from right to left; slightly projecting alternate bricks.
        brick = [low[i], low[i-1], high[i-1], high[i]]
        d = .021 if i % 2 else .014
        w.face('sand' if i % 2 else 'stock', brick, d)
        for k in range(4):
            shared = (k == 1 and i > 1) or (k == 3 and i < len(low)-1)
            if shared and i % 2 == 0:
                continue
            a, b = brick[k], brick[(k+1) % 4]
            back = .014 if shared else 0
            w.mesh.quad('stock', w.p(*a, back), w.p(*b, back), w.p(*b, d), w.p(*a, d))


def _guards(w, c, half, z):
    """A small cast-iron screen of pointed lights on the eastern attic sills."""
    left, right = c-half-.025, c+half+.025
    pitch = (right-left)/5
    for h in (.065, .458):
        w.box('iron', left-.025, right+.025, z+h, z+h+.032, .112, .163)
    for j in range(6):
        u = left + j*pitch
        w.box('iron', u-.012, u+.012, z-.016, z+.473, .123, .149)
        if j in (0, 5):
            w.box('iron', u-.017, u+.017, z+.402, z+.435, -.018, .141)
        if j < 5:
            # One swept ogive per light, with a single mitre at the crown.
            ogee = [(u+pitch*t, z+h) for t, h in (
                (.019, .24), (.11, .24), (.165, .323), (.318, .389), (.5, .437),
                (.682, .389), (.835, .323), (.89, .24), (.981, .24), (.924, .343),
                (.762, .406), (.5, .469), (.238, .406), (.076, .343))]
            w.join('iron', ogee, .126, .145)
            w.face('iron', ogee, .145)
            w.face('iron', ogee[::-1], .126)


def _sash(w, c, width, sill, spring, glass='pane', attic=False, guard=False, rear=False):
    half = width*.5
    rise = .128 if attic else 0
    opening = [(c-half, sill), (c+half, sill)] + _head(c, half, spring, rise)
    lights = [(c-half+.068, sill+.074), (c+half-.068, sill+.074)] + _head(
        c, half-.068, spring-.071, rise*(half-.068)/half)
    frame = 'trim' if rear else 'ivory'
    w.join('stone_dark' if rear else 'render_cream', opening, 0, -.112)
    w.join(frame, opening, -.112, -.124, lights)
    w.join(frame, lights, -.124, -.188)
    w.face(glass, lights, -.188)
    lo, hi = sill+.074, spring-.071
    mid = (lo+hi)/2 + rise*.35
    # Separate meeting rail and slender glazing bars stand proud of the glass.
    a, b = lights[0][0], lights[1][0]
    w.box(frame, a, b, mid-.031, mid+.031, -.194, -.116)
    if not attic and hi-lo > 1.34:
        for z in ((lo+mid)/2, (hi+mid)/2):
            w.box(frame, a, b, z-.013, z+.013, -.192, -.147)
    n = 2 if rear else 3
    for k in range(1, n):
        u = a+(b-a)*k/n
        w.box(frame, u-.013, u+.013, lo, hi+rise*.88, -.196, -.151)
    w.mould('trim', c-half-.068, c+half+.068, sill,
            [(-.01, -.123), (.085, -.123), (.158, -.085), (.158, -.018), (0, 0)])
    if rear:
        w.box('stone_dark', c-half-.065, c+half+.065, spring+.009, spring+.125, -.014, .025)
    else:
        _arch(w, c, half, spring, rise)
    if guard:
        _guards(w, c, half, sill)
    return opening


def _field(w, mat, a, b, lo, hi, d):
    outer = _rect(a, b, lo, hi)
    inner = _rect(a+.038, b-.038, lo+.038, hi-.038)
    w.join(mat, outer, d, d+.025, inner)
    w.face(mat, inner, d+.025)


def _shop_bay(w, a, b, grade, kind, paint, east):
    c = (a+b)*.5
    sill = grade + .16
    display = kind == 'display'
    bottom = 18.62 if display else sill
    top, transom = 20.84, 20.36
    opening = _rect(a, b, bottom, top)
    depth = -.14 if display else (-.38 if kind == 'shop' else -.26)
    inside = _rect(a+.067, b-.067, bottom+.068, top-.063)
    w.join(paint, opening, 0, depth+.05, skip_floor=not display)
    w.join(paint, opening, depth+.05, depth+.024, inside)
    w.join(paint, inside, depth+.024, depth)
    a1, b1 = inside[0][0], inside[1][0]
    w.box(paint, a1, b1, transom-.036, transom+.04, depth-.012, depth+.062)
    if display:
        w.mould(paint, a-.025, b+.025, bottom,
                [(0, -.115), (.076, -.115), (.14, -.066), (.14, -.012), (0, 0)])
        _field(w, paint, a+.055, b-.055, 18.148, bottom-.158, 0)
        pane_lo = bottom+.068
    else:
        w.box('granite_dark', a-.022, b+.022, sill-.29, sill, depth-.04, .21)
        pane_lo = transom if kind == 'house' else sill+.62
        w.face(paint, _rect(a1, b1, bottom+.068, pane_lo), depth)
        if kind == 'house':
            for lo, hi in ((.14, .65), (.77, 1.59), (1.7, 2.10)):
                for left, right in ((a1+.044, c-.032), (c+.032, b1-.044)):
                    _field(w, paint, left, right, sill+lo, sill+hi, depth)
            w.box('gold', c-.125, c+.125, sill+.68, sill+.73, depth-.01, depth+.028)
        else:
            _field(w, paint, a1+.052, b1-.052, sill+.13, pane_lo-.067, depth)
            w.box('bronze', a1, b1, sill+.069, sill+.13, depth-.012, depth+.033)
            w.box(paint, a1, b1, pane_lo-.035, pane_lo+.035, depth-.024, depth+.041)
        handle = b1-.035 if east else a1+.035
        w.box('gold', handle-.018, handle+.018, sill+.87, sill+1.105, depth-.01, depth+.075)
    if pane_lo < transom:
        w.face('glass' if east else 'pane', _rect(a1, b1, pane_lo, transom), depth)
        rows = 4 if east else 2
        for j in range(1, rows):
            z = pane_lo+(transom-pane_lo)*j/rows
            w.box(paint, a1, b1, z-.016, z+.016, depth-.004, depth+.036)
    w.face('smoke' if display else 'window_warm', _rect(a1, b1, transom, top-.063), depth)
    cols = (4 if east else 3) if display else 2
    for i in range(1, cols):
        x = a1+(b1-a1)*i/cols
        w.box(paint, x-.018, x+.018, pane_lo, top-.063, depth-.008, depth+.031)
    return opening


def _tavistock(w, edge, base, parapet):
    length = w.length
    def grade(u):
        return edge['z_ground_0'] + (edge['z_ground_1']-edge['z_ground_0'])*u/length

    # Continuous granite foot, separate level thresholds on the falling pavement.
    w.wall('granite_dark', base, 17.99)
    posts = [.17, 1.36, 2.90, 4.08, 5.62, 7.21, 8.43, 10.02, length-.17]
    holes = []
    for i, kind in enumerate(('house', 'display', 'shop', 'display',
                              'display', 'shop', 'display', 'house')):
        l, r = posts[i], posts[i+1]
        paint = 'shopfront_dark' if i < 4 else 'timber_dark'
        holes.append(_shop_bay(w, l+.119, r-.119, grade((l+r)/2), kind, paint, i < 4))
    w.wall('timber_dark', 17.99, 21.48, holes)
    for i, u in enumerate(posts):
        paint = 'shopfront_dark' if i < 4 else 'timber_dark'
        foot = grade(u) + .34
        w.box('granite_dark', u-.143, u+.143, grade(u)-.32, foot, -.035, .178)
        w.box(paint, u-.107, u+.107, foot-.01, 20.72, -.02, .121)
        w.mould(paint, u-.142, u+.142, foot,
                [(0, 0), (.176, 0), (.176, .095), (.143, .147), (0, .147)])
        w.mould(paint, u-.161, u+.161, 20.655,
                [(0, 0), (.144, 0), (.144, .044), (.203, .131), (.212, .21), (0, .21)])
    for a, b, paint in ((.023, 5.616, 'shopfront_dark'), (5.624, length-.023, 'timber_dark')):
        w.mould(paint, a, b, 20.86,
                [(0, 0), (.18, 0), (.18, .075), (.127, .102), (.127, .388),
                 (.19, .415), (.19, .46), (.274, .522), (.274, .589), (0, .62)])
        w.box('bronze', a+.105, b-.105, 21.188, 21.209, .12, .143)
    # Three rows of six openings; the stone cornice is *below* the attic.
    holes = []
    for j, c in enumerate((1.09, 3.015, 4.76, 6.535, 8.43, 10.32)):
        for storey, (z, top, width) in enumerate(((21.99, 24.015, 1.12),
                                                 (25.035, 26.875, 1.08),
                                                 (27.99, 29.37, 1.055))):
            glass = ('pane', 'smoke', 'glass', 'pane')[(j + 2*storey) % 4]
            holes.append(_sash(w, c, width, z, top, glass, storey == 2, storey == 2 and j < 3))
    w.wall('stock', 21.48, parapet, holes)
    w.mould('render_cream', .015, length-.015, 27.252,
            [(0, 0), (.094, 0), (.094, .053), (.134, .09), (.134, .148),
             (.245, .21), (.245, .305), (.288, .327), (.288, .396), (0, .433)])
    w.mould('trim', .014, length-.014, parapet-.132,
            [(0, 0), (.066, 0), (.096, .048), (.096, .111), (0, .132)])
    # Stock-brick parapet tablet and ceramic roundel. The surveyed memorial
    # node projects to u=2.113; no speculative signage or pseudo-lettering.
    w.box('stone_dark', 5.13, 6.11, 29.955, 30.48, -.016, .047)
    _field(w, 'stone_warm', 5.155, 6.085, 29.978, 30.457, .047)
    def disc(r):
        return [(2.113+r*cos(i*pi/12), 23.29+r*sin(i*pi/12)) for i in range(24)]
    w.join('azure', disc(.262), 0, .042)
    w.join('ivory', disc(.262), .042, .051, disc(.242))
    w.face('azure', disc(.242), .051)


def _return(w, edge, base, roof, taller):
    """Only edges 3 and 5 open onto the two narrow service courts."""
    c = w.length*.5
    sill = (edge['z_ground_0'] + edge['z_ground_1'])*.5 + .16
    a, b = c-.436, c+.436
    door = _rect(a, b, sill, sill+2.18)
    w.join('brick_dark', door, 0, -.173, skip_floor=True)
    w.face('shopfront_dark', door, -.173)
    w.box('stone_dark', a-.02, b+.02, sill-.27, sill, -.194, .105)
    w.box('bronze', b-.118, b-.07, sill+.92, sill+1.025, -.18, -.113)
    for j in range(5):
        z = sill+1.52+j*.078
        w.box('slate', a+.14, b-.14, z, z+.037, -.177, -.13)
    holes = [door, _sash(w, c, .698, 21.64, 22.91, 'smoke', rear=True)]
    if taller:
        holes.append(_sash(w, c, .698, 24.76, 26.265, rear=True))
    w.wall('stone_dark', base, sill-.06)
    w.wall('stock', sill-.06, roof, holes)
    w.mould('lead', .035, w.length-.035, roof-.125,
            [(0, 0), (.061, 0), (.084, .105), (0, .125)])


def _annexe(w, pts, edges, base, hi, lo):
    """Step the annex down twice, retaining the diagonal notch beside #64."""
    mesh = w.mesh
    _, _, c, d, e, f, g, _ = pts
    _, depth = w.uv(c)
    back = w.p(w.uv(g)[0]*depth/w.uv(g)[1], 0, -depth)[:2]
    split = w.p(2.45, 0, -depth)[:2]
    t = (2.45-w.uv(e)[0]) / (w.uv(f)[0]-w.uv(e)[0])
    toe = (e[0]+(f[0]-e[0])*t, e[1]+(f[1]-e[1])*t)
    for start, end, roof in ((c, d, hi), (e, toe, hi), (toe, f, lo), (g, back, lo)):
        _Front(mesh, start, end).wall('stock', base, roof)
    _return(_Front(mesh, d, e), edges[3], base, hi, True)
    _return(_Front(mesh, f, g), edges[5], base, lo, False)
    # These three elevations begin at the lower adjoining roof, not at grade.
    step = _Front(mesh, toe, split)
    step.wall('stock', lo, hi, [_sash(step, u, .79, 24.825, 26.35, rear=True) for u in (1.16, 3.415)])
    stair = _Front(mesh, c, split)
    stair.wall('stock', hi, 30.34, [_sash(stair, stair.length*.5, .995, 28.055, 29.57, rear=True)])
    court = _Front(mesh, split, back)
    court.wall('stock', lo, 30.34, [_sash(court, u, .81, z, top, rear=True)
                                  for u in (.707, 1.985) for z, top in ((24.96, 26.63), (28.055, 29.57))])
    for roof, material, points in ((hi, 'lead', [c, d, e, toe, split]),
                                   (lo, 'felt', [split, toe, f, g, back])):
        poly = sh.Polygon(points)
        mesh.cap_polygon(material, poly, roof)
        flashing = poly.buffer(-.035, join_style=2).difference(poly.buffer(-.165, join_style=2))
        mesh.extrude_polygon_walls('lead', flashing, roof, roof+.132)
        mesh.cap_polygon('zinc', flashing, roof+.132)
    # Glazed laylight on the high landing and two kitchen cowls on the low roof.
    w.box('slate_dark', 3.21, 4.41, hi-.035, hi+.176, -13.69, -11.63)
    for j in range(3):
        v = 11.705 + j*.642
        w.box('skylight', 3.296, 4.324, hi+.16, hi+.212, -v-.592, -v)
    for u in (.47, 1.13):
        x, y, _ = w.p(u, lo, -13.48)
        mesh.cylinder('zinc', x, y, lo, .195, .16, .49, 10, top_m='iron')
        mesh.cylinder('lead', x, y, lo+.474, .197, .197, .077, 10, top_m='slate_dark')


def _folds(w, pts, base, spec, parapet):
    """Strip the two M roofs across the street normal; no nearest-point fans."""
    _, b, c, _, _, _, g, _ = pts
    mesh = w.mesh
    p50, p75, p95 = spec['lidar_p50'], spec['lidar_p75'], spec['lidar_p95']
    end_u, end_v = w.uv(c)
    # (distance behind facade, east height, west height, two surface finishes).
    # The high west crests are offset from the lower roof's box gutter and
    # rear ridge. Intermediate stations keep lead cheeks continuous at the step.
    rows = [(0, parapet, parapet, 'trim', 'trim'),
            (.31, parapet, parapet, 'stock', 'stock'),
            (.31, 30.38, 30.57, 'lead', 'lead'),
            (.71, 30.38, 30.57, 'slate_dark', 'slate_dark'),
            (2.85, p75, p95-.11, 'lead', 'lead'),
            (3.59, p75, p95-.11, 'slate', 'slate'),
            (5.39, 30.29, 31.30, 'lead', 'slate'),
            (5.77, 30.29, 30.91, 'slate_dark', 'lead'),
            (6.17, 30.594, 30.91, 'slate_dark', 'slate_dark'),
            (7.91, p75-.035, p95-.50, 'lead', 'slate_dark'),
            (8.39, p75-.035, p95-.16, 'slate', 'lead'),
            (8.97, 31.305, p95-.16, 'slate', 'slate'),
            (9.886, 30.34, p50, 'lead', 'lead'),
            (end_v, 30.34, p50, None, None)]
    left_slope = w.uv(g)[0]/w.uv(g)[1]
    right_slope = (w.uv(b)[0]-w.length)/w.uv(b)[1]
    def courses(row):
        v, east, west = row[:3]
        centre = 5.62 + (end_u-5.62)*v/end_v
        return (w.p(left_slope*v, east, -v), w.p(centre, east, -v),
                w.p(centre, west, -v), w.p(w.length+right_slope*v, west, -v))

    for r, s in zip(rows, rows[1:]):
        l, i, j, k = courses(r)
        ll, ii, jj, kk = courses(s)
        mesh.quad(r[3], l, i, ii, ll)
        mesh.quad(r[4], j, k, kk, jj)
        if r[0] == s[0]:
            continue
        if r[2] > r[1]:
            mesh.quad('lead', j, jj, ii, i)
        # Blank party gables terminate exactly at the pitches, including the
        # west cut next to #68 and east wall up to the start of #54's court.
        for p, q in ((k, kk), (ll, l)):
            mesh.quad('stock', (*p[:2], base), (*q[:2], base), q, p)
    # The rear party line falls away slightly from the last cross section.
    # Cap the residual triangle rather than stretching a non-planar quad.
    corner = courses(rows[-1])[-1]
    mesh.face('lead', [(*c, p50), corner, (*b, p50)])
    _Front(mesh, corner[:2], b).wall('stock', base, p50)
    _Front(mesh, b, c).wall('stock', base, p50)

    # Pairs of flashed roof lights follow the actual pitches into the box gutter.
    for u, row in ((2.56, 5), (8.06, 8)):
        v0, v1 = rows[row][0], rows[row+1][0]
        col = 1 if u < 5.5 else 2
        def light(x, v, dz):
            z = rows[row][col]+(rows[row+1][col]-rows[row][col])*(v-v0)/(v1-v0)
            return w.p(x, z+dz, -v)
        for width, margin, up, mat in ((.65, .4, .064, 'lead'), (.562, .49, .094, 'skylight'),
                                       (.021, .474, .119, 'zinc')):
            outline = _rect(u-width, u+width, v0+margin, v1-margin)
            lid = [light(x, v, up) for x, v in outline]
            mesh.face(mat, lid)
            for i, (x, v) in enumerate(outline):
                mesh.quad(mat, light(*outline[i-1], -.01), light(x, v, -.01), lid[i], lid[i-1])

    for u, v, top in ((5.455, 3.15, p95+.22), (5.20, 8.08, p95+.09), (10.91, 3.25, p95-.06)):
        x, y, _ = w.p(u, 0, -v)
        angle = atan2(w.dy, w.dx)+pi/2
        mesh.chimney_stack(x, y, p50-.71, l=1.54, w=.586, h=top-(p50-.71), ang=angle,
                           body_m='stock', cap_m='stone_dark', n_pots=3)
        for k in (-1, 0, 1):
            px, py, _ = w.p(u, 0, -v-k*.3696)
            mesh.cylinder('terracotta', px, py, top+.719, .114, .114, .083, 8, top_m='iron')


def build_refined(spec):
    mesh = ArchMesh(spec['label'])
    data = spec['polygons'][0]
    pts, edges = data['exterior'][:-1], data['edges']
    base = spec['z_ground_min'] - 1.5
    street = _Front(mesh, pts[7], pts[0])
    for tri in sh.constrained_delaunay_triangles(sh.Polygon(pts)).geoms:
        mesh.face('granite_dark', [(x, y, base) for x, y in list(sh.orient_polygons(tri).exterior.coords)[-2::-1]])
    parapet = 30.865
    _tavistock(street, edges[7], base, parapet)
    _annexe(street, pts, edges, base, 27.68, 23.63)
    _folds(street, pts, base, spec, parapet)
    return [spec['label'], mesh.v, mesh.f, mesh.material, mesh.palette]
