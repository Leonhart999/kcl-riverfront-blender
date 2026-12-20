"""Essex Street apartments, Temple (OSM 485346082).

The three party lines follow the notch in 98485772. Local LiDAR sections show
high ground along the street, a low rear court, a shorter return at its south
end and a raised strip on the ridge. Fenestration, entrance, roof fittings and
finishes are inferred; the OSM tags specify brick, five floors and two in the roof.
"""
from math import cos, hypot, pi, sin

from refined_buildings.common import ArchMesh


def _join(mesh, material, outer, inner):
    """Connect two corresponding, outward-facing outlines (also used for reveals)."""
    for i in range(len(outer)):
        mesh.quad(material, outer[i - 1], outer[i], inner[i], inner[i - 1])


class _Wall:
    """An elevation in the building frame, with positive d toward the viewer."""

    def __init__(self, mesh, x, y, dx, dy):
        self.mesh = mesh
        self.frame = x, y, dx, dy, dy, -dx

    def p(self, u, d, z):
        x, y, dx, dy, nx, ny = self.frame
        return x + u * dx + d * nx, y + u * dy + d * ny, z

    def box(self, m, l, r, d0, d1, b, t, **kw):
        self.mesh.box_local(m, *self.frame, l, r, d0, d1, b, t, **kw)

    def rect(self, l, r, b, t, d):
        return [self.p(u, d, z) for u, z in ((l, b), (r, b), (r, t), (l, t))]

    def panel(self, m, l, r, b, t, d=0):
        if r > l and t > b:
            self.mesh.face(m, self.rect(l, r, b, t, d))

    def wall(self, m, l, r, b, t, holes, d=0):
        # Only the piers and spandrels are masonry. No backing plane across glass.
        for a, c, sill, head in holes:
            if head <= b or sill >= t:
                continue
            self.panel(m, l, a, b, t, d)
            self.panel(m, a, c, b, sill, d)
            self.panel(m, a, c, head, t, d)
            l = c
        self.panel(m, l, r, b, t, d)

    def sash(self, l, r, b, t, glass, d=0, street=False, attic=False):
        edge = self.rect(l, r, b, t, d)
        reveal = .085 if attic else .145
        for m, inset, depth in (('lead' if attic else 'brick_dark', 0, reveal),
                                ('ivory', .066, reveal), ('trim', .085, reveal + .055)):
            inner = self.rect(l + inset, r - inset, b + inset, t - inset, d - depth)
            _join(self.mesh, m, edge, inner)
            edge = inner
        g = d - reveal - .055
        self.box(glass, l + .085, r - .085, g - .025, g, b + .085, t - .085)
        mid = (t + b) / 2
        self.box('ivory', l + .063, r - .063, g - .012, g + .076, mid - .033, mid + .033)
        for fraction in ((1 / 3, 2 / 3) if street else (.5,)):
            u = l + (r - l) * fraction
            self.box('ivory', u - .015, u + .015, g - .009, g + .037, b + .072, t - .072)
        if street:
            for z in ((b + mid) / 2, (mid + t) / 2):
                self.box('ivory', l + .072, r - .072, g - .006, g + .028, z - .014, z + .014)
        self.box('zinc' if attic else 'stone_warm', l - .07, r + .07, d - .03,
                 d + (.085 if attic else .15), b - .105, b + .008)
        if not attic:
            # Splayed heads in rubbed brick, with a small central key on Essex Street.
            head = [(l, t), (r, t), (r + .14, t + .21), (l - .14, t + .21)]
            face = [self.p(x, .045, z) for x, z in head]
            self.mesh.face('brick_red', face)
            _join(self.mesh, 'brick_dark', [self.p(x, 0, z) for x, z in head], face)
            if street:
                x = (l + r) / 2
                self.box('stone_warm', x - .095, x + .095, .018, .088, t - .012, t + .255)

    def drain(self, x, b, t):
        px, py, _ = self.p(x, .14, b)
        self.mesh.cylinder('iron', px, py, b, .059, .059, t - b - .24, 8)
        self.mesh.cylinder('iron', px, py, t - .25, .063, .167, .25, 8)
        for i in range(5):
            z = b + .48 + i * (t - b - 1.4) / 4
            self.box('iron', x - .081, x + .081, -.015, .212, z, z + .053)


