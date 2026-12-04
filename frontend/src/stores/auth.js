import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import { api, clearOfflineCache, NATIVE, tokenStore } from '../api'

export const useAuthStore = defineStore('auth', () => {
  const user = ref(null)
  const ready = ref(false)
  const isLoggedIn = computed(() => !!user.value)

  async function init() {
    try {
      if (!NATIVE) await api.get('/auth/csrf/') // recebe o cookie CSRF
      user.value = await api.get('/auth/me/')
    } catch {
      user.value = null
    }
    ready.value = true
  }

  async function login(email, password, otp = '') {
    if (NATIVE) {
      const data = await api.post('/auth/token/', { email, password, otp, device: navigator.userAgent.slice(0, 60) })
      tokenStore.set(data.token)
      user.value = data.user
    } else {
      user.value = await api.post('/auth/login/', { email, password, otp })
    }
  }

  async function register(payload) {
    await api.post('/auth/register/', payload)
    await login(payload.email, payload.password)
  }

  async function logout() {
    try {
      await (NATIVE ? api.del('/auth/token/') : api.post('/auth/logout/'))
    } finally {
      tokenStore.clear()
      user.value = null
      clearOfflineCache()
    }
  }

  return { user, ready, isLoggedIn, init, login, register, logout }
})
