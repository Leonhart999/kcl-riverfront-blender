# North side: the raised terrace with its steps, the two projecting pavilions and the set-back centre with the three arches,
# the recess wells between them, and the passages to the mews (west) and to King's College (east).
agroup('05 Fountain Court / Terrace')
H=ZT-12.15
for x0,x1,y0,y1 in [(-83.8,X0-11.15,96.2,99.29),(-83.32,X0-11.15,99.29,YN),(X0-11.15,X0-6.2,99.0,YN),(X0+6.2,X0+11.15,99.0,YN),
 (X0-6.2,X0+6.2,99.71,YN),(X0+11.15,FE,96.2,YN),(X0-6.5,X0+6.5,YN,125.0)]:
 slab(flags,x0,x1,y0,y1,ZT,H)
# Retaining wall along the court, 0.98 m, coping and balustrade.
for x0,x1 in [(-83.6,X0-11.45),(X0+11.45,-18.9)]:
 slab(limestone,x0,x1,YT,96.25,ZT-.05,ZT-.05-12.15)
 slab(cop,x0-.05,x1+.05,YT-.05,96.3,ZT+.1,.15)
 balustrade((x0+.2,96.02),(x1-.2,96.02),ZT+.1)
# Two flights of six steps either side of the semicircle, 0.163 rise and 0.533 going.
rise=(ZT-ZC)/6;go=(99.0-YT)/6
for sx in (-1,1):
 a,b=sorted((X0+sx*6.45,X0+sx*11.15))
 for j in range(6):
    y0=YT+j*go;z1=ZC+(j+1)*rise
    slab(flags,a,b,y0,y0+go,z1,z1-12.15)
    slab(chalk,a,b,y0-.03,y0+.06,z1+.004,.05)
 # Cheek walls: inner one stands against the collar, outer one returns into the terrace wall.
 for c0,c1,ye in [(X0+sx*6.2,X0+sx*6.45,99.71),(X0+sx*11.15,X0+sx*11.45,99.0)]:
    a2,b2=sorted((c0,c1))
    slab(limestone,a2,b2,YT,ye,ZT+.1,ZT+.1-12.15)
    slab(cop,a2-.03,b2+.03,YT-.05,ye,ZT+.18,.08)
 balustrade((X0+sx*11.3,YT+.2),(X0+sx*11.3,99.0),ZT+.18)
 balustrade((X0+sx*6.325,YT+.2),(X0+sx*6.325,99.71),ZT+.18)
# Chord balustrade on the terrace edge of the semicircle. The R138 chord rail below it stays as a curb.
balustrade((X0-6.2,99.85),(X0+6.2,99.85),ZT)
# Passages to the west mews and to King's College, ramped down to the existing ground on each side.
wedge(setts,-83.32,-98.32,99.6,YN,ZT,12.28,12.0)
wedge(setts,FE,-6.38,100.95,YN,ZT,12.37,12.0)
slab(setts,-104.10,-98.32,108.28,130,12.28,.25)
slab(pavers,-6.38,-5.85,100.6,130,12.35,.25)
note('build','Terrace',z=ZT,front=YT,steps=dict(rise=round(rise,3),going=round(go,3),flights=[(X0-11.15,X0-6.45),(X0+6.45,X0+11.15)]),
 ramps=dict(west=(-98.32,-83.32,99.6,YN,12.28,ZT),east=(FE,-6.38,100.95,YN,ZT,12.37)))
flush()

agroup('02 Strand / North range')
# Pavilions project to YN, the centre is set back to YR with the three arches on X0.
for x0,x1 in [(FW,X0-15.5),(X0+15.5,FE)]:
 return_block((x0+x1)/2,(YN+YRB)/2,x1-x0,YRB-YN,30.06,True)
for x0,x1 in [(-98.32,FW),(FE,-6.38)]:
 return_block((x0+x1)/2,(YN+YRB)/2,x1-x0,YRB-YN,26.92,False)
for x in [-62.21+DXN,-44.99+DXN]:
 block(chalk,x,127.01,20.9,4.51,5.75,17.45)
 frontage(pt(x,YR,13.18),X,4.49,16.37,1)
for dz,w,dp,h,m in [(19.33,21.88,.51,.37,ash),(19.68,20.81,.47,.136,lime),(28.37,22,.77,.37,cop),(28.86,22.15,.88,.186,chalk),(29.52,21.8,.57,.4,cop)]:
 block(m,X0,124.32,dz,w+9.3,dp,h)
