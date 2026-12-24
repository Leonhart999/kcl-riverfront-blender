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

# R262. Blender 4.3.2. All positions in the horizontal coordinates of the London model.
import bmesh
from collections import Counter
rng=random.Random(262)
stats=Counter()
X,Y,Z=Vector((1,0,0)),Vector((0,1,0)),Vector((0,0,1))
def pt(*v):return Vector(v)
def xyz(p):return tuple(round(v,3) for v in p)
def avg(vs):return sum(vs,Vector())/len(vs)
def along(a,b):return (b-a).normalized()
def up(p,h):return pt(p.x,p.y,h)
def verts(o,f):return [o.matrix_world@o.data.vertices[j].co for j in f.vertices]
def log(*a):print('R262',*a,flush=True)
def active(name):return next(o for o in s.objects if o.name==name)
def city(num):return ctx('10 London | '+str(num)+' ')
def bs(m):return next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
def solid(name,rgb,rough=.65,metal=0):
 m=D.materials.new('R262 | '+name)
 m.use_nodes=True;m.diffuse_color=(*rgb,1)
 q=bs(m);q.inputs[0].default_value=m.diffuse_color;q.inputs['Roughness'].default_value=rough;q.inputs['Metallic'].default_value=metal
 return m
def mat(n):return D.materials['R259 | '+n]
def m60(n):return D.materials['R260 | '+n]
def agroup(n):
 global group
 group=n
def coll(n):
 if n not in groups:
    groups[n]=D.collections.new('R262 | '+n)
    top.children.link(groups[n])
 return groups[n]
def attach(o,n=None):
 coll((n or group).split(' / ')[0]).objects.link(o)
 return o
def pilot(prefix):
 ob=next(o for o in next(sc for sc in D.scenes if sc.name.startswith('R142 |')).objects if o.name.startswith(prefix) and o.type=='MESH')
 ob2=ob.copy();ob2.name='R262 | '+ob.name;ob2.data=ob.data.copy();ob2.hide_render=False;ob2.hide_viewport=False
 ob2.matrix_world=ob.matrix_world.copy();attach(ob2)
 stats['adapted R142 site records']+=1
 return ob2
def instance(o,p,sz,angle,n):
 bb=originals.setdefault(o.name,bounds(o))
 q=o.copy();q.animation_data_clear();q.name='R262 | '+n
 q.parent=None
 center=pt((bb[0]+bb[1])*.5,(bb[2]+bb[3])*.5,bb[4])
 q.matrix_world=Matrix.Translation(p)@Matrix.Rotation(angle,4,'Z')@Matrix.Scale(sz,4)@Matrix.Translation(-center)@o.matrix_world
 q.hide_render=False;q.hide_viewport=False
 return attach(q)
def people(points):
 src=[o for o in s.objects if o.name.startswith('CityLife | Ped ') and o.type=='MESH' and not o.hide_render and not o.parent and 1.5<o.dimensions.z<2]
 if not src:src=[o for o in s.objects if o.name.startswith('CityLife | Ped ') and o.type=='MESH']
 for p in points:
    instance(rng.choice(src),pt(*p[:3]),rng.uniform(.94,1.045),rng.random()*tau if len(p)==3 else p[3],'Passerby')
    stats['figures']+=1
def slot(o,m):
 a=o.data.materials
 if m.name not in a:a.append(m)
 return a.find(m.name)
def assign(o,f,m):f.material_index=slot(o,m)
def mn(o,f):
 m=o.data.materials[f.material_index] if len(o.data.materials) else None
 return m.name if m else ''
def hide(o):
 if len(o.users_scene)>1:
    for c in list(o.users_collection):
        if c==s.collection or c in list(s.collection.children_recursive):
            # Preserve other scenes that share geometry. The source file is read only.
            if len([sc for sc in D.scenes if c==sc.collection or c in list(sc.collection.children_recursive)])>1:continue
            c.objects.unlink(o)
    if o.name in s.objects:o.hide_render=True
 else:o.hide_render=True
 stats['old elements retired']+=1
def ensure(o):
 if o.data.users>1:o.data=o.data.copy()
