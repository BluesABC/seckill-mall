# API v1 核心契约

核心契约版本1.2.0，S2于2026-10-12新增凭证接口，S4于2026-10-13实现Java业务，S9增加公共目录分页，S15增加管理员尺码SKU创建接口。C++承担活动缓存查询、验证码/令牌和预扣；Java业务启用后承担账号、商品/活动管理、MySQL订单查询与MOCK支付。阶段验收状态以PROGRESS为准。

S4已通过真实业务验收：Java业务启用后承担账号、商品/活动管理、MySQL权威查询和MOCK支付；具体运行见[订单运行说明](ORDER-RUNTIME.md)，证据见[S4报告](../tests/reports/S4-acceptance.md)。

S3独立RocketMQ转发进程已接通，Broker确认后请求可推进QUEUED。HTTP健康接口的mqIntegrated=false仍表示HTTP进程内部未直接加载SDK；转发进程单独运行，QUEUED不代表MySQL订单已创建。运行方法见[MQ说明](ROCKETMQ.md)。

| 方法与路径 | 用途 | 输入索引 | 输出索引 |
| --- | --- | --- | --- |
| GET /api/seckill/info | 查询活动与商品 | activityId、skuId | 活动时间、价格、展示库存与活动状态 |
| POST /api/seckill/buy | 提交抢购 | requestId、activityId、skuId、验证码凭证、活动令牌 | 请求 ID、受理状态、查询入口；不承诺订单已创建 |
| GET /api/order/status | 查询抢购与订单结果 | requestId 或 orderId | 请求进度、订单 ID、订单状态与失败原因 |
| POST /api/order/pay | 开发MOCK支付入口 | orderId、idempotencyKey | 订单/支付状态 |

## 通用规则

- 用户身份从认证上下文获得，查询与支付校验归属；价格以服务端快照为准。
- requestId作用域、合法重放与受理边界按下文执行；同范围参数与原请求不匹配返回REQUEST_CONFLICT。
- 请求/订单状态使用下文统一枚举；稳定错误码见错误码表，示例为契约样本而非真实订单。
- 普通商品/用户/后台及普通购买已实现（见下文），真实支付回调未接入；验证码/活动令牌见下文已实现契约。

ID、金额分和 UTC 毫秒时间使用十进制字符串，业务 ID 最大有符号64位；requestId/reservationId/orderId 使用小写 UUID。购买固定数量1，活动+SKU+用户一人一单，关闭不释放资格。请求体16KiB上限，未知字段拒绝。

认证使用Authorization: Bearer <64位小写十六进制opaque令牌>，Redis Key为`<prefix>:session:<SHA256(token)>`，Hash字段userId/role/expiresAtMs并设置TTL，角色仅USER/ADMIN；默认prefix=seckill，会话目标2小时。C++从服务端会话解析身份，禁止客户端指定userId。会话发行/注册/登录由S4负责，S2没有公开测试登录或身份伪造入口。幂等范围是activityId+skuId+认证用户+requestId，重试保留ID。其他用户请求结果返回404。

JSON未知字段/重复字段、重复查询键和非规范查询键拒绝400，查询键必须使用文档中的ASCII名称（不接受编码后的同义键）。HTTP body上限16KiB，超出413。当前IP以socket对端为准，不相信X-Forwarded-For；可信代理策略在S6完善。

失败格式：`{"code":"RATE_LIMITED","message":"请求过于频繁","traceId":"...","retryable":true}`。429/503可带Retry-After；客户端超时或依赖错误先按原ID查询，不能推断没扣库存。

## S4 Java基础接口

所有写接口拒绝未知/重复JSON字段，body至多16KiB；数字ID、金额分、时间使用十进制字符串。首页、活动和其他现有列表接口保留各自上限；公共商品目录使用显式分页。Java独立8082，C++8083，统一代理在S5/S6。

| 方法与路径 | 权限 | 请求/行为 |
| --- | --- | --- |
| POST /api/auth/register | 公开，注册限流 | `{username,password}`；201，固定USER角色 |
| POST /api/auth/login | 公开，IP/账号限流 | 同上；200，token/userId/role/expiresAtMs |
| GET /api/auth/me | 已登录 | userId、role |
| POST /api/auth/logout | 已登录 | 撤销当前会话 |
| GET /api/goods | 公开 | 首批最多100个展示SKU：items含goodsId/skuId/title/description/imageUrl/priceFen |
| GET /api/goods/catalog | 公开 | 服务端筛选、排序和分页公共商品目录 |
| GET /api/goods/{id} | 公开 | 当前商品的SKU列表items |
| GET /api/activities | 公开 | READY/ACTIVE/ENDED活动及SKU、时间、价格、DB展示库存 |
| GET /api/orders | 本人 | 本人的订单列表 |
| GET /api/admin/users | ADMIN | 用户列表，不返回密码哈希 |
| PATCH /api/admin/users/{id} | ADMIN | `{enabled:boolean}`；禁用撤销会话，不允许禁用自己 |
| POST /api/admin/goods | ADMIN | `{title,description,imageUrl,priceFen,stock}`；创建商品与首SKU，201 |
| PATCH /api/admin/goods/{id} | ADMIN | `{title,description,imageUrl,enabled}`；逻辑下架影响展示，活动停止用end |
| POST /api/admin/activities | ADMIN | `{name,skuId,stock,priceFen,startsAtMs,endsAtMs}`；划拨SKU库存，READY，201 |
| POST /api/admin/activities/{id}/activate | ADMIN | `{skuId}`；首次预热并激活，相同请求可恢复DB→Redis激活窗口 |
| POST /api/admin/activities/{id}/end | ADMIN | `{skuId}`；停止新购买，处理已受理消息 |
| GET /api/admin/orders | ADMIN | 订单管理列表 |
| GET /api/admin/recovery | ADMIN | 消费失败messageHash/原因/状态和消费/补偿指标 |
| POST /api/admin/recovery/{hash}/replay | ADMIN | 按原始消息重放，保留幂等标识，拒绝伪造/冲突事件 |
| POST /api/admin/recovery/run | ADMIN | 执行一轮有界关闭/outbox/恢复，后台同样自动运行 |

`GET /api/admin/recovery`的`metrics`增加`lastOutboxError`与`outboxDispatchCycles`：独立outbox调度最近轮次的错误类别、成功轮次数。`NONE`仅表示该轮调度未抛出顶层错误，不证明积压已排空；需同时检查`outboxPending`与只读对账。后台outbox派发独立于过期关闭/恢复扫描，显式`recovery/run`仍同步执行。鉴权与原有字段不变。

