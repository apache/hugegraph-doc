---
title: "Loader 恢复与失败重放"
linkTitle: "Loader 恢复与重放"
weight: 2
description: "HugeGraph Loader 的本地文件断点续传（--incremental-mode）、失败重放（--failure-mode）、列式文件偏移恢复与不确定 SUM 更新处理。"
---

本指南说明 HugeGraph Loader 在任务中断、局部失败或写请求结果未知时的安全恢复与重放流程（基于 `apache/hugegraph-toolchain` 最新 `master` 实现）。

![从断点恢复本地导入、重放失败行，或核实结果未知的 SUM 写入并重建未写入的记录](/images/docs/diagrams/loader-recovery-flow.gif)

> [!NOTE]
> 基础映射配置与常规导入用法请参阅 [HugeGraph Loader 指南](/cn/docs/quickstart/toolchain/hugegraph-loader/)。

## 恢复模式总览

```text
  导入任务中断 / 出现失败行
             │
             ├── 正常停机或达读取上限（默认本地输入）
             │     └──► --incremental-mode true（沿原进度目录续传）
             │
             ├── 已写入失败目录（.error / 失败日志）
             │     └──► --failure-mode true（不修改源进度，仅重放失败行）
             │
             └── 日志出现 "SUM update outcome is unknown"
                   └──► 停止重试，核对图数据后从输入与日志重建未生效记录并单独导入
```

## 1. 断点续传（`--incremental-mode true`）

- 适用于默认设置下的本地输入（含 CSV、**ORC 与 Parquet** 按保存偏移量续传，提交 `52bfdaac`）。
- 达读取上限或正常停机后，**移除读取上限参数**，保持映射文件、输入路径、目标图与进度目录完全不变，附加 `--incremental-mode true` 重新执行。
- 强制停机、超时或写结果不确定时，先核对目标图数据状态，切勿盲目续传叠加写入。

## 2. 失败重放（`--failure-mode true`）

- 使用与原始任务**相同的映射文件路径与目标图**，并附加 `--failure-mode true`（也支持最初来自 Kafka 的映射）。
- **不会修改源文件进度**；已成功重放的输入会保留空 `.error` 文件并在下次重放时跳过。
- 为每个目标图使用独立的失败目录，不要设置文件范围或读取上限；实际重放时会拒绝 `--clear-all-data`。

## 3. 处理不确定的 `SUM` 更新

当响应丢失或超时发生时，服务端可能**已经**应用了顶点或边的 `SUM` 累加更新，Loader 会在日志中打印 `SUM update outcome is unknown` 并停止自动重试（提交 `44bdabae`）。

> [!WARNING]
> **切勿直接重跑整个 `SUM` 映射**：在某个映射失败后直接重跑，可能会重复累加已在其他批次中成功写入的 `SUM` 值。

1. **暂停并定位批次**：保留失败目录与 Loader 日志，按每个输入、元素类型与标签在本次运行中的提交顺序号定位受影响批次。
2. **核对实际图状态**：直接查询目标图核实该批记录是否已累加生效。
3. **隔离已完成映射并单独补偿**：将已确认成功的映射标记为 `"skip": true`。注意结果未知的 `SUM` 记录可能**不会写入 `.error` 文件**；请依据原始输入文件与 Loader 日志重建未生效记录集合，再执行单独补偿（仅对明确拒绝写入的失败记录使用 `--failure-mode true` 重放）。
4. **注意 `--batch-failure-fallback` 边界**：对于 `SUM` 更新，只有当服务端明确拒绝整批（而非结果未知）时，才允许回退为单行写入。
{.steps}

## 相关文档

- [HugeGraph Loader 指南](/cn/docs/quickstart/toolchain/hugegraph-loader/)
- [Flink CDC 迁移与运维](/cn/docs/quickstart/toolchain/import/hugegraph-flink-cdc/)
- [上游 `hugegraph-loader/README.md`](https://github.com/apache/hugegraph-toolchain/blob/master/hugegraph-loader/README.md)
