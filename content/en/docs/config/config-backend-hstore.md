---
title: "Configuring the HStore Distributed Backend"
linkTitle: "Config HStore Backend"
weight: 6
search_keywords:
  - hstore
  - pd.peers
  - usePD
  - hstore.partition_count
---

## 1 Overview

`hstore` is the distributed storage backend of HugeGraph. When a graph uses it, HugeGraph-Server keeps no
graph data on its own disk. Two other processes do that work:

- **HugeGraph-PD** (Placement Driver) owns the cluster metadata: the registered store list, the partition
  layout of every graph, the partition to store mapping, the graph schema and the schema id counters.
- **HugeGraph-Store** owns the key value data itself, replicated across store nodes with Raft.

Server links a PD client and a Store client into its own process. For every read and write it asks PD which
partition owns the key and which store node currently leads that partition, then sends the request directly
to that store node.

The server side adapter is the `hugegraph-hstore` module. It registers under the backend name `hstore` and
reports driver version `1.13`.

Selecting `hstore` changes more than where the bytes are written. Server switches these behaviors on the
backend type:

| Area                  | With `hstore`                                                           | With a local backend          |
|-----------------------|-------------------------------------------------------------------------|-------------------------------|
| Schema storage        | Schema is read and written through the PD meta driver                   | Schema lives in the `m` store |
| Schema ids            | Allocated by PD through the PD client                                   | Allocated by the schema store |
| System store          | None, system data goes to the graph store                               | Separate `s` store            |
| Task scheduler        | `distributed`                                                           | `local`                       |
| Auth manager          | `StandardAuthManagerV2`                                                 | `StandardAuthManager`         |
| Backend version check | Reads the graph store                                                   | Reads the system store        |
| `init-store.sh`       | Skips the graph, PD and Store already own the metadata                  | Creates the local store       |
{.wide}

## 2 Prerequisites

`hstore` is not self contained. A PD cluster and at least one Store node must be running before Server opens
an `hstore` graph, and they have to be started in this order:

1. **PD**, so that it can form its Raft group.
2. **Store**, which registers itself with PD over gRPC. A store whose gRPC address is listed in PD's own
   `pd.initial-store-list` goes to state `Up` right away. A store that is not in that list, and that PD has
   never seen `Up` or `Offline` before, registers as `Pending` and has to be activated before it serves data.
3. **Server**, which then reads the store list back out of PD.

Default ports the Server side needs to know about:

| Process | gRPC port | REST port |
|---------|-----------|-----------|
| PD      | 8686      | 8620      |
| Store   | 8500      | 8520      |

`pd.peers` on the Server side points at the PD **gRPC** port, not the REST port.

> [!NOTE]
> **PD and Store Raft defaults:** Store defaults to `raft.snapshotInterval: 1800` seconds; PD defaults to
> `raft.snapshotInterval: 300` seconds. PD also provides `raft.rpc-timeout: 10000` ms,
> `raft.rpc-connect-timeout: 1000` ms and `raft.rpc-install-snapshot-timeout: 0` (which uses `raft.rpc-timeout`).

For installing and configuring the other two processes, see
[Install/Build HugeGraph-PD](/docs/quickstart/hugegraph/hugegraph-pd/) and
[Install/Build HugeGraph-Store](/docs/quickstart/hugegraph/hugegraph-hstore/).

## 3 Selecting the hstore backend

### 3.1 Graph configuration file

Set the backend in the graph properties file, for example `conf/graphs/hugegraph.properties`:

```ini
backend=hstore
serializer=binary
store=hugegraph
pd.peers=127.0.0.1:8686
```

Notes on those four keys:

- `backend=hstore` selects the adapter. Since 1.7.0 the allowed values are `memory`, `rocksdb`, `hbase` and
  `hstore`. The value is compared case insensitively where the distribution checks it.
- `serializer=binary` is required. Registering the `hstore` backend adds a config space and a store provider
  but no serializer of its own, and the adapter is written against the binary serializer. The built-in default
  of `serializer` is `text`, so this value has to be written out.
