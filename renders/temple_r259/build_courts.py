"""R259c, Courts details over the R259b master, in metres."""
import bpy,math,random,json
from mathutils import Vector
from math import sin,cos,pi
import numpy as np
D=bpy.data;s=bpy.context.scene
assert not D.collections.get('R259c | Strand roofscape')
collection=D.collections.new('R259c | Strand roofscape');s.collection.children.link(collection)
def mat(name):return D.materials['R259 | '+name]
def solid(name,rgb,rough=.65,metal=0):
    m=D.materials.new('R259c | '+name)
    m.use_nodes=True;m.diffuse_color=(*rgb,1)
    bs=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    bs.inputs[0].default_value=m.diffuse_color;bs.inputs['Roughness'].default_value=rough;bs.inputs['Metallic'].default_value=metal
    return m
slate=mat('Smoked slate | coursed');slate2=mat('Mottled slate | smaller gauge');brick=mat('Sooted red stock')
buff=mat('Grey buff brick');yellow=mat('Weathered London stock');lime=mat('Lime coping')
lead=mat('Dressed lead');cap=mat('Aged hip dressing');iron=mat('Blackened steel');glass=mat('Roof glazing')
clay=mat('Chimney clay 1');black=mat('Carbon and flue')
sash=solid('Painted timber',(.41,.365,.287))
brown=solid('Dark oak',(.072,.046,.029))
light=solid('Linen blind',(.243,.161,.089))
pane=solid('Smoked reflection',(.028,.039,.052),.225,.34)
dull=solid('Window shadow',(.018,.021,.025))
sky=[solid('Haze '+str(i),c) for i,c in enumerate([(.19,.185,.17),(.12,.141,.155),(.22,.19,.165),(.29,.271,.235),(.156,.15,.14)])]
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
        me=D.meshes.new('R259c | '+name)
        me.from_pydata(vv,[],ff);me.update()
        for m in mm:me.materials.append(m)
        me.polygons.foreach_set('material_index',np.asarray(mi,dtype=np.int32))
        uvpatch(me,me.polygons,[Vector(p) for p in vv])
        o=D.objects.new('R259c | '+name,me);collection.objects.link(o)
        print('BUILT',name,len(ff),flush=True)
def wall(origin,end,top,rows,bays,step,w,h,style=0,far=False):
    a=(end-origin).normalized();b=Z.cross(a)
    length=(end-origin).length
    c=(origin+end)*.5
    for dz,w0,h0,m in [(0,.41,.21,lime),(-.24,.26,.13,lime),(-.57,.15,.2,brick if style else buff),(-step,.24,.129,lime),(-2*step,.14,.125,lime)]:
        box(m,c+Z*(top+dz)-b*(w0*.34),a,b,length+.06,w0,h0)
    for i in range(bays):
        for j in range(rows):
            d=origin+a*((i+.5)*length/bays)+Z*(top-step*(j+.53)-.12)
            window(d,a,w,h,style!=1,far)
    for t in [0,length]:
        q=origin+a*t
        bar(iron,q+Z*(top-.18)-b*.22,q+Z*(top-rows*step)-b*.22,.123)
    return a,b
def fit(o,ids,m):
    me=o.data
    if not ids:return
    assert me.users==1
    if m.name not in me.materials:me.materials.append(m)
    ix=me.materials.find(m.name)
    for f in ids:f.material_index=ix
    uvpatch(me,ids,[o.matrix_world@v.co for v in me.vertices])
def obj(num):return next(o for o in s.objects if o.name.startswith('10 London | '+str(num)+' '))
def cladding(o,ids,m):fit(o,[o.data.polygons[i] for i in ids],m)
group='Temple galleries'
C=pt(268.65,120.60,29.10)
def loc(x,y):return C+u*x+v*y
# Twins either side of an existing long roof light
hip(loc(-9,.7),v,38.7,8.32,2.52,slate2,4.1)
hip(loc(8.95,1.58),v,40,9.42,2.81,slate,4.5)
for side,x,ys in [(1,13.03,[-9,-3.6,5.1,10.6]),(-1,-12.54,[-8,-2,6,11])]:
    for y in ys:dormer(loc(x,y)+Z*.19,v*side,1.69,1.53,3.0,side==1)
for x,y in [(-9,-18.21),(8.95,-17.83)]:
    dormer(loc(x,y)+Z*.20,u,2.11,1.67,3.44)
for x,y,h,n in [(-9.5,-12.3,3.44,3),(-8.1,1.6,3.51,4),(-5.4,16.4,2.96,3),(7.5,-13.1,3.86,4),(8.8,1.8,4.01,4),(8.7,16,3.88,3)]:
    stack(loc(x,y),v,h,n)
