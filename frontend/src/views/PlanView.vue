<script setup>
import { onMounted, ref } from 'vue'
import { Check } from '@lucide/vue'
import { usePlanStore } from '../stores/plan'
import { errorMessage } from '../api'

const plan = usePlanStore()
const error = ref('')
const busy = ref(false)

onMounted(() => plan.load().catch((e) => (error.value = errorMessage(e))))

async function run(fn) {
  error.value = ''
  busy.value = true
  try { await fn() } catch (e) { error.value = errorMessage(e) } finally { busy.value = false }
}

const rows = [
  { label: 'Perfil de vulnerabilidade e plano de ação (checklist)', free: true, pro: true },
  { label: 'Alertas básicos de chuva e vento com contagem regressiva', free: true, pro: true },
  { label: 'Registro fotográfico preventivo e laudo em PDF', free: 'até 10 fotos', pro: 'ilimitado' },
  { label: 'Modo Apagão e rede de geradores e câmaras frias', free: false, pro: true },
  { label: 'Mais de um endereço', free: '1 endereço', pro: 'até 5' },
  { label: 'Alertas ajustados ao tipo de negócio', free: false, pro: true },
  { label: 'Envio do dossiê a seguradoras e crédito', free: true, pro: true },
]
const fmtDate = (v) => (v ? new Date(v).toLocaleDateString('pt-BR') : '')
</script>

<template>
  <div class="space-y-6">
    <div>
      <h1 class="font-display text-2xl font-bold">Plano</h1>
      <p v-if="plan.data" class="mt-1 text-slate-600">
        Seu plano: <strong>{{ plan.isPro ? 'Pro' : 'Gratuito' }}</strong>
        <span v-if="plan.isPro"> (válido até {{ fmtDate(plan.data.period_end) }}{{ plan.data.status === 'canceled' ? ', sem renovação' : '' }})</span>
      </p>
    </div>

    <p v-if="error" role="alert" class="rounded-lg bg-rose-50 p-3 text-sm text-rose-800">{{ error }}</p>

    <div class="overflow-x-auto rounded-2xl border border-slate-200 bg-white">
      <table class="w-full min-w-[30rem] text-left text-sm">
        <thead class="bg-slate-50 text-slate-600">
          <tr><th class="p-3">Recurso</th><th class="p-3">Gratuito</th><th class="p-3">Pro</th></tr>
        </thead>
        <tbody>
          <tr v-for="r in rows" :key="r.label" class="border-t border-slate-100">
            <td class="p-3">{{ r.label }}</td>
            <td v-for="col in ['free', 'pro']" :key="col" class="p-3">
              <Check v-if="r[col] === true" class="size-5 text-emerald-600" aria-label="Incluído" />
              <span v-else-if="r[col] === false" class="text-slate-400" aria-label="Não incluído">Não</span>
              <span v-else>{{ r[col] }}</span>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <section v-if="plan.data" class="card space-y-3">
      <p class="font-display text-2xl font-extrabold">R$ {{ plan.data.price_brl }} <span class="text-base font-normal text-slate-600">por mês (valor de referência da proposta)</span></p>
      <template v-if="!plan.isPro || plan.data.status === 'canceled'">
        <button class="btn-primary w-full" :disabled="busy" @click="run(plan.checkout)">
          {{ plan.data.provider === 'sandbox' ? 'Assinar o Pro (ambiente de teste, sem cobrança)' : 'Assinar o Pro' }}
        </button>
        <p v-if="plan.data.provider === 'sandbox'" class="text-xs text-slate-500">Nesta versão de demonstração o pagamento é simulado. A cobrança real depende de um gateway de pagamento, que entra na etapa de lançamento.</p>
      </template>
      <button v-else class="btn-secondary w-full" :disabled="busy" @click="run(plan.cancel)">Cancelar renovação</button>
      <p class="text-sm text-slate-600">
        Uso atual: {{ plan.data.usage.businesses }} de {{ plan.data.limits.max_businesses }} endereço(s) · {{ plan.data.usage.evidence }} foto(s){{ plan.data.limits.max_evidence ? ` de ${plan.data.limits.max_evidence}` : '' }}.
      </p>
    </section>
  </div>
</template>
