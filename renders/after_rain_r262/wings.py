# Forms measured against the four submitted views and the existing model footprint.
# Details on the inner runs are distinct from the dormers on the street side.
def steps(a,b,n):
 return [a+(b-a)*(j+.5)/n for j in range(n)]
def crown_frame(c,a,w,h,d,arch=False):
 b=Z.cross(a)
 box(black,c+b*(d*.5)+Z*h*.47,a,b,w,d,h*.94)
 box(windowglass,c-b*.012+Z*h*.48,a,b,w-.11,.051,h*.89)
 for i in (-1,1):
    box(cop,c-b*.079+a*i*w*.49+Z*h*.48,a,b,.10,.16,h)
 for f in (.08,.52,.94):box(ash,c-b*.06+Z*h*f,a,b,w,.102,.067)
 box(cop,c-b*.11+Z*h*.04,a,b,w+.3,.26,.137)
 box(sash,c-b*.062+Z*h*.46,a,b,.055,.065,h*.86)
 if not arch:
    box(leadcap,c+b*(d*.5-.10)+Z*h,a,b,w+.25,d+.38,.13)
    box(iron,c-b*.268+Z*(h-.10),a,b,w+.24,.061,.086)
def bell(q,a,clock=False):
 b=Z.cross(a)
 for z,w,l,h,m in [(.045,5.14,5.25,.32,cap),(.69,4.73,4.87,1.12,ash),(1.27,4.92,5.04,.14,lime),(2.86,4.25,4.3,3.21,chalk),(4.49,4.56,4.61,.18,ash),(4.79,4.73,4.8,.42,chalk),(5.07,4.96,5.0,.16,cop),(5.18,5.06,5.11,.092,leadcap)]:
    box(m,q+Z*z,a,b,w,l,h)
 for ax in (a,-a,b,-b):
    n=Z.cross(ax)
    p=q-n*2.17
    for j in [-1,1]:
        box(lime,p+ax*j*1.828+Z*2.93,ax,n,.385,.247,3.05)
        for z in [1.65,4.27]:box(chalk,p+ax*j*1.828+Z*z,ax,n,.54,.366,.20)
    if clock and ax==a:
        c=p+Z*3.02
        polyrod(ash,c,c-n*.17,1.21,32)
        polyrod(black,c-n*.17,c-n*.209,1.05,32)
        for j in range(12):
            u=Z*sin(j*pi/6)+ax*cos(j*pi/6)
            bar(lime,c+u*.85-n*.25,c+u*.98-n*.25,.079)
        bar(lime,c-ax*.71+Z*.32-n*.262,c-n*.262,.087)
        bar(lime,c-n*.26,c+ax*.56+Z*.42-n*.26,.07)
    else:
        c=p+Z*3.26
        arc=[c+(ax*cos(pi*j/16)+Z*sin(pi*j/16))*.95 for j in range(17)]
        face(dull,[p-ax*.95+Z*1.93,p+ax*.95+Z*1.93]+arc)
        for j in range(16):bar(cop,arc[j]-n*.1,arc[j+1]-n*.1,.141,.13)
        for j in range(9):
            z=2.08+j*.231
            w=1.72 if z<=3.26 else 1.74*sqrt(max(.03,1-((z-3.26)/.91)**2))
            box(leadcap,p+Z*z-n*.065,ax,n,w,.145,.116)
        box(cop,p+Z*1.89-n*.11,ax,n,2.27,.24,.129)
 def lid(c,r,z,seg=20):
    return [c+(a*cos(i*tau/seg)+b*sin(i*tau/seg))*r+Z*z for i in range(seg)]
 prev=None
 for z,r,m in [(5.15,2.3,cop),(5.51,2.15,ash),(5.56,2.26,leadcap),(5.68,2.16,patina),(6.46,1.94,patina),(7.01,1.5,patina),(7.46,.83,patina),(7.55,.13,patina)]:
    row=lid(q,r,z)
    if prev:
        for j in range(len(row)):
            face(m,[prev[j-1],prev[j],row[j],row[j-1]])
            if j%2==0 and z>5.6:bar(leadcap,prev[j],row[j],.06)
    prev=row
 polyrod(leadcap,q+Z*7.47,q+Z*7.73,.27,12,.21)
 polyrod(bronze,q+Z*7.71,q+Z*8.22,.095,10,.044)
 stats['cupolas']+=1

