"""Encode the Temple preview and conform two contiguous slots to the existing 30 fps edit."""
import os,json,subprocess as sp,sys,hashlib
from pathlib import Path
import numpy as np
p=Path(__file__).parent.resolve()
os.chdir(p)
old=p.parent/'after_rain'
cut=old/'After_Rain_Preview.mp4'
def ff(*a):
    sp.run(['ffmpeg','-v','error','-nostdin','-y','-filter_threads','3',*map(str,a)],check=True)
def verify(path,n):
    data=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(path)]))['streams'][0]
    print(path,data['width'],data['height'],data['nb_frames'],data['avg_frame_rate'],flush=True)
    assert data['avg_frame_rate']=='30/1' and int(data['nb_frames'])==n
v=['-c:v','libx264','-crf','14','-preset','fast','-threads','4','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-video_track_timescale','30000','-movflags','+faststart']
def encode(seq,out,n):
    assert len(list(Path(seq).glob('*.png')))==n
    ff('-framerate',30,'-i',seq+'/%03d.png','-an','-vf','scale=iw:ih:out_color_matrix=bt709,setsar=1,format=yuv420p','-frames:v',n,*v,out)
    verify(out,n)
    imgs=np.frombuffer(sp.check_output(['ffmpeg','-v','error','-i',out,'-vf','scale=256:144','-pix_fmt','gray','-f','rawvideo','-']),np.uint8).reshape(-1,144,256).astype('f')
    diff=np.abs(np.diff(imgs,axis=0)).mean(axis=(1,2))
    print('Motion distribution',np.percentile(diff,[0,50,100]),flush=True)
    assert len(imgs)==n and diff.min()>.04 and diff.max()<diff.mean()*3
def main():
    encode('continuation_b','To_Courts.mp4',112)
    parts=(old/'work/list.txt').read_text(encoding='ascii').replace("file '","file '../after_rain/work/").replace('../after_rain/work/s0450.mp4','Temple_R259b.mp4').replace('../after_rain/work/s0600.mp4','To_Courts.mp4')
    Path('reel.txt').write_text(parts,encoding='ascii')
    ff('-f','concat','-safe',0,'-i','reel.txt','-i',cut,'-map','0:v:0','-map','1:a:0','-vf','ass=../after_rain/work/type.ass,fade=t=out:s=1775:n=24',*v,'-c:a','copy','After_Rain_Temple.mp4')
    verify('After_Rain_Temple.mp4',1800)
    ff('-ss','15','-i','After_Rain_Temple.mp4','-t','8.733333','-map','0:v','-map','0:a',*v,'-c:a','aac','-b:a','224k','Temple_Flight.mp4')
    verify('Temple_Flight.mp4',262)
    def digest(fn):
        return hashlib.sha256(sp.check_output(['ffmpeg','-v','error','-i',str(fn),'-vn','-c:a','copy','-f','adts','-'])).hexdigest()
    assert digest(cut)==digest('After_Rain_Temple.mp4')
    print('Source audio matched',flush=True)
    edit=(old/'edit.csv').read_text(encoding='utf-8-sig').replace('450,600,District plan,1,6,66','450,600,Essex Street roofs,Temple_R259b.mp4,0,150').replace('600,712,Temple rooftops,12,11,56','600,712,Temple to Courts,To_Courts.mp4,0,112')
    Path('edit.csv').write_text(edit,encoding='utf-8-sig')
if __name__=='__main__':
    if '--assemble' in sys.argv:main()
    else:encode('revision','Temple_R259b.mp4',150)



