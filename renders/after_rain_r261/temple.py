"""After Rain, at exact 30-frame intervals. Run in background Blender."""
from pathlib import Path
import os, math, time, sys, bpy, ctypes
assert bpy.app.background
wd=Path(__file__).resolve().parent
source=Path(bpy.data.filepath)
assert source.name=='KCL_Riverfront_dotR261_Golden_Glass.blend'
if os.name=='nt':
    k32=ctypes.WinDLL('kernel32',use_last_error=True)
    k32.GetCurrentProcess.restype=ctypes.c_void_p
    pid=ctypes.c_void_p(k32.GetCurrentProcess())
    if not k32.SetPriorityClass(pid,0x40):raise ctypes.WinError(ctypes.get_last_error())
    print('PRIORITY',k32.GetPriorityClass(pid),flush=True)
s=bpy.context.scene
prefs=bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type='OPTIX'
prefs.get_devices()
for d in prefs.devices:
    d.use=(d.type=='OPTIX' and '4090' in d.name)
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
s.render.threads_mode='FIXED';s.render.threads=4
s.render.use_persistent_data=False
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
    print('DONE',sec,round(time.monotonic()-tic,1),flush=True)
def temple(sec):
    assert 15<=sec<=23
    s.frame_start=151;s.frame_end=562
    draw(sec,(sec-15)*30+151 if sec<20 else (sec-20)*30+451,'Temple' if sec<20 else 'Eastward')
for i in sys.argv[sys.argv.index('--')+1:]:temple(int(i))
