"""Be At One, the former Old Bell at Exeter Street / Wellington Street.

Street elevations: https://commons.wikimedia.org/wiki/File:Be_at_One,_Covent_Garden,_WC2_-_2026-03-22.jpg
Site history: https://www.british-history.ac.uk/survey-london/vol36/pp226-229
The lightwell elevation and the uses of the raised LiDAR patches are inferred.
"""
from bisect import bisect_right
from math import cos, dist, pi, sin

import shapely as sh

from refined_buildings.common import ArchMesh


DARK = 'shopfront_dark'
HEAD = 20.03


def _normal(a, b):
    length = dist(a, b)
    return (b[1] - a[1]) / length, (a[0] - b[0]) / length


def _mitre(a, b):
    scale = 1 + a[0] * b[0] + a[1] * b[1]
    return (a[0] + b[0]) / scale, (a[1] + b[1]) / scale


class _Front:
    """Developed facade coordinates: u along the street, d outwards, z up."""

    def __init__(self, mesh, points, grade):
        self.mesh, self.xy, self.grade = mesh, points, grade
        self.s = [0.0]
        normals = []
        for a, b in zip(points, points[1:]):
            self.s.append(self.s[-1] + dist(a, b))
            normals.append(_normal(a, b))
        self.length = self.s[-1]
        self.n = normals[0]
        self.offset = [self.n] + [_mitre(a, b) for a, b in zip(normals, normals[1:])] + [normals[-1]]

    def _station(self, u):
        i = max(0, min(len(self.s) - 2, bisect_right(self.s, u) - 1))
        return i, (u - self.s[i]) / (self.s[i + 1] - self.s[i])

    def ground(self, u):
        i, t = self._station(u)
        return self.grade[i] * (1 - t) + self.grade[i + 1] * t

    def p(self, u, d, z):
        i, t = self._station(u)
        a, b = self.xy[i:i + 2]
        if len(self.xy) == 2 and 0 < u < self.length:
            nx, ny = self.n
        else:
            n, m = self.offset[i:i + 2]
            nx, ny = n[0] * (1 - t) + m[0] * t, n[1] * (1 - t) + m[1] * t
        x0, y0 = a
        x1, y1 = b
        return (x0 * (1 - t) + x1 * t + nx * d, y0 * (1 - t) + y1 * t + ny * d, z)

    def sweep(self, mat, a, b, d0, z0, d1, z1):
        """One profile segment, split only at changes of bearing."""
        p = self.p
        for end in (*self.s[1:-1], b):
            if a < end <= b:
                self.mesh.quad(mat, p(a, d0, z0), p(end, d0, z0), p(end, d1, z1), p(a, d1, z1))
                a = end

    def panel(self, mat, a, b, z, top, d=0):
        self.sweep(mat, a, b, d, z, d, top)

    def returns(self, mat, a, b, z, top, back, front, bar=False, seated=False):
        if back == front:
            return
        # Omit the buried short ends of glazing bars and bottoms of roof curbs.
        if not bar or top - z > b - a:
            p = self.p
            self.mesh.quad(mat, p(a, back, z), p(a, front, z), p(a, front, top), p(a, back, top))
            self.mesh.quad(mat, p(b, front, z), p(b, back, z), p(b, back, top), p(b, front, top))
        if not bar or top - z <= b - a:
            if not seated:
                self.sweep(mat, a, b, back, z, front, z)
            self.sweep(mat, a, b, front, top, back, top)

    def box(self, mat, a, b, z, top, back, front, closed=False, *, bar=False, seated=False):
        # Omit invisible backs against masonry, retain them on glazing and free fittings.
        self.returns(mat, a, b, z, top, back, front, bar, seated)
        self.panel(mat, a, b, z, top, front)
        if closed or seated:
            self.panel(mat, a, b, top, z, back)

    def frame(self, mat, rect, width, start, face, reveal):
        """Ring around a real opening. Return the smaller, still empty rectangle."""
        a, b, z, top = rect
        inner = a + width, b - width, z + width, top - width
        l, r, lo, hi = inner
        self.returns(mat, *rect, start, face)
        self.panel(mat, a, b, z, lo, face)
        self.panel(mat, a, b, hi, top, face)
        self.panel(mat, a, l, lo, hi, face)
        self.panel(mat, r, b, lo, hi, face)
        self.returns(mat, *inner, face, reveal)
        return inner


