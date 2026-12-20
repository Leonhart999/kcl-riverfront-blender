"""32 Tavistock Street, Covent Garden — the narrow house next to the corner.

The two entrance positions are from the local OSM way before simplification.
Elevation reference: No Swan So Fine, February 2022 (CC BY-SA 4.0),
https://commons.wikimedia.org/wiki/File:32_Tavistock_Street,_Covent_Garden,_February_2022.jpg
Historical identification: https://www.british-history.ac.uk/survey-london/vol36/pp226-229
The roof section follows the 1 m surface returns. Small rear dormers, leadwork
and flue details are inferred; the street roofline is deliberately unbroken.
"""
from math import cos, hypot, pi, sin
from random import Random

from refined_buildings.common import ArchMesh


class _Front:
    """Right-handed frame: u right as seen from the street, y INTO the lot."""

    def __init__(self, mesh, a, b):
        self.mesh = mesh
        self.x, self.y = a[:2]
        dx, dy = b[0] - self.x, b[1] - self.y
        self.w = hypot(dx, dy)
        self.dx, self.dy = dx / self.w, dy / self.w

    def local(self, xy):
        x, y = xy[0] - self.x, xy[1] - self.y
        return x * self.dx + y * self.dy, y * self.dx - x * self.dy

    def point(self, u, y, z):
        return self.x + u*self.dx - y*self.dy, self.y + u*self.dy + y*self.dx, z

    def face(self, mat, *pts):
        self.mesh.face(mat, [self.point(*p) for p in pts])

    def box(self, mat, l, r, b, h, near, far, top=None):
        self.mesh.box_local(mat, self.x, self.y, self.dx, self.dy, self.dy, -self.dx,
                            l, r, -far, -near, b, h, top_m=top)

    def panel(self, mat, l, r, b, h, y=0):
        self.face(mat, (l, y, b), (r, y, b), (r, y, h), (l, y, h))

    def rim(self, mat, rect, near, far, inset=0):
        # Sweep the four visible edges, never a face across the opening.
        l, r, b, h = rect
        a = [(l, near, b), (r, near, b), (r, near, h), (l, near, h)]
        l, r, b, h = inner = (l+inset, r-inset, b+inset, h-inset)
        c = [(l, far, b), (r, far, b), (r, far, h), (l, far, h)]
        for i in range(4):
            self.face(mat, a[i-1], a[i], c[i], c[i-1])
        return inner


def _lights(f, rect, y, cols, rows, glass, paint='ivory', rail=.05):
    """A rebated light, with the meeting rail proud of the glazing bars."""
    opening = f.rim(paint, rect, y, y+.009, rail)
    l, r, b, h = f.rim(paint, opening, y+.009, y+.058)
    f.box(glass, l, r, b, h, y+.058, y+.072)
    for i in range(1, cols):
        u = l + (r-l)*i/cols
        f.box(paint, u-.012, u+.012, b, h, y+.026, y+.060)
    for j in range(1, rows):
        z = b + (h-b)*j/rows
        mid = 2*j == rows and cols < 7
        half = .025 if mid else .013
        f.box(paint, l, r, z-half, z+half, y+(.002 if mid else .018), y+.062)
    return opening


def _bond(f, rng, l, r, b, h, density=.055):
    """Merge unvaried runs of London stocks; only occasional headers change tone."""
    low = b
    for row in range(round((h-b)/.076)):
        z = b + row*.076
        top = min(z+.076, h)
        x, cursor = .113*(row % 2), l
        while x+.226 < r:
            if x > l+.012 and rng.random() < density:
                if low < z:
                    f.panel('stock', l, r, low, z)
                    low = z
                if x > cursor+.001:
                    f.panel('stock', cursor, x, z, top)
                cursor = x + rng.choice((.111, .221))
                f.panel(rng.choice(('stone_dark', 'sand', 'sand')), x, cursor, z, top)
            x += .226
        if cursor > l:
            f.panel('stock', cursor, r, z, top)
            low = top
    if low < h-.00001:
        f.panel('stock', l, r, low, h)


