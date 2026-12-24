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
for i,n,u in [(13,32,.49),(13,32,.5),(13,64,.5),(5,32,.5),(14,32,.5)]:
    shot=shots[i]
    m.apply_shot_scene_settings(s,shot,base_exposure=.12)
    c.animation_data_clear()
    d.animation_data_clear()
    for k in (1,2,3):
        m.apply_cinema_camera_frame(c,d,shot,u+(k-2)/180,frame_idx=k)
    s.frame_set(2)
    s.cycles.samples=n
    s.render.filepath=f'/content/gold_{i}_{n}_{u}.png'
    t=time.monotonic()
    bpy.ops.render.render(write_still=True)
    print('BENCH',s.render.filepath,round(time.monotonic()-t,2),flush=True)

