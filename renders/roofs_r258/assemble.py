from pathlib import Path
import time,subprocess as sp,sys
import cut
for name in cut.names:
    shots=[Path(name)/('%03d.png'%i) for i in range(150)]
    end=time.time()+2200
    while not all(x.exists() for x in shots):
        if time.time()>end:raise TimeoutError(name)
        time.sleep(6)
    time.sleep(3)
    print(name,'complete',flush=True)
    if not Path(name+'.mp4').exists():cut.clip(name)
    if name=='Somerset' and not Path('Bridge_to_Temple.mp4').exists():cut.main()
print('done',flush=True)
