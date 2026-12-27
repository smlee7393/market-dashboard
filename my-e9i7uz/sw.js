/* 내 투자 대시보드(개인용) — 앱(PWA) 서비스워커
 *
 * - 화면(index.html)과 data.json : 인터넷 먼저 → 실패하면 마지막으로 저장한 것
 *   (그래서 앱을 열 때마다 최신 값이 우선이고, 인터넷이 끊겨도 빈 화면이 나오지 않음)
 * - 아이콘·manifest           : 저장본으로 바로 열고, 뒤에서 새로 받아 둠
 * - CNN·시세 프록시·차트 라이브러리 등 다른 사이트 요청은 건드리지 않음
 *
 * 이 파일을 고칠 때는 VERSION만 바꾸면 휴대폰의 앱이 새 버전으로 바뀝니다.
 */
var VERSION = 'v4-2026-12-28';
var CACHE = 'my-dash-' + VERSION;
var SCOPE = self.registration.scope;          // 예: https://smlee7393.github.io/market-dashboard/my-e9i7uz/
var PAGE_KEY = SCOPE;                         // 화면 저장 위치
var DATA_KEY = SCOPE + 'data.json';           // data.json 저장 위치(?t= 꼬리표 없이)
var FUND_KEY = SCOPE + 'fund.json';          // 🔍 종목 분석 자료
var CAT_KEY = new URL('../catalog.json', SCOPE).href;   // ＋ 직접 추가한 종목 시세 (한 단계 위 폴더)
var PAGE_TIMEOUT_MS = 4000;                   // 인터넷이 너무 느리면 4초 뒤 저장본부터 보여 줌
var PRECACHE = [
  './',
  './data.json',
  './manifest.webmanifest',
  './icons/icon-192.png',
  './icons/icon-512.png',
  './icons/apple-touch-icon.png',
  './icons/favicon-32.png'
];

self.addEventListener('install', function (event) {
  event.waitUntil(
    caches.open(CACHE).then(function (cache) {
      return Promise.all(PRECACHE.map(function (path) {
        var url = new URL(path, SCOPE).href;
        return fetch(new Request(url, { cache: 'reload' })).then(function (res) {
          if (res && res.ok) return cache.put(url, res);
        }).catch(function () {});
      }));
    }).then(function () { return self.skipWaiting(); })
  );
});

self.addEventListener('activate', function (event) {
  event.waitUntil(
    caches.keys().then(function (keys) {
      return Promise.all(keys.filter(function (k) {
        return k.indexOf('my-dash-') === 0 && k !== CACHE;
      }).map(function (k) { return caches.delete(k); }));
    }).then(function () { return self.clients.claim(); })
  );
});

function saveCopy(key, res) {
  if (!res || !res.ok) return Promise.resolve();
  var copy = res.clone();
  return caches.open(CACHE).then(function (c) { return c.put(key, copy); }).catch(function () {});
}

function offlinePage() {
  return new Response(
    '<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">' +
    '<title>시장 대시보드</title><body style="margin:0;padding:32px 20px;font-family:-apple-system,sans-serif;' +
    'background:#0a0f1c;color:#e8eefb;line-height:1.6"><h2 style="margin:0 0 8px">인터넷 연결이 없어요</h2>' +
    '<p>연결된 뒤 다시 열면 최신 시장 데이터가 보입니다.</p>' +
    '<button onclick="location.reload()" style="margin-top:12px;padding:10px 16px;border-radius:10px;' +
    'border:1px solid #27374f;background:#111a2c;color:#e8eefb;font-size:15px">⟳ 다시 시도</button></body>',
    { status: 200, headers: { 'Content-Type': 'text/html; charset=utf-8' } }
  );
}

/* 인터넷 먼저, 느리면(ms) 저장본, 실패하면 저장본 → 그래도 없으면 fallback() */
function networkFirst(netP, key, ms, fallback) {
  return new Promise(function (resolve) {
    var done = false;
    function finish(r) { if (!done && r) { done = true; resolve(r); } }
    var timer = ms ? setTimeout(function () { caches.match(key).then(finish); }, ms) : null;
    netP.then(function (res) {
      if (timer) clearTimeout(timer);
      if (res && res.ok) return finish(res);
      return caches.match(key).then(function (hit) { finish(hit || res); });
    }, function () {
      if (timer) clearTimeout(timer);
      return caches.match(key).then(function (hit) { finish(hit || fallback()); });
    });
  });
}

self.addEventListener('fetch', function (event) {
  var req = event.request;
  if (req.method !== 'GET') return;
  var url = new URL(req.url);
  if (url.origin !== self.location.origin) return;   // 다른 사이트는 그대로 통과
  var clean = url.origin + url.pathname;
  // 0) ../catalog.json: 앱 폴더 밖이지만 이 화면이 쓰는 파일 → 인터넷 먼저, 안 되면 저장본
  if (clean === CAT_KEY) {
    var catP = fetch(req).then(function (res) {
      return (res && res.ok) ? saveCopy(CAT_KEY, res).then(function () { return res; }) : res;
    });
    event.respondWith(networkFirst(catP, CAT_KEY, 0, function () {
      return new Response('{"error":"offline"}', {
        status: 503, headers: { 'Content-Type': 'application/json; charset=utf-8' }
      });
    }));
    return;
  }
  if (url.href.indexOf(SCOPE) !== 0) return;         // 이 앱 폴더 밖도 통과

  // 1) 화면(index.html)
  if (req.mode === 'navigate') {
    if (clean !== SCOPE && clean !== SCOPE + 'index.html') return;
    var pageP = fetch(req).then(function (res) {
      return (res && res.ok) ? saveCopy(PAGE_KEY, res).then(function () { return res; }) : res;
    });
    event.waitUntil(pageP.catch(function () {}));
    event.respondWith(networkFirst(pageP, PAGE_KEY, PAGE_TIMEOUT_MS, offlinePage));
    return;
  }

  // 2) data.json (?t= 꼬리표가 붙어 와도 하나로 저장)
  if (clean === DATA_KEY || clean === FUND_KEY) {
    var dkey = clean;
    var dataP = fetch(req).then(function (res) {
      return (res && res.ok) ? saveCopy(dkey, res).then(function () { return res; }) : res;
    });
    event.respondWith(networkFirst(dataP, dkey, 0, function () {
      return new Response('{"error":"offline"}', {
        status: 503, headers: { 'Content-Type': 'application/json; charset=utf-8' }
      });
    }));
    return;
  }

  // 3) 아이콘·manifest·이미지: 저장본 먼저, 뒤에서 새로 받기
  if (/\.(png|ico|svg|webmanifest)$/i.test(url.pathname)) {
    var freshP = fetch(req).then(function (res) {
      return (res && res.ok) ? saveCopy(clean, res).then(function () { return res; }) : res;
    });
    event.waitUntil(freshP.catch(function () {}));
    event.respondWith(caches.match(clean).then(function (hit) {
      return hit || freshP;
    }));
  }
});
