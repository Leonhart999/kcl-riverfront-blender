"""Verify resumed Colab downloads, including intermediate backups."""
from assemble_t4 import *
import zipfile, sys, re
dl=Path.home()/'Downloads'
def load_zip(p):
    with zipfile.ZipFile(p) as z:
        for name,hashcode,size in json.loads(z.read('manifest.json')):
            assert re.fullmatch(r'KCL_T4_[0-9]{3}_[0-9]{3}\.mp4',name)
            a,b=map(int,name[:-4].split('_')[2:])
            assert 50<=a<b<=262
            data=z.read(name)
            assert len(data)==size and hashlib.sha256(data).hexdigest()==hashcode
            target=parts/name
            if target.is_file():
                assert sha(target)==hashcode
            else:
                target.write_bytes(data)
                validate(target,b-a)
            print('Verified',name,hashcode,flush=True)
            if (a,b) in cuts:(parts/f'part{b}.json').write_text(json.dumps([name,hashcode,size]))
        if 'flight.log' in z.namelist():
            log=z.read('flight.log')
            assert b'COURTS_R259C' in log and b'COMPLETED' in log
            (parts/'resumed.log').write_bytes(log)
if len(sys.argv)>1:
    archive=next(p for p in dl.glob('KCL_259c_finish*.zip') if sha(p)==sys.argv[1])
    load_zip(archive)
    finish()
else:
    for p in sorted(dl.glob('KCL_259c_[0-9]*.zip')):
        load_zip(p)
    k=0
    for p in sorted(parts.glob('KCL_T4_*.mp4')):
        a,b=map(int,p.stem.split('_')[2:])
        if a<=k and k<b:
            validate(p,b-a)
            k=b
    print('Local consecutive frames',k)

