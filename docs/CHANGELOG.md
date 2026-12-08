# 变更日志

采用语义化版本与日期；本项目尚未发布运行版本。

## 未发布

- 2026-12-04 本地尺码同步（G01/G03，AI，完成）：恢复原本机Redis/Sentinel及网关容器后，在WSL通过管理员API补齐云端独有的55个尺码SKU。原17个启用SKU的记录与库存对照一致，新增SKU各1件未分配演示库存；两端16款、72个启用SKU的逐款尺码集合一致，本机四款公开详情接口复核通过。证据build/private/catalog-local-sizes-result.json。耗时未记录。

- 2026-12-04 商品目录同步（G01/G03，AI，完成）：按用户导出的CSV补齐云端12款、12个SKU，经管理员API执行。每个新演示SKU独立初始库存1，Alphafly 4沿用来源空尺码；同步前核验12张云端WebP并生成私有MySQL备份，核验gzip和SHA256。同步后目录共16款、72个SKU，原60个SKU及关联目录字段对照一致，公共目录包含所有新增款。映射及结果见build/private/catalog-cloud-result.json。耗时未记录。

- 2026-12-04 T103云端部署：迁移015–019与匹配order/seckill/relay已发布，数据库备份和旧镜像回退配置保留，未重建MySQL/Redis/support。真实网关公开领券幂等、FLASH经MQ到账、钱包一致、普通结算抵扣100分、重复MOCK支付及退款不返券通过；云端11项SQL对账违规0，mall TLS健康、study200。证据tests/reports/COUPONS-cloud-backend-release.json、COUPONS-cloud-http.json、COUPONS-cloud-audit.json。生产容量、故障恢复、真实支付与完整回退演练仍未完成，T103继续进行中。耗时未记录。

- 2026-12-03 T103优惠券交互修复：查询只使用已存原requestId，不再为纯查询创建新ID；CLAIM_NOT_FOUND显示中文原因与原请求重试指引，不删除未知请求；卡片显示查询中/结果，到账提供钱包链接并隐藏重试按钮。顶部工具栏和主导航新增领券中心入口，移动操作区换行。WSL类型检查/Vite构建、coupons-ui浏览器回归通过并检查390px截图。Docker原始构建遇镜像源403，改用原本机Nginx镜像加WSL构建静态资源生成镜像，仅重建本机gateway，保留before-coupon-feedback-20261203回退标签；云端未改。证据coupons-feedback-build.log、coupons-feedback-browser.log、coupons-feedback-local-image.log及coupons-ui/result.json。截图中已有原请求的CLAIM_NOT_FOUND可能表示此前未提交成功，不能据页面断言后端丢券。耗时未记录。

- 2026-12-03 T103管理员登录排查完成：部署文档已有本机当前演示凭据，环境变量仅首次bootstrap不覆盖已改密码。真实登录ADMIN、管理员券列表200、注销200；未重置账户。HTTP秒杀用券脚本增加进程环境覆盖后，真实C++→RocketMQ→Java建单通过，优惠100分、实付99800分，重复MOCK支付及钱包USED通过。证据tests/reports/wsl/coupons-seckill-http.json。仍未覆盖券失败全链路、容量故障、真实资金和完整回退。耗时未记录。

- 2026-12-03 T103秒杀HTTP用券阶段进行中：新增scripts/test-coupon-seckill-http.py，覆盖真实验证码/凭证、选券前置、C++抢购、异步订单查询、冻结实付、MOCK支付重放及USED校验。WSL实际运行在管理员登录处401；本地env及运行订单容器配置均未能认证，未重置账号、未绕过鉴权，也未执行模板创建或抢购。报告tests/reports/wsl/coupons-seckill-http.json为失败；不能称全链路通过。需提供有效管理员配置后继续。耗时未记录。

- 2026-12-03 T103并发事务子阶段完成：真实隔离MySQL/Redis的24轮MOCK支付/取消同时竞争通过，支付胜10轮、关闭胜14轮；每轮校验订单/券/库存一致、胜方重放事件总数不增加、退款后库存恢复。WSL Maven test-compile及真实checkout探针退出0。证据tests/reports/wsl/coupons-checkout-probe.json的paymentCloseRace与coupons-payment-race.log。仅Servlet控制器与MOCK事务，不包含真实微信关单竞争、HTTP/MQ容量或完整生产验收；T103继续进行中。耗时未记录。

- 2026-12-03 T103生产验收复核：本机业务库11项SQL只读对账、活动3的8条逐预占跨存储核对、项目WSL虚拟环境真实客服网关/历史复测均通过。完整生产门禁未通过，任务仍进行中；报告tests/reports/COUPONS-production-acceptance.md列明命令、依赖失败重试与剩余要求。耗时未记录。

- 2026-12-03 T103：核实隔离RDB恢复报告passed=true，加载47个DB0键、源哈希不变、无网络且未改业务实例；仅证明快照可加载，不代表完整Sentinel恢复或业务回滚。补充mall-coupons/references/completion.md收尾执行顺序。证据：tests/reports/wsl/coupons-redis-backup-restore.json。业务节点更新、冷启动、整链路容量与故障验收仍待完成；耗时未记录。

- 2026-12-03 T107：本机 support 升级到当前源码（知识库 + 券工具）。容器补齐 `knowledge_runtime.py`/`knowledge_lifecycle.py`/`start_support.py`，客服工具 7→10（新增 `search_knowledge`、`query_coupons`、`query_coupon_eligibility`）；复用既有知识发布包，未重跑评测（索引/引擎/校验器/生命周期哈希与评测清单一致）。基础镜像钉为 `python:3.12.12-slim-bookworm`。验证：网关真实问答带引用、券问题走真实工具、无依据安全拒答、Chromium 4/4、商城 6/6，`support-data` 卷对话 18 轮历史保留。见[报告](../tests/reports/T107-support-upgrade.md)。

- 2026-12-03 T106：抢券链路在本机栈可用并完成演示发券。重建 C++ 镜像（含 `/api/seckill/coupons/claim|result`）；`renew-demo.py` 改为对任意在售商品续开七天场次（原固定标题列表对当前目录不生效），续开 16 场；新增 `scripts/seed-coupons-demo.py` 建立 3 模板/2 公开领取/1 限时抢券/1 定向活动并向 40 个启用账号定向发券；工具镜像纳入发券种子与券对账脚本，跨存储对账支持覆盖容器名；新增 `tests/browser/coupons-flow.mjs`。验证：真实 Redis 40 并发抢 5 张无超发、抢券约 2 秒到账、结算用券与支付核销、SQL 与跨存储对账通过、浏览器旅程 8/8。见[报告](../tests/reports/T106-coupons-demo.md)。

