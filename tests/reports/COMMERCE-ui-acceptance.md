# T096 购物车、订单与账号保留验收

日期：2026-11-21（Asia/Shanghai）。负责人：AI。状态：完成并上线。

用户要求：参考Nike优化商城UI，尤其购物车/订单动作要有按钮样式；注册账号应保存，不能因一段时间未使用而需要重新注册；工程决策由AI先选择再说明。

## 已交付与选择

- 实际查看UI/nike01.png；参考 https://www.nike.com/cart 的清单+摘要结构，保留原创SNKR//DROP品牌、现有图片、Vue3/TypeScript及样式体系，不复制Nike商标/素材。
- 主要动作黑底白字，次动作白底描边、全圆角、至少44px；移除/刷新/取消/收货/删除配18px辅助SVG，保留文字和焦点。收银台、地址、售后动作沿用统一按钮。
- 清单/摘要桌面双栏，1000px以下单列，解决768px鞋名挤压；订单状态、价格、付款截止与操作区分层，收货/凭证可展开。
- 发现购物车PUT对mode的严格字段校验错误，普通调用不传mode应设置绝对数量；已修复，客服mode=minimum含义保持。
- 账号已有MySQL持久化且无TTL自动删除。线上命名卷seckill-mall-cloud_mysql-data挂载/var/lib/mysql，未替换/删除卷。发布前后逐行核对26个既有账号的用户名、密码摘要、创建时间摘要，均保留。发布前完整MySQL一致性备份0600，位置见发布JSON。
- 登录有效期选择维持两小时，避免永久凭证。HTTPS只把非凭证browserSessionId等元数据保存localStorage，密钥仍是HttpOnly/Secure/SameSite=Strict Cookie；HTTP开发令牌仍在sessionStorage。记住用户名，不存密码。登录失效、重复注册都引导原账号登录。

## 证据与范围

| 要求 | 证据 | 结论 |
| --- | --- | --- |
| 前端原生Linux类型检查和生产构建 | wsl/commerce-ui-web.log | vue-tsc+Vite退出0，最终构建3.71秒 |
| Java回归与产物 | wsl/commerce-ui-java.log | 11项通过，verify成功，52.722秒 |
| 原样/候选/上线三断点 | wsl/commerce-ui/{before,candidate,after}/ | 1440/768/390截图与结果；最终after退出0，无页面错误和横向溢出 |
| 按钮真实交互 | wsl/commerce-ui-after.log、tests/browser/commerce-ui-cloud.mjs | 数量1→2→1、移除、打开/关闭模拟收银不支付、取消、删除均通过 |
| 有效登录恢复 | wsl/commerce-ui/after/result.json | 关闭标签页再开仍为原账号 |
| 失效后账号仍可用 | 同上 | 清除Cookie后触发重新登录，原用户名/密码得到相同userId，未重新注册；没有假称实际等两小时 |
| 发布前后账号保留 | COMMERCE-ui-release.json | 26条既有账号摘要一致，MySQL/Redis/support未重建 |
| 源码样式检查 | wsl/commerce-ui-lint.log | 0 FAIL、0 WARN；真实订单字段间两条分隔线按app规则保留并写明原因 |
| 静态视觉组件检查 | wsl/commerce-ui/inspect-{cart,orders}/report.json | 两页均0 FAIL、各1 WARN；基于实际渲染DOM导出组件，交互由真实浏览器另证 |
| 运行健康 | COMMERCE-ui-health.json | order/gateway/support healthy，商城和study HTTPS200 |

真实HTTPS浏览器经加密SSH SOCKS访问，TLS验证开启；没有使用忽略证书错误。测试账号是独立ui_durable账号，凭据只在build/wsl私有文件，不进报告。只取消/隐藏该账号自己的测试订单，无实际付款。

## 发布与回退

scripts/release-commerce-ui.py在现有固定镜像上构建小范围修复：订单JAR只替换Retail.class，其他所有JAR条目逐项一致；网关仅替换生产静态资源。保留之前镜像及配置快照，健康失败回旧引用。镜像标签、哈希、备份路径和差异范围见COMMERCE-ui-release.json。本次无SQL迁移，保留商城与学习站路由配置。

## 视觉复核记录

ROUND 1
Seen in one second: 商品清单、摘要和订单状态清楚，但768px双栏挤压鞋名。
Idea (one sentence): 用黑白运动商城的明确按钮连接选鞋到订单管理。
Live thing: 数量、购物车、订单操作均调用真实接口。
Layout words by section: title=同一左边线 / cart=清单+摘要 / order=状态、商品、详情、操作。
Scores: design 6.5 · usability 6.5 · creativity 6 · content 8 → overall 6.6
Caps applied: 平板商品名多行挤压，不能凭桌面通过宣称全断点可用。
Top three problems (most visible first), each with the screenshot it shows in and the fix:
1. candidate/cart-768.png双栏把鞋名挤成窄列：1000px以下改为单列。
2. 数量文字折行：标签nowrap、数量选择固定76px。
3. 支付与取消分散两侧：并入同一订单操作区，刷新按钮不跟筛选标签拉高。

ROUND 2
Seen in one second: 鞋款、数量与订单金额清楚，动作有真实按钮轮廓。
Idea (one sentence): 保留熟悉的商品与价格信息，用一致动作样式减少误点。
Live thing: 上线真实购物车和订单路径，开收银台不等于付款。
Layout words by section: title=紧凑标题+继续选购 / cart=宽清单、窄摘要，窄屏上下排列 / order=一笔订单一组操作。
Scores: design 7.5 · usability 8 · creativity 6.5 · content 8 → overall 7.5
Caps applied: 交易工作区沿用品牌，不为追求创意添加装饰或假商品。
Top three problems (most visible first), each with the screenshot it shows in and the fix:
1. cart桌面少量商品下左侧空白（hero-void WARN）：右侧是实际订单摘要；单件真实数据不补假商品，属于有用途的双栏留白。
2. 历史订单可能长于一屏（first-screen-density WARN）：首笔状态与商品可见，保留真实历史列表和状态过滤，不删真实订单来迎合仪表。
3. 手机上常驻客服浮钮会覆盖滚动内容的一小角：保持既有客服入口，主要操作在下方完整可触达；截图及交互验证未遮挡按钮。

最终after六张截图均已实际查看。未新增网络图片或第三方字体；继续使用本项目原创鞋图，来源沿用既有资产记录。没有新增示例营销承诺。

## 完成审计

用户指定的购物车、订单按钮样式、Nike方向参考、账号长期数据库保留、失效后使用原账号和决策说明均有实现与证据。原账号在订单服务重启后可登录，发布前后既有记录一致。登录两小时有效期没有改成账号有效期；清除浏览器数据后仍需原账号登录。本次不扩展为跨主机数据库灾备、永久登录或真实支付验收。文档API/架构/决策/进度/TODO/变更/缺陷/工作记录已同步。
