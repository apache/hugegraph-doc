---
title: "使用 SeaTunnel 备份与恢复 HugeGraph"
linkTitle: "SeaTunnel 备份与恢复"
weight: 6
search_keywords: [HugeGraph 备份, HugeGraph 恢复, SeaTunnel 备份, 图导出, 图导入, Helm 备份, HStore 备份]
---

本文介绍如何借助 `hugegraph-helm` 内置的可选 SeaTunnel 引擎，将整张 HugeGraph 图导出为 JSON 文件，再恢复到一个新建的空图中。

![使用 SeaTunnel 将 HugeGraph 源图按标签导出为 JSON 文件，归档至集群外后，按顺序恢复到空图并完成校验](/images/helm-seatunnel-backup-cn.png)

> [!NOTE]
> **适用范围与备份边界**
> - **适用形态**：单机 RocksDB 和分布式 HStore 部署均通过 Server REST API 进行读写，导出与恢复主流程一致（新建空图请求体按后端区分，见第 4.1 节）。
> - **备份性质**：本文属于逻辑备份，仅保存图中的 Schema、顶点与边数据；不包含 PD 元数据、Raft 成员信息、Store 持久卷及部署配置。卷级灾难恢复与各组件的故障边界，请参阅 [Kubernetes 运维](./hugegraph-helm-operations.md#7-disaster-recovery)。
> - **运维职责**：Helm Chart 仅负责部署常驻的 SeaTunnel 引擎服务，不自动创建备份定时任务（CronJob）或备份存储卷。定时调度、保留策略以及将备份归档到集群外存储，需由用户自行配置与管理。
> - **命令约定**：下文默认 Release 名与命名空间均为 `hugegraph`。第 4.1 节用到的 [copy-schema.py](https://github.com/apache/hugegraph/blob/master/helm/hugegraph/examples/seatunnel/clone/copy-schema.py) 位于 `apache/hugegraph` 源码仓的 `helm/hugegraph/examples/seatunnel/clone/` 目录；若使用 `helm pull --untar` 解压的 Chart 包，请将路径前缀 `helm/hugegraph/` 替换为 `hugegraph-helm/`。

## 1 准备 SeaTunnel 引擎 {#1-prepare-the-engine}

请先在 Release 中启用 SeaTunnel 引擎。按照 [Helm 部署文档第 6 节](./hugegraph-helm.md#6-start-seatunnel) 开启单机或集群模式，再确认引擎 Pod 与 Service 已就绪：

```bash
kubectl -n hugegraph get pods -l app.kubernetes.io/component=seatunnel
kubectl -n hugegraph get svc hugegraph-seatunnel
```

执行作业前，请了解以下两项运行特性：

- **提交方式**：下文所有作业均在 SeaTunnel Pod 内运行 `/opt/seatunnel/bin/seatunnel.sh --master cluster`，将任务提交给常驻的 Zeta 引擎执行。
- **凭据注入**：Chart 已自动向引擎环境注入同一 Release 的 `HG_HOST`、`HG_PORT`、`HG_PROTOCOL`、`HG_USERNAME` 和 `HG_PASSWORD`。导出作业通过 `${HG_HOST}` 等占位符引用这些变量，不会在配置文件中写入明文密码。

> [!WARNING]
> **SeaTunnel 容器内的导出文件是非持久的。**
> 集群模式下，作业可能被调度到任意一个 SeaTunnel Pod 执行，导出文件会直接写入该容器的本地文件系统。由于 Chart 默认没有为 SeaTunnel 挂载持久卷（PVC），一旦 Pod 重建，容器内的文件就会丢失。导出完成后，必须立即将文件从所有 SeaTunnel Pod 复制到集群外。

## 2 导出图数据 {#2-export-a-graph}

SeaTunnel 的 HugeGraph Sink 会将作业中声明的所有 `mappings` 依次应用到每一条输入记录。如果把多个标签混在同一个作业中，恢复时某个标签的数据会被其他标签的映射规则处理，导致端点标签不匹配而失败。

为了保证导出与恢复一一对应，必须按标签拆分作业。如果一张图有 *v* 个顶点标签和 *e* 个边标签，就需要准备 *v + e* 份导出配置，恢复阶段也需要相同数量的恢复配置。

### 2.1 准备连接并保存 Schema {#2-1-save-schema}

如果 Server 仅在集群内部可访问，请先在独立终端中将本地端口转发到**单个 Server Pod**（第 4 节复制 Schema 时同样要求直连单个实例）：

```bash
SERVER_POD=$(kubectl -n hugegraph get pod -l app.kubernetes.io/component=server \
  -o jsonpath='{.items[0].metadata.name}')
kubectl -n hugegraph port-forward "pod/$SERVER_POD" 8082:8080
```

在当前终端设置访问地址与认证凭据，为本次备份创建独立目录（避免与历史备份混淆），并将源图的完整 Schema 原子写入 `schema.json`：

```bash
export HG_URL=http://127.0.0.1:8082
export HG_USERNAME=<user>
export HG_PASSWORD=<password>
BACKUP_DIR=$(mktemp -d ./graph_a-backup.XXXXXXXX) &&
  EXPORT_JOBS=$(mktemp -d ./graph_a-export.XXXXXXXX) &&
  EXPORT_STAGE="/tmp/${EXPORT_JOBS##*/}" &&
curl -fsS -u "$HG_USERNAME:$HG_PASSWORD" \
  "$HG_URL/graphspaces/DEFAULT/graphs/graph_a/schema" > "$BACKUP_DIR/schema.json.tmp" && \
  mv "$BACKUP_DIR/schema.json.tmp" "$BACKUP_DIR/schema.json"
```

先写入 `.tmp` 再 `mv`，可确保请求失败时不会截断已有的 `schema.json`。`schema.json` 包含源图的全部属性键、顶点标签、边标签与索引定义，即使后续源图下线或 Schema 发生变更，也可以依据这份文件重建备份时刻的完整 Schema。

### 2.2 编写分标签导出作业 {#2-2-write-export-jobs}

按源图中的标签清单，为每个顶点标签和边标签在 `$EXPORT_JOBS` 目录下分别创建一份 `.conf` 文件。下面以顶点标签 `person` 与边标签 `knows` 为例：

```groovy {tab="顶点导出 (vertices_person.conf)"}
env { job.mode = BATCH, parallelism = 1 }
source {
  HugeGraph {
    host = ${HG_HOST}
    port = ${HG_PORT}
    protocol = ${HG_PROTOCOL}
    graph_space = "DEFAULT"
    graph_name = "graph_a"
    username = ${HG_USERNAME}
    password = ${HG_PASSWORD}
    label = "person"
    label_type = VERTEX
    page_size = 1000
    time_zone = UTC
  }
}
sink {
  LocalFile {
    path = "__STAGE__/vertices/person"
    file_format_type = "json"
    single_file_mode = true
    have_partition = false
  }
}
```

```groovy {tab="边导出 (edges_knows.conf)"}
env { job.mode = BATCH, parallelism = 1 }
source {
  HugeGraph {
    host = ${HG_HOST}
    port = ${HG_PORT}
    protocol = ${HG_PROTOCOL}
    graph_space = "DEFAULT"
    graph_name = "graph_a"
    username = ${HG_USERNAME}
    password = ${HG_PASSWORD}
    label = "knows"
    label_type = EDGE
    page_size = 1000
    time_zone = UTC
  }
}
sink {
  LocalFile {
    path = "__STAGE__/edges/knows"
    file_format_type = "json"
    single_file_mode = true
    have_partition = false
  }
}
```

配置导出作业时请注意以下三点：

- **容器内输出路径**：`LocalFile.path` 指定的是 SeaTunnel 容器内的路径，在引擎 Pod 中必须可写。建议统一按 `<backup-dir>/vertices/<label>` 与 `<backup-dir>/edges/<label>` 组织目录。
- **保留列自动写出**：HugeGraph Source 会自动输出保留列（顶点包含 `~id`、`~label`，边还包含 `~source_id`、`~source_label`、`~target_id`、`~target_label`），无需在 Source 中手动声明 `schema.fields`。
- **多标签批量生成**：如果图中包含大量标签，可以直接解析上一步保存的 `$BACKUP_DIR/schema.json` 中的 `vertexlabels` 和 `edgelabels` 列表，按上述模板批量生成对应的 `.conf` 文件。

> [!WARNING]
> **请保持 `single_file_mode = true` 与默认文件名。**
> 如果同时设置 `is_enable_transaction = false` 并自定义 `file_name_expression`，SeaTunnel 会关闭暂存文件机制。一旦作业中途中断，磁盘上会残留写入不完整的截断文件，且从文件名上无法识别该文件已经损坏。

### 2.3 执行导出作业 {#2-3-run-export-jobs}

开始导出前，请暂停对源图的写入操作。每个导出作业均按 `page_size` 分页拉取数据，作业之间没有共享事务；如果导出期间持续写入，可能导致备份中出现新顶点，却缺失引用它的边。

1. **分发导出配置**。保留模板中的 `__STAGE__`，以下命令会将它替换为本次导出独用的 Pod 目录。任何命令失败都应停止。请保留 Pod 清单供第 3 节收集文件时使用。

   ```bash
   (
     set -euo pipefail
     kubectl -n hugegraph get pods -l app.kubernetes.io/component=seatunnel \
       -o jsonpath='{range .items[*]}{.metadata.name}{"\n"}{end}' | sort > "$EXPORT_JOBS/pods"
     [ -s "$EXPORT_JOBS/pods" ]
     while read -r pod; do
       kubectl -n hugegraph exec "$pod" -- mkdir "$EXPORT_STAGE"
     done < "$EXPORT_JOBS/pods"
     mkdir "$EXPORT_JOBS/ready"
     for job in "$EXPORT_JOBS"/*.conf; do
       sed "s|__STAGE__|$EXPORT_STAGE|g" "$job" > "$EXPORT_JOBS/ready/${job##*/}"
     done
     POD=$(head -n 1 "$EXPORT_JOBS/pods")
     kubectl -n hugegraph cp "$EXPORT_JOBS/ready/." "$POD:$EXPORT_STAGE"
   )
   ```

1. **执行全部顶点导出作业**：

   ```bash
   POD=$(head -n 1 "$EXPORT_JOBS/pods")
   kubectl -n hugegraph exec "$POD" -- sh -c '
     for job in "$1"/vertices_*.conf; do
       [ -e "$job" ] || continue
       /opt/seatunnel/bin/seatunnel.sh --master cluster --config "$job" || exit 1
     done' sh "$EXPORT_STAGE"
   ```

   作业正常结束时会打印 `Total Read Count`、`Total Write Count` 与 `Total Failed Count`，末尾显示 `end with state FINISHED`。
   如果某作业以 `end with state FAILED` 结束且日志中没有连接器报错，通常是由 checkpoint 阶段偶发的 `Aggregate commit error` 引起。此时不能直接使用已有输出，必须在所有 SeaTunnel Pod 上删除该标签的输出目录，再单独重新执行该作业。

1. **执行全部边导出作业**：将上一步命令中的 `vertices_*.conf` 替换为 `edges_*.conf`，重复执行即可。
{.steps}

## 3 收集并归档备份文件 {#3-collect-the-files}

在集群模式下，各标签的输出文件分散保存在实际执行该作业的节点容器中。请遍历所有 SeaTunnel Pod，仅拉取 `vertices` 与 `edges` 数据目录到本次独立的 `$BACKUP_DIR` 中（避免覆盖第 2.1 节保存的 `schema.json`）：

```bash
(
  set -euo pipefail
  kubectl -n hugegraph get pods -l app.kubernetes.io/component=seatunnel \
    -o jsonpath='{range .items[*]}{.metadata.name}{"\n"}{end}' | sort | diff "$EXPORT_JOBS/pods" -
  [ -s "$EXPORT_JOBS/pods" ]
  while read -r pod; do
    for kind in vertices edges; do
      state=$(kubectl -n hugegraph exec "$pod" -- sh -c '
        [ -d "$1" ] || exit 1
        if [ -d "$1/$2" ]; then
          echo present
        elif [ ! -e "$1/$2" ]; then
          echo absent
        else
          exit 1
        fi' sh "$EXPORT_STAGE" "$kind")
      case "$state" in
        absent) continue ;;
        present) mkdir -p "$BACKUP_DIR/$kind" ;;
        *) exit 1 ;;
      esac
      kubectl -n hugegraph cp "$pod:$EXPORT_STAGE/$kind/." "$BACKUP_DIR/$kind/"
    done
  done < "$EXPORT_JOBS/pods"

  python3 - "$BACKUP_DIR" <<'PY'
import json
import sys
from pathlib import Path

root = Path(sys.argv[1])
schema = json.loads((root / "schema.json").read_text(encoding="utf-8"))
for kind, key in (("vertices", "vertexlabels"), ("edges", "edgelabels")):
    parent = root / kind
    folders = {p.name: p for p in parent.iterdir() if p.is_dir()} if parent.is_dir() else {}
    for label in schema[key]:
        name = label["name"]
        if name not in folders:
            sys.exit(f"Missing label directory: {kind}/{name}")
        files = [p for p in folders[name].iterdir() if p.suffix == ".json"]
        rows = 0
        for path in files:
            with path.open("rb") as stream:
                rows += sum(1 for _ in stream)
        print(f"{kind}/{name}: {len(files)} files, {rows} rows")
PY
)
```

单个 Pod 可以没有某个标签的输出。汇总所有 Pod 的文件后，Python 3 脚本会逐一检查 `schema.json` 中每个顶点标签和边标签的目录。
记录数为零的标签也要保留空目录，第 4 节的恢复作业需要这些输入路径。

若 Pod 清单发生变化或任一命令失败，请停止操作并使用新目录重新备份。归档前，将脚本输出的各标签行数与同一次暂停写入期间的源图计数逐一核对。
确认无误后，仅清理各 Pod 上的 `$EXPORT_STAGE`。

## 4 恢复到空图 {#4-restore-into-an-empty-graph}

恢复流程必须严格遵循以下顺序：**创建目标空图 → 恢复 Schema（保留 Schema 内部 ID）→ 导入顶点 → 导入边**。

保留 Schema 内部 ID 对数据恢复至关重要。对于使用 `PRIMARY_KEY` 策略的顶点标签，HugeGraph 会将顶点标签的内部 ID 编入顶点 ID（例如 `1:marko`）。如果目标图的标签内部 ID 发生变化，恢复生成的顶点 ID 也会随之改变，后续导入边时所有端点都将无法匹配。

### 4.1 创建目标空图并恢复 Schema {#4-1-copy-schema}

> [!WARNING]
> **多副本 Server 环境下，必须直连单个 Server Pod 恢复 Schema。**
> `RESTORING` 模式仅在单个 Server 实例的内存中生效。如果请求经过多副本 Service 或负载均衡，切换模式与后续创建 Schema 的 HTTP 请求可能被分发到不同副本，导致 `copy-schema.py` 报 `Target graph must be in NONE mode` 或 `Schema comparison failed`，并使目标图处于不完整的中间状态。
>
> 请确保 `HG_URL` 指向第 2.1 节中转发到本地的**单个 Server Pod**。如果执行失败，建议更换一个新的目标图名重试；若需复用原图名，必须在所有 Server 实例上停止写入与任务并确认删除完成后再重新创建（参见 [图管理 REST API](/cn/docs/clients/restful-api/graphs/)）。不要提前手动修改所有 Pod 的模式，因为 `copy-schema.py` 启动时会拒绝非 `NONE` 模式以及已有任何 Schema 定义的目标图。

沿用第 2.1 节设置的 `HG_URL`、`HG_USERNAME` 和 `HG_PASSWORD`，先按后端类型创建目标空图 `graph_b`：

```bash {tab="分布式 HStore (Helm)"}
curl -fsS -u "$HG_USERNAME:$HG_PASSWORD" -H 'Content-Type: application/json' \
  -X POST "$HG_URL/graphspaces/DEFAULT/graphs/graph_b" -d '{}'
```

```bash {tab="单机 RocksDB"}
# 未开启鉴权时将 gremlin.graph 改为 org.apache.hugegraph.HugeFactory；
# data_path 与 wal_path 不能与已有图目录冲突。
curl -fsS -u "$HG_USERNAME:$HG_PASSWORD" -H 'Content-Type: application/json' \
  -X POST "$HG_URL/graphspaces/DEFAULT/graphs/graph_b" -d '{
    "gremlin.graph": "org.apache.hugegraph.auth.HugeFactoryAuthProxy",
    "backend": "rocksdb",
    "serializer": "binary",
    "store": "graph_b",
    "rocksdb.data_path": "./rks-data-graph_b",
    "rocksdb.wal_path": "./rks-data-graph_b"
  }'
```

**当源图仍在线且其 Schema 与 `$BACKUP_DIR/schema.json` 一致时**，可以直接使用 [copy-schema.py](https://github.com/apache/hugegraph/blob/master/helm/hugegraph/examples/seatunnel/clone/copy-schema.py) 复制 Schema：

```bash
export HG_SOURCE_GRAPH_URL=$HG_URL/graphspaces/DEFAULT/graphs/graph_a
export HG_TARGET_GRAPH_URL=$HG_URL/graphspaces/DEFAULT/graphs/graph_b
export HG_SOURCE_USERNAME=$HG_USERNAME
export HG_TARGET_USERNAME=$HG_USERNAME
export HG_SOURCE_PASSWORD=$HG_PASSWORD
export HG_TARGET_PASSWORD=$HG_PASSWORD

python3 helm/hugegraph/examples/seatunnel/clone/copy-schema.py \
  --source "$HG_SOURCE_GRAPH_URL" --target "$HG_TARGET_GRAPH_URL"
```

成功时脚本会输出 `{"schema_equal": true, "ids_preserved": true, ...}`：

- **凭据变量**：`copy-schema.py` 仅读取 `HG_SOURCE_USERNAME` 与 `HG_TARGET_USERNAME`，未设置时默认按 `admin` 处理。使用非 `admin` 账号时必须显式导出这两个变量，否则会收到 HTTP 401。
- **执行机制**：脚本会将目标图切换至 `RESTORING` 模式，按顺序写入 `propertykeys`、`vertexlabels`、`edgelabels` 和 `indexlabels`（创建索引时关闭重建），比对归一化 Schema 一致后再切回 `NONE` 模式。
- **ID 含义**：输出中的 `ids_preserved` 仅表示 Schema 内部 ID 得到了保留；顶点 ID 的保留能力取决于各标签的 `idStrategy`（详见[使用限制](#6-limits)）。

> [!TIP]
> **当源图已下线或备份后 Schema 发生过变更时，请以 `$BACKUP_DIR/schema.json` 为准恢复 Schema。**
> `copy-schema.py` 会读取在线源图的当前 Schema，若源图已变更或不可访问，请直接针对单个 Server Pod 导入 `$BACKUP_DIR/schema.json`：先将 `graph_b` 切换为 `RESTORING` 模式，依次向 `/schema/propertykeys`、`/schema/vertexlabels`、`/schema/edgelabels` 与 `/schema/indexlabels` 发送 `POST` 请求（移除每个对象中的 `status` 与 `index_labels` 字段，并将索引的 `rebuild` 设为 `false`），导入完成后再切回 `NONE` 模式。

### 4.2 编写分标签恢复作业 {#4-2-write-restore-jobs}

每次恢复都使用独立的配置目录与 Pod 路径，即使多次恢复同一份备份。

```bash
RESTORE_JOBS=$(mktemp -d ./graph_b-restore.XXXXXXXX) &&
  RESTORE_STAGE="/tmp/${RESTORE_JOBS##*/}"
```

在 `$RESTORE_JOBS` 下为每个顶点标签和边标签分别编写恢复配置。`LocalFile` 读取 JSON 文件时必须显式声明 `schema { fields { ... } }`，字段类型需符合下表中的 SeaTunnel 3.0.0 HugeGraph 连接器类型映射规则。

| HugeGraph 属性类型 / 保留列 | SeaTunnel `schema.fields` 类型 | 说明 |
|---|---|---|
| `"~id"`、`"~label"`、`"~source_id"`、`"~source_label"`、`"~target_id"`、`"~target_label"` | `string` | 保留列需加双引号，固定声明为 `string` |
| `TEXT`、`UUID`、`OBJECT` | `string` | 字符串、UUID 与通用对象字段 |
| `BLOB` | `bytes` | 二进制字节字段 |
| `BOOLEAN` | `boolean` | 布尔类型 |
| `BYTE` | `tinyint` | 单字节整型 |
| `INT` | `int` | 32 位整型 |
| `LONG` | `long` | 64 位长整型 |
| `FLOAT` / `DOUBLE` | `float` / `double` | 浮点类型 |
| `DATE` | `timestamp` | 声明为 `string` 会报 `Type mismatch` |
| 基数为 `LIST` 或 `SET` 的多值属性 | `array<T>` | `T` 为对应单值类型，例如 `array<string>` |

以下以顶点标签 `person`（`PRIMARY_KEY` 主键 `name`）和边标签 `knows`（`MULTIPLE` 边，排序键 `since`）为例给出标准恢复配置：

```groovy {tab="顶点恢复 (vertices_person.conf)"}
env { job.mode = BATCH, parallelism = 1 }
source {
  LocalFile {
    path = "__STAGE__/vertices/person"
    file_format_type = "json"
    schema { fields {
      "~id" = string
      "~label" = string
      "name" = string
      "age" = int
      "created" = timestamp
    } }
  }
}
sink {
  HugeGraph {
    host = ${HG_TARGET_HOST}
    port = ${HG_TARGET_PORT}
    protocol = ${HG_TARGET_PROTOCOL}
    graph_space = "DEFAULT"
    graph_name = "graph_b"
    username = ${HG_TARGET_USERNAME}
    password = ${HG_TARGET_PASSWORD}
    schema_save_mode = ERROR_WHEN_SCHEMA_NOT_EXIST
    check_vertex = true
    batch_failure_fallback = false
    batch_size = 200
    mappings = [
      {
        type = VERTEX
        label = "person"
        timeZone = UTC
        idStrategy = PRIMARY_KEY
        idFields = ["name"]
        properties = ["name", "age", "created"]
      }
    ]
  }
}
```

```groovy {tab="边恢复 (edges_knows.conf)"}
env { job.mode = BATCH, parallelism = 1 }
source {
  LocalFile {
    path = "__STAGE__/edges/knows"
    file_format_type = "json"
    schema { fields {
      "~id" = string
      "~label" = string
      "~source_id" = string
      "~source_label" = string
      "~target_id" = string
      "~target_label" = string
      "since" = timestamp
    } }
  }
}
sink {
  HugeGraph {
    host = ${HG_TARGET_HOST}
    port = ${HG_TARGET_PORT}
    protocol = ${HG_TARGET_PROTOCOL}
    graph_space = "DEFAULT"
    graph_name = "graph_b"
    username = ${HG_TARGET_USERNAME}
    password = ${HG_TARGET_PASSWORD}
    schema_save_mode = ERROR_WHEN_SCHEMA_NOT_EXIST
    check_vertex = true
    batch_failure_fallback = false
    batch_size = 200
    mappings = [
      {
        type = EDGE
        label = "knows"
        timeZone = UTC
        frequency = MULTIPLE
        sortKeys = ["since"]
        sourceConfig { label = "person", idFields = ["~source_id"] }
        targetConfig { label = "person", idFields = ["~target_id"] }
        properties = ["since"]
      }
    ]
  }
}
```

编写恢复配置时请注意以下五项要点：

- **关闭静默跳过（`batch_failure_fallback = false`）**：SeaTunnel 3.0.0 默认开启 `batch_failure_fallback = true`（允许跳过最多 `max_insert_errors = 500` 条失败记录并仍以 `FINISHED` 结束）。恢复场景务必显式设为 `false`，让任何写入错误直接导致作业失败。
- **顶点 `idStrategy` 与 `idFields`**：`PRIMARY_KEY` 标签将 `idFields` 设为主键属性列表（如 `["name"]`）；`CUSTOMIZE_NUMBER`、`CUSTOMIZE_STRING` 与 `CUSTOMIZE_UUID` 标签将 `idFields` 设为 `["~id"]`。请提前检查 `$BACKUP_DIR/schema.json` 中是否包含 `AUTOMATIC` 策略的顶点标签——这类标签恢复后会分配新 ID，导致关联边报 `Invalid vertex id`（详见[使用限制](#6-limits)）。
- **`MULTIPLE` 边标签的 `sortKeys`**：`frequency = MULTIPLE` 的边标签必须补齐 `sortKeys`，否则同一对顶点间的多条平行边会被覆盖丢失；`SINGLE` 边省略 `sortKeys` 即可。
- **目标连接变量**：恢复作业使用 `${HG_TARGET_*}` 环境变量连接目标 HugeGraph，而 Helm Chart 默认不会向 Pod 注入这组变量。必须在启动 `seatunnel.sh` 的同一个 shell 会话中显式导出，或在 Helm values 的 `seatunnel.env` 中预先配置。
- **多标签批量生成**：当图包含大量标签时，可以结合 `$BACKUP_DIR/schema.json` 中的 `propertykeys`、`vertexlabels` 与 `edgelabels` 按上述类型表与模板批量生成 `.conf` 文件。

### 4.3 分发备份文件并执行恢复 {#4-3-run-restore-jobs}

集群模式下，`LocalFile` 仅读取执行作业的 Pod 上的文件。先将数据与配置分发到每个 SeaTunnel Pod，再按先顶点、后边的顺序导入。验证恢复结果后，仅清理各 Pod 上的 `$RESTORE_STAGE`。

1. **分发恢复配置与数据**。保留模板中的 `__STAGE__`，以下命令会将它替换为本次恢复独用的 Pod 目录。任何命令失败都应停止。

   ```bash
   (
     set -eu
     kubectl -n hugegraph get pods -l app.kubernetes.io/component=seatunnel \
       -o jsonpath='{range .items[*]}{.metadata.name}{"\n"}{end}' > "$RESTORE_JOBS/pods"
     [ -s "$RESTORE_JOBS/pods" ]
     mkdir "$RESTORE_JOBS/ready"
     for job in "$RESTORE_JOBS"/*.conf; do
       sed "s|__STAGE__|$RESTORE_STAGE|g" "$job" > "$RESTORE_JOBS/ready/${job##*/}"
     done
     while read -r pod; do
       kubectl -n hugegraph exec "$pod" -- mkdir "$RESTORE_STAGE"
       for kind in vertices edges; do
         if [ -d "$BACKUP_DIR/$kind" ]; then
           kubectl -n hugegraph cp "$BACKUP_DIR/$kind" "$pod:$RESTORE_STAGE/"
         fi
       done
       kubectl -n hugegraph cp "$RESTORE_JOBS/ready/." "$pod:$RESTORE_STAGE"
     done < "$RESTORE_JOBS/pods"
   )
   ```

1. **导入全部顶点数据**：在提交命令的同一个 `sh -c` 中导出 `${HG_TARGET_*}`，并逐个执行顶点恢复作业。

   ```bash
   POD=$(head -n 1 "$RESTORE_JOBS/pods")
   kubectl -n hugegraph exec "$POD" -- sh -c '
     export HG_TARGET_HOST=$HG_HOST HG_TARGET_PORT=$HG_PORT \
            HG_TARGET_PROTOCOL=$HG_PROTOCOL HG_TARGET_USERNAME=$HG_USERNAME \
            HG_TARGET_PASSWORD=$HG_PASSWORD
     for job in "$1"/vertices_*.conf; do
       [ -e "$job" ] || continue
       /opt/seatunnel/bin/seatunnel.sh --master cluster --config "$job" || exit 1
     done' sh "$RESTORE_STAGE"
   ```

   循环末尾必须保留 `|| exit 1`，不要改写成 `|| break`。`break` 仅跳出循环并使 `sh -c` 返回退出码 0，会导致作业失败时 `kubectl exec` 仍误报成功。

1. **导入全部边数据**：确认所有顶点作业均已成功完成后，将上一步命令中的 `vertices_*.conf` 替换为 `edges_*.conf` 重新执行一遍，确保每条边引用到的两端顶点均已存在。
{.steps}

## 5 校验恢复结果 {#5-verify-the-restore}

作业打印 `FINISHED` 仅表示 SeaTunnel 完成了数据写入流程。要确认目标图的 Schema、各标签数据量和属性内容完全一致，请在恢复完成后依次执行以下四项核对。

> [!TIP]
> **离线恢复（源图已下线或已发生变更）时的校验方式**
> 下文示例假定未变更的源图 `graph_a` 仍在线。若处于离线灾备场景，可直接以备份目录 `$BACKUP_DIR` 作为基准：
> - **Schema 校验**：将 `graph_b` 导出的归一化 Schema 与 `$BACKUP_DIR/schema.json` 做归一化比对。
> - **计数校验**：将 `graph_b` 的各标签 Gremlin 计数与 `$BACKUP_DIR/{vertices,edges}/<label>/*.json` 的行数逐标签比对。
> - **抽样与索引校验**：从备份 JSON 文件中挑选已知 ID 在 `graph_b` 中用 `elementMap()` 查询核对，再执行依赖索引的常用查询（如需严格比对结果，可在备份阶段提前记录几条基准查询输出）。

### 5.1 比对 Schema 定义与内部 ID {#5-1-verify-schema}

离线恢复时，请将下列命令中的 `SCHEMA_SOURCE` 设为 `archive`。

由于 `status` 与 `user_data["~create_time"]` 在新建图上本就会发生变化，比较前先将这两个字段移除。请先确认每次抓取和解析都成功，再执行 `diff`（避免直接 `diff <(...) <(...)` 在请求失败时比对两个空流而误报成功）：

```bash
set -o pipefail
normalize-schema() {
  python3 -c '
import json, sys
schema = json.load(sys.stdin)
for kind in ("propertykeys", "vertexlabels", "edgelabels", "indexlabels"):
    for element in schema[kind]:
        element.pop("status", None)
        element.get("user_data", {}).pop("~create_time", None)
    print(kind, json.dumps(sorted(schema[kind], key=lambda e: e["name"]), sort_keys=True))
'
}
fetch-schema() {
  curl -fsS -u "$HG_USERNAME:$HG_PASSWORD" \
    "$HG_URL/graphspaces/DEFAULT/graphs/$1/schema" | normalize-schema > "$2"
}
SCHEMA_SOURCE=live
schema_dir=$(mktemp -d) && \
  if [ "$SCHEMA_SOURCE" = archive ]; then
    normalize-schema < "$BACKUP_DIR/schema.json" > "$schema_dir/a"
  else
    fetch-schema graph_a "$schema_dir/a"
  fi && \
  fetch-schema graph_b "$schema_dir/b" && \
  diff "$schema_dir/a" "$schema_dir/b" && echo "schema equal"
```

### 5.2 比对各标签顶点与边计数 {#5-2-verify-counts}

四次查询全部成功后，逐一确认两张图中各顶点标签和边标签的计数相同。

```bash
(
  set -euo pipefail
  for graph in graph_a graph_b; do
    curl -fsS -u "$HG_USERNAME:$HG_PASSWORD" -H 'Content-Type: application/json' \
      "$HG_URL/gremlin" -d "{\"gremlin\":\"g.V().groupCount().by(label())\",
                            \"aliases\":{\"g\":\"__g_DEFAULT-$graph\"}}"
    curl -fsS -u "$HG_USERNAME:$HG_PASSWORD" -H 'Content-Type: application/json' \
      "$HG_URL/gremlin" -d "{\"gremlin\":\"g.E().groupCount().by(label())\",
                            \"aliases\":{\"g\":\"__g_DEFAULT-$graph\"}}"
  done
)
```

### 5.3 比对元素属性与边端点 {#5-3-verify-samples}

两张图各自不超过 40 个顶点和 40 条边时，可用以下命令比对 `elementMap()` 返回的属性和边端点。比对不依赖扫描顺序。
查询多取一条，任一图的顶点或边超过 40 条时就停止比对。

```bash
(
  set -euo pipefail
  fetch-element-map() {
    curl -fsS -u "$HG_USERNAME:$HG_PASSWORD" -H 'Content-Type: application/json' \
      "$HG_URL/gremlin" -d "{\"gremlin\":\"g.$1().limit(41).elementMap()\",
                            \"aliases\":{\"g\":\"__g_DEFAULT-$2\"}}" \
    | python3 -c '
import json
import sys

rows = json.load(sys.stdin)["result"]["data"]
if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
    sys.exit("Expected a list of element maps")
if len(rows) > 40:
    sys.exit("More than 40 elements. Compare known IDs instead.")
for line in sorted(json.dumps(row, sort_keys=True) for row in rows):
    print(line)'
  }
  for step in V E; do
    source=$(fetch-element-map "$step" graph_a)
    target=$(fetch-element-map "$step" graph_b)
    diff -u <(printf '%s\n' "$source") <(printf '%s\n' "$target")
  done
  echo "Vertex and edge maps match"
)
```

图较大时，从备份中选取一组顶点和边的 ID。对每个顶点，向 `POST /gremlin` 发送以下请求体。请按源图中的 ID 类型替换示例值。
即使归档将 `~id` 保存为字符串，`CUSTOMIZE_NUMBER` 的 ID 仍要传 JSON 数字。字符串 ID 保留引号。

将别名改为 `__g_DEFAULT-graph_b`，查询同一个 ID 并比对结果。查边时使用 `g.E(selectedId).elementMap()` 和备份中的边 ID。
每次查询都应恰好返回一个元素。此方法只验证选中的 ID。

```json
{
  "gremlin": "g.V(selectedId).elementMap()",
  "bindings": {"selectedId": "1:marko"},
  "aliases": {"g": "__g_DEFAULT-graph_a"}
}
```

### 5.4 验证索引查询 {#5-4-verify-indexes}

执行几条依赖已复制索引的常用查询，确认索引在目标图 `graph_b` 上已经生效，且返回结果与源图一致。

## 6 使用限制 {#6-limits}

- **`AUTOMATIC` 策略的顶点 ID 无法保留**：导出文件中包含原始 ID，但按 `idStrategy = AUTOMATIC` 恢复时目标图会重新生成新 ID，导致后续写入边时端点不匹配。采用 `PRIMARY_KEY`、`CUSTOMIZE_NUMBER` 和 `CUSTOMIZE_STRING` 策略的顶点标签可以按原 ID 恢复。
- **不支持跨标签一致性快照**：每个标签在独立的作业中执行，作业之间没有全局事务，无法隔离并发写入。因此导出期间必须暂停源图写入。
- **不支持继承边标签（`PARENT` / `SUB`）**：`copy-schema.py` 在访问目标图前就会拒绝非 `NORMAL` 类型的边标签。包含继承边结构的图需要单独处理 Schema 迁移。
- **`DATE` 属性需要匹配时区**：HugeGraph Sink 会校验字段类型与目标 Schema 的兼容性，HugeGraph 的 `DATE` 属性只能声明为 `timestamp`。模板默认将 Source 中的 `time_zone` 和 Sink 映射中的 `timeZone` 均设为 `UTC`；如果 Server 运行在其他时区，请同步修改两处配置，并在抽样校验中核对时间值是否发生偏移。
- **`MULTIPLE` 边标签必须配置 `sortKeys`**：恢复作业中若遗漏 `sortKeys`，同一对顶点间的多条平行边会被覆盖丢失。
- **不包含备份存储、定时调度与保留策略**：SeaTunnel Pod 未挂载持久卷，容器内的导出文件会随 Pod 重建而消失。请及时将备份目录归档到集群外的持久化存储，并定期使用空图演练恢复，确认备份文件可用。
- **单机 RocksDB 与非 Helm 部署说明**：单机 RocksDB 模式的 Server 提供与分布式 HStore 一致的 REST API，可直接复用上述配置模板与操作步骤（新建目标空图时需按第 4.1 节提供 RocksDB 后端配置）。若未使用 Helm 部署，Chart 不会自动注入环境变量，请在导出与恢复作业中按实际环境设置 `HG_HOST`、`HG_PORT`、`HG_PROTOCOL`、`HG_USERNAME`、`HG_PASSWORD`（以及恢复侧对应的 `HG_TARGET_*`）。

## 7 常见问题 {#7-troubleshooting}

| 现象 | 排查建议 |
|---|---|
| `copy-schema.py` 返回 HTTP 401 | 检查是否已导出 `HG_SOURCE_USERNAME` 与 `HG_TARGET_USERNAME`（未设置时均默认为 `admin`） |
| `file_name_expression must contains transactionId` | 自定义了文件名但未关闭事务；请恢复默认文件名配置（参见[第 2.2 节](#2-2-write-export-jobs)） |
| `Option validation failed ... option: 'schema'` | `LocalFile` JSON Source 缺少 `schema { fields { ... } }` 定义；请按[第 4.2 节](#4-2-write-restore-jobs)补全字段声明 |
| `The label of vertex ... is unmatched` | 单个作业混入了多个不同端点类型的标签；请按“一个标签一个作业”拆分执行 |
| `Non-idempotent write failed ... Invalid vertex id` | 边作业早于顶点作业执行，或目标顶点标签采用了 `AUTOMATIC` 策略导致 ID 变化（参见[使用限制](#6-limits)） |
| `Type mismatch for property ... 'DATE'` | `DATE` 属性列被声明为 `string`；请改为 `timestamp` |
| `Target graph must be in NONE mode` 或 `Schema comparison failed` | Schema 复制请求被分发到了多个 Server 副本；请端口转发至单个 Server Pod，使用新的目标图名（或在所有 Server 确认删除原图后）重试 |
| `end with state FAILED` 且日志报 `Aggregate commit error` | 与数据无关的偶发 checkpoint 失败；请在所有 SeaTunnel Pod 上删除该标签的输出目录后单独重新执行 |
| `kubectl exec` 返回成功，但恢复后的图缺少数据 | 备份文件未复制到所有 SeaTunnel Pod，或循环中误用了 `\|\| break` 掩盖了失败，或未设 `batch_failure_fallback = false`；请分发至全部节点并改用 `\|\| exit 1` |
