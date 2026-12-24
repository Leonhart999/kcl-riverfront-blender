import bpy,sys,os,ctypes,hashlib,time
from pathlib import Path
wd=Path(__file__).resolve().parent
def run_module(name):
 f=wd/(name+'.py')
 exec(compile(f.read_text(encoding='utf-8-sig'),str(f),'exec'),globals())
assert Path(bpy.data.filepath).name=='KCL_Riverfront_dotR261_Golden_Glass.blend'
t0=time.time()
run_module('common')
args=sys.argv[sys.argv.index('--')+1:]
s.frame_set(451)
baseline=(s.render.resolution_x,s.render.resolution_y,s.cycles.samples,s.cycles.max_bounces,s.cycles.volume_bounces,s.view_settings.exposure,s.world.name)
assert baseline[:3]==(1920,1080,32)
def step(name):
 log('start',name,round(time.time()-t0,1))
 run_module(name);flush()
 bpy.context.view_layer.update()
for name in ['palette','wings','returns','courtyard','riverside','distance','neighbourhood','camera_track']:
 if (wd/(name+'.py')).exists():step(name)
 if name in args:break
log('TOTALS',stats,'ELAPSED',round(time.time()-t0,2))
if 'test' in args:sys.exit(0)
assert (s.render.resolution_x,s.render.resolution_y,s.cycles.samples,s.cycles.max_bounces,s.cycles.volume_bounces,s.view_settings.exposure,s.world.name)==baseline
dump('build_stats',{'baseline':baseline,'counts':dict(stats),'objects':len(s.objects),'elapsed':time.time()-t0})
if 'save' in args:
 bpy.context.preferences.filepaths.save_version=0
 out=wd.parents[1]/'versions/KCL_Riverfront_dotR262_After_Rain.blend'
 if out.exists():assert 'replace262' in args
 s['R262_review']='After Rain, 00:38 00:40 00:41 00:54 00:57 • renders/after_rain_r262'
 info=D.texts.new('R262 • 关键帧与工程说明.txt')
 info.write("""KCL  ·  AFTER RAIN    /    R262
伦敦河岸    萨默塞特宫与片尾远景

时间线 1–1800，30 fps，14 个剪辑段。原 R261 采用的五个对照机位已保留。
38 s   1141     两翼屋谷与喷泉庭院
40 s   1201     北入口、中轴与下沉采光井
41 s   1231     南穹顶、宫殿与 KCL 内院
54 s   1621     河岸、码头与楼群
57 s   1711     金色幕墙、远景与天空

Cycles GPU  ·  1920 × 1080  ·  固定 32 采样  ·  8 次总反弹  ·  2 次体积反弹
保留 R261 Golden Glass 的 HDRI、夕阳、云、体积、曝光和后期。画面无文字。
材质源自工程已有实拍材质与新建着色器。屋顶、井槽、远楼和街道陈设按镜头比例补建，尺寸含推定。
常态雨后庭院，喷头停喷。参考图中的白色临时棚未加入。远景楼群作轮廓表达。
请从 renders/after_rain_r262 查看原图、对比页、脚本与核验记录。原文件未覆盖。
""")
 s['R262_source_sha256']='9581db28d4a28f71fb3ef480d2db3745b5700494372761c9c1d24aab7b657c8e'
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
if 'render' in args:
 run_module('native' if 'native' in args else 'render')

