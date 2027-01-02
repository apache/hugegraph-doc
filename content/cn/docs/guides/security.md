---
title: "报告安全问题"
linkTitle: "安全公告"
weight: 7
# Archives without their own security page link to this latest guide.
version_shared: true
---

> [!CAUTION]
> **部署方是生产与公网安全的“第一责任人”**
>
> 将 HugeGraph 暴露在公网或投入生产环境时，**部署方与运维方必须承担首要安全责任，切勿轻视或抱有侥幸心理**。请始终遵循**最小化信任原则（Zero Trust / Least Privilege）**，通过**纵深防御组合策略**保护系统：
>
> - **默认鉴权关闭，上线必开**：启用认证与授权、替换默认弱口令、显式设置强随机 `auth.token_secret`，按角色与资源粒度实施最小权限授权。
> - **严禁核心端口裸露公网**：不得将 Gremlin、Cypher、PD、Store（HTTP 无内置鉴权）、Vermeer 或管理接口直接暴露在公网；仅允许受控网关、VPC/内网或 VPN 接入。
> - **多层访问控制叠加**：将 `white_ip.status = enable` IP 白名单、HTTPS/TLS 加密、反向代理/防火墙/安全组与容器/进程隔离组合使用，单一机制不能替代整体防护。
> - **运行时与脚本收紧**：保持 Groovy `policy` 开启，使用专用 TLS 证书（禁用演示 keystore），及时升级到已修复 CVE 的受支持版本。
> - **审计可追溯**：保留并严格限制 `audit-*.log` 读取权限（`auth.audit_log_rate` 只控制每用户的最大日志输出速率，不是启停开关）。
>
> IP 白名单管理见 [IP 白名单 API](/cn/docs/clients/restful-api/other/)，鉴权与 TLS 配置见 [权限配置](/cn/docs/config/config-authentication/) 与 [HTTPS 配置](/cn/docs/config/config-https/)，进程隔离见 [Server 快速开始](/cn/docs/quickstart/hugegraph/hugegraph-server/#31-使用-docker-容器-便于测试)。

![HugeGraph 生产安全纵深防御分层总览（外网 TLS/反向代理、Server 鉴权与 RBAC、PD/Store 集群内隔离）](/images/docs/diagrams/security-defense-layers.png)

## 报告 Apache HugeGraph 的安全问题

> [!WARNING]
> **漏洞报告范围**
>
> 近期社区已收到较多关于图查询语言灵活性的安全反馈。在 HugeGraph 安全体系整体重构完成前，对于在**不启用或跳过 Auth 系统/避开授权身份**的前提下执行 DSL 查询的情况，此类已知风险将**不再单独视为新漏洞**进行处理。
>
> 如果在**已开启 Auth 系统**的环境中仍能以**匿名或未授权身份访问**并利用漏洞，或者成功**绕过 IP 白名单 / 逃逸容器**造成严重越权或底层系统破坏，仍属于高危安全漏洞，欢迎向社区报告。

遵循 ASF 的规范，HugeGraph 社区对**解决修复**项目中的安全问题保持非常积极和开放的态度。

我们强烈建议用户首先向我们的独立安全邮件列表报告此类问题，相关详细的流程规范请参考 [ASF SEC](https://www.apache.org/security/committers.html) 守则。

请注意，安全邮件组适用于报告**未公开**的安全漏洞并跟进漏洞处理的过程。常规的软件 `Bug/Error` 报告应该使用 `Github Issue/Discussion`  或是 `HugeGraph-Dev` 邮箱组。发送到安全邮件组但与安全问题无关的邮件将被忽略。

独立的安全邮件 (组) 地址为： `security@hugegraph.apache.org` 

安全漏洞处理大体流程如下：

1. 报告人私下向 Apache HugeGraph SEC 邮件组报告漏洞（尽可能包括复现的版本、相关说明、复现方式与影响范围等）
1. HugeGraph 项目安全团队与报告人私下合作并商讨漏洞解决方案（初步确认后可申请 `CVE` 编号予以登记）
1. 项目创建一个新版本的受漏洞影响的软件包，以提供修复程序
1. 合适的时间可公开漏洞的大体问题并描述如何应用修复程序（遵循 ASF 规范，公告中不应携带复现细节等敏感信息）
1. 正式的 CVE 发布及相关流程同 ASF-SEC 页面
{.steps}

## 已发现的安全漏洞 (CVEs)

### [HugeGraph](https://github.com/apache/hugegraph) 主仓库 (Server/PD/Store)

- [CVE-2024-27348](https://www.cve.org/CVERecord?id=CVE-2024-27348): HugeGraph-Server - Command execution in gremlin
- [CVE-2024-27349](https://www.cve.org/CVERecord?id=CVE-2024-27349): HugeGraph-Server - Bypass whitelist in Auth mode
- [CVE-2024-43441](https://www.cve.org/CVERecord?id=CVE-2024-43441): HugeGraph-Server - Fixed JWT Token (Secret)
- [CVE-2025-26866](https://www.cve.org/CVERecord?id=CVE-2025-26866): HugeGraph-Server - RAFT and deserialization vulnerability

### [HugeGraph-Toolchain](https://github.com/apache/hugegraph-toolchain) 仓库 (Hubble/Loader/Client/Tools/..)

- [CVE-2024-27347](https://www.cve.org/CVERecord?id=CVE-2024-27347): HugeGraph-Hubble - SSRF in Hubble connection page

## 升级到 1.8.0 时如何调整 Gremlin 脚本 {#groovy-script-policies}

Server 和 Store 默认对 Gremlin 查询与任务、Schema 模板及 Store 扫描过滤启用 Groovy 脚本策略（`policy`）。
构建与运行统一使用 **Java 17**。请移除安装 SecurityManager 的 JVM 参数，否则服务会拒绝启动。
先在测试环境验证现有查询、序列化器和插件，再升级生产环境。

> [!DETAILS]- 展开 `policy` 兼容写法、权限别名与超时上限说明
>
> 下面示例通过同步 `POST /gremlin` 统计 `DEFAULT-hugegraph` 中的顶点数，并将 `g` 绑定到它的遍历源：
>
> ```json
> {"gremlin":"g.V().count()","aliases":{"g":"__g_DEFAULT-hugegraph"}}
> ```
>
> | 常见写法 | 兼容 `policy` 的做法 |
> | --- | --- |
> | `graph.traversal().V()` | 改用 `g.V()`。 |
> | `graph.addVertex(...)` | 改用 `g.addV('person').property('name', 'alice').iterate()`（需匹配已有 Schema；若要求指定 ID 请显式传入）。 |
> | `graph.authManager()` | 改用 REST 管理接口，管理员同样适用。 |
> | 末尾 `tx().commit()` | 非 Session 下直接省略；需要显式提交或回滚时改用 Session。 |
> | 线程或自定义 Java 调用 | 在客户端代码中控制线程或调用自定义 Java 逻辑。 |
>
> - **权限与别名：** 开启鉴权后，执行脚本或字节码前需要目标图 `GREMLIN` 资源的 `EXECUTE` 权限，常量表达式也不例外；
>   缺少该权限会返回 HTTP 403 或 `FORBIDDEN`。图数据权限需单独授予。
>   同步查询省略 `aliases` 时，需对所有已注册图拥有 `EXECUTE`。
> - **Session：** 开启鉴权时，每次请求（含提交与回滚）都需重传 `aliases`。
> - **异步任务：** 向 `POST /graphspaces/{space}/graphs/{graph}/jobs/gremlin` 发送 `{"gremlin":"g.V().count()"}`，不要传 `aliases`。
>   URL 决定目标图，脚本中 `graph` 为图对象，`g` 为其遍历源。
>   请授予 `EXECUTE` 和任务提交权限，再轮询 `GET /graphspaces/{space}/graphs/{graph}/tasks/{task_id}`
>   查看 `task_status` 与 `task_result`。HTTP 201 仅表示已提交。
> - **超时上限（`policy` 模式）：**
>   - 同步 Gremlin：`conf/gremlin-server.yaml` 中的 `evaluationTimeout`（单位毫秒）在 `1`–`30000` 范围内保持配置值；配置为 `<= 0` 或大于 `30000`（如 `60000`）时，Server 启动时会告警并按 **30,000 ms** 上限生效。
>   - 异步 Gremlin 任务：每张图的 `task.gremlin_timeout`（单位秒）默认 **300**，允许范围 **1–86,400**。
>   - 独立的编译时限：客户端脚本编译限制（5 秒）与上述执行超时相互独立，提高异步任务超时不会延长同步请求或改变 `task.wait_timeout`。

> [!WARNING]
> **鉴权类迁移提示（`ConfigAuthenticator`）与临时回退**
>
> - **`ConfigAuthenticator`：** Server **默认关闭鉴权**（标准 `conf/rest-server.properties` 中 `auth.authenticator` 默认处于注释状态，`StandardAuthenticator` 仅作为示例给出；可通过 `bin/enable-auth.sh` 启用）。在本次核查的 Server Java 源码中未找到 `ConfigAuthenticator` 实现（旧版工具链测试配置仍曾提及）。迁移至 1.8.0 并启用鉴权时请改用 `StandardAuthenticator` 并复核配置。
> - **临时回退：** 保留原有 JVM 参数，在受影响的 Server 和 Store JVM 上添加
>   `-Dhugegraph.script.security.mode=legacy` 并重启。注意：此举会移除新增的策略检查并恢复旧的鉴权行为。
>   Server 端请保持 `-s true`，并限制网络访问。迁移完成后移除该参数并重启各个进程。

各平台参数位置、超时、序列化器、Cypher 插件、Store 过滤和转发说明请参阅
[Groovy 脚本策略指南](https://github.com/apache/hugegraph/blob/master/docs/security/groovy-script-policies.md)。

## PD 与 Store 网络安全边界与调试开关

> [!WARNING]
> **PD 与 Store 不提供完整的 API 级鉴权，安全隔离基于 Node / 网络层**
>
> 在架构设计上，**PD 与 Store 仅面向集群内部通信，不应直接对外暴露**。因此它们目前没有实现与 Server 等价的完整 API 级鉴权（例如 Store HTTP 管理接口无内置管理员认证，PD REST 仅使用共享密钥 Basic 认证）。其安全机制依赖 **Node / 网络级隔离**——例如 **Kubernetes NetworkPolicy、VPC 内网隔离、安全组与集群白名单**——而非 API 级权限控制。部署时务必确保 PD 与 Store 的 HTTP、gRPC、Raft 端口仅对集群内节点及受控运维入口可达。

PD 与 Store 的开发用 `/test` REST 路由默认不注册，仅应在隔离开发环境中临时开启：

- **PD：** 在 `conf/application.yml` 中设置 `pd.debug-rest.enabled: true` 并重启 PD。
- **Store：** 在 Store 服务的本地 `JDK_JAVA_OPTIONS` 中追加 `-Dapp.debug-rest.enabled=true` 并重启 Store（仅由 Store JVM 读取）。

常规管理、健康检查与指标路由不受上述开关影响。