username为3–64位ASCII字母/数字/下划线/连字符；password至少12字符、UTF-8至多72字节。登录失败统一401，不暴露用户是否存在。注册限制每IP10分钟15次，登录每IP10分钟80次、每账号30次。商品imageUrl为空或`/assets/...`项目资源路径；不接收任意HTML/远程图片URL。活动价不得高于SKU标价，stock正整数且≤100000000。

Java订单查询/支付沿用本文核心契约，依赖错误返回503。`requestState=COMPENSATING`直到Redis回补经持久化屏障成功后才变FAILED；订单创建、支付、关闭均以MySQL已提交状态为准。MOCK支付接口不调用真实支付渠道。新错误码：409 CONFLICT/INSUFFICIENT_STOCK/ACTIVITY_CONFLICT/CACHE_CONFLICT/SELF_DISABLE_FORBIDDEN。

公共目录`GET /api/goods/catalog`支持可选`q`（标题/描述，最多80字符）、`category`（跑步/篮球/休闲/训练）、`maxPriceFen`、`sort`（featured/low/high）、`page`（从0起，默认0）、`size`（默认12，最大48）。返回`items/page/size/total/hasMore`；每件商品以最早SKU作为目录卡片，详情仍可读取该商品全部SKU。页码和大小非法或超过上限时返回400。排序稳定：精选按商品ID倒序，价格排序按价格后再按商品ID倒序。

```json
{"items":[{"goodsId":"108","skuId":"141","title":"AERO/01 · 轻量跑鞋","description":"轻量鞋款","imageUrl":"/assets/shoe-run-v1.webp","priceFen":"89900","sizeEu":"42","category":"跑步","colorway":"白 / 荧光黄","unallocatedStock":"30"}],"page":0,"size":12,"total":105,"hasMore":true}
```

### C++ GET /api/seckill/info

公开查询，必填 activityId、skuId。200响应：
```json
{"activityId":"1","skuId":"1","title":"活动商品","priceFen":"1990","startsAtMs":"1791792000000","endsAtMs":"1791795600000","serverTimeMs":"1791792000100","state":"ACTIVE","stockAvailable":true}
```
活动状态DRAFT/READY/ACTIVE/ENDED/ARCHIVED；stockAvailable只是展示提示。S2读取预热ledger，无缓存返回404，不直接回源MySQL；元数据缺失503。title未预热时使用“SKU <skuId>”标识，普通商品完整展示由S4/S5接口负责。

## GET /api/seckill/captcha

认证必需；query必填activityId、skuId；可选`mode=image|accessible`（默认`image`）。成功200返回一次性挑战ID和有效期，不返回答案。image模式返回6位数字PNG：
```json
{"captchaId":"096d738a-58f8-40e1-a915-87788d02092f","mode":"image","imageDataUrl":"data:image/png;base64,...","expiresAtMs":"1791792060000"}
```
`mode=accessible`返回屏幕阅读器可读取的随机加法题，不返回图片：
```json
{"captchaId":"096d738a-58f8-40e1-a915-87788d02092f","mode":"accessible","challengeText":"请计算 38 加 61，并输入得数。","expiresAtMs":"1791792060000"}
```
挑战绑定认证用户、活动、SKU和epoch，60秒过期，答案仅存SHA256；错误答案最多5次。文字题答案为1–6位数字。两种模式均为基础防刷演示，不能声称抗OCR/自动化求解能力已验证。

## POST /api/seckill/token

认证必需；购买requestId在此阶段生成并绑定，之后buy使用同一个ID：
```json
{"activityId":"1","skuId":"1","requestId":"43c05877-35b9-485e-a1fd-cf20551223e0","captchaId":"096d738a-58f8-40e1-a915-87788d02092f","captchaAnswer":"123456"}
```
`captchaAnswer`必须为1–6位数字；图片挑战要求6位，文字算术题按题面作答。
200返回：
```json
{"requestId":"43c05877-35b9-485e-a1fd-cf20551223e0","activityToken":"<captchaId>.<64位随机hex>","captchaToken":"<64位随机hex>","expiresAtMs":"1791792060000"}
```
Token兑换原子执行，一次挑战只兑换一次，TTL不延长。令牌只保存摘要并绑定用户/requestId/活动/SKU/epoch；不能用于其他请求。兑换响应丢失可重新获取验证码，以相同requestId获取新凭证；此步骤不扣库存。令牌签发和购买均不信任客户端价格/身份。

## POST /api/seckill/buy

认证与上述双凭证必需。动态秒杀地址采用随机活动令牌校验；隐藏路径不替代认证。新请求的双凭证校验与库存/资格/预扣/pending记录处于同一次Lua，挑战与ledger具有同一Cluster hash tag。合法重放在凭证检查前返回旧请求，不再次扣减。
```json
{"activityId":"1","skuId":"1","requestId":"43c05877-35b9-485e-a1fd-cf20551223e0","captchaToken":"opaque-proof","activityToken":"opaque-activity-token"}
```
首次通过同连接的因果写入屏障与WAITAOF本地刷盘边界后202；返回下例核心字段，也包括状态查询协议中的可空订单字段：
```json
{"requestId":"43c05877-35b9-485e-a1fd-cf20551223e0","reservationId":"04a7fd99-bdf0-4c3c-a16a-983bc96e3db3","requestState":"RESERVED","statusUrl":"/api/order/status?activityId=1&skuId=1&requestId=43c05877-35b9-485e-a1fd-cf20551223e0"}
```
重复同范围请求200并返回当前结果，不再次预扣；活动结束也允许合法重试获取已有结果。响应受理不等于订单已创建或已支付。刷盘确认未知返回503 ACCEPTANCE_UNKNOWN，原ID查询，不自动回补。资格/凭证检查前先处理已认证的合法幂等重放，避免凭证一次消费导致重试无法查结果。

## GET /api/order/status