def _entrance(w, c, z, top):
    """Round-headed opening, recessed double doors and radial fanlight."""
    radius, spring = .98, z + 2.14
    l, r = c - radius, c + radius
    w.box('stone_dark', l - .19, r + .19, -.5, .48, z - .34, z)
    w.box('timber_dark', l, r, -.48, -.39, z, spring)
    for x, sign in ((l, -1), (r, 1)):
        a, b = sorted((x, x + sign * .245))
        w.box('stone_warm', a, b, -.43, .165, z, spring)
        w.box('stone_dark', a - .04, b + .04, -.03, .225, z - .15, z + .25)
        w.box('stone', a - .055, b + .055, -.04, .235, spring - .13, spring + .015)
        center = x - sign * .49
        for lo, hi in ((.18, .79), (.94, 1.94)):
            outer = w.rect(center - .35, center + .35, z + lo, z + hi, -.39)
            inner = w.rect(center - .30, center + .30, z + lo + .05, z + hi - .05, -.335)
            _join(w.mesh, 'bronze', outer, inner)
            w.mesh.face('timber_dark', inner)
        hand = c + sign * .10
        w.box('gold', hand - .023, hand + .023, -.4, -.28, z + .87, z + 1.16)
        w.box('bronze', center - .425, center + .425, -.405, -.365, z + .036, z + .125)
    w.box('bronze', c - .024, c + .024, -.407, -.346, z + .012, spring - .035)
    w.box('timber_dark', l - .025, r + .025, -.415, -.282, spring - .061, spring + .041)
    w.box('bronze', r + .33, r + .56, -.015, .062, z + 1.16, z + 1.49)
    for i in range(4):
        w.box('gold', r + .38, r + .51, .055, .075, z + 1.2 + .063 * i, z + 1.225 + .063 * i)

    def arc(i, rad, d):
        a = pi * i / 15
        return w.p(c - rad * cos(a), d, spring + rad * sin(a))

    for i in range(15):
        j = i + 1
        # The brick spandrels end at the intrados, not at a rectangular lintel.
        w.mesh.quad('brick', arc(i, radius, 0), arc(j, radius, 0),
                    w.p(c - radius * cos(pi * j / 15), 0, top),
                    w.p(c - radius * cos(pi * i / 15), 0, top))
        key = i == 7
        d = .245 if key else .165
        outline = [(i, radius), (j, radius), (j, 1.225), (i, 1.225)]
        front = [arc(k, rad, d) for k, rad in outline]
        w.mesh.face('stone' if key else ('stone_warm' if i % 2 else 'trim'), front)
        w.mesh.quad('trim', front[1], front[0], arc(i, radius, -.39), arc(j, radius, -.39))
        w.mesh.quad('stone_dark', front[3], front[2], arc(j, 1.225, 0), arc(i, 1.225, 0))
        if key:
            for a, b in ((3, 0), (1, 2)):
                w.mesh.quad('stone', front[b], front[a], arc(*outline[a], .165), arc(*outline[b], .165))
        w.mesh.face('glass_clear', [w.p(c, -.39, spring), arc(j, radius, -.39), arc(i, radius, -.39)])
        if i and i % 2 == 0:
            spoke = [(i - .65, .09), (i + .65, .09), (i + .065, radius), (i - .065, radius)]
            face = [arc(k, r, -.354) for k, r in spoke]
            _join(w.mesh, 'bronze', [arc(k, r, -.39) for k, r in spoke], face)
            w.mesh.face('bronze', face)
    w.box('bronze', c - .115, c + .115, -.41, -.314, spring, spring + .115)


