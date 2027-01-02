---
title: "HugeGraph Docker Compose 部署指南"
linkTitle: "Docker Compose 本地试用"
weight: 1
---

## 概述

> [!WARNING]
> **从 1.7 升级已有 HStore 数据前必读**：执行升级前务必先完成 [HStore GraphID 升级与恢复](/cn/docs/guides/hstore-graphid-upgrade/) 检查并做好冷备份。另外 `docker compose down` 后匿名卷不会自动重新挂载，改用显式卷前请先备份并迁移既有数据。

> [!NOTE]
> **适用范围**：Docker Compose 适合本地开发、临时体验与轻量多节点评估；生产环境分布式集群推荐直接使用 [Kubernetes / Helm 部署](/cn/docs/quickstart/hugegraph/hugegraph-helm/)。

## 前置条件

- Docker Engine 20.10+ 或 Docker Desktop 4.x+
- Docker Compose v2
- Mac 运行 3 节点集群时，建议分配至少 **12 GB** 内存（设置 → 资源 → 内存）。[其他平台根据实际情况调整]

> **已测试环境**：Linux（原生 Docker）和 macOS（Docker Desktop with ARM M4）

## Compose 文件

在 HugeGraph 主仓库 [`docker/`](https://github.com/apache/hugegraph/tree/master/docker) 目录下提供了四个 compose 文件：

| 文件 | 服务 | 适用场景 |
|------|------|----------|
| `docker-compose.yml` | 1 个 RocksDB Server + 1 个 Hubble | 默认的单机快速启动，推荐从这里开始 |
| `docker-compose-hstore.yml` | 1 PD + 1 Store + 1 Server + 1 Hubble | 分布式本地开发 |
| `docker-compose-3pd-3store-3server.yml` | 3 PD + 3 Store + 3 Server + 1 Hubble | HA 参考与评估 |
| `docker-compose.dev.yml` | （仅覆盖文件） | 最小 HStore 拓扑的源码构建覆盖，始终与 `docker-compose-hstore.yml` 一起使用 |

单机拓扑使用 `hugegraph/hugegraph:${HUGEGRAPH_VERSION:-latest}`；HStore 拓扑使用对应的 `hugegraph/pd`、`hugegraph/store` 和 `hugegraph/server` tag。Hubble 由 `${HUBBLE_IMAGE:-hugegraph/hubble:latest}` 单独选择。

> 注: 后续步骤皆为假设你本地**已拉取** `hugegraph` 主仓库代码 (至少是 docker 目录)

本页的 HStore 与 HA Compose 操作按当前主线文件编写，必须使用从同一主线源码构建的 PD、Store 和 Server 镜像；不要把这些 Compose 文件与 `1.7.0` 标签的 HStore 组件镜像混用。单机示例单独固定 `hugegraph/hugegraph:1.7.0` 镜像标签。

## 鉴权环境

以下 `.env` 模板对应当前主线 Compose。尖括号内容和 `replace-with-your-password` 都是占位，必须替换为真实值后才能载入或启动；可参考[主线 docker/README.md 的鉴权环境步骤](https://github.com/apache/hugegraph/blob/master/docker/README.md#create-the-authentication-environment)生成 `.env`，并先替换其中的管理员密码占位：

```bash
HUGEGRAPH_ADMIN_PASSWORD='replace-with-your-password'
HUGEGRAPH_AUTH_TOKEN_SECRET='<32 字节随机值，例如 openssl rand -hex 32>'
HG_PD_AUTH_SECRET_KEY='<24 字节随机值，例如 openssl rand -hex 24>'
```

在主线 HStore 和 HA 拓扑中，`HG_PD_AUTH_SECRET_KEY` 是 PD REST Basic 鉴权密码，所有 PD 节点、Server 和 Hubble 都必须使用同一个值。当前主线 PD Docker 镜像要求设置该密钥。Hubble 不会直接读取 `.env`，启动前还要用该值生成拓扑对应的本地配置文件，见下文。不要提交 `.env` 或生成的 `.local.properties`。

`HUGEGRAPH_ADMIN_PASSWORD` 非空时会以 `PASSWORD` 启用 Server 鉴权，Hubble 通过 Server API 自动识别该模式；该密码只在首次初始化内置 `admin` 账号。不设置或设为空值则关闭鉴权，这只适用于可信的本地环境。

当前主线 Compose 会把 `HUGEGRAPH_AUTH_TOKEN_SECRET` 传给 `HG_SERVER_AUTH_TOKEN_SECRET`。同一密钥可让主线多 Server 副本验证相同 token，并在容器重建后继续验证已签发 token；HA Compose 还要求显式提供该密钥。

`hugegraph/hugegraph:1.7.0` 单机镜像的 Docker 入口脚本只根据 `PASSWORD` 开启鉴权，不读取 `HG_SERVER_AUTH_TOKEN_SECRET`，因此不要把 `.env` 中该变量视为该镜像的固定 JWT 配置。若在 1.7.0 中需要固定 JWT secret，请在其认证图配置 `conf/graphs/hugegraph.properties` 中显式设置 `auth.token_secret`，并确保该配置随容器替换保留；认证图路径及密钥生成说明见[鉴权配置指南](/cn/docs/config/config-authentication/)。

之后修改 `HUGEGRAPH_ADMIN_PASSWORD` 不会轮换已有密码，请使用用户 API 修改。

> [!WARNING]
> **生产环境的组件访问控制**
>
> 生产环境必须按 [Server 认证与授权配置](/cn/docs/config/config-authentication/) 为图 API 启用 Server Auth，启用并维护 Server IP 白名单、按最小权限授权，并保留、限制读取 Server `audit-*.log`。PD 的 REST 凭据与 PD/Store 的 gRPC、Raft、REST 网络边界独立配置；Server Auth 不会保护这些端口。仅向集群节点和受信运维入口开放 PD/Store 端口。

## 单节点快速启动

本节固定使用 `hugegraph/hugegraph:1.7.0` 单机镜像标签；HStore/HA 示例使用当前主线构建镜像，不能照搬本节的版本号。

```bash
cd "$(git rev-parse --show-toplevel)/docker"
# 单机 RocksDB Server 镜像示例
HUGEGRAPH_VERSION=1.7.0 docker compose -f docker-compose.yml up -d --wait
```

验证：
```bash
curl -fsS http://localhost:8080/versions
curl -fsS http://localhost:8088/about        # Hubble
```

Hubble 默认只发布在宿主机回环地址（`127.0.0.1:8088`）。只有在 HTTPS 反向代理和可信网络管控之后才应设置 `HUBBLE_PUBLISH_HOST`。

## 最小 HStore 快速启动（当前主线镜像）

从 HugeGraph Server 主线仓库根目录构建 PD、Store 和 HStore Server 镜像：

```bash
cd "$(git rev-parse --show-toplevel)"
docker build -f hugegraph-pd/Dockerfile -t hugegraph/pd:local .
docker build -f hugegraph-store/Dockerfile -t hugegraph/store:local .
docker build -f hugegraph-server/Dockerfile-hstore -t hugegraph/server:local .
```

从仓库根目录执行以下命令进入 `docker/`，载入 `.env` 并生成最小拓扑所需的 Hubble 配置。缺少 `hstore.local.properties` 时，Compose 不会为只读 bind mount 自动创建有效配置；先生成文件再启动。若要使用上文已构建的 `local` 镜像，或通过开发覆盖文件从源码构建 `dev` 镜像，请选择对应标签页：

```bash {tab="使用 local 镜像"}
cd "$(git rev-parse --show-toplevel)/docker"
set -a; . ./.env; set +a
./set-hubble-pd-password.sh hstore
HUGEGRAPH_VERSION=local HUGEGRAPH_PULL_POLICY=never \
  docker compose -f docker-compose-hstore.yml up -d --wait
```
```bash {tab="源码构建（dev 覆盖层）"}
cd "$(git rev-parse --show-toplevel)/docker"
set -a; . ./.env; set +a
./set-hubble-pd-password.sh hstore
docker compose -f docker-compose-hstore.yml -f docker-compose.dev.yml up -d --build --wait
```

覆盖文件为本地构建生成 `dev` 标签的镜像，后续所有生命周期命令也须同时带上这两个文件；如果已按上文构建 `local` 标签镜像，则使用基础 Compose 文件和 `HUGEGRAPH_VERSION=local` 启动，不要同时混用两个版本标签。

验证：
```bash
set -a; . ./.env; set +a
curl -fsS http://localhost:8620/v1/health    # PD
curl -fsS http://localhost:8520/v1/health    # Store
curl -fsS http://localhost:8080/versions     # Server
curl -fsS http://localhost:8088/about        # Hubble
curl -fsS -u "hg:${HG_PD_AUTH_SECRET_KEY:?请先载入 .env}" \
  http://localhost:8620/v1/stores       # PD REST 认证后查看 Store 注册状态
```

## 3 节点集群快速启动（当前主线镜像）

HA Compose 文件不包含源码构建覆盖层。先按最小 HStore 一节从同一主线源码构建 `hugegraph/pd:local`、`hugegraph/store:local` 和 `hugegraph/server:local`，然后在 `docker/` 目录载入 `.env`，生成 HA Hubble 配置并启动：

```bash
cd "$(git rev-parse --show-toplevel)/docker"
set -a; . ./.env; set +a
./set-hubble-pd-password.sh hstore-ha
HUGEGRAPH_VERSION=local \
  docker compose -f docker-compose-3pd-3store-3server.yml up -d --wait
```

如果主机负载较高，Server 在默认的 120 秒内未就绪，可以在上述命令的 `HUGEGRAPH_VERSION=local` 前加上 `HG_SERVER_STARTUP_TIMEOUT_S=300`。
这样可将每个 Server 等待 REST 服务就绪的时间延长到 300 秒。后端初始化还需要额外时间。
保留 `--wait`，并检查各项服务的健康状态。

HA Hubble bind-mount `conf/hubble/hstore-ha.local.properties`；必须在启动前生成。该文件与最小 HStore 使用的 `hstore.local.properties` 分开生成，但两者从同一 `.env` 读取同一个 `HG_PD_AUTH_SECRET_KEY`。

默认内置的启动顺序：

1. PD 节点最先启动，且必须通过 `/v1/health` 健康检查
1. Store 节点在所有 PD 健康后再启动
1. Server 节点在所有 Store 和 PD 健康后最后启动
{.steps .td-steps-compact}

验证集群正常：PD 的 `/v1/health` 和 `/v1/ready` 是无需认证的探针；查询 Store 注册和分区数据属于受保护的 PD REST 管理接口，需用用户名 `hg` 和 `.env` 中的 `HG_PD_AUTH_SECRET_KEY` 进行 Basic 认证。

该拓扑中 PD 和 Store 只加入内部网络 `hg-backend`，不发布宿主机端口，因此需要在容器内检查 PD 和 Store。任一检查失败时，以下命令会立即停止、输出节点名称并返回错误：

```bash
(
  set -a; . ./.env; set +a
  ha() { docker compose -f docker-compose-3pd-3store-3server.yml "$@"; }
  fail() { echo "$1: check failed" >&2; exit 1; }
  curl -fsS http://localhost:8080/versions || fail server0        # Server
  for node in pd0 pd1 pd2; do
    ha exec -T "$node" curl -fsS http://localhost:8620/v1/ready || fail "$node"      # PD 就绪检查
    echo
  done
  for node in store0 store1 store2; do
    ha exec -T "$node" curl -fsS http://localhost:8520/v1/health || fail "$node"     # Store 健康检查
  done
  ha exec -T pd0 curl -fsS -u "hg:${HG_PD_AUTH_SECRET_KEY:?请先载入 .env}" \
    http://localhost:8620/v1/stores || fail "pd0 stores"          # 认证后查看已注册的 Store
  ha exec -T pd0 curl -fsS -u "hg:${HG_PD_AUTH_SECRET_KEY:?请先载入 .env}" \
    http://localhost:8620/v1/partitions || fail "pd0 partitions"  # 认证后查看分区分配
  curl -fsS http://localhost:8088/about || fail hubble            # Hubble
)
```

开启鉴权后，图列表接口应拒绝匿名请求并接受管理员：

```bash
set -a; . ./.env; set +a
curl -o /dev/null -w '%{http_code}\n' \
  http://localhost:8080/graphspaces/DEFAULT/graphs                      # 期望 401
curl -o /dev/null -w '%{http_code}\n' -u "admin:${HUGEGRAPH_ADMIN_PASSWORD}" \
  http://localhost:8080/graphspaces/DEFAULT/graphs                      # 期望 200
```

另外两个 Server 分别在 `8081` 和 `8082` 上提供服务。

新集群的每个分区保留 3 个副本。PD 在首次启动时保存副本数，因此用旧版文件创建的集群仍是每个分区 1 个副本。旧版文件还使用单个 `hg-net` 网络，并发布 PD 和 Store 端口。切换到当前文件的步骤见 [Update an existing HA deployment](https://github.com/apache/hugegraph/blob/master/docker/README.md#update-an-existing-ha-deployment)。

如果使用自行构建的镜像，请重新构建 PD、Store 和 Server 镜像（见最小 HStore 一节），不要拉取，并在执行 `up` 时保留 `HUGEGRAPH_VERSION=local`，否则 Compose 会使用 `latest` 镜像。如果主机需要更长的启动时间，也请保留 `HG_SERVER_STARTUP_TIMEOUT_S`：

```bash
cd "$(git rev-parse --show-toplevel)/docker"
docker compose -f docker-compose-3pd-3store-3server.yml down
# 更新源码，然后重新构建 hugegraph/pd:local、hugegraph/store:local 和 hugegraph/server:local
cd "$(git rev-parse --show-toplevel)/docker"
docker compose -f docker-compose-3pd-3store-3server.yml pull hubble
# 如果数据卷由以 root 运行的旧镜像写入，请在此时修改其属主（见上面链接的章节）
HG_SERVER_STARTUP_TIMEOUT_S=300 HUGEGRAPH_VERSION=local \
  docker compose -f docker-compose-3pd-3store-3server.yml up -d --wait
```

> [!DETAILS]- Store 镜像 jemalloc 预加载说明（1.8.0+）
>
> 自 HugeGraph 1.8.0 起，Store 镜像自带 Ubuntu 的 `libjemalloc2` 软件包。
> 如果 `LD_PRELOAD` 已包含 `libjemalloc`，Store 会沿用该设置。否则，入口脚本会在镜像自带的库可读时预加载它。
> 使用自带的库无需另外下载或挂载。仅将文件挂载到 `/hugegraph-store/bin` 无法覆盖预加载的库。
>
> 未包含该软件包的旧版 Store 镜像在内部网络中无法获取 jemalloc 时，仍可使用默认内存分配器启动。
> 如需使用镜像自带的库，请更新或重新构建 Store 镜像。

## 环境变量参考

以下 PD、Store、Server 和 Compose 变量表描述当前主线镜像入口及 Compose 文件，不是 `hugegraph/hugegraph:1.7.0` 单机镜像的环境变量契约。PD 和 Store 的入口脚本会把各自的变量拼成 `SPRING_APPLICATION_JSON`，并在启动时打印部分非敏感配置摘要；PD 密钥不会打印在该摘要中。`docker logs` 可用于核对日志列出的配置项，但不要以日志中未显示密钥来判断是否生效。Server 的入口脚本则直接改写 `conf/graphs/hugegraph.properties` 和 `conf/rest-server.properties` 中的键。

### PD 变量

| 变量 | 必填 | 默认值 | 映射配置 |
|------|------|--------|----------|
| `HG_PD_GRPC_HOST` | 是 | （无） | `grpc.host` |
| `HG_PD_RAFT_ADDRESS` | 是 | （无） | `raft.address` |
| `HG_PD_RAFT_PEERS_LIST` | 是 | （无） | `raft.peers-list` |
| `HG_PD_INITIAL_STORE_LIST` | 是 | （无） | `pd.initial-store-list` |
| `HG_PD_GRPC_PORT` | 否 | `8686` | `grpc.port` |
| `HG_PD_REST_PORT` | 否 | `8620` | `server.port` |
| `HG_PD_DATA_PATH` | 否 | `/hugegraph-pd/pd_data` | `pd.data-path` |
| `HG_PD_INITIAL_STORE_COUNT` | 否 | `1` | `pd.initial-store-count` |
| `HG_PD_AUTH_SECRET_KEY` | 是（当前主线 Docker） | 无 | `auth.secret-key`；PD REST Basic 密码，也供 Server 与 Hubble 使用 |
{.td-table--wide}

> **已弃用的别名**：`GRPC_HOST` → `HG_PD_GRPC_HOST`、`RAFT_ADDRESS` → `HG_PD_RAFT_ADDRESS`、`RAFT_PEERS` → `HG_PD_RAFT_PEERS_LIST`、`PD_INITIAL_STORE_LIST` → `HG_PD_INITIAL_STORE_LIST`。只有当新名称未设置时才会把旧名称映射过去，并打印一条警告日志。任一必填变量缺失时，入口脚本以退出码 2 退出。

### Store 变量

| 变量 | 必填 | 默认值 | 映射配置 |
|------|------|--------|----------|
| `HG_STORE_PD_ADDRESS` | 是 | （无） | `pdserver.address` |
| `HG_STORE_GRPC_HOST` | 是 | （无） | `grpc.host` |
| `HG_STORE_RAFT_ADDRESS` | 是 | （无） | `raft.address` |
| `HG_STORE_GRPC_PORT` | 否 | `8500` | `grpc.port` |
| `HG_STORE_REST_PORT` | 否 | `8520` | `server.port` |
| `HG_STORE_DATA_PATH` | 否 | `/hugegraph-store/storage` | `app.data-path` |
| `HG_STORE_ROCKSDB_TOTAL_MEMORY_SIZE` | 否 | 无 | `rocksdb.total_memory_size`，`auto` 或字节数 |
{.td-table--wide}

> **已弃用的别名**：`PD_ADDRESS` → `HG_STORE_PD_ADDRESS`、`GRPC_HOST` → `HG_STORE_GRPC_HOST`、`RAFT_ADDRESS` → `HG_STORE_RAFT_ADDRESS`

RocksDB 缓存使用堆外内存。未设置 `HG_STORE_ROCKSDB_TOTAL_MEMORY_SIZE` 时，系统将优先根据容器内存限制（cgroup）自动计算；未配置容器限制时则按宿主机内存推导。
由于默认 Docker Compose 未限制容器内存，各 Store 均会以宿主机整机容量估算；若单机部署多个 Store，建议显式配置容器内存限制，或直接为该变量指定字节数。

此外，Store 启动脚本默认会根据系统空闲内存分配 JVM 堆与直接内存（上限各 2 GiB）。建议结合容器规格，通过 `JAVA_OPTS` 显式约束 JVM 内存（例如容器为 4 GiB 时配置 `JAVA_OPTS="-Xmx1g -XX:MaxDirectMemorySize=512m"`）。详细推导公式见 [HStore 配置参考](/cn/docs/quickstart/hugegraph/hugegraph-hstore/#rocksdb-memory-budget)。

### Server 变量

与 PD、Store 不同，Server 入口脚本没有必填变量：只有实际设置了的变量才会被写入配置文件。但分布式部署至少需要 `HG_SERVER_BACKEND` 和 `HG_SERVER_PD_PEERS`。

| 变量 | 默认值 | 映射配置 |
|------|--------|----------|
| `HG_SERVER_BACKEND` | 模板取值（`rocksdb`，在 `hugegraph/server` 镜像中为 `hstore`） | `conf/graphs/hugegraph.properties` 中的 `backend` |
| `HG_SERVER_PD_PEERS` | （无） | `hugegraph.properties` 和 `rest-server.properties` 中的 `pd.peers` |
| `HG_SERVER_USE_PD` | `false` | `rest-server.properties` 中的 `usePD` |
| `HG_SERVER_CLUSTER` | `hg-test` | `rest-server.properties` 中的 `cluster` |
| `HG_SERVER_REST_URL` | `http://0.0.0.0:8080`（镜像中已设置） | `restserver.url` |
| `HG_SERVER_URLS_TO_PD` | `http://0.0.0.0:8080` | `server.urls_to_pd`：本 Server 注册到 PD 的地址列表（逗号分隔），代替 `restserver.url`；仅在 `server.deploy_in_k8s` 为 `true` 时生效；每个地址都要自带 `http://` 前缀，系统只会给第一个地址补上；其中的空白字符会被去除 |
| `HG_SERVER_DEPLOY_IN_K8S` | `false` | `rest-server.properties` 中的 `server.deploy_in_k8s` |
| `HG_SERVER_MIN_FREE_MEMORY` | `64`（MB） | `restserver.min_free_memory` |
| `HG_SERVER_INIT_STORE_ENABLED` | `true` | `init_store.enabled`；元数据由存储侧管理的 PD/HStore 部署应设为 `false` |
| `HG_SERVER_AUTH_TOKEN_SECRET` | 设置了 `PASSWORD` 时自动生成 | 两个配置文件中的 `auth.token_secret`，至少 32 字节 |
| `HG_SERVER_REQUIRE_AUTH_TOKEN_SECRET` | `false` | 为 `true` 时，只设置 `PASSWORD` 而未设置 `HG_SERVER_AUTH_TOKEN_SECRET` 则拒绝启动 |
| `PASSWORD` | （无） | `auth.admin_pa`，并执行 `bin/enable-auth.sh` 开启鉴权模式 |
| `PRELOAD` | （无） | 为 `true` 时从 `scripts/example.groovy` 预加载示例图 |
| `JAVA_OPTS` | 镜像中已设置 | 传给 `bin/start-hugegraph.sh -j` |
| `HG_SERVER_STARTUP_TIMEOUT_S` | `120`（秒） | 传给 `bin/start-hugegraph.sh -t`，允许范围为 `1`–`86400`；详见下文的 Server 启动等待超时 |
| `STORE_REST` | `store:8520` | `wait-partition.sh` 轮询的 Store REST 地址，仅 hstore 后端使用 |
| `HG_SERVER_PD_REST_ENDPOINT` | 由 `pd.peers` 把 `:8686` 改写为 `:8620` 得到 | `wait-storage.sh` 轮询的 PD REST 地址 |
| `PD_AUTH_USER` | `store` | `wait-storage.sh` 访问 PD REST API 的 Basic 用户名 |
| `PD_AUTH_PASSWORD` | 空 | PD REST Basic 密码；启用 PD REST 鉴权时须与 `HG_PD_AUTH_SECRET_KEY` 相同 |
| `WAIT_PARTITION_TIMEOUT_S` | `120` | 分区轮询超时；包含下文修复的构建还会限制最终诊断 |
{.td-table--wide}

> [!WARNING]
> **从旧镜像升级时保留并核查管理员账号**：旧镜像在初始化程序继承 C locale 时，可能错误初始化 Unicode 管理员密码；升级或再次设置 `PASSWORD` 不会修复已有账号存储。若已无可用管理员身份，请先保留现有数据并安排账号恢复，再执行升级。

> [!DETAILS]- 认证密钥、分区轮询与初始化细节
>
> **鉴权密钥与 Unicode 密码：** 包含鉴权属性修复的 master 镜像会保留显式签名密钥中的空格、反斜杠和 Unicode，各 Server 副本应使用同一密钥。
> 如果旧镜像曾错误读取这类密钥，升级时应重新显式提供原本想使用的 `HG_SERVER_AUTH_TOKEN_SECRET`；仅复用旧配置仍会保留错误读取后的密钥。
> 若实际生效的密钥改变，须重新登录获取 token。上文所述 1.7.0 镜像限制仍适用。
>
> 若已能登录管理员，可通过[用户 API](/cn/docs/clients/restful-api/auth/)修改密码。
>
> **已弃用的别名：** `BACKEND` → `HG_SERVER_BACKEND`、`PD_PEERS` → `HG_SERVER_PD_PEERS`。
>
> **`wait-storage.sh` 与 `wait-partition.sh`：** `wait-storage.sh` 最多等待 300 秒直到出现状态为 `Up` 的 Store，该时长写死在脚本中，无法通过环境变量调整。
> 在当前 master Server 构建中，HStore 启动时，分区轮询和最终 `/v1/partitions` 诊断分别使用独立的 `WAIT_PARTITION_TIMEOUT_S` 预算（旧构建仅限制轮询时间，最终诊断请求没有超时）。
> 使用默认配置时，最终响应停滞会在 120 秒后超时；设为 `0` 会禁用 GNU timeout 的时限。
> 入口脚本在等待 Java 进程前会先等待 `wait-partition.sh`：若 Java 进程在分区轮询阶段提前退出，轮询仍可能消耗完整超时预算后入口脚本才感知到退出；
> 若轮询成功，后续的最终诊断也可能再次消耗完整的超时预算。信号触发的关闭仍可正常中断检查。
>
> **布尔取值与 `init_complete`：** `HG_SERVER_INIT_STORE_ENABLED` 和 `HG_SERVER_DEPLOY_IN_K8S` 只接受 `HugeConfig` 能识别的写法（忽略大小写）：`y`、`t`、`yes`、`on`、`true`、`n`、`f`、`no`、`off`、`false`。其他取值（包括 `0` 和 `1`）都会让入口脚本终止。
> 入口脚本在初始化成功后写入 `docker/init_complete`，后续启动会跳过重新初始化，但仍会再执行一次 `bin/init-store.sh`，以便关闭状态下每次启动都重新校验配置。

### Compose 变量

以下变量由 Compose 文件读取，而非入口脚本：

| 变量 | 默认值 | 用途 |
|------|--------|------|
| `HUGEGRAPH_VERSION` | `latest` | Server、PD 和 Store 的镜像 tag |
| `HUGEGRAPH_PULL_POLICY` | `missing` | 仅在 `docker-compose.yml` 和 `docker-compose-hstore.yml` 中控制 Server、PD 和 Store 的 `pull_policy`（使用 `never` 可保留本地构建的镜像）；HA 文件 `docker-compose-3pd-3store-3server.yml` 对三类服务硬编码为 `pull_policy: missing`，不受此变量控制 |
| `HUBBLE_IMAGE` | `hugegraph/hubble:latest` | Hubble 镜像，与 `HUGEGRAPH_VERSION` 独立选择 |
| `HUBBLE_PULL_POLICY` | `missing` | Hubble 镜像的 `pull_policy` |
| `HUBBLE_PUBLISH_HOST` | `127.0.0.1` | Hubble `8088` 端口发布到的宿主机网卡 |
| `HUGEGRAPH_ADMIN_PASSWORD` | （无） | 以 `PASSWORD` 传给 Server |
| `HUGEGRAPH_AUTH_TOKEN_SECRET` | （无） | 当前主线 Compose 以 `HG_SERVER_AUTH_TOKEN_SECRET` 传给 Server；1.7.0 镜像不读取该变量 |
| `HG_PD_AUTH_SECRET_KEY` | （无） | HStore 拓扑 PD REST Basic 密码；由 Compose 传给 PD 和 Server，并用于生成 Hubble 本地配置 |
{.td-table--wide}

## 端口参考

3 节点集群发布的端口：

| 服务 | 宿主机端口 | 容器端口 | 用途 |
|------|-----------|----------|------|
| server0 | 8080 | 8080 | Graph API |
| server1 | 8081 | 8080 | Graph API |
| server2 | 8082 | 8080 | Graph API |
| hubble | 8088 | 8088 | Hubble 界面，默认绑定 `127.0.0.1` |

该拓扑中的 PD 和 Store 不发布宿主机端口。在内部网络 `hg-backend` 上，每个 PD 节点使用 `8620`（REST API）和 `8686`（gRPC），每个 Store 节点使用 `8500`（gRPC）、`8510`（Raft）和 `8520`（REST API）。

单机拓扑只发布 `8080` 和 `8088`；最小 HStore 拓扑发布 `8620`（PD REST）、`8520`（Store REST）、`8080` 和 `8088`。PD Raft 使用网络内的 `8610`，所有拓扑都不对外发布。

## 故障排查

1. **容器 OOM 退出（exit code 137）**：将 Docker Desktop 内存增加到 12 GB 以上 (或调整被 kill 的启动 jvm 内存设置)

2. **Raft 选举超时**：检查所有 PD 节点的 `HG_PD_RAFT_PEERS_LIST` 是否一致。验证连通性：`docker exec hg-pd0 ping pd1`

3. **分区分配未完成**：在 `docker/` 目录先载入 `.env`，再用 PD REST Basic 认证检查 Store：

   ```bash
   set -a; . ./.env; set +a
   docker compose -f docker-compose-3pd-3store-3server.yml exec -T pd0 \
     curl -fsS -u "hg:${HG_PD_AUTH_SECRET_KEY:?请先载入 .env}" http://localhost:8620/v1/stores
   ```

   3 个 Store 都显示 `"state":"Up"` 后，PD 才能为集群完成分区分配。

4. **连接被拒**：确保 `HG_*` 环境变量使用容器主机名（`pd0`、`store0`），而非 `127.0.0.1`

5. **数据在意料之外地保留了下来**：`docker compose down` 会保留命名卷。要同时删除该拓扑的数据，请使用 `docker compose down -v`

6. **升级到 master 构建的镜像后出现 `Permission denied`**：基于当前 master 构建的 PD、Store 和 Server 镜像默认以非 root 用户 `hugegraph`（Dockerfile 构建参数默认值 UID/GID `10001`，可在构建时覆盖）运行。
   旧镜像以 root 运行，写入的卷仍归 root 所有。先执行 `docker compose down`（不要用 `down -v`），对每个数据卷执行一次属主变更，再重新启动：

   ```bash
   docker run --rm -u 0 --entrypoint chown -v <volume>:/data <new-image> -R 10001:10001 /data
   ```

   不要对运行中的容器直接执行 `up -d` 升级：Compose 会重新挂载保存旧镜像应用目录（归 root 所有）的匿名卷。请先执行 `down`，或使用 `up -d --renew-anon-volumes`。
   作为 bind mount 的宿主机目录必须对 UID `10001` 可写；旧镜像写入过的目录需要执行 `sudo chown -R 10001:10001 <dir>`，因为其中的文件仍归 root 所有。在 Kubernetes 上，Pod 安全上下文需要 `fsGroup: 10001`，Helm Chart 已为 PD 和 Store 设置，参见
   [Helm 升级和验证](/cn/docs/quickstart/hugegraph/hugegraph-helm/#5-升级和验证)。

**先从容器外查看日志。** 使用 `docker logs <container-name>`，例如 `docker logs hg-pd0`。
当前源码构建的 PD、Store 和两个 Server 镜像均设置 `STDOUT_MODE=true`，服务日志输出到 stdout。
部分 Server 诊断仍需查文件：

| 输出 | 查看位置 |
| --- | --- |
| 服务日志；Hadoop、ZooKeeper、SOFA、Netty、Commons 的 WARN 及以上日志 | 容器 stdout |
| Hadoop、Netty、Commons 的 INFO；审计日志、慢查询日志 | Server 日志文件 |
| Server 文件日志、JVM 崩溃日志和堆转储 | `/hugegraph-server/logs` |
{.wide .expand}

ZooKeeper 和 SOFA 不输出 WARN 以下的日志。转储命名、覆盖参数和安全清理方法见
[Server 启动诊断](/cn/docs/quickstart/hugegraph/hugegraph-server/#515-启动脚本的参数)。

**Docker 中优先使用具名卷。** 两个 Server 镜像都声明 `VOLUME /hugegraph-server`。
重启或 Compose 重建会保留对应卷；但 `docker compose down` 会留下匿名卷，后续 `up` 不会重新挂载它。
使用具名卷或绑定挂载，避免诊断文件留在难以找到的卷中。

要删除旧匿名卷，先在 `down` 前用 `docker inspect` 记下卷名，再用 `docker volume rm <name>` 删除该卷。
后续执行的 `down -v` 无法识别已经脱离容器的旧卷。

> [!DETAILS]- Kubernetes 日志卷、堆转储与探针清理
>
> **为每个 Kubernetes Pod 准备日志位置。** 在 `/hugegraph-server/logs` 挂载 `emptyDir` 或 PVC；当前 Helm Chart 不会自动添加日志卷。
> 日志文件名固定，因此每个 Pod 应使用独立卷，或在共享卷中使用各自的目录。
>
> 共享目录可用 `subPathExpr: $(POD_NAME)`，同时通过 Downward API 的 `metadata.name` 传入 `POD_NAME`；Chart 没有自动配置这两项。
> 跨节点共享还要求存储支持多节点读写，通常为 `ReadWriteMany`。
> `ReadWriteOnce` 只允许一个节点读写挂载，否则应给每个 Pod 单独的 PVC。
>
> **为转储预留空间和写入时间。** 一份堆转储可能和 JVM 堆一样大，反复失败还会留下多个启动目录。
> 卷容量应覆盖需要保留的转储，并满足 `ephemeral-storage` 和 `emptyDir.sizeLimit` 限制，不要使用内存型 `emptyDir`。
> Pod 被驱逐时，`emptyDir` 中的诊断文件也会丢失。存活探针和终止宽限时间应足够写完转储，否则可能只留下不完整文件。
>
> 要对 Server 及其子 JVM 关闭转储，在容器内设置 `JAVA_TOOL_OPTIONS=-XX:-HeapDumpOnOutOfMemoryError`：
> 可使用 `docker run -e`、Compose `environment:` 或 Kubernetes `env`。
> 仅在宿主机 shell 导出不会生效，自带 Compose 也不会自动转发它；这种方式会保留镜像默认的 `JAVA_OPTS`。
> 把开关放进 `JAVA_OPTS` 则只影响 Server，并替换其默认值，因此必须保留需要的容器内存参数。
>
> 存活探针失败后，约经过 `(failureThreshold - 1) × periodSeconds + timeoutSeconds` 即可能触发重启，
> kubelet 最多再等待 `terminationGracePeriodSeconds` 就会终止进程。请让这些时间足够写完转储。
>
> 启动脚本不会删除 `heapdump_*` 目录，因为子 JVM 可能在 Server 退出后继续使用它。
> 只有该次启动的所有 JVM 退出后才能清理旧目录，不要删除运行中 Server 最新的目录。

> [!NOTE]
> **版本范围**：上文描述的是基于当前 master 构建的镜像。1.7.0 及更早的镜像都没有设置 `STDOUT_MODE`，包括上文使用的单机镜像 `hugegraph/hugegraph:1.7.0`：`docker logs`
> 只能看到入口脚本的输出，服务日志仍在容器内的 `logs/` 中（Server 为 `logs/hugegraph-server.log`）。

## 容器监控与健康检查

> **版本说明**：本节描述当前主线 Docker 镜像的行为，**不包含在 `1.7.0` 镜像中**。可使用上文从主线构建并标记为 `local` 的镜像，或包含这些改动的 `latest` 镜像。

### 进程监控模型

此前，三个 Docker 入口脚本均以 `tail -f /dev/null` 结尾，即使 Java 进程崩溃，容器仍会保持运行状态。由于容器从未退出，Docker 的 `restart: unless-stopped` 策略也不会触发。

现在，入口脚本直接监控 Java 进程：

- **PD 和 Store 容器**：入口脚本向启动脚本传入 `-d false` 参数，启动脚本通过 `exec` 直接替换为 Java 进程。容器进程即为 Java 进程，当 Java 退出（崩溃或正常关闭）时，容器立即退出，Docker 的重启策略随即触发。
- **Server 容器**：入口脚本持有前台 launcher 并等待 Java。服务就绪后保留 Java 的实际退出码，包括 `0`、`42` 和 `SIGKILL` 对应的 `137`。
  `SIGTERM` 和 `SIGINT` 请求协作关闭、回收持有的就绪/分区检查进程，并在关闭后分别返回 `143` 和 `130`。
- 所有镜像中的 PID 1 均为 `dumb-init`，负责将 Docker 信号转发给入口脚本进程。

### Server 启动等待超时

`HG_SERVER_STARTUP_TIMEOUT_S` 设置 Docker 入口脚本等待 REST 就绪的期限，未设置时默认 **120 秒**。取值必须是不带前导零的十进制整数，范围为 **1–86400 秒**。空字符串、`0`、负数、小数和超出范围的值都会使入口脚本记录错误并以退出码 `1` 退出。

入口脚本也通过 `bin/start-hugegraph.sh -t` 传入该值；前台 launcher 本身等待 Java，不轮询 REST。
启动期限失败、或 Java 在就绪前以 `0` 退出时，入口脚本返回 `1`；提前以非零码退出则保留该退出码。
此时长不包括此前的存储初始化或等待后端就绪的时间。关闭时可以中断就绪和分区检查；启动期限失败会请求终止 Java 并返回，不增加无限等待。
未响应终止请求的 Java 进程仍依靠容器终止完成最终清理。

例如，在 HugeGraph 仓库的 `docker/` 目录下，将单机 Server 的启动等待时间增加到 300 秒（Compose 文件会将该变量传入容器）：

```bash
HG_SERVER_STARTUP_TIMEOUT_S=300 HUGEGRAPH_VERSION=latest \
  docker compose -f docker-compose.yml up -d --wait
```

该设置与 Docker 健康检查的 `start_period`、`interval`、`timeout` 和 `retries` 相互独立。健康检查参数决定何时将容器标记为 `unhealthy`；仅增加健康检查的等待时间，不会延长 Server 启动脚本的等待期限。调整此变量也不会自动修改健康检查参数，启动较慢时应分别检查这两组设置。

### 健康检查端点

所有四个 Docker 镜像现已内置 `HEALTHCHECK` 指令。`docker ps` 将显示真实的健康状态。在 90 秒的启动期内，检查失败不计入统计；此后，连续三次失败将把容器标记为 `unhealthy`。

| 镜像 | 健康检查端点 | 端口 | 参数 |
|------|-------------|------|------|
| `hugegraph/hugegraph`（单机 RocksDB Server） | `GET /versions` | 8080 | `--interval=15s --timeout=10s --start-period=90s --retries=3` |
| `hugegraph/server`（HStore Server） | `GET /versions` | 8080 | 同上 |
| `hugegraph/pd` | `GET /v1/health` | 8620 | 同上 |
| `hugegraph/store` | `GET /v1/health` | 8520 | 同上 |

Compose 文件在此之上还定义了自己的健康检查，因此 `--wait` 和 `depends_on: condition: service_healthy` 不依赖镜像内置的检查。不同服务与拓扑的 `start_period` 各不相同：最小 HStore 的 PD 为 `30s`，单机 Server、最小 HStore 的 Store/Server 以及 HA 的 Server 为 `60s`，HA 的 PD 和 Store 为 `120s`（长于镜像内置的 `90s`），并配有更多重试次数。

> [!NOTE]
> `start-hugegraph.sh` 中的 `-m true` 标志（基于 cron 的监控）仅适用于虚拟机/裸机部署，Docker 镜像中未安装也不使用该功能。Docker 用户应依赖内置的 `HEALTHCHECK` 和 Docker 重启策略。
