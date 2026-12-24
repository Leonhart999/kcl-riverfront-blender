# Temple station platforms, bankside, moorings, upper levels of the glass buildings
con=ctx('OSM footprints and inferred façades / concrete')
ensure(con)
def rf(obj,i):return verts(obj,obj.data.polygons[i])
def feature(arr,sz=.0):
 # use the edge of greatest width for local asset orientation, retaining deck level
 c=avg(arr);a=max([q-p for p,q in zip(arr,arr[1:]+arr[:1])],key=lambda v:v.length).normalized()
 b=Z.cross(a)
 return c+Z*sz,a,b,*[max(v.dot(d) for v in arr)-min(v.dot(d) for v in arr) for d in (a,b)]
def edge(m,p,q,w,h,zoff=0):bar(m,p+Z*zoff,q+Z*zoff,w,h)
def handrail(p,q,height=.98,gap=2.37,deep=False):
 a=along(p,q);b=Z.cross(a).normalized()
 n=max(1,round((p-q).length/gap))
 for dz,th in [(.43,.045),(.7,.047),(1,.075)]:
    edge(rail,p,q,th,th,dz*height)
 for j in range(n+1):
    k=p.lerp(q,j/n)
    bar(rail,k,k+Z*height,.087)
    if deep:
        box(iron,k+Z*.129,a,b,.165,.17,.259)
        if j<n:
            for i in range(1,6):
                u=p.lerp(q,(j+i/6)/n)
                bar(iron,u+Z*.13,u+Z*height,.036)
grass=[solid('Winter garden '+str(j),v) for j,v in enumerate([(.085,.089,.046),(.043,.062,.032),(.178,.128,.056),(.058,.074,.045),(.116,.119,.053)])]
def shrub(c,r,h,dense=1):
 # Draw an uneven branch crown and loose sprays in a tight volume
 for j in range(int(13*dense)):
    d=tau*rng.random();a=pt(cos(d),sin(d),0);b=Z.cross(a)
    sc=rng.random()**.5;u=c+a*(r*sc*.86)+Z*(h*(.97-sc*.36)*rng.uniform(.78,1.13))
    w=r*rng.uniform(.29,.56)
    low=u-Z*h*.54;hi=u+Z*h*.236;v=u-Z*h*.108
    vs=[low,hi]+[v+(a*cos(t*tau/5)+b*sin(t*tau/5))*w*rng.uniform(.65,1.21)+Z*rng.uniform(-.084,.074)for t in range(5)]
    putface(rng.choice(grass),vs,[(0,(k+1)%5+2,k+2)for k in range(5)]+[(1,k+2,(k+1)%5+2)for k in range(5)])
def boxgarden(c,a,l,w,h=.52,m=ash):
 b=Z.cross(a)
 box(m,c+Z*h*.5,a,b,l,w,h)
 boxring(cop,c+Z*h,a,l+.04,w+.05,.103,.153)
 box(grout,c+Z*h,a,b,l-.125,w-.128,.057)
 for i in steps(-l*.45,l*.45,max(1,round(l/(w*.6)))):
    shrub(c+a*i+Z*h,w*.426,rng.uniform(.53,.95))
