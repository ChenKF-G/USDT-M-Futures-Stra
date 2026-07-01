import { createRouter, createWebHistory } from "vue-router";
import Strategy from "../views/strategy.vue";
import Orders from "../views/orders.vue";   // 新增

const routes = [
  {
    path: "/",
    component: Strategy,
  },
  {
    path: "/orders",      // 新增
    component: Orders,
  },
];

const router = createRouter({
  history: createWebHistory(),
  routes,
});

export default router;