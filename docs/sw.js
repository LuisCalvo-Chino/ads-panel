// Service worker mínimo: permite instalar el panel como app.
// No guarda en caché nada de GitHub (los datos siempre se leen al día).
self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', (e) => e.waitUntil(self.clients.claim()));
self.addEventListener('fetch', () => {});
