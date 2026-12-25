# White-model GPU renders for the R262 / R263 comparison. Run on either file, never saves:
#   blender -b <file> -P renders/somerset_r263/clay.py -- clay <tag> [views...]
# Views: top (orthographic plan, north up), p5 (P5 camera solve), p4 (P4 reverse view). Output: renders/somerset_r263/clay/<tag>_<view>.png
import bpy,os,sys,ctypes,json,time,math
from mathutils import Vector,Matrix
from pathlib import Path
wd=Path(__file__).resolve().parent
D=bpy.data;s=bpy.context.scene
assert bpy.app.background
args=sys.argv[sys.argv.index('--')+1:];args=args[args.index('clay')+1:]
tag,views=args[0],args[1:] or ['top','p5','p4']
expect={'r262':'KCL_Riverfront_dotR262_After_Rain.blend','r263':'KCL_Riverfront_dotR263_Somerset_Plan.blend'}[tag]
assert Path(D.filepath).name==expect,(D.filepath,expect)
_save=bpy.ops.wm.save_mainfile
def _nosave(*a,**k):raise RuntimeError('clay.py never saves')
bpy.ops.wm.save_mainfile=_nosave
if os.name=='nt':   # same low CPU / GPU scheduling priority as after_rain_r262/render.py
 k=ctypes.WinDLL('kernel32');k.GetCurrentProcess.restype=ctypes.c_void_p;pid=ctypes.c_void_p(k.GetCurrentProcess())
 assert k.SetPriorityClass(pid,0x40)
 gdi=ctypes.WinDLL('gdi32');assert gdi.D3DKMTSetProcessSchedulingPriorityClass(pid,0)==0
prefs=bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type='OPTIX';prefs.get_devices()
for dev in prefs.devices:dev.use=(dev.type=='OPTIX' and '4090' in dev.name)
assert any(d.use for d in prefs.devices)
s.render.engine='CYCLES';s.cycles.device='GPU';s.render.threads_mode='FIXED';s.render.threads=4
s.render.use_persistent_data=True
s.cycles.samples=48;s.cycles.use_adaptive_sampling=False;s.cycles.use_denoising=True;s.cycles.denoising_use_gpu=True
s.cycles.max_bounces=4;s.cycles.diffuse_bounces=2;s.cycles.glossy_bounces=1;s.cycles.transmission_bounces=1;s.cycles.volume_bounces=0
s.render.use_motion_blur=False;s.render.use_compositing=False;s.render.film_transparent=False
s.view_settings.view_transform='AgX';s.view_settings.look='None';s.view_settings.exposure=0.;s.view_settings.gamma=1.
s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.image_settings.color_depth='8'
s.render.resolution_percentage=100
# Hide what is not architecture: people, sky packs, mist and volumes, and the scene lights (replaced by one sun).
def has_volume(o):
 for sl in o.material_slots:
    m=sl.material
    if m and m.use_nodes:
        for n in m.node_tree.nodes:
            if n.type=='OUTPUT_MATERIAL' and n.inputs['Volume'].is_linked:return True
 return False
hidden={'people':0,'sky':0,'volume':0,'light':0}
for o in s.objects:
 if o.hide_render:continue
 n=o.name
 if 'Passerby' in n or 'Ped ' in n:hidden['people']+=1;o.hide_render=True
 elif 'cloud' in n.lower() or 'Mist' in n or n.startswith('Pack |'):hidden['sky']+=1;o.hide_render=True
 elif o.type=='LIGHT':hidden['light']+=1;o.hide_render=True
 elif o.type in('MESH','CURVE','VOLUME') and (o.type=='VOLUME' or has_volume(o)):hidden['volume']+=1;o.hide_render=True
print('CLAY hidden',hidden,flush=True)
clay=D.materials.new('Clay | R263 review');clay.use_nodes=True
b=next(n for n in clay.node_tree.nodes if n.type=='BSDF_PRINCIPLED');b.inputs['Base Color'].default_value=(.72,.72,.70,1);b.inputs['Roughness'].default_value=.9
bpy.context.view_layer.material_override=clay
w=D.worlds.new('Clay sky');w.use_nodes=True;bg=next(n for n in w.node_tree.nodes if n.type=='BACKGROUND');bg.inputs['Color'].default_value=(.85,.88,.92,1);bg.inputs['Strength'].default_value=.9
s.world=w
sun=D.lights.new('Clay sun','SUN');sun.energy=2.6;sun.angle=math.radians(2.)
so=D.objects.new('Clay sun',sun);s.collection.objects.link(so)
so.rotation_euler=(math.radians(48),0,math.radians(-35))   # light from the south-west, 42 degrees up
for marker in list(s.timeline_markers):s.timeline_markers.remove(marker)   # markers bind the shot cameras (as in render.py)
cd=D.cameras.new('Clay cam');cam=D.objects.new('Clay cam',cd);s.collection.objects.link(cam);s.camera=cam
s.frame_set(451)
out=wd/'clay';out.mkdir(exist_ok=True)
TOP=(-112.,2.,-4.,148.)   # x0 x1 y0 y1 of the plan view
def setup(view):
 cd.shift_x=cd.shift_y=0.;cd.sensor_fit='HORIZONTAL';cd.sensor_width=36.
 if view=='top':
    x0,x1,y0,y1=TOP;cd.type='ORTHO';cd.ortho_scale=y1-y0;cd.sensor_fit='VERTICAL'
    s.render.resolution_x=round((x1-x0)*20);s.render.resolution_y=round((y1-y0)*20)
    cam.matrix_world=Matrix.Translation(((x0+x1)/2,(y0+y1)/2,250.));cd.clip_start=1.;cd.clip_end=400.
    return dict(view=view,box=TOP,px_per_m=20)
 c=json.loads((wd/'_work'/(view+'_cam.json')).read_text())
 R=Matrix(c['R']);M=R.to_4x4();M.translation=Vector(c['C']);cam.matrix_world=M
 cd.type='PERSP';cd.lens=c['f']*36./c['W'];cd.shift_y=c.get('shift_y',0.)
 s.render.resolution_x=c['W'];s.render.resolution_y=c['H']
 cd.clip_start=2.5 if view=='p5' else .5;cd.clip_end=6000.   # P5 eye sits 1.8 m behind the R262 south face
 return dict(view=view,C=c['C'],lens=cd.lens,shift_y=cd.shift_y,clip_start=cd.clip_start)
log={}
for v in views:
 info=setup(v);fn=out/f'{tag}_{v}.png';s.render.filepath=str(fn)
 assert s.camera==cam
 t=time.monotonic();bpy.ops.render.render(write_still=True);info['seconds']=round(time.monotonic()-t,1)
 assert fn.stat().st_size>50000;log[v]=info;print('CLAY done',tag,v,info,flush=True)
(out/f'{tag}_views.json').write_text(json.dumps(dict(hidden=hidden,views=log),indent=1),encoding='utf-8')
print('CLAY complete',flush=True)
