<script setup lang="ts">
/** 用户查看申请、填写获批退货物流；管理员处理工单，金额结果由支付服务确认。 */
import {ref} from 'vue';
import {api,message,type Session} from './api';
const props=defineProps<{session:Session}>();
type Case={id:string;kind:string;state:string;reason:string;order_id:string|null;return_address:string|null;carrier:string|null;tracking:string|null};
const rows=ref<Case[]>([]),error=ref(''),busy=ref(false);
const carrier=ref(''),tracking=ref(''),address=ref('');
const states:Record<string,string>={SUBMITTED:'待审核',APPROVED:'已批准',REJECTED:'已拒绝',RETURNING:'退货运输中',RECEIVED:'已收货',REFUND_PENDING:'待处理退款',CLOSED:'已关闭'};
async function load(){
 busy.value=true;error.value='';
 try{rows.value=(await api<{items:Case[]}>(props.session.role==='ADMIN'?'/api/admin/support/cases':'/api/support/cases',props.session)).items;}
 catch(e){error.value=message(e);}finally{busy.value=false;}
}
async function act(row:Case,action:string){
 busy.value=true;error.value='';
 try{
  await api(props.session.role==='ADMIN'?`/api/admin/support/cases/${row.id}/${action}`:`/api/support/cases/${row.id}/tracking`,props.session,
   props.session.role==='ADMIN'?{returnAddress:address.value}:{carrier:carrier.value,tracking:tracking.value});
  await load();
 }catch(e){error.value=message(e);}finally{busy.value=false;}
}
</script>
<template>
 <details @toggle="(event)=>{if((event.target as HTMLDetailsElement).open)void load()}">
  <summary>售后申请与人工工单</summary>
  <p v-if="error" role="alert">{{error}}</p>
  <button class="secondary" type="button" :disabled="busy" @click="load">刷新工单</button>
  <p v-if="!rows.length">暂无工单。</p>
  <article v-for="row in rows" :key="row.id">
   <p>{{row.kind==='HUMAN'?'人工服务':row.kind==='RETURN'?'退货退款':'退款申请'}} · {{states[row.state] || row.state}}</p>
   <p>工单号：{{row.id}}</p><p v-if="row.order_id">订单号：{{row.order_id}}</p><p>{{row.reason}}</p>
   <p v-if="row.return_address">退货地址：{{row.return_address}}</p>
   <p v-if="row.tracking">{{row.carrier}}：{{row.tracking}}</p>
   <template v-if="session.role==='ADMIN'">
    <label v-if="row.kind==='RETURN' && row.state==='SUBMITTED'">退货地址<input v-model="address" maxlength="500"></label>
    <button class="secondary" v-if="row.state==='SUBMITTED'" :disabled="busy" @click="act(row,'approve')">审核通过</button>
    <button class="secondary" v-if="row.state==='SUBMITTED'" :disabled="busy" @click="act(row,'reject')">拒绝申请</button>
    <button class="secondary" v-if="row.state==='RETURNING'" :disabled="busy" @click="act(row,'receive')">确认收到退货</button>
    <button class="secondary" v-if="row.state==='RECEIVED'" :disabled="busy" @click="act(row,'refund-request')">转入退款处理</button>
    <button class="secondary" v-if="row.state==='REFUND_PENDING'" :disabled="busy" @click="act(row,'settle')">处理演示支付退款</button>
    <button class="secondary" v-if="row.kind==='HUMAN' && ['SUBMITTED','APPROVED'].includes(row.state)" :disabled="busy" @click="act(row,'close')">关闭工单</button>
   </template>
   <form v-else-if="row.kind==='RETURN' && row.state==='APPROVED'" @submit.prevent="act(row,'tracking')">
    <label>物流公司<input v-model="carrier" required maxlength="60"></label>
    <label>退货单号<input v-model="tracking" required maxlength="100"></label>
    <button class="secondary" :disabled="busy">提交退货物流</button>
   </form>
   <p v-if="row.state==='REFUND_PENDING'">等待支付退款处理，该状态不代表已到账。</p>
  </article>
 </details>
</template>
<style scoped>
details{margin:12px 0}summary{cursor:pointer}article{padding:12px 0;border-bottom:1px solid #ddd}p{overflow-wrap:anywhere}button{min-height:44px;margin:4px}label{display:block}input{max-width:100%}
</style>
