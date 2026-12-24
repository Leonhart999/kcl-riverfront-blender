from pathlib import Path
import sys,bpy,time,json
wd=Path(__file__).resolve().parent
mode,*indices=sys.argv[sys.argv.index('--')+1:]
assert mode in ['preview','final','test']
p=bpy.context.preferences.addons['cycles'].preferences
p.compute_device_type='OPTIX'
p.get_devices()
for dev in p.devices:
    dev.use=dev.type=='OPTIX'
    print('DEVICE',dev.name,dev.type,dev.use)
assert any(d.use for d in p.devices)
s=bpy.context.scene
assert s.render.engine=='CYCLES' and s.cycles.device=='GPU'
assert s.cycles.volume_bounces==2 and s.cycles.samples==32
assert s.render.resolution_percentage==100 and s.render.use_compositing
if mode=='preview':s.render.resolution_percentage=50;s.cycles.samples=6
if mode=='test':s.cycles.samples=10
s.render.use_persistent_data=False
out=wd/mode;out.mkdir(exist_ok=True)
for i in indices:
    k=int(i)
    assert 150<=k<=261
    s.frame_set(k+301)
    assert s.camera.name.startswith("R260")
    s.render.filepath=str(out/f'R260_{k/30:.1f}s.png')
    print('START',k,s.frame_current,s.camera.name,[round(v,2) for v in s.camera.location],s.cycles.samples,flush=True)
    t=time.perf_counter()
    bpy.ops.render.render(write_still=True)
    print('DONE',k,'elapsed',round(time.perf_counter()-t,1),flush=True)

