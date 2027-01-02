---
title: "首个图查询示例"
linkTitle: "首个图查询"
weight: 5
description: "通过人物关系图谱示例，快速体验 HugeGraph 的 Schema 建模、数据写入、Gremlin 3.8 与 OpenCypher 查询。"
---

本页通过一个直观的人物关系图谱示例，带你在启动 HugeGraph Server 后完成 **Schema 定义 → 数据写入 → Gremlin 与 Cypher 查询**。

## 1 图模型概览

<div style="--td-code-font-family: monospace">

```text {lineNos=false wrap=false}
  ╭───────────────────╮         father / mother / brother         ╭───────────────────╮
  │     character     │ ────────────────────────────────────────► │     character     │
  │  name (PK), age,  │         battled (time) / pet              │  name (PK), age,  │
  │  type             │                                           │  type             │
  ╰─────────┬─────────╯                                           ╰───────────────────╯
            │
            │  lives (reason)
            ▼
  ╭───────────────────╮
  │     location      │
  │    name (PK)      │
  ╰───────────────────╯
```

</div>

| 顶点标签 | 策略 / 主键 | 属性 |
| --- | --- | --- |
| `character` | `PRIMARY_KEY`（`name`） | `name`（text）、`age`（int，可空）、`type`（text） |
| `location` | `PRIMARY_KEY`（`name`） | `name`（text） |

| 边标签 | 起点 → 终点 | 属性 |
| --- | --- | --- |
| `father`、`mother`、`brother`、`pet` | `character` → `character` | — |
| `battled` | `character` → `character` | `time`（int） |
| `lives` | `character` → `location` | `reason`（text，可空） |

> [!TIP]
> 每个普通边标签只能指定一对起点和终点标签，创建时调用一次 `.link()`。
> 使用 `.primaryKeys("name")` 时，同时指定顶点标签和完整主键进行等值查询，无需额外索引。
> 按 `character.age` 范围查询时使用 `characterByAge` 范围索引。

## 2 定义 Schema 与写入数据

从空图开始，选择一种方式创建 Schema，后续操作均使用同一张图。

- **Server** — 在 [Schema REST API](/cn/docs/clients/restful-api/schema/) 选项卡中为 `DEFAULT` 图空间的 `hugegraph` 图创建 Schema。
  向 [POST `/gremlin`](/cn/docs/clients/restful-api/gremlin/) 提交 Gremlin 脚本时，指定 `"aliases":{"graph":"DEFAULT-hugegraph","g":"__g_DEFAULT-hugegraph"}`。
  开启鉴权时，请携带 `Authorization` 请求头。
- **本地** — 使用离线 [Gremlin Console](/cn/docs/clients/gremlin-console/)，打开 `graph` 并绑定 `g = graph.traversal()`。
  将 Groovy 代码块作为脚本执行。发行包中的 `scripts/example.groovy` 还会写入另一组示例数据。

### 2.1 创建 Schema

