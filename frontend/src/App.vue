<template>
  <div id="app-shell">
    <NavHeader />
    <main class="main-content">
      <router-view />
    </main>
  </div>
</template>

<script setup>
import NavHeader from './layout/NavHeader.vue'
</script>
