"""Build the R258 street pass from the saved R257. Blender 4.3, Shapely 2.1."""
import bpy,sys,os,json,math,csv
from pathlib import Path
from mathutils import Vector
from collections import defaultdict
from math import sin,cos,atan2,pi
import numpy as np
sys.path.insert(0,os.environ.get("KCL_SHAPELY","D:/AI/scratch/kcl258-py311"))
import shapely as sh
from shapely.geometry import LineString as L, Polygon as P, box, Point
root=Path(__file__).resolve().parent
assert 'dotR257_' in bpy.data.filepath
scene=bpy.context.scene
out=root/'versions/KCL_Riverfront_dotR258_AfterRain.blend'
D=bpy.data
col=D.collections.new("R258 | Strand and river streets")
scene.collection.children.link(col)
def add(name,me):
    ob=D.objects.new('R258 | '+name,me);col.objects.link(ob);return ob
def mat(name,color,r):
    m=D.materials.new("R258 | "+name)
    m.use_nodes=True;m.diffuse_color=(*color,1)
    bs=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    bs.inputs['Base Color'].default_value=(*color,1);bs.inputs['Roughness'].default_value=r
    return m
def wet(name,orig,scale,bias):
    m=D.materials['KCL | Rain | '+orig].copy();m.name='R258 | '+name
    nt=m.node_tree
    for bs in list(nt.nodes):
        if bs.type!='BSDF_PRINCIPLED':continue
        for key,a,b in [('Roughness',scale,bias),('Coat Weight',.52,.0),('Coat Roughness',.78,.1)]:
            inp=bs.inputs.get(key)
            if not inp or not inp.is_linked:continue
            n=nt.nodes.new('ShaderNodeMath');n.operation='MULTIPLY_ADD';n.use_clamp=True
            n.location=(bs.location.x-215,bs.location.y-85*len([x for x in nt.nodes if x.label.startswith('R258')]))
            n.label='R258 '+key;n.inputs[1].default_value=a;n.inputs[2].default_value=b
            nt.links.new(inp.links[0].from_socket,n.inputs[0]);nt.links.new(n.outputs[0],inp)
    return m
road=wet('Rain-finished bitumen','repaired asphalt',.79,.105)
stone=wet('Honed Yorkstone','broad Yorkstone flags',.69,.215)
curb=mat('Flamed granite',(.315,.298,.26),.48)
gutter=mat('Basalt channel',(.064,.072,.077),.32)
iron=mat('Cast iron',(.023,.029,.031),.33)
ivory=mat('Weathered white road paint',(.595,.575,.49),.43)
brass=mat('Warm reflector',(.85,.55,.185),.34)
amber=mat('Ochre edging',(.49,.307,.074),.44)
for o in scene.objects:
    if o.type!='MESH':continue
    if o.name.startswith(('R16 Clement | asphalt','Strand.11 | 12','R16 | Aldwych east splay','OSM footprints and inferred façades / asphalt','R256 | Waterloo deck | asphalt')):
        for s in o.material_slots:
            if s.material and any(k in s.material.name.lower() for k in ('asphalt','tarmac','bitumen')):s.link='OBJECT';s.material=road
    if o.name.endswith('façades / paving') or o.name in ['Riverside pavement','R256 | Waterloo deck | paving']:
        for s in o.material_slots:
            if s.material and ('Yorkstone' in s.material.name or 'paving' in s.material.name):s.link='OBJECT';s.material=stone
