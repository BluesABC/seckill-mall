# 待办清单

负责人默认 AI。任务状态为待办、进行中、阻塞、完成；阶段进度只在 [PROGRESS.md](PROGRESS.md) 汇总。

| ID | 优先级 | 任务 | 负责人 | 状态 | 阻塞原因 | 验证或交付 |
| --- | --- | --- | --- | --- | --- | --- |
| T001 | P0 | 独立目录、迁移 skill、文档与约定初始化 | AI | 完成 | — | PROGRESS 的 V001 |
| T002 | P0 | C++/Java/Vue骨架构建与S0检查 | AI | 完成 | — | PROGRESS 的 V002 |
| T010 | P0 | 评估可复用 C++ MQ/网络组件并确定运行环境 | AI | 完成 | — | COMPONENTS、ADR-004 |
| T011 | P0 | 冻结核心 API、状态、库存/资格规则、Redis Key、SQL、消息契约 | AI | 完成 | — | API/ARCHITECTURE/contracts；真引擎验收在T013 |
| T012 | P0 | 确定可靠投递、MQ 持久化/恢复与补偿协议 | AI | 完成 | — | ARCHITECTURE、mq-wire、ADR-005–007；实现与故障验收在后续阶段 |
| T013 | P0 | SQL迁移、种子数据、Lua预热/预扣/回补与真实引擎测试 | AI | 完成 | — | PROGRESS V004：28项+崩溃恢复+WSL骨架全套 |
| T020 | P0 | 基础商品、用户认证、活动/管理接口 | AI | 完成 | — | V007：真实API/权限/会话跨服务验证 |
| T025 | P0 | 简约精品商城前端：商品/秒杀/验证码/订单/管理与移动端 | AI | 完成 | — | V008：WSL浏览器14/14、SQL与截图；S5-acceptance |
| T026 | P0 | UI_Skill/六张参考图驱动的运动鞋主题、尺码/清单与WSL回归 | AI | 完成 | — | V009：WSL浏览器16/16、SQL守恒与参考分析 |
| T021 | P0 | C++HTTP/Lua预扣、认证防刷、请求查询与发布适配内核 | AI | 完成 | — | PROGRESS V005：23项HTTP/Redis+S1回归 |
| T022a | P0 | RocketMQ Broker/Proxy与C++/Java官方SDK、pending转发与真实消息验收 | AI | 完成 | — | V006：六项真实MQ/故障测试通过，单Broker非HA |
| T022b | P0 | Java事务幂等订单消费者 | AI | 完成 | — | V007：真实事务/重复消息/消费失败/DLQ终止验证 |
| T023 | P0 | 支付、超时关闭、幂等回补 | AI | 完成 | — | V007：MOCK支付竞争/outbox/回补/重启验证 |
| T024 | P0 | Docker/Nginx/初始化数据和可执行启动说明 | AI | 完成 | — | V010：干净容器10项、守恒/重启、生产浏览器与WSL回归 |
| T030 | P1 | 对账、告警、重试/死信与故障恢复演练 | AI | 完成 | — | V011：只读对账、故障10项与真实DLQ重放 |
| T031 | P1 | 固定本机探索预算并做阶梯/突发/持续压测 | AI | 完成 | — | V011：12逻辑CPU/约8GB本机、976笔订单及13场景容量/恢复/限流基线；非生产承诺 |
| T040 | P2 | 展示演示流程与有证据的面试亮点 | AI | 完成 | — | [演示说明](DEMO.md)，关键结论链接V011/基准JSON |
| T041 | P1 | 区分并优化RocketMQ消费者优雅重启恢复延迟 | AI | 完成 | — | V012：20秒SDK关闭等待；WSL真实优雅重启3/3，订单PENDING_PAYMENT在14.510秒内可查 |
| T042 | P2 | 公共商品目录服务端分页、筛选与排序 | AI | 完成 | — | V013：105件商品API分页24/24/24/24/9、筛选/排序/非法输入；浏览器与WSL全套通过 |
| T043 | P2 | 原创鞋款图片WebP压缩与线上资源目录瘦身 | AI | 完成 | — | V014：4张在用图由8,493,658 B降至433,276 B；WSL资源检查退出0、浏览器17/17、SQL及交易回归通过 |
| T044 | P1 | 调查RocketMQ消费者强制终止后的恢复长延迟（诊断阶段） | AI | 完成 | — | V015：在WSL复测默认Proxy与30秒实验配置；实验无改善已撤回，缺陷保持开放并需要进一步根因分析 |
| T045 | P1 | 提供屏幕阅读器可用的秒杀验证码替代方式 | AI | 完成 | — | V016：WSL C++/Redis 24/24、商城真实浏览器17/17；屏幕阅读器题完成RocketMQ/MySQL下单与超时关闭 |
| T046 | P1 | 修复RocketMQ硬杀消费者后的消息恢复延迟 | AI | 完成 | — | V017：确认消息不可见租约默认60秒；设30秒后三轮≤52.755秒，真实订单与只读对账CLEAN；生产SLA待确定 |
| T047 | P1 | 扫描C++ HTTP工作线程并验证热点并发正确性 | AI | 完成 | — | V019/S14：8–64线程六档各三轮；18/18轮64订单持久化、对账CLEAN；入口改善但订单P95未达3秒 |
| T048 | P1 | 分解异步订单落库延迟并完成临时持续容量目标验收 | AI | 完成（门禁未通过） | — | V021/V022：WSL分段遥测、checkpoint与活动级恢复报告；32/128和64/512的长测均失败、库存最终CLEAN。64/512短测900/900通过仅作诊断。下一步T050处理热SKU数据库串行瓶颈与outbox排空速率；历史失败原因：15 QPS×30分钟两轮分别仅20,356/27,000与16,230/27,000返回HTTP 202；入口5xx及长尾延迟高，outbox最终清理超过600秒等待窗口 |
| T050 | P1 | 修复持续秒杀关键路径与outbox调度，通过完整容量门禁 | AI | 完成 | — | V023/S17：27,000/27,000 HTTP202、5xx 0、接口P95 159ms、订单可查P95 1188ms/P99 1322ms；27,000笔持久订单，响应收齐后27.4秒内outbox排空且库存CLEAN；WSL正确性回归通过 |
| T051 | P1 | 将持续容量验收固化为自动门禁和WSL一键入口 | AI | 完成 | — | V024/S18：7项工具验证与完整真实长测通过，短测/旧失败报告拒绝，库存明细独立守恒核验 |
| T049 | P1 | 为运动鞋款增加完整尺码SKU、后台维护与按码独立秒杀库存 | AI | 完成 | — | V020/S15：管理API与UI、真实SKU尺码选择、SKU去重展示、60 SKU/活动演示种子；WSL S4 23/23、S5浏览器17/17、S6验收报告 |
| T052 | P1 | 混合用户旅程与突发容量验收 | AI | 完成 | — | V025/S19：27,000次背景读/30分钟+64条完整旅程；48笔模拟支付、16笔自然15分钟关闭；buy P95 69ms、订单可查P95 318ms；64人突发库存64/32分别64/32订单、后者32次售罄，五场只读对账CLEAN；独立门禁与WSL工具验证通过 |
| T053 | P2 | 复核64人同步抢购长尾并定位入口排队/连接等待 | AI | 完成 | — | [32线程三轮门禁通过](../tests/reports/wsl/s20-final-local-64-01-gate.json)，[默认8线程延迟仍不达标](../tests/reports/wsl/s20-fixed-default8-01-gate.json) |
| T054 | P1 | TLS隔离部署、配置扫描与证书轮换演练 | AI | 待办 | — | 本机证书与生产域名/CA分开，不能将自签名证书当作公网可信上线证明 |
| T055 | P2 | 统一中文代码注释并补充源码阅读导航 | AI | 完成 | — | 132文件/242处注释；C++/Java/前端WSL构建、39份Python AST、7份Lua词元/语法、23份Bash语法、21项工具回归及静态链接通过；[报告](../tests/reports/T055-code-comments.md) |
| T056 | P2 | 修复GitHub README商城预览缺少商品图 | AI | 完成 | — | 改用图片完整的已跟踪截图，响应式截图等待商品卡/懒加载/decode/绘制；WSL静态图片夹具4/4及mjs语法通过；[报告](../tests/reports/T056-readme-images.md) |

