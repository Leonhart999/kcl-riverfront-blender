# Re-home two pedestrians displaced by the Arundel Street crossing.
def settle_pedestrians():
    import bpy
    scene=bpy.context.scene
    dg=bpy.context.evaluated_depsgraph_get()
    for num,x,y in [(60,195.43,144.35),(61,195.08,143.31)]:
        ob=bpy.data.objects['CityLife | Ped %03d'%num]
        if abs(ob.location.x-x)<.0001:continue
        ok,p,n,idx,ground,_=scene.ray_cast(dg,(x,y,14.1),(0,0,-1),distance=2)
        assert ok and ground.name=='R258 | Footway margin',(num,ground)
        ob.location=(x,y,p.z+.004)
        print('WALK',num,ground.name,tuple(ob.location),flush=True)
    bpy.context.view_layer.update()
settle_pedestrians()
import bpy
print('LINKED',len(bpy.data.libraries),'MISSING',sum(bool(o.is_missing) for o in bpy.data.objects),flush=True)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath,compress=True)
