# North-western view from the river. Work in registered world coordinates.
# The packed HDRI, clouds, sun, compositor and exposure remain unchanged.
rng.seed(26209)
stonefar=[solid('Hill | masonry %02d'%i,c,.785) for i,c in enumerate([(.163,.139,.113),(.252,.228,.196),(.138,.085,.058),(.213,.195,.169),(.096,.097,.092),(.321,.281,.244),(.227,.162,.128),(.181,.168,.164)])]
topfar=[solid('Hill | roof %02d'%i,c,.71) for i,c in enumerate([(.067,.074,.083),(.103,.11,.107),(.157,.151,.142),(.156,.112,.079),(.117,.129,.129)])]
glfar=[solid('Hill | window %02d'%i,c,.329,.21) for i,c in enumerate([(.042,.052,.061),(.069,.079,.093),(.097,.106,.112),(.117,.094,.068),(.147,.144,.121)])]
gold=solid('Distant lantern trim',(.294,.151,.047),.439,.338)
def getwall(o,k):
 f=o.data.polygons[k];v=verts(o,f)
 p,q,r,t=v
 c=(t+r)*.5;a=along(t,r);b=Z.cross(a)
 return c,a,b,(r-t).length,(r-p).z
def hotel():
 # River elevation on the west side of Waterloo Bridge, independent of the existing hotel returns.
 agroup('09 West End / Savoy river elevation')
 o=city(95199889);ensure(o);p,a,b,L,H=getwall(o,31)
 assign(o,o.data.polygons[31],ash);uvpatch(o.data)
 assert b.y>.95
 def bd(m,u,d,z,l,w,h):box(m,p+a*u-b*d+Z*z,a,b,l,w,h)
 for z,h,d,m in [(.35,.57,.91,cop),(-.41,.39,.666,ash),(-4.62,.42,.94,ash),(-5.02,.218,1.24,chalk),(-10.34,.319,.44,cop),(-28.49,.57,.823,ash),(-29.17,.23,1.15,cop),(-34.62,.6,.971,ash)]:
    bd(m,0,d*.49,z,L+.71,d,h)
 for k0,u in enumerate(steps(-L*.5,L*.5,17)):
    d=1.13 if k0 in (1,4,8,12,15) else .207
    l=3.086
    bd(limestone,u,d*.481,-16.97,l,d,33.07)
    for j in range(8):
        v=-2.578-j*3.903
        w=1.952 if j>0 and j<7 else 1.732
        window(p+a*u-b*(d+.044)+Z*v,a,w,2.585 if j==7 else 2.29,True,True)
        if j in (0,1,6,7) or d>1.:
            bd(ash,u,d+.284,v-1.33,l+.137,.613,.189)
            if j in (1,6):
                bd(iron,u,d+.623,v-.725,l,.093,.101)
                for j0 in [-1,0,1]:bd(iron,u+j0*l*.449,d+.58,v-1.02,.075,.089,.588)
    if k0%2:
        bd(ash,u,1.24,-29.,.635,1.86,10.89)
        bd(cop,u,1.19,-23.84,.91,2.13,.546)
        bd(lead,u,.37,1.03,3.42,2.23,1.58)
    bd(dull,u,.31,-34.416,l-.349,.026,7.3)
    for s0 in [-1,1]:
        bd(ash,u+s0*l*.45,.482,-34.22,.345,.66,8.14)
 hip(p+b*6.42+Z*.55,a,L-.32,12.842,3.473,cloudslate)
 for u in steps(-L*.48,L*.48,15):crown_frame(p+b*.918+a*u+Z*.826,a,1.98,1.38,1.623)
 for u in (-L*.407,L*.407):
    q=p+a*u+b*4.82+Z*.32
    box(ash,q+Z*1.36,a,b,10.433,9.422,3.166)
    hip(q+Z*2.88,a,10.96,9.76,4.71,slate2,3.66)
    for j in (-1,0,1):
        window(q+a*j*3.19-b*4.764+Z*1.495,a,1.89,2.03,far=True)
    for j in (-1,1):polyrod(patina,q+a*j*2.48+Z*6.36,q+a*j*2.48+Z*8.32,.152,7,.055)
 for i in range(6):
    t=p+b*13.61+a*(-24+i*9.3)
    vent(t+Z*.25,a,4.69,4,True)
 for i in range(8):
    t=up(p+a*(i*8-25)-b*rng.uniform(5.21,9.61),3.51)
    plant(t,rng.uniform(.87,1.31))
 flush()
