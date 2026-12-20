"""Devereux Court, OSM 485346071. Dimensions in the district metre grid.

The long court wall runs downhill from the Strand end. The 1 m surface
samples indicate a low two-storey head, two setbacks and a taller south
range, with a high strip at its party end. The uses of the roof projections,
joinery, brick dressings and entrances are interpretations, not address data.
"""
from math import cos, dist, pi, sin

import shapely as sh

from refined_buildings.common import ArchMesh


def _rect(l, r, b, t):
    return [(l, b), (r, b), (r, t), (l, t)]


class _Wall:
    """CCW edge frame. Positive depth faces the street, not the interior."""

    def __init__(self, mesh, a, b):
        self.mesh = mesh
        self.length = dist(a, b)
        dx, dy = ((q - p) / self.length for p, q in zip(a, b))
        self.axes = (*a, dx, dy, dy, -dx)

    def xy(self, u, d=0):
        x, y, dx, dy, nx, ny = self.axes
        return x + dx * u + nx * d, y + dy * u + ny * d

    def point(self, u, z, d=0):
        return (*self.xy(u, d), z)

    def face(self, mat, outline, depth=0):
        self.mesh.face(mat, [self.point(u, z, depth) for u, z in outline])

    def panel(self, mat, l, r, b, t):
        self.face(mat, _rect(l, r, b, t))

    def box(self, mat, l, r, b, t, back, front, top=None):
        self.mesh.box_local(mat, *self.axes, l, r, back, front, b, t, top_m=top)

    def link(self, mat, outer, d0, inner, d1, *, skip=None):
        """Ring of visible faces; omit the joint at a doorstep or transom."""
        a = [self.point(u, z, d0) for u, z in outer]
        b = [self.point(u, z, d1) for u, z in inner]
        for i in range(len(a)):
            if i == skip:
                continue
            self.mesh.quad(mat, a[i - 1], a[i], b[i], b[i - 1])

    def relief(self, mat, outline, back, front):
        self.link(mat, outline, back, outline, front)
        self.face(mat, outline, front)

    def course(self, z, corner=None):
        """Fold a continuous profile; mitre the return at the inside elbow."""
        profile = [(0, -.31), (.09, -.31), (.09, -.20), (.16, -.20),
                   (.16, -.075), (.24, -.075), (.24, 0), (0, 0)]
        left = [self.point(d if corner == 'start' else .07, z + h, d) for d, h in profile]
        right = [self.point(self.length - (d if corner == 'end' else .07), z + h, d)
                 for d, h in profile]
        for k, mat in enumerate(('stone_dark', 'stone_dark', 'stone_warm',
                                 'stone_warm', 'trim', 'trim', 'lead')):
            self.mesh.quad(mat, left[k], right[k], right[k + 1], left[k + 1])
        if corner != 'start':
            self.mesh.face('trim', left)
        if corner != 'end':
            self.mesh.face('trim', right[::-1])

    def lights(self, l, r, b, t, glass, frame='ivory', cols=3, cuts=(.25, .5, .75)):
        # A recessed box-sash lining, bevel and putty return. The pane stops
        # behind the bead; there is no spanning masonry behind these lights.
        hole = _rect(l, r, b, t)
        pane = _rect(l + .077, r - .077, b + .077, t - .077)
        self.link('stone_dark', hole, 0, hole, -.128)
        self.link(frame, hole, -.128, pane, -.147)
        self.link(frame, pane, -.147, pane, -.205)
        self.box(glass, l + .068, r - .068, b + .068, t - .068, -.23, -.205)
        for i in range(1, cols):
            u = l + (r - l) * i / cols
            w = .032 if cols == 2 or 2 * i == cols else .015
            self.relief(frame, _rect(u - w, u + w, b + .072, t - .072), -.205, -.155)
        for f in cuts:
            z = b + (t - b) * f
            rail = f == .5 or len(cuts) == 1
            w = .036 if rail else .015
            self.relief(frame, _rect(l + .072, r - .072, z - w, z + w),
                        -.205, -.128 if rail else -.166)

    def lintel(self, l, r, z):
        # Splayed rubbed-brick jack arch with a proud central key.
        mid = (l + r) / 2
        for side in (-1, 1):
            pts = [(mid + side * .075, z), (mid + side * ((r - l) / 2 + .035), z),
                   (mid + side * ((r - l) / 2 + .17), z + .235),
                   (mid + side * .12, z + .235)]
            self.relief('brick_red', pts[::side], 0, .048)
        self.relief('stone_warm', [(mid - .075, z), (mid + .075, z),
                                   (mid + .134, z + .30), (mid - .134, z + .30)], 0, .079)


