"""Aguamiel, Wellington Street. Model only the shop lot, not the strip to its right.

The Survey of London describes the uniform east-side group; the window counter
is recorded in The Infatuation. The joinery, colours and ornament are inferred.
https://www.british-history.ac.uk/survey-london/vol36/pp226-229
https://www.theinfatuation.com/london/reviews/aguamiel
"""
from math import dist

import shapely as sh
from shapely.affinity import scale, translate

from refined_buildings.common import ArchMesh


class _Wall:
    """Metres along a CCW edge, with positive depth facing the street."""

    def __init__(self, mesh, a, b):
        self.mesh = mesh
        self.length = dist(a, b)
        dx, dy = ((j - i) / self.length for i, j in zip(a, b))
        self.axes = (*a, dx, dy, dy, -dx)

    def xy(self, u, d):
        x, y, dx, dy, nx, ny = self.axes
        return x + u * dx + d * nx, y + u * dy + d * ny

    def point(self, u, d, z):
        return (*self.xy(u, d), z)

    def box(self, mat, l, r, back, front, low, high, top=None):
        self.mesh.box_local(mat, *self.axes, l, r, back, front, low, high, top)

    def rect(self, l, r, low, high, d):
        return [self.point(u, d, z) for u, z in ((l, low), (r, low), (r, high), (l, high))]

    def panel(self, mat, l, r, low, high, d=0):
        self.mesh.face(mat, self.rect(l, r, low, high, d))

    def surround(self, opening, layers):
        """Sweep the opening perimeter through reveals, architraves and beads."""
        l, r, low, high, d = opening
        ring = self.rect(*opening)
        for mat, inset, d in layers:
            l, r, low, high = l + inset, r - inset, low + inset, high - inset
            inner = self.rect(l, r, low, high, d)
            for i in range(4):
                self.mesh.quad(mat, ring[i - 1], ring[i], inner[i], inner[i - 1])
            ring = inner
        return l, r, low, high, d

    def course(self, mat, l, r, z, profile):
        """Continuous moulding section, from the soffit to its weathered top."""
        a, b = ([self.point(u, d, z + h) for d, h in profile] for u in (l, r))
        for i in range(1, len(a)):
            self.mesh.quad(mat, a[i - 1], b[i - 1], b[i], a[i])
        self.mesh.face(mat, a)
        self.mesh.face(mat, b[::-1])

    def relief(self, mat, poly, d0, d1):
        """Cast a sign or a gauged brick onto a vertical surface, leaving its back open."""
        for part in sh.get_parts(sh.orient_polygons(poly)):
            for ring in [part.exterior, *part.interiors]:
                pts = list(ring.coords)
                for (u, z), (v, h) in zip(pts, pts[1:]):
                    self.mesh.quad(mat, self.point(u, d0, z), self.point(v, d0, h),
                                   self.point(v, d1, h), self.point(u, d1, z))
            caps = [part] if part.equals(part.convex_hull) else sh.constrained_delaunay_triangles(part).geoms
            for cap in caps:
                ring = sh.orient_polygons(cap).exterior
                self.mesh.face(mat, [self.point(u, d1, z) for u, z in list(ring.coords)[:-1]])

    def light(self, opening, glass, frame, cols, rows=1):
        l, r, low, high, d = opening
        self.box(glass, l, r, d - .018, d, low, high)
        for i in range(1, cols):
            u = l + (r - l) * i / cols
            self.box(frame, u - .014, u + .014, d + .001, d + .026, low, high)
        for i in range(1, rows):
            z = low + (high - low) * i / rows
            self.box(frame, l, r, d + .002, d + .033, z - .014, z + .014)

    def sash(self, l, r, low, high, *, small=False, lining='stock'):
        # The upper sliding leaf runs outside the lower one. Neither has a wall behind it.
        d = -.06 if small else -.125
        l, r, low, high, d = self.surround((l, r, low, high, 0), [
            (lining, 0, d), ('ivory', .043, d)])
        mid = (low + high) / 2
        for z0, z1, depth, glass in ((low, mid, d - .053, 'pane'), (mid, high, d - .018, 'glass')):
            leaf = self.surround((l, r, z0, z1, d), [
                ('trim', .008, depth), ('ivory', .032, depth), ('trim', .012, depth - .023)])
            self.light(leaf, glass, 'ivory', 2 if small else 3, 1 if small else 2)


