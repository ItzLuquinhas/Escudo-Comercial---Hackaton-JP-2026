// Service worker do Escudo Comercial: notificações push + uso offline (importante durante um apagão).
const VERSION = 'v2'
const SHELL = `escudo-shell-${VERSION}`
const API = `escudo-api-${VERSION}`
// Só estas leituras ficam disponíveis offline. Login e dados de conta nunca entram no cache.
const OFFLINE_API = new Set([
  '/api/businesses/', '/api/checklist/', '/api/weather/risk/',
  '/api/blackout/status/', '/api/blackout/equipment/', '/api/directory/partners/',
])

self.addEventListener('install', () => self.skipWaiting())

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== SHELL && k !== API).map((k) => caches.delete(k))))
      .then(() => self.clients.claim()),
  )
})

async function networkFirst(request, cacheName, alsoKey) {
  const cache = await caches.open(cacheName)
  try {
    const response = await fetch(request)
    if (response.ok && response.type === 'basic') {
      cache.put(request, response.clone())
      if (alsoKey) cache.put(alsoKey, response.clone())
    }
    return response
  } catch {
    return (await cache.match(request)) || (alsoKey && (await cache.match(alsoKey))) ||
      new Response(JSON.stringify({ detail: 'Sem conexão.' }), { status: 503, headers: { 'Content-Type': 'application/json' } })
  }
}

async function cacheFirst(request) {
  const cache = await caches.open(SHELL)
  const hit = await cache.match(request)
  if (hit) return hit
  const response = await fetch(request)
  if (response.ok) cache.put(request, response.clone())
  return response
}

self.addEventListener('fetch', (event) => {
  const { request } = event
  if (request.method !== 'GET') return
  const url = new URL(request.url)
  if (url.origin !== self.location.origin) return
  if (url.pathname.startsWith('/api/')) {
    if (OFFLINE_API.has(url.pathname)) event.respondWith(networkFirst(request, API))
    return
  }
  if (request.mode === 'navigate') return event.respondWith(networkFirst(request, SHELL, '/'))
  if (url.pathname.startsWith('/assets/') || url.pathname.startsWith('/icons/')) event.respondWith(cacheFirst(request))
})

self.addEventListener('push', (event) => {
  let data = {}
  try { data = event.data.json() } catch { data = { body: event.data ? event.data.text() : '' } }
  event.waitUntil(self.registration.showNotification(data.title || 'Escudo Comercial', {
    body: data.body || '', icon: '/icons/icon-192.png', badge: '/icons/icon-192.png',
    data: { url: data.url || '/' }, tag: 'escudo-alert',
  }))
})

self.addEventListener('notificationclick', (event) => {
  event.notification.close()
  const url = (event.notification.data && event.notification.data.url) || '/'
  event.waitUntil(self.clients.matchAll({ type: 'window', includeUncontrolled: true }).then((list) => {
    for (const client of list) if ('focus' in client) return client.focus().then(() => client.navigate && client.navigate(url))
    return self.clients.openWindow(url)
  }))
})

// Ao sair da conta, o app manda apagar os dados em cache (aparelhos compartilhados).
self.addEventListener('message', (event) => {
  if (event.data && event.data.type === 'clear') {
    event.waitUntil(caches.keys().then((keys) => Promise.all(keys.filter((k) => k.startsWith('escudo-api-')).map((k) => caches.delete(k)))))
  }
})
