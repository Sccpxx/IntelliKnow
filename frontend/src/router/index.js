import { createRouter, createWebHistory } from 'vue-router'
import Layout from '../views/Layout.vue'
import Documents from '../views/Documents.vue'
import Categories from '../views/Categories.vue'
import QA from '../views/QA.vue'

const routes = [
  {
    path: '/',
    component: Layout,
    redirect: '/qa',
    children: [
      { path: 'qa', name: 'QA', component: QA, meta: { title: '智能问答' } },
      { path: 'documents', name: 'Documents', component: Documents, meta: { title: '文档管理' } },
      { path: 'categories', name: 'Categories', component: Categories, meta: { title: '分类管理' } },
    ],
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

export default router
