"""#67, SOHO Coffee, 215 Strand (https://sohocoffee.com/stores/the-strand/).

The Strand centreline is 8.90 m out along the normal of edge 6 (dot 0.999).
Edge 0 is the splay into Devereux Court, opposite The George. Edges 3 and 5
are party walls. The surveyed outline, levels and roof height clusters govern
this reconstruction; the shop joinery and historic elevations are inferred.
"""
from math import cos, hypot, pi, sin

from shapely import Polygon

from refined_buildings.common import ArchMesh


def _outline(a, b, low, high, rise=0):
    """Counterclockwise opening in the facade plane, including a segmental head."""
    if not rise:
        return [(a, low), (b, low), (b, high), (a, high)]
    return [(a, low), (b, low)] + [
        (b - (b - a) * k / 8, high - rise * (1 - k / 4) ** 2) for k in range(9)
    ]


class _Wall:
    def __init__(self, mesh, edge):
        self.mesh = mesh
        self.edge = edge
        self.x, self.y = edge['p0']
        dx, dy = edge['p1'][0] - self.x, edge['p1'][1] - self.y
        self.length = hypot(dx, dy)
        self.dx, self.dy = dx / self.length, dy / self.length

    def point(self, u, d, z):
        return (self.x + u * self.dx + d * self.dy,
                self.y + u * self.dy - d * self.dx, z)

    def along(self, xy):
        return (xy[0] - self.x) * self.dx + (xy[1] - self.y) * self.dy

    def grade(self, u):
        g = self.edge['z_ground_0']
        return g + (self.edge['z_ground_1'] - g) * u / self.length

    def box(self, mat, a, b, back, front, low, high):
        self.mesh.box_local(mat, self.x, self.y, self.dx, self.dy, self.dy, -self.dx,
                            a, b, back, front, low, high)

    def face(self, mat, path, d=0):
        self.mesh.face(mat, [self.point(u, d, z) for u, z in path])

    def join(self, mat, path, d, other, depth):
        """A return at every side of a cutout; reverse the depth for relief."""
        p = [self.point(x, d, z) for x, z in path]
        q = [self.point(x, depth, z) for x, z in other]
        for i in range(len(p)):
            self.mesh.quad(mat, p[i-1], p[i], q[i], q[i-1])

    def relief(self, mat, path, back, front):
        self.join(mat, path, back, path, front)
        self.face(mat, path, front)

    def panel(self, mat, a, b, front, low, high):
        self.relief(mat, _outline(a, b, low, high), 0, front)

    def masonry(self, mat, low, high, openings, rise=0, plinth=False):
        """Skin only the piers and spandrels; the openings stay completely empty."""
        def pier(l, r, top):
            lb = self.grade(l) + .10 if plinth else low
            rb = self.grade(r) + .10 if plinth else low
            self.face(mat, [(l, lb), (r, rb), (r, top), (l, top)])

        if plinth:
            self.face('granite_dark', [(0, low), (self.length, low),
                      (self.length, self.grade(self.length) + .10), (0, self.grade(0) + .10)])
        start = 0
        for a, b, sill, head in openings:
            pier(start, a, high)
            pier(a, b, sill)
            arc = _outline(a, b, sill, head, rise)[2:]
            for right, left in zip(arc, arc[1:]):
                self.face(mat, [left, right, (right[0], high), (left[0], high)])
            start = b
        pier(start, self.length, high)

    def light(self, span, *, reveal='trim', frame='ivory', glass='pane', upper=None,
              depth=.22, plane=0, splay=0, rise=0, rail=.5, split=False, width=.072):
        """Splayed or square reveal, rebated frame, inset glazing and meeting rails."""
        a, b, low, high = span
        gd = plane - depth
        outside = _outline(*span, rise)
        sash = _outline(a + splay, b - splay, low, high, rise)
        l, r = a + splay + width, b - splay - width
        bot, top = low + width, high - width
        inside = _outline(l, r, bot, top, rise)
        self.join(reveal, outside, plane, sash, gd + .062)
        self.join(frame, sash, gd + .062, inside, gd + .062)
        self.join(frame, inside, gd + .062, inside, gd)
        bar = bot + (top - bot) * rail
        self.face(glass, _outline(l, r, bot, bar), gd)
        self.face(upper or glass, [(l, bar), (r, bar), *inside[2:]], gd)
        self.box(frame, l - .004, r + .004, gd - .008, gd + .042, bar - .034, bar + .034)
        if split:
            c = (a + b) / 2
            self.box(frame, c - .033, c + .033, gd - .012, gd + .054, bot - .006, top + .006)
        if rise:
            # The fanlight ribs meet the actual segmental head at its quarter points.
            for s in (-1, 1):
                centre = (l + r) / 2
                u = centre + s * .042
                v = centre + s * (r - l) / 4
                z = top - rise / 4
                self.relief(frame, [(u-.022, bar), (u+.022, bar), (v+.022, z), (v-.022, z)],
                            gd - .004, gd + .037)