def plaza():
 agroup('06 River / Temple terrace and east pavilion')
 # Two heights, joined by six bays of steps. No second skin over the concrete.
 a1=rf(con,3984);a2=rf(con,4016)
 assert abs(a1[0].z-7.602)<.01 and abs(a2[0].z-8.202)<.01
 for k0 in [3984,3986,3992,3998,4004,4016,4018]:assign(con,con.data.polygons[k0],terraceMat)
 for k0 in [3982,4013,4014,4015,4010,4011,4012]:assign(con,con.data.polygons[k0],limestone)
 for j,k in [(4,5),(3,4),(2,3)]:
    p=a1[j];q=a1[k]
    a=along(p,q);b=Z.cross(a)
    if j==2:b=-b
    for dist,w,m in [(1.47,.47,flags),(1.91,.099,channel),(2.04,.079,cop)]:
        edge(m,p+b*dist,q+b*dist,w,.06,.007)
 for i in [j for j in range(11) if j!=4]:
    p=a2[i];q=a2[i+1]
    if i<2 or i>=5:
        edge(ash,p,q,.416,.55,.1)
        edge(cop,p,q,.518,.141,.409)
        handrail(p+Z*.473,q+Z*.473,.65,1.83,True)
 # close the east side omitted from OSM. Use a recessed station opening, dark glazed infill and rounded end piers.
 for k0 in [5,6,7,8]:
    p=a2[k0];q=a2[k0+1]
    a=along(p,q);b=Z.cross(a);L=(p-q).length
    for dz,d,w,m in [(-.23,.55,.48,cop),(-.62,.25,.369,ash),(-.819,.124,.435,limestone),(-.92,.098,.381,leadcap)]:
        edge(m,p,q,w,d,dz)
    if k0 in (6,7):
        cc=(p+q)/2+b*.99
        box(iron,cc-Z*2.59,a,b,L+.3,.291,3.53)
        for t in steps(-L/2,L/2,max(2,round(L/1.52))):
            box(blue2,cc+a*t-b*.19-Z*2.53,a,b,1.291,.113,3.17)
            box(patina,cc+a*t-b*.251-Z*1.84,a,b,1.31,.055,.088)
        for v in [p,q]:
            box(ash,v-Z*2.62+b*.47,a,b,.694,1.61,3.72)
        edge(ash,up(p,3.61),up(q,3.61),2.25,.451)
        edge(flags,up(p-b*1.2,3.51),up(q-b*1.2,3.51),.73,.39)
        edge(flags,up(p-b*1.88,3.326),up(q-b*1.88,3.326),.78,.45)
    else:
        box(ash,(p+q)*.5+b*.308-Z*2.93,a,b,L,.716,4.33)
        for t in steps(-L/2,L/2,round(L/.944)):
            box(leadcap,(p+q)*.5+a*t-b*.06-Z*1.907,a,b,.047,.059,1.73)
    for j in range(2):
        v=p.lerp(q,j/2)
        box(cop,v-Z*2.3,a,b,.78,.86,4.6)
        box(ash,v-Z*4.37,a,b,.873,.96,1.11)
        box(chalk,v-Z*.86,a,b,.89,.94,.32)
        box(chalk,v+Z*.41,a,b,.592,.632,.76)
        box(cop,v+Z*.84,a,b,.667,.713,.152)
 # Join the two surveyed grades with a shallow stone flight and end-cheeks.
 p=a2[0];q=a2[-1];a=along(p,q);b=Z.cross(a)
 assert b.x<0
 for step in range(4):
    c=(p+q)*.5+b*(step*.44+.21)-Z*(step*.15+.076)
    box(flags,c,a,b,18.56,.464,.172)
    box(cop,c+b*.216+Z*.063,a,b,18.56,.066,.052)
 for k in (-1,1):
    c=(p+q)*.5+a*k*9.781+b*.69-Z*.11
    box(ash,c,a,b,.98,2.11,1.18)
    box(cop,c+Z*.62,a,b,1.11,2.26,.134)
 # Stone stripe and central open paved promenade. Planters kept to edges, clear of the stair.
 east=pt(1,-.19,0).normalized();north=Z.cross(east)
 for j in range(9):
    t=(j+.5)/9
    p=pt(89.79,-28.68,7.622).lerp(pt(150.11,-40.41,7.622),t)
    q=pt(90.40,-15.46,7.622).lerp(pt(152.94,-21.041,7.622),t)
    edge(cop,p+north*1.12,q-north*.75,.221,.045)
    edge(grout,p+north*1.16+east*.236,q-north*.76+east*.236,.077,.042)
    if j not in (1,4,8):
        boxgarden(q-north*2.666,east,4.72 if j%2 else 3.33,1.644,.592,limestone)
        bench(q-north*4.21,east,3.15)
        bench(p+north*2.63,east,3.63)
    if j in (0,3,7):
        boxgarden(p+north*4.52,east,4.22,1.39,.45,cop)
 for x,y in [(159.49,-23.5),(166.03,-24.04),(165.27,-40.46),(159.3,-39.25)]:
    boxgarden(pt(x,y,8.221),east,4.69,1.48,.64)
    bench(pt(x,y,8.22)+north*(-1.49 if y>-30 else 1.49),east,3.)
 for u in (-6.,-3.,0,3.,6.):
    c=pt(163.68,-32.19,8.21)+east*u
    edge(cop,c-north*7.51,c+north*7.51,.18,.046)
 for m in (-1,1):
    e=pt(162.4,-32.7,8.23)+north*m*3.14
    box(leadcap,e+Z*.132,east,north,4.13,1.34,.22)
    for j in range(6):box(blue,e+Z*.267+east*(j-2.5)*.668,east,north,.587,1.21,.115)
 people([(94,-22,7.626),(95.1,-21.6,7.626),(103,-28.5,7.63),(109,-24.3,7.63),(110.2,-24.56,7.63),(122.4,-30.9,7.63),(134,-32,7.625),(134.49,-31.2,7.63),(147,-28.21,7.63),(161,-34.55,8.227),(166,-30.68,8.226),(167,-31,8.225)])
 # End of Upper Temple Place. Retain R69 stair and its lower landing.
 topface(setts,[pt(x,y,z) for x,y,z in [(172.37,-45.64,3.244),(200,-53.1,3.168),(231.81,-63.32,3.15),(232.34,-32.1,3.268),(203.11,-25.21,3.266),(178.16,-22.91,3.291),(174.09,-22.03,3.254)]])
 for h in (0,1):
    p=pt(173.21,-43.24+h*2.99,3.283);q=pt(230.84,-58.39+h*3.01,3.22)
    edge(ash,p,q,.391,.147)
    edge(channel,p+Y*.44,q+Y*.44,.132,.081)
 for x,y,z in [(178.3,-40.86,3.28),(189.02,-43.19,3.25),(200.6,-46.06,3.25),(217.4,-50.1,3.234)]:
    boxgarden(pt(x,y,z),east,6.21,2.166,.54)
    bench(pt(x,y,z)+north*1.95,east,3.57)
 people([(180.61,-33.7,3.295),(184,-32.92,3.3),(191.54,-39.1,3.28),(191.03,-38.25,3.28),(204.2,-42.04,3.23)])
 stats['station infill bays']+=4
 flush()
