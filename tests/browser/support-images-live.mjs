/** WSL Chromium真实客服验收，限定独立测试端口；不操作线上商城。 */
import assert from 'node:assert/strict';
import {mkdir} from 'node:fs/promises';
import {chromium,expect} from '../../build/wsl/browser/node_modules/@playwright/test/index.mjs';
const base='http://127.0.0.1:18891';
const browser=await chromium.launch({headless:true,args:['--no-sandbox']});
try{
 const page=await browser.newPage({viewport:{width:390,height:844}});
 const errors=[];page.on('pageerror',e=>errors.push(e.message));
 const credentials={username:'support_ui_'+Date.now(),password:'Support-ui-only-2026'};
 assert.equal((await page.request.post(base+'/api/auth/register',{data:credentials})).status(),201);
 const session=await (await page.request.post(base+'/api/auth/login',{data:credentials})).json();
 await page.goto(base);
 await page.evaluate(s=>sessionStorage.setItem('shijian.session',JSON.stringify(s)),session);
 await page.reload();
 await page.getByRole('button',{name:'商城客服',exact:true}).click();
 const panel=page.getByRole('dialog',{name:'商城客服'});
 await expect(panel).toBeVisible();
 await page.getByLabel('你的问题').fill('我要买 Nike Alphafly 4');
 await page.getByRole('button',{name:'发送',exact:true}).click();
 await expect(page.getByRole('log')).toContainText('多少码',{timeout:45000});
 await expect(panel.locator('.product-picture').first()).toBeVisible();
 await expect.poll(()=>panel.locator('.product-picture').first().evaluate(img=>img.complete && img.naturalWidth>0)).toBe(true);
 await mkdir('tests/reports/wsl/support-images',{recursive:true});
 await panel.screenshot({path:'tests/reports/wsl/support-images/mobile.png'});
 await page.setViewportSize({width:1440,height:1000});
 await panel.screenshot({path:'tests/reports/wsl/support-images/desktop.png'});
 console.log('PASS product images decoded on mobile and desktop');

}finally{await browser.close();}
