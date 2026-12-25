# R263 Somerset plan repair. Opens the R262 After Rain file read-only and saves a new version.
# blender -b versions/KCL_Riverfront_dotR262_After_Rain.blend --python-exit-code 1 -P renders/somerset_r263/build.py -- [test|save]
import bpy,sys,os,time,json,hashlib
from pathlib import Path
here=Path(__file__).resolve().parent
lib=here.parent/'after_rain_r262'
def run_lib(name,subs=(),strip=()):
 f=lib/(name+'.py');src=f.read_text(encoding='utf-8-sig')
 for a,b in subs:
    assert a in src,(name,a)
    src=src.replace(a,b)
 for line in strip:
    assert src.count(line)==1,(name,line)
    src=src.replace(line,'')
 exec(compile(src,str(f),'exec'),globals())
def run_module(name):
 f=here/(name+'.py')
 exec(compile(f.read_text(encoding='utf-8-sig'),str(f),'exec'),globals())
assert Path(bpy.data.filepath).name=='KCL_Riverfront_dotR262_After_Rain.blend'
t0=time.time()
args=sys.argv[sys.argv.index('--')+1:]
run_lib('common',[("'R262 | After Rain • Somerset & skyline'","'R263 | Somerset plan repair'"),("'R262 | '","'R263 | '"),("print('R262'","print('R263'"),("Random(262)","Random(263)")])
assert top.name.startswith('R263 |')
s.frame_set(451)
def fingerprint():
 d={}
 for o in s.objects:
    if o.type in ('CAMERA','LIGHT'):
        r=[round(v,4) for row in o.matrix_world for v in row]
        if o.type=='CAMERA':c=o.data;r+=[c.lens,c.sensor_width,c.shift_x,c.shift_y,c.clip_start,c.clip_end,c.dof.use_dof,c.dof.aperture_fstop]
        else:l=o.data;r+=[l.type,round(l.energy,4),*[round(v,4) for v in l.color]]
        ad=o.animation_data
        if ad and ad.action:r+=[ad.action.name]+[(fc.data_path,fc.array_index,len(fc.keyframe_points),round(sum(k.co[1] for k in fc.keyframe_points),4)) for fc in ad.action.fcurves]
        d[o.name]=r
 d['_markers']=[(m.name,m.frame,m.camera.name if m.camera else '') for m in s.timeline_markers]
 d['_scene']=[s.frame_start,s.frame_end,s.render.fps,s.camera.name,s.world.name]
 return hashlib.sha256(json.dumps(d,sort_keys=True,default=str).encode()).hexdigest(),len(d)
baseline=(s.render.resolution_x,s.render.resolution_y,s.cycles.samples,s.cycles.max_bounces,s.cycles.volume_bounces,s.view_settings.exposure,s.world.name,s.render.use_motion_blur,s.cycles.device)
assert baseline[:3]==(1920,1080,32)
fp0=fingerprint()
log('BASELINE',baseline,'FINGERPRINT',fp0)
run_module('palette')
run_lib('wings')
run_lib('returns',strip=['wing(-1);wing(1)\n','north();south();kcl()'])
run_lib('courtyard',strip=['landing();inner()\n','\nmews()'])
run_module('plan')
def step(name):
 log('start',name,round(time.time()-t0,1))
 run_module(name);flush()
 bpy.context.view_layer.update()
for name in ['retire','shells','east_west','south','court','north','doors']:
 step(name)
 if name in args:break
s.frame_set(451)
log('TOTALS',dict(stats),'ELAPSED',round(time.time()-t0,2))
assert (s.render.resolution_x,s.render.resolution_y,s.cycles.samples,s.cycles.max_bounces,s.cycles.volume_bounces,s.view_settings.exposure,s.world.name,s.render.use_motion_blur,s.cycles.device)==baseline
fp1=fingerprint();assert fp1==fp0,(fp0,fp1)
dump('build_stats',{'baseline':baseline,'fingerprint':fp0,'counts':dict(stats),'objects':len(s.objects),'elapsed':time.time()-t0,'test':'test' in args})
dump('changes',changes)
if 'check' in args:
 assert 'save' not in args
 run_module('check')
if 'test' in args:sys.exit(0)
if 'save' in args:
 bpy.context.preferences.filepaths.save_version=0
 out=here.parents[1]/'versions/KCL_Riverfront_dotR263_Somerset_Plan.blend'
 assert not out.exists(),out
 s['R263_review']='Somerset plan repair • renders/somerset_r263'
 s['R263_source']='KCL_Riverfront_dotR262_After_Rain.blend sha256 06d3e99610a8c81965053b4df5e13303215cac61d7dd5762ff198692b6e1f5ae'
 info=D.texts.new('R263 • Somerset 平面修正说明.txt')
 info.write((here/'info.txt').read_text(encoding='utf-8'))
 for a in bpy.context.screen.areas if bpy.context.screen else []:
    if a.type=='VIEW_3D':
        view=a.spaces.active;view.overlay.show_overlays=False;view.shading.type='SOLID'
        view.camera=s.camera
        view.region_3d.view_perspective='CAMERA';view.region_3d.view_camera_zoom=1.1
        view.clip_end=18000.
 for ob in bpy.context.selected_objects:ob.select_set(False)
 bpy.context.view_layer.objects.active=s.camera
 log('External missing',[(img.name, img.filepath[:55]) for img in D.images if img.users and img.source=='FILE' and not img.packed_file and not Path(bpy.path.abspath(img.filepath)).is_file()][:5])
 bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True,relative_remap=True)
 log('SAVED',out,out.stat().st_size)
