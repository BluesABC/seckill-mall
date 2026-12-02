/** 云端真实Cookie/客服历史浏览器验收，经SSH SOCKS；TLS校验保持启用。 */
import {readyForScreenshot} from './screenshot-ready.mjs';
import assert from 'node:assert/strict';
import {spawn} from 'node:child_process';
import {mkdtemp,copyFile,chmod,rm,mkdir,writeFile,readFile,readdir} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import net from 'node:net';
import {chromium,expect} from '../../build/wsl/browser/node_modules/@playwright/test/index.mjs';
const directory=await mkdtemp(tmpdir()+'/support-browser-');
let tunnel,browser;
try{
 // 临时Linux权限副本只用于既有SSH认证；结束后清理，不输出密钥。
 const key=directory+'/key';await copyFile('/mnt/c/Users/14106/.ssh/id_ed25519',key);await chmod(key,0o600);
 tunnel=spawn('ssh',['-N','-D','127.0.0.1:19088','-i',key,'-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','UserKnownHostsFile=/mnt/c/Users/14106/.ssh/known_hosts','-o','ExitOnForwardFailure=yes','root@1.12.76.148'],{stdio:'ignore'});
 for(let i=0;i<100;i++){
  const ready=await new Promise(resolve=>{const s=net.connect(19088,'127.0.0.1');s.once('connect',()=>{s.destroy();resolve(true);});s.once('error',()=>resolve(false));});
  if(ready)break;
  if(i===99)throw new Error('SSH proxy unavailable');
  await new Promise(r=>setTimeout(r,100));
 }
 browser=await chromium.launch({headless:true,args:['--no-sandbox'],proxy:{server:'socks5://127.0.0.1:19088'}});

 const phase=process.env.UI_PHASE||'before';
 const out='tests/reports/wsl/commerce-ui/'+phase;await mkdir(out,{recursive:true});
 const fixture='build/wsl/commerce-ui-account.json';
 let account;try{account=JSON.parse(await readFile(fixture,'utf8'));}catch{account={username:'ui_durable_'+Date.now(),password:crypto.randomUUID()};}
 const creating=!account.userId;
 const context=await browser.newContext({viewport:{width:1440,height:1000}});
 if(phase==='candidate')await context.route('https://mall.zofolio.top/**',async route=>{const path=new URL(route.request().url()).pathname;if(path==='/'||/^\/assets\/index-[^/]+\.(js|css)$/.test(path)){const file='build/wsl/web/dist'+(path==='/'?'/index.html':path);await route.fulfill({body:await readFile(file),contentType:path==='/'?'text/html':path.endsWith('.css')?'text/css':'application/javascript'});}else await route.continue();});
 let page=await context.newPage();const errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.goto('https://mall.zofolio.top');
 await page.getByRole('button',{name:'登录 / 注册',exact:true}).click();
 const dialog=page.getByRole('dialog');
 if(creating)await dialog.getByRole('button',{name:/创建账号/}).click();
 await dialog.getByLabel('用户名',{exact:true}).fill(account.username);
 await dialog.getByLabel('密码',{exact:true}).fill(account.password);
 const responsePromise=page.waitForResponse(r=>new URL(r.url()).pathname==='/api/auth/login');
 await dialog.getByRole('button',{name:creating?'创建并登录':'登录',exact:true}).click();
 const response=await responsePromise;assert.equal(response.status(),200);const session=await response.json();
 await expect(dialog).toBeHidden();
 if(phase==='before'){account.userId=session.userId;await writeFile(fixture,JSON.stringify(account),{mode:0o600});await chmod(fixture,0o600);}
 else assert.equal(session.userId,account.userId,'Original account must remain usable after release');
 async function api(path,body,method){return page.evaluate(async({path,body,method,id})=>{
  const r=await fetch(path,{method:method||(body?'POST':'GET'),headers:{'Content-Type':'application/json','X-Mall-Browser':'1','X-Mall-Session':id},...(body?{body:JSON.stringify(body)}:{})});
  const data=await r.json();if(!r.ok)throw Error(path+' status '+r.status);return data;
 },{path,body,method,id:session.browserSessionId});}
 for(const previous of (await api('/api/shop/orders')).items.filter(x=>x.status==='PENDING_PAYMENT'))await api('/api/shop/orders/'+previous.id+'/cancel',{idempotencyKey:crypto.randomUUID()});
 for(const previous of (await api('/api/shop/orders')).items.filter(x=>['CLOSED','REFUNDED','DELIVERED'].includes(x.status)))await api('/api/shop/orders/'+previous.id,null,'DELETE');
 const goods=(await api('/api/goods')).items.find(x=>Number(x.unallocatedStock)>2&&x.sizeEu);
 assert.ok(goods,'In-stock shoe required');
 let addresses=(await api('/api/shop/addresses')).items;
 if(!addresses.length){await api('/api/shop/addresses',{recipient:'界面验收',phone:'13800000000',address:'测试地址 不寄送实物'});addresses=(await api('/api/shop/addresses')).items;}
 await api('/api/shop/cart',{skuId:goods.skuId,quantity:'1',...(phase!=='after'?{mode:'minimum'}:{})},'PUT');
 async function exportReview(name){
  const cssName=(await readdir('build/wsl/web/dist/assets')).find(x=>x.endsWith('.css'));
  const css=await readFile('build/wsl/web/dist/assets/'+cssName,'utf8');
  let content=await page.locator('.commerce').evaluate(x=>x.outerHTML);
  for(const src of new Set([...content.matchAll(/src="(\/assets\/[^"?]+)"/g)].map(x=>x[1]))){const bytes=await readFile('src/web/public'+src);content=content.replaceAll(src,'data:image/webp;base64,'+bytes.toString('base64'));}
  await writeFile(out+'/'+name+'-review.html','<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>SNKR//DROP '+name+'</title><style>'+css+'</style><body>'+content+'</body></html>');
 }
 let order;
 try{
  const metrics=[];
  for(const width of [1440,768,390]){
   await page.setViewportSize({width,height:1000});await page.goto('https://mall.zofolio.top/#/shop/cart');
   await expect(page.getByRole('button',{name:'移除',exact:true})).toBeVisible();
   await readyForScreenshot(page);
   if(width===1440&&phase!=='before')await exportReview('cart');
   await page.screenshot({path:out+'/cart-'+width+'.png',fullPage:true});
   metrics.push(await page.getByRole('button',{name:'移除',exact:true}).evaluate(b=>{const s=getComputedStyle(b);return {label:b.textContent,border:s.borderStyle,height:b.getBoundingClientRect().height,width:b.getBoundingClientRect().width,background:s.backgroundColor};}));
   assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'No horizontal overflow');
   if(phase!=='before'){assert.equal(metrics.at(-1).border,'solid');assert.ok(metrics.at(-1).height>=44);}
  }
  if(phase==='after'){
   const quantity=page.getByLabel('数量',{exact:false});await quantity.selectOption('2');await expect(page.getByText('购物车已更新',{exact:true})).toBeVisible();assert.equal((await api('/api/shop/cart')).items[0].quantity,'2');
   await quantity.selectOption('1');await expect.poll(async()=>(await api('/api/shop/cart')).items[0].quantity).toBe('1');
  }
  order=await api('/api/shop/checkout',{addressId:addresses[0].id,items:[{skuId:goods.skuId,quantity:'1'}],idempotencyKey:crypto.randomUUID()});
  for(const width of [1440,768,390]){
   await page.setViewportSize({width,height:1000});await page.goto('https://mall.zofolio.top/#/orders');
   await expect(page.getByRole('button',{name:'取消订单',exact:true}).first()).toBeVisible();
   await readyForScreenshot(page);
   if(width===1440&&phase!=='before')await exportReview('orders');
   await page.screenshot({path:out+'/orders-'+width+'.png',fullPage:true});
   if(phase!=='before'){
    for(const name of ['刷新订单','取消订单','去支付']){
     const button=page.getByRole('button',{name,exact:true}).first();if(!await button.count())continue;
     assert.ok(await button.evaluate(b=>{const s=getComputedStyle(b);return b.getBoundingClientRect().height>=44&&(s.borderStyle==='solid'||s.backgroundColor!=='rgba(0, 0, 0, 0)');}),name+' must look like a button');
    }
   }
   assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'Orders must fit mobile');
  }
  if(phase!=='before'){
   await api('/api/shop/cart',{skuId:goods.skuId,quantity:'1',...(phase==='candidate'?{mode:'minimum'}:{})},'PUT');
   const metadata=await page.evaluate(()=>localStorage.getItem('shijian.session'));assert.ok(metadata);assert.equal(JSON.parse(metadata).token,undefined);
   await page.close();page=await context.newPage();await page.goto('https://mall.zofolio.top/#/shop/cart');
   await expect(page.getByRole('button',{name:'移除',exact:true})).toBeVisible();
   assert.equal(await page.getByRole('button',{name:'登录 / 注册',exact:true}).count(),0);
   // 删除浏览器登录Cookie模拟会话失效，原账号仍可登录；不删除任何数据库账号。
   await context.clearCookies();await page.reload();await expect(page.getByRole('dialog')).toBeVisible();
   await expect(page.getByRole('dialog')).toContainText('无需重新注册');
   await page.getByRole('dialog').getByLabel('用户名',{exact:true}).fill(account.username);
   await page.getByRole('dialog').getByLabel('密码',{exact:true}).fill(account.password);
   const relogin=page.waitForResponse(r=>new URL(r.url()).pathname==='/api/auth/login');
   await page.getByRole('dialog').getByRole('button',{name:'登录',exact:true}).click();const fresh=await(await relogin).json();assert.equal(fresh.userId,account.userId);session.browserSessionId=fresh.browserSessionId;
  }
  if(phase==='after'){
   await page.goto('https://mall.zofolio.top/#/shop/orders/'+order.id);await page.getByRole('button',{name:'去支付',exact:true}).click();await expect(page.getByRole('dialog')).toBeVisible();await page.keyboard.press('Escape');assert.equal((await api('/api/shop/orders/'+order.id)).status,'PENDING_PAYMENT');
   page.once('dialog',d=>d.accept());await page.getByRole('button',{name:'取消订单',exact:true}).click();await expect.poll(async()=>(await api('/api/shop/orders/'+order.id)).status).toBe('CLOSED');
   page.once('dialog',d=>d.accept());await page.getByRole('button',{name:'删除订单',exact:true}).click();await expect.poll(async()=>(await api('/api/shop/orders')).items.some(x=>x.id===order.id)).toBe(false);order=null;
   await page.goto('https://mall.zofolio.top/#/shop/cart');await page.getByRole('button',{name:'移除',exact:true}).click();await expect(page.getByRole('heading',{name:'购物车还没有鞋款',exact:true})).toBeVisible();
  }
  assert.deepEqual(errors,[]);
  await writeFile(out+'/result.json',JSON.stringify({phase,button_metrics:metrics,original_account_reused:phase!=='before',new_tab_restored:phase!=='before',expired_session_relogin_same_account:phase!=='before',real_https:true,tls_errors_ignored:false,payment_executed:false},null,2));
  console.log('PASS '+phase+' cart/orders responsive and account checks');
 }finally{if(order)await api('/api/shop/orders/'+order.id+'/cancel',{idempotencyKey:crypto.randomUUID()});}
}finally{
 await browser?.close();
 if(tunnel){tunnel.kill();await new Promise(resolve=>{if(tunnel.exitCode!==null)resolve();else tunnel.once('exit',resolve);});}
 await rm(directory,{recursive:true,force:true});
}
