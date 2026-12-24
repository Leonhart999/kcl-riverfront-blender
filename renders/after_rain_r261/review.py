from pathlib import Path
import csv,hashlib,json,sys,time,os
from PIL import Image,ImageDraw,ImageFont,ImageStat
wd=Path(__file__).resolve().parent
os.chdir(wd)
plan=json.loads(Path('plan.json').read_text())
thumbs=Path('thumbs')
thumbs.mkdir(exist_ok=True)
shots={}
for n in range(60):
 fn=Path(f'frames/{n:02d}s.png')
 if not fn.exists():continue
 with fn.open('rb') as src:
    h=hashlib.file_digest(src,'sha256').hexdigest()
    src.seek(0);hdr=src.read(30)
    assert hdr[24]==16 and hdr[25] in (2,6)
 with Image.open(fn) as im:
    assert im.size==(1920,1080) and im.format=='PNG'
    im.verify()
 small=thumbs/f'{n:02d}.jpg'
 if not small.exists() or small.stat().st_mtime<fn.stat().st_mtime:
    with Image.open(fn) as im:im.convert('RGB').resize((640,360),Image.Resampling.LANCZOS).save(small,quality=93,subsampling=0)
 with Image.open(small) as im:
    st=ImageStat.Stat(im.convert('L'))
    assert 3<st.mean[0]<253 and st.stddev[0]>4,(n,st.mean)
    shots[n]=dict(second=n,frame_30fps=n*30+1,segment=plan[str(n)]['name'],file=fn.as_posix(),sha256=h,luma=round(st.mean[0],2),contrast=round(st.stddev[0],2))
print(len(shots),'of 60',list(shots))
assert shots
with open('frames.csv','w',encoding='utf-8-sig',newline='') as dest:
 w=csv.DictWriter(dest,fieldnames=list(next(iter(shots.values())).keys()))
 w.writeheader();w.writerows(shots.values())
def sheet(nums,cols,w,path):
 h=w*9//16
 g=max(6,w//48)
 header=int(w*.15)
 tileh=h+int(w*.091)+g
 pic=Image.new('RGB',((w+g)*cols+g,header+tileh*((len(nums)+cols-1)//cols)+g),(16,20,24))
 draw=ImageDraw.Draw(pic)
 def font(size,bold=False):
    return ImageFont.truetype('C:/Windows/Fonts/'+('segoeuib.ttf' if bold else 'segoeui.ttf'),size)
 title=font(round(w*.063),True)
 label=font(round(w*.047),True)
 shot=font(round(w*.043))
 draw.text((g,header*.39),'AFTER RAIN    /    KCL     +     LONDON',font=title,fill='#ecd1a1',anchor='lm')
 draw.text((pic.width-g,header*.4),f'R261     /     GOLDEN GLASS        00:{nums[0]:02d}  -  00:{nums[-1]:02d}',font=label,fill='#bbc3cb',anchor='rm')
 for i,n in enumerate(nums):
    if n not in shots:continue
    x=g+(i%cols)*(w+g);y=header+i//cols*tileh
    with Image.open(thumbs/f'{n:02d}.jpg') as im:pic.paste(im.resize((w,h),Image.Resampling.LANCZOS),(x,y))
    draw.text((x,y+h+g*.6),f'00:{n:02d}',font=label,fill='#efc581')
    draw.text((x+int(w*.16),y+h+g*.7),shots[n]['segment'],font=shot,fill='#d3dce5')
 pic.save(path,quality=94,subsampling=0)
if 'quick' in sys.argv:sheet(list(shots),4,320,'review.jpg')
else:
 sheet(list(range(60)),6,352,'overview.jpg')
 for i in (0,15,30,45):sheet(list(range(i,i+15)),3,640,f'contact_{i:02d}.jpg')
 print('unique',len({r['sha256'] for r in shots.values()}))

