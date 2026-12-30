# HugeGraph Computing (OLAP)

LLMS index: [llms.txt](/llms.txt)

---

The HugeGraph-Computer repository contains two graph computing systems with different deployment and runtime models. Start with Go Vermeer for general graph algorithms; use Computer when you need distributed Java BSP/Pregel computation. Both can connect to HugeGraph, but their configuration and job entry points are not interchangeable.

### Default entry: Go Vermeer

```mermaid
flowchart TB
    Master["Master"] --> Workers["Workers"]
    Master -->|PD| PD["PD"]
    Workers -->|Scan| Store["Store"]
    Workers -.->|REST| Server["Server"]
```

With `load.type=hugegraph`, the Vermeer master queries PD for partition metadata and workers scan HStore Store partitions directly. Workers write results through the Server REST API only when `output.type=hugegraph`; other input sources or output settings do not require those connections.

### Java Computer

```mermaid
flowchart TB
    Config["Job configuration"] --> Master["Master"] --> Workers["Workers"]
    Master -. BSP .-> Etcd["etcd"]
    Workers <-->|REST| Server["Server"]
    Workers <-->|HDFS| HDFS["HDFS (optional)"]
```

Job configuration can be submitted through the Kubernetes Operator or YARN. Workers read graph data through the HugeGraph Server REST API and can write results back according to the output configuration. With HDFS input or output, workers access HDFS directly. The master uses etcd to coordinate BSP jobs.

- [Vermeer Quick Start](/docs/quickstart/computing/hugegraph-vermeer/) — Memory-first high-performance graph computing engine for fast OLAP algorithms.
- [Computer Quick Start](/docs/quickstart/computing/hugegraph-computer/) — Distributed Java BSP/Pregel computing framework for large-scale iterative graph analysis.
- [Computer Configuration Reference](/docs/quickstart/computing/hugegraph-computer-config/) — Configuration properties for Computer jobs and Kubernetes CRD resources.
- [Computer Source Code](https://github.com/apache/hugegraph-computer) — Source repository containing both Vermeer and Computer engines.
{.cards}

---

Section pages:

- [HugeGraph-Vermeer Quick Start](/docs/quickstart/computing/hugegraph-vermeer/): Vermeer high-performance in-memory graph computing: start once, execute repeatedly, with 15+ OLAP algorithms, seconds-to-minutes execution, deployment, loading, PageRank, and community detection.
- [HugeGraph-Computer Quick Start](/docs/quickstart/computing/hugegraph-computer/)
- [HugeGraph-Computer Configuration Reference](/docs/quickstart/computing/hugegraph-computer-config/)
