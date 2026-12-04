<script setup>
import { RouterLink } from 'vue-router'
import { Sparkles } from '@lucide/vue'

defineProps({ title: { type: String, default: 'Recurso do plano Pro' }, message: { type: String, default: '' } })
</script>

<template>
  <section class="rounded-2xl border border-amber-300 bg-amber-50 p-5">
    <p class="flex items-center gap-2 font-display text-lg font-bold text-amber-900">
      <Sparkles class="size-5" aria-hidden="true" /> {{ title }}
    </p>
    <p v-if="message" class="mt-1 text-amber-900">{{ message }}</p>
    <slot />
    <RouterLink to="/plano" class="btn-primary mt-4">Conhecer o plano Pro</RouterLink>
  </section>
</template>
