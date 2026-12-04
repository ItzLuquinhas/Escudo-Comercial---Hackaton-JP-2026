import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import { api } from '../api'

const ACTIVE_KEY = 'escudo_active_business'

export const useBusinessStore = defineStore('business', () => {
  const list = ref([])
  const activeId = ref(Number(localStorage.getItem(ACTIVE_KEY)) || null)
  const checklist = ref([])
  const loaded = ref(false)

  const business = computed(() => list.value.find((b) => b.id === activeId.value) ?? list.value[0] ?? null)
  const people = computed(() => checklist.value.filter((i) => i.priority === 1))
  const assets = computed(() => checklist.value.filter((i) => i.priority === 2))
  const nextSteps = computed(() => checklist.value.filter((i) => !i.done).slice(0, 3)) // a "ação de 3 passos"
  const doneCount = computed(() => checklist.value.filter((i) => i.done).length)
  const progress = computed(() =>
    checklist.value.length ? Math.round((doneCount.value * 100) / checklist.value.length) : 0,
  )

  async function loadChecklist() {
    checklist.value = business.value ? await api.get(`/checklist/?business=${business.value.id}`) : []
  }

  async function load() {
    list.value = await api.get('/businesses/')
    if (!list.value.some((b) => b.id === activeId.value)) activeId.value = list.value[0]?.id ?? null
    await loadChecklist()
    loaded.value = true
  }

  async function select(id) {
    activeId.value = id
    localStorage.setItem(ACTIVE_KEY, String(id))
    await loadChecklist()
  }

  // id vazio cria um estabelecimento novo; com id, atualiza. Devolve o registro salvo.
  async function save(payload, id = null) {
    const saved = id ? await api.put(`/businesses/${id}/`, payload) : await api.post('/businesses/', payload)
    activeId.value = saved.id
    localStorage.setItem(ACTIVE_KEY, String(saved.id))
    await load()
    return saved
  }

  async function remove(id) {
    await api.del(`/businesses/${id}/`)
    await load()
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
    list.value = []
    checklist.value = []
    activeId.value = null
    loaded.value = false
    localStorage.removeItem(ACTIVE_KEY)
  }

  return { list, activeId, business, checklist, loaded, people, assets, nextSteps, doneCount, progress,
    load, select, save, remove, toggle, reset }
})
