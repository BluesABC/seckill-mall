## 2026-12-02：T104 本机客服商品图与加购恢复

- 复现并确认本机18080仍运行旧镜像：网关前端不含`product-picture`/`cart_choice`，商品卡无图；订单`Retail.putCart`无条件要求`mode`，旧前端`{skuId,quantity}`直连加购返回400；主栈未启用`compose.support.yml`，没有Python Agent确认加购流程。
- 在WSL离线构建当前订单JAR并验证`putCart`先判断`mode`；以旧订单镜像为基座替换JAR和当前`src/seckill/lua`（含`coupon_result.lua`），生成新`seckill-mall-order:local`。将含图片/确认加购的`seckill-mall-gateway:chat-ui`标记为`seckill-mall-web:local`，保留`pre-cart-fix`/`pre-chat-fix`回退标签。
- 用`compose.yml + compose.sentinel.yml + compose.support.yml`重建support/order/gateway；未执行`down -v`，未改MySQL/Redis/support卷。`mvn -o -B verify` 27/27通过。
- 接口验证：无`mode`的购物车PUT返回200，客服商品项均含`imageUrl`，`cart_choice`返回确认串，确认后`已加入购物车。`且购物车可查。真实Edge浏览器验证商品卡图片解码、点击确认加购、购物车行图片解码，页面无异常；截图与JSON见[T104报告](../tests/reports/SUPPORT-local-cart-image-fix.md)。
- 边界：仅本机；云端未改。Docker Registry镜像返回403/EOF，无法全量重建基础镜像，本次使用本地基座补丁；后续`stack.sh up`全量构建仍需可用Registry或`--no-build`。Maven构建36.8秒、verify 43.6秒，其余未单独计时。

## 2026-10-19：T056修复GitHub商城展示图片

- 实际查看README旧截图，确认跑者与商品图在PNG本身中缺失；换为已查看、主视觉及两排鞋图完整的desktop-home.png，未覆盖历史验收图片。
- 响应式截图等待业务商品卡出现，并等待懒加载、完整图片解码、字体及绘制；新增静态资源定向回归，WSL原生Chromium4/4通过，404会明确拒绝截图。
- 仅发布本任务README/截图脚本/定向证据；既有未提交注释、S20、OpenAPI和图片调整保留。开发耗时未单独计时；不将静态夹具当作真实交易验收。

## 2026-10-19：T055源码注释与阅读导航

- 完成132个自有文件的242处注释：C++资源/线程/未知结果边界，Java事务/锁顺序/ACK/outbox，Lua参数/单位/返回状态，前端原请求恢复/过期响应/真实尺码及焦点管理；补充运行与测试入口职责说明。
- 新增`docs/CODE-READING.md`，按实际调用链提供模块入口、概念表、设计原因与统一注释格式；README直达，AGENTS记录后续维护约定。历史校验和SQL不插入注释。
- WSL C++编译与CTest3/3、Java验证/健康测试1/1、前端类型检查/构建、21项工具单元通过；132文件逆向移除注释后内容一致，39份Python AST、7份Lua词元/语法及23份Bash语法通过。真实业务故障/容量压测未重跑，S20仍待独立收尾。
- 既有未提交代码、文档和图片变动保留；本轮只以开工快照判断代码等价，不覆盖回Git HEAD。开发耗时未单独计时，构建与测试耗时见本机日志。

## 2026-10-19：项目说明文档同步 S17–S19

- 按 PROGRESS/BUGS/TODO 与提交 f75c019、009780d 及工作区 S20 在做的内容，更新 `docs/GUIDE.md`：实现过程补 S17 容量修复（读放大/空闲连接/冗余往返/outbox 独立调度）、S18 独立容量门禁、S19 混合旅程与突发；超时关闭与 Workers 描述改为双单线程调度器；C++ `serve()` 补编译期 listen backlog 128 与每响应关闭后端连接；测试入口补 S18/S19/S20 门禁脚本；边界章节将"容量门禁未通过"改写为"本机专项门禁已通过、生产容量未证明"，并登记 PERF-002（64 人突发长尾，T053/S20 进行中）与 T054 TLS 待办。
- 只读文档同步，未改动代码、配置或契约；S20 未验收内容均标注"进行中"。

## 2026-10-17：S19混合旅程与自然关闭/突发验收

- 27,000次背景读/30分钟+64条完整旅程；48笔模拟支付、16笔自然15分钟关闭；buy P95 69ms、订单可查P95 318ms；64人突发库存64/32分别64/32订单、后者32次售罄，五场只读对账CLEAN。分接口统计真实登录、验证码签发/兑换、buy、状态查询、MOCK支付与重放，保持60秒证明、900000ms待支付和原认证限流。
- 64请求唯一建单/48支付记录/16自然关闭，另64+32突发订单均支付；保留历史数据，只读采样和五场对账，未清库或修改过期时间。
- WSL工具6个测试方法、独立完整门禁、文档契约和skill校验通过；短自检单列，不作容量证明。结束恢复8/128并复核健康。
- 开发与排障耗时未单独计时；真实发流窗口及采样时间见报告。下一步T053复核突发长尾，T054再做TLS隔离部署。

## 2026-10-17：完成S17持续容量修复与S18自动门禁

- 接续发现上轮第6分钟后环境中断，未留下完整逐请求证据，明确记为未完成；保留6,197笔订单并由正常流程关闭回补，无删卷/库存覆盖。恢复Docker/WSL后重启完整长测。
- 真实复验：27,000/27,000 HTTP202、5xx 0、接口P95 159ms、订单可查P95 1188ms/P99 1322ms；27,000笔持久订单，响应收齐后27.4秒内outbox排空且库存CLEAN；完整30分钟原始报告及独立门禁通过，S17/S18验收报告已冻结。
- S18补充库存明细守恒拒绝回归，7个门禁测试方法及语法/skill/历史失败拒绝检查通过。下阶段T052混合旅程待办；未声称生产就绪。
- 恢复S7默认8/128与15分钟待支付后，真实分段追踪通过、64瞬时并发64订单且CLEAN；HTTP P95约1.32秒，属于正确性冒烟，不声称默认线程满足持续容量门禁。
- 耗时：长测实测时长见报告，开发及排障未单独计时。

## 2026-10-16：T050持续容量根因修复 / T051自动门禁（进行中）

- 对照57,761字段历史活动：20次info查询期间Redis输出约143MB；固定元数据读取后约5KB。修复同步HTTP后端空闲连接占用；减少新预扣、Java凭据和outbox派发中的冗余往返。
- 早期修复后短测900/900、0个5xx，接口P95 291ms、订单可查P95 1.296秒；持续诊断13分钟保持HTTP无错误，但outbox净增长八千余条，主动停止该轮，不标为完整长测通过。
- 将outbox与过期关闭/恢复扫描隔离调度，历史过期订单及中止活动12,933笔订单对应outbox由后台自然排空，保留原数据；新增InnoDB真实锁等待隔离回归。
- S2 27/27通过；S4新锁等待用例通过，但旧DLQ恢复测试“两次扫描必达”假设因活动数增多而失败，已改为60秒窗口内真实恢复、保持库存仅回补一次。完整S4/S3回归与最终30分钟验收正在执行。
- 自动门禁6个单测通过，skill-creator的WSL验证通过。后续补齐完整负载数据、生产边界及最终提交记录；耗时未单独计时。

## 2026-10-16：项目实现说明文档（GUIDE）

- 新增`docs/GUIDE.md`：面向开发者的讲解性说明，覆盖商城功能清单、架构/端口/数据流、S0–S16实现过程、用户与系统端到端流程（含时序图）、前端页面实现（自实现hash路由、全局状态与localStorage分区、组件分工、抢购与轮询交互）、接口实现（Nginx分流、统一鉴权/错误/幂等约定、C++与Java逐接口处理步骤）、防超卖五层防线（Lua原子预扣检查顺序、一人一单、MySQL条件更新与锁顺序、全链路幂等、回补护栏与对账）、消息契约与双状态机、Redis Key与MySQL表、各模块函数/类清单、故障处理表、部署与WSL测试入口、当前容量门禁等边界。
- 仅新增阅读型文档并加入`docs/README.md`导航，未改动代码、接口契约与架构约束；内容依据现有代码与已验收文档汇总。

## 2026-10-14：S14 C++工作线程容量诊断

- 完整Compose将C++ HTTP工作线程参数化，默认保持8；新增WSL扫描入口，按8/16/24/32/48/64线程各进行三轮64并发热点交易。每轮检查实际容器线程配置，时钟偏差校准订单延迟，退出时恢复默认值。
- 18轮真实HTTP/Redis/RocketMQ/Java/MySQL测试均受理并持久化64笔订单，只读库存对账CLEAN。入口P95随线程数增加改善；订单可查P95在32/48/64线程中位数4.272/3.155/3.525秒，仍高于临时3秒目标。
- 未运行15 QPS×30分钟持续压测；短突发QPS不视为容量。通用默认保留8，48只作为本机下轮候选。下一步T048对异步订单路径分段观测并复测。

# 每日工作日志

## 2026-10-15：T048 / S16异步订单持续容量诊断

- 增加reservation级relay发布、Broker等待、consumer接收、MySQL提交/失败耗时；阶段分析区分首次观测与MQ重投递日志。
- Relay稳态扫描从活动全账本HSCAN改为活动pending-ledger集合+每活动pending reservation集合；Lua预扣/确认/释放维护索引，并为旧账本做一次回填。对账增加活动范围过滤，避免历史活动淹没当轮结果。
- Java订单消费者取消只读路径上不必要的库存`FOR UPDATE`，首次不存在reservation不再取RR gap lock；最终库存条件更新仍为事务串行点。
- 15 QPS×60秒WSL验证900/900受理并持久化、5xx为0、P95 1.913秒/P99 2.892秒、库存对账CLEAN。目标15 QPS×30分钟提交27,000次，最终21,509条请求/订单、outbox均PUBLISHED、pendingCount为0且对账CLEAN；订单日志可见MySQL `CannotAcquireLockException`及后续MQ重投递。
- 长测持续容量门禁失败（可确认的持久订单仅占计划提交约79.7%）。旧脚本在等待outbox/对账收敛超过600秒后退出，丢失了进程内HTTP响应与延迟分布，故HTTP受理率、5xx和端到端分位标记未知。已令后续脚本在异步清理前原子checkpoint逐请求结果。
- WSL `test-s2.sh` 24/24、`test-s4.sh` 23/23、T048阶段分析单测通过。下一步T050补MySQL锁/死锁与consumer在途证据，实施可回滚瓶颈优化，再复跑持续门禁；当前不宣称容量合格。

## 2026-10-15：T050定向复测与容量门禁判定

- 修正Java消费事务锁顺序，先做条件库存扣减再插入带外键的请求行，避免外键共享锁升级导致同一热点库存行互相等待；更新RocketMQ消费者与订单写入代码。
- Relay空闲轮询调为100ms；完整Compose增加`MALL_HTTP_QUEUE`参数，便于受控诊断线程/队列配置。
- WSL S4 23/23和S2 24/24通过；T048阶段分析单测通过。32/128、64/512两组15 QPS×30分钟长测仍失败；64/512短测900/900成功。压测超时后恢复器保留客户端、订单和阶段证据，确认HTTP错误不能推导服务端未创建订单。
- 两轮长测最终数据库订单分别20,499和19,250；最终一致性收敛，但outbox均超过600秒清理等待期限。容量门禁未通过，T050保留待办，需进一步测量数据库锁和消费者/relay吞吐，暂不宣称修复完成。

## 2026-10-14：T049 运动鞋多尺码SKU

- 新增管理员按款式增加EU尺码SKU的事务接口；重复尺码检查与未分配属性调整均在父款锁下序列化。每码有独立未分配库存，可单独创建活动。
- 管理后台增加尺码创建表单及每码库存/尺码列表；商品详情仅展示API提供的真实SKU，首页款式与活动场次按款式去重。隔离S5展厅和空目录种子支持男/中性EU39–46、女款EU35–42半码段。
- 初次验收发现整码被序列化为`39.0`且浏览器选择器同名歧义，已分别规范整码字符串并把浏览器选择器限制在对应表单。

## 2026-10-15：T049 多尺码 SKU 阶段验收

- WSL S4真实HTTP/C++/RocketMQ/Java/MySQL/Redis回归23/23通过，包含同款重复尺码冲突、权限拒绝、SKU属性继承、独立库存；将测试停止等待调整为35秒并把关闭检查放在所有重启/分页用例之后，匹配消费者20秒关闭宽限。
- WSL S5构建后运行真实Chromium 17/17：40码/42码可按实际SKU选购，后台新建40.5码、独立库存和活动成功；2笔真实订单唯一，MOCK支付1笔，PAID/CLOSED各1，库存守恒。
- WSL S6从源码构建并启动全栈10/10，4款鞋种子为60个SKU和60场独立活动；重复种子、真实下单/幂等、支付/关闭/补偿、重启持久化和桌面/手机生产页面通过。验收演示站运行于`http://localhost:18100/`，独立卷保留，不接触日常商城卷。

## 2026-10-14：S11 恢复诊断与 S12 非视觉验证码

- S11真实重放订单服务`stop -t 1`故障：Proxy 30秒清理参数三轮72.145–73.555秒，未改善历史约72.79秒基线，撤回。默认设置回归69.985、75.103、73.340、76.033秒，四次受理请求最终PENDING_PAYMENT且只读库存对账CLEAN；新增V015/ADR-021，S4-005仍开放。
- S12 C++秒杀接口增加`mode=accessible`随机加法题，答案仍仅摘要存Redis；Vue对话框增加模式切换、aria-live题面及数字答案输入。API/架构/Skill和测试同步。
- WSL Ubuntu 24.04.4 / Python3.12：`bash scripts/test-s2.sh` 24/24、CTest3/3通过，真实文字题错误答案拒绝、正确答案发放一次性凭证、响应不泄漏答案；`bash scripts/build-web-wsl.sh`初次暴露事件处理器类型错误，修正后生产构建通过（Vue 3/Vite 7）。`bash scripts/test-s5-wsl.sh`最终退出0，Chromium17/17；文字题第二笔真实订单经RocketMQ→MySQL创建并关闭，SQL守恒通过，V016完成。
- Docker Desktop仅启动项目专属S7 Broker和本项目S1集成依赖；未删除或重置项目卷。DrvFs时钟偏差在CMake提示中出现，编译与测试均返回0。

## 2026-10-14：S13 RocketMQ 强制终止恢复修复

- 通过RocketMQ 5.3.2 Proxy和Java 5.2.2 PushConsumer字节码/源码定位：`channelExpiredTimeout`通道成员实验45000毫秒对72.855/73.593/73.886秒没有改善；真实消息接收启用autoRenew，Proxy默认`defaultInvisibleTimeMills=60000`更符合被取消流与约70秒延迟。
- 将`deploy/rocketmq/rmq-proxy.json`配置为`defaultInvisibleTimeMills:30000`，同时挂载到MQ开发Compose与完整服务Compose。仅强制重建自有S7 Broker，保留卷数据。
- WSL基线74.321秒；新参数三轮8.539/50.979/52.755秒，真实新订单均可查且只读库存对账CLEAN 3/3。首轮在Broker重建后较快，稳定比较采用后两轮约51–53秒，较基线缩短约30%。V017已通过；不承诺生产SLA。

## 2026-10-14：S10 静态商品图优化

