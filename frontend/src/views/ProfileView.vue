<script setup>
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { Download, LocateFixed, Search, Trash2 } from '@lucide/vue'
import { useAuthStore } from '../stores/auth'
import { useBusinessStore } from '../stores/business'
import { api, errorMessage } from '../api'

const auth = useAuthStore()
const biz = useBusinessStore()
const router = useRouter()

const sectors = [
  { value: 'alimentacao', label: 'Alimentação' },
  { value: 'mercado', label: 'Mercado' },
  { value: 'vestuario', label: 'Vestuário' },
  { value: 'oficina', label: 'Oficina' },
]
const criticalItems = [
  { key: 'has_floor_stock', label: 'Estoque no chão ou em prateleiras baixas' },
  { key: 'has_freezers', label: 'Freezers e geladeiras comerciais' },
  { key: 'has_machines', label: 'Máquinas elétricas e fornos' },
  { key: 'has_glass_front', label: 'Vitrine grande de vidro na fachada' },
]

const form = reactive({
  name: '', sector: 'alimentacao', street: '', city: '', state: '', postal_code: '',
  latitude: null, longitude: null, team_size: 1,
  has_floor_stock: false, has_freezers: false, has_machines: false, has_glass_front: false,
  ...(biz.business ?? {}),
})

const saving = ref(false)
const error = ref('')
const locStatus = ref(form.latitude !== null ? 'Localização já definida.' : '')
const candidates = ref([])

function useMyLocation() {
  if (!navigator.geolocation) {
    locStatus.value = 'Seu navegador não permite obter a localização. Busque pela cidade.'
    return
  }
  locStatus.value = 'Buscando localização…'
  navigator.geolocation.getCurrentPosition(
    (pos) => {
      form.latitude = Number(pos.coords.latitude.toFixed(6))
      form.longitude = Number(pos.coords.longitude.toFixed(6))
      locStatus.value = 'Localização definida pelo aparelho.'
    },
    () => { locStatus.value = 'Não foi possível obter a localização. Busque pela cidade.' },
    { timeout: 10000 },
  )
}

async function searchCity() {
  candidates.value = []
  if (form.city.trim().length < 2) {
    locStatus.value = 'Digite o nome da cidade antes de buscar.'
    return
  }
  try {
    candidates.value = await api.get('/weather/geocode/?city=' + encodeURIComponent(form.city.trim()))
    locStatus.value = candidates.value.length ? 'Escolha a cidade correta:' : 'Nenhuma cidade encontrada.'
  } catch (e) {
    locStatus.value = errorMessage(e)
  }
}

function pickCandidate(c) {
  form.latitude = c.latitude
  form.longitude = c.longitude
  candidates.value = []
  locStatus.value = `Localização definida: ${c.name}${c.region ? ' (' + c.region + ')' : ''}.`
}

async function save() {
  error.value = ''
  if (form.latitude === null || form.longitude === null) {
    error.value = 'Defina a localização do negócio para calcularmos o risco no seu endereço.'
    return
  }
  saving.value = true
  try {
    await biz.save({ ...form })
    router.push({ name: 'inicio' })
  } catch (e) {
    error.value = errorMessage(e)
  } finally {
    saving.value = false
  }
}

// ----- Privacidade (LGPD) -----
const confirmingDelete = ref(false)
const deletePassword = ref('')

async function exportData() {
  try {
    const data = await api.get('/auth/me/export/')
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' })
    const a = document.createElement('a')
    a.href = URL.createObjectURL(blob)
    a.download = 'meus-dados-escudo-comercial.json'
    a.click()
    URL.revokeObjectURL(a.href)
  } catch (e) {
    error.value = errorMessage(e)
  }
}

async function deleteAccount() {
  try {
    await api.del('/auth/me/', { password: deletePassword.value })
    biz.reset()
    auth.user = null
    router.replace({ name: 'entrar' })
  } catch (e) {
    error.value = errorMessage(e)
  }
}
</script>