def _jack_arch(f, l, r, z):
    # A shallow fan of gauged stocks, not a red or stone architrave.
    n = 19
    for j in range(n):
        s, t = j/n, (j+1)/n
        a, b = l + (r-l)*s, l + (r-l)*t
        c, d = a+.43*(s-.5), b+.43*(t-.5)
        mat = ('stock', 'sand', 'stock', 'stone_dark', 'stock')[j % 5]
        f.face(mat, (a, -.009, z), (b-.008, -.009, z),
               (d-.009, -.004, z+.265), (c, -.004, z+.265))


def _guard(f, l, r, z, height, y, count):
    """Black iron return rails with the inset rectangular loops of both guards."""
    top = z+height
    f.box('iron', l-.016, r+.016, top-.032, top, y-.02, y+.02)
    f.box('iron', l, r, z+.064, z+.086, y-.014, y+.014)
    for x in (l, r):
        f.box('iron', x-.014, x+.014, z, top-.016, y-.015, y+.015)
        f.box('iron', x-.013, x+.013, top-.03, top-.003, y+.01, .008)
    for j in range(count):
        x = l + (r-l)*(j+.5)/count
        d = .30*(r-l)/count
        for u in (x-d, x+d):
            f.box('iron', u-.009, u+.009, z+.078, top-.117, y-.009, y+.009)
        f.box('iron', x-d-.009, x+d+.009, top-.124, top-.104, y-.012, y+.012)
        f.box('iron', x-.01, x+.01, top-.112, top-.024, y-.01, y+.01)


def _boxwood(f, u, z):
    f.box('iron', u-.435, u+.435, z, z+.142, -.225, .01)
    f.box('slate_dark', u-.45, u+.45, z+.126, z+.17, -.253, .013, 'soil')
    for j in range(4):
        x = u + (j-1.5)*.212
        for dz, radius in ((.163, .118), (.257, .128), (.346 + .014*(j%2), .067)):
            ring = [(x+radius*cos(i*pi/3), -.133+radius*sin(i*pi/3), z+dz) for i in range(6)]
            if dz > .17:
                for i in range(6):
                    f.face('leaf3' if (i+j)%3 else 'leaf0', last[i-1], last[i], ring[i], ring[i-1])
            last = ring
        f.face('leaf1', *last)


def _upper(f, rng, floor, crown):
    mid = f.w/2
    low = floor+.29
    # Single, wide tripartite openings. The French light is taller than the two sashes.
    for j, (width, b, h) in enumerate(((2.19, floor+.105, floor+2.30),
                                        (2.25, floor+3.77, floor+5.34),
                                        (2.25, floor+6.78, floor+8.01))):
        l, r = mid-width/2, mid+width/2
        if j == 0:
            # The continuous stone apron stops either side of the full-height light.
            f.panel('stone_dark', 0, l, floor, low)
            f.panel('stone_dark', r, f.w, floor, low)
            f.panel('stone_dark', l, r, floor, b)
            f.box('stone_dark', l-.105, r+.105, floor+.025, b, -.34, .018)
        else:
            _bond(f, rng, 0, f.w, low, b)
            f.box('stone_dark', l-.045, r+.045, b-.12, b-.06, -.073, .014)
            f.box('chalk', l-.065, r+.065, b-.082, b+.008, -.117, .012)
        _bond(f, rng, 0, l, max(b, low), h)
        _bond(f, rng, r, f.w, max(b, low), h)
        _jack_arch(f, l, r, h)
        f.rim('timber_dark' if j == 0 else 'trim', (l, r, b, h), 0, .092)
        for a, c, n in ((l, mid-.595, 1), (mid-.595, mid+.595, 3), (mid+.595, r, 1)):
            _lights(f, (a, c, b, h), .092, n, 4 if j == 0 else 2,
                    ('pane', 'glass', 'glass_clear')[j], rail=.056)
        low = h
    _bond(f, rng, 0, f.w, low, crown)
    _guard(f, mid-1.23, mid+1.23, floor+.078, .977, -.287, 5)
    for x in (.895, f.w-.895):
        _boxwood(f, x, floor+.265)


def _number(f, u, z):
    # Signwritten outlines in the black fascia, as opposed to a projecting shop sign.
    three = [(1,16),(2,20),(12,20),(12,19),(6,12),(9,12),(12,10),(13,7),
             (12,3),(9,1),(6,0),(2,0),(0,2),(1,4),(3,4),(5,1),(8,2),(10,5),
             (10,8),(8,10),(4,10),(4,11),(9,17),(3,17)]
    two = [(1,15),(2,18),(5,20),(9,20),(12,18),(13,15),(12,12),(4,3),
           (11,3),(13,6),(12,0),(0,0),(0,1),(7,9),(10,14),(9,17),(7,19),
           (4,18),(3,15),(3,13),(1,13)]
    for shape, offset in ((three, -14), (two, 1)):
        f.face('ivory', *((u+(x+offset)*.009, -.154, z+(v-10)*.0095)
                          for x, v in reversed(shape)))


