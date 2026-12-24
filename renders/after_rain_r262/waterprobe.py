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

s.frame_set(451)
def face_records(o,area=0):
 v=meshverts(o);q=[]
 for f in o.data.polygons:
    if f.area>=area:q.append([f.index,f.material_index,*v[f.vertices].astype(float).tolist()])
 return q
out={}
for prefix in ['04 River | launches','04 River | pontoons','CityLife | BargeDressing 0','Treed Embankment / iron','CityLife | Distant','R259c | Horizon','R260 | 08 | Sky']:
 for o in s.objects:
    if o.type=='MESH' and o.name.startswith(prefix):
        out[o.name]=face_records(o,25 if prefix.startswith(('CityLife | Dist','R259','R260')) else .52)
dump('boats',out)
out={}
for o in s.objects:
    if not o.name.startswith('10 London |') or o.hide_render or o.type!='MESH':continue
    a,b,c,d,e,f=bounds(o)
    if c<50 and b>0 and b<180:continue
    if f<19:continue
    out[o.name]=face_records(o,100)
dump('city',out)
print('OK',len(out))

