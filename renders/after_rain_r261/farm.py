from pathlib import Path
import subprocess as sp,time,hashlib,os,sys,concurrent.futures as cf
wd=Path(__file__).resolve().parent
os.chdir(wd)
rc='D:/AI/scratch/rc-win-preview/remote-control.exe'
remote='KCL_Glass_60'
def call(*args,timeout=75):
 r=sp.run([rc,*args],capture_output=True,timeout=timeout,creationflags=sp.CREATE_NO_WINDOW)
 if r.returncode:raise RuntimeError(str((r.returncode,r.stderr[-160:].decode('utf8','replace'),r.stdout[-160:].decode('utf8','replace'))))
 return r.stdout.decode('utf8','replace')
def shell(n,cmd,limit=45):
 return call('exec',n,'--shell','bash','--timeout',str(limit),f'cd "$HOME/{remote}" || exit 3; '+cmd,timeout=limit+18)
def log(*a):print(time.strftime('%H:%M:%S'),*a,flush=True)
nodes=['Mac1','Mac2','Mac3']
def upload(n,path,basename):
 h=hashlib.file_digest(path.open('rb'),'sha256').hexdigest()
 status=shell(n,'if test -f '+basename+';then shasum -a 256 '+basename+';fi')
 if status.startswith(h):return
 log(n,'transfer',basename)
 call('cp',str(path.resolve()),n+':'+remote+'/'+basename+'.part',timeout=1500)
 assert shell(n,'shasum -a 256 '+basename+'.part',100).strip().startswith(h)
 shell(n,'mv '+basename+'.part '+basename)
 log(n,'verified',basename)

jobs={'Mac1':[28,35,36,37,38,39,29,30,31,32],'Mac2':list(range(40,50)),'Mac3':list(range(50,60))}
scene=wd.parents[1]/'versions/KCL_Riverfront_dotR261_Golden_Glass.blend'
if __name__=='__main__':
 expected=hashlib.file_digest(scene.open('rb'),'sha256').hexdigest()
 def prepare(n):
    for _ in range(22):
        try:
            for name in ('render.py','plan.json'):upload(n,wd/name,name)
            resp=shell(n,'if test -f scene.blend; then shasum -a 256 scene.blend;else ls -ln scene*;fi',90)
            if not resp.startswith(expected):
                log(n,'pending',resp.strip());time.sleep(55);continue
            args=' '.join(str(x) for x in jobs[n] if not (wd/'frames'/f'{x:02d}s.png').exists())
            if not args:return
            cmd='''B="$HOME/KCL_RenderTest_259c/mnt/Blender.app/Contents/MacOS/Blender"
test -x "$B" || exit 6
if pgrep -ix Blender;then echo BUSY;exit 0;fi
if test -f batch.log;then echo CHECK_LOG;exit 0;fi
nohup "$B" -b --disable-autoexec "$PWD/scene.blend" --python-exit-code 1 -P "$PWD/render.py" -- CPU '''+args+''' >batch.log 2>&1 </dev/null & echo $! >render.pid;cat render.pid'''
            log(n,'launch',args,shell(n,cmd).strip());return
        except Exception as e:
            log(n,'error',str(e)[:180]);time.sleep(35)
 with cf.ThreadPoolExecutor(3) as pool:list(pool.map(prepare,sys.argv[1:] or nodes))

