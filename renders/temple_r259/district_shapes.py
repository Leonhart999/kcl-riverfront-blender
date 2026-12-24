import bpy
from mathutils import Vector
import json,collections,math
D=json.load(open("fast_district.json",encoding="utf8"))
items=sorted(D.items(),key=lambda t:-len(t[1]["hits"]))
summary={}
for i,(name,v) in enumerate(items):
 o=bpy.data.objects[name];me=o.data
 counts=collections.Counter(t[3] for t in v["hits"])
 out=[]
 for f in me.polygons:
    if not f.index in counts and f.area<4:continue
    p=[list(map(lambda p:round(p,3),o.matrix_world@me.vertices[k].co)) for k in f.vertices]
    out.append([f.index,counts[f.index],v['mats'][f.material_index].split(' | ')[-1],round(f.area,2),[round(t,3) for t in o.matrix_world.to_3x3()@f.normal],p])
 out.sort(key=lambda f:-f[1]);summary[i]=out
json.dump(summary,open("shapes.json","w",encoding="utf8"))
