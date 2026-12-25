# Comparison sheets for R263: annotated plan views (R262 vs R263), P5 / P4 white-model matches, and the five
# After Rain frames against the R262 finals. Pure image work; run with the system python from the repo root:
#   python renders/somerset_r263/compare.py [plan] [views] [frames]
import sys,json
import numpy as np,cv2
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageFilter,ImageChops
wd=Path(__file__).resolve().parent;root=wd.parents[1]
out=wd/'compare';out.mkdir(exist_ok=True)
F=lambda n,b=False:ImageFont.truetype('C:/Windows/Fonts/'+('msyhbd.ttc' if b else 'msyh.ttc'),n)
X0=-51.10
TOP=(-112.,2.,-4.,148.);PPM=20
def P(x,y):return ((x-TOP[0])*PPM,(TOP[3]-y)*PPM)
RED=(200,30,30);BLUE=(20,80,190);INK=(25,25,25);GREEN=(20,130,60)
def dim(d,a,b,label,col=RED,side=1,w=4):
 (x0,y0),(x1,y1)=P(*a),P(*b);d.line([(x0,y0),(x1,y1)],fill=col,width=w)
 v=np.array([x1-x0,y1-y0],float);L=np.hypot(*v) or 1;n=np.array([-v[1],v[0]])/L*14
 for x,y in((x0,y0),(x1,y1)):d.line([(x-n[0],y-n[1]),(x+n[0],y+n[1])],fill=col,width=w)
 cx,cy=(x0+x1)/2,(y0+y1)/2;f=F(34,True);tw=d.textlength(label,font=f)
 if abs(v[0])>=abs(v[1]):tx,ty=cx-tw/2,cy-48 if side>0 else cy+8
 else:tx,ty=(cx+12,cy-20) if side>0 else (cx-tw-12,cy-20)
 d.rectangle([tx-6,ty-2,tx+tw+6,ty+44],fill=(255,255,255))
 d.text((tx,ty),label,font=f,fill=col)
def mark(d,p,label,col=BLUE,r=10,dx=16,dy=-22):
 x,y=P(*p);d.ellipse([x-r,y-r,x+r,y+r],outline=col,width=4);f=F(28)
 tw=d.textlength(label,font=f);d.rectangle([x+dx-4,y+dy-2,x+dx+tw+4,y+dy+36],fill=(255,255,255));d.text((x+dx,y+dy),label,font=f,fill=col)
def dashed(d,a,b,col,w=3,on=24,off=14):
 (x0,y0),(x1,y1)=P(*a),P(*b);L=np.hypot(x1-x0,y1-y0);u=np.array([x1-x0,y1-y0])/L;t=0.
 while t<L:
    e=min(t+on,L);d.line([(x0+u[0]*t,y0+u[1]*t),(x0+u[0]*e,y0+u[1]*e)],fill=col,width=w);t=e+off
# Plan values. R262 from the R262 objects and the review page (renders/somerset_review); R263 from build changes.json.
PLAN={
 'r262':dict(title='R262 现状（白模俯视，北向上）',wells=(-77.89,-33.88),face_e=-28.43,face_s=24.64,arch=-53.60,semi=-52.33,statue=-52.22,east_out=-6.375,north=None),
 'r263':dict(title='R263 修正（白模俯视，北向上）',wells=(-77.90,-24.30),face_e=-19.00,face_s=20.40,arch=-51.10,semi=-51.10,statue=-50.99,east_out=-6.375,
            north=dict(front=110.5,centre=124.136,half=15.5),portico=22.2,terrace=95.8)}
CHORD=99.54;JETS=(-51.09,60.22);DOME=(-51.00,14.25);WFACE=((28.,-82.30),(80.,-83.60));WOUT=-98.5
REF=['参考值（来源 / 量取边界）',
 '井间宽：OSM 53.6；场地图 53.2–54.4；P6 约 54.8（屋檐视差 ±1）',
 '院内立面间：OSM 64.4–64.8；场地图约 64.4',
 '南墙→半圆井直边：场地图约 80；P6 约 76',
 '南墙→喷头中心：场地图约 41',
 '东翼进深：OSM 15–15.4；西翼进深：OSM 约 15.5',
 '北翼中段退进：OSM 约 12；退进段宽：OSM 30.6，P5 反算 28.5–29.6',
 '院轴：喷头 −51.09，穹顶 −51.00，OSM 院中线 −51.44']
