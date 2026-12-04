<script setup>
import { onBeforeUnmount, onMounted, watch } from 'vue'
import { RouterLink, RouterView, useRouter } from 'vue-router'
import { Bell, Camera, Gauge, LogOut, Menu, PhoneCall, ShieldAlert, Sparkles, Store, User, Users, ZapOff } from '@lucide/vue'
import { useAuthStore } from '../stores/auth'
import { useBusinessStore } from '../stores/business'
import { useInboxStore } from '../stores/inbox'
import { usePlanStore } from '../stores/plan'
import { useRiskStore } from '../stores/risk'

const auth = useAuthStore()
const biz = useBusinessStore()
const inbox = useInboxStore()
const plan = usePlanStore()
const risk = useRiskStore()
const router = useRouter()

const sideLinks = [
  { to: '/', label: 'Início', icon: ShieldAlert },
  { to: '/apagao', label: 'Modo Apagão', icon: ZapOff },
  { to: '/registro', label: 'Registro preventivo', icon: Camera },
  { to: '/emergencia', label: 'Emergência', icon: PhoneCall },
  { to: '/avisos', label: 'Avisos', icon: Bell },
  { to: '/perfil', label: 'Meu negócio', icon: Store },
  { to: '/plano', label: 'Plano', icon: Sparkles },
  { to: '/rede', label: 'Minha rede', icon: Users },
  { to: '/conta', label: 'Conta', icon: User },
]
const bottomLinks = [
  { to: '/', label: 'Início', icon: ShieldAlert },
  { to: '/apagao', label: 'Apagão', icon: ZapOff },
  { to: '/registro', label: 'Registro', icon: Camera },
  { to: '/emergencia', label: 'Emergência', icon: PhoneCall },
  { to: '/conta', label: 'Mais', icon: Menu },
]
if (auth.user?.is_staff) sideLinks.push({ to: '/metricas', label: 'Métricas', icon: Gauge })

let timer = null
onMounted(() => {
  plan.load().catch(() => {})
  inbox.load()
  timer = setInterval(() => inbox.load(), 60_000)
})
onBeforeUnmount(() => clearInterval(timer))

// Trocar de estabelecimento recarrega o plano de ação e o risco.
watch(() => biz.business?.id, (id, old) => { if (old && id && id !== old) risk.start(id) })

async function switchBusiness(event) {
  await biz.select(Number(event.target.value))
}

async function logout() {
  risk.stop()
  await auth.logout()
  biz.reset()
  plan.reset()
  inbox.reset()
  router.replace({ name: 'entrar' })
}
</script>

<template>
  <div class="min-h-screen md:flex">
    <!-- Menu lateral (computador) -->
    <aside class="hidden w-64 shrink-0 flex-col gap-6 bg-shield-950 p-5 text-white md:flex">
      <div class="flex items-center gap-3">
        <ShieldAlert class="size-8 text-amber-300" aria-hidden="true" />
        <span class="font-display text-lg font-extrabold">Escudo Comercial</span>
      </div>
      <nav class="flex flex-1 flex-col gap-1" aria-label="Principal">
        <RouterLink
          v-for="l in sideLinks" :key="l.to" :to="l.to"
          class="flex items-center gap-3 rounded-xl px-3 py-2.5 text-emerald-100 hover:bg-white/10"
          exact-active-class="bg-white/15 font-semibold text-white"
        >
          <component :is="l.icon" class="size-5" aria-hidden="true" />
          {{ l.label }}
          <span v-if="l.to === '/avisos' && inbox.unread" class="ml-auto rounded-full bg-amber-400 px-2 text-xs font-bold text-slate-900">{{ inbox.unread }}</span>
        </RouterLink>
      </nav>
      <button class="flex items-center gap-3 rounded-xl px-3 py-2.5 text-left text-emerald-100 hover:bg-white/10" @click="logout">
        <LogOut class="size-5" aria-hidden="true" /> Sair
      </button>
    </aside>

    <div class="flex min-w-0 flex-1 flex-col">
      <header class="bg-shield-900 px-5 py-4 text-white">
        <div class="mx-auto flex max-w-3xl items-center justify-between gap-3">
          <div class="min-w-0 flex-1">
            <select
              v-if="biz.list.length > 1" :value="biz.business?.id" aria-label="Estabelecimento"
              class="w-full max-w-xs rounded-lg bg-white/10 px-2 py-1 font-display text-lg font-bold text-white"
              @change="switchBusiness"
            >
              <option v-for="b in biz.list" :key="b.id" :value="b.id" class="text-slate-900">{{ b.name }}</option>
            </select>
            <p v-else class="truncate font-display text-lg font-bold">{{ biz.business?.name ?? 'Escudo Comercial' }}</p>
            <p v-if="biz.business" class="truncate text-sm text-emerald-100">
              {{ biz.business.street }}, {{ biz.business.city }}/{{ biz.business.state }}
            </p>
          </div>
          <RouterLink to="/avisos" class="relative rounded-xl p-2 hover:bg-white/10" :aria-label="`Avisos, ${inbox.unread} não lidos`">
            <Bell class="size-6" aria-hidden="true" />
            <span v-if="inbox.unread" class="absolute -right-0.5 -top-0.5 min-w-5 rounded-full bg-amber-400 px-1 text-center text-xs font-bold text-slate-900">{{ inbox.unread }}</span>
          </RouterLink>
        </div>
      </header>

      <main class="mx-auto w-full max-w-3xl flex-1 p-4 pb-28 md:pb-8">
        <RouterView />
      </main>

      <footer class="px-4 pb-24 text-center text-xs text-slate-500 md:pb-6">
        <p>
          Dados meteorológicos:
          <a class="underline" href="https://open-meteo.com/" target="_blank" rel="noopener noreferrer">Weather data by Open-Meteo.com</a>
          e avisos do INMET. O app apoia a sua decisão e não substitui ordens da Defesa Civil.
        </p>
      </footer>
    </div>

    <!-- Menu inferior (celular) -->
    <nav class="fixed inset-x-0 bottom-0 grid grid-cols-5 border-t border-slate-200 bg-white pb-[env(safe-area-inset-bottom)] md:hidden" aria-label="Principal">
      <RouterLink
        v-for="l in bottomLinks" :key="l.to" :to="l.to"
        class="flex flex-col items-center gap-1 py-2.5 text-xs text-slate-500"
        exact-active-class="font-bold text-shield-800"
      >
        <component :is="l.icon" class="size-6" aria-hidden="true" />
        {{ l.label }}
      </RouterLink>
    </nav>
  </div>
</template>