def _street(mesh, edges):
    def straight(i):
        e = edges[i]
        return _Front(mesh, [e['p0'], e['p1']], [e['z_ground_0'], e['z_ground_1']])

    # Interpolate the two short survey chords as one circular bow. Keep all three
    # measured vertices, including the middle one, and the exact straight returns.
    a, b, c = [edges[i]['p0'] for i in (2, 3, 4)]
    x, y = b[0] - a[0], b[1] - a[1]
    u, v = c[0] - a[0], c[1] - a[1]
    det = 2 * (x * v - y * u)
    cx = a[0] + ((x*x + y*y) * v - (u*u + v*v) * y) / det
    cy = a[1] + ((u*u + v*v) * x - (x*x + y*y) * u) / det
    radius = dist(a, (cx, cy))
    xy, grades = [a], [edges[2]['z_ground_0']]
    for e in edges[2:4]:
        for k in range(1, 6):
            t = k / 5
            dx = (1 - t) * e['p0'][0] + t * e['p1'][0] - cx
            dy = (1 - t) * e['p0'][1] + t * e['p1'][1] - cy
            scale = radius / dist((0, 0), (dx, dy))
            xy.append((cx + dx * scale, cy + dy * scale) if k < 5 else e['p1'])
            grades.append(e['z_ground_0'] * (1 - t) + e['z_ground_1'] * t)
    exeter, bow, wellington = straight(1), _Front(mesh, xy, grades), straight(4)
    for left, right in ((exeter, bow), (bow, wellington)):
        left.offset[-1] = right.offset[0] = _mitre(left.offset[-1], right.offset[0])
    return (exeter, bow, wellington), straight(6)


def _course(street, z, profile):
    """A continuous, mitred cornice with a closed section at each party line."""
    for i, f in enumerate(street):
        d0, z0 = 0, z
        section = [(d0, z0)]
        for mat, d, top in profile:
            f.sweep(mat, 0, f.length, d0, z0, d, top)
            section.append((d, top))
            d0, z0 = d, top
        if i == 0:
            f.mesh.face(profile[0][0], [f.p(0, d, h) for d, h in section])
        if i == len(street) - 1:
            f.mesh.face(profile[0][0], [f.p(f.length, d, h) for d, h in reversed(section)])


def _sash(f, rect, glass, attic=False, narrow=False):
    a, b, z, top = f.frame('ivory', rect, .053, -.105, -.105, -.184)
    f.box(glass, a, b, z, top, -.208, -.184, True)
    middle = (z + top) / 2
    f.box('ivory', a, b, middle - .031, middle + .031, -.184, -.116, bar=True)
    if not narrow:
        for n in (1, 2):
            u = a + (b - a) * n / 3
            f.box('ivory', u - .012, u + .012, z, top, -.184, -.139, bar=True)
    if not attic:
        for h in ((z + middle) / 2, (middle + top) / 2):
            f.box('ivory', a, b, h - .012, h + .012, -.184, -.15, bar=True)


def _upper(f, bays, level, low, high, tripartite=False, rear=False):
    # Split the skin into spandrels and piers; no backing face spans a light.
    sill, head = ((20.93, 23.48), (24.19, 26.43), (27.56, 29.27))[level]
    wall = 'stock' if level == 2 or rear else 'brick'
    f.panel(wall, 0, f.length, low, sill)
    f.panel(wall, 0, f.length, head, high)
    cursor = 0
    for idx, (center, width) in enumerate(bays):
        a, b = center - width / 2, center + width / 2
        f.panel(wall, cursor, a, sill, head)
        cursor = b
        mat = 'stock' if rear else 'render_cream'
        border = .075 if rear else (.135, .115, .10)[level]
        inside = f.frame(mat, (a, b, sill, head), border, 0, .042 if not rear else 0, -.105)
        glass = ('glass', 'azure', 'smoke')[(idx + 2 * level + int(rear)) % 3]
        if tripartite:
            l, r, lo, hi = inside
            for u in (l + .46, r - .46):
                f.box('render_cream', u - .066, u + .066, lo, hi, -.106, .036, True)
            _sash(f, (l, l + .394, lo, hi), glass, level == 2, True)
            _sash(f, (r - .394, r, lo, hi), glass, level == 2, True)
            _sash(f, (l + .526, r - .526, lo, hi), glass, level == 2)
        else:
            _sash(f, inside, glass, level == 2)
        f.box('stone', a - .045, b + .045, sill - .081, sill + .015, 0, .115)
        if level == 0 and not rear:
            f.box('render_cream', a, b, head, head + .215, 0, .07)
            f.box('stone', a - .075, b + .075, head + .215, head + .273, 0, .153)
            f.box('ivory', a - .12, b + .12, head + .273, head + .35, 0, .218)
    f.panel(wall, cursor, f.length, sill, head)


