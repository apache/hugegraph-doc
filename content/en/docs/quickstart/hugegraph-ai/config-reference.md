---
title: "Configuration Reference"
linkTitle: "Configuration Reference"
weight: 4
---

HugeGraph-LLM reads runtime configuration from `.env` and prompts from `config_prompt.yaml`. These files have different path-resolution rules; the prompt file is not part of `.env`.

The `.env` path is resolved in this order:

1. `HUGEGRAPH_LLM_ENV_PATH`, if that environment variable is set. A leading `~` is expanded.
2. `hugegraph-llm/.env`, when the package runs from a source checkout.
3. `.env` in the current working directory, for an installed package.

The path is selected when the configuration module is imported. Set `HUGEGRAPH_LLM_ENV_PATH` before starting Python, not inside the `.env` file that will be loaded. Relative overrides are resolved against the process working directory.

The prompt YAML path is resolved in this order:

1. `HUGEGRAPH_LLM_PROMPT_CONFIG_PATH` from the process environment, expanding a leading `~`.
2. `hugegraph-llm/src/hugegraph_llm/resources/demo/config_prompt.yaml` when running from source.
3. `${XDG_CONFIG_HOME:-~/.config}/hugegraph-llm/config_prompt.yaml` for an installed package.

Set path overrides before starting the process. Relative paths use its working directory. The source Docker image points `PYTHONPATH` at the source tree, so its default prompt path remains under `hugegraph-llm/src/hugegraph_llm/resources/demo/`.

Create or update files from configuration-class defaults with:

```bash
cd hugegraph-ai/hugegraph-llm
python -m hugegraph_llm.config.generate --update
```

`--update` is enabled by default, so running without arguments has the same effect. On first configuration-module import, missing `.env` and prompt YAML files are created from defaults. The generator asks interactively before overwriting existing files. It handles HugeGraph, administrator, LLM, index, and prompt settings without overwriting existing files silently.

`.env` contains keys and passwords. Do not commit it to version control.

## Basic Options

| Setting | Default | Description |
|---|---|---|
| `LANGUAGE` | `EN` | Prompt language: `EN` or `CN` |
| `CHAT_LLM_TYPE` | `openai` | Answer model: `openai`, `litellm`, or `ollama/local` |
| `EXTRACT_LLM_TYPE` | `openai` | Information extraction model; same choices as above |
| `TEXT2GQL_LLM_TYPE` | `openai` | Text2Gremlin model; same choices as above |
| `EMBEDDING_TYPE` | `openai` | Embedding model; same choices as above, or empty |
| `RERANKER_TYPE` | empty | `cohere` or `siliconflow` |
| `KEYWORD_EXTRACT_TYPE` | `llm` | `llm`, `textrank`, or `hybrid` |
| `WINDOW_SIZE` | `3` | TextRank window size, from 1 to 10 |
| `HYBRID_LLM_WEIGHTS` | `0.5` | Weight of LLM results in hybrid mode, from 0 to 1 |
| `EXTRACT_USE_CHAT` | `true` | Extraction reuses the Chat connection by default. If unset, configuring any extraction-specific connection option makes it `false`. |
| `TEXT2GQL_USE_CHAT` | `true` | Text2GQL reuses the Chat connection by default. If unset, configuring any Text2GQL-specific connection option makes it `false`. |
{.fields meta="default"}

## OpenAI-Compatible APIs

Chat, extraction, and Text2Gremlin can use different endpoints, keys, and models.

| Purpose | API base | Key | Model | Default maximum tokens |
|---|---|---|---|---|
| Answer | `OPENAI_CHAT_API_BASE` | `OPENAI_CHAT_API_KEY` | `OPENAI_CHAT_LANGUAGE_MODEL` | `OPENAI_CHAT_TOKENS=8192` |
| Extraction | `OPENAI_EXTRACT_API_BASE` | `OPENAI_EXTRACT_API_KEY` | `OPENAI_EXTRACT_LANGUAGE_MODEL` | `OPENAI_EXTRACT_TOKENS=256` |
| Text2Gremlin | `OPENAI_TEXT2GQL_API_BASE` | `OPENAI_TEXT2GQL_API_KEY` | `OPENAI_TEXT2GQL_LANGUAGE_MODEL` | `OPENAI_TEXT2GQL_TOKENS=4096` |
| Embedding | `OPENAI_EMBEDDING_API_BASE` | `OPENAI_EMBEDDING_API_KEY` | `OPENAI_EMBEDDING_MODEL` | Not applicable |
{.wide .expand}

