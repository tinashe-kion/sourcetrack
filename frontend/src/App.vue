<script setup>
import { RouterLink, RouterView } from 'vue-router'
</script>

<template>
  <div class="app-shell">
    <header class="top-bar">
      <h1>SourceTrack</h1>
      <nav>
        <RouterLink to="/">Workspace</RouterLink>
      </nav>
    </header>

    <main class="main-content">
      <RouterView />
    </main>
  </div>
</template>

<style scoped>
.app-shell {
  max-width: 1200px;
  margin: 0 auto;
  padding: 1rem 2rem;
  font-family:
    system-ui,
    -apple-system,
    sans-serif;
}
.top-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  border-bottom: 1px solid #e5e7eb;
  padding-bottom: 1rem;
  margin-bottom: 2rem;
}
nav a {
  text-decoration: none;
  font-weight: 600;
  color: #2563eb;
}
</style>
