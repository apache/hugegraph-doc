---
title: "配置参考"
linkTitle: "配置参考"
weight: 4
---

HugeGraph-LLM 从 `.env` 读取运行配置，提示词单独保存在 `config_prompt.yaml`。两者使用不同的路径解析规则；不要把提示词文件当作 `.env` 的一部分。

`.env` 路径按以下顺序解析：

1. 若设置了环境变量 `HUGEGRAPH_LLM_ENV_PATH`，则使用该路径，开头的 `~` 会被展开。
2. 从源码运行时，使用 `hugegraph-llm/.env`。
3. 以已安装的包运行时，使用当前工作目录下的 `.env`。

该路径在导入配置模块时确定。设置 `HUGEGRAPH_LLM_ENV_PATH` 时，需在启动 Python 进程前设置；不能只把它写进将要读取的 `.env` 文件。覆盖路径使用相对路径时，以进程当前工作目录为基准。

提示词 YAML 路径按以下顺序解析：

1. 若进程环境中设置了 `HUGEGRAPH_LLM_PROMPT_CONFIG_PATH`，使用该路径，并展开开头的 `~`。
2. 从源码运行时，使用 `hugegraph-llm/src/hugegraph_llm/resources/demo/config_prompt.yaml`。
3. 以已安装的包运行时，使用 `${XDG_CONFIG_HOME:-~/.config}/hugegraph-llm/config_prompt.yaml`。

覆盖路径的环境变量也要在进程启动前设置。相对路径以进程当前工作目录为基准。源码 Docker 镜像通过 `PYTHONPATH` 指向源码目录，因此默认提示词路径仍位于 `hugegraph-llm/src/hugegraph_llm/resources/demo/`。

运行以下命令可按配置类的默认值创建或更新文件：

```bash
cd hugegraph-ai/hugegraph-llm
python -m hugegraph_llm.config.generate --update
```

`--update` 默认开启，因此不带参数运行效果相同。配置模块首次导入时会为缺失的 `.env` 和提示词 YAML 按默认值创建文件；文件已存在时，生成器会交互询问是否覆盖。该命令会处理 HugeGraph、管理员、LLM、索引配置及提示词 YAML，不会在无确认的情况下覆盖已有文件。

`.env` 包含密钥和密码，不要提交到版本库。

## 基础选项

| 配置项 | 默认值 | 说明 |
|---|---|---|
| `LANGUAGE` | `EN` | 提示词语言，可选 `EN`、`CN` |
| `CHAT_LLM_TYPE` | `openai` | 回答模型，可选 `openai`、`litellm`、`ollama/local` |
| `EXTRACT_LLM_TYPE` | `openai` | 信息抽取模型，取值同上 |
| `TEXT2GQL_LLM_TYPE` | `openai` | Text2Gremlin 模型，取值同上 |
| `EMBEDDING_TYPE` | `openai` | 嵌入模型，取值同上，也可以留空 |
| `RERANKER_TYPE` | 空 | 可选 `cohere`、`siliconflow` |
| `KEYWORD_EXTRACT_TYPE` | `llm` | 可选 `llm`、`textrank`、`hybrid` |
| `WINDOW_SIZE` | `3` | TextRank 滑窗，范围 1 到 10 |
| `HYBRID_LLM_WEIGHTS` | `0.5` | hybrid 模式中 LLM 结果的权重，范围 0 到 1 |
| `EXTRACT_USE_CHAT` | `true` | 信息抽取默认复用 Chat 连接。未显式设置时，配置任一抽取专用连接项即视为 `false` |
| `TEXT2GQL_USE_CHAT` | `true` | Text2GQL 默认复用 Chat 连接。未显式设置时，配置任一 Text2GQL 专用连接项即视为 `false` |
{.fields meta="default"}

## OpenAI 兼容接口

聊天、抽取和 Text2Gremlin 可以使用不同端点、密钥和模型。

