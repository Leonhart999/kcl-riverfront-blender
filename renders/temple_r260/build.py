# R260 | Court roofscape. Run only against the archived R259c scene.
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
assert 'dotR259c_Courts.blend' in bpy.data.filepath
s.frame_set(451)
collection=D.collections.new('R260 | Courts | roofs and returns')
s.collection.children.link(collection)
stats=Counter()
def mat(name):return D.materials['R259 | '+name]
def bs(m):return next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
def solid(name,rgb,rough=.65,metal=0):
    m=D.materials.new('R260 | '+name)
    m.use_nodes=True;m.diffuse_color=(*rgb,1)
    q=bs(m);q.inputs[0].default_value=m.diffuse_color;q.inputs['Roughness'].default_value=rough;q.inputs['Metallic'].default_value=metal
    return m
def tint(m,name,f,normal=None,exposure=None):
    m=m.copy();m.name='R260 | '+name;nt=m.node_tree
    q=bs(m)
    if q.inputs[0].is_linked:
        n=nt.nodes.new("ShaderNodeVectorMath");n.operation='MULTIPLY';n.inputs[1].default_value=f;n.label="R260 | pigmentation";n.location=(q.location.x-180,q.location.y+180)
        nt.links.new(q.inputs[0].links[0].from_socket,n.inputs[0]);nt.links.new(n.outputs[0],q.inputs[0])
    else:q.inputs[0].default_value=(*f,1)
    for n in nt.nodes:
        if n.type=='NORMAL_MAP' and normal!=None:n.inputs['Strength'].default_value=normal
        if n.label=='Rain staining' and exposure:n.inputs[3].default_value,n.inputs[4].default_value=exposure
    return m
oldslate=mat('Smoked slate | coursed')
slate=tint(oldslate,'Welsh | blue black',(.86,.925,1.02),.61,(.62,1.09))
slate2=tint(mat('Mottled slate | smaller gauge'),'Welsh | pearl',(.86,.90,.94),.49,(.68,1.12))
buff=mat('Grey buff brick');brick=mat('Sooted red stock');yellow=mat('Weathered London stock')
lead=mat('Dressed lead');lime=mat('Lime coping');cap=mat('Aged hip dressing')
iron=mat('Blackened steel');black=mat('Carbon and flue');clay=mat('Chimney clay 1')
zinc=mat('Zinc flashing')
glass=solid('Overcast | laminated glass',(.063,.106,.138),.21,.31)
pane=solid('Skylight | cool grey',(.098,.139,.156),.245,.34)
dull=solid('Bloom | soot',(.027,.032,.035),.7)
brown=solid('Lintel | old oak',(.082,.065,.048));light=solid('Blind | linen',(.21,.165,.124))
sash=solid('Frames | linseed',(.36,.315,.24))
bronze=solid('Oxidised bronze',(.115,.088,.055),.5,.52)
ash=tint(lime,'Grey Bath stone',(.67,.68,.72),.28,(.82,1.03))
cop=tint(lime,'Honed stone',(.85,.83,.79),.38,(.76,1.02))
old=tint(buff,'Lichen stock',(.78,.82,.89),.56,(.65,1.07))
warm=tint(yellow,'Hearth',(.74,.73,.74),.69,(.62,1.08))
tar=tint(mat('Bituminous roof'),'Gravel and tar',(.69,.746,.81),.58,(.51,1.17))
patina=tint(lead,'Lightly oxidised flashing',(1.25,1.35,1.4),.38,(.7,1.08))
G=D.objects.get
def obj(num):return next(o for o in s.objects if o.name.startswith('10 London | '+str(num)+' '))
def get(o):return next(k for k in s.objects if k.name.startswith(o) and k.type=='MESH')
def verts(o,f):return [o.matrix_world@o.data.vertices[j].co for j in f.vertices]
def avg(pts):return sum(pts,Vector())/len(pts)
def apply(o,faces,m,uv=True):
    if not faces:return
    me=o.data;assert me.users==1
    if m.name not in me.materials:me.materials.append(m)
    ix=me.materials.find(m.name)
    for f in faces:f.material_index=ix
    if uv:
        ch=me.uv_layers.get('Temple metres') or me.uv_layers.new(name='Temple metres')
        for f in faces:
            n=(o.matrix_world.to_3x3()@f.normal).normalized()
            a=Z.cross(n).normalized() if abs(n.z)<.9999 else X
            b=n.cross(a)
            for i,p in zip(f.loop_indices,verts(o,f)):ch.data[i].uv=(a.dot(p),b.dot(p))
    stats['faces refitted']+=len(faces)
def use(o,ids,m):
    apply(o,[o.data.polygons[i] for i in ids],m)
