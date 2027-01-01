---
title: "Graphspace API"
linkTitle: "Graphspace"
weight: 1
description: "Graphspace REST API: Multi-tenancy and resource isolation for creating, viewing, updating, and deleting graph spaces with prerequisites and constraints."
---

### 2.0 Graphspace

HugeGraph implements multi-tenancy through graph spaces, which isolate compute/storage resources per tenant.

**Prerequisites**

1. Graphspace currently only works in HStore mode.
2. In non-HStore mode you can only use the default graphspace `DEFAULT`; creating/deleting/updating other graphspaces is not supported.
3. Set `usePD=true` in `rest-server.properties` and `backend=hstore` in `hugegraph.properties`.
4. Production requires Server authentication and authorization, and `auth=true` for new graph spaces. Replace the public default administrator password `pa` configured by `auth.admin_pa`.
5. Every endpoint on this page requires PD mode. In standalone mode they answer `400` with the message `GraphSpace management is not supported in standalone mode`.

**Graphspace access in 1.8.0**

With Server authentication enabled, users can list and inspect only graphspaces whose metadata they can read.

- Server protects `DEFAULT` and all graphspaces with `auth=true`. System administrators, managers and members of the graphspace,
  and users with a space-wide `analyst` or `observer` role can read the protected graphspace’s metadata.
- Any authenticated user can read the metadata of a non-default graphspace with `auth=false`.

> [!WARNING]
> With Server authentication disabled, any client that can reach the Server can list all graphspaces and read their details, even when `auth=true`.
> In production, enable Server authentication and restrict access with the [IP allowlist](/docs/clients/restful-api/other/).

#### 2.0.1 Create a graphspace

##### Method & Url

```text
POST http://localhost:8080/graphspaces
```

##### Request Body

Note: CPU/memory and Kubernetes-related capabilities are not publicly available yet.

| Name                         | Required | Type    | Default | Range/Note                                                                     | Description                                                                       |
|------------------------------|----------|---------|---------|--------------------------------------------------------------------------------|-----------------------------------------------------------------------------------|
| name                         | Yes      | String  |         | Lowercase letters, digits, underscore; must start with a letter; max length 48 | Graphspace name                                                                   |
| nickname                     | No       | String  | name    | Must be unique among graphspaces                                               | Display name of the graphspace                                                    |
| description                  | No       | String  |         |                                                                                | Description                                                                       |
| cpu_limit                    | Yes      | Int     |         | > 0                                                                            | CPU cores for the graphspace                                                      |
| memory_limit                 | Yes      | Int     |         | > 0 (GB)                                                                       | Memory quota in GB                                                                |
| storage_limit                | Yes      | Int     |         | > 0                                                                            | Maximum disk usage, in GB                                                                |
| compute_cpu_limit            | No       | Int     | 0       | >= 0                                                                           | Extra HugeGraph-Computer CPU cores; falls back to `cpu_limit` if unset or 0       |
| compute_memory_limit         | No       | Int     | 0       | >= 0                                                                           | Extra HugeGraph-Computer memory in GB; falls back to `memory_limit` if unset or 0 |
| oltp_namespace               | No       | String  | ""      |                                                                                | Kubernetes namespace for OLTP HugeGraph-Server                                    |
| olap_namespace               | No       | String  | ""      | Resources are merged when identical to `oltp_namespace`                        | Kubernetes namespace for OLAP / HugeGraph-Computer                                |
| storage_namespace            | No       | String  | ""      |                                                                                | Kubernetes namespace for HugeGraph-Store                                          |
| operator_image_path          | No       | String  | ""      |                                                                                | HugeGraph-Computer operator image registry                                        |
| internal_algorithm_image_url | No       | String  | ""      |                                                                                | HugeGraph-Computer algorithm image registry                                       |
| max_graph_number             | No       | Int     | 100     | > 0                                                                            | Maximum number of graphs that can be created inside the graphspace                |
| max_role_number              | No       | Int     | 100     |                                                                                | Maximum number of roles that can be created inside the graphspace                 |
| auth                         | No       | Boolean | false   | true / false                                                                   | Whether to enable authentication for the graphspace                               |
| configs                      | No       | Map     |         |                                                                                | Additional configuration                                                          |
{.td-table--wide}

```json
{
  "name": "gs1",
  "description": "1st graph space",
  "max_graph_number": 100,
  "cpu_limit": 1000,
  "memory_limit": 8192,
  "storage_limit": 1000000,
  "max_role_number": 10,
  "auth": true,
  "configs": {}
}
```

##### Response Status

```json
201
```

##### Response Body

