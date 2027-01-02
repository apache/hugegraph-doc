---
title: "配置 HStore 分布式后端"
linkTitle: "配置 HStore 后端"
weight: 6
search_keywords:
  - hstore
  - pd.peers
  - usePD
  - hstore.partition_count
---

## 1 概述

`hstore` 是 HugeGraph 的分布式存储后端。图使用该后端时，HugeGraph-Server 本地磁盘上不保存任何图数据，数据由另外两个进程负责：

- **HugeGraph-PD**（Placement Driver）保存集群元数据：已注册的 Store 列表、每个图的分区布局、分区到 Store
  的映射关系、图的 Schema 以及 Schema 的 id 计数器。
- **HugeGraph-Store** 保存实际的键值数据，并通过 Raft 在多个 Store 节点之间复制。

Server 进程内嵌了 PD 客户端和 Store 客户端。每次读写时，它先向 PD 查询该 key 属于哪个分区、当前哪个 Store 节点是这个分区的 leader，然后把请求直接发给这个 Store 节点。

服务端的适配层是 `hugegraph-hstore` 模块，它以后端名 `hstore` 注册，驱动版本为 `1.13`。

选择 `hstore` 影响的不只是数据写到哪里，Server 还会根据后端类型切换下列行为：

| 方面           | 使用 `hstore`                                | 使用本地后端                |
|----------------|----------------------------------------------|-----------------------------|
| Schema 存储    | 通过 PD 元数据驱动读写 Schema                | Schema 保存在 `m` store 中  |
| Schema id      | 通过 PD 客户端由 PD 分配                     | 由 schema store 分配        |
| System store   | 没有独立的 system store，系统数据写入 graph store | 独立的 `s` store       |
| 任务调度器     | `distributed`                                | `local`                     |
| 权限管理器     | `StandardAuthManagerV2`                      | `StandardAuthManager`       |
| 后端版本校验   | 读取 graph store                             | 读取 system store           |
| `init-store.sh`| 跳过该图，元数据由 PD 和 Store 负责          | 创建本地 store              |
{.wide}

## 2 前置条件

`hstore` 不能独立工作。在 Server 打开 `hstore` 图之前，PD 集群和至少一个 Store 节点必须已经运行，并且启动顺序如下：

1. **PD**，先启动以便组成 Raft 组。
2. **Store**，通过 gRPC 向 PD 注册。gRPC 地址出现在 PD 自身 `pd.initial-store-list` 中的 Store 会直接进入
   `Up` 状态；不在该列表中、并且 PD 从未见过它处于 `Up` 或 `Offline` 的 Store 会注册为 `Pending`，
   需要先激活才能提供数据服务。
3. **Server**，随后从 PD 读回 Store 列表。

服务端需要关注的默认端口：

| 进程  | gRPC 端口 | REST 端口 |
|-------|-----------|-----------|
| PD    | 8686      | 8620      |
| Store | 8500      | 8520      |

服务端的 `pd.peers` 指向 PD 的 **gRPC** 端口，而不是 REST 端口。

> [!NOTE]
> **PD 与 Store 的 Raft 默认值差异**：Store 默认 `raft.snapshotInterval: 1800` 秒；PD 默认 `raft.snapshotInterval: 300` 秒，并单独提供 `raft.rpc-timeout: 10000` ms、`raft.rpc-connect-timeout: 1000` ms 以及 `raft.rpc-install-snapshot-timeout: 0`（`0` 表示沿用 `raft.rpc-timeout`）。

另外两个进程的安装与配置方式，参见 [安装/构建 HugeGraph-PD](/cn/docs/quickstart/hugegraph/hugegraph-pd/) 和 [安装/构建 HugeGraph-Store](/cn/docs/quickstart/hugegraph/hugegraph-hstore/)。

## 3 选择 hstore 后端

### 3.1 图配置文件

在图的属性文件（例如 `conf/graphs/hugegraph.properties`）中设置后端：

