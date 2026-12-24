import bpy,sys
from mathutils import Vector
s=bpy.context.scene
def fmt(a):return ','.join('%.2f'%x for x in a)
for k,samples in [(261,[(325,234),(397,246),(396,250),(364,265),(117,280),(34,272),(318,242),(207,222),(275,207),(248,266),(252,290),(18,472),(813,262),(784,300),(106,230),(724,272),(47,214)]),(234,[(785,268),(810,283),(823,303),(955,325),(948,267),(551,247),(885,262),(589,279),(670,261),(623,240)])]:
    s.frame_set(k+301);dg=bpy.context.evaluated_depsgraph_get();cam=s.camera
    tr,br,bl,tl=cam.data.view_frame(scene=s)
    for x,y in samples:
        start=cam.matrix_world.translation.copy()
        d=(cam.matrix_world @ (tl+(tr-tl)*(x/960)+(bl-tl)*(y/540))-start).normalized()
        for _ in range(15):
            ok,p,n,i,o,m=s.ray_cast(dg,start,d)
            if not ok:break
            if 'Volume' in o.name or o.hide_render or 'cloud' in o.name.lower() or 'fog' in o.name.lower() or (p-cam.matrix_world.translation).length<8:start=p+d*.05;continue
            if i<0 or i>=len(o.data.polygons):break
            f=o.data.polygons[i]
            print('HIT',k,x,y,o.name,i,o.data.materials[f.material_index].name if o.data.materials and o.data.materials[f.material_index] else 'nil',fmt(p),' '.join(fmt(m@o.data.vertices[j].co) for j in list(f.vertices)[:4]),flush=True)
            break

for prefix in ['Fleet16 | S · 222','10 London | 174793678']:
    o=next(k for k in s.objects if k.name.startswith(prefix))
    for f in o.data.polygons:
        if (prefix[0]=='F' and 782<=f.index<=807) or (prefix[0]=='1' and f.area>=50 and f.center.z>=21):
            print('INFO',prefix[:1],f.index,o.data.materials[f.material_index].name,' '.join(fmt(o.matrix_world@o.data.vertices[j].co) for j in list(f.vertices)[:4]))

