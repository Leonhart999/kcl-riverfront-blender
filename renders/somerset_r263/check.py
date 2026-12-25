# R263 checks inside the build process (blender ... build.py -- test check). Read-only on the scene except for
# viewport visibility, which is set to match render visibility so the depsgraph holds what Cycles sees. Never saved.
# All rays and overlaps run on combined BVH trees built once from the evaluated instances inside the Somerset region:
# 'old' = everything not built by R263 (people excluded), 'new' = R263 objects, 'ppl' = passers-by.
import bpy,json,time
from mathutils import Vector
from mathutils.bvhtree import BVHTree
t1=time.time();T={}
def lap(k):T[k]=round(time.time()-t1,1)
for o in s.objects:
 if o.hide_render and not o.hide_viewport:o.hide_viewport=True
for c in s.collection.children_recursive:
 if c.hide_render and not c.hide_viewport:c.hide_viewport=True
bpy.context.view_layer.update()
dg=bpy.context.evaluated_depsgraph_get()
def person(n):return 'Passerby' in n or 'Ped ' in n
mine=lambda n:n.startswith('R263 |')
sky=lambda n:'cloud' in n.lower() or 'Mist' in n or n.startswith('Pack |')   # same exclusion as R262 probe.py
REG=(-114.,4.,8.,152.)
cache={};parts={'old':[],'new':[],'ppl':[]};skipped=[]
def local(ob):
 if ob.type=='MESH':
    k=ob.data.as_pointer()
    if k in cache:return cache[k]
    me=ob.data;tmp=False
 else:
    k=None;me=ob.to_mesh();tmp=True
 nv=len(me.vertices);V=np.empty(nv*3,np.float32);me.vertices.foreach_get('co',V)
 lt=me.loop_triangles
 if len(lt)==0 and len(me.polygons):
    me.calc_loop_triangles();lt=me.loop_triangles
 Tr=np.empty(len(lt)*3,np.int32);lt.foreach_get('vertices',Tr)
 out=(V.reshape(-1,3).astype(np.float64),Tr.reshape(-1,3))
 if tmp:ob.to_mesh_clear()
 if k is not None:cache[k]=out
 return out
for inst in dg.object_instances:
 ob=inst.object
 if ob.type not in('MESH','CURVE','FONT','SURFACE','META'):continue
 owner=inst.parent if inst.is_instance and inst.parent else ob
 if owner.original.hide_render:continue
 name=(owner.name+' > '+ob.name) if owner is not ob else ob.name
 if sky(name) or sky(owner.name):continue
 M=np.array(inst.matrix_world,np.float64)
 bb=np.array([tuple(c) for c in ob.bound_box],np.float64)@M[:3,:3].T+M[:3,3]
 if bb[:,0].max()<REG[0] or bb[:,0].min()>REG[1] or bb[:,1].max()<REG[2] or bb[:,1].min()>REG[3]:continue
 try:V,Tr=local(ob)
 except Exception as e:skipped.append((name,str(e)[:60]));continue
 if not len(Tr):continue
 W=V@M[:3,:3].T+M[:3,3];P=W[Tr]
 keep=(P[:,:,0].max(1)>=REG[0])&(P[:,:,0].min(1)<=REG[1])&(P[:,:,1].max(1)>=REG[2])&(P[:,:,1].min(1)<=REG[3])
 if not keep.any():continue
 Tk=Tr[keep];used,inv=np.unique(Tk,return_inverse=True)
 g='ppl' if person(name) else 'new' if mine(owner.name) else 'old'
 parts[g].append((name,W[used],inv.reshape(-1,3).astype(np.int64)))
