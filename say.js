/* 읽어 주기 — 휴대폰에 들어 있는 목소리로 또박또박 천천히 읽습니다.
   화면에 보이는 본문은 그대로 두고, '읽는 소리'만 다듬습니다. */
(function (root) {
  var SY = root.speechSynthesis || null;
  var TAG = { ko: 'ko-KR', en: 'en-US', es: 'es-ES' };

  /* ---------- 발음 고치기 ----------
     틀리게 읽는 말을 찾으면 여기에 [찾을 말, 소리 나는 대로 적은 말]을 한 줄씩 더하면 됩니다. */
  var FIX = {
    ko: [
      // '길 가에'처럼 띄어 쓴 '가'(가장자리)는 [까]로 읽음: 길가[길까], 물가[물까]
      [/(물|길|강|우물|시내|바다|연못) 가(?=(에|로|으로|의|를|에서|에는|에도|까지)(?:[\s,.]|$|서))/g, '$1까'],
      [/냇 ?가(?=[에로으의를])/g, '내까'], [/바닷 ?가(?=[에로으의를])/g, '바다까']
    ],
    en: [],
    es: [
      // 옛 표기: 혼자 쓰인 á·é·ó·ú 와 fué·vió·dió 는 지금 표기로 읽음
      [/(^|\s)á(?=\s)/g, '$1a'], [/(^|\s)Á(?=\s)/g, '$1A'], [/(^|\s)é(?=\s)/g, '$1e'], [/(^|\s)É(?=\s)/g, '$1E'],
      [/(^|\s)ó(?=\s)/g, '$1o'], [/(^|\s)Ó(?=\s)/g, '$1O'], [/(^|\s)ú(?=\s)/g, '$1u'],
      [/\bfu([ée])(?=[\s,.;:]|$)/g, 'fue'], [/\bfuí(?=[\s,.;:]|$)/g, 'fui'], [/\bvió(?=[\s,.;:]|$)/g, 'vio'], [/\bdió(?=[\s,.;:]|$)/g, 'dio']
    ]
  };

  /* ---------- 숨 쉬는 곳 ----------
     개역한글에는 쉼표가 없어서 긴 절을 한숨에 읽어 버립니다. 말이 이어지는 끝('-고, -며, -니, -매 …')에서 쉬게 합니다. */
  var KO_END = /(고|며|니|매|되|라|요|면|즉|거늘|거니와|은즉|하여|으며|시며|느니라|이로다|지어다|리라|나이다|소서|까)$/;
  var KO_NOT = /(어머니|주머니|할머니|나라|열매|자매|지면|사면|수면|필요|창고|어찌하여|위하여|인하여|대하여|말미암아|향하여|그리하면|그러면)$/;
  function koBreath(t) {
    var W = t.split(' '), out = [], run = 0, left = t.length;
    for (var i = 0; i < W.length; i++) {
      var w = W[i]; run += w.length + 1; left -= w.length + 1;
      if (run >= 13 && left >= 6 && KO_END.test(w) && !KO_NOT.test(w)) { out.push(w + ','); run = 0; }
      else { out.push(w); if (/[,.?!]$/.test(w)) run = 0; }
    }
    return out.join(' ');
  }

  function clean(text, lang) {
    var t = String(text).replace(/\)(?=\s*\S)/g, ', ').replace(/[()\[\]{}<>«»「」『』“”"‘*○〇¶†‡]/g, ' ').replace(/(^|\s)['’]/g, '$1').replace(/['’](?=\s|$)/g, '')
      .replace(/[—–]/g, ', ').replace(/…/g, ', ').replace(/\s+/g, ' ').trim();
    // 'JEHOVÁ', 'EN', 'LORD'처럼 모두 큰 글자인 낱말을 한 글자씩 읽는 목소리가 있어서 보통 낱말로 바꿔 읽음
    if (lang !== 'ko') t = t.replace(/[A-ZÁÉÍÓÚÜÑ]{2,}/g, function (w) { return w.charAt(0) + w.slice(1).toLowerCase(); });
    FIX[lang].forEach(function (f) { t = t.replace(f[0], f[1]); });
    if (lang === 'ko') t = koBreath(t);
    return t.replace(/\s+([,.;:?!])/g, '$1').replace(/,\s*,/g, ',').trim();
  }

  // 너무 길면 끊기는 휴대폰이 있어서 쉼표·마침표에서 나눔
  function chunks(text, lang) {
    var t = clean(text, lang), max = lang === 'ko' ? 55 : 140;
    if (!/[가-힣A-Za-zÀ-ÿ0-9]/.test(t)) return [];
    if (t.length <= max) return [t];
    var parts = t.match(/[^,.;:?!]+[,.;:?!]*\s*/g) || [t], out = [], cur = '';
    parts.forEach(function (p) {
      while (p.length > max) {            // 쉼표가 없는 아주 긴 토막은 띄어쓰기에서 나눔
        var k = p.lastIndexOf(' ', max); if (k < max * 0.4) k = max;
        if (cur) { out.push(cur.trim()); cur = ''; }
        out.push(p.slice(0, k).trim()); p = p.slice(k);
      }
      if ((cur + p).length > max && cur) { out.push(cur.trim()); cur = p; } else cur += p;
    });
    if (cur.trim()) out.push(cur.trim());
    return out;
  }

  /* ---------- 목소리 고르기 ---------- */
  function norm(l) { return String(l || '').replace('_', '-').toLowerCase(); }
  function score(v) {
    var n = (v.name + ' ' + v.voiceURI).toLowerCase(), s = 0;
    if (/natural|premium|enhanced|neural|고급|향상/.test(n)) s += 40;
    if (/google/.test(n)) s += 20;
    if (/yuna|유나|samantha|mónica|monica|paulina|sora|sunhi/.test(n)) s += 12;
    if (/compact|espeak|eloquence|novelty|whisper|eddy|flo|grandma|grandpa|reed|rocko|sandy|shelley/.test(n)) s -= 30;
    if (v.localService) s += 5;
    if (v['default']) s += 3;
    return s;
  }
  function list(lang) {
    if (!SY) return [];
    var a = [];
    try { a = SY.getVoices() || []; } catch (e) {}
    return a.filter(function (v) { return norm(v.lang).slice(0, 2) === lang; }).sort(function (x, y) { return score(y) - score(x); });
  }
  function pick(lang, uri) {
    var a = list(lang), i;
    if (uri) for (i = 0; i < a.length; i++) if (a[i].voiceURI === uri) return a[i];
    return a[0] || null;
  }

  /* ---------- 소리 내기 ---------- */
  var keep = null;    // 읽는 도중 브라우저가 지워 버리지 않게 붙잡아 둠
  function one(text, lang, opt, done) {
    if (!SY) return done('none');
    var u = new root.SpeechSynthesisUtterance(text), v = pick(lang, opt.voice), over = false;
    u.lang = v ? v.lang.replace('_', '-') : TAG[lang];
    if (v) u.voice = v;
    u.rate = opt.rate; u.pitch = 1; u.volume = opt.volume === undefined ? 1 : opt.volume;
    // 끝났다는 신호가 안 오는 휴대폰이 있어서, 넉넉히 기다린 뒤 다음으로 넘어감
    var guard = setTimeout(function () { end('timeout'); }, 5000 + text.length * (lang === 'ko' ? 380 : 150) / opt.rate);
    // 아이폰은 '누른 순간'이 아니면 아무 신호 없이 소리를 안 내기도 함 → 4초 안에 시작하지 않으면 알려 줌
    var begun = setTimeout(function () { if (!SY.speaking) { stop(); end('error:silent'); } }, 4000);
    function end(why) { if (over) return; over = true; clearTimeout(guard); clearTimeout(begun); u.onend = u.onerror = u.onstart = null; done(why); }
    u.onstart = function () { clearTimeout(begun); };
    u.onend = function () { end('end'); };
    u.onerror = function (e) { end('error:' + ((e && e.error) || '')); };
    keep = u;
    SY.speak(u);
    if (SY.paused) try { SY.resume(); } catch (e) {}
  }
  function stop() { if (SY) try { SY.cancel(); } catch (e) {} }
  // 아이폰은 '누른 순간'에 한 번 소리를 내야 그다음부터 읽을 수 있음
  function unlock() {
    if (!SY || unlock.done) return;
    unlock.done = true;
    try { var u = new root.SpeechSynthesisUtterance(' '); u.volume = 0; SY.speak(u); } catch (e) {}
  }

  var API = { ok: !!(SY && root.SpeechSynthesisUtterance), clean: clean, chunks: chunks, list: list, pick: pick, one: one, stop: stop, unlock: unlock, TAG: TAG, engine: SY };
  root.BIBLE_SAY = API;
  if (typeof module !== 'undefined' && module.exports) module.exports = API;
})(typeof window !== 'undefined' ? window : globalThis);
