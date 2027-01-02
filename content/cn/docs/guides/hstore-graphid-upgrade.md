---
title: "HStore GraphID 升级与恢复"
linkTitle: "HStore GraphID 升级"
weight: 2
description: "从 HugeGraph 1.7 升级已有 HStore 数据至 1.8 前的离线 GraphID 检查、归属判定、备份与恢复流程。"
---

部分 HugeGraph 1.7 的批量 `PUT` / `MERGE` 路径在尚无 GraphID 映射时，曾使用保留值 `0xFFFE` 写入业务键。HugeGraph 1.8 Store（包括 Raft 回放阶段）会为这些操作分配真实的 GraphID，从而导致既有 `0xFFFE` 行在新映射下不可见；一旦新映射持久化，仅将 Store JAR 回退到 1.7 无法撤销。

> [!NOTE]
> 这是 **HStore 后端**的升级问题。仅含合法已分配 GraphID 的 1.7 数据库或新建空库无需进行键前缀转换。

## 为什么会读不到旧数据

![GraphID 0xFFFE 前缀迁移示意图](/images/docs/diagrams/hstore-graphid-flow.gif)

```text
                  Key               Value
         ┌─────────┬─────────┐
旧数据   │ 0xFFFE  │ suffix  │  →   value
         └────┬────┴────┬────┘        │
           重写前缀    保留          保留
         ┌────▼────┬────▼────┐        ▼
新副本   │ 0x0000  │ suffix  │  →   value
         └─────────┴─────────┘
```

```text
               ╭──────────────────────╮
               │ 是否已证实唯一归属？ │
               ╰──────────┬───────────╯
            ╭─────────────┴─────────────╮
           是                          否
            ▼                           ▼
写入独立副本 → 校验值       立即停止，禁止转换
```

## 标准 1.7 → 1.8 停机与检查顺序

![HStore 1.7 升级到 1.8 标准顺序](/images/docs/diagrams/hstore-upgrade-sequence.gif)

```text
拦截写入 → 保留历史证据 → 停止 Server → 快照全部 voter
  → 停止 Store（确认 JVM 退出） → 停止 PD → 冷备份
  → 离线 GraphID 检查（每台 Store） → 启动 1.8
```

1. **隔离写入并保留完整历史证据**：拦截客户端流量、停止写入方并禁用自动拉起；**在请求快照前**保留写入与删除历史证据（含已删除图与 `DEFAULT/~sys_graph/g` 等系统图），因为新快照可能清理更早的日志证据。
2. **停止 Server 并完成 voter 快照**：记录读基线、路径和投票副本清单后**停止 Server** 并确认退出。趁 1.7 PD 与全部 voter 健康，在每个 voter 上请求并核验新快照（`curl -fsS http://127.0.0.1:8520/test/snapshot` 为异步请求，需等待发布并按分区核对索引、任期和投票成员）。
3. **停止 Store 与 PD 并保留冷备份**：停止全部 Store 并确认每台 JVM 进程已实际退出，再停止 PD 并确认退出。冷备份 PD、每个 Store（数据目录、WAL、Raft 日志与快照）、Server 配置和原始输入。
4. **切勿为刷新快照重启已停止的 1.7 源库**：单纯停机不能证明未开 WAL 的写入已落盘；重启未核实 Raft 尾部的源库或副本可能将快照后的 `MERGE` 重复应用。

## 每台 Store 运行离线只读检查

在 **1.8 Store 发行包根目录**下，使用 **Java 17** 指向已停止 Store 的生效 1.7 配置与**按原始顺序排列**的绝对数据根目录（`hgstore-metadata` 位于首个根目录，不可在根目录间移动）：

```bash
bin/hugegraph-store-check.sh --check \
  --config /srv/hugegraph-store-1.7/conf \
  --data-path /srv/store-data-a,/srv/store-data-b
```

- 检查器读取 `application.yml` 与可选的 `application-pd.yml`，**不启动 Spring**，也不会解析 Docker 的 `SPRING_APPLICATION_JSON` 或环境变量覆盖（例如 Docker 部署的 `HG_STORE_DATA_PATH` 须通过 `--data-path` 显式传入）。
- 若使用 ToplingDB 运行时，须先完成运行时准备与校验，设置 `TOPLINGDB_ROCKSDB_PROVIDER=topling` 并在生效配置中保留 `rocksdb.provider=topling`。
- 禁止对运行中的 Store 执行检查；若完整检查点数据库含 `CURRENT` 但缺失 `LOCK`，需在确认 Store 已停止、禁止自动拉起且已有备份后手工创建空 `LOCK` 再重跑。

