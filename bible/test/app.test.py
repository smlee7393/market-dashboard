"""휴대폰 크기 크롬에서 실제로 눌러 보는 점검. 목소리와 마이크는 가짜로 바꿔 '무엇을 어떤 순서로 읽는지'를 기록한다."""
import sys, re, json, time, threading, functools, http.server, os
from playwright.sync_api import sync_playwright
ROOT=sys.argv[1]; SHOT=sys.argv[2] if len(sys.argv)>2 else None
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory=ROOT)); PORT=srv.server_address[1]
threading.Thread(target=srv.serve_forever,daemon=True).start()
URL=f'http://127.0.0.1:{PORT}/'
MOCK="""
(()=>{ window.__say=[]; window.__fast=%s;
 function U(t){this.text=t;this.lang='';this.rate=1;this.volume=1} window.SpeechSynthesisUtterance=U;
 let q=[],cur=null; const V=[['Google 한국의','ko-KR'],['유나','ko-KR'],['Samantha','en-US'],['Mónica','es-ES']].map(([name,lang])=>({name,lang,voiceURI:name,localService:true,default:false}));
 const sy={paused:false,get speaking(){return !!cur},pending:false,getVoices:()=>window.__novoice?[]:V,addEventListener(){},resume(){},
  cancel(){const o=[cur,...q].filter(Boolean);q=[];if(cur)clearTimeout(cur.__t);cur=null;setTimeout(()=>o.forEach(u=>u.onerror&&u.onerror({error:'canceled'})),0)},
  speak(u){if(window.__silent)return;q.push(u);go()}};
 function go(){ if(cur||!q.length)return; const u=cur=q.shift(); if(u.volume>0)window.__say.push({t:u.text,l:u.lang,r:u.rate,v:u.voice&&u.voice.name});
  const err=window.__fail; u.__t=setTimeout(()=>{cur=null; if(err)u.onerror&&u.onerror({error:err}); else u.onend&&u.onend({}); go()}, window.__hold?1e7:Math.max(60,u.text.length*window.__fast)); }
 Object.defineProperty(window,'speechSynthesis',{value:sy,configurable:true});
 // 마이크 흉내: window.__hear = [[말, [다른 후보]], …]  (한 번 켤 때마다 하나씩)
 window.__hear=[]; window.__recs=0;
 class R{ start(){window.__recs++; setTimeout(()=>{this.onstart&&this.onstart(); const h=window.__hear.shift(); if(h===undefined||h===null){ this.__q=setTimeout(()=>{this.onerror&&this.onerror({error:'no-speech'});this.onend&&this.onend()},4000); return }
   if(h.err){this.onerror&&this.onerror({error:h.err});this.onend&&this.onend();return}
   const [say,alts]=h; const mk=(f,n)=>{const r=[{transcript:n}].concat((alts||[]).map(a=>({transcript:a})));r.isFinal=f;return r};
   this.onresult&&this.onresult({results:[mk(false,say.slice(0,Math.ceil(say.length/2)))]}); setTimeout(()=>{this.onresult&&this.onresult({results:[mk(true,say)]}); this.onend&&this.onend()},60)},40)}
  abort(){clearTimeout(this.__q); setTimeout(()=>this.onend&&this.onend(),0)} stop(){this.abort()} }
 window.SpeechRecognition=window.webkitSpeechRecognition=%s;
})();
"""
ok=bad=0
def check(name,cond,extra=''):
    global ok,bad
    if cond: ok+=1; print('  ✓',name)
    else: bad+=1; print('  ✗',name,extra)