def plan_sheet(tag):
 v=PLAN[tag];im=Image.open(wd/'clay'/f'{tag}_top.png').convert('RGB');d=ImageDraw.Draw(im)
 dashed(d,(X0,0.),(X0,146.),GREEN);d.text(P(X0+.6,145.),'院轴 X0 −51.10',font=F(30,True),fill=GREEN)
 a,b=v['wells'];dim(d,(a,50.),(b,50.),f'井间 {b-a:.1f}')
 for y,xw in WFACE:dim(d,(xw,y),(v['face_e'],y),f'立面间 {v["face_e"]-xw:.1f}',side=1 if y<50 else -1)
 dim(d,(-70.,v['face_s']),(-70.,CHORD),f'南墙→直边 {CHORD-v["face_s"]:.1f}',side=-1)
 dim(d,(-36.,v['face_s']),(-36.,JETS[1]),f'南墙→喷头 {JETS[1]-v["face_s"]:.1f}')
 dim(d,(v['face_e'],40.),(v['east_out'],40.),f'东翼 {v["east_out"]-v["face_e"]:.1f}',col=BLUE,side=-1)
 dim(d,(WOUT,40.),(-83.10,40.),f'西翼 {-83.10-WOUT:.1f}',col=BLUE,side=-1)
 mark(d,JETS,'喷头中心 −51.09');mark(d,DOME,'穹顶 −51.00',dy=14)
 mark(d,(v['semi'],99.5),f'半圆井 {v["semi"]:.2f}',dy=-50);mark(d,(v['statue'],93.3),f'雕像 {v["statue"]:.2f}',dx=-250,dy=6)
 mark(d,(v['arch'],124.4 if tag=='r262' else 124.136),f'北三拱 {v["arch"]:.2f}',dy=14)
 if v.get('north'):
    n=v['north'];dim(d,(-62.,n['front']),(-62.,n['centre']),f'退进 {n["centre"]-n["front"]:.1f}',col=BLUE,side=-1)
    dim(d,(X0-n['half'],112.5),(X0+n['half'],112.5),f'退进段宽 {2*n["half"]:.1f}',col=BLUE)
    dim(d,(-42.,v['face_s']),(-42.,v['portico']),'',col=BLUE,w=3);mark(d,(-42.,v['portico']),'门廊面 22.2（南墙 20.4）',dx=12,dy=-44,r=4)
    dashed(d,(-84.,v['terrace']),(-18.9,v['terrace']),BLUE,w=2);d.text(P(-84.,v['terrace']+2.4),'台地前沿 95.8 · Z 13.23',font=F(26),fill=BLUE)
 # title, scale bar, reference box
 d.rectangle([0,0,im.width,70],fill=(255,255,255));d.text((24,10),v['title'],font=F(44,True),fill=INK)
 x,y=P(-108.,-1.5);d.rectangle([x,y-8,x+20*PPM,y+8],fill=INK);d.text((x,y-58),'20 m',font=F(32,True),fill=INK)
 return im
