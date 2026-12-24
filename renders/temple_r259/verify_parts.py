import base64,hashlib,sys,json
from pathlib import Path
from assemble_t4 import parts,cuts,sha,validate
a=int(sys.argv[1]);b=dict(cuts)[a]
t=0;d=bytearray();inputs=[]
while True:
 src=parts/f'part_{a}_{t}.txt'
 header,payload=src.read_text(encoding='utf-8-sig').splitlines()[:2]
 tag,fn,total,checksum,lo,count,hash0=header.split()
 assert fn==f'KCL_T4_{a:03}_{b:03}.mp4' and tag=='KCLMETA'
 assert int(lo)==t
 block=base64.b64decode(payload,validate=True)
 assert len(block)==int(count) and hashlib.sha256(block).hexdigest()==hash0
 d.extend(block);t+=len(block);inputs.append(src)
 if t>=int(total):break
assert len(d)==int(total) and hashlib.sha256(d).hexdigest()==checksum
file=parts/fn
file.write_bytes(d)
validate(file,b-a)
assert sha(file)==checksum
(parts/f'part{b}.json').write_text(json.dumps([fn,checksum,int(total)]))
print('Verified',fn,len(d),checksum)
for f in inputs:f.unlink()
