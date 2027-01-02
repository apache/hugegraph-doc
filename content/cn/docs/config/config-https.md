---
title: "配置 HugeGraphServer 使用 https 协议"
linkTitle: "配置 HTTPS"
weight: 4
---

## 概述

HugeGraphServer 默认使用的是 http 协议，可以配置成 https。

> [!CAUTION]
> **HTTPS 只是纵深防御的一层，部署方是系统安全第一责任人**
>
> HTTPS 仅保护传输链路，不限制调用者身份与权限。请按**最小化信任原则**将 HTTPS 与 [Server 认证与授权](/cn/docs/config/config-authentication/)、IP 白名单、最小权限授权、防火墙/内网隔离及 `audit-*.log` 审计日志保护**组合使用**，严禁把未受控端口直接暴露到公网。若由反向代理终结 TLS，必须同时限制直连 Server 后端端口的网络访问。详见 [安全公告](/cn/docs/guides/security/)。

> [!WARNING]
> **生产环境使用专用服务端证书**
>
> 当 `restserver.url` 使用 `https` 且默认的 `conf/hugegraph-server.keystore` 不存在时（无论是否配置了自定义 `ssl.keystore_file`），启动脚本会下载共享的演示 keystore，其密码为公开值 `hugegraph`。生产环境必须使用专用证书和 keystore 密码，并限制私钥文件的读取权限。

## 服务端配置

修改 conf/rest-server.properties 配置文件，将 restserver.url 的 schema 部分改为 https。

```ini
# 将协议设置为 https
restserver.url=https://127.0.0.1:8080
# 服务端 keystore 文件路径，当协议为 https 时该默认值自动生效，可按需修改此项
ssl.keystore_file=conf/hugegraph-server.keystore
# 服务端 keystore 文件密码，当协议为 https 时该默认值自动生效，可按需修改此项
ssl.keystore_password=******
```

由于 keystore 文件没有声明许可证，发行包中并不包含它。当 `restserver.url` 以 `https` 开头而 `conf/hugegraph-server.keystore`
不存在时，`bin/start-hugegraph.sh` 会在启动前从 hugegraph-doc 仓库的 `binary-1.5` 分支下载该文件，其密码为 `hugegraph`。
这两项都是 `ssl.keystore_file` 和 `ssl.keystore_password` 的默认值，用户可以生成自己的 keystore 文件及密码，然后修改这两个配置项。

## 客户端配置

### 在 HugeGraph-Client 中使用 https

在构造 HugeClient 时传入 https 相关的配置，代码示例：

```java
String url = "https://localhost:8080";
String graphName = "hugegraph";
HugeClientBuilder builder = HugeClient.builder(url, graphName);
// 客户端 keystore 文件路径
String trustStoreFilePath = "hugegraph.truststore";
// 客户端 keystore 密码
String trustStorePassword = "******";
builder.configSSL(trustStoreFilePath, trustStorePassword);
HugeClient hugeClient = builder.build();
```

> 注意：HugeGraph-Client 在 1.9.0 版本以前是直接以 new 的方式创建，并且不支持 https 协议，在 1.9.0 版本以后改成以 builder 的方式创建，并支持配置 https 协议。

### 在 HugeGraph-Loader 中使用 https

启动导入任务时，在命令行中添加如下选项：

```bash
# https
--protocol https
# 客户端证书文件路径，当指定 --protocol 为 https 时，默认值 conf/hugegraph.truststore 自动生效，可按需修改
--trust-store-file {file}
# 客户端证书文件密码，当指定 --protocol 为 https 时，默认值 hugegraph 自动生效，可按需修改
--trust-store-password {password}
```

hugegraph-loader 的 conf 目录下已经放了一个默认的客户端证书文件 hugegraph.truststore，其密码是 hugegraph。

### 在 HugeGraph-Tools 中使用 https

执行命令时，在命令行中添加如下选项：

```bash
# 客户端证书文件路径，当 url 中使用 https 协议时，默认值 conf/hugegraph.truststore 自动生效，可按需修改
--trust-store-file {file}
# 客户端证书文件密码，当 url 中使用 https 协议时，默认值 hugegraph 自动生效，可按需修改
--trust-store-password {password}
# 执行迁移命令时，当 --target-url 中使用 https 协议时，默认值 conf/hugegraph.truststore 自动生效，可按需修改
--target-trust-store-file {target-file}
# 执行迁移命令时，当 --target-url 中使用 https 协议时，默认值 hugegraph 自动生效，可按需修改
--target-trust-store-password {target-password}
```

> [!NOTE]
> 当传入自定义 `--trust-store-file`（或 `--target-trust-store-file`）时，Tools 要求同时提供对应的密码参数；若 `--url` 使用 HTTP 而非 HTTPS，传入 `--trust-store-file` / `--trust-store-password` 会被拒绝；若 `--target-url` 使用 HTTP 而非 HTTPS，传入 `--target-trust-store-file` / `--target-trust-store-password` 会被拒绝。

hugegraph-tools 的 conf 目录下已经放了一个默认的客户端证书文件 hugegraph.truststore，其密码是 hugegraph。

## 如何生成证书文件

本部分给出生成证书的示例，如果默认的证书已经够用，或者已经知晓如何生成，可跳过。

<span id="服务端"></span>

1. **生成服务端私钥并导入 keystore**（`server.keystore` 供服务端使用，保存私钥）：

   ```bash
   keytool -genkey -alias serverkey -keyalg RSA -keystore server.keystore
   ```

   过程中按需填写描述信息（默认证书使用 `hugegraph`、`BJ`、`CN`）。

1. **导出服务端证书**（`server.crt`）：

   ```bash
   keytool -export -alias serverkey -keystore server.keystore -file server.crt
   ```

1. <span id="客户端"></span>**导入客户端信任库**（`client.truststore` 供客户端使用，保存受信任的证书）：

   ```bash
   keytool -import -alias serverkey -file server.crt -keystore client.truststore
   ```
{.steps}
