import { createApp } from 'vue'
import { createPinia } from 'pinia'
import '@fontsource-variable/inter'
import '@fontsource-variable/plus-jakarta-sans'
import './style.css'
import App from './App.vue'
import router from './router'

createApp(App).use(createPinia()).use(router).mount('#app')

// O service worker (offline + notificações push) só é ativado na versão de produção.
if ('serviceWorker' in navigator && import.meta.env.PROD && import.meta.env.VITE_NATIVE !== 'true') {
  window.addEventListener('load', () => navigator.serviceWorker.register('/sw.js').catch(() => {}))
}
