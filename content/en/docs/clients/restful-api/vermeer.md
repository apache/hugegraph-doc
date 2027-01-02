---
title: "Vermeer REST API Reference"
linkTitle: "Vermeer API"
weight: 4
description: "Vermeer Master REST routes for unauthenticated endpoints, tasks, graphs, workers, and administration."
---

This page lists the Vermeer Master REST routes in `vermeer/apps/master/services/router.go`. Unless noted otherwise, routes are registered both without a prefix and with the `/api/v1` prefix.

> [!WARNING]
> **Path change:** `POST` to the old task collection path returns HTTP `405`. Create tasks with **`/api/v1/tasks/create`**; see the [1.8.0 Release Notes](/docs/changelog/hugegraph-1.8.0-release-notes/).

```text
  ╭────────────────────────────────────────────────────────────────────╮
  │                 Client / Hubble / Python SDK                       │
  ╰───────────┬────────────────────────────────────────────────────────╯
              │
              ├── Unauthenticated ──────► /healthcheck, /login, / (UI)
              ├── Regular (authFilters) ─► /api/v1/tasks/*, /task/*,
              │                           /graphs/*, /workers/*, /master
              └── Admin authentication ─► /api/v1/admin/* (administrator token)
```

## Unauthenticated endpoints

| Path | Purpose |
| --- | --- |
| `/healthcheck` | Master liveness probe |
| `/login` | Sign in to obtain a token |
| `/` | Master Web UI |

## Regular endpoints (protected by `authFilters` when authentication is enabled)

### Tasks (`/api/v1/tasks` and `/api/v1/task`)

| Path | Purpose |
| --- | --- |
| `/api/v1/tasks` | List tasks |
| `/api/v1/tasks/create` | Asynchronously create a graph loading or computation task |
| `/api/v1/tasks/create/batch` | Create tasks in a batch |
| `/api/v1/tasks/create/sync` | Create a task synchronously and wait for the result |
| `/api/v1/tasks/oltp` | Run an OLTP auxiliary task |
| `/api/v1/tasks/value/:task_id` | Get the result value of a computation task |
| `/api/v1/tasks/start_sequence` | Inspect or control the task start sequence |
| `/api/v1/task/:task_id` | Get task details and status |
| `/api/v1/task/cancel/:task_id` | Cancel a task |
{.wide .expand}

### Graphs and nodes (`/api/v1/graphs`, `/workers`, `/master`)

| Path | Purpose |
| --- | --- |
| `/api/v1/graphs` | List graphs visible in the current scope |
| `/api/v1/graphs/create` | Create a graph |
| `/api/v1/graphs/:graph_name` | Inspect or manage a graph |
| `/api/v1/graphs/:graph_name/edges` | Query edges |
| `/api/v1/graphs/:graph_name/vertices` | Query vertices |
| `/api/v1/workers` | List Workers |
| `/api/v1/workers/availability` | Inspect Worker availability and readiness diagnostics |
| `/api/v1/master` | Inspect Master runtime information |
{.wide .expand}

> [!NOTE]
> In 1.7.0, `/workers` and `/master` are registered without authentication filters. Current master protects them with `authFilters` when authentication is
> enabled. Check the access policy for your deployed version.

## Administrator endpoints (`/api/v1/admin/*`)

When `auth=token` is enabled, these endpoints require administrator credentials (`Authorization: Bearer <admin-token>`).

| Path | Purpose |
| --- | --- |
| `/api/v1/admin/cluster` | Read-only cluster health and telemetry snapshot (`schema_version: 1`) |
| `/api/v1/admin/graphs/:space_name` | List graphs in a GraphSpace |
| `/api/v1/admin/graphs/:space_name/create` | Create a graph in a GraphSpace |
| `/api/v1/admin/graphs/:space_name/:graph_name` | Manage a graph in a GraphSpace |
| `/api/v1/admin/graphs/:space_name/:graph_name/edges` | Read edges as administrator |
| `/api/v1/admin/graphs/:space_name/:graph_name/vertices` | Read vertices as administrator |
| `/api/v1/admin/graphs/:space_name/:graph_name/save` | Persist a graph |
| `/api/v1/admin/graphs/:space_name/:graph_name/read` | Read a saved graph |
| `/api/v1/admin/workers` | List Workers as administrator |
| `/api/v1/admin/workers/alloc/:worker_group` | Allocate a WorkerGroup to the cluster |
| `/api/v1/admin/workers/alloc/:worker_group/:space_name` | Allocate a WorkerGroup to a GraphSpace |
| `/api/v1/admin/workers/alloc/:worker_group/:space_name/:graph_name` | Allocate a WorkerGroup to a graph |
| `/api/v1/admin/workers/group/:worker_group/:worker_name` | Change a Worker's group |
| `/api/v1/admin/scheduler/dispatch/pause` | Pause scheduler dispatch |
| `/api/v1/admin/scheduler/dispatch/resume` | Resume scheduler dispatch |
| `/api/v1/admin/threshold/memory` | Inspect or adjust the memory threshold |
{.wide .expand}

## Related documentation

- [Vermeer Quick Start](/docs/quickstart/computing/hugegraph-vermeer/)
- [Vermeer Operations and Security](/docs/quickstart/computing/vermeer-operations/)
- [OLAP Algorithms](/docs/quickstart/computing/olap-algorithms/)
- [Vermeer Python Client](/docs/quickstart/hugegraph-ai/vermeer-python-client/)
