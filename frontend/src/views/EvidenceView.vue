<script setup>
import { computed, onBeforeUnmount, onMounted, reactive, ref } from 'vue'
import { Camera, Download, FileText, Send, Trash2 } from '@lucide/vue'
import AuthImage from '../components/AuthImage.vue'
import UpgradeNotice from '../components/UpgradeNotice.vue'
import { useBusinessStore } from '../stores/business'
import { api, errorMessage, isUpgrade } from '../api'

const biz = useBusinessStore()
const bid = computed(() => biz.business.id)

const data = ref({ items: [], total_value: '0', count: 0, limit: null, used: 0 })
const error = ref('')
const upgrade = ref('')
const busy = ref(false)

const form = reactive({ title: '', category: 'stock', estimated_value: '', note: '', withLocation: true })
const file = ref(null)
const preview = ref('')
const categories = [
  { value: 'stock', label: 'Estoque' }, { value: 'equipment', label: 'Equipamento' },
  { value: 'facility', label: 'Instalações' }, { value: 'documents', label: 'Documentos' }, { value: 'other', label: 'Outro' },
]

const money = (v) => Number(v).toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' })

async function load() {
  try { data.value = await api.get(`/evidence/?business=${bid.value}`) } catch (e) { error.value = errorMessage(e) }
}
onMounted(() => { load(); loadClaims() })
onBeforeUnmount(() => preview.value && URL.revokeObjectURL(preview.value))

function onFile(event) {
  const picked = event.target.files?.[0]
  error.value = ''
  if (!picked) return
  if (!picked.type.startsWith('image/')) { error.value = 'Escolha um arquivo de imagem.'; return }
  if (picked.size > 8 * 1024 * 1024) { error.value = 'A foto passa de 8 MB. Reduza o tamanho e tente de novo.'; return }
  file.value = picked
  if (preview.value) URL.revokeObjectURL(preview.value)
  preview.value = URL.createObjectURL(picked)
}

function position() {
  return new Promise((resolve) => {
    if (!form.withLocation || !navigator.geolocation) return resolve(null)
    navigator.geolocation.getCurrentPosition((p) => resolve(p.coords), () => resolve(null), { timeout: 8000 })
  })
}

async function upload() {
  error.value = upgrade.value = ''
  if (!file.value) { error.value = 'Escolha ou tire uma foto.'; return }
  busy.value = true
  try {
    const fd = new FormData()
    fd.append('image', file.value)
    fd.append('title', form.title)
    fd.append('category', form.category)
    fd.append('estimated_value', form.estimated_value || '0')
    fd.append('note', form.note)
    const coords = await position()
    if (coords) { fd.append('latitude', coords.latitude.toFixed(6)); fd.append('longitude', coords.longitude.toFixed(6)) }
    await api.post(`/evidence/?business=${bid.value}`, fd)
    Object.assign(form, { title: '', estimated_value: '', note: '' })
    file.value = null
    preview.value = ''
    await load()
  } catch (e) {
    if (isUpgrade(e)) upgrade.value = errorMessage(e)
    else error.value = errorMessage(e)
  } finally {
    busy.value = false
  }
}

async function remove(id) {
  try { await api.del(`/evidence/${id}/`); await load() } catch (e) { error.value = errorMessage(e) }
}

async function downloadReport() {
  error.value = ''
  try {
    const blob = await api.blob(`/evidence/report/?business=${bid.value}`)
    const a = document.createElement('a')
    a.href = URL.createObjectURL(blob)
    a.download = 'laudo-escudo-comercial.pdf'
    a.click()
    URL.revokeObjectURL(a.href)
  } catch (e) { error.value = errorMessage(e) }
}

// ----- Envio a seguradoras e instituições de crédito -----
const claims = ref([])
const showClaim = ref(false)
const claimKind = ref('insurer')
const partners = ref([])
const claim = reactive({ partner: null, consent: false, note: '' })
const claimMsg = ref('')

