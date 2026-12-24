from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parent
url=(root/'index.html').as_uri()
with sync_playwright() as p:
    b=p.chromium.launch(headless=True,executable_path='C:/Program Files/Google/Chrome/Application/chrome.exe',args=['--disable-gpu','--disable-extensions','--disable-background-networking'])
    context=b.new_context(viewport={'width':1456,'height':912},locale='zh-CN')
    page=context.new_page()
    logs=[]
    page.on('pageerror',lambda e:logs.append(str(e)))
    page.on('requestfailed',lambda r:logs.append(str(r.url)))
    page.set_default_timeout(8000)
    page.goto(url)
    def ready():
        page.wait_for_function('Array.from(document.images).every(im=>im.complete && im.naturalWidth===1920 && im.naturalHeight===1080)')
    ready()
    print('default',page.locator('#tc').inner_text(),page.locator('#view').bounding_box(),page.evaluate("document.body.scrollHeight"))
    assert page.locator('#tc').inner_text()=='00:40'
    assert page.locator('#view').get_attribute('data-mode')=='new'
    page.screenshot(path=str(root/'review-desktop.png'),full_page=True)
    for k,n in enumerate((38,40,41,54,57)):
        page.locator('#gallery button').nth(k).click()
        ready()
        assert page.locator('#tc').inner_text()==f'00:{n}'
        assert page.locator('#png').get_attribute('href').endswith(f'{n}s.png')
    page.keyboard.press('s')
    assert page.locator('#view').get_attribute('data-mode')=='split'
    r=page.locator('#view').bounding_box()
    y=r['y']+.44*r['height']
    page.mouse.move(r['x']+r['width']*.5,y)
    page.mouse.down()
    page.mouse.move(r['x']+r['width']*.41,y,steps=5)
    page.mouse.up()
    assert abs(float(page.locator('#view').evaluate("e=>e.style.getPropertyValue('--split')").strip('%'))-41)<.5
    page.screenshot(path=str(root/'review-split.png'))
    page.locator('#plus').click()
    assert page.locator('#fit').inner_text()=='1.5×'
    page.locator('#fit').click()
    page.keyboard.press('a')
    assert page.locator('#view').get_attribute('data-mode')=='old'
    page.keyboard.press('ArrowLeft')
    ready()
    assert page.locator('#tc').inner_text()=='00:54'
    page.keyboard.press('b')
    assert page.locator('#view').get_attribute('data-mode')=='new'
    page.keyboard.press('f')
    page.wait_for_function('!!document.fullscreenElement')
    page.keyboard.press('f')
    page.wait_for_function('!document.fullscreenElement')
    for w,h in [(1920,1080),(1366,768),(1280,720),(1090,768),(859,560),(390,844)]:
        page.set_viewport_size({'width':w,'height':h})
        page.goto(url+'#57-split')
        ready()
        page.wait_for_function('document.getElementById("tc").textContent==="00:57"')
        print(w,h,page.evaluate('[document.body.scrollWidth,document.body.scrollHeight]'))
        assert page.evaluate('document.body.scrollWidth<=innerWidth')
        if w<500:page.screenshot(path=str(root/'review-small.png'),full_page=True)
    assert not logs,logs
    print('PASS')
    context.close()
    b.close()