def plan(tags=('r262','r263')):
 ims=[plan_sheet(t) for t in tags]
 for t,im in zip(tags,ims):im.save(out/f'plan_{t}.png')
 W,H=ims[0].size;sheet=Image.new('RGB',(W*2+40,H+40*len(REF)+60),(255,255,255));sheet.paste(ims[0],(0,0));sheet.paste(ims[1],(W+40,0))
 d=ImageDraw.Draw(sheet)
 for i,l in enumerate(REF):d.text((30,H+20+40*i),l,font=F(30,i==0),fill=INK)
 d.text((W+70,H+20),'单位 m。R262 数值取自 R262 对象与复核页；R263 数值取自 renders/somerset_r263/changes.json。',font=F(28),fill=INK)
 d.text((W+70,H+60),'未整体缩放场景；西立面按 5 段实测足线（−82.30…−83.60）。',font=F(28),fill=INK)
 sheet.save(out/'plan_before_after.png');sheet.resize((sheet.width//2,sheet.height//2),Image.LANCZOS).save(out/'plan_before_after_half.jpg',quality=90)
 # change map: grey R263 with the pixels that changed from R262 in red
 b=np.asarray(Image.open(wd/'clay'/'r263_top.png').convert('L'),np.int16)
 a0=np.asarray(Image.open(wd/'clay'/'r262_top.png').convert('L'),np.int16);ch=np.abs(b-a0)>28
 g=np.stack([b]*3,-1).astype(np.uint8);g[ch]=(np.array([220,40,40])*.7+g[ch]*.3).astype(np.uint8)
 Image.fromarray(g).save(out/'plan_change_map.png')
 print('PLAN',sheet.size,'changed px',round(float(ch.mean())*100,2),'%')
def views():
 for v,ref in(('p5','P5.png'),('p4','P4.png')):
    R=Image.open(root/'renders/somerset_review/refs'/ref).convert('RGB')
    A=Image.open(wd/'clay'/f'r262_{v}.png').convert('RGB');B=Image.open(wd/'clay'/f'r263_{v}.png').convert('RGB')
    assert R.size==A.size==B.size,(R.size,A.size,B.size)
    W,H=R.size;sheet=Image.new('RGB',(W,H*3+3*64),(255,255,255));d=ImageDraw.Draw(sheet)
    for i,(im,l) in enumerate([(R,f'{v.upper()} 参考照片'),(A,'R262 白模（同一相机）'),(B,'R263 白模（同一相机）')]):
        sheet.paste(im,(0,i*(H+64)+64));d.text((20,i*(H+64)+8),l,font=F(40,True),fill=INK)
    sheet.resize((W//2,sheet.height//2),Image.LANCZOS).save(out/f'{v}_triptych.jpg',quality=90)
    # edge overlay: reference edges in red over each white model
    e=np.asarray(R.convert('L').filter(ImageFilter.GaussianBlur(1.2)).filter(ImageFilter.FIND_EDGES),np.float32)
    m=e>np.percentile(e,91)
    for tag,im in(('r262',A),('r263',B)):
        g=np.asarray(im,np.float32)*.8+40;g[m]=(230,30,30);Image.fromarray(g.clip(0,255).astype(np.uint8)).save(out/f'{v}_{tag}_edges.jpg',quality=90)
    print('VIEW',v,R.size)
def frames():
 secs=[38,40,41,54,57];rows=[];stats={}
 for sec in secs:
    a=cv2.imread(str(root/f'renders/after_rain_r262/final/{sec}s.png'),cv2.IMREAD_UNCHANGED);b=cv2.imread(str(wd/f'final_r263/{sec}s.png'),cv2.IMREAD_UNCHANGED)
    assert a is not None and b is not None and a.shape==b.shape,(sec,)
    sc=65535. if a.dtype==np.uint16 else 255.;A=a.astype(np.float32)/sc;B=b.astype(np.float32)/sc
    dlt=np.abs(A-B).max(-1);ch=dlt>.04
    ys,xs=np.nonzero(ch);box=[int(xs.min()),int(ys.min()),int(xs.max()),int(ys.max())] if len(xs) else None
    stats[sec]=dict(changed_pct=round(float(ch.mean())*100,2),mean_abs=round(float(dlt.mean()),4),box=box)
    to8=lambda X:Image.fromarray(cv2.cvtColor((X*255).clip(0,255).astype(np.uint8),cv2.COLOR_BGR2RGB)).resize((960,540),Image.LANCZOS)
    heat=np.zeros_like(A);heat[...,2]=np.clip(dlt*6,0,1);heat[...,1]=np.clip(dlt*2,0,1)*.4;heat+=np.stack([B.mean(-1)*.35]*3,-1)
    rows.append((sec,to8(A),to8(B),to8(heat)))
    print('FRAME',sec,stats[sec])
 sheet=Image.new('RGB',(960*3+40,len(rows)*(540+50)+60),(255,255,255));d=ImageDraw.Draw(sheet)
 for j,l in enumerate(['R262 定稿','R263','差异（红：变化区）']):d.text((20+j*980,12),l,font=F(34,True),fill=INK)
 for i,(sec,A,B,Hm) in enumerate(rows):
    y=60+i*590;d.text((20,y),f'{sec} s · 变化像素 {stats[sec]["changed_pct"]}%',font=F(30,True),fill=INK)
    for j,im in enumerate((A,B,Hm)):sheet.paste(im,(j*980,y+44))
 sheet.save(out/'frames_r262_vs_r263.jpg',quality=88)
 (out/'frames_stats.json').write_text(json.dumps(stats,indent=1),encoding='utf-8')
if __name__=='__main__':
 todo=sys.argv[1:] or ['plan','views','frames']
 if 'plan' in todo:plan()
 if 'views' in todo:views()
 if 'frames' in todo:frames()
