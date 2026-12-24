from pathlib import Path
import bpy, time, os, json, sys
s=bpy.context.scene
out=Path('./output')
out=Path(__file__).resolve().parent/'output'
out.mkdir(exist_ok=True)
device=sys.argv[-3];k=int(sys.argv[-2]);mode=sys.argv[-1]
p=bpy.context.preferences.addons['cycles'].preferences
p.compute_device_type='METAL'
p.get_devices()
for dev in p.devices:dev.use=(dev.type==device)
assert any(d.use for d in p.devices)
s.render.engine='CYCLES'
s.cycles.device='GPU' if device=='METAL' else 'CPU'
s.render.resolution_x=1920
s.render.resolution_y=1080
s.render.resolution_percentage=100
s.render.fps=30
s.render.fps_base=1.0
s.render.use_border=False
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_mode='RGB'
s.render.image_settings.color_depth='16'
s.render.image_settings.compression=12
s.render.use_persistent_data=False
s.render.use_motion_blur=True
s.render.motion_blur_shutter=.34
s.render.motion_blur_position='CENTER'
s.render.use_compositing=True
s.cycles.samples=32
s.cycles.use_adaptive_sampling=False
s.cycles.use_denoising=True
s.cycles.denoiser='OPENIMAGEDENOISE'
s.cycles.denoising_input_passes='RGB_ALBEDO_NORMAL'
s.cycles.denoising_prefilter='ACCURATE'
s.cycles.denoising_use_gpu=False
s.cycles.use_animated_seed=False
s.cycles.max_bounces=8
s.cycles.diffuse_bounces=4
s.cycles.glossy_bounces=4
s.cycles.transmission_bounces=6
s.cycles.transparent_max_bounces=8
s.cycles.volume_bounces=2
s.cycles.volume_step_rate=1.15
s.cycles.volume_max_steps=256
s.cycles.sample_clamp_indirect=10.0
s.cycles.caustics_reflective=False
s.cycles.caustics_refractive=False
s.cycles.blur_glossy=.5
s.frame_end=562
clouds=[o.name for o in s.objects if o.name.startswith('Pack |') and not o.hide_render]
assert len(clouds)>=6 and s.use_nodes
print('PROFILE',bpy.app.version_string,[(d.name,d.use) for d in p.devices],s.cycles.samples,clouds,flush=True)
frames=list(range(151,301))+list(range(451,563))
if k>=150:
    exec((Path(__file__).resolve().parent/'courts_patch.py').read_text(encoding='utf-8-sig'),{})
    s.frame_start=451
if mode=='test':
    s.render.resolution_percentage=25;s.cycles.samples=4
s.frame_set(frames[k])
print('START',s.camera.name,frames[k],s.cycles.device,s.cycles.samples,s.render.resolution_percentage,flush=True)
s.render.filepath=str(out/f'{k:03}_{device}_{mode}.png')
start=time.monotonic()
bpy.ops.render.render(write_still=True)
print('RENDERED',k,s.camera.name,s.cycles.device,time.monotonic()-start,flush=True)