plaza()

# Dormant plane trees. Keep winter branch structure and fine muted seed heads.
def plane_stock():
 out=[]
 for index in range(4):
    me=D.meshes['R261 | Plane %02d'%index].copy()
    me.name='R262 | Pollard %02d'%index
    for i,m in enumerate(me.materials):
        if m and 'Canopy' in m.name:
            v=[(.116,.089,.051),(.151,.105,.047),(.106,.094,.037),(.068,.072,.039),(.085,.069,.046),(.196,.114,.043),(.051,.063,.043)][int(m.name[-1])]
            me.materials[i]=solid('Ochre leaves '+str(index)+'-'+str(i),v,.74)
    bm=bmesh.new();bm.from_mesh(me)
    toss=[]
    for f in bm.faces:
        if f.material_index>0 and rng.random()<( .875 if index<2 else .61):toss.append(f)
    bmesh.ops.delete(bm,geom=toss,context='FACES')
    bm.to_mesh(me);bm.free();me.update()
    out.append(me)
 return out
plantmesh=plane_stock()
def plant(c,k,near=False):
 me=rng.choice(plantmesh[:2] if near else plantmesh[2:])
 o=attach(D.objects.new('R262 | Late autumn plane',me));o.location=c
 o.rotation_euler.z=rng.uniform(0,tau)
 o.scale=(k*rng.uniform(.81,1.12),k*rng.uniform(.89,1.11),k*rng.uniform(.94,1.08))
 stats['trees']+=1
