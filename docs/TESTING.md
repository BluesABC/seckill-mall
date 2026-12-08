# WSL测试入口

自2026-10-12起，后续阶段验收必须包含WSL实际结果。S0历史Java/Vue/静态契约Windows结果不自动视为WSL通过。

## 原生环境

Ubuntu WSL2需要CMake3.20+、C++20编译器、Python3.10+/venv/pip、Java21、Maven3.6.3+、Node22.12+和npm。当前已安装Java21/Maven3.8.7/Pythonvenv/pip，项目tooling中有Node22.20；Docker Desktop Linux引擎已启动且Ubuntu集成可用，S1真实引擎与骨架全套通过。

新的Ubuntu环境可安装基础依赖（本阶段已安装缺失包）：
```bash
sudo apt-get update
sudo apt-get install -y build-essential cmake python3-venv python3-pip openjdk-21-jdk-headless maven
sudo apt-get install -y libhiredis-dev libssl-dev nlohmann-json3-dev libpng-dev
```
Node按所选Linux发行版的官方安装说明安装满足版本的发行版；不要使用WSL自动继承的Windows npm或node.exe。用`command -v java mvn node npm docker`确认来源。Docker integration是否可用用`docker version`和`docker compose version`核对；不依赖Windows PowerShell启动测试。

## 运行

```bash
cd '/mnt/e/c++project/seckill-mall'
source scripts/env-wsl.sh
bash scripts/test-s10-assets-wsl.sh
bash scripts/test-wsl.sh --cpp
bash scripts/test-wsl.sh --all
bash scripts/test-s1.sh
bash scripts/test-s2.sh
bash scripts/test-s3.sh
bash scripts/test-s4.sh
```
--cpp只运行C++子集；--all运行C++、静态契约、Java测试/打包/进程冒烟、Vue类型与生产构建、Compose解析。缺失依赖退出2不降级。S1脚本运行真实MySQL/Redis集成与SIGKILL+AOF恢复；最新证据见[S1验收](../tests/reports/S1-acceptance.md)，[兼容性报告](../tests/reports/wsl-compatibility.md)保留补环境前的历史结果。

构建与Python依赖使用build/wsl/，Vue源码复制到build/wsl/web/安装Linux原生依赖；不要混用Windows的node_modules或build/validation-deps。输出写入tests/reports/wsl/。压测推荐WSL ext4工程目录并记录路径/CPU/内存；/mnt/e工作目录可用于功能检查。

test-s1使用Compose项目seckill-mall-s1/端口16379和13306，测试凭据仅用于开发；随机数据库/Key由测试创建并只清理自己数据，不删除卷。崩溃测试重启这个专用Redis，勿与使用此实例的应用并行。--all仍为骨架回归，不能代替真实引擎与MQ验证。

test-s2构建真实C++服务并用随机端口/Key前缀执行HTTP/Redis测试，结束停止自己启动的进程；不与test-s1的Redis崩溃测试并行。私有会话/固定验证码答案只由Python测试夹具写Redis，服务没有公开绕过入口；relay_probe仅允许s2_test_前缀，不是RocketMQ实测。TCP代理丢弃一次WAITAOF回复验证未知受理的安全重放，未关闭真实实例AOF。样例PNG与JSON/日志保存在tests/reports/wsl/。

## MQ选型状态

S4入口构建Java JDBC/Redis业务和C++，随后在随机数据库、Redis前缀、Topic/消费组上验证真实HTTP→C++→RocketMQ→Java→MySQL订单链路、MOCK支付、关闭/幂等回补、outbox恢复、迟到消息和消费隔离。S4测试短暂停止本项目MySQL，验证失败重投到DLQ及DB恢复后的终止 fence；不与S1/S3故障套件或使用本实例的应用并行。C++验证码答案只由私有测试夹具在测试前缀内设置，无公开绕过入口。运行细节见[订单说明](ORDER-RUNTIME.md)。

S3原生依赖增加`libgrpc++-dev protobuf-compiler-grpc libprotobuf-dev libabsl-dev zlib1g-dev`，先通过Ubuntu apt安装。`test-s3.sh`使用独立Compose项目seckill-mall-mq，固定SDK源码/校验哈希并构建至build/wsl，执行六项真实跨语言与故障测试。首次构建较慢；不与其他Broker故障测试或依赖实例的应用并行。详情见[MQ说明](ROCKETMQ.md)与[S3验收](../tests/reports/S3-acceptance.md)。订单MySQL事务验收在S4。

用户明确采用RocketMQ，ADR-009替代原C++ Broker选择。S3做NameServer/Broker/Proxy部署与官方C++/Java SDK集成，不实现自研WAL/复制协议。pending、消息schema和DB幂等不绑定厂商；未来用户要求时再更换自研MQ。S1未部署RocketMQ或测试消息收发。

## S5 WSL 浏览器验收

`bash scripts/test-s5-wsl.sh` 运行 Java测试/打包、Vue类型/生产构建、Linux Chromium/Playwright与axe检查，以及真实C++→RocketMQ→Java→MySQL业务。需已有S4的原生SDK/C++/Python和运行中的Redis/MySQL/MQ；系统浏览器依赖和中文字体独立安装，步骤见 [前端运行说明](FRONTEND-RUNTIME.md)。浏览器依赖固定在 tests/browser/package-lock.json，安装目录 build/wsl/browser 与 Windows 分开。报告/截图在 tests/reports/wsl/s5/；静态构建和真实链路分项报告，不将页面性能当容量。

浏览器夹具只修改自身随机DB/缓存中的验证码答案、过期时间、售罄显示条件，退出清理自身数据/服务；不会停止共享基础设施。故障套件（会重启Redis/MySQL/Broker）不要与S5或本地展厅并行运行。丢失响应在真实受理成功后注入，API故障/轮询状态的界面条件测试单列说明，不冒充对应真实后端故障。

