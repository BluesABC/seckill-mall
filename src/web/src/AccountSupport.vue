<script setup lang="ts">
import {nextTick,ref,watch} from 'vue';
import {api,ApiError,money,message,type Goods,type Session} from './api';
import SupportCases from './SupportCases.vue';
const props=defineProps<{session:Session|null}>();
const conversation=ref<string>(crypto.randomUUID());
const pending=ref(false),error=ref('');
const support=ref<HTMLElement|null>(null);
const visible=ref(false);
const launcher=ref<HTMLButtonElement|null>(null);
const position=ref<{left:number;top:number}|null>(null);
let windowDrag:{id:number;x:number;y:number;left:number;top:number}|null=null;
function startWindow(event:PointerEvent){
 if(!event.isPrimary||event.button!==0||(event.target as HTMLElement).closest('button'))return;
 const box=support.value?.getBoundingClientRect();
 if(!box)return;
 windowDrag={id:event.pointerId,x:event.clientX,y:event.clientY,left:box.left,top:box.top};
 (event.currentTarget as HTMLElement).setPointerCapture(event.pointerId);
}
function moveWindow(event:PointerEvent){
 if(!windowDrag||windowDrag.id!==event.pointerId||!support.value)return;
 const box=support.value.getBoundingClientRect();
 position.value={
  left:Math.max(0,Math.min(innerWidth-box.width,windowDrag.left+event.clientX-windowDrag.x)),
  top:Math.max(0,Math.min(innerHeight-box.height,windowDrag.top+event.clientY-windowDrag.y)),
 };
}
function endWindow(event:PointerEvent){
 if(windowDrag?.id===event.pointerId)windowDrag=null;
}
async function hide(){
 visible.value=false;
 await nextTick();
 launcher.value?.focus();
}
const transcript=ref<HTMLElement|null>(null);
const question=ref('');
type CartChoice = Goods & { quantity: number; saved: boolean };
type Reply={answer:string;source?:string;items?:Goods[];confirmation?:string;data?:Record<string,unknown>};
const messages=ref<{question:string;answer:string;choices?:CartChoice[];source?:string;confirmation?:string;data?:Record<string,unknown>}[]>([]);
const sessions=ref<{id:string;turn_count:number}[]>([]);
let generation=0;
const historyLoading=ref(false);
const nextBefore=ref<string|null>(null);
function activeKey(){return `mall.support.session.${props.session?.userId}`;}
function remember(){try{sessionStorage.setItem(activeKey(),conversation.value);}catch{/* 禁用存储不影响聊天。 */}}
async function refreshSessions(){
 const identity=props.session,version=generation;
 if(!identity)return;
 const result=await api<{items:typeof sessions.value}>('/api/support/sessions',identity);
 if(version===generation)sessions.value=result.items;
}
async function selectConversation(id:string,older=false){
 if(pending.value||savingSku.value||!props.session)return;
 const version=older?generation:++generation,identity=props.session;
 historyLoading.value=true;error.value='';if(!older)messages.value=[];
 conversation.value=id;remember();
 try{
  const result=await api<{next_before:string|null;turns:{question:string;response:Reply}[]}>(`/api/support/sessions/${id}${older&&nextBefore.value?'?before='+nextBefore.value:''}`,identity);
  if(version!==generation)return;
  nextBefore.value=result.next_before;
  const restored=result.turns.map(t=>({question:t.question,answer:t.response.answer,source:t.response.source,data:t.response.data,
   choices:t.response.items?.map(item=>({...item,quantity:1,saved:false}))}));
  messages.value=older?[...restored,...messages.value]:restored;
 }catch(e){if(version===generation)error.value=message(e);}
 finally{if(version===generation)historyLoading.value=false;}
}
/** 只保存会话ID；私密正文由认证后的服务端恢复。 */
watch(()=>props.session?.userId,async()=>{
 const version=++generation;nextBefore.value=null;messages.value=[];sessions.value=[];error.value='';question.value='';historyLoading.value=false;
 conversation.value=crypto.randomUUID();
 if(!props.session)return;
 let saved:string|null=null;
 try{saved=sessionStorage.getItem(activeKey());}catch{/* 存储不可用时新建。 */}
 try{await refreshSessions();}catch{error.value='历史会话暂时无法加载';}
 if(version!==generation)return;
 if(saved&&sessions.value.some(s=>s.id===saved))await selectConversation(saved);
},{immediate:true});
function newConversation(){
 if(pending.value||savingSku.value)return;
 generation++;historyLoading.value=false;nextBefore.value=null;conversation.value=crypto.randomUUID();messages.value=[];error.value='';remember();
}
async function confirmAction(entry:typeof messages.value[number]){
 if(!props.session||pending.value||!entry.confirmation)return;
 const version=generation;
 pending.value=true;
 try{
  const result=await api<Reply>('/api/support/chat',props.session,{session_id:conversation.value,messages:[{role:'user',content:'确认操作'}],confirmation:entry.confirmation});
  if(version!==generation)return;
  entry.answer=result.answer;entry.data=result.data;
  if(!(result as Reply & {error?:boolean}).error)entry.confirmation=undefined;
 }catch(e){if(version===generation)error.value=message(e);}finally{pending.value=false;}
}
const savingSku=ref('');
async function addChoice(choice:CartChoice){
 if(!props.session||savingSku.value||choice.saved)return;
 const version=generation,sessionId=conversation.value,identity=props.session;
 savingSku.value=choice.skuId;
 error.value='';
 try{
  const proposal=await api<Reply & {error?:boolean}>('/api/support/chat',props.session,
   {session_id:conversation.value,messages:[{role:'user',content:'确认将选中的商品加入购物车'}],cart_choice:{sku_id:choice.skuId,quantity:choice.quantity}});
  if(version!==generation)return;
  if(!proposal.confirmation)throw new Error(proposal.answer);
  const result=await api<Reply & {error?:boolean}>('/api/support/chat',identity,
   {session_id:sessionId,messages:[{role:'user',content:'确认加购'}],confirmation:proposal.confirmation});
  if(version!==generation)return;
  if(result.error)throw new Error(result.answer);
  choice.saved=true;
 }catch(e){if(version===generation)error.value=message(e);}
 finally{savingSku.value='';}
}
const offset=ref({x:16,y:16});
let drag:{id:number;x:number;y:number;left:number;top:number}|null=null;
let moved=false;

