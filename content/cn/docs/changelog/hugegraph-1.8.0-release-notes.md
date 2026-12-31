---
title: "HugeGraph 1.8.0 Release Notes"
linkTitle: "Release-1.8.0"
weight: 1
---

> WIP: This doc is under construction, please wait for the final version (BETA)

### 运行环境/版本说明

1.7.0
: 最后一个支持 **Java 11** 的版本。

1.8.0
: **Server、PD、Store 的运行与源码构建环境统一要求 Java 17**。
: 图遍历与查询框架升级至 **Apache TinkerPop 3.8.1**，脚本引擎升级至 **Groovy 4.0.25**。
{.timeline}

### 升级与兼容性重点（Breaking Changes） {.update tags="Gremlin, 配置, 客户端"}

#### 1. Gremlin 查询语法重要破坏性变更
- **移除 `has(key, traversal)` 重载**：Groovy 下旧写法在 HugeGraph 1.8 下会因强类型校验直接抛出 `Invalid data type of query value` 异常报错（纯 TinkerGraph 下会返回空结果）。简单条件直写谓词 `has('age', gt(30))`，复杂过滤改用 `filter(__.values('age').is(gt(30)))`。
- **移除 `store()` 与带 Scope 的 `aggregate()`**：全局贪心收集统一改用 `aggregate('x')`，局部/逐对象收集改用 `local(__.aggregate('x'))`。
- **无参 `none()` 更名为 `discard()`**：丢弃输入遍历必须使用 `discard()`（避免与新集合过滤 `none(P)` 冲突）。
- **`by()` 缺失属性严检**：缺失属性在 `order().by()` 下直接过滤顶点，在 `project().by()` 下不再返回该 key，在 `path().by()` 下直接过滤路径；需保留缺失字段请在 `by()` 中显式使用 `coalesce()` 补默认值。
- **`choose()` 分支语义收敛**：多条件重叠仅执行首个匹配分支；无匹配或属性缺失默认原样放行穿透（需过滤请显式加 `Pick.none` / `Pick.unproductive` 分支配合 `discard()`）。

> 完整改写代码对照与全量细则速查表请参阅：[HugeGraph 1.8.0 Gremlin 迁移与兼容性指南](../guides/gremlin-migration-3.8)。

#### 2. 服务端配置与客户端兼容
- **Serializer 类名迁移**：`conf/gremlin-server.yaml` 中序列化器包路径由 `org.apache.tinkerpop.gremlin.driver.ser.*` 迁移至 `org.apache.tinkerpop.gremlin.util.ser.*`。
- **HugeGraph Client 1.5.0**：服务端提供向后兼容适配，1.5.0 客户端常规 CRUD 与 Schema 操作可正常连通 1.8.0；但 Gremlin 查询因别名缺少 GraphSpace 前缀会执行失败，且鉴权路径变更，需升级客户端或改用 HTTP 接口。
- **不再默认捆绑 GPL word 分词器**：因开源协议合规，默认发行包不再捆绑 GPLv3 的 `word-1.3.jar`。配置了 `search.text_analyzer=word` 的图仍受支持，
  只需将 `word-1.3.jar` 放入 Server 的 `lib/` 目录即可正常使用；亦可切换为内置的 IK 或 SmartCN（注意切换分词器后需重建已有搜索索引）。

---

### hugegraph

#### API Changes
- **BREAKING CHANGE**: Upgrade TinkerPop to 3.8.1 and require Java 17 runtime
- **BREAKING CHANGE**: Shared foundation module migration (`hugegraph-struct`)

#### Feature Changes
- 支持 TinkerPop 3.8 步骤，包括 `discard()`、`mergeV()`、`mergeE()` 以及日期步骤（`datetime()`、`dateAdd()`、`dateDiff()`）
- Server 和 Store 默认启用 Groovy 脚本策略（`policy`），升级步骤见[升级指南](/cn/docs/guides/security/#groovy-script-policies)。
- 在 Java 17 上支持 Groovy 4.0.25；仅在 `legacy` 模式下保留 `HugeSecurityManager`。
- Improve count query visibility inside uncommitted transactions

#### HStore 写入与 Schema 更新

- 事务准备期间如果 Store 节点发生变化，客户端会在发送前重新准备整批写入
  （[#3586](https://github.com/apache/hugegraph/pull/3586)）。
- 如果超时前 Raft 尚未确认写入，写入结果为**未知**。重试前请先核对库中数据，尤其要避免重复累加
  （[#3575](https://github.com/apache/hugegraph/pull/3575)）。
- 同一台 Server 收到并发请求时，向同一个顶点标签或边标签追加的属性可以同时保留
  （[#3600](https://github.com/apache/hugegraph/pull/3600)）。对同一标签的并发修改仍应发往同一台 Server。
- 使用 HStore 时，其他 Server 会通过 PD 事件刷新 Schema 缓存
  （[#3481](https://github.com/apache/hugegraph/pull/3481)）。这项改动仅适用于 Schema 元数据。

### hugegraph-toolchain

#### Loader

- 使用 Loader 默认设置导入一份未压缩的本地 CSV 输入（文件或目录）时，每个文件分别记录进度。
  达到读取上限或正常停机后，移除读取上限并设置 `--incremental-mode true`，保持映射、输入、目标图和进度目录不变
  （[#1021](https://github.com/apache/hugegraph-toolchain/pull/1021)）。
  如果进程被强制终止、停机超时或写入结果不确定，请先核对图中数据再续传。
  该[续传流程](https://github.com/apache/hugegraph-toolchain/blob/9b920563b5/hugegraph-loader/README.md#resume-a-local-csv-import)
  不适用于分片文件、压缩文件、直写模式或恢复模式。单独导入顶点、清空数据、
  指定输入范围、过滤顶点、限制边数或生成短 ID 时也不适用。
- 使用 `--failure-mode true` 重放失败行时，源文件的续传进度保持不变。完整重放后，已完成的输入会留下空的 `.error` 文件，下次重放会跳过它。
  每个目标图请使用独立的失败记录目录，不设置文件范围和读取上限。实际重放会拒绝 `--clear-all-data`
  （[#1022](https://github.com/apache/hugegraph-toolchain/pull/1022)）。
  相同的失败行只留一条记录，重放前请对照原始输入核对次数。中断后重试累加操作前，请先核对图中数据和失败记录。
- 启用顶点预过滤时，Loader 按导入任务和顶点标签分别记录 ID
  （[#979](https://github.com/apache/hugegraph-toolchain/pull/979)）。

#### Hubble

- 批量导入用户时，如需保留字段首尾的空白字符，请用引号包裹字段。Hubble 改用 Apache Commons CSV，
  会去除未加引号字段首尾的 Unicode 空白字符，并拒绝引号未闭合的输入。
  这一变化仅影响 Hubble 的用户导入（[#1030](https://github.com/apache/hugegraph-toolchain/pull/1030)）。
