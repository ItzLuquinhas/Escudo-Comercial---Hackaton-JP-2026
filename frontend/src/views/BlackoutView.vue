<script setup>
import { computed, onBeforeUnmount, onMounted, reactive, ref } from 'vue'
import { PhoneCall, MessageCircle } from '@lucide/vue'
import UpgradeNotice from '../components/UpgradeNotice.vue'
import { useBusinessStore } from '../stores/business'
import { usePlanStore } from '../stores/plan'
import { api, errorMessage, isUpgrade } from '../api'

const biz = useBusinessStore()
const plan = usePlanStore()

const locked = ref(false)
const status = ref(null)
const generators = ref([])
const coldRooms = ref([])
const error = ref('')
const now = ref(Date.now())
const form = reactive({ name: '', kind: 'freezer', fill: 'full', content: '' })
let timer = null

const bid = computed(() => biz.business.id)

async function load() {
  error.value = ''
  try {
    status.value = await api.get(`/blackout/status/?business=${bid.value}`)
    generators.value = await api.get(`/directory/partners/?kind=generator&business=${bid.value}`)
    coldRooms.value = await api.get(`/directory/partners/?kind=cold_room&business=${bid.value}`)
  } catch (e) {
    if (isUpgrade(e)) locked.value = true
    else error.value = errorMessage(e)
  }
}

onMounted(async () => {
  await plan.load().catch(() => {})
  await load()
  timer = setInterval(() => (now.value = Date.now()), 1000)
})
onBeforeUnmount(() => clearInterval(timer))

async function act(fn) {
  error.value = ''
  try { await fn(); await load() } catch (e) { error.value = errorMessage(e) }
}
const addEquipment = () => act(async () => {
  await api.post(`/blackout/equipment/?business=${bid.value}`, { ...form })
  Object.assign(form, { name: '', content: '' })
})
const removeEquipment = (id) => act(() => api.del(`/blackout/equipment/${id}/`))
const startOutage = () => act(() => api.post(`/blackout/start/?business=${bid.value}`))
const endOutage = () => act(() => api.post(`/blackout/end/?business=${bid.value}`))

function remaining(e) {
  return Math.max(0, Math.floor((e.expires_at * 1000 - now.value) / 1000))
}
function state(e) {
  const left = remaining(e)
  if (left === 0) return 'expired'
  return left <= e.safe_seconds * 0.25 ? 'warning' : 'ok'
}
function fmt(seconds) {
  const h = Math.floor(seconds / 3600)
  const m = Math.floor((seconds % 3600) / 60)
  const s = seconds % 60
  return `${h}h ${String(m).padStart(2, '0')}min ${String(s).padStart(2, '0')}s`
}
const styles = {
  ok: 'border-emerald-300 bg-emerald-50',
  warning: 'border-amber-400 bg-amber-50',
  expired: 'border-rose-400 bg-rose-50',
}
const labels = { ok: 'Dentro do tempo seguro', warning: 'Atenção: pouco tempo restante', expired: 'Tempo seguro esgotado: avalie descartar' }
const whatsapp = (n) => 'https://wa.me/55' + String(n).replace(/\D/g, '')
</script>

