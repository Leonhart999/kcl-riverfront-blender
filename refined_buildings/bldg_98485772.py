"""Temple range between Essex Street and the courts, OSM 98485772.

The outline is the survey lot, not a rectangle around the surrounding chambers.
The 1 m EA surface resolves two very different sides of the street, low covered
courts, three deep wells and a high L-shaped return behind the north corner.
Dimensions below are a sectional interpretation of that surface (project Z,
not heights over terrain). Bay counts, entrances, materials and dressings are
inferred, not an attribution of individual buildings or street numbers.
"""
from math import cos, hypot, pi, sin

import shapely as sh

from refined_buildings.common import ArchMesh


def _lerp(a, b, t):
    return a + (b - a) * t


def _at_x(a, b, x):
    return x, _lerp(a[1], b[1], (x - a[0]) / (b[0] - a[0]))


def _at_y(a, b, y):
    return _lerp(a[0], b[0], (y - a[1]) / (b[1] - a[1])), y


# Intermediate project terrain samples. In particular the last six metres of
# Garden Court climb much more sharply than a line between the two end grades.
_GRADE = {
    0: (8.424, 8.395, 8.366, 8.339, 8.317, 8.298, 8.276, 8.233, 8.150, 8.026,
        7.887, 7.770, 7.696, 7.664, 7.654, 7.651, 7.645, 7.638, 7.640),
    4: (7.456, 7.400, 7.322, 7.220, 7.090, 6.916, 6.669),
    5: (6.455, 6.571, 6.670),
    7: (3.940, 3.872, 3.781, 3.674, 3.560, 3.452, 3.360, 3.291, 3.248),
    8: (3.257, 3.287, 3.323, 3.378),
    9: (3.327, 3.258, 3.249, 3.303),
    10: (3.435, 3.476, 3.541, 3.623, 3.710, 3.791, 3.857, 3.900, 3.918, 3.918,
         3.904, 3.893, 3.893, 3.914, 3.969, 4.100, 4.367, 4.816, 5.443),
    12: (6.612, 7.128, 7.464, 7.637, 7.706, 7.727, 7.737, 7.751, 7.776, 7.813,
         7.865, 7.937, 8.028, 8.135, 8.252, 8.374, 8.501, 8.633, 8.765),
    14: (9.123, 9.237, 9.298, 9.317, 9.311, 9.287, 9.251),
    15: (9.179, 9.124, 9.052, 8.972, 8.890, 8.811, 8.740, 8.677, 8.621, 8.566, 8.511),
}


class Wall:
    """An oriented run; positive depth looks out of a counterclockwise room."""

    def __init__(self, mesh, a, b):
        self.mesh = mesh
        self.x, self.y = a
        self.length = hypot(b[0] - a[0], b[1] - a[1])
        self.dx = (b[0] - a[0]) / self.length
        self.dy = (b[1] - a[1]) / self.length

    def p(self, u, d, z):
        return self.x + u*self.dx + d*self.dy, self.y + u*self.dy - d*self.dx, z

    def polygon(self, mat, points, d):
        self.mesh.face(mat, [self.p(x, d, z) for x, z in points])

    def panel(self, mat, a, b, z, t, d=0):
        if b > a + .001 and t > z + .001:
            self.mesh.quad(mat, self.p(a, d, z), self.p(b, d, z),
                           self.p(b, d, t), self.p(a, d, t))

    def ring(self, mat, outer, inner, d, f):
        for i in range(len(outer)):
            a, b = outer[i-1], outer[i]
            r, s = inner[i-1], inner[i]
            self.mesh.quad(mat, self.p(a[0], d, a[1]), self.p(b[0], d, b[1]),
                           self.p(s[0], f, s[1]), self.p(r[0], f, r[1]))

    def mould(self, mat, points, d, f):
        # No buried back faces on attached masonry or timber trim.
        self.ring(mat, points, points, d, f)
        self.polygon(mat, points, f)

    def strip(self, mat, a, b, z, t, d, f):
        self.mould(mat, _rect(a, b, z, t), d, f)

    def box(self, mat, a, b, z, t, d, f):
        self.mesh.box_local(mat, self.x, self.y, self.dx, self.dy,
                            self.dy, -self.dx, a, b, d, f, z, t)


def _rect(a, b, z, t):
    return [(a, z), (b, z), (b, t), (a, t)]