```ini
backend=hstore
serializer=binary
store=hugegraph
pd.peers=127.0.0.1:8686
```

关于这四个配置项：

- `backend=hstore` 选择该适配层。自 1.7.0 起允许的取值为 `memory`、`rocksdb`、`hbase` 和 `hstore`。
  发行包中做校验的位置对该值不区分大小写。
- `serializer=binary` 是必需的。注册 `hstore` 后端时只注册了配置空间和存储 provider，并没有注册自己的
  序列化器，适配层就是按二进制序列化器编写的。`serializer` 的内置默认值是 `text`，因此必须显式写出该项。
- `store=hugegraph` 是 PD 看到的图名中的命名空间部分。Server 以 `<graphspace>/<store>` 打开 provider，
  每个底层 store 再追加自己的后缀，因此 PD 中每个 store 对应一个图条目：图数据是
  `DEFAULT/hugegraph/g`，schema store 位是 `DEFAULT/hugegraph/m`。`graphspace` 默认为 `DEFAULT`，
  `g` 和 `m` 是固定的。
- `pd.peers` 是以逗号分隔的 PD gRPC 地址列表。适配层从**图**配置中读取该项，而不是从
  `rest-server.properties` 中读取，图级别的元数据连接也使用同一个值。

如果图配置文件中没有 `pd.peers`，那么在加载图时，只要 `usePD` 为 true 或者后端是 `hstore`， Server 会把 `rest-server.properties` 中的值复制到图配置里。不过在图配置文件中显式写出该项更清晰。

### 3.2 rest-server.properties

```ini
# use pd
usePD=true
pd.peers=127.0.0.1:8686
```

`usePD=true` 让 Server 在启动时从 PD 加载元数据。在这条路径上，它会把元数据管理器连接到 PD，创建内置的 admin 账号和默认图空间，加载图空间与服务，创建内部的系统图（后端固定为 `hstore`），并加载 PD 中保存的图配置。

它和图级别的 `backend=hstore` 是两个独立的开关：一个图可以使用 `hstore` 而 `usePD` 保持默认的 `false`，此时 Server 不会走基于 PD 的元数据路径。发行包自带的测试启动脚本在后端为 `hstore` 时会设置该项。

### 3.3 发行包中的模板文件

发行包在 `conf/graphs/hstore.properties.template` 中提供了一份该后端的现成图配置文件。它与 `hugegraph.properties` 的差别是：把 `backend` 设为 `hstore`、不注释 `pd.peers=127.0.0.1:8686`、
并且不包含内存管理配置段。

hstore 的 Docker 镜像会自动套用这份模板：它删除 `conf/graphs/hugegraph.properties`，再把模板重命名过去，因此容器启动时就已经选好了 `hstore` 后端。

本地构建的发行包默认编译了 `hstore` provider。`rocksdb-only` 这个 Maven profile 会把编译进去的后端列表
收窄为只有 `rocksdb`，`backend=hstore` 在 provider 工厂检查后会报 `Not exists BackendStoreProvider: hstore`。

## 4 hstore 配置项

`hstore` 配置空间中只有下面两个配置项，它们写在图的属性文件里。

| 配置项                 | 默认值 | 说明                                                            |
|------------------------|--------|-----------------------------------------------------------------|
| hstore.partition_count | 0      | 分区数量，PD 依据该值控制分区（Number of partitions）。         |
| hstore.shard_count     | 0      | 当前服务端不读取该项；实际副本数由 PD `application.yml` 的 `partition.default-shard-count` 决定（见下文 4.2）。 |
{.fields}

### 4.1 hstore.partition_count

每个 graph store 第一次被打开时，Server 会把这个数字连同图名一起发给 PD。取负值会在此处被拒绝，报错信息为 `The value of hstore.partition_count cannot be less than 0.`

PD 对该值的处理方式：

