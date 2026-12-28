#!/usr/bin/env python3
"""성경 본문 만들기 — 공개 자료에서 받아 서로 맞춰 본 뒤 data/ko.json · en.json · es.json 으로 저장

 한국어 : 성경전서 개역한글판 (대한성서공회, 1961) — 저작재산권 보호기간 2011-12-31 소멸(대한성서공회 안내). 본문은 바꾸지 않음
 영어   : Berean Standard Bible — 2023-04-30 퍼블릭 도메인으로 공개
 스페인어: Reina-Valera 1909 — 퍼블릭 도메인

 같은 번역본을 두 곳 이상에서 받아 절마다 비교하고, 다른 곳을 data/report.md 에 적습니다.
 GitHub Actions(.github/workflows/bible-data.yml)에서 실행합니다. 표준 라이브러리만 사용.
 비교 내용 전체를 파일로 보려면 --diff 를 붙입니다."""
import html, io, json, os, re, sys, time, unicodedata, urllib.request, zipfile

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, '..', 'data')
CH = [50,40,27,36,34,24,21,4,31,24,22,25,29,36,10,13,10,42,150,31,12,8,66,52,5,48,12,14,3,9,1,4,7,3,3,3,2,14,4,28,16,24,21,28,16,16,13,6,6,4,4,5,3,6,4,3,1,13,5,5,3,5,1,1,1,22]
USFM = 'GEN EXO LEV NUM DEU JOS JDG RUT 1SA 2SA 1KI 2KI 1CH 2CH EZR NEH EST JOB PSA PRO ECC SNG ISA JER LAM EZK DAN HOS JOL AMO OBA JON MIC NAM HAB ZEP HAG ZEC MAL MAT MRK LUK JHN ACT ROM 1CO 2CO GAL EPH PHP COL 1TH 2TH 1TI 2TI TIT PHM HEB JAS 1PE 2PE 1JN 2JN 3JN JUD REV'.split()
VPL = {'EZE':'EZK','JOE':'JOL','NAH':'NAM','SOL':'SNG','SON':'SNG','MAR':'MRK','JOH':'JHN','PHI':'PHP','JAM':'JAS','1JO':'1JN','2JO':'2JN','3JO':'3JN','JDE':'JUD','OBD':'OBA'}
EN = 'Genesis|Exodus|Leviticus|Numbers|Deuteronomy|Joshua|Judges|Ruth|1 Samuel|2 Samuel|1 Kings|2 Kings|1 Chronicles|2 Chronicles|Ezra|Nehemiah|Esther|Job|Psalm|Proverbs|Ecclesiastes|Song of Solomon|Isaiah|Jeremiah|Lamentations|Ezekiel|Daniel|Hosea|Joel|Amos|Obadiah|Jonah|Micah|Nahum|Habakkuk|Zephaniah|Haggai|Zechariah|Malachi|Matthew|Mark|Luke|John|Acts|Romans|1 Corinthians|2 Corinthians|Galatians|Ephesians|Philippians|Colossians|1 Thessalonians|2 Thessalonians|1 Timothy|2 Timothy|Titus|Philemon|Hebrews|James|1 Peter|2 Peter|1 John|2 John|3 John|Jude|Revelation'.split('|')

