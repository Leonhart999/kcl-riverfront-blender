# -*- coding: utf-8 -*-
"""
KCL | A River of Stone.   Architecture in metres, independent of UI context.
Source register and interpretive bounds:
Historic England NHLE 1237041: principal materials, 25-bay east collegiate
range, central & end orders, 45-bay Chambers river front and two pediments.
https://historicengland.org.uk/listing/the-list/list-entry/1237041
1830 KCL Statement of Proceedings, plan plate: 304 ft west facade.
https://archive.org/details/b22390522
Hall McKnight as-built image sheet (2022): stock-brick opposing ranges,
stone colonnade, arcade proportions, openings and modern interventions.
https://eu-architecturalheritage.org/uploads/award/sheets/a/1679048512KBJT_AHI_Award_Quad_HallMcKnight_BuiltHeritage_01.pdf
https://commons.wikimedia.org/wiki/File:KCL_embankment_facade.jpg
https://commons.wikimedia.org/wiki/File:KCL_Strand_Campus_Somerset_House.jpg
Footprints informed by OpenStreetMap contributors, refs/site_grid.json, ODbL 1.0.
Palladian screen: https://commons.wikimedia.org/wiki/File:King%27s_Building_and_Strand_quad.jpg
All other lengths, ornaments, slots, roof construction, curtain occupancy,
bay distribution, screen depth and urban closure are artistic estimates;
not a survey, BIM model, or exact historic inventory. No image billboards.
Function builds in current scene; does not reset anything, save or render.
"""
import bpy, math, random
from math import sin,cos,pi,sqrt,atan2,hypot

# Layered construction. +u is viewer's right; +d is inward into the facade.
# Mesh primitives are batched by address/layer, never one-object-per-pane.
class _M:
    def __init__(self,collection,materials,rng):
        self.c=collection; self.m=materials; self.r=rng
        self.frame(0,0,1,0,0)
        self.v=[]; self.f=[]; self.i=[]; self.s=[]
        self.names=[]; self.objects=[]
    def frame(self,x,y,c=1,s=0,z=0):
        self.xy=(x,y,c,s,z)
    def pt(self,u,d,h):
        x,y,c,s,z=self.xy
        return x+c*u-s*d,y+s*u+c*d,z+h
    def add(self,verts,faces,m,smooth=False):
        start=len(self.v)
        self.v.extend(self.pt(*p) for p in verts)
        if m not in self.names:self.names.append(m)
        mid=self.names.index(m)
        self.f.extend([tuple(start+j for j in f) for f in faces])
        self.i.extend([mid]*len(faces))
        self.s.extend([smooth]*len(faces))
    def flush(self,name,bevel=0):
        if not self.f:return
        me=bpy.data.meshes.new(name)
        me.from_pydata(self.v,[],self.f)
        for mn in self.names:me.materials.append(self.m[mn])
        me.polygons.foreach_set('material_index',self.i)
        me.polygons.foreach_set('use_smooth',self.s)
        me.update()
        ob=bpy.data.objects.new(name,me)
        self.c.objects.link(ob); self.objects.append(ob)
        if bevel:
            b=ob.modifiers.new('Dressed arris | {:.1f} mm'.format(bevel*1000),'BEVEL')
            b.width=bevel; b.segments=2; b.limit_method='ANGLE'; b.angle_limit=0.65
            b.use_clamp_overlap=True; b.harden_normals=True
        self.v=[]; self.f=[]; self.i=[]; self.s=[]; self.names=[]
    def box(self,u,d,h,w,t,a,m):
        if min(w,t,a)<=.00001:return
        L=u-.5*w;R=u+.5*w;F=d-.5*t;B=d+.5*t;k=h-.5*a;q=h+.5*a
        self.add([(L,F,k),(R,F,k),(R,B,k),(L,B,k),(L,F,q),(R,F,q),(R,B,q),(L,B,q)],
                 [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],m)
    def panel(self,pts,d,t,m):
        # CCW in elevation = outward front normal (toward viewer).
        if sum(p[0]*q[1]-p[1]*q[0] for p,q in zip(pts,pts[1:]+pts[:1]))<0:pts=pts[::-1]
        n=len(pts)
        self.add([(u,y,h) for y in (d,d+t) for u,h in pts],
                 [tuple(range(n)),tuple(reversed(range(n,n*2)))]+[(i,i+n,(i+1)%n+n,(i+1)%n) for i in range(n)],m)
    def rule(self,u,h,v,k,d,w,t,m):
        l=hypot(v-u,k-h)
        if l<.0001:return
        x=(h-k)*w*.5/l; y=(v-u)*w*.5/l
        self.panel([(u+x,h+y),(u-x,h-y),(v-x,k-y),(v+x,k+y)],d,t,m)
    def ring(self,u,h,r,R,d,t,m,n=18,a=0,b=pi,split=0):
        if split:
            for j in range(n):
                t0=a+(b-a)*(j+.5*split)/n;t1=t0+(b-a)*(1-split)/n
                self.panel([(u+rad*cos(ti),h+rad*sin(ti)) for rad,ti in [(r,t0),(R,t0),(R,t1),(r,t1)]],
                           d-.0024*(j%3),t,m)
        else:
            pts=[(u+r0*cos(theta),yd,h+r0*sin(theta))
                 for j in range(n+1) for theta in (a+(b-a)*j/n,) for yd in (d,d+t) for r0 in (r,R)]
            fs=[(0,2,3,1),(4*n,4*n+1,4*n+3,4*n+2)]
            for j in range(n):
                i=4*j
                fs.extend([(i,i+1,i+5,i+4),(i+2,i+6,i+7,i+3),(i+1,i+3,i+7,i+5),(i,i+4,i+6,i+2)])
            self.add(pts,fs,m)
    def lathe(self,u,d,h,profile,m,n=12,flute=0):
        # Lathe profile (height,radius), from lower to upper.
        pts=[(u+r*(1-flute*(j%2))*cos(2*pi*j/n),d+r*(1-flute*(j%2))*sin(2*pi*j/n),h+z)
             for z,r in profile for j in range(n)]
        fs=[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i)
            for j in range(len(profile)-1) for i in range(n)]
        fs.extend([tuple(reversed(range(n))),tuple(range(len(pts)-n,len(pts)))])
        self.add(pts,fs,m,not flute)
    def cap(self,u,d,h,w,t,profile,m='trim'):
        for dz,ww,a in profile:
            self.box(u,d-ww*.5,h+dz,w+ww, t+ww,a,m)
    def rough(self):
        r=self.r.random()
        return 'trim' if r<.58 else ('bath' if r<.73 else ('damp' if r<.89 else 'ashlar'))

