---
title: "IndexLabel API"
linkTitle: "IndexLabel"
weight: 5
description: "IndexLabel REST API: Create indexes on vertex and edge properties to accelerate property-based queries and filtering operations."
---

## 1.5 IndexLabel

Assuming PropertyKeys from version 1.1.3, VertexLabels from version 1.2.3, and EdgeLabels from version 1.3.3 have already been created.

> [!NOTE]
> **Authorization:** When authentication is enabled, create/update requires `index_label_write`, reads require `space_member` or
> `index_label_read`, and deletion requires `index_label_delete`.

| Field | Description |
|---|---|
| `name` | Index label name, required. |
| `base_type` | Base type: `VERTEX_LABEL` or `EDGE_LABEL`. |
| `base_value` | Associated vertex or edge label name. |
| `index_type` | Index type, such as `SECONDARY`, `RANGE`, `SEARCH`, `SHARD`, or `UNIQUE`. |
| `fields` | List of property names covered by the index. |
| `rebuild` | Whether to rebuild the index after creation (optional). |
| `check_exist` | Whether to check for an existing index with the same name during creation (optional). |
{.fields}

### 1.5.1 Create an IndexLabel

#### Method & Url

```text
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

### 1.5.2 Get all IndexLabels

Use the `names` query parameter to filter by a list of names.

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

### 1.5.3 Get IndexLabel by name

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

### 1.5.4 Delete IndexLabel by name

Deleting an IndexLabel will result in the deletion of related index data.
The response is a task ID for the asynchronous task. The current Server endpoint has no `delete_all` query parameter.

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

Note:

> You can query the execution status of an asynchronous task by using `GET http://localhost:8080/graphspaces/DEFAULT/graphs/hugegraph/tasks/1` (where "1" is the task_id). For more information, refer to the [Asynchronous Task RESTful API](./task).

### 1.5.5 Add or remove userdata for an existing IndexLabel

Only `user_data` can be changed this way, `base_type`, `base_value` and `index_type` must be left out of the request body.

#### Params

- action: Indicates whether the current action is to add or remove userdata. Possible values are `append` (add) and `eliminate` (remove).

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
