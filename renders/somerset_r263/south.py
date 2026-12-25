# River wing roofs re-laid over the compressed court halves, and the projecting court portico seen in P4.
def mspan(K,c,w):
 a=kmap(K,c-w*.5);b=kmap(K,c+w*.5);return (a+b)*.5,b-a
agroup('03 River wing / Roofs')
for sx in (-1,1):
 K=K14W if sx<0 else K14E
 x=-51+sx*23.78;y=10.16+(sx+1)*.46
 yc,wdt=mspan(K,y,7.5);valley(pt(x,yc,32.123),X,24.76,wdt,.86,dry)
 yc,wdt=mspan(K,y,7.28);boxring(cap,pt(x,yc,32.205),X,24.58,wdt,.142,.122)
 for xx in steps(x-12,x+12,3):
    yc,wdt=mspan(K,y+.96,2.31);lantern4(pt(xx,yc,32.22),X,3.67,wdt,.68,pane)
 yback=19.86+(sx+1)*.308
 yc,wdt=mspan(K,yback,7.03);valley(pt(x,yc,28.805),X,28.2,wdt,.92,patina)
 yc,wdt=mspan(K,22.18+sx*.27,3.45);hip(pt(x,yc,28.78),X,28.44,wdt,1.77,slate,hiprun=1.64);yh=yc
 for i,xx in enumerate(steps(x-13.68,x+13.68,6)):
    vent(pt(xx,kmap(K,yback-.85),28.87),X,3.75+.18*(i%3),4,False,i%2==1)
    if i%2==0:
        yc,ln=mspan(K,yback-.747,2.9);lantern4(pt(xx+1.97,yc,28.9),Y,ln,1.72,.62)
 yy=kmap(K,23.96+sx*.27)
 bar(cap,pt(x-14.2,yy,29.02),pt(x+14.2,yy,29.02),.195,.23)
 note('roof','River wing '+('west' if sx<0 else 'east'),hip_y=round(yh,2),eave_cap_y=round(yy,2))
# Lead caps around the dome are unchanged. The two dome-side stacks of R262 would now sit inside the dome base.
for a in [X,-X,Y,-Y]:
 b=Z.cross(a);c=pt(-51,14.255,33.15)-b*7.87
 box(leadcap,c,a,b,15.73,.322,.21)
 for i in (-1,1):box(cop,c+a*7.58+Z*.215,a,b,.63,.63,.58)
for x in [-92.25,-17.7]:
 block(ash,x,13.25,30.038,10.12,11.96,3.06)
 valley(pt(x,13.25,31.596),Y,12.0,10.21,1.25,lead)
 hip(pt(x,13.25,31.66),Y,11.97,10.32,2.74,slate2)
 boxring(chalk,pt(x,13.25,31.70),Y,12.,10.23,.293,.31)
 for dx in [-3.94,3.94]:vent(pt(x+dx,15.11,32.0),Y,2.63,3,False)
flush()

agroup('03 River wing / Portico')
xa,xb=-61.21,-40.79
# Solid body from inside the chambers to the new front. It closes the cut ends of '18'.
block(ash,(xa+xb)/2,(19.2+YP)/2,(12.2+28.05)/2,xb-xa,YP-19.2,28.05-12.2)
arches=[X0+d for d in (-7.0,-2.97,0.,2.97,7.0)]
def opening(z):
 if z<=16.0:return 1.1
 if z>=17.1:return 0.
 return sqrt(max(0.,1.1**2-(z-16.0)**2))
# Rusticated ground storey, 0.49 m courses with 0.06 m channels.
z=ZC
while z<17.99:
 z1=min(z+.49,18.0);hw=opening(z)
 for lo,hi in free(xa,xb,[(x-hw-.02,x+hw+.02) for x in arches] if hw>0 else []):
    block(cop,(lo+hi)*.5,YP+.035,(z+z1)*.5,hi-lo,.07,z1-z)
 z+=.55
def arch_pts(xc,r,n=12):
 return [pt(xc+r*cos(pi*k/n),YP,16.0+r*sin(pi*k/n)) for k in range(n+1)]
def ring(xc,r1,r2,y0,y1,m,n=9):
 for k in range(n):
    t0,t1=pi*k/n,pi*(k+1)/n
    def P(r,t,y):return pt(xc+r*cos(t),y,16.0+r*sin(t))
    face(m,[P(r1,t0,y1),P(r2,t0,y1),P(r2,t1,y1),P(r1,t1,y1)])
    face(m,[P(r1,t1,y0),P(r1,t1,y1),P(r1,t0,y1),P(r1,t0,y0)])
    face(m,[P(r2,t0,y0),P(r2,t0,y1),P(r2,t1,y1),P(r2,t1,y0)][::-1])