def name(o,f):return o.data.materials[f.material_index].name.split(' | ')[-1]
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
def lancet(base,a,w,h,detail=True):
    b=Z.cross(a);w2=w/2
    e=base+Z*(h-w*.61);ap=base+Z*h
    face(dull,[base-a*w2,base+a*w2,e+a*w2,ap,e-a*w2])
    for j in [-1,1]:
        g=base+a*(w2+.07)*j-b*.014
        top=e+a*(w2+.07)*j-b*.014
        strip(cop,g,top,.128,.19)
        strip(cop,top,ap+Z*.095-b*.014,.125,.19)
    box(ash,base-Z*.07-b*.026,a,b,w+.45,.32,.16)
    if detail:
        strip(ash,base-b*.026,e+Z*.07-b*.026,.071)
        strip(ash,e-a*w2-b*.03,e+a*w2-b*.03,.085)
        strip(bronze,base+Z*h*.4-a*w2-b*.047,base+Z*h*.4+a*w2-b*.047,.048)
def pin(c,scale=1):
    polyrod(cop,c,c+Z*.42*scale,.155*scale,8,.12*scale)
    polyrod(bronze,c+Z*.4*scale,c+Z*1.45*scale,.05*scale,8,.021*scale)
    polyrod(cop,c+Z*.48*scale,c+Z*.66*scale,.163*scale,8,.065*scale)
    polyrod(bronze,c+Z*1.39*scale,c+Z*1.52*scale,.075*scale,8,.062*scale)


# Elements from the original courts generator, in metres.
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
        me=D.meshes.new('R260 | '+name)
        me.from_pydata(vv,[],ff);me.update()
        for m in mm:me.materials.append(m)
        me.polygons.foreach_set('material_index',np.asarray(mi,dtype=np.int32))
        uvpatch(me,me.polygons,[Vector(p) for p in vv])
        o=D.objects.new('R260 | '+name,me);collection.objects.link(o)
        print('BUILT',name,len(ff),flush=True)

rng.seed(260412)
# Correct vertical walls, add coped gables with Gothic stone reveals.
group='01 | East range and lead valleys'
court=obj(2335557)
def gable(L,R,T,along_depth,width=1,bright=True):
    a=along(L,R);b=Z.cross(a);base=(L+R)*.5
    H=T.z-base.z;w=(R-L).length
    for P in [L,R]:
        edge=P-b*.095
        strip(ash,edge-Z*.11,T-b*.095-Z*.11,.28,.34)
        strip(cop,edge+Z*.073,T-b*.095+Z*.073,.17,.43)
        strip(cap,P,P+b*along_depth,.19,.26)
        box(cop,P-b*.14,a,b,.49,.53,.33)
    strip(cap,T-b*.06,T+b*along_depth,.165,.19)
    strip(cop,L-b*.11,R-b*.11,.21,.33)
    pin(T-b*.10,1.0 if bright else .74)
    for j in [-1,0,1]:
        lancet(base+Z*.49-b*.105+a*j*w*.197,a,w*.135,H*(.56 if j==0 else .353))
    c=base+Z*H*.764-b*.12
    rad=min(w*.061,.51)
    ring=[c+a*rad*cos(j*pi/10)+Z*rad*sin(j*pi/10) for j in range(20)]
    face(dull,ring)
    for j in range(20):strip(cop,ring[j-1],ring[j],.108)
    for axis in [a,Z]:strip(ash,c-axis*rad-b*.06,c+axis*rad-b*.06,.064)
