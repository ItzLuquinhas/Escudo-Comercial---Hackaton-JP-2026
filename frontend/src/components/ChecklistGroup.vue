<script setup>
defineProps({
  title: { type: String, required: true },
  hint: { type: String, default: '' },
  items: { type: Array, required: true },
})
defineEmits(['toggle'])
</script>

<template>
  <section class="space-y-3">
    <div>
      <h2 class="font-display text-lg font-bold">{{ title }}</h2>
      <p v-if="hint" class="text-sm text-slate-600">{{ hint }}</p>
    </div>
    <p v-if="!items.length" class="text-sm text-slate-500">Nenhum passo nesta etapa.</p>
    <ul v-else class="space-y-2">
      <li v-for="item in items" :key="item.id">
        <label
          class="flex cursor-pointer items-start gap-3 rounded-xl border p-4"
          :class="item.done ? 'border-emerald-300 bg-emerald-50' : 'border-slate-200 bg-white'"
        >
          <input
            type="checkbox"
            class="mt-1 size-5 shrink-0 accent-shield-800"
            :checked="item.done"
            @change="$emit('toggle', item)"
          />
          <span>
            <span class="block font-semibold" :class="item.done && 'text-slate-500 line-through'">{{ item.title }}</span>
            <span class="mt-0.5 block text-sm text-slate-600">{{ item.description }}</span>
          </span>
        </label>
      </li>
    </ul>
  </section>
</template>
