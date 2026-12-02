<script setup lang="ts">
/** 结算选券只展示后端适用性；商品或身份变化立即撤销旧报价，提交仍由服务端复核。 */
import {ref,watch} from 'vue';
import {api,money,message,type Session} from './api';
const props=defineProps<{session:Session|null;items:{skuId:string;quantity:string}[];disabled?:boolean;seckill?:{activityId:string;skuId:string}}>();
type CouponSelection={userCouponId:string;quoteHash:string;goodsAmountFen:string;couponDiscountFen:string;payableAmountFen:string};
const emit=defineEmits<{change:[value:CouponSelection|null];pending:[value:boolean]}>();
type Option={userCouponId:string;title:string;available:boolean;reasonCode?:string;discountFen?:string};
const options=ref<Option[]>([]),before=ref<string|null>(null),loading=ref(false),error=ref(''),selected=ref('');
watch(loading,value=>emit('pending',value),{flush:'sync'});
let generation=0,userChoice=false;
const recommended=ref('');
const reasons:Record<string,string>={COUPON_NOT_AVAILABLE:'已使用、被其他订单占用或已过期',COUPON_NOT_VALID_NOW:'不在有效期内',COUPON_SCOPE_MISMATCH:'不适用于当前商品',COUPON_THRESHOLD_NOT_MET:'适用商品金额未达到门槛',COUPON_SECKILL_DISABLED:'不支持秒杀商品'};
async function load(more=false){
 const version=generation;if(!props.session||!props.items.length)return;
 loading.value=true;error.value='';
 try{
  const page=await api<{items:Option[];nextBefore:string|null;recommended?:Option|null}>(props.seckill?'/api/shop/seckill/coupons':'/api/shop/checkout/coupons',props.session,{...(props.seckill||{items:props.items}),...(more&&before.value?{before:before.value}:{})});
  if(version!==generation)return;
  options.value=[...new Map((more?[...options.value,...page.items]:page.items).map(x=>[x.userCouponId,x])).values()];before.value=page.nextBefore;
  if(!more){
   recommended.value=page.recommended?.userCouponId||'';
   if(page.recommended&&!options.value.some(x=>x.userCouponId===page.recommended!.userCouponId))options.value.unshift(page.recommended);
   if(page.recommended&&!userChoice)await choose(page.recommended.userCouponId,true);
  }
 }catch(e){if(version===generation)error.value=message(e);}
 finally{if(version===generation)loading.value=false;}
}
async function choose(id:string,automatic=false){
 if(!automatic)userChoice=true;
 selected.value=id;emit('change',null);if(!id)return;
 const version=++generation;loading.value=true;error.value='';
 try{
  const quote=await api<Omit<CouponSelection,'userCouponId'> & {discountFen?:string}>(props.seckill?'/api/shop/seckill/quote':'/api/shop/checkout/quote',props.session,{...(props.seckill||{items:props.items}),userCouponId:id});
  if(version===generation)emit('change',{...quote,couponDiscountFen:quote.couponDiscountFen??quote.discountFen??'0',userCouponId:id});
 }catch(e){if(version===generation){selected.value='';error.value=message(e);}}
 finally{if(version===generation)loading.value=false;}
}
watch(()=>`${props.session?.userId}:${JSON.stringify(props.items)}:${JSON.stringify(props.seckill)}`,()=>{
 generation++;userChoice=false;recommended.value='';loading.value=false;selected.value='';options.value=[];before.value=null;emit('change',null);void load();
},{immediate:true});
</script>
<template>
 <fieldset class="coupon-select" :disabled="disabled||loading">
  <legend>优惠券</legend>
  <label><input type="radio" name="checkout-coupon" :checked="!selected" @change="choose('')">不使用优惠券</label>
  <label v-for="c in options" :key="c.userCouponId" :class="{unavailable:!c.available}">
   <input type="radio" name="checkout-coupon" :checked="selected===c.userCouponId" :disabled="!c.available" @change="choose(c.userCouponId)">
   <span>{{c.title}}<small v-if="recommended===c.userCouponId">推荐 · 当前实际优惠最多</small><small>{{c.available?'可减 ¥'+money(c.discountFen||'0'):(reasons[c.reasonCode||'']||'暂不可用，请刷新后重试')}}</small></span>
  </label>
  <p v-if="loading" role="status">正在核对优惠…</p>
  <p v-else-if="!options.length&&!error" class="muted">暂无可用于本次购买的优惠券。<a href="#/shop/coupons">去领券</a></p>
  <p v-if="error" role="alert">{{error}} <button type="button" @click="load()">重新查询</button></p>
  <button v-if="before" type="button" class="secondary" @click="load(true)">加载更多优惠券</button>
 </fieldset>
</template>
<style scoped>
.coupon-select{border:0;padding:0;min-width:0;margin:0}.coupon-select legend{font-weight:700;margin-bottom:12px}.coupon-select label{display:flex;align-items:center;flex-direction:row;text-align:left;gap:12px;padding:12px 0;min-height:44px}.coupon-select input{accent-color:#111;width:18px;height:18px;flex:none;margin:0;padding:0}.coupon-select small{display:block;color:#626262;margin-top:4px}.coupon-select .unavailable{color:#777}.coupon-select p{font-size:14px}.coupon-select a{text-decoration:underline}.coupon-select input:focus-visible{outline:3px solid #111;outline-offset:4px}
</style>