| 用途 | API 地址 | 密钥 | 模型 | 最大 token 默认值 |
|---|---|---|---|---|
| 回答 | `OPENAI_CHAT_API_BASE` | `OPENAI_CHAT_API_KEY` | `OPENAI_CHAT_LANGUAGE_MODEL` | `OPENAI_CHAT_TOKENS=8192` |
| 抽取 | `OPENAI_EXTRACT_API_BASE` | `OPENAI_EXTRACT_API_KEY` | `OPENAI_EXTRACT_LANGUAGE_MODEL` | `OPENAI_EXTRACT_TOKENS=256` |
| Text2Gremlin | `OPENAI_TEXT2GQL_API_BASE` | `OPENAI_TEXT2GQL_API_KEY` | `OPENAI_TEXT2GQL_LANGUAGE_MODEL` | `OPENAI_TEXT2GQL_TOKENS=4096` |
| 嵌入 | `OPENAI_EMBEDDING_API_BASE` | `OPENAI_EMBEDDING_API_KEY` | `OPENAI_EMBEDDING_MODEL` | 不适用 |
{.wide .expand}

API 地址默认是 `https://api.openai.com/v1`；三个语言模型默认是 `gpt-4.1-mini`，嵌入模型默认是 `text-embedding-3-small`。

`OPENAI_BASE_URL` 和 `OPENAI_API_KEY` 可作为通用回退值。嵌入模型另有 `OPENAI_EMBEDDING_BASE_URL` 和 `OPENAI_EMBEDDING_API_KEY` 回退值。

## LiteLLM

| 用途 | API 地址 | 密钥 | 模型 | 最大 token 默认值 |
|---|---|---|---|---|
| 回答 | `LITELLM_CHAT_API_BASE` | `LITELLM_CHAT_API_KEY` | `LITELLM_CHAT_LANGUAGE_MODEL` | `LITELLM_CHAT_TOKENS=8192` |
| 抽取 | `LITELLM_EXTRACT_API_BASE` | `LITELLM_EXTRACT_API_KEY` | `LITELLM_EXTRACT_LANGUAGE_MODEL` | `LITELLM_EXTRACT_TOKENS=256` |
| Text2Gremlin | `LITELLM_TEXT2GQL_API_BASE` | `LITELLM_TEXT2GQL_API_KEY` | `LITELLM_TEXT2GQL_LANGUAGE_MODEL` | `LITELLM_TEXT2GQL_TOKENS=4096` |
| 嵌入 | `LITELLM_EMBEDDING_API_BASE` | `LITELLM_EMBEDDING_API_KEY` | `LITELLM_EMBEDDING_MODEL` | 不适用 |
{.wide .expand}

三个语言模型默认是 `openai/gpt-4.1-mini`，嵌入模型默认是 `openai/text-embedding-3-small`。模型名通常使用 `供应商/模型` 格式，具体取值由 LiteLLM 服务决定。

## Ollama

| 用途 | 主机 | 端口 | 模型 |
|---|---|---|---|
| 回答 | `OLLAMA_CHAT_HOST` | `OLLAMA_CHAT_PORT` | `OLLAMA_CHAT_LANGUAGE_MODEL` |
| 抽取 | `OLLAMA_EXTRACT_HOST` | `OLLAMA_EXTRACT_PORT` | `OLLAMA_EXTRACT_LANGUAGE_MODEL` |
| Text2Gremlin | `OLLAMA_TEXT2GQL_HOST` | `OLLAMA_TEXT2GQL_PORT` | `OLLAMA_TEXT2GQL_LANGUAGE_MODEL` |
| 嵌入 | `OLLAMA_EMBEDDING_HOST` | `OLLAMA_EMBEDDING_PORT` | `OLLAMA_EMBEDDING_MODEL` |
{.wide .expand}

主机默认是 `127.0.0.1`，端口默认是 `11434`，模型名没有默认值。使用前先在 Ollama 中拉取对应模型。

## 重排序

| 配置项 | 默认值 | 说明 |
|---|---|---|
| `COHERE_BASE_URL` | `https://api.cohere.com/v1/rerank` | Cohere rerank 接口；`CO_API_URL` 可作为回退值 |
| `RERANKER_API_KEY` | 空 | Cohere 或 SiliconFlow 密钥 |
| `RERANKER_MODEL` | 空 | 服务端支持的模型名 |
{.fields meta="default"}

## HugeGraph 连接与召回限制

