import bpy,math,json
from mathutils import Vector
D=bpy.data;s=bpy.context.scene
p=bpy.context.preferences.addons['cycles'].preferences
p.compute_device_type='OPTIX';p.get_devices()
print('GPU',[(d.name,d.type) for d in p.devices])
print('scene',s.name,s.frame_start,s.frame_end,s.camera.name,s.render.engine,s.view_settings.view_transform,len(D.objects))
print([(m.name,m.camera.name if m.camera else None,m.frame) for m in s.timeline_markers])
for k in [451,481,511,535,562]:
 s.frame_set(k);c=s.camera
 print('camera',k,c.name,tuple(c.matrix_world.translation),tuple(c.rotation_euler),c.data.lens,c.data.shift_y,c.data.dof.use_dof,c.parent,len(c.constraints),c.animation_data.action if c.animation_data else None)
print([o.name for o in s.objects if o.name.startswith('R259c')])
print('unpacked', [i.filepath for i in D.images if i.source=='FILE' and not i.packed_file][:15])
def rd(v):return [round(x,3) for x in v]
for key in ['2335557','19057576','485346074','1374681346','161420157','1374681350','Distant London Skyline Belt','Street and gable repairs','Temple galleries','RCJ16 | 05','RCJ16 | 03','Fleet16 | N ','RCJ16 | 02','Strand returns']:
 o=next(o for o in s.objects if key in o.name and o.type=='MESH')
 me=o.data; m=o.matrix_world
 print('obj',key,o.name,len(me.polygons),me.users,len(o.modifiers),len(me.uv_layers),rd(o.location),rd(o.scale))
 vs=[rd(m@v.co) for v in me.vertices]
 faces=[[f.index,me.materials[f.material_index].name,round(f.area,2),rd(f.normal),[vs[k] for k in f.vertices]] for f in me.polygons if f.area>.01]
 json.dump(faces,open(key.replace(' | ','').replace(' ','')+'.json','w'))

