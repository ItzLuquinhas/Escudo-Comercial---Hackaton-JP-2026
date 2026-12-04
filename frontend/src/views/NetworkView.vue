<script setup>
import { onMounted, reactive, ref } from 'vue'
import { api, errorMessage } from '../api'

const memberships = ref([])
const overview = reactive({})
const error = ref('')
const message = ref('')
const join = reactive({ code: '', share: false })
const announce = reactive({ title: '', body: '' })

async function load() {
  memberships.value = await api.get('/orgs/mine/')
  for (const m of memberships.value.filter((x) => x.role === 'manager')) {
    overview[m.organization_id] = await api.get(`/orgs/${m.organization_id}/overview/`)
  }
}
onMounted(() => load().catch((e) => (error.value = errorMessage(e))))

async function act(fn, ok) {
  error.value = message.value = ''
  try { await fn(); message.value = ok; await load() } catch (e) { error.value = errorMessage(e) }
}
const joinOrg = () => act(() => api.post('/orgs/join/', { code: join.code, share_stats: join.share }), 'Você entrou na rede.')
const leave = (id) => act(() => api.del(`/orgs/${id}/membership/`), 'Você saiu da rede.')
const setShare = (m, value) => act(() => api.patch(`/orgs/${m.organization_id}/membership/`, { share_stats: value }), 'Preferência salva.')
async function send(id) {
  error.value = message.value = ''
  try {
    const r = await api.post(`/orgs/${id}/announce/`, { ...announce })
    Object.assign(announce, { title: '', body: '' })
    message.value = `Comunicado enviado a ${r.recipients} comerciante(s).`
    await load()
  } catch (e) {
    error.value = errorMessage(e)
  }
}
</script>

<template>
  <div class="space-y-6">
    <div>
      <h1 class="font-display text-2xl font-bold">Minha rede</h1>
      <p class="mt-1 text-slate-600">Associações comerciais, prefeituras e a Defesa Civil podem avisar seus comerciantes por aqui.</p>
    </div>

    <p v-if="error" role="alert" class="rounded-lg bg-rose-50 p-3 text-sm text-rose-800">{{ error }}</p>
    <p v-if="message" role="status" class="rounded-lg bg-emerald-50 p-3 text-sm text-emerald-900">{{ message }}</p>

    <section class="card space-y-3">
      <h2 class="font-display text-lg font-bold">Entrar em uma rede</h2>
      <form class="space-y-3" @submit.prevent="joinOrg">
        <input v-model="join.code" required maxlength="16" class="field uppercase" placeholder="Código de convite" aria-label="Código de convite" />
        <label class="flex items-start gap-3 text-sm text-slate-700">
          <input v-model="join.share" type="checkbox" class="mt-0.5 size-5 shrink-0 accent-shield-800" />
          <span>Permito que a organização veja números agregados de preparo (nunca meus dados individuais). Só aparecem médias de grupos com 3 ou mais comerciantes.</span>
        </label>
        <button type="submit" class="btn-primary">Entrar</button>
      </form>
    </section>

    <section v-for="m in memberships" :key="m.organization_id" class="card space-y-3">
      <div class="flex flex-wrap items-start justify-between gap-2">
        <div>
          <h2 class="font-display text-lg font-bold">{{ m.name }}</h2>
          <p class="text-sm text-slate-600">{{ m.kind_label }} {{ m.city ? `· ${m.city}/${m.state}` : '' }} · você é {{ m.role === 'manager' ? 'gestor' : 'comerciante' }}</p>
        </div>
        <button class="text-sm text-slate-500 underline" @click="leave(m.organization_id)">Sair da rede</button>
      </div>

      <label v-if="m.role === 'member'" class="flex items-start gap-3 text-sm text-slate-700">
        <input type="checkbox" class="mt-0.5 size-5 shrink-0 accent-shield-800" :checked="m.share_stats" @change="setShare(m, $event.target.checked)" />
        <span>Compartilhar números agregados de preparo com esta organização (nunca dados individuais).</span>
      </label>

      <template v-if="m.role === 'manager' && overview[m.organization_id]">
        <dl class="grid grid-cols-2 gap-3 text-sm sm:grid-cols-4">
          <div class="rounded-xl bg-slate-50 p-3"><dt class="text-slate-500">Comerciantes</dt><dd class="font-display text-xl font-bold">{{ overview[m.organization_id].members }}</dd></div>
          <div class="rounded-xl bg-slate-50 p-3"><dt class="text-slate-500">Compartilham dados</dt><dd class="font-display text-xl font-bold">{{ overview[m.organization_id].sharing }}</dd></div>
          <div class="rounded-xl bg-slate-50 p-3"><dt class="text-slate-500">Preparo médio</dt><dd class="font-display text-xl font-bold">{{ overview[m.organization_id].average_progress ?? '—' }}{{ overview[m.organization_id].average_progress !== null ? '%' : '' }}</dd></div>
          <div class="rounded-xl bg-slate-50 p-3"><dt class="text-slate-500">Em alerta (24 h)</dt><dd class="font-display text-xl font-bold">{{ overview[m.organization_id].alerts_last_24h ?? '—' }}</dd></div>
        </dl>
        <p v-if="overview[m.organization_id].average_progress === null" class="text-xs text-slate-500">As médias aparecem quando ao menos {{ overview[m.organization_id].min_group }} comerciantes compartilham os dados.</p>
        <p class="text-sm text-slate-600">Código de convite para novos comerciantes: <strong class="tracking-widest">{{ overview[m.organization_id].invite_code }}</strong></p>

        <form class="space-y-2 border-t border-slate-100 pt-3" @submit.prevent="send(m.organization_id)">
          <h3 class="font-semibold">Enviar comunicado a todos</h3>
          <input v-model="announce.title" required maxlength="120" class="field" placeholder="Título" aria-label="Título" />
          <textarea v-model="announce.body" required maxlength="600" rows="3" class="field" placeholder="Mensagem" aria-label="Mensagem"></textarea>
          <button type="submit" class="btn-primary">Enviar comunicado</button>
        </form>
      </template>
    </section>
  </div>
</template>