for j,x in enumerate([-60.37,-58.076,-53.6,-49.124,-46.83]):
 x+=DXN
 if j in [0,4]:block(ash,x,124.28,24.32,.6,.413,8.82)
 else:
    window(pt(x,124.39,22.07),X,2.02,3.08)
    window(pt(x,124.39,26.29),X,2.01,2.16)
    block(cop,x,124.04,23.965,2.5,.57,.23)
    for sd in [-1,1]:
        p=pt(x,124.26,16.48)
        for k in range(10):
            a=k*pi/20;a1=a+pi/20
            bar(lime,p+pt(sd*1.613*cos(a),-.072,1.613*sin(a)),p+pt(sd*1.613*cos(a1),-.072,1.613*sin(a1)),.23,.31)
block(patina,X0,128.51,29.47,21.53,8.51,.29)
hip(pt(X0,131.16,29.65),X,21.5,13.45,3.87,copper2,hiprun=5)
for i in steps(-59.45+DXN,-47.75+DXN,16):bar(copper,pt(i,124.44,29.71),pt(i,131.16,33.58),.071)
for i in [-62.1+DXN,-45.1+DXN]:vent(pt(i,133.17,30.51),Y,3.34,4,True)
valley(pt(X0,140.16,31.68),X,39.4,4.78,.94,dry)
for i in [-68.6+DXN,-38.6+DXN]:
 hip(pt(i,133.6,29.45),X,9.12,7.65,2.03,cloudslate)
 lantern4(pt(i,140.2,31.75),X,4.31,2.56,.68)
# End bays of the centre between the screens and the pavilions. They go down to the recess well floor.
for sx in (-1,1):
 xc=X0+sx*(10.85+15.5)/2
 block(ash,xc,(YR+YRB)/2,(7.9+29.6)/2,4.65,YRB-YR,29.6-7.9)
 frontage(pt(xc,YR,7.9),X,4.65,21.7,1)
 block(lead,xc,(YR+YRB)/2,29.75,4.65,YRB-YR,.3)
 hip(pt(xc,(YR+YRB)/2,29.9),X,4.65,YRB-YR,1.2,slate2,hiprun=1.5)
# Strand roofs over the warped N11 block, at the mapped bay centres.
for j,x in enumerate([-99.6,-92.6,-84.6,-78.6,-27.6,-21.6,-14.6,-7.6]):
 z=[26.36,25.59,24.72,27.06,27.17,24.83,25.59,26.36][j];xm=kmap(KN11,x);k=kslope(KN11,x)
 valley(pt(xm,136.37,z+.14),Y,12.43,6.54*k,.88,dry)
 hip(pt(xm,139,z+.27),Y,7.56,6.33*k,2.38,rng.choice([slate,slate2]),hiprun=1.44)
 vent(pt(xm+2.31*k,137,z+.6),Y,2.85,3,False,True)
return_block(-106.82,123.7,8.49,12.44,26.29)
note('build','North range',pavilions=[(FW,X0-15.5),(X0+15.5,FE)],pavilion_front=YN,centre_front=YR,arches=[x+DXN for x in (-58.076,-53.6,-49.124)])
flush()

agroup('02 Strand / Recess wells')
n0=len(floors)
for sx in (-1,1):
 xo,xi=X0+sx*15.5,X0+sx*6.5
 a,b=sorted((xo,xi));floor(a,b,YN,YR)
 area_wall((xi,YN),(xi,YR),(sx,0),'court',zc=ZT,e=(.26,0),k=10,guard='balustrade')
 area_wall((xo,YN),(xi,YN),(0,1),'court',zc=ZT,e=(0,.26),k=11,guard='balustrade')
 area_wall((xo,YN),(xo,YR),(-sx,0),'building',k=12)
 area_wall((X0+sx*10.85,YR),(xi,YR),(0,-1),'building',k=13)
note('build','Recess wells',wells=floors[n0:])
flush()
for o,z0,z1 in ground:
 cutn(o,[(x0,x1,y0,y1,z0,z1) for x0,x1,y0,y1 in floors[n0:]],'recess wells in front of the set-back centre')
for o,z0,z1 in ground:
 cutn(o,[(-98.32,-83.32,99.6,YN,11.0,13.3),(FE,-6.38,100.95,YN,11.0,13.3)],'ground under the two ramps')