- 对照线上引用盘点发现运动主视觉与3款鞋图均为约1.9–2.4MB PNG，旧家居图仍处于Vite `public`发布目录。原始原创PNG与提示记录归档至`src/web/assets-source/`；线上只保留WebP主视觉/鞋图。
- 新增Pillow 11.3.0固定版本的可重复转换和WSL预算脚本，quality82、method6、源图尺寸不变。四张线上资源由8,493,658 B降至433,276 B，缩减94.9%；旧家居文件不再进入发布包。
- 更新后端种子、API示例、管理默认图片与WSL浏览器夹具；首屏主图优先并异步解码，商品卡与次要详情图懒加载。真实浏览器增加WebP MIME与单图<500KB检查。
- `bash scripts/test-s10-assets-wsl.sh`在Ubuntu24.04/WSL2退出0；`bash scripts/test-s5-wsl.sh`中Java21 verify、Vue生产构建、浏览器17/17、真实RocketMQ订单/支付/关闭与SQL库存守恒全部通过，完整日志和V014验收报告已保存。
- 阶段耗时未记录；没有测公网CDN/带宽。图片源图保留，可从WSL脚本再生成发布WebP。

## 2026-10-14：S8 RocketMQ消费者优雅恢复

- 接续S7已知P1，独立S7栈两次对照发现：优雅与1秒硬停此前都约74–76秒，订单容器6–8秒启动即健康，但Consumer回调直到约74秒才到；Java层面的DB事务不是主要等待点。关闭日志明确提示PushConsumer `close()` 五秒等待超时。
- 将consumer close等待改为20秒，仍低于order容器30秒stop grace。重新构建Java镜像，并执行三轮真实“SIGTERM停订单服务→C++接受预扣→RocketMQ积压→Java重启消费→MySQL查单”检查：停机13.144/14.660/15.133秒；订单可查10.970/12.212/14.510秒；无关闭超时，3/3只读库存对账CLEAN。
- 新增WSL入口`test-s8-wsl.sh`与V012报告；S7原故障套件的1秒强杀基线约75.945秒仍保留，文档区分优雅部署和强制终止。生产HA/恢复SLA仍未验证。
- 阶段耗时未统一计时；本轮使用隔离的S7 MySQL/Redis/MQ，不停止日常商城依赖。

## 2026-10-14：S7 验证收尾

- 按用户已选的12逻辑CPU/约8GB Docker本机预算完成只读库存对账、Redis旧连接恢复、单组件故障、RocketMQ真实重试/DLQ/终止栅栏与原始事件重放。故障检查10项，故障与DLQ因保留测试卷分开执行；报告区分入口受理、持久化和恢复等待。
- WSL短负载：pendingSend128背压、C++进程重启、4/16/64并发热点双轮、热点售罄、多活动、20r/s十秒、MySQL停机后收敛、Nginx40r/s限流，共13容量/恢复/限流结果；订单976/976落库，热点售罄只接受库存数，最终只读对账CLEAN。Nginx探针保留生产`limit_req`指令，以静态响应隔离后端，200次为91×200与109×429。
- Redis真实重启暴露C++旧socket，改为仅读PING安全重试一次，不重试写命令。最终S2真实HTTP/Redis23/23、CTest3/3和S1真实MySQL/Redis28/28、AOF SIGKILL恢复退出0。WSL DrvFs出现亚秒级时钟偏差警告，测试通过。
- 完成`OPERATIONS.md`、`BENCHMARK.md`、`DEMO.md`与V011报告/原始JSON。容量只代表共享WSL单机短基线；热点64并发订单P95约14.5–15.9秒，消费者重启约75.945秒，生产目标/HA/恢复SLA未验证。全新卷聚合S7脚本本轮未退出0，保留各自成功的测试证据并如实记录限制。
- 阶段耗时未统一计时；用户已授权项目公开仓库，推送前将检查密钥、差异与文件范围。

## 2026-10-13：S4 Java业务

- 执行者AI，阶段总耗时未统一计时。实现Spring JDBC事务订单、Redis登录会话、用户/商品/活动管理、MOCK支付、超时关闭、持久outbox/Lua回补和超龄在途恢复。新002迁移与001历史哈希隔离。
- 首轮Java构建通过；登录发现Lettuce默认回复类型不支持WAITAOF数组，改显式ArrayOutput；独立测试Topic发现C++relay写死默认Topic并修复配置传递。
- 私有真实依赖测试覆盖完整HTTP链路、重复/越权、支付关闭竞争、Redis镜像失败/重启、MySQL停机到DLQ/终止回补。20项整套曾通过；最终新增限流和SIGTERM，发现一次重启后消费观测45秒超时，改为120秒可观测等待且无论断言结果都清理终态注入。定向重启/恢复/退出3项通过，重放观测0.239秒；最终整套与S3/S2/S1回归进行中。
- JVM关闭SDK会等待在途Receive RPC，关闭钩子有界等待，已观测SIGTERM无需SIGKILL退出。修正S1迁移测试仅修改001记录，并更新新增表计数。
- 同步API、架构、ADR-012、运行/环境/WSL入口和项目skill实施参考；S5精品商城方向保持已确认，性能/HA与完整对账留S7。
- 最终：明确4消费线程、SDK缓存控制阈值256条/4MiB、JDBC池12连接后22/22再次通过，264.981秒、退出0；S3 6/6、S2 23/23、S1 28/28与AOF恢复回归通过。SIGTERM未强制SIGKILL；最终重启投递85.446秒作为已知限制登记S7。S4完成，下一阶段S5。

## 2026-10-13：S3收尾（承接10月12日）

- 执行者AI；阶段总耗时未统一计时，六项MQ测试首轮完整通过耗时199秒，依赖安装/编译另计。
- 实现Broker/Proxy、固定SDK、C++生产者/持续relay、JavaSimple/Push适配和测试；订单事务留在S4。
- 排查修复新卷权限、路由注册延迟、接收窗口/超时、SDK离线初始化；验证send确认后崩溃的稳定eventId、Broker恢复与Push死信。无ACK探针修正为只保留目标夹具。
- 前端用户选择简约精品商城，写入FRONTEND-DIRECTION和项目skill，S5按此实现。
- 收尾重跑时Docker Desktop已停止；重新启动本机引擎恢复WSL集成后继续测试，未改用Windows工具冒充Linux结果。证据与阶段状态见V006/PROGRESS。
- 环境排查：Windows Update于10:58启动WSL3.0.3安装，2902/1603失败并导致服务缺失。两次微软签名包修复均返回1603/安装源问题，不能标为修复成功；11:18另一轮3.0.3安装记录退出0、WslService恢复，WSL内核6.18.54/Docker29.8.2可用，重新启动完整MQ及S2/S1回归。未卸载发行版/删除数据卷/自动重启Windows。
- 最终结果：更新后的WSL完整S3六项197.811秒、S2 HTTP23项、S1引擎28项与AOF崩溃恢复均通过、脚本退出0；S3完成，下一阶段S4。原始失败与中断证据保留在报告目录。

## 2026-10-12

| 项目 | 记录 |
| --- | --- |
| 执行者 | AI |
| 工作 | 建立独立项目；迁移项目 skill 和需求参考；按用户结构建立目录；补齐九份文档与项目约定 |
| 耗时 | 未记录 |
| 遇到的问题 | 原商城入口位于父工作区，可能作用于其他独立 C++ 项目；源码尚不存在，不能提供已验证启动命令 |
| 解决 | 将 skill 与 AGENTS.md 限定到商城目录；删除此前创建的父入口；文档明确标记草案、未实现与未实测 |
| 验证 | 见 PROGRESS 的 V001 与 tests/reports/project-initialization.md |
| 后续 | 评估 MQ/网络组件并冻结核心契约；实际阶段状态见 PROGRESS |

### S0实施与验收

- 执行者：AI；耗时：未统一计时，Maven首次构建工具输出约1分14秒。
- 完成：只读评估候选组件；建立C++/Java/Vue骨架；冻结核心API、库存/资格/消息与恢复协议；提交SQL/Lua/基础设施Compose及检查脚本；同步阶段和任务。
- 问题：Docker CLI可用但引擎未启动；本机没有Maven命令；父MQ缺少许可文件且文档确认语义不一致。
- 处理：S0不依赖容器业务运行；下载SHA512校验的Maven到忽略目录；不复制父组件，以独立MQ实现为基线。
- 验证：C++ CTest3/3、Java健康测试与实JAR冒烟、Vue类型/生产构建、事件schema正反例、SQL解析、Lua语法、Compose解析通过。完整证据见V002。
- 边界：SQL/Lua未跑真实引擎；未做HTTP秒杀、订单消费、支付、故障或容量验收。S0结束，下一步S1。

### WSL测试要求更新

- 执行者AI，耗时未记录；更新skill、WSL参考与项目约定，新增Bash统一入口和环境说明，修正Python wheel与构建/报告跨平台隔离。
- WSL C++3/3实跑通过；全套入口发现LinuxJava/Maven/Node缺失，拒绝Windows npm/docker路径，未跳过后报成功。证据V003。
- RocketMQ核对：官方有C++/Java客户端、延迟与事务消息；当前问询不作切换授权，保留原C++MQ决策。未修改系统包或安装全套WSL工具链。

### S1数据与缓存阶段

- 用户明确先用RocketMQ，已更新skill/ADR/架构/阶段职责，保留SDK中立消息适配接口，自研协议延期。
- 实施：启动Docker Desktop Linux引擎；WSL安装Pythonvenv/pip、OpenJDK21、Maven，项目内下载SHA256校验的Node22.20；独立Compose Redis7.2.11/MySQL8.4.11及开发端口。
- 数据：schema哈希迁移、事务种子/库存划拨、READY首次预热；五个Lua脚本完成预扣、状态镜像和双层去重回补；专用数据库/Key前缀集成测试。
- 问题/处理：首次镜像EOF重试；Ubuntu包源下载较慢；首轮27项中FK锁升级死锁与迁移测试隔离错误已修复，重跑27/27通过。
- 验证：S1最终28项（增加首次预热拒绝ACTIVE/部分库存保护）、单Redis SIGKILL+AOF恢复；WSL C++/Java/Vue/契约/Compose完整骨架回归退出0。
- 耗时：未统一计时；WSL Maven首次工具输出约3分10秒，安装/下载耗时另计未统计。
- 保留：商城专用数据库/缓存容器与演示数据运行中，无Java冒烟进程；下一阶段S2。详见V004，不宣称MQ或完整业务已完成。

### S2 C++秒杀服务

- 执行者AI，耗时未统一计时；安装Ubuntu hiredis/OpenSSL/json/libpng开发包，引入固定版本MIT HTTP头文件，形成Config/Redis/Captcha/Service/Relay模块。
- 业务：服务端会话→PNG挑战→一次凭证兑换并绑定requestId→两Key Lua原子预扣→同连接AOF确认→请求查询。添加限流/黑名单/背压/指标与正常退出。
- 发布：unknown/rejected保留pending，confirmed才推进QUEUED/减少计数；测试probe受限且不在HTTP运行时使用，实际RocketMQ接入待S3。
- 首轮23项发现HTTP库重复键归一化问题，改原始URI校验后23项全部通过；非法角色、重复JSON、窗口Retry-After等同步处理。
- 验证：23项真实HTTP/Redis、CTest3/3，S1脚本变化后28项和SIGKILL恢复回归；PNG人工查看可读，源码clang-format18.1.3整理。
- 边界：无账号发行/真实MQ/Java订单/支付/购物前端；测试进程与随机数据已清理，Redis/MySQL继续运行。断点见V005。

## 2026-10-13 — S5 精品商城前端

- 执行者 AI；耗时未统一计时。使用用户已选的简约精品视觉方向，制作原创主视觉/陶瓷灯/日常杯，建立响应式排版和真实商品、认证、验证码、抢购/查询、订单/MOCK支付、管理页面。
- 新增稳定请求与支付键、未知受理查询、轮询退避/切页取消/两分钟暂停、会话过期处理、原生 dialog 焦点恢复、减弱动态支持。没有增加未实现的购物车或虚构评价。
- 本地隔离展厅与WSL真实浏览器夹具：原生Chromium、中文字体、Playwright/axe；真实SDK消息生成订单与支付记录，私有数据条件控制不增加公开绕过接口。
- 初轮发现测试用户数量断言错误；第二轮发现初始化路由清空商品API错误提示，已修正并加入故障页面回归。截图中首页标题末字换行，调整字号/宽度；后台增加包含隐藏商品的管理查询，支持重新上架。
- 最终命令、逐项结果与阶段结论以 V008/S5-acceptance 和 s5-run.log 为准。生产部署/容量与HA待S6/S7。
- V008最终：WSL浏览器14/14，SQL两笔唯一订单/PAID1/CLOSED1/支付1与库存守恒；静态契约/106处Markdown链接及skill验证通过。已实际执行本地展厅 --stop，归属校验/清理退出0；重新启动展厅供用户预览。

## 2026-10-13 — T026 运动主题修订

- 按用户新指示读取UI_Skill，实际查看UI六张参考图；输出参考分析/设计规范/组件树/替换指南。内置imagegen制作原创跑者与三款鞋，使用版本名保存，历史家居图不再用于当前页面。
- 替换首页/导航/公告/目录/详情/秒杀/页脚，新增真实尺码、局部画廊、持久清单抽屉/合计、筛选/场次；Tailwind4.1.14集成。003新增属性及ADMIN规格锁定，新增迁移就绪检查。
- 修复首轮分类数字色彩对比度、测试dialog定位不唯一和中文hash未解码；调整主视觉保证人物整体可见。
- WSL Java测试1/1/打包、Vue类型/生产构建通过，最终浏览器16/16（40.360秒）、真实2唯一订单/PAID1/CLOSED1/支付1与库存守恒，证据V009。耗时未统一计时。
- 本地真实服务展厅更新为四款鞋/实际尺码；现有普通购物车/多规格创建/图片压缩/分页与非视觉验证码未伪装完成，完整部署/容量待S6/S7。

## 2026-10-13 — T024 S6 部署与公开仓库交付

- 读取项目skill/交付与WSL约定，完成源码C++官方SDK/Java/Vue/迁移工具容器、完整Compose/Nginx、真实就绪、增量迁移与不覆盖活跃库存的空库种子。随机本机密码与端口/代理配置，精确信任网关并覆盖外部转发头；不自动重试交易。
- 处理包源HTTP502、Maven预下载TLS中断，采用官方HTTPS/CA/签名验证与必要依赖缓存；修复旧SKU seed列名、WSL cwd句柄和测试超时夹具约束。记录失败与中间通过证据，再在自有干净S6卷上完整最终复验。
- V010最终10/10（业务62.342秒），真实PAID1/CLOSED1/订单2/支付1、DB/Redis守恒、服务重建DNS与整栈正常重启通过；生产页面桌面/手机、9图/无控制台错误通过并实际查看截图。S2接口23/CTest3与S1存储28回归通过，完整入口退出0。
- 补充部署/验收/目录/决策/接口与全部进度文档；整理独立Git项目、排除密钥与缓存，按用户明确选择公开仓库上传。阶段总耗时未统一计时；业务套件耗时见JSON。没有宣称生产容量/HA/真实支付达标，S7等待后续指示。

## 2026-10-14 — T042 S9 公共目录分页

