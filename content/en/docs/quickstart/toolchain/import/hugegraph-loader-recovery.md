---
title: "Loader Recovery and Failure Replay"
linkTitle: "Loader Recovery"
weight: 2
description: "Resume local HugeGraph Loader imports, replay failed rows, and reconcile uncertain SUM updates."
---

This guide covers recovery and replay when HugeGraph Loader jobs are interrupted, partially fail, or have an unknown write outcome. It describes the current `apache/hugegraph-toolchain` `master` implementation.

![Resume a local import, replay failed rows or verify uncertain SUM writes before reconstructing missing rows](/images/docs/diagrams/loader-recovery-flow.gif)

> [!NOTE]
> See the [Loader guide](/docs/quickstart/toolchain/hugegraph-loader/) for mapping configuration and normal imports.

## Recovery Modes

```text
  Import interrupted / failed rows
             │
             ├── Orderly shutdown or read limit (default local input)
             │     └──► --incremental-mode true (resume from progress directory)
             │
             ├── Failure directory contains .error files or failure logs
             │     └──► --failure-mode true (replay failures without changing source progress)
             │
             └── Log says "SUM update outcome is unknown"
                   └──► Stop retries; reconcile graph, then reconstruct unapplied records from input and logs
```

## 1. Resume an Import (`--incremental-mode true`)

- For local input with the default settings, CSV, **ORC and Parquet** resume from saved offsets (commit `52bfdaac`).
- After an orderly shutdown or read limit, **remove the read limit**, keep the mapping file, input paths, target graph and progress directory unchanged, and rerun with `--incremental-mode true`.
- After a forced shutdown, timeout or uncertain write outcome, reconcile the target graph first; blindly resuming can repeat writes.

## 2. Replay Failed Rows (`--failure-mode true`)

- Use the **same mapping file path and target graph** as the original job with `--failure-mode true`; mappings originally sourced from Kafka are supported.
- Replay **does not modify source progress**. Successfully replayed inputs retain an empty `.error` file and are skipped on the next replay.
- Use a separate failure directory per target graph. Do not specify a file range or read limit. Live replay rejects `--clear-all-data`.

## 3. Reconcile an Uncertain `SUM` Update

If a response is lost or times out, the server may **already** have applied the vertex or edge `SUM` update. Loader logs `SUM update outcome is unknown` and stops automatic retry (commit `44bdabae`).

> [!WARNING]
> **Do not rerun the whole `SUM` mapping blindly**: batches that succeeded in other mappings can be added again.

1. **Pause and identify batches**: Preserve the failure directory and Loader logs. Identify affected batches by submission sequence for each input, element type and label in the run.
2. **Check graph state**: Query the target graph to determine whether each batch was applied.
3. **Isolate and compensate**: Mark confirmed successful mappings with `"skip": true`. Unknown-outcome `SUM` records may be absent from `.error` files;
   reconstruct unapplied records from the original input and Loader logs, then compensate separately. Use `--failure-mode true` only for explicitly rejected
   records.
4. **Check `--batch-failure-fallback`**: For `SUM` updates, single-row fallback is allowed only when the server explicitly rejects the entire batch, not when the outcome is unknown.
{.steps}

## Related Documentation

- [HugeGraph Loader guide](/docs/quickstart/toolchain/hugegraph-loader/)
- [Upstream `hugegraph-loader/README.md`](https://github.com/apache/hugegraph-toolchain/blob/master/hugegraph-loader/README.md)
