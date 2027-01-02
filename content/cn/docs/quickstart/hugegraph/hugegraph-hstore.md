---
title: "HugeGraph-Store 快速上手"
linkTitle: "安装/构建 HugeGraph-Store"
weight: 3
search_keywords:
  - HugeGraph HStore
  - 分布式存储
  - REST 端口
  - Store REST 端口
  - server.port
search_boost: 1.6
---

## 1 HugeGraph-Store 概述

HugeGraph-Store 是 HugeGraph 分布式版本的存储节点组件，负责实际存储和管理图数据。它与 HugeGraph-PD 协同工作，共同构成 HugeGraph 的分布式存储引擎，提供高可用性和水平扩展能力。

每个 Store 节点使用 RocksDB 保存图数据，并通过 Raft（JRaft）进行复制：每个分区是一个独立的 Raft 组，因此分区在丢失少数副本时仍可继续工作。Store 节点之间并不直接感知彼此，它们向 PD 注册，由 PD 下发分区分配，并通过心跳上报状态。HugeGraph-Server 先从 PD 查询分区位置，再通过 gRPC 访问 Store。

![Server 通过 PD 定位分区并写入 Store，各分区通过 Raft 复制 RocksDB 分片](/images/docs/diagrams/hstore-architecture-overview.png)