cache.clear()
class Tree:
 def __init__(s_,lst):
    s_.names=[n for n,_,_ in lst];nv=np.cumsum([0]+[len(v) for _,v,_ in lst]);nt=np.cumsum([0]+[len(t) for _,_,t in lst])
    s_.toff=nt;s_.V=np.concatenate([v for _,v,_ in lst]) if lst else np.zeros((0,3))
    s_.T=np.concatenate([t+nv[i] for i,(_,_,t) in enumerate(lst)]) if lst else np.zeros((0,3),np.int64)
    s_.bvh=BVHTree.FromPolygons(s_.V.tolist(),s_.T.tolist(),all_triangles=True) if lst else None
 def obj(s_,i):return s_.names[int(np.searchsorted(s_.toff,i,side='right')-1)]
 def objs(s_,idx):return np.searchsorted(s_.toff,idx,side='right')-1
 def ray(s_,p,d,dist):
    if s_.bvh is None:return None
    loc,nrm,i,dd=s_.bvh.ray_cast(p,d,dist)
    return None if loc is None else (dd,loc,s_.obj(i))
lap('collect')
TO=Tree(parts['old']);lap('tree_old');TN=Tree(parts['new']);TP=Tree(parts['ppl']);lap('trees')
R={'tris':dict(old=len(TO.T),new=len(TN.T),ppl=len(TP.T),objects=dict(old=len(TO.names),new=len(TN.names),ppl=len(TP.names))),'skipped':skipped[:20]}
log('CHECK trees',R['tris'],'skipped',len(skipped),T)
def cast(o,d,dist=300.,people=False):
 p=Vector(o);d=Vector(d).normalized();best=None
 for tr in((TO,TN,TP) if people else (TO,TN)):
    h=tr.ray(p,d,dist)
    if h and (best is None or h[0]<best[0]):best=h
 return (None,None) if best is None else (best[1],best[2])
# 1. Top-down first hit, 0.5 m grid, for holes and the height map.
xs=np.arange(-104.0,-5.6,.5);ys=np.arange(18.0,131.1,.5)
hz=np.full((len(ys),len(xs)),np.nan,np.float32);names={};hid=np.zeros((len(ys),len(xs)),np.int32)
for j,y in enumerate(ys):
 for i,x in enumerate(xs):
    loc,n=cast((x,y,70.),(0,0,-1),100.)
    if loc is None:continue
    hz[j,i]=loc.z;hid[j,i]=names.setdefault(n,len(names)+1)
np.savez_compressed(here/'_work/height_r263.npz',x=xs,y=ys,z=hz,id=hid,names=json.dumps(names))
pit=lambda x,y:(x-X0)**2+(y-99.5)**2<6.3**2 and y<99.75
holes=[(float(xs[i]),float(ys[j]),None if np.isnan(hz[j,i]) else round(float(hz[j,i]),2)) for j in range(len(ys)) for i in range(len(xs))
 if (np.isnan(hz[j,i]) or hz[j,i]<7.6) and not pit(xs[i],ys[j])]
R['holes']=holes[:60];R['hole_count']=len(holes);lap('grid')
log('CHECK holes',len(holes),holes[:12],T['grid'])
# 2. Moat and well floors: anything above the floor that is not ours.
foreign={};low=[]
for x0,x1,y0,y1 in floors:
 for x in np.arange(x0+.6,x1-.59,.4):
    for y in np.arange(y0+.6,y1-.59,.4):
        loc,n=cast((x,y,12.0 if y<YN else 13.0),(0,0,-1),6.)
        if loc is None:low.append((round(x,1),round(y,1)));continue
        if not mine(n) and loc.z>ZF+.02:foreign.setdefault(n,[]).append((round(x,1),round(y,1),round(loc.z,2)))
R['moat_foreign']={k:(len(v),v[:5]) for k,v in foreign.items()};R['moat_no_floor']=low[:20]
log('CHECK moat foreign',{k:len(v) for k,v in foreign.items()},'no floor',len(low))
# 3. Walking lines. Horizontal rays at 1.0 and 1.7 m above the walking surface.
walk=[]
def line_test(label,o,d,dist,expect):
 res=[]
 for dz in (1.0,1.7):
    loc,n=cast((o[0],o[1],o[2]+dz),d,dist)
    res.append(None if loc is None else (round((loc-Vector((o[0],o[1],o[2]+dz))).length,2),n[:50]))
 walk.append(dict(label=label,expect=expect,hits=res));log('WALK',label,res,'expect',expect)
