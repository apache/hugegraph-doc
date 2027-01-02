---
title: "HugeGraph-AI"
linkTitle: "HugeGraph-AI"
weight: 3
---

`hugegraph-ai` provides Python clients for HugeGraph, graph machine learning tools, and LLM tools for knowledge graph construction and GraphRAG applications.

[Apache License 2.0](https://www.apache.org/licenses/LICENSE-2.0.html) · [Ask DeepWiki](https://deepwiki.com/apache/hugegraph-ai)

## Modules

- [hugegraph-llm-sdk](./hugegraph-llm-sdk.md): standalone Python SDK for schema design, validation, and reviewed property-graph extraction.
- [hugegraph-mcp](./hugegraph-mcp.md): graph queries, schema tools, and controlled writes for AI clients through MCP.
- [hugegraph-llm](./hugegraph-llm.md): knowledge graph construction, GraphRAG, and natural-language graph queries.
- [hugegraph-ml](./hugegraph-ml.md): reads graph data from HugeGraph and runs graph learning models.
- [hugegraph-python-client](/docs/clients/client/hugegraph-client-python/): a Python SDK for managing schemas and graph data and running Gremlin queries.
- [vermeer-python-client](./vermeer-python-client.md): a Python SDK for the Vermeer graph computing service.

The repository uses a `uv` workspace whose members are `hugegraph-llm-sdk`, `hugegraph-llm`, and `hugegraph-python-client`. `vermeer-python-client` is an editable path dependency; `hugegraph-ml` is installed separately. Neither is a workspace member. The current repository version is `1.8.0`. The client source directory is named `hugegraph-python-client`, but its distribution name is `hugegraph-python`.

## Requirements

- HugeGraph-AI root workspace: Python >= 3.12 (Python 3.12–3.14 supported)
- HugeGraph-LLM & HugeGraph-LLM-SDK: Python >= 3.12 (Python 3.12–3.14 supported)
- HugeGraph-ML: Python >= 3.12
- PyPI `hugegraph-python` 1.5.0: Python 3.9 or later; current repository source uses Python >= 3.12 with the workspace
- Vermeer Python client: current source and package metadata require Python >= 3.12; see the [client guide](/docs/quickstart/hugegraph-ai/vermeer-python-client/)
- `uv` 0.7 or later
- HugeGraph Server 1.5.0 or later; the current workspace client rejects detectable older versions

## Optional Dependency Groups

The root project defines the following extras. [Install HugeGraph-ML separately](#install-ml-dependencies) from `hugegraph-ml/`.

| Extra | Installs |
|---|---|
| `llm` | `hugegraph-llm` |
| `vectordb` | `hugegraph-llm[vectordb]` |
| `python-client` | `hugegraph-python` (source directory `hugegraph-python-client`) |
| `vermeer` | `vermeer-python-client` |
| `dev` | `pytest`, `pytest-cov`, `coverage[toml]`, `ruff`, `ty`, `pre-commit` |
| `nk-llm` | `hugegraph-llm`, `hugegraph-python`, and `nuitka` for the compiled image |
| `all` | `hugegraph-python`, `hugegraph-llm`, and `vermeer-python-client` |

`hugegraph-llm` itself declares a `vectordb` extra that adds `pymilvus` and `qdrant-client`.

## Deploy with Docker Compose

The repository includes a Compose file that starts both HugeGraph Server and the RAG service:

```bash
git clone https://github.com/apache/hugegraph-ai.git
cd hugegraph-ai
cp docker/env.template docker/.env
# Edit docker/.env and set PROJECT_PATH to the absolute path of this repository
touch hugegraph-llm/.env
# Set GRAPH_URL=server:8080 in hugegraph-llm/.env and supply matching Server credentials
cd docker
docker compose -f docker-compose-network.yml up -d
```

Default addresses:

- HugeGraph Server: `http://localhost:8080`
- RAG service and Web UI: `http://localhost:8001`

## Start the RAG Service from Source

```bash
git clone https://github.com/apache/hugegraph-ai.git
cd hugegraph-ai
uv sync --extra llm
source .venv/bin/activate
cd hugegraph-llm
python -m hugegraph_llm.demo.rag_demo.app
```

`uv sync` creates `.venv` at the repository root. Installing from the root resolves workspace members and path dependencies together. The repository does not track `uv.lock`; `uv sync` resolves the declarations and version constraints in `pyproject.toml`.

## Install ML Dependencies

Use Python 3.12 or later and install from `hugegraph-ml/` in a separate virtual environment:

```bash
cd hugegraph-ai/hugegraph-ml
uv venv --python 3.12 .venv
source .venv/bin/activate
uv pip install -e .
cd src
```

Example scripts are under `hugegraph-ml/src/hugegraph_ml/examples/`.

## Next Steps

- [HugeGraph-LLM SDK](./hugegraph-llm-sdk.md)
- [HugeGraph-MCP](./hugegraph-mcp.md)
- [HugeGraph-LLM](./hugegraph-llm.md)
- [HugeGraph-LLM workflow](./quick_start.md)
- [Configuration reference](./config-reference.md)
- [REST API](./rest-api.md)
- [HugeGraph-ML](./hugegraph-ml.md)
- [Python client](/docs/clients/client/hugegraph-client-python/)
- [Vermeer Python Client](./vermeer-python-client.md)
