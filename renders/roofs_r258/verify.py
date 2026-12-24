from pathlib import Path
import sys,subprocess as sp,math,csv,json,hashlib
from playwright.sync_api import sync_playwright
import numpy as np
p=Path(__file__).parent.resolve()
def probe(path):
    info=json.loads(sp.check_output(['ffprobe','-loglevel','error','-show_streams','-of','json',str(path)]))['streams']
    print(path.name,[(i['codec_type'],i['duration'],i.get('nb_frames')) for i in info],flush=True)
    return info
def audio_hash(path):
    return hashlib.sha256(sp.check_output(['ffmpeg','-v','error','-i',str(path),'-map','0:a','-c','copy','-f','adts','-'])).hexdigest()
def frames(path):
    v=sp.check_output(['ffmpeg','-v','error','-i',str(path),'-an','-s','192x108','-pix_fmt','gray','-f','rawvideo','-'])
    return np.frombuffer(v,np.uint8).reshape((-1,108,192)).astype('float32')
def difference(x,y):return abs(x-y).mean(axis=(1,2))
old=p.parent/'after_rain'/'After_Rain_Preview.mp4'
new=p/'After_Rain_Roofs.mp4'
assert audio_hash(old)==audio_hash(new)
a=frames(old);b=frames(new)
assert len(a)==len(b)==1800
z=difference(a,b);print('Original MAE before/within/after',z[:450].mean(),z[450:600].mean(),z[600:].mean())
assert z[:450].mean()<2 and z[600:].mean()<2 and z[450:600].mean()>15
for v in ['Somerset','Temple','Courts']:
    fn=p/(v+'.mp4');probe(fn);x=frames(fn)
    diff=difference(x[:-1],x[1:])
    print(v,'motion',np.percentile(diff,[0,50,100]),flush=True)
    assert len(x)==150 and diff.min()>.02 and diff.max()<diff.mean()*3
    if v=='Somerset':
        print('Slot error',difference(b[450:600],x).mean())
        assert difference(b[450:600],x).mean()<2
for f in (new,p/'Bridge_to_Temple.mp4'):probe(f)
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='C:/Program Files/Google/Chrome/Application/chrome.exe',headless=True)
    page=browser.new_page(viewport={'width':1300,'height':900})
    page.on('pageerror',lambda x:print('ERROR',x))
    page.goto((p/'index.html').as_uri())
    page.wait_for_function('Array.from(document.querySelectorAll("video")).every(v=>v.readyState>=2)')
    page.locator('#progress').fill('72')
    for j in [1,2,3,0]:
        page.locator('nav button').nth(j).click()
        page.wait_for_function('!document.querySelector("video:not([hidden])").seeking')
        t=page.locator('video:not([hidden])').evaluate('v=>v.currentTime')
        assert abs(t-2.4)<.04,t
    page.locator('#next').click()
    page.wait_for_function('document.getElementById("progress").value==="73"')
    page.screenshot(path=str(p/'player.jpg'),quality=91)
    page.set_viewport_size({'width':390,'height':844})
    assert page.evaluate("document.documentElement.scrollWidth")<=390
    browser.close()
print('Viewer and edit OK')