def _local_materials(mats):
    m={}
    def mat(k,name,color,rough=.52,metal=.0,lux=0.0):
        ma=bpy.data.materials.get('KCL · '+name)
        if ma is None:
            ma=bpy.data.materials.new('KCL · '+name); ma.use_nodes=True
            ma.diffuse_color=(*color,1)
            p=next(n for n in ma.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
            p.inputs['Base Color'].default_value=(*color,1)
            p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal
            if lux:
                p.inputs['Emission Color'].default_value=(*color,1);p.inputs['Emission Strength'].default_value=lux
        m[k]=ma
    for k,c in dict(portland=(.48,.437,.37),trim=(.51,.49,.439),stock=(.29,.229,.158),iron=(.035,.045,.048),
                    slate=(.071,.09,.114),wood=(.106,.047,.026),glass=(.054,.081,.101),glass_lit=(.46,.31,.176),
                    brass=(.46,.298,.102),bronze=(.08,.116,.091),white=(.76,.77,.73),granite=(.18,.20,.21)).items():
        if mats and hasattr(mats,'get') and isinstance(mats.get(k),bpy.types.Material):m[k]=mats.get(k)
        else:mat(k,k,c,.17 if k.startswith('glass') else .65,.38 if k in ('iron','brass','glass') else .0)
    mat('shadow','Cavity · charcoal',(.016,.019,.021),.9)
    mat('ashlar','Portland · fossil band',(.425,.405,.374),.74)
    mat('damp','Portland · salt line',(.321,.302,.256),.79)
    mat('bath','Portland · clean repair',(.561,.528,.464),.72)
    mat('stain','Wet ash · reveals',(.171,.174,.155),.8)
    mat('paint','Putty sash · old lead white',(.508,.492,.435),.41)
    mat('black','Black japan · enamel',(.014,.022,.021),.31,.34)
    mat('oak','Double doors · blue-green paint',(.018,.049,.049),.42,.08)
    mat('ruby','King’s · oxblood lacquer',(.437,.009,.021),.4)
    mat('copper','Verdigris · old lead',(.134,.222,.201),.62,.26)
    mat('honey','Occupied · incandescent',(.848,.524,.238),.22,.14,.85)
    mat('blues','Glazing · second reflection',(.044,.076,.103),.14,.55)
    mat('fog','Glazing · high overcast',(.137,.193,.224),.18,.44)
    mat('flax','Venetian blind · flax',(.245,.237,.193),.6)
    mat('ivy','Ivy · winter green',(.035,.071,.042),.65)
    mat('boxwood','Boxwood · clipped',(.08,.122,.043),.71)
    mat('leaves','Shrubs · silver tips',(.137,.19,.089),.78)
    mat('canvas','Canvas · winter covers',(.556,.516,.438),.8)
    mat('canvas2','Canvas · seams',(.414,.398,.358),.83)
    return m

def _sash(b,x,d,z,w,h,arched=False,main=False,filled=False,rows=4):
    # Recessed box sash. d = face of frame; h is height to spring if arched.
    box=b.box;r=.5*w
    face=b.r.choice(['glass']*6+['blues']*3+['fog']*2+['honey']+['glass_lit'])
    timber='paint' if not filled else 'oak'
    box(x,d+.066,z+h*.5,w,.087,h,'shadow')
    box(x,d+.014,z+h*.5,w-.054,.022,h-.044,face)
    if filled:
        for i in (-1,1):
            X=x+i*w*.245
            box(X,d-.015,z+h*.48,w*.47,.07,h*.955,timber)
            for ht,ph in ((.175,.235),(.453,.235),(.758,.264)):
                box(X,d-.063,z+h*ht,w*.39,.045,h*ph,'black')
                box(X,d-.092,z+h*ht,w*.334,.03,h*ph-.09,timber)
            box(x+i*.113,d-.116,z+1.1,.054,.11,.36,'brass')
            box(X,d-.121,z+.09,w*.399,.018,.087,'brass')
    else:
        if main and b.r.random()<.34:
            a=b.r.uniform(.09,.47)
            box(x,d-.014,z+h*(1-a*.5),w-.076,.013,h*a,'flax')
            box(x,d-.025,z+h*(1-a),w-.085,.014,.026,'iron')
        for i in (-1,1):
            box(x+i*w/6,d-.031,z+h*.5,.028,.043,h,timber)
        for j in range(1,rows):
            box(x,d-.037,z+j*h/rows,w,.049,.064 if j*2==rows else .026,timber)
    for X in (x-r,x+r):box(X,d-.028,z+h*.5,.083,.101,h+.077,timber)
    for Z in (z,z+h):box(x,d-.029,Z,w+.085,.103,.083,timber)
    if arched:
        top=z+h
        b.panel([(x+r*cos(j*pi/16),top+r*sin(j*pi/16)) for j in range(17)],d+.002,.075,face)
        b.ring(x,top,r-.041,r+.041,d-.089,.111,timber)
        for j in range(1,6):
            a=j*pi/6
            b.rule(x,top,x+r*cos(a),top+r*sin(a),d-.069,.032,.045,timber)
        b.ring(x,top,r*.31,r*.31+.033,d-.087,.044,timber,n=10)
    box(x,d-.097,z-.068,w+.338,.45,.117,'trim')
    box(x,d-.105,z-.129,w+.177,.36,.061,'stain')

def _stonearch(b,x,d,z,r,jamb,depth,high=False,thick=.39):
    # Stonework truly reaches through to the reveal; no face decal.
    spring=z+jamb;top=spring+r
    b.ring(x,spring,r,r+thick,d,depth,'damp',n=30)
    b.ring(x,spring,r+.025,r+thick+.011,d-.036,.095,'trim',n=19 if high else 13,split=.036)
    for sign in (-1,1):
        X=x+sign*(r+thick*.5)
        b.box(X,d+depth*.5,z+jamb*.5,thick,depth,jamb,'ashlar')
        n=max(5,round(jamb/.389))
        for i in range(n):
            b.box(X,d-.011,z+(i+.5)*jamb/n,thick-.014,.083,jamb/n-.014,b.rough())
        b.box(X,d-.058,spring,thick+.13,.181,.123,'trim')
        b.box(X,d-.042,spring-.125,thick+.09,.133,.064,'ashlar')
        b.box(X,d-.025,z+.16,thick+.11,.14,.314,'damp')
    b.ring(x,spring,r+.002,r+.056,d-.068,.093,'ashlar',n=24)
    w=.195 if high else .126
    b.panel([(x-w*.66,top-.043),(x+w*.66,top-.043),(x+w,top+thick+.11),(x-w,top+thick+.11)],d-.127,.21,'bath')
    b.box(x,d-.036,top+thick+.125,w*2.39,.232,.073,'trim')

def _pediment(b,x,d,h,w,ht):
    a=(x-w*.5,h);c=(x+w*.5,h);p=(x,h+ht)
    b.panel([a,c,p],d,.24,'ashlar')
    for side in (-1,1):
        for j,t,ww in [(0,.1,.119),(.119,.16,.084),(.199,.222,.054)]:
            b.rule(x+side*(w*.5+t*.81),h+j-.029,x,h+ht+j,d-t,ww,.21+t,'trim')
    b.box(x,d-.079,h,w+.176,.42,.114,'trim')
    b.box(x,d-.064,h-.087,w+.04,.349,.057,'damp')

def _col(b,x,d,z,h,r,pilaster=False,orders=True):
    # Plinth, three tori, slight entasis, two registers of leaves, volutes and abacus.
    bb=b.box
    bb(x,d,z+.136,2.82*r,2.58*r,.272,'damp')
    bb(x,d,z+.296,2.67*r,2.49*r,.105,'trim')
    if pilaster:
        bb(x,d,z+h*.51,r*1.919,r*1.68,h-.58,'trim')
        for t,w,a in [(.38,2.4,.115),(.493,2.08,.075),(h-.78,2.10,.093),(h-.47,2.35,.22),
                      (h-.267,2.49,.111),(h-.082,2.66,.161)]:
            bb(x,d,z+t,w*r,1.94*r,a,'trim')
        for i in range(-3,4):bb(x+i*r*.227,d-r*.848,z+h-.625,.049,.121,.193,'bath')
        return
    b.lathe(x,d,z,[(.316,1.22*r),(.39,1.3*r),(.448,1.23*r),(.473,1.11*r),(.541,1.08*r),(.582,1.15*r),(.637,r)],'trim',24)
    b.lathe(x,d,z,[(.633,r),(.75,r*1.017),(h*.353,r*.976),(h*.695,r*.919),(h-.97,r*.881)],'trim',36,.049 if orders else 0)
    b.lathe(x,d,z,[(h-1.02,r*.9),(h-.959,r*1.013),(h-.911,r*1.015),(h-.881,r*.896),
                    (h-.71,r*.934),(h-.419,r*1.19),(h-.317,r*1.212),(h-.276,r*1.27),(h-.228,r*1.24),
                    (h-.184,r*1.33)],'trim',18)
    if orders:
        for row in (0,1):
            for k in range(10):
                a=pi*(k+row*.5)/5
                u=x+r*(.895+.123*row)*cos(a);v=d+r*(.895+.123*row)*sin(a)
                b.lathe(u,v,z+h-.921+row*.231,[(0,.025),(.098,.082),(.198,.116),(.268,.086),(.309,.024)],'bath',6)
        for side in (-1,1):
            tx=x+side*.889*r
            b.ring(tx,z+h-.336,.052,.144,d-r*1.193,.14,'trim',n=14,b=2*pi)
            bb(tx,d-r*1.117,z+h-.336,.11,.083,.108,'damp')
    bb(x,d,z+h-.125,r*2.81,r*2.81,.201,'trim')
    bb(x,d,z+h-.023,r*3.01,r*3.01,.089,'bath')


def _rail(b,x,d,z,w,close=False):
    post=.348 if close else .422;h=.924 if close else 1.09; n=max(2,round((w-.36)/(.234 if close else .306)))
    b.box(x,d,z+.091,w,.318,.182,'damp')
    b.box(x,d,z+.198,w,.287,.075,'trim')
    b.box(x,d,z+h-.147,w,.26,.089,'ashlar')
    b.box(x,d,z+h-.056,w,.376,.108,'trim')
    for X in (x-w*.5,x+w*.5):
        b.box(X,d,z+h*.483,post,.372,h*.966,'portland')
        b.box(X,d,z+h-.059,post+.073,.44,.132,'trim')
    if close:
        for i in range(n):
            X=x+((i+.5)/n-.5)*(w-post)
            b.lathe(X,d,z,[(.219,.073),(.261,.078),(.297,.052),(.346,.048),(.421,.079),(.535,.066),(.65,.04),(.69,.074),(.754,.073)],'trim',8)
    else:
        for i in range(n):
            X=x+((i+.5)/n-.5)*(w-post)
            b.lathe(X,d,z,[(.218,.091),(.278,.074),(.456,.099),(.676,.048),(.884,.095),(.921,.091)],'trim',6)

def _cornice(b,u,w,d,z=14.42,details=True):
    box=b.box
    for h,t,a,m in [(0,.17,.14,'damp'),(.14,.202,.133,'trim'),(.25,.26,.072,'trim'),
                    (.578,.19,.614,'portland'),(.884,.29,.095,'trim'),(.981,.363,.09,'ashlar'),
                    (1.189,.569,.104,'damp'),(1.313,.703,.146,'trim'),(1.471,.668,.162,'trim'),
                    (1.572,.726,.062,'bath'),(1.644,.733,.065,'slate')]:
        box(u,d-t*.5+.033,z+h,w+.055,t+.066,a,m)
    if details:
        n=round(w/.35)
        for i in range(n):
            X=u+w*((i+.5)/n-.5)
            box(X,d-.301,z+1.093,.157,.339,.151,'trim')

def _fenestra(b,x,d,z,w,h,hood=False,ornate=False):
    # A deep reveal is made by four projecting quoin stones and a setback sash.
    for v in (-1,1):
        b.box(x+v*(w*.5+.103),d+.041,z+h*.5,.175,.328,h+.24,'trim')
        b.box(x+v*(w*.5+.214),d-.076,z+h*.5,.056,.118,h+.246,'ashlar')
    b.box(x,d+.032,z+h+.097,w+.421,.381,.197,'trim')
    b.box(x,d-.096,z+h+.201,w+.52,.148,.051,'ashlar')
    b.box(x,d-.104,z-.161,w+.553,.449,.112,'trim')
    b.box(x,d-.08,z-.249,w+.345,.305,.068,'damp')
    _sash(b,x,d+.114,z,w,h,main=True,rows=4 if h>2 else 2)
    if hood:
        b.box(x,d-.194,z+h+.278,w+.789,.641,.111,'trim')
        b.box(x,d-.188,z+h+.367,w+.849,.722,.067,'slate')
        for X in (x-w*.5-.112,x+w*.5+.112):
            b.box(X,d-.14,z+h-.011,.161,.411,.378,'ashlar')
            b.box(X,d-.208,z+h+.114,.218,.465,.16,'trim')
    if ornate:_pediment(b,x,d-.194,z+h+.498,w+.712,.45)

def _portlandbay(b,x,w,d,vip=False,door=False,near=True):
    # Projecting portions, opening spandrels and arch ramp over nested sash.
    box=b.box; r=1.058 if vip else .898; base=.508;spring=4.019
    box(x,d+.612,7.424,w,.754,15.75,'portland')
    # The masonry from arcade to parapet, with two actual setback bands of glazing.
    for lo,hi in ((5.23,7.652),(10.756,12.557),(14.028,15.11)):
        box(x,d+.125,(lo+hi)/2,w-.003,.293,hi-lo,'portland')
    for H,A,W in ((9.202,3.137,1.597),(13.305,1.535,1.583)):
        for si in (-1,1):
            box(x+si*(w+W)*.25,d+.123,H,(w-W)*.5-.004,.286,A,'portland')
    for s in (-1,1):
        W=w*.5-r-.253
        if W>.005:
            box(x+s*(r+.253+W*.5),d+.09,2.822,W,.312,5.43,'portland')
            if near:
                for i in range(12):
                    box(x+s*(r+.253+W*.5),d-.047,.67+.413*i,W-.015,.054,.393,b.rough())
    for s in (-1,1):
        pts=[(x+s*(r+.27)*cos(i*pi/24),spring+(r+.27)*sin(i*pi/24)) for i in range(13)]
        pts.extend([(x,5.688),(x+s*w*.5,5.688),(x+s*w*.5,spring)])
        b.panel(pts,d-.033,.381,'portland')
    if not door:box(x,d+.084,.747,2*r+.199,.318,1.257,'portland')
    _stonearch(b,x,d-.116,base,r,spring-base,.384,thick=.277)
    _sash(b,x,d+.081,base+.062 if door else 1.299,2*r-.177,spring-(base+.062 if door else 1.299),True,near,door)
    if door:
        for S in (-1,1):
            for H in (1.961,2.574,3.17):
                box(x+S*r*.489,d-.044,H,.697,.031,.548,'blues')
                box(x+S*r*.489,d-.064,H,.023,.027,.549,'brass')
        box(x,d-.033,3.66,2*r-.225,.051,.341,'fog')
    for z,t,a,m in [(.247,.267,.498,'damp'),(.546,.325,.094,'ashlar'),(4.016,.237,.103,'trim'),
                    (5.621,.198,.191,'ashlar'),(5.759,.29,.093,'trim'),(5.986,.215,.353,'portland'),
                    (6.22,.394,.134,'trim'),(6.361,.451,.121,'ashlar'),(7.619,.178,.088,'trim'),
                    (12.318,.124,.126,'trim')]:
        if z<=.55 and door:continue
        box(x,d-t*.5+.011,z,w,t+.022,a,m)
    _fenestra(b,x,d,7.842,1.39,2.791,hood=vip,ornate=False)
    _fenestra(b,x,d,12.644,1.326,1.313)
    _cornice(b,x,w,d,details=near)
    box(x,d+.25,16.306,w,.674,.612,'portland')
    box(x,d+.144,16.598,w,.713,.094,'trim')
    _rail(b,x,d+.167,16.628,w,False)

def _chimney(b,x,d,z,w=1.46,h=2.5):
    b.box(x,d,z+h*.5,w,.964,h,'stock')
    b.box(x,d,z+h-.21,w+.19,1.15,.16,'ashlar')
    b.box(x,d,z+h-.029,w+.29,1.204,.102,'damp')
    for k in (-1,0,1):
        H=.56+.19*b.r.random()
        b.lathe(x+k*w*.301,d,z+h,[(0,.157),(.097,.142),(H-.059,.128),(H,.158)],'stain',8)

def _lantern(b,x,d,z):
    box=b.box
    box(x,d,z+.01,.157,.114,.374,'black')
    box(x,d-.172,z+.128,.056,.375,.074,'black')
    box(x,d-.349,z+.008,.065,.079,.254,'black')
    b.lathe(x,d-.349,z-.487,[(0,.038),(.051,.122),(.094,.137),(.363,.169),(.39,.194)],'honey',6)
    b.lathe(x,d-.349,z-.12,[(0,.193),(.035,.209),(.201,.056),(.211,.042)],'black',6)
    b.lathe(x,d-.349,z-.552,[(0,.013),(.051,.033),(.124,.147),(.167,.133)],'black',6)
    for i in range(6):
        a=2*pi*i/6
        box(x+.144*cos(a),d-.349+.144*sin(a),z-.261,.019,.021,.348,'black')

def _kings(b,x0=21,y0=20,x1=44.3,y1=112.66,z=12.35):
    box=b.box; L=y1-y0; D=x1-x0;w=L/25
    b.frame(x0,y1,0,-1,z)
    box(L/2,D/2,-4.324,L,D,8.866,'portland')
    box(L/2,D/2,7.883,L,D-1.41,15.99,'portland')
    box(L/2,D/2,15.869,L-1.38,D-1.38,.281,'slate')
    # Taller historical spine behind the Quad facade and later roof glazing.
    box(L/2,D*.603,17.191,L-2.33,D*.422,4.85,'stock')
    box(L/2,D*.607,19.589,L-2.097,D*.445,.267,'slate')
    b.panel([(1.135,19.517),(4.401,22.418),(L-4.401,22.418),(L-1.135,19.517)],D*.395,D*.419,'slate')
    for i in range(27):
        u=3.22+(L-6.44)*i/26
        _sash(b,u,D*.389,17.193,1.217,1.871,rows=3)
        if i%2==0:
            box(u,D*.397,20.453,1.33,1.98,1.67,'slate')
            _sash(b,u,D*.397-1.049,19.906,1.098,1.091,rows=2)
            box(u,D*.386,21.333,1.541,1.671,.09,'trim')
    for k in (.104,.257,.364,.606,.813,.888):
        _chimney(b,L*k,8.876,15.855,1.211,4.06+(k%1)*1.705)
    for k in (.087,.272,.778,.906):
        box(L*k,18.1,22.899,2.449,1.818,.981,'slate')
        box(L*k,18.1,23.419,2.574,1.901,.086,'iron')
    b.flush('01 | King’s Building · mass, lead and chimney pots')
    for first,count,label in ((0,3,'North pavilion'),(3,7,'Northern range'),(10,5,'Entrance portico'),(15,7,'Southern range'),(22,3,'South pavilion')):
        special=count<6
        d=-.317 if count==3 else (-.464 if count==5 else 0.)
        for i in range(first,first+count):
            u=(i+.5)*w
            _portlandbay(b,u,w,d,special,i in (2,11,12,13),True)
            if i in (9,10,13,14,21,23):_lantern(b,u+.387*w,d-.167,3.038)
        if special:
            box((first+count*.5)*w,d-.377,6.247,count*w+.332,.922,.321,'trim')
            box((first+count*.5)*w,d-.312,14.759,count*w+.243,.948,.762,'portland')
            for j in range(first,first+count+1):
                _col(b,j*w,d-.351 if count==5 else d-.082,6.421,7.977,.403 if count==5 else .392,count==3)
            if count==5:
                u=(first+2.5)*w
                box(u,d-.529,6.512,2.72,.839,.221,'trim')
                box(u,d-.477,6.764,2.026,.58,.3,'ashlar')
                for s in (-1,1):
                    box(u+s*.867,d-.602,6.127,.19,.61,.324,'damp')
        b.flush('02 | Smirke 1829–35 · '+label,.007)
    # Entry terraces and intermittent stone parapets.
    box(L*.5,-.785,.206,L,2.168,.59,'portland')
    box(L*.5,-.882,.491,L,2.18,.063,'ashlar')
    for i in range(25):
        if i not in (2,10,11,12,13,14):
            _rail(b,(i+.5)*w,-1.816,.53,w,True)
    for i in range(4):
        box(L*.5,-3.27+i*.327,.063*(i+1),w*5.032,.361,.1291*(i+1),'granite')
        box(L*.5,-3.436+i*.327,.1291*(i+1)-.021,w*5.035,.053,.041,'trim')
    for sign in (-1,1):
        X=L*.5+sign*w*2.524
        box(X,-2.62,.349,.361,1.787,.698,'ashlar')
        box(X,-2.62,.736,.423,1.899,.101,'trim')
        box(X,-3.412,.525,.47,.51,1.06,'portland')
        box(X,-3.412,1.075,.572,.584,.125,'trim')
        b.lathe(X,-3.4,1.157,[(0,.154),(.07,.148),(.165,.167),(.268,.119),(.303,.048)],'trim')
    b.flush('03 | College steps · balustraded walk',.008)
    # North and south pavilion mansards and the post-war central attic.
    for i in (1.5,12.5,23.5):
        u=i*w; W=3*w if i!=12.5 else 5*w
        box(u,4.55,17.318,W,6.877,3.63,'portland')
        for j in range(3 if i!=12.5 else 5):
            U=u-W*.5+w*(j+.5)
            _fenestra(b,U,.992,17.372,1.333,1.46,True,i!=12.5 and j==1)
        if i!=12.5:
            _pediment(b,u,1.11,19.801,W,2.388)
            box(u,4.472,19.389,W,6.791,.845,'portland')
            box(u,1.018,20.795,1.507,.18,.826,'trim')
            box(u,.912,20.795,1.263,.041,.633,'blues')
            b.panel([(u-W*.5,19.858),(u+W*.5,19.858),(u,22.24)],1.418,6.871,'slate')
        else:
            box(u,4.598,19.113,W+.231,7.612,.259,'trim')
            box(u,4.667,20.881,W-.604,6.901,3.337,'portland')
            box(u,4.597,22.541,W-.321,7.609,.253,'slate')
            for j in range(5):
                U=u-W*.5+w*(j+.5)
                _rail(b,U,1.039,19.214,w)
                _sash(b,U,1.111,19.713,1.394,1.888,rows=3)
    b.flush('04 | College attic · five windows and twin pediments')
    # Southern return seen past the terrace; east & north wards close the volume.
    b.frame(x0,y0,1,0,z)
    for j in range(7):
        W=D/7
        _portlandbay(b,(j+.5)*W,W,-.22 if 1<=j<=5 else .0,1<=j<=5,False,False)
    for j in range(1,7):_col(b,j*D/7,-.421,6.409,7.974,.387,True)
    b.flush('05 | King’s Building · Embankment return',.008)
    b.frame(x1,y0,0,1,z)
    _subsidiary(b,L,25,18.14,'06 | King’s Building · Surrey Street return',5,False)
    b.frame(x1,y1,-1,0,z)
    _subsidiary(b,D,7,16.,'07 | King’s Building · north return',4,False)


def _subsidiary(b,w,n,H,name,levels=4,near=False):
    box=b.box; bay=w/n
    box(w*.5,.289,H*.5-.21,w,.974,H+.431,'stock')
    box(w*.5,.311,.215,w,1.222,.472,'damp')
    box(w*.5,.187,.528,w,1.176,.134,'trim')
    for i in range(n):
        u=(i+.5)*bay
        if i%5==0 and near:
            b.lathe(u-.405*bay,-.338,0,[(0,.078),(.49,.078),(.51,.106),(.69,.106),(.707,.071),(H-.874,.071),(H-.731,.126)],'iron',10)
            for t in range(1,int(H),3):
                box(u-.405*bay,-.344,t,.198,.188,.055,'black')
        for j in range(levels):
            z=.954+(H-1.172)*j/levels
            h=(H-1.055)/levels*(.578 if j==levels-1 else .675)
            width=min(1.632,bay*.437)
            if near:
                for s in (-1,1):box(u+s*(width*.5+.105),-.304,z+h*.5,.131,.25,h+.201,'stock')
                box(u,-.317,z+h+.18,width+.316,.259,.317,'portland' if j==0 else 'damp')
                if j==0:_sash(b,u,-.301,z,width,h,False,True,False,4)
                else:_sash(b,u,-.303,z,width,h,rows=3)
                box(u,-.379,z-.129,width+.495,.394,.087,'trim')
            else:
                box(u,-.251,z+h*.5,width+.189,.156,h+.196,'shadow')
                box(u,-.351,z+h*.5,width,.056,h,'glass' if b.r.random()<.84 else 'blues')
                box(u,-.391,z+h*.5,.052,.058,h,'paint')
                box(u,-.397,z+h*.5,width,.051,.046,'paint')
                box(u,-.326,z-.044,width+.301,.254,.137,'trim')
        if near:
            for s in (-1,1):
                if not (i==0 and s==-1) and not (i==n-1 and s==1):continue
                for j in range(round(H/.449)):
                    box(u+s*(bay*.5-.218),-.224,(j+.5)*.449,.412 if j%2==0 else .664,.192,.433,b.rough())
    for t in (.23,.33,.51,.87):
        box(w*.5,-.206,H-t,w+.031,.462 if t==.33 else .365,.079 if t!=.51 else .202,'trim' if t<.51 else 'damp')
    if near:
        for i in range(0,n,4):
            _chimney(b,(i+.5)*bay,1.022,H-.39,1.993,2.671)
    b.flush(name,.006 if near else .0)

def _opposite(b,left=-7.,south=20.,north=112.66,z=12.35):
    b.frame(left,south,0,1,z)
    L=north-south; box=b.box
    box(L*.5,11.04,4.052,L,20.56,25.468,'stock')
    box(L*.5,11.06,16.913,L+.007,20.731,.317,'slate')
    box(L*.5,9.29,17.301,L-4.8,13.71,.414,'slate')
    for k in range(8):
        x=(k+.5)*L/8
        box(x,4.230,17.547,2.3,2.313,1.134,'slate')
        _sash(b,x,2.999,17.18,1.334,.779,rows=2)
        box(x,4.205,18.221,2.373,2.534,.28,'iron')
    _subsidiary(b,L,25,16.887,'08 | East Wing · stock brick, court elevation',4,True)
    b.frame(left-21.33,north,0,-1,z)
    _subsidiary(b,L,25,16.902,'09 | East Wing · Somerset courtyard return')
    b.frame(left-21.32,south,1,0,z)
    _subsidiary(b,21.3,6,16.78,'10 | East Wing · south return')


def _gateway(b,left=-7,right=21,front=5.2,back=13.5,z=12.35):
    # Palatial two-sided gateway, after Hall McKnight section EE. The outer
    # silhouette is not a solid brick box: sky is visible between the orders.
    # The central axis is retained at 7.00 m for the continuously audited walk.
    box=b.box; T=back-front; X=7.; W=14.958; R=3.648; J=.874
    b.frame(X,front,1,0,z)
    for s in (-1,1):
        w=W*.5-R
        box(s*(R+w*.5),T*.5,2.737,w,T,5.514,'stock')
        pts=[(s*R*cos(j*pi/64),J+R*sin(j*pi/64)) for j in range(33)]
        pts.extend([(0,5.483),(s*R,5.483)])
        b.panel(pts,0,T,'stock')
        box(s*(R-.033),T*.5,.357,.174,T,.722,'damp')
        box(s*(R-.036),T*.5,J-.116,.217,T,.144,'trim')
    b.ring(0,J,R-.038,R+.052,0,T,'stock',n=42)
    for i in range(1,6):
        d=i*T/6
        b.ring(0,J,R-.123,R-.031,d-.094,.188,'damp',n=31,split=.042)
        for s in (-1,1):
            box(s*(R-.091),d,J*.5,.13,.193,J,'ashlar')
            box(s*(R-.092),d,J-.062,.213,.279,.121,'trim')
    for D in (T*.249,T*.751):
        box(0,D,J+R-.163,.13,.174,.312,'black')
        b.lathe(0,D,J+R-.606,[(0,.047),(.063,.156),(.276,.169),(.342,.111)],'honey',10)
        b.lathe(0,D,J+R-.331,[(0,.18),(.034,.187),(.194,.042)],'black',10)
        for a in range(6):
            box(.151*cos(a*pi/3),D+.151*sin(a*pi/3),J+R-.418,.02,.019,.257,'black')
    box(0,T*.5,5.512,W+.073,T+.194,.341,'portland')
    box(0,T*.5,5.697,W+.164,T+.315,.097,'trim')
    # Darker, narrower solid shoulders frame the open colonnade.
    for s in (-1,1):
        wid=14.-W*.5; u=s*(W*.5+wid*.5)
        box(u,T*.5,7.128,wid,T,14.312,'stock')
        box(u,T*.5,14.32,wid+.14,T+.101,.223,'slate')
        _chimney(b,u,T*.67,14.42,1.15,1.963)
        box(s*6.297,T*.5,10.012,2.368,T,8.841,'stock')
        box(s*6.297,T*.5,14.438,2.377,T,.22,'slate')
    b.flush('11 | South West Block · barrel vault and hanging lanterns',.01)
    for court in (True,False):
        b.frame(X,back if court else front,-1 if court else 1,0,z)
        wall='stock' if court else 'portland'
        H=5.373
        _stonearch(b,0,-.341,0,R-.057,J,.512,True,.503)
        _head(b,0,-.469,J+R-.032,1.04)
        for s in (-1,1):
            for j in range(10):
                h=.155+.505*(j+.5)
                A=R+.418 if h<=J else sqrt(max(0,(R+.438)**2-(h-J)**2))
                B=W*.5
                w=B-A
                box(s*(B+A)*.5,-.066,h,w-.018,.188,.484,wall if court else b.rough())
            box(s*(W*.5+14)*.5,-.041,7.153,14.-W*.5,.13,14.262,wall)
            box(s*6.131,-.022,9.844,2.318,.087,8.914,wall)
            for j in range(3):
                U=s*(5.952+3.221*j)
                _sash(b,U,-.259,1.401,1.213,2.277,True,True)
                b.ring(U,3.678,.651,.753,-.347,.227,'ashlar',19)
                for z0,h in ((6.541,3.018),(11.383,1.592)):
                    _fenestra(b,U,-.342,z0,1.294,h,hood=(not court and z0<7))
            box(s*(R+14)*.5,-.134,.43,14.-R,.383,.86,'portland')
            box(s*(R+14)*.5,-.191,.928,14.-R,.493,.101,'trim')
            _lantern(b,s*4.873,-.212,3.35)
            box(s*9.548,-.186,14.042,8.925,.576,.221,'ashlar')
            box(s*9.548,-.222,14.253,8.925,.711,.123,'trim')
            _guttering(b,s*13.733,-.276,0.,14.486)
        for H,t,h,m in [(5.097,.135,.111,'damp'),(5.254,.253,.187,'trim'),(5.441,.326,.194,'portland'),
                         (5.596,.443,.127,'trim'),(5.7,.512,.063,'ashlar')]:
            box(0,-t*.5,H,27.999,t+.101,h,m)
        for u in (-4.514,-3.156,-1.056,1.056,3.156,4.514):
            _col(b,u,-.147,5.743,7.742,.397,False,True)
        for j in (-1,0,1):_rail(b,j*2.103,-.022,5.763,2.103,True)
        box(0,-.031,13.74,10.419,1.152,.634,'trim')
        for h,t,k in ((13.501,.787,.113),(13.676,.911,.081),(14.083,1.192,.116),(14.294,1.413,.123),(14.455,1.517,.113)):
            box(0,-.169,h,10.473,t,k,'trim')
        for i in range(31):box((i-15)*.329,-.712,14.173,.153,.452,.14,'damp')
        _pediment(b,0,-.759,14.601,10.381,2.368)
        _urn(b,0,.07,6.678,1.028)
        b.flush('12 | Palladian screen · '+('Quad elevation' if court else 'Thames elevation'),.008)
    b.frame(X,front,1,0,z)
    box(0,T*.5,14.121,10.394,T,.882,'portland')
    b.panel([(-5.154,14.566),(5.154,14.566),(0,16.965)],-.531,T+1.062,'slate')
    # Brick face on the returns to KCL and the East Wing. Southmost part of
    # the quad is intentionally wider than the aperture so one can turn here.
    for s in (-1,1):
        box(s*16.345,T+3.111,7.064,5.011,7.529,14.21,'stock')
        box(s*16.345,T+3.111,14.213,5.112,7.589,.218,'slate')
        x0=X+s*13.858
        b.frame(x0,13.43 if s==-1 else 20.03,0,-s,z)
        _subsidiary(b,6.66,2,14.48,'12b | Arch side passage '+str(s),4,True)
        b.frame(X,front,1,0,z)
    b.flush('12c | Arch shelter and flashings')
# Southern front: surveyed principal axes, original details based on the listing,
# river photographs and Hall McKnight 2021 PL03 drawing AA-00208 (page 16).
# https://docs.planning.org.uk/20211015/115/R0UX4KRPFK900/3dfrgjfsxbzx619u.pdf
# https://www.somersethouse.org.uk/venue-hire/our-spaces/embankment-galleries
def _guttering(b,x,d,z0=.16,T=15.855):
    b.lathe(x,d,z0,[(0,.101),(.415,.108),(.47,.139),(.53,.136),(.551,.076),(T-.634,.072),
                     (T-.598,.146),(T-.524,.16),(T-.321,.21),(T-.248,.273)],'black',12)
    for j in range(1,int(T)-1,3):
        b.box(x,d+.092,z0+j,.221,.236,.063,'iron')
        b.lathe(x,d,z0+j,[(0,.081),(.067,.093),(.085,.091)],'iron',8)

def _head(b,x,d,z,scale=.7):
    # Distinct small masks ornament the keys. Simplified noses and crests only.
    k=scale
    b.lathe(x,d,z,[(a*k,r*k) for a,r in [(0,.041),(.088,.136),(.184,.152),(.314,.186),(.432,.158),(.483,.074)]],'trim',11)
    for s in (-1,1):
        b.box(x+s*.067*k,d-.153*k,z+.281*k,.059*k,.067*k,.032*k,'stain')
        b.rule(x+s*.02*k,z+.345*k,x+s*.139*k,z+.366*k,d-.19*k,.051*k,.102*k,'bath')
        b.lathe(x+s*.162*k,d,z+.132*k,[(0,.009),(.124*k,.053*k),(.226*k,.079*k),(.301*k,.012*k)],'ashlar',8)
    b.box(x,d-.17*k,z+.225*k,.047*k,.118*k,.093*k,'trim')

def _urn(b,x,d,z,r=1.):
    profile=[(0,.217),(.069,.237),(.132,.155),(.185,.132),(.221,.202),(.333,.27),
             (.479,.284),(.643,.243),(.781,.157),(.811,.199),(.877,.208),(.925,.146),
             (.98,.068),(1.062,.033)]
    b.lathe(x,d,z,[(a*r,p*r) for a,p in profile],'damp',12)
    for s in (-1,1):
        b.ring(x+s*.247*r,z+.622*r,.073*r,.105*r,d-.044*r,.088*r,'ashlar',n=12,b=2*pi)

def _mansard(b,mid,width,d,z,H,depth=10):
    # Sloping roof with lead flashings, ridge and dormer projections.
    x0=mid-width*.5;x1=mid+width*.5
    pts=[(x0,d,z),(x1,d,z),(x1,d+depth,z),(x0,d+depth,z),
         (x0+1.744,d+2.272,z+H),(x1-1.744,d+2.272,z+H),
         (x1-1.744,d+depth-2.272,z+H),(x0+1.744,d+depth-2.272,z+H)]
    b.add(pts,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],'slate')
    for j in range(max(2,int(width/4.11))):
        U=mid+width*.802*((j+.5)/int(width/4.11)-.5)
        b.box(U,d+1.329,z+.857,1.605,1.821,2.376,'slate')
        b.box(U,d+1.332,z+2.069,1.783,2.051,.096,'iron')
        _sash(b,U,d+.314,z+.227,1.144,1.628,rows=3)

