# T105 本机商城结构漂移与错误分类修复

日期 2026-12-02（Asia/Shanghai）｜负责人 AI｜关联 T105、T104、T059

## 结论

用户报告的“加入购物车付款报 DEPENDENCY_UNAVAILABLE、重新查询仍失败”根因不是并发或交易逻辑缺陷，而是**运行栈的数据库结构落后于当前代码**：本机 `seckill-mall-stack`（入口 `http://127.0.0.1:18080`）的 MySQL 只应用到 `010_seckill_checkout_delete`，而当前订单代码已依赖 `011`–`019` 迁移。缺失的列/表在请求路径上抛出 `BadSqlGrammarException`，被统一映射成可重试的 `503 DEPENDENCY_UNAVAILABLE`，所以页面“重新查询”永远无效。

同一根因还导致：登录（缺 `admin_mfa`）、客服工单（缺 `support_cases`）、优惠券（缺 `coupon_outbox` 等 015–019 表）、结算写入缺 `goods_amount_fen`。修复后上述接口均返回 200。

## 根因定位证据

| 观察 | 命令 | 结果 |
| --- | --- | --- |
| 已应用迁移停在 010 | `SELECT version FROM schema_migrations ORDER BY version` | 001–010 |
| 登录失败原因 | 订单容器日志 | `dependency error=BadSqlGrammarException cause=... Table 'seckill_mall.admin_mfa' doesn't exist` |
| 结算失败原因 | 同日志 | `... Unknown column 'goods_amount_fen' in 'field list'` |
| 维护任务持续报错 | 同日志 | `coupon-maintenance error=BadSqlGrammarException`（`coupon_outbox` 不存在） |
| 迁移工具镜像过期 | `docker images` | `seckill-mall-tools:local` 停留在 13 天前，不含 011–019 |
| 前端静态资源过期 | 容器内 `grep 优惠券抵扣` | 无匹配；网关仍在服务 11-20 构建的 bundle |

## 已做的修复

1. **补齐迁移（根因）**：重建 `seckill-mall-tools:local` 并执行迁移服务，`APPLIED`，`schema_migrations` 现为 001–019。
2. **错误分类**：`Errors` 现在按错误本身决定可重试性，不再对 5xx 一刀切。
   - 未知路由/缺失静态资源 → `404 NOT_FOUND`、`retryable:false`（原为 `500 INTERNAL_ERROR`，会把部署漂移伪装成服务端崩溃）。
   - `BadSqlGrammarException`（未知表/列/SQL 语法）→ `500 SCHEMA_MISMATCH`、`retryable:false`，ERR 日志记录 `schema-mismatch cause=...`，不回传 SQL 或库结构。
   - 依赖故障仍为 `503 DEPENDENCY_UNAVAILABLE`、`retryable:true`；业务 `Fault` 保留原状态码语义。
3. **就绪门禁**：`/health/ready` 由只检查 `002/003` 改为检查代码依赖的全部迁移（002、003、011–019），并在 `reason` 中返回首个阻塞原因（`MISSING_MIGRATIONS`、`CONSUMER_NOT_STARTED`、`REDIS_AOF_UNSAFE` 等）。这样“代码新、库旧”的部署会直接表现为 not ready，而不是大量可重试 503。
4. **部署入口**：`scripts/stack.sh migrate` 只重建工具镜像并补齐增量迁移，便于更新订单/前端后消除漂移；不需要整栈重建。
5. **前端提示**：`api.ts` 为 `DEPENDENCY_UNAVAILABLE`、`SCHEMA_MISMATCH`、`NOT_READY`、`INTERNAL_ERROR`、`NOT_FOUND` 增加中文说明，明确“重试无用需迁移”与“重复点击不会重复下单”。
6. **前端重建**：用 WSL 原生 Node 22.20.0 重新构建并重建网关镜像，入口现服务 `index-DbNHnyTu.js`（含优惠券、收银台等 11-21 之后的改动）。

## 验证

环境：Windows 11 + Docker Desktop（Linux 引擎）；WSL2 Ubuntu 24.04.4，OpenJDK 21.0.13.1，Node v22.20.0（项目内 Linux 版），Python 3.12.3；本机 `seckill-mall-stack` 使用一主两从 + 三 Sentinel。

| 检查 | 命令 | 结果 |
| --- | --- | --- |
| Java 单元/构建 | `source scripts/env-wsl.sh && mvn -o -B -f src/order/pom.xml verify` | 31/31 通过（含新增 `ErrorsTest` 4 项），`BUILD SUCCESS` |
| 前端类型检查与打包 | `bash scripts/build-web-wsl.sh` | `vue-tsc --noEmit` + `vite build` 退出 0 |
| 迁移补齐 | 工具镜像 `python scripts/data.py migrate` | `APPLIED`；001–019 全部在册 |
| 订单就绪 | `GET /health/order` | 200 `{"ready":true,"scope":"order-db-redis-consumer"}` |
| 登录/加购/结算/支付 | curl 真实 HTTP | 登录 200、`PUT /api/shop/cart` 200、`POST /api/shop/checkout` 200（`PENDING_PAYMENT`）、`POST /api/shop/orders/{id}/pay` 200（`PAID`） |
| 未知路由分类 | `GET /api/nonexistent-route` | `404 NOT_FOUND`、`retryable:false`（修复前 `500 INTERNAL_ERROR`） |
| 优惠券/客服接口 | `GET /api/me/coupons`、`/api/coupons/campaigns`、`/api/support/cases` | 均 200 |
| 普通商城只读对账 | `python scripts/reconcile-shop.py` | `CLEAN`（ORDER_AMOUNT/PAYMENT_STATE/REFUND_STATE/SHIPMENT_STATE/DELIVERY_STATE 全 0） |
| 真实浏览器闭环 | `MALL_WEB_ORIGIN=http://127.0.0.1:18080 MALL_UI_USER=admin MALL_UI_PASSWORD=admin node tests/browser/commerce-cart-pay.mjs` | 6/6：首页渲染、登录、加入购物车、提交订单、模拟支付后订单为已付款、无未捕获脚本错误 |

证据文件：

- `tests/reports/wsl/cart-pay-browser.log`
- `tests/reports/wsl/cart-pay/result.json`、`cart.png`、`order-paid.png`
- 新增回归脚本 `tests/browser/commerce-cart-pay.mjs`

## 未完成与限制

- 本次只修复本机 `seckill-mall-stack`，云端 `mall.zofolio.top` 未改动、未重新迁移。
- `seckill-mall-cpp:local` 仍是 3 周前镜像（源码 `src/seckill`、`src/mq` 在其后修改过），因此 `/api/seckill/coupons/*`（FLASH 抢券）路径在该栈仍返回 404；当前没有 FLASH 活动，用户可见路径不受影响。全量重建需 `docker compose build seckill relay` 并接受 C++/RocketMQ SDK 编译时间。
- `seckill-mall-support:local` 仍是 11-20 镜像；`src/support` 之后有改动，重建前需重新校验知识索引门禁。
- 演示活动（activity 11）已过期，秒杀场次显示 ENDED；用 `bash scripts/stack.sh renew-demo` 重新开场，与本缺陷无关。
- 迁移齐全后 `Errors` 的 `SCHEMA_MISMATCH` 路径只有单元测试覆盖，未在生产式环境人为破坏表结构验证。
