"""Original geometry with OSM-derived alignments; see refs for attribution."""
import math, random, json
from pathlib import Path
try: import kcl_bridge_route as river
except ImportError: river=None
A=(-200,-33.2),(-145,-29.2),(-68,-26.6),(-6,-29.8),(16.3,-31.7),(61,-38.3),(148,-53.4),(215,-69)
T=(-171,-12.8),(-140,-14.2),(39.5,-13.3),(59.5,2.5)
Q=random.Random(1865)
try:
    DATA=json.loads((Path(__file__).parent/'refs'/'site_grid.json').read_text(encoding='utf-8-sig'))
except (OSError,ValueError):
    DATA={}
def observed(name,fallback):
    d={}
    for x,y in DATA.get('lines',{}).get(name,fallback):
        d.setdefault(round(x,2),[]).append(y)
    if len(d)<2: return tuple(fallback)
    return sorted((x,sum(ys)/len(ys)) for x,ys in d.items())
ROAD=observed('victoria_embankment',A)
NORTH=observed('north_bank',[(x,y-16.4) for x,y in A])
SOUTH=observed('south_bank',[(-300,-374),(0,-348),(300,-359)])
def linear(points,x):
    for (x0,y0),(x1,y1) in zip(points,points[1:]):
        if x<x1:return y0+(y1-y0)*(x-x0)/(x1-x0)
    (x0,y0),(x1,y1)=points[-2:]
    return y0+(y1-y0)*(x-x0)/(x1-x0)
def road(x):return linear(ROAD,x)
def edge(x):return min(road(x)-12.2,linear(NORTH,x))
def south_edge(x):return linear(SOUTH,x)
def terrace_edge(x):return linear(T,x)
def terrace(B):
    for j in range(-169,56,2):
        if river and j < -151: continue
        y=terrace_edge(j); y2=terrace_edge(j+2)
        angle=math.atan2(y2-y,2)
        length=math.hypot(2,y2-y)
        cy=(y+y2)/2
        B.box('paving',j+1,cy*.5,12.17,2.006,-cy,.36)
        B.box('stone',j+1,cy,7.70,length+.03,.47,8.98,angle)
        B.box('portland',j+1,cy,12.31,length+.03,.71,.27,angle)
        for course in range(11):
            z=5.52+.60*course
            for h in (.5,1.5):
                bx=j+h; by=terrace_edge(bx)-.25
                B.box(Q.choice(('stone','portland','granite')),bx,by,z,.981,.18,.57,angle)
        B.rod('iron',(j,y,12.38),(j,y,13.48),.036,8)
        B.rod('iron',(j,y,13.46),(j+2,y2,13.46),.026,8)
        B.rod('iron',(j,y,12.54),(j+2,y2,12.54),.019,8)
        for n in range(1,12):
            x=j+n/6; v=terrace_edge(x)
            B.rod('iron',(x,v,12.52),(x,v,13.46),.012,6)
    # Extend the modern broad viewing deck between archive façade and actual edge.
    for x in range(-168,54):
        y=terrace_edge(x)+1.05
        if y<-.5:
            B.box('granite',x+.50,y,12.353,.982,.053,.012)
    # Macadam side return context keeps the terrain seam closed.
    B.box('concrete',55,13,7.81,8,30,9.02)
def quad(B):
    for cy in (33,47,84,100):
        x=16
        B.box('iron',x,cy,12.46,2.3,2.1,.19)
        B.poly('glass',[(x-1.1,cy-.95,12.51),(x+1.1,cy-.95,13.01),(x+1.1,cy+.95,13.01),(x-1.1,cy+.95,12.51)],[(0,1,2,3)])
        for j in range(5):
            y=cy-.94+j*.47
            B.rod('iron',(x-1.1,y,12.52),(x+1.1,y,13.02),.019,6)
        for y in (cy-1.08,cy+1.08):
            B.rod('iron',(x-1.13,y,12.49),(x-1.13,y,13.09),.022)
            B.rod('iron',(x+1.12,y,12.5),(x+1.12,y,13.55),.022)
            B.rod('iron',(x-1.13,y,13.09),(x+1.12,y,13.55),.016)
    for rr,kk,zz in ((2.03,'iron',12.367),(1.92,'glass',12.378)):
        B.rod(kk,(10.0,63,12.346),(10.0,63,zz),rr,64)
    for a in range(0,360,45):
        t=math.radians(a)
        B.rod('iron',(10,63,12.389),(10+1.92*math.cos(t),63+1.92*math.sin(t),12.389),.013,6)
    for y in (24,29,34,39,44,49):
        for x in (-4.6,-1.6):
            B.rod('iron',(x,y,12.35),(x,y,13.09),.025)
            B.rod('metal',(x,y,13.09),(x,y,13.13),.53,16)
            for j in range(4):
                a=j*math.pi/2; cx=x+math.cos(a)*.77; cy=y+math.sin(a)*.77
                B.rod('iron',(cx,cy,12.35),(cx,cy,12.78),.016,6)
                B.rod('metal',(cx,cy,12.77),(cx,cy,12.83),.21,10)
            if y in (29,44):
                B.rod('iron',(x,y,13.13),(x,y,15.06),.023,8)
                B.rod('slate',(x,y,14.69),(x,y,15.15),1.28,8,.035)
    # Small discontinuous pooled water at low points, above base by a few mm only.
    for x,y,a,b,phase in ((12.6,72,1.17,.42,.3),(-3.7,67,.69,.29,.8),
                         (15.2,83,1.43,.52,1.7),(11.3,41,1.25,.54,.2),
                         (-2.7,76,.40,.23,.9),(17.2,57,.77,.29,2.1)):
        v=[]
        for i in range(22):
            t=i*math.tau/22
            rr=1+.18*math.sin(3*t+phase)+.13*math.sin(7*t-phase)
            v.append((x+math.cos(t)*a*rr,y+math.sin(t)*b*rr,12.354))
        B.poly('puddle',v,[tuple(range(22))])
    for y in range(21,112,2):
        for x in (-6.1,-.8,13.15,20.2):
            B.box('white',x,y+.43,12.351,.055,1.89,.006)
