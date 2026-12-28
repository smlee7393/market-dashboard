"""인터넷이 끊겨도 열리고 읽는지"""
import sys, threading, functools, http.server
from playwright.sync_api import sync_playwright
ROOT=sys.argv[1]
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory=ROOT)); URL=f'http://127.0.0.1:{srv.server_address[1]}/'
threading.Thread(target=srv.serve_forever,daemon=True).start()
with sync_playwright() as p:
    b=p.chromium.launch(); c=b.new_context(viewport={'width':390,'height':800},locale='ko-KR'); pg=c.new_page(); pg.goto(URL); pg.wait_for_selector('#books button')
    pg.wait_for_function("navigator.serviceWorker.ready.then(()=>true)"); pg.wait_for_function("caches.open('bible-data').then(c=>c.keys()).then(k=>k.length>0)"); pg.wait_for_function("navigator.serviceWorker.controller!==null")
    c.set_offline(True); srv.shutdown(); pg.reload(); pg.wait_for_selector('#books button',timeout=9000); pg.fill('#q','마태복음 1장 1절부터 4장 2절'); pg.click('.go'); pg.wait_for_selector('.v',timeout=9000)
    print('인터넷을 끊고 다시 열기: 책',pg.locator('#books button').count(),'권 ·',pg.inner_text('#range'),'·',pg.locator('.v').count(),'절 보임'); b.close()
