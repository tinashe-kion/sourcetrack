import { createRouter, createWebHistory } from 'vue-router'
import { getToken } from '@/services/apiClient'

const routes = [
  { path: '/login', name: 'login', component: () => import('@/views/LoginView.vue') },
  { path: '/', name: 'library', component: () => import('@/views/LibraryView.vue') },
  { path: '/documents/:id', name: 'document', component: () => import('@/views/DocumentView.vue') },
  { path: '/ask', name: 'ask', component: () => import('@/views/AskView.vue') },
  { path: '/explain', name: 'explain', component: () => import('@/views/ExplainView.vue') },
  { path: '/compare', name: 'compare', component: () => import('@/views/CompareView.vue') },
  { path: '/audit', name: 'audit', component: () => import('@/views/AuditView.vue') },
  { path: '/graph', name: 'graph', component: () => import('@/views/GraphView.vue') },
  { path: '/review', name: 'review', component: () => import('@/views/ReviewView.vue') },
  { path: '/viva', name: 'viva', component: () => import('@/views/VivaView.vue') },
  { path: '/tasks', name: 'tasks', component: () => import('@/views/TasksView.vue') },
  { path: '/briefs', name: 'briefs', component: () => import('@/views/BriefsView.vue') },
  { path: '/:pathMatch(.*)*', redirect: '/' },
]

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes,
})

// Everything except the login page needs a token.
router.beforeEach((to) => {
  if (to.name !== 'login' && !getToken()) return { name: 'login' }
  if (to.name === 'login' && getToken()) return { name: 'library' }
})

export default router
