import bpy,os,ctypes,json
from pathlib import Path
from mathutils import Vector,Euler
ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x40)
s=bpy.context.scene
wd=Path(__file__).resolve().parent
plan=json.loads((wd.parent/'after_rain_r261/plan.json').read_text())
s.frame_set(1)
dg=bpy.context.evaluated_depsgraph_get()
print("SETTINGS",s.render.use_motion_blur,s.render.motion_blur_shutter,s.cycles.samples,flush=True)
import re
print("SCENES", [x.name for x in bpy.data.scenes][:10])
for o in s.objects:
 if not o.type in ['MESH','CURVE','LIGHT']:continue
 if re.search(r'R14[12] |nozzle|jet grid|Fountain Court|R15[1] |R12[6] |george iii|black plane|Lightwell|Skyline|horizon|aerial haze|MIST',o.name,re.I):
    print('REF',o.name,'hidden',o.hide_render,o.hide_viewport)
 if o.type=='LIGHT':continue
 b=[o.matrix_world@Vector(c) for c in o.bound_box]
 x1,x2=min(p.x for p in b),max(p.x for p in b)
 y1,y2=min(p.y for p in b),max(p.y for p in b)
 z1,z2=min(p.z for p in b),max(p.z for p in b)
 if x1<-22 and x2>-85 and y1<122.5 and y2>121 and z2>=12.1 and z1<50 and not o.hide_render and x2-x1<330:
    print('NORTH',o.name,tuple(round(v,2) for v in (x1,x2,y1,y2,z1,z2)),o.hide_viewport,o.hide_get(),o.visible_camera,[m.name for m in o.material_slots][:3])
rays={40:[(605,287),(1030,161),(670,280),(600,320),(650,325),(700,300),(744,268),(715,254),(570,260),(980,174)],38:[(665,20),(755,20)]}
for sec,points in rays.items():
 loc,rot,lens,sx,sy,sw,*_=plan[str(sec)]['poses'][1]
 loc=Vector(loc)
 print('CAM',sec,loc,sx,sy)
 for x,y in points:
    v=(Euler(rot).to_matrix()@Vector(((x/1920-.5+sx)*sw,(.5*1080/1920-y/1920+sy)*sw,-lens))).normalized()
    pos=loc.copy()
    for _ in range(14):
        ok,hit,n,ix,o,m=s.ray_cast(dg,pos,v,distance=7000)
        if not ok:print(sec,x,y,'MISS');break
        eo=o.evaluated_get(dg)
        mat=''
        if eo.type=='MESH' and 0<=ix<len(eo.data.polygons):
            k=eo.data.polygons[ix].material_index
            if len(eo.material_slots)>k:mat=eo.material_slots[k].name
        if o.hide_render or o.name.startswith('Pack |') or 'cloud' in mat.lower() or 'mist' in mat.lower() or 'fog' in mat.lower() or  'volume' in mat.lower() or 'haze' in mat.lower() or 'atmosph' in mat.lower():
            pos=hit+v*.035;continue
        print('RAY',sec,x,y,round((hit-loc).length),'xyz',tuple(round(z,3) for z in hit),o.name,'|',mat,'size',tuple(round(z,1) for z in o.dimensions),flush=True)
        pos=hit+v*.0007
        if hit.z<10: break

