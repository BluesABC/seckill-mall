# 迭代进度

本文件是唯一阶段进度真相源。目录和设计草案不算代码实现；验收完成需要命令与证据。

| 阶段 | 状态 | 关联任务 | 已有证据 | 下一步 |
| --- | --- | --- | --- | --- |
| S0 骨架与核心契约 | 完成 | T001/T002/T010–T012 | V001、V002；C++3检查、Java测试/实进程、Vue构建、静态契约检查 | 等待下一阶段指示 |
| S1 数据与缓存 | 完成 | T013 | V004及S2期间回归28项/AOF恢复通过 | 为HTTP/后续订单提供存储 |
| S2 C++秒杀服务 | 完成 | T021 | V005：真实HTTP/Redis23项、CTest3/3，S1回归通过 | 等待进入S3 |
| S3 RocketMQ集成 | 完成 | T022a | V006：真实官方SDK六项/重试/DLQ/崩溃恢复，WSL退出0 | 下一阶段S4 Java事务订单 |
| S4 Java订单 | 完成 | T020/T022b/T023 | V007：真实业务22/22、S3/S2/S1回归与AOF恢复，WSL退出0 | 下一阶段S5精品商城前端 |
| S5 前端与运动主题修订 | 完成 | T025/T026 | V008历史基线；V009：UI_Skill/六图参考、WSL浏览器16/16、真实尺码/清单与SQL守恒 | 下一阶段S6部署 |
| S6 部署 | 完成 | T024 | V010：源码容器/干净卷10项、守恒/重启、生产页面与WSL回归；公开GitHub已上传 | 下一阶段S7 |
| S7 验证收尾 | 完成 | T030/T031/T040 | V011：WSL真实故障10项、容量/恢复/限流13场景；976/976订单持久化、最终只读对账CLEAN；S2 23/23、S1 28/28与AOF恢复回归通过 | S8专项恢复验收 |
| S8 消费者优雅恢复 | 完成 | T041 | V012：关闭等待20秒与30秒容器宽限匹配；优雅重启真实订单3/3，10.970/12.212/14.510秒落库可查，consumer关闭无超时，三次只读对账CLEAN | 下一阶段S9公共目录分页 |
| S9 公共目录分页 | 完成 | T042 | V013：WSL浏览器17/17；105件API分页24/24/24/24/9，分类/价格/排序、编码查询、非法参数与无重复通过 | 下一步由用户确定 |
| S10 静态商品图优化 | 完成 | T043 | V014：四张在用图8,493,658 B→433,276 B（94.9%减少）；WSL资源检查0、商城浏览器17/17、真实交易与SQL守恒通过 | 下一步由用户确定 |
| S11 RocketMQ强制终止恢复诊断 | 完成（根因未解决） | T044 | V015：默认配置基线+回滚后3/3均最终CLEAN；30秒Proxy配置无改善并已撤回 | 继续围绕Consumer重连和队列分配采集根因证据 |
| S12 非视觉验证码替代 | 完成 | T045 | V016：C++/Redis 24/24、两套CTest 3/3、商城浏览器17/17、屏幕阅读器题真实RocketMQ/MySQL交易和SQL守恒通过 | 后续S13已改进Consumer强停恢复 |
| S13 RocketMQ强停消息恢复 | 完成 | T046 | V017：识别60秒消息不可见期；调`defaultInvisibleTimeMills`为30秒后真实订单恢复8.539/50.979/52.755秒、库存对账CLEAN 3/3 | 本机验收完成；生产恢复SLA/HA目标待明确 |
| 临时生产目标 v0.1 | 已冻结（暂定） | — | [基线文档](BASELINE-TARGETS-v0.1.md)：容量/SLO/HA/TLS/支付/a11y目标、置信度、复查条件与上线门禁；未构成生产承诺 | 等待业务/平台补充P0输入，后续复核为v0.2 |
| S14 C++线程扫描 | 完成（容量门禁未达标） | T047 | V019：六档线程各三轮，18/18轮64订单持久化且对账CLEAN；入口改善，订单P95仍超3秒 | T050：优化热点库存行/订单消费者争用，再复测持续容量 |
| S15 运动鞋多尺码SKU | 完成 | T049 | V020：WSL S4 23/23、S5 Chromium 17/17、S6源码容器10/10；4款鞋/60个SKU和独立活动，真实交易、按码库存与重启持久化通过 | 多尺码业务已交付 |
| S16 异步订单持续容量诊断 | 完成（容量门禁未通过） | T048 | V021/V022：15 QPS×30分钟两轮均未达标。32工作线程/128排队：20,356/27,000 HTTP 202、5xx 24.6%、接口P95 17.1秒；64/512：16,230/27,000 HTTP 202、5xx 39.9%、出现1,016次BACKPRESSURE。两轮库存最终CLEAN但outbox排空均超过600秒；64线程/512排队的60秒短测900/900通过不能替代持续门禁 | T050：解决单SKU写锁与订单outbox吞吐；容量门禁保持未达标 |
| S17 持续容量修复 | 完成（本机专项门禁通过） | T050 | V023：27,000/27,000 HTTP202、5xx 0、接口P95 159ms、订单可查P95 1188ms/P99 1322ms；27,000笔持久订单，响应收齐后27.4秒内outbox排空且库存CLEAN；WSL S2 27/27、S3 7/7、S4 25/25 | 后续混合业务旅程容量另验 |
| S18 容量门禁自动化 | 完成 | T051 | V024：独立校验器、WSL入口、7项工具检查；完整真实长测通过，短测/历史失败报告被拒绝 | T052：混合旅程与突发验收 |
| S19 混合用户旅程与突发 | 完成（本机指定工况通过） | T052 | V025：27,000次背景读/30分钟+64条完整旅程；48笔模拟支付、16笔自然15分钟关闭；buy P95 69ms、订单可查P95 318ms；64人突发库存64/32分别64/32订单、后者32次售罄，五场只读对账CLEAN | T053：64人瞬时请求长尾复核与定位 |

## 验证记录

- V027，2026-10-19：[T056 README图片修复](../tests/reports/T056-readme-images.md)。确认旧预览PNG本身缺少商品图，改用已跟踪且人工查看完整的desktop-home.png；响应式截图增加商品卡和资源就绪检查，WSL静态夹具4/4及mjs语法通过。本次是展示修复，不新增业务阶段或完成S20验收。

