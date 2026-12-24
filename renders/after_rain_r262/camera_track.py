# Editable native 30 fps cut. Retain shot-boundary handles, and archive the shorter source markers in metadata.
import csv,copy
import sys as _sys
root=wd.parents[1];_sys.path.insert(0,str(root))
from render_golden_shots_pack import SHOTS,_m_cam as mv_cam,_apply_cinema_camera as apply_orig
source_shots={v['id']:v for v in SHOTS}
cinematic={v['id']:v for v in mv_cam.upgrade_shots_cinematography(SHOTS)}
study=getjs('../after_rain_r261/plan')
agroup('13 Cameras / Full reel')
s['R262_previous_cameras']=json.dumps([(m.frame,m.name,m.camera.name if m.camera else '')for m in s.timeline_markers],ensure_ascii=False)
for m in list(s.timeline_markers):s.timeline_markers.remove(m)
s.frame_start=1;s.frame_end=1800;s.frame_step=1;s.use_preview_range=False
s.render.filepath='//../renders/after_rain_r262/sequence/R262_'
s.render.threads_mode='FIXED';s.render.threads=4
s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.image_settings.color_depth='16'
s.render.use_overwrite=False
s.render.use_persistent_data=True
s.cycles.denoising_use_gpu=True
def newcam(name):
 d=D.cameras.new('R262 | '+name)
 cam=D.objects.new('R262 | '+name,d);attach(cam)
 d.clip_start=.25;d.clip_end=18000;d.sensor_width=36;d.display_size=1.42;d.passepartout_alpha=.93
 return cam
def setprops(c,f):
 loc,rot,lens,sx,sy,width,enabled,dist,stop,blades=f
 d=c.data;c.location=loc;c.rotation_euler=Euler(rot,'XYZ')
 d.lens=lens;d.shift_x=sx;d.shift_y=sy;d.sensor_width=width
 d.dof.use_dof=enabled;d.dof.focus_distance=dist;d.dof.aperture_fstop=stop;d.dof.aperture_blades=blades
def attrs(c):
 d=c.data
 return [list(c.location),list(c.rotation_euler),d.lens,d.shift_x,d.shift_y,d.sensor_width,d.dof.use_dof,d.dof.focus_distance,d.dof.aperture_fstop,d.dof.aperture_blades]
def raw(c,i,u):
 d=c.data;d.shift_x=0;d.shift_y=0;d.sensor_width=36
 apply_orig(c,d,source_shots[i],max(0,min(1,u)))
 return attrs(c)
def upgrade(c,i,u,mag=1.):
 d=c.data;d.shift_x=0;d.shift_y=0;d.sensor_width=36
 mv_cam.apply_cinema_camera_frame(c,d,cinematic[i],max(0,min(1,u)))
 row=attrs(c)
 for j in [2,3,4]:row[j]*=mag
 return row
def spread(v):
 return np.array(v[0]+v[1]+v[2:5]+v[7:9],np.float64)
def assemble(t,v):
 return [list(t[:3]),list(t[3:6]),*t[6:9],v[5],v[6],t[9],t[10],v[9]]
def approach(c,k):
 # The former 5 s hold now tracks along the traffic-free section of Strand.
 A=upgrade(c,5,.5)
 B=raw(c,5,49/71);B1=raw(c,5,49.4/71)
 z=max(0.,min(1.,k/180.))
 a=spread(A);b=spread(B);d=(spread(B1)-b)*180
 exp=(d[0]/max(.5,b[0]-a[0])-.264)/.868
 t=.132*z*z+.868*z**max(2.1,min(7.,exp))
 q=a+(b-a)*t
 # Match the next take's tangent. Curvature in the track is separate from the lens transition.
 for i in range(1,len(q)):
    q[i]=a[i]+(b[i]-a[i])*z*z*(3-2*z)+d[i]*z*z*(z-1.)
 return assemble(q,A)
def finish_curve(c,k):
 # The 54 and 57 s reference images are exact anchors. Match incoming tangents, then ease out.
 A=study['54']['poses'][1];B=study['57']['poses'][1]
 a=spread(A);b=spread(B);u=k/90.
 if u>1:
    u=min(1.,(u-1.)*90/89)
    out=b.copy();t=(1.-(1.-u*u)**2)
    out[6]-=.482*t;out[8]*=out[6]/b[6]
    return assemble(out,B)
 tangent=90*(a-spread(study['54']['poses'][0]))
 t=np.clip(u,0.,1.)
 out=a+(b-a)*t*t*(3-2*t)+tangent*t*(1-t)**2
 # cubic-constrained speed on position, suppress any tiny end reversal
 out[:3]=a[:3]+(b[:3]-a[:3])*(1-(1-t)**3)
 out[9]=a[9]+(b[9]-a[9])*(1-(1-t)**3)
 return assemble(out,A)
