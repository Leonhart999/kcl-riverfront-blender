import bpy,json,collections
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from pathlib import Path
s=bpy.context.scene
records={}
old=json.loads(Path('seen.json').read_text(encoding='utf8'))
vv=[];ff=[];ix=[]
for o in s.objects:
 if o.hide_render or o.type!='MESH' or o.name.startswith(('Pack |','R259 |')):continue
 cr=[o.matrix_world@Vector(q) for q in o.bound_box]
 if any(max(q[i] for q in cr)<l or min(q[i] for q in cr)>h for i,(l,h) in enumerate([(-100,1000),(43,980),(14,220)])):continue
 off=len(vv)
 vv.extend(o.matrix_world@p.co for p in o.data.vertices)
 for f in o.data.polygons:
    ff.append(tuple(off+j for j in f.vertices));ix.append((o,f.index))
print('BUILD',len(ff),flush=True)
tree=BVHTree.FromPolygons(vv,ff)
for f in [451,477,508,534,562]:
 s.frame_set(f); c=s.camera
 dg=bpy.context.evaluated_depsgraph_get()
 tr,br,bl,tl=c.data.view_frame(scene=s);pos=c.matrix_world.translation
 print('CAM',f,pos,c.name,flush=True)
 for j in range(90):
    a,b=tl.lerp(bl,(j+.5)/90),tr.lerp(br,(j+.5)/90)
    for i in range(160):
        ray=(c.matrix_world@a.lerp(b,(i+.5)/160)-pos).normalized()
        loc,n,k,dist=tree.ray_cast(pos,ray,1800)
        if k==None:continue
        o,fi=ix[k]
        me=o.data
        if fi>=len(me.polygons) or fi<0:continue
        if o.name not in records:records.setdefault(o.name,dict(seen=o.name in old,loc=list(o.location),dims=list(o.dimensions),users=me.users,faces=len(me.polygons),mats=[sl.name for sl in o.material_slots],hits=[]))
        records[o.name]['hits'].append((f,i,j,fi,me.polygons[fi].material_index,[round(x,2) for x in loc],[round(x,2) for x in n]))
Path('fast_district.json').write_text(json.dumps(records,ensure_ascii=False),encoding='utf8')
print(len(records))
