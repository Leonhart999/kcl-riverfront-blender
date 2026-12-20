"""The George, Strand. The tall front and the much lower house behind it.

Front and return: Commons, George,_Strand,_2025-10-07.jpg and
View_of_the_George_Pub_and_Restaurant_on_the_Strand_-_geograph.org.uk_-_5164653.jpg.
Passage: Devereux_Court_7_Jan._2017_10.jpg and _12.jpg. The back court,
roof junctions, stacks and lights are interpretations of the 1 m height grid.
"""
from math import atan2, cos, hypot, pi, sin

from refined_buildings.common import ArchMesh


INK = 'shopfront_dark'
LIME = 'ivory'


class _Wall:
    """u increases to the viewer's right, d out of the wall. Use exact lot corners."""

    def __init__(self, mesh, edge):
        self.mesh = mesh
        self.start = edge['p0']
        self.end = edge['p1']
        x, y = self.start
        dx, dy = self.end[0] - x, self.end[1] - y
        self.length = hypot(dx, dy)
        self.c, self.s = dx / self.length, dy / self.length
        self.frame = (x, y, self.c, self.s, self.s, -self.c)
        self.g0, self.g1 = edge['z_ground_0'], edge['z_ground_1']

    def ground(self, u):
        return self.g0 + (self.g1 - self.g0) * u / self.length

    def p(self, u, d, z):
        x, y = self.start
        return x + self.c * u + self.s * d, y + self.s * u - self.c * d, z

    def box(self, mat, a, b, d0, d1, lo, hi):
        self.mesh.box_local(mat, *self.frame, a, b, d0, d1, lo, hi)

    def paint(self, mat, path, d):
        self.mesh.face(mat, [self.p(u, d, z) for u, z in path])

    def panel(self, mat, a, b, lo, hi, d=0):
        if b > a and hi > lo:
            self.paint(mat, [(a, lo), (b, lo), (b, hi), (a, hi)], d)

    def wall(self, mat, lo, hi, holes, d=0, joints=False):
        # Cut out each aperture *before* making the reveals, including the doors.
        def field(a, b, z0, z1):
            self.panel(mat, a, b, z0, z1, d)
            if joints:
                for j in range(1, 11):
                    z = hi - .398 * j
                    if z0 + .02 < z < z1 - .02:
                        self.panel('stone_dark', a, b, z, z + .016, d + .004)

        cursor = 0
        for a, b, bottom, top in holes:
            field(cursor, a, lo, hi)
            field(a, b, lo, bottom)
            field(a, b, top, hi)
            cursor = b
        field(cursor, self.length, lo, hi)

    def lining(self, mat, rect, d0, d1, inset=0, *, threshold=False):
        """Four ruled surfaces: a reveal, a bevel or the cheeks of a projecting light."""
        a, b, s, h = rect
        outer = [(a, s), (b, s), (b, h), (a, h)]
        a, b, s, h = a + inset, b - inset, s + inset, h - inset
        inner = [(a, s), (b, s), (b, h), (a, h)]
        def point(r, d, k):
            return self.p(r[k][0], d, r[k][1])

        for i in range(4):
            if threshold and i == 1:  # The top of the stone step is the floor here.
                continue
            self.mesh.quad(mat, point(outer, d0, i-1), point(outer, d0, i),
                           point(inner, d1, i), point(inner, d1, i-1))
        return a, b, s, h

    def bar(self, mat, a, z, b, top, width, d, thick=0):
        # A stroke on the facade, optionally with exposed sides for raised work.
        scale = .5 * width / hypot(top - z, b - a)
        du, dz = (z - top) * scale, (b - a) * scale
        pts = [(a-du, z-dz), (b-du, top-dz), (b+du, top+dz), (a+du, z+dz)]
        self.paint(mat, pts, d + thick)
        if thick:
            for i, (x, y) in enumerate(pts):
                u, v = pts[i-1]
                self.mesh.quad(mat, self.p(u, d, v), self.p(x, d, y),
                               self.p(x, d+thick, y), self.p(u, d+thick, v))


def _leads(w, r, d, diamonds):
    a, b, s, h = r
    if not diamonds:
        nx, nz = max(2, round((b-a) / .166)), max(2, round((h-s) / .247))
        for i in range(1, nx):
            u = a + (b-a) * i / nx
            w.panel('bronze', u-.009, u+.009, s, h, d)
        for i in range(1, nz):
            z = s + (h-s) * i / nz
            w.panel('bronze', a, b, z-.009, z+.009, d+.004)
        return
    # Clip diagonal cames to the clear light rather than drawing a grille over the jambs.
    span, rise = b-a, h-s
    pitch = span / max(2, round(span / .188))
    for i in range(int((span + rise / 1.48) / pitch) + 1):
        x = (i+.5) * pitch
        low, high = max(0, x-span), min(x, rise/1.48)
        if high - low < .016:
            continue
        for start, sign in ((a, 1), (b, -1)):
            w.bar('iron', start+sign*(x-low), s+1.48*low, start+sign*(x-high),
                  s+1.48*high, .015, d+sign*.002)


