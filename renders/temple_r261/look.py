import bpy,math,collections
from mathutils import Vector
D=bpy.data;s=bpy.context.scene;s.frame_set(562);dg=bpy.context.evaluated_depsgraph_get()
def p(*a):return Vector(a)
def hits(q,d):
  for _ in range(14):
    ok,v,n,i,o,m=s.ray_cast(dg,q,d)
    if not ok:return
    if not o.hide_render and o.type=='MESH' and 0<=i<len(o.data.polygons) and not o.name.startswith('Pack |'):
        yield (v,o.name[:21],i,o.data.materials[o.data.polygons[i].material_index].name if o.data.materials and o.data.materials[o.data.polygons[i].material_index] else 'none')
    q=v+d*.006
a=p(.99524,-.09742,0);b=p(-.09742,-.99524,0);c=p(315.199,211.055,45.72);z=p(0,0,1)
for h in [1.4,.9,0,-1.4]:
 print('ROSE',h,[(round((v-c).dot(b),3),o,i,m) for v,o,i,m in hits(c+z*h+b*2,-b) if (v-c).dot(b)>-.75])
for y in [137,147,160,170,177,181,184,186,188,191,194,197,200,207,215,221,230,240,250,260]:
 print('GR',y,' '.join('%s:%s%.0f'%(x,m.split(' | ')[-1][:2],v.z) for x in range(246,357,5) for v,o,i,m in list(hits(p(x,y,73),-z))[:1] if v.z<19))
for k in ['RCJ16 | 02','RCJ16 | 04','R259c | Strand returns','10 London | 161420157','10 London | 98485739','10 London | 98485737','10 London | 244884788','R259c | Temple galleries','Fleet16 | S · 217']:
 o=next(g for g in s.objects if g.name.startswith(k));ms=collections.Counter()
 for f in o.data.polygons:
    if f.area>.16 and abs(f.normal.z)<.2:ms[o.data.materials[f.material_index].name]+=1
 print('WIN',k,ms.most_common(27))
for m in D.materials:
 if m.name.startswith(('R259c','R260 | Kiln','R259 | Chimney','R259 | Carbon','R260 | Limestone','R259 | Lime coping','R259 | Aged hip','KCL | Sash | dark interior backing')) and m.use_nodes:
    print("INFO",m.name,[(n.type,n.inputs[0].is_linked) for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'])
print('MIST',s.world.mist_settings.start,s.world.mist_settings.depth,s.world.mist_settings.falloff)

