"""KCL Strand to Thames: original modular reconstruction, metres, local site axes."""
import bpy, math, random, sys, os, json, traceback
from mathutils import Vector
from pathlib import Path
from collections import defaultdict
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
Q=random.Random(18291870)
if (ROOT/'kcl_civil_details_deck_v2.py').is_file(): import kcl_civil_details_deck_v2 as kcl_civil_details
elif (ROOT/'kcl_civil_details.py').is_file(): import kcl_civil_details
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene
S.unit_settings.system='METRIC'
M={}
def fallback(key,c,r=.66,metal=0):
    m=bpy.data.materials.new(key); m.diffuse_color=(*c,1); m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF'); p.inputs['Base Color'].default_value=(*c,1)
    p.inputs['Roughness'].default_value=r; p.inputs['Metallic'].default_value=metal
    return m
SWATCH={'stone':(.44,.41,.34),'portland':(.61,.57,.49),'sandstone':(.47,.38,.26),'masonry':(.44,.37,.30),'stock':(.33,.24,.14),'brick':(.34,.24,.14),'redbrick':(.38,.14,.10),'trim':(.50,.46,.36),'asphalt':(.045,.051,.052),'paving':(.22,.23,.22),'granite':(.23,.24,.24),'metal':(.036,.041,.035),'iron':(.026,.029,.026),'water':(.064,.12,.112),'glass':(.083,.128,.148),'glass_lit':(.43,.28,.14),'slate':(.072,.082,.088),'bronze':(.14,.11,.07),'wood':(.12,.07,.045),'brass':(.31,.22,.10),'white':(.69,.69,.61),'puddle':(.075,.080,.081),'concrete':(.26,.26,.23),'yellow':(.62,.42,.066),'lamp':(.69,.43,.16),'quay':(.27,.25,.21),'bark':(.11,.084,.055),'leaf':(.10,.15,.052),'leaf_dark':(.049,.10,.037),'leaf_gold':(.23,.17,.056),'grass':(.095,.125,.05),'paint':(.50,.48,.36)}
try:
    import kcl_lookdev as look
    M.update(look.materials())
except ImportError: look=None
for k,c in SWATCH.items():
    if not M.get(k):
        M[k]=fallback(k,c,.10 if k in ('water','puddle') else .31 if k in ('asphalt','glass') else .68,.75 if k in ('iron','metal','bronze') else 0)
def collection(name):
    c=bpy.data.collections.new(name); S.collection.children.link(c); return c
def mesh(name,verts,faces,key,c):
    d=bpy.data.meshes.new(name); d.from_pydata(verts,[],faces); d.update()
    o=bpy.data.objects.new(name,d); c.objects.link(o)
    if key: o.data.materials.append(M[key])
    return o
