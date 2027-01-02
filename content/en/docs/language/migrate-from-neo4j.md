---
title: "Migrating from Neo4j"
linkTitle: "Migrating from Neo4j"
weight: 4
---

## Overview

For developers migrating from Neo4j or evaluating HugeGraph. HugeGraph supports openCypher declarative query syntax,
but differences exist in the graph model, schema rules, parameter bindings, and indexing.
For language usage and compatibility references, see [HugeGraph Cypher](/docs/language/hugegraph-cypher/) and
[Cypher Compatibility](/docs/language/cypher-compatibility/).

## What carries over directly

| Neo4j concept | HugeGraph equivalent |
|---|---|
| Property graph model (nodes / relationships / properties) | Same — vertex labels / edge labels / properties |
| Core Cypher: `MATCH`/`WHERE`/`RETURN`/`CREATE`/`SET`/`DELETE` | Works as-is (REST `/cypher` endpoint or Java client `CypherManager`), subject to the schema and index rules below |
| Simple aggregations (`count`/`sum`/`min`/`max`/`avg`) | Works as-is |
| Traversal-heavy queries | Gremlin traversals or the [traverser REST APIs](/docs/clients/restful-api/traverser/) (k-out, shortest path, personalrank, ...) |
{.wide}

## Habits you need to change

