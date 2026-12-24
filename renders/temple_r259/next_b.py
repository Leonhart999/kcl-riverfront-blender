from pathlib import Path
import bpy,sys,time
wd=Path(__file__).parent
sys.path.insert(0,str(wd.parents[1]))
from render_golden_shots_pack import _m_cam as optics
s=bpy.context.scene
full='--full' in sys.argv
anim='--anim' in sys.argv
w,h,n=(1920,1080,32) if full else (1280,720,9)
assert optics.configure_cycles_cinema(s,w,h,n) in ('OPTIX','CUDA')
s.render.use_persistent_data=True
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_depth='8'
s.render.image_settings.compression=8
s.render.resolution_percentage=100
s.cycles.use_animated_seed=False
s.cycles.use_denoising=True
if not full:
    s.cycles.max_bounces=2;s.cycles.diffuse_bounces=1;s.cycles.glossy_bounces=1
    s.render.use_motion_blur=False;s.render.use_compositing=False
    for o in s.objects:
        if o.name.startswith('Pack |') and o.type!='LIGHT':o.hide_render=True
    s.view_settings.exposure=-.12
else:
    s.render.motion_blur_shutter=.34
from render_golden_shots_pack import SHOTS
shot=next(t for t in optics.upgrade_shots_cinematography(SHOTS) if t['id']==12)
s.timeline_markers.clear()
d=bpy.data.cameras.new('Temple to Royal Courts');d.sensor_width=36;d.clip_start=.22;d.clip_end=18000
c=bpy.data.objects.new('R259 | Eastward continuation',d)
s.collection.objects.link(c);s.camera=c
out=wd/'continuation_b';out.mkdir(exist_ok=True)
for k in range(112) if anim else [0,36,74,111]:
    fn=out/f'{k:03}.png'
    if anim and "--resume" in sys.argv and fn.exists() and fn.stat().st_size>500000:continue
    t=k/111
    u=.225+.388*t
    optics.apply_cinema_camera_frame(c,d,shot,u)
    d.lens*=.78;d.shift_y+=.137+.067*t+.052*t*t
    s.render.filepath=str(fn)
    t=time.monotonic()
    bpy.ops.render.render(write_still=True)
    print('FRAME',k,round(time.monotonic()-t,2),flush=True)



