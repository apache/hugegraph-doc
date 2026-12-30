# Documentation

LLMS index: [llms.txt](/llms.txt)

---

## Apache HugeGraph Documentation

Apache HugeGraph includes graph database, graph computing, and graph AI components. The HugeGraph core engine manages property graphs, transactions, and real-time queries; Computer and Vermeer run graph algorithms; and HugeGraph-AI provides GraphRAG, graph machine learning, and a Python client.

### Quick Navigation by Scenario

| I want to... | Start here |
|----------|-----------|
| **Run graph queries** (OLTP) | [HugeGraph Server Quick Start](/docs/quickstart/hugegraph/hugegraph-server/) |
| **Run graph algorithms** (OLAP) | [HugeGraph Computing](/docs/quickstart/computing/hugegraph-vermeer/) |
| **Build Graph + AI applications** | [HugeGraph-AI](/docs/quickstart/hugegraph-ai/quick_start/) |
| **Batch import data** | [HugeGraph Loader](/docs/quickstart/toolchain/hugegraph-loader/), [SeaTunnel](/docs/quickstart/toolchain/import/hugegraph-seatunnel-connector/) |
| **Visualize and manage graphs** | [Hubble Web UI](/docs/quickstart/toolchain/hugegraph-hubble/) |

### Ecosystem Overview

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

* Vermeer is the default graph computing entry; Computer runs Java BSP jobs.

### Core Components

- **HugeGraph Core Engine (OLTP)**: Exposes REST APIs through HugeGraph Server and supports Gremlin and Cypher queries
- **HugeGraph Toolchain**: Includes Java/Go clients, Loader, Hubble, Spark Connector, and Tools; the Python client is maintained in HugeGraph-AI, and a Rust client is under development
- **HugeGraph Computer**: Contains the distributed Computer engine and the in-memory Vermeer engine
- **HugeGraph-AI**: Includes GraphRAG, graph machine learning, the Python client, and the Vermeer Python client

### Deployment Modes

| Mode | Core Components | Suitable Scenarios | Data Scale |
|---|---|---|---|
| **Standalone** | Server + RocksDB | Development, testing, Graph AI, and small to medium-scale production environments | ≤ 2 TB |
| **Distributed** | Server + PD + Store (HStore) | Production, horizontal scaling, and multi-replica deployment | ≤ 1 PB |

See the [system introduction](/docs/introduction/) and the corresponding quick-start guides for each component's scope and startup instructions.

---

Section pages:

- [Apache HugeGraph Introduction](/docs/introduction/)
- [Download Apache HugeGraph](/docs/download/download/)
- [Quick Start](/docs/quickstart/)
- [HugeGraph-Server Configuration](/docs/config/)
- [Clients and APIs](/docs/clients/): Connect to and operate HugeGraph with the RESTful API, multi-language client SDKs, and Gremlin Console.
- [GUIDES](/docs/guides/)
- [Graph Query Languages](/docs/language/)
- [PERFORMANCE](/docs/performance/)
- [Contribution Guidelines](/docs/contribution-guidelines/)
- [CHANGELOGS](/docs/changelog/)
- [Apache Contributor Agreements](/docs/cla/)

---

Backlinks:

- [Apache HugeGraph Committer Guide](/docs/contribution-guidelines/committer-guidelines/)
