#!/usr/bin/env bash
# Python客服验收：环境安装单独执行；只操作独立support-lab项目，保留卷供排查。
set -euo pipefail
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$root"
[[ "$(uname -s)" == Linux ]] || { echo 'WSL/Linux required'; exit 2; }
py="${MALL_SUPPORT_PYTHON:-$root/build/wsl/support-venv/bin/python}"
[[ -x "$py" ]] || { echo 'Install src/support/requirements.txt in a Linux venv first'; exit 2; }
mkdir -p tests/reports/wsl
uname -r
"$py" --version
"$py" -m pytest src/support -q
mvn -B -f src/order/pom.xml -Dmall.build.directory="$root/build/wsl/support-order-target" verify
source scripts/env-wsl.sh
(cd src/web && npm run build)
docker info >/dev/null
[[ -f build/wsl/support-lab.env ]] || { echo 'Prepare isolated build/wsl/support-lab.env per docs/SUPPORT-AGENT.md'; exit 2; }
compose=(docker compose -p seckill-mall-support-lab --env-file build/wsl/support-lab.env -f deploy/compose.yml -f deploy/compose.support.yml)
"${compose[@]}" config --quiet
"${compose[@]}" build order gateway support migrate
"${compose[@]}" up -d --no-build --wait --wait-timeout 240 gateway
"${compose[@]}" run --rm --no-deps seed
cd "$root"
"$py" "$root/tests/support_sessions_live.py"
"$py" "$root/tests/support_live.py"
"$py" "$root/tests/support_reasoning_live.py"
node tests/browser/support-agent-live.mjs
