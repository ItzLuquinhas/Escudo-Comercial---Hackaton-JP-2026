<script setup>
import { PhoneCall } from '@lucide/vue'

const services = [
  { number: '193', name: 'Bombeiros', hint: 'Incêndio, alagamento com risco, pessoa presa, fio caído.' },
  { number: '199', name: 'Defesa Civil', hint: 'Risco de desastre, orientação sobre evacuação.' },
  { number: '192', name: 'SAMU', hint: 'Pessoa ferida ou passando mal.' },
  { number: '190', name: 'Polícia Militar', hint: 'Saque, ocorrência de segurança durante o evento.' },
]
</script>

<template>
  <div class="space-y-6">
    <div>
      <h1 class="font-display text-2xl font-bold">Emergência</h1>
      <p class="mt-1 text-slate-600">Toque para ligar. Em risco de vida, ligue primeiro e use o app depois.</p>
    </div>

    <ul class="space-y-3">
      <li v-for="s in services" :key="s.number">
        <a :href="`tel:${s.number}`" class="flex items-center gap-4 rounded-2xl bg-rose-700 p-4 text-white hover:bg-rose-800">
          <PhoneCall class="size-7 shrink-0" aria-hidden="true" />
          <span>
            <span class="block font-display text-xl font-extrabold">{{ s.number }} {{ s.name }}</span>
            <span class="block text-sm text-rose-100">{{ s.hint }}</span>
          </span>
        </a>
      </li>
    </ul>

    <section class="card space-y-2">
      <h2 class="font-display text-lg font-bold">O que dizer na ligação</h2>
      <ul class="list-disc space-y-1 pl-5 text-slate-700">
        <li>O endereço completo e um ponto de referência.</li>
        <li>O que está acontecendo e há quanto tempo.</li>
        <li>Quantas pessoas estão no local e se alguém está ferido.</li>
        <li>Seu nome e o telefone para retorno. Não desligue antes de a atendente dizer.</li>
      </ul>
    </section>

    <section class="card">
      <h2 class="font-display text-lg font-bold">Receba alertas da Defesa Civil</h2>
      <p class="mt-1 text-slate-700">
        Envie o CEP do seu negócio por SMS para <a class="font-bold underline" href="sms:40199">40199</a> para receber
        avisos preventivos da sua região.
      </p>
    </section>
  </div>
</template>