## S6 WSL 完整容器验收

`bash scripts/test-s6-wsl.sh` 从源码构建 C++/官方 SDK、Java verify、Vue类型与生产构建、Python迁移工具，在独立 `seckill-mall-s6` 的干净命名卷上启动 Redis/MySQL/RocketMQ/业务/Nginx。需要Docker、Python3、Node22与S5所述Linux浏览器系统依赖，所有工具为WSL原生版本。入口拒绝已有测试卷，不会清空业务数据；生成随机本机 `.env.stack`，不提交密钥。若默认测试项目/端口已被保留或占用，可在确认网络和回环端口空闲后通过`MALL_STACK_PROJECT`、`MALL_STACK_ENV`指定新的项目与本地env文件；每个新测试项目使用独立命名卷，历史卷始终保留。

验收所有请求经Nginx：认证/私有验证码夹具/真实抢购与MQ订单、重复受理/支付、自动关闭与回补、重复种子、可信代理与转发头伪造、私有端口/非root、Java容器重建DNS、整个业务栈重启后会话和订单/库存持久化。重启后读取既有事实不等于重新下单恢复SLA；S7另行测量。生产页面另用原生Chromium检查CSP下资源、真实商品、桌面/手机布局与控制台错误。

证据为 `tests/reports/wsl/s6-deploy.log` / `s6-deploy.json` 与 `s6-ui/`。完整验收报告随阶段结束添加；HTTP API/页面验收不能代替容量压测或生产HA。日常启动/保留卷停止见[部署说明](DEPLOYMENT.md)。

## S7 WSL 故障与容量

`bash scripts/test-s7-wsl.sh`：独立seckill-mall-s7、18081、172.30.87/24、随机本机env；拒绝复用既有卷，保留验收数据。Python3标准库驱动真实Nginx→C++→RocketMQ→Java→MySQL，不调用Windows工具，不改日常数据。入口从源码构建后执行`tests/test_s7.py`与`tests/load_s7.py`。依赖Docker/Python与已有构建镜像网络，无额外压测器依赖。

检查只读对账/在途宽限/注入差异/丢失账本、relay/consumer/Broker/DB/Redis停机与AOF强杀、支付关闭、真实DLQ与终止后原事件重放。用户已选择本机基线：阶梯4/16/64并发重复两次，单热点超量、多个活动、10秒持续流量、下游DB停机、128待发送有界拒绝与标准40r/s限流分开测。每次等待账本收敛，并核对实际接受的requestId是否落库，记录HTTP与端到端分位。

原始证据`tests/reports/wsl/s7/`及`s7-load-run.log`、`s7-finalize-run.log`、`s7-run.log`；夹具说明/故障恢复口径/限流差别见[OPERATIONS](OPERATIONS.md)。C++连接恢复改动另跑`bash scripts/test-s2.sh`，S1存储/AOF另跑`bash scripts/test-s1.sh`。本轮分开运行故障/DLQ和容量/收尾，未将其描述成全新卷聚合入口一次退出0；测试卷保留，聚合入口需在新隔离卷重新验证。当前是本机探索，不是注册/登录/验证码或生产HA/小时级稳定性验收。

## S8 WSL 消费者优雅重启

`bash scripts/test-s8-wsl.sh`使用已存在且独立的`seckill-mall-s7`项目/随机`.env.s7`，只停止/启动该项目order容器并新建私有SKU/用户/订单；不触碰日常`seckill-mall-stack`或`seckill-mall-s1`。需WSL Docker可用、S7完整栈运行、Python标准库。三轮均以真实C++预扣、RocketMQ积压、Java消费者恢复和MySQL订单查询为证，并逐轮只读对账；任一订单超过20秒或consumer.close超时即失败。该入口用SIGTERM和30秒Compose宽限，不代表SIGKILL恢复。

## S9 WSL 公共目录分页

`bash scripts/test-s9-wsl.sh`先运行完整S5真实浏览器验收（测试展厅使用15173端口和独立临时数据库/Redis前缀），再在独立S7订单栈插入105个带唯一前缀的测试商品，验证公共目录连续分页、搜索、类别/价格筛选、排序、无重项、参数拒绝与清理后库存对账。测试商品在`finally`中删除，不更改S7订单或活动数据。WSL入口会启动既有测试基础服务但不重建或清除卷。

## T048 持续容量与订单阶段追踪

S18新增 `bash scripts/test-s18-capacity-wsl.sh`：检查已存在的自有S7项目和健康状态、记录镜像ID/实际配置，要求C++入口与relay使用同次构建镜像、执行至少15 QPS×1800秒，并调用独立校验器。脚本不创建/清空数据卷，不修改服务配置，也不自动提高线程/队列或限流值。为只测下单创建链路，需预先在隔离S7测试环境设置覆盖测试及收尾窗口的支付TTL（本轮3600000ms）；真实15分钟支付TTL不因此改变。使用相同的旧32/128配置进行对照，测试结束恢复通用8/128。

独立复核：`python3 scripts/check_capacity_gate.py tests/reports/wsl/t048-fixed-durability-30m.json` 或 `bash scripts/test-s18-capacity-wsl.sh --check REPORT`。它忽略报告内的passed标志，检查原始HTTP计数守恒、202受理率、5xx/未知传输、有效发送率、30分钟时长、P95/P99、观测覆盖、完整阶段证据、outbox排空与CLEAN对账，并检查每个五分钟窗口。60秒短测不能过此完整门禁；缺失/损坏证据或失败返回非零。`python3 -m unittest tests.test_capacity_gate`验证拒绝路径。

