# 完整容器部署

关联 G07/G08、D09、T024。此方案为本机可复现部署，唯一发布端口是 `127.0.0.1:18080`，不是公网生产发布。

## 前置与启动

WSL2 Ubuntu / Linux，Docker Engine 与 Compose v2，Python 3。先确认 `docker info`。必须能下载 Docker 镜像、Ubuntu 签名包、Maven/npm 依赖和已固定 SHA256 的 RocketMQ SDK 源码。默认 Ubuntu 构建源为官方 archive 的 HTTPS 地址，可通过 `--build-arg UBUNTU_MIRROR=...` 改为其他 Ubuntu 镜像；保留包签名与 HTTPS 校验。Ubuntu 基础镜像缺少 CA 时，从固定版本官方 Python 镜像复制公共 CA bundle，再经签名包安装 ca-certificates。

从项目根目录执行：

```bash
python3 scripts/prepare-deploy.py
bash scripts/stack.sh up
bash scripts/stack.sh status
```

`prepare-deploy.py` 生成独立随机密码且保留已有文件。模板为 `deploy/.env.stack.example`，不要直接使用占位密码。`.env.stack` 不纳入 Git 或镜像上下文。改变已初始化数据库密码时，不能只改 env 文件，应先按数据库账户变更流程操作。

访问 <http://localhost:18080>，注册用户、浏览鞋款、参加秒杀并按图片输入验证码；等待真实 MQ 消费得到待支付订单，再使用 MOCK 支付。管理员账号默认`admin`；`MALL_ADMIN_PASSWORD`只用于首次bootstrap，已存在管理员不会因修改env自动改密。本机演示数据库当前管理员密码为`admin`；该弱密码只适合本机演示，生产部署必须使用长随机密码。页面清单只记录逐款抢购意向，不占库存、不支持合并结账。

C++服务从S20起编译`CPPHTTPLIB_LISTEN_BACKLOG=128`，启动日志可核对；这是TCP连接等待队列，与`MALL_HTTP_QUEUE`任务队列独立，仍受内核somaxconn限制。通用worker默认8/任务排队128保持；S7的32线程只用于指定本机容量对照。更新需从源码重建C++镜像后重建seckill容器，保留所有命名卷，不通过放开后端端口或增加无限排队解决长尾。

首次启动依次应用仓库中的 SQL 迁移，健康检查确认数据库、Redis 和订单消费者就绪后启动 C++/Nginx。初始化先创建 NORMAL topic 与消费组，再建立订单消费者。`seed` 仅对空商品库建立四款运动鞋及60个演示尺码SKU（男/中性EU39–46半码、女款EU35–42半码），并为每个SKU单独创建活动；再次执行不会覆盖活动库存和订单，也不会刷新时间。活动过期后通过管理接口创建新场次。若首次种子操作中途失败，已有商品不会自动清空，应检查并手动补齐。

## 服务与存储

| 服务 | 容器端口 | 外部可达 | 数据 |
| --- | --- | --- | --- |
| gateway | 80 | 本机18080 | Vue 静态构建 |
| seckill | 8083 | 否 | Redis Lua；无本地业务持久化 |
| relay | 无监听 | 否 | Redis pending 恢复依据 |
| order | 8082 | 否 | MySQL + Redis |
| mysql | 3306 | 否 | mysql-data 卷 |
| redis | 6379 | 否 | redis-data，AOF always / noeviction |
| namesrv / broker Proxy | 9876 / 10911 / 8081 | 否 | broker-store、broker-logs、namesrv-logs |

`migrate`、`prepare-mq`、`mq-init` 是一次性服务，正常退出0不是故障。C++/Java 以 UID10001 运行。官方 SDK 从源码构建，不复制宿主机二进制或 Windows 缓存；Java 构建运行 Maven verify，前端运行类型检查与生产构建。

## Nginx 与可信代理

`/api/seckill/` 转 C++，其他 `/api/` 转 Java；关闭代理自动重试，交易请求结果未知时查询原 requestId。Nginx 覆盖用户传入的 X-Real-IP/X-Forwarded-For，仅可信的固定 gateway IP 可向后端提供客户端 IP。默认直连后端不会信任转发头。改变子网时需同步 `MALL_SUBNET`、`MALL_GATEWAY_IP` 与 `ORDER_TRUSTED_PROXY_REGEX`，只信任网关单个 IP。

