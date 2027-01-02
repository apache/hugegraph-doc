---
title: "Computer and Vermeer Upgrade Guide"
linkTitle: "Computing Engine Upgrade"
weight: 5
description: "Upgrade HugeGraph Computer and Vermeer from 1.7.0 to 1.8.0: Java 17, version alignment, API paths, output types, and credentials."
---

This guide covers compatibility changes, checks, and rollback considerations when upgrading HugeGraph Computer and Vermeer from `1.7.0` to `1.8.0`.

## Key 1.8.0 compatibility changes

| Change | 1.7.0 and earlier | 1.8.0 | Impact and migration |
| --- | --- | --- | --- |
| **Java runtime (Computer)** | Java 11 | **Java 17** | Upgrade both build and runtime to Java 17; HDFS test environments need Hadoop 3.5.0 compatible with Java 17. |
| **Master / Worker versions (Vermeer)** | Permissive | **Strict validation** | Master rejects mismatched Workers; upgrade and roll out Master and all Workers together. |
| **Task creation REST path (Vermeer)** | `POST` to the original collection path | **`/api/v1/tasks/create`** | The old collection `POST` returns HTTP `405`; update callers and scripts. |
| **`triangle_count` write-back type** | `INT` | **`LONG`** | Plan a new property key or target graph migration if an existing key has type `INT`. |
| **`cycle_detection` (`boolean`) write-back type** | `TEXT` | **`INT`** | Other modes (`all`, `limit`) remain `STRING`; verify the target schema before switching. |
| **Edge ID compatibility (Computer)** | Old segment count only | **4 to 6 segments** | `HugeConverter.convertEdgeName` supports concatenated edge IDs with 4–6 segments (not available in `1.7.0`). |
| **Token authentication and stop scripts (Vermeer)** | Old format / process-name termination | **File-based credentials, versioned HMAC-SHA256 tokens, and safe stopping** | Update dependent services' `token_file`, including Hubble, and ask UI users to sign in again. |
{.wide .expand}

## Recommended upgrade sequence

```text
Check target graph schemas and existing property types
                         │
                         ▼
Pause dispatch (/api/v1/admin/scheduler/dispatch/pause)
                         │
                         ▼
Finish or safely cancel in-flight tasks
                         │
                         ▼
Upgrade Master and all Worker images / packages together
                         │
                         ▼
Update token files and client paths (/api/v1/tasks/create)
                         │
                         ▼
Check /api/v1/admin/cluster == UP
                         │
                         ▼
Resume dispatch and run a smoke test
```

1. **Check before upgrading:** Verify result property key types for `triangle_count` and `cycle_detection` on target graphs, and migrate scripts and clients to `/api/v1/tasks/create`.
2. **Pause dispatch and finish tasks:** Call `/api/v1/admin/scheduler/dispatch/pause` and confirm no tasks remain unfinished before stopping Vermeer.
3. **Upgrade components together:** Do not mix `1.7.0` and `1.8.0` Master/Workers. Upgrade Computer deployments to a Java 17 image, such as `hugegraph/hugegraph-computer:latest`.
4. **Update credentials and verify:** With `auth=token`, update `operations.vermeer.token_file` and GraphSpace-level `vermeer.token_file` and restart
   dependent services such as Hubble. Check that `/api/v1/admin/cluster` returns `status: "UP"`, then resume dispatch and run an end-to-end smoke task.
{.steps}

## Related documentation

- [OLAP Algorithms](/docs/quickstart/computing/olap-algorithms/)
- [Vermeer Operations and Security](/docs/quickstart/computing/vermeer-operations/)
- [Vermeer REST API](/docs/clients/restful-api/vermeer/)
- [HugeGraph 1.8.0 Release Notes](/docs/changelog/hugegraph-1.8.0-release-notes/)
