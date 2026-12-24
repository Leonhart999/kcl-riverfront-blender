"""Temple / Essex Street roof upgrade. Run with Blender 4.3 and the R258 RoofFlights master."""
import bpy,bmesh,sys,os,json,csv,math,random
from pathlib import Path
from math import sin,cos,pi,atan2,hypot
from mathutils import Vector
from collections import Counter,defaultdict
import numpy as np
sys.path.insert(0,os.environ.get('KCL_SHAPELY','D:/AI/scratch/kcl258-py311'))
import shapely as sh
from shapely.geometry import Polygon,Point,LineString
from shapely import affinity
wd=Path(__file__).resolve().parent
root=wd.parents[1]
texdir=root/'assets/temple_r259'
maps=json.loads((texdir/'files.json').read_text())
seen=json.loads((wd/'seen.json').read_text(encoding='utf8'))
s=bpy.context.scene; D=bpy.data
assert 'dotR258_RoofFlights' in bpy.data.filepath
s.frame_set(226)
rng=random.Random(2604)
col=D.collections.new('R259 | Temple roof trades')
s.collection.children.link(col)
images={};bags={};stats=Counter()
def simple(name,col,rough=.52,metal=.0):
 m=D.materials.new('R259 | '+name);m.use_nodes=True
 bs=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
 bs.inputs[0].default_value=(*col,1)
 bs.inputs['Roughness'].default_value=rough
 bs.inputs['Metallic'].default_value=metal
 m.diffuse_color=(*col,1)
 return m
def pbr(name,asset,size,mul,add,rough,metal=0,normal=.7,sat=1):
 m=simple(name,add,.5,metal)
 nt=m.node_tree
 bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
 bs.location=(640,60)
 next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL').location=(940,60)
 def node(typ,x,y,label):
    n=nt.nodes.new('ShaderNode'+typ);n.location=(x,y);n.label=label;return n
 def link(a,n,k):nt.links.new(a,n.inputs[k])
 def vop(op,a,b,x,y):
    n=node('VectorMath',x,y,op);n.operation=op;link(a,n,0);n.inputs[1].default_value=b
    return n.outputs[0]
 uv=node('UVMap',-1390,140,'Surface coordinates in metres');uv.uv_map='Temple metres'
 coords=vop('MULTIPLY',uv.outputs[0],(1/size,1/size,1),-1180,140)
 def image(key,y):
    fn=maps[asset][key]
    if fn not in images:
        im=D.images.load(str(texdir/fn),check_existing=True)
        im.colorspace_settings.name='sRGB' if key=='Diffuse' else 'Non-Color'
        im.pack()
        images[fn]=im
    n=node('TexImage',-970,y,asset+' / '+key);n.image=images[fn]
    n.interpolation='Linear';n.extension='REPEAT';link(coords,n,0)
    return n.outputs[0]
 color=image('Diffuse',650)
 h=node('HueSaturation',-653,650,'Base pigment');h.inputs['Saturation'].default_value=sat;link(color,h,'Color')
 tint=vop('MULTIPLY',h.outputs[0],mul,-446,650)
 tint=vop('ADD',tint,add,-238,650)
 noise=node('TexNoise',-650,367,'Uneven weather exposure');link(uv.outputs[0],noise,0)
 noise.inputs['Scale'].default_value=.52;noise.inputs['Detail'].default_value=4.3
 shade=node('MapRange',-426,357,'Rain staining')
 link(noise.outputs[0],shade,0)
 for i,a in enumerate((.27,.73,.50,1.24)):shade.inputs[i+1].default_value=a
 n=node('VectorMath',-8,632,'Patina');n.operation='SCALE';link(tint,n,0);link(shade.outputs[0],n,'Scale')
 ao=node('AmbientOcclusion',15,365,'Dirt in recesses');ao.samples=3;ao.inputs['Distance'].default_value=.29
 n2=node('MixRGB',303,523,'Sheltered surface');n2.blend_type='MULTIPLY';n2.inputs[0].default_value=.34;link(n.outputs[0],n2,1);link(ao.outputs[0],n2,2)
 link(n2.outputs[0],bs,0)
 r=image('Rough',292)
 rem=node('MapRange',-198,50,'Rain film');link(r,rem,0)
 for i,a in enumerate((.18,.89,*rough)):rem.inputs[i+1].default_value=a
 link(rem.outputs[0],bs,'Roughness')
 nm=node('NormalMap',-344,-275,'Scanned OpenGL normal')
 nm.uv_map='Temple metres';link(image('nor_gl',-120),nm,'Color');nm.inputs['Strength'].default_value=normal
 link(nm.outputs[0],bs,'Normal')
 if metal>.1:
    bs.inputs['Coat Weight'].default_value=.13;bs.inputs['Coat Roughness'].default_value=.33
 return m