| 检查结果 | 含义 | 下一步 |
| --- | --- | --- |
| 退出码 `0`（已检查数据 > 0） | 已检查的持久化数据库和最新快照中未发现保留前缀行或无效映射；仍须逐项核对报告的数据库、快照与元数据是否与原始清单一致 | 确认清单完全匹配并保留备份后，再继续按正常升级流程推进 |
| 退出码 `0`（数据库与快照均为 `0`） | **不算通过**：提供的根目录可能为空或有误 | 核对 `--data-path` 与根目录顺序后重跑 |
| 退出码 `2`（`Legacy GraphID 0xFFFE`） | 报告的数据库/列族含不兼容历史行 | 停止升级，按下方归属表选择恢复路径 |
| 退出码 `2`（`Incomplete GraphID upgrade`） | 存在离线暂存留下的 `INCOMPLETE` 标记 | 保留标记与原始数据，隔离输出并在新副本上重跑 |
| 退出码 `2`（锁/配置/映射/I/O 错误）或其他非零退出码 | 未能确认干净的持久化状态 | 排查报错后重跑，禁止视为通过 |
{.wide .expand}

> [!DETAILS]- 不完整目录（`Incomplete RocksDB directory`）处理边界
> - 若报错指向缺少常规 `CURRENT` 文件的目录，须对照 `hgstore-metadata`、历史日志与兄弟版本核实其角色。
> - `hgstore-metadata` 若不完整，必须从完整匹配备份恢复，切勿移走或伪造 `CURRENT`。
> - 仅当独立确认该目录只是被中断清理的废弃旧版本（而非当前选中库或快照）时，才在停机备份后将其移至所有配置根目录之外的隔离位置并重跑检查。

## 选择恢复路径

切勿假设所有 `0xFFFE` 行都只属于配置里的那一张图——包括 `DEFAULT/~sys_graph/g` 在内的多张图可能共享同一物理命名空间。

| 历史状态 | 支持的处理方式 |
| --- | --- |
| 仅含有效 GraphID 映射，无保留前缀行 | 无需 GraphID 数据转换 |
| 未改动的 1.7 源、单一已证实归属图、voter 齐全且快照无数据尾部 | 评估同集群离线暂存（见上游 `graphid-offline-upgrade.md` 与 `bin/upgrade-graph-id.sh`） |
| 混合前缀、曾尝试升级或历史归属不明 | 保留现场，回溯可信的升级前备份或原始输入；**严禁合并前缀** |
| 不满足离线暂存条件，但可信源仍能完整读取各图业务数据 | 通过 HugeGraph Tools 逻辑导出并恢复至**全新空 1.8 集群** |
| 物理键已被覆盖或删除 | 无法仅靠前缀转换恢复，须依赖其他副本或原始输入 |
{.wide .expand}

## HugeGraph Tools 逻辑导出与恢复

对于已验证可读的业务图（以 `DEFAULT` 图空间为例），可使用与源、目标均兼容的 HugeGraph Tools 导出并恢复到**独立的新空 1.8 集群**（切勿复用源 PD 或 Store 身份）。每次尝试请使用新的空目录，且不要添加 `--clean`。

> [!WARNING]
> **获取导出源前的安全前提**：
> - **原集群必须保持停机**，切勿直接重启原集群，也不要未经检查直接启动备份副本。
> - 启动任何备份副本前，先按 [HStore 后端配置 · 兜底逻辑迁移](/cn/docs/config/config-backend-hstore/) 的条件证明 Raft 日志可安全重放；若快照后的 `MERGE` 可能已落盘或无法证实重放安全，立即停止（环境隔离也无法阻止重复累加）。
> - 仅在确认安全后，将一致备份还原至**隔离主机/容器**（禁止访问原路径、原 PD 与原 Store），保持停写并与独立基线逐项比对数量、ID 与值无误后再执行导出。

