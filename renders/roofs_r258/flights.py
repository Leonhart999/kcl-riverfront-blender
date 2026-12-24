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
def ease(u):
    return u-.038*math.sin(math.tau*u)
def somerset(u):
    t=ease(u)
    a=math.radians(-134+61*t)
    r=30.8+10.8*t
    return ((-51+r*math.cos(a),14.25+r*math.sin(a),74-21*t),(-53.6+6.2*t,14.5,36.8),43)
def temple(u):
    t=ease(u)
    return ((264+8*t,82+33*t,64-13*t),(299+3*t,105+28*t,25.8+3*t),44)
def courts(u):
    t=ease(u)
    return ((269+55*t,152+3*t,71-14*t),(302+23*t,215-1*t,37+3.5*t),38)
routes=[('Somerset',somerset),('Temple',temple),('Courts',courts)]
def make():
    global c,d
    setup(1920,1080,32,False)
    s.render.use_motion_blur=True
    s.render.motion_blur_shutter=.36
    s.render.image_settings.color_depth='16'
    s.view_settings.exposure=.04
    s.frame_start=1;s.frame_end=450
    s.render.fps_base=1
    cams=[]
    for j,(name,fn) in enumerate(routes):
        if j>0:
            d=bpy.data.cameras.new(name)
            c=bpy.data.objects.new(name,d)
            s.collection.objects.link(c)
        d.sensor_width=36;d.clip_start=.2;d.clip_end=18000
        c.name='Roof | '+name
        d.name='Prime | '+name
        d.dof.use_dof=True;d.dof.aperture_fstop=9.5;d.dof.aperture_blades=9
        offset=1+150*j
        mk=s.timeline_markers.new('Roof | '+name,frame=offset);mk.camera=c
        for i in range(-1,151):
            pose(*fn(i/149))
            c.keyframe_insert('location',frame=offset+i)
            c.keyframe_insert('rotation_euler',frame=offset+i)
            d.dof.keyframe_insert('focus_distance',frame=offset+i)
        cams.append(c)
        for ob in (c,d):
            for fc in ob.animation_data.action.fcurves:
                for p in fc.keyframe_points:p.interpolation='LINEAR'
    s.camera=cams[0];s.frame_set(1)
    s.render.filepath="//../renders/roofs_r258/masters/frame_"
    s['Roofs']='1-150 Somerset House | 151-300 Temple | 301-450 Royal Courts of Justice'
    bpy.context.preferences.filepaths.save_version=0
    for f in [1,75,150,151,225,300,301,375,450]:
        s.frame_set(f)
        print('CAM',f,s.camera.name,tuple(round(v,2) for v in s.camera.location),flush=True)
        assert s.camera==cams[(f-1)//150]
    s.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=str(root/'versions/KCL_Riverfront_dotR258_RoofFlights.blend'),compress=True)
def preview():
    global c,d
    setup(1280,720,7)
    s.view_settings.exposure=-.27
    for j,(name,fn) in enumerate(routes):
        out=wd/name;out.mkdir(exist_ok=True)
        s.render.resolution_x,s.render.resolution_y=(1920,1080) if j==0 else (1280,720)
        s.cycles.samples=9 if j==0 else 6
        for i in (0,37,75,112,149):
            if (out/f'{i:03}.png').exists():continue
            pose(*fn(i/149));render(out/f'{i:03}.png')
    for j,(name,fn) in enumerate(routes):
        out=wd/name
        s.render.resolution_x,s.render.resolution_y=(1920,1080) if j==0 else (1280,720)
        s.cycles.samples=9 if j==0 else 6
        for i in range(150):
            if (out/f'{i:03}.png').exists():continue
            pose(*fn(i/149));render(out/f'{i:03}.png')
if '--make' in sys.argv:make()
else:preview()