def _sashes(wall, base, top, sill, head, bays, width, *, guard=False, stair=False):
    """Solid piers, aprons and spandrels, never a solid background wall."""
    cursor = 0
    for i, u in enumerate(bays):
        l, r = u - width / 2, u + width / 2
        wall.panel('stock', cursor, l, base, top)
        wall.panel('stock', l, r, base, sill)
        wall.panel('stock', l, r, head, top)
        cursor = r
        glass = ('pane', 'glass', 'smoke', 'azure')[(i + int(head)) % 4]
        if stair:
            wall.lights(l, r, sill, head, glass, 'shopfront_dark', 4, (.34, .68))
        else:
            wall.lights(l, r, sill, head, glass, cols=3 if width > 1.05 else 2,
                        cuts=(.25, .5, .75) if head - sill > 1.7 else (.5,))
        wall.lintel(l, r, head)
        wall.relief('stone_warm', _rect(l - .10, r + .10, sill - .14, sill), 0, .19)
        if guard:
            wall.box('iron', l - .045, r + .045, sill + .385, sill + .43, .09, .155)
            for j in range(7):
                p = l + (r - l) * j / 6
                wall.box('iron', p - .014, p + .014, sill - .01, sill + .40, .105, .138)
    wall.panel('stock', cursor, wall.length, base, top)


def _portal(wall, u, step, top):
    """Stone archivolt, radial fanlight and a six-panel door set back 30 cm."""
    radius = .635
    l, r, spring = u - radius, u + radius, step + 2.21
    crown = spring + radius
    wall.panel('stock', l, r, crown, top)
    wall.box('stone_dark', l - .08, r + .08, step - .35, step, -.33, .27, 'stone')

    def arc(rad):
        return [(u + rad * cos(i * pi / 12), spring + rad * sin(i * pi / 12))
                for i in range(13)]

    rim, outer = arc(radius), arc(radius + .19)
    for i, (a, b) in enumerate(zip(rim, rim[1:])):
        # Close the two spandrels right down to the curved opening.
        wedge = [b, a]
        if i != 6:
            wedge.append((a[0], crown))
        if i != 5:
            wedge.append((b[0], crown))
        wall.face('stock', wedge)
        mat = 'stone_warm' if i % 2 else 'trim'
        wall.face(mat, [a, outer[i], outer[i + 1], b], .105)
        for start, end in ((b, a), (outer[i], outer[i + 1])):
            wall.mesh.quad(mat, wall.point(*start), wall.point(*end),
                           wall.point(*end, .105), wall.point(*start, .105))
    wall.relief('stone', [(u - .085, crown - .018), (u + .085, crown - .018),
                          (u + .133, crown + .285), (u - .133, crown + .285)], -.03, .157)
    for x in (l - .095, r + .095):
        wall.relief('stone_warm', _rect(x - .095, x + .095, step - .06, spring - .025), 0, .086)
        wall.box('trim', x - .135, x + .135, spring - .105, spring + .015, -.025, .15)
    hole = [(l, step), (r, step)] + rim
    wall.link('stone_dark', hole, 0, hole, -.237, skip=1)
    fan = arc(radius - .072)
    wall.link('shopfront_dark', rim, -.237, fan, -.289, skip=0)
    wall.face('window_warm', fan, -.289)
    for i in (2, 4, 6, 8, 10):
        a = i * pi / 12
        du, dz = .016 * sin(a), -.016 * cos(a)
        x, z = fan[i]
        sx, sz = u + .068 * cos(a), spring + .068 * sin(a)
        wall.relief('ivory', [(sx + du, sz + dz), (x + du, z + dz),
                              (x - du, z - dz), (sx - du, sz - dz)], -.289, -.25)
    wall.relief('bronze', arc(.081), -.289, -.228)
    wall.box('shopfront_dark', l - .01, r + .01, step - .01, spring, -.342, -.297)
    wall.box('shopfront_dark', l - .019, r + .019, spring - .064, spring + .044, -.305, -.175)
    for x in (l + .048, r - .048):
        wall.box('shopfront_dark', x - .054, x + .054, step - .02, spring - .035, -.307, -.224)
    for x in (u - .24, u + .24):
        for z0, z1 in ((.14, .73), (.93, 1.59), (1.72, 2.025)):
            panel = _rect(x - .198, x + .198, step + z0, step + z1)
            raised = _rect(x - .16, x + .16, step + z0 + .041, step + z1 - .041)
            wall.link('bronze', panel, -.298, raised, -.262)
            wall.face('shopfront_dark', raised, -.262)
    wall.box('gold', u - .164, u + .164, step + .79, step + .857, -.302, -.255)
    wall.box('gold', r - .16, r - .106, step + .89, step + 1.11, -.303, -.195)


