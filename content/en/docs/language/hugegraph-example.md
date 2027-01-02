---
title: "Your first graph query"
linkTitle: "First graph query"
weight: 5
description: "Model a family tree in HugeGraph, add 12 vertices and 17 edges, and compare Gremlin 3.8 and openCypher queries."
---

Who is Hercules’s grandfather? Build a small graph of Greek mythology and follow two `father` edges to find out.

## 1 Graph model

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

| Vertex label | ID strategy and primary key | Properties |
| --- | --- | --- |
| `character` | `PRIMARY_KEY` (`name`) | `name` (text), `age` (int, optional), `type` (text) |
| `location` | `PRIMARY_KEY` (`name`) | `name` (text) |

| Edge label | Source → target | Properties |
| --- | --- | --- |
| `father`, `mother`, `brother`, `pet` | `character` → `character` | — |
| `battled` | `character` → `character` | `time` (int) |
| `lives` | `character` → `location` | `reason` (text, optional) |

> [!TIP]
> Each standard edge label accepts exactly one source and target label pair. Use one `.link()` call per label.
> With `.primaryKeys("name")`, equality on the vertex label and full primary key needs no extra index.
> The range query on `character.age` uses the `characterByAge` range index.

## 2 Create the schema and load the graph

Start with an empty graph. Choose one setup and use the same graph throughout.

- **Server** — Use the [Schema REST API](/docs/clients/restful-api/schema/) tab for `hugegraph` in graph space `DEFAULT`.
  Send Gremlin scripts to [POST `/gremlin`](/docs/clients/restful-api/gremlin/) with `"aliases":{"graph":"DEFAULT-hugegraph","g":"__g_DEFAULT-hugegraph"}`.
  Include the `Authorization` header when authentication is enabled.
- **Local** — Use an offline [Gremlin Console](/docs/clients/gremlin-console/) with `graph` open and `g = graph.traversal()`.
  Run the Groovy blocks as scripts. The bundled `scripts/example.groovy` also loads its own sample data.

### 2.1 Create the schema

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

### 2.2 Add vertices and edges

Run the entire block in one transaction. It adds 12 vertices and 17 directed edges.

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

### 2.3 Optional Gremlin 3.8 upsert

Run this separately. It returns the existing Hercules unchanged. If the vertex is missing, `Merge.onCreate` supplies its age and type.

```groovy
import org.apache.tinkerpop.gremlin.process.traversal.Merge
import org.apache.tinkerpop.gremlin.structure.T

hercules = g.mergeV([(T.label): 'character', name: 'hercules'])
            .option(Merge.onCreate, [age: 30, type: 'demigod'])
            .next()
graph.tx().commit()
hercules
```

## 3 Query the graph

Choose Gremlin or openCypher for each question. On Server, send one Cypher statement per request to
[`POST /graphspaces/DEFAULT/graphs/hugegraph/cypher`](/docs/language/cypher-compatibility/)
in a JSON body such as `{"cypher":"MATCH (c:character) RETURN c.name"}`.

### 3.1 Who is Hercules’s grandfather?

```groovy {tab="Gremlin"}
g.V().hasLabel('character').has('name', 'hercules')
 .repeat(__.out('father')).times(2)
 .values('name')
```
```cypher {tab="Cypher"}
MATCH (:character {name: 'hercules'})-[:father]->(:character)-[:father]->(gf:character)
RETURN gf.name
```

Expected result — `saturn`.

### 3.2 Which characters are over 100 years old?

```groovy {tab="Gremlin"}
g.V().hasLabel('character').has('age', gt(100)).values('name')
```
```cypher {tab="Cypher"}
MATCH (c:character)
WHERE c.age > 100
RETURN c.name
```

Expected result — `jupiter`, `neptune`, `pluto`, `saturn`.

### 3.3 Who lives with Pluto?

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

Expected result — `cerberus`.

### 3.4 Where do Pluto’s brothers live?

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

Expected result — `jupiter → sky`, `neptune → sea`.

## Next steps

- Explore the graph in [HugeGraph-Hubble](/docs/quickstart/toolchain/hugegraph-hubble/).
- Compare [Gremlin traversals](/docs/language/hugegraph-gremlin/) and [openCypher patterns](/docs/language/hugegraph-cypher/).
- Connect an application with the [Java, Python or Go SDK](/docs/clients/client/).
- Import data with [SeaTunnel 3.0+](/docs/quickstart/toolchain/import/hugegraph-seatunnel-connector/)
  or [HugeGraph Loader](/docs/quickstart/toolchain/hugegraph-loader/).
