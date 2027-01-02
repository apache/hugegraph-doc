---
title: "Documentation"
linkTitle: "Documentation"
weight: 20
outputs: [HTML, RSS, print, markdown, LLMSFULL]
icon: fa-solid fa-book
---

## Apache HugeGraph 文档

Apache HugeGraph 包含图数据库、图计算和图 AI 组件。HugeGraph 核心引擎负责属性图管理、事务处理与实时查询，Computer 和 Vermeer 运行图算法，HugeGraph-AI 提供 GraphRAG、图机器学习和 Python 客户端。

### 按场景快速导航

| 我想要... | 从这里开始 |
|----------|-----------|
| **运行图查询** (OLTP) | [HugeGraph Server 快速上手](quickstart/hugegraph/hugegraph-server) |
| **运行图算法** (OLAP) | [HugeGraph Computing](quickstart/computing/hugegraph-vermeer) |
| **构建 Graph + AI 应用** | [HugeGraph-AI](quickstart/hugegraph-ai/quick_start) |
| **批量导入数据** | [HugeGraph Loader](quickstart/toolchain/hugegraph-loader)、[SeaTunnel](/cn/docs/quickstart/toolchain/import/hugegraph-seatunnel-connector/) |
| **可视化管理图** | [Hubble Web UI](quickstart/toolchain/hugegraph-hubble) |
| **构建本体与 AI Agent 平台** | [Ontogeny 快速入门](quickstart/hugegraph-ai/ontogeny)、[HugeGraph-MCP](quickstart/hugegraph-ai/hugegraph-mcp) |

### 生态系统一览

```text
╭──────────────────────────────────────────────────────────────────────────╮
│                  Apache HugeGraph  ·  Full-Stack System                  │
├──────────────────────────────────────────────────────────────────────────┤
│   ╭──────────────────╮   ╭──────────────────╮   ╭────────────────────╮   │
│   │  HugeGraph Core  │   │  Graph Compute   │   │    HugeGraph-AI    │   │
│   │  OLTP Engine     │   │  Vermeer* (Go)   │   │  GraphRAG · LLM    │   │
│   │  Server/PD/Store │   │  Computer (BSP)  │   │  Ontogeny · MCP    │   │
│   │  Gremlin/Cypher  │   │  19+ OLAP Algos  │   │  SDK · ML · Py     │   │
│   ╰────────┬─────────╯   ╰────────┬─────────╯   ╰──────────┬─────────╯   │
│            │                      │                        │             │
│   ╭────────┴──────────────────────┴────────────────────────┴─────────╮   │
│   │                       HugeGraph Toolchain                        │   │
│   │  Hubble (UI) · Loader / Flink CDC · Tools · Spark Connector      │   │
│   │  Client (Java / Go / Python) · SeaTunnel 3.0+ (Source + Sink)    │   │
│   ╰──────────────────────────────────────────────────────────────────╯   │
╰──────────────────────────────────────────────────────────────────────────╯
```

* Vermeer 为默认图计算入口；Computer 用于 Java BSP 作业。

### 核心组件

- **HugeGraph 核心引擎（OLTP）**：通过 HugeGraph Server 提供 REST API，并支持 Gremlin 和 Cypher 查询
- **HugeGraph Toolchain**：包含 Java/Go Client、Loader、Hubble、Spark Connector 和 Tools；Python Client 位于 HugeGraph-AI，Rust Client 正在开发中
- **HugeGraph Computer**：仓库内包含分布式 Computer 引擎和内存计算引擎 Vermeer
- **HugeGraph-AI**：包含 Ontogeny（自演进本体平台）、MCP、LLM SDK、GraphRAG、图机器学习、Python Client 和 Vermeer Python Client

### 部署模式

| 模式 | 核心组件 | 适用场景 | 数据规模 |
|---|---|---|---|
| **单机模式** | Server + RocksDB | 开发、测试、Graph AI 和中小规模生产环境 | ≤ 2 TB |
| **分布式模式** | Server + PD + Store（HStore） | 生产环境、水平扩展和多副本部署 | ≤ 1 PB |

各组件的适用范围和启动方式见[系统介绍](introduction/)及对应快速上手文档。