> [!WARNING]
> **从 1.7 升级已有 HStore 数据前必读**：先拦截流量、停止写入方并禁用自动拉起，**在请求快照前保留完整的归属与删除历史证据（含已删除图与系统图）**，记录基线与投票副本清单后**停止 Server**；在 1.7 PD 与所有 voter 健康时完成并核验每个 voter 的快照，再依次停止 Store（确认 JVM 退出）与 PD 并做好冷备份，最后使用 1.8 发行包中的只读工具 `bin/hugegraph-store-check.sh --check` 逐节点检查 GraphID 状态；否则历史保留 `0xFFFE` 行可能在新映射下不可见（仅停机不能保证持久化完成，快照会丢弃更早的日志证据，升级后重启刷新快照还可能导致 `MERGE` 重复重放）。详见 [从 1.7 升级前的离线 GraphID 检查](#graphid-upgrade-check) 与 [HStore 配置与停机前步骤](/cn/docs/config/config-backend-hstore/)。

## 2 依赖

### 2.1 前置条件

- 操作系统：Linux 或 macOS（Windows 尚未经过完整测试）
- Java 版本：HugeGraph 1.8.0+ 使用 Java 17（Maven 源码构建仅接受 JDK 17；启动脚本拒绝低于 17 的运行时；1.7.0 是最后一个支持 Java 11 的版本）
- Maven 版本：≥ 3.6.3（从源码编译时）
- 如需进行多节点部署，请先部署 HugeGraph-PD

<span id="3-部署-1"></span>

## 3 部署

HugeGraph-Store 组件主要支持以下部署与运行方式：

- [下载发布包](#31-下载-tar-包) — 下载并解压官方发布的完整二进制安装包。
- [源码编译](#32-源码编译) — 基于 master 主线代码使用 Maven 与 Java 17 编译 Store 模块。
- [Docker 部署](#33-docker-部署) — 使用容器运行 Store 节点并组建分布式集群。
{.cards}

### 3.1 下载 tar 包

Apache 下载页目前提供 1.7.0 的完整二进制包，其中包含 PD、Store 和 Server；没有单独列出 Store 二进制包。下载前请在 [官方 Apache HugeGraph 下载页](https://hugegraph.apache.org/cn/docs/download/download/)核对版本、签名和 SHA512。1.7.0 是孵化期发布的历史版本，归档文件和解压目录仍带 `incubating`：

```bash
# 1.7.0 是项目孵化期发布的历史版本，因此文件名和目录名仍带 incubating
curl -fLO --connect-timeout 10 --max-time 1800 https://downloads.apache.org/hugegraph/1.7.0/apache-hugegraph-incubating-1.7.0.tar.gz
tar zxf apache-hugegraph-incubating-1.7.0.tar.gz
cd apache-hugegraph-incubating-1.7.0/apache-hugegraph-store-incubating-1.7.0
```

### 3.2 源码编译

1. **克隆源代码仓库：**

   ```bash
   git clone https://github.com/apache/hugegraph.git
   cd hugegraph
   ```

1. **编译依赖及 Store 模块：**

   ```bash
   # 单独编译 Store 前需先编译其依赖的 hugegraph-struct 模块
   mvn install -pl hugegraph-struct -am -DskipTests
   mvn clean package -pl hugegraph-store/hg-store-dist -am -DskipTests
   ```

1. **检查编译产物：**

   ```bash
   cd hugegraph-store/apache-hugegraph-store-*
   ls -la bin conf lib
   ```
{.steps}

生成的目录包含以下结构：

```filetree {title="HugeGraph-Store 发行目录" wrap=true}
apache-hugegraph-store-*/
  bin/ # 启停、诊断与离线 GraphID 检查脚本
  conf/ # application.yml 与 application-pd.yml
  lib/ # hg-store-node-{version}.jar 及依赖
```

### 3.3 Docker 部署

`HG_STORE_*` 环境变量映射是当前主线源码提供的功能；server 的 `1.7.0` 发布源码标签尚无这些映射。本文下面的 Docker 示例仅适用于从当前主线源码构建并使用同一个本地标签的 PD、Store 和 HStore Server 镜像：

```bash
# 在 hugegraph 仓库根目录执行
docker build -f hugegraph-pd/Dockerfile -t hugegraph/pd:local .
docker build -f hugegraph-store/Dockerfile -t hugegraph/store:local .
docker build -f hugegraph-server/Dockerfile-hstore -t hugegraph/server:local .
```

首次启动前，按 [docker/README.md 的认证环境步骤](https://github.com/apache/hugegraph/blob/master/docker/README.md#create-the-authentication-environment) 在 `docker/` 创建 `.env`。
该步骤使用 `umask 077` 并拒绝覆盖已有文件；若 `.env` 已存在，应保留原文件并编辑补全缺少的项。不要为已初始化的数据目录重新生成 `HG_PD_AUTH_SECRET_KEY`。此文件由仓库 `.gitignore` 忽略，仍不要提交。
每次在新 shell 执行 Compose 或 PD REST 命令前，都从 `docker/` 目录加载同一文件：

```bash
# 在 hugegraph 仓库根目录执行
cd docker
set -a; . ./.env; set +a
: "${HG_PD_AUTH_SECRET_KEY:?请在 .env 中设置 HG_PD_AUTH_SECRET_KEY}"
# 只启动 PD、Store、Server，不启动可选 Hubble 服务
HUGEGRAPH_VERSION=local HUGEGRAPH_PULL_POLICY=never \
  docker compose -f docker-compose-hstore.yml \
  up -d --wait pd store server
```

后续重启或调用 PD REST 时，先按上面的方式加载同一个密钥；不要为已初始化的数据目录重新生成新值。`HUGEGRAPH_VERSION=local` 和 `HUGEGRAPH_PULL_POLICY=never` 是此 Compose 命令的参数，每次运行 Compose 生命周期命令时都要显式带上。

若要启动 Compose 文件中的 Hubble 服务，需使用拓扑对应的未跟踪配置文件。最小拓扑 `docker-compose-hstore.yml` 使用 `conf/hubble/hstore.local.properties`；
HA 拓扑 `docker-compose-3pd-3store-3server.yml` 使用 `conf/hubble/hstore-ha.local.properties`。
上述 README 初始化步骤会用共享 PD 密钥生成两份文件。若文件缺失或需更新，先从 `docker/` 目录载入已有 `.env`，再执行对应命令：

```bash
set -a; . ./.env; set +a
./set-hubble-pd-password.sh hstore      # 最小拓扑
./set-hubble-pd-password.sh hstore-ha  # HA 拓扑
```

多节点拓扑中的服务名是 `pd0`–`pd2`、`store0`–`store2` 和 `server0`–`server2`。该主线 Compose 文件也应使用上述本地构建的同标签镜像，不能将 `HUGEGRAPH_VERSION=1.7.0` 发布镜像与主线 Compose 文件混用。

单独运行当前主线构建的 Store 时，将示例地址换成 Store 与 PD 均可路由的实际地址：

下面的 `mkdir -p` 和非递归 `chown` 仅适用于新建空目录。复用旧 root 镜像写入的数据时，先停止 Store，
执行一次 `sudo chown -R 10001:10001 /path/to/storage`，再启动 UID 10001 镜像。

```bash
# master 构建的镜像以 UID 10001 运行，宿主机数据目录必须对该用户可写
mkdir -p /path/to/storage && sudo chown 10001:10001 /path/to/storage
docker run -d \
  -p 8520:8520 -p 8500:8500 -p 8510:8510 \
  -e HG_STORE_PD_ADDRESS=192.168.1.10:8686 \
  -e HG_STORE_GRPC_HOST=192.168.1.20 \
  -e HG_STORE_RAFT_ADDRESS=192.168.1.20:8510 \
  -v /path/to/storage:/hugegraph-store/storage \
  --name hugegraph-store \
  hugegraph/store:local
```

**当前主线 Docker 环境变量：**

| 变量 | 必填 | 默认值 | 对应配置项 | 描述 |
|------|------|--------|------------|------|
| `HG_STORE_PD_ADDRESS` | 是 | 无 | `pdserver.address` | PD gRPC 地址，多个地址用逗号分隔。 |
| `HG_STORE_GRPC_HOST` | 是 | 无 | `grpc.host` | 本节点对外公布的 gRPC 主机名/IP；容器网络中应使用容器主机名。 |
| `HG_STORE_RAFT_ADDRESS` | 是 | 无 | `raft.address` | 本节点的 Raft 地址。 |
| `HG_STORE_GRPC_PORT` | 否 | `8500` | `grpc.port` | gRPC 服务端口。 |
| `HG_STORE_REST_PORT` | 否 | `8520` | `server.port` | REST API 端口。 |
| `HG_STORE_DATA_PATH` | 否 | `/hugegraph-store/storage` | `app.data-path` | 数据存储路径。 |
| `HG_STORE_ROCKSDB_TOTAL_MEMORY_SIZE` | 否 | 无 | `rocksdb.total_memory_size` | RocksDB 内存预算：`auto` 或字节数。空值视为未设置；其他值会使入口脚本以退出码 2 退出。未设置时使用 `application-pd.yml` 中的值或自动计算。 |
{.wide .expand}

当前主线 entrypoint 将这些变量写入 `SPRING_APPLICATION_JSON`，覆盖镜像内 `conf/application.yml`；其余配置仍从该文件和 `application-pd.yml` 读取，然后以前台方式启动 Java。旧变量 `PD_ADDRESS`、`GRPC_HOST`、`RAFT_ADDRESS` 仍可用，但会输出弃用警告。

PD 和 Store 的 Docker `HEALTHCHECK` 都检查 `/v1/health`，只说明本地 REST 监听器有响应。Compose 的 `depends_on` 也以此作为启动门槛，因此还需单独检查 PD `/v1/ready` 与 PD `/v1/stores` 中的 Store `Up` 状态。Store 镜像默认设置 `STDOUT_MODE=true`；其 Dockerfile 只声明 `EXPOSE 8520`，从 Docker 网络外访问 gRPC `8500` 或 Raft `8510` 时需另行发布端口。

## 4 配置

Store 从 `conf/` 读取两个配置文件。1.7.0 发布标签的源文件见 [application.yml](https://github.com/apache/hugegraph/blob/1.7.0/hugegraph-store/hg-store-dist/src/assembly/static/conf/application.yml) 和 [application-pd.yml](https://github.com/apache/hugegraph/blob/1.7.0/hugegraph-store/hg-store-dist/src/assembly/static/conf/application-pd.yml)；当前主线文件见 [application.yml](https://github.com/apache/hugegraph/blob/master/hugegraph-store/hg-store-dist/src/assembly/static/conf/application.yml) 和 [application-pd.yml](https://github.com/apache/hugegraph/blob/master/hugegraph-store/hg-store-dist/src/assembly/static/conf/application-pd.yml)。主线默认配置把 `spring.profiles.include: pd` 加载的 RocksDB 设置放在第二个文件中；启动脚本指定 `application.yml`。

- `application.yml`，主配置文件（PD 地址、各端口、Raft、数据路径）
- `application-pd.yml`，由 `application.yml` 中的 `spring.profiles.include: pd` 引入，包含 RocksDB 内存设置和 Actuator 暴露配置

### 4.1 application.yml

以下配置参考表核对的是 Server 主线提交的发行目录值和 Java 默认注入值；1.7.0 发布包请使用其版本标签对应的配置文件，不要跨版本覆盖。

### 4.2 application-pd.yml

此文件只保存 `rocksdb` 参数和 Actuator 暴露设置。

> [!WARNING]
> **生产环境分别保护 Server 与 Store 端口**
>
> 生产环境的 Server 图 API 必须按 [Server 认证与授权配置](/cn/docs/config/config-authentication/)启用 Auth、IP 白名单和最小权限授权，并保留、保护 Server `audit-*.log`。这些设置不保护 Store：主线默认配置暴露所有 Actuator 端点，且没有 PD 式 Basic 认证保护；必须将 Store REST、gRPC 和 Raft 端口限制在集群与受信运维网络内。

### 4.3 配置项参考

下表中「当前主线目录值」来自前述两个主线配置文件，「代码默认值」是配置项缺失时节点使用的回退值；目录中未列出的配置项应以代码默认值为准。

**核心**

| 配置项 | 当前主线目录值 | 代码默认值 | 说明 |
|--------|--------|------------|------|
| `pdserver.address` | `localhost:8686` | 必填 | PD gRPC 地址，多个地址用逗号分隔。Store 在此注册并获取分区分配。必须填写 PD 的 `grpc.port`，不是 PD 的 REST 端口。 |
| `grpc.host` | `127.0.0.1` | 必填 | 本节点对外公布的 gRPC 地址。应设置为可路由的 IP 或主机名，`127.0.0.1` 只适用于单机部署。 |
| `grpc.port` | `8500` | 必填 | gRPC 端口，Server 和 Store 客户端连接此端口。 |
| `grpc.netty-server.max-inbound-message-size` | `1000MB` | gRPC 默认值 | 单个入站 gRPC 消息的最大大小，由 `grpc-spring-boot-starter` 的 Netty 服务端读取。 |
| `grpc.server.wait-time` | 未设置 | `3600` | 扫描流等待客户端消费一页数据的秒数，超时后服务端中止该流。 |
| `server.port` | `8520` | 必填 | REST 和 Actuator 端口，同时以 `rest.port` 标签上报给 PD。 |
{.fields}

**Raft**

| 配置项 | 当前主线目录值 | 代码默认值 | 说明 |
|--------|--------|------------|------|
| `raft.address` | `127.0.0.1:8510` | 必填 | 本节点的 Raft 服务地址，格式为 `host:port`，必须能被其他 Store 节点访问。这里不需要配置 peer 列表：分区 Raft 组的成员由 PD 下发。 |
| `raft.disruptorBufferSize` | `1024` | `0` | Raft 任务队列大小。设为 `0` 时按 `rocksdb.total_memory_size` 推导：将该内存量的 GB 数（至少为 1）取最接近的 2 的幂，再乘以 32。 |
| `raft.max-log-file-size` | `600000000000` | `50000000000` | Raft 日志的最大字节数。 |
| `raft.snapshotInterval` | `1800` | `300` | 生成 Raft 快照的时间间隔，单位秒。 |
| `raft.snapshotLogIndexMargin` | 未设置 | `0` | 距上次快照的最小 applied index 差值，达到后才真正生成快照。设为 `0` 关闭该判断。 |
| `raft.rpc-timeout` | 未设置 | `10000` | Raft RPC 超时时间，单位毫秒。 |
| `raft.metrics` | 未设置 | `true` | 采集 JRaft 节点指标，可通过 `/metrics/raft` 读取。 |
| `raft.useRocksDBSegmentLogStorage` | 未设置 | `true` | 使用 RocksDB 分段日志存储保存 Raft 日志。 |
| `raft.maxSegmentFileSize` | `1073741824` | `1073741824` | 新分配的单个分段日志文件的最大字节数（1 GiB）。 |
| `raft.maxReplicatorInflightMsgs` | 未设置 | `256` | 每个 follower 的最大在途复制请求数。 |
| `raft.maxEntriesSize` | 未设置 | `256` | 单次 `AppendEntries` 请求包含的最大条目数。 |
| `raft.maxBodySize` | 未设置 | `524288` | 单次 `AppendEntries` 请求的最大字节数。 |
| `ave-logEntry-size-ratio` | 未设置 | `0.95` | 估算日志条目平均大小时的平滑系数。注意该配置项位于顶层，不在 `raft` 下。 |
{.fields}

启用分段日志存储时，`raft.maxSegmentFileSize` 控制新分配文件的大小，不是 Raft 日志总量或数据库磁盘占用的上限。
配置值必须大于最大的编码后 Raft 条目，包括副本追赶时接收的条目。
显式 Store 配置优先于 `-Djraft.log_storage.segment.max.size.bytes`；两者均未指定时默认为 1 GiB。

> [!DETAILS]- 调整已有 Store 的分段大小
>
> 非空分段保留原大小并继续可读。重启时，不兼容的空白预分配分段会先重命名为 `<sequence>.s.blank-<old-size>-<unique-id>`，再按新配置分配空白分段。
> 重命名文件保留用于诊断，不会因此释放已分配的磁盘块；无法识别或不完整的头部也会保留，并可能导致启动失败，不能将其直接当作空文件。
>
> 排查稀疏分段时应同时检查已分配块和表观大小，并为 WAL、快照与压缩预留空间。能够读取旧的大分段，不代表新的较小分段足以承接后续写入或副本追赶。

**存储与标签**

| 配置项 | 当前主线目录值 | 代码默认值 | 说明 |
|--------|--------|------------|------|
| `app.data-path` | `./storage` | `store` | RocksDB 数据目录。用逗号分隔多个路径可将分区分散到多块磁盘。 |
| `app.raft-path` | 已注释 | 空 | Raft 日志和快照目录。为空时回退到 `app.data-path`。 |
| `app.fake-pd` | 未设置 | `false` | 内置 PD 模式，仅用于单机测试，不要用于生产。 |
| `app.placeholder-size` | 未设置 | `10` | 启动时在每个数据路径下创建的 `placeholder` 占位文件大小，单位 GB，便于紧急情况下释放空间。设为 `0` 关闭。 |
| `app.label.<name>` | 未设置 | 无 | 随 store 心跳上报给 PD 的自定义键值标签。节点会自动追加 `rest.port`。 |
{.fields}

**RocksDB**

| 配置项 | 当前主线目录值 | 代码默认值 | 说明 |
|--------|--------|------------|------|
| `rocksdb.total_memory_size` | `auto` | 自动计算，见说明 | 本节点所有 RocksDB 实例共享的堆外内存预算（取值为 `auto` 或具体字节数）。详细自动推导规则见下方说明。 |
| `rocksdb.write_buffer_size` | `32000000` | 自动推导，见说明 | memtable 大小，单位字节。缺失或为 `0` 时取 `total_memory_size / 1000`，最小为 `1048576`（1 MiB）。 |
| `rocksdb.min_write_buffer_number_to_merge` | `16` | `16` | 落盘前合并的 memtable 数量。 |
| `rocksdb.write_buffer_ratio` | 未设置 | `0.66` | `total_memory_size` 中分配给写缓存的比例，其余作为 block cache。 |
{.fields}

#### RocksDB 内存预算自动计算规则 {#rocksdb-memory-budget}

> [!NOTE]
> 当 `rocksdb.total_memory_size` 设置为 `auto`（或未设置、为 `0`）时，系统自动计算堆外 RocksDB 缓存预算：
> - **推导公式**：以物理内存（容器环境下优先取可见的 cgroup 限制）减去 JVM 最大堆（`-Xmx`）、直接内存（`MaxDirectMemorySize`）和 1.5 GiB 系统预留后，取剩余量的一半，范围钳制在 256 MiB 至 32 GB（`32000000000` 字节）之间。
> - **写缓存与 Block Cache**：根据 `rocksdb.write_buffer_ratio`（默认 0.66）切分。该预算为软目标容量；大量并发写入时可将 `rocksdb.write_buffer_allow_stall` 设为 `true`，以增加写入延迟为代价把写缓存限制在其份额内。Block cache 并非严格上限，本地内存仍可能超出预算，容器仍可能被 OOM 终止。
> - **升级与覆盖**：历史配置若保留旧固定值 `32000000000`，可用 Docker 环境变量 `HG_STORE_ROCKSDB_TOTAL_MEMORY_SIZE=auto`、
>   JVM 参数 `-Drocksdb.total_memory_size=auto` 或 Store jar 参数 `--rocksdb.total_memory_size=auto` 覆盖，优先于本地和 PD 下发的配置文件。
>   普通环境变量 `ROCKSDB_TOTAL_MEMORY_SIZE` 不会设置这项预算。

`org/apache/hugegraph/rocksdb/access/RocksDBOptions.java` 中定义的其他选项都可以加在同一个 `rocksdb:` 块下，例如 `rocksdb.max_background_jobs`、`rocksdb.level0_file_num_compaction_trigger` 或 `rocksdb.bloom_filter_bits_per_key`。

**线程池**

| 配置项 | 代码默认值 | 说明 |
|--------|------------|------|
| `thread.pool.grpc.core` | `600` | 处理 gRPC 请求的核心线程数。 |
| `thread.pool.grpc.max` | `1000` | gRPC 最大线程数。 |
| `thread.pool.grpc.queue` | `2147483647` | gRPC 任务队列容量。 |
| `thread.pool.scan.core` | `128` | 处理扫描的核心线程数。设为 `0` 时取 CPU 核数的 4 倍。 |
| `thread.pool.scan.max` | `1000` | 扫描最大线程数。 |
| `thread.pool.scan.queue` | `0` | 扫描任务队列容量。 |
{.wide .expand}

**gRPC 回调队列（1.8.0）**

Store 使用无界队列处理 gRPC 回调，避免队列满时丢弃取消或完成通知，导致请求无法正常结束。`thread.pool.grpc.queue` 仍可写在配置中，但不再限制这个队列的容量。

`thread.pool.grpc.core` 和 `thread.pool.grpc.max` 仍用于配置线程池。由于回调可以继续排队，积压通常不会触发线程数从 `core` 增长到 `max`；只增大 `max` 无法提高回调处理能力。

持续过载仍会使队列积压并增加内存占用。应限制客户端并发，并根据节点资源调整扫描和查询工作线程池；不要依赖 `thread.pool.grpc.queue` 限流。1.7.0 仍使用配置的 gRPC 队列容量。

**查询下推**

| 配置项 | 代码默认值 | 说明 |
|--------|------------|------|
| `query.push-down.threads` | `1500` | 下推查询的线程池大小。 |
| `query.push-down.fetch_batch` | `20000` | 单次请求拉取的行数。 |
| `query.push-down.fetch_timeout` | `300000` | 拉取超时时间，单位毫秒。 |
| `query.push-down.memory_limit_count` | `50000` | 排序等内存操作的行数上限。 |
| `query.push-down.index_size_limit_count` | `50000` | 索引 sst 文件大小上限，单位 kB。 |
{.wide}

**后台任务**

| 配置项 | 代码默认值 | 说明 |
|--------|------------|------|
| `job.interruptableThreadPool.core` | `128` | TTL 清理线程池的核心线程数。设为 `0` 时取 CPU 核数。 |
| `job.interruptableThreadPool.max` | `256` | TTL 清理线程池的最大线程数。设为 `0` 时取 CPU 核数的 4 倍。 |
| `job.interruptableThreadPool.queue` | `2147483647` | TTL 清理线程池的队列容量。 |
| `job.uninterruptibleThreadPool.core` | `0` | 存储引擎不可中断任务线程池的核心线程数。设为 `0` 时取 CPU 核数。 |
| `job.uninterruptibleThreadPool.max` | `256` | 不可中断任务线程池的最大线程数。 |
| `job.uninterruptibleThreadPool.queue` | `2147483647` | 不可中断任务线程池的队列容量。 |
| `job.cleaner.batch.size` | `10000` | TTL 清理任务每批删除的 key 数量。 |
| `job.start-time` | `0` | 每日 TTL 清理执行的小时数（0 到 23）。超出该范围时回退为 19。 |
{.wide .expand}

> [!DETAILS]- 内置 PD 模式（仅单机开发调试）
> 通过 `app.fake-pd: true` 开启。此时节点自行扮演 PD 角色，并忽略 `pdserver.address`。不要用于生产环境。
>
> | 配置项 | 代码默认值 | 说明 |
> |--------|------------|------|
> | `fake-pd.store-list` | `''` | 伪集群中各 Store 节点的 gRPC 地址。 |
> | `fake-pd.peers-list` | `''` | 同一批节点的 Raft 地址。 |
> | `fake-pd.partition-count` | `3` | 分区数量。 |
> | `fake-pd.shard-count` | `3` | 每个分区的副本数。 |
> {.wide}

**诊断**

自 HugeGraph 1.8.0 起，Store 的 HTTP 激活接口 `GET /v1/arthasstart` 已禁用（直接返回 `403`），旧 Arthas 配置字段仅为兼容保留。
推荐直接以服务进程属主身份运行发行包内置的脚本诊断正在运行的 JVM
（官方容器镜像内置 JDK 17，可直接使用 `docker exec` 执行）：

```bash
bin/arthas.sh
```

同机多进程时可指定 `--pid <PID> --telnet-port 3659`。
更多参数、认证配置及安全实践参见 [Arthas 诊断代理](/cn/docs/clients/restful-api/other/#1116-启动-arthas-诊断代理)。

### 4.4 各节点需要区分的配置

对于多节点部署，需要为每个 Store 节点修改以下配置：

1. `grpc.host` 和 `grpc.port`（其他组件访问本节点的地址）
2. `raft.address`（Raft 协议地址）
3. `server.port`（REST 端口）
4. `app.data-path`（数据存储路径）

`pdserver.address` 在所有节点上保持一致，它列出的是整个 PD 集群。

## 5 启动与停止

### 5.1 启动 Store

确保 PD 服务已经启动，然后在 Store 安装目录下执行：

```bash
./bin/start-hugegraph-store.sh
```

下文的生命周期与下载时限说明适用于包含启动脚本修复的 master 构建；上文下载的 1.7.0 启动脚本不包含这些修复。
启动脚本支持四个参数，GC 的版本限制见下文：

| 参数 | 取值 | 默认值 | 说明 |
|------|------|--------|------|
| `-d` | `true`、`false` | `true` | 守护进程模式，见下文。 |
| `-g` | 见下文版本限制 | 未设置 | 选择垃圾回收器；不支持的参数会中止启动。 |
| `-j` | JVM 参数字符串 | 空 | 附加的 JVM 参数，例如 `-j "-Xmx16g -Xms8g"`。 |
| `-y` | `true`、`false` | `false` | 挂载 OpenTelemetry Java agent（首次使用时下载到 `plugins/`），并将 trace 导出到 `127.0.0.1:4317`。 |

master 构建接受 `g1`、`G1`、`zgc` 和 `ZGC`。
上文下载的 1.7.0 启动脚本仅接受显式指定 `zgc` 或 `ZGC`；`-g g1`、`-g G1` 和其他参数会中止启动。
默认路径请省略 `-g`；参数被拒绝时，查看 `logs/hugegraph-store-server.log`。

守护进程模式：

- `-d true`（默认）：以后台守护进程方式运行，脚本立即返回，并把 Java 进程号写入 `bin/pid`。
- `-d false`：以前台模式运行，脚本通过 `exec` 替换为 Java 进程，容器或进程管理器的进程即为 Java 本身。在 Docker 或进程管理器（systemd、supervisord）下运行时请使用此参数，以便在崩溃时自动检测并重启服务。

JVM 内存方面，如果没有自行设置 `JAVA_OPTIONS`：`-Xms512m`，`-Xmx` 取空闲内存的一半并限制在 512 MB 到 2048 MB 之间。
脚本还会加上与该堆大小相同的 `-XX:MaxDirectMemorySize`、`-XX:MetaspaceSize=256M`、OOM 时把堆转储写入 `logs/`，以及滚动的 GC 日志 `logs/gc.log`。
生产节点通常需要大得多的堆，请显式指定，并同时设置直接内存上限，例如 `-j "-Xmx32g -Xms32g -XX:MaxDirectMemorySize=2g"`。
不设上限时，JVM 允许的直接内存与 32 GB 的堆相同，RocksDB 预算会把它计算在内，在内存不足约 66 GB 的主机上会降到 256 MiB 的下限。

当 `ulimit -n` 或 `ulimit -u` 低于 1024 时脚本会拒绝启动；在 x86_64 和 arm64 上，如果能成功下载并校验对应的动态库，脚本会预加载 jemalloc。

主线构建中，每次可选 jemalloc 下载的连接时限为 5 秒，总时限为 30 秒。
1.7.0 的下载 helper 没有连接或总时限。超时或校验失败时沿用已有回退路径，不预加载下载库并继续启动。
校验有效的缓存库仍可复用，失败下载的临时文件会被清理。

启动成功后，可以在 `logs/hugegraph-store-server.log` 中看到类似以下的日志：

```text
YYYY-mm-dd xx:xx:xx [main] [INFO] o.a.h.s.n.StoreNodeApplication - Started StoreNodeApplication in x.xxx seconds (JVM running for x.xxx)
```

### 5.2 停止 Store

在 Store 安装目录下执行：

```bash
./bin/stop-hugegraph-store.sh
```

脚本读取 `bin/pid`，向该进程发送信号，最多等待 30 秒直至进程退出，然后删除 pid 文件。如果 `bin/pid` 不存在，脚本直接退出且不做任何操作。

### 5.3 重启 Store

```bash
./bin/restart-hugegraph-store.sh
```

该脚本依次 source `stop-hugegraph-store.sh` 和 `start-hugegraph-store.sh`，并转发 5.1 中的参数。

> [!WARNING]
> **无 PID 文件时不会自动启动**：当 `bin/pid` 不存在时，被 source 的 `stop-hugegraph-store.sh` 会直接执行 `exit 0`，导致 `restart-hugegraph-store.sh` 在执行启动脚本前即终止。进程未运行时，请直接执行 `./bin/start-hugegraph-store.sh`。

### 5.4 启动顺序

1. **先启动全部 PD 节点**。每个 Store 的 `grpc.host:grpc.port` 都应出现在 PD 的 `pd.initial-store-list` 中，否则 PD 只会把该节点登记为 `Pending` 而不会置为 `Up`，分区分配也就无法完成。当前主线应先对每个 PD 检查 `/v1/ready` 返回 HTTP `200` 且 `ready:true`；`/v1/health` 只是存活检查。
2. **再启动 Store**。Store 早于 PD 启动并不致命：心跳线程会持续重试注册，并在 PD 可用之前打印 `store heartbeat error: PD UNREACHABLE`。
3. **最后启动 HugeGraph-Server**，此时所有 Store 节点都应上报 `state: "Up"`。Server 需要分区就绪之后才能初始化或打开图。
{.steps}

主线 Compose 用 `depends_on: condition: service_healthy` 等待本地健康检查，但 PD 和 Store 的 Docker 健康检查都只访问 `/v1/health`，不能证明 Raft 多数派或 Store 注册已就绪。Server entrypoint 会等待 PD 至少报告一个 `Up` 的 Store；运维时仍应检查 PD `/v1/ready` 和 `/v1/stores`。

### 5.5 Store 重启后的恢复 {#store-recovery}

启动时，Store 先直接向 PD 核验持久化分区及成员信息，再恢复其引擎。PD 查询不可用、结果不明确或成员无效时，会保留本地数据并阻止 Store 启动。
先恢复 PD 连通性或修正元数据，再重试启动；不要删除数据库、Raft 文件或重置 peer 来绕过失败。已有持久化 Raft 配置不会被 PD 的初始成员信息替换。

只有 PD 对持久化图分区明确返回 `NOT_FOUND` 时，才跳过该图分区的恢复，例如图在 Store 离线期间已被删除。
其本地数据和 Raft 文件仍保留，其他图可继续恢复；清理前先确认所有权及需要保留的数据。

副本迁移中重试同一成员变更时，会继续追赶已有 learner，并在追赶后提升为投票成员。每次追赶检查最多等待 600 秒，再返回 `TASK_CONTINUE`；
这不是整个迁移的截止时间。继续下一项节点操作前，应同时核对实际 voter/learner 列表、复制进度和最新心跳，参见 [PD 的 Store 退役流程](/cn/docs/quickstart/hugegraph/hugegraph-pd/)。

### 5.6 从 1.7 升级前的离线 GraphID 检查 {#graphid-upgrade-check}

部分 HugeGraph 1.7 的批量 `PUT`/`MERGE` 路径在尚无 GraphID 映射时曾用保留值 `0xFFFE` 写入业务 key。1.8 Store（包括 Raft 回放阶段）会为这些操作分配真实 GraphID，从而使既有 `0xFFFE` 行在新映射下不可见；一旦新映射持久化，仅将 Store JAR 回退到 1.7 无法撤销。仅含合法已分配 GraphID 的 1.7 库或新建空库无需转换。

首次在**已有 1.7 HStore 数据**上启动 1.8 前，按以下顺序完成离线检查：

1. **保留完整匹配备份**：先拦截流量、停写并禁用自动拉起，**在请求快照前保留完整的写入与删除历史证据（含已删除图与系统图）**（快照可能丢弃更早的日志证据），记录基线、路径与投票副本清单后**停止 Server 并确认退出**；在 1.7 PD 与全部 voter 健康时请求并核验每个 voter 的快照，再停止全部 Store 并确认所有 JVM 已退出，最后**停止 PD** 并确认退出后，再冷备份 PD、每个 Store（数据目录**与** Raft 日志/快照）、Server 配置和原始输入。完整停机前核验步骤详见 [HStore 配置与升级准备](/cn/docs/config/config-backend-hstore/)。**不要**为刷新快照重新启动已停止的源库，以免回放快照后的 `MERGE` 重复应用写入。
2. **从 1.8 Store 发行目录运行只读检查**：使用 Java 17，指向已停止 Store 的生效 1.7 配置与**按原始顺序排列**的绝对数据根目录（`hgstore-metadata` 位于首个根目录，不可在根目录间移动）：

   ```bash
   bin/hugegraph-store-check.sh --check \
     --config /srv/hugegraph-store-1.7/conf \
     --data-path /srv/store-data-a,/srv/store-data-b
   ```

   该工具不启动 Spring，也不会读取 Docker entrypoint 的 `SPRING_APPLICATION_JSON` 或环境变量覆盖（例如 Docker 的 `HG_STORE_DATA_PATH` 必须通过 `--data-path` 显式传入，`--config` 需指向包含生效 RocksDB 设置的本地文件）。Topling 部署须先准备并校验运行时，设置 `TOPLINGDB_ROCKSDB_PROVIDER=topling` 并保留 `rocksdb.provider=topling`。
3. **对每个 Store 逐一核对结果**：切勿对运行中的 Store 执行此命令。对照原始清单核对报告的元数据、数据库和快照数量。
{.steps}

| 检查结果 | 含义 | 下一步 |
| --- | --- | --- |
| 退出码 `0`（已检查数据 > 0） | 已检查的持久化数据库和最新快照中未发现保留前缀行或无效映射 | 保留备份并按正常发布流程升级；此检查不代表整个升级已通过验收 |
| 退出码 `0`（已检查数据库和快照均为 `0`） | **不是通过检查**：提供的根目录可能为空或有误 | 核对 `--data-path` 后重跑检查 |
| 退出码 `2`（含 `Legacy GraphID 0xFFFE`） | 报告的数据库/列族含不兼容历史行 | 禁止启动 1.8；按上游恢复路径处理（单归属未改动 1.7 源可评估离线暂存，混合前缀或历史不明时勿合并前缀） |
| 退出码 `2`（含 `Incomplete GraphID upgrade`） | 数据根目录存在离线暂存留下的 `INCOMPLETE` 标记 | 保留标记与原始数据，隔离全部输出并在新副本上重跑离线升级 |
| 退出码 `2`（其他映射/锁/配置/I/O 错误）或任何其他非零退出码 | 未能确认干净的持久化状态 | 排查并解决报错后重跑，禁止视为通过 |
{.wide .expand}

> [!DETAILS]- 锁文件、不完整目录与恢复边界
> - **缺少 `LOCK` 的检查点**：若完整检查点数据库含 `CURRENT` 但无 `LOCK`，离线只读检查会拒绝访问且不写入；须在确认 Store 已停止、禁止自动重启且保留完整备份后，手工创建空 `LOCK` 文件再重跑检查。
> - **不完整目录（`Incomplete RocksDB directory`）**：表示目录缺少常规 `CURRENT` 文件，须核对其是否为已废弃的清理残留；`hgstore-metadata` 若不完整必须从完整匹配备份恢复，切勿移走或伪造 `CURRENT`。
> - **快照与启动检查**：1.8 启动时会执行相同的 GraphID 扫描，接收的远端快照也会在安装前接受检查；`should_not_load` 标记仅跳过本地安装，不会阻止检查点传播至其他副本。
> - 完整恢复方案（含 `bin/upgrade-graph-id.sh` 同集群离线暂存条件及 HugeGraph Tools 逻辑导出/恢复边界）请参阅上游 [GraphID 升级指南](https://github.com/apache/hugegraph/blob/master/docs/graphid-upgrade.md)。

## 6 多节点部署示例

以下是一个三节点部署的配置示例：

### 6.1 三节点配置参考

- 3 PD 节点
  - raft 端口：8610, 8611, 8612
  - rpc 端口：8686, 8687, 8688
  - rest 端口：8620, 8621, 8622
- 3 Store 节点
  - raft 端口：8510, 8511, 8512
  - rpc 端口：8500, 8501, 8502
  - rest 端口：8520, 8521, 8522

### 6.2 Store 节点配置

三个 Store 节点各自的主要配置差异如下：

```yaml {tab="节点 A"}
grpc:
  port: 8500
raft:
  address: 127.0.0.1:8510
server:
  port: 8520
app:
  data-path: ./storage-a
```

```yaml {tab="节点 B"}
grpc:
  port: 8501
raft:
  address: 127.0.0.1:8511
server:
  port: 8521
app:
  data-path: ./storage-b
```

```yaml {tab="节点 C"}
grpc:
  port: 8502
raft:
  address: 127.0.0.1:8512
server:
  port: 8522
app:
  data-path: ./storage-c
```

所有 Store 节点都应指向同一 PD 集群，同时每个 PD 节点都应列出全部三个 Store 的 gRPC 地址：

```yaml {tab="Store 侧 (application.yml)"}
pdserver:
  address: 127.0.0.1:8686,127.0.0.1:8687,127.0.0.1:8688
```

```yaml {tab="PD 侧 (application.yml)"}
pd:
  initial-store-list: 127.0.0.1:8500,127.0.0.1:8501,127.0.0.1:8502
```

### 6.3 Docker 分布式集群配置

3 节点 Store 集群包含在 `docker/docker-compose-3pd-3store-3server.yml` 中。每个 Store 节点拥有独立的主机名和环境变量：

```yaml
# store0
HG_STORE_PD_ADDRESS: pd0:8686,pd1:8686,pd2:8686
HG_STORE_GRPC_HOST: store0
HG_STORE_GRPC_PORT: "8500"
HG_STORE_REST_PORT: "8520"
HG_STORE_RAFT_ADDRESS: store0:8510
HG_STORE_DATA_PATH: /hugegraph-store/storage

# store1
HG_STORE_GRPC_HOST: store1
HG_STORE_RAFT_ADDRESS: store1:8510

# store2
HG_STORE_GRPC_HOST: store2
HG_STORE_RAFT_ADDRESS: store2:8510
```

每个节点在内部网络 `hg-backend` 上使用容器端口 8500（gRPC）、8510（Raft）和 8520（REST）。该文件不发布 PD 和 Store 的宿主机端口，因此第 7 节的检查需要在容器内执行：Store 检查在 `store0` 中执行，7.2 节的 PD 查询在 `pd0` 中执行。例如，在 `docker/` 目录下运行：

```bash
docker compose -f docker-compose-3pd-3store-3server.yml exec -T store0 curl -fsS http://localhost:8520/v1/health && echo OK
```

PD 节点相应地设置 `HG_PD_INITIAL_STORE_LIST: store0:8500,store1:8500,store2:8500`。

Store 节点仅在所有 PD 节点通过健康检查后才会启动，其中 docker-compose 中的 healthcheck 实际访问的是 PD 的 REST 接口 `/v1/health`（也可以通过 Actuator 暴露的 `/actuator/health` 进行手动检查），并通过 `depends_on: condition: service_healthy` 强制执行依赖关系。

运行时日志可通过 `docker logs <container-name>`（如 `docker logs hg-store0`）直接查看，无需进入容器。

完整的部署指南请参阅 [docker/README.md](https://github.com/apache/hugegraph/blob/master/docker/README.md)。

## 7 验证 Store 服务

确认 Store 服务是否正常运行：

```bash
curl http://localhost:8520/actuator/health
```

如果返回 `{"status":"UP"}`，表示 Store 本地应用健康检查通过；它本身不证明已在 PD 注册为 `Up`。

`GET /v1/health` 是 Docker 镜像和 compose 文件使用的轻量检查接口，它返回 HTTP 200 且响应体为空，因此应使用 `curl -fsS` 并检查退出码，而不是检查输出内容：

```bash
curl -fsS http://localhost:8520/v1/health && echo OK
```

### 7.1 Store REST 接口

Store 节点在 `server.port` 上提供以下只读接口：

| 方法 | 路径 | 描述 |
|------|------|------|
| GET | `/v1/health` | 存活探测，HTTP 200 且响应体为空 |
| GET | `/actuator/health` | Spring Boot Actuator 健康检查，返回 `{"status":"UP"}` |
| GET | `/actuator/prometheus` | Prometheus 抓取接口 |
| GET | `/` | 节点概览，包含 `leaderCount` 和 `partitionCount` |
| GET | `/-/state` | 运维设置的节点状态标志，取值为 `STARTING`、`ONLINE`、`STOPPING`；此标志不表示 PD 注册状态 |
| GET | `/-/lifecycle` | 进程生命周期状态（1.8.0+ 提供） |
| GET | `/-/echo?name=<text>` | 回显检查 |
| GET | `/-/scan` | 当前扫描流的状态 |
| GET | `/v1/partitions` | 本节点上的所有 Raft 组及分区指标。加上 `?flags=accurate` 可获取精确的 key 数量，但更慢。 |
| GET | `/v1/partition/{id}` | 按分区 id 查询单个 Raft 组，包含角色、leader、peers 和已提交索引 |
| GET | `/metrics/system` | 主机 CPU 和内存指标 |
| GET | `/metrics/drive` | 数据路径所在磁盘的指标 |
| GET | `/metrics/raft` | JRaft 节点指标，需要 `raft.metrics: true` |
{.wide .expand}

`GET /-/lifecycle` 返回 JSON 格式的进程生命周期状态，形如 `{"status":0,"text":"STARTED"}`。其中 `text` 包含四种状态：
- `STARTING`：Spring 上下文或 gRPC 服务仍在启动中；
- `STARTED`：Spring 应用已就绪（ApplicationReadyEvent）且 gRPC 服务已启动运行；
- `STOPPING`：进程已进入关闭流程（ContextClosedEvent，优先级最高）；
- `UNAVAILABLE`：gRPC 服务已提前停止或已终止。

> [!WARNING]
> **进程生命周期不等于存储或集群就绪**：
> `STARTED` 仅代表本地 JVM 与 gRPC 进程状态，**不代表节点可对外提供数据读写服务**。它无法证明节点已成功向 PD 注册、数据分片已恢复完成或 Raft 副本已追平日志。
> - 在执行滚动重启或下线替换节点前，必须通过 PD 端点 `GET /v1/stores` 确认节点处于 `Up` 状态，并通过 `GET /v1/partitions` 确认本节点所有 Raft 分区状态健康，切勿仅凭 `STARTED` 作为滚动更新放行条件。
> - 1.8.0 之前的旧版本 Store 未提供此接口，调用将返回 HTTP 404；不能将 404 视为已启动或可替换状态。

主线发行目录的 Store 配置将 `management.endpoints.web.exposure.include` 设为 `"*"`，并启用 Prometheus；Actuator 端点没有 PD REST Basic 认证保护，请限制 Store REST 端口的网络可达范围。

节点还提供一批会修改状态或执行重负载操作的运维接口：`PUT /-/state`、`GET /-/cleaner`、`GET /v1/partition/dump/{id}`、
`GET /v1/partition/clean/{id}`、`POST /v1/compat?id=<partition>`、`POST /raft/options`，以及 `/fix/*` 和 `/test/*` 两组接口。
请仅在排查问题时使用，并且不要把 REST 端口暴露到不可信网络。

### 7.2 通过 PD 检查注册结果

也可以通过 PD API 查看集群中的 Store 节点状态：

```bash
curl -u "store:${HG_PD_AUTH_SECRET_KEY:?请先设置 PD 部署密钥}" \
  http://localhost:8620/v1/stores
```

对于当前主线源码构建包，PD REST 用户名必须是 `hg`、`store`、`hubble`、`vermeer` 之一，密码必须与 PD 的 `auth.secret-key` 相同；`HG_PD_AUTH_SECRET_KEY` 会同时配置 Compose 中的 PD 和 Server。`/v1/health`、`/v1/ready`、`/actuator/*` 和 `/v1/prom/targets/*` 不需要认证。1.7.0 发布标签的实现只校验用户名，不比较密码；不要把这一旧行为用于主线源码构建包。

如果 Store 配置成功，上述接口响应中应包含当前节点的状态信息，其中 `state` 为 `Up` 表示节点运行正常。如果节点长期停留在 `Pending`，通常是因为它没有出现在 PD 的 `pd.initial-store-list` 中。

下方示例仅展示 1 个 Store 节点的返回结果。如果 3 个节点都已正确配置并正在运行，则响应中的 `storeId` 列表应包含 3 个 ID，且 `stateCountMap.Up`、`numOfService` 和 `numOfNormalService` 都应为 `3`。

> [!DETAILS]- 展开单节点 Store 注册 JSON 响应示例
>
> ```json
> {
>   "message": "OK",
>   "data": {
>     "stores": [
>       {
>         "storeId": 8319292642220586694,
>         "address": "127.0.0.1:8500",
>         "raftAddress": "127.0.0.1:8510",
>         "version": "",
>         "state": "Up",
>         "deployPath": "/Users/{your_user_name}/hugegraph/hugegraph-store/apache-hugegraph-store-{version}/lib/hg-store-node-{version}.jar",
>         "dataPath": "./storage",
>         "startTimeStamp": 1754027127969,
>         "registedTimeStamp": 1754027127969,
>         "lastHeartBeat": 1754027909444,
>         "capacity": 494384795648,
>         "available": 346535829504,
>         "partitionCount": 0,
>         "graphSize": 0,
>         "keyCount": 0,
>         "leaderCount": 0,
>         "serviceName": "127.0.0.1:8500-store",
>         "serviceVersion": "",
>         "serviceCreatedTimeStamp": 1754027127000,
>         "partitions": []
>       }
>     ],
>     "stateCountMap": {
>       "Up": 1
>     },
>     "numOfService": 1,
>     "numOfNormalService": 1
>   },
>   "status": 0
> }
> ```

### 7.3 最小图读写验证

确认 Store 已在 PD 中显示为 `Up` 后，再启动配置为 HStore 后端、连接同一 PD 集群的 Server。Server 配置步骤见 [Server 快速上手](./hugegraph-server.md)。确认 `GET /versions` 可访问且默认图 `hugegraph` 已加载后，可以创建一个属性键、顶点标签和顶点，再读取该顶点：

```bash
SERVER_URL=http://localhost:8080
GRAPH_URL="$SERVER_URL/graphspaces/DEFAULT/graphs/hugegraph"

# 这些名称在当前图空间中必须唯一；已存在时换一组名称再执行
curl -fsS -X POST "$GRAPH_URL/schema/propertykeys" \
  -H 'Content-Type: application/json' \
  -d '{"name":"pd_store_demo_name","data_type":"TEXT","cardinality":"SINGLE","properties":[]}'

curl -fsS -X POST "$GRAPH_URL/schema/vertexlabels" \
  -H 'Content-Type: application/json' \
  -d '{"name":"pd_store_demo_vertex","id_strategy":"CUSTOMIZE_STRING","properties":["pd_store_demo_name"],"primary_keys":[],"nullable_keys":[]}'

curl -fsS -X POST "$GRAPH_URL/graph/vertices" \
  -H 'Content-Type: application/json' \
  -d '{"id":"pd-store-demo-1","label":"pd_store_demo_vertex","properties":{"pd_store_demo_name":"stored in HStore"}}'

curl -fsS "$GRAPH_URL/graph/vertices/%22pd-store-demo-1%22"
```

最后一个响应应包含顶点 ID `pd-store-demo-1` 和属性 `pd_store_demo_name`。若 Server 开启了认证，以上请求还需按其认证配置增加凭据。
