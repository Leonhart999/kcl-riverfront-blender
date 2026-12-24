from pathlib import Path
import sys,bpy,time
# Only this background job is deprioritised, never a running interactive Blender session.
import os
def background_budget():
    if not bpy.app.background:
        raise RuntimeError('Use Blender --background for this batch.')
    os.environ.setdefault('OIDN_NUM_THREADS','4')
    os.environ.setdefault('OIDN_MAX_MEMORY_MB','1024')
    if os.name=='nt':
        import ctypes
        win=ctypes.WinDLL('kernel32',use_last_error=True)
        win.GetCurrentProcess.restype=ctypes.c_void_p
        handle=ctypes.c_void_p(win.GetCurrentProcess())
        if not win.SetPriorityClass(handle,0x40):
            raise ctypes.WinError(ctypes.get_last_error())
        print('PRIORITY',win.GetPriorityClass(handle),flush=True)
    s=bpy.context.scene
    s.render.threads_mode='FIXED'
    s.render.threads=5
background_budget()
if sys.argv[-1]=='--check-budget':
    print('Budget ready',bpy.context.scene.render.threads,os.getenv('OIDN_NUM_THREADS'))
else:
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
    assert len([o for o in s.objects if o.name.startswith("Pack |") and not o.hide_render])>=6
    assert s.use_nodes and any(n.type=="TEX_ENVIRONMENT" and n.image and n.image.packed_file for n in s.world.node_tree.nodes)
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
        assert s.camera.name.startswith("R261")
        s.render.filepath=str(out/f'R261_{k/30:.1f}s.png')
        print('START',k,s.frame_current,s.camera.name,[round(v,2) for v in s.camera.location],s.cycles.samples,flush=True)
        t=time.perf_counter()
        bpy.ops.render.render(write_still=True)
        print('DONE',k,'elapsed',round(time.perf_counter()-t,1),flush=True)



