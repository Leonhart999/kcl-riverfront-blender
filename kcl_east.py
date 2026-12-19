"""East of King's: OSM footprints with inferred architectural detail and terrain levels.
© OpenStreetMap contributors, ODbL 1.0. See refs/site_grid.json and refs/survey.md.
"""
import json, math, random
from pathlib import Path
RANDOM=random.Random(18171975)
def site():
    return json.loads((Path(__file__).resolve().parent/'refs'/'site_grid.json').read_text(encoding='utf-8-sig'))
def floor(y):
    # Preliminary approximate grade, replace using a documented elevation source.
    if y<=-14:return 3.39
    if y<=0:return 3.39+(y+14)*.063
    if y<=63:return 4.272+y*.081
    if y<=111:return 9.375+(y-63)*.044
    return 11.487+min(39,y-111)*.055
def frame(B,kind,x,y,z,w,ang):
    u,v=math.cos(ang),math.sin(ang)
    nx,ny=v,-u
    def put(k,dx,dy,dz,ww,dd,hh):
        B.box(k,x+dx*u+dy*nx,y+dx*v+dy*ny,z+dz,ww,dd,hh,ang)
    glass='glass_lit' if RANDOM.random()<.08 else 'glass'
    if kind=='modern':
        put('metal',0,.070,0,w+.1,.13,1.67)
        put(glass,0,.142,0,w-.03,.067,1.45)
        put('concrete',0,.161,-.73,w+.24,.40,.16)
        put('iron',0,.183,0,.058,.068,1.44)
    else:
        framekey='portland' if kind in ('stucco','terracotta','church') else 'brick'
        for s in (-1,1):
            put(framekey,s*w*.5,.094,0,.13,.19,1.70)
        put(framekey,0,.104,.83,w+.17,.22,.16)
        put('trim',0,.132,-.84,w+.22,.29,.13)
        put(glass,0,.056,0,w-.11,.069,1.57)
        put('white' if kind=='stucco' else 'metal',0,.11,0,.052,.072,1.62)
        put('white' if kind=='stucco' else 'metal',0,.12,.13,w-.08,.055,.055)
def edges(poly):
    for a,b in zip(poly,poly[1:]+poly[:1]):
        dx,dy=b[0]-a[0],b[1]-a[1]
        d=math.hypot(dx,dy)
        if d>.28:yield a,b,dx,dy,d
