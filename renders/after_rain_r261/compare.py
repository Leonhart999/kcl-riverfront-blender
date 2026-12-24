from pathlib import Path
import cv2 as cv,sys
cv.setNumThreads(1)
v=cv.VideoCapture('../temple_r259/After_Rain_Temple.mp4')
assert v.isOpened()
a=[]
for i in map(int,sys.argv[1:]):
 v.set(cv.CAP_PROP_POS_FRAMES,30*i)
 ok,j=v.read()
 if not ok:break
 k=cv.imread(f'frames/{i:02d}s.png')
 if k is None:continue
 a.append(cv.hconcat([cv.resize(p,(416,234),interpolation=cv.INTER_AREA) for p in [j,k]]))
cv.imwrite('align.jpg',cv.vconcat(a))