def _lantern(wall, u, z):
    wall.box('iron', u - .034, u + .034, z + .36, z + .41, -.012, .39)
    wall.box('iron', u - .125, u + .125, z - .038, z + .019, .15, .40)
    wall.box('window_warm', u - .099, u + .099, z, z + .28, .177, .374)
    wall.box('iron', u - .143, u + .143, z + .265, z + .315, .13, .42)
    wall.box('iron', u - .064, u + .064, z + .301, z + .37, .211, .339)


def _shop(wall, edge, base, top, bays, door, offset):
    # Step each individual stallriser and threshold down the actual path.
    for i, u in enumerate(bays):
        a, b = wall.length * i / len(bays), wall.length * (i + 1) / len(bays)
        t = (offset + u) / edge['length']
        step = edge['z_ground_0'] * (1 - t) + edge['z_ground_1'] * t + .16
        wall.panel('granite_dark', a, b, base, step)
        hw = .635 if i == door else .837
        l, r = u - hw, u + hw
        wall.panel('stock', a, l, step, top)
        wall.panel('stock', r, b, step, top)
        if i == door:
            _portal(wall, u, step, top)
            _lantern(wall, u + (1.08 if door == 0 else -1.08), step + 2.07)
            continue
        sill, head = step + .585, step + 2.76
        wall.panel('shopfront_dark', l, r, step, sill)
        wall.panel('stock', l, r, head, top)
        wall.lights(l, r, sill, head, 'window_warm' if i == 1 else 'glass_clear',
                    'shopfront_dark', 3, (.735,))
        for x in (l - .062, r + .062):
            wall.relief('shopfront_dark', _rect(x - .062, x + .062, step - .015, head + .05), 0, .107)
            wall.box('bronze', x - .093, x + .093, head - .108, head + .02, -.032, .14)
        for x in (u - .404, u + .404):
            wall.relief('bronze', _rect(x - .346, x + .346, step + .083, sill - .135), -.009, .036)
            wall.relief('shopfront_dark', _rect(x - .302, x + .302, step + .12, sill - .172), .026, .055)
        wall.relief('shopfront_dark', _rect(l - .08, r + .08, sill - .093, sill), 0, .157)
        wall.relief('shopfront_dark', _rect(l - .144, r + .144, head, head + .229), 0, .128)
        wall.box('gold', l - .072, r + .072, head + .042, head + .068, .122, .143)
        wall.box('lead', l - .173, r + .173, head + .219, head + .282, -.031, .19)
    wall.course(top)


def _drain(wall, u, base, top):
    x, y = wall.xy(u, .116)
    wall.mesh.cylinder('iron', x, y, base, .053, .053, top - base - .23, 8)
    wall.mesh.cylinder('iron', x, y, top - .245, .059, .146, .19, 8)
    wall.mesh.cylinder('iron', x, y, top - .065, .16, .16, .065, 8)
    for k in range(1, int((top - base) / 2.8) + 1):
        z = base + k * 2.65
        wall.box('iron', u - .092, u + .092, z, z + .06, -.014, .178)


def _yard(wall, edge, base, deck):
    # Narrow light-court return just beyond the end of the shared east wall.
    u = .971
    step = edge['z_ground_0'] + (edge['z_ground_1'] - edge['z_ground_0']) * u / wall.length + .16
    l, r, top = u - .565, u + .565, step + 2.41
    wall.panel('granite_dark', 0, wall.length, base, step)
    wall.panel('stock', 0, l, step, 15.61)
    wall.panel('stock', l, r, top, 15.61)
    wall.panel('stock', r, 2.06, step, 15.61)
    wall.panel('stock', 2.06, 3.24, step, 13.08)
    wall.panel('stock', 2.06, 3.24, 14.43, 15.61)
    wall.panel('stock', 3.24, wall.length, step, 15.61)
    wall.box('stone_dark', l - .035, r + .035, step - .31, step, -.285, .193)
    hole = _rect(l, r, step, top)
    wall.link('brick_dark', hole, 0, hole, -.211, skip=1)
    wall.box('timber_dark', l, r, step - .023, top, -.265, -.211)
    for k in range(5):
        z = step + 1.56 + .129 * k
        wall.box('bronze', l + .112, r - .112, z, z + .085, -.22, -.158)
    wall.box('steel', r - .169, r - .103, step + .85, step + 1.092, -.223, -.137)
    wall.lights(2.06, 3.24, 13.08, 14.43, 'smoke', 'shopfront_dark', 3, (.5,))
    wall.relief('stone_dark', _rect(1.98, 3.32, 12.96, 13.08), 0, .143)
    for lo, hi, sill, head in ((15.61, 19.38, 16.09, 18.61),
                               (19.38, 22.97, 19.81, 22.26),
                               (22.97, deck, 23.39, 25.29)):
        _sashes(wall, lo, hi, sill, head, [1.82], 2.14, stair=True)
    wall.course(deck)
    _drain(wall, 3.54, base, deck - .33)


