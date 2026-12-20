"""Temple commercial infill, OSM 1374681344. No street number inferred.

Depth is measured from the only open end, not from the nearest street.
Of the 57 EA first returns, the middle strip at depths 1.6-9.55 m has
median Z 14.83. Two short parallel shoulders reach 15.56 and 16.16.
The back jumps to 22.63 at 10 m, then levels out at 23.53; the highest
back returns cluster against the west party wall. The shallow entrance
head, two lanterns, rear stack and all joinery are interpretations. The
isolated 29.46 return 0.20 m inside the front continues a neighbouring roof.
"""
from math import cos, hypot, sin, tau

from refined_buildings.common import ArchMesh


def _rim(mesh, material, outer, inner):
    """Join two corresponding, outward-wound outlines without a backing face."""
    for i in range(len(outer)):
        mesh.quad(material, outer[i-1], outer[i], inner[i], inner[i-1])


class _Wall:
    """A cross wall. Positive recess goes into the building on either elevation."""

    def __init__(self, mesh, y, inward=1):
        self.mesh, self.y, self.inward = mesh, y, inward

    def outline(self, rect, d=0):
        l, r, b, h = rect
        y = self.y + self.inward * d
        loop = [(l, y, b), (r, y, b), (r, y, h), (l, y, h)]
        return loop if self.inward == 1 else loop[::-1]

    def panel(self, material, rect, d=0):
        self.mesh.face(material, self.outline(rect, d))

    def raised(self, material, rect, projection):
        _rim(self.mesh, material, self.outline(rect), self.outline(rect, -projection))
        self.panel(material, rect, -projection)

    def box(self, material, rect, d0, d1):
        l, r, b, h = rect
        self.mesh.box_local(material, 0, self.y, 1, 0, 0, self.inward,
                            l, r, d0, d1, b, h)

    def lights(self, rect, d, cols, rows, frame, glass, stile=.06, bar=.036, rail=None):
        # The bevels meet along the glazing bars. Each rebate ends at its own pane.
        l, r, b, h = rect
        rail = bar if rail is None else rail
        dx, dz = (r-l)/cols, (h-b)/rows
        for i in range(cols):
            for j in range(rows):
                x, z = l+i*dx, b+j*dz
                cell = (x, x+dx, z, z+dz)
                pane = (x + (stile if i == 0 else bar/2),
                        x+dx - (stile if i == cols-1 else bar/2),
                        z + (stile if j == 0 else rail/2),
                        z+dz - (stile if j == rows-1 else rail/2))
                bead = self.outline(pane, d+.012)
                _rim(self.mesh, frame, self.outline(cell, d), bead)
                _rim(self.mesh, frame, bead, self.outline(pane, d+.046))
                self.box(glass, pane, d+.046, d+.066)

    def cornice(self, l, r, z, material):
        # Extrude a continuous stepped section, including soffits and end returns.
        section = [(0, 0), (.07, 0), (.07, .055), (.15, .14), (.21, .14),
                   (.21, .22), (.23, .22), (.23, .255), (0, .28)]
        for (p, a), (q, b) in zip(section, section[1:]):
            m = 'lead' if a >= .22 else material
            y0, y1 = self.y-p, self.y-q
            self.mesh.quad(m, (l, y0, z+a), (r, y0, z+a), (r, y1, z+b), (l, y1, z+b))
            if b > a:
                for x in (l, r):
                    end = [(x, self.y, z+a), (x, y0, z+a), (x, y1, z+b)]
                    if q:
                        end.append((x, self.y, z+b))
                    self.mesh.face(m, end if x == l else end[::-1])

    def row(self, bounds, bays, sill, head, clerestory=False):
        l, r, bottom, top = bounds
        self.panel('stock', (l, r, bottom, sill))
        self.panel('stock', (l, r, head, top))
        cursor = l
        for a, b in bays:
            self.panel('stock', (cursor, a, sill, head))
            cursor = b
            hole = (a, b, sill, head)
            _rim(self.mesh, 'stone_dark', self.outline(hole), self.outline(hole, .16))
            self.raised('stone_warm', (a-.07, b+.07, sill-.12, sill), .115)
            if clerestory:
                self.lights(hole, .16, 4, 2, 'bronze', 'glass_clear', bar=.055)
                self.raised('brick', (a-.08, b+.08, head, head+.18), .045)
                continue
            self.lights(hole, .16, 2, 2, 'ivory', 'pane', bar=.04, rail=.068)
            mid = (sill+head)/2
            self.box('ivory', (a+.016, b-.016, mid-.031, mid+.031), .122, .174)
            # Rubbed brick flat arch with splayed joints and a returned soffit.
            y = self.y-.035
            outline = [(a, y, head), (b, y, head), (b+.115, y, head+.205), (a-.115, y, head+.205)]
            _rim(self.mesh, 'brick', [(x, self.y, z) for x, _, z in outline], outline)
            for k in range(9):
                x = a + (b-a)*k/9
                u = a-.115 + (b-a+.23)*k/9
                self.mesh.quad('brick' if k % 2 else 'terracotta_glazed',
                               (x, y, head), (x+(b-a)/9, y, head),
                               (u+(b-a+.23)/9, y, head+.205), (u, y, head+.205))
        self.panel('stock', (cursor, r, sill, head))