for j,xc in enumerate(arches):
 arc=arch_pts(xc,1.1)
 shape=[pt(xc+1.1,YP+.006,ZC)]+[up(pt(p.x,YP+.006,0),p.z) for p in arc]+[pt(xc-1.1,YP+.006,ZC)]
 shape=[pt(p.x,YP+.006,p.z) for p in shape]
 face(brown if j==2 else dull,shape[::-1] if (shape[1]-shape[0]).cross(shape[2]-shape[0]).y<0 else shape)
 for p0,p1 in zip(arc,arc[1:]):bar(iron,pt(p0.x,YP+.03,p0.z),pt(p1.x,YP+.03,p1.z),.07)
 bar(iron,pt(xc-1.1,YP+.03,16.0),pt(xc+1.1,YP+.03,16.0),.08)
 if j==2:
    for i in (-1,1):block(brown,xc+i*.55,YP+.05,(ZC+16.0)/2,1.0,.08,16.0-ZC)
    block(iron,xc,YP+.09,(ZC+16.0)/2,.06,.05,16.0-ZC)
 else:
    bar(iron,pt(xc,YP+.03,ZC+.9),pt(xc,YP+.03,17.1),.06)
    for zz in (13.6,14.8):bar(iron,pt(xc-1.1,YP+.03,zz),pt(xc+1.1,YP+.03,zz),.05)
    block(cop,xc,YP+.12,ZC+.85,2.5,.26,.18)
 ring(xc,1.12,1.6,YP,YP+.1,chalk)
 block(chalk,xc,YP+.14,17.38,.48,.28,.66)
 for i in (-1,1):block(chalk,xc+i*1.33,YP+.1,16.0,.5,.2,.2)
# Band, balcony and the order of four columns over the central three bays.
block(chalk,(xa+xb)/2,YP+.25,18.1,xb-xa+.3,.5,.2)
block(cop,X0,YP+.875,18.25,11.2,1.75,.5)
balustrade((X0-5.45,YP+1.52),(X0+5.45,YP+1.52),18.5,.86)   # clear of the column plinths (to YP+1.25)
for d in (-4.455,-1.485,1.485,4.455):
 c=pt(X0+d,22.95,0)
 block(cop,c.x,c.y,18.6,1.0,1.0,.2)
 polyrod(chalk,up(c,18.7),up(c,18.9),.52,16,.46)
 polyrod(chalk,up(c,18.9),up(c,25.3),.42,16,.36)
 polyrod(chalk,up(c,25.3),up(c,25.7),.38,16,.5)
 block(cop,c.x,c.y,25.85,1.08,1.08,.3)
 block(cop,c.x,YP+.08,22.25,.7,.16,7.5)
for d in (-9.15,-5.4,5.4,9.15):
 block(cop,X0+d,YP+.1,22.25,.7,.2,7.5)
 block(chalk,X0+d,YP+.15,25.85,.86,.3,.3)
for d,w in [(0,1.2),(-2.97,1.2),(2.97,1.2),(-7.275,1.4),(7.275,1.4)]:
 window(pt(X0+d,YP,20.6),-X,w,2.4,True)
 window(pt(X0+d,YP,24.2),-X,w,1.6,True)
 block(chalk,X0+d,YP+.15,21.98,w+.5,.3,.16)
# Entablature with a forward break over the columns, attic and balustrade, pediment and six figures.
block(cop,(xa+xb)/2,YP+.2,26.25,xb-xa+.2,.4,.5)
block(ash,(xa+xb)/2,YP+.15,26.95,xb-xa+.1,.3,.9)
block(chalk,(xa+xb)/2,YP+.35,27.725,xb-xa+.5,.7,.65)
block(cop,X0,YP+.8,26.25,10.2,1.6,.5)
block(ash,X0,YP+.75,26.95,10.4,1.5,.9)
block(chalk,X0,YP+.95,27.725,11.6,1.9,.65)
for lo,hi in [(xa,X0-5.8),(X0+5.8,xb)]:
 block(ash,(lo+hi)/2,YP+.2,28.3,hi-lo,.4,.5)
 balustrade((lo+.2,YP+.3),(hi-.2,YP+.3),28.55)
yf,yb2,hw,base,apex=YP+.55,YP-.3,5.8,28.05,31.6
fL,fR,fA=pt(X0-hw,yf,base),pt(X0+hw,yf,base),pt(X0,yf,apex)
bL,bR,bA=pt(X0-hw,yb2,base),pt(X0+hw,yb2,base),pt(X0,yb2,apex)
face(ash,[fR,fL,fA]);face(ash,[bL,bR,bA])
face(leadcap,[fL,bL,bA,fA]);face(leadcap,[bR,fR,fA,bA])
for p,q in [(fL,fA),(fR,fA)]:
 bar(chalk,p+(p-q).normalized()*.3+Y*.12,q+Z*.22+Y*.12,.42,.36)
def statue(x,y,z):
 block(cop,x,y,z+.2,.66,.66,.4)
 polyrod(chalk,pt(x,y,z+.4),pt(x,y,z+1.25),.26,10,.2)
 polyrod(chalk,pt(x,y,z+1.25),pt(x,y,z+1.6),.2,10,.17)
 polyrod(chalk,pt(x,y,z+1.6),pt(x,y,z+1.85),.11,10,.1)
 for i in (-1,1):polyrod(chalk,pt(x+i*.2,y,z+1.5),pt(x+i*.3,y+.05,z+.95),.07,6,.055)
 stats['portico figures']+=1
for d in (-5.4,-4.455,-1.485,1.485,4.455,5.4):statue(X0+d,23.55,28.05)
note('build','Portico',x=(xa,xb),face_y=YP,arches=arches,columns=[X0+d for d in (-4.455,-1.485,1.485,4.455)],top=apex)
flush()
