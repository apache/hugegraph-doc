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

### 1 Overview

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

### 2 Prerequisites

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

For installing and configuring the other two processes, see
[Install/Build HugeGraph-PD](/docs/quickstart/hugegraph/hugegraph-pd/) and
[Install/Build HugeGraph-Store](/docs/quickstart/hugegraph/hugegraph-hstore/).

### 3 Selecting the hstore backend

#### 3.1 Graph configuration file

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

#### 3.2 rest-server.properties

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

#### 3.3 The shipped template

The distribution ships a ready made graph file for this backend at
`conf/graphs/hstore.properties.template`. It matches `hugegraph.properties` except that it sets
`backend=hstore`, leaves `pd.peers=127.0.0.1:8686` uncommented, and carries no memory management block.

The hstore Docker image applies that template for you: it deletes `conf/graphs/hugegraph.properties` and
renames the template over it, so a container starts with the `hstore` backend already selected.

A locally built distribution has the `hstore` provider compiled in by default. The `rocksdb-only` Maven
profile narrows the compiled backend list to `rocksdb`, and a distribution built that way rejects
`backend=hstore` with `Not exists BackendStoreProvider: hstore` after the provider factory check.

### 4 hstore config options

These are the only keys in the `hstore` config space. They belong in the graph properties file.

| config option          | default value | description                                                   |
|------------------------|---------------|---------------------------------------------------------------|
| hstore.partition_count | 0             | Number of partitions, which PD controls partitions based on.   |
| hstore.shard_count     | 0             | Number of copies, which PD controls partition copies based on. |
{.td-table--wide}

#### 4.1 hstore.partition_count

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

#### 4.2 hstore.shard_count

`hstore.shard_count` is declared in the `hstore` config space and is accepted in the properties file, but no
code on the Server side reads it in this release: `hstore.partition_count` is the only one of the two the
adapter reads. The replica count in effect is the one PD is configured with,
`partition.default-shard-count` in PD's `application.yml`.

### 5 Other options that only apply in hstore mode

These keys live in the shared `rest-server.properties` and graph properties files, but only take effect, or
only change behavior, when PD and the `hstore` backend are in use. The source column gives the file and line
in the checked Server master commit `2f827d6` where the option is declared.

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
{.td-table--wide}

`init-store.sh` never initializes an `hstore` graph. On the enabled path it scans `conf/graphs` and skips
every graph whose backend is `hstore`. If you turn the whole step off with `init_store.enabled=false`, it
validates instead that the admin account can still be created on the PD startup path: `usePD` has to be true,
the auth graph has to exist locally with backend `hstore`, and `auth.admin_pa` has to be set to an explicit
non-empty value. Otherwise startup fails rather than handing out the public default password.

### 6 How the Server finds the stores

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

### 7 Backend capabilities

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

Sorting by input ids is off because multi node batch scans group the input keys by store and lose the global
order. Vertex and edge property updates are off because the properties are stored in a single cell.

### 8 Verification

Once the Server is up, the backend metrics endpoint reports the number of stores that PD currently considers
active:

```bash
curl http://localhost:8080/metrics/backend
```

The `nodes` value in the response is the count of active stores PD returns. A `nodes` value of `0` means the
Server reached PD but PD has no store in state `Up`, which usually means the Store nodes have not registered
yet, or registered as `Pending` because they are not in PD's `pd.initial-store-list`.

### 9 Legacy GraphID upgrade preflight

Some 1.7 Store batch writes use the reserved `FFFE` prefix when a graph has no ID mapping. Allocating a real GraphID does not move those rows,
so newer reads can miss old data. Raft replay can also trigger allocation. Only some 1.7 databases need conversion.

