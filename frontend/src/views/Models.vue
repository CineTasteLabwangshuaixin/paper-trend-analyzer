<script setup>
import { onMounted, ref } from "vue";
import { api } from "../api";
import PageHead from "../components/PageHead.vue";

const body = ref(null);
const title = ref("");
const modelName = ref("tfidf_logistic_regression");
const predict = ref(null);
const error = ref("");
const busy = ref(false);

onMounted(async () => {
  try { body.value = await api("/api/model/metrics"); }
  catch (reason) { error.value = reason.message; }
});

async function submit() {
  busy.value = true;
  error.value = "";
  try {
    predict.value = await api("/api/model/predict", {
      method: "POST",
      body: JSON.stringify({ title: title.value, model_name: modelName.value }),
    });
  } catch (reason) {
    error.value = reason.message;
  } finally {
    busy.value = false;
  }
}
</script>

<template>
  <PageHead
    kicker="学科分类"
    title="模型位已经留好"
    lede="四个槽位的评价指标都还是空的。划分规则固定为 2011 年以前训练、2011–2019 验证、2020 年及以后测试。输入只有英文标题。"
  />
  <p v-if="error" class="notice">{{ error }}</p>
  <div v-if="body" class="stats">
    <article v-for="item in body.data.models" :key="item.model_name" class="stat">
      <p class="label">{{ item.role === "choice" ? "二选一" : "必做" }}</p>
      <p class="value" style="font-size: 18px">{{ item.display_name }}</p>
      <p class="note">Macro-F1 {{ item.macro_f1 ?? "—" }}</p>
      <p class="note">{{ item.notes }}</p>
    </article>
  </div>
  <section class="panel">
    <header><h2>预测接口</h2><p>POST /api/model/predict 已接通。模型未训练时返回空预测，不编造学科。</p></header>
    <form class="filters" @submit.prevent="submit">
      <input v-model="title" type="text" required maxlength="500" placeholder="输入英文标题" aria-label="英文标题" style="min-width: 280px" />
      <select v-model="modelName" aria-label="模型">
        <option v-for="item in body?.data.models || []" :key="item.model_name" :value="item.model_name">{{ item.display_name }}</option>
      </select>
      <button class="primary" type="submit" :disabled="busy">提交</button>
    </form>
    <p v-if="predict" class="notice">{{ predict.meta.note }}</p>
  </section>
</template>