def _fanlight(f, rect, columns, rows):
    a, b, z, top = f.frame('gold', rect, .046, 0, .044, -.075)
    f.box('pane', a, b, z, top, -.095, -.075, True)
    for i in range(1, columns):
        u = a + (b - a) * i / columns
        f.box('gold', u - .012, u + .012, z, top, -.075, -.01, bar=True)
    for i in range(1, rows):
        h = z + (top - z) * i / rows
        f.box('gold', a, b, h - .013, h + .013, -.075, -.023, bar=True)


def _entry(f, a, b, datum, rear=False):
    threshold = f.ground((a + b) / 2) + .16
    head = threshold + 2.18
    f.box('stone_dark', a, b, datum, threshold, 0, .126)
    l, r, z, top = f.frame(DARK, (a, b, threshold, head), .068, 0, 0, -.32)
    if rear:
        f.panel('timber_dark', l, r, z, top, -.32)
        for i in range(5):
            h = top - .17 - i * .078
            f.box('iron', l + .09, r - .09, h, h + .045, -.32, -.268)
    else:
        _fanlight(f, (a, b, head, HEAD), 7, 3)
        f.panel(DARK, l, r, z, z + .42, -.32)
        f.box('bronze', l + .028, r - .028, z + .02, z + .15, -.32, -.301)
        leaf = f.frame('iron', (l, r, z + .42, top), .076, -.32, -.32, -.389)
        f.box('smoke', *leaf, -.412, -.389, True)
        f.box(DARK, l + .285, l + .36, z, top, -.389, -.294, True)
    x = l + (.15 if rear else .428)
    for h in (z + .84, z + 1.28):
        f.box('bronze', x - .02, x + .02, h - .018, h + .018, -.334 if rear else -.393, -.211)
    f.box('gold', x - .016, x + .016, z + .811, z + 1.31, -.223, -.19, True)
    return head


def _shop(f, bays, datum):
    sill, transom = 17.76, 19.63
    cursor = 0
    for i, (a, b, door) in enumerate(bays):
        f.panel(DARK, cursor, a, datum, HEAD)
        u = (cursor + a) / 2
        foot = f.ground(u) + .30
        w = min(.098, (a - cursor) * .46)
        f.box('granite_dark', u - .93*w, u + .93*w, datum, foot, 0, .099)
        f.box(DARK, u - .75*w, u + .75*w, foot, HEAD, 0, .086)
        f.box('iron', u - .90*w, u + .90*w, HEAD - .28, HEAD - .08, .075, .145)
        f.box(DARK, u - w, u + w, HEAD - .18, HEAD + .046, .08, .198)
        cursor = b
        if door:
            _entry(f, a, b, datum)
            continue
        base = f.ground((a + b) / 2) + .29
        f.panel('granite_dark', a, b, datum, base)
        f.panel(DARK, a, b, base, sill)
        f.box('iron', a, b, base - .025, base + .035, 0, .052)
        panels = 2 if len(f.xy) > 2 else 1
        for j in range(panels):
            x0 = a + (b - a) * j / panels
            x1 = a + (b - a) * (j + 1) / panels
            f.frame(DARK, (x0 + .066, x1 - .066, base + .103, sill - .122), .032, 0, .027, 0)
        f.box('bronze', a, b, sill - .073, sill, 0, .112)
        glass = f.frame('gold', (a, b, sill, transom), .052, 0, .038, -.09)
        f.box('pane' if i % 2 == 0 else 'smoke', *glass, -.117, -.09, True)
        _fanlight(f, (a, b, transom, HEAD), round((b - a) / .225), 1)
    f.panel(DARK, cursor, f.length, datum, HEAD)
    f.box(DARK, cursor, f.length - .025, datum, HEAD, 0, .09)


