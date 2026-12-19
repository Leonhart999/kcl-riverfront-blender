"""Independent whole-route geometry and optical-continuity validation."""
import bpy,sys,json,math
from pathlib import Path
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
import kcl_cameras as kc
s=bpy.context.scene
a=s.objects['CAM_06_Walk']; b=s.objects['CAM_07_ToWaterloo']; c=s.objects['CAM_12_Continuous']
a1=int(a['walk_last']); b0=int(b['walk_first'])
def state(o,frame):
 s.frame_set(frame)
 deps=bpy.context.evaluated_depsgraph_get(); eo=o.evaluated_get(deps)
 return eo.matrix_world.copy(),eo.calc_matrix_camera(deps,x=1920,y=1152,scale_x=1,scale_y=1).copy()
def difference(l,r):
 return max(abs(l[i][j]-r[i][j]) for i in range(4) for j in range(4))
s1=state(a,a1);s2=state(b,b0);s3=state(c,int(c['walk_splice']))
delta1=[difference(l,r) for l,r in zip(s1,s2)]
delta2=[difference(l,r) for l,r in zip(s1,s3)]
j=kc.audit_route(c,spacing=.10,detailed=True)
out={'file':bpy.data.filepath,'stills':[o.name for o in s.objects if o.type=='CAMERA' and 'walk_last' not in o],
'bridge_splice':{'source_matrix_delta':delta1,'joined_matrix_delta':delta2,'splice_frame':int(c['walk_splice'])},
'full_frames':int(c['walk_last'])-int(c['walk_first'])+1,'walk_seconds':c['walk_seconds'],'audit':j}
dest=root/'logs'/('CONTINUOUS_'+Path(bpy.data.filepath).stem+'.json')
dest.write_text(json.dumps(out,ensure_ascii=False,indent=2,default=str),encoding='utf8')
print('CONTINUOUS_OK',j['sample_checks_pass'],j['samples'],j['flags'],delta1,delta2,flush=True)
if not j['sample_checks_pass'] or max(delta1+delta2)>1e-6:raise SystemExit(5)
