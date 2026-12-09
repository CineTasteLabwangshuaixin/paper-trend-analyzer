<script setup>
import { onMounted, ref } from "vue";
import { api } from "../api";
import PageHead from "../components/PageHead.vue";

const body = ref(null);
const error = ref("");
onMounted(async () => {
  try { body.value = await api("/api/collection/logs"); }
  catch (reason) { error.value = reason.message; }
});
</script>

<template>
  <PageHead
    kicker="数据采集"
    title="同一次 Range 的证据"
    lede="页面展示请求日志和这次进程重新数出来的有效记录。原始字节文件不从网页下载。"
  />
  <p v-if="error" class="notice">读取失败：{{ error }}</p>
  <div v-else-if="body" class="two">
    <section class="panel">
      <header><h2>请求</h2></header>
      <dl class="facts">
        <dt>时间</dt><dd>{{ body.data.request.requested_at }}</dd>
        <dt>状态</dt><dd>HTTP {{ body.data.request.http_status }}</dd>
        <dt>Range</dt><dd>{{ body.data.request.range }}</dd>
        <dt>Content-Range</dt><dd>{{ body.data.request.content_range }}</dd>
        <dt>字节</dt><dd>{{ body.data.request.bytes_received?.toLocaleString("zh-CN") }}</dd>
        <dt>SHA-256</dt><dd class="hash">{{ body.data.request.sha256 }}</dd>
        <dt>JSONL SHA-256</dt><dd class="hash">{{ body.data.jsonl_sha256 }}</dd>
        <dt>不完整行</dt><dd>{{ body.data.request.incomplete_tail_lines }} 条已丢弃</dd>
        <dt>对象</dt><dd class="hash">{{ body.data.request.object_url }}</dd>
      </dl>
    </section>
    <section class="panel">
      <header><h2>重新计数</h2><p>与采集日志对照。重复 ID 为 0 时，条数应和正式采集一致。</p></header>
      <dl class="facts">
        <dt>解析行</dt><dd>{{ body.data.live_counts.parsed_lines }}</dd>
        <dt>有效作品</dt><dd>{{ body.data.live_counts.valid_works }}</dd>
        <dt>重复 ID</dt><dd>{{ body.data.live_counts.duplicate_ids }}</dd>
        <dt>只缺标题</dt><dd>{{ body.data.live_counts.missing_title_only }}</dd>
        <dt>只缺发表日期</dt><dd>{{ body.data.live_counts.missing_publication_date_only }}</dd>
        <dt>日期无法解析</dt><dd>{{ body.data.live_counts.unparseable_publication_date }}</dd>
      </dl>
      <h2 class="subhead">最近复现</h2>
      <p v-if="!body.data.reproductions.length" class="muted">还没有复现记录。</p>
      <table v-else>
        <thead><tr><th>时间</th><th>有效作品</th><th>校验</th></tr></thead>
        <tbody>
          <tr v-for="item in body.data.reproductions" :key="item.ran_at">
            <td>{{ item.ran_at }}</td>
            <td>{{ item.valid_unique_works }}</td>
            <td>{{ item.matches_formal_collection ? "一致" : "不一致" }}</td>
          </tr>
        </tbody>
      </table>
    </section>
  </div>
</template>
