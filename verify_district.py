"""Open the delivered file in Blender background mode and check active view, bounds and object links."""
import bpy
import json
from pathlib import Path
from collections import Counter
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
from math import hypot

s=bpy.context.scene
assert s.name.startswith('R256 |'),s.name
assert s.camera.name.startswith('R256 | 01')
assert any(sc.name.startswith('R255a2 |') for sc in bpy.data.scenes)
assert all(s.objects.get(name) for name in ['Thames • tidal water surface','R14 Upstream | porcelain','R256 | 02 Thames to West End'])
assert all(not s.objects.get(name) for name in ['Context proxy / glass','R253_Tyndall_Volume_Box'])
assert (s.render.resolution_x,s.render.resolution_y)==(3584,2560)
assert len([o for o in s.objects if 'OSM ID' in o])>1000
assert not [o for o in s.objects if o.type=='MESH' and not len(o.data.vertices) and not any(c.name.startswith('R256 | 00 Original') for c in o.users_collection)]
for pt,ref in [((-904.5,61.9),(64,879)),((-854,54),(130,862)),((-367.5,-111.6),(818,802)),((-885,24),(108,916)),((18,166),(1142,252))]:
    p=world_to_camera_view(s,s.camera,Vector((*pt,0)))
    err=hypot(p.x*1792-ref[0],(1-p.y)*1280-ref[1]);print('Reference',ref,'residual',round(err,2),'px')
    assert err<3
counts=json.loads(s['Counts'])
if counts.get('refined_buildings'):
    root=Path(__file__).resolve().parent/'refined_buildings'
    manifest=json.loads((root/'specs/manifest.json').read_text(encoding='utf8'))
    report=json.loads((root/'integration_report.json').read_text(encoding='utf8'))
    assert len(manifest)==report['replaced_count']==counts['refined_buildings']
    assert report['total_faces']==counts['faces']
    assert [str(m['osm_id']) for m in manifest]==[r['osm_id'] for r in report['buildings']]
    buildings=[o for o in s.objects if o.name.startswith('10 London | ') and 'OSM ID' in o]
    multiplicity=Counter(o['OSM ID'] for o in buildings)
    by_id={o['OSM ID']:o for o in buildings}
    for row in report['buildings']:
        oid=row['osm_id']
        assert multiplicity[oid]==1, (oid,multiplicity[oid])
        obj=by_id[oid]
        assert not obj.hide_render and obj.type=='MESH',oid
        assert [m.name for m in obj.data.materials]==['R256 | '+k for k in row['materials']],oid
        # Blender 去除重复顶点时会合并内部共有面，不能直接要求面数相等。
        assert .90*row['faces']<=len(obj.data.polygons)<=row['faces'],(oid,len(obj.data.polygons),row['faces'])
        heights=[(obj.matrix_world@Vector(v)).z for v in obj.bound_box]
        assert all(abs(a-b)<.015 for a,b in zip((min(heights),max(heights)),row['z_range'])),oid
    print('REFINED VERIFIED',len(manifest),'unique objects, materials, face counts and Z bounds')
print('VERIFIED',s.name,len(s.objects),'objects,',len(bpy.data.scenes),'scenes',s['Counts'])