def _mitre(prev, wall, prev_d, d):
    """Intersection of adjacent parallel offsets, including unequal projections."""
    dot = prev.dx * wall.dx + prev.dy * wall.dy
    u = (prev_d - d * dot) / (prev.dy * wall.dx - prev.dx * wall.dy)
    return wall.point(u, d, 0)[:2]


def _belt(walls, z, profile):
    """Run a moulding continuously around the splay, diminishing into the lane."""
    run = [walls[i] for i in (6, 0, 1, 2)]
    scales = (1, .73, .42, .42)
    corners = [run[0].point(0, 1, 0)[:2]]
    for i in range(1, len(run)):
        corners.append(_mitre(run[i-1], run[i], scales[i-1], scales[i]))
    corners.append(run[-1].point(run[-1].length, scales[-1], 0)[:2])
    origins = [w.edge['p0'] for w in run] + [run[-1].edge['p1']]
    mesh = run[0].mesh
    rows = []
    for mat, h, projection in profile:
        row = [(x + (cx-x)*projection, y + (cy-y)*projection, z+h)
               for (x, y), (cx, cy) in zip(origins, corners)]
        if rows:
            prev = rows[-1]
            for i in range(4):
                mesh.quad(mat, prev[i], prev[i+1], row[i+1], row[i])
        rows.append(row)
    mesh.face(profile[0][0], [row[0] for row in rows])
    mesh.face(profile[0][0], [row[-1] for row in reversed(rows)])


def _sign(w, centre, z):
    """Individual raised shop letters. Coordinates are in an eight-unit cap height."""
    glyphs = {
        'S': [(0,0),(6,0),(6,4.7),(1.4,4.7),(1.4,6.6),(6,6.6),(6,8),
              (0,8),(0,3.3),(4.6,3.3),(4.6,1.4),(0,1.4)],
        'H': [(0,0),(1.4,0),(1.4,3.3),(4.6,3.3),(4.6,0),(6,0),(6,8),
              (4.6,8),(4.6,4.7),(1.4,4.7),(1.4,8),(0,8)],
        'C': [(0,0),(6,0),(6,1.4),(1.4,1.4),(1.4,6.6),(6,6.6),(6,8),(0,8)],
        'E': [(0,0),(6,0),(6,1.4),(1.4,1.4),(1.4,3.3),(5,3.3),(5,4.7),
              (1.4,4.7),(1.4,6.6),(6,6.6),(6,8),(0,8)],
        'F': [(0,0),(1.4,0),(1.4,3.3),(5,3.3),(5,4.7),(1.4,4.7),
              (1.4,6.6),(6,6.6),(6,8),(0,8)],
    }
    cursor = centre - 2.03
    for word, scale in [('SOHO', .059), ('COFFEE', .039)]:
        for ch in word:
            if ch == 'O':
                rings = [[(cursor + scale*(3 + (3-r)*cos(k*pi/6)),
                           z + scale*(4-r)*sin(k*pi/6)) for k in range(12)] for r in (0, 1.4)]
                outer, inner = rings
                w.join('ivory', outer, .112, outer, .154)
                w.join('ivory', outer, .154, inner, .154)
                w.join('ivory', inner, .154, inner, .112)
            else:
                w.relief('ivory', [(cursor+x*scale, z+(y-4)*scale) for x, y in glyphs[ch]],
                         .112, .154)
            cursor += 8.2 * scale
        cursor += .27


def _door(w, a, b, head):
    return a, b, w.grade((a+b)/2) + .16, head