- 2026-12-02 T105：修复本机商城“加购/结算返回DEPENDENCY_UNAVAILABLE、重新查询无效”。根因为本机栈数据库只到010迁移而代码依赖011–019；已补齐迁移，并让`Errors`按错误性质决定可重试性（未知路由404 NOT_FOUND、结构漂移500 SCHEMA_MISMATCH均不可重试），`/health/ready`改为检查全部必需迁移并返回阻塞原因，新增`stack.sh migrate`入口，前端补充对应中文提示，重建并部署当前前端。WSL Java 31/31、前端构建、真实HTTP与Chromium 6/6通过；见[报告](../tests/reports/T105-stack-schema-drift.md)。

- 2026-12-02 T104：恢复本机18080客服商品图片与确认加购。部署当前订单JAR（`mode`可选）和含`product-picture`/`cart_choice`的前端，启用Python support；`mvn -o -B verify` 27/27，接口与真实Edge浏览器商品图/购物车图片通过。仅本机，云端未改；证据见[报告](../tests/reports/SUPPORT-local-cart-image-fix.md)。

- 2026-11-21：购物车/订单按钮、图标与响应式布局优化已上线；修复普通购物车数量更新400；关闭标签页可恢复有效HTTPS会话，登录失效提示原账号登录，既有26账号校验保留。详见T096验收。

- 2026-11-21：修复客服多轮补尺码时丢失已选款式，以及AERO/01/WOMEN前缀混淆；已部署，WSL49项与真实三轮模型验证通过，见T095。

- 2026-11-20：客服服务端历史/session隔离/分页、持久幂等与故障恢复、50在途排队、指标/巡检、30天正文清理与每日私有备份已部署现有云端；55项WSL回归、419次持续真实模型请求及实际浏览器验收通过。企业微信真实送达待配置，详见生产审计报告。

- 2026-11-19：新增客服Plan/Execute、受控ReAct、模型Reflection和真实tool_calls，保留确认、权限及幂等边界；WSL25项及真实DeepSeek协议验证通过。

- 2026-11-19：修复退款已提供订单号后仍重复追问，新增退款槽位记忆及单项追问。

- 2026-11-19：修复人工/退款上下文锁死后续新指令，新增话题切换和旧确认作废保护，WSL17项及真实模型切换验证通过。

- 2026-11-19：客服商品卡和尺码/数量追问回复显示真实目录商品图片。

### 2026-11-19（客服追问与目录扩充）

- 新增尺码/数量追问、认证用户购物上下文和实时SKU解析。
- Nike来源演示目录扩充至33款，新款独立尺码库存，来源及虚拟销售配置说明保留。
- WSL15项测试及真实DeepSeek三轮补槽、确认加购通过。

### 2026-11-19（Python客服与普通售后）

- 新增FastAPI、LangGraph、LangChain和DeepSeek结构化路由、确认操作与真实Java工具。
- 新增普通退款/退货申请、审核、物流、收货、演示退款结算及人工工单，保留身份、幂等和资金边界。
- 新增独立WSL验收入口，详情见SUPPORT-AGENT.md。

### 2026-11-13（云端域名接入）

- 新增域名TLS与HTTP跳转覆盖层，启用正式证书自动续期；WSL公网只读检查通过。详见 tests/reports/DOMAIN-deployment.md。

### 2026-10-19（README图片修复）

- 修复：GitHub商城预览改用图片完整的desktop-home.png；原home-1440.png包含未加载资源的占位，历史截图保留。
- 验证：响应式截图新增资源/解码/绘制等待；WSL桌面/手机延迟懒加载、缺图拒绝及README路径4/4通过，未重跑完整交易验收。

### 2026-10-19（工程文档基线1.19.1，未发布）

- 文档：为132个自有源码、脚本、测试和部署文件补充242处中文职责/接口/关键边界注释，采用Doxygen、Javadoc、JSDoc及脚本块注释格式；Lua明确KEYS/ARGV、单位、前置状态和幂等语义。
- 文档：新增源码阅读指南、标识/状态说明与注释维护约定，连接前端稳定请求身份、C++预扣、RocketMQ、Java事务、outbox及幂等回补。
- 验证：移除本轮注释后与开工工作区快照一致；WSL C++/Java/前端构建、Python AST、Lua词元/语法、Bash语法、21项工具回归及静态链接通过。历史SQL迁移未改；本次不作为S20或生产门禁验收。

### 2026-10-19（项目说明文档更新）

- 更新：`docs/GUIDE.md` 同步 S17–S19 现状——实现过程表新增 S17 容量修复/S18 门禁自动化/S19 混合旅程；4.3 与 10.3 改为 `order-recovery`/`order-outbox` 双调度器描述；6.3/10.1 补充 listen backlog 128 与每响应关闭后端连接；第12章新增 S18/S19/S20 门禁入口；第13章边界改写为"本机专项容量门禁已通过、生产容量未证明"，登记 PERF-002/T053 与 T054 TLS 待办；S20 进行中结论标注"未验收"。
- 仅更新阅读型文档，未改动代码与契约；进度与验收以 PROGRESS 为准。

### 2026-10-17（工程基线1.19.0，未发布）

- 新增：真实混合API/登录/两种验证码/token/抢购/重复支付与自然15分钟关闭的WSL入口、独立门禁及拒绝回归，退出恢复原线程参数。
- 验证：27,000次背景读/30分钟+64条完整旅程；48笔模拟支付、16笔自然15分钟关闭；buy P95 69ms、订单可查P95 318ms；64人突发库存64/32分别64/32订单、后者32次售罄，五场只读对账CLEAN；六项工具测试方法通过，120秒短自检不能替代完整门禁。
- 文档：补充工况计划、ADR-032、项目skill参考与S19验收；API/服务业务代码不变，生产边界保留。

### 2026-10-17（工程基线1.17.0 / 1.18.0，未发布）

- 修复：C++活动元数据改为固定9字段HMGET，避免每次购买读取全部请求历史；后端每连接一次响应，防止Nginx空闲连接占满同步HTTP工作池。
- 优化：新预扣保留同连接WAITAOF确认并省去冗余确认写入；Java原始凭据单次HMGET、outbox事件/请求索引join，保持库存与幂等事务边界。
- 修复：relay成功处理非空批次后立即继续，空轮次和失败才等待；outbox独立于过期关闭/恢复扫描调度，保留逐事件提交、锁内PENDING重查、重试与有界关闭。
- 优化：Java原Lua与因果持久化标记合并到同次EVAL，仍同连接WAITAOF，保持只读重放持久确认和appendfsync=always；新增关闭回放不重复回补回归。
- 新增：S2大账本/空闲连接回归、S4真实旧SKU锁等待下新SKU独立派发回归；修正故障测试对“两轮扫描必达”的不成立假设，改为固定窗口内验证恢复与仅回补一次。
- 新增：WSL持续容量入口、独立证据门禁校验器与拒绝用例；报告包含五分钟窗口、全响应延迟、镜像/源码/资源配置和收尾时间。初始化检查在发送时钟之前完成，避免人工补发突发。V023/V024：27,000/27,000 HTTP202、5xx 0、接口P95 159ms、订单可查P95 1188ms/P99 1322ms；27,000笔持久订单，响应收齐后27.4秒内outbox排空且库存CLEAN；7项WSL工具验证与独立门禁通过，生产边界保留。

