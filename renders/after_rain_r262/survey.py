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

t=time.time()
s.frame_set(1141)
allobjs=[o for o in s.objects if o.type=='MESH']
dump('objects',[summary(o) for o in allobjs])
print(len(allobjs),'obj',time.time()-t,flush=True)
p=next(i for i in D.scenes if i.name.startswith('R142 |'))
dump('pilot',[summary(o) for o in p.objects if o.type=='MESH'])
dump('materials',[m.name for m in D.materials]);dump('maps',[(im.name,list(im.size),bool(im.packed_file))for im in D.images])
def intersect(bb,ext):
 a,b,c,d,e,f=bb;x,y,z,w,lo,hi=ext
 return not (b<x or a>y or d<z or c>w or f<lo or e>hi)
def surface(region,box):
 data={}
 for o in allobjs:
    if o.hide_render or not o.visible_camera or o.name.startswith('Pack |') or not intersect(bounds(o),box):continue
    v=meshverts(o)
    if not len(v):continue
    x,y,z,w,lo,hi=box
    me=o.data
    cen=np.empty((len(me.polygons),3),np.float32)
    me.polygons.foreach_get('center',cen.ravel())
    M=np.array(o.matrix_world,dtype=np.float32)
    cen=cen@M[:3,:3].T+M[:3,3]
    mask=(cen[:,0]>x-5)&(cen[:,0]<y+5)&(cen[:,1]>z-5)&(cen[:,1]<w+5)&(cen[:,2]>lo-1)&(cen[:,2]<hi+1)
    a=np.empty(len(me.polygons),np.float32);me.polygons.foreach_get('area',a)
    area_scale=np.mean(np.abs(o.matrix_world.to_scale()))**2
    fs=[]
    for j in np.flatnonzero(mask&(a*area_scale>.18)):
        f=me.polygons[int(j)]
        pts=v[f.vertices[:],:]
        if len(pts)>140:continue
        fs.append([int(j),f.material_index,*np.round(pts,3).tolist()])
    if fs:data[o.name]=fs
 dump(region,data);print(region,len(data),sum(map(len,data.values())),time.time()-t,flush=True)
surface('palace',(-157,62,-8,157,11,60))
surface('embankment',(46,246,-134,146,-2,75))
surface('strand',(-75,131,145,230,19,61))
print('done')

