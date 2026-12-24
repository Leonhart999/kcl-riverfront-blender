# Shared journey roofs around St Mary, and the River Terrace of Somerset House
rng.seed(262112)
def strand_detail():
 agroup('11 Strand / Dressed zinc and lantern lights')
 roof=ctx('06 Roofscape | Existing civic roofs')
 ensure(roof)
 # Avoid the mirror-like reflection on large, directly sun-facing near roofs.
 def membranes(title,lo,hi,grain,rough):
    m=texture(None,title,lo,hi,.382,rough,.19);t=Shader(m)
    p=t.new('NewGeometry').outputs['Position'];x,y,z=t.split(p)
    d=t.math('FRACT',t.add(t.mul(x,grain[0]),t.mul(y,grain[1])))
    seam=t.span(d,.028,.05,1,0)
    t.set(0,t.mix(t.mul(seam,.55),t.old(0),(.073,.083,.097)))
    t.bump(seam,.61,.019)
    return m
 sh=membranes('Strand | lead expansion bays',(.122,.12,.115),(.281,.273,.248),(1.178,.027),.645)
 a2=membranes('Aldwych | rain on zinc',(.128,.132,.136),(.264,.256,.232),(.378,1.11),.591)
 tint=texture(None,'Aldwych | zinc parapet',(.156,.157,.151),(.23,.234,.233),1.162,.52,.34)
 uv=meshverts(roof);ctr=np.empty((len(roof.data.polygons),3),np.float32)
 roof.data.polygons.foreach_get('center',ctr.ravel())
 M=np.array(roof.matrix_world,np.float32);ctr=ctr@M[:3,:3].T+M[:3,3]
 x,y,z=ctr.T
 inbounds=(((x>-16)&(x<94)&(y>113)&(y<149)&(z>39)&(z<45))|((x>-45)&(x<132)&(y>172)&(y<238)&(z>35)))
 for k in np.flatnonzero(inbounds):
    f=roof.data.polygons[k]
    if f.material_index in [0,2,3] and abs(f.normal.z)>.72:
        assign(roof,f,(a2 if y[k]>150 else sh) if f.area>2.23 else tint)
        stats['weathered zinc roof faces']+=1
 # Retain the ridges and stone parapet of St Mary's.
 church=ctx('St Mary · 00');ensure(church)
 if len(church.data.polygons)>171:
    slate3=membranes('St Mary | lead with soft patina',(.103,.132,.118),(.173,.209,.17),(.969,.135),.61)
    for i in [168,169,170,171]:
        f=church.data.polygons[i]
        assign(church,f,slate3)
        vs=verts(church,f)
        if len(vs)==4:
            for d in np.linspace(.015,.985,19):
                p=vs[0].lerp(vs[1],d);q=vs[3].lerp(vs[2],d)
                bar(copper2,p+Z*.031,q+Z*.031,.064)
        edge(patina,vs[0],vs[-1],.112,.145,.073)
 # Swept edge of the curved front wing follows the roof triangles. Put only broken runs on the flat parts.
 c=pt(56.79,195.46,39.53);a=pt(.958,-.285,0).normalized();b=Z.cross(a)
 box(a2,c-Z*.059,a,b,31.84,12.095,.148)
 for j in range(23):
    p=c+a*(j-11)*1.363
    edge(tint,p-b*5.832,p+b*5.95,.042,.051,.014)
 for i in (-1,1):
    edge(leadcap,c-a*15.91+b*i*6.12,c+a*15.91+b*i*6.12,.221,.122,.021)
    edge(iron,c-a*15.91+b*i*6.28,c+a*15.91+b*i*6.28,.083,.084,.004)
 for pos,le,w,h in [(c-a*8.24-b*1.82,8.26,3.41,.936),(c+a*3.06-b*1.774,7.39,3.754,1.021)]:
    lantern4(pos+Z*.043,a,le,w,h,blue)
    for shift in (-1,1):
        edge(patina,pos+b*shift*(w*.5+.26)-a*(le*.52),pos+b*shift*(w*.5+.26)+a*(le*.52),.147,.176,.127)
 mechanical(c+a*12.920+b*1.861,a,4.91,3.21,1.64,leadcap,2)
 mechanical(c-a*12.63+b*2.678,a,3.99,2.71,1.19,tint,1)
 for t0 in [c-a*2.66+b*3.116,c+a*9.76-b*3.34]:
    for j in (-1,0,1):
        p=t0+a*j*.85
        polyrod(leadcap,p,p+Z*.913,.215,10)
        polyrod(iron,p+Z*.915,p+Z*.974,.197,10)
        polyrod(tint,p+Z*.953,p+Z*1.112,.313,10)
 # King's Strand building behind the chapel
 a=pt(.999,.022,0).normalized();b=Z.cross(a)
 for x,y,l,w,h in [(9.6,126.71,12.81,3.21,2.5),(26.98,130.32,9.85,4.71,2.054),(48.51,126.28,16.6,4.05,2.831)]:
    mechanical(pt(x,y,41.01),a,l,w,h,tint,4)
    for j in [-1,1]:
        p=pt(x,y,41.284)+b*j*(w*.5+.371)
        bar(leadcap,p-a*l*.551,p+a*l*.551,.206)
 for x in [3.58,13.59,34.43,43.73,64.17]:
    lantern4(pt(x,137.164,41.014),a,6.268,2.72,.892,greyglass)
 flush()
