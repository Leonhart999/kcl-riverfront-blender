from farm import *
import json
h=json.loads(Path('patch.json').read_text())[0]
rebuild="""import json,hashlib,os
with open('../KCL_RenderTest_259c/TempleFlight.blend','rb') as old,open('patch.bin','rb') as patch,open('prefix.bin','rb') as prefix,open('joined.blend','wb') as out:
 h,route=json.load(open('patch.json'))
 out.write(prefix.read())
 for which,off,n in route:
    src=[old,patch][which]
    src.seek(off)
    out.write(src.read(n))
with open('joined.blend','rb') as src:
 assert hashlib.sha256(src.read()).hexdigest()==h
os.replace('joined.blend','scene.blend')
print(h)"""
def prep(n):
 for _ in range(3):
    try:
        upload(n,wd/'patch.json','patch.json')
        upload(n,wd/'patch.bin','patch.bin')
        assert h in shell(n,"python3 - <<'PY'\n"+rebuild+"\nPY",120)
        log(n,'scene verified',h)
        return
    except Exception as e:log(n,'error',e)
with cf.ThreadPoolExecutor(3) as pool:list(pool.map(prep,nodes))

