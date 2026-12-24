import bpy,math
from mathutils import Vector
s=bpy.context.scene
dg=bpy.context.evaluated_depsgraph_get()
for o in s.objects:
 if o.name.startswith(('CityLife | Bus','CityLife | Car','CityLife | Ped')): 
    if o.name.endswith(('Car 04','Bus 09')):print(o.name,o.scale,o.rotation_euler,tuple(o.bound_box[0]))
    o.hide_set(True)
bpy.context.view_layer.update()
for o in s.objects:
 if o.type!='MESH' or o.hide_render:continue
 if 'R16 Clement' in o.name or 'Strand.11' in o.name or o.name.endswith('façades / asphalt'):
    pts=[o.matrix_world@Vector(v) for v in o.bound_box]
    if max(v.x for v in pts)<75:continue
    print(o.name,len(o.data.polygons),tuple((round(min(v[i] for v in pts),2),round(max(v[i] for v in pts),2)) for i in range(3)),[m.name for m in o.data.materials if m][:3])
def pick(x,y,z):
 h,p,n,i,o,m=s.ray_cast(dg,(x,y,z),(0,0,-1),distance=10)
 return (o.name,round(p.z,3)) if h else ('-',0)
for x in [84,87,90,95,100,118,145,159,162,171,178,179,182,186,190,192,195,198,203]:
 last=None;row=[]
 for j in range(530,810):
    name,z=pick(x,j/4,14.3)
    if name!=last: row.append((j/4,name[-16:],z));last=name
 print(x,row)
for x in range(-150,160,5):
 pts=[(i/4,pick(x,i/4,6)) for i in range(-268,0)]
 a=[(y,z) for y,(nm,z) in pts if 'carriageway' in nm or 'asphalt' in nm]
 if a:print('EMB',x,a[0],a[-1],len(a)/4)
for m in bpy.data.materials:
 if 'Rain |' in m.name and ('asphalt' in m.name or 'flags' in m.name):
    print(m.name,[(n.name,n.type) for n in m.node_tree.nodes])

