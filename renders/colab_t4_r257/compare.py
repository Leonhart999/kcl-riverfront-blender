from pathlib import Path
import cv2,numpy as np
def img(path):
    a=cv2.imread(str(path),cv2.IMREAD_UNCHANGED)
    assert a.shape==(1080,1920,3) and a.dtype==np.uint16
    print(path,a.mean()/257)
    return a.astype(np.float32)/257
def diff(a,b):
    d=np.abs(a-b)
    print("MAE, P95, P99, PSNR, >5", np.mean(d), np.percentile(d,[95,99]),cv2.PSNR(a,b,255),100*np.mean(d>5))
for f in sorted(Path('.').glob('*.png')):
    img(f)
a,b,c=[img(f'test_13_{n}_0.5.png') for n in (32,64,128)]
diff(a,img('local_13_32_0.5.png'))
diff(a,c)
diff(b,c)