# Small vector outlines for the three fascia inscriptions and both blade signs.
# Counters remain open, including on the curved central board. No font asset.
def _type():
    def oval(rx, ry):
        return [(.5 + rx * cos(i*pi/8), .5 + ry * sin(i*pi/8)) for i in range(16)]

    shapes = {
        'B': sh.Polygon([(0,0),(.69,0),(.94,.095),(1,.32),(.85,.5),(.95,.68),(.91,.87),(.7,1),(0,1)],
                        [[(.22,.15),(.62,.15),(.77,.23),(.77,.36),(.62,.43),(.22,.43)],
                         [(.22,.58),(.6,.58),(.73,.67),(.73,.77),(.6,.85),(.22,.85)]]),
        'E': sh.Polygon([(0,0),(1,0),(1,.16),(.22,.16),(.22,.43),(.9,.43),(.9,.58),(.22,.58),(.22,.84),(1,.84),(1,1),(0,1)]),
        'A': sh.Polygon([(0,0),(.41,1),(.59,1),(1,0),(.79,0),(.7,.23),(.3,.23),(.21,0)], [[(.37,.39),(.63,.39),(.5,.73)]]),
        'T': sh.Polygon([(0,1),(1,1),(1,.84),(.61,.84),(.61,0),(.39,0),(.39,.84),(0,.84)]),
        'O': sh.Polygon(oval(.5,.5), [oval(.3,.35)]),
        'N': sh.Polygon([(0,0),(0,1),(.19,1),(.79,.34),(.79,1),(1,1),(1,0),(.81,0),(.21,.66),(.21,0)]),
    }
    font = {}
    for key, shape in shapes.items():
        shape = sh.orient_polygons(shape)
        tris = sh.orient_polygons(sh.constrained_delaunay_triangles(shape))
        faces = [list(t.exterior.coords)[:-1] for t in tris.geoms]
        sides = [(a, b) for r in [shape.exterior, *shape.interiors] for a, b in zip(r.coords, r.coords[1:])]
        font[key] = faces, sides
    return font


def _mark(mesh, font, point, text, center, z, h, raised=False, curved=False):
    u = center - (len(text.replace(' ', '')) * .96 + text.count(' ') * .38 - .18) * h / 2
    for ch in text:
        if ch == ' ':
            u += .38 * h
            continue
        def p(x, y, d=.034 if raised else .003):
            return point(u + .78 * x * h, d, z + y * h)

        faces, sides = font[ch]
        for tri in faces:
            mesh.face('ivory', [p(x, y) for x, y in tri])
        if raised:
            for a, b in sides:
                start, end = p(*a, -.003), p(*b, -.003)
                if curved and a[0] != b[0] and a[1] != b[1]:
                    mesh.face('stone_warm', [start, end, p(*b)])
                    mesh.face('stone_warm', [start, p(*b), p(*a)])
                else:
                    mesh.quad('stone_warm', start, end, p(*b), p(*a))
        if ch == 'A':
            line = ((0, -.15), (2.23, -.15), (2.23, -.065), (0, -.065))
            mesh.face('ivory', [p(*pt) for pt in line])
            if raised:
                for a, b in zip(line, line[1:] + line[:1]):
                    mesh.quad('stone_warm', p(*a, -.003), p(*b, -.003), p(*b), p(*a))
        u += .96 * h


def _blade(f, font, u):
    height = 21.28
    f.box('iron', u - .062, u + .062, height - .18, height + .18, 0, .245, True)
    f.box('bronze', u - .045, u + .045, height - .34, height + .34, .21, .89, True)
    for side in (-1, 1):
        def project(x, d, z):
            return f.p(u + side * (.049 + d), .55 - side * x, z)
        f.mesh.quad(DARK, project(-.32,0,height-.32), project(.32,0,height-.32),
                    project(.32,0,height+.32), project(-.32,0,height+.32))
        _mark(f.mesh, font, project, 'BE AT', 0, height + .024, .124)
        _mark(f.mesh, font, project, 'ONE', 0, height - .178, .166)