function start(event:PointerEvent){
 if(!event.isPrimary||event.button!==0)return;
 const button=event.currentTarget as HTMLButtonElement;
 const box=button.getBoundingClientRect();
 drag={id:event.pointerId,x:event.clientX,y:event.clientY,left:box.left,top:box.top};
 moved=false;
 button.setPointerCapture(event.pointerId);
}
function move(event:PointerEvent){
 if(!drag||event.pointerId!==drag.id)return;
 const dx=event.clientX-drag.x,dy=event.clientY-drag.y;
 if(!moved&&Math.hypot(dx,dy)<6)return;
 moved=true;
 const button=event.currentTarget as HTMLButtonElement;
 offset.value={
  x:Math.max(8,Math.min(innerWidth-button.offsetWidth-8,innerWidth-button.offsetWidth-drag.left-dx)),
  y:Math.max(8,Math.min(innerHeight-button.offsetHeight-8,innerHeight-button.offsetHeight-drag.top-dy)),
 };
}
function finish(event:PointerEvent){
 if(drag?.id===event.pointerId)drag=null;
}
function open(event:MouseEvent){
 if(event.detail!==0&&moved){moved=false;return;}
 visible.value=true;
 void nextTick(()=>support.value?.focus());
}
function localAnswer(q:string){
 if(/地址|收货人/.test(q))return '请在收货地址页面填写收货信息，秒杀提交前选择地址。';
 if(/退款|删除|取消/.test(q))return '待支付订单可取消。已取消、已退款或已完成的订单可从个人列表删除。';
 if(/支付|扣款/.test(q))return '请打开订单并选择去支付，支付方式以收银台显示为准。';
 if(/秒杀|抢购|库存/.test(q))return '请选择活动尺码与收货地址，完成验证码后提交抢购。';
 return '可以问我抢购、收货、支付或订单操作。';
}
async function ask(){
 const version=generation;
 const q=question.value.trim();
 if(!q||pending.value||historyLoading.value)return;
 remember();
 pending.value=true;
 error.value='';
 try{
  const history=messages.value.slice(-4).flatMap(entry=>[
   {role:'user',content:entry.question},{role:'assistant',content:entry.answer}
  ]);
  const result:Reply=props.session
   ? await api<Reply>('/api/support/chat',props.session,
      {session_id:conversation.value,messages:[...history,{role:'user',content:q}]})
   : {answer:'商城知识库 · '+localAnswer(q)};
  if(version!==generation)return;
  void refreshSessions().catch(()=>{});
  messages.value.push({question:q,answer:result.answer,source:result.source,confirmation:result.confirmation,data:result.data,
   choices:result.items?.map(item=>({...item,quantity:1,saved:false}))});
  question.value='';
 }catch(e){
  if(version!==generation)return;
  if(e instanceof ApiError && (e.status===404 || e.status===429 || e.status===0 || e.status>=500)){
   messages.value.push({question:q,answer:'商城知识库 · '+localAnswer(q)});
   question.value='';
  }else{
   error.value='客服暂时无法回复，请稍后重试。';
  }
 }finally{
  pending.value=false;
  await nextTick();
  if(transcript.value)transcript.value.scrollTop=transcript.value.scrollHeight;
 }
}
</script>
<template>
 <button v-show="!visible" ref="launcher" class="support-launch" aria-label="商城客服" title="点击聊天，拖动可移动"
  :style="{right:`min(${offset.x}px, calc(100vw - 64px))`,bottom:`min(${offset.y}px, calc(100dvh - 64px))`}"
  @pointerdown="start" @pointermove="move" @pointerup="finish" @pointercancel="finish" @lostpointercapture="finish" @click="open">
  <svg aria-hidden="true" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7"><path d="M4 5h16v11H9l-5 4z"/><path d="M8 10h8m-8 3h5"/></svg>
 </button>
 <section v-show="visible" ref="support" role="dialog" tabindex="-1" class="support-window"
  aria-labelledby="support-title" @keydown.esc.stop="hide"
  :style="position ? {left:`min(${position.left}px, max(0px, calc(100vw - 320px)))`,top:`min(${position.top}px, max(0px, calc(100dvh - 300px)))`,right:'auto',bottom:'auto',maxWidth:`calc(100vw - min(${position.left}px, max(0px, calc(100vw - 320px))))`,maxHeight:`calc(100dvh - min(${position.top}px, max(0px, calc(100dvh - 300px))))`} : undefined">
  <header @pointerdown="startWindow" @pointermove="moveWindow" @pointerup="endWindow" @pointercancel="endWindow" @lostpointercapture="endWindow">
   <div><p class="chat-brand">SNKR//DROP</p><h2 id="support-title">商城客服</h2></div>
   <div class="window-actions">
    <button type="button" class="new-conversation" :disabled="pending||!!savingSku" @click="newConversation">新会话</button>
    <button type="button" aria-label="最小化聊天" title="最小化" @click="hide">−</button>
    <button type="button" aria-label="关闭聊天" title="关闭" @click="hide">×</button>
   </div>
  </header>

  <label v-if="props.session">历史会话
   <select :value="conversation" :disabled="pending||!!savingSku||historyLoading" @change="selectConversation(($event.target as HTMLSelectElement).value)">
    <option :value="conversation">当前会话</option>
    <option v-for="(item,index) in sessions.filter(s=>s.id!==conversation)" :key="item.id" :value="item.id">会话 {{sessions.length-index}} · {{item.turn_count}} 轮</option>
   </select>
  </label>
  <p v-if="historyLoading" role="status">正在恢复聊天记录…</p>
  <button v-if="nextBefore" type="button" :disabled="pending||historyLoading" @click="selectConversation(conversation,true)">加载更早记录</button>
  <div ref="transcript" role="log" aria-label="聊天记录" class="transcript">
   <div class="chat-row"><span class="chat-avatar" aria-label="客服">客</span><p class="reply">你好！想了解抢购、收货、支付，还是订单操作？也可以说「把 42 码跑步鞋加入购物车」。</p></div>
   <div v-for="(entry,index) in messages" :key="index">
    <div class="chat-row customer"><p class="question">{{entry.question}}</p><span class="chat-avatar" aria-label="你">你</span></div>
    <div class="chat-row"><span class="chat-avatar" aria-label="客服">客</span><p class="reply">{{entry.answer}}</p></div>
    <p v-if="entry.source">依据：{{entry.source}}</p>
    <button v-if="entry.confirmation" type="button" :disabled="pending" @click="confirmAction(entry)">确认提交</button>
    <template v-if="entry.data">
     <p v-if="entry.data.id">单号：{{entry.data.id}}</p>
     <p v-if="entry.data.status">状态：{{entry.data.status}}</p>
     <p v-if="entry.data.amount_fen">订单金额：¥{{money(String(entry.data.amount_fen))}}</p>
     <p v-if="entry.data.tracking">物流：{{entry.data.carrier}} {{entry.data.tracking}}</p>
     <div v-for="order in (entry.data.items as Record<string,unknown>[] || [])" :key="String(order.userCouponId || order.id || order.sku_id)">
      <template v-if="order.userCouponId"><p>{{order.title}} · ¥{{money(String(order.faceFen))}} · {{order.stateLabel || order.state}}</p><p>门槛 ¥{{money(String(order.thresholdFen))}} · <a href="#/shop/coupons/wallet">查看优惠券详情</a></p></template>
      <p v-else>{{order.id || order.title}} {{order.status || ''}}</p>
     </div>
    </template>
    <div v-for="choice in entry.choices" :key="choice.skuId" class="cart-choice">
     <img v-if="choice.imageUrl" class="product-picture" :src="choice.imageUrl" :alt="choice.title" loading="lazy" width="240" height="180">
     <strong>{{choice.title}}</strong>
     <p>{{choice.colorway}} · EU {{choice.sizeEu || '未标注'}} · ¥{{money(choice.priceFen)}}</p>
     <label>购物车数量 <select v-model.number="choice.quantity" :disabled="choice.saved || !!savingSku">
      <option v-for="n in Math.min(10,Number(choice.unallocatedStock))" :key="n" :value="n">{{n}}</option>
     </select></label>
     <button type="button" class="secondary" :disabled="choice.saved || !!savingSku" @click="addChoice(choice)">
      {{choice.saved?'已加入购物车':'确认加购'}}
     </button>
    </div>
   </div>
   <template v-if="pending">
    <div class="chat-row customer"><p class="question">{{question}}</p><span class="chat-avatar" aria-label="你">你</span></div>
    <div class="chat-row"><span class="chat-avatar" aria-label="客服">客</span><p class="reply">正在回复…</p></div>
   </template>
  </div>
  <footer class="chat-footer">
  <SupportCases v-if="session" :session="session" />
  <p v-if="error" role="alert">{{error}}</p>
  <form @submit.prevent="ask"><input aria-label="你的问题" placeholder="输入消息…" v-model="question" :disabled="pending" required maxlength="200"><button class="button" :disabled="pending">{{pending ? '正在回复…' : '发送'}}</button></form>
  <a href="#/orders" @click="hide()">查看我的订单</a> · <a href="#/shop/cart" @click="hide()">查看购物车</a>
  </footer>
 </section>