def _door(f, x, z, head, left):
    l, r, transom = x-.468, x+.468, head-.57
    f.box('granite_dark', l-.034, r+.034, z-.32, z-.036, -.24, .239)
    f.box('stone_dark', l-.041, r+.041, z-.054, z, -.252, .25)
    f.rim('shopfront_dark', (l, r, z, head), 0, .145)
    f.box('shopfront_dark', l, r, z, transom, .145, .209)
    for a in (l+.086, x+.031):
        for b, h in ((z+.125, z+.62), (z+.778, transom-.42), (transom-.344, transom-.08)):
            flat = f.rim('iron', (a, a+.351, b, h), .145, .122, .024)
            f.panel('shopfront_dark', *flat, .122)
    f.box('iron', l-.01, r+.01, transom-.045, transom+.013, .087, .151)
    _lights(f, (l, r, transom, head), .145, 1, 3, 'smoke', 'shopfront_dark', .056)
    f.box('steel', x-.136, x+.136, z+.668, z+.732, .109, .151)
    f.box('iron', x-.117, x+.117, z+.696, z+.715, .104, .112)
    if left:
        f.box('steel', x-.026, x+.026, z+1.544, z+1.667, .086, .15)
        f.box('zinc', x-.046, x+.046, z+1.552, z+1.591, .062, .106)
        f.box('steel', r-.08, r-.012, z+1.14, z+1.418, .045, .15)
        for j in range(4):
            zz = z+1.17+j*.056
            f.box('iron', r-.071, r-.021, zz, zz+.018, .037, .048)
    else:
        f.box('bronze', l+.06, l+.105, z+.928, z+1.057, .079, .15)


def _street(f, rng, edge, base, floor):
    w, head = f.w, floor-.565
    g0, g1 = edge['z_ground_0'], edge['z_ground_1']
    def grade(u):
        return g0 + (g1-g0)*u/w
    # Measured entrance stations along the original, unsimplified OSM frontage.
    centers = (.9097, w-.9097)
    l, r, b = 1.42, w-1.42, floor-2.485
    last = 0
    for i, x in enumerate(centers):
        z = grade(x)+.16
        f.panel('granite_dark', x-.468, x+.468, base, z)
        _door(f, x, z, head, i == 0)
    for a, c in ((last, centers[0]-.468), (centers[0]+.468, l),
                 (r, centers[1]-.468), (centers[1]+.468, w)):
        f.face('granite_dark', (a,0,base), (c,0,base), (c,0,grade(c)+.081), (a,0,grade(a)+.081))
        f.face('shopfront_dark', (a,0,grade(a)+.081), (c,0,grade(c)+.081), (c,0,head), (a,0,head))
    f.panel('granite_dark', l, r, base, g1+.102)
    _bond(f, rng, l, r, g1+.102, b, .28)
    f.box('iron', l-.06, r+.06, b-.104, b-.036, -.099, .02)
    f.box('chalk', l-.045, r+.045, b-.05, b+.008, -.127, .026)
    _guard(f, l+.037, r-.037, g1+.035, .905, -.395, 5)
    f.box('granite_dark', l-.043, r+.043, g0-.175, g1+.057, -.461, .01)
    # Seven by four leaded lights. Six crown-glass bullions are visible in the photo.
    f.rim('chalk', (l, r, b, head), 0, .018)
    a, c, s, t = _lights(f, (l,r,b,head), .018, 7, 4, 'glass_clear', 'chalk', .045)
    for i, j in ((1,0), (3,0), (5,1), (1,2), (3,3), (6,3)):
        x, z = a+(c-a)*(i+.5)/7, s+(t-s)*(j+.5)/4
        for radius, y in ((.141,.076), (.106,.043), (.063,.059)):
            ring = [(x+radius*cos(k*pi/5), y, z+radius*sin(k*pi/5)) for k in range(10)]
            if radius < .14:
                for k in range(10):
                    f.face('glass' if radius > .1 else 'skylight', last[k-1], last[k], ring[k], ring[k-1])
            last = ring
        f.face('glass', *last)
    f.panel('shopfront_dark', 0, w, head, floor)
    f.box('shopfront_dark', .027, w-.027, head-.008, floor-.086, -.15, .012)
    f.box('iron', .019, w-.019, floor-.105, floor-.053, -.19, .021)
    f.box('shopfront_dark', .021, w-.021, floor-.064, floor-.012, -.226, .023)
    f.box('lead', .024, w-.024, floor-.022, floor+.006, -.249, .012)
    for x in (.651, w-.651):
        _number(f, x, head+.237)


