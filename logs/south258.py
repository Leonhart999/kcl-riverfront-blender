import bpy,json
from pathlib import Path
s=bpy.context.scene;dg=bpy.context.evaluated_depsgraph_get()
for y in [156,151,148,142,134,125,120,110,100,90,80,70,60,55,50,45,40,35,30,25,20,15,10]:
 a=[]
 for x in range(170,208):
    h,p,n,i,o,m=s.ray_cast(dg,(x,y,14.5),(0,0,-1),distance=14)
    nm=o.name[-14:] if h else '-'
    if not a or nm!=a[-1][1]:a.append((x,nm,round(p.z,3)))
 print(y,a[:10])
for o in s.objects:
 if o.type=='MESH' and 'arundel' in o.name.lower() and not o.hide_render:print(o.name)

