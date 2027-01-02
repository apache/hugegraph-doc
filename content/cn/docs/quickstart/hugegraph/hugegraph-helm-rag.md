---
title: "使用 Helm 部署 GraphRAG"
linkTitle: "GraphRAG 部署"
weight: 7
description: "通过统一的 HugeGraph Helm Chart（values-rag.yaml）一键部署 HugeGraph-LLM GraphRAG 服务，含配置优先级、持久化与安全边界。"
---

统一的 HugeGraph Helm Chart（`helm/hugegraph`）支持在单机或分布式部署中启用 **GraphRAG** 服务（单副本运行，配套独立 PVC 保存资源与用户配置）。

> [!IMPORTANT]
> 请使用基于 **Apache HugeGraph AI 1.8.0 及以上版本**构建的 RAG 镜像。早期镜像未实现此 Chart 所需的外部配置契约；原 `hugegraph-ai` 仓库中的独立 `docker/charts/hg-llm` Chart 已退役。

![GraphRAG 连接 Server 与外部 LLM，PVC 中保存的设置优先于环境变量和挂载的 .env 文件](/images/docs/diagrams/helm-rag-overview.png)

## 启动与访问

以下命令在 `apache/hugegraph` 仓库根目录执行。默认 RAG 资源 PVC 请求 `10Gi`（独立于 PD/Store 存储）。

```bash {tab="首次安装 · 分布式 + GraphRAG"}
helm install hugegraph ./helm/hugegraph \
  -n hugegraph --create-namespace \
  -f helm/hugegraph/values-cluster.yaml \
  -f helm/hugegraph/values-rag.yaml \
  --wait --timeout 15m

kubectl -n hugegraph port-forward svc/hugegraph-rag 8001:8001
```
```bash {tab="首次安装 · 单机 + GraphRAG"}
helm install hugegraph ./helm/hugegraph \
  -n hugegraph --create-namespace \
  -f helm/hugegraph/values-single.yaml \
  -f helm/hugegraph/values-rag.yaml \
  --wait --timeout 15m

kubectl -n hugegraph port-forward svc/hugegraph-rag 8001:8001
```
```bash {tab="已有 release 增量启用"}
# 升级前检查 helm get values hugegraph -n hugegraph -a 与 RAG 覆盖项
# 使用 --reuse-values 保留现有集群参数
helm upgrade hugegraph ./helm/hugegraph \
  -n hugegraph --reuse-values \
  -f helm/hugegraph/values-rag.yaml \
  --wait --timeout 15m

kubectl -n hugegraph port-forward svc/hugegraph-rag 8001:8001
```

打开 `http://127.0.0.1:8001/`。唯一必需的 RAG 开关是 `rag.enabled: true`（由 `values-rag.yaml` 提供），Chart 会自动推导同一 release 的 Server HTTP 地址、GraphSpace、管理员身份与密码 Secret；默认图名为 `hugegraph`（可通过 `rag.hugegraph.graphName` 覆盖）。

> [!WARNING]
> Service 默认为 `ClusterIP`。若需对外暴露，请置于带鉴权的反向代理之后——应用自带登录不会保护所有 HTTP 路由。

## 配置模型与连接所有权

打开 Web UI 后，可在配置面板选择 OpenAI 兼容或 Ollama 服务并填入地址、模型与 API Key，点击 **Save configuration** 保存，再点击 **Test saved connection** 验证连通性。保存的凭据不会回显；变更模型服务地址时需重新提供新 Key 或显式清除旧 Key。

配置优先级如下（高优先级覆盖低优先级）：

```text
已保存 settings.yaml  >  进程环境变量 / Secret  >  挂载 .env  >  应用默认值
```

- `settings.yaml` 位于可写 RAG PVC（默认 `/var/lib/hugegraph-rag`），启动过程**不会**自动修改 `.env`、`settings.yaml` 或提示词文件。
- 变更 Secret / ConfigMap 后无自动热重载，需执行滚动重启：

  ```bash
  kubectl -n hugegraph rollout restart deployment/hugegraph-rag
  ```

## 免进容器挂载外部配置

```bash
kubectl -n hugegraph create secret generic rag-settings \
  --from-env-file=rag.env --dry-run=client -o yaml | kubectl apply -f -
kubectl -n hugegraph create configmap rag-prompts \
  --from-file=config_prompt.yaml --dry-run=client -o yaml | kubectl apply -f -
```

在 `values-rag.yaml` 之后叠加以下 values 覆盖：

```yaml
rag:
  envFrom:
    - secretRef:
        name: rag-settings
  env:
    - name: HUGEGRAPH_LLM_PROMPT_CONFIG_PATH
      value: /etc/rag/config_prompt.yaml
  extraVolumes:
    - name: prompts
      configMap:
        name: rag-prompts
  extraVolumeMounts:
    - name: prompts
      mountPath: /etc/rag
      readOnly: true
```

> [!TIP]
> 提示词文件（`config_prompt.yaml`）建议以只读 ConfigMap 运维管理；若需挂载只读 `.env`，请通过 `HUGEGRAPH_LLM_ENV_PATH` 指向独立路径，模型 UI 保存仍会写入可写的 `settings.yaml`。

## 连接外部 Server 与安全选项

连接非同一 release 的 HugeGraph Server 时，可显式指定地址与最小权限服务账号 Secret：

```yaml
rag:
  hugegraph:
    url: http://hugegraph-server.graphs.svc:8080
    graphName: hugegraph
    graphSpace: DEFAULT
    username: rag-service
    passwordSecret:
      name: rag-hugegraph-credentials
      key: password
```

- **传输加密与凭据安全**：示例中的 HTTP 地址仅用于开发或测试；生产环境连接外部 Server 或对外暴露服务时，必须使用 **HTTPS / 有效 TLS 证书**保护认证凭据（切勿用明文 HTTP 跨非受信网络传输密码或 API Key）；自签 CA 需通过 Secret/ConfigMap 挂载并配置信任链。
- **持久化**：默认继承 `persistence.enabled`，RAG 为单副本 `Recreate` 策略；禁用 RAG 或卸载 release 时 PVC 默认保留（含用户保存的凭据，请限制备份与卷访问权限）。
- **非 root 与网络策略**：默认以 UID/GID/fsGroup `1000` 运行，剥离权限且不挂载 ServiceAccount Token。启用 `strict` 模式时，NetworkPolicy 默认仅放行 DNS 与同 release 的 Server，外部模型服务与入口流量需通过 `rag.networkPolicy.extraEgress` / `extraIngress` 配置。

## 相关文档

- [Helm 安装指南](/cn/docs/quickstart/hugegraph/hugegraph-helm/)
- [HugeGraph-LLM 配置参考](/cn/docs/quickstart/hugegraph-ai/config-reference/)
- [上游 `helm/hugegraph/docs/rag.md`](https://github.com/apache/hugegraph/blob/master/helm/hugegraph/docs/rag.md)
