/** 隔离页面交互与响应式检查；API fixture不冒充真实交易或MQ验收。 */
import {createServer} from 'node:http';
import {readFile,mkdir,writeFile} from 'node:fs/promises';
import assert from 'node:assert/strict';
import {chromium,expect} from '../../build/wsl/browser/node_modules/@playwright/test/index.mjs';
const out='tests/reports/wsl/coupons-ui';await mkdir(out,{recursive:true});
const server=createServer(async(req,res)=>{
 try{const path=new URL(req.url,'http://localhost').pathname;const file=path==='/'?'/index.html':path;
  if(file.includes('..'))throw Error('invalid path');
  res.setHeader('Content-Type',file.endsWith('.js')?'application/javascript':file.endsWith('.css')?'text/css':file.endsWith('.webp')?'image/webp':'text/html');
  res.end(await readFile('build/wsl/web/dist'+file));
 }catch{res.statusCode=404;res.end();}
});
await new Promise(r=>server.listen(0,'127.0.0.1',r));
const origin='http://127.0.0.1:'+server.address().port;
const browser=await chromium.launch({headless:true,args:['--no-sandbox']});
try{
 const context=await browser.newContext();
 await context.addInitScript(()=>sessionStorage.setItem('shijian.session',JSON.stringify({userId:'7',role:'USER',token:'a'.repeat(64),expiresAtMs:String(Date.now()+3600000)})));
 const coupon='11111111-1111-1111-1111-111111111111',claims=[],precheckouts=[];let abortClaim=true,checkout,buyBody;
 const now=Date.now();
 const fixture={campaignId:'1',title:'跑步鞋满减券',faceFen:'5000',thresholdFen:'50000',state:'ACTIVE',mode:'PUBLIC',scopeKind:'ALL',allowSeckill:false,validFromMs:String(now-1000),validUntilMs:String(now+86400000)};
 await context.route('**/api/**',async route=>{
  const request=route.request(),url=new URL(request.url()),path=url.pathname;let data={items:[]};
  if(path==='/api/goods'||path==='/api/goods/8')data={items:[{goodsId:'8',skuId:'9',title:'AERO/01',description:'跑步鞋',category:'RUN',priceFen:'79900',sizeEu:'42',unallocatedStock:'10',imageUrl:'/assets/nike/DM0032-045.webp'}]};
  else if(path==='/api/activities')data={items:[{activityId:'5',skuId:'9',title:'AERO/01',name:'跑步发售',status:'ACTIVE',priceFen:'60000',availableStock:'5',initialStock:'5',startsAtMs:String(now-1000),endsAtMs:String(now+3600000),imageUrl:'/assets/nike/DM0032-045.webp'}]};
  else if(path==='/api/seckill/info')data={state:'ACTIVE',stockAvailable:true,startsAtMs:String(now-1000),endsAtMs:String(now+3600000),serverTimeMs:String(Date.now())};
  else if(path==='/api/seckill/captcha')data={captchaId:'fixture',mode:'accessible',challengeText:'一加一等于多少？',expiresAtMs:String(Date.now()+60000)};
  else if(path==='/api/shop/seckill/coupons')data={items:[{userCouponId:coupon,title:'秒杀跑步券',available:true,discountFen:'5000'},{userCouponId:'22222222-2222-2222-2222-222222222222',title:'普通专用券',available:false,reasonCode:'COUPON_SECKILL_DISABLED'}],nextBefore:null,recommended:{userCouponId:coupon,title:'秒杀跑步券',available:true,discountFen:'5000'}};
  else if(path==='/api/shop/seckill/quote')data={goodsAmountFen:'60000',discountFen:'5000',payableAmountFen:'55000',quoteHash:'c'.repeat(64)};
  else if(path==='/api/shop/seckill/checkout'){precheckouts.push(request.postDataJSON());if(precheckouts.length===1)return route.abort('failed');data={status:'READY'};}
  else if(path==='/api/seckill/token')data={captchaToken:'fixture',activityToken:'fixture'};
  else if(path==='/api/seckill/buy'){buyBody=request.postDataJSON();data={state:'QUEUED'};}
  else if(path==='/api/order/status')data={requestState:'QUEUED',orderState:null,orderId:null,amountFen:null};
  else if(path==='/api/coupons/campaigns')data={items:[fixture],nextBefore:null};
  else if(path==='/api/me/coupons')data={items:[{...fixture,userCouponId:coupon,state:'AVAILABLE'}],nextBefore:null};
  else if(path==='/api/me/coupon-notifications')data={items:[{id:coupon,title:'跑步鞋满减券已到账',createdAtMs:String(now),readAtMs:null}],nextBefore:null};
  else if(path.endsWith('/claims')){
   claims.push(request.postDataJSON());if(abortClaim){abortClaim=false;return route.abort('failed');}
   data={state:'SUCCEEDED',requestId:claims.at(-1).requestId,userCouponId:coupon};
  }
  else if(path==='/api/shop/cart')data={items:[{skuId:'9',title:'AERO/01',quantity:'1',sizeEu:'42',priceFen:'79900',stock:'10',imageUrl:'/assets/nike/DM0032-045.webp'}]};
  else if(path==='/api/shop/addresses')data={items:[{id:'1',recipient:'测试收货人',phone:'13800000000',address:'测试地址 不寄送实物'}]};
  else if(path==='/api/shop/checkout/coupons')data={items:[{userCouponId:coupon,title:'跑步鞋满减券',available:true,discountFen:'5000'},{userCouponId:'22222222-2222-2222-2222-222222222222',title:'篮球分类券',available:false,reasonCode:'COUPON_SCOPE_MISMATCH'}],nextBefore:null,recommended:{userCouponId:coupon,title:'跑步鞋满减券',available:true,discountFen:'5000'}};
  else if(path==='/api/shop/checkout/quote')data={goodsAmountFen:'79900',couponDiscountFen:'5000',payableAmountFen:'74900',quoteHash:'b'.repeat(64)};
  else if(path==='/api/shop/checkout'){checkout=request.postDataJSON();data={id:coupon};}
  else if(path==='/api/payments/config')data={provider:'MOCK'};
  else if(path==='/api/auth/profile')data={username:'优惠券验收',role:'USER',createdAtMs:String(now)};
  await route.fulfill({json:data});
 });
 const page=await context.newPage();const errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.goto(origin+'/#/shop/coupons');
 await page.getByRole('button',{name:'立即领取',exact:true}).click();
 await expect(page.getByRole('alert')).toContainText('原请求已保留');
 await page.getByRole('button',{name:'原请求重试',exact:true}).click();
 await expect(page.getByRole('status').filter({hasText:'优惠券已到账'})).toBeVisible();
 assert.equal(claims.length,2);assert.equal(claims[0].requestId,claims[1].requestId);
 for(const width of [1440,768,390]){
  await page.setViewportSize({width,height:1000});await page.screenshot({path:`${out}/center-${width}.png`,fullPage:true});
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'No horizontal overflow');
 }
 await page.getByRole('link',{name:'我的优惠券',exact:true}).click();await expect(page.getByText('待使用',{exact:true}).last()).toBeVisible();
 await page.getByRole('link',{name:'到账通知',exact:true}).click();await page.getByRole('button',{name:'标为已读'}).click();await expect(page.getByText(/· 已读/)).toBeVisible();
 await page.goto(origin+'/#/shop/cart');
 await expect(page.getByText('不适用于当前商品',{exact:true})).toBeVisible();
 await expect(page.getByLabel('跑步鞋满减券')).toBeChecked();
 await expect(page.locator('.commerce-summary')).toContainText('749.00');
 await page.getByLabel('不使用优惠券',{exact:true}).check();await expect(page.locator('.commerce-summary')).not.toContainText('749.00');
 await page.getByLabel('跑步鞋满减券').check();await expect(page.locator('.commerce-summary')).toContainText('749.00');
 await page.screenshot({path:out+'/checkout-390.png',fullPage:true});
 await page.getByRole('button',{name:'提交订单，前往模拟支付'}).click();
 await expect.poll(()=>checkout?.userCouponId).toBe(coupon);assert.equal(checkout.quoteHash,'b'.repeat(64));
 await page.goto(origin+'/#/product/8/9');
 await page.getByRole('button',{name:'尺码 42',exact:true}).click();await page.getByRole('button',{name:/^立即抢购/}).click();
 let dialog=page.getByRole('dialog');await expect(dialog.getByText('不支持秒杀商品',{exact:true})).toBeVisible();
 await dialog.getByLabel('秒杀跑步券').check();await expect(dialog.getByText(/预计实付 ¥550.00/)).toBeVisible();
 await page.screenshot({path:out+'/seckill-390.png',fullPage:true});
 await dialog.getByLabel('验证码',{exact:true}).fill('2');await dialog.getByRole('button',{name:'验证并抢购',exact:true}).click();
 await expect(dialog.getByRole('alert')).toBeVisible();
 const first=precheckouts[0];assert.equal(first.userCouponId,coupon);assert.equal(first.quoteHash,'c'.repeat(64));
 await page.reload();await page.getByRole('button',{name:'尺码 42',exact:true}).click();await page.getByRole('button',{name:/^立即抢购/}).click();
 dialog=page.getByRole('dialog');await expect(dialog.getByText(/预计实付 ¥550.00/)).toBeVisible();
 await dialog.getByLabel('验证码',{exact:true}).fill('2');await dialog.getByRole('button',{name:'验证并抢购',exact:true}).click();
 await expect.poll(()=>buyBody?.requestId).toBe(first.requestId);assert.deepEqual(precheckouts[1],first);
 assert.deepEqual(errors,[]);
 await writeFile(out+'/result.json',JSON.stringify({passed:true,scope:'browser fixture only; real database/MQ validated separately',claimUnknownRetrySameRequest:true,wallet:true,notificationsRead:true,checkoutCoupon:true,recommendedDefaultAndOptOut:true,seckillCoupon:true,seckillPrepareUnknownReloadSameSnapshot:true,widths:[1440,768,390]},null,2));
}catch(error){const page=browser.contexts()[0]?.pages()[0];if(page){await page.screenshot({path:out+'/failure.png',fullPage:true});await writeFile(out+'/failure.html',await page.content());}throw error;}finally{await browser.close();await new Promise(r=>server.close(r));}