### 2026-10-16（项目说明文档）

- 新增：`docs/GUIDE.md` 阅读型说明文档，汇总商城功能、总体架构与端口、S0–S16实现过程、端到端工作流程、页面实现（hash路由/组件/状态/抢购交互）、接口实现（分流/统一约定/C++与Java处理步骤）、防超卖五层防线、消息与状态机、Redis/MySQL数据结构、各模块函数清单、可靠性处理、部署测试入口与当前边界。
- 调整：`docs/README.md` 文档导航加入GUIDE入口。内容为对现有实现与文档的讲解性汇总，不新增或修改API/架构契约。

### 2026-10-15（工程基线1.16.0，未发布）

- 优化：Relay从活动完整Hash扫描改为按活动待发送reservation集合迭代，确认/终止/回补时清理集合，旧账本可启动回填。
- 优化：Relay空闲轮询暂设100ms并保留失败退避；订单消费者只读校验不再锁热点库存行，避免缺失reservation主键的RR间隙锁；最终条件库存扣减仍在事务内串行化。
- 新增：订单路径分段遥测和压测恢复报告器。15 QPS×30分钟32/128与64/512两组均未过容量门禁；HTTP 202分别20,356/27,000、16,230/27,000，5xx分别24.6%、39.9%。64/512组长测后台落库19,250笔，relay pending年龄P95 24.406秒。outbox排空和库存对账最终收敛，但超过600秒脚本等待期限。
- 修复：客户端响应和逐请求耗时在等待异步清理前原子checkpoint；恢复脚本可由数据库和日志重建汇总。逐请求checkpoint不纳入版本库。
- 验证：WSL S2 24/24、S4 23/23、T048阶段分析单测通过；64/512组60秒短测900/900通过，但不代表长稳态容量达标（V022）。
- 后续：T050继续诊断单SKU数据库写锁与消费者/relay排空上限，设计可回滚的库存写入优化；生产容量/SLA/HA仍未确定。

### 2026-10-15（工程基线1.15.0，未发布）

- 新增：管理员可给已上架鞋款创建额外 EU 尺码 SKU；每个 SKU 独立库存，继承款式基准价格、类别与配色，重复尺码被拒绝。
- 调整：详情页从真实 SKU 生成可选尺码；首页按鞋款和活动场次去重；空目录演示种子为男/中性EU39–46半码、女款EU35–42半码各建独立SKU/活动。
- 验证：WSL S4 23/23、S5 Chromium 17/17、S6源码容器10/10；4款鞋建成60个真实尺码SKU/活动，真实订单与库存守恒通过（V020）。

### 2026-10-14（本机管理员登录调整）

- 调整：登录接口可接受1–72字符并按BCrypt核验；注册和首次管理员bootstrap仍要求至少12字符。
- 修复：前端密码框按登录/注册模式切换最短长度，登录不再被注册规则的12位限制拦截。
- 本机配置：现有管理员数据库密码改为`admin`，撤销旧登录会话；`.env.stack`仅保留首次bootstrap使用的随机密码值，不会覆盖已有管理员。
- 限制：`admin`是本机演示弱密码，不得用于公网或生产环境。

### 2026-10-14（工程基线1.14.0，未发布）

- 新增：完整Compose可配置C++秒杀HTTP工作线程数（`MALL_HTTP_WORKERS`），通用默认8；新增自有S7卷保护的WSL六档三轮扫描入口。
- 验证：8/16/24/32/48/64线程共18轮真实HTTP→Redis→RocketMQ→Java→MySQL交易，订单持久化64/64、库存对账CLEAN 18/18，见V019/S14。
- 结论：入口延迟随线程数增加而下降，但订单可查P95未稳定达到暂定3秒；持续15 QPS×30分钟仍未验证，不宣称容量门禁通过。

### 2026-10-14（工程基线1.13.0，未发布）

- 修复：RocketMQ Proxy消息硬停后等待租约到期才重投的问题。`defaultInvisibleTimeMills`从默认60秒降至30秒，PushConsumer活跃处理继续自动续租。
- 验证：WSL默认基线订单恢复74.321秒；新设置三轮真实订单恢复8.539/50.979/52.755秒，均在60秒内且库存只读对账CLEAN，详见V017。
- 边界：仅本机S7单Broker；本次不是生产SLA、HA或长时间处理故障证明。

### 2026-10-14（工程基线1.12.0，未发布）

- 新增：秒杀验证码屏幕阅读器文字题模式，可与图片验证码切换；答案只以摘要保存在Redis并复用一次性/有效期/错误次数限制。
- 验证：WSL真实C++/Redis接口回归24/24、CTest 3/3；完整商城浏览器17/17，文字题经RocketMQ/MySQL落单/关单，库存SQL守恒通过，见V016。
- 诊断：30秒RocketMQ Proxy失联通道清理实验未改善硬杀恢复时间，配置已撤回；默认配置复测约70–76秒，S4-005仍开放，见V015。

### 2026-10-14（工程基线1.11.0，未发布）

- 优化：首页主视觉与在售鞋款图片改用WebP，四张线上资源总量从8,493,658 B降到433,276 B（减少94.9%）；原始PNG及来源说明移至非发布目录，未使用的历史家居图不再进入网站构建产物。
- 新增：固定版本Pillow转换/检查脚本与WSL入口；浏览器验收验证真实图片解码、WebP MIME和单张小于500KB，首页主视觉优先加载，其余图片异步/懒加载。
- 验证：Ubuntu 24.04 / WSL2资源生成及目录预算检查退出0；S5完整真实商城浏览器17/17、前端/Java构建、订单/支付/库存守恒退出0，见V014。
- 限制：WebP采用质量82、保留原始像素尺寸；本地构建/真实浏览器已验，尚无公网CDN/生产带宽数据。

### 2026-10-14（工程基线1.10.0，未发布）

- 新增：公共商品目录服务端搜索、类别/价格筛选、精选/价格排序、分页元信息及前端加载更多；保留旧首页接口边界，并支持分页列表中的商品深链接。
- 修复：查询值中的百分号/UTF-8不再被误当成非法参数名；拒绝编码或非规范参数名的约束仍生效。
- 验证：WSL浏览器17/17；真实S7 API以105款商品验证24/24/24/24/9、筛选排序/非法输入和库存对账；Java与Vue构建通过，见V013。
- 限制：偏移分页在持续增删目录商品时可能移动；商品原图压缩、活动/管理列表扩页留待后续。

### 2026-10-14（工程基线1.9.0，未发布）