with sync_playwright() as p:
    b=p.chromium.launch()
    def page(w=390,h=844,fast=1,mic='R',**kw):
        c=b.new_context(viewport={'width':w,'height':h},device_scale_factor=kw.pop('dpr',1),is_mobile=True,has_touch=True,locale=kw.pop('locale','ko-KR'),service_workers='block',**kw)
        pg=c.new_page(); pg.errs=[]
        pg.on('pageerror',lambda e:pg.errs.append(str(e))); pg.on('console',lambda m:pg.errs.append(m.text) if m.type=='error' else None)
        pg.add_init_script(MOCK%(fast,mic)); pg.goto(URL); pg.wait_for_selector('#books button'); return pg
    says=lambda pg:pg.evaluate('window.__say')
    def wait(pg,n,t=8000): pg.wait_for_function(f'window.__say.length>={n}',timeout=t)

    print('① 책 탭 누르면 처음부터 읽기')
    pg=page(); check('66권이 두 묶음에 모두 있음', pg.locator('#books button').count()==27 and (pg.click('#tests button:nth-child(1)') or pg.locator('#books button').count()==39)); pg.click('#tests button:nth-child(2)')
    pg.click('#books button[data-b="39"]'); wait(pg,4); s=says(pg)
    check('"마태복음 1장"이라고 먼저 말함', s[0]['t']=='마태복음 1장',s[:2]); check('천천히(0.75배)·한국어로 읽음', s[0]['r']==0.75 and s[0]['l']=='ko-KR',s[0])
    d=json.load(open(ROOT+'/data/ko.json')); norm=lambda x:re.sub(r'[^가-힣]','',x)
    check('1장 1절부터 차례로 읽음', norm(''.join(x['t'] for x in s[1:]))[:12]==norm(d['books'][39][0][0]+d['books'][39][0][1])[:12],s[1:3])
    check('읽는 절에 표시', pg.locator('.v.on').count()==1); check('단추가 "멈춤"', '멈춤' in pg.inner_text('#play'))
    pg.click('#play'); n=len(says(pg)); pg.wait_for_timeout(900); check('멈춤 누르면 멈춤', len(says(pg))==n and '듣기' in pg.inner_text('#play'))
    at=pg.evaluate('BIBLE_APP.state.at'); pg.click('#play'); wait(pg,n+1); check('듣기 누르면 그 절부터 다시', pg.evaluate('BIBLE_APP.state.at.v')>=at['v'] and says(pg)[n]['t']!='마태복음 1장' or at['v']==1,(at,says(pg)[n]))
    pg.click('#next'); pg.wait_for_timeout(150); check('뒤 절', pg.evaluate('BIBLE_APP.state.at.v')>at['v']); check('오류 없음',not pg.errs,pg.errs)
    pg.go_back(); pg.wait_for_timeout(200); check('휴대폰 뒤로 단추 → 목록으로, 소리 멈춤', pg.is_visible('#home') and not pg.evaluate('BIBLE_APP.state.on'))
    check('이어서 듣기 단추가 생김', pg.is_visible('#resume') and '마태복음 1장' in pg.inner_text('#resume'), pg.inner_text('#resume')); pg.context.close()

    print('② 찾기: 마태복음 1장 1절부터 4장 2절')
    pg=page(fast=0.2); pg.evaluate('BIBLE_APP.set.spd=3'); pg.fill('#q','마태복음 1장 1절부터 4장 2절'); pg.click('.go'); pg.wait_for_selector('.v')
    check('찾은 범위 제목', pg.inner_text('#range')=='마태복음 1장 1절 ~ 4장 2절',pg.inner_text('#range'))
    pg.wait_for_function("document.querySelector('#v39-4-2')",timeout=5000)
    ids=pg.evaluate("[...document.querySelectorAll('.v')].map(e=>e.dataset.v)"); check('1:1에서 4:2까지만 보임', ids[0]=='39.1.1' and ids[-1]=='39.4.2' and len(ids)==25+23+17+2,(ids[0],ids[-1],len(ids)))
    pg.evaluate("window.__fast=0.01"); pg.wait_for_selector('#endcard',timeout=60000); t=[x['t'] for x in says(pg)]
    check('장이 바뀔 때마다 장 이름을 말함', [x for x in t if x.startswith('마태복음')]==['마태복음 1장','마태복음 2장','마태복음 3장','마태복음 4장'],[x for x in t if x.startswith('마태')])
    body=norm(''.join(x for x in t if not x.startswith('마태복음'))); want=norm(''.join(v for c in range(3) for v in d['books'][39][c])+''.join(d['books'][39][3][:2])); check('빠짐없이 끝까지 읽고 4장 2절에서 멈춤', body==want,(len(body),len(want)))
    check('다 읽었다는 안내와 단추', '다 읽었어요' in pg.inner_text('#endcard') and '이어서 계속 듣기' in pg.inner_text('#endcard')); n=len(t)
    pg.click('#endcard button:has-text("이어서 계속 듣기")'); wait(pg,n+1); check('이어서는 4장 3절부터', pg.evaluate('BIBLE_APP.state.at.c')==4 and pg.evaluate('BIBLE_APP.state.at.v')>=3); check('오류 없음',not pg.errs,pg.errs); pg.context.close()

    print('③ 말로 찾기')
    def voice(hear,mic='R',w=390,ui='ko'):
        pg=page(fast=2,mic=mic,w=w)
        if ui!='ko': pg.click(f'#langs button:nth-child({ {"en":2,"es":3}[ui] })')
        pg.evaluate('h=>{window.__hear=h}',hear); pg.click('#mic'); return pg
    pg=voice([['마태복음 일장 일절부터 사장 이절']]); check('듣는 화면이 뜸', pg.is_visible('#listen')); pg.wait_for_selector('.v',timeout=5000); check('"일장 일절부터 사장 이절"을 알아들음', pg.inner_text('#range')=='마태복음 1장 1절 ~ 4장 2절',pg.inner_text('#range')); wait(pg,2); check('바로 읽기 시작', says(pg)[0]['t']=='마태복음 1장'); pg.context.close()
    pg=voice([['마태 보금 오장',['매태복음 5장']]]); pg.wait_for_selector('.v',timeout=5000); check('이름을 잘못 들어도 찾음', pg.evaluate('BIBLE_APP.state.at.c')==5); pg.context.close()
    pg=voice([['마태복음'],['5장 3절부터 12절']]); pg.wait_for_timeout(400); check('책 이름만 말하면 한 번 더 기다림','더 말씀하셔도' in pg.inner_text('#ltitle'),pg.inner_text('#ltitle')); pg.wait_for_selector('.v',timeout=6000); check('이어 말한 장·절을 합침', pg.inner_text('#range')=='마태복음 5장 3절 ~ 12절',pg.inner_text('#range')); pg.context.close()
    pg=voice([['창세기']]); pg.wait_for_selector('.v',timeout=8000); check('더 말이 없으면 그 책 처음부터', pg.evaluate('BIBLE_APP.state.at')['b']==0 and pg.evaluate('BIBLE_APP.state.at.c')==1); pg.context.close()
    pg=voice([{'err':'not-allowed'}]); pg.wait_for_timeout(300); check('마이크를 막아 두면 글자판 안내', '마이크를 쓸 수 없어요' in pg.inner_text('#listen') and '글자판' in pg.inner_text('#lstop')); pg.click('#lstop'); check('글자판 찾기로 이동', pg.evaluate("document.activeElement.id")=='q' and not pg.is_visible('#listen')); pg.context.close()
    pg=voice([],mic='undefined'); pg.wait_for_timeout(200); check('마이크 기능이 없는 휴대폰도 안내', '마이크를 쓸 수 없어요' in pg.inner_text('#listen')); pg.context.close()
    pg=voice([{'err':'no-speech'},['시편 이십삼편']]); pg.wait_for_selector('#lagain',timeout=4000); check('못 들었을 때 다시 말하기','잘 못 들었어요' in pg.inner_text('#ltitle')); pg.click('#lagain'); pg.wait_for_selector('.v',timeout=5000); check('다시 말해서 찾음','시편 23편' in pg.inner_text('#where')); pg.context.close()
    pg=voice([['Matthew chapter one verse one to chapter four verse two']],ui='en'); pg.wait_for_selector('.v',timeout=5000); check('영어로 말해도 찾음', pg.inner_text('#range')=='Matthew 1:1 – 4:2',pg.inner_text('#range')); wait(pg,1); check('영어 목소리로 읽음', says(pg)[0]['l']=='en-US' and says(pg)[0]['t']=='Matthew, chapter 1',says(pg)[0]); pg.context.close()
    pg=voice([['Mateo capítulo uno versículo uno hasta capítulo cuatro versículo dos']],ui='es'); pg.wait_for_selector('.v',timeout=5000); check('스페인어로 말해도 찾음', pg.inner_text('#range')=='Mateo 1:1 – 4:2',pg.inner_text('#range')); wait(pg,1); check('스페인어 목소리로 읽음', says(pg)[0]['l']=='es-ES' and says(pg)[0]['t']=='Mateo, capítulo 1',says(pg)[0]); pg.context.close()

    print('④ 세 언어 함께 듣기')
    pg=page(fast=0.5); pg.click('#langs button:nth-child(4)'); pg.fill('#q','시편 23편 1절'); pg.click('.go'); pg.wait_for_selector('#endcard',timeout=15000); s=says(pg)
    check('한국어→영어→스페인어 차례', [x['l'] for x in s if not x['t'].startswith('시편')][0]=='ko-KR' and [k for i,k in enumerate(x['l'] for x in s) if i==0 or k!=s[i-1]['l']]==['ko-KR','en-US','es-ES'],[(x['l'],x['t'][:20]) for x in s]); check('세 언어가 한 절에 함께 보임', pg.locator('.v span[data-k]').count()==3); pg.context.close()

    print('⑤ 그 밖')
    pg=page(fast=0.3); pg.fill('#q','마태복음 30장'); pg.click('.go'); check('없는 장은 알려 줌', pg.inner_text('#msg')=='마태복음은 28장까지 있어요.',pg.inner_text('#msg'))
    pg.fill('#q','마태복음 1장 40절'); pg.click('.go'); pg.wait_for_selector('.v'); check('없는 절은 마지막 절로', '25절까지 있어요' in pg.inner_text('#range'),pg.inner_text('#range')); pg.click('#back'); pg.wait_for_timeout(150)
    pg.fill('#q','여호와는 나의 목자시니'); pg.click('.go'); pg.wait_for_selector('#results button'); check('말씀 한 구절로도 찾음', '시편 23편 1절' in pg.inner_text('#results'),pg.inner_text('#results')[:80]); pg.click('#results button'); pg.wait_for_selector('.v.on'); check('그 절부터 읽음', pg.evaluate('BIBLE_APP.state.at')['v']==1 and pg.evaluate('BIBLE_APP.state.at.c')==23)
    pg.click('#back'); pg.wait_for_timeout(150); pg.fill('#q','마태복음 17장 20절부터 22절'); pg.click('.go'); pg.wait_for_selector('#endcard',timeout=15000); check('"(없음)"으로 비어 있는 절은 읽지 않음', not any('없음' in x['t'] for x in says(pg)))
    pg.click('#back'); pg.wait_for_timeout(150); pg.fill('#q','예레미야 32장 4절'); pg.click('.go'); pg.wait_for_selector('.v.on'); note=pg.inner_text('#range'); real='(3절' in d['books'][23][31][3]; check('앞 절에 묶인 절은 묶인 절을 읽음', (not real) or ('한데 묶인' in note and pg.evaluate('BIBLE_APP.state.at.v')==3),note)
    pg.click('#back'); pg.wait_for_timeout(150); pg.fill('#q','유다서'); pg.click('.go'); pg.wait_for_selector('.v'); pg.evaluate("BIBLE_APP.set.spd=3;window.__fast=0.01"); pg.wait_for_selector('#endcard',timeout=40000); check('책이 끝나면 다음 책 단추','다음 책 듣기: 요한계시록' in pg.inner_text('#endcard'),pg.inner_text('#endcard'))
    pg.click('#where'); check('장 고르기', pg.locator('#chgrid button').count()==1); pg.go_back(); pg.wait_for_timeout(100); check('뒤로 단추는 창만 닫음', pg.is_visible('#reader') and not pg.is_visible('#chaps')); check('오류 없음',not pg.errs,pg.errs); pg.context.close()
    pg=page(); pg.evaluate("window.__fail='voice-unavailable'"); pg.click('#books button[data-b="39"]'); pg.wait_for_selector('#endcard',timeout=8000); check('목소리가 없는 휴대폰이면 알려 주고 멈춤','한국어 목소리' in pg.inner_text('#endcard') and not pg.evaluate('BIBLE_APP.state.on'),pg.inner_text('#endcard')); pg.context.close()
    pg=page(); pg.evaluate("window.__silent=1"); pg.click('#books button[data-b="39"]'); pg.wait_for_selector('#endcard',timeout=9000); check('소리가 막힌 휴대폰이면 "듣기"를 누르라고 알려 줌','듣기' in pg.inner_text('#endcard') and not pg.evaluate('BIBLE_APP.state.on'),pg.inner_text('#endcard')); pg.evaluate("window.__silent=0"); pg.click('#play'); wait(pg,2); check('누르면 이어서 읽음', says(pg)[0]['t']=='마태복음 1장',says(pg)[:2]); pg.click('#next'); pg.click('#next'); pg.click('#next'); pg.evaluate("window.__fail='not-allowed'"); pg.wait_for_selector('#endcard',timeout=9000); v=pg.evaluate('BIBLE_APP.state.at.v'); pg.evaluate("window.__fail=null"); pg.click('#play'); pg.wait_for_timeout(200); check('중간에 끊겨도 그 절부터 다시', v>1 and pg.evaluate('BIBLE_APP.state.at.v')>=v,v); pg.context.close()
    pg=page(fast=6); pg.click('#langs button:nth-child(4)'); pg.fill('#q','요한복음 3장 16절부터 18절'); pg.click('.go'); pg.wait_for_function("BIBLE_APP.state.at&&BIBLE_APP.state.at.k===2",timeout=15000); pg.wait_for_timeout(700); r=pg.evaluate("(()=>{const s=document.querySelector('.v.on span[data-k=\"2\"]').getBoundingClientRect(),b=document.querySelector('.player').getBoundingClientRect();return [s.top,b.top]})()"); check('함께 듣기: 읽는 언어가 화면에 보임', 60<=r[0]<r[1]-60,r); pg.context.close()
    pg=page(locale='es-MX'); check('스페인어 휴대폰은 스페인어로 시작', 'La Biblia' in pg.inner_text('h1')); pg.context.close()
    pg=page(locale='en-US'); check('영어 휴대폰은 영어로 시작', 'Read-Aloud' in pg.inner_text('h1')); pg.context.close()

    print('⑥ 폭: 옆으로 넘치는 곳이 없는지')
    for w in (190,280,320,360,390,430,768,1280):
        for l in (1,2,3,4):
            pg=page(w=w,h=760); pg.click(f'#langs button:nth-child({l})'); over=[]
            f="(()=>{const W=document.documentElement.clientWidth,o=[];if(document.documentElement.scrollWidth>W)o.push('page '+document.documentElement.scrollWidth);document.querySelectorAll('button,h1,h2,h3,input,.v,.bar,.player,label,p').forEach(e=>{if(!e.offsetParent)return;const r=e.getBoundingClientRect();if(r.right>W+1||r.left<-1)o.push((e.id||e.className||e.tagName)+':'+(e.textContent||'').slice(0,16));if(e.tagName==='BUTTON'&&(e.scrollWidth>e.clientWidth+2||e.scrollHeight>e.clientHeight+3))o.push('글자넘침 '+(e.textContent||'').slice(0,18)+' '+e.scrollWidth+'>'+e.clientWidth)});return o})()"
            for tb in (1,2): pg.click(f'#tests button:nth-child({tb})'); over+=pg.evaluate(f)
            pg.evaluate("window.__hold=1"); pg.click('#books button[data-b="51"]'); pg.wait_for_selector('.v'); over+=pg.evaluate(f); pg.click('#where'); over+=pg.evaluate(f); pg.click('#chaps .x'); pg.click('#play'); pg.evaluate("document.querySelector('#openSet1').click()"); over+=pg.evaluate(f); pg.click('#sets .x'); pg.evaluate("document.querySelector('#mic').click()"); pg.wait_for_timeout(60); over+=pg.evaluate(f)
            check(f'폭 {w} · 언어 {l}', not over and not pg.errs, (over[:6],pg.errs)); pg.context.close()
    if SHOT:
        os.makedirs(SHOT,exist_ok=True)
        for w,h,nm in ((360,780,'m'),(190,600,'s'),(1100,800,'d')):
            pg=page(w=w,h=h,dpr=2 if nm=='m' else 1); pg.screenshot(path=f'{SHOT}/{nm}-home.png'); pg.screenshot(path=f'{SHOT}/{nm}-homefull.png',full_page=True)
            pg.evaluate("window.__hold=1"); pg.fill('#q','마태복음 1장 1절부터 4장 2절'); pg.click('.go'); pg.wait_for_selector('.v'); pg.click('#next'); pg.click('#next'); pg.wait_for_timeout(700); pg.screenshot(path=f'{SHOT}/{nm}-read.png')
            pg.click('#where'); pg.wait_for_timeout(100); pg.screenshot(path=f'{SHOT}/{nm}-chap.png'); pg.click('#chaps .x'); pg.click('#back'); pg.wait_for_timeout(150)
            pg.evaluate("window.__hear=[]"); pg.click('#mic'); pg.wait_for_timeout(200); pg.screenshot(path=f'{SHOT}/{nm}-mic.png'); pg.click('#lstop'); pg.click('#openSet1'); pg.wait_for_timeout(100); pg.screenshot(path=f'{SHOT}/{nm}-set.png'); pg.context.close()
    b.close()
print(f'\n점검 {ok+bad}개 중 {ok}개 통과'); sys.exit(1 if bad else 0)
