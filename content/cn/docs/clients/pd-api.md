---
title: "Placement Driver（PD）API 与客户端"
linkTitle: "PD API"
weight: 2
description: "HugeGraph PD 的核心 gRPC 服务、Protocol Buffers 元数据模型（Partition / Shard / Store）及节点下线与转发语义。"
---

HugeGraph PD（Placement Driver）是分布式 HugeGraph 集群的控制面，通过一组 **gRPC 服务** 与 **REST 接口** 对外提供元数据管理、Store 注册、分区调度、心跳监控与服务发现。

- **Proto 定义目录**：`hugegraph-pd/hg-pd-grpc/src/main/proto/`
- **Java Stub 生成目录**：`hugegraph-pd/hg-pd-grpc/src/main/java/org/apache/hugegraph/pd/grpc/`

## 核心 gRPC 服务概览

| 服务 | Proto 文件 | 核心职责 |
| --- | --- | --- |
| **`PDGrpc`** | `pdpb.proto` | 主 PD 服务：Store 注册、分区查询、成员管理与拓扑调度 |
| **`KvServiceGrpc`** | `kv.proto` | 分布式 KV 元数据读写 |
| **`HgPdPulseGrpc`** | `pd_pulse.proto` | Store 节点心跳与健康监测 |
| **`HgPdWatchGrpc`** | `pd_watch.proto` | 分区与 Store 变更通知订阅 |
| **`DiscoveryServiceGrpc`** | `discovery.proto` | 服务注册与发现 |
{.wide .expand}

```text
  ╭────────────────────────────────────────────────────────────────────╮
  │              HugeGraph Server / Store / Admin Tools                │
  ╰────────────────────┬───────────────────────────────────────────────╯
                       │
                       ├─ PDGrpc (pdpb.proto) ──────► 分区路由 / Store 注册 / 成员管理
                       ├─ KvServiceGrpc (kv.proto) ─► 分布式元数据 KV
                       ├─ HgPdPulseGrpc (pulse) ────► Store 心跳与状态上报
                       ├─ HgPdWatchGrpc (watch) ────► 变更监听通知
                       └─ DiscoveryServiceGrpc ─────► 服务发现
```

## Follower 转发与超时边界

- 若 PD Follower 无法建立到 Leader 的转发通道，gRPC 调用返回 `UNAVAILABLE`；建立期间被中断则返回 `CANCELLED`。
- 转发的一元（unary）gRPC 调用采用 **60 秒**超时预算（受更短的调用方 deadline 约束）。
- REST 成员变更接口为转发与同步 Raft 执行共预留 **60 秒**；同一时间只允许一个变更排队等待，更多请求返回现有 JSON 格式的 busy 错误。超时可能发生在请求已下发之后，**重试结果未知的成员变更前请先核查集群状态**。

## 核心元数据模型

| 消息类型 | 关键字段与枚举 |
| --- | --- |
| **`Partition`** | `id`、`graph_name`、`start_key`、`end_key`、`version`、`state`（`PState_None` / `PState_Normal` / `PState_Warn` / `PState_Offline` / `PState_Fault`）、`message` |
| **`Shard`** | `store_id`、`role`（`None` / `Leader` / `Follower` / `Learner`） |
| **`Store`** | `id`、`address`（gRPC）、`raft_address`、`state`、`labels`、`stats`、`last_heartbeat`、`version` |
| **`Graph`** | `graph_name`、`partition_count`、`state`（`PartitionState`，取值同 `Partition`）、`message`、`graph_state`（`GraphState`） |
{.wide .expand}

### Store 状态机与安全下线（`Exiting` → `Tombstone`）

```text
   Up ──(主动排空请求)──► Exiting ──(本地引擎归零且 PD 无引用)──► 可下线确认
                            │
                            └── 心跳租约继续续期，不参与新副本分配
                            └── 若剩余 Store 不足最小副本要求，排空保持阻塞

   Tombstone：永久退役（不可通过管理接口或重新注册恢复为活跃状态）
```

> [!WARNING]
> **删除 Pod 或数据卷前的检查**：切勿仅凭管理状态返回成功或旧心跳超时就删除 Store。必须确认该 Store 最新心跳报告已无本地分区引擎、PD 中无任何 Shard 组再引用其 ID，并核实其余分区的 Raft 成员完整性与新鲜心跳。若因容量不足阻塞排空，扩容合格 Store 后再次提交相同的 `Exiting` 请求即可继续调度（无需切回 `Up`）。

## 常用 RPC：`GetMembers`

默认返回全部 PD 成员；仅用于服务发现时，可将 `leader_only` 设为 `true` 以跳过逐节点 Raft 查询并直接读取 `leader`（旧版 PD 会忽略该字段并仍返回完整列表）。

```protobuf
message GetMembersRequest {
    RequestHeader header = 1;
    bool leader_only = 2;
}

message GetMembersResponse {
    ResponseHeader header = 1;
    repeated Member members = 2;
    Member leader = 3;
}
```

## 相关文档

- [PD 快速入门](/cn/docs/quickstart/hugegraph/hugegraph-pd/)
- [HStore 部署与运行](/cn/docs/quickstart/hugegraph/hugegraph-hstore/)
- [上游 `hugegraph-pd/docs/api-reference.md`](https://github.com/apache/hugegraph/blob/master/hugegraph-pd/docs/api-reference.md)