> [!NOTE]
> [Apache HugeGraph #3473](https://github.com/apache/hugegraph/pull/3473) proposes a startup guard and a separate offline checker.
> Verify both in your Store build before relying on them. Released 1.7.0 lacks this protection.

The proposed guard checks retained partition DB versions and latest local snapshots before Store registration and Raft startup.
Legacy rows, invalid mappings or unreadable databases block startup. Configuration loading can still contact PD.
Incoming snapshots are checked before installation. Rejection leaves the committed index unchanged.
The guard does not convert data or enable rolling upgrades of affected Stores.

#### Offline check before startup

Before the first 1.8 startup, stop application and background writes and disable automatic restarts.
If 1.8 has already opened the data, preserve that state and recover a pre-upgrade copy as described below before taking new snapshots.
Record the original paths, partition and voter inventory and a read baseline.
Before requesting snapshots, preserve the write and delete history needed to establish ownership, including deleted graphs and system graphs.
New snapshots can remove older log evidence. If ownership is unclear, stop and investigate before proceeding.
Stop Server and request 1.7 snapshots while PD and the voters are healthy.
Wait for a new snapshot on every voter. For each partition, compare the published index, term and voter set.
Then stop all Stores, followed by PD.
Keep a verified, matching cold backup of PD, Store data, WAL, Raft logs, snapshots and configuration, including Server settings.

Run from a Store distribution containing the checker, using Java 17 selected through `JAVA_HOME` or `PATH`.
For each stopped Store, replace the example paths with its **original effective configuration and absolute 1.7 data roots in their original order**.
The checker looks for `hgstore-metadata` under the first root. Supply multiple roots in one comma-separated `--data-path` argument.
Repeated options are rejected.

```bash
bin/hugegraph-store-check.sh --check \
  --config /srv/hugegraph-store-1.7/conf \
  --data-path /srv/store-data-a,/srv/store-data-b
```

The default `--config` points to the checker's own `conf`. Even with the old configuration, relative data paths resolve from the checker's distribution.
The command reads `application.yml` followed by `application-pd.yml` when present.
It starts no Spring context, PD, Server or Raft node and creates no inspected DB.
It does not automatically apply Spring environment, JSON or profile overrides. For example, pass a container's `HG_STORE_DATA_PATH` explicitly through
`--data-path`; the entrypoint's `SPRING_APPLICATION_JSON` is not applied. Configuration files must also contain the resolved effective RocksDB settings.

For Topling, prepare the verified runtime assets first, set `TOPLINGDB_ROCKSDB_PROVIDER=topling`,
and retain `rocksdb.provider=topling` in effective configuration.
The checker shares the Store launcher's runtime selector, and the selected JNI JAR precedes the bundled standard RocksDB classes.
Missing or unverified assets fail the check. If the check needs a custom Topling configuration, set
`TOPLINGDB_EASY_MIGRATE_CONF` to its absolute path. The default is `conf/toplingdb.yaml` in the checker distribution.
Do not switch providers to treat an asset failure as a pass.

Check every stopped Store. Active DB locks cause refusal; a separate read-only process also cannot see a running Store's unflushed memtables.
The scope includes configured data roots, retained DB versions, each partition's latest local snapshot and other recorded storage locations.
It seeks `FFFE` per column family and validates GraphID metadata instead of scanning every business row
or invoking the normal opener that can prune old versions. It does not inspect unapplied Raft log entries.
A missing root, a partition in metadata with no matching DB, or an incomplete RocksDB directory causes exit 2.
A partition or metadata database without a `LOCK` file also causes exit 2. The checker does not require `LOCK` files for Raft snapshots.
The checker and Store both refuse to proceed if any configured root is inaccessible or is a file. This includes secondary roots.
Check mounts and permissions before retrying. Startup can clean up stale locations, so it cannot substitute for the offline check.

**Even with exit 0**, compare the reported DB and latest snapshot counts and metadata presence with the original inventory.
Verify paths and partition ownership independently. Existing empty roots can return zero DBs and zero snapshots with exit 0.
If nothing was inspected or the inventory differs, stop, verify the roots and configuration and repeat the check.

| Result | Meaning and action |
| --- | --- |
| Exit 0 | No incompatible prefix or invalid mapping was found in the inspected persisted DBs and latest snapshots. Verify the inventory and retain backups |
| Exit 2 | Legacy data, invalid mappings, active locks, configuration or I/O problems. Stop the upgrade. Resolve the problem and recheck before upgrading |
| Other nonzero exit | The launcher, JVM or check failed. Always refuse the upgrade |

Exit 0 does not establish historical ownership, backup completeness or acceptance of the whole upgrade, and never authorizes merging prefixes.

#### Upgrade and migration

After a complete, clean check, follow normal upgrade validation. No GraphID conversion is needed for this issue.
If the checker or startup reports `FFFE`, stop the upgrade and preserve every copy. If 1.8 has already opened the data,
work from an isolated copy of a verified pre-upgrade 1.7 backup. Replacing the JAR cannot undo a persisted mapping.

Establish historical ownership from backups, original input and write/delete history, including deleted and system graphs.
A single graph today cannot prove ownership of shared rows. Never merge prefixes, assign all rows by guesswork or edit individual replicas.
Resolve uncertain ownership or mixed data first. Overwritten or deleted values require another copy.

##### Logical migration with HugeGraph-Tools

Leave the originals stopped. Restore the verified backup to an isolated host or container with no access to the original data or Raft paths,
PD or Store services. Start the 1.7 copy with application writes disabled. A pending deletion recorded in the copy can target an original path.
Repeat the baseline reads on that copy. Compare the results with independent input records or backups to confirm all expected data is readable.
An export cannot recover rows the source no longer returns. If you cannot confirm completeness, stop and recover a trusted source before exporting.
Use a new, empty 1.8 target with its own PD, Store paths and identities.
Use Tools compatible with both versions and configure authentication for each endpoint as required by that build.
Keep application writes stopped throughout. Export does not provide a snapshot across requests.
For a graph in the `DEFAULT` graph space, use fresh, empty backup and log directories for each attempt.

```bash
bin/hugegraph --url http://old-1.7:8080 --graph hugegraph backup \
  --directory /safe-backup/hugegraph --log /safe-backup/export-log \
  --huge-types all --format json --compress false --thread-num 1
```

Even after exit 0, inspect the `*_failed_shards`, `*_timeout_shards` and `*_limit_exceed_shards` files under `--log`.
Stop if any of them lists a shard.
With Tools 1.7.0, also check the backup output. Stop if it contains `Failed to write shard` or `Failed to serialize shards`,
even if no failure report was created.
Before restoring, compare the files visible to the restore process with the export inventory.
Check vertex and edge counts against independent records, including any expected zero counts.
Verify separate recovery for authentication, system state and TTL semantics. Other graph spaces need a graph-space-aware procedure.
Only after validation, put the empty target graph in `RESTORING` mode to preserve schema IDs.
Stop if either command fails.

```bash
bin/hugegraph --url http://new-1.8:8080 --graph hugegraph graph-mode-set --graph-mode RESTORING &&
  bin/hugegraph --url http://new-1.8:8080 --graph hugegraph restore \
  --directory /safe-backup/hugegraph --log /safe-backup/restore-log \
  --huge-types all --thread-num 1
```

Review restore output for failed files or tasks, including messages containing `occurs exception`.
Even after exit 0, compare restored vertex and edge counts with the export inventory before continuing.
On failure, keep traffic off, retain the backup and logs and retry with a fresh empty target. A partial restore can leave `RESTORING` active.
Keep traffic paused. After the acceptance checks below pass, return the target to `NONE` before reopening it.

```bash
bin/hugegraph --url http://new-1.8:8080 --graph hugegraph graph-mode-set --graph-mode NONE
```

##### Proposed offline conversion

[Apache HugeGraph #3430](https://github.com/apache/hugegraph/pull/3430) proposes a separate `upgrade-graph-id.sh` converter.
Verify availability and follow that build's layout and staging instructions. Use only an unchanged pre-upgrade 1.7 source with
one proven historical owner of `FFFE`, all voters present, matching completed snapshots per partition and no pending data in the Raft log.
A valid mapped partition can remain unchanged alongside another partition containing only legacy rows.
An affected partition must have **no mapped rows, GraphID mapping, allocator slot or cursor**.

Use the converter's `--check` on all stopped Store roots in one invocation. Do not use one invocation per replica.
It supports a single standard RocksDB `storage` root per Store, with `db`, `raft` and `hgstore-metadata`.
Follow the converter design for its other layout limits. If the check reports data beyond the snapshot, stop.

The check stops at the first error. If it reports `Missing owner for a nonempty partition`, later roots may still have unchecked deletion records.
Keep all Stores stopped. Before any restart, repeat `--check` with each unchecked root first, including **all** roots each time.
If a deletion is pending or another error occurs, inspect the paths offline. Do not start the Store to investigate.
A deletion check alone does not establish eligibility for conversion.

After a successful eligibility check and backup verification, run `--stage` once with the same complete root set.
Require exit 0, the final `All roots staged` message and a complete set of sibling roots with no `INCOMPLETE` marker.
A missing marker alone does not establish success. If staging fails or the source changes, keep services stopped, quarantine
every staged output outside Store discovery paths, and start over from an unchanged, verified source.
Keep services stopped. Compare every staged root with the PD inventory and switch only the complete set.
Before startup, run `bin/upgrade-graph-id.sh --check` once with the verified graph name and **all** switched roots.
Require exit 0 and the message `No legacy graph keys found. Nothing staged.`
Then run `bin/hugegraph-store-check.sh --check` separately for each stopped Store using its effective configuration and data roots.
Require exit 0 for each Store and verify its inventory as described above.

Check every target directory before switching. If a check fails before the first rename, leave the original directories in place.
For a partial switch, keep services stopped and undo only the renames confirmed to belong to this attempt.
On each affected volume, move any activated `storage` to a fresh quarantine path before renaming `storage.1.7` back to `storage`.
An existing `storage.1.7` may be from an earlier upgrade. If in doubt, restore the independent cold backup.

##### Acceptance and rollback

Before enabling traffic, compare schema and IDs, vertex and edge IDs, endpoints, properties, indexes and application queries against the baseline.
Repeat after snapshot and restart, and verify follower recovery in replicated deployments.
If rollback is needed before writes resume, stop the candidate and restore the matching 1.7 PD, all Store roots, configuration and binaries.
Verify the baseline again. Once the target accepts writes, reconcile those changes separately before returning to the source.
