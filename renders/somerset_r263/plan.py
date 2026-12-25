# R263 plan datum and shared builders. Model metres, +Y towards the Strand, court ground at 12.25.
# X0 is the Fountain Court axis, measured from the north arch, the fountain array and the south portico.
X0=-51.10
FW,FE=X0-32.22,X0+32.22          # nominal court facades, west and east
CW,CE=X0-26.8,X0+26.8            # court edges along the moats
YS=20.4;YP=22.2                  # south building face, south portico face
YC=25.0;YB=26.6;XB=9.6           # south court edge and the bulge in front of the portico
YNW,YNE=91.9,92.0                # north ends of the west and east moats
ZC=12.25;ZT=13.23;ZF=8.262       # court, north terrace, moat floor
YT=95.8;YN=110.5;YR=124.136;YRB=130.05
# West facade footing in R262 (most court-ward vertex per run, z 12.2 to 12.7). The basement wall follows it.
WRUNS=[(YS,31.5,-82.30),(31.5,52.5,-83.10),(52.5,66.5,-82.10),(66.5,86.5,-83.60),(86.5,YNW,-83.40)]
EWALL=-19.0                      # east basement wall under the shifted '09' facade (footing -19.13)
EPROJ=(53.6,66.6,-20.30)         # east central projection, mirrored from the west projection
# Shared shell maps. (from, to) knots, slope 1 outside the knots.
K08=[(-28.43,-18.78),(-10.2,-10.2)]
K14W=[(12.,12.),(24.03,19.59)]
K14E=[(12.,12.),(24.88,20.44)]
K13=[(12.,12.),(23.55,22.05)]
KN11=[(-102.85,-102.85),(-73.75,-71.25),(-33.45,-30.95),(-4.35,-4.35)]
DY18=-4.44;DXN=2.5;DXS=1.23
changes=[]
def note(kind,name,**kw):
 changes.append(dict(kind=kind,name=name,**kw));log('CHANGE',kind,name[:64],{k:v for k,v in kw.items() if k!='regions'})
def knotfun(knots):
 xs=[-1000.]+[k[0] for k in knots]+[1000.]
 ys=[-1000.+knots[0][1]-knots[0][0]]+[k[1] for k in knots]+[1000.+knots[-1][1]-knots[-1][0]]
 assert all(b>a for a,b in zip(xs,xs[1:])) and all(b>a for a,b in zip(ys,ys[1:]))
 return xs,ys
def kmap(knots,v):
 xs,ys=knotfun(knots);return float(np.interp(v,xs,ys))
def kslope(knots,v,d=.01):return (kmap(knots,v+d)-kmap(knots,v-d))/(2*d)
def wv(o):
 me=o.data;v=np.empty((len(me.vertices),3));me.vertices.foreach_get('co',v.ravel())
 M=np.array(o.matrix_world);return v@M[:3,:3].T+M[:3,3],M
def vb(o):
 w,M=wv(o)
 return [round(float(f(w[:,k])),3) for k in range(3) for f in (np.min,np.max)] if len(w) else []
def warp(o,axis,knots,why):
 assert o.type=='MESH' and not o.data.shape_keys,o.name
 ensure(o);b0=vb(o);w,M=wv(o);xs,ys=knotfun(knots)
 w[:,axis]=np.interp(w[:,axis],xs,ys)
 Mi=np.linalg.inv(M);l=w@Mi[:3,:3].T+Mi[:3,3]
 o.data.vertices.foreach_set('co',l.astype(np.float32).ravel());o.data.update()
 note('warp',o.name,axis='xyz'[axis],knots=knots,before=b0,after=vb(o),scenes=len(o.users_scene),why=why)
def shift(o,d,why):
 b0=vb(o);o.matrix_world=Matrix.Translation(Vector(d))@o.matrix_world
 bpy.context.view_layer.update()
 note('shift',o.name,d=d,before=b0,after=vb(o),scenes=len(o.users_scene),why=why)
def cutn(o,regions,why):
 n0=len(o.data.polygons);cut(o,regions)
 note('cut',o.name,regions=regions,faces=n0-len(o.data.polygons),scenes=len(o.users_scene),why=why)
def named(prefix):
 ob=[o for o in s.objects if o.name.startswith(prefix) and o.type=='MESH']
 assert len(ob)==1,(prefix,[o.name for o in ob])
 return ob[0]