1. **导出源图数据**：

   ```bash
   SOURCE_URL=http://source-server:8080
   TARGET_URL=http://target-server:8080
   GRAPH=hugegraph
   BACKUP=/srv/upgrade/backup-attempt-1
   BACKUP_LOG=/srv/upgrade/backup-log-attempt-1
   RESTORE_LOG=/srv/upgrade/restore-log-attempt-1
   VERIFY_BACKUP=/srv/upgrade/verify-attempt-1
   VERIFY_LOG=/srv/upgrade/verify-log-attempt-1

   bin/hugegraph --url "$SOURCE_URL" --graph "$GRAPH" backup \
     --directory "$BACKUP" --log "$BACKUP_LOG" --huge-types all \
     --format json --compress false --thread-num 1
   ```

   即使退出码为 `0`，也须先保存并检查日志与 `*_failed_shards`、`*_timeout_shards`、`*_limit_exceed_shards`（出现任意非空分片记录或 `Failed to write shard` / `Failed to serialize shards` 即停止）。

2. **核验导出清单后切换目标图模式并恢复**：确认备份日志、可读文件与独立基线的顶点/边计数完全一致（含预期为 0 的类型）后执行：

   ```bash
   bin/hugegraph --url "$TARGET_URL" --graph "$GRAPH" graph-mode-set \
     --graph-mode RESTORING &&
   bin/hugegraph --url "$TARGET_URL" --graph "$GRAPH" restore \
     --directory "$BACKUP" --log "$RESTORE_LOG" --huge-types all --thread-num 1
   ```

3. **单独迁移并验证认证数据（按需）**：`--huge-types all` 仅覆盖 6 类图 Schema 与数据（属性键、顶点标签、边标签、索引标签、顶点与边），**不包含**认证数据；若集群启用了鉴权，须使用独立的 `auth-backup` / `auth-restore`（参数详见 [HugeGraph-Tools 文档](/cn/docs/quickstart/toolchain/hugegraph-tools/#认证数据备份与恢复)）：

   ```bash
   AUTH_BACKUP=/srv/upgrade/auth-backup-attempt-1

   # 从可信源导出认证数据（目标若需导入 user，须通过 --init-password 指定初始密码）
   bin/hugegraph --url "$SOURCE_URL" auth-backup \
     --types all --directory "$AUTH_BACKUP"

   # 恢复至目标集群，执行前隐式输入初始密码（禁止空值），执行后核验用户、用户组、目标资源与权限绑定是否与源端一致
   read -r -s -p "初始密码 (INIT_PASSWORD): " INIT_PASSWORD; echo
   : "${INIT_PASSWORD:?INIT_PASSWORD 不能为空}"
   bin/hugegraph --url "$TARGET_URL" auth-restore \
     --types all --directory "$AUTH_BACKUP" \
     --strategy stop --init-password "$INIT_PASSWORD"
   unset INIT_PASSWORD
   ```

   > [!NOTE]
   > **导出与认证迁移边界**：图变量、系统 KV、任务状态、OLAP 状态、运维配置以及非 `DEFAULT` 图空间均不在 `--huge-types all` 与 `auth-backup` 范围内，需单独盘点与恢复（切勿将共享历史系统命名空间当作业务图恢复）；带 TTL 的标签若缺少 `ttl_start_time`，逻辑恢复可能重置其过期计时，需在升级前另行验证。

4. **导出目标图并完成比对与重启验收**：确认 `restore` 输出无失败任务、无失败文件且无 `occurs exception` 后，先从目标图导出，并对照源导出与独立基线核验四类 Schema ID、顶点/边计数、ID、端点、方向、属性、索引查询及冷重启后的读写结果：

   ```bash
   bin/hugegraph --url "$TARGET_URL" --graph "$GRAPH" backup \
     --directory "$VERIFY_BACKUP" --log "$VERIFY_LOG" --huge-types all \
     --format json --compress false --thread-num 1
   ```

5. **验收全部通过后切回 `NONE` 模式**：**仅在**第 4 步的计数、ID、属性值比对、应用查询及冷重启校验全部通过后，再单独执行以下命令恢复正常写入：

   ```bash
   bin/hugegraph --url "$TARGET_URL" --graph "$GRAPH" graph-mode-set \
     --graph-mode NONE
   ```
{.steps}

## 相关文档

- [HStore 部署与运行](/cn/docs/quickstart/hugegraph/hugegraph-hstore/)
- [HStore 后端配置与离线转换细则](/cn/docs/config/config-backend-hstore/)
- [上游 `graphid-upgrade.md`](https://github.com/apache/hugegraph/blob/master/docs/graphid-upgrade.md)
- [上游 `graphid-offline-upgrade.md`](https://github.com/apache/hugegraph/blob/master/hugegraph-store/docs/graphid-offline-upgrade.md)
