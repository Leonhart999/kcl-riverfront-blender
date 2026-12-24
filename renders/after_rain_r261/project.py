import bpy,os,ctypes
from pathlib import Path
wd=Path(__file__).resolve().parent
k=ctypes.WinDLL('kernel32')
k.SetPriorityClass(k.GetCurrentProcess(),0x40)
scene=wd.parents[1]/'versions/KCL_Riverfront_dotR261_Golden_Glass.blend'
with bpy.data.libraries.load(str(scene)) as (src,dst):
    dst.objects=[n for n in src.objects if n.startswith(('R122','R119'))]
import json
from mathutils import Vector,Euler
from bpy_extras.object_utils import world_to_camera_view
s=bpy.context.scene
d=bpy.data.cameras.new('Projection')
cam=bpy.data.objects.new('CameraQuery',d)
s.collection.objects.link(cam)
for obj in dst.objects:
 if obj and obj.type=='FONT':s.collection.objects.link(obj)
bpy.context.view_layer.update()
for obj in dst.objects:
 if obj and obj.type=='FONT':
    print('FONT',obj.name,tuple(obj.matrix_world.translation),obj.dimensions,obj.data.font.name,obj.hide_render)
    for i,item in json.load(open(wd/'plan.json')).items():
        if not item['poses'][1]:continue
        pos,rot,lens,sx,sy,sw,*_=item['poses'][1]
        cam.location=pos;cam.rotation_euler=rot;d.lens=lens;d.shift_x=sx;d.shift_y=sy;d.sensor_width=sw
        bpy.context.view_layer.update()
        x,y,z=world_to_camera_view(s,cam,obj.matrix_world.translation)
        if -.02<x<1.02 and -.02<y<1.02 and z>0:
            print(' IN',i,round(x*1920),round((1-y)*1080),round(obj.data.size*lens*1920/sw/z,2))