- 修复：订单服务关闭时RocketMQ PushConsumer最多等待20秒注销，匹配Compose30秒stop grace；原5秒关闭超时后，重启消费曾等待约74秒。
- 验证：WSL真实RocketMQ/Java/MySQL交易三轮优雅SIGTERM重启均在10.970–14.510秒内查到订单，consumer关闭无超时、库存对账CLEAN；详见V012。
- 限制：`docker stop -t 1`等强制终止不保证快速注销，仍观测到约75秒级恢复；生产HA/SLA未验证。

### 2026-10-14（工程基线1.8.0，未发布）

- 新增：只读Redis/MySQL库存与账本对账、机器可读告警、恢复演练、RocketMQ真实DLQ终止栅栏与受限原消息重放；演示/运维手册。
- 修复：Redis重启后C++线程遗留旧连接时，只对无副作用PING执行单次重连；交易Lua/AOF未知结果不重试。
- 验证：12逻辑CPU/约8GB Docker的WSL短时探索中，976笔真实接受订单全部落库；阶梯/热点/多活动/持续/DB停机、发送背压和Nginx40r/s限流等13场景通过，最终对账CLEAN；S1 28/28+AOF崩溃恢复、S2 HTTP/Redis23/23+CTest3/3回归通过，详见V011。
- 限制：本机共享宿主短基线，订单P95随并发/积压升高；单Broker/Redis/MySQL、MOCK支付；消费者重启约75.945秒。没有生产容量、HA或恢复SLA承诺。完整S7全新卷聚合入口未以退出0验收。

### 2026-10-13（工程基线1.7.0，未发布）

- 新增：C++/官方SDK、Java、Vue/Nginx与迁移工具的源码多阶段构建；完整隔离Compose、命名卷、依赖就绪、topic/消费组与001–003迁移。
- 新增：随机本机密钥、仅空库运动鞋种子、保留卷启动/停止入口、部署说明与公开仓库首页；仅发布回环Nginx端口。
- 修复：可信代理仅精确网关IP、Nginx覆盖转发头/动态Docker DNS/交易不重试/缓存与安全头；旧种子改用SKU列名兼容003，长构建后刷新WSL工作目录。
- 验证：S2接口23项、C++CTest3/3、S1真实存储28项回归通过；完整S6证据见PROGRESS V010。MOCK支付、单Broker、容量与故障SLA边界保持。

### 2026-10-13（工程基线1.6.0，未发布）

- 新增：UI_Skill/六图参考驱动的SNKR//DROP运动鞋主题，原创跑者/鞋图、Tailwind组件、鞋款筛选/画廊/真实尺码/清单/秒杀场次。
- 新增：003 SKU属性迁移、ADMIN属性维护/活动库存分配后规格锁定、003就绪要求；交易数量/幂等/支付算法不变。
- 修复：分类编号对比度、中文分类路由解码、测试多dialog定位；WSL浏览器16/16、Java/Vue构建、真实订单与SQL守恒通过，详见V009。
- 当前运动主题替代家居精品方向，完整部署/容量仍待S6/S7。

### 2026-10-13（工程基线1.5.0，未发布）

- 新增：拾间Vue/TypeScript简约精品商城，原创商品图片；真实认证、商品、验证码抢购/稳定请求查询、订单/MOCK支付、管理和移动布局。
- 新增：包含隐藏商品的ADMIN商品列表、后台重新上架；同源代理、本地隔离展厅/归属校验停止命令、WSL Playwright/axe和SQL核对入口。
- 修复：未知受理继续查询同一requestId；页面加载错误保留、标题换行和后台零计数/中文字段显示。
- 验证：WSL类型/生产构建、Java测试/打包、浏览器14/14、真实MQ两笔唯一订单/一笔MOCK支付/一笔关闭及库存守恒；见V008。
- 限制：非视觉验证码替代、分页和原图优化待补；生产容器部署与容量/HA验收在S6/S7。

### 2026-10-13（工程基线1.4.0，未发布）

- 新增：Java真实认证/会话、用户/商品/活动管理、JDBC事务幂等订单、MOCK支付、到期关闭与持久outbox/Lua回补；002增量迁移。
- 新增：超龄在途请求DB终止记录、消费失败隔离/审计/原身份重放、后台恢复、依赖就绪与有界退出；消费线程/缓存和DB连接池上限。
- 修复：Lettuce WAITAOF回复类型、C++ Topic配置传递、S1新增迁移回归夹具；S4测试终态注入清理与重启观察窗口。
- 验证：最终资源配置WSL真实业务22/22通过；S3六项、S2二十三项、S1二十八项/AOF恢复回归通过，详见S4验收报告。
- 限制：MOCK支付、单Broker/Redis；最终重启投递延迟85.446秒，生产恢复时延/容量/全量对账留S7。

### 2026-10-13（工程基线1.3.0，未发布）

- 新增：RocketMQ5.3.2 Broker/Proxy、固定官方C++/Java SDK、持续pending转发进程与PushConsumer封装，订单组重试配置。
- 验证：WSL真实跨语言收发、投递后崩溃重复消息、Broker停机/SIGKILL、消费失败重试/DLQ与持续转发恢复；S2/S1回归通过，详见V006。
- 修复：MQ卷权限、Topic路由就绪、SDK离线启动等待、Java接收超时/不可见窗口与探针历史消息隔离。
- 设计：记录S5简约精品商城视觉要求；Java事务订单仍在S4，单Broker不表示HA。

### 2026-10-12

- 新增：S2真实C++HTTP服务、会话认证、PNG挑战/双凭证、限流/黑名单、预扣与状态查询、管理员指标和SIGTERM退出。
- 新增：有界线程池/超时、pendingCount背压、同连接AOF因果屏障、SDK中立扫描/确认内核及受限测试probe。
- 修复：重复查询参数折叠导致校验绕过、重复JSON字段、非法缓存角色；验证码配额按窗口返回Retry-After。
- 验证：WSL HTTP/Redis23/23、CTest3/3，S1真实集成28/28及AOF恢复回归通过。真实RocketMQ集成待S3。
- 调整：按用户明确要求采用RocketMQ，替代自研C++Broker计划；SDK中立Publisher接口与ADR-009，自研mq-wire延期。
- 新增：S1真实MySQL/Redis开发环境、带哈希迁移、幂等种子与首次预热、请求/订单镜像和幂等回补Lua。
- 修复：SQL验证事务统一父库存锁顺序并重试死锁；迁移漂移测试隔离修正。
- 验证：WSL真实集成28/28、Redis AOF SIGKILL恢复、WSL骨架全套通过；完整商城与RocketMQ实际收发未实现。
- 新增：用户要求后续测试在WSL跑通，补充skill/AGENTS约束、WSL测试参考、TESTING与test-wsl.sh入口。
- 修复：Linux契约检查不再导入Windows wheel；Java构建目录可覆盖，Vue/Linux依赖与日志/报告按平台隔离。
- 验证：WSL CTest3/3通过；全套WSL测试待原生Java/Maven/Node环境补齐。MQ选型保持C++，未自动更换RocketMQ。
- 新增：S0 CMake/C++20双模块与状态契约检查、Java21/Spring Boot健康接口及测试、Vue3/TypeScript/Vite页面与lockfile。
- 新增：核心API v1.0.0、消息schema/示例与MQ传输契约、MySQL初始化SQL、Lua预扣脚本、基础设施Compose。
- 新增：静态契约验证与Java打包进程冒烟脚本、S0验收报告、组件评估和ADR-004–008。
- 调整：PROGRESS统一S0–S7阶段，核心设计冻结与真实引擎/业务验收分开记录。
- 新增：独立商城项目目录，按 docs/src/deploy/scripts/tests 划分。
- 迁移：商城 skill、需求参考与来源快照迁入项目级 `.agents/skills/`。
- 新增：项目 AGENTS.md 与九份文档基线。
- 移除：此前新增的父工作区商城 AGENTS.md 和旧 skill 路径。

