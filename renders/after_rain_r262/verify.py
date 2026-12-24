"""Read only verification of a set of final, ungraded Blender files."""
import os, ctypes, json, struct, zlib, hashlib, re, sys, csv
from pathlib import Path
if os.name=='nt':
    k=ctypes.WinDLL('kernel32');k.GetCurrentProcess.restype=ctypes.c_void_p
    k.SetPriorityClass(ctypes.c_void_p(k.GetCurrentProcess()),64)
import numpy as np
import cv2
cv2.setNumThreads(2)
root=Path(__file__).resolve().parent
os.chdir(root)
tag=sys.argv[1] if len(sys.argv)>1 else 'final'
numbers=(38,40,41,54,57)
def sha(p):
    with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def verify_png(raw):
    assert raw[:8]==b'\x89PNG\r\n\x1a\n'
    pos=8;end=False
    info={}
    while pos<len(raw):
        start=pos;length,kind=struct.unpack_from('>I4s',raw,start)
        data=raw[start+8:start+8+length]
        target,=struct.unpack_from('>I',raw,start+8+length)
        assert zlib.crc32(kind+data)==target
        pos+=12+length
        if kind==b'IHDR':assert struct.unpack('>IIBBBBB',data)==(1920,1080,16,2,0,0,0)
        if kind==b'IEND':end=True;break
        if kind==b'tEXt':
            v=data.split(b'\x00',1)
            if len(v)==2:info[v[0].decode(errors='replace')]=v[1].decode(errors='replace')
    assert end and pos==len(raw)
    return info
def levels(a8):
    p=np.array([[605,287],[1030,161]])
    return dict(black_percent=round(100*float(np.all(a8<9,axis=2).mean()),5),
        hot_percent=round(100*float(np.all(a8>242,axis=2).mean()),5),
        meanRGB=np.round(a8.mean(axis=(0,1)),3).tolist(),
        test_points=a8[p[:,1],p[:,0],:].tolist())
def img(p):
    a=cv2.imread(str(p),cv2.IMREAD_UNCHANGED)
    assert a.dtype==np.uint16 and a.shape==(1080,1920,3)
    return (a[:,:,::-1]>>8).astype('uint8')
log=(root/(tag+'.log')).read_text(encoding='utf-8-sig',errors='replace')
assert 'BACKEND OPTIX NVIDIA GeForce RTX 4090 Laptop GPU' in log and 'PRIORITY 64 WDDM 0' in log
assert 'COMPLETE' in log and log.count('Sample 32/32')>=5 and 'PROFILE 32 8 2 0.048' in log
assert 'Traceback' not in log
meta=json.loads(Path('build_stats.json').read_text(encoding='utf8'))
paths=[root.parents[1]/'versions'/n for n in ['KCL_Riverfront_dotR261_Golden_Glass.blend','KCL_Riverfront_dotR262_After_Rain.blend']]
report=dict(source_sha256=sha(paths[0]),project_sha256=sha(paths[1]),project_size=paths[1].stat().st_size,build=meta,
 gpu='OptiX / RTX 4090 Laptop GPU',process_priority='Idle 64',wddm_class=0,spp=32,adaptive=False,format='RGB PNG 16 bits/channel',frames=[])
assert report['source_sha256']=='9581db28d4a28f71fb3ef480d2db3745b5700494372761c9c1d24aab7b657c8e'
for sec in numbers:
    fn=f'{sec:02d}s.png'
    path=root/tag/fn; h=sha(path)
    stamp=verify_png(path.read_bytes())
    data=img(path);ref=img(root.parent/'after_rain_r261'/'frames'/fn)
    before=levels(ref);now=levels(data)
    match=re.search(rf'DONE {sec} ([\d.]+) {h}',log)
    assert match and f'MATCH {sec} 'in log and f'START {sec} {sec*30+1} R262 |' in log
    mat=round(float(cv2.absdiff(data,ref).mean()),3)
    assert mat>.75 and now['meanRGB'][0]>now['meanRGB'][2]+7
    if sec==40:assert now['black_percent']<.2 and min(min(v) for v in now['test_points'])>16
    entry=dict(second=sec,scene_frame=sec*30+1,file=str(path.relative_to(root)),sha256=h,size=path.stat().st_size,render_seconds=float(match.group(1)),R261=before,R262=now,mean_abs_difference=mat,metadata=stamp)
    print(sec,'mean diff',mat,'black',before['black_percent'],now['black_percent'],'color',now['meanRGB'],'t',entry['render_seconds'])
    if sec==40:print('north',before['test_points'],now['test_points'])
    report['frames'].append(entry)
assert len(set(v['sha256']for v in report['frames']))==5
assert not list(Path(tag).glob('*.part.png'))
Path('verification.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf8')
print('OK')