- `0`，也就是默认值，表示交给 PD 决定。对图数据 store，PD 使用自身集群级别的分区总数，该总数由
  `pd.initial-store-list` 中的条目数量、`partition.store-max-shard-count` 和
  `partition.default-shard-count` 推算得出；对 `/m` 和 `/s` store 固定使用 `1`。
- 取值在 `1` 到该总数之间时，按原值使用。
- 取值大于该总数时，会被下调到该总数。

该数字在 store 首次向 PD 注册时生效，之后再修改属性文件不会让已有的图重新分区。

### 4.2 hstore.shard_count

`hstore.shard_count` 声明在 `hstore` 配置空间中，属性文件里也接受该项，但当前版本服务端没有任何代码读取它：适配层读取的只有 `hstore.partition_count` 一项。实际生效的副本数由 PD 的配置决定，即 PD `application.yml`
中的 `partition.default-shard-count`。

## 5 只在 hstore 模式下生效的其他配置项

下列配置项位于公共的 `rest-server.properties` 和图属性文件中，但只有在使用 PD 和 `hstore` 后端时才生效，或者才会改变行为。source 列记录的是早期核对快照（Server 提交 `2f827d6`）中的声明位置，最新主线的具体行号可能已有变动。

| 配置项                       | 文件                   | 默认值         | 在 hstore 模式下的作用                                            | source                       |
|------------------------------|------------------------|----------------|-------------------------------------------------------------------|------------------------------|
| pd.peers                     | rest-server.properties | 127.0.0.1:8686 | 用于元数据、服务发现和系统图的 PD 地址                            | `ServerOptions.java:195-201` |
| pd.peers                     | {graph}.properties     | 127.0.0.1:8686 | 后端适配层自身使用的 PD 地址                                      | `CoreOptions.java:649-654`   |
| usePD                        | rest-server.properties | false          | Server 启动时是否从 PD 加载元数据                                 | `ServerOptions.java:401-407` |
| cluster                      | rest-server.properties | hg-test        | 集群名，作为所有 PD 元数据 key 的前缀                             | `ServerOptions.java:187-193` |
| init_store.enabled           | rest-server.properties | true           | PD/Store 部署下应设为 `false`，元数据已由存储侧负责               | `ServerOptions.java:382-390` |
| graph.load_from_local_config | rest-server.properties | false          | 控制构造阶段预加载。应用初始化仍扫描并尝试加载本地配置，`false` 不会阻止本地加载。图配置变化通过重启 Server 应用。 | `ServerOptions.java:366-372` |
| auth.graph_store             | rest-server.properties | hugegraph      | 保存权限数据的图，关闭 init-store 时会校验它使用 `hstore` 后端    | `ServerOptions.java:602-609` |
| graphspace                   | {graph}.properties     | DEFAULT        | PD 看到的图名的第一段                                             | `CoreOptions.java:679-685`   |
{.wide .expand}

> [!IMPORTANT]
> **必须对齐 PD 元数据命名空间（`hg` vs `hg-test`）**：Store 的 `pd.cluster` 与图配置的 `pd.cluster` 默认值均为 **`hg`**，而 Server `rest-server.properties` 的 `cluster` 默认值为 **`hg-test`**。`usePD=true` 时，Server 的 `cluster` 决定元数据命名空间；`usePD=false` 时，首个打开的 HStore 图的 `pd.cluster` 绑定元数据命名空间。请务必将生效的 Server 值与 Store 的 `pd.cluster` 保持一致。

`init-store.sh` 从不初始化 `hstore` 图。在开启的路径上，它扫描 `conf/graphs` 并跳过后端为 `hstore` 的每一个图。如果用 `init_store.enabled=false` 整体关闭这一步，它会改为校验 admin 账号仍然能在 PD 启动路径上被创建：
`usePD` 必须为 true、权限图必须存在于本地配置中且后端为 `hstore`、`auth.admin_pa` 必须显式设置为非空值。否则启动会直接失败，而不是使用公开的默认密码创建账号。

## 6 Server 如何通过 PD 发现 Store

适配层在进程中第一次打开 `hstore` 图时，一次性构建这些客户端：

