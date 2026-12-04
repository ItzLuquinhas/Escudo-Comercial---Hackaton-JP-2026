<script setup>
import { onMounted, reactive, ref } from 'vue'
import { RouterLink, useRouter } from 'vue-router'
import QRCode from 'qrcode'
import { Bell, Download, Sparkles, Store, Trash2, Users, Gauge } from '@lucide/vue'
import { useAuthStore } from '../stores/auth'
import { useBusinessStore } from '../stores/business'
import { api, clearOfflineCache, errorMessage } from '../api'
import { disablePush, enablePush, pushSupported } from '../push'

const auth = useAuthStore()
const biz = useBusinessStore()
const router = useRouter()

const error = ref('')
const message = ref('')
const prefs = ref(null)
const whatsapp = ref('')

async function loadPrefs() {
  prefs.value = await api.get('/notifications/prefs/')
  whatsapp.value = prefs.value.whatsapp_number
}
onMounted(() => loadPrefs().catch((e) => (error.value = errorMessage(e))))

async function savePrefs(patch) {
  error.value = message.value = ''
  try {
    prefs.value = await api.put('/notifications/prefs/', patch)
    whatsapp.value = prefs.value.whatsapp_number
    message.value = 'Preferências salvas.'
  } catch (e) {
    error.value = errorMessage(e)
    await loadPrefs()
  }
}
async function togglePush() {
  error.value = message.value = ''
  try {
    if (prefs.value.push_devices > 0) await disablePush()
    else await enablePush()
    await loadPrefs()
  } catch (e) {
    error.value = errorMessage(e)
  }
}

// ----- Segundo fator (2FA) -----
const twoFa = reactive({ secret: '', qr: '', code: '', password: '', disabling: false })
async function start2fa() {
  error.value = message.value = ''
  try {
    const data = await api.post('/auth/2fa/setup/')
    twoFa.secret = data.secret
    twoFa.qr = await QRCode.toDataURL(data.otpauth_uri, { margin: 1, width: 220 })
  } catch (e) { error.value = errorMessage(e) }
}
async function confirm2fa() {
  error.value = ''
  try {
    auth.user = await api.post('/auth/2fa/confirm/', { code: twoFa.code })
    Object.assign(twoFa, { secret: '', qr: '', code: '' })
    message.value = 'Verificação em duas etapas ativada.'
  } catch (e) { error.value = errorMessage(e) }
}
async function disable2fa() {
  error.value = ''
  try {
    auth.user = await api.post('/auth/2fa/disable/', { password: twoFa.password, code: twoFa.code })
    Object.assign(twoFa, { code: '', password: '', disabling: false })
    message.value = 'Verificação em duas etapas desativada.'
  } catch (e) { error.value = errorMessage(e) }
}

// ----- Privacidade (LGPD) -----
const confirmingDelete = ref(false)
const deletePassword = ref('')

async function exportData() {
  try {
    const data = await api.get('/auth/me/export/')
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' })
    const a = document.createElement('a')
    a.href = URL.createObjectURL(blob)
    a.download = 'meus-dados-escudo-comercial.json'
    a.click()
    URL.revokeObjectURL(a.href)
  } catch (e) { error.value = errorMessage(e) }
}
async function deleteAccount() {
  try {
    await api.del('/auth/me/', { password: deletePassword.value })
    biz.reset()
    auth.user = null
    clearOfflineCache()
    router.replace({ name: 'entrar' })
  } catch (e) { error.value = errorMessage(e) }
}

const links = [
  { to: '/avisos', label: 'Avisos', icon: Bell },
  { to: '/perfil', label: 'Meu negócio', icon: Store },
  { to: '/plano', label: 'Plano', icon: Sparkles },
  { to: '/rede', label: 'Minha rede', icon: Users },
]
</script>