def _dome(b,x=-51.0,d=9.1):
    # Low ribbed slate hemisphere over an octagon of giant bays and glazed lantern.
    b.box(x,d,18.151,16.48,15.77,4.796,'portland')
    b.box(x,d,20.533,16.87,16.04,.219,'trim')
    b.lathe(x,d,19.889,[(0,6.925),(.288,7.218),(.517,6.879),(1.743,6.889),
                          (1.896,7.011),(2.082,7.319),(2.459,7.21)],'trim',24)
    a0=22.271; r=7.091; H=5.088
    profile=[(H*sin(k*pi/26),r*cos(k*pi/26)) for k in range(12)]
    b.lathe(x,d,a0,profile,'slate',48)
    for k in range(24):
        a=pi*k/12;A=sin(a);B=cos(a)
        v=[]
        for z0,r0 in profile:
            for s in (-1,1):
                for j in (0,1):
                    rr=r0+.009+.066*j
                    v.append((x+rr*B-s*.056*A,d+rr*A+s*.056*B,a0+z0+.083*j))
        fs=[]
        for j in range(len(profile)-1):
            i=4*j
            fs.extend([(i,i+1,i+5,i+4),(i+1,i+3,i+7,i+5),(i+3,i+2,i+6,i+7)])
        b.add(v,fs,'copper')
    b.lathe(x,d,26.872,[(0,1.909),(.203,1.855),(.389,2.016),(.544,1.91),(.609,1.632)],'ashlar',24)
    b.lathe(x,d,27.348,[(0,1.449),(1.869,1.449)],'blues',8)
    for k in range(8):
        a=k*pi/4
        b.lathe(x+1.506*cos(a),d+1.506*sin(a),27.421,[(0,.149),(.266,.136),(1.562,.117),(1.712,.144),(1.888,.191)],'trim',10)
    b.lathe(x,d,29.24,[(0,1.546),(.201,1.851),(.337,1.886),(.42,1.744),(.643,1.363),(.891,1.206),
                        (1.213,.742),(1.509,.21),(1.684,.188)],'copper',16)
    b.lathe(x,d,30.85,[(0,.124),(.294,.134),(.443,.223),(.656,.151),(.718,.032),(2.384,.023)],'brass',12)
    b.box(x+.211,d,32.628,1.28,.035,.053,'brass')
    b.panel([(x+.326,32.628),(x+.969,32.923),(x+.969,32.373)],d-.02,.055,'brass')
    b.flush('15 | Somerset House · ribbed dome and lantern')