# Oriented boxes on a wall line: u along the line from p0, o across (towards n), absolute z.
def frame(p0,p1,n):
 p0=Vector((p0[0],p0[1],0.));p1=Vector((p1[0],p1[1],0.))
 a=p1-p0;L=a.length;a.normalize();n=Vector((n[0],n[1],0.)).normalized()
 assert abs(a.dot(n))<1e-6,(p0,p1,n)
 return p0,a,n,L
def wb(m,p0,a,n,u0,u1,o0,o1,z0,z1):
 if u1-u0<.004 or o1-o0<.003 or z1-z0<.003:return
 b=n if a.cross(n).z>0 else -n
 c=p0+a*((u0+u1)*.5)+n*((o0+o1)*.5);c=pt(c.x,c.y,(z0+z1)*.5)
 box(m,c,a,b,u1-u0,o1-o0,z1-z0)
def free(lo,hi,gaps):
 out=[(lo,hi)]
 for g0,g1 in sorted(gaps):
    nxt=[]
    for a0,a1 in out:
        if g1<=a0 or g0>=a1:nxt.append((a0,a1));continue
        if g0>a0:nxt.append((a0,g0))
        if g1<a1:nxt.append((g1,a1))
    out=nxt
 return [(a0,a1) for a0,a1 in out if a1-a0>.02]
piers=[]
def pier_ok(p,r=.35):
 p=Vector((p.x,p.y,0.))
 if any((q-p).length<r for q in piers):return False
 piers.append(p);return True
STAIR=6.94   # landing 1.06 plus 21 treads of 0.28
def area_wall(p0,p1,n,kind,zc=ZC,bridges=(),stairs=(),e=(0,0),k=0,guard='rail',windows=True):
 # One straight side of a basement area. n points into the area. 'court' sides carry coping and a guard,
 # 'building' sides are the basement face of the range above, with windows. Stairs run along court sides.
 p0,a,n,L=frame(p0,p1,n);dz=.0013*k
 u0,u1=-e[0],L+e[1]
 top=zc-.042 if kind=='court' else ZC+.01
 wb(ash,p0,a,n,u0,u1,-.134,.134,7.978,top+dz)
 bgaps=[(u-w*.5,u+w*.5) for u,w in bridges]
 sgaps=[tuple(sorted((us,us+d*STAIR))) for us,d in stairs]
 land=[tuple(sorted((us,us+d*1.06))) for us,d in stairs]
 for lo,hi in free(0,L,sgaps):
    wb(ledge,p0,a,n,lo,hi,.021,.501,zc-1.115,zc-.525+dz)
    wb(chalk,p0,a,n,lo,hi,-.032,.504,zc-.578,zc-.443+dz)
    wb(cop,p0,a,n,lo,hi,.03,1.05,8.165,8.575+dz)
 if kind=='court':
    for lo,hi in free(u0,u1,bgaps+land):
        if guard=='rail':
            wb(cop,p0,a,n,lo,hi,-.26,.26,zc-.203,zc+.327+dz)
            wb(chalk,p0,a,n,lo,hi,-.29,.29,zc+.303,zc+.437+dz)
        else:
            wb(cop,p0,a,n,lo,hi,-.26,.26,zc-.203,zc+.05+dz)
    for lo,hi in free(0,L,bgaps+land):
        if hi-lo<.3:continue
        if guard=='rail':
            wb(rail,p0,a,n,lo,hi,-.043,.043,zc+.8185,zc+.9015+dz)
            wb(rail,p0,a,n,lo,hi,-.034,.034,zc+.53,zc+.6+dz)
            for u in steps(lo,hi,max(1,round((hi-lo)/.67))):wb(rail,p0,a,n,u-.028,u+.028,-.027,.027,zc+.34,zc+.89)
            for u in (lo,hi):
                if pier_ok(p0+a*u):
                    wb(ash,p0,a,n,u-.285,u+.285,-.305,.305,zc+.01,zc+.848)
                    wb(chalk,p0,a,n,u-.345,u+.345,-.3735,.3735,zc+.802,zc+.938)
        else:
            balustrade(p0+a*lo,p0+a*hi,zc+.05)
    for u in steps(0,L,max(1,int(L/3.1))):
        if any(g0-.45<u<g1+.45 for g0,g1 in sgaps+bgaps):continue
        wb(ash,p0,a,n,u-.285,u+.285,.048,.718,8.286,11.846)
        wb(cop,p0,a,n,u-.369,u+.369,.055,.867,11.53,11.84)
    for us,d in stairs:
        r=(zc-ZF)/22
        wb(cop,p0,a,n,*sorted((us,us+d*1.06)),0,1.86,ZF,zc+.034)
        for j in range(21):
            t0=1.06+j*.28;ztop=zc-r*(j+1)
            wb(flags,p0,a,n,*sorted((us+d*t0,us+d*(t0+.28))),.14,1.86,ZF,ztop)
            wb(chalk,p0,a,n,*sorted((us+d*t0,us+d*(t0+.054))),.14,1.86,ztop-.03,ztop+.004)
            if j%4==0:
                uc=us+d*(t0+.14);wb(iron,p0,a,n,uc-.04,uc+.04,1.82,1.9,ztop,ztop+.95)
        q0=p0+a*(us+d*1.06)+n*1.86;q1=p0+a*(us+d*STAIR)+n*1.86
        bar(rail,up(q0,zc+.92),up(q1,ZF+r+.92),.07)
        for u in (us,us+d*1.06):wb(iron,p0,a,n,u-.05,u+.05,1.81,1.91,zc+.034,zc+1.0)
        stats['area stairs']+=1
 if kind=='building' and windows and L>3:
    for u in steps(0,L,max(1,round(L/3.78))):
        wb(dull,p0,a,n,u-.775,u+.775,.107,.217,8.455,10.945)
        wb(cop,p0,a,n,u-.965,u+.965,.0975,.3165,10.979,11.162)
        wb(iron,p0,a,n,u-.052,u+.052,.215,.315,8.48,10.88)
        stats['basement windows']+=1
 stats['area wall m']+=L
