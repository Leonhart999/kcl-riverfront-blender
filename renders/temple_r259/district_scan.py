import bpy, json, collections
from mathutils import Vector
from pathlib import Path
s=bpy.context.scene
records={}
old=json.loads(Path('seen.json').read_text(encoding='utf8'))
for f in [451,477,508,534,562]:
 s.frame_set(f); c=s.camera
 dg=bpy.context.evaluated_depsgraph_get()
 tr,br,bl,tl=c.data.view_frame(scene=s);pos=c.matrix_world.translation
 print('CAM',f,pos,c.name,flush=True)
 for j in range(90):
    a,b=tl.lerp(bl,(j+.5)/90),tr.lerp(br,(j+.5)/90)
    for i in range(160):
        ray=(c.matrix_world@a.lerp(b,(i+.5)/160)-pos).normalized()
        h,loc,n,fi,o,m=s.ray_cast(dg,pos,ray,distance=1800)
        if not h or o.type!='MESH':continue
        me=o.data
        if fi>=len(me.polygons) or fi<0:continue
        r=records.setdefault(o.name,dict(seen=o.name in old,loc=list(o.location),dims=list(o.dimensions),users=me.users,faces=len(me.polygons),mats=[sl.name for sl in o.material_slots],hits=[]))
        r['hits'].append((f,i,j,fi,me.polygons[fi].material_index,[round(x,2) for x in loc],[round(x,2) for x in n]))
Path('district.json').write_text(json.dumps(records,ensure_ascii=False),encoding='utf8')
print(len(records))
