"""Wellington Street: one stair bay between 196657749 and 99952348.

The Survey of London describes the uniform east-side group, not this door:
https://www.british-history.ac.uk/survey-london/vol36/pp226-229
Joinery and rooflight are inferred. Storey lines follow the two adjoining
models; the high middle and low yard return follow the local 1 m DSM.
"""
from math import cos, dist, pi, sin

from refined_buildings.common import ArchMesh


def _mix(a, b, f):
    return tuple(x + f * (y - x) for x, y in zip(a, b))


def _wall(mesh, a, b, base, za, zb):
    mesh.quad('stock', (*a, base), (*b, base), (*b, zb), (*a, za))


class _End:
    """An exposed short edge. Positive d is outwards, u runs left to right."""

    def __init__(self, mesh, a, b):
        self.mesh = mesh
        self.width = dist(a, b)
        u, v = ((y - x) / self.width for x, y in zip(a, b))
        self.axes = (*a, u, v, v, -u)

    def point(self, u, z, d=0):
        x, y, dx, dy, nx, ny = self.axes
        return x + u * dx + d * nx, y + u * dy + d * ny, z

    def depth(self, p):
        x, y, _, _, nx, ny = self.axes
        return (x - p[0]) * nx + (y - p[1]) * ny

    def box(self, m, a, b, lo, hi, back, front):
        self.mesh.box_local(m, *self.axes, a, b, back, front, lo, hi)

    def rect(self, a, b, lo, hi, d=0):
        return [self.point(u, z, d) for u, z in ((a, lo), (b, lo), (b, hi), (a, hi))]

    def panel(self, m, *bounds):
        self.mesh.face(m, self.rect(*bounds))

    def frame(self, bounds, layers):
        """Contiguous mitred returns from the hole to its recessed inner edge."""
        outer = self.rect(*bounds)
        a, b, lo, hi, _ = bounds
        for m, inset, depth in layers:
            a, b, lo, hi = a + inset, b - inset, lo + inset, hi - inset
            inner = self.rect(a, b, lo, hi, depth)
            for i in range(4):
                self.mesh.quad(m, outer[i - 1], outer[i], inner[i], inner[i - 1])
            outer = inner
        return a, b, lo, hi, depth

    def course(self, m, a, b, z, section):
        # The two end caps stop short of the party lines even at maximum throw.
        l, r = ([self.point(u, z + h, d) for d, h in section] for u in (a, b))
        for i in range(1, len(l)):
            self.mesh.quad(m, l[i - 1], r[i - 1], r[i], l[i])
        self.mesh.face(m, l)
        self.mesh.face(m, r[::-1])

    def relief(self, m, outline, back, front):
        near, far = ([self.point(u, z, d) for u, z in outline] for d in (front, back))
        self.mesh.face(m, near)
        for i in range(len(near)):
            self.mesh.quad(m, far[i - 1], far[i], near[i], near[i - 1])


def _door(w, bounds):
    a, b, lo, hi, d = w.frame(bounds, [('shopfront_dark', .058, -.264),
                                        ('bronze', .012, -.249), ('timber_dark', .015, -.312)])
    mid = (a + b) / 2
    w.panel('shopfront_dark', a, b, lo, hi, d)
    # Six fielded timber panels, a brass letter flap on the broad lock rail,
    # and a round pull on the right-hand stile. No invented address or shop sign.
    for x, y in ((a + .091, mid - .041), (mid + .041, b - .091)):
        for z0, z1 in ((lo + .155, lo + .734), (lo + .955, hi - .542), (hi - .435, hi - .092)):
            field = w.frame((x, y, z0, z1, d), [('iron', .013, d + .026),
                                             ('shopfront_dark', .022, d + .009),
                                             ('bronze', .012, d + .017)])
            w.panel('timber_dark', *field)
    w.box('bronze', a + .018, b - .018, lo + .018, lo + .088, d - .005, d + .009)
    w.box('gold', mid - .159, mid + .159, lo + .803, lo + .881, d - .003, d + .018)
    w.box('shopfront_dark', mid - .126, mid + .126, lo + .828, lo + .856, d + .012, d + .023)
    for radius, depth, mat in ((.043, .019, 'bronze'), (.031, .076, 'gold')):
        circle = [(b - .053 + radius * cos(i * pi / 5), lo + 1.01 + radius * sin(i * pi / 5))
                  for i in range(10)]
        w.relief(mat, circle, d if mat == 'bronze' else d + .019, d + depth)


