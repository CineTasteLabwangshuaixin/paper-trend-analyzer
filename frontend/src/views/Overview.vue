<script setup>
import { onMounted, ref } from "vue";
import { api } from "../api";
import { fieldBar, yearLine } from "../charts";
import Chart from "../components/Chart.vue";
import PageHead from "../components/PageHead.vue";

const body = ref(null);
const error = ref("");
const yearOption = ref(null);
const fieldOption = ref(null);

onMounted(async () => {
  try {
    body.value = await api("/api/overview");
    const data = body.value.data;
    yearOption.value = yearLine(data.years);
    fieldOption.value = fieldBar(data.fields);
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
    kicker="样本总览"
    title="这次前缀里有什么"
    lede="数量来自本机 JSONL 的直接计数。正式有效记录必须有作品 ID、标题和可解析的发表日期。"
  />
  <p v-if="error" class="notice">读取失败：{{ error }}</p>
  <template v-else-if="body">
    <section class="stats">
      <article class="stat"><p class="label">有效作品</p><p class="value">{{ body.data.valid_works.toLocaleString("zh-CN") }}</p><p class="note">解析 {{ body.data.parsed_lines.toLocaleString("zh-CN") }} 行</p></article>
      <article class="stat"><p class="label">英文六学科</p><p class="value">{{ body.data.english_six.toLocaleString("zh-CN") }}</p><p class="note">以后的分类样本</p></article>
      <article class="stat"><p class="label">发表年</p><p class="value">{{ body.data.year_min }}–{{ body.data.year_max }}</p><p class="note">{{ body.data.year_before_1900 }} 条早于 1900</p></article>
      <article class="stat"><p class="label">1 月 1 日</p><p class="value">{{ body.data.january_first.toLocaleString("zh-CN") }}</p><p class="note">多半只精确到年份</p></article>
    </section>
    <section class="panel">
      <header><h2>按发表年</h2><p>纵轴从 0 起。早期年份稀疏，不代表全库趋势。</p></header>
      <Chart :option="yearOption" />
    </section>
    <section class="panel">
      <header><h2>主学科前十</h2><p>含全部语言。六个选定学科只是其中一部分。</p></header>
      <Chart :option="fieldOption" />
    </section>
    <section class="stats">
      <article class="stat"><p class="label">缺作者</p><p class="value">{{ rate(body.data.missing.author) }}</p><p class="note">{{ body.data.missing.author.missing }} 条</p></article>
      <article class="stat"><p class="label">缺机构</p><p class="value">{{ rate(body.data.missing.institution) }}</p><p class="note">不按标题补全</p></article>
      <article class="stat"><p class="label">缺摘要</p><p class="value">{{ rate(body.data.missing.abstract) }}</p><p class="note">摘要不进入模型</p></article>
      <article class="stat"><p class="label">缺主学科</p><p class="value">{{ rate(body.data.missing.primary_field) }}</p><p class="note">{{ body.data.missing.primary_field.missing }} 条</p></article>
    </section>
  </template>
</template>
