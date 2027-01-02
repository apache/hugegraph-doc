---
title: "Task API"
linkTitle: "Task"
weight: 13
description: "Task REST API: Query and manage asynchronous task execution status for long-running operations like index rebuilding and graph traversals."
---

## 7.1 Task

Poll until `task_status` is terminal before reading `task_result`; `running` does not mean the task has completed.
A Hubble transport timeout is separate from the Server evaluation timeout; increasing only one does not remove the other.
Do not pass Hubble-wrapped task IDs (which may be mapped to negative IDs) directly to Server native `/tasks/{id}`.

> Sections 7.1.1 and 7.1.2 show responses for legacy tasks. For new Gremlin job requests, see the [Gremlin API](/docs/clients/restful-api/gremlin).

### 7.1.1 List all async tasks in graph

#### Params

| Parameter | Description |
|---|---|
| `status` | Task status: `NEW`, `SCHEDULING`, `SCHEDULED`, `QUEUED`, `RESTORING`, `RUNNING`, `SUCCESS`, `CANCELLING`, `CANCELLED`, `FAILED`, `HANGING`, or `DELETING`, case-insensitive. |
| `ids` | Task IDs to query; may be repeated. Cannot be combined with `status` or `page`; ignores `limit`. |
| `limit` | Maximum tasks to return; defaults to `100`. |
| `page` | Pagination token; when supplied, the response includes a `page` field for the next page. |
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
> The list endpoint serializes task summaries using `asMap(false)` and omits `task_result`, `task_callable`, and `task_input`.
> Use the single-task details endpoint in 7.1.2 to read those fields.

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

### 7.1.2 View the details of an async task

#### Params

| Parameter | Description |
|---|---|
| `with_result` | Whether to load the task result; defaults to `true`. |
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

### 7.1.3 Delete task information of an async task,**won't delete the task itself**

#### Params

| Parameter | Description |
|---|---|
| `force` | Whether to delete a task that is still running; defaults to `false`. |
{.fields}

Task-record deletion is separate from graph deletion. For graph maintenance, follow the stop-write and task-drain requirements in the [graph
API](/docs/clients/restful-api/graphs/).

#### Method & Url

```text
DELETE http://localhost:8080/graphspaces/DEFAULT/graphs/hugegraph/tasks/2
```

#### Response Status

```json
204
```

### 7.1.4 Cancel an async task, **the task should be able to be canceled**

Use the ID of a still-running task (for example, one submitted through the [Gremlin API](/docs/clients/restful-api/gremlin)).

#### Method & Url

```text
PUT http://localhost:8080/graphspaces/DEFAULT/graphs/hugegraph/tasks/2?action=cancel
```

#### Response Status

```json
202
```

Cancelling a task that is already completed or already cancelling returns `400`.

#### Response Body

The whole task object is returned, with `task_status` set to `cancelling` or `cancelled`:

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

Schedules an OLAP algorithm as an asynchronous task inside the server. The task id in the response can be followed with the Task API above.

> [!NOTE]
> When [authentication and authorization](/docs/config/config-authentication/) are enabled, submitting an algorithm job requires **read** permission
> for the target graph, plus task **write** and **`EXECUTE`** permissions.

#### Params

| Parameter | Type | Description |
|---|---|---|
| `graphspace` | Path | Graph space name |
| `graph` | Path | Graph name |
| `name` | Path | Algorithm name. The registered algorithms are `count_vertex`, `count_edge`, `degree_centrality`, `stress_centrality`, `betweenness_centrality`, `closeness_centrality`, `eigenvector_centrality`, `triangle_count`, `cluster_coefficient`, `lpa`, `louvain`, `weak_connected_component`, `fusiform_similarity`, `rings`, `k_core`, `page_rank` and `subgraph_stat`. An unknown name returns `404`. |
{.fields}

#### Method & Url

```text
POST http://localhost:8080/graphspaces/DEFAULT/graphs/hugegraph/jobs/algorithm/page_rank
```

#### Request Body

The body is the parameter map of the algorithm, and each algorithm validates its own parameters.
Pass `{}` only when all parameters have defaults or are optional; some algorithms require parameters, such as `subgraph` for `subgraph_stat`.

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

Schedules a HugeGraph-Computer job as an asynchronous task. The computer job runs outside the server, see [HugeGraph-Computer](/docs/quickstart/computing/hugegraph-computer).

#### Params

| Parameter | Type | Description |
|---|---|---|
| `graphspace` | Path | Graph space name |
| `graph` | Path | Graph name |
| `name` | Path | Computer name. The registered computers are `page_rank`, `weak_connected_component`, `lpa`, `triangle_count` and `louvain`. An unknown name returns `404`. |
{.fields}

#### Method & Url

```text
POST http://localhost:8080/graphspaces/DEFAULT/graphs/hugegraph/jobs/computer/page_rank
```

#### Request Body

The body is the parameter map of the computer job. Pass `{}` to run with the defaults.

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

Python callers: use `client.olap()` for asynchronous full-graph jobs and `client.traverser()`/`client.rank()` for immediate OLTP queries.
See the [Python Client Guide](/docs/clients/client/hugegraph-client-python/).
