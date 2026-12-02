<script setup lang="ts">
import { ref } from 'vue';
import { api, ApiError, message, type Session } from './api';

const props = defineProps<{
  mode: 'bind' | 'request' | 'verify' | 'reset';
  token?: string;
  session?: Session;
}>();
const emit = defineEmits<{ completed: []; 'password-reset': [] }>();
const email = ref(''), password = ref(''), result = ref(''), error = ref(''), busy = ref(false);
async function submit() {
  if (busy.value) return;
  busy.value = true;
  error.value = '';
  try {
    if (props.mode === 'bind') {
      await api('/api/auth/email', props.session, { email: email.value, password: password.value });
      result.value = '请打开邮箱中的验证链接。';
    } else if (props.mode === 'request') {
      await api('/api/auth/recovery', null, { email: email.value });
      result.value = '如果该邮箱已完成验证，系统会发送一封找回邮件。';
    } else if (props.mode === 'verify') {
      await api('/api/auth/email/confirm', null, { token: props.token });
      result.value = '邮箱已验证。';
    } else {
      await api('/api/auth/recovery/complete', null, { token: props.token, newPassword: password.value });
      emit('password-reset');
      return;
    }
    password.value = '';
    emit('completed');
  } catch (failure) {
    error.value = failure instanceof ApiError
      ? ({
        INVALID_RECOVERY_LINK: '链接已失效，请重新申请。',
        CURRENT_PASSWORD_INVALID: '当前密码不正确。',
        RECOVERY_UNAVAILABLE: '邮箱服务暂不可用。',
        CONFLICT: '该邮箱无法绑定，请使用其他邮箱。',
        RATE_LIMITED: '操作过于频繁，请稍后重试。',
      }[failure.code] || message(failure))
      : message(failure);
  } finally {
    busy.value = false;
  }
}
</script>
<template>
  <p v-if="result" role="status">{{ result }}</p>
  <form v-else @submit.prevent="submit">
    <label v-if="mode === 'bind' || mode === 'request'">邮箱
      <input v-model="email" type="email" autocomplete="email" required maxlength="254" :disabled="busy">
    </label>
    <label v-if="mode === 'bind'">当前密码
      <input v-model="password" type="password" autocomplete="current-password" required :disabled="busy">
    </label>
    <label v-if="mode === 'reset'">新密码
      <input v-model="password" type="password" autocomplete="new-password" minlength="12" required :disabled="busy">
    </label>
    <p v-if="error" role="alert">{{ error }}</p>
    <button class="button" :disabled="busy">
      {{ mode === 'verify' ? '确认邮箱' : mode === 'reset' ? '重置密码' : '发送邮件' }}
    </button>
  </form>
</template>