def stage():
 agroup('09 West End / Fly tower and roof returns')
 o=city(33721672);ensure(o)
 top=[]
 for k0 in [0,1,2,3]:
    c,a,b,l,h=getwall(o,k0)
    assign(o,o.data.polygons[k0],stonefar[0]);top.append(c)
    def wall(m,x,z,width,depth,hgt):
        box(m,c+a*x-Z*z-b*depth*.415,a,b,width,depth,hgt)
    for z,d,m,h1 in [(1.13,1.43,topfar[4],1.914),(3.11,1.093,stonefar[1],1.15),(4.23,.85,topfar[2],.91),(12.26,1.33,stonefar[3],.635),(18.96,.724,topfar[1],.437)]:wall(m,0,z,l+.78,d,h1)
    wall(topfar[0],0,7.03,l-1.32,.39,5.32)
    for u in steps(-l*.5,l*.5,round(l/1.47)):
        wall(topfar[2],u,6.944,.592,.65,5.67)
        wall(stonefar[0],u,14.886,.156,.31,9.2)
    for u in steps(-l*.51,l*.51,6):wall(stonefar[3],u,11.2,.611,.971,22.)
 c=avg(top)+Z*1.17;a=along(top[1],top[3]);b=Z.cross(a)
 box(topfar[1],c,a,b,26.82,37.922,1.74)
 hip(c+Z*.817,a,26.66,37.63,1.91,copper2,7.14)
 mechanical(c+Z*1.79-b*5.146,a,13.94,5.96,2.68,topfar[1],3)
 for dir0 in (-1,1):
    p=c+a*dir0*10.16
    box(lead,p+Z*1.42,a,b,3.62,29.28,1.6)
    for u in [-11,-4,2,9]:
        block(topfar[4],p.x+b.x*u,p.y+b.y*u,p.z+2.69,2.7,2.81,1.29)
 flush()
def martin():
 # West portico axis and grade from the church footprint. Steeple read at the scale of the skyline.
 agroup('09 West End / St Martin in the Fields')
 church=city(30734422)
 e,a,b,L,H=getwall(church,0)
 q=up(e+b*9.7,12.317);p=q+b*17.33
 assert q.x<-760 and q.y>91
 hip(p+Z*17.68,b,41.38,23.96,4.155,topfar[4],5.96)
 for h0,w,h,m in [(21.,10.95,7.7,stonefar[3]),(24.91,12.084,.843,stonefar[5]),(28.5,9.43,6.46,stonefar[1]),(31.887,10.44,.847,stonefar[5]),(33.35,8.23,2.872,stonefar[3])]:
    box(m,q+Z*h0,a,b,w,w,h)
 for a1 in [a,b,-a,-b]:
    b1=Z.cross(a1)
    for u in (-2.1,0,2.1):
        box(glfar[0],q+a1*u-b1*4.77+Z*28.384,a1,b1,1.365,.204,4.41)
    for u in (-4.23,4.23):box(stonefar[5],q+a1*u-b1*4.826+Z*28.48,a1,b1,.672,.829,6.851)
    polyrod(rail,q-b1*5.45+Z*22.17,q-b1*5.68+Z*22.17,1.64,12)
 for z,r,z1,r1,m in [(34.65,5.55,35.4,5,stonefar[5]),(35.41,4.552,41.1,3.94,stonefar[1]),(41.,4.399,42.02,4.05,stonefar[5]),(42.,3.53,55.857,.42,topfar[4]),(55.83,.44,57.01,.37,stonefar[1]),(56.98,.267,58.52,.089,gold)]:
    polyrod(m,q+Z*z,q+Z*z1,r,8,r1)
 for j in range(8):
    v=pt(cos(tau*j/8),sin(tau*j/8),0)*4.188
    polyrod(stonefar[5],q+v+Z*34.87,q+v+Z*41.78,.392,6)
 flush()
