"""Independent read-back checks for the saved R258 review file."""
import bpy,csv,sys,math
from mathutils import Vector
from collections import Counter
from pathlib import Path
root=Path(__file__).resolve().parent
s=bpy.context.scene
assert s.name and 'R258_GoldenKeys' in bpy.data.filepath
dg=bpy.context.evaluated_depsgraph_get()
print('Config',s.render.engine,s.cycles.samples,s.render.resolution_x,s.render.resolution_y,s.render.use_motion_blur,s.world.name)
print('Volumetrics',[(o.name,o.hide_render) for o in s.objects if 'Pack |' in o.name and not o.hide_render][:10])
for k in [2,5,8,11,14]:
    s.frame_set(k)
    print('Camera',k,s.camera.name,tuple(round(a,2) for a in s.camera.location),round(s.camera.data.lens,2))
s.frame_set(2)
vehicles=[o for o in s.objects if o.name.startswith(('CityLife | Bus','CityLife | Car'))]
assert len(vehicles)==25 and all(not o.hide_render and not o.hide_get() for o in vehicles)
for o in vehicles:o.hide_set(True)
bpy.context.view_layer.update()
def ray(x,y,z):
    h,p,n,i,o,_=s.ray_cast(dg,(x,y,z),(0,0,-1),distance=7)
    if not h:return 'VOID',0
    return o.name,p.z
top=Counter();deltas=[];bad=[]
for o in vehicles:
    xs,ys,zs=zip(*o.bound_box)
    for x in (min(xs),0,max(xs)):
        for y in (min(ys),0,max(ys)):
            p=o.matrix_world@Vector((x,y,min(zs)))
            name,z=ray(p.x,p.y,p.z+.70)
            top[name]+=1;deltas.append(p.z-z)
            if abs(p.z-z)>.04:bad.append((o.name,name,round(p.z-z,3)))
print('Vehicle support',top,'min/max offset',min(deltas),max(deltas),'alerts',bad[:10],flush=True)
with open(root/'logs/roads258.csv',encoding='utf-8-sig') as f:rows=list(csv.DictReader(f))
changed=[];high=Counter();abrupt=[];last={}
for j,r in enumerate(rows):
    x,y,z=map(float,[r['x'],r['y'],r['z']])
    nm,h=ray(x,y,z+3.2)
    if abs(h-z)>.015:
        high[nm]+=1
        if len(changed)<12:changed.append((nm,round(x,2),round(y,2),round(h-z,3)))
    if r['way'].startswith('Y'):continue
    key=r['way'],j%3
    if key in last:
        xx,yy,zz=last[key]
        if math.hypot(xx-x,yy-y)<.5 and abs(zz-z)>.035:abrupt.append((key,x,y,z,zz))
    last[key]=x,y,z
print('Overhead intrusions',high,changed[:8])
print('Grade transitions over 35 mm',len(abrupt),abrupt[:6])
print('Frame count',len(s.timeline_markers))
print('Missing objects',sum(bool(o.is_missing) for o in bpy.data.objects),'Linked libraries',len(bpy.data.libraries))
print('Missing texture files',[a.name for a in bpy.data.images if a.source=='FILE' and not a.packed_file and a.filepath and not Path(bpy.path.abspath(a.filepath)).is_file()])
assert not high and not bad and not abrupt
for n in (60,61):
    o=bpy.data.objects['CityLife | Ped %03d'%n]
    o.hide_set(True);bpy.context.view_layer.update()
    x,y,z=o.location;nm,h=ray(x,y,z+.4)
    assert nm=='R258 | Footway margin' and abs(h-z)<.01
    print(o.name,nm,round(z-h,5))
