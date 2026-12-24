def frontage(c,a,w,h,bays,simple=False):
 b=Z.cross(a)
 for k,d in enumerate(steps(-w*.5,w*.5,bays)):
    q=c+a*d
    for j,z in enumerate([2.55,7.15,11.58,14.75]):
        if z+1.28>h:continue
        ww=min(1.76,w/bays*.53)
        window(q+Z*z,a,ww,2.56 if j==1 else 2.17 if j==2 else 1.68,True,simple)
        if j==1:box(chalk,q-b*.203+Z*(z+1.64),a,b,ww+.6,.57,.206)
 for y,z,t,dep,m in [(0,.19,.48,.47,ash),(0,4.47,.27,.38,chalk),(0,4.77,.134,.26,cop),(0,h-1,.19,.32,cop),(0,h-.76,.24,.55,chalk),(0,h-.19,.29,.49,cop)]:
    box(m,c-b*dep*.33+Z*z,a,b,w+.28,dep,t)
 for side in (-1,1):
    box(cop,c+side*a*(w*.5-.25)-b*.13+Z*h*.5,a,b,.46,.35,h)
def return_block(x,y,w,d,z,main=False):
 q=pt(x,y,12.155)
 box(ash,q+Z*((z-q.z)*.5),X,Y,w,d,z-q.z)
 for ax,l,off in [(X,w,d),(Y,d,w),(-Y,d,w)]:
    p=q-Z.cross(ax)*off*.5
    frontage(p,ax,l,z-12.16,round(l/3.56))
    if main:
        for t in (-1,1):
            j=p+ax*t*(l*.5-1.22)-Z.cross(ax)*.3
            box(cop,j+Z*10,ax,Z.cross(ax),.46,.33,10.07)
            box(chalk,j+Z*15,ax,Z.cross(ax),.68,.47,.48)
 boxring(chalk,up(q,z+.17),X,w,d,.53,.34)
 boxring(leadcap,up(q,z+.50),X,w+.1,d+.1,.12,.4)
 hip(up(q,z),X,w-.42,d-.42,3.72 if main else 2.91,slate2,hiprun=4.21)
 for side in (-1,1):
    vent(pt(x+w*.358*side,y+.18,z+2.14),Y,2.21,3,False)
 for i in [-1,0,1]:crown_frame(pt(x+i*w*.229,y-d*.5+.56,z+.52),X,1.24,1.07,2.65)