| 配置项 | 默认值 | 说明 |
|---|---|---|
| `GRAPH_URL` | `127.0.0.1:8080` | HugeGraph 地址，不拆分为 IP 和端口 |
| `GRAPH_NAME` | `hugegraph` | 图名 |
| `GRAPH_USER` | `admin` | 用户名 |
| `GRAPH_PWD` | `xxx` | 密码 |
| `GRAPH_SPACE` | 空 | GraphSpace 名称 |
| `LIMIT_PROPERTY` | `False` | 是否限制返回属性；配置类按字符串读取 |
| `MAX_GRAPH_PATH` | `10` | 最大图路径长度 |
| `MAX_GRAPH_ITEMS` | `30` | 图召回的最大项目数 |
| `EDGE_LIMIT_PRE_LABEL` | `8` | 每个边标签的返回上限 |
| `MAX_ELEMENT_ID_LENGTH` | `256` | 信息抽取元素 ID 的 UTF-8 字节长度上限（**不含边界值**）：必须严格小于该值，等于或超过的元素会被 `valid()` 过滤 |
| `VECTOR_DIS_THRESHOLD` | `0.9` | 向量距离阈值；超过阈值的结果会被忽略 |
| `TOPK_PER_KEYWORD` | `1` | 每个关键词的候选数 |
| `TOPK_RETURN_RESULTS` | `20` | 重排序后返回的结果数 |
{.fields meta="default"}

## 向量索引后端

| 配置项 | 默认值 | 说明 |
|---|---|---|
| `CUR_VECTOR_INDEX` | `Faiss` | 当前使用的向量库：`Faiss`、`Milvus` 或 `Qdrant` |
| `QDRANT_HOST` | 空 | |
| `QDRANT_PORT` | `6333` | |
| `QDRANT_API_KEY` | 空 | |
| `MILVUS_HOST` | 空 | |
| `MILVUS_PORT` | `19530` | |
| `MILVUS_USER` | 空 | |
| `MILVUS_PASSWORD` | 空 | |
{.fields meta="default"}

FAISS 在本地运行，无需额外依赖。未安装可选依赖就选择 `Milvus` 或 `Qdrant` 时，会报错并指出缺少的包，因此需要先安装：

```bash
cd hugegraph-ai
uv sync --package hugegraph-llm --extra vectordb
```

Web 页面的 `5. Set up the vector engine.` 面板提供同样的选择，并会保存所选引擎的连接配置。

## 登录与日志接口

| 配置项 | 默认值 | 说明 |
|---|---|---|
| `ENABLE_LOGIN` | `False` | 是否要求 Bearer token；配置类按字符串读取 |
| `USER_TOKEN` | `4321` | Web 页面和普通 API 的 token |
| `ADMIN_TOKEN` | `xxxx` | `/logs` 使用的管理员 token |
| `HUGEGRAPH_LLM_ENABLE_THIN_WRITES` | `false` | 是否允许 Thin API 写入；仅 `true` 开启（其他值均视为关闭），且需同时启用 `ENABLE_LOGIN=True` |
{.fields meta="default"}

`ADMIN_TOKEN` 为空或仍为 `xxxx` 时，`/logs` 会直接返回 403。

> [!WARNING]
> 生产环境必须设置 `ENABLE_LOGIN=True`，替换 `USER_TOKEN` 和 `ADMIN_TOKEN`，并通过防火墙或网络入口设置来源 IP 白名单。这只保护 HugeGraph-LLM；HugeGraph Server 还必须单独开启认证与授权（见[认证与授权说明](/cn/docs/config/config-authentication/)）并保留 Server 审计日志（标准日志文件为 `audit-*.log`），为 `GRAPH_USER` 设置最小必要权限。两端使用不同的认证凭据。

## 最小 OpenAI 配置

```properties
LANGUAGE=CN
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

## 配置加载

配置优先级为：构造函数显式传入的值 > 已保存的应用配置（`settings.yaml`）> 进程环境变量 > `.env` > 配置类默认值。高优先级的目标地址不会静默继承低优先级的凭据。网页/API 保存的模型连接写入 `settings.yaml`，不改写部署 `.env` 文件；手工改动 `.env` 或 `settings.yaml` 后应重启服务，提示词 YAML 会在服务启动或页面加载时读取。

键名匹配不区分大小写。

配置定义位于：

- `hugegraph-llm/src/hugegraph_llm/config/llm_config.py`
- `hugegraph-llm/src/hugegraph_llm/config/hugegraph_config.py`
- `hugegraph-llm/src/hugegraph_llm/config/index_config.py`
- `hugegraph-llm/src/hugegraph_llm/config/admin_config.py`
- `hugegraph-llm/src/hugegraph_llm/config/prompt_config.py`
- `hugegraph-llm/src/hugegraph_llm/config/models/base_config.py`：加载与文件同步逻辑
