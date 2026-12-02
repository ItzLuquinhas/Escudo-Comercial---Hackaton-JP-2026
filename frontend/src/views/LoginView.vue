<script setup>
import { ref } from 'vue'
import { RouterLink, useRouter } from 'vue-router'
import AuthLayout from '../components/AuthLayout.vue'
import { useAuthStore } from '../stores/auth'
import { errorMessage } from '../api'

const auth = useAuthStore()
const router = useRouter()
const email = ref('')
const password = ref('')
const error = ref('')
const busy = ref(false)

async function submit() {
  error.value = ''
  busy.value = true
  try {
    await auth.login(email.value, password.value)
    router.replace({ name: 'inicio' })
  } catch (e) {
    error.value = errorMessage(e)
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
        <input id="email" v-model="email" type="email" autocomplete="email" required class="field" />
      </div>
      <div>
        <label class="label" for="password">Senha</label>
        <input id="password" v-model="password" type="password" autocomplete="current-password" required class="field" />
      </div>
      <p v-if="error" role="alert" class="rounded-lg bg-rose-50 p-3 text-sm text-rose-800">{{ error }}</p>
      <button type="submit" class="btn-primary w-full" :disabled="busy">{{ busy ? 'Entrando…' : 'Entrar' }}</button>
    </form>
    <p class="mt-5 text-center text-sm text-slate-600">
      Ainda não tem conta?
      <RouterLink to="/cadastro" class="font-semibold text-shield-800 underline">Criar conta</RouterLink>
    </p>
  </AuthLayout>
</template>
