import bpy,json,collections
from pathlib import Path
p=Path(__file__).parent
seen=json.loads((p/'seen.json').read_text(encoding='utf8'))
for nm,o in seen.items():
 if not nm.startswith('10 London'):continue
 ob=bpy.data.objects[nm];m=ob.data;print(nm,'uvs',len(m.uv_layers),'scale',ob.scale,'pos',ob.location,'users',m.users)
 top={}
 for k in ('lead','slate_dark','skylight','terracotta','stone_warm','stock','felt','brick_red','brick'):
    fs=[f for f in m.polygons if ob.material_slots[f.material_index].material.name.endswith('| '+k)]
    if not fs:continue
    print(k,len(fs),collections.Counter(len(f.vertices) for f in fs).most_common(5))
    for f in sorted(fs,key=lambda f: -o['faces'].get(str(f.index),0))[:3]:
        print(f.index,round(f.area,3),tuple(round(t,3) for t in f.normal),[tuple(round(t,3) for t in (ob.matrix_world@m.vertices[i].co)) for i in list(f.vertices)[:5]])