raw=json.loads((root/'versions/site256.json').read_text(encoding='utf8'))
lines={k:g for typ,k,t,g in raw if typ=='l' and k in (975467062,38901197,845899934,39123705,156329913,1184089933,4277054)}
ar=lines[156329913]+lines[1184089933][1:]
sur=lines[975467062]
axis=L(lines[38901197][::-1]+lines[845899934][-2::-1])
# Shape individual arms with local transitions into the surveyed existing edge pairs.
main=P([(87.5,164.02),(159.9,159.30),(176,157.95),(179,157.38),(194.5,157.38),(194.5,163.38),(178.7,163.38),(159.9,165.1),(87.5,169.78)])
mel=P([(84.6,166.9),(90.35,166.9),(87.55,178.5),(82.0,178.5)])
west=L(sur).buffer(3.14,quad_segs=16)
south=L(ar).buffer(3.18,quad_segs=12).intersection(box(170,-9.6,201,163))
# Blended splay from the existing Aldwych north fork to the church island.
north=P([(167.5,199.4),(173,191.5),(178.3,182.5),(181.3,175),(183.6,167.2),(184.0,160.4),(196,160.2),(194.4,171),(193.1,180),(192.9,188),(191.7,193.3),(190.6,199.4)])
junction=sh.union_all([main,mel,west,south,north]).buffer(3.4,quad_segs=14).buffer(-3.4,quad_segs=14).simplify(.012)
domain=sh.union_all([box(75,154,194.1,198.9),box(175,-9.45,196,156)])
asphalt=junction.intersection(domain)
assert asphalt.is_valid and asphalt.geom_type=='Polygon'
# Keep open connections to the existing carriageways free of transverse kerbs.
ends=sh.union_all([box(76,176,92,182),box(90,149,105,155),box(165,188,194,203),box(193.6,154,198,180),box(170,-12,193,-8.8),P([(164,191),(180,170),(184,171),(174,191)])])
def grade(x,y):
    if y<150 and x>170:
        return float(np.interp(y,[-10,-8,0,63,111,150],[3.701,3.804,4.32,9.423,11.535,13.68]))
    if x<120:return 13.701
    if x<160:return 13.701-.00008*(x-120)
    return 13.6978-.00066*min(x-160,34)-max(y-184,0)*.00072
def polys(g):
    if g.is_empty:return
    if g.geom_type=='Polygon':
        if g.area>1.e-7:yield g
    elif hasattr(g,'geoms'):
        for part in g.geoms:yield from polys(part)
def tris(g):
    for part in polys(g):
        for q in sh.constrained_delaunay_triangles(part).geoms:
            if q.area>1e-8:yield list(sh.orient_polygons(q).exterior.coords)[:-1]
# Cut the original infill using each original triangle plane, preserving the slope outside the repair.
def carve(o,mask):
    import bmesh
    me=o.data
    bm=bmesh.new();bm.from_mesh(me)
    im=o.matrix_world.inverted()
    change=0
    for f in list(bm.faces):
        vs=[o.matrix_world@v.co for v in f.verts]
        q=P([(p.x,p.y) for p in vs])
        if not q.is_valid or q.area<.00001 or not q.intersects(mask):continue
        n=(vs[1]-vs[0]).cross(vs[2]-vs[0])
        if abs(n.z)<.000001:continue
        p=vs[0];mi=f.material_index
        fragments=q.difference(mask)
        bm.faces.remove(f);change+=1
        for t in tris(fragments):
            coords=[im@Vector((x,y,p.z-((x-p.x)*n.x+(y-p.y)*n.y)/n.z)) for x,y in t]
            bm.faces.new([bm.verts.new(v) for v in coords]).material_index=mi
    bm.to_mesh(me);bm.free();me.update();print('CUT',o.name,change,flush=True)
carve(next(o for o in scene.objects if o.name.endswith('façades / paving')),asphalt.buffer(-.055))
# Archive the former rectangular return only in the source version.
old=next(o for o in scene.objects if o.name.endswith('Strand east bus return'))
old.hide_render=True;old.hide_viewport=True
groups={}
def face(name,material,vs):
    verts,fs,lookup=groups.setdefault((name,material),([],[],{}))
    ids=[]
    for v in vs:
        k=tuple(round(float(a),5) for a in v)
        if k not in lookup:lookup[k]=len(verts);verts.append(k)
        ids.append(lookup[k])
    if len(set(ids))==len(vs):fs.append(ids)
