"""Non-destructive golden-light study. Use R261 as input. No geometry or camera edits."""
from pathlib import Path
import os, math, time, sys, bpy, ctypes
assert bpy.app.background
wd=Path(__file__).resolve().parent
source=Path(bpy.data.filepath)
assert source.name=='KCL_Riverfront_dotR261_Golden.blend'
if os.name=='nt':
    k32=ctypes.WinDLL('kernel32',use_last_error=True)
    k32.GetCurrentProcess.restype=ctypes.c_void_p
    pid=ctypes.c_void_p(k32.GetCurrentProcess())
    if not k32.SetPriorityClass(pid,0x40):raise ctypes.WinError(ctypes.get_last_error())
    print('PRIORITY',k32.GetPriorityClass(pid),flush=True)
s=bpy.context.scene
prefs=bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type='OPTIX'
prefs.get_devices()
for d in prefs.devices:
    d.use=(d.type=='OPTIX' and '4090' in d.name)
    print('DEVICE',d.type,d.name,d.use)
assert any(d.use for d in prefs.devices)
assert s.cycles.device=='GPU' and s.cycles.samples==32 and not s.cycles.use_adaptive_sampling
assert s.render.use_compositing and s.render.resolution_percentage==100
assert s.render.resolution_x==1920 and s.render.resolution_y==1080 and s.render.image_settings.color_depth=='16'
from mathutils import Vector
from collections import Counter,defaultdict
D=bpy.data
s.render.threads_mode='FIXED';s.render.threads=4
def query(dg,start,d):
    for _ in range(24):
        ok,p,n,i,o,m=s.ray_cast(dg,start,d)
        if not ok:return 'SKY',-1,None,None,''
        if not o.hide_render and not o.name.startswith(('Pack |','FX |')) and o.type=='MESH' and 0<=i<len(o.data.polygons):
            f=o.data.polygons[i]
            return (o.data.materials[f.material_index].name if o.data.materials and o.data.materials[f.material_index] else 'nil',i,p,n,o.name)
        start=p+d*.06
    return 'NONE',-1,None,None,''
for k,blocks in [(261,[(640,404,826,558),(713,302,768,357),(125,490,396,666),(430,515,606,681),(1000,514,1230,606),(234,331,388,396)]),(150,[(926,335,1215,420),(604,311,744,416),(798,364,917,445),(139,498,602,620),(435,231,530,318)])]:
    s.frame_set(k+301);dg=bpy.context.evaluated_depsgraph_get();cam=s.camera
    tr,br,bl,tl=cam.data.view_frame(scene=s);start=cam.matrix_world.translation
    for x1,y1,x2,y2 in blocks:
        cnt=Counter();refl=defaultdict(Counter);ob=defaultdict(Counter)
        for x in range(x1,x2,4):
            for y in range(y1,y2,4):
                d=(cam.matrix_world@(tl+(tr-tl)*(x/1280)+(bl-tl)*(y/720))-start).normalized()
                m,i,q,n,oo=query(dg,start,d)
                cnt[m]+=1;ob[m][oo]+=1
                if any(w in m.lower() for w in ['light','backing','pane','lead','interior','glass','cavity','glaz','blind','reflect','window','shadow','smoke','sky','lancet','cobalt','linen']) and q:
                    rd=d.reflect(n);mm,*_=query(dg,q+rd*.004,rd)
                    refl[m][mm]+=1
        print('BLOCK',k,x1,y1,cnt.most_common(7),flush=True)
        for m,val in refl.items():
            if cnt[m]>9:print('REFL',m,cnt[m],ob[m].most_common(1),val.most_common(4))
for m in D.materials:
    if m.users and m.name.startswith(('R261 | Lead','R261 | Inter','R261 | Rose','R260 | Overcast','R260 | Skylight','R259 | Roof gla','R259c | Window','R260 | Bloom','KCL · Cavity')):
        print('MAT',m.name,m.users,[(n.type,n.name) for n in m.node_tree.nodes if n.type in ('BSDF_PRINCIPLED','BSDF_GLOSSY','FRESNEL','OUTPUT_MATERIAL')])