def cut(o,regions,remove=True):
 # Cut through each stratum at the courtyard boundary, preserving interpolation and source UVs.
 ensure(o);bm=bmesh.new();bm.from_mesh(o.data)
 M=o.matrix_world.copy();bm.transform(M)
 for boxr in regions:
    x1,x2,y1,y2,z1,z2=boxr
    def inside(p):return x1-.0001<p.x<x2+.0001 and y1-.0001<p.y<y2+.0001 and z1-.0001<p.z<z2+.0001
    def spans(f):
        v=[a.co for a in f.verts]
        return min(t.x for t in v)<x2+.002 and max(t.x for t in v)>x1-.002 and min(t.y for t in v)<y2+.002 and max(t.y for t in v)>y1-.002 and min(t.z for t in v)<z2+.002 and max(t.z for t in v)>z1-.002
    hot=[f for f in bm.faces if spans(f)]
    for axis,v in [(0,x1),(0,x2),(1,y1),(1,y2)]:
        n=[X,Y,Z][axis]
        fs=[f for f in hot if f.is_valid and min(a.co[axis] for a in f.verts)<v-.00001 and max(a.co[axis] for a in f.verts)>v+.00001]
        if not fs:continue
        ee={e for f in fs for e in f.edges}
        rr=bmesh.ops.bisect_plane(bm,geom=fs+list(ee)+list({j for e in ee for j in e.verts}),dist=.000006,plane_co=n*v,plane_no=n)
        hot=list(set(f for f in hot if f.is_valid)|{f for f in rr['geom'] if isinstance(f,bmesh.types.BMFace) and f.is_valid})
    dead=[f for f in hot if f.is_valid and inside(f.calc_center_median())]
    if remove:
        bmesh.ops.delete(bm,geom=dead,context='FACES')
        stats['cut surfaces']+=len(dead)
 bm.transform(M.inverted());bm.normal_update();bm.to_mesh(o.data);bm.free();o.data.update()
def putface(m,vs,fs):
 vv,ff,mm,mi=bags.setdefault(group,([],[],[],[]))
 if m not in mm:mm.append(m)
 start=len(vv);idx=mm.index(m)
 vv.extend(tuple(p) for p in vs)
 for f in fs:
    ff.append(tuple(i+start for i in f));mi.append(idx)
def face(m,pts):putface(m,pts,[range(len(pts))])
def topface(m,pts):
 if (pts[1]-pts[0]).cross(pts[2]-pts[0]).z<0:pts=pts[::-1]
 face(m,pts)