slate=pbr('Welsh blue | staggered courses','roof_slates_03',4.74,(.39,.50,.62),(.009,.013,.023),(.28,.54),.05,.97,.25)
slate2=pbr('Mottled slates | small gauge','roof_slates_02',4.35,(.36,.445,.54),(.006,.012,.023),(.27,.52),.04,.85,.25)
lead=pbr('Weathered lead rolls','metal_plate_02',3.7,(1.12,1.33,1.56),(.054,.066,.079),(.28,.61),.40,.56,.085)
zinc=pbr('Oxidised zinc','metal_plate_02',2.5,(1.42,1.60,1.68),(.097,.119,.127),(.25,.55),.52,.42,.12)
brick=pbr('Sooted red stock','brick_4',1.49,(1.16,.83,.7),(.029,.012,.009),(.46,.74),0,.77,1.08)
red=pbr('Fired red brick','brick_4',1.49,(1.57,.77,.53),(.044,.015,.008),(.43,.71),0,.78,1.16)
stock=pbr('Weathered London stock','brick_wall_02',1.69,(.79,.65,.44),(.026,.017,.012),(.48,.77),0,.74,.72)
buff=pbr('Grey buff brick','brick_wall_02',1.72,(.47,.415,.33),(.022,.018,.016),(.44,.72),0,.74,.63)
stone=pbr('Lime coping','concrete_floor_worn_001',2.5,(2.8,2.4,2.05),(.18,.146,.103),(.42,.71),0,.58,.35)
felt=pbr('Bituminous roof','asphalt_03',3.27,(1.5,1.9,2.4),(.031,.04,.05),(.39,.66),0,.72,.07)
soot=simple('Carbon and flue',(.011,.009,.009),.88)
putty=simple('Lime flaunching',(.31,.274,.22),.8)
iron=simple('Blackened steel',(.053,.068,.076),.38,.58)
seam=simple('Dull lead seam',(.144,.169,.184),.52,.46)
shadow=simple('Joint',(.039,.048,.06),.64)
flash=simple('Folded apron',(.155,.177,.184),.38,.44)
glass=simple('Roof glazing',(.046,.085,.116),.218,.38)
glint=simple('Roof glazing | sky',(.094,.135,.167),.235,.45)
for m in (glass,glint):
 b=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
 b.inputs['Coat Weight'].default_value=.65;b.inputs['Coat Roughness'].default_value=.11
clay=[simple('Chimney clay '+str(i),a,.6) for i,a in enumerate([(.44,.145,.067),(.31,.107,.047),(.54,.208,.081),(.31,.167,.109)])]
X,Y,Z=[Vector(x) for x in [(1,0,0),(0,1,0),(0,0,1)]]
def face(key,m,pts,smooth=False):
    vv,ff,mm,ids,sm=bags.setdefault(key,([],[],[],[],[]))
    if m not in mm:mm.append(m)
    ids.append(mm.index(m));ff.append(tuple(range(len(vv),len(vv)+len(pts))))
    vv.extend(tuple(v) for v in pts)
    sm.append(smooth)
def block(key,m,center,u,v,l,w,h):
    a=u*(l/2);b=v*(w/2);c=u.cross(v).normalized()*(h/2)
    ps=[center+x*a+y*b+z*c for z in (-1,1) for x,y in ((-1,-1),(1,-1),(1,1),(-1,1))]
    for ids in [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]:
        face(key,m,[ps[i] for i in ids])
def rail(key,m,a,b,r,n=8):
    delta=b-a
    if delta.length<.008:return
    d=delta.normalized()
    u=d.cross(Z if abs(d.z)<.92 else X).normalized()*r;v=d.cross(u)
    profile=[cos(i*2*pi/n)*u+sin(i*2*pi/n)*v for i in range(n)]
    for i in range(n):
        q,h=profile[i-1],profile[i];face(key,m,[a+q,a+h,b+h,b+q],True)
    face(key,m,[a+q for q in reversed(profile)]);face(key,m,[b+q for q in profile])