容量、支付渠道等待确定参数见 skill 的项目目标参考；目前可先推进设计，不把缺失参数统称为阻塞。开始具体任务时记录实际依赖，遇到无法继续的条件才转为阻塞。

T057（P1，负责人AI，完成）：演示活动重新开场与首次启动说明，证据tests/reports/T057-demo-renewal.md。

T058（P1，负责人AI，完成）：模拟支付凭证、全额退款与对账；[验证](../tests/reports/T058-mock-payments.md)。

T059（P0，负责人AI，完成）：普通商城与秒杀履约闭环；[证据](../tests/reports/T059-shop-completion.md)。

T060（P0，负责人AI，完成：代码与本地验证）：微信Native接入；[证据](../tests/reports/T060-wechat-native.md)。真实商户联调未完成。

T061（P0，负责人AI，待办）：获得用户商户号/绑定AppID、只读密钥配置与公网HTTPS后，验证实际小额支付/原路退款、通知重试/关单竞争、公钥轮换和渠道账单逐笔核对。


2026-11-02 订单购买信息：普通结算后定位新订单，明确标注订单号、下单时间并展开收货信息；秒杀状态接口补充title/imageUrl/sizeEu/quantity/createdAtMs，详情显示商品、尺码、数量、时间。普通订单保留既有购买快照；秒杀商品名称/尺码为当前商品资料，金额与数量来自持久订单。关联G03/G13。验证见build/wsl/order-info-build.log。

