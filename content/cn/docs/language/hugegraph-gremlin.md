---
title: "HugeGraph Gremlin"
linkTitle: "Gremlin 查询语言"
weight: 1
---

## 概述

HugeGraph 原生支持 [Apache TinkerPop3](https://tinkerpop.apache.org) 的图遍历查询语言 [Gremlin](https://tinkerpop.apache.org/gremlin.html)。
与关系型数据库使用的声明式 SQL 不同，Gremlin 是一种通用的图遍历与计算语言，能够精准控制图的拓扑路径探索，执行实体创建（Vertex 与 Edge）、属性修改、批量删除以及复杂的图分析。

HugeGraph 当前运行于 TinkerPop **3.8.1** 与 Groovy **4.0.25**（Java 17）。完整规范与语法参考请查阅 [Apache TinkerPop 3.8.1 官方参考文档](https://tinkerpop.apache.org/docs/3.8.1/reference/)。
若习惯声明式模式匹配（类似 SQL 或 Neo4j 风格），HugeGraph 同时提供 [Cypher 查询语言](/cn/docs/language/hugegraph-cypher/) 支持。

> [!WARNING]
> **从 TinkerPop 3.5.1 升级**
>
> 从 TinkerPop 3.5.1 迁移至 3.8.1 时，请完整审阅整个跨版本升级区间的行为变化，并在测试环境中验证现有遍历与脚本：
> - 涉及 `has(key, traversal)`、`store()`、带作用域的 `aggregate()`、无参 `none()`（改用 `discard()`，带谓词的 `none(P)` 仍是独立形式）、`by()` 缺失值语义及 `choose()` 分支等变更，具体迁移清单见 [HugeGraph 1.8.0 发布说明](/cn/docs/changelog/hugegraph-1.8.0-release-notes/) 与 [Gremlin 3.8 迁移指南](/cn/docs/guides/gremlin-migration-3.8/)。
> - 默认启用的 Groovy 脚本策略（`policy`）会限制允许的语法结构、方法签名与超时上限，详见 [安全指南：Groovy 脚本策略](/cn/docs/guides/security/#groovy-script-policies)。

---

## TinkerPop 特性支持

HugeGraph 实现了 TinkerPop 规范核心接口，针对图存储、顶点、边以及属性数据类型的具体支持情况如下：

### 图级特性（Graph Features）

| 特性名称 | 含义与说明 | 支持情况 |
|---|---|---|
| `Computer` | 是否支持基于 `GraphComputer` 的 OLAP 图计算引擎（HugeGraph 服务端专注实时 OLTP 遍历，大规模图计算由独立组件支持） | `false` |
| `Transactions` | 是否支持事务机制（原生支持 ACID 事务提交与回滚） | `true` |
| `Persistence` | 是否原生将数据持久化到磁盘介质（取决于所配置的底层存储后端，RocksDB/Cassandra/HBase 等均持久化存储） | 取决于后端 |
| `ThreadedTransactions` | 是否支持通过 `createThreadedTx()` 在多个线程间共享同一个执行事务 | `false` |
| `ConcurrentAccess` | 是否支持同一底层数据实例的多连接并发访问 | `false` |
{.wide}

### 顶点特性（Vertex Features）

| 特性名称 | 含义与说明 | 支持情况 |
|---|---|---|
| `UserSuppliedIds` | 是否允许在创建顶点时由用户指定自定义标识符（HugeGraph 支持用户自定义、主键和自动生成等策略） | `true` |
| `NumericIds` | 顶点内部标识符是否限定为纯数值类型 | `false` |
| `StringIds` | 顶点内部标识符是否支持字符串类型 | `true` |
| `UuidIds` | 顶点内部标识符是否原生限定为 UUID 格式 | `false` |
| `CustomIds` | 顶点内部标识符是否支持复合自定义对象 | `true` |
| `AnyIds` | 顶点内部标识符是否允许任意 Java 对象类型 | `false` |
| `AddProperty` | 是否支持向顶点添加或动态更新属性 | `true` |
| `RemoveProperty` | 是否支持从顶点移除已有属性 | `true` |
| `AddVertices` | 是否支持向图中添加新顶点 | `true` |
| `MultiProperties` | 单个顶点同一属性名下是否支持存储多个值（多值属性） | `true` |
| `DuplicateMultiProperties` | 在启用多值属性时，是否允许存在相同的重复值 | `true` |
| `MetaProperties` | 是否支持在属性上附加元属性（属性的属性） | `false` |
| `RemoveVertices` | 是否支持从图中删除指定顶点 | `true` |
{.wide}

### 边特性（Edge Features）

| 特性名称 | 含义与说明 | 支持情况 |
|---|---|---|
| `UserSuppliedIds` | 是否允许直接指定边标识符（HugeGraph 边 ID 自动由起点、标签、排序键与终点复合生成） | `false` |
| `NumericIds` | 边内部标识符是否限定为纯数值类型 | `false` |
| `StringIds` | 边内部标识符是否支持字符串类型 | `true` |
| `UuidIds` | 边内部标识符是否限定为 UUID 格式 | `false` |
| `CustomIds` | 边内部标识符是否支持复合自定义对象 | `true` |
| `AnyIds` | 边内部标识符是否允许任意 Java 对象类型 | `false` |
| `AddProperty` | 是否支持向边添加或动态更新属性 | `true` |
| `RemoveProperty` | 是否支持从边移除已有属性 | `true` |
| `AddEdges` | 是否支持在顶点之间建立边 | `true` |
| `RemoveEdges` | 是否支持从图中删除指定边 | `true` |
{.wide}

### 数据类型支持（Data Type Features）

| 特性名称 | 含义与说明 | 支持情况 |
|---|---|---|
| `BooleanValues` | 布尔类型属性（`boolean`） | `true` |
| `ByteValues` | 单字节整数（`byte`） | `true` |
| `DoubleValues` | 双精度浮点数（`double`） | `true` |
| `FloatValues` | 单精度浮点数（`float`） | `true` |
| `IntegerValues` | 32 位整型（`int`） | `true` |
| `LongValues` | 64 位长整型（`long`） | `true` |
| `MapValues` | 是否支持直接存储嵌套 Map 键值对对象 | `false` |
| `MixedListValues` | 是否支持存储不同类型混合元素的列表 | `false` |
| `BooleanArrayValues` | 布尔数组类型（`boolean[]`） | `false` |
| `ByteArrayValues` | 二进制字节数组（`byte[]`，常用于 Blob 或向量嵌入存储） | `true` |
| `DoubleArrayValues` | 双精度浮点数组（`double[]`） | `false` |
| `FloatArrayValues` | 单精度浮点数组（`float[]`） | `false` |
| `IntegerArrayValues` | 整型数组（`int[]`） | `false` |
| `LongArrayValues` | 长整型数组（`long[]`） | `false` |
| `SerializableValues` | 是否支持直接存储任意 Java 序列化对象 | `false` |
| `StringArrayValues` | 字符串数组（`String[]`） | `false` |
| `StringValues` | 标准文本字符串类型（`text`/`string`） | `true` |
| `UniformListValues` | 存储同类型元素的集合列表。不同 Feature 作用域返回值不同：`HugeDataTypeFeatures` 返回 `true`（使用 `LIST` 属性值时须配合 `cardinality.list`），而 `HugeVertexPropertyFeatures` 与 `HugeEdgePropertyFeatures` 重写为 `false` | 视作用域而定（`HugeDataTypeFeatures`：`true`；顶点/边属性 Feature：`false`） |
{.wide}

---

## Gremlin 常用步骤参考

HugeGraph 支持常用 Gremlin 遍历步骤；在默认 Groovy 脚本策略（`policy`）模式下，允许的语法结构、绑定与方法签名受策略引擎约束。兼容性与迁移说明请参阅 [安全指南：Groovy 脚本策略](/cn/docs/guides/security/#groovy-script-policies) 及上游 [Groovy script policies](https://github.com/apache/hugegraph/blob/master/docs/security/groovy-script-policies.md)，完整步骤语义请参阅 [TinkerPop 3.8.1 步骤参考](https://tinkerpop.apache.org/docs/3.8.1/reference/)。

| 步骤 | 说明 | 官方文档 |
|---|---|---|
| `addE` | 在两个顶点之间添加有向边 | [addE step](https://tinkerpop.apache.org/docs/3.8.1/reference/#addedge-step) |
| `addV` | 向图中添加新顶点 | [addV step](https://tinkerpop.apache.org/docs/3.8.1/reference/#addvertex-step) |
| `and` | 确保所有子遍历都产生有效输出 | [and step](https://tinkerpop.apache.org/docs/3.8.1/reference/#and-step) |
| `as` | 为步骤输出分配变量标签的调制器 | [as step](https://tinkerpop.apache.org/docs/3.8.1/reference/#as-step) |
| `by` | 与 `group`、`order` 等步骤配合使用的维度调制器 | [by step](https://tinkerpop.apache.org/docs/3.8.1/reference/#by-step) |
| `coalesce` | 返回首个产生结果的子遍历 | [coalesce step](https://tinkerpop.apache.org/docs/3.8.1/reference/#coalesce-step) |
| `constant` | 生成指定常量值，常与 `coalesce` 配合使用 | [constant step](https://tinkerpop.apache.org/docs/3.8.1/reference/#constant-step) |
| `count` | 统计遍历流中元素的总数量 | [count step](https://tinkerpop.apache.org/docs/3.8.1/reference/#count-step) |
| `datetime` | 构造日期时间对象或取得服务器当前时间（返回 `OffsetDateTime`） | [datetime function](https://tinkerpop.apache.org/docs/3.8.1/reference/#gremlin-groovy-differences) |
| `dedup` | 去除遍历流中的重复元素 | [dedup step](https://tinkerpop.apache.org/docs/3.8.1/reference/#dedup-step) |
| `discard` | 丢弃当前流中的遍历器输出 | [discard step](https://tinkerpop.apache.org/docs/3.8.1/reference/#discard-step) |
| `drop` | 从图中彻底删除对应实体（顶点、边或属性） | [drop step](https://tinkerpop.apache.org/docs/3.8.1/reference/#drop-step) |
| `fold` | 栅栏步骤，将流中所有项汇总折叠为一个 List | [fold step](https://tinkerpop.apache.org/docs/3.8.1/reference/#fold-step) |
| `group` | 根据指定的键与投影调制器对数据进行分组聚合 | [group step](https://tinkerpop.apache.org/docs/3.8.1/reference/#group-step) |
| `has` | 属性与元素过滤，支持 `hasLabel`、`hasId`、`hasNot` 等变体 | [has step](https://tinkerpop.apache.org/docs/3.8.1/reference/#has-step) |
| `inject` | 将外部离散值直接注入当前遍历流中 | [inject step](https://tinkerpop.apache.org/docs/3.8.1/reference/#inject-step) |
| `is` | 针对标量值执行布尔条件匹配与过滤 | [is step](https://tinkerpop.apache.org/docs/3.8.1/reference/#is-step) |
| `limit` | 限制遍历流返回的最大项数 | [limit step](https://tinkerpop.apache.org/docs/3.8.1/reference/#limit-step) |
| `local` | 局部作用域执行子遍历，类似于局部子查询 | [local step](https://tinkerpop.apache.org/docs/3.8.1/reference/#local-step) |
| `not` | 对子遍历匹配结果取反（必须不满足条件） | [not step](https://tinkerpop.apache.org/docs/3.8.1/reference/#not-step) |
| `optional` | 尝试执行子遍历；若有输出则返回，否则保留输入元素 | [optional step](https://tinkerpop.apache.org/docs/3.8.1/reference/#optional-step) |
| `or` | 确保至少有一个子遍历返回有效结果 | [or step](https://tinkerpop.apache.org/docs/3.8.1/reference/#or-step) |
| `order` | 按指定字段或比较规则对元素进行排序 | [order step](https://tinkerpop.apache.org/docs/3.8.1/reference/#order-step) |
| `path` | 收集并返回当前遍历所经过的历史完整路径 | [path step](https://tinkerpop.apache.org/docs/3.8.1/reference/#path-step) |
| `project` | 将多个调制结果投影为结构化 Map 映射 | [project step](https://tinkerpop.apache.org/docs/3.8.1/reference/#project-step) |
| `properties` | 获取指定键的 Property 实体对象 | [properties step](https://tinkerpop.apache.org/docs/3.8.1/reference/#properties-step) |
| `range` | 基于下标范围进行切片截取（起始索引至结束索引） | [range step](https://tinkerpop.apache.org/docs/3.8.1/reference/#range-step) |
| `repeat` | 循环执行指定的子遍历步骤 | [repeat step](https://tinkerpop.apache.org/docs/3.8.1/reference/#repeat-step) |
| `sample` | 从当前流中进行随机抽样 | [sample step](https://tinkerpop.apache.org/docs/3.8.1/reference/#sample-step) |
| `select` | 从历史路径或映射投影中提取特定标签的变量值 | [select step](https://tinkerpop.apache.org/docs/3.8.1/reference/#select-step) |
| `mergeV` | 按属性匹配顶点，存在则更新，不存在则创建（标准 Upsert 步骤） | [mergeV step](https://tinkerpop.apache.org/docs/3.8.1/reference/#mergevertex-step) |
| `mergeE` | 按属性与端点匹配边，存在则更新，不存在则创建（标准 Upsert 步骤） | [mergeE step](https://tinkerpop.apache.org/docs/3.8.1/reference/#mergeedge-step) |
| `tree` | 将遍历路径汇总聚合成树形层级结构 | [tree step](https://tinkerpop.apache.org/docs/3.8.1/reference/#tree-step) |
| `unfold` | 将集合或数组结构展开为连续的流元素 | [unfold step](https://tinkerpop.apache.org/docs/3.8.1/reference/#unfold-step) |
| `union` | 并行执行多个子遍历并合并其输出结果 | [union step](https://tinkerpop.apache.org/docs/3.8.1/reference/#union-step) |
| `V` | 顶点检索与端点跳转基础步骤：`V`、`E`、`out`、`in`、`both`、`outE`、`inE` 等 | [vertex steps](https://tinkerpop.apache.org/docs/3.8.1/reference/#vertex-steps) |
| `where` | 使用表达式或谓词（`eq`、`neq`、`gt` 等）进行条件筛选过滤 | [where step](https://tinkerpop.apache.org/docs/3.8.1/reference/#where-step) |
{.wide .expand}

## Gremlin-Groovy 数值字面量与属性谓词转换规则

在通过 Gremlin-Groovy（例如 HTTP `/gremlin` 接口、HugeGraph-Console 或 HugeGraph-Hubble）
执行图查询时，Groovy 默认将不带类型后缀的小数字面量（如 `1.0` 或 `1.5`）解析为
`java.math.BigDecimal`，将不带后缀的整数字面量（如 `1`）解析为 `java.lang.Integer`。在执行
`has` 属性谓词（`P.eq`、`P.neq`、`P.lt`、`P.lte`、`P.gt`、`P.gte`、`P.between`、`P.within`、
`P.without`）前，HugeGraph 会先将谓词参数按目标 `PropertyKey` 数据类型转换
（`TraversalUtil.convAllHasSteps` → `validPropertyValue` → `DataType.valueToNumber`），并将
`IN` / `NOT_IN` 条件展开为按数值比较的 `EQ` / `NEQ` 条件（`ConditionQueryFlatten` /
`NumericUtil.compareNumber`）：

- **`DOUBLE` 与 `FLOAT` 属性键：** 整数字面量（`1`）与小数字面量（`1.0`、`1.5`）均会通过
  `Double.valueOf(value.toString())` / `Float.valueOf(value.toString())` 按数值完成转换。只要属性键已建立索引，不带后缀的 `has('weight', P.within(1.0))` 或 `has('weight', P.lt(1.5))` 即可按数值匹配存储的 `DOUBLE` 值 `1.0d`。
- **`LONG`、`INT` 与 `BYTE` 属性键：** 取值范围内的整数字面量可通过 `Long.valueOf` /
  `Integer.valueOf` / `Byte.valueOf` 转换；但传入带小数点的字面量（如 `1.0`，类型为 `BigDecimal`）会因整型解析失败而抛出 `IllegalArgumentException`。
- **索引要求：** 在 `g.V()` 或 `g.E()` 上按用户属性过滤时，必须先为该属性键建立索引（例如数值属性的 `.range()` 范围索引），除非顶点查询已指定标签及全部主键属性（`GraphTransaction.optimizeQuery` 会将其转为主键查询）。未建索引且非主键查询时，无论字面量是否带后缀，HugeGraph 均会抛出 `NoIndexException`。

显式指定 Groovy 数值后缀或类型转换（`DOUBLE` 使用 `d`/`D`，`FLOAT` 使用 `f`/`F`，`LONG` 使用 `L`，
`BYTE` 使用 `(byte)`）可直接传入目标 Java 数值类型，避免经由字符串中转转换：

| Schema 数据类型 | Java 运行时类型 | 显式 Groovy 字面量写法 | 已建索引查询示例 |
|----------------|----------------|-----------------------|-----------------|
| `DOUBLE` (`asDouble()`) | `java.lang.Double` | `1.0d` / `1.5D`（或 `(double) 1.0`） | `g.E().has('weight', P.within(1.0d))` |
| `FLOAT` (`asFloat()`) | `java.lang.Float` | `1.0f` / `1.5F`（或 `(float) 1.0`） | `g.V().has('score', P.within(0.5f, 1.0f))` |
| `LONG` (`asLong()`) | `java.lang.Long` | `1L` / `100L` | `g.V().has('timestamp', P.gte(1700000000L))` |
| `INT` (`asInt()`) | `java.lang.Integer` | `1` / `100` | `g.V().has('age', P.within(18, 25))` |
| `BYTE` (`asByte()`) | `java.lang.Byte` | `(byte) 1` | `g.V().has('level', P.within((byte) 1, (byte) 2))` |

```groovy
schema.propertyKey('weight').asDouble().ifNotExist().create()
schema.vertexLabel('DocVertex').useCustomizeStringId().ifNotExist().create()
schema.edgeLabel('DocEdge').sourceLabel('DocVertex').targetLabel('DocVertex').properties('weight').ifNotExist().create()
schema.indexLabel('edgeByWeight').onE('DocEdge').by('weight').range().ifNotExist().create()

// 建立范围索引后，不带后缀的 BigDecimal (1.0) 与显式 Double (1.0d) 均可按数值匹配
g.E().has('weight', P.within(1.0)).count()
g.E().has('weight', P.lt(1.5d)).count()
```

## 全局 has() 查询的索引要求

索引规则取决于遍历的起点。全局 `g.V()` 或 `g.E()` 扫描中，`has()` 使用的每个用户属性都需要建立索引（例如数值属性上的 `.range()` 范围索引）。从已知顶点出发并沿其边扩展的遍历（如 `g.V(vertexId).outE('DocEdge').has('tag', 'x')`）会通过该顶点解析候选边，因此不需要为 `tag` 建立索引。没有适用的索引、主键查询或已知起点时，即使只有一个元素匹配，HugeGraph 也会抛出 `NoIndexException`。

以下示例假设 `DocEdge` 具有未建索引的 `tag` 属性：

```groovy
// 全局扫描：`tag` 谓词需要为 `tag` 建立索引
g.E().hasLabel('DocEdge').has('tag', 'x').count()

// 已知顶点：同一谓词在该顶点的边上执行
g.V('doc-a').outE('DocEdge').has('tag', 'x').count()
```

更多对比请参考 [Cypher 与 Gremlin 特性对比矩阵](/cn/docs/language/cypher-compatibility/) 及 [PropertyKey REST API](/cn/docs/clients/restful-api/propertykey/)。