def hedge():
 agroup('06 River / Plane trees along the bank')
 # Add three-dimensional fine branches to the existing, pollarded trunks, leaving the façade legible.
 grates=ctx('Treed Embankment / iron')
 bark=ctx('Treed Embankment / bark')
 v=meshverts(bark)
 centers=[]
 for f in grates.data.polygons:
    vs=verts(grates,f)
    if f.normal.z<.75:continue
    q=avg(vs)
    if q.x<-176 or q.x>226 or q.y>-29:continue
    if any((q-j).length<2 for j in centers):continue
    centers.append(q)
 for i,q in enumerate(sorted(centers,key=lambda a:a.x)):
    nodes=v[(np.linalg.norm(v[:,:2]-np.array(q[:2]),axis=1)<5.88)&(v[:,2]>q.z+4.64)]
    if len(nodes)<24:continue
    # Do not fill in the central portico axis.
    if 22<q.x<71:count=0
    elif -76<q.x<-37 or -12<q.x<6:count=24
    elif q.x>70:count=143
    else:count=53
    for j in range(count):
        root=Vector(nodes[rng.randint(0,len(nodes)-1)])
        a=pt(*[rng.uniform(-1.1,1.1) for _ in range(2)],rng.uniform(.27,1.12))
        end=root+a*.87;bar(brown,root,end,.037)
        for k0 in range(3):
            t=pt(rng.uniform(-.61,.61),rng.uniform(-.61,.61),rng.uniform(.21,.63))
            tip=end+t
            bar(brown,end,tip,.021)
            if rng.random()>.75:continue
            for k1 in range(rng.choice([5,8,15])):
                at=tip+pt(*[rng.uniform(-.35,.35)for kk in range(3)])
                u=rng.random()*tau;y=pt(cos(u),sin(u),rng.uniform(-.69,.69))*.067
                b=Z.cross(y)+Z*rng.uniform(.045,.133)
                face(rng.choice(grass),[at+y,at+b*.86+y*.5,at-y*.48+b*.76,at-y,at-b-y*.36,at-b*.66+y*.37])
    stats['existing trees dressed']+=1
 # Interrupted groups on the landward side, avoiding public stairs, bus lanes and traffic islands.
 for x,y,z,k in [(-111,-15.8,3.42,1.12),(-82.1,-15.98,3.46,.84),(-26.33,-17,3.51,.93),(12.31,-18.32,3.52,.81),(35.23,-21.38,3.49,.84),(52.7,-24.93,3.49,.98),(63.85,-26.81,3.47,.95),(81.44,-29.8,3.41,1.15),
 (178.78,-41.02,3.81,.85),(189.4,-43.2,3.77,1.12),(201.87,-46.5,3.75,1.10),(216.88,-50.1,3.73,1.24),
 (187.24,-28.31,3.3,.77),(198.2,-30.41,3.3,.886),(221.23,-35.91,3.32,.94),(228.6,-37.66,3.32,1.26)]:
    q=pt(x,y,z)
    if x<173:boxring(rail,q+Z*.046,X,1.62,1.82,.103,.145)
    plant(q,k,True)
 flush()
hedge()
def bankstone():
 # Intertidal stains on the existing individually modelled blocks. Avoid the broad specular strip.
 mats=[]
 for kind,lo,hi in [('Granite',(.086,.076,.057),(.251,.206,.156)),('Limestone',(.119,.102,.074),(.329,.252,.182)),('Tidal',(.055,.054,.037),(.167,.133,.087))]:
    m=solid('Embankment | '+kind,lo,.78)
    t=Shader(m);p=t.new('NewGeometry').outputs['Position'];x,y,z=t.split(p)
    grains=t.noise(p,5.67,3)
    blocks=t.noise(t.combine(t.math('FLOOR',x),y,t.math('FLOOR',t.mul(z,1.77))),1.0,2)
    broad=t.noise(t.combine(x,y,t.mul(z,.36)),.62,4)
    value=t.add(t.mul(blocks,.56),t.add(t.mul(broad,.25),t.mul(grains,.19)))
    albedo=t.mix(t.span(value,.27,.736,0,1),lo,hi)
    water=t.span(t.add(z,t.mul(broad,-1.55)),.0,1.54,1,0)
    t.set(0,t.mix(water,albedo,t.vec('MULTIPLY',albedo,(.394,.466,.371))))
    t.set('Roughness',t.add(.864,t.mul(water,-.361)))
    t.set('Specular IOR Level',.21);t.bump(grains,.37,.047)
    mats.append(m)
 for i,name in enumerate(['granite','stone','quay']):
    o=ctx('Civil engineering / '+name);ensure(o)
    v=meshverts(o)
    for f in o.data.polygons:
        p=v[f.vertices[0]]
        if -222<p[0]<245 and p[1]<-44 and p[2]<4.06:
            assign(o,f,mats[i])
            stats['repointed wall faces']+=1
bankstone()

