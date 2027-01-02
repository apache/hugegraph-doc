---
title: "Deploy GraphRAG with Helm"
linkTitle: "GraphRAG Deployment"
weight: 7
description: "Deploy HugeGraph-LLM GraphRAG with the unified HugeGraph Helm Chart and values-rag.yaml, including configuration precedence, persistence and security."
---

The unified HugeGraph Helm Chart (`helm/hugegraph`) can enable **GraphRAG** in standalone or distributed deployments. It runs one replica with a separate PVC
for resources and user configuration.

> [!IMPORTANT]
> Use a RAG image built from **Apache HugeGraph AI 1.8.0 or later**. Earlier images do not implement the external configuration contract required by this Chart.
> The standalone `docker/charts/hg-llm` Chart in `hugegraph-ai` is retired.

![GraphRAG connects Server to an external LLM. Saved PVC settings override environment values and mounted .env files.](/images/docs/diagrams/helm-rag-overview.png)

## Start and connect

Run these commands from the `apache/hugegraph` repository root. The RAG resources PVC requests `10Gi` by default, separately from PD/Store storage.

```bash {tab="New distributed installation + GraphRAG"}
helm install hugegraph ./helm/hugegraph \
  -n hugegraph --create-namespace \
  -f helm/hugegraph/values-cluster.yaml \
  -f helm/hugegraph/values-rag.yaml \
  --wait --timeout 15m

kubectl -n hugegraph port-forward svc/hugegraph-rag 8001:8001
```
```bash {tab="New standalone installation + GraphRAG"}
helm install hugegraph ./helm/hugegraph \
  -n hugegraph --create-namespace \
  -f helm/hugegraph/values-single.yaml \
  -f helm/hugegraph/values-rag.yaml \
  --wait --timeout 15m

kubectl -n hugegraph port-forward svc/hugegraph-rag 8001:8001
```

For an existing release, review its current values (`helm get values hugegraph -n hugegraph -a`) and the RAG override before upgrading:

```bash {tab="Enable RAG on an existing release"}
helm upgrade hugegraph ./helm/hugegraph \
  -n hugegraph --reuse-values \
  -f helm/hugegraph/values-rag.yaml \
  --wait --timeout 15m

kubectl -n hugegraph port-forward svc/hugegraph-rag 8001:8001
```

Open `http://127.0.0.1:8001/`. The only required RAG switch is `rag.enabled: true`, supplied by `values-rag.yaml`. The Chart automatically derives the same
release's Server HTTP address, GraphSpace, administrator identity and password Secret. The default graph is `hugegraph`; override it with
`rag.hugegraph.graphName`.

> [!WARNING]
> The Service defaults to `ClusterIP`. If exposed externally, place it behind an authenticated reverse proxy: the application's login does not protect every
> HTTP route.

## Configure models and connection ownership

In the Web UI configuration panel, select an OpenAI-compatible or Ollama service and enter its address, model and API key. Click **Save configuration**, then
**Test saved connection**. Saved credentials are not displayed again; when changing the model service address, supply a new key or explicitly clear the old one.

Higher-priority settings override lower-priority settings:

```text
Saved settings.yaml > Process environment / Secret > Mounted .env > Application defaults
```

- `settings.yaml` resides on the writable RAG PVC (default `/var/lib/hugegraph-rag`). Startup does **not** automatically change `.env`, `settings.yaml` or
  prompt files.
- Secret and ConfigMap changes are not automatically reloaded. Restart the deployment:

  ```bash
  kubectl -n hugegraph rollout restart deployment/hugegraph-rag
  ```

## Mount external configuration without entering the container

```bash
kubectl -n hugegraph create secret generic rag-settings \
  --from-env-file=rag.env --dry-run=client -o yaml | kubectl apply -f -
kubectl -n hugegraph create configmap rag-prompts \
  --from-file=config_prompt.yaml --dry-run=client -o yaml | kubectl apply -f -
```

Apply the following values override after `values-rag.yaml`:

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
> Manage `config_prompt.yaml` as a read-only ConfigMap. To mount a read-only `.env`, point `HUGEGRAPH_LLM_ENV_PATH` to its separate path; saving in the model UI
> still writes to the writable `settings.yaml`.

## Connect an external Server and configure security

To connect to a HugeGraph Server outside the same release, explicitly specify its address and a least-privilege service account Secret:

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

- **Transport security**: The HTTP example is for development or testing only. Use HTTPS and valid TLS certificates when connecting to an external Server or
  exposing services in production. Mount a trusted CA via Secret or ConfigMap and configure the RAG client to trust it; never send credentials over an untrusted
  network using plain HTTP.
- **Persistence**: RAG inherits `persistence.enabled` by default and uses a single replica with a `Recreate` strategy. Its PVC remains by default when RAG is
  disabled or the release is uninstalled. It contains saved credentials; restrict access to backups and volumes.
- **Non-root and network policy**: The default UID/GID/fsGroup is `1000`, capabilities are dropped and no ServiceAccount token is mounted. In `strict` mode, the
  NetworkPolicy allows only DNS and the same release's Server by default. Configure external model services and ingress with `rag.networkPolicy.extraEgress` /
  `extraIngress`.

## Related documentation

- [Helm installation guide](/docs/quickstart/hugegraph/hugegraph-helm/)
- [HugeGraph-LLM configuration reference](/docs/quickstart/hugegraph-ai/config-reference/)
- [Upstream `helm/hugegraph/docs/rag.md`](https://github.com/apache/hugegraph/blob/master/helm/hugegraph/docs/rag.md)