def turrets():
    full=[]
    for o in [court,obj(19057576),get('Fleet16 | N ')]:
        walls=[f for f in o.data.polygons if name(o,f) in ('slate','Wet Welsh slate','Dark Welsh slate') and abs(f.normal.z)<.025 and f.area>1.8 and avg(verts(o,f)).z>25]
        apply(o,walls,ash)
        stats['upright slate panels']+=len(walls)
    for span in [(1000,1006),(1501,1511),(1532,1539),(507,513)]:
        pts=sum((verts(court,court.data.polygons[k]) for k in span),[])
        top=max(pts,key=lambda p:p.z);l=max(pts,key=lambda p:p.y);r=min(pts,key=lambda p:p.y)
        # Raised central and slightly shorter side gables.
        gable(l,r,top,7.84 if span[0]!=507 else 9.4)
    for idx in (1811,1826):
        ps=verts(court,court.data.polygons[idx]);L,R,S,T=ps
        a=along(L,R);b=Z.cross(a)
        for h,m,w in [(0,cop,.2),(-.22,zinc,.105)]:
            strip(m,T-b*.10+Z*h,S-b*.10+Z*h,w,.32)
        strip(ash,L-b*.12,R-b*.12,.22,.35)
        count=round((R-L).length/3.82)
        for j in range(count):
            t=(j+.5)/count
            q=L.lerp(R,t)-b*.068
            hh=(T.lerp(S,t)-q).z
            if hh>1.45:
                for sg in [-1,1]:
                    lancet(q+a*sg*.41+Z*.21,a,.56,min(hh-.54,1.96),False)
            if j%2==0:
                f=T.lerp(S,j/count)
                box(cop,f-Z*.66-b*.135,a,b,.32,.42,1.58)
                bar(lead,f-b*.28,f-Z*4.15-b*.28,.13)
            if idx==1811 and j%2==0:
                dormer(T.lerp(S,t)+b*.16+Z*.25,a,1.51,1.27,1.81,False)
    # Lower roof and high roof intersect at different levels. Fit separate lead joints.
    l=pt(408.314,334.18,32.55);r=pt(397.72,218.2,32.93)
    a=along(zset(l,0),zset(r,0));b=Z.cross(a)
    top=pt(413.63,333.7,40.55)
    strip(cap,top,pt(402.78,217.72,40.55),.245)
    for j in range(20):
        center=l.lerp(r,(j+.5)/20)
        if j%3!=1:
            dormer(center+b*3.12+Z*5.11,a,1.58,1.42,1.65,False)
        if j in (2,7,13,17):
            q=top+a*((j+.5)*5.8)
            box(old,q+Z*.85,a,b,1.7,1.07,2.35)
            for z in (1.42,2.02):box(cop,q+Z*z,a,b,1.96,1.25,.22)
            for dx in (-.49,0,.49):pot(q+a*dx+Z*2.1,.166,.61)
    # West end and cross gable of the east wing.

    gable(pt(260.33,272.21,30.15),pt(261.34,282.66,30.15),pt(260.83,277.44,38.15),8.3)
    gable(pt(372.52,206.18,33.46),pt(371.57,196.03,33.46),pt(372.20,201.13,39.49),6.15)
    gable(pt(373.4,215.7,33.4),pt(372.65,209.25,33.4),pt(373.13,212.42,39.4),1.57)
turrets()
group='02 | Western oriels'
o=obj(19057576)
for start,roof in [(0,41),(49,57),(65,73)]:
    use(o,range(start,start+8),ash)
    use(o,range(roof,roof+8),slate2)
    for k in range(8):
        f=o.data.polygons[start+k]
        P,Q,R,T=verts(o,f)
        a=along(T,R);b=Z.cross(a)
        center=(R+T)*.5
        w=(R-T).length
        for drop,size,depth in [(0,.22,.41),(.31,.23,.27),(.55,.075,.33),(3.58,.135,.28),(3.84,.23,.19),(7.28,.18,.32),(11.08,.17,.29)]:
            box(cop if drop in (0,3.58,7.28,11.08) else ash,center-Z*drop-a*.02-b*.049,a,b,w+.118,depth,size)
        strip(cop,T-b*.092-Z*.4,T-b*.092-Z*13.86,.133,.26)
        if k<5 or start!=0:
            for j in range(3):
                q=center-Z*(3.24+3.65*j)-b*.074
                if w>2.25:
                    for sg in [-1,1]:lancet(q+a*sg*.435,a,.556,2.12,False)
                else:lancet(q,a,.45,1.95,False)
        p=max(verts(o,o.data.polygons[roof+k]),key=lambda j:j.z)
        strip(patina,T,p,.081)
    pin(p,1.17)
# Recesses and cornice on the exposed central bay.
L,R=verts(o,o.data.polygons[522])[:2]
a=along(zset(L,0),zset(R,0));b=Z.cross(a)
for height in [16.35,20.38,24.38,28.43]:
    for t in [.182,.5,.818]:
        q=zset(L.lerp(R,t),height)-b*.106
        window(q,a,1.36,2.08,True)
for height in [14.35,22.19,26.22,29.88]:
    strip(cop,zset(L,height)-b*.12,zset(R,height)-b*.12,.15,.32)
# Spires: stone courses and hip trim follow the taper instead of projecting a planar map.
group='03 | Dressed turret caps'
stonecap=tint(lime,'Limestone | rain-washed spires',(.57,.61,.65),.43,(.62,1.12))
for o in list(s.objects):
    if not o.name.startswith('RCJ16 |') or o.type!='MESH' or o.data.users!=1:continue
    fs=[f for f in o.data.polygons if f.area>1 and len(f.vertices)==4 and .09<f.normal.z<.65 and name(o,f)=='pale weathered caps']
    apply(o,fs,stonecap)
    for f in fs:
        P,Q,R,S=verts(o,f)
        if min(S.z-P.z,R.z-Q.z)<1.8:continue
        n=f.normal.copy()
        stats['stone cap segments']+=1
        strip(ash,P+n*.016,S+n*.016,.072)
        strip(cop,P+n*.04,Q+n*.04,.124,.145)
        N=round((S.z-P.z)/.62)
        for j in range(1,N):
            h=j/N
            u0=P.lerp(S,h)+n*.006;u1=Q.lerp(R,h)+n*.006
            strip(ash if j%4 else cop,u0,u1,.022 if j%4 else .046,.036 if j%4 else .068)
            if h<.62:
                t=.36 if j%2 else .63
                strip(ash,u0.lerp(u1,t),P.lerp(S,(j+1)/N).lerp(Q.lerp(R,(j+1)/N),t)+n*.005,.016)