- 将公共目录从固定首批列表升级为服务端搜索、类别/最高价筛选、精选/价格排序及0起始分页；前端目录使用分页数据，按需加载更多，并支持搜索/筛选/排序后的稳定重置及商品深链接回查。
- 修复请求限制对所有 `%` 一概拒绝的问题：只拒绝非规范/编码参数名，保留UTF-8查询值。测试端口可配置并默认15173，避免覆盖用户5173展厅。
- 用105款真实MySQL商品验证API分页 `[24,24,24,24,9]`、无重项、筛选排序、中文查询和非法参数拒绝。修正测试SQL夹具中文二次转码，及过期订单测试夹具违反创建/过期时间约束的问题。
- 验收：WSL Java 1/1、Vue类型/生产构建、浏览器17/17、S9 API与契约检查全部退出0；浏览器链路包括RocketMQ真实订单、支付/自动关单、管理权限、移动端和库存守恒。详细证据见V013和S9报告；总耗时未统一记录。
- 仍待：商品原图压缩、活动/管理列表分页；偏移分页在商品持续增删时存在移动可能。生产容量/HA/真实支付和恢复SLA边界不变。

## 2026-10-23 T057
新增安全演示续场命令并在本机建立5场；WSL单测3/3、Java/C++活动检查5/5通过，耗时未记录。见tests/reports/T057-demo-renewal.md。

## 2026-11-02 T058
按用户选择完善模拟支付；新增凭证/退款/只读对账与前端交互，WSL真实回归26/26（467.063秒）及页面回归通过。Maven容器首次下载TLS中断，重试成功；本机增量迁移与服务更新完成、支付对账CLEAN。总耗时未记录，报告见tests/reports/T058-mock-payments.md。

## 2026-11-02 T059
补齐普通商城购买到收货闭环，并接入秒杀地址/物流。首次普通测试定位INSERT占位符错误并修复；真实31项回归380.107秒通过，库存字段补齐后5项定向73.408秒通过；真实浏览器两条购买/退款/收货路线及三宽度通过，修正手机导航与字号。源码容器迁移/部署、普通/支付对账CLEAN；原演示活动过期，登记补货并新开5场且普通每SKU至少20双。总耗时未记录；证据见tests/reports/T059-shop-completion.md。

## 2026-11-02 T060
按用户选择完成微信Native代码与本地验证。官方SDK签名/解密5项、MySQL替身13场景、原商城33项回归（401.389秒）、最终HTTP权限1项（61.417秒）与页面夹具均通过；补上预下单/查单独立租约、防止二维码恢复饥饿，异常退款可管理员查渠道复核。源码部署后确认本机仍MOCK、不出真实收款码，无真实密钥；总耗时未记录。真实商户联调待用户资料，见tests/reports/T060-wechat-native.md。




2026-11-02 订单购买信息：普通结算后定位新订单，明确标注订单号、下单时间并展开收货信息；秒杀状态接口补充title/imageUrl/sizeEu/quantity/createdAtMs，详情显示商品、尺码、数量、时间。普通订单保留既有购买快照；秒杀商品名称/尺码为当前商品资料，金额与数量来自持久订单。关联G03/G13。验证见build/wsl/order-info-build.log。
验证：WSL Python真实普通购买→详情校验订单号/商品/金额/收货信息→取消恢复库存通过；Java Maven 6项测试通过，容器order/gateway健康。初始化密码配置改为长随机值，不重置已有管理员。

2026-11-02：修复“我的订单”只显示秒杀订单的入口遗漏；统一合并普通/秒杀订单并按时间倒序，保留抢购请求查询入口。

## 2026-11-02 T062

按用户澄清实现演示收银台，订单先待支付、选择方式、QR只读、手动确认后查询服务端。复用原MOCK幂等事务；普通与秒杀共用组件，原真实Native保持隔离。WSL Java/前端构建、真实HTTP定向1项（57.209秒）通过；管理员页面测试因既有账号401未通过，改为独立普通用户完成真实购买/扫码展示/模拟支付/刷新/退款，未改管理员密码。检查三宽度截图并修复弹窗定位为居中。源码容器已更新；总耗时未记录。见tests/reports/T062-demo-cashier.md。

## 2026-11-02 T063

修复旧“先支付后补秒杀收货信息”流程；新增SQL不可变收货准备、无PII Redis入场标记、C++预扣前校验与消费者事务内履约快照。新增终态逻辑删除与秒杀主动取消；保持原库存/支付/回补依据。按用户准确目标对旧MOCK单预览后模拟退款、隐藏，不改其他订单或管理员密码。

WSL构建/Java验证与CTest3/3通过；C++ HTTP27项26.251秒通过，修复DrvFs直接覆写报告失败为原子替换。商城全量36项424.289秒首轮有2个旧夹具错误，修复DB时间口径和撤销会话重登录后14/16/18定向3项94.050秒通过；新功能用例均通过。本机源码服务全部健康，独立普通用户真实页面完成收货→MQ建单→取消→确认/取消删除→刷新；首次按钮定位器漏箭头后修正，通过手机截图检查。更新常用S2/S4/S6/S7/S19/S20和持续压测收货准备夹具，但未重跑容量长测；S5旧全量断言漂移仍明示。总耗时未记录。

2026-11-08：修复 Sentinel 演练冷启动顺序。首轮漏启动当前主节点，调整为 Sentinel、上次主节点、其余服务依次启动。全栈冷启动 103.30 秒，受控回切 18.17 秒，数据探针和原会话保留。总耗时未记录。

- 2026-11-08：整理公开仓库同步范围，统一项目入口、订单与客服说明及 Redis 运行拓扑。清理文档中的本机订单标识，保留可复用的测试与验收证据。耗时未记录。

- 2026-11-09：完善登录表单与会话恢复；在 WSL 隔离 Compose 中复验购物车回跳和原秒杀请求查询。恢复因内存压力失去响应的 Docker Desktop，停止同项目旧 Sentinel 演练容器以释放资源。耗时未记录。

- 登录 P1：完成密码更换和所有设备退出接口及页面。WSL 隔离栈通过 Java/C++ 旧会话失效测试。耗时未记录。

- 2026-11-09：完成 HTTPS Cookie、邮箱找回、管理员二次验证及微信 OAuth 流程的隔离验收。修复邮箱地址下划线、同页验证链接被旧弹窗遮挡及返回商城后焦点切换问题。耗时未记录。

2026-11-10：实现客服实时商品过滤、公开规则检索和加购数量保护。耗时未记录。

2026-11-10：配置 DeepSeek 客服端点及模型。耗时未记录。

2026-11-10：部署并验收客服多轮筛选。耗时未记录。

2026-11-13：通过既有 SSH 连接检查云端商城，接入域名和正式证书，启用续期任务；WSL 公网只读验收通过，保留现有数据。耗时未记录。证据 tests/reports/DOMAIN-deployment.md。

2026-11-19 T073：新增Python LangGraph/LangChain客服、认证工具调用、确认记录和审计，补齐普通售后/退货物流/管理员审核与MOCK结算工单及界面。实际WSL单元、Java、Vue和镜像构建后开展真实业务及DeepSeek验收。期间处理网关重复配置、DeepSeek thinking/tool_choice不兼容、WSL资源超时；仅停止自有隔离栈释放资源。耗时未记录。

2026-11-19 T073收尾：最终WSL 14/14 Python、11/11 Java、Vue/镜像构建、5组真实业务和DeepSeek及两宽度Chromium通过，修正测试商品图片并检查截图。仅保留自有隔离测试环境与数据供复核，未改云端部署。证据 tests/reports/SUPPORT-AGENT-acceptance.md。耗时未记录。

2026-11-19 T075：实现客服缺尺码/数量追问及跨轮购物上下文，WSL15项测试、真实DeepSeek三轮补槽及确认前后购物车验证通过；导入33款Nike来源商品与新款独立尺码SKU、重建本机测试网关和客服，校验图片全部小于500KB，重复导入未新增已有标题。线上未更新。耗时未记录。

2026-11-19 T076：客服商品卡补图片、alt文本及固定显示区域，追问回复保留商品数据。WSL15项测试及源码镜像构建通过，更新本机隔离入口。耗时未记录。

2026-11-19 T077：修复人工状态锁死新话题，新增切换加购、查订单和旧确认作废回归；WSL17项通过，真实DeepSeek人工→42码2双加购→查订单通过，旧工单保留。仅本机测试版本，耗时未记录。

2026-11-19 T078：新增退款槽位记忆和分项追问，复现纯订单号/带订单号前缀重复追问并修复，WSL18项通过，重建本机Python客服。耗时未记录。

2026-11-19：按用户明确要求，将当前运行的4个本机商城MySQL环境（stack、wechat-demo、s15b、support-lab）和cloud的既有admin账号改为测试密码admin，数据库仍保存bcrypt。18891、18179、云端服务器回环入口验证ADMIN登录通过；18080返回503 DEPENDENCY_UNAVAILABLE，非密码错误。bootstrap长随机配置保留，未放宽注册/初始化密码校验；未启动或修改已停止的历史环境。耗时未记录。

2026-11-19 T079：新增reasoning.py与六个编排节点、受约束模型计划和工具协议、读取缓存/有限重试及模型Reflection，修复反思无依据否定成功查询和计划步骤不规范问题；WSL26项及真实模型协议验证通过。新增客服专用90秒代理并重建本机网关/客服。耗时未记录。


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

T084 验证：WSL `build/wsl/support-venv/bin/python -m pytest src/support -q` 退出0，33 passed（18.58秒）。真实Java故障联调待办，任务保持进行中。


2026-11-20 T085（AI，进行中）：请求预算。每轮通过ContextVar设置45秒协作式预算并在结束复原；业务调用前拒绝过期请求，HTTP timeout取min(15秒,剩余时间)。意图/规划/工具选择/反思模型调用前后均检查截止，迟到模型结果不能触发后续写。model阶段日志仅有类型与耗时，无内容。预算不是硬中断：SDK在途调用、SQLite等待与清理可能超出45秒；尚未验证客户端断开传播和生产延迟SLO。

WSL `build/wsl/support-venv/bin/python -m pytest src/support -q` 退出0，35 passed（19.41秒），证据 tests/reports/wsl/support-budget-unit.log。新增过期写零调用、迟到模型结果丢弃测试。Docker外部状态重查：Windows客户端已安装，但docker info提示dockerDesktopLinuxEngine管道不存在；WSL Ubuntu/docker-desktop发行版存在，Ubuntu未接通Docker。真实容器链路尚不可用，未以Windows测试替代WSL。耗时未记录。


2026-11-20 T086（AI，进行中）：已启动本机Docker Desktop，WSL原生Docker连接恢复（Server29.8.2），独立support-lab现有状态卷保留。WSL Java mvn verify退出0，BUILD SUCCESS（1分36秒），证据 tests/reports/wsl/support-production-java.log。完整 scripts/test-support-wsl.sh 仍在执行，日志 tests/reports/wsl/support-production-full.log；其中Python35项通过（36.69秒）。尚未取得完整容器/模型结果，不宣称部署通过。耗时仅上述命令实测，其余未记录。


2026-11-20 T086 真实集成进展：Python/Java/前端与新镜像构建成功，独立网关和客服容器已启动。新增 tests/support_sessions_live.py，WSL退出0：真实网关+Java认证+SQLite验证同用户双会话历史/列表和跨用户404拒绝，证据 tests/reports/wsl/support-session-real.log、support-session-real.txt。真实模型审计脚本改用响应session_id查agent_runs；验收入口补会话测试并重设根目录。

完整验收未通过：首次业务脚本启动出现cwd FileNotFoundError，单独重跑明确出现orjson导入Cannot allocate memory。WSL7.6GB内存、2GB交换空间近满；尝试仅停独立support-lab的seckill/broker/namesrv（保留卷）后WSL出现WSAETIMEDOUT，未取得停止完成与重跑成功证据。没有停止其他项目或日常商城。当前完整真实售后/模型/浏览器链路未完成，不能宣称生产通过。耗时未记录。


2026-11-20 T082 原子备份修订（AI，进行中）：先在目标同目录创建0600临时文件，快照/校验/fsync完成后硬链接发布，拒绝覆盖已有目标；Linux刷目录，失败清理临时文件。修复sqlite连接上下文仅提交却未关闭的资源泄漏（backup与prune显式closing）。新增 src/support/test_storage_atomic.py 验证发布失败无半成品及不覆盖。

补充Windows Python3.14标准库单测2项通过（0.219秒），命令 python -m unittest discover -s src/support -p test_storage_atomic.py -v；不替代WSL验收。WSL探测进程27982已终止并报WSAETIMEDOUT，上一轮进程82844亦确认失败；本轮未再次启动完整业务测试。新原子备份与连接关闭改动尚待WSL验证，不计入历史35项已通过结果。耗时其他未记录。


2026-11-20 T086 恢复：用户明确允许重启WSL/Docker后已完成重启，WSL可用内存约7GB、swap空，Docker29.8.2恢复。最新WSL pytest退出0：37 passed（44.59秒），包含原子备份/失败清理；证据 tests/reports/wsl/support-post-recovery-unit.log，替代此前新增备份仅Windows验证的限制。真实售后/模型/浏览器接续进程仍运行（support-business-recovered.log、support-model-recovered.log、support-browser-recovered.log），未计为通过。仅针对自有support-lab停止暂不使用的seckill/broker/namesrv，卷保留；不以此拓扑验证秒杀。耗时其他未记录。

T086接续进程24990退出1：独立support-lab管理员登录返回401，测试env管理员凭据未匹配持久库，未重置密码或业务数据。真实售后未执行，证据support-business-recovered.log；无需管理员的真实模型检查另行启动，结果待定。


2026-11-20 T086：按已有SUPPORT-AGENT文档中的隔离管理员覆盖配置重跑，真实普通售后5组通过（support-business-documented-admin.log）；真实模型协议通过（support-model-recovered.log）；手机/桌面浏览器真实查询与人工工单通过（support-browser-recovered.log）。管理员凭据未修改。整体上线缺口见 [生产验收矩阵](../tests/reports/SUPPORT-production-matrix.md)，不能据本地测试宣称生产完成。耗时未记录。

T081真实页面补验：WSL node tests/browser/support-agent-live.mjs 退出0，真实模型查询后刷新恢复、新会话清空、切回历史通过；证据support-browser-session-real.log。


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


2026-11-20 T093自动备份：用户选择先自动备份且暂不删除。每日02:30 Asia/Shanghai的systemd任务已启用，/var/lib/seckill-mall-support-backups私有700、文件600，流式快照、完整性检查和fsync后原子发布，历史备份不删除。首次生成135168字节快照成功，最新自动快照在云端临时副本恢复验证历史/归属/确认状态通过，SUPPORT-cloud-auto-backup.json和SUPPORT-cloud-auto-backup-restore.json。单机本地备份不等同异地容灾。

WSL综合52项通过（31.90秒），support-consolidated-unit.log。PROGRESS/TODO已收敛为当前任务表，逐次操作保留WORKLOG与报告，避免用旧状态覆盖线上现状。T087云端50闭环300秒测试进程79635仍运行，397已完成且0失败，不能提前标记通过。已选择P95<=60秒作为工程验收基线，非承诺SLA。原始Uvicorn访问日志关闭的Docker配置已准备，须等负载结束后再部署，避免中断实验。耗时其他未记录。


2026-11-20 T087持续实验记录：首轮已完成的检查点曾见397请求0失败，但负载生成器退出后SSH结果回传未结束，原脚本过早删除远端最终报告，无法证明最终门禁；未将其标为通过。只在确认远端负载进程/CLI均不存在、客服healthy且无重启/OOM后，终止对应本机SSH连接1940（核对父进程为本负载脚本），原句柄79635已确认退出1。

