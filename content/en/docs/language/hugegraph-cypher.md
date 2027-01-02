---
title: "HugeGraph Cypher"
linkTitle: "Cypher Query Language"
weight: 2
---

## Overview

HugeGraph supports [Cypher](https://opencypher.org/), the declarative graph query language originally created by Neo4j and standardized as
[openCypher](https://github.com/opencypher/openCypher). While Gremlin is an imperative traversal language, Cypher lets you describe the graph pattern you want
(`MATCH`, `WHERE`, `RETURN`) and lets the engine decide how to execute it.

HugeGraph supports the [openCypher 9](https://opencypher.org/) syntax subset, parsing declarative pattern queries directly and bridging them
seamlessly to the underlying TinkerPop graph traversal engine. For complete coverage and boundaries, see [Cypher Compatibility](/docs/language/cypher-compatibility/).

## When to use Cypher vs Gremlin

| Use Cypher when | Use Gremlin when |
|---|---|
| You are migrating from Neo4j or already know Cypher | You need the full HugeGraph feature surface |
| You want declarative pattern matching (`MATCH (a)-[:KNOWS]->(b)`) | You need fine-grained traversal control, custom steps, or lambdas |
| Your queries are read-mostly patterns and projections | You need graph algorithms, OLAP, or features Cypher does not expose |
{.wide}

For anything Cypher cannot express, the equivalent [Gremlin query](/docs/language/hugegraph-gremlin/) always works — examples below show both.

## Calling the Cypher API

Cypher statements are submitted to the HugeGraph Server through the REST endpoint:

```http
GET  /graphspaces/{graphspace}/graphs/{graph}/cypher?cypher={statement}
POST /graphspaces/{graphspace}/graphs/{graph}/cypher
```

When authentication is enabled, Cypher requests require an `Authorization` header, supporting `Basic` (standard RFC 4648 Base64, e.g. `curl -u`)
or `Bearer <token>` (requests without credentials return `401`). Follow the [authentication guide](/docs/config/config-authentication/) to configure both
**REST and Gremlin** authentication. `bin/enable-auth.sh` skips changes if `conf-bak` already exists and configures only the default graph; configure
additional authentication graphs manually.
REST authentication alone does not protect the Gremlin endpoint that executes Cypher, and the mixed mode with REST authentication disabled and
Gremlin authentication enabled is unsupported. When authentication is disabled, no `Authorization` header is required.
After enabling authentication, verify both the Cypher endpoint and the direct `/gremlin` endpoint: unauthenticated requests should return `401`,
and requests with authorized credentials should succeed.
See the [Cypher REST API reference](/docs/clients/restful-api/cypher/) for the full request and response format.

Example (GET does not support a parameter map; use JSON POST for parameterized queries):

```bash {tab="Parameterized POST"}
curl -X POST \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"cypher":"MATCH (n:person) WHERE n.name = $name RETURN n.name LIMIT 10","parameters":{"name":"marko"}}' \
  "http://localhost:8080/graphspaces/DEFAULT/graphs/hugegraph/cypher"
```
```bash {tab="GET"}
curl -H "Authorization: Bearer $TOKEN" \
  "http://localhost:8080/graphspaces/DEFAULT/graphs/hugegraph/cypher?cypher=MATCH%20(n:person)%20RETURN%20n.name%20LIMIT%2010"
```

From the Java client, use `CypherManager` (see [hugegraph-client](/docs/clients/client/hugegraph-client/)):

```java
ResultSet resultSet = hugeClient.cypher().execute("MATCH (n:person) RETURN n.name LIMIT 10");
```

## Basic examples

The examples below assume a graph with `person` vertices (`name`, `age`, `city` properties) and `knows` edges.
Before running them, note:
- Property predicates in `WHERE` (such as `WHERE n.age > 30`) require covering indexes (e.g. a `RANGE` index on `person.age`).
- On schemas with non-nullable properties or `PRIMARY_KEY` strategy, create statements must provide required attributes and primary keys;
  create vertices with complete properties separately before creating connecting edges.

### Read — MATCH / WHERE / RETURN

```cypher
// All persons named "marko"
MATCH (n:person) WHERE n.name = 'marko' RETURN n
```

```cypher
// Projection with ordering and limit
MATCH (n:person)
WHERE n.age > 30
RETURN n.name AS name, n.age AS age
ORDER BY age DESC
LIMIT 10
```

```cypher
// Relationship pattern
MATCH (a:person)-[:knows]->(b:person)
WHERE a.name = 'marko'
RETURN b.name AS friend
```

### Create — CREATE

```cypher
// Create a vertex
CREATE (n:person {name: 'alice', age: 32, city: 'beijing'})
```

```cypher
// Create two vertices, then an edge between them (send each statement as its own request)
CREATE (:person {name: 'bob'})
CREATE (:person {name: 'carol'})
MATCH (a:person), (b:person)
WHERE a.name = 'bob' AND b.name = 'carol'
CREATE (a)-[:knows]->(b)
```

### Update — SET / REMOVE

```cypher
MATCH (n:person) WHERE n.name = 'alice'
SET n.age = 33
REMOVE n.city
```

### Delete — DELETE / DETACH DELETE

```cypher
// Delete an edge
MATCH (a:person)-[r:knows]->(b:person)
WHERE a.name = 'bob' AND b.name = 'carol'
DELETE r
```

```cypher
// Delete a vertex and all its edges
MATCH (n:person) WHERE n.name = 'alice'
DETACH DELETE n
```

### Aggregation

```cypher
// Total count
MATCH (n:person) RETURN count(n) AS total
```

```cypher
// Grouped count
MATCH (n:person) RETURN n.city AS city, count(*) AS cnt ORDER BY cnt DESC
```

## Gremlin equivalents

Every Cypher statement is translated to Gremlin internally. When a Cypher feature is unsupported, write the traversal directly:

| Cypher | Gremlin equivalent |
|---|---|
| `MATCH (n:person) WHERE n.name='marko' RETURN n` | `g.V().hasLabel('person').has('name','marko')` |
| `MATCH (a)-[:knows]->(b) RETURN b` | `g.V().out('knows')` |
| `CREATE (n:person {name:'x'})` | `g.addV('person').property('name','x')` |
| `MATCH (n) DETACH DELETE n` | `g.V().drop()` |
| `MATCH (n:person) RETURN count(n)` | `g.V().hasLabel('person').count()` |
{.wide}

> [!TIP]
> Use `EXPLAIN MATCH (n:person) RETURN n` to inspect the underlying Gremlin traversal in the response `translation` field. `PROFILE` is not supported.

<a id="known-limitations"></a>
## Limitations {#limitations}

- **Parameterized query rules**: Send bindings in a JSON POST body (`{"cypher": "...", "parameters": {...}}`), with at most 16 top-level parameters;
  group additional properties into a Map and reference fields explicitly. Values are bound, not concatenated into the query. GET does not support a
  parameter map; do not send `?parameters=...`. An omitted `parameters` field means an empty map, but the field itself cannot be `null`, an array,
  or a scalar; HTTP request validation rejects these. Individual parameter values can be `null`. Undeclared `$param` references fail before execution.
- **Simple `CASE` expressions**: The built-in translator does not support `CASE expression WHEN ...` and returns an `ExecutionError` mentioning
  `TraversalOptionParent$Pick`. Use a searched expression such as `CASE WHEN a.k = 5 THEN 'five' ELSE 'other' END`.
- **Partial clause coverage**: Certain advanced openCypher constructs (such as map projections and complex functions) are currently unsupported and fail during
  parsing and validation.
- **No `CALL` procedures**: Graph algorithms (shortest path, k-out, personalrank, etc.) are available via the
  [traverser REST APIs](/docs/clients/restful-api/traverser/) or Gremlin instead of Cypher `CALL` procedures.
- **Single statement per request**: Multi-statement scripts are not supported; submit one statement per call.

> [!NOTE]
> **Error responses**
>
> - Query submission or execution failures within the Cypher client return **HTTP `200` with `status.code = 400`**. Check `status.code` in the body;
>   HTTP status alone is insufficient. Structured details appear in `status.attributes.errors` with `code`, `message`, and `hint`;
>   `attributes` may be empty when no metadata is mapped.
> - Request validation, authentication, and other HTTP-layer errors are separate and do not necessarily return `status.attributes.errors`.

The Gremlin equivalent is the recommended fallback for unsupported features.

## Further reading

- [Cypher REST API reference](/docs/clients/restful-api/cypher/)
- [Cypher compatibility notes](/docs/language/cypher-compatibility/)
- [Gremlin Query Language](/docs/language/hugegraph-gremlin/)
- [openCypher specification](https://opencypher.org/)
