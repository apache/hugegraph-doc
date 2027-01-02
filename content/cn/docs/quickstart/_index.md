---
title: "快速上手"
linkTitle: "快速上手"
weight: 3
no_list: true
description: "3 分钟用 Docker 或 Helm All-in-One 启动 HugeGraph（含示例图或全组件栈）、执行首个 Gremlin / Cypher 查询，并选择下一步组件。"
---

有 **Kubernetes** 时，优先用 **Helm 单机 All-in-One** 一次启动全栈；无 K8s 时，用 **Docker Compose / Docker** 在本地 **3 分钟**跑通 Apache HugeGraph。

```text
  1. 启动 Server (预置示例图)  ──►  2. 探活确认服务就绪  ──►  3. 执行 Gremlin / Cypher 查询
```

## 1. 启动 HugeGraph

本地无 Kubernetes 时，优先用 **Docker Compose（Server + Hubble）** 开箱即带可视化界面：

```bash {tab="Docker Compose（Server + Hubble）"}
# 启动 Server (8080) + Hubble 可视化工作台 (http://127.0.0.1:8088)
# 注：当前官方 Compose 暂未内置 Vermeer；如需同时体验 Vermeer，见下方 Helm All-in-One
curl -fsSLO https://raw.githubusercontent.com/apache/hugegraph/master/docker/docker-compose.yml
mkdir -p conf/hubble
curl -fsSL https://raw.githubusercontent.com/apache/hugegraph/master/docker/conf/hubble/standalone.properties -o conf/hubble/standalone.properties
sed 's/"8080:8080"/"127.0.0.1:8080:8080"/' docker-compose.yml > docker-compose.local.yml
docker compose -f docker-compose.local.yml up -d --wait
```
```bash {tab="Docker 单机（仅 Server）"}
# 无可视化界面；此示例使用当前镜像
docker run -d --name hugegraph-server \
  -p 127.0.0.1:8080:8080 \
  -e PRELOAD=true \
  hugegraph/hugegraph:latest
```

> 本地 Compose 副本将 Server 端口绑定到本机；更改端口绑定前请检查网络暴露范围。
>
> 更多 HStore 多节点拓扑与鉴权配置见 [Docker Compose 指南](/cn/docs/guides/hugegraph-docker-cluster/)。

### 可选：Helm 最小全功能 All-in-One（K8s）

有 Kubernetes 环境时，一条命令即可拉起 **1 PD + 1 Store + 1 Server + Hubble + Vermeer** 完整体验栈：

```bash
CHART=oci://ghcr.io/hugegraph/hugegraph-helm
helm pull "$CHART" --devel --untar
helm install hugegraph ./hugegraph-helm -n hugegraph \
  -f ./hugegraph-helm/values-single.yaml \
  --set vermeer.enabled=true \
  --create-namespace --wait --timeout 10m
```

如需切换为 **3+3+3 完整分布式集群**，将 `-f ./hugegraph-helm/values-single.yaml` 替换为 `-f ./hugegraph-helm/values-cluster.yaml`（亦可按需调整副本数为 1+3+3 等拓扑，或叠加 `-f ./hugegraph-helm/values-rag.yaml` 启用 GraphRAG）。完整参数与 SeaTunnel / `values-strict.yaml` 安全模式详见 [Kubernetes / Helm 部署](/cn/docs/quickstart/hugegraph/hugegraph-helm/)。

## 2. 等待并探活

以下探活和查询示例适用于当前主线的 Docker 部署。Helm 部署请先运行 `kubectl -n hugegraph port-forward svc/hugegraph-server 8080:8080`。Helm 默认启用鉴权，请按 [Helm 指南](/cn/docs/quickstart/hugegraph/hugegraph-helm/) 获取管理员密码，并在需要鉴权的请求中添加 `-u admin:<password>`。以下示例适用于当前主线；1.7.0 请参考 {{< version-doc-link version="1.7" path="docs/" label="1.7 文档" />}}。

约 15–30 秒后检查服务端版本接口：

```bash
curl -fsS http://127.0.0.1:8080/versions
```

看到 JSON 版本信息即表示 Server 已就绪。

## 3. 执行你的第一个图查询

启用鉴权时，请提供相应的授权请求头，参见[鉴权指南](/cn/docs/config/config-authentication/)。

```bash {tab="Cypher"}
curl -fsS -X POST http://127.0.0.1:8080/graphspaces/DEFAULT/graphs/hugegraph/cypher \
  -H "Content-Type: application/json" \
  -d '{"cypher":"MATCH (n) RETURN n LIMIT 5"}'
```
```bash {tab="Gremlin"}
curl -fsS -X POST http://127.0.0.1:8080/gremlin \
  -H "Content-Type: application/json" \
  -d '{"gremlin":"g.V().limit(5).valueMap(true)","aliases":{"graph":"DEFAULT-hugegraph","g":"__g_DEFAULT-hugegraph"}}'
```

## 下一步按场景选择

- [首个图查询示例](/cn/docs/language/hugegraph-example/) — 从零建模 Schema、写入人物关系图谱并对比 Gremlin 3.8 / Cypher
- [HugeGraph-Hubble](/cn/docs/quickstart/toolchain/hugegraph-hubble/) — 打开 Web 可视化工作台管理图与执行 Text2GQL
- [Kubernetes / Helm 部署](/cn/docs/quickstart/hugegraph/hugegraph-helm/) — 生产级分布式集群（Server + PD + Store + Hubble）
- [图计算（Vermeer / Computer）](/cn/docs/quickstart/computing/) — 运行 PageRank、社区发现与环检测等 OLAP 算法
- [HugeGraph-AI（GraphRAG / Ontogeny / MCP）](/cn/docs/quickstart/hugegraph-ai/) — 构建知识图谱问答、本体平台与 Agent 工具
- [SeaTunnel / Loader 数据导入](/cn/docs/quickstart/toolchain/import/) — 批量导入或通过 SeaTunnel 3.0+ 做跨库图迁移
{.cards}

> 清理测试容器：`docker rm -f hugegraph-server`
