"""Aram, 110 Drury Lane: two Victorian warehouses around the bend in Kean Street.

https://www.aram.co.uk/pages/about-aram describes the double-height showroom.
Its Aram-110DruryLane-1440x720.jpg is the reference for the white corner,
openings, shop entrances and the first polychrome loading gable. Four public
showroom floors are not four identical facade rows. The return, uppermost
windows and fittings are interpretations; roof breaks follow the 1 m DSM.
"""
from math import atan2, cos, hypot, pi, sin

import shapely as sh

from refined_buildings.common import ArchMesh


def _triangles(poly):
    for tri in sh.constrained_delaunay_triangles(poly).geoms:
        pts = list(tri.exterior.coords)[:-1]
        yield pts if tri.exterior.is_ccw else pts[::-1]


def _loop(points):
    return zip(points, points[1:] + points[:1])


class _Front:
    """Local u runs left to right in elevation. Positive depth faces the street."""

    def __init__(self, mesh, a, b, grade=(0, 0)):
        self.mesh = mesh
        self.a, self.b = a, b
        x, y = b[0] - a[0], b[1] - a[1]
        self.length = hypot(x, y)
        self.dx, self.dy = x / self.length, y / self.length
        self.nx, self.ny = self.dy, -self.dx
        self.grade = grade
        self.holes = []

    def xy(self, u, d=0):
        return (self.a[0] + self.dx*u + self.nx*d,
                self.a[1] + self.dy*u + self.ny*d)

    def p(self, u, d, z):
        return (*self.xy(u, d), z)

    def ground(self, u):
        a, b = self.grade
        return a + (b-a)*u/self.length

    def box(self, mat, u0, u1, d0, d1, z0, z1, top=None):
        self.mesh.box_local(mat, *self.a, self.dx, self.dy, self.nx, self.ny,
                            u0, u1, d0, d1, z0, z1, top_m=top)

    def panel(self, mat, pts, d=0):
        self.mesh.face(mat, [self.p(x, d, z) for x, z in pts])

    def bridge(self, mat, outer, d0, inner, d1):
        for (a, b), (c, e) in zip(_loop(outer), _loop(inner)):
            self.mesh.quad(mat, self.p(a[0], d0, a[1]), self.p(b[0], d0, b[1]),
                           self.p(e[0], d1, e[1]), self.p(c[0], d1, c[1]))

    def relief(self, mat, pts, back, front):
        self.panel(mat, pts, front)
        self.bridge(mat, pts, back, pts, front)

    def skin(self, mat, bottom, top, ridge=None):
        # Triangulate the masonry *after* cutting the actual arch profiles.
        base = [(0, bottom), (self.length, bottom)]
        if self.grade[0]:
            lip = [(0, self.grade[0]+.075), (self.length, self.grade[1]+.075)]
            self.panel('stone_dark', base + lip[::-1])
            base = lip
        outline = base + [(self.length, top)]
        if ridge:
            outline.append(ridge)
        outline.append((0, top))
        if self.holes:
            for tri in _triangles(sh.Polygon(outline, self.holes)):
                self.panel(mat, tri)
        else:
            self.panel(mat, outline)

    def opening(self, c, w, bottom, head, rise, depth, glass, lining, frame,
                bead=.068, frame_depth=None):
        """Continuous cut, soffit, recessed frame, glazing rebate and pane."""
        half = w/2
        if rise:
            n = 14 if rise > .45 else 6
            angle = 2*atan2(rise, half)
            radial = [angle*(1-2*i/n) for i in range(n+1)]

        def shape(t):
            r = half-t
            row = [(c-r, bottom+t), (c+r, bottom+t)]
            if rise:
                sag = rise*(1-t/half)
                row.extend((c+r*sin(a)/sin(angle), head-t-sag*(1-cos(a))/(1-cos(angle)))
                           for a in radial)
            else:
                row.extend([(c+r, head-t), (c-r, head-t)])
            return row

        cut, inner = shape(0), shape(bead)
        self.holes.append(cut)
        rim = -depth+.071 if frame_depth is None else -frame_depth
        self.bridge(lining, cut, 0, cut, rim)
        self.bridge(frame, cut, rim, inner, rim)
        self.bridge(frame, inner, rim, inner, -depth)
        self.panel(glass, inner, -depth)
        self.bridge(frame, inner, -depth-.028, inner, -depth)
        self.panel(glass, inner[::-1], -depth-.028)