<template>
  <div class="space-y-6">
    <div>
      <h1 class="font-display text-2xl font-bold">Conta</h1>
      <p class="mt-1 text-slate-600">{{ auth.user?.full_name }} ({{ auth.user?.email }})</p>
    </div>

    <nav class="grid grid-cols-2 gap-3 md:hidden" aria-label="Mais opções">
      <RouterLink v-for="l in links" :key="l.to" :to="l.to" class="card flex items-center gap-2 !p-4 font-semibold">
        <component :is="l.icon" class="size-5 text-shield-800" aria-hidden="true" /> {{ l.label }}
      </RouterLink>
      <RouterLink v-if="auth.user?.is_staff" to="/metricas" class="card flex items-center gap-2 !p-4 font-semibold">
        <Gauge class="size-5 text-shield-800" aria-hidden="true" /> Métricas
      </RouterLink>
    </nav>

    <p v-if="error" role="alert" class="rounded-lg bg-rose-50 p-3 text-sm text-rose-800">{{ error }}</p>
    <p v-if="message" role="status" class="rounded-lg bg-emerald-50 p-3 text-sm text-emerald-900">{{ message }}</p>

    <!-- Notificações -->
    <section v-if="prefs" class="card space-y-4">
      <h2 class="font-display text-lg font-bold">Como avisar você</h2>
      <label class="flex items-center justify-between gap-3">
        <span>Por e-mail</span>
        <input type="checkbox" class="size-5 accent-shield-800" :checked="prefs.email_enabled" @change="savePrefs({ email_enabled: $event.target.checked })" />
      </label>
      <div class="flex items-center justify-between gap-3">
        <span>No celular ou computador (notificação push)</span>
        <button v-if="pushSupported() && prefs.push_available" class="btn-secondary" @click="togglePush">
          {{ prefs.push_devices > 0 ? 'Desativar neste aparelho' : 'Ativar neste aparelho' }}
        </button>
        <span v-else class="text-sm text-slate-500">Indisponível neste ambiente</span>
      </div>
      <div class="space-y-2 border-t border-slate-100 pt-4">
        <label class="flex items-center justify-between gap-3">
          <span>Por WhatsApp</span>
          <input type="checkbox" class="size-5 accent-shield-800" :checked="prefs.whatsapp_enabled"
                 @change="savePrefs({ whatsapp_enabled: $event.target.checked, whatsapp_number: whatsapp })" />
        </label>
        <div class="flex gap-2">
          <input v-model="whatsapp" inputmode="tel" class="field" placeholder="(49) 99999-9999" aria-label="Número do WhatsApp" />
          <button class="btn-secondary" @click="savePrefs({ whatsapp_number: whatsapp })">Salvar</button>
        </div>
        <p class="text-xs text-slate-500">Ao ativar, você autoriza o envio de alertas climáticos para este número. Você pode desativar quando quiser.</p>
      </div>
    </section>

    <!-- Segurança -->
    <section class="card space-y-3">
      <h2 class="font-display text-lg font-bold">Verificação em duas etapas</h2>
      <template v-if="auth.user?.two_factor">
        <p class="text-slate-700">Ativa. Ao entrar, será pedido um código do aplicativo autenticador.</p>
        <button v-if="!twoFa.disabling" class="btn-secondary" @click="twoFa.disabling = true">Desativar</button>
        <div v-else class="space-y-2">
          <input v-model="twoFa.password" type="password" autocomplete="current-password" class="field" placeholder="Sua senha" aria-label="Senha" />
          <input v-model="twoFa.code" inputmode="numeric" maxlength="6" class="field" placeholder="Código de 6 dígitos" aria-label="Código" />
          <button class="btn-danger" @click="disable2fa">Confirmar desativação</button>
        </div>
      </template>
      <template v-else>
        <p class="text-slate-700">Proteja sua conta com um aplicativo autenticador (Google Authenticator, Microsoft Authenticator, Authy).</p>
        <button v-if="!twoFa.secret" class="btn-primary" @click="start2fa">Ativar</button>
        <div v-else class="space-y-3">
          <img :src="twoFa.qr" alt="QR Code para o aplicativo autenticador" class="mx-auto size-56 rounded-lg border" />
          <p class="break-all text-center text-sm text-slate-600">Ou digite a chave: <strong>{{ twoFa.secret }}</strong></p>
          <input v-model="twoFa.code" inputmode="numeric" maxlength="6" class="field" placeholder="Código de 6 dígitos" aria-label="Código" />
          <button class="btn-primary w-full" @click="confirm2fa">Confirmar e ativar</button>
        </div>
      </template>
    </section>

    <!-- Privacidade -->
    <section class="card space-y-3">
      <h2 class="font-display text-lg font-bold">Privacidade e seus dados</h2>
      <p class="text-sm text-slate-600">Você pode baixar uma cópia dos seus dados ou excluir a conta a qualquer momento.</p>
      <div class="flex flex-wrap gap-2">
        <button type="button" class="btn-secondary" @click="exportData"><Download class="size-4" aria-hidden="true" /> Baixar meus dados</button>
        <button type="button" class="btn-secondary" @click="confirmingDelete = !confirmingDelete"><Trash2 class="size-4" aria-hidden="true" /> Excluir minha conta</button>
      </div>
      <div v-if="confirmingDelete" class="space-y-3 rounded-xl bg-rose-50 p-4">
        <p class="text-sm text-rose-900">Isso apaga sua conta, seus estabelecimentos, fotos, laudos e o plano de ação. Não dá para desfazer. Digite sua senha para confirmar.</p>
        <input v-model="deletePassword" type="password" autocomplete="current-password" class="field" aria-label="Senha para confirmar a exclusão" />
        <button type="button" class="btn-danger" :disabled="!deletePassword" @click="deleteAccount">Excluir definitivamente</button>
      </div>
    </section>
  </div>
</template>
