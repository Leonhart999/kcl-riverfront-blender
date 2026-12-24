import bpy,json,sys
from pathlib import Path
from mathutils import Vector
wd=Path(__file__).parent
s=bpy.context.scene
assert 'R259_Temple' in bpy.data.filepath
seen=json.loads((wd/'seen.json').read_text(encoding='utf8'))
print('original',len(s.objects))
assert len([i for i in bpy.data.images if i.packed_file and i.name.endswith('.jpg')])>=21
rm=[]
for o in s.objects:
 if o.type in ['CAMERA','LIGHT'] or o.name.startswith(('Pack |','R259 |')) or o.name in seen:continue
 if o.type in ['MESH','FONT','CURVE']:
    co=[o.matrix_world@Vector(p) for p in o.bound_box]
    if o.hide_render or o.name.startswith(("CityLife |","R16 SCD","R258 |")) or any(max(q[i] for q in co)<l or min(q[i] for q in co)>h for i,(l,h) in enumerate([(188,393),(27,209),(-5,130)])):rm.append(o)
bpy.data.batch_remove(rm)
for n in seen:assert n in s.objects
for fr in [151,226,300]:
    s.frame_set(fr);assert 'Temple' in s.camera.name
for ob in list(s.objects):
 if ob.type=='FONT' and not ob.hide_render:
    dg=bpy.context.evaluated_depsgraph_get()
    me=bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    new=bpy.data.objects.new(ob.name+' | outline',me);new.matrix_world=ob.matrix_world.copy()
    s.collection.objects.link(new);ob.hide_render=True
for typ in [bpy.data.meshes,bpy.data.materials,bpy.data.images,bpy.data.collections,bpy.data.objects]:
 for item in typ:
    if item.use_fake_user:item.use_fake_user=False
bpy.data.orphans_purge(do_recursive=True)
print('Assets',len(bpy.data.meshes),len(bpy.data.images),[(im.name,len(im.packed_file.data)//1024) for im in bpy.data.images if im.packed_file and im.packed_file.size>3000000][:8])
print('Subset',len(s.objects),'kept',len(seen))
bpy.ops.wm.save_as_mainfile(filepath=str(wd/'TempleScene.blend'),compress=True)
