---
title: "FAQ"
linkTitle: "FAQ"
weight: 6
description: "Troubleshoot HugeGraph upgrades, HStore clusters, authentication, Gremlin and Cypher queries, imports, Vermeer, and GraphRAG."
---

Find answers to common deployment, configuration, query, and upgrade questions.

## A. Installation, versions, and upgrades {#deployment}

### 1. Why do my Java environment and Gremlin configuration fail after an upgrade? {#java-runtime}

HugeGraph 1.7.0 was the last release supporting Java 11. Current master (the 1.8 baseline) requires Java 17 to build and run and uses TinkerPop 3.8.1 and Groovy
4. Merge custom settings into the new distribution's `gremlin-server.yaml`, paying particular attention to serializer classes and registries. See [Server Quick
Start](/docs/quickstart/hugegraph/hugegraph-server/) and the [Gremlin 3.8 migration guide](/docs/guides/gremlin-migration-3.8/).

### 2. Why does init-store fail with HStore? Must component counts match? {#initialize-backend}

Start distributed components in **PD → Store → Server** order. Confirm that PD has elected a leader and Store has registered and is ready; instance counts need
not match. HStore skips local storage initialization, but `init-store` may still initialize the built-in administrator when authentication is enabled. Consider
`init_store.enabled=false` only when the storage already contains the necessary metadata and administrator account. See [Server Quick
Start](/docs/quickstart/hugegraph/hugegraph-server/).

### 3. Can I use a 1.8 image directly with existing 1.7 HStore data? {#hstore-graphid-upgrade}

> [!WARNING]
> **High-risk data operation:** Some 1.7 bulk-write paths may use reserved GraphID `0xFFFE`. After a direct upgrade, historical data may not be readable through
> normal graph mappings.

Stop writes, retain evidence of ownership, take a cold backup, and run offline checks on every Store before upgrading. Stop if a reserved prefix or an
incomplete migration marker is found. Conversion is unnecessary only when mappings are valid and no abnormal historical rows exist. See [HStore GraphID upgrade
and recovery](/docs/guides/hstore-graphid-upgrade/).

### 4. Why do permissions or data change after upgrading Docker or Hubble? {#docker-hubble-upgrade}

Current master images run as a non-root user. Ownership of old volumes and anonymous application volumes reused by Compose can cause `Permission denied` or
retain old configuration. Check and back up the actual data mounts, migrate to explicit persistent volumes, and then address permissions and application volume
updates; avoid accidental use of `down -v`. Hubble master uses a separate H2 2.x metadata database, `hubble-v2`, and does not automatically migrate old
metadata. Keep the old package and data and use a new data directory. See the [Docker Compose guide](/docs/guides/hugegraph-docker-cluster/) and [Hubble
guide](/docs/quickstart/toolchain/hugegraph-hubble/).

### 5. Why does process memory keep growing with RocksDB? {#rocksdb-memory}

RocksDB write buffers and block caches use native memory outside the JVM heap; multiple graphs and column families increase the total. Monitor process RSS,
container memory limits, JVM heap, `rocksdb.write_buffer_size`, `rocksdb.max_write_buffer_number`, and `rocksdb.block_cache_capacity`. Limit traversal size and
returned results for large queries. Increasing `-Xmx` alone can crowd out native memory. See [RocksDB configuration](/docs/config/config-backend-rocksdb/).

## B. Configuration, authentication, and security {#configuration}

### 1. Why is a graph or schema missing on another Server? {#metadata-cluster}

Bypass the load balancer and check each Server's graph space, graph name, PD address, and effective metadata namespace. With `usePD=true`, Server's `cluster`
sets the prefix (default `hg-test`); with `usePD=false`, `pd.cluster` of the first opened HStore graph sets it (default `hg`). Align the effective prefix with
Store's `pd.cluster`. Confirm the original namespace before changing an environment with existing data. See [HStore backend
configuration](/docs/config/config-backend-hstore/).

### 2. Why does changing hstore.shard_count not change the replica count? {#hstore-shard-count}

Server declares `hstore.shard_count`, but the storage adapter does not read it. PD's `partition.default-shard-count` in `application.yml` controls replica
count; `hstore.partition_count` controls partition count. Check the current partition and replica distribution before changing an existing cluster. See [HStore
backend configuration](/docs/config/config-backend-hstore/).

### 3. Why does Gremlin return 403 when I can read and write the graph? {#gremlin-execute}

