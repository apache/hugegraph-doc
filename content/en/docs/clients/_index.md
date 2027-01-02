---
title: "Clients and APIs"
description: "Connect to and operate HugeGraph with the RESTful API, multi-language client SDKs, and Gremlin Console."
linkTitle: "Clients and APIs"
weight: 5
search_keywords: [HugeGraph clients, RESTful API, Java client, client SDKs, Gremlin Console]
search_boost: 1.5
no_list: true
---

HugeGraph provides multiple tiers of access, including standardized RESTful APIs, multi-language client SDKs, and an interactive command-line console.
The current Server REST API identifies graph resources with both a graph space and a graph name. Refer to each API page and the Server OpenAPI page for exact paths.

## Section Guide

- [Server API](/docs/clients/restful-api/)

  Comprehensive HTTP REST API specifications covering GraphSpace management, schema DDL, vertex and edge CRUD, background tasks, metrics, and more.
- [PD API](/docs/clients/pd-api/)

  Discover PD gRPC services, metadata, and Store retirement behavior.
- [Store API](/docs/clients/store-api/)

  Explore Store health probes, operations, metrics, and gRPC services.
- [Vermeer API](/docs/clients/restful-api/vermeer/)

  Browse Vermeer task, graph, Worker, and administrator routes.
- [Client/SDK](/docs/clients/client/)

  Official client SDKs for Java, Python, and Go to manage schemas, read and write graph data, run Gremlin traversals, and call advanced graph algorithms.
- [Gremlin Console](/docs/clients/gremlin-console/)

  Interactive TinkerPop shell for offline graph manipulation, connecting to Server over WebSocket, and debugging traversals.
{.cards}
