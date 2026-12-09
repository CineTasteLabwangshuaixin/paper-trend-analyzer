<script setup>
import * as echarts from "echarts";
import { onBeforeUnmount, onMounted, ref, watch } from "vue";

const props = defineProps({ option: { type: Object, default: null } });
const el = ref(null);
let chart;

function render() {
  if (!el.value || !props.option) return;
  chart ??= echarts.init(el.value);
  chart.setOption(props.option, true);
}

function resize() { chart?.resize(); }

onMounted(() => {
  render();
  window.addEventListener("resize", resize);
});
watch(() => props.option, render, { deep: true });
onBeforeUnmount(() => {
  window.removeEventListener("resize", resize);
  chart?.dispose();
});
</script>

<template>
  <div ref="el" class="chart" role="img" />
</template>