def _screen(b,mid,w,label):
    box=b.box;R=2.913; J=2.84; D=1.412
    for sign in (-1,1):
        S=w*.5-R
        box(mid+sign*(R+S*.5),D*.5,3.261,S,D,6.591,'portland')
        pts=[(mid+sign*R*cos(j*pi/46),J+R*sin(j*pi/46)) for j in range(24)]
        pts.extend([(mid,6.492),(mid+sign*R,6.492)])
        b.panel(pts,0,D,'portland')
        X=mid+sign*(R+1.121)
        for t in range(12):
            box(X,-.187,.269+.524*t,1.008,.466,.521,b.rough())
        for t in (.5,1.178,2.853,5.064):
            box(X,-.184,t,1.171,.514,.118,'trim')
        _lantern(b,X,-.462,3.337)
        box(X,-.655,1.152,.301,.238,.667,'iron')
        box(X,-.79,1.192,.233,.086,.451,'brass')
    _stonearch(b,mid,-.456,0,R,J,.639,True,.489)
    _head(b,mid,-.671,J+R-.01,1.161)
    b.ring(mid,J,R-.037,R+.078,.144,D-.118,'damp',n=33)
    for Z in (.832,2.273,2.88):
        for sign in (-1,1):
            box(mid+sign*(R+.161),-.249,Z,.528,.64,.154,'damp')
    # Setback, lockable wrought gate with large radial upper fanlight.
    outline=[(mid-R,.078),(mid+R,.078)]+[(mid+R*cos(pi*j/28),J+R*sin(pi*j/28)) for j in range(29)]
    b.panel(outline,D-.11,.076,'blues')
    for j in range(-9,10):
        a=(j+10)*pi/20
        b.rule(mid,J,mid+R*cos(a),J+R*sin(a),D-.315,.044,.135,'iron')
    for r in (.434,1.412,2.367,2.693):
        b.ring(mid,J,r,r+.048,D-.434,.227,'iron',n=34)
    for j in range(-12,13):
        U=mid+.231*j
        box(U,D-.357,1.467,.043,.061,2.774,'iron')
        b.ring(U,2.474,.082,.101,D-.423,.063,'black',n=10,b=2*pi)
    for j in (-1,0,1):
        box(mid+1.811*j,D-.456,1.438,.11,.119,2.875,'iron')
    for Z in (.248,.581,2.329,2.616,2.823):
        box(mid,D-.447,Z,5.784,.131,.088,'black')
    box(mid,.153,6.423,w+.452,1.741,.257,'trim')
    box(mid,.487,6.67,w+.261,3.098,.239,'portland')
    box(mid,.163,14.452,w+.343,3.709,.642,'trim')
    _cornice(b,mid,w,-.637,14.406)
    _pediment(b,mid,-1.058,16.032,w+.281,2.899)
    b.panel([(mid-w*.5,16.071),(mid+w*.5,16.071),(mid,18.883)],-.861,3.28,'portland')
    for k in range(6):
        X=mid+(k-2.5)*(w-1.102)/5
        for depth in (-.41,1.282):_col(b,X,depth,6.749,7.795,.392)
        if k in (0,5):_urn(b,X,1.776,16.213,.827)
    b.ring(mid,17.056,.511,.717,-1.379,.335,'trim',24,b=pi*2)
    b.panel([(mid+.499*cos(j*pi/12),17.056+.499*sin(j*pi/12)) for j in range(24)],-1.197,.154,'iron')
    for j in range(-1,2):box(mid+j*.21,-1.248,17.056,.041,.195,.829,'brass')
    for side in (-1,1):
        for j in range(5):
            k=mid+side*(.918+.591*j)
            h=17.057-.187*j
            b.lathe(k,-1.106,h-.274,[(0,.115),(.156,.161),(.333,.091)],'trim',8)
    b.flush('16 | Somerset House · '+label+' colonnaded screen',.008)
