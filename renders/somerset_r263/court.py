# Fountain Court on the corrected plan. Paving around the kept R142 field, the four moats with their bridges and
# stairs, and the court furniture re-laid on the axis X0. The 55 fountain heads and their fillets stay where they are.
agroup('05 Fountain Court / Paving')
ZP=12.2505
def pave(m,x0,x1,y0,y1,z=ZP,h=.23):
 assert x1>x0 and y1>y0,(x0,x1,y0,y1)
 slab(m,x0,x1,y0,y1,z,h)
def prism(m,poly,z0,z1):
 top=[pt(x,y,z1) for x,y in poly];bot=[pt(x,y,z0) for x,y in poly]
 topface(m,top)
 for i in range(len(poly)):face(m,[bot[i-1],bot[i],top[i],top[i-1]])
# C1 east strip, C2 south band around the portico bulge, C3 north band, N1-N4 up to the terrace wall.
for r in [(-33.89,CE,30.6,88.95),(CW,X0-XB,YC,30.6),(X0-XB,X0+XB,YB,30.6),(X0+XB,CE,YC,30.6),(CW,CE,88.95,92.0),
 (-84.8,CW,YNW,YT),(CW,X0-6.45,92.0,YT),(X0+6.45,CE,92.0,YT),(CE,-18.75,YNE,YT)]:pave(court,*r)
# Ground under the facades, where the R262 cuts left nothing (seen through doors and from the moats).
for y0,y1,x in WRUNS:pave(flags,-84.8,x,y0,y1)
pave(flags,EWALL,-18.55,YS,YNE)
# Paving up to the outer edge of the semicircle collar, strip by strip from the collar mesh.
sv=np.vstack([wv(named(p))[0] for p in ['R262 | R138 | Actual solid','R262 | R138 | Continuous curved']])
sv=sv[sv[:,2]>12.15]
def arc_y(x):
 if abs(x-X0)>6.2:return 99.71
 sel=sv[np.abs(sv[:,0]-x)<.1]
 return float(sel[:,1].min())+.1 if len(sel) else 99.71
xs=np.linspace(X0-6.45,X0+6.45,44);arc=[]
for x0,x1 in zip(xs,xs[1:]):
 y0,y1=arc_y(x0),arc_y(x1);arc.append((round(float(x0),2),round(y0,2)))
 prism(court,[(x0,92.0),(x1,92.0),(x1,y1),(x0,y0)],12.02,ZP)
note('build','Semicircle paving edge',apex=min(a[1] for a in arc),profile=arc[::6])
rect(court,-43.013,-33.887,38.99,52.01,12.2515)
# Ring band and drainage centred on X0 (R262 centred it on -53.97), fountain fillets and fittings unchanged.
for w,d,r,m,th in [(36.65,51.8,5.42,grout,.185),(37.12,52.27,5.66,cop,.51),(38.20,53.35,6.20,channel,.099),(38.5,53.65,6.35,ash,.254)]:
 fillet(m,X0,60.25,w,d,r,12.272,th)
for w,d,m,t in [(17.22,37.84,grout,.128),(17.64,38.26,cop,.185),(18.11,38.73,channel,.11)]:
 fillet(m,-51.09,60.22,w,d,3.34+(w-17.22)*.5,12.269,t)
for x in [-57.09,-54.09,-51.09,-48.09,-45.09]:
 for y in [45.22+3*i for i in range(11)]:
    fillet(rail,x,y,.363,.363,.179,12.263,.044)
    fillet(patina,x,y,.46,.46,.23,12.261,.068)
    stats['dry flush fittings']+=1
def mirror(x):return 2*X0-x
for x in [-76.01,mirror(-76.01)]:
 for sh in [-.68,.68]:line(grout,pt(x+sh,31,0),pt(x+sh,89.2,0),12.259,.047,.009)
for i in [-1,1]:
 for y in (31.67,87.11):
    for j in (-1,1):block(ash,X0+i*11,y+.27*j,12.259,17.71,.045,.012)
for x in [-75.93,mirror(-75.93)]:
 for y in [37,47,70.9,80.9]:
    block(patina,x,y,12.279,.48,.74,.049)
    for dy in np.linspace(-.29,.29,8):block(channel,x,y+dy,12.312,.356,.035,.025)
note('build','Court paving',court=(CW,CE,YC,92.0),ring_centre=(X0,60.25),fountain_centre=(-51.09,60.22),jets_vs_axis=round(-51.09-X0,3))
flush()

agroup('05 Fountain Court / Statue and seating')
pl=pt(-52.22+DXS,93.2,13.71)
block(ash,pl.x,pl.y,13.81,2.10,1.43,.33)
block(chalk,pl.x,pl.y,14.05,2.26,1.56,.18)
block(cop,pl.x,pl.y,14.42,1.83,1.26,.66)
block(ash,pl.x,pl.y,14.83,2.08,1.53,.17)
q=up(pl,14.92)
polyrod(copper2,q,q+Z*.27,.788,12,.705)
polyrod(copper2,q+Z*.21,q+Z*1.85,.58,12,.403)
polyrod(copper2,q+Z*1.83,q+Z*2.18,.43,10,.228)
polyrod(copper2,q+Z*2.15,q+Z*2.5,.216,12,.205)
polyrod(copper2,q+Z*2.50,q+Z*2.64,.225,12,.076)
for i in [-1,1]:
 polyrod(copper2,q+X*.29*i+Z*1.91,q+pt(.646*i,-.26,1.36),.193,8,.156)
 polyrod(copper2,q+pt(.646*i,-.26,1.36),q+pt(.48*i,-.49,1.41+.21*i),.159,8,.118)
for x in [-76.22,mirror(-76.22)]:
 for y in [37.23,51.81,71.42,82.32]:bench(pt(x,y,12.264),Y,2.81)