认证必需。query二选一：orderId；或activityId+skuId+requestId，不可混用。
```json
{"requestId":"43c05877-35b9-485e-a1fd-cf20551223e0","reservationId":"04a7fd99-bdf0-4c3c-a16a-983bc96e3db3","requestState":"ORDER_CREATED","orderId":"993c5340-43bd-4ca3-bef9-f278bc36e726","orderState":"PENDING_PAYMENT","amountFen":"1990","expiresAtMs":"1791792900000","failureCode":null}
```
订单尚未生成时订单相关字段为null。请求枚举 RESERVED/QUEUED/ORDER_CREATED/COMPENSATING/FAILED；订单枚举 PENDING_PAYMENT/PAID/CLOSED。查询以MySQL已落库终态为准，Redis在途状态作为补充，不回退已知终态。轮询500ms起步退避到3s，2分钟后提示稍后查，订单生成或失败后停止抢购结果轮询。

C++端点仍仅提供Redis在途/失败结果，按orderId或ORDER_CREATED请求返回503 ORDER_SERVICE_UNAVAILABLE。S4业务查询使用Java同路径（8082）；S5/S6代理统一把`/api/order/*`交给Java，以MySQL结果为准。Java在DB没有请求记录时读取Redis在途状态，已落库记录不被缓存覆盖。

## POST /api/order/pay

认证并校验归属，仅开发MOCK模式：
```json
{"orderId":"993c5340-43bd-4ca3-bef9-f278bc36e726","idempotencyKey":"b6bca05b-f9cd-4d71-bb63-2dcf64a12c10"}
```
200：`{"orderId":"...","orderState":"PAID","paymentId":"...","provider":"MOCK"}`。同键重试返回原结果；已支付不同键也不创建第二笔支付。价格读取订单。支付条件更新同时检查待支付和未过expiresAtMs；关闭或已过期返回409 ORDER_CLOSED。真实支付渠道和验签回调另增契约。

## 稳定错误码

| HTTP | code | 可重试 |
| --- | --- | --- |
| 400 | INVALID_ARGUMENT | 否 |
| 401 | UNAUTHENTICATED | 重新认证 |
| 403 | FORBIDDEN / INVALID_PROOF | 否 |
| 404 | NOT_FOUND（含未知路由与缺失静态资源） | 否 |
| 413 | PAYLOAD_TOO_LARGE | 否 |
| 409 | NOT_STARTED / ENDED / SOLD_OUT / ALREADY_PURCHASED | 否 |
| 409 | STALE_EPOCH / REQUEST_CONFLICT / ORDER_CLOSED | 否 |
| 429 | RATE_LIMITED | 是 |
| 503 | NOT_READY / DEPENDENCY_UNAVAILABLE / ACCEPTANCE_UNKNOWN | 是，先查原ID |
| 503 | BACKPRESSURE / ORDER_SERVICE_UNAVAILABLE | 是，先查原ID |
| 500 | INTERNAL_ERROR | 是，先查原ID |
| 500 | SCHEMA_MISMATCH | 否，先执行数据库迁移 |

`retryable`由错误本身决定，不按状态码一刀切：未知路由（404 NOT_FOUND）与数据库结构落后于代码（500 SCHEMA_MISMATCH，未知表/未知列/SQL语法）都是永久失败，重试不会成功，必须修正部署或执行迁移；Java端ERR日志记录`schema-mismatch cause=...`用于定位，不回传SQL或库结构。

## 已实现健康接口

Java GET /health/live 返回200与进程UP。业务未启用时GET /health/ready为503；启用后检查代码依赖的全部迁移（见下表）、MySQL查询、消费者初始化和Redis PING/AOF always/noeviction，满足则200，否则503并在`reason`中给出首个未满足条件：`MISSING_MIGRATIONS`、`CONSUMER_NOT_STARTED`、`REDIS_UNREACHABLE`、`REDIS_AOF_DISABLED`、`REDIS_AOF_UNSAFE`、`REDIS_EVICTION_ENABLED`、`DEPENDENCY_ERROR`、`SHUTTING_DOWN`。就绪检查所需的迁移清单为`002,003,011,012,013,014,015,016,017,018,019`；新增`scripts/sql`迁移时必须同步追加到`Workers.REQUIRED_MIGRATIONS`，否则数据库落后仍会被报告为healthy。健康接口不使用业务错误格式；就绪不代表生产HA或已验证容量。

C++ GET /health/live为进程UP；GET /health/ready检查Redis可达及AOF=always/noeviction，成功200，失败503。成功响应scope=seckill-and-Redis且mqIntegrated=false，不能作为全商城就绪。C++默认127.0.0.1:8083，为S3 RocketMQ gRPC8081留端口。

## GET /metrics

认证角色ADMIN必需，返回Prometheus文本。包括http_requests/errors、reserved（Lua成功）、accepted（202持久化确认）、acceptance_unknown、replay、rate_limited及处理时长微秒总和。预扣/受理/拒绝分开统计；P95/P99及端到端下单延迟在S7实测。日志只有path/status/traceId/rtUs，不记录Bearer、验证码、双凭证或请求体。

## S5 管理商品列表与前端接入

新增 `GET /api/admin/goods`，Bearer ADMIN 必需，返回 `{items:[{goodsId,skuId,title,description,imageUrl,enabled,priceFen,unallocatedStock}]}`。按 goodsId 降序，最多 100 条，包含下架商品；enabled 为布尔，ID/金额/库存按既有 wire 规则为字符串。普通用户 403、未登录 401。用于后台编辑/下架/重新上架，不暴露给公共商品列表。

前端 hash 页面和同源代理见 [前端运行说明](FRONTEND-RUNTIME.md)。`/api/seckill` 到 C++，包括 `/api/order/status` 的其余 `/api` 到 Java，避免 C++ 在途查询覆盖权威订单接口。客户端保持 requestId/payment idempotencyKey，未知受理先查询，不提交客户端金额或用户身份。

## V009 运动鞋展示属性

003_sneaker_attributes增量迁移加入skus.size_eu/category/colorway。GET /api/goods、GET /api/goods/{id}和ADMIN商品列表新增`sizeEu/category/colorway`字符串；既有goods/sku/price/stock字段保留。GET /api/activities新增十进制字符串`initialStock`，与availableStock一起仅用于DB订单库存占用快照，不是实时Redis预扣百分比。

ADMIN `PATCH /api/admin/skus/{id}`严格body `{sizeEu,category,colorway}`。sizeEu允许空或35–50及半码，category允许空/跑步/篮球/休闲/训练，colorway≤64字符。库存父行锁下若任何activity_stock已引用SKU返回409 SKU_IN_USE；否则仅更新展示属性，不改变库存/价格。USER403、未知SKU404、无效值400。服务就绪覆盖上述全部必需迁移（当前到019）；运行前用`bash scripts/stack.sh migrate`或`python scripts/data.py migrate`应用新增迁移，不改历史SQL。

