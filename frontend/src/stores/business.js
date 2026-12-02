import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import { api } from '../api'

export const useBusinessStore = defineStore('business', () => {
  const business = ref(null)
  const checklist = ref([])
  const loaded = ref(false)

  const people = computed(() => checklist.value.filter((i) => i.priority === 1))
  const assets = computed(() => checklist.value.filter((i) => i.priority === 2))
  const doneCount = computed(() => checklist.value.filter((i) => i.done).length)
  const progress = computed(() =>
    checklist.value.length ? Math.round((doneCount.value * 100) / checklist.value.length) : 0,
  )

  async function load() {
    try {
      business.value = await api.get('/business/')
      checklist.value = await api.get('/checklist/')
    } catch (e) {
      if (e.status !== 404) throw e
      business.value = null
      checklist.value = []
    }
    loaded.value = true
  }

  async function save(payload) {
    business.value = await api.put('/business/', payload)
    checklist.value = await api.get('/checklist/')
    loaded.value = true
  }

  async function toggle(item) {
    const next = !item.done
    item.done = next // atualiza na hora; desfaz se o servidor recusar
    try {
      Object.assign(item, await api.patch(`/checklist/${item.id}/`, { done: next }))
    } catch (e) {
      item.done = !next
      throw e
    }
  }

  function reset() {
    business.value = null
    checklist.value = []
    loaded.value = false
  }

  return { business, checklist, loaded, people, assets, doneCount, progress, load, save, toggle, reset }
})
