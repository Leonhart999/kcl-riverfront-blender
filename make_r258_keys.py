"""Save a review copy of R258 with the five Colab cameras on separate timeline markers."""
from pathlib import Path
import bpy,sys
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
from render_golden_shots_pack import SHOTS,setup_golden_hour,_m_cam as m
s=bpy.context.scene
assert bpy.data.filepath.endswith('R258_AfterRain.blend')
setup_golden_hour(s)
m.configure_cycles_cinema(s,1920,1080,32)
s.render.fps=30
s.frame_start=1;s.frame_end=15
s.timeline_markers.clear()
shots={k['id']:k for k in m.upgrade_shots_cinematography(SHOTS)}
coll=bpy.data.collections.new("R258 | Review cameras")
s.collection.children.link(coll)
keys=[(5,.5,'Strand'),(1,.80,'Junction'),(13,.5,'Embankment'),(5,.83,'St Clement'),(4,.32,'Waterloo')]
for i,(sid,u,desc) in enumerate(keys):
    shot=shots[sid]
    name=f'R258 | {i+1:02d} {desc}'
    d=bpy.data.cameras.new(name);d.clip_start=.25;d.clip_end=18000;d.sensor_width=36
    c=bpy.data.objects.new(name,d);coll.objects.link(c)
    center=i*3+2
    mk=s.timeline_markers.new(name,frame=center-1);mk.camera=c
    for k in (-1,0,1):
        m.apply_cinema_camera_frame(c,d,shot,u+k/180,frame_idx=center+k)
        m.apply_shot_scene_settings(s,shot,base_exposure=.12)
        s.render.keyframe_insert('motion_blur_shutter',frame=center+k)
        s.view_settings.keyframe_insert('exposure',frame=center+k)
    if i==0:first=c
s.frame_set(2);s.camera=first
for screen in bpy.data.screens:
    for a in screen.areas:
        if a.type=='VIEW_3D':
            sp=a.spaces.active
            sp.clip_end=18000
            sp.region_3d.view_perspective='CAMERA'
            sp.overlay.show_overlays=False
s.render.filepath="//../renders/colab_t4_r258/local_"
s['Review frames']='02 Strand, 05 junction, 08 river, 11 church, 14 bridge'
for frame in [2,5,8,11,14]:
    s.frame_set(frame)
    print('CHECK CAMERA',frame,s.camera.name,s.view_settings.exposure,s.render.motion_blur_shutter,flush=True)
    assert s.camera.name.endswith(keys[(frame-2)//3][2])
s.frame_set(2)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(root/'versions/KCL_Riverfront_dotR258_GoldenKeys.blend'),compress=True)