lantern(loc(0,0)+Z*.991,v,9.41,5.08,1.39)
hip(loc(.4,12)+Z*1.465,v,5.3,5.01,1.34,slate2)
lantern(loc(-.8,-10.5)+Z*1.07,v,4.06,3.93,.86)
for x in [-4.38,3.87]:bar(lead,loc(x,-18)+Z*.08,loc(x,19)+Z*.08,.26,.136)
C=pt(274,79,28.55)
hip(loc(-6.56,-.24),v,24,9.35,2.82,slate,3.3)
hip(loc(9.45,-2.2),v,28.6,7.14,2.37,slate2,3.1)
for x,y,h in [(-6.5,3.9,3.96),(10.3,5.7,3.63),(10,-9.4,3.58)]:stack(loc(x,y),v,h,4,False)
for x in [-6.56,9.45]:
    for y in [-5.63,.1,8.65]:
        side=1 if x<0 else -1
        dormer(loc(x+side*(4.02 if side>0 else 3.02),y)+Z*.25,v*side,1.78,1.39,3.04)
lantern(loc(1.7,1.3)+Z*.77,v,4.11,2.51,.77)
group='Strand returns'
A,B,E,F,G=[pt(x,y,0) for x,y in [(334.665,149.695),(336.34,132.553),(342.224,133.151),(343.424,123.472),(354.107,123.892)]]
o=obj(98485739)
cladding(o,[0,1],buff);cladding(o,[2,3],brick)
a,b=wall(A,B,32.81,3,6,3.34,1.32,1.88)
wall(B,E,32.81,3,2,3.34,1.29,1.89)
r,t=wall(E,F,32.81,3,3,3.34,1.48,1.86)
wall(F,G,32.81,3,4,3.34,1.29,1.91)
R=(A+B)/2+Z*33.17
box(buff,R+b*2.94-Z*.23,a,b,16.82,5.45,.49)
hip(R+b*2.94,a,16.82,5.45,2.53,slate,2.97)
for dx in [-5.48,-1.91,1.86,5.41]:dormer(R+a*dx+b*.87+Z*.49,a,1.42,1.40,1.69)
for dx in [-4.17,4.12]:stack(R+b*3.87+a*dx,a,3.43,4,False)
Q=(E+F)/2+Z*33.15
box(brick,Q+t*4.85-Z*.21,r,t,9.33,9.12,.47)
hip(Q+t*4.85,r,9.33,9.12,3.29,slate2,3.04)
for dx in [-2.58,0,2.58]:dormer(Q+r*dx+t*.99+Z*.32,r,1.47,1.34,2.54)
for dx in [2.85,5.73]:dormer(Q+r*4.24+t*dx+Z*.33,t,1.5,1.47,1.82)
stack(Q+t*6.57-r*1.98,t,3.96,4)
# Courtyard walls above the shopfronts
K=pt(323.06,148.48,0);L=pt(334.67,149.70,0)
a,b=wall(K,L,29.46,3,4,3.46,1.32,1.92)
wall(pt(322.6,154.81,0),K,29.46,3,2,3.46,1.21,1.92)
q=(K+L)*.5+b*3.07+Z*29.46
hip(q,a,11.43,5.94,2.22,slate2,2.6)
for x in [-3.32,0,3.32]:dormer(q+a*x-b*2.39+Z*.35,a,1.55,1.26,1.96)
stack(q+a*3.39+b*1.18,a,2.98,3,False)
group='Western flank and law courts'
o=obj(19057576)
cladding(o,[405,522,560,406],buff)
a,b=wall(pt(227.368,275.452,0),pt(260.333,272.214,0),30.14,4,11,4.01,1.52,2.35,0,True)
q=pt(227.368,275.452,30.147)
for j in range(7):dormer(q+a*(2.8+j*4.59)+b*1.21+Z*1.61,a,2.23,2.34,2.42)
for j in [3.25,13.56,23.24,30.07]:stack(q+a*j+b*4.26,a,9.44,5,False)
o=obj(2335557)
soft=slate2.copy();soft.name='R259c | Dark Welsh slate'
for node in soft.node_tree.nodes:
    if node.type=='NORMAL_MAP':node.inputs['Strength'].default_value=.28
    if node.label=='Rain staining':
        node.inputs[3].default_value=.43;node.inputs[4].default_value=.85
    if node.type=='BSDF_PRINCIPLED':node.inputs['Specular IOR Level'].default_value=.24