def _lantern(f, u):
    f.box('iron', u - .038, u + .038, 19.34, 19.416, 0, .482, True)
    x, y, z = f.p(u, .455, 19.39)
    f.mesh.cylinder('iron', x, y, z, .09, .145, .083, 4)
    f.mesh.cylinder('window_warm', x, y, z + .083, .138, .193, .301, 4)
    f.mesh.cylinder('iron', x, y, z + .384, .218, .047, .142, 4)
    f.mesh.cylinder('bronze', x, y, z + .526, .045, .024, .068, 6)


def _roof(mesh, shape, exeter, party, spec):
    z, step, flue = spec['lidar_p50'], spec['lidar_p75'] - .04, spec['lidar_p95']
    # Partition the whole surveyed roof, including the slight re-entrant rear
    # corner, into coping, perimeter gutter and the raised lead field.
    deck = shape.buffer(-.22, join_style='mitre')
    field = shape.buffer(-.435, join_style='mitre')
    rim = shape.difference(deck)
    mesh.extrude_polygon_walls('render_cream', rim, z, z + .565)
    mesh.extrude_polygon_walls('stone', rim, z + .565, z + .64)
    mesh.cap_polygon('stone', rim, z + .64)
    mesh.cap_polygon('felt', deck.difference(field), z)
    mesh.extrude_polygon_walls('zinc', field, z, step)
    mesh.cap_polygon('lead', field, step)

    # Pitched rooflight over the cluster of 31 m returns above Exeter Street.
    f = exeter
    left, ridge, right = 7.18, 8.14, 9.10
    end, peak = step + .27, z + 1.10
    f.box('zinc', left - .055, right + .055, step, end, -3.28, -.705, seated=True)
    p = f.p
    for d in (-3.225, -.76):
        tri = [p(left, d, end), p(right, d, end), p(ridge, d, peak)]
        mesh.face('lead', tri if d > -1 else tri[::-1])
    for x, h, x1, h1 in ((left, end, ridge, peak), (ridge, peak, right, end)):
        for j in range(7):
            d = -.76 - (j // 2) * .81
            if j % 2:
                d, back, mat = d - .035, d - .81, 'skylight'
            else:
                back, mat = d - .035, 'zinc'
            mesh.quad(mat, p(x, d, h), p(x1, d, h1), p(x1, back, h1), p(x, back, h))
    f.box('zinc', ridge - .043, ridge + .043, peak - .033, peak + .033, -3.246, -.74, True)

    # Low western chimney; the taller returns are confined to the back party
    # edge. Model a slim extract there, not the 42 m roof of the next building.
    f.box('brick', .53, 1.12, step, z + .94, -3.57, -1.90, seated=True)
    f.box('stone_dark', .466, 1.184, z + .94, z + 1.075, -3.64, -1.83, True)
    for d in (-2.20, -2.74, -3.28):
        x, y, _ = p(.825, d, step)
        mesh.cylinder('terracotta', x, y, z + 1.075, .132, .11, .42, 9)
        mesh.cylinder('terracotta', x, y, z + 1.495, .135, .135, .083, 9, top_m='iron')
    party.box('zinc', 3.75, 4.94, step, step + .64, -1.21, -.52, seated=True)
    x, y, _ = party.p(4.35, -.865, step)
    mesh.cylinder('steel', x, y, step + .64, .234, .234, flue - step - .87, 10)
    for h in (step + .82, flue - 1.5, flue - .29):
        mesh.cylinder('zinc', x, y, h, .254, .254, .053, 10)
    mesh.cylinder('iron', x, y, flue - .23, .212, .212, .14, 10)
    mesh.cylinder('zinc', x, y, flue - .09, .285, .115, .09, 10)


def build_refined(spec):
    mesh = ArchMesh(spec['label'])
    poly = spec['polygons'][0]
    edges = poly['edges']
    street, yard = _street(mesh, edges)
    exeter, bow, wellington = street
    base, datum, roof = spec['z_ground_min'] - 1.5, spec['z_ground_min'] - .04, spec['lidar_p50']
    original = sh.Polygon(poly['exterior'])
    outline = sh.Polygon(poly['exterior'][:2] + bow.xy + poly['exterior'][5:])
    mesh.extrude_polygon_walls('granite_dark', original, base, datum)
    for triangle in sh.constrained_delaunay_triangles(original).geoms:
        ring = sh.orient_polygons(triangle).exterior.coords
        mesh.face('granite_dark', [(x, y, base) for x, y in ring[-2::-1]])
    for section in (bow.xy[:6], bow.xy[5:]):
        mesh.face('granite_dark', [(x, y, datum) for x, y in reversed(section)])
    for edge in edges:
        if edge['is_party_wall']:
            a, b = edge['p0'], edge['p1']
            mesh.quad('stock', (*a, datum), (*b, datum), (*b, roof), (*a, roof))

    # Five display lights beyond the side door, one continuous curved shop
    # window, then a single large light and the main door up Wellington Street.
    pitch = (exeter.length - 1.74) / 5
    _shop(exeter, [(.28, 1.63, True)] + [(1.74 + i*pitch + .11, 1.74 + (i+1)*pitch - .11, False)
                                        for i in range(5)], datum)
    _shop(bow, [(.15, bow.length - .15, False)], datum)
    _shop(wellington, [(.17, 2.32, False), (2.58, wellington.length - .29, True)], datum)
    _course(street, HEAD, [(DARK, .16, HEAD), ('iron', .16, 20.09), (DARK, .127, 20.11),
                           (DARK, .127, 20.58), ('iron', .20, 20.61), (DARK, .20, 20.67),
                           (DARK, .272, 20.71), ('iron', .272, 20.78), ('lead', .072, 20.82),
                           ('stone', .072, 20.887), ('stone', 0, 20.887)])
    font = _type()
    for f in street:
        _mark(mesh, font, lambda u, d, z: f.p(u, .127 + d, z),
              'BE AT ONE', f.length / 2, 20.228, .265, raised=True, curved=f is bow)
    _blade(exeter, font, .34)
    _blade(wellington, font, wellington.length - .245)
    _lantern(exeter, .15)

    # The rear opening faces the narrow lightwell between the two neighbours.
    center = yard.length / 2
    a, b = center - .55, center + .55
    top = _entry(yard, a, b, datum, True)
    yard.panel('stock', 0, a, datum, top)
    yard.panel('stock', b, yard.length, datum, top)
    yard.panel('stock', 0, yard.length, top, 20.887)
    x, y, _ = yard.p(.29, .092, 0)
    mesh.cylinder('iron', x, y, datum, .055, .055, roof - datum - .28, 8)
    mesh.cylinder('iron', x, y, roof - .28, .064, .142, .19, 8)
    for h in (17.4, 20.73, 23.96, 27.03, 29.72):
        yard.box('iron', .207, .373, h, h + .045, 0, .155)

    exeter_bays = [((k + .5) * exeter.length / 5, 1.405) for k in range(5)]
    for level, (lo, hi) in enumerate(((20.887, 24.025), (24.025, 26.735), (27.505, 29.49))):
        _upper(exeter, exeter_bays, level, lo, hi)
        _upper(bow, [(bow.length / 2, 1.412)], level, lo, hi)
        _upper(wellington, [(wellington.length / 2, 2.576)], level, lo, hi, tripartite=True)
        _upper(yard, [(center, 1.024)], level, lo, hi, rear=True)
    yard.panel('stock', 0, yard.length, 26.735, 27.505)
    yard.panel('stock', 0, yard.length, 29.49, roof)
    _course(street, 26.735, [('render_cream', .052, 26.755), ('render_cream', .052, 27.23),
                             ('stone', .309, 27.23), ('ivory', .309, 27.365), ('stone', .354, 27.407),
                             ('lead', .354, 27.46), ('lead', 0, 27.505)])
    for f in street:
        count = round(f.length / .375)
        for i in range(count):
            x = (i + .5) * f.length / count
            f.box('ivory', x - .073, x + .073, 27.117, 27.23, .052, .244)
        f.panel('render_cream', 0, f.length, 29.49, roof)
    e = edges[5]
    party = _Front(mesh, [e['p0'], e['p1']], [e['z_ground_0'], e['z_ground_1']])
    _roof(mesh, outline, exeter, party, spec)
    return [spec['label'], mesh.v, mesh.f, mesh.material, mesh.palette]
