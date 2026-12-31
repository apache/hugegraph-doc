---
title: "HugeGraph 1.8.0 Release Notes"
linkTitle: "Release-1.8.0"
weight: 1
---

> [!NOTE]
> WIP: This page is still being updated and may be refined anytime before the final 1.8.0 release. 🚧

### Runtime & Version Requirements

1.7.0
: The last release supporting **Java 11**.

1.8.0
: **Server, PD and Store require Java 17** for runtime and source builds.
: The graph traversal framework upgrades to **Apache TinkerPop 3.8.1** and the script engine to **Groovy 4.0.25**.
{.timeline}

### Release Overview

Across all four repositories, HugeGraph 1.8.0 includes **799 merged PRs** and welcomes **74 new contributors** (deduplicated across repositories).

| Repository | Compare | Merged PRs | Contributors (New) |
| --- | --- | ---: | ---: |
| [`apache/hugegraph`](https://github.com/apache/hugegraph) | [`1.7.0...1.8.0`](https://github.com/apache/hugegraph/compare/1.7.0...1.8.0) | 380 | 41 (35) |
| [`apache/hugegraph-toolchain`](https://github.com/apache/hugegraph-toolchain) | [`1.7.0...1.8.0`](https://github.com/apache/hugegraph-toolchain/compare/1.7.0...1.8.0) | 276 | 27 (23) |
| [`apache/hugegraph-computer`](https://github.com/apache/hugegraph-computer) | [`1.7.0...1.8.0`](https://github.com/apache/hugegraph-computer/compare/1.7.0...1.8.0) | 37 | 8 (6) |
| [`apache/hugegraph-ai`](https://github.com/apache/hugegraph-ai) | [`1.7.0...1.8.0`](https://github.com/apache/hugegraph-ai/compare/1.7.0...1.8.0) | 106 | 36 (31) |
| **Total** | — | **799** | **74 unique new** |

### Highlights & New Features

#### HugeGraph Server, PD & HStore
- **TinkerPop 3.8.1 & Groovy 4.0.25**: Adds support for `discard()`, `mergeV()`, `mergeE()`, and date steps (`datetime()`, `dateAdd()`, `dateDiff()`), plus improved count query visibility inside uncommitted transactions ([hugegraph#3263](https://github.com/apache/hugegraph/pull/3263)).
- **Query performance & APIs**: Executes local REST Gremlin queries in process ([hugegraph#3388](https://github.com/apache/hugegraph/pull/3388)), supports safe Cypher bound queries ([hugegraph#3289](https://github.com/apache/hugegraph/pull/3289)), indexes negative label queries ([hugegraph#3617](https://github.com/apache/hugegraph/pull/3617)), and adds an explicit graph schema clone API ([hugegraph#3439](https://github.com/apache/hugegraph/pull/3439)), `SameNeighborsBatchAPI` ([hugegraph#2825](https://github.com/apache/hugegraph/pull/2825)), and GraphSpace profile API ([hugegraph#2950](https://github.com/apache/hugegraph/pull/2950)).
- **Storage & platform expansion**: Upgrades to HBase `2.6.5` replacing `hbase-shaded` ([hugegraph#3021](https://github.com/apache/hugegraph/pull/3021)), adds explicit ToplingDB runtime selection ([hugegraph#3275](https://github.com/apache/hugegraph/pull/3275)), and enables RocksDB & Store gRPC builds on RISC-V ([hugegraph#3102](https://github.com/apache/hugegraph/pull/3102), [hugegraph#3666](https://github.com/apache/hugegraph/pull/3666)).
- **Cloud-native & observability**: Introduces the `hstore-cluster` Helm chart with `easy`/`strict` modes and optional SeaTunnel, Vermeer, and RAG integrations ([hugegraph#3218](https://github.com/apache/hugegraph/pull/3218), [hugegraph#3338](https://github.com/apache/hugegraph/pull/3338), [hugegraph#3402](https://github.com/apache/hugegraph/pull/3402), [hugegraph#3422](https://github.com/apache/hugegraph/pull/3422), [hugegraph#3450](https://github.com/apache/hugegraph/pull/3450)), runs PD/Store/Server containers as non-root ([hugegraph#3381](https://github.com/apache/hugegraph/pull/3381)), and adds quorum-aware PD `/v1/ready` plus per-store, leader, and recovery gauges ([hugegraph#3185](https://github.com/apache/hugegraph/pull/3185), [hugegraph#3357](https://github.com/apache/hugegraph/pull/3357), [hugegraph#3528](https://github.com/apache/hugegraph/pull/3528)).
- **Security & multi-Server consistency**: Stores logout state and IP allowlists in shared storage/PD ([hugegraph#3577](https://github.com/apache/hugegraph/pull/3577), [hugegraph#3589](https://github.com/apache/hugegraph/pull/3589)), verifies HTTPS certificate identity ([hugegraph#3307](https://github.com/apache/hugegraph/pull/3307)), and strengthens auth/GraphSpace checks across REST, Gremlin sessions, and algorithm jobs ([hugegraph#3189](https://github.com/apache/hugegraph/pull/3189), [hugegraph#3590](https://github.com/apache/hugegraph/pull/3590), [hugegraph#3616](https://github.com/apache/hugegraph/pull/3616), [hugegraph#3618](https://github.com/apache/hugegraph/pull/3618), [hugegraph#3658](https://github.com/apache/hugegraph/pull/3658)).

#### HugeGraph Toolchain (Hubble V2, Loader, Clients & Connectors)
- **Hubble V2 overhaul**: Rebuilt on Spring Boot `3.5.16`, React `19.3.1`, Vite `8.3.4`, TypeScript `6.0.3`, and `@antv/g6` `5.1.1` with unified capability-driven auth and GraphSpace presets ([toolchain#632](https://github.com/apache/hugegraph-toolchain/pull/632), [toolchain#743](https://github.com/apache/hugegraph-toolchain/pull/743), [toolchain#758](https://github.com/apache/hugegraph-toolchain/pull/758), [toolchain#781](https://github.com/apache/hugegraph-toolchain/pull/781), [toolchain#826](https://github.com/apache/hugegraph-toolchain/pull/826)).
- **Text2GQL & OLAP workbench**: Adds schema-aware Text2GQL queries ([toolchain#824](https://github.com/apache/hugegraph-toolchain/pull/824), [toolchain#873](https://github.com/apache/hugegraph-toolchain/pull/873)), separates OLTP and OLAP algorithm workflows ([toolchain#861](https://github.com/apache/hugegraph-toolchain/pull/861)), and integrates Vermeer health monitoring, personalized PageRank, and OLAP result sample previews ([toolchain#868](https://github.com/apache/hugegraph-toolchain/pull/868), [toolchain#871](https://github.com/apache/hugegraph-toolchain/pull/871), [toolchain#890](https://github.com/apache/hugegraph-toolchain/pull/890), [toolchain#891](https://github.com/apache/hugegraph-toolchain/pull/891)).
- **Loader, CDC & Spark upgrades**: Migrates CDC Loader to **Flink `2.2.1` / CDC `3.6.0-2.2` (Sink V2)** ([toolchain#786](https://github.com/apache/hugegraph-toolchain/pull/786)) and Spark Connector to **Spark `3.5.8`** ([toolchain#782](https://github.com/apache/hugegraph-toolchain/pull/782)); adds local CSV checkpoint resume ([toolchain#1021](https://github.com/apache/hugegraph-toolchain/pull/1021)), `--failure-mode true` replay ([toolchain#1022](https://github.com/apache/hugegraph-toolchain/pull/1022)), ORC/Parquet offset resume ([toolchain#1014](https://github.com/apache/hugegraph-toolchain/pull/1014)), streaming PostgreSQL JDBC reads ([toolchain#909](https://github.com/apache/hugegraph-toolchain/pull/909)), and Go client GraphSpace schema routing ([toolchain#799](https://github.com/apache/hugegraph-toolchain/pull/799)).

#### HugeGraph Computer & Vermeer
- **Vermeer operations & security**: Adds Vermeer Web UI build pipeline ([computer#348](https://github.com/apache/hugegraph-computer/pull/348)), `GET /api/v1/workers/availability` ([computer#366](https://github.com/apache/hugegraph-computer/pull/366)), `GET /api/v1/admin/cluster` ([computer#369](https://github.com/apache/hugegraph-computer/pull/369)), and file-backed credentials with versioned HMAC-SHA256 tokens ([computer#367](https://github.com/apache/hugegraph-computer/pull/367)).
- **Algorithm accuracy & compatibility**: Supports 5-/6-part edge IDs from HugeGraph 1.7+ ([computer#349](https://github.com/apache/hugegraph-computer/pull/349)); improves triangle count/clustering ([computer#377](https://github.com/apache/hugegraph-computer/pull/377)), cycle detection ([computer#380](https://github.com/apache/hugegraph-computer/pull/380)), betweenness centrality ([computer#375](https://github.com/apache/hugegraph-computer/pull/375)), closeness centrality ([computer#374](https://github.com/apache/hugegraph-computer/pull/374)), and Louvain output safety ([computer#371](https://github.com/apache/hugegraph-computer/pull/371), [computer#372](https://github.com/apache/hugegraph-computer/pull/372), [computer#373](https://github.com/apache/hugegraph-computer/pull/373)).

#### HugeGraph AI (`hugegraph-ai`)
- **New AI & ontology modules**: Introduces **`hugegraph-mcp`** V1 (16 `v2_core` tools, confirmed write plans, RS256 read-only Streamable HTTP on loopback; [ai#368](https://github.com/apache/hugegraph-ai/pull/368), [ai#382](https://github.com/apache/hugegraph-ai/pull/382), [ai#468](https://github.com/apache/hugegraph-ai/pull/468)), **Ontogeny** standalone ontology platform ([ai#380](https://github.com/apache/hugegraph-ai/pull/380)), and standalone **`hugegraph-llm-core`** SDK ([ai#387](https://github.com/apache/hugegraph-ai/pull/387), [ai#454](https://github.com/apache/hugegraph-ai/pull/454)).
- **GraphRAG & extraction APIs**: Adds `POST /graph/extract` with opt-in review and bounded repair ([ai#351](https://github.com/apache/hugegraph-ai/pull/351), [ai#372](https://github.com/apache/hugegraph-ai/pull/372)), text-based PDF uploads ([ai#356](https://github.com/apache/hugegraph-ai/pull/356)), opt-in `/rag` execution `trace` ([ai#411](https://github.com/apache/hugegraph-ai/pull/411)), and numeric vertex ID queries ([ai#329](https://github.com/apache/hugegraph-ai/pull/329)).
- **Python Client (`hugegraph-python`)**: Expands to **194 REST operations + 17 named OLAP algorithms** ([ai#392](https://github.com/apache/hugegraph-ai/pull/392)) with graphspace-scoped auth routing ([ai#325](https://github.com/apache/hugegraph-ai/pull/325)) and opt-in HTTP response size/deadline guard ([ai#467](https://github.com/apache/hugegraph-ai/pull/467)).

### Key Breaking Changes & Compatibility {.update tags="Gremlin, Configuration, Client"}

#### 1. Gremlin Traversal Changes

| Change | Impact | Migration |
| --- | --- | --- |
| Removed `has(key, traversal)` | Fails with `Invalid data type of query value` in Groovy | Use `has('age', gt(30))` or `filter(__.values('age').is(gt(30)))` |
| Removed `store()` & scoped `aggregate()` | Legacy step syntax no longer available | Use `aggregate('x')` (global) or `local(__.aggregate('x'))` (per-object) |
| `none()` renamed to `discard()` | Avoids conflict with collection predicate `none(P)` | Replace no-arg `none()` with `discard()` |
| Strict `by()` on missing properties | Drops vertices in `order().by()`, omits keys in `project().by()`, drops paths in `path().by()` | Wrap with `coalesce()` to supply explicit defaults |
| `choose()` branch semantics | Runs only the first matching branch; passes elements through when unmatched | Add `Pick.none` / `Pick.unproductive` with `discard()` if filtering is needed |
{.wide .expand}

> Full query comparisons and migration checklist: [HugeGraph 1.8.0 Gremlin Migration & Compatibility Guide](../guides/gremlin-migration-3.8).

#### 2. Runtime, Configuration & Client Compatibility

| Area | What Changed | Action Required |
| --- | --- | --- |
| **Java 17 / Python 3.12+** | Server, PD, Store, Toolchain, and Computer require **Java 17**; `hugegraph-ai` requires **Python 3.12–3.14** ([#3261](https://github.com/apache/hugegraph/pull/3261), [toolchain#783](https://github.com/apache/hugegraph-toolchain/pull/783), [computer#363](https://github.com/apache/hugegraph-computer/pull/363), [ai#389](https://github.com/apache/hugegraph-ai/pull/389)) | Upgrade runtime and build toolchains |
| **Shared foundation (`hugegraph-struct`)** | Core IDs, schema, queries, indexes, and codecs relocated; SPI and exception names changed (`HubbleException`, `ClientNotSupportException`) ([#3270](https://github.com/apache/hugegraph/pull/3270)) | Update plugin imports and `classImports` (`IdGenerator`); see [Shared Foundation Migration](../guides/shared-foundation-migration) |
| **Groovy script policies** | Default `hugegraph.script.security.mode=policy` rejects JVM `SecurityManager`, requires `EXECUTE`, caps sync `evaluationTimeout` at `30000` ms, adds `task.gremlin_timeout` (default `300` s) ([#3597](https://github.com/apache/hugegraph/pull/3597)) | Grant `EXECUTE` where needed; temporary rollback: `legacy` mode ([Security Guide](/docs/guides/security/#groovy-script-policies)) |
| **Serializer packages** | Moved from `...driver.ser.*` to `...util.ser.*` | Update serializer class names in `conf/gremlin-server.yaml` |
| **Client 1.5.0 & schema clone** | CRUD/schema work on Server 1.8.0; Gremlin fails without GraphSpace aliases and auth paths changed; Hubble schema clone calls the explicit 1.8.0 endpoint (`404` on older servers; [toolchain#870](https://github.com/apache/hugegraph-toolchain/pull/870)) | Upgrade Client or use HTTP endpoints |
| **Removed APIs & dev routes** | Legacy backends, `ConfigAuthenticator`, and old scheduler removed ([#3116](https://github.com/apache/hugegraph/pull/3116), [#2927](https://github.com/apache/hugegraph/pull/2927)); standalone disables `GraphSpaceAPI`/`ManagerAPI` ([#2966](https://github.com/apache/hugegraph/pull/2966)); PD/Store `/test` routes off by default ([#3551](https://github.com/apache/hugegraph/pull/3551)) | Opt in to debug routes only when needed (`pd.debug-rest.enabled: true` / `-Dapp.debug-rest.enabled=true`) |
| **Optional GPL dependencies** | `word-1.3.jar` is no longer bundled in Server ([#3295](https://github.com/apache/hugegraph/pull/3295)); `python-igraph` removed from `hugegraph-ai` ([ai#314](https://github.com/apache/hugegraph-ai/pull/314)) | Place `word-1.3.jar` in Server `lib/` if using `search.text_analyzer=word`, or switch to IK/SmartCN and rebuild search indexes |
{.wide .expand}

#### 3. Upgrade & Data Safety Checklist

**HStore**
- **No mixed-version rolling upgrades**: Server, PD, and Store must upgrade together because `hugegraph-struct` and OLAP keys (`[property ID][vertex ID]`) changed ([#3270](https://github.com/apache/hugegraph/pull/3270)).
- **Pre-upgrade GraphID check**: Run `bin/hugegraph-store-check.sh --check` offline on every stopped 1.7.0 Store to check for legacy reserved GraphID `0xFFFE` rows ([#3473](https://github.com/apache/hugegraph/pull/3473), [#3664](https://github.com/apache/hugegraph/pull/3664), [#3669](https://github.com/apache/hugegraph/pull/3669)).
- **Docker volumes**: 1.7.0 Docker Compose used anonymous volumes — back up or mount explicit volumes before upgrading ([#3622](https://github.com/apache/hugegraph/pull/3622)).
- **Write retries**: If a Store node changes while staging a transaction, the client re-stages the full batch ([#3586](https://github.com/apache/hugegraph/pull/3586)). If a deadline expires before Raft confirms, the write outcome is **unknown** — check stored data before retrying, especially additive updates ([#3575](https://github.com/apache/hugegraph/pull/3575)).
- **Schema updates**: Concurrent property appends to the same label are preserved when routed to the same Server ([#3600](https://github.com/apache/hugegraph/pull/3600)). Other HStore Servers refresh schema caches via PD events (schema metadata only; [#3481](https://github.com/apache/hugegraph/pull/3481)).

**Hubble V2**
- **Fresh H2 metadata DB required**: Automatic migration from H2 `1.4.199` to H2 `2.3.232` is not supported; start with a fresh metadata DB (old files are preserved; [toolchain#781](https://github.com/apache/hugegraph-toolchain/pull/781)).
- **User CSV import**: Quote fields if leading/trailing whitespace matters. Apache Commons CSV trims unquoted Unicode whitespace and rejects unclosed quotes ([toolchain#1030](https://github.com/apache/hugegraph-toolchain/pull/1030)).

**Loader & CDC**
- **CDC `UPDATE` behavior**: Under Flink `2.2.1` / CDC `3.6.0-2.2`, identity-changing `UPDATE` events fail before any writes or deletes ([toolchain#786](https://github.com/apache/hugegraph-toolchain/pull/786)).
- **Local CSV resume**: For one uncompressed local CSV input (file or directory) with default settings, each file tracks its own checkpoint. After a read limit or orderly shutdown, remove the limit and pass `--incremental-mode true` with the same mapping, input, graph, and progress directory ([toolchain#1021](https://github.com/apache/hugegraph-toolchain/pull/1021)). After a forced stop, timeout, or uncertain write, verify the graph first. Do not use this [resume procedure](https://github.com/apache/hugegraph-toolchain/blob/9b920563b5/hugegraph-loader/README.md#resume-a-local-csv-import) with split/compressed files, direct/restore mode, separate vertex pass, data clearing, input ranges, vertex filtering, edge limits, or generated short IDs.
- **Failure replay (`--failure-mode true`)**: Keeps the source checkpoint unchanged and leaves an empty `.error` file for completed inputs so the next run skips them. Use a dedicated failure directory per graph, omit file ranges/read limits, and note live replay rejects `--clear-all-data` ([toolchain#1022](https://github.com/apache/hugegraph-toolchain/pull/1022)). Identical failed lines share one entry — verify counts against the original input before replaying, and check graph/failure files before retrying additive updates after an interruption.
- **Vertex prefilter**: Optional prefilter tracks IDs separately per import and vertex label ([toolchain#979](https://github.com/apache/hugegraph-toolchain/pull/979)).

**Computer / Vermeer**
- **Matched versions**: Master rejects Workers reporting a different version — deploy `1.8.0` Master and Worker images together ([computer#370](https://github.com/apache/hugegraph-computer/pull/370)).
- **Output schema migrations**: Triangle count keys change from `INT` to `LONG` ([computer#377](https://github.com/apache/hugegraph-computer/pull/377)); cycle detection boolean keys change from `TEXT` to `INT` ([computer#380](https://github.com/apache/hugegraph-computer/pull/380)).
- **Task API & stop script**: `POST` on the native task collection now returns HTTP `405` — use `/api/v1/tasks/create` ([computer#368](https://github.com/apache/hugegraph-computer/pull/368)). Stop scripts no longer kill by host-wide process name ([computer#390](https://github.com/apache/hugegraph-computer/pull/390)).

**HugeGraph AI & Python Client**
- **Package & API**: PyPI name reverts to `hugegraph-python` ([ai#374](https://github.com/apache/hugegraph-ai/pull/374)); minimum Server is `1.5.0` ([ai#320](https://github.com/apache/hugegraph-ai/pull/320)); `snake_case` is canonical and manager `close()` is removed ([ai#392](https://github.com/apache/hugegraph-ai/pull/392)). `hugegraph-ml` stays at `1.7.0` ([ai#379](https://github.com/apache/hugegraph-ai/pull/379)).
- **Deployment & config**: Duplicate RAG Helm chart is retired in favor of the unified HugeGraph system Helm chart ([ai#393](https://github.com/apache/hugegraph-ai/pull/393)). External env vars/Secrets override `.env` and startup no longer writes back to mounted files ([ai#396](https://github.com/apache/hugegraph-ai/pull/396)).

---

### New Contributors

A warm welcome to all **74** first-time contributors across the HugeGraph repositories in 1.8.0:

- **hugegraph** (35): [@kenssa4eedfd](https://github.com/kenssa4eedfd) · [@bitflicker64](https://github.com/bitflicker64) · [@ChoHee15](https://github.com/ChoHee15) · [@slightsharp](https://github.com/slightsharp) · [@lokidundun](https://github.com/lokidundun) · [@pjfanning](https://github.com/pjfanning) · [@utafrali](https://github.com/utafrali) · [@caglareker](https://github.com/caglareker) · [@dpol1](https://github.com/dpol1) · [@vaijosh](https://github.com/vaijosh) · [@LegendPei](https://github.com/LegendPei) · [@Yeaury](https://github.com/Yeaury) · [@hingu-8103](https://github.com/hingu-8103) · [@Seanium](https://github.com/Seanium) · [@WaterWhisperer](https://github.com/WaterWhisperer) · [@1fanwang](https://github.com/1fanwang) · [@SebastianGruza](https://github.com/SebastianGruza) · [@byteayan](https://github.com/byteayan) · [@kalayciburak](https://github.com/kalayciburak) · [@arshilkxwork](https://github.com/arshilkxwork) · [@sadwitdastreetz](https://github.com/sadwitdastreetz) · [@Mihir-Rabari](https://github.com/Mihir-Rabari) · [@pallavithegod](https://github.com/pallavithegod) · [@vaidikgarg-bit](https://github.com/vaidikgarg-bit) · [@ShryukGrandhi](https://github.com/ShryukGrandhi) · [@Postroggy](https://github.com/Postroggy) · [@alexMarian704](https://github.com/alexMarian704) · [@arimu1](https://github.com/arimu1) · [@yuangu-chengzi](https://github.com/yuangu-chengzi) · [@sharanggupta](https://github.com/sharanggupta) · [@Anurag-S1ngh](https://github.com/Anurag-S1ngh) · [@WhelanLabs](https://github.com/WhelanLabs) · [@Muzimi006](https://github.com/Muzimi006) · [@tommyquak](https://github.com/tommyquak) · [@dragonknightk](https://github.com/dragonknightk)
- **hugegraph-toolchain** (23): [@kenssa4eedfd](https://github.com/kenssa4eedfd) · [@contrueCT](https://github.com/contrueCT) · [@lokidundun](https://github.com/lokidundun) · [@peakxy](https://github.com/peakxy) · [@SYaoJun](https://github.com/SYaoJun) · [@chgjin](https://github.com/chgjin) · [@bitflicker64](https://github.com/bitflicker64) · [@skrcode](https://github.com/skrcode) · [@looksaw2](https://github.com/looksaw2) · [@hingu-8103](https://github.com/hingu-8103) · [@diaohancai](https://github.com/diaohancai) · [@arshilkxwork](https://github.com/arshilkxwork) · [@bosprimigenious](https://github.com/bosprimigenious) · [@darkyellowcat](https://github.com/darkyellowcat) · [@IG-ABHINAV](https://github.com/IG-ABHINAV) · [@koyr-exem](https://github.com/koyr-exem) · [@n24q02m](https://github.com/n24q02m) · [@enonnay](https://github.com/enonnay) · [@Postroggy](https://github.com/Postroggy) · [@WaterWhisperer](https://github.com/WaterWhisperer) · [@dragonknightk](https://github.com/dragonknightk) · [@WhelanLabs](https://github.com/WhelanLabs) · [@scy7796](https://github.com/scy7796)
- **hugegraph-computer** (6): [@contrueCT](https://github.com/contrueCT) · [@lokidundun](https://github.com/lokidundun) · [@hutiefang76](https://github.com/hutiefang76) · [@hingu-8103](https://github.com/hingu-8103) · [@cruelyf](https://github.com/cruelyf) · [@bitflicker64](https://github.com/bitflicker64)
- **hugegraph-ai** (31): [@zyxxoo](https://github.com/zyxxoo) · [@contrueCT](https://github.com/contrueCT) · [@Muawiya-contact](https://github.com/Muawiya-contact) · [@lokidundun](https://github.com/lokidundun) · [@linmengmeng-1314](https://github.com/linmengmeng-1314) · [@zxuexingzhijie](https://github.com/zxuexingzhijie) · [@nw9663644-eng](https://github.com/nw9663644-eng) · [@Nishieee](https://github.com/Nishieee) · [@Gardenia-zx](https://github.com/Gardenia-zx) · [@neoblackcap](https://github.com/neoblackcap) · [@bitflicker64](https://github.com/bitflicker64) · [@PNHD](https://github.com/PNHD) · [@UIengF](https://github.com/UIengF) · [@JesusMan0529](https://github.com/JesusMan0529) · [@lplalbert](https://github.com/lplalbert) · [@iiiiSaber](https://github.com/iiiiSaber) · [@PDGGK](https://github.com/PDGGK) · [@scy7796](https://github.com/scy7796) · [@Rohan-Dedhia](https://github.com/Rohan-Dedhia) · [@kbob3687-hub](https://github.com/kbob3687-hub) · [@n24q02m](https://github.com/n24q02m) · [@zlh123123](https://github.com/zlh123123) · [@WaterWhisperer](https://github.com/WaterWhisperer) · [@skpandey885](https://github.com/skpandey885) · [@cyy081021](https://github.com/cyy081021) · [@lux-liang](https://github.com/lux-liang) · [@Gowtham-nekkala](https://github.com/Gowtham-nekkala) · [@YuxiaLumen](https://github.com/YuxiaLumen) · [@enonnay](https://github.com/enonnay) · [@2532249744](https://github.com/2532249744) · [@bosprimigenious](https://github.com/bosprimigenious)

> [!DETAILS]- **View each new contributor's first PR**
>
> | Repository | Contributor | First PR |
> | --- | --- | --- |
> | `hugegraph` | [@kenssa4eedfd](https://github.com/kenssa4eedfd) | [#2918](https://github.com/apache/hugegraph/pull/2918) |
> | `hugegraph` | [@bitflicker64](https://github.com/bitflicker64) | [#2925](https://github.com/apache/hugegraph/pull/2925) |
> | `hugegraph` | [@ChoHee15](https://github.com/ChoHee15) | [#2927](https://github.com/apache/hugegraph/pull/2927) |
> | `hugegraph` | [@slightsharp](https://github.com/slightsharp) | [#2943](https://github.com/apache/hugegraph/pull/2943) |
> | `hugegraph` | [@lokidundun](https://github.com/lokidundun) | [#2969](https://github.com/apache/hugegraph/pull/2969) |
> | `hugegraph` | [@pjfanning](https://github.com/pjfanning) | [#2973](https://github.com/apache/hugegraph/pull/2973) |
> | `hugegraph` | [@utafrali](https://github.com/utafrali) | [#2987](https://github.com/apache/hugegraph/pull/2987) |
> | `hugegraph` | [@caglareker](https://github.com/caglareker) | [#3003](https://github.com/apache/hugegraph/pull/3003) |
> | `hugegraph` | [@dpol1](https://github.com/dpol1) | [#2997](https://github.com/apache/hugegraph/pull/2997) |
> | `hugegraph` | [@vaijosh](https://github.com/vaijosh) | [#3021](https://github.com/apache/hugegraph/pull/3021) |
> | `hugegraph` | [@LegendPei](https://github.com/LegendPei) | [#3034](https://github.com/apache/hugegraph/pull/3034) |
> | `hugegraph` | [@Yeaury](https://github.com/Yeaury) | [#3008](https://github.com/apache/hugegraph/pull/3008) |
> | `hugegraph` | [@hingu-8103](https://github.com/hingu-8103) | [#3089](https://github.com/apache/hugegraph/pull/3089) |
> | `hugegraph` | [@Seanium](https://github.com/Seanium) | [#3102](https://github.com/apache/hugegraph/pull/3102) |
> | `hugegraph` | [@WaterWhisperer](https://github.com/WaterWhisperer) | [#3173](https://github.com/apache/hugegraph/pull/3173) |
> | `hugegraph` | [@1fanwang](https://github.com/1fanwang) | [#3178](https://github.com/apache/hugegraph/pull/3178) |
> | `hugegraph` | [@SebastianGruza](https://github.com/SebastianGruza) | [#3204](https://github.com/apache/hugegraph/pull/3204) |
> | `hugegraph` | [@byteayan](https://github.com/byteayan) | [#3244](https://github.com/apache/hugegraph/pull/3244) |
> | `hugegraph` | [@kalayciburak](https://github.com/kalayciburak) | [#3291](https://github.com/apache/hugegraph/pull/3291) |
> | `hugegraph` | [@arshilkxwork](https://github.com/arshilkxwork) | [#3290](https://github.com/apache/hugegraph/pull/3290) |
> | `hugegraph` | [@sadwitdastreetz](https://github.com/sadwitdastreetz) | [#2825](https://github.com/apache/hugegraph/pull/2825) |
> | `hugegraph` | [@Mihir-Rabari](https://github.com/Mihir-Rabari) | [#3367](https://github.com/apache/hugegraph/pull/3367) |
> | `hugegraph` | [@pallavithegod](https://github.com/pallavithegod) | [#3358](https://github.com/apache/hugegraph/pull/3358) |
> | `hugegraph` | [@vaidikgarg-bit](https://github.com/vaidikgarg-bit) | [#3404](https://github.com/apache/hugegraph/pull/3404) |
> | `hugegraph` | [@ShryukGrandhi](https://github.com/ShryukGrandhi) | [#3409](https://github.com/apache/hugegraph/pull/3409) |
> | `hugegraph` | [@Postroggy](https://github.com/Postroggy) | [#3449](https://github.com/apache/hugegraph/pull/3449) |
> | `hugegraph` | [@alexMarian704](https://github.com/alexMarian704) | [#3483](https://github.com/apache/hugegraph/pull/3483) |
> | `hugegraph` | [@arimu1](https://github.com/arimu1) | [#3488](https://github.com/apache/hugegraph/pull/3488) |
> | `hugegraph` | [@yuangu-chengzi](https://github.com/yuangu-chengzi) | [#3560](https://github.com/apache/hugegraph/pull/3560) |
> | `hugegraph` | [@sharanggupta](https://github.com/sharanggupta) | [#3558](https://github.com/apache/hugegraph/pull/3558) |
> | `hugegraph` | [@Anurag-S1ngh](https://github.com/Anurag-S1ngh) | [#3528](https://github.com/apache/hugegraph/pull/3528) |
> | `hugegraph` | [@WhelanLabs](https://github.com/WhelanLabs) | [#3600](https://github.com/apache/hugegraph/pull/3600) |
> | `hugegraph` | [@Muzimi006](https://github.com/Muzimi006) | [#3578](https://github.com/apache/hugegraph/pull/3578) |
> | `hugegraph` | [@tommyquak](https://github.com/tommyquak) | [#3485](https://github.com/apache/hugegraph/pull/3485) |
> | `hugegraph` | [@dragonknightk](https://github.com/dragonknightk) | [#3663](https://github.com/apache/hugegraph/pull/3663) |
> | `hugegraph-toolchain` | [@kenssa4eedfd](https://github.com/kenssa4eedfd) | [#704](https://github.com/apache/hugegraph-toolchain/pull/704) |
> | `hugegraph-toolchain` | [@contrueCT](https://github.com/contrueCT) | [#716](https://github.com/apache/hugegraph-toolchain/pull/716) |
> | `hugegraph-toolchain` | [@lokidundun](https://github.com/lokidundun) | [#724](https://github.com/apache/hugegraph-toolchain/pull/724) |
> | `hugegraph-toolchain` | [@peakxy](https://github.com/peakxy) | [#725](https://github.com/apache/hugegraph-toolchain/pull/725) |
> | `hugegraph-toolchain` | [@SYaoJun](https://github.com/SYaoJun) | [#726](https://github.com/apache/hugegraph-toolchain/pull/726) |
> | `hugegraph-toolchain` | [@chgjin](https://github.com/chgjin) | [#714](https://github.com/apache/hugegraph-toolchain/pull/714) |
> | `hugegraph-toolchain` | [@bitflicker64](https://github.com/bitflicker64) | [#755](https://github.com/apache/hugegraph-toolchain/pull/755) |
> | `hugegraph-toolchain` | [@skrcode](https://github.com/skrcode) | [#763](https://github.com/apache/hugegraph-toolchain/pull/763) |
> | `hugegraph-toolchain` | [@looksaw2](https://github.com/looksaw2) | [#760](https://github.com/apache/hugegraph-toolchain/pull/760) |
> | `hugegraph-toolchain` | [@hingu-8103](https://github.com/hingu-8103) | [#796](https://github.com/apache/hugegraph-toolchain/pull/796) |
> | `hugegraph-toolchain` | [@diaohancai](https://github.com/diaohancai) | [#577](https://github.com/apache/hugegraph-toolchain/pull/577) |
> | `hugegraph-toolchain` | [@arshilkxwork](https://github.com/arshilkxwork) | [#828](https://github.com/apache/hugegraph-toolchain/pull/828) |
> | `hugegraph-toolchain` | [@bosprimigenious](https://github.com/bosprimigenious) | [#894](https://github.com/apache/hugegraph-toolchain/pull/894) |
> | `hugegraph-toolchain` | [@darkyellowcat](https://github.com/darkyellowcat) | [#902](https://github.com/apache/hugegraph-toolchain/pull/902) |
> | `hugegraph-toolchain` | [@IG-ABHINAV](https://github.com/IG-ABHINAV) | [#903](https://github.com/apache/hugegraph-toolchain/pull/903) |
> | `hugegraph-toolchain` | [@koyr-exem](https://github.com/koyr-exem) | [#909](https://github.com/apache/hugegraph-toolchain/pull/909) |
> | `hugegraph-toolchain` | [@n24q02m](https://github.com/n24q02m) | [#913](https://github.com/apache/hugegraph-toolchain/pull/913) |
> | `hugegraph-toolchain` | [@enonnay](https://github.com/enonnay) | [#1018](https://github.com/apache/hugegraph-toolchain/pull/1018) |
> | `hugegraph-toolchain` | [@Postroggy](https://github.com/Postroggy) | [#1025](https://github.com/apache/hugegraph-toolchain/pull/1025) |
> | `hugegraph-toolchain` | [@WaterWhisperer](https://github.com/WaterWhisperer) | [#1023](https://github.com/apache/hugegraph-toolchain/pull/1023) |
> | `hugegraph-toolchain` | [@dragonknightk](https://github.com/dragonknightk) | [#1029](https://github.com/apache/hugegraph-toolchain/pull/1029) |
> | `hugegraph-toolchain` | [@WhelanLabs](https://github.com/WhelanLabs) | [#1040](https://github.com/apache/hugegraph-toolchain/pull/1040) |
> | `hugegraph-toolchain` | [@scy7796](https://github.com/scy7796) | [#914](https://github.com/apache/hugegraph-toolchain/pull/914) |
> | `hugegraph-computer` | [@contrueCT](https://github.com/contrueCT) | [#346](https://github.com/apache/hugegraph-computer/pull/346) |
> | `hugegraph-computer` | [@lokidundun](https://github.com/lokidundun) | [#348](https://github.com/apache/hugegraph-computer/pull/348) |
> | `hugegraph-computer` | [@hutiefang76](https://github.com/hutiefang76) | [#349](https://github.com/apache/hugegraph-computer/pull/349) |
> | `hugegraph-computer` | [@hingu-8103](https://github.com/hingu-8103) | [#352](https://github.com/apache/hugegraph-computer/pull/352) |
> | `hugegraph-computer` | [@cruelyf](https://github.com/cruelyf) | [#356](https://github.com/apache/hugegraph-computer/pull/356) |
> | `hugegraph-computer` | [@bitflicker64](https://github.com/bitflicker64) | [#382](https://github.com/apache/hugegraph-computer/pull/382) |
> | `hugegraph-ai` | [@zyxxoo](https://github.com/zyxxoo) | [#314](https://github.com/apache/hugegraph-ai/pull/314) |
> | `hugegraph-ai` | [@contrueCT](https://github.com/contrueCT) | [#318](https://github.com/apache/hugegraph-ai/pull/318) |
> | `hugegraph-ai` | [@Muawiya-contact](https://github.com/Muawiya-contact) | [#320](https://github.com/apache/hugegraph-ai/pull/320) |
> | `hugegraph-ai` | [@lokidundun](https://github.com/lokidundun) | [#328](https://github.com/apache/hugegraph-ai/pull/328) |
> | `hugegraph-ai` | [@linmengmeng-1314](https://github.com/linmengmeng-1314) | [#338](https://github.com/apache/hugegraph-ai/pull/338) |
> | `hugegraph-ai` | [@zxuexingzhijie](https://github.com/zxuexingzhijie) | [#335](https://github.com/apache/hugegraph-ai/pull/335) |
> | `hugegraph-ai` | [@nw9663644-eng](https://github.com/nw9663644-eng) | [#356](https://github.com/apache/hugegraph-ai/pull/356) |
> | `hugegraph-ai` | [@Nishieee](https://github.com/Nishieee) | [#351](https://github.com/apache/hugegraph-ai/pull/351) |
> | `hugegraph-ai` | [@Gardenia-zx](https://github.com/Gardenia-zx) | [#323](https://github.com/apache/hugegraph-ai/pull/323) |
> | `hugegraph-ai` | [@neoblackcap](https://github.com/neoblackcap) | [#329](https://github.com/apache/hugegraph-ai/pull/329) |
> | `hugegraph-ai` | [@bitflicker64](https://github.com/bitflicker64) | [#367](https://github.com/apache/hugegraph-ai/pull/367) |
> | `hugegraph-ai` | [@PNHD](https://github.com/PNHD) | [#375](https://github.com/apache/hugegraph-ai/pull/375) |
> | `hugegraph-ai` | [@UIengF](https://github.com/UIengF) | [#368](https://github.com/apache/hugegraph-ai/pull/368) |
> | `hugegraph-ai` | [@JesusMan0529](https://github.com/JesusMan0529) | [#377](https://github.com/apache/hugegraph-ai/pull/377) |
> | `hugegraph-ai` | [@lplalbert](https://github.com/lplalbert) | [#423](https://github.com/apache/hugegraph-ai/pull/423) |
> | `hugegraph-ai` | [@iiiiSaber](https://github.com/iiiiSaber) | [#438](https://github.com/apache/hugegraph-ai/pull/438) |
> | `hugegraph-ai` | [@PDGGK](https://github.com/PDGGK) | [#433](https://github.com/apache/hugegraph-ai/pull/433) |
> | `hugegraph-ai` | [@scy7796](https://github.com/scy7796) | [#446](https://github.com/apache/hugegraph-ai/pull/446) |
> | `hugegraph-ai` | [@Rohan-Dedhia](https://github.com/Rohan-Dedhia) | [#448](https://github.com/apache/hugegraph-ai/pull/448) |
> | `hugegraph-ai` | [@kbob3687-hub](https://github.com/kbob3687-hub) | [#444](https://github.com/apache/hugegraph-ai/pull/444) |
> | `hugegraph-ai` | [@n24q02m](https://github.com/n24q02m) | [#454](https://github.com/apache/hugegraph-ai/pull/454) |
> | `hugegraph-ai` | [@zlh123123](https://github.com/zlh123123) | [#485](https://github.com/apache/hugegraph-ai/pull/485) |
> | `hugegraph-ai` | [@WaterWhisperer](https://github.com/WaterWhisperer) | [#496](https://github.com/apache/hugegraph-ai/pull/496) |
> | `hugegraph-ai` | [@skpandey885](https://github.com/skpandey885) | [#480](https://github.com/apache/hugegraph-ai/pull/480) |
> | `hugegraph-ai` | [@cyy081021](https://github.com/cyy081021) | [#475](https://github.com/apache/hugegraph-ai/pull/475) |
> | `hugegraph-ai` | [@lux-liang](https://github.com/lux-liang) | [#495](https://github.com/apache/hugegraph-ai/pull/495) |
> | `hugegraph-ai` | [@Gowtham-nekkala](https://github.com/Gowtham-nekkala) | [#487](https://github.com/apache/hugegraph-ai/pull/487) |
> | `hugegraph-ai` | [@YuxiaLumen](https://github.com/YuxiaLumen) | [#490](https://github.com/apache/hugegraph-ai/pull/490) |
> | `hugegraph-ai` | [@enonnay](https://github.com/enonnay) | [#466](https://github.com/apache/hugegraph-ai/pull/466) |
> | `hugegraph-ai` | [@2532249744](https://github.com/2532249744) | [#497](https://github.com/apache/hugegraph-ai/pull/497) |
> | `hugegraph-ai` | [@bosprimigenious](https://github.com/bosprimigenious) | [#411](https://github.com/apache/hugegraph-ai/pull/411) |

---

### Full PR Changelog

> Detailed PR lists are collapsed by default to keep this page easy to scan. Expand any category below to inspect individual PRs.

### hugegraph

#### API Changes (20)

> [!DETAILS]- **Show all 20 API change PRs**
>
> - **BREAKING CHANGE**: chore(server): remove outdated ConfigAuthenticator [#2927](https://github.com/apache/hugegraph/pull/2927) (@ChoHee15) — Outdated `ConfigAuthenticator` removed
> - **BREAKING CHANGE**: refactor(server): disable GraphSpaceAPI and ManagerAPI in standalone mode [#2966](https://github.com/apache/hugegraph/pull/2966) (@contrueCT) — `GraphSpaceAPI` and `ManagerAPI` disabled in standalone mode
> - refactor(server): allow TinkerPop exceptions in Gremlin resp [#2987](https://github.com/apache/hugegraph/pull/2987) (@utafrali)
> - refactor(server): disable legacy master-worker scheduler logic [#3082](https://github.com/apache/hugegraph/pull/3082) (@Tsukilc)
> - **BREAKING CHANGE**: chore: remove legacy backends [#3116](https://github.com/apache/hugegraph/pull/3116) (@LegendPei) — Legacy backend modules (MySQL/PostgreSQL/Cassandra/ScyllaDB/etc.) removed
> - refactor(server): adapt REST API for hubble & enhance k8s mode [#3159](https://github.com/apache/hugegraph/pull/3159) (@imbajin)
> - refactor(server): remove legacy scheduler code [p2] [#3244](https://github.com/apache/hugegraph/pull/3244) (@byteayan)
> - refactor(server): remove the inactive master redirect filter [#3246](https://github.com/apache/hugegraph/pull/3246) (@byteayan)
> - fix: remove duplicate TokenGenerator from hugegraph-struct [#3257](https://github.com/apache/hugegraph/pull/3257) (@bitflicker64)
> - **BREAKING CHANGE**: prepare the basic Java17 env (1/3) [#3261](https://github.com/apache/hugegraph/pull/3261) (@contrueCT) — Java 17 build and runtime baseline required (drops Java 11 for Server/PD/Store)
> - **BREAKING CHANGE**: refactor(server): preserve core gremlin semantics (2/3) [#3262](https://github.com/apache/hugegraph/pull/3262) (@contrueCT) — Gremlin query semantics adjustments prior to TinkerPop 3.8.1
> - **BREAKING CHANGE**: refactor(server): upgrade TinkerPop to 3.8.1 with compatibility gates (3/3) [#3263](https://github.com/apache/hugegraph/pull/3263) (@contrueCT) — TinkerPop 3.5.1 → 3.8.1, Groovy 2.5.23 → 4.0.25, SnakeYAML 2.2, Spring Boot 2.5.15, Log4j 2.18.0, Netty 4.1.137.Final; GraphBinary GString/DATE normalization
> - **BREAKING CHANGE**: refactor(struct): consolidate shared graph-core foundations [#3270](https://github.com/apache/hugegraph/pull/3270) (@imbajin) — Shared classes moved to `hugegraph-struct`/`hugegraph-common`; Core duplicates removed; `HugeGraph.sameAs(HugeGraphSupplier)`, `GraphSerializer.writeIndex/readIndex`, `HugeElement` SPI changed; HStore OLAP key format `[property ID][vertex ID]`; downstream exception renames (`HubbleException`, `ClientNotSupportException`); coordinated Server/PD/Store upgrade required
> - **BREAKING CHANGE**: fix(struct): exclude optional word from runtime [#3295](https://github.com/apache/hugegraph/pull/3295) (@imbajin) — GPLv3-only `word:1.3` analyzer jar removed from standard distributions (must be installed separately if used)
> - refactor(server): handle SameNeighborsBatchAPI diff for client [#2825](https://github.com/apache/hugegraph/pull/2825) (@sadwitdastreetz)
> - refactor(pd): make the RaftEngine constructor private [#3380](https://github.com/apache/hugegraph/pull/3380) (@byteayan)
> - fix: preserve traversal and PD client contracts [#3395](https://github.com/apache/hugegraph/pull/3395) (@imbajin)
> - fix(api): clarify indexed resource paths [#3431](https://github.com/apache/hugegraph/pull/3431) (@imbajin)
> - **BREAKING CHANGE**: fix: disable development REST routes by default [#3551](https://github.com/apache/hugegraph/pull/3551) (@imbajin) — PD and Store development `/test` REST routes disabled by default (opt-in via `pd.debug-rest.enabled: true` / `-Dapp.debug-rest.enabled=true`)
> - **BREAKING CHANGE**: feat(server): enforce Groovy script policies by default [#3597](https://github.com/apache/hugegraph/pull/3597) (@imbajin) — Groovy script policies (`hugegraph.script.security.mode=policy`) enabled by default on Server & Store; rejects JVM `SecurityManager`; requires `EXECUTE` permission; caps sync `evaluationTimeout` at 30000 ms

#### Feature Changes (33)

> [!DETAILS]- **Show all 33 feature PRs**
>
> - feat(server): add gs profile api [#2950](https://github.com/apache/hugegraph/pull/2950) (@Tsukilc)
> - optimize(api): add warning logs for load-based request rejection [#2972](https://github.com/apache/hugegraph/pull/2972) (@contrueCT)
> - perf(docker): improve all images build cache efficiency [#3025](https://github.com/apache/hugegraph/pull/3025) (@bitflicker64)
> - feat(server): use HBase 2.6 to replace hbase-shaded & support docker-compose way [#3021](https://github.com/apache/hugegraph/pull/3021) (@vaijosh)
> - refactor(server): optimize rockdb batch query perf [#2982](https://github.com/apache/hugegraph/pull/2982) (@lokidundun)
> - feat(server): adapt Hubble 2.0 & add graph/role management [#3008](https://github.com/apache/hugegraph/pull/3008) (@Yeaury)
> - perf(docker): build Java artifacts natively [#3092](https://github.com/apache/hugegraph/pull/3092) (@imbajin)
> - feat: support secure Hubble monitoring targets [#3096](https://github.com/apache/hugegraph/pull/3096) (@imbajin)
> - feat(server): support build & use(RocksDB) on RISC-V [#3102](https://github.com/apache/hugegraph/pull/3102) (@Seanium)
> - perf(docker): share reactor build across images [#3171](https://github.com/apache/hugegraph/pull/3171) (@imbajin)
> - feat(pd): add quorum-aware /v1/ready endpoint and raft gauges [#3185](https://github.com/apache/hugegraph/pull/3185) (@bitflicker64)
> - perf(docker): reuse runtime layers and scope Maven builds [#3194](https://github.com/apache/hugegraph/pull/3194) (@lokidundun)
> - feat(helm): add hstore-cluster k8s deployment chart [#3218](https://github.com/apache/hugegraph/pull/3218) (@bitflicker64)
> - feat: add explicit ToplingDB runtime selection [#3275](https://github.com/apache/hugegraph/pull/3275) (@imbajin)
> - feat(server): support cypher bound queries safely [#3289](https://github.com/apache/hugegraph/pull/3289) (@imbajin)
> - refactor(server): update arthas to 4.1.5 [#3333](https://github.com/apache/hugegraph/pull/3333) (@imbajin)
> - feat(server): coordinate loading owners [#3331](https://github.com/apache/hugegraph/pull/3331) (@imbajin)
> - refactor(pd): export per-store state and leader count gauges [#3357](https://github.com/apache/hugegraph/pull/3357) (@arshilkxwork)
> - refactor(helm): add OCI distribution metadata [#3361](https://github.com/apache/hugegraph/pull/3361) (@imbajin)
> - perf(struct): grow serialization buffers geometrically [#3390](https://github.com/apache/hugegraph/pull/3390) (@imbajin)
> - feat(docker): run PD, Store and Server images as a non-root user [#3381](https://github.com/apache/hugegraph/pull/3381) (@byteayan)
> - feat(helm): integrate native SeaTunnel hybrid deployment [#3402](https://github.com/apache/hugegraph/pull/3402) (@imbajin)
> - feat(helm): integrate optional Vermeer with Hubble [#3422](https://github.com/apache/hugegraph/pull/3422) (@imbajin)
> - feat(helm): connect Vermeer operations health [#3434](https://github.com/apache/hugegraph/pull/3434) (@imbajin)
> - feat(server): add explicit graph schema clone API [#3439](https://github.com/apache/hugegraph/pull/3439) (@imbajin)
> - feat(helm): retain cluster bootstrap topology [#3429](https://github.com/apache/hugegraph/pull/3429) (@imbajin)
> - feat(helm): integrate optional HugeGraph RAG deployment [#3450](https://github.com/apache/hugegraph/pull/3450) (@imbajin)
> - feat(store): export recovery progress gauges [#3528](https://github.com/apache/hugegraph/pull/3528) (@Anurag-S1ngh)
> - feat(server): execute local REST Gremlin in process [#3388](https://github.com/apache/hugegraph/pull/3388) (@contrueCT)
> - chore(rpc): upgrade SOFARPC to 5.12.0 [#3587](https://github.com/apache/hugegraph/pull/3587) (@bitflicker64)
> - feat(server): index negative label queries [#3617](https://github.com/apache/hugegraph/pull/3617) (@contrueCT)
> - feat(store): prepare & guard legacy GraphID upgrades [#3473](https://github.com/apache/hugegraph/pull/3473) (@imbajin)
> - feat(store): prototype isolated offline GraphID conversion [#3430](https://github.com/apache/hugegraph/pull/3430) (@imbajin)

#### Option Changes (17)

> [!DETAILS]- **Show all 17 option change PRs**
>
> - refactor(server): support update TTL in labels & enhance configs [#2938](https://github.com/apache/hugegraph/pull/2938) (@imbajin)
> - refactor(server): unify URL configs when scheme is missing [#2944](https://github.com/apache/hugegraph/pull/2944) (@bitflicker64)
> - feat(server) : make buffer max capacity configurable [#3049](https://github.com/apache/hugegraph/pull/3049) (@LegendPei)
> - fix(server): configure finite DNS cache TTL [#3126](https://github.com/apache/hugegraph/pull/3126) (@bitflicker64)
> - fix(dist): gate init-store on a dedicated init_store.enabled option [#3119](https://github.com/apache/hugegraph/pull/3119) (@bitflicker64)
> - fix(docker): make the Server startup timeout configurable [#3187](https://github.com/apache/hugegraph/pull/3187) (@bitflicker64)
> - refactor(server): respect cgroup heap limits [#3320](https://github.com/apache/hugegraph/pull/3320) (@imbajin)
> - refactor(server): honor cgroup reclaim protection [#3325](https://github.com/apache/hugegraph/pull/3325) (@imbajin)
> - feat(helm): support easy & strict mode for k8s deployment [#3338](https://github.com/apache/hugegraph/pull/3338) (@imbajin)
> - feat(docker): map server.urls_to_pd and server.deploy_in_k8s from env [#3352](https://github.com/apache/hugegraph/pull/3352) (@byteayan)
> - fix(pd): configure quota metadata namespace [#3400](https://github.com/apache/hugegraph/pull/3400) (@imbajin)
> - fix(store): honor configured raft segment size [#3420](https://github.com/apache/hugegraph/pull/3420) (@imbajin)
> - fix(store): honor metrics and worker settings [#3508](https://github.com/apache/hugegraph/pull/3508) (@imbajin)
> - fix(pd): validate configuration inputs [#3511](https://github.com/apache/hugegraph/pull/3511) (@imbajin)
> - fix(common): preserve resource defaults [#3530](https://github.com/apache/hugegraph/pull/3530) (@imbajin)
> - fix(store): apply disk placement threshold [#3548](https://github.com/apache/hugegraph/pull/3548) (@imbajin)
> - fix(docker): scope Server bootstrap credentials [#3619](https://github.com/apache/hugegraph/pull/3619) (@contrueCT)

#### Bug Fixes (238)

> [!DETAILS]- **Show all 238 bug fix PRs**
>
> - refactor(store): fix reflection parameter error and extract duplicate methods to RaftReflectionUtil [#2906](https://github.com/apache/hugegraph/pull/2906) (@contrueCT)
> - fix: use slim docker image [#2903](https://github.com/apache/hugegraph/pull/2903) (@Pengzna)
> - fix(pd): pd raft-follower failed to get leader address due to npe [#2919](https://github.com/apache/hugegraph/pull/2919) (@Soyaazz)
> - fix(server): fix npe in non-auth mode [#2912](https://github.com/apache/hugegraph/pull/2912) (@Tsukilc)
> - fix: optimize code and update risky deps [#2918](https://github.com/apache/hugegraph/pull/2918) (@kenssa4eedfd)
> - fix(consumers): prevent await deadlock on ContextCallable failure [#2941](https://github.com/apache/hugegraph/pull/2941) (@bitflicker64)
> - fix(pd): resolve hostname entries in IpAuthHandler allowlist [#2962](https://github.com/apache/hugegraph/pull/2962) (@bitflicker64)
> - fix(pd): add timeout and null-safety to getLeaderGrpcAddress() [#2961](https://github.com/apache/hugegraph/pull/2961) (@bitflicker64)
> - fix(dist): use HTTPS for Travis download URLs [#2973](https://github.com/apache/hugegraph/pull/2973) (@pjfanning)
> - fix(docker): enable docker logs for pd/store/server containers [#2980](https://github.com/apache/hugegraph/pull/2980) (@bitflicker64)
> - fix(query): handle conflicting edge label conditions safely [#2990](https://github.com/apache/hugegraph/pull/2990) (@contrueCT)
> - fix(server): guard count strategy on negative bounds [#2993](https://github.com/apache/hugegraph/pull/2993) (@contrueCT)
> - fix: enable CI badges displaying normally [#2996](https://github.com/apache/hugegraph/pull/2996) (@lokidundun)
> - fix(docker): skip partition wait for standalone rocksdb mode [#3000](https://github.com/apache/hugegraph/pull/3000) (@imbajin)
> - fix(pd): populate memberSize in GET / endpoint response [#3003](https://github.com/apache/hugegraph/pull/3003) (@caglareker)
> - fix(server): fix check_port port extraction for schemeless URLs [#3005](https://github.com/apache/hugegraph/pull/3005) (@bitflicker64)
> - fix(server): auto-recover session after Cassandra restart [#2997](https://github.com/apache/hugegraph/pull/2997) (@dpol1)
> - fix(server): sync hstore schema cache clears [#3011](https://github.com/apache/hugegraph/pull/3011) (@dpol1)
> - fix(server): normalize bool range predicates in gremlin filters [#2991](https://github.com/apache/hugegraph/pull/2991) (@contrueCT)
> - fix(server): align cache event actions in legacy EventHub path [#3017](https://github.com/apache/hugegraph/pull/3017) (@dpol1)
> - fix(server): different graph name share the same backend [#3027](https://github.com/apache/hugegraph/pull/3027) (@Soyaazz)
> - fix(server): keep schema ~create_time as Date after reload [#3026](https://github.com/apache/hugegraph/pull/3026) (@dpol1)
> - fix(server): avoid extracting text range filters [#3034](https://github.com/apache/hugegraph/pull/3034) (@LegendPei)
> - fix(server): normalize typed DEFAULT_VALUE after JSON reload [#3035](https://github.com/apache/hugegraph/pull/3035) (@dpol1)
> - fix(server): fix foreground mode exit code propagation in startup scripts [#3044](https://github.com/apache/hugegraph/pull/3044) (@bitflicker64)
> - fix(server): handle match() in no index case [#3039](https://github.com/apache/hugegraph/pull/3039) (@LegendPei)
> - fix(pd,store): fg mode exit code propagation in startup scripts [#3047](https://github.com/apache/hugegraph/pull/3047) (@bitflicker64)
> - fix(docker): supervise Java process in entrypoints instead of tail -f /dev/null [#3051](https://github.com/apache/hugegraph/pull/3051) (@bitflicker64)
> - fix(core): align count strategy connective steps [#3037](https://github.com/apache/hugegraph/pull/3037) (@contrueCT)
> - fix: gremlin-console.sh fails on Mac M/ARM CPU #3050 [#3050](https://github.com/apache/hugegraph/pull/3050) (@vaijosh)
> - fix(core): ref-count store event listener to fix owner-first close leak [#3058](https://github.com/apache/hugegraph/pull/3058) (@dpol1)
> - fix(server): avoid loading huge task results for metadata queries [#3060](https://github.com/apache/hugegraph/pull/3060) (@contrueCT)
> - fix(core): self-heal etcd meta watch on transport reconnect [#3062](https://github.com/apache/hugegraph/pull/3062) (@dpol1)
> - fix(core): keep unsafe range filters local [#3068](https://github.com/apache/hugegraph/pull/3068) (@LegendPei)
> - fix(server): skip unsafe count optm for nested predicates [#3100](https://github.com/apache/hugegraph/pull/3100) (@lokidundun)
> - fix(server): handle repeated range predicates correctly [#3122](https://github.com/apache/hugegraph/pull/3122) (@LegendPei)
> - fix(store): bind each gRPC stub to its own channel [#3128](https://github.com/apache/hugegraph/pull/3128) (@bitflicker64)
> - fix(server): retry all PD peers while waiting for storage [#3129](https://github.com/apache/hugegraph/pull/3129) (@bitflicker64)
> - fix(docker): integrate Hubble with PD deployment [#3143](https://github.com/apache/hugegraph/pull/3143) (@imbajin)
> - fix(server): wait for GRAPH_CREATE event when creating graph on PD path [#3138](https://github.com/apache/hugegraph/pull/3138) (@bitflicker64)
> - refactor(store): recover retries after store replacement [#3130](https://github.com/apache/hugegraph/pull/3130) (@bitflicker64)
> - fix(ci): preserve PD and Store coverage aggregation [#3161](https://github.com/apache/hugegraph/pull/3161) (@contrueCT)
> - fix(server): close shortest path edge iterators [#3167](https://github.com/apache/hugegraph/pull/3167) (@contrueCT)
> - fix(ci): modernize Codecov uploads [#3169](https://github.com/apache/hugegraph/pull/3169) (@contrueCT)
> - fix(store): allocate graph id before batch writes [#3153](https://github.com/apache/hugegraph/pull/3153) (@contrueCT)
> - fix(hstore): preserve range-index ordering across partitions [#3140](https://github.com/apache/hugegraph/pull/3140) (@contrueCT)
> - fix(server): record bounded request body and client IP in slow query log [#3177](https://github.com/apache/hugegraph/pull/3177) (@bitflicker64)
> - fix(server): keep the hbase meta table when clearing a graph [#3176](https://github.com/apache/hugegraph/pull/3176) (@bitflicker64)
> - fix(server): reject vertex-property metadata during addV [#3178](https://github.com/apache/hugegraph/pull/3178) (@1fanwang)
> - fix(server): filter index results before input ordering [#3182](https://github.com/apache/hugegraph/pull/3182) (@contrueCT)
> - fix(pd): validate REST credentials and return 401 on refusal [#3189](https://github.com/apache/hugegraph/pull/3189) (@bitflicker64)
> - fix(store-client): enhance thread interrupts in NodeTxExecutor [#3204](https://github.com/apache/hugegraph/pull/3204) (@SebastianGruza)
> - fix(server): handle page correctly when limit(500 * N) [#3207](https://github.com/apache/hugegraph/pull/3207) (@SebastianGruza)
> - fix(hstore): don't push sysprop-only range queries down to the store [#3184](https://github.com/apache/hugegraph/pull/3184) (@SebastianGruza)
> - fix(server): make query result batch boundaries explicit [#3193](https://github.com/apache/hugegraph/pull/3193) (@contrueCT)
> - fix(store): throw on compaction-busy snapshot save [#3164](https://github.com/apache/hugegraph/pull/3164) (@vaijosh)
> - fix(server): wait for the stores at startup instead of exiting on a cold start [#3210](https://github.com/apache/hugegraph/pull/3210) (@SebastianGruza)
> - fix(hstore): preserve ordered scans under the Gremlin sandbox [#3213](https://github.com/apache/hugegraph/pull/3213) (@contrueCT)
> - fix(core): format the graph space storage percentage with Locale.ROOT [#3216](https://github.com/apache/hugegraph/pull/3216) (@SebastianGruza)
> - fix(pd): keep KvClient watches alive after reconnect failures [#3157](https://github.com/apache/hugegraph/pull/3157) (@contrueCT)
> - fix(server): bind the meta cluster name before any graph is opened [#3220](https://github.com/apache/hugegraph/pull/3220) (@SebastianGruza)
> - fix(pd): return PDException body from task/balanceLeaders [#3233](https://github.com/apache/hugegraph/pull/3233) (@bitflicker64)
> - fix(store): keep GET /v1/partitions working on follower stores [#3232](https://github.com/apache/hugegraph/pull/3232) (@bitflicker64)
> - fix(store): rejoin a Store rebuilt empty at its old raft address [#3234](https://github.com/apache/hugegraph/pull/3234) (@bitflicker64)
> - refactor(store): report error in raft state machine [#2871](https://github.com/apache/hugegraph/pull/2871) (@zyxxoo)
> - fix(build): align RocksDB and JRaft runtime (1/4) [#3265](https://github.com/apache/hugegraph/pull/3265) (@imbajin)
> - fix: stabilize required checks and CI runtime [#3264](https://github.com/apache/hugegraph/pull/3264) (@imbajin)
> - fix(common): encode REST bodies as UTF-8 [#3281](https://github.com/apache/hugegraph/pull/3281) (@imbajin)
> - fix(rocksdb): make snapshot restore retryable [#3293](https://github.com/apache/hugegraph/pull/3293) (@imbajin)
> - refactor(server): complete request transaction cleanup [#3302](https://github.com/apache/hugegraph/pull/3302) (@imbajin)
> - fix(hstore): clear shared olap properties [#3306](https://github.com/apache/hugegraph/pull/3306) (@imbajin)
> - fix(store): complete RPC and scan lifecycle [#3303](https://github.com/apache/hugegraph/pull/3303) (@imbajin)
> - fix: handle launcher GC and project JSON [#3305](https://github.com/apache/hugegraph/pull/3305) (@imbajin)
> - refactor(store): drain TTL native resources on shutdown [#3304](https://github.com/apache/hugegraph/pull/3304) (@imbajin)
> - fix(rocksdb): synchronize session close and reset [#3298](https://github.com/apache/hugegraph/pull/3298) (@contrueCT)
> - fix(common): verify HTTPS certificate identity [#3307](https://github.com/apache/hugegraph/pull/3307) (@imbajin)
> - fix(server): initialize queries before serving [#3301](https://github.com/apache/hugegraph/pull/3301) (@contrueCT)
> - fix(server): keep Server crash diagnostics after a container restart [#3258](https://github.com/apache/hugegraph/pull/3258) (@byteayan)
> - fix(store): keep hostname store addresses [#3291](https://github.com/apache/hugegraph/pull/3291) (@kalayciburak)
> - fix(server): clarify condition resolution semantics for label queries [#2994](https://github.com/apache/hugegraph/pull/2994) (@contrueCT)
> - fix(store): bound jemalloc downloads [#3310](https://github.com/apache/hugegraph/pull/3310) (@imbajin)
> - fix(helm): exclude source assets from packages [#3312](https://github.com/apache/hugegraph/pull/3312) (@imbajin)
> - fix(server): preserve container exit status [#3311](https://github.com/apache/hugegraph/pull/3311) (@imbajin)
> - fix(store): recover channels after unavailable scans [#3313](https://github.com/apache/hugegraph/pull/3313) (@imbajin)
> - fix(server): respect vertex graphspace permissions [#3315](https://github.com/apache/hugegraph/pull/3315) (@imbajin)
> - fix(server): release traversal worker leases [#3314](https://github.com/apache/hugegraph/pull/3314) (@imbajin)
> - fix(server): bound final partition diagnostic [#3316](https://github.com/apache/hugegraph/pull/3316) (@imbajin)
> - fix(core): close traversal iterators on failure [#3317](https://github.com/apache/hugegraph/pull/3317) (@imbajin)
> - fix: scope SVN additions to the current Server release [#3323](https://github.com/apache/hugegraph/pull/3323) (@imbajin)
> - fix(server): preserve auth property strings [#3327](https://github.com/apache/hugegraph/pull/3327) (@imbajin)
> - refactor(core): drain tasks before graph deletion [#3308](https://github.com/apache/hugegraph/pull/3308) (@imbajin)
> - fix: omit documentation images from source releases [#3328](https://github.com/apache/hugegraph/pull/3328) (@imbajin)
> - fix(server): decode auth as UTF8 and split on the first colon [#3290](https://github.com/apache/hugegraph/pull/3290) (@arshilkxwork)
> - fix(cache): skip oversized offheap query keys [#3321](https://github.com/apache/hugegraph/pull/3321) (@imbajin)
> - fix(commons): handle missing MAC addresses [#3335](https://github.com/apache/hugegraph/pull/3335) (@imbajin)
> - fix: align Java 17 runtime compatibility [#3336](https://github.com/apache/hugegraph/pull/3336) (@imbajin)
> - fix(test): compare canonical snapshot paths [#3339](https://github.com/apache/hugegraph/pull/3339) (@imbajin)
> - fix: preserve int map entries during resize [#3341](https://github.com/apache/hugegraph/pull/3341) (@imbajin)
> - fix(server): preserve caller tx on cancel [#3340](https://github.com/apache/hugegraph/pull/3340) (@imbajin)
> - fix(ci): preserve selectively collected coverage [#3343](https://github.com/apache/hugegraph/pull/3343) (@imbajin)
> - fix(server): sanitize Prometheus metric names [#3344](https://github.com/apache/hugegraph/pull/3344) (@arshilkxwork)
> - fix(core): prevent lost kout results [#3342](https://github.com/apache/hugegraph/pull/3342) (@imbajin)
> - refactor(server): close retained graphs on shutdown [#3347](https://github.com/apache/hugegraph/pull/3347) (@imbajin)
> - fix(store): unblock batch scan cancellation [#3345](https://github.com/apache/hugegraph/pull/3345) (@imbajin)
> - fix(test): include same-millisecond PD logs [#3353](https://github.com/apache/hugegraph/pull/3353) (@imbajin)
> - fix(server): stop duplicating /metrics families and quote statistics labels [#3348](https://github.com/apache/hugegraph/pull/3348) (@arshilkxwork)
> - fix(store): serialize scan stream requests [#3354](https://github.com/apache/hugegraph/pull/3354) (@imbajin)
> - fix(server): preserve legacy cypher errors resp [#3259](https://github.com/apache/hugegraph/pull/3259) (@imbajin)
> - fix(server): allow V2 schema async tasks [#3350](https://github.com/apache/hugegraph/pull/3350) (@imbajin)
> - fix(helm): detect invalid indexes per server pod [#3349](https://github.com/apache/hugegraph/pull/3349) (@imbajin)
> - fix(server): bind locally loaded graphs in Gremlin Server [#3351](https://github.com/apache/hugegraph/pull/3351) (@byteayan)
> - fix(api): allow anonymous cypher queries [#3366](https://github.com/apache/hugegraph/pull/3366) (@imbajin)
> - fix(ci): append the start-server config lines only once [#3371](https://github.com/apache/hugegraph/pull/3371) (@bitflicker64)
> - fix(server): keep schema ids and graphs safe on truncate and auth clear [#3369](https://github.com/apache/hugegraph/pull/3369) (@bitflicker64)
> - refactor(pd): make PD reads and elections safe [#3368](https://github.com/apache/hugegraph/pull/3368) (@bitflicker64)
> - fix(server): fold cypher temp-construct into bound date values [#3370](https://github.com/apache/hugegraph/pull/3370) (@Mihir-Rabari)
> - fix(pd): report fatal raft errors through health probes [#3358](https://github.com/apache/hugegraph/pull/3358) (@pallavithegod)
> - fix(hstore): register the graph with PD again after clear [#3374](https://github.com/apache/hugegraph/pull/3374) (@arshilkxwork)
> - fix(server): reject incomplete cross-label index coverage [#3243](https://github.com/apache/hugegraph/pull/3243) (@contrueCT)
> - fix(dist): diagnose jvm thread creation failures during startup [#3360](https://github.com/apache/hugegraph/pull/3360) (@pallavithegod)
> - fix(pd): register only raft replication processors on the PD raft rpc server [#3387](https://github.com/apache/hugegraph/pull/3387) (@Mihir-Rabari)
> - fix(ci): submit matching master dependency baselines [#3326](https://github.com/apache/hugegraph/pull/3326) (@imbajin)
> - fix(pd): keep RaftEngineReadIndexTest stubs clear of the alive-peers refresher [#3385](https://github.com/apache/hugegraph/pull/3385) (@Mihir-Rabari)
> - fix: correct graph-space usage, quotas and removal [#3391](https://github.com/apache/hugegraph/pull/3391) (@imbajin)
> - fix: harden worker and shuffle lifecycles [#3393](https://github.com/apache/hugegraph/pull/3393) (@imbajin)
> - fix: preserve task and query failure causes [#3394](https://github.com/apache/hugegraph/pull/3394) (@imbajin)
> - fix(server): refresh graph-space quotas [#3398](https://github.com/apache/hugegraph/pull/3398) (@imbajin)
> - fix(store): hash BackendColumn by its name and value [#3404](https://github.com/apache/hugegraph/pull/3404) (@vaidikgarg-bit)
> - fix(store): retain repeated union groups [#3405](https://github.com/apache/hugegraph/pull/3405) (@imbajin)
> - fix(pd): clean deleted graph-space statistics [#3403](https://github.com/apache/hugegraph/pull/3403) (@imbajin)
> - fix(store): stop ProjectionStage clearing dedup keys in place [#3408](https://github.com/apache/hugegraph/pull/3408) (@vaidikgarg-bit)
> - fix(pd): wait for a held metadata RocksDB lock at startup [#3379](https://github.com/apache/hugegraph/pull/3379) (@byteayan)
> - fix(store): resume learner promotion on retry [#3419](https://github.com/apache/hugegraph/pull/3419) (@imbajin)
> - fix(pd): preserve store drain state [#3418](https://github.com/apache/hugegraph/pull/3418) (@imbajin)
> - fix(store): refresh recovery shard metadata [#3417](https://github.com/apache/hugegraph/pull/3417) (@imbajin)
> - fix(hstore): preserve caller context during channel initialization [#3416](https://github.com/apache/hugegraph/pull/3416) (@imbajin)
> - fix(helm): add final newline to Vermeer StatefulSet template [#3425](https://github.com/apache/hugegraph/pull/3425) (@imbajin)
> - fix(pd): bound member lookups in RaftEngine.getMembers() [#3409](https://github.com/apache/hugegraph/pull/3409) (@ShryukGrandhi)
> - fix(pd): avoid duplicate drain migration submission [#3426](https://github.com/apache/hugegraph/pull/3426) (@imbajin)
> - fix(helm): expose authenticated native HTTP [#3427](https://github.com/apache/hugegraph/pull/3427) (@imbajin)
> - fix(store): size the RocksDB memory budget from available memory [#3355](https://github.com/apache/hugegraph/pull/3355) (@byteayan)
> - fix(store): provide compact Raft metrics for dashboard collection [#3433](https://github.com/apache/hugegraph/pull/3433) (@imbajin)
> - fix(store): run metrics regressions in CI [#3435](https://github.com/apache/hugegraph/pull/3435) (@imbajin)
> - fix(pd): separate bootstrap and runtime quorum [#3428](https://github.com/apache/hugegraph/pull/3428) (@imbajin)
> - fix(store): keep pending rows in dedup iterators [#3424](https://github.com/apache/hugegraph/pull/3424) (@vaidikgarg-bit)
> - fix(store): close sub-iter when MultiListIter closed early [#3437](https://github.com/apache/hugegraph/pull/3437) (@vaidikgarg-bit)
> - fix(helm): track latest Vermeer image [#3438](https://github.com/apache/hugegraph/pull/3438) (@imbajin)
> - fix: preserve null graphspace fields [#3448](https://github.com/apache/hugegraph/pull/3448) (@imbajin)
> - fix(store): harden MultiListIterator close and next [#3445](https://github.com/apache/hugegraph/pull/3445) (@vaidikgarg-bit)
> - fix(helm): keep Hubble Text2GQL master key on the data volume [#3449](https://github.com/apache/hugegraph/pull/3449) (@Postroggy)
> - fix(struct): keep query values intact through the Store codec [#3453](https://github.com/apache/hugegraph/pull/3453) (@bitflicker64)
> - fix(struct): correct small schema, analyzer and edge label bugs [#3454](https://github.com/apache/hugegraph/pull/3454) (@bitflicker64)
> - fix(api): handle Cypher config file and close its reader [#3460](https://github.com/apache/hugegraph/pull/3460) (@bitflicker64)
> - fix(dist): keep the cause when a plugin or Gremlin Server fails [#3462](https://github.com/apache/hugegraph/pull/3462) (@bitflicker64)
> - fix(ct): return PD REST addresses and retry node cleanup [#3463](https://github.com/apache/hugegraph/pull/3463) (@bitflicker64)
> - fix(commons): close batch iterators and keep failure causes [#3456](https://github.com/apache/hugegraph/pull/3456) (@bitflicker64)
> - fix(store): correct small iterator, compare and hash edge cases [#3464](https://github.com/apache/hugegraph/pull/3464) (@bitflicker64)
> - fix(commons): correct small perf and util edge cases [#3457](https://github.com/apache/hugegraph/pull/3457) (@bitflicker64)
> - fix(pd): trim the partition graph name once and keep two causes [#3465](https://github.com/apache/hugegraph/pull/3465) (@bitflicker64)
> - fix(store): survive bad cgroup paths and honor a command-line memory budget [#3432](https://github.com/apache/hugegraph/pull/3432) (@byteayan)
> - fix(core): close merged origin iterator and fix two edge cases [#3458](https://github.com/apache/hugegraph/pull/3458) (@bitflicker64)
> - fix(rocksdb): skip empty SST tables on close [#3461](https://github.com/apache/hugegraph/pull/3461) (@bitflicker64)
> - fix(server): respect the limit for customized crosspoints [#3472](https://github.com/apache/hugegraph/pull/3472) (@imbajin)
> - fix: move pull request branch deletion setting [#3476](https://github.com/apache/hugegraph/pull/3476) (@imbajin)
> - fix(core): keep later ranges local after barrier [#3483](https://github.com/apache/hugegraph/pull/3483) (@alexMarian704)
> - fix(server): keep schema caches current across HStore Servers [#3481](https://github.com/apache/hugegraph/pull/3481) (@bitflicker64)
> - fix(commons): stabilize platform tests [#3506](https://github.com/apache/hugegraph/pull/3506) (@imbajin)
> - fix(struct): normalize schema and blob inputs [#3507](https://github.com/apache/hugegraph/pull/3507) (@imbajin)
> - fix(server): validate traversal count requests [#3512](https://github.com/apache/hugegraph/pull/3512) (@imbajin)
> - fix(server): correct outside predicate bounds [#3520](https://github.com/apache/hugegraph/pull/3520) (@imbajin)
> - fix(server): always close JSON iterators [#3513](https://github.com/apache/hugegraph/pull/3513) (@imbajin)
> - fix(cluster): guard restart and readiness [#3517](https://github.com/apache/hugegraph/pull/3517) (@imbajin)
> - fix(server): preserve test cleanup and isolation [#3510](https://github.com/apache/hugegraph/pull/3510) (@imbajin)
> - fix(server): close rocksdb ingest options [#3514](https://github.com/apache/hugegraph/pull/3514) (@imbajin)
> - fix(store): keep errors on their query stream [#3515](https://github.com/apache/hugegraph/pull/3515) (@imbajin)
> - fix(store): preserve pending scan rows [#3519](https://github.com/apache/hugegraph/pull/3519) (@imbajin)
> - fix: isolate runnable example resources [#3539](https://github.com/apache/hugegraph/pull/3539) (@imbajin)
> - fix(docker): harden compose setup [#3538](https://github.com/apache/hugegraph/pull/3538) (@imbajin)
> - fix(server): serialize schema date conversion [#3516](https://github.com/apache/hugegraph/pull/3516) (@imbajin)
> - fix(commons): keep one row lock per key [#3523](https://github.com/apache/hugegraph/pull/3523) (@imbajin)
> - fix(server): package runnable JMH benchmarks [#3522](https://github.com/apache/hugegraph/pull/3522) (@imbajin)
> - fix(server): release loading owner without auth [#3488](https://github.com/apache/hugegraph/pull/3488) (@arimu1)
> - fix(store): restore raft lifecycle tests [#3543](https://github.com/apache/hugegraph/pull/3543) (@imbajin)
> - fix(pd): complete failed leader forwarding [#3555](https://github.com/apache/hugegraph/pull/3555) (@imbajin)
> - fix(server): register each built-in algorithm once [#3552](https://github.com/apache/hugegraph/pull/3552) (@imbajin)
> - fix(pd): preserve tokens during cache cleanup [#3549](https://github.com/apache/hugegraph/pull/3549) (@imbajin)
> - fix(server): restore RAM snapshot edge counts [#3545](https://github.com/apache/hugegraph/pull/3545) (@imbajin)
> - fix(store): complete state subscriptions [#3542](https://github.com/apache/hugegraph/pull/3542) (@imbajin)
> - fix(server): isolate manager api test data [#3540](https://github.com/apache/hugegraph/pull/3540) (@imbajin)
> - fix(dist): isolate release staging [#3535](https://github.com/apache/hugegraph/pull/3535) (@imbajin)
> - fix(server): require swagger ui for assembly [#3509](https://github.com/apache/hugegraph/pull/3509) (@imbajin)
> - fix: limit pd and store failure diagnostics [#3550](https://github.com/apache/hugegraph/pull/3550) (@imbajin)
> - fix(store): preserve the scan frame type [#3541](https://github.com/apache/hugegraph/pull/3541) (@imbajin)
> - fix(server): correct rest request accounting [#3532](https://github.com/apache/hugegraph/pull/3532) (@imbajin)
> - fix(server): restore packaged configuration export [#3547](https://github.com/apache/hugegraph/pull/3547) (@imbajin)
> - fix(core): avoid sparse-ID shortest-path memory amplification [#3468](https://github.com/apache/hugegraph/pull/3468) (@contrueCT)
> - fix(store): keep staged writes when a store node changes [#3586](https://github.com/apache/hugegraph/pull/3586) (@bitflicker64)
> - fix(store): do not report success when Raft has not finished [#3575](https://github.com/apache/hugegraph/pull/3575) (@bitflicker64)
> - fix(core): don't lose concurrent updates of a schema element [#3600](https://github.com/apache/hugegraph/pull/3600) (@WhelanLabs)
> - fix(server): align user API permissions and responses [#3576](https://github.com/apache/hugegraph/pull/3576) (@bitflicker64)
> - fix(common): support OkHttp 3 and 4 for REST request bodies and response headers [#3602](https://github.com/apache/hugegraph/pull/3602) (@WaterWhisperer)
> - fix(server): authorize algorithm jobs before scheduling [#3618](https://github.com/apache/hugegraph/pull/3618) (@contrueCT)
> - fix(cypher): preserve edges in aliased paths [#3603](https://github.com/apache/hugegraph/pull/3603) (@WaterWhisperer)
> - fix(store): resume writes sooner after a Store and its address are lost [#3624](https://github.com/apache/hugegraph/pull/3624) (@bitflicker64)
> - fix(core): avoid stale negative edge-cache results [#3469](https://github.com/apache/hugegraph/pull/3469) (@contrueCT)
> - fix(dist): stop on preload generation failure [#3592](https://github.com/apache/hugegraph/pull/3592) (@Postroggy)
> - fix(store): retain readable cgroup memory limits [#3594](https://github.com/apache/hugegraph/pull/3594) (@Postroggy)
> - fix(docker): keep PD and Store ports internal in the HA example [#3584](https://github.com/apache/hugegraph/pull/3584) (@bitflicker64)
> - fix(store): log why a Store exits when it can't restore its partitions [#3634](https://github.com/apache/hugegraph/pull/3634) (@bitflicker64)
> - fix(core): handle self-loop source in rays and rings [#3572](https://github.com/apache/hugegraph/pull/3572) (@WhelanLabs)
> - fix(server): use root locale for API enum and serializer parsing [#3578](https://github.com/apache/hugegraph/pull/3578) (@Muzimi006)
> - fix(store): wake waiters when a follower learns its leader [#3628](https://github.com/apache/hugegraph/pull/3628) (@Postroggy)
> - fix(server): preserve offsets across edge scans [#3632](https://github.com/apache/hugegraph/pull/3632) (@Postroggy)
> - fix(server): align auth manager rules with the REST API [#3590](https://github.com/apache/hugegraph/pull/3590) (@bitflicker64)
> - fix(server): honor fractional audit limits [#3534](https://github.com/apache/hugegraph/pull/3534) (@imbajin)
> - fix(server): keep the white IP list in PD [#3589](https://github.com/apache/hugegraph/pull/3589) (@bitflicker64)
> - fix(server): answer Cypher requests that end with an Error [#3650](https://github.com/apache/hugegraph/pull/3650) (@bitflicker64)
> - fix(server): follow user changes made through another Server [#3588](https://github.com/apache/hugegraph/pull/3588) (@bitflicker64)
> - fix(store): harden diagnostic reads [#3536](https://github.com/apache/hugegraph/pull/3536) (@imbajin)
> - fix(server): preserve concurrent SUM updates in vertex batches [#3605](https://github.com/apache/hugegraph/pull/3605) (@imbajin)
> - fix(dist): share the HTrace license file across packaged versions [#3656](https://github.com/apache/hugegraph/pull/3656) (@bitflicker64)
> - fix(helm): recover PD connections after Pod IP changes and check storage readiness [#3655](https://github.com/apache/hugegraph/pull/3655) (@bitflicker64)
> - fix(server): keep logout state in shared storage [#3577](https://github.com/apache/hugegraph/pull/3577) (@bitflicker64)
> - fix(server): bypass local element caches for HStore index lookups [#3660](https://github.com/apache/hugegraph/pull/3660) (@bitflicker64)
> - fix(server): persist edge label hierarchy [#3639](https://github.com/apache/hugegraph/pull/3639) (@Postroggy)
> - fix(core): correct results of weighted shortest path [#3614](https://github.com/apache/hugegraph/pull/3614) (@WhelanLabs)
> - fix(pd): align split and placement lock order [#3595](https://github.com/apache/hugegraph/pull/3595) (@Postroggy)
> - fix(server): keep SHARD lower bounds ordered [#3631](https://github.com/apache/hugegraph/pull/3631) (@Postroggy)
> - fix(server): recheck Gremlin connection grants [#3616](https://github.com/apache/hugegraph/pull/3616) (@contrueCT)
> - fix(server): validate labeled edge index hits before scheduling cleanup [#3661](https://github.com/apache/hugegraph/pull/3661) (@bitflicker64)
> - fix(server): require graph action permissions for space members [#3658](https://github.com/apache/hugegraph/pull/3658) (@bitflicker64)
> - fix(store): reject misplaced metadata during offline GraphID checks [#3664](https://github.com/apache/hugegraph/pull/3664) (@bitflicker64)
> - fix(store): use native protobuf tools for Store gRPC on RISC-V [#3666](https://github.com/apache/hugegraph/pull/3666) (@bitflicker64)
> - fix(server): align graph space visibility and display metadata [#3670](https://github.com/apache/hugegraph/pull/3670) (@bitflicker64)
> - fix(helm): clarify active policy rules and add a strict monitoring profile [#3668](https://github.com/apache/hugegraph/pull/3668) (@bitflicker64)
> - fix(store): reject unfinished GraphID staging roots during preflight [#3669](https://github.com/apache/hugegraph/pull/3669) (@bitflicker64)
> - fix(pd): restore readiness after leader promotion using fresh Store heartbeats [#3671](https://github.com/apache/hugegraph/pull/3671) (@bitflicker64)
> - fix(core): decode index label deletion in StoreSerializer [#3663](https://github.com/apache/hugegraph/pull/3663) (@dragonknightk)

#### Other Changes (72)

> [!DETAILS]- **Show all 72 other PRs**
>
> - docs: migrate 1.5.0 in readme to 1.7.0 [#2914](https://github.com/apache/hugegraph/pull/2914) (@Pengzna)
> - feat: add slack channel [#2920](https://github.com/apache/hugegraph/pull/2920) (@zyxxoo)
> - chore: update the status of distributed modules [#2916](https://github.com/apache/hugegraph/pull/2916) (@imbajin)
> - doc: fix Cypher documentation link in README [#2925](https://github.com/apache/hugegraph/pull/2925) (@bitflicker64)
> - test(cluster-test): bump ct to version 1.7.0 [#2921](https://github.com/apache/hugegraph/pull/2921) (@Soyaazz)
> - chore: fix some typos in comments [#2943](https://github.com/apache/hugegraph/pull/2943) (@slightsharp)
> - test(server-test): enable run single unit test [#2940](https://github.com/apache/hugegraph/pull/2940) (@Soyaazz)
> - doc: update Quick Start & Architecture in README [#2947](https://github.com/apache/hugegraph/pull/2947) (@imbajin)
> - doc: Remove references to removed hugegraph-style.xml [#2949](https://github.com/apache/hugegraph/pull/2949) (@bitflicker64)
> - refactor: add the desc of the vars in swagger-ui [#2969](https://github.com/apache/hugegraph/pull/2969) (@lokidundun)
> - doc: add comment for historical package names [#2970](https://github.com/apache/hugegraph/pull/2970) (@imbajin)
> - refactor(docker): migrate single-node compose from host to bridge networking [#2952](https://github.com/apache/hugegraph/pull/2952) (@bitflicker64)
> - chore(docker): remove tmp volume mounts after image update [#2976](https://github.com/apache/hugegraph/pull/2976) (@bitflicker64)
> - docs: update Docker deployment docs for bridge networking migration [#2963](https://github.com/apache/hugegraph/pull/2963) (@bitflicker64)
> - chore(ci): add automatic rerun controller for flaky workflows [#2984](https://github.com/apache/hugegraph/pull/2984) (@contrueCT)
> - chore: update project memories with latest codebase state(1.8.0) [#2998](https://github.com/apache/hugegraph/pull/2998) (@imbajin)
> - chore(ci): optimize rerun workflow and add macOS RocksDB coverage [#3010](https://github.com/apache/hugegraph/pull/3010) (@contrueCT)
> - docs: update "Build from Source" instructions in README [#3022](https://github.com/apache/hugegraph/pull/3022) (@vaijosh)
> - chore(ci): enable hugegraph-struct tests [#3038](https://github.com/apache/hugegraph/pull/3038) (@contrueCT)
> - docs(server): add Docker with HBase validation runbook [#3041](https://github.com/apache/hugegraph/pull/3041) (@vaijosh)
> - chore(docker): add HEALTHCHECK & clean Dockerfiles [#3052](https://github.com/apache/hugegraph/pull/3052) (@bitflicker64)
> - chore(ci): exit 77 when tools missing to distinguish skip from pass [#3055](https://github.com/apache/hugegraph/pull/3055) (@bitflicker64)
> - docs: document -d flag and Docker process supervision model  [#3056](https://github.com/apache/hugegraph/pull/3056) (@bitflicker64)
> - chore(ci): add gremlin-console smoke test [#3040](https://github.com/apache/hugegraph/pull/3040) (@contrueCT)
> - chore(commons): remove redundant version property [#3089](https://github.com/apache/hugegraph/pull/3089) (@hingu-8103)
> - refactor: replace lsof port preflight with ss/netstat [#3105](https://github.com/apache/hugegraph/pull/3105) (@bitflicker64)
> - chore(ci): group Dependabot security updates [#3170](https://github.com/apache/hugegraph/pull/3170) (@imbajin)
> - chore(ci): upgrade core modules runtime to ubuntu 24.04 [#3173](https://github.com/apache/hugegraph/pull/3173) (@WaterWhisperer)
> - chore(docker): refactor docker-compose topologies with Hubble [#3149](https://github.com/apache/hugegraph/pull/3149) (@bitflicker64)
> - doc: simplify all AGENTS.md & update memories [#3197](https://github.com/apache/hugegraph/pull/3197) (@bitflicker64)
> - chore(ci): filter unrelated builds with native paths [#3217](https://github.com/apache/hugegraph/pull/3217) (@imbajin)
> - test(commons): add golden fixture corpus for LongEncoding [#3146](https://github.com/apache/hugegraph/pull/3146) (@dpol1)
> - chore(ci): keep the docker build log visible in CI [#3269](https://github.com/apache/hugegraph/pull/3269) (@bitflicker64)
> - feat(ci): support optional & ordered actions with jobs/prs [#3271](https://github.com/apache/hugegraph/pull/3271) (@imbajin)
> - refactor(ci): separate required and advisory checks [#3277](https://github.com/apache/hugegraph/pull/3277) (@imbajin)
> - chore: add TODO breadcrumbs for the Helm chart's server workarounds [#3260](https://github.com/apache/hugegraph/pull/3260) (@bitflicker64)
> - docs(docker): correct the crash-file volume and directory notes [#3332](https://github.com/apache/hugegraph/pull/3332) (@byteayan)
> - test: add coverage across struct, commons, server, pd, store and cluster [#3309](https://github.com/apache/hugegraph/pull/3309) (@bitflicker64)
> - refactor: reduce runner usage and scope CI to speed up [#3337](https://github.com/apache/hugegraph/pull/3337) (@imbajin)
> - refactor(docker): expose server discovery identity [#3322](https://github.com/apache/hugegraph/pull/3322) (@imbajin)
> - refactor(server): coordinate graph rpc lifecycle [#3329](https://github.com/apache/hugegraph/pull/3329) (@imbajin)
> - chore(rpc): cover last service unexport [#3364](https://github.com/apache/hugegraph/pull/3364) (@imbajin)
> - docs(helm): align chart installation guides [#3363](https://github.com/apache/hugegraph/pull/3363) (@imbajin)
> - chore(helm): add official chart icon [#3365](https://github.com/apache/hugegraph/pull/3365) (@imbajin)
> - test(api): cover ORDER BY on a nullable boolean grouping key [#3367](https://github.com/apache/hugegraph/pull/3367) (@Mihir-Rabari)
> - refactor: improve activation and local diagnosis tool [#2945](https://github.com/apache/hugegraph/pull/2945) (@Soyaazz)
> - docs: fix DeepWiki badge [#3373](https://github.com/apache/hugegraph/pull/3373) (@imbajin)
> - refactor: simplify Java 17 control flow [#3406](https://github.com/apache/hugegraph/pull/3406) (@imbajin)
> - test(store): cover the id-only projection through QueryUtil.buildPlan [#3410](https://github.com/apache/hugegraph/pull/3410) (@vaidikgarg-bit)
> - docs: remove temporary development notes [#3423](https://github.com/apache/hugegraph/pull/3423) (@imbajin)
> - docs(helm): correct Vermeer log instructions [#3440](https://github.com/apache/hugegraph/pull/3440) (@imbajin)
> - refactor(store): let process lifecycle separately from readiness [#3441](https://github.com/apache/hugegraph/pull/3441) (@imbajin)
> - refactor(core): use pattern matching & try-with-res on all paths [#3459](https://github.com/apache/hugegraph/pull/3459) (@bitflicker64)
> - refactor(struct): use pattern matching and close LZ4 streams [#3455](https://github.com/apache/hugegraph/pull/3455) (@bitflicker64)
> - chore: limit open PRs to five and exempt a trusted contributor [#3475](https://github.com/apache/hugegraph/pull/3475) (@imbajin)
> - test(server): cover gRPC allocator property access [#3413](https://github.com/apache/hugegraph/pull/3413) (@contrueCT)
> - docs: align shared module guidance [#3505](https://github.com/apache/hugegraph/pull/3505) (@imbajin)
> - refactor(store): share the base58 codec [#3518](https://github.com/apache/hugegraph/pull/3518) (@imbajin)
> - docs(store): align guides with shipped interfaces [#3521](https://github.com/apache/hugegraph/pull/3521) (@imbajin)
> - test(cypher): cover nullable INT ordering and disconnected count(*) [#3560](https://github.com/apache/hugegraph/pull/3560) (@yuangu-chengzi)
> - test(store): use assertThrows in HgAssertTest [#3558](https://github.com/apache/hugegraph/pull/3558) (@sharanggupta)
> - chore: exempt contributor from pr cap [#3620](https://github.com/apache/hugegraph/pull/3620) (@imbajin)
> - test(server): verify alias recovery after failed open [#3593](https://github.com/apache/hugegraph/pull/3593) (@Postroggy)
> - test(store): preserve Raft logs after a short tail [#3596](https://github.com/apache/hugegraph/pull/3596) (@Postroggy)
> - docs: fix the server build command [#3485](https://github.com/apache/hugegraph/pull/3485) (@tommyquak)
> - docs(docker): warn about data of 1.7.0 before an upgrade [#3622](https://github.com/apache/hugegraph/pull/3622) (@bitflicker64)
> - chore(dist): extend HugeGraph NOTICE copyright through 2027 [#3657](https://github.com/apache/hugegraph/pull/3657) (@bitflicker64)
> - docs: show how to illustrate PR descriptions [#3653](https://github.com/apache/hugegraph/pull/3653) (@contrueCT)
> - docs: fix stale license anchor in PR template [#3659](https://github.com/apache/hugegraph/pull/3659) (@imbajin)
> - test(server): distinguish label-only index hits from intersecting conditions [#3665](https://github.com/apache/hugegraph/pull/3665) (@bitflicker64)
> - **BREAKING CHANGE**: refactor: remove 'incubating' branding, update docs & packaging [#2965](https://github.com/apache/hugegraph/pull/2965) (@imbajin) — `incubating` branding, `DISCLAIMER`, and `-incubating` artifact/archive suffix removed
> - **BREAKING CHANGE**: chore: upgrade the project version to 1.8.0 [#3282](https://github.com/apache/hugegraph/pull/3282) (@imbajin) — Version bumped to `1.8.0` across Server, PD, Store, Struct, and Commons

### hugegraph-toolchain

#### API Changes (22)

> [!DETAILS]- **Show all 22 API change PRs**
>
> - fix(client): update Content-Type in GraphsAPI for adding graphs ([#714](https://github.com/apache/hugegraph-toolchain/pull/714)) by @chgjin
> - refactor(client): add graphRequired option in HugeClientBuilder ([#718](https://github.com/apache/hugegraph-toolchain/pull/718)) by @FrostyHec
> - **BREAKING CHANGE**: (hubble) introduce new version V2 ([#632](https://github.com/apache/hugegraph-toolchain/pull/632)) by @FrostyHec
> - fix(hubble): use bearer token for authenticated clients ([#753](https://github.com/apache/hugegraph-toolchain/pull/753)) by @imbajin
> - **BREAKING CHANGE**: refactor(hubble): unify auth and permission modes ([#758](https://github.com/apache/hugegraph-toolchain/pull/758)) by @imbajin
> - fix(client): support graph-scoped legacy user auth paths ([#760](https://github.com/apache/hugegraph-toolchain/pull/760)) by @looksaw2
> - fix(client): prepare legacy graph compatibility ([#776](https://github.com/apache/hugegraph-toolchain/pull/776)) by @imbajin
> - **BREAKING CHANGE**: feat(spark): prepare connector for Java 17 runtime ([#782](https://github.com/apache/hugegraph-toolchain/pull/782)) by @imbajin
> - **BREAKING CHANGE**: feat(hubble): migrate to Boot 3 and new H2 metadata ([#781](https://github.com/apache/hugegraph-toolchain/pull/781)) by @imbajin
> - **BREAKING CHANGE**: feat: complete Java 17 candidate SDK cutover ([#783](https://github.com/apache/hugegraph-toolchain/pull/783)) by @imbajin
> - **BREAKING CHANGE**: feat(loader): upgrade Java 17 for Spark-API ([#785](https://github.com/apache/hugegraph-toolchain/pull/785)) by @imbajin
> - **BREAKING CHANGE**: feat(loader): migrate CDC to Flink 2.2 on Java 17 ([#786](https://github.com/apache/hugegraph-toolchain/pull/786)) by @imbajin
> - refactor: support 1.8.0 release SDK packaging ([#794](https://github.com/apache/hugegraph-toolchain/pull/794)) by @imbajin
> - fix(go): route schema requests by graph space ([#799](https://github.com/apache/hugegraph-toolchain/pull/799)) by @imbajin
> - fix(client-go): allow propertyless edge labels ([#807](https://github.com/apache/hugegraph-toolchain/pull/807)) by @imbajin
> - chore(client): json util supply method to parse json list ([#577](https://github.com/apache/hugegraph-toolchain/pull/577)) by @diaohancai
> - **BREAKING CHANGE**: feat(hubble): migrate to G6 5 and modernize builds ([#826](https://github.com/apache/hugegraph-toolchain/pull/826)) by @imbajin
> - **BREAKING CHANGE**: fix(hubble): clone graph Schema through explicit Server endpoint ([#870](https://github.com/apache/hugegraph-toolchain/pull/870)) by @imbajin
> - fix(client): remove local graph properties ([#945](https://github.com/apache/hugegraph-toolchain/pull/945)) by @imbajin
> - **BREAKING CHANGE**: fix(client): clarify graphspace service APIs ([#969](https://github.com/apache/hugegraph-toolchain/pull/969)) by @imbajin
> - fix(hubble): report the packaged backend version from the about API ([#1027](https://github.com/apache/hugegraph-toolchain/pull/1027)) by @Postroggy
> - fix(go-client): expose vertex payload and action aliases to external callers ([#1053](https://github.com/apache/hugegraph-toolchain/pull/1053)) by @bitflicker64

#### Feature Changes (17)

> [!DETAILS]- **Show all 17 feature PRs**
>
> - feat(loader): update loading logic & enhance failure case ([#704](https://github.com/apache/hugegraph-toolchain/pull/704)) by @kenssa4eedfd
> - perf(docker): avoid emulated Java builds ([#740](https://github.com/apache/hugegraph-toolchain/pull/740)) by @imbajin
> - feat(hubble): modernize graph workbench experience ([#743](https://github.com/apache/hugegraph-toolchain/pull/743)) by @imbajin
> - feat(ci): run affected actions in better order ([#779](https://github.com/apache/hugegraph-toolchain/pull/779)) by @imbajin
> - refactor(loader): propagate loading failures ([#801](https://github.com/apache/hugegraph-toolchain/pull/801)) by @imbajin
> - feat(hubble): close loaders on task exit ([#814](https://github.com/apache/hugegraph-toolchain/pull/814)) by @imbajin
> - feat(hubble): support text2gql queries ([#824](https://github.com/apache/hugegraph-toolchain/pull/824)) by @imbajin
> - perf(hubble): render metadata before bounded graph statistics ([#832](https://github.com/apache/hugegraph-toolchain/pull/832)) by @imbajin
> - perf(hubble): bound interactive query and property previews ([#833](https://github.com/apache/hugegraph-toolchain/pull/833)) by @imbajin
> - perf(hubble): discover PD members without scanning partitions ([#842](https://github.com/apache/hugegraph-toolchain/pull/842)) by @imbajin
> - feat(hubble): show Vermeer cluster health ([#868](https://github.com/apache/hugegraph-toolchain/pull/868)) by @imbajin
> - refactor(hubble): separate OLTP and OLAP algorithm workflows ([#861](https://github.com/apache/hugegraph-toolchain/pull/861)) by @imbajin
> - feat(hubble): provide a schema-aware Text2GQL example ([#873](https://github.com/apache/hugegraph-toolchain/pull/873)) by @imbajin
> - feat(hubble): support Vermeer personalized PageRank ([#871](https://github.com/apache/hugegraph-toolchain/pull/871)) by @imbajin
> - feat(hubble): preview OLAP result samples ([#891](https://github.com/apache/hugegraph-toolchain/pull/891)) by @imbajin
> - feat(hubble): expose remaining Vermeer algorithms ([#890](https://github.com/apache/hugegraph-toolchain/pull/890)) by @imbajin
> - refactor: enhance Vermeer concurrent OLAP preview ([#892](https://github.com/apache/hugegraph-toolchain/pull/892)) by @imbajin

#### Option Changes (8)

> [!DETAILS]- **Show all 8 option change PRs**
>
> - fix(loader): accept response file arguments ([#808](https://github.com/apache/hugegraph-toolchain/pull/808)) by @imbajin
> - fix(loader): warn for legacy file options ([#809](https://github.com/apache/hugegraph-toolchain/pull/809)) by @imbajin
> - fix(loader): honor caller heap limits ([#810](https://github.com/apache/hugegraph-toolchain/pull/810)) by @imbajin
> - fix(hubble): prefer Vermeer for OLAP and make Computer opt-in ([#848](https://github.com/apache/hugegraph-toolchain/pull/848)) by @imbajin
> - fix(hubble): align GraphSpace resources and default storage to 256 GB ([#863](https://github.com/apache/hugegraph-toolchain/pull/863)) by @imbajin
> - refactor(hubble): correct profile roles and config log timeout ([#860](https://github.com/apache/hugegraph-toolchain/pull/860)) by @imbajin
> - refactor: use gs validation as Hubble loader name ([#994](https://github.com/apache/hugegraph-toolchain/pull/994)) by @imbajin
> - fix(hubble): align import source options ([#1002](https://github.com/apache/hugegraph-toolchain/pull/1002)) by @imbajin

#### Bug Fixes (187)

> [!DETAILS]- **Show all 187 bug fix PRs**
>
> - refactor(hubble): correct query console, list rendering and load lifecycle defects ([#755](https://github.com/apache/hugegraph-toolchain/pull/755)) by @bitflicker64
> - fix(loader): use HTTPS download URLs in travis scripts ([#717](https://github.com/apache/hugegraph-toolchain/pull/717)) by @VGalaxies
> - fix(hubble): reset upload quota by job and fix >10GB historical upload blockage ([#725](https://github.com/apache/hugegraph-toolchain/pull/725)) by @peakxy
> - fix: update the badge ([#726](https://github.com/apache/hugegraph-toolchain/pull/726)) by @SYaoJun
> - fix: enable maven badges displaying normally ([#727](https://github.com/apache/hugegraph-toolchain/pull/727)) by @SYaoJun
> - fix: enable the badges display normally ([#731](https://github.com/apache/hugegraph-toolchain/pull/731)) by @SYaoJun
> - fix(loader): fix thread-safety issue in DateUtil with concurrent date parsing ([#734](https://github.com/apache/hugegraph-toolchain/pull/734)) by @SYaoJun
> - fix(hubble): harden frontend validation and update license dependencies ([#741](https://github.com/apache/hugegraph-toolchain/pull/741)) by @imbajin
> - fix(hubble): improve core UI journeys ([#756](https://github.com/apache/hugegraph-toolchain/pull/756)) by @imbajin
> - fix(tools): restore plain HDFS backups ([#777](https://github.com/apache/hugegraph-toolchain/pull/777)) by @imbajin
> - fix(ci): separate required and advisory checks ([#791](https://github.com/apache/hugegraph-toolchain/pull/791)) by @imbajin
> - fix(client): correct HugeClientBuilder default timeout reset ([#796](https://github.com/apache/hugegraph-toolchain/pull/796)) by @hingu-8103
> - fix(loader): support offline file parsing contexts ([#797](https://github.com/apache/hugegraph-toolchain/pull/797)) by @imbajin
> - fix(tools): propagate restore worker failures ([#803](https://github.com/apache/hugegraph-toolchain/pull/803)) by @imbajin
> - fix(loader): preserve launcher arguments ([#800](https://github.com/apache/hugegraph-toolchain/pull/800)) by @imbajin
> - fix(loader): preserve native date conversions ([#802](https://github.com/apache/hugegraph-toolchain/pull/802)) by @imbajin
> - fix(test): refresh HTTPS service fixtures ([#806](https://github.com/apache/hugegraph-toolchain/pull/806)) by @imbajin
> - fix(loader): align mapped endpoint fixtures ([#811](https://github.com/apache/hugegraph-toolchain/pull/811)) by @imbajin
> - fix(loader): guard cleanup after failed startup ([#812](https://github.com/apache/hugegraph-toolchain/pull/812)) by @imbajin
> - fix: keep source release helpers outside GitHub ([#813](https://github.com/apache/hugegraph-toolchain/pull/813)) by @imbajin
> - fix(client): initialize batch update strategies ([#817](https://github.com/apache/hugegraph-toolchain/pull/817)) by @imbajin
> - fix(loader): reject missing values before Flink ([#819](https://github.com/apache/hugegraph-toolchain/pull/819)) by @imbajin
> - fix(ci): review Go dependency manifest changes ([#820](https://github.com/apache/hugegraph-toolchain/pull/820)) by @imbajin
> - fix(ci): include CDC launcher helper ([#822](https://github.com/apache/hugegraph-toolchain/pull/822)) by @imbajin
> - fix(hubble): finish interrupted pool cleanup ([#825](https://github.com/apache/hugegraph-toolchain/pull/825)) by @imbajin
> - fix(hubble): prevent blank pages over HTTP ([#827](https://github.com/apache/hugegraph-toolchain/pull/827)) by @imbajin
> - fix(build): sign and attach release artifacts once ([#828](https://github.com/apache/hugegraph-toolchain/pull/828)) by @arshilkxwork
> - fix(hubble): report graph-space usage and limits ([#834](https://github.com/apache/hugegraph-toolchain/pull/834)) by @imbajin
> - fix(hubble): expose cluster collection diagnostics and consistent health ([#837](https://github.com/apache/hugegraph-toolchain/pull/837)) by @imbajin
> - fix(hubble): align health interpretation with PD and Server APIs ([#838](https://github.com/apache/hugegraph-toolchain/pull/838)) by @imbajin
> - fix(hubble): integrate native Vermeer graph and task lifecycle ([#836](https://github.com/apache/hugegraph-toolchain/pull/836)) by @imbajin
> - fix(hubble): explain Vermeer load service token permission ([#846](https://github.com/apache/hugegraph-toolchain/pull/846)) by @imbajin
> - fix(hubble): keep the graph minimap within its resized canvas ([#840](https://github.com/apache/hugegraph-toolchain/pull/840)) by @imbajin
> - fix(hubble): distinguish service readiness from registration ([#845](https://github.com/apache/hugegraph-toolchain/pull/845)) by @imbajin
> - fix(tools): fail migration on backup data-page errors ([#850](https://github.com/apache/hugegraph-toolchain/pull/850)) by @imbajin
> - fix(hubble): keep submitted tasks visible and clarify query previews ([#843](https://github.com/apache/hugegraph-toolchain/pull/843)) by @imbajin
> - fix(hubble): make operations collection failures actionable ([#849](https://github.com/apache/hugegraph-toolchain/pull/849)) by @imbajin
> - fix(hubble): recover GraphSpace edits and navigation reliably ([#844](https://github.com/apache/hugegraph-toolchain/pull/844)) by @imbajin
> - fix(hubble): keep failed schema deletions retryable ([#847](https://github.com/apache/hugegraph-toolchain/pull/847)) by @imbajin
> - fix(hubble): stabilize pending states and browser checks ([#841](https://github.com/apache/hugegraph-toolchain/pull/841)) by @imbajin
> - fix(hubble): clear completed and stale schema selections ([#852](https://github.com/apache/hugegraph-toolchain/pull/852)) by @imbajin
> - fix(hubble): clarify Vermeer failures and unavailable results ([#856](https://github.com/apache/hugegraph-toolchain/pull/856)) by @imbajin
> - fix(hubble): distinguish unstyled vertex labels with stable colors ([#855](https://github.com/apache/hugegraph-toolchain/pull/855)) by @imbajin
> - fix(hubble): guard delayed minimap work after disposal ([#854](https://github.com/apache/hugegraph-toolchain/pull/854)) by @imbajin
> - fix(hubble): explain unverified connections before sign-in ([#853](https://github.com/apache/hugegraph-toolchain/pull/853)) by @imbajin
> - fix(hubble): preserve schema-typed vertex update IDs ([#857](https://github.com/apache/hugegraph-toolchain/pull/857)) by @imbajin
> - fix(loader): prevent concurrent file read failures ([#858](https://github.com/apache/hugegraph-toolchain/pull/858)) by @imbajin
> - fix(hubble): show canvas failures once above graph overlays ([#865](https://github.com/apache/hugegraph-toolchain/pull/865)) by @imbajin
> - fix(hubble): use compact Raft metrics and clarify monitoring recovery ([#866](https://github.com/apache/hugegraph-toolchain/pull/866)) by @imbajin
> - fix(hubble): restore original Schema examples and previews ([#864](https://github.com/apache/hugegraph-toolchain/pull/864)) by @imbajin
> - fix(hubble): collect graph snapshots and explain unavailable results ([#862](https://github.com/apache/hugegraph-toolchain/pull/862)) by @imbajin
> - fix(hubble): handle schema defaults and timeouts ([#859](https://github.com/apache/hugegraph-toolchain/pull/859)) by @imbajin
> - fix(hubble): clarify operations process metrics ([#884](https://github.com/apache/hugegraph-toolchain/pull/884)) by @imbajin
> - fix(hubble): preserve zero-limit guide snapshot statistics ([#883](https://github.com/apache/hugegraph-toolchain/pull/883)) by @imbajin
> - fix(hubble): make node search submission visible ([#881](https://github.com/apache/hugegraph-toolchain/pull/881)) by @imbajin
> - fix(hubble): prevent query history overflow and restore copy ([#875](https://github.com/apache/hugegraph-toolchain/pull/875)) by @imbajin
> - fix(hubble): separate Vermeer in cluster overview ([#879](https://github.com/apache/hugegraph-toolchain/pull/879)) by @imbajin
> - fix(hubble): correct algorithm catalog and K-out results ([#878](https://github.com/apache/hugegraph-toolchain/pull/878)) by @imbajin
> - fix(hubble): clarify import progress and demo guidance ([#877](https://github.com/apache/hugegraph-toolchain/pull/877)) by @imbajin
> - fix(hubble): declare component runtime dependency ([#885](https://github.com/apache/hugegraph-toolchain/pull/885)) by @imbajin
> - fix(hubble): route and confirm canvas JSON imports ([#882](https://github.com/apache/hugegraph-toolchain/pull/882)) by @imbajin
> - fix(hubble): retain PD endpoint diagnostics with data faults ([#876](https://github.com/apache/hugegraph-toolchain/pull/876)) by @imbajin
> - fix(hubble): clarify account settings and help links ([#872](https://github.com/apache/hugegraph-toolchain/pull/872)) by @imbajin
> - fix(hubble): improve graph and schema cards ([#874](https://github.com/apache/hugegraph-toolchain/pull/874)) by @imbajin
> - fix(hubble): avoid deleting existing graph data on import failure ([#880](https://github.com/apache/hugegraph-toolchain/pull/880)) by @imbajin
> - fix(hubble): improve settings and import guidance ([#886](https://github.com/apache/hugegraph-toolchain/pull/886)) by @imbajin
> - fix(hubble): clarify asynchronous task identity ([#889](https://github.com/apache/hugegraph-toolchain/pull/889)) by @imbajin
> - fix(hubble): collect trusted PD member metrics ([#888](https://github.com/apache/hugegraph-toolchain/pull/888)) by @imbajin
> - fix(hubble): collect PD cluster statistics ([#887](https://github.com/apache/hugegraph-toolchain/pull/887)) by @imbajin
> - fix(client): stop toString and error-path crashes, add unit tests ([#895](https://github.com/apache/hugegraph-toolchain/pull/895)) by @bitflicker64
> - fix(loader): keep time_zone on retry and read graph progress back ([#896](https://github.com/apache/hugegraph-toolchain/pull/896)) by @bitflicker64
> - fix(hubble): compare edge labels that have no parent label ([#899](https://github.com/apache/hugegraph-toolchain/pull/899)) by @bitflicker64
> - fix(tools): keep backup and option errors from being hidden ([#897](https://github.com/apache/hugegraph-toolchain/pull/897)) by @bitflicker64
> - fix(spark): pick the vertex writer for any data-type case ([#898](https://github.com/apache/hugegraph-toolchain/pull/898)) by @bitflicker64
> - fix(go-client): log unknown-length request bodies ([#894](https://github.com/apache/hugegraph-toolchain/pull/894)) by @bosprimigenious
> - fix(loader): handle non-list collections in splitField ([#902](https://github.com/apache/hugegraph-toolchain/pull/902)) by @darkyellowcat
> - fix: move pull request branch deletion setting ([#907](https://github.com/apache/hugegraph-toolchain/pull/907)) by @imbajin
> - fix(loader): handle Set values in splitField without ClassCastException (#901) ([#903](https://github.com/apache/hugegraph-toolchain/pull/903)) by @IG-ABHINAV
> - fix(loader): guard functional test fixtures ([#915](https://github.com/apache/hugegraph-toolchain/pull/915)) by @imbajin
> - fix(loader): skip empty graph labels ([#917](https://github.com/apache/hugegraph-toolchain/pull/917)) by @imbajin
> - fix(hubble): bound neighbor set allocation ([#918](https://github.com/apache/hugegraph-toolchain/pull/918)) by @imbajin
> - fix(hubble): bind edge labels to endpoints ([#916](https://github.com/apache/hugegraph-toolchain/pull/916)) by @imbajin
> - fix(client): snapshot traversal builder state ([#922](https://github.com/apache/hugegraph-toolchain/pull/922)) by @imbajin
> - fix(hubble): pin proxy httpclient ([#920](https://github.com/apache/hugegraph-toolchain/pull/920)) by @imbajin
> - fix(loader): isolate CRC32 calculation for concurrent files ([#911](https://github.com/apache/hugegraph-toolchain/pull/911)) by @imbajin
> - fix(hubble): stabilize backend validation ([#923](https://github.com/apache/hugegraph-toolchain/pull/923)) by @imbajin
> - fix(hubble): enable keyboard dialog controls ([#925](https://github.com/apache/hugegraph-toolchain/pull/925)) by @imbajin
> - fix(loader): stream PostgreSQL JDBC rows instead of buffering the whole result set ([#909](https://github.com/apache/hugegraph-toolchain/pull/909)) by @koyr-exem
> - fix(hubble): explain computer resource presets ([#964](https://github.com/apache/hugegraph-toolchain/pull/964)) by @imbajin
> - fix(hubble): fetch details for template pages ([#921](https://github.com/apache/hugegraph-toolchain/pull/921)) by @imbajin
> - fix(client): guard unsupported graph clear ([#946](https://github.com/apache/hugegraph-toolchain/pull/946)) by @imbajin
> - fix(hubble): remove graph import copies ([#927](https://github.com/apache/hugegraph-toolchain/pull/927)) by @imbajin
> - fix(hubble): include labels in schema errors ([#948](https://github.com/apache/hugegraph-toolchain/pull/948)) by @imbajin
> - fix(hubble): remove unsupported task edit action ([#968](https://github.com/apache/hugegraph-toolchain/pull/968)) by @imbajin
> - fix(client): decode paths in bulk ([#956](https://github.com/apache/hugegraph-toolchain/pull/956)) by @imbajin
> - fix(hubble): match favorite searches literally ([#944](https://github.com/apache/hugegraph-toolchain/pull/944)) by @imbajin
> - fix(client): preserve query type values ([#950](https://github.com/apache/hugegraph-toolchain/pull/950)) by @imbajin
> - fix(hubble): scope operations snapshots ([#933](https://github.com/apache/hugegraph-toolchain/pull/933)) by @imbajin
> - fix(hubble): preserve query execution results ([#939](https://github.com/apache/hugegraph-toolchain/pull/939)) by @imbajin
> - fix(loader): keep dry runs read-only ([#931](https://github.com/apache/hugegraph-toolchain/pull/931)) by @imbajin
> - fix(ci): validate Hubble build inputs ([#961](https://github.com/apache/hugegraph-toolchain/pull/961)) by @imbajin
> - fix(hubble): isolate schema reuse checks ([#971](https://github.com/apache/hugegraph-toolchain/pull/971)) by @imbajin
> - fix(client): align startup and connection handling ([#970](https://github.com/apache/hugegraph-toolchain/pull/970)) by @imbajin
> - fix(client): reject unsupported HBase encoding ([#966](https://github.com/apache/hugegraph-toolchain/pull/966)) by @imbajin
> - fix(hubble): align backend unit test discovery ([#965](https://github.com/apache/hugegraph-toolchain/pull/965)) by @imbajin
> - fix(client): report empty PD discovery ([#954](https://github.com/apache/hugegraph-toolchain/pull/954)) by @imbajin
> - fix(hubble): use a stable member lookup error code ([#972](https://github.com/apache/hugegraph-toolchain/pull/972)) by @imbajin
> - fix(ci): detect visible i18n route errors ([#940](https://github.com/apache/hugegraph-toolchain/pull/940)) by @imbajin
> - fix(tools): preserve backup shard failures ([#926](https://github.com/apache/hugegraph-toolchain/pull/926)) by @imbajin
> - fix(client): keep task polling after errors ([#928](https://github.com/apache/hugegraph-toolchain/pull/928)) by @imbajin
> - fix(hubble): complete property path results ([#929](https://github.com/apache/hugegraph-toolchain/pull/929)) by @imbajin
> - fix(hubble): wait for datasource deletion ([#930](https://github.com/apache/hugegraph-toolchain/pull/930)) by @imbajin
> - fix(loader): test raw compressed inputs ([#941](https://github.com/apache/hugegraph-toolchain/pull/941)) by @imbajin
> - fix(hubble): release test fixture resources ([#942](https://github.com/apache/hugegraph-toolchain/pull/942)) by @imbajin
> - fix(dist): include the jamon mpl 2.0 text ([#943](https://github.com/apache/hugegraph-toolchain/pull/943)) by @imbajin
> - fix(tools): isolate auth restore checks ([#953](https://github.com/apache/hugegraph-toolchain/pull/953)) by @imbajin
> - fix(tools): redact startup diagnostics ([#955](https://github.com/apache/hugegraph-toolchain/pull/955)) by @imbajin
> - fix(ci): fail smoke on cleanup errors ([#959](https://github.com/apache/hugegraph-toolchain/pull/959)) by @imbajin
> - fix(hubble): limit local datasource responses ([#973](https://github.com/apache/hugegraph-toolchain/pull/973)) by @imbajin
> - fix(hubble): preserve canvas history boundaries ([#974](https://github.com/apache/hugegraph-toolchain/pull/974)) by @imbajin
> - fix(hubble): validate login redirects ([#975](https://github.com/apache/hugegraph-toolchain/pull/975)) by @imbajin
> - fix(hubble): count lines in large files ([#980](https://github.com/apache/hugegraph-toolchain/pull/980)) by @imbajin
> - fix(loader): enforce per-vertex edge limits ([#981](https://github.com/apache/hugegraph-toolchain/pull/981)) by @imbajin
> - fix(hubble): use links for dashboard navigation ([#984](https://github.com/apache/hugegraph-toolchain/pull/984)) by @imbajin
> - fix(hubble): restrict cluster SaaS metrics ([#991](https://github.com/apache/hugegraph-toolchain/pull/991)) by @imbajin
> - fix(hubble): coalesce auth context revalidation ([#993](https://github.com/apache/hugegraph-toolchain/pull/993)) by @imbajin
> - fix(hubble): show counts for empty graph stats ([#997](https://github.com/apache/hugegraph-toolchain/pull/997)) by @imbajin
> - fix(hubble): stabilize adjacent edge filters ([#999](https://github.com/apache/hugegraph-toolchain/pull/999)) by @imbajin
> - fix(hubble): preserve query editor state ([#1001](https://github.com/apache/hugegraph-toolchain/pull/1001)) by @imbajin
> - fix(tools): await dump output workers ([#937](https://github.com/apache/hugegraph-toolchain/pull/937)) by @imbajin
> - fix(hubble): remove duplicate JSONbig import in analysis api ([#1015](https://github.com/apache/hugegraph-toolchain/pull/1015)) by @imbajin
> - fix(hubble): page ingest execution history ([#1005](https://github.com/apache/hugegraph-toolchain/pull/1005)) by @imbajin
> - fix(loader): preserve distinct failed rows ([#992](https://github.com/apache/hugegraph-toolchain/pull/992)) by @imbajin
> - fix(loader): isolate concurrent reader state ([#996](https://github.com/apache/hugegraph-toolchain/pull/996)) by @imbajin
> - fix(hubble): preserve algorithm form inputs ([#935](https://github.com/apache/hugegraph-toolchain/pull/935)) by @imbajin
> - fix(loader): reject unsupported short ID types ([#1011](https://github.com/apache/hugegraph-toolchain/pull/1011)) by @imbajin
> - fix(tools): preserve backup and migrate recovery ([#976](https://github.com/apache/hugegraph-toolchain/pull/976)) by @imbajin
> - fix(tools): remove 1.8-only user_nickname from auth restore test fixture ([#1016](https://github.com/apache/hugegraph-toolchain/pull/1016)) by @imbajin
> - fix(tools): verify deployment archives ([#987](https://github.com/apache/hugegraph-toolchain/pull/987)) by @imbajin
> - fix(tools): check installation cleanup targets ([#962](https://github.com/apache/hugegraph-toolchain/pull/962)) by @imbajin
> - fix(hubble): check vermeer dev ownership ([#947](https://github.com/apache/hugegraph-toolchain/pull/947)) by @imbajin
> - fix(go-client): preserve the task ID when deleting a vertex label ([#1018](https://github.com/apache/hugegraph-toolchain/pull/1018)) by @enonnay
> - fix(loader): scope vertex prefilter per import ([#979](https://github.com/apache/hugegraph-toolchain/pull/979)) by @imbajin
> - fix(hubble): correct graph growth metrics ([#1003](https://github.com/apache/hugegraph-toolchain/pull/1003)) by @imbajin
> - fix(loader): handle BOM conversion failures ([#957](https://github.com/apache/hugegraph-toolchain/pull/957)) by @imbajin
> - fix(loader): retain pending rows and retire successful inputs on failure replay ([#1022](https://github.com/apache/hugegraph-toolchain/pull/1022)) by @bitflicker64
> - fix(loader): preserve local CSV progress across read limits and orderly shutdown ([#1021](https://github.com/apache/hugegraph-toolchain/pull/1021)) by @bitflicker64
> - fix(hubble): replace LGPL JavaCSV with Apache Commons CSV for user imports ([#1030](https://github.com/apache/hugegraph-toolchain/pull/1030)) by @imbajin
> - fix(dist): correct the JLine group and list four packaged JAR versions ([#1025](https://github.com/apache/hugegraph-toolchain/pull/1025)) by @Postroggy
> - fix(hubble): stabilize task option recovery tests ([#1023](https://github.com/apache/hugegraph-toolchain/pull/1023)) by @WaterWhisperer
> - fix(dist): correct bundled dependency license attribution ([#1031](https://github.com/apache/hugegraph-toolchain/pull/1031)) by @imbajin
> - fix(loader): count Spark API writes in insertSuccessCnt ([#1029](https://github.com/apache/hugegraph-toolchain/pull/1029)) by @dragonknightk
> - fix(tools): sort restore types in dependency order ([#1034](https://github.com/apache/hugegraph-toolchain/pull/1034)) by @dragonknightk
> - fix(hubble): sanitize smoke failure evidence ([#1007](https://github.com/apache/hugegraph-toolchain/pull/1007)) by @imbajin
> - fix(loader): redact source diagnostics ([#949](https://github.com/apache/hugegraph-toolchain/pull/949)) by @imbajin
> - fix(loader): stop retrying uncertain SUM updates ([#1036](https://github.com/apache/hugegraph-toolchain/pull/1036)) by @Postroggy
> - fix(hubble): save app metadata atomically ([#985](https://github.com/apache/hugegraph-toolchain/pull/985)) by @imbajin
> - fix(hubble): protect source installations ([#1000](https://github.com/apache/hugegraph-toolchain/pull/1000)) by @imbajin
> - fix(hubble): reconcile default graph changes ([#977](https://github.com/apache/hugegraph-toolchain/pull/977)) by @imbajin
> - fix(hubble): bind advanced OLTP edge filters ([#989](https://github.com/apache/hugegraph-toolchain/pull/989)) by @imbajin
> - fix(hubble): recover schema saves and lists ([#952](https://github.com/apache/hugegraph-toolchain/pull/952)) by @imbajin
> - fix(hubble): scope algorithm history and previews ([#1008](https://github.com/apache/hugegraph-toolchain/pull/1008)) by @imbajin
> - fix(dist): correct the README license record for @antv/util 2.0.17 ([#1041](https://github.com/apache/hugegraph-toolchain/pull/1041)) by @Postroggy
> - fix(loader): respect --check-vertex when Spark inserts edges ([#1040](https://github.com/apache/hugegraph-toolchain/pull/1040)) by @WhelanLabs
> - fix(tools): distinguish restore write failures from backup read errors ([#1026](https://github.com/apache/hugegraph-toolchain/pull/1026)) by @Postroggy
> - fix(hubble): preserve built-in graph space ([#995](https://github.com/apache/hugegraph-toolchain/pull/995)) by @imbajin
> - fix(hubble): keep canvas filters in sync ([#936](https://github.com/apache/hugegraph-toolchain/pull/936)) by @imbajin
> - fix(tools): guard scheduled backup retention ([#1004](https://github.com/apache/hugegraph-toolchain/pull/1004)) by @imbajin
> - fix(dist): exclude documentation screenshots and ship HugeGraph app icons ([#1042](https://github.com/apache/hugegraph-toolchain/pull/1042)) by @bitflicker64
> - fix(hubble): bound Operations probe queues ([#1010](https://github.com/apache/hugegraph-toolchain/pull/1010)) by @imbajin
> - fix(hubble): improve graph edit history ([#1006](https://github.com/apache/hugegraph-toolchain/pull/1006)) by @imbajin
> - fix(hubble): make Groovy schema exports replayable ([#982](https://github.com/apache/hugegraph-toolchain/pull/982)) by @imbajin
> - fix(hubble): scope import mapping choices ([#932](https://github.com/apache/hugegraph-toolchain/pull/932)) by @imbajin
> - fix(hubble): preserve async task IDs and history ([#978](https://github.com/apache/hugegraph-toolchain/pull/978)) by @imbajin
> - fix(hubble): preserve Cypher result rows and column aliases ([#986](https://github.com/apache/hugegraph-toolchain/pull/986)) by @imbajin
> - fix(loader): resume ORC and Parquet input at saved offsets ([#1014](https://github.com/apache/hugegraph-toolchain/pull/1014)) by @imbajin
> - fix(hubble): verify sample graph import order ([#963](https://github.com/apache/hugegraph-toolchain/pull/963)) by @imbajin
> - fix(hubble): preserve history when manual deletion overlaps cleanup ([#1009](https://github.com/apache/hugegraph-toolchain/pull/1009)) by @imbajin
> - fix(hubble): guard graph context switches ([#983](https://github.com/apache/hugegraph-toolchain/pull/983)) by @imbajin
> - fix(loader): stop writes after cancellation ([#934](https://github.com/apache/hugegraph-toolchain/pull/934)) by @imbajin
> - fix(hubble): resolve automatic edge endpoints ([#990](https://github.com/apache/hugegraph-toolchain/pull/990)) by @imbajin
> - fix(hubble): surface sanitized import error cause ([#914](https://github.com/apache/hugegraph-toolchain/pull/914)) by @scy7796
> - fix(client, hubble): preserve schema errors and clarify query permissions ([#1048](https://github.com/apache/hugegraph-toolchain/pull/1048)) by @bitflicker64
> - fix(hubble): remove unused Cron validator with conflicting license declarations ([#1050](https://github.com/apache/hugegraph-toolchain/pull/1050)) by @bitflicker64
> - fix(client,hubble,tools): validate backups, probe auth anonymously, and surface import error details ([#1049](https://github.com/apache/hugegraph-toolchain/pull/1049)) by @imbajin
> - fix(loader): read a single CSV header after leading empty lines ([#1054](https://github.com/apache/hugegraph-toolchain/pull/1054)) by @bitflicker64
> - fix(spark): preserve nullable vertex and edge properties on null input ([#1056](https://github.com/apache/hugegraph-toolchain/pull/1056)) by @bitflicker64

#### Other Changes (42)

> [!DETAILS]- **Show all 42 other PRs**
>
> - feat: add slack channel ([#702](https://github.com/apache/hugegraph-toolchain/pull/702)) by @zyxxoo
> - doc: add AGENTS.md, update README and project config ([#711](https://github.com/apache/hugegraph-toolchain/pull/711)) by @imbajin
> - chore(loader): improve the perf in loader-ci ([#724](https://github.com/apache/hugegraph-toolchain/pull/724)) by @lokidundun
> - ci: add rerun workflow for module CI failures ([#730](https://github.com/apache/hugegraph-toolchain/pull/730)) by @contrueCT
> - chore(ci): replace hardcoded server commit with latest release ([#732](https://github.com/apache/hugegraph-toolchain/pull/732)) by @lokidundun
> - chore(deps): bump Log4j to 2.25.5 ([#763](https://github.com/apache/hugegraph-toolchain/pull/763)) by @skrcode
> - chore(build): prepare shared validation tools ([#775](https://github.com/apache/hugegraph-toolchain/pull/775)) by @imbajin
> - refactor(loader): prepare JVM tests and resource for Java17 ([#778](https://github.com/apache/hugegraph-toolchain/pull/778)) by @imbajin
> - refactor(ci): enforce the Java 17 SDK build contract ([#787](https://github.com/apache/hugegraph-toolchain/pull/787)) by @imbajin
> - refactor: verify same-source Java 17 images ([#784](https://github.com/apache/hugegraph-toolchain/pull/784)) by @imbajin
> - refactor(loader): include source runtime dependencies ([#804](https://github.com/apache/hugegraph-toolchain/pull/804)) by @imbajin
> - refactor(ci): scope toolchain validation ([#816](https://github.com/apache/hugegraph-toolchain/pull/816)) by @imbajin
> - refactor(loader): guard concurrent graph loading ([#815](https://github.com/apache/hugegraph-toolchain/pull/815)) by @imbajin
> - refactor(hubble): close the async executor ([#818](https://github.com/apache/hugegraph-toolchain/pull/818)) by @imbajin
> - chore(ci): verify Hubble query smoke results ([#823](https://github.com/apache/hugegraph-toolchain/pull/823)) by @imbajin
> - test: improve coverage across toolchain modules before 1.8.0 ([#805](https://github.com/apache/hugegraph-toolchain/pull/805)) by @bitflicker64
> - refactor(hubble): simplify Java 17 maintenance ([#839](https://github.com/apache/hugegraph-toolchain/pull/839)) by @imbajin
> - test(client): run SameNeighborsBatchApiTest in the API suite ([#851](https://github.com/apache/hugegraph-toolchain/pull/851)) by @arshilkxwork
> - test(hubble): gate core UI flows with reusable verification ([#867](https://github.com/apache/hugegraph-toolchain/pull/867)) by @imbajin
> - chore: limit open PRs to five and exempt a trusted contributor ([#906](https://github.com/apache/hugegraph-toolchain/pull/906)) by @imbajin
> - chore(hubble): verify operations contracts ([#919](https://github.com/apache/hugegraph-toolchain/pull/919)) by @imbajin
> - chore(hubble): remove frontend leftovers ([#924](https://github.com/apache/hugegraph-toolchain/pull/924)) by @imbajin
> - chore(hubble): isolate ingest test files ([#960](https://github.com/apache/hugegraph-toolchain/pull/960)) by @imbajin
> - docs(github): request sanitized examples ([#951](https://github.com/apache/hugegraph-toolchain/pull/951)) by @imbajin
> - chore(hubble): remove the unused digest helper ([#967](https://github.com/apache/hugegraph-toolchain/pull/967)) by @imbajin
> - chore(loader): isolate mapping test files ([#958](https://github.com/apache/hugegraph-toolchain/pull/958)) by @imbajin
> - refactor(hubble): compose schema and check index ownership ([#988](https://github.com/apache/hugegraph-toolchain/pull/988)) by @imbajin
> - chore(hubble): retire legacy behave smoke ([#998](https://github.com/apache/hugegraph-toolchain/pull/998)) by @imbajin
> - test(hubble): allow more time for multi-step Jest cases ([#1012](https://github.com/apache/hugegraph-toolchain/pull/1012)) by @imbajin
> - test(hubble): raise global Jest testTimeout to 15000ms ([#1017](https://github.com/apache/hugegraph-toolchain/pull/1017)) by @imbajin
> - doc(go-client): fix README examples and add runnable Go examples ([#913](https://github.com/apache/hugegraph-toolchain/pull/913)) by @n24q02m
> - chore: exempt contributor from pr cap ([#1032](https://github.com/apache/hugegraph-toolchain/pull/1032)) by @imbajin
> - test(tools): check a copied backup against its source inventory before restore ([#1024](https://github.com/apache/hugegraph-toolchain/pull/1024)) by @Postroggy
> - test(client): support omitted passwords in user responses ([#1038](https://github.com/apache/hugegraph-toolchain/pull/1038)) by @bitflicker64
> - chore(dist): extend HugeGraph NOTICE copyright through 2027 ([#1043](https://github.com/apache/hugegraph-toolchain/pull/1043)) by @bitflicker64
> - docs(dist): clarify Hubble frontend MIT and ISC declarations ([#1045](https://github.com/apache/hugegraph-toolchain/pull/1045)) by @bitflicker64
> - test(hubble): run isolated browser regressions in parallel ([#1044](https://github.com/apache/hugegraph-toolchain/pull/1044)) by @bitflicker64
> - test(hubble): wait for schema error messages before opening the vertex menu ([#1046](https://github.com/apache/hugegraph-toolchain/pull/1046)) by @bitflicker64
> - docs: sync PR description guidance from hugegraph#3653 ([#1047](https://github.com/apache/hugegraph-toolchain/pull/1047)) by @imbajin
> - test(hubble): verify canvas filter selections before checking rendered edges ([#1055](https://github.com/apache/hugegraph-toolchain/pull/1055)) by @bitflicker64
> - test(client): pin Server and SDK to 8c879da1 and verify current Gremlin behavior ([#1051](https://github.com/apache/hugegraph-toolchain/pull/1051)) by @bitflicker64
> - **BREAKING CHANGE**: refactor: remove 'incubating' branding, update docs & packaging ([#716](https://github.com/apache/hugegraph-toolchain/pull/716)) by @contrueCT

### hugegraph-computer

#### API Changes (6)

> [!DETAILS]- **Show all 6 API change PRs**
>
> - **BREAKING CHANGE**: Prepare 1.8.0 for **Java 17** and move Commons/Toolchain dependencies from 1.3.0 to 1.8.0 (shared revision for Commons, Client, and Loader; updated runtime dependencies, JVM options, offline Loader factory, and Hadoop 3.5 HDFS CI) [#363](https://github.com/apache/hugegraph-computer/pull/363)
> - Expose authenticated `GET /api/v1/workers/availability` for scoped worker readiness, add `VERMEER_PD_PASSWORD_FILE` / `pd_password_file` support, and propagate load failures cleanly [#366](https://github.com/apache/hugegraph-computer/pull/366)
> - **BREAKING CHANGE**: Reject unsupported `POST` requests to the Vermeer native task collection with HTTP `405` (`Allow: GET`) instead of returning a success-shaped no-op; direct callers to `/api/v1/tasks/create` (keeping auth ahead of method rejection) [#368](https://github.com/apache/hugegraph-computer/pull/368)
> - Expose administrator-scoped, read-only `GET /api/v1/admin/cluster` snapshot with independent cluster readiness checks and bounded CPU/RSS process telemetry [#369](https://github.com/apache/hugegraph-computer/pull/369)
> - **BREAKING CHANGE**: Optimize triangle count and clustering coefficient with degree-oriented adjacency and adaptive intersections; triangle counts now use 64-bit output (**existing `INT` property keys require migration to `LONG`**) [#377](https://github.com/apache/hugegraph-computer/pull/377)
> - **BREAKING CHANGE**: Bound cycle detection search state and correct cycle-length boundaries; boolean output now uses `INT` (**existing `TEXT` property keys require migration**) [#380](https://github.com/apache/hugegraph-computer/pull/380)

#### Feature Changes (2)

> [!DETAILS]- **Show all 2 feature PRs**
>
> - Support 5- or 6-part edge ID format introduced in HugeGraph 1.7+ [#349](https://github.com/apache/hugegraph-computer/pull/349)
> - **BREAKING CHANGE**: Support file-backed credentials for Vermeer Helm deployments; switch to versioned HMAC-SHA256 tokens without legacy downgrade and validate file-backed signing configuration before listeners start [#367](https://github.com/apache/hugegraph-computer/pull/367)

#### Bug Fixes (16)

> [!DETAILS]- **Show all 16 bug fix PRs**
>
> - Add Vermeer Web UI build pipeline [#348](https://github.com/apache/hugegraph-computer/pull/348)
> - Replace `revision` with `${project.version}` in artifacts path [#352](https://github.com/apache/hugegraph-computer/pull/352)
> - Use `GET` for CI rerun freshness check [#354](https://github.com/apache/hugegraph-computer/pull/354)
> - Prevent sender control future race [#357](https://github.com/apache/hugegraph-computer/pull/357)
> - Retain license files in source archives [#364](https://github.com/apache/hugegraph-computer/pull/364)
> - Align Vermeer release version from 1.7.0 to 1.8.0 (**upgrade note**: Master rejects Workers reporting a different version — deploy matching Master and Worker images together) [#370](https://github.com/apache/hugegraph-computer/pull/370)
> - Reject incomplete Louvain and weighted Louvain output before the first iteration finishes [#371](https://github.com/apache/hugegraph-computer/pull/371)
> - Make Louvain output readiness explicit with an atomic publication flag [#372](https://github.com/apache/hugegraph-computer/pull/372)
> - Handle Louvain degenerate inputs safely (zero-weight/invalid edges) [#373](https://github.com/apache/hugegraph-computer/pull/373)
> - Correct distributed closeness centrality traversal (global source IDs, fixed sampled adjacency, 64-bit distance sums) [#374](https://github.com/apache/hugegraph-computer/pull/374)
> - Replace betweenness centrality path enumeration with unweighted Brandes synchronized batches [#375](https://github.com/apache/hugegraph-computer/pull/375)
> - Validate Vermeer algorithm output using final aggregate values [#376](https://github.com/apache/hugegraph-computer/pull/376)
> - Make the Vermeer quickstart worker available in the common pool on first use [#382](https://github.com/apache/hugegraph-computer/pull/382)
> - Make `vermeer.sh` launcher directly executable (`0755` with proper shebang placement) [#383](https://github.com/apache/hugegraph-computer/pull/383)
> - Include `supervisord` 0.6.9 license in Vermeer binary distributions [#384](https://github.com/apache/hugegraph-computer/pull/384)
> - Keep original BSD headers on bundled Protobuf compiler include files [#391](https://github.com/apache/hugegraph-computer/pull/391)

#### Other Changes (13)

> [!DETAILS]- **Show all 13 other PRs**
>
> - Add Slack channel link [#343](https://github.com/apache/hugegraph-computer/pull/343)
> - Add `AGENTS.md`, update docs and `.gitignore` (includes sub-branch PR [#345](https://github.com/apache/hugegraph-computer/pull/345)) [#344](https://github.com/apache/hugegraph-computer/pull/344)
> - **BREAKING CHANGE** (branding/packaging): Remove `'incubating'` branding, update docs, release scripts, assembly config, and ASF dist SVN paths [#346](https://github.com/apache/hugegraph-computer/pull/346)
> - Add automatic rerun workflow for CI [#347](https://github.com/apache/hugegraph-computer/pull/347)
> - Cross-compile Vermeer Docker binaries using BuildKit `TARGETOS`/`TARGETARCH` [#353](https://github.com/apache/hugegraph-computer/pull/353)
> - Fix `README.md` file diagram [#356](https://github.com/apache/hugegraph-computer/pull/356)
> - Add Pullfrog review workflow [#381](https://github.com/apache/hugegraph-computer/pull/381)
> - Extend HugeGraph `NOTICE` copyright through 2027 [#385](https://github.com/apache/hugegraph-computer/pull/385)
> - Sync PR description guidance from `apache/hugegraph#3653` [#386](https://github.com/apache/hugegraph-computer/pull/386)
> - Exclude documentation screenshots from source archives [#387](https://github.com/apache/hugegraph-computer/pull/387)
> - Use Python 3.12 for Computer Server compatibility CI jobs [#388](https://github.com/apache/hugegraph-computer/pull/388)
> - Verify MovieLens download for both Server CI jobs [#389](https://github.com/apache/hugegraph-computer/pull/389)
> - **BREAKING CHANGE** (packaging layout): Include linked Go module licenses and startup guides in Vermeer Linux packages, pack into a single top-level release directory, and remove host-wide process-name match on stop [#390](https://github.com/apache/hugegraph-computer/pull/390)

### hugegraph-ai

#### API Changes (9)

> [!DETAILS]- **Show all 9 API change PRs**
>
> - **BREAKING CHANGE**: Upgrade Python client CI from HugeGraph 1.3.0 to 1.7.0, remove legacy version gates for `/metrics/system`, and add a version guard rejecting servers older than `1.5.0` [#320](https://github.com/apache/hugegraph-ai/pull/320)
> - Add `POST /graph/extract` REST API for programmatic graph extraction [#351](https://github.com/apache/hugegraph-ai/pull/351)
> - Add opt-in model review and bounded repair workflow to property-graph extraction via `POST /graph/extract` (adds per-chunk `chunk_results` and diagnostics) [#372](https://github.com/apache/hugegraph-ai/pull/372)
> - Align `hugegraph-mcp` toolsets and harden AI refresh contracts [#382](https://github.com/apache/hugegraph-ai/pull/382)
> - Extract standalone `hugegraph-llm-core` SDK for schema design and property-graph extraction (Pydantic-only base dependency, sync/async APIs, compatibility adapters) [#387](https://github.com/apache/hugegraph-ai/pull/387)
> - **BREAKING CHANGE**: Complete Python client REST coverage (194 explicit REST operations + 17 named OLAP job algorithms); new code uses `snake_case` (public `CamelCase` methods remain direct aliases), **parameter and return-value changes require migration**, and **manager-owned `close()` is removed** (close `PyHugeClient` directly) [#392](https://github.com/apache/hugegraph-ai/pull/392)
> - Add opt-in `trace` to `POST /rag` response via `RAGRequest.include_trace` (default `False`) [#411](https://github.com/apache/hugegraph-ai/pull/411)
> - Add opt-in HTTP response size limits and request deadlines (`client.session.request_guard`) to `hugegraph-python-client` [#467](https://github.com/apache/hugegraph-ai/pull/467)
> - Add authenticated read-only Streamable HTTP transport on loopback (`127.0.0.1`) to `hugegraph-mcp` (RS256 bearer tokens with `hugegraph:read` scope; exposes `inspect_graph_tool`, `inspect_schema_tool`, `query_graph_data_tool`) [#468](https://github.com/apache/hugegraph-ai/pull/468)

#### Feature Changes (10)

> [!DETAILS]- **Show all 10 feature PRs**
>
> - Add basic unit tests for `hugegraph-llm` RAG functions [#311](https://github.com/apache/hugegraph-ai/pull/311)
> - Add Ruff formatting/linting, initial mypy configuration, and pre-commit hooks [#313](https://github.com/apache/hugegraph-ai/pull/313)
> - **BREAKING CHANGE**: Remove GPL-licensed `python-igraph` dependency for Apache License compatibility [#314](https://github.com/apache/hugegraph-ai/pull/314)
> - Support numeric vertex ID queries in `hugegraph-llm` [#329](https://github.com/apache/hugegraph-ai/pull/329)
> - Support text-based PDF uploads for RAG documents (using `pypdf`) [#356](https://github.com/apache/hugegraph-ai/pull/356)
> - Persist schema generator examples [#362](https://github.com/apache/hugegraph-ai/pull/362)
> - Add standalone `hugegraph-mcp` module V1 (16 `v2_core` tools by default, 10 `v1` compatibility tools; requires Python >= 3.10 and HugeGraph Server >= 1.7.0; persisted confirmed write plans) [#368](https://github.com/apache/hugegraph-ai/pull/368)
> - Introduce **Ontogeny**, a standalone self-improving ontology platform in Apache HugeGraph AI (includes stacked branch fixes from PR [#391](https://github.com/apache/hugegraph-ai/pull/391)) [#380](https://github.com/apache/hugegraph-ai/pull/380)
> - **BREAKING CHANGE**: Require **Python 3.12+** (supporting Python 3.12–3.14) and modernize workspace dependencies (Gradio, MCP, LLM providers, numerical libs, CI, and Docker defaults) [#389](https://github.com/apache/hugegraph-ai/pull/389)
> - Add PEP 561 `py.typed` markers, English `hugegraph-llm-sdk` README, and fix example client close order [#454](https://github.com/apache/hugegraph-ai/pull/454)

#### Option Changes (5)

> [!DETAILS]- **Show all 5 option change PRs**
>
> - Make graph extraction `split_type` configurable (optional parameter instead of always forcing `document`) [#359](https://github.com/apache/hugegraph-ai/pull/359)
> - **BREAKING CHANGE** (config precedence): Honor external environment variables and Secrets over retained `.env` values; stop writing effective settings back to mounted files at startup [#396](https://github.com/apache/hugegraph-ai/pull/396)
> - Make `InfoExtract` `max_length` configurable via settings instead of hard-coded `256` [#415](https://github.com/apache/hugegraph-ai/pull/415)
> - Document missing `hugegraph-llm` config keys (`CUR_VECTOR_INDEX`, `EXTRACT_USE_CHAT`, `TEXT2GQL_USE_CHAT`, etc.) and check `config.md` against settings [#445](https://github.com/apache/hugegraph-ai/pull/445)
> - Document `HUGEGRAPH_MCP_MAX_REPEAT_TIMES` (default `10`) and enforce MCP README config table contract tests [#446](https://github.com/apache/hugegraph-ai/pull/446)

#### Bug Fixes (49)

> [!DETAILS]- **Show all 49 bug fix PRs**
>
> - Handle empty Gremlin examples when building index [#323](https://github.com/apache/hugegraph-ai/pull/323)
> - Implement graphspace-scoped auth routing in Python client (dual-path strategy compatible with HugeGraph 1.7+ without `PathFilter`) [#325](https://github.com/apache/hugegraph-ai/pull/325)
> - Fix upstream sync GitHub Action failure [#328](https://github.com/apache/hugegraph-ai/pull/328)
> - Resolve edge creation failure due to vertex ID mismatch [#331](https://github.com/apache/hugegraph-ai/pull/331)
> - Improve graph JSON parsing robustness for LLM outputs [#332](https://github.com/apache/hugegraph-ai/pull/332)
> - Improve RAG demo error handling [#335](https://github.com/apache/hugegraph-ai/pull/335)
> - Handle silent-skip anti-pattern in `test_gremlin.py` [#336](https://github.com/apache/hugegraph-ai/pull/336)
> - Fix `POST /config/graph` `AttributeError` (`req.name` -> `req.graph`) [#337](https://github.com/apache/hugegraph-ai/pull/337)
> - Strip markdown code fences in keyword extraction parser [#338](https://github.com/apache/hugegraph-ai/pull/338)
> - Avoid double execution in `schedule_stream_flow` [#363](https://github.com/apache/hugegraph-ai/pull/363)
> - Replace `retry` with `tenacity` in `ollama.py` [#367](https://github.com/apache/hugegraph-ai/pull/367)
> - **BREAKING CHANGE** (package name restoration): Restore Python client PyPI distribution name from `hugegraph-python-client` back to `hugegraph-python` (module directory and `pyhugegraph` imports unchanged) [#374](https://github.com/apache/hugegraph-ai/pull/374)
> - Parse task `error_message` in Vermeer client [#375](https://github.com/apache/hugegraph-ai/pull/375)
> - Preserve semantic embedding batch order [#377](https://github.com/apache/hugegraph-ai/pull/377)
> - Install active modules from Git source archives (remove excluded `hugegraph-ml` from root extras/local sources) [#381](https://github.com/apache/hugegraph-ai/pull/381)
> - Guard LiteLLM compatibility for Nuitka binary builds [#394](https://github.com/apache/hugegraph-ai/pull/394)
> - Small Python client builder and error-log fixes with tests [#401](https://github.com/apache/hugegraph-ai/pull/401)
> - Keep `hugegraph-llm-sdk` exceptions intact across `copy` and `pickle` [#402](https://github.com/apache/hugegraph-ai/pull/402)
> - Handle malformed inputs and close plan-store connections in `hugegraph-mcp` [#403](https://github.com/apache/hugegraph-ai/pull/403)
> - Fix schema edge-label property validation, middleware, and vector-store issues with tests [#404](https://github.com/apache/hugegraph-ai/pull/404)
> - Correct `DEFAULT` primary-key strategy handling in SDK and example retrieval query passing in Text2Gremlin [#407](https://github.com/apache/hugegraph-ai/pull/407)
> - Type `agenerate_streaming` as directly async-iterable [#413](https://github.com/apache/hugegraph-ai/pull/413)
> - Resolve omitted prompt fields from the live `PromptConfig` [#417](https://github.com/apache/hugegraph-ai/pull/417)
> - Send non-ASCII vertex IDs as UTF-8 in Python client [#420](https://github.com/apache/hugegraph-ai/pull/420)
> - Deduplicate graph knowledge globally and keep isolated matched vertices [#421](https://github.com/apache/hugegraph-ai/pull/421)
> - Raise the server message after retrying HTTP 500 in Python client [#433](https://github.com/apache/hugegraph-ai/pull/433)
> - Use built-in prompts when `config_prompt.yaml` is empty [#438](https://github.com/apache/hugegraph-ai/pull/438)
> - Render display math in RAG answer panes [#440](https://github.com/apache/hugegraph-ai/pull/440)
> - Persist deletion-only vertex index refreshes [#441](https://github.com/apache/hugegraph-ai/pull/441)
> - Preserve previous questions when batch uploads fail [#444](https://github.com/apache/hugegraph-ai/pull/444)
> - Guard empty, duplicate-shrunk, and missing-key inputs in `MergeDedupRerank` [#448](https://github.com/apache/hugegraph-ai/pull/448)
> - Eliminate busy-loop and resource leaks in `AnswerSynthesize` streaming [#453](https://github.com/apache/hugegraph-ai/pull/453)
> - Deduplicate English tokens and ungate CJK segmentation in `MultiLingualTextRank` [#458](https://github.com/apache/hugegraph-ai/pull/458)
> - Handle pre-parsed inputs and `'[]'` fallback in `SchemaBuildNode` [#460](https://github.com/apache/hugegraph-ai/pull/460)
> - Avoid `KeywordExtract` state leakage and skip LLM initialization in `textrank` mode [#465](https://github.com/apache/hugegraph-ai/pull/465)
> - Preserve `AnswerSynthesize` state, cancel sibling tasks on error, and stream `context_body` asynchronously (`#473`) [#474](https://github.com/apache/hugegraph-ai/pull/474)
> - Keep triples when disambiguation returns no parseable answer [#475](https://github.com/apache/hugegraph-ai/pull/475)
> - Keep `hugegraph_llm.config` imports independent of server logging and global YAML settings [#476](https://github.com/apache/hugegraph-ai/pull/476)
> - Distinguish graph configuration failures (connection/auth/permission/lookup/400/503) in `POST /config/graph` [#477](https://github.com/apache/hugegraph-ai/pull/477)
> - Send graph creation JSON (`application/json`) on HugeGraph 1.7.0 graphspace routes [#480](https://github.com/apache/hugegraph-ai/pull/480)
> - Keep RAG templates and archive checks working in release archives [#485](https://github.com/apache/hugegraph-ai/pull/485)
> - Cover Ontogeny sources and typed package markers in license checks [#486](https://github.com/apache/hugegraph-ai/pull/486)
> - Detect duplicate UUIDs in `SET` properties across spellings in `hugegraph-llm-sdk` [#490](https://github.com/apache/hugegraph-ai/pull/490)
> - Escape Milvus remove filter and preserve string vertex IDs [#492](https://github.com/apache/hugegraph-ai/pull/492)
> - Distinguish idempotent agent writes from failed execution in Ontogeny [#493](https://github.com/apache/hugegraph-ai/pull/493)
> - Submit the selected domain folder on immediate confirmation in Ontogeny [#495](https://github.com/apache/hugegraph-ai/pull/495)
> - Recheck admin access for each Admin Tools log action (view/refresh/clear) [#496](https://github.com/apache/hugegraph-ai/pull/496)
> - Omit empty screenshot directories from source archives [#507](https://github.com/apache/hugegraph-ai/pull/507)
> - Allow Nuitka build data downloads without a terminal in `rag-bin` [#508](https://github.com/apache/hugegraph-ai/pull/508)

#### Other Changes (33)

> [!DETAILS]- **Show all 33 other PRs**
>
> - Integrate `pycgraph` with `uv` for ARM64 support [#309](https://github.com/apache/hugegraph-ai/pull/309)
> - Add Slack channel link to `README.md` (PR titled `Feature vaughn`) [#316](https://github.com/apache/hugegraph-ai/pull/316)
> - **BREAKING CHANGE** (branding/packaging): Remove `'incubating'` branding, remove `DISCLAIMER`, update `NOTICE`, docs, links, release source naming, and ASF dist SVN path [#318](https://github.com/apache/hugegraph-ai/pull/318)
> - Add automatic rerun workflow for CI [#321](https://github.com/apache/hugegraph-ai/pull/321)
> - Add root agent guidance (`AGENTS.md`) and refine LLM module rules [#339](https://github.com/apache/hugegraph-ai/pull/339)
> - Pin Python client 1.7.0 shape with deterministic structural assertions [#342](https://github.com/apache/hugegraph-ai/pull/342)
> - Enhance test framework and quality in core modules [#357](https://github.com/apache/hugegraph-ai/pull/357)
> - Fix code scan findings in core modules [#358](https://github.com/apache/hugegraph-ai/pull/358)
> - Introduce `ty` for type checking (non-blocking) [#366](https://github.com/apache/hugegraph-ai/pull/366)
> - Prepare AI, LLM, and Python client packages for 1.8.0 release (`hugegraph-ml` remains at 1.7.0 and excluded from source archives) [#379](https://github.com/apache/hugegraph-ai/pull/379)
> - Fix DeepWiki badges in docs [#384](https://github.com/apache/hugegraph-ai/pull/384)
> - Align 1.8.0 version/chart metadata and consolidate selective Python CI [#386](https://github.com/apache/hugegraph-ai/pull/386)
> - **BREAKING CHANGE**: Retire duplicate RAG Helm chart in `hugegraph-ai` (migrate to the canonical HugeGraph system Helm chart; Docker and Compose workflows remain available) [#393](https://github.com/apache/hugegraph-ai/pull/393)
> - Validate deployment changes without a full LLM runner in CI [#400](https://github.com/apache/hugegraph-ai/pull/400)
> - Streamline module documentation and navigation [#406](https://github.com/apache/hugegraph-ai/pull/406)
> - Test `.env` typed round-trip and import purity [#418](https://github.com/apache/hugegraph-ai/pull/418)
> - Index schema lookups in `extract_triples_by_regex_with_schema` (perf) [#423](https://github.com/apache/hugegraph-ai/pull/423)
> - Stop leaking un-awaited mock coroutines in builder tests [#425](https://github.com/apache/hugegraph-ai/pull/425)
> - Limit open PRs and exempt trusted contributor [#426](https://github.com/apache/hugegraph-ai/pull/426)
> - Move pull request branch deletion setting [#427](https://github.com/apache/hugegraph-ai/pull/427)
> - Remove obsolete workflow notes in `hugegraph-llm` [#442](https://github.com/apache/hugegraph-ai/pull/442)
> - Remove legacy fork sync configurations [#450](https://github.com/apache/hugegraph-ai/pull/450)
> - Bump `react-router` and `react-router-dom` in `/ontogeny/web` (dependabot) [#462](https://github.com/apache/hugegraph-ai/pull/462)
> - Warn about Python client tests missed by both CI selections [#466](https://github.com/apache/hugegraph-ai/pull/466)
> - Add Pullfrog review workflow [#469](https://github.com/apache/hugegraph-ai/pull/469)
> - Source Orbitron font from npm and ship its OFL license in Ontogeny [#484](https://github.com/apache/hugegraph-ai/pull/484)
> - Remove unused `SCHEMA_EXAMPLE_PROMPT` and stale TODOs [#487](https://github.com/apache/hugegraph-ai/pull/487)
> - Align local `hugegraph-llm` pytest selection with CI [#497](https://github.com/apache/hugegraph-ai/pull/497)
> - Make LLM configuration file tests portable on Windows [#498](https://github.com/apache/hugegraph-ai/pull/498)
> - Extend HugeGraph `NOTICE` copyright through 2027 [#503](https://github.com/apache/hugegraph-ai/pull/503)
> - Sync PR description guidance from `apache/hugegraph#3653` [#504](https://github.com/apache/hugegraph-ai/pull/504)
> - Exclude documentation screenshots from source archives [#505](https://github.com/apache/hugegraph-ai/pull/505)
> - Verify Gremlin method errors on current and 1.7 Servers [#506](https://github.com/apache/hugegraph-ai/pull/506)

### Release Details

Please check the release details, artifacts, and contributors in each repository:

- [Server Release Notes](https://github.com/apache/hugegraph/releases/tag/1.8.0) — 380 PRs · [compare 1.7.0...1.8.0](https://github.com/apache/hugegraph/compare/1.7.0...1.8.0)
- [Toolchain Release Notes](https://github.com/apache/hugegraph-toolchain/releases/tag/1.8.0) — 276 PRs · [compare 1.7.0...1.8.0](https://github.com/apache/hugegraph-toolchain/compare/1.7.0...1.8.0)
- [Computer Release Notes](https://github.com/apache/hugegraph-computer/releases/tag/1.8.0) — 37 PRs · [compare 1.7.0...1.8.0](https://github.com/apache/hugegraph-computer/compare/1.7.0...1.8.0)
- [AI Release Notes](https://github.com/apache/hugegraph-ai/releases/tag/1.8.0) — 106 PRs · [compare 1.7.0...1.8.0](https://github.com/apache/hugegraph-ai/compare/1.7.0...1.8.0)
{.cards .td-cards-list}
