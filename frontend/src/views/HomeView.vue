<script setup>
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { RouterLink } from 'vue-router'
import { CloudRainWind, MessageCircle, ShieldCheck, ZapOff } from '@lucide/vue'
import ChecklistGroup from '../components/ChecklistGroup.vue'
import { useBusinessStore } from '../stores/business'
import { usePlanStore } from '../stores/plan'
import { useRiskStore } from '../stores/risk'
import { api, errorMessage } from '../api'

const biz = useBusinessStore()
const risk = useRiskStore()
const plan = usePlanStore()
const demoAvailable = import.meta.env.VITE_DEMO_MODE === 'true'
const toggleError = ref('')
const feedbackEvent = ref(null)

onMounted(async () => {
  risk.start(biz.business.id)
  try { feedbackEvent.value = (await api.get('/notifications/pending-feedback/')).event } catch { /* opcional */ }
})
onUnmounted(() => risk.stop())
watch(() => biz.business?.id, (id) => id && risk.start(id))

const pad = (n) => String(n).padStart(2, '0')
const level = computed(() => risk.data?.level ?? 'none')

const cardClass = computed(() => {
  if (risk.error) return 'bg-slate-700'
  if (level.value === 'severe') return 'bg-slate-850 ring-2 ring-rose-500'
  if (level.value === 'attention') return 'bg-slate-850 ring-2 ring-amber-400'
  return 'bg-shield-900'
})
const levelLabel = computed(() =>
  level.value === 'severe' ? 'Risco severo na sua região' : 'Atenção: tempo instável previsto',
)
const warningText = computed(() => {
  const names = (risk.data?.hazards ?? []).map((h) => (h === 'chuva' ? 'da chuva forte' : 'do vento forte'))
  return names.length ? names.join(' e ') : 'do evento'
})
const arriveVerb = computed(() => ((risk.data?.hazards ?? []).length > 1 ? 'chegarem' : 'chegar'))
const timeText = computed(() => {
  const p = risk.parts
  if (!p) return ''
  return p.h > 0 ? `${p.h}h ${pad(p.m)}min` : `${p.m}min ${pad(p.s)}s`
})
const scopeText = { city: 'para a sua cidade', state: 'para o seu estado' }

async function onToggle(item) {
  toggleError.value = ''
  try {
    await biz.toggle(item)
  } catch (e) {
    toggleError.value = errorMessage(e)
  }
}

// Avisar a equipe pelo WhatsApp: abre o app com a mensagem pronta (sem precisar de integração paga).
function shareWhatsApp() {
  const steps = biz.nextSteps.map((s, i) => `${i + 1}) ${s.title}`).join('\n')
  const when = risk.parts && risk.msLeft > 0 ? `em cerca de ${timeText.value}` : 'nas próximas horas'
  const text = `Escudo Comercial: risco de temporal ${when} em ${biz.business.name}. Façam agora:\n${steps}\n\n` +
    'Em risco de vida: 193 (Bombeiros) ou 199 (Defesa Civil).'
  window.open('https://wa.me/?text=' + encodeURIComponent(text), '_blank', 'noopener')
}

async function answerFeedback(enough) {
  const id = feedbackEvent.value.id
  feedbackEvent.value = null
  try { await api.post(`/notifications/events/${id}/feedback/`, { enough_weather_app: enough }) } catch { /* opcional */ }
}
</script>

