/* eslint-disable no-undef */
// Cleanup service worker. The site used to be a PWA shell (cache "bro-v4"/
// "bro-v5") that precached the old vapor landing pages. The site is now the
// new BRO landing replica, which registers no service worker of its own —
// but visitors who already have the old SW installed would keep getting
// stale cached pages. This SW exists only to delete every old cache and
// unregister itself. Bump the name if it ever needs to run again.
const CACHE_NAME = 'bro-v6-cleanup';

self.addEventListener('install', (event) => {
  self.skipWaiting();
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    (async () => {
      const keys = await caches.keys();
      await Promise.all(
        keys.filter((k) => k.startsWith('bro-')).map((k) => caches.delete(k))
      );
      await self.registration.unregister();
      // Reload open pages so they drop the old shell immediately.
      const clientList = await self.clients.matchAll({ type: 'window' });
      clientList.forEach((client) => client.navigate(client.url));
    })()
  );
});
