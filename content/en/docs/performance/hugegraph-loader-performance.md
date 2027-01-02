---
title: "HugeGraph-Loader Performance"
linkTitle: "HugeGraph-Loader Performance"
weight: 3
---

> [!WARNING]
> **Historical benchmark data is severely outdated**
>
> These results come from an early historical version, with no recorded version, hardware, dataset size or test conditions.
> Do not use them as a performance reference for current versions. The community plans to provide reproducible current benchmarks;
> contributions are welcome. The figures below are retained only as historical records.

## Use Cases

When the number of graph data to be batch inserted (including vertices and edges) is at the billion level or below, 
or the total data size is less than TB, the [HugeGraph-Loader](/docs/quickstart/toolchain/hugegraph-loader) tool can be used to continuously and quickly import
graph data.

## Performance

> The test uses the edge data of website.

### RocksDB single-machine performance (Update: multi-raft + rocksdb cluster is supported now)

- When the label index is turned off, 228k edges/s.
- When the label index is turned on, 153k edges/s.

### Cassandra cluster performance

- When label index is turned on by default, 63k edges/s.

> [!WARNING]
> **Historical benchmark data is severely outdated**
>
> The RocksDB and Cassandra results above are from early versions and lack version, hardware and dataset conditions.
> Cassandra was removed in 1.7.0 and later. Do not use these results for current performance selection or capacity planning.
> The community plans to update the benchmarks.
