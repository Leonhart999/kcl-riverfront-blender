# Doorcases at the area bridges. The bridges reach the wing faces, but the R262 frontages behind them are blank walls or
# windows (door scan in check.py), so each bridge gets a plain stone doorcase with a dark panelled door and a fanlight.
# The face depth is measured by rays from the bridge end, so the case sits on the real wall and fills any recess behind it.
import bpy
dg=bpy.context.evaluated_depsgraph_get()
def skip(o):return o.hide_render or 'Passerby' in o.name or 'Ped ' in o.name or o.name.startswith('R263 | 05 Fountain Court')
def depth(o,a,dist=4.):
 p=Vector(o)
 for _ in range(6):
    r,loc,nrm,i,ob,M=s.ray_cast(dg,p,a,distance=dist)
    if not r:return None,None
    if skip(ob):p=loc+a*.01;continue
    return (loc-Vector(o)).length,ob.name
 return None,None
agroup('05 Fountain Court / Area doors')
made=[]
for P,Q,w in list(bridges):
 a=Vector((Q[0]-P[0],Q[1]-P[1],0.)).normalized();n=Vector((-a.y,a.x,0.));q=Vector((Q[0],Q[1],0.))
 o0=lambda u,dz:q-a*1.0+n*u+Vector((0,0,ZC+dz))
 hi=[depth(o0(u,dz),a) for u in (-.8,-.4,0.,.4,.8) for dz in (1.2,1.8,2.4)]
 lo=[depth(o0(u,dz),a) for u in (-.8,0.,.8) for dz in (.05,.2,.35,.5)]
 hn=hi[7][1] or ''
 if 'Portico' in hn:continue          # the portico centre arch is already a door
 dh=[d-1.0 for d,_ in hi if d is not None];dl=[d-1.0 for d,_ in lo if d is not None]
 assert len(dh)>=12 and len(dl)>=9,(P,Q,len(dh),len(dl))
 fh=float(np.median(dh));fl=min(dl)
 assert -1.<fh<1.2 and -1.<fl<1.2,(P,Q,fh,fl)
 f0=min(fl,fh,0.)-.1;f1=fh+.06
 def b(m,u0,u1,o_0,o_1,z0,z1):wb(m,q,a,n,u0,u1,o_0,o_1,ZC+z0,ZC+z1)
 b(cop,f0-.25,f1,-.98,.98,-.02,.12)                      # threshold step over the bridge end
 for j in (-1,1):b(ash,f0,f1,*sorted((j*.8,j*1.1)),.12,3.3)   # jambs
 b(ash,f0+.18,f1,-.8,.8,2.82,3.3)                        # head behind the fanlight
 b(cop,f0-.08,f1,-1.22,1.22,3.3,3.48)                    # lintel
 b(chalk,f0-.15,f1,-1.3,1.3,3.48,3.6)                    # cornice
 b(greyglass,f0+.16,f0+.18,-.74,.74,2.86,3.26)           # fanlight
 for o in (-.25,.25):b(sash,f0+.14,f0+.16,o-.02,o+.02,2.86,3.26)
 b(black,f0+.18,f1,-.8,.8,.12,2.82)                      # door leaves
 for o in (-.4,.4):
    for z0,z1 in ((.32,1.32),(1.52,2.62)):b(black,f0+.15,f0+.18,o-.3,o+.3,z0,z1)
 b(iron,f0+.14,f0+.18,-.012,.012,.12,2.82)               # meeting stiles
 made.append(dict(bridge=(round(P[0],2),round(P[1],2)),face=hn[:44],face_depth=round(fh,3),front_depth=round(fl,3),case=(round(f0,3),round(f1,3))))
 log('DOOR',made[-1])
note('add','R263 | 05 Fountain Court / Area doors',doors=made)
stats['area doors']=len(made)
assert len(made)==len(bridges)-1,len(made)
