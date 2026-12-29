/* רישום שטח: פותח את הדף גם בלי אינטרנט. מטפל רק בתיקייה הזאת, ולא נוגע בשאר אורביט.
   V נגזר מתוכן הקבצים. אחרי כל שינוי בהם מעדכנים אותו (הבדיקה shetach.test.ts אומרת לאיזה ערך). */
var V = 'shetach-bc9ec9e4';
var SHELL = ['./', 'app.js', 'style.css', 'manifest.webmanifest', 'icon-192.png', 'icon-512.png'];

/* ?v= כדי לא לקבל עותק ישן ששמור בדרך אצל GitHub */
function fresh(url) { return new Request(url + '?v=' + V, { cache: 'reload' }); }

self.addEventListener('install', function (e) {
  e.waitUntil(caches.open(V).then(function (c) {
    return Promise.all(SHELL.map(function (u) {
      return fetch(fresh(u)).then(function (r) {
        if (!r.ok) throw new Error(u + ' ' + r.status);
        return c.put(u, r);
      });
    }));
  }).then(function () { return self.skipWaiting(); }));
});

self.addEventListener('activate', function (e) {
  e.waitUntil(caches.keys().then(function (keys) {
    return Promise.all(keys.filter(function (k) { return k.indexOf('shetach-') === 0 && k !== V; })
      .map(function (k) { return caches.delete(k); }));
  }).then(function () { return self.clients.claim(); }));
});

/* אם דף אחר באתר ניקה את המטמון, ממלאים אותו שוב בפתיחה הבאה עם אינטרנט */
function refill() {
  return caches.open(V).then(function (c) {
    return Promise.all(SHELL.map(function (u) {
      return c.match(u).then(function (hit) {
        return hit || fetch(fresh(u)).then(function (r) { if (r.ok) return c.put(u, r); });
      });
    }));
  }).catch(function () { /* אין אינטרנט, ננסה בפתיחה הבאה */ });
}

self.addEventListener('fetch', function (e) {
  var req = e.request;
  if (req.method !== 'GET' || req.url.indexOf(self.registration.scope) !== 0) return;
  var page = req.mode === 'navigate';
  if (page) e.waitUntil(refill());
  e.respondWith(caches.open(V).then(function (c) {
    return c.match(page ? './' : req, { ignoreSearch: true });
  }).then(function (hit) { return hit || fetch(req); }));
});
