"""15 Exeter Street, immediately west of the former Old Bell.

The point for NHLE 1066825 falls within this five-sided lot:
https://www.wikidata.org/wiki/Q26319722
Street elevation, including the two different entrances and blue joinery:
https://commons.wikimedia.org/wiki/File:15_Exeter_Street,_Covent_Garden,_August_2022.jpg

The service court is inferred. The two falls, lead valley and positions of the
stacks interpret the 1 m survey, not an interior plan or a measured roof survey.
"""
from math import dist

import shapely as sh

from refined_buildings.common import ArchMesh


BLUE = 'azure'
DARK = 'shopfront_dark'


class _Wall:
    """A straight surveyed edge; u runs left to right, d is positive outside."""

    def __init__(self, mesh, edge):
        self.mesh = mesh
        self.x, self.y = edge['p0']
        x, y = edge['p1']
        self.length = dist(edge['p0'], edge['p1'])
        self.dx, self.dy = (x - self.x) / self.length, (y - self.y) / self.length
        self.g0, self.g1 = edge['z_ground_0'], edge['z_ground_1']
        self.holes = []

    def p(self, u, d, z):
        return self.x + u*self.dx + d*self.dy, self.y + u*self.dy - d*self.dx, z

    def grade(self, u):
        return self.g0 + (self.g1 - self.g0) * u / self.length

    def panel(self, mat, rect, d=0):
        a, b, low, high = rect
        p = self.p
        self.mesh.quad(mat, p(a,d,low), p(b,d,low), p(b,d,high), p(a,d,high))

    def skin(self, mat, base, top, plinth=True):
        """Close only piers and spandrels. When plinth=True, follow the pavement."""
        p, width = self.p, self.length
        low, high = self.g0 + .058, self.g1 + .058
        if plinth:
            self.mesh.quad('granite_dark', p(0,0,base), p(width,0,base),
                           p(width,0,high), p(0,0,low))
        holes = sorted(self.holes)
        levels = sorted({base, top, *(z for rect in holes for z in rect[2:] if base < z < top)})
        for z, h in zip(levels, levels[1:]):
            if h <= z + 1e-6:
                continue
            if plinth and z == base:
                self.mesh.quad(mat, p(0,0,low), p(width,0,high), p(width,0,h), p(0,0,h))
                continue
            start = 0
            for a, b, bottom, head in holes:
                if bottom <= z + 1e-6 and head >= h - 1e-6:
                    if a > start + 1e-6:
                        self.panel(mat, (start, a, z, h))
                    start = b
            if start < width - 1e-6:
                self.panel(mat, (start, width, z, h))

    def surround(self, rect, d, *profile):
        """Sweep a mitred rebate; return the unfilled inner rectangle."""
        a, b, lo, hi = rect
        p = self.p
        outer = [p(a,d,lo), p(b,d,lo), p(b,d,hi), p(a,d,hi)]
        for mat, inset, depth in profile:
            a, b, lo, hi = a + inset, b - inset, lo + inset, hi - inset
            inner = [p(a,depth,lo), p(b,depth,lo), p(b,depth,hi), p(a,depth,hi)]
            for i in range(4):
                self.mesh.quad(mat, outer[i-1], outer[i], inner[i], inner[i-1])
            outer = inner
        return a, b, lo, hi

    def relief(self, mat, rect, back, front):
        self.surround(rect, back, (mat, 0, front))
        self.panel(mat, rect, front)

    def solid(self, mat, rect, back, front):
        a, b, lo, hi = rect
        self.mesh.box_local(mat, self.x, self.y, self.dx, self.dy, self.dy, -self.dx,
                            a, b, back, front, lo, hi)

    def profile(self, a, b, z, steps):
        """Extrude a section along the wall, with closed end returns."""
        points = [(0, z)] + [(d, h) for _, d, h in steps]
        left = [self.p(a, d, h) for d, h in points]
        right = [self.p(b, d, h) for d, h in points]
        for i, (mat, _, _) in enumerate(steps):
            self.mesh.quad(mat, left[i], right[i], right[i+1], left[i+1])
        self.mesh.face(steps[0][0], left)
        self.mesh.face(steps[0][0], right[::-1])


