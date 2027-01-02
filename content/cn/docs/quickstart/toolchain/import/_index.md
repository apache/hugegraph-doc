---
title: "图导入"
linkTitle: "图导入"
weight: 2
---

需要把文件、数据库或消息数据写入 HugeGraph 时，从这里选择工具。直接批量导入可使用 Loader；中断续传/失败重放见 Loader 恢复指南；实时 MySQL 同步可使用 Flink CDC；已有 Source、Transform、Sink 管道时使用 SeaTunnel Sink；Spark DataFrame 写入可使用 Spark Connector。

- [使用 Loader 导入数据](/cn/docs/quickstart/toolchain/hugegraph-loader/)
- [Loader 恢复与失败重放](/cn/docs/quickstart/toolchain/import/hugegraph-loader-recovery/)
- [Flink CDC 迁移与运维（Java 17）](/cn/docs/quickstart/toolchain/import/hugegraph-flink-cdc/)
- [使用 SeaTunnel Sink 导入图数据](/cn/docs/quickstart/toolchain/import/hugegraph-seatunnel-connector/)
- [使用 Spark Connector 写入图数据](/cn/docs/quickstart/toolchain/hugegraph-spark-connector/)
