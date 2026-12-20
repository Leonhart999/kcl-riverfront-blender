"""Render 4 close-up showcase shots for the 18 KCL Ring-2 refined buildings."""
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

# 1. Aldwych Theatre Arc: Waldorf Hilton, Novello Theatre, Aldwych Theatre, 1 Kingsway, Duchess, Christopher's, Franco Manca
render_shot(
    'Ring2_Aldwych_Theatres_Waldorf',
    '19_Ring2_Aldwych_Theatres_Waldorf.png',
    target=(-110, 270, 28),
    offset=(35, -135, 88),
    lens=35,
)

# 2. LSE Towers & Clement's Inn: Fawcett House (Tower Two) & LSE Tower
render_shot(
    'Ring2_LSE_Towers_ClementsInn',
    '20_Ring2_LSE_Towers_ClementsInn.png',
    target=(188, 278, 36),
    offset=(-90, -110, 82),
    lens=38,
)

# 3. Essex Street & Watergate Terrace: 11-23 Essex St, Edgar Wallace, townhouses, Temple Brew House
render_shot(
    'Ring2_EssexSt_Watergate',
    '21_Ring2_EssexSt_Watergate.png',
    target=(292, 95, 18),
    offset=(-105, -85, 78),
    lens=36,
)

# 4. Strand West & Catherine/Wellington Corner: 352-353 Strand, Lyceum Tavern, Franco Manca, Christopher's, Duchess
render_shot(
    'Ring2_StrandWest_Lyceum',
    '22_Ring2_StrandWest_Lyceum.png',
    target=(-195, 180, 22),
    offset=(-85, -95, 72),
    lens=36,
)
