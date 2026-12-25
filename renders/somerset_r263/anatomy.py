"""Read-only mesh anatomy: material, facing and coordinate clusters for named objects."""
import bpy, sys, json
import numpy as np
from pathlib import Path
args = sys.argv[sys.argv.index('--') + 1:]
out = Path(__file__).resolve().parent / '_work' / (args[0] + '.json')
pats = args[1:]
s = bpy.context.scene
res = {}
for o in s.objects:
    if o.type != 'MESH' or not any(o.name.startswith(p) for p in pats):
        continue
    me = o.data
    M = np.array(o.matrix_world)
    v = np.empty((len(me.vertices), 3)); me.vertices.foreach_get('co', v.ravel())
    v = v @ M[:3, :3].T + M[:3, 3]
    n = len(me.polygons)
    c = np.empty((n, 3)); me.polygons.foreach_get('center', c.ravel()); c = c @ M[:3, :3].T + M[:3, 3]
    nr = np.empty((n, 3)); me.polygons.foreach_get('normal', nr.ravel()); nr = nr @ np.linalg.inv(M[:3, :3])
    nr /= np.maximum(1e-9, np.linalg.norm(nr, axis=1))[:, None]
    ar = np.empty(n); me.polygons.foreach_get('area', ar)
    mi = np.empty(n, np.int32); me.polygons.foreach_get('material_index', mi)
    mats = [m.name if m else '' for m in me.materials]
    rec = dict(bb=[float(v[:, k].min()) for k in range(3)] + [float(v[:, k].max()) for k in range(3)], nv=len(v), nf=n,
               users=me.users, scenes=[sc.name for sc in o.users_scene], parent=o.parent.name if o.parent else '',
               mods=[m.type for m in o.modifiers], mats={})
    for k, mn in enumerate(mats):
        sel = mi == k
        if not sel.any():
            continue
        cc = c[sel]; nn = nr[sel]; aa = ar[sel]
        d = dict(nf=int(sel.sum()), area=round(float(aa.sum()), 1),
                 bb=[round(float(cc[:, j].min()), 2) for j in range(3)] + [round(float(cc[:, j].max()), 2) for j in range(3)])
        # dominant facing planes
        for lab, ax, sg in [('+x', 0, 1), ('-x', 0, -1), ('+y', 1, 1), ('-y', 1, -1), ('+z', 2, 1), ('-z', 2, -1)]:
            f = nn[:, ax] * sg > .9
            if f.sum() == 0:
                continue
            vals = np.round(cc[f, ax], 1)
            u, w = np.unique(vals, return_counts=True)
            wa = np.array([aa[f][vals == q].sum() for q in u])
            top = np.argsort(-wa)[:6]
            d[lab] = [(float(u[t]), round(float(wa[t]), 1)) for t in top]
        rec['mats'][mn] = d
    res[o.name] = rec
out.write_text(json.dumps(res, ensure_ascii=False, indent=0), encoding='utf-8')
print('ANATOMY', len(res), out)