正式发布时将未发布变更归入 `MAJOR.MINOR.PATCH` 版本与发布日期；目录初始化不视为商城可运行版本。

## 未发布补充 2026-10-23
- 新增：演示续场工具，保留历史账本，从未分配库存新建七天场次。

## 未发布补充 2026-11-02
- 新增：本人MOCK支付凭证查询、幂等全额退款、订单详情退款确认与退款凭证、只读本地支付账本对账。增量迁移004必须先于新服务执行。

## 未发布补充：普通商城（2026-11-02）
- 新增：原价购买、服务器购物车、收货地址、合并结算、普通订单支付/取消/超时/未发货退款、手工发货/收货与审计补货。
- 新增：秒杀地址/物流履约及已发货退款保护，普通账本只读核对，迁移005/006/007。
- 修复：商品详情缺少普通可售库存、手机公共导航逐字换行与辅助文字过小。

## 未发布补充：微信Native（2026-11-02）
- 新增：官方SDK、公钥模式、持久支付意图、Native二维码/查单/关闭/退款/验签通知、管理员异常复查、008/009迁移、独立租约与可选密钥挂载覆盖层。
- 安全：默认不启用真实收款；真实模式禁止模拟付款绕过，未知关单不释放库存，退款确认前不恢复库存/发货。
- 状态：代码本地验证通过，暂无商户号，真实渠道联调未完成。




2026-11-02 订单购买信息：普通结算后定位新订单，明确标注订单号、下单时间并展开收货信息；秒杀状态接口补充title/imageUrl/sizeEu/quantity/createdAtMs，详情显示商品、尺码、数量、时间。普通订单保留既有购买快照；秒杀商品名称/尺码为当前商品资料，金额与数量来自持久订单。关联G03/G13。验证见build/wsl/order-info-build.log。

2026-11-02：修复“我的订单”只显示秒杀订单的入口遗漏；统一合并普通/秒杀订单并按时间倒序，保留抢购请求查询入口。

### 2026-11-02（模拟收银台，未发布）

- 新增：创建待支付订单后选择模拟支付方式，弹出演示微信二维码，再显式模拟已支付并查询服务端结果；普通/秒杀共用。
- 保护：展示QR不付款、无真实收款链接；订单归属/金额/过期检查、原幂等确认、未知结果查询和真实模式隔离。
- 验证：WSL Java/前端构建、真实普通/秒杀定向集成、独立用户真实购买/支付/刷新/退款及390/768/1440浏览器验证；本机源码部署。见T062报告，不代表真实微信验收。

### 2026-11-02（收货校验与订单删除，未发布）

- 修复：秒杀不再允许无收货信息的新订单；先选本人地址并保存不可变快照，C++预扣前检查、Java消费时复核，订单/履约快照事务一致。
- 新增：普通/秒杀已取消、已退款、已完成订单可确认逻辑删除；秒杀待支付主动取消复用原幂等库存回补，不物理删凭证。
- 维护：按用户指定，仅对的旧无地址MOCK订单模拟退款并隐藏，保留原订单/支付/库存；新增默认只读的单笔维护脚本。
- 验证：WSL构建、CTest3/3、C++ HTTP27/27；真实商城首轮36项中34通过、2个夹具问题修正后复测3项通过；真实本机收货前置/下单/取消/删除/刷新页面通过。完整边界见T063报告。

- 未发布：Sentinel 演练 Redis 节点启动时通过多数 Sentinel 视图恢复角色，新增冷启动与受控回切验收脚本。

- 2026-11-08 未发布：统一公开仓库的启动、订单超时、模拟收银台、客服加购与 Redis Sentinel 文档，补充日常切换验收记录。

- 2026-11-09 未发布：完善登录错误提示和密码显示，修复会话过期后的页面回跳与秒杀原请求查询。

- 未发布：头像菜单增加修改密码和退出所有设备。改密需验证当前密码，成功后撤销全部设备的会话。

- 未发布：新增可选 HTTPS 浏览器会话、已验证邮箱找回、管理员二次验证与微信网站登录绑定。新增隔离环境验收脚本和测试邮件、授权替身覆盖层。

- 未发布：统一登录、注册及账号安全界面的按钮尺寸，增加表单字段与操作区的间距。

未发布：客服实时 SKU 查询、规则出处与确认加购服务端数量保护。

未发布：新增 DeepSeek Flash 客服接入配置。

未发布：客服支持连续调整尺码和预算。


2026-11-20 T080（AI，进行中）：客服生产改造 skill 已写入 .agents/skills/support-production/SKILL.md；已实现配额检查写事务串行化、审计索引及连接/状态库故障稳定503。初次 WSL pytest 因缺 fastapi 收集失败，正在修复隔离依赖；尚未完成生产门禁，不宣称生产可用。耗时：未记录。


## 2026-11-20 T081 客服会话隔离（AI，进行中）

Python chat 新增可选 session_id（UUID）；响应返回该字段。不传时兼容每用户固定会话。服务端校验会话属于当前 Java 认证用户，不存在/越权返回404；同会话处理中返回409。历史保存在 SQLite turns，每轮模型上下文取最近4轮，不采信客户端传入的旧助手回复。补槽、人工状态、待确认操作按会话隔离，配额仍按用户计算。GET /api/support/sessions/{session_id} 返回最近100轮，仅限拥有者。前端传递 session_id，提供新会话按钮，身份变化清空页面上下文。

边界：尚未提供会话列表和刷新后自动恢复界面；历史未配置保留周期。当前300秒占用租约不是分布式执行锁，运行超过租约仍有并发风险，生产上线前必须替换为带续租及 fencing 的锁或单实例会话执行器。SQLite 单实例部署限制保持。未完成完整生产验收。耗时未记录。

