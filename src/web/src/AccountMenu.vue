<script setup lang="ts">
import {onMounted,ref,watch} from 'vue';
import AdminMfa from './AdminMfa.vue';
import AccountRecovery from './AccountRecovery.vue';
import {api,ApiError,date,message,type Session} from './api';
const props=defineProps<{session:Session;busy:boolean;route:string;recoveryEnabled:boolean;wechatLogin:{enabled:boolean;fixture:boolean}}>();
const emit=defineEmits<{logout:[];'logout-all':[];'password-changed':[];'mfa-enabled':[]}>();
const profile=ref<{username:string;role:string;createdAtMs:string}|null>(null);
const shown=ref(false),pinned=ref(false),error=ref('');
const wechatDialog=ref<HTMLDialogElement|null>(null);
const wechatPassword=ref(''),wechatError=ref(''),wechatBusy=ref(false);
function openWechat(){
 shown.value=false;
 pinned.value=false;
 wechatPassword.value='';
 wechatError.value='';
 wechatDialog.value?.showModal();
}
async function bindWechat(){
 if(wechatBusy.value)return;
 wechatBusy.value=true;
 wechatError.value='';
 try{
  const result=await api<{url:string}>('/api/auth/wechat/bind',props.session,{password:wechatPassword.value});
  location.assign(result.url);
 }catch(failure){
  wechatError.value=failure instanceof ApiError && failure.code==='CURRENT_PASSWORD_INVALID'
    ? '当前密码不正确。' : message(failure);
 }finally{
  wechatBusy.value=false;
 }
}
const mfaAvailable=ref(false),mfaEnabled=ref(false),mfaOpen=ref(false);
const mfaDialog=ref<HTMLDialogElement|null>(null);
function openMfa(){
 shown.value=false;
 pinned.value=false;
 mfaOpen.value=true;
 mfaDialog.value?.showModal();
}
const emailOpen=ref(false);
const emailDialog=ref<HTMLDialogElement|null>(null);
watch(() => props.route, () => emailDialog.value?.close());
function openEmail(){
 shown.value=false;
 pinned.value=false;
 emailOpen.value=true;
 emailDialog.value?.showModal();
}
const passwordDialog=ref<HTMLDialogElement|null>(null);
const currentPassword=ref(''),newPassword=ref(''),passwordError=ref(''),changing=ref(false);
function openPassword(){
 shown.value=false;
 pinned.value=false;
 passwordError.value='';
 passwordDialog.value?.showModal();
}
function clearPassword(){
 currentPassword.value='';
 newPassword.value='';
 trigger.value?.focus();
}
async function changePassword(){
 if(changing.value)return;
 changing.value=true;
 passwordError.value='';
 try{
  await api('/api/auth/password',props.session,{password:currentPassword.value,newPassword:newPassword.value});
  passwordDialog.value?.close();
  emit('password-changed');
 }catch(e){
  passwordError.value=e instanceof ApiError && e.code==='CURRENT_PASSWORD_INVALID'
    ? '当前密码不正确。'
    : e instanceof ApiError && e.code==='PASSWORD_UNCHANGED'
      ? '新密码需要与当前密码不同。' : message(e);
 }finally{
  changing.value=false;
 }
}
const trigger=ref<HTMLButtonElement|null>(null);
onMounted(async()=>{
 try{
  profile.value=await api('/api/auth/profile',props.session);
  if (props.session.role === 'ADMIN' && location.protocol === 'https:') {
   const state=await api<{available:boolean;enabled:boolean}>('/api/auth/mfa',props.session);
   mfaAvailable.value=state.available;
   mfaEnabled.value=state.enabled;
  }
 }
 catch(e){error.value=message(e);}
});
function hide(){
 shown.value=false;
 pinned.value=false;
}
function toggleMenu(){
 if(pinned.value)hide();
 else {shown.value=true;pinned.value=true;}
}
function dismiss(){hide();trigger.value?.focus();}
function leave(event:FocusEvent){
 if(!(event.currentTarget as HTMLElement).contains(event.relatedTarget as Node|null))hide();
}
</script>
<template>
 <div class="account-menu" @pointerenter="shown=true" @pointerleave="!pinned && hide()" @focusout="leave" @keydown.esc.stop="dismiss">
  <button ref="trigger" class="avatar" aria-label="个人信息" aria-controls="account-profile" :aria-expanded="shown" @click="toggleMenu">
   {{profile?.username?.slice(0,1).toUpperCase() || '人'}}
  </button>
  <div v-if="shown" id="account-profile" class="profile">
   <strong>个人信息</strong>
   <dl v-if="profile"><dt>用户名</dt><dd>{{profile.username}}</dd><dt>账号类型</dt><dd>{{profile.role==='ADMIN'?'管理员':'会员'}}</dd><dt>注册时间</dt><dd>{{date(profile.createdAtMs)}}</dd></dl>
   <p v-else role="status">{{error || '正在加载…'}}</p>
   <div class="account-actions"><a class="secondary" href="#/shop/coupons/wallet" @click="shown=false">我的优惠券</a>
    <button v-if="wechatLogin.enabled && session.role === 'USER'" class="secondary" :disabled="busy" @click="openWechat">
      {{ wechatLogin.fixture ? '绑定微信（本地演练）' : '绑定微信' }}
    </button>
    <button v-if="mfaAvailable && !mfaEnabled" class="secondary" :disabled="busy" @click="openMfa">设置二次验证</button>
    <p v-if="mfaEnabled">二次验证已启用</p>
    <button v-if="recoveryEnabled && session.role === 'USER'" class="secondary" :disabled="busy" @click="openEmail">验证找回邮箱</button>
    <button class="secondary" :disabled="busy" @click="openPassword">修改密码</button>
    <button class="secondary" :disabled="busy" @click="$emit('logout')">退出登录</button>
    <button class="secondary" :disabled="busy" @click="$emit('logout-all')">退出所有设备</button>
   </div>
  </div>
 </div>
 <dialog ref="wechatDialog" class="dialog account-dialog" aria-labelledby="wechat-title"
  @close="wechatPassword=''; trigger?.focus()">
  <h2 id="wechat-title">绑定微信账号</h2>
  <form @submit.prevent="bindWechat">
   <label>当前密码<input v-model="wechatPassword" type="password" autocomplete="current-password" required :disabled="wechatBusy"></label>
   <p v-if="wechatError" role="alert">{{wechatError}}</p>
   <button class="button" :disabled="wechatBusy">前往微信授权</button>
   <button type="button" class="secondary" :disabled="wechatBusy" @click="wechatDialog?.close()">取消</button>
  </form>
 </dialog>
 <dialog ref="mfaDialog" class="dialog account-dialog" aria-labelledby="mfa-title" @close="mfaOpen=false; trigger?.focus()">
  <h2 id="mfa-title">管理员二次验证</h2>
  <AdminMfa v-if="mfaOpen" :session="session" @completed="mfaDialog?.close(); emit('mfa-enabled')" />
  <button class="secondary" @click="mfaDialog?.close()">关闭</button>
 </dialog>
 <dialog ref="emailDialog" class="dialog account-dialog" aria-labelledby="email-title"
  @close="emailOpen=false; trigger?.focus()">
  <h2 id="email-title">验证找回邮箱</h2>
  <AccountRecovery v-if="emailOpen" mode="bind" :session="session" />
  <button class="secondary" @click="emailDialog?.close()">关闭</button>
 </dialog>
 <dialog ref="passwordDialog" class="dialog account-dialog" aria-labelledby="password-title"
  @close="clearPassword" @cancel="changing && $event.preventDefault()">
  <h2 id="password-title">修改密码</h2>
  <p>修改后需要在所有设备重新登录。</p>
  <form @submit.prevent="changePassword">
   <label>当前密码<input v-model="currentPassword" type="password" autocomplete="current-password" required :disabled="changing"></label>
   <label>新密码<input v-model="newPassword" type="password" autocomplete="new-password" minlength="12" required :disabled="changing"></label>
   <p v-if="passwordError" role="alert">{{passwordError}}</p>
   <button class="button" :disabled="changing">保存新密码</button>
   <button type="button" class="secondary" :disabled="changing" @click="passwordDialog?.close()">取消</button>
  </form>
 </dialog>
</template>
<style scoped>
.account-menu{position:relative}
.avatar{display:grid;place-items:center;width:44px;height:44px;border:0;border-radius:50%;background:#171717;color:white;font-weight:700}
.profile{position:absolute;z-index:50;right:0;top:100%;width:min(272px,78vw);padding:20px;background:white;color:#111;border:1px solid #ddd;box-shadow:0 6px 20px #0002;overflow-wrap:anywhere}
 .account-actions{display:grid;gap:10px;margin-top:16px}
dl{margin:12px 0}dt{color:#555;font-size:.85em}dd{margin:0 0 8px}
</style>