- V026，2026-10-19：[T055注释维护](../tests/reports/T055-code-comments.md)。132个自有源码/脚本/测试/部署文件补充242处中文注释，新增[源码阅读指南](CODE-READING.md)与后续注释约定。以开工工作区快照逆向核验，移除新增注释后完整内容不变；WSL C++/RocketMQ编译及CTest3/3、Java编译/健康测试1/1、前端类型检查/打包、39份Python AST、7份Lua词元/语法、23份Bash语法、21项门禁工具单元及本地链接通过。此为可读性维护，不新增业务阶段，也不将尚未收尾的S20标为完成。

- V001，2026-10-12：项目初始化检查记录于 `tests/reports/project-initialization.md`。涵盖目录结构、九份文档、skill 格式与本地链接、父工作区旧商城入口移除。
- V002，2026-10-12：[S0验收](../tests/reports/S0-acceptance.md)记录工程构建、核心契约及环境限制。
- V003，2026-10-12：[WSL兼容性更新](../tests/reports/wsl-compatibility.md)：新增后续WSL必测要求与入口，C++3/3通过；完整模式环境前置未满足，未宣称全平台验收。
- V004，2026-10-12：[S1验收](../tests/reports/S1-acceptance.md)：补齐WSL环境，全套骨架检查通过；MySQL8.4.11/Redis7.2.11真实集成28项及AOF SIGKILL恢复通过。RocketMQ选择已确定，集成待S3。
- V005，2026-10-12：[S2验收](../tests/reports/S2-acceptance.md)：C++HTTP/真实Redis23项通过、CTest3/3，S1回归28项+崩溃恢复通过；生产MQ适配未接通。

- V006，2026-10-13：[S3报告](../tests/reports/S3-acceptance.md)。WSL环境中断已恢复，最终真实MQ六项通过，C++CTest3/3、Java健康测试与构建通过；S2/S1回归证据见报告。单Broker非HA，无MySQL订单事务。

- V007，2026-10-13：[S4报告](../tests/reports/S4-acceptance.md)。Java认证/商品/活动/事务订单/MOCK支付/关闭/outbox/回补与实际MySQL停机到DLQ恢复验证22项通过；最终消费资源配置已复验，S3六项、S2二十三项、S1二十八项/AOF恢复回归通过。最终重启投递延迟85.446秒，生产恢复SLA待S7。

- V008，2026-10-13：[S5报告](../tests/reports/S5-acceptance.md)。拾间精品商城与真实认证/商品/验证码抢购/查询/订单/MOCK支付/管理页面完成；WSL浏览器14/14、SQL唯一订单/支付/库存守恒通过，截图人工复核。非视觉验证码替代、分页/图片优化及生产部署/容量待后续。

- V009，2026-10-13：[运动主题报告](../tests/reports/S5-sports-ui-acceptance.md)。用户指定UI_Skill和六张UI参考图，已实际查看并改成运动鞋品牌；Vue/Tailwind组件、003真实SKU属性/规格锁定、清单与秒杀场次实现。WSL浏览器16/16与SQL守恒通过；替代V008家居视觉，V008验收保留历史。

- V010，2026-10-13：[S6报告](../tests/reports/S6-acceptance.md)。完整源码构建/独立干净容器10/10（62.342秒）、库存守恒、正常整栈重启、生产页面桌面/手机/9图/零控制台错误通过，最终入口退出0；S2接口23项/CTest3与S1存储28项回归通过。MOCK/单Broker/容量/恢复SLA边界保留，公开仓库交付不携带本机密钥。

- V011，2026-10-14：[S7报告](../tests/reports/S7-acceptance.md)与[容量基线](BENCHMARK.md)。WSL真实故障恢复/DLQ 10项，短容量/恢复场景13项；976笔真实接受/持久化订单，热点超额未超卖，最终只读库存对账CLEAN；Nginx标准40r/s静态探针200次返回200×91/429×109。12逻辑CPU/约8GB Docker本机探索，S2 23/23+CTest3/3、S1 28/28+AOF崩溃回归退出0。故障与DLQ分开完成，完整新卷入口未在本轮重复破坏/替换保留的S7证据卷；不承诺生产容量、HA或SLA。

- V012，2026-10-14：[S8验收](../tests/reports/S8-acceptance.md)。复现发现Java/Spring已健康后消息仍等待约74秒；旧SDK `consumer.close()` 五秒超时。将等待设20秒（Compose order宽限30秒），三轮优雅SIGTERM重启，真实消息10.970/12.212/14.510秒可查，无consumer close timeout，CLEAN 3/3。极短SIGKILL不在本修复承诺范围。

- V013，2026-10-14：[S9验收](../tests/reports/S9-acceptance.md)。公共商品目录新增服务端搜索/分类/价格过滤、排序和0起始分页（默认12、最大48），前端加载更多；WSL完整浏览器17/17，S7真实MySQL/API插入105款并按24页返回24/24/24/24/9，无重复，筛选/排序/六种非法输入通过，最终对账CLEAN。测试夹具以UTF-8十六进制写入中文，避免命令行字符集污染测试数据。

- V014，2026-10-14：[S10验收](../tests/reports/S10-acceptance.md)。使用固定Pillow 11.3.0 / WebP quality82、method6，从保留的原创PNG生成4张线上鞋图/主视觉；源文件8,493,658 B，发布图433,276 B，减少94.9%；无用的3张家居图也从Vite public发布目录移入源图归档。Ubuntu 24.04、WSL2资源生成/目录和单图预算检查退出0；完整S5商城浏览器17/17、Java verify、Vue生产构建、真实RocketMQ订单/支付/关闭、库存SQL守恒与185条文档链接/契约检查通过。

- V015，2026-10-14：[S11验收](../tests/reports/S11-acceptance.md)。Ubuntu 24.04.4/WSL2、真实S7 Broker/Proxy与MySQL；默认设置基线69.985秒，配置回滚后75.103/73.340/76.033秒，订单均最终PENDING_PAYMENT且只读对账CLEAN。30秒`channelExpiredInSeconds`实验三轮72.145–73.555秒，无改善并撤回；强制终止恢复仍是开放P1，未宣称解决。