def _drain(f, ground, crown):
    # A single rainwater head and offset cast-iron downpipe on the left arris.
    for x, z in ((.076, ground-.05), (.076, crown-.53), (.19, crown-.32), (.19, crown-.139)):
        ring = [(x+.048*cos(i*pi/4), -.072+.048*sin(i*pi/4), z) for i in range(8)]
        if z > ground:
            for i in range(8):
                f.face('iron', last[i-1], last[i], ring[i], ring[i-1])
        last = ring
    for i in range(6):
        z = ground+.435+i*2.16
        f.box('shopfront_dark', .014, .138, z, z+.055, -.135, .013)
    f.box('shopfront_dark', .087, .293, crown-.201, crown-.018, -.159, .005)
    f.box('iron', .072, .308, crown-.05, crown+.01, -.177, .006)


def _dormer(f, u, y, sill, pitch, head):
    """Rear-facing lead cheeks terminate on the measured rear pitch."""
    back = _Front(f.mesh, f.point(u, y, 0), f.point(u-1, y, 0))
    length = (head-sill)/pitch
    half = .535
    back.rim('lead', (-half,half,sill,head), 0, .005, .112)
    hole = (-half+.112, half-.112, sill+.112, head-.112)
    back.rim('slate_dark', hole, .005, .058)
    _lights(back, hole, .058, 2, 2, 'glass', rail=.044)
    back.box('zinc', -half+.05, half-.05, sill+.063, sill+.117, -.079, .085)
    for sign in (-1, 1):
        x = half*sign
        cheek = [(x,0,sill), (x,length,head), (x,0,head)]
        back.face('lead', *(cheek if sign > 0 else reversed(cheek)))
    back.box('lead', -half-.069, half+.069, head-.018, head+.058, -.10, length+.13)
    back.box('zinc', -half-.077, half+.077, head-.031, head+.012, -.115, -.055)


def _stack(f, x, y, n, bottom, top):
    d = .204*n+.084
    f.box('lead', x-.291, x+.291, bottom, bottom+.58, y-d-.06, y+d+.06)
    f.box('umber', x-.234, x+.234, bottom+.431, top-.587, y-d, y+d)
    f.box('brick', x-.259, x+.259, top-.764, top-.687, y-d-.026, y+d+.026)
    f.box('stone_dark', x-.302, x+.302, top-.608, top-.502, y-d-.059, y+d+.059)
    for i in range(n):
        a, b, _ = f.point(x, y+.408*(i-(n-1)/2), 0)
        f.mesh.cylinder('terracotta', a, b, top-.51, .144, .098, .45, 9)
        f.mesh.cylinder('terracotta', a, b, top-.067, .114, .119, .067, 9, top_m='iron')


