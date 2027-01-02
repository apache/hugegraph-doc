---
title: "下载 Apache HugeGraph"
linkTitle: "Download"
weight: 2
search_keywords: [HugeGraph 下载, 发布包, SHA512]
search_boost: 3
---

> [!NOTE]
> - 推荐使用已发布的软件包。当前 Server 与 Toolchain `master` 主线统一使用 **Java 17**；历史版本 Server 1.7.0 建议使用 Java 11（其他 JDK 支持范围见 [Server 启动指南](/cn/docs/quickstart/hugegraph/hugegraph-server/#21-安装-java-11-jdk-11)）。AI、Vermeer 等组件的运行环境请按各自版本的快速入门核对。
> - 验证下载版本，请使用相应的哈希（SHA512）、签名和 [项目签名验证 KEYS](https://downloads.apache.org/hugegraph/KEYS)。
> - 检查哈希（SHA512）、签名的说明在 [版本验证](/cn/docs/contribution-guidelines/validate-release/) 页面，也可参考 [ASF 验证说明](https://www.apache.org/dyn/closer.cgi#verify)。
> - 主要发布组件通常保持版本号同步，引用 `client/loader/hubble/common` 等 Maven 依赖前请核对对应发布包的实际版本，依赖示例可参考 [Maven 示例](https://github.com/apache/hugegraph-toolchain#maven-dependencies)。
> - 兼容说明：HugeGraph 于 2026 年 1 月毕业后，下载路径已从 `/incubator/hugegraph` 迁移到 `/hugegraph`。历史版本的发布文件名可能仍包含 `-incubating-`。
> - 从源码构建请参考 [编译构建说明](/cn/docs/quickstart/hugegraph/hugegraph-server/)。

文件名中的 `src` 表示源码包，需要按对应组件的指南编译，不能直接按二进制包的目录执行启动脚本。源码主线可能包含尚未发布的配置和接口；使用下表中的发布包或指定版本的容器镜像时，应核对文档里的适用版本说明。

## 最新版本

{{< asf-downloads latest >}}

---

## 归档版本

早期已归档的历史发布包也可在 [ASF Archive 目录](https://archive.apache.org/dist/hugegraph/)查阅。

> [!DETAILS]- 历史版本运行时说明
> 1. 请大家尽早迁移到最新 Release 版本，社区不再维护 `1.0.0` 前的旧版本（非 ASF 版本）。
> 2. `1.3.0` 是最后一个兼容 Java 8 的主版本，低版本 Java 存在潜在安全风险与性能影响。
> 3. 从 `1.5.0` 开始需要 Java 11 运行时环境；当前 `master`（1.8.0+）需要 Java 17。

{{< asf-downloads archived >}}