def sheet(name,material,g,bias,step=3):
    if g.is_empty:return
    def emit(piece):
        for t in tris(piece):face(name,material,[(x,y,grade(x,y)+bias) for x,y in t])
    if not step:emit(g);return
    # Split on grade breakpoints to avoid triangles bridging different slopes.
    x0,y0,x1,y1=g.bounds
    yy=sorted(set([y0,y1]+[v for v in range(math.ceil(y0),math.ceil(y1),step) if y0<v<y1]+[v for v in [-8,0,63,111,150,184] if y0<v<y1]))
    for a,b in zip(yy,yy[1:]):
        piece=g.intersection(box(x0-1,a,x1+1,b))
        if piece.is_empty:continue
        if b<151:emit(piece);continue
        for u,v in [(70,120),(120,160),(160,210)]:emit(piece.intersection(box(u,a-1,v,b+1)))
def walls(name,material,g,bottom,top):
    for p in polys(g):
        for ring in [p.exterior,*p.interiors]:
            co=list(ring.segmentize(1.25).coords)
            for (x,y),(a,b) in zip(co,co[1:]):
                z,w=grade(x,y),grade(a,b)
                face(name,material,[(x,y,z+bottom),(a,b,w+bottom),(a,b,w+top),(x,y,z+top)])
sheet('Carriageway',road,asphalt,0)
walls('Road base',gutter,asphalt,-.135,0)
def band(low,high):
    return junction.buffer(high).difference(junction.buffer(low)).intersection(domain).difference(ends)
drains=band(-.204,-.006)
edge=band(-.005,.235)
pavers=band(.235,1.65)
# Taper western edges into the existing pedestrian surface; preserve the church landscaping.
sheet('Drainage channels',gutter,drains,.005)
sheet('Kerbstones',curb,edge,.073)
walls('Kerb reveals',curb,edge,-.11,.073)
sheet('Footway margin',stone,pavers,.066)
walls('Footway reveal',curb,pavers,-.13,.066)

def stroke(g,width,offset,name,m):
    sheet(name,m,g.buffer(width/2,cap_style='flat').intersection(asphalt),offset,0)
def strip(line,start,end,width,off,name,m):
    stroke(L([line.interpolate(start),line.interpolate(end)]),width,off,name,m)
for line,a,b,pitch,length in [(L(ar),9,157,6,2.0),(L(lines[39123705]),8,34,5.6,2.6),(axis,10,94,6,1.95)]:
    for d in np.arange(a,b,pitch):
        if line==axis and 66<d<70:continue
        strip(line,d,d+length,.092,.009,"Centre dashes",ivory)
for xx,yy,ang in [(102,165.97,-.065),(175,161.0,-.074),(191.65,151.65,pi*.5),(186.4,176.5,1.85)]:
    def q(u,v):return (xx+u*cos(ang)-v*sin(ang),yy+u*sin(ang)+v*cos(ang))
    for side in [-1,1]:
        for j in range(-5,6):
            stroke(L([q(side*1.55,j*.475-.065),q(side*1.55,j*.475+.065)]),.125,.007,'Crossing studs',ivory)
    for j in range(-2,3):
        stroke(L([q(-1.35,j*.57),q(1.35,j*.57)]),.042,.005,'Grip strips',gutter)
for x in (106,121,138,154,168):
    y=166.9-.0649*(x-87.5)
    for sign in (-1,1):
        for j in range(8):
            xx=x+j*.063
            sheet('Gully grilles',iron,box(xx,y+sign*2.79-.084,xx+.04,y+sign*2.79+.084),.011,0)
def pole(x,y,base,r,z0,z1,m,name):
    def ring(z):return [(x+r*cos(k*pi/8),y+r*sin(k*pi/8),base+z) for k in range(16)]
    a,b=ring(z0),ring(z1)
    for j in range(16):face(name,m,[a[j-1],a[j],b[j],b[j-1]])
    face(name,m,b)
for x,y in [(83.6,165.5),(85.1,163.1),(86.8,161.7),(92.3,171.35),(95.1,170.82),(103.7,162.05),(103.9,169.8),(173,165.25),(172.75,157.0),(187.35,152.4),(195.8,152.4)]:
    if junction.distance(Point(x,y))<.48: continue
    base=grade(x,y)
    for z0,z1,r,m in [(-.12,.16,.117,iron),(.16,.84,.079,iron),(.84,.915,.083,brass),(.915,1.,.08,iron)]:
        pole(x,y,base,r,z0,z1,m,'Bollards' if m==iron else 'Reflectors')