def _somerset(b,front=3.41):
    box=b.box;b.frame(0,front,1,0,12.35)
    center=-51.;W=3.81; flank=3.563
    # Visual module count: centre 5, 2 x 8 flanks, 2 x 3 screens.
    # The later additions at either end are fitted to their measured envelopes.
    for j in range(-2,3):
        _portlandbay(b,center+W*j,W,-.873,True,j==0,True)
        if abs(j)==1:_lantern(b,center+W*j+.655,-1.112,3.416)
    box(center,10.214,8.121,W*5,19.861,16.211,'portland')
    for k in range(6):
        X=center+W*(k-2.5)
        _col(b,X,-1.384,6.368,8.092,.457)
        _urn(b,X,-.947,17.269)
    box(center,-.921,6.399,W*5+.083,1.679,.285,'trim')
    box(center,-1.009,14.549,W*5+.082,1.877,.351,'trim')
    box(center,2.672,17.096,W*5+.071,6.646,2.477,'portland')
    for k in range(5):_sash(b,center+W*(k-2),-.709,16.489,1.396,1.32,rows=2)
    _pediment(b,center,-.987,18.284,W*5+.14,2.79)
    for k in (-2,-1,0,1,2):
        x=center+k*1.012
        b.lathe(x,-1.129,18.512,[(.06,.208),(.324,.271),(.612,.19),(.781,.131),(.904,.089)],'trim',12)
    b.flush('13 | Chambers · five-bay central pavilion',.008)
    for sign,label in ((-1,'West'),(1,'East')):
        b.frame(0,3.192 if sign==-1 else 4.105,1.,0.,12.35)
        start=center+sign*W*2.5
        for i in range(8):
            x=start+sign*(i+.5)*flank
            _portlandbay(b,x,flank,.0,False,False,True)
            if i in (0,3,6):_guttering(b,x+sign*(flank*.5-.054),-.204)
            if i in (1,5):_head(b,x,-.254,4.955,.74)
        u=start+sign*4*flank
        box(u,10.723,8.007,8*flank,20.104,16.194,'portland')
        box(u,10.733,16.182,8*flank+.002,20.211,.204,'slate')
        _mansard(b,u,8*flank,.778,16.452,3.251,12.392)
        for k in (-2,2):_chimney(b,u+k*flank,6.078,17.198,2.002,3.029)
        b.flush('14 | Chambers · '+label+' run of eight sash bays',.005)
    b.frame(0,front,1,0,12.35)
    _dome(b,center,10.842)
    for sign,label in ((-1,'West'),(1,'East')):
        b.frame(0,1.61 if sign==-1 else 3.26,1.,0.,12.35)
        _screen(b,-94.733 if sign==-1 else -6.833,11.456 if sign==-1 else 12.271,label)
    # Lancaster Place end of the river front.
    b.frame(0,2.475,1.,0.,12.35)
    a=-134.0; c=center-2.5*W-8*flank-11.377
    width=(c-a)/9
    for i in range(9):
        u=a+width*(i+.5)
        _portlandbay(b,u,width,-1.176 if 2<=i<=4 else .018,2<=i<=4,False,False)
        if 2<=i<=5:_col(b,u-width*.5,-1.345,6.396,8.011,.371,True)
        if i in (1,6,8):_guttering(b,u+.41*width,-.293)
    _mansard(b,(a+c)*.5,c-a,1.475,16.531,3.916,16.524)
    for i in range(4):_chimney(b,a+(i+.5)*(c-a)/4,7.711,17.275,2.304,3.64)
    box((a+c)*.5,9.656,8.112,c-a,17.936,16.344,'stock')
    box((a+c)*.5,9.656,16.308,c-a+.118,18.112,.173,'slate')
    b.flush('17 | Lancaster Place · outer nine river bays')
    # Rear of river block (only contextual — not a surveyed courtyard).
    b.frame(-19.37,24.638,-1,0,12.35)
    _subsidiary(b,63.264,19,16.173,'18 | Somerset House · Fountain Court south return',4,False)
    b.frame(-139.69,111.363,0,-1,12.35)
    box(45.572,10.33,7.976,90.992,20.04,16.652,'stock')
    box(45.572,10.331,16.392,91.125,20.273,.283,'slate')
    _mansard(b,45.672,89.124,1.462,16.554,3.083,14.316)
    _subsidiary(b,90.996,25,16.237,'19 | Pennethorne range · Waterloo Bridge aspect',4,False)
    b.frame(-119.349,20.57,0,1,12.35)
    _subsidiary(b,90.765,25,16.241,'20 | Pennethorne range · inland face',4,False)
    # South-East academic wing. KCL south block occupies x≈11..33;
    # the westward few metres are shared with the projected arch screen above.
    b.frame(21.,5.884,1,0,12.35)
    box(6.115,7.377,8.066,12.214,13.774,16.01,'stock')
    box(6.116,7.383,16.082,12.216,13.776,.171,'slate')
    _mansard(b,6.054,12.178,1.112,16.132,3.11,12.674)
    for k in range(3):
        _portlandbay(b,(k+.5)*4.079,4.079,-.172,True,False,True)
    for k in range(4):_col(b,k*4.079,-.323,6.417,7.995,.373,True)
    b.flush('21 | King’s · Thames-facing external wing')
    b.frame(33.306,5.934,0,1,12.35)
    _subsidiary(b,14.03,4,16.103,'23 | King’s · east side return',4,True)
    # Continue East Wing to the pedimented screen. A visible but partial view
    # into the flagged court prevents the colonnade reading as a flat silhouette.
    b.frame(-19.1,4.801,1,0,12.35)
    box(5.954,7.679,8.051,11.993,15.336,16.123,'stock')
    box(5.954,7.715,16.17,12.055,15.426,.17,'slate')
    b.frame(-7.,4.83,0,1,12.35)
    _subsidiary(b,15.124,4,16.041,'22 | East Wing · riverside court',4,True)
    b.frame(-14.148,11.953,1,0,12.35)
    _subsidiary(b,13.64,4,14.806,'22b | East Wing · screen backdrop',4,False)