def _course(fronts, profile):
    """One folded section with shared mitres, no intersecting corner boxes."""
    offsets = [(fronts[0].nx, fronts[0].ny)]
    for a, b in zip(fronts, fronts[1:]):
        scale = 1 + a.nx*b.nx + a.ny*b.ny
        offsets.append(((a.nx+b.nx)/scale, (a.ny+b.ny)/scale))
    offsets.append((fronts[-1].nx, fronts[-1].ny))
    points = [f.a for f in fronts] + [fronts[-1].b]
    sections = [[(x+d*nx, y+d*ny, z) for d, z, _ in profile]
                for (x, y), (nx, ny) in zip(points, offsets)]
    mesh = fronts[0].mesh
    for a, b in zip(sections, sections[1:]):
        for i in range(1, len(profile)):
            mesh.quad(profile[i][2], a[i-1], b[i-1], b[i], a[i])
    mesh.face(profile[1][2], sections[0])
    mesh.face(profile[1][2], sections[-1][::-1])


def _name(f, c, z, height, depth, mat, raised=False):
    """Block lettering on the splay and the small projecting shop sign."""
    a = sh.Polygon([(0, 0), (.32, 1), (.76, 1), (1.08, 0), (.73, 0),
                    (.68, .16), (.4, .16), (.35, 0)],
                   [[(.44, .38), (.64, .38), (.54, .73)]])
    r = sh.Polygon([(0, 0), (0, 1), (.66, 1), (.89, .93), (.99, .77),
                    (.97, .56), (.79, .42), (1.04, 0), (.63, 0), (.44, .36),
                    (.35, .36), (.35, 0)],
                   [[(.35, .59), (.56, .59), (.64, .66), (.6, .77), (.35, .77)]])
    m = sh.Polygon([(0, 0), (0, 1), (.44, 1), (.63, .52), (.82, 1),
                    (1.26, 1), (1.26, 0), (.94, 0), (.94, .49), (.75, 0),
                    (.51, 0), (.32, .49), (.32, 0)])
    for x, glyph in ((0, a), (1.12, r), (2.2, a), (3.33, m)):
        def placed(pts):
            return [(c+(x+u-2.295)*height, z+v*height) for u, v in pts]
        for tri in _triangles(glyph):
            f.panel(mat, placed(tri), depth)
        if raised:
            shape = sh.orient_polygons(glyph)
            for ring in [shape.exterior, *shape.interiors]:
                pts = placed(list(ring.coords)[:-1])
                f.bridge(mat, pts, -.003, pts, depth)


def _steel_lights(f, c, w, lo, hi, paired, glass, *, stock=False, rise=.18):
    depth = .255 if stock else .22
    jamb, metal = ('brick', 'iron') if stock else ('stone', 'shopfront_dark')
    f.opening(c, w, lo, hi, rise, depth, glass, jamb, metal)
    # Broad lights have two steel casements, each with a finer glazing bar.
    a, b = c-w/2, c+w/2
    for x in ([c-w*.25, c+w*.25] if paired else [c]):
        f.box('bronze', x-.014, x+.014, -depth-.012, -depth+.025,
              lo+.05, hi-.055-rise*(.26 if paired else 0))
    if paired:
        f.box(metal, c-.039, c+.039, -depth-.015, -depth+.062, lo+.045, hi-.042)
    for t, hw, proj in ((.25, .013, .031), (.5, .035, .049), (.75, .013, .031)):
        h = lo+(hi-lo)*t
        inset = .055
        if h+hw > hi-rise:
            r = w/2-.054
            inset = w/2-(r*r-(h+hw-hi+rise)**2)**.5
        f.box(metal, a+inset, b-inset, -depth-.007, -depth+proj, h-hw, h+hw)
    f.box('granite_dark' if stock else 'trim', a-.078, b+.078, -.028, .09,
          lo-.105, lo+.012, 'stone_dark' if stock else 'stone')


