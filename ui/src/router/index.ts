import { createRouter, createWebHistory } from 'vue-router'
import { useIngress } from '@/composables/useIngress'
import { useAuthStore } from '@/stores/auth'
import { useBridgeStore } from '@/stores/bridge'

declare module 'vue-router' {
  interface RouteMeta {
    requiresAuth?: boolean
    hideNav?: boolean
    /** i18n key of the page name, used in the browser tab title. */
    title?: string
  }
}

const router = createRouter({
  history: createWebHistory(useIngress().basePath),
  scrollBehavior: () => ({ top: 0 }),
  routes: [
    {
      path: '/',
      name: 'home',
      component: () => import('@/views/SpeakerHome.vue'),
    },
    {
      path: '/login',
      name: 'login',
      component: () => import('@/views/LoginView.vue'),
    },
    // Legacy deep links remain valid, but each leads to the one control surface.
    { path: '/groups', name: 'groups', redirect: '/' },
    { path: '/sync/:groupId', name: 'sync', redirect: '/' },
    { path: '/config', name: 'config', alias: '/settings', redirect: '/' },
    { path: '/diagnostics', name: 'diagnostics', redirect: '/' },
    { path: '/hardware', name: 'hardware', redirect: '/' },
    { path: '/:pathMatch(.*)*', redirect: '/' },
  ],
})

let sessionChecked = false

/** Sign-in first when the bridge asks for it; the live stream once signed in. */
router.beforeEach(async (to) => {
  const auth = useAuthStore()
  if (!sessionChecked) {
    await auth.checkAuth()
    if (auth.haAddon && !auth.authenticated) {
      // The add-on panel can mount ahead of its freshly created ingress
      // session. Verify again before showing a second sign-in prompt.
      await new Promise((resolve) => setTimeout(resolve, 350))
      await auth.checkAuth()
    }
    sessionChecked = true
  }
  const needsSignIn = auth.authEnabled && !auth.authenticated
  if (needsSignIn && to.name !== 'login') return { name: 'login' }
  if (!needsSignIn && to.name === 'login') return { name: 'home' }
  if (!needsSignIn) {
    const bridge = useBridgeStore()
    if (!bridge.sseConnected && !bridge.snapshot) bridge.connectSSE()
  }
  return true
})

export default router