def _deck(mesh, poly, z, core=None):
    """Mitred inboard copings. Setbacks abut masonry, not a second parapet."""
    inset = core if core is not None else poly.buffer(-.22, join_style=2)
    rim = sh.orient_polygons(poly.difference(inset))
    mesh.cap_polygon('lead', poly.intersection(inset), z)
    mesh.cap_polygon('trim', rim, z + .44)
    for ring in (rim.exterior, *rim.interiors):
        pts = list(ring.coords)
        for a, b in zip(pts, pts[1:]):
            # The two short open ends die into the next vertical wall.
            if core is not None and dist(a, b) < .24:
                continue
            edge = _Wall(mesh, a, b)
            edge.panel('stock', 0, edge.length, z, z + .32)
            edge.panel('stone_warm', 0, edge.length, z + .32, z + .44)


def _rooflight(wall, a, b, v, half, z, rise, count):
    """Pitched glazing with raised metal glazing bars following both slopes."""
    wall.box('slate_dark', a - .073, b + .073, z - .02, z + .239,
             -v - half - .075, -v + half + .075, 'zinc')
    eave = z + .239
    for u in (a, b):
        pts = [wall.point(u, eave, -v + half), wall.point(u, eave + rise, -v),
               wall.point(u, eave, -v - half)]
        wall.mesh.face('glass', pts if u == a else pts[::-1])
    for sign in (1, -1):
        d = -v + sign * half
        def sheet(mat, l, r, off):
            pts = [wall.point(l, eave + off, d), wall.point(r, eave + off, d),
                   wall.point(r, eave + rise + off, -v), wall.point(l, eave + rise + off, -v)]
            wall.mesh.face(mat, pts[::sign])
        sheet('skylight', a, b, 0)
        for i in range(count + 1):
            u = a + (b - a) * i / count
            sheet('iron', u - .029, u + .029, .044)
            for x in (u - .029, u + .029):
                pts = [wall.point(x, eave, d), wall.point(x, eave + rise, -v),
                       wall.point(x, eave + rise + .044, -v), wall.point(x, eave + .044, d)]
                wall.mesh.face('iron', pts if (x > u) == (sign > 0) else pts[::-1])
        wall.box('iron', a - .046, b + .046, eave - .023, eave + .058, d - .037, d + .037)
    wall.box('zinc', a - .048, b + .048, eave + rise - .047, eave + rise + .084, -v - .062, -v + .062)


def _roof_furniture(wall, low, mid, deck, peak):
    # Lead rolls, broken where the two rooflight curbs and hatch interrupt them.
    for v in (.64, 1.32, 2., 2.62, 3.31, 4.03, 4.93, 5.59, 6.20):
        if v < 4.66:
            z = low if v < 2.76 else mid
            for a, b in ([(.29, 2.08), (4.61, 7.34)] if v < 2.5 else [(.29, 7.34)]):
                wall.box('zinc', a, b, z - .018, z + .04, -v - .021, -v + .021)
        start = .30 if v > 4.66 else 7.65
        end = 16.43 if v < 1.36 or v > 6.12 else 14.61
        if 1 < v < 2.7:
            start = 12.32
        wall.box('zinc', start, end, deck - .017, deck + .046, -v - .024, -v + .024)
    _rooflight(wall, 2.16, 4.53, 1.44, .74, low, .48, 4)
    _rooflight(wall, 8.14, 12.22, 1.79, .967, deck, 1.25, 6)
    # High rectangular return in the DSM at the downhill end. Keep both the
    # service head and the flues entirely inboard of the two party boundaries.
    roof = peak - .84
    wall.box('brick', 14.70, 16.34, deck - .04, roof, -6.06, -3.14)
    wall.box('lead', 14.61, 16.43, roof - .11, roof + .07, -6.15, -3.05, 'zinc')
    wall.box('iron', 14.92, 16.12, deck + .39, roof - .34, -3.18, -3.075)
    for i in range(7):
        z = deck + .48 + i * .174
        wall.box('steel', 14.97, 16.07, z, z + .056, -3.088, -3.021)
    wall.box('brick_dark', 15.48, 16.27, deck - .031, peak - .79, -2.954, -1.42)
    wall.box('brick_red', 15.41, 16.34, peak - .98, peak - .76, -3.014, -1.36)
    wall.box('stone_dark', 15.36, 16.39, peak - .78, peak - .64, -3.033, -1.341, 'lead')
    for v in (1.71, 2.19, 2.67):
        x, y = wall.xy(15.87, -v)
        wall.mesh.cylinder('terracotta', x, y, peak - .65, .164, .124, .586, 10)
        wall.mesh.cylinder('brick_red', x, y, peak - .079, .151, .151, .079, 10, top_m='iron')