hotel();stage();martin()
def returns_urban():
 agroup('09 West End / Context walls')
 # Hand-picked visible planes. Only intersect faces which are blank or missing an upper return.
 todo={309558915:[14,15,16,17,18,19],95199889:[32],175158240:[4,5,15],33721672:[2068],78595:[2051,2054,906],123314481:[13294,9061],181939031:[2240],2335558:[32,33,34,35,36,37],148523746:[15],148523757:[3],349327513:[4],80058710:[2],55727801:[516,142]}
 for n,rows in todo.items():
    o=city(n);ensure(o)
    for k in rows:
        f=o.data.polygons[k]
        if len(f.vertices)!=4 or f.area<55 or abs(f.normal.z)>.17:continue
        c,a,b,L,H=getwall(o,k)
        if H<9 or L<2.97 or c.z<18 or abs(a.z)>.003:continue
        if b.dot(c-pt(320,-240,c.z))<0:a=-a;b=-b
        # project to the outside by a small amount to clear the legacy stucco trim
        c-=b*.223
        hotel=n==95199889;big=n==175158240;fly=n==33721672
        oldstyle=n in (309558915,95199889,2335558,148523746,349327513,80058710)
        m0=stonefar[3 if hotel else (0 if big or fly else rng.choice([0,1,3,5]))]
        if n==2335558:m0=stonefar[5]
        assign(o,f,m0)
        def bd(m,u,z,l,w,h,d=0):box(m,c+a*u-b*(d+w*.461)-Z*z,a,b,l,w,h)
        # Vary band depth. Do not put a conventional window grid across the main stage box.
        bd(stonefar[3],0,.07,L+.663,.977,.693)
        bd(topfar[2],0,1.08,L+.42,.772,.25)
        if H>16.1:bd(stonefar[5],0,5.534,L+.51,.896,.558)
        if L>6.:
            nh=max(3,int(H/(3.61 if oldstyle else 3.3)))
            nw=max(2,round(L/(3.431 if oldstyle else 3.091)))
            dy=(H-2.17)/nh
            pitch=L/nw
            for i in range(nw):
                x=(i+.5)*pitch-L/2
                relief=.75 if i%5==0 and oldstyle else .175
                if relief>.5 or big:bd(m0,x,(H-.7)*.5,pitch-.17,relief,H-1.04)
                for j in range(min(15,nh)):
                    dep=j*dy+dy*.5+1.67
                    if dep>H-1.6:continue
                    if fly and i%4<2:continue
                    win=rng.choice(glfar[:4])
                    w=pitch*(.526 if oldstyle else .712)
                    h=dy*(.663 if oldstyle else .518)
                    bd(win,x,dep,w,.076,h,relief+.061)
                    if oldstyle:
                        bd(stonefar[5],x,dep+h*.5+.12,w+.37,.391,.188,relief+.086)
                    if big:
                        bd(stonefar[1],x,dep+dy*.41,pitch,.47,.324,relief+.161)
                if i%3==0 or big:bd(stonefar[3],x-pitch*.436,H*.442,.287 if big else .452,.49,H*.875,relief)
            for ux in steps(-L*.49,L*.49,max(1,int(L/13.6))):
                if rng.random()<.3:continue
                if oldstyle:
                    off=c+a*ux+b*2.46+Z*.231
                    box(stonefar[0],off+Z*1.343,a,b,2.146,1.17,3.216)
                    box(stonefar[1],off+Z*2.949,a,b,2.565,1.373,.386)
                    for j in range(3):
                        t=off+Z*3.09+a*(j-1)*.61
                        polyrod(stonefar[6],t,t+Z*.857,.208,6)
                elif L>9:
                    mechanical(c+a*ux+b*3.81+Z*.32,a,6.19,3.37,2.193,topfar[4],2)
        else:
            for j in range(1,10):
                if j*5.429<H-.87:bd(topfar[2],0,j*5.429,L+.254,.536,.34)
        stats['context returns']+=1
 # Ground the higher core on the actual 80 m building, behind its crown.
 o=city(175158240);c,a,b,l,h=getwall(o,4)
 mechanical(c+b*9.79+a*7.85+Z*.85,a,13.34,7.26,3.68,topfar[2],3)
 boxring(topfar[2],c+b*6.09+Z*1.14,a,l-.305,11.34,.69,.532)
 flush()
