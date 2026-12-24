"""Validate Colab's five independent shot segments and mux the original stereo track."""
from pathlib import Path
import subprocess as sp,hashlib,json,os
import numpy as np
wd=Path(__file__).parent.resolve()
os.chdir(wd)
parts=wd/'t4_segments'
parts.mkdir(exist_ok=True)
cuts=[(0,50),(50,100),(100,150),(150,206),(206,262)]
def probe(p):
 return json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(p)]))['streams']
def sha(p):
 return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def validate(p,count):
 v=probe(p)[0]
 assert (v['width'],v['height'],v['avg_frame_rate'],int(v['nb_frames']))==(1920,1080,'30/1',count)
 assert v['color_space']=='bt709'
 sp.run(['ffmpeg','-nostdin','-v','error','-xerror','-i',str(p),'-f','null','-'],check=True)
def audio(p):
 return hashlib.sha256(sp.check_output(['ffmpeg','-nostdin','-v','error','-i',str(p),'-vn','-c:a','copy','-f','adts','-'])).hexdigest()
def finish():
 dest=wd/'Temple_Flight_R259c_T4_1080p30.mp4'
 temp=wd/'Temple_Flight_R259c_T4_check.mp4'
 clips=[parts/f'KCL_T4_{a:03}_{b:03}.mp4' for a,b in cuts]
 for p,(a,b) in zip(clips,cuts):
    validate(p,b-a)
 seq=parts/'list.txt'
 seq.write_text(''.join(f"file '{p.name}'\nduration {(b-a)/30:.10f}\n" for p,(a,b) in zip(clips,cuts)),encoding='ascii')
 src=wd/'Temple_Flight.mp4'
 sp.run(['ffmpeg','-v','error','-nostdin','-y','-f','concat','-safe','0','-i',str(seq),'-i',str(src),'-map','0:v','-map','1:a','-c','copy','-movflags','+faststart','-metadata','title=After Rain | Temple to the Royal Courts','-video_track_timescale','30000',str(temp)],check=True)
 validate(temp,262)
 v,a=probe(temp)
 assert abs(float(v['duration'])-262/30)<.001 and abs(float(a['duration'])-262/30)<.001
 assert audio(src)==audio(temp)
 ts=np.asarray([float(x['best_effort_timestamp_time']) for x in json.loads(sp.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_frames','-show_entries','frame=best_effort_timestamp_time','-of','json',str(temp)]))['frames']])
 assert len(ts)==262 and max(abs(ts-np.arange(262)/30))<.0001
 imgs=np.frombuffer(sp.check_output(['ffmpeg','-nostdin','-v','error','-i',str(temp),'-vf','scale=240:135','-pix_fmt','gray','-f','rawvideo','-']),np.uint8).reshape(-1,135,240).astype('f')
 changes=np.abs(np.diff(imgs,axis=0)).mean(axis=(1,2))
 assert len(imgs)==262 and changes.min()>.05 and int(changes.argmax())==149,(changes.min(),changes.argmax())
 assert imgs.std(axis=(1,2)).min()>6
 temp.replace(dest)
 report=dict(file=dest.name,sha256=sha(dest),dimensions='1920x1080',fps=30,frames=262,duration=float(v['duration']),codec=v['codec_name'],source_audio_sha256=audio(src),motion_check=[round(float(t),3) for t in np.percentile(changes,[0,50,100])],cut=150,segments=[(p.name,sha(p)) for p in clips])
 (parts/'verified.json').write_text(json.dumps(report,indent=2))
 print(json.dumps(report),flush=True)
 return report
if __name__=='__main__':finish()