1. 用 `pd.peers` 构建 PD 客户端配置，带上 PD 的鉴权凭据，并开启客户端侧的分区缓存。
2. 创建进程级的 PD 客户端。
3. 用该 PD 客户端创建进程级的 Store 客户端。

创建 Store 客户端时，会把一个基于 PD 的分区器同时注册为 Store 客户端节点管理器的 node provider、 partitioner 和 notifier。路由逻辑全部在这个分区器中：

- **单点和前缀请求**：向 PD 查询拥有该 key 的分区，取该分区的 leader 副本，把请求发到对应的 store id。
- **按 code 的范围扫描**：按 code 逐个遍历分区直到覆盖整个范围，每个分区产生一个目标 Store。
- **全图扫描**：向 PD 查询该图的活跃 Store，并向全部 Store 扇出请求。
- **Store 地址解析**：通过 PD 把 store id 解析成主机和端口。
- **缓存失效**：当某个 Store 返回分区 leader 已迁移时，notifier 会更新 PD 客户端缓存中的分区 leader
  并使过期的分区条目失效，之后的请求就会跟随新的 leader。

由于 Store 列表来自 PD 而不是配置文件，增删 Store 节点只需要针对同一个 PD 集群启动或停止它，服务端不需要改任何配置。

## 7 后端能力

`hstore` 并不支持本地后端的所有查询形式。对用户可见的差异如下：

| 特性                  | 是否支持 |
|-----------------------|----------|
| 按 key 前缀扫描       | 支持     |
| 按 key 范围扫描       | 支持     |
| 带范围条件的查询      | 支持     |
| 带 order by 的查询    | 支持     |
| 分页查询              | 支持     |
| OLAP 属性             | 支持     |
| Task 和 Server 顶点   | 支持     |
| Scan token            | 不支持   |
| 按名称查询 Schema     | 不支持   |
| 按 label 查询         | 不支持   |
| 带 `in` 条件的查询    | 不支持   |
| 带 `contains` 的查询  | 不支持   |
| 带 `contains key` 的查询 | 不支持 |
| 按输入 id 顺序排序    | 不支持   |
| 按 label 删除边       | 不支持   |
| 更新顶点属性          | 不支持   |
| 更新边属性            | 不支持   |
| 事务                  | 不支持   |
| Number 类型           | 不支持   |
| 聚合属性              | 不支持   |
| TTL                   | 不支持   |
{.wide .expand}

不支持按输入 id 顺序排序，是因为多节点批量扫描会按 Store 对输入 key 分组，从而丢失全局顺序；不支持更新顶点和边属性，是因为属性被存放在单个 cell 中。

## 8 验证

Server 启动后，后端指标接口会返回 PD 当前认为处于活跃状态的 Store 数量：

```bash
curl http://localhost:8080/metrics/backend
```

响应中的 `nodes` 就是 PD 返回的活跃 Store 数量。`nodes` 为 `0` 说明 Server 连上了 PD，但 PD 中没有状态为 `Up` 的 Store，通常是 Store 节点还没注册，或者因为不在 PD 的 `pd.initial-store-list` 中而注册成了 `Pending`。

## 9 旧 GraphID 升级预检

部分 1.7 Store 批量 PUT/MERGE 写入在缺失 GraphID 映射时使用了保留前缀 `0xFFFE`。1.8 会分配真实 ID（包括在 Raft 回放期间）且不会自动移动旧行，读取可能漏掉旧数据。
降级 JAR 无法撤销已持久化的映射。并非所有 1.7 数据库都需要转换。

请使用同时包含 `bin/upgrade-graph-id.sh` 和 `bin/hugegraph-store-check.sh` 的配套 1.8 Store 发行包（1.7.0 缺少该保护，仅含转换工具的构建缺少检查器）。
停机前请核实两者均存在，不要跨版本复制脚本：

```bash
test -x bin/upgrade-graph-id.sh && test -x bin/hugegraph-store-check.sh
```

