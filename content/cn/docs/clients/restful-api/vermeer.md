---
title: "Vermeer REST API 参考"
linkTitle: "Vermeer API"
weight: 4
description: "Vermeer Master 对外暴露的 REST 路由总览：无需鉴权端点、任务/图/Worker 常规接口与 /admin 运维接口。"
---

本页汇总 Vermeer Master 路由表（`vermeer/apps/master/services/router.go`）中的所有 REST 接口。除特别注明外，所有接口均同时注册为**无前缀兼容路径**与 **`/api/v1` 前缀路径**。

> [!WARNING]
> **路径变更提示**：原任务集合路径 `POST` 已返回 HTTP `405`，创建任务请使用 **`/api/v1/tasks/create`**（见 [1.8.0 Release Notes](/cn/docs/changelog/hugegraph-1.8.0-release-notes/)）。

```text
  ╭────────────────────────────────────────────────────────────────────╮
  │                 Client / Hubble / Python SDK                       │
  ╰────────────────────┬───────────────────────────────────────────────╯
                       │
                       ├─ 无鉴权端点 ───────────► /healthcheck, /login, / (UI)
                       ├─ 常规接口 (authFilters) ► /api/v1/tasks/*, /graphs/*, /workers/*
                       └─ 管理接口 (/admin) ────► /api/v1/admin/* (需要管理员 Token)
```

## 1. 无鉴权端点

| 路径 | 说明 |
| --- | --- |
| `/healthcheck` | Master 存活探测 |
| `/login` | 登录换取 Token |
| `/` | Master Web UI |

## 2. 常规接口（启用鉴权时受 `authFilters` 保护）

### 任务接口（`/api/v1/tasks` & `/api/v1/task`）

| 路径 | 用途 |
| --- | --- |
| `/api/v1/tasks` | 查询任务列表 |
| `/api/v1/tasks/create` | 异步创建图加载或图计算任务 |
| `/api/v1/tasks/create/batch` | 批量创建任务 |
| `/api/v1/tasks/create/sync` | 同步创建任务并等待结果 |
| `/api/v1/tasks/oltp` | 执行 OLTP 辅助任务 |
| `/api/v1/tasks/value/:task_id` | 查询指定计算任务的结果值 |
| `/api/v1/tasks/start_sequence` | 查询/控制任务启动序列 |
| `/api/v1/task/:task_id` | 查询单个任务详情与状态 |
| `/api/v1/task/cancel/:task_id` | 取消指定任务 |
{.wide .expand}

### 图与节点接口（`/api/v1/graphs`、`/workers`、`/master`）

| 路径 | 用途 |
| --- | --- |
| `/api/v1/graphs` | 列出当前作用域可见的图 |
| `/api/v1/graphs/create` | 创建图 |
| `/api/v1/graphs/:graph_name` | 查看或管理指定图 |
| `/api/v1/graphs/:graph_name/edges` | 查询边数据 |
| `/api/v1/graphs/:graph_name/vertices` | 查询顶点数据 |
| `/api/v1/workers` | 查询 Worker 列表 |
| `/api/v1/workers/availability` | 查询 Worker 可用性与就绪诊断 |
| `/api/v1/master` | 查询 Master 运行信息 |
{.wide .expand}

> [!NOTE]
> 在旧版 `1.7.0` 中，`/workers` 与 `/master` 未传入鉴权过滤器，即使启用 Token 鉴权也可无 Token 访问；升级至当前主线（`1.8` 基线）后统一纳入 `authFilters` 保护，请按实际集群版本核对访问控制策略。

## 3. 管理员接口（`/api/v1/admin/*`，需要管理员 Token）

启用 `auth=token` 时，以下接口须携带管理员凭证（`Authorization: Bearer <admin-token>`）。

| 路径 | 用途 |
| --- | --- |
| `/api/v1/admin/cluster` | 只读集群健康与遥测快照（`schema_version: 1`） |
| `/api/v1/admin/graphs/:space_name` | 列出指定 GraphSpace 下的图 |
| `/api/v1/admin/graphs/:space_name/create` | 在指定 GraphSpace 创建图 |
| `/api/v1/admin/graphs/:space_name/:graph_name` | 管理指定 GraphSpace 下的图 |
| `/api/v1/admin/graphs/:space_name/:graph_name/edges` | 管理端读取边 |
| `/api/v1/admin/graphs/:space_name/:graph_name/vertices` | 管理端读取顶点 |
| `/api/v1/admin/graphs/:space_name/:graph_name/save` | 持久化保存图 |
| `/api/v1/admin/graphs/:space_name/:graph_name/read` | 读取已保存图 |
| `/api/v1/admin/workers` | 管理端 Worker 列表 |
| `/api/v1/admin/workers/alloc/:worker_group` | 将 WorkerGroup 分配至集群 |
| `/api/v1/admin/workers/alloc/:worker_group/:space_name` | 将 WorkerGroup 分配至指定 GraphSpace |
| `/api/v1/admin/workers/alloc/:worker_group/:space_name/:graph_name` | 将 WorkerGroup 分配至指定图 |
| `/api/v1/admin/workers/group/:worker_group/:worker_name` | 调整指定 Worker 所属组 |
| `/api/v1/admin/scheduler/dispatch/pause` | 暂停调度派发 |
| `/api/v1/admin/scheduler/dispatch/resume` | 恢复调度派发 |
| `/api/v1/admin/threshold/memory` | 查看或调整内存阈值 |
{.wide .expand}

## 相关文档

- [Vermeer 快速入门](/cn/docs/quickstart/computing/hugegraph-vermeer/)
- [Vermeer 运维与安全](/cn/docs/quickstart/computing/vermeer-operations/)
- [OLAP 算法目录](/cn/docs/quickstart/computing/olap-algorithms/)
- [Vermeer Python 客户端](/cn/docs/quickstart/hugegraph-ai/vermeer-python-client/)
