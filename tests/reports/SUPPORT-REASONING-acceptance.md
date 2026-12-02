# T079 客服工具与推理编排验收

日期：2026-11-19。环境：WSL2 Ubuntu / Linux 6.18.58.1，Python3.12，LangGraph1.2.23、LangChain1.5.2，固定依赖同src/support/requirements.txt。

实现：route→plan→reason→act→observe→reflect，剩余读取/有界重试返回reason，结束后execute→verify。源码见src/support/reasoning.py及agent.py。模型规划仅在批准步骤内；读工具使用bind_tools实际tool_calls，参数严格校验；写工具仍需服务端确认token。反思只能建议有限读取重试，不能绕过权限、重新执行写操作或无依据否定成功事实。普通退款计划先查订单再查既有工单，请求内缓存避免重复读取。

| 验收 | 结果 | 证据 |
| --- | --- | --- |
| WSL Python编排及安全边界 | 26/26，退出0 | [单元记录](wsl/support-reasoning-unit.log) |
| 模型计划、实际tool_calls、观察、模型反思、最终校验 | 真实DeepSeek通过，退出0 | [协议证据](wsl/support-reasoning-live.json) |
| 加购确认/重放、本人权限、退款申请与MOCK结算、退货收货退款、人工工单 | 真实Java/MySQL通过，退出0 | [业务证据](wsl/support-live.json) |
| 人工→加购补槽→订单查询 | 真实模型通过，旧工单保留 | [切换证据](wsl/support-topic-live.json) |
| support源码镜像及专用Nginx代理 | 构建和启动通过 | 本机compose.support.yml |

关键测试覆盖：503只读失败最多重试一次、403即使模型要求也不重试、非法工具调用不能变成写入、非法计划使用批准计划兜底、实际模型协议和反思被审计、退款两次读取后才生成确认、明确订单查询在分类模型暂时异常时仍可进入批准路由。原退款补槽、话题切换、跨用户确认、并发确认、失败不伪造成功等回归同时通过。

命令：

```bash
/tmp/mall-support-venv/bin/python -m pytest src/support -q
/tmp/mall-support-venv/bin/python tests/support_reasoning_live.py
SUPPORT_TEST_ADMIN_PASSWORD=admin /tmp/mall-support-venv/bin/python tests/support_live.py
/tmp/mall-support-venv/bin/python tests/support_topic_live.py
```

过程修复：Reflection误停止成功查询、模型步骤名称不规范、分类模型短暂失败导致明确查询丢失。规划不合法或工具选择不合法会记录fallback协议；本次真实协议证据明确验证model_plan、model_tool_calls与model_reflection，而非把兜底流程称作模型调用成功。

边界：仅本机18891隔离环境更新，云端尚未升级；退款资金闭环仍为MOCK。图为交易安全约束下的混合工作流，不是任意任务/任意工具的通用自主Agent。模型规划/反思不读取原始订单工具结果；审计只保存计划/协议/状态，不保存模型内部推理。未重跑Java业务源码测试、UI布局、C++/MQ容量或HA验收（本次Java与前端源码未变）。