def pot(C,h,r,variant):
    mat=rng.choice(clay)
    pts=[(1.52,-.007,putty),(1.21,.047,putty),(1.12,.063,mat),(1.12,.095,mat),(1.01,.112,mat),(.91,h-.124,mat),(.96,h-.11,mat),(.97,h-.087,mat),(.92,h-.083,mat)]
    if variant%3==0:pts.extend([(1.13,h-.053,mat),(1.13,h-.011,mat)])
    else:pts.extend([(1.025,h-.038,mat),(1.035,h-.009,mat)])
    pts.extend([(.96,h,mat),(.72,h,mat),(.7,h-.026,soot),(.69,h-.23,soot)])
    unit=[Vector((cos(i*pi/10),sin(i*pi/10),0)) for i in range(20)]
    prev=None
    for radius,z,m in pts:
        ring=[C+b*(r*radius)+Z*z for b in unit]
        if prev:
            for i in range(20):face('Fired clay flues',m,[prev[i-1],prev[i],ring[i],ring[i-1]])
        prev=ring
    face('Fired clay flues',soot,ring)
    stats['open flues']+=1
def lantern(center,u,v,l,w):
    key='Conservation rooflights'
    ht=min(.35,w*.255)
    C=center+Z*.025
    block(key,iron,C,u,v,l+.10,w+.105,.083)
    block(key,flash,C-Z*.036,u,v,l+.19,w+.175,.044)
    count=max(2,min(8,round(l/.54)))
    for sign in (-1,1):
        a=C+sign*w*.5*v+Z*.045
        uphill=Z*ht-sign*w*.5*v
        length=uphill.length
        for i in range(count):
            m=glass if (i+int(center.x))%4 else glint
            b=a+u*(l*((i+.5)/count-.5))
            block(key,m,b+uphill*.5,u*sign,uphill.normalized(),l/count-.02,length,.024)
        for i in range(count+1):
            b=a+u*(l*(i/count-.5))+Z*.016
            rail(key,iron,b,b+uphill,.023 if i not in [0,count] else .029)
        rail(key,iron,a-u*l/2,a+u*l/2,.037)
        for i in [-1,1]:
            q=C+u*l*.5*i+Z*.045
            face(key,iron,[q,q+sign*w*.5*v,q+Z*ht])
    top=C+Z*(ht+.056)
    rail(key,seam,top-u*(l/2+.033),top+u*(l/2+.033),.043)
    stats['roof lanterns']+=1
# Secondary rooftop fittings. Clip to unobstructed deck patches, away from glazing.
service_sites=[]
def details(C,u,v,seed):
    key='Plumbing and air bricks'
    z=C.z
    if seed%3==0:
        block(key,shadow,C+Z*.035,u,v,.74,.62,.07)
        block(key,flash,C+Z*.205,u,v,.59,.48,.31)
        for sign in [-1,1]:
            a=C+v*(sign*.244)
            block(key,soot,a+Z*.212,u,v,.48,.027,.232)
            for j in range(4):
                block(key,seam,a+v*(sign*.021)+Z*(.14+j*.05),u,v,.483,.033,.013)
        block(key,seam,C+Z*.397,u,v,.72,.6,.093)
        stats['louvred vents']+=1
    else:
        rail(key,shadow,C,C+Z*.051,.238,16)
        rail(key,flash,C+Z*.05,C+Z*.135,.166,16)
        h=.46+seed%4*.087
        rail(key,iron,C+Z*.09,C+Z*h,.087,16)
        for j in [h-.17,h-.078]:
            rail(key,flash,C+Z*j,C+Z*(j+.035),.102,16)
        rail(key,soot,C+Z*h,C+Z*(h+.11),.104,16)
        rail(key,seam,C+Z*(h+.11),C+Z*(h+.158),.17,16)
        stats['vent stacks']+=1
def aerial(C,u,v):
    key='Aerials'
    a=C+Z*1.85
    rail(key,iron,C-Z*.07,a,.024)
    for k in [.08,.2]:rail(key,flash,C+Z*k,C+Z*(k+.03),.042)
    rail(key,seam,a-u*.62,a+u*.69,.019)
    for j in range(7):
        b=a+u*(j*.19-.53)
        w=.33-.022*j
        rail(key,iron,b-v*w,b+v*w,.012,6)
    rail(key,iron,C-u*.34,C+Z*.51,.018,6)
    rail(key,iron,C+u*.34,C+Z*.51,.018,6)
    stats['aerials']+=1
