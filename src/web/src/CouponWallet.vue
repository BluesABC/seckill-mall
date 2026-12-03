<script setup lang="ts">
/** 本人领券与钱包；受理结果未知时保留原请求，切换账号丢弃过期响应。 */
import {computed,ref,watch} from 'vue';
import {api,money,date,message,type Session} from './api';
const props=defineProps<{session:Session|null;route:string}>();
const emit=defineEmits<{login:[]}>();
type Coupon={campaignId:string;userCouponId?:string;title:string;faceFen:string;thresholdFen:string;state:string;mode?:string;validFromMs:string;validUntilMs:string;claimFromMs?:string;scopeKind:string;allowSeckill:boolean};
type Notice={id:string;title:string;createdAtMs:string;readAtMs:string|null};
const tab=computed(()=>props.route.split('/')[3]||'center');
const rows=ref<Coupon[]>([]),notices=ref<Notice[]>([]),before=ref<string|null>(null),state=ref('ALL');
const loading=ref(false),busy=ref(false),error=ref(''),notice=ref('');
const querying=ref('');
const results=ref<Record<string,string>>({});let generation=0;
const labels:Record<string,string>={AVAILABLE:'待使用',LOCKED:'待支付订单占用中',USED:'已使用',EXPIRED:'已过期',PROCESSING:'领取处理中',SUCCEEDED:'已到账',FAILED:'领取失败'};
function key(id:string){return `coupon.claim.${props.session?.userId}.${id}`;}
function pending(id:string){return !!sessionStorage.getItem(key(id));}
async function load(more=false){
 const version=generation;if(!props.session)return;loading.value=true;error.value='';
 try{
  const base=tab.value==='wallet'?'/api/me/coupons?state='+state.value:tab.value==='notifications'?'/api/me/coupon-notifications?':'/api/coupons/campaigns?';
  const page=await api<{items:Coupon[]|Notice[];nextBefore:string|null}>(base+(more&&before.value?'&before='+encodeURIComponent(before.value):''),props.session);
  if(version!==generation)return;
  if(tab.value==='notifications')notices.value=more?[...notices.value,...page.items as Notice[]]:page.items as Notice[];
  else rows.value=more?[...rows.value,...page.items as Coupon[]]:page.items as Coupon[];
  before.value=page.nextBefore;
 }catch(e){if(version===generation)error.value=message(e);}
 finally{if(version===generation)loading.value=false;}
}
async function claim(c:Coupon,query=false){
 if(busy.value||!props.session)return;
 const version=generation;busy.value=true;error.value='';notice.value='';
 let requestId=sessionStorage.getItem(key(c.campaignId));
 if(query&&!requestId){notice.value='尚未提交领取请求，请先点击领取。';busy.value=false;return;}
 querying.value=query?c.campaignId:'';
 results.value={...results.value,[c.campaignId]:query?'正在查询到账结果…':'正在提交领取…'};
 if(!requestId){requestId=crypto.randomUUID();sessionStorage.setItem(key(c.campaignId),requestId);}
 try{
  const flash=c.mode==='FLASH';
  const result=await api<{state:string;requestId:string;failureCode?:string}>(query?(flash?`/api/seckill/coupons/result?campaignId=${c.campaignId}&requestId=${requestId}`:`/api/coupons/claims/${requestId}`):(flash?'/api/seckill/coupons/claim':`/api/coupons/campaigns/${c.campaignId}/claims`),props.session,query?undefined:{requestId,...(flash?{campaignId:c.campaignId}:{})});
  if(version!==generation)return;
  if(result.requestId)sessionStorage.setItem(key(c.campaignId),result.requestId);
  results.value={...results.value,[c.campaignId]:labels[result.state]||'领取结果待确认'};
  notice.value=result.state==='SUCCEEDED'?'优惠券已到账，可在“我的优惠券”查看。':result.state==='FAILED'?'本次领取失败，请稍后查看其他活动。':'已受理，正在发券。请使用“查询到账”查看结果。';
 }catch(e){if(version===generation){
  const missing=message(e).includes('CLAIM_NOT_FOUND');
  const feedback=missing?'暂未查到这笔领取记录。若此前请求未成功提交，请点击“原请求重试”；系统会沿用同一请求，不会重复领取。':message(e)+'；原请求已保留，可查询结果或使用原请求重试。';
  results.value={...results.value,[c.campaignId]:missing?'未查到领取记录': '查询或领取失败，请重试'};
  error.value=feedback;
 }}
 finally{if(version===generation){busy.value=false;querying.value='';}}
}
async function read(n:Notice){
 if(busy.value)return;const version=generation;busy.value=true;
 try{await api(`/api/me/coupon-notifications/${n.id}/read`,props.session,{});if(version===generation)n.readAtMs=Date.now().toString();}
 catch(e){if(version===generation)error.value=message(e);}
 finally{if(version===generation)busy.value=false;}
}
watch(()=>[props.session?.userId,tab.value,state.value],()=>{generation++;rows.value=[];notices.value=[];before.value=null;results.value={};busy.value=false;notice.value='';error.value='';void load();},{immediate:true});
</script>
<template>
 <section class="container page-section coupon-wallet" data-ui>
  <header><h1>优惠券</h1><a class="secondary" href="#/shop/cart">前往购物车 →</a></header>
  <nav aria-label="优惠券"><a v-for="t in [['center','领券中心'],['wallet','我的优惠券'],['notifications','到账通知']]" :key="t[0]" :href="'#/shop/coupons/'+t[0]" :aria-current="tab===t[0]?'page':undefined">{{t[1]}}</a></nav>
  <div v-if="!session" class="empty"><h2>登录后领取优惠券</h2><p>优惠券和到账通知保存在你的账号中。</p><button class="button" @click="emit('login')">登录 / 注册</button></div>
  <template v-else>
   <div class="tools"><label v-if="tab==='wallet'">使用状态 <select v-model="state"><option value="ALL">全部</option><option v-for="s in ['AVAILABLE','LOCKED','USED','EXPIRED']" :key="s" :value="s">{{labels[s]}}</option></select></label><button class="secondary" :disabled="loading||busy" @click="load()">刷新</button></div>
   <p v-if="error" role="alert" class="error">{{error}}</p><p v-if="notice" role="status">{{notice}}</p><p v-if="loading" role="status">正在查询优惠券…</p>
   <template v-if="tab==='notifications'">
    <article v-for="n in notices" :key="n.id" class="notification"><div><h2>{{n.title}}</h2><p>{{date(n.createdAtMs)}} · {{n.readAtMs?'已读':'未读'}}</p></div><button v-if="!n.readAtMs" class="secondary" :disabled="busy" @click="read(n)">标为已读</button></article>
    <p v-if="!loading&&!notices.length&&!error" class="empty">暂无到账通知。</p>
   </template>
   <template v-else>
    <article v-for="c in rows" :key="c.userCouponId||c.campaignId" class="coupon-row">
     <div class="coupon-value"><strong>¥{{money(c.faceFen)}}</strong><span>{{c.thresholdFen==='0'?'无门槛金额券':'满 ¥'+money(c.thresholdFen)+' 可用'}}</span></div>
     <div class="coupon-description"><h2>{{c.title}}</h2><p>{{c.scopeKind==='ALL'?'全场商品':c.scopeKind==='GOODS'?'指定商品':'指定分类'}} · {{c.allowSeckill?'支持符合规则的秒杀商品':'普通商品可用'}}</p><p>有效期：{{date(c.validFromMs)}} — {{date(c.validUntilMs)}}</p><p v-if="c.claimFromMs">领取开始：{{date(c.claimFromMs)}}</p><p v-if="tab==='wallet'">{{labels[c.state]||c.state}}</p><p v-if="results[c.campaignId]" role="status" aria-live="polite">{{results[c.campaignId]}}</p></div>
     <div v-if="tab==='center'" class="coupon-actions"><button v-if="results[c.campaignId]!=='已到账'" class="button" :disabled="busy||loading" @click="claim(c)">{{pending(c.campaignId)?'原请求重试':c.mode==='FLASH'?'限量抢券':'立即领取'}}</button><button v-if="pending(c.campaignId)" class="secondary" :disabled="busy" :aria-busy="querying===c.campaignId" @click="claim(c,true)">{{querying===c.campaignId?'查询中…':'查询到账'}}</button><a v-if="results[c.campaignId]==='已到账'" class="secondary" href="#/shop/coupons/wallet">查看我的优惠券 →</a></div>
    </article>
    <p v-if="!loading&&!rows.length&&!error" class="empty">{{tab==='wallet'?'暂无符合条件的优惠券。':'暂无可领取的优惠券活动。'}}</p>
   </template>
   <button v-if="before" class="secondary" :disabled="loading||busy" @click="load(true)">加载更多</button>
  </template>
 </section>
