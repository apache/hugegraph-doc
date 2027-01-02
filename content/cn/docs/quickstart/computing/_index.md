---
title: "HugeGraph 图计算（OLAP）"
linkTitle: "图计算（OLAP）"
weight: 4
icon: fa-solid fa-diagram-project
---

HugeGraph-Computer 仓库包含两套部署和运行方式不同的图计算系统。通用图算法任务默认建议从 Go Vermeer 开始；需要 Java BSP/Pregel 分布式计算模型时，请使用 Computer。两者都可接入 HugeGraph，但配置和作业入口不能互换。

### 默认入口：Go Vermeer

```mermaid
flowchart TB
    Master["Master"] --> Workers["Workers"]
    Master -->|PD| PD["PD"]
    Workers -->|扫描| Store["Store"]
    Workers -.->|REST| Server["Server"]
```

当 `load.type=hugegraph` 时，Vermeer Master 通过 PD 查询分区元数据，Workers 直接扫描 HStore Store 分区。仅当 `output.type=hugegraph` 时，Workers 才通过 Server REST API 写回结果；其他数据源或输出配置不需要对应连接。

### Java Computer

```mermaid
flowchart TB
    Config["作业配置"] --> Master["Master"] --> Workers["Workers"]
    Master -. BSP .-> Etcd["etcd"]
    Workers <-->|REST| Server["Server"]
    Workers <-->|HDFS| HDFS["HDFS（可选）"]
```

作业配置可由 Kubernetes Operator 或 YARN 提交。Workers 通过 REST API 从 HugeGraph Server 读取图数据，并可按输出配置写回计算结果；选择 HDFS 输入或输出时，Workers 直接访问 HDFS。Master 使用 etcd 协调 BSP 作业。

- [Vermeer 快速上手](./hugegraph-vermeer.md) — 基于 Go 的内存优先高性能图计算引擎，适用于通用 OLAP 算法秒级/分钟级快速执行。
- [Computer 快速上手](./hugegraph-computer.md) — 基于 Java BSP/Pregel 模型的分布式图计算框架，支持大规模超步迭代分析。
- [OLAP 算法目录](./olap-algorithms.md) — Vermeer 与 Computer 内置算法、参数约束与 1.8.0 回写类型总览。
- [Vermeer 运维与安全](./vermeer-operations.md) — Token 鉴权、集群健康遥测、Worker 就绪判定与调度管理。
- [Computer 与 Vermeer 升级指南](./olap-upgrade.md) — 1.7.0 → 1.8.0 运行时、版本对齐、接口路径与输出类型变更清单。
- [Computer 配置参考](./hugegraph-computer-config.md) — Computer 任务配置项及 Kubernetes Operator CRD 参数参考。
- [Vermeer REST API 参考](/cn/docs/clients/restful-api/vermeer/) — 任务、图、Worker 与 `/admin` 运维接口路由表。
- [Vermeer Python 客户端](/cn/docs/quickstart/hugegraph-ai/vermeer-python-client/) — 使用 Python SDK 调用 Vermeer 图计算服务。
{.cards}