def marinas():
 agroup('07 Pier / Passenger launches & service barges')
 hull=ctx('04 River | launches and ships');dock=ctx('04 River | pontoons')
 ensure(hull);ensure(dock)
 shell=[texture(None,n,l,h,1.8,.48,.23) for n,l,h in [('Boat | enamel',(.32,.35,.321),(.55,.561,.499)),('Boat | petrol',(.018,.066,.084),(.057,.147,.173)),('Boat | oxide',(.17,.038,.019),(.342,.087,.039)),('Boat | zinc',(.105,.135,.15),(.249,.282,.301))]]
 lineorange=solid('Life ring',(.61,.127,.022),.61)
 seat=solid('Marine teak',(.203,.106,.052),.56)
 lifeline=solid('Hemp line',(.216,.17,.096),.86)
 for j,(idx,length,beam,typ) in enumerate([(466,18.91,6.25,3),(532,19.91,7.28,0),(499,20.81,6.34,1),(565,29.5,7.31,2),(167,26.23,6.54,3),(97,38.98,6.35,0)]):
    c,a,b,l,w=feature(rf(hull,idx));a=a if a.x>0 else -a;b=Z.cross(a)
    boat=ctx('CityLife | BargeDressing %02d'%j)
    ensure(boat)
    def local(u,v,z):return up(c+a*u+b*v,z)
    def body(m,u,v,z,x,y,h):box(m,local(u,v,z),a,b,x,y,h)
    # Preserve hull, fairleads, rub strakes and original seating. Refinish the two overlapping generations.
    for o in [boat,hull]:
        for f in o.data.polygons:
            p=o.matrix_world@f.center
            if abs((p-c).dot(a))>l*.54 or abs((p-c).dot(b))>beam*.55 or p.z<1.83:continue
            if 2.455<p.z<2.902 and f.area>1.:
                assign(o,f,shell[typ])
            elif p.z>3.64 and f.area>1.12:
                assign(o,f,shell[[1,3,0,3,0,3][j]])
    if j==5:
        # Glazing and lookout deck on the two-storey vessel.
        for k0 in (-1,1):
            handrail(local(-9.,k0*1.88,4.41),local(8.94,k0*1.88,4.41),.815,1.7)
            body(blue2,0,k0*2.19,3.63,18.54,.105,.676)
            for u in steps(-9.31,9.31,13):body(shell[0],u,k0*2.24,3.616,.083,.081,.75)
        for u in (-6.9,-5.42,-3.94,-2.46,1.85,3.32):
            for v in (-1.06,1.06):body(seat,u,v,4.63,.47,1.28,.44)
        body(leadcap,-.4,0,4.54,2.18,2.6,.41)
        body(blue,-.4,0,4.78,1.85,2.41,.093)
    else:
        # Separate hatch groups, vents or canvas covers.
        L=length*.35;u=-length*.111
        if j in (0,4):
            body(shell[0],u,0,3.0,L,beam*.42,.39)
            for i in steps(-L*.46,L*.46,5):body(blue,u+i,0,3.237,L*.142,beam*.37,.085)
        if j in (2,3):
            body(iron,u,0,2.89,L,beam*.56,.13)
            for v in [-1.22,1.22]:body(shell[0],u,v,3.181,L,.197,.57)
            for i in steps(-L*.46,L*.46,6):
                body(brown,u+i,0,3.187,.42,2.35,.35)
                if j==2:body(shell[0],u+i,0,3.974,.096,3.61,.123)
            if j==2:
                for s1 in (-1,1):body(iron,u+s1*L*.443,0,3.44,.122,.122,1.084)
                body(shell[0],u,0,4.08,L+.17,3.66,.149)
        if j==1:
            for v in [-1.27,1.27]:
                for du in [-1.56,1.12]:body(lead,u+du,v,2.922,2.15,1.09,.217)
            body(shell[1],u,0,3.,4.72,.96,.48)
    for sg in [-1,1]:
        handrail(local(-l*.47,sg*w*.487,2.836),local(l*.472,sg*w*.487,2.836),.64,1.96)
        for i in steps(-l*.54,l*.54,max(4,round(length/3.46))):
            p=local(i,sg*(beam*.485),.439);q=p+b*(sg*.19)+Z*.719
            polyrod(iron,p,q,.193,8)
            polyrod(lifeline,q,q+Z*.32,.038,6)
    mast=local(length*(.184 if j!=5 else .206),0,4.42 if j==5 else 4.344)
    if j!=1:
        ht=[1.05,1.,.93,2.1,1.89,2.94][j]
        polyrod(patina,mast,mast+Z*ht,.067,7,.043)
        bar(shell[0],mast+Z*ht*.8-b*.65,mast+Z*ht*.8+b*.65,.095)
        polyrod(iron,mast+b*.51+Z*ht*.8,mast+b*.51+Z*(ht+.43),.034,6)
        body(lineorange,length*.174,-w*.28,4.44,.57,.42,.15)
    stats['refitted vessels']+=1
 # Grain and plank spacing run with the existing quay, retaining the original shore hinge.
 deck=solid('Pontoon | pressure-treated larch',(.153,.076,.037),.65)
 t=Shader(deck);p=t.new('NewGeometry').outputs['Position'];x,y,z=t.split(p)
 alongx=t.add(x,t.mul(y,-.129));board=t.math('FRACT',t.mul(alongx,3.83))
 seam=t.span(board,.019,.069,0,1)
 grain=t.noise(t.combine(t.mul(alongx,6.2),t.mul(y,.52),z),1.,3)
 color=t.mix(t.span(grain,.29,.69,0,1),(.107,.063,.036),(.31,.199,.103))
 t.set(0,t.mix(seam,(.024,.026,.025),color));t.bump(seam,.36,.022)
 for f in dock.data.polygons:
    c=dock.matrix_world@f.center
    if -30<c.x<112 and -95<c.y<-55 and f.material_index==1:assign(dock,f,deck)
 agroup('07 Pier / Floating walks, ladders and hawsers')
 for x,y,u,v in [(-21.87,-74.23,-3.25,-75.79),(-22.21,-79.48,12.71,-82.31),(2.44,-76.21,31.96,-77.74),(45.57,-84.58,74.93,-88.52),(46.14,-77.75,68.92,-81.12),(69.27,-81.24,81.36,-65.79),(71.58,-81.46,82.89,-66.85),(81.34,-65.84,94.64,-74.67),(85.5,-65.45,100.44,-75.86),(93.81,-80.84,102.6,-82.12),(102.71,-82.08,108.16,-83.01)]:
    p=pt(x,y,1.603);q=pt(u,v,1.603);a=along(p,q);b=Z.cross(a)
    edge(rail,p,q,.281,.273,-.122)
    edge(seat,p,q,.307,.068,.047)
    L=(p-q).length
    if min(y,v)>-82.1 and x>=69:
        handrail(p,q,1.094,2.161)
        for i in range(round(L/2)):bar(ash,p.lerp(q,(i+.08)/round(L/2))+Z*.154,p.lerp(q,(i+.88)/round(L/2))+Z*1.07,.055)
    else:
        for j in range(int(L/5.8)):
            handrail(p+a*(j*5.8),p+a*(j*5.8+3.54),.841,1.57)
    for j in range(max(2,round(L/8))):
        r=p.lerp(q,(j+.23)/max(2,round(L/8)))
        polyrod(rail,r-Z*1.91,r+Z*.65,.18,10)
        polyrod(shell[0],r+Z*.5,r+Z*.64,.181,10)
        edge(iron,r,r+Z*.23,.5,.21)
 for x,y,u,v in [(-20,-74.61,-19,-72.15),(-5.96,-75.82,-6.45,-72.12),(2.31,-81.21,-4.05,-81.67),(14.3,-81.56,8.3,-83.16),(26.03,-82.32,33.5,-83.32),(47.03,-77.94,45.84,-76.8),(67.91,-81.2,68.64,-80.12),(85.7,-80.36,81.2,-82.24),(104.32,-82.81,111.62,-88.29)]:
    p=pt(x,y,1.71);q=pt(u,v,1.44);r=(p+q)*.5-Z*.37
    polyrod(lifeline,p,r,.061,6);polyrod(lifeline,r,q,.062,6)
 for x,y in [(-13.57,-76.9),(15.81,-78.29),(51.41,-80.45),(66.38,-84.36),(96.92,-78.64)]:
    block(shell[1],x,y,2.01,1.515,.847,.886)
    block(leadcap,x,y,2.51,1.641,.945,.149)
    block(lineorange,x+.37,y-.45,2.16,.382,.142,.446)
 people([(7.8,-78.5,1.595),(8.7,-78.56,1.595),(60,-82.496,1.59),(62.45,-83,1.593),(72,-79.71,1.596)])
 flush()
