import bpy,sys
from mathutils import Vector
s=bpy.context.scene
def fmt(a):return ','.join('%.2f'%x for x in a)
for k,samples in [(261,[(662,278),(657,296),(672,243),(325,234),(397,246),(396,250),(48,442),(238,282),(261,288),(127,277),(350,328),(746,359),(99,267),(286,231),(119,298),(86,288),(840,271)]),(234,[(909,373),(903,387),(924,314),(833,252),(778,232),(863,309),(54,483),(20,432),(56,270),(544,252),(476,200)]),(150,[(658,243),(693,237),(730,239),(772,232),(806,219),(192,193),(559,384),(694,374),(854,369),(204,420),(169,361),(545,232)])]:
    s.frame_set(k+301);dg=bpy.context.evaluated_depsgraph_get();cam=s.camera
    tr,br,bl,tl=cam.data.view_frame(scene=s)
    for x,y in samples:
        start=cam.matrix_world.translation.copy()
        d=(cam.matrix_world @ (tl+(tr-tl)*(x/960)+(bl-tl)*(y/540))-start).normalized()
        for _ in range(15):
            ok,p,n,i,o,m=s.ray_cast(dg,start,d)
            if not ok:break
            if o.hide_render or 'cloud' in o.name.lower() or 'fog' in o.name.lower() or (p-cam.matrix_world.translation).length<8:start=p+d*.05;continue
            if i<0 or i>=len(o.data.polygons):break
            f=o.data.polygons[i]
            print('HIT',k,x,y,o.name,i,o.data.materials[f.material_index].name if o.data.materials and o.data.materials[f.material_index] else 'nil',fmt(p),' '.join(fmt(m@o.data.vertices[j].co) for j in list(f.vertices)[:4]),flush=True)
            break