def _gauged_head(w, a, b, z):
    """Shallow splayed yellow-brick flat arch with radial mortar joints."""
    top = z + .255
    def point(t, upper, d):
        spread = .157 if upper else 0
        return w.p(a - spread + t * (b - a + 2*spread), d, top if upper else z)

    outer = [point(t, up, .016) for t, up in ((0,0), (1,0), (1,1), (0,1))]
    back = [point(t, up, 0) for t, up in ((0,0), (1,0), (1,1), (0,1))]
    for i in range(4):
        w.mesh.quad('stock', back[i-1], back[i], outer[i], outer[i-1])
    for i in range(11):
        l, r = i / 11, (i+1) / 11
        t = r - .009 if i < 10 else r
        w.mesh.quad('sand', point(l,0,.016), point(t,0,.016), point(t,1,.016), point(l,1,.016))
        if t < r:
            w.mesh.quad('stone_dark', point(t,0,.016), point(r,0,.016),
                        point(r,1,.016), point(t,1,.016))


def _sash(w, rect, glass, street=False):
    """Separate upper and lower lights, slid on different planes in the box frame."""
    w.holes.append(rect)
    a, b, sill, head = rect
    if street:
        _gauged_head(w, a, b, head)
    else:
        w.relief('umber', (a-.055, b+.055, head, head+.135), 0, .025)
    w.profile(a-.056, b+.056, sill-.099,
              [('stone_dark', .092, sill-.099), ('stone', .143, sill-.076),
               ('stone', .143, sill-.018), ('ivory', 0, sill)])
    lining = 'render_cream' if street else 'stock'
    l, r, bot, top = w.surround(rect, 0, (lining, 0, -.113), ('ivory', .046, -.113))
    mid = (bot + top) / 2
    for low, high, d in ((bot, mid-.029, -.18), (mid+.029, top, -.136)):
        x, y, z, h = w.surround((l,r,low,high), -.113,
                                ('trim', 0, d), ('ivory', .027, d), ('ivory', .007, d-.025))
        w.solid(glass, (x,y,z,h), d-.051, d-.025)
        count = 3 if street else 2
        for i in range(1, count):
            u = x + (y-x)*i/count
            w.relief('ivory', (u-.011, u+.011, z, h), d-.025, d-.004)
        if street:
            k = (z+h) * .5
            w.relief('ivory', (x,y,k-.011,k+.011), d-.025, d-.009)
    w.relief('ivory', (l,r,mid-.029,mid+.029), -.113, -.094)


def _field(w, rect, d, mat):
    """Raised moulding and a bevel down to the recessed timber panel."""
    w.surround(rect, d, (mat, .015, d+.024), (mat, .024, d+.024),
               ('slate_dark', .019, d))


def _display(w, a, b, head):
    sill = 17.42
    opening = a, b, sill, head
    w.holes.append(opening)
    glass = w.surround(opening, 0, (BLUE, .057, .019), ('slate_dark', .017, -.068),
                        (BLUE, .022, -.081))
    w.solid('pane', glass, -.112, -.081)
    mid = (a + b) / 2
    for l, r in ((a, mid), (mid, b)):
        _field(w, (l+.076, r-.076, w.grade(mid)+.187, sill-.162), 0, BLUE)
    w.profile(a, b, sill-.099, [(BLUE, .115, sill-.099), (BLUE, .115, sill-.044),
                               ('glass', .054, sill-.013), (BLUE, 0, sill)])


def _number(w, u, z, d):
    # The small brass 15 on the separate right-hand entrance.
    for outline in [((0,7),(2,9),(3,9),(3,0),(2,0),(2,7),(0,6)),
                    ((5,9),(10,9),(10,8),(6,8),(6,5),(9,5),(10,4),(10,1),
                     (9,0),(5,0),(5,1),(9,1),(9,4),(5,4))]:
        w.mesh.face('gold', [w.p(u + (x-5)*.013, d, z + y*.013) for x,y in reversed(outline)])


def _vent(w, rect, depth, frame='iron'):
    a, b, z, h = w.surround(rect, depth, (frame, .047, depth+.023),
                           ('iron', 0, depth-.096))
    w.panel(DARK, (a,b,z,h), depth-.096)
    n = max(3, round((h-z)/.078))
    for i in range(n):
        bottom = z + (h-z) * i/n
        upper = bottom + (h-z)*.80/n
        p = w.p
        w.mesh.quad('lead', p(a,depth,bottom), p(b,depth,bottom),
                    p(b,depth-.065,upper), p(a,depth-.065,upper))


