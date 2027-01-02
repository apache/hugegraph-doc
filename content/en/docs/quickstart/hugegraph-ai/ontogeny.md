---
title: "Ontogeny Quick Start"
linkTitle: "Ontogeny"
weight: 5
description: "Apache HugeGraph-AI's self-evolving operational ontology platform: declarative YAML modeling, governed writes, Agent integration and self-evolution."
---

**Ontogeny** is a standalone, self-evolving operational ontology platform in `apache/hugegraph-ai`. It declares enterprise **nouns** (objects, properties and
links) and **verbs** (actions, functions and permissions) as YAML models in Git. It compiles them into strongly typed object tables, a unified API and an Apache
HugeGraph projection for applications, analytics and AI Agents.

```text
  Declarative YAML in Git (11 resources: 9 platform resources + 2 manifests)
                              │
                              ▼
  Compile and validate (ontogeny validate / registry)
                              │
              ┌───────────────┼────────────────┐
              ▼               ▼                ▼
  Typed object tables    HugeGraph graph    Governed write path:
  and REST / MCP API     projection
    Rules → Cedar policy → Transaction → Immutable audit → Outbox effects
                                                               │
                                                               ▼
  RSI self-evolution: signal detection → mutation proposal → evaluation → T0–T3 promotion
```

## Start the demo environment

Prepare **Python 3.12+**, **Node.js 22+** and **uv**. Run from the parent directory of the cloned `apache/hugegraph-ai` repository:

```bash {tab="From source (with MCP and console)"}
cd hugegraph-ai/ontogeny
uv venv --python 3.12
source .venv/bin/activate
uv pip install -e '.[mcp]'

cd web && npm ci && npm run build && cd ..
ontogeny serve --demo --open
```
```bash {tab="Local Ollama model"}
# First complete the venv, install, and web build steps from the source tab, then run:
ONTOGENY_LLM_BASE_URL=http://127.0.0.1:11434 \
ONTOGENY_LLM_MODEL=qwen3:27b \
ontogeny serve --demo --open
```
```bash {tab="Docker Compose"}
cd hugegraph-ai/ontogeny
docker compose up -d
# Read the automatically generated initial administrator password
docker compose exec ontogeny cat /data/admin-bootstrap-password
```

Open `http://127.0.0.1:8000/`; the UI and API share the port.

- `--demo` creates `.ontogeny-demo/` for the seed database `erp.db` and metadata/object databases, and loads the `domains/chip-lifecycle` demo domain by
  default.
- Add `--copy-package` to copy the editable package to `.ontogeny-demo/pkg/` so console changes do not affect the demo source package in the repository.
- A fresh deployment creates the `admin` administrator. Without `ONTOGENY_ADMIN_PASSWORD`, a random password is written to
  `.ontogeny-demo/admin-bootstrap-password` (or `/data/admin-bootstrap-password` in Compose). Change the password and delete the file after login.

> [!WARNING]
> **Identity impersonation**: When `ONTOGENY_DEV_AUTH` is unset, demo mode, including default Compose, enables `X-Ontogeny-Principal` impersonation. Set
> `ONTOGENY_DEV_AUTH=0` before external exposure or formal testing; protected operations then require a login session or Bearer token.

## Console tour

These screenshots show a running `ontogeny serve --demo` instance. Click to enlarge.

```gallery
![Ontogeny ontology model view](/images/docs/ontogeny/en/tour-ontology.png) # Ontology model: inspect objects, properties and links
![Ontogeny object table view](/images/docs/ontogeny/en/tour-objects.png) # Object instances: browse strongly typed tables and properties
![Ontogeny graph exploration view](/images/docs/ontogeny/en/tour-graph.png) # Graph explorer: browse relationships in the compiled projection
![Ontogeny function editor](/images/docs/ontogeny/en/fn-editor.png) # Function editor: write, test and publish sandboxed functions
![Ontogeny function test run](/images/docs/ontogeny/en/fn-test.png) # Function dry run: verify inputs and outputs in the sandbox
![Ontogeny audit and governance view](/images/docs/ontogeny/en/tour-audit.png) # Governance and audit: track action approvals and immutable logs
```

## Minimal ontology package (two resource kinds)

The full platform has 11 resources, but loading, validation and queries require only **one `Store` and one `ObjectType`**:

```yaml {tab="ontology.yaml"}
apiVersion: ontogeny/v1
kind: Ontology
metadata: { name: my-domain }
spec: {}
```
```yaml {tab="stores/main.yaml"}
apiVersion: ontogeny/v1
kind: Store
metadata: { name: main }
spec: { type: sqlite, connection: "${MY_DSN}", access: read-write }
```
```yaml {tab="objects/product.yaml"}
apiVersion: ontogeny/v1
kind: ObjectType
metadata: { name: product, display: Product }
spec:
  primaryKey: [product_id]
  properties:
    product_id: { type: string, required: true }
    name: { type: string }
  backing: { store: main, source: { table: product }, mapping: {} }
```

Run `ontogeny validate <package-dir>` and publish in the console after validation succeeds, or upload a zip using **New domain → Import ontology package** in the sidebar
domain switcher.

## Capabilities and upstream documentation

| Area | Description | Upstream details |
| --- | --- | --- |
| **Resources and architecture** | Taxonomy of nine platform resources and two manifests; four-band overview | [Kind taxonomy](https://github.com/apache/hugegraph-ai/blob/main/ontogeny/docs/zh/architecture/00-kind-taxonomy.md) · [Overall architecture](https://github.com/apache/hugegraph-ai/blob/main/ontogeny/docs/zh/architecture/01-overall-architecture.md) |
| **DSL and data flow** | Declarative modeling, mini-expr expressions, three synchronization strategies and graph projection | [Ontology model and DSL](https://github.com/apache/hugegraph-ai/blob/main/ontogeny/docs/zh/architecture/02-ontology-model-and-dsl.md) · [Data and derivation](https://github.com/apache/hugegraph-ai/blob/main/ontogeny/docs/zh/architecture/03-data-and-derivation.md) |
| **Actions, functions and governance** | Sandboxed function editing, Cedar policies, Agent approval and budgets | [Actions and functions](https://github.com/apache/hugegraph-ai/blob/main/ontogeny/docs/zh/architecture/04-actions-and-functions.md) · [Agent governance](https://github.com/apache/hugegraph-ai/blob/main/ontogeny/docs/zh/architecture/05-agent-governance.md) |
| **RSI self-evolution** | Eight signal detectors, LLM mutation proposals, deterministic evaluation and T0–T3 promotion | [RSI self-evolution](https://github.com/apache/hugegraph-ai/blob/main/ontogeny/docs/zh/architecture/06-rsi-self-evolution.md) |
| **UI and reference** | Console tour, FMEA document review example, CLI, API and environment variables | [UI tour](https://github.com/apache/hugegraph-ai/blob/main/ontogeny/docs/zh/usage/09-ui-tour.md) · [Reference](https://github.com/apache/hugegraph-ai/blob/main/ontogeny/docs/zh/usage/12-reference.md) |
{.wide .expand}

> [!TIP]
> The running instance's `/openapi.json` is the authoritative live API contract. The MCP client endpoint is `/mcp` after installing the `.[mcp]` extra.