def service_pass():
    dg=bpy.context.evaluated_depsgraph_get()
    used=[]
    for key,z,P,axis,seed in service_sites:
        g=P.buffer(-.65)
        if g.is_empty:continue
        u=Vector((cos(axis),sin(axis),0));v=Z.cross(u)
        a,b,c,d=g.bounds
        rr=random.Random(seed+9)
        sites=[]
        for k in range(36):
            x,y=rr.uniform(a,c),rr.uniform(b,d)
            if not g.contains(Point(x,y)):continue
            if min([hypot(x-X,y-Y) for X,Y in used]+[12])<5.2:continue
            sites.append((P.exterior.distance(Point(x,y)),(x,y)))
        for _,(x,y) in sorted(sites)[:8]:
            cen=Vector((x,y,z))
            for i,j in [(0,0),(1,1),(-1,-1),(1,-1),(-1,1)]:
                h,loc,n,fi,o,_=s.ray_cast(dg,cen+u*i*.42+v*j*.36+Z*3.3,-Z,distance=3.55)
                if not h or abs(loc.z-z)>.009 or o.name!=key:break
            else:
                if seed in [98485737,244884788,244884785,428744489] and not any(k==key for _,_,k in placed_ant):
                    aerial(cen,u,v);placed_ant.append((x,y,key))
                else:details(cen,u,v,seed)
                used.append((x,y));break
placed_ant=[]

def flat_parts(g):
    if g.is_empty:return
    if g.geom_type=='Polygon':
        yield g
    elif hasattr(g,'geoms'):
        for a in g.geoms:yield from flat_parts(a)
def rods(g):
    if g.is_empty:return
    if g.geom_type=='LineString':
        yield g
    elif hasattr(g,'geoms'):
        for a in g.geoms:yield from rods(a)
def standing_seams(poly,z,kind,obstacles,o):
    if poly.area<1.8:return
    p=poly.buffer(-.052,join_style=2)
    if p.is_empty:return
    box=list(poly.minimum_rotated_rectangle.exterior.coords)
    x,y=max(zip(box,box[1:]),key=lambda a:math.dist(*a))
    angle=atan2(y[1]-x[1],y[0]-x[0])
    u=Vector((cos(angle),sin(angle),0));v=Z.cross(u)
    if poly.area>21 and z>19:service_sites.append((o.name,z,poly,angle,int(o.name.split(' | ')[-1].split(' ')[0])))
    for ring in [p.exterior] if p.geom_type=='Polygon' else []:
        pts=list(ring.simplify(.03).coords)
        for a,b in zip(pts,pts[1:]):
            if math.dist(a,b)>.24:rail('Perimeter folds',flash,Vector((*a,z+.018)),Vector((*b,z+.018)),.027,6)
    for ob in obstacles:
        if ob[1]>=z-.01 and ob[1]<z+1.85 and p.intersects(ob[0]):p=p.difference(ob[0].buffer(.07))
    if p.is_empty:return
    P=affinity.rotate(p,-angle,origin=(0,0),use_radians=True)
    a,b,c,d=P.bounds
    pitch=.69+.063*(int(o.name.split(' | ')[1].split(' ')[0])%4) if kind=='lead' else .63 if kind=='zinc' else 1.23
    count=max(2,round((d-b)/pitch))
    def lines(g,major):
        for seg in rods(P.intersection(g)):
            if seg.length<.14:continue
            f,l=[u*x+v*y+Z*(z+.006) for x,y in [seg.coords[0],seg.coords[-1]]]
            step=(l-f).normalized()
            if kind=='felt':
                block('Felt laps',shadow,(l+f)/2,step,Z.cross(step),seg.length,.018,.009)
            elif major:
                block('Standing ribs',shadow,(l+f)/2,step,Z.cross(step),seg.length,.044,.018)
                rail('Standing ribs',seam,f+Z*.022,l+Z*.022,.0185,8)
                stats['standing seams']+=1
            else:
                block('Sheet laps',flash,(f+l)/2,step,Z.cross(step),seg.length,.024,.013)
    for j in range(1,count):
        off=b+(d-b)*j/count;lines(LineString([(a-1,off),(c+1,off)]),True)
    for j in np.arange(a+2.7,c-.16,2.8 if kind!='felt' else 5.35):
        lines(LineString([(j,b-1),(j,d+1)]),False)
    stats['seamed decks']+=1