def _entrance(w, opening, double=False, service=False):
    a, b, step, top = opening
    d = -.5 if double else -.29
    w.panel('stone_dark', a-.04, b+.04, .16 if double else .075, step-.55, step)
    w.light(opening, reveal='granite_dark', frame='shopfront_dark', glass='timber_dark'
            if service else 'glass', upper='glass_clear', splay=.20 if double else .03,
            depth=-d, rail=.76, split=double, width=.105)
    left, right = (a+.30, b-.30) if double else (a+.13, b-.13)
    for l, r in ([(left, (a+b)/2-.035), ((a+b)/2+.035, right)] if double else [(left, right)]):
        w.box('shopfront_dark', l, r, d-.014, d+.045, step+.08, step+.36)
        w.box('bronze' if service else 'gold', l+.035, r-.035, d+.04, d+.053, step+.12, step+.24)
        handle = l+.095 if l > (a+b)/2 else r-.095
        for h in (.91, 1.47):
            w.box('bronze', handle-.022, handle+.022, d-.006, d+.09, step+h, step+h+.038)
        w.box('gold', handle-.017, handle+.017, d+.08, d+.12, step+.83, step+1.59)


def _shop(w, base, floor):
    head = floor - .89
    apertures = [(.42, 2.70, w.grade(1.56)+.55, head), _door(w, 2.99, 5.29, head),
                 (5.58, 7.98, w.grade(6.78)+.55, head), _door(w, 8.74, 10.41, head)]
    w.masonry('stone_warm', base, floor, apertures, plinth=True)
    _entrance(w, apertures[1], double=True)
    _entrance(w, apertures[3])
    for opening in (apertures[0], apertures[2]):
        a, b, low, _ = opening
        w.light(opening, reveal='shopfront_dark', frame='shopfront_dark', glass='glass_clear',
                upper='window_warm', depth=.17, rail=.72, split=True)
        w.panel('granite_dark', a-.02, b+.02, .075, w.grade(a)-.12, low-.035)
        w.box('bronze', a-.03, b+.03, -.012, .104, low-.085, low+.025)
    for x in (.30, 2.845, 5.435, 8.10):
        w.panel('shopfront_dark', x-.12, x+.12, .123, w.grade(x)+.12, head-.05)
        w.box('granite_dark', x-.15, x+.15, -.035, .159, w.grade(x)-.12, w.grade(x)+.49)
        w.box('bronze', x-.155, x+.155, -.03, .17, head-.16, head+.018)
        w.box('gold', x-.028, x+.028, .116, .134, w.grade(x)+.54, head-.23)
    w.panel('shopfront_dark', .125, 8.275, .117, head, floor-.19)
    for dz in (.023, .63):
        w.box('gold', .17, 8.23, .113, .13, head+dz, head+dz+.025)
    _sign(w, 4.20, head+.345)
    # Separate stone portal for the rooms above the shop.
    for x in (8.56, 10.59):
        w.box('trim', x-.16, x+.16, -.008, .106, w.grade(x)+.05, head+.20)
        w.box('stone_dark', x-.205, x+.205, -.02, .15, w.grade(x)-.11, w.grade(x)+.48)
    w.box('stone', 8.36, 10.79, -.03, .16, head+.02, head+.27)
    w.box('trim', 8.30, 10.85, -.01, .25, head+.25, head+.35)
    w.relief('render_cream', [(9.43, head-.06), (9.72, head-.06), (9.80, head+.37),
                              (9.35, head+.37)], -.012, .28)


def _court(w, i, base, floor):
    head = floor - .89
    if i == 0:
        display = (.285, w.length-.285, w.grade(.7)+.60, head)
        w.masonry('stone_warm', base, floor, [display], plinth=True)
        w.light(display, frame='shopfront_dark', glass='window_warm', rail=.73, depth=.16)
        w.box('shopfront_dark', .22, w.length-.22, -.02, .08, head+.01, floor-.24)
    elif i == 1:
        door = _door(w, 8.12, 9.50, head-.33)
        windows = [(.62, 2.65, 13.03, head), (4.07, 6.36, 13.43, head-.26)]
        w.masonry('stock', base, floor, windows+[door], plinth=True)
        _entrance(w, door, service=True)
        for span in windows:
            w.light(span, frame='shopfront_dark', split=True, glass='smoke', rail=.68)
    elif i in (2, 4):
        centres = [1.72] if i == 2 else [2.16, 5.58]
        windows = [(u-.71, u+.71, 13.45, head-.18) for u in centres]
        w.masonry('stock', base, floor, windows, plinth=True)
        for span in windows:
            w.light(span, frame='bronze', split=True, glass='smoke')
    else:
        w.masonry('stock', base, floor, [], plinth=True)


