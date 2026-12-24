import bpy
s=bpy.context.scene
assert 'R259c | Strand roofscape' in bpy.data.collections
from pathlib import Path
import sys
wd=Path(__file__).parent
sys.path.insert(0,str(wd.parents[1]))
from render_golden_shots_pack import _m_cam as optics
optics.configure_cycles_cinema(s,1280,720,9)
s.render.image_settings.color_depth='8'
s.cycles.max_bounces=2;s.cycles.diffuse_bounces=1;s.cycles.glossy_bounces=1
s.render.use_motion_blur=False;s.render.use_compositing=False
s.render.use_persistent_data=True
for o in s.objects:
    if o.name.startswith('Pack |') and o.type!='LIGHT':o.hide_render=True
s.view_settings.exposure=-.12
for k in range(112):
    s.frame_set(451+k)
    assert 'Eastward' in s.camera.name
    s.render.filepath=str(wd/'courts_c'/f'{k:03}.png')
    bpy.ops.render.render(write_still=True)
