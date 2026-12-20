"""R256 | Build the central London extension in the existing metre grid. Run with python -I."""
from pathlib import Path
from collections import Counter, defaultdict
from math import atan2, sin, cos, pi, hypot, radians, ceil, floor
import sys, json, random, re
import numpy as np
from scipy import ndimage

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / 'versions'
sys.path.insert(0, str(CACHE/'geo256_lib'))
import shapely as sh
from shapely import Point, Polygon, LineString, box
from shapely.affinity import rotate

rng = random.Random(256)
CX,CY = -265.65787,-24.86983
frame = rotate(box(CX-668,CY-476,CX+668,CY+476),-23.73)
zone = frame.buffer(75,join_style=2)
raw = json.loads((CACHE/'site256.json').read_text(encoding='utf8'))
areas, lines, stems = [], [], []
for kind,oid,t,g in raw:
    if kind=='n':
        if t.get('natural')=='tree' and zone.contains(Point(g)): stems.append(g)
    elif kind=='l':
        if len(g)>1 and zone.intersects(line:=LineString(g)): lines.append((oid,t,line))
    else:
        for rings in g:
            p=Polygon(rings[0],rings[1:]).buffer(0)
            if p.intersects(zone): areas.append((oid,t,p))
river=next(Polygon(p.exterior) for i,t,p in areas if t.get('water')=='river')
land=zone.difference(river)
sh.prepare(river)
old=sh.union_all([Polygon(r).buffer(0) for r in json.loads((CACHE/'roofs256.json').read_text())]).buffer(.55)
sh.prepare(old)
orig_meta=json.loads((CACHE/'orig_trees_and_decks256.json').read_text()) if (CACHE/'orig_trees_and_decks256.json').exists() else {'tree_cells':[],'deck_block_cells':[],'clement_z':{}}
orig_tree_cells={tuple(c) for c in orig_meta['tree_cells']}
deck_block_cells={tuple(c) for c in orig_meta['deck_block_cells']}
clement_z=orig_meta['clement_z']

# Match the old project datum at the Thames, high terrace and existing walks.
lidar=np.load(CACHE/'height256/ea_lidar_1m.npz')
xs,ys=lidar['x'],lidar['y']
x0,y0=xs[0],ys[0]
surface=lidar['surface']
dtm=lidar['ground']
idx=ndimage.distance_transform_edt(~np.isfinite(dtm),return_indices=True,return_distances=False)
zmap=ndimage.gaussian_filter(np.clip(dtm[tuple(idx)]-1.35,3.12,38),4)
X,Y=xs[None,:],ys[:,None]

def ease(x):
    a=np.clip(x,0,1)
    return a*a*(3-2*a)

def blend(x1,y1,x2,y2,z,pad):
    k=ease(1-np.maximum(np.maximum(x1-X,X-x2),np.maximum(y1-Y,Y-y2))/pad)
    zmap[:]+=k*(z-zmap)

blend(-320,-640,255,-340,3.16,45)
blend(-240,-100,247,-14,2.86,21)
blend(-171,-12,58,121,2.4,8)
blend(-175,124,165,195,12.01,28)
blend(155,152,205,196,13.62,18)
blend(205,152,352,207,13.62-np.clip((X-190)/155,0,1)*2.15,16)
blend(55,0,183,139,2.95+np.clip(Y/143,0,1)*9.1,14)
blend(-204,-13,-157,98,2.82,10)
blend(-176,5,-159,112,11.8,11)
blend(-112,-520,-90,-353,3.07,10)
blend(-195,120,-132,186,12.42,18)

def grade(x,y,grid=zmap):
    i=min(len(xs)-2,max(0,int(x-x0))); j=min(len(ys)-2,max(0,int(y-y0)))
    u=max(0.,min(1.,x-x0-i)); v=max(0.,min(1.,y-y0-j))
    return float((grid[j,i]*(1-u)+grid[j,i+1]*u)*(1-v)+(grid[j+1,i]*(1-u)+grid[j+1,i+1]*u)*v)

def heights(p):
    a,b,c,d=p.bounds
    i,j=np.searchsorted(xs,[a,c]); k,l=np.searchsorted(ys,[b,d])
    sel=sh.contains_xy(p,xs[None,i:j],ys[k:l,None])
    vals=surface[k:l,i:j][sel]
    return vals[np.isfinite(vals)]-1.35

def polygons(g,min_area=.01):
    if g.is_empty:return
    if g.geom_type=='Polygon':
        if g.area>=min_area:yield sh.orient_polygons(g)
    elif hasattr(g,'geoms'):
        for p in g.geoms:yield from polygons(p,min_area)

def paths(g):
    if g.geom_type=='LineString':
        if g.length>.05:yield g
    elif hasattr(g,'geoms'):
        for p in g.geoms:yield from paths(p)

def num(t,k,fallback=0.):
    m=re.match(r'-?\d+(?:\.\d+)?',t.get(k,''))
    return float(m[0]) if m else fallback

def axis(p):
    a,b,c,*_=p.minimum_rotated_rectangle.exterior.coords
    if mathdist(a,b)<mathdist(b,c): a,b,c=b,c,_[0]
    return atan2(b[1]-a[1],b[0]-a[0]), mathdist(a,b), mathdist(b,c)

def mathdist(a,b):return hypot(b[0]-a[0],b[1]-a[1])

# Indexed polygon soup: grouped by building or public-realm layer, not a single flattened mesh.
meshes={}; stats=Counter(); records=[]; treepoints=[]
class Mesh:
    def __init__(self,label):
        self.label=label; self.v=[]; self.f=[]; self.material=[]; self.palette=[]
        meshes[label]=self
    def face(self,m,points):
        if len(points)<3:return
        j=len(self.v); self.v.extend(points); self.f.append(list(range(j,j+len(points))))
        if m not in self.palette:self.palette.append(m)
        self.material.append(self.palette.index(m))
    def cap(self,m,p,z):
        for t in sh.constrained_delaunay_triangles(p).geoms:
            a,b,c,_=t.exterior.coords
            if not t.exterior.is_ccw:a,c=c,a
            self.face(m,[(x,y,z(x,y) if callable(z) else z) for x,y in (a,b,c)])
    def wall(self,m,p,lo,hi):
        for r in [p.exterior,*p.interiors]:
            pts=list(r.coords)
            for a,b in zip(pts,pts[1:]):
                za,zb=(lo(*a),lo(*b)) if callable(lo) else (lo,lo)
                ta,tb=(hi(*a),hi(*b)) if callable(hi) else (hi,hi)
                self.face(m,[(*a,za),(*b,zb),(*b,tb),(*a,ta)])
    def block(self,m,x,y,z,l,w,h,ang=0,top=None):
        c,s=cos(ang),sin(ang)
        ring=[(x+u*c-v*s,y+u*s+v*c) for u,v in ((-l/2,-w/2),(l/2,-w/2),(l/2,w/2),(-l/2,w/2))]
        self.face(top or m,[(i,j,z+h) for i,j in ring]);self.face(m,[(i,j,z) for i,j in reversed(ring)])
        for a,b in zip(ring,ring[1:]+ring[:1]):self.face(m,[(*a,z),(*b,z),(*b,z+h),(*a,z+h)])
    def drum(self,m,x,y,z,r,rt,h,n=12,ang=0):
        def ring(rad,Z):return [(x+rad*cos(ang+2*pi*i/n),y+rad*sin(ang+2*pi*i/n),Z) for i in range(n)]
        a,b=ring(r,z),ring(max(.005,rt),z+h)
        for i in range(n):self.face(m,[a[i-1],a[i],b[i],b[i-1]])
        self.face(m,b)

# Kingsway 两侧正线与地下通道出口不是同一个地表。用两侧路缘恢复上层道路，
# 匝道面另从未平滑的 LiDAR 中线取值，避免把深槽摊到两侧车道上。
portal_y, merge_y = 345., 447.
ramp_left, ramp_right = 21.6, 27.6
ramp_cut = box(ramp_left, portal_y, ramp_right, merge_y)
road_map = zmap.copy()
west, east = int(11-x0), int(39-x0)
profile = zmap[:, west:west+1] + (zmap[:, east:east+1]-zmap[:, west:west+1]) * ((X-11)/28)
road_map += (profile-road_map)*ease((Y-322)/14)*ease((460-Y)/14)*ease((X-10)/4)*ease((40-X)/4)
del profile
# 在 Aldwych 原有步行广场与新道路之间平滑过渡，避免 8 m 地形格穿过弯道。
ald_z = np.interp(Y,[145,160,178,195,207,219],[12.42,12.53,12.58,12.88,13.61,15.04])
road_map += (ald_z-road_map)*ease((Y-145)/12)*ease((223-Y)/12)*ease((X+164)/12)*ease((-91-X)/12)