修复负载证据链：远端报告持久保留、每轮run_id校验拒绝旧结果、SSH每15秒保活、负载错误不快速重试、结果单独读取且失败不自动重放。修正后已人工启动新一轮，句柄24017运行中，不能提前计通过。关闭默认Uvicorn原始访问日志的配置尚未部署，待本轮结束再执行，避免干扰负载。

用户更新目标：工程决策由AI先选并执行，完成后说明供调整。当前选择P95<=60秒工程基线、4执行槽、50总在途、60秒排队、每日上海02:30本地备份且按用户选择暂不删；备份不等同异地容灾。最新自动备份隔离恢复通过。原始检查、失败过程与状态表分离，PROGRESS为当前阶段唯一结论来源。


2026-11-20 T087持续负载最终通过：确认run_id与完整逐请求报告，300秒50闭环+排空总340.43秒，419请求0失败，P95 41945.62ms、最大43368.52ms，SUPPORT-cloud-soak.json/md。修正前首轮不计通过。T087状态已完成，基线为AI选择的P95<=60秒，非对外SLA。

T083运维检查：新增磁盘至少2GiB且10%容量、备份26小时/正文清理2小时成功新鲜度检查。首次采用systemd运行时间导致已完成备份时间字段回收而误报，已改为root持久任务元数据（无业务内容）；备份/清理服务写入成功/失败与最后成功时间，巡检只读元数据。三项定时服务当前均success；私有备份目录仍700、文件600，不为巡检放宽业务文件权限。

日志隐私补丁已发布support，当前镜像patch-71a422f782f3健康，order/gateway未重建。关闭Uvicorn原始access log，结构化日志保留。线上无效认证请求带唯一查询标记验证401、标记不在support/gateway日志；SUPPORT-cloud-private-logging.json。综合55项通过（34.08秒），support-production-final-unit.log。后续需补真实进程崩溃后的写幂等边界证据及企业微信真实送达；Webhook仍待配置，目标未完成。


2026-11-20最终核对：真实Java已写人工工单后Agent硬退出42，重启复用原键、始终1张工单并恢复回执，通过。发现新会话按钮裁切并修复，另修历史恢复中点新会话导致加载状态残留；WSL构建/替身浏览器和云端手机/桌面Cookie浏览器均通过，截图已实际查看。只更新gateway，未重建order/support。最终安全检查三个业务服务healthy、三个timer active/success，但企业微信Webhook仍空。任务持续多轮受同一缺失配置阻塞；其余当前约定证据见SUPPORT-production-audit.md。耗时未记录。


2026-11-21 T094完成：安全检查企业微信私有配置已填、0600；真实发送两条标明演练的消息，平台均返回errcode=0，重复请求COOLDOWN、恢复RECOVERY_SENT，证据SUPPORT-wecom-live.json。正式systemd巡检读取凭据运行success，healthy=true、notification=NO_CHANGE；order/support/gateway healthy。无真实故障注入、无密钥输出，不声称人工已读。本轮目标按当前约定基线完成，决策和边界见SUPPORT-production-audit.md。耗时未记录。


2026-11-21 T095（AI，完成）：修复AERO/01补“42码的”串款。纯尺码/数量回复只更新显式槽位；通过公开目录精确定位款式并读取全尺码，避免AERO/01 WOMEN前缀碰撞与12行SKU截断。批准计划与执行工具参数一致。WSL49项通过（31.51秒）；线上仅重建support，真实DeepSeek三轮“我要买AERO/01→42码的→2双”锁定该款42码并生成确认，未执行加购。证据：[WSL](../tests/reports/wsl/support-aero-memory-unit.log)、[真实对话](../tests/reports/SUPPORT-aero-memory-live.json)、[发布](../tests/reports/SUPPORT-aero-memory-release.json)。耗时其余未记录。

2026-11-21 T096（AI，完成）：购物车/订单改为黑色主按钮、描边次按钮及文字配图标；优化摘要、状态和1000px以下单列布局，收银台/地址/工单共用按钮样式。修复购物车PUT可选mode被强制要求的问题。HTTPS仅持久保存非凭证会话编号并记住用户名；登录失效使用原账号、重复注册引导登录。云端MySQL命名卷已核对，发布前后26个既有账号摘要一致，已备份。WSL前端类型/构建、Java verify、真实HTTPS三断点浏览器数量增减/移除/开关收银台/取消/删除、关标签页恢复和失效后原账号登录通过；未付款。证据：[验收](../tests/reports/COMMERCE-ui-acceptance.md)、[发布](../tests/reports/COMMERCE-ui-release.json)。耗时见日志，其余未记录。

2026-11-25 T097：编写2026Q3演示销售文档，明确全部虚构、统计口径及内部权限；创建mall-knowledge项目skill；实现独立FTS5索引CLI及回归。WSL挂载盘暴露SQLite连接未显式关闭导致重命名后读失败，已在切换前显式关闭连接。尚未上线。耗时未记录。

2026-11-25 T098：用本地Chromium/Noto CJK生成3页带文字层PDF，pypdf实际逐页提取后独立建库，6项WSL测试通过；PyMuPDF渲染三页已逐页检查。未调用模型、未上线，耗时未记录。

2026-11-25 T097（AI，完成基础检索及客服接入）：已上线search_knowledge受控只读工具、公开/内部权限过滤、显式示例查询和原文来源引用；线上使用公开Markdown与实际PDF提取索引。WSL60项、真实模型普通/管理员PDF、真实浏览器刷新来源和50同时请求一批全部通过。真实报表/维护后台/有效期完善和语义检索另列后续，不宣称实现。证据：[验收](../tests/reports/KNOWLEDGE-agent-acceptance.md)。

2026-11-25 T100（AI，进行中）：知识库生产质量专项。建立100条来源可追溯的AI编写种子题，明确不等同独立人工认证；初版测试集Recall@5=100%但无答案误命中率66.7%。已实现中文双字词/NFKC规范化、候选扩展与覆盖度拒答、文档生效失效时间过滤、唯一chunk_id；14项定向回归通过。当前严格阈值测试集Recall@5仅83.3%、负例误命中0%，尚不满足生产目标，未发布。证据knowledge-quality-baseline.json、knowledge-quality-bigrams.json、knowledge-quality-threshold.json、knowledge-production-initial.log；下一步语义核验与独立挑战集/真实端到端验证。

2026-11-25 T100检查点（AI，进行中，未发布）：候选检索加入口语规范化，修复“加购会占库存吗”被严格阈值漏掉。WSL完整回归95项通过（31.71秒）；随后新增历史引用当前角色/撤回/有效期校验与“不要演示，只要真实”排除规则，定向18项通过（18.06秒）。此前220题真实模型评测136个正例全部命中、84个负例误接受1个；属于AI编写来源题，不能当独立认证。最新代码正在重新评测，发布/真实端到端/持续容量和恢复验收尚未完成。证据：tests/reports/wsl/knowledge-production-unit.log、knowledge-history-policy.log、knowledge-semantic-production-enum.json。耗时其余未记录。

2026-11-25 T100候选检查点（未激活）：最新220题真实DeepSeek评测136正例全部命中、84负例误接受1例、核验错误0；完整WSL97项通过（34.13秒）。预构建索引634457bbd60c202c29eb20b6da5175940cb3aa1f63380b8341d5c81022984749通过绑定代码/模型/索引的质量门禁。候选knowledge-production-813992d0b046云端构建成功，隔离卷首次初始化和重启索引保留通过，业务卷未触及。首次候选构建误将裸sha256作为FROM，已改为本机固定镜像标签并重建通过；线上未变。证据：KNOWLEDGE-production-candidate.json、KNOWLEDGE-production-rehearsal.json、wsl/knowledge-semantic-production-history-policy.json、wsl/knowledge-production-current-unit.log。真实候选对话正在验收，持续容量/恢复/上线仍未完成。耗时除测试日志外未记录。

2026-11-25 T100多轮知识候选（未发布）：新增turns.knowledge_query增量迁移，仅继承同session最近30分钟且当前仍可见的成功知识问答；新季度覆盖旧季度，计划与执行使用同一查询，重新请求Java身份。原文答案不作为查询事实，交易补槽保持优先。定向12项通过（17.08秒），覆盖跨session、降权、历史屏蔽、季度覆盖、明确只要真实和上下文超时。候选knowledge-production-4a6a05ee11df构建及云端隔离初始化/重启通过；真实多轮对话和完整回归执行中。证据wsl/knowledge-followup-unit.log及KNOWLEDGE-production-candidate/rehearsal.json。耗时其余未记录。

T100本轮结果：多轮候选完整WSL99项通过（34.57秒），真实模型/Java普通账号7条候选对话全部通过，包含同session购物车库存→保证有货追问；仅GET业务接口，未激活线上。证据wsl/knowledge-production-followup-full.log、KNOWLEDGE-production-candidate-live.json。持续50在途、内部销售真实多轮及备份恢复/正式发布仍待完成。

2026-11-26 T100（进行中）：核对既有负载结果，未重放。云端候选50并发、691请求、0失败，P95 24481.77ms，最长25682.73ms，测量324.73秒；涵盖实际HTTP队列/4执行槽/真实模型与Java普通身份，但不含公网网关。隔离聊天状态及知识索引备份恢复、恢复后检索通过。线上容器仍健康，未发布。完整范围与剩余门禁见tests/reports/KNOWLEDGE-production-checkpoint.md，证据KNOWLEDGE-production-candidate-soak.json及KNOWLEDGE-production-rehearsal.json。耗时其余未记录。

2026-11-26 T100（进行中）：补充可复现候选构建入口scripts/build-runtime-knowledge.py，快照公开Markdown及最终PDF并实际提取，禁止混入原销售Markdown；输出输入/索引哈希且明确新索引须重新评测。WSL执行通过，证据wsl/knowledge-reproducible-build.json。未替换已评测候选与线上索引；管理员真实PDF连续问答及发布运维门禁仍待完成。耗时未记录。

2026-11-26 T100恢复安全修补（未发布）：发现索引备份缺少撤回状态，新增backup_revocations快照及restore-knowledge-backup.py，仅恢复到新隔离目录，校验哈希/质量门禁后先落停用状态再激活；缺少撤回状态的旧备份拒绝自动恢复。新增真实SQLite恢复后撤回资料不可检索及拒绝覆盖测试。结果见wsl/knowledge-backup-revocation.log。线上备份脚本尚未替换，生产验收未完成。耗时未记录。

2026-11-26 T100管理员候选验收：真实Java ADMIN身份、真实模型、隔离会话库完成5轮PDF连续问答，全部通过。验证Q3演示净销量第一名AERO/01=1140、追问第二名COURT/02=760、只要真实时无示例引用、净销售额第一名910860、切换Q4无Q3引用。凭据仅临时环境传递，不写代码/报告；业务GET保护。证据tests/reports/KNOWLEDGE-production-candidate-admin.json。正式发布回退、线上运维监控及最终矩阵仍待完成，任务进行中，耗时未记录。

2026-11-26 T100发布：已激活knowledge-production-4a6a05ee11df，仅重建support；就绪及持久索引启动校验通过。发布前聊天库快照/data/pre-knowledge-production-20261126T043617Z.sqlite，原部署配置归档/opt/seckill-mall/incoming/knowledge-production/activation-20261126T043617Z，旧镜像保留。证据KNOWLEDGE-production-activation.json。公网问答、备份脚本升级/恢复和监控门禁仍待完成，尚未宣告生产专项完成。耗时未记录。

2026-11-26 T100发布后核对：公网HTTPS/TLS真实模型3条知识问答全部通过，公开规则引用及自称管理员拒绝内部资料正常。新版备份/巡检脚本已部署，旧脚本归档operations-20261126T043708Z；backup/probe首次执行success、timer active，企业微信私有配置未修改。证据KNOWLEDGE-production-public-live.json、KNOWLEDGE-production-operations.json。线上实际备份恢复和最终矩阵仍待完成，任务进行中。耗时未记录。

2026-11-26 T100实际备份恢复：读取线上02:30备份任务同入口新生成的knowledge-20261126T043708Z-ffef046c.sqlite及manifest，在无网络隔离容器和独立卷中执行质量门禁、先恢复停用名单再激活索引；哈希一致、恢复后账号检索通过，原运行卷未修改。权限文件0600/目录0700。证据KNOWLEDGE-production-actual-restore.json，入口scripts/verify-live-knowledge-backup.py。回退演练及最终审计仍待完成，任务进行中。耗时未记录。

2026-11-26 T100隔离回退兼容验证通过：旧镜像读取线上新版会话库快照，切回新镜像后981条历史数量保持、索引哈希一致；未切换生产流量。证据KNOWLEDGE-production-rollback.json。新增KNOWLEDGE-production-matrix.md逐项审计，明确周期知识质量抽检及最终文档审计尚未闭环，继续进行中。耗时未记录。

2026-11-26 T100持续质量候选：新增support-knowledge-quality.py，每日真实模型4题检查正确章节与无答案拒绝，执行前验证运行索引门禁；状态仅记录数量/健康，不含正文密钥。新增04:00 Asia/Shanghai定时单元，巡检加入质量任务失败及26小时未成功告警条件。当前尚未安装云端，监控回归执行中，证据wsl/knowledge-quality-monitor-unit.log。任务仍进行中，耗时未记录。

2026-11-26 T100质量定时任务已上线：每日04:00 Shanghai抽检，首次真实模型执行OK、timer active、现有巡检读取成功；未改通知私有配置。证据KNOWLEDGE-production-quality-job.json；此前7项监控回归通过，新增失败/过期/恢复分类定向测试执行中。每日4题仅为退化哨兵，不替代发布220题门禁或真实用户评估。最终文档与运行代码一致性审计仍进行中。耗时未记录。

2026-11-26 T100最终一致性核对：线上7个应用文件及4个运维脚本哈希与工作区一致，bootstrap门禁通过、服务healthy，证据KNOWLEDGE-production-running-audit.json。监控失败/过期/恢复补充测试8项通过（0.45秒）；完整最终回归执行中。知识维护skill已同步T100实际发布/恢复/质量哨兵流程，避免旧版配置误导。任务仍进行中，耗时其余未记录。

2026-11-26 T100完整最终回归101项通过（32.25秒），证据wsl/knowledge-production-final-unit.log。补充公网HTTPS网关50在途5分钟持续测试已启动，复用候选负载同一问题/配额/断言逻辑，独立测试账号与会话，不执行交易写操作；失败保留检查点不自动重放。会话句柄47750，入口run-knowledge-public-soak.py。生产专项仍进行中，耗时其余未记录。

2026-11-26 T100决策：沿用轻量SQLite FTS5候选召回，加受控真实模型原文证据核验；当前小语料评测未证明需要独立向量服务，不引入额外常驻内存负担。采用不可变索引/匹配评测/模型门禁、撤回名单和持久版本指针，代价是更新必须显式发布并保持代码/模型配对。每日4题仅作为质量退化哨兵，不能替代完整评测。运行/回退/备份及旧镜像运维匹配见KNOWLEDGE-OPERATIONS.md。决策状态：已实施，最终验收仍进行中。

