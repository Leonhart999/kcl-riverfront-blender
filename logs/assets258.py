import bpy
from pathlib import Path
s=bpy.context.scene;dg=bpy.context.evaluated_depsgraph_get()
peds=[o for o in s.objects if o.name.startswith('CityLife | Ped')]
for o in peds:o.hide_set(True)
bpy.context.view_layer.update()
for o in peds:
 x,y,z=o.location
 h,v,n,i,ob,m=s.ray_cast(dg,(x,y,z+1),(0,0,-1),distance=5)
 if h and ('R258' in ob.name or abs(v.z-z)>.12):print('PED',o.name,tuple(round(a,3) for a in o.location),ob.name,v.z,tuple(o.bound_box[0]))
for img in bpy.data.images:
 if img.source=='FILE' and not img.packed_file and img.filepath and not Path(bpy.path.abspath(img.filepath)).is_file(): print('MISS',img.name,img.users,img.filepath[-45:])
print('OTHER',[(a[-45:]) for a in bpy.utils.blend_paths(absolute=True,packed=False) if not Path(a).exists()][:5])

