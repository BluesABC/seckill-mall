/** 云端真实Cookie/客服历史浏览器验收，经SSH SOCKS；TLS校验保持启用。 */
import assert from 'node:assert/strict';
import {spawn} from 'node:child_process';
import {mkdtemp,copyFile,chmod,rm,mkdir,writeFile} from 'node:fs/promises';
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
 const context=await browser.newContext();
 const page=await context.newPage();
 await page.goto('https://mall.zofolio.top');
 await page.getByRole('button',{name:'登录 / 注册'}).click();
 const dialog=page.getByRole('dialog');
 await dialog.getByRole('button',{name:/创建账号/}).click();
 await dialog.getByLabel('用户名',{exact:true}).fill('support_cookie_'+Date.now());
 await dialog.getByLabel('密码',{exact:true}).fill('Cloud-cookie-test-only-2026');
 const login=page.waitForResponse(r=>new URL(r.url()).pathname==='/api/auth/login');
 await dialog.getByRole('button',{name:'创建并登录'}).click();
 const response=await login;assert.equal(response.status(),200);
 const session=await response.json();assert.equal(session.token,undefined);assert.ok(session.browserSessionId);
 await expect(dialog).toBeHidden();
 const cookie=(await context.cookies()).find(c=>c.name==='__Host-mall');
 assert.ok(cookie?.httpOnly&&cookie.secure&&cookie.sameSite==='Strict');
 assert.ok(!(await page.evaluate(()=>document.cookie)).includes('__Host-mall'));
 await page.getByRole('button',{name:'商城客服',exact:true}).click();
 await page.getByLabel('你的问题').fill('查询我的订单');
 await page.getByRole('button',{name:'发送',exact:true}).click();
 await expect(page.getByRole('log')).toContainText('本人',{timeout:60000});
 await page.reload();
 await page.getByRole('button',{name:'商城客服',exact:true}).click();
 await expect(page.getByRole('log')).toContainText('本人',{timeout:15000});
 await mkdir('tests/reports/wsl/support-cloud-cookie',{recursive:true});
 for(const width of [390,1280]){
  await page.setViewportSize({width,height:900});
  assert.ok(await page.getByRole('button',{name:'新会话',exact:true}).evaluate(b=>b.scrollWidth<=b.clientWidth&&b.scrollHeight<=b.clientHeight));
  await page.screenshot({path:'tests/reports/wsl/support-cloud-cookie/'+(width===390?'mobile':'desktop')+'.png'});
 }
 await writeFile('tests/reports/wsl/support-cloud-cookie/result.json',JSON.stringify({cookie_http_only_secure_strict:true,bearer_absent_in_login_json:true,real_model_query:true,history_after_reload:true,tls_errors_ignored:false,transport:'WSL Chromium through encrypted SSH SOCKS; actual public HTTPS hostname'},null,2));
 console.log('PASS cloud Chromium secure cookie, real model query and refresh history');
}finally{
 await browser?.close();
 if(tunnel){tunnel.kill();await new Promise(resolve=>{if(tunnel.exitCode!==null)resolve();else tunnel.once('exit',resolve);});}
 await rm(directory,{recursive:true,force:true});
}
