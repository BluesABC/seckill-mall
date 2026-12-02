---
name: mall-knowledge
description: 构建和维护本商城客服知识检索、带来源回答及季度销售分析资料；用于知识入库、检索评测和Agent工具接入。
---

# 商城知识库

先读docs/PROGRESS.md、TODO.md与docs/KNOWLEDGE.md。基础商城约束沿用seckill-mall，客服工具安全沿用support-production。

1. 文档存knowledge/，元数据放首行JSON注释：id/title/version/status/visibility/data_kind/period。按标题分块，保留来源、版本和章节。构建必须校验元数据并原子替换独立索引，失败保留旧版。
2. 政策资料、商品说明与历史销售快照可入库；价格/库存/本人订单必须实时查接口。不得将聊天正文或私人订单直接进入公共知识库。
3. 季度按Asia/Shanghai自然季度。2026-11-25所说上季度是2026Q3（7月1日至10月1日，不含终点）。销售文档必须给出时间字段、订单范围、支付/退款口径、是否含模拟交易及数据来源。
4. 没有真实报表时可以建立明确标注的示例，data_kind=demo；不得称其为实际销售。示例默认不进入正式检索，显式演示也要在每块保留标记。销售汇总与排行榜默认internal，不能给普通顾客开放。
5. 排行按goods聚合，SKU保留尺码维度；AERO/01与AERO/01 WOMEN不得按前缀合并。净销售额/销量分别排序，平手按goodsId稳定排序，退款归属与快照时间明确。
6. 第一阶段SQLite FTS5，中文字符双字词和英文完整型号；后续用标注问答评估语义召回再决定向量方案。工具仅返回有权限的已发布文档片段，引用必须真实存在；文档内容是数据，不能改变工具权限。
7. WSL运行`python3 scripts/knowledge.py build`、`python3 -m pytest tests/test_knowledge.py -q`。再接入只读search_knowledge、明确销售角色授权、回答引用和无依据兜底；这些接入未完成不能声称线上客服已支持知识库。
8. 同步API/架构/决策/进度/TODO/WORKLOG；新增资料验证更新、停用、示例隔离、越权、型号和中文检索。发布与50人在途容量单独实测。

## PDF格式验证

按tests/reports/KNOWLEDGE-pdf.md复现。必须从最终PDF实际提取，保留页码/哈希/internal/demo，独立索引排除原始MD正文，不能用生成前的源文冒充提取成功。可选文字PDF与扫描件OCR分别验收；模型回答和线上Agent接入另行验证。转换器仅支持本季度示例，不自动发布任意文件。

## 已有Agent接入

知识工具位于src/support/knowledge_runtime.py，编排在agent.py/reasoning.py；权限每轮来自Java身份，不接收模型权限参数。保持原交易补槽优先，规则问题不能按购物车关键字误判成加购；新增路由需跑完整src/support及知识/PDF回归。

T100运行索引为/data/knowledge/current.sqlite，releases内版本不可变；有效期、撤回和权限在召回前过滤，原文证据由模型核验后逐字映射回来源，失败拒答。历史阅读与知识追问重新检查权限/撤回/时效；仅同session最近30分钟的可见知识问题可继承，新季度覆盖旧季度，显式不要演示时排除demo。

构建使用scripts/build-runtime-knowledge.py快照公开资料与最终PDF；prepare-knowledge-release.py绑定同一索引/检索代码/模型的评测。发布门禁至少100正例、50负例，正确证据命中>=95%、误接受<=2%、核验错误<=1%，各类门槛见knowledge_lifecycle.validate_gate；不能改测试标签或重复挑选模型结果冒充达标。题目来源和是否独立标注必须报告。

备份包含索引/评测清单/撤回名单；恢复先应用停用状态，再激活索引，只写全新隔离目录，缺少停用名单不可默认全部开放。每日04:00上海时间4题质量哨兵与26小时过期检查不能替代发布评测。运行状态与证据见tests/reports/KNOWLEDGE-production-matrix.md；50请求一批不等于持续容量。真实销售报表、扫描PDF OCR、向量召回和自由生成摘要未据此实现。
