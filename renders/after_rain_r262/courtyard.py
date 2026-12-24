# A single finished layer per region. Cut both overlapping substrates and the terrain ONLY within the new wells.
def line(m,p,q,z,w,h=.06):
 bar(m,up(p,z),up(q,z),w,h)
def axis_path(cx,cy,w,d,r,z,n=12):
 v=[]
 for corner,(a,b) in enumerate([(1,1),(-1,1),(-1,-1),(1,-1)]):
    for i in range(n+1):
        t=(corner+i/n)*pi/2
        v.append(pt(cx+a*(w*.5-r)+r*cos(t),cy+b*(d*.5-r)+r*sin(t),z))
 return v
def rounded(m,cx,cy,w,d,r,z):
 face(m,axis_path(cx,cy,w,d,r,z))
def fillet(m,cx,cy,w,d,r,z,wide):
 a=axis_path(cx,cy,w,d,r,z);b=axis_path(cx,cy,w+2*wide,d+2*wide,r+wide,z)
 for j in range(len(a)):face(m,[b[j-1],b[j],a[j],a[j-1]])
def landing():
 agroup('05 Fountain Court / Grade repairs')
 hide(ctx('R14 | small setts'))
 fld=pilot('R142 | The real granite')
 fld.data.materials[0]=flags;fld.data.materials[1]=court
 heads=pilot('R142 | 55 individual')
 # Fill the development swatch recess in metre coordinates, matching surrounding dressed setts.
 rect(court,-43.013,-33.887,38.99,52.01,12.2515)
 # Full-size upper collar, descending wall and measured basin share the same origin.
 for n in ['True lowered','Continuous curved','Actual solid','George III','Physical stepped']:
    piece=pilot('R138 | '+n)
    if n.startswith('True lowered'):piece.data.materials[0]=bedrock
    if n.startswith('Physical'):
        piece.data.materials[0]=flags;piece.data.materials[1]=pavers
 # The adjacent undercrofts are interrupted at the real door axes.
 regions=[(-83.75,-79.965,29.37,88.97),(-29.616,-28.07,29.37,89.19),(-78.91,-34.32,24.46,29.74),(-66.62,-38.031,89.73,125.)]
 # Retain R142 nozzle apertures but recess the margins for two wider parallel light trenches
 for r in [(-86,-77.88,29.65,88.95),(-33.89,-27.7,29.65,88.95),(-74.8,-35.46,29.4,30.6)]:cut(fld,[(*r,11,13)])
 wells=[(-83.76,-77.89,29.66,88.95),(-33.88,-28.19,29.66,88.95),(-74.8,-35.46,24.35,30.59)]
 # Replace the court surface including the black coplanar strips at y=121-123, avoiding the KCL deck.
 for o in [ctx('R106 | Existing concrete'),ctx('R223 | Yorkstone backing')]:
    cut(o,[(-84.72,-27.40,23.82,130.0,9.5,12.45),(-104.10,-84.72,109,130,9.5,12.45),(-27.40,-5.85,109,130,9.5,12.45)])
 cut(ctx('01 Ground | EA terrain'),[(*r,1.,23) for r in wells]+[(-58.15,-46.49,93.39,99.54,1,23)])
 # Supporting edge panels terminate where old and new data meet.
 for r in [(-104.10,-84.72,109,130),(-27.40,-5.85,109,130),(-84.72,-66.62,89.7,130),(-38.03,-27.40,89.7,130),(-66.62,-38.03,125.,130.)]:
    slab(pavers,*r,12.253,.23)
 # Perimeter corners and edges below wall returns.
 for x1,x2 in [(-84.72,-74.8),(-35.46,-27.4)]:
    slab(flags,x1,x2,23.82,29.751,12.254,.23)
 for x0,x1 in [(-84.72,-83.73),(-28.19,-27.40)]:slab(ash,x0,x1,29.75,89.7,12.25,.18)
 slab(flags,-84.72,-79.95,88.947,89.7,12.253,.184)
 slab(flags,-29.63,-27.4,88.947,89.7,12.253,.184)
 slab(pavers,-74.8,-35.46,23.82,24.55,12.253,.189)
 # The pilot has a curved rather than square opening. Fill the narrow land just under its own upper apron.
 for x1,x2 in [(-66.62,-58.1),(-46.56,-38.03)]:
    slab(ash,x1,x2,89.703,125,12.245,.27)
 slab(ash,-58.10,-46.56,89.70,93.46,12.242,.27)
 slab(ash,-58.10,-46.56,99.48,125,12.242,.27)
 slab(shadow,-58.22,-46.41,93.18,99.72,4.73,.2)
 # Alternating Portland paving and inset drainage along the curved turning route.
 for w,d,r,m,th in [(36.65,51.8,5.42,grout,.185),(37.12,52.27,5.66,cop,.51),(38.20,53.35,6.20,channel,.099),(38.5,53.65,6.35,ash,.254)]:
    fillet(m,-53.969,60.25,w,d,r,12.272,th)
 for w,d,m,t in [(17.22,37.84,grout,.128),(17.64,38.26,cop,.185),(18.11,38.73,channel,.11)]:
    fillet(m,-51.09,60.22,w,d,3.34+(w-17.22)*.5,12.269,t)
 for x in [-57.09,-54.09,-51.09,-48.09,-45.09]:
    for y in [45.22+3*i for i in range(11)]:
        fillet(rail,x,y,.363,.363,.179,12.263,.044)
        fillet(patina,x,y,.46,.46,.23,12.261,.068)
        stats['dry flush fittings']+=1
 for side in [-1,1]:
    x=-76.01 if side<0 else -34.69
    for shift in [-.68,.68]:
        line(grout,pt(x+shift,31,0),pt(x+shift,89.2,0),12.259,.047,.009)
 for i in [-1,1]:
    for y in (31.67,87.11):
        for j in (-1,1):block(ash,-52+i*11,y+.27*j,12.259,17.71,.045,.012)
 # Low fittings in clusters, not a new boundary cutting through the circulation.
 for x in [-75.93,-34.79]:
    for y in [37,47,70.9,80.9]:
        block(patina,x,y,12.279,.48,.74,.049)
        for dy in np.linspace(-.29,.29,8):block(channel,x,y+dy,12.312,.356,.035,.025)
 # Darkened trough, stone curb, iron rail and a continuous undercroft with reveals.
 agroup('05 Fountain Court / Sunken areas and cross bridges')
 def well(c,a,L,W,bridges):
    b=Z.cross(a)
    def bd(m,i,j,z,l,d,h):box(m,c+a*i+b*j+Z*z,a,b,l,d,h)
    bd(shadow,0,0,7.89,L+.41,W+.43,.35)
    for j in [-1,1]:
        bd(ash,0,j*W/2,10.093,L,.268,4.23)
        for u0,u1 in zip([-L*.5]+[u+w*.5 for u,w in bridges],[u-w*.5 for u,w in bridges]+[L*.5]):
            if u1<=u0:continue
            bd(cop,(u0+u1)*.5,j*W/2,12.312,u1-u0,.52,.53)
            bd(chalk,(u0+u1)*.5,j*W/2,12.62,u1-u0,.58,.134)
        bd(cop,j*L/2,0,10.21,.26,W,4.5)
        bd(ash,j*L/2,0,12.59,.48,W,.16)
    # Steps, narrow basement landings and stone reveals set back from the edge.
    bd(bedrock,0,0,8.147,L-.26,W-.252,.23)
    for j in [-1,1]:
        bd(cop,0,j*(W*.5-.54),8.37,L-.3,1.02,.41)
        bd(ledge,0,j*(W*.5-.261),11.43,L-.18,.48,.59)
        bd(chalk,0,j*(W*.5-.236),11.74,L-.18,.536,.135)
        if j>0:
            for u in steps(-L*.5,L*.5,int(L/3.1)):
                bd(ash,u,W*.5-.383,10.066,.57,.67,3.56)
                bd(cop,u,W*.5-.461,11.687,.738,.812,.311)
    for i,(lo,hi) in enumerate(zip([-L*.5]+[u+w*.5 for u,w in bridges],[u-w*.5 for u,w in bridges]+[L*.5])):
        length=hi-lo
        if length<5.62:continue
        sign=1 if i%2 else -1
        start=lo if sign==1 else hi
        depth=min(length-1.02,6.65)
        h=3.72;step=depth/21;offset=W*.5-1.56
        bd(cop,start+sign*.53,offset,12.138,1.06,2.26,.292)
        for j in range(21):
            u=start+sign*(1.04+(j+.5)*step)
            z=12.266-h*(j+1)/21
            bd(flags,u,offset,z-.132,step+.014,2.021,.266)
            bd(chalk,u+sign*.46*step,offset,z-.01,.054,2.042,.054)
            if j%4==0:bd(iron,u,offset-1,z+.393,.079,.075,.946)
        bar(rail,c+a*(start+sign*1.04)+b*(offset-1)+Z*13.092,c+a*(start+sign*(depth+1.04))+b*(offset-1)+Z*9.341,.085)
        stats['service stairs']+=1
        if length>9.2:
            bd(ledge,start+sign*(length-.93),0,9.22,1.82,W-.28,2.022)
            bd(bedrock,start+sign*(length-.928),0,10.284,1.855,W-.23,.122)
    # Wall on building side, narrow windows with projecting heads.
    for u in steps(-L*.5,L*.5,round(L/3.78)):
        bd(dull,u,-W*.5+.162,9.7,1.55,.11,2.49)
        bd(cop,u,-W*.5+.207,11.07,1.93,.219,.183)
        bd(iron,u,-W*.5+.265,9.68,.104,.1,2.4)
    for u,w in bridges:
        bd(ash,u,0,12.02,w,W+.71,.53)
        bd(pavers,u,0,12.29,w-.17,W+.4,.087)
        for j in [-1,1]:
            bd(cop,u+j*w*.5,0,12.427,.26,W+.42,.49)
            bd(chalk,u+j*w*.5,0,12.71,.415,W+.61,.137)
            bd(rail,u+j*w*.5,0,13.095,.064,W+.44,.087)
            for z1 in steps(-W*.46,W*.46,6):bd(rail,u+j*w*.5,z1,12.88,.052,.05,.46)
        stats['crossings']+=1
    # Break any through curb where a bridge enters. Access is flush via wide stone landings.
    for lo,hi in zip([-L*.5]+[u+w*.5 for u,w in bridges],[u-w*.5 for u,w in bridges]+[L*.5]):
        if hi-lo<.5:continue
        bd(rail,(lo+hi)*.5,W*.5,13.11,hi-lo,.086,.083)
        bd(rail,(lo+hi)*.5,W*.5,12.815,hi-lo,.068,.07)
        for u in steps(lo,hi,max(1,round((hi-lo)/.67))):bd(rail,u,W*.5,12.89,.056,.054,.55)
        for u in [lo,hi]:
            bd(ash,u,W*.5,12.679,.57,.61,.838)
            bd(chalk,u,W*.5,13.12,.69,.747,.136)
 for i,(x0,x1,y0,y1) in enumerate(wells):
    c=pt((x0+x1)/2,(y0+y1)/2,0);l=y1-y0;w=x1-x0
    if i==0:well(c,-Y,l,w,[(-18.6,2.38),(-.71,4.45),(17.9,2.65)])
    if i==1:well(c,Y,l,w,[(-18.74,2.7),(5.84,4.32),(21.77,2.7)])
    if i==2:well(c,X,w,l,[(-14.4,2.51),(3.94,6.11),(14.8,2.43)])

 # Low stone boundaries to the north, ending at the main landing.
 for x in [-76.29,-32.56]:
    for z,dx,w,h,m in [(12.33,0,12.26,.21,ash),(12.69,0,12.07,.55,limestone),(12.99,0,12.42,.17,cop)]:
        block(m,x+dx,94.76,z,w,.55,h)
    for d0 in [-5.81,-2.98,0,2.98,5.81]:
        block(ash,x+d0,94.76,12.71,.62,.69,.88)
        block(chalk,x+d0,94.76,13.18,.78,.87,.13)
    for i in range(5):
        block(flags,x,95.31+.56*i,12.30+.084*i,12.02,.56,.14+.15*i)
 # Cast stone base, a small verdigris silhouette and the observation deck.
 agroup('05 Fountain Court / North terrace, figures & seating')
 pl=pt(-52.22,93.2,13.71)
 block(ash,pl.x,pl.y,13.81,2.10,1.43,.33)
 block(chalk,pl.x,pl.y,14.05,2.26,1.56,.18)
 block(cop,pl.x,pl.y,14.42,1.83,1.26,.66)
 block(ash,pl.x,pl.y,14.83,2.08,1.53,.17)
 # Bronze crown in the scale of the wide shot
 q=up(pl,14.92)
 polyrod(copper2,q,q+Z*.27,.788,12,.705)
 polyrod(copper2,q+Z*.21,q+Z*1.85,.58,12,.403)
 polyrod(copper2,q+Z*1.83,q+Z*2.18,.43,10,.228)
 polyrod(copper2,q+Z*2.15,q+Z*2.5,.216,12,.205)
 polyrod(copper2,q+Z*2.50,q+Z*2.64,.225,12,.076)
 for i in [-1,1]:
    polyrod(copper2,q+X*.29*i+Z*1.91,q+pt(.646*i,-.26,1.36),.193,8,.156)
    polyrod(copper2,q+pt(.646*i,-.26,1.36),q+pt(.48*i,-.49,1.41+.21*i),.159,8,.118)
 for x in [-76.22,-34.83]:
    for y in [37.23,51.81,71.42,82.32]:
        bench(pt(x,y,12.264),Y,2.81)
 # Separate clusters and diagonal pedestrian paths preserve the quiet central space.
 people([(x,y,12.266) for x,y in [
    (-67.21,36.7),(-66.5,37.41),(-58,33.5),(-61.4,47.2),(-62.16,47.94),(-66.01,52.21),(-70.44,51.26),
    (-73.41,69.72),(-72.46,69.62),(-66.06,82.2),(-65.2,81.74),(-61,84.05),
    (-51.1,88.51),(-48.84,81.98),(-40.26,72.10),(-38.63,71.44),(-39.23,70.66),(-37.12,62.1),(-38.83,46.06),
    (-39.11,42.2),(-35.83,33.29),(-56.41,66),(-55.56,64.95),(-49.32,58.53),(-45.47,57.75)]]
    +[(x,y,13.232) for x,y in [(-52.7,115.43),(-55.7,115.24),(-51.57,114.99),(-53,123.73),(-57.1,106.49),(-55.8,105.82),(-46.7,108.48)]])
 flush()
