import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import { api } from '../api'

export const usePlanStore = defineStore('plan', () => {
  const data = ref(null)
  const isPro = computed(() => data.value?.plan === 'pro')

  async function load() {
    data.value = await api.get('/billing/plan/')
  }
  async function checkout() {
    data.value = await api.post('/billing/checkout/')
  }
  async function cancel() {
    data.value = await api.post('/billing/cancel/')
  }
  function reset() {
    data.value = null
  }

  return { data, isPro, load, checkout, cancel, reset }
})
