import bpy,os,ctypes,json
from pathlib import Path
from mathutils import Vector,Euler
ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x40)
s=bpy.context.scene
wd=Path(__file__).resolve().parent
plan=json.loads((wd.parent/'after_rain_r261/plan.json').read_text())
s.frame_set(1)
dg=bpy.context.evaluated_depsgraph_get()
print("SETTINGS",s.render.use_motion_blur,s.render.motion_blur_shutter,s.cycles.samples,flush=True)
print('CURRENT',s.name)
for a in bpy.data.scenes:
 objs=[o for o in a.objects if o.name.startswith(('R138 |','R142 |','R136 |','R140 |','R133 |','R129 |'))]
 if objs or a==s:
    print('PILOT',a.name,len(objs),[o.name[:4] for o in objs][:6])
for o in bpy.data.objects:
 if o.name.startswith(('R138 | True lowered','R142 | 55','R138 | Physical','R140 |','R129 |','R136 |')) and o.type=='MESH':
    b=[o.matrix_world@Vector(c) for c in o.bound_box]
    print('PART',o.name,o.name in s.objects,tuple(round(min(p[k] for p in b),2) for k in range(3)),tuple(round(max(p[k] for p in b),2) for k in range(3)))
for o in s.objects:
 if o.instance_type=='COLLECTION' or o.name.startswith(('R106 | Existing concrete','R223 | Yorkstone backing','R14 | small setts')):
    print('ACTIVE',o.name,o.instance_type,o.hide_render,o.hide_viewport)
for o in s.objects:
 if o.name.startswith(('R106 | Existing concrete','R223 | Yorkstone backing','R14 | small setts')):
    from mathutils.bvhtree import BVHTree
    M=o.matrix_world.inverted();t=BVHTree.FromObject(o,dg)
    for x,y in [(-85.33,122.30),(-22.45,121.47),(-76.31,120.46),(-87.33,117.9),(-61,58.8),(-41,67.7)]:
        h,n,f,d=t.ray_cast(M@Vector((x,y,45)),(M.to_3x3()@Vector((0,0,-1))).normalized())
        if h: print('LEVEL',o.name[:4],x,y,round((o.matrix_world@h).z,6))