def _lettering(w, centre, z):
    # Simple raised monoline capitals, including a punched counter in each A.
    strokes = {
        'A': [[(0, 0), (.38, 1), (.76, 0)], [(.15, .37), (.61, .37)]],
        'G': [[(.72, .82), (.58, .96), (.22, .96), (.055, .78), (.055, .22),
               (.22, .05), (.58, .05), (.72, .19), (.72, .46), (.41, .46)]],
        'U': [[(.05, 1), (.05, .22), (.22, .05), (.54, .05), (.71, .22), (.71, 1)]],
        'M': [[(.045, 0), (.045, .975), (.42, .37), (.795, .975), (.795, 0)]],
        'I': [[(0, 1), (0, 0)]],
        'E': [[(.68, .95), (.05, .95), (.05, .05), (.68, .05)], [(.05, .51), (.55, .51)]],
        'L': [[(.05, 1), (.05, .05), (.67, .05)]],
    }
    letters = []
    for letter in 'AGUAMIEL':
        strokes_2d = [sh.LineString(path).buffer(.055, cap_style='flat', join_style='mitre')
                      for path in strokes[letter]]
        letters.append(sh.union_all(strokes_2d))
    size, gap = .367, .102
    u = centre - (size * sum(p.bounds[2] - p.bounds[0] for p in letters) + gap * (len(letters) - 1)) / 2
    for p in letters:
        left, _, right, _ = p.bounds
        p = scale(p, size, size, origin=(0, 0))
        w.relief('brick_dark', translate(p, u - left * size, z), .16, .18)
        u += size * (right - left) + gap


def _blade(w, z):
    # Double-sided projecting enamel roundel with a stylised agave leaf device.
    w.box('iron', .143, .205, .105, .976, z + .43, z + .48)
    for d in (.55, .79):
        w.box('bronze', .162, .186, d - .013, d + .013, z + .245, z + .44)
    leaf = [(-.2, .015), (-.08, -.035), (-.135, .116), (-.036, .013), (0, .19),
            (.036, .013), (.135, .116), (.08, -.035), (.2, .015), (.067, -.12), (-.067, -.12)]
    for a, b in ((.33, 1.01), (1.01, .33)):
        sign = _Wall(w.mesh, w.xy(.174, a), w.xy(.174, b))
        circle = sh.Point(.34, z)
        sign.relief('red', circle.buffer(.289, quad_segs=6), 0, .032)
        sign.relief('ivory', circle.buffer(.254, quad_segs=6), .032, .041)
        sign.relief('red', sh.Polygon([(.34 + x, z + y) for x, y in leaf]), .041, .05)


