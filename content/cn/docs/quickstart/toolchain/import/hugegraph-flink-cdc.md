---
title: "Flink CDC 迁移与运维（Java 17）"
linkTitle: "Flink CDC"
weight: 3
description: "基于 Flink 2.2.1 与 MySQL CDC 3.6.0-2.2（Java 17）的 HugeGraph CDC 同步指南、参数约束与故障边界。"
---

HugeGraph Loader 的 Flink CDC 集成（**以下依赖版本仅适用于 `master` 主线**）面向 **Flink 2.2.1** 与 **MySQL CDC 3.6.0-2.2**，要求提交端 JVM、JobManager 与 TaskManager 统一运行在 **Java 17** 之上。如使用已发布版本（如 `1.7.0`），请查阅对应发布分支文档与发行包说明。

![每个映射通过单个 Source 和 Sink 同步 MySQL 变更，标识变化时停止更新](/images/docs/diagrams/flink-cdc-flow.gif)

> [!WARNING]
> **当前验证范围边界**：CI 已验证顶点 CDC 在真实 MySQL + Flink 下的快照、增删改、`NULL`、主键变更拒绝、TaskManager 重启、savepoint 回放与新库重建流程；**边 CDC、更多复杂映射及生产集群部署需单独完成运行验收**，且 Checkpoint flush 不提供跨图事务或精确一次（exactly-once）保证。

## 拓扑与数据流约束

```text
  MySQL (binlog_row_image = FULL)
                │
                ▼
     ┌─────────────────────┐
     │  Source Reader × 1  │   每个映射强制串行（保持变更顺序）
     └──────────┬──────────┘
                ▼
     ┌─────────────────────┐
     │  HugeGraph Sink × 1 │   --cdc-sink-parallelism 仅支持 1
     └──────────┬──────────┘
                ▼
         HugeGraph Server
   (UPDATE 校验主键 / 端点 / sortKey 未变)
```

## 前置条件与构建

1. **准备同源依赖与驱动**：先构建并安装匹配的 Java 17 Client 及其服务端依赖。MySQL Connector/J 属于外部 `provided` 依赖，**不包含在 shaded JAR 或发行包内**——须手动将兼容驱动放入 Flink 集群 **JobManager 与 TaskManager** 的 `lib/` 目录。
2. **验证适配层单测**：

   ```bash
   mvn test -pl hugegraph-loader \
     -Dtest=FlinkSinkSerializationTest,HugeGraphSinkTest,HugeGraphDeserializationTest
   node --test hugegraph-loader/src/test/scripts/flink-launcher.test.cjs
   ```

3. **运行说明**：`FLINK_HOME` 须指向目标 Flink 安装目录，并保留发行包默认的 `env.java.opts.all` 模块访问参数；启动脚本会在 `lib/` 下选择唯一的 `*hugegraph-loader*-shaded.jar`。
{.steps}

## 启动参数与约束

不加 `--` 分隔符时，全部参数均作为 Loader 选项；需要同时传递 Flink 参数时，**Flink 参数放 `--` 前，Loader 参数放 `--` 后**：

```bash {tab="仅 Loader 参数"}
bin/hugegraph-flinkcdc-loader.sh --file mapping.json --graph hugegraph
```
```bash {tab="带 Flink 参数"}
bin/hugegraph-flinkcdc-loader.sh -p 1 -- \
  --file "my mappings/mysql.json" --graph hugegraph --cdc-sink-parallelism 1
```

> [!NOTE]
> **`-p` 的两层含义**：`--` 之前的 `-p` 是 Flink 并行度；`--` 之后的 `-p` 是 HugeGraph Server 端口。即使全局并行度设为 `2`，CDC 入口仍强制每个映射的 Source 与 Sink 并行度为 `1`（拒绝其他 `--cdc-sink-parallelism` 值）。

- **明确拒绝的选项**：`--dry-run true` 与 `--use-prefilter true` 会在创建 Sink 或连接 Server 前被直接拒绝。
- **`UPDATE` 与身份约束**：
  - MySQL 必须开启 `binlog_row_image=FULL`，缺失 before image 会显式报错。
  - 映射必须提供非空 `update_strategies`；`UPDATE` **仅支持未改变顶点 ID、边端点与 sortKey 的更新**（改变身份的 `UPDATE` 会在写入前被拒绝，保留原有元素与邻接边）。
  - CDC 会在进入 Loader 映射前将非空源字段转为字符串，因此 `null_values` 须配置字符串标记（例如 `"0"` 或 `"<NULL>"`），数值 `0` 不会匹配 `"0"`。
  - 重复回放删除已不存在的元素会被接受；但对停机期间源端删除的记录，重新打快照写入旧图**不会**自动清理，需重建全新目标图或做对账。

> [!WARNING]
> **已知 UUID 边限制**：当前服务端 `check_vertex=true` 的建边接口尚无法将 JSON 字符串 UUID 端点按 Schema 类型转换查找，UUID 边 CDC 暂未通过验证。

## 相关文档

- [Loader 恢复与失败重放](/cn/docs/quickstart/toolchain/import/hugegraph-loader-recovery/)
- [上游 `flink-cdc-java17.md`](https://github.com/apache/hugegraph-toolchain/blob/master/hugegraph-loader/docs/flink-cdc-java17.md)