slab(shadow,-58.22+DXS,-46.41+DXS,93.18,99.72,4.73,.2)
flush()

agroup('05 Fountain Court / Moats')
def xrun(y):
 for y0,y1,x in WRUNS:
    if y0-1e-6<=y<=y1+1e-6:return x
 raise ValueError(y)
XW0=WRUNS[0][2]
for y0,y1,x in WRUNS:floor(x,CW,max(y0,YC),y1)
for r in [(XW0,-61.21,YS,YC),(-61.21,X0-XB,YP,YC),(X0-XB,X0+XB,YP,YB),(X0+XB,-40.79,YP,YC),(-40.79,EWALL,YS,YC),
 (CE,EWALL,YC,EPROJ[0]),(CE,EPROJ[2],EPROJ[0],EPROJ[1]),(CE,EWALL,EPROJ[1],YNE)]:floor(*r)
W_BR=[(26.3,2.4),(42.05,2.1),(59.85,2.5),(76.7,2.4)]
E_BR=[(26.95,2.1),(43.55,1.9),(60.75,3.1),(77.85,2.1)]
S_BR=[(-71.85,2.3),(X0,2.8),(-31.2,2.2)]
E2=(.26,.26)
# Court sides. n points into the moat. Corners overlap by 0.26 so coping wraps both convex and re-entrant corners.
area_wall((CW,YC),(CW,YNW),(-1,0),'court',bridges=[(y-YC,w) for y,w in W_BR],stairs=[(2.8,1),(50.2,-1)],e=E2,k=1)
area_wall((CW,YC),(X0-XB,YC),(0,-1),'court',bridges=[(S_BR[0][0]-CW,S_BR[0][1])],stairs=[(16.9,-1)],e=E2,k=2)
area_wall((X0-XB,YC),(X0-XB,YB),(1,0),'court',e=E2,k=3)
area_wall((X0-XB,YB),(X0+XB,YB),(0,-1),'court',bridges=[(XB,S_BR[1][1])],e=E2,k=4)
area_wall((X0+XB,YB),(X0+XB,YC),(-1,0),'court',e=E2,k=5)
area_wall((X0+XB,YC),(CE,YC),(0,-1),'court',bridges=[(S_BR[2][0]-X0-XB,S_BR[2][1])],stairs=[(.3,1)],e=E2,k=6)
area_wall((CE,YC),(CE,YNE),(1,0),'court',bridges=[(y-YC,w) for y,w in E_BR],stairs=[(3.3,1),(51.5,-1)],e=E2,k=7)
area_wall((WRUNS[-1][2],YNW),(CW,YNW),(0,-1),'court',e=(0,.26),k=8)
area_wall((CE,YNE),(EWALL,YNE),(0,-1),'court',e=(.26,0),k=9)
# Building sides: basement faces of the ranges, following the stepped west footing and the east projection.
for i,(y0,y1,x) in enumerate(WRUNS):
 area_wall((x,y0),(x,y1),(1,0),'building',k=i)
 if i+1<len(WRUNS):
    xn=WRUNS[i+1][2]
    area_wall((x,y1),(xn,y1),(0,1) if xn<x else (0,-1),'building',k=i)
area_wall((XW0,YS),(-61.21,YS),(0,1),'building')
area_wall((-61.21,YS),(-61.21,YP),(-1,0),'building')
area_wall((-61.21,YP),(-40.79,YP),(0,1),'building')
area_wall((-40.79,YP),(-40.79,YS),(1,0),'building')
area_wall((-40.79,YS),(EWALL,YS),(0,1),'building')
area_wall((EWALL,YS),(EWALL,EPROJ[0]),(-1,0),'building')
area_wall((EWALL,EPROJ[0]),(EPROJ[2],EPROJ[0]),(0,-1),'building')
area_wall((EPROJ[2],EPROJ[0]),(EPROJ[2],EPROJ[1]),(-1,0),'building')
area_wall((EPROJ[2],EPROJ[1]),(EWALL,EPROJ[1]),(0,1),'building')
area_wall((EWALL,EPROJ[1]),(EWALL,YNE),(-1,0),'building')
for y,w in W_BR:bridge((CW,y),(xrun(y),y),w)
for y,w in E_BR:bridge((CE,y),(EPROJ[2] if EPROJ[0]<y<EPROJ[1] else EWALL,y),w)
bridge((S_BR[0][0],YC),(S_BR[0][0],YS),S_BR[0][1])
bridge((X0,YB),(X0,YP),S_BR[1][1])
bridge((S_BR[2][0],YC),(S_BR[2][0],YS),S_BR[2][1])
note('build','Moats',floors=len(floors),bridges=[(round(p[0],2),round(p[1],2),round(q[0],2),round(q[1],2),w) for p,q,w in bridges],
 widths=dict(west=[round(CW-x,2) for _,_,x in WRUNS],south=round(YC-YS,2),bulge=round(YB-YP,2),east=round(EWALL-CE,2),east_proj=round(EPROJ[2]-CE,2)))
flush()
# Open the ground layers inside every moat floor and the shifted semicircle.
ground=[(named('01 Ground | EA terrain'),8.27,23.),(named('R222 | retained legacy granite marks'),8.27,12.6),
 (named('R106 | Existing concrete'),8.27,12.6),(named('R223 | Yorkstone backing'),8.27,12.6)]
for o,z0,z1 in ground:
 cutn(o,[(x0,x1,y0,y1,z0,z1) for x0,x1,y0,y1 in floors],'moat floors on the corrected plan')
cutn(ground[0][0],[(-58.15+DXS,-46.49+DXS,93.39,99.54,1,23)],'semicircle moved onto X0')
