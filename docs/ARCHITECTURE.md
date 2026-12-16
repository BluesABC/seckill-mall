# 架构设计基线

S4设计基线1.4.0。C++HTTP/Redis预扣、RocketMQ传输与Java事务订单/身份/MOCK支付/关闭/outbox/在途恢复已通过WSL验收，容量与生产恢复时延待S7实测。API核心契约保持v1.0.0，MQ/订单取舍见ADR-011/012。

## 服务与数据流

```mermaid
flowchart LR
    W[TypeScript 前端] --> N[Nginx]
    N --> S[C++ 秒杀网关与核心]
    N --> O[Java 订单与管理服务]
    S --> R[(Redis 原子预扣与恢复记录)]
    S --> Q[RocketMQ Broker 与 Proxy]
    Q --> O
    O --> D[(MySQL 库存 订单 支付)]
    O --> R
    O --> C[超时关闭 补偿 对账]
    C --> D
    C --> R
```

1. 前端展示活动并减少重复点击；Nginx 与 C++ 网关执行服务端限流和身份校验。
2. C++ 服务执行 Lua，原子校验库存、资格并预扣，同时形成可恢复请求记录。
3. pending转发器通过RocketMQ官方C++ SDK投递，保留eventId解决重复投递；用户当前选择见ADR-009。
4. Java 消费者在 MySQL 事务内以唯一约束、条件库存更新创建订单；事务提交后 ACK。
   RocketMQ Proxy消息不可见期配置30秒；PushConsumer自动续租活跃处理，断线未确认消息可在租约到期后重投。WSL单Broker硬停验收见[S13](../tests/reports/S13-acceptance.md)，不代表生产SLA。
5. 用户轮询请求/订单状态，待支付订单可支付或超时关闭；关闭与回补幂等。
6. 对账检查可售、在途预留、未支付占用和已支付占用的守恒，异常通过可审计机制恢复。

## 状态机

请求和订单分别记录，名称与API、SQL、C++枚举统一；状态迁移事务在S4实现。

```mermaid
stateDiagram-v2
    [*] --> RESERVED: Lua 预扣
    RESERVED --> QUEUED: 确认可恢复投递
    QUEUED --> ORDER_CREATED: 订单事务提交
    RESERVED --> COMPENSATING: 确认终止
    QUEUED --> COMPENSATING: 下单终止
    COMPENSATING --> FAILED: 幂等释放预留
    ORDER_CREATED --> [*]
    FAILED --> [*]
```

```mermaid
stateDiagram-v2
    [*] --> PENDING_PAYMENT: 订单创建
    PENDING_PAYMENT --> PAID: 支付条件更新成功
    PENDING_PAYMENT --> CLOSED: 超时关闭条件更新成功
    PAID --> [*]
    CLOSED --> [*]
```

PAID 与 CLOSED 竞争同一状态迁移；回补完成状态另行记录。投递未知不能直接转失败并回补，迟到支付需独立处置。完整约束见 [一致性约束](../.agents/skills/seckill-mall/references/consistency.md)。

## 库存与数据结构

活动准备事务从SKU的unallocated_stock划拨到activity_stock；本期只售卖活动分配库存，普通购买路径另设计。MySQL available_stock在订单创建扣减，Redis stock在预扣时扣减。库存守恒口径：Redis可售+在途预留+未支付订单占用+已支付占用=活动初始库存；关闭回补归还可售，重复MQ消息不算新占用。

[SQL](../scripts/sql/001_schema.sql)定义用户、商品、SKU、活动、活动库存、请求、订单、支付、outbox和对账表。消费事务采用统一锁顺序：先FOR UPDATE锁定活动库存父记录并校验版本/价格→请求幂等→购买唯一性→库存条件更新→创建订单与ORDER_CREATED outbox→更新请求状态。先插入引用库存的子记录再升级父锁可能形成FK共享锁升级死锁；所有路径保持相同锁顺序，1213/1205有限退避后重试整个事务，任一步失败回滚。支付/关闭仍使用DB条件更新竞争待支付状态与到期时间。

| Redis Key/字段 | 用途 | 生命周期 |
| --- | --- | --- |
| seckill:{activityId:skuId}:ledger | Hash：库存/时间/epoch/价格/ID、pendingCount和durabilityFence | 活动与恢复期不设TTL，归档且对账通过后清理 |
| ledger user:<userId> | reservationId，购买资格占位 | 关闭/失败不释放，直到归档 |
| ledger req:<userId>:<requestId> | 请求状态JSON | 同ledger |
| ledger pending:<reservationId> | 待投递消息JSON | 确认投递/落库或终止后置空墓碑，转发器忽略空值；归档清理 |
| ledger release:<eventId> | 回补去重 | 同ledger |
| seckill:session:<tokenDigest> | Hash：userId/role/expiresAtMs，会话由S4发行 | 目标2小时，注销删除 |
| seckill:limit:ip/user/proof:<digest> | 从首次请求开始的固定窗口计数 | IP/用户1s，验证码签发60s |
| seckill:{activityId:skuId}:challenge:<captchaId> | JSON挑战/双凭证摘要/用户/requestId/epoch绑定 | 固定60s，兑换不延长，错误答案最多5次 |
| seckill:ledgers | 服务访问活动ledger的发现集合 | S3周期扫描、归档清理 |

