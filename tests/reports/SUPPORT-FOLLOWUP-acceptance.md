# T075 追问与商品扩充验收

日期：2026-11-19，WSL2 Linux，Python 3.12。仅本机seckill-mall-support-lab、HTTP18891，未修改线上或日常数据。

- `python -m pytest src/support -q`：15/15通过，退出0，包含真实LangGraph/LangChain及缺尺码→缺数量→确认前不写入→确认后真实参数测试。[单元结果](wsl/support-followup-unit.log)。
- `/tmp/mall-support-venv/bin/python tests/support_followup_live.py`：真实DeepSeek模型、Java/MySQL目录与购物车，依次发送“我要买 Nike Alphafly 4”“42码”“2双”，确认前购物车为空，确认后42码SKU数量2。[接口证据](wsl/support-followup-live.json)。
- 源码构建support/gateway镜像并更新本机隔离服务；商品图随网关重新构建，文件全部存在且小于500KB。
- Nike公开目录实取并保留33款来源记录；新导入款式具有38–45码八个独立演示SKU。价格、库存与SKU尺码为演示配置，不代表官网实时销售条件。再次运行导入器无Added输出，未重复新增已有标题，未重置现有库存。
- 修正原导入脚本的硬编码admin/admin和单页存在性检查，改为本机env及分页目录检查。来源见[来源记录](../../docs/NIKE-SOURCES.json)。
- 真实模型写操作仍由不可变确认token和Java业务权限/库存检查约束。这里没有重跑支付、售后、秒杀负载和HA测试。