def _plinth(b):
    # Built against civil wall in its local azimuth. Openings here are gated,
    # not pass-through, preserving the actual level difference to the courtyard.
    try:
        from kcl_civil_details import terrace_edge as edge
    except ImportError:
        edge=lambda x: -14.2+(x+140)*.9/179.5
    R=b.r;box=b.box
    for idx in range(-12,13):
        x=-51.+idx*6.822; slope=edge(x+1)-edge(x); scale=1./sqrt(1+slope*slope)
        z=3.145+.19*sin((x+70)/80)
        b.frame(x,edge(x),scale,scale*slope,z)
        main=(idx==0); water=(abs(idx)==5); important=main or water
        r=2.63 if main else (2.18 if water else 1.628)
        rise=3.446 if main else 3.078
        sill=.234 if important else 1.107
        h=sill+rise
        box(0,-.41,.318,6.829,.689,.63,'granite')
        box(0,-.451,.699,6.829,.782,.203,'damp')
        box(0,-.421,8.458,6.826,.539,.282,'trim')
        box(0,-.533,8.668,6.826,.71,.117,'damp')
        box(0,-.377,8.174,6.827,.511,.211,'ashlar')
        for side in (-1,1):
            for k in range(12):
                X=side*(r+.62+(3.427-r-.62)*.5)
                W=3.424-r-.607
                box(X,-.362,.847+(k+.5)*.592,W-.019,.374,.581,b.rough())
        _stonearch(b,0,-1.018 if important else -.823,sill,r,rise,.637,True,.574)
        outline=[(-r,sill),(r,sill)]+[(r*cos(pi*i/24),h+r*sin(pi*i/24)) for i in range(25)]
        b.panel(outline,-.486,.084,'shadow')
        if important:
            box(0,-.537,sill+rise*.5,r*1.806,.071,rise-.125,'blues')
            for k in range(-5,6):
                X=k*r*.177
                box(X,-.598,sill+rise*.5,.046,.071,rise-.064,'black')
            box(0,-.625,sill+.238,r*1.849,.101,.266,'iron')
            box(0,-.65,h-.054,r*1.898,.271,.158,'iron')
            for side in (-1,1):
                X=side*(r+.275)
                _lantern(b,X,-1.222,3.17)
                if main:
                    box(X,-.987,.545,.894,.985,.631,'granite')
                    b.lathe(X,-1.044,.778,[(0,.456),(.156,.494),(.238,.451),(.326,.372),(4.39,.331),(4.48,.391),
                                             (4.615,.392),(4.684,.422),(4.74,.451)],'ashlar',18)
                    for k in range(8):
                        b.lathe(X,-1.044,1.19+.459*k,[(0,.426),(.206,.429),(.234,.414)],'damp',14)
                    box(X,-1.033,5.593,1.051,1.196,.261,'portland')
            for k in range(1,13):
                a=k*pi/13
                b.rule(0,h,r*cos(a),h+r*sin(a),-.658,.037,.113,'iron')
        else:
            box(0,-.536,sill+rise*.5,r*1.946,.076,rise-.126,R.choice(['blues','glass','blues','shadow']))
            for k in range(-8,9):
                X=k*r*.105
                H=rise+sqrt(max(0,r*r-X*X))
                box(X,-.641,sill+H*.5,.036,.067,H,'black')
            for k in range(5):
                box(0,-.677,sill+rise*k/4,2*r,.082,.057,'black')
            box(0,-.592,sill-.091,2*r+.524,.665,.172,'trim')
        _head(b,0,-1.103 if important else -.961,h+r+.058,1.091)
        if idx in (-12,-8,-4,0,4,8,12):b.flush('24 | Water gates · vault run {:02d}'.format(idx+12),.006)
    b.flush('24 | Water gates · east return')

