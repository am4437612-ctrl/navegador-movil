/* Service worker de Navegador Móvil: caché básica del sitio estático. */
const CACHE = 'navegador-movil-v1.2.0-7';
const SHELL = [
  './',
  './index.html',
  './privacidad.html',
  './css/estilos.css',
  './js/datos.js',
  './js/app.js',
  './assets/logo.svg',
  './assets/icono-192.png',
  './assets/icono-512.png',
  './manifest.webmanifest'
];

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE).then((cache) => cache.addAll(SHELL)).then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys().then((claves) => Promise.all(
      claves.filter((clave) => clave !== CACHE).map((clave) => caches.delete(clave))
    )).then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', (event) => {
  const peticion = event.request;
  if (peticion.method !== 'GET') {
    return;
  }
  const url = new URL(peticion.url);
  if (url.origin !== self.location.origin) {
    return;
  }
  // Las descargas grandes (ZIP) van siempre directas a la red, sin caché.
  if (url.pathname.includes('/descargas/')) {
    return;
  }
  event.respondWith(
    caches.match(peticion).then((guardada) => {
      if (guardada) {
        return guardada;
      }
      return fetch(peticion).then((respuesta) => {
        if (respuesta && respuesta.status === 200 && respuesta.type === 'basic') {
          const copia = respuesta.clone();
          caches.open(CACHE).then((cache) => cache.put(peticion, copia));
        }
        return respuesta;
      }).catch(() => caches.match('./index.html'));
    })
  );
});
