<script setup>
import { onMounted } from 'vue'
import { RouterLink } from 'vue-router'
import { useInboxStore } from '../stores/inbox'

const inbox = useInboxStore()
onMounted(() => inbox.load())
</script>

<template>
  <div class="space-y-4">
    <div class="flex flex-wrap items-center justify-between gap-2">
      <h1 class="font-display text-2xl font-bold">Avisos</h1>
      <button v-if="inbox.unread" class="btn-secondary" @click="inbox.markAll()">Marcar todos como lidos</button>
    </div>
    <p v-if="!inbox.items.length" class="text-slate-500">Nenhum aviso por enquanto. Alertas de tempo e comunicados da sua rede aparecem aqui.</p>
    <ul class="space-y-2">
      <li v-for="n in inbox.items" :key="n.id" class="rounded-xl border p-4" :class="n.read ? 'border-slate-200 bg-white' : 'border-amber-300 bg-amber-50'">
        <p class="font-semibold">{{ n.title }}</p>
        <p class="mt-1 whitespace-pre-line text-sm text-slate-700">{{ n.body }}</p>
        <div class="mt-2 flex flex-wrap items-center gap-3 text-xs text-slate-500">
          <span>{{ new Date(n.created_at).toLocaleString('pt-BR') }}</span>
          <RouterLink v-if="n.kind === 'alert'" to="/" class="font-semibold text-shield-800 underline">Abrir plano de ação</RouterLink>
          <button v-if="!n.read" class="underline" @click="inbox.markRead(n.id)">Marcar como lido</button>
        </div>
      </li>
    </ul>
  </div>
</template>