- `store=hugegraph` is the namespace part of the name PD sees. Server opens the provider with
  `<graphspace>/<store>` and each backing store appends its own suffix, so PD ends up with one graph entry per
  store: `DEFAULT/hugegraph/g` for graph data and `DEFAULT/hugegraph/m` for the schema store slot.
  `graphspace` defaults to `DEFAULT`, while `g` and `m` are fixed.
- `pd.peers` is the comma separated list of PD gRPC addresses. The adapter reads it from the **graph** config,
  not from `rest-server.properties`, and the graph level metadata connection uses the same value.

If the graph file does not contain `pd.peers`, Server copies the value from `rest-server.properties` into the
graph config while loading the graph, provided that `usePD` is true or the backend is `hstore`. Writing the
key explicitly in the graph file is still the clearer option.

### 3.2 rest-server.properties

```ini
# use pd
usePD=true
pd.peers=127.0.0.1:8686
```

`usePD=true` makes the Server load its metadata from PD at startup. On that path it connects the meta manager
to PD, creates the built-in admin account and the default graph space, loads the graph spaces and services,
creates the internal system graph (always with `backend=hstore`), and loads the graph configs that PD holds.

It is a separate switch from the graph level `backend=hstore`: a graph can use `hstore` with `usePD` left at
its default of `false`, and Server then never opens the PD backed metadata path. The distribution's own test
startup script sets it whenever the backend is `hstore`.

### 3.3 The shipped template

The distribution ships a ready made graph file for this backend at
`conf/graphs/hstore.properties.template`. It matches `hugegraph.properties` except that it sets
`backend=hstore`, leaves `pd.peers=127.0.0.1:8686` uncommented, and carries no memory management block.

The hstore Docker image applies that template for you: it deletes `conf/graphs/hugegraph.properties` and
renames the template over it, so a container starts with the `hstore` backend already selected.

A locally built distribution has the `hstore` provider compiled in by default. The `rocksdb-only` Maven
profile narrows the compiled backend list to `rocksdb`, and a distribution built that way rejects
`backend=hstore` with `Not exists BackendStoreProvider: hstore` after the provider factory check.

## 4 hstore config options

These are the only keys in the `hstore` config space. They belong in the graph properties file.

| config option          | default value | description                                                   |
|------------------------|---------------|---------------------------------------------------------------|
| hstore.partition_count | 0             | Number of partitions, which PD controls partitions based on.   |
| hstore.shard_count     | 0             | Server does not read this option. PD controls replicas via `partition.default-shard-count` in `application.yml`. |
{.fields}

### 4.1 hstore.partition_count

Server sends this number to PD once per graph store, the first time the store is opened, together with the
graph name. A negative value is rejected at that point with
`The value of hstore.partition_count cannot be less than 0.`

How PD reads the number:

- `0`, the default, means let PD decide. For a graph data store PD uses its own cluster wide partition total,
  which it derives from the number of entries in `pd.initial-store-list`, `partition.store-max-shard-count`
  and `partition.default-shard-count`. For the `/m` and `/s` stores it uses a fixed count of `1`.
- A value between `1` and that total is used as is.
- A value above that total is clamped down to it.

The number is applied when the store is first registered with PD, so changing it later in the properties file
does not repartition an existing graph.

### 4.2 hstore.shard_count

`hstore.shard_count` is declared in the `hstore` config space and is accepted in the properties file, but no
code on the Server side reads it in this release: `hstore.partition_count` is the only one of the two the
adapter reads. The replica count in effect is the one PD is configured with,
`partition.default-shard-count` in PD's `application.yml`.

## 5 Other options that only apply in hstore mode

These keys live in the shared `rest-server.properties` and graph properties files, but only take effect, or
only change behavior, when PD and the `hstore` backend are in use. The source column gives the file and line
in an earlier Server snapshot (`2f827d6`); line numbers may have changed on the current main branch.