# Two short double yellow sections beside restricted kerbs, away from crossings.
for d in [-2.42,-2.57,2.42,2.57]:
    for start,end in [(105,124),(144,170)]:
        stroke(L([(x,166.9-.0649*(x-87.5)+d) for x in range(start,end+1)]),.053,.007,'Kerbside paint',amber)
for (name,m),(v,f,_) in groups.items():
    me=D.meshes.new('R258 | '+name);me.from_pydata(v,[],f);me.validate();me.update()
    ob=add(name,me);me.materials.append(m)
    if name in ('Bollards','Kerbstones','Kerb reveals'):
        mod=ob.modifiers.new('Eased edges','BEVEL');mod.width=.008;mod.segments=2
print('STREET',round(asphalt.area,1),flush=True)
vehs={o.name.split(' | ')[-1]:o for o in scene.objects if o.name.startswith(('CityLife | Bus','CityLife | Car'))}
assert len(vehs)==25
for o in vehs.values():o.hide_set(True)
bpy.context.view_layer.update()
dg=bpy.context.evaluated_depsgraph_get()
def cast(x,y,z):
    ok,p,n,i,o,_=scene.ray_cast(dg,(x,y,z),(0,0,-1),distance=5)
    if not ok:return '',0,''
    m=o.data.materials[o.data.polygons[i].material_index] if o.type=='MESH' and 0<=i<len(o.data.polygons) and len(o.data.materials) else None
    return o.name,p.z,m.name if m else ''
def drive(n):
    return n.startswith(('R258 | Aldwych fork','R258 | Aldwych dash','R258 | Carriageway','R258 | Centre dashes','R258 | Kerbside paint','R258 | Grip strips','R258 | Crossing studs','R256 | Waterloo deck | asphalt','R256 | Waterloo deck | paint','R216 only | Victoria Embankment carriageway'))
# Sample the centre, axle line, and all four exterior corners. Fit pitch/roll to the support plane.
placed=[];report=[]
def park(tag,x,y,yaw,z,latmax=1.1):
    v=vehs[tag];c=cos(yaw);s=sin(yaw)
    l,w=v.dimensions.x/2,v.dimensions.y/2
    for df in (0,1,-1,2,-2,3,-3,5,-5,7,-7):
        for dl in (0,.35,-.35,.7,-.7,1,-1):
            if abs(dl)>latmax:continue
            X,Y=x+df*c-dl*s,y+df*s+dl*c
            if any(math.hypot(X-a,Y-b)<l+ll+2.5 for a,b,ll in placed):continue
            pts=[(0,0),(l,w),(l,-w),(-l,w),(-l,-w),(0,w),(0,-w),(l,0),(-l,0)]
            hits=[]
            for a,b in pts:
                hit=cast(X+c*a-s*b,Y+s*a+c*b,z)
                if not drive(hit[0]):break
                hits.append(hit)
            if len(hits)<len(pts):continue
            zz=np.array([h[1] for h in hits]);A=np.array([[1,a,b] for a,b in pts])
            h,p,r=np.linalg.lstsq(A,zz,rcond=None)[0]
            err=max(abs(A@np.array([h,p,r])-zz))
            if err>.065:continue
            v.location=(X,Y,h+.005);v.rotation_euler=(math.atan(r),-math.atan(p),yaw)
            placed.append((X,Y,l));report.append([tag,X,Y,h,yaw,err,*[q[0] for q in hits]])
            return
    raise RuntimeError(('vehicle off route',tag,x,y,cast(x,y,z)))
for i,(tag,y,side) in enumerate([('Bus 00',-29,1),('Car 00',-40,-1),('Car 01',-55,1),('Bus 01',-86,-1),('Bus 02',-113,1),('Car 02',-126,1),('Bus 03',-151,-1),('Car 03',-183,-1),('Bus 04',-223,1),('Bus 05',-276,-1)]):
    park(tag,-165.5-.09334*(y-11.7)-side*3.35,y,atan2(1,-.09334)+(0 if side==1 else pi),16.6)
