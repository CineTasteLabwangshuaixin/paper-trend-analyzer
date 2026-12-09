<script setup>
defineProps({ kicker: String, title: String, lede: String });
</script>

<template>
  <header>
    <p class="kicker">{{ kicker }}</p>
    <h1>{{ title }}</h1>
    <div class="mark" />
    <p class="lede">{{ lede }}</p>
  </header>
</template>
