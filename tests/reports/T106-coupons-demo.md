# T106 抢券完善、演示发券与秒杀续场

日期 2026-12-03（Asia/Shanghai）｜负责人 AI｜关联 T103、T057、T105

## 结论

抢券链路此前只有代码和隔离探针：本机栈的 C++ 镜像停留在 3 周前（不含 `/api/seckill/coupons/*`），券表为空，秒杀活动全部过期，因此页面上“领券中心 / 限量抢券 / 钱包”都没有内容。本轮补齐部署与业务数据，并做了真实并发与端到端验收：

- 重建 `seckill-mall-cpp:local` 并重建 `seckill`/`relay`，抢券入口（`/api/seckill/coupons/claim`、`/result`）在线。
- 续开 16 场七天秒杀活动（原 `renew-demo.py` 只匹配旧家居演示标题，对当前 Nike 目录永不生效，已改为按“在售且无未过期活动”选择）。
- 新增 `scripts/seed-coupons-demo.py`：3 个券模板、2 个公开领取活动、1 个限时抢券活动、1 个定向发放活动，并把定向券实际发给全部 40 个启用账号。
- 真实验收覆盖：Redis 原子抢券并发、C++→relay→RocketMQ→Java 发券到账、领取幂等、钱包、结算用券、支付核销、只读对账与跨存储对账。

## 数据与活动（本机 seckill-mall-stack）

| 项目 | 结果 |
| --- | --- |
| 秒杀活动 | 16 场 `ACTIVE`，每场 `stock=min(10, 剩余未分配库存)`，7 天窗口，价格沿用最近活动价 |
| 券模板 | 1 新客无门槛 20 元（AMOUNT）、2 满 300 减 50（THRESHOLD）、3 限时抢券满 500 减 80（THRESHOLD），均全场、`allowSeckill=false` |
| 活动 | PUBLIC/1（500 张）、PUBLIC/2（300 张）、FLASH/3（100 张）、DIRECT/4（300 张），全部 `ACTIVE` |
| 定向发放 | 40/40 启用账号 `SUCCEEDED`，`user_coupons` 40 张全部 `AVAILABLE`，到账通知 40 条，`coupon_outbox` 无 PENDING |
| 秒杀库存守恒 | `activity_stock.available_stock` 未因发放变化；没有重置任何旧账本 |

## 验证

| 检查 | 命令 | 结果 |
| --- | --- | --- |
| 抢券并发（真实 Redis） | `python3 scripts/test-coupon-claim-lua.py` | 40 并发争 5 张：5 受理 / 35 售罄，同请求重放、同用户重复、跨用户请求冲突、epoch 变更、租约与回补均通过 |
| 抢券异步到账 | 浏览器/HTTP 抢 `FLASH/3` | C++ 返回 202 `PROCESSING`，同 `requestId` 查询约 2 秒后 `SUCCEEDED`，钱包可见 |
| 公开领取与幂等 | 浏览器 + curl | 200 `SUCCEEDED`；同 `requestId` 重放返回同一 `userCouponId`，不重复发券 |
| 结算用券 | 浏览器 | 999 元商品用 80 元券：`goods_amount_fen=99900`、`coupon_discount_fen=8000`、`amount_fen=91900`；支付后券 `USED` 且绑定订单；建单后先显示“待支付订单占用中” |
| SQL 只读对账 | `python3 scripts/audit-coupons.py --database seckill_mall --container seckill-mall-stack-mysql-1` | 11 项检查全部 0，`passed:true` |
| 跨存储对账 | `python3 scripts/audit-coupon-cross-store.py --database seckill_mall --prefix seckill --campaign 3 --redis-container seckill-mall-stack-redis-replica-2-1 --mysql-container seckill-mall-stack-mysql-1` | `passed:true`，Redis 100/已发 1/剩 99，MySQL 已发=钱包=成功=1，`reservationMismatches:0`，已收敛 |
| 浏览器用户旅程 | `node tests/browser/coupons-flow.mjs` | 8/8：注册、公开领取、限量抢券异步到账、钱包、建地址、用券结算减 80 元、券转订单占用、无脚本错误 |
| 原商城回归 | `node tests/browser/commerce-cart-pay.mjs` | 6/6 仍通过（加购→结算→模拟支付） |
| 镜像与就绪 | `docker compose build seckill` + 重建 | `seckill`/`relay` 使用当前源码镜像并 healthy；`/health/order` 200 |

证据：`tests/reports/wsl/coupons-claim-lua.log`、`coupons-audit.json`、`coupons-cross-store.json`、`coupons-flow-browser.log`、`coupons-flow/result.json`、`cart-pay-browser.log`。

## 改动

- `scripts/renew-demo.py`：由固定标题列表改为“每个在售商品取库存最多且无未过期活动的 SKU”，重复执行幂等；仍只划拨剩余未分配库存并走真实管理接口。
- `scripts/seed-coupons-demo.py`（新增）：按标题复用模板、按模板+模式复用活动、按稳定批次 UUID 复用定向发放，重跑不重复发券。
- `tests/browser/coupons-flow.mjs`（新增）：Java 公开领取 + C++ 抢券 + 钱包 + 结算用券的真实用户旅程。
- `deploy/Dockerfile.tools`：工具镜像纳入发券种子脚本与券对账脚本，使运维可复现。
- `scripts/audit-coupon-cross-store.py`：容器名可覆盖（默认仍为 support-lab），并修复此前被误改导致的语法损坏。

## 未完成与限制

- 定向发放按 100 人一批（服务端上限）串行执行；40 人演示规模未触发长批次，超过 100 人需要多次调用，未做大批量吞吐验证。
- 抢券并发验证是 Redis Lua 层的 40 并发争抢（真实 Redis、真实脚本），未做数百并发下的整链路压测，因此不宣称容量目标。
- 秒杀商品默认不支持用券（`allowSeckill=false`），秒杀叠券仍是后续能力。
- 回归验证使用本机 WSL2 + Docker Desktop 环境，不代表生产 HA/SLA。
- ~~`support` 镜像仍早于 `src/support` 源码；本轮未重建（客服改动与本次券功能无关），需单独验收。~~ 已在 [T107](T107-support-upgrade.md) 升级：复用既有知识发布包重建（索引/引擎/校验器哈希与评测清单一致，无需重跑评测），客服现具备知识库检索与本人券查询工具。