def _portal(f, c, w, head, *, stone=True):
    lo = f.ground(c)+.16
    a, b = c-w/2, c+w/2
    dep = .64 if stone else .42
    f.opening(c, w, lo, head, 0, dep, 'pane', 'stone_warm' if stone else 'brick',
              'shopfront_dark', .096)
    f.box('stone_dark', a-.035, b+.035, 0, .195, lo-.32, lo, 'trim')
    f.box('iron', a+.055, b-.055, -dep-.015, -dep+.089, lo+2.4, lo+2.51)
    f.box('shopfront_dark', a+.07, b-.07, -dep-.02, -dep+.074, lo+.081, lo+.23)
    f.box('iron', c-.033, c+.033, -dep-.013, -dep+.058, lo+.19, lo+2.43)
    for x in (c-.115, c+.115):
        f.box('steel', x-.019, x+.019, -dep+.095, -dep+.132, lo+.82, lo+1.58)
        for h in (.85, 1.53):
            f.box('bronze', x-.024, x+.024, -dep-.005, -dep+.105, lo+h, lo+h+.033)
    if not stone:
        f.box('stone', a-.23, b+.23, -.025, .12, head-.012, head+.19)
        return
    for x in (a-.155, b+.155):
        f.box('stone_warm', x-.161, x+.161, -.015, .155, lo-.075, head+.035)
        f.box('stone_dark', x-.19, x+.19, -.027, .192, lo-.27, lo+.51)
        f.box('trim', x-.202, x+.202, -.032, .21, head-.13, head+.036)
    for i, (mat, width, d, h0, h1) in enumerate((
            ('stone_warm', .315, .17, -.01, .398), ('trim', .39, .235, .398, .49),
            ('stone_dark', .45, .315, .49, .555), ('stone', .48, .38, .555, .64))):
        f.box(mat, a-width, b+width, -.012-i*.006, d, head+h0, head+h1)
    f.relief('stone', [(c-.125, head-.07), (c+.125, head-.07),
                       (c+.255, head+.474), (c-.255, head+.474)], .14, .284)


def _display(f, c, w, kind, kean=False):
    """A deep vitrine: opaque district glass is the back, not a curtain in front."""
    a, b = c-w/2, c+w/2
    lo = max(f.ground(a), f.ground(b)) + (.4 if kean else .19)
    depth = 1.12 if w < 2.05 else 1.29
    f.opening(c, w, lo, 23.02, 0, depth, 'smoke' if kind%2 else 'glass',
              'stone', 'shopfront_dark', bead=.048, frame_depth=.098)
    f.box('shopfront_dark', a-.025, b+.025, -.023, .084, lo-.13, lo+.012, 'bronze')
    f.box('trim', a-.064, b+.064, -.028, .07, 23.022, 23.17)
    if kean:
        f.box('iron', a, b, -.015, .065, lo-.36, lo-.13)
        for h in (.2, .31):
            f.box('bronze', a+.04, b-.04, .052, .08, lo-h, lo-h+.021)
    z = lo+.088
    f.box('sand', a+.038, b-.038, -depth-.018, -.106, lo+.03, z, 'stone_warm')
    f.box('lamp_glow', a+.21, b-.21, -.77, -.737, 22.755, 22.785)
    for x in (a+.26, b-.26):
        f.box('iron', x-.012, x+.012, -.767, -.741, 22.78, 23.022)
    # Pendant lamp and a small selection of free-standing display pieces.
    x = c+w*(.22 if kind%2 else -.22)
    px, py = f.xy(x, -.59)
    f.mesh.cylinder('iron', px, py, z+2.04, .013, .013, 22.99-z-2.04, 6)
    f.mesh.cylinder('ochre' if kind%2 else 'stone', px, py, z+1.83, .228, .063, .23, 10)
    f.mesh.cylinder('lamp_glow', px, py, z+1.785, .072, .11, .052, 8)
    if kind in (0, 3, 5):
        px, py = f.xy(c, -.595)
        radius = min(.46, w*.31)
        f.mesh.cylinder('bronze', px, py, z, .25, .048, .11, 10)
        f.mesh.cylinder('steel', px, py, z+.10, .046, .034, .59, 8)
        f.mesh.cylinder('stone_warm', px, py, z+.68, radius, radius, .074, 14, top_m='ivory')
        f.mesh.cylinder('verdigris', px+.065, py, z+.754, .096, .057, .236, 9)
    else:
        mat = ('red', 'ochre', 'verdigris')[kind%3]
        hw = .425 if w < 2.06 else .728
        for x in (c-hw+.108, c+hw-.108):
            for d in (-.935, -.323):
                f.box('bronze', x-.026, x+.026, d-.026, d+.026, z, z+.248)
        f.box(mat, c-hw, c+hw, -1.03, -.224, z+.23, z+.465)
        f.box(mat, c-hw+.015, c+hw-.015, -1.04, -.86, z+.452, z+.945)
        for x in (c-hw+.066, c+hw-.066):
            f.box(mat, x-.065, x+.065, -.89, -.274, z+.453, z+.634)