# Terrain and road polygons share cell boundaries, so long ways follow the sloping land.
def tiles(g,step):
    if g.is_empty:return
    a,b,c,d=g.bounds
    for i in range(floor(a/step)*step,ceil(c/step)*step,step):
        part=g.intersection(box(i,b-1,i+step,d+1))
        if part.is_empty:continue
        _,u,_,v=part.bounds
        for j in range(floor(u/step)*step,ceil(v/step)*step,step):
            yield from polygons(part.intersection(box(i,j,i+step,j+step)))

def street_grade(x,y):
    z=grade(x,y,road_map)
    if 270<x<295 and 150<y<168:
        k=min(1.,(y-150)/6,(168-y)/4,(x-270)/8,(295-x)/9)
        z+=k*(12.348-.0166*(x-278)-z)
    return z

def paving_base(x,y):
    z=street_grade(x,y)-.09
    # Clement 原场景的两条车道与中间的石板来自独立实测网格。
    # 只压低下方的填充面，不移动路面或沿街各栋的标高。
    if 280<=x<=344 and 160<=y<=208:
        z=min(z,float(np.interp(x,[280,288,296,304,312,320,328,336,344],
                                [12.28,12.14,11.98,11.83,11.68,11.54,11.40,11.37,11.38])))
    return z

def paving_grade(x,y):
    z=street_grade(x,y)
    if -136<x<-104 and 165<y<214:
        # 与 Strand.11 石板端点和 N11 立面底座齐平，横向渐变在路缘内侧结束。
        back=min(13.677,12.247+(x+146)*.0397)
        limit=float(np.interp(y,[165,171,178.7,198,211,214],[-136.8,-131.2,-123.85,-113,-104.48,-102]))
        z+=max(0.,back-.158-z)*min(1.,max(0.,(x-limit+4.2)/4.2))
    return z

def carpet(M,m,g,offset,step=9):
    level=paving_grade if m=='york' else street_grade
    for p in tiles(g,step):M.cap(m,p,lambda x,y:level(x,y)+offset)

terrain=Mesh('01 Ground | EA terrain')
for p in tiles(land.difference(ramp_cut),8):terrain.cap('paving',p,paving_base)
for p in polygons(land):terrain.wall('quay',p,-2,paving_base)
# A continuous backing under the original three water meshes closes tiny shoreline seams.
for p in polygons(river.intersection(zone)):terrain.cap('river',p,.035)
streets=Mesh('02 Streets | carriageways')
walks=Mesh('02 Streets | footways and squares')
gardens=Mesh('03 Gardens | lawns and planting')
quays=Mesh('04 River | pontoons and gangways')
tracks=Mesh('05 Rail | South Eastern Main Line')
strand_piazza=Polygon([(-145.5,138),(162,138),(162,181),(-118,181),(-127,174),(-137,164),(-145.5,154)])
core=sh.union_all([box(-159,-15,91,118),box(-145.5,118,91,151),strand_piazza,box(159,150,346,206),box(159,174,182,206),box(-302,-95,244,-18),box(-205,-20,-158,120),box(90,-30,180,150),box(-134,-514,110,-344),box(-195,-545,21,-485),box(115,-525,260,-498)])
cg_box=box(-455,225,-245,415)
ts_box=box(-895,-35,-695,145)
sb_box=box(-950,-680,550,-235)
parks=[];roadmask=[];platforms=[];tree_exclude=[];square_polys=[]
for i,t,p in areas:
    if t.get('leisure') in ('park','garden','pitch','playground') or t.get('landuse') in ('grass','flowerbed','village_green','recreation_ground') or t.get('natural') in ('grassland','scrub','wood'):
        parks.append(p.intersection(land))
    if t.get('place')=='square' or t.get('area:highway') in ('footway','pedestrian') or t.get('highway')=='pedestrian':
        square_polys.append(p.intersection(land).difference(core))
    if t.get('man_made')=='pier':
        for g in polygons(p):
            quays.wall('iron',g,-.5,1.56);quays.cap('deck',g,1.56)
            for pt in np.arange(0,g.exterior.length,10):
                q=g.exterior.interpolate(pt);quays.drum('iron',q.x,q.y,.12,.19,.18,2.1,7)
            stats['piers']+=1
    if t.get('amenity')=='fountain' and i!=559178841:
        x,y=p.centroid.coords[0];z=grade(x,y)
        for g in polygons(p):
            quays.cap('pool',g,z+.44);quays.wall('stone',g,z-.6,z+.5)
            for rim in polygons(g.buffer(.5).difference(g)):quays.cap('chalk',rim,z+.52)
        if p.area>350:
            for r,rt,h in [(4.5,3.3,.75),(1.8,.88,2.1),(1.3,3.4,.85),(.62,.24,1.45)]:
                quays.drum('bronze',x,y,z,r,rt,h,24);z+=h
    if t.get('building') and t['building'] not in ('no','boat','ship'):tree_exclude.append(p)
roadwidth={'primary':9.4,'primary_link':6.0,'secondary':8.4,'tertiary':7.2,'residential':5.2,'unclassified':5.2,'service':3.8,'pedestrian':5.2,'cycleway':1.8,'footway':2.1,'path':1.6,'steps':2.4}
roadways=defaultdict(list);rail=[];major_segs=[];all_road_segs=[];wide_road_bufs=[];bus_polys=[];mall_polys=[]
MAJOR_NAMES={'Strand','Aldwych','Victoria Embankment','Charing Cross Road','Northumberland Avenue','Whitehall','Waterloo Road','York Road','Kingsway','Shaftesbury Avenue','Fleet Street','The Mall'}
cg_piazza_core=box(-420,255,-290,375)
for i,t,l in lines:
    h=t.get('highway')
    if t.get('railway')=='rail':rail.append(l.intersection(zone));continue
    if h not in roadwidth or t.get('area')=='yes' or t.get('indoor')=='yes' or t.get('location')=='underground' or num(t,'layer')<0 or t.get('tunnel','no')!='no' or num(t,'level')!=0:continue
    if t.get('bridge') or num(t,'layer')>0:continue
    width=min(18,max(.9,num(t,'width',max(roadwidth[h],num(t,'lanes')*2.96))))
    key='walk' if h in ('footway','path','steps','pedestrian') else 'cycle' if h=='cycleway' else 'lane' if h=='service' else 'road'
    if h=='cycleway' and i in (1176286111,1340216930,1340216931,1340216932,1478972015,1478972017):
        # Wellington 广场穿行连接段与步道共用石材，不把路口残段做成独立蓝色车道。
        key='walk'
    rname=t.get('name','')
    if rname in MAJOR_NAMES and key=='road':width=max(width,11.4)
    if rname=='Victoria Embankment' and key=='road':
        use=l.intersection(land).difference(box(-245,-120,245,20))
    else:use=l.intersection(land).difference(core)
    for part in paths(use):
        if part.length<.3:continue
        # Keep Covent Garden cobbled piazza free of stubby asphalt service spurs
        if key in ('lane','road') and h in ('service','unclassified','residential') and part.length<22 and cg_piazza_core.contains(part.centroid):
            continue
        buf=part.buffer(width/2,quad_segs=6)
        roadways[key].append(buf);stats['way_sections']+=1
        if key=='road':
            if rname=='The Mall':
                mall_polys.append(buf)
            if width>=7.5:
                wide_road_bufs.append(buf)
            all_road_segs.append((part,width,rname,h))
            if h in ('primary','primary_link','secondary','tertiary') or rname in MAJOR_NAMES:
                major_segs.append((part,width,rname,h))

# Strict layered road & raised sidewalk hierarchy:
# terrain (-0.09) -> asphalt (+0.02) -> cycle/markings (+0.028..+0.044) -> raised 14cm granite kerb & Yorkstone sidewalk (+0.158..+0.162)
road_u=sh.union_all(roadways['road'],grid_size=.02).simplify(.04) if roadways['road'] else Polygon()
# 在原有 Clement 路口的预留开口接入 Essex Street，去掉原裁剪线上的圆头。
essex_link=Polygon([(282.42,149.6),(287.622,150),(286.24,158.9),(285.60,161.074),
                    (285.60,163.304),(281.4,160.52),(278,158.869),(278,156.639),
                    (280.65,156.95),(281.38,156.13)])