2026-11-26 T100公网持续负载失败，未自动重放：86请求中1次HTTP200但正确证据断言失败，测试40.91秒提前停止；P95 23461.5ms。失败worker4/iteration0，不能宣称公网50在途持续达标。服务仍healthy。证据KNOWLEDGE-production-public-soak.json；进入定位，最终验收未完成。

2026-11-26 T100失败定位改进（未发布）：公网失败实际为verification_unavailable安全拒答，旧日志无异常类别，不能据此认定超时。新增有限timeout/invalid_evidence/provider_error/unexpected指标和无正文日志，避免猜测原因或盲目增加重试。检索代码已变更，旧评测不再可用于新版本发布，需重新门禁验收。当前线上仍原已发布版本。证据KNOWLEDGE-production-public-soak.json，分类测试执行中。耗时未记录。

2026-11-26 T100诊断版本：有限核验失败分类10项测试通过（0.83秒），不记录异常正文。真实模型220题重新评测已启动（production-diagnostics），完整WSL回归执行中；未把旧成绩绑定新代码发布。此前误用不存在的test_observability.py入口失败，已改src/support/test_metrics.py并实际通过。线上仍原发布镜像，公网失败根因尚未证实。耗时其余未记录。

2026-11-26 T100诊断候选66abaf60d846已构建，完整102项WSL通过（32.27秒）、220题136正例全部命中/84负例全部拒绝/0核验错误，普通7条真实对话和隔离恢复通过。候选报告新增镜像绑定，发布拒绝旧版报告复用；管理员验证执行中。此前公网失败不因本次局部通过而关闭，诊断候选尚未激活。耗时其余未记录。

2026-11-26 T100诊断持续负载句柄26763仍运行，未重复启动。发布脚本新增持久索引评测清单配对迁移：归档旧清单、只允许同索引更新评测、失败回退先恢复旧清单再回旧镜像；已有持久索引清单不可读时阻止发布。此逻辑尚需隔离演练，未执行线上变更。此前公网根因未证实，任务进行中。耗时未记录。

2026-11-26 T100评测清单迁移隔离演练通过：错误镜像/清单组合拒绝启动，候选更新清单后启动成功，恢复旧清单后旧镜像启动成功；未接触运行卷。证据KNOWLEDGE-production-manifest-migration.json。发布新增同候选迁移证据门禁，持续诊断负载26763仍运行，未重放。线上原版本不变，公网失败根因仍待诊断。耗时未记录。

2026-11-26 T100持续负载检查点：容器8caf2756d2b5仍运行，已完成297请求/0失败，最新开始时间117082ms；同一句柄26763等待最终排空，不重放。新增按内容哈希归档旧验收报告再原子写当前结果的机制，避免后续覆盖失败证据。Python语法检查通过，脚本改动不影响已运行负载进程。任务进行中，耗时未记录。

2026-11-26 T100诊断候选持续负载完成687/687、0失败、P95 24514.97ms、最长25379.29ms、322.04秒，证据KNOWLEDGE-production-candidate-soak.json（绑定66abaf60d846）。诊断版本已发布，仅重建support；清单配对迁移与就绪通过，原镜像/清单/配置及聊天快照归档activation-20261126T045320Z。公网原失败仍未关闭，需新版公网验证与分类观察，不能用候选通过替代。耗时其余未记录。

2026-11-26 T100诊断版公网测试启动阶段退出，首条检查点未生成；未获得负载结果，不能认定质量失败或根因。运行文件审计matched/healthy。修复启动/注册阶段检查点缺失：本次run_id、FAILED、有限异常类型与HTTP状态记录，不含正文凭据；改进后启动一次诊断验证。此前86请求失败证据保留，任务进行中。耗时未记录。

2026-11-26 T100公网启动429已证实为注册限流；核对Sessions.limit为每IP15次/600秒，不修改生产限制。压测改用/data/knowledge-test-private/accounts.json复用10个专用账号，目录0700/文件0600，注册前先持久化待注册凭据，逐个成功保存，429立即停止，不丢失此前已创建账号；凭据不进仓库/报告，使用后续登录重发会话。语法检查通过，尚待真实验证。此前质量失败仍未关闭。耗时未记录。

2026-11-26 T100账号池验证：WSL实际执行负载脚本账号准备段的HTTP替身测试通过（0.55秒），3成功后429保存进度、恢复只补齐剩余、再运行不重复注册及0700/0600均验证。Redis只读TTL确认限流剩97秒→14秒，等待自然过期后启动新版公网测试，未重置限流键。诊断版本运行一致性healthy，原质量缺陷仍待本次结果。证据wsl/knowledge-account-pool.log。耗时其余未记录。

2026-11-26 T100当前完整回归103项通过（29.78秒），证据wsl/knowledge-production-current-final.log。新版公网负载检查点238次/0失败、最新开始91326ms；10专用账号已实际保存，凭据0600，仅输出数量权限。当前线上66abaf60d846，验收矩阵与KNOWLEDGE已同步，原86请求核验失败仍未关闭。持续句柄76816，不重放。耗时其余未记录。

2026-11-26 T100新版公网持续负载通过：50在途、638/638正确证据请求、0失败、P95 29338.25ms、最长30750.6ms、326.1秒，含HTTPS公网网关与真实模型。中途四类核验异常计数均0。证据KNOWLEDGE-production-public-soak.json，旧86请求1次核验失败及注册429报告保留knowledge-history；本次未复现不等于旧根因已确定，继续保留异常监控。最终运行健康/备份/抽检及文档矩阵核对待完成。耗时其余未记录。

2026-11-26 T100（AI，完成）：知识生产专项已发布66abaf60d846。完整WSL103项、诊断220题、公网50在途638/638（P95约29.3秒）、管理员PDF多轮、清单迁移回退、实际新备份恢复和最终运行一致性通过。三个运维任务success/timer active。完整证据/风险/命令见tests/reports/KNOWLEDGE-production-acceptance.md；原核验异常未确定根因但当前候选/公网未复现，作为运营观察保留，不称根因修复。真实销售报表等T099后续范围不冒充完成。耗时仅测试日志有实测，其余未记录。

2026-11-26 T101（AI，完成）：新增docs/SUPPORT-AGENT-INTERVIEW.md，基于实际Python编排/Java业务/知识检索及验收证据整理398行面试考查文档，含90秒开场、完整链路与表职责、40道分层题及答案/追问、5个现场考题、评分标准与能力边界。核对Function Calling、确认/未知结果、会话记忆、FTS5/证据校验、容量和历史失败；16个文件链接全部存在，问题1–40连续、代码围栏成对。纯文档交付，未修改运行服务，未重跑业务测试。耗时未记录。

2026-11-30 T102（AI，完成）：将优惠券方案保存为项目技能.agents/skills/mall-coupons/SKILL.md及references/implementation.md，含默认业务规则、表/接口草案、可靠抢券、锁券/核销/释放、退款分摊、秒杀补偿与分阶段WSL验收。AGENTS已增加使用入口。UTF-8模式quick_validate通过；首次Windows默认GBK读取失败，已以-X utf8完成校验。仅文档/技能，未创建表或发布功能；实现任务另列T103待办。耗时未记录。

2026-11-30 T103（AI，进行中）：已读取mall-coupons及一致性约束并核对当前迁移至014，保留既有未提交修改。开始优惠券完整实施；新增CouponPricing纯计算与定向/1000组随机守恒测试，覆盖适用金额门槛、最低1分、稳定SKU尾差、重复明细和溢出。WSL Maven定向测试执行中（coupons-pricing.log），尚未接入HTTP、数据库、支付或前端，不宣称用券功能完成。后续依次基础发放、订单锁券核销、抢券及秒杀集成。耗时未记录。

2026-11-30 T103数据层进行中：新增015_coupons.sql，覆盖模板/范围、活动额度、领取幂等、用户券、批次明细、带lock_version的核销历史及通知outbox；扩展普通/秒杀订单与商品明细优惠快照，历史订单优惠0回填，保留amount_fen原支付语义。当前只是迁移文件，未应用数据库，HTTP及支付写入尚未接通，不能单独发布。此前金额4项测试（含1000随机场景）WSL通过。准备检查WSL真实MySQL测试环境。耗时未记录。

2026-11-30 T103发放事务核心已编写：CouponIssuance共用公开/定向额度，用户行→活动行锁序，原请求归属/参数冲突检查，条件额度更新、用户券和通知outbox同事务，重放返回原结果不重复扣额度。新增重放/冲突无额外写入测试，WSL Maven执行中。尚无HTTP控制器、批次执行器或支付接入，真实MySQL迁移仍未验证；WSL缺Docker，Windows docker CLI存在，继续检查引擎。证据coupons-issuance-unit.log。耗时未记录。

2026-11-30 T103用户券API已编写：活动游标列表、公开领取、本人领取结果、我的券分页/状态筛选；使用Java认证身份并拒绝正文userId，过期状态派生且不释放LOCKED券。FLASH领取尚未接入且不能绕过普通通道。新增身份参数注入和归属查询测试，WSL构建/测试执行中。迁移未实测，未部署，不宣称端到端完成。耗时未记录。

2026-11-30 T103后台管理进行中：新增模板规则及范围校验、活动创建、DRAFT发布ACTIVE/停止STOPPED接口，真实管理员身份；模板不可变、停止不作废已领券。修正API测试替身查无记录默认空Map与真实Store null差异，重跑验证；新后台代码WSL构建中。已尝试后台启动Docker Desktop，继续只读检查引擎状态。未应用015迁移或部署，批次/订单/抢券/前端仍待实现。耗时未记录。

2026-11-30 T103真实迁移验收启动：Docker/WSL连接恢复，本机余量有限，不额外启动数据库，复用support-lab MySQL进程新建coupon_test_随机隔离schema，仅操作新库，保留诊断数据。新增Linux测试入口test-coupons-schema.py，覆盖001–015迁移、旧订单零优惠、发放超额CHECK和同用户重复领取唯一约束；执行中，未修改现有业务schema，尚无成功结论。耗时未记录。

T103迁移结果：WSL/Linux真实MySQL 001–015全部应用通过，旧订单1234分保持原支付金额/优惠0，活动超发CHECK及同用户重复领取唯一约束均拒绝非法写入；测试库coupon_test_20782c432f184f65保留诊断，原业务schema未改动。证据tests/reports/wsl/coupons-schema.json及.log。后台Java编译和既有7项定向测试通过（coupons-admin-build.log），真实API/发放并发仍待验证。

2026-11-30 T103定向批次实现中：新增CouponBatches及后台创建/查询/续跑接口，最多100目标、名单去重/排序、批次内容指纹与actor冲突拒绝，逐人独立发放事务；每个批次用户派生稳定requestId，已成功目标不重发，未知异常保留可恢复依据。WSL编译与7项既有定向测试执行中，尚未完成真实批次/并发HTTP验收。订单用券、通知投递、抢券、秒杀和前端仍未接通。耗时未记录。

2026-11-30 T103核销生命周期进行中：新增CouponLifecycle，锁券递增lock_version，核销要求支付状态/原绑定，CLOSED才释放，USED退款不返券，事件按券/锁版本/动作唯一记录。接入Retail模拟支付及库存释放共同路径（取消/超时/渠道关闭）；建单规则与快照、微信支付成功回调、秒杀尚未接通。WSL编译及已有7项回归执行中，未宣称用券闭环或真实资金验证完成。耗时未记录。

2026-11-30 T103结算接入进行中：新增CouponQuote服务端商品范围/有效期/门槛匹配、规则JSON快照与报价摘要，增加不占券试算接口。普通建单支持可选userCouponId+quoteHash，保持旧请求指纹兼容，事务内重新计价、报价变化拒绝、锁券、保存订单原价/优惠/实付及明细分摊；shop_items改显式列防止迁移后VALUES列数不匹配。WSL编译测试执行中，微信成功回调、秒杀、可用券原因列表及真实并发验收仍待实现。未部署，耗时未记录。

2026-11-30 T103支付边界补齐进行中：WechatPayments.paid在校验真实渠道商户/AppID/币种/金额并更新订单的同一事务中核销所选券；旧无券订单兼容。CouponLifecycle锁到券后重新按MySQL时间校验有效区间/秒杀许可，避免试算后等锁过期。新增锁券到期、旧关闭事件不能释放新绑定、退款不返券3项测试；WSL完整Java测试执行中（coupons-order-regression.log）。真实渠道API支付/并发MySQL尚未验收，未部署。耗时未记录。

2026-11-30 T103完整Java回归21项通过（49.080秒，coupons-order-regression.log）。结算券可用性分页接口已编写：本人AVAILABLE/LOCKED/EXPIRED券逐张试算返回available、优惠/应付/quoteHash或reasonCode，不把依赖故障当业务原因；新增商品范围门槛与报价变化测试。后续仍需真实MySQL HTTP/并发、前端、抢券及秒杀。耗时其余未记录。

2026-11-30 T103真实Java/MySQL验收探针已编写：40用户并发争5张，核对到账/额度、原请求重放、双单锁券拒绝、释放后再用、旧关闭事件、重复核销与退款保留USED。测试仅访问coupon_test隔离库，临时Java容器复用网络，私有凭据临时0600文件后删除。WSL测试类/依赖编译中，尚未执行成功，不替代HTTP全链路。耗时未记录。

2026-11-30 T103真实Java/MySQL探针通过：40争5实际到账5、售罄35，原请求重放、双单锁券拒绝、旧关闭保护、重复核销及退款保持USED通过；原业务schema未改，证据coupons-database-probe.json。新增016站内通知迁移与有界outbox派发，SENT仅代表站内持久到账通知，查询/标读仅本人；后台维护接入，通知重试不再发券。新迁移/通知真实探针仍待执行，完整Java回归运行中。耗时未记录。

2026-11-30 T103通知验收结果：WSL真实MySQL迁移至016通过，新隔离库coupon_test_7461a5f9222149fb；实际Java探针再次40争5通过，连续drain两轮后该活动通知仍恰好5条（NOTIFICATIONS_ONCE断言），重放/双锁/释放再用/旧关闭/核销/退款验证通过。完整Java22项测试通过（50.786秒）。证据coupons-schema.json、coupons-database-probe.json、coupons-notifications-regression.log；均不替代HTTP和真实支付渠道验收。当前继续结算接口级验证与前端，抢券/秒杀仍未实现。耗时其余未记录。

2026-11-30 T103真实结算控制器探针已编写并启动：真实Sessions/Redis独立命名空间与MySQL隔离库，调用领券/钱包/可用券/试算/建单/重放/取消复用/模拟付款/退款，检查74900分实付和库存恢复。仅Servlet控制器直接调用，不冒称公网HTTP；不调用真实资金渠道。WSL测试类编译和探针执行中，未获得通过结论。耗时未记录。

T103结算探针结果：真实MySQL/Redis/身份与Servlet控制器闭环通过，79900分商品优惠5000分实付74900分，钱包及可用原因、建单重放、取消复用、模拟付款核销、退款不返券与库存恢复均通过。证据tests/reports/wsl/coupons-checkout-probe.json/.log。未覆盖真实支付出网、公网HTTP、前端或抢券/秒杀，继续实现。

2026-11-30 T103高峰抢券开始：新增coupon_claim.lua，在单Hash中Redis TIME窗口检查、版本检查、请求/用户去重、剩余额度预占与待投递事件一次HSET原子登记。ACCEPTED只代表处理中，不代表用户券到账；未设置生产账本短TTL。新增无Python redis依赖的Linux真实Redis40争5测试入口，执行中。C++入口/预热/relay/MQ消费者/补偿/秒杀仍待实现。耗时未记录。