def _showroom(fronts, base, roof):
    drury, splay, kean = fronts
    _display(drury, 2.34, 2.35, 0)
    _portal(drury, 5.81, 1.68, 22.38)
    _display(drury, 9.18, 2.35, 1)
    mid = splay.length/2
    _display(splay, mid, 1.91, 2)
    _name(splay, mid, 23.56, .349, .054, 'shopfront_dark', True)
    splay.box('chalk', .018, splay.length-.018, -.014, .136, 24.78, 24.92)
    for c in (mid-.738, mid, mid+.738):
        splay.box('stone', c-.145, c+.145, -.02, .194, 24.49, 24.78)
        splay.box('trim', c-.118, c+.118, -.018, .14, 24.427, 24.49)
    for k, (c, w) in enumerate(((1.56, 1.435), (4.78, 2.42), (8.73, 2.47), (12.39, 2.38))):
        _display(kean, c, w, k+3, True)
    _portal(kean, 15.57, 1.53, 22.395)
    kean.box('stone_dark', 2.41, 3.41, -.02, .055, 20.93, 21.345, 'stone')
    kean.box('ivory', 2.44, 3.38, .04, .072, 20.96, 21.315)

    # The high arches light the upper part of the display floor. The splay
    # remains blind above its shop window; no corner doorway or stacked sashes.
    for f, bays in ((drury, ((2.36, 2.23), (5.81, 2.25), (9.18, 2.25))),
                    (kean, ((1.56, 1.42), (4.78, 2.42), (8.73, 2.47),
                            (12.39, 2.38), (15.57, 1.45)))):
        for i, (c, w) in enumerate(bays):
            top = 25.18+w/2
            if f is kean and i == 4:
                _steel_lights(f, c, w, 23.94, top, False, 'smoke', rise=w/2)
            else:
                f.opening(c, w, 23.94, top, w/2, .256, 'pane' if f is kean else 'smoke',
                          'stone', 'bronze', .052)
                f.box('bronze', c-w/2-.025, c+w/2+.025, -.02, .044, 23.884, 23.949)
                _name(f, c, 24.86, .103, -.247, 'ivory')
    lights = ((drury, ((2.33, 1.82), (5.05, .93), (6.57, .93), (9.18, 1.83))),
              (kean, ((1.56, 1.78), (4.01, .966), (5.55, .966), (8.73, 1.815),
                      (12.39, .946), (15.57, .946))))
    for f, row in lights:
        for i, (c, w) in enumerate(row):
            for level, (z, h) in enumerate(((27.54, 2.232), (30.54, 2.245), (33.51, 2.1))):
                glass = ('smoke', 'glass', 'pane', 'smoke', 'glass')[(2*i+level)%5]
                _steel_lights(f, c, w, z, z+h, w > 1.2, glass, rise=.204 if w > 1.2 else .112)
    for f in fronts:
        f.skin('chalk', base, roof)
    _course(fronts, [(0, 26.894, 'trim'), (.097, 26.894, 'trim'), (.15, 26.979, 'stone'),
                     (.15, 27.075, 'stone'), (.208, 27.075, 'trim'), (.208, 27.165, 'ivory'),
                     (0, 27.192, 'stone')])
    _course(fronts, [(0, roof-.525, 'trim'), (.096, roof-.525, 'trim'),
                     (.096, roof-.445, 'ivory'), (.182, roof-.38, 'stone'),
                     (.182, roof-.235, 'chalk'), (.298, roof-.205, 'trim'),
                     (.298, roof-.11, 'ivory'), (0, roof-.061, 'stone')])
    # Small projecting blade at the uphill end, not a fascia above the arches.
    drury.box('shopfront_dark', .6, .71, -.029, .89, 22.19, 22.615)
    for da, db in ((.89, 0), (0, .89)):
        x = .71 if da else .6
        side = _Front(drury.mesh, drury.xy(x, da), drury.xy(x, db))
        _name(side, .445, 22.335, .131, .008, 'ivory')