for building in [o,obj(19057576)]+[k for k in s.objects if k.name.startswith(('Fleet16 |','RCJ16 |')) and k.type=='MESH']:
    if building.data.users!=1:continue
    old=[x.name.split(' | ')[-1] for x in building.material_slots]
    fs=[p for p in building.data.polygons if p.area>1.6 and p.normal.z>.02 and old[p.material_index] in ('slate','Wet Welsh slate','grey','terracotta')]
    fit(building,fs,soft)
# Ridge vents and gable dormers along the east wing
a=pt(46.499,-4.337,0).normalized();b=Z.cross(a)
q=pt(371.572,196.029,33.464)
for dx in [4.53,10.2,15.83,21.46,27.09,32.72,38.35,43.3]:
    dormer(q+a*dx+b*1.03+Z*1.08,a,1.61,1.76,2.19,False)
for dx in [7.41,18.85,35.65]:
    stack(q+a*dx+b*4.36,a,7.54,4,False)
bar(cap,q+b*4.92+Z*6.05,q+a*46.46+b*4.92+Z*6.05,.21)
group='Street and gable repairs'
# Close the open upper edge between the principal eaves and the set-back flat deck.
a0,b0=pt(262.544,98.962,29.1),pt(280.434,101.466,29.1)
c0,d0=pt(280.108,102.897,29.1),pt(262.443,100.45,29.1)
face(lead,[a0,b0,c0,d0])
bar(cap,a0,b0,.137)
for t in [.17,.50,.83]:
    p=a0.lerp(b0,t)-Z*2.24
    window(p+Z*.93-v*.07,u,1.11,1.56)
# Inner return, masonry, flues, glazing.
wall(pt(310.447,150.619,0),pt(319.718,151.915,0),30.28,3,3,3.39,1.24,1.82)
bar(lime,pt(314.78,152.77,36.355),pt(319.07,153.26,36.355),.20)
hip(pt(316.74,154.79,36.49),u,4.55,3.77,1.26,slate2)
stack(pt(310.32,157.03,33.32),v,2.67,4,False)
lantern(pt(322.13,130.77,25.13),u,5.48,2.42,.77)
lantern(pt(336.01,120.57,25.13),u,4.62,2.03,.61)
# The narrow stone parapet in the original mesh had a nine-metre-high sliver of pitched roof.
court=obj(2335557)
me=court.data
inv=court.matrix_world.inverted()
for vert in me.vertices:
    p=court.matrix_world@vert.co
    if 273.5<p.x<282.3 and 245.9<p.y<248.3 and 38.1<p.z<47.26:
        p.z=38.087+(p.z-38.087)*.088;vert.co=inv@p
me.update()
ax=pt(8.228,-.866,0).normalized();ay=Z.cross(ax)
Q=pt(277.841,246.548,38.09)
box(lime,Q+ay*.602+Z*.32,ax,ay,8.53,1.44,.78)
box(lime,Q+ay*.602+Z*.795,ax,ay,8.73,1.62,.23)
for x in [-3.99,-2.08,0,2.08,3.99]:
    box(lime,Q+ay*.62+ax*x+Z*1.21,ax,ay,.89,1.31,.76)
for x in [-3.8,3.8]:
    box(lime,Q+ax*x-Z*3.22,ax,ay,.52,.56,8.17)
wall(pt(273.727,246.981,0),pt(281.955,246.115,0),38.06,2,3,4.79,1.55,2.94)
# Far west pavilion and the recessed great hall.
ax=pt(9.479,-.958,0).normalized();ay=Z.cross(ax)
q=pt(283.604,311.907,40.263)
wall(pt(278.864,312.386,0),pt(288.343,311.428,0),40.24,3,3,4.8,1.73,3.04)
for x in [-2.26,2.26]:
    dormer(q+ax*x+ay*.62+Z*2.0,ax,2.08,2.73,1.69)
for side in [-1,1]:
    p=q+ax*4.68*side
    bar(lime,p,p+ay*3.66+Z*9.04,.236)
    bar(iron,p+ay*3.66+Z*8.82,p+ay*3.66+Z*10.48,.118)
    box(lime,p+ay*3.66+Z*9.42,ax,ay,.36,.37,.61)
ax=pt(-4.428,-53.541,0).normalized()
ay=Z.cross(ax)
for dx in [10.2,17.4,24.6,31.8,39,46.2]:
    p=pt(314.109,297.768,39.003)+ax*dx+ay*1.96+Z*(2.38+dx*.013)
    dormer(p,ax,1.79,1.88,2.32,False)
bar(cap,pt(318.395,243.374,51.08),pt(323.361,296.91,51.08),.26)