def _light(w, r, d, n=1, *, pane='glass', frame=INK, depth=.14, projection=0,
           lead=None, transom=.64, guard=False):
    a, b, s, h = r
    if projection:
        r = w.lining('timber_dark', r, d, d+projection, .038)
        w.box(INK, a-.048, b+.048, d-.012, d+projection+.064, s-.075, s+.006)
        w.box(INK, a-.035, b+.035, d-.012, d+projection+.046, h-.005, h+.062)
        d += projection
    r = w.lining(frame, r, d, d+.019, .056)
    r = w.lining(frame, r, d+.019, d-depth+.031)
    a, b, s, h = w.lining('timber_dark' if frame == INK else frame, r, d-depth+.031, d-depth, .032)
    g = d - depth
    w.box(pane, a, b, g-.026, g, s, h)
    if lead:
        _leads(w, (a, b, s, h), g+.009, lead == 'diamond')
    for i in range(1, n):
        u = a + i * (b-a) / n
        w.box(frame, u-.025, u+.025, g-.005, g+.061, s-.012, h+.012)
    if transom:
        z = s + transom * (h-s)
        w.box(frame, a-.01, b+.01, g-.003, g+.049, z-.032, z+.032)
    if guard:
        for z in (s+.05, h-.38):
            w.box('iron', a-.11, b+.11, d+.025, d+.074, z-.023, z+.023)
        for i in range(8):
            x = a + i*(b-a)/7
            w.box('iron', x-.013, x+.013, d+.018, d+.055, s-.062, h-.345)


def _door(w, r, d, recess):
    a, b, s, h = r
    # A stone step, deep return and glazed leaf, not a painted door on a wall.
    w.box('granite_dark', a-.035, b+.035, d-recess-.02, d+.14, s-.31, s)
    w.lining(INK, r, d, d-recess, threshold=True)
    g = d-recess
    w.panel('timber_dark', a, b, s, s+.81, g)
    w.panel('timber_dark', a, b, s+2.07, s+2.17, g)
    _light(w, (a, b, s+.81, s+2.07), g, pane='pane', depth=.068,
           lead='square', transom=0)
    _light(w, (a, b, s+2.17, h), g, 2, pane='window_warm', depth=.07, transom=0)
    w.box('gold', a+.055, b-.055, g-.006, g+.021, s+.045, s+.136)
    w.lining(INK, (a+.075, b-.075, s+.20, s+.72), g, g+.032, .046)
    w.panel(INK, a+.121, b-.121, s+.246, s+.674, g+.032)
    for z in (s+.84, s+1.09):
        w.box('gold', b-.088, b-.045, g, g+.098, z, z+.035)
    w.box('gold', b-.082, b-.05, g+.069, g+.105, s+.83, s+1.134)


def _lettering(w, centre, mid, height, d, text='THE GEORGE', mat=INK):
    """Small painted Roman capitals, restricted to the actual pub name."""
    x = centre - (len(text)*.88-.24)*height/2
    for glyph in text:
        def stroke(a, y, b, z, weight=.076):
            w.bar(mat, x+a*height, mid+(y-.5)*height, x+b*height, mid+(z-.5)*height,
                  weight*height, d)

        def arc(cx, cy, rx, ry, p, q, n):
            def at(i, t):
                angle = p + (q-p)*i/n
                return (x+height*(cx+(rx+t)*cos(angle)),
                        mid+height*(cy-.5+(ry+t)*sin(angle)))
            for i in range(n):
                w.paint(mat, [at(i, .043), at(i+1, .043), at(i+1, -.043), at(i, -.043)], d)

        if glyph in 'HER':
            stroke(.055, 0, .055, 1, .105)
        if glyph == 'T':
            stroke(0, .965, .64, .965)
            stroke(.32, 0, .32, .96, .11)
        elif glyph == 'H':
            stroke(.59, 0, .59, 1, .105)
            stroke(.08, .50, .57, .50)
        elif glyph == 'E':
            for z, end in ((.96, .62), (.51, .50), (.04, .62)):
                stroke(.10, z, end, z)
        elif glyph == 'R':
            arc(.324, .73, .26, .235, -pi/2, pi/2, 8)
            for z in (.495, .965):
                stroke(.10, z, .324, z)
            stroke(.31, .5, .625, 0, .10)
        elif glyph == 'O':
            arc(.32, .50, .306, .474, 0, 2*pi, 16)
        elif glyph == 'G':
            arc(.32, .50, .306, .474, .21*pi, 1.79*pi, 14)
            stroke(.557, .19, .557, .49, .10)
            stroke(.34, .49, .65, .49)
        x += .88*height


