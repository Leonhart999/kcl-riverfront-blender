"""Run inside Blender, on a verified blend. Creates an optional true 12 fps continuous-route preview with explicitly initialized GPU or CPU."""
import bpy, sys, subprocess, shutil, os
from pathlib import Path
root=Path(__file__).resolve().parent
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
if not bpy.data.filepath or not args:
    raise SystemExit('Open the verified .blend and pass -- CAM_06_Walk [start] [seconds].')
name=args[0]
if name not in ('CAM_06_Walk','CAM_07_ToWaterloo','CAM_12_Continuous'):
    raise ValueError(name)
S=bpy.context.scene; S.camera=bpy.data.objects[name]
start=int(args[1]) if len(args)>1 else 2924
seconds=float(args[2]) if len(args)>2 else 12
if not (1<=start<=int(S.camera.get('walk_last',S.frame_end)) and 1<=seconds<=24):
    raise ValueError('Use 1–24 seconds.')
blend=Path(bpy.data.filepath).stem
out=root/'renders'/f'{blend}_{name}_{start}_walk_preview.mp4'
if out.is_file():
    raise FileExistsError(out)
ff=shutil.which('ffmpeg')
if not ff:
    raise FileNotFoundError('ffmpeg (needed for the MP4). No render was started.')
frames=out.with_suffix('')
frames.mkdir(exist_ok=True)
S.render.image_settings.file_format='PNG'
S.render.resolution_x=1280;S.render.resolution_y=720;S.render.resolution_percentage=75
S.cycles.samples=12
try:
    prefs=bpy.context.preferences.addons['cycles'].preferences
    active=False
    for family in ('OPTIX','CUDA','HIP','ONEAPI'):
        try:
            prefs.compute_device_type=family
            prefs.get_devices()
            devices=[d for d in prefs.devices if d.type==family]
            if devices:
                for d in prefs.devices:d.use=(d.type==family)
                S.cycles.device='GPU'; active=True
                print('EXCERPT_DEVICE',family,flush=True);break
        except Exception:pass
    if not active:S.cycles.device='CPU'
except Exception:S.cycles.device='CPU'
if hasattr(S.cycles,'volume_step_rate'):S.cycles.volume_step_rate=2.5
if hasattr(S.cycles,'volume_bounces'):S.cycles.volume_bounces=0

S.cycles.adaptive_threshold=.075
for i,frame in enumerate(range(start,min(start+int(seconds*24),int(S.camera.get('walk_last',S.frame_end))+1),2)):
    p=frames/f'{i:04d}.png'
    if p.is_file() and p.stat().st_size>4096:
        continue
    S.frame_set(frame); S.render.filepath=str(p)
    bpy.ops.render.render(write_still=True)
subprocess.run([ff,'-hide_banner','-loglevel','error','-n','-framerate','12','-i',str(frames/'%04d.png'),'-c:v','libx264','-pix_fmt','yuv420p','-crf','19','-movflags','+faststart',str(out)],check=True)
print('WALK_RENDER_OK',out,flush=True)
