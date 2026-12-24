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

def send(n):
 for i in range(3):
    try:
        upload(n,wd.parents[1]/'versions/KCL_Riverfront_dotR261_Golden_Glass.blend','scene.blend')
        return
    except Exception as e:
        log(n,'retry',str(e)[:180]);time.sleep(8)
with cf.ThreadPoolExecutor(3) as pool:list(pool.map(send,nodes))