def _pub_front(w, base, floor):
    L = w.length
    c = L/2
    head = floor-.39
    doors = []
    for u in (.218*L, .782*L):
        doors.append((u-.445, u+.445, w.ground(u)+.16, head))
    centre = (.334*L, .666*L, w.ground(c)+.92, head)
    w.wall(INK, base, floor, [doors[0], centre, doors[1]])
    for door in doors:
        _door(w, door, 0, .405)
    a, b, z, _ = centre
    _light(w, centre, 0, 5, projection=.195, depth=.081, pane='smoke',
           lead='square', transom=.695)
    w.box(INK, a-.025, b+.025, .012, .192, z-.654, z-.045)
    w.box('granite_dark', a-.055, b+.055, -.023, .24, base+.054, z-.576)
    for j in range(5):
        u = a + (b-a)*(j+.5)/5
        w.panel(LIME, u-.111, u+.111, z-.472, z-.144, .198)
    # Two broad corner piers with plinths, fluted shafts and gilded necks.
    for u in (.255, L-.255):
        w.box('granite_dark', u-.247, u+.247, -.04, .25, base+.072, z-.398)
        w.box(INK, u-.193, u+.193, -.033, .186, z-.42, head+.095)
        for x in (u-.157, u+.157):
            w.box('timber_dark', x-.022, x+.022, .176, .222, z-.362, head-.39)
        for level, width, depth, height, mat in (
            (z-.402, .236, .283, .081, INK), (head-.47, .217, .237, .104, INK),
            (head-.373, .235, .258, .036, 'gold'), (head-.337, .216, .216, .317, INK),
            (head-.02, .251, .27, .125, INK)):
            w.box(mat, u-width, u+width, .01 if mat != 'gold' else .023, depth, level, level+height)
        w.box('bronze', u-.129, u+.129, .176, .204, z+.4, z+.841)
        w.panel('stone_warm', u-.098, u+.098, z+.434, z+.807, .21)
    # The hood is stepped out over both entrances. Ivory spindle cut-outs are
    # individual silhouettes, leaving the dark rail behind them visible.
    for z0, z1, depth, mat in ((-.39, -.31, .275, INK), (-.31, -.265, .328, 'bronze'),
                                (-.265, -.125, .362, INK), (-.125, -.06, .40, 'gold'),
                                (-.06, .018, .443, INK)):
        w.box(mat, .006, L-.006, -.012, depth, floor+z0, floor+z1)
    w.box(INK, .09, L-.09, .086, .298, floor, floor+.551)
    for i in range(25):
        u = .255 + (L-.51)*i/24
        prof = ((.062, .061), (.042, .122), (.058, .212), (.028, .323), (.054, .382), (.035, .478))
        path = [(u+r, floor+t) for r, t in prof] + [(u-r, floor+t) for r, t in reversed(prof)]
        w.paint(LIME, path, .305)
    w.box(INK, .048, L-.048, .091, .357, floor+.486, floor+.571)
    for sign in (-1, 1):
        u = c + sign*1.08
        w.box('timber_dark', u-.559, u+.559, .35, .635, floor-.042, floor+.148)
        for j in range(8):
            x, y, _ = w.p(u-.468+j*.133, .525+sin(j*2.2)*.033, floor)
            w.mesh.cylinder(('leaf1', 'leaf2', 'leaf0')[j%3], x, y, floor+.1,
                            .112, .085, .118+.095*(.5+.5*cos(j*2.4)), 6)
    # Arched centre board and brass-framed lamps at each side of the bar window.
    w.box(INK, c-.341, c+.341, .231, .409, floor-.023, floor+.825)
    arc = [(c+.341*cos(pi*i/12), floor+.82+.341*sin(pi*i/12)) for i in range(13)]
    w.paint(INK, arc, .409)
    for (u, t), (v, h) in zip(arc, arc[1:]):
        w.mesh.quad(INK, w.p(u, .231, t), w.p(u, .409, t), w.p(v, .409, h), w.p(v, .231, h))
        w.bar('gold', u, t, v, h, .024, .418)
    _lettering(w, c, floor+.541, .545, .421, 'G', 'gold')
    for u in (a-.082, b+.082):
        x, y, _ = w.p(u, .238, head)
        w.box('bronze', u-.037, u+.037, -.015, .27, head-.227, head-.175)
        w.mesh.cylinder('gold', x, y, head-.482, .102, .08, .06, 6)
        w.mesh.cylinder('lamp_glow', x, y, head-.424, .076, .093, .196, 6)
        w.mesh.cylinder('gold', x, y, head-.228, .128, .037, .115, 6)