| config option                | file                   | default        | why it matters with hstore                                                                   | source                       |
|------------------------------|------------------------|----------------|----------------------------------------------------------------------------------------------|------------------------------|
| pd.peers                     | rest-server.properties | 127.0.0.1:8686 | PD addresses used for metadata, service discovery and the system graph                        | `ServerOptions.java:195-201` |
| pd.peers                     | {graph}.properties     | 127.0.0.1:8686 | PD addresses used by the backend adapter itself                                               | `CoreOptions.java:649-654`   |
| usePD                        | rest-server.properties | false          | Whether Server loads its metadata from PD at startup                                          | `ServerOptions.java:401-407` |
| cluster                      | rest-server.properties | hg-test        | Cluster name used as the prefix of every PD metadata key                                      | `ServerOptions.java:187-193` |
| init_store.enabled           | rest-server.properties | true           | Set it to `false` in a PD/Store deployment, where the storage side already owns the metadata  | `ServerOptions.java:382-390` |
| graph.load_from_local_config | rest-server.properties | false | Controls constructor preloading. Application initialization still scans and attempts to load local configurations, so `false` does not block local loading. Restart Server to apply graph configuration changes. | `ServerOptions.java:366-372` |
| auth.graph_store             | rest-server.properties | hugegraph      | The graph that holds auth data, checked against the `hstore` backend when init-store is off   | `ServerOptions.java:602-609` |
| graphspace                   | {graph}.properties     | DEFAULT        | First segment of the graph name PD sees                                                       | `CoreOptions.java:679-685`   |
{.wide .expand}

> [!IMPORTANT]
> **Align the PD metadata namespace (`hg` vs `hg-test`):** Store and graph `pd.cluster` default to `hg`, while Server
> `rest-server.properties` defaults `cluster` to `hg-test`. With `usePD=true`, Server `cluster` determines the metadata namespace;
> with `usePD=false`, the first HStore graph opened binds it using its `pd.cluster`. Match the effective Server value to Store `pd.cluster`.

`init-store.sh` never initializes an `hstore` graph. On the enabled path it scans `conf/graphs` and skips
every graph whose backend is `hstore`. If you turn the whole step off with `init_store.enabled=false`, it
validates instead that the admin account can still be created on the PD startup path: `usePD` has to be true,
the auth graph has to exist locally with backend `hstore`, and `auth.admin_pa` has to be set to an explicit
non-empty value. Otherwise startup fails rather than handing out the public default password.

## 6 How the Server finds the stores

The adapter builds its clients once per process, on the first `hstore` graph it opens:

1. A PD client config from `pd.peers`, with the PD authority credentials and the client side partition cache
   enabled.
2. The process wide PD client.
3. The process wide store client, created from that PD client.

Creating the store client installs a PD backed partitioner as the node provider, partitioner and notifier of
the store client's node manager. That partitioner is the whole of the routing logic:

- **Point and prefix requests** ask PD for the partition that owns the key, take the leader shard of that
  partition and send the request to that store id.
- **Code range scans** walk the partitions by code until the range is covered, producing one target store per
  partition.
- **Whole graph scans** ask PD for the active stores of the graph and fan out to every one of them.
- **Store address lookup** resolves a store id to a host and port through PD.
- **Cache invalidation**: when a store answers that a partition leader moved, the notifier updates the
  partition leader in PD's client cache and invalidates the stale partition entry, so later requests follow
  the new leader.

Because the store list comes from PD rather than from configuration, a store node is added or removed by
starting or stopping it against the same PD cluster. No Server side config change is needed.

## 7 Backend capabilities

`hstore` does not support every query form the local backends do. The differences visible to a user:

| Feature                    | Supported |
|----------------------------|-----------|
| Scan by key prefix         | yes       |
| Scan by key range          | yes       |
| Query with range condition | yes       |
| Query with order by        | yes       |
| Query by page              | yes       |
| OLAP properties            | yes       |
| Task and server vertex     | yes       |
| Scan token                 | no        |
| Query schema by name       | no        |
| Query by label             | no        |
| Query with `in` condition  | no        |
| Query with `contains`      | no        |
| Query with `contains key`  | no        |
| Sort results by input ids  | no        |
| Delete edge by label       | no        |
| Update vertex property     | no        |
| Update edge property       | no        |
| Transaction                | no        |
| Number type                | no        |
| Aggregate property         | no        |
| TTL                        | no        |
{.wide .expand}

