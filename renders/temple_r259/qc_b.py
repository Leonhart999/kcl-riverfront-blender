from pathlib import Path
import json, subprocess as sp, time
from playwright.sync_api import sync_playwright
from PIL import Image
p=Path(__file__).resolve().parent
with sync_playwright() as tool:
    browser=tool.chromium.launch(headless=True,executable_path="C:/Program Files/Google/Chrome/Application/chrome.exe")
    page=browser.new_page(viewport={"width":1280,"height":800})
    errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto((p/'compare.html').as_uri()+'#match')
    page.wait_for_function("document.getElementById('tc').textContent.startsWith('150') && [...document.querySelectorAll('video')].every(v=>v.readyState>=2&&!v.seeking)",timeout=16000)
    print('Screenshot frame',page.locator('video').evaluate_all('(vs)=>vs.map(v=>[v.videoWidth,v.currentTime])'),flush=True)
    page.locator('#newbtn').click()
    assert page.locator('#old').evaluate("v=>v.style.clipPath").find('100%')!=-1
    page.locator('#back').click()
    page.wait_for_function("document.getElementById('tc').textContent.startsWith('149')")
    page.locator('#play').click()
    page.wait_for_function("document.getElementById('fresh').currentTime<3")
    page.locator('#play').click()
    page.locator('#match').click()
    page.wait_for_timeout(500)
    for name in page.locator('a').evaluate_all('(as)=>as.map(v=>v.getAttribute("href"))'):
        assert (p/name).is_file(),name
    assert page.locator('img').evaluate_all('(xs)=>xs.every(x=>x.naturalWidth===1920)')
    assert not errors,errors
    page.set_viewport_size({"width":390,"height":840})
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    browser.close()
for f in (p/'full_b').glob('*.png'):
    with Image.open(f) as im:
        assert im.size==(1920,1080)
        im.verify()
for name,expected in [('Temple_R259b',150),('To_Courts',112),('Temple_Flight',262),('After_Rain_Temple',1800)]:
    f=p/(name+'.mp4')
    data=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(f)]))['streams']
    a=data[0]
    assert int(a['nb_frames'])==expected and a['avg_frame_rate']=='30/1' and a['width']==1280 and a['height']==720
    print(name,len(data),a['duration'],a['nb_frames'])
    if expected>150:assert len(data)==2
    sp.run(['ffmpeg','-v','error','-xerror','-i',str(f),'-f','null','-'],check=True)
print('QC passed')
