"""Build the 5-second alternatives and replace just the selected slot in the original edit."""
from pathlib import Path
import os,subprocess as sp,csv,sys,time,json
p=Path(__file__).resolve().parent
src=p.parent/'after_rain'
music=src/'After_Rain_Preview.mp4'
names=['Somerset','Temple','Courts']
os.chdir(p)
def ff(*args):
    sp.run(['ffmpeg','-nostdin','-v','error','-y',*map(str,args)],check=True)
def check(fn,n,w):
    info=json.loads(sp.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_streams','-of','json',str(fn)]))['streams'][0]
    print(fn,info['width'],info['height'],info['avg_frame_rate'],info['nb_frames'],flush=True)
    assert int(info['nb_frames'])==n and int(info['width'])==w and info['avg_frame_rate']=='30/1'
v=['-an','-c:v','libx264','-preset','fast','-crf','14','-threads','4','-pix_fmt','yuv420p','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-video_track_timescale','30000']
def clip(n):
    pics=list((p/n).glob('*.png'))
    assert len(pics)==150,(n,len(pics))
    ff('-framerate',30,'-i',n+'/%03d.png','-vf','scale=iw:ih:out_color_matrix=bt709,setsar=1,format=yuv420p','-frames:v',150,*v,'-movflags','+faststart',n+'.mp4')
    check(n+'.mp4',150,1920 if n=='Somerset' else 1280)
    ff('-v','error','-i',n+'.mp4','-f','null','-')
def main():
    ff('-i','Somerset.mp4','-vf','scale=1280:720:flags=lanczos,setsar=1','-frames:v',150,*v,'slot.mp4')
    check('slot.mp4',150,1280)
    sources=(src/'work/list.txt').read_text(encoding='ascii').replace("file '","file '../after_rain/work/").replace('../after_rain/work/s0450.mp4','slot.mp4')
    assert sources.count('slot.mp4')==1
    Path('roofcut.txt').write_text(sources,encoding='ascii')
    ff('-f','concat','-safe',0,'-i','roofcut.txt','-i',music,'-map','0:v:0','-map','1:a:0',
        '-vf','ass=../after_rain/work/type.ass,fade=t=out:s=1775:n=24',*v[1:],'-c:a','copy','-movflags','+faststart','After_Rain_Roofs.mp4')
    check('After_Rain_Roofs.mp4',1800,1280)
    ff('-ss','12','-i','After_Rain_Roofs.mp4','-t','11','-map','0:v','-map','0:a',*v[1:],'-c:a','aac','-b:a','224k','-movflags','+faststart','Bridge_to_Temple.mp4')
    check('Bridge_to_Temple.mp4',330,1280)
    edit=(src/'edit.csv').read_text(encoding='utf-8-sig').replace('450,600,District plan,1,6,66','450,600,Somerset House ribbed dome,Somerset.mp4,0,150')
    Path('edit.csv').write_text(edit,encoding='utf-8-sig')
if __name__=='__main__':
    for name in sys.argv[1:] or names:
        clip(name)
        if name=='Somerset':main()