</template>
<style scoped>
.support-launch{position:fixed;z-index:45;display:grid;place-items:center;width:56px;height:56px;border:1px solid #fff;border-radius:50%;background:#171717;color:#fff;box-shadow:0 4px 16px #0003;touch-action:none;cursor:grab}
.support-launch:active{cursor:grabbing}
 .support-window{
 position:fixed;right:16px;bottom:16px;z-index:60;
 display:flex;flex-direction:column;
 width:min(660px,calc(100vw - 24px));height:min(680px,calc(100dvh - 24px));
 min-width:min(320px,100vw);min-height:min(300px,100dvh);
 max-width:100vw;max-height:100dvh;
 resize:both;overflow:hidden;background:white;color:#141414;
 border:1px solid #ddd;border-radius:18px;box-shadow:0 18px 70px #0004;
 }
 header{display:flex;justify-content:space-between;align-items:center;gap:12px;padding:12px 16px;background:#181818;color:white;cursor:move;touch-action:none;user-select:none}
 header h2{margin:0;font-size:21px}
 .chat-brand{margin:0;font-size:11px;letter-spacing:.12em;color:#ddd}
 .window-actions{display:flex;gap:4px}
 .window-actions button{width:44px;height:44px;border:0;border-radius:50%;background:#333;color:white;font-size:24px}
 .window-actions .new-conversation{width:auto;min-width:76px;padding:0 12px;border-radius:22px;font-size:13px;white-space:nowrap;flex-shrink:0}
 @media(max-width:480px){.support-window{right:8px;bottom:8px;width:calc(100vw - 16px)}}
form{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:8px;margin-bottom:8px}
form .button{min-height:44px;padding:0 16px}
.chat-footer{padding:12px 16px;border-top:1px solid #ddd}
.chat-footer a{text-decoration:underline}
.transcript{flex:1;min-height:0;padding:8px 16px;background:#fafafa;overflow:auto;overflow-wrap:anywhere}
.question,.reply{padding:10px 12px;margin:8px 0;border-radius:12px;background:#f3f3f3}
.question{background:#222;color:#fff;margin-left:24px}.reply{margin-right:24px}
.chat-row{display:flex;align-items:flex-start;gap:8px;margin:12px 0}
.customer{justify-content:flex-end}
.chat-avatar{display:grid;place-items:center;width:32px;height:32px;flex:0 0 32px;border-radius:50%;background:#eee;color:#111}
.chat-row p{margin:0;max-width:calc(100% - 40px);white-space:pre-wrap}
.cart-choice{margin:8px 0 8px 40px;padding:12px;border:1px solid #ddd;border-radius:10px;background:white}
.product-picture{display:block;width:100%;max-width:280px;height:180px;object-fit:contain;background:#f5f5f5;margin-bottom:12px}
.cart-choice label{display:inline-flex;align-items:center;gap:6px;margin-right:8px}
.cart-choice select{width:auto}
.cart-choice button{min-height:44px}
</style>
