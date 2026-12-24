from pathlib import Path
import os,sys,time,collections
import bpy
from mathutils import Vector, Euler
import numpy as np
from math import pi,cos,sin
import random,json,math
from collections import Counter
D=bpy.data;s=bpy.context.scene
wd=Path(__file__).resolve().parent
assert 'dotR260_Courts.blend' in bpy.data.filepath
s.frame_set(451)
collection=D.collections.new('R261 | Courts | roofs and returns')
s.collection.children.link(collection)
stats=Counter()
def mat(name):return D.materials['R259 | '+name]
def bs(m):return next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
def solid(name,rgb,rough=.65,metal=0):
    m=D.materials.new('R261 | '+name)
    m.use_nodes=True;m.diffuse_color=(*rgb,1)
    q=bs(m);q.inputs[0].default_value=m.diffuse_color;q.inputs['Roughness'].default_value=rough;q.inputs['Metallic'].default_value=metal
    return m
G=D.objects.get
def obj(num):return next(o for o in s.objects if o.name.startswith('10 London | '+str(num)+' '))
def get(o):return next(k for k in s.objects if k.name.startswith(o) and k.type=='MESH')
def verts(o,f):return [o.matrix_world@o.data.vertices[j].co for j in f.vertices]
def avg(pts):return sum(pts,Vector())/len(pts)
def zset(p,h):return pt(p.x,p.y,h)
def along(p,q):return (q-p).normalized()
def boxring(m,c,a,l,w,h,t):
    b=Z.cross(a)
    for j in [-1,1]:
        box(m,c+j*b*w/2,a,b,l+t,t,h)
        box(m,c+j*a*l/2,a,b,t,w-t,h)
def strip(m,p,q,r,h=None):
    # True square section even on near-vertical edges.
    if (q-p).length<.004:return
    a=along(p,q);b=(Z if abs(a.z)<.985 else X).cross(a).normalized()
    box(m,(p+q)*.5,a,b,(q-p).length,r,h or r)
def polyrod(m,p,q,r,k=8,r2=None):
    a=along(p,q);b=(Z if abs(a.z)<.95 else X).cross(a).normalized();c=a.cross(b)
    dirs=[b*cos(2*pi*j/k)+c*sin(2*pi*j/k) for j in range(k)]
    A=[p+d*r for d in dirs];B=[q+d*(r2 if r2!=None else r) for d in dirs]
    for j in range(k):face(m,[A[j-1],A[j],B[j],B[j-1]])
    face(m,B);face(m,A[::-1])
def panel(m,c,a,w,h):
    t=a*w/2;j=Z*h/2
    face(m,[c-t-j,c+t-j,c+t+j,c-t+j])
X,Y,Z=Vector((1,0,0)),Vector((0,1,0)),Vector((0,0,1))
u=Vector((.991,.133,0)).normalized();v=Z.cross(u)
def pt(*xyz):return Vector(xyz)
bags={}
rng=random.Random(20261224)
group='Near'
def face(m,pts):
    vv,ff,mm,mi=bags.setdefault(group,([],[],[],[]))
    if m not in mm:mm.append(m)
    mi.append(mm.index(m));ff.append(tuple(range(len(vv),len(vv)+len(pts))));vv.extend(tuple(p) for p in pts)