# Main hall: narrow lead rolls and ornate ridge cappings.
o=get('RCJ16 | 02 ')
P,Q,R,T=verts(o,o.data.polygons[9337]);N=o.data.polygons[9337].normal.copy()
strip(patina,R+Z*.05,T+Z*.05,.18,.23)
for j in range(1,10):
    t=j/10
    strip(patina,Q.lerp(P,t)+N*.022,R.lerp(T,t)+N*.022,.055,.065)
    if j%2==0:
        q=R.lerp(T,t)
        polyrod(bronze,q,q+Z*.48,.058,8,.016)
        polyrod(bronze,q+Z*.26,q+Z*.37,.103,8,.064)



group='04 | Strand slate and rainwater'
o=obj(485346074)
use(o,[82,83,88,89],slate);use(o,[0,1,2,3,85,87,90,91],warm)
L,R,T=verts(o,o.data.polygons[82]);P=verts(o,o.data.polygons[83])[2]
for p,q in [(P,L),(T,R),(R,L)]:strip(cap,p+Z*.04,q+Z*.04,.143,.156)
strip(iron,P,T,.163,.19)
for t in [.045,.949]:
    c=P.lerp(T,t)
    polyrod(iron,c,c-Z*4.11,.073)
    box(lead,c-Z*.11,X,Y,.245,.27,.23)
a=along(zset(T,0),zset(P,0));b=Z.cross(a)
for t in [.29,.681]:
    q=T.lerp(P,t)
    dormer(q+b*1.03+Z*.59,a,1.52,1.27,2.49,False)
stack(L.lerp(R,.64)-Z*.6,along(L,R),2.23,3,False)
o=obj(1374681350)
apply(o,[f for f in o.data.polygons if name(o,f)=='chalk' and f.index<14],buff)
o=obj(1374681346)
use(o,range(124,131),tar)
apply(o,[f for f in o.data.polygons if name(o,f)=='trim' and f.index>=131],ash)
for k in [131,132,133,134,135,136,137,138,139]:
    f=o.data.polygons[k];p=verts(o,f)
    if len(p)!=4 or abs(f.normal.z)>.01:continue
    A,B=sorted(p,key=lambda v:v.z)[2:]
    a=along(B,A);b=Z.cross(a)
    if b.dot(f.normal)>0:b=-b
    strip(patina,A+b*.142+Z*.034,B+b*.142+Z*.034,.087,.41)
    steps=int((B-A).length/1.14)
    for j in range(1,steps):
        q=B.lerp(A,j/steps)+Z*.08+b*.14
        strip(lead,q-b*.194,q+b*.194,.026)
    if k in (134,135,136):
        q=B.lerp(A,.9)-b*.095
        box(lead,q-Z*.24,a,b,.38,.28,.35)
        polyrod(iron,q-Z*.31,q-Z*5.1,.085)
        for h in [.56,2.65,4.77]:polyrod(zinc,q-Z*h,q-Z*(h+.1),.11)
def curb(q,a,l,w):
    boxring(patina,q+Z*.087,a,l+.17,w+.17,.178,.127)
    boxring(zinc,q+Z*.183,a,l+.18,w+.18,.047,.18)
def mushroom(q,h,r):
    polyrod(lead,q,q+Z*.18,r*1.8,12,r*1.26)
    polyrod(zinc,q,q+Z*h,r,16)
    polyrod(iron,q+Z*(h-.15),q+Z*h,r*1.1,16)
    polyrod(patina,q+Z*h,q+Z*(h+.11),r*1.65,16,.095)
for q,l,w in [(pt(322.13,130.77,25.106),5.48,2.42),(pt(336.01,120.57,25.106),4.62,2.03)]:
    curb(q,u,l+.18,w+.18)
for x,y,h in [(330.2,117.47,.64),(330.83,117.53,.47),(315.81,131.93,.77),(329.83,123.66,.36),(338.77,125.15,.62)]:
    mushroom(pt(x,y,25.105),h,.14)
