<script setup>
import { onMounted, ref } from "vue";
import { api } from "../api";
import PageHead from "../components/PageHead.vue";

const body = ref(null);
const error = ref("");
onMounted(async () => {
  try { body.value = await api("/api/statistics/realtime"); }
  catch (reason) { error.value = reason.message; }
});
</script>

<template>
  <PageHead
    kicker="历史快照回放"
    title="窗口计数还没有数据"
    lede="这里将来显示同一份快照按原顺序进入 Kafka 之后的窗口结果。它不是 OpenAlex 的实时新论文。"
  />
  <p v-if="error" class="notice">读取失败：{{ error }}</p>
  <section v-else-if="body" class="panel">
    <header>
      <h2>{{ body.data.replay_label }}</h2>
      <p>{{ body.meta.note }}</p>
    </header>
    <table>
      <thead><tr><th>窗口开始</th><th>学科</th><th>作品数</th></tr></thead>
      <tbody>
        <tr v-if="!body.data.windows.length"><td colspan="3" class="muted">接口已预留，当前窗口列表为空。</td></tr>
        <tr v-for="(row, index) in body.data.windows" :key="index">
          <td>{{ row.window_start }}</td>
          <td>{{ row.field_name }}</td>
          <td>{{ row.record_count }}</td>
        </tr>
      </tbody>
    </table>
  </section>
</template>