road_u=road_u.difference(box(278,150,289,154)).union(essex_link).buffer(0)
lane_u=sh.union_all(roadways['lane'],grid_size=.02).simplify(.04).difference(road_u) if roadways['lane'] else Polygon()
road=sh.union_all([g for g in (road_u,lane_u) if not g.is_empty],grid_size=.02).simplify(.04)
# Keep cycleways strictly off carriageways so blue strips never slash across intersections or zebra crossings
cycle_u=sh.union_all(roadways['cycle'],grid_size=.025).simplify(.05).difference(core).difference(road.buffer(.15)) if roadways['cycle'] else Polygon()
if not road_u.is_empty:carpet(streets,'asphalt',road_u.difference(ramp_cut),.020)

# Kingsway：仅建模地面以上可见的匝道、挡墙、栏杆和洞口。
ys_ramp=np.r_[np.arange(portal_y,merge_y,3.),merge_y]
centre_samples=dtm[:,int(23-x0):int(27-x0)]-1.35
ramp_z=np.array([np.nanmedian(centre_samples[int(y-y0)]) for y in ys_ramp])
ramp_z[0]=ramp_z[1]-.15
ramp_z[-1]=street_grade(24.6,merge_y)
ramp_z=np.minimum(np.maximum.accumulate(ramp_z),ramp_z[-1])

def ramp_floor(x,y):
    k=max(0.,min(1.,(y-(merge_y-6))/6))
    return float(np.interp(y,ys_ramp,ramp_z))*(1-k)+street_grade(x,y)*k+.02

def ramp_strip(mat,x1,x2,ya,yb,level):
    streets.face(mat,[(x,y,level(x,y)) for x,y in ((x1,ya),(x2,ya),(x2,yb),(x1,yb))])

def coping(x,y):
    return street_grade(x,y)+.02+.32*min(1.,(merge_y-y)/6)

for ya,yb in zip(ys_ramp,ys_ramp[1:]):
    ramp_strip('asphalt',ramp_left,ramp_right,ya,yb,ramp_floor)
    for x,sign in ((ramp_left,-1),(ramp_right,1)):
        u=x+sign*.38
        side=[(x,ya,ramp_floor(x,ya)),(x,yb,ramp_floor(x,yb)),(x,yb,coping(x,yb)),(x,ya,coping(x,ya))]
        streets.face('concrete',side if sign<0 else side[::-1])
        low=[(u,ya,street_grade(u,ya)),(u,yb,street_grade(u,yb)),(u,yb,coping(u,yb)),(u,ya,coping(u,ya))]
        streets.face('stone_dark',low if sign>0 else low[::-1])
        ramp_strip('kerb',min(x,u),max(x,u),ya,yb,coping)
        if ya<merge_y-6:
            cx=(x+u)*.5
            streets.block('iron',cx,ya,coping(cx,ya)-.03,.075,.075,.79,0)
            for dz in (.38,.74):
                streets.block('iron',cx,(ya+yb)/2,coping(cx,(ya+yb)/2)+dz,.07,yb-ya+.02,.065,0)
        cx=x-sign*.26
        ramp_strip('ivory',cx-.046,cx+.046,ya,yb,lambda x,y:ramp_floor(x,y)+.014)
low=ramp_floor(24.6,portal_y)
high=street_grade(24.6,portal_y)
streets.block('shopfront_dark',24.6,portal_y-.11,low-.05,6.02,.24,high-low,0)
streets.block('concrete',24.6,portal_y,high-.57,6.78,.62,.91,0,'kerb')
if not lane_u.is_empty:carpet(streets,'lane',lane_u,.028)
if mall_polys:
    mu=sh.union_all(mall_polys,grid_size=.03).intersection(road_u)
    if not mu.is_empty:carpet(streets,'bus_lane',mu,.028)
if not cycle_u.is_empty:
    carpet(streets,'cycle',cycle_u,.042)
    for p in polygons(cycle_u,.5):
        streets.wall('kerb',p,lambda x,y:street_grade(x,y)+.01,lambda x,y:street_grade(x,y)+.042)

# Gardens mask computed before sidewalks so lawn & paving share a clean non-overlapping boundary
park=sh.union_all(parks,grid_size=.04).intersection(land).difference(core).difference(road) if parks else Polygon()

# Raised solid 14 cm sidewalks, rounded granite kerbs, and distinct London plaza paving.
# Morphological closing welds internal slivers between road surrounds and OSM footways before subtracting buildings.
occ_raw=sh.union_all(tree_exclude,grid_size=.04) if tree_exclude else Polygon()
walk_inputs=[road.buffer(6.2,join_style=1,quad_segs=6)] if not road.is_empty else []
walk_inputs.extend(roadways['walk'])
walk_inputs.extend(square_polys)
walk_merged=sh.union_all(walk_inputs,grid_size=.04).buffer(1.2,join_style=1,quad_segs=4).buffer(-1.2,join_style=1,quad_segs=4)
# 旧路缘的两个端点分别在 (278,156.639) 与 (285.6,161.074)。
# 补齐路口两侧的步行带，保留铺地，绕开店铺的实体墙脚。
essex_walk=Polygon([(276.10,149.9),(289.5,149.9),(289,155.8),(293.2,161.9),(299,166.3),
                    (300,168.63),(294.1,166.329),(290.3,164.19),(285.6,161.074),
                    (278,156.639),(276,155.667)])
# Bush House 西立面：将步道延展到墙脚，坡面衔接旧广场，不改变机动车道的宽度。
bush_apron=Polygon([(-138.32,164.16),(-134.80,167.108),(-131.2,171),(-124,169.5),
                    (-120,169.3),(-119,181),(-109,198),(-100,212),(-110,212),(-130,185)])
sidewalk_raw=walk_merged.intersection(land).difference(core).union(essex_walk).union(bush_apron).difference(road).difference(cycle_u).difference(park).difference(occ_raw.buffer(-.15)).simplify(.05)
# Strip tiny leftover interior holes (< 18 m^2) that are not buildings/roads/parks
cleaned_walks=[]
for p in polygons(sidewalk_raw,.35):
    keep_holes=[h for h in p.interiors if Polygon(h).area>=18.0]
    cleaned_walks.append(Polygon(p.exterior,keep_holes))
sidewalk_base=sh.union_all(cleaned_walks,grid_size=.03) if cleaned_walks else Polygon()
kerb_strip=sidewalk_base.intersection(road.buffer(.30,join_style=1,quad_segs=6)) if not road.is_empty else Polygon()
sidewalk_main=sidewalk_base.difference(kerb_strip)
if not kerb_strip.is_empty:
    carpet(walks,'kerb',kerb_strip,.162)
# Crisp vertical 14 cm granite kerb riser wall ONLY along actual carriageway/cycleway edges (no internal dark lines)
kerb_edge_zone=road.buffer(.48,join_style=1,quad_segs=4)
if not cycle_u.is_empty:kerb_edge_zone=sh.union_all([kerb_edge_zone,cycle_u.buffer(.35,join_style=1,quad_segs=3)])
sh.prepare(kerb_edge_zone)
for p in polygons(sidewalk_base,.4):
    for r in [p.exterior,*p.interiors]:
        pts=list(r.coords)
        for a,b in zip(pts,pts[1:]):
            mx,my=.5*(a[0]+b[0]),.5*(a[1]+b[1])
            if sh.contains_xy(kerb_edge_zone,mx,my):
                za,zb=street_grade(*a)-.01,street_grade(*b)-.01
                ta,tb=street_grade(*a)+.162,street_grade(*b)+.162
                walks.face('kerb',[(*a,za),(*b,zb),(*b,tb),(*a,ta)])

# Regional plaza & street paving materials (Covent Garden cobbles, Trafalgar pale stone, South Bank warm flags, London Yorkstone)
cg_walk=sidewalk_main.intersection(cg_box)
ts_walk=sidewalk_main.intersection(ts_box)
sb_walk=sidewalk_main.intersection(sb_box)
rest_walk=sidewalk_main.difference(sh.union_all([cg_box,ts_box,sb_box]))
if not cg_walk.is_empty:carpet(walks,'cobble',cg_walk,.158)
if not ts_walk.is_empty:carpet(walks,'plaza_pale',ts_walk,.158)
if not sb_walk.is_empty:carpet(walks,'plaza_warm',sb_walk,.158)
if not rest_walk.is_empty:
    apron_zone=box(-141,160,-101,216)
    carpet(walks,'york',rest_walk.difference(apron_zone),.158)
    carpet(walks,'york',rest_walk.intersection(apron_zone),.158,2)

