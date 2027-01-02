---
title: "Graph Visualization with Hubble: Standalone Quick Start"
description: "Use Hubble and RocksDB Server to manage schema, import CSV, and query graph data with Gremlin, Cypher, or Text2GQL."
linkTitle: "Hubble Basics and Standalone"
weight: 1
search_keywords: [HugeGraph Hubble, graph visualization, Web management interface, RocksDB, Text2GQL, natural-language queries, Prompt]
search_boost: 1.6
---

Hubble is the HugeGraph Web management and graph visualization interface. Use a single workspace to manage schema, import data, run queries,
and switch smoothly between graph, table, and JSON results. This guide uses **standalone RocksDB Server + Hubble**, without requiring PD or Store.

For use with an HStore distributed cluster, read the foundational operations here first, then consult the
[distributed supplement](/docs/quickstart/toolchain/visualization/hugegraph-hubble-hstore/).
This guide aligns with the Toolchain and Server `master` branches (currently based on 1.8, unreleased).
Docker `latest` is a moving tag; use released versions for production deployments.

The screenshots show the HugeGraph Hubble interface in action; features and workflows are identical in both English and Chinese.

> [!WARNING]
> Do not expose unauthenticated Hubble or Server instances directly to the public internet. In production, use HTTPS, container isolation,
> [authentication and authorization](/docs/config/config-authentication/), and network allowlists.

![How Hubble connects to HugeGraph Server to model, import, query and visualize graph data](/images/docs/diagrams/hubble-architecture-overview.png)

Jump directly to a task below. If this is your first visit, start with the standalone deployment:

