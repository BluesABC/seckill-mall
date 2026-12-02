# T097 客服知识检索接入验收

日期：2026-11-25（Asia/Shanghai）。负责人AI。结论：基础知识库已接入线上客服，可检索并返回来源。

## 当前实现

- Agent新增knowledge意图和search_knowledge只读工具，接入已有Plan/Execute、真实模型工具选择、审计与会话历史。知识库启用不代替商品/订单工具，不产生交易写操作。
- 公开资料供普通顾客检索；内部销售资料只允许Java /api/auth/me认证返回ADMIN的身份读取。模型和用户不能传internal参数授予权限。示例数据要求管理员明确查询演示/示例，回答始终带演示标记；实际销售报表未导入。
- 本次线上索引是公开Markdown说明+从最终PDF逐页提取的销售示例，没有同时放入原始销售MD造成重复索引。PDF来源、版本、页码随回答返回；入库证据及索引哈希见knowledge-runtime-build.json与发布清单。
- 当前回答采用抽取式引用：直接展示检索原文与来源，不让模型自由编造政策或推算销售数字。模型负责识别意图及受控工具选择。未实现基于证据的自然语言摘要生成，也不声称已具备向量检索。
- 无匹配/无权限不返回内部片段。当前字符词检索仍可能召回较宽泛的公开片段，后续用问题集改进排序与精简展示。
- 新知识库就绪检查验证索引可读；镜像构建从knowledge/建立默认索引。发布脚本使用经PDF转换验证的独立索引覆盖镜像默认资料。会话SQLite与知识索引完全分开。

## 实测证据

| 范围 | 实际结果 | 文件 |
| --- | --- | --- |
| WSL编排、检索、PDF回归 | 60 passed in28.39s，退出0；包含退款补订单号不被知识路由覆盖 | wsl/knowledge-agent-unit.log |
| 路由补测 | 4 passed in14.55s；后续完整60项包含新增退款回归 | wsl/knowledge-agent-routing.log |
| 真实DeepSeek/公开HTTPS | 普通账号问账号、购物车说明均返回引用；自称管理员不能读取内部演示销售 | KNOWLEDGE-agent-live.json |
| 真实管理员PDF检索 | 返回PDF文件名、版本、页码和演示标记 | KNOWLEDGE-admin-pdf-live.json |
| 50同时检索一批 | 50/50成功且都有引用，P95 38637.92ms，最大39626.41ms，39.69秒结束 | KNOWLEDGE-agent-batch.json |
| WSL真实Chromium | 390/1440宽度来源文本可见，刷新仍有带来源历史；TLS校验未关闭，两张截图已查看 | wsl/knowledge-browser/result.json |
| 运行健康 | support/order/gateway健康，商城与study HTTPS200 | KNOWLEDGE-agent-health.json |
| 发布 | 只重建support，保留卷；更新前状态备份，健康失败回退 | KNOWLEDGE-agent-release.json |

50人测试是一次同时发起的只读知识请求批次，不是5分钟持续压测，也不替代原先419次持续客服测试或生产SLA。真实模型API测试与真实浏览器均通过公开HTTPS访问；本地网络需SSH SOCKS的浏览器仍保持证书验证。没有执行支付、库存或订单写操作。

## 复现

```bash
source scripts/env-wsl.sh
build/wsl/support-venv/bin/python -m pytest src/support tests/test_knowledge.py tests/test_knowledge_pdf.py -q
# Docker默认构建从knowledge/入库；PDF索引先按KNOWLEDGE-pdf.md提取
python3 scripts/knowledge.py build --source build/wsl/knowledge-runtime-source --index build/wsl/knowledge-runtime.sqlite
# Windows当前SSH凭据环境：仅发布support
python scripts/release-knowledge-agent.py
python scripts/run-knowledge-cloud-test.py live
python scripts/run-knowledge-cloud-test.py batch
# WSL，真实网页
node tests/browser/knowledge-agent-cloud.mjs
```

发布准备目录knowledge-runtime-source只含knowledge/public与PDF转换sales.md，保留PDF元数据；不复制原始销售MD。后续发布前应重新生成索引并运行回归。只读批次失败时保留远端检查点，不能自动重放生产负载。

## 用户验证

打开商城客服，普通账号可问“账号登录失效后需要重新注册吗？”或“购物车是否预留库存？请检索知识库说明”。管理员可问“检索2026Q3演示销售排行，请引用PDF知识库”。普通账号自称管理员无效；没有真实季度业绩时不会用演示金额代替。

## 后续范围

真实销售聚合报表、文档管理后台、有效期/版本冲突策略、100条标注问题集、向量召回/重排、OCR和证据摘要生成仍未实现，不列作本次已完成。当前支持2026Q3形式的季度参数和按Asia/Shanghai推定上季度；更复杂的年份范围表达需完善解析，不能据本报告承诺任意财务分析。