def _loading(f, c, w, sill, head, arch=False):
    rise = w/2 if arch else 0
    dep = .344
    f.opening(c, w, sill, head, rise, dep, 'smoke', 'brick_dark', 'iron', .116)
    for sign in (-1, 1):
        x = c+sign*w/4
        a, b = x-w/4+.035, x+w/4-.035
        f.box('iron', a, b, -dep-.018, -.248, sill+.052, sill+.878)
        f.box('slate_dark', a+.075, b-.075, -.268, -.223, sill+.14, sill+.815)
        f.box('bronze', x-.029, x+.029, -dep-.014, -.285, sill+.86,
              head-.085-(.135*rise if arch else 0))
    f.box('iron', c-.041, c+.041, -dep-.021, -.246, sill+.083, head-.073)
    for z in (sill+.913, sill+1.68, sill+2.39):
        stop = w/2-.092
        if arch:
            stop = min(stop, ((rise-.081)**2-max(0, z-head+rise+.034)**2)**.5)
        f.box('iron', c-stop, c+stop, -dep-.01, -.263, z-.031, z+.031)
    f.box('granite_dark', c-w/2-.12, c+w/2+.12, -.03, .152, sill-.102, sill+.014)
    if arch:
        # Radiating brick heads with stone springers and three light keys.
        for i in range(15):
            m = 'stone' if i in (0, 4, 10, 14) else 'brick_red'
            r1 = rise+(.365 if i in (0, 4, 10, 14) else .31)
            t, u = i*pi/15, (i+1)*pi/15
            pts = [(c+r*cos(a), head-rise+r*sin(a))
                   for r, a in ((rise, t), (r1, t), (r1, u), (rise, u))]
            f.relief(m, pts, -.022, .074 if m == 'stone' else .047)
    else:
        f.box('stone', c-w/2-.21, c+w/2+.21, -.018, .115, head-.012, head+.175)
        for sign in (-1, 1):
            x = c+sign*(w/2+.109)
            f.box('brick_red', x-.095, x+.095, -.019, .056, sill-.024, head-.021)
            f.box('sand', x-.122, x+.122, -.028, .09, head-.283, head)
        for x in (c-w/2+.12, c, c+w/2-.12):
            f.box('iron', x-.022, x+.022, .062, .106, sill-.01, sill+1.015)
        f.box('iron', c-w/2, c+w/2, .049, .12, sill+1.002, sill+1.052)


