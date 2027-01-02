---
title: "Task API"
linkTitle: "Task"
weight: 13
description: "Task（任务管理）REST 接口:查询和管理异步任务的执行状态,如索引重建、图遍历等长时任务。"
---

## 7.1 Task

轮询到 `task_status` 为终态后再读取 `task_result`；`running` 不表示任务已经完成。
Hubble 客户端传输超时与 Server 执行超时是不同限制，仅调整其中一个不会移除另一个。
不要把 Hubble 封装的任务 ID（可能映射为负数）直接传给 Server 原生 `/tasks/{id}`。

> 7.1.1 和 7.1.2 的响应示例展示的是此前提交的旧任务。新的 Gremlin 任务请求格式请参见 [Gremlin API](/cn/docs/clients/restful-api/gremlin)。

### 7.1.1 列出某个图中全部的异步任务

#### Params

| 参数 | 说明 |
|---|---|
| `status` | 异步任务的状态，取值为 `NEW`、`SCHEDULING`、`SCHEDULED`、`QUEUED`、`RESTORING`、`RUNNING`、`SUCCESS`、`CANCELLING`、`CANCELLED`、`FAILED`、`HANGING`、`DELETING` 之一，不区分大小写 |
| `ids` | 需要查询的任务 id，可以重复传多个。不能与 `status` 或 `page` 同时使用，并且会忽略 `limit` |
| `limit` | 返回异步任务数目上限，默认为 `100` |
| `page` | 分页的页标记，传该参数时响应中会带上下一页的 `page` 字段 |
{.fields}

#### Method & Url

```text
GET http://localhost:8080/graphspaces/DEFAULT/graphs/hugegraph/tasks?status=success
```

#### Response Status

```json
200
```

#### Response Body

> [!NOTE]
> 列表接口内部以 `asMap(false)` 序列化任务摘要，**不包含** `task_result`、`task_callable` 与 `task_input` 字段；如需读取这些字段，请调用下方 `7.1.2` 单任务详情接口。

```json
{
	"tasks": [{
		"task_name": "hugegraph.traversal().V()",
		"task_progress": 0,
		"task_create": 1532943976585,
		"task_status": "success",
		"task_update": 1532943976736,
		"task_retries": 0,
		"id": 2,
		"task_type": "gremlin"
	}]
}
```

### 7.1.2 查看某个异步任务的信息

#### Params

| 参数 | 说明 |
|---|---|
| `with_result` | 是否加载任务的结果，默认为 `true` |
{.fields}

#### Method & Url

```text
GET http://localhost:8080/graphspaces/DEFAULT/graphs/hugegraph/tasks/2
```

#### Response Status

```json
200
```

#### Response Body

```json
{
	"task_name": "hugegraph.traversal().V()",
	"task_progress": 0,
	"task_create": 1532943976585,
	"task_status": "success",
	"task_update": 1532943976736,
	"task_result": "0",
	"task_retries": 0,
	"id": 2,
	"task_type": "gremlin",
	"task_callable": "org.apache.hugegraph.api.job.GremlinAPI$GremlinJob",
	"task_input": "{\"gremlin\":\"hugegraph.traversal().V()\",\"bindings\":{},\"language\":\"gremlin-groovy\",\"aliases\":{\"hugegraph\":\"graph\"}}"
}
```

### 7.1.3 删除某个异步任务信息，**不删除异步任务本身**

#### Params

| 参数 | 说明 |
|---|---|
| `force` | 任务仍在运行时是否强制删除，默认为 `false` |
{.fields}

任务记录删除与删图是不同操作。图维护须遵守[图 API](/cn/docs/clients/restful-api/graphs/)中的停写和任务清理要求。

#### Method & Url

```text
DELETE http://localhost:8080/graphspaces/DEFAULT/graphs/hugegraph/tasks/2
```

#### Response Status

```json
204
```

### 7.1.4 取消某个异步任务，**该异步任务必须具有处理中断的能力**

请使用仍在运行中的任务 ID（例如通过 [Gremlin API](/cn/docs/clients/restful-api/gremlin) 提交的任务）。

#### Method & Url

```text
PUT http://localhost:8080/graphspaces/DEFAULT/graphs/hugegraph/tasks/2?action=cancel
```

#### Response Status

```json
202
```

对已经完成或者正在取消中的任务发起取消会返回 `400`。

#### Response Body

返回整个任务对象，其中 `task_status` 为 `cancelling` 或 `cancelled`：

```json
{
	"task_name": "<running_task>",
	"task_progress": 0,
	"task_create": 1532943976585,
	"task_status": "cancelling",
	"task_update": 1532943977001,
	"task_retries": 0,
	"id": 2,
	"task_type": "gremlin",
	"task_callable": "org.apache.hugegraph.api.job.GremlinAPI$GremlinJob"
}
```

## 7.2 Algorithm Job

在服务内部以异步任务的方式调度一个 OLAP 算法，返回的 task id 可以用上面的 Task API 跟踪。

> [!NOTE]
> 开启[认证与授权](/cn/docs/config/config-authentication/)时，提交算法任务需要目标图的 **read**、任务 **write** 以及任务 **`EXECUTE`** 授权。

#### Params

| 参数 | 类型 | 说明 |
|---|---|---|
| `graphspace` | 路径参数 | 图空间名称 |
| `graph` | 路径参数 | 图名称 |
| `name` | 路径参数 | 算法名称，已注册的算法有 `count_vertex`、`count_edge`、`degree_centrality`、`stress_centrality`、`betweenness_centrality`、`closeness_centrality`、`eigenvector_centrality`、`triangle_count`、`cluster_coefficient`、`lpa`、`louvain`、`weak_connected_component`、`fusiform_similarity`、`rings`、`k_core`、`page_rank` 和 `subgraph_stat`。名称不存在时返回 `404` |
{.fields}

#### Method & Url

```text
POST http://localhost:8080/graphspaces/DEFAULT/graphs/hugegraph/jobs/algorithm/page_rank
```

#### Request Body

请求体是算法的参数集合，每个算法各自校验自己的参数。仅当该算法的所有参数均有默认值或可选时才可传 `{}`；部分算法存在必填参数（例如 `subgraph_stat` 要求提供 `subgraph`）。

```json
{
    "alpha": 0.15,
    "times": 10
}
```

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

## 7.3 Computer Job

以异步任务的方式调度一个 HugeGraph-Computer 作业。该作业在服务外部执行，参见 [HugeGraph-Computer](/cn/docs/quickstart/computing/hugegraph-computer)。

#### Params

| 参数 | 类型 | 说明 |
|---|---|---|
| `graphspace` | 路径参数 | 图空间名称 |
| `graph` | 路径参数 | 图名称 |
| `name` | 路径参数 | 算法名称，已注册的有 `page_rank`、`weak_connected_component`、`lpa`、`triangle_count` 和 `louvain`。名称不存在时返回 `404` |
{.fields}

#### Method & Url

```text
POST http://localhost:8080/graphspaces/DEFAULT/graphs/hugegraph/jobs/computer/page_rank
```

#### Request Body

请求体是作业的参数集合，传 `{}` 表示全部使用默认值。

```json
{}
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

Python 调用方：异步全图任务使用 `client.olap()`，立即返回的 OLTP 查询使用 `client.traverser()` 或 `client.rank()`，
详见 [Python 客户端指南](/cn/docs/clients/client/hugegraph-client-python/)。
