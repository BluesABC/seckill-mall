# T073 客服升级验收（2026-11-19）

## 实现范围

Python FastAPI + LangGraph + LangChain，真实DeepSeek结构化意图识别和Java业务工具；商品卡确认加购、本人普通/秒杀订单查询、普通退款与退货申请、管理员审核、退货物流、收货、MOCK退款结算、人工工单。确认记录、失败计数及工具审计通过SQLite独立卷保存。交易、权限和库存事务留在Java。

## 实测结果

环境：WSL2 Ubuntu，Linux 6.18.58.1-microsoft-standard-WSL2，Python 3.12.3，Java 21.0.13，Node 22.20.0，Docker 29.8.2。依赖版本固定于src/support/requirements.txt（LangGraph 1.2.23、LangChain 1.5.2、langchain-openai 1.8.3）。

| 检查 | 结果 | 证据 |
| --- | --- | --- |
| LangGraph/LangChain编排、跨用户确认、重放/并发、过期、工具错误、人工接管及商品卡参数 | WSL 14/14，通过，退出0 | [单元结果](wsl/support-unit-final.log) |
| Java verify，包含微信安全与规则检索测试 | 11/11，通过，退出0 | [最终Java结果](wsl/support-java-final.log) |
| Vue TypeScript和生产构建 | 通过，退出0 | [完整WSL记录](wsl/support-final.log) |
| order/gateway/support/migrate源码镜像构建 | 通过 | 同上 |
| 真实Java/MySQL：确认前无加购、跨用户拒绝、确认重放只写一次 | 通过 | [业务结果](wsl/support-live.json) |
| 普通退款申请、本人权限、管理员权限、重复结算 | 通过 | 同上 |
| 退货申请→审批→物流→收货→退款处理→重复结算 | 通过；测试SKU最终库存仍为30，无重复回补 | 同上 |
| 人工工单持久化 | 通过 | 同上 |
| 真实DeepSeek→LangGraph→Java订单工具 | 通过，非模型替身 | 同上 |
| WSL Chromium真实查询、人工工单、工单刷新、无页面JS异常 | 通过，390/1440宽度 | [手机截图](wsl/support-ui/mobile.png)、[桌面截图](wsl/support-ui/desktop.png) |

主要复跑命令：

```bash
MALL_SUPPORT_PYTHON=/tmp/mall-support-venv/bin/python bash scripts/test-support-wsl.sh
/tmp/mall-support-venv/bin/python -m pytest src/support -q
mvn -B -f src/order/pom.xml -Dmall.build.directory=/tmp/mall-support-order verify
/tmp/mall-support-venv/bin/python tests/support_live.py
source scripts/env-wsl.sh && node tests/browser/support-agent-live.mjs
```

最终Java检索入口仅提供规则/SQL结果，避免Python路由后再次调用Java模型；该增量经过Java verify、源码订单镜像更新及业务/浏览器联调复跑。最后独立Python测试为14项，完整日志早期记录的13项是增加商品卡参数测试前的结果。

## 边界及恢复记录

- 测试只操作seckill-mall-support-lab及其卷/账号。日常商城和云端数据库未迁移，公网域名未升级本次客服。
- 此为普通订单客服专项；没有重跑C++/MQ秒杀交易和容量测试。为释放本机资源，基础栈就绪后暂停了本次隔离栈的C++、Broker和NameServer；Java/MySQL/Redis及Python继续完成普通订单专项。
- 过程发现并修复Nginx重复proxy_read_timeout配置；DeepSeek thinking不兼容强制tool_choice，意图提取已显式关闭thinking。
- 本机同时运行多套历史环境，出现WSL WSAETIMEDOUT和构建DNS失败。停止自有隔离栈后WSL恢复，最终WSL镜像构建与所有上述验收通过，未重启或清理其他项目。
- MOCK退款闭环已实测。真实微信资金结算、秒杀售后自动处理、实时人工聊天及跨实例HA不在本次已验证范围；真实微信请求绝不走MOCK结算。
- SQLite EXECUTING状态在崩溃/响应未知时保留，避免自动重复写；需要查询原购物车/工单后处理。不提供无依据的“退款到账”承诺。
- 代码、接口契约及运维说明见[客服说明](../../docs/SUPPORT-AGENT.md)。