```json
{
  "name": "gs1",
  "nickname": "gs1",
  "description": "1st graph space",
  "cpu_limit": 1000,
  "memory_limit": 8192,
  "storage_limit": 1000000,
  "compute_cpu_limit": 0,
  "compute_memory_limit": 0,
  "oltp_namespace": "",
  "olap_namespace": "",
  "storage_namespace": "",
  "operator_image_path": "",
  "internal_algorithm_image_url": "",
  "max_graph_number": 100,
  "max_role_number": 10,
  "cpu_used": 0,
  "memory_used": 0,
  "storage_used": 0,
  "storage_used_kb": 0,
  "storage_percent": 0.0,
  "graph_number_used": 0,
  "role_number_used": 0,
  "auth": true,
  "creator": "admin",
  "create_time": "2024-05-01 12:00:00.000",
  "update_time": "2024-05-01 12:00:00.000"
}
```

#### 2.0.2 List visible graphspaces

The account in this example can read metadata only for `gs1`, so the list contains just `gs1`.
A system administrator also sees `DEFAULT` and any other graphspaces.

##### Method & Url

```text
GET http://localhost:8080/graphspaces
```

##### Response Status

```json
200
```

##### Response Body

```json
{
  "graphSpaces": [
    "gs1"
  ]
}
```

#### 2.0.3 Get graphspace details

##### Params

**Path parameters**

- graphspace: Graphspace name

##### Method & Url

```text
GET http://localhost:8080/graphspaces/gs1
```

##### Response Status

- `200 OK` returns the graphspace metadata.
- `403 Forbidden` means the authenticated caller cannot read this graphspace's metadata. The caller's `GET /graphspaces` list also omits it.

##### Response Body

```json
{
  "name": "gs1",
  "nickname": "gs1",
  "description": "1st graph space",
  "cpu_limit": 1000,
  "memory_limit": 8192,
  "storage_limit": 1000000,
  "compute_cpu_limit": 0,
  "compute_memory_limit": 0,
  "max_graph_number": 100,
  "max_role_number": 10,
  "cpu_used": 0,
  "memory_used": 0,
  "storage_used": 0,
  "storage_used_kb": 0,
  "storage_percent": 0.0,
  "graph_number_used": 0,
  "role_number_used": 0,
  "auth": true,
  "create_time": "2024-05-01 12:00:00.000",
  "update_time": "2024-05-01 12:00:00.000"
}
```

In 1.8.0, the detail endpoint omits DP credentials (`dp_username`, `dp_password`), creator, namespaces, image paths and custom configuration for all callers.
System administrators can use `GET /graphspaces/profile` to see the creator, namespaces and image paths.

#### 2.0.4 Update a graphspace

> `auth` cannot be changed once a graphspace is created.

> [!NOTE]
> **Dynamic Quota Update & Resource Enforcement**:
> - **Before updating quotas**, read the current values with `GET /graphspaces/{name}`. Even if you change only one quota, the `update` object in the `PUT` request
>   must include `name` and all five quota fields (`max_graph_number`, `max_role_number`, `cpu_limit`, `memory_limit` and `storage_limit`).
>   Send the current values for unchanged quotas. Omit namespace fields to keep their current values.
> - **Compute Limit Inheritance**: Setting `compute_cpu_limit: 0` or `compute_memory_limit: 0` (or omitting them on creation) means continuously
>   inheriting `cpu_limit` and `memory_limit`. Zero represents inheritance, not unlimited or zero allocation.
> - **Quota Enforcement**: Exceeding `max_graph_number` causes subsequent graph creations to fail with `reach graph limit`. Exceeding
>   `storage_limit` triggers PD storage enforcement, automatically marking all graphs in the space as `ReadOnly` until usage drops below the
>   quota on the next patrol cycle.
> - **High-Precision Storage Metric**: In addition to the integer GB `storage_used` field, responses provide `storage_used_kb` for precise sub-GB
>   tracking. `storage_percent` is calculated from this exact KB value.

##### Params

**Path parameter**

- graphspace: Graphspace name

**Request parameters**

- action: Must be `"update"`
- update: Container for the actual fields to update (see table below)

