<script setup lang="ts">
import { ref } from 'vue';
import { api, ApiError, message, type Session } from './api';

const props = defineProps<{ session: Session }>();
const emit = defineEmits<{ completed: [] }>();
const password = ref(''), code = ref(''), secret = ref(''), recoveryCodes = ref<string[]>([]);
const busy = ref(false), error = ref('');
async function submit() {
  if (busy.value) return;
  busy.value = true;
  error.value = '';
  try {
    if (secret.value) {
      const result = await api<{ recoveryCodes: string[] }>('/api/auth/mfa/confirm', props.session,
        { password: password.value, code: code.value });
      recoveryCodes.value = result.recoveryCodes;
      password.value = '';
      secret.value = '';
      code.value = '';
    } else {
      const result = await api<{ secret: string }>('/api/auth/mfa/enroll', props.session, { password: password.value });
      secret.value = result.secret;
    }
  } catch (failure) {
    error.value = failure instanceof ApiError && failure.code === 'MFA_INVALID'
      ? '验证码无效，请使用认证器上的最新验证码。' : message(failure);
  } finally {
    busy.value = false;
  }
}
</script>
<template>
  <div v-if="recoveryCodes.length">
    <p>请保存这些恢复码。每个恢复码只能使用一次。</p>
    <ul aria-label="恢复码"><li v-for="code in recoveryCodes" :key="code"><code>{{code}}</code></li></ul>
    <button class="button" @click="emit('completed')">已保存，重新登录</button>
  </div>
  <form v-else @submit.prevent="submit">
    <label>当前密码<input v-model="password" type="password" autocomplete="current-password" required :disabled="busy"></label>
    <template v-if="secret">
      <p>在认证器中手动添加基于时间的账号，输入下方密钥。</p>
      <p><code aria-label="认证器密钥">{{secret}}</code></p>
      <label>认证器验证码<input v-model="code" inputmode="numeric" autocomplete="one-time-code" pattern="[0-9]{6}" required :disabled="busy"></label>
    </template>
    <p v-if="error" role="alert">{{error}}</p>
    <button class="button" :disabled="busy">{{secret ? '启用二次验证' : '生成认证器密钥'}}</button>
  </form>
</template>