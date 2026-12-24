"""Non-destructive golden-light study. Use R261 as input. No geometry or camera edits."""
from pathlib import Path
import os, math, time, sys, bpy, ctypes
assert bpy.app.background
wd=Path(__file__).resolve().parent
source=Path(bpy.data.filepath)
assert source.name=='KCL_Riverfront_dotR261_Courts.blend'
if os.name=='nt':
    k32=ctypes.WinDLL('kernel32',use_last_error=True)
    k32.GetCurrentProcess.restype=ctypes.c_void_p
    pid=ctypes.c_void_p(k32.GetCurrentProcess())
    if not k32.SetPriorityClass(pid,0x40):raise ctypes.WinError(ctypes.get_last_error())
    print('PRIORITY',k32.GetPriorityClass(pid),flush=True)
s=bpy.context.scene
prefs=bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type='OPTIX'
prefs.get_devices()
for d in prefs.devices:
    d.use=(d.type=='OPTIX' and '4090' in d.name)
    print('DEVICE',d.type,d.name,d.use)
assert any(d.use for d in prefs.devices)
assert s.cycles.device=='GPU' and s.cycles.samples==32 and not s.cycles.use_adaptive_sampling
assert s.render.use_compositing and s.render.resolution_percentage==100
assert s.render.resolution_x==1920 and s.render.resolution_y==1080 and s.render.image_settings.color_depth=='16'
sun=bpy.data.objects['Pack | Golden Hour Sun'].data
sun.energy=16.65
sun.color=(1,.644,.317)
sun.angle=math.radians(.91)
world=s.world
nodes=world.node_tree.nodes
def named(label):
    return next(n for n in nodes if n.label==label)
assert any(n.type=='TEX_ENVIRONMENT' and n.image and n.image.packed_file for n in nodes)
# Keep the photographic sky and the new volumetric cloud deck. Retain a cooler
# indirect hemisphere while warming the direct sun on Portland stone and brick.
named('Rain clearing over the Strand').inputs[0].default_value=.385
bg=nodes['CWU | World Diffuse BG']
mult=bg.inputs['Color'].links[0].from_node
assert mult.operation=='MULTIPLY'
mult.inputs[1].default_value=(.781,.917,1.116)
bg.inputs[1].default_value=1.046
named('Atmospheric daylight').inputs[1].default_value=.986
cn=s.node_tree.nodes
cn['CWU | Cool-Slate Aerial Haze'].inputs[2].default_value=(.548,.625,.726,1.)
cn['CWU | Geometry Mist Depth'].inputs[4].default_value=.337
cn['CWU | Split-Tone Grade'].inputs[0].default_value=.973
cn['CWU | Halation Add'].inputs[0].default_value=.123
cn['CWU | Optical Vignette'].inputs[0].default_value=.144
s.view_settings.exposure=.048
s['R261 lighting']='Golden | R261 geometry and optics, Portland stone in late light'
s.render.filepath='//../renders/temple_r261/golden/sequence/R261_Golden_'
s.frame_set(535)
s.render.use_persistent_data=False
out=source.with_name('KCL_Riverfront_dotR261_Golden.blend')
if not out.exists():bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
print('PROFILE',s.cycles.device,s.cycles.samples,s.cycles.denoiser,s.cycles.denoising_use_gpu,tuple(sun.color),sun.energy,flush=True)
s.render.threads_mode='FIXED';s.render.threads=4
for i in sys.argv[sys.argv.index('--')+1:]:
    fr=int(i)
    assert 150<=fr<=261
    s.frame_set(fr+301)
    assert s.camera.name.startswith('R261')
    path=wd/f'R261_Golden_{fr/30:.1f}s.png'
    if path.exists():continue
    s.render.filepath=str(path)
    t=time.monotonic()
    print('START',fr,s.frame_current,flush=True)
    bpy.ops.render.render(write_still=True)
    print('DONE',fr,round(time.monotonic()-t,1),flush=True)

