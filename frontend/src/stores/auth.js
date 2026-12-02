import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import { api } from '../api'

export const useAuthStore = defineStore('auth', () => {
  const user = ref(null)
  const ready = ref(false)
  const isLoggedIn = computed(() => !!user.value)

  async function init() {
    try {
      await api.get('/auth/csrf/') // recebe o cookie CSRF
      user.value = await api.get('/auth/me/')
    } catch {
      user.value = null
    }
    ready.value = true
  }

  async function login(email, password) {
    user.value = await api.post('/auth/login/', { email, password })
  }

  async function register(payload) {
    user.value = await api.post('/auth/register/', payload)
  }

  async function logout() {
    try { await api.post('/auth/logout/') } finally { user.value = null }
  }

  return { user, ready, isLoggedIn, init, login, register, logout }
})
