/* 읽어 주는 성경 — 앱(PWA) 서비스워커
 * - 화면 파일: 인터넷 먼저, 안 되면 저장해 둔 것 (고치면 바로 새것으로 바뀜)
 * - 성경 본문(data/*.json): 한 번 받으면 저장해 두고 그것을 씀 (인터넷이 없어도 읽을 수 있음)
 * 화면 파일을 고칠 때는 VERSION, 본문을 고칠 때는 app.js의 DATA_VER를 올리면 됩니다. */
var VERSION = 'v1-2026-12-28b', SHELL = 'bible-shell-' + VERSION, DATA = 'bible-data';
var FILES = ['./', 'index.html', 'style.css', 'books.js', 'ref.js', 'say.js', 'app.js', 'manifest.webmanifest', 'icons/icon-192.png', 'icons/icon-512.png', 'icons/apple-touch-icon.png'];

self.addEventListener('install', function (e) {
  e.waitUntil(caches.open(SHELL).then(function (c) {
    return Promise.all(FILES.map(function (f) { return c.add(new Request(f, { cache: 'reload' })).catch(function () {}); }));
  }).then(function () { return self.skipWaiting(); }));
});
self.addEventListener('activate', function (e) {
  e.waitUntil(caches.keys().then(function (ks) {
    return Promise.all(ks.filter(function (k) { return k.indexOf('bible-shell-') === 0 && k !== SHELL; }).map(function (k) { return caches.delete(k); }));
  }).then(function () { return self.clients.claim(); }));
});
self.addEventListener('fetch', function (e) {
  var r = e.request, u = new URL(r.url);
  if (r.method !== 'GET' || u.origin !== self.location.origin || r.url.indexOf(self.registration.scope) !== 0) return;
  if (/\/data\/[a-z]+\.json$/.test(u.pathname)) {
    e.respondWith(caches.open(DATA).then(function (c) {
      return c.match(r.url).then(function (hit) {
        return hit || fetch(r).then(function (res) { if (res.ok) c.put(r.url, res.clone()); return res; });
      });
    }));
    return;
  }
  e.respondWith(new Promise(function (ok) {
    var key = r.mode === 'navigate' ? './' : r.url, done = false;
    function saved() { return caches.open(SHELL).then(function (c) { return c.match(key, { ignoreSearch: true }); }); }
    var slow = setTimeout(function () { saved().then(function (h) { if (h && !done) { done = true; ok(h); } }); }, 3500);   // 느린 인터넷에서는 저장본부터
    fetch(r).then(function (res) {
      clearTimeout(slow);
      if (res.ok) { var copy = res.clone(); caches.open(SHELL).then(function (c) { c.put(key, copy); }); }
      if (!done) { done = true; ok(res); }
    }, function () {
      clearTimeout(slow);
      saved().then(function (h) { if (!done) { done = true; ok(h || Response.error()); } });
    });
  }));
});
