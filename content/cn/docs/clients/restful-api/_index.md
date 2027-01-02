---
title: "HugeGraph Server REST API"
linkTitle: "Server API"
weight: 1
search_keywords: [HugeGraph REST API, RESTful API, OpenAPI]
search_boost: 1.7
---

> 本目录介绍当前 master 的 REST API。历史版本用法请切换到对应的多版本文档： {{< version-doc-link version="1.7" path="docs/clients/restful-api/" label="HugeGraph 1.7 RESTful API" />}} 或
> {{< version-doc-link version="1.5" path="docs/clients/restful-api/" label="HugeGraph 1.5 RESTful API" />}}。
>
> 默认图空间名是 `DEFAULT`。

HugeGraph 提供了完备的 RESTful HTTP API，涵盖 Schema 管理、图数据读写、图实例与图空间运维、认证鉴权及分析计算。默认图空间名为 `DEFAULT`。

Server 启动后，可直接访问 `http://localhost:8080/swagger-ui/index.html` 在线查看 OpenAPI 交互文档与调试接口（参见 [Swagger UI 使用示例](/cn/docs/quickstart/hugegraph/hugegraph-server#swaggerui-example)）。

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