def _sash(w, a, b, z, t, seed, style, d=0):
    """Stepped sash in an actual void. The head and sill stop at the reveal."""
    mid, rail = (a+b)*.5, (z+t)*.5
    opening = _rect(a, b, z, t)
    frame = _rect(a+.092, b-.092, z+.086, t-.086)
    lining = 'stone_dark' if style in ('court', 'stone') else 'umber'
    w.ring(lining, opening, opening, d, d-.127)
    w.ring('ivory', opening, frame, d-.127, d-.225)
    # Cut both glass planes to their intersections with the splayed stiles.
    # The upper sash runs in front of the lower one.
    glass = ('pane', 'smoke', 'pane', 'glass', 'pane', 'smoke', 'azure')[seed % 7]
    if seed % 43 == 9:
        glass = 'window_warm'
    upper = .060/.098
    for bottom, top, depth, layer in ((z+.086, rail-.034, d-.225, 1),
                                      (rail+.034, t-.086*upper, d-.187, upper)):
        x0, x1 = a+.092*layer, b-.092*layer
        w.panel(glass, x0, x1, bottom, top, depth)
        for fraction in ((1/3, 2/3) if style in ('street', 'stone') else (.5,)):
            x = _lerp(x0, x1, fraction)
            w.panel('ivory', x-.014, x+.014, bottom, top, depth+.014)
        if top-bottom > .68:
            y = (top+bottom)*.5
            w.panel('ivory', x0, x1, y-.014, y+.014, depth+.022)
    w.panel('ivory', x0, x1, rail-.034, rail+.034, d-.117)
    for y, back, left, right in ((rail-.034, d-.225, x1, x0), (rail+.034, d-.187, x0, x1)):
        w.mesh.quad('trim', w.p(left, d-.117, y), w.p(right, d-.117, y),
                    w.p(right, back, y), w.p(left, back, y))
    dormer = style == 'attic'
    w.strip('zinc' if dormer else 'stone_warm', a-.082, b+.082, z-.116, z, d, d+.134)
    if not dormer:
        height = .235 if style != 'back' else .16
        mat = {'court': 'stone_warm', 'stone': 'trim', 'street': 'brick_red',
               'back': 'brick'}.get(style, 'stone_dark')
        w.mould(mat, [(a-.025, t), (b+.025, t), (b+.16, t+height), (a-.16, t+height)], d, d+.041)
        if style in ('court', 'stone') or (style == 'street' and seed % 3 == 0):
            w.mould('stone', [(mid-.076, t-.026), (mid+.076, t-.026),
                             (mid+.128, t+height+.052), (mid-.128, t+height+.052)], d+.018, d+.093)


def _fanlight(w, x, z, r):
    """Radial leaded transom with a continuous arched stone archivolt."""
    for i in range(10):
        a, b = pi*i/10, pi*(i+1)/10
        p = (x+r*cos(a), z+r*sin(a))
        q = (x+r*cos(b), z+r*sin(b))
        inner = [(x, z), p, q]
        w.polygon('glass', inner, -.298)
        w.polygon('stone_warm', [p, (x+(r+.107)*cos(a), z+(r+.107)*sin(a)),
                                 (x+(r+.107)*cos(b), z+(r+.107)*sin(b)), q], -.247)
        if i and i % 2 == 0:
            w.polygon('gold', [(x, z), (x+r*cos(a-.026), z+r*sin(a-.026)),
                               (x+r*cos(a+.026), z+r*sin(a+.026))], -.267)


def _entrance(w, x, half, z, t, formal):
    a, b = x-half, x+half
    oak, trim = 'timber_dark', 'stone_warm'
    opening = _rect(a, b, z, t)
    w.ring('stone_dark', opening, opening, 0, -.34)
    w.panel('shopfront_dark', a, b, z, t, -.34)
    fan = formal and t-z > 2.69
    lintel = t-(half+.036 if fan else .38)
    w.strip(oak, a+.069, b-.069, z+.025, lintel, -.34, -.285)
    w.strip('bronze', a+.106, b-.106, z+.075, z+.193, -.285, -.252)
    for side in (-1, 1):
        u = x+side*(half-.078)*.5
        wide = (half-.257)*.5
        cuts = [.29, .85, 1.44, lintel-z-.09] if fan else [.26, .9, lintel-z-.105]
        for lo, hi in zip(cuts, cuts[1:]):
            pl = _rect(u-wide, u+wide, z+lo, z+hi-.08)
            inner = _rect(u-wide+.046, u+wide-.046, z+lo+.05, z+hi-.13)
            w.ring('bronze', pl, inner, -.285, -.249)
            w.polygon(oak, inner, -.249)
        c = x+side*(half+.118)
        w.strip(trim, c-.118, c+.118, z-.06, t+.06, .002, .142)
        w.strip('stone', c-.157, c+.157, z-.11, z+.235, .06, .20)
        w.strip('stone', c-.173, c+.173, t-.115, t+.04, .06, .215)
    w.strip('gold', x-.178, x+.178, z+.86, z+.93, -.281, -.215)
    w.strip('gold', x+.061, x+.113, z+1.055, z+1.22, -.275, -.194)
    if fan:
        _fanlight(w, x, lintel, half-.117)
    else:
        w.panel('glass', a+.063, b-.063, lintel, t-.054, -.295)
        w.panel('ivory', x-.029, x+.029, lintel, t-.054, -.248)
    w.strip('stone', a, b, lintel-.05, lintel+.035, -.304, -.222)
    w.strip(trim, a-.304, b+.304, t+.04, t+.18, 0, .256)
    w.strip('stone', a-.37, b+.37, t+.18, t+.26, 0, .358)
    if fan:
        w.mould('stone', [(a-.31, t+.26), (b+.31, t+.26), (x, t+.623)], 0, .236)
        w.polygon('sand', [(a-.053, t+.308), (b+.053, t+.308), (x, t+.536)], .244)
    # Tread continues into the reveal, rather than floating over the paving.
    w.box('stone_dark', a-.293, b+.293, z-.51, z-.002, -.344, .445)


