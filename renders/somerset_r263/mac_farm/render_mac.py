"""R263 Somerset Plan full-sequence Cycles CPU renderer for macOS farm nodes."""
from pathlib import Path
import hashlib
import os
import sys
import time
import bpy

assert bpy.app.background, "Must run Blender in background mode (-b)"

wd = Path(__file__).resolve().parent
s = bpy.context.scene
D = bpy.data

argv = sys.argv[sys.argv.index("--") + 1:]
if len(argv) < 2:
    raise SystemExit("Usage: blender -b scene.blend -P render_mac.py -- <start_frame> <end_frame> [step]")

start_frame = int(argv[0])
end_frame = int(argv[1])
step = int(argv[2]) if len(argv) >= 3 else 1

# Verify R263 baseline scene integrity
assert s.cycles.samples == 32 and not s.cycles.use_adaptive_sampling, (
    s.cycles.samples, s.cycles.use_adaptive_sampling
)
assert s.cycles.volume_bounces >= 2 and s.cycles.max_bounces >= 8, (
    s.cycles.volume_bounces, s.cycles.max_bounces
)
assert s.render.use_compositing and s.use_nodes and s.render.fps == 30
assert len([o for o in s.objects if o.name.startswith("Pack |") and not o.hide_render]) >= 6
assert any(n.type == "TEX_ENVIRONMENT" and n.image and n.image.packed_file for n in s.world.node_tree.nodes)
assert any(m.get("R261_glass") for m in D.materials)
assert abs(s.view_settings.exposure - 0.048) < 0.0001, s.view_settings.exposure
assert s.frame_start == 1 and s.frame_end == 1800
assert len([m for m in s.timeline_markers if m.camera]) == 14

# Configure CPU Cycles for macOS Virtual Apple Silicon nodes (10GB RAM)
prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "NONE"
prefs.get_devices()
for dev in prefs.devices:
    dev.use = (dev.type == "CPU")

s.cycles.device = "CPU"
s.cycles.denoising_use_gpu = False
s.render.threads_mode = "FIXED"
s.render.threads = os.cpu_count() or 6
s.render.use_persistent_data = False
s.render.use_overwrite = True

# Lock final delivery specs: 1920x1080, 32 samples, 16-bit RGB PNG, motion blur on
s.render.resolution_x = 1920
s.render.resolution_y = 1080
s.render.resolution_percentage = 100
s.cycles.samples = 32
s.render.image_settings.file_format = "PNG"
s.render.image_settings.color_depth = "16"
s.render.image_settings.color_mode = "RGB"
assert s.render.use_motion_blur

out = wd / "frames"
out.mkdir(parents=True, exist_ok=True)

print(
    "PROFILE",
    "R263",
    "CPU",
    f"threads={s.render.threads}",
    f"samples={s.cycles.samples}",
    f"bounces={s.cycles.max_bounces}/{s.cycles.volume_bounces}",
    f"exp={s.view_settings.exposure}",
    f"shutter={s.render.motion_blur_shutter}",
    f"res={s.render.resolution_x}x{s.render.resolution_y}",
    f"range={start_frame}-{end_frame}:{step}",
    flush=True,
)

for frame in range(start_frame, end_frame + 1, step):
    if (wd / "pause").is_file():
        print("PAUSED", frame, flush=True)
        break
    path = out / f"R263_{frame:04d}.png"
    if path.exists() and path.stat().st_size > 100000:
        print("EXISTS", frame, flush=True)
        continue
    s.frame_set(frame)
    cam = s.camera
    assert cam and cam.name.startswith("R262 | "), (frame, cam.name if cam else None)
    part = path.with_suffix(".part.png")
    s.render.filepath = str(part)
    print("START", frame, cam.name, round(cam.data.lens, 2), flush=True)
    tic = time.monotonic()
    bpy.ops.render.render(write_still=True)
    size = part.stat().st_size
    assert size > 100000, (frame, size)
    part.replace(path)
    elapsed = round(time.monotonic() - tic, 1)
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    print("DONE", frame, elapsed, size, digest, flush=True)

print("COMPLETE", start_frame, end_frame, flush=True)