# Soften glazing ends. Each end is built in the plane of its actual triangle.
group='05 | Gallery lanterns'
o=G('R259c | Temple galleries')
for idx in (3036,3160,3291,3352,5227,5288):
    f=o.data.polygons[idx];p,q,t=verts(o,f)
    a=along(p,q);b=Z.cross(a);n=b if (p-pt(268,120,0)).dot(b)>0 else -b
    n= v if idx in (3160,3352,5288) else -v
    apply(o,[f],glass if idx%2==0 else pane)
    for x,y in [(p,t),(q,t),(p,q)]:strip(patina,x+n*.047,y+n*.047,.076,.076)
    for f0 in [.19,.34,.66,.81]:
        lo=p.lerp(q,f0)
        hi=p.lerp(t,2*f0) if f0<.5 else q.lerp(t,2-2*f0)
        strip(zinc,lo+n*.046,hi+n*.046,.042)
    strip(patina,p.lerp(t,.35)+n*.041,q.lerp(t,.35)+n*.041,.042)
    c=(p+q)*.5
    strip(lead,p+n*.085-Z*.074,q+n*.085-Z*.074,.111,.15)
apply(o,[f for f in o.data.polygons if name(o,f)=='Roof glazing'],glass)
for c,l,w,h,z0 in [(pt(268.65,120.6,30.091),9.41,5.08,1.39,29.1),(pt(268.65,120.6,30.17)-u*.8-v*10.5,4.06,3.93,.86,29.1),(pt(274,79,29.32)+u*1.7+v*1.3,4.11,2.51,.77,28.55)]:
    curb(zset(c,z0),v,l+.17,w+.23)
    for side in [-1,1]:
        e=c+Z*.32-u*w*.5*side
        j=e.lerp(c+Z*(h+.3),.49)+Z*.018
        strip(zinc,j-v*l*.5,j+v*l*.5,.049)
        strip(patina,e-Z*.12-v*l*.5,e-Z*.12+v*l*.5,.091)
    boxring(lead,c+Z*.095,v,l+.24,w+.24,.067,.147)
    for t in [-1,1]:
        for r in [-1,1]:
            q=c+u*(w*.5+.07)*t+v*(l*.5+.07)*r
            strip(patina,zset(q,z0),q+Z*.31,.087)
# Lead aprons precisely fitted to the hipped geometry under the brick flues.
group='06 | Chimney flashings'
for x,y,h,l,w,run,zh,st in [(-9,.7,2.52,38.7,8.32,4.1,29.1,[(-9.5,-12.3),(-8.1,1.6),(-5.4,16.4)]),(8.95,1.58,2.81,40,9.42,4.5,29.1,[(7.5,-13.1),(8.8,1.8),(8.7,16)])]:
    def plane(dx,dy):
        return pt(268.65,120.60,zh)+u*dx+v*dy+Z*h*min(1-abs(dx-x)/(w*.5),(l*.5-abs(dy-y))/run)
    for xx,yy in st:
        d=.93 if (xx,yy) not in [(-9.5,-12.3),(-5.4,16.4),(8.7,16)] else .714
        for side in [-1,1]:
            for i in range(6):
                lo=yy+d*(i/3-1);hi=lo+d/3
                p=plane(xx+.358*side,lo);q=plane(xx+.358*side,hi)
                face(patina,[p,q,q+Z*.185,p+Z*.185])
                face(lead,[p+Z*.021,q+Z*.021,plane(xx+.551*side,hi)+Z*.021,plane(xx+.551*side,lo)+Z*.021])
            p,q=[plane(xx+.358*t,yy+d*side) for t in [-1,1]]
            face(patina,[p,q,q+Z*.219,p+Z*.219])
            strip(lead,p+Z*.196,q+Z*.196,.055)
for idx,col in enumerate([(.211,.070,.037),(.346,.116,.054),(.29,.133,.079),(.18,.081,.045)]):
    m=solid('Kiln toned flue '+str(idx),col,.76)
    nt=m.node_tree
    geo=nt.nodes.new('ShaderNodeNewGeometry')
    noise=nt.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=9
    nt.links.new(geo.outputs['Position'],noise.inputs['Vector'])
    mx=nt.nodes.new('ShaderNodeMixRGB');mx.inputs[1].default_value=(*[v*.54 for v in col],1);mx.inputs[2].default_value=(*[v*1.35 for v in col],1)
    nt.links.new(noise.outputs[0],mx.inputs[0]);nt.links.new(mx.outputs[0],bs(m).inputs[0])
    geo.location=(-740,290);noise.location=(-530,290);mx.location=(-295,290)
    for o1 in list(s.objects):
        if o1.type!='MESH' or not o1.name.startswith(('R259c |','R259 |')) or not any(q and 'Chimney clay ' in q.name for q in o1.data.materials):continue
        fs=[f for f in o1.data.polygons if 'Chimney clay ' in name(o1,f) and f.area<.25 and (round(avg(verts(o1,f)).x*.60)+round(avg(verts(o1,f)).y*.68))%4==idx]
        apply(o1,fs,m,False)
