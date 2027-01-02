---
title: "HugeGraph Store API and Services"
linkTitle: "Store API"
weight: 3
description: "HugeGraph Store HTTP probes, partition and Raft operations, metrics, and core gRPC services."
---

HugeGraph Store (`hg-store-node`) is the distributed cluster's storage plane. It serves Server graph reads, writes, scans, and state exchanges over **gRPC**,
and exposes health probes, partition and Raft queries, metrics, and internal maintenance endpoints over **HTTP REST** (default port `8520`).

> [!WARNING]
> **Network access control:** The Store HTTP port has **no built-in administrator authentication** (for example, `/v1/arthasstart` is disabled and returns `403`
> by default). Do not expose Store HTTP, gRPC, or Raft ports to the public internet or untrusted networks. Allow access only from internal cluster nodes and
> controlled administrative entry points.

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

## Health probes and node state

| Method and path | Description |
| --- | --- |
| `GET /v1/health` | Liveness probe; returns an empty plain-text response with HTTP `200` |
| `GET /v1/ready` | Returns HTTP `200` only when the process is `STARTED`, the node is not `STOPPING`, and the engine is ready; otherwise `503` |
| `GET /-/echo?name=World` | Connectivity check |
| `GET /-/state` | Current node state (`STARTING` / `ONLINE` / `STOPPING`) |
| `PUT /-/state?name=<state>` | Set node state to `starting`, `online`, or `stopping` |
| `GET /-/lifecycle` | Process lifecycle state |
| `GET /-/scan` | Current streaming scan state (`ScanState` JSON) |
| `GET /-/cleaner` | Trigger background TTL cleanup |
{.wide .expand}

## Partition and Raft operations

| Method and path | Description |
| --- | --- |
| `GET /v1/partitions` | List local Raft partition groups, roles, leaders, commit positions, and metrics; `?flags=accurate` enables precise statistics |
| `GET /v1/partition/{id}` | Get a partition's Raft state and metrics; returns `404` if missing |
| `GET /v1/partition/dump/{id}` | Print raw key information for a partition to Store logs; use cautiously under load |
| `GET /v1/partition/clean/{id}` | Delete local partition data; **dangerous and unauthenticated**, avoid accidental production use |
| `POST /v1/compat?id={id}` | Submit a blocking RocksDB compaction for the partition |
| `POST /raft/options` | Read a Raft node's `RpcOptions` using JSON body `{"id": <partitionId>}` |
| `GET /v1/arthasstart` | Disabled; always returns HTTP `403`. Run `bin/arthas.sh` locally on the host if needed |
{.wide .expand}

> [!NOTE]
> `FixGraphIdController` (`/fix/...`) and `HgTestController` (`/test/...`) are for internal repair and testing. For 1.7 to 1.8 GraphID compatibility or
> migration, follow the offline [HStore GraphID upgrade and recovery](/docs/guides/hstore-graphid-upgrade/) procedure; do not invoke `/fix/` write endpoints
> manually.

## Metrics

| Method and path | Description |
| --- | --- |
| `GET /metrics/system` | System metrics, including CPU and memory |
| `GET /metrics/drive` | Disk and storage capacity metrics |
| `GET /metrics/raft/summary` | Lightweight Raft counts (`groups` and `enabled_groups`) for monitoring |
| `GET /metrics/raft` | Full per-group `NodeMetrics`, including timers and histograms; potentially large response |
{.wide .expand}

## Core gRPC services

Proto definitions live under `hugegraph-store/hg-store-grpc/src/main/` in the `proto/` and `dev/` directories.

| Service | Proto file | Responsibility |
| --- | --- | --- |
| `HgStoreSession` | `proto/store_session.proto` | Graph reads and writes, transactions, and batch sessions |
| `GraphStore` | `proto/graphpb.proto` | Low-level graph storage operations |
| `QueryService` | `proto/query.proto` | Distributed query and scan pushdown |
| `HgStoreState` | `proto/store_state.proto` | Node and partition state exchange |
| `HgStoreStream` | `dev/.../stream/store_stream.proto` | Streaming scans for large result sets |
| `Healthy` | `proto/healthy.proto` | gRPC health checks |
{.wide .expand}

## Related documentation

- [HStore Quick Start](/docs/quickstart/hugegraph/hugegraph-hstore/): cluster startup and registration
- [PD API and clients](/docs/clients/pd-api/): control-plane gRPC, metadata, and safe retirement
- [Server API](/docs/clients/restful-api/): graph and schema REST operations
- [Vermeer API](/docs/clients/restful-api/vermeer/): graph-computing Master REST routes