启动保护在初始化 Store 引擎、RocksDB 工厂、Raft 组和 Store 注册前，检查保留的分区 DB 版本和最新本地快照（更早的配置加载仍可能访问 PD）。
接收的快照在安装前被拒时不会推进提交索引。该保护不转换数据，也不支持受影响的 Store 滚动升级。工具只生成新目录，不会自动切换。详见发行包中的 `docs/graphid-offline-upgrade.md` 和 `PROMPT.md`。

| 场景 | 处理路径 |
| --- | --- |
| 独立 `backend=rocksdb` | 跳过下列 HStore 命令，在一致的冷备份副本上按常规后端升级。 |
| HStore 无 `0xFFFE` 旧行 | 确认从未尝试过转换，在每台 Store 上通过常规离线检查并核对清单后，按常规流程升级。 |
| 符合条件且父卷集中挂载 | 对完整根目录集合集中执行 `--check` 与 `--stage`；切流前检查每个暂存目录。 |
| 符合条件且磁盘分处多机 | 逐台 `--report`、协调端生成单一 `--plan`、逐台 `--stage-local`、`--verify` 全部回执；检查每个暂存目录。 |
| 有数据副本缺少本地分区注册 | 遇缺失归属报错先停；仅在满足下文全部历史与冷 PD 放置条件时使用 `--pd`。 |
| 归属不明或不满足条件 | 立即停止。归属共享或不明、存在竞争注册、同分区混有映射与旧行、快照后有写入、曾部分升级、缺少投票副本或源不完整时，保留原始数据。 |

### 归属、`usePD` 与停机安全

PD 负责管理 HStore 的分区范围、位置和投票副本。Server 侧 `usePD`（`rest-server.properties`，默认 `false`）控制启动时是否从 PD 加载元数据、图配置和内部系统图。
它不会关闭 PD 或 Store 复制，`usePD=true` 本身也不意味着一定存在竞争注册。更改 `usePD` 无法证明旧数据归属。如果同一分区库中既登记系统图又登记业务图，工具会拒绝转换。

先拦截流量、停写并禁用自动重启，随后在申请快照前保存写入和删除历史（包含已删除图和 `DEFAULT/~sys_graph/g` 等系统图；新快照可能清理旧日志）。
确认所有受影响记录只属于一张图，核实完整后端图名（如 `DEFAULT/hugegraph/g`）。归属存疑即停。
记录读基线、路径和投票副本清单后停止 Server。趁 1.7 PD 和全部投票副本健康时，逐一请求新快照。
已启用接口时，`curl -fsS http://127.0.0.1:8520/test/snapshot` 为异步请求。等待快照发布，按分区核对索引、任期和投票成员。
停止所有 Store，确认每台 Store JVM 进程已实际退出（仅执行停止脚本不足以证明 JVM 退出），最后停止 PD。
保留 PD、各 Store 卷（数据、WAL、Raft 日志、快照）、配置与二进制文件的不可变冷备份，并为备份、完整暂存目录、日志、快照与 compaction 预留空间。

> [!WARNING]
> 若 1.8 已打开过数据，请保留现状并停止。不要启动任何已经停机且 Raft 日志尾部未经核实的 1.7 源或副本——即使只是为了刷新快照或排查待删除记录。
> 快照后的 `MERGE` 可能已经写入当前数据库，重启 1.7 可能重复累加。

### 常规离线检查器

使用配套 1.8 Store 发行包和 Java 17，按原 1.7 生效配置及原顺序的绝对数据根目录检查每台已停止的 Store。
与下文转换工具不同，检查器支持在单个 `--data-path` 中以逗号分隔多个根目录（`hgstore-metadata` 从首个根目录读取）；重复指定 `--data-path` 会被拒绝。

```bash
bin/hugegraph-store-check.sh --check \
  --config /srv/hugegraph-store-1.7/conf \
  --data-path /srv/store-data-a,/srv/store-data-b
```