[reserve.lua](../src/seckill/lua/reserve.lua)以一次HSET写库存、资格、请求、pending及pendingCount；S2 HTTP采用安全模式，两Key同hash tag，凭证与预扣原子校验。S1内部模式仅用于受信存储测试，不向HTTP暴露。单热点集中在一分片，分桶优化须后续实测。

cpp-httplib有界线程池默认8线程/128排队任务，可用`MALL_HTTP_WORKERS`与`MALL_HTTP_QUEUE`调节；HTTP读写超时3s/body16KiB；线程独享hiredis连接，不跨线程共享context，连接500ms/命令1500ms。队列满时库在解析前关闭TCP，不等同HTTP429；客户端保留requestId查询/重试。默认单活动pending上限10000，Lua原子背压，确认发布/终止时原子降低计数。无库存/资格覆盖恢复行为。T048本机WSL长测显示仅增线程/排队不能代替热SKU的MySQL锁串行与下游排空能力，S16当时未通过v0.1持续容量门禁；后续S17本机专项结果见PROGRESS V023。

S17修复了关键路径的工作量放大：活动信息只HMGET固定9字段，不读取包含全部请求历史的混合ledger。cpp-httplib每个socket占用worker，因此C++后端每连接一次响应后关闭并启用TCP_NODELAY，防止Nginx缓存的空闲连接耗尽线程；浏览器到Nginx的连接复用不变。新预扣的Lua已明确写入时，直接在同连接WAITAOF；只读重放仍先写causal fence，未知结果仍按同requestId查询。Java消费用一次HMGET读取四项原始凭据；outbox以事件主键join锁定事件与请求，依赖既有FK保证库存父行存在，保留逐事件事务与Redis持久化确认。Relay成功非空轮次立即再扫，空轮次100ms，失败200ms起有界退避。S17完整持续门禁结果以PROGRESS最新记录为准；不改写T048历史失败。