2026-11-02：修复“我的订单”只显示秒杀订单的入口遗漏；统一合并普通/秒杀订单并按时间倒序，保留抢购请求查询入口。

T062（P1，负责人AI，完成）：模拟收银方式选择、演示微信二维码与显式模拟付款；普通/秒杀共用，二维码不改变订单。WSL定向真实集成、独立用户真实浏览器/持久化/退款与三宽度验证通过，[证据](../tests/reports/T062-demo-cashier.md)。

T063（P1，负责人AI，完成）：秒杀收货信息前置、SQL履约快照、本人终态订单删除、主动取消与指定旧MOCK订单清理；[WSL/浏览器与维护证据](../tests/reports/T063-shipping-delete.md)。

T064（AI）：本地资料/知识库客服完成；微信扫码登录待网站应用与回调域名。

T066（AI）：待配置模型地址、模型名和本机密钥后验证真实回复并部署。

模型客服真实联调（AI，待办）：用户本机配置密钥后重建订单服务，验证登录后的真实模型多轮回复。

Sentinel 冷启动与受控回切（AI，完成）：[WSL 实测](../tests/reports/wsl/sentinel-coldstart.json)。正式接管与跨宿主机验证待办。

日常 Sentinel 接管（AI，完成）：[切换证据](../tests/reports/wsl/sentinel-daily-cutover.json)。默认 TILT 的宿主机故障切换和跨宿主机验收待办。

