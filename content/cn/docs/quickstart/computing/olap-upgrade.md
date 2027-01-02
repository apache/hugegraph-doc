---
title: "Computer 与 Vermeer 升级指南"
linkTitle: "计算引擎升级"
weight: 5
description: "从 1.7.0 升级 HugeGraph Computer 与 Vermeer 至 1.8.0 的 Java 17、版本对齐、接口路径、输出类型与凭证变更检查清单。"
---

本指南汇总将 **HugeGraph Computer** 与 **Vermeer** 从 `1.7.0` 升级至 `1.8.0` 时的关键兼容性变更、检查步骤与回退注意事项。

## 1.8.0 核心兼容性变更

| 变更项 | 1.7.0 及以前 | 1.8.0 | 影响与迁移建议 |
| --- | --- | --- | --- |
| **Java 运行时（Computer）** | Java 11 | **Java 17** | 构建与运行时统一升级至 Java 17；HDFS 测试环境需搭配兼容 Java 17 的 Hadoop 3.5.0 |
| **Master / Worker 版本对齐（Vermeer）** | 宽松 | **严格校验** | Master 会拒绝版本不匹配的 Worker，必须同步升级并滚动 Master 与全部 Worker |
| **创建任务 REST 路径（Vermeer）** | 原集合路径 `POST` | **`/api/v1/tasks/create`** | 原任务集合路径 `POST` 返回 HTTP `405`，请更新所有调用方与脚本 |
| **`triangle_count` 回写类型** | `INT` | **`LONG`** | 已有图中若存在 `INT` 类型旧属性键，请提前规划新属性键或目标图迁移 |
| **`cycle_detection`（`boolean`）回写类型** | `TEXT` | **`INT`** | 其余模式（`all`、`limit`）仍为 `STRING`；切换前校验目标 Schema |
| **边 ID 兼容（Computer）** | 仅旧段数 | **4 至 6 段** | `HugeConverter.convertEdgeName` 支持 4–6 段拼接边 ID（不适用于 `1.7.0`） |
| **Token 鉴权与停止脚本（Vermeer）** | 旧格式 / 按进程名强杀 | **文件化凭证 + 版本化 HMAC-SHA256 Token；安全停止** | 切换后更新 Hubble 等依赖服务的 `token_file`，并通知 UI 用户重新登录 |
{.wide .expand}

## 推荐升级步骤

```text
  核查目标图 Schema 与旧属性类型
            │
            ▼
  暂停新任务派发 (/api/v1/admin/scheduler/dispatch/pause)
            │
            ▼
  确认在途任务完成或安全取消 ──► 同步升级 Master 与全部 Worker 镜像 / 运行包
            │
            ▼
  更新 Token 文件与调用方路径 (/api/v1/tasks/create)
            │
            ▼
  校验 /api/v1/admin/cluster == UP ──► 恢复调度派发并跑冒烟计算
```

1. **升级前检查**：确认所有目标图的 `triangle_count` / `cycle_detection` 结果属性键类型；核实所有脚本与客户端均已迁移至 `/api/v1/tasks/create`。
2. **暂停派发并等待收尾**：在 Vermeer 上调用 `/api/v1/admin/scheduler/dispatch/pause`，确认无未完成任务后再停止服务。
3. **同步升级组件**：不要混跑 `1.7.0` 与 `1.8.0` 的 Master/Worker；Computer 部署同步升级至 Java 17 镜像（如 `hugegraph/hugegraph-computer:latest`）。
4. **更新凭证与验证**：若启用 `auth=token`，更新 `operations.vermeer.token_file` 与 GraphSpace 级 `vermeer.token_file`，重启 Hubble 等依赖服务；检查 `/api/v1/admin/cluster` 返回 `status: "UP"` 后恢复派发并运行一次端到端冒烟任务。
{.steps}

## 相关文档

- [OLAP 算法目录](/cn/docs/quickstart/computing/olap-algorithms/)
- [Vermeer 运维与安全](/cn/docs/quickstart/computing/vermeer-operations/)
- [Vermeer REST API 参考](/cn/docs/clients/restful-api/vermeer/)
- [HugeGraph 1.8.0 Release Notes](/cn/docs/changelog/hugegraph-1.8.0-release-notes/)