def lantern4(c,a,l,w,h,clr=None):
 b=Z.cross(a);q=c+Z*.32;u=a*l*.5;v=b*w*.5
 box(lead,c+Z*.09,a,b,l+.31,w+.31,.42)
 boxring(patina,q,a,l+.06,w+.06,.144,.161)
 A=[q-u-v,q+u-v,q+u+v,q-u+v]
 ltop=max(.18,(l-w*.67)/2)
 R=[q-a*ltop+Z*h,q+a*ltop+Z*h]
 g=clr or rng.choice([greyglass,blue,blue2,pane,blue])
 for i in range(4):
    p,t=A[i],A[(i+1)%4];r=R[0 if i in (0,3) else 1];e=R[1 if i in (0,1) else 0]
    face(g,[p,t,e]+([r] if e!=r else []))
    bar(rail,p,r,.104,.115);bar(rail,p,t,.083)
    count=max(2,round((p-t).length/.74))
    for j in range(1,count):bar(leadcap,p.lerp(t,j/count)+Z*.021,r.lerp(e,j/count)+Z*.02,.056)
    if h>.69:bar(leadcap,p.lerp(r,.52)+Z*.03,t.lerp(e,.52)+Z*.03,.055)
 bar(leadcap,R[0],R[1],.132)
 stats['multi pitch lanterns']+=1

def vent(c,a,h=2.9,row=4,double=True,warmth=False):
 b=Z.cross(a); l=row*.365+.32;w=1.13 if double else .79
 wall=rng.choice([buff,warm,yellow,old]) if not warmth else rng.choice([warm,brick,bricksoot])
 box(wall,c+Z*h*.5,a,b,l,w,h)
 for z,ex,thick,m in [(.124,.23,.42,lead),(.34,.14,.113,patina),(h-.63,.063,.11,wall),(h-.39,.192,.168,bricksoot),(h-.232,.202,.079,old),(h-.116,.29,.152,ash),(h+.013,.21,.12,old)]:
    box(m,c+Z*z,a,b,l+ex,w+ex,thick)
 for j in (-1,1) if double else (0,):
    for k in range(row):
        p=c+Z*(h+.07)+a*((k-(row-1)*.5)*.369)+b*.212*j
        if rng.random()<.13:
            polyrod(black,p,p+Z*.07,.129,8)
        else:
            pot(p,.137,rng.uniform(.39,.66))
 stats['chimney groups']+=1

def valley(c,a,l,w,separation=.73,m=lead,pans=True):
 b=Z.cross(a)
 box(m,c-Z*.042,a,b,l,w,.084)
 boxring(iron,c+Z*.05,a,l,w,.148,.13)
 if pans:
    for i in steps(-l*.5,l*.5,max(2,round(l/separation))):
        box(leadcap,c+a*i+Z*.024,a,b,.037,w,.048)
    for i in steps(-w*.5,w*.5,max(1,round(w/3.5))):
        box(cap,c+b*i+Z*.035,a,b,l,.063,.071)

