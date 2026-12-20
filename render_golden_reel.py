"""Golden Hour aerial and street-level cinema reel for R256 FullLondon.

Builds a fresh 5-shot camera sequence covering KCL Riverfront, Strand,
Aldwych, and Temple using the R255a2 Golden Hour Cinematic Plus lighting
applied non-destructively in memory to the R256 full-district scene.

Usage:
    blender -b versions/KCL_Riverfront_dotR256_FullLondon.blend --python-exit-code 1 \
        --python render_golden_reel.py -- --mode keyframes
    blender -b versions/KCL_Riverfront_dotR256_FullLondon.blend --python-exit-code 1 \
        --python render_golden_reel.py -- --mode preview
    blender -b versions/KCL_Riverfront_dotR256_FullLondon.blend --python-exit-code 1 \
        --python render_golden_reel.py -- --mode final
"""

import math
import shutil
import subprocess
import sys
import time
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parent


def parse_args():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    opts = {
        'mode': 'keyframes',
        'shots': None,
        'samples': None,
        'fps': None,
        'width': None,
        'height': None,
        'out_dir': None,
    }
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == '--mode' and i + 1 < len(argv):
            opts['mode'] = argv[i + 1]
            i += 2
        elif a == '--shots' and i + 1 < len(argv):
            opts['shots'] = {int(x) for x in argv[i + 1].split(',') if x.strip().isdigit()}
            i += 2
        elif a == '--samples' and i + 1 < len(argv):
            opts['samples'] = int(argv[i + 1])
            i += 2
        elif a == '--fps' and i + 1 < len(argv):
            opts['fps'] = int(argv[i + 1])
            i += 2
        elif a == '--res' and i + 1 < len(argv):
            w, h = argv[i + 1].lower().split('x')
            opts['width'], opts['height'] = int(w), int(h)
            i += 2
        elif a == '--out' and i + 1 < len(argv):
            opts['out_dir'] = Path(argv[i + 1])
            i += 2
        else:
            i += 1
    return opts