def _fanlight(w, c, z, r, head):
    """A semicircular hole with a rolled archivolt, curved soffit and radial bars."""
    def arc(radius, d):
        return [w.point(c + radius * cos(i * pi / 15), z + radius * sin(i * pi / 15), d)
                for i in range(16)]

    outer = arc(r + .128, 0)
    for i in range(15):
        p, q = outer[i + 1], outer[i]
        w.mesh.quad('stone_warm', p, q, (*q[:2], head), (*p[:2], head))
    for m, radius, depth in (('trim', r + .128, .072), ('stone_warm', r + .104, .098),
                             ('render_cream', r + .029, .098), ('trim', r, .053),
                             ('stone_warm', r, -.264), ('shopfront_dark', r - .053, -.264),
                             ('bronze', r - .074, -.334)):
        inner = arc(radius, depth)
        for i in range(15):
            w.mesh.quad(m, outer[i], outer[i + 1], inner[i + 1], inner[i])
        outer = inner
    w.relief('window_warm', [(c + (r - .074) * cos(i * pi / 15), z + (r - .074) * sin(i * pi / 15))
                             for i in range(16)], -.349, -.334)
    for i in range(1, 5):
        x, y = cos(i * pi / 5), sin(i * pi / 5)
        bar = [(c + t * x - s * y, z + t * y + s * x)
               for t, s in ((.06, -.012), (r - .07, -.012), (r - .07, .012), (.06, .012))]
        w.relief('bronze', bar, -.334, -.302)
    w.relief('gold', [(c + .078 * cos(i * pi / 8), z + .078 * sin(i * pi / 8))
                      for i in range(9)], -.334, -.286)


def _entrance(w, edge, base):
    W, c = w.width, w.width / 2
    z = (edge['z_ground_0'] + edge['z_ground_1']) / 2 + .16
    a, b = .18, W - .18
    spring, head = z + 2.34, 20.79
    w.panel('granite_dark', 0, W, base, z)
    w.course('granite_dark', a - .026, b + .026, z,
             [(0, -.29), (.19, -.29), (.19, -.023), (.165, 0), (0, 0)])
    # Only the two jambs and tread return into the opening. Above the door
    # the reveal continues around the fanlight, not across it as a flat lintel.
    face, back = (w.rect(a, b, z, spring, depth) for depth in (0, -.264))
    for i in (0, 1, 3):
        j = (i + 1) % 4
        w.mesh.quad('stone_dark' if i == 0 else 'stone_warm', face[i], face[j], back[j], back[i])
    _door(w, (a, b, z, spring - .115, -.264))
    w.course('shopfront_dark', a, b, spring,
             [(-.264, -.115), (-.223, -.115), (-.223, -.044), (-.201, -.025), (-.201, 0), (-.35, 0)])
    _fanlight(w, c, spring, c - a, head)
    for l, r in ((0, a), (b, W)):
        w.panel('stone_warm', l, r, z, spring)
        u = (l + r) / 2
        w.panel('stone_warm', l if l == 0 else b + .128, a - .128 if l == 0 else r, spring, head)
        p0, p1 = (u - .044, u + .079) if l == 0 else (u - .079, u + .044)
        s0, s1 = (u - .044, u + .063) if l == 0 else (u - .063, u + .044)
        b0, b1 = (u - .021, u + .035) if l == 0 else (u - .035, u + .021)
        w.box('granite_dark', p0, p1, z - .22, z + .328, -.005, .102)
        w.box('shopfront_dark', s0, s1, z + .328, spring - .118, -.008, .071)
        w.box('bronze', b0, b1, z + .397, spring - .194, .064, .086)
        w.course('trim', p0, p1, spring,
                 [(0, -.118), (.08, -.118), (.123, -.044), (.123, 0), (0, 0)])
    w.panel('shopfront_dark', 0, W, head, 21.76)
    field = w.frame((.154, W - .154, head + .082, 21.355, 0),
                    [('bronze', .028, .049), ('shopfront_dark', .042, .014)])
    w.panel('timber_dark', *field)
    w.course('trim', .035, W - .134, 21.428,
             [(0, 0), (.117, 0), (.147, .078), (.218, .09), (.229, .16),
              (.336, .174), (.336, .262), (.089, .332), (0, .332)])


