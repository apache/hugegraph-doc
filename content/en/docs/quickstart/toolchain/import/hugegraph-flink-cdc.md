---
title: "Flink CDC Migration and Operations (Java 17)"
linkTitle: "Flink CDC"
weight: 3
description: "HugeGraph CDC synchronization with Flink 2.2.1 and MySQL CDC 3.6.0-2.2 on Java 17, including parameter constraints and failure boundaries."
---

On unreleased `master`, HugeGraph Loader's Flink CDC integration targets **Flink 2.2.1** and **MySQL CDC 3.6.0-2.2**. The submitting JVM, JobManager and TaskManager must all run **Java
17**. For released versions such as 1.7.0, consult the corresponding release documentation and distribution.

![MySQL changes pass through one source and sink per mapping. A changed identity stops the update.](/images/docs/diagrams/flink-cdc-flow.gif)

> [!WARNING]
> **Validation scope**: CI has verified vertex CDC with real MySQL and Flink for snapshots, inserts, updates, deletes, `NULL`, primary-key change rejection,
> TaskManager restart, savepoint replay and rebuilding a new database. Edge CDC, more complex mappings and production cluster deployment require separate
> acceptance testing. Checkpoint flush does not guarantee cross-graph transactions or exactly-once delivery.

## Topology and data flow constraints

```text
  MySQL (binlog_row_image = FULL)
                 │
                 ▼
     ┌─────────────────────┐
     │  Source Reader × 1  │  Each mapping is serial to preserve change order
     └──────────┬──────────┘
                ▼
     ┌─────────────────────┐
     │  HugeGraph Sink × 1 │  --cdc-sink-parallelism supports only 1
     └──────────┬──────────┘
                ▼
        HugeGraph Server
  (UPDATE checks unchanged ID, endpoints and sortKey)
```

## Prerequisites and build

1. **Prepare matching dependencies and driver**: Build and install the matching Java 17 Client and its server dependencies. MySQL Connector/J is an external
   `provided` dependency and is **not included** in the shaded JAR or distribution. Manually place a compatible driver in the `lib/` directory on both Flink
   **JobManager and TaskManager**.
2. **Run adapter unit tests**:

   ```bash
   mvn test -pl hugegraph-loader \
     -Dtest=FlinkSinkSerializationTest,HugeGraphSinkTest,HugeGraphDeserializationTest
   node --test hugegraph-loader/src/test/scripts/flink-launcher.test.cjs
   ```

3. **Runtime setup**: Point `FLINK_HOME` to the target Flink installation and retain the distribution's default `env.java.opts.all` module-access options. The
   launcher selects the unique `*hugegraph-loader*-shaded.jar` under `lib/`.
{.steps}

## Launch options and constraints

Without `--`, all arguments are Loader options. To pass Flink options too, put **Flink options before `--` and Loader options after it**:

```bash {tab="Loader options only"}
bin/hugegraph-flinkcdc-loader.sh --file mapping.json --graph hugegraph
```
```bash {tab="With Flink options"}
bin/hugegraph-flinkcdc-loader.sh -p 1 -- \
  --file "my mappings/mysql.json" --graph hugegraph --cdc-sink-parallelism 1
```

> [!NOTE]
> **Two meanings of `-p`**: Before `--`, `-p` is Flink parallelism; after `--`, it is the HugeGraph Server port. Even if global parallelism is `2`, the CDC
> entry point forces Source and Sink parallelism to `1` per mapping and rejects other `--cdc-sink-parallelism` values.

- **Rejected options**: `--dry-run true` and `--use-prefilter true` are rejected before creating a Sink or connecting to Server.
- **`UPDATE` and identity constraints**:
  - MySQL must enable `binlog_row_image=FULL`; a missing before image causes an explicit error.
  - The mapping must supply nonempty `update_strategies`. `UPDATE` supports only unchanged vertex IDs, edge endpoints and sortKeys. Identity changes are
    rejected before writing, preserving the original element and adjacent edges.
  - CDC converts non-null source fields to strings before Loader mapping. Configure string markers in `null_values`, such as `"0"` or `"<NULL>"`; numeric `0`
    does not match `"0"`.
  - Replayed deletion of an already absent element is accepted. A new snapshot written to an old graph does **not** automatically remove records deleted at the
    source during downtime; rebuild a new target graph or reconcile the data.

> [!WARNING]
> **Known UUID edge limitation**: The current server's `check_vertex=true` edge creation API cannot convert JSON string UUID endpoints according to the Schema
> type for lookup. UUID edge CDC has not yet been validated.

## Related documentation

- [Loader recovery and failure replay](/docs/quickstart/toolchain/import/hugegraph-loader-recovery/)
- [Upstream `flink-cdc-java17.md`](https://github.com/apache/hugegraph-toolchain/blob/master/hugegraph-loader/docs/flink-cdc-java17.md)
