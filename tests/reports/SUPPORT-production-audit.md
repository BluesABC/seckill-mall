# 客服生产验收与决策汇总

日期：2026-11-21。结论：客服已在现有商城云端运行，当前约定的功能、故障恢复、容量和运维验证完成；企业微信真实API告警/恢复及重复抑制通过，生产落地基线验收完成。

## 完成证据

| 验收项 | 证据与范围 |
| --- | --- |
| 生产改造skill | .agents/skills/support-production/SKILL.md；quick_validate退出0，Skill is valid |
| 会话历史、用户/session隔离、游标分页 | support-session-real.log、support-history-pages-real.log；真实API/SQLite/浏览器 |
| Function calling和受控工具 | support-reasoning-live.json、SUPPORT-cloud-business-metrics-smoke.json；真实DeepSeek |
| 加购、退款/退货申请、人工工单 | support-business-documented-admin.log；本地真实Java/SQL闭环，非真实渠道资金到账 |
| 业务提交后进程硬退出 | support-process-crash-real.json：退出42、不执行finally；重启0、原幂等键、工单始终1张、回执恢复 |
| 取消、优雅退出和状态恢复 | SUPPORT-lifecycle.md；实际只读请求在途停止/重启、断连结果持久化 |
| 50在途持续容量 | SUPPORT-cloud-soak.md/json；300秒窗口+排空419/419成功，P95 41.95秒，工程门禁60秒通过 |
| TLS/Cookie与页面 | 用户确认两站可访问；support-cloud-cookie/result.json，证书校验未关闭，真实Cookie和刷新恢复；新会话按钮截图修复、加载取消回归通过 |
| 备份、清理与权限 | MySQL完整隔离恢复；SUPPORT-cloud-auto-backup-restore.json；0600数据库、0700数据目录；30天正文清理和每日快照运行 |
| 监控和隐私 | HTTP200业务失败也计数；磁盘/备份/清理持久状态巡检；SUPPORT-cloud-private-logging.json；三个timer均active/success |
| 当前线上版本 | SUPPORT-final-cloud-state.json；support patch-71a422f782f3，gateway patch-154c43764757；order/support/gateway healthy |
| 回归 | support-production-final-unit.log：WSL55项通过；前端WSL构建、接口替身与真实云端浏览器通过 |

## 所做决策及取舍

- 复用现有云服务器和已验证DeepSeek配置，避免新建依赖；单机部署边界公开，不承诺跨主机HA。
- 4个模型执行槽、50总在途、60秒排队、45秒协作执行预算、120秒网关等待；50人表示等待者，不是50个模型并行。
- 工程容量基线选P95<=60秒。实测约42秒；这是内部验收目标，不是对外SLA。
- SQLite持久状态+Linux整轮锁，模型只调用白名单读取；写操作必须经身份/状态/确认和持久幂等边界。
- 活跃聊天正文保留30天、每小时有界清理；确认、幂等和工单另行保留，避免重复写。
- 每日上海02:30本地一致性备份，按用户选择暂不自动删除；以磁盘10%且至少2GiB、备份26小时/清理2小时成功新鲜度巡检保护。
- 关闭原始访问日志，保留低基数指标和结构化请求/模型/工具日志；不记录令牌、查询串和私密业务正文。
- 企业微信告警同类冷却10分钟、恢复立即通知，发送失败不计送达。真实机器人配置未齐，未假装已发送。

## 企业微信最终验收

SUPPORT-wecom-live.json：ALARM_SENT、COOLDOWN、RECOVERY_SENT；两条标为演练的消息均获平台errcode=0，未制造真实故障，不声称有人工已读回执。正式systemd巡检已通过LoadCredential读取私有配置，运行success、healthy=true、notification=NO_CHANGE。Webhook与key未进入报告、代码或日志。

截至2026-11-21，order/support/gateway均healthy，巡检/备份/清理定时任务已运行；当前约定任务T080–T094全部完成。工程决策取舍见上文；后续如需改变容量、保留期或容灾等级，按新约束另行验证。

## 保留的生产边界

单机同盘备份不等同异地容灾；本次5分钟样本不代表数天稳定性；普通申请成功不代表真实微信资金到账，秒杀自动售后仍由既有任务跟踪。首次发布发生地址冲突造成网关中断，已修复并如实记录，不宣称零停机。以上不是伪装成已完成的容量/HA承诺。
