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

for m in s.timeline_markers:
 if not m.camera:continue
 o=m.camera
 print('MARKER',m.name,m.frame,o.name,o.parent,list(o.constraints),o.rotation_mode,o.data.dof.focus_object,flush=True)
 for part in [o,o.data]:
    if part.animation_data and part.animation_data.action:
        print([(f.data_path,len(f.keyframe_points)) for f in part.animation_data.action.fcurves])
print('s settings',s.frame_start,s.frame_end,s.frame_current,s.render.engine,s.render.resolution_percentage,s.render.image_settings.color_depth,s.render.image_settings.file_format,s.render.filepath)