for tag,x,y,theta in [('Car 04',-132,-34.4,3.19),('Car 05',-106,-25.1,.04),('Car 06',-95,-34.5,3.16),('Bus 06',-76,-24.5,.012),('Car 07',-56,-33.9,3.119),('Bus 07',-35,-34.5,3.07),('Bus 08',-12,-27.1,-.091),('Car 08',3,-36.3,3.04),('Car 09',18,-31.6,-.116),('Car 10',39,-40.8,3.0),('Car 11',80,-40.1,-.159)]:
    park(tag,x,y,theta,5.27)
for tag,x,y,yaw in [('Bus 09',143,164.58,-.065),('Car 12',114,163.78,pi-.065),('Car 13',166,160.37,pi-.072),('Car 14',191.1,172.35,pi/2+.145)]:
    park(tag,x,y,yaw,14.63,.7)
with (root/'logs/vehicles258.csv').open('w',newline='',encoding='utf-8-sig') as f:
    w=csv.writer(f);w.writerow(['name','x','y','z','yaw','maxDeviation','centre','FL','FR','RL','RR','L','R','F','B']);w.writerows(report)
print('PARKED',len(report),flush=True)

# Data-driven regression probes. Ignore static traffic while tracing road surfaces.
def verify():
    problems=[];rows=[]
    def sample(tag,x,y):
        name,z,m=cast(x,y,grade(x,y)+.43)
        rows.append([tag,x,y,z,name,m])
        if not drive(name) and not ('asphalt' in name or 'service turn' in name or 'grade | road' in name):problems.append((tag,round(x,2),round(y,2),name))
        return z
    for y in (160,161,162,163):
        z=[sample('Y'+str(y),x,y) for x in np.arange(155,182,.1)]
        print('TRANSECT',y,round(max(abs(np.diff(z))),5),flush=True)
    for k in [38901197,845899934,39123705,156329913,975467062,4277054]:
        l=L(lines[k])
        for d in np.arange(.05,l.length,.25):
            a,b=l.interpolate(d-.04),l.interpolate(d+.04)
            t=atan2(b.y-a.y,b.x-a.x);q=l.interpolate(d)
            if k==39123705 and q.y>198.6:continue
            if k==4277054 and q.y>181:continue
            for side in (-1.5,0,1.5):
                sample(k,q.x-side*sin(t),q.y+side*cos(t))
    print('PROBES',len(rows),'alerts',len(problems),problems[:4],problems[-4:],flush=True)
    with (root/'logs/roads258.csv').open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.writer(f);w.writerow(['way','x','y','z','object','material']);w.writerows(rows)
    return len(problems)
# Re-home two pedestrians displaced by the Arundel Street crossing.
def settle_pedestrians():
    import bpy
    scene=bpy.context.scene
    dg=bpy.context.evaluated_depsgraph_get()
    for num,x,y in [(60,195.43,144.35),(61,195.08,143.31)]:
        ob=bpy.data.objects['CityLife | Ped %03d'%num]
        if abs(ob.location.x-x)<.0001:continue
        ok,p,n,idx,ground,_=scene.ray_cast(dg,(x,y,14.1),(0,0,-1),distance=2)
        assert ok and ground.name=='R258 | Footway margin',(num,ground)
        ob.location=(x,y,p.z+.004)
        print('WALK',num,ground.name,tuple(ob.location),flush=True)
    bpy.context.view_layer.update()
settle_pedestrians()
sys.path.insert(0,str(root))
import finish_r258
alerts=verify()
for o in vehs.values():o.hide_set(False)
scene['R258_streets']='Strand | Surrey | Aldwych | Arundel. Local junction reconstruction and rain shader pass.'
scene['R258_audit']=f'{len(report)} vehicles / {alerts} surface alerts'
scene.render.resolution_x=1920;scene.render.resolution_y=1080;scene.render.resolution_percentage=100
scene.render.fps=30;scene.cycles.samples=32
scene.render.engine='CYCLES'
bpy.context.view_layer.update()
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
print('SAVED',out,flush=True)

