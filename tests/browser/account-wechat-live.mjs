
import assert from 'node:assert/strict';
import { chromium, expect } from '../../build/wsl/browser/node_modules/@playwright/test/index.mjs';

const base = process.env.SHOP_BASE_URL || 'https://127.0.0.1:18443';
const name = 'wx_test_' + Date.now();
const password = 'Wechat-test-only-2026';
const browser = await chromium.launch({ headless: true, args: ['--no-sandbox'] });
try {
  const context = await browser.newContext({ ignoreHTTPSErrors: true });
  const page = await context.newPage();
  await page.goto(base);
  const login = async () => {
    await page.getByRole('button', { name: '登录 / 注册' }).click();
    return page.getByRole('dialog');
  };
  let dialog = await login();
  await dialog.getByRole('button', { name: '微信授权（本地演练）' }).click();
  await page.waitForURL('http://127.0.0.1:18086/**');
  const anonymous = await browser.newContext({ ignoreHTTPSErrors: true });
  const state = new URL(page.url()).searchParams.get('state');
  const wrongBrowser = await anonymous.request.get(base + '/api/auth/wechat/callback?state=' + state,
    { maxRedirects: 0 });
  assert.match(wrongBrowser.headers().location, /\/invalid$/);
  await anonymous.close();
  await page.getByRole('link', { name: '取消授权' }).click();
  await expect(page.getByText('微信授权已取消。')).toBeVisible();
  dialog = await login();
  await dialog.getByRole('button', { name: '微信授权（本地演练）' }).click();
  await page.getByRole('link', { name: '授权测试账号' }).click();
  await expect(page.getByText('请先登录商城账号，然后在个人信息中绑定微信。')).toBeVisible();
  dialog = await login();
  await dialog.getByRole('button', { name: /创建账号/ }).click();
  await dialog.getByLabel('用户名', { exact: true }).fill(name);
  await dialog.getByLabel('密码', { exact: true }).fill(password);
  await dialog.getByRole('button', { name: '创建并登录' }).click();
  await expect(dialog).toBeHidden();
  await page.getByRole('button', { name: '个人信息' }).click();
  await page.getByRole('button', { name: '绑定微信（本地演练）' }).click();
  const binding = page.getByRole('dialog', { name: '绑定微信账号' });
  await binding.getByLabel('当前密码').fill(password);
  await binding.getByRole('button', { name: '前往微信授权' }).click();
  await page.getByRole('link', { name: '授权测试账号' }).click();
  await expect(page.getByText('微信账号已绑定。')).toBeVisible();
  await page.getByRole('button', { name: '个人信息' }).click();
  await page.getByRole('button', { name: '退出登录', exact: true }).click();
  dialog = await login();
  await dialog.getByRole('button', { name: '微信授权（本地演练）' }).click();
  const callback = page.waitForRequest(req => new URL(req.url()).pathname === '/api/auth/wechat/callback');
  const profile = page.waitForResponse(r => new URL(r.url()).pathname === '/api/auth/profile');
  await page.getByRole('link', { name: '授权测试账号' }).click();
  const callbackUrl = (await callback).url();
  await expect(page.getByText('微信登录成功。')).toBeVisible();
  const profileReply = await profile;
  assert.equal(profileReply.status(), 200);
  assert.equal((await profileReply.json()).username, name);
  const avatar = page.getByRole('button', { name: '个人信息' });
  if (await avatar.getAttribute('aria-expanded') === 'false') await avatar.click();
  await expect(page.getByText(name, { exact: true })).toBeVisible();
  const replay = await context.request.get(callbackUrl, { maxRedirects: 0 });
  assert.match(replay.headers().location, /\/invalid$/);
  const another = await browser.newContext({ ignoreHTTPSErrors: true });
  const registration = await another.request.post(base + '/api/auth/register',
    { data: { username: name + '_2', password } });
  assert.equal(registration.status(), 201);
  const otherPage = await another.newPage();
  await otherPage.goto(base);
  await otherPage.getByRole('button', { name: '登录 / 注册' }).click();
  const otherLogin = otherPage.getByRole('dialog');
  await otherLogin.getByLabel('用户名', { exact: true }).fill(name + '_2');
  await otherLogin.getByLabel('密码', { exact: true }).fill(password);
  await otherLogin.getByRole('button', { name: '登录', exact: true }).click();
  await expect(otherLogin).toBeHidden();
  await otherPage.getByRole('button', { name: '个人信息' }).click();
  await otherPage.getByRole('button', { name: '绑定微信（本地演练）' }).click();
  await otherPage.getByRole('dialog').getByLabel('当前密码').fill(password);
  await otherPage.getByRole('button', { name: '前往微信授权' }).click();
  await otherPage.getByRole('link', { name: '授权测试账号' }).click();
  await expect(otherPage.getByText('该微信身份或商城账号已绑定。')).toBeVisible();
  await another.close();
  console.log('PASS local OAuth cancel, browser binding, login, callback replay and binding conflict');
} finally {
  await browser.close();
}

