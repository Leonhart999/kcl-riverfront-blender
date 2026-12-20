"""Check visible surface continuity at the R256 street joins in Blender."""
from mathutils import Vector
import bpy

scene = bpy.context.scene
assert scene.name.startswith('R256 |')
streets = scene.objects['02 Streets | carriageways']
walks = scene.objects['02 Streets | footways and squares']
terrain = scene.objects['01 Ground | EA terrain']
old_road = scene.objects['R16 Clement | asphalt']
# 在同一竖线上比较全部铺装层，避免树冠、路灯或挑檐造成误判。
layers = [streets, walks, terrain] + [o for o in scene.objects if o.type == 'MESH' and
    ('Strand.11 |' in o.name or 'R16 Clement |' in o.name)]
probes = [(o, o.matrix_world.inverted(), o.matrix_world.copy()) for o in layers]


def surface(x, y):
    a = Vector((x, y, 22))
    best = (-100., None, None)
    for o, inv, matrix in probes:
        if x < 0 and 'Clement |' in o.name or x > 0 and 'Strand.11 |' in o.name:
            continue
        hit, point, _, face = o.ray_cast(inv @ a, inv.to_3x3() @ Vector((0, 0, -1)))
        if hit:
            z = (matrix @ point).z
            if z > best[0]:
                best = (z, o, o.data.materials[o.data.polygons[face].material_index].name)
    return best


def road(x, y, z, obj, material):
    return obj == old_road or (obj == streets and material.rsplit(' | ', 1)[-1] in
                                ('asphalt', 'ivory', 'yellow_line', 'york', 'kerb'))


def footpath(x, y, z, obj, material):
    return obj == walks or (obj and 'Clement | outer_flags' in obj.name)


def along(points, offsets):
    for (x, y), (xx, yy) in zip(points, points[1:]):
        count = int(abs(yy - y) + abs(xx - x)) + 1
        for i in range(count):
            for dx, dy in offsets:
                yield x + (xx - x)*i/count + dx, y + (yy - y)*i/count + dy


cases = [
    ('Aldwych West', [(-149.4,153.5),(-147.1,157.7),(-143.9,166.3),(-141,175.3),
                       (-129.9,197.8),(-125.3,204.9),(-119.7,213.6)], [(-4,0),(0,0),(4,0)], road),
    ('Bush House walk', [(-131.9,174),(-126.4,185),(-121.4,195),(-116.1,203),(-110.4,211)],
     [(-1,0),(1,0)], footpath),
    ('Essex to Strand', [(285.64,146.4),(283.61,158.86),(281.4,163.33)], [(-1.5,0),(0,0),(1.5,0)], road),
    ('Strand south', [(289,170),(300.19,174.6),(314.35,177.15),(332.91,178.6),(342,181.2)],
     [(0,-1.6),(0,0),(0,1.5)], road),
    ('Strand north', [(287,191.6),(314.4,190.5),(331.7,189.4),(342,185.2)], [(0,-1),(0,1)], road),
    ('Strand shops', [(295,167.15),(300.2,169),(313,169.4),(330,171),(344,172.3)], [(0,0)], footpath),
    ('Kingsway', [(24.6,347),(24.6,446)], [(-9,0),(-6,0),(-4,0),(0,0),(4,0),(7,0),(11,0)], road),
]
failures = []
for label, path, offsets, condition in cases:
    samples = list(along(path, offsets))
    missed = []
    for x, y in samples:
        z, obj, mat = surface(x, y)
        if not condition(x, y, z, obj, mat):
            missed.append((round(x, 2),round(y, 2),obj.name if obj else None,mat))
    print('STREET', label, len(samples)-len(missed), '/', len(samples), missed[:5], flush=True)
    if missed:
        failures.append(label)
# 下穿车道应在洞口低于两侧正线约五米，至北端与之汇合。
heights = [surface(24.6, y)[0] for y in range(347, 448)]
assert all(-.02 < b-a < .18 for a,b in zip(heights,heights[1:])), 'Ramp slope'
assert surface(18,347)[0]-heights[0] > 4 and abs(surface(18,447)[0]-heights[-1]) < .15
assert not failures, failures
print('STREETS VERIFIED', sum(len(list(along(p, o))) for _, p, o, _ in cases), 'samples')