用户初始化、首批600秒私有证明预备与时钟/镜像检查在发送时钟开始前结束，避免初始化耗时形成补发突发。后续证明由后台夹具滚动写入，其资源开销仍与服务共享主机。生产证明仍60秒；注册、图片生成和token兑换接口不在本次发流及延迟统计范围，不代表整站容量。汇总还保留所有响应的延迟分布，不只统计202。逐请求checkpoint仅本机保留。

用真实C++ `/api/seckill/buy`→Redis→relay→RocketMQ→Java→MySQL链路执行。环境变量`SUSTAINED_QPS`和`SUSTAINED_SECONDS`支持短验证与持续目标，默认15 QPS×1800秒。压测器在异步收敛前原子保存`tests/reports/wsl/t048-sustained-client-checkpoint.json`；正式JSON另记录对账与阶段延迟。HTTP响应接受数、DB订单数、最终库存守恒分开报告，等待清理超时不能丢失客户端checkpoint。短验证通过不能替代30分钟持续门禁；同机WSL不是生产容量证明。

长测在HTTP响应全部收齐后立即原子写入逐请求checkpoint，并在等待后台清理前保存订单可查的monotonic观察结果。进程异常后可以用`python scripts/recover_t048_report.py --report-name t048-*.json`从checkpoint、容器阶段日志、MySQL和只读活动对账重建报告；恢复报告不会补造缺失数据。32/128与64/512两轮均未过15 QPS×30分钟门禁，最新证据见[T048报告](../tests/reports/T048-acceptance.md)和对应`tests/reports/wsl/t048-sustained-workers*-30m.json`。S2、S4功能回归分别运行`bash scripts/test-s2.sh`和`bash scripts/test-s4.sh`。

### S17/S18 对照配置与参数恢复

以下命令在项目根目录的WSL终端执行，要求已有自有S7栈、本机`deploy/.env.s7`及由当前源码构建的镜像；不用于日常业务栈。运行期间不要并行执行构建、故障注入或其他压测。先确认Docker Desktop和WSL集成可用。

```bash
MALL_HTTP_WORKERS=32 MALL_HTTP_QUEUE=128 ORDER_PAYMENT_TTL_MS=3600000 \
  docker compose -p seckill-mall-s7 --env-file deploy/.env.s7 \
  -f deploy/compose.yml -f deploy/compose.s7.yml \
  up -d --no-deps --force-recreate --wait seckill relay order
T048_REPORT_NAME=t048-s18-recheck-30m.json bash scripts/test-s18-capacity-wsl.sh
```

报告名每次须唯一；已有证据拒绝覆盖。完整结束后恢复本机env中的日常默认（当前8线程/128排队、15分钟待支付），只重建业务容器，保留命名卷：

```bash
docker compose -p seckill-mall-s7 --env-file deploy/.env.s7 \
  -f deploy/compose.yml -f deploy/compose.s7.yml \
  up -d --no-deps --force-recreate --wait seckill relay order
```

若机器/WSL/Docker中断，先检查测试进程与已有报告，不直接重复启动。未满30分钟且无完整逐请求checkpoint的结果属于未完成，不可由数据库订单总数补造延迟或受理率。已有订单通过正常关闭/回补流程恢复，禁止删卷或覆盖活动库存。

## S19 混合API旅程与自然关闭

使用已有S7保留卷执行`bash scripts/test-s19-journeys-wsl.sh --report s19-mixed-30m-recheck.json`；工况、暂定门槛与限制见[S19计划](S19-TEST-PLAN.md)。每次使用唯一报告名。该入口与S18共用容量锁，先记录当前C++线程/队列，以32/128作对照，退出时恢复原值；不修改900000ms待支付或Java认证限流，不清空卷。业务源码/接口不变。

本工况为15次/秒背景GET持续30分钟，另穿插64条登录/验证码/token/buy/查询/模拟支付或自然关闭流程，并非15条完整旅程/秒。8次真实注册、56预置bcrypt账号、64次真实登录，无会话注入；图片验证码私有答案夹具与真实可读题面各32次，60秒证明不变。16笔订单自然15分钟关闭，另48笔支付/重放；三场混合活动和64/32库存两场64人突发独立对账。突发延迟仅报告，不据瞬时并发推导持续容量。

短自检：加`--smoke --report s19-smoke-recheck.json`，仅120秒/4条支付流程，不能通过完整门禁。独立复核：`python3 scripts/check_journey_gate.py REPORT --output GATE_REPORT`；单元：`python3 -m unittest tests.test_journey_gate`。独立工具从接口样本、原状态计数、固定TTL/工况、支付/资格唯一性和库存明细计算，不信任passed声明。

分钟checkpoint为`build/wsl/s19-progress.json`，不包含密码/令牌；可选另开终端执行`python3 tests/sample_s19_runtime.py`记录只读资源和历史到期/回写采样（其开销与服务共享主机）。异常中断记为未完成；强杀后核对容器实际参数与保留订单，不推造缺失延迟。还原后需等待网关业务健康路由返回200再做冒烟，容器healthy不是所有代理缓存都已更新的证明。

S19完整入口在负载结束后自动调用独立门禁；`bash scripts/test-s19-journeys-wsl.sh --check REPORT`提供离线复核。已有报告、非法报告名、非自有项目/env或不匹配的网关端口在重建之前拒绝；`--smoke`仅短流程自检，不自动当作完整门禁。

## S20 突发连接长尾

工况与冻结判定见[S20计划](S20-TEST-PLAN.md)。在WSL已有自有S7栈执行`bash scripts/test-s20-burst-wsl.sh --label fixed-recheck-64 --stock 64 --workers 32`；每次标签唯一，三轮各64人同步提交，另以`--stock 32`验证售罄竞争，`--workers 8`复核默认线程。测试持有S18/S19共享容量锁，临时记录网关耗时，退出恢复原Nginx配置和线程/任务队列，不删卷、不改TTL。私有会话仅作抢购诊断，不证明登录容量；真实可读验证码/token保持60秒。