T103抢券Lua结果：真实Redis40并发争5名额，5受理/35售罄、待投递事件5条，原请求重放、同用户新请求去重、跨用户盗用requestId拒绝通过。仅预占层，不表示MQ发券到账或容量验收。证据coupons-claim-lua.json。

2026-11-30 T103 C++抢券入口已编写：POST /api/seckill/coupons/claim接campaignId/requestId，复用auth/wrap限流黑名单、先登记扫描账本再Lua预占/AOF确认，结果未知不重扣；GET /api/seckill/coupons/result按本人校验查询。Lua新增可配置待发送上限，超过背压。WSL原生CMake/CTest执行中；预热、relay/MQ发券消费者/补偿及端到端仍未接通，不宣称抢券到账。耗时未记录。

2026-11-30 T103抢券预热边界：新增017活动运行版本持久表（未应用）、coupon_preload.lua与coupon_control.lua，PREPARING初始化后需后台DB发布再激活，重复预热只核对版本/初始快照且不覆盖剩余量或在途用户；STOPPED不可直接重开。真实Redis40争5及抢空后再预热仍0、不同epoch拒绝均通过。Java预热编排/MQ消费补偿尚未接通；C++原生编译仍在进行，未得通过结论。耗时未记录。

T103 C++结果：WSL原生CMake构建成功，CTest3/3通过（0.11秒）；仅配置/契约回归，HTTP抢券及真实MQ发券仍待验收。证据coupons-native-build.log。

2026-11-30 T103 Java抢券活动发布编排已编写：持久epoch→Redis PREPARING→DB ACTIVE→Redis ACTIVE→runtime READY；首次之后账本丢失拒绝自动重置，重复发布不覆盖在途。新增管理员flash/publish及flash/stop路由，普通state路由对FLASH拒绝USE_FLASH_CONTROL。停止保留预占，后续消费仍须终态校验/补偿。WSL编译中，017迁移及发布Saga真实重入尚待验证，MQ链路未完成。耗时未记录。

2026-11-30 T103真实发布Saga验证通过：迁移至017，新隔离库coupon_test_71b33c13c4a747cc；真实Cache/Redis/MySQL发布后预占，重发保持remaining0，停止拒绝新领，删除仅测试命名空间账本后拒绝自动恢复。原普通用券闭环同步再次通过，证据coupons-checkout-probe.log/.json（发布断言在探针内）。新增CouponReservedEvent严格契约及拒绝面额注入/事件标识冲突测试，WSL执行中；MQ消费者及补偿尚未完成。耗时未记录。

2026-11-30 T103抢券消费终态开始：新增018 reservation_results栅栏（未应用），CouponFlashConsumer把额度/用户券/outbox与成功终态同事务；失败持久终态阻止晚到重发，重复消息核对payload_hash。新增coupon_result.lua，仅DB提交后按原epoch/用户/请求/预占镜像，失败只回补一次，成功不回补，终态冲突拒绝。SQL领取结果增加失败终态查询。WSL编译中，MQ路由/relay/镜像任务和真实链路尚未接通。耗时未记录。

2026-11-30 T103 MQ消费路由已接代码：现有RocketPushReceiver按eventType分流优惠券/秒杀，优惠券事务提交后resolve及ACK，失败沿既有审计/重投，定时及管理员重放识别券消息。新增持久终态→Redis镜像恢复任务，成功/失败结果原样重试不再发券；优惠券维护异常独立记录lastCouponError，不阻断原订单过期维护。编译执行中，尚未完成真实MQ发券/补偿端到端验证，relay发送仍待接。耗时未记录。

2026-11-30 T103 C++可靠抢券转发接代码：PendingRelay新增coupon pending HSCAN，发送前Lua10秒短租，多实例/重复扫描抑制洪泛，崩溃只延迟重投；原reservationId/eventId及payload保留，发送确认不删pending/回补，DB终态镜像才清除。relay_worker新增优惠券活动和账本游标扫描，保持跨轮进度。WSL构建/CTest执行中，真实RocketMQ端到端尚未验收，不能宣称到账完成。耗时未记录。

2026-11-30 T103真实MQ构建准备：适配器不再固定SECKILL_RESERVED Tag，校验eventType及eventId/reservationId并支持COUPON_RESERVED；启用MALL_WITH_ROCKETMQ=ON官方SDK构建中，之前OFF构建不作为relay_worker验证。Lua实Redis测试新增发送短租/成功不补名额/失败只补一次/失败后新领保留/冲突终态拒绝，运行中。完整MQ业务链路尚未验证，耗时未记录。

2026-11-30 T103启用SDK构建发现nlohmann_json导入目标仅在seckill子目录可见，已在mq目录显式find_package修复，真实SDK重编译中。终态真实探针扩展至018迁移、Redis预占→Java消费成功/重放→镜像清pending且不补名额；用户禁用失败→恢复用户→旧消息仍FAILED→镜像只回补一次。实际测试执行中，不作为已通过或真实MQ投递证据。耗时未记录。

2026-11-30 T103官方RocketMQ启用构建完成（mall_relay_worker链接成功，coupons-rocketmq-build.log）；真实018迁移与终态探针通过，消费成功重放不增发、镜像清pending不补名额，禁用用户失败后恢复仍FAILED且回补一次。消息尚未真正通过Broker端到端，不能据此宣称真实投递通过。新增消费Redis原pending事件完整匹配核验，DB终态已存在的重放无需缓存仍返回原结果；重编译与探针回归执行中。耗时未记录。

2026-11-30：T103补齐优惠券管理读接口与API说明。WSL Maven编译及CouponAdminApiTest两项通过；未访问生产环境。耗时未记录。

2026-11-30：T103秒杀选券链路接码，WSL完整Java回归退出0、报价规则测试1项通过，真实隔离MySQL迁移至019通过。未进行生产变更，真实MQ和秒杀券状态闭环待测。耗时未记录。

2026-11-30 T103新增真实秒杀用券事务探针：覆盖活动价试算、前置快照重放、重复建单消费、金额快照/锁券、重复取消退券、模拟支付/退款保持USED及只退实付、券失效不按原价落单且数据库库存回滚。探针明确种入隔离Redis预占，不代替C++入口/MQ测试。目前因WSL连接WSAETIMEDOUT未执行编译及探针，不记通过；按此前用户授权重启WSL成功，Docker重启恢复进行中。测试runner新增运行前撤销旧结论、失败报告及0600私有诊断（密码脱敏），宿主Python语法检查通过，不替代WSL验证。耗时未记录。

2026-11-30 T103环境恢复及真实秒杀探针通过：用户此前授权范围内重启WSL/Docker，Docker29.8.2与测试MySQL/Redis健康；WSL test-compile成功，真实隔离库coupon_test_dc928b9998e74dc7探针通过。新增秒杀三场景覆盖活动价10000优惠1000实付9000、前置重放/消费重放、取消退券、支付后退款仅9000且保持USED、券失效后无订单且COMPENSATING/数据库库存未扣。证据coupons-checkout-probe.json中flashChecks.seckillTransactions=true，测试种入原Redis预占，明确不包含C++HTTP/MQ传输及真实支付。另新增秒杀可用券分页接口，编译/单测中。耗时未记录。

2026-11-30 T103秒杀券选项回归通过：WSL SeckillCouponTest及CouponQuoteTest共2项通过，包含SECKILL模式选项对未显式允许秒杀券返回COUPON_SECKILL_DISABLED。证据coupons-seckill-options-test.log及对应Surefire报告；完整MQ/前端/容量仍待完成。

2026-11-30 T103真实MQ探针开始：新增CouponMqProbe与scripts/test-coupons-mq.py，创建独立couponmq_ Topic/消费组/缓存前缀，临时Java和C++ relay容器连接现有测试网络；原生WSL新relay二进制已验证现有Ubuntu24运行镜像动态依赖可加载。探针走Lua预占→实际C++ relay→Broker→Java事务发券后ACK→Redis终态，断言到账1张及不误回补；不覆盖C++HTTP入口。当前编译/执行中，未记通过。不改既有Topic/业务schema，不删除业务卷。耗时未记录。

2026-11-30 T103首轮真实MQ链路通过：couponmq_5281bc1a274443e9独立Topic/消费组，实际C++ relay→RocketMQ→Java事务发券后ACK→Redis终态，到账恰好1张、pending清零、成功不回补通过，测试容器已移除。原生二进制与Lua只读挂载，数据库仍为隔离库。随后扩展提交后不ACK并等待Broker实际重投验证，新的测试运行中，未获得ACK丢失结论。耗时未记录。

2026-11-30 T103真实MQ ACK丢失验收通过：独立couponmq_e639c34997364ce3 Topic/消费组，实际C++ relay投递，Java首次提交MySQL后故意不ACK，Broker租约后实际重投；第二次消费返回同一用户券，最终仅1张，ACK后Redis pending清零且remaining仍0。证据tests/reports/wsl/coupons-mq.json（ackLossRedelivery=true）及coupons-mq.log；WSL/官方SDK/真实Broker，无HTTP入口或容量结论。临时容器已移除，私有凭据文件已清理，隔离Topic/数据保留诊断。技能现状文字改为引用PROGRESS，避免设计文档覆盖真实进度，quick_validate通过。完整T103仍进行中：C++HTTP、前端、客服只读、对账及容量/故障覆盖待补。耗时未记录。

2026-11-30 T103用户端优惠券页面接入：新增CouponWallet（领券中心/本人钱包状态筛选/到账通知标读/游标分页），公开领取与FLASH入口分流，未知结果保留原requestId，查询及重试不换键；接入商城路由、购物车导航和账号入口。新增CouponSelector展示本人可用券/不可用原因，选中后用后端报价展示商品合计、抵扣和实付，提交券ID/报价摘要并保持原建单幂等键；不选券兼容。WSL原生Node22.20.0类型检查/打包通过，浏览器fixture交互通过（领取断网后原请求重试、钱包、通知标读、选券及下单payload，1440/768/390无横向溢出），实际查看桌面及手机截图。证据coupons-web-build.log、coupons-ui/result.json及截图。浏览器发现并修复选券组件因父重绘反复请求导致卡在加载的问题；未冒称真实HTTP交易。仍待管理员发券UI、秒杀选券UI、全页真实HTTP联调、推荐最优券、客服只读/对账/容量等。未部署生产，耗时未记录。

2026-11-30 T103运营页面接入并验收：新增CouponAdmin与#/admin/coupons入口，含金额元→整数分精确转换、规则模板、活动草稿与发布/停止、FLASH沿原活动核对恢复发布、模板/活动分页、定向名单去重、持久批次ID、查询及失败项续跑、逐人原因。WSL原生Node22构建通过，管理员浏览器fixture验证通过（50.25→5025分、模板/活动/发布、断网原批次重试、名单去重、续跑、普通用户不展示且不调用管理员列表、1440/768/390无整页横向溢出），用户页浏览器回归同步通过；实际查看手机截图，窄表格在独立滚动区域。证据coupons-admin-web-build.log、coupons-admin-ui/result.json及截图。真实MySQL/Redis探针新增批次重放/续跑后仍仅2张券、额度2、名单去重及内容冲突拒绝，通过（coupons-checkout-probe.json flashChecks.batchIdempotency=true）。浏览器fixture与真实事务证据分别报告，不冒称真实HTTP管理页。秒杀UI、最佳券推荐、客服只读/对账及完整HTTP/故障容量待完成。未部署生产，耗时未记录。

2026-11-30 T103秒杀选券UI接入：CouponSelector复用普通/秒杀端点，秒杀按活动价试算，映射discountFen为统一展示字段，返回不支持秒杀等不可用原因。App确认弹窗展示选券/优惠/预计实付，核对中禁用抢购；发送前本地固定地址/券/报价并remember，避免前置响应未知后改变原请求。已发送buy继续原请求查询；仅尚未发送抢购的前置快照允许明确重新选择并建立新请求，不释放或重建已受理库存。WSL类型检查/打包通过，浏览器fixture新增秒杀选券、60000减5000实付55000、前置断网→刷新重开弹窗→同requestId/地址/券/hash重试→buy同ID通过，原普通结算/钱包/通知回归通过。证据coupons-seckill-web-build.log、coupons-ui/result.json（seckillPrepareUnknownReloadSameSnapshot=true）、seckill-390.png，已查看截图。仍非完整真实HTTP联调，推荐最佳券、客服只读、对账及故障容量等未完成。未生产部署，耗时未记录。

2026-11-30 T103全量最优券推荐首轮真实验证通过：后端单次集合排名全部本人AVAILABLE有效券，按当前适用金额/门槛/全场商品分类/秒杀开关及最低实付1分计算实际优惠，最大优惠优先、同优惠先到期再ID；选中后复核，状态变化不返回过时推荐。首屏options增加recommended，页面默认选择但允许不用券，不覆盖手动选择，跨页出现同券去重。真实MySQL探针建立52张券，将最优1000分全场券刻意放第二页，其余51张面额100000分但仅适用500分商品，仍推荐正确1000分；秒杀禁券和1分订单无零收益推荐通过。证据coupons-checkout-probe.json globalRecommendation=true。WSL前端构建及浏览器默认推荐/退出用券/普通和秒杀回归通过，coupons-ui/result.json recommendedDefaultAndOptOut=true。测试发现并修正MySQL LINES保留字及连接排序规则冲突，范围采用与Java一致精确比较。当前再跑完整Java及可重复探针，尚不表示容量或真实HTTP验收完成。耗时未记录。

2026-11-30 T103推荐最终回归：WSL完整Java测试退出0，Surefire汇总{'tests': 27, 'failures': 0, 'errors': 0, 'skipped': 0}；随后真实隔离MySQL/Redis探针再次通过，52券全量排名、批次/秒杀/退款/重放等通过。测试夹具UUID改为可重复运行的随机ID且最优券保持位于第二页。证据coupons-recommend-regression.log、coupons-checkout-probe.json；未进行生产变更。

2026-12-01：为DBeaver准备完整设计结构镜像和MySQL DDL，保留样例连接，验证40表/57外键字段/0业务行。实际执行迁移使用独立空MySQL数据库；运行库仅22表已分开记录。窗口自动控制受最小化状态影响，未声称已打开ER画布。耗时未记录。

2026-12-02 T103新增只读SQL快照对账入口scripts/audit-coupons.py及SQL参考，覆盖活动已发/券数、成功领取对应、锁券与订单、已用券与订单、订单金额及普通明细分摊。WSL已执行，结果见coupons-audit.log/json；测试库含人为故障夹具，异常需进一步定位，不自动修复，尚未完成支付事实/退款/Redis对账。耗时未记录。

2026-12-02 T103对账执行诊断：当前WSL Docker CLI/引擎不可用，宿主Docker管道也不存在，尚未执行SQL。新增运行前撤销旧报告、CLI/容器检查及超时/非零退出的结构化失败记录，实测输出MYSQL_CONTAINER_UNAVAILABLE，不能视为数据对账异常。已启动Docker Desktop等待恢复；仍未获得有效SQL对账结论。耗时未记录。

2026-12-02 T103对账继续：Docker Desktop实际状态starting（SessionID可查），引擎尚不可用。按当前001/004支付退款表结构新增秒杀USED券对应成功支付及金额、模拟退款不超过原实付两项只读检查；校验改为核对完整检查名称集合，避免少项或误项通过。Python语法检查通过，SQL尚待真实MySQL执行；普通订单支付、微信退款及Redis对账仍未完成。耗时未记录。