T081 验证：WSL2 6.18.58.1 / Python 3.12.3，`build/wsl/support-venv/bin/python -m pytest src/support -q` 退出0，28 passed；证据 tests/reports/wsl/support-session-unit.log。WSL source scripts/env-wsl.sh 后 src/web npm run build 退出0（3.93秒）。浏览器会话切换、刷新恢复与真实模型会话回归尚未验收，任务保持进行中。


### 2026-11-20 T081 历史列表与恢复补充

已实现 GET /api/support/sessions：仅返回当前认证用户最近100个有消息会话的 id/last_turn/turn_count，不包含正文。Nginx support.conf 增加列表/历史路由。前端历史选择器恢复最近100轮；sessionStorage 仅按用户保存当前会话ID，刷新后经认证读取服务端历史，不缓存消息正文。恢复的历史不重新展示可执行确认按钮。身份或会话变化通过版本标识丢弃过期聊天/历史响应；加购第二次确认前检查身份是否变化。

验证：WSL `build/wsl/support-venv/bin/python -m pytest src/support -q` 退出0，29 passed（16.55秒），证据 tests/reports/wsl/support-session-list-unit.log；WSL source scripts/env-wsl.sh 后 src/web npm run build 退出0（3.78秒）。真实浏览器刷新/切换、Nginx运行配置和真实模型回归未运行，T081保持进行中。此前“尚未提供列表和刷新恢复”的实现状态由本条替代；300秒占用租约与历史保留周期问题仍开放。耗时未记录。


2026-11-20 T081 浏览器验收补充：WSL `source scripts/env-wsl.sh; node tests/browser/support-sessions.mjs` 退出0；真实 Chromium + HTTP替身通过刷新恢复、新会话清空、两会话切换及无浏览器异常，截图 tests/reports/wsl/support-sessions/mobile.png。测试入口 tests/browser/support-sessions.mjs。不代表真实Java/模型/Nginx验收；当前WSL提示docker命令不可用，完整部署回归未运行。T081继续进行中。耗时未记录。

Function calling 核查：agent.py 对 Decision、PlanDraft、Review 使用 with_structured_output(method='function_calling')；reasoning.py reason 使用 bind_tools(parallel_tool_calls=False) 并消费 reply.tool_calls，校验工具名和参数与批准计划一致。仅只读工具暴露给此模型选择步骤；写操作由持久化确认及业务权限校验控制。模型失败降级为 validated_plan_fallback，故不能把所有请求都称为真实模型函数调用；未配置密钥时不走模型。现有真实模型历史证据为 SUPPORT-REASONING-acceptance.md，本轮未重跑真实模型。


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


2026-11-20 T082 原子备份修订（AI，进行中）：先在目标同目录创建0600临时文件，快照/校验/fsync完成后硬链接发布，拒绝覆盖已有目标；Linux刷目录，失败清理临时文件。修复sqlite连接上下文仅提交却未关闭的资源泄漏（backup与prune显式closing）。新增 src/support/test_storage_atomic.py 验证发布失败无半成品及不覆盖。

补充Windows Python3.14标准库单测2项通过（0.219秒），命令 python -m unittest discover -s src/support -p test_storage_atomic.py -v；不替代WSL验收。WSL探测进程27982已终止并报WSAETIMEDOUT，上一轮进程82844亦确认失败；本轮未再次启动完整业务测试。新原子备份与连接关闭改动尚待WSL验证，不计入历史35项已通过结果。耗时其他未记录。


2026-11-20 T086：按已有SUPPORT-AGENT文档中的隔离管理员覆盖配置重跑，真实普通售后5组通过（support-business-documented-admin.log）；真实模型协议通过（support-model-recovered.log）；手机/桌面浏览器真实查询与人工工单通过（support-browser-recovered.log）。管理员凭据未修改。整体上线缺口见 [生产验收矩阵](../tests/reports/SUPPORT-production-matrix.md)，不能据本地测试宣称生产完成。耗时未记录。


2026-11-20 T082：真实卷在线快照及隔离恢复通过，含跨用户404、历史列表、PENDING作废和0600；WSL命令退出0。测量和边界见 [恢复报告](../tests/reports/SUPPORT-restore.md)。生产RTO/RPO及远程备份仍未验收，任务保持进行中。


2026-11-20 T083工具监控补充（AI，进行中）：ContextVar贯穿请求/模型/工具日志，工具记录白名单名称、执行状态与毫秒耗时，不含参数/响应；新增HTTP过载拒绝无业务调用、容量未误释放及日志关联/隐私测试。模型客户端输出上限1200 tokens（新配置尚需真实模型复验）。WSL pytest退出0，证据support-observation-unit.log。采集、告警与生产容量门禁仍待办，不能将结构化日志称为监控部署完成。skill补充真实测试入口和重启权限边界。耗时未记录。


2026-11-20 T083/T086 新镜像复验：WSL仅build/up --no-deps support，保留卷和其他服务。新客服镜像健康（support-refresh-build.log）。真实日志关联（support-observation-real.json）、会话隔离（support-session-real.log的历史证据及本轮stdout）、模型计划/tool_calls/反思（support-reasoning-live.json）全部退出0。1200-token客户端配置真实模型运行通过。恢复测试新增已部署/app/maintenance.py与工作区字节一致断言；真实卷隔离恢复退出0，最终快照32.93毫秒、完整验证51.93毫秒，证据support-restore-real.json。不得将本机数字作为生产RTO承诺。采集告警、生产容量与云端门禁仍开放。耗时其他未记录。


2026-11-20 T087（AI，进行中）：真实DeepSeek只读8并发突发，4个200且无业务error、4个429（56.83–61.05毫秒），成功3605.99–3995.32毫秒，随后恢复请求200。入口 tests/support_burst_live.py；证据support-burst-real.json/log。单次突发不是持续容量/SLA。当前WSL可用约1.37GB且swap近满，不冒进扩大模型并发。

用户明确容量目标：50人同时等待Agent回复。当前4执行槽+立即拒绝不满足此目标；下一步实现有界排队与等待超时、逐档并发测量，再验证50等待者下延迟和拒绝率。目标是用户给定负载，不代表容量已达成；响应时间/SLA仍需定义。耗时未记录。


2026-11-20 T087有界排队（AI，进行中）：POST客服改为异步受理，50总在途上限、4执行槽、40秒等待超时；额外请求429 QUEUE_FULL，排队超时503 QUEUE_TIMEOUT，Retry-After=1。排队不占同步业务线程，开始前检查连接；在途业务shield并等待实际结束再释放执行槽。执行阶段45秒协作预算与排队时间分开；不是硬实时90秒保证。单实例内存队列不持久，进程重启后客户端仍需查询原操作，不能自动重发写。

WSL既有回归39项通过（33.12秒），support-queue-unit.log；新增真实ASGI 51请求测试1项通过（15.79秒），50排队超时+1超额拒绝，业务零调用，之后容量恢复，support-queue-boundary.log。尚未部署新排队镜像/测试50真实模型请求；Nginx单IP burst20及每用户20次/分钟仍独立约束，不得把ASGI测试称为50用户线上容量通过。耗时其他未记录。