def _strand(w, base, floor, eave):
    _pub_front(w, base, floor)
    L, d = w.length, .117
    c = L/2
    a, b, band = floor+2.982, floor+3.984, eave-2.79
    top = band+.872
    # The entire upper front is jettied. Seal its end-grain and soffit, not its openings.
    for x, first, last in ((0, 0, d), (L, d, 0)):
        w.mesh.quad(INK, w.p(x, first, floor), w.p(x, last, floor),
                    w.p(x, last, eave), w.p(x, first, eave))
    w.mesh.quad(INK, w.p(0, 0, floor), w.p(L, 0, floor), w.p(L, d, floor), w.p(0, d, floor))
    for i, (low, hi, inner, outer, offset) in enumerate(((floor, a, .879, .843, .305),
            (a, band, .844, .505, .282), (band, eave, .865, .652, .245))):
        sill = (floor+.559, b+.052, top+.044)[i]
        head = hi-.11
        holes = []
        for k in (-1, 0, 1):
            u = c + k*offset*L
            half = (outer if k else inner)/2
            holes.append((u-half, u+half, sill, head))
        w.wall(LIME, low, hi, holes, d)
        for j, rect in enumerate(holes):
            _light(w, rect, d, 2 if i == 0 or j == 1 else 1,
                   pane=('smoke', 'glass', 'glass_clear')[i], depth=.093,
                   lead='diamond' if i == 2 else 'square', transom=(.59, .52, .565)[i],
                   projection=.186 if j == 1 else (.103 if i != 1 else .061))
        for r1, r2 in zip(holes, holes[1:]):
            x0, x1 = r1[1]+.02, r2[0]-.02
            if i == 1:
                left = x0 < c
                w.bar(INK, x0, sill if left else head, x1, head if left else sill, .117, d-.006, .049)
            else:
                for j in range(3):
                    z = sill + .114 + j*(head-sill-.31)/3
                    w.bar(INK, x0, z if x0<c else z+.375, x1, z+.375 if x0<c else z,
                          .126, d-.006, .044)
        for k in (0, 2):
            x = holes[k][0] if k == 0 else holes[k][1]
            w.box(INK, x-.048, x+.048, d-.004, d+.075, sill-.025, head+.044)
        if i:
            for start, end in ((.094, holes[0][0]), (L-.094, holes[2][1])):
                w.bar(INK, start, sill+.726, end, sill+.044, .096, d-.009, .055)
    for x in (.097, L-.097):
        w.box(INK, x-.093, x+.093, .001, d+.134, floor, eave+.043)
        w.box('timber_dark', x-.027, x+.027, d+.124, d+.15, floor+.59, eave-.21)
    for z in (a, b, band, top, eave-.055):
        w.box(INK, .04, L-.04, d-.01, d+.123, z-.076, z+.076)
        w.box('timber_dark', .057, L-.057, d+.12, d+.15, z-.063, z-.032)
    # Alternating black crosses and ivory interstices separate the top two floors.
    for j in range(7):
        x = .477 + j*(L-.954)/6
        w.box(INK, x-.044, x+.044, d-.01, d+.054, band+.064, top-.064)
        w.box(INK, x-.232, x+.232, d-.012, d+.061, (band+top)*.5-.047, (band+top)*.5+.047)
    w.box('render_cream', .201, L-.201, d-.02, d+.092, a+.075, b-.075)
    _lettering(w, c, (a+b)*.5, .303, d+.099)
    for x in (.495, L-.495):
        y = (a+b)*.5
        w.paint('bronze', [(x-.197, y), (x, y-.061), (x+.197, y), (x, y+.061)], d+.1)
    for x in (.47, c-.307, c+.307, L-.47):
        w.box('iron', x-.026, x+.026, d+.108, d+.403, b-.018, b+.027)
        w.box(INK, x-.099, x+.099, d+.354, d+.454, b-.035, b+.057)
        w.box('window_warm', x-.077, x+.077, d+.367, d+.44, b-.051, b-.033)


