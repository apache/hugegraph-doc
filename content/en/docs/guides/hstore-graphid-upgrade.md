---
title: "HStore GraphID Upgrade and Recovery"
linkTitle: "HStore GraphID Upgrade"
weight: 2
description: "Offline GraphID checks, ownership verification, backup and recovery before upgrading existing HStore data from HugeGraph 1.7 to 1.8."
---

Some HugeGraph 1.7 batch `PUT` / `MERGE` paths wrote business keys with the reserved value `0xFFFE` when no GraphID mapping existed. HugeGraph 1.8 Store
allocates a real GraphID for these operations, including during Raft replay, making existing `0xFFFE` rows invisible under the new mapping. Once the mapping is
persisted, rolling back the Store JAR to 1.7 cannot undo it.

> [!NOTE]
> This upgrade issue affects the **HStore backend**. A 1.7 database containing only valid allocated GraphIDs or a new empty database needs no key-prefix
> conversion.

## Why old data becomes invisible

![GraphID 0xFFFE prefix migration](/images/docs/diagrams/hstore-graphid-flow.gif)

```text
                 Key                Value
          ┌────────┬────────┐
Old data  │ 0xFFFE │ suffix │  →   value
          └───┬────┴───┬────┘        │
          rewrite    retain        retain
          ┌───▼────┬───▼────┐        ▼
New copy  │ 0x0000 │ suffix │  →   value
          └────────┴────────┘

Is sole ownership proven?
   ├── Yes → Write a separate copy → Verify values
   └── No  → Stop immediately; do not convert
```

## Standard 1.7 to 1.8 shutdown and check sequence

![Standard HStore 1.7 to 1.8 upgrade sequence](/images/docs/diagrams/hstore-upgrade-sequence.gif)

```text
Block writes → Preserve history → Stop Server → Snapshot every voter
  → Stop Store (confirm JVM exit) → Stop PD → Cold backup
  → Offline GraphID check on every Store → Start 1.8
```

1. **Isolate writes and preserve complete history**: Block client traffic, stop writers and disable automatic restarts. Before requesting snapshots, preserve
   write and deletion history, including deleted graphs and system graphs such as `DEFAULT/~sys_graph/g`; new snapshots can remove earlier log evidence.
2. **Stop Server and snapshot voters**: Record read baselines, paths and voting replicas. Stop Server and confirm exit. While 1.7 PD and all voters are healthy,
   request and verify a fresh snapshot on each voter. `curl -fsS http://127.0.0.1:8520/test/snapshot` is asynchronous: wait for publication and check index,
   term and voting members per partition.
3. **Stop Store and PD; make cold backups**: Stop all Stores and confirm each JVM has exited, then stop PD and confirm exit. Cold-back up PD, every Store's data
   directories, WAL, Raft logs and snapshots, Server configuration and original inputs.
4. **Do not restart a stopped 1.7 source to refresh snapshots**: Shutdown alone does not prove writes without WAL reached disk. Restarting a source or replica
   without verifying the Raft tail can apply post-snapshot `MERGE` operations twice.

## Run the offline read-only check on every Store

From the **1.8 Store distribution root**, use **Java 17** and point to the stopped Store's effective 1.7 configuration and absolute data roots **in their
original order**. `hgstore-metadata` is in the first root and must not be moved between roots.

```bash
bin/hugegraph-store-check.sh --check \
  --config /srv/hugegraph-store-1.7/conf \
  --data-path /srv/store-data-a,/srv/store-data-b
```

- The checker reads `application.yml` and optional `application-pd.yml` without starting Spring. It does not resolve Docker `SPRING_APPLICATION_JSON` or
  environment overrides; pass Docker's `HG_STORE_DATA_PATH` explicitly with `--data-path`.
- For ToplingDB, prepare and verify the runtime first, set `TOPLINGDB_ROCKSDB_PROVIDER=topling`, and retain `rocksdb.provider=topling` in the effective
  configuration.
- Never check a running Store. If a complete checkpoint database has `CURRENT` but lacks `LOCK`, manually create an empty `LOCK` only after confirming Store is
  stopped, automatic restart is disabled and a backup exists, then rerun.

