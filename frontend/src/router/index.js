import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  { path: '/', name: 'home', component: () => import('../pages/CentralHub.vue') },
  { path: '/modules', name: 'modules', component: () => import('../pages/ModulesPage.vue') },
  { path: '/template/:id', name: 'template-detail', component: () => import('../pages/TemplateDetail.vue') },
  { path: '/assets', name: 'assets', component: () => import('../pages/AssetLibrary.vue') },
]

export default createRouter({
  history: createWebHistory(),
  routes,
})
