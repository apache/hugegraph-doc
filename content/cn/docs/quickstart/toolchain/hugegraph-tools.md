---
title: "Tools 快速上手"
linkTitle: "使用 Tools 导出/管理图"
weight: 3
---

## 概述

HugeGraph-Tools 提供图与异步任务管理、Gremlin 执行、备份/恢复/迁移以及认证数据备份命令，同时保留维护早期历史版本 Server/Studio 的部署命令。

> [!TIP]
> 如需在本地运行 Tools 测试，请参考 [工具链本地测试指南](/cn/docs/guides/dev-test/toolchain-local-test/)。

## 获取 HugeGraph-Tools

HugeGraph-Tools 包含在 Toolchain 发布包中，可以通过以下途径获取与构建：

- [下载 1.7.0 二进制包](#21-下载二进制tar包) — 下载官方已发布的 Toolchain 二进制安装包。
- [源码编译 1.7.0 发布版](#22-下载源码编译安装) — 基于 Git 标签或源码包配合 JDK 11 进行编译。
- [构建当前 master 源码](#build-current-source) — 基于 master 主线代码配合 JDK 17 进行编译。
{.cards}

### 下载 1.7.0 二进制包 {#21-下载二进制tar包}

以下以已发布的 HugeGraph-Toolchain `1.7.0` 为例。其他发布版本见 [下载页](/cn/docs/download/download/)。

```bash
export VERSION=1.7.0
export ARCHIVE="apache-hugegraph-toolchain-incubating-${VERSION}"
wget "https://downloads.apache.org/hugegraph/${VERSION}/${ARCHIVE}.tar.gz"
tar zxf "${ARCHIVE}.tar.gz"
# hugegraph-tools 位于 toolchain 发布包的子目录中，
# 其版本后缀与发布包本身一致
cd "${ARCHIVE}/apache-hugegraph-tools-incubating-${VERSION}"
```

### 源码编译 1.7.0 发布版 {#22-下载源码编译安装}

任选一种方式构建发布版 `1.7.0` Tools，开始前先安装 Maven 和 JDK 11。源码包方式还需要 `wget`。
两段命令均包含编译和进入生成目录，最后用 `bin/hugegraph help` 查看可用命令。

```bash {tab="Git 标签"}
git clone --branch 1.7.0 --single-branch https://github.com/apache/hugegraph-toolchain.git
cd hugegraph-toolchain
mvn package -pl hugegraph-tools -am -DskipTests -ntp
cd hugegraph-tools/apache-hugegraph-tools-incubating-1.7.0
bin/hugegraph help
```

```bash {tab="源码包"}
export VERSION=1.7.0
export ARCHIVE="apache-hugegraph-toolchain-incubating-${VERSION}"
wget "https://downloads.apache.org/hugegraph/${VERSION}/${ARCHIVE}-src.tar.gz"
tar zxf "${ARCHIVE}-src.tar.gz"
cd "${ARCHIVE}-src"
mvn package -pl hugegraph-tools -am -DskipTests -ntp
cd "hugegraph-tools/apache-hugegraph-tools-incubating-${VERSION}"
bin/hugegraph help
```

编译还会在源码根目录下生成 `hugegraph-tools/target/apache-hugegraph-tools-incubating-1.7.0.tar.gz`。

### 构建当前 master 源码 {#build-current-source}

若需要使用 master 分支未发布的新特性，可按以下步骤从源码构建 Tools（当前 master 以 1.8 为基线，需 JDK 17、Maven 3.6.3+ 与 Python 3.9+）：

1. **获取 Toolchain 源码**

   ```bash
   git clone --branch master --single-branch https://github.com/apache/hugegraph-toolchain.git
   cd hugegraph-toolchain
   ```

1. **构建配套 Server SDK**

   执行以下脚本获取锁定的 Server 40 位 commit SHA，下载源码并将配套 SDK 安装到独立 Maven 仓库（`checkout-server.sh` 不接受分支名 `master`）：

   ```bash
   export JAVA_HOME=/path/to/jdk-17
   export PATH="$JAVA_HOME/bin:$PATH"
   "$JAVA_HOME/bin/java" -version
   mvn -version
   candidate_dir=$(mktemp -d)
   mkdir -p "$candidate_dir/m2"
   server_commit=$(python3 - <<'PY_COMMIT'
   import runpy
   print(runpy.run_path("hugegraph-client/assembly/travis/verify_candidate_image_sdk.py")["COMMIT"])
   PY_COMMIT
   )
   bash hugegraph-client/assembly/travis/install-candidate-sdk.sh \
     "$server_commit" "$candidate_dir/server" "$candidate_dir/m2"
   ```

   详细说明见 [Java 17 迁移指引](https://github.com/apache/hugegraph-toolchain/blob/master/docs/java17-migration.md)。

1. **打包 Tools**

   ```bash
   mvn -Dmaven.repo.local="$candidate_dir/m2" \
     -Dsdk.validation.mode=candidate \
     package -pl hugegraph-tools -am -DskipTests -Dmaven.javadoc.skip=true -ntp
   cd hugegraph-tools/apache-hugegraph-tools-*
   bin/hugegraph help
   ```
{.steps}

使用这份源码构建时保留 SDK 仓库。master 分支生成目录名不含 `incubating`。

## 使用与命令参考

> [!NOTE]
> **版本范围说明**：本节命令安全保证（如 `schedule-backup` 拒绝在 cron 中写入密码、仅在成功后轮换已完成备份、以及 `migrate` 拒绝修改 `LOADING` 目标图模式）均基于 **master / 1.8.0+**。
> 使用 **1.7.0** 发布包时，请勿直接依赖上述保护（1.7.0 的 `schedule-backup` 可能把密码写入 cron、失败后仍可能轮换备份，`migrate` 也可能修改 `LOADING` 目标图模式）。

### 功能概览

进入解压或编译生成的 Tools 目录，用 `bin/hugegraph help` 查看完整命令列表，用 `bin/hugegraph help <子命令>` 查看单个命令的实时参数帮助。

```text {class="td-code-command" lineNos=false}
Usage: hugegraph [options] [command] [command options]
```

| 类别 | 可用子命令 |
| --- | --- |
| 图管理 | `graph-mode-set`、`graph-mode-get`、`graph-list`、`graph-get`、`graph-clear`、`graph-create`、`graph-clone`、`graph-drop` |
| 异步任务管理 | `task-list`、`task-get`、`task-delete`、`task-cancel`、`task-clear` |
| Gremlin 执行 | `gremlin-execute`、`gremlin-schedule` |
| 备份 / 恢复 / 迁移 | `backup`、`restore`、`migrate`、`schedule-backup`、`dump` |
| 认证数据备份 / 恢复 | `auth-backup`、`auth-restore` |
| 旧版 Server / Studio 部署 | `deploy`、`clear`、`start-all`、`stop-all` |
{.wide .expand}

### 全局选项与环境变量

以下全局选项可通过命令行参数或环境变量设置。使用 `export` 设置的环境变量对当前终端及其启动的命令生效。

| 全局选项 | 环境变量 | 默认值 / 说明 |
| --- | --- | --- |
| `--url` | `HUGEGRAPH_URL` | `http://127.0.0.1:8080`；scheme 决定连接协议 |
| `--graph` | `HUGEGRAPH_GRAPH` | `hugegraph` |
| `--user` | `HUGEGRAPH_USERNAME` | Server 开启认证时与 `--password` 同时提供或同时省略 |
| `--password` | `HUGEGRAPH_PASSWORD` | 与 `--user` 配套使用（`schedule-backup` 禁止显式传参，见下文） |
| `--timeout` | `HUGEGRAPH_TIMEOUT` | 连接超时时间，默认 `30` 秒 |
| `--trust-store-file` | `HUGEGRAPH_TRUST_STORE_FILE` | 仅 `https://` 使用；留空时使用内置 `conf/hugegraph.truststore` |
| `--trust-store-password` | `HUGEGRAPH_TRUST_STORE_PASSWORD` | 仅 `https://` 使用；留空时使用内置 truststore 密码（`schedule-backup` 禁止显式传参） |
| `--throw-mode` | — | 默认 `false`（打印错误并退出）；设为 `true` 时抛出异常，主要用于测试 |
{.wide .expand}

> [!WARNING]
> `schedule-backup` **拒绝**显式传入 `--password` 和 `--trust-store-password`。
> 请在 cron **执行时**的启动环境（例如在 `bin/hugegraph` 中从仅备份账号可读的文件加载）中提供 `HUGEGRAPH_PASSWORD` 与 `HUGEGRAPH_TRUST_STORE_PASSWORD`；
> 仅在注册命令时设置环境变量对后续定时执行无效。

下面两种写法查询同一个图的顶点总数（示例使用未启用鉴权的本地 Server；启用鉴权时请同时提供用户名与密码）：

```bash {tab="命令行参数"}
./bin/hugegraph --url http://127.0.0.1:8080 --graph hugegraph gremlin-execute --script 'g.V().count()'
```

```bash {tab="环境变量"}
export HUGEGRAPH_URL=http://127.0.0.1:8080
export HUGEGRAPH_GRAPH=hugegraph
./bin/hugegraph gremlin-execute --script 'g.V().count()'
```

也可以在 `bin/hugegraph` 脚本顶部配置这些环境变量；该脚本同时会读取 `JAVA_HOME`（未设置时打印警告，HTTPS 需要）与 `JAVA_OPTIONS`（为空时默认 `-Xms512m`，并根据空闲内存计算 `-Xmx`）。

### 图管理命令

| 命令 | 关键选项 | 说明 |
| --- | --- | --- |
| `graph-mode-set` | `-m`/`--graph-mode`（必填） | 设置图的 restore mode，合法值：`NONE`、`RESTORING`、`MERGING`、`LOADING` |
| `graph-mode-get` | — | 获取图的 restore mode |
| `graph-list` | — | 列出 Server 中全部的图 |
| `graph-get` | — | 获取当前图及其存储后端类型 |
| `graph-clear` | `-c`/`--confirm-message`（必填） | 清除全部 Schema 与数据；确认文本为 `I'm sure to delete all data`（**不含字面双引号**） |
| `graph-create` | `-n`/`--name`（默认 `g`）、`-f`/`--file` | 使用配置文件创建新图 |
| `graph-clone` | `-n`/`--name`（默认 `g`）、`--clone-graph-name`（默认 `hugegraph`） | 克隆已有图 |
| `graph-drop` | `-c`/`--confirm-message`（必填） | 完全删除图；确认文本为 `I'm sure to drop the graph`（**不含字面双引号**） |
{.wide .expand}

> [!NOTE]
> - 命令行中为 `--confirm-message` 添加的引号仅用于 shell 分词，传入 Server 的文本**不包含双引号字符**。
> - `graph-create`、`graph-clone`、`graph-clear` 和 `graph-drop` 会将 `--timeout` 至少提升至 `300` 秒。
> - 将备份原样恢复到新图前需先设为 `RESTORING` 模式；将备份合并到已有图前需先设为 `MERGING` 模式。

### 异步任务管理命令

| 命令 | 关键选项 | 说明 |
| --- | --- | --- |
| `task-list` | `--status`、`--limit`（默认 `-1`，显式传值须为正数） | 列出异步任务；状态不区分大小写：`UNKNOWN`、`NEW`、`QUEUED`、`RESTORING`、`RUNNING`、`SUCCESS`、`CANCELLED`、`FAILED` |
| `task-get` | `--task-id`（必填） | 查看任务详情 |
| `task-delete` | `--task-id`（必填） | 删除任务记录 |
| `task-cancel` | `--task-id`（必填） | 取消任务执行 |
| `task-clear` | `--force` | 默认仅清理已完成任务；指定 `--force` 时先取消未完成任务再全部清理 |
{.wide .expand}

### Gremlin 执行命令

| 命令 | 关键选项 | 说明 |
| --- | --- | --- |
| `gremlin-execute` | `-f`/`--file` 或 `-s`/`--script`（互斥必填）、`-a`/`--aliases`、`-b`/`--bindings`、`-l`/`--language`（默认 `gremlin-groovy`） | 同步执行 Gremlin 语句并返回结果 |
| `gremlin-schedule` | `-f`/`--file` 或 `-s`/`--script`（互斥必填）、`-b`/`--bindings`、`-l`/`--language`（默认 `gremlin-groovy`） | 异步提交 Gremlin 任务并立即返回任务 ID |
{.wide .expand}

`--file` 为 UTF-8 编码脚本文件；`--aliases` 与 `--bindings` 格式均为 `key1=value1,key2=value2,...`。

### 备份、恢复与迁移命令

#### `backup`

将图的 Schema 或数据备份到本地磁盘或 HDFS（支持 JSON 与 text 格式）：

- `--format`：`json`（默认）或 `text`。仅 `json` 格式支持后续 `restore`。
- `--all-properties` / `--properties` / `--label`：仅在 `--format text` 时生效；指定 `--label` 时，`--huge-types` 须只包含 `vertex` 或 `edge` 之一。
- `--compress`：默认 `true`。
- `-d`/`--directory`：本地默认 `./{graphName}`，HDFS 默认 `{fs.default.name}/{graphName}`。
- `-t`/`--huge-types`：逗号分隔，`all`（全部 6 类）、`schema`（4 类 Schema）或 `[vertex,edge,vertex_label,edge_label,property_key,index_label]` 组合。
- `-l`/`--log`：日志目录，默认 `./logs`。
- `--retry`：重试次数，默认 `3`。
- `-T`/`--thread-num`：线程数，默认 `Math.min(10, Math.max(4, CPUs / 2))`。
- `-s`/`--split-size`：分块大小，默认且不得小于 `1048576`（1M）。
- `-D`：HDFS 动态参数，如 `-Dfs.default.name=hdfs://localhost:9000`。

当 `--timeout` 小于 `120` 秒时，`backup`（及 `migrate` 的备份阶段）会使用 `120` 秒。

#### `restore`

将 JSON 格式备份恢复至目标图（要求目标图已处于 `RESTORING` 或 `MERGING` 模式）：

- `-d`/`--directory`、`-t`/`--huge-types`、`-l`/`--log`、`--retry`、`-T`/`--thread-num`、`-D`：含义同 `backup`。
- `--clean`：恢复完成后是否删除 `--directory`，默认 `false`。仅在无活动写入器、确认保留数据已不再需要时使用。

> [!WARNING]
> **恢复失败排查**：`restore` 失败时请保留备份并与目标图 Schema 和数据比对，不要盲目重试：
> - 报错 `Failed to read` 可能发生在部分写入已经成功之后。
> - 报错 `The write outcome is unknown` 表示 Server 可能已应用该写入；涉及索引时请先运行 `task-list` 并等待匹配构建完成。
> - 顶点与边批次受重试策略控制，即使未提示未知结果，也应核查已落盘数据。

#### `migrate`

将当前连接的源图迁移到另一个 HugeGraph Server：

- 目标端选项：`--target-graph`（默认 `hugegraph`）、`--target-url`（默认 `http://127.0.0.1:8081`）、`--target-user`、`--target-password`、`--target-timeout`、`--target-trust-store-file`、`--target-trust-store-password`。
- 备份与并发选项：`-d`/`--directory`、`-t`/`--huge-types`、`-l`/`--log`、`--retry`、`-T`/`--thread-num`、`-s`/`--split-size`、`-D`（含义同 `backup`）。
- `-m`/`--graph-mode`：迁移期间目标图模式，`RESTORING`（默认）或 `MERGING`。
- `--keep-local-data`：默认 `false`；仅在迁移**成功且目标图已恢复原模式**后自动清理备份。

> [!WARNING]
> **输出目录独占与迁移失败行为**：
> - `backup`、`dump`、`auth-backup` 与 `migrate` 均会独占占用输出目录（本地与 HDFS 均写入 `.hugegraph-backup` 标记）。`migrate` 要求**专用且为空或不存在**的备份目录；每次迁移或重试请使用新目录，并发任务请使用各自独立的 `--log` 目录。若进程被强杀残留 `.hugegraph-backup`，请更换新目录重试。
> - 若源图备份阶段有分片在重试耗尽后仍失败，`migrate` 会立即中止且不开始向目标图恢复，同时保留已下载分块与 `*_shards` 诊断日志（重新执行会自动清空日志目录中的历史 `*_shards` 文件，重试前请先备份诊断日志或更换 `--log`）。
> - 若目标图处于 **`LOADING`** 模式，迁移会在修改模式或写入前直接中止并保留备份；请等待 Loader 结束后更换新备份目录重试。若进入迁移模式时发生 Server 冲突，也会立即中止且不覆盖模式。
> - 若在**尚未尝试任何写入**前失败，迁移会尝试恢复目标图原有模式并保留备份。
> - 若在**已尝试写入**后失败，目标图可能包含部分数据，迁移会**保留备份**并让目标图**停留在维护模式**。请保持目标图脱离应用流量，核查数据或用保留备份重建独立目标图后，通过 `graph-mode-get` 检查模式并用 `graph-mode-set -m <原模式>` 恢复。若成功后恢复原模式失败，工具会提示预期原模式与保留的备份路径。

#### `schedule-backup`

通过 crontab 周期性执行 `backup -t all`（目前仅支持本地文件系统），写入 `{directory}/{graph}/hugegraph-backup-{yyMMddHHmm}/`：

- `-d`/`--directory`（必填）：相对路径相对于 `hugegraph-tools` 根目录解析；要求父目录 `{directory}` **已存在**，且子目录 `{directory}/{graph}` **尚不存在**（脚本会执行 `mkdir "$graph_dir"`）。
- `--backup-num`：保留最新完成备份的份数，默认 `3`。
- `--interval`：5 字段 Linux crontab 表达式，默认 `"0 0 * * *"`（每天 00:00）。

> [!NOTE]
> - 仅在备份**成功**后才会轮换已完成的 `hugegraph-backup-*` 目录（始终保留刚发布的备份）。
> - 普通失败会在同一图目录下独立保留最多 `--backup-num` 个 `.hugegraph-backup-failed-*` 目录，不计入完成备份配额；中断或未标记的暂存目录需人工检查，不参与轮换。
> - 每个图使用独立的 `.hugegraph-backup-logs` 日志目录，下次运行可能覆盖分片诊断日志，重试前请先备份所需日志。
> - `schedule-backup` 拒绝 `--password` 与 `--trust-store-password`；请在执行时通过启动环境提供 `HUGEGRAPH_PASSWORD` 与 `HUGEGRAPH_TRUST_STORE_PASSWORD`（使用自定义 truststore 或修改内置库密码时同时传入 `--trust-store-file`）。迁移已有定时任务时，先配置运行时凭据，再从 cron 条目中移除密码选项及其参数值（旧条目中的显式选项优先级更高）。

#### `dump`

将整张图的顶点和边导出（默认使用 `JsonFormatter`，输出 `vertex vertex-edge1 vertex-edge2...`）。如需自定义格式，可在 `hugegraph-tools/src/main/java/org/apache/hugegraph/formatter` 下继承 `Formatter` 实现类并通过 `-f` 指定：

- `-f`/`--formatter`：默认 `JsonFormatter`。
- `-d`/`--directory`、`-l`/`--log`、`--retry`、`-T`/`--thread-num`、`-s`/`--split-size`、`-D`：含义同 `backup`。

### 认证数据备份与恢复

| 命令 | 关键选项 | 说明 |
| --- | --- | --- |
| `auth-backup` | `-t`/`--types`、`--directory`（无 `-d` 短写）、`--retry`（默认 `3`）、`-D` | 备份认证数据；默认本地 `./auth-backup-restore`，HDFS `{fs.default.name}/auth-backup-restore` |
| `auth-restore` | `-t`/`--types`、`--directory`（无 `-d` 短写）、`--retry`（默认 `3`）、`--strategy`（`stop`/`ignore`，默认 `stop`）、`--init-password`、`-D` | 恢复认证数据；当 `--types` 包含 `user` 时必须指定 `--init-password` |
{.wide .expand}

`--types` 可取 `all` 或 `[user, group, target, belong, access]` 的逗号分隔组合。包含 `belong` 时须同时包含 `user` 与 `group`；包含 `access` 时须同时包含 `group` 与 `target`。

### 旧版 Server / Studio 部署（历史版本）

> [!WARNING]
> 此处命令仅适用于早期历史版本（Server `0.6.1~0.10.4` 与 Studio `0.6.1~0.10.0`），不支持当前版本的 HugeGraph Server 或 Hubble。
> 新部署请参考 [Server 快速上手](/cn/docs/quickstart/hugegraph/hugegraph-server/) 与 [Hubble 快速上手](/cn/docs/quickstart/toolchain/hugegraph-hubble/)。

| 命令 | 关键选项 | 说明 |
| --- | --- | --- |
| `deploy` | `-v`（必填）、`-p`（必填）、`-m`（未安装/缓存包必填）、`-u`（可选，须为 HTTPS） | 下载、校验并安装部署对应版本的 Server 与 Studio |
| `clear` | `-p`（必填） | 清理 Server 与 Studio 目录和 tar 包（进程运行中会拒绝，删除前逐项确认） |
| `start-all` | `-v`（必填）、`-p`（必填） | 一键启动已安装的 Server 与 Studio |
| `stop-all` | — | 一键关闭 Server 与 Studio |
{.wide .expand}

`deploy` 校验与下载规则：
- `-v` 须为 `bin/version-map.yaml` 列出的版本（`0.6`、`0.7`、`0.8`、`0.9`、`0.10`）；`-p` 解析后的安装路径不得包含空白字符（旧版启动脚本限制）。
- 对尚未安装的包（**含本地已缓存压缩包**），必须通过 `-m` 提供可信的 `sha256sum` 格式 SHA-256 清单文件（使用精确归档文件名），并在解压任一包之前同时校验 Server 与 Studio。
- 默认下载前缀分别指向 Server 的 `https://github.com/apache`（`apache/hugegraph`）与 Studio 的 `https://github.com/hugegraph`（`hugegraph/hugegraph-studio`）。
- 指定 `-u` 时必须使用 **HTTPS** 镜像前缀，该前缀会同时用于两个包并写入 `~/hugegraph-download-url-prefix`；下载通过 curl 执行并启用证书校验与 HTTPS 重定向。
- `deploy`、`start-all`、`clear` 与 `stop-all` 直接转交至 `bin/*.sh` 脚本，全局选项与环境变量对它们不生效。

> [!DETAILS]- 查看完整实时 CLI 帮助
>
> 为避免文档与源码参数列表漂移，请以当前安装包输出的实时帮助为准：
>
> ```bash
> bin/hugegraph help
> bin/hugegraph help <subcommand>
> ```

### 常用命令示例

#### 1. 执行 Gremlin

```bash
# 同步执行 Gremlin
./bin/hugegraph --url http://127.0.0.1:8080 --graph hugegraph gremlin-execute --script 'g.V().count()'

# 异步执行 Gremlin
./bin/hugegraph --url http://127.0.0.1:8080 --graph hugegraph gremlin-schedule --script 'g.V().count()'
```

#### 2. 查看异步任务

```bash
./bin/hugegraph --url http://127.0.0.1:8080 --graph hugegraph task-list
./bin/hugegraph --url http://127.0.0.1:8080 --graph hugegraph task-list --limit 5
./bin/hugegraph --url http://127.0.0.1:8080 --graph hugegraph task-list --status success
```

#### 3. 图模式查看与设置

```bash
./bin/hugegraph --url http://127.0.0.1:8080 --graph hugegraph graph-mode-set -m RESTORING
./bin/hugegraph --url http://127.0.0.1:8080 --graph hugegraph graph-mode-get
./bin/hugegraph --url http://127.0.0.1:8080 --graph hugegraph graph-list
```

#### 4. 清理图

```bash {class="td-code-command" lineNos=false}
./bin/hugegraph --url http://127.0.0.1:8080 --graph hugegraph graph-clear -c "I'm sure to delete all data"
```

#### 5. 图备份与周期备份

```bash
# 单次全量备份
./bin/hugegraph --url http://127.0.0.1:8080 --graph hugegraph backup -t all --directory ./backup-test

# 注册周期备份（父目录须已存在且子目录 ./backup/hugegraph 尚不存在；鉴权密码须在启动环境中通过 HUGEGRAPH_PASSWORD 提供）
mkdir -p ./backup
./bin/hugegraph --url http://127.0.0.1:8080 --graph hugegraph schedule-backup -d ./backup --interval "*/2 * * * *"
```

#### 6. 图恢复

```bash
# 1. 设置图模式
./bin/hugegraph --url http://127.0.0.1:8080 --graph hugegraph graph-mode-set -m RESTORING

# 2. 恢复图
./bin/hugegraph --url http://127.0.0.1:8080 --graph hugegraph restore -t all --directory ./backup-test

# 3. 恢复图模式
./bin/hugegraph --url http://127.0.0.1:8080 --graph hugegraph graph-mode-set -m NONE
```

#### 7. 图迁移

```bash {class="td-code-command" lineNos=false}
./bin/hugegraph --url http://127.0.0.1:8080 --graph hugegraph migrate --target-url http://127.0.0.1:8090 --target-graph hugegraph
```

> [!NOTE]
> 若迁移在源图备份阶段失败，`migrate` 会立即中止且不对目标图做任何变更写入；若在已尝试恢复写入后失败，目标图会保持维护模式并保留备份。
> 排查时请结合 `./logs/` 下的 `*_shards` 诊断文件与目标图 `graph-mode-get` 状态，重试时务必使用全新的备份目录。