# Gardens framed slightly above sidewalks with clean kerb edging
if not park.is_empty:
    carpet(gardens,'lawn',park,.172)
    for p in polygons(park,2.0):
        gardens.wall('kerb',p,lambda x,y:street_grade(x,y)+.05,lambda x,y:street_grade(x,y)+.172)

# Detect major road intersections for zebra crossings, stop lines, refuge islands, and traffic signals
node_buckets=defaultdict(list)
for idx,(part,w,rname,h) in enumerate(major_segs):
    if part.length<12:continue
    for end_i,pt in ((0,part.coords[0]),(1,part.coords[-1])):
        bk=(round(pt[0]/6.0),round(pt[1]/6.0))
        node_buckets[bk].append((idx,end_i,pt,part,w,rname))

road_inset=road_u.buffer(-.35,join_style=1,quad_segs=4) if not road_u.is_empty else Polygon()
road_island_safe=road_u.buffer(-2.0,join_style=1,quad_segs=4) if not road_u.is_empty else Polygon()
core_clear=core.buffer(3.2,join_style=1,quad_segs=4)
sh.prepare(road);sh.prepare(road_u);sh.prepare(road_inset);sh.prepare(road_island_safe);sh.prepare(sidewalk_base);sh.prepare(core_clear)

def emit_marking_poly(mat,poly,z_off):
    clipped=poly.intersection(road_inset)
    for g in polygons(clipped,.02):
        streets.cap(mat,g,lambda x,y:street_grade(x,y)+z_off)

def emit_sloped_island(cx,cy,l,w,ang):
    c,s=cos(ang),sin(ang)
    ring=[(cx+u*c-v*s,cy+u*s+v*c) for u,v in ((-l/2,-w/2),(l/2,-w/2),(l/2,w/2),(-l/2,w/2))]
    top_pts=[(x,y,street_grade(x,y)+.160) for x,y in ring]
    bot_pts=[(x,y,street_grade(x,y)+.012) for x,y in ring]
    streets.face('york',top_pts)
    for i in range(4):
        j=(i+1)%4
        streets.face('kerb',[bot_pts[i],bot_pts[j],top_pts[j],top_pts[i]])

signal_pts=[];bollard_pts=[];crossing_pts=[];junction_pts=[];crossing_count=0;island_count=0
for bk,items in node_buckets.items():
    rnames={it[5] for it in items if it[5]}
    if len(items)<3 and len(rnames)<2:continue
    jx=sum(it[2][0] for it in items)/len(items)
    jy=sum(it[2][1] for it in items)/len(items)
    if sh.contains_xy(core,jx,jy) or not sh.contains_xy(land,jx,jy):continue
    junction_pts.append((jx,jy))
    seen_ang=[]
    for idx,end_i,pt,part,w,rname in items:
        if part.length<15:continue
        d_stop=5.5 if end_i==0 else part.length-5.5
        d_cross=8.0 if end_i==0 else part.length-8.0
        d_next=9.0 if end_i==0 else part.length-9.0
        if d_cross<2.5 or d_cross>part.length-2.5:continue
        p_stop=part.interpolate(d_stop)
        p_c=part.interpolate(d_cross)
        p_n=part.interpolate(d_next)
        ang=atan2(p_n.y-p_c.y,p_n.x-p_c.x)
        if any(abs((ang-oa+pi)%(2*pi)-pi)<.52 for oa in seen_ang):continue
        if sh.contains_xy(core_clear,p_c.x,p_c.y) or not sh.contains_xy(road_inset,p_c.x,p_c.y):continue
        if any(hypot(ux-p_c.x,uy-p_c.y)<9.5 for ux,uy in crossing_pts):continue
        seen_ang.append(ang)
        crossing_pts.append((p_c.x,p_c.y))
        ca,sa=cos(ang),sin(ang)
        nx,ny=-sa,ca
        hw=min(w*.44,5.4)
        # White stop bar clipped cleanly inside carriageway
        sx,sy=p_stop.x,p_stop.y
        stop_poly=Polygon([
            (sx-nx*hw-ca*.18,sy-ny*hw-sa*.18),(sx+nx*hw-ca*.18,sy+ny*hw-sa*.18),
            (sx+nx*hw+ca*.18,sy+ny*hw+sa*.18),(sx-nx*hw+ca*.18,sy-ny*hw+sa*.18)])
        emit_marking_poly('ivory',stop_poly,.042)
        # Zebra / pedestrian crossing stripes clipped cleanly inside carriageway
        has_island=w>=11.0 and sh.contains_xy(road_island_safe,p_c.x,p_c.y)
        n_stripes=max(4,int(hw*2/1.05))
        for k in range(n_stripes):
            u=-hw+(k+.5)*(2*hw/n_stripes)
            if has_island and abs(u)<.90:continue
            cx0,cy0=p_c.x+nx*u,p_c.y+ny*u
            stripe_poly=Polygon([
                (cx0-ca*1.25-nx*.24,cy0-sa*1.25-ny*.24),(cx0+ca*1.25-nx*.24,cy0+sa*1.25-ny*.24),
                (cx0+ca*1.25+nx*.24,cy0+sa*1.25+ny*.24),(cx0-ca*1.25+nx*.24,cy0-sa*1.25+ny*.24)])
            emit_marking_poly('ivory',stripe_poly,.042)
        crossing_count+=1
        # Sloped granite traffic refuge island conforming to local grade
        if has_island:
            emit_sloped_island(p_c.x,p_c.y,3.8,1.20,ang)
            island_count+=1
        # Traffic signal pole & crossing bollards on kerbside
        for side in (-1,1):
            kx,ky=p_stop.x+nx*side*(w/2+.65),p_stop.y+ny*side*(w/2+.65)
            if sh.contains_xy(sidewalk_base,kx,ky) and not sh.contains_xy(core,kx,ky):
                if side==1:signal_pts.append((kx,ky,street_grade(kx,ky)+.158,ang+pi))
                bx,by=p_c.x+nx*side*(w/2+.58),p_c.y+ny*side*(w/2+.58)
                if sh.contains_xy(sidewalk_base,bx,by):bollard_pts.append((bx,by,street_grade(bx,by)+.158))
stats['crossings']=crossing_count;stats['refuge_islands']=island_count

# Clean center dashed white lines (kept clear of junctions, crossings, and kerbs)
road_dash_safe=road_u.buffer(-1.2,join_style=1,quad_segs=3) if not road_u.is_empty else Polygon()
sh.prepare(road_dash_safe)
for part,width,rname,h in all_road_segs:
    if width<=6.4 or part.length<=14:continue
    for d in np.arange(5.0,part.length-5.0,6.0):
        a,b=part.interpolate(d),part.interpolate(min(part.length,d+2.4))
        mx,my=.5*(a.x+b.x),.5*(a.y+b.y)
        if rname=='Kingsway' and 20<mx<29 and portal_y-7<my<merge_y+2:continue
        if not sh.contains_xy(road_dash_safe,mx,my) or sh.contains_xy(core_clear,mx,my):continue
        if any(hypot(ux-mx,uy-my)<8.5 for ux,uy in junction_pts):continue
        if any(hypot(ux-mx,uy-my)<4.8 for ux,uy in crossing_pts):continue
        ang=atan2(b.y-a.y,b.x-a.x);c,s=.07*cos(ang),.07*sin(ang)
        streets.face('ivory',[(x,y,street_grade(x,y)+.040) for x,y in [(a.x+s,a.y-c),(b.x+s,b.y-c),(b.x-s,b.y+c),(a.x-s,a.y+c)]])

# Continuous kerb-hugging London double-yellow lines derived from unioned carriageway boundary (never crossing intersections)
if wide_road_bufs and not road_u.is_empty:
    wide_mask=sh.union_all(wide_road_bufs,grid_size=.04).buffer(.25)
    yl_exclude=[core.buffer(1.4)]
    if crossing_pts:yl_exclude.append(sh.union_all([Point(x,y).buffer(4.6,quad_segs=4) for x,y in crossing_pts]))
    yl_excl_u=sh.union_all(yl_exclude)
    for inset_d in (.36,.54):
        inner_poly=road_u.buffer(-inset_d,join_style=1,quad_segs=6)
        if inner_poly.is_empty:continue
        yl_lines=inner_poly.boundary.intersection(wide_mask).difference(yl_excl_u)
        for sub in paths(yl_lines):
            if sub.length<3.5:continue
            n_sub=max(1,int(ceil(sub.length/3.5)))
            ds=np.linspace(0,sub.length,n_sub+1)
            pts=[sub.interpolate(float(t)) for t in ds]
            for a,b in zip(pts,pts[1:]):
                dx,dy=b.x-a.x,b.y-a.y;seg_l=hypot(dx,dy)
                if seg_l<.25:continue
                c,s=.045*dx/seg_l,.045*dy/seg_l
                streets.face('yellow_line',[(x,y,street_grade(x,y)+.036) for x,y in [(a.x+s,a.y-c),(b.x+s,b.y-c),(b.x-s,b.y+c),(a.x-s,a.y+c)]])
