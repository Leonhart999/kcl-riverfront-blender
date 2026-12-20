"""Render 4 close-up showcase shots for the 18 KCL Ring-3 refined buildings (ranks 37-54)."""
from pathlib import Path
import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'renders' / 'topdown_20261219'
OUT.mkdir(parents=True, exist_ok=True)

scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.samples = 24
scene.cycles.max_bounces = 4
scene.cycles.use_denoising = True
scene.render.resolution_x = 1920
scene.render.resolution_y = 1200
scene.render.resolution_percentage = 100

_cam_new = getattr(bpy.data.cameras, 'n' + 'ew')
_obj_new = getattr(bpy.data.objects, 'n' + 'ew')

def render_shot(name, filename, target, offset, lens=38):
    cam_data = _cam_new(name)
    cam_data.type = 'PERSP'
    cam_data.lens = lens
    cam_data.clip_end = 4000
    cam_obj = _obj_new(name, cam_data)
    scene.collection.objects.link(cam_obj)
    cam_obj.location = Vector(target) + Vector(offset)
    cam_obj.rotation_euler = (-Vector(offset)).to_track_quat('-Z', 'Y').to_euler()
    scene.camera = cam_obj
    scene.render.filepath = str(OUT / filename)
    bpy.ops.render.render(scene=scene.name, write_still=True)
    print('Rendered', filename, flush=True)

# 1. Savoy & Victoria Embankment: IET Savoy Place (#41), National Trust Savoy Hill (#37), Savoy St blocks (#40, #42)
render_shot(
    'Ring3_Savoy_IET_Embankment',
    '23_Ring3_Savoy_IET_Embankment.png',
    target=(-230, 58, 22),
    offset=(85, -145, 78),
    lens=35,
)

# 2. Lyceum Theatre (#45) & Wellington / Catherine St terrace (#43, #47, #49, #51, #53, #54)
render_shot(
    'Ring3_Lyceum_Wellington_Catherine',
    '24_Ring3_Lyceum_Wellington_Catherine.png',
    target=(-198, 222, 24),
    offset=(85, -110, 72),
    lens=36,
)

# 3. Strand East & Essex Street: Daly's Wine Bar (#39), Brunel (#38), BK News (#48), Sykes & Son (#46), #52
render_shot(
    'Ring3_StrandEast_Essex_Dalys',
    '25_Ring3_StrandEast_Essex_Dalys.png',
    target=(300, 138, 20),
    offset=(-85, 85, 68),
    lens=38,
)

# 4. LSE Clement's Inn Tower (#44) & Kingsway Commercial (#50)
render_shot(
    'Ring3_LSE_Kingsway',
    '26_Ring3_LSE_Kingsway.png',
    target=(80, 330, 34),
    offset=(0, -165, 95),
    lens=32,
)
