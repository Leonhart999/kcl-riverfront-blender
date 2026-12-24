from farm import *
import re,json
from PIL import Image
def receive(n):
 fails=0
 for _ in range(80):
    try:
        result=shell(n,"if test -s batch.log;then grep -E '^(BACKEND|START|DONE|COMPLETE|Error:|Traceback|PROFILE)' batch.log;tail -1 batch.log | cut -c1-200; pgrep -ix Blender || echo STOPPED; else echo PENDING;fi",60)
        (wd/(n+'.txt')).write_text(result,encoding='utf8')
        if 'PENDING' in result:
            log(n,'waiting for job')
            time.sleep(60);continue
        log(n,result.splitlines()[-2][:135])
        for a,t,h in re.findall(r'(?m)^DONE (\d+) ([\d.]+) ([0-9a-f]{64})',result):
            sec=int(a)
            assert 0<=sec<60
            dst=wd/'frames'/f'{sec:02d}s.png'
            if dst.exists():
                assert hashlib.file_digest(dst.open('rb'),'sha256').hexdigest()==h
                continue
            tmp=wd/f'{n}_{sec}.incoming'
            log(n,'download',sec)
            call('cp',n+':'+remote+'/frames/'+dst.name,str(tmp.resolve()),timeout=1200)
            assert hashlib.file_digest(tmp.open('rb'),'sha256').hexdigest()==h
            with Image.open(tmp) as im:
                assert im.size==(1920,1080)
                im.verify()
            assert not dst.exists()
            tmp.rename(dst)
            log(n,'verified',sec,t,h)
        if 'STOPPED' in result or 'COMPLETE' in result:
            log(n,'finished' if 'COMPLETE' in result else 'interrupted')
            break
        fails=0
    except Exception as e:
        fails+=1
        log(n,'error',type(e).__name__,str(e)[:150])
        if fails>=4:break
    time.sleep(65)
if __name__=='__main__':
 with cf.ThreadPoolExecutor(3) as pool:list(pool.map(receive,sys.argv[1:] or nodes))

