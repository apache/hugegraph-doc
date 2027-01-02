---
title: "FAQ"
linkTitle: "FAQ"
weight: 6
description: "排查 HugeGraph 版本升级、HStore 集群、鉴权、Gremlin 与 Cypher 查询、数据导入、Vermeer 和 GraphRAG 的常见问题。"
---

本页汇总近年来社区高频反馈以及版本升级中最容易踩坑的行为边界。通用环境排错（如端口占用、`Content-Type`、curl 解压）不再单列。

## A. 安装、版本与升级 {#deployment}

### 1. 为什么升级后原来的 Java 环境和 Gremlin 配置无法启动？ {#java-runtime}

HugeGraph 1.7.0 是最后一个支持 Java 11 的版本，当前 master（1.8 基线）要求使用 Java 17 构建和运行，并升级至 TinkerPop 3.8.1 与 Groovy 4。升级时请以新版发行包的 `gremlin-server.yaml` 为基础合并自定义配置，尤其检查 serializer 类名和 registry，避免直接复制旧版配置。参见 [Server 快速开始](/cn/docs/quickstart/hugegraph/hugegraph-server/) 和 [Gremlin 3.8 迁移指南](/cn/docs/guides/gremlin-migration-3.8/)。

### 2. 为什么部署 HStore 时执行 init-store 仍然失败？各组件必须一一对应吗？ {#initialize-backend}

分布式环境按 **PD → Store → Server** 的顺序启动，先确认 PD 完成选主、Store 注册并具备服务能力；各组件的实例数量无需一一对应。HStore 会跳过本地存储初始化，但启用鉴权时 `init-store` 仍可能初始化内置管理员。只有在存储侧已经持有相关元数据和管理员账号时，才考虑设置 `init_store.enabled=false`。参见 [Server 快速开始](/cn/docs/quickstart/hugegraph/hugegraph-server/)。

### 3. 已有 1.7 HStore 数据能直接换成 1.8 镜像吗？ {#hstore-graphid-upgrade}

> [!WARNING]
> **高风险数据操作**：部分 1.7 批量写入路径可能使用保留的 GraphID `0xFFFE`，直接升级后历史数据可能无法按正常图映射读取。

升级前应停止写入、保留归属证据、完成冷备份，并在每台 Store 上执行离线检查。发现保留前缀或未完成迁移标记时应暂停升级；只有确认映射合法且不存在异常历史行的数据库才无需转换。详见 [HStore GraphID 升级与恢复](/cn/docs/guides/hstore-graphid-upgrade/)。

### 4. 为什么升级 Docker 或 Hubble 后出现权限或数据异常？ {#docker-hubble-upgrade}

当前 master 镜像默认以非 root 用户运行，旧卷的属主以及 Compose 复用的匿名应用卷都可能导致 `Permission denied` 或旧配置残留。升级前先核对并备份实际数据挂载，迁移至明确的持久卷，再处理目录权限和应用卷更新，避免误用 `down -v`。Hubble 主线使用独立的 H2 2.x 元数据库 `hubble-v2`，不会自动迁移旧元数据；升级时应保留旧包和数据并使用新的数据目录。参见 [Docker Compose 指南](/cn/docs/guides/hugegraph-docker-cluster/) 和 [Hubble 指南](/cn/docs/quickstart/toolchain/hugegraph-hubble/)。

### 5. 为什么 RocksDB 模式下进程内存持续增长？ {#rocksdb-memory}

RocksDB 的写缓冲区、块缓存等原生结构会占用 JVM 堆以外的内存，多个图和列族会进一步放大总占用。应同时监控进程 RSS、容器内存限制、JVM 堆，以及 `rocksdb.write_buffer_size`、`rocksdb.max_write_buffer_number` 和 `rocksdb.block_cache_capacity`。大结果集查询需同时限制遍历规模与返回量，仅调大 `-Xmx` 可能反而挤压原生内存。参见 [RocksDB 配置](/cn/docs/config/config-backend-rocksdb/)。

## B. 配置、鉴权与安全 {#configuration}

### 1. 为什么换一个 Server 就找不到图或 Schema？ {#metadata-cluster}