def pose(c,start,k):
 if start==0:return upgrade(c,13,.5,1.075-.0005*k)
 if start==712:return upgrade(c,5,.5-.23*max(0.,1-k/112)**1.65)
 if start==825:return approach(c,k)
 if start==975 and k<30:return approach(c,k+150)
 if start==1238:
    row=copy.deepcopy(study['43']['poses'][1])
    row[2]=50.*(1.02+.0008*k)
    row[0]=[74.31,-73.22,9.45]
    row[1][0]-=.0121
    return row
 if start==1500 and k>=120:return finish_curve(c,k-120)
 if start==1650:return finish_curve(c,k+30)
 return raw(c,int(src),(int(entry['src_in'])+k*.4)/71.)
def attach_action(cam,start,data):
 rows=np.array([spread(v) for v in data])
 rows[:,3:6]=np.unwrap(rows[:,3:6],axis=0)
 frames=np.arange(start,start+len(data),dtype=np.float32)
 for ob,keys in [(cam,[('location',3),('rotation_euler',3)]),(cam.data,[('lens',1),('shift_x',1),('shift_y',1),('dof.focus_distance',1),('dof.aperture_fstop',1)])]:
    ob.animation_data_create();act=D.actions.new(ob.name+' • '+('Body' if ob==cam else 'Optics'))
    ob.animation_data.action=act
    if ob==cam:ix=0
    else:ix=6
    for key,l in keys:
        for j in range(l):
            curve=act.fcurves.new(data_path=key,index=j)
            curve.keyframe_points.add(len(frames))
            curve.keyframe_points.foreach_set('co',np.column_stack((frames,rows[:,ix])).astype(np.float32).ravel())
            for point in curve.keyframe_points:point.interpolation='LINEAR'
            curve.update();ix+=1
def templecam(original,name,delta):
 src=active(original)
 assert not src.parent and not src.constraints
 o=src.copy();o.data=src.data.copy();attach(o)
 o.name='R262 | '+name;o.data.name=o.name
 for ob in (o,o.data):
    if not ob.animation_data or not ob.animation_data.action:continue
    action=ob.animation_data.action.copy();ob.animation_data.action=action
    action.name=ob.name+' • retimed'
    for f in action.fcurves:
        for k in f.keyframe_points:
            k.co.x+=delta;k.handle_left.x+=delta;k.handle_right.x+=delta
        f.update()
 o.data.dof.focus_object=None
 return o

def mark(s,name,frame,cam=None):
 m=s.timeline_markers.new(name,frame=frame)
 if cam:m.camera=cam
 return m
cut=[]
with (wd.parent/'temple_r259/edit.csv').open(encoding='utf-8-sig')as f:
 for idx,entry in enumerate(csv.DictReader(f)):
    t0_cam,t1_cam=int(entry['in_30']),int(entry['out_exclusive_30'])
    src=entry['source']
    name=f"{idx+1:02d} "+({825:'Strand drift',1650:'River • ease out'}.get(t0_cam,entry['shot']))
    if t0_cam in (450,600):
        cam=templecam('Roof | Temple' if t0_cam==450 else 'R261 | Eastward continuation',name,300 if t0_cam==450 else 150)
    else:
        cam=newcam(name)
        r=[pose(cam,t0_cam,k) for k in range(-1,t1_cam-t0_cam+1)]
        setprops(cam,r[1]);attach_action(cam,t0_cam,r)
        for i,row in enumerate(r[1:-1]):
            cut.append((t0_cam+1+i,spread(row).astype(float).tolist()))
    mark(s,name,t0_cam+1,cam)
    stats['edit shots']+=1
for sec in [38,40,41,54,57]:
 frame=1+30*sec
 mark(s,'◇ %02ds'%sec,frame)
 s.frame_set(frame)
 a0=spread(attrs(s.camera));check=spread(study[str(sec)]['poses'][1])
 err=np.abs(a0-check)
 log('Pose check',sec,s.camera.name,round(float(err.max()),6))
 assert np.max(err)<.002,(sec,err)
stats['verified frame anchors']=5
s.frame_set(1201)
s['R262_baseline']='Golden Glass | HDRI • sun • cloud volume • Catmull atmospheric grade | uncaptioned'
s['R262_edit']='30 fps. Cut markers are active. Shot 04-05 use the source animation. Review 1141,1201,1231,1621,1711.'
# Source views are kept for side by side work, with no linked files or run-on-open scripts.
dump('track',cut)
log('R262 1800 frame cut, authored cameras',stats['edit shots'])