def slopes(ps,n,k):
    # Cap ridge and verge edges, sink a half-round gutter beneath the eaves.
    for a,b in zip(ps,ps[1:]+ps[:1]):
        size=(a-b).length
        if size<1.3:continue
        if abs(a.z-b.z)<.025:
            if a.z>min(p.z for p in ps)+.18:
                rail('Roll tops',flash,a+Z*.025,b+Z*.025,.063,10)
            else:
                vec=Vector((n.x,n.y,0)).normalized()*.058-Z*.037
                rail('Eaves',iron,a+vec,b+vec,.064,10)
                if size>3:
                    for j in range(1,round(size/.91)):
                        b0=a.lerp(b,j/round(size/.91))+vec
                        rail('Eaves',flash,b0-(b-a).normalized()*.016,b0+(b-a).normalized()*.016,.072)
        elif abs(a.z-b.z)>.6:
            rail('Folded verges',flash,a+n*.014,b+n*.014,.038)
    stats['slate pitches']+=1
def roof_window(P,n):
    for a,b in zip(P,P[1:]+P[:1]):rail('Glazing ironwork',iron,a+n*.017,b+n*.017,.032)
    P=sorted(P,key=lambda q:q.z)
    a,b,c,d=P
    if (a-c).length>(a-d).length:c,d=d,c
    num=max(1,int((a-b).length/.63))
    for j in range(1,num):
        rail('Glazing ironwork',iron,a.lerp(b,j/num)+n*.018,c.lerp(d,j/num)+n*.018,.019)
def finalize():
    for name,(v,f,ma,ix,sm) in bags.items():
        me=D.meshes.new('R259 | '+name);me.from_pydata(v,[],f);me.validate(verbose=False);me.update()
        for m in ma:me.materials.append(m)
        me.polygons.foreach_set('material_index',np.asarray(ix,dtype=np.int32))
        ob=D.objects.new('R259 | '+name,me);col.objects.link(ob)
        stats['new faces']+=len(me.polygons)
    print('DETAILS',dict(stats),flush=True)
