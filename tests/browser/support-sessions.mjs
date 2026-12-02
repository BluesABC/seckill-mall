/** WSL Chromium 会话界面测试；HTTP业务为替身，不代表真实模型/网关验收。 */
import {chromium,expect} from '../../build/wsl/browser/node_modules/@playwright/test/index.mjs';
import {spawn} from 'node:child_process';
import {mkdir} from 'node:fs/promises';
const server=spawn('python3',['-m','http.server','18997','--bind','127.0.0.1','--directory','src/web/dist'],{stdio:'ignore'});
const base='http://127.0.0.1:18997';
let browser;
try{
 for(let i=0;i<40;i++){try{await fetch(base);break;}catch{await new Promise(r=>setTimeout(r,100));}}
 browser=await chromium.launch({headless:true,args:['--no-sandbox']});
 const page=await browser.newPage({viewport:{width:390,height:844}});
 const errors=[];page.on('pageerror',e=>errors.push(e.message));
 const histories=new Map();
 let releaseHistory,holdHistory=false;
 const historyGate=new Promise(resolve=>releaseHistory=resolve);
 let releaseLate;
 const late=new Promise(resolve=>releaseLate=resolve);
 await page.route('**/api/**',async route=>{
  const req=route.request(),path=new URL(req.url()).pathname;
  let data={items:[]};
  if(path==='/api/auth/me')data={userId:'1',role:'USER'};
  else if(path==='/api/support/sessions')data={items:[...histories].map(([id,turns])=>({id,turn_count:turns.length}))};
  else if(path.startsWith('/api/support/sessions/')){if(holdHistory)await historyGate;data={next_before:null,turns:histories.get(path.split('/').at(-1))||[]};}
  else if(path==='/api/support/chat'){
   const body=req.postDataJSON(),q=body.messages.at(-1).content;
   if(q==='迟到回复')await late;
   data={answer:'回复：'+q,session_id:body.session_id};
   histories.set(body.session_id,[...(histories.get(body.session_id)||[]),{question:q,response:data}]);
  }
  await route.fulfill({json:data});
 });
 await page.goto(base);
 await page.evaluate(()=>sessionStorage.setItem('shijian.session',JSON.stringify({token:'a'.repeat(64),userId:'1',role:'USER',expiresAtMs:String(Date.now()+3600000)})));
 await page.reload();
 const open=()=>page.getByRole('button',{name:'商城客服',exact:true}).click();
 const ask=async text=>{await page.getByLabel('你的问题').fill(text);await page.getByRole('button',{name:'发送',exact:true}).click();await expect(page.getByRole('log')).toContainText('回复：'+text);};
 await open();await ask('第一会话');
 const first=[...histories.keys()][0];
 await page.reload();await open();await expect(page.getByRole('log')).toContainText('回复：第一会话');
 await page.getByRole('button',{name:'新会话',exact:true}).click();
 await expect(page.getByRole('log')).not.toContainText('第一会话');
 await ask('第二会话');
 await page.getByLabel('历史会话').selectOption(first);
 await expect(page.getByRole('log')).toContainText('第一会话');
 await expect(page.getByRole('log')).not.toContainText('第二会话');
 await page.getByRole('button',{name:'新会话',exact:true}).click();
 holdHistory=true;
 await page.getByLabel('历史会话').selectOption(first);
 await expect(page.getByText('正在恢复聊天记录…',{exact:true})).toBeVisible();
 await page.getByRole('button',{name:'新会话',exact:true}).click();
 releaseHistory();holdHistory=false;
 await ask('取消恢复后新消息');
 await expect(page.getByRole('log')).not.toContainText('第一会话');
 for(const width of [390,1280]){
  await page.setViewportSize({width,height:900});
  const fits=await page.getByRole('button',{name:'新会话',exact:true}).evaluate(b=>b.scrollWidth<=b.clientWidth&&b.scrollHeight<=b.clientHeight);
  expect(fits).toBe(true);
 }
 await page.setViewportSize({width:390,height:844});
 await page.getByLabel('你的问题').fill('迟到回复');
 await page.getByRole('button',{name:'发送',exact:true}).click();
 await page.evaluate(()=>window.dispatchEvent(new CustomEvent('mall-session-expired',{detail:'a'.repeat(64)})));
 releaseLate();
 await page.keyboard.press('Escape');
 await page.getByRole('button',{name:'商城客服',exact:true}).click();
 await expect(page.getByRole('log')).not.toContainText('第一会话');
 await expect(page.getByRole('button',{name:'发送',exact:true})).toBeEnabled();
 await expect(page.getByRole('log')).not.toContainText('回复：迟到回复');
 expect(errors).toEqual([]);
 await mkdir('tests/reports/wsl/support-sessions',{recursive:true});
 await page.screenshot({path:'tests/reports/wsl/support-sessions/mobile.png'});
 console.log('PASS refresh restoration, new session, switching and no browser errors (mock HTTP)');
}finally{await browser?.close();server.kill();}