bf=[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
def box(m,c,a,b,l,w,h):
 if min(l,w,h)<=.0001:return
 i=a*(l*.5);j=b*(w*.5);k=a.cross(b).normalized()*(h*.5)
 vs=[c-i-j-k,c+i-j-k,c+i+j-k,c-i+j-k,c-i-j+k,c+i-j+k,c+i+j+k,c-i+j+k]
 putface(m,vs,bf)
def block(m,x,y,z,l,w,h):
 box(m,pt(x,y,z),X,Y,l,w,h)
def slab(m,x0,x1,y0,y1,z,h=.08):
 block(m,(x0+x1)*.5,(y0+y1)*.5,z-h*.5,abs(x1-x0),abs(y1-y0),h)
def rect(m,x0,x1,y0,y1,z):
 face(m,[pt(x0,y0,z),pt(x1,y0,z),pt(x1,y1,z),pt(x0,y1,z)])
def bar(m,p,q,r,h=None):
 if (q-p).length<.001:return
 a=along(p,q);b=(Z if abs(a.z)<.99 else X).cross(a).normalized()
 box(m,(p+q)*.5,a,b,(q-p).length,r,h or r)
strip=bar
def boxring(m,c,a,l,w,h,t):
 b=Z.cross(a)
 for j in [-1,1]:
    box(m,c+j*b*w/2,a,b,l+t,t,h)
    box(m,c+j*a*l/2,a,b,t,w-t,h)
def polyrod(m,p,q,r,k=8,r2=None):
 if (q-p).length<.0001:return
 a=along(p,q);b=(Z if abs(a.z)<.95 else X).cross(a).normalized();c=a.cross(b)
 dirs=[b*cos(tau*j/k)+c*sin(tau*j/k) for j in range(k)]
 vs=[p+d*r for d in dirs]+[q+d*(r2 if r2!=None else r) for d in dirs]
 putface(m,vs,[(j,(j+1)%k,(j+1)%k+k,j+k) for j in range(k)]+[tuple(reversed(range(k))),tuple(range(k,k*2))])
def panel(m,c,a,w,h):
 t=a*w/2;j=Z*h/2
 face(m,[c-t-j,c+t-j,c+t+j,c-t+j])
def uvpatch(me,faces=None):
 layer=me.uv_layers.get('Temple metres') or me.uv_layers.new(name='Temple metres')
 coords=np.empty((len(me.vertices),3),np.float32)
 me.vertices.foreach_get('co',coords.ravel())
 n=np.empty((len(me.polygons),3),np.float32)
 me.polygons.foreach_get('normal',n.ravel())
 a=np.column_stack((-n[:,1],n[:,0],np.zeros(len(n),np.float32)))
 flat=np.abs(n[:,2])>.999
 a[flat]=[1,0,0]
 a/=np.maximum(.0001,np.linalg.norm(a,axis=1))[:,None]
 b=np.cross(n,a)
 loopids=np.empty(len(me.loops),np.int32)
 me.loops.foreach_get('vertex_index',loopids)
 sizes=np.empty(len(me.polygons),np.int32)
 me.polygons.foreach_get('loop_total',sizes)
 ps=coords[loopids]
 uv=np.column_stack([np.sum(ps*np.repeat(t,sizes,0),axis=1) for t in [a,b]])
 layer.data.foreach_set('uv',uv.astype(np.float32).ravel())
 return layer
def flush():
 for name,(vv,ff,mm,mi) in list(bags.items()):
    me=D.meshes.new('R262 | '+name)
    me.from_pydata(vv,[],ff);me.update()
    for m in mm:me.materials.append(m)
    me.polygons.foreach_set('material_index',np.asarray(mi,dtype=np.int32))
    if me.validate(verbose=False,clean_customdata=False):log('Cleaned',name)
    if any(m.get('r262_uv') or m.name.startswith(('R259 |','R260 |','R261 |')) for m in mm):uvpatch(me)
    o=D.objects.new('R262 | '+name,me);attach(o,name)
    stats['new faces']+=len(me.polygons);stats['geometry batches']+=1
    log(name,len(me.polygons))
    del bags[name]
groups={};originals={};stats=Counter();bags={}
top=D.collections.new('R262 | After Rain • Somerset & skyline')
s.collection.children.link(top)

class Shader:
    def __init__(self,m):
        self.t=m.node_tree;self.m=m;self.i=0;self.x=0
        if m!=s.world:
            self.shader=bs(m)
            self.x=self.shader.location.x-2080
    def new(self,id,label=''):
        n=self.t.nodes.new('ShaderNode'+id)
        n.location=(self.x+(self.i//6)*208,-980-300*(self.i%6));self.i+=1
        if label:n.label=label
        return n
    def put(self,n,ix,b):
        a=n.inputs[ix]
        if isinstance(b,bpy.types.NodeSocket):self.t.links.new(b,a)
        else:
            if a.type=='RGBA' and len(b)==3:b=(*b,1)
            a.default_value=b
        return n
    def old(self,id):
        a=self.shader.inputs[id]
        if a.is_linked:return a.links[0].from_socket
        return tuple(a.default_value) if a.type=='RGBA' else a.default_value
    def set(self,ix,v):self.put(self.shader,ix,v)
    def math(self,op,a,b=0.):
        n=self.new('Math');n.operation=op;self.put(n,0,a);self.put(n,1,b)
        return n.outputs[0]
    def vec(self,op,a,b=None):
        n=self.new('VectorMath');n.operation=op;self.put(n,0,a)
        if b!=None:self.put(n,3 if op=='SCALE' else 1,b)
        return n.outputs[1 if op in ('DOT_PRODUCT','LENGTH') else 0]
    def mix(self,w,a,b,mode='MIX',label=''):
        n=self.new('MixRGB',label);n.blend_type=mode
        for i,j in enumerate([w,a,b]):self.put(n,i,j)
        return n.outputs[0]
    def span(self,val,a,b,c,d,label=''):
        n=self.new('MapRange',label);n.clamp=True
        for i,j in enumerate([val,a,b,c,d]):self.put(n,i,j)
        return n.outputs[0]
    def noise(self,p,k,d=3,label=''):
        n=self.new('TexNoise',label)
        self.put(n,0,p);self.put(n,'Scale',k);self.put(n,'Detail',d)
        return n.outputs[0]
    def mul(self,a,b):return self.math('MULTIPLY',a,b)
    def add(self,a,b):return self.math('ADD',a,b)
    def split(self,p):return self.put(self.new('SeparateXYZ'),0,p).outputs
    def combine(self,x,y,z):
        n=self.new('CombineXYZ')
        for i,t in enumerate([x,y,z]):self.put(n,i,t)
        return n.outputs[0]
    def bump(self,height,strength,dist,radius=0):
        a=self.shader.inputs['Normal']
        base=a.links[0].from_socket if a.is_linked else None
        if radius:
            n=self.new('Bevel','Soft arrises');n.samples=3;self.put(n,'Radius',radius)
            if base:self.put(n,'Normal',base)
            base=n.outputs[0]
        n=self.new('Bump','Surface relief')
        if base:self.put(n,'Normal',base)
        self.put(n,'Height',height);self.put(n,'Strength',strength);self.put(n,'Distance',dist)
        self.set('Normal',n.outputs[0])
def pot(c,r,h):
    ring=None
    for z,k,m in [(0,1.23,lime),(.08,1.06,lime),(h-.10,.87,clay),(h-.085,1.03,clay),(h,1.03,clay),(h,.71,clay),(h-.15,.71,black)]:
        vs=[c+Z*z+pt(cos(i*pi/6)*k*r,sin(i*pi/6)*k*r,0) for i in range(12)]
        if ring:
            for i in range(12):face(m,[ring[i-1],ring[i],vs[i],vs[i-1]])
        ring=vs
    face(black,ring)
def stack(c,a,h,n=3,red=True):
    b=Z.cross(a);l=n*.42+.16
    box(brick if red else buff,c+Z*h*.5,a,b,l,.71,h)
    for dz,ex,dh,m in [(-.39,.07,.1,brick if red else lime),(-.22,.13,.09,brick),(-.068,.21,.145,lime),(.017,.05,.04,lead)]:
        box(m,c+Z*(h+dz),a,b,l+ex,.71+ex,dh)
    for i in range(n):pot(c+Z*(h+.032)+a*((i-(n-1)*.5)*.42),.142,rng.uniform(.48,.73))
def window(c,a,w,h,cream=True,far=False):
    b=Z.cross(a)
    def part(m,x,z,dep,l,height,thick):box(m,c+a*x+Z*z-b*dep,a,b,l,thick,height)
    frame=sash if cream else brown
    part(dull,0,0,.012,w+.15,h+.17,.07)
    part(rng.choice([glass,pane,dull,pane,light]),0,0,.06,w,h,.04)
    part(lime,0,-h*.5-.08,.125,w+.34,.154,.35)
    part(lime if cream else brick,0,h*.5+.105,.07,w+.32,.18,.20)
    if far:
        part(sash,0,.025,.102,w,.09,.065);return
    for i in [-1,1]:
        part(frame,i*(w*.5-.031),0,.091,.064,h,.067)
        part(frame,0,i*(h*.5-.03),.091,w,.06,.067)
    part(frame,0,.035,.11,w,.078,.063)
    part(frame,0,0,.098,.039,h,.042)
    if w>1.33:
        for z in [-.25,.25]:part(frame,0,h*z,.098,w,.036,.041)
def dormer(c,a,w,h,d,cream=True):
    b=Z.cross(a);w2=w*.5
    box(lead,c+b*(d*.5)+Z*(h*.5),a,b,w,d,h)
    window(c+Z*(h*.488),a,w-.36,h-.31,cream)
    top=c+Z*h
    for f in [-.08,d]:
        q=top+b*f;face(cap,[q-a*w2,q+a*w2,q+Z*w*.31])
    for sign in [-1,1]:
        e=top+a*(w2+.13)*sign-b*.19
        r=top-b*.19+Z*w*.33
        face(slate2,[e,e+b*(d+.24),r+b*(d+.24),r] if sign>0 else [e,r,r+b*(d+.24),e+b*(d+.24)])
        bar(lime if cream else cap,e,r,.094)
        bar(iron,e,e+b*(d+.22),.09)
    bar(cap,r,r+b*(d+.23),.078)
    bar(lime if cream else iron,top-a*(w2+.1)-b*.14,top+a*(w2+.1)-b*.14,.119)
def hip(c,a,l,w,h,m=m60("Welsh | blue black"),hiprun=None,details=True):
    b=Z.cross(a);run=min(l*.42,hiprun or w*.5)
    ps=[c+a*x*l*.5+b*y*w*.5 for x,y in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    r=c+Z*h-a*(l*.5-run);q=c+Z*h+a*(l*.5-run)
    for f in [[ps[0],ps[1],q,r],[ps[1],ps[2],q],[ps[2],ps[3],r,q],[ps[3],ps[0],r]]:face(m,f)
    if not details:return
    bar(cap,r,q,.117)
    for j,t in enumerate([r,q,q,r]):
        bar(cap,ps[j],t,.086)
        bar(iron,ps[j-1],ps[j],.12)
def lantern(c,a,l,w,h):
    b=Z.cross(a)
    box(lead,c+Z*.14,a,b,l+.2,w+.21,.35)
    top=c+Z*(h+.3)
    count=max(3,round(l/.64))
    for side in (-1,1):
        e=c+Z*.32+b*w*.5*side
        for j in range(count):
            t=a*l*(j/count-.5);t2=t+a*l/count
            f=[e+t,e+t2,top+t2,top+t]
            face(glass if j%4 else pane,f if side<0 else f[::-1])
            bar(iron,e+t,top+t,.059)
        bar(iron,e+a*l*.5,top+a*l*.5,.073)
        bar(iron,e-a*l*.5,e+a*l*.5,.087)
        q=c+a*l*.5*side+Z*.302
        face(pane,[q-b*w*.5,q+b*w*.5,q+Z*h])
        bar(iron,q,q+Z*h,.082)
    bar(cap,top-a*l*.5,top+a*l*.5,.123)
