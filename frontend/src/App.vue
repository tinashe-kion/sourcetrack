<script setup>
import { computed, onMounted, ref } from 'vue'
import { RouterLink, RouterView, useRoute, useRouter } from 'vue-router'
import { useLibrary } from '@/stores/library'
import { getHealth, logout } from '@/services/authService'
import CitationInspector from '@/components/CitationInspector.vue'
import AddSourceDialog from '@/components/AddSourceDialog.vue'

const library = useLibrary()
const route = useRoute()
const router = useRouter()

const isLoginPage = computed(() => route.name === 'login')

const navGroups = [
  {
    title: 'Library',
    links: [
      { to: '/', label: 'Sources' },
      { to: '/tasks', label: 'Sprint tasks' },
      { to: '/briefs', label: 'Living briefs' },
    ],
  },
  {
    title: 'Ask',
    links: [
      { to: '/ask', label: 'Ask & research bridge' },
      { to: '/explain', label: 'Explain at 3 levels' },
    ],
  },
  {
    title: 'Analyze',
    links: [
      { to: '/compare', label: 'Consensus matrix' },
      { to: '/audit', label: 'Method & bias audit' },
      { to: '/graph', label: 'Evidence graph' },
    ],
  },
  {
    title: 'Practice',
    links: [
      { to: '/review', label: 'Lecturer review' },
      { to: '/viva', label: 'Viva simulator' },
    ],
  },
]

const aiReady = ref(true)

onMounted(async () => {
  if (library.loggedIn) library.loadDocuments()
  try {
    aiReady.value = (await getHealth()).ai_ready
  } catch {
    aiReady.value = true // the source list already shows a "server not running" message
  }
})

function signOut() {
  logout()
  library.$reset()
  library.loggedIn = false
  router.push('/login')
}
</script>

<template>
  <RouterView v-if="isLoginPage" />

  <div v-else class="shell">
    <header class="topbar">
      <RouterLink to="/" class="brand">SourceTrack</RouterLink>
      <span class="spacer"></span>
      <button class="btn btn-primary" @click="library.showAddSource = true">+ Add source</button>
      <button class="btn btn-ghost" @click="signOut">Sign out</button>
    </header>

    <nav class="sidebar">
      <div v-for="group in navGroups" :key="group.title" class="nav-group">
        <p class="nav-title">{{ group.title }}</p>
        <RouterLink v-for="link in group.links" :key="link.to" :to="link.to" class="nav-link">
          {{ link.label }}
          <span v-if="link.to === '/'" class="num muted">{{ library.documents.length }}</span>
        </RouterLink>
      </div>
    </nav>

    <main class="content">
      <p v-if="!aiReady" class="alert alert-warn ai-banner">
        AI features are off: add <code>DEEPSEEK_API_KEY</code> to the <code>.env</code> file and
        restart <code>python3 main.py</code>. Uploading and reading sources still works.
      </p>
      <RouterView :key="route.path" />
    </main>

    <CitationInspector v-if="library.inspected" />
    <AddSourceDialog v-if="library.showAddSource" />
  </div>
</template>

<style scoped>
.shell {
  display: grid;
  grid-template-columns: 220px 1fr;
  grid-template-rows: 52px 1fr;
  min-height: 100vh;
}

.topbar {
  grid-column: 1 / -1;
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 0 20px;
  border-bottom: 1px solid var(--border);
  background: var(--surface);
  position: sticky;
  top: 0;
  z-index: 10;
}

.brand {
  font-weight: 600;
  font-size: 15px;
  text-decoration: none;
}

.sidebar {
  padding: 16px 12px;
  border-right: 1px solid var(--border);
  background: var(--surface);
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.nav-title {
  padding: 0 8px 4px;
  font-size: 11px;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  color: var(--text-3);
}

.nav-link {
  display: flex;
  justify-content: space-between;
  padding: 6px 8px;
  border-radius: var(--radius);
  color: var(--text-2);
  text-decoration: none;
  font-weight: 500;
}

.nav-link:hover {
  background: var(--subtle);
  color: var(--text);
}

.nav-link.router-link-exact-active {
  background: var(--accent-soft);
  color: var(--accent);
}

.content {
  padding: 28px 32px 64px;
  min-width: 0;
}

.ai-banner {
  max-width: 1080px;
  margin-bottom: 20px;
}

@media (max-width: 860px) {
  .shell {
    grid-template-columns: 1fr;
    grid-template-rows: 52px auto 1fr;
  }

  .sidebar {
    flex-direction: row;
    overflow-x: auto;
    padding: 8px 12px;
    border-right: none;
    border-bottom: 1px solid var(--border);
    gap: 4px;
  }

  .nav-group {
    display: flex;
    gap: 4px;
  }

  .nav-title {
    display: none;
  }

  .nav-link {
    white-space: nowrap;
    gap: 6px;
  }

  .content {
    padding: 20px 16px 48px;
  }
}
</style>