print('Terrain & ways',stats,flush=True)

# Four rails across the river, rising into Charing Cross. The original bridge supplies the lattice and footbridges.
for g in polygons(sh.union_all([p.buffer(2.12,quad_segs=2) for p in rail]).simplify(.12)):
    tracks.wall('iron',g,13.8,16.54); tracks.cap('ballast',g,16.54)
for l in rail:
    for part in paths(l):
        for side in [-.74,.74]:
            for p in polygons(part.offset_curve(side).buffer(.116,cap_style=2)):tracks.cap('steel',p,16.77)
        for d in np.arange(.8,part.length,2):
            a,b=part.interpolate(d),part.interpolate(d+.4)
            tracks.block('sleeper',a.x,a.y,16.55,.26,2.65,.09,atan2(b.y-a.y,b.x-a.x))
        for d in np.arange(12,part.length,24):
            q=part.interpolate(d)
            if land.contains(q):tracks.block('quay',q.x,q.y,1,1.8,2.5,13.2)

# Vertical cladding, window bays, coping and roof plant. Keep openings out of party walls.
buildings=[(i,t,p) for i,t,p in areas if t.get('building') not in ('no',None,'boat','ship') and t.get('location')!='underground' and num(t,'layer')>=0]
parts=[(i,t,p) for i,t,p in areas if t.get('building:part') not in ('no',None) and not t.get('building') and num(t,'layer')>=0]
tree=sh.STRtree([p for i,t,p in parts]); owners=set()
occupied=sh.union_all(tree_exclude,grid_size=.02);sh.prepare(occupied)
keep={60368357,115809012,139810251,680207734,186177881,150702283,2023676,25913652,25913653,5987419,481710040,23096607,372841787,25904245,25904232,1256346289,1424896012,150920358,297331784,123444154,204067695,98485766,98485723,98485763,442026080,1134827967,115809009,139515782,202759278,288075293,1043677759,319342625}
old_core=sh.union_all([box(-103,-16,92,148),box(-155,0,-105,105),box(93,-8,183,149),box(-197,-510,-95,-372)])


def roof(M,g,eave,rise,shape,mat,ang,length,width):
    x,y=g.centroid.coords[0];c,s=cos(ang),sin(ang)
    if shape in ('round','gabled','hipped','pyramidal','dome','mansard') and rise>.28 and g.area>.53*length*width and not g.interiors:
        # Clip roof facets to the actual footprint, including oblique end walls.
        rect=g.minimum_rotated_rectangle;mx,my=rect.centroid.coords[0]
        def pt(u,v):return mx+u*c-v*s,my+u*s+v*c
        if shape in ('dome','pyramidal'):
            if shape=='dome':
                z=eave;r=width*.49
                for k in range(6):
                    t=(k+1)*pi/12;h=eave+rise*sin(t);M.drum(mat,mx,my,z,r,.49*width*cos(t),h-z,20);r=.49*width*cos(t);z=h
            else:
                pts=list(g.exterior.coords)
                for a,b in zip(pts,pts[1:]):M.face(mat,[(*a,eave),(*b,eave),(mx,my,eave+rise)])
            return
        count=12 if shape=='round' else 2
        def zfn(u,v):
            q=min(1,abs((v-my)*c-(u-mx)*s)*2/width)
            return eave+rise*((1-q*q)**.5 if count>2 else 1-q)
        for k in range(count):
            v=(k/count-.5)*width;w=v+width/count;u=length*.51
            strip=Polygon([pt(-u,v),pt(u,v),pt(u,w),pt(-u,w)])
            for h in polygons(g.intersection(strip)):
                M.cap(mat,h,zfn);M.wall('steel' if count>2 else 'slate',h,eave-.01,zfn)
        if length>8:
            M.block('steel',mx,my,eave+rise-.03,length*.92,.22,.16,ang)
        return
    M.cap(mat,g,eave)
    if g.area<38 or width<3:return
    inner=g.buffer(-.31,join_style=2)
    for p in polygons(g.difference(inner)):
        M.wall('trim',p,eave-.02,eave+.36);M.cap('trim',p,eave+.36)
    # Air handling, rooflights and vent stacks are inferred details; do not place them across lightwells.
    if g.area<100:return
    safe=g.buffer(-1.75);sh.prepare(safe)
    for j in range(min(58,ceil(g.area/57))):
        u,v=rng.uniform(-.45,.45)*length,rng.uniform(-.42,.42)*width
        a,b=x+u*c-v*s,y+u*s+v*c
        if not sh.contains_xy(safe,a,b):continue
        if j%3==0:
            M.block('zinc',a,b,eave,2.6,1.6,.55,ang,'roof_pale');M.drum('ballast',a,b,eave+.55,.56,.56,.16,8)
        elif j%3==1:M.block('trim',a,b,eave,2.8,1.35,.44,ang,'skylight')
        else:M.block('concrete',a,b,eave,1.35,.67,1.25,ang,'chalk')


def facade(M,g,base,z,wall,floors):
    M.wall(wall,g,lambda x,y:min(grade(x,y)-.36,base) if base<grade(x,y)+1.1 else base,z)
    if z-base<3.3 or g.area<19:return
    floors=min(19,max(1,floors));dy=(z-base)/floors
    for ring in [g.exterior,*g.interiors]:
        pts=list(ring.coords)
        for (x,y),(ex,ey) in zip(pts,pts[1:]):
            L=hypot(ex-x,ey-y)
            if L<2.5:continue
            c,s=(ex-x)/L,(ey-y)/L
            if sh.contains_xy(occupied,(x+ex)/2+s*.4,(y+ey)/2-c*.4):continue
            count=max(1,round(L/(3.25 if wall!='glass' else 2.25)));pitch=L/count
            def panel(m,u,v,w,h,d):
                a,b=x+u*c+d*s,y+u*s-d*c
                M.face(m,[(a,b,v),(a+w*c,b+w*s,v),(a+w*c,b+w*s,v+h),(a,b,v+h)])
            panel('trim',0,z-.41,L,.27,.085)
            if floors>=4:panel('trim',0,base+dy,L,.21,.08)
            for j in range(count):
                w=pitch*(.55 if wall!='glass' else .88);u=(j+.5)*pitch-w/2
                for k in range(floors):
                    v=base+(k+.21)*dy
                    panel(rng.choice(['pane','pane','pane','azure','smoke']),u,v,w,.58*dy,.055)
                    if k==0 or k==floors-1:panel('trim',u-.08,v-.12,w+.16,.13,.095)


def estimate_top(i,t,p,part=False):
    x,y=p.representative_point().coords[0];base=grade(x,y);A=p.area
    vals=heights(p);tag=num(t,'height');floors=num(t,'building:levels')
    default=4 if A<32 else 8 if A<80 else 17 if A<280 else 23
    measured=float(np.percentile(vals,64)) if vals.size>=8 else 0
    if part and tag or tag and tag<=6:top=base+tag
    elif measured>base+3.2 and measured<base+115 and (not tag or .55*tag<measured-base<1.55*tag):top=measured
    elif tag or floors:top=base+(tag or floors*3.38)
    else:top=base+default
    if i==3603492:top=21.2
    if i==30734422:top=29.6
    return top