def _gable(f, base, eaves, ridge, return_side):
    c, apex = ridge
    w = 2.93 if not return_side else 3.07
    _portal(f, c, w-.405, 22.005, stone=False)
    for lo, hi in ((22.66, 25.814), (26.616, 29.87)):
        _loading(f, c, w, lo, hi)
    _loading(f, c, w, 30.554, 33.498, True)
    for x in (c*.353, c+(f.length-c)*.647):
        for k, (lo, hi) in enumerate(((19.362, 21.862), (23.033, 25.608), (27.02, 29.653))):
            _steel_lights(f, x, 1.84, lo, hi, True, 'glass' if k == 1 else 'pane',
                          stock=True, rise=0)
            f.box('brick', x-1.005, x+1.005, -.017, .048, hi-.014, hi+.226)
            for sign in (-1, 1):
                a = x+sign*.924
                f.box('stone_warm', a-.098, a+.098, -.025, .077, hi-.127, hi+.233)
    f.skin('umber', base, eaves, ridge)
    # Alternating brick and pale dressings at the junction and outer corners.
    for x in (.27, f.length-.27):
        f.box('brick', x-.226, x+.226, -.02, .049, f.ground(x)+.056, eaves-.224)
        for k in range(11):
            z = 22.827+.696*k
            f.box('stone', x-.235, x+.235, -.014, .072, z, z+.19)
    for sign, half in ((-1, c), (1, f.length-c)):
        # Projected verge, with a separate darker drip under its light fascia.
        s = .035
        a, b = sorted((c+sign*.004, c+sign*(half-s)))
        def height(x):
            return apex-abs(x-c)*(apex-eaves)/half
        for mat, d0, d1, z0, z1 in (('trim', -.012, .22, -.334, -.092),
                                    ('stone', -.015, .325, -.092, .101)):
            f.relief(mat, [(a, height(a)+z0), (b, height(b)+z0),
                           (b, height(b)+z1), (a, height(a)+z1)], d0, d1)
        for j in range(1, 9):
            x = c+sign*half*j/9
            z = height(x)-.33
            f.box('trim', x-.078, x+.078, -.018, .156, z-.158, z+.037)
    f.box('stone', c-.153, c+.153, -.281, .347, apex-.296, apex+.176)


def _upstand(mesh, p, z, wall, cap, height, width):
    curb = p.difference(p.buffer(-width, join_style=2))
    mesh.extrude_polygon_walls(wall, curb, z, z+height-.084)
    mesh.extrude_polygon_walls(cap, curb, z+height-.084, z+height)
    mesh.cap_polygon(cap, curb, z+height)


def _lantern(f, c, y, length, width, z, top, count):
    """A two-pitch rooflight with lead upstand, divided glass and ridge roll."""
    a, b = c-length/2, c+length/2
    r = width/2
    f.box('lead', a-.077, b+.077, y-r-.077, y+r+.077, z-.03, z+.224, 'iron')
    for sign in (-1, 1):
        def slope(x, d, lift=0):
            return f.p(x, y+sign*d, top-abs(d)/r*(top-z-.218)+lift)
        for i in range(count):
            l, h = a+i*length/count, a+(i+1)*length/count
            pts = [slope(l, r), slope(h, r), slope(h, 0), slope(l, 0)]
            f.mesh.face('skylight' if i%2 == 0 else 'glass_clear', pts if sign > 0 else pts[::-1])
        for i in range(count+1):
            x = a+i*length/count
            pts = [slope(x-.032, r, .034), slope(x+.032, r, .034),
                   slope(x+.032, 0, .034), slope(x-.032, 0, .034)]
            f.mesh.face('zinc', pts if sign > 0 else pts[::-1])
        x = b if sign > 0 else a
        f.mesh.face('lead', [slope(x, r), slope(x, -r), slope(x, 0)])
    f.box('lead', a-.048, b+.048, y-.061, y+.061, top-.06, top+.057)


def _vent(f, c, d, w, l, z, top):
    a, b = c-w/2, c+w/2
    back, front = d-l/2, d+l/2
    f.box('steel', a, b, back, front, z-.022, top-.074)
    f.box('lead', a-.054, b+.054, back-.053, front+.053, top-.074, top, 'zinc')
    f.box('iron', a+.107, b-.107, front-.01, front+.019, z+.11, top-.172)
    for i in range(5):
        h = z+.14+(top-z-.375)*i/4
        f.box('grey', a+.133, b-.133, front+.008, front+.046, h, h+.035)


