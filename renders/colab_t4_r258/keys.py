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
import bpy,sys,time
sys.path.insert(0,'/content/kcl')
from render_golden_shots_pack import SHOTS, _m_cam as m
s=bpy.context.scene
shots={x['id']:x for x in m.upgrade_shots_cinematography(SHOTS)}
from render_golden_shots_pack import setup_golden_hour
setup_golden_hour(s)
assert m.configure_cycles_cinema(s,1920,1080,32) in ('OPTIX','CUDA')
s.render.fps=30
d=bpy.data.cameras.new('Test')
d.sensor_width=36
d.clip_start=.25
d.clip_end=18000
c=bpy.data.objects.new('Test',d)
s.collection.objects.link(c)
s.camera=c
for i,n,u in [(5,32,.5),(1,32,.80),(13,32,.5),(5,32,.83),(4,32,.32)]:
    shot=shots[i]
    m.apply_shot_scene_settings(s,shot,base_exposure=.12)
    c.animation_data_clear()
    d.animation_data_clear()
    for k in (1,2,3):
        m.apply_cinema_camera_frame(c,d,shot,u+(k-2)/180,frame_idx=k)
    s.frame_set(2)
    s.cycles.samples=n
    s.render.filepath=f'/content/R258_{i}_{n}_{u}.png'
    t=time.monotonic()
    bpy.ops.render.render(write_still=True)
    print('BENCH',s.render.filepath,round(time.monotonic()-t,2),flush=True)