def bench(q,a,l):
 b=Z.cross(a)
 for j in (-1,1):
    p=q+a*j*l*.38
    box(rail,p+Z*.248,a,b,.146,.521,.46)
    box(iron,p+Z*.42,a,b,.156,.64,.088)
 for j in (-2,-1,0,1,2):
    box(brown,q+b*j*.123+Z*.5,a,b,l,.101,.083)
def capglass(cx,cy,l,w):
 # Long barrel glazing on a stone curb, independent from the R106 circular aperture.
 r=w/2
 for z,ext,m in [(12.40,.34,ash),(12.51,.22,chalk),(12.54,.11,rail)]:
    rounded(m,cx,cy,w+ext,l+ext,r+ext*.49,z)
    a=axis_path(cx,cy,w+ext,l+ext,r+ext*.49,z)
    for j in range(len(a)):
        face(m,[a[j-1]-Z*.194,a[j]-Z*.194,a[j],a[j-1]])
 L=l-w;n=max(6,round(L/1.32))
 def ptg(u,v):return pt(cx+u*r,cy+v*L*.5,12.573+.384*(1-u*u))
 for j in range(n):
    v1=j*2/n-1;v2=(j+1)*2/n-1
    for i in range(6):
        u1=i/3-1;u2=(i+1)/3-1
        f=[ptg(u1,v1),ptg(u2,v1),ptg(u2,v2),ptg(u1,v2)]
        face(blue if j%4 else greyglass,f)
        bar(iron,f[0],f[1],.076);bar(patina,f[0],f[3],.046)
        if i==5:bar(iron,f[1],f[2],.083)
        if j==n-1:bar(iron,f[2],f[3],.08)
 for side in [-1,1]:
    p=ptg(0,side)
    for j in range(16):
        def rr(k):return pt(cx+r*cos(pi*k/16),cy+side*(L*.5+r*sin(pi*k/16)),12.573)
        u,v=rr(j),rr(j+1)
        topface(blue2,[p,u,v])
        bar(rail,u,v,.091)
        if j%4==0:bar(rail,p,u,.052)
    # close the narrow transition at each springing
    for m in [-1,1]:
        low=ptg(m,side)
        f=[ptg(u*m,side) for u in [0,1/3,2/3,1]]
        face(blue2,f if side*m>0 else f[::-1])
