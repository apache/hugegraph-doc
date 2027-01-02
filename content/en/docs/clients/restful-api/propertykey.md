---
title: "PropertyKey API"
linkTitle: "PropertyKey"
weight: 2
description: "PropertyKey REST API: Define data types and cardinality constraints for all properties in the graph, serving as fundamental schema elements."
---

## 1.2 PropertyKey

> [!NOTE]
> **Authorization:** When authentication is enabled, create/update requires `property_key_write`, reads require `space_member` or
> `property_key_read`, and deletion requires `property_key_delete`.

| Field | Description |
|---|---|
| `name` | Property type name, required. |
| `data_type` | Data type: `bool`, `byte`, `int`, `long`, `float`, `double`, `text`, `date`, `uuid`, or `blob`; defaults to `text` (string). See [numeric literal coercion in Gremlin-Groovy predicates](/docs/language/hugegraph-gremlin/#numeric-literal-coercion-in-gremlin-groovy-predicates). |
| `cardinality` | Cardinality: `single`, `list`, or `set`; defaults to `single`. |
| `id` | Property type ID; accepted only in `RESTORING` mode. |
| `aggregate_type` | Aggregation type, such as `NONE`. |
| `write_type` | Write type, such as `OLTP`. |
| `check_exist` | Whether to check for an existing property key with the same name during creation. |
| `properties` | Properties of the property; empty for property keys. |
| `user_data` | General property type metadata, such as reserved `min` and `max` fields; currently not validated. |
{.fields}

### 1.2.1 Create a PropertyKey

#### Method & Url

```text
POST http://localhost:8080/graphspaces/DEFAULT/graphs/hugegraph/schema/propertykeys
```

#### Request Body

```json
{
    "name": "age",
    "data_type": "INT",
    "cardinality": "SINGLE"
}
```

#### Response Status

```json
202
```

#### Response Body

```json
{
    "property_key": {
        "id": 1,
        "name": "age",
        "data_type": "INT",
        "cardinality": "SINGLE",
        "aggregate_type": "NONE",
        "write_type": "OLTP",
        "properties": [],
        "status": "CREATED",
        "user_data": {
            "~create_time": "2022-05-13 13:47:23.745"
        }
    },
    "task_id": 0
}
```

### 1.2.2 Add or Remove userdata for an existing PropertyKey

#### Params

- `action`: `append` adds userdata, `eliminate` removes it, and `clear` asynchronously deletes the OLAP property data table and corresponding index data.
  It returns `property_key` and `task_id`.

#### Method & Url

```text
PUT http://localhost:8080/graphspaces/DEFAULT/graphs/hugegraph/schema/propertykeys/age?action=append
```

#### Request Body

```json
{
    "name": "age",
    "user_data": {
        "min": 0,
        "max": 100
    }
}
```

#### Response Status

```json
202
```

#### Response Body

```json
{
    "property_key": {
        "id": 1,
        "name": "age",
        "data_type": "INT",
        "cardinality": "SINGLE",
        "aggregate_type": "NONE",
        "write_type": "OLTP",
        "properties": [],
        "status": "CREATED",
        "user_data": {
            "min": 0,
            "max": 100,
            "~create_time": "2022-05-13 13:47:23.745"
        }
    },
    "task_id": 0
}
```

### 1.2.3 Get all PropertyKeys

Use the `names` query parameter to filter by a list of names.

#### Method & Url

```text
GET http://localhost:8080/graphspaces/DEFAULT/graphs/hugegraph/schema/propertykeys
```

#### Response Status

```json
200
```

#### Response Body

> [!DETAILS]- Full response body example
> ```json
> {
>     "propertykeys": [
>         {
>             "id": 3,
>             "name": "city",
>             "data_type": "TEXT",
>             "cardinality": "SINGLE",
>             "properties": [],
>             "user_data": {}
>         },
>         {
>             "id": 2,
>             "name": "age",
>             "data_type": "INT",
>             "cardinality": "SINGLE",
>             "properties": [],
>             "user_data": {}
>         },
>         {
>             "id": 5,
>             "name": "lang",
>             "data_type": "TEXT",
>             "cardinality": "SINGLE",
>             "properties": [],
>             "user_data": {}
>         },
>         {
>             "id": 4,
>             "name": "weight",
>             "data_type": "DOUBLE",
>             "cardinality": "SINGLE",
>             "properties": [],
>             "user_data": {}
>         },
>         {
>             "id": 6,
>             "name": "date",
>             "data_type": "TEXT",
>             "cardinality": "SINGLE",
>             "properties": [],
>             "user_data": {}
>         },
>         {
>             "id": 1,
>             "name": "name",
>             "data_type": "TEXT",
>             "cardinality": "SINGLE",
>             "properties": [],
>             "user_data": {}
>         },
>         {
>             "id": 7,
>             "name": "price",
>             "data_type": "INT",
>             "cardinality": "SINGLE",
>             "properties": [],
>             "user_data": {}
>         }
>     ]
> }
> ```

### 1.2.4 Get PropertyKey according to name

#### Method & Url

```text
GET http://localhost:8080/graphspaces/DEFAULT/graphs/hugegraph/schema/propertykeys/age
```

Where `age` is the name of the PropertyKey to be retrieved.

#### Response Status

```json
200
```

#### Response Body

```json
{
    "id": 1,
    "name": "age",
    "data_type": "INT",
    "cardinality": "SINGLE",
    "aggregate_type": "NONE",
    "write_type": "OLTP",
    "properties": [],
    "status": "CREATED",
    "user_data": {
        "min": 0,
        "max": 100,
        "~create_time": "2022-05-13 13:47:23.745"
    }
}
```

### 1.2.5 Delete PropertyKey according to name

#### Method & Url

```text
DELETE http://localhost:8080/graphspaces/DEFAULT/graphs/hugegraph/schema/propertykeys/age
```

Where `age` is the name of the PropertyKey to be deleted.

#### Response Status

```json
202
```

#### Response Body

```json
{
    "task_id" : 0
}
```
