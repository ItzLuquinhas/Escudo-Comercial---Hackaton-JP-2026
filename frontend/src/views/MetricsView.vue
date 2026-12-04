<script setup>
import { computed, onMounted, ref } from 'vue'
import { api, errorMessage } from '../api'

const data = ref(null)
const error = ref('')
const days = ref(30)

async function load() {
  error.value = ''
  try { data.value = await api.get(`/notifications/metrics/hypothesis/?days=${days.value}`) } catch (e) { error.value = errorMessage(e) }
}
onMounted(load)

const pct = (v) => (v === null || v === undefined ? '—' : `${Math.round(v * 100)}%`)
const cards = computed(() => !data.value ? [] : [
  { label: 'Alertas enviados', value: data.value.alerts_sent },
  { label: 'Leram o alerta (abriram o app)', value: pct(data.value.opened_rate), hint: `Desistir se menos de ${pct(data.value.discard_below)}` },
  { label: 'Fizeram os 3 passos antes da tempestade', value: pct(data.value.adherence_all_steps), hint: `Meta: ${pct(data.value.target)}` },
  { label: 'Fizeram ao menos 1 passo', value: pct(data.value.adherence_at_least_one) },
  { label: 'Disseram que o app de clima já bastava', value: pct(data.value.said_weather_app_enough), hint: `${data.value.feedback_answered} respostas` },
])
</script>

<template>
  <div class="space-y-6">
    <div>
      <h1 class="font-display text-2xl font-bold">Métricas da hipótese</h1>
      <p class="mt-1 text-slate-600">Se enviarmos alertas com 3 passos práticos, pelo menos 70% dos lojistas executam as ações antes da tempestade.</p>
    </div>
    <label class="flex items-center gap-2 text-sm">Período:
      <select v-model.number="days" class="field !w-auto" @change="load"><option :value="7">7 dias</option><option :value="30">30 dias</option><option :value="90">90 dias</option></select>
    </label>
    <p v-if="error" role="alert" class="rounded-lg bg-rose-50 p-3 text-sm text-rose-800">{{ error }}</p>
    <template v-if="data">
      <p class="rounded-xl bg-shield-50 p-4 font-semibold text-shield-900">{{ data.verdict }}</p>
      <dl class="grid grid-cols-1 gap-3 sm:grid-cols-2">
        <div v-for="c in cards" :key="c.label" class="card !p-4">
          <dt class="text-sm text-slate-600">{{ c.label }}</dt>
          <dd class="font-display text-3xl font-extrabold">{{ c.value }}</dd>
          <p v-if="c.hint" class="text-xs text-slate-500">{{ c.hint }}</p>
        </div>
      </dl>
      <p class="text-xs text-slate-500">Considera só alertas cuja hora prevista já passou. Quem já tinha tudo pronto conta como aderente.</p>
    </template>
  </div>
</template>
