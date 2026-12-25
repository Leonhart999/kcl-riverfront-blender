"""Read-only geometric review of the R262 main scene. No .blend is written."""
from pathlib import Path
import bpy, json, os, sys, math
from mathutils import Vector
if os.name=='nt':
    import ctypes
    k=ctypes.WinDLL("kernel32")
    k.GetCurrentProcess.restype=ctypes.c_void_p
    h=ctypes.c_void_p(k.GetCurrentProcess())
    k.SetPriorityClass(h,0x40)
    ctypes.WinDLL("gdi32").D3DKMTSetProcessSchedulingPriorityClass(h,0)
wd=Path(__file__).parent
s=bpy.context.scene
assert bpy.app.background and 'R262_After_Rain' in bpy.data.filepath
s.frame_set(1201)
def box(o):
    p=[o.matrix_world@Vector(i) for i in o.bound_box]
    return [round(f(q[i] for q in p),4) for i in range(3) for f in (min,max)]
def camera(o):
    return [list(o.location),list(o.rotation_euler),o.data.lens,o.data.sensor_width,o.data.shift_x,o.data.shift_y,o.data.type]
data={'source':bpy.data.filepath,'scene':s.name,'camera':camera(s.camera),'meshes':{}}
t=bpy.data.scenes.new('Study')
for o in s.objects:
    if o.type!='MESH' or o.hide_render or not o.visible_camera or o.name.startswith(('Pack |','Volume','CWU |')):continue
    a,b,c,d,e,f=bb=box(o)
    if a>42 or b< -162 or d< -20 or c>162 or f<7 or e>64 or b-a>430 or d-c>430:continue
    if any(q in o.name.lower() for q in ['cloud','fog','haze']):continue
    if o.name.startswith(('N11 | glass','N11 | metal')) and d>200:continue
    t.collection.objects.link(o)
    data['meshes'][o.name]=[bb,len(o.data.vertices)]
(wd/'_checks'/'scene.json').write_text(json.dumps(data,ensure_ascii=False,indent=1),encoding='utf8')
print('MESHES',len(t.objects),'camera',data['camera'],flush=True)
cam=bpy.data.objects.new('Review',bpy.data.cameras.new("Study"))
t.collection.objects.link(cam)
bpy.context.window.scene=t
t.camera=cam
cam.data.clip_start=.12
cam.data.clip_end=600
t.render.engine='BLENDER_WORKBENCH'
t.render.film_transparent=False
world=bpy.data.worlds.new('Study')
t.world=world
world.color=(.79,.825,.85)
sh=t.display.shading
sh.light='STUDIO'
sh.studio_light='paint.sl'
sh.color_type='SINGLE'
sh.single_color=(.68,.66,.60)
sh.show_cavity=True
sh.cavity_type='BOTH'
sh.cavity_ridge_factor=1.15
sh.cavity_valley_factor=1.7
sh.curvature_ridge_factor=1.22
sh.curvature_valley_factor=1.5
sh.show_object_outline=False
sh.show_specular_highlight=False
sh.show_shadows=True
t.display.light_direction=(.45, -.55, .72)
t.display.shadow_shift=0.12
sh.show_object_outline=True
sh.object_outline_color=(.23,.225,.208)
sh.shadow_intensity=.36
sh.background_type='WORLD'
t.display.matcap_ssao_distance=2.5
t.display.matcap_ssao_samples=24
t.display.render_aa='8'
t.render.image_settings.file_format='PNG'
t.render.resolution_percentage=100
def view(name,pos,focus,lens=30,size=(1440,810),ortho=0):
    cam.location=pos
    cam.rotation_euler=(Vector(focus)-Vector(pos)).to_track_quat('-Z','Y').to_euler() if not ortho else (0,0,0)
    cam.data.lens=lens
    cam.data.type='ORTHO' if ortho else 'PERSP'
    if ortho:cam.data.ortho_scale=ortho
    t.render.resolution_x,t.render.resolution_y=size
    t.render.filepath=str(wd/(name+'.png'))
    bpy.ops.render.render(write_still=True,scene=t.name)
from mathutils.bvhtree import BVHTree
bvs=[]
for o in t.objects:
    if o.type!='MESH':continue
    x0,x1,y0,y1,z0,z1=box(o)
    if x0>0 or x1< -102 or y1<0 or y0>150 or z0>21 or z1<6:continue
    bvs.append((o.name,o.matrix_world.copy(),o.matrix_world.inverted(),BVHTree.FromObject(o,bpy.context.evaluated_depsgraph_get())))
def ray(start,direction,distance):
    hits=[]
    for n,m,q,bv in bvs:
        hit,_,_,_=bv.ray_cast(q@Vector(start),q.to_3x3()@Vector(direction))
        if hit:
            pos=m@hit
            if (pos-Vector(start)).length<distance:
                hits.append([round((pos-Vector(start)).length,3),n,[round(i,3) for i in pos]])
    return sorted(hits)[:4]
rays={}
for x in [-94.73,-6.83,-58.08,-53.6,-49.12]:
 for z in [14.55,15.53]:
    y=-.5 if x in [-94.73,-6.83] else 123.5
    rays[str((x,y,z))]=ray((x,y,z),(0,1,0),25)
for x in [-80,-72,-67,-63,-59,-52.3,-48,-43,-36,-31]:
 for y in [83,88,91,93,95,95.31,95.87,96.43,96.99,97,97.55,97.85,98.1,101,106,111,115,119,122,124]:
    rays[str((x,y))]=ray((x,y,17.1),(0,0,-1),14)
for y in [60.015,65.145]:
 for z in [13.7,14.65]:
    rays[str(('door',y,z))]=ray((-54,y,z),((-1 if y==60.015 else 1),0,0),38)
(wd/'_checks'/'rays.json').write_text(json.dumps(rays,ensure_ascii=False,indent=1),encoding='utf-8')
view('steps',(-50,85,17.2),(-72,97,13),36,(1440,724))
if 'steps_only' in sys.argv:sys.exit(0)
view('north',(-53.6,31.5,17.25),(-53.6,122,20.1),31,(1500,860))
view('south',(-53.6,110,36),(-53.6,34,21),34)
view('east',(-81,65.49,22),(-28,65.49,23.8),26)
view('west',(-31.5,60.08,22),(-84,60.08,23.8),26)
view('top',(-53.6,72,185),(-53.6,72,0),35,(1440,1800),162)
view('terrace',(-53,73,26),(-53,112,14),31)
view('river',(-51,-149,53),(-51,12,21),27,(1680,620))
view('gate',(-53.6,86,17.2),(-53.6,120,21),24)
view('northeast',(-65,75,31),(-29,113,21),30)
view('northwest',(-42,75,31),(-82,113,21),30)
view('westarch',(-94.733,-31,17.5),(-94.733,0,20.25),32,(1000,740))