def inner():
 agroup('04 Campus / Quadrangle long rooflights')
 # Keep the original circular oculus, wet-cast surround, central building stairs and lights.
 for cy,l,w in [(35.9,17.81,3.53),(87.6,19.80,3.69),(104.84,7.16,2.82)]:
    capglass(12.04,cy,l,w)
 for x in [2.3,9.03]:
    for a,b in [(22.3,54.2),(61,108.18)]:
        block(iron,x,(a+b)*.5,12.366,.073,b-a,.019)
 for x in [-2.34,14.8]:
    for y in [30.51,36.3,75.35,81.12,91.72,97.35]:
        if x>10 and y>80:continue
        bench(pt(x,y,12.351),Y,2.32)
 for y in [23.64,46.3,51.21,63.2,69,73.05,100.15]:
    for x in (-2.07,.01):
        p=pt(x,y,12.35)
        polyrod(iron,p,p+Z*.81,.066,8)
        polyrod(brown,p+Z*.79,p+Z*.858,.551,12)
        for j in [-1,1]:
            box(brown,p+Y*.82*j+Z*.426,X,Y,.51,.44,.112)
            box(rail,p+Y*.82*j+Z*.221,X,Y,.105,.109,.42)
 people([(x,y,12.36) for x,y in [(4,89),(4.55,88.38),(4.41,63.8),(5.17,63.51),(11.1,67.12),(11.3,68.27),(5.19,39.31),(4.82,31.4),(6.19,25.77),(7.52,26.17),(8.2,104.2),(5.89,74.16)]])
 flush()