检查器默认读取发行包 `conf` 下的 `application.yml` 和可选的 `application-pd.yml`，相对路径从 Store 发行包目录解析。请显式指定实际路径。
检查器不启动 Spring、PD、Server 或 Raft，也不应用 Spring 环境变量、JSON 或 profile 覆盖
（容器 `HG_STORE_DATA_PATH` 须通过 `--data-path` 显式传入，不会读取 `SPRING_APPLICATION_JSON`）。配置文件须包含解析后的有效 RocksDB 设置。
Topling 须先准备已验证的运行时资产、设置 `TOPLINGDB_ROCKSDB_PROVIDER=topling`、保留 `rocksdb.provider=topling`，并用 `TOPLINGDB_EASY_MIGRATE_CONF` 指向自定义配置
（所选 JNI JAR 优先于内置 RocksDB 类；切勿切换 provider 掩盖资产失败）。

活动锁会导致拒绝，且不检查未应用的 Raft 日志。根目录缺失、元数据记录的 DB 缺失、RocksDB 目录不完整（缺少常规 `CURRENT`）或分区/元数据库缺少 `LOCK` 均返回退出码 2
（Raft 快照不要求 `LOCK`）。启动流程会为缺失 `LOCK` 的检查点创建空 `LOCK`，离线检查器则保持只读；切勿伪造 `CURRENT` 或移走不完整的 `hgstore-metadata`。
任何配置根目录（含备用根目录）无法访问或为普通文件都会阻断检查与启动。即使退出码为 0，也须核对报告的 DB 数量、快照数量和元数据与清单一致（空根目录可能返回 0 个 DB、0 个快照且退出码为 0）。

| 结果 | 含义与处理 |
| --- | --- |
| 退出 0 | 所检查的持久化 DB 和最新快照未发现不兼容前缀或无效映射。核对清单并保留备份 |
| 退出 2 | 发现旧数据、无效映射、活动锁、配置或 I/O 问题。请停止升级，处理问题后重查，检查通过前不得继续升级 |
| 其他非零退出 | 启动器或 JVM 等检查未成功。同样按拒绝处理，不能当作干净结果 |

退出 2 且明确报告 `Legacy GraphID 0xFFFE` 时，保持停机，按下文判断能否离线转换。若还有其他错误，先处理这些错误。
退出 0 不能证明历史归属、备份完整或升级成功。不要合并前缀。

