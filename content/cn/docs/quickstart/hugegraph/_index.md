---
title: "HugeGraph (OLTP)"
linkTitle: "HugeGraph (OLTP)"
weight: 1
---

本目录包含 HugeGraph Server 单机快速上手，以及分布式部署所需的 PD 和 Store 入门文档。

[DeepWiki 项目概览](https://deepwiki.com/apache/hugegraph)；涉及安装、配置和运行行为时，请以对应版本的 HugeGraph 文档及代码为准。

- **单机快速上手**：从 [Server 单机快速上手](/cn/docs/quickstart/hugegraph/hugegraph-server/) 开始（区分已发布的 `1.7.0` 下载包与 `master` 源码构建）。
- **分布式部署（PD → Store → Server）**：先部署 [PD](/cn/docs/quickstart/hugegraph/hugegraph-pd/) 与 [HStore](/cn/docs/quickstart/hugegraph/hugegraph-hstore/)，再接入 Server。
- **Kubernetes / Helm**：使用 [Helm 安装指南](/cn/docs/quickstart/hugegraph/hugegraph-helm/)；如需启用 GraphRAG，见 [使用 Helm 部署 GraphRAG](/cn/docs/quickstart/hugegraph/hugegraph-helm-rag/)。
- **已有 1.7 数据升级**：升级 HStore 集群前务必先完成 [HStore GraphID 升级与恢复](/cn/docs/guides/hstore-graphid-upgrade/) 检查。

**GitHub 访问：** <i class="fab fa-github"></i> [https://github.com/apache/hugegraph](https://github.com/apache/hugegraph)
