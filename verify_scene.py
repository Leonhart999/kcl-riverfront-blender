import bpy, sys, json, hashlib, time
from pathlib import Path
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
import kcl_cameras
S=bpy.context.scene
cam=next((c for c in S.objects if c.type=='CAMERA' and c.name.endswith('_Walk')),None)
names=[o.name for o in S.objects if o.type=='CAMERA']
result={'filepath':bpy.data.filepath,'cameras':names,'objects':len(S.objects),'fps':S.render.fps,'master_camera':S.camera.name if S.camera else None,'route':kcl_cameras.audit_route(cam,spacing=.20,detailed=True) if cam else {'error':'missing camera'},'images':kcl_cameras.image_audit()}
secondary=next((c for c in S.objects if c.type=='CAMERA' and c.name=='CAM_07_ToWaterloo'),None)
if secondary is not None: result['secondary_route']=kcl_cameras.audit_route(secondary,spacing=.20,detailed=True)
out=root/'logs'/('QA_'+Path(bpy.data.filepath).stem+'.json')
out.write_text(json.dumps(result,indent=2,default=str),encoding='utf8')
print('QA_FILE',out,flush=True)
print('QA_CAMERA_NAMES',names,flush=True)
print('QA_ROUTE_KEYS',list(result['route']),flush=True)