for P,Q,w in bridges:
 a=(Vector((Q[0]-P[0],Q[1]-P[1],0))).normalized();L=(Vector(Q)-Vector(P)).length
 line_test(f'bridge {P}->{Q}',(P[0]-a.x*1.5,P[1]-a.y*1.5,ZC),a,L+3,f'facade at {L+1.5:.2f}')
for x in [X0-4.476,X0,X0+4.476]:line_test(f'arch x{x:.2f}',(x,116.,ZT),(0,1,0),40,'beyond 8.14 (front YR)')
line_test('NW passage',(-82.9,105.,ZT),(-1,0,0),40,'open to the mews at 15.4+')
line_test('NE passage',(-19.3,105.,ZT),(1,0,0),40,'open past -6.38 (12.9)')
for x in [X0-8.8,X0+8.8]:line_test(f'steps x{x:.2f}',(x,93.,ZC),(0,1,0),30,'balustrade at the well, 17.5')
line_test('terrace to centre arch',(X0,101.,ZT),(0,1,0),40,'beyond 23.1')
line_test('west moat along floor',(CW-2.,30.,ZF),(0,1,0),70,'stairs/bridges')
R['walk']=walk
# 3b. Door scan at each bridge end: horizontal rays from 1 m in front of the facade, lateral -5..+5 m.
doors=[]
for P,Q,w in bridges:
 a=Vector((Q[0]-P[0],Q[1]-P[1],0)).normalized();l=Vector((-a.y,a.x,0));us=np.arange(-5.,5.01,.25);zs=(.3,1.2,2.1,2.7)
 D=np.full((len(zs),len(us)),np.nan);nm={}
 for zi,dz in enumerate(zs):
    for ui,u in enumerate(us):
        o=Vector((Q[0],Q[1],ZC+dz))-a*1.0+l*u;loc,n=cast(o,a,8.)
        if loc is not None:D[zi,ui]=(loc-o).length-1.0;nm[n[:40]]=nm.get(n[:40],0)+1
 deep=np.all(np.nan_to_num(D[1:3],nan=9.)>.2,axis=0);runs=[];i=0
 while i<len(us):
    if deep[i]:
        j=i
        while j+1<len(us) and deep[j+1]:j+=1
        runs.append(dict(c=round(float((us[i]+us[j])/2),2),w=round(float(us[j]-us[i]+.25),2),depth=round(float(np.nanmean(np.where(D[:3,i:j+1]>8.5,np.nan,D[:3,i:j+1]))) if np.isfinite(D[:3,i:j+1]).any() else 0.,2)));i=j+1
    else:i+=1
 vz=[];o0=Vector((Q[0],Q[1],0))-a*1.0
 for dz in np.arange(.05,4.01,.15):
    loc,n=cast(o0+Vector((0,0,ZC+dz)),a,8.);vz.append(None if loc is None else round((loc-(o0+Vector((0,0,ZC+dz)))).length-1.0,2))
 dd=dict(bridge=(P,Q,w),openings=runs,vertical=vz,face_depth_at_centre=[None if np.isnan(D[k,20]) else round(float(D[k,20]),2) for k in range(len(zs))],hit=sorted(nm.items(),key=lambda t:-t[1])[:3])
 doors.append(dd);log('DOOR',dd)