验证码支持随机6位PNG与屏幕阅读器可读取的随机加法题两种模式；答案摘要存Redis，身份来自Redis会话。二者都是基础防刷，不宣称能抵御OCR/自动化求解。IP取socket对端而非XFF，S6需实现明确可信代理策略。Lua原子隔离不等于运行时错误自动回滚，依据[Redis Lua](https://redis.io/docs/latest/develop/programmability/eval-intro/)，专用命名空间与noeviction仍是前提。

## 消息与故障协议

消息采用UTF-8 JSON，[schema](contracts/reserved-event.schema.json)与[示例](contracts/reserved-event.example.json)定义字段。eventId=reservationId，schemaVersion=1，quantity=1，ID/金额/UTC毫秒为字符串。主Topic`seckill_reserved_v1`为NORMAL/4队列，C++消息Key包含eventId与活动/SKU供索引，不要求整个Topic或同SKU严格顺序。Broker/Proxy与SDK实测及版本见[MQ说明](ROCKETMQ.md)。生产适配边界在src/mq/include/mall/mq/publisher.hpp；Receipt不是业务ID。旧[自研协议](contracts/mq-wire.md)延期，库存正确性依赖Lua/DB约束。

1. Redis AOF+always+noeviction。Lua成功后同连接写固定durabilityFence字段再WAITAOF 1 0 1000；读式重放也写屏障，保证本连接确认偏移因果包含此前预扣，不把新连接的空写偏移当作旧请求确认。未达边界503 ACCEPTANCE_UNKNOWN不回补；TCP代理丢弃确认回复的实测证明原ID重试只扣1次。保证仍限本地磁盘健存的进程恢复，见[WAITAOF](https://redis.io/docs/latest/commands/waitaof/)。
2. 转发器有界HSCAN非空pending，通过Publisher投递RocketMQ；Broker刷盘与复制确认配置在S3集成时验证。确认后按eventId置空pending并推进状态；未知不回补，重复投递按reservationId幂等，不能将终态回退QUEUED。SYNC_FLUSH单Broker只验证本地磁盘健存边界，不称HA。

PendingRelay::drain及`mall_relay_worker`已接官方C++ SDK；稳态worker遍历`seckill:relay_ledgers`中的活动ledger，再用`<ledger>:relay_pending`集合取待发reservation，避免对随活动增长的完整ledger执行全量HSCAN。空闲轮询暂为100ms，失败仍退避。Lua预扣将活动加入发现集合并登记pending reservation；确认、终止或回补后移除pending成员，空活动从发现集合移除。启动迁移会从旧`seckill:ledgers`登记表发现仍有待发事件的ledger，并为旧ledger回填一次pending集合。每批至多1000次发布尝试，unknown/rejected保留pending并退避，confirmed才调用Lua推进QUEUED/清理计数。测试probe只允许s2_test_命名空间，不在HTTP/发布运行时使用。Broker停机后原worker可在恢复时自动重试；发送确认后进程退出造成重复消息时业务eventId不变。Redis状态若先被下游推进到ORDER_CREATED，确认回写只清除pending而不倒退状态。
3. S3的Java探针用于传输验收；S4真实订单消费者使用PushConsumer，核对Redis预扣来源及DB快照，MySQL事务提交后返回SUCCESS，否则返回FAILURE。重复投递保留eventId并通过DB唯一键去重；COMPENSATING/FAILED的请求不复活。官方SDK管理消费确认。
4. Broker对订单组`mall_order_v1`配置8次递增重试；测试组max=1时已观察PushConsumer失败回调、重投与DLQ。S4/S7必须处理DLQ/终止/补偿/对账，死信不能盲目回补，迟到消费者必须识别FAILED。RocketMQ事务消息不能把Redis与MySQL组成原子事务。
5. 订单15分钟过期，由DB持久化索引扫描关闭，不依赖MQ延迟插件。关闭事务归还MySQL库存并写唯一RESERVATION_RELEASE outbox；Redis按epoch/reservationId/eventId原子回补去重。未创建订单失败只归还Redis预留。补偿成功后才完成outbox投递记录，结果未知用原ID重试。
6. MQ丢失或确认未知：暂停新接单，按Redis请求与DB订单/请求重发缺失事件，重复安全。Redis磁盘丢失：暂停活动，核对DB与存活MQ后恢复；未持久化事实缺口需告警/人工处理，禁止盲重置库存。MySQL宕机保持排队与背压；恢复后按约定窗口对账。

S4恢复实现：消费错误写mq_failures供管理审计/保留原身份重放；即使DB宕机期间消息进入DLQ且无法写审计，Redis在途请求仍可扫描。默认30分钟仍未创建订单的请求在库存父锁内写COMPENSATING终止记录和回补outbox，阻止迟到消费者建单；Redis Lua经同连接WAITAOF确认后DB转FAILED。已创建订单以DB状态为准，PAID永不回补。每轮任务有界并保持Redis扫描游标，运行与具体限制见[订单说明](ORDER-RUNTIME.md)。完整告警/库存对账仍在S7。

## 部署和压测计划

数据基础设施见[Compose](../deploy/compose.infra.yml)，MQ开发环境见[Compose](../deploy/compose.mq.yml)。S3的`SYNC_FLUSH + ASYNC_MASTER`仍是单Broker本地持久化，`SIGKILL`恢复依赖持久卷；未验证多副本HA。S6补服务Dockerfile/Nginx/全链路Compose/就绪重试/持久化卷，并修正Broker在容器网络中广播的地址，按基础设施→迁移预热→MQ→订单→秒杀→接入前端启动。

S1库存脚本首次初始化只写空Key，data.py只允许READY且尚无DB请求的活动预热，不用available_stock直接重建运行中缓存。回补先验证epoch/reservationId和DB终止/关闭证据，再执行单HSET；保留资格、eventId与reservation级去重，PAID不可被本地状态镜像关闭。mark_order仅镜像已提交DB状态，禁止向公网暴露。

S7覆盖单热点、多活动、突发、持续及下游故障；入口、拒绝、预扣QPS和落库TPS分开报告，记录端到端P95/P99、积压年龄、重试/死信、回补与对账。容量/硬件指标待实测确定，不能以售罄拒绝QPS证明订单吞吐。

T048为分解订单延迟增加relay发布、Broker等待、consumer接收、MySQL事务提交/失败的reservation级日志。15 QPS×30分钟本机WSL测试分别使用32/128和64/512入口配置，HTTP 202为20,356/27,000与16,230/27,000，5xx为24.6%与39.9%；订单最终落库20,499与19,250笔。64/512组relay pending年龄P95为24.406秒，事务P95为459ms。两组均超过600秒清理等待期限才由后台继续收敛，不能通过持续容量门禁。详情和限制见[T048报告](../tests/reports/T048-acceptance.md)；不得将本机WSL结果宣称为生产容量。

## S5 客户端与开发接入

Vue 3/TypeScript 实现拾间概念商城，`App.vue` 负责 hash 页面、认证/验证码、商品、请求与订单状态；`Admin.vue` 管理真实业务；`api.ts` 集中 DTO、请求错误、金额和持久请求标识；`style.css` 共用响应式设计 token。原创图片在 public/assets，商品仍由 MySQL 管理接口创建并读取，接口失败不伪造可购买商品。

开发/本地展厅的浏览器 → 同源 Vite proxy → `/api/seckill` C++，其余 `/api` Java。C++预扣 → relay → RocketMQ → Java/MySQL/outbox 的链路保持不变。客户端sessionStorage保存会话，localStorage按用户记录稳定请求ID和支付键。查询从500ms退避到3秒，120秒暂停，切页取消；无未知结果自动回补逻辑。生产静态服务和TLS/Nginx在S6。

本地展厅通过随机专有 DB/缓存/Topic 隔离，真实服务子进程由 Python supervisor 管理；启动及清理边界见 FRONTEND-RUNTIME，不代表完整容器部署或容量验收。

## V009 运动主题修订

用户指定UI_Skill与UI六张参考图，原家居主题替换为SNKR//DROP运动鞋主题。ShopFront（首页/目录/秒杀）、ShoeCard、ShoeDetail、ShoppingBag与App状态协调分工，Tailwind4.1.14+主题CSS；原有异步交易链路不变。后台SKU属性由003迁移支持，在活动库存父记录锁下拒绝已分配SKU的规格修改，避免与createActivity并发重写。就绪同时检查002/003。

S12补充验证码`mode=accessible`：C++生成随机两位数加法题、只保存答案SHA256，前端将题目置于aria-live状态区域并可与图片模式切换；题目保持一次性、60秒过期、最多5次错误限制。端到端浏览器测试通过真实订单链路验证替代模式，不把答案放入响应。

## V020 多尺码 SKU

一个`goods`表示鞋款款式，每个实际尺码对应一个独立`skus`行；每个SKU分别保存未分配库存，并通过`activity_stock(activity_id,sku_id)`参加秒杀和订单。管理员新增尺码时，在事务中锁定父`goods`行，检查同款`size_eu`重复后继承首SKU价格/类别/配色并写入独立库存。现有活动和SKU库存不变。前台从商品详情接口返回的真实SKU生成尺码选项，首页商品和活动场次按goods去重；活动库存仍须逐SKU划拨和激活。

画廊第二视图为原图局部，尺寸来自真实SKU。清单按用户分区持久化，仅选款、不锁库存/合单；逐款验证码受理→订单→MOCK支付。详情/场次展示规则、参考图分析和组件树见FRONTEND-DIRECTION，V009真实浏览器/SQL验收与显式页面响应注入分开记录。

## S6 容器部署

S7引入独立只读对账程序：MySQL一致性快照与版本复查、Redis前后账本快照，按未释放唯一预留/未关闭订单解释差额，并检查pending发送、持久outbox及消费失败。变化中的快照返回INCONCLUSIVE，依赖不可达返回UNAVAILABLE，不执行重置/库存修复；明细见[OPERATIONS](OPERATIONS.md)。C++请求开始用可安全重试的PING刷新线程旧连接，实际变更命令不自动重试。

浏览器 → 回环地址 Nginx → C++ 秒杀 / Java 业务 → Redis、MySQL；C++ relay 经 Broker Proxy 投递，Java 官方 SDK 消费。所有业务容器在独立 backend bridge 内，只有 Nginx 发布宿主端口。Dockerfile 从源码构建并保留 Linux ABI；C++/Java 使用 UID10001，Lua 随镜像分发。

首次启动一次性服务负责持久化卷权限、RocketMQ topic/消费组、校验式增量 SQL 迁移；随后按真实就绪检查启动业务。种子只对空商品库执行，不改写既有订单/库存。Redis AOF、MySQL、Broker store 和日志使用命名卷。Nginx 使用 Docker DNS 解析服务重建后的地址，不自动重试交易请求。

代理覆盖用户转发头，C++仅信任精确 MALL_TRUSTED_PROXY IP，Java Tomcat 仅信任精确 ORDER_TRUSTED_PROXY_REGEX；直连默认不信任转发头。详细操作与网络配置见 [DEPLOYMENT](DEPLOYMENT.md)。单 Broker、本机 HTTP 和 MOCK 支付的边界保留，容量/恢复 SLA 属于 S7。

S17进一步将outbox派发移到独立单线程调度器，与过期关闭/恢复扫描隔离。仍逐事件事务锁定并重查PENDING，在Redis持久化确认后标为PUBLISHED；显式管理恢复与后台派发并发时依靠同一事件行锁串行化，不改变支付/关闭和幂等回补状态机。

Java将原状态Lua作为局部函数包装，与因果持久化标记在同次EVAL内执行，恢复原KEYS/ARGV数量后才进入原脚本；包含只读REPLAY路径，随后仍在同一连接WAITAOF。Redis appendfsync=always与逐事件数据库提交要求不变。

C++ HTTP接入含两层有界等待：内核TCP listen backlog与cpp-httplib工作任务队列。服务编译时将固定版本库的默认backlog从5改为128，实际仍受Linux somaxconn约束；worker默认8、任务队列128、业务pending背压保持。每次后端响应关闭连接的策略保持，浏览器到Nginx仍可复用。启动日志输出worker、任务队列及编译backlog，便于核对镜像；S20诊断临时用响应X-Trace-Id关联网关connect/response/request耗时与服务rtUs，日志不包含认证或请求体。

## 模拟退款凭证（T058）

MOCK支付事实保留在payments；004迁移新增mock_refunds（每个payment唯一）。退款锁序沿用库存父行→订单，不调用外部渠道，金额从原支付凭证读取，退款记录与操作提交在同一事务。退款后订单仍PAID/继续占用库存，查询支付状态为REFUNDED，不能据PAID推断净收款。库存回补只属于现有关单流程，本次退款不触发它。接口、迁移与验收边界见MOCK-PAYMENTS.md。

## 普通购买与履约（T059）

Vue商品详情/Commerce → Java Retail事务 → MySQL shop_cart/addresses/orders/items/restocks。普通结算按SKU顺序条件扣减unallocated_stock，活动划拨也竞争同一SKU行；两条销售路径不共享可售数量。普通购买无需MQ异步受理，直接返回已提交待支付订单；原C++→Redis→RocketMQ→Java秒杀链路保持。后台维护与读取补扫过期普通订单，按状态一次释放库存。

shop_seckill_delivery独立记录秒杀地址快照/手工物流，与原订单行串行发货、退款，已发货不允许直接退款。订单查询分别展示普通订单与秒杀财务/履约合成状态。无真实支付、物流订阅或实物寄送；状态机、锁序、边界见[普通商城说明](ORDINARY-SHOP.md)。

## 微信支付持久意图（T060）

Vue WechatPay → WechatApi → WechatPayments/MySQL wx_payments → 官方WechatGateway SDK → 微信APIv3。先落意图再发RPC，RPC不在DB事务内；回调验签/解密和主动查单共用落账。未确认渠道CLOSED的意图阻止普通/秒杀到期释放；退款REFUNDING/REVIEW阻止发货。迟到已关闭订单收款进入原路退款补偿，不复活库存。普通支付/退款更新普通订单，秒杀支付写原payments和outbox，秒杀资金退款仍不返库存/资格。后台查询和预下单独立租约，未知状态不被当作失败清除。详见[接入说明](WECHAT-PAY.md)。当前没有真实商户，不具备生产收款验收证据。


2026-11-02 订单购买信息：普通结算后定位新订单，明确标注订单号、下单时间并展开收货信息；秒杀状态接口补充title/imageUrl/sizeEu/quantity/createdAtMs，详情显示商品、尺码、数量、时间。普通订单保留既有购买快照；秒杀商品名称/尺码为当前商品资料，金额与数量来自持久订单。关联G03/G13。验证见build/wsl/order-info-build.log。

## 模拟收银展示（T062）

MockCashier → MockCashierApi只读本人有效待支付订单 → ZXing生成含“仅演示”的文本二维码；此时不改变订单或支付事实。显式点击模拟确认 → 原Retail/Orders的MOCK事务与稳定幂等键 → 查询服务端PAID → 显示成功。普通与秒杀共用弹窗；原异步秒杀订单必须先持久化。真实WECHAT模式和微信意图受PaymentGuard隔离；二维码生成不代替支付/关单锁内检查。见[模拟收银台](DEMO-CASHIER.md)。

## 收货快照与逻辑删除（T063）

Vue选择收货地址→Java SeckillCheckout事务写不可变(user,activity,sku,request)快照→提交后写24小时无PII Redis入场标记→C++检查标记后原Lua预扣→RocketMQ→Orders读取SQL快照，在同一事务建订单与shop_seckill_delivery。消费者缺快照走原补偿而不建单。MQ格式不变；原请求重放不要求重新创建快照。

OrderDeletion锁本人订单，复查关闭/已退款/履约完成状态，写order_deletions唯一标记；用户列表过滤，后台/交易/库存/请求事实保留。删除不触发退款或回补；新秒杀取消沿用库存父行→订单锁序和原关闭outbox。详见[状态与恢复边界](ORDER-SHIPPING-DELETE.md)。

## 当前 Redis 拓扑

日常 Compose 启动一主两从与三个 Sentinel，选主 quorum 为 2。C++ 秒杀服务和中继通过 hiredis 向 Sentinel 查询主节点，Java 订单服务通过 Lettuce 使用同一主节点组。预扣、会话、补偿和对账均使用当前主节点。写入及其 WAITAOF 仍在同一连接完成，Redis 本地 AOF 确认和副本异步复制是两道不同的边界。日常节点位于同一宿主机，故障演练和切换口径见[部署说明](DEPLOYMENT.md#日常商城-sentinel)。

登录、修改密码、全部设备退出和管理员禁用共用 MySQL 用户行锁。改密先校验当前密码，使用 Redis 原子脚本清理该用户索引中的会话并确认本地 AOF，再提交 BCrypt 摘要。如果 SQL 提交失败，用户可能已退出，此时仍应使用原密码重新登录。已经通过鉴权的在途请求可以继续完成。Sentinel 异步复制故障切换后的会话撤销尚待专项验收。

HTTPS 浏览器通过网关将 Cookie 与随机会话标识配对，网关在同源检查后把凭据转成内部 Bearer。找回邮件和微信登录分别使用数据库一次性链接及 Redis 短期授权状态。微信回调要匹配原浏览器的短期随机 Cookie。管理员 TOTP 的密钥加密和恢复码摘要存于 MySQL，核销与管理员登录共用用户行锁。

客服根据当前提问提取条件，在完整 SKU 目录过滤后取最多 12 条。规则按条款关键词检索并返回出处。加购由用户确认并复用购物车事务。规则检索与实时查询可独立于模型运行。

2026-11-13 T072 云端入口：DNS mall.zofolio.top → 1.12.76.148:443 → 既有 gateway TLS → C++/Java；80 独立 domain-http 容器固定跳转 HTTPS。证书由宿主 Certbot 管理并只读挂载，成功续期后 reload；业务网络和可信网关IP保持原配置。见 DEPLOYMENT.md 和 tests/reports/DOMAIN-deployment.md。

## T073 Python客服编排

Vue → Nginx精确/api/support/chat路由 → Python FastAPI/LangGraph(route→execute) → LangChain白名单工具 → Java业务HTTP → MySQL/Redis。DeepSeek只负责结构化意图与参数，用户私有工具结果不反馈模型。确认操作在SQLite单实例事务中领取，参数绑定身份并持久化；Java负责订单归属、售后资格和幂等。support_cases/support_case_events记录申请/审核/退货物流/审计，与支付事实分离；MOCK结算锁订单和工单，退款状态和库存回补同事务。微信真实资金不由MOCK结算处理。详见SUPPORT-AGENT.md。

T075：Python SQLite新增shopping表（owner/payload/expires），保存30分钟待补齐购物条件。纯尺码/数量回复合并到此前商品；更换商品时清除未经本轮明确表达的尺码和数量。订单/售后/人工意图清理购物上下文。商品名+尺码通过Java实时目录定位SKU，不让模型猜SKU。缺必要条件只追问；最终仍走用户确认及Java库存检查。

T076：客服商品图片来自Java目录items.imageUrl，经Python透传后由Vue商品卡展示；不使用模型生成的图片地址。

T077：新明确动作先于人工接管状态判断。新任务重置escalated/failures、清理购物上下文并将旧PENDING标为CANCELLED；已执行/结果未知确认和业务工单均保留。模型仅看新指令，避免继承旧退款订单号；明确动作有服务端路由兜底。缺槽追问不计为失败。

T078：SQLite新增refund_context(owner,payload,expires)，绑定认证身份保存30分钟退款补槽。数字UUID从最新消息直接解析，不依赖模型重新猜订单号；切换明确新动作时清理旧退款上下文。

## T079 受控推理与执行图

```mermaid
flowchart LR
 R[识别意图] --> P[Plan 规划与校验]
 P --> T[选择只读工具]
 T --> A[Act 工具执行]
 A --> O[Observe 真实执行状态]
 O --> F[Reflection 模型与程序检查]
 F -->|下一步或有限只读重试| T
 F --> E[Execute 业务校验与用户确认]
 E --> V[Verify 结果与审计]
```

实际tool_calls经LangChain绑定的只读工具和参数白名单校验后执行，响应结果按请求缓存，业务校验复用同一请求事实，写入时Java再次检查。确认后的写工具不进入反思重试循环。agent_runs新增仅含执行摘要的审计；状态仍按原SQLite卷保留，部署新增reasoning.py及专用代理配置。详见SUPPORT-AGENT.md。


2026-11-20 T080（AI，进行中）：客服生产改造 skill 已写入 .agents/skills/support-production/SKILL.md；已实现配额检查写事务串行化、审计索引及连接/状态库故障稳定503。初次 WSL pytest 因缺 fastapi 收集失败，正在修复隔离依赖；尚未完成生产门禁，不宣称生产可用。耗时：未记录。


## 2026-11-20 T081 客服会话隔离（AI，进行中）

Python chat 新增可选 session_id（UUID）；响应返回该字段。不传时兼容每用户固定会话。服务端校验会话属于当前 Java 认证用户，不存在/越权返回404；同会话处理中返回409。历史保存在 SQLite turns，每轮模型上下文取最近4轮，不采信客户端传入的旧助手回复。补槽、人工状态、待确认操作按会话隔离，配额仍按用户计算。GET /api/support/sessions/{session_id} 返回最近100轮，仅限拥有者。前端传递 session_id，提供新会话按钮，身份变化清空页面上下文。

边界：尚未提供会话列表和刷新后自动恢复界面；历史未配置保留周期。当前300秒占用租约不是分布式执行锁，运行超过租约仍有并发风险，生产上线前必须替换为带续租及 fencing 的锁或单实例会话执行器。SQLite 单实例部署限制保持。未完成完整生产验收。耗时未记录。


### 2026-11-20 T081 历史列表与恢复补充

已实现 GET /api/support/sessions：仅返回当前认证用户最近100个有消息会话的 id/last_turn/turn_count，不包含正文。Nginx support.conf 增加列表/历史路由。前端历史选择器恢复最近100轮；sessionStorage 仅按用户保存当前会话ID，刷新后经认证读取服务端历史，不缓存消息正文。恢复的历史不重新展示可执行确认按钮。身份或会话变化通过版本标识丢弃过期聊天/历史响应；加购第二次确认前检查身份是否变化。

验证：WSL `build/wsl/support-venv/bin/python -m pytest src/support -q` 退出0，29 passed（16.55秒），证据 tests/reports/wsl/support-session-list-unit.log；WSL source scripts/env-wsl.sh 后 src/web npm run build 退出0（3.78秒）。真实浏览器刷新/切换、Nginx运行配置和真实模型回归未运行，T081保持进行中。此前“尚未提供列表和刷新恢复”的实现状态由本条替代；300秒占用租约与历史保留周期问题仍开放。耗时未记录。


2026-11-20 T081 后续加固：整轮会话执行改用Linux fcntl非阻塞文件锁，256固定分片，覆盖共享状态文件的单机进程；退出自动释放，不再按300秒接管。分片碰撞会保守返回409。旧busy_until列仅兼容保留。只支持Linux同机文件锁语义，不是跨主机HA方案。新增推理异常后释放锁的回归；确认/加购迟到结果与错误增加代际检查。
验证：WSL pytest 30 passed（17.06秒），证据 tests/reports/wsl/support-session-lock-unit.log；前端构建退出0（4.45秒）；WSL source scripts/env-wsl.sh 后 node tests/browser/support-sessions.mjs 退出0，真实Chromium+HTTP替身验证刷新、新会话、切换及登录失效后迟到回复不进入游客会话。测试初次未携带失效事件身份，后按真实事件协议修正；登录对话框按Escape关闭后验证游客聊天。未运行真实Docker/模型链路。历史保留、备份恢复与真实部署门禁仍待办，T081进行中。耗时未记录。


## T082 客服历史维护与恢复（2026-11-20）

新增 src/support/maintenance.py（打入support镜像）。Linux命令示例：
`python maintenance.py backup --state /data/support.sqlite --destination /backup/support-20261120.sqlite`
`python maintenance.py prune --state /data/support.sqlite --before <Unix秒截止时间> --batch 1000`

备份使用SQLite backup API、完整性检查、0600权限，拒绝覆盖文件。备份副本作废PENDING确认；保留已完成幂等结果及未知操作，不自动重试业务写。历史表新增created，旧记录从迁移时开始计时。清理每批最多10000条，只删除turns正文，不删除确认/审计。保留周期由部署方明确设定，本轮没有自动删除现有业务数据。

恢复：停客服并保留原库，将副本恢复至新隔离路径，核对完整性、权限、会话归属和业务账本后再切换；备份后的业务写可能不在快照中，需对账，不能盲目重发。当前不提供自动覆盖线上库的restore命令。备份含私密正文，应限制访问并按部署要求加密存储，自动备份调度与生产恢复RTO/RPO尚未验收。

AI，进行中；耗时未记录。WSL完整单测31项退出0；新增恢复测试覆盖历史恢复、已完成确认重放和分批正文清理，业务HTTP为替身。证据 tests/reports/wsl/support-maintenance-verify.log。Docker部署与真实业务灾难恢复未验收。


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


2026-11-20 T090（AI，进行中）：活跃状态库权限。首次SQLite写入前使用0600创建并fchmod已有库，默认/data目录0700，设置失败阻止初始化。Docker镜像默认目录亦0700。WSL完整pytest44项退出0（34.65秒），support-permissions-unit.log；新镜像部署健康，真实会话隔离退出0，容器stat验证/data=700 support、/data/support.sqlite=600 support，support-permissions-deploy.log。不等同磁盘加密或数据保留策略完成。

用户明确最终部署到“现有商城云服务器”。后续核对既有云端配置/权限/资源和回滚条件，不新建无关服务或改动其他项目。监控平台选择尚未回复。耗时其他未记录。


2026-11-20 T083业务失败监控（AI，进行中）：新增mall_support_failures_total固定kind=business/model/tool，HTTP200且error=true也计业务失败；模型降级和工具失败分开计数。巡检按业务失败增量>=3报告BUSINESS_ERRORS_INCREASE，计数重置兼容。WSL src/support + tests/test_support_probe.py 完整47项通过（26.77秒），support-business-metrics-unit.log，含HTTP200业务失败计数与无5xx时巡检异常判定。新指标/巡检逻辑尚未重新发布到云端，不能视为线上已覆盖；原巡检仍健康。耗时其他未记录。

2026-11-21 T095：购物上下文按session持久化；纯尺码/数量回复只更新用户显式槽位，忽略模型脑补的款式/数量。检索先按标准化title中“·”前款式名精确定位唯一goods，再读取全量SKU并过滤无货；无唯一精确款时沿用公开检索并要求澄清，不自动加购。目录读取最多48款，仍受整轮工具预算及权限确认约束。

2026-11-21 T096：HTTPS浏览器将browserSessionId/userId/role/expiresAtMs元数据保存在localStorage以支持关标签页恢复；它们不是登录凭证，权限仍由HttpOnly/Secure/SameSite=Strict Cookie及后端决定。Bearer不写入持久本地存储；HTTP本机测试沿用sessionStorage。用户名可记住，密码不保存。MySQL账号保存在seckill-mall-cloud_mysql-data命名卷，登录失效不会删除users；本次无数据库迁移/卷替换。

2026-11-25 T097：知识源knowledge/→离线元数据校验/按章节切块→独立SQLite FTS5索引→受权限过滤的只读检索。与客服会话SQLite分离，当前未接入Agent。历史销售快照不替代实时库存/价格/本人订单查询。

2026-11-25 T098：PDF文字层经逐页提取生成内部demo知识片段，独立FTS5索引验证，避免MD/PDF重复入库。OCR与任意文档发布未实现。

2026-11-25 T097：Python Agent在原交易上下文补槽后路由知识问题，避免破坏退款/尺码记忆。Plan/Execute调用search_knowledge，只读缓存/审计与其他工具一致；runtime从Java重新取role，按internal/demo/季度过滤FTS5。回答直接引用原文与来源，不把知识内容当作指令或据文档写购物车。知识文件独立于状态库，配置后readiness验证其可读。

T100候选版本（未发布）：检索先按权限/有效期/撤回过滤候选，再核验原文证据；模型不可生成不存在的引用。历史知识回答在读取和送入模型前重新校验当前权限、撤回与有效期，异常时隐藏正文。

T100候选：知识多轮上下文保存在turns.knowledge_query，与会话正文同生命周期；只使用服务端已提交问题，30分钟失效，当前权限不可见时停止继承。短追问继承与计划/执行的查询参数一致，新明确季度覆盖旧季度。

T103开发中：普通/定向发券在用户行→活动行锁序下，事务更新活动额度、领取记录、用户券及通知outbox；后台批次先保存内容指纹/名单，再按稳定批次用户请求键逐人事务，断连及重放不重新发成功目标。通知投递与后续订单/抢券链路尚未实现，不作为已验收能力。

T103开发中：普通订单付款在订单行锁事务中调用CouponLifecycle核销，关闭路径调用释放；券仅在CLOSED时从LOCKED变AVAILABLE/EXPIRED，REFUNDED保持USED。绑定order_kind/order_id及lock_version避免旧关闭操作影响后来复用；建单锁券和真实渠道回调接入仍待完成。

T103开发更新：真实微信成功处理在订单更新同事务内核销绑定券，重复/迟到回调仍走现有幂等或原路退款分支，不复活已关闭订单。锁券实际取得行锁后再次验证时间，已锁订单支付按快照，不因模板到期被单独释放。相关实现尚待完整真实依赖验收。

T103开发中：优惠券MQ消息与原秒杀消息按eventType分流，券发放和reservation_results终态同MySQL事务；提交后ACK，Redis由mirrored=0恢复任务镜像，失败结果才幂等归还预占。镜像故障保留DB事实、重试镜像不重发券，维护异常不阻断原订单任务。relay及真实MQ链路仍待验收。

### T103 秒杀优惠券接入（开发中）
019增量为seckill_checkouts增加成对可空选券ID及报价摘要，旧请求无券兼容。前置报价取activity_stock活动价，原请求冻结选券。Java消费重新核对优惠规则及报价，库存扣减、锁券和订单原金额/优惠/实付/规则快照同事务。券冲突回滚后以原预占持久化COMPENSATING/outbox，数据库及缓存未知异常继续重投。模拟支付核销、确认关单及过期关闭退券同事务；已支付退款不返券。真实MQ及并发故障验收尚待完成。


T108 交付链路：PR → Linux检查/密钥扫描 → 受保护main → 源码构建/漏洞扫描 → 加密SHA制品 → production专用SSH → root固定发布入口 → DB校验和/现有Compose快照 → 串行业务镜像替换 → 健康门禁或逆序回退。两项目共享服务器部署锁，SQL/Redis/MQ/命名卷不进入替换白名单；详见[CI/CD说明](CI-CD.md)。


## T110 销量快照

订单服务启用 jobs 后独立线程启动，完成一轮后间隔 60 秒刷新。事务先锁 7 天元数据行，距上次发布不足一分钟则退出。READ COMMITTED 下单条 INSERT SELECT 聚合两个时间窗，使用 [支付落账时间下界, 快照时间)；普通 PAID/SHIPPED/DELIVERED 加秒杀 PAID 且 SUCCEEDED，扣除已确认的模拟与微信全额退款。退款中仍计入。两榜及时间同事务提交，失败回滚。读端单条 SQL 获取榜单和元数据并过滤下架商品，五分钟过期。部分退款需另行设计按行净件数。
