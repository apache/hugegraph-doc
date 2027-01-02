---
title: "Quick Start"
linkTitle: "Quick Start"
weight: 3
no_list: true
description: "Start HugeGraph with Docker or Helm All-in-One in minutes, run a Gremlin or Cypher query, and choose your next component."
---

With **Kubernetes**, start with **Helm single-node All-in-One** for the full stack. Without Kubernetes, run Apache HugeGraph locally with **Docker Compose / Docker** in **three minutes**.

## 1. Start HugeGraph

Without Kubernetes, prefer **Docker Compose (Server + Hubble)** so you get the visual workbench out of the box:

```bash {tab="Docker Compose (Server + Hubble)"}
# Starts Server (8080) + Hubble workbench (http://127.0.0.1:8088)
# Note: Vermeer is not bundled in this Compose file yet; see Helm All-in-One below to launch it together
curl -fsSLO https://raw.githubusercontent.com/apache/hugegraph/master/docker/docker-compose.yml
mkdir -p conf/hubble
curl -fsSL https://raw.githubusercontent.com/apache/hugegraph/master/docker/conf/hubble/standalone.properties -o conf/hubble/standalone.properties
sed 's/"8080:8080"/"127.0.0.1:8080:8080"/' docker-compose.yml > docker-compose.local.yml
docker compose -f docker-compose.local.yml up -d --wait
```
```bash {tab="Docker (Server only)"}
# No visual UI; this example uses the current image
docker run -d --name hugegraph-server \
  -p 127.0.0.1:8080:8080 \
  -e PRELOAD=true \
  hugegraph/hugegraph:latest
```

> The local Compose copy binds Server to localhost. Review network exposure before changing the port binding.
>
> For multi-node HStore topologies and auth setup, see the [Docker Compose guide](/docs/guides/hugegraph-docker-cluster/).

### Optional: Helm minimal All-in-One (K8s)

With Kubernetes available, one command brings up the full **1 PD + 1 Store + 1 Server + Hubble + Vermeer** stack:

```bash
CHART=oci://ghcr.io/hugegraph/hugegraph-helm
helm pull "$CHART" --devel --untar
helm install hugegraph ./hugegraph-helm -n hugegraph \
  -f ./hugegraph-helm/values-single.yaml \
  --set vermeer.enabled=true \
  --create-namespace --wait --timeout 10m
```

To switch to a **3+3+3 distributed cluster**, replace `-f ./hugegraph-helm/values-single.yaml` with `-f ./hugegraph-helm/values-cluster.yaml` (or tune replica counts for 1+3+3, and optionally layer `-f ./hugegraph-helm/values-rag.yaml` for GraphRAG). See [Kubernetes / Helm](/docs/quickstart/hugegraph/hugegraph-helm/) for full options, SeaTunnel, and `values-strict.yaml`.

## 2. Wait and check readiness

The following readiness and query examples target the Docker setup on current master. For Helm, first forward the Server service with `kubectl -n hugegraph
port-forward svc/hugegraph-server 8080:8080`. Helm enables authentication by default; obtain the generated admin password as described in the [Helm
guide](/docs/quickstart/hugegraph/hugegraph-helm/#4-authentication-and-secrets) and add `-u admin:<password>` to authenticated requests. The examples below
target current master; for 1.7.0 use the {{< version-doc-link version="1.7" path="docs/" label="1.7 documentation" />}}.

After about 15–30 seconds, check the version endpoint:

```bash
curl -fsS http://127.0.0.1:8080/versions
```

A JSON version response indicates that Server is ready.

## 3. Run your first graph query

For an authenticated Server, supply the appropriate authorization header; see the [authentication guide](/docs/config/config-authentication/).

```bash {tab="Cypher"}
curl -fsS -X POST http://127.0.0.1:8080/graphspaces/DEFAULT/graphs/hugegraph/cypher \
  -H "Content-Type: application/json" \
  -d '{"cypher":"MATCH (n) RETURN n LIMIT 5"}'
```
```bash {tab="Gremlin"}
curl -fsS -X POST http://127.0.0.1:8080/gremlin \
  -H "Content-Type: application/json" \
  -d '{"gremlin":"g.V().limit(5).valueMap(true)","aliases":{"graph":"DEFAULT-hugegraph","g":"__g_DEFAULT-hugegraph"}}'
```

## Choose your next step

- [First graph query example](/docs/language/hugegraph-example/) — Build a schema and a graph of people, then compare Gremlin 3.8 and Cypher
- [HugeGraph-Hubble](/docs/quickstart/toolchain/hugegraph-hubble/) — Manage and query graphs in a visual workbench
- [Kubernetes / Helm deployment](/docs/quickstart/hugegraph/hugegraph-helm/) — Deploy a distributed cluster with Server, PD, Store, and Hubble
- [Graph computing](/docs/quickstart/computing/) — Run PageRank, community detection, and other OLAP algorithms
- [HugeGraph-AI](/docs/quickstart/hugegraph-ai/) — Build graph question answering, ontology, and agent tools
- [SeaTunnel / Loader import](/docs/quickstart/toolchain/import/) — Import data in bulk or migrate graphs with SeaTunnel 3.0+
{.cards}

> Remove the test container with `docker rm -f hugegraph-server`.
