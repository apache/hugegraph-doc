---
title: "HugeGraph Store API 与服务接口"
linkTitle: "Store API"
weight: 3
description: "HugeGraph Store 节点对外暴露的 HTTP 探针、分区/Raft 运维、监控指标接口与核心 gRPC 服务定义。"
---

HugeGraph Store（`hg-store-node`）是分布式集群的数据存储面，一方面通过 **gRPC** 承接 Server 的图读写、扫描与状态交互，另一方面通过 **HTTP REST**（默认端口 `8520`）提供健康探针、分区/Raft 查询、监控指标与内部维护接口。

> [!WARNING]
> **网络访问控制**：Store HTTP 端口**不包含内置管理员鉴权**（例如 `/v1/arthasstart` 已默认返回 `403` 禁用）。请勿将 Store 的 HTTP、gRPC 或 Raft 端口暴露到公网或非受信网络，仅允许集群内部节点与受控运维入口访问。

```text
  ╭────────────────────────────────────────────────────────────────────╮
  │              Server / PD / Prometheus / K8s Probes                 │
  ╰───────────────────────────────┬────────────────────────────────────╯
                                  │
        ┌─────────────────────────┴──────────────────────────┐
        ▼                                                    ▼
  ╭─────────────────────────────╮              ╭──────────────────────────────╮
  │    gRPC (Data Plane)        │              │    HTTP REST (:8520)         │
  │  • HgStoreSession           │              │  • /v1/health, /v1/ready     │
  │  • GraphStore               │              │  • /v1/partitions, /raft/*   │
  │  • QueryService             │              │  • /metrics/*                │
  │  • HgStoreState / Stream    │              │  • /-/state, /-/lifecycle    │
  │  • Healthy                  │              │  • /-/scan, /-/cleaner       │
  ╰─────────────────────────────╯              ╰──────────────────────────────╯
```

## 1. 健康探针与节点状态

| 方法与路径 | 说明 |
| --- | --- |
| `GET /v1/health` | 存活检查（返回纯文本空响应，HTTP `200`） |
| `GET /v1/ready` | 就绪检查；仅当进程处于 `STARTED`、节点未处于 `STOPPING` 且引擎就绪时返回 HTTP `200`，否则返回 `503` |
| `GET /-/echo?name=World` | 简单连通性检测 |
| `GET /-/state` | 查看当前节点运行状态（`STARTING` / `ONLINE` / `STOPPING`） |
| `PUT /-/state?name=<state>` | 修改节点状态（支持 `starting`、`online`、`stopping`） |
| `GET /-/lifecycle` | 查看进程生命周期状态 |
| `GET /-/scan` | 查看当前流式扫描状态（`ScanState` JSON） |
| `GET /-/cleaner` | 触发后台 TTL 清理任务 |
{.wide .expand}

## 2. 分区与 Raft 运维接口

| 方法与路径 | 说明 |
| --- | --- |
| `GET /v1/partitions` | 查询本节点所有 Raft 分区组、角色、Leader、提交位点及指标；支持 `?flags=accurate` 开启精确统计 |
| `GET /v1/partition/{id}` | 查询单个分区的 Raft 状态与指标；不存在时返回 `404` |
| `GET /v1/partition/dump/{id}` | 将指定分区原始 Key 信息打印到 Store 日志（仅用于排障，高负载慎用） |
| `GET /v1/partition/clean/{id}` | 清理指定分区的本地数据（**高危操作**，无鉴权，严禁在生产误触） |
| `POST /v1/compat?id={id}` | 提交指定分区的阻塞式 RocksDB Compaction 任务 |
| `POST /raft/options` | 按 JSON 请求体 `{"id": <partitionId>}` 读取对应 Raft 节点的 `RpcOptions` |
| `GET /v1/arthasstart` | 已禁用，固定返回 HTTP `403`（如需使用 Arthas，请在宿主机本地执行 `bin/arthas.sh`） |
{.wide .expand}

> [!NOTE]
> `FixGraphIdController`（`/fix/...`）与 `HgTestController`（`/test/...`）仅用于内部修复与测试调试。涉及 1.7 → 1.8 GraphID 兼容检查或迁移时，请遵循 [HStore GraphID 升级与恢复](/cn/docs/guides/hstore-graphid-upgrade/) 的离线流程，不要手工调用 `/fix/` 写接口。

## 3. 监控指标接口

| 方法与路径 | 说明 |
| --- | --- |
| `GET /metrics/system` | CPU、内存等系统指标 |
| `GET /metrics/drive` | 磁盘与存储容量指标 |
| `GET /metrics/raft/summary` | 轻量级 Raft 汇总计数（`groups` 与 `enabled_groups`），适合监控采集 |
| `GET /metrics/raft` | 各 Raft 组的完整 `NodeMetrics`（含计时器与直方图，响应体较大） |
{.wide .expand}

## 4. 核心 gRPC 服务

Proto 定义位于 `hugegraph-store/hg-store-grpc/src/main/`（`proto/` 与 `dev/` 目录）：

| 服务 | Proto 文件 | 核心职责 |
| --- | --- | --- |
| `HgStoreSession` | `proto/store_session.proto` | 图数据读写与事务/批处理会话接口 |
| `GraphStore` | `proto/graphpb.proto` | 图存储底层操作协议 |
| `QueryService` | `proto/query.proto` | 分布式查询与扫描下推 |
| `HgStoreState` | `proto/store_state.proto` | 节点与分区状态交互 |
| `HgStoreStream` | `dev/.../stream/store_stream.proto` | 面向大结果集的流式扫描接口 |
| `Healthy` | `proto/healthy.proto` | gRPC 健康检查 |
{.wide .expand}

## 相关文档

- [HStore 快速上手](/cn/docs/quickstart/hugegraph/hugegraph-hstore/)：集群启动与注册校验
- [PD API 与客户端](/cn/docs/clients/pd-api/)：控制面 gRPC、元数据模型与安全下线语义
- [Server API 参考](/cn/docs/clients/restful-api/)：面向业务调用的图读写与 Schema REST 接口
- [Vermeer API 参考](/cn/docs/clients/restful-api/vermeer/)：图计算 Master REST 接口
