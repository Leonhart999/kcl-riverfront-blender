import bpy
from bpy_extras.object_utils import world_to_camera_view
s=bpy.context.scene
print('FONTS',[(f.name,f.filepath,bool(f.packed_file),f.users) for f in bpy.data.fonts][:20])
for k in list(range(151,301))+list(range(451,563)):
 s.frame_set(k)
 objs=[o for o in s.objects if o.type=='FONT' and not o.hide_render]
 seen=[]
 for o in objs:
  pts=[world_to_camera_view(s,s.camera,o.matrix_world@__import__('mathutils').Vector(p)) for p in o.bound_box]
  if any(p.z>0 and 0<=p.x<=1 and 0<=p.y<=1 for p in pts):
   seen.append((o.name,o.data.font.name,round((max(p.y for p in pts)-min(p.y for p in pts))*1080)))
 if seen: print('FONTFRAME',k,s.camera.name,len(objs),len(seen),seen[:8])