marinas()

def mechanical(c,a,l,w,h,m=leadcap,units=2,glaze=False):
 b=Z.cross(a)
 box(rail,c+Z*.16,a,b,l+.24,w+.24,.33)
 box(m,c+Z*((h+.25)*.5),a,b,l,w,h-.25)
 box(patina,c+Z*h,a,b,l+.355,w+.31,.177)
 boxring(iron,c+Z*(h+.113),a,l+.05,w+.068,.125,.075)
 for i in [-1,1]:
    p=c+b*(w*.5+.03)*i
    box(blue if glaze else rail,p+Z*(h*.5+.12),a,b,l-.49,.131,h-.713)
    if glaze:
        for v in steps(-l*.48,l*.48,max(3,round(l/1.33))):box(m,p+a*v+Z*(h*.5+.12),a,b,.107,.255,h-.624)
    else:
        for z in steps(.57,h-.197,max(3,int(h/.22))):box(m,p+Z*z,a,b,l-.35,.263,.075)
 if units and not glaze:
    r=min(.838,l/units*.374,w*.32)
    for u in steps(-l*.46,l*.46,units):
        t=c+a*u+Z*(h+.088)
        polyrod(leadcap,t,t+Z*.194,r,12)
        polyrod(iron,t+Z*.195,t+Z*.236,r*.81,12)
        for v in [a,b]:bar(patina,t-v*r*.91+Z*.26,t+v*r*.91+Z*.26,.07)
 stats['mechanical enclosures']+=1