def _entrance(wall, width, base, step, deck):
    """A recessed court entrance with a two-light display and a splayed lobby."""
    a, b, c, d = .34, 2.40, 2.63, width-.32
    sill, rail, head = step+.52, step+2.16, step+2.65
    wall.panel('granite_dark', (0, width, base, step))
    for l, r in ((0, a), (b, c), (d, width)):
        wall.panel('shopfront_dark', (l, r, step, head))
        wall.raised('stone_dark', (l+.036, r-.036, step, step+.32), .102)
        wall.raised('bronze', (l+.062, r-.062, step+.334, head-.174), .074)
        wall.raised('shopfront_dark', (l+.03, r-.03, head-.16, head), .13)
    wall.panel('timber_dark', (a, b, step, sill))
    for x in (a, (a+b)/2):
        wall.raised('shopfront_dark', (x+.055, x+(b-a)/2-.055, step+.07, sill-.115), .027)
    wall.raised('bronze', (a, b, sill-.075, sill), .107)
    display = (a, b, sill, head)
    _rim(wall.mesh, 'timber_dark', wall.outline(display), wall.outline(display, .115))
    wall.lights((a, b, sill, rail), .115, 2, 1, 'shopfront_dark', 'glass', bar=.065)
    wall.lights((a, b, rail, head), .115, 4, 1, 'bronze', 'glass_clear', stile=.045)

    wall.raised('stone_dark', (c, d, step-.24, step), .18)
    l, r = c+.055, d-.055
    entry = wall.outline((c, d, step, head))
    jamb = wall.outline((l, r, step, head), .405)
    for i, mat in enumerate(('york', 'timber_dark', 'shopfront_dark', 'timber_dark')):
        j = (i+1) % 4
        wall.mesh.quad(mat, entry[i], entry[j], jamb[j], jamb[i])
    wall.panel('timber_dark', (l, r, step, step+.71), .405)
    wall.box('bronze', (l+.05, r-.05, step+.04, step+.185), .381, .415)
    wall.box('gold', (l+.30, r-.30, step+.525, step+.585), .378, .42)
    wall.box('iron', (l+.32, r-.32, step+.545, step+.565), .37, .387)
    wall.lights((l, r, step+.71, rail), .405, 1, 1, 'timber_dark', 'window_warm', .095)
    wall.lights((l, r, rail, head), .405, 3, 1, 'bronze', 'glass_clear', .05)
    for z in (step+.93, step+1.29):
        wall.box('bronze', (l+.033, l+.071, z-.019, z+.019), .32, .424)
    wall.box('gold', (l+.035, l+.069, step+.885, step+1.335), .296, .332)

    wall.panel('shopfront_dark', (0, width, head, head+.625))
    wall.raised('bronze', (.10, width-.10, head+.05, head+.30), .072)
    wall.raised('gold', (.14, width-.14, head+.315, head+.33), .084)
    wall.cornice(.045, width-.045, head+.345, 'shopfront_dark')
    wall.row((0, width, head+.625, deck), [(.49, 1.65), (width-1.65, width-.49)],
             step+3.87, deck-.86)
    wall.cornice(.05, width-.05, deck-.30, 'stone_warm')


