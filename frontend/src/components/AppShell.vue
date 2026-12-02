<script setup>
import { RouterLink, RouterView, useRouter } from 'vue-router'
import { LogOut, PhoneCall, ShieldAlert, Store } from '@lucide/vue'
import { useAuthStore } from '../stores/auth'
import { useBusinessStore } from '../stores/business'
import { useRiskStore } from '../stores/risk'

const auth = useAuthStore()
const biz = useBusinessStore()
const risk = useRiskStore()
const router = useRouter()

const links = [
  { to: '/', label: 'Início', icon: ShieldAlert },
  { to: '/emergencia', label: 'Emergência', icon: PhoneCall },
  { to: '/perfil', label: 'Meu negócio', icon: Store },
]

async function logout() {
  risk.stop()
  await auth.logout()
  biz.reset()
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
          v-for="l in links" :key="l.to" :to="l.to"
          class="flex items-center gap-3 rounded-xl px-3 py-2.5 text-emerald-100 hover:bg-white/10"
          exact-active-class="bg-white/15 font-semibold text-white"
        >
          <component :is="l.icon" class="size-5" aria-hidden="true" />
          {{ l.label }}
        </RouterLink>
      </nav>
      <button class="flex items-center gap-3 rounded-xl px-3 py-2.5 text-left text-emerald-100 hover:bg-white/10" @click="logout">
        <LogOut class="size-5" aria-hidden="true" /> Sair
      </button>
    </aside>

    <div class="flex min-w-0 flex-1 flex-col">
      <header class="bg-shield-900 px-5 py-4 text-white">
        <div class="mx-auto flex max-w-3xl items-center justify-between gap-3">
          <div class="min-w-0">
            <p class="truncate font-display text-lg font-bold">{{ biz.business?.name ?? 'Escudo Comercial' }}</p>
            <p v-if="biz.business" class="truncate text-sm text-emerald-100">
              {{ biz.business.street }}, {{ biz.business.city }}/{{ biz.business.state }}
            </p>
          </div>
          <button class="btn-light md:hidden" @click="logout" aria-label="Sair da conta">
            <LogOut class="size-4" aria-hidden="true" /> Sair
          </button>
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
    <nav class="fixed inset-x-0 bottom-0 grid grid-cols-3 border-t border-slate-200 bg-white md:hidden" aria-label="Principal">
      <RouterLink
        v-for="l in links" :key="l.to" :to="l.to"
        class="flex flex-col items-center gap-1 py-2.5 text-xs text-slate-500"
        exact-active-class="font-bold text-shield-800"
      >
        <component :is="l.icon" class="size-6" aria-hidden="true" />
        {{ l.label }}
      </RouterLink>
    </nav>
  </div>
</template>