def build_refined(spec):
    mesh = ArchMesh(spec['label'])
    parcel = spec['polygons'][0]
    a, b, c, d, e, _ = parcel['exterior']
    front = _Wall(mesh, a, b)
    base = spec['z_ground_min'] - 1.5
    low, mid, deck = 19.38, 23.36, spec['lidar_p50']

    # Local coordinates along the path and perpendicular to it. Land the two
    # setbacks on the actual oblique end wall rather than an approximate box.
    split = 7.38
    f, g, h = (front.xy(split, -v) for v in (0, 2.76, 4.66))
    nx, ny = front.axes[-2:]
    depth = (a[0] - e[0]) * nx + (a[1] - e[1]) * ny
    i, j = (tuple(x + (y - x) * v / depth for x, y in zip(a, e)) for v in (4.66, 2.76))
    outline = sh.Polygon([a, b, c, d, e])
    for tri in sh.constrained_delaunay_triangles(outline).geoms:
        ring = tri.exterior
        pts = list(ring.coords)[:-1]
        mesh.face('granite_dark', [(*p, base) for p in (pts[::-1] if ring.is_ccw else pts)])

    # No relief, openings, eaves or oversails on the three shared boundaries.
    for p, q, z in ((b, c, deck), (c, d, deck), (e, i, deck), (i, j, mid), (j, a, low)):
        w = _Wall(mesh, p, q)
        w.panel('stock', 0, w.length, base, z)
    _yard(_Wall(mesh, d, e), parcel['edges'][3], base, deck)

    upper, lower = _Wall(mesh, a, f), _Wall(mesh, f, b)
    three = [1.32, 3.69, 6.04]
    four = [1.25, 3.50, 5.81, 8.06]
    _shop(upper, parcel['edges'][0], base, 15.71, three, 0, 0)
    _shop(lower, parcel['edges'][0], base, 15.13, four, 3, split)
    _sashes(upper, 15.71, low, 16.23, 18.49, three, 1.27)
    upper.course(low)
    _drain(upper, 7.12, base, low - .33)
    _sashes(lower, 15.13, low, 15.87, 18.49, four, 1.32, guard=True)
    _sashes(lower, low, 22.97, 19.97, 22.12, four, 1.23)
    _sashes(lower, 22.97, deck, 23.39, 25.20, four, 1.11)
    lower.course(deck)
    _drain(lower, lower.length - .212, base, deck - .33)

    # Elevated walls facing the two small lead flats, including both cheeks
    # of the re-entrant corner and the short return towards the passage.
    w = _Wall(mesh, j, g)
    _sashes(w, low, mid, 20.05, 22.35, three, 1.16)
    w.course(mid)
    w = _Wall(mesh, i, h)
    _sashes(w, mid, deck, 23.96, 25.31, three, 1.06)
    w.course(deck, corner='end')
    w = _Wall(mesh, g, f)
    _sashes(w, low, 22.97, 20.05, 22.35, [1.38], 1.24)
    _sashes(w, 22.97, deck, 23.96, 25.31, [1.38], 1.06)
    w = _Wall(mesh, h, g)
    _sashes(w, mid, deck, 23.96, 25.31, [.95], .93)
    # The entire cheek is a single cornice, folded into the high inside corner.
    _Wall(mesh, h, f).course(deck, corner='start')

    core = outline.buffer(-.22, join_style=2)
    _deck(mesh, sh.Polygon([a, f, g, j]), low, core)
    _deck(mesh, sh.Polygon([j, g, h, i]), mid, core)
    _deck(mesh, sh.Polygon([f, b, c, d, e, i, h]), deck)
    _roof_furniture(front, low, mid, deck, spec['lidar_p95'])
    return [spec['label'], mesh.v, mesh.f, mesh.material, mesh.palette]