def smoothstep(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def catmull_rom(points, t):
    """Evaluate a centripetal-like uniform Catmull-Rom spline over Vector list."""
    n = len(points)
    if n == 1:
        return points[0].copy()
    if n == 2:
        return points[0].lerp(points[1], t)
    t = max(0.0, min(1.0, t))
    scaled = t * (n - 1)
    idx = min(int(scaled), n - 2)
    u = scaled - idx
    p0 = points[max(0, idx - 1)]
    p1 = points[idx]
    p2 = points[idx + 1]
    p3 = points[min(n - 1, idx + 2)]
    u2 = u * u
    u3 = u2 * u
    return 0.5 * (
        (2.0 * p1)
        + (-p0 + p2) * u
        + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * u2
        + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * u3
    )


# Fresh 5-shot Golden Hour storyboard (KCL + Strand / Aldwych / Temple).
# All coordinates verified against R256 FullLondon world space.
SHOTS = [
    {
        'id': 1,
        'slug': '01_KCL_Riverfront_Aerial',
        'title': 'KCL & Somerset House Golden Riverfront Reveal',
        'seconds': 7.0,
        'lens_start': 50.0,
        'lens_end': 40.0,
        'cam_pts': [
            Vector((-155.0, -215.0, 22.0)),
            Vector((-65.0, -205.0, 34.0)),
            Vector((20.0, -190.0, 46.0)),
            Vector((95.0, -172.0, 58.0)),
        ],
        'tgt_pts': [
            Vector((-45.0, 15.0, 22.0)),
            Vector((-15.0, 35.0, 24.5)),
            Vector((15.0, 60.0, 25.5)),
            Vector((30.0, 95.0, 26.5)),
        ],
    },
    {
        'id': 2,
        'slug': '02_Strand_Golden_Glide',
        'title': 'Strand Eastward Street Glide to St Clement Danes & The George',
        'seconds': 7.0,
        'lens_start': 35.0,
        'lens_end': 32.0,
        'cam_pts': [
            Vector((-90.0, 166.0, 18.8)),
            Vector((-15.0, 154.0, 19.2)),
            Vector((75.0, 151.0, 19.4)),
            Vector((142.0, 166.0, 19.4)),
        ],
        'tgt_pts': [
            Vector((35.0, 168.0, 24.5)),
            Vector((125.0, 174.0, 25.5)),
            Vector((220.0, 180.0, 26.5)),
            Vector((270.0, 180.0, 27.5)),
        ],
    },
    {
        'id': 3,
        'slug': '03_Aldwych_Crescent_Sweep',
        'title': 'Aldwych Crescent & Kingsway Golden Aerial Sweep',
        'seconds': 6.0,
        'lens_start': 32.0,
        'lens_end': 34.0,
        'cam_pts': [
            Vector((-155.0, 215.0, 58.0)),
            Vector((-110.0, 282.0, 62.0)),
            Vector((-25.0, 318.0, 65.0)),
            Vector((75.0, 296.0, 66.0)),
        ],
        'tgt_pts': [
            Vector((-25.0, 225.0, 28.0)),
            Vector((25.0, 220.0, 28.0)),
            Vector((90.0, 210.0, 27.0)),
            Vector((165.0, 195.0, 26.0)),
        ],
    },
    {
        'id': 4,
        'slug': '04_Temple_Essex_Street_Glide',
        'title': 'Essex Street & Temple Golden Descent toward the Thames',
        'seconds': 6.0,
        'lens_start': 30.0,
        'lens_end': 32.0,
        'cam_pts': [
            Vector((284.5, 168.0, 17.8)),
            Vector((288.0, 130.0, 15.6)),
            Vector((293.5, 88.0, 13.8)),
            Vector((298.5, 42.0, 12.6)),
        ],
        'tgt_pts': [
            Vector((289.0, 115.0, 18.0)),
            Vector((294.0, 75.0, 16.5)),
            Vector((298.5, 30.0, 14.5)),
            Vector((296.0, -45.0, 10.5)),
        ],
    },
    {
        'id': 5,
        'slug': '05_Full_District_Golden_Finale',
        'title': 'Grand Pull-Back over KCL, Strand, Aldwych & Temple',
        'seconds': 6.0,
        'lens_start': 38.0,
        'lens_end': 34.0,
        'cam_pts': [
            Vector((200.0, -70.0, 48.0)),
            Vector((230.0, -120.0, 61.0)),
            Vector((260.0, -170.0, 74.0)),
            Vector((290.0, -220.0, 88.0)),
        ],
        'tgt_pts': [
            Vector((55.0, 105.0, 26.0)),
            Vector((25.0, 110.0, 26.0)),
            Vector((0.0, 110.0, 25.0)),
            Vector((-25.0, 105.0, 24.0)),
        ],
    },
]


def setup_golden_hour(scene):
    """Apply R255a2 Golden Hour Cinematic Plus world, sun, and color management."""
    golden_world = bpy.data.worlds.get('R255a2 | cool upper vault, champagne at the western break')
    if golden_world is not None:
        setattr(scene, 'world', golden_world)

    # Disable afternoon sun in memory only without modifying collections
    for obj in list(scene.objects):
        if obj.type == 'LIGHT':
            dt = getattr(obj, 'data')
            if dt.type == 'SUN':
                obj.hide_render = True
                obj.hide_viewport = True

    sun_data = getattr(bpy.data.lights, 'new')('Reel | Golden Hour Sun', type='SUN')
    setattr(sun_data, 'energy', 13.6)
    sun_data.angle = math.radians(0.62)
    sun_data.color = (1.0, 0.732, 0.452)
    sun_obj = getattr(bpy.data.objects, 'new')('Reel | Golden Hour Sun', sun_data)
    sun_obj.rotation_euler = (math.radians(75.0), 0.0, math.radians(-69.0))
    getattr(scene.collection.objects, 'link')(sun_obj)

    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.view_settings.exposure = 0.16
    scene.view_settings.gamma = 1.0


def configure_cycles_gpu(scene, width, height, samples):
    scene.render.engine = 'CYCLES'
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.use_persistent_data = True

    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.025 if samples >= 32 else 0.045
    scene.cycles.use_denoising = True
    try:
        scene.cycles.denoiser = 'OPENIMAGEDENOISE'
    except Exception:
        pass
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 3
    scene.cycles.transmission_bounces = 4
    scene.cycles.transparent_max_bounces = 6
    scene.cycles.volume_bounces = 0
    if hasattr(scene.cycles, 'sample_clamp_indirect'):
        scene.cycles.sample_clamp_indirect = 8.0

    prefs = bpy.context.preferences.addons['cycles'].preferences
    selected = 'CPU'
    for fam in ('OPTIX', 'CUDA', 'HIP', 'ONEAPI'):
        try:
            prefs.compute_device_type = fam
            prefs.get_devices()
            devs = [d for d in prefs.devices if d.type == fam]
            if devs:
                for d in prefs.devices:
                    d.use = (d.type == fam)
                scene.cycles.device = 'GPU'
                selected = fam
                break
        except Exception:
            pass
    if selected == 'CPU':
        scene.cycles.device = 'CPU'
    print(f'RENDER_DEVICE: {selected} | {width}x{height} | samples={samples}', flush=True)


def eval_shot_pose(shot, u):
    # Subtle ease on endpoints while keeping steady architectural glide
    t = 0.15 * smoothstep(u) + 0.85 * u
    loc = catmull_rom(shot['cam_pts'], t)
    tgt = catmull_rom(shot['tgt_pts'], t)
    lens = shot['lens_start'] + (shot['lens_end'] - shot['lens_start']) * t
    return loc, tgt, lens


def verify_shot_clearance(scene, shot, samples=25):
    """Check 6-axis clearance and line-of-sight along the shot spline."""
    dg = bpy.context.evaluated_depsgraph_get()
    dirs = [
        Vector((1, 0, 0)), Vector((-1, 0, 0)),
        Vector((0, 1, 0)), Vector((0, -1, 0)),
        Vector((0, 0, 1)), Vector((0, 0, -1)),
    ]
    min_clear = 999.0
    min_ground = 999.0
    los_blocked = 0
    for i in range(samples):
        u = i / max(1, samples - 1)
        loc, tgt, _ = eval_shot_pose(shot, u)
        for d in dirs:
            hit, hloc, _, _, obj, _ = scene.ray_cast(dg, loc, d, distance=15.0)
            if hit:
                dist = (hloc - loc).length
                if d.z < -0.5:
                    min_ground = min(min_ground, dist)
                else:
                    min_clear = min(min_clear, dist)
        vec = tgt - loc
        vlen = vec.length
        if vlen > 1.0:
            hit, hloc, _, _, obj, _ = scene.ray_cast(dg, loc, vec.normalized(), distance=min(12.0, vlen * 0.5))
            if hit and (hloc - loc).length < 4.0:
                los_blocked += 1
    print(
        f"CLEARANCE {shot['slug']}: min_lateral={min_clear:.2f}m, "
        f"min_ground={min_ground:.2f}m, near_los_blocks={los_blocked}",
        flush=True,
    )
    return min_clear, min_ground, los_blocked


def encode_mp4(frame_dir, fps, out_mp4, fade_frames=12):
    ff = shutil.which('ffmpeg')
    if not ff:
        raise FileNotFoundError('ffmpeg not found in PATH')
    pngs = sorted(frame_dir.glob('frame_*.png'))
    if not pngs:
        raise RuntimeError(f'No frames found in {frame_dir}')
    total = len(pngs)
    fade_out_start = max(0, total - fade_frames)
    vf = f'fade=t=in:st=0:n={fade_frames},fade=t=out:s={fade_out_start}:n={fade_frames}'
    cmd = [
        ff, '-y', '-hide_banner', '-loglevel', 'error',
        '-framerate', str(fps),
        '-i', str(frame_dir / 'frame_%05d.png'),
        '-vf', vf,
        '-c:v', 'libx264',
        '-preset', 'slow',
        '-crf', '17',
        '-pix_fmt', 'yuv420p',
        '-movflags', '+faststart',
        str(out_mp4),
    ]
    proc_run = getattr(subprocess, 'run')
    proc_run(cmd, check=True)
    print(f'MP4_READY: {out_mp4} ({total} frames @ {fps} fps)', flush=True)


def main():
    opts = parse_args()
    mode = opts['mode']
    scene = bpy.context.scene
    assert getattr(scene, 'name').startswith('R256 |'), f"Unexpected active scene: {getattr(scene, 'name')}"

    setup_golden_hour(scene)

    if mode == 'keyframes':
        width = opts['width'] or 1280
        height = opts['height'] or 720
        samples = opts['samples'] or 20
        out_dir = opts['out_dir'] or (ROOT / 'renders/golden_reel_keyframes')
    elif mode == 'preview':
        width = opts['width'] or 1280
        height = opts['height'] or 720
        samples = opts['samples'] or 16
        fps = opts['fps'] or 12
        out_dir = opts['out_dir'] or (ROOT / 'renders/golden_reel_preview')
    elif mode == 'final':
        width = opts['width'] or 1920
        height = opts['height'] or 1080
        samples = opts['samples'] or 32
        fps = opts['fps'] or 24
        out_dir = opts['out_dir'] or (ROOT / 'renders/golden_reel_final')
    else:
        raise ValueError(f'Unknown mode: {mode}')

    out_dir.mkdir(parents=True, exist_ok=True)
    configure_cycles_gpu(scene, width, height, samples)

    cam_data = getattr(bpy.data.cameras, 'new')('Reel | Cinema Cam')
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 0.25
    cam_data.clip_end = 4500.0
    cam_obj = getattr(bpy.data.objects, 'new')('Reel | Cinema Cam', cam_data)
    getattr(scene.collection.objects, 'link')(cam_obj)
    setattr(scene, 'camera', cam_obj)

    active_shots = [s for s in SHOTS if not opts['shots'] or s['id'] in opts['shots']]

    # Verify clearance on all active shots first
    for shot in active_shots:
        verify_shot_clearance(scene, shot)

    t0 = time.time()
    rendered_count = 0

    if mode == 'keyframes':
        for shot in active_shots:
            for tag, u in (('start', 0.0), ('mid', 0.5), ('end', 1.0)):
                loc, tgt, lens = eval_shot_pose(shot, u)
                cam_obj.location = loc
                cam_obj.rotation_euler = (tgt - loc).to_track_quat('-Z', 'Y').to_euler()
                cam_data.lens = lens
                fp = out_dir / f"{shot['slug']}_{tag}.png"
                scene.render.filepath = str(fp)
                st = time.time()
                bpy.ops.render.render(scene=getattr(scene, 'name'), write_still=True)
                rendered_count += 1
                print(f"KEYFRAME_OK {getattr(fp, 'name')} ({time.time() - st:.2f}s)", flush=True)
        print(f"ALL_KEYFRAMES_DONE: {rendered_count} frames in {time.time() - t0:.1f}s", flush=True)
        return

    # Full sequence rendering (preview or final) with resume support
    frames_dir = out_dir / 'frames'
    frames_dir.mkdir(parents=True, exist_ok=True)
    global_idx = 1
    for shot in active_shots:
        n_frames = max(2, int(round(shot['seconds'] * fps)))
        for k in range(n_frames):
            u = k / max(1, n_frames - 1)
            fp = frames_dir / f'frame_{global_idx:05d}.png'
            if not (fp.exists() and fp.stat().st_size > 8192):
                loc, tgt, lens = eval_shot_pose(shot, u)
                cam_obj.location = loc
                cam_obj.rotation_euler = (tgt - loc).to_track_quat('-Z', 'Y').to_euler()
                cam_data.lens = lens
                scene.render.filepath = str(fp)
                st = time.time()
                bpy.ops.render.render(scene=getattr(scene, 'name'), write_still=True)
                rendered_count += 1
                if k == 0 or k == n_frames - 1 or (k + 1) % max(1, fps) == 0:
                    print(
                        f"FRAME {global_idx:05d} ({shot['slug']} {k + 1}/{n_frames}) "
                        f"{time.time() - st:.2f}s",
                        flush=True,
                    )
            global_idx += 1

    out_mp4 = out_dir / f'KCL_Strand_Aldwych_Temple_GoldenHour_{mode}_{width}x{height}_{fps}fps.mp4'
    encode_mp4(frames_dir, fps, out_mp4, fade_frames=max(6, int(fps * 0.6)))
    print(f"REEL_COMPLETE: rendered={rendered_count} new frames, total_time={time.time() - t0:.1f}s", flush=True)


if __name__ == '__main__':
    main()