def terrace():
 agroup('12 Somerset / River Terrace chairs and tea tables')
 # Maintain the center promenade and landing by the principal arch.
 for i in (-127.,-116.,-99.,-81.,-65.,-39.,-17.31,17.79,30.25):
    boxgarden(pt(i,-11.36,12.356),X,4.46,1.14,.586,ash)
    bench(pt(i,-10.04,12.373),X,3.12)
 for x in [-124.67,-121.2,-115.4,-110.8,-38.6,-34.43,-30.43,-26.21,15.74,19.17,24.29,28.48]:
    for y in (-6.95,-3.498):
        if rng.random()<.15:continue
        p=pt(x,y+rng.uniform(-.127,.127),12.35)
        polyrod(iron,p,p+Z*.773,.071,8)
        polyrod(patina,p+Z*.771,p+Z*.82,.638,12)
        polyrod(brown,p+Z*.82,p+Z*.866,.62,12)
        for j in range(rng.choice([2,3,4])):
            d=tau*j/4+rng.uniform(-.187,.183);a=pt(cos(d),sin(d),0);b=Z.cross(a)
            t=p+a*rng.uniform(.895,1.119)
            box(brown,t+Z*.45,a,b,.426,.454,.089)
            box(rail,t+a*.21+Z*.664,a,b,.068,.476,.477)
            for sg in [-1,1]:box(rail,t+sg*b*.179+Z*.231,a,b,.37,.051,.452)
 people([(x,y,12.374) for x,y in [(-126.41,-8.08),(-98.07,-6.68),(-97.16,-6.349),(-85.71,-8.226),(-79.93,-4.44),(-64.15,-6.93),(-53.666,-5.67),(-52.33,-5.97),(-44.81,-7.47),(-21.53,-9.11),(-20.94,-9.96),(-12.6,-8.53),(-10.43,-7.42),(2.51,-5.51),(9.41,-10.67),(14.28,-9.32),(15.07,-9.06),(27.64,-9.2),(34.13,-4.71)]])
 flush()
strand_detail();terrace()

def frontage_east():
 # Remove only one duplicated bus. The remaining westbound/eastbound pair can be seen independently.
 hide(ctx('CityLife | Bus 08'))
 agroup('11 Strand / East returns to the terrace')
 # Existing back-of-house wall. Keep the solid plane, vary its brickwork at each return and downspout.
 wall=ctx('M4 • Strand Lane');ensure(wall)
 m1=varmat(yellow,'Strand Lane | stockwork',(.87,.819,.788))
 m2=varmat(buff,'Strand Lane | grey brick',(.725,.714,.681))
 for p in wall.data.polygons:
    if p.area<44:continue
    if p.material_index==0 or p.index==822:assign(wall,p,m1)
 uvpatch(wall.data)
 for j,y in enumerate([3.19,9.02,15.11,21.13,27.28,34.61,39.54,45.1]):
    block(m2,62.52,y,20.781,.49,.794,18.49)
    block(ash,62.51,y,29.991,.635,.951,.663)
    for dy in (-.524,.524):
        block(bricksoot,62.64,y+dy,21.278,.224,.177,17.59)
    if j%2:
        polyrod(iron,pt(62.162,y,12.17),pt(62.16,y,29.917),.124)
        block(leadcap,62.214,y,29.677,.413,.565,.591)
        for z in [13.456,17.77,20.64,23.74,27.81]:
            block(patina,62.17,y,z,.328,.329,.108)
    if 0<j<5:
        block(rail,62.583,y-2.765,26.321,.354,2.11,1.37)
        for z in np.linspace(25.779,26.884,7):block(leadcap,62.339,y-2.765,z,.194,2.131,.089)
 for z in (13.14,28.98,30.33):
    block(ash,62.563,24.177,z,.564,43.10,.374)
 # Parapet on the eastern return of the river terrace, inside its surveyed upper edge.
 edge(cop,pt(26.411,-13.917,12.763),pt(34.497,-13.92,12.763),.561,.223)
 edge(cop,pt(34.465,-13.899,12.763),pt(44.59,-8.77,12.763),.549,.236)
 for t in [.13,.5,.893]:
    p=pt(34.465,-13.899,12.39).lerp(pt(44.59,-8.77,12.39),t)
    polyrod(ash,p,p+Z*.732,.414,8)
    polyrod(cop,p+Z*.737,p+Z*.875,.52,8)
 for t in (31.1,36.389):
    boxgarden(pt(t,-10.122,12.364),X,3.144,1.15,.543,ash)
 flush()
frontage_east()