def _shop(w, grade, base):
    W = w.length
    left, right = .332, 3.275
    door, end = 3.49, W - .31
    door_fraction = (door + end) / (2 * W)
    z = grade['z_ground_0'] + (grade['z_ground_1'] - grade['z_ground_0']) * door_fraction + .16
    counter, transom, head = z + .89, z + 2.38, z + 3.005
    w.panel('granite_dark', 0, W, base, z)
    for a, b in ((0, left), (right, door), (end, W)):
        w.panel('red', a, b, z, head)
        u = (a + b) / 2
        w.box('granite_dark', u - .104, u + .104, -.013, .126, z - .115, z + .268)
        w.box('brick_dark', u - .082, u + .082, -.01, .096, z + .268, head - .19)
        w.box('red', u - .047, u + .047, .092, .111, z + .347, head - .275)
        w.course('red', u - .107, u + .107, head - .19,
                 [(0, 0), (.102, 0), (.12, .11), (.145, .12), (.145, .19), (0, .19)])

    # Encaustic-patterned stallriser and a deep window counter below the opening lights.
    w.panel('red', left, right, z, counter)
    w.box('granite_dark', left, right, -.01, .086, z - .085, z + .16)
    w.box('render_cream', left + .065, right - .065, -.006, .04, z + .207, counter - .125)
    for i in range(7):
        u = left + .07 + (right - left - .14) * (i + .5) / 7
        h = z + .49
        w.relief('terracotta_glazed', sh.Polygon([(u, h + .197), (u + .168, h),
                                                 (u, h - .197), (u - .168, h)]), .04, .053)
    w.box('timber_dark', left - .02, right + .02, -.403, .204, counter - .089, counter, 'stone_warm')
    w.box('gold', left, right, .196, .211, counter - .036, counter - .015)
    w.box('granite_dark', door, end, -.475, .205, z - .29, z, 'stone_dark')
    for l, r, bottom, d in ((left, right, counter, -.37), (door, end, z, -.445)):
        # Counter and doorstep already form the upward-facing bottom reveal.
        a, b = w.rect(l, r, bottom, head, 0), w.rect(l, r, bottom, head, d)
        for i in (1, 2, 3):
            w.mesh.quad('render_cream', a[i], a[(i + 1) % 4], b[(i + 1) % 4], b[i])
        upper = w.surround((l, r, transom, head, d), [('red', .061, d), ('gold', .018, d - .023)])
        w.light(upper, 'window_warm', 'timber_dark', 5 if l == left else 2)
        lower = w.surround((l, r, bottom, transom, d), [('red', .078, d), ('timber_dark', .022, d - .033)])
        if l == left:
            w.light(lower, 'smoke', 'bronze', 3)
        else:
            l, r, low, high, gd = lower
            w.light((l, r, z + .57, high, gd), 'glass', 'bronze', 1)
            w.panel('red', l, r, low, z + .57, gd)
            w.box('brick_dark', l + .076, r - .076, gd - .01, d + .005, low + .086, z + .475)
            w.box('gold', l, r, gd - .012, d + .008, low, low + .063)
            for h in (.94, 1.36):
                w.box('gold', l - .066, l - .028, d - .01, d + .085, z + h, z + h + .036)
            w.box('gold', l - .065, l - .029, d + .077, d + .113, z + .895, z + 1.44)

    w.panel('render_cream', 0, W, head, z + 4.01)
    w.box('render_cream', .268, W - .268, .001, .16, head, head + .72)
    for h in (.046, .645):
        w.box('gold', .32, W - .32, .151, .178, head + h, head + h + .024)
    for u in (.176, W - .176):
        w.course('red', u - .091, u + .091, head,
                 [(0, 0), (.14, 0), (.253, .52), (.254, .714), (0, .714)])
    _lettering(w, W * .5, head + .176)
    _blade(w, z + 2.755)
    w.course('stone_warm', .027, W - .137, head + .72,
             [(0, 0), (.21, 0), (.24, .079), (.35, .105), (.35, .2), (.08, .285), (0, .285)])
    return z + 4.01


def _jack_arch(w, a, b, z):
    # Radial joints splay towards the top of the flat arch.
    for i in range(9):
        s, t = (i + .023) / 9, (i + .977) / 9
        bottom = [a - .038 + (b - a + .076) * k for k in (s, t)]
        top = [a - .184 + (b - a + .368) * k for k in (s, t)]
        h = z + (.304 if i == 4 else .233)
        block = sh.Polygon([(bottom[0], z), (bottom[1], z), (top[1], h), (top[0], h)])
        w.relief('stone_warm' if i == 4 else 'brick', block, 0, .086 if i == 4 else .028)


def _guard(w, a, b, z):
    for x in (a, b):
        w.course('stone_warm', x - .077, x + .077, z - .39,
                 [(0, 0), (.116, 0), (.279, .204), (.279, .256), (0, .256)])
        w.box('iron', x - .025, x + .025, -.012, .352, z + .795, z + .838)
    w.box('iron', a - .04, b + .04, .306, .375, z + .783, z + .85)
    w.box('iron', a - .022, b + .022, .315, .366, z + .091, z + .133)
    for i in range(10):
        x = a + (b - a) * i / 9
        w.box('iron', x - .015, x + .015, .324, .356, z, z + .79)