- V016，2026-10-14：[S12验收](../tests/reports/S12-acceptance.md)。C++/Redis真实接口24/24、C++/MQ配置CTest各3/3、Java verify、Vue生产构建、商城Chromium17/17全部通过；第二笔真实文字题抢购经RocketMQ/MySQL建单并超时关闭，答案不下发，SQL核对2笔唯一订单/PAID1/CLOSED1/库存守恒通过。自动axe通过；NVDA/JAWS人工读屏未做。

- V017，2026-10-14：[S13验收](../tests/reports/S13-acceptance.md)。定位RocketMQ 5.3.2 Proxy的60秒消息不可见期；非因`channelExpiredTimeout`通道成员配置。设置`defaultInvisibleTimeMills=30000`后硬停订单服务，三轮真实受理订单8.539/50.979/52.755秒进入PENDING_PAYMENT且只读库存对账CLEAN；默认基线74.321秒。WSL真实Broker/Proxy/Java/MySQL，脚本退出0。生产SLA与HA未验证。
- V018，2026-10-14：[临时基线目标v0.1](BASELINE-TARGETS-v0.1.md)冻结为小规模试运行设计草案。所有暂定值有口径、依据、置信度和复查触发条件；低置信度项附验证方法。容量延迟目标未被当前S7本机报告证明，支付/HA/TLS/读屏上线门禁仍未通过。
- V019，2026-10-14：[S14报告](../tests/reports/S14-acceptance.md)与[S14容量数据](BENCHMARK.md)。WSL自有S7卷上扫描C++工作线程8/16/24/32/48/64，各3轮；18/18轮均64请求受理、64订单持久化、只读库存对账CLEAN。入口HTTP P95随线程增加而改善；32/48/64线程订单可查P95中位数4.272/3.155/3.525秒，超过暂定3秒。保留通用默认8，48仅本机诊断候选；15 QPS×30分钟未测，容量门禁未通过。

- V020，2026-10-15：[S15多尺码验收](../tests/reports/S15-acceptance.md)。管理员为鞋款新增独立尺码SKU，价格/运动类别/配色继承，库存独立；重复尺码受拒，前台只展示真实SKU，款式/活动卡去重。WSL S4真实API/交易23/23、S5 Chromium17/17、S6源码容器10/10；部署种子建立4款/60码/60场，真实订单与库存守恒、重种子保护和重启持久化通过。演示栈`seckill-mall-s15b`在`http://localhost:18100/`运行；测试数据卷独立保留。

- V021，2026-10-15：[T048持续容量诊断](../tests/reports/T048-acceptance.md)。为relay发布、Broker队列、Java消费/事务增加reservationId关联分段日志；修复Relay整本账本扫描造成的热点退化，改用活动pending集合；压测活动范围对账避免历史数据污染。15 QPS×60秒短测900/900受理并落库、5xx为0、门禁通过。15 QPS×30分钟提交27,000次，最终21,509笔请求和订单落库（约79.7%），全部outbox已发布且只读库存对账CLEAN；MySQL锁竞争触发重投递。持续负载门禁失败，且原压测进程在600秒清理等待超时后退出，逐请求HTTP/延迟数据未保存。后续不得用短测替代持续目标；T050先优化热点订单写入争用，并让压测报告在后台清理前原子落盘。

- V022，2026-10-15：T050定向诊断并重跑S16持续负载。[32线程长测](../tests/reports/wsl/t048-sustained-workers32-relay100ms-30m.json)：27,000提交、20,356 HTTP202、6,644次5xx、接受请求P95 17.123秒，订单20,499；阶段统计完整、事务P95 274ms、relay pending年龄P95 2.082秒，outbox排空超过600秒。[64线程/512排队短测](../tests/reports/wsl/t048-sustained-workers64-queue512-60s.json)900/900通过，接口P95 273ms、订单可查P95 1.310秒；[同配置长测](../tests/reports/wsl/t048-sustained-workers64-queue512-30m.json)27,000提交、16,230 HTTP202、5xx 39.9%、BACKPRESSURE 1,016次、订单19,250；relay pending年龄P95升至24.406秒、事务P95 459ms。两轮长测都最终库存对账CLEAN但未过容量门禁。增加入口线程/排队不能替代下游热行写锁与排空优化；逐请求checkpoint和恢复报告现可在等待对账超时后保留数据。

- V023，2026-10-17：[S17验收](../tests/reports/S17-acceptance.md)。32线程/128排队、4消费线程/4队列、12逻辑CPU/约8GB共享Docker/WSL环境，15 QPS×1800秒；27,000/27,000 HTTP202、5xx 0、接口P95 159ms、订单可查P95 1188ms/P99 1322ms；27,000笔持久订单，响应收齐后27.4秒内outbox排空且库存CLEAN。修复活动全账本读放大、后端空闲连接占用、冗余往返与outbox维护调度阻塞；严格库存/幂等/AOF约束保持。早期诊断失败和环境中断记录保留。通用默认仍8/128，未证明整站或生产容量。

- V024，2026-10-17：[S18验收](../tests/reports/S18-acceptance.md)。WSL一键入口检查自有栈/运行参数且不改卷，独立门禁忽略passed声明、核对计数/时长/延迟/覆盖/窗口/库存守恒；7项工具检查含7个门禁测试方法通过，短测及旧失败长测返回非零。最终真实27,000次长测通过独立门禁。

- V025，2026-10-17：[S19验收](../tests/reports/S19-acceptance.md)。27,000次背景读/30分钟+64条完整旅程；48笔模拟支付、16笔自然15分钟关闭；buy P95 69ms、订单可查P95 318ms；64人突发库存64/32分别64/32订单、后者32次售罄，五场只读对账CLEAN。真实登录/验证码/token、重复buy/支付、未修改15分钟过期时间；分接口P95、订单可查P95/P99及自然关闭观察通过独立门禁，工具6个测试方法通过。64库存单轮瞬时请求HTTP P95约1.20秒/P99约2.09秒，尚未宣称该突发延迟达标，登记PERF-002待T053复核。原测试参数已恢复，服务源码未改动；不代表15条旅程/秒或生产容量。