<template>
  <div class="space-y-6">
    <!-- Risco e contagem regressiva -->
    <section class="rounded-2xl p-5 text-white" :class="cardClass" aria-live="polite">
      <p v-if="risk.loading && !risk.data && !risk.error">Consultando a previsão para o seu endereço…</p>

      <div v-else-if="risk.error">
        <p class="font-display text-lg font-bold">Não foi possível avaliar o risco agora</p>
        <p class="mt-1 text-slate-200">{{ risk.error }}</p>
        <div class="mt-3 flex flex-wrap gap-2">
          <button class="btn-light" @click="risk.refresh()">Tentar de novo</button>
          <RouterLink v-if="risk.errorCode === 'no_location'" to="/perfil" class="btn-light">Definir localização</RouterLink>
        </div>
      </div>

      <div v-else-if="risk.data">
        <div v-if="level === 'none'">
          <p class="flex items-center gap-2 font-display text-xl font-bold">
            <ShieldCheck class="size-6 text-emerald-300" aria-hidden="true" /> Sem risco severo nas próximas 24 horas
          </p>
          <p class="mt-2 text-emerald-100">
            Maior previsão: {{ risk.data.max_rain_mm_h }} mm de chuva por hora e rajadas de {{ risk.data.max_gust_kmh }} km/h.
            Aproveite para revisar o plano abaixo.
          </p>
        </div>

        <div v-else>
          <p class="flex items-center gap-2 font-semibold">
            <CloudRainWind class="size-5" :class="level === 'severe' ? 'text-rose-300' : 'text-amber-300'" aria-hidden="true" />
            {{ levelLabel }}
          </p>

          <template v-if="risk.parts && risk.msLeft > 0">
            <div role="timer" class="mt-3 flex items-end justify-center gap-3 rounded-xl bg-black/30 py-3 font-display tabular-nums">
              <div class="text-center"><span class="text-4xl font-extrabold text-amber-300">{{ pad(risk.parts.h) }}</span><span class="block text-xs text-slate-300">horas</span></div>
              <span class="pb-5 text-2xl text-slate-400" aria-hidden="true">:</span>
              <div class="text-center"><span class="text-4xl font-extrabold text-amber-300">{{ pad(risk.parts.m) }}</span><span class="block text-xs text-slate-300">min</span></div>
              <span class="pb-5 text-2xl text-slate-400" aria-hidden="true">:</span>
              <div class="text-center"><span class="text-4xl font-extrabold text-white">{{ pad(risk.parts.s) }}</span><span class="block text-xs text-slate-300">seg</span></div>
            </div>
            <p class="mt-3">
              Você tem <strong class="text-amber-300">{{ timeText }}</strong> antes {{ warningText }} {{ arriveVerb }} a
              <strong>{{ biz.business?.street }}</strong>.
            </p>
          </template>
          <p v-else-if="risk.parts" class="mt-3 font-semibold">
            O evento pode estar atingindo a sua região agora. Cuide primeiro das pessoas.
          </p>
          <p v-else class="mt-3">Há um aviso ativo para a sua região, sem horário definido. Comece pelo plano de ação.</p>
        </div>

        <RouterLink v-if="risk.data.power_outage_risk" to="/apagao" class="mt-4 flex items-center gap-2 rounded-xl bg-amber-400 px-4 py-3 font-semibold text-slate-900">
          <ZapOff class="size-5" aria-hidden="true" /> Risco de queda de energia: abra o Modo Apagão
        </RouterLink>

        <ul v-if="risk.data.alerts.length" class="mt-4 space-y-1 border-t border-white/15 pt-3 text-sm text-slate-200">
          <li v-for="(a, i) in risk.data.alerts" :key="i">
            <strong>{{ a.source }}:</strong> {{ a.title }} ({{ scopeText[a.scope] }})
          </li>
        </ul>
        <p class="mt-3 text-xs text-slate-300">
          Fontes: {{ risk.data.sources.join(' e ') }}.
          {{ risk.data.personalized ? 'Alertas ajustados ao seu tipo de negócio.' : 'Alertas básicos.' }}
        </p>
      </div>

      <div v-if="demoAvailable" class="mt-4 flex flex-wrap gap-2 border-t border-white/15 pt-3">
        <button class="btn-light" :aria-pressed="!risk.simulate" @click="risk.setSimulation(false)">Previsão real</button>
        <button class="btn-light" :aria-pressed="risk.simulate" @click="risk.setSimulation(true)">Simular tempestade (demonstração)</button>
      </div>
    </section>

    <!-- Pergunta pós-evento (mede a hipótese do projeto) -->
    <section v-if="feedbackEvent" class="card border-shield-700">
      <p class="font-semibold">O alerta chegou antes do temporal. O aplicativo de clima comum já teria resolvido para você?</p>
      <div class="mt-3 flex flex-wrap gap-2">
        <button class="btn-secondary" @click="answerFeedback(true)">Sim, já bastaria</button>
        <button class="btn-primary" @click="answerFeedback(false)">Não, o Escudo ajudou mais</button>
      </div>
    </section>

    <!-- Os 3 passos mais importantes agora -->
    <section v-if="biz.nextSteps.length" class="rounded-2xl border-2 border-shield-800 bg-white p-4">
      <ChecklistGroup title="Faça já estes 3 passos" hint="Os mais importantes agora, com as pessoas em primeiro lugar."
                      :items="biz.nextSteps" @toggle="onToggle" />
      <button class="btn-secondary mt-4 w-full" @click="shareWhatsApp">
        <MessageCircle class="size-4" aria-hidden="true" /> Avisar a equipe pelo WhatsApp
      </button>
    </section>
    <section v-else class="card text-center">
      <ShieldCheck class="mx-auto size-8 text-emerald-600" aria-hidden="true" />
      <p class="mt-2 font-display text-lg font-bold">Plano de ação completo</p>
      <p class="text-slate-600">Você já concluiu todos os passos. Mantenha o registro preventivo em dia.</p>
    </section>

    <!-- Progresso -->
    <section class="card">
      <div class="flex items-center justify-between gap-3">
        <h2 class="font-display text-lg font-bold">Seu plano de ação completo</h2>
        <span class="text-sm font-semibold text-shield-800">{{ biz.doneCount }} de {{ biz.checklist.length }} feitos</span>
      </div>
      <div
        class="mt-3 h-3 overflow-hidden rounded-full bg-slate-100"
        role="progressbar" aria-label="Progresso do plano" aria-valuemin="0" aria-valuemax="100" :aria-valuenow="biz.progress"
      >
        <div class="h-full rounded-full bg-shield-800 transition-[width]" :style="{ width: biz.progress + '%' }"></div>
      </div>
      <p v-if="toggleError" role="alert" class="mt-3 rounded-lg bg-rose-50 p-3 text-sm text-rose-800">{{ toggleError }}</p>
    </section>

    <ChecklistGroup title="Primeiro, as pessoas" hint="Faça estes passos antes de qualquer outro."
                    :items="biz.people" @toggle="onToggle" />
    <ChecklistGroup title="Depois, estoque e equipamentos" hint="Adaptado ao seu ramo e aos itens que você cadastrou."
                    :items="biz.assets" @toggle="onToggle" />

    <RouterLink v-if="!plan.isPro && plan.data" to="/plano" class="block rounded-xl bg-amber-50 p-4 text-sm text-amber-900">
      Você está no plano gratuito. O <strong>Pro</strong> libera o Modo Apagão, fotos ilimitadas, mais endereços e alertas ajustados ao seu tipo de negócio.
    </RouterLink>

    <p class="rounded-xl bg-white p-4 text-sm text-slate-700">
      Risco imediato à vida? Ligue
      <a class="font-bold text-rose-700 underline" href="tel:193">193 (Bombeiros)</a> ou
      <a class="font-bold text-rose-700 underline" href="tel:199">199 (Defesa Civil)</a>.
    </p>
  </div>
</template>