# Recess the vent house, retain its footprint, add cap stones, step flashing & rainheads.
group='07 | Strand vent room'
o=obj(161420157);g=G('R259c | Street and gable repairs')
for oo,ids in [(o,range(4063,4213)),(g,range(769,833))]:
    me=oo.data
    for j in {j for i in ids for j in me.polygons[i].vertices}:
        x=me.vertices[j]
        h=(oo.matrix_world@x.co).z
        if h>33.56:x.co.z-=min(.56,(h-33.56)*.201)
    me.update()
use(o,range(4069,4073),warm)
use(o,range(3937,3942),tar)
use(o,[4165,4166],lead)
apply(o,[o.data.polygons[i] for i in range(4171,4213)],patina)
P,Q,_,_=verts(o,o.data.polygons[4070]);axis=along(P,Q);deep=Z.cross(axis)
C=(P+Q)/2+deep*1.818
C.z=33.36
for dz,l,w,h,t,m in [(.21,4.34,3.76,.39,.131,lead),(.49,4.36,3.78,.099,.155,patina),(.61,4.31,3.75,.096,.15,old),(2.13,4.26,3.73,.08,.124,old),(2.24,4.32,3.78,.117,.116,cop),(2.42,4.44,3.89,.131,.122,lead)]:
    boxring(m,C+Z*dz,axis,l,w,h,t)
for sg in [-1,1]:
    q=C+axis*(sg*2.009)-deep*1.935
    box(lead,q+Z*2.28,axis,deep,.23,.215,.264)
    polyrod(iron,q+Z*.13,q+Z*2.22,.055)
    for z in [.37,1.58,2.07]:polyrod(patina,q+Z*z,q+Z*(z+.067),.076)
q=C+axis*.884-deep*1.953+Z*1.424
boxring(lead,q,axis,1.73,.128,.083,.065)
for side in [-1,1]:box(patina,q+axis*.851*side,axis,deep,.085,.144,1.47)
box(cop,q-Z*.73,axis,deep,1.91,.32,.115)
box(lead,q+Z*.742,axis,deep,1.91,.224,.12)
strip(zinc,q-Z*.69-deep*.06,q+Z*.69-deep*.06,.043)
curb(pt(313.52,154.86,33.365),axis,1.36,1.36)
curb(pt(310.32,157.03,33.365),v,1.89,.79)
curb(pt(313.98,162.13,33.365),axis,6.58,2.32)
for x,y,h in [(311.32,153.44,.48),(311.68,153.47,.31),(317.42,159.49,.66)]:
    mushroom(pt(x,y,33.366),h,.096)
for i in range(6):
    q=pt(310.33,154.89,33.365)+axis*(.36+1.28*i)
    strip(lead,q-deep*1.84,q+deep*5.97,.019,.024)

# Camera-space second pass: upper lights on unmodelled masonry returns.
group='09 | Inner quadrangle and clerestory'
def banded(o,ix,rows=2,step=3.55,face_m=ash,kind=1):
    use(o,[ix],face_m)
    _,_,R,L=verts(o,o.data.polygons[ix])
    a=along(L,R);b=Z.cross(a);w=(R-L).length
    if abs(a.z)>.01:return
    N=max(2,round(w/step))
    for drop,z,m,dep in [(.03,.23,cop,.39),(.3,.11,ash,.33),(.48,.09,lead,.22)]:
        box(m,(L+R)/2-b*.084-Z*drop,a,b,w+.23,dep,z)
    for i in range(N):
        for k in range(rows):
            p=L.lerp(R,(i+.5)/N)-b*.116-Z*(3.85+4.36*k)
            if kind==1:
                for sg in [-1,1]:lancet(p+a*sg*.53,a,.765,2.72,False)
                box(cop,p-Z*.165,a,b,2.35,.41,.17)
                box(cop,p+Z*2.99,a,b,2.27,.39,.138)
            else:window(p+Z*1.35,a,1.62,2.49,kind==0,True)
        if i%2==0:
            p=L.lerp(R,i/N)-b*.13
            box(ash,p-Z*(rows*2.18),a,b,.39,.48,rows*4.36)
            box(cop,p-Z*.29,a,b,.52,.67,.32)
            box(cop,p-Z*4.21,a,b,.52,.67,.22)
        if i%4==3:bar(lead,p:=L.lerp(R,i/N)-b*.23,p-Z*(rows*4.36+.9),.128)
    for k in range(rows):
        box(cop,(L+R)/2-b*.098-Z*(4.22+4.36*k),a,b,w+.05,.26,.14)
for ix in [892,1631,3907,413]:
    banded(court,ix,2,3.85,ash if ix!=3907 else old,0 if ix==3907 else 1)