def _rail(w, a, b, z, d, height=.86):
    if b-a < .48:
        return
    w.box('iron', a, b, z+height-.055, z+height, d-.034, d+.034)
    w.box('iron', a, b, z+.088, z+.13, d-.025, d+.025)
    count = max(2, round((b-a)/.172))
    for i in range(count+1):
        u = _lerp(a+.024, b-.024, i/count)
        r = .027 if i in (0, count) or i % 8 == 0 else .014
        w.box('iron', u-r, u+r, z if r > .02 else z+.10, z+height-.024, d-r, d+r)


def _downpipe(w, u, z, top):
    x, y, _ = w.p(u, .128, z)
    w.mesh.cylinder('iron', x, y, z, .063, .063, top-z-.74, 7)
    w.mesh.cylinder('iron', x, y, top-.76, .077, .184, .24, 7)
    w.strip('iron', u-.16, u+.16, top-.56, top-.456, 0, .283)
    for y in (z+.45, top-1.23, (z+top)*.5):
        w.strip('iron', u-.085, u+.085, y, y+.065, 0, .20)


def _facade(w, low, levels, brick, grade, count, door, style, pipe=False):
    """Pier/spandrel infill only; no backing plane crossing a sash or door."""
    L, eave = w.length, levels[-1]
    if not count:
        w.panel(brick, 0, L, low, eave)
        return
    terrace = len(levels) == 2
    public = style != 'back'
    bay = L / count
    for j in range(count):
        left, right = j*bay, (j+1)*bay
        x = (left+right)*.5
        ground = grade(x)
        entry = j == door
        plinth = min(ground+(.16 if entry else .42), eave-.35)
        w.panel('stone_dark', left, right, low, plinth)
        if not entry:
            pl0 = left + (.09 if j == 0 else .018)
            pl1 = right - (.09 if j == count - 1 else .018)
            w.strip('trim', pl0, pl1, plinth-.12, plinth, 0, .076)
        last = plinth
        for k, (floor, ceil) in enumerate(zip(levels, levels[1:])):
            if ceil <= plinth+.95:
                continue
            is_door = entry and not k
            stone_base = not k and style in ('court', 'stone')
            mat = ('sand' if style == 'stone' else 'stone_warm') if stone_base else brick
            if is_door:
                width = min(1.61 if not terrace else 1.36, bay-.90)
                z = ground+.16
                t = min(z+(2.36 if terrace else 2.99), ceil-(.67 if not terrace else .52))
            else:
                width = min(1.50 if style == 'court' else 1.38, bay*.565)
                width *= .91 if k == len(levels)-2 and not terrace else 1
                sill = .88 if k == 0 else (.61 if k == 1 else .77)
                z = max(floor+sill, plinth+.31)
                t = ceil-(.81 if ceil == eave else .60)
                if terrace:
                    z, t = ground+.84, min(ground+2.93, ceil-.74)
                if t-z < .82:
                    w.panel(mat, left, right, last, ceil)
                    last = ceil
                    continue
            a, b = x-width*.5, x+width*.5
            w.panel(mat, left, right, last, z)
            w.panel(mat, left, a, z, t)
            w.panel(mat, b, right, z, t)
            w.panel(mat, left, right, t, ceil)
            last = ceil
            if is_door:
                _entrance(w, x, width*.5, z, t, not terrace)
            else:
                seed = 47*j + 13*k + int(w.x*9+w.y*7)
                _sash(w, a, b, z, t, seed, style)
                if k == 1 and j == door and style in ('street', 'stone'):
                    w.box('stone', a-.17, b+.17, z-.22, z-.115, -.012, .354)
                    _rail(w, a-.11, b+.11, z-.115, .302, .68)
        w.panel(brick, left, right, last, eave)
    # Projecting cornice with separate bed, fascia and drip. Stop short of
    # party returns and inside corners; never extend a run across the next lot.
    inset = min(.31, L*.09)
    for lift, h, proj, colour in ((.412, .142, .127, 'stone_dark'),
                                  (.27, .16, .218, 'stone_warm'),
                                  (.11, .105, .294, 'stone')):
        w.strip(colour, inset, L-inset, eave-lift, eave-lift+h, 0, proj)
    if public and not terrace:
        for k, floor in enumerate(levels[1:-1]):
            if floor > low+.44 and (k == 0 or style == 'court' or floor == levels[-2]):
                w.strip('trim' if k else 'stone', inset, L-inset, floor-.035, floor+.098, 0, .111)
        if L > 6:
            # Staggered corner quoins and slender rubbed-brick edge strips.
            for u, side in ((.095, 1), (L-.095, -1)):
                start = max(low+.32, grade(u)+.6)
                w.strip('brick_dark' if style == 'street' else 'stone_dark',
                        u if side == 1 else u-.185, u+.185 if side == 1 else u,
                        start, eave-.415, 0, .057)
                for level in levels[1:-1]:
                    if level > start+.52:
                        a, b = sorted((u - side*.004, u+side*.385))
                        w.strip('stone_warm', a, b, level-.375, level-.112, .005, .084)
    if pipe and count >= 2:
        u = bay*(count-1) if door != count-2 else bay
        _downpipe(w, u, max(low+.06, grade(u)-.15), eave)


