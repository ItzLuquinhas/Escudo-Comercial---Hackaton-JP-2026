<script setup>
import { ShieldAlert } from '@lucide/vue'
</script>

<template>
  <main class="flex min-h-screen items-center justify-center bg-shield-950 p-4 text-white">
    <div class="w-full max-w-md">
      <div class="mb-6 flex items-center gap-3">
        <div class="grid size-12 place-items-center rounded-xl bg-white/10">
          <ShieldAlert class="size-7 text-amber-300" aria-hidden="true" />
        </div>
        <div>
          <p class="font-display text-xl font-extrabold leading-none">Escudo Comercial</p>
          <p class="mt-1 text-sm text-emerald-200">Prepare seu negócio antes da tempestade</p>
        </div>
      </div>
      <div class="rounded-2xl bg-white p-6 text-slate-900 shadow-xl">
        <slot />
      </div>
    </div>
  </main>
</template>