2026-12-02 T103只读对账首次有效执行：Docker恢复，8项SQL均执行成功；7项为0，successful_claim_without_coupon=1。只读定位为request_id=33333333-3333-3333-3333-333333333333/user1/campaign1，与scripts/test-coupons-schema.py故意插入的成功领取约束测试夹具一致，未创建用户券。未删除或修复该夹具，报告passed=false如实保留，证明能发现该不一致；不能宣称整个数据库对账通过。证据coupons-audit.json，诊断为只读。普通订单支付及完整退款/Redis检查仍待补齐。耗时未记录。

2026-12-02 T103对账扩展实测：新增普通USED券模拟/微信支付凭证、退款状态凭证、明细实付守恒，11项SQL真实执行，除已确认schema夹具缺券1条外均0。新增test-coupon-audit-detection.py，在coupon_test隔离库同一事务临时注入明细实付+1，真实检出1条后ROLLBACK，重新只读对账确认该项回到0；证据coupons-audit-detection.json、coupons-audit.json。仅证明这一负例检出与回滚，尚未完成Redis、支付渠道实际查询和完整故障验收。耗时未记录。

2026-12-02 T103 Redis只读原子账本对账：新增scripts/coupon-ledger-audit.lua，字段数量上限保护（超过拒绝，不扫描冒充通过），单次原子检查initial=remaining+PROCESSING+SUCCEEDED、pendingCount/待投递字段/处理中数量对应及未知状态。实际对已有真实MQ隔离账本couponmq_e639c34997364ce3活动10执行通过：initial1/remaining0/succeeded1/processing0/pending0。证据coupons-ledger-audit.json。只证明单个Redis账本内部守恒，不替代Redis/MySQL跨系统对账或容量/故障完整验收。未更改账本，耗时未记录。

2026-12-02 T103跨存储汇总对账实测通过：新增audit-coupon-cross-store.py，只读单个已收敛活动；Redis前后原子内部计数一致、processing=0、MySQL未镜像终态=0后，比较epoch/初始额度/已发/用户券数/成功终态数。对真实MQ隔离活动10执行通过：MySQL initial/issued/wallet/succeeded均1，Redis succeeded1/remaining0，未镜像0。证据coupons-cross-store.json。仅稳定活动汇总比较，不是原子分布式快照，也尚非逐reservation核对；仍需负例与故障容量及完整交付验收。未修改数据，耗时未记录。

2026-12-02 T103逐预占对账接入并实测：扩展有字段上限的Redis原子采样，私下读取请求集合，MySQL同一只读快照读取活动全部终态，逐request比较reservationId/userId/epoch/state/用户券ID/失败原因，并校验两侧请求集合完全相等；前后Redis请求内容变化也拒绝判稳定。对真实MQ活动10实测核对1条、差异0、汇总守恒通过，报告不输出完整请求明细。证据coupons-cross-store.json。仍为已收敛单活动检查，不是原子分布式快照；更多负例及完整HTTP/故障容量、客服只读等未完成。耗时未记录。

2026-12-02 T103客服只读工具第一步：新增query_coupons，继承当前auth并仅GET本人钱包，状态白名单/UUID分页，不接userId、领取或发券参数；纳入只读工具缓存分类。新增WSL工具权限边界测试，执行结果见coupons-support-tools.log。尚未接自然语言意图/计划/答复路由，不标客服完整接入完成。耗时未记录。

2026-12-02 T103客服只读接入继续：上一轮query_coupons工具边界WSL测试1项通过（18.73秒）。现接Decision query_coupons意图、批准计划及本人钱包答复；明确本人券查询走确定性只读路由，不因知识库兜底覆盖，不添加领取/发放权限。工具及推理回归运行中，结果见coupons-support-routing.log；自然语言端到端与实际Java鉴权联调仍待补。耗时其余未记录。

2026-12-02 T103客服会话测试结果：工具/推理回归9项通过（22.13秒）；新增真实LangGraph会话、业务HTTP替身验证本人券自然语言路由→query_coupons批准计划→认证GET钱包→程序化返回真实工具数据。结果：..                                                                       [100%]
2 passed in 22.94s。证据coupons-support-chat.log；不替代实际Java鉴权/真实模型联调。未新增领取或发券权限。

2026-12-02 T103客服优惠券展示补齐：Python程序化附加中文券状态与空页/更多页说明，不由模型推断适用性；前端按userCouponId分辨并展示面额、门槛、状态及钱包详情入口，修复原清单只显示标题及重复undefined key的问题。规划/反思沿用工具状态摘要，不传券明细。WSL前端构建和工具会话回归执行中，证据coupons-support-web-build.log/coupons-support-chat.log；尚未完成浏览器及真实后端联调。耗时未记录。

2026-12-02 T103客服展示回归已确认：WSL前端构建成功，会话工具2项通过（25.34秒）。检查会话历史组装仅取程序化answer而非data，新增下一轮模型调用不含本人券标题明细的回归断言，当前运行中，证据coupons-support-privacy.log。实际Java联调及浏览器客服展示尚待完成。耗时其余未记录。

2026-12-02 T103客服历史隐私回归结果：..                                                                       [100%]
2 passed in 25.20s；覆盖查询本人券后下一轮模型输入不含券标题明细，HTTP为替身，非真实后端联调。证据coupons-support-privacy.log。

2026-12-02 T103真实身份隔离探针扩展：CouponCheckoutProbe新增第二个真实注册/登录会话，校验其钱包不含前用户券、读取前用户claim返回404、普通用户查询运营模板返回403。WSL编译/真实MySQL/Redis/Sessions及Servlet探针运行中，尚待本轮结论，非公网HTTP或客服Python到Java联调。耗时未记录。

2026-12-02 T103真实双账号结果通过：WSL编译及真实MySQL/Redis/Sessions/Servlet探针退出0，realSessionIsolation=true，确认他人钱包隔离、他人claim404、用户读运营模板403；原结算/退款/批次/最优推荐/秒杀事务同步回归通过。证据coupons-checkout-probe.json。新增tests/reports/COUPONS-acceptance.md按原技能逐项区分证据与完整HTTP、故障容量等缺口，未将目标标为完成。耗时未记录。

2026-12-02 T103客服适用性工具开始：新增query_coupon_eligibility，只从当前auth真实购物车取SKU/数量，验证条数/参数后调用既有只读结算券选项POST，不接受模型价格/用户身份，不锁券、不建单。新增工具测试验证请求只携带SKU/数量、不带购物车价格。WSL测试运行中，尚未接意图/计划/不可用原因答复，不标完整完成。耗时未记录。

2026-12-02 T105本机商城结构漂移修复：复现用户“加购/结算报DEPENDENCY_UNAVAILABLE、重新查询无效”。核对`schema_migrations`发现本机`seckill-mall-stack`只到010，订单/客服/券代码却依赖011–019；`seckill-mall-tools:local`迁移镜像停留在13天前，且`migrate`一次性服务只在`up`时执行，重建订单镜像不会重跑迁移。订单日志显示`admin_mfa`/`support_cases`/`coupon_outbox`不存在与`Unknown column 'goods_amount_fen'`，均被统一映射成可重试503。重建工具镜像并执行迁移（001–019在册）；`Errors`改按错误性质决定可重试性（未知路由404 NOT_FOUND、`BadSqlGrammarException`→500 SCHEMA_MISMATCH，均不可重试，ERR记录`schema-mismatch cause=`）；`/health/ready`改查全部必需迁移并回传阻塞原因；新增`scripts/stack.sh migrate`；前端为依赖/结构类错误补中文提示；用WSL原生Node 22.20.0重建前端并重建网关镜像（`index-DbNHnyTu.js`）。验证：WSL `mvn -o -B verify` 31/31、`build-web-wsl.sh`退出0、真实HTTP登录/加购/结算/模拟支付全通、未知路由404、`reconcile-shop.py` CLEAN、真实Chromium 6/6（新增`tests/browser/commerce-cart-pay.mjs`）。C++/support镜像仍早于源码，FLASH抢券路径在本机栈返回404，已在报告列为未完成项。见[T105报告](../tests/reports/T105-stack-schema-drift.md)。耗时未记录。

2026-12-03 T106抢券完善与演示发券：先确认抢券代码早已实现（C++ `/api/seckill/coupons/claim|result` + 5 个 coupon Lua、Java 模板/活动/批次/发券/钱包、前端领券中心与钱包），缺的是部署与业务数据：本机 C++ 镜像停在 3 周前、券表全空、秒杀活动全部过期。重建 `seckill-mall-cpp:local` 并重建 `seckill`/`relay`；把 `renew-demo.py` 的固定家居标题选择改为“每个在售商品取库存最多且无未过期活动的 SKU”，续开 16 场七天活动（原实现对该 Nike 目录永远返回 No expired demo SKUs）；新增 `scripts/seed-coupons-demo.py`（按标题复用模板、按模板+模式复用活动、稳定批次 UUID 幂等定向发放），建立模板 1/2/3 与 PUBLIC/1、PUBLIC/2、FLASH/3、DIRECT/4，并把 40 张定向券发给全部 40 个启用账号，40 条到账通知、outbox 无积压；工具镜像纳入发券种子与券对账脚本，跨存储对账脚本增加 `--redis-container/--mysql-container`。验收：真实 Redis 抢券 40 争 5（5 受理/35 售罄、重放/重复/跨用户/epoch/租约为回补通过）、C++ 202→RocketMQ→Java 约 2 秒到账、公开领取幂等、结算 999→919 元并支付核销、券 SQL 对账 11 项 CLEAN、FLASH 跨存储对账通过、真实 Chromium 用户旅程 8/8、原商城 6/6 回归。期间误用 PowerShell `Get-Content/Set-Content` 改写两个源文件造成编码与换行损坏，已逐字重写并用语法与实跑复核；后续只使用编辑工具改文本。限制：未做数百并发整链路容量验证，秒杀用券仍默认关闭，support 镜像未重建。见[T106报告](../tests/reports/T106-coupons-demo.md)。耗时未记录。

2026-12-03 T106发布到GitHub：工作区此前累积大量未提交改动，本次提交两次（`feat(coupons)` 代码/脚本/部署/文档 261 文件，`test(reports)` 验收脚本与证据 434 文件），并把 `output/`（含个人简历）、`tmp/`、`.memsearch/` 加入 `.gitignore` 后再提交，未纳入任何密钥（对 528 个文件做过 `sk-`/私钥/口令字面量扫描）。推送时宿主 `https://github.com` 443 连接被重置/超时（`api.github.com` 可访问），改用可达的 `ssh://git@ssh.github.com:443/BluesABC/seckill-mall.git` 推送成功，`main` 与远端一致（3b4ed0e），并新增 `github-ssh` 远端便于后续推送。耗时未记录。

2026-12-03 T107本机support升级：先量化差距（容器`/app`仅4个py、无`knowledge_runtime.py`/`knowledge_lifecycle.py`、工具7个且`search_knowledge`/`coupon`零命中；当前源码工具10个）。用户要求不重跑知识评测、用现有最新发布包，因此先核对`deploy/knowledge-release`：索引634457bb、检索引擎4cc70114、校验器96a23857、生命周期5a24d2f3四者SHA256与`knowledge-evaluation.json`记录完全一致，模型均为deepseek-flash，报告136正例/84负例、evidence_recall 1.0、false_acceptance 0，故构建期`validate_gate`可直接通过。首次构建失败于`python:3.12-slim`——本机镜像加速源`docker.1ms.run`返回EOF，改为与Dockerfile.tools一致的固定版本`python:3.12.12-slim-bookworm`（本地已有层）。构建成功后在独立卷演练：首次启动把`/app/knowledge.sqlite`发布到`/data/knowledge/current.sqlite`并软链到`releases/634457bb….sqlite`，服务UP；随后删除演练卷。切换live容器保留`support-data`卷，升级前后对话18轮/6会话不变。验证：经网关真实问答“加入购物车会占库存吗”命中知识并给出`购物与账号说明/商品尺码与购物车/v2`引用；“我有哪些优惠券”intent为`query_coupons`并返回本人真实券；“七天无理由退货”因知识库无该政策而安全拒答；新增`tests/browser/support-knowledge-coupons.mjs` Chromium 4/4，商城`commerce-cart-pay.mjs` 6/6无回归。限制：发布包不进仓库，换机重建前须重新生成并评测索引；知识库缺退货政策类文档；知识回答多一次证据核验调用，未复测容量。见[T107报告](../tests/reports/T107-support-upgrade.md)。耗时未记录。

2026-12-03 T103恢复后先核对DSH提交4b0b82a及T105–T107报告：本机真实HTTP券旅程与support升级已有证据，保留这些修复，不沿用旧未联调结论。发现新增适用性解释的answer含私人券标题/事实，会被下一轮历史传入模型；新增private_coupon_response标记和model_history_answer，仅模型历史替换为无明细占位，用户端仍展示原结果。新增回归断言，WSL测试运行中，证据coupons-support-privacy-followup.log；尚未更新运行镜像，不声称已部署。耗时未记录。

2026-12-03 T103旧客服历史隐私兼容：新增识别旧版程序化券适用性答复前缀及含userCouponId的钱包结果，在构造模型历史时同样替换无明细占位，不写回或删除用户历史；新增旧格式、原记录保留及普通订单不误处理测试。WSL执行中，证据coupons-support-legacy-privacy.log；运行镜像尚未更新。耗时未记录。

2026-12-03 T103客服隐私修复联合回归：WSL优惠券工具/旧历史/原Agent订单确认/推理计划共40项通过（22.90秒），证据coupons-support-combined.log。开始构建独立候选镜像seckill-mall-support:coupons-privacy-20261203，复用既有知识发布包、构建期仍校验门禁；未覆盖当前运行镜像或切换容器。构建日志coupons-support-privacy-image.log，候选运行验证尚待完成。耗时其余未记录。

2026-12-03 T103构建环境诊断：宿主Docker Desktop状态查询失败且LinuxEngine管道不存在，确认Desktop当前未运行；已调用desktop start，未重启WSL或删除卷。按DSH T106/T107已提交报告更新COUPONS-acceptance.md中的HTTP/用户旅程/客服工具/本机CLEAN证据，同时保留容量/故障及新增隐私镜像运行验证缺口。耗时未记录。

2026-12-03 T103候选构建继续：实际构建会话59767仍在依赖下载，无失败结论；新增check-coupon-support-image.py，规划无网络/只读根/无业务卷容器核对agent/reasoning源码SHA256及三类新旧券历史脱敏、只读工具清单。WSL脚本语法检查通过，镜像检查需待构建成功后执行，不能以脚本存在视为通过。耗时未记录。

2026-12-03 T103候选镜像构建与隔离验证通过：同构建session59767退出0，生成seckill-mall-support:coupons-privacy-20261203（manifest 6804343e55da564e8e6ee3e63b5c6112a9e5c09374c9bc6e6713de79d1f6d0f7），构建期既有知识发布包门禁通过。WSL运行check-coupon-support-image.py退出0，在无网络/只读根/无业务卷容器中验证agent/reasoning SHA256与源码一致、三类新旧券答复历史脱敏及只读券工具，无领取/发放工具。证据coupons-support-image-check.json及构建日志。当前stack-support仍运行seckill-mall-support:local，未切换；服务启动及真实请求验证待完成。耗时未记录。