def _sash(w, sill, head, width, street=False, guard=False):
    a = (w.width - width) / 2
    b = w.width - a
    w.panel('stock', 0, a, sill, head)
    w.panel('stock', b, w.width, sill, head)
    d = -.137 if street else -.112
    l, r, low, high, _ = w.frame((a, b, sill, head, 0), [
        ('stone_warm' if street else 'stock', 0, d), ('ivory', .044, d)])
    mid = (low + high) / 2
    for z0, z1, depth, mat in ((low, mid, d - .047, 'pane'), (mid, high, d - .012, 'glass')):
        x, y, bot, top, gd = w.frame((l, r, z0, z1, d), [
            ('trim', .008, depth), ('ivory', .034, depth), ('trim', .012, depth - .021)])
        w.box(mat, x, y, bot, top, gd - .016, gd)
        c, h = (x + y) / 2, (bot + top) / 2
        w.box('ivory', c - .012, c + .012, bot, top, gd - .002, gd + .025)
        if street and head - sill > 2:
            w.box('ivory', x, y, h - .013, h + .013, gd - .004, gd + .031)
    proj = .26 if guard else .132 if street else .08
    w.course('trim', a - .067, b + .067, sill,
             [(0, -.141), (proj - .027, -.141), (proj, -.11), (proj, -.025), (0, 0)])
    if street:
        for i in range(7):
            # Gauged red brick jack arch with a narrow pale key.
            s, t = (i + .024) / 7, (i + .976) / 7
            top = head + (.272 if i == 3 else .205)
            shape = [(a - .022 + j * (width + .044), head) for j in (s, t)]
            shape += [(a - .132 + j * (width + .264), top) for j in (t, s)]
            w.relief('stone_warm' if i == 3 else 'brick_red', shape, 0, .079 if i == 3 else .033)
    else:
        w.box('brick', a - .048, b + .048, head + .002, head + .147, 0.0, .027)
    if guard:
        for x in (a, b):
            w.box('iron', x - .018, x + .018, sill + .756, sill + .798, -.006, .213)
        for i in range(8):
            x = a + (b - a) * i / 7
            w.box('iron', x - .013, x + .013, sill - .033, sill + .765, .181, .209)
        for h in (.094, .753):
            w.box('iron', a - .031, b + .031, sill + h, sill + h + .052, .165, .226)


def _street(w, edge, base, cap):
    _entrance(w, edge, base)
    W = w.width
    z = 21.76
    for sill, head, width in ((22.21, 24.94, .956), (26.03, 28.385, .92), (29.39, 31.355, .864)):
        w.panel('stock', 0, W, z, sill)
        _sash(w, sill, head, width, street=True, guard=z == 21.76)
        z = head
    w.panel('stock', 0, W, z, cap - .121)
    w.panel('trim', 0, W, cap - .121, cap)
    for z in (25.427, 28.876):
        w.course('trim', .019, W - .063, z, [(0, 0), (.078, 0), (.139, .068), (.139, .135), (0, .172)])
    w.course('stone_warm', .029, W - .16, 31.85,
             [(0, 0), (.103, 0), (.153, .094), (.172, .236), (.33, .236),
              (.33, .292), (.42, .387), (.42, .468), (0, .505)])
    for i in range(4):
        x = .174 + .307 * i
        w.box('trim', x - .068, x + .068, 31.959, 32.091, .13, .274)
    w.course('trim', .017, W - .052, cap - .121, [(0, 0), (.107, 0), (.107, .082), (0, .121)])


def _yard(w, base, top, lights):
    for sill, head in lights:
        w.panel('stock', 0, w.width, base, sill)
        _sash(w, sill, head, .772)
        base = head
    w.panel('stock', 0, w.width, base, top)
    w.course('lead', .017, w.width - .017, top,
             [(0, -.167), (.087, -.167), (.134, -.099), (.134, .023), (.103, .023), (.091, 0), (0, 0)])


def _rooflight(mesh, p, q, z, ridge):
    """Glazed stair light in a real opening between the two lead deck rails."""
    profiles = [(0, 0), (.031, 0), (.324, 0), (.329, .024), (.345, .024), (.35, 0),
                (.65, 0), (.655, .024), (.671, .024), (.676, 0), (.969, 0), (1, 0)]
    last = None
    for t, rise in profiles:
        a, b = _mix(p[0], q[0], t), _mix(p[1], q[1], t)
        section = [(*_mix(a, b, f), h) for f, h in (
            (.203, z), (.203, z + .22 + rise), (.236, z + .267 + rise),
            (.472, ridge - .044 + rise), (.482, ridge), (.518, ridge),
            (.528, ridge - .044 + rise), (.764, z + .267 + rise), (.797, z + .22 + rise), (.797, z))]
        if last is None:
            mesh.face('lead', section[::-1])
        else:
            for j in range(1, len(section)):
                pane = j in (3, 7) and t in (.324, .65, .969)
                mesh.quad('skylight' if pane else 'lead', last[j - 1], last[j], section[j], section[j - 1])
        last = section
    mesh.face('lead', last)


