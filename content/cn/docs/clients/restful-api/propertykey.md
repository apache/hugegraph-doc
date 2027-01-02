---
title: "PropertyKey API"
linkTitle: "PropertyKey"
weight: 2
description: "PropertyKey（属性键）REST 接口:定义图中所有属性的数据类型和基数约束,是构建图模式的基础元素。"
---

## 1.2 PropertyKey

> [!NOTE]
> **鉴权要求**：启用鉴权时，创建/更新需 `property_key_write`，读取需 `space_member` 或 `property_key_read`，删除需 `property_key_delete`。

| 字段 | 说明 |
|---|---|
| `name` | 属性类型名称，必填。 |
| `data_type` | 数据类型：`bool`、`byte`、`int`、`long`、`float`、`double`、`text`、`date`、`uuid`、`blob`，默认 `text`（字符串）。数值字面量转换规则详见 [Gremlin-Groovy 数值字面量与属性谓词转换规则](/cn/docs/language/hugegraph-gremlin/#gremlin-groovy-数值字面量与属性谓词转换规则)。 |
| `cardinality` | 基数：`single`、`list`、`set`，默认 `single`（单属性值）。 |
| `id` | 属性类型 ID 值；仅在 `RESTORING` 模式下接受。 |
| `aggregate_type` | 聚合类型（如 `NONE`）。 |
| `write_type` | 写入类型（如 `OLTP`）。 |
| `check_exist` | 创建时是否检查同名属性键已存在。 |
| `properties` | 属性的属性；对于属性键而言此项为空。 |
| `user_data` | 属性类型通用元数据（如设置 `min`/`max` 预留字段，当前不做校验）。 |
{.fields}

### 1.2.1 创建一个 PropertyKey

#### Method & Url

```http request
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

### 1.2.2 为已存在的 PropertyKey 添加、移除 userdata 或清理 OLAP 属性

#### Params

- `action`: 取值为 `append`（添加）、`eliminate`（移除）或 `clear`（仅适用于 OLAP 属性键，返回 `property_key` 和 `task_id`；该操作会异步**删除该 OLAP 属性数据表及对应索引数据**）。

#### Method & Url

```http request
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

### 1.2.3 获取所有的 PropertyKey

可通过查询参数 `names` 按名称列表筛选。

#### Method & Url

```text
GET http://localhost:8080/graphspaces/DEFAULT/graphs/hugegraph/schema/propertykeys
```

#### Response Status

```json
200
```

> [!DETAILS]- 完整 Response Body 示例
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

### 1.2.4 根据 name 获取 PropertyKey

#### Method & Url

```http request
GET http://localhost:8080/graphspaces/DEFAULT/graphs/hugegraph/schema/propertykeys/age
```

其中，`age`为要获取的 PropertyKey 的名称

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

### 1.2.5 根据 name 删除 PropertyKey

#### Method & Url

```http request
DELETE http://localhost:8080/graphspaces/DEFAULT/graphs/hugegraph/schema/propertykeys/age
```

其中，`age`为要删除的 PropertyKey 的名称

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
