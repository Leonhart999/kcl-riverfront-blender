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

from mathutils.bvhtree import BVHTree
s.frame_set(451);dg=bpy.context.evaluated_depsgraph_get()
def grid(objects,xs,ys):
 bank=[]
 for o in objects:
    if o.hide_render or o.type!='MESH' or not o.visible_camera:continue
    a,b,c,d,e,f=bounds(o)
    if a>max(xs) or b<min(xs) or c>max(ys) or d<min(ys) or f<3:continue
    if 'cloud' in o.name.lower() or 'Mist' in o.name or o.name.startswith('Pack |'):continue
    bank.append((o.name,o.matrix_world.copy(),o.matrix_world.inverted(),BVHTree.FromObject(o,dg) if o.name in s.objects else BVHTree.FromPolygons([p.co for p in o.data.vertices],[f.vertices[:] for f in o.data.polygons])))
 def level(x,y):
    p=Vector((x,y,80));H=[]
    for n,m,q,bv in bank:
        h,_,_,d=bv.ray_cast(q@p,q.to_3x3()@Vector((0,0,-1)))
        if h:H.append((round((m@h).z,3),n))
    return sorted(H,reverse=True)[:3]
 table=[]
 for y in ys:table.append([level(x,y) for x in xs])
 return [xs,ys,table]

poses=getjs('../after_rain_r261/plan')
table={}
for t,xrange,yrange in [(0,range(890,1920,18), range(260,983,15)),(54,range(1534,1920,14),range(352,726,16)),(57,range(645,892,11),range(651,892,9))]:
    origin,rot,lens,xx,yy,sw,*rest=poses[str(t)]['poses'][1]
    R=Euler(rot).to_matrix();O=Vector(origin)
    r=[]
    for y in yrange:
        for x in xrange:
            direction=R@Vector((((x-960)/1920+xx)*sw/lens,((540-y)/1920+yy)*sw/lens,-1))
            P=O.copy()
            for j in range(16):
                ok,p,n,k,o,m=s.ray_cast(dg,P,direction,distance=6500)
                if not ok:break
                if o.hide_render or not o.visible_camera or 'cloud' in o.name.lower() or o.name.startswith(('Pack |','Volume','CWU |')):
                    P=p+direction*.035;continue
                r.append([x,y,*[round(i,2) for i in p],o.name,k]);break
    table[t]=r
    print(t,len(r),flush=True)
dump('hits2',table)
for o in s.objects:
 if o.name.startswith('CityLife | Bus 0'):print(o.name,xyz(o.location) if False else tuple(o.location),o.animation_data is not None,o.parent,flush=True)