returns_urban()
def removewedge(o):
 # Delete whole connected pieces inside the river sightline. Other directions are untouched.
 ensure(o);bm=bmesh.new();bm.from_mesh(o.data)
 M=o.matrix_world.copy();bm.verts.ensure_lookup_table()
 for v in bm.verts:v.tag=False
 discard=[]
 for v in bm.verts:
    if v.tag:continue
    v.tag=True;parts=[v]
    for p in parts:
        for e in p.link_edges:
            v2=e.other_vert(p)
            if not v2.tag:v2.tag=True;parts.append(v2)
    ctr=M@avg([v2.co for v2 in parts])
    if ctr.x<285 and ctr.y>.328*ctr.x-52:discard+=parts
 if discard:bmesh.ops.delete(bm,geom=discard,context='VERTS')
 bm.to_mesh(o.data);bm.free();o.data.update()
 log('Replaced horizon',o.name,len(discard))
 stats['retired distant verts']+=len(discard)
for key in ['CityLife | Distant London Skyline','R260 | 08 | Skyline','R259c | Horizon terraces']:removewedge(ctx(key))
def fade(m,near=690.,far=2410.,amount=.71):
 if m.get('r262_air'):return
 t=Shader(m);p=t.new('CameraData','Air path, metres').outputs['View Distance']
 fac=t.span(p,near,far,.0,amount,'Distance veil')
 cam=t.new('LightPath').outputs['Is Camera Ray']
 fac=t.mul(fac,cam)
 nt=m.node_tree;output=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL')
 original=output.inputs['Surface'].links[0].from_socket
 em=t.new('Emission','Airlight, only on the first camera ray')
 t.put(em,'Color',(.601,.620,.675));t.put(em,'Strength',1.04)
 mix=t.new('MixShader','Aerial perspective on distant blocks')
 t.put(mix,0,fac);t.put(mix,1,original);t.put(mix,2,em.outputs[0])
 nt.links.new(mix.outputs[0],output.inputs['Surface'])
 if hasattr(m,'cycles') and hasattr(m.cycles,'emission_sampling'):m.cycles.emission_sampling='NONE'
 m['r262_air']=True
def facade(i,col):
 m=solid('Background | London stock %d'%i,col,.752);t=Shader(m)
 g=t.new('NewGeometry');p=g.outputs['Position'];n=g.outputs['Normal']
 u=t.vec('DOT_PRODUCT',t.vec('CROSS_PRODUCT',(0.,0.,1.),n),p)
 z=t.split(p)[2];v=t.mul(z,1/rng.uniform(3.16,4.0))
 u=t.mul(u,1/rng.uniform(2.65,3.64))
 grid=t.combine(t.math('FLOOR',u),t.math('FLOOR',v),i+.435)
 occ=t.new('TexWhiteNoise');t.put(occ,'Vector',grid)
 shade=occ.outputs[0]
 def centre(x,cut):
    d=t.math('ABSOLUTE',t.add(t.math('FRACT',x),-.5))
    return t.span(d,cut-.027,cut,1.,0.)
 mask=t.mul(centre(u,.349 if i%2 else .291),centre(v,.266 if i%3 else .346))
 mask=t.mul(mask,t.math('LESS_THAN',t.math('ABSOLUTE',t.split(n)[2]),.39))
 mottle=t.noise(p,.067,2)
 pigment=t.mix(t.span(mottle,.31,.68,0,1),tuple(c*.78 for c in col),tuple(c*1.17 for c in col))
 windowcolor=t.mix(t.span(shade,.22,.865,0,1),(.052,.068,.079),(.161,.153,.134))
 t.set(0,t.mix(mask,pigment,windowcolor))
 t.set('Roughness',t.add(.74,t.mul(mask,-.377)))
 return m