公开交付：[BluesABC/seckill-mall](https://github.com/BluesABC/seckill-mall)，PUBLIC、main，初始提交32f2a8d已核对远端一致。日常Compose项目已启动，localhost:18080就绪与四款商品读取通过；最终S6测试卷保留、测试容器已停止。

## 未确定事项

用户选择的本机探索预算为12逻辑CPU/约8GB Docker；生产流量目标、独立压测机、RocketMQ HA、生产部署与真实支付渠道仍待确定。SDK版本组合已固定；S4已验证真实事务业务与MOCK支付，S5前端/S6容器已验收。消费者强停恢复本机两轮稳定约51–53秒（V017），不构成生产恢复SLA；详见BUGS S4-005。

## 当前断点

CHECKPOINT: V036-T105本机商城结构漂移与错误分类修复完成（本机栈001–019迁移齐全、加购/结算/模拟支付浏览器闭环6/6）；最近已冻结业务阶段仍为S19，S20已有工作区改动与实测文件待正式收尾。
NEXT: 需要时用`bash scripts/stack.sh migrate`补齐迁移；C++（3周）与support（11-20）镜像重建需单独验收；T053接续S20突发接入证据，T054验证TLS隔离部署与证书轮换。
STATUS: T105完成；S0–S19阶段记录保留；S20与生产HA/SLA、TLS、真实支付及NVDA/JAWS人工实测尚未完成最终验收。

- V028，2026-10-23：T057演示续场完成，WSL单测3/3，真实管理API5场及C++活动状态5/5通过；见[报告](../tests/reports/T057-demo-renewal.md)。

- V029，2026-11-02：T058模拟支付完善完成；WSL真实交易26/26、页面夹具与源码容器更新/支付对账CLEAN通过，见[T058报告](../tests/reports/T058-mock-payments.md)。不涉及真实收款，不改变S20容量待办。

- V030，2026-11-02：T059本地商城核心闭环完成（普通购买/购物车/地址/合单/取消/超时/退款/物流/补货及秒杀履约）。WSL真实31/31、库存字段修正后定向5/5、合单/退款发货竞争1/1、真实浏览器与390/768/1440检查、本机源码部署与只读对账通过，见[T059验收](../tests/reports/T059-shop-completion.md)。S20容量待办与生产门禁不因此完成。

- V031，2026-11-02：T060微信Native接入代码本地验收完成；SDK安全5/5、独立MySQL替身13场景、原商城真实回归33/33、最终HTTP权限1/1及收银页面通过，本机默认MOCK。见[T060报告](../tests/reports/T060-wechat-native.md)。用户尚无商户号，真实支付/外部回调/退款与渠道账单联调未执行，生产支付门禁仍未通过。




2026-11-02 订单购买信息：普通结算后定位新订单，明确标注订单号、下单时间并展开收货信息；秒杀状态接口补充title/imageUrl/sizeEu/quantity/createdAtMs，详情显示商品、尺码、数量、时间。普通订单保留既有购买快照；秒杀商品名称/尺码为当前商品资料，金额与数量来自持久订单。关联G03/G13。验证见build/wsl/order-info-build.log。

2026-11-02：修复“我的订单”只显示秒杀订单的入口遗漏；统一合并普通/秒杀订单并按时间倒序，保留抢购请求查询入口。

- V032，2026-11-02：T062模拟收银台完成，落实用户明确的“创建待支付订单→方式选择→模拟微信二维码→模拟已支付→服务端成功”流程。WSL真实普通/秒杀定向集成1项、独立用户真实浏览器与390/768/1440截图、Java/前端构建及本机源码更新通过；QR展示不付款。见[T062验收](../tests/reports/T062-demo-cashier.md)。真实商户T061、S20及生产门禁状态不变。

- V033，2026-11-02：T063收货前置与订单删除完成。新秒杀在预扣前保存本人收货快照，消费者事务再核查并创建履约快照；终态订单逻辑删除、秒杀主动取消及单笔旧MOCK数据修复完成。本机指定订单模拟退款后隐藏。WSL CTest3/3、C++ HTTP27/27、Java/前端构建；商城全量首轮36项中34通过，2项旧夹具问题修正后定向3项通过；真实本机浏览器完整建单/取消/删除与刷新通过。见[T063报告](../tests/reports/T063-shipping-delete.md)。当前版本尚未重新验证30分钟容量，生产门禁不因此完成。

- V034，2026-11-03：T064 本地圆形头像、本人资料及商城知识库客服已更新到本机。WSL 资料接口认证和字段范围、浏览器客服问答通过。按用户选择，微信扫码登录待开放平台应用及回调域名，未启用。

- V035，2026-12-02：[T104 本机客服商品图与加购恢复](../tests/reports/SUPPORT-local-cart-image-fix.md)。定位本机18080仍运行旧网关/订单镜像：旧前端不含`product-picture`/`cart_choice`，旧订单`putCart`无条件要求`mode`，旧前端直连加购返回400；主栈未启用Python support。部署当前订单JAR与当前Lua、标记含图片/确认加购的前端镜像，并用`compose.support.yml`重建support/order/gateway；保留`pre-cart-fix`/`pre-chat-fix`回退标签，未清卷。`mvn -o -B verify` 27/27，接口无`mode`加购200、客服商品项含`imageUrl`、确认加购后购物车可见；真实Edge浏览器商品图与购物车图片均解码，容器healthy。仅本机，云端未改；Docker Registry镜像403/EOF，全量重建基础镜像仍受限。

- V036，2026-12-02：[T105 本机商城结构漂移与错误分类修复](../tests/reports/T105-stack-schema-drift.md)。用户报告的“加购/结算报 DEPENDENCY_UNAVAILABLE、重新查询无效”定位为运行栈结构漂移：本机 `seckill-mall-stack` 的 MySQL 只应用到 `010_seckill_checkout_delete`，订单/客服/优惠券代码依赖 011–019，且 `migrate` 一次性服务只在 `up` 时执行、`seckill-mall-tools:local` 停留在 13 天前。已补齐 001–019；`Errors` 改按错误性质决定可重试性（未知路由 404 `NOT_FOUND`、结构漂移 500 `SCHEMA_MISMATCH` 均不可重试，依赖故障保持 503 可重试）；`/health/ready` 改查全部必需迁移并回传首个阻塞原因（`MISSING_MIGRATIONS` 等）；新增 `scripts/stack.sh migrate`；前端补充中文提示并用 WSL 原生 Node 重建当前 bundle。验证：WSL `mvn -o -B verify` 31/31（含新增 `ErrorsTest` 4 项）、`build-web-wsl.sh` 退出 0、真实 HTTP 登录/加购/结算/模拟支付全通、未知路由 404、`reconcile-shop.py` CLEAN、真实 Chromium 6/6（`tests/browser/commerce-cart-pay.mjs`）。遗留：C++ 与 support 镜像仍早于源码，FLASH 抢券路径在本机栈返回 404；云端未改动。

- V037，2026-12-03：[T106 抢券完善、演示发券与秒杀续场](../tests/reports/T106-coupons-demo.md)。重建 `seckill-mall-cpp:local` 并重建 `seckill`/`relay`，`/api/seckill/coupons/claim|result` 在线；`renew-demo.py` 改为按“在售且无未过期活动”选品，续开 16 场七天活动（原实现只匹配旧家居标题，对当前目录永不生效）；新增 `seed-coupons-demo.py` 建立 3 个模板、2 个公开领取、1 个限时抢券、1 个定向活动，并把定向券实际发给全部 40 个启用账号（40 张 AVAILABLE、40 条到账通知、outbox 无积压）。验证：真实 Redis 抢券并发 40 争 5（5 受理/35 售罄，重放/重复/跨用户/epoch 全通过）、C++→relay→RocketMQ→Java 抢券约 2 秒到账、公开领取幂等、结算用券 999→919 元并支付核销、券 SQL 只读对账 11 项 CLEAN、FLASH 活动跨存储对账通过、真实 Chromium 用户旅程 8/8 与原商城 6/6 回归通过。限制：未做数百并发整链路容量验证，秒杀用券仍默认关闭，support 镜像未重建。代码/脚本/部署/文档与验收证据已分两次提交并推送至 GitHub（`main` 3b4ed0e）；宿主 `https://github.com` 被重置，改用 `ssh://git@ssh.github.com:443` 远端推送。

- V038，2026-12-03：[T107 本机 support 升级](../tests/reports/T107-support-upgrade.md)。客服镜像由 11‑20 旧版升级到当前源码：容器 `/app` 由 4 个源文件补齐为含 `knowledge_runtime.py`/`knowledge_lifecycle.py`/`start_support.py`，工具由 7 个增至 10 个（新增 `search_knowledge`、`query_coupons`、`query_coupon_eligibility`）。按用户要求复用既有知识发布包、未重跑评测：索引/检索引擎/校验器/生命周期四个产物SHA256与 `knowledge-evaluation.json` 记录逐字节一致，模型同为 `deepseek-flash`，评测报告 136 正例/84 负例、evidence_recall 1.0、false_acceptance 0，因此构建期 `validate_gate` 直接通过。基础镜像钉为 `python:3.12.12-slim-bookworm`（镜像加速源拉取浮动 `python:3.12-slim` 返回EOF）。先在独立卷演练首次发布知识索引，再切换 `support` 并保留 `support-data` 卷（升级前后对话 18 轮/6 会话不变）。验证：经网关真实问答命中知识并带引用、券问题走真实券工具返回本人券、无依据问题安全拒答、真实 Chromium 4/4、商城回归 6/6。限制：发布包不进仓库（换机重建前必须重新生成并评测索引）、知识库暂无退货政策类文档、知识回答多一次证据核验调用，未复测客服容量。


- 2026-11-03 T065：个人资料与退出入口移至顶部头像。客服浮标支持拖动和点击打开聊天。WSL 构建和浏览器悬停、拖动、问答实测通过。镜像源断开，本机运行容器使用 WSL 构建的静态资源。

- 2026-11-03 T066：双头像聊天界面及兼容 Chat Completions 的服务端接入已实现。WSL 前后端构建及模拟响应的双轮浏览器验证通过。等待服务商配置后联调并更新运行容器。

- T067：按电商导购提示词重写模型客服规则，接入公开SKU快照和回复长度兜底。真实模型联调仍需服务端配置。

- T069：客服改为可移动、可调整大小及可最小化的浮窗，保留会话和订单入口。WSL 构建、浏览器窗口操作与登录状态下模拟 HTTP 500 的知识库降级通过。已将前端产物同步至当前本机网关容器。

- 2026-11-05：模型客服已准备 Groq gpt-oss-20b 测试配置，保留 OpenAI GPT 配置示例。WSL 后端构建通过。已检查本机无可用模型密钥，真实服务调用及容器更新等待用户在本机配置密钥。

- 2026-11-08 T071：客服按名称、分类和尺码查询有货 SKU，确认数量后复用购物车接口。WSL 构建及本机浏览器实测确认前无写入、确认后 SKU 持久化和购物车跳转。

- Redis 主从复制配置及本机验收完成。现有主节点新增一个只读副本，独立卷和 AOF。WSL 验证复制在线、探针写入和删除同步、READONLY 拒绝写入及商城健康检查。当前同机异步复制，Sentinel 待后续演练。

- 2026-11-08：Sentinel 隔离演练完成。C++ 与 Java 支持发现新主节点。WSL CTest 3/3、Java verify 通过，真实商城强停后 20.88 秒恢复就绪与原会话，已同步的预留继续建单，原请求重放、新订单和取消回补通过。仅演练临时缩短 TILT 周期，生产接管及冷启动回切未验收。证据 tests/reports/wsl/sentinel-failover.json。

- 2026-11-08：Sentinel 隔离冷启动与受控回切验收通过。重复强停恢复 23.75 秒。全栈停止到就绪 103.30 秒，保留新主节点和原会话。回切至 redis 耗时 18.17 秒，三 Sentinel 视图一致，一主两从重新同步。回切使用演练 TILT 3000ms，结束恢复默认值。证据 tests/reports/wsl/sentinel-coldstart.json。

- 2026-11-08：日常商城切换至一主两从与三个 Sentinel。保留原数据卷，切换窗口 86.41 秒，2 笔秒杀订单和 15 个库存账本对账一致，两个副本复制探针与 HTTP 就绪通过。日常宿主机观察到 TILT，未做日常故障强停验收。证据 tests/reports/wsl/sentinel-daily-cutover.json。

- 2026-11-08 同步检查点。当前公开演示入口、交易和客服能力见[项目 README](../README.md)，默认 Redis 拓扑和现有卷升级说明见[部署文档](DEPLOYMENT.md)。日常切换证据见[对账及就绪摘要](../tests/reports/wsl/sentinel-daily-cutover.json)。

- S20/T053 文档收尾：C++ TCP 接入 backlog 调至 128。已有 WSL 证据显示，32 工作线程、64 人同步请求、库存 64 的三轮独立门禁通过，HTTP P95 为 169、224、312 ms（四舍五入）。默认 8 线程的三轮延迟门禁均未通过。见[测试口径](S20-TEST-PLAN.md)和[原始结果](../tests/reports/wsl/s20-final-local-64-01.json)。这是历史突发实测，本次同步未重跑 30 分钟容量测试。

- 2026-11-09 登录 P0 验收通过。WSL Ubuntu、Node 22.20.0、Chromium 与隔离 Compose 真实服务验证了注册、密码显示、普通账号后台 403、撤销会话、登录失败提示与购物车恢复。秒杀用例取得真实 202 后撤销测试会话并注入 401，重新登录后用同一请求号查询到真实订单，取消和逻辑删除通过。见[验收命令](TESTING.md#登录恢复浏览器验收)。

- 登录 P1 子项验收通过。WSL Chromium 在隔离 Compose 环境中验证了当前密码错误时会话保留、改密后旧密码失败、新密码可登录，以及修改密码和退出所有设备后两份旧会话均被 Java 和 C++ 拒绝。镜像构建运行 Java 测试 6 项，全部通过。HTTPS Cookie 与 CSRF、故障切换撤销和后续 P2/P3 仍待验收。

- 2026-11-09 登录 P0–P3 本地隔离验收通过。八项用例覆盖普通登录、秒杀会话恢复、HTTPS 会话、改密与全部设备退出、SMTP 找回、管理员 TOTP 与本地微信授权。微信真实扫码和公网回调继续等待平台资料。见[验收报告](../tests/reports/ACCOUNT-acceptance.md)。

2026-11-10：客服实时目录、规则引用和确认加购已实现。WSL Java 测试（含三项客服检索测试）与 Vue 构建退出 0。待完整浏览器/MySQL 联调，Embedding 待对比。

2026-11-10：客服已准备 DeepSeek Flash 接入配置，沿用 Chat Completions 接口。真实调用待密钥。

2026-11-10：客服多轮筛选部署至本机。WSL 定向测试、订单镜像 Maven verify 和真实商城接口连续改码、降预算与规则引用验证通过。

2026-11-13 T072：已有云端商城接入 mall.zofolio.top，正式 HTTPS 证书签发与公网 WSL 首页/资源/商品及健康检查通过。保留云端现有单 Redis 与业务数据，不代表交易或容量重新验收。见 [部署证据](../tests/reports/DOMAIN-deployment.md)。

2026-11-19 T073：Python LangGraph/LangChain客服三步升级完成并通过WSL专项验收：14项编排测试、11项Java测试、Vue及源码镜像构建、真实DeepSeek工具调用、普通退款/退货/人工工单闭环和390/1440浏览器验证。MOCK资金闭环通过；真实微信资金、秒杀售后自动化和云端上线未包含。[验收证据](../tests/reports/SUPPORT-AGENT-acceptance.md)。

2026-11-19 T075：客服新增商品/尺码/数量补槽和30分钟购物上下文，缺尺码不生成写操作；真实DeepSeek完成商品→42码→2双→确认加购。Nike公开目录来源商品扩充至33款，新导入款式使用38–45码独立演示SKU，原库存保留。WSL 15项测试及真实接口验证通过；仅更新本机18891隔离版本。见[证据](../tests/reports/SUPPORT-FOLLOWUP-acceptance.md)。

2026-11-19 T076：客服商品卡新增真实商品图片，尺码/数量追问响应保留目录商品信息；WSL15项测试和网关/客服源码构建通过，本机18891已更新。

T076浏览器验收：WSL Chromium在390/1440宽度确认商品图片可见、complete且naturalWidth>0，退出0。截图位于tests/reports/wsl/support-images/。

2026-11-19 T077：修复人工接管导致后续指令永久被旧工单回复覆盖的问题。最新明确加购/订单/售后指令优先重置对话接管与失败计数，清理旧购物槽位及未执行确认；已提交工单保留。WSL17项测试及真实DeepSeek人工→加购补槽→查询新订单通过，见tests/reports/wsl/support-topic-live.json。

2026-11-19 T078：修复退款订单号补槽后仍重复追问两项的问题。退款上下文按认证用户持久化30分钟，纯UUID或“订单号：UUID”直接提取保存，回复只追问缺失项；正常补槽不触发人工。WSL18项回归通过，本机测试客服已更新。

2026-11-19测试账号维护：用户明确指定当前运行商城管理员为admin/admin。18891、18179和云端回环入口登录通过；本机18080因依赖不可用未验证。初始化env保留合法长密码，仅现有数据库账号更新。

2026-11-19 T079：客服升级为Plan/Execute、受控ReAct和模型Reflection流程，读工具使用真实DeepSeek tool_calls，写工具保留用户确认。WSL26项测试、源码镜像构建和真实model_plan→model_tool_calls→model_reflection→verified验证通过。只读重试有上限，原始订单工具结果不发给规划/反思模型；云端尚未升级。见tests/reports/SUPPORT-REASONING-acceptance.md。

## 客服生产改造（2026-11-20）

整体状态：完成，负责人AI。2026-11-21企业微信告警/重复抑制/恢复真实API验收通过，当前约定生产落地基线已完成。此处为客服阶段当前状态；逐次操作和失败记录见WORKLOG，证据与边界见 [生产验收矩阵](../tests/reports/SUPPORT-production-matrix.md)。

| 能力 | 状态 | 任务/证据 | 剩余工作 |
| --- | --- | --- | --- |
| 项目生产skill与实施方案 | 完成 | T080；.agents/skills/support-production/SKILL.md | 随最终验收更新 |
| 服务端历史、用户/session隔离、分页 | 完成 | T081/T089；support-session-real、support-history-pages-real日志 | 已部署 |
| Function calling与受控写工具 | 完成 | T079/T084；真实模型协议、售后及幂等恢复测试 | 普通售后申请不代表支付渠道到账 |
| 备份、权限与恢复 | 完成 | T082/T090；云端备份完整恢复、自动快照恢复、0600/0700 | 单机本地备份，不宣称异地容灾 |
| 请求预算、取消与优雅退出 | 完成 | T085/T088；SUPPORT-lifecycle.md | 协作预算，不是硬实时终止 |
| 50等待者及稳态容量 | 完成 | T087；云端50突发50/50，P95约40.2秒；SUPPORT-cloud-soak.md：419/419成功、P95约41.9秒 | 工程基线通过，不承诺生产SLA |
| 云端发布/TLS/Cookie/回滚准备 | 完成 | T091/T092；SUPPORT-cloud-release、cloud-cookie结果 | 首次发布发生IP冲突中断，已修复并保留原镜像 |
| 指标与本机巡检 | 完成 | T083；当前镜像patch-71a422f782f3、timer active | 机器人真实送达由T094跟踪 |
| 30天正文保留、每日自动快照 | 完成 | T093；retention/backup定时器与恢复结果 | 用户选择备份暂不自动删除，需关注磁盘 |
| 企业微信通知 | 完成 | T094；[真实API验收](../tests/reports/SUPPORT-wecom-live.json) | 两条演练消息被平台接受，正式巡检正常 |

已确认决策：现有云服务器、复用已验证DeepSeek配置、50人在途目标、聊天正文30天、备份暂不删除、企业微信通知。用户后续要求工程决策先由AI选择并在完成后说明。

当前线上：order/gateway/support健康；网关前端patch-154c43764757；014已应用；保留原商城/学习工作台路由，未修改学习工作台源配置。当前客服补丁不重建order/gateway。部署、备份和数据策略的具体边界以报告为准，本阶段按单机50在途工程基线验收完成，不扩大为跨主机HA或支付渠道资金验收。

最终逐项核对与决策取舍见 [生产审计](../tests/reports/SUPPORT-production-audit.md)。


2026-11-21 T095（AI，完成）：修复AERO/01补“42码的”串款。纯尺码/数量回复只更新显式槽位；通过公开目录精确定位款式并读取全尺码，避免AERO/01 WOMEN前缀碰撞与12行SKU截断。批准计划与执行工具参数一致。WSL49项通过（31.51秒）；线上仅重建support，真实DeepSeek三轮“我要买AERO/01→42码的→2双”锁定该款42码并生成确认，未执行加购。证据：[WSL](../tests/reports/wsl/support-aero-memory-unit.log)、[真实对话](../tests/reports/SUPPORT-aero-memory-live.json)、[发布](../tests/reports/SUPPORT-aero-memory-release.json)。耗时其余未记录。

2026-11-21 T096（AI，完成）：购物车/订单改为黑色主按钮、描边次按钮及文字配图标；优化摘要、状态和1000px以下单列布局，收银台/地址/工单共用按钮样式。修复购物车PUT可选mode被强制要求的问题。HTTPS仅持久保存非凭证会话编号并记住用户名；登录失效使用原账号、重复注册引导登录。云端MySQL命名卷已核对，发布前后26个既有账号摘要一致，已备份。WSL前端类型/构建、Java verify、真实HTTPS三断点浏览器数量增减/移除/开关收银台/取消/删除、关标签页恢复和失效后原账号登录通过；未付款。证据：[验收](../tests/reports/COMMERCE-ui-acceptance.md)、[发布](../tests/reports/COMMERCE-ui-release.json)。耗时见日志，其余未记录。

2026-11-25 T097（AI，完成）：已上线search_knowledge受控只读工具、公开/内部权限过滤、显式示例查询和原文来源引用；线上使用公开Markdown与实际PDF提取索引。WSL60项、真实模型普通/管理员PDF、真实浏览器刷新来源和50同时请求一批全部通过。真实报表/维护后台/有效期完善和语义检索另列后续，不宣称实现。证据：[验收](../tests/reports/KNOWLEDGE-agent-acceptance.md)。

2026-11-25 T098（AI，完成）：生成3页季度销售演示PDF并逐页渲染检查，实际PDF提取1836字符→独立FTS5索引→总览/排行/金额检索通过，6项WSL回归通过。证据tests/reports/KNOWLEDGE-pdf.md。线上接入现已按T097验收，PDF转换证据独立保留。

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

2026-11-30 T103继续：新增优惠券模板/活动管理员分页查询、模板范围详情；固定表名和参数绑定、limit1..100、ID游标，多取1条判断下一页，数值转字符串避免JS精度损失。WSL实际编译通过，CouponAdminApiTest两项通过，验证普通用户403且不访问数据库、分页及大ID保真和非法参数拒绝。证据tests/reports/wsl/coupons-admin-lists-test.log及build/wsl/order-coupons/surefire-reports/TEST-com.seckillmall.order.business.CouponAdminApiTest.xml。真实MQ、前端和秒杀叠券仍待完成；未进行生产变更。耗时未记录。

2026-11-30 T103秒杀接券代码：新增019前置选券迁移和活动价报价接口，checkout冻结券/报价并校验原请求一致性；异步建单重新算价、事务锁券/快照，券失败先回滚再持久补偿。模拟支付核销及确认关闭/过期退券已接。WSL完整Java回归退出0，SeckillCouponTest新增1项通过（6.625秒），真实MySQL隔离迁移至019通过，旧金额与防超发/重复约束通过，原业务schema未改。证据coupons-seckill-regression.log、coupons-seckill-quote-test.log、coupons-schema.json。尚未证明真实秒杀MQ/建单/支付全闭环，前端/容量仍未完成，T103继续进行中。耗时其余未记录。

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

2026-12-01数据库查看维护：001–019迁移在support-lab独立空库mall_schema_view_20261201执行成功，导出40表、57外键字段、0业务行的SQLite结构镜像及原始MySQL DDL。DBeaver已保存Mall Complete Design (40 tables)连接并打开原始DDL。仅结构可视化准备，不代表运行库迁移或优惠券业务验收；ER画布尚未自动展开。产物build/database-view/。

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

2026-12-03 T103恢复后先核对DSH提交4b0b82a及T105–T107报告：本机真实HTTP券旅程与support升级已有证据，保留这些修复，不沿用旧未联调结论。发现新增适用性解释的answer含私人券标题/事实，会被下一轮历史传入模型；新增private_coupon_response标记和model_history_answer，仅模型历史替换为无明细占位，用户端仍展示原结果。新增回归断言，WSL测试运行中，证据coupons-support-privacy-followup.log；尚未更新运行镜像，不声称已部署。耗时未记录。

2026-12-03 T103私人券历史修复回归结果：....                                                                     [100%]
4 passed in 15.18s；仅源码WSL验证，未发布运行镜像。

2026-12-03 T103旧客服历史隐私兼容：新增识别旧版程序化券适用性答复前缀及含userCouponId的钱包结果，在构造模型历史时同样替换无明细占位，不写回或删除用户历史；新增旧格式、原记录保留及普通订单不误处理测试。WSL执行中，证据coupons-support-legacy-privacy.log；运行镜像尚未更新。耗时未记录。

2026-12-03 T103旧格式隐私回归结果：.....                                                                    [100%]
5 passed in 14.15s；仅源码验证，未更新镜像。

2026-12-03 T103客服隐私修复联合回归：WSL优惠券工具/旧历史/原Agent订单确认/推理计划共40项通过（22.90秒），证据coupons-support-combined.log。开始构建独立候选镜像seckill-mall-support:coupons-privacy-20261203，复用既有知识发布包、构建期仍校验门禁；未覆盖当前运行镜像或切换容器。构建日志coupons-support-privacy-image.log，候选运行验证尚待完成。耗时其余未记录。

2026-12-03 T103候选镜像构建退出1，未生成新镜像、未切换服务。原因见coupons-support-privacy-image.log末尾；下一步排查构建依赖，不将40项源码回归等同镜像发布验证。

2026-12-03 T103构建环境诊断：宿主Docker Desktop状态查询失败且LinuxEngine管道不存在，确认Desktop当前未运行；已调用desktop start，未重启WSL或删除卷。按DSH T106/T107已提交报告更新COUPONS-acceptance.md中的HTTP/用户旅程/客服工具/本机CLEAN证据，同时保留容量/故障及新增隐私镜像运行验证缺口。耗时未记录。

2026-12-03 T103 Docker已启动，WSL候选镜像构建已实际进入依赖安装层（运行session59767），不再是CLI缺失；日志coupons-support-privacy-image.log。尚未完成构建或切换运行服务。

2026-12-03 T103候选构建继续：实际构建会话59767仍在依赖下载，无失败结论；新增check-coupon-support-image.py，规划无网络/只读根/无业务卷容器核对agent/reasoning源码SHA256及三类新旧券历史脱敏、只读工具清单。WSL脚本语法检查通过，镜像检查需待构建成功后执行，不能以脚本存在视为通过。耗时未记录。

2026-12-03 T103候选镜像构建与隔离验证通过：同构建session59767退出0，生成seckill-mall-support:coupons-privacy-20261203（manifest 6804343e55da564e8e6ee3e63b5c6112a9e5c09374c9bc6e6713de79d1f6d0f7），构建期既有知识发布包门禁通过。WSL运行check-coupon-support-image.py退出0，在无网络/只读根/无业务卷容器中验证agent/reasoning SHA256与源码一致、三类新旧券答复历史脱敏及只读券工具，无领取/发放工具。证据coupons-support-image-check.json及构建日志。当前stack-support仍运行seckill-mall-support:local，未切换；服务启动及真实请求验证待完成。耗时未记录。

2026-12-03 T103独立启动检查未通过：候选容器在独立tmpfs数据、无网关切换条件下readiness超时（coupons-support-startup.json），临时容器及配置已清理。新增失败私有日志保留/环境值脱敏，下一轮定位启动门禁；不将镜像import通过视为服务就绪。当前业务服务未改，耗时未记录。

2026-12-03 T103候选启动诊断进展：候选Uvicorn实际运行，ready503；旧stack-support与stack-order同为unhealthy，订单本机/health/ready也5秒无响应。进一步只读检查stack三台Redis容器均Exited(127)，其余MySQL/Broker健康，说明存在共享依赖故障，尚不能归因候选镜像。启动探针已终态失败并清理临时容器，下一步检查Redis退出原因；未修改业务卷/网关或切换旧客服。证据coupons-support-startup.json及本轮Docker状态。耗时未记录。

2026-12-03 T103本机依赖恢复：Redis旧容器State.Error明确为WSL启动脚本绑定挂载初始化失败（文件/目录类型不符），并非已证实的数据损坏；宿主脚本存在，docker start原三个Redis容器成功，保持原卷及原启动脚本，无重建账本。随后发现三哨兵同为127，已启动原哨兵容器；角色/就绪状态待验证，未清库、未强制指定新主。耗时未记录。

2026-12-03 T103依赖恢复后检查：哨兵返回原主172.30.85.203:6379，redis-1以slave连接该主（connected），订单/health/ready实际返回ready=true。未强制切主或清账本，下一步重跑候选就绪验证。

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

2026-12-03 T103隔离Redis容器重建测试已结束，结果：{
  "passed": true,
  "project": "coupon-redis-e18a2b71",
  "sixServicesWithoutBind": true,
  "allReplicasRetainedMarker": true,
  "primaryBefore": "172.30.119.201",
  "primaryAfter": "172.30.119.201",
  "scope": "isolated container recreation; not Docker Desktop/WSL cold boot or live business failover"
}。业务栈未替换，Docker Desktop冷启动仍未验证。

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


2026-12-08 T108（G08/D09，负责人AI，进行中）：已实现两仓库GitHub Actions自动测试/密钥扫描、main源码镜像构建/CRITICAL漏洞扫描、加密制品、受限SSH发布及失败应用镜像回退；服务器预检两项目Compose和19/8个迁移校验和通过。WSL发布门禁11/11、客服66/66及actionlint通过。草案PR已创建，GitHub完整CI正在运行；首次DEPLOY_ENABLED=false，未自动发布或声称回退实机演练完成。详见docs/CI-CD.md与tests/reports/CI-CD-validation.md。耗时未记录。
