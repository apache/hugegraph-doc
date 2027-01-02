---
title: "HugeGraph Server REST API"
linkTitle: "Server API"
weight: 1
search_keywords: [HugeGraph REST API, RESTful API, OpenAPI]
search_boost: 1.7
description: "HugeGraph RESTful API reference for graph, schema, vertex, and edge operations."
---

> This section documents the REST API on current master. For historical APIs, switch to the versioned {{< version-doc-link version="1.7" path="docs/clients/restful-api/" label="HugeGraph 1.7 RESTful API documentation" />}} or
> {{< version-doc-link version="1.5" path="docs/clients/restful-api/" label="HugeGraph 1.5 RESTful API documentation" />}}.
>
> The default graph space is `DEFAULT`.

HugeGraph provides a comprehensive RESTful HTTP API covering Schema management, graph data read/write,
graph and GraphSpace operations, authentication, and analytical tasks. The default GraphSpace is `DEFAULT`.

After starting Server, open `http://localhost:8080/swagger-ui/index.html` to view the OpenAPI page.
[See the usage example](/docs/quickstart/hugegraph/hugegraph-server#swaggerui-example).

[comment]: <> (- Graph Schema)

[comment]: <> (    - [Schema]&#40;restful-api/schema.md&#41;)

[comment]: <> (    - [PropertyKey]&#40;restful-api/propertykey.md&#41;)

[comment]: <> (    - [VertexLabel]&#40;restful-api/vertexlabel.md&#41;)

[comment]: <> (    - [EdgeLabel]&#40;restful-api/edgelabel.md&#41;)

[comment]: <> (    - [IndexLabel]&#40;restful-api/indexlabel.md&#41;)

[comment]: <> (    - [Rebuild]&#40;restful-api/rebuild.md&#41;)

[comment]: <> (- Graph Vertex & Edge)

[comment]: <> (    - [Vertex]&#40;restful-api/vertex.md&#41;)

[comment]: <> (    - [Edge]&#40;restful-api/edge.md&#41;)

[comment]: <> (- [Traverser]&#40;restful-api/traverser.md&#41;)

[comment]: <> (- [Rank]&#40;restful-api/rank.md&#41;)

[comment]: <> (- [Variable]&#40;restful-api/variable.md&#41;)

[comment]: <> (- [Graphs]&#40;restful-api/graphs.md&#41;)

[comment]: <> (- [Task]&#40;restful-api/task.md&#41;)

[comment]: <> (- [Gremlin]&#40;restful-api/gremlin.md&#41;)

[comment]: <> (- [Cypher]&#40;restful-api/cypher.md&#41;)

[comment]: <> (- [Authentication]&#40;restful-api/auth.md&#41;)

[comment]: <> (- [Metrics]&#40;restful-api/metrics.md&#41;)

[comment]: <> (- [Other]&#40;restful-api/other.md&#41;)
