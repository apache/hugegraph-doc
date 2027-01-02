---
title: "参与 HugeGraph 社区"
linkTitle: "贡献流程"
weight: 1
description: "HugeGraph 主线工程规范与 PR 评审核心要点：最新模板、双图必选规范、验证标准、依赖门禁与 CI 策略。"
---

在目标仓库内，人类开发者与编程 Agent 执行**同一套工程规范**。开始前请先阅读目标仓库根目录及受影响模块的 `AGENTS.md` 和 `docs/CONTRIBUTING.md`；较大或跨模块改动建议先在 [GitHub Issues](https://github.com/apache/hugegraph/issues) 对齐范围。

```text
  ╭────────────────────────────────────────────────────────────────────╮
  │  1. Issue / Branch ──► 2. Change + Docs ──► 3. Format & Verify     │
  │                                                      │             │
  │  6. Merge ◄── 5. CI & Review ◄── 4. PR (Unicode + PNG/GIF) ◄───────╯
  ╰────────────────────────────────────────────────────────────────────╯
```

![HugeGraph 贡献主流程：分支准备、代码与文档同行、格式化与测试、双图 PR 描述、CI 与评审闭环、合并](/images/docs/diagrams/contribute-workflow.gif)

## 1. 仓内红线与提交约定

基础 Git 操作（Fork、独立分支/worktree、绑定 GitHub 邮箱、SSH/PAT/`gh` 认证、`--force-with-lease`）不再赘述，只需守住三条红线：

1. **一改动一主题**：切勿直接在 `master` 开发；保留工作区已有未提交改动，只暂存本次相关文件，避免无关重构或临时产物。
1. **环境与风格**：当前 `master` 要求 **JDK 17** 与 **Maven 3.6.3+**（Maven 3.10+ 保持 Resolver 校验开启）；Java 遵循 4 空格缩进、120 列行宽、禁止通配符 import（`.editorconfig` / `style/checkstyle.xml`）。
1. **Commit 与 PR 标题**：英文 `type(scope): description`（动词小写、`scope` 不明确时可省略、描述少于 50 个字符，保留技术标识符原样；类型限 `feat` / `fix` / `chore` / `docs` / `refactor` / `BREAKING CHANGE`），正文列 3–5 条核心变更点。仅当 PR 实际解决对应 Issue 时再写 `Closes #1234`。
{.steps .td-steps-compact}

## 2. 模块边界与构建关键点

其他仓库（`toolchain`、`computer`、`ai`）以各自 `AGENTS.md` 为准；主仓库核心拓扑如下：

```text
  Server (hugegraph-server): 图引擎 + REST / Gremlin / Cypher API
    ├─ RocksDB: 内嵌本地存储后端
    └─ HStore adapter ──► Store client ──► Store: 分区数据 + Raft

  PD: 调度与元数据中心（Server 与 Store 共同依赖）
  Struct: Server 与 Store 共享的 ID、查询类型与二进制编解码
  Commons: 公共工具与 RPC（独立的编译与测试参数）
```

> [!DETAILS]- 展开主仓库完整 Maven 模块清单
>
> | 路径 | 子模块 |
> | --- | --- |
> | `hugegraph-server/` | `hugegraph-core/`、`hugegraph-api/`、`hugegraph-example/`、`hugegraph-dist/`、`hugegraph-test/`、`hugegraph-rocksdb/`、`hugegraph-hbase/`、`hugegraph-hstore/` |
> | `hugegraph-pd/` | `hg-pd-common/`、`hg-pd-client/`、`hg-pd-core/`、`hg-pd-service/`、`hg-pd-dist/`、`hg-pd-cli/`、`hg-pd-grpc/`、`hg-pd-test/` |
> | `hugegraph-store/` | `hg-store-common/`、`hg-store-client/`、`hg-store-core/`、`hg-store-node/`、`hg-store-dist/`、`hg-store-cli/`、`hg-store-grpc/`、`hg-store-rocksdb/`、`hg-store-test/` |
> | `hugegraph-commons/` | `hugegraph-common/`、`hugegraph-rpc/` |
> | `hugegraph-cluster-test/` | `hugegraph-clustertest-minicluster/`、`hugegraph-clustertest-dist/`、`hugegraph-clustertest-test/` |
> | 独立根模块 | `hugegraph-struct/`、`install-dist/` |
>
> 注：`hugegraph-server/hugegraph-hstore/`（Server 适配层）与 `hugegraph-store/`（独立存储节点）是不同模块；PD/Store 的 `.proto` 会生成 Java 到各自 `hg-*-grpc/src/main/java/`。基础模块整合见 [共享基础模块与 Java 迁移指南](/cn/docs/guides/shared-foundation-migration/)。

**易踩坑的构建与测试入口**：根 POM 使用 CI-friendly `${revision}`，单独构建子模块前先整仓 `install`；分模块构建分布式组件时遵循 **`Struct → PD → Store → Server`** 顺序。

```bash {tab="整仓 install"}
mvn clean install -DskipTests -Dmaven.javadoc.skip=true
```
```bash {tab="推送前检查"}
mvn editorconfig:format
# 暂存前检查 formatter 改动，避免夹带无关修改
mvn clean compile -Dmaven.javadoc.skip=true
```
```bash {tab="受影响模块测试"}
# Core（Memory）/ API（RocksDB）
mvn test -pl hugegraph-server/hugegraph-test -am -P core-test,memory
mvn test -pl hugegraph-server/hugegraph-test -am -P api-test,rocksdb

# Commons 默认跳过测试，必须显式开启
mvn test -pl hugegraph-commons/hugegraph-common,hugegraph-commons/hugegraph-rpc -DskipCommonsTests=false
```

> [!WARNING]
> **跳过测试的构建成功不构成行为验证证据。** 行为变更必须运行受影响模块的测试并补充回归用例；纯文档改动需核验站内链接、路径与 `git diff --check`。

## 3. 文档联动与依赖许可证门禁

- **文档同 PR 交付**：用户可见的功能、配置或部署变更，必须在**同一 PR** 更新仓内文档；影响官网文档时，关联配对的 [`apache/hugegraph-doc`](https://github.com/apache/hugegraph-doc) PR 并协同合并（仅开 follow-up Issue 不达标）。
- **新增/升级依赖**：必须同步更新根目录 `LICENSE` / `NOTICE`、`install-dist/release-docs/`（`LICENSE`、`NOTICE`、`licenses/`）以及依赖清单 `install-dist/scripts/dependency/known-dependencies.txt`。

> [!DETAILS]- 展开依赖清单重新生成说明
>
> 先在同一 revision 下构建 Server、PD、Store 发行包，再执行依赖收集（涵盖 Maven runtime 与发行包内平铺/嵌套 jar 及 Spring Boot `BOOT-INF/lib`）：
>
> ```bash
> mvn clean install -DskipTests -Dmaven.javadoc.skip=true
> bash install-dist/scripts/dependency/regenerate_known_dependencies.sh
> ```
>
> 缺失任意发行包必须报错失败；只查 POM 不能证明完整发行依赖集。请逐项核查增删差异、对应许可证以及相关平台/profile 变体。

## 4. 核心重点：PR 模板与高质量描述规范

主仓库已合入精简版 [`.github/PULL_REQUEST_TEMPLATE.md`](https://github.com/apache/hugegraph/blob/master/.github/PULL_REQUEST_TEMPLATE.md)（**移除了旧版复选框与冗余清单**），固定为以下三个章节加一行影响/文档摘要：

```markdown
## Problem and context

## Main Changes

## Verifying these changes

**Impact** Tests only · **Docs** `Doc - No Need`
```

| 区块 | 必须交代的内容（参考主仓库 [`CONTRIBUTING.md`](https://github.com/apache/hugegraph/blob/master/docs/CONTRIBUTING.md#write-the-pr-description)） |
| --- | --- |
| **Problem and context** | 具体输入、前置环境、实际现象、后果、根因与预期行为；**纯测试 PR** 开头先写错误旧预期、修正后预期及是否改变生产行为。 |
| **Main Changes** | 决策、理由、权衡、未变行为，以及**必选双图**（仅纯拼写修复可豁免视觉要求）。 |
| **Verifying these changes** | **加粗结论开篇**，交代抓到原回归的决定性证据、对照/边界场景与实际限制；冗长辅助详情放进默认折叠的 `<details>`，省略流水账命令输出、哈希、任务 ID、测试总数和发图步骤。默认测试当前配置。 |
| **Impact · Docs** | `Impact` 明确写 `Dependencies`、`Configuration`、`Public API`、其他影响、`None` 或 `Tests only`。`Docs` 三选一：`Doc - Done`（附链接）、`Doc - TODO`（**阻塞合并**）或 `Doc - No Need`（纯内部改动）。 |
{.wide .expand}

### 双图必选规范（Unicode 图 + 内联 PNG/GIF）

除纯拼写修复外，每个 PR 在 `Main Changes` 下**至少需要同时提供一张紧凑 Unicode 图和一张内联 PNG/GIF**（最低要求针对整个 PR，两张图可分别回答不同问题，最高风险对比优先前置）：

- **紧凑 Unicode 图（必选）**：使用 `text` 代码块，短图控制在约 **32 列**，并在 **360 px 宽度且隐藏图片**下检查可读性；ASCII 草图、截图或 Mermaid 不能替代 Unicode 图。不用 Graphviz 或通用文字框链，树结构只用于真实分支。
- **内联图片（必选，PNG 或 GIF）**：每张图只回答**一个核心问题**，配描述性 alt text 与一句 takeaway；区分示意例与真实复现路径；标明 mock/stub 强制结果或仅展示被测动作；出现计数时明确标注 `Calls per case` / `Total calls` 及中间值与终值。精确几何与标签优先用 HTML/SVG 渲染。
- **何时用 GIF（不是强制）**：只有动效能帮助核验状态演化或决策路径时才优先用短循环 GIF；一眼能看清的静态对比直接用 PNG。动画需固定布局、在第 1 帧展示结论、让中途进来的读者也能看懂或显式标出中间值，并在关键结果处短暂停留。推荐目标（非硬限制）：`15–20 FPS`、`6–15 s`、`< 1 MB`（参考范例：[`graph-id-flow.gif`](https://github.com/apache/hugegraph/blob/master/.github/images/graph-id-flow.gif)，`1400×590`、`20 FPS`、`250 帧`、`12.5 s`、`~490 KB`）。
- **托管方式（不污染代码分支）**：仅用于 PR 描述的图片及源码不要提交进 PR commit；上传至独立 GitHub Gist 后使用 **绑定具体 revision 的 Raw URL** 内联引用。若无法上传，保持 Draft 并交付渲染文件、alt text 与草稿文案，直到预览正常加载。

```text {tab="字段对比范例（Unicode）"}
Key      Source   Copy
prefix   0xFFFE → 0x0000
suffix   k42      k42
value    v7       v7
```
```text {tab="分支判定范例（Unicode）"}
One proven owner?
├─ Yes → Copy + verify v7
└─ No  → Stop (no write)
```

## 5. CI 策略与 Review 收尾

主仓库 CI 入口为 `HugeGraph-Server CI`（含 `check-license` 预检），详见 [`docs/ci.md`](https://github.com/apache/hugegraph/blob/master/docs/ci.md)：

| 维度 | 当前策略 |
| --- | --- |
| **分支保护** | `.asf.yaml` 当前配置为 **0 个必选 CI 上下文 + 1 个 approving review**；失败检查仍须真实排查。 |
| **按路径选测** | 基于 PR 相对 merge base 的**累计差异**按路径选测（不看 PR 标题/文案语义）。在含源码改动的 PR 里追加纯文档提交，**仍按累计差异跑测试，不会复用上次结果或降级为纯文档检查**。 |
| **各模块范围** | 普通 Server 改动跑 Memory、RocksDB 与 macOS ARM smoke；PD/Store/Commons/Struct 跑自身及已知下游；HStore/Cluster 额外跟随分布式契约/协议/元数据变更；未知路径保守回退 `mainline`。纯文档 PR 仅跑预检（资源/夹具/配置/脚本/符号链接不算纯文档）。 |
| **新鲜度、取消与重试** | 过期 PR head 直接在预检失败（仅目标分支前进不失效）。新 head 或 master push 会自动取消同 PR/ref 的上一轮自动运行；**关闭自动重试**，先查根因再用原生 rerun。 |
| **手动与定期** | 支持 `Actions → HugeGraph-Server CI → Run workflow` 手选 `test-set`（`dependencies`、`mainline`、`distributed`、`macos-arm`、`hbase`、`riscv64`、`codeql`、`full`）；每周一 06:00（Asia/Singapore）跑定时全量。 |
{.wide .expand}

- **提交评审前自检**：确认完整 diff 无临时脚本/日志/生成报告；确认 PR 描述和图片与最新 diff 一致、在桌面和 360 px 隐藏图片下都可读；复杂改动条件允许时先安排一次独立的只读评审。
- **意见收尾**：在约定范围内修复并重新验证后再 resolve 讨论；满足评审要求后由 maintainer 合并。
- 贡献者许可协议遵循 ASF 官方流程，详见[贡献者协议]({{< ref path="/docs/CLA.md" lang="cn" >}})。
