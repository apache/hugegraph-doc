---
title: "HugeGraph Cypher"
linkTitle: "Cypher 查询语言"
weight: 2
---

## 概述

HugeGraph 支持 [Cypher](https://opencypher.org/) —— 最初由 Neo4j 创建、并由 [openCypher](https://github.com/opencypher/openCypher) 标准化的声明式图查询语言。Gremlin 是命令式的遍历语言，而 Cypher
只需描述想要的图模式（`MATCH`、`WHERE`、`RETURN`），由引擎决定如何执行。

HugeGraph 实现了对 [openCypher 9](https://opencypher.org/) 语法子集的支持，查询语句在服务端解析并无缝对接底层 TinkerPop 图遍历引擎。因此开发者可以使用直观的模式匹配语法，快速完成图数据的检索与写入。完整支持矩阵与限制参见 [Cypher 兼容性](/cn/docs/language/cypher-compatibility/)。

## 何时用 Cypher、何时用 Gremlin

| 适合用 Cypher | 适合用 Gremlin |
|---|---|
| 正在从 Neo4j 迁移，或已熟悉 Cypher | 需要 HugeGraph 的完整功能面 |
| 需要声明式模式匹配（`MATCH (a)-[:KNOWS]->(b)`） | 需要精细的遍历控制、自定义步骤或 lambda |
| 查询以读模式和投影为主 | 需要图算法、OLAP 或 Cypher 未暴露的功能 |
{.wide}

凡是 Cypher 表达不了的，等价的 [Gremlin 查询](/cn/docs/language/hugegraph-gremlin/) 总是可用 —— 下文示例同时给出两种写法。

## 调用 Cypher API

Cypher 语句通过 HugeGraph Server 的 REST 端点提交：

```http
GET  /graphspaces/{graphspace}/graphs/{graph}/cypher?cypher={statement}
POST /graphspaces/{graphspace}/graphs/{graph}/cypher
```

当服务端开启鉴权时，Cypher 请求需要携带 `Authorization` 请求头，支持 `Authorization: Basic ...`（标准 RFC 4648 Base64 编码，如 `curl -u`）或 `Authorization: Bearer <token>`（未携带认证信息的请求返回 `401`）。请使用 `bin/enable-auth.sh` 统一配置 **REST 与 Gremlin** 鉴权；仅开启 REST 鉴权不会保护 Cypher 实际执行的 Gremlin 端点，且不支持“REST 关闭、Gremlin 开启”的混合模式。执行前请先参阅[鉴权配置指南](/cn/docs/config/config-authentication/)（注意既有备份、多图配置及额外图的限制），启用后请同时用无凭证请求返回 `401`、带凭证请求成功分别验证 **Cypher 接口与直接 `/gremlin` 端点**均已受保护。服务端未开启鉴权时无需携带此头。
完整请求/响应格式见 [Cypher REST API 参考](/cn/docs/clients/restful-api/cypher/)。

示例（GET 不支持绑定参数 map，参数化查询请使用 JSON POST）：

```bash {tab="参数化 POST"}
curl -X POST \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"cypher":"MATCH (n:person) WHERE n.name = $name RETURN n.name LIMIT 10","parameters":{"name":"marko"}}' \
  "http://localhost:8080/graphspaces/DEFAULT/graphs/hugegraph/cypher"
```
```bash {tab="GET"}
curl -H "Authorization: Bearer $TOKEN" \
  "http://localhost:8080/graphspaces/DEFAULT/graphs/hugegraph/cypher?cypher=MATCH%20(n:person)%20RETURN%20n.name%20LIMIT%2010"
```

Java 客户端使用 `CypherManager`（见 [hugegraph-client](/cn/docs/clients/client/hugegraph-client/)）：

```java
ResultSet resultSet = hugeClient.cypher().execute("MATCH (n:person) RETURN n.name LIMIT 10");
```

## 基础示例

以下示例基于包含 `person`（属性 `name`、`age`、`city`）和 `knows` 边的图模型。
执行前请注意：
- 属性过滤谓词（如 `WHERE n.age > 30`）通常需要对应的索引覆盖（如在 `person.age` 上建立 `RANGE` 索引）。
- 若顶点标签采用 `PRIMARY_KEY` 策略或定义了非空属性，创建数据时需为必填属性和主键赋值；建议先分别创建顶点再建立关联边。

### 查询 — MATCH / WHERE / RETURN

```cypher
// 所有名为 "marko" 的 person
MATCH (n:person) WHERE n.name = 'marko' RETURN n
```

```cypher
// 投影 + 排序 + 限制条数
MATCH (n:person)
WHERE n.age > 30
RETURN n.name AS name, n.age AS age
ORDER BY age DESC
LIMIT 10
```

```cypher
// 关系模式
MATCH (a:person)-[:knows]->(b:person)
WHERE a.name = 'marko'
RETURN b.name AS friend
```

### 创建 — CREATE

```cypher
// 创建顶点
CREATE (n:person {name: 'alice', age: 32, city: 'beijing'})
```

```cypher
// 先创建两个顶点，再创建它们之间的边（每条语句单独作为一次请求发送）
CREATE (:person {name: 'bob'})
CREATE (:person {name: 'carol'})
MATCH (a:person), (b:person)
WHERE a.name = 'bob' AND b.name = 'carol'
CREATE (a)-[:knows]->(b)
```

### 更新 — SET / REMOVE

```cypher
MATCH (n:person) WHERE n.name = 'alice'
SET n.age = 33
REMOVE n.city
```

### 删除 — DELETE / DETACH DELETE

```cypher
// 删除边
MATCH (a:person)-[r:knows]->(b:person)
WHERE a.name = 'bob' AND b.name = 'carol'
DELETE r
```

```cypher
// 删除顶点及其所有边
MATCH (n:person) WHERE n.name = 'alice'
DETACH DELETE n
```

### 聚合

```cypher
// 总数
MATCH (n:person) RETURN count(n) AS total
```

```cypher
// 按城市分组计数
MATCH (n:person) RETURN n.city AS city, count(*) AS cnt ORDER BY cnt DESC
```

## 等价的 Gremlin 写法

每条 Cypher 语句在内部都会被翻译为 Gremlin。当某个 Cypher 特性不受支持时，可直接编写遍历：

| Cypher | 等价 Gremlin |
|---|---|
| `MATCH (n:person) WHERE n.name='marko' RETURN n` | `g.V().hasLabel('person').has('name','marko')` |
| `MATCH (a)-[:knows]->(b) RETURN b` | `g.V().out('knows')` |
| `CREATE (n:person {name:'x'})` | `g.addV('person').property('name','x')` |
| `MATCH (n) DETACH DELETE n` | `g.V().drop()` |
| `MATCH (n:person) RETURN count(n)` | `g.V().hasLabel('person').count()` |
{.wide}

> [!TIP]
> 可使用 `EXPLAIN MATCH (n:person) RETURN n` 查看对应的底层 Gremlin 遍历语句（位于返回结果的 `translation` 字段中），方便对照编写等价写法。`PROFILE` 暂不受支持。

## 使用限制

- **参数化查询规则**：参数通过 JSON POST 请求体传递（`{"cypher": "...", "parameters": {...}}`，最多支持 16 个顶层参数；更多属性可放入 Map 对象并显式引用）。参数作为绑定值发送，不会拼接到查询语句中。`GET` 不支持参数 map，请勿传递 `?parameters=...`。省略 `parameters` 视为空 map，但 `parameters` 字段**本身**不能为 `null`、数组或标量（否则被 HTTP 请求校验拒绝）；单个参数值允许显式传 `null`。引用了未声明的 `$param` 会在执行前失败。
- **简单 `CASE` 表达式**：内置翻译器不支持简单 `CASE expression WHEN ...`（会返回提及 `TraversalOptionParent$Pick` 的 `ExecutionError`）。请改写为搜索式 `CASE WHEN ...`，例如 `CASE WHEN a.k = 5 THEN 'five' ELSE 'other' END`。
- **高级语法覆盖边界**：部分高级 openCypher 语法（如 map projection、部分复杂函数）当前暂不支持，未支持的结构会在解析校验阶段报错。
- **过程调用**：HugeGraph 的图分析算法（最短路径、k-out、PersonalRank 等）通过独立的 [Traverser REST API](/cn/docs/clients/restful-api/traverser/) 或 Gremlin 提供，未暴露为 Cypher `CALL` 过程。
- **单请求单语句**：每次请求仅支持执行一条 Cypher 语句，不支持多语句复合脚本。

> [!NOTE]
> **错误处理响应约定**
>
> - **查询提交/执行失败（Cypher 客户端内）：** 返回 **HTTP `200` 且 `status.code = 400`**，调用方必须检查响应体中的 `status.code`，不能仅依赖 HTTP 状态码。结构化错误详情位于 `status.attributes.errors`（含 `code`、`message` 与 `hint`；未映射元数据时 `attributes` 可能为空）。
> - **请求校验、鉴权及其他 HTTP 层错误：** 与上述响应信封相互独立，不一定返回 `status.attributes.errors`。

遇到功能缺口时，等价的 Gremlin 写法是官方推荐的替代方案。

## 延伸阅读

- [Cypher REST API 参考](/cn/docs/clients/restful-api/cypher/)
- [Cypher 兼容性说明](/cn/docs/language/cypher-compatibility/)
- [Gremlin 查询语言](/cn/docs/language/hugegraph-gremlin/)
- [openCypher 官方规范](https://opencypher.org/)