def _door(w, a, b, head, kind):
    center = (a+b)/2
    step = w.grade(center) + .16
    opening = a, b, step, head
    w.holes.append(opening)
    w.relief('stone_dark', (a,b,step-.217,step), 0, .154)
    d = {'shop': -.108, 'hall': -.355, 'yard': -.225}[kind]
    trim = 'timber_dark' if kind == 'yard' else BLUE
    leaf = trim if kind == 'shop' else DARK
    l, r, z, top = w.surround(opening, 0, (trim, 0, d+.065), (trim, .047, d+.065),
                             ('slate_dark', .014, d))
    transom = step + 2.1
    w.relief(trim, (l,r,transom,transom+.073), d, d+.056)
    fan = l, r, transom+.073, top
    if kind == 'yard':
        _vent(w, fan, d)
    else:
        pane = w.surround(fan, d, (trim, .034, d), (trim, 0, d-.047))
        w.solid('glass', pane, d-.076, d-.047)
        if kind == 'shop':
            for t in (1/3, 2/3):
                u = l + (r-l)*t
                w.relief(trim, (u-.019,u+.019,pane[2],pane[3]), d-.047, d+.008)

    if kind == 'shop':
        rail = step + .86
        w.panel(leaf, (l,r,z,rail), d)
        glass = w.surround((l,r,rail,transom), d, (leaf, .103, d),
                           ('slate_dark', .021, d+.017), (leaf, .018, d-.039))
        w.solid('smoke', glass, d-.07, d-.039)
        for x, y in ((l,center), (center,r)):
            _field(w, (x+.062,y-.062,z+.113,z+.52), d, leaf)
    else:
        w.panel(leaf, (l,r,z,transom), d)
        _field(w, (l+.073,r-.073,z+.091,z+.506), d, leaf)
        if kind == 'hall':
            _field(w, (l+.073,r-.073,z+.839,transom-.123), d, leaf)
            _number(w, center, z+1.515, d+.008)
        else:
            w.relief('lead', (l+.02,r-.02,z+.015,z+.135), d, d+.012)
    if kind != 'yard':
        w.relief('gold', (center-.146,center+.146,z+.612,z+.704), d, d+.028)
        w.relief('bronze', (center-.117,center+.117,z+.649,z+.678), d+.028, d+.033)
    x = r-.059 if kind == 'shop' else l+.059
    for y in (z+.898, z+1.128):
        w.relief('bronze', (x-.02,x+.02,y-.018,y+.018), d, d+.085)
    w.solid('gold' if kind != 'yard' else 'steel', (x-.015,x+.015,z+.874,z+1.152), d+.07, d+.103)


def _shop(w):
    head = 19.315
    _display(w, .335, 1.94, head)
    _door(w, 2.115, 3.088, head, 'shop')
    _display(w, 3.28, 4.838, head)
    _door(w, 5.02, 5.992, head, 'hall')
    for u in (.251, 2.027, 4.929, 6.075):
        foot = w.grade(u) + .225
        w.relief('slate_dark', (u-.084,u+.084,foot-.28,foot), 0, .127)
        w.relief(BLUE, (u-.067,u+.067,foot,head-.067), 0, .096)
        w.relief('glass', (u-.082,u+.082,head-.067,head), 0, .132)
    w.relief('steel', (6.015,6.132,17.86,18.15), .096, .138)
    w.relief('iron', (6.037,6.11,18.03,18.12), .138, .151)
    # The old blue fasciaboard finishes below the neighbouring pub's sign band.
    w.profile(.112, w.length-.24, head,
              [(BLUE,.143,head), ('slate_dark',.143,19.39), (BLUE,.208,19.42),
               (BLUE,.208,19.462), ('slate_dark',.108,19.475), (BLUE,.108,19.84),
               (BLUE,.177,19.86), (BLUE,.242,19.914), ('lead',.242,19.955), ('lead',0,19.988)])
    x, y, _ = w.p(3.18, .061, 0)
    w.mesh.cylinder('bronze', x, y, w.grade(3.18)-.05, .044, .044, head-w.grade(3.18)+.05, 9)
    for z in (16.88, 18.32):
        w.relief('iron', (3.102,3.258,z,z+.04), 0, .117)
    return 19.988


