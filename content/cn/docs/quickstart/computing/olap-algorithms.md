---
title: "OLAP 算法目录"
linkTitle: "OLAP 算法目录"
weight: 3
description: "Vermeer 与 HugeGraph Computer 内置图算法总览、图假设、关键参数、回写类型与 1.8.0 变更提示。"
---

本页汇总 **Vermeer** 与 **HugeGraph Computer** 源码中注册的内置 OLAP 图算法，供选型、参数配置与 HugeGraph 回写类型校验使用。

> [!WARNING]
> **1.8.0 输出属性类型变更**：回写 HugeGraph 前请先确认目标图中的结果属性键类型。
> - **`triangle_count`**：1.8.0 起输出类型由 `INT` 改为 **`LONG`**。
> - **`cycle_detection`（`boolean` 模式）**：1.8.0 起输出类型由 `TEXT` 改为 **`INT`**；其他模式（`all`、`limit`）仍为 **`TEXT`**。
> - 详见 [Computer 与 Vermeer 升级指南](/cn/docs/quickstart/computing/olap-upgrade/)。

## 1. Vermeer 内置算法（`vermeer/algorithms/`）

| 分类 | 算法名（源码文件） | 说明 / 关键约束 |
| --- | --- | --- |
| **中心性** | `pagerank`（`pagerank.go`） | 全局节点重要性排序 |
| **中心性** | `personalized_pagerank`（`personalized_pagerank.go`） | 围绕源顶点的个性化 PageRank |
| **中心性** | `degree`（`degree.go`） | 顶点度统计 |
| **中心性** | `betweenness_centrality`（`betweenness_centrality.go`） | 介数中心性（无权图语义） |
| **中心性** | `closeness_centrality`（`closeness_centrality.go`） | 接近中心性 |
| **社区与结构** | `louvain`（`louvain.go`） | 社区发现（无权） |
| **社区与结构** | `louvain_weighted`（`louvain_weighted.go`） | 带权重社区发现 |
| **社区与结构** | `lpa`（`lpa.go`） | 标签传播社区发现 |
| **社区与结构** | `slpa`（`slpa.go`） | 重叠社区发现（Speaker-Listener LPA） |
| **社区与结构** | `wcc`（`wcc.go`） | 弱连通分量 |
| **社区与结构** | `scc`（`scc.go`） | 强连通分量 |
| **社区与结构** | `kcore`（`kcore.go`） | K-Core 核心子图分解 |
| **社区与结构** | `triangle_count`（`triangle_count.go`） | 三角形计数（无向图；1.8.0 回写类型为 **`LONG`**） |
| **社区与结构** | `clustering_coefficient`（源码：`clustering_coeffcient.go`） | 聚类系数（请求使用注册名 `clustering_coefficient`） |
| **社区与结构** | `jaccard`（`jaccard.go`） | 节点 Jaccard 相似度 |
| **路径与环** | `sssp`（`sssp.go`） | 单源最短路径 |
| **路径与环** | `kout`（`kout.go`） | K 跳邻居遍历 |
| **路径与环** | `depth`（`depth.go`） | 顶点深度计算 |
| **路径与环** | `cycle_detection`（`cycle_detection.go`） | 环检测（支持 `boolean` / `all` / `limit`；1.8.0 `boolean` 为 **`INT`**，其余 **`TEXT`**） |
{.wide .expand}

> [!NOTE]
> Vermeer 引擎实际注册的算法数量多于部分旧版 Hubble 表单暴露的数量；通过 API 直接提交任务时请以当前集群 `vermeer` 版本的 `/api/v1/tasks/create` 为准。

## 2. HugeGraph Computer 内置算法（`computer/computer-algorithm/`）

| 分类 | 内置算法 |
| --- | --- |
| **中心性（`centrality`）** | PageRank、Betweenness Centrality、Closeness Centrality、Degree Centrality |
| **社区与结构（`community`）** | Clustering Coefficient、K-core、LPA、Triangle Count、WCC |
| **路径（`path`）** | 环检测（Cycle Detection）、带过滤环检测、单源最短路径（SSSP） |
| **采样（`sampling`）** | Random Walk |
{.wide}

## 相关文档

- [Vermeer 快速入门](/cn/docs/quickstart/computing/hugegraph-vermeer/)
- [Vermeer REST API 参考](/cn/docs/clients/restful-api/vermeer/)
- [Computer 快速入门](/cn/docs/quickstart/computing/hugegraph-computer/)
- [Computer 与 Vermeer 升级指南](/cn/docs/quickstart/computing/olap-upgrade/)