def _return(w, base, floor, eave):
    """The narrow gabled face looking obliquely back into Devereux Court."""
    L, c = w.length, w.length/2
    sill, top = floor+.532, eave-1.872
    holes = [(.246, L-.246, w.ground(c)+.997, floor-.49),
             (.306, L-.306, sill+.092, floor+2.515),
             (.29, L-.29, top+.065, eave-.181)]
    w.wall(INK, base, floor, [holes[0]])
    w.wall(LIME, floor, floor+2.603, [holes[1]])
    w.wall(LIME, floor+2.603, eave, [holes[2]])
    for i, r in enumerate(holes):
        _light(w, r, 0, 2, pane='pane' if i != 2 else 'glass', depth=.099,
               projection=(0, .069, .108)[i], lead='square' if i != 2 else 'diamond')
    for x in (.069, L-.069):
        w.box(INK, x-.067, x+.067, -.009, .127, base, eave)
    for z in (floor-.364, floor, sill, floor+2.597, floor+3.622, top-.685, top, eave-.066):
        w.box(INK, .01, L-.01, -.01, .115, z-.068, z+.068)
    w.box(INK, .008, L-.009, -.005, .208, floor-.28, floor+.008)
    w.bar(INK, L-.106, floor+2.625, .106, top-.733, .143, -.008, .093)
    for i in (0, 1):
        x = .115 + (L-.23)*i/2
        y = x + (L-.23)/2
        w.bar(INK, x, top-.665, y, top-.046, .092, -.01, .078)
        w.bar(INK, y, top-.665, x, top-.046, .092, -.01, .071)


def _gable(w, base, peak, d, main):
    """Open fan braces sit proud of the lime panel, behind a deep carved verge."""
    L, c, h = w.length, w.length/2, peak-base
    w.paint(LIME, [(0, base), (L, base), (c, peak)], d)
    if not main:
        w.mesh.quad(INK, w.p(0, 0, base), w.p(L, 0, base), w.p(L, d, base), w.p(0, d, base))
    w.box(INK, .017, L-.017, d-.017, d+.105, base-.066, base+.081)
    w.box(INK, c-.067, c+.067, d-.011, d+.086, base, peak-.034)
    width = .155 if main else .087
    for sign in (-1, 1):
        def point(t, depth, shift=0):
            return w.p(c+sign*t*c, depth, peak-h*t+shift)
        # Slate rolls over the full jetty; the underside faces the street at the rake.
        face = [point(0, 0), point(1, 0), point(1, d+.168), point(0, d+.168)]
        w.mesh.face('slate_dark', face if sign < 0 else face[::-1])
        edge = [point(1, d+.168), point(1, 0), point(1, 0, -.13), point(1, d+.168, -.13)]
        w.mesh.face(INK, edge if sign < 0 else edge[::-1])
        w.bar(INK, c, peak, c+sign*c, base, width*1.39, d-.024, .179)
        w.bar('granite_dark', c, peak, c+sign*c, base, width*.55, d+.161)
        for i in range(1, 16 if main else 7):
            t = i/(16 if main else 7)
            x, z = c+sign*c*t, peak-h*t
            w.paint(INK, [(x-.048, z), (x, z-.075), (x+.048, z), (x, z+.075)], d+.165)
        # Curved timbers terminate at the sloping boards, not in mid-panel.
        branches = [(0, .016, .397, .614)]
        if main:
            branches += [(0, .479, .219, .79), (.306, .009, .602, .409), (.596, .011, .79, .214)]
        for x0, z0, x1, z1 in branches:
            def sample(t):
                x = x0 + (x1-x0)*(.614*t+.386*t*t)
                z = z0 + (z1-z0)*(1.298*t-.298*t*t)
                return c + sign*c*x, base+h*z
            for j in range(4):
                x, z = sample(j/4)
                u, v = sample((j+1)/4)
                w.bar(INK, x, z, u, v, width*.8, d-.008, .064+j*.001)
        if main:
            for x, z in ((.31, .507), (.45, .292), (.681, .135)):
                u, v = c+sign*c*x, base+z*h
                w.paint('stone_dark', [(u-.057, v), (u, v-.075), (u+.057, v), (u, v+.075)], d+.008)
    x, y, _ = w.p(c, d+.088, peak)
    w.mesh.cylinder(INK, x, y, peak-.05, .056, .091, .205, 8)
    w.mesh.cylinder('lead', x, y, peak+.145, .109, .02, .084, 8)