| Name                         | Required | Type   | Range/Note                                              | Description                                                                       |
|------------------------------|----------|--------|---------------------------------------------------------|-----------------------------------------------------------------------------------|
| name                         | Yes      | String | Must match the graphspace name in the path              | Graphspace name                                                                   |
| nickname                     | No       | String | Must be unique among graphspaces                        | Display name of the graphspace                                                    |
| description                  | No       | String |                                                         | Description                                                                       |
| cpu_limit                    | Yes      | Int    | > 0                                                     | CPU cores for OLTP HugeGraph-Server                                               |
| memory_limit                 | Yes      | Int    | > 0 (GB)                                                | Memory quota (GB) for OLTP HugeGraph-Server                                       |
| storage_limit                | Yes      | Int    | > 0                                                     | Maximum disk usage, in GB                                                                |
| compute_cpu_limit            | No       | Int    | >= 0                                                    | Extra HugeGraph-Computer CPU cores; falls back to `cpu_limit` if unset or 0       |
| compute_memory_limit         | No       | Int    | >= 0                                                    | Extra HugeGraph-Computer memory in GB; falls back to `memory_limit` if unset or 0 |
| oltp_namespace               | No       | String |                                                         | Kubernetes namespace for OLTP HugeGraph-Server                                    |
| olap_namespace               | No       | String | Resources are merged when identical to `oltp_namespace` | Kubernetes namespace for OLAP                                                     |
| storage_namespace            | No       | String |                                                         | Kubernetes namespace for HugeGraph-Store                                          |
| operator_image_path          | No       | String |                                                         | HugeGraph-Computer operator image registry                                        |
| internal_algorithm_image_url | No       | String |                                                         | HugeGraph-Computer algorithm image registry                                       |
| max_graph_number             | Yes      | Int    | > 0                                                     | Maximum number of graphs                                                          |
| max_role_number              | Yes      | Int    | > 0                                                     | Maximum number of roles                                                           |
{.td-table--wide}

##### Method & Url

```text
PUT http://localhost:8080/graphspaces/gs1
```

##### Request Body

```json
{
  "action": "update",
  "update": {
    "name": "gs1",
    "description": "1st graph space",
    "cpu_limit": 2000,
    "memory_limit": 40960,
    "storage_limit": 2048,
    "oltp_namespace": "hugegraph-server",
    "olap_namespace": "hugegraph-server",
    "storage_namespace": "hugegraph-server",
    "operator_image_path": "127.0.0.1/hugegraph-registry/hugegraph-computer-operator:3.1.1",
    "internal_algorithm_image_url": "127.0.0.1/hugegraph-registry/hugegraph-computer-algorithm:3.1.1",
    "max_graph_number": 1000,
    "max_role_number": 100
  }
}
```

##### Response Status

```json
200
```

##### Response Body

The update response reports `create_time` and `update_time` in milliseconds since the Unix epoch.

```json
{
  "name": "gs1",
  "nickname": "gs1",
  "description": "1st graph space",
  "cpu_limit": 2000,
  "memory_limit": 40960,
  "storage_limit": 2048,
  "oltp_namespace": "hugegraph-server",
  "olap_namespace": "hugegraph-server",
  "storage_namespace": "hugegraph-server",
  "operator_image_path": "127.0.0.1/hugegraph-registry/hugegraph-computer-operator:3.1.1",
  "internal_algorithm_image_url": "127.0.0.1/hugegraph-registry/hugegraph-computer-algorithm:3.1.1",
  "compute_cpu_limit": 0,
  "compute_memory_limit": 0,
  "max_graph_number": 1000,
  "max_role_number": 100,
  "cpu_used": 0,
  "memory_used": 0,
  "storage_used": 0,
  "storage_used_kb": 0,
  "storage_percent": 0.0,
  "graph_number_used": 0,
  "role_number_used": 0,
  "auth": true,
  "creator": "admin",
  "create_time": 1714564800000,
  "update_time": 1714566600000
}
```

#### 2.0.5 Delete a graphspace

##### Params

**Path parameter**

- graphspace: Graphspace name

##### Method & Url

```text
DELETE http://localhost:8080/graphspaces/gs1
```

##### Response Status

```json
204
```

> Warning: deleting a graphspace releases all resources that belong to it.

#### 2.0.6 List all graphspaces with their details

##### Params

**Query parameters**

- prefix: Return only the graphspaces whose name or nickname starts with this prefix

##### Method & Url

```text
GET http://localhost:8080/graphspaces/profile?prefix=gs1
```

##### Response Status

```json
200
```

##### Response Body

With Server authentication enabled, only system administrators can call `GET /graphspaces/profile`.
In this example, an administrator queries `gs1` after creating it and before updating it.
Unlike the detail endpoint, this endpoint also returns administrative fields such as the creator, namespaces and image paths.

- `authed` applies only to the caller. It does not indicate whether another user can read the metadata.
- `default` is always `false`, even for the default graphspace. Identify it by checking whether `name` is `DEFAULT`.

