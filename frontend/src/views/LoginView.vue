<script setup>
import { ref } from 'vue'
import { RouterLink, useRouter } from 'vue-router'
import AuthLayout from '../components/AuthLayout.vue'
import { useAuthStore } from '../stores/auth'
import { ApiError, errorMessage } from '../api'

const auth = useAuthStore()
const router = useRouter()
const email = ref('')
const password = ref('')
const otp = ref('')
const needOtp = ref(false)
const error = ref('')
const busy = ref(false)

async function submit() {
  error.value = ''
  busy.value = true
  try {
    await auth.login(email.value, password.value, otp.value)
    router.replace({ name: 'inicio' })
  } catch (e) {
    if (e instanceof ApiError && e.data?.code === 'otp_required') {
      needOtp.value = true
    } else {
      error.value = errorMessage(e)
    }
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <AuthLayout>
    <h1 class="font-display text-2xl font-bold">Entrar</h1>
    <form class="mt-5 space-y-4" @submit.prevent="submit">
      <div>
        <label class="label" for="email">E-mail</label>
        <input id="email" v-model="email" type="email" autocomplete="email" required class="field" :readonly="needOtp" />
      </div>
      <div>
        <label class="label" for="password">Senha</label>
        <input id="password" v-model="password" type="password" autocomplete="current-password" required class="field" :readonly="needOtp" />
      </div>
      <div v-if="needOtp">
        <label class="label" for="otp">Código do aplicativo autenticador</label>
        <input id="otp" v-model="otp" inputmode="numeric" autocomplete="one-time-code" maxlength="6" required autofocus class="field tracking-widest" />
        <p class="mt-1 text-xs text-slate-500">Abra o aplicativo autenticador e digite os 6 números.</p>
      </div>
      <p v-if="error" role="alert" class="rounded-lg bg-rose-50 p-3 text-sm text-rose-800">{{ error }}</p>
      <button type="submit" class="btn-primary w-full" :disabled="busy">{{ busy ? 'Entrando…' : needOtp ? 'Confirmar código' : 'Entrar' }}</button>
    </form>
    <p class="mt-5 text-center text-sm text-slate-600">
      Ainda não tem conta?
      <RouterLink to="/cadastro" class="font-semibold text-shield-800 underline">Criar conta</RouterLink>
    </p>
  </AuthLayout>
</template>