ADMIN `POST /api/admin/goods/{id}/skus`严格body `{sizeEu,stock}`，201返回`goodsId/skuId/sizeEu/unallocatedStock`。尺码必填且为35–50范围（含半码），库存为1–100,000,000；在事务中锁鞋款行、拒绝同鞋款重复尺码（409 `SKU_SIZE_EXISTS`），新SKU继承鞋款首SKU的标价、类别与配色，库存独立且未分配。USER403、未知鞋款404、参数非法400。创建新尺码不影响原SKU/活动；新SKU需在活动页单独分配活动库存并激活。SKU新增和未分配SKU的属性维护均锁定鞋款行并检查尺码唯一，所有经管理API的同款变更串行执行。

前端尺码按钮只展示该鞋款真实存在的SKU；尺码变体使用独立skuId和未分配库存，可分别建活动并购买。清单不扣库存，quantity仍1；支付和受理保持原契约。后台已支持新增尺码SKU，不支持跨尺码库存共享或合单结算。

## S6 同源部署入口

S7补充：C++业务线程在任何写操作前进行PING连通探测，旧连接断开仅重试该只读探测一次；Lua/库存/WAITAOF未知结果依然不重试。既有404账本缺失、503 BACKPRESSURE/ORDER_SERVICE_UNAVAILABLE/ACCEPTANCE_UNKNOWN契约保持。对账为运维CLI，无新增公开HTTP接口，输出与退出码见[OPERATIONS](OPERATIONS.md)。

默认浏览器地址 http://localhost:18080。业务路径/请求响应保持上述契约：`/api/seckill/*` 路由 C++，其余 `/api/*` 路由 Java。`/health/live` 为 Nginx 存活，`/health/order` / `/health/seckill` 为对应上游就绪，不代表完整容量达标。Nginx API/IP限流可能返回 HTTP429；请求体上限16KiB，超限413。客户端仍使用原 requestId 查询受理结果，不自动换ID重试。

Nginx覆盖客户端转发头，后端仅信任配置的单个网关IP；默认直连不信任。API/CAPTCHA不缓存；访问日志不记录查询参数、Bearer或请求体。部署配置和私有端口见[DEPLOYMENT](DEPLOYMENT.md)。

## 模拟支付凭证与全额退款（2026-11-02）

- `GET /api/order/payment?orderId=<UUID>`：需用户会话，限定本人订单，额外参数拒绝。未支付返回 `paymentState=NOT_PAID, provider=MOCK`；已支付包含paymentId、paidAmountFen、paidAtMs；退款后paymentState=REFUNDED，并含refundId、refundedAmountFen、refundedAtMs。不存在/非本人返回404。
- `POST /api/order/refund`：需本人会话，body仅 `{orderId,idempotencyKey}`，均UUID。仅MOCK成功支付支持全额模拟退款，金额取原支付凭证，不接受客户端金额。同键或不同键重放均返回唯一退款记录。未付款/已关单409 NOT_PAID；其他支付来源409 PAYMENT_CONFLICT。
- `POST /api/order/pay` 保持原字段兼容，新增支付凭证详情与paymentState；已退款订单重复pay仍返回REFUNDED，不生成新支付或重新扣款。
- 财务与履约分开：订单仍PAID，原payments.status仍SUCCEEDED；mock_refunds是独立全额退款凭证。净额为原支付减退款，不能只依据订单PAID标签判断净收款。退款不回补库存、不退货、不重置秒杀资格。无真实资金或第三方回调。

## 普通商城与秒杀物流（T059）

普通商城独立订单/明细，不伪造活动或预留。购物车/地址/结算/订单/履约/补货完整契约见[普通商城说明](ORDINARY-SHOP.md)。用户接口均检查归属；管理员补货与发货检查ADMIN。原商品详情SKU新增unallocatedStock字符串，供普通购买展示，以结算条件更新为准。原秒杀订单退款新增保护：已发货/已收货返回409 REFUND_NOT_ALLOWED；填写地址和发货不改原PAID/库存事实。

## 微信 Native APIv3（T060）

普通/秒杀订单已增加Native预下单、主动查单、确认关闭、全额退款及支付/退款通知接口，完整字段与状态见[微信支付接入](WECHAT-PAY.md)。默认MOCK、无商户不出二维码；真实商户联调尚未执行。真实模式拒绝旧MOCK支付入口；有微信意图时，即使切回MOCK也不能绕过它付款/退款或提前释放库存。通知原始UTF-8正文验签/解密后才落账，成功204；不信任客户端金额或支付跳转。


2026-11-02 订单购买信息：普通结算后定位新订单，明确标注订单号、下单时间并展开收货信息；秒杀状态接口补充title/imageUrl/sizeEu/quantity/createdAtMs，详情显示商品、尺码、数量、时间。普通订单保留既有购买快照；秒杀商品名称/尺码为当前商品资料，金额与数量来自持久订单。关联G03/G13。验证见build/wsl/order-info-build.log。

## 模拟收银展示（T062）

`POST /api/payments/mock/session`，Bearer登录；严格请求字段：`orderKind`（SHOP/SECKILL）、`orderId`（UUID）、`method`（WECHAT_DEMO/DIRECT_DEMO）。返回`orderId/orderKind/method/provider=MOCK/state=WAITING_CONFIRMATION/amountFen/expiresAtMs`；金额/时间为十进制字符串。WECHAT_DEMO另返回`qrImage` PNG data URI；DIRECT_DEMO无该字段。

接口只读本人有效待支付订单，不创建支付凭证或改订单；二维码是演示文本，不是真实微信收款链接。错误：401未登录、400未知/伪造字段或无效枚举、404非本人/不存在、409已付/关闭/过期（ORDER_CLOSED）或真实模式/已有微信意图限制。二维码返回后订单仍可能并发过期；最终确认以原支付事务校验为准。

“模拟已支付”复用`POST /api/shop/orders/{id}/pay`（body为idempotencyKey）或`POST /api/order/pay`（orderId/idempotencyKey），不接受客户端金额。前端随后查询原订单确认已付款；网络异常查询原订单，重试沿用同一幂等键。[完整步骤](DEMO-CASHIER.md)。

## 收货前置与订单删除（T063）

