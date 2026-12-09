<script setup>
import { onMounted, ref } from "vue";
import { api } from "../api";
import PageHead from "../components/PageHead.vue";

const body = ref(null);
const error = ref("");
onMounted(async () => {
  try { body.value = await api("/api/system/info"); }
  catch (reason) { error.value = reason.message; }
});
</script>

<template>
  <PageHead
    kicker="系统说明"
    title="数据边界和接口"
    lede="OpenAlex 元数据为 CC0。本系统不下载论文全文或 PDF。updated_date 是记录更新日期，页面上的年份都来自 publication_date。"
  />
  <p v-if="error" class="notice">读取失败：{{ error }}</p>
  <section v-else-if="body" class="panel">
    <header><h2>接口</h2><p>{{ body.meta.note }} 交互文档在 API 的 /docs。</p></header>
    <table>
      <thead><tr><th>方法</th><th>路径</th><th>状态</th><th>来源</th><th>说明</th></tr></thead>
      <tbody>
        <tr v-for="item in body.data.endpoints" :key="item.method + item.path">
          <td>{{ item.method }}</td>
          <td class="hash">{{ item.path }}</td>
          <td><span class="status" :class="item.status">{{ item.status === "ready" ? "可用" : item.status === "reserved" ? "预留" : item.status }}</span></td>
          <td>{{ item.producer }}</td>
          <td>{{ item.summary }}</td>
        </tr>
      </tbody>
    </table>
  </section>
</template>
