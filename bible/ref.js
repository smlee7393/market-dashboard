/* 찾는 말 알아듣기 — "마태복음 1장 1절부터 4장 2절", "마 1:1-4:2", "일장 일절부터 사장 이절",
   "John 3:16", "Mateo capítulo uno versículo uno hasta capítulo cuatro versículo dos" …
   돌려주는 값: { b, start:{b,c,v}, end:{b,c,v}, kind:'book'|'chapter'|'verse'|'range' } 또는 { error, … } 또는 null */
(function (root) {
  var BOOKS = root.BIBLE_BOOKS || (typeof require !== 'undefined' ? require('./books.js').BOOKS : []);
  var LAST = 9999;   // '그 장의 끝'을 뜻함 (본문을 읽은 뒤 실제 마지막 절로 바뀜)

  /* ---------- 한글 숫자 ---------- */
  var KD = { '영': 0, '공': 0, '일': 1, '이': 2, '삼': 3, '사': 4, '오': 5, '육': 6, '륙': 6, '칠': 7, '팔': 8, '구': 9 };
  function koNum(s) {
    if (/^\d+$/.test(s)) return parseInt(s, 10);
    var total = 0, cur = 0, seen = false;
    for (var i = 0; i < s.length; i++) {
      var ch = s.charAt(i);
      if (ch === '백') { total += (cur || 1) * 100; cur = 0; seen = true; }
      else if (ch === '십') { total += (cur || 1) * 10; cur = 0; seen = true; }
      else if (KD[ch] !== undefined) { cur = seen || cur === 0 ? KD[ch] : cur * 10 + KD[ch]; seen = seen || false; }
      else return NaN;
    }
    return total + cur;
  }

  /* ---------- 영어·스페인어 숫자 말 ---------- */
  var UNIT = {
    zero: 0, one: 1, two: 2, three: 3, four: 4, five: 5, six: 6, seven: 7, eight: 8, nine: 9, ten: 10, eleven: 11, twelve: 12,
    thirteen: 13, fourteen: 14, fifteen: 15, sixteen: 16, seventeen: 17, eighteen: 18, nineteen: 19,
    uno: 1, una: 1, un: 1, dos: 2, tres: 3, cuatro: 4, cinco: 5, seis: 6, siete: 7, ocho: 8, nueve: 9, diez: 10, once: 11, doce: 12,
    trece: 13, catorce: 14, quince: 15, dieciseis: 16, diecisiete: 17, dieciocho: 18, diecinueve: 19, veintiuno: 21, veintiun: 21,
    veintidos: 22, veintitres: 23, veinticuatro: 24, veinticinco: 25, veintiseis: 26, veintisiete: 27, veintiocho: 28, veintinueve: 29
  };
  var TENS = {
    twenty: 20, thirty: 30, forty: 40, fourty: 40, fifty: 50, sixty: 60, seventy: 70, eighty: 80, ninety: 90,
    veinte: 20, treinta: 30, cuarenta: 40, cincuenta: 50, sesenta: 60, setenta: 70, ochenta: 80, noventa: 90
  };
  function isNumWord(w) { return UNIT[w] !== undefined || TENS[w] !== undefined || w === 'hundred' || w === 'cien' || w === 'ciento'; }

  // 낱말 목록에서 i번째부터 숫자 하나를 읽음 → { n, next } 또는 null
  function wordNum(W, i) {
    var w = W[i];
    if (w === undefined) return null;
    if (/^\d+$/.test(w)) return { n: parseInt(w, 10), next: i + 1 };
    if (!isNumWord(w)) return null;
    var n = 0, j = i;
    if (W[j + 1] === 'hundred' && UNIT[w] >= 1 && UNIT[w] <= 9) { n = UNIT[w] * 100; j += 2; if (W[j] === 'and' && isNumWord(W[j + 1] || '')) j++; }
    else if (w === 'hundred' || w === 'cien' || w === 'ciento') { n = 100; j += 1; if (W[j] === 'and' && isNumWord(W[j + 1] || '')) j++; }
    var t = W[j];
    if (TENS[t] !== undefined) {
      n += TENS[t]; j++;
      if (W[j] === 'y' && UNIT[W[j + 1]] >= 1 && UNIT[W[j + 1]] <= 9) { n += UNIT[W[j + 1]]; j += 2; }
      else if (UNIT[W[j]] >= 1 && UNIT[W[j]] <= 9) { n += UNIT[W[j]]; j++; }
    } else if (UNIT[t] !== undefined && (n > 0 || j === i)) { n += UNIT[t]; j++; }
    return j > i ? { n: n, next: j } : null;
  }

  /* ---------- 숫자 토큰 → 시작·끝 ----------
     토큰: { n:숫자, u:'C'(장)|'V'(절)|null, sep:앞에 '부터·에서·-·to·hasta'가 있었는지 } */
  function resolve(T, oneChapter) {
    var s = {}, e = {}, cur = s, last = null, i, t, u, nx;
    for (i = 0; i < T.length; i++) {
      t = T[i]; u = t.u; nx = T[i + 1];
      if (!u) {
        if (t.sep) u = (nx && !nx.sep && (nx.u === 'V' || !nx.u)) ? 'C' : (last || 'C');
        else if (last === 'C') u = 'V';
        else if (!last) u = oneChapter && T.length === 1 && t.n > 1 ? 'V' : 'C';
        else u = (nx && !nx.sep && nx.u !== 'C') ? 'C' : 'V';
      }
      if (t.sep && (s.c !== undefined || s.v !== undefined)) cur = e;
      if (cur === s) {
        if (u === 'C') { if (s.c === undefined && s.v === undefined) s.c = t.n; else { cur = e; e.c = t.n; } }
        else if (s.v === undefined) s.v = t.n;
        else { cur = e; e.v = t.n; }
      } else if (u === 'C') { if (e.c === undefined) e.c = t.n; } else if (e.v === undefined) e.v = t.n;
      last = u;
    }
    return { s: s, e: e, hasEnd: e.c !== undefined || e.v !== undefined };
  }

  function build(book, T, open, book2, T2) {
    var one = book.n === 1, r = resolve(T, one), s = r.s, e = r.e, kind;
    if (book2) {
      var r2 = resolve(T2, book2.n === 1);
      var a = { b: book.i, c: s.c || 1, v: s.v || 1 };
      var z = { b: book2.i, c: r2.s.c || (r2.s.v ? 1 : book2.n), v: r2.s.v || LAST };
      return check({ b: book.i, start: a, end: z, kind: 'range' });
    }
    if (!T.length) return { b: book.i, start: { b: book.i, c: 1, v: 1 }, end: { b: book.i, c: book.n, v: LAST }, kind: 'book' };
    var st = { b: book.i, c: s.c || 1, v: s.v || 1 }, en;
    if (r.hasEnd) { en = { b: book.i, c: e.c || st.c, v: e.v || LAST }; kind = 'range'; }
    else if (open) { en = { b: book.i, c: book.n, v: LAST }; kind = 'range'; }
    else if (s.v === undefined) { en = { b: book.i, c: st.c, v: LAST }; kind = 'chapter'; }
    else { en = { b: book.i, c: st.c, v: st.v }; kind = 'verse'; }
    return check({ b: book.i, start: st, end: en, kind: kind });
  }

  function check(r) {
    var bs = BOOKS[r.start.b], be = BOOKS[r.end.b];
    if (r.start.c > bs.n || r.start.c < 1) return { error: 'chapter', b: bs.i, asked: r.start.c, max: bs.n };
    if (r.end.c > be.n) return { error: 'chapter', b: be.i, asked: r.end.c, max: be.n };
    if (cmp(r.start, r.end) > 0) { var x = r.start; r.start = r.end; r.end = x; if (r.start.v === LAST) r.start.v = 1; }
    return r;
  }
  function cmp(a, b) { return a.b - b.b || a.c - b.c || a.v - b.v; }

  /* ---------- 소리가 비슷한 이름 찾기 (매태복음 → 마태복음) ---------- */
  function jamo(s) {
    var out = [];
    for (var i = 0; i < s.length; i++) {
      var c = s.charCodeAt(i) - 0xAC00;
      if (c < 0 || c > 11171) { out.push(s.charAt(i)); continue; }
      out.push('a' + Math.floor(c / 588), 'b' + Math.floor((c % 588) / 28));
      if (c % 28) out.push('c' + (c % 28));
    }
    return out;
  }
  function dist(a, b) {
    var p = [], i, j;
    for (j = 0; j <= b.length; j++) p[j] = j;
    for (i = 1; i <= a.length; i++) {
      var prev = p[0]; p[0] = i;
      for (j = 1; j <= b.length; j++) {
        var tmp = p[j];
        p[j] = Math.min(p[j] + 1, p[j - 1] + 1, prev + (a[i - 1] === b[j - 1] ? 0 : 1));
        prev = tmp;
      }
    }
    return p[b.length];
  }
  function fuzzy(word, names, limit) {   // names: [[이름, 책번호], …]
    var w = jamo(word), best = null, second = 1;
    names.forEach(function (x) {
      var j = jamo(x[0]), d = dist(w, j) / Math.max(w.length, j.length);
      if (!best || d < best.d) { if (best && best.b !== x[1]) second = best.d; best = { d: d, b: x[1] }; }
      else if (x[1] !== best.b && d < second) second = d;
    });
    return best && best.d <= limit && best.d < second ? BOOKS[best.b] : null;
  }

  /* ---------- 한국어 ---------- */
  var KO = [];
  BOOKS.forEach(function (b) { [b.ko].concat(b.koAlt).forEach(function (a) { if (a.length > 1) KO.push([a, b.i]); }); });
  KO.push(['룻', 7], ['욥', 17]);
  KO.sort(function (a, b) { return b[0].length - a[0].length; });
  var KO_ABBR = BOOKS.map(function (b) { return [b.abbr, b.i]; }).sort(function (a, b) { return b[0].length - a[0].length; });
  // 책 이름 말고 덧붙이는 말 (지워도 뜻이 같음)
  var KO_FILL = /(읽어(줘|주세요|주십시오|줄래|줘요|라|봐)?|들려(줘|주세요|주십시오|줘요)?|틀어(줘|주세요|줘요)?|찾아(줘|주세요|줘요)?|보여(줘|주세요|줘요)?|부탁(해|해요|합니다|드립니다)?|듣고싶어(요)?|해줘(요)?|주세요|말씀|성경책|성경|개역한글|구약|신약|처음부터|처음|전체|전부|모두|다시|좀|을|를|은|는|이요|요|책)/g;
  var KN = '(?:\\d+|[일이삼사오육륙칠팔구십백]+)';

  function findKo(s) {    // s: 띄어쓰기 없는 말. 가장 앞에 나오는(같으면 가장 긴) 이름
    var best = null;
    KO.forEach(function (x) {
      var at = s.indexOf(x[0]);
      if (at < 0) return;
      if (!best || at < best.at || (at === best.at && x[0].length > best.len)) best = { at: at, len: x[0].length, b: x[1] };
    });
    // 줄임말: 맨 앞에 있고 바로 뒤가 숫자일 때만 (마1:1, 시23편)
    for (var i = 0; i < KO_ABBR.length; i++) {
      var a = KO_ABBR[i][0];
      if (s.indexOf(a) === 0 && /^\s*\d/.test(s.slice(a.length)) && (!best || best.at > 0 || best.len < a.length)) return { at: 0, len: a.length, b: KO_ABBR[i][1] };
    }
    return best;
  }
  function koTokens(r) {
    var re = new RegExp('(\\d+)\\s*[:.]\\s*(\\d+)(절)?|(' + KN + ')(장|편|절)|(\\d+)', 'g');
    var T = [], m, end = 0;
    while ((m = re.exec(r))) {
      var gap = r.slice(end, m.index), sep = /부터|에서|까지|[-~]|하고|에|와|과|그리고/.test(gap) && T.length > 0;
      if (m[1]) { T.push({ n: +m[1], u: 'C', sep: sep }, { n: +m[2], u: 'V', sep: false }); }
      else if (m[4]) T.push({ n: koNum(m[4]), u: m[5] === '절' ? 'V' : 'C', sep: sep });
      else T.push({ n: +m[6], u: null, sep: sep });
      end = re.lastIndex;
    }
    return { T: T, tail: r.slice(end) };
  }
  function parseKo(raw) {
    var s = raw.normalize('NFC').replace(/[–—−～〜]/g, '-').replace(/：/g, ':').replace(/[,，"'“”‘’!?！？]/g, ' ');
    s = s.replace(/(\d)\s+(?=\d)/g, '$1\u0001').replace(/\s+/g, '').replace(/\u0001/g, ' ').replace(/\.$/, '');
    s = s.replace(/첫번째|첫째|첫/g, '1').replace(/제(?=\d|[일이삼사오육칠팔구십백]+(장|편|절))/g, '');
    var f = findKo(s), book, rest;
    if (f) { book = BOOKS[f.b]; rest = s.slice(f.at + f.len); }
    else {
      // 이름을 잘못 듣거나 잘못 적은 경우: 숫자 앞까지를 이름으로 보고 비슷한 책을 찾음
      var m = new RegExp('^(.*?)(?=\\d|' + KN + '(장|편|절)|$)').exec(s), name = (m ? m[1] : s).replace(KO_FILL, '');
      var hasNum = m && m[1].length < s.length;
      if (name.length < 2 || name.length > 9) return null;
      book = fuzzy(name, KO, hasNum ? 0.36 : 0.26);
      if (!book) return null;
      rest = s.slice(m[1].length);
    }
    rest = rest.replace(/^(서|기|복음|복음서)(?=\d|[일이삼사오육칠팔구십백]+(장|편|절))/, '');
    // 책이 두 권 나오면: 마태복음 28장부터 마가복음 2장까지
    var f2 = /부터|에서|-/.test(rest) ? findKo(rest.replace(/^.*?(부터|에서|-)/, '')) : null;
    if (f2 && f2.b !== book.i) {
      var cut = rest.search(/부터|에서|-/), left = rest.slice(0, cut), right = rest.slice(cut).replace(/^(부터|에서|-)/, '').slice(f2.at + f2.len);
      return build(book, koTokens(left).T, false, BOOKS[f2.b], koTokens(right).T);
    }
    var last = /마지막장/.test(rest);
    if (last) rest = rest.replace(/마지막장/, book.n + '장');
    var k = koTokens(rest);
    if (!k.T.length) {
      var left2 = rest.replace(KO_FILL, '').replace(/(부터|까지|에서|끝|의|에|을|를|은|는|이|가)/g, '');
      if (left2) return null;                 // "로마 시민"처럼 책 이름이 아닌 말 → 낱말 찾기로
      return build(book, [], false);
    }
    return build(book, k.T, /부터|에서/.test(k.tail));
  }

  /* ---------- 영어·스페인어 ---------- */
  function plain(s) { return s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, ''); }
  var LA = { en: [], es: [] };
  BOOKS.forEach(function (b) {
    [b.en].concat(b.enAlt).forEach(function (a) { LA.en.push([plain(a), b.i]); });
    [b.es].concat(b.esAlt).forEach(function (a) { LA.es.push([plain(a), b.i]); });
  });
  ['en', 'es'].forEach(function (k) { LA[k].sort(function (a, b) { return b[0].length - a[0].length; }); });
  var NUMBERED = '(samuel|sam|kings?|chronicles?|corinthians?|thessalonians?|timothy|peter|john|reyes|cronicas|corintios|tesalonicenses|timoteo|pedro|juan)';
  var LA_FILL = /\b(please|read|play|open|find|show|me|the|book|gospel|letter|epistle|according|saint|st|of|from|bible|holy|psalm|por favor|lee|leer|lea|leeme|abre|busca|buscar|muestra|muestrame|el|la|los|las|libro|evangelio|carta|epistola|segun|san|santo|de|del|desde|biblia)\b/g;

  function parseLatin(raw, lang) {
    var s = ' ' + plain(raw).replace(/[–—−]/g, '-').replace(/[.,;!?¿¡"'“”‘’()]/g, function (c) { return c === '.' ? '.' : ' '; }) + ' ';
    s = s.replace(/(\d)\.(\d)/g, '$1:$2').replace(/\./g, ' ').replace(/\s+/g, ' ');
    // 첫째·둘째·셋째 → 1·2·3
    var pre = '( the| la| el)?( book| letter| epistle| carta| epistola| libro)?( of| to| de| a)?( the| los| las)?( saint| st| san)?';
    [['1', 'first|1st|1ra|1ro|1a|i|one|primera|primero|primer|uno'], ['2', 'second|2nd|2da|2do|2a|ii|two|segunda|segundo|dos'], ['3', 'third|3rd|3ra|3ro|3a|iii|three|tercera|tercero|tercer|tres']].forEach(function (p) {
      s = s.replace(new RegExp(' (' + p[1] + ')' + pre + ' ' + NUMBERED + '(?= |:|\\d)', 'g'), function () { return ' ' + p[0] + ' ' + arguments[arguments.length - 3]; });
    });
    s = s.replace(new RegExp(' ([123])' + pre + ' ' + NUMBERED + '(?= |:|\\d)', 'g'), function () { return ' ' + arguments[1] + ' ' + arguments[arguments.length - 3]; });
    s = s.replace(/ ([123])(sam|kgs|ki|chr|cor|thess?|tim|pet|jn|john|juan|ped|tes|cr|rey) ?/g, ' $1 $2 ');

    var orders = lang === 'es' ? ['es', 'en'] : ['en', 'es'], f = null;
    function find(str) {
      var best = null;
      orders.forEach(function (k, oi) {
        LA[k].forEach(function (x) {
          var a = x[0], at = str.indexOf(' ' + a), after = str.charAt(at + 1 + a.length);
          if (at < 0 || !/[ :\d]/.test(after)) return;
          if (a.length <= 3 && !/^\s*\d/.test(str.slice(at + 1 + a.length)) && str.trim() !== a) return;   // 짧은 줄임말은 뒤에 숫자가 있을 때만
          if (!best || at < best.at || (at === best.at && (a.length > best.len || (a.length === best.len && oi < best.oi)))) best = { at: at, len: a.length + 1, b: x[1], oi: oi };
        });
      });
      return best;
    }
    f = find(s);
    var book, rest;
    if (f) { book = BOOKS[f.b]; rest = s.slice(f.at + f.len); }
    else {
      var W0 = s.trim().split(' '), cut0 = 0;
      while (cut0 < W0.length && !/^\d/.test(W0[cut0]) && !isNumWord(W0[cut0]) && !/^(chapter|capitulo|cap|verse)$/.test(W0[cut0])) cut0++;
      var nm = W0.slice(0, cut0).join(' ').replace(LA_FILL, '').trim();
      if (nm.length < 4) return null;
      book = fuzzy(nm, LA[orders[0]].filter(function (x) { return x[0].length > 3; }), cut0 < W0.length ? 0.34 : 0.25);
      if (!book) return null;
      rest = ' ' + W0.slice(cut0).join(' ') + ' ';
    }
    var SEP = / (to|through|thru|until|till|a|al|hasta|-) /;
    rest = rest.replace(/\b(twenty|thirty|forty|fourty|fifty|sixty|seventy|eighty|ninety)-(?=(one|two|three|four|five|six|seven|eight|nine)\b)/g, '$1 ');
    rest = ' ' + rest.replace(/-/g, ' - ').replace(/:/g, ' : ').replace(/\s+/g, ' ').trim() + ' ';
    var sm = SEP.exec(rest), f2 = sm ? find(rest.slice(sm.index + sm[0].length - 1)) : null;
    if (f2 && f2.b !== book.i) {
      var r2 = rest.slice(sm.index + sm[0].length - 1).slice(f2.at + f2.len);
      return build(book, laTokens(rest.slice(0, sm.index + 1)).T, false, BOOKS[f2.b], laTokens(r2).T);
    }
    var k = laTokens(rest);
    if (!k.T.length) {
      if (rest.replace(LA_FILL, '').replace(/\b(from|the|beginning|start|whole|entire|all|chapter|psalm|desde|principio|todo|completo|entero)\b/g, '').replace(/[\s-]/g, '')) return null;
      return build(book, [], false);
    }
    return build(book, k.T, /\b(onwards?|to the end|until the end|en adelante|hasta el final|hasta el fin)\b/.test(rest));
  }
  function laTokens(rest) {
    var W = rest.trim().split(' ').filter(Boolean), T = [], u = null, sep = false, i = 0;
    while (i < W.length) {
      var w = W[i], n = wordNum(W, i);
      // 'a'·'y'는 숫자 사이에서만 이어 주는 말
      if (n) {
        var colon = W[n.next] === ':' && wordNum(W, n.next + 1);
        if (colon) { T.push({ n: n.n, u: 'C', sep: sep }, { n: colon.n, u: 'V', sep: false }); i = colon.next; }
        else { T.push({ n: n.n, u: u, sep: sep }); i = n.next; }
        u = null; sep = false; continue;
      }
      if (/^(chapters?|ch|caps?|capitulos?|psalms?|salmos?)$/.test(w)) u = 'C';
      else if (/^(verses?|vers|v|vv|vs|versiculos?|versos?)$/.test(w)) u = 'V';
      else if (/^(to|through|thru|until|till|a|al|hasta|-|and|y)$/.test(w) && T.length) sep = true;
      i++;
    }
    return { T: T };
  }

  function parse(raw, lang) {
    raw = String(raw || '').trim();
    if (!raw) return null;
    return /[가-힣]/.test(raw) ? parseKo(raw) : parseLatin(raw, lang || 'en');
  }

  /* ---------- 찾은 곳을 말로 적기 ---------- */
  function label(p, lang, verseEnd) {   // verseEnd(b,c): 그 장의 마지막 절
    var b = BOOKS[p.b], name = b[lang] || b.ko, one = b.n === 1;
    if (lang === 'ko') {
      var u = b.id === 'PSA' ? '편' : '장';
      return name + ' ' + p.c + u + (p.v ? ' ' + p.v + '절' : '');
    }
    if (b.id === 'PSA') name = lang === 'es' ? 'Salmo' : 'Psalm';
    return name + ' ' + (one && p.v ? p.v : p.c + (p.v ? ':' + p.v : ''));
  }

  var API = { parse: parse, label: label, cmp: cmp, LAST: LAST, koNum: koNum };
  root.BIBLE_REF = API;
  if (typeof module !== 'undefined' && module.exports) module.exports = API;
})(typeof window !== 'undefined' ? window : globalThis);