def _storey(w, low, high, sill, lintel, width, *, street=False, guard=False):
    W = w.length
    w.panel('stock', 0, W, low, sill)
    start = 0
    for u in (W * .274, W * .726):
        a, b = u - width / 2, u + width / 2
        w.panel('stock', start, a, sill, lintel)
        w.sash(a, b, sill, lintel, lining='stone_warm' if street else 'stock')
        start = b
        w.box('trim', a - .116, b + .116, -.019, .416 if guard else .143, sill - .134, sill + .015)
        if guard:
            _guard(w, a, b, sill)
        if street:
            _jack_arch(w, a, b, lintel)
        else:
            w.box('brick', a - .077, b + .077, .001, .036, lintel, lintel + .164)
    w.panel('stock', start, W, sill, lintel)
    w.panel('stock', 0, W, lintel, high)


def _street(w, grade, base, coping):
    shop_top = _shop(w, grade, base)
    _storey(w, shop_top, 25.54, 22.22, 24.95, 1.32, street=True, guard=True)
    _storey(w, 25.54, 28.94, 26.04, 28.39, 1.245, street=True)
    _storey(w, 28.94, coping, 29.41, 31.36, 1.17, street=True)
    W = w.length
    for z in (25.45, 28.887):
        w.course('trim', .024, W - .058, z, [(0, 0), (.089, 0), (.127, .054), (.127, .133), (0, .15)])
    w.course('stone_warm', .028, W - .163, 31.848,
             [(0, 0), (.126, 0), (.156, .093), (.174, .24), (.355, .24),
              (.36, .314), (.413, .385), (.413, .472), (0, .523)])
    for i in range(15):
        u = .184 + (W - .66) * i / 14
        w.box('trim', u - .076, u + .076, .103, .287, 31.964, 32.091)
    w.course('trim', .015, W - .054, coping - .12, [(0, 0), (.108, 0), (.108, .084), (0, .12)])


def _return_light(w, base, top, vent=False):
    # Narrow rear-facing openings in the two sides of the notch, not in the party wall.
    W = w.length
    a, b = .239, W - .219
    start = base
    for low, high in ((19.24, 20.84), (22.04, 23.48)):
        w.panel('stock', 0, W, start, low)
        w.panel('stock', 0, a, low, high)
        w.panel('stock', b, W, low, high)
        if vent and start == base:
            hole = w.surround((a, b, low, high, 0), [('brick', 0, -.072), ('iron', .06, -.072)])
            w.panel('shopfront_dark', *hole)
            for j in range(9):
                z = low + .11 + j * .16
                w.course('lead', a + .064, b - .064, z, [(-.072, 0), (.015, 0), (-.072, .059)])
        else:
            w.sash(a, b, low, high, small=True)
        w.box('trim', a - .049, b + .049, -.014, .074, low - .094, low + .01)
        start = high
    w.panel('stock', 0, W, start, top)


def _lantern(w, z):
    """Ridge light over the low back addition; return the actual deck cut-out."""
    mesh = w.mesh
    x0, x1, y0, y1 = 9.18, 11.52, -3.24, -1.72
    corners = [w.xy(x0, y1), w.xy(x1, y1), w.xy(x1, y0), w.xy(x0, y0)]
    opening = sh.Polygon(corners)
    spring, ridge = z + .186, z + .558
    mesh.extrude_polygon_walls('lead', opening, z, spring)
    p = [(*xy, spring) for xy in corners]
    left, right = (w.point(x, (y0 + y1) / 2, ridge) for x in (x0 + .42, x1 - .42))
    mesh.quad('skylight', p[0], p[1], right, left)
    mesh.face('skylight', [p[1], p[2], right])
    mesh.quad('skylight', p[2], p[3], left, right)
    mesh.face('skylight', [p[3], p[0], left])
    for x in (x0 + .52, x0 + 1.17, x1 - .52):
        w.course('iron', x - .019, x + .019, spring,
                 [(y0, .002), ((y0 + y1) / 2, ridge - spring - .014), (y1, .002),
                  (y1, .026), ((y0 + y1) / 2, ridge - spring + .026), (y0, .026)])
    w.box('lead', x0 + .377, x1 - .377, -2.52, -2.44, ridge - .04, ridge + .039)
    return opening


