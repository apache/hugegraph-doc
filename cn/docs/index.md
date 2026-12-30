# Documentation

LLMS 索引： [llms.txt](/cn/llms.txt)

---

## Apache HugeGraph 文档

Apache HugeGraph 包含图数据库、图计算和图 AI 组件。HugeGraph 核心引擎负责属性图管理、事务处理与实时查询，Computer 和 Vermeer 运行图算法，HugeGraph-AI 提供 GraphRAG、图机器学习和 Python 客户端。

### 按场景快速导航

| 我想要... | 从这里开始 |
|----------|-----------|
| **运行图查询** (OLTP) | [HugeGraph Server 快速上手](/cn/docs/quickstart/hugegraph/hugegraph-server/) |
| **运行图算法** (OLAP) | [HugeGraph Computing](/cn/docs/quickstart/computing/hugegraph-vermeer/) |
| **构建 Graph + AI 应用** | [HugeGraph-AI](/cn/docs/quickstart/hugegraph-ai/quick_start/) |
| **批量导入数据** | [HugeGraph Loader](/cn/docs/quickstart/toolchain/hugegraph-loader/)、[SeaTunnel](/cn/docs/quickstart/toolchain/import/hugegraph-seatunnel-connector/) |
| **可视化管理图** | [Hubble Web UI](/cn/docs/quickstart/toolchain/hugegraph-hubble/) |

### 生态系统一览

```text
+-----------------------------------------------------------------+
|                   Apache HugeGraph Ecosystem                    |
+-----------------------------------------------------------------+
|  +-------------+  +-------------+  +-------------------------+  |
|  | HugeGraph   |  | Vermeer*    |  | HugeGraph-AI            |  |
|  | Core Engine |  | Computer    |  | (GraphRAG/ML/Python)    |  |
|  | (OLTP)      |  | (Java BSP)  |  |                         |  |
|  +------+------+  +------+------+  +------------+------------+  |
|         |                |                      |               |
|  +------+----------------+----------------------+------------+  |
|  | HugeGraph Toolchain                                       |  |
|  | Hubble (UI) | Loader | Client (Java/Go/Py) | Tools        |  |
|  +-----------------------------------------------------------+  |
+-----------------------------------------------------------------+
```

* Vermeer 为默认图计算入口；Computer 用于 Java BSP 作业。

### 核心组件

- **HugeGraph 核心引擎（OLTP）**：通过 HugeGraph Server 提供 REST API，并支持 Gremlin 和 Cypher 查询
- **HugeGraph Toolchain**：包含 Java/Go Client、Loader、Hubble、Spark Connector 和 Tools；Python Client 位于 HugeGraph-AI，Rust Client 正在开发中
- **HugeGraph Computer**：仓库内包含分布式 Computer 引擎和内存计算引擎 Vermeer
- **HugeGraph-AI**：包含 GraphRAG、图机器学习、Python Client 和 Vermeer Python Client

### 部署模式

| 模式 | 核心组件 | 适用场景 | 数据规模 |
|---|---|---|---|
| **单机模式** | Server + RocksDB | 开发、测试、Graph AI 和中小规模生产环境 | ≤ 2 TB |
| **分布式模式** | Server + PD + Store（HStore） | 生产环境、水平扩展和多副本部署 | ≤ 1 PB |

各组件的适用范围和启动方式见[系统介绍](/cn/docs/introduction/)及对应快速上手文档。

---

本节页面：

- [Apache HugeGraph 介绍](/cn/docs/introduction/)
- [下载 Apache HugeGraph](/cn/docs/download/download/)
- [快速上手](/cn/docs/quickstart/)
- [HugeGraph-Server 配置](/cn/docs/config/)
- [客户端与 API](/cn/docs/clients/): 通过 RESTful API、多语言客户端/SDK 与 Gremlin Console 连接并操作 HugeGraph。
- [使用指南](/cn/docs/guides/)
- [图查询语言](/cn/docs/language/)
- [PERFORMANCE](/cn/docs/performance/)
- [贡献指南](/cn/docs/contribution-guidelines/)
- [CHANGELOGS](/cn/docs/changelog/)
- [Apache 贡献者协议](/cn/docs/cla/)

---

反链：

- [Apache HugeGraph Committer 指南](/cn/docs/contribution-guidelines/committer-guidelines/)
