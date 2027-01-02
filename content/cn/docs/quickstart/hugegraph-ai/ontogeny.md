---
title: "Ontogeny 快速入门"
linkTitle: "Ontogeny"
weight: 5
description: "Apache HugeGraph-AI 旗下的自演进操作型本体平台：声明式 YAML 建模、治理写路径、Agent 集成与自进化闭环。"
---

**Ontogeny** 是 `apache/hugegraph-ai` 中的独立自演进操作型本体平台。它将企业的**名词**（对象、属性、链接）与**动词**（动作、函数、权限）声明为 Git 中的 YAML 模型，编译为强类型对象表、统一 API 与 Apache HugeGraph 图投影，供应用、分析与 AI Agent 共用。

```text
  Git 声明式 YAML (11 种资源：9 种平台资源 + 2 种清单)
         │
         ▼
  编译与校验 (ontogeny validate / registry)
         │
         ├──► 强类型对象表 & 统一 REST / MCP API
         ├──► Apache HugeGraph 图投影
         └──► 五段式治理写路径：

              规则校验 ──► Cedar 策略 ──► 事务执行 ──► 不可变审计 ──► Outbox 副作用
                                                                          │
                                                                          ▼
                                                                 RSI 自进化闭环
                                                        (信号检测 → 变异提案 → 评测 → T0–T3 晋升)
```

## 一条命令启动演示环境

准备 **Python 3.12+**、**Node.js 22+** 与 **uv**。在克隆 `apache/hugegraph-ai` 仓库的上级目录执行：

```bash {tab="源码启动（含 MCP 与控制台）"}
cd hugegraph-ai/ontogeny
uv venv --python 3.12
source .venv/bin/activate
uv pip install -e '.[mcp]'

cd web && npm ci && npm run build && cd ..
ontogeny serve --demo --open
```
```bash {tab="接本地 Ollama 大模型"}
# 先完成“源码启动”中的虚拟环境、依赖与前端构建步骤，再运行：
ONTOGENY_LLM_BASE_URL=http://127.0.0.1:11434 \
ONTOGENY_LLM_MODEL=qwen3:27b \
ontogeny serve --demo --open
```
```bash {tab="Docker Compose"}
cd hugegraph-ai/ontogeny
docker compose up -d
# 读取自动生成的管理员初始密码
docker compose exec ontogeny cat /data/admin-bootstrap-password
```

打开 `http://127.0.0.1:8000/`（UI 与 API 同端口）。

- `--demo` 会创建 `.ontogeny-demo/` 保存种子库 `erp.db` 与元数据/对象数据库，默认加载 `domains/chip-lifecycle` 演示域。
- 若希望控制台修改不影响仓库内演示源包，请加上 `--copy-package`（将可编辑包复制到 `.ontogeny-demo/pkg/`）。
- 全新部署自动创建管理员 `admin`；未设置 `ONTOGENY_ADMIN_PASSWORD` 时，随机密码写入 `.ontogeny-demo/admin-bootstrap-password`（Compose 下为 `/data/admin-bootstrap-password`）。登录后请及时修改密码并删除该文件。

> [!WARNING]
> **身份模拟开关**：未设置 `ONTOGENY_DEV_AUTH` 时，演示模式（含默认 Compose）会启用 `X-Ontogeny-Principal` 模拟身份。对外或正式测试前请设置 `ONTOGENY_DEV_AUTH=0`，受保护操作将强制校验登录会话或 Bearer token。

## 控制台界面导览

以下截图取自真实运行的 `ontogeny serve --demo` 演示实例（点击可放大查看原图）：

```gallery
![Ontogeny 本体模型视图](/images/docs/ontogeny/cn/tour-ontology.png) # 本体模型视图：查看对象、属性与链接定义
![Ontogeny 对象表与实例视图](/images/docs/ontogeny/cn/tour-objects.png) # 对象实例视图：强类型对象表查询与属性浏览
![Ontogeny 图谱探索视图](/images/docs/ontogeny/cn/tour-graph.png) # 图谱探索视图：浏览编译投影后的对象关系
![Ontogeny 函数编辑器](/images/docs/ontogeny/cn/fn-editor.png) # 函数编辑器：编写、试运行与发布沙箱函数
![Ontogeny 函数测试运行](/images/docs/ontogeny/cn/fn-test.png) # 函数试运行：沙箱实时验证输入输出
![Ontogeny 审计与治理记录](/images/docs/ontogeny/cn/tour-audit.png) # 治理与审计视图：追踪动作审批与不可变日志
```

## 最小可用本体包（只需 2 种资源）

完整平台涵盖 11 种资源，但入门只需 **1 个 `Store` + 1 个 `ObjectType`** 即可完成加载、校验与查询：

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
metadata: { name: product, display: 产品 }
spec:
  primaryKey: [product_id]
  properties:
    product_id: { type: string, required: true }
    name: { type: string }
  backing: { store: main, source: { table: product }, mapping: {} }
```

运行 `ontogeny validate <本体包目录>` 校验通过后即可在控制台发布；也可通过侧栏域切换器 **新域 → 导入本体包** 直接上传 zip。

## 核心能力与上游文档导航

| 维度 | 说明 | 上游详细章节 |
| --- | --- | --- |
| **资源与架构** | 9 种平台资源 + 2 种清单资源的分类学与四带总览 | [种类分类学](https://github.com/apache/hugegraph-ai/blob/main/ontogeny/docs/zh/architecture/00-kind-taxonomy.md) · [总览架构图](https://github.com/apache/hugegraph-ai/blob/main/ontogeny/docs/zh/architecture/01-overall-architecture.md) |
| **DSL 与数据链路** | 声明式建模、mini-expr 表达式、同步三策略与图投影 | [本体模型与 DSL](https://github.com/apache/hugegraph-ai/blob/main/ontogeny/docs/zh/architecture/02-ontology-model-and-dsl.md) · [数据与派生链路](https://github.com/apache/hugegraph-ai/blob/main/ontogeny/docs/zh/architecture/03-data-and-derivation.md) |
| **动作、函数与治理** | 沙箱函数编辑、Cedar 策略、Agent 审批与预算控制 | [动力学层](https://github.com/apache/hugegraph-ai/blob/main/ontogeny/docs/zh/architecture/04-actions-and-functions.md) · [Agent 治理](https://github.com/apache/hugegraph-ai/blob/main/ontogeny/docs/zh/architecture/05-agent-governance.md) |
| **RSI 自进化闭环** | 8 种信号检测器、LLM 变异提案、确定性评测与 T0–T3 晋升 | [自进化 RSI](https://github.com/apache/hugegraph-ai/blob/main/ontogeny/docs/zh/architecture/06-rsi-self-evolution.md) |
| **界面与参考手册** | 控制台导览、FMEA 文档审核案例、CLI/API/环境变量 | [界面导览](https://github.com/apache/hugegraph-ai/blob/main/ontogeny/docs/zh/usage/09-ui-tour.md) · [参考手册](https://github.com/apache/hugegraph-ai/blob/main/ontogeny/docs/zh/usage/12-reference.md) |
{.wide .expand}

> [!TIP]
> 实时 API 契约以运行实例的 `/openapi.json` 为准；MCP 客户端接入路径为 `/mcp`（安装 `.[mcp]` extra 后可用）。