def _annex(mesh, plan, side, base):
    # Most returns behind the high roof fall to Z ~24 in the 1 m surface grid.
    deck, parapet = 24.04, 24.36
    q, c, d, e, f, h = plan
    for a, b in ((q, c), (e, f), (f, h)):
        wall = _Wall(mesh, a, b)
        wall.panel('stock', 0, wall.length, base, parapet)
    _return_light(_Wall(mesh, c, d), base, parapet)
    _return_light(_Wall(mesh, d, e), base, parapet, vent=True)
    outline = sh.Polygon(plan)
    well = sh.orient_polygons(outline.buffer(-.164, join_style='mitre'))
    mesh.cap_polygon('stone_dark', outline.difference(well), parapet)
    lip = list(well.exterior.coords)[::-1]
    for a, b in zip(lip, lip[1:]):
        mesh.quad('lead', (*a, deck), (*b, deck), (*b, parapet), (*a, parapet))
    mesh.cap_polygon('felt', well.difference(_lantern(side, deck)), deck)
    return parapet


def _dormer(w, l, r, t0, t1, low, high):
    # Triangular cheeks join a real opening cut in the slate pitch.
    face = _Wall(w.mesh, w.xy(l, -t0), w.xy(r, -t0))
    face.panel('lead', 0, r - l, high - .02, high)
    face.sash(0, r - l, low, high - .02, small=True, lining='lead')
    for u in (l, r):
        pts = [w.point(u, -t0, low), w.point(u, -t0, high), w.point(u, -t1, high)]
        w.mesh.face('lead', pts if u == l else pts[::-1])
    w.box('lead', l - .051, r + .051, -t1 - .04, -t0 + .084, high, high + .094, 'zinc')
    w.box('lead', l - .038, r + .038, -t0 - .006, -t0 + .064, low - .041, low + .021)


