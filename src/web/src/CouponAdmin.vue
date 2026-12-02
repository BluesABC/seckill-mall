<script setup lang="ts">
/** 优惠券运营工作区；发布不改规则，批次重试沿用持久ID，权限仍由后端裁决。 */
import {reactive,ref,watch} from 'vue';
import {api,money,date,message,type Session} from './api';
const props=defineProps<{session:Session}>();
type Template={id:string;title:string;face_fen:string;threshold_fen:string;scope_kind:string};
type Campaign={id:string;template_id:string;mode:string;state:string;total_count:string;issued_count:string;claim_from_ms:string;claim_until_ms:string};
type Batch={batch:{id:string;state:string;reason:string};items:{userId:string;state:string;failureCode:string|null}[]};
const templates=ref<Template[]>([]),campaigns=ref<Campaign[]>([]),templateBefore=ref(''),campaignBefore=ref('');
const busy=ref(false),error=ref(''),notice=ref(''),batch=ref<Batch|null>(null),batchId=ref('');
const rule=reactive({title:'',kind:'THRESHOLD',threshold:'',face:'',scopeKind:'ALL',targets:'',allowSeckill:false,from:'',until:''});
const campaign=reactive({templateId:'',mode:'PUBLIC',totalCount:'',from:'',until:''});
const direct=reactive({campaignId:'',reason:'',users:''});
const modes:Record<string,string>={PUBLIC:"公开领取",FLASH:"限时抢券",DIRECT:"定向发放"};
const states:Record<string,string>={DRAFT:"草稿",ACTIVE:"进行中",STOPPED:"已停止",ENDED:"已结束"};
let generation=0;
function fen(value:string){
 if(!/^(0|[1-9]\d{0,15})(\.\d{1,2})?$/.test(value))throw Error('金额最多保留两位小数，请填写非负金额。');
 const [yuan,decimal='']=value.split('.');return (BigInt(yuan||'0')*100n+BigInt(decimal.padEnd(2,'0'))).toString();
}
function timestamp(value:string){const n=new Date(value).getTime();if(!Number.isSafeInteger(n)||n<=0)throw Error('请填写有效时间。');return String(n);}
async function lists(kind:'templates'|'campaigns',more=false){
 const version=generation;const cursor=kind==='templates'?templateBefore.value:campaignBefore.value;
 const page=await api<{items:Template[]|Campaign[];nextBefore:string}>(`/api/admin/coupon-${kind}?limit=20${more&&cursor?'&before='+cursor:''}`,props.session);
 if(version!==generation)return;
 if(kind==='templates'){templates.value=more?[...templates.value,...page.items as Template[]]:page.items as Template[];templateBefore.value=page.nextBefore;}
 else{campaigns.value=more?[...campaigns.value,...page.items as Campaign[]]:page.items as Campaign[];campaignBefore.value=page.nextBefore;}
}
async function run(action:()=>Promise<unknown>,success=''){
 if(busy.value)return;const version=generation;busy.value=true;error.value='';notice.value='';
 try{await action();if(version===generation)notice.value=success;}
 catch(e){if(version===generation)error.value=message(e);}
 finally{if(version===generation)busy.value=false;}
}
function createTemplate(){void run(async()=>{
 const body={title:rule.title,kind:rule.kind,thresholdFen:rule.kind==='AMOUNT'?'0':fen(rule.threshold),faceFen:fen(rule.face),scopeKind:rule.scopeKind,scopeTargets:rule.scopeKind==='ALL'?[]:rule.targets.split(/[，,\n]+/).map(x=>x.trim()).filter(Boolean),allowSeckill:rule.allowSeckill,validFromMs:timestamp(rule.from),validUntilMs:timestamp(rule.until)};
 const result=await api<{templateId:string}>('/api/admin/coupon-templates',props.session,body);
 campaign.templateId=result.templateId;await lists('templates');
 },'模板已创建，可为它建立发放活动。若需要改规则，请创建新模板。');}
function createCampaign(){void run(async()=>{
 const result=await api<{campaignId:string}>('/api/admin/coupon-campaigns',props.session,{templateId:campaign.templateId,mode:campaign.mode,totalCount:campaign.totalCount,claimFromMs:timestamp(campaign.from),claimUntilMs:timestamp(campaign.until)});
 if(campaign.mode==='DIRECT')direct.campaignId=result.campaignId;
 await lists('campaigns');
 },'活动已保存为草稿。确认额度和时间后再发布。');}
