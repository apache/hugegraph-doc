---
title: "Export and Migrate Graph Data with SeaTunnel Source"
linkTitle: "Export and migrate with SeaTunnel Source"
weight: 2
---

If you need to copy data from one HugeGraph graph to another, use `graph2graph`: HugeGraph Source reads vertices and edges from the source graph (graph A), and HugeGraph Sink writes them to the target graph (graph B), with an optional Transform in between. The data path is `graph A → HugeGraph Source → (optional Transform) → HugeGraph Sink → graph B`. If you need to export graph data to a file, JDBC, Kafka, or another system, use `graph2any`, where a downstream Sink receives the records read by HugeGraph Source. This page covers both job types.

> [!NOTE]
> **Version requirement: This guide targets SeaTunnel [3.0+](https://seatunnel.apache.org/download/).** Before use, verify Source and Sink version compatibility, reserved columns, date timezones, and migration semantics against your installed Apache SeaTunnel distribution.

SeaTunnel 3.0+ provides HugeGraph Source, with schema auto-discovery and multi-label reads.
See the [official Source documentation](https://seatunnel.apache.org/docs/connectors/source/HugeGraph/)
for parallel-scan backend requirements and configuration limits.

Before starting, complete the [shared environment and configuration steps on the import page](/docs/quickstart/toolchain/import/hugegraph-seatunnel-connector/#2-prepare-the-environment). They cover JDK, HOCON, plugin installation, and the sample graph model.

With HugeGraph Helm, follow the [SeaTunnel deployment guide](/docs/quickstart/hugegraph/hugegraph-helm/#6-start-seatunnel)
to run a persistent standalone engine or cluster with pre-mounted Source/Sink examples.
Addresses and credentials for a remote source graph still require separate configuration.

## 1 Migrate a HugeGraph graph (graph2graph)

The following example migrates `person` vertices and `knows` edges from a source graph. Use a separate target graph. This section uses `CUSTOMIZE_STRING` to preserve vertex IDs. Do not reuse the `person` label created earlier with `PRIMARY_KEY`.

These two jobs migrate only the selected labels and properties. They do not copy every source schema setting, such as indexes and TTLs. Pause writes to the source graph during the migration so both jobs read a consistent point in time. Afterward, compare vertex and edge counts and sample properties.

To retain schema IDs and index definitions for ordinary edge labels, see the Chart's
[schema copy and per-label examples](https://github.com/apache/hugegraph/tree/0fd0313bd45252dc3175a48a9b4a56266c377ba5/helm/hugegraph/examples/seatunnel/clone).
The helper rejects inherited `PARENT/SUB` edge labels before accessing the target; it does not migrate inheritance automatically.

Use the final URLs, including graph names, for both graphs. Avoid HTTP redirects. If the copy stops partway through, inspect the target first.
If it contains a partial schema or is still in `RESTORING` mode, retry with a new empty target graph in `NONE` mode.
If the target graph name changes, update the schema copy target URL and the HugeGraph Sink `graph_name` in every migration job.

```filetree {wrap=true title="Graph Migration Sample Layout"}
helm/hugegraph/examples/seatunnel/clone/
  copy-schema.py             # Copies schema from source to target graph (preserves IDs & indexes)
  person.conf                # Vertex data migration job (CUSTOMIZE_STRING preserves IDs)
  knows.conf                 # Edge data migration job (depends on vertex ID consistency)
```

> [!WARNING]
> **Check the source Server's timezone for `DATE` properties.** REST date strings read by SeaTunnel 3.0.0 have no timezone.
> Set `timeZone` inside every Sink `mappings` entry to the source Server's timezone, for example `timeZone = "UTC"`.
> Do not rely on the worker default: Source `time_zone` does not correct these strings.
> The Chart's copy examples assume a UTC source Server. Adjust non-UTC sources and compare the original timestamps.

[![Regenerating a primary key can change 1:marko to 2:marko; CUSTOMIZE_STRING preserves the original ID so edge endpoints still resolve](/docs/images/seatunnel/seatunnel-preserve-ids-en.png)](/docs/images/seatunnel/seatunnel-preserve-ids-en.png)

1. <span id="11-migrate-vertices-first"></span>**Migrate vertices first:** Source adds a `~id` column for the original ID, and Sink stores it as a string. Do not declare `~id` in `schema.fields`; manually declaring this reserved column is rejected.

   > [!DETAILS]- Expand the configuration and save it as `config/graph2graph-person.conf`
   >
   > ```hocon
   > env {
   >   job.mode = "BATCH"
   > }
   >
   > source {
   >   HugeGraph {
   >     host = "source-hugegraph"
   >     port = 8080
   >     graph_name = "hugegraph"
   >     graph_space = "DEFAULT"
   >     label = "person"
   >     label_type = "VERTEX"
   >     schema = {
   >       fields = {
   >         name = "string"
   >         age = "int"
   >       }
   >     }
   >   }
   > }
   >
   > sink {
   >   HugeGraph {
   >     host = "target-hugegraph"
   >     port = 8080
   >     graph_name = "hugegraph"
   >     graph_space = "DEFAULT"
   >     batch_failure_fallback = false
   >     mappings = [
   >       {
   >         type = "VERTEX"
   >         label = "person"
   >         idStrategy = "CUSTOMIZE_STRING"
   >         idFields = ["~id"]
   >         properties = ["name", "age"]
   >       }
   >     ]
   >   }
   > }
   > ```

   ```bash {class="td-code-command" lineNos=false}
   ./bin/seatunnel.sh --config ./config/graph2graph-person.conf -m local
   ```

2. <span id="12-migrate-edges-second"></span>**Migrate edges second:** After the vertex job succeeds, use the `~source_id` and `~target_id` columns added by Source to locate endpoints. Because the previous job preserved the original IDs, these columns can refer directly to vertices in the target graph.

   > [!DETAILS]- Expand the configuration and save it as `config/graph2graph-knows.conf`
   >
   > ```hocon
   > env {
   >   job.mode = "BATCH"
   > }
   >
   > source {
   >   HugeGraph {
   >     host = "source-hugegraph"
   >     port = 8080
   >     graph_name = "hugegraph"
   >     graph_space = "DEFAULT"
   >     label = "knows"
   >     label_type = "EDGE"
   >     schema = {
   >       fields = {
   >         since = "int"
   >       }
   >     }
   >   }
   > }
   >
   > sink {
   >   HugeGraph {
   >     host = "target-hugegraph"
   >     port = 8080
   >     graph_name = "hugegraph"
   >     graph_space = "DEFAULT"
   >     check_vertex = true
   >     batch_failure_fallback = false
   >     mappings = [
   >       {
   >         type = "EDGE"
   >         label = "knows"
   >         sourceConfig = {
   >           label = "person"
   >           idFields = ["~source_id"]
   >         }
   >         targetConfig = {
   >           label = "person"
   >           idFields = ["~target_id"]
   >         }
   >         properties = ["since"]
   >       }
   >     ]
   >   }
   > }
   > ```

   ```bash {class="td-code-command" lineNos=false}
   ./bin/seatunnel.sh --config ./config/graph2graph-knows.conf -m local
   ```
{.steps}

This example checks endpoints and makes write errors fail the job. The default `check_vertex = false` does not guarantee a consistent result: a missing endpoint can create a dangling edge, so a successful job is not a substitute for checking the migrated graph.

> **Why preserve IDs?** A HugeGraph `PRIMARY_KEY` ID contains the internal ID of the vertex label, and that internal ID can differ between graphs. For example, a source vertex can be `1:marko`, while regenerating the primary key in the target graph can produce `2:marko`. Reusing the source edge endpoints after regenerating vertex IDs can connect edges to the wrong vertices. This example stores the original ID as a string, which changes the target graph's ID strategy

When Source reads every label, omit `label` to read all labels of `label_type` (default `VERTEX`). It produces one output table per label. Bind each Sink mapping to its table with `sourceTable`, for example `sourceTable = "default.person"`; use the full table name shown in the Writer log for the exact value. Do not reuse the single-label configuration from this section. See the [HugeGraph Source documentation](https://seatunnel.apache.org/docs/connectors/source/HugeGraph/) for other limitations.

## 2 Export to another system (graph2any)

`graph2any` uses HugeGraph Source<sup>[1]</sup> to read vertices or edges and sends them to a downstream Sink. The example below exports `person` vertices to local JSON files; to export to JDBC, Kafka, or another system, replace `LocalFile`<sup>[2]</sup> and its options.

```hocon
env {
  job.mode = "BATCH"
}

source {
  HugeGraph {
    host = "hugegraph"
    port = 8080
    graph_name = "hugegraph"
    graph_space = "DEFAULT"
    label = "person"
    label_type = "VERTEX"
    schema = {
      fields = {
        name = "string"
        age = "int"
      }
    }
  }
}

sink {
  LocalFile {
    path = "/tmp/hugegraph-export/${table_name}"
    file_format_type = "json"
  }
}
```

Save this as `config/graph2file-person.conf` and run it from the SeaTunnel installation directory:

```bash
./bin/seatunnel.sh --config ./config/graph2file-person.conf -m local
```

To export edges, change the Source `label` to an edge label, set `label_type = "EDGE"`, and declare the edge properties in `schema.fields`. Source also outputs the reserved columns `~source_id`, `~source_label`, `~target_id`, and `~target_label`; write them to the file or pass them to downstream transforms as needed.

This page covers row reads and writes. It does not copy source indexes, TTLs, or other schema settings. For the complete Source options and shared environment guidance, return to the [SeaTunnel graph import guide](/docs/quickstart/toolchain/import/hugegraph-seatunnel-connector/)<sup>[3]</sup>.

## 3 References

**Connectors**

<p><sup>[1]</sup> <a href="https://seatunnel.apache.org/docs/connectors/source/HugeGraph/">HugeGraph Source</a><br>
<sup>[2]</sup> <a href="https://seatunnel.apache.org/docs/connectors/sink/LocalFile/">LocalFile Sink</a></p>

**Related guide**

<p><sup>[3]</sup> <a href="/docs/quickstart/toolchain/import/hugegraph-seatunnel-connector/">SeaTunnel graph import guide</a></p>
