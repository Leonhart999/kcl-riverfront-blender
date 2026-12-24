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
    if 'cloud' in o.name.lower() or o.name.startswith('Pack |'):continue
    bank.append((o.name,o.matrix_world.copy(),o.matrix_world.inverted(),BVHTree.FromObject(o,dg) if o.name in s.objects else BVHTree.FromPolygons([p.co for p in o.data.vertices],[f.vertices[:] for f in o.data.polygons])))
 def level(x,y):
    p=Vector((x,y,80));H=[]
    for n,m,q,bv in bank:
        h,_,_,d=bv.ray_cast(q@p,q.to_3x3()@Vector((0,0,-1)))
        if h:H.append((round((m@h).z,3),n[:21]))
    return sorted(H,reverse=True)[:3]
 table=[]
 for y in ys:table.append([level(x,y) for x in xs])
 return [xs,ys,table]
pil=next(sc for sc in D.scenes if sc.name.startswith('R142 |'))
xs=[-81,-79,-76,-70,-67,-65,-63,-61,-59,-57,-55,-53,-51,-49,-47,-45,-43,-41,-39,-37,-35,-33]
ys=[25,29,32,46,60,84,90,92,93,94,95,96,97,98,99,100,101,102,104,107,110,112,115,118,120,122,124,126,130]
dump('pgrid',grid([o for o in pil.objects if o.name.startswith(('R138','R142','R133'))],xs,ys))
dump('main_grid',grid(s.objects,xs,ys))
dump('inner_grid',grid(s.objects,[-6,-4,-2,1,3,6,8,10,12,13,14,15,16,17,18,19],[22,26,32,37,41,45,51,54,57,59,62,65,70,75,78,82,85,90,95,99,104,109]))
print('OK')

