import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from './stores/auth'
import { useBusinessStore } from './stores/business'

const view = (name) => () => import(`./views/${name}.vue`)

const routes = [
  { path: '/entrar', name: 'entrar', component: view('LoginView'), meta: { public: true } },
  { path: '/cadastro', name: 'cadastro', component: view('RegisterView'), meta: { public: true } },
  {
    path: '/',
    component: () => import('./components/AppShell.vue'),
    children: [
      { path: '', name: 'inicio', component: view('HomeView') },
      { path: 'apagao', name: 'apagao', component: view('BlackoutView') },
      { path: 'registro', name: 'registro', component: view('EvidenceView') },
      { path: 'emergencia', name: 'emergencia', component: view('EmergencyView') },
      { path: 'avisos', name: 'avisos', component: view('InboxView') },
      { path: 'perfil', name: 'perfil', component: view('ProfileView') },
      { path: 'plano', name: 'plano', component: view('PlanView') },
      { path: 'rede', name: 'rede', component: view('NetworkView') },
      { path: 'conta', name: 'conta', component: view('AccountView') },
      { path: 'metricas', name: 'metricas', component: view('MetricsView'), meta: { staff: true } },
    ],
  },
  { path: '/:pathMatch(.*)*', redirect: '/' },
]

const router = createRouter({ history: createWebHistory(), routes })

// Telas que funcionam antes de o negócio ser cadastrado.
const OPEN_BEFORE_ONBOARDING = ['perfil', 'emergencia', 'conta', 'plano']

router.beforeEach(async (to) => {
  const auth = useAuthStore()
  if (!auth.ready) await auth.init()

  const isPublic = to.matched.some((r) => r.meta.public)
  if (!auth.isLoggedIn) return isPublic ? true : { name: 'entrar' }
  if (isPublic) return { name: 'inicio' }
  if (to.meta.staff && !auth.user.is_staff) return { name: 'inicio' }

  // Quem ainda não cadastrou o negócio é levado ao perfil (onboarding).
  const biz = useBusinessStore()
  if (!biz.loaded) {
    try { await biz.load() } catch { /* a tela mostra o erro */ }
  }
  if (!biz.business && !OPEN_BEFORE_ONBOARDING.includes(to.name)) return { name: 'perfil' }
  return true
})

export default router
