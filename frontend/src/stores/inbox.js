import { defineStore } from 'pinia'
import { ref } from 'vue'
import { api } from '../api'

export const useInboxStore = defineStore('inbox', () => {
  const items = ref([])
  const unread = ref(0)

  async function load() {
    try {
      const data = await api.get('/notifications/')
      items.value = data.items
      unread.value = data.unread
    } catch { /* sem conexão: mantém o que já tinha */ }
  }
  async function markRead(id) {
    await api.post(`/notifications/${id}/read/`)
    await load()
  }
  async function markAll() {
    await api.post('/notifications/read-all/')
    await load()
  }
  function reset() {
    items.value = []
    unread.value = 0
  }

  return { items, unread, load, markRead, markAll, reset }
})
