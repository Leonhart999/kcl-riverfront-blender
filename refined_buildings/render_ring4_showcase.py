"""Render street fronts in the assembled scene. Run after Blender opens R256.

Use -- draft for smaller inspection images, or -- 27 30 to select shots.
"""
from pathlib import Path
import sys
import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
draft = 'draft' in args
selected = {int(a) for a in args if a.isdigit()}
output = ROOT / ('versions/ring4_draft' if draft else 'renders/topdown_20261219')
output.mkdir(parents=True, exist_ok=True)

# 目标点、相机相对位置和水平焦距；窄巷从街道内部取景，保留周围建筑。
shots = {
    27: ('Strand_The_George', (305, 165, 22.7), (3.8, 30, 6.0), 24),
    28: ('Temple_Essex_Street', (306, 45, 18.2), (-27, -12, 53), 26),
    29: ('Devereux_Court', (312.35, 112.5, 15.6), (-5.3, 2.3, .25), 10.2),
    30: ('Wellington_Aguamiel', (-200, 243, 26), (-14, -10, 3.5), 20),
    31: ('Tavistock_Terrace', (-194, 257, 25.7), (-4.6, 14.1, 3.6), 16),
    32: ('Exeter_Street', (-215, 214, 24.3), (2, -8.25, .25), 11.3),
    33: ('Aram_Drury_Lane', (-50, 338.5, 28.5), (6, -9.1, .4), 11.5),
    34: ('Kingsway_Portugal_Street', (39, 361, 34.3), (-32, 34, 29), 24),
    35: ('Tavistock_East', (-132, 314, 26), (10, -12.9, 4), 15),
    36: ('Temple_Rear_Courts', (316, 139, 21), (-3, 18, 50), 39),
    37: ('Aldwych_West', (-136, 184, 13), (-46, 32, 72), 42),
    38: ('Essex_Strand_Junction', (288, 160, 14), (-12, 41, 47), 37),
}

scene = bpy.context.scene
assert scene.name.startswith('R256 |')
render = scene.render
render.engine = 'CYCLES'
scene.cycles.samples = 5 if draft else 32
scene.cycles.max_bounces = 4
scene.cycles.use_denoising = True
render.resolution_x, render.resolution_y = 1920, 1200
render.resolution_percentage = 42 if draft else 100
render.image_settings.file_format = 'PNG'
cam = bpy.data.objects.new('Ring 4 | Detail', bpy.data.cameras.new('Ring 4 | Detail'))
scene.collection.objects.link(cam)
cam.data.clip_end = 3500
scene.camera = cam
for number, (name, target, offset, lens) in shots.items():
    if selected and number not in selected:
        continue
    cam.location = Vector(target) + Vector(offset)
    cam.rotation_euler = (-Vector(offset)).to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = lens
    filename = f'{number:02d}_Ring4_{name}.png'
    render.filepath = str(output / filename)
    bpy.ops.render.render(scene=scene.name, write_still=True)
    print('Rendered', filename, flush=True)