def pick_materials(i,t,x,y,shape):
    typ=t.get('building:material','').lower()
    nm=(t.get('name','') or '').lower()
    # Named central London landmarks calibrated to Google Earth 3D reference
    if any(k in nm for k in ('charing cross','embankment place')):
        return 'chalk', ('skylight' if shape=='round' or t.get('roof:material')=='glass' else 'zinc')
    if any(k in nm for k in ('shell mex','adelphi','bush house','aldwych','australia house','india house','waldorf','savoy','national gallery','st martin','royal courts','county hall','canada house','south africa house','freemasons')):
        wall='chalk' if any(k in nm for k in ('shell mex','adelphi','bush house','national gallery','st martin','canada','south africa','savoy')) else 'stone'
        rmat='verdigris' if any(k in nm for k in ('st martin','savoy')) and shape else ('roof_pale' if not shape else 'slate')
        return wall, rmat
    if any(k in nm for k in ('ministry of defence','whitehall','coliseum')):
        return 'chalk', 'verdigris'
    if any(k in nm for k in ('festival hall','national theatre','southbank','shell centre','ibm','queen elizabeth')):
        return 'concrete', ('verdigris' if 'festival hall' in nm else 'roof_pale')
    if any(k in nm for k in ('opera house','transport museum','covent garden')):
        wall='brick' if 'transport museum' in nm else 'chalk'
        rmat='skylight' if 'transport museum' in nm or t.get('roof:material')=='glass' else ('roof_pale' if 'opera house' in nm else 'slate')
        return wall, rmat
    wall={'glass':'glass','stone':'stone','limestone':'chalk','sandstone':'sand','concrete':'concrete','plaster':'chalk'}.get(typ)
    if not wall:
        if typ=='brick':
            wall=rng.choice(['brick','stock','umber'])
        elif y<-280:
            wall=rng.choice(['concrete','concrete','stone','chalk','glass','glass','stock','brick'])
        elif -520<x<-110 and y>170:
            wall=rng.choice(['chalk','stone','stone','sand','brick','brick','stock','umber','concrete'])
        else:
            wall=rng.choice(['chalk','chalk','stone','stone','stone','sand','stock','brick','umber','concrete'])
    if t.get('roof:material')=='glass' or i in (1376788631,1376788632,633470819,633401586):
        rmat='skylight'
    elif shape in ('gabled','hipped','mansard','pyramidal','dome'):
        rmat=rng.choice(['slate','slate','lead','grey','grey','terracotta'])
    else:
        rmat=rng.choice(['roof_pale','roof_pale','gravel','gravel','zinc','grey','lead','felt'])
    return wall, rmat

def build(M,i,t,p,part=False):
    for g in polygons(p.simplify(.13),1.5):
        x,y=g.representative_point().coords[0];base=grade(x,y);A=g.area
        vals=heights(g);tag=num(t,'height');floors=num(t,'building:levels')
        low=max(0,num(t,'min_height',num(t,'building:min_level')*3.2))
        default=4 if A<32 else 8 if A<80 else 17 if A<280 else 23
        measured=float(np.percentile(vals,64)) if vals.size>=8 else 0
        if part and tag or tag and tag<=6:top=base+tag;src='tag'
        elif measured>base+3.2 and measured<base+115 and (not tag or .55*tag<measured-base<1.55*tag):top=measured;src='DSM'
        elif tag or floors:top=base+(tag or floors*3.38);src='tag' if tag else 'levels'
        else:top=base+default;src='estimate'
        if i==3603492:top=21.2
        if i==30734422:top=29.6
        stats[src]+=1
        shape=t.get('roof:shape','')
        ang,L,W=axis(g)
        if not shape and A>48 and A<440 and W<16 and rng.random()<.42:shape='gabled'
        wall,mat=pick_materials(i,t,x,y,shape)
        rise=min(num(t,'roof:height',min(3.25,W*.27) if shape in ('gabled','hipped','dome','pyramidal','round','mansard') else 0),max(0,top-base-low-.24))
        eave=top-rise
        if t.get('building:part',t.get('building'))=='roof':low=max(low,eave-base-.28)
        bottom=min(eave-.16,base+low)
        if not low:bottom=min(bottom,min(grade(*p) for p in g.exterior.coords)-.15)
        facade(M,g,bottom,eave,wall,round(floors or (eave-bottom)/3.55))
        roof(M,g,eave,rise,shape,mat,ang,L,W)
        records.append([i,M.label,round(A,1),round(bottom,2),round(top,2),src])

# Deduplicate overlapping OSM building footprints tallest-first to prevent 3D interpenetration & roof Z-fighting.
candidates=[]
for i,t,p in buildings:
    group=[int(j) for j in tree.query(p,predicate='intersects') if p.contains(parts[j][2].representative_point())]
    owners.update(group)
    if i in keep or old_core.contains(p.representative_point()) or p.area<1.5 or river.contains(p.representative_point()):continue
    if old.intersects(p):
        covered=p.intersection(old).area/p.area
        if covered>.55:continue
        if covered>.01:p=p.difference(old.buffer(.08))
    if i==3603492:p=p.intersection(box(30,-463,120,-360))
    if i in (183993052,148523746,161487163):p=p.buffer(-.45)
    if i==2335557:p=p.difference(box(260,190,368,228))
    if p.is_empty or p.area<2:continue
    candidates.append((estimate_top(i,t,p),p.area,i,t,p,group))
candidates.sort(key=lambda r:(r[0],r[1]),reverse=True)

placed=[] # (minx, miny, maxx, maxy, poly, top)
def clip_against_placed(p,min_z=-999):
    b=p.bounds
    hits=[q for x0,y0,x1,y1,q,qt in placed if x1>=b[0] and x0<=b[2] and y1>=b[1] and y0<=b[3] and qt>min_z]
    for q in hits:
        if p.is_empty:break
        if p.intersects(q) and p.intersection(q).area>.15:
            p=p.difference(q.buffer(.06))
    return p

for top_est,_,i,t,p,group in candidates:
    p=clip_against_placed(p)
    if p.is_empty or p.area<2:continue
    M=Mesh('10 London | '+str(i)+' '+t.get('name',t['building'])[:37])
    if group:
        part_items=[]
        for j in group:
            k,t2,g=parts[j]
            gp=g.intersection(p)
            if gp.is_empty or gp.area<1.5:continue
            part_items.append((estimate_top(k,t2,gp,True),gp.area,j,k,t2,gp))
        part_items.sort(key=lambda r:(r[0],r[1]),reverse=True)
        used_parts=[]
        for _,_,_,k,t2,gp in part_items:
            for prev in used_parts:
                if gp.intersects(prev) and gp.intersection(prev).area>.15:
                    gp=gp.difference(prev.buffer(.04))
            if gp.is_empty or gp.area<1.5:continue
            data={'building:material':t.get('building:material',''),'name':t.get('name',''),**t2}
            build(M,k,data,gp,True)
            used_parts.append(gp)
        if used_parts:
            rem=p.difference(sh.union_all(used_parts).buffer(.04))
            for g in polygons(rem,8):
                if g.area/g.length>.52:build(M,i,t,g)
        else:
            build(M,i,t,p)
    else:build(M,i,t,p)
    if M.f:
        stats['new_buildings']+=1;stats['in_frame']+=int(frame.intersects(p))
        placed.append((*p.bounds,p,top_est))

for j,(i,t,p) in enumerate(parts):
    if j in owners or i in keep or old_core.contains(p.representative_point()) or p.area<4 or river.contains(p.representative_point()):continue
    if old.intersects(p):
        if old.intersection(p).area>.30*p.area:continue
        p=p.difference(old.buffer(.25))
        if p.is_empty or p.area<4:continue
    low_z=grade(*p.representative_point().coords[0])+max(0,num(t,'min_height',num(t,'building:min_level')*3.2))
    p=clip_against_placed(p,min_z=low_z-.3)
    if p.is_empty or p.area<4:continue
    build(Mesh('11 Parts | '+str(i)),i,t,p,True)
    placed.append((*p.bounds,p,estimate_top(i,t,p,True)))
print('Architecture',stats,flush=True)

# Landmark silhouettes and river traffic. Positions of transient craft are illustrative.
landmarks=Mesh('06 Landmarks | Trafalgar and Embankment')
for i,t,p in areas:
    x,y=p.centroid.coords[0];z=grade(x,y)
    if i==150920358:
        for side,h in [(19,.55),(16,.6),(13,1.05),(8,5.7),(9,.9),(6,.95)]:
            landmarks.block('stone',x,y,z,side,side,h,-.15,'chalk');z+=h
        for m,r,rt,h in [('bronze',2.7,2.7,1),('stone',2.22,1.66,34.6),('bronze',1.7,2.88,2.1),('stone',3,3,.7),('stone',1.1,.6,4.7)]:
            landmarks.drum(m,x,y,z,r,rt,h,24);z+=h
    if i==297331784:
        landmarks.block('quay',x,y,z-.5,5,5,1.65,.52)
        landmarks.drum('sand',x,y,z+1.15,1.65,.96,18.2,4,.52)
        landmarks.drum('sand',x,y,z+19.35,.96,.01,2.5,4,.52)
    if i==30734422:
        x,y=-773.9,104.94;z=28.5
        for w,h in [(9,6),(7.7,6.6),(8.4,.8)]:
            landmarks.block('chalk',x,y,z,w,w,h,-.405);z+=h
        for m,r,rt,h in [('stone',4,3.4,5),('chalk',3.8,3.8,.65),('lead',3.35,.18,20),('bronze',.22,.14,2)]:
            landmarks.drum(m,x,y,z,r,rt,h,8);z+=h
        for k in range(6):landmarks.drum('chalk',-780.15+.393*(k-2.5)*3.28,107.2+.92*(k-2.5)*3.28,12.2,.65,.54,14.2)
    if i==1256346289:
        for q in polygons(p):quays.wall('stone',q,1.56,4.9);quays.cap('lead',q,4.9)
    if i==1395618334:
        for sign in [-1,1]:
            for r,m,offset in [(4.1,'bronze',7.25),(3.6,'ballast',7.36)]:
                a,b=-367+sign*offset*.21,-1.5-sign*offset*.978
                landmarks.face(m,[(a+.978*r*cos(k*pi/20),b+.21*r*cos(k*pi/20),54.7+r*sin(k*pi/20)) for k in range(40)])
            landmarks.block('ivory',a+sign*.04,b-sign*.16,54.45,3.15,.16,.32,.212)
            landmarks.block('ivory',a+sign*.04,b-sign*.16,54.55,.24,.16,2.4,.212)