def _court(w, base, floor, eave, long_side):
    """Rusticated base and barred pub windows below the brick passage wall."""
    L = w.length
    centres = (1.52, 4.045, 6.628, 9.177, 11.796) if long_side else (1.082, 3.273, 5.411, 7.667)
    holes = []
    for i, u in enumerate(centres):
        door = long_side and i == 2
        half = .557 if door else .618
        r = (u-half, u+half, w.ground(u)+(.16 if door else 1.072), floor-.438)
        holes.append(r)
        if door:
            _door(w, r, 0, .221)
        else:
            _light(w, r, 0, 2, depth=.184, pane='pane' if i%3 else 'window_warm', guard=True)
            w.box(INK, r[0]-.072, r[1]+.072, -.06, .126, r[2]-.098, r[2]+.009)
    w.wall('chalk', base, floor, holes, joints=True)
    for a, b in ((.168, holes[2][0]-.022), (holes[2][1]+.022, L-.09)) if long_side else ((.09, L-.09),):
        w.mesh.quad('granite_dark', w.p(a, .029, base), w.p(b, .029, base),
                    w.p(b, .029, w.ground(b)+.327), w.p(a, .029, w.ground(a)+.327))
    w.box('stone_warm', .038, L-.037, -.015, .113, floor-.222, floor-.071)
    w.box('stone_dark', .02, L-.021, -.012, .167, floor-.083, floor+.037)
    for k in range(3):
        lo = floor + (eave-floor)*k/3
        hi = floor + (eave-floor)*(k+1)/3
        row = []
        for j, u in enumerate(centres):
            if not long_side and (j == 3 or (j == 2 and k == 2)):
                continue
            r = (u-.493, u+.493, lo+.665, hi-.405)
            row.append(r)
            _sash(w, r, k+j)
        w.wall('brick' if long_side else 'stock', lo, hi, row)
    w.box('brick_dark', .054, L-.053, -.026, .072, eave-.295, eave-.118)
    w.box('stone_dark', .043, L-.042, -.018, .125, eave-.119, eave+.038)
    for u in ((.355, 12.992) if long_side else (4.342,)):
        x, y, _ = w.p(u, .147, base)
        w.mesh.cylinder('iron', x, y, base, .061, .061, eave-base, 8)
        for z in (w.ground(u)+.99, floor, floor+3.16, floor+6.35, eave-.294):
            w.box('iron', u-.087, u+.087, -.003, .206, z, z+.074)
    if long_side:
        # Canvas hood at the alley door; the sign hangs perpendicular to the wall.
        a, b = 4.761, 7.539
        z = floor-.173
        w.mesh.quad(INK, w.p(a, 1.034, z-.534), w.p(b, 1.034, z-.534),
                    w.p(b, 0, z), w.p(a, 0, z))
        w.box(INK, a, b, .982, 1.045, z-.673, z-.53)
        for u in (a+.039, b-.039):
            w.box('iron', u-.019, u+.019, .014, 1.019, z-.591, z-.548)
        u = b+.465
        w.box('iron', u-.047, u+.047, -.022, .955, floor+.682, floor+.759)
        w.box(INK, u-.048, u+.048, .102, .904, floor-.166, floor+.709)
        for q in (.145, .855):
            w.box('gold', u-.054, u+.054, q-.011, q+.011, floor-.116, floor+.652)
        for top in (floor-.115, floor+.646):
            w.box('gold', u-.056, u+.056, .136, .869, top, top+.017)
        for sign in (-1, 1):
            edge = dict(p0=w.p(u+sign*.049, .504+sign*.335, 0)[:2],
                        p1=w.p(u+sign*.049, .504-sign*.335, 0)[:2], z_ground_0=0, z_ground_1=0)
            _lettering(_Wall(w.mesh, edge), .335, floor+.276, .386, .004, 'G', 'gold')


def _sash(w, rect, index):
    a, b, s, h = rect
    _light(w, rect, 0, 2, pane=('pane', 'glass', 'smoke', 'glass')[index%4],
           frame='trim', depth=.174, transom=.502)
    w.box('stone_warm', a-.079, b+.079, -.019, .11, s-.105, s+.007)
    w.box('brick_red', a-.064, b+.064, -.025, .036, h, h+.147)


