# Python 客服服务（T073）

Java保留身份认证、订单和库存事务；Python使用LangGraph的route/execute节点管理每轮决策，LangChain工具封装业务HTTP接口，langchain-openai接入DeepSeek。服务只在Docker内网监听8090，网关沿用HTTPS Cookie/CSRF和Bearer转换。Python每轮重新向Java验证会话，不接受客户端userId、角色或手机号作为权限。

## 可用流程

- 商品与规则继续复用Java实时SQL/公开规则检索。用户选择具体尺码和数量后，经Python确认记录调用Java购物车最低数量接口；购物车不占库存。
- 本人普通订单查询、物流及明细；秒杀查询支持显式order_kind=SECKILL。秒杀售后转人工，尚未扩展到本次普通订单售后状态机。
- 未发货PAID订单可提交REFUND；DELIVERED订单在签收后7天内可提交RETURN。这是本项目本次采用的演示规则，不是对所有电商业务的统一承诺。提交时Java检查实际状态，审核与资金执行分离。
- 普通售后：SUBMITTED→APPROVED→RETURNING→RECEIVED→REFUND_PENDING→CLOSED；REFUND审核后直接REFUND_PENDING。REJECTED终止申请。管理员批准退货时必须提供实际退货地址；用户只能为本人获批工单填物流。
- MOCK支付可由管理员settle完成原子退款和一次库存回补。真实微信意图或WECHAT模式拒绝该入口，不能用模拟结算伪造真实退款。真实微信退货后的自动资金结算仍需渠道扩展和真实商户联调；当前可收集申请并进入人工处理。
- 人工请求、投诉或连续两次失败创建HUMAN工单；创建成功后停止自动操作，待管理员处理。人工入口是可持久化的工单队列，并非实时人工聊天。

## 安全和持久化

确认token由服务器生成，绑定认证用户、不可变动作参数及五分钟有效期。客户端只能携带token确认，不能修改待执行参数。SQLite在事务中把PENDING改为EXECUTING，成功后保存DONE结果；并发确认只执行一次。失败/崩溃后的EXECUTING不会自动重做，应先查询原购物车/工单，数据库申请幂等键进一步兜底。确认后的明确失败目前同样保留EXECUTING，优先避免重复写。

SQLite放在support-data卷，保存确认记录、失败计数、人工接管状态和无凭据的工具审计。单实例运行；未实现跨实例分布式会话/锁或HA。每用户每分钟最多20条审计额度（对话和工具分别计数），模型并发上限4。消息最多9条、单条1000字符。工具白名单、Pydantic参数校验和Java权限检查共同限制操作，模型生成内容不作为数据库事实。

