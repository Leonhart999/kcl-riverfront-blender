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

step('camera_track')
for f in (451,531,601,712,713,1621):
 s.frame_set(f);print('TRACK',f,s.camera.name,xyz(s.camera.location),s.camera.data.lens,flush=True)