2026-11-20 T087真实50突发通过：50/50成功、0拒绝、恢复成功，P95约44.8秒、最大46.8秒。排队最终60秒、网关120秒及客服单IP burst60；每用户限流保留。详见 [50人报告](../tests/reports/SUPPORT-fifty.md)。这是单次突发，持续容量和响应时间SLA未验收，任务保持进行中。


2026-11-20 T088（AI，进行中）：客户端取消后的并发配额。业务任务加入running_tasks强引用，任务完成回调负责释放执行/总受理配额，HTTP取消不再进入等待任务的可再次取消路径；生命周期退出等待在途任务。Compose stop_grace_period=120s，Uvicorn graceful timeout=110s。仍需实际容器取消/部署中断演练，不宣称硬终止保证。

WSL `python -m pytest src/support/test_queue.py src/support/test_operations.py -q`（support-venv）退出0，5 passed（16.97秒），证据support-cancellation-unit.log；测试人为挂住业务线程，取消HTTP后断言仍占执行槽/任务，线程结束后恢复。Uvicorn --help确认参数支持，Compose config --quiet退出0。新取消/退出配置未部署，不归入此前50人测试的代码版本。耗时其他未记录。


2026-11-20 T088真实容器演练通过：在途真实模型请求优雅停止退出0、重启历史保留，以及客户端断连后不重发且最终持久化1轮。详见 [生命周期报告](../tests/reports/SUPPORT-lifecycle.md)。不覆盖强杀/主机故障/写操作，生产目标仍未完成。耗时其他未记录。


2026-11-20 T083内部采集指标（AI，进行中）：新增observability.py线程安全、固定基数Prometheus文本接口GET /metrics（内网，无公网路由）。mall_support_requests_total按status_class计数；mall_support_stage_seconds按request/queue/model/tool统计累计bucket、count/sum，进程重启清零。工具/模型失败耗时仍统计，队列耗时仅统计已开始执行者；超时/拒绝通过HTTP状态计数，不可误解为全量排队分布。Dockerfile纳入模块。

WSL完整pytest退出0，42 passed（33.26秒），证据support-metrics-unit.log；含1000次并发计数与bucket累计正确性、非法stage拒绝。新版指标尚未部署/采集联调；采集平台和告警去向已询问用户，未擅发外部消息。耗时其他未记录。


2026-11-20 T089（AI，进行中）：会话历史游标分页。GET /api/support/sessions/{id}支持before（正整数轮次ID）与limit（1..100默认100），返回turns.id字符串和next_before字符串或null，结果仍按时间正序；认证归属在分页前检查。使用session_id/id索引，按id反向游标读取，避免偏移分页随新消息移动。前端加载更早记录前置拼接，代际检查阻止跨会话响应，历史确认不恢复执行按钮。

WSL pytest43项通过（34.66秒），证据support-history-pages-unit.log，含130轮跨页无重复、游标跨用户404和非法limit。前端构建尚在执行，新接口/UI尚未部署及真实浏览器分页未验收。耗时其他未记录。


2026-11-20 T089真实浏览器分页验收：support/gateway新镜像部署健康，证据support-paging-deploy.log。WSL source scripts/env-wsl.sh 后 node tests/browser/support-history-pages-live.mjs 退出0；真实网关/Java认证/Python SQLite + Chromium验证首100轮、加载早30轮后总130轮、早期记录可见且无重复。截图support-history-pages/mobile.png，日志support-history-pages-real.log。130轮为新建专属测试用户的合成历史，直接参数绑定写入自有support-lab卷，不冒充真实模型对话/持续负载。未修改其他用户记录。任务分页功能验收完成；整体生产目标仍按矩阵未完成。耗时未记录。


2026-11-20 T090（AI，进行中）：活跃状态库权限。首次SQLite写入前使用0600创建并fchmod已有库，默认/data目录0700，设置失败阻止初始化。Docker镜像默认目录亦0700。WSL完整pytest44项退出0（34.65秒），support-permissions-unit.log；新镜像部署健康，真实会话隔离退出0，容器stat验证/data=700 support、/data/support.sqlite=600 support，support-permissions-deploy.log。不等同磁盘加密或数据保留策略完成。

用户明确最终部署到“现有商城云服务器”。后续核对既有云端配置/权限/资源和回滚条件，不新建无关服务或改动其他项目。监控平台选择尚未回复。耗时其他未记录。


2026-11-20 T091：云端迁移只读核对001–013匹配，仅缺014；已生成固定镜像候选包与SHA256清单，工具镜像014核验一致。见 [候选包报告](../tests/reports/SUPPORT-release-candidate.md)，未上传/迁移/切流。耗时未记录。


2026-11-20 T074/T091：用户授权后已发布客服。首次IP冲突导致网关中断与回退失败，修正support静态.20后新服务健康；014已应用。云端Linux HTTPS功能检查通过，外部本机连接重置尚未验收。完整经过和证据见 [云端发布报告](../tests/reports/SUPPORT-cloud-release.md)。整体生产目标未完成，耗时按报告边界。


2026-11-20 T083云端巡检（AI，进行中）：新增scripts/support-health-probe.py与systemd service/timer，云端部署到/usr/local/libexec/seckill-mall（脚本无密钥），DynamicUser/私有状态目录/只读系统保护/64MiB限制。约30秒检查内网ready/metrics，未就绪、无模型、指标异常或区间5xx增量>=3记录结构化异常；不读取聊天正文，不通知外部。

WSL tests/test_support_probe.py 单测退出0；云端systemd-analyze verify通过，timer active、service Result=success，journal健康。手工负向不可达地址报告PROBE_UNAVAILABLE，真实服务未中断。证据SUPPORT-cloud-probe.json。当前不覆盖HTTP200业务error、外部TLS探针、历史保留/异地备份和人工告警送达；不能称完整告警验收完成。用户监控平台选择仍待回复。耗时未记录。


2026-11-20 T083业务失败监控（AI，进行中）：新增mall_support_failures_total固定kind=business/model/tool，HTTP200且error=true也计业务失败；模型降级和工具失败分开计数。巡检按业务失败增量>=3报告BUSINESS_ERRORS_INCREASE，计数重置兼容。WSL src/support + tests/test_support_probe.py 完整47项通过（26.77秒），support-business-metrics-unit.log，含HTTP200业务失败计数与无5xx时巡检异常判定。新指标/巡检逻辑尚未重新发布到云端，不能视为线上已覆盖；原巡检仍健康。耗时其他未记录。


2026-11-20 T083补丁线上核对：support当前镜像99c142a01160健康、巡检timer active/service success；业务失败指标已部署，真实模型+指标存在性复验通过，SUPPORT-cloud-business-metrics-release.json与smoke.json。更新前状态快照保留，order/gateway未重建。

