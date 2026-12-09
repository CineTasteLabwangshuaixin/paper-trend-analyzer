<script setup>
import { routes } from "./router";
import { icon } from "./icons";
</script>

<template>
  <div class="shell">
    <aside class="sider">
      <div class="brand">
        <svg viewBox="0 0 32 32" width="32" height="32" fill="none" stroke="#1A1A1A" stroke-width="1.5" aria-hidden="true">
          <rect x="5" y="5" width="22" height="22" />
          <path d="M5 16h22M16 5v22" stroke="#C3D8A5" />
        </svg>
        <div>
          <strong>论文趋势</strong>
          <span>p05 papers</span>
        </div>
      </div>
      <nav class="nav">
        <router-link v-for="item in routes" :key="item.path" :to="item.path">
          <span v-html="icon(item.meta.icon)" />
          {{ item.meta.title }}
        </router-link>
      </nav>
      <p class="scope">样本只含 OpenAlex 一个 8 MiB 前缀。发表趋势使用 publication_date。</p>
    </aside>
    <main class="main">
      <router-view />
    </main>
  </div>
</template>