R['doors']=doors;lap('walk')
# 4. Surface profiles along the routes (down rays every 0.1 m), with the positions of steps over 0.2 m and of hits below the moat floor.
def profile(label,p0,p1,n,z0=40.):
 zs=[];pts=[];ns=[]
 for t in np.linspace(0,1,n):
    p=Vector(p0).lerp(Vector(p1),t);loc,nm=cast((p.x,p.y,z0),(0,0,-1),60.)
    zs.append(None if loc is None else round(loc.z,3));pts.append((round(p.x,2),round(p.y,2)));ns.append(nm)
 ok=[k for k,z in enumerate(zs) if z is not None];v=[zs[k] for k in ok];d=np.diff(v) if len(v)>1 else np.zeros(1)
 jumps=[(pts[ok[k]],pts[ok[k+1]],v[k],v[k+1],(ns[ok[k]] or '')[:36],(ns[ok[k+1]] or '')[:36]) for k in range(len(d)) if abs(d[k])>.2]
 lows=[(pts[k],zs[k],(ns[k] or '')[:36]) for k in ok if zs[k]<ZF-.02]
 out=dict(label=label,zmin=min(v) if v else None,zmax=max(v) if v else None,max_rise=round(float(d.max()),3),max_drop=round(float(-d.min()),3),
    none=sum(z is None for z in zs),jumps=jumps[:24],jump_count=len(jumps),lows=lows[:8],low_count=len(lows),sample=zs[::max(1,n//24)])
 log('PROFILE',label,{k:v for k,v in out.items() if k not in('sample','jumps','lows')})
 for j in jumps[:24]:log('  JUMP',j)
 for j in lows[:8]:log('  LOW',j)
 return out
P=[profile('steps west x-8.8',(X0-8.8,92.,0),(X0-8.8,109.,0),171,20.),profile('steps east x+8.8',(X0+8.8,92.,0),(X0+8.8,109.,0),171,20.),
 profile('terrace y105',(-104.,105.,0),(-5.9,105.,0),982,20.),profile('passage x0',(X0,100.,0),(X0,130.,0),301,16.),
 profile('court y60',(-84.,60.,0),(-18.,60.,0),661,20.),profile('court x-70',(-70.,18.,0),(-70.,96.,0),781,20.)]
R['profiles']=P;lap('profiles')
# 5. People: feet on the ground and nothing within 0.35 m at knee height.
ppl=[]
for o in s.objects:
 if o.type!='MESH' or not person(o.name) or o.hide_render:continue
 b=vb(o);cx,cy=(b[0]+b[1])/2,(b[2]+b[3])/2
 if not(-110<cx<0 and 15<cy<135):continue
 loc,n=cast((cx,cy,b[4]+1.0),(0,0,-1),3.)
 dz=None if loc is None else round(loc.z-b[4],3)
 near=[]
 for k in range(8):
    d=Vector((cos(k*pi/4),sin(k*pi/4),0));loc2,n2=cast((cx,cy,b[4]+.5),d,.35)
    if loc2 is not None:near.append(n2[:40])
 if dz is None or abs(dz)>.05 or near:ppl.append(dict(n=o.name,c=(round(cx,2),round(cy,2),round(b[4],2)),ground=dz,under=n and n[:40],near=near))
R['people']=ppl;lap('people');log('CHECK people',len(ppl),ppl[:8])
# 6. Triangle overlaps between the R263 forms and the existing visible meshes, one tree-against-tree call.
pr=np.array(TN.bvh.overlap(TO.bvh),np.int64).reshape(-1,2) if TN.bvh and TO.bvh else np.zeros((0,2),np.int64)
ov=[]
if len(pr):
 a=TN.objs(pr[:,0]);b=TO.objs(pr[:,1]);cen=TN.V[TN.T[pr[:,0]]].mean(1);key=a*len(TO.names)+b
 order=np.argsort(key,kind='stable');key=key[order];cen=cen[order];a=a[order];b=b[order]
 cut=np.flatnonzero(np.diff(key))+1;st=np.r_[0,cut];en=np.r_[cut,len(key)]
 for i0,i1 in zip(st,en):
    C=cen[i0:i1];ov.append(dict(new=TN.names[a[i0]][6:],old=TO.names[b[i0]][:48],pairs=int(i1-i0),bb=[round(float(f(C[:,k])),2) for k in range(3) for f in (np.min,np.max)]))
ov.sort(key=lambda d:-d['pairs'])
R['overlaps']=ov;lap('overlaps');log('CHECK overlaps',len(ov),'pairs',len(pr))
for d in ov[:90]:log(' OV',d)
R['elapsed']=T
(here/'_work/check_r263.json').write_text(json.dumps(R,ensure_ascii=False,indent=0,default=str),encoding='utf-8')
log('CHECK done',T)
