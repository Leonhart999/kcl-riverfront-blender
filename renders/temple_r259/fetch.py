from assets import *
from concurrent.futures import ThreadPoolExecutor
from hashlib import md5
import time
names={'roof_slates_02':'2k','roof_slates_03':'2k','brick_wall_02':'2k','metal_plate_02':'2k','concrete_floor_worn_001':'1k','asphalt_03':'1k','brick_4':'1k'}
def download(n):
    d=fetch('files/'+n)
    paths={}
    for slot in ['Diffuse','nor_gl','Rough']:
        for size in dict.fromkeys([names[n],'1k','2k']):
            try:
                j=d[slot][size]['jpg']
                f=out/Path(j['url']).name
                if not f.exists() or f.stat().st_size!=j['size']:
                    r=s.get(j['url'],timeout=45);r.raise_for_status()
                    assert len(r.content)==j['size'] and md5(r.content).hexdigest()==j['md5']
                    f.write_bytes(r.content)
                print('MAP',f.name,flush=True);paths[slot]=f.name;break
            except Exception as e:print(n,slot,size,str(e)[:85],flush=True)
    return n,paths
with ThreadPoolExecutor(5) as pool:
 result=dict(pool.map(download,names))
(out/'files.json').write_text(json.dumps(result,indent=2))

