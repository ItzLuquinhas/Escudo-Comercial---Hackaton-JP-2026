import { api, UserError } from './api'

function keyToBytes(base64Url) {
  const pad = '='.repeat((4 - (base64Url.length % 4)) % 4)
  const raw = atob((base64Url + pad).replace(/-/g, '+').replace(/_/g, '/'))
  return Uint8Array.from([...raw].map((c) => c.charCodeAt(0)))
}

export const pushSupported = () => 'serviceWorker' in navigator && 'PushManager' in window && 'Notification' in window

async function registration() {
  const timeout = new Promise((_, reject) =>
    setTimeout(() => reject(new UserError('As notificações push só funcionam na versão de produção do site (npm run build e npm run preview).')), 3000))
  return Promise.race([navigator.serviceWorker.ready, timeout])
}

export async function enablePush() {
  const { public_key: publicKey } = await api.get('/notifications/vapid-key/')
  if (!publicKey) throw new UserError('As notificações push ainda não foram configuradas no servidor.')
  const reg = await registration()
  if ((await Notification.requestPermission()) !== 'granted') {
    throw new UserError('Permissão negada. Libere as notificações nas configurações do navegador.')
  }
  const sub = await reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: keyToBytes(publicKey) })
  const json = sub.toJSON()
  return api.post('/notifications/push/', { endpoint: json.endpoint, keys: json.keys })
}

export async function disablePush() {
  const reg = await registration()
  const sub = await reg.pushManager.getSubscription()
  if (sub) {
    await api.del('/notifications/push/', { endpoint: sub.endpoint })
    await sub.unsubscribe()
  }
}