The default API base is `https://api.openai.com/v1`. The default language model for all three tasks is `gpt-4.1-mini`, and the default embedding model is `text-embedding-3-small`.

`OPENAI_BASE_URL` and `OPENAI_API_KEY` provide general fallback values. Embeddings also support `OPENAI_EMBEDDING_BASE_URL` and `OPENAI_EMBEDDING_API_KEY` as fallback values.

## LiteLLM

| Purpose | API base | Key | Model | Default maximum tokens |
|---|---|---|---|---|
| Answer | `LITELLM_CHAT_API_BASE` | `LITELLM_CHAT_API_KEY` | `LITELLM_CHAT_LANGUAGE_MODEL` | `LITELLM_CHAT_TOKENS=8192` |
| Extraction | `LITELLM_EXTRACT_API_BASE` | `LITELLM_EXTRACT_API_KEY` | `LITELLM_EXTRACT_LANGUAGE_MODEL` | `LITELLM_EXTRACT_TOKENS=256` |
| Text2Gremlin | `LITELLM_TEXT2GQL_API_BASE` | `LITELLM_TEXT2GQL_API_KEY` | `LITELLM_TEXT2GQL_LANGUAGE_MODEL` | `LITELLM_TEXT2GQL_TOKENS=4096` |
| Embedding | `LITELLM_EMBEDDING_API_BASE` | `LITELLM_EMBEDDING_API_KEY` | `LITELLM_EMBEDDING_MODEL` | Not applicable |
{.wide .expand}

The default language model is `openai/gpt-4.1-mini`, and the default embedding model is `openai/text-embedding-3-small`. Model names generally use the `provider/model` form; supported values depend on the LiteLLM service.

## Ollama

| Purpose | Host | Port | Model |
|---|---|---|---|
| Answer | `OLLAMA_CHAT_HOST` | `OLLAMA_CHAT_PORT` | `OLLAMA_CHAT_LANGUAGE_MODEL` |
| Extraction | `OLLAMA_EXTRACT_HOST` | `OLLAMA_EXTRACT_PORT` | `OLLAMA_EXTRACT_LANGUAGE_MODEL` |
| Text2Gremlin | `OLLAMA_TEXT2GQL_HOST` | `OLLAMA_TEXT2GQL_PORT` | `OLLAMA_TEXT2GQL_LANGUAGE_MODEL` |
| Embedding | `OLLAMA_EMBEDDING_HOST` | `OLLAMA_EMBEDDING_PORT` | `OLLAMA_EMBEDDING_MODEL` |
{.wide .expand}

The default host is `127.0.0.1` and the default port is `11434`. Model names have no defaults; pull the required models in Ollama before use.

## Reranking

| Setting | Default | Description |
|---|---|---|
| `COHERE_BASE_URL` | `https://api.cohere.com/v1/rerank` | Cohere rerank endpoint; `CO_API_URL` is a fallback |
| `RERANKER_API_KEY` | empty | Cohere or SiliconFlow key |
| `RERANKER_MODEL` | empty | Model name supported by the service |
{.fields meta="default"}

## HugeGraph Connection and Retrieval Limits

| Setting | Default | Description |
|---|---|---|
| `GRAPH_URL` | `127.0.0.1:8080` | HugeGraph address; it is not split into IP and port |
| `GRAPH_NAME` | `hugegraph` | Graph name |
| `GRAPH_USER` | `admin` | User name |
| `GRAPH_PWD` | `xxx` | Password |
| `GRAPH_SPACE` | empty | GraphSpace name |
| `LIMIT_PROPERTY` | `False` | Whether to limit returned properties; read as a string by the configuration class |
| `MAX_GRAPH_PATH` | `10` | Maximum graph path length |
| `MAX_GRAPH_ITEMS` | `30` | Maximum number of graph retrieval items |
| `EDGE_LIMIT_PRE_LABEL` | `8` | Result limit for each edge label |
| `MAX_ELEMENT_ID_LENGTH` | `256` | Exclusive UTF-8 byte-length limit for extracted element IDs; `valid()` filters IDs equal to or longer than this value. |
| `VECTOR_DIS_THRESHOLD` | `0.9` | Results beyond this vector-distance threshold are ignored |
| `TOPK_PER_KEYWORD` | `1` | Candidates per keyword |
| `TOPK_RETURN_RESULTS` | `20` | Results returned after reranking |
{.fields meta="default"}

