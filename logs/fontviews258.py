import bpy,bpy_extras.object_utils as u
from mathutils import Vector
s=bpy.context.scene
for o in s.objects:
 if o.type!='FONT' or o.hide_render or o.data.font.filepath=='<builtin>':continue
 print(o.name,o.data.font.name,str(o.data.body)[:40])
 for j in [2,5,8,11,14]:
    s.frame_set(j)
    pos=[u.world_to_camera_view(s,s.camera,o.matrix_world@Vector(v)) for v in o.bound_box]
    if any(0<v.x<1 and 0<v.y<1 and v.z>0 for v in pos):
        print(j,tuple(round((max(v[i] for v in pos)-min(v[i] for v in pos))*m,1) for i,m in enumerate([1920,1080])))
