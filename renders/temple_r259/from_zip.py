from assemble_t4 import *
import zipfile,sys
src=Path.home()/'Downloads'/'Temple_Courts_259c_T4.zip'
assert len(sys.argv)==2 and sha(src)==sys.argv[1],'Compare with KCL_COMPLETE in this dedicated Colab runtime'
with zipfile.ZipFile(src) as z:
 rows=json.loads(z.read('manifest.json'))
 assert len(rows)==len(cuts)
 for (a,b),(fn,digest,size) in zip(cuts,rows):
    assert fn==f'KCL_T4_{a:03}_{b:03}.mp4'
    data=z.read(fn)
    assert hashlib.sha256(data).hexdigest()==digest and len(data)==size
    p=parts/fn
    p.write_bytes(data)
    validate(p,b-a)
    (parts/f'part{b}.json').write_text(json.dumps([fn,digest,size]))
finish()
