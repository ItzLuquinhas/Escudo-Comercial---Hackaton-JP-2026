<script setup>
import { reactive, ref } from 'vue'
import { RouterLink, useRouter } from 'vue-router'
import AuthLayout from '../components/AuthLayout.vue'
import { useAuthStore } from '../stores/auth'
import { errorMessage } from '../api'

const auth = useAuthStore()
const router = useRouter()
const form = reactive({ full_name: '', email: '', password: '', accept_terms: false })
const error = ref('')
const busy = ref(false)

async function submit() {
  error.value = ''
  busy.value = true
  try {
    await auth.register({ ...form })
    router.replace({ name: 'perfil' })
  } catch (e) {
    error.value = errorMessage(e)
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <AuthLayout>
    <h1 class="font-display text-2xl font-bold">Criar conta</h1>
    <form class="mt-5 space-y-4" @submit.prevent="submit">
      <div>
        <label class="label" for="name">Seu nome</label>
        <input id="name" v-model="form.full_name" type="text" autocomplete="name" required maxlength="120" class="field" />
      </div>
      <div>
        <label class="label" for="email">E-mail</label>
        <input id="email" v-model="form.email" type="email" autocomplete="email" required class="field" />
      </div>
      <div>
        <label class="label" for="password">Senha</label>
        <input id="password" v-model="form.password" type="password" autocomplete="new-password" required minlength="10" class="field" />
        <p class="mt-1 text-xs text-slate-500">Use pelo menos 10 caracteres. Evite senhas comuns.</p>
      </div>
      <label class="flex items-start gap-3 text-sm text-slate-700">
        <input v-model="form.accept_terms" type="checkbox" required class="mt-0.5 size-5 shrink-0 accent-shield-800" />
        <span>Li e aceito os termos de uso e a política de privacidade.</span>
      </label>
      <p v-if="error" role="alert" class="rounded-lg bg-rose-50 p-3 text-sm text-rose-800">{{ error }}</p>
      <button type="submit" class="btn-primary w-full" :disabled="busy">{{ busy ? 'Criando…' : 'Criar conta' }}</button>
    </form>
    <p class="mt-5 text-center text-sm text-slate-600">
      Já tem conta?
      <RouterLink to="/entrar" class="font-semibold text-shield-800 underline">Entrar</RouterLink>
    </p>
  </AuthLayout>
</template>