> [!DETAILS]- 离线转换（`upgrade-graph-id.sh`）
>
> 仅适用于未经改动、已验证的升级前 1.7 源，须满足唯一已证实历史归属图、所有投票副本齐全、各分区已完成且一致的快照、快照后无数据条目。
> 转换工具要求 Linux、Bash、Java 17、GNU coreutils、Store 系统账号、常规 RocksDB 选项、同文件系统下可写的父卷，以及每台 Store 仅一个标准 `storage` 根目录
> （含 `db`、`raft`、`hgstore-metadata`；不支持 DB/Raft 分离、单 Store 多根、符号链接、待删除记录或 Topling）。含旧行的分区不得同时存在已映射行、GraphID 映射、分配器槽位或游标。
> 若其他分区已有 ID，须确认该 ID 由 1.7 在该分区首次写入前分配。
>
> **方案 A · 集中挂盘**
>
> 核实完整图名后，一次传入全部已停止的 Store 根目录。用实际路径替换示例。
>
> ```bash
> set -eo pipefail
> owner=DEFAULT/hugegraph/g
> roots=(/mnt/a/storage /mnt/b/storage /mnt/c/storage)
> pd=()
> bin/upgrade-graph-id.sh --check "$owner" "${roots[@]}" "${pd[@]}"
> ```
>
> 将 `placement` 范围与投票副本同 PD 清单比对（`data` 摘要须在投票副本间一致；`Staged` 整库摘要含本地元数据，允许不同）。无旧 key 时不要暂存。
> 若 `--check` 遇 `Missing owner for a nonempty partition` 提前停止，请保持所有 Store 停机，将每个未检查的根目录依次放首位并带上全部根目录重跑 `--check`，离线排查剩余待删除记录；切勿启动 Store 排查。
>
> 只有发现旧键且检查和清单核对均通过，才在同一终端执行转换。
>
> ```bash
> bin/upgrade-graph-id.sh --stage "$owner" "${roots[@]}" "${pd[@]}"
> ```
>
> 若报告指定分区的登记不存在但另有记录，或该分区还有多条登记，请停止并核对图名及分区号。不能删除登记或通过 `--pd` 跳过冲突。
>
> **方案 B · 分卷转换**
>
> 选一台能运行同一版工具的机器做协调端，可以由一台 Store 主机兼任。无需新服务或 AI Agent。
> 每台机器准备空的私有目录 `/work/gid`，使用相同的 `owner`。报告和计划各自不得超过 64 MiB。
>
> 1. **各 Store 主机生成报告。** 分别设置 `name=a`、`b`、`c`，把报告原样发给协调端。
>
>    ```bash
>    owner=DEFAULT/hugegraph/g
>    name=a
>    bin/upgrade-graph-id.sh --report "$owner" /srv/hg/storage "/work/gid/$name.json"
>    ```
>
> 2. **协调端生成统一计划。** 收齐报告，核对分区范围和投票副本。若需 PD 冷备，按下文设置 `pd`。将同一份计划发给各机。
>
>    ```bash
>    owner=DEFAULT/hugegraph/g
>    pd=()
>    bin/upgrade-graph-id.sh --plan "$owner" /work/gid/plan.json /work/gid/{a,b,c}.json "${pd[@]}"
>    ```
>
> 3. **各 Store 主机转换本地副本。** 沿用第一步的变量，将回执发回协调端。不要切换目录。
>
>    ```bash
>    bin/upgrade-graph-id.sh --stage-local "$owner" /srv/hg/storage /work/gid/plan.json "/work/gid/$name.ready"
>    ```
>
> 4. **协调端核对全部回执。** 每台 Store 恰好一份。缺失、重复或不匹配时，所有节点停止切换。
>
>    ```bash
>    bin/upgrade-graph-id.sh --verify "$owner" /work/gid/plan.json /work/gid/{a,b,c}.ready
>    ```
>
> **两种方案都适用的缺登记检查**
>
> **只有部分副本缺登记时**，须能独立证明唯一归属，每个有数据的分区至少有一份正常登记，每台缺登记的 Store 在其他分区登记过同一张图。
> 所有投票副本的数据、GraphID 分配、成员和快照边界都必须一致。
> 满足以上条件后，在集中检查和转换前，或在协调端生成计划前，用同一次停机的全部 PD 冷备替换空数组。
> 例如 `pd=(--pd /backup/a/pd_data/rocksdb /backup/b/pd_data/rocksdb /backup/c/pd_data/rocksdb)`。不得使用在线目录。启动后核对 PD 同步结果。

