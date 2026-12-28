/* 읽어 주는 성경 — 화면과 읽기 */
(function () {
  'use strict';
  var BOOKS = window.BIBLE_BOOKS, GROUPS = window.BIBLE_GROUPS, REF = window.BIBLE_REF, SAY = window.BIBLE_SAY, LAST = REF.LAST;
  var $ = function (id) { return document.getElementById(id); };
  function el(tag, attrs, text) {
    var e = document.createElement(tag), k;
    for (k in attrs || {}) if (k === 'class') e.className = attrs[k]; else e.setAttribute(k, attrs[k]);
    if (text !== undefined && text !== null) e.textContent = text;
    return e;
  }
  function josa(w, a, b) { var c = w.charCodeAt(w.length - 1) - 0xAC00; return w + (c >= 0 && c <= 11171 && c % 28 ? a : b); }

  /* ---------- 화면 글 (세 언어) ---------- */
  var T = {
    ko: {
      title: '읽어 주는 성경', findLabel: '어디를 읽어 드릴까요?', ph: '예) 시편 23편', mic: '말로 찾기', go: '찾기',
      egs: ['마태복음 1장 1절부터 4장 2절', '시편 23편', '요한복음 3장 16절'],
      tests: ['구약', '신약'], count: function (n) { return n + '권'; },
      unit: function (b, c) { return c + (BOOKS[b].id === 'PSA' ? '편' : '장'); },
      all: '함께 듣기', resume: '이어서 듣기', back: '목록', prev: '앞 절', next: '뒤 절', play: '듣기', pause: '멈춤',
      settings: '글자 크기 · 속도 · 목소리', speed: '읽는 속도', speeds: ['아주 천천히', '천천히', '보통', '조금 빠르게'], spd: '속도: ',
      size: '글자 크기', sizes: ['보통', '크게', '아주 크게', '가장 크게'], siz: '글자: ',
      num: '절 번호도 읽기', nums: ['안 읽기', '읽기'], voice: '목소리', tryv: '들어 보기', sample: '안녕하세요. 이 목소리로 천천히 읽어 드릴게요.',
      voiceHint: '휴대폰 설정에서 "음성" 또는 "TTS"를 찾아 한국어 고품질 목소리를 내려받으면 더 또렷하게 들려요.', auto: '자동으로 고르기', noVoiceOpt: '이 휴대폰에 없어요',
      listening: '듣고 있어요. 말씀하세요', leg: '예) 마태복음 1장 1절부터 4장 2절', wait: '몇 장 몇 절인지 더 말씀하셔도 돼요', again: '다시 말하기', stop: '그만두기',
      nohear: '잘 못 들었어요', nohear2: '휴대폰을 가까이 대고 천천히 말씀해 주세요.', micOff: '마이크를 쓸 수 없어요',
      micHelp: '찾기 칸을 누른 다음, 글자판에 있는 마이크 그림을 누르고 말씀해 주세요.', type: '글자판으로 찾기',
      choose: function (n) { return n + ', 어디를 들을까요?'; }, whole: '처음부터',
      done: function (n) { return n + ', 다 읽었어요'; }, replay: '다시 듣기', goon: '이어서 계속 듣기', nextBook: '다음 책 듣기: ',
      errCh: function (n, m, b) { return josa(n, '은', '는') + ' ' + T.ko.unit(b, m) + '까지 있어요.'; },
      errV: function (n, m) { return josa(n, '은', '는') + ' ' + m + '절까지 있어요.'; },
      bound: '여러 절이 한데 묶인 말씀이에요', noVerse: '성경에 "없음"으로 적힌 절이에요',
      empty: '책 이름이나 말씀을 적어 주세요.', none: '찾지 못했어요. "마태복음 5장"처럼 말하거나 적어 보세요.',
      found: function (n) { return n + '곳에서 찾았어요'; }, near: '비슷한 말씀이에요', clear: '책 목록 보기',
      loading: '성경을 가져오고 있어요…', loading2: '처음 한 번만 받아요.', loadErr: '성경을 가져오지 못했어요. 인터넷 연결을 확인해 주세요.', retry: '다시 하기',
      install: '휴대폰에 앱으로 설치하기', ios: '아래쪽 공유 단추(□↑)를 누르고 "홈 화면에 추가"를 누르세요.',
      noTTS: '이 화면에서는 소리가 안 나요. 크롬이나 사파리에서 열어 주세요.', kakao: '카카오톡 안에서는 소리가 안 날 수 있어요.', openOut: '다른 인터넷 앱으로 열기',
      noVoice: '이 휴대폰에 한국어 목소리가 없는 것 같아요. 휴대폰 설정의 "글자 읽어주기(TTS)"에서 한국어를 내려받아 주세요.', tap: '아래 "듣기"를 눌러 주세요.',
      credits: '한국어 본문은 「성경전서 개역한글판」(대한성서공회 발행)을 그대로 실었습니다. English: Berean Standard Bible (public domain). Español: Reina-Valera 1909 (dominio público).'
    },
    en: {
      title: 'Read-Aloud Bible', findLabel: 'What shall I read to you?', ph: 'e.g. Psalm 23', mic: 'Speak', go: 'Find',
      egs: ['Matthew 1:1 to 4:2', 'Psalm 23', 'John 3:16'],
      tests: ['Old Testament', 'New Testament'], count: function (n) { return n + ' books'; },
      unit: function (b, c) { return c; }, all: 'All three', resume: 'Continue listening', back: 'Books', prev: 'Back', next: 'Next', play: 'Listen', pause: 'Pause',
      settings: 'Text size · Speed · Voice', speed: 'Reading speed', speeds: ['Very slow', 'Slow', 'Normal', 'A bit faster'], spd: 'Speed: ',
      size: 'Text size', sizes: ['Normal', 'Large', 'Very large', 'Largest'], siz: 'Text: ',
      num: 'Read verse numbers', nums: ['No', 'Yes'], voice: 'Voice', tryv: 'Try it', sample: 'Hello. I will read slowly in this voice.',
      voiceHint: 'You can download a clearer voice in your phone settings: look for "Voices" or "Text-to-speech".', auto: 'Choose for me', noVoiceOpt: 'Not on this phone',
      listening: 'Listening. Please speak', leg: 'e.g. Matthew chapter 1 verse 1 to chapter 4 verse 2', wait: 'You can add the chapter and verse', again: 'Speak again', stop: 'Cancel',
      nohear: 'I did not catch that', nohear2: 'Hold the phone closer and speak slowly.', micOff: 'The microphone is not available',
      micHelp: 'Tap the search box, then tap the microphone on your keyboard and speak.', type: 'Use the keyboard',
      choose: function (n) { return n + ': where shall I start?'; }, whole: 'From the start',
      done: function (n) { return 'Finished: ' + n; }, replay: 'Listen again', goon: 'Keep reading', nextBook: 'Next book: ',
      errCh: function (n, m) { return n + ' has ' + m + (m > 1 ? ' chapters.' : ' chapter.'); }, errV: function (n, m) { return n + ' has ' + m + ' verses.'; },
      bound: 'These verses are printed together', noVerse: 'This verse is not in this translation',
      empty: 'Type a book name or a verse.', none: 'Nothing found. Try "Matthew 5".',
      found: function (n) { return 'Found in ' + n + (n > 1 ? ' places' : ' place'); }, near: 'Similar verses', clear: 'Show the books',
      loading: 'Getting the Bible…', loading2: 'This happens only once.', loadErr: 'Could not get the Bible. Please check your internet connection.', retry: 'Try again',
      install: 'Install on this phone', ios: 'Tap the Share button (□↑), then "Add to Home Screen".',
      noTTS: 'This screen cannot play sound. Please open it in Chrome or Safari.', kakao: 'Sound may not work inside this app.', openOut: 'Open in another browser',
      noVoice: 'This phone seems to have no English voice. Please download one in your text-to-speech settings.', tap: 'Tap "Listen" below.',
      credits: 'English text: Berean Standard Bible (public domain). 한국어: 성경전서 개역한글판 (대한성서공회). Español: Reina-Valera 1909 (dominio público).'
    },
    es: {
      title: 'La Biblia en voz alta', findLabel: '¿Qué quiere escuchar?', ph: 'Ej.: Salmo 23', mic: 'Hablar', go: 'Buscar',
      egs: ['Mateo 1:1 a 4:2', 'Salmo 23', 'Juan 3:16'],
      tests: ['Antiguo Testamento', 'Nuevo Testamento'], count: function (n) { return n + ' libros'; },
      unit: function (b, c) { return c; }, all: 'Las tres', resume: 'Seguir escuchando', back: 'Libros', prev: 'Atrás', next: 'Siguiente', play: 'Escuchar', pause: 'Pausa',
      settings: 'Letra · Velocidad · Voz', speed: 'Velocidad', speeds: ['Muy lenta', 'Lenta', 'Normal', 'Más rápida'], spd: 'Voz: ',
      size: 'Tamaño de letra', sizes: ['Normal', 'Grande', 'Muy grande', 'La mayor'], siz: 'Letra: ',
      num: 'Leer los números de versículo', nums: ['No', 'Sí'], voice: 'Voz', tryv: 'Probar', sample: 'Hola. Voy a leer despacio con esta voz.',
      voiceHint: 'En los ajustes del teléfono puede descargar una voz más clara: busque "Voces" o "Texto a voz".', auto: 'Elegir por mí', noVoiceOpt: 'No está en este teléfono',
      listening: 'Le escucho. Hable', leg: 'Ej.: Mateo capítulo 1 versículo 1 hasta capítulo 4 versículo 2', wait: 'Puede añadir el capítulo y el versículo', again: 'Hablar otra vez', stop: 'Cancelar',
      nohear: 'No le he oído bien', nohear2: 'Acerque el teléfono y hable despacio.', micOff: 'No se puede usar el micrófono',
      micHelp: 'Toque la casilla de búsqueda y luego el micrófono del teclado, y hable.', type: 'Usar el teclado',
      choose: function (n) { return n + ': ¿desde dónde?'; }, whole: 'Desde el principio',
      done: function (n) { return 'Terminado: ' + n; }, replay: 'Escuchar otra vez', goon: 'Seguir leyendo', nextBook: 'Libro siguiente: ',
      errCh: function (n, m) { return n + ' tiene ' + m + (m > 1 ? ' capítulos.' : ' capítulo.'); }, errV: function (n, m) { return n + ' tiene ' + m + ' versículos.'; },
      bound: 'Estos versículos van juntos', noVerse: 'Este versículo no está en esta traducción',
      empty: 'Escriba un libro o un versículo.', none: 'No se ha encontrado. Pruebe con "Mateo 5".',
      found: function (n) { return 'Encontrado en ' + n + (n > 1 ? ' lugares' : ' lugar'); }, near: 'Versículos parecidos', clear: 'Ver los libros',
      loading: 'Cargando la Biblia…', loading2: 'Solo ocurre una vez.', loadErr: 'No se ha podido cargar la Biblia. Revise la conexión a internet.', retry: 'Reintentar',
      install: 'Instalar en este teléfono', ios: 'Toque el botón Compartir (□↑) y luego "Añadir a pantalla de inicio".',
      noTTS: 'Esta pantalla no puede reproducir sonido. Ábrala en Chrome o Safari.', kakao: 'Es posible que aquí no haya sonido.', openOut: 'Abrir en otro navegador',
      noVoice: 'Parece que este teléfono no tiene voz en español. Descárguela en los ajustes de texto a voz.', tap: 'Toque "Escuchar" abajo.',
      credits: 'Texto en español: Reina-Valera 1909 (dominio público). 한국어: 성경전서 개역한글판 (대한성서공회). English: Berean Standard Bible (public domain).'
    }
  };
  var LANGS = [['ko', '한국어'], ['en', 'English'], ['es', 'Español'], ['all', '함께 듣기']];
  var RATE = [0.6, 0.75, 0.9, 1.05], GAP = [900, 650, 400, 250], INNER = [380, 220, 90, 20], SIZE = [20, 24, 29, 35];

  /* ---------- 기억해 두는 것 ---------- */
  function get(k) { try { return JSON.parse(localStorage.getItem(k) || 'null'); } catch (e) { return null; } }
  function put(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} }
  var S = { lang: 'ko', spd: 1, siz: 1, num: 0, test: 1, voice: {} }, saved = get('bible-set-v1');
  if (saved) Object.keys(S).forEach(function (k) { if (saved[k] !== undefined) S[k] = saved[k]; });
  else if (!/^ko/i.test(navigator.language || 'ko')) S.lang = /^es/i.test(navigator.language) ? 'es' : 'en';   // 외국어 휴대폰이면 그 언어로 시작
  function keepSet() { put('bible-set-v1', S); }
  function ui() { return S.lang === 'all' ? 'ko' : S.lang; }
  function t(k) { return T[ui()][k]; }
  function langs() { return S.lang === 'all' ? ['ko', 'en', 'es'] : [S.lang]; }

  /* ---------- 본문 ---------- */
  var DATA = {}, WAIT = {}, DATA_VER = 1;
  function load(l) {
    if (DATA[l]) return Promise.resolve(DATA[l]);
    if (!WAIT[l]) {
      var url = new URL('data/' + l + '.json?v=' + DATA_VER, location.href).href;
      WAIT[l] = fetch(url).then(function (r) { if (!r.ok) throw new Error('http ' + r.status); return r.json(); })
        .then(function (j) {
          DATA[l] = j.books;
          // 한 번 받은 본문은 휴대폰에 저장해 두어 인터넷이 없어도 읽게 함
          try { if (window.caches) caches.open('bible-data').then(function (c) { return c.match(url).then(function (h) { return h || c.add(url); }); }).catch(function () {}); } catch (e) {}
          return DATA[l];
        })
        .catch(function (e) { WAIT[l] = null; throw e; });
    }
    return WAIT[l];
  }
  function loadAll() { return Promise.all(langs().map(load)); }
  // '(없음)', '(3절에 포함되어 있음)'처럼 안내만 적힌 절은 화면에 보여 주기만 하고 읽지 않음
  var NOTE = /^\s*\(?\s*(없\s*음|상\s*동|(앞|윗|뒷|\d+)\s*절(과|에|의)?.*(같음|동일|상동|있음))\s*\.?\s*\)?\s*$/;
  function raw(l, b, c, v) { var bk = DATA[l] && DATA[l][b], ch = bk && bk[c - 1]; var x = (ch && ch[v - 1]) || ''; return l === 'es' ? x.replace(/[\[\]]/g, '') : x; }   // 스페인어의 [ ]는 옮긴이가 보탠 말 표시라 지움
  function verse(l, b, c, v) { var x = raw(l, b, c, v); return NOTE.test(x) ? '' : x; }
  function anyVerse(b, c, v) { return langs().some(function (l) { return verse(l, b, c, v); }); }
  function lastV(b, c) {
    var m = 0;
    langs().forEach(function (l) { var bk = DATA[l] && DATA[l][b], ch = bk && bk[c - 1]; if (ch && ch.length > m) m = ch.length; });
    return m;
  }

  function name(b, l) { return BOOKS[b][l || ui()]; }
  function chName(b, c, l) {
    l = l || ui();
    if (l === 'ko') return BOOKS[b].ko + ' ' + T.ko.unit(b, c);
    if (BOOKS[b].id === 'PSA') return (l === 'es' ? 'Salmo ' : 'Psalm ') + c;
    return BOOKS[b][l] + ' ' + c;
  }
  // 소리로 말할 때의 장 이름
  function chSay(b, c, l) {
    var n = BOOKS[b][l], nt = BOOKS[b].t === 1;
    if (l === 'ko' || BOOKS[b].id === 'PSA') return chName(b, c, l);
    if (l === 'en') return n.replace(/^1 /, 'First ').replace(/^2 /, 'Second ').replace(/^3 /, 'Third ') + ', chapter ' + c;
    return n.replace(/^1 /, nt ? 'Primera de ' : 'Primer libro de ').replace(/^2 /, nt ? 'Segunda de ' : 'Segundo libro de ').replace(/^3 /, 'Tercera de ') + ', capítulo ' + c;
  }
  function passName(p) {
    var a = p.start, z = p.end, l = ui(), whole = a.v === 1 && z.v >= lastV(z.b, z.c);
    if (p.kind === 'book') return name(a.b);
    if (a.b === z.b && a.c === z.c && whole) return chName(a.b, a.c);
    if (l === 'ko') {
      var s = chName(a.b, a.c) + (whole ? '' : ' ' + a.v + '절');
      if (REF.cmp(a, z) === 0) return s;
      return s + ' ~ ' + (a.b !== z.b ? chName(z.b, z.c) + ' ' : a.c !== z.c ? T.ko.unit(z.b, z.c) + ' ' : '') + (whole ? '' : z.v + '절');
    }
    var q = chName(a.b, a.c) + (whole ? '' : ':' + a.v);
    if (REF.cmp(a, z) === 0) return q;
    return q + ' – ' + (a.b !== z.b ? chName(z.b, z.c) + (whole ? '' : ':') : a.c !== z.c ? z.c + (whole ? '' : ':') : '') + (whole ? '' : z.v);
  }

  /* ---------- 첫 화면 ---------- */
  function drawTexts() {
    var l = ui();
    document.documentElement.lang = l;
    document.title = t('title');
    Array.prototype.forEach.call(document.querySelectorAll('[data-t]'), function (e) { e.textContent = t(e.getAttribute('data-t')); });
    $('q').placeholder = t('ph');
    var g = $('langs'); g.textContent = '';
    LANGS.forEach(function (x) {
      var b = el('button', { type: 'button', 'aria-pressed': S.lang === x[0], lang: x[0] === 'all' ? l : x[0] }, x[0] === 'all' ? t('all') : x[1]);
      b.onclick = function () { setLang(x[0]); }; g.appendChild(b);
    });
    var e = $('egs'); e.textContent = '';
    t('egs').forEach(function (q) { var b = el('button', { type: 'button' }, q); b.onclick = function () { SAY.unlock(); $('q').value = q; search(q); }; e.appendChild(b); });
    $('credits').textContent = t('credits');
    drawTests(); drawResume(); drawOpts(); drawPlay();
  }
  function drawTests() {
    var g = $('tests'); g.textContent = '';
    [39, 27].forEach(function (n, i) {
      var b = el('button', { type: 'button', role: 'tab', 'aria-selected': S.test === i }, t('tests')[i] + ' ');
      b.appendChild(el('small', null, t('count')(n)));
      b.onclick = function () { S.test = i; keepSet(); drawTests(); }; g.appendChild(b);
    });
    var box = $('books'); box.textContent = '';
    GROUPS.forEach(function (gr, gi) {
      if (gr.t !== S.test) return;
      box.appendChild(el('h2', null, gr[ui()]));
      var d = el('div', { 'class': 'bk' });
      BOOKS.forEach(function (bk) {
        if (bk.g !== gi) return;
        var nm = bk[ui()], long = ui() === 'ko' ? nm.length > 5 : nm.length > 10;
        var b = el('button', { type: 'button', 'class': long ? 'long' : '', style: '--c:' + gr.c, 'data-b': bk.i }, nm);
        b.appendChild(el('small', null, T[ui()].unit(bk.i, bk.n) + (ui() === 'ko' ? '' : ui() === 'en' ? ' ch.' : ' cap.')));
        b.onclick = function () { openBook(bk.i); };
        d.appendChild(b);
      });
      box.appendChild(d);
    });
  }
  function drawResume() {
    var r = get('bible-last-v1'), b = $('resume');
    b.hidden = !(r && r.at && BOOKS[r.at.b]);
    if (b.hidden) return;
    b.textContent = t('resume');
    b.appendChild(el('small', null, chName(r.at.b, r.at.c) + (ui() === 'ko' ? ' ' + r.at.v + '절' : ':' + r.at.v)));
    b.onclick = function () { SAY.unlock(); open(r.pass, { b: r.at.b, c: r.at.c, v: r.at.v, k: 0 }, true); };
  }
  function setLang(l) {
    if (S.lang === l) return;
    var was = P.on, at = P.at; halt();
    S.lang = l; keepSet(); drawTexts(); hideResults(); message('');
    load(langs()[0]).catch(function () {});
    if (!$('reader').hidden && at) open(P.pass, { b: at.b, c: at.c, v: at.v, k: 0 }, was);
  }
  function message(m) { $('msg').hidden = !m; $('msg').textContent = m || ''; }

  /* ---------- 찾기 ---------- */
  function search(q) {
    q = String(q || '').trim(); hideResults(); message('');
    if (!q) return message(t('empty'));
    var r = REF.parse(q, ui());
    if (r && r.error) return message(t('errCh')(name(r.b), r.max, r.b));
    if (r) return open(r, null, true);
    textSearch(q);
  }
  function hideResults() { $('results').hidden = true; $('shelf').hidden = false; }

  var INDEX = {};
  function squash(s, l) { return l === 'ko' ? s.replace(/[^가-힣]/g, '') : ' ' + s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[^a-z0-9]+/g, ' ').trim() + ' '; }
  function index(l) {
    if (INDEX[l]) return INDEX[l];
    var a = [];
    DATA[l].forEach(function (bk, b) { bk.forEach(function (ch, c) { ch.forEach(function (x, v) { if (x && !NOTE.test(x)) a.push([squash(x, l), b, c + 1, v + 1]); }); }); });
    return (INDEX[l] = a);
  }
  function findWords(q, l) {
    var a = index(l), whole = squash(q, l), words = q.split(/\s+/).map(function (w) { return squash(w, l); }).filter(function (w) { return w.trim().length > (l === 'ko' ? 1 : 2); });
    if (!whole.trim()) return { hits: [], near: false };
    var hits = a.filter(function (r) { return r[0].indexOf(whole) >= 0; });
    if (!hits.length && words.length > 1) hits = a.filter(function (r) { return words.every(function (w) { return r[0].indexOf(l === 'ko' ? w : w.trim()) >= 0; }); });
    if (hits.length) return { hits: hits, near: false };
    // 다른 번역본(개역개정 등)으로 외운 말씀도 찾게: 낱말 앞부분이 겹치는 절을, 드문 낱말이 겹칠수록 앞에
    var stem = words.map(function (w) { w = w.trim(); return l === 'ko' ? w.slice(0, w.length > 3 ? 3 : 2) : w.length > 5 ? w.slice(0, w.length - 2) : w; });
    stem = stem.filter(function (w, i) { return stem.indexOf(w) === i; });
    if (stem.length < 2) return { hits: [], near: true };
    var df = stem.map(function () { return 0; }), cand = [];
    a.forEach(function (r) { var m = 0, n = 0; stem.forEach(function (w, i) { if (r[0].indexOf(w) >= 0) { m |= 1 << (i % 30); df[i]++; n++; } }); if (n > 1 && n >= stem.length / 2) cand.push([m, r]); });
    cand.forEach(function (x) { var s = 0; stem.forEach(function (w, i) { if (x[0] & (1 << (i % 30))) s += Math.log(a.length / (df[i] + 1)); }); x[0] = s; });
    cand.sort(function (x, y) { return y[0] - x[0]; });
    return { hits: cand.slice(0, 12).map(function (x) { return x[1]; }), near: true };
  }
  function textSearch(q) {
    var order = /[가-힣]/.test(q) ? ['ko'] : ui() === 'es' ? ['es', 'en'] : ['en', 'es'], l = order[0];
    message(t('loading'));
    load(l).then(function () {
      var f = findWords(q, l);
      if (!order[1] || (f.hits.length && !f.near)) return f;
      return load(order[1]).then(function () { var g = findWords(q, order[1]); if (g.hits.length && (!g.near || !f.hits.length)) { l = order[1]; return g; } return f; }, function () { return f; });
    }).then(function (f) {
      message('');
      if (!f.hits.length) return message(t('none'));
      var box = $('results'); box.textContent = '';
      box.appendChild(el('h2', null, f.near ? t('near') : t('found')(f.hits.length)));
      var words = q.split(/\s+/).filter(function (w) { return w.length > 1; });
      f.hits.slice(0, 60).forEach(function (r) {
        var b = el('button', { type: 'button' }), x = DATA[l][r[1]][r[2] - 1][r[3] - 1];
        b.appendChild(el('b', null, REF.label({ b: r[1], c: r[2], v: r[3] }, ui())));
        marked(b, x, words);
        b.onclick = function () { SAY.unlock(); open({ b: r[1], start: { b: r[1], c: r[2], v: 1 }, end: { b: r[1], c: BOOKS[r[1]].n, v: LAST }, kind: 'book' }, { b: r[1], c: r[2], v: r[3], k: 0 }, true); };
        box.appendChild(b);
      });
      var c = el('button', { type: 'button', 'class': 'line' }, t('clear')); c.style.textAlign = 'center'; c.onclick = hideResults; box.appendChild(c);
      box.hidden = false; $('shelf').hidden = true;
      box.scrollIntoView({ block: 'nearest' });
    }).catch(function () { message(t('loadErr')); });
  }
  function marked(box, text, words) {
    var re = words.map(function (w) { return w.replace(/[^가-힣A-Za-zÀ-ÿ0-9]/g, ''); }).filter(Boolean);
    if (!re.length) return box.appendChild(document.createTextNode(text));
    text.split(new RegExp('(' + re.join('|') + ')', 'gi')).forEach(function (p, i) { if (p) box.appendChild(i % 2 ? el('mark', null, p) : document.createTextNode(p)); });
  }

  /* ---------- 읽는 화면 ---------- */
  var P = { tok: 0, on: false, pass: null, at: null, secs: [], bad: 0 };

  function openBook(b) {
    SAY.unlock();
    open({ b: b, start: { b: b, c: 1, v: 1 }, end: { b: b, c: BOOKS[b].n, v: LAST }, kind: 'book' }, null, true);
  }
  function open(pass, at, auto) {
    halt();
    P.pass = pass; P.at = at || { b: pass.start.b, c: pass.start.c, v: pass.start.v, k: 0 }; P.secs = [];
    if ($('reader').hidden) { homeY = window.scrollY; try { history.pushState({ v: 'reader' }, ''); } catch (e) {} }
    $('home').hidden = true; $('reader').hidden = false;
    $('range').hidden = true; $('text').textContent = ''; window.scrollTo(0, 0);
    drawWhere(); drawPlay();
    var ready = langs().every(function (l) { return DATA[l]; }), tok = P.tok;
    // 누르자마자 책 이름부터 말해서 '눌렸다'는 걸 알게 함
    if (auto && !ready) { P.on = true; drawPlay(); SAY.one(chSay(P.at.b, P.at.c, langs()[0]), langs()[0], voiceOpt(langs()[0]), function () {}); }
    if (!ready) { $('text').appendChild(el('p', { 'class': 'load' }, t('loading') + ' ' + t('loading2'))); }
    return loadAll().then(function () {
      if (tok !== P.tok || $('reader').hidden) return;
      var note = fit(P.pass, P.at);
      $('text').textContent = '';
      var pn = passName(P.pass);
      if (P.pass.kind !== 'book' && (note || pn !== chName(P.pass.start.b, P.pass.start.c))) { $('range').hidden = false; $('range').textContent = pn + (note ? ' · ' + note : ''); }
      grow(P.at); mark(P.at, true);
      if (auto) play(P.at, ready); else drawPlay();
    }).catch(function (e) {
      if (tok !== P.tok) return;
      halt(); $('text').textContent = '';
      var p = el('div', { 'class': 'endcard' }, t('loadErr')), b = el('button', { type: 'button' }, t('retry'));
      b.onclick = function () { SAY.unlock(); open(pass, at, auto); }; p.appendChild(b); $('text').appendChild(p);
      if (window.console) console.error(e);
    });
  }
  var homeY = 0;
  // 없는 절을 말했을 때 마지막 절로 맞춤
  function fit(p, at) {
    var note = '', m = lastV(p.start.b, p.start.c), z = lastV(p.end.b, p.end.c);
    if (p.start.v > m) { note = t('errV')(chName(p.start.b, p.start.c), m); p.start.v = m; }
    if (p.end.v > z) { if (p.end.v !== LAST && !note) note = t('errV')(chName(p.end.b, p.end.c), z); p.end.v = z; }
    if (REF.cmp(p.end, p.start) < 0) p.end = { b: p.start.b, c: p.start.c, v: p.start.v };
    // 한 절만 찾았는데 그 절이 앞 절에 묶여 있으면 묶인 절을 읽음 (예: 예레미야 32장 4절은 3절에 들어 있음)
    if (p.kind === 'verse' && !anyVerse(p.start.b, p.start.c, p.start.v)) {
      var bound = /절/.test(raw(langs()[0], p.start.b, p.start.c, p.start.v)), v0 = p.start.v;
      while (bound && v0 > 1 && !anyVerse(p.start.b, p.start.c, v0)) v0--;
      if (bound && v0 !== p.start.v) { p.start.v = p.end.v = v0; at.v = v0; note = t('bound'); } else note = t('noVerse');
    }
    at.v = Math.min(at.v, lastV(at.b, at.c)) || 1;
    return note;
  }
  function nextCh(b, c) {
    if (c < BOOKS[b].n) return { b: b, c: c + 1 };
    return b < P.pass.end.b ? { b: b + 1, c: 1 } : null;
  }
  function bounds(b, c) {
    var p = P.pass;
    return { v1: b === p.start.b && c === p.start.c ? p.start.v : 1, v2: b === p.end.b && c === p.end.c ? p.end.v : lastV(b, c) };
  }
  function past(b, c) { var e = P.pass.end; return b > e.b || (b === e.b && c > e.c); }
  // at이 들어 있는 장부터 화면에 채움
  function grow(at) {
    if (!P.secs.length) section(at.b, at.c);
    // 찾은 범위가 10장 안쪽이면 한꺼번에 다 보여 주고, 책 전체는 읽는 만큼씩 이어 붙임
    var guard = 0, p = P.pass, short = p.kind !== 'book' && p.start.b === p.end.b && p.end.c - p.start.c < 10;
    while (guard++ < (short ? 10 : 4)) {
      var s = P.secs[P.secs.length - 1], n = nextCh(s.b, s.c);
      if (!n || past(n.b, n.c) || (!short && $('text').offsetHeight > window.innerHeight * 2.5)) break;
      section(n.b, n.c);
    }
  }
  function has(b, c) { return P.secs.some(function (s) { return s.b === b && s.c === c; }); }
  function section(b, c) {
    if (has(b, c)) return;
    var L = langs(), bo = bounds(b, c), f = document.createDocumentFragment();
    f.appendChild(el('h2', null, chName(b, c)));
    for (var v = bo.v1; v <= bo.v2; v++) {
      if (!anyVerse(b, c, v)) {
        var nt = raw(L[0], b, c, v);
        if (nt) { var q = el('p', { 'class': 'v note' }); q.appendChild(el('i', null, v)); q.appendChild(document.createTextNode(nt)); f.appendChild(q); }
        continue;
      }
      var p = el('p', { 'class': 'v', id: 'v' + b + '-' + c + '-' + v, 'data-v': b + '.' + c + '.' + v });
      if (L.length === 1) { p.appendChild(el('i', null, v)); p.appendChild(document.createTextNode(verse(L[0], b, c, v))); }
      else L.forEach(function (l, k) {
        var x = verse(l, b, c, v); if (!x) return;
        var s = el('span', { lang: l, 'data-k': k });
        if (k === 0) s.appendChild(el('i', null, v)); else s.appendChild(el('em', null, l === 'en' ? 'English' : 'Español'));
        s.appendChild(document.createTextNode(x)); p.appendChild(s);
      });
      f.appendChild(p);
    }
    $('text').appendChild(f);
    P.secs.push({ b: b, c: c });
  }
  if ('IntersectionObserver' in window) {
    var io = new IntersectionObserver(function (es) {
      if (!es[0].isIntersecting || $('reader').hidden || !P.secs.length) return;
      var s = P.secs[P.secs.length - 1], n = nextCh(s.b, s.c);
      if (n && !past(n.b, n.c)) { section(n.b, n.c); io.unobserve($('more')); io.observe($('more')); }
    }, { rootMargin: '900px' });
    io.observe($('more'));
  }

  function drawWhere() { $('where').textContent = P.at ? chName(P.at.b, P.at.c) + ' ▾' : ''; }
  var touched = 0;
  ['touchmove', 'wheel'].forEach(function (e) { window.addEventListener(e, function () { touched = Date.now(); }, { passive: true }); });
  function mark(at, jump) {
    var old = document.querySelector('.v.on'); if (old) old.classList.remove('on');
    var e = $('v' + at.b + '-' + at.c + '-' + at.v); if (!e) return;
    e.classList.add('on');
    Array.prototype.forEach.call(e.querySelectorAll('span[data-k]'), function (s) { s.classList.toggle('off', P.on && +s.getAttribute('data-k') !== at.k); });
    drawWhere();
    if (!jump && Date.now() - touched < 5000) return;       // 손으로 넘겨 보는 중이면 따라가지 않음
    var part = at.k ? e.querySelector('span[data-k="' + at.k + '"]') || e : e;      // 함께 듣기에서는 지금 읽는 언어가 보이게
    var r = part.getBoundingClientRect(), top = 84, bot = window.innerHeight - $('reader').querySelector('.player').offsetHeight - 16;
    if (r.top < top || (r.bottom > bot && r.top > top + 40)) {
      var first = REF.cmp(at, P.pass.start) === 0 && !at.k;
      window.scrollTo({ top: first ? 0 : Math.max(0, window.scrollY + r.top - top - Math.min(60, (bot - top) * 0.15)), behavior: jump ? 'auto' : 'smooth' });
    }
  }

  /* ---------- 읽기 ---------- */
  function voiceOpt(l) { return { rate: RATE[S.spd], voice: S.voice[l] }; }
  function play(at, skipName) {
    SAY.stop(); P.tok++; P.on = true; P.bad = 0; P.at = at || P.at;
    if (!has(P.at.b, P.at.c)) { P.secs = []; $('text').textContent = ''; grow(P.at); }
    killEnd(); awake(true); drawPlay();
    P.name = skipName === false || P.at.v !== bounds(P.at.b, P.at.c).v1 ? null : chSay(P.at.b, P.at.c, langs()[0]);
    var tok = P.tok; setTimeout(function () { run(tok); }, 60);    // 멈춘 직후 바로 말하면 삼키는 휴대폰이 있어 잠깐 쉼
  }
  function run(tok) {
    if (tok !== P.tok || !P.on) return;
    var a = P.at, L = langs(), l = L[a.k] || L[0], x = verse(l, a.b, a.c, a.v), Q = [];
    if (!has(a.b, a.c)) section(a.b, a.c);
    mark(a); put('bible-last-v1', { pass: P.pass, at: { b: a.b, c: a.c, v: a.v } });
    if (P.name) { Q.push([P.name, L[0], 500]); P.name = null; }
    if (S.num && a.k === 0 && x) Q.push([l === 'ko' ? a.v + '절' : l === 'en' ? 'verse ' + a.v : 'versículo ' + a.v, l, 200]);
    SAY.chunks(x, l).forEach(function (c) { Q.push([c, l, INNER[S.spd]]); });
    (function next(i) {
      if (tok !== P.tok) return;
      if (i >= Q.length) return setTimeout(function () { step(tok); }, x ? GAP[S.spd] : 0);
      var t0 = Date.now();
      SAY.one(Q[i][0], Q[i][1], voiceOpt(Q[i][1]), function (why) {
        if (tok !== P.tok) return;
        if (/not-allowed|silent/.test(why)) { halt(); notice(t('tap')); return; }
        var fail = /^error/.test(why) || why === 'none' || (Q[i][0].length > 12 && Date.now() - t0 < 50);
        P.bad = fail ? P.bad + 1 : 0;
        if (P.bad >= 3) { halt(); notice(SAY.ok ? T[l].noVoice : t('noTTS')); return; }
        setTimeout(function () { next(i + 1); }, Q[i][2]);
      });
    })(0);
  }
  function step(tok) {
    if (tok !== P.tok || !P.on) return;
    var n = after(P.at);
    if (!n) return finish();
    if (n.c !== P.at.c || n.b !== P.at.b) P.name = chSay(n.b, n.c, langs()[0]);
    P.at = n; run(tok);
  }
  function after(a) {     // 다음에 읽을 곳
    var L = langs(), k = a.k + 1, b = a.b, c = a.c, v = a.v, g = 0;
    while (g++ < 3000) {
      for (; k < L.length; k++) if (verse(L[k], b, c, v)) return { b: b, c: c, v: v, k: k };
      k = 0; v++;
      if (v > bounds(b, c).v2) { var n = nextCh(b, c); if (!n || past(n.b, n.c)) return null; b = n.b; c = n.c; v = bounds(b, c).v1; }
    }
    return null;
  }
  function before(a) {
    var L = langs(), b = a.b, c = a.c, v = a.v - 1, g = 0;
    while (g++ < 3000) {
      if (v < bounds(b, c).v1) {
        if (b === P.pass.start.b && c === P.pass.start.c) return null;
        if (c > 1) c--; else if (b > P.pass.start.b) { b--; c = BOOKS[b].n; } else return null;
        v = bounds(b, c).v2;
      }
      for (var k = 0; k < L.length; k++) if (verse(L[k], b, c, v)) return { b: b, c: c, v: v, k: k };
      v--;
    }
    return null;
  }
  function halt() { P.tok++; P.on = false; SAY.stop(); awake(false); drawPlay(); }
  function finish() {
    halt(); killEnd();
    var p = P.pass, e = p.end, d = el('div', { 'class': 'endcard', id: 'endcard' }, t('done')(passName(p)));
    var again = el('button', { type: 'button' }, t('replay'));
    again.onclick = function () { play({ b: p.start.b, c: p.start.c, v: p.start.v, k: 0 }); window.scrollTo(0, 0); };
    var last = e.c === BOOKS[e.b].n && e.v >= lastV(e.b, e.c), nx = null;
    if (!last) {
      nx = el('button', { type: 'button' }, t('goon'));
      nx.onclick = function () {
        var s = e.v < lastV(e.b, e.c) ? { b: e.b, c: e.c, v: e.v + 1 } : { b: e.b, c: e.c + 1, v: 1 };
        open({ b: e.b, start: s, end: { b: e.b, c: BOOKS[e.b].n, v: LAST }, kind: 'book' }, { b: s.b, c: s.c, v: s.v, k: 0 }, true);
      };
    } else if (e.b < 65) { nx = el('button', { type: 'button' }, t('nextBook') + name(e.b + 1)); nx.onclick = function () { openBook(e.b + 1); }; }
    if (nx) d.appendChild(nx);
    d.appendChild(again); $('text').appendChild(d);
    d.scrollIntoView({ block: 'center', behavior: 'smooth' });
  }
  function killEnd() { var e = $('endcard'); if (e) e.parentNode.removeChild(e); }

  var ICON = {
    play: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 3.5v17l14-8.500z" fill="currentColor"/></svg>',
    pause: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5.500 4h4.600v16H5.500zM13.900 4h4.600v16h-4.600z" fill="currentColor"/></svg>'
  };
  function drawPlay() { var b = $('play'); b.innerHTML = P.on ? ICON.pause : ICON.play; b.appendChild(el('span', null, P.on ? t('pause') : t('play'))); }
  function drawOpts() {
    document.documentElement.style.setProperty('--fs', SIZE[S.siz] + 'px');
    $('spd').textContent = t('spd') + t('speeds')[S.spd];
    $('siz').textContent = t('siz') + t('sizes')[S.siz];
  }

  /* 읽는 동안 화면이 꺼지지 않게 (꺼지면 소리도 멈추는 휴대폰이 있음) */
  var lock = null;
  function awake(on) {
    try {
      if (on && navigator.wakeLock && !lock) navigator.wakeLock.request('screen').then(function (w) { if (!P.on) return w.release(); lock = w; w.addEventListener('release', function () { lock = null; }); }).catch(function () {});
      else if (!on && lock) { lock.release(); lock = null; }
    } catch (e) {}
  }
  document.addEventListener('visibilitychange', function () {
    if (document.visibilityState !== 'visible' || !P.on) return;
    awake(true);
    setTimeout(function () { if (P.on && SAY.engine && !SAY.engine.speaking) play(P.at, false); }, 700);
  });

  $('play').onclick = function () { SAY.unlock(); if (P.on) halt(); else if ($('endcard') && !$('endcard').hasAttribute('data-note')) play({ b: P.pass.start.b, c: P.pass.start.c, v: P.pass.start.v, k: 0 }); else play(P.at, P.at.v === 1 ? undefined : false); };
  function hop(n) { if (!n) return; if (!has(n.b, n.c)) { P.secs = []; $('text').textContent = ''; P.at = n; grow(n); } if (P.on) play(n, false); else { P.at = n; mark(n, true); } }
  $('prev').onclick = function () { if (P.at) hop(before(P.at)); };
  $('next').onclick = function () { if (P.at) { var a = { b: P.at.b, c: P.at.c, v: P.at.v, k: 99 }; hop(after(a)); } };
  $('text').onclick = function (e) {
    var p = e.target.closest ? e.target.closest('.v[data-v]') : null; if (!p) return;
    SAY.unlock(); var x = p.getAttribute('data-v').split('.').map(Number), s = e.target.closest('span[data-k]');
    play({ b: x[0], c: x[1], v: x[2], k: s ? +s.getAttribute('data-k') : 0 }, false);
  };
  $('spd').onclick = function () { setSpd((S.spd + 1) % 4); };
  $('siz').onclick = function () { setSiz((S.siz + 1) % 4); };
  function setSpd(i) { S.spd = i; keepSet(); drawOpts(); if (P.on) play(P.at, false); }
  function setSiz(i) { S.siz = i; keepSet(); drawOpts(); if (P.at && !$('reader').hidden) mark(P.at, true); }

  /* ---------- 뒤로 가기 (휴대폰의 뒤로 단추 포함) ---------- */
  function goHome() {
    halt(); closeSheets(); $('reader').hidden = true; $('home').hidden = false; drawResume(); window.scrollTo(0, homeY);
  }
  $('back').onclick = function () { if (history.state && history.state.v === 'reader') history.back(); else goHome(); };
  window.addEventListener('popstate', function () {
    if (!$('listen').hidden) endListen();
    if (closeSheets()) { if (!$('reader').hidden) try { history.pushState({ v: 'reader' }, ''); } catch (e) {} return; }
    if (!$('reader').hidden) goHome();
  });

  /* ---------- 장 고르기 ---------- */
  $('where').onclick = function () {
    if (!P.at) return;
    var b = P.at.b, g = $('chgrid'); $('chtitle').textContent = t('choose')(name(b)); g.textContent = '';
    for (var c = 1; c <= BOOKS[b].n; c++) (function (c) {
      var x = el('button', { type: 'button', 'class': c === P.at.c ? 'now' : '', 'aria-label': chName(b, c) }, c);
      x.onclick = function () { SAY.unlock(); closeSheets(); open({ b: b, start: { b: b, c: 1, v: 1 }, end: { b: b, c: BOOKS[b].n, v: LAST }, kind: 'book' }, { b: b, c: c, v: 1, k: 0 }, true); };
      g.appendChild(x);
    })(c);
    show('chaps');
  };
  function show(id) { $(id).hidden = false; var x = $(id).querySelector('.x'); if (x) x.focus(); }
  function closeSheets() { var n = 0; ['chaps', 'sets'].forEach(function (i) { if (!$(i).hidden) { $(i).hidden = true; n++; } }); return n; }
  ['chaps', 'sets'].forEach(function (i) { $(i).onclick = function (e) { if (e.target === $(i) || e.target.hasAttribute('data-close')) $(i).hidden = true; }; });
  window.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') { if (!$('listen').hidden) endListen(); else closeSheets(); }
    if (e.key === ' ' && !$('reader').hidden && e.target === document.body) { e.preventDefault(); $('play').click(); }
  });

  /* ---------- 설정 ---------- */
  function choices(id, names, now, fn) {
    var g = $(id); g.textContent = '';
    names.forEach(function (n, i) { var b = el('button', { type: 'button', 'aria-pressed': i === now }, n); b.onclick = function () { fn(i); drawSets(); }; g.appendChild(b); });
  }
  function drawSets() {
    choices('pspd', t('speeds'), S.spd, setSpd); choices('psiz', t('sizes'), S.siz, setSiz);
    choices('pnum', t('nums'), S.num, function (i) { S.num = i; keepSet(); });
    var g = $('pvoice'); g.textContent = '';
    langs().forEach(function (l) {
      var d = el('div', { 'class': 'vo' }), id = 'vo-' + l, a = SAY.list(l), s = el('select', { id: id }), r = el('div'), b = el('button', { type: 'button' }, T[ui()].tryv);
      d.appendChild(el('label', { 'for': id }, LANGS.filter(function (x) { return x[0] === l; })[0][1]));
      s.appendChild(el('option', { value: '' }, a.length ? t('auto') : t('noVoiceOpt')));
      a.forEach(function (v) { var o = el('option', { value: v.voiceURI }, v.name); if (S.voice[l] === v.voiceURI) o.selected = true; s.appendChild(o); });
      s.onchange = function () { S.voice[l] = s.value; keepSet(); hear(l); };
      b.onclick = function () { hear(l); };
      r.appendChild(s); r.appendChild(b); d.appendChild(r); g.appendChild(d);
    });
  }
  function hear(l) { if (P.on) halt(); SAY.stop(); setTimeout(function () { SAY.one(T[l].sample, l, voiceOpt(l), function () {}); }, 60); }
  $('openSet1').onclick = function () { SAY.unlock(); drawSets(); show('sets'); };
  if (SAY.engine && SAY.engine.addEventListener) SAY.engine.addEventListener('voiceschanged', function () { if (!$('sets').hidden) drawSets(); });

  /* ---------- 말로 찾기 ---------- */
  var SR = window.SpeechRecognition || window.webkitSpeechRecognition, rec = null, LS = { open: false };
  $('mic').onclick = listen; $('lagain').onclick = listen;
  $('lstop').onclick = function () { var typing = LS.typing; endListen(); if (typing) $('q').focus(); };
  function listen() {
    SAY.unlock(); halt();
    if (rec) try { rec.onend = null; rec.abort(); } catch (e) {}
    LS = { open: true, base: '', round: 0 };
    $('listen').hidden = false; face(t('listening'), t('leg'), ''); $('lagain').hidden = true; $('lstop').textContent = t('stop');
    if (!SR) return micOff();
    startRec();
  }
  function face(h, e, heard) { $('ltitle').textContent = h; $('leg').textContent = e; $('heard').textContent = heard; }
  function micOff() {
    $('listen').classList.remove('live'); face(t('micOff'), t('micHelp'), ''); LS.typing = true; $('lagain').hidden = true; $('lstop').textContent = t('type');
  }
  function startRec() {
    var r;
    try { r = new SR(); } catch (e) { return micOff(); }
    rec = r; LS.fin = ''; LS.now = ''; LS.alts = []; LS.err = '';
    r.lang = SAY.TAG[ui()]; r.interimResults = true; r.continuous = false; r.maxAlternatives = 5;
    var wd = setTimeout(function () { if (LS.open && rec === r) { r.onend = null; try { r.abort(); } catch (e) {} micOff(); } }, 20000);   // 아무 반응이 없는 휴대폰
    r.onstart = function () { clearTimeout(wd); if (LS.open) $('listen').classList.add('live'); };
    r.onresult = function (e) {
      var fin = '', now = '', alts = [];
      for (var i = 0; i < e.results.length; i++) {
        var x = e.results[i];
        if (x.isFinal) { fin += x[0].transcript; if (e.results.length === 1) for (var j = 1; j < x.length; j++) alts.push(x[j].transcript); } else now += x[0].transcript;
      }
      LS.fin = fin; LS.now = now; LS.alts = alts; clearTimeout(LS.quiet);
      $('heard').textContent = (LS.base + ' ' + fin + now).trim();
    };
    r.onerror = function (e) { LS.err = e.error || 'unknown'; };
    r.onend = function () { clearTimeout(wd); clearTimeout(LS.quiet); $('listen').classList.remove('live'); if (LS.open && rec === r) decide(); };
    // 두 번째로 들을 때는 말씀이 없으면 바로 읽기 시작
    if (LS.round) LS.quiet = setTimeout(function () { try { r.abort(); } catch (e) {} }, 3200);
    try { r.start(); } catch (e) { LS.err = 'start'; decide(); }
  }
  function decide() {
    var said = (LS.fin + ' ' + LS.now).trim();
    if (!said) {
      if (LS.base) return doneListen(LS.base);
      if (/not-allowed|service-not-allowed|audio-capture|start/.test(LS.err)) return micOff();
      face(t('nohear'), t('nohear2'), ''); $('lagain').hidden = false; return;
    }
    // 휴대폰이 들은 여러 후보 중 장·절로 알아들을 수 있는 것을 먼저 고름
    var c = [said].concat(LS.alts).map(function (x) { return (LS.base + ' ' + x).trim(); }), best = null;
    for (var i = 0; i < c.length; i++) { var r = REF.parse(c[i], ui()); if (r && !r.error) { best = { q: c[i], r: r }; break; } }
    var more = best && (best.r.kind === 'book' || /(부터|에서|\bto|\bhasta|\bfrom|\bdesde|\bal?)\s*$/i.test(best.q));
    if (more && LS.round < 1) {      // "마태복음"까지만 말하고 숨 고르는 어르신을 위해 한 번 더 들음
      LS.round++; LS.base = best.q; face(t('wait'), t('leg'), best.q); setTimeout(function () { if (LS.open) startRec(); }, 120); return;
    }
    doneListen(best ? best.q : c[0]);
  }
  function doneListen(q) { endListen(); $('q').value = q; setTimeout(function () { search(q); }, 250); }
  function endListen() {
    LS.open = false; LS.typing = false; clearTimeout(LS.quiet); $('listen').hidden = true; $('listen').classList.remove('live');
    if (rec) try { rec.onend = null; rec.abort(); } catch (e) {}
    rec = null;
  }

  /* ---------- 알림 상자 ---------- */
  function notice(m, link) {
    var n = $('notice'); n.hidden = !m; n.textContent = m || '';
    if (m && link) n.appendChild(el('a', { href: link }, t('openOut')));
    if (m && !$('reader').hidden) { var d = el('div', { 'class': 'endcard', id: 'endcard', 'data-note': '1' }, m); killEnd(); $('text').insertBefore(d, $('text').firstChild); d.scrollIntoView({ block: 'center' }); }
  }
  function checkPlace() {
    var ua = navigator.userAgent || '';
    if (/KAKAOTALK/i.test(ua)) return notice(t('kakao'), 'kakaotalk://web/openExternal?url=' + encodeURIComponent(location.href));
    if (!SAY.ok) notice(t('noTTS'));
  }

  /* ---------- 앱으로 설치 ---------- */
  var ask = null, standalone = (window.matchMedia && window.matchMedia('(display-mode: standalone)').matches) || navigator.standalone;
  window.addEventListener('beforeinstallprompt', function (e) { e.preventDefault(); ask = e; $('install').hidden = false; });
  window.addEventListener('appinstalled', function () { $('install').hidden = true; });
  if (!standalone && /iPhone|iPad|iPod/.test(navigator.userAgent)) $('install').hidden = false;
  $('install').onclick = function () { if (ask) { ask.prompt(); ask = null; $('install').hidden = true; } else { message(t('ios')); $('msg').scrollIntoView({ block: 'center' }); } };

  $('find').onsubmit = function (e) { e.preventDefault(); SAY.unlock(); $('q').blur(); search($('q').value); };
  $('q').oninput = function () { message(''); if (!$('q').value) hideResults(); };

  // 화면을 처음 만지는 순간 소리를 켜 둠 (아이폰)
  document.addEventListener('touchend', function () { SAY.unlock(); }, { once: true, passive: true });

  drawTexts(); checkPlace();
  loadAll().catch(function () {});       // 누르기 전에 미리 받아 둠
  try { if (!history.state) history.replaceState({ v: 'home' }, ''); } catch (e) {}
  if ('serviceWorker' in navigator && window.isSecureContext) navigator.serviceWorker.register('sw.js').catch(function () {});

  window.BIBLE_APP = { state: P, set: S, search: search, open: open, data: DATA };   // 점검용
})();