新增`POST /api/shop/seckill/checkout`，在秒杀预扣前提交本人收货快照；缺失收货标记的新buy请求返回409 ADDRESS_REQUIRED且不扣库存。异步消费者再核对SQL快照，缺失时持久补偿，不创建订单。新增`POST /api/shop/seckill/{id}/cancel`及`DELETE /api/shop/orders/{id}`、`DELETE /api/shop/seckill/{id}`。删除只允许本人终态订单，非终态409 ORDER_DELETE_NOT_ALLOWED；重复删除幂等，列表过滤而底层凭证保留。字段、状态与错误详见[完整契约](ORDER-SHIPPING-DELETE.md)。

T064：GET /api/auth/profile 需要本人 Bearer 会话，返回 userId、username、role、createdAtMs，不返回凭据。商城客服使用本地规则知识库，不查询订单。微信网站扫码登录待开放平台应用及回调域名。

## 模型客服

登录后可通过右下角浮标打开聊天。服务端调用兼容 Chat Completions 的 HTTPS 接口。请在本机 deploy/.env.stack 配置：

- MALL_SUPPORT_ENDPOINT：服务商提供的完整 HTTPS Chat Completions 地址。
- MALL_SUPPORT_MODEL：服务商提供的模型名。
- MALL_SUPPORT_API_KEY：服务商密钥，仅在本机填写。

重新构建并启动订单服务和前端后生效。POST /api/support/chat 接受 messages 数组，按 user、assistant 交替并以 user 结尾，返回 answer。最多携带最近四轮问答和当前问题。规则或商品查询未命中时，服务可将聊天内容发送到配置的模型做澄清。此时缺少模型配置会返回 SUPPORT_NOT_CONFIGURED。

客服每轮附带最多12条当前公开SKU快照，包括普通售价、普通库存、尺码、颜色和商品页路径。普通库存不代表活动库存。回复长度上限150字符，超过上限或含多个问号时返回简短兜底。模型只获得公开目录与对话内容。

客服加购由前端按当前公开目录匹配有货尺码，确认 SKU 和数量后复用现有购物车 PUT 接口。模型回复不会直接发起购物车写入。未配置模型或模型请求失败时，界面使用商城规则知识库。

## 账号安全

已登录用户可用 POST /api/auth/password 提交 password（当前密码）与 newPassword（新密码），成功返回 PASSWORD_CHANGED 并撤销该用户的全部会话。新密码沿用注册的 12 字符和 BCrypt 72 字节规则。当前密码错误返回 403 CURRENT_PASSWORD_INVALID，新旧密码相同返回 400 PASSWORD_UNCHANGED。

POST /api/auth/logout-all 无请求体，成功返回 LOGGED_OUT，撤销本人所有会话。POST /api/auth/logout 用于退出当前会话。

HTTPS 浏览器调用登录接口时发送 X-Mall-Browser: 1。响应设置 HttpOnly Cookie，JSON 返回 browserSessionId 代替 token。后续请求发送 X-Mall-Session，网关匹配 Cookie 后转发。显式 Bearer 客户端仍可继续使用原登录方式。

邮箱接口包含 GET /api/auth/recovery/config、POST /api/auth/email（邮箱及当前密码）、POST /api/auth/email/confirm（验证令牌）、POST /api/auth/recovery（邮箱）、POST /api/auth/recovery/complete（重置令牌及新密码）。邮箱操作需要 HTTPS。

管理员可用 GET /api/auth/mfa 查询状态、POST /api/auth/mfa/enroll 创建待确认密钥、POST /api/auth/mfa/confirm 启用。启用后，正确密码但缺二次验证码的登录返回 409 MFA_REQUIRED。验证码或恢复码通过 mfaCode 提交。失效验证码返回 401 MFA_INVALID。

微信接口包含 GET /api/auth/wechat/config、POST /api/auth/wechat/start、POST /api/auth/wechat/bind、GET /api/auth/wechat/callback。绑定需要普通用户会话和当前密码。第三方回调由浏览器打开，成功跳回商城。见[账号安全说明](ACCOUNT-SECURITY.md)。

客服 chat 兼容 answer，规则命中附 source，商品命中附 items（最多 12 个匹配在售 SKU）。PUT /api/shop/cart 可选 mode=minimum，确认后按当前购物车数量与请求数量较大值保存，并在服务端检查可售库存。

客服多轮目录查询读取请求内近期用户消息。显式追问继承上一轮商品条件，规则话题结束筛选上下文。模糊降预算先询问新上限。

## T073 Python客服与普通售后

启用compose.support.yml后，POST /api/support/chat由Python处理，Bearer认证；messages保留原交替role/content格式，新增可选confirmation（服务端五分钟确认token）和cart_choice（sku_id、quantity，商品卡明确选择）。返回answer、可选items/source/data/confirmation/requiresConfirmation、decision；失败含error=true。决策枚举add_to_cart/query_order/request_refund/clarify/escalate，模型不是权限主体。前端确认后再提交同token，动作参数不能随确认请求修改。

Java POST /api/support/knowledge复用原客服公开规则/SQL检索；旧/api/support/chat仅用于未启用Python覆盖层的兼容环境。

普通售后：GET/POST /api/support/cases；GET /api/support/cases/{id}；POST /api/support/cases/{id}/tracking。创建字段kind(REFUND/RETURN/HUMAN)、orderId(HUMAN可空)、reason、idempotencyKey(UUID)。物流字段carrier/tracking。GET /api/admin/support/cases为管理员队列；POST /api/admin/support/cases/{id}/{approve|reject|receive|refund-request|close}字段returnAddress（非批准退货可空）。POST /api/admin/support/cases/{id}/settle仅结算MOCK，重复请求不重复回补。所有订单/工单读取和用户写入均从认证会话确定本人，禁止凭订单号或手机号越权。详情见SUPPORT-AGENT.md。

T075：客服decision新增product_name和size（EU尺码字符串）。缺少尺码/数量时返回missing_slots，不生成confirmation；追问通过认证用户绑定的30分钟shopping上下文补齐，实际SKU由Java实时目录返回值解析。确认接口不变。

T076：缺尺码/数量的客服响应除missing_slots外也返回实时目录items，包含imageUrl，供聊天商品图展示；确认和权限边界不变。

T077：POST /api/support/chat遇到明确新动作时切换任务，已提交工单不会删除；旧任务未执行confirmation不可再使用。正常补齐槽位不自动增加失败计数，写操作仍需新任务确认。