登录 P0（AI，完成）：[验收命令](TESTING.md#登录恢复浏览器验收)。会话 Cookie 迁移、改密及全部设备撤销为后续任务。密码找回与管理员二次验证、微信扫码登录分别验收。

登录 P1 子项（AI，完成）：修改密码与退出所有设备。[复跑命令](TESTING.md)。HTTPS Cookie、CSRF 和 Sentinel 切换期间的撤销验证仍待办。

登录 P1–P3 本地隔离验收（AI，完成）：[验收报告](../tests/reports/ACCOUNT-acceptance.md)。上线联调仍需实际域名与证书、正式 SMTP 配置、微信网站应用和回调域名。

客服检索升级（AI，进行中）：实时 SKU、规则引用及确认加购已实现，等待完整业务验收。Embedding 对比待办。

DeepSeek 客服联调（AI，待办）：配置示例已准备，等待本机填入 DeepSeek 密钥后验证真实模型。

客服多轮目录筛选（AI，完成）：见 PROGRESS 2026-11-10 客服多轮筛选验证。

T072（AI，完成）：云端域名与 HTTPS 接入，[只读公网验收](../tests/reports/DOMAIN-deployment.md)。证书续期演练结果见报告。

T073（AI，完成）：Python客服编排、确认加购/订单查询、普通退款与退货及人工工单；[WSL与真实DeepSeek/业务验收](../tests/reports/SUPPORT-AGENT-acceptance.md)。

T074（AI，进行中）：客服云端上线、真实微信售后资金联调及秒杀售后自动化，沿用既有域名与支付权限边界。

T075（AI，完成）：客服尺码/数量追问、商品上下文及Nike来源演示商品扩充，[WSL与真实模型证据](../tests/reports/SUPPORT-FOLLOWUP-acceptance.md)。云端发布继续由T074跟踪。

T076（AI，完成）：客服商品图片及追问商品展示，WSL15项测试和手机/桌面浏览器真实图片解码通过；证据 tests/reports/wsl/support-images/mobile.png、desktop.png，入口 tests/browser/support-images-live.mjs。

T077（AI，完成）：话题切换与人工接管退出、旧确认作废；[真实模型证据](../tests/reports/wsl/support-topic-live.json)，WSL17项回归通过。

T078（AI，完成）：退款订单号/原因分项补槽及持久化，src/support/test_agent.py新增纯UUID、带前缀订单号及后续原因回归，WSL18项通过。

T079（AI，完成）：LangGraph规划、执行/观察/反思循环、真实模型工具调用及受约束写操作；[验收证据](../tests/reports/SUPPORT-REASONING-acceptance.md)。云端上线仍由T074管理。

## 客服生产改造任务（2026-11-20）

当前阶段结论仅见PROGRESS，本表不复制阶段比例。负责人均为AI。

| ID | 任务 | 状态 | 证据/下一步 |
| --- | --- | --- | --- |
| T080 | 编写生产客服skill与实施方案 | 完成 | [生产skill](../.agents/skills/support-production/SKILL.md) |
| T081 | 持久历史与用户/session隔离 | 完成 | [真实隔离验收](../tests/reports/wsl/support-session-real.log) |
| T082 | 原子备份与恢复 | 完成 | [备份恢复](../tests/reports/SUPPORT-cloud-auto-backup-restore.json) |
| T083 | 指标与本地巡检 | 完成 | [线上指标](../tests/reports/SUPPORT-cloud-business-metrics-smoke.json) |
| T084 | 人工工单持久幂等与未知写保护 | 完成 | [真实进程崩溃恢复](../tests/reports/wsl/support-process-crash-real.json) |
| T085 | 执行预算 | 完成 | [预算验证](../tests/reports/wsl/support-budget-unit.log) |
| T086 | 真实模型/业务集成 | 完成 | [真实售后闭环](../tests/reports/wsl/support-business-documented-admin.log) |
| T087 | 50等待者与持续容量 | 完成 | [持续负载](../tests/reports/SUPPORT-cloud-soak.md) |
| T088 | 取消与在途优雅退出 | 完成 | [生命周期验收](../tests/reports/SUPPORT-lifecycle.md) |
| T089 | 历史游标分页 | 完成 | [分页验收](../tests/reports/wsl/support-history-pages-real.log) |
| T090 | 状态库私有权限 | 完成 | [权限验收](../tests/reports/wsl/support-permissions-deploy.log) |
| T091 | 云端候选/迁移/发布 | 完成 | [云端发布](../tests/reports/SUPPORT-cloud-release.md) |
| T092 | 真实域名Cookie与外部访问 | 完成 | [浏览器Cookie验收](../tests/reports/wsl/support-cloud-cookie/result.json) |
| T093 | 正文保留与自动快照 | 完成 | [自动快照恢复](../tests/reports/SUPPORT-cloud-auto-backup-restore.json) |
| T094 | 企业微信告警真实送达 | 完成 | [平台API接受告警/恢复、重复抑制](../tests/reports/SUPPORT-wecom-live.json)，正式巡检正常 |

T074中的云端客服已发布；真实微信资金售后和秒杀售后自动化仍沿用既有权限/业务边界，不据普通申请流程验收宣称支付渠道到账。


2026-11-21 T095（AI，完成）：修复AERO/01补“42码的”串款。纯尺码/数量回复只更新显式槽位；通过公开目录精确定位款式并读取全尺码，避免AERO/01 WOMEN前缀碰撞与12行SKU截断。批准计划与执行工具参数一致。WSL49项通过（31.51秒）；线上仅重建support，真实DeepSeek三轮“我要买AERO/01→42码的→2双”锁定该款42码并生成确认，未执行加购。证据：[WSL](../tests/reports/wsl/support-aero-memory-unit.log)、[真实对话](../tests/reports/SUPPORT-aero-memory-live.json)、[发布](../tests/reports/SUPPORT-aero-memory-release.json)。耗时其余未记录。

2026-11-21 T096（AI，完成）：购物车/订单改为黑色主按钮、描边次按钮及文字配图标；优化摘要、状态和1000px以下单列布局，收银台/地址/工单共用按钮样式。修复购物车PUT可选mode被强制要求的问题。HTTPS仅持久保存非凭证会话编号并记住用户名；登录失效使用原账号、重复注册引导登录。云端MySQL命名卷已核对，发布前后26个既有账号摘要一致，已备份。WSL前端类型/构建、Java verify、真实HTTPS三断点浏览器数量增减/移除/开关收银台/取消/删除、关标签页恢复和失效后原账号登录通过；未付款。证据：[验收](../tests/reports/COMMERCE-ui-acceptance.md)、[发布](../tests/reports/COMMERCE-ui-release.json)。耗时见日志，其余未记录。

T097 | 知识库基础与客服检索接入 | AI | 完成 | [真实验收](../tests/reports/KNOWLEDGE-agent-acceptance.md)

T098 | PDF格式转换与知识检索验证 | AI | 完成 | [验证报告](../tests/reports/KNOWLEDGE-pdf.md)；不含OCR及线上Agent。

T099 | 真实销售报表、知识维护与检索效果增强 | AI | 待办 | 真实统计/有效期/后台/问题集，按KNOWLEDGE.md后续范围实施。

T100 | 知识库生产质量与持续验收 | AI | 进行中 | 百题基线已测，严格阈值召回不达标；语义核验、生命周期运维、持续负载待完成。

T100检查点：完整WSL97项、220题真实模型与云端候选隔离启动通过；真实候选对话验收中，发布、容量和恢复待完成。

T100本轮结果：多轮候选完整WSL99项通过（34.57秒），真实模型/Java普通账号7条候选对话全部通过，包含同session购物车库存→保证有货追问；仅GET业务接口，未激活线上。证据wsl/knowledge-production-followup-full.log、KNOWLEDGE-production-candidate-live.json。持续50在途、内部销售真实多轮及备份恢复/正式发布仍待完成。

T100检查点：候选持续50在途及隔离备份恢复通过；管理员PDF连续追问、发布回退、线上运维及最终矩阵待完成，见KNOWLEDGE-production-checkpoint.md。

T100管理员PDF真实5轮全部通过，证据KNOWLEDGE-production-candidate-admin.json；下一步正式发布/回退及运维监控门禁。

T100公网3条真实模型及线上backup/probe任务验证通过；实际备份恢复及最终审计待完成。

T100线上实际知识备份恢复通过，见KNOWLEDGE-production-actual-restore.json；回退演练及最终审计待完成。

T100隔离回退兼容已验证；剩余质量周期抽检、最终文档/运行版本审计，见KNOWLEDGE-production-matrix.md。

T100最终完整101项通过；公网持续50在途验证运行中，尚未结论。

T100诊断66abaf60d846候选687次持续负载通过并发布；剩余新版公网验证/错误定位及最终审计。

T100新版公网638请求50在途持续验证通过；最后运行状态与验收矩阵核对待完成，旧异常保留跟踪。

T100 | 知识库生产质量与持续验收 | AI | 完成 | tests/reports/KNOWLEDGE-production-acceptance.md；此前检查点为历史记录，以此最终状态为准。

T101 | 客服Agent实现详解与面试考查文档 | AI | 完成 | docs/SUPPORT-AGENT-INTERVIEW.md；40题/16链接/398行结构校验通过。

T102 | 优惠券方案项目skill | AI | 完成 | .agents/skills/mall-coupons/SKILL.md；quick_validate通过。
T103 | 优惠券分阶段实现与验收 | AI | 进行中 | 分阶段证据见PROGRESS及tests/reports/wsl/coupons-*.json；尚需客服只读、对账、真实HTTP及故障/容量完整验收。

T103状态更新：进行中；金额计算和测试已编写，WSL验证中，其余阶段未完成。

T103数据层检查点：015迁移已编写但未实测，继续发放API/事务与真实MySQL验收。

T103检查点：016迁移、真实发券/生命周期/通知探针及22项Java回归通过；结算HTTP/前端/抢券/秒杀仍待完成。

T103检查点：管理模板/活动分页及模板详情已补，WSL权限/分页/大ID两项单测通过；完整任务仍进行中，真实MQ、前端及秒杀用券待完成。

T103检查点：秒杀选券/活动价试算、前置快照、消费复核锁券与失败补偿、支付/关单券钩子已编写，WSL报价单测及019隔离迁移通过；真实秒杀MQ和券状态闭环待验收。

T103检查点：CouponSeckillProbe已编写，WSL超时后恢复环境中，新增探针尚未运行。

T103检查点：环境恢复，真实MySQL/Redis秒杀用券事务探针通过（非MQ）；秒杀可用券查询已补，前端/真实MQ/容量仍待完成。

T103检查点：真实C++ relay/RocketMQ/Java/MySQL/Redis链路及提交后ACK丢失实际重投通过，证据coupons-mq.json；仍需HTTP入口、前端、客服只读、对账和容量/故障完整验收。

T103检查点：用户领券/钱包/通知与普通结算选券前端已接，WSL构建及隔离浏览器交互通过；后台管理UI、秒杀UI和真实HTTP联调等仍待完成。

T103检查点：运营模板/活动发布停止/定向批次UI完成本轮接入，WSL构建和管理员/用户浏览器fixture通过；真实批次重放防重及额度探针通过。仍待秒杀UI、推荐券、客服只读、对账及完整HTTP/故障容量验收。

T103检查点：秒杀确认弹窗选券及未知前置请求刷新恢复通过WSL构建/浏览器fixture；完整真实HTTP联调、最优券推荐、客服只读、对账/容量故障仍待完成。

T104（P1，负责人AI，完成）：恢复本机18080客服商品图片与确认加购。部署当前订单JAR（`mode`可选）和含`product-picture`/`cart_choice`的前端，启用Python support；27项Java测试、接口确认加购及真实Edge浏览器商品图/购物车图片通过。证据：[报告](../tests/reports/SUPPORT-local-cart-image-fix.md)。

数据库可视化准备（AI，完成）：DBeaver完整结构快照连接与原始DDL已打开，build/database-view/使用说明.txt列明版本及SQLite显示限制；ER画布需在DBeaver展开表后选择查看。

T103检查点：11项SQL对账、Redis单账本守恒及单活动跨存储汇总已实测；SQL负例检出并回滚通过。逐预占、客服只读、完整HTTP/故障容量及最终验收仍待完成。

T103检查点：真实双账号隔离探针通过；当前验收证据/缺口矩阵见tests/reports/COUPONS-acceptance.md，任务仍进行中。

T105（P0，负责人AI，完成）：修复本机商城加购/结算返回DEPENDENCY_UNAVAILABLE。根因为本机栈数据库只到010迁移而代码依赖011–019；已补齐迁移，错误映射按性质区分可重试性（NOT_FOUND/SCHEMA_MISMATCH不可重试），`/health/ready`改为检查全部必需迁移并回传阻塞原因，新增`stack.sh migrate`，重建并部署当前前端。证据：[报告](../tests/reports/T105-stack-schema-drift.md)。遗留：C++（3周）与support（11-20）镜像仍早于源码，重建需单独验收。

T106（P0，负责人AI，完成）：抢券完善、演示发券与秒杀续场。重建C++镜像使`/api/seckill/coupons/claim|result`在线；`renew-demo.py`泛化为按“在售且无未过期活动”选品，续开16场七天活动；新增`seed-coupons-demo.py`建立3模板/2公开领取/1限时抢券/1定向活动并向40个启用账号发券。验证：真实Redis 40并发争5张无超发、抢券约2秒到账、结算用券与支付核销、SQL与跨存储对账CLEAN、浏览器旅程8/8。证据：[报告](../tests/reports/T106-coupons-demo.md)。未完成：数百并发整链路容量、秒杀叠券、support镜像重建。

T107（P0，负责人AI，完成）：本机support升级到当前源码（知识库+券工具）。复用既有知识发布包、未重跑评测（四个产物SHA256与评测清单一致，构建期`validate_gate`通过）；容器工具7→10，新增`search_knowledge`/`query_coupons`/`query_coupon_eligibility`；基础镜像钉`python:3.12.12-slim-bookworm`；独立卷演练后切换并保留`support-data`卷（对话18轮不变）。验证：网关真实问答带引用、券问题走真实券工具、无依据安全拒答、Chromium 4/4、商城6/6。证据：[报告](../tests/reports/T107-support-upgrade.md)。未完成：发布包未入仓库需本机保留、知识库缺退货政策文档、客服容量未复测、云端未改。

T103检查点：候选客服真实Java空/非空钱包查询与券ID/状态匹配通过；冷启动Redis挂载缺陷、旧会话升级/本机切换与容量/故障完整验收未完成。


2026-12-03 T103：核实隔离RDB恢复报告passed=true，加载47个DB0键、源哈希不变、无网络且未改业务实例；仅证明快照可加载，不代表完整Sentinel恢复或业务回滚。补充mall-coupons/references/completion.md收尾执行顺序。证据：tests/reports/wsl/coupons-redis-backup-restore.json。业务节点更新、冷启动、整链路容量与故障验收仍待完成；耗时未记录。


2026-12-03 T103生产验收复核：本机业务库11项SQL只读对账、活动3的8条逐预占跨存储核对、项目WSL虚拟环境真实客服网关/历史复测均通过。完整生产门禁未通过，任务仍进行中；报告tests/reports/COUPONS-production-acceptance.md列明命令、依赖失败重试与剩余要求。耗时未记录。


2026-12-03 T103并发事务子阶段完成：真实隔离MySQL/Redis的24轮MOCK支付/取消同时竞争通过，支付胜10轮、关闭胜14轮；每轮校验订单/券/库存一致、胜方重放事件总数不增加、退款后库存恢复。WSL Maven test-compile及真实checkout探针退出0。证据tests/reports/wsl/coupons-checkout-probe.json的paymentCloseRace与coupons-payment-race.log。仅Servlet控制器与MOCK事务，不包含真实微信关单竞争、HTTP/MQ容量或完整生产验收；T103继续进行中。耗时未记录。


2026-12-03 T103秒杀HTTP用券阶段进行中：新增scripts/test-coupon-seckill-http.py，覆盖真实验证码/凭证、选券前置、C++抢购、异步订单查询、冻结实付、MOCK支付重放及USED校验。WSL实际运行在管理员登录处401；本地env及运行订单容器配置均未能认证，未重置账号、未绕过鉴权，也未执行模板创建或抢购。报告tests/reports/wsl/coupons-seckill-http.json为失败；不能称全链路通过。需提供有效管理员配置后继续。耗时未记录。


2026-12-03 T103管理员登录排查完成：部署文档已有本机当前演示凭据，环境变量仅首次bootstrap不覆盖已改密码。真实登录ADMIN、管理员券列表200、注销200；未重置账户。HTTP秒杀用券脚本增加进程环境覆盖后，真实C++→RocketMQ→Java建单通过，优惠100分、实付99800分，重复MOCK支付及钱包USED通过。证据tests/reports/wsl/coupons-seckill-http.json。仍未覆盖券失败全链路、容量故障、真实资金和完整回退。耗时未记录。


2026-12-03 T103优惠券交互修复：查询只使用已存原requestId，不再为纯查询创建新ID；CLAIM_NOT_FOUND显示中文原因与原请求重试指引，不删除未知请求；卡片显示查询中/结果，到账提供钱包链接并隐藏重试按钮。顶部工具栏和主导航新增领券中心入口，移动操作区换行。WSL类型检查/Vite构建、coupons-ui浏览器回归通过并检查390px截图。Docker原始构建遇镜像源403，改用原本机Nginx镜像加WSL构建静态资源生成镜像，仅重建本机gateway，保留before-coupon-feedback-20261203回退标签；云端未改。证据coupons-feedback-build.log、coupons-feedback-browser.log、coupons-feedback-local-image.log及coupons-ui/result.json。截图中已有原请求的CLAIM_NOT_FOUND可能表示此前未提交成功，不能据页面断言后端丢券。耗时未记录。


2026-12-04 T103云端部署：迁移015–019与匹配order/seckill/relay已发布，数据库备份和旧镜像回退配置保留，未重建MySQL/Redis/support。真实网关公开领券幂等、FLASH经MQ到账、钱包一致、普通结算抵扣100分、重复MOCK支付及退款不返券通过；云端11项SQL对账违规0，mall TLS健康、study200。证据tests/reports/COUPONS-cloud-backend-release.json、COUPONS-cloud-http.json、COUPONS-cloud-audit.json。生产容量、故障恢复、真实支付与完整回退演练仍未完成，T103继续进行中。耗时未记录。


2026-12-04 T103云端展示整理：核对云端4商品/60SKU与本地21商品/22SKU，属于独立数据库与后续导入差异，不能直接复制测试数据或覆盖库存。经管理员真实API停止4个Cloud release acceptance测试活动（保留已领券），创建并发布中文运营活动5/6/7：无门槛20元、满300减50、限时满500减80；秒杀默认禁券。管理员现有登录验证成功，未重置密码。耗时未记录。


2026-12-04 商品目录同步（G01/G03，AI，完成）：按用户导出的CSV补齐云端12款、12个SKU，经管理员API执行。每个新演示SKU独立初始库存1，Alphafly 4沿用来源空尺码；同步前核验12张云端WebP并生成私有MySQL备份，核验gzip和SHA256。同步后目录共16款、72个SKU，原60个SKU及关联目录字段对照一致，公共目录包含所有新增款。映射及结果见build/private/catalog-cloud-result.json。耗时未记录。


2026-12-04 本地尺码同步（G01/G03，AI，完成）：恢复原本机Redis/Sentinel及网关容器后，在WSL通过管理员API补齐云端独有的55个尺码SKU。原17个启用SKU的记录与库存对照一致，新增SKU各1件未分配演示库存；两端16款、72个启用SKU的逐款尺码集合一致，本机四款公开详情接口复核通过。证据build/private/catalog-local-sizes-result.json。耗时未记录。


T108（G08/D09，负责人AI，进行中）：两个项目自动审核与云部署流水线。代码、GitHub主分支门禁、独立SSH账号/Secrets已配置，WSL发布门禁通过；待GitHub完整CI、发布基线核齐和首次云发布/回退验收。生产开关关闭。证据：[验证记录](../tests/reports/CI-CD-validation.md)。


T109（负责人AI，待办）：将已结束开源维护的Spring Boot 3.5/Spring 6.2迁移到受支持的Boot 4系列；覆盖JSON/Jackson、MQ、支付/退款、代理身份及真实数据库兼容性回归。当前两项视图功能适用性判断于2027-01-07到期，见SECURITY-EXCEPTIONS.md。
