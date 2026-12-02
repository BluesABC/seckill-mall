/** 管理页面fixture验收；检查金额转换、批次重试与权限显隐，非真实发券证据。 */
import {createServer} from 'node:http';
import {readFile,mkdir,writeFile} from 'node:fs/promises';
import assert from 'node:assert/strict';
import {chromium,expect} from '../../build/wsl/browser/node_modules/@playwright/test/index.mjs';
const out='tests/reports/wsl/coupons-admin-ui';await mkdir(out,{recursive:true});
const server=createServer(async(req,res)=>{try{const path=new URL(req.url,'http://localhost').pathname;const file=path==='/'?'/index.html':path;if(file.includes('..'))throw Error();res.setHeader('Content-Type',file.endsWith('.js')?'application/javascript':file.endsWith('.css')?'text/css':'text/html');res.end(await readFile('build/wsl/web/dist'+file));}catch{res.statusCode=404;res.end();}});
await new Promise(r=>server.listen(0,'127.0.0.1',r));const origin='http://127.0.0.1:'+server.address().port;
const browser=await chromium.launch({headless:true,args:['--no-sandbox']});let page;
try{
 const context=await browser.newContext();
 await context.addInitScript(()=>sessionStorage.setItem('shijian.session',JSON.stringify({userId:'7',role:'ADMIN',token:'a'.repeat(64),expiresAtMs:String(Date.now()+3600000)})));
 let templates=[],campaigns=[],ruleBody,campaignBody;const batches=[];let firstBatch=true;let adminReads=0;
 await context.route('**/api/**',async route=>{
  const req=route.request(),path=new URL(req.url()).pathname;let data={items:[]};
  if(path==='/api/admin/coupon-templates'){
   if(req.method()==='POST'){ruleBody=req.postDataJSON();templates=[{id:'3',title:ruleBody.title,face_fen:ruleBody.faceFen,threshold_fen:ruleBody.thresholdFen,scope_kind:ruleBody.scopeKind}];data={templateId:'3'};}
   else{adminReads++;data={items:templates,nextBefore:''};}
  }else if(path==='/api/admin/coupon-campaigns'){
   if(req.method()==='POST'){campaignBody=req.postDataJSON();campaigns=[{id:'4',template_id:'3',mode:campaignBody.mode,state:'DRAFT',total_count:campaignBody.totalCount,issued_count:'0',claim_from_ms:campaignBody.claimFromMs,claim_until_ms:campaignBody.claimUntilMs}];data={campaignId:'4'};}
   else{adminReads++;data={items:campaigns,nextBefore:''};}
  }else if(path.endsWith('/state')){campaigns[0].state=req.postDataJSON().state;data={state:campaigns[0].state};}
  else if(path==='/api/admin/coupon-issue-batches'){
   const body=req.postDataJSON();batches.push(body);if(firstBatch){firstBatch=false;return route.abort('failed');}
   data={batch:{id:body.batchId,state:'PARTIAL',reason:body.reason},items:[{userId:'1',state:'SUCCEEDED',failureCode:null},{userId:'2',state:'FAILED',failureCode:'COUPON_SOLD_OUT'}]};
  }else if(path.endsWith('/retry'))data={batch:{id:batches.at(-1).batchId,state:'COMPLETED',reason:'活动补偿'},items:[{userId:'1',state:'SUCCEEDED',failureCode:null},{userId:'2',state:'SUCCEEDED',failureCode:null}]};
  else if(path==='/api/auth/profile')data={username:'运营验收',role:'ADMIN',createdAtMs:String(Date.now())};
  else if(path==='/api/payments/config')data={provider:'MOCK'};
  await route.fulfill({json:data});
 });
 page=await context.newPage();const errors=[];page.on('pageerror',e=>errors.push(e.message));page.on('dialog',d=>d.accept());
 await page.goto(origin+'/#/admin/coupons');const area=page.locator('.coupon-admin');
 await area.getByLabel('券名称',{exact:true}).fill('跑步会员券');
 await area.getByLabel('使用门槛（元）',{exact:true}).fill('500.00');
 await area.getByLabel('优惠金额（元）',{exact:true}).fill('50.25');
 await area.getByLabel('生效时间',{exact:true}).fill('2026-12-01T00:00');
 await area.getByLabel('失效时间',{exact:true}).fill('2027-01-01T00:00');
 await area.getByRole('button',{name:'创建模板',exact:true}).click();
 await expect.poll(()=>ruleBody?.faceFen).toBe('5025');assert.equal(ruleBody.thresholdFen,'50000');
 await expect(area.getByRole('status').filter({hasText:'模板已创建'})).toBeVisible();
 await area.getByLabel('发放方式',{exact:true}).selectOption('DIRECT');
 await area.getByLabel('发放总量（张）',{exact:true}).fill('100');
 await area.getByLabel('领取开始',{exact:true}).fill('2026-12-01T00:00');
 await area.getByLabel('领取结束',{exact:true}).fill('2026-12-31T00:00');
 await area.getByRole('button',{name:'保存活动草稿'}).click();
 await expect(area.getByRole('button',{name:'发布',exact:true})).toBeVisible();
 assert.equal(campaignBody.templateId,'3');assert.equal(campaignBody.mode,'DIRECT');
 await area.getByRole('button',{name:'发布',exact:true}).click();await expect(area.getByRole('button',{name:'发布',exact:true})).toBeHidden();
 await area.getByLabel('发放原因',{exact:true}).fill('活动补偿');
 await area.getByLabel('用户ID（最多100人，逗号或换行分隔）',{exact:true}).fill('1,2,2');
 await area.getByRole('button',{name:'提交发券批次'}).click();await expect(area.getByRole('alert')).toBeVisible();
 await area.getByRole('button',{name:'提交发券批次'}).click();await expect(area.getByText(/存在未成功目标/)).toBeVisible();
 assert.equal(batches[0].batchId,batches[1].batchId);assert.deepEqual(batches[1].userIds,['1','2']);
 await area.getByRole('button',{name:'续跑失败项'}).click();await expect(area.getByText(/全部发放成功/)).toBeVisible();
 for(const width of [1440,768,390]){await page.setViewportSize({width,height:1100});await page.screenshot({path:`${out}/admin-${width}.png`,fullPage:true});assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'No document horizontal overflow');}
 const reads=adminReads;
 await page.addInitScript(()=>sessionStorage.setItem('shijian.session',JSON.stringify({userId:'8',role:'USER',token:'b'.repeat(64),expiresAtMs:String(Date.now()+3600000)})));
 await page.reload();await expect(page.getByRole('heading',{name:'需要管理员账号'})).toBeVisible();assert.equal(adminReads,reads);
 assert.deepEqual(errors,[]);
 await writeFile(out+'/result.json',JSON.stringify({passed:true,scope:'browser fixture; backend authorization tested separately',moneyFenExact:true,templateAndCampaign:true,publish:true,batchSameIdRetry:true,batchDeduplicates:true,retryFailed:true,nonAdminHidden:true,widths:[1440,768,390]},null,2));
}catch(error){if(page){await page.screenshot({path:out+'/failure.png',fullPage:true});await writeFile(out+'/failure.html',await page.content());}throw error;}
finally{await browser.close();await new Promise(r=>server.close(r));}
