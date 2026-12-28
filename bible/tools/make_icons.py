"""앱 아이콘 만들기: 펼친 성경에서 소리가 나오는 그림"""
import sys, os
from playwright.sync_api import sync_playwright
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','icons')
ART='''<g fill="none" stroke-linecap="round" stroke-linejoin="round">
<path d="M256 214C214 180 146 172 78 186v190c68-13 136-6 178 26 42-32 110-39 178-26V186c-68-14-136-6-178 28z" fill="#fff"/>
<path d="M256 214v188" stroke="#5c1420" stroke-width="12"/>
<path d="M118 236c34-5 70-1 100 13M118 284c34-5 70-1 100 13M118 332c34-5 70-1 100 13M394 236c-34-5-70-1-100 13M394 284c-34-5-70-1-100 13M394 332c-34-5-70-1-100 13" stroke="#5c1420" stroke-width="11"/>
<path d="M226 148a42 42 0 0 1 60 0M194 116a88 88 0 0 1 124 0" stroke="#ffe680" stroke-width="20"/></g>'''
def svg(r,scale): return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512"><rect width="512" height="512" rx="{r}" fill="#5c1420"/><g transform="translate(256 256) scale({scale}) translate(-256 -256)">{ART}</g></svg>'
with sync_playwright() as p:
    b=p.chromium.launch()
    for name,size,r,sc in (('icon-512',512,112,1),('icon-192',192,112,1),('apple-touch-icon',180,0,.94),('icon-maskable-512',512,0,.78)):
        pg=b.new_page(viewport={'width':size,'height':size}); pg.set_content(f'<style>*{{margin:0}}svg{{display:block;width:{size}px;height:{size}px}}</style>'+svg(r,sc)); pg.screenshot(path=f'{OUT}/{name}.png',omit_background=True); pg.close()
    b.close()