def _arch(w, span, rise):
    a, b, sill, head = span
    arc = _outline(*span, rise)[2:]
    for k, (p, q) in enumerate(zip(arc, arc[1:])):
        # Only expose the arrises not covered by the next stone.
        depth = .11 if k % 2 else .098
        mat = 'stone' if k % 2 else 'trim'
        path = [q, p, (p[0], p[1]+.175), (q[0], q[1]+.175)]
        w.face(mat, path, depth)
        for j, (start, end) in enumerate(zip(path, path[1:] + path[:1])):
            back = .098 if (j == 1 and k > 0) or (j == 3 and k < 7) else 0
            if depth > back:
                w.mesh.quad(mat, w.point(start[0], back, start[1]), w.point(end[0], back, end[1]),
                            w.point(end[0], depth, end[1]), w.point(start[0], depth, start[1]))
    c = (a+b)/2
    w.relief('render_cream', [(c-.109, head-.07), (c+.109, head-.07),
                               (c+.18, head+.28), (c-.18, head+.28)], .04, .17)
    for x in (a-.085, b+.085):
        w.box('stone', x-.077, x+.077, -.013, .097, sill, head-rise+.005)
        w.box('trim', x-.115, x+.115, -.01, .145, head-rise-.15, head-rise+.03)
    # Individual shallow iron guards sit on the projecting first-floor cills.
    for z in (sill+.13, sill+.75):
        w.box('iron', a-.07, b+.07, .279, .333, z, z+.045)
    for k in range(9):
        x = a + (b-a)*k/8
        w.box('iron', x-.014, x+.014, .291, .319, sill, sill+.77)


def _upper(w, i, levels, centres):
    front = i == 6
    for row, (z, ceiling) in enumerate(zip(levels, levels[1:])):
        if w.edge['is_party_wall']:
            # No lights or projecting courses towards Twinings or the rear lot.
            w.face('stock', _outline(0, w.length, z, ceiling-.15))
            w.face('brick' if row < 3 else 'stone_dark', _outline(0, w.length, ceiling-.15, ceiling))
            continue
        width = (1.99, 1.84, 1.75, 1.66)[row] if front else (.78 if i == 0 else 1.34)
        sill = z + (.59 if row == 0 else .71)
        head = ceiling - (.44, .57, .56, .86)[row]
        rise = .36 if front and row == 0 else 0
        spans = [(u-width/2, u+width/2, sill, head) for u in centres]
        mat = 'stone_warm' if i == 0 or (front and row in (0, 3)) else 'stock'
        w.masonry(mat, z, ceiling, spans, rise)
        for k, span in enumerate(spans):
            a, b, _, _ = span
            w.light(span, glass=('pane', 'smoke', 'glass')[(k+2*row+i) % 3],
                    upper='glass' if front else 'smoke', depth=.25 if front else .19,
                    rise=rise, rail=.69 if front and row < 3 else .51, split=front)
            proj = .39 if rise else (.21 if front else .102)
            w.box('stone', a-.10, b+.10, -.04, proj, sill-.135, sill+.012)
            if rise:
                _arch(w, span, rise)
            elif front:
                w.panel('stone_warm', a-.14, b+.14, .117, head, head+.19)
                if row == 1:
                    w.box('trim', a-.20, b+.20, -.03, .21, head+.17, head+.26)
                for x in (a-.062, b+.062):
                    w.box('stone', x-.061, x+.061, -.01, .079, sill, head+.045)
            else:
                w.panel('brick' if i != 0 else 'trim', a-.063, b+.063, .043, head, head+.145)
    if front:
        for x in [.295, *[(l+r)/2 for l, r in zip(centres, centres[1:])], w.length-.295]:
            w.box('stone_warm', x-.181, x+.181, -.01, .102, levels[1], levels[3]-.14)
            for z in (levels[1]+.09, levels[3]-.31):
                w.box('trim', x-.235, x+.235, -.022, .155, z, z+.172)
            w.box('stone', x-.16, x+.16, -.017, .185, levels[-1]-.76, levels[-1]-.37)
            w.box('trim', x-.204, x+.204, -.019, .254, levels[-1]-.61, levels[-1]-.435)