T092：用户明确两个站点浏览器均正常。WSL Chromium通过SSH SOCKS在真实HTTPS域名验收：保持证书校验、Cookie HttpOnly/Secure/Strict、登录JSON无Bearer、模型查询与刷新历史通过，support-cloud-cookie/result.json及log。临时SSH私钥Linux权限副本已在finally清理，不输出或存入报告。直连测试网络reset仍有诊断证据，不再视为全局站点不可用。

T093：用户明确聊天正文保留30天、告警走企业微信/飞书（具体类型待答）。已部署30天活跃turns小时清理timer，分批1000最多100批，未完成积压下次处理；确认/幂等/工单不删除。WSL边界和EXECUTING保留测试通过，support-retention-unit.log；云端timer active、service success，SUPPORT-cloud-retention.json。备份历史正文仍可能保留，备份生命周期/异地加密另待定义。机器人地址未配置，未向外发送消息。耗时未记录。


2026-11-20 T094（AI，进行中）：scripts/support_alerts.py支持企业微信/飞书文本协议、飞书可选时间戳签名、HTTPS平台域名限制及拒绝重定向；通知状态机具10分钟同类冷却、恢复立即通知、发送失败不记送达并冷却重试。只发送固定异常分类，不含用户/订单/令牌。飞书协议依据官方 https://open.feishu.cn/document/client-docs/bot-v3/add-custom-bot；企业微信官方文档工具访问失败，必须在实际机器人联调核对成功码，不能声称已官方联调。

发送替身测试覆盖冷却/恢复/失败及payload签名结构，WSL tests/test_support_alerts.py退出0，support-alerts-final.log。无外部消息发送；尚未接入巡检、没有机器人地址/签名配置，平台具体选择待用户回复。真实送达与恢复通知仍未验收。耗时未记录。


2026-11-20 T094：用户已选企业微信，并表示会把已有Webhook填入服务器私有文件。/opt/seckill-mall/deploy/.support-alert.json已创建0600占位，未覆盖已有配置。巡检已通过LoadCredential安全加载，support_alerts.py随probe部署；健康/探测不可用均进入可持久化通知状态机，发送失败单独反映，不输出地址/密钥。WSL专项5项通过（0.99秒），support-notification-integration-unit.log。云端timer active/service success；仅检查配置布尔值，Webhook当前仍空（SUPPORT-cloud-notification-config.json），因此没有发送消息、真实告警/恢复送达仍未验收。原巡检继续工作。耗时未记录。


2026-11-21 T094完成：安全检查企业微信私有配置已填、0600；真实发送两条标明演练的消息，平台均返回errcode=0，重复请求COOLDOWN、恢复RECOVERY_SENT，证据SUPPORT-wecom-live.json。正式systemd巡检读取凭据运行success，healthy=true、notification=NO_CHANGE；order/support/gateway healthy。无真实故障注入、无密钥输出，不声称人工已读。本轮目标按当前约定基线完成，决策和边界见SUPPORT-production-audit.md。耗时未记录。

2026-11-25 未发布：新增mall-knowledge项目技能、季度销售示例文档及离线全文检索基础；未部署或接入线上Agent。

2026-11-25 未发布：新增季度销售演示PDF及逐页提取/独立检索验证，6项WSL测试通过，未上线。

2026-11-25 未发布记录：客服知识检索功能已部署现有云端，支持公开/内部资料隔离及PDF来源引用；60项WSL、真实模型/浏览器和50请求一批验证通过；真实销售报表与生成式摘要尚未实现。

- 2026-11-25 T100未发布：优化检索词与模型证据核验，新增历史引用权限/撤回/时效重检，明确拒绝演示时禁止检索示例资料；生产发布及验收仍进行中。

- 2026-11-26 T100：知识库增强候选已发布，支持证据核验、多轮追问、文档时效/撤回及历史权限复核；公网3条问答通过，备份和巡检定时任务升级成功。生产专项最终审计仍进行中。

- 2026-11-26 T100：知识库生产增强与单机50在途验收完成，103项WSL、220题来源评测、公网638次持续请求、实际备份恢复及运行审计通过；限制及历史异常见KNOWLEDGE-production-acceptance.md。

- 2026-11-26 T101：新增客服Agent面试考查Markdown，包含实际实现、40道问答、现场考题及评价标准，并标注未实现能力和实测边界。

- 2026-11-30 T102：新增mall-coupons项目技能与实施参考，登记优惠券发放、抢券、结算核销及退款一致性方案；功能尚未实现。

- 未发布 T103：新增优惠金额及明细尾差计算组件，优惠券完整业务接入进行中。

### 未发布补充：优惠券管理查询
- 新增管理员模板/活动ID游标分页和模板范围详情，数值字符串化；WSL权限与分页测试通过，优惠券完整功能仍在开发。

### 未发布补充：秒杀优惠券链路开发
- 新增019选券快照与活动价报价，秒杀建单金额快照及锁券、失败补偿、支付核销和关闭退券接入；真实全链路验收尚未完成。

### 未发布补充：优惠券真实MQ验收
- 新增WSL真实C++ relay/Broker/Java发券探针，验证提交后ACK丢失实际重投不重复发券及缓存终态收敛；不代表HTTP/前端/容量验收完成。

### 未发布补充：优惠券用户页面
- 新增领券中心、本人钱包与到账通知，领取未知结果保持原请求；普通结算展示可用/不可用券及后端试算抵扣，账号菜单增加入口。WSL构建与浏览器fixture验证通过，尚未生产发布。

### 未发布补充：优惠券运营页面
- 新增模板/活动发布停止、定向批次结果及续跑页面，金额转换保持整数分精度。WSL构建、浏览器fixture与真实数据库批次幂等探针通过。

### 未发布补充：秒杀选券界面
- 抢购确认弹窗接入活动价选券、优惠/应付及不可用原因，前置HTTP未知时跨刷新保持原请求选券快照；WSL构建及隔离浏览器回归通过。

### 未发布补充：全量最优券推荐
- 按全部本人有效券实际可减金额推荐，支持商品/分类范围及秒杀限制，首屏默认应用且可手动不用券；真实52券跨页排名、WSL完整Java和浏览器回归通过。

### 未发布补充：客服本人优惠券查询
- 新增只读钱包工具及明确本人券查询意图/计划/答复路由；工具与推理回归、隔离会话测试通过，真实后端联调仍待完成。

### 未发布补充：本机客服券历史隐私修复
- 本机客服更新到验证过候选，新旧券答复在模型历史脱敏；真实网关查询、旧历史摘要和备份恢复检查通过，旧镜像回退标签保留。云端未更新，完整故障/容量验收未完成。


2026-12-08 未发布：新增自动审核与受控云发布流水线；固定SHA镜像、加密制品、数据库版本拦截、跨项目部署锁、保留原Compose/数据卷与应用镜像回退。首次发布开关关闭，实际CI/发布状态见CI-CD验证记录。
