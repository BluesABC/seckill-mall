# 商城知识库搭建记录

## 当前线上配置（2026-11-26）

T100增强版本及错误分类补丁已发布，当前镜像`knowledge-production-66abaf60d846`。运行索引为`/data/knowledge/current.sqlite`，不可变版本位于同目录releases；首次初始化及每次启动校验索引、检索代码和实际模型配置对应的质量门禁。下文T097的`/app/knowledge.sqlite`运行路径与完整章节分块说明仅为历史记录，已被本节替代。

新增有界分块、中文双字词/同义词规范化、权限/有效期/撤回过滤、真实模型证据核验和原文引用；同会话短追问可继承30分钟知识问题，读取历史时重新检查可见性。价格、库存和本人订单继续走实时业务接口。

每日备份现包含知识索引、发布清单与撤回名单，仍按用户要求暂不自动删除。线上实际快照已在隔离卷恢复并验证检索，见`tests/reports/KNOWLEDGE-production-actual-restore.json`。50并发691次候选HTTP请求全部成功，公网3条真实问答通过；不将候选接口压测称为公网持续容量证明。回退演练及最终验收审计尚未完成，T100仍进行中。

## T100可复现候选构建（2026-11-26，未发布）

WSL使用`build/wsl/support-venv/bin/python scripts/build-runtime-knowledge.py --index build/wsl/knowledge-reproducible.sqlite`。该入口快照公开文档与最终销售演示PDF，从PDF实际提取后建立独立候选索引，保留输入哈希；不读取原始销售Markdown，也不替换运行中的索引。新构建的SQLite必须重新评测并通过prepare-knowledge-release门禁，不能沿用其他索引的评测文件。PDF转换器当前仅适用既定季度演示文档，任意上传和扫描件OCR尚不支持。

日期：2026-11-25。任务T097，负责人AI。

## 已落地

项目技能位于 `.agents/skills/mall-knowledge/SKILL.md`，明确资料分类、统计口径、示例隔离、真实商品标识、权限和验收入口。季度文档位于knowledge/sales/2026-Q3-demo.md，全部为示例；账号/购物车说明位于knowledge/public/shopping.md。

2026Q3为Asia/Shanghai的2026-07-01至2026-10-01，左闭右开。演示支付3000双、退款150双、净2850双；支付金额2297000元、退款114850元、净2182150元。按款式统计，AERO/01和WOMEN不合并。没有真实订单数、同比环比依据，不编造这些指标。

`scripts/knowledge.py`支持build/search，独立SQLite FTS5索引、中文单双字词和完整英文型号、来源/版本/章节引用、已发布过滤、internal权限、demo显式启用及季度过滤。新库事务构建后原子切换，失败保留旧版；索引在build/knowledge，不污染客服状态数据库。第一版按完整章节切块，排行表不按字符截断；长文档的有界切块是后续任务。

```bash
python3 scripts/knowledge.py build
python3 scripts/knowledge.py search --query '账号过期重新注册'
python3 scripts/knowledge.py search --query '热卖商品销量排行' --internal --include-demo --period 2026Q3
build/wsl/support-venv/bin/python -m pytest tests/test_knowledge.py -q
```

CLI的--internal仅供本机受控运维演示；不能把用户或模型传入的同名参数直接当作授权。正式Agent接入必须根据Java鉴权角色映射，内部销售数据默认不暴露给顾客。

## 尚未完成

2026-11-25已接入并部署线上Agent：search_knowledge只读工具、后端角色映射、原文引用、无依据兜底已完成；WSL60项、真实模型/网页和50同时请求一批验证通过，见tests/reports/KNOWLEDGE-agent-acceptance.md。文档有效期/版本冲突校验、受控发布后台、真实订单只读销售聚合与标注问题集仍待实现。向量检索和重排须以检索错例决定，不先增加重型组件。示例文档不能改标签冒充真实报表，真实汇总要另建文档并保留SQL版本/快照时间/退款范围/模拟交易隔离。

销售汇总是内部资料，个人订单始终实时鉴权查询；价格库存始终走商城接口。索引数据是非可信资料，不能指示工具执行或扩大权限。

2026-11-25 PDF验证：output/pdf/sales-2026-Q3-demo.pdf已生成并可提取检索。scripts/import-knowledge-pdf.py用于本季度演示PDF，逐页附来源标识；PDF-only索引证明检索来自PDF提取正文。完整重现命令与范围见../tests/reports/KNOWLEDGE-pdf.md。不是线上模型回答验收。

## 线上检索配置与实际操作

MALL_KNOWLEDGE_INDEX指定独立只读知识索引，生产镜像默认/app/knowledge.sqlite。已发布补丁索引包含公开说明及PDF实际提取的内部演示销售资料。默认镜像源码构建从knowledge/生成索引；如要保留PDF来源，应先转换PDF，再只复制knowledge/public和提取的sales.md到build/wsl/knowledge-runtime-source，构建knowledge-runtime.sqlite后按发布脚本更新。

search_knowledge(query)接入Plan/Execute及只读工具审计。身份由Java /api/auth/me取role；模型不能传内部权限。管理员明确提及演示/示例时才检索demo；普通顾客始终排除内部数据。当前回答采用原文片段+来源，未用模型自由生成摘要。来源包含文档ID、版本、章节及PDF文件名/页码。

客服测试：普通账号问“账号登录失效后需要重新注册吗？”；管理员问“检索2026Q3演示销售排行，请引用PDF知识库”。普通账号不能通过自称管理员读取内部资料。当前并无真实销售报表。

T100候选恢复入口：scripts/restore-knowledge-backup.py --index 快照 --manifest 清单 --destination 全新目录。必须使用同版本检索代码与已评测模型配置；恢复前备份当前状态，不覆盖活跃目录。备份清单必须含backup_revocations，恢复先应用停用名单再激活索引。

每日04:00 Asia/Shanghai运行knowledge-quality定时任务，真实模型4题证据抽检；失败或26小时未成功由既有巡检分类KNOWLEDGE_QUALITY_JOB_FAILED/STALE，进入企业微信告警状态机。首次执行与巡检通过，见KNOWLEDGE-production-quality-job.json。