Sorting by input ids is off because multi node batch scans group the input keys by store and lose the global
order. Vertex and edge property updates are off because the properties are stored in a single cell.

## 8 Verification

Once the Server is up, the backend metrics endpoint reports the number of stores that PD currently considers
active:

```bash
curl http://localhost:8080/metrics/backend
```

The `nodes` value in the response is the count of active stores PD returns. A `nodes` value of `0` means the
Server reached PD but PD has no store in state `Up`, which usually means the Store nodes have not registered
yet, or registered as `Pending` because they are not in PD's `pd.initial-store-list`.

## 9 Legacy GraphID upgrade preflight

Some 1.7 Store batch PUT/MERGE writes used the reserved `0xFFFE` prefix when a graph had no GraphID mapping. Current 1.8 Store allocates a real ID (including
during Raft replay) without moving old rows, so reads can miss legacy data. Downgrading the JAR cannot undo a persisted mapping. Only some 1.7 databases need
conversion.

Use a matching 1.8 Store package containing both `bin/upgrade-graph-id.sh` and `bin/hugegraph-store-check.sh` (1.7.0 lacks this guard; converter-only builds
lack the checker). Verify both before downtime instead of copying scripts between releases:

```bash
test -x bin/upgrade-graph-id.sh && test -x bin/hugegraph-store-check.sh
```

The startup guard checks retained partition DB versions and latest local snapshots before initializing the Store engine, RocksDB factory, Raft groups, and Store
registration (earlier config loading can still contact PD).
Incompatible incoming snapshots are rejected before installation, without advancing the committed index. The guard
does not convert data or enable rolling upgrades. The converter stops after staging. See the packaged `docs/graphid-offline-upgrade.md` and `PROMPT.md`.

| Condition | Route |
| --- | --- |
| Standalone `backend=rocksdb` | Skip these HStore commands; follow the ordinary backend upgrade on a matched cold copy. |
| HStore with no `0xFFFE` rows | If no conversion has been attempted, pass the stock preflight on every Store and verify inventory before a regular upgrade. |
| Eligible, co-mounted volumes | Run central `--check` and `--stage` on the complete root set; preflight every staged root before cutover. |
| Eligible, separate hosts | Run `--report`, one `--plan`, `--stage-local` per Store, and `--verify` all receipts; preflight every staged root. |
| Populated voter missing registration | Stop at missing-owner output; use `--pd` only when all historical and cold-PD placement rules below hold. |
| Uncertain or ineligible source | Stop. Preserve originals for shared/unknown ownership, competing registrations, mixed rows, post-snapshot writes, partial upgrades, missing voters, or incomplete data. |

### Ownership, `usePD`, and pre-shutdown safety

Control-plane PD always manages HStore cluster metadata, placement, and Raft voters. Server `usePD` (`rest-server.properties`, default `false`) controls
whether Server loads metadata, graph configs, and its internal system graph from PD at startup. It does not disable PD or Store replication, and `usePD=true`
does not imply competing registrations by itself. Changing the flag cannot prove ownership.
The converter refuses a partition DB registered to both the system and a business graph.

Fence clients, stop writers, and disable automatic restarts. Before requesting snapshots, preserve writer and deletion history, including deleted graphs and
system graphs such as `DEFAULT/~sys_graph/g`. A new snapshot can discard older log evidence. Confirm one historical owner and its full backend name
(for example `DEFAULT/hugegraph/g`). If uncertain, stop. Record the read baseline, paths and voters, then stop Server. With 1.7 PD and all voters healthy,
request snapshots on every voter. Where enabled, `curl -fsS http://127.0.0.1:8520/test/snapshot` is asynchronous. Wait for publication and compare the
index, term and voters for each partition.
Stop all Stores. Verify every Store JVM has exited, even if the shutdown script reported success. Then stop PD. Keep a matching immutable cold backup of
PD, Store volumes (data, WAL, Raft logs, snapshots), configs and binaries. Budget space for backups, staged roots, logs, snapshots and compaction.

