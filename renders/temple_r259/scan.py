import bpy,json,collections,math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from pathlib import Path
p=Path(__file__).parent
s=bpy.context.scene
v=[];faces=[];idx=[];objects={}
for o in s.objects:
 if o.hide_render or o.type!='MESH':continue
 corners=[o.matrix_world@Vector(q) for q in o.bound_box]
 if any(max(q[i] for q in corners)<l or min(q[i] for q in corners)>h for i,(l,h) in enumerate([(257,385),(63,220),(15,80)])):continue
 if o.name.startswith('Pack |'):continue
 me=o.data;off=len(v)
 v.extend(o.matrix_world@x.co for x in me.vertices)
 for f in me.polygons:
    faces.append(tuple(off+x for x in f.vertices));idx.append((o.name,f.index))
 objects[o.name]=o
print(len(v),len(faces),flush=True)
tree=BVHTree.FromPolygons(v,faces)
sysn=collections.Counter()
hits=collections.Counter();frames={}
for fr in range(151,301,10):
 s.frame_set(fr);c=s.camera
 assert 'Temple' in c.name
 tr,br,bl,tl=c.data.view_frame(scene=s);pos=c.matrix_world.translation
 frame=collections.Counter()
 for j in range(90):
    a,b=tl.lerp(bl,(j+.5)/90),tr.lerp(br,(j+.5)/90)
    for i in range(160):
        q,n,k,dist=tree.ray_cast(pos,(c.matrix_world@a.lerp(b,(i+.5)/160)-pos).normalized(),300)
        if k is not None:
            ob,f=idx[k];hits[ob,f]+=1;frame[ob]+=1
 frames[fr]=dict(frame)
 sysn.update(frame)
stats={}
for name,n in sysn.most_common():
 o=objects[name]
 counter=collections.Counter();ma=collections.Counter()
 for f in o.data.polygons:
    m=o.material_slots[f.material_index].material.name if len(o.material_slots) else 'NONE'
    c=hits[name,f.index]
    if c: counter[m]+=c
    ma[m]+=1
 stats[name]=dict(n=n,mat=dict(counter.most_common()),totals=dict(ma),faces={f.index:hits[name,f.index] for f in o.data.polygons if hits[name,f.index]})
(p/'seen.json').write_text(json.dumps(stats,ensure_ascii=False),encoding='utf8')
(p/'frames.json').write_text(json.dumps(frames,ensure_ascii=False),encoding='utf8')
print(len(sysn),sysn.most_common(18),flush=True)
