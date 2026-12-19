"""Evidence-inspired winter plane trees for the Victoria Embankment context."""
import math,random
from collections import defaultdict
def tree(B,x,y,z,r,h,seed):
    q=random.Random(seed)
    slant=q.uniform(-.49,.49),q.uniform(-.42,.42)
    def off(pt,theta,span,dz):return(pt[0]+math.cos(theta)*span,pt[1]+math.sin(theta)*span,pt[2]+dz)
    t0=(x,y,z); t1=(x+slant[0]*.55,y+slant[1]*.55,z+h*.28)
    t2=(x+slant[0],y+slant[1],z+h*.54)
    B.rod('bark',t0,t1,h*.036,10,h*.025)
    B.rod('bark',t1,t2,h*.025,10,h*.017)
    for j in range(6):
        az=j*2.39996+q.uniform(-.2,.2)
        crown=(j//2)*.04
        a=off(t2,az,r*q.uniform(.22,.42),h*q.uniform(.13,.24))
        b=off(a,az+q.uniform(-.4,.4),r*q.uniform(.39,.68),h*q.uniform(.08,.16))
        B.rod('bark',t2,a,h*.012,8,h*.0068)
        B.rod('bark',a,b,h*.0068,7,h*.0030)
        for k in range(5):
            twist=az+q.uniform(-.95,.95)+(k%2*2-1)*.48
            p=off(b,twist,r*q.uniform(.27,.60),h*q.uniform(.025,.13))
            B.rod('bark',b,p,h*.0035,6,h*.0012)
            for l in range(3):
                e=off(p,twist+(l-1)*.65,r*q.uniform(.12,.26),h*q.uniform(-.004,.055))
                B.rod('bark',p,e,h*.00135,5,h*.00042)
                # Uneven remaining leaf bunches, thousands of actual small silhouettes,
                # rather than a row of identical smooth green spheres.
                if q.random()<.62:
                    count=q.randrange(3,13)
                    for _ in range(count):
                        a1=off(e,q.random()*math.tau,r*q.random()*.29,h*q.uniform(-.028,.028))
                        B.geo(q.choices(('leaf','leaf_dark','leaf_gold'),(4,7,3))[0],a1,r*q.uniform(.047,.115),(1,.79,.70))