T078：退款追问响应missing_slots明确列出order_id/reason，只追问缺失字段；订单号支持纯UUID和“订单号：UUID”，不代表订单权限或退款资格已验证。正式申请仍经本人订单查询及Java状态校验。

T079：客服公开请求/响应格式不变，内部新增Plan/Execute、只读ReAct循环、模型Reflection和最终Verify。失败仍返回error=true，退款提交仍为申请。最大4次读取尝试、临时只读错误最多重试一次，写操作不由模型自动重试；正式业务权限继续由Java校验。


2026-11-20 T080（AI，进行中）：客服生产改造 skill 已写入 .agents/skills/support-production/SKILL.md；已实现配额检查写事务串行化、审计索引及连接/状态库故障稳定503。初次 WSL pytest 因缺 fastapi 收集失败，正在修复隔离依赖；尚未完成生产门禁，不宣称生产可用。耗时：未记录。


## 2026-11-20 T081 客服会话隔离（AI，进行中）

Python chat 新增可选 session_id（UUID）；响应返回该字段。不传时兼容每用户固定会话。服务端校验会话属于当前 Java 认证用户，不存在/越权返回404；同会话处理中返回409。历史保存在 SQLite turns，每轮模型上下文取最近4轮，不采信客户端传入的旧助手回复。补槽、人工状态、待确认操作按会话隔离，配额仍按用户计算。GET /api/support/sessions/{session_id} 返回最近100轮，仅限拥有者。前端传递 session_id，提供新会话按钮，身份变化清空页面上下文。

边界：尚未提供会话列表和刷新后自动恢复界面；历史未配置保留周期。当前300秒占用租约不是分布式执行锁，运行超过租约仍有并发风险，生产上线前必须替换为带续租及 fencing 的锁或单实例会话执行器。SQLite 单实例部署限制保持。未完成完整生产验收。耗时未记录。


### 2026-11-20 T081 历史列表与恢复补充

已实现 GET /api/support/sessions：仅返回当前认证用户最近100个有消息会话的 id/last_turn/turn_count，不包含正文。Nginx support.conf 增加列表/历史路由。前端历史选择器恢复最近100轮；sessionStorage 仅按用户保存当前会话ID，刷新后经认证读取服务端历史，不缓存消息正文。恢复的历史不重新展示可执行确认按钮。身份或会话变化通过版本标识丢弃过期聊天/历史响应；加购第二次确认前检查身份是否变化。

验证：WSL `build/wsl/support-venv/bin/python -m pytest src/support -q` 退出0，29 passed（16.55秒），证据 tests/reports/wsl/support-session-list-unit.log；WSL source scripts/env-wsl.sh 后 src/web npm run build 退出0（3.78秒）。真实浏览器刷新/切换、Nginx运行配置和真实模型回归未运行，T081保持进行中。此前“尚未提供列表和刷新恢复”的实现状态由本条替代；300秒占用租约与历史保留周期问题仍开放。耗时未记录。


2026-11-20 T083（AI，进行中）：客服就绪检查、请求关联日志与历史认证状态修复已实现；WSL32项通过，真实监控/故障演练待办。详见 [运行检查报告](../tests/reports/SUPPORT-operations.md)。耗时未记录。


2026-11-20 T084（AI，进行中）：人工转接的幂等恢复。新增human_ops，每会话一条人工接管操作，调用前持久化键与原始原因；响应丢失/重启后保持参数一致并沿用原键，成功结果持久复用。同会话再次转人工复用原工单，独立新诉求使用新会话。普通已完成确认先返回DONE结果，再检查待执行确认有效期，避免旧回执不可查。未知确认写仍不自动重做。

新增 src/support/test_handoff_recovery.py：故障HTTP模拟接单后响应丢失，重建Agent、改变用户措辞，再提交保持键与原因一致。真实SQLite状态、业务HTTP替身，不能替代真实Java/支付验收。证据 tests/reports/wsl/support-handoff-unit.log。耗时未记录。


2026-11-20 T085（AI，进行中）：请求预算。每轮通过ContextVar设置45秒协作式预算并在结束复原；业务调用前拒绝过期请求，HTTP timeout取min(15秒,剩余时间)。意图/规划/工具选择/反思模型调用前后均检查截止，迟到模型结果不能触发后续写。model阶段日志仅有类型与耗时，无内容。预算不是硬中断：SDK在途调用、SQLite等待与清理可能超出45秒；尚未验证客户端断开传播和生产延迟SLO。

WSL `build/wsl/support-venv/bin/python -m pytest src/support -q` 退出0，35 passed（19.41秒），证据 tests/reports/wsl/support-budget-unit.log。新增过期写零调用、迟到模型结果丢弃测试。Docker外部状态重查：Windows客户端已安装，但docker info提示dockerDesktopLinuxEngine管道不存在；WSL Ubuntu/docker-desktop发行版存在，Ubuntu未接通Docker。真实容器链路尚不可用，未以Windows测试替代WSL。耗时未记录。


2026-11-20 T083工具监控补充（AI，进行中）：ContextVar贯穿请求/模型/工具日志，工具记录白名单名称、执行状态与毫秒耗时，不含参数/响应；新增HTTP过载拒绝无业务调用、容量未误释放及日志关联/隐私测试。模型客户端输出上限1200 tokens（新配置尚需真实模型复验）。WSL pytest退出0，证据support-observation-unit.log。采集、告警与生产容量门禁仍待办，不能将结构化日志称为监控部署完成。skill补充真实测试入口和重启权限边界。耗时未记录。


2026-11-20 T087有界排队（AI，进行中）：POST客服改为异步受理，50总在途上限、4执行槽、40秒等待超时；额外请求429 QUEUE_FULL，排队超时503 QUEUE_TIMEOUT，Retry-After=1。排队不占同步业务线程，开始前检查连接；在途业务shield并等待实际结束再释放执行槽。执行阶段45秒协作预算与排队时间分开；不是硬实时90秒保证。单实例内存队列不持久，进程重启后客户端仍需查询原操作，不能自动重发写。

WSL既有回归39项通过（33.12秒），support-queue-unit.log；新增真实ASGI 51请求测试1项通过（15.79秒），50排队超时+1超额拒绝，业务零调用，之后容量恢复，support-queue-boundary.log。尚未部署新排队镜像/测试50真实模型请求；Nginx单IP burst20及每用户20次/分钟仍独立约束，不得把ASGI测试称为50用户线上容量通过。耗时其他未记录。