def _lantern(mesh, l, r, start, end, low, eave, ridge, frame):
    """Raised lights over actual cut-outs in the valley deck."""
    mid = (l+r)/2
    for y in (start, end):
        face = [(l, y, low(y)), (r, y, low(y)), (r, y, eave),
                (mid, y, ridge), (l, y, eave)]
        mesh.face('zinc', face if y == start else face[::-1])
    for x in (l, r):
        curb = [(x, start, low(start)), (x, end, low(end)), (x, end, eave), (x, start, eave)]
        mesh.face('lead', curb if x == r else curb[::-1])
    for a, b, za, zb in ((l, mid, eave, ridge), (mid, r, ridge, eave)):
        def pane(y0, y1, inset, drop):
            dz = (zb-za)*inset/(b-a)
            return [(a+inset, y0, za+dz-drop), (b-inset, y0, zb-dz-drop),
                    (b-inset, y1, zb-dz-drop), (a+inset, y1, za+dz-drop)]
        for k in range(5):
            y0 = start+(end-start)*k/5
            y1 = start+(end-start)*(k+1)/5
            light = pane(y0+.031, y1-.031, .04, .038)
            _rim(mesh, frame, pane(y0, y1, 0, 0), light)
            mesh.face('skylight', light)
    mesh.block('lead', mid, (start+end)/2, ridge-.065, .09, end-start+.04, .092)


def _stack(mesh, deck, top):
    x, y = 3.60, 11.86
    mesh.block('brick', x, y, deck-.035, .73, 1.42, top-deck-.745)
    mesh.block('lead', x, y, deck-.015, .84, 1.53, .206)
    mesh.block('brick_dark', x, y, top-1.02, .805, 1.495, .115)
    mesh.block('stone_dark', x, y, top-.80, .895, 1.59, .18)
    for cy in (y-.34, y+.34):
        previous = None
        for radius, dz in ((.19, -.64), (.165, -.51), (.128, -.115),
                           (.155, -.085), (.155, 0), (.108, 0), (.108, -.12)):
            ring = [(x+radius*cos(i*tau/10), cy+radius*sin(i*tau/10), top+dz)
                    for i in range(10)]
            if previous:
                _rim(mesh, 'terracotta' if dz != -.12 else 'brick_dark', previous, ring)
            previous = ring
        mesh.face('iron', previous)


