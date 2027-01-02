---
title: "Vermeer Operations and Security"
linkTitle: "Vermeer Operations"
weight: 4
description: "Operate Vermeer cluster authentication, token rotation, worker readiness, scheduling, telemetry, and Hubble integration."
---

This guide covers credentials, readiness, telemetry, common causes of degradation, and Hubble integration for Vermeer Master and Worker operators.

## Authentication and credential boundaries

| Use | Required credentials and permissions | Configuration |
| --- | --- | --- |
| **Cluster health collection (`/api/v1/admin/cluster`)** | Vermeer **administrator** service token (`Authorization: Bearer <admin-token>`) | Hubble: `operations.vermeer.address` and `operations.vermeer.token_file` |
| **Graph loading / reloading and `/api/v1/admin/*`** | Vermeer **administrator** token | Operations scripts, Helm Secret, or `vermeer.token_file` |
| **Direct OLAP analysis tasks (`/api/v1/tasks/*`)** | GraphSpace-scoped token | Hubble: `vermeer.url` and GraphSpace-level `vermeer.token_file` |
| **Loading a graph from HugeGraph Server** | HugeGraph credentials with read access to the target graph | Task parameters / Server authentication configuration |
{.wide .expand}

> [!WARNING]
> - Do not share or expose an administrator token with ordinary callers or browsers that only submit analysis tasks.
> - **Token rotation:** After updating file-based credentials, update dependent services such as Hubble's `operations.vermeer.token_file` and
>   `vermeer.token_file`, restart them or trigger reconnection, and ask UI users to sign in again.
> - **Master and Worker versions must match:** Master rejects Workers with mismatched versions. Roll out the Master and all Worker images together.

## Health checks and readiness

Query the administrator telemetry endpoint for cluster status:

```bash
curl -H "Authorization: Bearer <admin-token>" \
  http://localhost:6688/api/v1/admin/cluster
```

```text
Master: http_ready + initialized + service_online
Worker: registered + connection_ready + load_stream_ready
        + compute_stream_ready + superstep_stream_ready

          Master ready AND at least one Worker AND all Workers ready?
                              │
                   ┌──────────┴──────────┐
                  Yes                    No
                   ▼                     ▼
              status = UP        status = DEGRADED
                                 reason: master_initializing /
                                 service_offline / no_workers /
                                 workers_not_ready
```

- **Registration alone is not readiness:** A Worker must connect to Master and have all three task streams (`load`, `compute`, and `superstep`) ready.
- **`metric_status`:** Returns `availability` (`AVAILABLE`, `UNAVAILABLE`, or `UNSUPPORTED`), `observed_at`, and an optional `reason`.
  Worker telemetry uses an **800 ms** deadline outside the manager lock; a timeout does not affect readiness itself.
- **Worker availability:** Query `/api/v1/workers/availability` for reasons an individual Worker is unavailable for scheduling or unhealthy.

## Common operations

1. **Pause or resume dispatch:** Call `/api/v1/admin/scheduler/dispatch/pause` during maintenance and `/api/v1/admin/scheduler/dispatch/resume` afterward.
2. **Isolate WorkerGroup resources:** Use `/api/v1/admin/workers/alloc/:worker_group`, optionally scoped to `:space_name` or `:graph_name`.
3. **Protect memory:** Inspect or adjust the node memory threshold through `/api/v1/admin/threshold/memory` to avoid OOM on large graphs.
4. **Stop safely:** Since `1.8.0`, stop scripts no longer terminate processes in bulk by host-wide process name; start and stop by installation directory and PID.

## Related documentation

- [Vermeer Quick Start](/docs/quickstart/computing/hugegraph-vermeer/)
- [Vermeer REST API](/docs/clients/restful-api/vermeer/)
- [OLAP Algorithms](/docs/quickstart/computing/olap-algorithms/)
- [Hubble and HStore integration operations](/docs/quickstart/toolchain/visualization/hugegraph-hubble-hstore/)