</template>
<style scoped>
.coupon-wallet{max-width:1280px;min-height:65vh}.coupon-wallet header,.tools{display:flex;align-items:center;justify-content:space-between;gap:20px}.coupon-wallet h1{font-size:32px}.coupon-wallet nav{display:flex;gap:8px;flex-wrap:wrap;background:#f5f5f5;padding:8px;margin:16px 0 24px}.coupon-wallet nav a{padding:12px 18px;border-radius:999px}.coupon-wallet nav a[aria-current]{background:#111;color:#fff}.tools{justify-content:flex-end;margin-bottom:24px}.tools select{padding:12px;background:#fff;border:1px solid #aaa}.coupon-row{display:grid;grid-template-columns:180px minmax(0,1fr) auto;gap:28px;padding:28px 0;border-bottom:1px solid #ddd}.coupon-value{display:flex;flex-direction:column;justify-content:center;gap:8px;background:#f5f5f5;padding:24px}.coupon-value strong{font-size:32px;font-variant-numeric:tabular-nums}.coupon-value span{font-size:14px}.coupon-description h2,.notification h2{font-size:20px;margin:0 0 12px}.coupon-description p,.notification p{font-size:14px;color:#626262;line-height:1.6}.coupon-actions{display:flex;flex-direction:column;justify-content:center;gap:12px}.notification{padding:24px 0;border-bottom:1px solid #ddd;display:flex;justify-content:space-between;gap:24px;align-items:center}.coupon-wallet button{min-height:44px}.coupon-wallet :is(button,a,select):focus-visible{outline:3px solid #111;outline-offset:3px}@media(max-width:760px){.coupon-wallet header{align-items:flex-start}.coupon-wallet h1{font-size:26px;margin-top:8px}.coupon-row{grid-template-columns:1fr;gap:16px}.coupon-value{flex-direction:row;align-items:center;justify-content:space-between}.coupon-actions{flex-direction:row;flex-wrap:wrap}.coupon-actions :is(button,a){flex:1;min-width:120px;text-align:center;white-space:nowrap}.coupon-wallet nav{gap:0}.coupon-wallet nav a{padding:12px}.notification{align-items:flex-start;flex-direction:column}}
</style>