def _slope(w, i, start, end, inset, eave, deck, centres):
    """A ruled roof strip with actual dormer holes, not a slope behind the lights."""
    ltop, rtop = w.along(start), w.along(end)
    if not centres:
        w.mesh.quad('lead' if i in (4, 5) else 'slate_dark', w.point(0, 0, eave),
                    w.point(w.length, 0, eave), (*end, deck), (*start, deck))
        return

    def section(z):
        t = (z - eave) / (deck - eave)
        return ltop*t, w.length + (rtop-w.length)*t, -inset*t

    low, high = eave+.43, deck-.53
    l0, r0, d0 = section(low)
    l1, r1, d1 = section(high)
    p = w.point
    w.mesh.quad('slate_dark', p(0, 0, eave), p(w.length, 0, eave), p(r0, d0, low), p(l0, d0, low))
    w.mesh.quad('slate_dark', p(l1, d1, high), p(r1, d1, high), (*end, deck), (*start, deck))
    hw = .79 if i == 6 else .665
    for x in centres:
        a, b = x-hw, x+hw
        w.mesh.quad('slate_dark', p(l0, d0, low), p(a, d0, low), p(a, d1, high), p(l1, d1, high))
        l0 = l1 = b
        front = -.032
        rim = _outline(a, b, low, high)
        cut = [p(u, d0 if z == low else d1, z) for u, z in rim]
        face = [p(u, front, z) for u, z in rim]
        for j in range(4):
            w.mesh.quad('lead', cut[j-1], cut[j], face[j], face[j-1])
        aperture = (a+.115, b-.115, low+.13, high-.11)
        w.join('zinc', rim, front, _outline(*aperture), front)
        w.light(aperture, plane=front, reveal='lead', depth=.154, split=i == 6, width=.061)
        w.box('lead', a-.06, b+.06, d1-.082, .084, high-.022, high+.117)
        w.box('zinc', a-.095, b+.095, d1-.096, .117, high+.096, high+.16)
        w.box('zinc', a-.023, b+.023, -.107, .058, low+.052, low+.14)
    w.mesh.quad('slate_dark', p(l0, d0, low), p(r0, d0, low), p(r1, d1, high), p(l1, d1, high))


def _roof_features(w, deck, shoulder, peak):
    """Local u runs west along Strand; negative d goes back into the site.

    The 1 m surface samples put a long lower ridge 4-5 m in from Strand and a
    much higher, nearly rectangular cluster 10-15 m back at the eastern end.
    Interpret these as a lantern and the roof access/plant enclosure.
    """
    a, b, near, far = 2.17, 8.31, -3.63, -5.62
    mid = (near+far)/2
    ridge = shoulder+.87
    p = w.point
    w.box('lead', a-.085, b+.085, far-.086, near+.086, deck-.035, deck+.205)
    w.box('slate_dark', a, b, far, near, deck+.18, shoulder)
    for x in (a, b):
        end = [p(x, near, shoulder), p(x, far, shoulder), p(x, mid, ridge)]
        w.mesh.face('zinc', end if x == b else end[::-1])
    # Glazed panels stop at the rebates of the raised lead glazing bars.
    ribs = [a + (b-a)*j/6 for j in range(7)]
    for d0, z0, d1, z1 in [(near, shoulder, mid, ridge), (mid, ridge, far, shoulder)]:
        for j, (left, right) in enumerate(zip(ribs, ribs[1:])):
            x0, x1 = left+.036, right-.036
            shade = 'skylight' if j % 3 else 'glass_clear'
            w.mesh.quad(shade, p(x0, d0, z0), p(x1, d0, z0), p(x1, d1, z1), p(x0, d1, z1))
        for x in ribs:
            l, r = max(a, x-.036), min(b, x+.036)
            section = [(l, 0), (l, .04), (r, .04), (r, 0)]
            for (u, h), (v, k) in zip(section, section[1:]):
                w.mesh.quad('lead', p(u, d0, z0+h), p(v, d0, z0+k), p(v, d1, z1+k), p(u, d1, z1+h))
    for x in ribs:
        w.relief('lead', _outline(x-.035, x+.035, deck+.19, shoulder+.011), near-.009, near+.05)
    w.box('zinc', a-.045, b+.045, mid-.06, mid+.06, ridge-.04, ridge+.076)
    for side in (near, far):
        w.box('lead', a-.042, b+.042, side-.045, side+.045, shoulder-.047, shoulder+.05)

    # Set the core and its flashings wholly on the deck, clear of the east hip.
    w.box('lead', 1.18, 5.58, -14.10, -10.26, deck-.03, deck+.23)
    w.box('stock', 1.29, 5.47, -14.00, -10.37, deck+.20, peak-.40)
    w.box('stone_dark', 1.20, 5.56, -14.08, -10.29, peak-.45, peak-.29)
    w.box('felt', 1.26, 5.50, -14.02, -10.34, peak-.32, peak-.245)
    w.box('lead', 1.48, 3.55, -13.85, -11.68, peak-.27, peak-.062)
    w.box('zinc', 1.43, 3.60, -13.90, -11.63, peak-.075, peak)
    w.box('iron', 3.88, 5.03, -10.40, -10.23, deck+.18, deck+2.38)
    w.box('lead', 3.96, 4.95, -10.24, -10.20, deck+.24, deck+2.30)
    w.box('steel', 4.09, 4.25, -10.21, -10.11, deck+1.19, deck+1.236)
    for d, sign in ((-10.37, 1), (-14.00, -1)):
        back, front = sorted((d-sign*.015, d+sign*.062))
        w.box('iron', 1.68, 3.37, back, front, deck+.89, peak-.81)
        for j in range(7):
            z = deck+1.00 + .22*j
            w.box('lead', 1.73, 3.32, back-.058, front+.058, z, z+.072)
    w.box('lead', 5.96, 7.12, -12.37, -11.21, deck-.04, deck+.30)
    w.box('zinc', 6.03, 7.05, -12.30, -11.28, deck+.28, shoulder+.58)
    w.box('iron', 6.09, 6.99, -12.24, -11.34, shoulder+.56, shoulder+.78)
    w.box('lead', 5.95, 7.13, -12.38, -11.20, shoulder+.76, shoulder+.87)