function change(c:Campaign,publish:boolean){
 if(!window.confirm(`${publish?'发布':'停止领取'}活动 ${c.id}？${publish?'请确认额度和领取时间。':'已领券继续有效，已受理请求仍会收敛。'}`))return;
 void run(async()=>{
  await api(`/api/admin/coupon-campaigns/${c.id}/${c.mode==='FLASH'?'flash/'+(publish?'publish':'stop'):'state'}`,props.session,c.mode==='FLASH'?{}:{state:publish?'ACTIVE':'STOPPED'});
  await lists('campaigns');
 },publish?'活动已发布。':'活动已停止领取。');
}
function issue(){void run(async()=>{
 const userIds=[...new Set(direct.users.split(/[，,\s]+/).filter(Boolean))];
 if(!userIds.length||userIds.length>100||userIds.some(id=>!/^[1-9]\d{0,18}$/.test(id)))throw Error('请填写1到100个有效用户ID。');
 const body={campaignId:direct.campaignId,reason:direct.reason,userIds};
 const key=`coupon.admin.batch.${props.session.userId}.${JSON.stringify(body)}`;
 let id=sessionStorage.getItem(key);if(!id){id=crypto.randomUUID();sessionStorage.setItem(key,id);}
 batchId.value=id;
 batch.value=await api<Batch>('/api/admin/coupon-issue-batches',props.session,{batchId:id,...body});
 },'发券批次已处理。请核对逐人结果，失败项可沿原批次续跑。');}
function queryBatch(retry=false){void run(async()=>{
 if(!/^[0-9a-f-]{36}$/.test(batchId.value))throw Error('请填写有效批次ID。');
 batch.value=await api<Batch>(`/api/admin/coupon-issue-batches/${batchId.value}${retry?'/retry':''}`,props.session,retry?{}:undefined);
 });}
watch(()=>props.session.userId,()=>{generation++;busy.value=false;templates.value=[];campaigns.value=[];batch.value=null;batchId.value='';void run(()=>Promise.all([lists('templates'),lists('campaigns')]));},{immediate:true});
</script>
<template>
 <section class="container page-section coupon-admin" data-ui>
  <header><div><h1>优惠券管理</h1><p>先创建规则模板，再发布活动。定向发放与公开领取共享活动额度。</p></div><a class="secondary" href="#/admin">返回商城管理</a></header>
  <p v-if="error" class="error" role="alert">{{error}} 请先查询操作结果，避免重复创建。</p><p v-if="notice" role="status">{{notice}}</p><p v-if="busy" role="status">正在处理…</p>
  <div class="admin-forms">
   <form @submit.prevent="createTemplate"><h2>1. 创建规则模板</h2><label>券名称<input v-model="rule.title" required maxlength="100"></label><label>券类型<select aria-label="券类型" v-model="rule.kind"><option value="THRESHOLD">满减券</option><option value="AMOUNT">无门槛金额券</option></select></label><label v-if="rule.kind==='THRESHOLD'">使用门槛（元）<input v-model="rule.threshold" inputmode="decimal" required></label><label>优惠金额（元）<input v-model="rule.face" inputmode="decimal" required></label><label>适用范围<select aria-label="适用范围" v-model="rule.scopeKind"><option value="ALL">全场商品</option><option value="GOODS">指定商品</option><option value="CATEGORY">指定分类</option></select></label><label v-if="rule.scopeKind!=='ALL'">{{rule.scopeKind==='GOODS'?'商品ID':'分类名称'}}（逗号或换行分隔）<textarea v-model="rule.targets" required></textarea></label><label class="check"><input v-model="rule.allowSeckill" type="checkbox">允许秒杀商品使用</label><label>生效时间<input v-model="rule.from" type="datetime-local" required></label><label>失效时间<input v-model="rule.until" type="datetime-local" required></label><button class="button" :disabled="busy">创建模板</button></form>
   <form @submit.prevent="createCampaign"><h2>2. 创建发放活动</h2><label>规则模板<select aria-label="规则模板" v-model="campaign.templateId" required><option value="">请选择</option><option v-for="t in templates" :key="t.id" :value="t.id">{{t.id}} · {{t.title}} · ¥{{money(t.face_fen)}}</option></select></label><button v-if="templateBefore" class="secondary" type="button" :disabled="busy" @click="run(()=>lists('templates',true))">加载更多模板</button><label>发放方式<select aria-label="发放方式" v-model="campaign.mode"><option value="PUBLIC">公开领取</option><option value="FLASH">限时抢券</option><option value="DIRECT">定向发放</option></select></label><label>发放总量（张）<input v-model="campaign.totalCount" inputmode="numeric" pattern="[1-9][0-9]*" required></label><label>领取开始<input v-model="campaign.from" type="datetime-local" required></label><label>领取结束<input v-model="campaign.until" type="datetime-local" required></label><p>活动创建后为草稿，须在下方列表发布。</p><button class="button" :disabled="busy">保存活动草稿</button></form>
  </div>
  <div class="section-title"><h2>发放活动</h2><button class="secondary" :disabled="busy" @click="run(()=>lists('campaigns'))">刷新活动</button></div>
  <div class="table-scroll" tabindex="0" aria-label="优惠券活动列表"><table><thead><tr><th>活动 / 模板</th><th>方式 / 状态</th><th class="numeric">已发 / 总量</th><th>领取时间</th><th>操作</th></tr></thead><tbody><tr v-for="c in campaigns" :key="c.id"><td>{{c.id}} / {{c.template_id}}</td><td>{{modes[c.mode]||c.mode}} · {{states[c.state]||c.state}}</td><td class="numeric">{{c.issued_count}} / {{c.total_count}}</td><td>{{date(c.claim_from_ms)}} — {{date(c.claim_until_ms)}}</td><td><button v-if="c.state==='DRAFT'||(c.mode==='FLASH'&&c.state==='ACTIVE')" class="secondary" :disabled="busy" @click="change(c,true)">{{c.state==='DRAFT'?'发布':'核对并恢复发布'}}</button><button v-if="['DRAFT','ACTIVE'].includes(c.state)" class="secondary" :disabled="busy" @click="change(c,false)">停止领取</button><button v-if="c.mode==='DIRECT'" class="secondary" @click="direct.campaignId=c.id">选择发券</button></td></tr></tbody></table></div><p v-if="!campaigns.length&&!busy">暂无活动。</p><button v-if="campaignBefore" class="secondary" :disabled="busy" @click="run(()=>lists('campaigns',true))">加载更多活动</button>
  <div class="admin-forms batch-section">
   <form @submit.prevent="issue"><h2>3. 定向发券</h2><label>定向活动ID<input v-model="direct.campaignId" required pattern="[1-9][0-9]*"></label><label>发放原因<textarea v-model="direct.reason" required maxlength="300"></textarea></label><label>用户ID（最多100人，逗号或换行分隔）<textarea v-model="direct.users" required></textarea></label><p>每人每活动最多一张；网络中断后同一内容保留原批次ID。</p><button class="button" :disabled="busy">提交发券批次</button></form>
   <div class="batch-result"><h2>批次结果与恢复</h2><label>批次ID<input v-model="batchId" maxlength="36"></label><div class="batch-actions"><button class="secondary" :disabled="busy||!batchId" @click="queryBatch()">查询结果</button><button class="secondary" :disabled="busy||!batchId" @click="queryBatch(true)">续跑失败项</button></div><template v-if="batch"><p>{{batch.batch.state==='COMPLETED'?'全部发放成功':'存在未成功目标，请查看原因'}} · {{batch.batch.reason}}</p><ul><li v-for="i in batch.items" :key="i.userId">用户 {{i.userId}} · {{i.state==='SUCCEEDED'?'已到账':i.state==='PENDING'?'待处理':'失败'}} <span v-if="i.failureCode">（{{i.failureCode}}）</span></li></ul></template></div>
  </div>
 </section>