def north():
 agroup('02 Strand / Courtauld roofs and returns')
 hide(active('N11 | pale.001'))
 shell=pilot('R133 | N11 original')
 pilot('R133 | Original ends')
 pilot('R138 | Three native');pilot('R138 | Paired')
 # Three-aisle crown and Portland stone returns. Leave the gap across all three vaults open.
 for o in [shell]:
    for i,m in enumerate(o.data.materials):
        if 'pale' in m.name:o.data.materials[i]=D.materials['KCL | R09 · portland | passing shower']
 for x,y,w,d in [(-73.66,119.98,16.34,19.78),(-32.18,121.21,16.85,17.31)]:
    return_block(x,y,w,d,30.06,True)
 for x,w,y0 in [(-90.1,16.81,110.59),(-16.1,15.66,112.39)]:
    return_block(x,(y0+129.98)*.5,w,129.98-y0,26.92,False)
 # Portal screens, carved cornice and parapet above the three passages.
 for x in [-62.21,-44.99]:
    block(chalk,x,127.01,20.9,4.51,5.75,17.45)
    frontage(pt(x,124.136,13.18),X,4.49,16.37,1)
 for dz,w,dp,h,m in [(19.33,21.88,.51,.37,ash),(19.68,20.81,.47,.136,lime),(28.37,22,.77,.37,cop),(28.86,22.15,.88,.186,chalk),(29.52,21.8,.57,.4,cop)]:
    block(m,-53.60,124.32,dz,w,dp,h)
 for j,x in enumerate([-60.37,-58.076,-53.6,-49.124,-46.83]):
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
 # joined green leaded pavilion, with sash lanterns over the entrance
 block(patina,-53.60,128.51,29.47,21.53,8.51,.29)
 hip(pt(-53.6,131.16,29.65),X,21.5,13.45,3.87,copper2,hiprun=5)
 for i in steps(-59.45,-47.75,16):
    bar(copper,pt(i,124.44,29.71),pt(i,131.16,33.58),.071)
 for i in [-62.1,-45.1]:
    vent(pt(i,133.17,30.51),Y,3.34,4,True)
 valley(pt(-53.6,140.16,31.68),X,39.4,4.78,.94,dry)
 for i in [-68.6,-38.6]:
    hip(pt(i,133.6,29.45),X,9.12,7.65,2.03,cloudslate)
    lantern4(pt(i,140.2,31.75),X,4.31,2.56,.68)
 for j,x in enumerate([-99.6,-92.6,-84.6,-78.6,-27.6,-21.6,-14.6,-7.6]):
    z=[26.36,25.59,24.72,27.06,27.17,24.83,25.59,26.36][j]
    valley(pt(x,136.37,z+.14),Y,12.43,6.54,.88,dry)
    hip(pt(x,139,z+.27),Y,7.56,6.33,2.38,rng.choice([slate,slate2]),hiprun=1.44)
    vent(pt(x+2.31,137,z+.6),Y,2.85,3,False,True)
 # Additional old chambers behind West Wing and service skylights
 return_block(-106.82,123.7,8.49,12.44,26.29)
 agroup('02 Strand / West mews junction')
 for i in range(3):
    x=-105.45-i*5.31;y=107.45+i*1.13;z=[26.3,24.87,26.91][i]
    block([buff,brick,warm][i],x,y,z*.5+6,5.24,13.7,z-12)
    hip(pt(x,y,z),Y,13.69,5.39,2.12,slate2)
    vent(pt(x+1.01,y+2.45,z+1),X,2.43,3,False,True)
    frontage(pt(x,y-6.86,12.19),X,5.21,z-12.2,2,True)
 flush()

def south():
 agroup('03 River wing / Somerset lanterns and chimneys')
 # Weathered copper on the dome, keep mouldings and lantern glazing.
 o=ctx('15 | Somerset House')
 ensure(o)
 for f in o.data.polygons:
    p=o.matrix_world@f.center
    if f.material_index==2 and p.z>=34.2:assign(o,f,copper)
    elif f.material_index==3 and p.z>34.3:assign(o,f,copper2)
    elif f.material_index==2 and p.z<34.2:assign(o,f,slate2)
 if any(m.name.startswith('R260 |') for m in o.data.materials):uvpatch(o.data)
 for sx in (-1,1):
    x=-51+sx*23.78;y=10.16+(sx+1)*.46
    # Front slopes remain intact, folded lead ridges at rear with grouped sash lights.
    valley(pt(x,y,32.123),X,24.76,7.5,.86,dry)
    boxring(cap,pt(x,y,32.205),X,24.58,7.28,.142,.122)
    for xx in steps(x-12,x+12,3):
        lantern4(pt(xx,y+.96,32.22),X,3.67,2.31,.68,pane)
    yback=19.86+(sx+1)*.308
    valley(pt(x,yback,28.805),X,28.2,7.03,.92,patina)
    hip(pt(x,22.18+sx*.27,28.78),X,28.44,3.45,1.77,slate,hiprun=1.64)
    for i,xx in enumerate(steps(x-13.68,x+13.68,6)):
        vent(pt(xx,yback-.85,28.87),X,3.75+.18*(i%3),4,False,i%2==1)
        if i%2==0:lantern4(pt(xx+1.97,yback-.747,28.9),Y,2.9,1.72,.62)
    bar(cap,pt(x-14.2,23.96+sx*.27,29.02),pt(x+14.2,23.96+sx*.27,29.02),.195,.23)
 # copper dome square base and lead valley to the back
 for x in [-57.39,-44.61]:
    vent(pt(x,23.074,28.86),X,3.61,3,False)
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