banded(get('Fleet16 | N '),20,1,3.79,ash)
banded(obj(174793678),231,2,3.17,brick,2)
gable(pt(352.17,239.29,32.99),pt(362.48,238.22,32.99),pt(357.33,238.76,39.99),17.38)
gable(pt(356.91,288.75,34.75),pt(367.05,287.69,34.75),pt(361.98,288.22,41.75),35.03)
for L,R,T,n in [(pt(360.47,323.57,34.87),pt(356.91,288.75,34.75),pt(361.98,288.22,41.75),8),(pt(353.84,256.56,32.99),pt(352.17,239.29,32.99),pt(357.33,238.76,39.99),4)]:
    a=along(zset(L,0),zset(R,0));b=Z.cross(a)
    strip(iron,L-b*.14,R-b*.14,.153,.19)
    for j in range(n):
        q=L.lerp(R,(j+.5)/n)
        if j%4!=0:dormer(q+b*1.49+Z*2.01,a,1.39,1.44,1.76,False)
        else:
            q+=b*4.41+Z*5.53
            box(old,q+Z*1.41,a,b,1.7,1.15,3.82)
            for dz in [1.59,2.81,3.27]:box(cop,q+Z*dz,a,b,1.94,1.37,.211)
            for sg in [-1,0,1]:pot(q+a*.5*sg+Z*3.38,.137,.54)
# Original 5.46 metre Strand shaft and its existing chimney pots, fitted in-place.
group='10 | Strand chimney dressing'
f=get('Fleet16 | S · 222')
use(f,range(785,791),warm)
top=verts(f,f.data.polygons[786]);C=avg(top);a=along(top[0],top[1]);b=Z.cross(a)
for dz,w,h,m in [(-.025,1.39,.13,lead),(-.163,1.46,.19,cop),(-.35,1.28,.2,brick),(-.508,1.33,.091,old),(-.636,1.25,.09,old),(-2.95,1.236,.103,brick),(-3.17,1.245,.13,old),(-4.36,1.27,.15,lead),(-4.73,1.32,.64,patina),(-5.11,1.45,.14,lead)]:
    box(m,C+Z*dz,a,b,w,w+.082,h)
for sg in [-1,1]:
    for n,ax,dist in [(-a,b,.57),(-b,a,.606)]:
        box(old,C+n*dist+ax*.445*sg-Z*1.76,a,b,.126,.13,2.13)
# Far townscape, separate low-frequency values to retain atmospheric perspective.
group='08 | Skyline parapets'
farstone=[solid('Horizon stock %d'%i,col) for i,col in enumerate([(.16,.146,.134),(.193,.179,.161),(.114,.096,.082),(.171,.141,.119),(.122,.119,.116)])]
farroof=solid('Horizon slate',(.069,.08,.093))
farglass=[solid('Horizon glass %d'%i,col) for i,col in enumerate([(.052,.059,.066),(.079,.09,.108),(.093,.09,.085)])]
ledge=solid('Horizon bands',(.235,.216,.201))
o=get('CityLife | Distant London Skyline Belt')
for f in o.data.polygons:
    if len(f.vertices)!=4 or abs(f.normal.z)>.03 or f.area<400:continue
    pts=verts(o,f);c=avg(pts)
    if not (400<c.y<1650 and -.55<(c.x-270)/(c.y-80)<1.4):continue
    p,q,r,t=sorted(pts,key=lambda x:-x.z)
    if abs(p.z-q.z)>.5 or p.z-r.z<6:continue
    a=along(p,q);b=Z.cross(a)
    if b.dot(c-pt(270,80,40))<0:p,q=q,p;a=-a;b=-b
    if b.dot((c-pt(270,80,40)).normalized())<.16:continue
    L=(p-q).length
    if L<3:continue
    stats['skyline walls']+=1
    n=max(1,round(L/rng.uniform(11,17)));w=L/n
    for j in range(n):
        h=rng.uniform(.1,1.6);height=p.z-r.z
        m=rng.choice(farstone)
        cc=p.lerp(q,(j+.5)/n)-b*rng.uniform(.38,.7)+Z*h
        panel(m,cc-Z*(height+h)/2,a,w+.013,height+h)
        panel(ledge,cc-Z*.45-b*.102,a,w,.38)
        count=max(1,round(w/3.12))
        for k in range(int(min(41.8,height)/3.78)):
            for i in range(count):
                if rng.random()<.09:continue
                panel(rng.choice(farglass),cc+a*((i+.5)*w/count-w*.5)-Z*(2.5+3.78*k)-b*.1,a,1.39,1.86)
        if rng.random()<.49:
            hip(cc+b*3.5,a,w,7.15,rng.uniform(2.,3.5),farroof,1.3,False)
            box(m,cc+a*w*.35+b*3.23+Z*2.06,a,b,1.52,1.32,4.5)
        else:
            box(farroof,cc+Z*.09+b*.7,a,b,w+.03,1.72,.28)
            if rng.random()<.28:box(m,cc+b*2.2+Z*.86,a,b,w*.53,3.5,2.)