| Result | Meaning | Next step |
| --- | --- | --- |
| Exit `0` (checked data > 0) | No reserved-prefix rows or invalid mappings in checked persisted databases and latest snapshots; compare reported databases, snapshots and metadata against the original inventory | Proceed with the normal upgrade only after the inventory matches completely and backups are retained |
| Exit `0` (databases and snapshots both `0`) | **Not a pass**: roots may be empty or wrong | Check `--data-path` and root order; rerun |
| Exit `2` (`Legacy GraphID 0xFFFE`) | Reported database or column family contains incompatible legacy rows | Stop the upgrade and choose a recovery path below |
| Exit `2` (`Incomplete GraphID upgrade`) | Offline staging left an `INCOMPLETE` marker | Preserve marker and source data; isolate output and rerun on a fresh copy |
| Exit `2` (lock/configuration/mapping/I/O error), or another nonzero exit | Clean persisted state was not confirmed | Resolve the error and rerun; do not treat it as a pass |
{.wide .expand}

> [!DETAILS]- Incomplete RocksDB directory boundaries
> - If a directory lacks the normal `CURRENT` file, verify its role against `hgstore-metadata`, historical logs and sibling versions.
> - Restore incomplete `hgstore-metadata` from a complete matching backup; never move it away or fabricate `CURRENT`.
> - Only after independently confirming a directory is an abandoned old version left by interrupted cleanup, not the selected database or snapshot, move it
>   outside all configured roots after shutdown and backup, then rerun.

## Choose a recovery path

Do not assume all `0xFFFE` rows belong to the one configured graph: multiple graphs, including `DEFAULT/~sys_graph/g`, can share a physical namespace.

| History | Supported action |
| --- | --- |
| Only valid GraphID mappings, no reserved-prefix rows | No GraphID data conversion needed |
| Unmodified 1.7 source, one proven owning graph, all voters present, and snapshots without a data tail | Evaluate same-cluster offline staging; see upstream `graphid-offline-upgrade.md` and `bin/upgrade-graph-id.sh` |
| Mixed prefixes, attempted upgrade, or uncertain historical ownership | Preserve evidence and find a trusted pre-upgrade backup or original input; **never merge prefixes** |
| Offline staging conditions unmet, but a trusted source can fully read each graph | Use HugeGraph Tools to export logically and restore to a **new empty 1.8 cluster** |
| Physical keys overwritten or deleted | Prefix conversion alone cannot recover them; use other replicas or original inputs |
{.wide .expand}

## Logical export and recovery with HugeGraph Tools

For business graphs verified as readable (using the `DEFAULT` graph space here), use HugeGraph Tools compatible with both source and target to restore into a
**separate, new empty 1.8 cluster**. Do not reuse source PD or Store identities. Use fresh empty directories for each attempt and do not add `--clean`.

> [!WARNING]
> **Safety prerequisites for obtaining an export source**:
> - Keep the original cluster stopped. Do not restart it or start a backup copy without checking first.
> - Before starting any backup copy, prove Raft log replay is safe under the conditions in [HStore backend configuration](/docs/config/config-backend-hstore/).
>   Stop immediately if a post-snapshot `MERGE` may already have reached disk or replay safety cannot be established; isolation cannot prevent duplicate additions.
> - Only after confirming safety, restore a consistent backup to an **isolated host or container** with no access to the original paths, PD or Store. Keep writes
>   stopped and compare counts, IDs and values against an independent baseline before exporting.

1. **Export the source graph**:

   ```bash
   SOURCE_URL=http://source-server:8080
   TARGET_URL=http://target-server:8080
   GRAPH=hugegraph
   BACKUP=/srv/upgrade/backup-attempt-1
   BACKUP_LOG=/srv/upgrade/backup-log-attempt-1
   RESTORE_LOG=/srv/upgrade/restore-log-attempt-1
   VERIFY_BACKUP=/srv/upgrade/verify-attempt-1
   VERIFY_LOG=/srv/upgrade/verify-log-attempt-1

   bin/hugegraph --url "$SOURCE_URL" --graph "$GRAPH" backup \
     --directory "$BACKUP" --log "$BACKUP_LOG" --huge-types all \
     --format json --compress false --thread-num 1
   ```

   Even if the exit code is `0`, save and inspect the logs and `*_failed_shards`, `*_timeout_shards` and `*_limit_exceed_shards` first. Stop if any shard record
   is nonempty or the logs contain `Failed to write shard` or `Failed to serialize shards`.