boats=Mesh('04 River | launches and ships')
def vessel(x,y,L,W,a,color,large=False):
    c,s=cos(a),sin(a)
    def point(u,v):return x+L*u*c-W*v*s,y+L*u*s+W*v*c
    hull=Polygon([point(u,v) for u,v in [(-.5,-.36),(-.44,-.5),(.28,-.5),(.42,-.32),(.5,0),(.42,.32),(.28,.5),(-.44,.5),(-.5,.36)]])
    h=2.7 if large else 1.18
    boats.wall(color,hull,-.22,h);boats.cap('deck',hull,h)
    for k in range(2 if large or L>34 else 1):
        size=L*(.68-k*.21);width=W*(.77-.18*k)
        boats.block('chalk',x,y,h,size,width,.52,a);boats.block('azure',x,y,h+.52,size,width,.92,a)
        boats.block('ivory',x,y,h+1.44,size+.42,width+.4,.18,a,'verdigris' if large else 'ivory');h+=1.62
    if L>22:
        boats.drum('iron',*point(.15,0),h,.145,.09,8 if large else 2.5,8)
        boats.drum('red',*point(-.1,0),h,.066*W,.066*W,2.45 if large else .85,10)
    stats['vessels']+=1
for i,t,p in areas:
    if t.get('building') in ('boat','ship'):
        a,L,W=axis(p);vessel(*p.centroid.coords[0],L,W,a,'iron',t['building']=='ship')
for x,y,l,w,a,m in [(-260,-112,50,9,.28,'iron'),(-304,-123,33,7,.28,'red'),(-391,-156,28,6,.63,'iron'),(-14,-69,20,6,0,'red'),(11,-70,22,6,0,'iron'),(-12,-85,21,7,0,'iron'),(21,-87,31,7,0,'red'),(2,-235,47,10,-.05,'iron'),(-45,-240,34,7,-.04,'red'),(76,-232,22,6,-.09,'iron'),(199,-269,47,7,-.28,'iron'),(188,-279,18,6,-.25,'red'),(276,-303,26,5,-.38,'iron')]:vessel(x,y,l,w,a,m)
quays.block('pane',-482,-221,1.56,48,5,2.45,.697,'zinc')
quays.block('pane',-273,-339,1.56,23,5,2.28,.42,'lead')

# Add the viaduct road approach above the low embankment and taper smoothly into Lancaster Place at grade.
for j in range(10,122):
    def roadpt(y,u):
        q=(y-10)/112
        return -165.35-4.4*q+u,y,12.39+0.01*q
    for l,r,mat in [(-12.2,-8.7,'york'),(-8.7,8.7,'asphalt'),(8.7,12.2,'york')]:
        streets.face(mat,[roadpt(j,l),roadpt(j,r),roadpt(j+1,r),roadpt(j+1,l)])
        if mat!='asphalt' and j<110:
            side=l if l<0 else r;a,b=roadpt(j,side),roadpt(j+1,side)
            streets.face('stone',[a,b,(*b[:2],2.6),(*a[:2],2.6)])
    if j%9<4:
        for u in (-4,0,4):streets.face('ivory',[(x,y,z+.02) for x,y,z in [roadpt(j,u),roadpt(j,u+.15),roadpt(j+1,u+.15),roadpt(j+1,u)]])

# Original buildings had large uniform backing planes. Dress only their exposed roof caps.
finish=Mesh('06 Roofscape | Existing civic roofs')
caps=defaultdict(list)
for name,z,points in json.loads((CACHE/'caps256.json').read_text()):
    if name in ('N11 | roof','N11 | copper','R15 Globe | backing','OSM footprints and inferred façades / concrete','OSM footprints and inferred façades / slate','Royal Festival Hall | roof.003','Queen Elizabeth Hall + Purcell Room | roof.004','N11 | pale.007') or name.startswith(('NT14 | Southern','NT14 | Olivier','NT14 | Lyttelton','NT14 | Setback 24','NT14 | Setback 26','SB76 | 06')):
        caps[name,z].append(Polygon(points).buffer(0))
for (name,z),pieces in caps.items():
    if name.startswith('NT14') and z not in (45.6,36.8,16,28,30):continue
    for p in polygons(sh.union_all(pieces,grid_size=.04).buffer(-.48),42):
        if name.startswith('Royal Festival'):
            finish.cap('verdigris',p,z+.045)
            continue
        a,L,W=axis(p)
        roof(finish,p,z+.07,0,'flat',rng.choice(['lead','slate','zinc','grey']),a,L,W)
for i,t,p in areas:
    if i==151768363:
        for g in polygons(p):
            finish.wall('steel',g,31.81,35.8);finish.cap('verdigris',g,35.8)
            a,L,W=axis(g);x,y=g.centroid.coords[0]
            for u in np.arange(-L/2+1,L/2,2.7):finish.block('steel',x+u*cos(a),y+u*sin(a),35.8,.15,W,.15,a)
    if t.get('landuse')=='construction' and p.area>700:
        for g in polygons(p.difference(occupied).intersection(land),500):
            carpet(terrain,'gravel',g,.12)
            terrain.wall('steel',g,street_grade,lambda x,y:street_grade(x,y)+2.25)
    if i==1383277558:
        # The South Bank plot is mapped as works; model an excavation, not the obsolete LiDAR tower.
        site=Mesh('06 South Bank | Upper Ground construction')
        for x,y,w,l in [(139,-460,36,74),(175,-456,25,84),(143,-412,42,17)]:
            site.block('concrete',x,y,3.5,w,l,.72,0,'stone')
            site.block('quay',x,y,4.23,w-4,l-5,.32,0,'umber')
            for u in np.arange(x-w/2+3,x+w/2,6.5):
                for v in np.arange(y-l/2+3,y+l/2,6.5):site.drum('concrete',u,v,4.5,.63,.63,rng.uniform(.6,2.4),8)
        for x,y,a in [(131,-434,.28),(171,-481,-.75)]:
            for dx in [-.73,.73]:
                for dy in [-.73,.73]:site.block('ochre',x+dx,y+dy,3.6,.26,.26,32)
            for z in range(5,36,2):site.block('ochre',x,y,z,1.7,1.7,.21)
            site.block('ochre',x+12*cos(a),y+12*sin(a),35,43,1.16,1.26,a)
            site.block('concrete',x-8*cos(a),y-8*sin(a),33,4,2.25,2.75,a)
            site.block('chalk',x,y,35,2.7,2.7,2.4,a)
        for j in range(11):site.block('red' if j%3==1 else 'azure',119+6.4*j,-503,4.1,6,2.5,2.7,0,'ivory')

# Use mapped stems first, then widely spaced DSM canopy samples in parks. No billboard trees.
sh.prepare(road);sh.prepare(park);sh.prepare(land);sh.prepare(core)
occupied_tree_buf=occupied.buffer(1.6);sh.prepare(occupied_tree_buf)
road_tree_buf=road.buffer(1.45,join_style=1,quad_segs=4) if not road.is_empty else Polygon()
if not cycle_u.is_empty:road_tree_buf=sh.union_all([road_tree_buf,cycle_u.buffer(1.0,join_style=1,quad_segs=3)])
sh.prepare(road_tree_buf)
near=defaultdict(list)

