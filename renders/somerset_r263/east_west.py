# East and west wing roofs regenerated on the corrected footprints, using the R262 roof vocabulary.
def wing_roof(sign,outer,inner,z,y0,y1,wi,wo,hin,hout,tower,nst,lskip,vskip,single):
 east=sign>0;name='East' if east else 'West'
 agroup('01 Somerset / '+name+' roof')
 mid=(inner+outer)/2;length=y1-y0;yc=(y0+y1)/2;W=abs(inner-outer)
 valley(pt(mid,yc,z),Y,length,W,.90,tar,False)
 for dx in [inner,outer]:
    block(ash,dx,yc,z+.075,.47,length+.31,.61 if not east else 1.56)
    block(cop,dx,yc,z+.42,.54,length+.47,.16)
 for x,w,m,h in [(inner+sign*(wi*.5+.44),wi,slate,hin),(outer-sign*(wo*.5+.44),wo,slate2,hout)]:
    hip(pt(x,yc,z+.053),Y,length-.63,w,h,m,hiprun=2.07)
    for y in (y0+.35,y1-.35):bar(patina,pt(x-w/2,y,z+.116),pt(x+w/2,y,z+.116),.171)
    for y in steps(y0+4,y1-4,6):
        for side in [-1,1]:bar(cap,pt(x,y,z+h+.093),pt(x+w*.5*side,y,z+.089),.075)
    for dx in (x-w*.5,x+w*.5):block(leadcap,dx,yc,z+.14,.13,length-.5,.13)
 yo=outer-sign*.81
 for y in steps(y0+1.6,y1-1.6,21):
    if abs(y-tower[1])<3.2:continue
    crown_frame(pt(yo,y,z+.32),Y*sign,1.19,1.23,1.18)
 p=pt(tower[0],tower[1],z+1.21)
 box(chalk,p-Z*.29,Y,X,5.93,4.80,2.02)
 bell(p,Y*(-sign),east)
 m0=inner+sign*(wi+.44);m1=outer-sign*(wo+.44)
 wt=abs(m0-m1);xc=(m0+m1)*.5
 valley(pt(xc,yc,z+.11),Y,length-.87,wt-.019,.86,dry)
 for x in (m0+sign*.16,m1-sign*.16):
    block(iron,x,yc,z+.141,.261,length-.77,.085)
    block(leadcap,x+sign*.14,yc,z+.23,.056,length-.77,.091)
 for y in (y0+2.2,y1-2.2):hip(pt(mid,y,z+.14),X,W-.91,3.66,1.93*min(1,W/15.16),slate2,hiprun=1.59)
 agroup('01 Somerset / '+name+' stacks')
 for i in range(nst+1):
    y=y0+5+i*(length-10)/nst
    if i in vskip or abs(y-tower[1])<3.6:continue
    vent(pt(m1-sign*.94 if not single else xc,y,z+.21),Y,rng.uniform(3.52,4.49),rng.choice((4,5,5)),not single,not east)
    if not single and i%3!=1:
        vent(pt(m0+sign*.86,y+rng.uniform(-.28,.28),z+.17),Y,rng.uniform(3.19,4.25),rng.choice((3,4,5)),False,i%3==0)
    bar(cap,pt(m0,y,z+.244),pt(m1,y,z+.244),.42,.186)
 for i,y in enumerate(steps(y0+5,y1-5,nst)):
    if abs(y-tower[1])<4.2:continue
    if i in lskip:
        valley(pt(xc,y,z+.59),Y,4.05,wt*.62,.73,patina)
        block(lead,xc,y,z+.336,wt*.602,4.00,.48)
        continue
    lantern4(pt(xc+rng.uniform(-.15,.15),y,z+.227),Y,3.98,min(4.49,wt*.71),rng.uniform(.87,1.38))
 for y in steps(y0+1,y1-1,6):
    polyrod(iron,pt(outer+sign*.23,y,12.37),pt(outer+sign*.23,y,z+.37),.084)
    block(leadcap,outer+sign*.231,y,z-.35,.29,.34,.595)
 flush()
# East: 11.08 m between eaves instead of 20.73. Pitches narrowed with the same slope.
# Bell turrets keep the R262 rule (inner eave + 3.094) and sit on the centre of each court projection.
TOWER_Y=59.8
wing_roof(1,-7.51,FE+.29,30.0,20.38,100.3,4.2,3.8,2.31*4.2/6.18,2.59*3.8/5.52,(FE+.29+3.094,TOWER_Y),9,(2,6),(),True)
assert 'N11 | roof.008' not in s.objects or active('N11 | roof.008').hide_render   # retired by R262 wing()
wing_roof(-1,-98.32,-83.16,31.25,19.86,99.0,4.9,4.41,2.19,2.36,(-83.16-3.094,TOWER_Y),9,(1,4,7),(2,7),False)
agroup('01 Somerset / Wing ends')
# West outer elevation to the mews, now ending at the north-west passage.
for y in steps(20,99,21):
 for z1 in [14.73,18.51,22.49,26.41,29.4]:
    window(pt(-98.52,y,z1),-Y,1.67,2.37 if z1<29 else 1.32,False,True)
for z1 in (16.94,27.85,30.66):block(ash,-98.54,59.5,z1,.34,79.4,.21)
# North end walls of both wings face the passages to the mews and to King's College.
block(ash,-90.75,99.445,(12.2+31.25)/2,15.5,.31,31.25-12.2)
frontage(pt(-90.82,99.6,12.25),-X,15,19,4)
block(ash,-12.63,100.775,(12.2+30.5)/2,12.5,.35,30.5-12.2)
frontage(pt(-12.63,100.95,12.25),-X,12.5,17.75,3)
# East central projection, mirrored from the west elevation (x -82.1 against -83.3 there).
y0,y1,xp=EPROJ
block(ash,(xp+FE)/2+.1,(y0+y1)/2,(7.98+29.26)/2,FE-xp+.2,y1-y0,29.26-7.98)
frontage(pt(xp,(y0+y1)/2,12.25),-Y,y1-y0,17.0,3)
block(chalk,xp-.12,(y0+y1)/2,29.4,.5,y1-y0+.3,.28)
for zz,h in [(29.54,.12)]:block(cop,xp-.1,(y0+y1)/2,zz+h/2,.6,y1-y0+.5,h)
flush()