def _inset(points, widths):
    """Intersect consecutive offset lines. All roof slopes retain their hips."""
    n = len(points)
    if isinstance(widths, (float, int)):
        widths = [widths]*n
    normals = []
    for i, (x, y) in enumerate(points):
        b = points[(i+1) % n]
        dx, dy = b[0]-x, b[1]-y
        L = hypot(dx, dy)
        normals.append((-dy/L, dx/L))
    result = []
    for i, (x, y) in enumerate(points):
        a, b = normals[i-1]
        c, d = normals[i]
        det = a*d-b*c
        if abs(det) < 1.e-7:
            result.append((x+c*widths[i], y+d*widths[i]))
        else:
            result.append((x+(d*widths[i-1]-b*widths[i])/det,
                           y+(a*widths[i]-c*widths[i-1])/det))
    return result


def _band(mesh, mat, outer, inner, base, top, split=False):
    for i in range(len(outer)):
        a, b = (*outer[i-1], base), (*outer[i], base)
        c, d = (*inner[i], top), (*inner[i-1], top)
        if split:
            mesh.face(mat, (a, b, c))
            mesh.face(mat, (a, c, d))
        else:
            mesh.quad(mat, a, b, c, d)


def _crown(mesh, points, eave, heights, widths, mat, roof, kink=False):
    # A separate apron, stone-capped parapet, lead box gutter and pitched
    # covering per range. Bands share exact vertices even at re-entrant hips.
    curb = _inset(points, .035)
    lip = _inset(points, .294)
    gutter = _inset(points, .42)
    _band(mesh, 'lead', points, curb, eave, eave)
    _band(mesh, mat, curb, curb, eave, eave+.379)
    _band(mesh, 'stone_warm', curb, curb, eave+.379, eave+.493)
    _band(mesh, 'stone', curb, lip, eave+.493, eave+.493)
    _band(mesh, 'lead', lip, lip, eave+.493, eave)
    _band(mesh, 'lead', lip, gutter, eave, eave)
    top = _inset(points, widths)
    if kink:
        # The 1.735 m north return is shorter than the hipped end setback.
        # Carry its subtle change of direction only as far as the gutter,
        # then terminate the crease proportionately along the ridge.
        top[3] = tuple(_lerp(a, b, .174) for a, b in zip(top[2], top[4]))
    _band(mesh, roof, gutter, top, eave, heights, kink)
    mesh.cap_polygon('lead' if roof != 'zinc' else 'felt', sh.Polygon(top), heights)


