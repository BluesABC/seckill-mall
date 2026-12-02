# PDF转换与知识检索验证

2026-11-25，T098，AI，完成。此项不代表T097线上Agent接入完成。

生成文件：output/pdf/sales-2026-Q3-demo.pdf，3页，中文文字层，三页已渲染为PNG并逐页查看，无重叠/截断。所有数字仍为演示。浏览器打印使用系统Noto Sans CJK字体，不需要外网字体。

链路：季度Markdown仅用于生成PDF → pypdf从最终PDF逐页提取 → 独立转换文本目录 → SQLite FTS5独立索引 → 带内部/demo权限的检索。转换器不读取原始Markdown正文；来源记录PDF名、SHA256和页码。统计数据未上传外部服务。

WSL命令：
```bash
source scripts/env-wsl.sh
build/wsl/support-venv/bin/pip install -r scripts/requirements-knowledge-pdf.txt
node scripts/build-knowledge-pdf.mjs
build/wsl/support-venv/bin/python scripts/import-knowledge-pdf.py output/pdf/sales-2026-Q3-demo.pdf --output build/wsl/knowledge-pdf-source/sales.md
python3 scripts/knowledge.py build --source build/wsl/knowledge-pdf-source --index build/wsl/knowledge-pdf-only.sqlite
python3 scripts/knowledge.py search --index build/wsl/knowledge-pdf-only.sqlite --query '热卖商品排行' --internal --include-demo --period 2026Q3
build/wsl/support-venv/bin/python -m pytest tests/test_knowledge.py tests/test_knowledge_pdf.py -q
```

结果：6 passed in2.24s；提取3页1836字符，检索找到总览2182150元（排版为2,182,150）、排行净销量1140双、第一款净销售额910860元。默认公共或未开启示例检索均不能返回内部示例。证据在wsl/knowledge-pdf-{test.log,extraction.json,build.json,search.json}。

边界：验证了可选文字PDF的提取→索引→检索，没有调用模型生成答案，也没有接入云端聊天。转换入口针对本季度演示资料，元数据明确internal/demo，不能作为任意上传文件的自动发布入口。扫描件、图片表格OCR、复杂多栏阅读顺序尚未支持；空文字页/加密文件拒绝处理。主索引不同时装入原始MD和其PDF副本，避免重复召回。
