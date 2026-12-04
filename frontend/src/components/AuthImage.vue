<script setup>
// Baixa a imagem com a credencial da sessão (as fotos não são públicas) e mostra em um <img>.
import { onBeforeUnmount, ref, watch } from 'vue'
import { api } from '../api'

const props = defineProps({ src: { type: String, required: true }, alt: { type: String, default: '' } })
const url = ref('')
const failed = ref(false)

async function load() {
  failed.value = false
  try {
    const blob = await api.blob(props.src)
    if (url.value) URL.revokeObjectURL(url.value)
    url.value = URL.createObjectURL(blob)
  } catch {
    failed.value = true
  }
}

watch(() => props.src, load, { immediate: true })
onBeforeUnmount(() => url.value && URL.revokeObjectURL(url.value))
</script>

<template>
  <img v-if="url" :src="url" :alt="alt" class="h-full w-full object-cover" loading="lazy" />
  <div v-else class="grid h-full w-full place-items-center bg-slate-100 text-xs text-slate-500">
    {{ failed ? 'Foto indisponível' : 'Carregando…' }}
  </div>
</template>