def modern():
 warmgrey=texture(None,'Portland aggregate | core',(.213,.193,.163),(.345,.317,.281),.218,.68,.01)
 weather=texture(None,'Weathering steel | louvres',(.114,.053,.027),(.238,.105,.051),.7,.568,.26)
 glassmetal=texture(None,'Silver anodised window screen',(.222,.219,.217),(.411,.392,.35),1.8,.44,.43)
 podium=texture(None,'Roof membrane | rain pools',(.128,.129,.125),(.235,.229,.217),.37,.57,.13)
 agroup('08 Upper Temple / Stepped glass pavilions')
 roof=ctx('OSM footprints and inferred façades / river180_roof')
 ensure(roof)
 for k in [0,1,2,3,4]:
    c,a,b,l,w=feature(rf(roof,k))
    if a.y<0:a=-a;b=-b
    assign(roof,roof.data.polygons[k],podium)
    boxring(leadcap,c+Z*.136,a,l-.19,w-.19,.302,.245)
    boxring(glassmetal,c+Z*.311,a,l-.16,w-.16,.137,.285)
    boxring(rail,c+Z*.492,a,l-1.03,w-1.03,.067,.072)
    for j in (-1,1):
        for d in steps(-l*.49,l*.49,round(l/1.09)):
            box(leadcap,c+a*d+b*w*.263*j+Z*.041,a,b,.051,w*.451,.073)
    mechanical(c+a*l*.193+b*w*.084,a,l*.33,w*.35,1.16 if k<2 else 1.44,glassmetal,3)
    if k!=4:boxgarden(c-a*l*.218-b*w*.344,a,l*.351,w*.112,.44,leadcap)
    if k%2==1:lantern4(c-a*l*.267+b*w*.08+Z*.049,a,l*.223,w*.289,.705,greyglass)
    else:
        for j in [-1,1]:
            t=c-a*l*.23+b*w*(.1+j*.103)
            box(leadcap,t+Z*.17,a,b,l*.294,w*.147,.32)
            for m in range(4):box(blue2,t+Z*.368+a*(m-1.5)*l*.068,a,b,l*.061,w*.14,.073)
 # Ledge planting as short groups, keeping the reflection and bronze mullions intact.
 for i in [6,7,8,9,10,12,13,14]:
    arr=rf(roof,i)
    if len(arr)!=4:continue
    c,a,b,l,w=feature(arr)
    for j in [-1,1]:
        if (i+j)%4==1:continue
        boxgarden(c+a*l*j*.29,a,l*.21,min(1.45,w*.43),.49,rail)
 # Break up a small plain roof in front of the west block.
 c=pt(72.47,23.54,30.379);a=pt(.048,.999,0).normalized();b=Z.cross(a)
 assign(con,con.data.polygons[2023],podium)
 boxring(ash,c+Z*.182,a,39.9,15.45,.44,.31)
 mechanical(c+a*7.88+b*2.13,a,12.3,5.34,2.65,glassmetal,4)
 mechanical(c-a*12.62-b*2.13,a,5.2,2.87,1.6,leadcap,2)
 lantern4(c-a*4.82+b*3.,a,6.29,3.34,1.47)
 for u in [-14.13,-6.31,2.46,10.55]:
    boxgarden(c+a*u-b*6.,a,5.17,1.43,.65)
 flush()
 agroup('08 Upper Temple / Stepped service wings and opening lights')
 # Follow the real U-shaped perimeter and bay spacing. Face-dependent tonal changes, care around the glazed voids.
 for idx,side in [(5494,-1),(8844,1),(11518,0)]:
    arr=rf(con,idx)
    if side:
        c,a,b,l,w=feature(arr)
        if a.y<0:a=-a;b=-b
    else:
        a=along(arr[0],arr[6]);b=Z.cross(a);l=(arr[0]-arr[6]).length;w=15.77;c=avg([arr[0],arr[6],arr[7],arr[8]])
    assign(con,con.data.polygons[idx],podium)
    # Recesses, services, bullnose edge, slatted screens and parapets
    boxring(warmgrey,c+Z*.263,a,l-.11,w-.17,.695,.461)
    boxring(cop,c+Z*.619,a,l+.154,w+.14,.153,.547)
    for dy in [-1,1]:
        box(leadcap,c+b*dy*(w/2-1.26)+Z*.103,a,b,l-1.22,.41,.25)
        box(iron,c+b*dy*(w/2+.173)-Z*.622,a,b,l,.303,.227)
    for u in steps(-l/2+.83,l/2-.83,int(l/2.4)):
        box(leadcap,c+a*u+Z*.033,a,b,.085,w-1.33,.081)
    for j,(w1,dp,H) in enumerate([(l*.215,4.67,3.66),(.149*l,5.42,2.29),(.231*l,6.9,4.77)]):
        u=([- .323,-.021,.282] if side>0 else [-.293,.013,.301])[j]
        hi=H+(.42 if side<0 else -.48 if side>0 else 1.56)
        if side<0 and j==0:hi=2.24
        mechanical(c+a*u*l+b*rng.uniform(-1.55,1.43),a,w1,dp,hi,[weather,glassmetal,ash][(j+side+1)%3],3+j,glaze=j==2)
        if j==1:
            t=c+a*u*l-b*5.367
            lantern4(t,a,l*.18,2.999,1.51,blue)
    if side:
        for j in [-1,1]:
            p=c+a*j*l*.18+b*5.21
            boxgarden(p,a,l*.166,2.33,.686,leadcap)
    # Distinct service cores at floor breaks. Avoid hiding more than a few of the original bays.
    p=c-b*(w/2+.153)
    for j,k in enumerate(([-.281,.121,.368] if side==0 else [-.36,.027,.318] if side>0 else [-.221,.185])):
        u=l*k
        dep=[1.18,1.84,1.38][j]
        height=28.83 if side else 32.18
        root=p+a*u-Z*(height-.71)
        w0=4.362 if j!=1 else 6.362
        box(warmgrey,root+Z*height*.5-b*dep*.435,a,b,w0+.72,dep,height)
        box(blue2,root+Z*(height*.5+.041)-b*dep*.984,a,b,w0,.175,height-.79)
        for z in np.arange(1.35,height-.124,3.374):
            box(glassmetal,root+Z*z-b*dep,a,b,w0+.141,.266,.258)
        for v in steps(-w0*.56,w0*.56,5):
            box(weather if j==0 else glassmetal,root+Z*(height*.5+.262)+a*v-b*(dep+.125),a,b,.147,.367,height-.42)
        box(cop,root+Z*(height+.093)-b*dep*.3,a,b,w0+1.05,dep*1.88,.28)
        stats['curtain wall breaks']+=1
    for u in [-.445,-.318,-.184,.135,.282,.447]:
        box(warmgrey,p+a*l*u-Z*13.71,a,b,.47,.718,27.731)
    for u in [-.312,.238]:
        for z in [-4.01,-13.987,-24.123]:
            box(leadcap,p+a*l*u+Z*z,a,b,l*.252,.973,.241)
    if side:
        v=c-a*(l*.501)
        box(leadcap,v-a*.28-Z*.58,b,-a,w+.32,.69,.483)
        for j in [-1,1]:
            box(warmgrey,v+b*j*w*.412-Z*14.97,b,-a,1.423,1.233,30.2)
            box(weather,v+b*j*w*.412-a*.68-Z*14.97,b,-a,.453,.299,30.22)
 flush()
modern()
