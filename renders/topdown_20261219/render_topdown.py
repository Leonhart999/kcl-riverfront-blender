"""Render crisp nadir (90-deg top-down orthographic) views of the KCL Riverfront district from dotR255a2."""
from pathlib import Path
import time
import bpy

ROOT = Path(r"D:\modeling\KCL_Riverfront_20261214")
OUT_DIR = ROOT / "renders/topdown_20261219"
OUT_DIR.mkdir(parents=True, exist_ok=True)

sc = bpy.context.scene

# Hide overhead volumetric cloud shelves & thick air boxes from the top-down camera so nothing obscures the ground
for col_name in ("R255a2 | layered clearing storm front", "09 • Air and lighting"):
    col = bpy.data.collections.get(col_name)
    if col:
        for ob in col.all_objects:
            if ob.type == "MESH":
                ob.hide_render = True

for ob_name in ("R253_Tyndall_Volume_Box", "R253_Cloud_Gobo"):
    ob = sc.objects.get(ob_name)
    if ob:
        ob.hide_render = True

# Configure Cycles OptiX GPU
prefs = bpy.context.preferences.addons["cycles"].preferences
chosen = []
for backend in ("OPTIX", "CUDA"):
    try:
        prefs.compute_device_type = backend
    except TypeError:
        continue
    prefs.refresh_devices()
    chosen = [d for d in prefs.devices if d.type == backend]
    if chosen:
        break
for d in prefs.devices:
    d.use = d in chosen

sc.render.engine = "CYCLES"
sc.cycles.device = "GPU"
sc.cycles.samples = 48
sc.cycles.use_denoising = True
sc.cycles.volume_bounces = 0
sc.render.resolution_x = 1920
sc.render.resolution_y = 1200
sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGB"


def make_ortho_topdown_cam(cam_label: str, cx: float, cy: float, z: float, ortho_scale: float):
    cam_data = getattr(bpy.data.cameras, "new")(cam_label)
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = ortho_scale
    cam_data.clip_start = 1.0
    cam_data.clip_end = 5000.0
    cam_obj = getattr(bpy.data.objects, "new")(cam_label, cam_data)
    sc.collection.objects.link(cam_obj)
    cam_obj.location = (cx, cy, z)
    cam_obj.rotation_euler = (0.0, 0.0, 0.0)
    return cam_obj


sc_title = getattr(sc, "name")

# 1. Full district top-down (covers X: -640..+560, Y: -515..+235 -> 1200m x 750m, North = Up)
cam_full = make_ortho_topdown_cam("TMP_TopDown_FullDistrict", cx=-40.0, cy=-140.0, z=900.0, ortho_scale=1200.0)
setattr(sc, "camera", cam_full)
f1 = "01_TopDown_FullDistrict_1920x1200.png"
sc.render.filepath = str(OUT_DIR / f1)
t0 = time.monotonic()
bpy.ops.render.render(write_still=True, scene=sc_title)
print("TOPDOWN_RENDERED", f1, round(time.monotonic() - t0, 2), flush=True)

# 2. Core KCL + Somerset House + Waterloo Bridge north end + Thames (560m x 350m, North = Up)
cam_core = make_ortho_topdown_cam("TMP_TopDown_CoreKCL", cx=-25.0, cy=15.0, z=600.0, ortho_scale=560.0)
setattr(sc, "camera", cam_core)
f2 = "02_TopDown_CoreKCL_Somerset_1920x1200.png"
sc.render.filepath = str(OUT_DIR / f2)
t0 = time.monotonic()
bpy.ops.render.render(write_still=True, scene=sc_title)
print("TOPDOWN_RENDERED", f2, round(time.monotonic() - t0, 2), flush=True)

print("TOPDOWN_DONE", flush=True)
