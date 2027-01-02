---
title: "HugeGraph-Loader Performance"
linkTitle: "HugeGraph-Loader 性能"
weight: 3
---

> [!WARNING]
> **历史性能数据已严重过期**
>
> 本页测试数据采集自很早期的历史版本，且未记录版本号、硬件配置、数据集规模及测试条件，**请勿将其作为当前版本的性能参考**。社区将在后续补充可复现的最新基准测试结果（也欢迎反馈共建）。以下数值仅作为历史记录保留。

## 使用场景

当要批量插入的图数据（包括顶点和边）条数为 billion 级别及以下，或者总数据量小于 TB 时，
可以采用 [HugeGraph-Loader](/cn/docs/quickstart/toolchain/hugegraph-loader) 工具持续、高速导入图数据

## 性能

> 测试均采用网址数据的边数据

### RocksDB 单机性能

- 关闭 label index，22.8w edges/s
- 开启 label index，15.3w edges/s

### Cassandra 集群性能

- 默认开启 label index，6.3w edges/s

> [!WARNING]
> **历史性能数据已严重过期**
>
> 上述 RocksDB 与 Cassandra（已在 1.7.0+ 移除）数据来自早期版本，缺少版本、硬件与数据集条件，**请勿作为当前性能选型或容量评估依据**。最新性能基准将由社区在后续更新。