def _roof(f, spec, lot, base, crown):
    # The rear is wider than the facade, and fractionally skew to it. Clip just
    # 5 mm at the left rear corner where the simplified lot behind cuts across it.
    right, left = map(f.local, lot['exterior'][1:3])
    w = f.w
    def bounds(y):
        return left[0]*y/left[1], w+(right[0]-w)*y/right[1]
    cut_y = left[1]-.005
    cut = (bounds(cut_y)[0], cut_y)
    join = (left[0]+.52, left[1]+.52*(right[1]-left[1])/(right[0]-left[0]))
    boundary = [(0,0), (w,0), right, join, cut]
    f.face('granite_dark', *((x,y,base) for x,y in reversed(boundary)))

    def side(a, b, za, zb, mat='stock'):
        f.face(mat, (*a,base), (*b,base), (*b,zb), (*a,za))

    ridge, mid = spec['lidar_p75'], spec['lidar_p50']
    # Depth from Tavistock St, project Z. The ridge is at 4.4 m and the rear
    # lead valley at 8.55 m; the taller rear returns largely belong to the next lot.
    section = [(.31, mid-1.47), (.62, mid-1.42), (4.40, ridge),
               (8.55, mid-1.28), (9.84, mid-1.16)]
    curb, back = crown+.593, mid-.78
    for j, (a, b) in enumerate(zip(section, section[1:])):
        def line(station):
            y, z = station
            l, r = bounds(y)
            return [(l,y,z+.24), (l+.17,y,z+.24), (l+.17,y,z), (l+.255,y,z),
                    (r-.255,y,z), (r-.17,y,z), (r-.17,y,z+.24), (r,y,z+.24)]
        s, t = line(a), line(b)
        side(s[-1][:2], t[-1][:2], s[-1][2], t[-1][2])
        side(t[0][:2], s[0][:2], t[0][2], s[0][2])
        for k, mat in enumerate(('stone_dark','umber','lead','lead','lead','umber','stone_dark')):
            if k == 3 and j in (1, 2):
                # The slate and lap shadows partition the slope, not overlaid planes.
                def across(frac, i):
                    return tuple(u+(v-u)*frac for u,v in zip(s[i],t[i]))
                for row in range(15):
                    a0, lip, a1 = row/15, (row+.936)/15, (row+1)/15
                    for start, end, shade in ((a0,lip,'slate'), (lip,a1,'slate_dark')):
                        f.face(shade, across(start,3), across(start,4), across(end,4), across(end,3))
            else:
                f.face(mat, s[k], s[k+1], t[k+1], t[k])

    # Parapet inner returns abut both raised firebreaks, leaving no open corners.
    for (y,z), h, front in ((section[0],curb,True), (section[-1],back,False)):
        l, r = bounds(y)
        for x0, x1, low in ((l,l+.17,z+.24), (l+.17,r-.17,z), (r-.17,r,z+.24)):
            pts = [(x0,y,low), (x1,y,low), (x1,y,h), (x0,y,h)]
            f.face('lead', *(reversed(pts) if front else pts))
        if front:
            side((w,0), (r,y), curb, curb)
            side((l,y), (0,0), curb, curb)
            f.face('stone', (0,0,h), (w,0,h), (r,y,h), (l,y,h))
            f.panel('stone', 0, w, crown, curb)
            f.box('stone_dark', .014, w-.014, crown-.032, crown+.016, -.062, .01)
            f.box('trim', .015, w-.015, crown+.003, crown+.052, -.084, .012)
        else:
            pts = [(r,y), right, join, cut, (l,y)]
            for a,b in zip(pts,pts[1:]):
                side(a,b,h,h,'umber')
            f.face('stone_dark', *((x,v,h) for x,v in pts))
    f.box('lead', .218, bounds(4.39)[1]-.187, ridge-.069, ridge+.039, 4.31, 4.49)
    for i in range(1, 7):
        x = i*.86
        f.face('zinc', (x,8.55,mid-1.272), (x+.03,8.55,mid-1.272),
               (x+.03,9.84,mid-1.152), (x,9.84,mid-1.152))
    pitch = (ridge-section[3][1])/(8.55-4.40)
    for x in (1.65, 4.41):
        _dormer(f, x, 7.45, section[3][1]+1.10*pitch, pitch, ridge-.18)
    _stack(f, .358, 3.46, 3, ridge-1.09, spec['lidar_p95'])
    _stack(f, 5.672, 6.69, 2, ridge-1.66, spec['lidar_p95']-.25)


def build_refined(spec):
    mesh = ArchMesh(spec['label'])
    lot = spec['polygons'][0]
    street = lot['edges'][3]
    f = _Front(mesh, street['p0'], street['p1'])
    base = spec['z_ground_min']-1.5
    floor = (street['z_ground_0']+street['z_ground_1'])/2 + 3.45
    crown = spec['lidar_p50']-1.405
    rng = Random(196657757)
    _street(f, rng, street, base, floor)
    _upper(f, rng, floor, crown)
    _drain(f, street['z_ground_0'], crown)
    _roof(f, spec, lot, base, crown)
    return [spec['label'], mesh.v, mesh.f, mesh.material, mesh.palette]