## Vector Index Backend

| Setting | Default | Description |
|---|---|---|
| `CUR_VECTOR_INDEX` | `Faiss` | Active vector store: `Faiss`, `Milvus`, or `Qdrant` |
| `QDRANT_HOST` | empty | |
| `QDRANT_PORT` | `6333` | |
| `QDRANT_API_KEY` | empty | |
| `MILVUS_HOST` | empty | |
| `MILVUS_PORT` | `19530` | |
| `MILVUS_USER` | empty | |
| `MILVUS_PASSWORD` | empty | |
{.fields meta="default"}

FAISS is local and needs no extra dependency. Selecting `Milvus` or `Qdrant` without the optional dependencies raises an error that names the missing package, so install them first:

```bash
cd hugegraph-ai
uv sync --package hugegraph-llm --extra vectordb
```

The same choice is available in the `5. Set up the vector engine.` panel of the Web UI, which also persists the connection settings for the selected engine.

## Login and Log API

| Setting | Default | Description |
|---|---|---|
| `ENABLE_LOGIN` | `False` | Whether to require a Bearer token; read as a string by the configuration class |
| `USER_TOKEN` | `4321` | Token for the Web UI and regular APIs |
| `ADMIN_TOKEN` | `xxxx` | Administrator token used by `/logs` |
| `HUGEGRAPH_LLM_ENABLE_THIN_WRITES` | `false` | Enables Thin API writes only when `true`; all other values disable them. Also requires `ENABLE_LOGIN=True`. |
{.fields meta="default"}

`/logs` returns 403 when `ADMIN_TOKEN` is empty or still set to `xxxx`.

> [!WARNING]
> In production, set `ENABLE_LOGIN=True`, replace `USER_TOKEN` and `ADMIN_TOKEN`, and enforce a source IP allowlist at the firewall or network entry point. This protects only HugeGraph-LLM. Separately enable [Server authentication and authorization](/docs/config/config-authentication/), retain Server audit logs (normally `audit-*.log`), and grant `GRAPH_USER` minimum required permissions. The two services use different credentials.

## Minimal OpenAI Configuration

```properties
LANGUAGE=EN
CHAT_LLM_TYPE=openai
EXTRACT_LLM_TYPE=openai
TEXT2GQL_LLM_TYPE=openai
EMBEDDING_TYPE=openai

OPENAI_API_KEY=your-api-key
OPENAI_BASE_URL=https://api.openai.com/v1
OPENAI_CHAT_LANGUAGE_MODEL=gpt-4.1-mini
OPENAI_EXTRACT_LANGUAGE_MODEL=gpt-4.1-mini
OPENAI_TEXT2GQL_LANGUAGE_MODEL=gpt-4.1-mini
OPENAI_EMBEDDING_MODEL=text-embedding-3-small

GRAPH_URL=127.0.0.1:8080
GRAPH_NAME=hugegraph
GRAPH_USER=admin
GRAPH_PWD=your-password
```

## Configuration Loading

Configuration precedence, from highest to lowest, is: explicit constructor values > saved application configuration (`settings.yaml`) > process
environment variables > `.env` > configuration-class defaults. A higher-priority target address does not silently inherit lower-priority credentials.
Model connections saved through the Web UI or API are written to `settings.yaml` without changing the deployment `.env`. Restart after manually editing
`.env` or `settings.yaml`; prompt YAML is read at service startup or page load.

Keys are matched case-insensitively.

Configuration definitions are in:

- `hugegraph-llm/src/hugegraph_llm/config/llm_config.py`
- `hugegraph-llm/src/hugegraph_llm/config/hugegraph_config.py`
- `hugegraph-llm/src/hugegraph_llm/config/index_config.py`
- `hugegraph-llm/src/hugegraph_llm/config/admin_config.py`
- `hugegraph-llm/src/hugegraph_llm/config/prompt_config.py`
- `hugegraph-llm/src/hugegraph_llm/config/models/base_config.py` for the loading and file-sync behaviour
