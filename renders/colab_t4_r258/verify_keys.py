from pathlib import Path
import hashlib,zipfile,sys,re
from PIL import Image
p=Path(__file__).resolve().parent
shots=['5_32_0.5','1_32_0.8','13_32_0.5','5_32_0.83','4_32_0.32']
names=['R258_'+s+'.png' for s in shots]
if len(sys.argv)>1:
    expected=sys.argv[1]
    archive=next(a for a in (Path.home()/'Downloads').glob('KCL_R258_Keys*.zip') if hashlib.sha256(a.read_bytes()).hexdigest()==expected)
    with zipfile.ZipFile(archive) as f:
        assert set(f.namelist())==set(names+['R258.log']) and not f.testzip()
        for filename in f.namelist():
            f.extract(filename,p)
    print('Verified',archive.name,expected)
for name in names:
    with Image.open(p/name) as im:
        assert im.size==(1920,1080)
        im.verify()
    print(name, (p/name).stat().st_size)
log=(p/'R258.log').read_text(encoding='utf8',errors='replace')
print([l[:130] for l in log.splitlines() if l.startswith(('BENCH','WALK','CYCLES_CINEMA_READY','Error:','Traceback'))])
assert log.count('BENCH ')==8 and 'R258 Aldwych radius applied' in log and 'WALK 60' in log and 'WALK 61' in log
from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='C:/Program Files/Google/Chrome/Application/chrome.exe',headless=True)
    tab=b.new_page(viewport={'width':1360,'height':900})
    tab.on('pageerror',lambda x:print('ERROR',x))
    tab.goto((p/'index.html').as_uri())
    for i in range(5):
        tab.locator('#tabs button').nth(i).click()
        tab.wait_for_function('document.querySelector("#new").naturalWidth===1920',timeout=4000)
        if i in (0,2):
            tab.locator('#swap').click()
            tab.wait_for_function('document.querySelector("#old").naturalWidth===1920',timeout=4000)
            tab.locator('#slide').fill("56")
            tab.locator('#swap').click()
        tab.locator('#size').click()
        assert tab.locator('#stage').bounding_box()['width']==1920
        tab.locator('#size').click()
        tab.locator('#stage').screenshot(path=str(p/('view'+str(i)+'.jpg')),quality=95)
    tab.set_viewport_size({'width':390,'height':845})
    assert tab.evaluate('document.documentElement.scrollWidth')==390
    print('Viewer checked')
    b.close()
