/**
 * 路由 — 宏观图谱 + 点节点下钻 + Ax Buddy Mock 桌面
 */
import { createRouter, createWebHashHistory } from 'vue-router'
import Overview from '../views/Overview.vue'
import PillarDetail from '../views/PillarDetail.vue'
import AppDetail from '../views/AppDetail.vue'
import FeatureDetail from '../views/FeatureDetail.vue'
import BuddyHome from '../buddy/views/BuddyHome.vue'

export const router = createRouter({
  history: createWebHashHistory(),
  routes: [
    { path: '/', name: 'overview', component: Overview },
    { path: '/buddy', name: 'buddy', component: BuddyHome },
    { path: '/pillar/:pillarId', name: 'pillar', component: PillarDetail },
    { path: '/pillar/:pillarId/app/:appId', name: 'app', component: AppDetail },
    {
      path: '/pillar/:pillarId/app/:appId/feature/:featureId',
      name: 'feature',
      component: FeatureDetail,
    },
    { path: '/:pathMatch(.*)*', redirect: '/' },
  ],
})
