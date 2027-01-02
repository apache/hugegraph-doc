---
title: "Gremlin API"
linkTitle: "Gremlin"
weight: 14
description: "Gremlin（图查询语言）REST 接口:通过 HTTP 接口执行 Gremlin 图遍历查询语言脚本。"
---

## 8.1 Gremlin

> [!NOTE]
> Gremlin 遍历语法、特性支持与升级说明请查阅 [图查询语言 - Gremlin](/cn/docs/language/hugegraph-gremlin/)。

> [!WARNING]
> **生产环境下安全使用原生查询接口**
>
> 图查询语言 (如 Gremlin/Cypher) 本身的灵活性会带来一些潜在的安全隐患。为了保障核心安全，**请避免直接在公网环境暴露任何相关的原生查询接口**。
> 生产环境必须开启 **[鉴权体系 (Auth)](/cn/docs/config/config-authentication/)**、启用并维护 **IP 白名单**，并按最小权限控制用户可执行的操作（鉴权策略下执行 Gremlin 需要 **`EXECUTE`** 授权）。Server 标准配置会把鉴权代理的授权记录写入 `audit-*.log`；必须保留并限制其读取权限。`auth.audit_log_rate` 只限制每用户日志输出速率，不是审计日志的启停开关。

### 8.1.1 向 HugeGraphServer 发送 gremlin 语句（GET），同步执行

#### Params

| 参数 | 说明 |
|---|---|
| `gremlin` | 要发送给 `HugeGraphServer` 执行的 `gremlin` 语句 |
| `bindings` | 用来绑定参数，key 是字符串，value 是绑定的参数值（实际可接受的类型范围取决于当前脚本策略），功能类似于 MySQL 的 Prepared Statement |
| `language` | 发送语句的语言类型，默认为 `gremlin-groovy` |
| `aliases` | 为存在于图空间的已有变量添加别名 |
{.fields}

此 REST 代理的 GET 查询不能可靠地传递含 JSON 花括号的 aliases 参数；当前图绑定名带连字符，也不能直接作为 Groovy 变量。以下用简单表达式示范 GET。需要选择图执行遍历时，请使用下方带 aliases 的 POST 示例。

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

### 8.1.2 向 HugeGraphServer 发送 gremlin 语句（POST），同步执行

**查询顶点数**

#### 可执行请求命令

```bash
curl --compressed -sS -X POST http://127.0.0.1:8080/gremlin \
  -H 'Content-Type: application/json' \
  --data-binary '{"gremlin":"g.V().count()","aliases":{"g":"__g_DEFAULT-hugegraph"}}'
```

`/gremlin` 是顶层接口。图空间 `DEFAULT` 中图 `hugegraph` 对应的 traversal source 名为 `__g_DEFAULT-hugegraph`，请求通过 `aliases` 映射为脚本中的 `g`。若使用不同图空间或图名，应按 Server 绑定名调整 alias。批量结果可能以 gzip 返回，curl 使用 `--compressed` 可自动解压。

绑定名区分大小写：`<space>-<graph>` 是图，`__g_<space>-<graph>` 是遍历源。多图 Server 没有隐含的全局 `g`。
`bindings` 用于查询变量，不能注册图；alias 目标也不能写成 `graph.traversal()` 表达式。
没有 GraphSpace 的旧版独立图使用 `<graph>` 与 `__g_<graph>`。Server 启用鉴权时，补充配置要求的 HTTP 凭据，例如 `-u "$HG_USER:$HG_PASSWORD"`。

同步 Gremlin 默认执行上限为 30000 毫秒，由 `gremlin-server.yaml` 的 `evaluationTimeout` 配置；在策略模式下同步预算上限为 **30 秒**（更小的配置值仍会生效）。
全图计数与按标签过滤计数可能走不同执行路径，不能用 `g.V().count()` 的耗时推断标签扫描耗时。
可能超过同步限制的查询应提交 Server 异步任务（见下文 8.1.3 节）。
轮询到 `task_status` 为终态后再读取 `task_result`；`running` 不表示计数已经完成。
Hubble 客户端传输超时与 Server 执行超时是不同限制，仅调整其中一个不会移除另一个。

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

顶点数取决于当前图中的数据；上面的 `6` 仅为示例结果。

> 响应体的结构与其他 Vertex 或 Edge 的 RESTful API 的结构有区别，用户可能需要自行解析。

**查询边**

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

边 ID、端点和属性值取决于当前图中的数据。

### 8.1.3 向 HugeGraphServer 发送 gremlin 语句（POST），异步执行

#### Method & Url

```text
POST http://localhost:8080/graphspaces/DEFAULT/graphs/hugegraph/jobs/gremlin
```

**查询顶点**

#### Request Body

```json
{
	"gremlin": "g.V('1:marko')",
	"bindings": {},
	"language": "gremlin-groovy"
}
```

> [!NOTE]
> 异步请求不能传入非空的 `aliases` 字段（空对象或 `null` 可接受，非空会被拒绝）。目标图由 URL 指定，Server 会为该图绑定 `graph` 和 `g`。策略模式下，异步执行时间预算由 `task.gremlin_timeout` 控制（默认 **300 秒**，范围 **1–86400 秒**）。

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

注：

> 可以通过`GET http://localhost:8080/graphspaces/DEFAULT/graphs/hugegraph/tasks/1`（其中"1"是 task_id）来查询异步任务的执行状态，更多[异步任务 RESTful API](./task)

**查询边**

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

注：

> 可以通过`GET http://localhost:8080/graphspaces/DEFAULT/graphs/hugegraph/tasks/2`（其中"2"是 task_id）来查询异步任务的执行状态，更多[异步任务 RESTful API](./task)
