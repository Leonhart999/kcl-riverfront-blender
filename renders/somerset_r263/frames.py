import bpy,os,sys,ctypes,numpy as np,json,math,time,random,collections
from mathutils import Vector,Euler,Matrix
from math import sin,cos,pi,sqrt,tau,atan2,ceil,floor
from pathlib import Path
wd=Path(__file__).resolve().parent
os.chdir(wd)
sys.path.insert(0,str(wd))
D=bpy.data;s=bpy.context.scene
assert bpy.app.background
if os.name=='nt':
 k=ctypes.WinDLL('kernel32')
 k.GetCurrentProcess.restype=ctypes.c_void_p
 pid=ctypes.c_void_p(k.GetCurrentProcess())
 assert k.SetPriorityClass(pid,0x40)
 gdi=ctypes.WinDLL('gdi32')
 val=ctypes.c_int(-1)
 assert gdi.D3DKMTSetProcessSchedulingPriorityClass(pid,0)==0
 assert gdi.D3DKMTGetProcessSchedulingPriorityClass(pid,ctypes.byref(val))==0 and val.value==0
 print('PRIORITY',k.GetPriorityClass(pid),'WDDM',val.value,flush=True)
def bounds(o):
 b=[o.matrix_world@Vector(c) for c in o.bound_box]
 return [round(func(p[k] for p in b),3)for k in range(3) for func in (min,max)]
def meshverts(o):
 v=np.empty((len(o.data.vertices),3),np.float32)
 o.data.vertices.foreach_get('co',v.ravel())
 M=np.array(o.matrix_world,dtype=np.float32)
 return v@M[:3,:3].T+M[:3,3]
def summary(o):
 return dict(n=o.name,bb=bounds(o),mat=[m.name for m in o.material_slots],v=len(o.data.vertices) if o.type=='MESH' else 0,render=not o.hide_render,view=not (o.hide_viewport or o.hide_get()),col=[c.name for c in o.users_collection],users=o.data.users if o.data else 0)
def ctx(prefix):
 return next(o for o in s.objects if o.name.startswith(prefix) and o.type=='MESH')
def dump(name,d):
 (wd/(name+'.json')).write_text(json.dumps(d,ensure_ascii=False),encoding='utf8')
def getjs(p):return json.loads(Path(p+'.json').read_text(encoding='utf-8-sig'))

import hashlib
assignments=sys.argv[sys.argv.index('--')+1:]
tag,sz,ns,*times=assignments[assignments.index('render')+1:]
final=tag.startswith('final')
assert s.cycles.samples==32 and not s.cycles.use_adaptive_sampling and s.cycles.device=='GPU'
assert s.cycles.volume_bounces>=2 and s.cycles.max_bounces>=8 and s.render.use_compositing and s.use_nodes and s.render.fps==30
assert len([o for o in s.objects if o.name.startswith('Pack |') and not o.hide_render])>=6
assert any(n.type=='TEX_ENVIRONMENT' and n.image and n.image.packed_file for n in s.world.node_tree.nodes)
assert any(m.get('R261_glass') for m in D.materials)
assert abs(s.view_settings.exposure-.048)<.0001
if final:assert int(sz)==1920 and int(ns)==32
prefs=bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type='OPTIX';prefs.get_devices()
for dev in prefs.devices:
    dev.use=(dev.type=='OPTIX' and '4090' in dev.name)
    if dev.use:print('BACKEND',dev.type,dev.name,flush=True)
assert any(d.use for d in prefs.devices)
s.render.threads_mode='FIXED';s.render.threads=4
s.render.use_persistent_data=True
s.cycles.denoising_use_gpu=True
s.render.resolution_x=int(sz);s.render.resolution_y=round(int(sz)*9/16);s.cycles.samples=int(ns)
s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG';s.render.image_settings.color_depth='16' if final else '8';s.render.image_settings.color_mode='RGB'
if final:assert s.render.use_motion_blur and s.render.resolution_y==1080
print('PROFILE',s.cycles.samples,s.cycles.max_bounces,s.cycles.volume_bounces,s.view_settings.exposure,s.render.motion_blur_shutter,s.render.resolution_x,s.render.resolution_y,flush=True)
out=wd/tag;out.mkdir(exist_ok=True)
plan=getjs('../after_rain_r261/plan')
s.frame_start=0;s.frame_end=1800
for marker in list(s.timeline_markers):s.timeline_markers.remove(marker)
d=bpy.data.cameras.new('R262 | Proof');c=bpy.data.objects.new('R262 | Proof',d)
d.clip_start=.25;d.clip_end=18000
s.collection.objects.link(c);s.camera=c
def render_key(sec):
    sec=int(sec)
    path=out/f'{sec:02d}s.png'
    if path.exists():
        print('EXISTS',sec,flush=True);return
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
    s.camera=c;s.frame_set(scene_frame)
    assert s.camera==c and abs(c.data.lens-entry['poses'][1][2])<.001
    fn=path.with_suffix('.part.png')
    s.render.filepath=str(fn)
    print('START',sec,scene_frame,s.camera.name,tuple(s.camera.location),s.camera.data.lens,s.view_settings.exposure,flush=True)
    tic=time.monotonic()
    bpy.ops.render.render(write_still=True)
    assert fn.stat().st_size>60000
    fn.replace(path)
    print('DONE',sec,round(time.monotonic()-tic,1),hashlib.sha256(path.read_bytes()).hexdigest(),flush=True)
for num in times:
    if (wd/'pause').is_file():break
    render_key(num)
print('COMPLETE',flush=True)