def _street(w, base, top):
    fascia = _shop(w)
    w.skin(BLUE, base, 19.315)
    w.holes.clear()
    # Two wider-spaced axes here, not a continuation of the Old Bell's five
    # bays. Its first-floor heads and main cornice register with the two upper
    # courses below. The temporary window graphics are deliberately omitted.
    rows = [(20.425,22.465,1.11), (23.48,25.165,1.095), (26.27,27.505,1.015)]
    for i, (sill, head, width) in enumerate(rows):
        for j, u in enumerate((1.796, 4.655)):
            glass = ('smoke','glass','glass_clear')[i] if j == 0 else 'glass'
            _sash(w, (u-width/2, u+width/2, sill, head), glass, street=True)
    # The moulding forms the skin between its two returns. Close both ends.
    w.panel(BLUE, (0,.112,19.315,fascia))
    w.panel(BLUE, (w.length-.24,w.length,19.315,fascia))
    w.skin('stock', fascia, top, plinth=False)


def _yard(w, side, base, top, outlet, outlet_z):
    _door(w, .777, 1.999, 19.924, 'yard')
    for sill, head in ((20.46,21.82), (23.12,24.45), (25.81,27.13)):
        _sash(w, (.951,1.825,sill,head), 'smoke')
    for sill, head in ((18.045,19.68), (20.77,22.49), (23.56,25.145), (26.271,27.47)):
        _sash(w, (3.908,5.237,sill,head), 'glass' if sill > 20 else 'pane')
    for z in (18.21, 19.525):
        w.relief('iron', (3.82,5.33,z,z+.044), 0, .089)
    for i in range(7):
        u = 3.962 + i*.203
        w.solid('iron', (u-.014,u+.014,18.21,19.569), .062, .106)
    w.skin('stock', base, top)

    # This short return is beyond the corner pub's party wall. Nothing is
    # projected into the shared part of the boundary.
    for z in (19.23, 24.63):
        vent = .591, 1.241, z, z+.396
        side.holes.append(vent)
        _vent(side, vent, 0)
    side.skin('stock', base, top)

    # Cast iron hopper and shoes sit under the actual centre of the valley.
    x, y, _ = w.p(outlet, .147, 0)
    foot = w.grade(outlet) - .071
    w.mesh.cylinder('iron', x, y, foot, .065, .065, outlet_z-foot-.289, 10)
    w.mesh.cylinder('iron', x, y, outlet_z-.289, .069, .162, .237, 8)
    w.mesh.cylinder('iron', x, y, outlet_z-.052, .181, .181, .064, 8)
    w.relief('lead', (outlet-.11,outlet+.11,outlet_z,outlet_z+.081), 0, .215)
    for h in (17.43, 19.95, 22.59, 25.33, 27.9):
        w.relief('iron', (outlet-.105,outlet+.105,h,h+.042), 0, .093)
        w.mesh.cylinder('iron', x, y, h-.011, .08, .08, .064, 10)


def _stack(w, u, v, high, finish):
    """Party-line stack, with a lead apron cut to the pitch of its own leaf."""
    a, b = u-.326, u+.326
    corners = [(a,v-.756), (b,v-.756), (b,v+.756), (a,v+.756)]
    bottom = [w.p(x,-y,finish(x,y)) for x,y in corners]
    flashing = [w.p(x,-y,finish(x,y)+.127) for x,y in corners]
    cap = [w.p(x,-y,high-.747) for x,y in corners]
    for i in range(4):
        w.mesh.quad('lead', bottom[i-1], bottom[i], flashing[i], flashing[i-1])
        w.mesh.quad('stock', flashing[i-1], flashing[i], cap[i], cap[i-1])
    w.solid('umber', (a-.035,b+.035,high-.747,high-.654), -v-.794,-v+.794)
    w.solid('stone_dark', (a-.073,b+.073,high-.654,high-.535), -v-.832,-v+.832)
    for offset in (-.465, 0, .465):
        x, y, _ = w.p(u,-v+offset,0)
        w.mesh.cylinder('terracotta', x, y, high-.535, .146, .107, .449, 9)
        w.mesh.cylinder('terracotta', x, y, high-.086, .137, .137, .086, 9, top_m='iron')