```groovy {tab="Gremlin Console"}
schema = graph.schema()

schema.propertyKey("name").asText().ifNotExist().create()
schema.propertyKey("age").asInt().ifNotExist().create()
schema.propertyKey("time").asInt().ifNotExist().create()
schema.propertyKey("reason").asText().ifNotExist().create()
schema.propertyKey("type").asText().ifNotExist().create()

schema.vertexLabel("character")
  .properties("name", "age", "type")
  .primaryKeys("name")
  .nullableKeys("age")
  .ifNotExist().create()
schema.vertexLabel("location")
  .properties("name")
  .primaryKeys("name")
  .ifNotExist().create()

schema.edgeLabel("father").link("character", "character").ifNotExist().create()
schema.edgeLabel("mother").link("character", "character").ifNotExist().create()
schema.edgeLabel("brother").link("character", "character").ifNotExist().create()
schema.edgeLabel("pet").link("character", "character").ifNotExist().create()
schema.edgeLabel("battled").link("character", "character").properties("time").ifNotExist().create()
schema.edgeLabel("lives").link("character", "location").properties("reason").nullableKeys("reason").ifNotExist().create()

schema.indexLabel("characterByAge").onV("character").by("age").range().ifNotExist().create()
```
```bash {tab="REST API (curl)"}
set -e
BASE="http://127.0.0.1:8080/graphspaces/DEFAULT/graphs/hugegraph"

for body in \
  '{"name":"name","data_type":"TEXT"}' \
  '{"name":"age","data_type":"INT"}' \
  '{"name":"time","data_type":"INT"}' \
  '{"name":"reason","data_type":"TEXT"}' \
  '{"name":"type","data_type":"TEXT"}'; do
  curl -fsS -X POST "$BASE/schema/propertykeys" \
    -H "Content-Type: application/json" -d "$body"
done

curl -fsS -X POST "$BASE/schema/vertexlabels" -H "Content-Type: application/json" -d '{
  "name":"character","id_strategy":"PRIMARY_KEY",
  "properties":["name","age","type"],"primary_keys":["name"],"nullable_keys":["age"]
}'
curl -fsS -X POST "$BASE/schema/vertexlabels" -H "Content-Type: application/json" -d '{
  "name":"location","id_strategy":"PRIMARY_KEY",
  "properties":["name"],"primary_keys":["name"]
}'

for body in \
  '{"name":"father","source_label":"character","target_label":"character"}' \
  '{"name":"mother","source_label":"character","target_label":"character"}' \
  '{"name":"brother","source_label":"character","target_label":"character"}' \
  '{"name":"pet","source_label":"character","target_label":"character"}' \
  '{"name":"battled","source_label":"character","target_label":"character","properties":["time"]}' \
  '{"name":"lives","source_label":"character","target_label":"location","properties":["reason"],"nullable_keys":["reason"]}'; do
  curl -fsS -X POST "$BASE/schema/edgelabels" \
    -H "Content-Type: application/json" -d "$body"
done

curl -fsS -X POST "$BASE/schema/indexlabels" -H "Content-Type: application/json" -d '{
  "name":"characterByAge","base_type":"VERTEX_LABEL","base_value":"character",
  "index_type":"RANGE","fields":["age"],"rebuild":false
}'
```

### 2.2 写入顶点与边

在同一个事务中执行整个代码块，写入 12 个顶点和 17 条有向边。

```groovy
import org.apache.tinkerpop.gremlin.structure.T

saturn   = graph.addVertex(T.label, "character", "name", "saturn",   "age", 10000, "type", "titan")
jupiter  = graph.addVertex(T.label, "character", "name", "jupiter",  "age", 5000,  "type", "god")
neptune  = graph.addVertex(T.label, "character", "name", "neptune",  "age", 4500,  "type", "god")
pluto    = graph.addVertex(T.label, "character", "name", "pluto",    "age", 4000,  "type", "god")
hercules = graph.addVertex(T.label, "character", "name", "hercules", "age", 30,    "type", "demigod")
alcmene  = graph.addVertex(T.label, "character", "name", "alcmene",  "age", 45,    "type", "human")
nemean   = graph.addVertex(T.label, "character", "name", "nemean",   "type", "monster")
hydra    = graph.addVertex(T.label, "character", "name", "hydra",    "type", "monster")
cerberus = graph.addVertex(T.label, "character", "name", "cerberus", "type", "monster")
sky      = graph.addVertex(T.label, "location",  "name", "sky")
sea      = graph.addVertex(T.label, "location",  "name", "sea")
tartarus = graph.addVertex(T.label, "location",  "name", "tartarus")

jupiter.addEdge("father", saturn)
jupiter.addEdge("lives", sky, "reason", "loves fresh breezes")
jupiter.addEdge("brother", neptune); jupiter.addEdge("brother", pluto)
neptune.addEdge("lives", sea, "reason", "loves waves")
neptune.addEdge("brother", jupiter); neptune.addEdge("brother", pluto)
pluto.addEdge("brother", jupiter);   pluto.addEdge("brother", neptune)
pluto.addEdge("lives", tartarus, "reason", "no fear of death")
pluto.addEdge("pet", cerberus)
cerberus.addEdge("lives", tartarus)
hercules.addEdge("father", jupiter); hercules.addEdge("mother", alcmene)
hercules.addEdge("battled", nemean, "time", 1)
hercules.addEdge("battled", hydra, "time", 2)
hercules.addEdge("battled", cerberus, "time", 12)

graph.tx().commit()
```

