---
title: "OLAP Algorithm Catalog"
linkTitle: "OLAP Algorithms"
weight: 3
description: "Built-in Vermeer and HugeGraph Computer graph algorithms, assumptions, output types, and 1.8.0 changes."
---

This catalog lists the built-in OLAP graph algorithms registered in the Vermeer and HugeGraph Computer source for selection, configuration, and write-back type checks.

> [!WARNING]
> **Output property types changed in 1.8.0:** Check the result property key type in the target graph before writing results to HugeGraph.
> - **`triangle_count`:** The output type changed from `INT` to **`LONG`**.
> - **`cycle_detection` (`boolean` mode):** The output type changed from `TEXT` to **`INT`**; `all` and `limit` remain **`TEXT`**.
> - See the [Computer and Vermeer Upgrade Guide](/docs/quickstart/computing/olap-upgrade/).

## Vermeer built-in algorithms (`vermeer/algorithms/`)

| Category | Algorithm (source file) | Description / constraints |
| --- | --- | --- |
| **Centrality** | `pagerank` (`pagerank.go`) | Global vertex importance ranking |
| **Centrality** | `personalized_pagerank` (`personalized_pagerank.go`) | Personalized PageRank around a source vertex |
| **Centrality** | `degree` (`degree.go`) | Vertex degree statistics |
| **Centrality** | `betweenness_centrality` (`betweenness_centrality.go`) | Betweenness centrality (unweighted graph semantics) |
| **Centrality** | `closeness_centrality` (`closeness_centrality.go`) | Closeness centrality |
| **Community and structure** | `louvain` (`louvain.go`) | Community detection (unweighted) |
| **Community and structure** | `louvain_weighted` (`louvain_weighted.go`) | Weighted community detection |
| **Community and structure** | `lpa` (`lpa.go`) | Label propagation community detection |
| **Community and structure** | `slpa` (`slpa.go`) | Overlapping community detection (Speaker-Listener LPA) |
| **Community and structure** | `wcc` (`wcc.go`) | Weakly connected components |
| **Community and structure** | `scc` (`scc.go`) | Strongly connected components |
| **Community and structure** | `kcore` (`kcore.go`) | K-core decomposition |
| **Community and structure** | `triangle_count` (`triangle_count.go`) | Triangle count (undirected graph; write-back type is **`LONG`** in 1.8.0) |
| **Community and structure** | `clustering_coefficient` (source: `clustering_coeffcient.go`) | Clustering coefficient (request uses registered name `clustering_coefficient`) |
| **Community and structure** | `jaccard` (`jaccard.go`) | Vertex Jaccard similarity |
| **Paths and cycles** | `sssp` (`sssp.go`) | Single-source shortest path |
| **Paths and cycles** | `kout` (`kout.go`) | K-hop neighbor traversal |
| **Paths and cycles** | `depth` (`depth.go`) | Vertex depth calculation |
| **Paths and cycles** | `cycle_detection` (`cycle_detection.go`) | Cycle detection (`boolean` / `all` / `limit`; in 1.8.0 `boolean` is **`INT`**, others **`TEXT`**) |
{.wide .expand}

> [!NOTE]
> Vermeer registers more algorithms than some older Hubble forms expose. When submitting tasks directly, use `/api/v1/tasks/create` for the Vermeer version running in the cluster.

## HugeGraph Computer built-in algorithms (`computer/computer-algorithm/`)

| Category | Built-in algorithms |
| --- | --- |
| **Centrality (`centrality`)** | PageRank, Betweenness Centrality, Closeness Centrality, Degree Centrality |
| **Community and structure (`community`)** | Clustering Coefficient, K-core, LPA, Triangle Count, WCC |
| **Paths (`path`)** | Cycle Detection, filtered Cycle Detection, Single-Source Shortest Path (SSSP) |
| **Sampling (`sampling`)** | Random Walk |
{.wide}

## Related documentation

- [Vermeer Quick Start](/docs/quickstart/computing/hugegraph-vermeer/)
- [Vermeer REST API](/docs/clients/restful-api/vermeer/)
- [Computer Quick Start](/docs/quickstart/computing/hugegraph-computer/)
- [Computer and Vermeer Upgrade Guide](/docs/quickstart/computing/olap-upgrade/)
