<script setup>
import { onMounted, ref, watch } from "vue";
import { api } from "../api";
import PageHead from "../components/PageHead.vue";

const filters = ref({ years: [], languages: [], fields: [] });
const q = ref("");
const year = ref("");
const fieldId = ref("");
const language = ref("");
const sixOnly = ref(false);
const page = ref(1);
const result = ref(null);
const detail = ref(null);
const error = ref("");
const loading = ref(false);

async function loadFilters() {
  filters.value = (await api("/api/works/filters")).data;
}

async function load() {
  loading.value = true;
  error.value = "";
  const params = new URLSearchParams({ page: String(page.value), page_size: "20" });
  if (q.value.trim()) params.set("q", q.value.trim());
  if (year.value) params.set("year", year.value);
  if (fieldId.value) params.set("field_id", fieldId.value);
  if (language.value) params.set("language", language.value);
  if (sixOnly.value) params.set("six_only", "true");
  try {
    result.value = await api(`/api/works?${params}`);
  } catch (reason) {
    error.value = reason.message;
  } finally {
    loading.value = false;
  }
}

async function openItem(workId) {
  detail.value = (await api(`/api/works/item?work_id=${encodeURIComponent(workId)}`)).data;
}

function search() {
  detail.value = null;
  if (page.value === 1) load();
  else page.value = 1;
}

watch(page, load);
onMounted(async () => {
  try {
    await loadFilters();
    await load();
  } catch (reason) {
    error.value = reason.message;
  }
});
</script>

<template>
  <PageHead kicker="作品" title="查询这次样本里的元数据" lede="列表只含有效记录。点一行可看作者和机构名称，超过 40 个时会截断。" />
  <form class="filters" @submit.prevent="search">
    <input v-model="q" type="search" placeholder="标题关键词" aria-label="标题关键词" />
    <select v-model="year" aria-label="发表年">
      <option value="">全部年份</option>
      <option v-for="item in filters.years" :key="item" :value="item">{{ item }}</option>
    </select>
    <select v-model="fieldId" aria-label="主学科">
      <option value="">全部学科</option>
      <option v-for="item in filters.fields" :key="item.field_id" :value="item.field_id">{{ item.field_name }}</option>
    </select>
    <select v-model="language" aria-label="语言">
      <option value="">全部语言</option>
      <option v-for="item in filters.languages" :key="item" :value="item">{{ item }}</option>
    </select>
    <label><input v-model="sixOnly" type="checkbox" /> 只看英文六学科</label>
    <button class="primary" type="submit" :disabled="loading">查询</button>
  </form>
  <p v-if="error" class="notice">读取失败：{{ error }}</p>
  <template v-else-if="result">
    <p class="muted">共 {{ result.data.total.toLocaleString("zh-CN") }} 条</p>
    <table>
      <thead><tr><th>标题</th><th>发表日期</th><th>语言</th><th>主学科</th><th>被引</th></tr></thead>
      <tbody>
        <tr v-for="row in result.data.items" :key="row.work_id" :class="{ picked: detail?.work_id === row.work_id }" @click="openItem(row.work_id)">
          <th scope="row">{{ row.title }}</th>
          <td>{{ row.publication_date }}</td>
          <td>{{ row.language || "—" }}</td>
          <td>{{ row.field_name || "—" }}</td>
          <td>{{ row.cited_by_count ?? "—" }}</td>
        </tr>
      </tbody>
    </table>
    <div class="pager">
      <button type="button" :disabled="page <= 1 || loading" @click="page -= 1">上一页</button>
      <span>第 {{ result.data.page }} 页</span>
      <button type="button" :disabled="page * result.data.page_size >= result.data.total || loading" @click="page += 1">下一页</button>
    </div>
    <section v-if="detail" class="panel">
      <header><h2>{{ detail.title }}</h2><p>{{ detail.publication_date }} · {{ detail.type || "未标类型" }} · {{ detail.language || "未标语言" }}</p></header>
      <dl class="facts">
        <dt>作品 ID</dt><dd class="hash">{{ detail.work_id }}</dd>
        <dt>DOI</dt><dd class="hash">{{ detail.doi || "空" }}</dd>
        <dt>主学科</dt><dd>{{ detail.field_name || "空" }} <span v-if="detail.field_id" class="muted">{{ detail.field_id }}</span></dd>
        <dt>被引 / 引用列表</dt><dd>{{ detail.cited_by_count ?? "空" }} / {{ detail.referenced_works_count ?? "空" }} 条</dd>
        <dt>作者</dt><dd>{{ detail.authors.join("、") || "空" }}<span v-if="detail.authors_truncated"> 等，共 {{ detail.author_count }} 人</span></dd>
        <dt>机构</dt><dd>{{ detail.institutions.join("、") || "空" }}</dd>
      </dl>
    </section>
  </template>
</template>