def wing(sign):
 east=sign>0;name='East' if east else 'West'
 agroup('01 Somerset / '+name+' ridges & service valley')
 # Use existing wall plate levels and a new inset between two rows of slate.
 if east:
    outer=-7.51;inner=-28.24; z=30.00;y0=20.38;y1=112.46
 else:
    outer=-98.32;inner=-83.16;z=31.25;y0=19.86;y1=110.6
    hide(active('N11 | roof.008'))
    # Existing west return is short of the north court, with a plain blind wall facing the mews.
    slab(warm,-98.46,-83.32,99.16,y1,z-.061,z-12.0)
    slab(chalk,-84,-82.96,99.11,y1,z-.069,z-12.01)
    for y in (101.03,104.77,108.51):
        for z1 in [14.53,18.59,22.3,26.13,29.13]:
            window(pt(-82.922,y,z1),Y,1.63,2.25 if z1<28 else 1.56,True)
    for z1 in (16.7,27.96,30.71):block(cop,-83.13,104.8,z1,.85,11.32,.27)
    for y in steps(20,110,24):
        for z1 in [14.73,18.51,22.49,26.41,29.4]:
            window(pt(-98.52,y,z1),-Y,1.67,2.37 if z1<29 else 1.32,False,True)
    for z1 in (16.94,27.85,30.66):block(ash,-98.54,65,z1,.34,90.4,.21)
 mid=(inner+outer)/2;length=y1-y0;yc=(y0+y1)/2
 W=abs(inner-outer)
 valley(pt(mid,yc,z),Y,length,W,.90,tar,False)
 for dx in [inner,outer]:
    block(ash,dx,yc,z+.075,.47,length+.31,.61 if not east else 1.56)
    block(cop,dx,yc,z+.42,.54,length+.47,.16)
 # Cross-section from each eave to the gulley. The inside and outside pitches are unequal.
 wi=6.18 if east else 4.9;wo=5.52 if east else 4.41
 ridge_in=inner+sign*(wi*.57+.42);ridge_out=outer-sign*(wo*.55+.43)
 for x,w,m,h in [(inner+sign*(wi*.5+.44),wi,slate,2.31 if east else 2.19),(outer-sign*(wo*.5+.44),wo,slate2,2.59 if east else 2.36)]:
    c=pt(x,yc,z+.053)
    hip(c,Y,length-.63,w,h,m,hiprun=2.07)
    for y in (y0+.35,y1-.35):
        bar(patina,pt(x-w/2,y,z+.116),pt(x+w/2,y,z+.116),.171)
    # Thin lead expansion junctions only at party breaks
    for y in steps(y0+4,y1-4,7):
        for side in [-1,1]:bar(cap,pt(x,y,z+h+.093),pt(x+w*.5*side,y,z+.089),.075)
    for dx in (x-w*.5,x+w*.5):
        block(leadcap,dx,yc,z+.14,.13,length-.5,.13)
 yo=outer-sign*.81
 for y in steps(y0+1.6,y1-1.6,24):
    if abs(y-yc)<1.84:continue
    crown_frame(pt(yo,y,z+.32),Y*sign,1.19,1.23,1.18)
 # Dome tower is centered over the court portico, not in the depth of the service valley.
 p=pt(inner+sign*3.094,60.08 if not east else 65.49,z+1.21)
 box(chalk,p-Z*.29,Y,X,5.93,4.80,2.02)
 bell(p,Y*(-sign),east)
 m0=inner+sign*(wi+.44);m1=outer-sign*(wo+.44)
 wt=abs(m0-m1);xc=(m0+m1)*.5
 valley(pt(xc,yc,z+.11),Y,length-.87,wt-.019,.86,dry)
 for x in (m0+sign*.16,m1-sign*.16):
    block(iron,x,yc,z+.141,.261,length-.77,.085)
    block(leadcap,x+sign*.14,yc,z+.23,.056,length-.77,.091)
 for y in (y0+2.2,y1-2.2):
    hip(pt(mid,y,z+.14),X,W-.91,3.66,1.93,slate2,hiprun=1.59)
 agroup('01 Somerset / '+name+' smoke stacks & lanterns')
 n=11 if east else 10
 # Brick stacks sit on transverse masonry lines, with low lead roofs and pyramidal glazing in the gaps.
 for i in range(n+1):
    y=y0+5+i*(length-10)/n
    if not east and i in (2,8):continue
    vent(pt(m1-sign*.94,y,z+.21),Y,rng.uniform(3.52,4.49),rng.choice((4,5,5)),True,not east)
    if east or i in (0,3,7,10):
        vent(pt(m0+sign*.86,y+rng.uniform(-.28,.28),z+.17),Y,rng.uniform(3.19,4.25),rng.choice((3,4,5)),east,i%3==0)
    bar(cap,pt(m0,y,z+.244),pt(m1,y,z+.244),.42,.186)
 for i,y in enumerate(steps(y0+5,y1-5,n)):
    if i in ((3,7) if east else (1,4,9)):
        valley(pt(xc,y,z+.59),Y,4.05,wt*.62,.73,patina)
        block(lead,xc,y,z+.336,wt*.602,4.00,.48)
        continue
    wid=min(4.49,wt*.71)
    lantern4(pt(xc+rng.uniform(-.23,.23),y,z+.227),Y,4.54 if east else 3.98,wid,rng.uniform(.87,1.38))
    if east:
        for t in (1,-1):
            block(zinc,xc+t*3,y,z+.38,.42,4.45,.34)
 # Recessed gutter and downpipes sit outside each stack.
 for y in steps(y0+1,y1-1,7):
    polyrod(iron,pt(outer+sign*.23,y,12.37),pt(outer+sign*.23,y,z+.37),.084)
    block(leadcap,outer+sign*.231,y,z-.35,.29,.34,.595)
 flush()

