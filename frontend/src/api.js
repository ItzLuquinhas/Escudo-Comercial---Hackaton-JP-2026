// Cliente HTTP único. Usa cookie de sessão (HttpOnly) + cabeçalho CSRF em toda escrita.
export class ApiError extends Error {
  constructor(status, data) {
    super(data?.detail || 'Erro inesperado')
    this.status = status
    this.data = data
  }
}

function getCookie(name) {
  const part = document.cookie.split('; ').find((row) => row.startsWith(name + '='))
  return part ? decodeURIComponent(part.split('=')[1]) : ''
}

async function request(method, path, body) {
  const headers = { Accept: 'application/json' }
  if (body !== undefined) headers['Content-Type'] = 'application/json'
  if (method !== 'GET') headers['X-CSRFToken'] = getCookie('csrftoken')

  const res = await fetch('/api' + path, {
    method,
    headers,
    credentials: 'same-origin',
    body: body !== undefined ? JSON.stringify(body) : undefined,
  })
  const data = res.status === 204 ? null : await res.json().catch(() => null)
  if (!res.ok) throw new ApiError(res.status, data)
  return data
}

export const api = {
  get: (path) => request('GET', path),
  post: (path, body = {}) => request('POST', path, body),
  put: (path, body) => request('PUT', path, body),
  patch: (path, body) => request('PATCH', path, body),
  del: (path, body) => request('DELETE', path, body),
}

// Transforma qualquer erro em uma frase que a pessoa entende.
export function errorMessage(err) {
  if (!(err instanceof ApiError)) return 'Sem conexão com o servidor. Verifique sua internet e tente de novo.'
  if (err.status === 429) return 'Muitas tentativas seguidas. Aguarde um minuto e tente de novo.'
  if (err.status === 403 && !err.data?.code) return 'Sua sessão expirou. Recarregue a página e entre de novo.'
  const d = err.data
  if (d?.detail) return d.detail
  if (d && typeof d === 'object') {
    const msgs = Object.values(d).flatMap((v) => (Array.isArray(v) ? v : [String(v)]))
    if (msgs.length) return msgs.join(' ')
  }
  return 'Algo deu errado. Tente de novo.'
}