def _west_roof(fronts, base, z, peak):
    f = fronts[2]
    a, b, c, d = [k.a for k in fronts[:4]]
    back = fronts[9]
    def back_at(u):
        du = (back.a[0]-c[0])*f.dx + (back.a[1]-c[1])*f.dy
        return back.xy((u-du)/(back.dx*f.dx+back.dy*f.dy))
    # A lower inset roof reaches the rear party line, not an open hole in the slab.
    low = 33.29
    r, s = back_at(14.69), back_at(10.35)
    j, k = f.xy(14.69, -7.405), f.xy(10.35, -7.405)
    roof = sh.Polygon([a, b, c, d, back.a, r, j, k, s])
    terrace = sh.Polygon([s, k, j, r])
    mesh = f.mesh
    mesh.cap_polygon('felt', roof, z)
    mesh.cap_polygon('gravel', terrace, low)
    _upstand(mesh, roof, z, 'chalk', 'stone', .397, .285)
    _Front(mesh, back.a, r).skin('stock', base, z)
    _Front(mesh, r, s).skin('stock', base, low)
    _Front(mesh, s, a).skin('stock', base, z)
    for p, q in ((r, j), (j, k), (k, s)):
        wall = _Front(mesh, p, q)
        if p == j:
            wall.opening(2.17, 1.35, low+.12, low+2.321, 0, .211, 'pane', 'brick', 'iron')
            wall.box('iron', 2.138, 2.202, -.22, -.134, low+.172, low+2.263)
        wall.skin('stock', low, z)
    lip = _Front(mesh, r, s)
    lip.box('zinc', 0, lip.length, -.19, 0, low, low+.194)
    # High return on the chamfer, two smaller DSM highs, then the lift overrun.
    corner = fronts[1]
    corner.box('chalk', .043, corner.length-.043, -1.004, .018, z-.021, peak-.177)
    corner.box('trim', -.018, corner.length+.018, -1.047, .067, peak-.177, peak-.078)
    corner.box('stone', -.063, corner.length+.063, -1.108, .116, peak-.078, peak+.038)
    _lantern(f, 7.82, -6.64, 2.98, 2.1, z, 37.236, 4)
    _lantern(f, 7.87, -11.08, 3.52, 1.34, z, 37.026, 5)
    for i in range(7):
        u = .32+i*.88
        f.box('lead', u-.023, u+.023, -12.5, -.38, z-.008, z+.029)
    f.box('concrete', 13.857, 17.124, -6.948, -3.391, z-.032, peak-.185)
    f.box('lead', 13.755, 17.226, -7.047, -3.29, peak-.185, peak-.056, 'zinc')
    f.box('felt', 13.84, 17.142, -6.963, -3.375, peak-.06, peak)
    for x in (14.768, 16.199):
        f.box('iron', x-.519, x+.519, -3.405, -3.372, z+.463, peak-.448)
        for i in range(6):
            h = z+.511+i*.163
            f.box('steel', x-.481, x+.481, -3.386, -3.332, h, h+.056)


def _gable_planes(f, ridge, back_a, back_b, eave, deck, depth):
    """The gable planes meet a rising apron at two valleys, not at a flat lid."""
    c, high = ridge
    run = depth*(high-eave)/(deck-eave)
    a, b = (*f.a, eave), (*f.b, eave)
    r, v = f.p(c, 0, high), f.p(c, -run, high)
    p, q = (*back_a, deck), (*back_b, deck)
    mesh = f.mesh
    for pts in ((a, r, v), (r, b, v)):
        mesh.face('slate', pts)
    for pts in ((a, v, p), (b, q, v), (p, v, q)):
        mesh.face('lead', pts)
    f.box('zinc', c-.094, c+.094, -run-.072, .164, high-.068, high+.067)
    for end, half in ((0, c), (f.length, f.length-c)):
        sign = 1 if end == 0 else -1
        # Flashings on the apron follow the exact valley slope.
        def valley(t, offset):
            return f.p(end+sign*(half*t-offset), -run*t, eave+(high-eave)*t+.022)
        strip = [valley(.074, .136), valley(.074, 0), valley(.982, 0), valley(.982, .136)]
        mesh.face('zinc', strip if sign > 0 else strip[::-1])
        for i in range(1, 6):
            # Each seam is set on the *pitched* surface, clear of the ridge and apron.
            t = i/6
            x = end+sign*half*t
            h = eave+t*(high-eave)
            f.box('lead', x-.023, x+.023, -.976*run*t, -.074, h-.035, h+.035)


