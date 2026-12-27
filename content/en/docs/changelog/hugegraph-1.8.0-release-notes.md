---
title: "HugeGraph 1.8.0 Release Notes"
linkTitle: "Release-1.8.0"
weight: 1
---

> WIP: This doc is under construction, please wait for the final version (BETA)

### Runtime & Version Requirements

1.7.0
: The last release supporting **Java 11**.

1.8.0
: **Server, PD and Store require Java 17** for runtime and source builds.
: The graph traversal framework upgrades to **Apache TinkerPop 3.8.1** and the script engine to **Groovy 4.0.25**.
{.timeline}

### Key Breaking Changes & Compatibility {.update tags="Gremlin, Configuration, Client"}

#### 1. Critical Gremlin Traversal Breaking Changes
- **Removed `has(key, traversal)` overload**: In Groovy on HugeGraph 1.8, legacy syntax fails immediately with an `Invalid data type of query value` exception due to strong type checks (pure TinkerGraph returns empty results). Use `has('age', gt(30))` for simple conditions, or `filter(__.values('age').is(gt(30)))` for child traversals.
- **Removed `store()` & scoped `aggregate()`**: Use `aggregate('x')` for global eager collection; use `local(__.aggregate('x'))` for lazy or per-object collection.
- **Step `none()` renamed to `discard()`**: Discarding incoming traversers must now use `discard()` (avoids collision with new collection predicate `none(P)`).
- **Strict `by()` behavior on missing properties**: Vertices missing properties are dropped in `order().by()`; keys are omitted from maps in `project().by()`; paths are discarded in `path().by()`. Wrap with `coalesce()` to provide explicit defaults if preservation is needed.
- **`choose()` semantics alignment**: Executes only the first matching branch when conditions overlap; passes elements through unchanged by default when no branch matches or values are absent.

> For comprehensive query comparison examples and the full migration checklist, see the [HugeGraph 1.8.0 Gremlin Migration & Compatibility Guide](../guides/gremlin-migration-3.8).

#### 2. Server Configuration & Client Compatibility
- **Serializer class names**: Serializer packages in `conf/gremlin-server.yaml` moved from `org.apache.tinkerpop.gremlin.driver.ser.*` to `org.apache.tinkerpop.gremlin.util.ser.*`.
- **HugeGraph Client 1.5.0**: Basic CRUD and schema operations are backward-compatible on Server 1.8.0; however, Gremlin queries fail due to missing GraphSpace aliases, and auth paths require upgrading the client or using HTTP endpoints.
- **GPL word analyzer no longer bundled**: `word-1.3.jar` is no longer bundled by default due to license compliance.
  Graphs configured with `search.text_analyzer=word` remain supported once `word-1.3.jar` is placed in Server's `lib/` directory.
  Alternatively, switch to IK or SmartCN (note that switching analyzers requires rebuilding search indexes).

---

### hugegraph

#### API Changes
- **BREAKING CHANGE**: Upgrade TinkerPop to 3.8.1 and require Java 17 runtime
- **BREAKING CHANGE**: Shared foundation module migration (`hugegraph-struct`)

#### Feature Changes
- Support TinkerPop 3.8 steps including `discard()`, `mergeV()`, `mergeE()`, and date steps (`datetime()`, `dateAdd()`, `dateDiff()`)
- Enable Groovy script policies (`policy`) by default on Server and Store; see the [upgrade guide](/docs/guides/security/#groovy-script-policies).
- Support Groovy 4.0.25 on Java 17; retain `HugeSecurityManager` only in `legacy` mode.
- Improve count query visibility inside uncommitted transactions

#### HStore writes and schema updates

- If a Store node changes while the client is staging a transaction, the client stages the entire batch again before sending it
  ([#3586](https://github.com/apache/hugegraph/pull/3586)).
- When the deadline expires before Raft confirms a write, the outcome is **unknown**. Check the stored data before retrying,
  especially for updates that add to an existing value ([#3575](https://github.com/apache/hugegraph/pull/3575)).
- Concurrent requests to the same Server can now append properties to a vertex or edge label without losing each other's changes
  ([#3600](https://github.com/apache/hugegraph/pull/3600)). Route concurrent changes to the same label through one Server.
- Other HStore Servers refresh their schema caches through PD events ([#3481](https://github.com/apache/hugegraph/pull/3481)).
  This change applies to schema metadata only.

### hugegraph-toolchain

#### Loader

- With one uncompressed local CSV input (file or directory) and default Loader settings, each file has its own checkpoint.
  After a read limit or an orderly shutdown, remove the limit and set `--incremental-mode true`.
  Keep the mapping, input, target graph and progress directory unchanged
  ([#1021](https://github.com/apache/hugegraph-toolchain/pull/1021)).
  After a forced stop, shutdown timeout or uncertain write, check the graph before resuming.
  Do not use this [resume procedure](https://github.com/apache/hugegraph-toolchain/blob/9b920563b5/hugegraph-loader/README.md#resume-a-local-csv-import)
  with split or compressed files, direct or restore mode, a separate vertex pass, data clearing,
  input ranges, vertex filtering, edge limits or generated short IDs.
- `--failure-mode true` preserves the source checkpoint. A full replay leaves completed inputs with an empty `.error` file and skips them on the next run.
  Keep a separate failure directory per graph. Omit file ranges and read limits. Live replay rejects `--clear-all-data`
  ([#1022](https://github.com/apache/hugegraph-toolchain/pull/1022)).
  Identical failed lines share a log entry, so check counts against the original input before replay.
  After an interruption, check the graph and failure files before retrying additive updates.
- The optional vertex prefilter tracks IDs separately for each import and label
  ([#979](https://github.com/apache/hugegraph-toolchain/pull/979)).

#### Hubble

- When importing users in batches, quote fields if leading or trailing whitespace matters. Hubble now uses Apache Commons CSV,
  which trims surrounding Unicode whitespace in unquoted fields and rejects unclosed quotes.
  This change is specific to Hubble user imports ([#1030](https://github.com/apache/hugegraph-toolchain/pull/1030)).