def _yard(w, base, floor, eave, hip, low):
    # The first 4.32 m adjoin the end of the neighbouring property.
    service = (5.322, 6.305, w.ground(5.8135)+.16, floor-.641)
    _door(w, service, 0, .144)
    ground = [(u-.446, u+.446, w.ground(u)+1.273, floor-.608) for u in (8.17, 11.45)]
    w.wall('brick_dark', base, floor, [service, *ground])
    for r in ground:
        _light(w, r, 0, 2, pane='smoke', depth=.201, guard=True)
    for k in range(2):
        lo = floor + k*(low-floor)/2
        hi = floor + (k+1)*(low-floor)/2
        row = [(u-.494, u+.494, lo+.678, hi-.564) for u in (5.577, 7.914, 10.514, 12.817)]
        w.wall('stock', lo, hi, row)
        for j, r in enumerate(row):
            _sash(w, r, k+j+1)
    rect = (5.048, 6.103, low+.488, eave-.482)
    a, b, s, h = rect
    w.panel('stock', 0, a, low, eave)
    w.panel('stock', a, b, low, s)
    w.panel('stock', a, b, h, eave)
    w.panel('stock', b, hip, low, eave)
    _sash(w, rect, 1)
    w.paint('stock', [(hip, low), (hip+1.92, low), (hip, eave)], 0)
    w.box('iron', hip+1.984, w.length-.122, -.075, .105, low-.113, low+.02)
    for u in (4.668, 9.423):
        x, y, _ = w.p(u, .096, base)
        top = eave if u < hip else low
        w.mesh.cylinder('iron', x, y, base, .057, .057, top-base, 8)


def _roof_plane(mesh, tri, base, ceiling):
    """Clip slate courses in height, so both pitches share every hip/valley vertex."""
    def clip(poly, z, up):
        out = []
        for i, p in enumerate(poly):
            a = poly[i-1]
            if min(p[2], a[2]) < z < max(p[2], a[2]):
                t = (z-a[2])/(p[2]-a[2])
                out.append((a[0]+(p[0]-a[0])*t, a[1]+(p[1]-a[1])*t, z))
            if (p[2]-z)*up >= 0:
                out.append(p)
        return out

    courses = round((ceiling-base)/.272)
    step = (ceiling-base)/courses
    for i in range(courses):
        z = base + i*step
        end = base+(i+1)*step if i+1 < courses else ceiling
        band = clip(clip(tri, z, 1), end, -1)
        if len(band) < 3:
            continue
        # The last course lands flush against the ridge or the lead deck.
        face = [(x, y, t + (.017*(end-t)/step if i else 0)) for x, y, t in band]
        mesh.face('slate_dark' if i%5 else 'slate', face)
        if i:
            for k, p in enumerate(band):
                if abs(p[2]-z)<1e-7 and abs(band[k-1][2]-z)<1e-7:
                    mesh.quad('slate_dark', band[k-1], p, face[k], face[k-1])


def _lantern(w, u, depth, z, length, width, panes):
    a, b = u-length/2, u+length/2
    w.box('lead', a-.078, b+.078, depth-width-.084, depth+width+.084, z-.039, z+.264)
    spring, ridge = z+.244, z+.244+width*.57
    for sign in (-1, 1):
        d = depth+sign*width
        p = [w.p(a, d, spring), w.p(b, d, spring), w.p(b, depth, ridge), w.p(a, depth, ridge)]
        w.mesh.face('skylight', p if sign == 1 else p[::-1])
        for j in range(panes+1):
            x = a + j*length/panes
            bar = [w.p(x-.028, d, spring+.022), w.p(x+.028, d, spring+.022),
                   w.p(x+.028, depth, ridge+.022), w.p(x-.028, depth, ridge+.022)]
            w.mesh.face('lead', bar if sign == 1 else bar[::-1])
    for x, sign in ((a, -1), (b, 1)):
        end = [w.p(x, depth+width, spring), w.p(x, depth-width, spring), w.p(x, depth, ridge)]
        w.mesh.face('lead', end if sign == 1 else end[::-1])
    w.box('lead', a-.047, b+.047, depth-.051, depth+.051, ridge-.035, ridge+.064)


def _stack(w, u, inside, length, count, base, top):
    a, b = u-length/2, u+length/2
    d = -inside
    w.box('brick', a, b, d-.353, d+.353, base-.028, top-.603)
    for z, height, projection, mat in ((top-1.11, .088, .043, 'brick_dark'),
             (top-.831, .129, .069, 'brick_red'), (top-.718, .134, .122, 'stone_dark')):
        w.box(mat, a-projection, b+projection, d-.353-projection, d+.353+projection, z, z+height)
    for i in range(count):
        x, y, _ = w.p(a+(i+.5)*length/count, d, top)
        w.mesh.cylinder('terracotta', x, y, top-.592, .156, .123, .515, 9)
        w.mesh.cylinder('terracotta_glazed', x, y, top-.085, .148, .151, .085, 9, top_m='iron')