def _roof(w, rear, polygon, spec):
    """A London butterfly roof: both pitches fall into a rear-draining channel."""
    mesh = w.mesh
    median, shoulder, peak = (spec[k] for k in ('lidar_p50', 'lidar_p75', 'lidar_p95'))
    cap = shoulder + .13
    inner = polygon.buffer(-.24, join_style='mitre')
    rim = polygon.difference(inner)
    mesh.extrude_polygon_walls('lead', rim, cap-.082, cap)
    mesh.cap_polygon('stone_dark', rim, cap)

    def uv(x, y):
        return ((x-w.x)*w.dx + (y-w.y)*w.dy, (y-w.y)*w.dx - (x-w.x)*w.dy)

    # The survey has a 28.4-28.6 m trough near u=3 and higher returns by both
    # party walls; keep all levels in the project datum, not above local grade.
    left, right = 2.836, 3.154
    def finish(u, v):
        return median - .353 + .017*(8-v) + max(.285*(left-u), .326*(u-right), 0)

    def slab(a, b, v0, v1):
        return sh.Polygon([w.p(u,-v,0)[:2] for u, v in ((a,v0), (b,v0), (b,v1), (a,v1))])

    # Clip the pitches, rather than connecting one offset corner to another.
    # This preserves the extra bend on the east edge all the way to the coping.
    for a, b, mat in ((-1,left,'slate'), (left,right,'lead'), (right,w.length+1,'slate')):
        section = sh.orient_polygons(inner.intersection(slab(a,b,-1,10)))
        pts = list(section.exterior.coords)[:-1]
        heights = [finish(*uv(*pt)) for pt in pts]
        mesh.face(mat, [(*pt,z) for pt,z in zip(pts, heights)])
        for i, q in enumerate(pts):
            p = pts[i-1]
            if any(max(abs(uv(*pt)[0]-seam) for pt in (p,q)) < 1e-6 for seam in (left,right)):
                continue
            z0, z1 = heights[i-1], heights[i]
            mesh.quad('lead', (*q,z1), (*p,z0), (*p,z0+.094), (*q,z1+.094))
            mesh.quad('stock', (*q,z1+.094), (*p,z0+.094), (*p,cap-.082), (*q,cap-.082))

    _stack(w, .706, 2.84, peak, finish)
    _stack(w, 5.808, 2.969, peak+.235, finish)

    # A low rooflight over the raised patch at the rear of the west pitch.
    a, b, v0, v1 = .576, 1.919, 5.639, 7.426
    curb = shoulder + .067
    corners = [(a,v0), (b,v0), (b,v1), (a,v1)]
    for i, (u,v) in enumerate(corners):
        x, y = corners[i-1]
        mesh.quad('lead', w.p(x,-y,finish(x,y)), w.p(u,-v,finish(u,v)),
                  w.p(u,-v,curb), w.p(x,-y,curb))
    ridge, crown = (a+b)/2, curb+.314
    for v in (v0,v1):
        end = [w.p(a,-v,curb), w.p(b,-v,curb), w.p(ridge,-v,crown)]
        mesh.face('zinc', end if v == v0 else end[::-1])
    for x, z, y, h in ((a,curb,ridge,crown), (ridge,crown,b,curb)):
        for i in range(7):
            start = v0 + (v1-v0-.045)*(i//2)/3
            end = start + .045
            if i % 2:
                start, end = end, start+(v1-v0-.045)/3
            mesh.quad('skylight' if i % 2 else 'zinc', w.p(x,-start,z), w.p(y,-start,h),
                      w.p(y,-end,h), w.p(x,-end,z))
    w.solid('zinc', (ridge-.035,ridge+.035,crown-.026,crown+.032), -v1-.014,-v0+.014)

    u0, v0 = uv(*rear.p(0,0,0)[:2])
    u1, v1 = uv(*rear.p(rear.length,0,0)[:2])
    center = (left+right)/2
    t = (center-u0)/(u1-u0)
    return cap-.082, t*rear.length, finish(center, v0 + (v1-v0)*t)


def build_refined(spec):
    mesh = ArchMesh(spec['label'])
    lot = spec['polygons'][0]
    shape = sh.Polygon(lot['exterior'], lot['interiors'])
    west, street, east, side, rear = [_Wall(mesh, e) for e in lot['edges']]
    base = spec['z_ground_min'] - 1.5
    mesh.face('granite_dark', [(*pt,base) for pt in reversed(lot['exterior'][:-1])])
    top, outlet, gutter_z = _roof(street, rear, shape, spec)
    for party in (west, east):
        party.skin('stock', base, top)
    _street(street, base, top)
    _yard(rear, side, base, top, outlet, gutter_z)
    return [spec['label'], mesh.v, mesh.f, mesh.material, mesh.palette]
