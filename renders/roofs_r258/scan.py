import bpy,csv
from pathlib import Path
from mathutils import Vector
root=Path(__file__).parent
s=bpy.context.scene
with (root/'objects.csv').open('w',newline='',encoding='utf-8-sig') as f:
 w=csv.writer(f);w.writerow(['name','type','count','x0','y0','z0','x1','y1','z1','collection','materials'])
 for o in s.objects:
    if o.type not in ['MESH','CURVE','FONT'] or o.hide_render: continue
    ps=[o.matrix_world@Vector(x) for x in o.bound_box]
    w.writerow([o.name,o.type,len(o.data.polygons) if o.type=='MESH' else 0,*[round(fn(p[i] for p in ps),2) for fn in (min,max) for i in range(3)],o.users_collection[0].name,','.join(m.name for m in o.data.materials if m)[:100]])
print('scene',len(s.objects))
print('Sun',[(o.name,tuple(o.rotation_euler),o.data.energy) for o in s.objects if o.type=='LIGHT' and not o.hide_render and o.data.type=='SUN'])