- [Start and load a sample](#start-the-standalone-pair)

  Start the two services and load the People & Software Demo Graph.
- [Query and visualize](#gql-workspace-query-and-explore-relationships)

  Run Gremlin and inspect graph, table, or JSON results.
- [Import your own data](#data-source-management-prepare-the-input)

  Prepare CSV, map fields, and verify the imported records.
{.cards}

## Start the standalone pair

Use the main repository's [docker/docker-compose.yml](https://github.com/apache/hugegraph/blob/master/docker/docker-compose.yml)
instead of writing custom Compose files. It already integrates RocksDB Server and Hubble with networking, health checks, and data volumes;
see the adjacent [README](https://github.com/apache/hugegraph/blob/master/docker/README.md) for deployment details.

1. **Prepare the official Compose configuration.**

   ```bash
   git clone --branch master --single-branch --depth 1 https://github.com/apache/hugegraph.git
   cd hugegraph/docker
   ```

   If you already have the repository locally, navigate directly to its `docker/` directory. Compose automatically mounts
   [`conf/hubble/standalone.properties`](https://github.com/apache/hugegraph/blob/master/docker/conf/hubble/standalone.properties),
   which pre-configures `pd.enabled=false` and `server.direct_url=http://server:8080`. Because both services communicate over a shared Docker network,
   you do not need to configure Server endpoints per graph. Start Compose directly from `docker/` so relative file paths resolve correctly.

   Hubble publishes on host loopback port `8088` by default (controlled by `HUBBLE_PUBLISH_HOST`, defaulting to `127.0.0.1`), whereas Server publishes
   `8080` across all interfaces. For a local trial, set Server's `ports` in Compose to `127.0.0.1:8080:8080` to prevent exposing unauthenticated ports
   beyond loopback (set `HUBBLE_PUBLISH_HOST=0.0.0.0` if remote access to Hubble is required).

1. **Start and check the services.**

   Choose an unused project name for this trial and keep these variables in the same terminal session:

   ```bash
   export HUGEGRAPH_VERSION=latest
   export HUBBLE_IMAGE=hugegraph/hubble:latest
   export HUBBLE_DEMO_PROJECT="hubble-demo-$(date +%Y%m%d-%H%M%S)"
   docker compose ls
   docker compose -p "$HUBBLE_DEMO_PROJECT" -f docker-compose.yml pull
   docker compose -p "$HUBBLE_DEMO_PROJECT" -f docker-compose.yml up -d --wait
   docker compose -p "$HUBBLE_DEMO_PROJECT" -f docker-compose.yml ps
   curl -fsS http://127.0.0.1:8080/versions
   ```

1. **Open Hubble.**

   Once services are healthy, open [http://127.0.0.1:8088](http://127.0.0.1:8088). When `HUGEGRAPH_ADMIN_PASSWORD` is unset in `.env`,
   Server permits anonymous access and Hubble opens the homepage directly. If authentication is enabled, configure an admin password and JWT secret in `.env`
   as described in the Docker README, then sign in with a Server account (Hubble has no independent user database).
   Profile and account management options appear only when authentication is enabled and the account holds requisite permissions.
{.steps}

Use `latest` to explore recent features; pin a released image version or digest for production. Official release archives are on the
[download page](/docs/download/download/).

> [!DETAILS]- Verify the deployed versions
>
> Screenshots help locate controls. Verify actual versions from the deployed image digests and build information.

Compose's `server-data` and `hubble-data` retain graph data and Hubble metadata respectively. For further persistence and production settings,
see the [Server deployment guide](/docs/quickstart/hugegraph/hugegraph-server/).

## Home: find the right starting point

Home groups the workspace into graph overview, data preparation, and graph queries. Use it to understand the workflow,
then return to any section through the sidebar. The top graph selector determines the target of queries, schema operations, and async tasks;
check the current graph after changing pages. Standalone mode has only the `DEFAULT` GraphSpace and needs no PD configuration.

| Section | Purpose |
|---|---|
| Graph Overview and details | Select a graph, load samples, inspect its size, then model or query it |
| Schema configuration | Define properties, vertex/edge labels, and indexes |
| GQL Traversal | Write queries and explore graph, table, and JSON results |
| Built-in Algorithms | Explore neighbors, paths, and similarity with parameter forms |
| Async Tasks | Track background queries, schema changes, and index operations |
| Data Source Management | Upload files or configure external readers |
| Data Import | Map source fields to the graph model and run or schedule ingestion |
| Profile and Account Management | Update personal details/passwords and manage accounts or space members according to permissions |
| Operations | Inspect Server nodes; PD mode also includes cluster overview and PD/Store nodes |
{.wide .expand}

### Interface at a glance

Compare the graph overview, schema, and query workspaces below. Click a screenshot to view the original.

```gallery
![Graph overview with the person/software sample](/docs/images/hubble/overview.jpg) # Graph overview: select a graph and inspect sample data
![Vertex labels with primary-key and numeric ID strategies](/docs/images/hubble/schema.jpg) # Schema: inspect vertex labels, primary keys, and ID strategies
![Gremlin path query and graph result](/docs/images/hubble/query.jpg) # Graph query: run Gremlin and explore graph results
```

## Graph Overview and details: get to know a graph

Select the default graph `hugegraph` in **Graph Overview**. Click the graph card or details to view its schema structure and data statistics,
or quickly jump to modeling, data import, or query pages.

Load the **People & Software Demo Graph** from the graph card's **More actions** menu. The sample automatically provisions the required schema
and imports sample records without clearing existing data. For your initial trial, load it into an empty graph to avoid name collisions.
The remaining examples use this graph to explore connections between people and software.

To create a new graph, click the create button on the overview page and provide a graph name, optional alias, and schema template or sample data.
Connection details are managed globally by the Hubble backend, so you do not re-enter Server host or credentials per graph.
User-defined schema templates require PD mode; see the [distributed supplement](/docs/quickstart/toolchain/visualization/hugegraph-hubble-hstore/).

The graph list can also clone **schema only** within the same GraphSpace to a new graph, without copying vertices or edges:

- Server must provide the `schema-clone` API (API **0.73 or later**); older versions disable the action.
- Source graphs containing any edge labels are currently rejected before the target graph is created, because persisted edge-label hierarchies may not
  be fully reconstructed.
- If cloning fails, check the target graph before retrying: it may already have been created.

Hubble overview uses bounded scans. When the response contains `approximate:true` and `scan_limit:100000`,
the vertex or edge count can stop at 100000 even with tens of millions of records.
These values are scan observations, not exact totals. Field names depend on the endpoint (e.g. `gremlin-query` returns `vertexcount` / `edgecount`).
For exact counts, read completed asynchronous task results from Server.

## Schema modeling: define the shape of your data

Schema defines allowable properties, vertex labels, and edge labels, while determining vertex ID strategies and query index rules.
Under **Schema configuration**, use the list view to manage definitions or the graph view to inspect vertex-edge topology visually.

| Definition | What to decide |
|---|---|
| Properties | Data type and cardinality; distinguish numbers from text |
| Vertex labels | Properties, nullable properties, ID strategy, and primary keys |
| Edge labels | Source/target labels, properties, frequency, and sort keys |
| Vertex / edge indexes | Index type and fields that match filtering and range queries |
{.wide .expand}

In the person/software sample: `person` derives its ID from the primary key `name`, with nullable `age` and `city`;
`software` uses custom numeric IDs; the `created` edge label links people to software. This matches the
[Loader example](/docs/quickstart/toolchain/hugegraph-loader/).

When modeling your own graph, create elements in order: **Properties → Vertex labels → Edge labels → Indexes**.
Deleting labels or creating/rebuilding indexes typically submits background asynchronous tasks; verify their completion in **Async Tasks**.

## GQL workspace: query and explore relationships

Open **GQL Traversal** and confirm `hugegraph` is selected. The workspace puts the query editor and graph display together, with immediate or async execution,
query favorites, and reusable execution history (see [Graph Query Languages](/docs/language/) for syntax guides). Start with this Gremlin query:

```groovy {class="td-code-command" lineNos=false}
g.V().hasLabel('person').valueMap()
```

Inspect person properties in table or JSON view. To visualize the people-to-software relationships, run:

```groovy {class="td-code-command" lineNos=false}
g.V().hasLabel('person').outE('created').inV().path()
```

Graph results support 2D / 3D. Click a vertex or edge to inspect its ID, label, and properties; double-click a vertex to expand its neighbors.
Layout, styling, and filtering help highlight relevant relationships, while export helps share results.
Use **New** to create elements, or edit existing data when authorized. Layout adjustments, styling, and display bounds only affect the local canvas;
adding or editing elements via the UI or executing Gremlin write statements modifies underlying Server graph data.

Press `Ctrl` / `Command` + `Enter` to execute queries quickly. Immediate execution is ideal for interactive exploration; submit long or resource-intensive
queries as background async tasks. Cypher is available when supported by the backend Server.
The keyboard shortcut acts on whichever input currently has focus: generating a query from
the natural language prompt, or running statements in the code editor.

### Text2GQL natural-language queries {#text2gql}

Describe your query requirement in the **Natural language** input. Text2GQL combines the current graph schema to generate read-only Gremlin or Cypher
and execute it automatically. Generated statements can be edited freely (read-only safety checks still apply before execution).
In **Async** mode, both generated and handwritten queries can be submitted as background tasks.
Inputs automatically restore the graph's most recent query prompt without running it, and the execution history retains original natural-language questions.

```gallery
![Text2GQL entry and handwritten query results](/docs/images/hubble/text2gql.jpg) # Unconfigured model; handwritten query
![Shared model settings](/docs/images/hubble/text2gql-settings.jpg) # Model settings
![Gremlin and Cypher Prompt templates](/docs/images/hubble/text2gql-prompt.jpg) # Text2GQL Prompt
```

The screenshots show an unconfigured model. The graph results come from handwritten Gremlin; connect a working model before generating natural-language queries.

| Model source | Configuration and storage |
| --- | --- |
| Use built-in model | Configure under **System & Operations → Model settings**; Keys are encrypted in H2 and never returned to the browser |
| Use temporary model | Enter the API type, Base URL, model name, and temporary API Key on the query page; the Key clears on refresh |

Choose **OpenAI compatible** for OpenAI, DeepSeek, GLM, and similar services, or **Ollama (local)** for local Ollama; unauthenticated Ollama needs no Key.
The Base URL must be reachable from Hubble's backend; container `localhost` refers to that container. Public endpoints require HTTPS, while plain HTTP is
accepted only for loopback or private-network models; when changing the Base URL in Model settings, supply a new Key or explicitly clear the saved Key.
Administrators with model-settings management permission manage shared settings. When Server authentication is disabled, anyone who can access the
deployment can manage them.

Under model settings, click **Text2GQL Prompt** in the header to customize Gremlin and Cypher generation rules and few-shot examples.
Click **Apply** and then save model settings to persist templates to the H2 database for both built-in and temporary models.
The current graph schema is appended automatically during generation.

Read-only validation and automatic correction have these limits:

- **Gremlin** accepts only a single read-only traversal beginning with `g.V()` or `g.E()`, with literal arguments, common steps, predicates, and
  nested `__` traversals.
- **Cypher** accepts a limited read-only subset: `MATCH`, `OPTIONAL MATCH`, `WHERE`, `WITH`, `RETURN`, `ORDER BY`, `SKIP`, `LIMIT`, and supported
  scalar and aggregate functions. Writes, procedure calls, subqueries, comments, and multiple statements are rejected; variable-length paths require
  an explicit maximum of at most 10 hops.
- If validation fails or execution returns a recognized syntax or schema error, Hubble makes **at most one** automatic correction for that generation
  request, sending the original question, schema, failed statement, and sanitized error to the model. The corrected statement must pass the same
  validation. Connection, authentication, timeout, and unknown errors do not trigger correction; executing a manually edited statement does not call
  the model.

> [!DETAILS]- Key storage and privacy notes
>
> When backing up the Hubble H2 database, always back up the master-key file (`data/text2gql-master.key` by default); losing it prevents decrypting saved Keys.
> Query generation sends only the prompt, graph schema, and necessary error-correction context to the model provider—it never transmits graph query results.
> Browsers can remember frequently used Base URLs and model names, but temporary API Keys remain in memory only and clear on page refresh.

Input footers show model generation time and query request time separately. Async submission time excludes background execution.

## Built-in algorithms: explore with parameter forms

Hubble cleanly separates algorithm execution into two dedicated workflows: **OLTP online exploration** and **OLAP batch computing**.

### OLTP online algorithms

Use **Built-in Algorithms** when you prefer parameter forms to writing manual Gremlin traversals for real-time queries:
- **Neighbor exploration**: answers what surrounds a vertex (e.g. K-neighbor, K-hop).
- **Paths**: discovers connections between two vertices (e.g. shortest path, all paths).
- **Similarity & ranking**: compares or ranks vertices within local subgraphs.

Forms provide parameter guidance and documentation links, and restore common parameters when navigating away and back.
While the parameter form is focused, `Ctrl` / `Command` + `Enter` runs the current algorithm.

For example, select K-neighbor (GET) with `source=1:marko`, `max_depth=1`, and `limit=20`.
After parameter validation, use the run button on the card or the form shortcut to explore one-hop neighbors.

![Built-in neighbor algorithm parameters and graph result](/docs/images/hubble/algorithms.jpg)
{width="1600" height="1000"}

### Native Vermeer OLAP integration

For large-scale, whole-graph analytical algorithms, Hubble integrates natively with the high-performance **Vermeer** graph computing engine.
When the session confirms Vermeer is available, **OLAP whole-graph computing** shows the Vermeer form. A collapsed **Computer compatibility entry**
appears only when the capability check confirms Vermeer is disabled or unavailable and Computer is available for the selected graph. It applies only to the
current graph and page visit; switching graph, GraphSpace, or engine, or refreshing requires expanding it again. A pending or failed Vermeer capability check
shows a waiting state or error.

Direct Vermeer task submission requires:

- `pd.enabled=true` and `vermeer.url` in `conf/hugegraph-hubble.properties`. The direct adapter reads partitions through PD/Store and is disabled in
  standalone mode.
- A ready Vermeer Master and Worker supporting the chosen algorithm, with the target graph loaded into Vermeer memory.
- With authentication enabled, a HugeGraph super administrator with graph read permission. If Vermeer Master uses token authentication, configure a
  separate service token through `vermeer.token_file`, independent of the Hubble login session. Loading or reloading a graph requires Vermeer
  administrator permission; direct analysis alone can use a token scoped to the target GraphSpace.

> [!NOTE]
> If `vermeer.url` is empty, only existing capability detection and loading operations retain the Dashboard / Server proxy path.
> **The native compute form uses direct routes and requires `vermeer.url`**; it does not fall back to the proxy.

The direct entry currently offers **19 algorithm forms**, grouped into importance, community detection, and structural analysis. Availability depends on
the deployed Vermeer build. The direct adapter does not currently support custom property filters for Cycle Detection or custom edge-weight properties for
Louvain Weighted.

> [!DETAILS]- All 19 Vermeer algorithm forms and IDs
>
> | Category | Algorithm | `compute.algorithm` ID |
> | --- | --- | --- |
> | Importance | PageRank | `pagerank` |
> | Importance | PersonalPageRank | `ppr` |
> | Importance | Degree Centrality | `degree` |
> | Importance | Closeness Centrality | `closeness_centrality` |
> | Importance | Betweenness Centrality | `betweenness_centrality` |
> | Community detection | Weakly Connected Components (WCC) | `wcc` |
> | Community detection | Strongly Connected Components (SCC) | `scc` |
> | Community detection | Label Propagation (LPA) | `lpa` |
> | Community detection | Louvain | `louvain` |
> | Community detection | Louvain Weighted | `louvain_weighted` |
> | Community detection | K-Core | `kcore` |
> | Community detection | SLPA | `slpa` |
> | Structural analysis | Triangle Count | `triangle_count` |
> | Structural analysis | Clustering Coefficient | `clustering_coefficient` |
> | Structural analysis | Single-Source Shortest Paths (SSSP) | `sssp` |
> | Structural analysis | Depth | `depth` |
> | Structural analysis | Cycle Detection | `cycle_detection` |
> | Structural analysis | K-out (Vermeer) | `kout` |
> | Structural analysis | Jaccard (Vermeer) | `jaccard` |
> {.wide .expand}

<span id="configuration-in-hugegraph-hubbleproperties"></span>
<span id="supported-olap-algorithms-and-execution-lifecycle"></span>

> [!DETAILS]- Direct Vermeer configuration and execution lifecycle
>
> Configure direct communication in `conf/hugegraph-hubble.properties`:
>
> ```properties
> # Vermeer Master HTTP origin (without path, query parameters, or credentials)
> vermeer.url=http://vermeer-master:6688
> # Protected file containing the service bearer token (empty for anonymous Vermeer)
> vermeer.token_file=/path/to/vermeer-service.token
> ```
>
> - **Memory graph loading**: Load or reload graph data from PD/Store into Vermeer Worker memory; queued tasks stay `Loading` until loading finishes.
> - **Monitoring and cancellation**: Direct tasks use negative integer IDs in Hubble, can be filtered by status, and can be cancelled. Deletion is
>   disabled because the native API cannot yet delete task history.
> - **Cursor-paged results**: `output.type=none` and `output.need_query=1` use the query cache, fetching at most 1000 records per cursor page without
>   writing Worker-local result files.
> - **History and troubleshooting**: The native task-history API has no cursor pagination; Hubble reads at most 10,000 records before filtering by
>   graph. For HTTP 404 on readiness, check `vermeer.url` and the Vermeer version. For a `vermeer.token_file` permission error, check the service
>   token's scope: loading or reloading requires administrator permission, while direct analysis requires access to the target GraphSpace. Changing
>   Hubble accounts will not resolve it.

## Async Tasks: confirm background results

**Async Tasks** lists background work for the current graph, including async queries and some schema/index operations.
Filter by task type and status, inspect IDs, creation times, and execution states, open successful query results, or expand failure information.
Completed task records can be deleted where the interface permits. These tasks are separate from import execution history.

For example, submit `g.V().count()` asynchronously, confirm success in the list, then inspect the returned count.
A successful submission means the request was accepted, not that computation or indexing has finished.
Use task errors and Server logs together when diagnosing failures.

## Data Source Management: prepare the input

A data source defines where data comes from and how to parse it, and can be referenced by import tasks.
Hubble supports FILE, HDFS, JDBC, and Kafka, each with its own path, connection, or subscription settings.
FILE is an easy starting point: upload a file, configure its format, delimiter, encoding, and header, and check column names before mapping.
Hubble configuration controls upload limits and permitted extensions.

Save this UTF-8 file as `people.csv` for the person example:

```csv
name,age,city
docs_alice,28,Beijing
docs_bob,32,Shanghai
```

Create a FILE data source and upload it. Select CSV (comma separation and UTF-8 by default), with column names `name,age,city`.
Header, delimiter, and encoding belong to the data source, not mapping settings. The source fields must match the file.

## Data Import: turn fields into a queryable graph

**Data Import** converts source rows into vertices and edges. Its four configuration sections identify the target, select fields,
map them to the graph, and choose execution timing. Use the preceding data source to create a person import into `DEFAULT` / `hugegraph`:

1. **Basic Information** Select the target graph, new data source, and a task name.
1. **Source Fields** Select `name`, `age`, and `city`, moving them to the selected field list.
1. **Mapping Fields** Add a `person` vertex mapping; use **Auto Match** for same-name properties, then verify types.
1. **Schedule** Choose one-time execution and confirm to submit the task.
{.steps}

`person` uses PRIMARY_KEY, so do not select a separate ID column. Custom ID strategies require an ID column;
AUTOMATIC lets Server generate IDs, while PRIMARY_KEY derives them from mapped primary-key properties.
Edge mappings need source/target fields that follow the corresponding vertex ID rules.

The task list manages configuration and execution entry points; execution history in task details shows each instance's state, count, and errors.
Periodic schedules and real-time Kafka tasks are also available; choose an execution mode compatible with the source.
After completion, verify the result in the GQL workspace:

```groovy {class="td-code-command" lineNos=false}
g.V().hasLabel('person').has('name', within('docs_alice', 'docs_bob')).valueMap()
```

The result should include both new people. Import counts are not necessarily counts of newly created vertices:
reruns may update existing elements, and header processing can affect reader counts.
If the import fails, check source fields, numeric types, nullable properties, and target schema.
Use Hubble for small trials and [HugeGraph Loader](/docs/quickstart/toolchain/hugegraph-loader/) for production bulk ingestion.

## Profile and account permissions

Hubble uses Server authentication and accounts, with no separate user database. Anonymous mode hides **Profile** and **Account Management**.
After authentication is enabled, Profile shows the current account's details and permissions and allows changing your password.
Editing details such as a nickname requires Server support for the personal-profile API. Changing a password ends the current session;
sign in again with the new password.

### Standalone account management

In standalone mode, the administrator can create, inspect, edit, delete, and batch-create accounts.
Ordinary standalone accounts created through Hubble receive read, write, delete, and execute permissions across all graphs;
they are not read-only or isolated to one graph. Configure finer resource permissions through
[Server authentication and authorization](/docs/config/config-authentication/) rather than relying on GraphSpace presets.

### GraphSpace permissions in PD mode

With a Server supporting default-role APIs, global accounts and space access can be managed separately.
The administrator manages global accounts; a space administrator manages members only within authorized spaces.
Ordinary members do not receive account-management or operations entry points.
The following presets are for PD mode, and are not universally editable on older or standalone Servers:

| Preset | Scope and purpose |
|---|---|
| `SUPER_ADMIN` | Global account, GraphSpace, and operations management; grant or revoke super-administrator access |
| `GS_ADMIN` | Manage authorized spaces and their members, without granting other-space or global super-administrator access |
| `GS_READ_WRITE` | Read and write graph data within authorized spaces, without managing global accounts |
| `GS_READ_ONLY` | Read graph data within authorized spaces, without writes |
{.wide .expand}

An account may have different permissions in different spaces. Select a space before adding an existing account or changing member permissions.
Before replacing custom permissions with a preset, inspect the grants that need to be retained; complex permissions may not match a single preset.
After changes, refresh permission context or sign in again and verify menus and space selection. Server still validates every request.
Older Servers may hide or disable unsupported operations; a visible button alone does not establish resource authorization.
See the [distributed supplement](/docs/quickstart/toolchain/visualization/hugegraph-hubble-hstore/) for space management.

![Authenticated account list in standalone mode](/docs/images/hubble/accounts.jpg)
{width="1600" height="1000"}

## Hubble HTTP APIs {#hubble-http-api}

Hubble exposes a set of HTTP REST endpoints for automation and integration, listening by default on `http://localhost:8088`.

### Login and sessions

In authenticated mode, log in with **snake_case** field names and retain the session cookie:

```bash
curl -c hubble.cookies -X POST 'http://localhost:8088/api/v1.3/auth/login' \
  -H 'Content-Type: application/json' \
  -d '{"user_name":"<username>","user_password":"<password>"}'
```

Camel-case `userName` and `userPassword` do not populate this login model. Repeated failed attempts can return HTTP 429;
correct the fields and credentials before retrying. Anonymous mode does not use the login endpoint.

### Integration Gremlin and Cypher queries

The integration Gremlin endpoint currently requires `username` and `password` in the body as well as the authenticated session:

```bash
curl -b hubble.cookies -X POST \
  'http://localhost:8088/api/v1.3/graphspaces/DEFAULT/graphs/hugegraph/gremlin' \
  -H 'Content-Type: application/json' \
  -d '{"query":"g.V().count()","username":"<username>","password":"<password>"}'
```

Use HTTPS outside a trusted local network: JSON does not encrypt these credentials.
This integration body differs from Server's `gremlin` field and from Hubble's workspace `gremlin-query` contract.
The session establishes the caller identity; body credentials do not replace the login cookie.

Hubble's Cypher endpoint uses the workspace query model, not the integration Gremlin model:

```bash
curl -b hubble.cookies -X POST \
  'http://localhost:8088/api/v1.3/graphspaces/DEFAULT/graphs/hugegraph/cypher' \
  -H 'Content-Type: application/json' \
  -d '{"content":"MATCH (n) RETURN count(n)","preview":false}'
```

The query field is `content`; a `query` field or a nested `gremlin-query` object does not populate it.
The session supplies authentication. Server must advertise Cypher support.
Hubble UI routes such as `/asyncTasks` are browser navigation routes. Task API requests use the
`/api/v1.3/graphspaces/{space}/graphs/{graph}/async-tasks` prefix.

### Schema defaults

Hubble in version 1.8.0 and above supports optional field defaults. When using older versions without this feature,
explicitly supply `"open_label_index":true,"style":{"display_fields":["~id"]}`:

```bash
curl -b hubble.cookies -X POST \
  'http://localhost:8088/api/v1.3/graphspaces/DEFAULT/graphs/hugegraph/schema/vertexlabels' \
  -H 'Content-Type: application/json' \
  -d '{"name":"http_demo_person","id_strategy":"AUTOMATIC","properties":[]}'
```

Missing or null `style` uses the standard style displaying `~id`;
missing or null `open_label_index` defaults to `true`, preserving explicit `false`.
Style fields use snake_case (`display_fields`, `join_symbols`), not `displayFields`.
`PRIMARY_KEY` types also require `properties` and `primary_keys`; create properties before labels.
Server schema uses a different request model without Hubble's visual style fields.

### Import graph elements through Hubble

`POST /api/v1.3/graphspaces/{space}/graphs/{graph}/import` accepts multipart field `file` containing JSON graph elements.
It does not accept raw CSV or a Loader job specification. Create the referenced schema first.
For example, with a `person` vertex label using `CUSTOMIZE_STRING` IDs and a `name` property,
and a `knows` edge label linking two `person` vertices, save this as `graph.json`:

```json
{
  "vertices": [
    {"id": "alice", "label": "person", "properties": {"name": "Alice"}},
    {"id": "bob", "label": "person", "properties": {"name": "Bob"}}
  ],
  "edges": [
    {"label": "knows", "source": "alice", "target": "bob", "properties": {}}
  ]
}
```

```bash
curl -b hubble.cookies -X POST \
  'http://localhost:8088/api/v1.3/graphspaces/DEFAULT/graphs/hugegraph/import' \
  -F 'file=@graph.json;type=application/json'
```

Both arrays are required; empty arrays perform an empty import. Supply all non-nullable schema properties.
Vertex IDs must match the schema ID strategy. Edge endpoints use `source` and `target`; a `file` key inside a vertex is not a data source.
This endpoint returns a graph view. Use the separate data-source/Loader workflow for CSV ingestion.

### Use GraphSpace permission presets

When Server disables custom GraphSpace role assignments, the legacy GraphSpace user POST is rejected by policy.
That endpoint assigns roles to an existing account; it is not account registration.
Use the permission presets exposed by Hubble, rather than inventing role IDs or disabling the Server policy.
For an existing account, an authorized GraphSpace manager can assign a preset using:

```bash
curl -b hubble.cookies -X PUT \
  'http://localhost:8088/api/v1.3/graphspaces/DEFAULT/auth/users/<user_id>/preset' \
  -H 'Content-Type: application/json' \
  -d '{"user_id":"<user_id>","username":"<username>","permission_preset":"GS_READ_ONLY"}'
```

Supported presets are `GS_READ_ONLY`, `GS_READ_WRITE` and `GS_ADMIN`, subject to the caller's grant permissions.
The account identity in the path and body must match. Anonymous mode has no account-management capability.

## Operations: inspect the standalone Server

Standalone **Operations** provides **Node Information** for Server only, with no PD/Store nodes or cluster overview.
Search nodes, filter health status, and open node details to inspect available version, system, JVM, and Server-backend metrics.
When metrics are unavailable or stale, use collection state and the last successful observation time;
a missing value is neither zero nor proof of health.

Anonymous mode can read operations information. With authentication enabled, operations are available only to administrators with the capability.
This is an observation and diagnosis interface, not a start/stop or scaling console.
The distributed supplement covers cluster overview and the PD/Store node hierarchy.

### Vermeer cluster health view

When Vermeer is deployed, Hubble offers a separate compute cluster health view under **Operations**. Collection is **disabled by default**;
when disabled it has a neutral status and does not reduce overall cluster health. It is independent of direct analysis (`vermeer.*`)
and must be enabled separately:

```properties
operations.vermeer.enabled=true
operations.vermeer.address=http://vermeer-master:6688
operations.vermeer.token_file=/path/to/vermeer-admin.token
```

> [!WARNING]
> Direct analysis (`vermeer.token_file`) can use narrower GraphSpace credentials, but operations collection calls `GET /api/v1/admin/cluster`
> and **requires administrator credentials** when Vermeer authentication is enabled. Do not reuse a restricted direct-analysis token;
> anonymous Vermeer can leave `operations.vermeer.token_file` empty. Set `operations.vermeer.address` to the Master HTTP origin including port only,
> without credentials, path, or query parameters.

- **Readiness and node topology**: Inspect Master readiness, registered Worker health, and cluster topology.
- **Resource metrics**: View running compute jobs, Worker CPU utilization, and process resident memory (RSS).
- **Fault isolation**: Credentials are read only on the backend. Timeouts, unreadable credentials, or offline Workers are distinguished from zero load.

## Keyboard shortcuts and graph interactions

Use the topbar shortcut-help button to see key bindings. Their scope differs: typing `?` in an input does not trigger global help.

| Action | Key or gesture | Scope |
|---|---|---|
| Open / close shortcut help | {{< kbd "?" >}} | Outside inputs and editors |
| Execute query | {{< kbd "Ctrl" "Enter" >}} / {{< kbd "Command" "Enter" >}} | Query editor |
| Run current algorithm | {{< kbd "Ctrl" "Enter" >}} / {{< kbd "Command" "Enter" >}} | Algorithm parameter form |
| Toggle graph fullscreen | {{< kbd "F" >}} | Click to focus the graph canvas first; not a global binding |
| Inspect element details | Click a vertex or edge | Graph result |
| Expand neighboring relationships | Double-click a vertex | Graph result |

## Diagnose connection and result issues

| Symptom | Check first |
|---|---|
| The Hubble page does not open | Check container status and `docker compose -p "$HUBBLE_DEMO_PROJECT" -f docker-compose.yml logs hubble` |
| The page opens but graphs are unavailable | Server health, a `server.direct_url` reachable from Hubble, and a shared network |
| Login appears or write actions are missing | Server authentication and account permissions; Hubble has no independent authentication switch |
| Expected data is missing | Current graph, sample load result, matching labels/properties; distinguish canvas display from stored data |
| No cluster overview | This example has no PD; see the distributed supplement |
{.wide .expand}

Configuration can affect displayed query size. `gremlin.suffix_limit` defaults to `250` and supplies `.limit(N)` appended to applicable Gremlin queries;
it is not a universal hard limit. `gremlin.vertex_degree_limit` (`100`) and `gremlin.edges_total_limit` (`500`) constrain expansion.
FILE uploads allow `csv,txt` by default, with 1 GB per file and 10 GB total. Override `upload_file.*` settings when needed.

## Stop the trial or build from source

When finished, run this in the main repository's `docker/` directory:

```bash {class="td-code-command" lineNos=false}
docker compose -p "${HUBBLE_DEMO_PROJECT:?}" -f docker-compose.yml down --volumes
```

This removes the project's containers, network, named volumes, and anonymous volume, losing the sample data and Hubble import tasks.
To retain data, omit `--volumes` when taking the deployment down and reuse the same project name when starting it again.

Building current master requires **JDK 17, Maven 3.9+, Python 3.9+, and stable Node.js 24 (at least 24.22.0)**,
with **pnpm 12.14.0** selected through Corepack. Maven no longer installs Node/Yarn automatically.

1. Follow the [Java 17 migration instructions](https://github.com/apache/hugegraph-toolchain/blob/master/docs/java17-migration.md)
   to install the Server SDK in an isolated Maven repository.
1. Follow the [Hubble source-build procedure](https://github.com/apache/hugegraph-toolchain/blob/master/hugegraph-hubble/README.md)
   to install Python dependencies and build Client, Loader, and Hubble with that same repository (skipping tests).
1. Open the resulting `hugegraph-hubble/apache-hugegraph-hubble-*` directory,
   configure Server connection settings in `conf/hugegraph-hubble.properties`, then start:

   ```bash {class="td-code-command" lineNos=false}
   bin/start-hubble.sh -d
   ```
{.steps}

Current master uses H2 2.x for metadata, with default JDBC URL `jdbc:h2:file:./data/hubble-v2;DB_CLOSE_ON_EXIT=FALSE`.
MySQL is no longer supported as Hubble's metadata database, but remains available as a Loader data source. Use a separate data directory for the new version
and retain the old Hubble distribution and its data. Before startup, Hubble checks the schema version marker read-only; old metadata is not automatically
migrated, so do not point the new version at the old database.

The bundled configuration binds to `localhost:8088`. `bin/stop-hubble.sh` requests graceful shutdown before forcing termination on timeout.
For development and testing, see the [Toolchain local test guide](/docs/guides/dev-test/toolchain-local-test/).