<template>
  <div class="space-y-6">
    <div>
      <h1 class="font-display text-2xl font-bold">Meu negócio</h1>
      <p class="mt-1 text-slate-600">
        {{ biz.business ? 'Ao salvar, o plano de ação é recalculado e o que você já marcou continua marcado.' : 'Conte sobre o seu negócio para montarmos um plano de ação sob medida.' }}
      </p>
    </div>

    <form class="card space-y-5" @submit.prevent="save">
      <div>
        <label class="label" for="name">Nome do estabelecimento</label>
        <input id="name" v-model="form.name" required maxlength="120" class="field" />
      </div>

      <fieldset>
        <legend class="label">Ramo de atuação</legend>
        <div class="grid grid-cols-2 gap-2" role="radiogroup">
          <button
            v-for="s in sectors" :key="s.value" type="button" role="radio" :aria-checked="form.sector === s.value"
            class="rounded-xl border-2 px-3 py-3 text-sm font-semibold"
            :class="form.sector === s.value ? 'border-shield-800 bg-shield-50 text-shield-900' : 'border-slate-200 bg-white text-slate-600'"
            @click="form.sector = s.value"
          >{{ s.label }}</button>
        </div>
      </fieldset>

      <div class="grid grid-cols-3 gap-3">
        <div class="col-span-3 sm:col-span-2">
          <label class="label" for="street">Endereço (rua e número)</label>
          <input id="street" v-model="form.street" required maxlength="160" class="field" />
        </div>
        <div class="col-span-3 sm:col-span-1">
          <label class="label" for="team">Pessoas na equipe</label>
          <input id="team" v-model.number="form.team_size" type="number" min="1" max="200" required class="field" />
        </div>
        <div class="col-span-2">
          <label class="label" for="city">Cidade</label>
          <input id="city" v-model="form.city" required maxlength="80" class="field" />
        </div>
        <div>
          <label class="label" for="state">UF</label>
          <input id="state" v-model="form.state" required maxlength="2" class="field uppercase" placeholder="SC" />
        </div>
      </div>

      <div class="space-y-3 rounded-xl bg-slate-50 p-4">
        <p class="label !mb-0">Localização do negócio</p>
        <div class="flex flex-wrap gap-2">
          <button type="button" class="btn-secondary" @click="useMyLocation"><LocateFixed class="size-4" aria-hidden="true" /> Usar minha localização</button>
          <button type="button" class="btn-secondary" @click="searchCity"><Search class="size-4" aria-hidden="true" /> Buscar pela cidade</button>
        </div>
        <p v-if="locStatus" class="text-sm text-slate-700" aria-live="polite">{{ locStatus }}</p>
        <ul v-if="candidates.length" class="space-y-1">
          <li v-for="(c, i) in candidates" :key="i">
            <button type="button" class="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-left text-sm hover:bg-shield-50" @click="pickCandidate(c)">
              {{ c.name }} <span class="text-slate-500">{{ c.region }}</span>
            </button>
          </li>
        </ul>
      </div>

      <fieldset>
        <legend class="label">O que existe no seu espaço (muda o plano de ação)</legend>
        <div class="space-y-2">
          <label v-for="item in criticalItems" :key="item.key" class="flex cursor-pointer items-center justify-between gap-3 rounded-xl border border-slate-200 bg-white p-3">
            <span class="text-sm font-medium">{{ item.label }}</span>
            <input v-model="form[item.key]" type="checkbox" class="size-5 accent-shield-800" />
          </label>
        </div>
      </fieldset>

      <p v-if="error" role="alert" class="rounded-lg bg-rose-50 p-3 text-sm text-rose-800">{{ error }}</p>
      <button type="submit" class="btn-primary w-full" :disabled="saving">{{ saving ? 'Salvando…' : 'Salvar e atualizar plano de ação' }}</button>
    </form>

    <section class="card space-y-3">
      <h2 class="font-display text-lg font-bold">Privacidade e seus dados</h2>
      <p class="text-sm text-slate-600">Você pode baixar uma cópia dos seus dados ou excluir a conta a qualquer momento.</p>
      <div class="flex flex-wrap gap-2">
        <button type="button" class="btn-secondary" @click="exportData"><Download class="size-4" aria-hidden="true" /> Baixar meus dados</button>
        <button type="button" class="btn-secondary" @click="confirmingDelete = !confirmingDelete"><Trash2 class="size-4" aria-hidden="true" /> Excluir minha conta</button>
      </div>
      <div v-if="confirmingDelete" class="space-y-3 rounded-xl bg-rose-50 p-4">
        <p class="text-sm text-rose-900">Isso apaga sua conta, seu negócio e o plano de ação. Não dá para desfazer. Digite sua senha para confirmar.</p>
        <input v-model="deletePassword" type="password" autocomplete="current-password" class="field" aria-label="Senha para confirmar a exclusão" />
        <button type="button" class="btn-danger" :disabled="!deletePassword" @click="deleteAccount">Excluir definitivamente</button>
      </div>
    </section>
  </div>
</template>