> [!WARNING]
> If 1.8 has already opened the data, keep that state as evidence and stop. Do not boot an already-stopped 1.7 source or copy whose Raft tail is unverified—not
> even to refresh snapshots or inspect pending deletions—because a post-snapshot `MERGE` may already be in the live DB and starting 1.7 can apply it again.

### Stock offline checker

From the matching 1.8 Store package with Java 17, check every stopped Store using its original effective config and absolute data roots in their original order.
Unlike the converter below, the checker accepts multiple comma-separated roots in one `--data-path` (`hgstore-metadata` is read under the first root); repeated
`--data-path` options are rejected.

```bash
bin/hugegraph-store-check.sh --check \
  --config /srv/hugegraph-store-1.7/conf \
  --data-path /srv/store-data-a,/srv/store-data-b
```

The checker reads `application.yml` and optional `application-pd.yml` without starting Spring, PD, Server or Raft. By default it reads the package's `conf`
directory and resolves relative paths from the Store distribution. Use explicit paths and resolved RocksDB settings. It ignores Spring environment, JSON and
profile overrides, including `SPRING_APPLICATION_JSON`. Pass the container's `HG_STORE_DATA_PATH` via `--data-path`.
For Topling, prepare verified runtime assets, set `TOPLINGDB_ROCKSDB_PROVIDER=topling`, retain `rocksdb.provider=topling` and pass any custom config path via
`TOPLINGDB_EASY_MIGRATE_CONF` (the selected JNI JAR precedes bundled RocksDB classes; never switch providers to mask an asset failure).

Active locks cause refusal, and unapplied Raft logs are not inspected. Missing roots, missing metadata-recorded DBs, incomplete RocksDB directories (no regular
`CURRENT`), or partition/metadata DBs without `LOCK` return exit 2 (Raft snapshots do not need `LOCK`). Startup creates an empty `LOCK` for checkpoints without
one, whereas the checker stays read-only; never fabricate `CURRENT` or move aside an incomplete `hgstore-metadata`. Access errors or files at any configured
root (including secondary roots) block both checker and Store. Even on exit 0, confirm reported DB count, snapshot count, and metadata match inventory (empty
existing roots can return 0 DBs, 0 snapshots, exit 0).

| Result | Meaning and action |
| --- | --- |
| Exit 0 | No incompatible prefix or invalid mapping was found in the inspected persisted DBs and latest snapshots. Verify the inventory and retain backups |
| Exit 2 | Legacy data, invalid mappings, active locks, configuration or I/O problems. Stop the upgrade. Resolve the problem and recheck before upgrading |
| Other nonzero exit | The launcher, JVM or check failed. Always refuse the upgrade |

If exit 2 explicitly reports `Legacy GraphID 0xFFFE`, assess offline conversion below while stopped. Resolve any other errors first.
Exit 0 alone cannot prove ownership, completeness or acceptance. Never combine prefixes.

<span id="offline-conversion-upgrade-graph-idsh"></span>