def _balcony(w, x, sill, full):
    hw, depth, h = (1.13, .76, .94) if full else (.94, .31, .61)
    l, r = x - hw, x + hw
    w.box('stone_warm', l - .055, r + .055, -.024, depth + .06, sill - .165, sill - .018)
    for u in (l, r):
        w.box('iron', u - .022, u + .022, -.018, depth - .028, sill + h - .044, sill + h)
        if full:
            w.box('stone_dark', u - .073, u + .073, -.017, depth * .67, sill - .39, sill - .12)
            for i in range(1, 5):
                d = depth * i / 5
                w.box('iron', u - .013, u + .013, d - .013, d + .013, sill - .025, sill + h - .02)
    for z in (sill + .052, sill + h - .043):
        w.box('iron', l - .026, r + .026, depth - .028, depth + .028, z, z + .043)
    for i in range(15):
        u = l + (r - l) * i / 14
        w.box('iron', u - .014, u + .014, depth - .014, depth + .014, sill - .028, sill + h - .024)


def _street(w, width, base, floors):
    c = width / 2
    bays = [c + i * 2.65 + (.35 if i > 0 else -.35 if i < 0 else 0) for i in range(-4, 5)]
    z = floors[0]
    w.panel('granite_dark', 0, width, base, z)
    for level, (bottom, top) in enumerate(zip(floors, floors[1:])):
        holes = []
        for i, x in enumerate(bays):
            if level == 0 and i == 4:
                holes.append((c - .98, c + .98, z, top))
                _entrance(w, c, z, top)
                continue
            hw = .83 if i in (1, 4, 7) else .685
            sill = bottom + (.83, .48, .63, .66, .61)[level]
            if level == 1 and i == 4:
                sill = bottom + .18
            head = top - (.7 if level == 4 else .57)
            hole = x - hw, x + hw, sill, head
            holes.append(hole)
            glass = ('pane', 'smoke', 'pane', 'glass', 'smoke')[(3 * i + level) % 5]
            w.sash(*hole, glass, street=True)
            if level == 1 and i in (1, 4, 7):
                _balcony(w, x, sill, i == 4)
        if not level:
            w.wall('stone_dark', 0, width, z, z + .39, holes)
            bottom += .39
        w.wall('brick', 0, width, bottom, top, holes)
    for l, r in ((.045, c - 1.21), (c + 1.21, width - .045)):
        w.box('stone_warm', l, r, -.018, .11, z + .31, z + .445)
    for x in (.34, width - .34):
        w.drain(x, z - .27, floors[-1] - .31)
    for height, h, proj, mat in ((floors[1] - .14, .17, .19, 'stone_warm'),
                                  (floors[2] - .06, .095, .082, 'trim'),
                                  (floors[4] - .11, .14, .135, 'stone_warm'),
                                  (floors[-1] - .422, .152, .135, 'trim'),
                                  (floors[-1] - .27, .105, .225, 'stone_warm'),
                                  (floors[-1] - .165, .119, .335, 'stone'),
                                  (floors[-1] - .046, .078, .35, 'lead')):
        w.box(mat, .018, width - .018, -.012, proj, height, height + h)
    return bays


def _court_windows(w, l, r, levels, count, door=False):
    for level, (b, t) in enumerate(zip(levels, levels[1:])):
        holes = []
        for i in range(count):
            u = l + (i + .5) * (r - l) / count
            if door and level == 0 and i == count - 1:
                hole = u - .61, u + .61, b + .16, b + 2.57
                _join(w.mesh, 'trim', w.rect(*hole, 0), w.rect(*hole, -.26))
                w.panel('timber_dark', *hole, -.26)
                w.box('stone_dark', u - .68, u + .68, 0, .32, b - .04, b + .16)
                w.box('bronze', u + .36, u + .4, -.27, -.16, b + 1, b + 1.29)
                w.box('glass', u - .48, u + .48, -.265, -.244, b + 1.38, b + 2.39)
            else:
                hole = u - .575, u + .575, b + .72, min(b + 2.65, t - .44)
                w.sash(*hole, 'smoke' if (i + level) % 3 else 'pane')
            holes.append(hole)
        w.wall('stock', l, r, b, t, holes)


