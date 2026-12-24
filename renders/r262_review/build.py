from pathlib import Path
import mistune,csv,json,os,shutil
os.chdir(Path(__file__).resolve().parent)
def read(p):return Path(p).read_text(encoding='utf-8-sig')
md=read('R262.md')
notes=json.loads(read('notes.json'))
assert len(notes)==60
def pic(i):return f'../after_rain_r261/frames/{i:02d}s.png'
out=read('template.html').replace('BODY262',mistune.html(md)).replace('NOTES262',json.dumps(notes,ensure_ascii=False))
Path('index.html').write_text(out,encoding='utf-8')
with open('review.csv','w',newline='',encoding='utf-8-sig') as f:
 w=csv.writer(f)
 w.writerow(['秒点','剪辑帧（从1开始）','镜头','审查记录','原图'])
 rows=list(csv.DictReader(read('../after_rain_r261/frames.csv').splitlines()))
 for i,text in enumerate(notes):
    assert Path(pic(i)).exists()
    w.writerow([f'00:{i:02d}',i*30+1,rows[i]['segment'],text,pic(i)])
print('checked',len(notes),len(out))