| In Neo4j | In HugeGraph |
|---|---|
| `CREATE INDEX` / `CREATE CONSTRAINT` | Create property indexes through the [IndexLabel REST API](/docs/clients/restful-api/indexlabel/); uniqueness constraints map to `UNIQUE` IndexLabels; node keys map to non-nullable keys plus a composite `UNIQUE` index; property existence constraints map to non-nullable keys on [VertexLabels](/docs/clients/restful-api/vertexlabel/) or [EdgeLabels](/docs/clients/restful-api/edgelabel/). Note that `primary_keys` defines vertex identity, not a uniqueness constraint — a duplicate `CREATE` overwrites the existing vertex instead of failing |
| Implicit schema (add properties freely) | **Strong schema**: define VertexLabel / EdgeLabel / PropertyKey before writing data |
| Property predicates in `WHERE` need no index | The starting vertex lookup in `WHERE` needs a covering index unless it is an equality on every primary key of the label. Use `RANGE` for `>` / `<` comparisons. Without a covering index the request returns HTTP 200 with `status.code` 400 and a "not indexed" error |
| Parameterized queries `$param` | Send parameterized requests through the **HTTP JSON API** (up to 16 top-level parameters; missing parameters cause errors). The current Java `CypherManager` exposes string queries only, with no parameter Map overload |
| `CALL dbms.*` / `CALL algo.*` procedures | Equivalent capabilities are in the [traverser](/docs/clients/restful-api/traverser/), [task](/docs/clients/restful-api/task/), and other REST APIs |
| Driver: Neo4j Bolt driver | [hugegraph-client](/docs/clients/client/hugegraph-client/) (`CypherManager`) or any HTTP client |
| Transaction boundaries inside a Cypher statement | One statement per request; graph-to-graph migration uses [Apache SeaTunnel 3.0.0](https://seatunnel.apache.org/download/) (preferred, see below), file-based bulk loads use the [HugeGraph Loader](/docs/quickstart/toolchain/hugegraph-loader/) |
{.wide .expand}

On `PRIMARY_KEY` labels, a `UNIQUE` index cannot include all primary-key fields
(the server rejects it). To keep duplicate-rejection behavior, use a
`CUSTOMIZE_STRING` label keyed on the Neo4j node id and add a `UNIQUE` index on the
business key.

## Suggested migration path

1. **Inventory your queries**: Review your application's Cypher queries against the
   [Cypher Compatibility Notes](/docs/language/cypher-compatibility/) and
   [Limitations](/docs/language/hugegraph-cypher/#limitations) to classify them into
   "works as-is", "rewrite as Gremlin", or "switch to a REST API".
1. **Create the schema first**: define VertexLabel / EdgeLabel / PropertyKey
   and indexes through the schema API — HugeGraph requires the schema to
   exist before data is written.
1. **Import data**: Use [Apache SeaTunnel](https://seatunnel.apache.org/download/) Neo4j Source and HugeGraph Sink for direct migration,
   without intermediate files. REST suits small datasets; [HugeGraph Loader](https://github.com/apache/hugegraph-toolchain/tree/master/hugegraph-loader)
   supports file-based bulk imports. See the [SeaTunnel Sink guide](/docs/quickstart/toolchain/import/hugegraph-seatunnel-connector/) for setup and examples.
   Load vertices before edges and test with representative data before cutover.
1. **Switch incrementally**: Keep supported Cypher queries and rewrite unsupported constructs as Gremlin; see the
   [equivalents table](/docs/language/hugegraph-cypher/#gremlin-equivalents).
{.steps}

> [!DETAILS]- SeaTunnel 3.0.0 connector capabilities and ID mapping
> The [connector documentation](https://seatunnel.apache.org/docs/3.0.0/introduction/about/) describes these capabilities;
> check behavior against your installed SeaTunnel version:
> - [Neo4j Source](https://seatunnel.apache.org/docs/3.0.0/connectors/source/Neo4j/) reads Cypher results with explicit field schemas and supports multi-table reads via `tables_configs`.
> - [HugeGraph Sink](https://seatunnel.apache.org/docs/3.0.0/connectors/sink/HugeGraph/) supports multiple mappings. Use `mappings` for vertices and edges
>   and follow the connector's schema creation rules. SeaTunnel 3.0.0 defaults to `batch_failure_fallback=true` and `max_insert_errors=500`.
>   To fail fast during migration, explicitly set `batch_failure_fallback=false` and `max_insert_errors=0`. If you allow skipped rows, capture and
>   reconcile them and compare counts before cutover.
> - [HugeGraph Source](https://seatunnel.apache.org/docs/3.0.0/connectors/source/HugeGraph/) supports schema discovery and parallel reads across labels for export and migration.
>
> Map Neo4j properties to HugeGraph PropertyKeys and choose a vertex ID strategy before importing. The Sink requires `idFields` for every strategy except `AUTOMATIC`, and edge mappings need separate `sourceConfig.idFields` and `targetConfig.idFields`; the Neo4j query must return the ID fields:
> - `idStrategy = "PRIMARY_KEY"`: Put the Neo4j business key in `idFields` and use those key fields for edge endpoints.
> - `idStrategy = "CUSTOMIZE_STRING"`: This alone does not retain the Neo4j node ID. Return the ID as a separate column, such as `AS node_id`, declare the matching field in Source `schema.fields`, set vertex `idFields` to it, and map the edge endpoint fields in `sourceConfig.idFields` and `targetConfig.idFields`.
>
> Labels created in step 2 must use the same strategy; automatic creation does not convert `PRIMARY_KEY` to `CUSTOMIZE_STRING`. Sink `mappings` can create missing PropertyKeys, VertexLabels, and EdgeLabels, but not IndexLabels, so create indexes separately.

> [!IMPORTANT]
> Auto-created EdgeLabels default to `SINGLE`, collapsing parallel relationships into one edge. To preserve them, set `frequency = "MULTIPLE"`
> and configure stable discriminator fields as `sortKeys` in the edge mapping.

## Limitations at a glance

- **Statements and parameters**: Multi-statement scripts and `CALL` procedures are not supported; parameter binding supports up to 16 top-level parameters
  (pass a nested Map for additional properties).
- **Unverified syntax**: Advanced openCypher constructs not covered in the compatibility matrix are unverified and may fail during query validation; established limitations are listed above.
- **Fallback path**: Unsupported query constructs can typically be rewritten as Gremlin
  traversals — see the
  [equivalents table](/docs/language/hugegraph-cypher/#gremlin-equivalents);
  schema DDL and procedures map to REST APIs instead.
