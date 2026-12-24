import bpy,sys,time,math
from pathlib import Path
from mathutils import Vector
wd=Path(__file__).resolve().parent
root=wd.parents[1]
sys.path.insert(0,str(root))
from render_golden_shots_pack import _m_cam as opt
s=bpy.context.scene
s.timeline_markers.clear()
s.animation_data_clear()
d=bpy.data.cameras.new('Roof study');d.sensor_width=36;d.clip_start=.2;d.clip_end=18000
c=bpy.data.objects.new('R258 | Roof study',d)
s.collection.objects.link(c);s.camera=c
def pose(pos,tgt,lens):
 c.location=Vector(pos)
 c.rotation_euler=(Vector(tgt)-c.location).to_track_quat('-Z','Y').to_euler()
 d.lens=lens
 d.dof.focus_distance=(Vector(tgt)-c.location).length
def setup(w,h,samples,fast=True):
 gpu=opt.configure_cycles_cinema(s,w,h,samples)
 assert gpu in ['OPTIX','CUDA']
 s.render.fps=30;s.render.resolution_percentage=100
 s.render.use_persistent_data=True
 s.cycles.use_animated_seed=False
 s.render.image_settings.file_format='PNG';s.render.image_settings.color_depth='8';s.render.image_settings.compression=8
 if fast:
    s.cycles.max_bounces=2;s.cycles.diffuse_bounces=1;s.cycles.glossy_bounces=1
    s.render.use_motion_blur=False;s.render.use_compositing=False
    for o in s.objects:
        if o.name.startswith('Pack |') and o.type!='LIGHT':o.hide_render=True
    s.view_settings.exposure=-.38
    s.cycles.use_denoising=True
def render(path):
 t=time.monotonic()
 s.render.filepath=str(path)
 bpy.ops.render.render(write_still=True)
 print("KEY",path.name,round(time.monotonic()-t,2),flush=True)
setup(640,360,4)
shots=[
((-85,-11,72),(-47,16,33),46),
((-68,2,63),(-49,16,34),43),
((-46,-7,67),(-47,18,33),40),
((-14,3,70),(26,54,29),44),
((8,17,62),(32,53,29),40),
((24,9,70),(33,49,30),40),
((263,169,71),(301,213,34),45),
((283,168,77),(317,218,39),42),
((325,187,72),(317,218,40),34),
((-23,140,72),(16,167,30),42),
((198,165,82),(239,181,35),44),
((236,147,73),(247,181,36),35),
((277,121,56),(304,175,27),45),
((250,55,61),(297,108,26),50)]
for i,p in enumerate(shots):
 pose(*p);render(wd/('try%02d.png'%i))