def _roof(mesh, front, rear, north, south, base, cap, spec):
    # Each section ends *on* the skew party lines. The back of the high part
    # is square to the yard instead of parallel to Wellington Street.
    def cut(edge, offset):
        return tuple(_mix(a, b, (offset - edge.depth(a)) / (edge.depth(b) - edge.depth(a)))
                     for a, b in (north, south))

    def street(t, z, mat, rise=1):
        return cut(front, t), z, mat, rise

    def yard(t, z, mat, rise=1):
        return cut(rear, t), z, mat, rise

    z50, deck = spec['lidar_p50'], spec['lidar_p75']
    sections = [street(0, cap, 'trim', 0), street(.222, cap, 'stock', 0),
                street(.222, 32.28, 'lead'), street(.452, 32.28, 'slate_dark'),
                street(1.51, z50 + .315, 'slate'), street(2.36, deck, 'lead'),
                street(3.09, deck, 'light'), street(5.28, deck, 'lead'),
                street(5.72, deck, 'slate'), yard(4.42, z50 - .31, 'slate_dark'),
                yard(2.32, 32.22, 'lead'), yard(2.08, 32.22, None, 0)]
    # Folded lead side flashings are part of the roof skin, not strips on top
    # of a second cap. Taper them to the rear gutter and the parapet coping.
    folds = [(0, .119), (.03, .119), (.043, .032), (.109, 0),
             (.891, 0), (.957, .032), (.97, .119), (1, .119)]
    for (p, za, mat, r), (q, zb, _, s) in zip(sections, sections[1:]):
        if p != q:
            _wall(mesh, q[0], p[0], base, zb + .119 * s, za + .119 * r)
            _wall(mesh, p[1], q[1], base, za + .119 * r, zb + .119 * s)
        for j, ((u, h), (v, k)) in enumerate(zip(folds, folds[1:])):
            if j == 3 and mat == 'light':
                for f0, f1 in ((u, .203), (.797, v)):
                    mesh.quad('lead', (*_mix(*p, f0), deck), (*_mix(*p, f1), deck),
                              (*_mix(*q, f1), deck), (*_mix(*q, f0), deck))
                _rooflight(mesh, p, q, deck, spec['lidar_p95'])
                continue
            m = mat if j == 3 or not r else 'lead'
            a, b = (*_mix(*p, u), za + h * r), (*_mix(*p, v), za + k * r)
            c, d = (*_mix(*q, v), zb + k * s), (*_mix(*q, u), zb + h * s)
            if h != k or mat == 'slate' and zb < za:
                mesh.face(m, [a, b, c])
                mesh.face(m, [a, c, d])
            else:
                mesh.quad(m, a, b, c, d)
    return sections[-1][0], sections[-1][1]


def build_refined(spec):
    mesh = ArchMesh(spec['label'])
    lot = spec['polygons'][0]
    a, b, c, d = lot['exterior'][:-1]
    street, rear = _End(mesh, c, d), _End(mesh, a, b)
    base, cap = spec['z_ground_min'] - 1.5, 33.02

    # The simplified south line cuts up to 43 mm into #53. Follow its actual
    # yard corner and intersect its short return with DA; never widen the strip.
    corner = (-188.408, 242.822)
    shared = _End(mesh, corner, (-187.723, 238.633))
    tip = _mix(a, d, shared.depth(a) / (shared.depth(a) - shared.depth(d)))
    _street(street, lot['edges'][2], base, cap)
    (n, s), eave = _roof(mesh, street, rear, (c, b), (d, corner), base, cap, spec)

    # Three yard samples are at Z 25.92-26.30, below the main roof. Step the
    # two upper stair lights back behind a small lead-covered lower landing.
    deck = 26.06
    grade = (lot['edges'][0]['z_ground_0'] + lot['edges'][0]['z_ground_1']) / 2
    _yard(rear, base, deck, [(grade + 1.17, 20.84), (22.27, 24.83)])
    back = _End(mesh, s, n)
    _yard(back, deck, eave, [(26.73, 28.39), (29.47, 31.32)])
    back.course('lead', .008, back.width - .008, deck, [(0, 0), (.164, 0), (.086, .049), (.046, .187), (0, .187)])
    for p, q in ((b, n), (s, corner), (corner, tip), (tip, a)):
        _wall(mesh, p, q, base, deck, deck)
    for p, q in ((tip, a), (a, b), (b, n), (n, s)):
        mesh.face('lead', [(*corner, deck), (*p, deck), (*q, deck)])
    for u in (.41, .84):
        rear.box('zinc', u - .017, u + .017, deck - .009, deck + .034, -1.994, -.039)
    x, y, _ = rear.point(.091, 0, .079)
    mesh.cylinder('iron', x, y, grade - .19, .042, .042, deck - grade + .042, 8)
    for h in (grade + .46, 21.46, 24.95):
        rear.box('iron', .037, .145, h, h + .054, -.008, .131)
    for p, q in ((tip, a), (a, b), (b, c), (c, d)):
        mesh.face('granite_dark', [(*corner, base), (*q, base), (*p, base)])
    return [spec['label'], mesh.v, mesh.f, mesh.material, mesh.palette]