2. **Verify the export and restore**: Check backup logs and readable files against independent vertex and edge count baselines, including types expected to have
   zero entries. Then switch the target graph mode and restore:

   ```bash
   bin/hugegraph --url "$TARGET_URL" --graph "$GRAPH" graph-mode-set \
     --graph-mode RESTORING &&
   bin/hugegraph --url "$TARGET_URL" --graph "$GRAPH" restore \
     --directory "$BACKUP" --log "$RESTORE_LOG" --huge-types all --thread-num 1
   ```

3. **Migrate and verify authentication data separately, if needed**: `--huge-types all` covers only six types of graph schema and data (property keys,
   vertex labels, edge labels, index labels, vertices and edges); it does **not** include authentication data. If authentication is enabled, use separate
   `auth-backup` / `auth-restore` commands (see [HugeGraph Tools authentication backup and restore](/docs/quickstart/toolchain/hugegraph-tools/#37-authentication-data-backuprestore-type)):

   ```bash
   AUTH_BACKUP=/srv/upgrade/auth-backup-attempt-1

   # Export authentication data from a trusted source
   bin/hugegraph --url "$SOURCE_URL" auth-backup \
     --types all --directory "$AUTH_BACKUP"

   # Restore to the target; --init-password is required when --types includes user
   read -r -s -p "Initial password (INIT_PASSWORD): " INIT_PASSWORD; echo
   : "${INIT_PASSWORD:?INIT_PASSWORD must not be empty}"
   bin/hugegraph --url "$TARGET_URL" auth-restore \
     --types all --directory "$AUTH_BACKUP" \
     --strategy stop --init-password "$INIT_PASSWORD"
   unset INIT_PASSWORD
   ```

   Verify that users, groups, target resources and permission bindings match the source.

   > [!NOTE]
   > **Export and authentication migration boundaries**: Graph variables, system KV, task state, OLAP state, operational configuration and non-`DEFAULT` graph
   > spaces are outside both `--huge-types all` and `auth-backup`; inventory and restore them separately. Do not restore a shared historical system namespace as
   > a business graph. For labels with TTL but no `ttl_start_time`, logical restore can reset the expiration clock; verify this before upgrading.

4. **Export the target and complete comparison and restart checks**: Confirm `restore` reports no failed tasks, failed files or `occurs exception`. Export the
   target, then compare against the source export and independent baseline: all four schema types' IDs, vertex and edge counts, IDs, endpoints, direction,
   properties, index queries, and read/write results after a cold restart.

   ```bash
   bin/hugegraph --url "$TARGET_URL" --graph "$GRAPH" backup \
     --directory "$VERIFY_BACKUP" --log "$VERIFY_LOG" --huge-types all \
     --format json --compress false --thread-num 1
   ```

5. **Return to `NONE` mode after all checks pass**: Run this command separately **only after Step 4 passes completely**, including comparisons, application
   queries and cold restart verification, to resume normal writes:

   ```bash
   bin/hugegraph --url "$TARGET_URL" --graph "$GRAPH" graph-mode-set \
     --graph-mode NONE
   ```
{.steps}

## Related documentation

- [HStore deployment and operation](/docs/quickstart/hugegraph/hugegraph-hstore/)
- [HStore configuration and offline conversion](/docs/config/config-backend-hstore/)
- [Upstream `graphid-upgrade.md`](https://github.com/apache/hugegraph/blob/master/docs/graphid-upgrade.md)
- [Upstream `graphid-offline-upgrade.md`](https://github.com/apache/hugegraph/blob/master/hugegraph-store/docs/graphid-offline-upgrade.md)