Current master enables the Groovy `policy` by default, blocking custom Java calls, thread operations, and some administrative operations. With authentication
enabled, script or bytecode execution also requires `EXECUTE` permission on the target graph's `GREMLIN` resource, separately from graph read and write
permissions. Set `aliases` explicitly for synchronous requests; omitting it may require execution permission on every registered graph. See [Groovy script
policies](/docs/guides/security/#groovy-script-policies).

### 4. Why does Hubble report Invalid Token, or login fail after rebuilding Server? {#invalid-token}

Check token expiry, the authentication graph, and whether requests reach Servers with different signing keys. In current master Docker Compose, configure the
same persistent `HUGEGRAPH_AUTH_TOKEN_SECRET` for every Server replica (an explicit secret must be at least 32 bytes). The `1.7.0` standalone image does not
read the corresponding `HG_SERVER_AUTH_TOKEN_SECRET`; retain `auth.token_secret` in the authentication graph configuration. See [authentication
configuration](/docs/config/config-authentication/) and the [Docker Compose guide](/docs/guides/hugegraph-docker-cluster/).

## C. Queries and modeling {#queries}

### 1. Why does Gremlin fail or return fewer results after upgrading to TinkerPop 3.8? {#gremlin-38}

TinkerPop 3.8 removed the `has(key, traversal)` overload and replaced no-argument `none()` with `discard()`. For missing properties, `order().by()` may filter
elements and `project().by()` may omit keys. Use `coalesce()` to supply defaults when elements must be retained. For upserts, use `mergeV()` / `mergeE()` with
explicit match conditions and creation properties.

```groovy {tab="TinkerPop 3.7"}
g.V().hasLabel('person')
 .has('age', __.is(gt(30)))
 .order().by('age')
 .none()
```
```groovy {tab="TinkerPop 3.8"}
g.V().hasLabel('person')
 .has('age', gt(30))
 .order().by(coalesce(values('age'), constant(0)))
 .discard()
```

See the [Gremlin 3.8 migration guide](/docs/guides/gremlin-migration-3.8/).

### 2. Why does Cypher return 401 or fail with more than 16 parameters? {#cypher-auth-parameters}

When authentication is enabled, send valid Basic or Bearer credentials and confirm authentication is configured for both REST and the Gremlin endpoint executing
the query. Parameterized queries require a JSON `POST` with a `parameters` object containing at most 16 top-level parameters. Group additional fields in a Map
and reference them explicitly; `GET` does not support a parameter Map. See the [Cypher guide](/docs/language/hugegraph-cypher/).

### 3. Why do I get NoIndexException even after creating an index? {#index-coverage}

Indexes belong to specific vertex or edge labels. If multiple labels share a property, an index on only one may not cover a cross-label query. Current master
checks all candidate labels to avoid incomplete results. Use `hasLabel()` to restrict the query or create indexes compatible with the predicate for all relevant
labels. See [IndexLabel API](/docs/clients/restful-api/indexlabel/) and [HugeGraph Examples](/docs/language/hugegraph-example/).

### 4. Why does P.within() not find SET or LIST properties? {#collection-predicate}

`within()` tests whether a single value belongs to a set of candidates. Collection membership requires a containment predicate. In native HugeGraph traversals,
use `ConditionP.contains("gremlin")` and create a compatible index on the property. Predicate syntax may differ between Java Client, Gremlin scripts, and
Traverser REST API; do not pass a Java expression as a string to another interface. See the [Gremlin guide](/docs/language/hugegraph-gremlin/) and [PropertyKey
API](/docs/clients/restful-api/propertykey/).

### 5. Why can CSV edge imports not find vertices? Can one edge label connect multiple vertex types? {#edge-links}

<span id="vertex-id"></span><span id="modeling"></span>With `PRIMARY_KEY`, the business key can differ from the full vertex ID. For direct REST calls, use the
actual returned ID, quote string IDs, URL-encode them, and keep types consistent. Map Loader `source` and `target` columns in endpoint-label and primary-key
order, and import vertices first.

**A normal edge label or subtype edge label can define only one pair of source and target vertex types.** Use separate edge labels for different endpoint
combinations. See [HugeGraph Examples](/docs/language/hugegraph-example/) and the [Loader guide](/docs/quickstart/toolchain/hugegraph-loader/).

## D. Import, migration, and toolchain {#data-management}

### 1. How do I recover an interrupted Loader job or handle SUM update outcome is unknown? {#loader-recovery}

> [!WARNING]
> **Non-idempotent writes:** `SUM update outcome is unknown` means the server may already have applied the addition. Re-running it can add the value twice.
> Check target data before deciding what to replay.

After a normal stop, resume the original input with `--incremental-mode true`, keeping the mapping, input path, target graph, and progress directory unchanged.
After fixing failed records, use `--failure-mode true` to replay the failure file; replay does not advance the original input's progress. See [Loader recovery
and failure replay](/docs/quickstart/toolchain/import/hugegraph-loader-recovery/).