def _dormer(w, x, eave, top, setback, gable=False):
    """Lead cheeks run back exactly to the pitch, not through to another roof."""
    rise = top-eave
    run = setback-.42
    d = -.52
    foot = eave+.10*rise/run
    head = eave+min(2.30, rise*.893)
    back = -.42-run*(head-eave)/rise
    z = max(eave+.697, eave+.327*rise/run+.077)
    half = .795 if gable else .697
    l, r = x-half, x+half
    lining = 'brick_red' if gable else 'lead'
    w.panel(lining, l, r, foot, z, d)
    w.panel(lining, l, l+.129, z, head, d)
    w.panel(lining, r-.129, r, z, head, d)
    w.panel(lining, l+.129, r-.129, head-.118, head, d)
    _sash(w, l+.129, r-.129, z, head-.118, int(x*17), 'attic', d)
    for u in (l, r):
        side = [w.p(u, d, foot), w.p(u, back, head), w.p(u, d, head)]
        w.mesh.face('lead', side if u == r else side[::-1])
    w.box('zinc', l-.084, r+.084, head, head+.094, back-.12, d+.136)
    if gable:
        t = head+.094
        peak = t+.653
        tab = [(l-.042, t), (r+.042, t), (x, peak)]
        w.mould('brick', tab, back, d+.06)
        for u, v in ((l-.12, x), (x, r+.12)):
            u0, v0 = (t, peak) if v == x else (peak, t)
            w.mould('stone', [(u, u0), (v, v0), (v, v0+.11), (u, u0+.11)], back-.019, d+.14)
        w.polygon('stone_warm', [(x-.1, t+.222), (x, t+.113),
                                 (x+.1, t+.222), (x, t+.337)], d+.075)


def _lantern(mesh, x, y, dx, dy, z, h):
    """Pitched rooflight with four glazed slopes, ridge and standing bars."""
    mesh.block('lead', x, y, z-.025, dx+.162, dy+.162, .235)
    a, b = dx*.5, dy*.5
    bottom = [(x-a, y-b), (x+a, y-b), (x+a, y+b), (x-a, y+b)]
    top = _inset(bottom, min(a, b)*.887)
    _band(mesh, 'skylight', bottom, top, z+.21, z+h)
    mesh.face('zinc', [(*p, z+h) for p in top])
    for i in range(4):
        p, q = bottom[i-1], bottom[i]
        a, b = top[i-1], top[i]
        steps = max(1, round(hypot(p[0]-q[0], p[1]-q[1])/.727))
        for j in range(1, steps):
            u = j/steps
            v = u+.031/steps
            mesh.quad('lead', *[(_lerp(r[0], s[0], t), _lerp(r[1], s[1], t), k+.012)
                                for r, s, t, k in ((p, q, u, z+.21), (p, q, v, z+.21),
                                                   (a, b, v, z+h), (a, b, u, z+h))])


def _stack(mesh, x, y, bottom, top, angle, brick):
    cap = top-.649
    mesh.block('lead', x, y, bottom-.16, 1.90, .89, .4, angle)
    mesh.block(brick, x, y, bottom-.055, 1.68, .722, cap-bottom+.055, angle)
    mesh.block('brick_dark', x, y, cap-.274, 1.86, .814, .093, angle)
    mesh.block('stone_dark', x, y, cap, 1.947, .947, .16, angle)
    for off in (-.54, 0, .54):
        a, b = x+off*cos(angle), y+off*sin(angle)
        mesh.cylinder('terracotta_glazed', a, b, cap+.16, .169, .127, .489, 8, top_m='iron')
        mesh.cylinder('brick', a, b, cap+.536, .14, .153, .073, 8)


def _upper_return(mesh, datum):
    """Set-back L rising behind the north mansard in the high DSM cluster."""
    pts = [(10.05, 78.47), (24.45, 78.47), (24.45, 81.28),
           (16.04, 81.28), (16.04, 87.48), (10.05, 87.48)]
    for a, b in zip(pts, pts[1:]+pts[:1]):
        w = Wall(mesh, a, b)
        n = round(w.length/1.85)
        for j in range(n):
            left, right = w.length*j/n, w.length*(j+1)/n
            z, t = datum+.68, datum+2.41
            w.panel('lead', left, right, datum, z)
            w.panel('lead', left, left+.225, z, t)
            w.panel('lead', right-.225, right, z, t)
            w.panel('zinc', left, right, t, datum+2.68)
            _sash(w, left+.225, right-.225, z, t, j, 'attic')
        w.strip('zinc', .14, w.length-.14, datum+2.526, datum+2.646, 0, .123)
    top = _inset(pts, .583)
    _band(mesh, 'slate_dark', pts, top, datum+2.68, datum+3.39)
    mesh.cap_polygon('lead', sh.Polygon(top), datum+3.39)
    for x in (11.64, 13.28, 14.92):
        mesh.block('zinc', x, 83, datum+3.384, .043, 7.72, .056)


