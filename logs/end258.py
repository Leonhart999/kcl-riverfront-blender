import bpy,json
s=bpy.context.scene;dg=bpy.context.evaluated_depsgraph_get()
for y in list(range(-18,11,2))+[20,21,22,23,24]:
 hits=[]
 for x in [176,179,182,185,188,192,198,204,207]:
    h,p,n,i,o,m=s.ray_cast(dg,(x,y,8),(0,0,-1),distance=10)
    hits.append((o.name[-9:] if h else '-',round(p.z,2)))
 print(y,hits)
for ob in s.objects:
 if 'façades / paving' in ob.name:
    print(sorted({(round(v.co.y,2),round(v.co.z,3)) for v in ob.data.vertices if v.co.x>170})[:60])