def mesh_pass(o,entry):
    me=o.data
    assert me.users==1 and all(abs(x-1)<.0001 for x in o.scale)
    names=[slot.material.name.split(' | ')[-1] for slot in o.material_slots]
    sl=slate2 if int(o.name.split(' | ')[-1].split(' ')[0])%4==0 else slate
    targets={'slate_dark':sl,'slate':sl,'lead':lead,'zinc':zinc,'brick':brick,'brick_red':red,'stock':stock,'brick_dark':buff,'roof_pale':felt,'felt':felt,'skylight':glass,'stone_warm':stone,'stone':stone,'gravel':felt}
    me.materials.append(felt);flat_index=len(me.materials)-1;names.append("felt")
    uv=me.uv_layers.new(name='Temple metres')
    me.uv_layers.active=uv
    surfaces=defaultdict(list);obstacles=[];caps=[];pots=[]
    shift=rng.random()*11
    verts=[o.matrix_world@v.co for v in me.vertices]
    for f in me.polygons:
        k=names[f.material_index]
        n=(o.matrix_world.to_3x3()@f.normal).normalized()
        if k not in targets and k not in ('terracotta','trim','ivory','chalk','grey'):continue
        pts=[verts[i] for i in f.vertices]
        if n.z>.995 and k in ['grey','chalk','trim','stone_warm','stock','brick'] and f.area>6.0 and min(a.z for a in pts)>19.5:
            f.material_index=flat_index;k='felt'
        if k in targets:
            if abs(n.z)>.996:
                a=X;b=Y
            else:
                a=Z.cross(n).normalized();b=n.cross(a).normalized()
            for i,pt in zip(f.loop_indices,pts):
                uv.data[i].uv=(a.dot(pt)+shift,b.dot(pt))
        if max(p.z for p in pts)<17 or min(p.x for p in pts)>355 or max(p.y for p in pts)<78:continue
        center=sum(pts,Vector())/len(pts);z=center.z
        if k=='terracotta' and len(pts)>=7 and abs(n.z)>.98 and .012<f.area<.09:
            pots.append(center);continue
        if k in ('slate_dark','slate') and .10<n.z<.97 and f.area>2 and len(pts)<=5:slopes(pts,n,k)
        if k=='skylight' and len(pts)==4 and .28<n.z<.975 and f.area>.4:
            roof_window(pts,n);continue
        if n.z<.998:continue
        if len(pts)==4:
            axis1=pts[1]-pts[0];axis2=pts[3]-pts[0]
            if axis1.length<axis2.length:axis1,axis2=axis2,axis1
            l,w=axis1.length,axis2.length
            if w<.05:continue
            u=axis1.normalized();v=Z.cross(u).normalized()
            if abs(axis2.normalized().dot(u))<.015:
                P=Polygon([(a.x,a.y) for a in pts])
                if k=='skylight' and .34<w<5.6 and l<10:
                    lantern(center,u,v,l,w);obstacles.append((P,z))
                if k in ('lead','zinc') and .38<w<1.62 and .59<l<2.9 and z>19.5:
                    for a,b in zip(pts,pts[1:]+pts[:1]):rail('Small flashing',seam,a+Z*.015,b+Z*.015,.024,6)
                if k in ('trim','stone_warm','stone','ivory','chalk','grey') and .55<w<1.95 and .96<l<4.3:caps.append((center,u,v,l,w,P))
        if k in ('lead','zinc','felt','roof_pale') and f.area>.16 and z>18.4:
            P=Polygon([(a.x,a.y) for a in pts])
            if P.is_valid:surfaces[k if k!='roof_pale' else 'felt',round(z,3)].append(P)
    for C in pots:
        h=.55*rng.uniform(.94,1.12);r=rng.uniform(.115,.131)
        pot(C-Z*.55,h,r,round(C.x*13))
    for center,u,v,l,w,P in caps:
        if not any(abs(c.z-center.z-.55)<.024 and P.contains(Point(c.x,c.y)) for c in pots):continue
        obstacles.append((P,center.z))
        block('Oversailing courses',putty,center+Z*.015,u,v,l-.083,w-.078,.037)
        block('Oversailing courses',iron,center-Z*.208,u,v,l-.045,w-.045,.029)
        for dz in [.295,.436]:
            block('Oversailing courses',rng.choice(clay),center-Z*dz,u,v,l-.14,w-.14,.067)
        stats['chimney caps']+=1
    if pots:
        bm=bmesh.new();bm.from_mesh(me)
        remove=[f for f in bm.faces if names[f.material_index]=='terracotta' and len(f.verts)>=7 and any(((o.matrix_world@f.calc_center_median())-C).length<.01 for C in pots)]
        for f in remove:
            bmesh.ops.delete(bm,geom=[f],context='FACES_ONLY')
        # Retire only old shaft walls belonging to the pots, leaving other ceramic details intact.
        remove=[]
        for f in bm.faces:
            if names[f.material_index]!='terracotta':continue
            cen=o.matrix_world@f.calc_center_median()
            if any(hypot(cen.x-C.x,cen.y-C.y)<.135 and .01<C.z-cen.z<.551 for C in pots):remove.append(f)
        bmesh.ops.delete(bm,geom=remove,context='FACES')
        bm.to_mesh(me);bm.free()
    for (key,z),pieces in surfaces.items():
        for poly in flat_parts(sh.union_all(pieces,grid_size=.002)):
            standing_seams(poly,z,key,obstacles,o)
    for i,k in enumerate(names):
        if k in targets:me.materials[i]=targets[k]
    me.update()
    print('REBUILT',o.name,len(pots),flush=True)
    stats['building meshes']+=1
for name,entry in seen.items():
    if not name.startswith('10 London'):continue
    mesh_pass(D.objects[name],entry)
service_pass()
finalize()
s['R259 survey']='Temple / Essex Street. 15 key poses sampled. Rebuilt roof details and local metre UVs.'
s['R259 details']=json.dumps(dict(stats))
(wd/'details.json').write_text(json.dumps(dict(stats),indent=2))
s.frame_start=151;s.frame_end=300;s.frame_set(226)
s.render.filepath='//../renders/temple_r259/masters/frame_'
s.render.fps=30;s.render.resolution_percentage=100
s.render.resolution_x=1920;s.render.resolution_y=1080;s.cycles.samples=32
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(root/'versions/KCL_Riverfront_dotR259_Temple.blend'),compress=True)