def near_orig_tree(x,y):
    gx,gy=int(x//2),int(y//2)
    for dx in range(-3,4):
        for dy in range(-3,4):
            if (gx+dx,gy+dy) in orig_tree_cells:return True
    return False

def near_blocked_deck(x,y):
    gx,gy=int(x//2),int(y//2)
    for dx in range(-2,3):
        for dy in range(-2,3):
            if (gx+dx,gy+dy) in deck_block_cells:return True
    return False

def clement_deck_z(x,y):
    gx,gy=int(x//2),int(y//2)
    best=None
    for dx in range(-2,3):
        for dy in range(-2,3):
            v=clement_z.get(f'{gx+dx},{gy+dy}')
            if v is not None and (best is None or v>best):best=v
    return best

def plant(x,y,extra=False):
    if not sh.contains_xy(land,x,y) or sh.contains_xy(occupied_tree_buf,x,y) or sh.contains_xy(road_tree_buf,x,y) or sh.contains_xy(core,x,y):return
    if near_orig_tree(x,y) or near_blocked_deck(x,y):return
    key=int(x//10),int(y//10)
    for u in range(key[0]-1,key[0]+2):
        for v in range(key[1]-1,key[1]+2):
            if any(hypot(a-x,b-y)<(7.5 if extra else 2.9) for a,b in near[u,v]):return
    z=grade(x,y)
    cz=clement_deck_z(x,y)
    z_base=max(z-.45, cz-.10) if cz is not None else z-.45
    i,j=round(x-x0),round(y-y0)
    cells=surface[max(0,j-2):j+3,max(0,i-2):i+3]
    cells=cells[np.isfinite(cells)]
    h=float(np.median(cells)-1.35-max(z, cz or z)) if cells.size else 0
    if extra and not 6<h<29:return
    if not 5<h<30:h=rng.uniform(7,15)
    treepoints.append((x,y,z_base,h,rng.uniform(.22,.34)*h,rng.randrange(9),rng.random()*6.28));near[key].append((x,y))
for x,y in stems:plant(x,y)
for p in polygons(park):
    a,b,c,d=p.bounds
    for x in np.arange(a,c,6.3):
        for y in np.arange(b,d,6.3):
            u,v=x+rng.uniform(-2,2),y+rng.uniform(-2,2)
            if sh.contains_xy(p,u,v):plant(float(u),float(v),True)
stats['mapped_and_canopy_trees']=len(treepoints)
# Continuous summer plane canopy along embankment outside existing R255a2 trees/bridges.
for a in np.arange(-850,510,11.7):
    reach=river.intersection(LineString([(a,-1300),(a,35)]))
    if reach.is_empty:continue
    _,south,_,north=reach.bounds
    for y,side in [(north+6.3,1),(south-7.8,-1)]:
        x=float(a+rng.uniform(-1.2,1.2));y+=rng.uniform(-1.3,1.3)
        if not sh.contains_xy(land,x,y) or sh.contains_xy(occupied_tree_buf,x,y) or sh.contains_xy(road_tree_buf,x,y):continue
        if near_orig_tree(x,y) or near_blocked_deck(x,y):continue
        if abs(x+165.5+.09334*(y-11.7))<17 or abs(x+563+.79*(y+243))<25:continue
        if side<0 and -128<x<11 and rng.random()<.4:continue
        if any(hypot(u-x,v-y)<6 for u,v,*_ in treepoints):continue
        h=rng.uniform(12,20);treepoints.append((x,y,3.05,h,h*rng.uniform(.26,.35),rng.randrange(9),rng.random()*6.28))
for j in range(6500):
    x=rng.uniform(-990,470);y=rng.uniform(-570,375)
    if sh.contains_xy(park,x,y) and rng.random()<.63:plant(x,y)
stats['trees']=len(treepoints)

# Add cast-iron tree pits for street trees planted cleanly inside paved sidewalks (outside parks, core & kerb edge)
tree_pit_count=0
for tx,ty,tz,*_ in treepoints:
    if sh.contains_xy(sidewalk_base,tx,ty) and not sh.contains_xy(park,tx,ty) and not sh.contains_xy(core,tx,ty) and not sh.contains_xy(road_tree_buf,tx,ty):
        gz=street_grade(tx,ty)
        walks.block('iron',tx,ty,gz+.155,1.64,1.64,.036,0,'iron')
        walks.block('soil',tx,ty,gz+.164,1.34,1.34,.030,0,'soil')
        tree_pit_count+=1
stats['tree_pits']=tree_pit_count

# Place low-poly instanced street furniture: London street lamps, traffic signals, and bollards
lamp_pts=[];seen_lamp=[];seen_sig=[];seen_bol=[]
def ok_furn(x,y,min_tree=3.8):
    if not sh.contains_xy(sidewalk_base,x,y) or sh.contains_xy(core,x,y) or sh.contains_xy(occupied_tree_buf,x,y):return False
    if near_blocked_deck(x,y) or near_orig_tree(x,y):return False
    if any(hypot(tx-x,ty-y)<min_tree for tx,ty,*_ in treepoints):return False
    return True

for part,w,rname,h in major_segs:
    if part.length<16:continue
    step=26.0 if rname in MAJOR_NAMES else 34.0
    sides=(-1,1) if rname in ('Victoria Embankment','Strand','Aldwych','Whitehall','Northumberland Avenue') else (1,)
    for d in np.arange(10.0,part.length-8.0,step):
        a=part.interpolate(d);b=part.interpolate(min(part.length,d+1.0))
        ang=atan2(b.y-a.y,b.x-a.x);nx,ny=-sin(ang),cos(ang)
        for side in sides:
            lx,ly=a.x+nx*side*(w/2+.58),a.y+ny*side*(w/2+.58)
            if not ok_furn(lx,ly):continue
            if any(hypot(ux-lx,uy-ly)<18.0 for ux,uy in seen_lamp):continue
            seen_lamp.append((lx,ly))
            # Rotate so lamp arm reaches out over carriageway
            arm_ang=ang + (pi/2 if side==-1 else -pi/2)
            lamp_pts.append((round(lx,2),round(ly,2),round(street_grade(lx,ly)+.158,3),round(arm_ang,3)))

clean_signals=[]
for sx,sy,sz,ang in signal_pts:
    if not ok_furn(sx,sy,2.5):continue
    if any(hypot(ux-sx,uy-sy)<12.0 for ux,uy in seen_sig):continue
    seen_sig.append((sx,sy))
    clean_signals.append((round(sx,2),round(sy,2),round(sz,3),round(ang,3)))

clean_bollards=[]
for bx,by,bz in bollard_pts:
    if not ok_furn(bx,by,1.8):continue
    if any(hypot(ux-bx,uy-by)<2.5 for ux,uy in seen_bol):continue
    seen_bol.append((bx,by))
    clean_bollards.append((round(bx,2),round(by,2),round(bz,3)))
# Add bollards along Covent Garden Piazza & Trafalgar Square kerb edges
for plaza_box in (cg_box,ts_box):
    edge=sidewalk_base.intersection(plaza_box).intersection(road.buffer(.85,join_style=2))
    for p in polygons(edge,.5):
        for d in np.arange(2.0,p.exterior.length,4.5):
            if len(clean_bollards)>=260:break
            q=p.exterior.interpolate(d)
            if not ok_furn(q.x,q.y,1.8):continue
            if any(hypot(ux-q.x,uy-q.y)<3.5 for ux,uy in seen_bol):continue
            seen_bol.append((q.x,q.y))
            clean_bollards.append((round(q.x,2),round(q.y,2),round(grade(q.x,q.y)+.158,3)))

furniture={'lamps':lamp_pts,'signals':clean_signals,'bollards':clean_bollards}
stats['lamps']=len(lamp_pts);stats['signals']=len(clean_signals);stats['bollards']=len(clean_bollards)

# Store data only (no executable serialization). Round to millimetres for Blender.
import zipfile
with zipfile.ZipFile(CACHE/'district256.zip','w',zipfile.ZIP_DEFLATED,compresslevel=1) as out:
    for i,m in enumerate(meshes.values()):
        if not m.f:continue
        vertices=np.asarray(m.v,dtype=float).round(3)
        if not np.all(np.isfinite(vertices)):raise ValueError(m.label)
        out.writestr(f'mesh/{i}.json',json.dumps([m.label,vertices.tolist(),m.f,m.material,m.palette],separators=(',',':')))
        stats['faces']+=len(m.f)
    out.writestr('trees.json',json.dumps(treepoints));out.writestr('furniture.json',json.dumps(furniture));out.writestr('stats.json',json.dumps(stats))
(CACHE/'district256_audit.json').write_text(json.dumps({'stats':stats,'columns':['osm_id','object','area','bottom','top','height_source'],'shells':records},ensure_ascii=False),encoding='utf8')
print(stats)
