"""After Rain, at exact 30-frame intervals. Run in background Blender."""
from pathlib import Path
import os, math, time, sys, bpy, ctypes
assert bpy.app.background
wd=Path(__file__).resolve().parent
source=Path(bpy.data.filepath)
assert source.name in ('scene.blend','KCL_Riverfront_dotR261_Golden_Glass.blend')
backend,*seconds=sys.argv[sys.argv.index('--')+1:]
assert backend in ('METAL','OPTIX','CPU')
if os.name=='nt':
    k32=ctypes.WinDLL('kernel32',use_last_error=True)
    k32.GetCurrentProcess.restype=ctypes.c_void_p
    pid=ctypes.c_void_p(k32.GetCurrentProcess())
    if not k32.SetPriorityClass(pid,0x40):raise ctypes.WinError(ctypes.get_last_error())
    print('PRIORITY',k32.GetPriorityClass(pid),flush=True)
s=bpy.context.scene
prefs=bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type='OPTIX' if os.name=='nt' else 'METAL'
prefs.get_devices()
for d in prefs.devices:
    d.use=d.type==backend
    print('DEVICE',d.type,d.name,d.use)
assert any(d.use for d in prefs.devices)
assert s.cycles.device=='GPU' and s.cycles.samples==32 and not s.cycles.use_adaptive_sampling
assert s.render.use_compositing and s.render.resolution_percentage==100

import json
def priority():
    if os.name!='nt':return
    gdi=ctypes.WinDLL('gdi32')
    read=ctypes.c_int(-1)
    status=gdi.D3DKMTSetProcessSchedulingPriorityClass(pid,0)
    result=gdi.D3DKMTGetProcessSchedulingPriorityClass(pid,ctypes.byref(read))
    print('WDDM',status,result,read.value,flush=True)
priority()
assert s.render.resolution_x==1920 and s.render.resolution_y==1080 and s.render.image_settings.color_depth=='16'
assert s.cycles.volume_bounces>=2 and s.cycles.max_bounces>=8 and s.use_nodes and s.render.fps==30
assert len([o for o in s.objects if o.name.startswith('Pack |') and not o.hide_render])>=6
assert any(n.type=='TEX_ENVIRONMENT' and n.image and n.image.packed_file for n in s.world.node_tree.nodes)
assert any(m.get('R261_glass') for m in bpy.data.materials)
print('PROFILE',s.cycles.samples,s.cycles.max_bounces,s.cycles.volume_bounces,s.view_settings.exposure,s.render.motion_blur_shutter,[(m.frame,m.camera.name) for m in s.timeline_markers if m.camera],flush=True)
if backend=='CPU':s.cycles.device='CPU'
s.render.threads_mode='FIXED';s.render.threads=4 if os.name=='nt' else (os.cpu_count() or 4)
print('BACKEND',backend,s.render.threads,flush=True)
s.render.use_persistent_data=backend=='OPTIX'
if backend=='OPTIX':
    s.cycles.denoising_use_gpu=True
    print('OIDN_GPU',s.cycles.denoising_use_gpu,flush=True)
out=wd/'frames';out.mkdir(exist_ok=True)
def draw(sec,frame,expect):
    path=out/f'{sec:02d}s.png'
    if path.exists():return
    s.frame_set(frame)
    assert expect in s.camera.name,(frame,s.camera.name)
    fn=path.with_suffix('.part.png')
    s.render.filepath=str(fn)
    print('START',sec,frame,s.camera.name,tuple(s.camera.location),s.camera.data.lens,s.view_settings.exposure,flush=True)
    tic=time.monotonic()
    bpy.ops.render.render(write_still=True)
    assert fn.stat().st_size>280000
    fn.replace(path)
    print('DONE',sec,round(time.monotonic()-tic,1),__import__('hashlib').sha256(path.read_bytes()).hexdigest(),flush=True)
def temple(sec):
    assert 15<=sec<=23
    s.frame_start=151;s.frame_end=562
    draw(sec,(sec-15)*30+151 if sec<20 else (sec-20)*30+451,'Temple' if sec<20 else 'Eastward')

from mathutils import Euler
plan=json.loads((wd/'plan.json').read_text(encoding='utf8'))
s.frame_start=0;s.frame_end=1800
for marker in list(s.timeline_markers):s.timeline_markers.remove(marker)
d=bpy.data.cameras.new('R261 | Full edit');c=bpy.data.objects.new('R261 | Full edit',d)
d.clip_start=.25;d.clip_end=18000
s.collection.objects.link(c);s.camera=c
def render_key(sec):
    sec=int(sec);assert 0<=sec<=59 and not 15<=sec<=23
    if (out/f'{sec:02d}s.png').exists():return
    c.animation_data_clear();d.animation_data_clear()
    scene_frame=sec*30+1
    entry=plan[str(sec)]
    for frame,row in zip([scene_frame-1,scene_frame,scene_frame+1],entry['poses']):
        loc,rot,lens,sx,sy,sw,enabled,focus,stop,blades=row
        rr=Euler(rot,'XYZ')
        if frame>=scene_frame:rr.make_compatible(c.rotation_euler)
        c.location=loc;c.rotation_euler=rr
        d.lens=lens;d.shift_x=sx;d.shift_y=sy;d.sensor_width=sw
        d.dof.use_dof=enabled;d.dof.focus_distance=focus;d.dof.aperture_fstop=stop;d.dof.aperture_blades=blades
        for prop in ['location','rotation_euler']:c.keyframe_insert(data_path=prop,frame=frame)
        for prop in ['lens','shift_y','shift_x','dof.focus_distance']:d.keyframe_insert(data_path=prop,frame=frame)
    s.camera=c;draw(sec,scene_frame,'Full edit')
for num in seconds:
    if (wd/'pause').is_file():break
    if (wd/('skip_'+num)).is_file():continue
    render_key(num)
print('COMPLETE',flush=True)

