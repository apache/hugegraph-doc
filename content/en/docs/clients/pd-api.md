---
title: "Placement Driver (PD) API and Clients"
linkTitle: "PD API"
weight: 2
description: "HugeGraph PD gRPC services, Protocol Buffers metadata models, node retirement, and forwarding behavior."
---

HugeGraph PD (Placement Driver) is the control plane for a distributed HugeGraph cluster. Its gRPC services and REST APIs provide metadata management, Store registration, partition scheduling, heartbeat monitoring, and service discovery.

- **Proto definitions:** `hugegraph-pd/hg-pd-grpc/src/main/proto/`
- **Generated Java stubs:** `hugegraph-pd/hg-pd-grpc/src/main/java/org/apache/hugegraph/pd/grpc/`

## Core gRPC services

| Service | Proto file | Responsibilities |
| --- | --- | --- |
| **`PDGrpc`** | `pdpb.proto` | Main PD service: Store registration, partition queries, member management, and topology scheduling |
| **`KvServiceGrpc`** | `kv.proto` | Distributed KV metadata reads and writes |
| **`HgPdPulseGrpc`** | `pd_pulse.proto` | Store heartbeats and health monitoring |
| **`HgPdWatchGrpc`** | `pd_watch.proto` | Subscriptions to partition and Store changes |
| **`DiscoveryServiceGrpc`** | `discovery.proto` | Service registration and discovery |
{.wide .expand}

```text
  ╭────────────────────────────────────────────────────────────────────╮
                       │              HugeGraph Server / Store / Admin Tools                │
  ╰────────────────────┬───────────────────────────────────────────────╯
                       │
                       ├── PDGrpc (pdpb.proto) ─────────► Partition routing, Stores, members
                       ├── KvServiceGrpc (kv.proto) ────► Distributed metadata KV
                       ├── HgPdPulseGrpc (pd_pulse.proto) ► Store heartbeats and status
                       ├── HgPdWatchGrpc (pd_watch.proto) ► Change notifications
                       └── DiscoveryServiceGrpc ────────► Service discovery
```

## Follower forwarding and timeouts

- If a PD Follower cannot establish a forwarding channel to the Leader, the gRPC call returns `UNAVAILABLE`; interruption during establishment returns `CANCELLED`.
- Forwarded unary gRPC calls have a **60-second** timeout budget, subject to any shorter caller deadline.
- REST membership changes share a **60-second** budget for forwarding and synchronous Raft execution. Only one change may wait in the queue at a time;
  additional requests receive the existing JSON busy error. A timeout can occur after dispatch, so **check cluster status before retrying a change with an unknown outcome**.

## Core metadata models

| Message | Key fields and enums |
| --- | --- |
| **`Partition`** | `id`, `graph_name`, `start_key`, `end_key`, `version`, `state` (`PState_None` / `PState_Normal` / `PState_Warn` / `PState_Offline` / `PState_Fault`), `message` |
| **`Shard`** | `store_id`, `role` (`None` / `Leader` / `Follower` / `Learner`) |
| **`Store`** | `id`, `address` (gRPC), `raft_address`, `state`, `labels`, `stats`, `last_heartbeat`, `version` |
| **`Graph`** | `graph_name`, `partition_count`, `state` (`PartitionState`, as listed for `Partition`), `message`, `graph_state` (`GraphState`) |
{.wide .expand}

### Store states and safe retirement (`Exiting` → `Tombstone`)

```text
Up ──(drain request)──► Exiting ──(no local engines and no PD references)──► Ready to retire
                           │
                           ├── Heartbeat lease continues; no new replicas are assigned
                           └── Drain blocks if remaining Stores cannot meet minimum replicas

Tombstone: permanently retired; administration or re-registration cannot reactivate it
```

> [!WARNING]
> **Before deleting a Pod or volume:** Do not rely solely on a successful management response or an old heartbeat timeout. Confirm that the Store's latest
> heartbeat reports no local partition engines, no PD Shard group references its ID, and remaining partitions have complete Raft membership and fresh
> heartbeats. If insufficient capacity blocks draining, add eligible Stores and resubmit the same `Exiting` request to continue scheduling; no transition back to `Up` is needed.

## Common RPC: `GetMembers`

By default, this returns all PD members. For service discovery, set `leader_only` to `true` to skip per-node Raft queries and read `leader` directly. Older PD versions ignore this field and still return the full list.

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

## Related documentation

- [PD Quick Start](/docs/quickstart/hugegraph/hugegraph-pd/)
- [HStore deployment and operation](/docs/quickstart/hugegraph/hugegraph-hstore/)
- [Upstream `hugegraph-pd/docs/api-reference.md`](https://github.com/apache/hugegraph/blob/master/hugegraph-pd/docs/api-reference.md)