> [!DETAILS]- 暂存检查、切换、回滚与验收
>
> 暂存完成须确认退出码为 0、末尾输出 `All roots staged`（或已完整核验全部回执）、`db`/`raft`/`hgstore-metadata` 完整、原目录仍在且无 `INCOMPLETE` 标记（仅无标记不足为凭）。
> 切换前须用检查器核验每个暂存目录（不可变 SST 硬链接不构成独立备份）：
>
> ```bash
> root=/srv/hg/storage
> bin/hugegraph-store-check.sh --check --config /srv/hg/conf --data-path "${root}.graphid-1.8"
> ```
>
> 任何失败、中断或源变化时，将全部暂存输出隔离到 Store 不会发现的路径，并从未经改动且已验证的源重来。
> 获准切换时，保持流量拦截，核实路径、卷身份与未占用的备份名（无符号链接），依次将原 `storage` 改名为 `storage.1.7`、将 `${root}.graphid-1.8` 改名为 `storage`。
> 记录重命名并同步各卷。
>
> 集中挂盘时，在卸载前对切换后的全部根目录执行一次 `bin/upgrade-graph-id.sh --check "$owner" "${roots[@]}" "${pd[@]}"`。
> 须退出 0 且输出 `No legacy graph keys found. Nothing staged.`。分机转换时保留核验过的全套回执，不可只传一个副本代替整组检查。
>
> 恢复挂载后、启动任何服务前，使用实际配置复查每个已安装目录。暂存和安装两次检查都须退出 0，且 DB 和快照数量均须与清单一致。
>
> ```bash
> root=/srv/hg/storage
> bin/hugegraph-store-check.sh --check --config /srv/hg/conf --data-path "$root"
> ```
>
> 按原身份依次启动配套 1.8 PD、Store、Server，不要初始化新图。
> 开放流量前，对照基线核对 Schema/顶点/边 ID、端点、属性、索引、查询、PD 同步和 Follower 恢复；在演练副本上另行验证首次写入、新快照和冷重启。
>
> 改名或检查失败时保持停流。按**是否已启动过任何 1.8 进程**决定如何回退。
>
> - **还没改名**，原目录保持不动。
> - **已改名但尚未启动**，无论只换了一部分，还是全部换完后复查失败，所有服务都保持停止。只按本次记录逆序撤销。
>   已换入新目录的卷，先把新 `storage` 移至空闲隔离路径，再把本次对应的 `storage.1.7` 改回 `storage`。未动过的卷不改。
>   任一目录或备份归属存疑，恢复同一时点的完整冷备。
> - **已启动过任何 1.8 进程**，停掉新服务，恢复同一时点的 PD、所有 Store、配置和二进制全套冷备。单靠改名无法撤销已落盘的变更。
>   切换后的新增写入须单独核对处理。
>
> 恢复流量前，核对整套原始清单和业务基线。

> [!DETAILS]- 兜底逻辑迁移
>
> 只有 1.7 源完整、可读且历史归属明确时才考虑导出。保持原集群停机。**启动任何备份副本前，先证明日志可以安全重放**。
> 如果快照后的 `MERGE` 已写入数据库，或无法确认重放是否安全，切勿启动副本。环境隔离也无法防止重复累加。
>
> 将一致备份还原到隔离主机或容器，禁止访问原路径和原 PD、Store 服务。待删除记录可能指向原路径。
> 全程保持停写。导出前重新查询隔离副本，逐项比对独立基线的数量、ID 和值，有差异即停。
>
> 以下仅适用于 `DEFAULT` 图空间。使用兼容的 HugeGraph-Tools 和拥有独立 PD 与存储的全新空 1.8 目标。
> 每次使用全新导出目录，备份和恢复分别使用不同的空 `--log` 目录。不要使用 `restore --clean`。
>
> 1. **导出。** 先保存并检查 `backup` 输出，防止恢复时清空分片日志。即使退出 0，只要出现 `Failed to write shard`、`Failed to serialize shards`，
>    或 `*_failed_shards`、`*_timeout_shards`、`*_limit_exceed_shards` 中有分片记录，立即停止。
> 2. **进入 `RESTORING` 前**，逐项核对恢复进程实际可读的文件与完整导出清单。根据独立记录核对顶点数和边数，预期为零也要核实。
>    缺文件、多文件或数量不符都要停止。
> 3. **恢复并验收。** 设置 `RESTORING` 以保留 Schema ID。即使退出 0，若文件或任务失败，或输出含 `occurs exception`，也要停止。
>    对照导出清单和基线核对恢复后的数量、ID 和数据，重启后复核应用查询。全部通过才改回 `NONE`。
>
> 恢复失败不会自动撤销已提交的写入，目标可能停留在 `RESTORING`。保持停流，保留日志和备份，下一次使用全新空目标。
> 认证数据、系统/OLAP 状态、其他图空间和 TTL `ttl_start_time` 须另行处理。