def box(m,c,a,b,l,w,h):
    q=a.cross(b).normalized()
    vs=[c+a*(x*l*.5)+b*(y*w*.5)+q*(z*h*.5) for z in [-1,1] for x,y in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    for fs in [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]:face(m,[vs[i] for i in fs])
def bar(m,a,b,w,h=None):
    d=b-a
    if d.length<.002:return
    t=d.normalized();q=Z.cross(t)
    box(m,(a+b)/2,t,q.normalized() if q.length>.01 else X,d.length,w,h or w)
def uvpatch(me,faces,verts):
    uv=me.uv_layers.get('Temple metres') or me.uv_layers.new(name='Temple metres')
    for f in faces:
        n=f.normal
        a=Z.cross(n).normalized() if abs(n.z)<.999 else X
        b=n.cross(a)
        for i,j in zip(f.loop_indices,f.vertices):
            p=verts[j]
            uv.data[i].uv=(a.dot(p),b.dot(p))
def finish():
    for name,(vv,ff,mm,mi) in bags.items():
        me=D.meshes.new('R261 | '+name)
        me.from_pydata(vv,[],ff);me.update()
        for m in mm:me.materials.append(m)
        me.polygons.foreach_set('material_index',np.asarray(mi,dtype=np.int32))
        uvpatch(me,me.polygons,[Vector(p) for p in vv])
        o=D.objects.new('R261 | '+name,me);collection.objects.link(o)
        print('BUILT',name,len(ff),flush=True)


from math import atan2,sqrt,ceil,floor,tau
def slot(o,m):
    a=o.data.materials
    if m.name not in a:a.append(m)
    return a.find(m.name)
def assign(o,f,m):f.material_index=slot(o,m)
def mn(o,f):
    m=o.data.materials[f.material_index] if len(o.data.materials) else None
    return m.name if m else ''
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
def aged(m,stone=True,bevel=0):
    t=Shader(m);geom=t.new('NewGeometry').outputs;p=geom['Position'];N=geom['True Normal']
    pores=t.noise(p,28,2,'Pitting')
    # The upward hemisphere samples projecting sills, cornices, mouldings and drip edges.
    up=t.vec('NORMALIZE',t.vec('ADD',t.vec('SCALE',N,.28),(0,0,1)))
    ao=t.new('AmbientOcclusion','Shelter below the actual cornice');ao.samples=4
    t.put(ao,'Normal',up);t.put(ao,'Distance',1.46)
    occ=t.span(ao.outputs['AO'],.22,.92,1.,0.)
    pat=t.noise(t.vec('MULTIPLY',p,(4.9,4.9,.37)),1.13,3.2,'Runoff at drip lines')
    streak=t.mul(occ,t.span(pat,.35,.68,.09,.66))
    field=t.noise(p,.48,3.7,'Rain fronts')
    # keep sheltered deposits and mineral tones distinct; no uniform grunge pass.
    base=t.old('Base Color')
    base=t.mix(1.,base,(.88,.9,.93) if stone else (.94,.92,.905),'MULTIPLY')
    base=t.mix(streak,base,(.042,.038,.035) if stone else (.038,.027,.019),label='Soot and trace metals')
    moss=t.mul(occ,t.span(field,.51,.76,0.,.36 if stone else .18))
    col=t.mix(moss,base,(.043,.055,.022),label='Lichen in sheltered joints')
    t.set('Base Color',t.vec('SCALE',col,t.span(pores,.2,.8,.87,1.09)))
    block=t.new('NewGeometry').outputs['Random Per Island']
    rough=t.add(t.span(block,0,1,.49,.68),t.span(field,.33,.68,.115,-.115))
    t.set('Roughness',t.add(rough,t.mul(streak,.12)))
    t.bump(pores,.24,.009,bevel)
    stats['weathered materials']+=1
def wet(m,flue=False):
    t=Shader(m);g=t.new('NewGeometry').outputs;p=g['Position']
    color=t.old('Base Color')
    if flue:
        ao=t.new('AmbientOcclusion','Soot inside pots');ao.samples=3;t.put(ao,'Distance',.31)
        fac=t.span(ao.outputs['AO'],.14,.95,.95,.02)
        t.set('Base Color',t.mix(fac,color,(.008,.005,.004)));t.bump(t.noise(p,32),.21,.004)
    else:
        noise=t.noise(t.vec('MULTIPLY',p,(.8,.8,1.52)),.64,4.5,'Drying slates')
        damp=t.span(noise,.43,.65,.04,.83)
        col=t.mix(damp,color,(.54,.64,.75),'MULTIPLY')
        t.set('Base Color',col)
        t.set('Coat Weight',t.mul(damp,.51));t.set('Coat Roughness',t.span(damp,0,1,.35,.145))
        t.set('Roughness',t.mul(t.old('Roughness'),t.span(damp,0,1,.99,.54)))
        stats['wet surfaces']+=1
for m in list(D.materials):
    nm=m.name
    if not m.use_nodes or not m.users or not any(n.type=='BSDF_PRINCIPLED' for n in m.node_tree.nodes):continue
    if nm.startswith(('KCL | King’s | Portland','KCL | Cleaned limestone','KCL | Tool-cut limestone','KCL · Portland · salt line','R260 | Grey Bath','R260 | Honed stone','R260 | Limestone | rain','R259 | Lime coping')):
        aged(m,True,.013 if nm.startswith('KCL |') else .008)
    elif nm.startswith(('R259 | Sooted red','R259 | Grey buff','R259 | Weathered London','R259 | Fired red','R260 | Hearth','R260 | Lichen stock')):
        aged(m,False,.009)
    elif nm.startswith(('R259 | Smoked slate','R259 | Mottled slate','R259c | Dark Welsh','R260 | Welsh','R259 | Dressed lead','R259 | Bituminous','R260 | Gravel','R259 | Zinc flashing','R259 | Aged hip','R260 | Lightly oxidised')):wet(m)
    elif nm.startswith(('R260 | Kiln toned','R259 | Chimney clay')):wet(m,True)
print('A | surface treatment',stats,flush=True)

# Street-facing glazing. Local window UVs carry the individual bay index.
group='01 | Reveals, cames and weather bars'
rng.seed(26102)
sill=solid('Sash | oil paint',(.252,.241,.194),.5)
steel=mat('Blackened steel');joint=solid('Leading',(.024,.026,.028),.48,.52)
lead=mat('Dressed lead');zinc=mat('Zinc flashing')
def make_room():
    m=solid('Interior mapping | Temple chambers',(.035,.043,.058),.137)
    t=Shader(m);g=t.new('NewGeometry').outputs
    n=g['True Normal'];wi=g['Incoming'];p=g['Position']
    uv=t.new('UVMap','Per-window UV and seed');uv.uv_map='R261 rooms'
    sx,y,_=t.split(uv.outputs[0]);x=t.math('FRACT',sx,0)
    cell=t.math('FLOOR',sx,0)
    hash=t.new('TexWhiteNoise','Chambers');hash.noise_dimensions='1D';t.put(hash,'W',cell)
    r,g1,b=t.split(hash.outputs['Color'])
    tx=t.vec('NORMALIZE',t.vec('CROSS_PRODUCT',(0,0,1),n))
    cosi=t.math('MAXIMUM',.19,t.vec('DOT_PRODUCT',wi,n))
    du=t.math('DIVIDE',t.vec('DOT_PRODUCT',wi,tx),cosi);dv=t.math('DIVIDE',t.vec('DOT_PRODUCT',wi,(0,0,1)),cosi)
    def proj(k):return t.add(x,t.mul(du,-k)),t.add(y,t.mul(dv,-.64*k))
    def gate(x,a,b):return t.mul(t.math('GREATER_THAN',x,a),t.math('LESS_THAN',x,b))
    def rect(x,y,a,b,c,d):return t.mul(gate(x,a,b),gate(y,c,d))
    u,v=proj(.82)
    # Intersect viewing ray at window, blind, furniture and back-wall depths.
    lit=t.math('GREATER_THAN',r,.888)
    col=t.mix(g1,(.027,.037,.046),(.096,.079,.059))
    col=t.mix(lit,col,(.58,.296,.108))
    col=t.mix(t.math('LESS_THAN',v,.09),col,(.025,.021,.016))
    col=t.mix(rect(u,v,.10,.9,0,1),t.vec('SCALE',col,.53),col)
    col=t.mix(rect(u,v,.46,.93,.20,.63),col,(.019,.026,.028),label='Oak cabinet')
    col=t.mix(rect(u,v,.1,.32,.43,.69),col,(.129,.099,.068))
    front,h=proj(.43)
    col=t.mix(rect(front,h,.11,.85,.2,.27),col,(.035,.024,.016),label='Desk')
    col=t.mix(t.mul(lit,rect(front,h,.2,.34,.31,.404)),col,(3.5,1.86,.60),label='Reading light')
    a,c=proj(.075)
    wave=t.math('SINE',t.mul(a,68))
    cloth=t.vec('SCALE',t.mix(g1,(.154,.156,.16),(.325,.26,.185)),t.span(wave,-1,1,.53,1.1))
    curtain=t.math('LESS_THAN',t.math('MINIMUM',a,t.math('SUBTRACT',1.,a)),t.span(b,0,1,.024,.265))
    col=t.mix(curtain,col,cloth,label='Folded linen')
    blind=t.mul(t.math('GREATER_THAN',g1,.59),t.math('GREATER_THAN',c,t.span(b,0,1,.135,1.04)))
    slats=t.span(t.math('SINE',t.mul(c,113)),-1,1,.087,.253)
    col=t.mix(blind,col,t.vec('SCALE',(.99,.84,.67),slats),label='Venetian blinds')
    edge=t.math('MINIMUM',t.math('MINIMUM',x,t.math('SUBTRACT',1.,x)),t.math('MINIMUM',y,t.math('SUBTRACT',1.,y)))
    col=t.vec('SCALE',col,t.span(edge,0,.066,.17,.94))
    t.set('Base Color',(.013,.017,.023));t.set('IOR',1.52)
    t.set('Emission Color',col);t.set('Emission Strength',.58)
    t.set('Roughness',t.span(g1,0,1,.052,.164))
    t.bump(t.noise(p,1.83,2),.15,.027)
    return m
room=make_room()
def glazing(rose=False):
    m=solid('Rose | hand blown cobalt & amber' if rose else 'Leaded lancets',(.015,.026,.038),.163)
    t=Shader(m);g=t.new('NewGeometry').outputs;p=g['Position']
    axis=t.vec('NORMALIZE',t.vec('CROSS_PRODUCT',(0,0,1),g['True Normal']))
    h=t.vec('DOT_PRODUCT',p,axis);z=t.split(p)[2]
    x=t.add(h,z);y=t.math('SUBTRACT',h,z)
    def bars(k):
        q=t.math('FRACT',t.mul(k,3.3 if rose else 2.33),0)
        return t.span(t.math('MINIMUM',q,t.math('SUBTRACT',1.,q)),0,.055,.91,0.)
    line=t.math('MAXIMUM',bars(x),bars(y))
    j=t.new('TexWhiteNoise','Coloured quarries')
    t.put(j,'Vector',t.vec('FLOOR',t.vec('SCALE',t.combine(x,y,0),3.3 if rose else 2.33)))
    r=j.outputs[0]
    col=t.mix(r,(.024,.077,.124),(.043,.166,.222)) if rose else t.mix(r,(.019,.034,.051),(.072,.091,.094))
    col=t.mix(t.math('GREATER_THAN',r,.815 if rose else .953),col,(.34,.146,.041) if rose else (.192,.125,.071))
    t.set('Emission Color',t.mix(line,col,(.006,.008,.012)))
    t.set('Emission Strength',.91 if rose else .49)
    t.set('Roughness',t.span(line,0,.93,.093,.43));t.set('IOR',1.51)
    t.set('Base Color',(.009,.014,.022));t.bump(t.noise(p,4.1,2),.15,.017)
    return m
rose=glazing(True);church=glazing(False)
dark=solid('Interior of the hall',(.006,.008,.012),.85)
# Rebuild the gable plane using an annulus triangulated out to each original corner.
import bmesh
from mathutils.geometry import tessellate_polygon
o=get('RCJ16 | 02 ');me=o.data
C=avg(verts(o,me.polygons[7733]));N=me.polygons[7034].normal.copy();a=Z.cross(N).normalized()
C-=N*(C-verts(o,me.polygons[7034])[0]).dot(N)
assert abs(C.z-45.72)<.04
# The original front disc is kept as the glass. Its back face becomes a dark recess.
assign(o,me.polygons[7733],rose);assign(o,me.polygons[7734],dark)
for j in me.polygons[7733].vertices:me.vertices[j].co-=N*.065
for j in me.polygons[7734].vertices:me.vertices[j].co-=N*.28
ring=[C+2.274*(a*cos(i*tau/64)+Z*sin(i*tau/64)) for i in range(64)]
for j,c in enumerate(ring):
    d=ring[j-1];face(joint,[d,c,c-N*.275,d-N*.275])
    strip(lead,c+N*.012,d+N*.012,.041)
    if j%4==0:strip(joint,C-N*.011,c-N*.011,.025)
for radius in [.65,1.22,1.89]:
    for c,d in zip(ring,ring[1:]+ring[:1]):strip(joint,C.lerp(c,radius/2.274)-N*.012,C.lerp(d,radius/2.274)-N*.012,.022)
bm=bmesh.new();bm.from_mesh(me);bm.faces.ensure_lookup_table()
orig=bm.faces[7034];outer=list(orig.verts);idx=orig.material_index
inside=[bm.verts.new(p) for p in reversed(ring)]
vs=outer+inside
loops=[[Vector(((v.co-C).dot(a),v.co.z-C.z,0)) for v in arr] for arr in [outer,inside]]
tris=tessellate_polygon(loops)
bm.faces.remove(orig)
for tri in tris:
    f=bm.faces.new([vs[j] for j in tri]);f.material_index=idx
    f.normal_update()
    if f.normal.dot(N)<0:f.normal_flip()
assert len(tris)>=63
bm.normal_update();bm.to_mesh(me);bm.free();me.update()
stats['rose cutout triangles']=len(tris)
# Distinguish sacred glazing from generic sashes; avoid touching any stone mouldings.
generic=('R256 | pane','R256 | glass','R256 | azure','R256 | smoke','R256 | window_warm','R259c | Smoked reflection','R259c | Linen blind','R260 | Skylight | cool grey','KCL · Glazing ·')
def bounded(o):
    if o.type!='MESH' or o.hide_render or o.data.users>1:return False
    if o.name.startswith(('R259c |','R260 |','RCJ16 |','Fleet16 |')):return not any(w in o.name for w in ('Horizon','Skyline','Bloomsbury'))
    if not o.name.startswith('10 London | '):return False
    c=o.matrix_world@avg([Vector(p) for p in o.bound_box])
    return 225<c.x<420 and 65<c.y<350 and o.dimensions.z>=6
sites=[o for o in s.objects if bounded(o)]
for o in sites:
    me=o.data;rc=o.name.startswith('RCJ16 |')
    if not any(m and (m.name.startswith(generic) or 'dark interior backing' in m.name) for m in me.materials):continue
    uv=None;mw=o.matrix_world.to_3x3()
    uv=me.uv_layers.get('R261 rooms') or me.uv_layers.new(name='R261 rooms')
    for f in me.polygons:
        if f.area<.112:continue
        m=mn(o,f)
        if not (m.startswith(generic) or 'dark interior backing' in m):continue
        n=(mw@f.normal).normalized()
        if abs(n.z)>.31:continue
        ps=verts(o,f);c=avg(ps)
        if c.z<10 or c.y>350:continue
        if rc and c.z>20:
            assign(o,f,church);stats['leaded lights']+=1;continue
        if len(ps)!=4 or f.area>14 or c.z>44 or n.y>.61:continue
        a=Z.cross(n).normalized();b=n.cross(a)
        xx=[p.dot(a) for p in ps];yy=[p.dot(b) for p in ps]
        w=max(xx)-min(xx);h=max(yy)-min(yy)
        if w<.31 or h<.38 or h>5.4:continue
        if uv is None:uv=me.uv_layers.get('R261 rooms') or me.uv_layers.new(name='R261 rooms')
        seed=rng.randint(1,2042)
        for j,x,y in zip(f.loop_indices,xx,yy):uv.data[j].uv=(seed+.001+.998*(x-min(xx))/w,.001+.998*(y-min(yy))/h)
        assign(o,f,room);stats['parallax panes']+=1
        if c.y<192 and h>1.3 and w>.67 and n.y<.28 and m.startswith('R256 |'):
            for k in [-1,1]:
                p=c+a*k*(w*.5-.027)+n*.045;strip(sill,p-b*h/2,p+b*h/2,.065,.108)
            for z0 in [-h*.49,.071,h*.49]:
                p=c+b*z0+n*.055;strip(sill,p-a*w/2,p+a*w/2,.067,.088)
            if w>1.3:strip(sill,c+n*.06-b*h/2,c+n*.06+b*h/2,.046)
            stats['framed bays']+=1
for nm in ['R259 | Roof glazing','R259 | Roof glazing | sky','R260 | Overcast | laminated glass','R260 | Skylight | cool grey']:
    m=D.materials.get(nm)
    if not m:continue
    t=Shader(m);p=t.new('NewGeometry').outputs['Position']
    grime=t.noise(p,3.32,4.1,'Silts on rooflights')
    t.set('Metallic',.17);t.set('Coat Weight',.54);t.set('Coat Roughness',.119)
    t.set('Base Color',t.mix(t.span(grime,.42,.78,0,.43),(.036,.070,.097),(.176,.16,.13)))
    t.set('Roughness',t.span(grime,.32,.72,.081,.324));t.bump(t.noise(p,1.65,2),.18,.02)
print('B | bays and rose',stats,flush=True)

group='02 | Lapped Welsh slates'
# Clip at hips and valleys in the local slope frame. Keep the existing roof deck beneath the slates.
slates=[]
for j,factor in enumerate([.78,.89,.98,1.04,1.145,1.29,.666]):
    m=solid('Penrhyn | tone %d'%j,(.052,.063,.076),.52)
    t=Shader(m);p=t.new('NewGeometry').outputs['Position']
    field=t.noise(p,.47,4);cut=t.noise(p,7.84,3)
    # Real quarried mineral texture across the local tangent plane, with no second tile grid.
    tex=t.new('TexImage','Mineral grains');tex.image=D.images['concrete_floor_worn_001_diff_1k.jpg']
    q=t.new('UVMap');q.uv_map='Temple metres'
    t.put(tex,0,t.vec('SCALE',q.outputs[0],.37))
    pal=(.053,.065,.084) if j not in (1,4) else (.063,.071,.078)
    scale=t.mul(t.span(field,.32,.68,.72,1.14),t.span(cut,.31,.69,.82,1.14))
    pigment=t.vec('SCALE',tuple(factor*i for i in pal),scale)
    t.set('Base Color',t.mix(.31,pigment,tex.outputs[0],'MULTIPLY'))
    t.set('IOR',1.48);t.bump(t.mix(.4,tex.outputs[0],cut),.285,.007)
    wet(m);slates.append(m)
def clip(poly,k,bound,sign):
    out=[]
    for i,p in enumerate(poly):
        q=poly[i-1];P=(p[k]-bound)*sign>=0;Q=(q[k]-bound)*sign>=0
        if P!=Q:
            d=(bound-q[k])/(p[k]-q[k])
            out.append((q[0]+d*(p[0]-q[0]),q[1]+d*(p[1]-q[1])))
        if P:out.append(p)
    return out
def tile_plane(o,f):
    ps=verts(o,f);O=ps[0];n=(o.matrix_world.to_3x3()@f.normal).normalized()
    if not .29<n.z<.95 or any(abs((p-O).dot(n))>.026 for p in ps):return
    a=Z.cross(n).normalized();b=n.cross(a)
    poly=[((p-O).dot(a),(p-O).dot(b)) for p in ps]
    left,right=min(x for x,y in poly),max(x for x,y in poly)
    low,hi=min(y for x,y in poly),max(y for x,y in poly)
    if min(hi-low,right-left)<.5:return
    count=max(1,round((hi-low)/.224));gauge=(hi-low)/count;w=rng.uniform(.298,.346)
    for row in range(count):
        start=low+row*gauge
        line=clip(clip(poly,1,start-.007,1),1,start+gauge+.094,-1)
        if len(line)<3:continue
        x0=left+w*(row%2)*.5
        xa,xb=min(x for x,y in line),max(x for x,y in line)
        for j in range(floor((xa-x0)/w),ceil((xb-x0)/w)):
            x=x0+j*w
            shape=clip(clip(line,0,x+.0026,1),0,x+w-.0026,-1)
            if len(shape)<3:continue
            dy=rng.uniform(-.003,.003)
            if dy>0:shape=clip(shape,1,start+dy,1)
            if len(shape)<3:continue
            dz=rng.uniform(.029,.033)
            top=[O+a*h+b*y+n*(dz-(y-start)*.055) for h,y in shape]
            if (max(y for h,y in shape)-min(y for h,y in shape))<.012:continue
            base=[p-n*.008 for p in top]
            shade=rng.choices(slates,[4,14,26,36,13,5,2],k=1)[0]
            if row in (4,5) and j in (6,7,8):shade=slates[6]
            face(shade,top);face(shade,base[::-1])
            for k,p in enumerate(top):face(shade,[base[k-1],base[k],p,top[k-1]])
            stats['solid slates']+=1
    stats['slopes']+=1
for o in sites:
    if o.name.startswith(('RCJ16','R260','Fleet','R259c | West','R259c | Street')):continue
    if not any(m and m.name.startswith(('R259 | Smoked slate','R259 | Mottled slate')) for m in o.data.materials):continue
    for f in o.data.polygons:
        if f.area<3.75 or len(f.vertices)>4 or not mn(o,f).startswith(('R259 | Smoked slate','R259 | Mottled slate')):continue
        c=o.matrix_world@f.center
        if 248<c.x<340 and 64<c.y<166 and c.z>19 and f.normal.y<.65 and (f.normal.x<.21 or c.x<270):tile_plane(o,f)
group='03 | Rainwater and maintenance'
o=G('R259c | Temple galleries')
for ix in (2,60,3379,3437):
    P,Q,R,T=verts(o,o.data.polygons[ix]);a=along(T,R)
    for i in range(ceil((R-T).length/.66)):
        q=T+a*(i*.66)
        r=T+a*min((i+1)*.66+.017,(R-T).length)
        polyrod(lead,q+Z*.055,r+Z*.055,.096,10)
        polyrod(zinc,q+Z*.055,q+a*.034+Z*.055,.104,10)
    n=Z.cross(a)
    bar(steel,P-n*.088-Z*.027,Q-n*.088-Z*.027,.173,.145)
    bar(zinc,P-n*.178+Z*.031,Q-n*.178+Z*.031,.037)
    for j in range(1,round((P-Q).length/.97)):
        p=P.lerp(Q,j/round((P-Q).length/.97))
        strip(lead,p-n*.2-Z*.081,p+n*.03-Z*.081,.047,.056)
# Access hatch and guard rails, fixed to the low gallery between the two lanterns.
a=pt(.991,.133,0).normalized();b=Z.cross(a);q=pt(268.65,120.60,29.11)+a*1.91-b*10.34
box(lead,q+Z*.096,a,b,1.31,1.9,.19);box(zinc,q+Z*.216,a,b,1.385,1.955,.08)
for sg in (-1,1):
    p=q+a*sg*.84
    for t in [-1.,0.,1.]:polyrod(steel,p+b*t,p+b*t+Z*.91,.029)
    for h in [.46,.92]:strip(steel,p+Z*h-b,p+Z*h+b,.048)
# Black flue interiors and soot on the lips of the hollow ceramic pots.
for o in sites:
    if not o.name.startswith(('R259c','R260 |','10 London')):continue
    if not any(m and ('Kiln toned' in m.name or 'Chimney clay' in m.name) for m in o.data.materials):continue
    for f in o.data.polygons:
        if f.area>.31:continue
        m=mn(o,f)
        if 'Kiln toned' not in m and 'Chimney clay' not in m:continue
        if f.normal.z<-.3 or (f.normal.z>.68 and f.area<.023):assign(o,f,mat('Carbon and flue'))
print('C | real slates',stats,flush=True)

# Intermediate city belt. These are atmospheric details behind the actual court meshes.
rng.seed(26105)
group='04 | Clerkenwell skyline'
slate=D.materials['R260 | Horizon slate'];iron=steel;cap=lead
def hip(c,a,l,w,h,m=slate,hiprun=None,details=True):
    b=Z.cross(a);run=min(l*.42,hiprun or w*.5)
    ps=[c+a*x*l*.5+b*y*w*.5 for x,y in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    r=c+Z*h-a*(l*.5-run);q=c+Z*h+a*(l*.5-run)
    for f in [[ps[0],ps[1],q,r],[ps[1],ps[2],q],[ps[2],ps[3],r,q],[ps[3],ps[0],r]]:face(m,f)
    if not details:return
    bar(cap,r,q,.117)
    for j,t in enumerate([r,q,q,r]):
        bar(cap,ps[j],t,.086)
        bar(iron,ps[j-1],ps[j],.12)

stock=[solid('Terraces | '+str(i),col) for i,col in enumerate([(.113,.070,.051),(.218,.173,.12),(.178,.16,.135),(.138,.122,.111),(.125,.077,.058),(.205,.156,.136),(.11,.105,.096)])]
roofs=[slate,solid('Hipped roofs',(.049,.054,.058)),solid('Oxide ridge',(.103,.071,.053))]
stone=solid('London stone',(.305,.26,.20))
slit=solid('Dormer shade',(.028,.031,.03))
lights=[solid('Distance | glazing '+str(i),col,.29,.24) for i,col in enumerate([(.029,.039,.053),(.114,.134,.144),(.17,.139,.09),(.039,.047,.058)])]
def terrace(q,w,d,h,a,modern=False):
    b=Z.cross(a);m=rng.choice(stock);z=q+Z*h
    box(m,q+Z*h*.5,a,b,w,d,h)
    box(stone if not modern else slate,z-Z*.45,a,b,w+.32,d+.42,.38)
    mroof=rng.choice(roofs)
    if modern:
        box(slate,z+Z*1.48,a,b,w*.75,d*.78,2.94)
        box(stock[2],z+Z*3.21+b*1.57,a,b,w*.44,d*.5,1.36)
    else:
        hip(z,a,w+.36,d+.25,rng.uniform(2.26,4.45),mroof,rng.uniform(1,4),False)
        for t in range(max(1,round(w/7.25))):
            p=z+a*(t*7.14-w*.5+1.65)+b*rng.uniform(-1.86,1.8)
            h1=rng.uniform(3.45,5.26)
            box(m,p+Z*h1*.5,a,b,1.61,1.27,h1)
            box(stone,p+Z*h1,a,b,1.94,1.57,.26)
            for k in (-.46,.46):box(stock[4],p+a*k+Z*(h1+.38),a,b,.37,.47,.89)
    for side,breadth,depth in [(a,w,d),(-b,d,w)]:
        front=-Z.cross(side);l=z+front*(depth*.5+.052)
        num=max(2,round(breadth/rng.uniform(2.95,3.71)))
        for row in range(4):
            r=l-Z*(2.61+row*3.77)
            if modern:
                panel(rng.choice(lights),r,side,breadth-.65,2.36)
                for k in range(1,num):
                    panel(m,r+side*((k/num-.5)*breadth)+front*.04,side,.26,2.54)
            else:
                for k in range(num):
                    if rng.random()<.066:continue
                    panel(rng.choice(lights+[slit,slit]),r+side*(((k+.5)/num-.5)*breadth),side,1.33,1.94)
            if row==0 or modern:panel(stone,r-Z*1.32,side,breadth,.16)
    stats['terraces']+=1
for x0,y0,end,low,high in [(169,405,528,24,34),(83,489,638,25,37),(100,563,796,22,42),(74,729,943,22,48)]:
    x=x0
    while x<end:
        width=rng.uniform(11,32)
        a=pt(1,rng.uniform(-.23,.31),0).normalized()
        terrace(pt(x+width*.5,y0+rng.uniform(-18,15),-1),width,rng.uniform(10,19),rng.uniform(low,high),a,rng.random()<(.095 if y0<440 else .24))
        x+=width+rng.uniform(.1,3.5)
def steeple(q,H,spire=True):
    a=pt(1,-.115,0).normalized();b=Z.cross(a)
    m=stock[2]
    box(m,q+Z*H/2,a,b,9.6,9.6,H)
    for height in (H-10,H-8.9,H-.62,H+.29):box(stone,q+Z*height,a,b,10.22,10.22,.53)
    for ax in (a,-a,b,-b):
        n=-Z.cross(ax)
        for x in (-2.02,0,2.02):
            p=q+Z*(H-5)+ax*x+n*4.85
            panel(slit,p,ax,1.28,4.79)
            face(slit,[p-ax*.64+Z*2.38,p+ax*.64+Z*2.38,p+Z*3.31])
        for x in [-4.36,4.36]:
            p=q+n*4.36+a*0+ax*x+Z*H
            box(m,p,a,b,1.0,1.0,6.94);polyrod(slate,p+Z*3.47,p+Z*6.29,.86,6,.02)
    top=q+Z*H
    if spire:
        polyrod(stone,top,top+Z*5,4.36,8,3.69)
        polyrod(roofs[1],top+Z*4.8,top+Z*23.7,4.18,8,.11)
        polyrod(steel,top+Z*23.7,top+Z*26.9,.145)
        strip(steel,top+Z*25.89-a*1.15,top+Z*25.89+a*1.15,.195)
    else:
        polyrod(m,top,top+Z*5,3.96,8,3.82)
        for i in range(6):
            p=top+Z*(5+i*1.07)
            polyrod(slate,p,p+Z*1.07,4.26*cos(i*pi/12),12,4.26*cos((i+1)*pi/12)+.04)
        polyrod(steel,top+Z*11,top+Z*15,.18)
    stats['belfries']+=1
for x,y,h,spire in [(163,602,41,True),(337,544,39,False),(526,607,43,True),(762,760,48,False)]:
    steeple(pt(x,y,0),h,spire)
print('D | distant architecture',stats,flush=True)

# Street trees built from forked branches and layered leaf sprays. Share the crown meshes.
rng.seed(26106)
bark=solid('Plane | old bark',(.093,.067,.043))
leafmat=[solid('Canopy '+str(j),col,.67) for j,col in enumerate([(.039,.069,.022),(.084,.123,.029),(.102,.126,.036),(.067,.098,.028),(.092,.117,.044),(.13,.092,.029),(.033,.053,.023)])]
def radial(): 
    a=rng.uniform(0,tau);return pt(cos(a),sin(a),0)
def crown(c,r,tint,fine):
    # Branchlets carry separate sprays, without a solid faceted crown.
    for j in range(39 if fine else 21):
        d=(radial()*rng.uniform(.35,1.25)+Z*rng.uniform(-.89,1.16)).normalized()
        tip=c+d*r*rng.uniform(.5,1.25)
        if fine:strip(bark,c,tip,.021)
        k=rng.choice([tint,tint,0,1,2,3,4,5,6])
        for m in range(29 if fine else 14):
            uv=(radial()*rng.uniform(.17,1.)+Z*rng.uniform(-.7,.81)).normalized()
            q=tip-uv*r*rng.uniform(.05,.346)
            angle=rng.uniform(.15,1.28)
            u=radial();a=u*rng.uniform(.053,.098)*(1 if fine else 1.86)
            b=(Z.cross(u)*cos(angle)+Z*sin(angle))*rng.uniform(.092,.163)*(1 if fine else 1.93)
            face(leafmat[k if rng.random()<.72 else rng.randrange(7)],[q-a,q+b,q+a,q-b])
def botanic(seed):
    global group
    group='Plane %02d'%seed
    polyrod(bark,pt(0,0,-.48),Z*3.99,.301,9,.212)
    for i in range(9):
        a=i*2.402+seed;rr=pt(cos(a),sin(a),0)
        root=Z*(3.0+i*.36);b=root+rr*rng.uniform(.76,1.78)+Z*2.02
        polyrod(bark,Z*3.55,root,.195,6,.137)
        polyrod(bark,root,b,.146,6,.079)
        for j in range(4):
            q=b+rr*rng.uniform(.16,1.87)+radial()*1.23+Z*rng.uniform(.79,3.35)
            polyrod(bark,b,q,.085,5,.025)
            crown(q,rng.uniform(1.035,1.85),rng.choice([0,1,3,4,5,6]),seed<2)
    vtx,fs,ms,mi=bags.pop(group);me=D.meshes.new('R261 | '+group)
    me.from_pydata(vtx,[],fs);me.update()
    for m in ms:me.materials.append(m)
    me.polygons.foreach_set('material_index',np.asarray(mi,dtype=np.int32))
    me.polygons.foreach_set('use_smooth',np.ones(len(mi),dtype=bool))
    return me
trees=[botanic(i) for i in range(4)]
def plant(q,k,near=False):
    o=D.objects.new('R261 | London plane',trees[rng.choice((0,1) if near else (2,3))])
    collection.objects.link(o);o.location=q;o.rotation_euler.z=rng.uniform(0,tau);o.scale=(k*.92,k*.9,k*rng.uniform(.94,1.09))
    stats['plane trees']+=1
group='05 | West pavement and railings'
for x,y,h,k in [(254.7,216,12.54,.97),(254,237,12.52,1.29),(255.5,253,12.53,1.16),(267.5,249,12.38,1.27),(267.8,226,12.47,.99),(335.2,193.2,11.75,1.01),(291,199,12.25,.70),(282,201,12.35,.99),(323,197.9,11.94,1.06),(302,241,11.55,1.41),(344.4,242,11.39,1.53)]:
    q=pt(x,y,h)
    plant(q,k,True)
    boxring(joint,q+Z*.085,X,1.79,1.79,.156,.142)
    box(bark,q+Z*.022,X,Y,1.78,1.78,.075)
for x0,y0,z0,k in [(234,324,12,1.46),(278,357,12,1.45),(324,354,12,1.56),(377,346,11,1.64),(425,274,11,1.37),(332,282,11.5,1.33),(293,265,11.6,1.23),(397,364,12,1.52),(360,381,11,1.53)]:
    for j in range(5):plant(pt(x0+rng.uniform(-8,9),y0+rng.uniform(-5,6),z0),k*rng.uniform(.87,1.33))
for j in range(67):plant(pt(rng.uniform(120,632),rng.uniform(369,530),11.4),rng.uniform(1.28,2.03))
lamp=solid('Opal streetlights',(.91,.695,.395))
bs(lamp).inputs['Emission Color'].default_value=(1,.632,.323,1)
bs(lamp).inputs['Emission Strength'].default_value=1.28
for x,y,h in [(257,211,12.41),(257,228,12.42),(257,246,12.35),(264.9,239,12.33),(287,199,12.2),(297,198,12.1),(319,197,11.88),(329,195,11.78)]:
    q=pt(x,y,h)
    for z,r,z1,r1,m in [(-.15,.217,.28,.207,steel),(.27,.161,1.22,.109,steel),(1.21,.088,4.5,.057,steel),(4.39,.144,4.55,.27,steel),(4.55,.22,5.16,.292,lamp),(5.16,.381,5.44,.033,steel),(5.44,.063,5.63,.026,steel)]:
        polyrod(m,q+Z*z,q+Z*z1,r,8,r1)
    for i in range(4):
        a=pt(cos(i*pi/2),sin(i*pi/2),0)
        strip(steel,q+Z*4.54+a*.212,q+Z*5.16+a*.292,.034)
# Benches and a pair of bicycles outside the western court.
wood=solid('Varnished oak',(.172,.093,.039))
for x,y in [(255,231),(255,244),(267.5,245),(267.5,222)]:
    q=pt(x,y,12.45)
    for sg in [-1,1]:
        t=q+Y*sg*.72
        box(steel,t+Z*.18,X,Y,.46,.084,.57)
        strip(steel,t-X*.21,t-X*.29+Z*.99,.067)
    for i in range(4):
        box(wood,q+Z*.47+X*(i*.13-.196),X,Y,.107,1.94,.058)
        if i<3:box(wood,q+Z*(.63+i*.136)-X*.263,X,Y,.051,1.94,.11)
for j in range(3):
    q=pt(256.45+j*.53,234.2+j*.18,12.51);a=pt(rng.uniform(-.34,.29),1,0).normalized()
    for sg in [-1,1]:
        c=q+Z*.348+sg*.567*a
        ring=[c+(a*cos(tau*i/16)+Z*sin(tau*i/16))*.337 for i in range(16)]
        for k,p in enumerate(ring):strip(steel,p,ring[k-1],.042)
        strip(zinc,c,q+Z*.33,.041);strip(steel,c,q+Z*.91+a*sg*.27,.036)
        strip(steel,q+Z*.86+a*sg*.27,q+Z*.33,.039)
    strip(steel,q+Z*.86-a*.27,q+Z*.86+a*.27,.039)
    strip(steel,q+Z*.92+a*.27,q+Z*1.06+a*.295,.043)
    box(steel,q+Z*.97-a*.29,X,Y,.19,.27,.082)
print('D | leaf canopy and street detail',stats,flush=True)

# A single key. Retain the existing 3D clouds and the existing shaft volume.
sun=G('Pack | Golden Hour Sun');sun.data.energy=14.1;sun.data.color=(1.0,.731,.468);sun.data.angle=math.radians(1.17)
direct=(sun.matrix_world.to_quaternion()@Z).normalized()
world=s.world;t=Shader(world)
sky=next(n for n in t.t.nodes if n.label=='Thin high veil')
coord=t.new('TexCoord').outputs['Generated']
# Align the 2K sun's measured pixel centre (1228,477) with the scene sun.
az=tau*(.5-1228.5/2048);elev=pi*(.5-477.5/1024)
hdrdir=pt(cos(az)*cos(elev),sin(az)*cos(elev),sin(elev))
vr=t.new('VectorRotate','Sun azimuth alignment');vr.rotation_type='Z_AXIS'
t.put(vr,'Vector',coord);t.put(vr,'Angle',az-atan2(direct.y,direct.x))
# Keep the photo horizon level, taper the elevation correction near the sun.
mask=t.span(t.vec('DOT_PRODUCT',coord,direct),.76,.998,0.,1.)
vr2=t.new('VectorRotate','Match solar elevation');vr2.rotation_type='AXIS_ANGLE'
t.put(vr2,'Vector',vr.outputs[0]);t.put(vr2,'Axis',(-sin(az),cos(az),0));t.put(vr2,'Angle',t.mul(mask,math.asin(direct.z)-elev))
env=t.new('TexEnvironment','Qwantani Sunset | Greg Zaal & Poly Haven')
env.image=D.images.load(str(wd/'qwantani_sunset_puresky.hdr'));env.image.pack()
t.put(env,0,vr2.outputs[0])
hd=t.vec('MINIMUM',env.outputs[0],(5.25,5.38,5.46))
hd=t.vec('MULTIPLY',hd,(.75,.865,1.014))
col=t.mix(.665,sky.outputs[0],hd,label='Rain clearing over the Strand')
bg=next(n for n in t.t.nodes if n.label=='Atmospheric daylight')
val=t.split(coord)[2]
air=t.span(val,.016,.178,1.,.775,'Skylight gradient')
t.put(bg,0,t.vec('SCALE',col,air));t.put(bg,1,1.01)
db=t.t.nodes.get('CWU | World Diffuse BG')
t.put(db,0,t.vec('MULTIPLY',col,(.73,.916,1.08)));t.put(db,1,1.04)
world.mist_settings.start=132;world.mist_settings.depth=1160;world.mist_settings.falloff='QUADRATIC'
atm=D.materials['Pack | Tyndall Volume'].node_tree
mist=next(n for n in atm.nodes if n.label=='Altitude mist');mist.inputs[3].default_value=.00018;mist.inputs[4].default_value=.000047
cn=s.node_tree.nodes
cn['CWU | Geometry Mist Depth'].inputs[4].default_value=.364
cn['CWU | Cool-Slate Aerial Haze'].inputs[2].default_value=(.45,.601,.794,1)
cn['CWU | Cinema Lens Distortion'].inputs[2].default_value=.00035
cn['CWU | Halation Add'].inputs[0].default_value=.062
cn['CWU | Optical Vignette'].inputs[0].default_value=.112
cn['CWU | Split-Tone Grade'].inputs[0].default_value=.61
s.view_settings.exposure=.035
cam=s.camera;cam.name='R261 | Eastward continuation'
cam.data.dof.aperture_fstop=8.0
print('E | aligned HDR sky, shaft mist, AgX',flush=True)

finish()
s.frame_set(535)
s.render.filepath='//../renders/temple_r261/frames/R261_'
s['R261']='After the shower | Temple and the Courts | 451..562 (30 fps)'
stats['added geometry']={k:len(v[1]) for k,v in bags.items()}
stats['samples']=s.cycles.samples
stats['active atmosphere']=[o.name for o in s.objects if o.name.startswith('Pack |') and not o.hide_render]
stats['key']=[*sun.data.color,sun.data.energy]
(wd/'changes.json').write_text(json.dumps(dict(stats),ensure_ascii=False,indent=2),encoding='utf8')
bpy.context.preferences.filepaths.save_version=0
out=wd.parents[1]/'versions/KCL_Riverfront_dotR261_Courts.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
print('R261 READY',out,flush=True)
