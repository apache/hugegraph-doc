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

### 1 概述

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

### 2 前置条件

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

另外两个进程的安装与配置方式，参见 [安装/构建 HugeGraph-PD](/cn/docs/quickstart/hugegraph/hugegraph-pd/) 和 [安装/构建 HugeGraph-Store](/cn/docs/quickstart/hugegraph/hugegraph-hstore/)。

### 3 选择 hstore 后端

#### 3.1 图配置文件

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

#### 3.2 rest-server.properties

```ini
# use pd
usePD=true
pd.peers=127.0.0.1:8686
```

`usePD=true` 让 Server 在启动时从 PD 加载元数据。在这条路径上，它会把元数据管理器连接到 PD，创建内置的 admin 账号和默认图空间，加载图空间与服务，创建内部的系统图（后端固定为 `hstore`），并加载 PD 中保存的图配置。

它和图级别的 `backend=hstore` 是两个独立的开关：一个图可以使用 `hstore` 而 `usePD` 保持默认的 `false`，此时 Server 不会走基于 PD 的元数据路径。发行包自带的测试启动脚本在后端为 `hstore` 时会设置该项。

#### 3.3 发行包中的模板文件

发行包在 `conf/graphs/hstore.properties.template` 中提供了一份该后端的现成图配置文件。它与 `hugegraph.properties` 的差别是：把 `backend` 设为 `hstore`、不注释 `pd.peers=127.0.0.1:8686`、
并且不包含内存管理配置段。

hstore 的 Docker 镜像会自动套用这份模板：它删除 `conf/graphs/hugegraph.properties`，再把模板重命名过去，因此容器启动时就已经选好了 `hstore` 后端。

本地构建的发行包默认编译了 `hstore` provider。`rocksdb-only` 这个 Maven profile 会把编译进去的后端列表
收窄为只有 `rocksdb`，`backend=hstore` 在 provider 工厂检查后会报 `Not exists BackendStoreProvider: hstore`。

### 4 hstore 配置项

`hstore` 配置空间中只有下面两个配置项，它们写在图的属性文件里。

| 配置项                 | 默认值 | 说明                                                            |
|------------------------|--------|-----------------------------------------------------------------|
| hstore.partition_count | 0      | 分区数量，PD 依据该值控制分区（Number of partitions）。         |
| hstore.shard_count     | 0      | 副本数量，PD 依据该值控制分区副本（Number of copies）。         |
{.td-table--wide}

#### 4.1 hstore.partition_count

每个 graph store 第一次被打开时，Server 会把这个数字连同图名一起发给 PD。取负值会在此处被拒绝，报错信息为 `The value of hstore.partition_count cannot be less than 0.`

PD 对该值的处理方式：

- `0`，也就是默认值，表示交给 PD 决定。对图数据 store，PD 使用自身集群级别的分区总数，该总数由
  `pd.initial-store-list` 中的条目数量、`partition.store-max-shard-count` 和
  `partition.default-shard-count` 推算得出；对 `/m` 和 `/s` store 固定使用 `1`。
- 取值在 `1` 到该总数之间时，按原值使用。
- 取值大于该总数时，会被下调到该总数。

该数字在 store 首次向 PD 注册时生效，之后再修改属性文件不会让已有的图重新分区。

#### 4.2 hstore.shard_count

`hstore.shard_count` 声明在 `hstore` 配置空间中，属性文件里也接受该项，但当前版本服务端没有任何代码读取它：适配层读取的只有 `hstore.partition_count` 一项。实际生效的副本数由 PD 的配置决定，即 PD `application.yml`
中的 `partition.default-shard-count`。

### 5 只在 hstore 模式下生效的其他配置项

下列配置项位于公共的 `rest-server.properties` 和图属性文件中，但只有在使用 PD 和 `hstore` 后端时才生效，或者才会改变行为。source 列给出该配置项在本轮核对的 Server 主线提交 `2f827d6` 中的声明位置（文件与行号）。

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
{.td-table--wide}

`init-store.sh` 从不初始化 `hstore` 图。在开启的路径上，它扫描 `conf/graphs` 并跳过后端为 `hstore` 的每一个图。如果用 `init_store.enabled=false` 整体关闭这一步，它会改为校验 admin 账号仍然能在 PD 启动路径上被创建：
`usePD` 必须为 true、权限图必须存在于本地配置中且后端为 `hstore`、`auth.admin_pa` 必须显式设置为非空值。否则启动会直接失败，而不是使用公开的默认密码创建账号。

