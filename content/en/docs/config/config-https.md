---
title: "Configuring HugeGraphServer to Use HTTPS Protocol"
linkTitle: "Config HTTPS"
weight: 4
---

## Overview

HugeGraphServer uses HTTP by default and can be configured to use HTTPS.

> [!CAUTION]
> **HTTPS is only one layer of defense in depth; deployers are the first line of responsibility for security**
>
> HTTPS protects transport, but it does not restrict caller identity or permissions. Follow **Zero Trust / Least Privilege** and combine HTTPS with
> [Server authentication and authorization](/docs/config/config-authentication/), an IP allowlist, least-privilege grants, firewall or private network
> isolation, and protection of `audit-*.log` files. Never expose uncontrolled ports directly to the public network. If a reverse proxy terminates TLS,
> also restrict direct network access to the Server backend port. See the [security guide](/docs/guides/security/).

> [!WARNING]
> **Use a dedicated Server certificate in production**
>
> When `restserver.url` uses HTTPS and the default `conf/hugegraph-server.keystore` is missing, even if a custom `ssl.keystore_file` is configured, the script downloads a shared demonstration keystore with the public password `hugegraph`. Use a dedicated certificate and keystore password in production, and restrict read access to private-key files.

## Server Configuration

Modify the `conf/rest-server.properties` configuration file and change the schema part of `restserver.url` to `https`.

```ini
# Set the protocol to HTTPS
restserver.url=https://127.0.0.1:8080
# Server keystore file path. This default value is automatically effective when using HTTPS, and you can modify it as needed.
ssl.keystore_file=conf/hugegraph-server.keystore
# Server keystore file password. This default value is automatically effective when using HTTPS, and you can modify it as needed.
ssl.keystore_password=******
```

The keystore file is not shipped inside the distribution, because it carries no license declaration. When `restserver.url`
starts with `https` and `conf/hugegraph-server.keystore` is missing, `bin/start-hugegraph.sh` downloads it from the
`binary-1.5` branch of the hugegraph-doc repository before starting the server. The password of that file is `hugegraph`.
Both values are the defaults of `ssl.keystore_file` and `ssl.keystore_password`; users can generate their own keystore
file and password and then change the two options.

## Client Configuration

### Using HTTPS in HugeGraph-Client

When constructing a HugeClient, pass the HTTPS-related configurations. Here's an example in Java:

```java
String url = "https://localhost:8080";
String graphName = "hugegraph";
HugeClientBuilder builder = HugeClient.builder(url, graphName);
// Client keystore file path
String trustStoreFilePath = "hugegraph.truststore";
// Client keystore password
String trustStorePassword = "******";
builder.configSSL(trustStoreFilePath, trustStorePassword);
HugeClient hugeClient = builder.build();
```

> Note: Before version 1.9.0, HugeGraph-Client was created directly using the `new` keyword and did not support the HTTPS protocol. Starting from version 1.9.0, it changed to use the builder pattern and supports configuring the HTTPS protocol.

### Using HTTPS in HugeGraph-Loader

When starting an import task, add the following options in the command line:

```bash
# HTTPS
--protocol https
# Client certificate file path. When specifying --protocol as https, the default value conf/hugegraph.truststore is automatically used, and you can modify it as needed.
--trust-store-file {file}
# Client certificate file password. When specifying --protocol as https, the default value hugegraph is automatically used, and you can modify it as needed.
--trust-store-password {password}
```

Under the `conf` directory of hugegraph-loader, there is already a default client certificate file named `hugegraph.truststore`, and its password is `hugegraph`.

### Using HTTPS in HugeGraph-Tools

When executing commands, add the following options in the command line:

```bash
# Client certificate file path. When using the HTTPS protocol in the URL, the default value conf/hugegraph.truststore is automatically used, and you can modify it as needed.
--trust-store-file {file}
# Client certificate file password. When using the HTTPS protocol in the URL, the default value hugegraph is automatically used, and you can modify it as needed.
--trust-store-password {password}
# When executing migration commands and using the --target-url with the HTTPS protocol, the default value conf/hugegraph.truststore is automatically used, and you can modify it as needed.
--target-trust-store-file {target-file}
# When executing migration commands and using the --target-url with the HTTPS protocol, the default value hugegraph is automatically used, and you can modify it as needed.
--target-trust-store-password {target-password}
```

> [!NOTE]
> A custom `--trust-store-file` or `--target-trust-store-file` requires its corresponding password option.
> Tools rejects `--trust-store-*` options when `--url` uses HTTP, and rejects `--target-trust-store-*` options when `--target-url` uses HTTP.

Under the `conf` directory of hugegraph-tools, there is already a default client certificate file named `hugegraph.truststore`, and its password is `hugegraph`.

## How to Generate Certificate Files

This section provides an example of generating certificates. If the default certificate is sufficient or if you already know how to generate certificates, you can skip this section.

<span id="server"></span>

1. **Generate the server private key and import it into the server keystore** (`server.keystore` contains the private key):

   ```bash
   keytool -genkey -alias serverkey -keyalg RSA -keystore server.keystore
   ```

   Enter the requested details as appropriate; the default certificate uses `hugegraph`, `BJ`, and `CN`.

1. **Export the server certificate** (`server.crt`):

   ```bash
   keytool -export -alias serverkey -keystore server.keystore -file server.crt
   ```

1. <span id="client"></span>**Import the certificate into the client truststore** (`client.truststore` holds trusted certificates):

   ```bash
   keytool -import -alias serverkey -file server.crt -keystore client.truststore
   ```
{.steps}