DeepSeek默认思考模式不支持命名tool_choice，结构化意图提取显式关闭thinking；用LangChain with_structured_output(Decision,method=function_calling)。模型仅接收对话，不发送工具查询到的订单/地址结果；回复私有事实使用真实工具返回值。官方依据：[DeepSeek](https://api-docs.deepseek.com/guides/thinking_mode/)、[LangGraph](https://docs.langchain.com/oss/python/langgraph/overview)、[LangChain tools](https://docs.langchain.com/oss/python/langchain/tools)。

## 部署与复跑

先执行014迁移并更新Java和网关镜像，再启用deploy/compose.support.yml。`MALL_SUPPORT_AGENT=1 bash scripts/stack.sh up`保留默认Sentinel选择；云端域名部署还需保留compose.domain.yml，不能丢失现有TLS覆盖层。环境变量沿用MALL_SUPPORT_ENDPOINT、MALL_SUPPORT_MODEL和MALL_SUPPORT_API_KEY，只在部署机填写，不提交密钥。

Linux环境安装（先安装再测试，不在验收脚本中静默安装）：

```bash
python3 -m venv build/wsl/support-venv
build/wsl/support-venv/bin/pip install -r src/support/requirements.txt
```

独立验收配置使用`python3 scripts/prepare-deploy.py --path build/wsl/support-lab.env`生成随机密码，再把其端口设为18891、子网设为172.30.108.0/24、网关172.30.108.10、可信代理正则对应单个网关IP。填入测试所需DeepSeek配置，不复用业务卷。然后：

```bash
bash scripts/test-support-wsl.sh
```

脚本保留独立卷与测试订单，不自动删卷；重复运行注册数量受真实限流约束。用户需要真实DeepSeek密钥才能通过最后模型联调，缺失会失败，不以替身通过冒充真实调用。

## T075 商品追问

Decision.product_name/size/quantity支持商品名、EU尺码和数量补槽。购物上下文保留30分钟并绑定已认证用户；只有真实目录唯一SKU且尺码数量明确后才生成确认。示例：我要买Nike Alphafly 4→询问尺码→42码→询问数量→2双→确认→加购。验证入口`python tests/support_followup_live.py`，限定本机18891；源码测试现为15项。Nike目录更新用`python scripts/import-nike-demo.py --base http://127.0.0.1:18891 --env build/wsl/support-lab.env`，需BeautifulSoup4/Pillow；新增款式38–45码为演示SKU，价格库存非官方实时值，来源保存在NIKE-SOURCES.json。

目录导入工具依赖单独安装：`pip install -r scripts/requirements-catalog.txt`。它们不进入Python客服运行镜像。

## T077 最新指令优先

明确新加购、查订单或售后指令可以中断人工接管和旧退款上下文。原人工工单持续存在；旧PENDING确认作废，结果未知的EXECUTING不重做。新任务重新识别参数、验证权限并要求确认。缺少尺码/数量/退款原因的正常追问不作为执行失败计数。`python tests/support_topic_live.py`验证真实DeepSeek跨话题及原工单保留。该规则替代前文“人工接管后停止自动操作”的永久限制；无新明确指令时仍保留人工接管。

## T079 Plan/Execute、ReAct与Reflection

当前图替代早期route→execute：route→plan→reason→act→observe→reflect；剩余只读步骤或一次临时失败重试返回reason，结束后execute→verify。reasoning.py实现编排，agent.py保留业务权限和确认。

- Plan：模型输出批准步骤内的结构化计划，服务端验证完整性；非法或缺步骤时使用批准计划。退款计划先查本人订单，再查本人已有售后，避免重复申请；之后验证资格并等待确认。
- Tool Call：DeepSeek通过LangChain bind_tools输出实际tool_calls，名称和参数必须与当前批准步骤一致。只读工具进入模型工具集合；写工具只在用户确认后由服务端执行，模型不能直接提交退款。
- ReAct：选择当前工具→执行→形成真实状态观察→反思→执行下一步。一次请求最多4个读取尝试，暂时性502/503/504只允许一次只读重试；401/403、未知写结果均不能重试。
- Reflection：独立模型评估成功/失败及重试建议，程序验证事实和预算。模型不能无依据否定成功工具事实，也不能以反思为由越权或自动重做写操作。订单原文、地址和认证头不发送给规划/工具选择/反思模型，只发送批准动作及执行状态。
- Verify：防止错误结果被写成成功，检查确认信息完整性；agent_runs保存计划、tool_calls协议、观察状态和结果校验摘要，不保存模型内部推理。SQLite仍是单实例持久化，不承诺分布式工作流恢复。

这是面向交易安全的受控混合流程，任务边界由服务端批准，不是可以任意调用工具的通用自主代理。意图解析最多15秒，规划/工具选择/反思模型各5秒；客服专用Nginx代理等待90秒，沿用原Cookie/CSRF/可信代理头，不改其他接口超时。

回归：`python -m pytest src/support -q`；真实模型协议验证：`python tests/support_reasoning_live.py`。手工将测试管理员改为admin后，既有全链路脚本使用`SUPPORT_TEST_ADMIN_PASSWORD=admin python tests/support_live.py`，bootstrap配置继续保留合法长密码。

2026-11-25 T097：线上已启用search_knowledge只读工具，公开账号/购物说明与内部演示PDF可按角色检索，回答带来源。保留原商品/订单API和确认边界；真实销售排行尚未导入。配置、测试问法与范围见KNOWLEDGE.md。

T103优惠券增量（未发布）：query_coupons仅GET当前身份钱包，明确本人券查询走批准只读计划与程序化答复，展示中文状态/面额/门槛。无发券、领取或核销权限；下一轮模型历史仅包含答复，不带券明细。真实Python到Java及浏览器展示联调待完成，不能以替身测试宣称生产验收。