```json
[
  {
    "name": "gs1",
    "nickname": "gs1",
    "description": "1st graph space",
    "cpu_limit": 1000,
    "memory_limit": 8192,
    "storage_limit": 1000000,
    "compute_cpu_limit": 0,
    "compute_memory_limit": 0,
    "oltp_namespace": "",
    "olap_namespace": "",
    "storage_namespace": "",
    "operator_image_path": "",
    "internal_algorithm_image_url": "",
    "max_graph_number": 100,
    "max_role_number": 10,
    "cpu_used": 0,
    "memory_used": 0,
    "storage_used": 0,
    "storage_used_kb": 0,
    "storage_percent": 0.0,
    "graph_number_used": 0,
    "role_number_used": 0,
    "auth": true,
    "creator": "admin",
    "authed": true,
    "default": false,
    "create_time": "2024-05-01 12:00:00",
    "update_time": "2024-05-01 12:00:00"
  }
]
```

**Default roles**

Every graphspace carries four built-in roles, so that a user or a group can be given a whole set of permissions at once:

- `space`: manager of the graphspace, only an administrator may grant it
- `space_member`: member of the graphspace
- `analyst`: analyst of the graphspace
- `observer`: read-only role, it can be narrowed to a single graph by passing `graph`

`user` accepts either a user name or a group name. Whether the current user holds a default role can also be checked with `GET /graphspaces/{graphspace}/auth/managers/default`, see [Authentication API](./auth).

#### 2.0.7 Grant a default role

##### Params

**Path parameter**

- graphspace: Graphspace name

**Request parameters**

- user: User or group name, required
- role: One of `space`, `space_member`, `analyst`, `observer`, required
- graph: Graph name, optional, only taken into account with `role=observer`

##### Method & Url

```text
POST http://localhost:8080/graphspaces/gs1/role
```

##### Request Body

```json
{
  "user": "boss",
  "role": "analyst"
}
```

##### Response Status

```json
201
```

##### Response Body

`graph` is echoed back only when the role was granted on a single graph.

```json
{
  "user": "boss",
  "role": "analyst",
  "graphSpace": "gs1"
}
```

#### 2.0.8 Check a default role

##### Params

**Path parameter**

- graphspace: Graphspace name

**Query parameters**

- user: User or group name, required
- role: Default role name, required
- graph: Graph name, optional, only taken into account with `role=observer`

##### Method & Url

```text
GET http://localhost:8080/graphspaces/gs1/role?user=boss&role=analyst
```

##### Response Status

```json
200
```

##### Response Body

```json
{
  "check": true
}
```

#### 2.0.9 Revoke a default role

##### Params

**Path parameter**

- graphspace: Graphspace name

**Query parameters**

- user: User or group name, required
- role: Default role name, required
- graph: Graph name, optional, only taken into account with `role=observer`

##### Method & Url

```text
DELETE http://localhost:8080/graphspaces/gs1/role?user=boss&role=analyst
```

##### Response Status

```json
204
```

**Schema templates**

A schema template stores a Gremlin schema script under a name, so that a new graph can be initialized with it by passing `schema` when the graph is created, see [Graphs API](./graphs). A template can be updated or deleted by its creator, by a manager of the graphspace, or by an administrator.

#### 2.0.10 Create a schema template

##### Params

**Path parameter**

- graphspace: Graphspace name

**Request parameters**

- name: Template name, required
- schema: Gremlin schema script, required

##### Method & Url

```text
POST http://localhost:8080/graphspaces/gs1/schematemplates
```

##### Request Body

```json
{
  "name": "template1",
  "schema": "schema.propertyKey('name').asText().ifNotExist().create();"
}
```

##### Response Status

```json
201
```

##### Response Body

```json
{
  "name": "template1",
  "schema": "schema.propertyKey('name').asText().ifNotExist().create();",
  "creator": "admin",
  "create": "2024-05-01 12:00:00.000",
  "create_time": "2024-05-01 12:00:00.000",
  "update": "2024-05-01 12:00:00.000",
  "update_time": "2024-05-01 12:00:00.000"
}
```

#### 2.0.11 List the schema templates of a graphspace

##### Method & Url

```text
GET http://localhost:8080/graphspaces/gs1/schematemplates
```

##### Response Status

```json
200
```

##### Response Body

```json
{
  "schema_templates": [
    "template1"
  ]
}
```

#### 2.0.12 Get a schema template

##### Method & Url

```text
GET http://localhost:8080/graphspaces/gs1/schematemplates/template1
```

##### Response Status

```json
200
```

#### 2.0.13 Update a schema template

Only `schema` can be updated, the name of a template is fixed.

##### Method & Url

```text
PUT http://localhost:8080/graphspaces/gs1/schematemplates/template1
```

##### Request Body

```json
{
  "schema": "schema.propertyKey('age').asInt().ifNotExist().create();"
}
```

##### Response Status

```json
200
```

#### 2.0.14 Delete a schema template

##### Method & Url

```text
DELETE http://localhost:8080/graphspaces/gs1/schematemplates/template1
```

##### Response Status

```json
204
```
