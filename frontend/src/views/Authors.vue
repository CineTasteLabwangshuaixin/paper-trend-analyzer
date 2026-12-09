<script setup>
import { onMounted, ref } from "vue";
import { api } from "../api";
import PageHead from "../components/PageHead.vue";

const authors = ref(null);
const institutions = ref(null);
const error = ref("");

onMounted(async () => {
  try {
    [authors.value, institutions.value] = await Promise.all([
      api("/api/authors?limit=15"),
      api("/api/institutions?limit=15"),
    ]);
  } catch (reason) {
    error.value = reason.message;
  }
});

function rate(block) {
  if (!block?.total) return "";
  return `${((block.missing / block.total) * 100).toFixed(1)}%`;
}
</script>

<template>
  <PageHead
    kicker="作者与机构"
    title="样本里实际出现的名字"
    lede="缺失的作者和机构留空，不根据标题补造。排名只说明这次前缀里的出现次数。"
  />
  <p v-if="error" class="notice">读取失败：{{ error }}</p>
  <div v-else-if="authors && institutions" class="two">
    <section class="panel">
      <header><h2>作者</h2><p>缺失 {{ rate(authors?.data.missing) }}，{{ authors?.data.missing.missing }} 条有效作品没有作者名。</p></header>
      <table>
        <thead><tr><th>姓名</th><th>作品数</th></tr></thead>
        <tbody>
          <tr v-for="item in authors?.data.items || []" :key="item.name"><td>{{ item.name }}</td><td>{{ item.works }}</td></tr>
        </tbody>
      </table>
    </section>
    <section class="panel">
      <header><h2>机构</h2><p>缺失 {{ rate(institutions?.data.missing) }}。没有显示名的机构不进这张表。</p></header>
      <table>
        <thead><tr><th>机构</th><th>作品数</th></tr></thead>
        <tbody>
          <tr v-for="item in institutions?.data.items || []" :key="item.name"><td>{{ item.name }}</td><td>{{ item.works }}</td></tr>
        </tbody>
      </table>
    </section>
  </div>
</template>