def bridge(B):
    # Adapted centerline from OSM; deck curve, stonework and pier internals approximate.
    cx=lambda y:-165.5-.09334*(y-11.7)
    for n in range(190):
        y=-422+n*2.28; x=cx(y)
        z=11.6+2.9*math.sin(math.pi*(y+422)/440)
        B.box('concrete',x,y,z-.03,24.8,2.31,1.12,.093) # keep underside; uncoplanar surface takes precedence
        for dx in (-12.21,12.21):
            if river and dx > 0 and -11.2 < y < -3.7: continue
            B.box('stone',x+dx,y,z+.87,.38,2.32,1.08,.093)
    for y in (-320,-243.7,-167,-90):
        x=cx(y)
        B.box('concrete',x,y,5.15,31,5.68,10.8,.093)
        for a in (-15.45,15.45):
            B.rod('granite',(x+a,y,-.30),(x+a,y,4.4),2.68,12,2.58)
    # RNLI floating complex, identifiable silhouette only, no inferred signage.
    B.box('concrete',-112.5,-71.6,1.13,51,12,.75)
    B.box('glass',-111,-71.6,3.98,33,9.6,4)
    B.box('slate',-111,-71.6,6.10,34.5,10.5,.45)
    for x in range(-127,-93,3):
        for y in (-76.4,-66.79):
            B.box('iron',x,y,3.99,.095,.15,4.05)
    # Temple Pier and gangway proxy.
    B.box('concrete',74,-81,.75,30,6,1)
    B.rod('iron',(83,-60,3.3),(72,-81,1.35),.22,8)

    if river: river.add_link(B)

def dolphin_lamp(B,x,y,z):
    """Interpretation of the grade-II 1870 Timothy Butler parapet standards."""
    B.box('granite',x,y,z+.11,.80,.75,.22)
    B.rod('iron',(x,y,z+.20),(x,y,z+.45),.29,12,.20)
    B.rod('iron',(x,y,z+.45),(x,y,z+3.12),.104,12,.058)
    for j in range(8):
        a=j*math.tau/8
        B.rod('iron',(x+.105*math.cos(a),y+.105*math.sin(a),z+.58),
                      (x+.072*math.cos(a),y+.072*math.sin(a),z+2.18),.021,6,.012)
    for twist in (0,math.pi):
        points=[]
        for i in range(18):
            t=i/17
            a=twist+t*math.pi*1.7
            r=.13+.32*math.sin(t*math.pi)**1.13
            points.append((x+r*math.cos(a),y+r*math.sin(a),z+.39+1.62*t))
        for i in range(17):
            r=.066+.059*math.sin(i/17*math.pi)
            B.rod('iron',points[i],points[i+1],r,7,r*.96)
        px,py,pz=points[1]
        B.geo('iron',(px,py,pz),.145,(1.42,.86,.77))
        a=twist+.47
        B.geo('bronze',(px+.09*math.cos(a),py+.09*math.sin(a),pz+.032),.023)
        px,py,pz=points[-1]
        for a in (twist-.75,twist+.75):
            B.rod('iron',(px,py,pz-.06),(px+.24*math.cos(a),py+.24*math.sin(a),pz+.17),.070,7,.018)
    B.rod('iron',(x,y,z+3.05),(x,y,z+3.38),.122,12,.215)
    B.geo('lamp',(x,y,z+3.61),.274,(1,1,1.14))
    for j in range(4):
        a=j*math.tau/4
        B.rod('iron',(x+.155*math.cos(a),y+.155*math.sin(a),z+3.39),(x+.241*math.cos(a),y+.241*math.sin(a),z+3.62),.013,6)
        B.rod('iron',(x+.241*math.cos(a),y+.241*math.sin(a),z+3.62),(x+.13*math.cos(a),y+.13*math.sin(a),z+3.83),.013,6)
    B.rod('iron',(x,y,z+3.83),(x,y,z+3.98),.142,12,.038)
def mooring(B,x,y,z):
    B.geo('bronze',(x,y,z),.24,(.93,.43,1.15))
    for dx in (-.18,.18):
        B.geo('bronze',(x+dx,y+.012,z+.07),.095,(.76,.5,1.08))
    for i in range(14):
        a=i*math.tau/14;b=(i+1)*math.tau/14
        B.rod('iron',(x+.171*math.cos(a),y-.11,z-.17+.171*math.sin(a)),
                     (x+.171*math.cos(b),y-.11,z-.17+.171*math.sin(b)),.031,6)