def build_refined(spec):
    mesh = ArchMesh(spec['label'])
    lot = spec['polygons'][0]
    walls = [_Wall(mesh, edge) for edge in lot['edges']]
    base = spec['z_ground_min'] - 1.5
    deck = spec['lidar_p50']
    levels = [deck - offset for offset in (17.10, 13.32, 9.78, 6.32, 2.94)]
    floor, eave = levels[0], levels[-1]
    mesh.face('concrete', [(x, y, base) for x, y in reversed(lot['exterior'][:-1])])
    bays = [[walls[0].length/2], [1.63, 5.24, 8.85], [1.72], [], [2.16, 5.58], [],
            [walls[6].length/2 + (i-1.5)*2.61 for i in range(4)]]
    for i, w in enumerate(walls):
        if i == 6:
            _shop(w, base, floor)
        else:
            _court(w, i, base, floor)
        _upper(w, i, levels, bays[i])

    _belt(walls, floor-.215, [('stone', 0, 0), ('trim', 0, .18), ('stone', .092, .29),
          ('stone', .19, .29), ('lead', .19, .34), ('lead', .24, .34), ('lead', .26, 0)])
    for z in levels[1:-1]:
        _belt(walls, z-.11, [('trim', 0, 0), ('trim', 0, .13), ('stone', .08, .182),
              ('stone', .145, .182), ('stone', .16, 0)])
    _belt(walls, eave-.46, [('trim', 0, 0), ('trim', 0, .16), ('stone', .10, .22),
          ('stone', .17, .22), ('stone', .17, .36), ('stone', .315, .36),
          ('trim', .36, .425), ('trim', .422, .425), ('lead', .46, 0)])

    # One shared vertex at every hip; no nearest-point pairing or corner gaps.
    insets = [.97, 1.0, 1.0, 1.17, .34, .34, .94]
    ring = [_mitre(walls[i-1], w, -insets[i-1], -insets[i]) for i, w in enumerate(walls)]
    for i, w in enumerate(walls):
        _slope(w, i, ring[i], ring[(i+1) % len(ring)], insets[i], eave, deck,
               bays[i] if i in (1, 2, 6) else [])
    mesh.cap_polygon('felt', Polygon(ring), deck)
    _roof_features(walls[6], deck, spec['lidar_p75'], spec['lidar_p95'])
    return [spec['label'], mesh.v, mesh.f, mesh.material, mesh.palette]