# A second row in the scenic belt breaks the flat run beneath the silhouette.
group='11 | Bloomsbury roofline'
for j in range(27):
    a=pt(1,rng.uniform(-.32,.26),0).normalized();b=Z.cross(a)
    q=pt(130+j*18.3,637+rng.uniform(-13,12),rng.uniform(11,22))
    m=rng.choice(farstone);w=rng.uniform(13,23)
    box(m,q-Z*15+b*6,a,b,w,12,30)
    box(ledge,q-Z*.49+b*5.9,a,b,w+.42,12.52,.35)
    hip(q+b*6,a,w+.23,12.26,rng.uniform(1.92,4.38),farroof,2.55,False)
    for t in [-1,1]:
        box(m,q+a*t*(w*.36)+b*6+Z*2.01,a,b,1.65,1.19,5.05)
    for k in range(5):
        for r in range(5):
            panel(rng.choice(farglass),q-b*.115-Z*(2.58+3.99*k)+a*(r-2)*w/5,a,1.56,2.2)
finish()
# Bake only the flight transform. Keep the original lens, vertical shift and optical settings.
s.frame_set(451);cam=s.camera
assert cam.name.startswith('R259 | Eastward continuation') and not cam.constraints
motion=[]
for fr in range(450,564):
    s.frame_set(fr)
    loc=cam.location.copy();rot=cam.rotation_euler.copy()
    t=min(1.,max(0.,((fr-451)/111-.12)/.88));t=t*t*(3-2*t)
    dh=6.3*t
    loc.z+=dh;loc.x-=1.9*t;rot.z-=.057*t
    rot.x+=.014*t
    rot.x-=math.atan2(dh,(202-loc.y)/cos(rot.z))
    motion.append((fr,loc,rot))
cam.animation_data_clear()
cam.name='R260 | Eastward continuation'
for fr,loc,rot in motion:
    cam.location=loc;cam.rotation_euler=rot
    cam.keyframe_insert(data_path='location',frame=fr)
    cam.keyframe_insert(data_path='rotation_euler',frame=fr)
act=cam.animation_data.action
for fc in (act.fcurves if hasattr(act,'fcurves') else act.layers[0].strips[0].channelbag(act.slots[0]).fcurves):
    for key in fc.keyframe_points:key.interpolation='LINEAR'
    fc.update()
s.render.engine='CYCLES'
s.cycles.device='GPU'
s.render.resolution_x=1920
s.render.resolution_y=1080
s.render.resolution_percentage=100
s.render.fps=30
s.render.fps_base=1.0
s.render.use_border=False
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_mode='RGB'
s.render.image_settings.color_depth='16'
s.render.image_settings.compression=12
s.render.use_persistent_data=False
s.render.use_motion_blur=True
s.render.motion_blur_shutter=.34
s.render.motion_blur_position='CENTER'
s.render.use_compositing=True
s.cycles.samples=32
s.cycles.use_adaptive_sampling=False
s.cycles.use_denoising=True
s.cycles.denoiser='OPENIMAGEDENOISE'
s.cycles.denoising_input_passes='RGB_ALBEDO_NORMAL'
s.cycles.denoising_prefilter='ACCURATE'
s.cycles.denoising_use_gpu=False
s.cycles.use_animated_seed=False
s.cycles.max_bounces=8
s.cycles.diffuse_bounces=4
s.cycles.glossy_bounces=4
s.cycles.transmission_bounces=6
s.cycles.transparent_max_bounces=8
s.cycles.volume_bounces=2
s.cycles.volume_step_rate=1.15
s.cycles.volume_max_steps=256
s.cycles.sample_clamp_indirect=10.0
s.cycles.caustics_reflective=False
s.cycles.caustics_refractive=False
s.cycles.blur_glossy=.5
s.frame_end=562

s.frame_start=451
s.frame_set(535)
s.render.filepath='//../renders/temple_r260/frames/R260_'
s['R260']='Court roofs | shot frames 150..261 | 30 fps | add 301 for scene frame'
stats['added groups']={k:len(v[1]) for k,v in bags.items()}
stats['image textures']=[im.name for im in D.images if im.source=='FILE' and im.packed_file]
(wd/'changes.json').write_text(json.dumps(dict(stats),ensure_ascii=False,indent=2),encoding='utf8')
bpy.context.preferences.filepaths.save_version=0
out=wd.parents[1]/'versions/KCL_Riverfront_dotR260_Courts.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
print('R260 READY',out,flush=True)