先绕过负载均衡分别访问每个 Server，核对图空间、图名、PD 地址以及实际生效的元数据命名空间。`usePD=true` 时由 Server 的 `cluster` 决定该前缀（默认 `hg-test`）；`usePD=false` 时由首个打开的 HStore 图的 `pd.cluster` 决定（默认 `hg`）。应将生效的前缀与 Store 的 `pd.cluster` 对齐；已有数据的环境在修改前务必确认原命名空间。详见 [HStore 后端配置](/cn/docs/config/config-backend-hstore/)。

### 2. 为什么修改 hstore.shard_count 后副本数没有变化？ {#hstore-shard-count}

当前 Server 虽然声明了 `hstore.shard_count`，但存储适配层并没有读取该配置。副本数由 PD `application.yml` 中的 `partition.default-shard-count` 控制，`hstore.partition_count` 控制的是分区数量。调整已有集群前还需核对当前分区与副本分布。参见 [HStore 后端配置](/cn/docs/config/config-backend-hstore/)。

### 3. 为什么有图的读写权限，Gremlin 仍返回 403？ {#gremlin-execute}

当前 master 默认启用 Groovy `policy`，自定义 Java 调用、线程操作以及部分管理操作会被拦截。启用鉴权后，执行脚本或字节码还需要目标图 `GREMLIN` 资源的 `EXECUTE` 权限，图数据读写权限需另外授予。同步请求应显式设置 `aliases`；省略时可能需要对全部已注册图拥有执行权限。详见 [安全指南：Groovy 脚本策略](/cn/docs/guides/security/#groovy-script-policies)。

### 4. 为什么 Hubble 导入时报 Invalid Token，或 Server 重建后登录失效？ {#invalid-token}

先确认 Token 是否过期、认证图是否一致，以及请求是否被分发至签名密钥不同的 Server。当前 master 的 Docker Compose 应为各 Server 副本配置相同且持久化的 `HUGEGRAPH_AUTH_TOKEN_SECRET`（显式密钥至少 32 字节）。`1.7.0` 单机镜像不读取对应的 `HG_SERVER_AUTH_TOKEN_SECRET`，需要在认证图配置中保留 `auth.token_secret`。参见 [鉴权配置](/cn/docs/config/config-authentication/) 和 [Docker Compose 指南](/cn/docs/guides/hugegraph-docker-cluster/)。

## C. 查询与建模 {#queries}

### 1. 为什么升级到 TinkerPop 3.8 后 Gremlin 报错或结果变少？ {#gremlin-38}

TinkerPop 3.8 移除了 `has(key, traversal)` 重载，并将无参 `none()` 改为 `discard()`；属性缺失时，`order().by()` 可能过滤元素，`project().by()` 可能省略对应键，需要保留元素时应使用 `coalesce()` 提供默认值。需要 Upsert 时可使用 `mergeV()` / `mergeE()` 并明确匹配条件和创建属性。

```groovy {tab="旧写法 (TinkerPop 3.7)"}
g.V().hasLabel('person')
 .has('age', __.is(gt(30)))
 .order().by('age')
 .none()
```
```groovy {tab="新写法 (TinkerPop 3.8)"}
g.V().hasLabel('person')
 .has('age', gt(30))
 .order().by(coalesce(values('age'), constant(0)))
 .discard()
```

详见 [Gremlin 3.8 迁移指南](/cn/docs/guides/gremlin-migration-3.8/)。

### 2. 为什么 Cypher 返回 401 或参数超过 16 个就失败？ {#cypher-auth-parameters}

开启鉴权后，Cypher 请求必须携带有效的 Basic 或 Bearer 凭据，并确认 REST 与实际执行查询的 Gremlin 端点都已正确启用鉴权。参数化查询需使用 JSON `POST` 请求，`parameters` 必须是对象且最多包含 16 个顶层参数；更多字段可组织为 Map 并显式引用，`GET` 不支持参数 Map。参见 [Cypher 使用指南](/cn/docs/language/hugegraph-cypher/)。

### 3. 为什么建了索引仍然报 NoIndexException？ {#index-coverage}

索引绑定到具体的顶点或边标签；同名属性存在于多个标签时，只给其中一个标签建索引可能无法满足跨标签查询。当前 master 会检查全部候选标签的索引覆盖范围，避免返回不完整的结果。优先通过 `hasLabel()` 限定目标标签，或为全部相关标签建立与查询谓词兼容的索引。参见 [IndexLabel API](/cn/docs/clients/restful-api/indexlabel/) 和 [HugeGraph Examples](/cn/docs/language/hugegraph-example/)。

### 4. 为什么 SET/LIST 属性使用 P.within() 查不到？ {#collection-predicate}

`within()` 用于判断单个值是否落在候选值集合内，集合属性的成员匹配需要使用包含谓词。HugeGraph 原生遍历可使用 `ConditionP.contains("gremlin")` 查询包含指定元素的集合属性，并为目标属性建立兼容索引。Java Client、Gremlin 脚本与 Traverser REST API 支持的谓词形式可能存在差异，不要直接把 Java 表达式当作字符串透传给其他接口。参见 [Gremlin 指南](/cn/docs/language/hugegraph-gremlin/) 和 [PropertyKey API](/cn/docs/clients/restful-api/propertykey/)。

### 5. 为什么 CSV 导入边时找不到顶点？一个边标签能连接多种顶点吗？ {#edge-links}

<span id="vertex-id"></span><span id="modeling"></span>`PRIMARY_KEY` 策略下，业务主键值与完整顶点 ID 可能不同；直接调用 REST API 时应使用实际返回的 ID（字符串 ID 需带双引号并做 URL 编码）并保持类型一致。Loader 的 `source`、`target` 需要按端点标签和主键顺序映射输入列，并先完成顶点导入。

此外，**普通边标签及子类型边标签只能定义一对起止顶点类型**（旧文档曾误写为支持重复调用 `link()`）；需要连接多种端点组合时，请拆分为多个边标签。参见 [HugeGraph Examples](/cn/docs/language/hugegraph-example/) 和 [Loader 指南](/cn/docs/quickstart/toolchain/hugegraph-loader/)。

## D. 导入、迁移与工具链 {#data-management}

### 1. Loader 中断后如何安全恢复？出现 SUM update outcome is unknown 怎么办？ {#loader-recovery}

> [!WARNING]
> **非幂等写入风险**：出现 `SUM update outcome is unknown` 表示服务端可能已经完成了累加，直接重跑可能导致重复累加。请先核对目标数据，再决定补写范围。

正常停止后继续读取原文件可使用 `--incremental-mode true`，并保持映射、输入路径、目标图和进度目录一致。修复失败记录后使用 `--failure-mode true` 重放失败文件，该操作不会推进原输入进度。参见 [Loader 恢复与失败重放](/cn/docs/quickstart/toolchain/import/hugegraph-loader-recovery/)。

### 2. 为什么 Flink CDC 拒绝主键更新？ {#cdc-identity-update}

当前 CDC 的 `UPDATE` 要求顶点 ID、边端点及排序键保持不变，并配置非空的 `update_strategies`。当源端改变元素身份时，连接器会在写入图之前拒绝该更新，避免删除旧顶点后丢失关联边。需要更换主键时应单独规划数据迁移与关联边重建，不能依赖 Checkpoint 自动转换身份。参见 [Flink CDC 指南](/cn/docs/quickstart/toolchain/import/hugegraph-flink-cdc/)。

### 3. 为什么 SeaTunnel 任务完成后仍然缺少记录？ {#seatunnel-fallback}

请检查 Sink 是否显式开启了 `batch_failure_fallback=true`，以及 `max_insert_errors` 是否允许跳过失败记录。开启逐条回退后，批量失败会转为单行写入，被跳过的记录不会自动写入目标图。要求完整迁移时，建议显式配置 `batch_failure_fallback=false`，并在任务结束后核对源端、目标端与失败记录计数。参见 [SeaTunnel Sink 指南](/cn/docs/quickstart/toolchain/import/hugegraph-seatunnel-connector/)。

### 4. 为什么备份恢复后数据、权限或顶点 ID 发生变化？ {#backup-restore}

<span id="schema-cache"></span>`backup -t all` 导出图的 Schema、顶点和边，不包含系统配置和用户权限，且分批读取不构成全局事务快照。恢复到空图应使用 `RESTORING`，合并已有图使用 `MERGING`（后者可能按目标 Schema ID 重算 `PRIMARY_KEY` 顶点及关联边 ID）。恢复前请检查备份完整性，完成后核对数量与抽样关系；切勿绕过 Server 直接删改底层存储，否则内存中的 Schema 缓存会与磁盘不一致（若已误操作必须重启 Server）。详见 [备份与恢复](/cn/docs/guides/backup-restore/)。

## E. 图计算与 AI {#computing-ai}

### 1. 为什么 Vermeer 返回 405 或没有可用 Worker？ {#vermeer-task}

原生 Vermeer 创建任务应调用 `POST /api/v1/tasks/create`，向集合路径 `POST /api/v1/tasks` 提交会返回 `405`（部分旧构建甚至会返回没有实际创建任务的成功响应）。任务提交后无法调度时，请检查 Worker 注册状态、所属 WorkerGroup 以及 Master/Worker 版本；当前 master 会拒绝版本不一致的 Worker，升级时需同步更新所有计算节点。参见 [Vermeer 快速开始](/cn/docs/quickstart/computing/hugegraph-vermeer/) 和 [计算引擎升级指南](/cn/docs/quickstart/computing/olap-upgrade/)。

### 2. 为什么算法计算完成后无法回写结果？ {#vermeer-result-type}

1.8 基线中部分算法的输出属性类型已收紧，现有图 Schema 的属性键类型不匹配会导致回写失败：

| 算法 / 模式 | 输出属性类型 |
| --- | --- |
| `triangle_count` | `LONG`（旧 `INT` 属性键无法直接接收） |
| `cycle_detection`（`boolean` 模式） | `INT` |
| `cycle_detection`（`all` / `limit` 模式） | `TEXT` |

执行前请先核对目标图 Schema；存在类型冲突时应规划新的结果属性键或迁移目标图。参见 [OLAP 算法说明](/cn/docs/quickstart/computing/olap-algorithms/)。

### 3. 为什么 Python 客户端和 MCP 示例无法直接运行？ {#python-mcp-version}

Python 客户端的 PyPI 发行包名为 `hugegraph-python`，源码目录为 `hugegraph-python-client`，导入模块名为 `pyhugegraph`。当前 AI 主线要求 Python 3.12–3.14，已发布的 SDK 与主线源码示例可能使用不同的接口命名。PyPI `hugegraph-mcp==1.7.1` 使用 STDIO 并支持 Python 3.10+；主线源码在此基础上额外支持受认证的本机只读 Streamable HTTP。参见 [Python 客户端](/cn/docs/clients/client/hugegraph-client-python/) 和 [MCP 指南](/cn/docs/quickstart/hugegraph-ai/hugegraph-mcp/)。

### 4. 为什么 GraphRAG 修改 .env 后配置没有生效？旧的 hg-llm Chart 哪里去了？ {#graphrag-configuration}

当前 HugeGraph-LLM 的配置优先级为：**构造参数 > `settings.yaml` > 进程环境变量 > `.env` > 默认值**。通过网页或 API 保存的模型连接会写入 `settings.yaml`；切换服务地址时还需核对对应凭据，手工修改文件后需重启服务。独立 `hg-llm` Chart 已退役，新部署统一使用 HugeGraph Helm Chart 搭配 `values-rag.yaml`。详见 [LLM 配置参考](/cn/docs/quickstart/hugegraph-ai/config-reference/) 和 [GraphRAG 部署](/cn/docs/quickstart/hugegraph/hugegraph-helm-rag/)。

其他问题可在 [Server issues](https://github.com/apache/hugegraph/issues)、[Toolchain issues](https://github.com/apache/hugegraph-toolchain/issues)、[Computer issues](https://github.com/apache/hugegraph-computer/issues) 或 [AI issues](https://github.com/apache/hugegraph-ai/issues) 中检索。