def build_refined(spec):
    mesh = ArchMesh(spec['label'])
    lot = spec['polygons'][0]
    front = next(e for e in lot['edges'] if not e['is_party_wall'])
    ox, oy = front['p0']
    dx, dy = front['p1'][0]-ox, front['p1'][1]-oy
    width = hypot(dx, dy)
    dx, dy = dx/width, dy/width

    def local(pt):
        x, y = pt[0]-ox, pt[1]-oy
        return x*dx+y*dy, y*dx-x*dy

    # x goes across the opening; y goes into the site. Both flanks diverge,
    # and the back edge is not quite parallel to the head of the plot.
    back = tuple(local(lot['exterior'][i]) for i in (2, 1))
    left, right = back

    def span(y):
        return ((left[0]*y/left[1], y), (width+(right[0]-width)*y/right[1], y))

    base = spec['z_ground_min']-1.5
    fore, rear = spec['lidar_p50'], spec['lidar_p75']
    corners = (front['z_ground_0'], front['z_ground_1'])
    door_x = (2.63 + width-.32)/2
    step = corners[0] + (corners[1]-corners[0])*door_x/width + .16
    rear_grade = (lot['edges'][1]['z_ground_1'], lot['edges'][1]['z_ground_0'])

    def strip(start, end, za, zb, material, slots=()):
        # A matched pair of party walls and the exact roof between them. Keep
        # the grade-following plinth separate from the absolute roof datum.
        for i in (0, 1):
            a, b = start[i], end[i]
            grade = (rear_grade[i]-corners[i])/back[i][1]
            ga, gb = (corners[i]+.24+grade*p[1] for p in (a, b))
            for m, lo, hi, ta, tb in (('granite_dark', base, base, ga, gb),
                                      ('stock', ga, gb, za, zb)):
                wall = [(*a, lo), (*b, hi), (*b, tb), (*a, ta)]
                mesh.face(m, wall if i else wall[::-1])
        a, b = start[0], end[0]
        for x0, x1 in slots:
            mesh.quad(material, (*a, za), (x0, a[1], za), (x0, b[1], zb), (*b, zb))
            a, b = (x1, a[1]), (x1, b[1])
        mesh.quad(material, (*a, za), (*start[1], za), (*end[1], zb), (*b, zb))

    entry, shoulder, table = 1.55, 9.55, 10.66
    low = lambda y: 14.84-.015*(y-entry)
    mesh.quad('concrete', (0, 0, base), (*left, base), (*right, base), (width, 0, base))
    _entrance(_Wall(mesh, 0), width, base, step, fore)
    strip(span(0), span(entry), fore, fore, 'lead')
    for i in range(1, 6):
        mesh.block('zinc', width*i/6, entry/2, fore-.012, .041, entry-.06, .044)
    a, b = span(entry)
    _Wall(mesh, entry, -1).row((a[0], b[0], low(entry), fore), [(.40, width-.40)],
                               15.68, 17.77, clerestory=True)

    slots = ((.35, 1.42), (2.47, 3.77))
    y0, y1 = 3.08, 7.01
    strip(span(entry), span(y0), low(entry), low(y0), 'lead')
    strip(span(y0), span(y1), low(y0), low(y1), 'lead', slots)
    strip(span(y1), span(shoulder), low(y1), low(shoulder), 'lead')
    _lantern(mesh, *slots[0], y0, y1, low, 15.10, 15.56, 'lead')
    _lantern(mesh, *slots[1], y0, y1, low, 15.58, 16.18, 'bronze')

    # This is the face looking into the sunken roof, not the common back wall.
    a, b = span(shoulder)
    court = _Wall(mesh, shoulder)
    bays = [(.45, 1.65), (2.38, 3.58)]
    eave = rear-1.29
    court.row((a[0], b[0], low(shoulder), 18.78), bays, 16.03, 18.12)
    court.row((a[0], b[0], 18.78, eave), bays, 19.33, 21.33)
    court.raised('brick', (.015, width-.04, 18.68, 18.82), .05)
    court.cornice(a[0]+.012, b[0]-.012, eave-.28, 'stone_dark')
    mesh.cylinder('iron', .06, shoulder-.117, low(shoulder)-.02, .056, .056,
                  eave-low(shoulder)-.375, 10)
    for z in (15.11, 17.66, 20.76):
        court.box('iron', (-.016, .136, z, z+.057), -.188, .018)
    court.box('iron', (-.07, .19, eave-.47, eave-.238), -.235, .012)

    # Slate courses with turned-down leading edges meet the flat rear table.
    for i in range(6):
        lo, hi = (shoulder+(table-shoulder)*k/6 for k in (i, i+1))
        za, zb = (eave+(rear-eave)*k/6 for k in (i, i+1))
        a, b = span(lo)
        mesh.quad('slate_dark', (*a, za), (*b, za), (*b, za+.025), (*a, za+.025))
        strip(span(lo), span(hi), za+.025, zb, 'slate')
    strip(span(table), back, rear, rear, 'lead')
    for x in (.17, .87, 1.57, 2.27, 2.97):
        mesh.block('zinc', x, (table+right[1])/2, rear-.018, .045, right[1]-table-.06, .056)
    _stack(mesh, rear, spec['lidar_p95'])
    mesh.quad('stock', (*right, base), (*left, base), (*left, rear), (*right, rear))

    mesh.v = [(ox+dx*x-dy*y, oy+dy*x+dx*y, z) for x, y, z in mesh.v]
    return [spec['label'], mesh.v, mesh.f, mesh.material, mesh.palette]
