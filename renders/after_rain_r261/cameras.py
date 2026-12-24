from pathlib import Path
import sys,json,csv,bpy,os
root=Path(__file__).resolve().parents[2]
wd=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
from render_golden_shots_pack import SHOTS,_m_cam as m,_apply_cinema_camera
orig={s['id']:s for s in SHOTS}
shots={k['id']:k for k in m.upgrade_shots_cinematography(SHOTS)}
s=bpy.context.scene
d=bpy.data.cameras.new('After Rain')
d.sensor_width=36;d.clip_start=.25;d.clip_end=18000
cam=bpy.data.objects.new('Study',d)
s.collection.objects.link(cam)
# Bring over only the original camera for the Embankment still
with bpy.data.libraries.load(str(root/'versions/KCL_Riverfront_dotR255a2_GoldenHourCinematicPlus.blend')) as (src,dst):
    dst.objects=['CAM_R253_Embankment_50mm_GodRays']
emb=dst.objects[0];s.collection.objects.link(emb);s.frame_set(1);bpy.context.view_layer.update()
print('EMBANKMENT',emb.location,emb.matrix_world.translation,emb.data.lens,emb.data.sensor_width,emb.constraints[:],emb.data.dof.focus_object)
def attrs(ob,zoom=1):
    d=ob.data
    if ob==cam:loc,rot=tuple(cam.location),tuple(cam.rotation_euler)
    else:loc,rot=tuple(ob.matrix_world.translation),tuple(ob.matrix_world.to_euler())
    focus=(ob.matrix_world.translation-d.dof.focus_object.matrix_world.translation).length if d.dof.focus_object else d.dof.focus_distance
    return [loc,rot,d.lens*zoom,d.shift_x*zoom,d.shift_y*zoom,d.sensor_width,d.dof.use_dof,focus,d.dof.aperture_fstop,d.dof.aperture_blades]
def pose(id,u,zoom=1):
    d.shift_x=d.shift_y=0;d.sensor_width=36
    m.apply_cinema_camera_frame(cam,d,shots[id],min(max(u,0),1))
    return attrs(cam,zoom)
timeline={}
with (wd.parent/'temple_r259/edit.csv').open(encoding='utf-8-sig') as handle:
 for row in csv.DictReader(handle):
    a,b=int(row['in_30']),int(row['out_exclusive_30'])
    src=row['source']
    for sec in range(60):
        j=sec*30-a
        if j<0 or j>=b-a:continue
        def ev(k):
            if src.isdigit():
                d.shift_x=d.shift_y=0;d.sensor_width=36
                _apply_cinema_camera(cam,d,orig[int(src)],(int(row['src_in'])+k*12/30)/71)
                return attrs(cam)
            if a==0:return pose(13,.5,1.075-.0005*k)
            if a==712:return pose(5,.5-.23*max(0.,1-k/112)**1.65)
            if a==825:return pose(5,.5)
            if a==1238:return attrs(emb,1.02+.0008*k)
            if a==1650:return pose(14,1,1.057-.00038*k)
            if a in (450,600):return None
            raise ValueError(src)
        timeline[sec]={'name':row['shot'],'src':src,'offset':j,'poses':[ev(j+i) for i in (-1,0,1)]}
assert len(timeline)==60 and set(timeline)==set(range(60))
(wd/'plan.json').write_text(json.dumps(timeline,indent=1))
for k,v in timeline.items():
 if k in (0,5,10,24,28,33,35,38,42,45,50,55):print(k,v['name'],v['poses'][1][:3])