<template>
  <div class="space-y-6">
    <div>
      <h1 class="font-display text-2xl font-bold">Modo Apagão</h1>
      <p class="mt-1 text-slate-600">Quanto tempo seus refrigerados aguentam sem energia e quem pode ajudar por perto.</p>
    </div>

    <UpgradeNotice v-if="locked || (plan.data && !plan.isPro)" title="O Modo Apagão é do plano Pro"
      message="Calcule o tempo seguro de geladeiras e freezers durante a queda de energia e veja geradores e câmaras frias parceiras perto de você." />

    <template v-else-if="status">
      <p v-if="error" role="alert" class="rounded-lg bg-rose-50 p-3 text-sm text-rose-800">{{ error }}</p>

      <!-- Controle do apagão -->
      <section class="card space-y-3">
        <div v-if="!status.active">
          <p class="text-slate-700">Faltou energia? Toque no botão para começar a contar o tempo de cada equipamento.</p>
          <button class="btn-danger mt-3 w-full" :disabled="!status.equipment.length" @click="startOutage">Faltou energia agora</button>
          <p v-if="!status.equipment.length" class="mt-2 text-sm text-slate-500">Cadastre ao menos um equipamento abaixo.</p>
        </div>
        <div v-else>
          <p class="font-semibold text-rose-700">Apagão em andamento. Mantenha as portas fechadas.</p>
          <button class="btn-secondary mt-3 w-full" @click="endOutage">A energia voltou</button>
        </div>
      </section>

      <!-- Tempo de cada equipamento -->
      <section v-if="status.equipment.length" class="space-y-3">
        <h2 class="font-display text-lg font-bold">Seus equipamentos</h2>
        <ul class="space-y-2">
          <li v-for="e in status.equipment" :key="e.id" class="rounded-xl border p-4" :class="status.active ? styles[state(e)] : 'border-slate-200 bg-white'">
            <div class="flex items-start justify-between gap-3">
              <div>
                <p class="font-semibold">{{ e.name }} <span class="font-normal text-slate-600">({{ e.kind_label }}, {{ e.fill_label.toLowerCase() }})</span></p>
                <p v-if="e.content" class="text-sm text-slate-600">{{ e.content }}</p>
              </div>
              <button class="text-sm text-slate-500 underline" @click="removeEquipment(e.id)">Remover</button>
            </div>
            <template v-if="status.active">
              <p class="mt-2 font-display text-2xl font-extrabold tabular-nums">{{ fmt(remaining(e)) }}</p>
              <p class="text-sm font-semibold">{{ labels[state(e)] }}</p>
            </template>
            <p v-else class="mt-1 text-sm text-slate-600">Tempo seguro de referência: {{ e.safe_hours }} horas sem energia.</p>
          </li>
        </ul>
        <p class="text-xs text-slate-500">{{ status.note }}</p>
      </section>

      <!-- Cadastro -->
      <section class="card">
        <h2 class="font-display text-lg font-bold">Adicionar equipamento</h2>
        <form class="mt-3 grid grid-cols-2 gap-3" @submit.prevent="addEquipment">
          <div class="col-span-2">
            <label class="label" for="eq-name">Nome</label>
            <input id="eq-name" v-model="form.name" required maxlength="80" class="field" placeholder="Freezer da cozinha" />
          </div>
          <div>
            <label class="label" for="eq-kind">Tipo</label>
            <select id="eq-kind" v-model="form.kind" class="field"><option value="freezer">Freezer</option><option value="fridge">Geladeira</option></select>
          </div>
          <div>
            <label class="label" for="eq-fill">Quanto está cheio</label>
            <select id="eq-fill" v-model="form.fill" class="field"><option value="full">Cheio</option><option value="half">Meio cheio ou menos</option></select>
          </div>
          <div class="col-span-2">
            <label class="label" for="eq-content">O que guarda (opcional)</label>
            <input id="eq-content" v-model="form.content" maxlength="120" class="field" placeholder="Carnes e frios" />
          </div>
          <button type="submit" class="btn-primary col-span-2">Adicionar</button>
        </form>
      </section>

      <!-- Rede de contingência -->
      <section v-for="group in [{ title: 'Geradores por perto', list: generators }, { title: 'Câmaras frias por perto', list: coldRooms }]" :key="group.title" class="space-y-2">
        <h2 class="font-display text-lg font-bold">{{ group.title }}</h2>
        <p v-if="!group.list.length" class="text-sm text-slate-500">Nenhum parceiro cadastrado na sua região ainda.</p>
        <ul class="space-y-2">
          <li v-for="p in group.list" :key="p.id" class="card !p-4">
            <p class="font-semibold">
              {{ p.name }}
              <span v-if="p.featured" class="ml-1 rounded bg-amber-100 px-1.5 py-0.5 text-xs font-bold text-amber-900">Destaque (patrocinado)</span>
              <span v-if="p.demo" class="ml-1 rounded bg-slate-100 px-1.5 py-0.5 text-xs font-bold text-slate-600">Demonstração</span>
            </p>
            <p class="text-sm text-slate-600">{{ p.description }} <span v-if="p.distance_km !== null">A {{ p.distance_km }} km.</span></p>
            <div class="mt-2 flex flex-wrap gap-2">
              <a v-if="p.phone" :href="`tel:${p.phone.replace(/\D/g, '')}`" class="btn-primary"><PhoneCall class="size-4" aria-hidden="true" /> Ligar</a>
              <a v-if="p.whatsapp" :href="whatsapp(p.whatsapp)" target="_blank" rel="noopener" class="btn-secondary"><MessageCircle class="size-4" aria-hidden="true" /> WhatsApp</a>
            </div>
          </li>
        </ul>
      </section>
    </template>

    <p v-else-if="error" role="alert" class="rounded-lg bg-rose-50 p-3 text-sm text-rose-800">{{ error }}</p>
  </div>
</template>