stock=[facade(i,col) for i,col in enumerate([(.195,.135,.098),(.211,.203,.174),(.135,.124,.102),(.298,.269,.219),(.146,.093,.065),(.184,.181,.17),(.165,.132,.109),(.235,.207,.179)])]
for ma in stock+stonefar+topfar+glfar:fade(ma,855.,2840.,.787)
# Apply the same depth rolloff to existing farther blocks through per-object material slots, leaving hero assets untouched.
sources={}
for o in list(s.objects):
 if o.type!='MESH' or not o.name.startswith('10 London | '):continue
 x0,x1,y0,y1,z0,z1=bounds(o)
 if ((x0+x1)*.5-300)**2+((y0+y1)*.5+245)**2<660**2 or x0>315 or y1<.328*x1-66:continue
 for sl in o.material_slots:
    m=sl.material
    if not m or not m.use_nodes or m.get('r262_air') or not m.name.startswith('R256 |'):continue
    if m.name not in sources:
        m2=m.copy();m2.name='R262 | Distant '+m.name[7:];sources[m.name]=m2
        fade(m2,815,2690,.78)
    sl.link='OBJECT';sl.material=sources[m.name]
 stats['city objects with depth falloff']+=1

def longview():
 # Vary London blocks in plan as well as height. No replicated wall at the edge of the world.
 rng.seed(262019)
 def mass(c,a,l,w,z,zone,mode,house):
    b=Z.cross(a);c=up(c,z);h=z+12.
    roof=rng.choice(topfar);wall=rng.choice(stonefar)
    box(house,c-Z*h*.5,a,b,l,w,h)
    if zone<3:box(roof,c,a,b,l+.93,w+.91,1.)
    if mode==0:
        run=min(7.2,w*.4)
        hip(c+Z*.25,a,l+.31,w+.37,rng.uniform(2.77,5.87),roof,run,False)
        for j in range(rng.choice([2,3,4])):
            q=c+a*rng.uniform(-.437,.437)*l+b*rng.uniform(-.34,.34)*w
            hh=rng.uniform(3.7,7.31)
            box(wall,q+Z*hh*.5,a,b,rng.uniform(1.55,2.61),1.16,hh)
            box(roof,q+Z*hh,a,b,2.764,1.59,1.11)
    elif mode==1:
        # A traditional setback with a flatter crown
        box(roof,c+Z*1.53,a,b,l*.93,w*.937,3.17)
        hip(c+Z*3.,a,l*.932,w*.94,rng.uniform(2.,4.),roof,4.8,False)
        if zone<3:
            for k in steps(-l*.454,l*.454,max(2,int(l/5.))):
                box(wall,c+a*k-b*w*.471+Z*1.72,a,b,2.07,1.273,2.64)
                panel(glfar[1],c+a*k-b*(w*.471+.7)+Z*1.55,a,1.32,1.71)
    elif mode<4:
        dd=rng.uniform(2.051,8.341)
        box(roof,c+Z*(dd*.5),a,b,l*.758,w*.823,dd)
        box(wall,c+Z*dd,a,b,l*.784,w*.838,.609)
        for j in range(rng.choice([1,2,3])):
            L1=rng.uniform(3.93,9.12);W1=rng.uniform(3.9,7.78);h1=rng.uniform(1.91,6.734)
            v=c+a*rng.uniform(-.227,.227)*l+b*rng.uniform(-.21,.21)*w+Z*dd
            box(rng.choice(topfar),v+Z*(h1*.48),a,b,L1,W1,h1)
            if zone<4:box(wall,v+Z*h1,a,b,L1+.745,W1+.573,.476)
    else:
        if zone<4:
            for j in (-1,1):
                box(wall,c+b*w*.482*j+Z*.43,a,b,l,.74,1.14)
            for j in range(rng.randint(1,4)):
                q=c+a*rng.uniform(-.344,.344)*l+b*w*.23
                box(roof,q+Z*1.31,a,b,3.6,3.48,2.84)
    stats['background buildings']+=1
 for ring,radius in enumerate((895,1024,1162,1321,1508,1724,1994,2418,2864,3371,4021)):
    agroup('10 Horizon / '+['Inner','Middle','Outer'][0 if ring<3 else 1 if ring<7 else 2]+' streets')
    phi=1.305+rng.uniform(-.021,.031)
    while phi<3.55:
        cluster=rng.choice((2,3,3,4,5));dx=rng.uniform(15.,34.)*(1.+ring*.038)
        depth=rng.uniform(16.9,43.1)*(1.+ring*.063)
        mid=phi+.5*cluster*dx/radius
        d=radius+rng.uniform(-.047,.047)*radius
        n=pt(cos(mid),sin(mid),0);base=n*d
        twist=rng.uniform(-.71,.71);a=pt(sin(mid+twist),-cos(mid+twist),0)
        b=Z.cross(a)
        hill=12.7*sin(9.7*mid+.94)+6.84*cos(16.6*mid)+6.73*sin(6.*mid+.5)+4.59*sin(mid*28.81)
        h=24.41+8.46*sin(1.61*mid)**2+min(30,(radius-880)*.011)+hill*min(.98,max(.26,(radius-720)*.0015))+rng.uniform(-7.34,12.09)
        hero=rng.random()<.046 and 3<=ring<=8
        if hero:h+=rng.uniform(17.7,36.85)
        mode=rng.choice((0,0,1,1,2,3,4,4));hue=rng.choice(stock)
        for j in range(cluster):
            pos=base+a*(j-(cluster-1)*.5)*dx+b*rng.uniform(-.291,.291)*depth
            if pos.x>282 or pos.y<pos.x*.327-60:continue
            if abs(pos.x+967)<27 and abs(pos.y-1730)<34:continue
            if radius<1030 and pos.y<90 and pos.x>-845:continue
            local=h+rng.uniform(-5.94,6.05)
            if ring>2 and ring<9 and rng.random()<.023:local+=rng.uniform(9.4,24.48)
            mass(pos,a,dx*rng.uniform(.76,1.),depth*rng.uniform(.743,1.18),local,ring if ring<5 else 5,mode if rng.random()<.63 else rng.randrange(5),hue if rng.random()<.69 else rng.choice(stock))
            if ring<4 and rng.random()<.46:
                pos2=pos-b*depth*.931
                mass(pos2,a,dx*.86,depth*.622,local-rng.uniform(5.41,11.938),ring,rng.choice([0,1,4]),rng.choice(stock))
        phi+=(dx*cluster+rng.uniform(7.56,27.7))/radius
    if ring in [2,6,10]:flush()
