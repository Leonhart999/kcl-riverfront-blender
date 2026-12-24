import bpy,json
from pathlib import Path
from mathutils import Vector
s=bpy.context.scene
s.frame_end=562
s.render.resolution_x=1920;s.render.resolution_y=1080
s.render.resolution_percentage=100
root=Path(__file__).resolve().parent
tests={112:[(1185,211),(1606,86),(1357,508),(396,161)],150:[(1678,691),(1704,775),(1800,696),(1443,399),(1393,399),(1079,369),(1163,331),(555,340),(141,388),(279,691),(440,744),(725,730),(373,836),(1585,742),(1919,775)],179:[(120,435),(133,357),(404,410),(1260,405),(1300,401),(1372,374),(1449,443),(1571,401),(1436,536),(1150,541),(1113,605),(245,823),(714,920),(1425,766),(1524,557),(1874,879)],208:[(1458,441),(1401,451),(1378,412),(1623,485),(1533,482),(182,477),(832,282),(865,599),(1288,597)],261:[(1812,939),(1733,855),(1514,928),(1575,985),(1620,953),(1493,678),(820,665),(416,578),(81,887),(145,932),(744,550),(911,598),(1072,507),(1435,514)]}
result=[]
for k,points in tests.items():
 if k==150:
  exec((root.parent/'courts_patch.py').read_text(encoding='utf-8-sig'),{})
  s.frame_start=451
 s.frame_set(151+k if k<150 else k+301)
 bpy.context.view_layer.update()
 dg=bpy.context.evaluated_depsgraph_get()
 c=s.camera
 fr=c.data.view_frame(scene=s)
 origin=c.matrix_world.translation
 for x,y in points:
  ray=fr[3].lerp(fr[0],(x+.5)/1920).lerp(fr[2].lerp(fr[1],(x+.5)/1920),(y+.5)/1080)
  ray=(c.matrix_world.to_quaternion()@ray).normalized()
  p=origin
  for _ in range(12):
   hit,loc,n,index,obj,m=s.ray_cast(dg,p,ray)
   if not hit:break
   if obj.hide_render or obj.name.startswith(('Pack |','Camera |')):
    p=loc+ray*.02;continue
   ob=obj.evaluated_get(dg);poly=ob.data.polygons[index]
   result.append([k,x,y,obj.name,index,ob.material_slots[poly.material_index].name,[round(a,2) for a in loc],round(poly.area,2),[round(a,2) for a in n]])
   break
 (root/'hits.json').write_text(json.dumps(result,ensure_ascii=False,indent=1),encoding='utf8')