### 6 Server 如何通过 PD 发现 Store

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

### 7 后端能力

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

不支持按输入 id 顺序排序，是因为多节点批量扫描会按 Store 对输入 key 分组，从而丢失全局顺序；不支持更新顶点和边属性，是因为属性被存放在单个 cell 中。

### 8 验证

Server 启动后，后端指标接口会返回 PD 当前认为处于活跃状态的 Store 数量：

```bash
curl http://localhost:8080/metrics/backend
```

响应中的 `nodes` 就是 PD 返回的活跃 Store 数量。`nodes` 为 `0` 说明 Server 连上了 PD，但 PD 中没有状态为 `Up` 的 Store，通常是 Store 节点还没注册，或者因为不在 PD 的 `pd.initial-store-list` 中而注册成了 `Pending`。

### 9 旧 GraphID 升级预检

部分 1.7 Store 批量写入会在缺失 GraphID 映射时使用保留前缀 `FFFE`。新版分配真实 GraphID 后，旧行不会自动移动，
读取可能看不到旧数据；Raft 回放也可能触发分配。这不意味着所有 1.7 数据库都需要迁移。

> [!NOTE]
> [Apache HugeGraph #3473](https://github.com/apache/hugegraph/pull/3473) 提议增加启动保护和独立的离线检查命令。
> 使用前请分别确认所用 Store 构建包含这两项功能。已发布的 1.7.0 不包含此保护。

按该方案，Store 在注册和启动 Raft 前检查保留的分区 DB 版本及最新本地快照。
发现旧行、无效映射或无法读取的数据库时，启动失败。加载配置时仍可能访问 PD。
接收的快照在安装前也会经过检查，拒绝安装时提交索引保持不变。
启动保护不会转换数据，也不表示受影响的 Store 可以滚动升级。

#### 启动前的离线检查命令

首次启动 1.8 前，停止应用和后台写入，禁用自动重启。
若 1.8 已打开过数据，请保留现状，按下文说明恢复升级前的备份副本后再创建新快照。
记录原始路径、分区和投票副本清单及读查询基线。
创建快照前，请保留用于判定数据归属的写入和删除历史，覆盖已删除的图和系统图。
新快照可能清除较早的日志证据。若归属不明，先停止操作并查清原因。
停止 Server，趁 PD 和投票副本正常时发起 1.7 快照。
等待所有投票副本都生成新快照，逐分区核对快照索引、任期和投票成员列表。然后停止所有 Store，最后停止 PD。
保留并验证同一时点的冷备份，涵盖 PD、Store 数据、WAL、Raft 日志、快照和配置（包括 Server 配置）。

使用 Java 17（由 `JAVA_HOME` 或 `PATH` 选择），从包含检查器的 Store 发行包目录运行。
对每台已停止的 Store，将示例路径替换为**原 1.7 实际生效的配置目录和按原顺序排列的数据根目录绝对路径**。
检查器在第一个根目录下查找 `hgstore-metadata`。多个根目录在同一个 `--data-path` 参数中用逗号分隔，重复选项会被拒绝。

```bash
bin/hugegraph-store-check.sh --check \
  --config /srv/hugegraph-store-1.7/conf \
  --data-path /srv/store-data-a,/srv/store-data-b
```

`--config` 默认为检查器所在发行包的 `conf`。即使指定旧配置，相对数据路径仍从检查器所在发行包目录解析。
命令依次读取 `application.yml` 和存在时的
`application-pd.yml`，不启动 Spring、PD、Server 或 Raft，也不创建被检查的数据库。
它不会自动应用 Spring 环境变量、JSON 或 profile 覆盖；例如容器的 `HG_STORE_DATA_PATH` 需通过 `--data-path` 显式传入，
不能依赖入口脚本的 `SPRING_APPLICATION_JSON`。使用这类覆盖时，配置文件也必须包含解析后的有效 RocksDB 设置。

Topling 部署须先准备经过验证的运行时资产，设置 `TOPLINGDB_ROCKSDB_PROVIDER=topling`，并在有效配置中保留
`rocksdb.provider=topling`。检查器复用 Store 启动器的运行时选择逻辑，选中的 JNI JAR 优先于发行包内标准 RocksDB 类；
资产缺失或验证失败会拒绝检查。若需使用自定义 Topling 配置，请将 `TOPLINGDB_EASY_MIGRATE_CONF` 设为其绝对路径。
默认使用检查器发行包中的 `conf/toplingdb.yaml`。不要改用其他 provider 把资产检查失败当作通过。

逐个检查每台已停止的 Store。活动数据库锁会导致拒绝；另一个只读进程也无法看到运行中 Store 的未刷盘 memtable。
检查范围包括配置的数据根、保留的 DB 版本、各分区最新本地快照和记录的其他存储位置。它按列族定位 `FFFE` 并校验
GraphID 元数据，不全量扫描业务行，也不通过可能清理旧版本的普通 DB 打开流程。检查器不检查尚未应用的 Raft 日志条目。
根目录不存在、元数据中记录的分区找不到匹配的 DB，或 RocksDB 目录不完整，都会返回退出码 2。
分区数据库或元数据库缺少 `LOCK` 文件也会返回退出码 2。检查 Raft 快照时不要求存在 `LOCK` 文件。
即使是备用目录，若无法访问或路径指向普通文件，检查和启动都会停止。请先核对挂载和权限再重试。
正常启动时可能清理过期位置记录，因此不能代替离线检查。

**即使退出码为 0**，也要按原清单核对输出中的 DB 数量、最新快照数量及元数据是否存在，并独立核实路径与分区归属。
根目录存在但为空时，可能检查到 0 个 DB、0 个快照且退出码为 0。
若未检查到任何 DB 和快照，或结果与清单不符，请停止升级，核实根目录和配置后重新检查。

| 结果 | 含义与处理 |
| --- | --- |
| 退出 0 | 所检查的持久化 DB 和最新快照未发现不兼容前缀或无效映射。核对清单并保留备份 |
| 退出 2 | 发现旧数据、无效映射、活动锁、配置或 I/O 问题。请停止升级，处理问题后重查，检查通过前不得继续升级 |
| 其他非零退出 | 启动器或 JVM 等检查未成功。同样按拒绝处理，不能当作干净结果 |

退出 0 不证明历史数据归属、备份完整或整个升级已经通过，也不授权合并新旧前缀。

#### 升级与迁移

检查范围完整且结果正常时，无需为本问题转换 GraphID，按常规流程验证升级。
若检查器或启动时报告 `FFFE`，请停止升级并保留所有副本。若 1.8 已打开过数据，
请在隔离环境中用经过验证的升级前 1.7 备份副本恢复。仅回滚 JAR 无法撤销已持久化的映射。

依据备份、原始输入和写入、删除历史确认数据归属，包括已删除的图和系统图。
当前只有一个图无法证明共享行的历史归属。不要合并前缀、凭猜测将所有行归给一个图或逐副本修改 RocksDB。
先查清归属不明或数据混杂的情况。已覆盖或删除的值只能从其他副本恢复。

##### 使用 HugeGraph-Tools 逻辑迁移

原集群保持停机。将已验证的备份还原到隔离主机或容器，确保该环境无法访问原集群的数据和 Raft 路径，也无法连接原 PD 或 Store。
启动 1.7 副本时禁止应用写入。副本中记录的待删除路径可能指向原目录。
先在副本上复查基线，对照独立的原始输入或备份，确认能读回全部预期数据。
逻辑导出无法找回源端已读不到的行。若无法确认数据完整，请先停止迁移，恢复可信的源数据后再导出。
1.8 目标必须是全新空集群，有独立的 PD、Store 路径和 Store 身份。
使用兼容两端版本的 Tools，按所用构建的要求分别配置源端和目标端的身份验证。
全程保持应用停写，导出不提供跨请求的一致性快照。
以下示例适用于 `DEFAULT` 图空间，每次尝试都使用新的空备份目录和空日志目录。

```bash
bin/hugegraph --url http://old-1.7:8080 --graph hugegraph backup \
  --directory /safe-backup/hugegraph --log /safe-backup/export-log \
  --huge-types all --format json --compress false --thread-num 1
```

即使退出码为 0，也要检查 `--log` 指定目录中的 `*_failed_shards`、`*_timeout_shards` 和 `*_limit_exceed_shards` 文件。
只要其中任一文件列有分片，就停止操作。
使用 Tools 1.7.0 时，还要检查备份命令的输出。即使没有生成失败报告，只要出现 `Failed to write shard` 或 `Failed to serialize shards`，也要停止操作。
恢复前，逐一核对恢复进程能读取的文件和导出清单。
再依据独立记录核对顶点数和边数，预期为零的也要核实。
另行验证身份验证数据、系统状态和 TTL 语义的恢复方案。其他图空间需使用支持相应图空间的流程。
核对通过后，将空目标图设为 `RESTORING` 模式以保留 Schema ID，再恢复数据。任何一步失败都要停下。

```bash
bin/hugegraph --url http://new-1.8:8080 --graph hugegraph graph-mode-set --graph-mode RESTORING &&
  bin/hugegraph --url http://new-1.8:8080 --graph hugegraph restore \
  --directory /safe-backup/hugegraph --log /safe-backup/restore-log \
  --huge-types all --thread-num 1
```

检查恢复输出中是否有失败的文件或任务，包括含 `occurs exception` 的消息。
即使退出码为 0，也要对照导出清单核对已恢复的顶点数和边数，确认一致后再继续。
失败时不要切流，保留备份和日志，改用全新空目标重试。部分恢复的目标可能仍处于 `RESTORING` 模式。
保持业务流量关闭。下方验收步骤全部通过后，将目标图改回 `NONE` 模式再开放流量。

```bash
bin/hugegraph --url http://new-1.8:8080 --graph hugegraph graph-mode-set --graph-mode NONE
```

##### 提议中的离线转换方案

[Apache HugeGraph #3430](https://github.com/apache/hugegraph/pull/3430) 提议提供独立的 `upgrade-graph-id.sh` 转换工具。
先确认所用构建包含该工具，并遵循其目录布局和暂存要求。仅使用未经改动的升级前 1.7 源，
且必须确认旧前缀历史上只有一个归属图、所有投票副本齐全、各分区内副本的快照已完成且一致、Raft 日志中无待应用的数据。
某个分区可保留已有映射，另一分区可仅含旧前缀业务行。
待转换分区**不得含已映射的业务行、GraphID 映射、分配器槽位或游标**。

用转换工具的 `--check` 一次检查所有已停止的 Store 根目录，不要逐副本分开执行。
转换工具只支持每个 Store 一个标准 RocksDB `storage` 根目录，其中包含 `db`、`raft` 和 `hgstore-metadata`。
其他布局限制见转换方案。如果检查报告快照之后仍有数据，请停下。

检查遇到首个错误就会停止。若报告 `Missing owner for a nonempty partition`，后续根目录的待删除记录可能尚未检查。
保持所有 Store 停机。重启前，将每个尚未检查的根目录依次放在首位，每次都要带上**全部**根目录重新执行 `--check`。
若发现待删除记录或其他异常，请离线核查路径，切勿启动 Store 排查。仅检查完待删除记录还不能判定可以转换。

确认符合转换条件且备份已验证后，使用同一套完整根目录执行一次 `--stage`。
须同时确认退出码为 0、末尾输出 `All roots staged`，以及所有同级暂存目录齐全且均无 `INCOMPLETE` 标记。
仅凭没有标记不能判定暂存成功。若暂存失败或源数据发生变化，请保持服务停止，将全部暂存目录隔离到 Store 不会发现的路径，
再从未经改动且已验证的源重新开始。
保持服务停止，按 PD 清单核对每个暂存目录，只能整套切换。
启动前，使用已核实的图名和切换后的全部根目录，执行一次 `bin/upgrade-graph-id.sh --check`。
确认退出码为 0，且输出 `No legacy graph keys found. Nothing staged.`。
然后对每台仍处于停机状态的 Store，使用其有效配置和数据根目录分别执行 `bin/hugegraph-store-check.sh --check`。
确认每台 Store 的退出码均为 0，并按上文要求逐一核对清单。

切换前核实所有目标目录。若在首次重命名前检查失败，请保持原目录不动。
若只切换了部分目录，请保持服务停止，只撤销确认属于本次切换的重命名。
在每个受影响的卷上，先将已经启用的 `storage` 移到一个新的隔离路径，再将 `storage.1.7` 改回 `storage`。
已有的 `storage.1.7` 可能来自上一次升级。无法确认时，请从独立冷备份恢复.

##### 验收与回滚

切流前按基线核对 Schema 及其 ID、顶点和边的 ID、端点、属性、索引和业务查询。
完成快照并重启后复查，多副本部署还需验证 Follower 恢复。
若在接受写入前回滚，请停止新集群，恢复同一时点的 1.7 PD、所有 Store 根目录、配置和二进制文件，并重新核对基线。
目标端一旦接受写入，切回源端前必须单独核对和处理这些新增变更。
