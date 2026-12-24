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
rays={38:[(430,500),(510,503),(850,650),(725,580),(566,542),(1500,650),(1680,680),(120,550),(1160,15),(1610,250)],40:[(605,287),(1030,161),(719,254),(798,140),(500,201),(1023,558),(905,664),(1120,1000),(1290,478),(275,863),(1350,230),(750,417),(598,579),(997,726)],57:[(645,370),(115,550),(30,405),(505,402),(911,399),(1100,395),(1270,405),(1500,415),(1760,392),(1890,391),(1380,465),(1494,549),(1700,670),(1660,626),(1500,743),(1260,900),(1345,989),(1590,1050),(536,941),(611,975),(650,1000),(138,755),(1500,220),(1471,865),(1037,967),(1175,881),(329,745),(457,825)]}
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
        print(sec,x,y,round((hit-loc).length),'xyz',tuple(round(z,1) for z in hit),o.name,'|',mat,'size',tuple(round(z,1) for z in o.dimensions),flush=True)
        break