2026-12-03 T103独立启动检查未通过：候选容器在独立tmpfs数据、无网关切换条件下readiness超时（coupons-support-startup.json），临时容器及配置已清理。新增失败私有日志保留/环境值脱敏，下一轮定位启动门禁；不将镜像import通过视为服务就绪。当前业务服务未改，耗时未记录。

2026-12-03 T103候选启动诊断进展：候选Uvicorn实际运行，ready503；旧stack-support与stack-order同为unhealthy，订单本机/health/ready也5秒无响应。进一步只读检查stack三台Redis容器均Exited(127)，其余MySQL/Broker健康，说明存在共享依赖故障，尚不能归因候选镜像。启动探针已终态失败并清理临时容器，下一步检查Redis退出原因；未修改业务卷/网关或切换旧客服。证据coupons-support-startup.json及本轮Docker状态。耗时未记录。

2026-12-03 T103本机依赖恢复：Redis旧容器State.Error明确为WSL启动脚本绑定挂载初始化失败（文件/目录类型不符），并非已证实的数据损坏；宿主脚本存在，docker start原三个Redis容器成功，保持原卷及原启动脚本，无重建账本。随后发现三哨兵同为127，已启动原哨兵容器；角色/就绪状态待验证，未清库、未强制指定新主。耗时未记录。

2026-12-03 T103候选真实请求验证：在独立tmpfs客服存储中注册/登录本机Java测试账号，HTTP请求候选查询本人券并核对隐私标记、空钱包说明及审计无写工具；此前精确一次只读调用断言不成立，改为全部审计均成功query_coupons（不允许任何写操作），保留真实调用证据。最新结果：{
  "passed": false,
  "status": "FAILED",
  "errorType": "RuntimeError",
  "reason": "AUTHENTICATED_COUPON_CHAT_FAILED",
  "privateDiagnostic": "/tmp/coupon-support-start-error-92te22t2.log"
}。该范围不替代非空券、历史升级或完整容量验收；未切换网关。耗时未记录。

2026-12-03 T103候选真实HTTP本人券请求通过：审计失败原因确认为同表含chat/ACCEPTED受理事件及query_coupons/OK工具事件，非重复查询或写操作；检查显式允许该受理事件且必须存在成功只读券工具，不允许其他工具/状态。重跑退出0：候选ready200、真实Java注册登录/钱包查询、隐私标记/空页答复及审计通过。证据coupons-support-startup.json。独立tmpfs已清理，账号会话已注销，网关未切换；非空券/旧会话升级与容量仍需验证。耗时未记录。

2026-12-03 T103中断恢复检查：原进程20548句柄已不存在，报告明确FAILED/TimeoutExpired，不重复声称运行中。WSL临时诊断文件已不存在且Docker CLI暂不可用。发现探针外层docker exec统一30秒短于内部两轮HTTP各60秒，现仅将聊天子进程等待预算设为180秒，其他命令仍30秒；这不是服务性能通过证据，非空钱包测试仍未通过，需环境恢复后重跑。耗时未记录。

2026-12-03 T103重跑前状态复核：Docker本次冷启动后六个Redis/哨兵容器再现Exited127，已按原容器先哨兵再Redis启动成功，未重建卷/账本。候选真实非空钱包脚本重新运行，等待依赖就绪及真实HTTP结果。冷启动挂载故障为复现的运行缺陷，尚未永久修复。耗时未记录。

2026-12-03 T103候选非空钱包真实联调通过：Redis三节点healthy后候选ready200，测试用户真实Java公开领取一张券，客服同会话再次查询返回相同userCouponId/AVAILABLE/中文待使用，空钱包及非空钱包、隐私标记和只读工具审计均通过；脚本退出0，证据coupons-support-startup.json（nonemptyWalletMatchesClaim=true）。候选tmpfs及容器已清理，测试会话注销，网关及原客服卷未改。仍不包含旧会话镜像升级/切换、并发容量和完整故障验收。耗时未记录。

2026-12-03 T103旧库兼容演练：只读在线备份当前客服SQLite至700私有临时目录，候选容器无网络/只读根，在tmpfs副本上Agent初始化，比较turns原文摘要及会话/消息数量；临时快照结束删除，原业务库未迁移。结果：{
  "turns": 24,
  "conversations": 6,
  "historyDigest": "e2d1fb66e38ff54048b3366b8ef8320b89ad28a50a16c8dd8d827f4ada0a4a1e",
  "passed": true,
  "sourceUnchanged": true,
  "scope": "candidate Agent initializes copied database; excludes live cutover and model readiness"
}。此演练禁用模型核验，仅证明状态库初始化兼容，不替代完整服务切换。耗时未记录。

2026-12-03 T103切换准备：support-backup新增可选源容器参数（保持云端默认），补失败阶段/异常类型/errno诊断。首次项目Windows挂载目录在DIRECTORY_SYNC因PermissionError13失败，不能视为完整备份；改用WSL Linux私有持久目录/home/lzh/.local/state/seckill-mall/coupon-support-backups，结果：{"event": "support_backup", "status": "FAILED", "stage": "DIRECTORY_SYNC", "errorType": "PermissionError", "errno": 13}
。尚未切换运行服务，备份恢复核验仍待执行。耗时未记录。

2026-12-03 T103备份失败根因修正：实际错误是目录fsync之后record写默认/var/lib系统状态目录被拒绝，非已证实的Windows或ext4目录同步故障；已增加STATUS_RECORD阶段及--status-directory（默认保持云端路径），本机使用专属用户目录。真实备份重跑OK，24轮客服库及知识索引/manifest已600保存；校验备份SHA256并复制恢复临时SQLite，integrity_check=ok、turns24，知识库完整性ok。证据coupons-support-precutover-backup.log、coupons-support-backup-restore.json。原服务未切换，未作完整服务回退演练。耗时未记录。

2026-12-03 T103本机客服切换：预检compose环境与当前容器一致、/data仍为seckill-mall-stack_support-data，候选镜像及原镜像ID已记录，保留before-coupons-privacy-20261203回退标签。仅up --no-deps --no-build support，候选已切换；容器内真实ready200，原消息24轮保持。证据coupons-support-cutover-preflight.json、coupons-support-cutover.log。尚需网关请求/完整历史摘要及回退演练，未改云端或删除卷。候选通过临时override指定，默认local标签尚未更新，需后续固定运行配置。耗时未记录。

2026-12-03 T103本机切换后真实验证：切换后旧24轮内容摘要e2d1fb66e38ff54048b3366b8ef8320b89ad28a50a16c8dd8d827f4ada0a4a1e与切换前副本一致；经127.0.0.1:18080网关真实注册/登录→本人券空页→读取会话历史通过，private_coupon_response标记保留，测试会话已注销。证据coupons-support-gateway.json；新增测试会话会增加当前消息数，不据此误判旧历史丢失。已将验证过候选同步seckill-mall-support:local，原before-coupons-privacy-20261203回退标签保留。未改云端，完整回退/冷启动/容量验收仍待完成。耗时未记录。

2026-12-03 T103冷启动挂载修复候选：新增Dockerfile.redis-sentinel固定原Redis7.2.11，将两启动脚本内置并归一LF/构建期sh -n；compose.sentinel中六服务采用该镜像，移除宿主脚本绑定，命名数据卷/静态IP/角色判定脚本保持。WSL实际构建成功，无网络容器两脚本sh -n及Redis版本检查通过，Compose合并config --quiet通过。证据coupons-redis-image-build.log、coupons-redis-image-check.log。尚未替换当前六容器，也未验证真正Docker冷启动，不能标故障已修复上线。耗时未记录。

2026-12-03 T103 Redis内置脚本隔离恢复测试启动：新增test-coupon-redis-image-recovery.py，在独立随机Compose项目/专用网段启动3Redis+3Sentinel，核对无bind挂载、写测试标记并等待副本一致，强制重建六容器后复核持久标记和角色；结束仅down自建项目，保留测试卷，不操作业务栈。WSL执行中，证据coupons-redis-image-recovery.log/json；不是Docker/WSL冷启动或业务故障转移验收。耗时未记录。

2026-12-03 T103业务Redis更新前RDB备份：两哨兵一致报告当前主172.30.85.201（与此前203不同，已按实时角色确认而非沿用旧值），ROLE=master；redis-cli --rdb导出一致快照、redis-check-rdb通过，复制至WSL私有目录600并核对前后SHA256、再次核对主地址一致。结果：{
  "passed": true,
  "primary": "172.30.85.201",
  "sha256": "4d14e2d6b7d6446f71a2b179cf9ba887f0b9e2cb6bc4c255d7a397255f99ec15",
  "bytes": 11318,
  "file": "/home/lzh/.local/state/seckill-mall/redis-backups/coupon-backup-077dc250e8ff42f1b7af82839d2549b8.rdb",
  "redisCheckRdb": true,
  "scope": "consistent point-in-time RDB; later writes not included; restore drill pending"
}。未替换业务容器或重置名额；快照后写入不包含在备份内，实际恢复演练待完成。耗时未记录。


2026-12-03 T103：核实隔离RDB恢复报告passed=true，加载47个DB0键、源哈希不变、无网络且未改业务实例；仅证明快照可加载，不代表完整Sentinel恢复或业务回滚。补充mall-coupons/references/completion.md收尾执行顺序。证据：tests/reports/wsl/coupons-redis-backup-restore.json。业务节点更新、冷启动、整链路容量与故障验收仍待完成；耗时未记录。


2026-12-03 T103生产验收复核：本机业务库11项SQL只读对账、活动3的8条逐预占跨存储核对、项目WSL虚拟环境真实客服网关/历史复测均通过。完整生产门禁未通过，任务仍进行中；报告tests/reports/COUPONS-production-acceptance.md列明命令、依赖失败重试与剩余要求。耗时未记录。


2026-12-03 T103并发事务子阶段完成：真实隔离MySQL/Redis的24轮MOCK支付/取消同时竞争通过，支付胜10轮、关闭胜14轮；每轮校验订单/券/库存一致、胜方重放事件总数不增加、退款后库存恢复。WSL Maven test-compile及真实checkout探针退出0。证据tests/reports/wsl/coupons-checkout-probe.json的paymentCloseRace与coupons-payment-race.log。仅Servlet控制器与MOCK事务，不包含真实微信关单竞争、HTTP/MQ容量或完整生产验收；T103继续进行中。耗时未记录。


2026-12-03 T103秒杀HTTP用券阶段进行中：新增scripts/test-coupon-seckill-http.py，覆盖真实验证码/凭证、选券前置、C++抢购、异步订单查询、冻结实付、MOCK支付重放及USED校验。WSL实际运行在管理员登录处401；本地env及运行订单容器配置均未能认证，未重置账号、未绕过鉴权，也未执行模板创建或抢购。报告tests/reports/wsl/coupons-seckill-http.json为失败；不能称全链路通过。需提供有效管理员配置后继续。耗时未记录。


2026-12-03 T103管理员登录排查完成：部署文档已有本机当前演示凭据，环境变量仅首次bootstrap不覆盖已改密码。真实登录ADMIN、管理员券列表200、注销200；未重置账户。HTTP秒杀用券脚本增加进程环境覆盖后，真实C++→RocketMQ→Java建单通过，优惠100分、实付99800分，重复MOCK支付及钱包USED通过。证据tests/reports/wsl/coupons-seckill-http.json。仍未覆盖券失败全链路、容量故障、真实资金和完整回退。耗时未记录。


2026-12-03 T103优惠券交互修复：查询只使用已存原requestId，不再为纯查询创建新ID；CLAIM_NOT_FOUND显示中文原因与原请求重试指引，不删除未知请求；卡片显示查询中/结果，到账提供钱包链接并隐藏重试按钮。顶部工具栏和主导航新增领券中心入口，移动操作区换行。WSL类型检查/Vite构建、coupons-ui浏览器回归通过并检查390px截图。Docker原始构建遇镜像源403，改用原本机Nginx镜像加WSL构建静态资源生成镜像，仅重建本机gateway，保留before-coupon-feedback-20261203回退标签；云端未改。证据coupons-feedback-build.log、coupons-feedback-browser.log、coupons-feedback-local-image.log及coupons-ui/result.json。截图中已有原请求的CLAIM_NOT_FOUND可能表示此前未提交成功，不能据页面断言后端丢券。耗时未记录。


2026-12-04 T103云端部署：迁移015–019与匹配order/seckill/relay已发布，数据库备份和旧镜像回退配置保留，未重建MySQL/Redis/support。真实网关公开领券幂等、FLASH经MQ到账、钱包一致、普通结算抵扣100分、重复MOCK支付及退款不返券通过；云端11项SQL对账违规0，mall TLS健康、study200。证据tests/reports/COUPONS-cloud-backend-release.json、COUPONS-cloud-http.json、COUPONS-cloud-audit.json。生产容量、故障恢复、真实支付与完整回退演练仍未完成，T103继续进行中。耗时未记录。


2026-12-04 T103云端展示整理：核对云端4商品/60SKU与本地21商品/22SKU，属于独立数据库与后续导入差异，不能直接复制测试数据或覆盖库存。经管理员真实API停止4个Cloud release acceptance测试活动（保留已领券），创建并发布中文运营活动5/6/7：无门槛20元、满300减50、限时满500减80；秒杀默认禁券。管理员现有登录验证成功，未重置密码。耗时未记录。


2026-12-04 本地数据库连接修复：启动Docker Desktop，新增deploy/compose.database-local.yml，仅回环13306映射mysql3306；只重建mysql，沿用seckill-mall-stack_mysql-data，健康通过，mall账号查询goods=21。DBeaver使用127.0.0.1:13306/seckill_mall、mall及deploy/.env.stack中MYSQL_PASSWORD。后续需要此连接时Compose带该覆盖层，否则普通up可能撤销端口映射。未改云端。耗时未记录。


2026-12-04 商品目录同步（G01/G03，AI，完成）：按用户导出的CSV补齐云端12款、12个SKU，经管理员API执行。每个新演示SKU独立初始库存1，Alphafly 4沿用来源空尺码；同步前核验12张云端WebP并生成私有MySQL备份，核验gzip和SHA256。同步后目录共16款、72个SKU，原60个SKU及关联目录字段对照一致，公共目录包含所有新增款。映射及结果见build/private/catalog-cloud-result.json。耗时未记录。


2026-12-04 本地尺码同步（G01/G03，AI，完成）：恢复原本机Redis/Sentinel及网关容器后，在WSL通过管理员API补齐云端独有的55个尺码SKU。原17个启用SKU的记录与库存对照一致，新增SKU各1件未分配演示库存；两端16款、72个启用SKU的逐款尺码集合一致，本机四款公开详情接口复核通过。证据build/private/catalog-local-sizes-result.json。耗时未记录。


2026-12-04 云端商品属性同步（G03）：经管理员API将 Nike Alphafly 4（云端SKU 61）更新为EU 42、跑步、白 / 荧光黄；商品详情API复核通过，标价99900分和未分配库存1件沿用原值。证据build/private/catalog-cloud-alphafly-update.json。耗时未记录。


2026-12-08 T108，AI：检查商城和学习平台仓库及现有云服务，在独立worktree提交流水线草案，保留主工作区既有改动。安装两个限定sudo项目的SSH账号、固定服务器主机公钥，配置GitHub Secrets、受保护main及production分支限制；无业务容器变更。WSL11项发布门禁、66项客服测试通过，actionlint及源码密钥扫描通过，云端迁移19/8与本地一致。实际GitHub CI待结果，发布关闭；耗时未记录。