</template>
<style scoped>
.coupon-admin{max-width:1280px}.coupon-admin header,.section-title{display:flex;align-items:center;justify-content:space-between;gap:24px}.coupon-admin h1{font-size:32px}.coupon-admin h2{font-size:22px;margin:0 0 20px}.coupon-admin p{color:#626262;line-height:1.7}.admin-forms{display:grid;grid-template-columns:1fr 1fr;gap:32px;margin:32px 0}.admin-forms form,.batch-result{padding:28px;background:#f5f5f5;min-width:0}.coupon-admin label{display:flex;flex-direction:column;gap:8px;margin:16px 0;font-size:14px}.coupon-admin :is(input,select,textarea){padding:12px;border:1px solid #aaa;background:#fff;color:#111;font:inherit;max-width:100%;min-width:0}.coupon-admin textarea{min-height:88px;resize:vertical}.coupon-admin .check{flex-direction:row;align-items:center}.check input{width:18px;height:18px;accent-color:#111}.coupon-admin button{min-height:44px}.section-title{margin-top:40px}.table-scroll{overflow:auto;max-width:100%}table{width:100%;min-width:700px;border-collapse:collapse}th,td{padding:16px 12px;text-align:left;border-bottom:1px solid #ddd;font-size:14px}td button{margin:4px}.numeric{text-align:right;font-variant-numeric:tabular-nums}.batch-actions{display:flex;flex-wrap:wrap;gap:12px}.batch-result li{padding:10px 0;overflow-wrap:anywhere}.coupon-admin :is(input,select,textarea,button,a,.table-scroll):focus-visible{outline:3px solid #111;outline-offset:3px}@media(max-width:760px){.admin-forms{grid-template-columns:1fr;gap:24px}.admin-forms form,.batch-result{padding:20px}.coupon-admin header{align-items:flex-start}.coupon-admin h1{font-size:26px}.coupon-admin header>a{white-space:nowrap;font-size:13px}}
</style>
