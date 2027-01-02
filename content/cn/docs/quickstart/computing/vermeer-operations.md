---
title: "Vermeer 运维与安全"
linkTitle: "Vermeer 运维"
weight: 4
description: "Vermeer 集群鉴权、Token 文件与轮换、Worker 就绪诊断、调度启停、健康遥测与 Hubble 集成运维指南。"
---

本指南面向运行 **Vermeer Master / Worker** 集群的运维人员，说明凭证与权限边界、就绪判定语义、遥测快照、常见降级原因及与 Hubble 的集成方式。

## 鉴权与凭证边界

| 场景 | 所需凭证与权限 | 配置位置 |
| --- | --- | --- |
| **集群健康采集（`/api/v1/admin/cluster`）** | Vermeer **管理员**服务 Token（`Authorization: Bearer <admin-token>`） | Hubble：`operations.vermeer.address` + `operations.vermeer.token_file` |
| **图加载 / 重载与 `/api/v1/admin/*`** | Vermeer **管理员** Token | 运维脚本、Helm Secret 或 `vermeer.token_file` |
| **直连 OLAP 分析任务（`/api/v1/tasks/*`）** | GraphSpace 作用域 Token | Hubble：`vermeer.url` + GraphSpace 级 `vermeer.token_file` |
| **从 HugeGraph Server 加载图** | 具备读取目标图权限的 HugeGraph 凭据 | 任务参数 / Server 认证配置 |
{.wide .expand}

> [!WARNING]
> - 切勿将管理员 Token 混用或暴露给仅需发起分析任务的普通调用方或浏览器端。
> - **Token 轮换**：使用文件化凭证更新 Token 后，同步更新依赖服务（如 Hubble `operations.vermeer.token_file` / `vermeer.token_file`）并重启或触发重连，随后提示 UI 用户重新登录。
> - **Master/Worker 版本一致**：Master 会拒绝版本不匹配的 Worker，升级时必须同步滚动 Master 与全部 Worker 镜像。

## 健康检查与就绪判定语义

调用管理员遥测接口检查集群整体状态：

```bash
curl -H "Authorization: Bearer <admin-token>" \
  http://localhost:6688/api/v1/admin/cluster
```

```text
  Master 状态：http_ready + initialized + service_online
  Worker 状态：registered + connection_ready
               + load_stream_ready + compute_stream_ready + superstep_stream_ready

  汇总判定：
     ╭──────────────────────────────────────────────────────╮
     │  Master 就绪 且 至少 1 个 Worker 且 全部 Worker 就绪  │
     ╰─────────────────────────┬────────────────────────────╯
                  ╭────────────┴────────────╮
                 是                        否
                  ▼                         ▼
             status = UP            status = DEGRADED
                                    (reason: master_initializing /
                                     service_offline / no_workers /
                                     workers_not_ready)
```

- **仅注册不等于就绪**：Worker 必须同时连接 Master 并使 `load`、`compute`、`superstep` 三个任务流均处于 ready 状态。
- **`metric_status` 字段**：返回 `availability`（`AVAILABLE`、`UNAVAILABLE` 或 `UNSUPPORTED`）、`observed_at` 与可选 `reason`；Worker 遥测在管理器锁外使用 **800 ms** 截止时间，超时不影响就绪判定本身。
- **Worker 可用性诊断**：可调用 `/api/v1/workers/availability` 查看单个 Worker 不可调度或异常的具体原因。

## 常见运维操作

1. **暂停 / 恢复任务调度**：维护期间调用管理员接口 `/api/v1/admin/scheduler/dispatch/pause` 暂停派发新任务，完成后调用 `/api/v1/admin/scheduler/dispatch/resume` 恢复。
2. **WorkerGroup 资源隔离**：通过 `/api/v1/admin/workers/alloc/:worker_group`（可细化到 `:space_name` 或 `:graph_name`）控制租户或图专属的计算节点池。
3. **内存阈值保护**：通过 `/api/v1/admin/threshold/memory` 检查或调整节点内存保护阈值，避免大图计算 OOM。
4. **安全停止脚本**：`1.8.0` 起停止脚本不再按主机级进程名批量终止进程，请按安装目录与 PID 安全启停。

## 相关文档

- [Vermeer 快速入门](/cn/docs/quickstart/computing/hugegraph-vermeer/)
- [Vermeer REST API 参考](/cn/docs/clients/restful-api/vermeer/)
- [OLAP 算法目录](/cn/docs/quickstart/computing/olap-algorithms/)
- [Hubble 与 HStore 集成运维](/cn/docs/quickstart/toolchain/visualization/hugegraph-hubble-hstore/)
