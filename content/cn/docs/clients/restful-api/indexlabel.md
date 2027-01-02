---
title: "IndexLabel API"
linkTitle: "IndexLabel"
weight: 5
description: "IndexLabel（索引标签）REST 接口:为顶点和边的属性创建索引,加速基于属性的查询和过滤操作。"
---

## 1.5 IndexLabel

假设已经创建好了 1.1.3 中的 PropertyKeys、1.2.3 中的 VertexLabels 以及 1.3.3 中的 EdgeLabels。

> [!NOTE]
> **鉴权要求**：启用鉴权时，创建/更新需 `index_label_write`，读取需 `space_member` 或 `index_label_read`，删除需 `index_label_delete`。

| 字段 | 说明 |
|---|---|
| `name` | 索引标签名称，必填。 |
| `base_type` | 基础类型：`VERTEX_LABEL` 或 `EDGE_LABEL`。 |
| `base_value` | 关联的顶点标签或边标签名称。 |
| `index_type` | 索引类型（如 `SECONDARY`、`RANGE`、`SEARCH`、`SHARD`、`UNIQUE`）。 |
| `fields` | 索引覆盖的属性名列表。 |
| `rebuild` | 创建后是否重建索引（可选）。 |
| `check_exist` | 创建时是否检查同名索引已存在（可选）。 |
{.fields}

### 1.5.1 创建一个 IndexLabel

#### Method & Url

```bash
POST http://localhost:8080/graphspaces/DEFAULT/graphs/hugegraph/schema/indexlabels
```

#### Request Body

```json
{
    "name": "personByCity",
    "base_type": "VERTEX_LABEL",
    "base_value": "person",
    "index_type": "SECONDARY",
    "fields": [
        "city"
    ]
}
```

#### Response Status

```json
202
```

#### Response Body

```json
{
    "index_label": {
        "id": 1,
        "base_type": "VERTEX_LABEL",
        "base_value": "person",
        "name": "personByCity",
        "fields": [
            "city"
        ],
        "index_type": "SECONDARY"
    },
    "task_id": 2
}
```

### 1.5.2 获取所有的 IndexLabel

可通过查询参数 `names` 按名称列表筛选。

#### Method & Url

```text
GET http://localhost:8080/graphspaces/DEFAULT/graphs/hugegraph/schema/indexlabels
```

#### Response Status

```json
200
```

#### Response Body

```json
{
    "indexlabels": [
        {
            "id": 3,
            "base_type": "VERTEX_LABEL",
            "base_value": "software",
            "name": "softwareByPrice",
            "fields": [
                "price"
            ],
            "index_type": "RANGE"
        },
        {
            "id": 4,
            "base_type": "EDGE_LABEL",
            "base_value": "created",
            "name": "createdByDate",
            "fields": [
                "date"
            ],
            "index_type": "SECONDARY"
        },
        {
            "id": 1,
            "base_type": "VERTEX_LABEL",
            "base_value": "person",
            "name": "personByCity",
            "fields": [
                "city"
            ],
            "index_type": "SECONDARY"
        },
        {
            "id": 3,
            "base_type": "VERTEX_LABEL",
            "base_value": "person",
            "name": "personByAgeAndCity",
            "fields": [
                "age",
                "city"
            ],
            "index_type": "SECONDARY"
        }
    ]
}
```

### 1.5.3 根据 name 获取 IndexLabel

#### Method & Url

```text
GET http://localhost:8080/graphspaces/DEFAULT/graphs/hugegraph/schema/indexlabels/personByCity
```

#### Response Status

```json
200
```

#### Response Body

```json
{
    "id": 1,
    "base_type": "VERTEX_LABEL",
    "base_value": "person",
    "name": "personByCity",
    "fields": [
        "city"
    ],
    "index_type": "SECONDARY"
}
```

### 1.5.4 根据 name 删除 IndexLabel

删除 IndexLabel 会导致删除相关的索引数据，响应为任务 ID，会产生一个异步任务。当前 Server 接口没有 `delete_all` 查询参数。

#### Method & Url

```text
DELETE http://localhost:8080/graphspaces/DEFAULT/graphs/hugegraph/schema/indexlabels/personByCity
```

#### Response Status

```json
202
```

#### Response Body

```json
{
    "task_id": 1
}
```

注：

> 可以通过`GET http://localhost:8080/graphspaces/DEFAULT/graphs/hugegraph/tasks/1`（其中"1"是 task_id）来查询异步任务的执行状态，更多[异步任务 RESTful API](./task)

### 1.5.5 为已存在的 IndexLabel 添加或移除 userdata

该方式只能修改 `user_data`，请求体中不能带 `base_type`、`base_value` 和 `index_type`。

#### Params

- action: 表示当前行为是添加还是移除，取值为 `append`（添加）和 `eliminate`（移除）

#### Method & Url

```text
PUT http://localhost:8080/graphspaces/DEFAULT/graphs/hugegraph/schema/indexlabels/personByCity?action=append
```

#### Request Body

```json
{
    "name": "personByCity",
    "user_data": {
        "comment": "index on city"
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
    "id": 1,
    "base_type": "VERTEX_LABEL",
    "base_value": "person",
    "name": "personByCity",
    "fields": [
        "city"
    ],
    "index_type": "SECONDARY",
    "user_data": {
        "comment": "index on city",
        "~create_time": "2022-05-13 13:47:23.745"
    }
}
```
