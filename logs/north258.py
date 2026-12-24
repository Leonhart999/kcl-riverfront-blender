import bpy
s=bpy.context.scene;dg=bpy.context.evaluated_depsgraph_get()
names={}
for y in range(225,167,-2):
 st=''
 for x in range(146,207):
    h,p,n,i,o,_=s.ray_cast(dg,(x,y,14.25),(0,0,-1),distance=3)
    if not h: st+='?';continue
    if o.name not in names:names[o.name]=chr(65+len(names))
    st+=names[o.name]
 print(y,st)
print(names)
for y in range(176,219,3):
 print(y,[(names[o.name],round(p.z,2)) if h else None for x in range(150,197,5) for h,p,n,i,o,m in [s.ray_cast(dg,(x,y,14.25),(0,0,-1),distance=3)]])
