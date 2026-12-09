<script setup>
import { onMounted, ref } from "vue";
import { api } from "../api";
import { fieldBar, sixLines, yearLine } from "../charts";
import Chart from "../components/Chart.vue";
import PageHead from "../components/PageHead.vue";

const error = ref("");
const yearOption = ref(null);
const sixOption = ref(null);
const languageOption = ref(null);

onMounted(async () => {
  try {
    const [years, series, languages] = await Promise.all([
      api("/api/statistics/years"),
      api("/api/statistics/year-fields"),
      api("/api/statistics/languages"),
    ]);
    yearOption.value = yearLine(years.data);
    sixOption.value = sixLines(series.data);
    languageOption.value = fieldBar(languages.data.slice(0, 8).map((row) => ({ field_name: row.language, count: row.count })));
  } catch (reason) {
    error.value = reason.message;
  }
});
</script>

<template>
  <PageHead
    kicker="学术趋势"
    title="按发表年看这次样本"
    lede="年份取自 publication_date，不用 updated_date。六条线只含英文标题，并且主学科属于本项目选定的六个 field。"
  />
  <p v-if="error" class="notice">读取失败：{{ error }}</p>
  <template v-else-if="yearOption">
    <section class="panel">
      <header><h2>全部有效作品</h2><p>含各种语言。纵轴从 0 起。</p></header>
      <Chart :option="yearOption" />
    </section>
    <section class="panel">
      <header><h2>六个选定学科</h2><p>同色深浅区分学科，不另加第二种主题色。线条较浅的系列在投影时以图例对照。</p></header>
      <Chart :option="sixOption" />
    </section>
    <section class="panel">
      <header><h2>语言前八</h2><p>空语言在完整接口里记为 (empty)，这里只画数量最多的八种。</p></header>
      <Chart :option="languageOption" />
    </section>
  </template>
</template>
