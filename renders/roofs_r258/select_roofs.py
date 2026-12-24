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
def ease(u):return u+.032*math.sin(-2*math.pi*u)
def arc(u):
 t=ease(u)
 angle=math.radians(-148+79*t)
 r=33+6*t
 return ((-51+math.cos(angle)*r,14.25+math.sin(angle)*r,75-17*t),(-53+7*t,14.4+1*t,35.5),43)
def court(u):
 t=ease(u)
 return ((265+60*t,174-4*math.sin(t*math.pi),66-5*t),(294+34*t,210,36.7+2*math.sin(t*math.pi)),40)
def bell(u):
 t=ease(u)
 angle=math.radians(-150+61*t)
 r=43+7*t
 return ((234+math.cos(angle)*r,180+math.sin(angle)*r,84-18*t),(239+4*t,180,40.5),38)
def town(u):
 t=ease(u)
 return ((238+46*t,68+25*t,69-16*t),(277+27*t,112+17*t,27.5),43)
def court2(u):
 t=ease(u)
 return ((271+54*t,162+14*t,70-13*t),(304+20*t,213-4*t,35),44)
def east(u):
 t=ease(u)
 return ((-17+30*t,7+11*t,73-17*t),(25+8*t,51+17*t,28.5),40)
setup(640,360,5)
for j,fn in enumerate([arc,court,bell,town,court2,east]):
 for i,t in enumerate([0,.33,.67,1]):
    pose(*fn(t));render(wd/('path%02d.png'%(j*4+i)))

