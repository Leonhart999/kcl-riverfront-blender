import bpy
s=bpy.context.scene;dg=bpy.context.evaluated_depsgraph_get()
for o in s.objects:
 if o.name.startswith(('CityLife | Bus','CityLife | Car','CityLife | Ped')):o.hide_set(True)
bpy.context.view_layer.update()
for o in s.objects:
 if 'bus return' in o.name or 'Melbourne Place service turn' in o.name or o.name.endswith('façades / asphalt'):
    for f in o.data.polygons:
        pts=[o.matrix_world@o.data.vertices[i].co for i in f.vertices]
        if max(v.y for v in pts)<140: continue
        print(o.name[-9:],f.material_index,[tuple(round(a,4) for a in v) for v in pts][:9])
for y in [205,199,195,190,185,180,176,170,161,154,150,147,142,138,135,130,124,115,100,80,70]:
 a=[]
 for x in range(166,204):
    h,p,n,i,o,m=s.ray_cast(dg,(x,y,14.2),(0,0,-1),distance=12)
    nm=o.name[-13:] if h else '-'
    if not a or nm!=a[-1][1]:a.append((x,nm,round(p.z,3)))
    if x==191:print('Z',y,nm,round(p.z,4))
 print(y,a)
for o in s.objects:
 if o.name.endswith('façades / paving') or o.name.endswith('façades / granite') or o.name.endswith('grade | road'): print(o.name,len(o.data.polygons),o.data.users)

