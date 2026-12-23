// Cache only immutable demo resources within this deployment's path.
// Bump revision whenever any entry changes.
const base = self.registration.scope,
  prefix = 'edis:' + base + ':',
  cache = prefix + '2.0.3';
const urls = ['./', 'index.html', 'studio.css', 'engine.js', 'app.js', 'mark.svg'].map(
  (path) => new URL(path, base).href,
);
self.addEventListener('install', (event) =>
  event.waitUntil(
    (async () => {
      const c = await caches.open(cache);
      await c.addAll(urls.map((url) => new Request(url, { cache: 'reload' })));
      await self.skipWaiting();
    })(),
  ),
);
self.addEventListener('activate', (event) =>
  event.waitUntil(
    (async () => {
      for (const key of await caches.keys())
        if (key.startsWith(prefix) && key !== cache) await caches.delete(key);
      await self.clients.claim();
    })(),
  ),
);
self.addEventListener('fetch', (event) => {
  if (event.request.method !== 'GET') return;
  const url = new URL(event.request.url);
  url.search = '';
  if (!urls.includes(url.href)) return;
  event.respondWith(
    caches.open(cache).then(async (c) => (await c.match(url.href)) || fetch(event.request)),
  );
});