def _roofs(mesh, walls, eave, ridge, hip, low):
    west, yard, south, back, court, notch, side, strand = walls
    # The main ridge, the short cross-gable and the rear hip meet in one tiled
    # triangulation; in particular there is no chord spanning the re-entrant corner.
    A = strand.p(strand.length, 0, eave)
    B = west.p(7.6, 0, eave)
    C = court.p(3.12, 0, eave)
    D = court.p(court.length, 0, eave)
    E = side.p(0, 0, eave)
    F = strand.p(0, 0, eave)
    R = strand.p(strand.length/2, 0, ridge)
    T = strand.p(1.126, -5.603, ridge)
    S = side.p(side.length/2, 0, eave+1.892)
    V = side.p(side.length/2, -1.231, S[2])
    for tri in ((A, B, T), (A, T, R), (B, C, T), (C, D, T), (D, E, T),
                (E, S, V), (S, F, V), (F, R, V), (R, T, V), (T, E, V)):
        _roof_plane(mesh, tri, eave, ridge)
    for p, q, width in ((R, T, .176), (S, V, .122)):
        dx, dy = q[0]-p[0], q[1]-p[1]
        mesh.block('lead', (p[0]+q[0])/2, (p[1]+q[1])/2, p[2]-.088,
                   hypot(dx, dy)+.116, width, .159, atan2(dy, dx))
    # Lower, nearly flat lead deck and the dropped slate catslide over the yard.
    J = yard.p(0, 0, eave)
    K = yard.p(hip, 0, eave)
    M = yard.p(hip+1.92, 0, low)
    N = south.p(0, 0, low)
    P = south.p(3.22, 0, eave)
    Q = south.p(south.length, 0, eave)
    U = back.p(back.length, 0, eave)
    I = yard.p(hip+1.92, -3.22, eave)
    for tri in ((B, J, U), (B, U, C), (J, K, U), (K, I, U), (I, Q, U), (I, P, Q)):
        mesh.face('lead', tri)
    for tri in ((K, M, I), (M, N, I), (N, P, I)):
        _roof_plane(mesh, tri, low, eave)
    # Copings sit fully on the lot. Rolled lead seams stop short of the slate.
    for w, a, b in ((west, 7.634, west.length-.054), (yard, .055, hip-.089),
                    (south, 3.31, south.length-.079), (back, .103, back.length-.082),
                    (court, .072, 3.077)):
        w.box('brick', a, b, -.237, -.03, eave-.042, eave+.234)
        w.box('stone_dark', a-.017, b+.016, -.273, -.009, eave+.225, eave+.305)
    for j in range(7):
        d = -.628-.914*j
        a = .394 if j < 4 else 6.881
        back.box('zinc', a, back.length+2.42, d-.02, d+.02, eave-.009, eave+.031)
    _lantern(yard, 6.073, -2.094, eave, 1.985, .744, 4)
    _lantern(back, 5.335, -2.622, eave, 1.662, .917, 3)
    _stack(west, 4.383, .621, 2.023, 4, eave, ridge+.513)
    _stack(yard, 2.817, .773, 1.511, 3, eave, ridge-.241)


def build_refined(spec):
    mesh = ArchMesh(spec['label'])
    lot = spec['polygons'][0]
    walls = [_Wall(mesh, edge) for edge in lot['edges']]
    west, yard, south, back, court, notch, side, strand = walls
    base = spec['z_ground_min'] - 1.5
    floor = strand.ground(strand.length/2) + 3.364
    eave = spec['lidar_p50']
    ridge = spec['lidar_p95'] + .184
    low, hip = eave-2.573, 7.716
    mesh.face('granite_dark', [(x, y, base) for x, y in reversed(lot['exterior'][:-1])])
    _strand(strand, base, floor, eave)
    _gable(strand, eave, ridge, .117, True)
    _return(side, base, floor, eave)
    _gable(side, eave, eave+1.892, .058, False)
    # Retain the little setback behind the side gable instead of widening the pub.
    notch.wall('chalk', base, floor, [], joints=True)
    notch.panel('stock', 0, notch.length, floor, eave)
    for x in (.094, notch.length-.112):
        notch.box(INK, x-.051, x+.051, -.01, .057, base, floor)
    for z in (floor-.194, floor+.118, eave-.141):
        notch.box('stone_dark', .022, notch.length-.016, -.016, .082, z, z+.114)
    _court(court, base, floor, eave, False)
    _court(back, base, floor, eave, True)
    _yard(yard, base, floor, eave, hip, low)
    west.panel('brick_dark', 0, west.length, base, eave)
    south.panel('brick', 0, south.length, base, low)
    south.paint('brick', [(0, low), (3.22, low), (3.22, eave)], 0)
    south.panel('brick', 3.22, south.length, low, eave)
    _roofs(mesh, walls, eave, ridge, hip, low)
    return [spec['label'], mesh.v, mesh.f, mesh.material, mesh.palette]
