import cv2 as cv,numpy as np,json
cv.setNumThreads(3)
v=cv.VideoCapture('Temple_Flight_R259c_Mac_T4_1080p30.mp4')
prev=None
rows=[]
for i in range(262):
 ok,im=v.read()
 if i<150:continue
 g=cv.cvtColor(im,cv.COLOR_BGR2GRAY)
 orig=cv.imread(f'mac_farm/frames/{i:03}.png',cv.IMREAD_GRAYSCALE)
 rec={'i':i,'codec_delta':float(cv.absdiff(g,orig).mean()),'src':float(orig.mean())}
 if prev is not None:
  diff=cv.absdiff(prev,g)
  rec['delta']=float(diff.mean())
  rec['src_delta']=float(cv.absdiff(prev_orig,orig).mean())
  rec['luma_shift']=float(orig.mean()-prev_orig.mean())
 prev=g;prev_orig=orig
 rows.append(rec)
json.dump(rows,open('roof_review/levels.json','w'),indent=1)
for k in ['delta','src_delta','codec_delta','luma_shift']:
 a=[(r['i'],round(r[k],3)) for r in rows[1:]]
 print(k,'min,median,max',np.percentile([v for i,v in a],[0,50,100]), sorted(a,key=lambda e:abs(e[1]),reverse=True)[:4])
print('transitions',[(r['i'],round(r['delta'],2)) for r in rows[1:] if r['i'] in (155,156,157,205,206,207,210,211,212,213,219,220,221,230,231,232)])