> [!DETAILS]- Offline conversion (`upgrade-graph-id.sh`)
>
> Run only on an unchanged, verified pre-upgrade 1.7 source with one proven owner, all voters present, matching completed snapshots, and no data entries past the
> snapshot. The converter requires Linux, Bash, Java 17, GNU coreutils, the Store OS account, ordinary RocksDB options, writable parent volumes on the same
> filesystem, and exactly one standard `storage` root per Store (`db`, `raft`, `hgstore-metadata`; no separate DB/Raft paths, multi-root Stores, symlinks, pending
> deletions, or Topling). A partition with legacy rows must have no mapped rows, GraphID mapping, allocator slot or cursor. For a different partition that
> already has an ID, confirm 1.7 allocated it before the first write.
>
> #### A. Co-mounted volumes
>
> Replace the example owner and paths with the verified graph name and all stopped Store roots.
>
> ```bash
> set -eo pipefail
> owner=DEFAULT/hugegraph/g
> roots=(/mnt/a/storage /mnt/b/storage /mnt/c/storage)
> pd=()
> bin/upgrade-graph-id.sh --check "$owner" "${roots[@]}" "${pd[@]}"
> ```
>
> Compare printed `placement` ranges and voters against PD inventory (`data` digests must agree across voters; `Staged` whole-DB digests include local metadata
> and may differ). Do not stage if no legacy keys are found. If `--check` stops on `Missing owner for a nonempty partition`, keep all Stores stopped and rerun
> `--check` with each unchecked root first (always passing all roots) to inspect remaining deletion records offline; never boot a Store to investigate.
>
> Only after a successful check with legacy keys and matching inventory, run the following in the same shell.
>
> ```bash
> bin/upgrade-graph-id.sh --stage "$owner" "${roots[@]}" "${pd[@]}"
> ```
>
> If the requested graph and partition are absent but other records exist, or extra registrations exist, stop. Check the graph and partition ID.
> Do not remove records or use `--pd` to override conflicts.
>
> #### B. Separate hosts
>
> Choose any host with the same tool as coordinator. A Store host can serve both roles. No new service or AI agent is required.
> Use a fresh private `/work/gid` directory and the same `owner` on all hosts. Each report or plan is limited to 64 MiB.
>
> 1. **On each Store host, create a report.** Set a unique `name` (a, b or c). Send each report unchanged to the coordinator.
>
>    ```bash
>    owner=DEFAULT/hugegraph/g
>    name=a
>    bin/upgrade-graph-id.sh --report "$owner" /srv/hg/storage "/work/gid/$name.json"
>    ```
>
> 2. **On the coordinator, create one plan.** Check all reports, ranges and voters. Set `pd` as described below if required. Send the exact plan to each host.
>
>    ```bash
>    owner=DEFAULT/hugegraph/g
>    pd=()
>    bin/upgrade-graph-id.sh --plan "$owner" /work/gid/plan.json /work/gid/{a,b,c}.json "${pd[@]}"
>    ```
>
> 3. **On each Store host, stage locally.** Reuse the variables from step 1. Send each receipt to the coordinator. Keep the original paths in place.
>
>    ```bash
>    bin/upgrade-graph-id.sh --stage-local "$owner" /srv/hg/storage /work/gid/plan.json "/work/gid/$name.ready"
>    ```
>
> 4. **On the coordinator, verify all receipts.** Require exactly one per Store. Stop the entire cutover on a missing, duplicate or mismatched receipt.
>
>    ```bash
>    bin/upgrade-graph-id.sh --verify "$owner" /work/gid/plan.json /work/gid/{a,b,c}.ready
>    ```
> {.steps}
>
> #### Missing registrations on either route
>
> **If only some voters lack registration**, verify the sole historical owner independently. Every populated group needs a registered voter.
> Each affected Store must have the same graph registered in another partition. All voters must agree on data, allocation, membership and snapshot boundary.
>
> Only then replace the empty array before the central check and stage or before planning on the coordinator.
> Use private cold copies from every PD at the same shutdown, for example
> `pd=(--pd /backup/a/pd_data/rocksdb /backup/b/pd_data/rocksdb /backup/c/pd_data/rocksdb)`. Never use live files.
> After startup, confirm PD synchronization restored the registrations.

<span id="staged-check-cutover-rollback-and-acceptance"></span>

