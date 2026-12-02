# T107 本机 support 升级到当前源码（知识库 + 券工具）

日期 2026-12-03（Asia/Shanghai）｜负责人 AI｜关联 T106、T097、T100、T103

## 结论

本机 `seckill-mall-stack` 的客服镜像停在 2026‑11‑20，容器 `/app` 只有 4 个源文件、没有知识库运行时，工具只有 7 个；而当前源码有 10 个工具（多出 `search_knowledge`、`query_coupons`、`query_coupon_eligibility`）。本轮按用户要求直接复用现有知识发布包升级到当前源码，**没有重新跑 220 题评测**：发布门禁校验的四个产物与当前代码逐字节一致，因此构建期 `validate_gate` 自然通过。

## 门禁只用校验、不重跑评测的依据

`deploy/knowledge-release/` 是 2026‑11‑26 生成、已用于云端发布 `66abaf60d846` 的发布包（gitignore，本机保留）。对当前代码复核：

| 产物 | 报告记录 | 当前文件 | 结果 |
| --- | --- | --- | --- |
| `index.sqlite` | `634457bbd60c…` | `634457bbd60c…` | 一致 |
| `knowledge_index.py`（= `scripts/knowledge.py`） | `4cc70114893e…` | `4cc70114893e…` | 一致 |
| `knowledge_runtime.py` | `96a23857bdc5…` | `96a23857bdc5…` | 一致 |
| `knowledge_lifecycle.py` | `5a24d2f32aa2…` | `5a24d2f32aa2…` | 一致 |

评测报告本体：model `deepseek-flash`（与栈内 `MALL_SUPPORT_MODEL` 相同）、正例 136 / 负例 84、evidence_recall 1.0、false_acceptance 0.0、verification_errors 0，五个分组 100% 通过。因此 `validate_gate` 的样本量、指标、分组、索引/引擎/校验器哈希、模型六项检查全部满足，无需重跑；重新评测只在这里列出的任一产物变化时才必要。

## 升级过程

1. **基础镜像钉版本**：`Dockerfile.support` 由浮动的 `python:3.12-slim` 改为 `python:3.12.12-slim-bookworm`（与 `Dockerfile.tools` 一致）。原因：本机 Docker 镜像加速源 `docker.1ms.run` 拉取 `python:3.12-slim` 元数据时 EOF，而固定版本层本地已有，构建可离线完成。
2. **构建**：`docker compose build support` 通过，构建期 `validate_gate` 通过（门禁不满足时该步骤会直接失败）。
3. **隔离卷演练**：用独立卷 `seckill-rehearsal-support` 起一个新容器，验证首次启动能 `publish_index('/app/knowledge.sqlite' → /data/knowledge)` 并生成 `current.sqlite → releases/634457bb….sqlite` 软链，服务 UP；演练卷随后删除。
4. **切换**：`up -d --no-deps support` 重建容器，保留 `support-data` 卷。升级后 `/data/support.sqlite` 仍为 18 轮 / 6 会话（与升级前一致），知识索引在 `/data/knowledge` 首次初始化。

## 验证

| 检查 | 方式 | 结果 |
| --- | --- | --- |
| 就绪 | `/health/ready` | `{"status":"UP","model_configured":true}` |
| 知识库检索 | 经网关 `POST /api/support/chat` 问“加入购物车会占库存吗” | intent `knowledge`，回答含文档原文“购物车不预留库存”，引用 `购物与账号说明 / 商品尺码与购物车 / v2` |
| 券工具 | 问“我有哪些优惠券” | intent `query_coupons`，返回本人真实券（满 300 减 50，已使用，绑定订单） |
| 无依据拒答 | 问“七天无理由退货怎么算”（知识库无此内容） | 回答“没有找到可靠的知识依据…”，未编造政策 |
| 真实浏览器 | `node tests/browser/support-knowledge-coupons.mjs` | 4/4：浮窗打开、知识回答带来源、券查询走真实工具、无脚本错误 |
| 商城回归 | `node tests/browser/commerce-cart-pay.mjs` | 6/6 仍通过 |
| 历史保留 | 升级前后 `turns`/`sessions` | 18/6 → 18/6 |

证据：`tests/reports/wsl/support-knowledge-coupons-browser.log`、`support-chat/result.json`、`knowledge-answer.png`、`coupon-answer.png`、`cart-pay-browser.log`。

## 未完成与限制

- 发布包 `deploy/knowledge-release/` 不进仓库（含评测正文与索引二进制），因此**换机或清理后重建 support 前必须先重新生成并评测索引**；本次仅在保留该包的本机成立。
- 知识库内容只覆盖“购物/账号/尺码/支付与超时”与内部 Q3 销售演示；像“七天无理由退货”这类政策没有文档，客服会安全拒答而不是编造——需要先把政策写进 `knowledge/` 并重新发布。
- 知识回答会额外调用一次模型做证据核验（`MALL_KNOWLEDGE_REQUIRE_VERIFIER=1`），单次延迟与配额消耗高于普通问答；本轮未做客服容量/延迟复测。
- 云端 `mall.zofolio.top` 已是同类版本，本次未改动云端。