def get(url, tries=3):
    for i in range(tries):
        try:
            r = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (bible-app data builder; +https://github.com/%s)' % os.environ.get('GITHUB_REPOSITORY', '')})
            with urllib.request.urlopen(r, timeout=90) as f: return f.read()
        except Exception as e:
            err = e; time.sleep(3 * (i + 1))
    raise RuntimeError('%s — %s' % (url, err))

def tidy(s):
    s = re.sub(r'<S>\s*[\dGH]+\s*</S>', '', s); s = re.sub(r'<(sup|note|f|h\d)[^>]*>.*?</\1>', '', s, flags=re.S | re.I)
    s = html.unescape(re.sub(r'<[^>]+>', ' ', s)); s = s.replace('\u00b6', ' ').replace('\ufeff', '')
    return unicodedata.normalize('NFC', re.sub(r'\s+', ' ', s)).strip()

def empty(): return [[[] for _ in range(n)] for n in CH]
def put(B, b, c, v, text):
    if not (0 <= b < 66 and 1 <= c <= CH[b] and 1 <= v <= 200): return False
    ch = B[b][c - 1]
    while len(ch) < v: ch.append('')
    ch[v - 1] = (ch[v - 1] + ' ' + text).strip() if ch[v - 1] else text
    return True

# ---- 자료마다 다른 모양을 같은 모양으로 ----
def p_getbible(raw):
    j, B = json.loads(raw), empty()
    books = j['books'].values() if isinstance(j['books'], dict) else j['books']
    for bk in books:
        chs = bk['chapters'].values() if isinstance(bk['chapters'], dict) else bk['chapters']
        for c in chs:
            vs = c['verses'].values() if isinstance(c['verses'], dict) else c['verses']
            for v in vs: put(B, int(bk['nr']) - 1, int(v.get('chapter', c.get('chapter'))), int(v['verse']), tidy(v['text']))
    return B
def p_bolls(raw):
    B = empty()
    for v in json.loads(raw): put(B, int(v['book']) - 1, int(v['chapter']), int(v['verse']), tidy(v['text']))
    return B
def p_helloao(raw):
    B = empty()
    def words(x):
        if isinstance(x, str): return x
        if isinstance(x, dict): return x.get('text', '') if 'noteId' not in x and 'heading' not in x else ''
        return ''
    for bk in json.loads(raw)['books']:
        if bk['id'] not in USFM: continue
        for c in bk['chapters']:
            ch = c['chapter']
            for x in ch['content']:
                if x.get('type') == 'verse': put(B, USFM.index(bk['id']), int(ch['number']), int(x['number']), tidy(' '.join(words(y) for y in x['content'])).replace(' ,', ',').replace(' .', '.').replace(' ;', ';').replace(' :', ':').replace(' ?', '?').replace(' !', '!'))
    return B
def p_bsbtxt(raw):
    B, names = empty(), {n: i for i, n in enumerate(EN)}; names.update({'Psalms': 18, 'Song of Songs': 21})
    for line in raw.decode('utf-8', 'replace').splitlines():
        m = re.match(r'^([1-3]? ?[A-Za-z ]+?) (\d+):(\d+)\t(.*)$', line.strip('\ufeff\r\n'))
        if m and m.group(1).strip() in names: put(B, names[m.group(1).strip()], int(m.group(2)), int(m.group(3)), tidy(m.group(4)))
    return B
def p_vpl(raw):
    z = zipfile.ZipFile(io.BytesIO(raw)); n = [x for x in z.namelist() if x.endswith('_vpl.txt')][0]; B = empty()
    for line in z.read(n).decode('utf-8-sig').splitlines():
        m = re.match(r'^(\w{3}) (\d+):(\d+)\w?(?:-\d+)? (.*)$', line)
        if m:
            code = VPL.get(m.group(1), m.group(1))
            if code in USFM: put(B, USFM.index(code), int(m.group(2)), int(m.group(3)), tidy(m.group(4)))
    return B

SRC = {
  # getbible 자료는 150절쯤에서 말이 빠져 있고 맞춤법도 고쳐져 있어 비교용으로만 씀 (2026-12-28 확인: 대한성서공회 누리집 개역한글 창세기 1장과 같은 쪽은 bolls)
  'ko': [('bolls:KRV', 'https://bolls.life/static/translations/KRV.json', p_bolls), ('getbible:korean', 'https://api.getbible.net/v2/korean.json', p_getbible)],
  'en': [('berean:bsb.txt', 'https://bereanbible.com/bsb.txt', p_bsbtxt), ('helloao:BSB', 'https://bible.helloao.org/api/BSB/complete.json', p_helloao), ('bolls:BSB', 'https://bolls.life/static/translations/BSB.json', p_bolls), ('ebible:engbsb', 'https://ebible.org/Scriptures/engbsb_vpl.zip', p_vpl)],
  'es': [('ebible:spaRV1909', 'https://ebible.org/Scriptures/spaRV1909_vpl.zip', p_vpl), ('helloao:spa_r09', 'https://bible.helloao.org/api/spa_r09/complete.json', p_helloao), ('getbible:valera', 'https://api.getbible.net/v2/valera.json', p_getbible)],
}
NAME = {'ko': '성경전서 개역한글판', 'en': 'Berean Standard Bible', 'es': 'Reina-Valera 1909'}
MUST = {  # 받은 본문이 정말 그 번역본인지 확인하는 구절 (책 번호, 장, 절, 들어 있어야 할 말)
  'ko': [(0, 1, 1, '태초에 하나님이 천지를 창조하시니라'), (0, 1, 13, '이는 세째 날이니라'), (1, 13, 15, '처음 낳은 것을 사람의 장자로부터'), (18, 23, 1, '여호와는 나의 목자시니'), (39, 1, 1, '예수 그리스도의 세계라'), (42, 3, 16, '독생자를 주셨으니')],
  'en': [(0, 1, 1, 'In the beginning God created the heavens and the earth'), (18, 23, 1, 'The LORD is my shepherd'), (42, 3, 16, 'one and only Son')],
  'es': [(0, 1, 1, 'EN el principio'), (18, 23, 1, 'JEHOVÁ es mi pastor'), (42, 3, 16, 'de tal manera amó Dios al mundo')],
}
def key(s): return re.sub(r'[^\w]', '', unicodedata.normalize('NFKC', s)).lower()
def count(B): return sum(1 for b in B for c in b for v in c if v)
def label(b, c, v): return '%s %d:%d' % (USFM[b], c, v)

def main():
    os.makedirs(OUT, exist_ok=True); rep, ok_all = ['# 성경 본문 점검표', '', '만든 때(UTC): ' + time.strftime('%Y-%m-%d %H:%M', time.gmtime()), ''], True
    for l in SRC:
        got = []
        rep += ['## %s — %s' % (l, NAME[l]), '']
        for name, url, parse in SRC[l]:
            try:
                raw = get(url); B = parse(raw); n = count(B)
                miss = [label(b, c, v) for b, c, v, w in MUST[l] if key(w) not in key((B[b][c-1] + [''] * 200)[v-1])]
                holes = [('%s %d' % (USFM[b], c + 1)) for b in range(66) for c in range(CH[b]) if not any(B[b][c])]
                rep.append('- %s : %d절 · 빈 장 %d · 확인 구절 %s · %dKB' % (name, n, len(holes), '모두 맞음' if not miss else '다름 ' + ', '.join('%s=%r' % (m, '') for m in miss), len(raw) // 1024)); print(rep[-1])
                if miss:
                    for b, c, v, w in MUST[l]: print('   ', label(b, c, v), (B[b][c-1] + [''] * 200)[v-1][:90])
                if n > 30000 and not holes: got.append((name, B, not miss))
            except Exception as e: rep.append('- %s : 받지 못함 (%s)' % (name, str(e)[:160])); print(rep[-1])
        # 확인 구절이 모두 맞는 자료만 씀. 하나도 없으면 지금 있는 본문을 그대로 둠 (말이 빠진 자료로 덮어쓰지 않게)
        good = [g for g in got if g[2]]
        if not good: rep += ['', '**쓸 수 있는 자료를 받지 못해 지금 있는 본문을 그대로 둠**', '']; ok_all = False; continue
        name, B, _ = good[0]; rep += ['', '사용: **%s**' % name]
        for n2, B2, _ in good[1:]:
            diff, only1, only2 = [], [], []
            for b in range(66):
                for c in range(CH[b]):
                    for v in range(max(len(B[b][c]), len(B2[b][c]))):
                        x = B[b][c][v] if v < len(B[b][c]) else ''; y = B2[b][c][v] if v < len(B2[b][c]) else ''
                        if x and not y: only1.append(label(b, c + 1, v + 1))
                        elif y and not x: only2.append(label(b, c + 1, v + 1))
                        elif key(x) != key(y): diff.append((label(b, c + 1, v + 1), x, y))
            rep.append('- %s 와 비교: 글자가 다른 절 %d · 여기만 있는 절 %d · 저기만 있는 절 %d' % (n2, len(diff), len(only1), len(only2))); print(rep[-1])
            if only1: rep.append('  - 여기만: ' + ', '.join(only1[:60]))
            if only2: rep.append('  - 저기만: ' + ', '.join(only2[:60]))
            if '--diff' in sys.argv: json.dump({'base': name, 'other': n2, 'only_base': only1, 'only_other': only2, 'diff': diff}, open(os.path.join(OUT, 'diff-%s-%s.json' % (l, re.sub(r'\W+', '_', n2))), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
        json.dump({'name': NAME[l], 'source': name, 'verses': count(B), 'books': B}, open(os.path.join(OUT, l + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
        rep.append('')
    open(os.path.join(OUT, 'report.md'), 'w', encoding='utf-8').write('\n'.join(rep) + '\n')
    print('\n'.join(rep)); return 0 if ok_all else 1

if __name__ == '__main__': sys.exit(main())