Nginx 使用 Docker DNS 定期解析被重建服务，采用共享 upstream zone；该能力的开源版本边界见 [官方 upstream 文档](https://nginx.org/en/docs/http/ngx_http_upstream_module.html)。当前固定 Nginx1.28.0。API/CAPTCHA no-store，带版本 JS/CSS 长缓存，原图短缓存；CSP、nosniff、referrer 策略与只记录 URI 不记录查询参数的访问日志已配置。HTTP 为本机演示；公网发布另需 TLS、域名、可信入口、备份、密钥轮换和资源预算。

RocketMQ Broker 向 SDK 发布可在 Docker 网络解析的 `broker` 地址，避免把容器的 localhost 当成其他服务地址；官方部署参考见 [RocketMQ Docker 文档](https://rocketmq.apache.org/docs/quickStart/02quickstartWithDocker/)。单 Broker SYNC_FLUSH 不等于 HA。

## 日常操作与排障

```bash
bash scripts/stack.sh logs
bash scripts/stack.sh down
bash scripts/stack.sh up
```

`down` 保留卷，下次 `up` 使用既有数据；不提供默认删卷命令。`up` 不会刷新演示活动时间。迁移历史校验不允许覆盖已执行 SQL，应添加新迁移。宿主端口冲突时改 `MALL_WEB_PORT`；子网冲突时选择空闲私网并同步可信代理配置。若健康检查失败，先检查 `docker compose --env-file deploy/.env.stack -f deploy/compose.yml logs --tail 100`，不要反复清空卷。

### 结构漂移与迁移补齐

`migrate` 是一次性服务，只在 `stack.sh up` 时执行；单独 `docker compose build order gateway` 后重建容器不会重跑迁移，于是出现“代码新、库旧”的结构漂移。此时订单服务写入/读取缺列或缺表会抛 `BadSqlGrammarException`，历史上被统一映射成可重试的 `503 DEPENDENCY_UNAVAILABLE`，页面提示“重新查询”但永远不会成功（T105 事故，见 [报告](../tests/reports/T105-stack-schema-drift.md)）。

更新订单或前端后按下列顺序处理：

```bash
bash scripts/stack.sh migrate   # 只重建工具镜像并补齐增量迁移
bash scripts/stack.sh status    # 确认 migrate 退出0、order 为 healthy
curl -s http://127.0.0.1:18080/health/order
```

启用 Python 客服的栈用 `MALL_SUPPORT_AGENT=1 bash scripts/stack.sh migrate`，与日常 `up` 保持一致；否则 Compose 会提示 support 是无主的孤立容器（只是提示，不会删除）。

`GET /health/ready` 现在检查代码依赖的全部迁移（002、003、011–019）并在 `reason` 返回首个阻塞原因 `MISSING_MIGRATIONS`、`CONSUMER_NOT_STARTED`、`REDIS_AOF_UNSAFE` 等；结构落后不会再显示 healthy。接口层同时区分可重试性：未知路由为 `404 NOT_FOUND`，结构漂移为 `500 SCHEMA_MISMATCH`（均不可重试），仅真实依赖故障保留可重试的 503。新增 `scripts/sql` 迁移时必须把版本追加到 `Workers.REQUIRED_MIGRATIONS`，否则就绪检查不会覆盖它。

### 演示数据：秒杀续场与优惠券发放

工具镜像内置两个可重复执行的运营脚本，写入全部经真实管理接口：

```bash
# 为“在售、有未分配库存且没有未过期活动”的每个商品开七天场次（不重置旧账本）
bash scripts/stack.sh renew-demo
# 建立券模板/公开领取/限时抢券/定向发放活动，并向全部启用账号定向发券（每批≤100人）
MALL_SUPPORT_AGENT=1 docker compose -p seckill-mall-stack --env-file deploy/.env.stack \
  -f deploy/compose.yml -f deploy/compose.sentinel.yml -f deploy/compose.support.yml \
  run --rm --no-deps -e MALL_ADMIN_PASSWORD=<当前管理员密码> seed python scripts/seed-coupons-demo.py
```

两者都按标题/名单幂等：重复执行不会重复开活动或重复发券。`deploy/.env.stack` 里的 `MALL_ADMIN_PASSWORD` 是首次引导用的长随机值，若管理员后来改过密码（本机演示为 `admin`），种子脚本必须用当前密码覆盖，否则登录失败返回 401。限时抢券（FLASH）的领取入口在 C++，必须使用包含 `/api/seckill/coupons/*` 的当前镜像，否则页面会收到 404。

可通过 MALL_STACK_PROJECT / MALL_STACK_ENV 选择独立 Compose 项目和 env。测试专用项目 `seckill-mall-s6` 使用独立卷；所有可见状态以 [PROGRESS](PROGRESS.md) 的实际验收为准。

## WSL 验收入口

```bash
bash scripts/test-s6-wsl.sh
```

该入口拒绝复用已有 S6 测试卷，以保证干净初始化。测试使用真实容器与 MQ，私有夹具仅设置验证码摘要和订单到期时间；报告说明这些操作。测试会重启自己的全部业务容器，保留最终数据用于检查。再次完整验收应先保存并明确处理旧测试环境，不能删除用户业务卷。


C++秒杀服务工作线程和有界队列可通过 `MALL_HTTP_WORKERS`（默认8）与 `MALL_HTTP_QUEUE`（默认128）覆盖。S14在12逻辑CPU本机测试发现48线程是后续诊断候选配置，但订单可查P95仍未达到临时3秒门槛；S16的15 QPS×30分钟测试显示64线程/512排队仍未达到持续容量门禁。不要把本机实验值直接用作生产配置。修改线程数或队列后需用目标拓扑重新跑热点正确性、持续容量和延迟验收。

由旧版ledger迁移到活动待发索引时，relay仅在启动时回填旧格式。单实例升级需先停止旧C++入口写入，再部署新入口/relay，保留Redis、MySQL和MQ卷；不能把“旧生产者继续运行时的混部滚动迁移”视为已验证HA。S3包含现格式在线恢复与旧格式启动回填两个独立回归。

S17已在上述本机预算下用32线程/128排队通过15 QPS×30分钟下单创建专项；配置及源码/镜像依据见[S17验收](../tests/reports/S17-acceptance.md)。通用默认仍8/128，不能将该专项容量推广到生产或混合用户旅程。复现与测试后参数恢复见[测试说明](TESTING.md)。

## T059 普通商城升级

先构建源码工具/订单/网关镜像，执行migrate，再更新order和gateway，保留所有命名卷。新增005/006/007迁移不可跳过；不要修改旧迁移校验和。普通商城入口`/#/shop/cart`、`/#/shop/orders`；已支付秒杀物流`/#/shop/seckill`；管理员发货/补货`/#/shop/admin`。若既有管理员曾改短密码，启动bootstrap仍须保持原合法长配置（它不会改已有账户密码），种子登录使用实际当前密码；不要把生产凭据或个人地址提交Git。实际支付与物流为演示，详见ORDINARY-SHOP.md。

## T060 微信可选配置

默认MOCK不变。真正准备好商户和公网TLS后，使用`MALL_WECHAT_ENV=deploy/.env.wechat bash scripts/stack.sh up`，覆盖层只读挂载私钥/APIv3文件；先执行008/009迁移并升级全部订单实例，不能让旧关单逻辑与真实微信并行写订单。当前本机没有商户资料，未启用此覆盖层，不能接收真实微信回调。字段和验收门禁见[微信接入说明](WECHAT-PAY.md)。

## Redis 主从复制基础配置

仅使用基础 Compose 文件时，启动一个主节点 redis 和一个只读副本 redis-replica。日常项目通过 scripts/stack.sh 默认启用下文 Sentinel 覆盖层。副本使用独立数据卷和 AOF 每秒落盘，通过 backend 网络复制主节点。业务连接地址仍为 redis:6379，预扣、订单、消息中继和对账均以主节点为准。

已有运行栈可单独启动副本：

```bash
docker compose -p seckill-mall-stack --env-file deploy/.env.stack -f deploy/compose.yml up -d --no-deps --wait redis-replica
docker exec seckill-mall-stack-redis-1 redis-cli INFO replication
docker exec seckill-mall-stack-redis-replica-1 redis-cli INFO replication
```

主节点应显示 connected_slaves:1，副本应显示 master_link_status:up 和 master_sync_in_progress:0。此拓扑为同机异步复制，主节点故障时应用仍依赖原地址。自动选主需使用下文 Sentinel 覆盖层。跨机器故障演练仍待验证。

## Sentinel 隔离演练

覆盖层 deploy/compose.sentinel.yml 启动三个可晋升 Redis 节点和三个 Sentinel。C++ 与中继在连接失效后向 Sentinel 重新发现主节点，Java 使用 Lettuce 的 Sentinel 配置。候选节点都以 AOF always 运行，满足商城主节点就绪条件。

在 WSL 从项目根目录启动独立演练。需使用空的演练项目数据卷、独立网段和端口，不能对日常商城执行故障脚本。

```bash
export MALL_SUBNET=172.30.93.0/24 MALL_GATEWAY_IP=172.30.93.250 MALL_WEB_PORT=18993
export ORDER_TRUSTED_PROXY_REGEX='172[.]30[.]93[.]250' MALL_ADMIN_PASSWORD=sentinel-lab-only-test-password
lab=(docker compose -p seckill-mall-sentinel-lab --env-file deploy/.env.stack -f deploy/compose.yml -f deploy/compose.sentinel.yml)
"${lab[@]}" build seckill order gateway migrate
"${lab[@]}" up -d --wait --wait-timeout 240 gateway relay redis-replica-2
"${lab[@]}" run --rm --no-deps seed
set -o pipefail
python3 tests/sentinel_lab.py | tee tests/reports/wsl/sentinel-failover.json
```

此覆盖层的 Redis 固定地址属于 172.30.93.0/24。故障演练强停当前主节点，结束后启动旧节点。Redis 启动脚本查询三个 Sentinel，至少两个返回同一主地址才启动。现有运维脚本中的固定 Redis 地址需要在运维前核对当前主节点。

选主后的全栈冷启动使用以下演练入口。脚本先启动 Sentinel 和上次选出的主节点，再启动其余服务，并通过 Sentinel 执行受控回切。演练使用固定项目名与端口，保留数据卷。

```bash
set -o pipefail
python3 tests/sentinel_coldstart.py | tee tests/reports/wsl/sentinel-coldstart.json
```

手工回切只在演练环境执行，要求三个 Sentinel 的主节点视图一致、两台副本在线。脚本临时排除另一候选副本，选主后恢复原优先级。该脚本不提供生产迁移或隔离旧主节点的机制。

本机反复出现 Sentinel TILT。成功轮仅在三个演练 Sentinel 临时执行 SENTINEL DEBUG TILT-PERIOD 3000，生产默认参数未调整。恢复用时只代表该演练参数下的一次结果。测试先确认预留已复制，再强停主节点，不能据此给出异步复制的数据零丢失承诺。

## 日常商城 Sentinel

默认项目 seckill-mall-stack 通过 scripts/stack.sh 启用一主两从和三个 Sentinel。内网默认网段为 172.30.85.0/24，Redis 数据节点使用 .201、.202、.203，Sentinel 使用 .211、.212、.213。自定义网段时设置对应的 MALL_REDIS_NETWORK_PREFIX 并确保这些地址未占用。

在 WSL 使用 bash scripts/stack.sh status 查看容器。使用 bash scripts/reconcile-stack.sh --strict 执行只读对账，脚本向三个 Sentinel 查询当前主节点，至少两个返回同一地址才执行。冷启动用 bash scripts/stack.sh up，先启动 Sentinel，再启动其报告的主节点，随后启动其余服务。不要用基础 Compose 启动参数覆盖选主后的角色。

2026-11-08 实测保留原 Redis 数据卷，切换前完成快照和对账，切换后订单数与 15 个活动库存账本一致。两台副本均收到探针写入，订单与秒杀就绪、商品接口正常。日常拓扑未执行强停验收。宿主机仍观察到 Sentinel TILT，可能推迟选主，保持默认保护参数。同机拓扑与异步复制的容灾边界见隔离演练。

可选 HTTPS、SMTP 找回、管理员二次验证及微信登录的配置见[账号安全说明](ACCOUNT-SECURITY.md)。本地 Mailpit 和微信授权替身覆盖层只用于验收。

## 云端域名入口（T072）

2026-11-13 在既有 /opt/seckill-mall 部署上接入 https://mall.zofolio.top。云端使用原单节点 Redis，不等同于本机 Sentinel 拓扑。新增 deploy/compose.domain.yml、nginx/domain-tls.conf 和 nginx/domain-http.conf，仅更新 gateway 与 domain-http：

```bash
cd /opt/seckill-mall
docker compose -p seckill-mall-cloud --env-file deploy/.env.stack -f deploy/compose.yml -f deploy/compose.domain.yml up -d --no-build --pull never --no-deps --wait gateway domain-http
```

该覆盖层供现有云端镜像使用；不能用基础 Compose 单独重建网关，否则会移除公网 TLS 配置。正式证书在 /etc/letsencrypt，完整只读挂载以保留符号链接。80 跳转、443 TLS；后端端口不发布。Certbot standalone 续期前停止 domain-http，结束恢复，成功后 nginx 校验及 reload；certbot-renew.timer 已启用。无邮箱注册，需监控续期任务。配置和只读验收边界见 [报告](../tests/reports/DOMAIN-deployment.md)。

## T073 Python客服可选服务

先执行014_support_cases.sql迁移，更新Java和网关源码镜像，再叠加compose.support.yml。常规入口`MALL_SUPPORT_AGENT=1 bash scripts/stack.sh up`；云端应同时保留域名覆盖层。support仅Docker内网监听8090，SQLite保存在独立support-data卷；不对公网发布Python、数据库或Redis端口。客服请求沿用网关Bearer/Cookie与CSRF边界，模型密钥只通过本机env传入。具体流程、限制和验收命令见SUPPORT-AGENT.md。

T079：Python镜像需同时包含agent.py和reasoning.py；compose.support.yml新增只读挂载nginx/support-proxy.conf，客服等待90秒，其他接口保持原代理配置。应同时重建support并重建gateway以应用挂载配置，保留support-data卷。云端仍需单独上线并保留域名TLS覆盖层。

### 升级 support 镜像（知识库 + 券工具）

当前 `Dockerfile.support` 会把知识索引与评测清单打进镜像并在构建期执行 `validate_gate`，因此**重建 support 前必须有 `deploy/knowledge-release/{knowledge.sqlite,knowledge-evaluation.json}`**（该目录gitignore，只在本机保留）。门禁绑定索引/检索引擎/校验器的SHA256与模型名：这三者与发布包不一致时构建会直接失败，需要重新生成索引并重跑220题评测，不能用旧成绩替代。若代码只是新增工具（例如 `query_coupons`、`query_coupon_eligibility`）而知识侧文件未变，直接用既有发布包重建即可。

```bash
docker compose -p seckill-mall-stack --env-file deploy/.env.stack \
  -f deploy/compose.yml -f deploy/compose.sentinel.yml -f deploy/compose.support.yml \
  build support
docker compose -p seckill-mall-stack --env-file deploy/.env.stack \
  -f deploy/compose.yml -f deploy/compose.sentinel.yml -f deploy/compose.support.yml \
  up -d --no-deps support
```

首次启动会把镜像内 `/app/knowledge.sqlite` 发布到 `/data/knowledge/current.sqlite`（软链到 `releases/<sha256>.sqlite`），`support-data` 卷上的对话库 `/data/support.sqlite` 保持不变并在代码内自动升级表结构。建议先在独立卷演练一次再切换。基础镜像固定为 `python:3.12.12-slim-bookworm`（与Dockerfile.tools一致）：本机镜像加速源对浮动 `python:3.12-slim` 常返回EOF，固定补丁版本可直接使用本地层。验证见 [T107报告](../tests/reports/T107-support-upgrade.md)。


2026-11-20 T091（AI，进行中）：现有云服务器只读SSH/容器/资源预检通过，未读取env或修改服务；云端无源码/迁移目录、无Python客服，需核对迁移与镜像发布/回滚。证据 [云端预检](../tests/reports/SUPPORT-cloud-preflight.md)及JSON。耗时未记录。


2026-11-20 T091：云端迁移只读核对001–013匹配，仅缺014；已生成固定镜像候选包与SHA256清单，工具镜像014核验一致。见 [候选包报告](../tests/reports/SUPPORT-release-candidate.md)，未上传/迁移/切流。耗时未记录。


2026-11-20 T091候选组合：固定镜像overlay在独立support-lab config校验及support/gateway无依赖部署健康，真实会话隔离与模型协议通过，support-candidate-verify.log。云端有效Compose只读结构审计通过，TLS挂载保留，后台backend网络存在；云端无客服模型密钥/endpoint配置，已询问配置来源，未传输任何密钥。

候选包正在上传至/opt/seckill-mall/incoming/support-release-20261120私有700暂存目录，不加载镜像/迁移/切流。上传进程92334仍需接续确认和完整SHA256校验，不能据目录存在宣称上传成功。远端没有修改活跃服务。耗时未记录。


2026-11-20 T091：用户明确允许复用本机DeepSeek配置，已通过SSH输入流在云端暂存.env.support（0600），不进入包/日志。候选6项SHA256全部匹配，原配置与MySQL在线备份位于/opt/seckill-mall/backups/support-20261120-205608；gzip完整性验证，未做完整MySQL恢复演练。生成绝对路径挂载覆盖，云端组合Compose config有效、模型配置存在、TLS保留且网关源文件存在。证据SUPPORT-cloud-staging.json、SUPPORT-cloud-candidate-config.json。新镜像正在加载（进程60189），未迁移/切流；旧服务保持运行。耗时未记录。


2026-11-20 T091完整备份恢复通过：云端备份在WSL无网络临时MySQL中恢复，13条迁移核对、014新增表验证成功，退出0（23.94秒）。见 [恢复演练](../tests/reports/SUPPORT-cloud-backup-restore.md)。已加载候选4镜像，发布确认仍待回复，未迁移云端或切流。


2026-11-20 T074/T091：用户授权后已发布客服。首次IP冲突导致网关中断与回退失败，修正support静态.20后新服务健康；014已应用。云端Linux HTTPS功能检查通过，外部本机连接重置尚未验收。完整经过和证据见 [云端发布报告](../tests/reports/SUPPORT-cloud-release.md)。整体生产目标未完成，耗时按报告边界。


2026-11-20 T092网络证据：外部测试TCP头部正常客户端TTL117，RST来源标记client但TTL251，服务端TTL63；Nginx同期无握手错误。SUPPORT-cloud-tcp-directions.json只存方向/TTL/flags，不含IP或载荷。此证据提示中间网络注入/不同来源，非确定根因；不据此变更防火墙或关闭TLS。用户浏览器核对仍待回复。

T091回滚保护：远端rollback.images.json与发布前order/gateway镜像ID逐项匹配，SUPPORT-cloud-rollback-check.json。修正本地发布脚本，重复执行不覆盖原回滚镜像引用、不重复添加客服include；仅语法检查通过，未再次执行发布，不将静态检查说成重部署验收。线上保持当前健康版本。耗时未记录。


2026-11-20 T083云端巡检（AI，进行中）：新增scripts/support-health-probe.py与systemd service/timer，云端部署到/usr/local/libexec/seckill-mall（脚本无密钥），DynamicUser/私有状态目录/只读系统保护/64MiB限制。约30秒检查内网ready/metrics，未就绪、无模型、指标异常或区间5xx增量>=3记录结构化异常；不读取聊天正文，不通知外部。

WSL tests/test_support_probe.py 单测退出0；云端systemd-analyze verify通过，timer active、service Result=success，journal健康。手工负向不可达地址报告PROBE_UNAVAILABLE，真实服务未中断。证据SUPPORT-cloud-probe.json。当前不覆盖HTTP200业务error、外部TLS探针、历史保留/异地备份和人工告警送达；不能称完整告警验收完成。用户监控平台选择仍待回复。耗时未记录。


2026-11-20 T083补丁线上核对：support当前镜像99c142a01160健康、巡检timer active/service success；业务失败指标已部署，真实模型+指标存在性复验通过，SUPPORT-cloud-business-metrics-release.json与smoke.json。更新前状态快照保留，order/gateway未重建。

T092：用户明确两个站点浏览器均正常。WSL Chromium通过SSH SOCKS在真实HTTPS域名验收：保持证书校验、Cookie HttpOnly/Secure/Strict、登录JSON无Bearer、模型查询与刷新历史通过，support-cloud-cookie/result.json及log。临时SSH私钥Linux权限副本已在finally清理，不输出或存入报告。直连测试网络reset仍有诊断证据，不再视为全局站点不可用。

T093：用户明确聊天正文保留30天、告警走企业微信/飞书（具体类型待答）。已部署30天活跃turns小时清理timer，分批1000最多100批，未完成积压下次处理；确认/幂等/工单不删除。WSL边界和EXECUTING保留测试通过，support-retention-unit.log；云端timer active、service success，SUPPORT-cloud-retention.json。备份历史正文仍可能保留，备份生命周期/异地加密另待定义。机器人地址未配置，未向外发送消息。耗时未记录。


2026-11-20 T094：用户已选企业微信，并表示会把已有Webhook填入服务器私有文件。/opt/seckill-mall/deploy/.support-alert.json已创建0600占位，未覆盖已有配置。巡检已通过LoadCredential安全加载，support_alerts.py随probe部署；健康/探测不可用均进入可持久化通知状态机，发送失败单独反映，不输出地址/密钥。WSL专项5项通过（0.99秒），support-notification-integration-unit.log。云端timer active/service success；仅检查配置布尔值，Webhook当前仍空（SUPPORT-cloud-notification-config.json），因此没有发送消息、真实告警/恢复送达仍未验收。原巡检继续工作。耗时未记录。


2026-11-21 T094完成：安全检查企业微信私有配置已填、0600；真实发送两条标明演练的消息，平台均返回errcode=0，重复请求COOLDOWN、恢复RECOVERY_SENT，证据SUPPORT-wecom-live.json。正式systemd巡检读取凭据运行success，healthy=true、notification=NO_CHANGE；order/support/gateway healthy。无真实故障注入、无密钥输出，不声称人工已读。本轮目标按当前约定基线完成，决策和边界见SUPPORT-production-audit.md。耗时未记录。

2026-11-21 T096：scripts/release-commerce-ui.py为本次小范围修复发布入口，基于运行中的固定镜像，只替换Retail.class与前端静态资源；JAR其余条目校验相同。发布前MySQL一致性备份0600，保留原镜像及卷，失败恢复旧引用。账号不能随发布清空；生产命名卷seckill-mall-cloud_mysql-data /var/lib/mysql。记录见COMMERCE-ui-release.json。不得用docker compose down -v或更换Compose项目名迁移生产。

2026-11-25 T097：Dockerfile.support包含knowledge_runtime、knowledge_index和默认知识索引；MALL_KNOWLEDGE_INDEX=/app/knowledge.sqlite，readiness校验可读。此次scripts/release-knowledge-agent.py使用PDF实际提取合并索引，只重建support，不重建order/gateway，不做SQL迁移，保留旧引用和状态备份，健康失败回退。准确镜像及哈希见tests/reports/KNOWLEDGE-agent-release.json。

2026-12-02 T104：本机18080曾运行旧网关/订单镜像，导致客服商品卡无图、旧前端直连加购被订单`mode`校验拒绝。已用本地基座替换当前订单JAR与Lua、标记含`product-picture`/`cart_choice`的前端镜像，并用`compose.yml + compose.sentinel.yml + compose.support.yml`重建support/order/gateway；未执行`down -v`，保留`pre-cart-fix`/`pre-chat-fix`回退标签。当前Docker Registry镜像403/EOF，无法全量重建基础镜像，后续全量`stack.sh up`需先恢复Registry，或继续用`--no-build`的已构建镜像。验证见[报告](../tests/reports/SUPPORT-local-cart-image-fix.md)。