landing();inner()

def mews():
 agroup('04 Campus / West service court')
 # West court cobbles, granite rails, cellar hatches and a continuous walking route.
 rect(setts,-119.32,-98.45,20.79,108.28,12.275)
 for t in (-1,1):
    x=-108.78+7.83*t
    slab(pavers,x-1.96,x+1.96,20.85,108.29,12.397,.16)
    block(ash,x-2*t,64.65,12.344,.255,87.52,.167)
    block(channel,x-2.31*t,64.56,12.279,.136,87.39,.024)
    for y in [25.2,40.6,56.2,72.3,87.07,102.66]:
        block(rail,x-2.32*t,y,12.293,.51,.82,.041)
        for j in range(6):block(patina,x-2.32*t,y-.3121+.12*j,12.323,.472,.045,.05)
    for y in ((30.24,47.86,67.35,86.9,99.7) if t<0 else (42.53,76.6,92.5)):
        c=pt(x+.41*t,y,12.431)
        boxring(ash,c,Y,4.78,2.14,.21,.25)
        box(iron,c,Y,X,4.7,2.03,.094)
        for u in np.linspace(-2.16,2.16,15):box(leadcap,c+Y*u+Z*.065,Y,X,.075,1.963,.069)
 for y in [36.32,61.17,82.76,101.94]:
    block(cop,-108.7,y,12.289,11.6,.292,.017)
    block(iron,-108.7,y-.286,12.298,11.52,.126,.03)
 for x,y in [(-117,72.2),(-116.8,38.55),(-101.76,55.17),(-101.51,57.22)]:
    bench(pt(x,y,12.407),Y,1.86)
 for x,y,d in [(-116.9,24.71,3.77),(-116.9,82.62,2.75),(-100.1,103,4.4)]:
    block(grout,x,y,13.06,2.51,d,1.38)
    valley(pt(x,y,13.78),Y,d+.22,2.64,.68,patina)
    for dy in steps(-d/2+.16,d/2-.16,7):block(iron,x,y+dy,13.247,2.59,.129,.92)
 people([(x,y,12.29) for x,y in [(-107.4,36.65),(-108,37.27),(-112.43,78.26),(-105.6,86.3),(-104,65.06)]])
 flush()
mews()