def floor(x0,x1,y0,y1):
 assert x1>x0 and y1>y0,(x0,x1,y0,y1)
 slab(shadow,x0-.2,x1+.2,y0-.2,y1+.2,8.065,.35)
 slab(bedrock,x0,x1,y0,y1,ZF,.23)
 floors.append((x0,x1,y0,y1))
floors=[]
def bridge(P,Q,w,zc=ZC):
 P=Vector((P[0],P[1],0.));Q=Vector((Q[0],Q[1],0.))
 a=Q-P;W=a.length;a.normalize();n=Vector((-a.y,a.x,0.));c=(P+Q)*.5
 def bb(m,u0,u1,o0,o1,z0,z1):wb(m,c,a,n,u0,u1,o0,o1,z0,z1)
 bb(ash,-W*.5-.355,W*.5+.355,-w*.5,w*.5,zc-.495,zc+.01)
 bb(pavers,-W*.5-.2,W*.5+.2,-w*.5+.085,w*.5-.085,zc-.06,zc+.025)
 for j in (-1,1):
    o=j*w*.5
    bb(cop,-W*.5-.21,W*.5+.21,o-.13,o+.13,zc-.068,zc+.422)
    bb(chalk,-W*.5-.305,W*.5+.305,o-.2075,o+.2075,zc+.3915,zc+.5285)
    bb(rail,-W*.5-.22,W*.5+.22,o-.032,o+.032,zc+.8015,zc+.8885)
    for u in steps(-W*.46,W*.46,6):bb(rail,u-.026,u+.026,o-.025,o+.025,zc+.5285,zc+.81)
 bridges.append(((P.x,P.y),(Q.x,Q.y),w))
 stats['moat bridges']+=1
bridges=[]
def balustrade(p,q,z0,h=.92,every=3.6):
 p=Vector((p[0],p[1],0.));q=Vector((q[0],q[1],0.));a=q-p;L=a.length
 if L<.3:return
 a.normalize();n=Vector((-a.y,a.x,0.))
 wb(cop,p,a,n,0,L,-.2,.2,z0,z0+.16)
 wb(chalk,p,a,n,0,L,-.19,.19,z0+h-.13,z0+h)
 for u in steps(0,L,max(2,round(L/.32))):
    c=p+a*u;polyrod(lime,up(c,z0+.16),up(c,z0+h-.13),.062,8,.048)
 kk=max(1,round(L/every))
 for i in range(kk+1):
    u=L*i/kk
    if pier_ok(p+a*u,.5):
        wb(ash,p,a,n,u-.21,u+.21,-.23,.23,z0,z0+h+.03)
        wb(chalk,p,a,n,u-.27,u+.27,-.27,.27,z0+h+.03,z0+h+.12)
 stats['balustrade m']+=L
def wedge(m,x0,x1,y0,y1,za,zb,zbot):
 # Ramp falling along x from za at x0 to zb at x1, closed down to zbot.
 t=[pt(x0,y0,za),pt(x1,y0,zb),pt(x1,y1,zb),pt(x0,y1,za)]
 b=[up(v,zbot) for v in t]
 topface(m,t)
 for i in range(4):face(m,[b[i],b[(i+1)%4],t[(i+1)%4],t[i]])
 face(m,b[::-1])