async function loadClaims() {
  try { claims.value = await api.get('/claims/') } catch { /* opcional */ }
}
async function loadPartners() {
  claim.partner = null
  try { partners.value = await api.get(`/directory/partners/?kind=${claimKind.value}`) } catch (e) { error.value = errorMessage(e) }
}
async function openClaim() {
  showClaim.value = !showClaim.value
  if (showClaim.value) await loadPartners()
}
async function sendClaim() {
  error.value = claimMsg.value = ''
  busy.value = true
  try {
    const sent = await api.post('/claims/', { business: bid.value, partner: claim.partner, consent: claim.consent, note: claim.note })
    claimMsg.value = `Dossiê enviado. Protocolo ${sent.protocol}.`
    claim.consent = false
    claim.note = ''
    await loadClaims()
  } catch (e) { error.value = errorMessage(e) } finally { busy.value = false }
}
</script>

<template>
  <div class="space-y-6">
    <div>
      <h1 class="font-display text-2xl font-bold">Registro preventivo</h1>
      <p class="mt-1 text-slate-600">Fotografe o estoque e os equipamentos antes da chuva. Isso facilita provar perdas para seguro, crédito emergencial ou apoio local.</p>
    </div>

    <p v-if="error" role="alert" class="rounded-lg bg-rose-50 p-3 text-sm text-rose-800">{{ error }}</p>
    <UpgradeNotice v-if="upgrade" title="Limite de fotos do plano gratuito" :message="upgrade" />

    <!-- Novo registro -->
    <form class="card space-y-4" @submit.prevent="upload">
      <h2 class="font-display text-lg font-bold">Nova foto</h2>
      <p v-if="data.limit" class="text-sm text-slate-600">Você usou {{ data.used }} de {{ data.limit }} fotos do plano gratuito.</p>
      <label class="flex cursor-pointer flex-col items-center justify-center gap-2 rounded-xl border-2 border-dashed border-slate-300 p-5 text-center text-slate-600 hover:bg-slate-50">
        <img v-if="preview" :src="preview" alt="Pré-visualização da foto" class="max-h-48 rounded-lg" />
        <Camera v-else class="size-8" aria-hidden="true" />
        <span class="text-sm font-semibold">{{ file ? 'Trocar foto' : 'Tirar ou escolher foto' }}</span>
        <input type="file" accept="image/*" capture="environment" class="sr-only" @change="onFile" />
      </label>
      <div class="grid grid-cols-2 gap-3">
        <div class="col-span-2">
          <label class="label" for="ev-title">O que é</label>
          <input id="ev-title" v-model="form.title" required maxlength="120" class="field" placeholder="Prateleira de bebidas" />
        </div>
        <div>
          <label class="label" for="ev-cat">Categoria</label>
          <select id="ev-cat" v-model="form.category" class="field"><option v-for="c in categories" :key="c.value" :value="c.value">{{ c.label }}</option></select>
        </div>
        <div>
          <label class="label" for="ev-val">Valor estimado (R$)</label>
          <input id="ev-val" v-model="form.estimated_value" inputmode="decimal" class="field" placeholder="1500,00" />
        </div>
        <div class="col-span-2">
          <label class="label" for="ev-note">Observação (opcional)</label>
          <input id="ev-note" v-model="form.note" maxlength="300" class="field" />
        </div>
      </div>
      <label class="flex items-center gap-3 text-sm text-slate-700">
        <input v-model="form.withLocation" type="checkbox" class="size-5 accent-shield-800" /> Registrar a localização do aparelho nesta foto
      </label>
      <button type="submit" class="btn-primary w-full" :disabled="busy">{{ busy ? 'Enviando…' : 'Guardar registro' }}</button>
    </form>

    <!-- Lista -->
    <section class="space-y-3">
      <div class="flex flex-wrap items-center justify-between gap-2">
        <h2 class="font-display text-lg font-bold">{{ data.count }} {{ data.count === 1 ? 'item' : 'itens' }} · {{ money(data.total_value) }}</h2>
        <div class="flex flex-wrap gap-2">
          <button class="btn-secondary" :disabled="!data.count" @click="downloadReport"><Download class="size-4" aria-hidden="true" /> Laudo em PDF</button>
          <button class="btn-primary" :disabled="!data.count" @click="openClaim"><Send class="size-4" aria-hidden="true" /> Enviar a seguradora ou crédito</button>
        </div>
      </div>
      <p v-if="!data.count" class="text-slate-500">Nenhuma foto ainda. Comece pelo estoque mais caro.</p>
      <ul class="grid grid-cols-1 gap-3 sm:grid-cols-2">
        <li v-for="e in data.items" :key="e.id" class="card overflow-hidden !p-0">
          <div class="aspect-video"><AuthImage :src="`/evidence/${e.id}/file/?thumb=1&business=${bid}`" :alt="e.title" /></div>
          <div class="space-y-1 p-3">
            <p class="font-semibold">{{ e.title }}</p>
            <p class="text-sm text-slate-600">{{ e.category_label }} · {{ money(e.estimated_value) }}</p>
            <p class="text-xs text-slate-500">{{ new Date(e.created_at).toLocaleString('pt-BR') }}</p>
            <p class="break-all text-[11px] text-slate-400">SHA-256 {{ e.sha256.slice(0, 16) }}…</p>
            <button class="flex items-center gap-1 text-sm text-slate-500 underline" @click="remove(e.id)"><Trash2 class="size-4" aria-hidden="true" /> Excluir</button>
          </div>
        </li>
      </ul>
    </section>

    <!-- Envio ao parceiro -->
    <section v-if="showClaim" class="card space-y-4">
      <h2 class="font-display text-lg font-bold">Enviar o laudo a um parceiro</h2>
      <div class="flex gap-2" role="radiogroup">
        <button type="button" role="radio" :aria-checked="claimKind === 'insurer'" class="btn-secondary" :class="claimKind === 'insurer' && '!bg-shield-100'" @click="claimKind = 'insurer'; loadPartners()">Seguradoras</button>
        <button type="button" role="radio" :aria-checked="claimKind === 'credit'" class="btn-secondary" :class="claimKind === 'credit' && '!bg-shield-100'" @click="claimKind = 'credit'; loadPartners()">Crédito emergencial</button>
      </div>
      <p v-if="!partners.length" class="text-sm text-slate-500">Nenhum parceiro disponível neste momento.</p>
      <ul class="space-y-2">
        <li v-for="p in partners" :key="p.id">
          <label class="flex cursor-pointer items-start gap-3 rounded-xl border border-slate-200 p-3" :class="claim.partner === p.id && 'border-shield-800 bg-shield-50'">
            <input v-model="claim.partner" type="radio" name="partner" :value="p.id" class="mt-1 size-5 accent-shield-800" />
            <span>
              <span class="block font-semibold">{{ p.name }}
                <span v-if="p.featured" class="ml-1 rounded bg-amber-100 px-1.5 py-0.5 text-xs font-bold text-amber-900">Destaque (patrocinado)</span>
                <span v-if="p.demo" class="ml-1 rounded bg-slate-100 px-1.5 py-0.5 text-xs font-bold text-slate-600">Demonstração</span>
              </span>
              <span class="block text-sm text-slate-600">{{ p.description }}</span>
            </span>
          </label>
        </li>
      </ul>
      <div>
        <label class="label" for="claim-note">Mensagem ao parceiro (opcional)</label>
        <textarea id="claim-note" v-model="claim.note" maxlength="500" rows="3" class="field"></textarea>
      </div>
      <label class="flex items-start gap-3 text-sm text-slate-700">
        <input v-model="claim.consent" type="checkbox" class="mt-0.5 size-5 shrink-0 accent-shield-800" />
        <span>Autorizo compartilhar com o parceiro escolhido o meu nome, e-mail, os dados do estabelecimento e o laudo com as fotos. O link do laudo vale por 72 horas e cada acesso fica registrado.</span>
      </label>
      <p v-if="claimMsg" role="status" class="rounded-lg bg-emerald-50 p-3 text-sm text-emerald-900">{{ claimMsg }}</p>
      <button class="btn-primary w-full" :disabled="busy || !claim.partner || !claim.consent" @click="sendClaim">Enviar dossiê</button>
    </section>

    <section v-if="claims.length" class="card">
      <h2 class="flex items-center gap-2 font-display text-lg font-bold"><FileText class="size-5" aria-hidden="true" /> Envios anteriores</h2>
      <ul class="mt-3 divide-y divide-slate-100 text-sm">
        <li v-for="c in claims" :key="c.id" class="py-2">
          <p class="font-semibold">{{ c.partner }} · {{ c.kind_label }}</p>
          <p class="text-slate-600">{{ new Date(c.created_at).toLocaleString('pt-BR') }} · protocolo {{ c.protocol || 'n/d' }} · {{ c.status === 'sent' ? 'enviado' : 'falhou' }} · {{ c.access_count }} acesso(s) ao laudo</p>
        </li>
      </ul>
    </section>
  </div>
</template>