2026-11-20 T087真实50突发通过：50/50成功、0拒绝、恢复成功，P95约44.8秒、最大46.8秒。排队最终60秒、网关120秒及客服单IP burst60；每用户限流保留。详见 [50人报告](../tests/reports/SUPPORT-fifty.md)。这是单次突发，持续容量和响应时间SLA未验收，任务保持进行中。


2026-11-20 T088（AI，进行中）：客户端取消后的并发配额。业务任务加入running_tasks强引用，任务完成回调负责释放执行/总受理配额，HTTP取消不再进入等待任务的可再次取消路径；生命周期退出等待在途任务。Compose stop_grace_period=120s，Uvicorn graceful timeout=110s。仍需实际容器取消/部署中断演练，不宣称硬终止保证。

WSL `python -m pytest src/support/test_queue.py src/support/test_operations.py -q`（support-venv）退出0，5 passed（16.97秒），证据support-cancellation-unit.log；测试人为挂住业务线程，取消HTTP后断言仍占执行槽/任务，线程结束后恢复。Uvicorn --help确认参数支持，Compose config --quiet退出0。新取消/退出配置未部署，不归入此前50人测试的代码版本。耗时其他未记录。


2026-11-20 T083内部采集指标（AI，进行中）：新增observability.py线程安全、固定基数Prometheus文本接口GET /metrics（内网，无公网路由）。mall_support_requests_total按status_class计数；mall_support_stage_seconds按request/queue/model/tool统计累计bucket、count/sum，进程重启清零。工具/模型失败耗时仍统计，队列耗时仅统计已开始执行者；超时/拒绝通过HTTP状态计数，不可误解为全量排队分布。Dockerfile纳入模块。

WSL完整pytest退出0，42 passed（33.26秒），证据support-metrics-unit.log；含1000次并发计数与bucket累计正确性、非法stage拒绝。新版指标尚未部署/采集联调；采集平台和告警去向已询问用户，未擅发外部消息。耗时其他未记录。


2026-11-20 T089（AI，进行中）：会话历史游标分页。GET /api/support/sessions/{id}支持before（正整数轮次ID）与limit（1..100默认100），返回turns.id字符串和next_before字符串或null，结果仍按时间正序；认证归属在分页前检查。使用session_id/id索引，按id反向游标读取，避免偏移分页随新消息移动。前端加载更早记录前置拼接，代际检查阻止跨会话响应，历史确认不恢复执行按钮。

WSL pytest43项通过（34.66秒），证据support-history-pages-unit.log，含130轮跨页无重复、游标跨用户404和非法limit。前端构建尚在执行，新接口/UI尚未部署及真实浏览器分页未验收。耗时其他未记录。


2026-11-20 T083业务失败监控（AI，进行中）：新增mall_support_failures_total固定kind=business/model/tool，HTTP200且error=true也计业务失败；模型降级和工具失败分开计数。巡检按业务失败增量>=3报告BUSINESS_ERRORS_INCREASE，计数重置兼容。WSL src/support + tests/test_support_probe.py 完整47项通过（26.77秒），support-business-metrics-unit.log，含HTTP200业务失败计数与无5xx时巡检异常判定。新指标/巡检逻辑尚未重新发布到云端，不能视为线上已覆盖；原巡检仍健康。耗时其他未记录。


2026-11-20 T083补丁线上核对：support当前镜像99c142a01160健康、巡检timer active/service success；业务失败指标已部署，真实模型+指标存在性复验通过，SUPPORT-cloud-business-metrics-release.json与smoke.json。更新前状态快照保留，order/gateway未重建。

T092：用户明确两个站点浏览器均正常。WSL Chromium通过SSH SOCKS在真实HTTPS域名验收：保持证书校验、Cookie HttpOnly/Secure/Strict、登录JSON无Bearer、模型查询与刷新历史通过，support-cloud-cookie/result.json及log。临时SSH私钥Linux权限副本已在finally清理，不输出或存入报告。直连测试网络reset仍有诊断证据，不再视为全局站点不可用。

T093：用户明确聊天正文保留30天、告警走企业微信/飞书（具体类型待答）。已部署30天活跃turns小时清理timer，分批1000最多100批，未完成积压下次处理；确认/幂等/工单不删除。WSL边界和EXECUTING保留测试通过，support-retention-unit.log；云端timer active、service success，SUPPORT-cloud-retention.json。备份历史正文仍可能保留，备份生命周期/异地加密另待定义。机器人地址未配置，未向外发送消息。耗时未记录。

2026-11-21 T095：客服HTTP契约不变。购物意图的内部search_products工具新增可选exact_style；批准计划和执行阶段使用相同参数。精确款式从公开商品目录定位，再读取完整尺码；纯尺码/数量回复保留该session已选款式。

2026-11-21 T096：PUT /api/shop/cart的mode仍为可选；不传时设置绝对数量（可增可减），mode=minimum用于客服的最低数量幂等写。修复字段校验错误，不改变公开契约。账户users行无自动过期清理，登录会话两小时与账号保留独立。

2026-11-25 T097：新增本机知识库CLI build/search，尚未增加公开HTTP接口。未来search_knowledge只读工具的internal权限必须来自后端鉴权，不接受用户或模型自报角色。

2026-11-25 T098：增加本机演示PDF转换CLI，输出知识MD及PDF来源名/哈希/页码。没有新HTTP接口，不开放匿名PDF上传。

2026-11-25 T097：POST /api/support/chat响应新增可选citations数组，字段id（文档ID）、title、version、section、source、data_kind；answer附同样的可读来源。Decision新增knowledge意图；内部search_knowledge工具仅接受query，不接受客户端角色/internal授权。没有新增匿名检索或文档上传HTTP接口，沿用会话认证及所有权检查。

T100候选版本（未发布）：citations增加chunk_id、visibility、valid_from、valid_until。历史接口与模型历史上下文读取时重新检查当前身份、文档撤回和引用有效期；受限引用返回historical_evidence_unavailable并隐藏原回答正文。

T100候选：同session的短知识追问可继承最近30分钟的可见知识问题；knowledge_query为服务端内部存储列，不增加客户端入参。原有session所有权检查、正文保留策略及交易确认边界不变。

