# 发布扫描适用性评估

2026-12-08，T108，负责人AI。Netty 4.1.135→4.1.137.Final、Tomcat 10.1.55→10.1.59采用补丁升级处理，不忽略其漏洞。

## 两项限时判断

Spring Framework 6.2.19的两个告警在第三方数据库标为CRITICAL；Spring官方分别定为MEDIUM和LOW。以功能条件核对，而非仅按严重度改低。

| 告警 | 官方必要条件 | 本项目核查 |
| --- | --- | --- |
| CVE-2026-47884 | 使用XsltView，`/**`映射导致未明确指定视图名的视图渲染 | Java订单服务为RestController JSON API，不配置XsltView、视图解析器或模板依赖；Vue页面由Nginx提供 |
| CVE-2026-47890 | MVC/WebFlux通过SSE向其他用户发送攻击者可控的视图片段 | Java服务不提供SseEmitter/FragmentsRendering/SSE视图；Python客服的消息返回不属于该Spring路径 |

仅对`app/order.jar`内`pkg:maven/org.springframework/spring-webmvc@6.2.19`的这两个ID作当前配置不受影响的判断，记录在`.trivyignore.yaml`，到期日2027-01-07。扫描保留`--show-suppressed`供审计；其余CRITICAL仍阻断。不是声称依赖源码已修复，也不代表通用的漏洞不可达性证明。

`ci/check_security_scope.py`在扫描前验证代码/依赖边界、精确ID/文件/PURL范围和到期日。新增视图/SSE相关功能、框架变化、扩大范围、过期都会拒绝沿用判断；CI单测覆盖这些负向场景。该静态门禁只约束当前显式代码，不覆盖未来反射、插件或外部依赖动态注册的所有可能，新增这些能力须重新评估。

Spring 6.2系列已结束开源维护；公开修复要求升级到7.0.9+。后续应单独安排Spring Boot 4迁移及全业务回归，不在部署配置调整中混入未经完整验证的框架大版本迁移，T109保持待办。需要新评估或升级时移除/更新该文件并复验，而非无限延长到期日。

依据：[Spring XsltView公告](https://spring.io/security/cve-2026-47884/)、[Spring SSE视图片段公告](https://spring.io/security/cve-2026-47890/)、[Spring Boot 3.5最后开源版本说明](https://spring.io/blog/2026/06/25/spring-boot-3-5-16-available-now/)、[Trivy精确过滤与抑制结果](https://trivy.dev/docs/latest/configuration/filtering/)。
