// Cliente HTTP único. Web: cookie de sessão (HttpOnly) + cabeçalho CSRF. App nativo: token Bearer.
const API_BASE = import.meta.env.VITE_API_BASE || ''
export const NATIVE = import.meta.env.VITE_NATIVE === 'true'

const TOKEN_KEY = 'escudo_token'
// No app nativo, prefira um plugin de armazenamento seguro (Keychain/Keystore) em vez do localStorage.
export const tokenStore = {
  get: () => localStorage.getItem(TOKEN_KEY),
  set: (token) => localStorage.setItem(TOKEN_KEY, token),
  clear: () => localStorage.removeItem(TOKEN_KEY),
}

export class ApiError extends Error {
  constructor(status, data) {
    super(data?.detail || 'Erro inesperado')
    this.status = status
    this.data = data
  }
}

// Erro com mensagem já pronta para mostrar à pessoa.
export class UserError extends Error {}

function getCookie(name) {
  const part = document.cookie.split('; ').find((row) => row.startsWith(name + '='))
  return part ? decodeURIComponent(part.split('=')[1]) : ''
}

async function request(method, path, body, { blob = false } = {}) {
  const headers = { Accept: 'application/json' }
  const isForm = body instanceof FormData
  if (body !== undefined && !isForm) headers['Content-Type'] = 'application/json'
  if (NATIVE) {
    const token = tokenStore.get()
    if (token) headers.Authorization = `Bearer ${token}`
  } else if (method !== 'GET') {
    headers['X-CSRFToken'] = getCookie('csrftoken')
  }

  const res = await fetch(API_BASE + '/api' + path, {
    method,
    headers,
    credentials: NATIVE ? 'omit' : 'same-origin',
    body: body === undefined ? undefined : isForm ? body : JSON.stringify(body),
  })
  if (blob) {
    if (!res.ok) throw new ApiError(res.status, await res.json().catch(() => null))
    return res.blob()
  }
  const data = res.status === 204 ? null : await res.json().catch(() => null)
  if (!res.ok) throw new ApiError(res.status, data)
  return data
}

export const api = {
  get: (path) => request('GET', path),
  blob: (path) => request('GET', path, undefined, { blob: true }),
  post: (path, body = {}) => request('POST', path, body),
  put: (path, body) => request('PUT', path, body),
  patch: (path, body) => request('PATCH', path, body),
  del: (path, body) => request('DELETE', path, body),
}

export const isUpgrade = (err) => err instanceof ApiError && err.status === 402 && err.data?.code === 'upgrade_required'

// Transforma qualquer erro em uma frase que a pessoa entende.
export function errorMessage(err) {
  if (err instanceof UserError) return err.message
  if (!(err instanceof ApiError)) return 'Sem conexão com o servidor. Verifique sua internet e tente de novo.'
  if (err.status === 429) return 'Muitas tentativas seguidas. Aguarde um pouco e tente de novo.'
  if (err.status === 403 && !err.data?.code && !err.data?.detail) return 'Sua sessão expirou. Recarregue a página e entre de novo.'
  const d = err.data
  if (d?.detail) return d.detail
  if (d && typeof d === 'object') {
    const msgs = Object.values(d).flatMap((v) => (Array.isArray(v) ? v : [String(v)]))
    if (msgs.length) return msgs.join(' ')
  }
  return 'Algo deu errado. Tente de novo.'
}

export function clearOfflineCache() {
  if ('serviceWorker' in navigator && navigator.serviceWorker.controller) {
    navigator.serviceWorker.controller.postMessage({ type: 'clear' })
  }
}