def _roof(w, q, g, h, base, coping, z50, z75, z95):
    """Skew party gables, cut front mansard, shallow ridge and steeper back pitch."""
    mesh = w.mesh
    W = w.length
    a, b = w.xy(0, 0), w.xy(W, 0)
    _, _, dx, dy, nx, ny = w.axes

    def offsets(origin, point):
        x, y = point[0] - origin[0], point[1] - origin[1]
        return x * dx + y * dy, -x * nx - y * ny

    ul, tl = offsets(a, g)
    ur, tr = offsets(b, q)
    # Each cross-section terminates at the measured oblique long walls. No
    # uniform inset or nearest-vertex mapping across the stepped rear boundary.
    sections = [(0, coping, 'trim'), (.218, coping, 'stock'), (.218, 32.28, 'lead'),
                (.455, 32.28, 'slate_dark'), (.831, 32.93, 'slate_dark'),
                (1.555, z50 + .315, 'slate'), (4.56, z75, 'lead'), (4.685, z75 + .073, 'lead'),
                (4.81, z75, 'slate'), (7.105, z50, 'slate_dark')]

    def side_wall(start, end):
        mesh.quad('stock', (*start[:2], base), (*end[:2], base), end, start)

    for (t, z, mat), (t1, z1, _) in zip(sections, sections[1:]):
        l, r = ul * t / tl, W + ur * t / tr
        l1, r1 = ul * t1 / tl, W + ur * t1 / tr
        L, R = w.point(l, -t, z), w.point(r, -t, z)
        L1, R1 = w.point(l1, -t1, z1), w.point(r1, -t1, z1)
        if t1 > t:
            side_wall(L1, L)
            side_wall(R, R1)
        if t == .831:
            for u in (1.49, 3.71):
                x, y = u - .524, u + .524
                mesh.quad(mat, L, w.point(x, -t, z), w.point(x, -t1, z1), L1)
                _dormer(w, x, y, t, t1, z, z1)
                L, L1 = w.point(y, -t, z), w.point(y, -t1, z1)
        mesh.quad(mat, L, R, R1, L1)

    # The back eave is not parallel to the ridge. Split the warped last bay
    # into planes, retaining the slight kink at the junction with the next lot.
    eave = 32.47
    Q, H, G = (*q, eave), (*h, eave), (*g, 32.88)
    for tri in ((L1, R1, Q), (L1, Q, H), (L1, H, G)):
        mesh.face('slate_dark', tri)
    side_wall(R1, Q)
    side_wall(H, G)
    side_wall(G, L1)

    # Concentrated high returns on the north party line, rather than plant
    # covering the low rear roof. The pot rims finish at the absolute p95.
    party = _Wall(mesh, a, g)
    for u, width, count in ((2.68, 1.18, 2), (7.42, 1.85, 4)):
        x0, x1 = u - width / 2, u + width / 2
        party.box('stock', x0, x1, .154, .661, z50 - 1.0, z95 - .598)
        party.box('brick', x0 - .041, x1 + .041, .113, .703, z95 - .598, z95 - .486)
        party.box('trim', x0 - .073, x1 + .073, .081, .737, z95 - .486, z95 - .391)
        for i in range(count):
            x, y = party.xy(x0 + (i + .5) * width / count, .406)
            mesh.cylinder('terracotta', x, y, z95 - .391, .136, .105, .329, 9)
            mesh.cylinder('terracotta_glazed', x, y, z95 - .062, .121, .127, .062, 9, top_m='umber')
    return eave


def build_refined(spec):
    mesh = ArchMesh(spec['label'])
    lot = spec['polygons'][0]
    a, b, c, d, e, f = lot['exterior'][:-1]
    # A-B is parallel to #53 (dot > .99999) and its outward normal points to
    # the Wellington Street centreline (dot .99966). B-C borders #59 only.
    street, side = _Wall(mesh, a, b), _Wall(mesh, b, c)
    base, coping = spec['z_ground_min'] - 1.5, 32.973
    # Reinstate the original #60/#68 junction. Simplification straightened
    # that line by 4 mm, overlapping the neighbouring lots by 0.014 m2.
    h = (-193.488, 247.936)
    g = sh.LineString([a, f]).intersection(sh.LineString([(-199.574, 246.637), h])).coords[0]
    q = side.xy(8.36, 0)
    footprint = sh.Polygon([a, b, c, d, e, f, h, g])
    for tri in sh.constrained_delaunay_triangles(footprint).geoms:
        ring = sh.orient_polygons(tri, exterior_cw=True).exterior
        mesh.face('granite_dark', [(x, y, base) for x, y in list(ring.coords)[:-1]])

    _street(street, lot['edges'][0], base, coping)
    parapet = _annex(mesh, [q, c, d, e, f, h], side, base)
    eave = _roof(street, q, g, h, base, coping, spec['lidar_p50'], spec['lidar_p75'], spec['lidar_p95'])
    back = _Wall(mesh, q, h)
    _storey(back, parapet, 28.91, 25.86, 28.27, 1.105)
    _storey(back, 28.91, eave, 29.36, 31.34, 1.02)
    back.box('lead', .05, back.length - .05, -.022, .144, eave - .156, eave + .033)
    x, y = back.xy(back.length - .255, .09)
    mesh.cylinder('iron', x, y, parapet - .035, .053, .053, eave - parapet - .19, 8)
    back.box('iron', back.length - .38, back.length - .13, -.01, .198, eave - .382, eave - .139)
    return [spec['label'], mesh.v, mesh.f, mesh.material, mesh.palette]
