import bpy,math
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
s=bpy.context.scene;s.frame_set(5)
dg=bpy.context.evaluated_depsgraph_get()
c=s.camera;cam=c.matrix_world
fr=c.data.view_frame(scene=s)
print([tuple(p) for p in fr])
for x,y in [(508,171),(524,165),(554,176),(537,205),(564,261),(582,267),(596,255),(582,243),(518,232),(610,209),(602,211),(556,185),(551,221),(490,155),(620,292)]:
 v=fr[2].lerp(fr[1],x/960).lerp(fr[3].lerp(fr[0],x/960),1-y/540)
 aim=(cam@v)-c.location
 h,p,n,i,o,_=s.ray_cast(dg,c.location+aim*((14.46-c.location.z)/aim.z),aim.normalized())
 print((x,y),tuple(round(t,3) for t in p),o.name if h else '',o.data.materials[o.data.polygons[i].material_index].name if h and o.type=='MESH' else '')
for o in s.objects:
 if 'approach grade' in o.name:print(o.name,[m.name for m in o.data.materials])