def build_refined(spec):
    mesh = ArchMesh(spec['label'])
    lot = spec['polygons'][0]
    xy = lot['exterior'][:-1]
    # Work in the principal chamber axes but keep every measured kink. Shared
    # split vertices are constructed once, including all three sides of #56.
    ox, oy = xy[7]
    c, s = cos(.084), sin(.084)
    p = [((x-ox)*c+(y-oy)*s, (y-oy)*c-(x-ox)*s) for x, y in xy]
    base = spec['z_ground_min']-1.5
    m = _at_x(p[7], p[8], 10.8)
    a, b, d = (10.8, 4.10), (p[5][0], 4.10), (15.84, 4.10)
    k, e = (15.84, p[9][1]), _at_x(p[3], p[4], 15.84)
    garden = _at_y(p[10], p[11], p[3][1])
    u = _at_x(p[1], p[2], 16.9)
    i = _at_x(p[1], p[2], 20.4)
    v, j = (17.65, 63.36), (20.4, 63.36)
    west = _at_y(p[0], p[1], v[1])
    east = _at_y(p[12], p[13], v[1])
    corner = _at_y(p[0], p[1], 77.2)
    q, r = (19.30, 77.2), (25.78, 77.2)
    h, l, y = (25.78, 82.35), (22.55, 82.35), (17.25, 82.35)
    x, n = (17.25, 96.5), (22.55, 96.5)
    north = _at_x(p[15], p[0], 22.55)
    court = (22.55, p[13][1])

    # Counterclockwise patches, including the low roofs within the lot. The
    # paired half edges below suppress buried walls at each change of height.
    plan = {
        'gate': [p[7], m, a, b, p[5], p[6]],
        'south': [b, a, d, k, e, p[4], p[5]],
        'steps': [m, p[8], p[9], k, d, a],
        'well_s': [k, p[9], p[3], e],
        'garden_s': [p[9], p[10], garden, p[3]],
        'garden_n': [p[3], garden, p[11], p[12], p[2]],
        'stock': [p[1], u, v, west],
        'red': [west, v, q, corner],
        'corner': [corner, q, r, h, l, y, x, n, north, p[0]],
        'new': [court, p[13], p[14], p[15], north, n],
        'well_m': [u, i, j, v],
        'lower': [i, p[2], p[12], east, j],
        'upper': [v, j, east, p[13], court, l, h, r, q],
        'well_n': [y, l, court, n, x],
    }
    # Street floors through eaves. Terrace undersides are retained where the
    # ground drops: a single-storey frontage, not five storeys at Fountain Ct.
    levels = {
        'gate': (3.86, 7.49, 11.26, 14.87, 18.22, 21.79),
        'south': (7.15, 11.18, 14.99, 18.61, 22.34),
        'garden_s': (3.63, 7.32, 10.81, 14.18, 17.4, 20.40),
        'garden_n': (3.97, 7.73, 11.15, 14.5, 17.68, 20.75),
        'stock': (7.70, 11.38, 14.68, 17.84, 20.89),
        'red': (7.98, 11.76, 15.07, 18.26, 21.22),
        'corner': (8.39, 12.33, 15.86, 19.21, 22.37),
        'new': (9.13, 13.04, 16.70, 20.22, 23.65),
        'steps': (3.34, 6.51), 'well_s': (6.4, 9.18), 'well_m': (5.95, 7.45),
        'lower': (6.96, 11.79), 'upper': (7.96, 12.08), 'well_n': (8.5, 9.02),
    }
    brick = {'gate': 'stock', 'south': 'brick', 'steps': 'umber',
             'garden_s': 'brick_red', 'garden_n': 'brick', 'stock': 'stock',
             'red': 'brick', 'corner': 'brick', 'new': 'brick_dark',
             'upper': 'stock', 'lower': 'stock'}
    # Edge -> (number of bays, entrance bay, dressings, downpipe).
    fronts = {
        ('corner', 0): (9, 6, 'street', True), ('corner', 15): (7, 3, 'stone', True),
        ('red', 0): (5, 2, 'street', True), ('stock', 0): (5, 1, 'street', True),
        ('south', 4): (5, 2, 'stone', True), ('gate', 5): (1, None, 'stone', False),
        ('gate', 7): (4, 1, 'stone', True), ('steps', 7): (4, 2, 'back', False),
        ('steps', 8): (3, None, 'back', False), ('garden_s', 9): (3, None, 'court', False),
        ('garden_s', 10): (5, 2, 'court', True), ('garden_n', 10): (9, 4, 'court', True),
        ('lower', 12): (5, 3, 'stone', False), ('upper', 12): (8, 2, 'stone', False),
        ('new', 13): (2, None, 'street', False), ('new', 14): (5, 2, 'street', True),
        ('new', 15): (5, None, 'street', True),
    }
    boundaries = {(a0, a1): key for key, outline in plan.items()
                  for a0, a1 in zip(outline, outline[1:]+outline[:1])}
    outside = {}
    for (start, end), key in boundaries.items():
        w = Wall(mesh, start, end)
        wall = brick.get(key, 'umber')
        ledges = levels[key]
        top = ledges[-1]
        other = boundaries.get((end, start))
        if other:
            low = levels[other][-1]
            if top <= low:
                continue
            bays = max(1, round(w.length/2.95)) if w.length > 2.04 and top-low > 3.12 else 0
            _facade(w, low, ledges, wall, lambda _: low+.11, bays, None, 'back')
            continue
        # Match both endpoints to a measured edge, not to its bounding box.
        for idx, edge in enumerate(lot['edges']):
            va, vb = p[idx], p[(idx+1) % len(p)]
            size = hypot(vb[0]-va[0], vb[1]-va[1])
            offset = hypot(start[0]-va[0], start[1]-va[1])
            if abs(offset+w.length+hypot(end[0]-vb[0], end[1]-vb[1])-size) < 1.e-7:
                break
        else:
            raise ValueError('Unmatched boundary between chamber ranges')
        if edge['is_party_wall']:
            # Flush roof edge with a very shallow inward rebate on the party
            # wall sheet so neighbouring wall planes are never coincident.
            rect = _rect(0, w.length, base, top)
            inset = _rect(.047, w.length-.047, base+.055, top-.061)
            w.ring(wall, rect, inset, 0, -.018)
            w.polygon(wall, inset, -.018)
            continue
        samples = (edge['z_ground_0'], *_GRADE.get(idx, ()), edge['z_ground_1'])

        def grade(dist):
            at = (offset+dist)/size*(len(samples)-1)
            pos = min(len(samples)-2, int(at))
            return _lerp(samples[pos], samples[pos+1], at-pos)

        schedule = fronts.get((key, idx), (0, None, 'back', False))
        _facade(w, base, ledges, wall, grade, *schedule)
        outside[key, idx] = w

    # Closely spaced breaks on the west correspond to distinct roof datums;
    # at Garden Court paired long ridges follow the narrow strip beside #56.
    median = spec['lidar_p50']
    upper = spec['lidar_p75']
    high = spec['lidar_p95']
    roofs = {
        'gate': (plan['gate'], 21.99, .87, 'zinc'),
        'south': ([b, d, e, p[4]], upper+.06, (1.29, 1.85, .83, 1.87), 'slate'),
        'garden_s': (plan['garden_s'], 23.65, (2.49, 4.12, 1.36, 3.88), 'slate_dark'),
        'garden_n': (plan['garden_n'], 23.81, (1.36, 4.12, 1.98, 1.98, 3.88), 'slate'),
        'stock': (plan['stock'], 23.58, (.91, 2.02, 1.14, 2.12), 'slate_dark'),
        'red': (plan['red'], median+.08, (.93, 1.86, .89, 1.72), 'slate'),
        'corner': ([corner, r, h, y, x, n, north, p[0]], 26.12,
                   (.96, .91, .81, .93, .78, .81, 2.41, 3.43), 'slate_dark'),
        'new': ([court, p[13], p[14], p[15], north], upper-.19,
                (1.58, 1.58, 1.52, 1.51, 1.55), 'slate'),
    }
    for key, (outline, datum, depths, roof) in roofs.items():
        _crown(mesh, outline, levels[key][-1], datum, depths, brick[key], roof, key == 'garden_n')
    for key, idx, count, run, bays in (
        ('south', 4, 5, 1.87, (1, 2, 3)), ('stock', 0, 5, 2.12, (1, 2, 3)),
        ('corner', 0, 9, 3.43, (1, 2, 3, 5, 6, 7, 8)),
        ('corner', 15, 7, 2.41, (0, 1, 2, 3, 4, 5)),
        ('garden_s', 10, 5, 4.12, (1, 2, 3)), ('garden_n', 10, 9, 4.12, (1, 3, 4, 5, 7)),
        ('garden_s', 9, 3, 2.49, (1,)),
    ):
        w = outside[key, idx]
        for bay in bays:
            _dormer(w, w.length*(bay+.5)/count, levels[key][-1], roofs[key][1], run,
                    key.startswith('garden') and bay == count//2)

    # Low exposed terraces and the bottoms of individual light wells. There is
    # deliberately no common cap underneath the pitched or re-entrant roofs.
    for key, mat in (('steps', 'york'), ('well_s', 'cobble'), ('well_m', 'paving'),
                     ('well_n', 'york'), ('lower', 'felt'), ('upper', 'gravel')):
        mesh.cap_polygon(mat, sh.Polygon(plan[key]), levels[key][-1])
    for key, a0, a1 in (('steps', m, p[8]), ('steps', p[8], p[9]),
                        ('well_s', k, p[9]), ('lower', p[12], east),
                        ('lower', j, i), ('upper', east, p[13]),
                        ('upper', court, l), ('upper', j, v)):
        w = Wall(mesh, a0, a1)
        z = levels[key][-1]
        w.box('stone_dark', .27, w.length-.27, z, z+.13, -.258, -.018)
        if key in ('steps', 'well_s') or (a0, a1) in ((j, i), (court, l), (j, v)):
            _rail(w, .29, w.length-.29, z+.13, -.137, .905)
        else:
            w.box('stone', .29, w.length-.29, z+.13, z+.45, -.225, -.052)
    for cx, cy, dx, dy, key, height in (
        (2.25, 5.53, 1.43, 3.37, 'gate', .59), (10.7, 18.68, 3.25, 4.42, 'south', 1.56),
        (9.47, 12.41, 2.59, 2.74, 'south', .75), (18.65, 16.9, 1.75, 4.17, 'well_s', .68),
        (18.68, 55.3, 1.41, 4.65, 'well_m', .71), (19.64, 90.53, 2.04, 4.59, 'well_n', .75),
        (24.75, 53.6, 3.90, 1.91, 'lower', .56), (24.75, 59.58, 3.90, 1.91, 'lower', .56),
        (23.33, 67.11, 3.58, 2.31, 'upper', .56), (23.33, 73.87, 3.58, 2.31, 'upper', .56),
        (10.46, 59.15, 2.32, 4.53, 'stock', 1.01), (11.81, 69.67, 2.46, 4.66, 'red', .73),
        (11.81, 94.6, 4.21, 2.31, 'corner', 1.46), (28.16, 95.3, 2.44, 4.59, 'new', .67),
    ):
        datum = roofs[key][1] if key in roofs else levels[key][-1]
        _lantern(mesh, cx, cy, dx, dy, datum, height)
    _upper_return(mesh, roofs['corner'][1])
    for key, cx, cy, tip, angle in (
        ('gate', 7.19, 2.04, 24.45, 0), ('south', 7.26, 22.07, 26.9, pi/2),
        ('south', 12.82, 6.79, 26.19, 0), ('garden_s', 26.54, 13.54, 26.26, pi/2),
        ('garden_s', 26.65, 19.56, 25.92, pi/2), ('garden_n', 26.52, 29.59, 26.32, pi/2),
        ('garden_n', 26.64, 38.18, 25.55, pi/2), ('garden_n', 26.62, 45.58, 26.13, pi/2),
        ('stock', 7.03, 55.38, 26.09, pi/2), ('stock', 13.01, 51.65, 25.48, 0),
        ('red', 8.11, 69.75, 24.58, pi/2), ('red', 14.42, 75.47, 24.72, 0),
        ('corner', 8.45, 83.29, high+.26, pi/2), ('corner', 14.91, 95.07, high+.64, pi/2),
        ('corner', 19.62, 98.61, high+.12, 0), ('new', 31.88, 90.43, 25.98, pi/2),
        ('new', 25.43, 98.69, 26.22, 0),
    ):
        _stack(mesh, cx, cy, roofs[key][1], tip, angle, brick[key])
    for key, cx, cy, span, count in (
        ('new', 29.02, 94.27, 12.17, 12), ('red', 11.25, 70.02, 11.21, 12),
        ('stock', 10.56, 56.58, 11.26, 10), ('south', 9.97, 14.19, 17.38, 9),
    ):
        datum = roofs[key][1]
        for idx in range(count):
            u0 = cx+(idx-(count-1)*.5)*.84
            mesh.block('zinc', u0, cy, datum-.013, .038, span, .052)
    mesh.v = [(ox+c*u-s*v, oy+s*u+c*v, z) for u, v, z in mesh.v]
    return [spec['label'], mesh.v, mesh.f, mesh.material, mesh.palette]
