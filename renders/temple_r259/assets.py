from pathlib import Path
import json,requests
out=Path('../../assets/temple_r259')
s=requests.Session()
s.headers.update({'User-Agent':'KCL-Riverfront/1.0 (architectural render)'})
def fetch(api):
 r=s.get('https://api.polyhaven.com/'+api,timeout=25);r.raise_for_status();return r.json()
if __name__=='__main__':
 data=fetch('assets?t=textures')
 (out/'catalog.json').write_text(json.dumps(data),encoding='utf-8')
 print([k for k in data if any(w in k for w in ['slate','roof','metal','zinc','brick_wall','brick_4','plaster','galvan','shingle','concrete_floor','weathered','patina','asphalt'])])
