from pathlib import Path
import sys,os,json,subprocess as sp,csv,hashlib,re
wd=Path(__file__).resolve().parent
os.chdir(wd)
if sys.platform=='win32':
 import ctypes
 k=ctypes.WinDLL('kernel32')
 k.SetPriorityClass(k.GetCurrentProcess(),0x40)
assert sorted(f.name for f in Path('frames').glob('*.png'))==[f'{i:02d}s.png' for i in range(60)]
sp.run([sys.executable,'review.py'],check=True)
rows=list(csv.DictReader(Path('frames.csv').open(encoding='utf-8-sig')))
def read(path):
 b=path.read_bytes()
 return b.decode('utf-16' if b[:2]==bytes.fromhex('fffe') else 'utf8',errors='replace')
owners={}
for p in sorted(Path('.').glob('local*.log'))+[Path('temple.log')]:
 txt=read(p)
 assert 'WDDM 0 0 0' in txt and 'PRIORITY 64' in txt
 for i,t,h in re.findall(r'(?m)^DONE (\d+) ([0-9.]+)(?: ([0-9a-f]{64}))?',txt):
    assert h=='' or h==rows[int(i)]['sha256'],i
    owners[int(i)]=('RTX 4090',t)
for mac in ['Mac1','Mac2','Mac3']:
 txt=read(Path(mac+'.txt'))
 assert 'BACKEND CPU 6' in txt and 'PROFILE 32 8 2' in txt
 for i,t,h in re.findall(r'(?m)^DONE (\d+) ([0-9.]+) ([0-9a-f]{64})',txt):
    assert int(i) not in owners and h==rows[int(i)]['sha256'],i
    owners[int(i)]=(mac,t)
assert len(owners)==59 and 20 not in owners
f=wd.parent/'temple_r261/glass/final/R261_Glass_5.0s.png'
assert hashlib.file_digest(f.open('rb'),'sha256').hexdigest()==rows[20]['sha256']
owners[20]=('R261 Glass / 451','')
with open('render_record.csv','w',encoding='utf-8-sig',newline='') as fh:
 w=csv.DictWriter(fh,fieldnames=list(rows[0])+['device','seconds_to_render'])
 w.writeheader()
 for i,r in enumerate(rows):
    device,t=owners[i]
    w.writerow(dict(r,device=device,seconds_to_render=t))
print('RENDERS', {d:[i for i in range(60) if owners[i][0]==d] for d,_ in owners.values()},flush=True)
target='After_Rain_R261_60s_1fps.mp4'
sp.run(['ffmpeg','-v','error','-y','-framerate','1','-start_number','0','-threads','2','-i','frames/%02ds.png','-an','-vf','scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p','-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:v','libx264','-threads','2','-preset','fast','-crf','13','-g','1','-movflags','+faststart',target],check=True)
v=json.loads(sp.check_output(['ffprobe','-loglevel','error','-count_frames','-show_streams','-of','json',target]))['streams']
assert len(v)==1
v=v[0]
assert int(v['nb_read_frames'])==60 and float(v['duration'])==60 and v['avg_frame_rate']=='1/1' and v['width']==1920 and v['height']==1080
print('VERIFIED',target,v['nb_read_frames'],v['duration'])