class Batch:
    def __init__(self,c):
        self.c=c; self.d=defaultdict(lambda:([],[]))
    def poly(self,k,v,f):
        vs,fs=self.d[k]; n=len(vs); vs.extend(v); fs.extend(tuple(n+i for i in face) for face in f)
    def box(self,k,x,y,z,dx,dy,dz,ang=0):
        if min(dx,dy,dz)<=0: return
        co,si=math.cos(ang),math.sin(ang)
        self.poly(k,[(x+a*co-b*si,y+a*si+b*co,z+c) for c in (-dz/2,dz/2) for a,b in [(-dx/2,-dy/2),(dx/2,-dy/2),(dx/2,dy/2),(-dx/2,dy/2)]],[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
    def rod(self,k,a,b,r=.035,n=8,tip=None):
        a,b=Vector(a),Vector(b); d=b-a
        if d.length<.001: return
        u=d.normalized().cross(Vector((0,1,0)))
        if u.length<.01: u=d.normalized().cross(Vector((1,0,0)))
        u.normalize(); w=d.normalized().cross(u)
        p=[tuple(pt+(u*math.cos(j*math.tau/n)+w*math.sin(j*math.tau/n))*rad) for pt,rad in ((a,r),(b,r if tip is None else tip)) for j in range(n)]
        self.poly(k,p,[tuple(reversed(range(n))),tuple(range(n,n*2))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)])
    def geo(self,k,center,r,scale=(1,1,1)):
        x,y,z=center; a,b,c=[e*r for e in scale]
        # low-poly multi-tier foliage / irregular stones
        v=[(x,y,z-c),(x,y,z+c)]
        for zz,rr,offset in [(-.44,.79,0),(.36,.95,.35)]:
            for i in range(7):
                t=(i+offset)*math.tau/7
                v.append((x+a*rr*math.cos(t),y+b*rr*math.sin(t),z+c*zz))
        f=[(0,2+(i+1)%7,2+i) for i in range(7)]+[(1,9+i,9+(i+1)%7) for i in range(7)]
        f += [(2+i,2+(i+1)%7,9+(i+1)%7,9+i) for i in range(7)]
        self.poly(k,v,f)
    def end(self,prefix,bevel=0):
        for k,(v,f) in self.d.items():
            o=mesh(prefix+' / '+k,v,f,k,self.c)
            if bevel:
                m=o.modifiers.new('Stone arris','BEVEL'); m.width=bevel; m.segments=2
            if k in ('leaf','leaf_dark','leaf_gold','bark'):
                for p in o.data.polygons:p.use_smooth=True

def court_z(y): return 12.35
def emb_z(x): return 3.20+.19*math.sin((x+70)/80)
def edge(x):
    return kcl_civil_details.edge(x) if (ROOT/'kcl_civil_details.py').is_file() else -39+1.4*math.sin((x+110)/110)+.00007*(x+80)**2
def road_center(x):
    return kcl_civil_details.road(x) if (ROOT/'kcl_civil_details.py').is_file() else edge(x)+16.4
def ribbon(c,name,xs,lower,upper,z,key):
    v=[(x,f(x),z(x,f(x))) for x in xs for f in (lower,upper)]
    return mesh(name,v,[(2*i,2*i+2,2*i+3,2*i+1) for i in range(len(xs)-1)],key,c)
C=collection('01 • Surveyed topology | terrain and levels')
xs=list(range(-246,251,3))
ribbon(C,'Victoria Embankment carriageway',xs,lambda x:road_center(x)-7.8,lambda x:road_center(x)+7.8,lambda x,y:emb_z(x)+.035*(1-abs(y-road_center(x))/7.8),'asphalt')
ribbon(C,'Riverside pavement',xs,lambda x:edge(x)+.65,lambda x:road_center(x)-7.8,lambda x,y:emb_z(x)+.16,'paving')
ribbon(C,'Landward pavement',xs,lambda x:road_center(x)+7.8,lambda x:max(road_center(x)+11,kcl_civil_details.terrace_edge(x)+.10) if -169 < x < 56 and (ROOT/'kcl_civil_details.py').is_file() else road_center(x)+11,lambda x,y:emb_z(x)+.16,'paving')
ribbon(C,'Cycle Superhighway track',xs,lambda x:road_center(x)-11.9,lambda x:road_center(x)-8.05,lambda x,y:emb_z(x)+.169,'asphalt')
ys=list(range(14,117,2)); vv=[(x,y,court_z(y)) for y in ys for x in (-7,21)]
mesh('King’s Quadrangle • contemporary aggregate deck',vv,[(2*i,2*i+1,2*i+3,2*i+2) for i in range(len(ys)-1)],'gravel' if 'gravel' in M else 'paving',C)
B=Batch(C)
B.box('paving',-56,6.94,12.17,228,13.88,.36)
B.box('paving',7,13.91,12.207,28,.14,.28)
if not (ROOT/'kcl_civil_details.py').is_file(): B.box('concrete',-57,0,7.51,228,.8,9.50)
B.box('paving',-59,128,12.1,340,20,.30)
B.box('asphalt',-54,142,12.02,350,10,.28)
B.box('paving',-55,152,12.04,355,10,.40)
B.box('concrete',-56,76,6.13,232,150,12.24)
for y in range(115,126):
    B.box('granite',7,y,12.13,11,1.04,.43)
if (ROOT/'kcl_civil_details.py').is_file():
    kcl_civil_details.terrace(B)
# Segmented retaining blocks and stepped plinth return
for i,x in enumerate(range(-169,57)):
    for row in range(0 if (ROOT/'kcl_civil_details.py').is_file() else 15):
        B.box(Q.choice(('portland','stone','granite')),x+(.5 if row%2 else 0),-.30,3.83+row*.57,.978,.32,.552)
# Maintained seams at path boundaries
for x in range(-171,58):
    for y in (1.5,5.2,9.6,12.7):
        B.box('granite',x+.5,y,12.349,.97,.018,.009)
for y in range(18,112):
    for x in (-5.25,5.0,9.0,19.25):
        B.box('granite',x,y+.5,court_z(y+.5)+.001,.014,.975,.010)
B.end('Terrain construction')
C=collection('02 • Victoria Embankment | river wall, curbs, markings')
B=Batch(C)
for x in range(-244,249):
    e=edge(x); zz=emb_z(x)
    tang=math.atan2(edge(x+1)-e,1)
    for course in range(7):
        u=x+.5*(course%2)
        B.box(Q.choice(('stone','granite','quay')),u,edge(u),-.28+course*.57,.977,.76,.552,tang)
    B.box('stone',x,e,zz+.12,1.01,.93,.23,tang)
    B.box('granite',x,e+.12,zz+.34,1.01,.64,.24,tang)
    B.box('granite',x,road_center(x)-7.83,zz+.126,.992,.22,.17,tang)
    B.box('granite',x,road_center(x)+7.84,zz+.126,.992,.22,.17,tang)
    if x%9 in (0,1,2):
        B.box('paint',x,road_center(x),zz+.039,.96,.105,.006,tang)
    if x%17 not in (0,1):
        for y in (road_center(x)+7.15,road_center(x)+7.37):
            B.box('yellow',x,y,zz+.008,.98,.083,.005,tang)
    if x%13==0:
        for j in range(7):
            B.box('iron',x+j*.039,road_center(x)-7.59,zz+.012,.016,.32,.008,tang)
    if x%16==0:
        B.box('stone',x,e,zz+.47,.62,.67,.42,tang)
        B.box('granite',x,e,zz+.72,.75,.76,.11,tang)
B.end('Civil engineering')
W=collection('02b • Maintenance and damp granite')
for _key,_col,_rough in (
    ('repair_asphalt',(.024,.028,.032),.54),('wet_tar',(.013,.016,.018),.26),
    ('quay_damp',(.11,.096,.074),.64),('quay_green',(.073,.082,.046),.75)):
    if _key not in M:M[_key]=fallback(_key,_col,_rough)
WB=Batch(W)
sys.path.insert(0,str(ROOT/'versions'))
import kcl_embankment_wear_v1
kcl_embankment_wear_v1.add(WB,road_center,edge,emb_z)
WB.end('Tidal damp and patched infrastructure')
C=collection('03 • River Thames | tidal sheet and shoreline')
# Long curved edge, then mesh into the opposite bank rather than a blue horizon.
ribbon(C,'Thames • tidal water surface',list(range(-359,372,5)),lambda x:kcl_civil_details.south_edge(x)+.45 if (ROOT/'kcl_civil_details.py').is_file() else -355+7*math.sin(x/180),lambda x:edge(x)-.35,lambda x,y:.08,'water')
B=Batch(C)
for x in range(-238,244,2):
    y=edge(x)
    if Q.random()<.58:
        B.box('quay',x,y-.37,.1,Q.uniform(.25,1.85),.06,Q.uniform(.05,.21))
for i in range(29):
    x=Q.uniform(-220,235); y=edge(x)+Q.uniform(5,9)
    B.geo('puddle',(x,y,emb_z(x)+.162),Q.uniform(.25,1.2),(1,.27,.007))
B.end('Tidal variation')
C=collection('04 • Street furniture | Victorian iron, benches, drainage')
B=Batch(C)
def lamp(x,y,z,kind):
    B.box('iron',x,y,z+.12,.37,.37,.23)
    B.rod('iron',(x,y,z+.10),(x,y,z+.76),.142,12,.093)
    B.rod('bronze',(x,y,z+.38),(x,y,z+.44),.147,12,.142)
    B.rod('iron',(x,y,z+.67),(x,y,z+3.68),.072,12,.043)
    B.rod('iron',(x,y,z+3.65),(x,y,z+3.92),.077,12,.05)
    B.rod('lamp',(x,y,z+3.86),(x,y,z+4.29),.15,6,.23)
    for j in range(6):
        a=j*math.tau/6
        B.rod('iron',(x+.144*math.cos(a),y+.144*math.sin(a),z+3.85),(x+.231*math.cos(a),y+.231*math.sin(a),z+4.29),.016,5)
    B.rod('iron',(x,y,z+4.29),(x,y,z+4.48),.255,8,.08)
    B.geo('bronze',(x,y,z+4.53),.072,(1,1,1.35))
def bench(x,y,z):
    for dx in (-.72,.72):
        B.rod('iron',(x+dx,y-.16,z),(x+dx,y-.13,z+.44),.045)
        B.rod('iron',(x+dx,y+.16,z),(x+dx,y+.21,z+.85),.040)
    for n in range(5):
        B.box('wood',x,y-.21+n*.09,z+.47,1.85,.076,.056)
    for n in range(3):
        B.box('wood',x,y+.25+n*.022,z+.61+n*.102,1.85,.038,.074)
if (ROOT/'kcl_civil_details.py').is_file() and hasattr(kcl_civil_details,'dolphin_lamp'):
    for x in range(-224,241,16):
        kcl_civil_details.dolphin_lamp(B,x,edge(x),emb_z(x)+.76)
        kcl_civil_details.mooring(B,x,edge(x)-.435,emb_z(x)-.62)
        if x%32==0: bench(x+6,edge(x+6)+3.3,emb_z(x+6)+.16)
else:
    for x in range(-222,230,23):
        lamp(x,edge(x)+1.57,emb_z(x)+.18,0)
        if x%2==0:bench(x+5,edge(x)+3.3,emb_z(x)+.16)
for x in (-145,-123,-101,-79,-57,-35,18,41):
    lamp(x,1.65,12.35,1)
    if x%3:bench(x+3,3.1,12.35)
for y in (19,42,66,90,107):
    x=-5.85 if y%2 else 19.65
    lamp(x,y,court_z(y),1)
if (ROOT/'kcl_civil_details.py').is_file():
    kcl_civil_details.quad(B)
import kcl_quad_puddles_v1
kcl_quad_puddles_v1.add(B)
for x in range(-215,220,29):
    y=edge(x)+5.2; z=emb_z(x)+.16
    B.rod('iron',(x,y,z),(x,y,z+1.0),.14,12,.18)
    B.rod('iron',(x,y,z+.99),(x,y,z+1.05),.19,12,.15)
B.end('Historic fixtures')
C=collection('05 • London planes | street-tree canopy')
B=Batch(C)
def tree(x,y,z,r,h):
    bend=(Q.uniform(-.4,.4),Q.uniform(-.4,.4))
    A=(x,y,z); F=(x+bend[0],y+bend[1],z+h*.57)
    B.rod('bark',A,F,h*.026,10,h*.021)
    B.rod('bark',F,(x+bend[0]*2,y+bend[1]*2,z+h*.87),h*.022,8,.039)
    for branch in range(9):
        a=branch*2.39996+Q.random()*.5; d=Q.uniform(.42,.98)*r
        cx=x+d*math.cos(a); cy=y+d*math.sin(a); cz=z+h*Q.uniform(.65,1.04)
        B.rod('bark',F,(cx,cy,cz),h*.008,6,.022)
        for n in range(10):
            qx=cx+Q.uniform(-.8,.8)*r; qy=cy+Q.uniform(-.8,.8)*r; qz=cz+Q.uniform(-.45,.39)*r
            B.geo(Q.choices(('leaf','leaf_dark','leaf_gold'),(5,5,1))[0],(qx,qy,qz),Q.uniform(.21,.54)*r,(1,1,Q.uniform(.74,1.18)))
for x in range(-228,230,12):
    if x==-168:
        Q.random();Q.random();Q.random()
        continue
    if -9<x<20 or -167<x<-140:continue
    y=edge(x)+Q.uniform(3.4,5.5); z=emb_z(x)+.16
    B.box('iron',x,y,z+.007,1.2,1.2,.027)
    if (ROOT/'kcl_planes.py').is_file():
        import kcl_planes
        if (ROOT/'versions'/'kcl_plane_canopy_candidate.py').is_file():
            import kcl_plane_canopy_candidate as plane
        else: plane=kcl_planes
        plane.tree(B,x,y,z,Q.uniform(2.5,4.2),Q.uniform(10.0,14.2),x+301)
    else: tree(x,y,z,Q.uniform(2.5,4.2),Q.uniform(10.0,14.2))
B.end('Treed Embankment')
C=collection('06 • Urban context | not surveyed façades')
B=Batch(C)
def context_block(x,y,z,w,d,h,toward=-1):
    k=Q.choice(('stone','masonry','brick','portland'))
    B.box(k,x,y,z+h/2,w,d,h)
    front=y+toward*(d/2+.042)
    B.box('trim',x,y,z+h-.17,w+.4,d+.43,.36)
    B.box('slate',x,y,z+h+.42,w-.24,d-.24,.78)
    floors=max(2,round(h/3.5)); bays=max(2,round(w/3.1))
    for i in range(1,floors+1):
        zz=z+.7+i*(h-1.6)/(floors+1)
        for j in range(bays):
            xx=x-w/2+(j+.5)*w/bays
            B.box('trim',xx,front,zz,1.17,.14,1.83)
            B.box('glass',xx,front+toward*.084,zz,.84,.055,1.47)
            B.box('slate',xx,front+toward*.11,zz,.055,.044,1.43)
            B.box('trim',xx,front+toward*.11,zz-.89,1.31,.22,.14)
for x in range(-231,162,13):
    context_block(x,166+Q.uniform(-1,1),12.2,Q.uniform(12,15),Q.uniform(16,25),Q.uniform(13,24))
east_context=(ROOT/'kcl_east.py').is_file() and (ROOT/'refs'/'site_grid.json').is_file()
for x in range(60,225,15):
    if east_context: continue
    context_block(x,36+Q.uniform(-2,2),5.4,Q.uniform(13,17),Q.uniform(18,26),Q.uniform(12,26))
# Secondary levels and cross-river skyline proxy, marked inferred.
B.box('stone',-50,-358,2.25,680,18,4.5)
if (ROOT/'kcl_southbank.py').is_file():
    import kcl_southbank
    kcl_southbank.build(B)
    import kcl_southbank_foyer_v1
    kcl_southbank_foyer_v1.add(B)
import kcl_west_landmarks_v1
kcl_west_landmarks_v1.add(B)
if (ROOT/'versions'/'kcl_brettenham_candidate.py').is_file():
    import kcl_brettenham_candidate
    kcl_brettenham_candidate.add(B)
for x in range(-320,290,24):
    if (ROOT/'kcl_southbank.py').is_file() and -112<x<110: continue
    context_block(x,-378+Q.uniform(-5,5),4.3,Q.uniform(18,30),Q.uniform(20,36),Q.uniform(11,30),1)
if (ROOT/'kcl_civil_details.py').is_file():
    kcl_civil_details.bridge(B)
import kcl_bridge_finish_v3
kcl_bridge_finish_v3.bridge_surface(B)
B.end('Context proxy')
if east_context:
    import kcl_east
    E=collection('06b • Surrey Street and Strand Lane | OSM footprints')
    eb=Batch(E)
    kcl_east.build(eb)
    eb.end('OSM footprints and inferred façades')
C=collection('07 • Provisional architecture only when detail module is absent')
if (ROOT/'architecture.py').is_file():
    sys.path.insert(0,str(ROOT/'versions'))
    import architecture_v04_candidate as architecture
    architecture.build_architecture(M)
    if (ROOT/'versions'/'kcl_facade_weather_candidate.py').is_file():
        import kcl_facade_weather_candidate
        kcl_facade_weather_candidate.build(M)
else:
    B=Batch(C)
    for x,y,w,d,z,h in [(38,67,34,94,12.4,23),(-20,67,26,94,12.4,22),(-90,34,144,37,12.35,19),(-87,109,140,23,12.35,20),(7,127,70,12,12.35,19)]:
        B.box('portland',x,y,z+h/2,w,d,h)
        B.box('trim',x,y,z+h,w+.6,d+.6,.75)
    for x in (-.5,14.5):
        B.box('redbrick',x,14.1,16.5,11.5,2.3,8.3)
    B.box('redbrick',7,14.1,18.8,7,2.3,3.7)
    B.end('Mass study')
C=collection('08 • Cameras')
def cam(name,at,to,lens):
    d=bpy.data.cameras.new(name); d.lens=lens; d.clip_end=1400
    o=bpy.data.objects.new(name,d); C.objects.link(o)
    o.location=at;o.rotation_euler=(Vector(to)-o.location).to_track_quat('-Z','Y').to_euler()
    return o
if (ROOT/'kcl_cameras.py').is_file():
    import kcl_cameras
    if (ROOT/'kcl_civil_details.py').is_file():
        route=kcl_cameras.default_route(terrace_y=-6.4,west_x=-73)
        route[1:5]=[(6.15,80,12.35,36.5,7.8,.112),(6.18,74,12.35,54,10.3,.134),(6.25,68,12.35,72,11.0,.137),(6.51,52,12.35,22,4.8,.095)]
        CAMS=kcl_cameras.build_cameras(deck_z=12.35,road_z=3.35,terrace_y=-6.4,west_x=-73,route=route)
    else: CAMS=kcl_cameras.build_cameras(deck_z=12.35, road_z=3.35)
else:
    CAMS=[cam('CAM_01_Quadrangle',(-1.9,69.0,14.0),(16,26,20),27),cam('CAM_02_Arch',(7.2,23.0,14.0),(7,2,14.2),30),cam('CAM_03_Terrace',(-10,6,14.0),(-115,1,18.0),28),cam('CAM_04_Embankment',(-74,-36,5.02),(-101,0,16),32),cam('CAM_05_River',(-126,-155,17),(-61,29,16),33)]
if (ROOT/'kcl_cameras.py').is_file() and len(CAMS)>=5:
    o=CAMS[3]
    o.location=(10,-44.65,5.155)
    o.rotation_euler=kcl_cameras._euler(-169,6.5)
    o.data.shift_y=.085
    o.data.lens=28
if (ROOT/'kcl_bridge_route.py').is_file():
    import kcl_bridge_route
    CAMS.extend(kcl_bridge_route.build_secondary())
if east_context:
    CAMS.extend([
        cam('CAM_09_Surrey',(88,8.2,kcl_east.floor(8.2)+1.65),(90.7,58,13.4),27),
        cam('CAM_10_StrandLane',(61.45,16,kcl_east.floor(16)+1.65),(60.8,51,8.4),27)
    ])
if len(CAMS)>=8:
    t=CAMS[2]
    t.location=(-26,-4.9,14.1)
    t.rotation_euler=(Vector((-136,-10.9,15.1))-t.location).to_track_quat('-Z','Y').to_euler()
    t.data.shift_y=.015
    t.data.lens=27
    CAMS.append(cam('CAM_11_TerraceBridgeJunction',(-129,-7.05,13.99),(-154,-7.82,14.31),26))
if (ROOT/'versions'/'route_review_candidate.py').is_file() and bpy.data.objects.get("CAM_07_ToWaterloo"):
    from route_review_candidate import build_joined
    joined=build_joined()
    CAMS.append(joined)
    S.timeline_markers.new("WALK CONTINUOUS | terrace handoff",frame=int(joined['walk_splice']))
    S.timeline_markers.new("WALK CONTINUOUS | end on Waterloo Bridge",frame=int(joined['walk_last']))
    S['Walk hint']='Set CAM_12_Continuous active and play. Original CAM_06 and CAM_07 retained; narrative markers have no camera cuts.'
S.camera=CAMS[0] if CAMS else None
S.render.engine='CYCLES'
S.cycles.samples=20
S.cycles.use_denoising=(os.name=='nt')
S.cycles.max_bounces=6
S.cycles.transparent_max_bounces=6
try:
    pref=bpy.context.preferences.addons['cycles'].preferences
    for dtype in ('OPTIX','CUDA','HIP','ONEAPI'):
        try:
            pref.compute_device_type=dtype;pref.get_devices()
            found=False
            for d in pref.devices:
                d.use=(d.type==dtype)
                found=found or d.use
            if found:
                S.cycles.device='GPU';print('DEVICE',dtype);break
        except Exception:pass
except Exception:pass
if look: look.atmosphere(S)
else:
    W=bpy.data.worlds.new('Overcast London');S.world=W;W.use_nodes=True
    W.node_tree.nodes.get('Background').inputs['Color'].default_value=(.52,.60,.71,1)
    W.node_tree.nodes.get('Background').inputs['Strength'].default_value=.65
    d=bpy.data.lights.new('Diffused western sun','SUN');d.energy=1.05;d.angle=.45;d.color=(1,.90,.76)
    o=bpy.data.objects.new('Diffused western sun',d);S.collection.objects.link(o)
    o.rotation_euler=(math.radians(28),math.radians(-22),math.radians(27))
S.view_settings.view_transform='AgX'
S.render.resolution_x=1280; S.render.resolution_y=768; S.render.resolution_percentage=100
S.render.image_settings.file_format='PNG'
S.render.film_transparent=False
S['Editorial scale']='Metres. KCL site topology sourced; farther city masses are proxy geometry. Refer to sources and verification log.'
S['Project']='KCL | The Strand and Thames after rain'
S['Reference camera']='User reference not supplied in chat or initial folder. A publicly sourced Quad angle is a provisional substitute.'
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
if 'remodel_wet' in args:
    import kcl_wet_shaping_candidate
    kcl_wet_shaping_candidate.apply(M)
if 'air' in args and (ROOT/'kcl_air.py').is_file():
    import kcl_air
    kcl_air.add()
if 'lane_fill' in args:
    import kcl_lane_lighting_v2
    kcl_lane_lighting_v2.add()
version=next((a.split('=',1)[1] for a in args if a.startswith('version=')),'v01')
dst=ROOT/'versions'/('KCL_Riverfront_'+version+'.blend')
if dst.exists():raise FileExistsError(dst)
S.render.filepath='//../renders/'+version+'_'
bpy.ops.wm.save_as_mainfile(filepath=str(dst),compress=True)
rst={'blend':str(dst),'objects':len(S.objects),'mesh_polygons':sum(len(o.data.polygons) for o in S.objects if o.type=='MESH'),'cameras':[o.name for o in CAMS], 'device':S.cycles.device,'features':{'detailed_architecture':(ROOT/'architecture.py').is_file(),'lookdev':bool(look),'walkthrough':(ROOT/'kcl_cameras.py').is_file()}}
(ROOT/'logs'/('build_'+version+'.json')).write_text(json.dumps(rst,indent=2),encoding='utf8')
print('BUILD_OK',json.dumps(rst),flush=True)
if 'quick' in args or 'stills' in args:
    if 'quick' in args:
        S.render.resolution_percentage=60;S.cycles.samples=32
    else: S.cycles.samples=40
    base_ev=S.view_settings.exposure
    for i,o in enumerate(CAMS):
        if o.name in ('CAM_06_Walk','CAM_07_ToWaterloo','CAM_12_Continuous'): continue
        if 'quick' in args and i not in (0,2,4,7,10):continue
        S.view_settings.exposure=base_ev+float(o.get('suggested_exposure_ev',0))
        S.camera=o;S.render.filepath=str(ROOT/'renders'/(version+'_'+o.name+'.png'))
        bpy.ops.render.render(write_still=True)
        print('RENDER_OK',S.render.filepath,flush=True)
