import { createRouter, createWebHistory } from "vue-router";
import Overview from "./views/Overview.vue";
import Collection from "./views/Collection.vue";
import Trends from "./views/Trends.vue";
import Works from "./views/Works.vue";
import Authors from "./views/Authors.vue";
import Models from "./views/Models.vue";
import Realtime from "./views/Realtime.vue";
import About from "./views/About.vue";

export const routes = [
  { path: "/", name: "overview", component: Overview, meta: { title: "总览", icon: "grid" } },
  { path: "/collection", name: "collection", component: Collection, meta: { title: "采集", icon: "file" } },
  { path: "/trends", name: "trends", component: Trends, meta: { title: "趋势", icon: "line" } },
  { path: "/works", name: "works", component: Works, meta: { title: "作品", icon: "list" } },
  { path: "/authors", name: "authors", component: Authors, meta: { title: "作者与机构", icon: "people" } },
  { path: "/models", name: "models", component: Models, meta: { title: "模型", icon: "box" } },
  { path: "/realtime", name: "realtime", component: Realtime, meta: { title: "回放", icon: "pulse" } },
  { path: "/about", name: "about", component: About, meta: { title: "说明", icon: "info" } },
];

export const router = createRouter({
  history: createWebHistory(),
  routes,
});