T103开发中（未部署/未完成MySQL验收）：GET /api/coupons/campaigns?limit=20&before=0（活动ID游标）；POST /api/coupons/campaigns/{id}/claims（仅requestId，当前PUBLIC）；GET /api/coupons/claims/{requestId}（本人）；GET /api/me/coupons?limit=20&before=&state=ALL（券UUID游标）。均需认证，分页上限100，越权领取结果404，列表items数字转字符串并返回nextBefore；状态可选AVAILABLE/LOCKED/USED/EXPIRED/ALL。

T103后台开发中（未部署）：POST /api/admin/coupon-templates（title/kind/thresholdFen/faceFen/scopeKind/scopeTargets/allowSeckill/validFromMs/validUntilMs）；POST /api/admin/coupon-campaigns（templateId/mode/totalCount/claimFromMs/claimUntilMs），新建DRAFT；POST /api/admin/coupon-campaigns/{id}/state（state=ACTIVE或STOPPED）。金额/ID/时间为十进制字符串，scopeTargets为文本数组，allowSeckill为布尔；管理员鉴权，模板不可原位修改，停止不撤销已发券。

T103定向批次开发中（未部署）：POST /api/admin/coupon-issue-batches，正文batchId(UUID)/campaignId/reason/userIds(最多100个十进制用户ID字符串)，仅DIRECT活动；GET /api/admin/coupon-issue-batches/{id}；POST /api/admin/coupon-issue-batches/{id}/retry。均管理员鉴权，批次内容不可变，逐用户结果持久化，续跑保持原发放请求键。

T103开发中：POST /api/shop/checkout/quote 接受items及可选userCouponId，返回goodsAmountFen/eligibleAmountFen/couponDiscountFen/payableAmountFen/quoteHash，不占券。POST /api/shop/checkout原items/addressId/idempotencyKey兼容，使用券时额外同时传userCouponId和64字符quoteHash，重新算价不一致返回409 QUOTE_CHANGED；金额均整数分字符串。尚未完成真实支付回归/部署。

T103开发中：POST /api/shop/checkout/coupons，正文items与可选before(券UUID)，每页50，返回items/nextBefore；每项userCouponId/title/available，可用项discountFen/payableAmountFen/quoteHash，不可用项reasonCode。只查询本人，不占券；该分页不承诺跨全钱包的最优推荐，前端需明确选择并最终试算。

T103开发中：GET /api/me/coupon-notifications?before=（UUID游标，每页50）；POST /api/me/coupon-notifications/{id}/read（幂等标读）。均认证本人数据，越权404，到账通知由outbox事务写入收件箱，不等同已阅读。

T103抢券C++开发中：POST /api/seckill/coupons/claim，正文campaignId/requestId均字符串，真实认证，202表示预占处理中、200表示原请求/同用户领取重放，返回statusUrl；GET /api/seckill/coupons/result?campaignId=&requestId=，越权404。NOT_READY/BACKPRESSURE为503，连接未知ACCEPTANCE_UNKNOWN持原请求查询，不能当到账。预热/消费接入未完成，未部署。

T103开发中：POST /api/admin/coupon-campaigns/{id}/flash/publish 或 /flash/stop（管理员，无正文）执行抢券账本版本发布/停止；常规state接口不能操作FLASH。已有运行版本但账本缺失返回409 LEDGER_RECOVERY_REQUIRED，不自动恢复余量。该接口尚待真实依赖验收，未部署。

### T103 优惠券管理查询（开发中）

- `GET /api/admin/coupon-templates`、`GET /api/admin/coupon-campaigns`：管理员权限，`limit`默认20、范围1..100，`before`可选正整数ID游标；按ID倒序，返回`items`和`nextBefore`（无下一页为空字符串）。数据库列名采用snake_case，数字字段以十进制字符串返回，避免浏览器BIGINT精度丢失。
- `GET /api/admin/coupon-templates/{id}`：管理员权限，模板字段及`scopeTargets`有序字符串数组；不存在返回404 `TEMPLATE_NOT_FOUND`。普通用户返回403。
- 此处仅为管理查询增量，不代表优惠券全链路或前端已完成。

### T103 秒杀选券接口增量（开发中）
- `POST /api/shop/seckill/quote`：认证用户提交字符串`activityId`、`skuId`、`userCouponId`（空字符串表示不用券），返回`goodsAmountFen`、`discountFen`、`payableAmountFen`、`quoteHash`。以活动价计算，规则须显式allow_seckill。试算不锁券。
- `POST /api/shop/seckill/checkout`：旧四字段保持兼容；选券时同时增加`userCouponId`、`quoteHash`，与地址和原requestId冻结。原请求改地址/券/报价返回CHECKOUT_CONFLICT，报价变化返回QUOTE_CHANGED。
- 异步建单重新试算并锁券；可确定的券失败先回滚建单事务，再登记既有补偿事件，不生成原价订单。此增量尚待真实预占/MQ/建单/支付/关单全链路验收。

- T103：`POST /api/shop/seckill/coupons`提交`activityId`、`skuId`及可选`before`用户券UUID游标，按活动价与SECKILL规则分页返回本人券可用性、优惠/应付/报价摘要或reasonCode，沿用普通结算50条分页；不会按普通商品规则绕过秒杀禁券。

T103结算券选项增量：普通`POST /api/shop/checkout/coupons`与秒杀`POST /api/shop/seckill/coupons`首屏（before为空）增加`recommended`，值为null或含userCouponId/title/available/discountFen/payableAmountFen/quoteHash的推荐对象。推荐比较全部本人有效券，独立于50条列表分页；相同实际优惠优先更早失效再按ID升序。后续页不重复计算推荐，试算不锁券，建单仍复核。


## 商品销量榜（T110）

公开只读 `GET /api/goods/rankings?window=7d&limit=10`。window 可选 7d（默认）或 30d，limit 为 1–50，默认 10。非法值返回 400 INVALID_RANKING_QUERY。快照未发布、统计模式不匹配返回 503 RANKING_NOT_READY，超过五分钟返回 503 RANKING_STALE。200 的 items 允许为空。

```json
{"window":"7d","asOfMs":"1797000000000","demo":true,"items":[{"rank":1,"goodsId":"1","title":"AERO/01","imageUrl":"","soldUnits":"8","inStock":true,"availableSizes":["42"]}]}
```

示例数据仅说明字段。销量按款合并，按件数降序、同量商品 ID 升序排列。普通现货与尺码在查询时读取，秒杀活动库存单独管理。