独立检查`python3 scripts/check_burst_gate.py tests/reports/wsl/s20-fixed-recheck-64.json`（或入口`--check REPORT`）；每轮重新计算P95≤500ms、核对完整64条关联计时、唯一订单与支付数、零listen队列溢出与库存明细CLEAN。`python3 -m unittest tests.test_burst_gate`使用已冻结真实修复报告，拒绝短测、伪造汇总、非有限耗时、5xx、缺样本、溢出和库存不守恒。原始业务ID/trace保存在忽略的build/wsl checkpoint，公开报告只保留状态/计时。

接入配置改动后运行完整`bash scripts/test-s2.sh`、`bash scripts/test-s4.sh`，先结束构建/故障回归再压测；完成后补跑S19 `--smoke`检查业务旅程。该短测不能替代S17/S19历史30分钟门禁，也不证明公网或多机容量。

## T059 商城闭环验证

`bash scripts/test-s4.sh`包含普通结算、合并金额、原子回滚、同键重放/参数冲突、并发超卖/取消/退款、到期释放、地址越权、手工发货/收货、审计补货和秒杀物流验证。真实浏览器运行 `MALL_ADMIN_PASSWORD=<本机管理员密码> node tests/browser/retail-live.mjs`（先部署本机新版、source scripts/env-wsl.sh）；脚本仅创建独立验收用户/鞋款，结束后下架自有鞋款，保留测试订单审计，不删卷。凭据不要提交或写进报告。三种宽度390/768/1440截图在tests/reports/wsl/retail。

只读核对普通订单金额/状态：工具容器运行`python scripts/reconcile-shop.py`；不宣称渠道账单或全部历史库存守恒已验收。证据见[T059报告](../tests/reports/T059-shop-completion.md)。

### T105 加购→结算→模拟支付浏览器回归

已部署入口上运行

```bash
source scripts/env-wsl.sh
MALL_WEB_ORIGIN=http://127.0.0.1:18080 MALL_UI_USER=<账号> MALL_UI_PASSWORD=<密码> \
  node tests/browser/commerce-cart-pay.mjs
```

脚本用真实 Chromium 走首页渲染、登录、鞋款页选码加购、购物车提交订单、演示收银台模拟支付并确认订单状态为已付款，同时断言无未捕获脚本错误；凭据只从环境变量读取，证据写入`tests/reports/wsl/cart-pay/`（可用`MALL_UI_REPORT`改目录）。它验证的是已部署栈的真实HTTP与页面状态，不替代`test-s4.sh`的事务/超卖/补偿回归，也不证明材料齐全即可忽略迁移。

## T060 微信Native代码验证

`bash scripts/test-wechat-wsl.sh`运行官方SDK临时密钥安全测试和自有MySQL库状态机探针，不连接真实商户，不提供生产测试成功入口。`source scripts/env-wsl.sh && node tests/browser/wechat-ui.mjs`为收银界面夹具，二维码非真实收款码；依赖前述探针生成的build/wsl/t060-test-qr.txt。原商城继续用`bash scripts/test-s4.sh`验证MOCK回归。环境/范围/证据见[T060报告](../tests/reports/T060-wechat-native.md)。

## T063 收货前置与删除

`source scripts/env-wsl.sh && node tests/browser/shipping-delete-live.mjs`对已启动本机商城使用独立新用户：无地址阻止、填写地址、真实秒杀建单、取消、删除、刷新。须有在售且有库存的演示活动；不自动重置库存或创建管理员。原S4入口新增05k/05l，覆盖HTTP无地址不预扣、越权/幂等/SQL快照、消费者补偿、终态删除、支付取消竞争和维护脚本。新增收货准备后的容量尚未复测。见[证据](../tests/reports/T063-shipping-delete.md)。

## 登录恢复浏览器验收

在 WSL 原生 Node 与 Playwright 环境执行，目标为已启动的真实商城。测试使用独立账号，保留测试账号记录。可用 SHOP_BASE_URL 指向隔离测试栈。

```bash
source scripts/env-wsl.sh
node tests/browser/auth-recovery-live.mjs
TEST_AUTH_RECOVERY=1 node tests/browser/shipping-delete-live.mjs
```

第二条浏览器用例需要测试环境有可售的活动和对应尺码。它实际提交秒杀，验证接口受理后撤销测试账号会话，并在浏览器侧注入 401，确认重新登录仍按原请求号查询真实订单，最后取消并隐藏测试订单。

在已启动且有可用活动的隔离商城运行 `source scripts/env-wsl.sh` 后，执行 `SHOP_BASE_URL=http://127.0.0.1:18179 node tests/browser/account-security-live.mjs`。用两份真实会话验证改密和退出所有设备，分别访问 Java 本人资料类接口和 C++ 秒杀验证码接口，确认旧凭据均返回 401。