longview()

def sightline():
 # KCL DTM origin/rotation from extract_district.py. BT Archive 177 + 12 m. Base altitude is an estimate.
 agroup('10 Horizon / Fitzrovia • communications tower')
 phi=math.radians(23.73);C=cos(phi);S=sin(phi)
 e=(-.1389+.1163)*69448.;n=(51.5215-51.5115)*111250.
 q=pt(21.47+C*e+S*n,80.15-S*e+C*n,28.4)
 log('Fitzrovia origin',xyz(q))
 assert abs(q.x+967.654)<.01 and abs(q.y-1730.21)<.01
 def tube(z1,z2,r,m,r2=None):polyrod(m,q+Z*z1,q+Z*z2,r,28,r2)
 tube(-4.,167.,5.21,stonefar[5],3.49)
 tube(7.,104.,8.087,glfar[2])
 for z in np.arange(9.,103.,4.23):
    tube(z,z+1.45,8.613,stonefar[3])
    tube(z+1.36,z+1.57,8.713,topfar[4])
 for j in range(16):
    a=pt(cos(j*pi/8),sin(j*pi/8),0)
    bar(stonefar[1],q+a*8.11+Z*9.31,q+a*8.11+Z*103.41,.362)
 for z in np.arange(103.,141.,5.46):
    tube(z-.87,z+.21,7.994,topfar[2]);tube(z+.2,z+.765,8.273,stonefar[1])
    tube(z+.782,z+1.19,7.92,glfar[1])
 for j in range(8):
    a=pt(cos(j*pi/4),sin(j*pi/4),0)
    bar(stonefar[3],q+a*6.17+Z*104.,q+a*6.17+Z*141.,.37)
 tube(139.,144.,4.41,stonefar[3],9.95)
 tube(143.98,162.21,9.941,glfar[0])
 for z in [144.,148.3,152.5,156.67,161.23]:
    tube(z,z+1.23,10.26,stonefar[3])
 tube(162.23,165.07,9.22,stonefar[4])
 tube(165.05,168.19,7.32,topfar[4])
 tube(168.,173.31,5.17,stonefar[1])
 tube(172.7,177.0,3.07,topfar[1],2.13)
 tube(176.9,189.,.714,stonefar[0],.264)
 flush()
sightline()