group='West clerestory'
cladding(court,[449,453],lime)
a=pt(8.276,-.795,0).normalized();b=Z.cross(a)
P=pt(277.959,273.508,36.966)-b*.056
top=P+Z*11.02
for sign in [-1,1]:
    bar(lime,P+a*sign*4.19,top,.26)
    bar(cap,P+a*sign*4.32+Z*.078,top+Z*.27,.11)
bar(lime,P-a*4.17,P+a*4.17,.21)
bar(iron,top,top+Z*1.32,.071)
box(lime,top+Z*.21,a,b,.38,.38,.77)
for j in [-1,0,1]:
    q=P+a*(j*1.29)+Z*.51-b*.063
    h=4.56-abs(j)*1.24
    box(dull,q+Z*(h*.5),a,b,.89,.12,h)
    bar(sash,q-b*.084,q+Z*h-b*.084,.072)
    for sign in [-1,1]:
        bar(lime,q+a*(sign*.524),q+a*(sign*.524)+Z*h,.152)
        bar(lime,q+a*(sign*.524)+Z*h,q+Z*(h+.78),.152)
        face(dull,[q+a*(sign*.488)+Z*h,q+Z*h,q+Z*(h+.77)])
q=P+Z*7.09
ring=[q+(a*cos(i*pi/12)+Z*sin(i*pi/12))*.596 for i in range(24)]
face(pane,ring)
for i in range(24):bar(lime,ring[i-1],ring[i],.13)
for v0 in [a,Z]:bar(sash,q-v0*.57-b*.04,q+v0*.57-b*.04,.078)
group='Horizon terraces'
skyline=D.objects['CityLife | Distant London Skyline Belt']
me=skyline.data
for f in me.polygons:
    if f.normal.z<.95 or f.area<600 or len(f.vertices)!=4:continue
    p=[skyline.matrix_world@me.vertices[k].co for k in f.vertices]
    c=sum(p,Vector())*.25
    if c.z<8 or not (405<c.y<1750 and -1.1<(c.x-270)/(c.y-80)<1.72):continue
    a=(p[1]-p[0]).normalized();b=Z.cross(a)
    l=(p[1]-p[0]).length;w=(p[2]-p[1]).length
    if min(w,l)<14:continue
    if w>l:a,b,l,w=b,-a,w,l
    count=max(2,round(l/12.0))
    for i in range(count):
        span=l/count
        q=c+a*((i+.5-count/2)*span)-b*(w/2-7.4)
        height=rng.uniform(.7,5.62)
        m=rng.choice(sky[2:])
        box(m,q+Z*(height*.5-.05),a,b,span-.08,14.31,height+.1)
        hip(q+Z*height,a,span,14.34,rng.uniform(1.4,4.6),rng.choice(sky[:3]),3.61,False)
        if i%3==0:
            box(sky[1],q-b*7.12+Z*(height*.5),a,b,span*.81,.23,height*.47)
        if rng.random()<.76:box(sky[4],q+a*span*.34+Z*(height+2.35),a,b,1.81,1.52,6.04)
    for side in [-1,1]:
        for j in range(2):
            bar(sky[4],c-a*(l*.5)+b*(side*w*.50)-Z*(j*4.4+.32),c+a*(l*.5)+b*(side*w*.50)-Z*(j*4.4+.32),.36,.60)
        for j in range(max(1,int(l/4))):
            box(sky[1],c+a*(-l*.5+2+j*4)+b*side*w*.5-Z*2.53,a,b,1.88,.14,2.68)
finish()
s['R259c']='Strand and Courts, render this layer for frames 451-562 only.'
from pathlib import Path
wd=Path(__file__).parent
s.frame_start=451;s.frame_end=562;s.frame_set(512)
s.render.filepath='//../renders/temple_r259/courts_master/frame_'
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(wd.parents[1]/'versions/KCL_Riverfront_dotR259c_Courts.blend'),compress=True)
from pathlib import Path
import sys
wd=Path(__file__).parent
sys.path.insert(0,str(wd.parents[1]))
from render_golden_shots_pack import _m_cam as optics
optics.configure_cycles_cinema(s,1280,720,10)
s.render.image_settings.color_depth='8'
s.cycles.max_bounces=2;s.cycles.diffuse_bounces=1;s.cycles.glossy_bounces=1
s.render.use_motion_blur=False;s.render.use_compositing=False
s.render.use_persistent_data=True
for o in s.objects:
    if o.name.startswith('Pack |') and o.type!='LIGHT':o.hide_render=True
s.view_settings.exposure=-.12
for k in [61,111,0,25,85]:
    s.frame_set(451+k)
    s.render.filepath=str(wd/'courts_c'/f'{k:03}.png')
    bpy.ops.render.render(write_still=True)
