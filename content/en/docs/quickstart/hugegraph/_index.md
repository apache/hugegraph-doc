---
title: "HugeGraph (OLTP)"
linkTitle: "HugeGraph (OLTP)"
weight: 1
---

This section covers the HugeGraph Server standalone quick start and the PD and Store guides needed for distributed deployments.

See the [DeepWiki project overview](https://deepwiki.com/apache/hugegraph) . For installation, configuration, and runtime behavior, use the documentation and
code for the relevant HugeGraph version.

- **Standalone**: Start with the [Server quick start](/docs/quickstart/hugegraph/hugegraph-server/) , which distinguishes the released `1.7.0` packages from
  builds of `master`.
- **Distributed deployment (PD → Store → Server)**: Deploy [PD](/docs/quickstart/hugegraph/hugegraph-pd/) and
  [HStore](/docs/quickstart/hugegraph/hugegraph-hstore/) , then connect Server.
- **Kubernetes / Helm**: Use the [Helm installation guide](/docs/quickstart/hugegraph/hugegraph-helm/) . To enable GraphRAG, see
  [GraphRAG with Helm](/docs/quickstart/hugegraph/hugegraph-helm-rag/) .
- **Existing 1.7 data**: Complete the [HStore GraphID upgrade and recovery](/docs/guides/hstore-graphid-upgrade/) checks before upgrading an HStore cluster.

**GitHub Access:** <i class="fab fa-github"></i> [https://github.com/apache/hugegraph](https://github.com/apache/hugegraph)