登录阶段合并验收入口为 `bash scripts/test-account-wsl.sh`。运行配置、端口和隔离说明见[账号安全说明](ACCOUNT-SECURITY.md#隔离验收)。

客服定向验证：WSL Java 21 执行 `mvn -f src/order/pom.xml test`，Node 22.20.0 在隔离的 build/wsl/web 执行 `npm run build`。真实业务验收需检查目录后段 SKU、无匹配、规则引用、确认前无写入及重复确认不累加。

## T073 Python客服

按SUPPORT-AGENT.md安装Linux环境并准备独立support-lab.env，执行`MALL_SUPPORT_PYTHON=/tmp/mall-support-venv/bin/python bash scripts/test-support-wsl.sh`（可换为本机实际venv路径）。包含14项真实框架编排边界测试、Java verify、Vue构建、源码镜像、独立MySQL/Redis/RocketMQ栈、真实DeepSeek工具联调及Chromium界面检查。替身编排单测与真实业务测试分开记录。只操作seckill-mall-support-lab，保留卷；不得改为日常或公网地址。

T079：新增tests/support_reasoning_live.py核对真实DeepSeek的model_plan、model_tool_calls、model_reflection及verified审计。src/support/test_reasoning.py验证只读临时失败重试、次数上限、403禁止重试、非法工具/计划拒绝以及退款多步读取。原始数据与模拟编排测试分别验证，未运行压测或HA演练。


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


2026-11-20 T086（AI，进行中）：已启动本机Docker Desktop，WSL原生Docker连接恢复（Server29.8.2），独立support-lab现有状态卷保留。WSL Java mvn verify退出0，BUILD SUCCESS（1分36秒），证据 tests/reports/wsl/support-production-java.log。完整 scripts/test-support-wsl.sh 仍在执行，日志 tests/reports/wsl/support-production-full.log；其中Python35项通过（36.69秒）。尚未取得完整容器/模型结果，不宣称部署通过。耗时仅上述命令实测，其余未记录。


2026-11-20 T086 真实集成进展：Python/Java/前端与新镜像构建成功，独立网关和客服容器已启动。新增 tests/support_sessions_live.py，WSL退出0：真实网关+Java认证+SQLite验证同用户双会话历史/列表和跨用户404拒绝，证据 tests/reports/wsl/support-session-real.log、support-session-real.txt。真实模型审计脚本改用响应session_id查agent_runs；验收入口补会话测试并重设根目录。

完整验收未通过：首次业务脚本启动出现cwd FileNotFoundError，单独重跑明确出现orjson导入Cannot allocate memory。WSL7.6GB内存、2GB交换空间近满；尝试仅停独立support-lab的seckill/broker/namesrv（保留卷）后WSL出现WSAETIMEDOUT，未取得停止完成与重跑成功证据。没有停止其他项目或日常商城。当前完整真实售后/模型/浏览器链路未完成，不能宣称生产通过。耗时未记录。


2026-11-20 T082 原子备份修订（AI，进行中）：先在目标同目录创建0600临时文件，快照/校验/fsync完成后硬链接发布，拒绝覆盖已有目标；Linux刷目录，失败清理临时文件。修复sqlite连接上下文仅提交却未关闭的资源泄漏（backup与prune显式closing）。新增 src/support/test_storage_atomic.py 验证发布失败无半成品及不覆盖。

补充Windows Python3.14标准库单测2项通过（0.219秒），命令 python -m unittest discover -s src/support -p test_storage_atomic.py -v；不替代WSL验收。WSL探测进程27982已终止并报WSAETIMEDOUT，上一轮进程82844亦确认失败；本轮未再次启动完整业务测试。新原子备份与连接关闭改动尚待WSL验证，不计入历史35项已通过结果。耗时其他未记录。


2026-11-20 T086 恢复：用户明确允许重启WSL/Docker后已完成重启，WSL可用内存约7GB、swap空，Docker29.8.2恢复。最新WSL pytest退出0：37 passed（44.59秒），包含原子备份/失败清理；证据 tests/reports/wsl/support-post-recovery-unit.log，替代此前新增备份仅Windows验证的限制。真实售后/模型/浏览器接续进程仍运行（support-business-recovered.log、support-model-recovered.log、support-browser-recovered.log），未计为通过。仅针对自有support-lab停止暂不使用的seckill/broker/namesrv，卷保留；不以此拓扑验证秒杀。耗时其他未记录。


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


2026-11-20 T083内部指标已随新镜像部署，真实请求日志关联和容器HTTP /metrics采集退出0，证据support-metrics-real.prom，入口tests/support_metrics_live.py；外部平台选择尚未回复，未配置外部告警。T087新增tests/support_sustained_live.py，以60秒到达窗口0.5请求/秒进行真实模型基线，逐请求原子写报告support-sustained-real.json，运行中不计为通过。耗时未记录。

T087持续基线退出0：60秒到达窗口、0.5请求/秒，真实模型30/30成功，P50 3286.99ms、P95 4343.02ms、最大4385.13ms；support-sustained-real.json/log。仅短时低负载基线，不替代50用户持续负载、生产SLA或长时间稳定性。


2026-11-20 T089（AI，进行中）：会话历史游标分页。GET /api/support/sessions/{id}支持before（正整数轮次ID）与limit（1..100默认100），返回turns.id字符串和next_before字符串或null，结果仍按时间正序；认证归属在分页前检查。使用session_id/id索引，按id反向游标读取，避免偏移分页随新消息移动。前端加载更早记录前置拼接，代际检查阻止跨会话响应，历史确认不恢复执行按钮。

WSL pytest43项通过（34.66秒），证据support-history-pages-unit.log，含130轮跨页无重复、游标跨用户404和非法limit。前端构建尚在执行，新接口/UI尚未部署及真实浏览器分页未验收。耗时其他未记录。


2026-11-20 T089真实浏览器分页验收：support/gateway新镜像部署健康，证据support-paging-deploy.log。WSL source scripts/env-wsl.sh 后 node tests/browser/support-history-pages-live.mjs 退出0；真实网关/Java认证/Python SQLite + Chromium验证首100轮、加载早30轮后总130轮、早期记录可见且无重复。截图support-history-pages/mobile.png，日志support-history-pages-real.log。130轮为新建专属测试用户的合成历史，直接参数绑定写入自有support-lab卷，不冒充真实模型对话/持续负载。未修改其他用户记录。任务分页功能验收完成；整体生产目标仍按矩阵未完成。耗时未记录。


2026-11-20 T090（AI，进行中）：活跃状态库权限。首次SQLite写入前使用0600创建并fchmod已有库，默认/data目录0700，设置失败阻止初始化。Docker镜像默认目录亦0700。WSL完整pytest44项退出0（34.65秒），support-permissions-unit.log；新镜像部署健康，真实会话隔离退出0，容器stat验证/data=700 support、/data/support.sqlite=600 support，support-permissions-deploy.log。不等同磁盘加密或数据保留策略完成。

用户明确最终部署到“现有商城云服务器”。后续核对既有云端配置/权限/资源和回滚条件，不新建无关服务或改动其他项目。监控平台选择尚未回复。耗时其他未记录。


2026-11-20 T091（AI，进行中）：现有云服务器只读SSH/容器/资源预检通过，未读取env或修改服务；云端无源码/迁移目录、无Python客服，需核对迁移与镜像发布/回滚。证据 [云端预检](../tests/reports/SUPPORT-cloud-preflight.md)及JSON。耗时未记录。


2026-11-20 T091：云端迁移只读核对001–013匹配，仅缺014；已生成固定镜像候选包与SHA256清单，工具镜像014核验一致。见 [候选包报告](../tests/reports/SUPPORT-release-candidate.md)，未上传/迁移/切流。耗时未记录。


2026-11-20 T091候选组合：固定镜像overlay在独立support-lab config校验及support/gateway无依赖部署健康，真实会话隔离与模型协议通过，support-candidate-verify.log。云端有效Compose只读结构审计通过，TLS挂载保留，后台backend网络存在；云端无客服模型密钥/endpoint配置，已询问配置来源，未传输任何密钥。

候选包正在上传至/opt/seckill-mall/incoming/support-release-20261120私有700暂存目录，不加载镜像/迁移/切流。上传进程92334仍需接续确认和完整SHA256校验，不能据目录存在宣称上传成功。远端没有修改活跃服务。耗时未记录。


2026-11-20 T091：用户明确允许复用本机DeepSeek配置，已通过SSH输入流在云端暂存.env.support（0600），不进入包/日志。候选6项SHA256全部匹配，原配置与MySQL在线备份位于/opt/seckill-mall/backups/support-20261120-205608；gzip完整性验证，未做完整MySQL恢复演练。生成绝对路径挂载覆盖，云端组合Compose config有效、模型配置存在、TLS保留且网关源文件存在。证据SUPPORT-cloud-staging.json、SUPPORT-cloud-candidate-config.json。新镜像正在加载（进程60189），未迁移/切流；旧服务保持运行。耗时未记录。


2026-11-20 T091完整备份恢复通过：云端备份在WSL无网络临时MySQL中恢复，13条迁移核对、014新增表验证成功，退出0（23.94秒）。见 [恢复演练](../tests/reports/SUPPORT-cloud-backup-restore.md)。已加载候选4镜像，发布确认仍待回复，未迁移云端或切流。


2026-11-20 T074/T091：用户授权后已发布客服。首次IP冲突导致网关中断与回退失败，修正support静态.20后新服务健康；014已应用。云端Linux HTTPS功能检查通过，外部本机连接重置尚未验收。完整经过和证据见 [云端发布报告](../tests/reports/SUPPORT-cloud-release.md)。整体生产目标未完成，耗时按报告边界。


2026-11-20 T092外部HTTPS排查（AI，进行中）：本机DNS正确1.12.76.148；curl直连指定IP/域名均TLS reset，TLS1.2也reset；HTTP80正确308；study HTTPS同样reset。云端443监听、TLS配置正常，云端自身HTTPS功能验收成功。12秒仅TCP头部捕获（限定SSH客户端源+443）见SYN/SYNACK/数据标志/RST，不能据此确定中间网络或服务端根因；证据SUPPORT-cloud-external-network.json。已询问用户浏览器结果，不关闭证书校验。

云端50真实模型只读查询进程84854运行中：5专属账号，使用公网TLS域名但客户端位于云端容器，不代替外部浏览器验收；结果尚未完成，不能计通过。无订单/退款/库存变更。耗时未记录。

T087云端50等待者单次突发退出0：50/50真实模型查询无业务错误、0拒绝、随后恢复成功；P50 22705.84ms、P95 40221.26ms、最大41065.53ms，SUPPORT-cloud-fifty.json。云端本机经公网TLS域名，不是外部客户端测试；负载期间support约134.6MiB、order317.1MiB、主机可用约450MiB/swap未使用。没有生产持续负载/SLA承诺；外部TLS问题和告警仍开放。


2026-11-20 T092网络证据：外部测试TCP头部正常客户端TTL117，RST来源标记client但TTL251，服务端TTL63；Nginx同期无握手错误。SUPPORT-cloud-tcp-directions.json只存方向/TTL/flags，不含IP或载荷。此证据提示中间网络注入/不同来源，非确定根因；不据此变更防火墙或关闭TLS。用户浏览器核对仍待回复。

T091回滚保护：远端rollback.images.json与发布前order/gateway镜像ID逐项匹配，SUPPORT-cloud-rollback-check.json。修正本地发布脚本，重复执行不覆盖原回滚镜像引用、不重复添加客服include；仅语法检查通过，未再次执行发布，不将静态检查说成重部署验收。线上保持当前健康版本。耗时未记录。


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

2026-11-21 T095：WSL2 Ubuntu，Python3.12（support-venv），命令 `build/wsl/support-venv/bin/python -m pytest src/support -q` 退出0，49 passed in31.51s；日志tests/reports/wsl/support-aero-memory-unit.log。新增纯槽位防模型覆盖、精确款式/全尺码/无货过滤回归。云端容器经公开HTTPS调用真实DeepSeek，tests/support_aero_memory_live.py三轮通过，到确认不写购物车。发布仅更新support的agent.py/reasoning.py，未重新执行50人容量测试；原容量报告不冒充该补丁实测。

2026-11-21 T096：WSL2 Ubuntu、Node22.20.0、Java21。bash scripts/build-web-wsl.sh完成依赖隔离及构建，最终cp src/web/src到build/wsl/web后npm run build（vue-tsc+Vite）退出0，3.71秒；mvn -B -f src/order/pom.xml -Dmall.build.directory=/mnt/e/c++project/seckill-mall/build/wsl/order-ui verify退出0（52.722秒），见commerce-ui-web.log、commerce-ui-java.log。UI_PHASE=before/candidate/after node tests/browser/commerce-ui-cloud.mjs，最终after退出0；真实公域HTTPS经SSH SOCKS，未关闭TLS验证。覆盖1440/768/390、图片解码、按钮边框及44px触控、横向溢出、数量增减、移除、收银台开关不付款、取消/删除和原账号重复登录。失效通过清除Cookie注入，没有假称实等两小时。组件实际DOM导出在浏览器静态审查，两页均0 FAIL、各1 WARN；布局警告解释见验收报告。

T096源码样式检查：Commerce.vue/ActionIcon.vue lint退出0，0 FAIL/0 WARN。真实订单头部/支付截止两条分隔线遵循交易工作区规则，在源码中明确解释；此为注释调整，不改变已发布样式。

2026-11-25 T097：WSL2 Ubuntu/Python3.12，support-venv执行 `python -m pytest tests/test_knowledge.py -q` 退出0，5 passed in0.61s；覆盖中文与引用、internal/demo双重隔离、重建失败保旧、字面查询防注入、缺失索引不创建。`python3 scripts/knowledge.py build` 退出0，2文档10片段；演示排行查询退出0。证据knowledge-unit.log、knowledge-build.json、knowledge-search-demo.json。技能quick_validate使用WSL虚拟环境验证通过；Windows Python缺少PyYAML，未安装全局依赖。尚未验证Agent集成/模型生成/云端容量。

2026-11-25 T098：WSL support-venv执行pytest tests/test_knowledge.py tests/test_knowledge_pdf.py -q，退出0，6 passed in2.24s。PDF转换/构建/检索均退出0。依赖固定于scripts/requirements-knowledge-pdf.txt；生成入口scripts/build-knowledge-pdf.mjs。见tests/reports/KNOWLEDGE-pdf.md。

2026-11-25 T097：WSL support-venv执行pytest src/support tests/test_knowledge.py tests/test_knowledge_pdf.py -q，60 passed in28.39s，退出0；真实DeepSeek普通账号问答/越权拦截、真实管理员PDF来源、WSL Chromium 390/1440来源与刷新历史通过。云端50请求同时发起一批，50成功0失败，P95 38637.92ms，最大39626.41ms；不是持续负载，详见KNOWLEDGE-agent-acceptance.md。

### 优惠券真实MQ探针（T103）
WSL入口：`python3 scripts/test-coupons-mq.py`。先运行019隔离库迁移测试，并使用WSL Maven test-compile及dependency:copy-dependencies准备build/wsl/order-coupons；C++需在build/wsl/coupons-rocketmq以官方SDK启用构建。脚本复用wechat-demo Broker与support-lab MySQL/Redis网络，创建独立couponmq_ Topic/消费组/缓存前缀和临时容器，不更改旧Topic配置；测试数据保留。结果tests/reports/wsl/coupons-mq.json；失败日志仅在系统私有临时文件，自动清除凭据文件与自建容器。覆盖实际C++ relay和Broker传输、Java发券及ACK丢失重投；不覆盖C++ HTTP鉴权入口、容量或生产HA。

优惠券只读SQL对账：WSL `python3 scripts/audit-coupons.py --database <数据库名>`，异常退出1、SQL失败退出非零；只读一致快照，不自动修复，当前范围不含支付事实、退款及Redis守恒。

优惠券对账负例：WSL `python3 scripts/test-coupon-audit-detection.py`，仅coupon_test隔离库，事务内注入明细实付差额并回滚；随后再次运行只读对账检查恢复。

跨存储优惠券汇总检查：WSL `python3 scripts/audit-coupon-cross-store.py --database <库> --prefix <缓存前缀> --campaign <活动ID>`。仅检查已收敛单活动，变化/在途不判通过；报告明确非原子分布式快照，不作为逐预占校验替代。

跨存储检查已增加逐request终态集合及reservation/user/epoch/state/券ID/失败原因比较，前后Redis请求原文也比较；仅已收敛活动可通过，不输出用户请求明细。

### 演示发券与秒杀续场（T106）

工具容器已内置发券种子与券对账脚本，日常栈执行：

```bash
MALL_SUPPORT_AGENT=1 docker compose -p seckill-mall-stack --env-file deploy/.env.stack \
  -f deploy/compose.yml -f deploy/compose.sentinel.yml -f deploy/compose.support.yml \
  run --rm --no-deps -e MALL_ADMIN_PASSWORD=<当前管理员密码> seed python scripts/seed-coupons-demo.py
```

脚本经真实管理接口建立 3 个模板（新客无门槛20元、满300减50、限时抢券满500减80）、2 个公开领取活动、1 个限时抢券活动与 1 个定向活动，并把定向券发给全部启用账号（每批≤100人，批次ID稳定，可重复执行）。秒杀续场用 `bash scripts/stack.sh renew-demo`（同样需要 `MALL_ADMIN_PASSWORD` 与库内实际密码一致）：它为“在售、有未分配库存且没有未过期活动”的每个商品开一场七天活动，不重置旧账本。

对账入口：`python3 scripts/audit-coupons.py --database seckill_mall --container seckill-mall-stack-mysql-1`；跨存储用 `python3 scripts/audit-coupon-cross-store.py --database seckill_mall --prefix seckill --campaign <FLASH活动ID> --redis-container <当前主节点容器> --mysql-container seckill-mall-stack-mysql-1`，Redis 容器必须是主节点（副本不接受 WAITAOF/EVAL 写入语义）。

优惠券浏览器用户旅程：`source scripts/env-wsl.sh; MALL_WEB_ORIGIN=http://127.0.0.1:18080 node tests/browser/coupons-flow.mjs`，覆盖新用户注册、公开领取、限量抢券（C++ 异步）到账、钱包、建地址、结算用券与券转订单占用。需要栈内已有可领取活动与有库存鞋款。

### 客服知识库与券工具（T107）

```bash
source scripts/env-wsl.sh
MALL_WEB_ORIGIN=http://127.0.0.1:18080 MALL_UI_USER=<管理员> MALL_UI_PASSWORD=<密码> \
  node tests/browser/support-knowledge-coupons.mjs
```

打开真实客服浮窗，先问一条知识库覆盖的问题（断言回答含文档原文与来源引用），再问一条券问题（断言走真实券工具）。前置：support 镜像已包含知识索引并通过 `validate_gate`；证据写入 `tests/reports/wsl/support-chat/`。

只读接口级核对（替代浏览器时）：经网关 `POST /api/support/chat`，请求体 `{"session_id":"<uuid>","messages":[{"role":"user","content":"…"}]}`，响应里 `decision.intent` 为 `knowledge`/`query_coupons`，知识答案带 `citations`，券答案带 `data.items`。知识库没有对应文档时会返回“没有找到可靠的知识依据”，这是拒答而不是故障，不要据此判定客服不可用。

客服券隐私候选镜像检查：WSL `python3 scripts/check-coupon-support-image.py --image <候选tag>`，无网络/业务卷，核对源码哈希和新旧历史脱敏，输出coupons-support-image-check.json；不替代实际服务启动/请求验收。

本机客服备份可指定`--container seckill-mall-stack-support-1 --status-directory <用户可写状态目录>`；云端默认目标和系统状态路径保持不变，普通用户无需提升权限即可使用专属目录。失败阶段STATUS_RECORD表示状态记录失败，不得误报为目录fsync失败。


2026-12-03 T103并发事务子阶段完成：真实隔离MySQL/Redis的24轮MOCK支付/取消同时竞争通过，支付胜10轮、关闭胜14轮；每轮校验订单/券/库存一致、胜方重放事件总数不增加、退款后库存恢复。WSL Maven test-compile及真实checkout探针退出0。证据tests/reports/wsl/coupons-checkout-probe.json的paymentCloseRace与coupons-payment-race.log。仅Servlet控制器与MOCK事务，不包含真实微信关单竞争、HTTP/MQ容量或完整生产验收；T103继续进行中。耗时未记录。


2026-12-03 T103秒杀HTTP用券阶段进行中：新增scripts/test-coupon-seckill-http.py，覆盖真实验证码/凭证、选券前置、C++抢购、异步订单查询、冻结实付、MOCK支付重放及USED校验。WSL实际运行在管理员登录处401；本地env及运行订单容器配置均未能认证，未重置账号、未绕过鉴权，也未执行模板创建或抢购。报告tests/reports/wsl/coupons-seckill-http.json为失败；不能称全链路通过。需提供有效管理员配置后继续。耗时未记录。


2026-12-03 T103管理员登录排查完成：部署文档已有本机当前演示凭据，环境变量仅首次bootstrap不覆盖已改密码。真实登录ADMIN、管理员券列表200、注销200；未重置账户。HTTP秒杀用券脚本增加进程环境覆盖后，真实C++→RocketMQ→Java建单通过，优惠100分、实付99800分，重复MOCK支付及钱包USED通过。证据tests/reports/wsl/coupons-seckill-http.json。仍未覆盖券失败全链路、容量故障、真实资金和完整回退。耗时未记录。


2026-12-03 T103优惠券交互修复：查询只使用已存原requestId，不再为纯查询创建新ID；CLAIM_NOT_FOUND显示中文原因与原请求重试指引，不删除未知请求；卡片显示查询中/结果，到账提供钱包链接并隐藏重试按钮。顶部工具栏和主导航新增领券中心入口，移动操作区换行。WSL类型检查/Vite构建、coupons-ui浏览器回归通过并检查390px截图。Docker原始构建遇镜像源403，改用原本机Nginx镜像加WSL构建静态资源生成镜像，仅重建本机gateway，保留before-coupon-feedback-20261203回退标签；云端未改。证据coupons-feedback-build.log、coupons-feedback-browser.log、coupons-feedback-local-image.log及coupons-ui/result.json。截图中已有原请求的CLAIM_NOT_FOUND可能表示此前未提交成功，不能据页面断言后端丢券。耗时未记录。


2026-12-04 T103云端部署：迁移015–019与匹配order/seckill/relay已发布，数据库备份和旧镜像回退配置保留，未重建MySQL/Redis/support。真实网关公开领券幂等、FLASH经MQ到账、钱包一致、普通结算抵扣100分、重复MOCK支付及退款不返券通过；云端11项SQL对账违规0，mall TLS健康、study200。证据tests/reports/COUPONS-cloud-backend-release.json、COUPONS-cloud-http.json、COUPONS-cloud-audit.json。生产容量、故障恢复、真实支付与完整回退演练仍未完成，T103继续进行中。耗时未记录。


T108：WSL运行`python3 -m unittest discover -s ci -p "test_*.py" -v`，覆盖非法发布包、跨项目镜像、符号链接、数据库漂移及部分更新失败回退。实测11/11，环境与日志见tests/reports/wsl/ci-delivery.log。GitHub还执行商城骨架、客服及隔离S6；各层结果独立报告，单测不能代替实际云发布/回退演练。
