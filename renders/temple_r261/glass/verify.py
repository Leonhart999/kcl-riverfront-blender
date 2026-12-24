from pathlib import Path
from PIL import Image,ImageStat
from playwright.sync_api import sync_playwright
wd=Path(__file__).resolve().parent
inspect=[('8.7',810,373,672,485),('5.0',1210,374,672,296),('5.0',80,573,672,254)]
for sec,left,top,w,h in inspect:
    for path in [wd.parent/'golden'/f'R261_Golden_{sec}s.png',wd/'final'/f'R261_Glass_{sec}s.png']:
        with open(path,'rb') as f:assert f.read(26)[24:26]==bytes([16,2])
        with Image.open(path) as im:
            assert im.size==(1920,1080)
            im.verify()
        with Image.open(path) as im:
            print(path.name,ImageStat.Stat(im.convert('L')).mean[0],ImageStat.Stat(im.crop((left,top,left+w,top+h))).mean)
with sync_playwright() as p:
    browser=p.chromium.launch(channel='msedge',headless=True,args=['--disable-gpu'])
    pg=browser.new_page(viewport={'width':1366,'height':930})
    pg.goto((wd/'compare.html').as_uri())
    for i in range(2):
        pg.locator('nav button').nth(i).click()
        for mode in ['old','new','split']:
            pg.locator('[data-ver="'+mode+'"]').click()
            pg.evaluate('async ()=>{await Promise.all(Array.from(document.images, i=>i.decode()))}')
            assert pg.locator('#issue').text_content()==''
            if mode=='split':
                pg.locator('#split').fill('41')
                assert '59%' in pg.locator('#clip').evaluate('(e)=>getComputedStyle(e).clipPath')
                assert '2.55' in pg.locator('#new').evaluate('(e)=>getComputedStyle(e).transform')
                pg.keyboard.press('z')
                assert 'none' in pg.locator('#new').evaluate('(e)=>getComputedStyle(e).transform')
                pg.keyboard.press('z')
        print('slider passed',pg.locator('#status').text_content())
    pg.set_viewport_size({'width':1350,'height':1100})
    pg.evaluate("""() => {
    document.body.innerHTML='<div id="proofs"></div>';
    document.body.style.cssText='margin:0;background:#181b1c;color:#ffdfad;width:1350px;';
    document.head.querySelectorAll('style').forEach(el=>el.remove());
    }""")
    for idx,(sec,x,y,w,h) in enumerate(inspect):
        pg.evaluate("""([sec,x,y,w,h,i])=>{
        let row=document.createElement('div');row.id='pair'+i;row.style='display:flex;gap:6px;margin:0 0 6px;width:1350px'
        for (let [title,file] of [['Golden 原版','../golden/R261_Golden_'],['玻璃反射版','final/R261_Glass_']]){
          const box=document.createElement('div');box.style='position:relative;overflow:hidden;width:'+w+'px;height:'+(h+38)+'px';
          box.innerHTML='<div style="font:15px/38px Microsoft YaHei,sans-serif;padding-left:15px">'+title+'　·　'+sec+' 秒</div><div style="height:'+h+'px;overflow:hidden;position:relative"><img style="position:absolute;top:-'+y+'px;left:-'+x+'px" src="'+file+sec+'s.png"></div>'
          row.append(box)
        }
        document.querySelector('#proofs').append(row)
        }""",[sec,x,y,w,h,idx])
        pg.evaluate('async ()=>{await Promise.all(Array.from(document.images, i=>i.decode()))}')
        pg.locator('#pair'+str(idx)).screenshot(path=str(wd/('compare_'+str(idx)+'.jpg')),quality=96)
    browser.close()

