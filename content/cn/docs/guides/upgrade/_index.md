---
title: "升级与迁移"
linkTitle: "升级与迁移"
weight: 2
description: "汇总 HugeGraph 跨版本升级检查、数据安全迁移与兼容性改造指南。"
no_list: true
---

本节集中汇总跨版本升级与兼容性迁移文档（新装用户可跳过，直接查看 [快速上手](/cn/docs/quickstart/) 或 [Helm 部署](/cn/docs/quickstart/hugegraph/hugegraph-helm/)）。

- [HStore GraphID 升级与恢复](/cn/docs/guides/hstore-graphid-upgrade/) — 从 1.7 升级已有 HStore 数据至 1.8 前的离线检查、归属判定、冷备份与恢复流程
- [Gremlin 3.8 迁移指南](/cn/docs/guides/gremlin-migration-3.8/) — TinkerPop 3.5 → 3.8 与 Groovy 2 → 4 语法及客户端兼容调整
- [共享基础模块迁移（`hugegraph-struct`）](/cn/docs/guides/shared-foundation-migration/) — 1.8.0 Java 模块拆分、SPI 与异常类变更指引
- [Computer 与 Vermeer 升级指南](/cn/docs/quickstart/computing/olap-upgrade/) — Java 17、Master/Worker 版本对齐、任务接口路径与输出类型变更
{.cards}

> 历史版本发版记录见 [Release Notes](/cn/docs/changelog/)。