def _sign(b):
    from mathutils import Matrix
    # Estate wayfinding interpreted from contemporary campus photography.
    # Real raised type, not a texture. Exterior sign located outside the walk.
    box=b.box
    b.frame(16.888,55.794,.116,-.993248,12.35)
    box(0,0,.081,1.052,.297,.162,'granite')
    box(0,0,1.203,.883,.147,2.226,'iron')
    box(0,-.078,1.933,.862,.039,.742,'ruby')
    box(0,-.08,.875,.863,.038,1.344,'oak')
    box(0,-.1,1.529,.88,.029,.027,'brass')
    for k in (-.421,.421):box(k,-.107,1.186,.014,.018,2.199,'iron')
    def letters(txt,h,x=0,sz=.094):
        t=bpy.data.curves.new('Estate lettering · '+txt,'FONT')
        t.body=txt;t.align_x='CENTER';t.align_y='CENTER';t.size=sz;t.extrude=.0023;t.resolution_u=5
        t.materials.append(b.m['white'])
        ob=bpy.data.objects.new('King’s · '+txt,t);b.c.objects.link(ob)
        xo,yo,c,s,z=b.xy
        ob.matrix_world=Matrix(((c,0,s,0),(s,0,-c,0),(0,1,0,0),(0,0,0,1)))
        ob.location=b.pt(x,-.114,h)
    for txt,h,sz in [("KING'S",2.082,.202),('COLLEGE',1.896,.133),('LONDON',1.769,.128),
                     ('Strand Campus',1.364,.092),("King's Building",1.229,.098),('Main entrance',.969,.073),
                     ('Great Hall',.728,.065),('Chapel',.623,.065),('River Terrace',.517,.065)]:letters(txt,h,0,sz)
    for k in (1.121,.823,.404):box(0,-.111,k,.671,.012,.009,'paint')
    for k in (.855,.942,1.029):box(-.31,-.113,k,.021,.011,.015,'brass')
    b.flush('25 | Strand Campus · estate wayfinding',.006)
    b.frame(21.,112.66,0,-1,12.35)
    for i in (3,7,10,15,19,22):
        u=i*92.66/25+.106
        _guttering(b,u,-.571,.474,15.334)
        box(u,-.383,15.619,.376,.528,.281,'black')
        box(u,-.486,15.765,.463,.623,.047,'iron')
        for h in (2.2,4.4,6.69,10.34,12.83,14.443):
            box(u,-.356,h,.101,.563,.076,'iron')
    b.flush('26 | Rainwater heads · cast downpipes')



