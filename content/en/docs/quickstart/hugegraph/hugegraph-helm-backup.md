---
title: "Back Up and Restore HugeGraph with SeaTunnel"
linkTitle: "SeaTunnel Backup & Restore"
weight: 6
search_keywords: [HugeGraph backup, HugeGraph restore, SeaTunnel backup, graph export, graph import, Helm backup, HStore backup]
---

This guide shows how to use the optional SeaTunnel engine shipped with `hugegraph-helm` to export an entire HugeGraph graph to JSON files and restore it into a
new empty graph.

![Export a HugeGraph graph per label via SeaTunnel into JSON files, archive off-cluster, restore in order into an empty graph, and verify](/images/helm-seatunnel-backup.png)

> [!NOTE]
> **Scope and backup boundaries**
> - **Supported topologies**: Both single-node RocksDB and distributed HStore deployments use the Server REST API and follow the same export/restore workflow (target graph creation payloads differ by backend; see section 4.1).
> - **Logical backup**: This procedure saves the graph Schema, vertices and edges only. It does not cover PD metadata, Raft membership, Store persistent volumes or deployment manifests. For volume-level disaster recovery and component recovery boundaries, see [Kubernetes operations](./hugegraph-helm-operations.md#7-disaster-recovery).
> - **Operator responsibilities**: The Helm Chart deploys the long-running SeaTunnel engine service, not a backup CronJob, schedule or backup volume. Scheduling, retention policies and off-cluster archiving remain operator tasks.
> - **Command conventions**: Commands below assume the Helm release and namespace are both `hugegraph`. The [copy-schema.py](https://github.com/apache/hugegraph/blob/master/helm/hugegraph/examples/seatunnel/clone/copy-schema.py) helper used in section 4.1 lives under `helm/hugegraph/examples/seatunnel/clone/` in `apache/hugegraph`; if you unpacked the Chart with `helm pull --untar`, replace the prefix `helm/hugegraph/` with `hugegraph-helm/`.

## 1 Prepare the SeaTunnel engine {#1-prepare-the-engine}

Enable SeaTunnel in your release first. Follow [section 6 of the Helm deployment guide](./hugegraph-helm.md#6-start-seatunnel) to enable standalone or cluster
mode, then confirm that the SeaTunnel Pods and Service are ready:

```bash
kubectl -n hugegraph get pods -l app.kubernetes.io/component=seatunnel
kubectl -n hugegraph get svc hugegraph-seatunnel
```

Before running backup jobs, note two runtime behaviors:

- **Job submission**: Every job in this guide executes `/opt/seatunnel/bin/seatunnel.sh --master cluster` inside a SeaTunnel Pod, submitting the task to the long-running Zeta engine.
- **Credential injection**: The Chart automatically injects `HG_HOST`, `HG_PORT`, `HG_PROTOCOL`, `HG_USERNAME` and `HG_PASSWORD` for the same release into the engine environment. Export job configs reference them as `${HG_HOST}` and so on, keeping plaintext credentials out of job files.

> [!WARNING]
> **Files written inside SeaTunnel containers are ephemeral.**
> In cluster mode, a job can execute on any SeaTunnel Pod and writes output to that container's local filesystem. Because the Chart mounts no persistent volume
> (PVC) on SeaTunnel by default, container files vanish whenever a Pod is replaced. Copy exported files out of every SeaTunnel Pod immediately after export finishes.

## 2 Export a graph {#2-export-a-graph}

The SeaTunnel HugeGraph Sink applies every entry in `mappings` to every incoming row of a job. Combining multiple labels in one job causes rows from one label to
be processed by another label's mapping, failing with an endpoint label mismatch.

To keep export and restore aligned, split the work by label. A graph with *v* vertex labels and *e* edge labels requires *v + e* export jobs and the same number
of restore jobs.

### 2.1 Connect to the Server and save Schema {#2-1-save-schema}

If the Server is only reachable inside the cluster, start a port-forward to a **single Server Pod** in a separate terminal (section 4 also requires targeting a
single Server instance when copying Schema):

```bash
SERVER_POD=$(kubectl -n hugegraph get pod -l app.kubernetes.io/component=server \
  -o jsonpath='{.items[0].metadata.name}')
kubectl -n hugegraph port-forward "pod/$SERVER_POD" 8082:8080
```

Set the connection URL and credentials in your working terminal, create fresh per-run directories (isolating each backup from previous runs), and save the source
graph Schema atomically to `schema.json`:

```bash
export HG_URL=http://127.0.0.1:8082
export HG_USERNAME=<user>
export HG_PASSWORD=<password>
BACKUP_DIR=$(mktemp -d ./graph_a-backup.XXXXXXXX) &&
  EXPORT_JOBS=$(mktemp -d ./graph_a-export.XXXXXXXX) &&
  EXPORT_STAGE="/tmp/${EXPORT_JOBS##*/}" &&
curl -fsS -u "$HG_USERNAME:$HG_PASSWORD" \
  "$HG_URL/graphspaces/DEFAULT/graphs/graph_a/schema" > "$BACKUP_DIR/schema.json.tmp" && \
  mv "$BACKUP_DIR/schema.json.tmp" "$BACKUP_DIR/schema.json"
```

Writing to a temporary file before moving prevents a failed request from truncating an existing `schema.json`. The saved `schema.json` captures all property keys,
vertex labels, edge labels and indexes at backup time, allowing you to reconstruct the exact archived Schema even if the source graph later changes or is deleted.

### 2.2 Write per-label export jobs {#2-2-write-export-jobs}

Create one `.conf` file per vertex label and edge label under `$EXPORT_JOBS`. Below are templates for a vertex label (`person`) and an edge label (`knows`):

```groovy {tab="Vertex export (vertices_person.conf)"}
env { job.mode = BATCH, parallelism = 1 }
source {
  HugeGraph {
    host = ${HG_HOST}
    port = ${HG_PORT}
    protocol = ${HG_PROTOCOL}
    graph_space = "DEFAULT"
    graph_name = "graph_a"
    username = ${HG_USERNAME}
    password = ${HG_PASSWORD}
    label = "person"
    label_type = VERTEX
    page_size = 1000
    time_zone = UTC
  }
}
sink {
  LocalFile {
    path = "__STAGE__/vertices/person"
    file_format_type = "json"
    single_file_mode = true
    have_partition = false
  }
}
```

```groovy {tab="Edge export (edges_knows.conf)"}
env { job.mode = BATCH, parallelism = 1 }
source {
  HugeGraph {
    host = ${HG_HOST}
    port = ${HG_PORT}
    protocol = ${HG_PROTOCOL}
    graph_space = "DEFAULT"
    graph_name = "graph_a"
    username = ${HG_USERNAME}
    password = ${HG_PASSWORD}
    label = "knows"
    label_type = EDGE
    page_size = 1000
    time_zone = UTC
  }
}
sink {
  LocalFile {
    path = "__STAGE__/edges/knows"
    file_format_type = "json"
    single_file_mode = true
    have_partition = false
  }
}
```

Note three points when authoring export jobs:

- **Container output path**: `LocalFile.path` resolves inside the SeaTunnel container and must be writable there. Organizing outputs under `<backup-dir>/vertices/<label>` and `<backup-dir>/edges/<label>` keeps restore paths consistent.
- **Reserved columns**: The HugeGraph Source emits reserved columns automatically (`~id` and `~label` for vertices, plus `~source_id`, `~source_label`, `~target_id` and `~target_label` for edges); do not declare `schema.fields` on the Source.
- **Graphs with many labels**: You can iterate over `vertexlabels` and `edgelabels` in `$BACKUP_DIR/schema.json` to generate these per-label `.conf` files automatically.

> [!WARNING]
> **Keep `single_file_mode = true` and the default file name.**
> Combining `is_enable_transaction = false` with a custom `file_name_expression` disables staging files. If a job fails partway through, it leaves behind a
> truncated file whose name gives no indication that the export is incomplete.

### 2.3 Run export jobs {#2-3-run-export-jobs}

Pause writes to the source graph while exporting. Every job paginates through the Server using `page_size` without a shared transaction across labels; concurrent
writes can leave newly added vertices in the backup without their corresponding edges.

1. **Stage the export jobs**. Keep `__STAGE__` in each template. The commands below substitute a unique Pod path for this run.
   Stop if any command fails. Keep the Pod list for collection in section 3.

   ```bash
   (
     set -euo pipefail
     kubectl -n hugegraph get pods -l app.kubernetes.io/component=seatunnel \
       -o jsonpath='{range .items[*]}{.metadata.name}{"\n"}{end}' | sort > "$EXPORT_JOBS/pods"
     [ -s "$EXPORT_JOBS/pods" ]
     while read -r pod; do
       kubectl -n hugegraph exec "$pod" -- mkdir "$EXPORT_STAGE"
     done < "$EXPORT_JOBS/pods"
     mkdir "$EXPORT_JOBS/ready"
     for job in "$EXPORT_JOBS"/*.conf; do
       sed "s|__STAGE__|$EXPORT_STAGE|g" "$job" > "$EXPORT_JOBS/ready/${job##*/}"
     done
     POD=$(head -n 1 "$EXPORT_JOBS/pods")
     kubectl -n hugegraph cp "$EXPORT_JOBS/ready/." "$POD:$EXPORT_STAGE"
   )
   ```

1. **Run all vertex export jobs**:

   ```bash
   POD=$(head -n 1 "$EXPORT_JOBS/pods")
   kubectl -n hugegraph exec "$POD" -- sh -c '
     for job in "$1"/vertices_*.conf; do
       [ -e "$job" ] || continue
       /opt/seatunnel/bin/seatunnel.sh --master cluster --config "$job" || exit 1
     done' sh "$EXPORT_STAGE"
   ```

   A successful job prints `Total Read Count`, `Total Write Count` and `Total Failed Count`, ending with `end with state FINISHED`.
   If a job ends with `end with state FAILED` without a connector error, the usual cause is a transient checkpoint `Aggregate commit error`. Do not reuse partial
   output: remove that label's output directory on every SeaTunnel Pod and rerun that single job.

1. **Run all edge export jobs**: Repeat the previous command with `edges_*.conf` in place of `vertices_*.conf`.
{.steps}

## 3 Collect and archive backup files {#3-collect-the-files}

In cluster mode, exported files are spread across whichever SeaTunnel Pods ran each job. Pull only the `vertices` and `edges` directories from every Pod into
this run's fresh `$BACKUP_DIR` so the freshly saved `schema.json` from section 2.1 cannot be overwritten:

```bash
(
  set -euo pipefail
  kubectl -n hugegraph get pods -l app.kubernetes.io/component=seatunnel \
    -o jsonpath='{range .items[*]}{.metadata.name}{"\n"}{end}' | sort | diff "$EXPORT_JOBS/pods" -
  [ -s "$EXPORT_JOBS/pods" ]
  while read -r pod; do
    for kind in vertices edges; do
      state=$(kubectl -n hugegraph exec "$pod" -- sh -c '
        [ -d "$1" ] || exit 1
        if [ -d "$1/$2" ]; then
          echo present
        elif [ ! -e "$1/$2" ]; then
          echo absent
        else
          exit 1
        fi' sh "$EXPORT_STAGE" "$kind")
      case "$state" in
        absent) continue ;;
        present) mkdir -p "$BACKUP_DIR/$kind" ;;
        *) exit 1 ;;
      esac
      kubectl -n hugegraph cp "$pod:$EXPORT_STAGE/$kind/." "$BACKUP_DIR/$kind/"
    done
  done < "$EXPORT_JOBS/pods"

  python3 - "$BACKUP_DIR" <<'PY'
import json
import sys
from pathlib import Path

root = Path(sys.argv[1])
schema = json.loads((root / "schema.json").read_text(encoding="utf-8"))
for kind, key in (("vertices", "vertexlabels"), ("edges", "edgelabels")):
    parent = root / kind
    folders = {p.name: p for p in parent.iterdir() if p.is_dir()} if parent.is_dir() else {}
    for label in schema[key]:
        name = label["name"]
        if name not in folders:
            sys.exit(f"Missing label directory: {kind}/{name}")
        files = [p for p in folders[name].iterdir() if p.suffix == ".json"]
        rows = 0
        for path in files:
            with path.open("rb") as stream:
                rows += sum(1 for _ in stream)
        print(f"{kind}/{name}: {len(files)} files, {rows} rows")
PY
)
```

A Pod may have no output for a label. After collecting from all Pods, the Python 3 check requires a directory for every vertex and edge label in
`schema.json`. Keep empty directories for labels with zero records. Section 4 needs those paths to run the restore jobs.

If the Pod list changes or any command fails, stop and repeat the backup in a fresh directory. Compare the reported row counts with the source counts
from the same write pause before archiving. Once verified, remove only `$EXPORT_STAGE` from each Pod.

## 4 Restore into an empty graph {#4-restore-into-an-empty-graph}

Execute the restore strictly in this order: **create an empty target graph → restore Schema (preserving internal Schema IDs) → import vertices → import edges**.

Preserving internal Schema IDs is essential. For `PRIMARY_KEY` vertex labels, HugeGraph encodes the vertex label's internal ID into the vertex ID (for example
`1:marko`). If the target label receives a different internal ID, restored vertex IDs will change and every edge endpoint will fail to match.

### 4.1 Create the target graph and restore Schema {#4-1-copy-schema}

> [!WARNING]
> **With multiple Server replicas, target a single Server Pod when restoring Schema.**
> `RESTORING` mode is held in memory per Server instance. Sending requests through a multi-replica Service or load balancer can route the mode switch and
> subsequent Schema writes to different replicas, causing `copy-schema.py` to fail with `Target graph must be in NONE mode` or `Schema comparison failed` and
> leaving the target graph incomplete.
>
> Ensure `HG_URL` points to the **single Server Pod** port-forwarded in section 2.1. If a copy fails, prefer retrying with a new target graph name; before reusing
> the same graph name on a multi-Server cluster, stop writes and tasks and confirm deletion on every Server first (see [Graphs REST API](/docs/clients/restful-api/graphs/)).
> Do not pre-set `RESTORING` mode across Pods, because `copy-schema.py` rejects any non-`NONE` mode or non-empty Schema at startup.

Reusing `HG_URL`, `HG_USERNAME` and `HG_PASSWORD` from section 2.1, create the empty target graph `graph_b` according to your backend:

```bash {tab="Distributed HStore (Helm)"}
curl -fsS -u "$HG_USERNAME:$HG_PASSWORD" -H 'Content-Type: application/json' \
  -X POST "$HG_URL/graphspaces/DEFAULT/graphs/graph_b" -d '{}'
```

```bash {tab="Single-node RocksDB"}
# Use org.apache.hugegraph.HugeFactory when authentication is disabled;
# ensure data_path and wal_path do not collide with existing graphs.
curl -fsS -u "$HG_USERNAME:$HG_PASSWORD" -H 'Content-Type: application/json' \
  -X POST "$HG_URL/graphspaces/DEFAULT/graphs/graph_b" -d '{
    "gremlin.graph": "org.apache.hugegraph.auth.HugeFactoryAuthProxy",
    "backend": "rocksdb",
    "serializer": "binary",
    "store": "graph_b",
    "rocksdb.data_path": "./rks-data-graph_b",
    "rocksdb.wal_path": "./rks-data-graph_b"
  }'
```

**When the source graph is still online and its Schema matches `$BACKUP_DIR/schema.json`**, you can copy the Schema directly with
[copy-schema.py](https://github.com/apache/hugegraph/blob/master/helm/hugegraph/examples/seatunnel/clone/copy-schema.py):

```bash
export HG_SOURCE_GRAPH_URL=$HG_URL/graphspaces/DEFAULT/graphs/graph_a
export HG_TARGET_GRAPH_URL=$HG_URL/graphspaces/DEFAULT/graphs/graph_b
export HG_SOURCE_USERNAME=$HG_USERNAME
export HG_TARGET_USERNAME=$HG_USERNAME
export HG_SOURCE_PASSWORD=$HG_PASSWORD
export HG_TARGET_PASSWORD=$HG_PASSWORD

python3 helm/hugegraph/examples/seatunnel/clone/copy-schema.py \
  --source "$HG_SOURCE_GRAPH_URL" --target "$HG_TARGET_GRAPH_URL"
```

On success, the script outputs `{"schema_equal": true, "ids_preserved": true, ...}`:

- **Credential variables**: `copy-schema.py` reads only `HG_SOURCE_USERNAME` and `HG_TARGET_USERNAME`, defaulting both to `admin`. Export both explicitly when using a non-`admin` account to avoid HTTP 401.
- **How it works**: The script switches the target graph to `RESTORING` mode, creates `propertykeys`, `vertexlabels`, `edgelabels` and `indexlabels` (with `rebuild: false`), verifies the normalized Schema, and returns the graph to `NONE` mode.
- **What `ids_preserved` means**: It confirms that internal **Schema IDs** were preserved; vertex ID preservation depends on each label's `idStrategy` (see [Limits](#6-limits)).

> [!TIP]
> **When the source graph is unavailable or its Schema has changed since backup, treat `$BACKUP_DIR/schema.json` as authoritative.**
> `copy-schema.py` reads the live source graph's current Schema. To reproduce the archived Schema instead, import `$BACKUP_DIR/schema.json` into `graph_b`
> against a single Server Pod: switch `graph_b` to `RESTORING` mode, POST each section in order to `/schema/propertykeys`, `/schema/vertexlabels`,
> `/schema/edgelabels` and `/schema/indexlabels` (removing `status` and `index_labels`, and setting `rebuild: false` on indexes), then switch back to `NONE` mode
> before running the restore jobs.

### 4.2 Write per-label restore jobs {#4-2-write-restore-jobs}

Create a separate job directory and Pod path for each restore, even when reusing the same archive.

```bash
RESTORE_JOBS=$(mktemp -d ./graph_b-restore.XXXXXXXX) &&
  RESTORE_STAGE="/tmp/${RESTORE_JOBS##*/}"
```

Write one restore job per vertex and edge label under `$RESTORE_JOBS`. `LocalFile` requires an explicit `schema { fields { ... } }` block for JSON files.
Match the field types to the SeaTunnel 3.0.0 HugeGraph connector mapping below.

| HugeGraph property type / reserved column | SeaTunnel `schema.fields` type | Notes |
|---|---|---|
| `"~id"`, `"~label"`, `"~source_id"`, `"~source_label"`, `"~target_id"`, `"~target_label"` | `string` | Quote reserved column names and declare as `string` |
| `TEXT`, `UUID`, `OBJECT` | `string` | Strings, UUIDs and generic object values |
| `BLOB` | `bytes` | Binary values |
| `BOOLEAN` | `boolean` | Boolean values |
| `BYTE` | `tinyint` | 8-bit signed integer |
| `INT` | `int` | 32-bit signed integer |
| `LONG` | `long` | 64-bit signed integer |
| `FLOAT` / `DOUBLE` | `float` / `double` | Floating-point numbers |
| `DATE` | `timestamp` | Declaring `string` fails with `Type mismatch` |
| Multi-valued (`LIST` or `SET` cardinality) | `array<T>` | `T` is the element type, e.g. `array<string>` |

Below are templates for restoring a `PRIMARY_KEY` vertex label (`person`) and a `MULTIPLE` edge label (`knows` with sort key `since`):

```groovy {tab="Vertex restore (vertices_person.conf)"}
env { job.mode = BATCH, parallelism = 1 }
source {
  LocalFile {
    path = "__STAGE__/vertices/person"
    file_format_type = "json"
    schema { fields {
      "~id" = string
      "~label" = string
      "name" = string
      "age" = int
      "created" = timestamp
    } }
  }
}
sink {
  HugeGraph {
    host = ${HG_TARGET_HOST}
    port = ${HG_TARGET_PORT}
    protocol = ${HG_TARGET_PROTOCOL}
    graph_space = "DEFAULT"
    graph_name = "graph_b"
    username = ${HG_TARGET_USERNAME}
    password = ${HG_TARGET_PASSWORD}
    schema_save_mode = ERROR_WHEN_SCHEMA_NOT_EXIST
    check_vertex = true
    batch_failure_fallback = false
    batch_size = 200
    mappings = [
      {
        type = VERTEX
        label = "person"
        timeZone = UTC
        idStrategy = PRIMARY_KEY
        idFields = ["name"]
        properties = ["name", "age", "created"]
      }
    ]
  }
}
```

```groovy {tab="Edge restore (edges_knows.conf)"}
env { job.mode = BATCH, parallelism = 1 }
source {
  LocalFile {
    path = "__STAGE__/edges/knows"
    file_format_type = "json"
    schema { fields {
      "~id" = string
      "~label" = string
      "~source_id" = string
      "~source_label" = string
      "~target_id" = string
      "~target_label" = string
      "since" = timestamp
    } }
  }
}
sink {
  HugeGraph {
    host = ${HG_TARGET_HOST}
    port = ${HG_TARGET_PORT}
    protocol = ${HG_TARGET_PROTOCOL}
    graph_space = "DEFAULT"
    graph_name = "graph_b"
    username = ${HG_TARGET_USERNAME}
    password = ${HG_TARGET_PASSWORD}
    schema_save_mode = ERROR_WHEN_SCHEMA_NOT_EXIST
    check_vertex = true
    batch_failure_fallback = false
    batch_size = 200
    mappings = [
      {
        type = EDGE
        label = "knows"
        timeZone = UTC
        frequency = MULTIPLE
        sortKeys = ["since"]
        sourceConfig { label = "person", idFields = ["~source_id"] }
        targetConfig { label = "person", idFields = ["~target_id"] }
        properties = ["since"]
      }
    ]
  }
}
```

Note five points when authoring restore configs:

- **Disable silent row skipping (`batch_failure_fallback = false`)**: SeaTunnel 3.0.0 defaults to `batch_failure_fallback = true` (skipping up to `max_insert_errors = 500` failed records while still ending `FINISHED`). Keep `batch_failure_fallback = false` so write errors fail the job immediately.
- **Vertex `idStrategy` and `idFields`**: Set `idFields` to the primary-key property names for `PRIMARY_KEY` labels, or `["~id"]` for `CUSTOMIZE_NUMBER`, `CUSTOMIZE_STRING` and `CUSTOMIZE_UUID` labels. Check `$BACKUP_DIR/schema.json` beforehand for `AUTOMATIC` vertex labels: restoring them allocates new IDs on the target and causes referencing edges to fail with `Invalid vertex id` (see [Limits](#6-limits)).
- **`sortKeys` on `MULTIPLE` edges**: Always include `sortKeys` when `frequency = MULTIPLE`, otherwise parallel edges between the same vertex pair overwrite one another. Omit `sortKeys` for `SINGLE` edges.
- **Target environment variables**: Restore jobs connect via `${HG_TARGET_*}`, which the Helm Chart does not inject automatically. Export them inside the same shell that runs `seatunnel.sh`, or configure them in `seatunnel.env`.
- **Graphs with many labels**: You can script generation of these `.conf` files from `propertykeys`, `vertexlabels` and `edgelabels` in `$BACKUP_DIR/schema.json` using the type table above.

### 4.3 Distribute backup files and run restore jobs {#4-3-run-restore-jobs}

In cluster mode, `LocalFile` reads from the Pod running the job. Distribute the data and configs to every SeaTunnel Pod before importing vertices and edges.
After verification, remove only `$RESTORE_STAGE` from each Pod.

1. **Stage the restore jobs**. Keep `__STAGE__` in each template. The commands below substitute this restore's Pod path. Stop if any command fails.

   ```bash
   (
     set -eu
     kubectl -n hugegraph get pods -l app.kubernetes.io/component=seatunnel \
       -o jsonpath='{range .items[*]}{.metadata.name}{"\n"}{end}' > "$RESTORE_JOBS/pods"
     [ -s "$RESTORE_JOBS/pods" ]
     mkdir "$RESTORE_JOBS/ready"
     for job in "$RESTORE_JOBS"/*.conf; do
       sed "s|__STAGE__|$RESTORE_STAGE|g" "$job" > "$RESTORE_JOBS/ready/${job##*/}"
     done
     while read -r pod; do
       kubectl -n hugegraph exec "$pod" -- mkdir "$RESTORE_STAGE"
       for kind in vertices edges; do
         if [ -d "$BACKUP_DIR/$kind" ]; then
           kubectl -n hugegraph cp "$BACKUP_DIR/$kind" "$pod:$RESTORE_STAGE/"
         fi
       done
       kubectl -n hugegraph cp "$RESTORE_JOBS/ready/." "$pod:$RESTORE_STAGE"
     done < "$RESTORE_JOBS/pods"
   )
   ```

1. **Import all vertices**: Export `${HG_TARGET_*}` inside the same `sh -c` invocation and run every vertex restore job.

   ```bash
   POD=$(head -n 1 "$RESTORE_JOBS/pods")
   kubectl -n hugegraph exec "$POD" -- sh -c '
     export HG_TARGET_HOST=$HG_HOST HG_TARGET_PORT=$HG_PORT \
            HG_TARGET_PROTOCOL=$HG_PROTOCOL HG_TARGET_USERNAME=$HG_USERNAME \
            HG_TARGET_PASSWORD=$HG_PASSWORD
     for job in "$1"/vertices_*.conf; do
       [ -e "$job" ] || continue
       /opt/seatunnel/bin/seatunnel.sh --master cluster --config "$job" || exit 1
     done' sh "$RESTORE_STAGE"
   ```

   Keep `|| exit 1` rather than `|| break`: `break` causes `sh -c` to exit with status 0, making `kubectl exec` report success even when a job failed.

1. **Import all edges**: Once every vertex job has finished cleanly, repeat the loop with `edges_*.conf` so every edge endpoint already exists.
{.steps}

## 5 Verify the restore {#5-verify-the-restore}

A `FINISHED` status confirms that SeaTunnel completed its write pipeline. To verify that the target graph matches the source in Schema, counts and properties,
run all four checks below.

> [!TIP]
> **Verifying an offline restore (when the source graph is gone or modified)**
> The examples below compare against an unchanged live `graph_a`. In an offline recovery, compare `graph_b` directly against `$BACKUP_DIR`:
> - **Schema**: Compare `graph_b`'s normalized Schema against `$BACKUP_DIR/schema.json`.
> - **Counts**: Compare each label's Gremlin count on `graph_b` against the line count of `$BACKUP_DIR/{vertices,edges}/<label>/*.json`.
> - **Samples and indexes**: Pick known IDs from the archived JSON Lines to inspect with `elementMap()` on `graph_b`, and run representative indexed queries (capture baseline query results at backup time if exact regression checks are required).

### 5.1 Compare Schema definitions and internal IDs {#5-1-verify-schema}

For offline recovery, set `SCHEMA_SOURCE=archive` in the following block.

Strip `status` and `user_data["~create_time"]`, which naturally differ on a newly created graph. Fetch and parse each side into a file first with `pipefail`
enabled so failed requests never compare two empty streams and falsely report success:

```bash
set -o pipefail
normalize-schema() {
  python3 -c '
import json, sys
schema = json.load(sys.stdin)
for kind in ("propertykeys", "vertexlabels", "edgelabels", "indexlabels"):
    for element in schema[kind]:
        element.pop("status", None)
        element.get("user_data", {}).pop("~create_time", None)
    print(kind, json.dumps(sorted(schema[kind], key=lambda e: e["name"]), sort_keys=True))
'
}
fetch-schema() {
  curl -fsS -u "$HG_USERNAME:$HG_PASSWORD" \
    "$HG_URL/graphspaces/DEFAULT/graphs/$1/schema" | normalize-schema > "$2"
}
SCHEMA_SOURCE=live
schema_dir=$(mktemp -d) && \
  if [ "$SCHEMA_SOURCE" = archive ]; then
    normalize-schema < "$BACKUP_DIR/schema.json" > "$schema_dir/a"
  else
    fetch-schema graph_a "$schema_dir/a"
  fi && \
  fetch-schema graph_b "$schema_dir/b" && \
  diff "$schema_dir/a" "$schema_dir/b" && echo "schema equal"
```

### 5.2 Compare vertex and edge counts per label {#5-2-verify-counts}

Run all four queries. Once they succeed, verify that each vertex and edge label has the same count in both graphs.

```bash
(
  set -euo pipefail
  for graph in graph_a graph_b; do
    curl -fsS -u "$HG_USERNAME:$HG_PASSWORD" -H 'Content-Type: application/json' \
      "$HG_URL/gremlin" -d "{\"gremlin\":\"g.V().groupCount().by(label())\",
                            \"aliases\":{\"g\":\"__g_DEFAULT-$graph\"}}"
    curl -fsS -u "$HG_USERNAME:$HG_PASSWORD" -H 'Content-Type: application/json' \
      "$HG_URL/gremlin" -d "{\"gremlin\":\"g.E().groupCount().by(label())\",
                            \"aliases\":{\"g\":\"__g_DEFAULT-$graph\"}}"
  done
)
```

### 5.3 Compare element properties and endpoints {#5-3-verify-samples}

Use this check when each graph has at most 40 vertices and 40 edges. It compares the properties and edge endpoints returned by `elementMap()`,
regardless of scan order. The query requests one extra element so the comparison stops if either graph exceeds the limit.

```bash
(
  set -euo pipefail
  fetch-element-map() {
    curl -fsS -u "$HG_USERNAME:$HG_PASSWORD" -H 'Content-Type: application/json' \
      "$HG_URL/gremlin" -d "{\"gremlin\":\"g.$1().limit(41).elementMap()\",
                            \"aliases\":{\"g\":\"__g_DEFAULT-$2\"}}" \
    | python3 -c '
import json
import sys

rows = json.load(sys.stdin)["result"]["data"]
if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
    sys.exit("Expected a list of element maps")
if len(rows) > 40:
    sys.exit("More than 40 elements. Compare known IDs instead.")
for line in sorted(json.dumps(row, sort_keys=True) for row in rows):
    print(line)'
  }
  for step in V E; do
    source=$(fetch-element-map "$step" graph_a)
    target=$(fetch-element-map "$step" graph_b)
    diff -u <(printf '%s\n' "$source") <(printf '%s\n' "$target")
  done
  echo "Vertex and edge maps match"
)
```

For larger graphs, choose known vertex and edge IDs from the backup. Send this JSON body to `POST /gremlin` for each selected vertex.
Use the ID type from the source graph. A `CUSTOMIZE_NUMBER` ID takes a JSON number even when the archive stores `~id` as a string.
Keep string IDs in quotes.

Repeat with `__g_DEFAULT-graph_b` and compare the maps. For edges, use `g.E(selectedId).elementMap()` with the archived edge ID.
Each lookup must return one element. This checks only the selected IDs.

```json
{
  "gremlin": "g.V(selectedId).elementMap()",
  "bindings": {"selectedId": "1:marko"},
  "aliases": {"g": "__g_DEFAULT-graph_a"}
}
```

### 5.4 Verify indexed queries {#5-4-verify-indexes}

Run representative application queries that rely on copied indexes and verify that `graph_b` returns the same results as `graph_a`.

## 6 Limits {#6-limits}

- **`AUTOMATIC` vertex IDs are not preserved**: Exported files contain original IDs, but restoring with `idStrategy = AUTOMATIC` allocates new IDs on the target, causing edge endpoints to fail. Labels using `PRIMARY_KEY`, `CUSTOMIZE_NUMBER` and `CUSTOMIZE_STRING` restore with their original IDs.
- **No cross-label consistent snapshot**: Each label executes in its own job without a shared transaction or isolation from concurrent writes; pause writes before exporting.
- **Inherited edge labels (`PARENT` / `SUB`) are not supported**: `copy-schema.py` rejects non-`NORMAL` edge labels before touching the target; graphs with inherited edge schemas require a separate Schema migration procedure.
- **`DATE` properties require matching time zones**: The HugeGraph Sink validates column types against the target Schema and accepts HugeGraph `DATE` only as `timestamp`. The templates set `time_zone = UTC` on the Source and `timeZone = UTC` on each Sink mapping; if your Server runs in another zone, update both settings and verify `DATE` timestamps during sampling.
- **`MULTIPLE` edge labels require `sortKeys`**: Omitting `sortKeys` in a restore mapping causes parallel edges between the same vertex pair to overwrite one another.
- **No built-in storage, scheduling or retention**: SeaTunnel Pods mount no persistent volume, so exported files vanish when Pods restart. Copy backups to durable off-cluster storage promptly and periodically rehearse restoring into an empty graph.
- **Single-node RocksDB and non-Helm deployments**: A single-node RocksDB Server exposes the same REST API as distributed HStore and follows the same job templates and workflow (supply a RocksDB graph payload when creating the target graph as shown in section 4.1). Outside Helm, the Chart does not inject environment variables, so set `HG_HOST`, `HG_PORT`, `HG_PROTOCOL`, `HG_USERNAME` and `HG_PASSWORD` (plus the corresponding `HG_TARGET_*` variables for restore) explicitly.

## 7 Troubleshooting {#7-troubleshooting}

| Symptom | Check first |
|---|---|
| HTTP 401 from `copy-schema.py` | Confirm `HG_SOURCE_USERNAME` and `HG_TARGET_USERNAME` are exported (both default to `admin`) |
| `file_name_expression must contains transactionId` | Custom file name configured without disabling transactions; restore the default file name (see [section 2.2](#2-2-write-export-jobs)) |
| `Option validation failed ... option: 'schema'` | `LocalFile` JSON Source misses `schema { fields { ... } }`; add field declarations per [section 4.2](#4-2-write-restore-jobs) |
| `The label of vertex ... is unmatched` | One job combined labels with different endpoint types; split into one job per label |
| `Non-idempotent write failed ... Invalid vertex id` | Edge job ran before vertex jobs, or vertex label uses `AUTOMATIC` IDs (see [Limits](#6-limits)) |
| `Type mismatch for property ... 'DATE'` | `DATE` column declared as `string`; change it to `timestamp` |
| `Target graph must be in NONE mode` or `Schema comparison failed` | Schema copy requests hit multiple Server replicas; port-forward a single Server Pod and retry with a new target graph name (or after confirming deletion on every Server) |
| `end with state FAILED` with `Aggregate commit error` | Transient checkpoint failure unrelated to data; delete that label's output directory on every SeaTunnel Pod and rerun |
| `kubectl exec` succeeds but the graph is incomplete | Backup files missing on some SeaTunnel Pods, loop used `\|\| break` and hid a failure, or `batch_failure_fallback = false` was omitted; distribute to every Pod and use `\|\| exit 1` |
