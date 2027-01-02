---
title: "RocksDB Snapshot Recovery and Interrupted Retries"
linkTitle: "RocksDB Snapshot Recovery"
weight: 3
description: "Pending markers, checkpoint and WAL identity checks, safe retry boundaries and troubleshooting for standalone RocksDB snapshot recovery."
---

This guide explains safe retries, file identity constraints and recovery steps when standalone **RocksDB** snapshot recovery is interrupted by I/O failure or
process termination.

> [!NOTE]
> The standalone RocksDB recovery protocol does **not** provide HStore multi-partition recovery or atomic recovery across all databases of multiple graphs. See
> [HStore GraphID upgrade and recovery](/docs/guides/hstore-graphid-upgrade/) for HStore upgrades and multi-partition backups.

## How interrupted recovery works

![RocksDB snapshot recovery and safe retry](/images/docs/diagrams/rocksdb-snapshot-recovery.gif)

```text
Before recovery:
  Source checkpoint ──┬──► Publish sibling <data-path>.resume-pending
                      │    (checkpoint, WAL path, generation, SHA-256 checksum)
                      └──► Hold sibling <data-path>.resume-lock
                           (serializes cooperative opens and recovery; never delete manually)

After I/O failure or interruption:
  Preserve checkpoint, .resume-pending and original WAL path
                           │
                           ▼
  Repair disk space, permissions or mounts
                           │
                           ▼
  Reopen with the same distribution and configuration
                 ┌─────────┴─────────┐
                 ▼                   ▼
  Checks pass: retry installation    Corrupt metadata, changed WAL or identity mismatch:
  and clean marker and staging       stop immediately and preserve evidence
```

## Safe retry steps

Before recovery, stop graph requests and background tasks and close all open query iterators. The recovery lock coordinates database opens and file
installation; it does not drain application requests.

1. **Preserve all files**: Keep the source checkpoint, `<data-path>.resume-pending`, `<data-path>.resume-staging-<operation>`, `<data-path>.resume-lock` and
   original WAL path. **Never delete `.resume-pending` to bypass protection or `.resume-lock` to force an open.**
2. **Fix the underlying failure**: Restore disk space, permissions or mount health without changing the mount layout, parent directory identity or WAL symlink
   configuration.
3. **Close remaining sessions**: If the failed recovery closed the native handle, release remaining Store sessions with normal close. If native close itself
   failed, stop and restart the process; do not retry concurrent opens in the same process.
4. **Restart with the same version and configuration**: Reopen using the distribution and configuration that created the pending record. Startup automatically
   checks the SHA-256 checksum and retries unfinished installation.
5. **Confirm cleanup**: After the native database reopens successfully, the system automatically removes `.resume-pending`, the operation's staging directory
   and non-retained checkpoint copies.
{.steps}

## Directory, mount and identity constraints

| Constraint | Requirement |
| --- | --- |
| **Mount hierarchy** | Mount the parent data root, such as `rocksdb-data`; do not mount an individual database directory such as `data/g` separately or as a bind mount. |
| **Symlinks** | The database directory itself cannot be a symlink; a stable alias on its parent is allowed. Do not mix `..` with symlinks inside the data directory in the WAL path. |
| **Checkpoint identity** | Each non-consuming recovery creates a unique checkpoint directory bound to underlying file identity. Copying it away and back may change identity and cause recovery to be rejected. |
| **Same-directory hard links** | Atomic publication of `.resume-pending` requires hard links in the data directory's parent filesystem. If unsupported, recovery fails before changing live data. |
| **Linux durability** | Linux syncs the parent directory before replacing live data and after deleting the marker. Other platforms retain existing filesystem behavior. This does not replace full backup verification across power loss. |
| **Version upgrades** | Finish an old version's pending recovery, such as a record without a checksum, with the **original version** before upgrading. Never calculate and insert a checksum manually. |
{.wide .expand}

> [!WARNING]
> **Do not access concurrently**: Old binaries and unrelated processes do not honor the `.resume-lock` / `.resume-pending` protocol. Never let them access the
> RocksDB data directory while recovery is in progress.

## Related documentation

- [RocksDB backend configuration](/docs/config/config-backend-rocksdb/)
- [Backup and restore](/docs/guides/backup-restore/)
- [Upstream `storage-lifecycle.md`](https://github.com/apache/hugegraph/blob/master/docs/storage-lifecycle.md#standalone-snapshot-recovery)