### 2. Why does Flink CDC reject a primary-key update? {#cdc-identity-update}

Current CDC `UPDATE` requires vertex IDs, edge endpoints, and sort keys to remain unchanged, and a nonempty `update_strategies` configuration. If source
identity changes, the connector rejects the update before writing to the graph to avoid losing edges after deleting the old vertex. Plan a separate migration
and edge reconstruction; checkpoints do not convert identities automatically. See the [Flink CDC guide](/docs/quickstart/toolchain/import/hugegraph-flink-cdc/).

### 3. Why are records missing after a SeaTunnel job completes? {#seatunnel-fallback}

Check whether the Sink explicitly enables `batch_failure_fallback=true` and whether `max_insert_errors` permits skipped records. With individual-record fallback
enabled, a failed batch is retried one record at a time, and skipped records are not automatically written to the graph. For complete migration, explicitly
configure `batch_failure_fallback=false` and compare source, target, and failed-record counts after the job. See the [SeaTunnel Sink
guide](/docs/quickstart/toolchain/import/hugegraph-seatunnel-connector/).

### 4. Why do data, permissions, or vertex IDs change after backup and restore? {#backup-restore}

<span id="schema-cache"></span>`backup -t all` exports graph schema, vertices, and edges, but not system configuration or user permissions; batched reads do not
form a global transactional snapshot. Use `RESTORING` for an empty graph and `MERGING` to merge into an existing graph. The latter may recalculate `PRIMARY_KEY`
vertex and related edge IDs using target schema IDs. Check backup integrity before restoring, then verify counts and sample relationships. Do not modify
underlying storage directly: the in-memory schema cache will disagree with disk; restart Server if this has already happened. See [backup and
restore](/docs/guides/backup-restore/).

## E. Graph computing and AI {#computing-ai}

### 1. Why does Vermeer return 405 or have no available Worker? {#vermeer-task}

Create native Vermeer tasks with `POST /api/v1/tasks/create`. Posting to the collection path `POST /api/v1/tasks` returns `405`; some older builds even return
success without creating a task. If a submitted task cannot be scheduled, check Worker registration, WorkerGroup membership, and Master/Worker versions. Current
master rejects Workers with mismatched versions, so upgrade all compute nodes together. See [Vermeer Quick Start](/docs/quickstart/computing/hugegraph-vermeer/)
and the [compute engine upgrade guide](/docs/quickstart/computing/olap-upgrade/).

### 2. Why can an algorithm not write its results back? {#vermeer-result-type}

Some algorithm output property types are stricter in the 1.8 baseline. A mismatch with the target graph schema causes write-back to fail:

| Algorithm / mode | Output property type |
| --- | --- |
| `triangle_count` | `LONG` (an old `INT` property key cannot receive it directly) |
| `cycle_detection` (`boolean` mode) | `INT` |
| `cycle_detection` (`all` / `limit` mode) | `TEXT` |

Check the target schema before running; if types conflict, plan a new result property key or migrate the target graph. See [OLAP
algorithms](/docs/quickstart/computing/olap-algorithms/).

### 3. Why do Python client and MCP examples not run directly? {#python-mcp-version}

The Python client's PyPI package is `hugegraph-python`, its source directory is `hugegraph-python-client`, and its import module is `pyhugegraph`. Current AI
master requires Python 3.12–3.14; released SDKs and master examples may use different interface names. PyPI `hugegraph-mcp==1.7.1` uses STDIO and supports
Python 3.10+; master additionally supports authenticated local read-only Streamable HTTP. See the [Python client](/docs/clients/client/hugegraph-client-python/)
and [MCP guide](/docs/quickstart/hugegraph-ai/hugegraph-mcp/).

### 4. Why do GraphRAG .env changes not take effect? Where is the old hg-llm Chart? {#graphrag-configuration}

Current HugeGraph-LLM configuration precedence is **constructor arguments > `settings.yaml` > process environment variables > `.env` > defaults**. Model
connections saved through the web interface or API are written to `settings.yaml`. Check the corresponding credentials when changing service addresses and
restart after manually editing the file. The standalone `hg-llm` Chart is retired; use the HugeGraph Helm Chart with `values-rag.yaml` for new deployments. See
the [LLM configuration reference](/docs/quickstart/hugegraph-ai/config-reference/) and [GraphRAG deployment](/docs/quickstart/hugegraph/hugegraph-helm-rag/).

Search for other issues in [Server](https://github.com/apache/hugegraph/issues), [Toolchain](https://github.com/apache/hugegraph-toolchain/issues),
[Computer](https://github.com/apache/hugegraph-computer/issues), and [AI](https://github.com/apache/hugegraph-ai/issues).
