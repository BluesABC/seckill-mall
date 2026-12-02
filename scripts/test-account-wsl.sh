#!/usr/bin/env bash
# WSL/Linux 的真实商城账号验收。只创建和清理本次随机命名的测试栈。
set -euo pipefail
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$root"
source scripts/env-wsl.sh
[[ "$(uname -s)" == Linux && "$(command -v node)" != *.exe ]] || exit 2
command -v openssl >/dev/null
docker info >/dev/null
[[ -x build/wsl/venv/bin/python ]] || { echo '缺少 WSL Python 环境'; exit 2; }
[[ -d build/wsl/browser/node_modules/@playwright/test ]] || { echo '缺少 WSL Playwright 环境'; exit 2; }

project="seckill-mall-auth-$(openssl rand -hex 4)"
run_dir="$root/build/wsl/$project"
umask 077
mkdir -p "$run_dir/tls"
python3 scripts/prepare-deploy.py --path "$run_dir/stack.env"
set -a
source "$run_dir/stack.env"
set +a
export MALL_ADMIN_MFA_KEY="$(openssl rand -base64 32)"
export MALL_TLS_DIR="$run_dir/tls"
export MALL_WEB_PORT=18179 MALL_TLS_PORT=18443 MALL_MAILPIT_PORT=18025
export MALL_SUBNET=172.30.97.0/24 MALL_GATEWAY_IP=172.30.97.250
export ORDER_TRUSTED_PROXY_REGEX='172\.30\.97\.250'
openssl req -x509 -newkey rsa:2048 -sha256 -nodes -days 2 -subj '/CN=localhost' \
  -addext 'subjectAltName=DNS:localhost,IP:127.0.0.1' -keyout "$MALL_TLS_DIR/key.pem" \
  -out "$MALL_TLS_DIR/cert.pem" 2>/dev/null
export SHOP_TEST_CA="$MALL_TLS_DIR/cert.pem"

compose=(docker compose -p "$project" --env-file "$run_dir/stack.env" \
  -f deploy/compose.yml -f deploy/compose.tls.yml -f deploy/compose.mail-test.yml \
  -f deploy/compose.wechat-login-test.yml)
cleanup() {
  local result=$?
  if (( result )); then "${compose[@]}" logs --tail=50 order >&2 || true; fi
  "${compose[@]}" down -v || true
}
trap cleanup EXIT
"${compose[@]}" build gateway order migrate seckill
"${compose[@]}" up -d --no-build --wait --wait-timeout 180 gateway relay mailpit mock-wechat
"${compose[@]}" run --rm --no-deps seed
cd /
cd "$root"
curl -fsS --cacert "$SHOP_TEST_CA" https://127.0.0.1:18443/health/live
printf '\n'
export SHOP_BASE_URL=http://127.0.0.1:18179
node tests/browser/auth-recovery-live.mjs
node tests/browser/account-security-live.mjs
TEST_AUTH_RECOVERY=1 node tests/browser/shipping-delete-live.mjs
export SHOP_BASE_URL=https://127.0.0.1:18443
node tests/browser/account-cookie-live.mjs
node tests/browser/account-email-live.mjs
python3 tests/account_mfa_live.py
node tests/browser/account-wechat-live.mjs
