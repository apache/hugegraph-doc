---
title: "RocksDB 快照恢复与中断重试"
linkTitle: "RocksDB 快照恢复"
weight: 3
description: "单机 RocksDB 快照恢复的 pending 标记、检查点与 WAL 身份校验、安全重试边界及常见故障处理。"
---

本指南说明单机 **RocksDB** 快照恢复被 I/O 故障或进程中断打断后的安全重试机制、文件身份约束与处理步骤。

> [!NOTE]
> 单机 RocksDB 快照恢复协议**不提供** HStore 多分区恢复，也不保证跨多张图所有数据库的原子恢复。HStore 升级与多分区备份请参见 [HStore GraphID 升级与恢复](/cn/docs/guides/hstore-graphid-upgrade/)。

## 中断恢复的工作机制

![RocksDB 快照恢复与安全重试示意图](/images/docs/diagrams/rocksdb-snapshot-recovery.gif)

```text
  恢复开始前的安全边界：

  源 Checkpoint ──┬──► 写入同级标记 <data-path>.resume-pending
                  │      (记录源检查点、WAL 路径、代数与 SHA-256 校验和)
                  │
                  └──► 持有同级锁 <data-path>.resume-lock
                         (序列化协同打开与恢复，禁止手动删除)

  若中途发生 I/O 失败或进程中断：

                  ╭──────────────────────────────────╮
                  │  保持现场：保留 Checkpoint、     │
                  │  .resume-pending 与原 WAL 路径   │
                  ╰─────────────────┬────────────────╯
                                    │
                                    ▼
                        修复磁盘空间 / 权限 / 挂载
                                    │
                                    ▼
                      使用同一运行包与配置重新打开数据库
                                    │
                 ╭──────────────────┴──────────────────╮
                 ▼                                     ▼
        校验通过：自动重试安装               元数据损坏 / WAL 变更 /
        成功后清理标记与暂存                 身份不符：立即停止并保留现场
```

## 安全重试步骤

在开始恢复前，先停止图请求、后台任务并关闭所有已打开的查询迭代器（恢复锁只协调数据库打开与文件安装，不会自动排空业务请求）。

1. **保留全部现场文件**：发生失败后，完整保留源 Checkpoint 目录、`<data-path>.resume-pending`、`<data-path>.resume-staging-<operation>`、`<data-path>.resume-lock` 与原始 WAL 路径。**切勿删除 `.resume-pending` 绕过保护，也切勿删除 `.resume-lock` 强行打开数据库。**
2. **排查并修复底层故障**：恢复磁盘空间、权限或挂载状态，且**不要改变**挂载布局、父目录身份或 WAL 符号链接配置。
3. **关闭残留会话**：若失败的恢复已关闭底层原生句柄，通过正常 close 释放剩余 Store 会话；若是 native close 本身失败，先停止进程再重新启动，不要在同一进程中并发重试打开。
4. **使用相同版本与配置重启**：用产生该 pending 记录的同一版本发行包和配置重新打开数据库，启动流程会自动校验 SHA-256 校验和并重试尚未完成的安装。
5. **确认清理完成**：原生数据库成功重新打开后，系统会自动清除 `.resume-pending` 并清理本次操作的暂存目录与非保留 Checkpoint 副本。
{.steps}

## 关键目录、挂载与身份约束

| 约束项 | 要求与说明 |
| --- | --- |
| **挂载层级** | 挂载父级数据根目录（如 `rocksdb-data`），**不要**将单个库目录（如 `data/g`）直接作为独立挂载点或 bind mount。 |
| **符号链接** | 数据库目录本身不能是符号链接（可将稳定别名放在父目录上）；WAL 路径不要将 `..` 与数据目录内的符号链接混用。 |
| **检查点身份** | 每次非消费式恢复都会创建唯一 Checkpoint 目录并绑定底层文件身份；不要把 Checkpoint 复制到别处再拷回，否则可能改变文件身份导致拒绝恢复。 |
| **同目录硬链接** | `.resume-pending` 原子发布要求数据目录父文件系统支持同目录硬链接；不支持时会在改动活数据前失败。 |
| **Linux 持久性边界** | Linux 上会在替换活数据前与删除标记后执行父目录 sync；其他平台保持既有文件系统行为。该顺序不替代跨掉电的完整备份验证。 |
| **版本升级边界** | 若存在未完成的旧版本 `.resume-pending` 记录（如缺少校验和），必须先用**原版本**完成恢复后再升级，切勿手工补算校验和。 |
{.wide .expand}

> [!WARNING]
> **切勿并发访问**：旧版本二进制或无关进程不遵守 `.resume-lock` / `.resume-pending` 协议，严禁同时访问正在执行恢复的 RocksDB 数据目录。

## 相关文档

- [RocksDB 后端配置](/cn/docs/config/config-backend-rocksdb/)
- [备份与恢复](/cn/docs/guides/backup-restore/)
- [上游 `storage-lifecycle.md`](https://github.com/apache/hugegraph/blob/master/docs/storage-lifecycle.md#standalone-snapshot-recovery)