def kcl():
 agroup('04 Campus / West roofs & north lights')
 # Pennethorne. Break up the 90 metre roof with rooflights on raised lead curbs.
 valley(pt(-129.23,65.68,32.065),Y,85.46,6.04,.81,patina)
 for j,y in enumerate(steps(23.9,107.7,10)):
    if j in [2,7]:
        hip(pt(-129.3,y,32.31),Y,7.37,5.61,1.96,slate)
    else:
        lantern4(pt(-129.41,y,32.144),Y,5.52,3.49,.82)
    vent(pt(-124.19,y-2.75,28.96),Y,rng.uniform(3.83,4.91),4,j%2==1,True)
    vent(pt(-131.34,y-3.27,32.15),X,rng.uniform(1.21,1.84),3,False)
    valley(pt(-121.89,y,29.18),Y,7.85,3.9,.92,lead)
    block(cap,-121.89,y,29.02,3.81,7.79,.24)
    lantern4(pt(-121.89,y-.18,29.245),Y,5.3,2.86,.72)
 for y in steps(20.86,110.25,25):crown_frame(pt(-134.15,y,29.41),-Y,1.29,1.11,1.34)
 for x in (-119.54,-134.95):block(cop,x,65.77,29.19,.43,90.97,.36)
 for y in [16.66,88.61]:
    lantern4(pt(-143.4,y,31.46),X,6.09,3.97,1.31)
    for dx in [-3.71,3.71]:vent(pt(-143.39+dx,y-1.56,31.35),Y,2.43,4,True)
 # King's Building central service spine, chapel and south block.
 agroup('04 Campus / Kings Building and Chapel')
 valley(pt(35.09,66.32,34.82),Y,83.81,9.65,.88,dry)
 for j,y in enumerate(steps(25.0,107.3,9)):
    if j in (3,4,5):continue
    if j in (0,8):
        hip(pt(35.13,y,34.96),Y,6.93,7.48,1.71,slate2)
        lantern4(pt(35.13,y,36.11),Y,3.56,2.15,.63)
    else:
        lantern4(pt(34.91,y,34.98),Y,5.98,3.02,.58,greyglass)
    for t in (-1,1):block(patina,35.03+3.91*t,y,35.04,.311,8.85,.36)
 for i in (-1,1):
    bar(patina,pt(35.07+4.77*i,25.11,34.89),pt(35.07+4.77*i,107.52,34.89),.15)
    for y in steps(23.3,109.3,21):
        if abs(y-66.3)<10:continue
        crown_frame(pt(35.07+6.48*i,y,32.29),Y*i,1.23,1.36,1.42)
 # The narrow court-facing strips have drainage pans and skylights, separate from inner-court paving.
 for i,y in enumerate(steps(20.77,112,10)):
    valley(pt(25.14,y,28.61),Y,8.92,6.52,.87,lead)
    if i not in (4,5):
        lantern4(pt(25.53,y,28.72),Y,5.46,2.75,.88)
    else:
        for k0 in (-1,1):
            hip(pt(25.13,y+2.152*k0,28.7),X,6.24,4.21,1.31,cloudslate)
    vent(pt(28.06,y-2.99,28.65),Y,2.77,3,False)
 for y in [58.45,74.19]:
    block(ash,35.3,y,35.31,9.73,.42,1.02)
    block(patina,35.3,y,35.92,10.04,.64,.175)
 block(lead,35.30,66.32,34.96,9.06,15.42,.36)
 valley(pt(35.3,66.32,35.16),Y,15.42,9.07,.87,lead)
 lantern4(pt(35.3,66.32,35.25),Y,12.7,5.21,1.24,blue)
 flush()

wing(-1);wing(1)
north();south();kcl()

