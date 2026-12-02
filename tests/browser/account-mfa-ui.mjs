
import { chromium, expect } from '../../build/wsl/browser/node_modules/@playwright/test/index.mjs';

const base = process.env.SHOP_BASE_URL;
const browser = await chromium.launch({ headless: true, args: ['--no-sandbox'] });
try {
  const page = await browser.newPage({ ignoreHTTPSErrors: true });
  await page.goto(base);
  await page.getByRole('button', { name: '登录 / 注册' }).click();
  const dialog = page.getByRole('dialog');
  await dialog.getByLabel('用户名', { exact: true }).fill(process.env.MALL_ADMIN_USERNAME || 'admin');
  await dialog.getByLabel('密码', { exact: true }).fill(process.env.MALL_ADMIN_PASSWORD);
  await dialog.getByRole('button', { name: '登录', exact: true }).click();
  const code = dialog.getByLabel('验证码或恢复码');
  await expect(code).toBeFocused();
  await code.fill(process.env.TEST_RECOVERY_CODE);
  await dialog.getByRole('button', { name: '登录', exact: true }).click();
  await expect(dialog).toBeHidden();
  await page.getByRole('button', { name: '个人信息' }).click();
  await expect(page.getByText('二次验证已启用')).toBeVisible();
  console.log('PASS administrator MFA browser login');
} finally {
  await browser.close();
}

