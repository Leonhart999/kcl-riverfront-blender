"""Read-only probe of a KCL Riverfront blend around Somerset House.
Writes object records and a top-down height map. Never saves the .blend.
blender -b <file> --python-exit-code 1 -P probe.py -- <tag>
"""
import bpy, json, sys, os, time
import numpy as np
from pathlib import Path
from mathutils import Vector
wd = Path(__file__).resolve().parent
out = wd / '_work'
out.mkdir(exist_ok=True)
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
tag = args[0] if args else 'probe'
s = bpy.context.scene
t0 = time.time()
REGION = (-125.0, 12.0, -8.0, 150.0)   # x0 x1 y0 y1


def bounds(o):
    p = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return [round(f(q[i] for q in p), 3) for i in range(3) for f in (min, max)]


recs = []
for o in s.objects:
    if o.type not in ('MESH', 'CURVE', 'EMPTY', 'LIGHT'):
        continue
    if o.type == 'EMPTY':
        continue
    b = bounds(o)
    if b[1] < REGION[0] or b[0] > REGION[1] or b[3] < REGION[2] or b[2] > REGION[3]:
        continue
    if b[1] - b[0] > 600 or b[3] - b[2] > 600:
        big = True
    else:
        big = False
    recs.append(dict(n=o.name, t=o.type, bb=b, big=big,
                     v=len(o.data.vertices) if o.type == 'MESH' else 0,
                     f=len(o.data.polygons) if o.type == 'MESH' else 0,
                     mats=[m.material.name if m.material else '' for m in o.material_slots][:12],
                     col=[c.name for c in o.users_collection],
                     par=o.parent.name if o.parent else '',
                     mods=[m.type for m in o.modifiers],
                     users=o.data.users if o.data else 0,
                     hr=o.hide_render, hv=o.hide_viewport, hg=o.hide_get(),
                     cam=o.visible_camera, scenes=len(o.users_scene)))
print('RECORDS', len(recs), round(time.time() - t0, 1), flush=True)

# Render-visible meshes inside the region for ray tests.
t = bpy.data.scenes.new('Probe')
for r in recs:
    o = s.objects[r['n']]
    if o.type != 'MESH' or o.hide_render or not o.visible_camera or r['big']:
        continue
    if any(q in o.name.lower() for q in ('cloud', 'fog', 'haze', 'volume')):
        continue
    t.collection.objects.link(o)
bpy.context.window.scene = t
dg = bpy.context.evaluated_depsgraph_get()
step = float(args[1]) if len(args) > 1 else 0.5
xs = np.arange(REGION[0], REGION[1] + 1e-6, step)
ys = np.arange(REGION[2], REGION[3] + 1e-6, step)
H = np.full((len(ys), len(xs)), np.nan, np.float32)
names = {}
ID = np.full((len(ys), len(xs)), -1, np.int32)
down = Vector((0, 0, -1))
for j, y in enumerate(ys):
    for i, x in enumerate(xs):
        hit, loc, nor, idx, ob, _ = t.ray_cast(dg, Vector((x, y, 80.0)), down)
        if hit:
            H[j, i] = loc.z
            ID[j, i] = names.setdefault(ob.name, len(names))
print('HEIGHTS', H.shape, round(time.time() - t0, 1), flush=True)
np.savez_compressed(out / f'{tag}_height.npz', H=H, ID=ID, xs=xs, ys=ys)
(out / f'{tag}_objects.json').write_text(json.dumps(dict(source=bpy.data.filepath, scene=s.name, region=REGION,
    records=recs, names=list(names)), ensure_ascii=False), encoding='utf-8')
print('DONE', round(time.time() - t0, 1), flush=True)
