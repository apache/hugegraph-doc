# 报告安全问题

LLMS 索引： [llms.txt](/cn/llms.txt)

---

## 报告 Apache HugeGraph 的安全问题

> [!WARNING]
> **生产环境安全要求**
>
> HugeGraph 默认不启用用户认证。生产环境必须启用认证与授权、将 `white_ip.status` 设为 `enable` 并启用和维护 IP 白名单，同时按最小权限为账号授权；不得将 Gremlin、Cypher 等查询接口直接暴露到公网。白名单管理方式见 [IP 白名单 API](/cn/docs/clients/restful-api/other/)。生产部署还必须隔离 Server 进程，可使用 [Docker 或 Kubernetes](/cn/docs/quickstart/hugegraph/hugegraph-server/#31-使用-docker-容器-便于测试) 等容器环境。
>
> Server 标准配置将鉴权代理的审计记录写入 `audit-*.log`。部署时必须保留并限制这些日志的读取权限。`auth.audit_log_rate` 只控制每用户的最大日志输出速率，不是审计日志的启停开关。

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

- 报告人私下向 Apache HugeGraph SEC 邮件组报告漏洞 (尽可能包括复现的版本/相关说明/复现方式/影响范围等)
- HugeGraph 项目安全团队与报告人私下合作/商讨漏洞解决方案 (初步确认后可申请 `CVE` 编号予以登记)
- 项目创建一个新版本的受漏洞影响的软件包，以提供修复程序
- 合适的时间可公开漏洞的大体问题 & 描述如何应用修复程序 (遵循 ASF 规范，公告中不应携带复现细节等敏感信息)
- 正式的 CVE 发布及相关流程同 ASF-SEC 页面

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
下面示例通过同步 `POST /gremlin` 统计 `DEFAULT-hugegraph` 中的顶点数，并将 `g` 绑定到它的遍历源：

```json
{"gremlin":"g.V().count()","aliases":{"g":"__g_DEFAULT-hugegraph"}}
```

| 常见写法 | 兼容 `policy` 的做法 |
| --- | --- |
| `graph.traversal().V()` | 改用 `g.V()`。 |
| `graph.addVertex(...)` | 改用 `g.addV('person').property('name', 'alice').iterate()`（需匹配已有 Schema；若要求指定 ID 请显式传入）。 |
| `graph.authManager()` | 改用 REST 管理接口，管理员同样适用。 |
| 末尾 `tx().commit()` | 非 Session 下直接省略；需要显式提交或回滚时改用 Session。 |
| 线程或自定义 Java 调用 | 在客户端代码中控制线程或调用自定义 Java 逻辑。 |

- **权限与别名：** 开启鉴权后，执行脚本或字节码前需要目标图 `GREMLIN` 资源的 `EXECUTE` 权限，常量表达式也不例外；
  缺少该权限会返回 HTTP 403 或 `FORBIDDEN`。图数据权限需单独授予。
  同步查询省略 `aliases` 时，需对所有已注册图拥有 `EXECUTE`。
- **Session：** 开启鉴权时，每次请求（含提交与回滚）都需重传 `aliases`。
- **异步任务：** 向 `POST /graphspaces/{space}/graphs/{graph}/jobs/gremlin` 发送 `{"gremlin":"g.V().count()"}`，不要传 `aliases`。
  URL 决定目标图，脚本中 `graph` 为图对象，`g` 为其遍历源。
  请授予 `EXECUTE` 和任务提交权限，再轮询 `GET /graphspaces/{space}/graphs/{graph}/tasks/{task_id}`
  查看 `task_status` 与 `task_result`。HTTP 201 仅表示已提交。

**临时回退：** 保留原有 JVM 参数，在受影响的 Server 和 Store JVM 上添加
`-Dhugegraph.script.security.mode=legacy` 并重启。注意：此举会移除新增的策略检查并恢复旧的鉴权行为。
Server 端请保持 `-s true`，并限制网络访问。迁移完成后移除该参数并重启各个进程。

各平台参数位置、超时、序列化器、Cypher 插件、Store 过滤和转发说明请参阅
[Groovy 脚本策略指南](https://github.com/apache/hugegraph/blob/master/docs/security/groovy-script-policies.md)。

---

反链：

- [成熟度](/cn/community/maturity/)
- [Release-1.8.0](/cn/docs/changelog/hugegraph-1.8.0-release-notes/)
- [安装/构建 HugeGraph Server](/cn/docs/quickstart/hugegraph/hugegraph-server/)