def _annex(b):
    # KCL eastern chapel & apse by footprint, upper lancets are interpretive.
    box=b.box;b.frame(44.,57.3,1,0,12.35)
    box(6.323,8.9,9.044,13.018,17.806,18.284,'stock')
    box(6.41,8.899,18.256,13.286,18.149,.28,'slate')
    box(13.82,9.242,8.132,2.977,3.462,16.564,'stock')
    box(13.838,9.251,16.388,3.07,3.661,.167,'slate')
    _mansard(b,6.344,12.881,.413,18.384,2.913,16.943)
    for sign in (-1,1):
        b.frame(56.784 if sign==1 else 44.024,75.1 if sign==1 else 57.302,-sign,0,12.35)
        for j in range(4):
            u=(j+.5)*3.196
            _sash(b,u,-.211,1.104,1.38,2.715,True)
            _sash(b,u,-.231,6.626,1.352,3.118,True)
            _sash(b,u,-.257,12.171,1.352,3.411,True)
            b.ring(u,15.582,.726,.936,-.324,.339,'trim')
            b.box(u,-.168,17.694,3.2,.622,.273,'trim')
    b.frame(56.838,57.301,0,1,12.35)
    for j in range(5):
        if j==2:continue
        u=(j+.5)*3.562
        _sash(b,u,-.211,1.104,1.38,2.715,True)
        _sash(b,u,-.236,6.626,1.352,3.118,True)
        _sash(b,u,-.254,12.171,1.352,3.411,True)
        b.ring(u,15.582,.726,.936,-.324,.339,'trim')
    b.frame(59.324,64.80,0,1,12.35)
    _sash(b,1.725,-.116,4.15,1.619,3.12,True)
    _sash(b,1.725,-.161,10.844,1.62,3.425,True)
    b.ring(1.725,14.269,.814,1.047,-.338,.341,'trim')
    b.flush('27 | Chapel and eastern apse · Strand Lane side')

def _estate(b):
    # Paired slate planters with clipped shrubs, wet zinc copings, a few
    # folded canvas parasols, copper basins, wheeled display frame & drains.
    box=b.box; R=b.r;b.frame(0,0,1,0,12.35)
    for k,x in enumerate((-115.5,-101.8,-85.2,-67.3,-56.75,-45.25,-34.1,-22.5,-13.99,-.081,14.86,26.78)):
        d=.246 if x<-90 else 1.129
        if x in (-.081,14.86):d=.187
        for h,w,a,m in ((.083,.698,.119,'iron'),(.341,.776,.514,'slate'),(.584,.819,.134,'black'),(.648,.861,.034,'iron')):
            box(x,d,h,w,w,a,m)
        for s in (-1,1):
            box(x+s*.334,d-.406,.334,.047,.031,.441,'iron')
            box(x-.398,d+s*.334,.334,.031,.047,.441,'iron')
        box(x,d-.411,.361,.71,.025,.041,'iron')
        for j in range(15):
            a=2*pi*j/15
            rr=R.uniform(.15,.322)
            h0=R.uniform(.605,.794)
            b.lathe(x+rr*cos(a),d+rr*sin(a),h0,[(0,.061),(.109,.202),(.257,.167),(.452,.055)],
                    R.choice(['leaves','ivy','boxwood']),7)
        b.lathe(x,d,.624,[(0,.28),(.333,.319),(.578,.24),(.653,.153)],'boxwood',10)
    for k,x in enumerate((-84.82,-71.61,-33.45,-22.29)):
        d=-.984
        box(x,d,.077,.929,.866,.147,'iron')
        box(x,d,.183,.35,.349,.079,'black')
        b.lathe(x,d,.178,[(0,.041),(.362,.039),(.42,.061),(.468,.047),(3.436,.041)],'slate',10)
        for j in range(12):
            # 12 stiff, individually pleated panels close around the runner.
            v=[]
            for H,r in [(1.02,.26),(1.45,.179),(2.204,.105),(2.799,.194),(3.452,.039)]:
                for i in (0,1,2):
                    a=(j+i*.5)*pi/6+.137*(H-1.02)
                    rho=r*(1-.282*(i%2))
                    v.append((x+rho*cos(a),d+rho*sin(a),H+.013*(i%2)))
            b.add(v,[(n,n+1,n+4,n+3) for row in range(4) for n in (row*3,row*3+1)],'canvas' if j%2 else 'canvas2')
        b.lathe(x,d,2.091,[(0,.141),(.167,.134)],'iron',14)
        b.lathe(x,d,3.411,[(0,.072),(.122,.078),(.177,.028)],'brass',10)
        for sx in (-1,1):
            X=x+sx*1.147
            for h,r,t in ((.046,.269,.054),(.078,.029,.64),(.723,.345,.053)):
                b.lathe(X,d,h,[(0,r),(t,r)],'iron' if h<.7 else 'wood',16)
            for side in (-1,1):
                Y=d+side*.549
                for dx in (-.157,.157):
                    for dy in (-.151,.151):box(X+dx,Y+dy,.239,.032,.032,.451,'iron')
                    box(X+dx,Y+side*.193,.581,.031,.036,.421,'iron')
                for q in range(3):
                    box(X,Y+(q-1)*.119,.478,.404,.096,.033,'wood')
                    box(X,Y+side*.207,.602+q*.085,.412,.032,.066,'wood')
    # Mortised grilles and small brass cover plates follow rainwater heads.
    for x in (-87.31,-67.625,-39.743,-17.494,17.494,28.63):
        box(x,.81,.008,.721,.422,.014,'slate')
        for j in range(12):
            box(x+(j-5.5)*.054,.81,.019,.029,.385,.011,'iron')
    b.flush('28 | Terrace edge · wintering restaurant, wet planters')

def build_architecture(mats=None):
    c=bpy.data.collections.new('KCL | 01 · Stone and stock')
    bpy.context.scene.collection.children.link(c)
    b=_M(c,_local_materials(mats),random.Random(1830))
    _kings(b)
    _opposite(b)
    _gateway(b)
    _annex(b)
    _estate(b)
    if '_somerset' in globals():_somerset(b)
    if '_plinth' in globals():_plinth(b)
    if '_sign' in globals():_sign(b)
    return {'collection':c.name,'objects':len(b.objects),'mesh_faces':sum(len(o.data.polygons) for o in b.objects),
            'portal':[7.0,9.35,12.35],'deck':12.35,'king_bays':25,'somerset_complete':'_somerset' in globals()}