def mass(B,e):
    if e['role'] in ('envelope','reference only','base'):return
    name=e['name']
    if any(v in name for v in ('National Theatre','76 Southbank','BFI','Hayward')):return
    f=[list(p[:2]) for p in e['footprint']]
    if len(f)>3 and f[0]==f[-1]:f.pop()
    if len(f)<3:return
    a=.5*sum(x1*y2-x2*y1 for (x1,y1),(x2,y2) in zip(f,f[1:]+f[:1]))
    if a<0:f.reverse()
    lo=min(floor(y) for x,y in f)-.20
    hi=lo+e.get('height_m',17)
    if any(v in name for v in ('Macadam','Strand Building','180 Strand','Arundel','Temple Station','roof terrace')):
        kind='modern'; wall='concrete'; band='concrete'
    elif 'Aldwych' in name:
        kind='terracotta';wall='redbrick';band='trim'
    elif any(v in name for v in ('Norfolk','Old Watch','East Wing','Strand Lane')):
        kind='stock';wall='stock';band='granite'
    elif 'Mary le Strand' in name:
        kind='church';wall='portland';band='trim'
    else:
        kind='stucco';wall='stone';band='trim'
    N=len(f)
    B.poly(wall,[(x,y,z) for z in (lo,hi) for x,y in f],
           [(i,(i+1)%N,(i+1)%N+N,i+N) for i in range(N)])
    B.poly('slate' if kind in ('stock','terracotta','stucco') else 'concrete',[(x,y,hi+.012) for x,y in f],[tuple(range(N))])
    h=hi-lo
    records=list(edges(f))
    for a,b,dx,dy,d in records:
        ang=math.atan2(dy,dx)
        nx,ny=dy/d,-dx/d
        x,y=(a[0]+b[0])/2,(a[1]+b[1])/2
        B.box(band,x,y,hi-.20,d+.04,.34,.39,ang)
        if kind=='church': continue
        if h>7:
            levels=max(2,min(8,round(h/3.24)))
            room=(h-1.05)/levels
            for i in range(levels):
                z=lo+.65+(i+.48)*room
                if z<floor(y)+.76:continue
                if kind=='modern':
                    B.box('stone',x+nx*.10,y+ny*.10,z+.78,d,.31,.42,ang)
                for j in range(max(1,int(d//(2.55 if kind=='modern' else 3.1)))):
                    count=max(1,int(d//(2.55 if kind=='modern' else 3.1)))
                    if d<2.2:break
                    t=(j+.5)/count
                    xx,yy=a[0]+dx*t,a[1]+dy*t
                    if z<floor(yy)+.85:continue
                    frame(B,kind,xx,yy,z,min(d/count*.54,1.75 if kind=='modern' else 1.08),ang)
            if d>4 and kind!='modern':
                for t in (.07,.925):
                    xx,yy=a[0]+dx*t+nx*.15,a[1]+dy*t+ny*.15
                    zz=floor(yy)
                    if hi>zz+3:
                        B.rod('iron',(xx,yy,zz+.13),(xx,yy,hi-.201),.049,8)
                        for j in range(3):
                            jz=zz+1.42+j*(hi-zz-2.2)/3
                            B.rod('iron',(xx-nx*.08,yy-ny*.08,jz),(xx+nx*.051,yy+ny*.051,jz),.022,7)
    cx=sum(x for x,y in f)/N; cy=sum(y for x,y in f)/N
    if kind=='church':
        # North Strand church silhouette: body cornice and separately modelled spire.
        x=cx-8.5
        B.box('portland',x,cy,hi+3.7,5.8,5.8,7.3)
        for z,d in ((hi+3.2,6.31),(hi+6.7,5.95),(hi+7.9,5.0)):
            B.box('trim',x,cy,z,d,d,.35)
        B.rod('portland',(x,cy,hi+7.7),(x,cy,hi+15.7),2.45,8,.47)
        B.rod('trim',(x,cy,hi+15.7),(x,cy,hi+17.8),.33,8,.05)
    if 'Aldwych' in name:
        for y in range(round(cy)-6,round(cy)+7,2):
            z=floor(y)+1.55; x=max(x for x,y in f)-.24
            B.box('redbrick',x,y,z,.31,1.48,2.73)
            B.box('iron',x+.166,y,z-.12,.11,1.08,2.27)
    if 'Shelter' in name:
        B.box('iron',cx,cy,hi+.27,3.5,2.7,.53)
def road(B,line,width,key='asphalt',zoff=.065):
    if len(line)<2:return
    v=[]
    for i,(x,y) in enumerate(line):
        a=line[max(0,i-1)];b=line[min(len(line)-1,i+1)]
        dx,dy=b[0]-a[0],b[1]-a[1]; d=math.hypot(dx,dy) or 1
        off=(dy/d*width/2,-dx/d*width/2)
        v.extend((x+k*off[0],y+k*off[1],floor(y+k*off[1])+zoff) for k in (-1,1))
    faces=[(2*i+1,2*i+3,2*i+2,2*i) for i in range(len(line)-1)]
    B.poly(key,v,faces)
def build(B):
    g=site(); lines=g['lines']
    # Continuous east-side land shape under surveyed ribbons.
    v=[(x,y,floor(y)) for y in range(-24,182,3) for x in (55,206)]
    B.poly('paving',v,[(2*i,2*i+1,2*i+3,2*i+2) for i in range(len(v)//2-1)])
    for n,w in (('surrey_street',6.3),('strand_lane',3.1),('temple_place',7.2)):
        l=lines[n]
        if n=='temple_place':l=[p for p in l if p[0]>51]
        road(B,l,w+3.0,'granite',.035)
        road(B,l,w)
    for e in g['buildings']:mass(B,e)
    for e in g['parts']:
        if any(s in e['name'] for s in ('Arundel','180 Strand')):mass(B,e)
    # A deep service bridge above Strand Lane, matching Street View silhouette.
    z=floor(40)
    B.box('concrete',60.97,40,z+5.29,7.10,6.8,.95)
    B.box('iron',60.97,39.95,z+4.91,7.11,6.90,.21)
    for x in (57.9,64.0):
        B.rod('iron',(x,39,z+.1),(x,39,z+5.70),.08,8)
    # Repeated storm drains along the service canyon.
    for y in (12,19,31,40,56,66,72,89):
        x=60.0-.005*y
        for i in range(5):
            B.box('iron',x+i*.041,y,floor(y)+.069,.027,.34,.012)
