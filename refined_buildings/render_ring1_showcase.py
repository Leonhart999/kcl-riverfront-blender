"""Render 3 close-up showcase shots for the 18 KCL Ring-1 refined buildings."""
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

def render_shot(name, filename, target, offset, lens=42):
    cam_data = bpy.data.cameras.new(name)
    cam_data.type = 'PERSP'
    cam_data.lens = lens
    cam_data.clip_end = 4000
    cam_obj = bpy.data.objects.new(name, cam_data)
    scene.collection.objects.link(cam_obj)
    cam_obj.location = Vector(target) + Vector(offset)
    cam_obj.rotation_euler = (-Vector(offset)).to_track_quat('-Z', 'Y').to_euler()
    scene.camera = cam_obj
    scene.render.filepath = str(OUT / filename)
    bpy.ops.render.render(scene=scene.name, write_still=True)
    print('Rendered', filename, flush=True)

# 1. West Cluster: 142-151 Strand, Hotel Strand Continental, Duchy House, Brettenham House, Savoy, The Wellington
render_shot(
    'Ring1_West_Strand_Lancaster',
    '16_Ring1_West_Strand_Lancaster.png',
    target=(-155, 100, 22),
    offset=(-115, 115, 95),
    lens=38,
)

# 2. East Cluster: 190 Strand (6 blocks) & Essex Street / Devereux Court
render_shot(
    'Ring1_East_190Strand_Essex',
    '17_Ring1_East_190Strand_Essex.png',
    target=(225, 95, 24),
    offset=(-125, -110, 88),
    lens=38,
)

# 3. North Cluster: LSE Clement House, 95 Aldwych, Aldwych House, Covington & Burling
render_shot(
    'Ring1_North_Aldwych_LSE',
    '18_Ring1_North_Aldwych_LSE.png',
    target=(175, 250, 28),
    offset=(95, -135, 95),
    lens=38,
)