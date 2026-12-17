<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { login, register } from '@/services/authService'
import { useLibrary } from '@/stores/library'

const router = useRouter()
const library = useLibrary()
const email = ref('')
const password = ref('')
const isNew = ref(false)
const busy = ref(false)
const error = ref('')

async function submit() {
  error.value = ''
  busy.value = true
  try {
    if (isNew.value) await register(email.value.trim(), password.value)
    else await login(email.value.trim(), password.value)
    library.loggedIn = true
    await library.loadDocuments()
    router.push('/')
  } catch (err) {
    error.value = err.message
  } finally {
    busy.value = false
  }
}

function useDemo() {
  // Demo account created by `python main.py` (see main.py, DEMO_EMAIL).
  email.value = 'demo@sourcetrack.app'
  password.value = 'demo-password-2026'
  isNew.value = false
  submit()
}
</script>

<template>
  <div class="login">
    <form class="card panel" @submit.prevent="submit">
      <div>
        <h1>SourceTrack</h1>
        <p class="muted">Research answers you can trace back to the page.</p>
      </div>

      <div class="field">
        <label for="email">Email</label>
        <input
          id="email"
          v-model="email"
          type="email"
          class="input"
          placeholder="naledi.dlamini@uct.ac.za"
          required
        />
      </div>
      <div class="field">
        <label for="password">Password</label>
        <input
          id="password"
          v-model="password"
          type="password"
          class="input"
          minlength="8"
          placeholder="At least 8 characters"
          required
        />
      </div>

      <p v-if="error" class="alert alert-error">{{ error }}</p>

      <button class="btn btn-primary full" :disabled="busy">
        {{ busy ? 'Please wait…' : isNew ? 'Create account' : 'Sign in' }}
      </button>
      <button type="button" class="btn full" :disabled="busy" @click="useDemo">
        Use the demo account
      </button>
      <p class="muted small center">
        {{ isNew ? 'Already have an account?' : 'New to SourceTrack?' }}
        <a href="#" @click.prevent="isNew = !isNew">{{
          isNew ? 'Sign in' : 'Create an account'
        }}</a>
      </p>
    </form>
  </div>
</template>

<style scoped>
.login {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 16px;
}

.panel {
  width: min(380px, 100%);
  padding: 28px;
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.full {
  justify-content: center;
  width: 100%;
}

.center {
  text-align: center;
}
</style>
