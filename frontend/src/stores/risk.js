import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import { api, ApiError, errorMessage } from '../api'

export const useRiskStore = defineStore('risk', () => {
  const data = ref(null)
  const error = ref('')
  const errorCode = ref('')
  const loading = ref(false)
  const simulate = ref(false)
  const businessId = ref(null)
  const now = ref(Date.now())
  let tick = null
  let poll = null

  // A contagem usa o horário-alvo (starts_at) e o relógio local, então não "escorrega".
  const msLeft = computed(() =>
    data.value?.starts_at ? Math.max(0, data.value.starts_at * 1000 - now.value) : null,
  )
  const parts = computed(() => {
    if (msLeft.value === null) return null
    const s = Math.floor(msLeft.value / 1000)
    return { h: Math.floor(s / 3600), m: Math.floor((s % 3600) / 60), s: s % 60 }
  })

  async function refresh() {
    if (!businessId.value) return
    loading.value = true
    error.value = ''
    errorCode.value = ''
    try {
      const sim = simulate.value ? '&simulate=storm' : ''
      data.value = await api.get(`/weather/risk/?business=${businessId.value}${sim}`)
    } catch (e) {
      data.value = null
      error.value = errorMessage(e)
      errorCode.value = e instanceof ApiError ? (e.data?.code ?? '') : ''
    } finally {
      loading.value = false
    }
  }

  function start(id) {
    stop()
    businessId.value = id
    refresh()
    tick = setInterval(() => (now.value = Date.now()), 1000)
    poll = setInterval(refresh, 5 * 60 * 1000)
  }

  function stop() {
    clearInterval(tick)
    clearInterval(poll)
    tick = poll = null
  }

  function setSimulation(value) {
    simulate.value = value
    refresh()
  }

  return { data, error, errorCode, loading, simulate, msLeft, parts, now, refresh, start, stop, setSimulation }
})