> [!DETAILS]- Staged check, cutover, rollback, and acceptance
>
> Require exit 0, `All roots staged` (or complete verified receipts), intact `db`/`raft`/`hgstore-metadata`, original roots untouched, and no `INCOMPLETE` marker
> (absence of a marker alone is not proof). Run the stock checker on every staged root before cutover (hard-linked SSTs are not an independent backup):
>
> ```bash
> root=/srv/hg/storage
> bin/hugegraph-store-check.sh --check --config /srv/hg/conf --data-path "${root}.graphid-1.8"
> ```
>
> On any failure, interruption, or suspected source change, quarantine every staged output outside Store discovery paths and restart from an unchanged, verified
> source. For an authorized cutover, keep traffic fenced, verify paths, volume identities, and unused backup names (no symlinks), rename each original `storage`
> to `storage.1.7` and each `${root}.graphid-1.8` to `storage`. Record renames and sync volumes.
>
> While all switched roots are still mounted together, run `bin/upgrade-graph-id.sh --check "$owner" "${roots[@]}" "${pd[@]}"` on the complete set.
> Require exit 0 and `No legacy graph keys found. Nothing staged.` For separate hosts, retain the verified receipts. Never run a cluster check on one voter.
>
> Restore mounts. Before starting any service, run the stock checker on each installed root with its effective configuration. Require exit 0 and matching DB
> and snapshot counts on both the staged and installed paths.
>
> ```bash
> root=/srv/hg/storage
> bin/hugegraph-store-check.sh --check --config /srv/hg/conf --data-path "$root"
> ```
>
> Start matched 1.8 PDs, Stores, then Servers with original identities. Do not initialize a new graph. Before opening traffic, verify schema, vertex and edge
> IDs, endpoints, properties, indexes, queries, PD sync and follower recovery against the baseline. On a rehearsal copy, test a first write, snapshots and cold
> restart.
>
> If any rename or check fails, keep traffic fenced. Choose rollback by whether **any 1.8 process has started**.
>
> - **Before the first rename**, leave originals in place.
> - **After some or all renames, before startup**, including a failed installed-root check, keep every service stopped. Reverse only this attempt's recorded
>   moves. Where a staged root was activated, move it to a fresh quarantine path first. Restore the matching `storage.1.7` to `storage` on each affected
>   volume. Leave untouched volumes alone. If any path or backup is uncertain, restore the complete matching cold backup.
> - **After startup**, stop the new services and restore the complete matching cold backup, including PD, all Stores, configuration and binaries.
>   Reconcile any post-cutover writes separately. Renaming directories alone cannot undo persisted changes.
>
> Verify the complete original inventory and baseline before reopening traffic.

<span id="last-resort-logical-migration"></span>

> [!DETAILS]- Last-resort logical migration
>
> Use this route only for a complete, readable 1.7 source with known ownership. Keep the originals stopped. **Before starting any backup copy**, prove replay
> is safe. Do not start a copy if a post-snapshot `MERGE` has already reached the DB or if replay safety is uncertain. Isolation cannot prevent double counting.
>
> Restore the matching backup to an isolated host or container with no access to original paths, PD or Store services. Pending deletions can target original
> paths. Keep writers stopped. Before export, compare fresh reads with independent baseline counts, IDs and values. Stop on any discrepancy.
>
> For `DEFAULT` graph space, use compatible HugeGraph-Tools and an empty 1.8 target with independent PD and storage. Each attempt needs a fresh export directory
> and separate empty `--log` directories for backup and restore. Omit `restore --clean`.
>
> 1. **Export.** Save and inspect `backup` output before restore can clear shard logs. Even on exit 0, stop on `Failed to write shard`,
>    `Failed to serialize shards` or entries in `*_failed_shards`, `*_timeout_shards` or `*_limit_exceed_shards`.
> 2. **Before setting `RESTORING`**, compare the files readable by the restore process with the complete export inventory. Verify vertex and edge counts against
>    independent expectations, including expected zero counts. Stop on any missing or extra file or count mismatch.
> 3. **Restore and verify.** Set `RESTORING` to preserve schema IDs. Stop on failed files, failed tasks or `occurs exception`, even on exit 0.
>    Compare restored counts, IDs and data with the export and baseline. Repeat application queries after restart. Return to `NONE` only after acceptance.
> {.steps}
>
> Restore does not undo committed writes. On failure keep traffic off, preserve logs and backup, and use a new empty target for another attempt. A partial
> restore can leave `RESTORING` active. Handle authentication, system/OLAP state, other graph spaces and TTL `ttl_start_time` separately.
