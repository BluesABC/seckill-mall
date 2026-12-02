/** 真实网关/Java认证/SQLite分页/Chromium；仅自有账号插入合成历史夹具。 */
import assert from 'node:assert/strict';
import {execFileSync} from 'node:child_process';
import {mkdir} from 'node:fs/promises';
import {chromium,expect} from '../../build/wsl/browser/node_modules/@playwright/test/index.mjs';
const base='http://127.0.0.1:18891';
const browser=await chromium.launch({headless:true,args:['--no-sandbox']});
try{
 const page=await browser.newPage({viewport:{width:390,height:844}});
 const errors=[];page.on('pageerror',e=>errors.push(e.message));
 const credentials={username:'history_'+Date.now(),password:'history-fixture-only-2026'};
 assert.equal((await page.request.post(base+'/api/auth/register',{data:credentials})).status(),201);
 const login=await page.request.post(base+'/api/auth/login',{data:credentials});assert.equal(login.status(),200);
 const session=await login.json();
 const headers={Authorization:'Bearer '+session.token};
 const sid=crypto.randomUUID();
 const fixture=JSON.stringify({id:sid,user:String(session.userId)});
 const code=`import json,sqlite3,sys,time
s=json.loads(sys.stdin.read())
d=sqlite3.connect('/data/support.sqlite')
d.execute('INSERT INTO conversations(id,user_id) VALUES(?,?)',(s['id'],s['user']))
for i in range(130):
 d.execute('INSERT INTO turns(session_id,user_text,response,created) VALUES(?,?,?,?)',(s['id'],'history-fixture-'+str(i),json.dumps({'answer':'fixture-answer-'+str(i)}),int(time.time())))
d.commit();d.close()`;
 execFileSync('docker',['exec','-i','seckill-mall-support-lab-support-1','python','-c',code],{input:fixture});
 const r=await page.request.get(base+'/api/support/sessions/'+sid,{headers});assert.equal(r.status(),200);
 const first=await r.json();assert.equal(first.turns.length,100);assert.ok(first.next_before);
 await page.goto(base);
 await page.evaluate(({session,sid})=>{sessionStorage.setItem('shijian.session',JSON.stringify(session));sessionStorage.setItem('mall.support.session.'+session.userId,sid);},{session,sid});
 await page.reload();
 await page.getByRole('button',{name:'商城客服',exact:true}).click();
 const log=page.getByRole('log');
 await expect(log.locator('.customer')).toHaveCount(100);
 await expect(log.getByText('history-fixture-0',{exact:true})).toHaveCount(0);
 await page.getByRole('button',{name:'加载更早记录',exact:true}).click();
 await expect(log.locator('.customer')).toHaveCount(130);
 await expect(log.getByText('history-fixture-0',{exact:true})).toBeVisible();
 await expect(page.getByRole('button',{name:'加载更早记录',exact:true})).toHaveCount(0);
 assert.deepEqual(errors,[]);
 await mkdir('tests/reports/wsl/support-history-pages',{recursive:true});
 await page.screenshot({path:'tests/reports/wsl/support-history-pages/mobile.png'});
 console.log('PASS real 130-turn cursor paging and browser prepend without duplicates (synthetic owned history fixture)');
}finally{await browser.close();}
