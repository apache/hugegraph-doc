---
title: "使用 SeaTunnel Source 导出与迁移图数据"
linkTitle: "使用 SeaTunnel Source 导出/迁移图数据"
weight: 2
---

如果你需要把数据从一张 HugeGraph 图复制到另一张图，使用 `graph2graph`：HugeGraph Source 从源图（A 图）读取顶点和边，数据经过可选的 Transform 后，由 HugeGraph Sink 写入目标图（B 图）。数据方向是 `A 图 → HugeGraph Source →（可选 Transform）→ HugeGraph Sink → B 图`。如果要把图数据导出到文件、JDBC、Kafka 等其他系统，则使用 `graph2any`，由下游 Sink 接收 Source 读取的数据。本文介绍这两类任务。

> [!NOTE]
> **版本要求：本文面向 SeaTunnel [3.0+](https://seatunnel.apache.org/download/)。** 使用前请结合所安装的 Apache SeaTunnel 发行版核对 Source 与 Sink 的版本兼容性、保留列、日期时区及迁移语义。

SeaTunnel 3.0+ 提供 HugeGraph Source，支持图模型自动发现和多标签读取。
并行扫描的后端要求和配置限制见[官方 Source 文档](https://seatunnel.apache.org/docs/connectors/source/HugeGraph/)。

开始前请先完成[导入页中的通用环境准备和配置](/cn/docs/quickstart/toolchain/import/hugegraph-seatunnel-connector/#2-准备环境)，其中包含 JDK、HOCON、插件安装和图模型说明。

使用 HugeGraph Helm 时，可按 [Helm 中的 SeaTunnel 部署说明](/cn/docs/quickstart/hugegraph/hugegraph-helm/#6-start-seatunnel)启动常驻单机或集群，
直接运行挂载的测试作业。跨环境迁移源图的连接地址与认证凭据需按实际环境配置。

## 1 迁移 HugeGraph 图（graph2graph）

下面从源图迁移 `person` 顶点和 `knows` 边。请使用独立的目标图：本节采用 `CUSTOMIZE_STRING` 保留顶点 ID，不要复用前面已经创建为 `PRIMARY_KEY` 的 `person` 标签。

这两个任务只迁移指定标签和属性，不会完整复制源图的索引、TTL 等全部 Schema 配置。运行期间应暂停源图写入，避免两个任务读到不同时间的数据；完成后核对顶点、边数量及抽样属性。

需要保留普通边标签的 Schema ID 和索引定义时，可参考 Helm Chart 中的
[Schema 复制及分标签示例](https://github.com/apache/hugegraph/tree/0fd0313bd45252dc3175a48a9b4a56266c377ba5/helm/hugegraph/examples/seatunnel/clone)。
其中的脚本遇到继承边 `PARENT/SUB` 会在访问目标图前退出，不会自动迁移继承关系。

源图和目标图都应填写带图名的最终 URL，避免经过 HTTP 重定向。复制中断后先检查目标图。
如果目标图已写入部分 Schema，或仍处于 `RESTORING` 模式，请使用一个空的、处于 `NONE` 模式的新目标图重新复制。
如果更换了目标图名，请更新复制脚本的目标 URL 和所有迁移任务中 HugeGraph Sink 的 `graph_name`。

```filetree {wrap=true title="跨图迁移示例目录结构"}
helm/hugegraph/examples/seatunnel/clone/
  copy-schema.py             # 读取源图并写入目标图 Schema（保留 Schema ID 与普通索引）
  person.conf                # 顶点数据迁移任务配置（CUSTOMIZE_STRING 保留原 ID）
  knows.conf                 # 边数据迁移任务配置（依赖顶点 ID 一致性）
```

> [!WARNING]
> **含 `DATE` 属性时，先确认源 Server 的时区。** SeaTunnel 3.0.0 读取的 REST 日期字符串不带时区，
> 应在每个 Sink `mappings` 条目内设置与源 Server 一致的 `timeZone`，例如 `timeZone = "UTC"`；不要依赖 worker 的默认时区。
> Source 的 `time_zone` 不能修正这些字符串。Chart 的复制示例按源 Server 为 UTC 配置，非 UTC 源需要相应修改，并核对原始时间戳。

[![跨图迁移时重建主键可能改变顶点 ID；使用 CUSTOMIZE_STRING 保留原 ID，确保边端点匹配](/cn/docs/images/seatunnel/seatunnel-preserve-ids-zh.png)](/cn/docs/images/seatunnel/seatunnel-preserve-ids-zh.png)

1. <span id="11-先迁移顶点"></span>**先迁移顶点**：Source 自动补充 `~id` 保留列，Sink 把原 ID 作为字符串保存。无需在 `schema.fields` 中声明 `~id`，手动声明保留列会被拒绝。

   > [!DETAILS]- 展开配置，保存为 `config/graph2graph-person.conf`
   >
   > ```hocon
   > env {
   >   job.mode = "BATCH"
   > }
   >
   > source {
   >   HugeGraph {
   >     host = "source-hugegraph"
   >     port = 8080
   >     graph_name = "hugegraph"
   >     graph_space = "DEFAULT"
   >     label = "person"
   >     label_type = "VERTEX"
   >     schema = {
   >       fields = {
   >         name = "string"
   >         age = "int"
   >       }
   >     }
   >   }
   > }
   >
   > sink {
   >   HugeGraph {
   >     host = "target-hugegraph"
   >     port = 8080
   >     graph_name = "hugegraph"
   >     graph_space = "DEFAULT"
   >     batch_failure_fallback = false
   >     mappings = [
   >       {
   >         type = "VERTEX"
   >         label = "person"
   >         idStrategy = "CUSTOMIZE_STRING"
   >         idFields = ["~id"]
   >         properties = ["name", "age"]
   >       }
   >     ]
   >   }
   > }
   > ```

   ```bash {class="td-code-command" lineNos=false}
   ./bin/seatunnel.sh --config ./config/graph2graph-person.conf -m local
   ```

2. <span id="12-再迁移边"></span>**再迁移边**：确认顶点任务成功后，使用 Source 自动补充的 `~source_id` 和 `~target_id` 定位端点。因为上一任务保留了原 ID，这两列可以直接引用目标图中的顶点。

   > [!DETAILS]- 展开配置，保存为 `config/graph2graph-knows.conf`
   >
   > ```hocon
   > env {
   >   job.mode = "BATCH"
   > }
   >
   > source {
   >   HugeGraph {
   >     host = "source-hugegraph"
   >     port = 8080
   >     graph_name = "hugegraph"
   >     graph_space = "DEFAULT"
   >     label = "knows"
   >     label_type = "EDGE"
   >     schema = {
   >       fields = {
   >         since = "int"
   >       }
   >     }
   >   }
   > }
   >
   > sink {
   >   HugeGraph {
   >     host = "target-hugegraph"
   >     port = 8080
   >     graph_name = "hugegraph"
   >     graph_space = "DEFAULT"
   >     check_vertex = true
   >     batch_failure_fallback = false
   >     mappings = [
   >       {
   >         type = "EDGE"
   >         label = "knows"
   >         sourceConfig = {
   >           label = "person"
   >           idFields = ["~source_id"]
   >         }
   >         targetConfig = {
   >           label = "person"
   >           idFields = ["~target_id"]
   >         }
   >         properties = ["since"]
   >       }
   >     ]
   >   }
   > }
   > ```

   ```bash {class="td-code-command" lineNos=false}
   ./bin/seatunnel.sh --config ./config/graph2graph-knows.conf -m local
   ```
{.steps}

本例打开端点检查，并让写入错误直接导致任务失败。默认的 `check_vertex = false` 不保证最终一致：缺少端点可能产生悬空边，因此不能用任务成功代替迁移结果检查。

> **为什么保留 ID？** HugeGraph 的 `PRIMARY_KEY` ID 包含顶点标签的内部 ID，两张图可能不同。例如源图顶点是 `1:marko`，目标图重新按主键生成的可能是 `2:marko`。如果重新生成顶点 ID 后仍复用源图的边端点，边就会连错。本例将原 ID 保存为字符串，因此会改变目标图的 ID 策略

若要一次读取全部标签，省略 Source 的 `label` 后会读取 `label_type`（默认 `VERTEX`）下的全部 label，每个 label 输出一张表。这时需用 `sourceTable` 将各 Sink 映射绑定到对应表，例如 `sourceTable = "default.person"`；具体值以 Writer 日志中的完整表名为准。不能直接套用本节的单标签配置。其他限制见 [HugeGraph Source 文档](https://seatunnel.apache.org/docs/connectors/source/HugeGraph/)。

## 2 导出到其他系统（graph2any）

`graph2any` 使用 HugeGraph Source<sup>[1]</sup> 读取顶点或边，再交给下游 Sink。下面示例将 `person` 顶点导出为本地 JSON 文件；导出到 JDBC、Kafka 等系统时，替换 `LocalFile`<sup>[2]</sup> 及其配置即可。

```hocon
env {
  job.mode = "BATCH"
}

source {
  HugeGraph {
    host = "hugegraph"
    port = 8080
    graph_name = "hugegraph"
    graph_space = "DEFAULT"
    label = "person"
    label_type = "VERTEX"
    schema = {
      fields = {
        name = "string"
        age = "int"
      }
    }
  }
}

sink {
  LocalFile {
    path = "/tmp/hugegraph-export/${table_name}"
    file_format_type = "json"
  }
}
```

保存为 `config/graph2file-person.conf`，在 SeaTunnel 安装目录执行：

```bash
./bin/seatunnel.sh --config ./config/graph2file-person.conf -m local
```

导出边时，将 Source 的 `label` 改为边标签、`label_type` 改为 `EDGE`，并在 `schema.fields` 中声明边属性。Source 会额外输出 `~source_id`、`~source_label`、`~target_id` 和 `~target_label`，这些保留列可直接写入文件或交给下游转换步骤。

本页只介绍数据行的读取和写出，不会自动复制源图的索引、TTL 或其他 Schema 设置。完整 Source 参数和通用环境说明请回到[SeaTunnel 图导入文档](/cn/docs/quickstart/toolchain/import/hugegraph-seatunnel-connector/)<sup>[3]</sup>。

## 3 参考文档

**连接器**

<p><sup>[1]</sup> <a href="https://seatunnel.apache.org/docs/connectors/source/HugeGraph/">HugeGraph Source</a><br>
<sup>[2]</sup> <a href="https://seatunnel.apache.org/docs/connectors/sink/LocalFile/">LocalFile Sink</a></p>

**关联文档**

<p><sup>[3]</sup> <a href="/cn/docs/quickstart/toolchain/import/hugegraph-seatunnel-connector/">SeaTunnel 图导入文档</a></p>