def _dormer(w, x, eave, pitch, setback, hw, height):
    """Triangular cheeks intersect the pitch exactly behind the recessed sash."""
    d = -setback
    b = eave + pitch * setback
    t = b + height
    l, r = x - hw, x + hw
    back = d - height / pitch
    hole = l + .155, r - .155, b + .16, t - .125
    w.wall('lead', l, r, b, t, [hole], d)
    w.sash(*hole, 'glass', d=d, attic=True)
    for u in (l, r):
        cheek = [w.p(u, d, b), w.p(u, d, t), w.p(u, back, t)]
        w.mesh.face('lead', cheek if u == l else cheek[::-1])
    w.box('zinc', l - .075, r + .075, back - .11, d + .115, t - .012, t + .106, top_m='lead')


def _roof_light(mesh, x, y, hw, hd, slope):
    def rim(inset, z):
        return [(x + i * (hw - inset), y + j * (hd - inset), slope(y + j * (hd - inset)) + z)
                for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    curb = rim(.04, .16)
    glass = rim(.13, .12)
    _join(mesh, 'lead', rim(0, 0), curb)
    _join(mesh, 'zinc', curb, glass)
    mesh.face('skylight', glass)
    for u in (x - hw / 3, x + hw / 3):
        mesh.face('steel', [(a, b, slope(b) + .135) for a, b in
                            ((u - .025, y - hd + .1), (u + .025, y - hd + .1),
                             (u + .025, y + hd - .1), (u - .025, y + hd - .1))])


def _ridge_housing(mesh, slope, peak):
    # The high, almost level LiDAR returns span about 11.6 x 3 m behind the crest.
    corners = [(7.22, 5.08), (18.92, 5.08), (18.92, 8.06), (7.22, 8.06)]
    _join(mesh, 'lead', [(x, y, slope(y)) for x, y in corners],
          [(x, y, peak - 1.02) for x, y in corners])
    mesh.block('iron', 13.07, 6.57, peak - 1.02, 11.7, 2.98, .925)
    mesh.block('zinc', 13.07, 6.57, peak - .105, 11.89, 3.16, .105, top='lead')
    for w in (_Wall(mesh, 7.22, 5.08, 1, 0), _Wall(mesh, 18.92, 8.06, -1, 0)):
        for i in range(11):
            u = i * 1.17
            w.box('zinc', u - .042, u + .042, -.014, .063, peak - 1.095, peak - .09)
        for i in range(4):
            z = peak - .89 + .2 * i
            w.box('slate', .018, 11.682, -.02, .049, z, z + .065)
    for i in range(1, 10):
        mesh.block('zinc', 7.22 + i * 1.17, 6.57, peak - .01, .055, 3.09, .042)


def build_refined(spec):
    mesh = ArchMesh(spec['label'])
    parcel = spec['polygons'][0]
    a, b, c, d, _ = parcel['exterior']
    width = hypot(b[0] - a[0], b[1] - a[1])
    ux, uy = (b[0] - a[0]) / width, (b[1] - a[1]) / width

    def local(p):
        x, y = p[0] - a[0], p[1] - a[1]
        return x * ux + y * uy, y * ux - x * uy

    # x runs south down Essex Street, y goes into the plot. The back edge is
    # skew, so intersect every transverse roof and wall cut with the real sides.
    cx, cy = local(c)
    dx, dy = local(d)

    def left(y):
        return dx * y / dy

    def right(y):
        return width + (cx - width) * y / cy

    def rear(x):
        return dy + (cy - dy) * (x - dx) / (cx - dx)

    edge = parcel['edges'][0]
    grade = (edge['z_ground_0'] + edge['z_ground_1']) / 2
    base = spec['z_ground_min'] - 1.5
    threshold = grade + .16
    eave, ridge, peak = spec['lidar_p50'] - 2.74, spec['lidar_p75'], spec['lidar_p95']
    crest, depth, cut = 4.7, 12.6, 15.3
    back_eave = spec['lidar_p50'] - 1.33
    front_pitch = (ridge - eave) / crest
    rear_pitch = (ridge - back_eave) / (depth - crest)

    def slope(y):
        return ridge - (y - crest) * rear_pitch

    def lean(y):
        return 20.85 - (y - depth) * .276

    floors = [threshold + z for z in (0, 3.62, 6.97, 10.18, 13.27)] + [eave]
    front = _Wall(mesh, 0, 0, 1, 0)
    bays = _street(front, width, base, floors)
    mesh.quad('concrete', (0, 0, base), (dx, dy, base), (cx, cy, base), (width, 0, base))

    # Unequal saltbox pitches. The two planes meet along one exact ridge line.
    for y0, y1, z0, z1, m in ((0, crest, eave, ridge, 'slate_dark'),
                                (crest, depth, ridge, back_eave, 'slate')):
        mesh.quad(m, (left(y0), y0, z0), (right(y0), y0, z0),
                  (right(y1), y1, z1), (left(y1), y1, z1))
        for side in (left, right):
            for wall_m, low0, low1, high0, high1 in (
                    ('brick', base, base, z0 - .16, z1 - .16),
                    ('trim', z0 - .16, z1 - .16, z0, z1)):
                face = [(side(y0), y0, low0), (side(y1), y1, low1),
                        (side(y1), y1, high1), (side(y0), y0, high0)]
                mesh.face(wall_m, face if side is right else face[::-1])
    front.box('lead', left(crest + .12), right(crest - .12), -crest - .12, -crest + .12,
              ridge - .16, ridge + .085)
    for i, x in enumerate(bays):
        _dormer(front, x, eave, front_pitch, .42, .81, 1.84)
        if i % 2 == 1:
            _dormer(front, x, eave, front_pitch, 2.54, .675, 1.53)
    _ridge_housing(mesh, slope, peak)
    for x in (.96, width - .69):
        foot = slope(7.75) - .1
        mesh.chimney_stack(x, 6.36, foot, l=2.66, w=.74, h=peak - foot - .77,
                           ang=pi / 2, cap_m='stone_dark', n_pots=4)

    # Rear T-junction: lower court deck and lean-to cover the remaining parcel
    # right up to all three party lines, without projecting into the neighbour.
    x0, x1, yc = left(depth), right(depth), rear(cut)
    mesh.quad('york', (x0, depth, grade), (cut, depth, grade), (cut, yc, grade), (dx, dy, grade))
    mesh.quad('lead', (cut, depth, lean(depth)), (x1, depth, lean(depth)),
              (cx, cy, lean(cy)), (cut, yc, lean(yc)))
    for p, q, h0, h1 in (((x1, depth), (cx, cy), lean(depth), lean(cy)),
                         ((cx, cy), (cut, yc), lean(cy), lean(yc)),
                         ((cut, yc), (dx, dy), grade, grade),
                         ((dx, dy), (x0, depth), grade, grade)):
        mesh.quad('stock', (*p, base), (*q, base), (*q, h1), (*p, h0))
    for x in (17.78, 22.68):
        _roof_light(mesh, x, 15.06, 1.37, .94, lean)
    wing = _Wall(mesh, cut, yc, 0, -1)
    _court_windows(wing, 0, yc - depth, [grade, 10.67, 13.65, 16.58, 19.46], 2)
    mesh.quad('trim', (cut, yc, 19.46), (cut, depth, 19.46),
              (cut, depth, lean(depth)), (cut, yc, lean(yc)))
    back = _Wall(mesh, x1, depth, -1, 0)
    _court_windows(back, x1 - cut, x1 - x0, [grade, *floors[1:5]], 5, door=True)
    back.panel('stock', 0, x1 - cut, lean(depth), floors[4])
    _court_windows(back, 0, x1 - x0, [floors[4], back_eave], 9)
    back.drain(x1 - cut + .29, grade, back_eave - .16)
    back.box('lead', .025, x1 - x0 - .025, -.02, .155, back_eave - .175, back_eave + .015)
    for x in bays[::2]:
        _dormer(back, x1 - x, back_eave, rear_pitch, .53, .91, 1.72)
    for x in (4.24, 9.48, 15.63, 20.95):
        _roof_light(mesh, x, 8.81, .91, .57, slope)

    mesh.v = [(a[0] + ux * x - uy * y, a[1] + uy * x + ux * y, z) for x, y, z in mesh.v]
    return [spec['label'], mesh.v, mesh.f, mesh.material, mesh.palette]
