import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from './stores/auth'
import { useBusinessStore } from './stores/business'

const routes = [
  { path: '/entrar', name: 'entrar', component: () => import('./views/LoginView.vue'), meta: { public: true } },
  { path: '/cadastro', name: 'cadastro', component: () => import('./views/RegisterView.vue'), meta: { public: true } },
  {
    path: '/',
    component: () => import('./components/AppShell.vue'),
    children: [
      { path: '', name: 'inicio', component: () => import('./views/HomeView.vue') },
      { path: 'emergencia', name: 'emergencia', component: () => import('./views/EmergencyView.vue') },
      { path: 'perfil', name: 'perfil', component: () => import('./views/ProfileView.vue') },
    ],
  },
  { path: '/:pathMatch(.*)*', redirect: '/' },
]

const router = createRouter({ history: createWebHistory(), routes })

router.beforeEach(async (to) => {
  const auth = useAuthStore()
  if (!auth.ready) await auth.init()

  const isPublic = to.matched.some((r) => r.meta.public)
  if (!auth.isLoggedIn) return isPublic ? true : { name: 'entrar' }
  if (isPublic) return { name: 'inicio' }

  // Quem ainda não cadastrou o negócio é levado ao perfil (onboarding).
  const biz = useBusinessStore()
  if (!biz.loaded) {
    try { await biz.load() } catch { /* a tela mostra o erro */ }
  }
  if (!biz.business && to.name !== 'perfil' && to.name !== 'emergencia') return { name: 'perfil' }
  return true
})

export default router
