---
title: "Apache HugeGraph Introduction"
linkTitle: "System Introduction"
weight: 1
search_keywords: [HugeGraph overview, graph database introduction, architecture]
search_boost: 3
aliases:
  # Hugo 0.165 prefixes aliases with the current language path.
  - /docs/introduction/readme/
  - /docs/introduction/README/
---

## What Is Apache HugeGraph?

[Apache HugeGraph](https://hugegraph.apache.org/) is an easy-to-use, efficient, general-purpose open-source **full-stack graph system** ([GitHub](https://github.com/apache/hugegraph)). It covers three major areas: **graph databases** (OLTP real-time queries), **graph computing** (OLAP large-scale analysis), and **graph AI** (GraphRAG and graph machine learning).

HugeGraph supports fast storage and queries for tens of billions of vertices and edges, with strong OLTP performance. Its graph engine is compatible with [Apache TinkerPop 3](https://tinkerpop.apache.org) and supports both [Gremlin](https://tinkerpop.apache.org/gremlin.html) and [Cypher](https://en.wikipedia.org/wiki/Cypher) (the OpenCypher standard).

**Typical use cases:** deep relationship exploration, association analysis, path search, feature extraction, community detection, and knowledge graphs.
**Application areas:** network security, telecom anti-fraud, financial risk control, advertising and recommendations, social networks, and intelligent Q&A.

## Ecosystem Overview

```text
╭───────────────────────────────────────────────────────────────────────────╮
│                 Apache HugeGraph  ·  Full-Stack Ecosystem                 │
├───────────────────────┬────────────────────────┬──────────────────────────┤
│  Graph DB (OLTP)      │  Graph Compute (OLAP)  │  Graph AI & Agents       │
│  HugeGraph Server     │  Vermeer* (Memory/Go)  │  Ontogeny · GraphRAG     │
│  PD · HStore · Rocks  │  Computer (Java BSP)   │  MCP · LLM SDK · ML      │
│  Gremlin · Cypher     │  REST API · Telemetry  │  Python / Vermeer Client │
├───────────────────────┴────────────────────────┴──────────────────────────┤
│                            HugeGraph Toolchain                            │
│  Hubble (UI / Text2GQL) · Loader (Resume / Replay) · Flink CDC (J17)      │
│  Tools · Spark 3.5 Connector · SeaTunnel 3.0+ · Client (Java / Go / Py)   │
╰───────────────────────────────────────────────────────────────────────────╯
```

## HugeGraph Server (OLTP Graph Engine)

HugeGraph Server is the OLTP engine and service entry point for the graph database. It handles property graph modeling, transaction processing, query execution, and API access. Graph data is stored in the configured RocksDB, HStore, or HBase backend.

- **Property graph and schema**: Manages VertexLabel, EdgeLabel, PropertyKey, and IndexLabel definitions
- **Query languages**: Supports Gremlin (TinkerPop 3) and Cypher (OpenCypher)
- **REST API**: Provides endpoints for schemas, graph data, queries, tasks, and operations
- **Indexes and queries**: Supports exact, range, and compound-condition queries
- **Storage backends**: Supports RocksDB (recommended for standalone), HStore (recommended for distributed), and HBase (deprecated and planned for removal in HugeGraph 2.0). Legacy backends such as Cassandra,
  MySQL, and PostgreSQL were disabled in 1.7.0 and removed in 1.8.0

The main modules include `hugegraph-core`, the storage backend modules, and `hugegraph-api`. Core implements the graph model, transactions, and query logic; backend modules connect to specific storage systems; and the API module provides HTTP access. Current REST resource paths include the graph space and graph name, for example:

```text
/graphspaces/{graphspace}/graphs/{graph}
```

Standalone deployments commonly use RocksDB. Distributed deployments use HStore: PD manages cluster metadata and partition scheduling, while Store persists graph data and replicas. HBase can be used as a separate storage backend; it is deprecated and planned for removal in 2.0.

- [Server Quick Start](/docs/quickstart/hugegraph/hugegraph-server/)
- [PD Quick Start](/docs/quickstart/hugegraph/hugegraph-pd/)
- [HStore Quick Start](/docs/quickstart/hugegraph/hugegraph-hstore/)
- [REST API](/docs/clients/restful-api/)

## HugeGraph Toolchain

HugeGraph Toolchain provides clients, data import, visual management, Spark integration, and command-line operations. Together, these tools cover the main stages of a graph application's lifecycle, from data ingestion to routine management.

| Module | Purpose |
|---|---|
| [Client](/docs/clients/client/hugegraph-client/) | Wraps schema management, graph data reads and writes, Gremlin, and Traverser APIs; supports Java, [Python](/docs/clients/client/hugegraph-client-python/), and [Go](/docs/clients/client/hugegraph-client-go/), with a Rust client under development |
| [Loader](/docs/quickstart/toolchain/hugegraph-loader/) | Reads data from local files, HDFS, JDBC, Kafka, or another graph, converts it into vertices and edges, and imports it into HugeGraph in batches |
| [Hubble](/docs/quickstart/toolchain/hugegraph-hubble/) | Provides a web management interface for graph connections, schemas, data import, Gremlin queries, and visual results |
| [Spark Connector](/docs/quickstart/toolchain/hugegraph-spark-connector/) | Reads and writes HugeGraph data in Spark jobs for offline big-data processing |
| [SeaTunnel Sink](/docs/quickstart/toolchain/import/hugegraph-seatunnel-connector/) | Imports data into HugeGraph through SeaTunnel 3.0+; see the [Source guide](/docs/quickstart/toolchain/export-migration/hugegraph-seatunnel-source/) for exports and migrations |
| [Tools](/docs/quickstart/toolchain/hugegraph-tools/) | Provides command-line operations for deployment, graph management, backup and restore, and Gremlin execution |
{.wide}

## Graph Computing Engines (OLAP)

The HugeGraph-Computer repository provides two complementary OLAP graph computing engines. Start with Vermeer for general graph algorithms; use Computer when you need the Java BSP/Pregel computing model:

- **Vermeer (default entry)**: Written in Go, it uses a master-worker architecture and primarily performs in-memory computation. It provides REST APIs, gRPC, and a web UI, and is suitable for fast small- and medium-scale graph analysis.
- **Computer**: Written in Java, it implements the distributed BSP/Pregel computing model and can run on Kubernetes, YARN, or local processes. It can spill data to disk when memory thresholds are exceeded and is suitable for larger graph computing workloads.

Both engines can read HugeGraph data, but their runtime architectures, resource requirements, configuration, and algorithm interfaces differ.

- [Vermeer Quick Start](/docs/quickstart/computing/hugegraph-vermeer/)
- [Computer Quick Start](/docs/quickstart/computing/hugegraph-computer/)

## HugeGraph-AI (Graph + AI)

HugeGraph-AI connects graph technology with large language models and graph machine learning frameworks. The repository uses Python 3.12 or later and manages its workspace with `uv`. Its main modules are:

- **Ontogeny**: Provides a self-evolving operational ontology platform
- **hugegraph-mcp**: Provides graph tools for AI clients through MCP
- **hugegraph-llm-sdk**: Provides schema design, validation, and property-graph extraction
- **hugegraph-llm**: Provides GraphRAG, knowledge graph construction, natural-language queries, and Text2Gremlin
- **hugegraph-ml**: Provides models for node classification, graph classification, graph embeddings, link prediction, and fraud detection
- **hugegraph-python-client**: Manages schemas, graph data, and Gremlin queries from Python
- **vermeer-python-client**: Calls Vermeer graph computing services from Python

[HugeGraph-AI Quick Start](/docs/quickstart/hugegraph-ai/quick_start/)

## Deployment Modes

| Mode | Core Components | Suitable Scenarios | Reference Scale |
|---|---|---|---|
| **Standalone (OLTP)** | Server + RocksDB | Development, testing, Graph AI, and small to medium-scale production environments | ≤ 2 TB (illustrative) |
| **Distributed (OLTP)** | Server + PD + Store (HStore) | Production, horizontal scaling, and multi-replica deployment | ≤ 1 PB (illustrative) |

{.wide}

These scales are general reference figures; actual capacity depends on hardware, graph structure, and workload.
Graph computing is an OLAP workload. Its capacity and resource requirements depend on the selected engine, graph structure, and algorithm, and do not use the OLTP storage capacity figures above.

## Where to Start

- [Server Quick Start](/docs/quickstart/hugegraph/hugegraph-server/) — Start the graph database and run queries.
- [Loader](/docs/quickstart/toolchain/hugegraph-loader/) — Import data in batches from files, JDBC, Kafka, or HDFS.
- [SeaTunnel](/docs/quickstart/toolchain/import/hugegraph-seatunnel-connector/) — Import or migrate graph data with SeaTunnel 3.0+.
- [Hubble](/docs/quickstart/toolchain/hugegraph-hubble/) — Manage graphs and queries through a web interface.
- [HugeGraph Computing](/docs/quickstart/computing/hugegraph-vermeer/) — Run Vermeer or Computer graph algorithms.
- [HugeGraph-AI](/docs/quickstart/hugegraph-ai/) — Build GraphRAG or graph machine learning applications.
{.cards}

## Community {#community}

- [GitHub Issues](https://github.com/apache/hugegraph/issues)
- Developer mailing list: [dev@hugegraph.apache.org](mailto:dev@hugegraph.apache.org)
- [How to subscribe to the mailing list](/docs/contribution-guidelines/subscribe/)
- Security reports: [security@hugegraph.apache.org](mailto:security@hugegraph.apache.org)
- WeChat public account: Apache HugeGraph

![WeChat QR Code](/images/docs/community/wechat.png)
{width="300" height="94"}