def _east_roof(fronts, base, west, deck, peak, eave, ridges):
    g, h, party, recess, ret, school, back = fronts[3:]
    mesh = g.mesh
    depth = 6.24
    def inset(a, b, f):
        along = (a[0]-b[0])*f.nx + (a[1]-b[1])*f.ny
        return (a[0]+(b[0]-a[0])*depth/along, a[1]+(b[1]-a[1])*depth/along)
    p, q = inset(g.a, back.a, g), inset(h.b, party.b, h)
    # Both sloping aprons share the line from the street bend to this mitre.
    scale = depth/(1+g.nx*h.nx+g.ny*h.ny)
    joint = (h.a[0]-(g.nx+h.nx)*scale, h.a[1]-(g.ny+h.ny)*scale)
    _gable_planes(g, ridges[0], p, joint, eave, deck, depth)
    _gable_planes(h, ridges[1], joint, q, eave, deck, depth)
    slab = sh.Polygon([p, joint, q, party.b, recess.b, ret.b, school.b])
    mesh.cap_polygon('roof_pale', slab, deck)
    _upstand(mesh, slab, deck, 'lead', 'zinc', .321, .214)
    # Exact triangular closure either side of the height crossover between roofs.
    t = (west-eave)/(deck-eave)
    cross = tuple(a+t*(b-a) for a, b in zip(g.a, p))
    mesh.face('chalk', [(*g.a, eave), (*cross, west), (*g.a, west)])
    mesh.face('brick', [(*p, west), (*cross, west), (*p, deck)])
    _Front(mesh, back.a, p).skin('brick', west, deck)
    mesh.quad('stock', (*party.a, base), (*q, base), (*q, deck), (*party.a, eave))
    _Front(mesh, q, party.b).skin('stock', base, deck)
    school.skin('stock', base, deck)
    for f in (recess, ret):
        c = f.length/2
        if f is recess:
            _portal(f, c, 1.48, 22.702, stone=False)
        else:
            f.opening(c, 1.554, 20.172, 22.335, 0, .154, 'iron', 'brick', 'bronze')
            for i in range(9):
                z = 20.332+i*.216
                f.box('steel', c-.711, c+.711, -.168, -.096, z, z+.065)
        for i, lo in enumerate((23.78, 27.213, 30.61, 33.937)):
            _steel_lights(f, c, 1.643 if f is recess else 1.28, lo, lo+2.136,
                          f is recess, 'pane' if i%2 else 'glass', stock=True, rise=.116)
        f.skin('stock', base, deck)
    _lantern(g, 7.363, -8.353, 2.524, 2.156, deck, peak-.066, 4)
    _vent(g, 1.47, -14.221, 1.562, 1.977, deck, peak)
    _vent(party, 10.612, -1.429, 2.82, 1.017, deck, peak-.297)


def build_refined(spec):
    mesh = ArchMesh(spec['label'])
    lot = spec['polygons'][0]
    fronts = [_Front(mesh, e['p0'], e['p1'], (e['z_ground_0'], e['z_ground_1']))
              for e in lot['edges']]
    base = spec['z_ground_min']-1.5
    west, deck, peak = spec['lidar_p50'], spec['lidar_p75'], spec['lidar_p95']
    for triangle in _triangles(sh.Polygon(lot['exterior'], lot['interiors'])):
        mesh.face('concrete', [(x, y, base) for x, y in reversed(triangle)])
    _showroom(fronts[:3], base, west)
    _west_roof(fronts, base, west, peak)
    eave = 31.82
    ridges = [(5.633, 36.247), (6.429, 35.998)]
    for i, ridge in enumerate(ridges):
        _gable(fronts[i+3], base, eave, ridge, i == 1)
    for z in (22.307, 26.248, 30.213):
        _course(fronts[3:5], [(0, z, 'stone'), (.092, z, 'stone'),
                              (.092, z+.175, 'stone'), (0, z+.201, 'trim')])
    _east_roof(fronts, base, west, deck, peak, eave, ridges)
    return [spec['label'], mesh.v, mesh.f, mesh.material, mesh.palette]