### 2.3 可选操作：使用 Gremlin 3.8 的 mergeV()

单独执行以下脚本。若 Hercules 已存在，则原样返回；若不存在，则使用 `Merge.onCreate` 补充年龄和类型并创建顶点。

```groovy
import org.apache.tinkerpop.gremlin.process.traversal.Merge
import org.apache.tinkerpop.gremlin.structure.T

hercules = g.mergeV([(T.label): 'character', name: 'hercules'])
            .option(Merge.onCreate, [age: 30, type: 'demigod'])
            .next()
graph.tx().commit()
hercules
```

## 3 图查询示例（Gremlin / Cypher）

每组查询任选一种语言。在 Server 上执行 openCypher 时，每次向
[`POST /graphspaces/DEFAULT/graphs/hugegraph/cypher`](/cn/docs/language/cypher-compatibility/) 提交一条语句，
JSON 请求体示例为 `{"cypher":"MATCH (c:character) RETURN c.name"}`。

### 3.1 查找 Hercules 的祖父

```groovy {tab="Gremlin"}
g.V().hasLabel('character').has('name', 'hercules')
 .repeat(__.out('father')).times(2)
 .values('name')
```
```cypher {tab="Cypher"}
MATCH (:character {name: 'hercules'})-[:father]->(:character)-[:father]->(gf:character)
RETURN gf.name
```

预期结果：`saturn`。

### 3.2 按属性范围过滤

```groovy {tab="Gremlin"}
g.V().hasLabel('character').has('age', gt(100)).values('name')
```
```cypher {tab="Cypher"}
MATCH (c:character)
WHERE c.age > 100
RETURN c.name
```

预期结果：`jupiter`, `neptune`, `pluto`, `saturn`。

### 3.3 查找 Pluto 的同居者（排除自己）

```groovy {tab="Gremlin"}
g.V().hasLabel('character').has('name', 'pluto').as('x')
 .out('lives').in('lives').where(neq('x'))
 .values('name')
```
```cypher {tab="Cypher"}
MATCH (p:character {name: 'pluto'})-[:lives]->(:location)<-[:lives]-(other:character)
WHERE other <> p
RETURN other.name
```

预期结果：`cerberus`。

### 3.4 查询 Pluto 兄弟们的居住地

```groovy {tab="Gremlin"}
g.V().hasLabel('character').has('name', 'pluto')
 .out('brother').as('brother')
 .out('lives').as('place')
 .select('brother', 'place').by('name')
```
```cypher {tab="Cypher"}
MATCH (:character {name: 'pluto'})-[:brother]->(b:character)-[:lives]->(loc:location)
RETURN b.name AS brother, loc.name AS place
```

预期结果：`jupiter → sky`, `neptune → sea`。

## 下一步

- [HugeGraph-Hubble 可视化工作台](/cn/docs/quickstart/toolchain/hugegraph-hubble/) — 在 Web 界面管理 Schema、执行 Gremlin/Cypher 与 Text2GQL
- [Gremlin 语言指南](/cn/docs/language/hugegraph-gremlin/) 与 [OpenCypher 对照指南](/cn/docs/language/hugegraph-cypher/)
- [多语言客户端 SDK（Java / Python / Go）](/cn/docs/clients/client/)
- [SeaTunnel 3.0+ 数据导入与迁移](/cn/docs/quickstart/toolchain/import/hugegraph-seatunnel-connector/)
  与 [HugeGraph Loader](/cn/docs/quickstart/toolchain/hugegraph-loader/)
