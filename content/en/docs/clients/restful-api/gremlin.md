---
title: "Gremlin API"
linkTitle: "Gremlin"
weight: 14
description: "Gremlin REST API: Execute Gremlin graph traversal language scripts via HTTP interface."
---

## 8.1 Gremlin

> [!NOTE]
> For Gremlin traversal syntax, feature support, and upgrade notes, see the [Gremlin Query Language](/docs/language/hugegraph-gremlin/) guide.

> [!WARNING]
> **Use native query APIs safely in production**
>
> The flexibility of graph query languages such as Gremlin and Cypher can introduce security risks. **Do not expose native query endpoints directly to the public network.**
> In production, enable **[authentication and authorization](/docs/config/config-authentication/)**, maintain an **IP allowlist**, and grant minimum permissions.
> Executing Gremlin under an authorization policy requires **`EXECUTE`** permission. Standard Server configuration writes authentication-proxy authorization
> records to `audit-*.log`; retain these files and restrict read access. `auth.audit_log_rate` limits per-user output rather than serving as a dedicated audit-log on/off switch.

### 8.1.1 Send a Gremlin statement to HugeGraphServer (GET), synchronously

#### Params

| Parameter | Description |
|---|---|
| `gremlin` | The Gremlin statement to execute on HugeGraphServer. |
| `bindings` | Parameter bindings with string keys; accepted value types depend on the active script policy. Similar to MySQL prepared statements. |
| `language` | Statement language, defaulting to `gremlin-groovy`. |
| `aliases` | Aliases for existing variables in a graph space. |
{.fields}

This REST proxy cannot reliably carry a JSON-braced `aliases` parameter in GET queries. Current graph binding names contain hyphens and cannot be used directly as Groovy variables. This GET example uses a simple expression; use the POST example with aliases below to select a graph for traversal.

#### Method & Url

```text
curl --compressed --get \
  --data-urlencode "gremlin=1+1" \
  http://127.0.0.1:8080/gremlin
```

#### Response Status

```json
200
```

#### Response Body

```json
{
	"requestId": "<request_id>",
	"status": {"message": "", "code": 200, "attributes": {}},
	"result": {"data": [2], "meta": {}}
}
```

### 8.1.2 Send a Gremlin statement to HugeGraphServer (POST), synchronously

**Count vertices**

#### Runnable request

```bash
curl --compressed -sS -X POST http://127.0.0.1:8080/gremlin \
  -H 'Content-Type: application/json' \
  --data-binary '{"gremlin":"g.V().count()","aliases":{"g":"__g_DEFAULT-hugegraph"}}'
```

`/gremlin` is a top-level endpoint. The traversal source for graph `hugegraph` in graph space `DEFAULT` is `__g_DEFAULT-hugegraph`; `aliases` maps it to script variable `g`. Adjust the alias to the Server binding name for another graph or graph space. Batch responses can use gzip; curl `--compressed` decompresses them automatically.

Bindings are case-sensitive: `<space>-<graph>` selects the graph and `__g_<space>-<graph>` selects its traversal source.
There is no implicit global `g` on a multi-graph Server. `bindings` supplies query variables;
it does not register graphs, and an alias target cannot be the expression `graph.traversal()`.
For a legacy standalone graph without a GraphSpace, the bindings are `<graph>` and `__g_<graph>`.
For an authenticated Server, add its configured HTTP credentials, for example `-u "$HG_USER:$HG_PASSWORD"`.

The default synchronous Gremlin evaluation timeout is 30000 milliseconds, configured by `evaluationTimeout` in `gremlin-server.yaml`.
In policy mode, the synchronous budget is capped at **30 seconds**; a lower configured value still applies.
A whole-graph count can use a different execution path from a filtered label count. Do not infer label-scan latency from `g.V().count()`.
Submit queries that may exceed the synchronous limit as Server asynchronous tasks (see section 8.1.3 below).
Poll until `task_status` is terminal and inspect `task_result`; a task still marked `running` does not yet provide a completed count.
A Hubble transport timeout is separate from the Server evaluation timeout; increasing only one does not remove the other.

#### Response Status

```json
200
```

#### Response Body

```json
{
	"requestId": "<request_id>",
	"status": {"message": "", "code": 200, "attributes": {}},
	"result": {"data": [6], "meta": {}}
}
```

Vertex count depends on current graph data; `6` above is an example result.

> The response structure differs from the Vertex and Edge REST APIs; clients may need to parse it explicitly.

**Query edges**

#### Request Body

```json
{
	"gremlin": "g.E().hasLabel('created').limit(1)",
	"bindings": {},
	"language": "gremlin-groovy",
	"aliases": {
		"g": "__g_DEFAULT-hugegraph"
	}
}
```

#### Response Status

```json
200
```

#### Response Body

```json
{
	"requestId": "<request_id>",
	"status": {
		"message": "",
		"code": 200,
		"attributes": {}
	},
	"result": {
		"data": [{
			"id": "<edge_id>",
			"label": "created",
			"type": "edge",
			"outVLabel": "person",
			"inVLabel": "software",
			"outV": "<source_vertex_id>",
			"inV": "<target_vertex_id>",
			"properties": {
				"weight": 0.4,
				"date": "<date>"
			}
		}],
		"meta": {}
	}
}
```

Edge IDs, endpoints, and properties depend on current graph data.

### 8.1.3 Send a Gremlin statement to HugeGraphServer (POST), asynchronously

#### Method & Url

```text
POST http://localhost:8080/graphspaces/DEFAULT/graphs/hugegraph/jobs/gremlin
```

**Query vertices**

#### Request Body

```json
{
	"gremlin": "g.V('1:marko')",
	"bindings": {},
	"language": "gremlin-groovy"
}
```

> [!NOTE]
> Asynchronous requests reject non-empty `aliases`; an empty object or `null` is accepted. The URL selects the graph, and Server binds `graph` and `g` for it.
> In policy mode, `task.gremlin_timeout` controls the asynchronous execution budget (default **300 seconds**, range **1–86400 seconds**).

#### Response Status

```json
201
```

#### Response Body

```json
{
	"task_id": 1
}
```

Note:

> Query task status with `GET http://localhost:8080/graphspaces/DEFAULT/graphs/hugegraph/tasks/1`, where `1` is the task ID. See the [asynchronous task REST API](./task).

**Query edges**

#### Request Body

```json
{
	"gremlin": "g.E().hasLabel('created').limit(1)",
	"bindings": {},
	"language": "gremlin-groovy"
}
```

#### Response Status

```json
201
```

#### Response Body

```json
{
	"task_id": 2
}
```

Note:

> Query task status with `GET http://localhost:8080/graphspaces/DEFAULT/graphs/hugegraph/tasks/2`, where `2` is the task ID. See the [asynchronous task REST API](./task).
