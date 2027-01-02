---
title: "HugeGraph Server Quick Start"
linkTitle: "Install/Build HugeGraph Server"
weight: 1
search_keywords: [HugeGraph Server, server quickstart, graph database]
search_boost: 1.7
aliases:
  - /docs/quickstart/hugegraph-server/
---

## 1 HugeGraph Server Overview

`apache/hugegraph` is the main repository for the HugeGraph graph database. Its top-level modules include `hugegraph-server`, `hugegraph-pd`, and `hugegraph-store`. This page describes the `hugegraph-server` module and the service it runs.

The `hugegraph-server` module contains `hugegraph-core`, `hugegraph-api`, `hugegraph-dist`, and storage adapters. Core implements the property graph model, transactions, and TinkerPop interfaces. API provides the HTTP service and delegates client requests to Core. Graph data is stored in RocksDB (the default standalone backend), HStore (distributed), or HBase.

> [!WARNING]
> **Version scope**: This guide distinguishes between official releases and the development master branch. For official installations, use official release archives (such as 1.7.0 or the upcoming 1.8.0). Source builds, default configurations, and startup behaviors follow the `apache/hugegraph` master branch (currently targeting 1.8.0). A master build is not an ASF release artifact, even if its version number matches a release. Supported storage backends include RocksDB, HStore, and HBase; see [1.5.x documentation](https://github.com/apache/hugegraph-doc/blob/release-1.5.0/content/en/docs/quickstart/hugegraph/hugegraph-server.md) for deprecated legacy backends.

> Naming: `HugeGraph` means the overall project or main repository, `hugegraph-server` is its Server module, and `HugeGraphServer` is the Java service class. Server below means the running graph database service.

```mermaid
flowchart TD
    A{Choose installation source}
    A -->|Release| R["HugeGraph 1.7.0 archive"]
    R --> V[Verify SHA-512]
    V --> X[Extract and use bundled configuration]
    A -->|Development| M["master source"]
    M --> B["mvn package -DskipTests"]
    B --> C[Check RocksDB configuration in conf/graphs]
    C --> I[bin/init-store.sh]
    I --> S["bin/start-hugegraph.sh -p true"]
    S --> Q["Request /versions and graph vertices"]
```


The map uses short labels for the repository modules described above. `server`, `core`, `api`, `dist`, `pd`, and `store` refer to the corresponding
`hugegraph-` modules; `dist` packages the distribution.

```markmap
---
markmap:
  levelGap: 40
---
# HugeGraph
## server
- core
- api
- dist
## pd
## store
```

## 2 Dependency for Building/Running

<span id="21-install-java-11-jdk-11"></span>

### 2.1 Install Java 17 (JDK 17)

For HugeGraph 1.8.0, **Java 17** is the only supported Java version for both builds and runtime (Server, PD, and Store).
Building from source requires **Maven 3.6.3+**.
**1.7.0 is the last release supporting Java 11.**

Server and Store enable Groovy script policies (`policy`) by default regardless of `-s`.
Upgrading existing clients or scripts? See [Upgrade Gremlin scripts for 1.8.0](/docs/guides/security/#groovy-script-policies).

**Before continuing, run `java -version` to confirm your JDK version.**

> [!NOTE]
> **TinkerPop 3.8.1 Compatibility & Key Changes**
>
> HugeGraph 1.8.0 upgrades to TinkerPop 3.8.1 and Groovy 4.0.25. Use the Gremlin configuration files bundled with Server.
>
> - **Serializer Packages**: Driver serializer classes moved from `org.apache.tinkerpop.gremlin.driver.ser` to `org.apache.tinkerpop.gremlin.util.ser`.
>   Keep HugeGraph registries.
> - **Graph.Features**: `supportsUniformListValues()` returns `false` for properties.
>   Schema `valueList()`/`LIST` properties remain supported without rewriting existing data.
> - **Traversal Multiplicity**: Mid-traversal scans retain input multiplicity (e.g. for 3 vertices, `g.V().V().count()` returns `9L`).
> - **Date & Time Types**: `DATE` properties accept `OffsetDateTime` for writes and indexed equality/range queries (instant normalized to milliseconds).
> - **Filtering Behavior**: `P.typeOf()` runs as a local filter; count filtering applies range optimizations only when predicate branches are provably safe.

```yaml {tab="GraphBinary (Recommended)"}
# Bundled Driver and Console default to GraphBinary V1
# - Schema results are standard maps
# - Blob values are binary (including inside returned elements)
serializer:
  className: org.apache.tinkerpop.gremlin.util.ser.GraphBinaryMessageSerializerV1
  config:
    builder: org.apache.hugegraph.io.HugeGraphTypeSerializerRegistryBuilder
    ioRegistries: [org.apache.hugegraph.io.HugeGraphIoRegistry]
```

```yaml {tab="GraphSON (HTTP / Legacy)"}
# Default HTTP JSON uses untyped GraphSON V1
# - Preserves the legacy Tree key/value array structure
# - Typed GraphSON V1 is disabled for security (typed V2/V3 remain available for simple values and IDs)
# - graph.schema() returns property keys, vertex labels, edge labels, and index labels
```

> [!TIP]
> For complete Gremlin syntax rewrites, compatibility requirements, and reference tables, see the
> [1.8 Gremlin & TinkerPop Migration Guide](../../guides/gremlin-migration-3.8). Additional runtime details are in the
> [server runtime documentation](https://github.com/apache/hugegraph/blob/master/docs/server-runtime.md).

## 3 Deploy

There are four ways to deploy the Server service:

- [Docker container](#31-use-docker-container-convenient-for-testdev) Quickly start a Server service for testing or development.
- [ASF release archive](#32-download-a-released-archive) Download a released tarball and verify it before installation.
- [master source](#33-build-from-master-source) Build the development branch; its output is not an ASF release archive.
- [Legacy one-click deployment (outdated)](#34-one-click-deployment-outdated) Reference for the older deployment workflow.
{.cards}

> [!WARNING]
> **Production requires authentication and restricted network access**
>
> HugeGraph disables user authentication by default. Enable [authentication and authorization](/docs/config/config-authentication/), maintain an IP allowlist, and grant minimum permissions. Do not expose Gremlin, Cypher, or other query APIs directly to the public Internet. Retain Server `audit-*.log` and restrict read access. `auth.audit_log_rate` limits per-user output rate rather than turning audit logging on or off. See the [security guide](/docs/guides/security/).

### 3.1 Use Docker container (Convenient for Test/Dev)

<!-- 3.1 is linked by another place. if change 3.1's title, please check -->
For complete container setup instructions, refer to the [Docker deployment guide](https://github.com/apache/hugegraph/blob/master/docker/README.md).

For Server builds, select the appropriate artifact and storage topology:

| Artifact | Storage and dependencies |
| --- | --- |
| `hugegraph/hugegraph:<tag>` | Standalone RocksDB; no PD or Store required |
| Standard binary distribution | Ships `backend=rocksdb`, `serializer=binary`; `pd.peers` is commented out |
| `hugegraph/server:<tag>` | HStore defaults; requires PD and Store |
| Helm `values-single.yaml` | 1 PD + 1 Store + 1 Server; still HStore |

Helm's single-node preset is not a standalone RocksDB preset.
Vermeer and SeaTunnel have independent `standalone` settings that do not change the Server backend.

Run a standalone Server container with the RocksDB backend:

```bash {tab="Quick Start (Default)"}
docker run -itd --name=server -p 8080:8080 hugegraph/hugegraph:1.7.0
```

```bash {tab="With Persistent Volume"}
# Persist RocksDB data using a named volume (mounted to /hugegraph-server/rocksdb-data)
docker volume create hugegraph-rocksdb
docker run -d --name=server -p 8080:8080 \
  -e PASSWORD="replace-with-your-password" \
  -v hugegraph-rocksdb:/hugegraph-server/rocksdb-data \
  hugegraph/hugegraph:1.7.0
```

```bash {tab="With Sample Graph"}
# Preload the built-in sample graph at startup
docker run -itd --name=server -p 8080:8080 -e PRELOAD="true" hugegraph/hugegraph:1.7.0
```

```bash {tab="With Authentication"}
# Enable authentication mode and set the admin password
docker run -itd --name=server -p 8080:8080 -e PASSWORD="replace-with-your-password" hugegraph/hugegraph:1.7.0
```

Common container inspection operations:
- **Inspect container shell**: `docker exec -it server bash`
- **Check startup logs**: `docker logs -f server`
- **Verify service health**: `curl -fsS http://127.0.0.1:8080/versions`
{.td-cards-list}

Pin a tested release tag for reproducibility; mutable tags such as `latest` may lag source fixes.
The named volume persists the default RocksDB path (`/hugegraph-server/rocksdb-data`). Mounting `/hugegraph-server/data` does not persist that database.
The 1.7.0 entrypoint stores its initialization marker and authentication configuration outside the data volume.
When recreating or replacing an authenticated container with an existing data volume, supply `-e PASSWORD="<existing-password>"` again
(or restore preserved authentication configuration); otherwise, the replacement container enters the non-auth branch and exposes graph data without authentication.
Re-specifying `PASSWORD` maintains authentication mode but does not rotate an existing user's password.
To reuse the HStore image for a new empty standalone installation, explicitly set both `HG_SERVER_BACKEND=rocksdb` and `HG_SERVER_USE_PD=false`.
Use an image containing the local-backend storage-wait and data-directory ownership fixes:
it ignores retained `pd.peers` and pre-creates `rocksdb-data` owned by 10001:10001 for a fresh named volume.
Older HStore images need a corrected writable graph configuration and data-directory ownership instead.
Do not switch an existing HStore installation's backend or reuse its initialization marker this way.

Custom configuration bind mounts must be writable by UID/GID 10001.
Mount the whole writable configuration directory: the entrypoint's atomic file replacement cannot update a single-file bind mount.
Prefer named data volumes rather than recursively changing host-directory permissions.

For an unpacked standard binary distribution, use Java 17, confirm the graph's RocksDB settings, then initialize and start it:

```bash
java -version
# Run inside the fresh Server distribution directory
bin/init-store.sh
bin/start-hugegraph.sh
```

For authentication on a fresh binary distribution, first configure `auth.admin_pa` in `conf/rest-server.properties`,
run `bin/enable-auth.sh`, and provide the same password on stdin to `bin/init-store.sh`.
The binary initializer does not read the container entrypoint's `PASSWORD` variable. Restrict access to credential-bearing configuration files.
Java 11 cannot execute Server 1.8 bytecode.

Check `/versions`, list `/graphspaces/DEFAULT/graphs`, and send a real Gremlin request after startup.
Standalone Server 1.8 uses the traversal source `__g_DEFAULT-hugegraph`; disabling PD does not restore legacy graph aliases.
GraphSpace management itself requires PD; local graph listing remains available.
See the [Gremlin API](/docs/clients/restful-api/gremlin/) for a runnable request and authentication options.

For the authenticated container above, first verify that unauthenticated graph requests are rejected (returning HTTP 401 Unauthorized),
then verify access using credentials for both the REST graph and its traversal source:

```bash
# Verify unauthenticated request is rejected (HTTP 401)
curl -s -o /dev/null -w "%{http_code}\n" http://localhost:8080/graphspaces/DEFAULT/graphs

# Verify authenticated access
curl -fsS http://localhost:8080/versions
curl -fsS -u 'admin:replace-with-your-password' \
  http://localhost:8080/graphspaces/DEFAULT/graphs
curl -fsS -u 'admin:replace-with-your-password' \
  -H 'Content-Type: application/json' \
  -d '{"gremlin":"g.V().count()","aliases":{"g":"__g_DEFAULT-hugegraph"}}' \
  http://localhost:8080/gremlin
```

Omit credentials only when the deployment has authentication disabled.
The version endpoint alone does not verify access to a loaded graph, nor does it enforce authentication.

| Symptom | Check |
| --- | --- |
| Startup waits for PD/Store | Confirm the image and active graph backend; the HStore image deliberately waits for distributed storage |
| `Permission denied` updating properties | Configuration directories must be writable by the image's numeric service UID/GID |
| `Device or resource busy` updating properties | Replace the single-file configuration bind mount with a writable directory mount |
| Data disappears after container replacement | Persist `rocksdb-data`; a mount at `data` does not cover the default database |
| `UnsupportedClassVersionError` | Check that the binary distribution is launched with Java 17 |
| `Could not rebind` in standalone Gremlin | Use the GraphSpace-scoped alias registered by Server 1.8 |

Stopping or removing the container does not delete its named data volume.
Retain that volume for a restart; removing it explicitly deletes the local graph data.
Changing `PASSWORD` or rebuilding an image is not a data migration or credential recovery procedure.


If you use Docker Desktop, you can set the options as follows:
<div style="text-align: center;">
    <img src="/docs/images/images-server/31docker-option.jpg" alt="Docker Desktop settings for a HugeGraph container" style="width:33%;">
</div>

> [!NOTE]
> The Docker Compose files use bridge networking and work on Linux and Mac (Docker Desktop). For the 3-node distributed cluster on Mac (Docker Desktop), allocate at least **12 GB** of memory (Settings → Resources → Memory). On Linux, Docker uses host memory directly.

Use `docker compose` to manage multiple HugeGraph services from one configuration. Four Compose files are available in the [`docker/`](https://github.com/apache/hugegraph/tree/master/docker) directory:

| Topology | Compose file | Services |
|---|---|---|
| Standalone (start here) | `docker-compose.yml` | 1 RocksDB Server + 1 Hubble |
| Minimal HStore (current master) | `docker-compose-hstore.yml` | 1 PD + 1 Store + 1 Server + 1 Hubble; locally built master images required |
| HA reference (current master) | `docker-compose-3pd-3store-3server.yml` | 3 PD + 3 Store + 3 Server + 1 Hubble; locally built master images required |
| Source build override for the minimal HStore topology | `docker-compose.dev.yml` | (used together with `docker-compose-hstore.yml`) |

```bash {wrap=true}
cd hugegraph/docker
# Keep the version aligned with the latest release, for example 1.x.0
HUGEGRAPH_VERSION=1.7.0 docker compose -f docker-compose.yml up -d --wait
```

The standalone topology publishes the Server on port `8080` and Hubble on `127.0.0.1:8088`. `HUGEGRAPH_VERSION` selects the Server, PD, and Store image tags; Hubble is selected separately with `HUBBLE_IMAGE`.

The standalone `docker-compose.yml` example uses `hugegraph/hugegraph:1.7.0`; its `docker/conf/hubble/standalone.properties` is bundled in source. Compose reads the administrator password from `HUGEGRAPH_ADMIN_PASSWORD` and JWT secret from `HUGEGRAPH_AUTH_TOKEN_SECRET`, normally in `docker/.env`. A nonempty password enables authentication, automatically detected by Hubble. With `docker run`, use `-e PASSWORD=xxx`. Master HStore Compose files cannot be combined with 1.7.0 PD/Store/Server release images.

**JWT version differences**: Master-built Server maps `HUGEGRAPH_AUTH_TOKEN_SECRET` to `HG_SERVER_AUTH_TOKEN_SECRET` and writes startup configuration; preserve the secret across recreation. The [1.7.0 entrypoint](https://github.com/apache/hugegraph/blob/1.7.0/hugegraph-server/hugegraph-dist/docker/docker-entrypoint.sh) handles older variables such as `PASSWORD`, ignoring `HG_SERVER_AUTH_TOKEN_SECRET`. To keep a stable JWT secret in 1.7.0, persist [`auth.token_secret`](https://github.com/apache/hugegraph/blob/1.7.0/hugegraph-server/hugegraph-core/src/main/java/org/apache/hugegraph/config/AuthOptions.java) in that version's `conf/graphs/hugegraph.properties`. With a randomly generated default, do not assume issued JWTs survive Server restarts.

See [docker/README.md](https://github.com/apache/hugegraph/blob/master/docker/README.md) for the full setup guide.

#### Server service identity with PD

For a PD-backed Server, the Helm chart exposes `server.serviceId` and `server.graphSpace`.
Both default to `DEFAULT`, which preserves the existing `server.service_id` and `server.graphspace`
values in `conf/rest-server.properties`. A non-default chart value injects `HG_SERVER_SERVICE_ID`
or `HG_SERVER_GRAPHSPACE` into the Server container.

These service identity chart settings (`server.serviceId`, `server.graphSpace`, and `server.testGraphAlias`)
apply to development 1.8.0+ builds and charts; older versions such as 1.7.0 do not support these options.
Do not use this example with older chart or image versions lacking these features.

Non-empty service IDs supplied through `HG_SERVER_SERVICE_ID`, `SERVICE_ID`, or `server.serviceId`
must use printable ASCII; spaces and backslashes are supported, while deployment checks reject
non-ASCII and control characters. This entrypoint restriction does not change Core Service naming
or existing manually supplied properties. Helm preserves dollar signs in `server.serviceId` literally,
including `$(POD_IP)`; this field does not expand Kubernetes environment references.

The full service ID, including `/` and `-`, is retained when service metadata is reloaded or its graph space is cleared.

Set the identity through these chart values; Server `extraEnv` reserves both the new and legacy identity variable names.

`HG_SERVER_GRAPHSPACE`, the effective `GRAPH_SPACE` fallback,
and `server.graphSpace` accept `DEFAULT` or an existing space name of up to 48 lowercase letters, digits,
and underscores, starting with a letter:

```bash
helm upgrade --install hg ./helm/hugegraph \
  --set-string server.serviceId=analytics \
  --set-string server.graphSpace=team_a
```

Before deploying Servers assigned to `team_a`, create that graph space through an existing Server
in `DEFAULT`, using an account with permission to create graph spaces. The chart and these environment
variables do not create graph spaces; all replicas in the Server Deployment use the same identity.

To check a graph in that space with `helm test`, first create the target graph and set
`--set-string server.testGraphAlias=team_a-demo` to its actual Gremlin binding. Creating the graph space does not create a `hugegraph` graph.

For container deployments, `HG_SERVER_SERVICE_ID` and `HG_SERVER_GRAPHSPACE` write the same two
properties. The legacy `SERVICE_ID` and `GRAPH_SPACE` names remain accepted: a non-empty new variable
wins over its legacy counterpart. If both names for a property are unset or empty, its existing value
is preserved. Compose does not automatically forward these host variables; add explicit Server
`environment:` entries in a Compose override. See the Helm chart documentation for details.

These settings select the Server's PD service metadata. They do not move existing graphs or change
`server.path_graphspace` for REST paths that omit the graph space. Use `/graphspaces/team_a/...` paths
and select the matching graph space and service in Hubble. When authentication is enabled, explicit paths
still require authorization.

`server.testGraphAlias` defaults to `DEFAULT-hugegraph`. The hook checks this existing local binding on every Server Pod;
it does not derive the alias from `server.graphSpace`. A local binding may exist independently of the Server's assigned PD graph space,
so a successful default hook does not validate graphs in `team_a`. If `Could not rebind` appears, first check that the requested graph exists
and that its alias is correct. A Pod restart cannot create a missing graph or correct an alias.
Match the binding's case: a local `Demo.properties` can bind `DEFAULT-Demo`, while REST-created graph names are lowercase.

Configuration rendering and entrypoint checks alone do not establish non-default Linux discovery,
authentication, or isolation between graph spaces.

> [!NOTE]
>
> 1. HugeGraph Docker images are provided as a convenient way to start HugeGraph quickly, but they are not official ASF distribution artifacts. You can find more details in the [ASF Release Distribution Policy](https://infra.apache.org/release-distribution.html#dockerhub).
>
> 2. We recommend using a release tag (such as `1.7.0` or `1.x.0`) for stable deployments. Use the `latest` tag only if you want the newest features still under development.

### 3.2 Download a Released Archive

This example uses HugeGraph 1.7.0. For other versions, confirm the release and filenames in the [ASF download directory](https://downloads.apache.org/hugegraph/). A master source build is not a released binary.

```bash {wrap=true}
cd /path/to/downloads
wget https://downloads.apache.org/hugegraph/1.7.0/apache-hugegraph-incubating-1.7.0.tar.gz
wget https://downloads.apache.org/hugegraph/1.7.0/apache-hugegraph-incubating-1.7.0.tar.gz.sha512
sha512sum -c apache-hugegraph-incubating-1.7.0.tar.gz.sha512
tar zxf apache-hugegraph-incubating-1.7.0.tar.gz
```

Extract only after SHA-512 verification succeeds. You can also verify the PGP signature following Apache release procedures:

```bash
wget https://downloads.apache.org/hugegraph/1.7.0/apache-hugegraph-incubating-1.7.0.tar.gz.asc
wget https://downloads.apache.org/hugegraph/KEYS
gpg --import KEYS
gpg --verify apache-hugegraph-incubating-1.7.0.tar.gz.asc apache-hugegraph-incubating-1.7.0.tar.gz
```

Trust publisher keys only after verifying them through Apache project channels. Signature verification can complement SHA-512 checks.

### 3.3 Build from master Source

These commands build the development branch, not the 1.7.0 release.

Install `wget` or `curl` before building.

Download HugeGraph source:

```bash {wrap=true}
git clone --branch master https://github.com/apache/hugegraph.git
```

Compile and package:

```bash
cd hugegraph
# (Optional) use "-P stage" param if you build failed with the latest code(during pre-release period)
mvn package -DskipTests -ntp
```

A successful build logs:

```bash
[INFO] BUILD SUCCESS
```

The build creates an aggregate master archive under repository-root `target/` (the current source version property is 1.8.0):

```text
target/apache-hugegraph-1.8.0.tar.gz
```

The filename version comes from source `revision`; it does not make the build an ASF release artifact. The build also creates repository-root `apache-hugegraph-1.8.0/`, containing a Server directory named by that module's `final.name`, currently `apache-hugegraph-server-1.8.0`. If retaining only the archive, first run `tar zxf target/apache-hugegraph-1.8.0.tar.gz`, then enter the Server directory.

Default builds bundle `rocksdb`, `hbase`, and `hstore` modules, listed in `backends` within `backend.properties` in the `hugegraph-dist` JAR. For a RocksDB-only distribution, add `-Drocksdb-only`:

```bash
mvn package -DskipTests -ntp -Drocksdb-only
```


> [!DETAILS]- Outdated tools
> #### 3.4 One-click deployment (Outdated)
>
> {{< badge text="Outdated" tone="warning" >}} This status applies only to this one-click deployment entry.
>
> HugeGraph-Tools provides a one-click deployment command that downloads, extracts, configures, and starts the Server service and HugeGraph-Hubble. These tools are included in the HugeGraph-Toolchain distribution.
>
> Of course, you should download the tarball of `HugeGraph-Toolchain` first.
>
> ```bash
> # download toolchain binary package, it includes loader + tool + hubble
> # please check the latest version (e.g. here is 1.7.0)
> wget https://downloads.apache.org/hugegraph/1.7.0/apache-hugegraph-toolchain-incubating-1.7.0.tar.gz
> tar zxf *hugegraph-*.tar.gz
>
> # enter the tool's package
> cd *hugegraph*/*tool* 
> ```
>
> > note: `${version}` is the version, The latest version can refer to [Download Page](/docs/download/download), or click the link to download directly from the Download page
>
> The general entry script for HugeGraph-Tools is `bin/hugegraph`, Users can use the `help` command to view its usage, here only the commands for one-click deployment are introduced.
>
> ```bash
> bin/hugegraph deploy -v {hugegraph-version} -p {install-path} [-u {download-path-prefix}]
> ```
>
> `{hugegraph-version}` is the Server service and HugeGraphStudio version; see `conf/version-mapping.yaml` for supported mappings. `{install-path}` is the installation directory, while `{download-path-prefix}` optionally overrides the tarball download location. For example, deploy version 0.6 with `bin/hugegraph deploy -v 0.6 -p services`.

## 4 Configuration

Server archives include `conf/rest-server.properties`, `conf/gremlin-server.yaml`, and `conf/graphs/hugegraph.properties`; source builds assemble them from `hugegraph-server/hugegraph-dist/src/assembly/static/conf/`. Edit them inside the extracted Server directory without a separate generation step. Defaults vary by release; the following defaults and startup behavior describe master.

For standalone RocksDB, confirm `backend=rocksdb` and `serializer=binary` in `conf/graphs/hugegraph.properties`. Normal Server initialization scans `conf/graphs/` and loads local graphs without requiring `graph.load_from_local_config=true`. This option defaults to `false` and controls constructor preloading. Restart Server to apply graph configuration changes; do not use hot reload for maintenance.

See the [configuration guide](/docs/config/config-guide/) and [option reference](/docs/config/config-option/) for details.


## 5 Startup

### 5.1 Use a startup script to startup

Startup is divided into "first startup" and "non-first startup". On the first startup, you need to initialize the backend database before starting the service.

If the service was stopped manually, or needs to be started again for any other reason, you can usually start it directly because the backend database is persistent.

When HugeGraphServer starts, it connects to the backend storage and checks its version information. If the backend has not been initialized, or if it was initialized with an incompatible version (for example, old-version data), HugeGraphServer will fail to start and report an error.

If you need to access HugeGraphServer externally, modify the `restserver.url` configuration item in `rest-server.properties` (the default is `http://127.0.0.1:8080`) and change it to the machine name or IP address.

Since the configuration (hugegraph.properties) and startup steps required by various backends are slightly different, the following will introduce the configuration and startup of each backend one by one.

> [!WARNING]
> **Configure authentication before production startup**
>
> Enable [Server authentication and authorization](/docs/config/config-authentication/) with a strong, nondefault administrator password, an IP allowlist, and minimum business-user permissions.

#### 5.1.1 Distributed Storage (HStore)

First deploy PD and Store; see the [PD Quick Start](/docs/quickstart/hugegraph/hugegraph-pd/) and [Store Quick Start](/docs/quickstart/hugegraph/hugegraph-hstore/).

> [!WARNING]
> `umask 077` protects the new `.env`, but `set-hubble-pd-password.sh` sets generated `.local.properties` permissions to `0644`, making the PD secret readable by other local users. This example assumes trusted local users. On shared hosts, set ownership and read permissions for the Hubble runtime user so Hubble can read the files while unauthorized users cannot. Keeping files untracked does not replace file permission controls.

> [!DETAILS]+ Distributed storage configuration and startup
> > Distributed storage, introduced after HugeGraph 1.5.0, uses HugeGraph-PD and HugeGraph-Store for distributed data storage and computing.
>
> After PD and Store are running:
>
> 1. Edit Server `hugegraph.properties`:
>
> ```properties
> backend=hstore
> serializer=binary
>
> # PD RPC addresses, separated by commas
> pd.peers=127.0.0.1:8686,127.0.0.1:8687,127.0.0.1:8688
> pd.cluster=hg
> ```
>
> ```properties
> # Simple example with authentication
> gremlin.graph=org.apache.hugegraph.auth.HugeFactoryAuthProxy
>
> # Required HStore backend
> backend=hstore
> serializer=binary
> store=hugegraph
>
> # pd config
> pd.peers=127.0.0.1:8686
> pd.cluster=hg
> ```
>
> The distribution includes `conf/graphs/hstore.properties.template`; copy it over `conf/graphs/hugegraph.properties` and adjust `pd.peers`.
>
> This example uses `cluster=hg` in `rest-server.properties` and `pd.cluster=hg` in graph configuration, matching the master Compose cluster below. These are separate keys for the Server process and graph respectively, not one setting. Select an appropriate cluster name. Likewise, `pd.peers` in each file has its own configuration scope; this example supplies the same PD RPC addresses to both.
>
> The backend selects the task scheduler: HStore uses distributed scheduling; others use local scheduling. `task.scheduler_type` is unnecessary and is ignored with a warning when retained for compatibility.
>
> 2. Edit Server `rest-server.properties`:
>
> ```properties
> usePD=true
> # Use cluster hg, matching pd.cluster in graph configuration
> cluster=hg
> # Server process PD addresses; replace with actual PD RPC addresses
> pd.peers=127.0.0.1:8686,127.0.0.1:8687,127.0.0.1:8688
>
> # Optional in local tests; authentication is mandatory in production
> # auth.authenticator=org.apache.hugegraph.auth.StandardAuthenticator
> ```
>
> These addresses support multiple Server processes on one machine; `127.0.0.1` is local only. Across hosts, use routable IPs or DNS for `restserver.url`, `gremlinserver.url`, `pd.peers`, Gremlin `host`, and `rpc.server_host`. Advertised RPC addresses and ports must be mutually reachable.
>
> For multiple Servers, edit each node's `rest-server.properties`:
>
> Node 1 (master):
> ```properties
> usePD=true
> restserver.url=http://127.0.0.1:8081
> gremlinserver.url=http://127.0.0.1:8181
> pd.peers=127.0.0.1:8686
>
> rpc.server_host=127.0.0.1
> rpc.server_port=8091
>
> server.id=server-1
> server.role=master
> ```
>
> Node 2 (worker):
> ```properties
> usePD=true
> restserver.url=http://127.0.0.1:8082
> gremlinserver.url=http://127.0.0.1:8182
> pd.peers=127.0.0.1:8686
>
> rpc.server_host=127.0.0.1
> rpc.server_port=8092
>
> server.id=server-2
> server.role=worker
> ```
>
> Also configure each node's `gremlin-server.yaml` ports:
>
> Node 1:
> ```yaml
> host: 127.0.0.1
> port: 8181
> ```
>
> Node 2:
> ```yaml
> host: 127.0.0.1
> port: 8182
> ```
>
> Start Server:
>
> ```bash
> bin/start-hugegraph.sh
> ```
>
> Distributed startup order:
> 1. Start HugeGraph-PD
> 2. Start HugeGraph-Store
> 3. Start Server
>
> PD and Store manage HStore metadata and storage, so `init-store` skips that backend. With authentication enabled, `init-store` still creates the built-in `admin` account. If storage already holds this account, set `init_store.enabled=false` in `rest-server.properties` to skip the entire step, as Docker HStore topologies do.
>
> Verify startup:
>
> ```bash
> curl http://localhost:8081/graphspaces/DEFAULT/graphs
> # Expected: {"graphs":["hugegraph"]}
> ```
>
> Stop in reverse order:
> 1. Stop Server
> 2. Stop HugeGraph-Store
> 3. Stop HugeGraph-PD
>
> ```bash
> bin/stop-hugegraph.sh
> ```
>
> ##### Docker HStore HA Cluster (Current Master)
>
> `docker-compose-3pd-3store-3server.yml` uses master `HG_PD_*`, `HG_STORE_*`, and `HG_SERVER_*` variables unsupported by 1.7.0 release images. Build PD, Store, and Server from the same master source, all tagged `local`:
>
> ```bash
> # Run from the HugeGraph repository root
> docker build -f hugegraph-pd/Dockerfile -t hugegraph/pd:local .
> docker build -f hugegraph-store/Dockerfile -t hugegraph/store:local .
> docker build -f hugegraph-server/Dockerfile-hstore -t hugegraph/server:local .
>
> cd docker
> ```
>
> Create the authentication environment in `docker/` and generate HStore Hubble configuration. Replace the example administrator password; because `.env` uses single quotes, the password must contain neither single quotes nor newlines. The script generates random JWT and PD secrets and writes the PD secret to two untracked `.local.properties` files mounted by HStore Compose:
>
> ```bash {wrap=true collapse=9}
> (
>   set -eu
>   command -v openssl >/dev/null
>   jwt_secret="$(openssl rand -hex 32)"
>   pd_secret="$(openssl rand -hex 24)"
>   umask 077
>   test ! -e .env || {
>     echo ".env already exists; edit it instead of overwriting it" >&2
>     exit 1
>   }
>   printf "HUGEGRAPH_ADMIN_PASSWORD='%s'\nHUGEGRAPH_AUTH_TOKEN_SECRET='%s'\nHG_PD_AUTH_SECRET_KEY='%s'\n" \
>     'replace-with-your-password' "${jwt_secret}" "${pd_secret}" > .env
>   HG_PD_AUTH_SECRET_KEY="${pd_secret}" ./set-hubble-pd-password.sh hstore
>   HG_PD_AUTH_SECRET_KEY="${pd_secret}" ./set-hubble-pd-password.sh hstore-ha
> )
> ```
>
> Start HA from `docker/`. `HUGEGRAPH_VERSION=local` selects the locally built PD, Store, and Server images; Compose `pull_policy: missing` uses existing local tags first. `HUBBLE_IMAGE` still selects Hubble independently:
>
> ```bash
> set -a
> . ./.env
> set +a
> HUGEGRAPH_VERSION=local docker compose \
>   -f docker-compose-3pd-3store-3server.yml \
>   up -d --wait pd0 pd1 pd2 store0 store1 store2 server0 server1 server2 hubble
> ```
>
> Generate `HG_PD_AUTH_SECRET_KEY` once for new data directories and reuse it on restart or when retaining data. Do not commit `.env` or generated `conf/hubble/*.local.properties`. Services communicate through container hostnames. PD and Store are only on the internal `hg-backend` network and publish no host port; Server and Hubble also join `hg-frontend` and publish their ports through it. Server replicas need the shared JWT secret as well as the administrator password; set `HUGEGRAPH_AUTH_TOKEN_SECRET`. See the [Docker cluster guide](/docs/guides/hugegraph-docker-cluster/) and [docker/README.md](https://github.com/apache/hugegraph/blob/master/docker/README.md) for all variables.
>
> Verify the cluster:
> ```bash
> curl -fsS http://localhost:8080/versions
> docker compose -f docker-compose-3pd-3store-3server.yml exec -T pd0 \
>   curl -fsS -u "hg:${HG_PD_AUTH_SECRET_KEY:?Load .env first}" http://localhost:8620/v1/stores
> ```
>
> Master PD `/v1/stores` requires Basic authentication; this uses the generated, loaded `HG_PD_AUTH_SECRET_KEY` as the `hg` password.
>
> Inspect runtime logs with `docker logs <container-name>`, such as `docker logs hg-pd0`.
>
> See [docker/README.md](https://github.com/apache/hugegraph/blob/master/docker/README.md) for variables, ports, and troubleshooting.


#### 5.1.2 RocksDB / ToplingDB

The minimal standalone flow below uses a master build and preloads sample data to verify graph reads and writes.

1. [Check Java](#21-install-java-17-jdk-17) against the master build requirements.
2. [Build master source](#33-build-from-master-source); the commands below use its nested Server directory.
3. [Confirm RocksDB configuration](#4-configuration), then enter the build output's nested Server directory.
4. Initialize storage, then start the service with sample data using the commands below.
5. Request `/versions` and sample graph vertices, and check the actual response contents.
{.steps}

> [!NOTE]
> RocksDB is embedded and needs no separate deployment. GCC ≥ 4.3.0 (GLIBCXX_3.4.10) is required; upgrade first if needed.

Master `conf/graphs/hugegraph.properties` already sets `backend=rocksdb` and `serializer=binary`. Keep the defaults if using default data directories; otherwise check your backend and paths before initialization.

Initialize storage on first startup or after adding graph configuration under `conf/graphs/`:

```bash
# Enter the extracted or built Server directory
cd apache-hugegraph-*/apache-hugegraph-server-*
bin/init-store.sh
```

Start Server and preload the built-in sample graph:

```bash
bin/start-hugegraph.sh -p true
```

The startup script polls `/graphs` at configured `restserver.url` and exits nonzero on timeout or process failure. Check service version, then read sample vertices:

```bash
curl -fsS http://127.0.0.1:8080/versions
curl --compressed -fsS \
  http://127.0.0.1:8080/graphspaces/DEFAULT/graphs/hugegraph/graph/vertices
```

The first response should contain `versions`; the second should contain `vertices` with sample names such as `marko` and `lop`. A process check or HTTP status alone does not prove backend and business request health.

**ToplingDB (Beta)**: A high-performance RocksDB alternative; see the [ToplingDB Quick Start]({{< ref path="/blog/hugegraph/toplingdb/toplingdb-quick-start.md" lang="en">}}).


#### 5.1.3 HBase
> [!NOTE]
> users need to install HBase by themselves, requiring version 2.0 or above,[download link](https://hbase.apache.org/downloads.html)

> [!DETAILS]+ HBase configuration and startup methods
> Update hugegraph.properties
>
> ```properties
> backend=hbase
> serializer=hbase
>
> # hbase backend config
> hbase.hosts=localhost
> hbase.port=2181
> # Note: recommend to modify the HBase partition number by the actual/env data amount & RS amount before init store
> # it may influence the loading speed a lot
> #hbase.enable_partition=true
> #hbase.vertex_partitions=10
> #hbase.edge_partitions=30
> ```
>
> Initialize the database (required on the first startup, or a new configuration was manually added under 'conf/graphs/')
>
> ```bash
> cd *hugegraph-${version}
> bin/init-store.sh
> ```
>
> Start server
>
> ```bash
> bin/start-hugegraph.sh
> Starting HugeGraphServer in daemon mode...
> Connecting to HugeGraphServer (http://127.0.0.1:8080/graphs)....OK
> Started [pid 21614]
> ```
>
#### 5.1.4 Create an example graph when startup
Pass the `-p true` argument when starting the script to enable `preload`, which creates a sample graph.

```text
bin/start-hugegraph.sh -p true
Starting HugeGraphServer in daemon mode...
Connecting to HugeGraphServer (http://127.0.0.1:8080/graphs)......OK
```

And use the RESTful API to request `HugeGraphServer` and get the following result:

```javascript
> curl "http://localhost:8080/graphspaces/DEFAULT/graphs/hugegraph/graph/vertices" | gunzip

{"vertices":[{"id":"2:lop","label":"software","type":"vertex","properties":{"name":"lop","lang":"java","price":328}},{"id":"1:josh","label":"person","type":"vertex","properties":{"name":"josh","age":32,"city":"Beijing"}},{"id":"1:marko","label":"person","type":"vertex","properties":{"name":"marko","age":29,"city":"Beijing"}},{"id":"1:peter","label":"person","type":"vertex","properties":{"name":"peter","age":35,"city":"Shanghai"}},{"id":"1:vadas","label":"person","type":"vertex","properties":{"name":"vadas","age":27,"city":"Hongkong"}},{"id":"2:ripple","label":"software","type":"vertex","properties":{"name":"ripple","lang":"java","price":199}}]}
```

This indicates the successful creation of the sample graph.

#### 5.1.5 Startup script options

`bin/start-hugegraph.sh` accepts the following options. Every one of them takes a value, so write `-d false`, not a bare `-d`.

| Option | Values | Default | Purpose |
|---|---|---|---|
| `-d` | `true`, `false` | `true` | Daemon mode. With `-d false` the script stays in the foreground and forwards `SIGTERM`/`SIGINT` to the server. |
| `-g` | `g1`, `G1`, `zgc`, `ZGC` | JVM default | Garbage collector to use (`g1`/`G1` sets `-XX:+UseG1GC`; `zgc`/`ZGC` sets `-XX:+UseZGC`). Omitting `-g` uses the JVM default collector. |
| `-m` | `true`, `false` | `false` | Install the cron-based monitor task (`bin/start-monitor.sh`). For VM and bare-metal deployments only. |
| `-p` | `true`, `false` | `false` | Preload the sample graph, as in 5.1.4. |
| `-s` | `true`, `false` | `true` | DNS cache check (`conf/java-security.properties`). Leaves `policy` enabled; only `legacy` installs `HugeSecurityManager`. |
| `-j` | JVM options | empty | Extra JVM options appended to the server command line. |
| `-t` | seconds | `30` | How long to wait for the service to answer before reporting a failed startup. |
| `-y` | `true`, `false` | `false` | Enable the OpenTelemetry agent for traces. |

`bin/stop-hugegraph.sh` accepts `-m true|false` (default `true`), which controls whether the cron monitor task is removed along with the service.

`bin/hugegraph-server.sh` enables out-of-memory heap dumps and JVM crash logs by default in current source builds.
It prepends `-XX:+HeapDumpOnOutOfMemoryError`, `-XX:HeapDumpPath` and `-XX:ErrorFile` to `JAVA_TOOL_OPTIONS`.

| Diagnostic | Default location below `logs/` |
| --- | --- |
| Heap dump | `heapdump_<host>_<launch time>/java_pid<pid>.hprof` |
| JVM crash log | `hs_err_pid<pid>_<host>_<launch time>.log` |
{.wide .expand}

**Plan storage and cleanup.** A dump can be as large as the JVM heap. Each start that reaches Java creates its own `heapdump_*` directory,
which stays empty unless a JVM runs out of memory. The launcher never removes these directories because child JVMs, including Computer jobs,
may still use them after Server exits. Move or delete an old directory only after every HugeGraph JVM from that launch has exited.
Keep the newest directory of a running Server: removing it can make a later dump become a file with that directory's name.

**Override the defaults at the right scope.** Your `JAVA_TOOL_OPTIONS`, `JDK_JAVA_OPTIONS` (including `@argfiles`),
`_JAVA_OPTIONS` and Server command-line flags can override these defaults.
The command line uses `JAVA_OPTIONS`, or `-j` when `JAVA_OPTIONS` is unset or empty.

- To disable dumps for Server and its child JVMs, set `JAVA_TOOL_OPTIONS=-XX:-HeapDumpOnOutOfMemoryError` in the process environment.
- To change only Server, use `JAVA_OPTIONS` or `-j`. These command-line options do not reach child JVMs.

Disabling dumps still leaves the empty per-launch directory when it can be created.
The normal `Picked up JAVA_TOOL_OPTIONS: ...` message on stderr reports that the JVM received these options.

> [!DETAILS]- File naming and unusual log paths
>
> Launch times use local `YYYYMMDD-HHMMSS`; a counter is added if the same host starts again within that second.
> Host names distinguish Servers sharing a log directory. HotSpot uses JVM PIDs for individual files;
> reusing a PID within one launch can prevent a new dump and overwrite its earlier crash log.
>
> If creating the launch directory fails, Server still starts and tries to write dumps directly in `logs/`.
> A full disk may also prevent that fallback from succeeding.
>
> A log path containing a double quote or `%` causes a warning, uses `logs/` directly for dumps and omits the crash-log default.
> A path containing both quote characters omits both diagnostic defaults. Explicit operator settings still take precedence.

> **Version scope**: this applies to current development/master builds. In 1.7.0 the heap dump flags are
> added only when `JAVA_OPTIONS` is unset, heap dumps go directly to `logs/java_pid<pid>.hprof`, and JVM crash logs go to the install directory.

### 5.2 Use Docker to startup

In [3.1 Use Docker container](#31-use-docker-container-convenient-for-testdev), we introduced how to deploy `hugegraph-server` with Docker. You can also switch storage backends or preload a sample graph by setting the corresponding parameters.


#### 5.2.1 Create an example graph when starting a server
Set the environment variable `PRELOAD=true` when starting Docker so that sample data is loaded during startup.

1. Use `docker run`

    Use `docker run -itd --name=server -p 8080:8080 -e PRELOAD=true hugegraph/hugegraph:1.7.0`

2. Use `docker-compose`

    Create a `docker-compose.yml` file like the following and set `PRELOAD=true` in the environment. [`example.groovy`](https://github.com/apache/hugegraph/blob/master/hugegraph-server/hugegraph-dist/src/assembly/static/scripts/example.groovy) is a predefined script used to preload sample data. If needed, you can mount a new `example.groovy` script to change the preload data.

    ```yaml
    version: '3'
    services:
      server:
        image: hugegraph/hugegraph:1.7.0
        container_name: server
        environment:
          - PRELOAD=true
          - PASSWORD=xxx
        volumes:
          - /path/to/yourscript:/hugegraph-server/scripts/example.groovy
        ports:
          - 8080:8080
    ```

    Server images built from current master run as the non-root UID `10001`, so a mounted script must be readable by that user.

    Use `docker compose up -d` to start the container.

And use the RESTful API to request `HugeGraphServer` and get the following result:

```javascript
> curl "http://localhost:8080/graphspaces/DEFAULT/graphs/hugegraph/graph/vertices" | gunzip

{"vertices":[{"id":"2:lop","label":"software","type":"vertex","properties":{"name":"lop","lang":"java","price":328}},{"id":"1:josh","label":"person","type":"vertex","properties":{"name":"josh","age":32,"city":"Beijing"}},{"id":"1:marko","label":"person","type":"vertex","properties":{"name":"marko","age":29,"city":"Beijing"}},{"id":"1:peter","label":"person","type":"vertex","properties":{"name":"peter","age":35,"city":"Shanghai"}},{"id":"1:vadas","label":"person","type":"vertex","properties":{"name":"vadas","age":27,"city":"Hongkong"}},{"id":"2:ripple","label":"software","type":"vertex","properties":{"name":"ripple","lang":"java","price":199}}]}
```

This indicates that the sample graph was created successfully.


## 6. Access server

### 6.1 Service startup status check

Use `jps` to see a service process

```bash
jps
6475 HugeGraphServer
```

`curl` request `RESTfulAPI`

```bash
curl -fsS http://127.0.0.1:8080/versions
```

HTTP 2xx with a JSON `versions` field confirms REST responsiveness. `HugeGraphServer` in `jps` confirms only process existence; verify backend health by preloading the sample graph and requesting vertices as above.

### 6.2 Request Server

The RESTful API of HugeGraphServer includes various types of resources, typically including graph, schema, gremlin, traverser and task.

- `graph` contains `vertices`、`edges`
- `schema`  contains `vertexlabels`、 `propertykeys`、 `edgelabels`、`indexlabels`
- `gremlin` contains various `Gremlin` statements, such as `g.v()`, which can be executed synchronously or asynchronously
- `traverser` contains various advanced queries including shortest paths, intersections, N-step reachable neighbors, etc.
- `task` contains query and delete with asynchronous tasks

#### 6.2.1 Get vertices and its related properties in `hugegraph`

```bash
curl http://localhost:8080/graphspaces/DEFAULT/graphs/hugegraph/graph/vertices
```

_explanation_

1. Server can compress vertex, edge, and other list responses. Use `curl --compressed` for automatic decompression:

    ```text
    curl --compressed -fsS "http://localhost:8080/graphspaces/DEFAULT/graphs/hugegraph/graph/vertices"
    ```

2. The default listener is `127.0.0.1`, inaccessible directly from other machines.

    ```text
    vim conf/rest-server.properties
    
    restserver.url=http://0.0.0.0:8080
    ```

> [!WARNING]
> **Changing the Server listener**
>
> Setting `0.0.0.0` listens on every interface. In production, enable authentication and authorization, an IP allowlist, and minimum permissions; retain and protect audit logs. Do not expose Gremlin or Cypher directly to the public Internet.

response body:

```javascript
{
    "vertices": [
        {
            "id": "2lop",
            "label": "software",
            "type": "vertex",
            "properties": {
                "price": [
                    {
                        "id": "price",
                        "value": 328
                    }
                ],
                "name": [
                    {
                        "id": "name",
                        "value": "lop"
                    }
                ],
                "lang": [
                    {
                        "id": "lang",
                        "value": "java"
                    }
                ]
            }
        },
        {
            "id": "1josh",
            "label": "person",
            "type": "vertex",
            "properties": {
                "name": [
                    {
                        "id": "name",
                        "value": "josh"
                    }
                ],
                "age": [
                    {
                        "id": "age",
                        "value": 32
                    }
                ]
            }
        },
        ...
    ]
}
```

<p id="swaggerui-example"></p>

For the detailed API, please refer to [RESTful-API](/docs/clients/restful-api)

You can also visit `localhost:8080/swagger-ui/index.html` to check the API.

<div style="text-align: center;">
  <img src="/docs/images/images-server/swagger-ui.png" alt="HugeGraph RESTful API endpoints in Swagger UI">
</div>

When using Swagger UI to debug the API provided by HugeGraph, if HugeGraph Server turns on authentication mode, you can enter authentication information on the Swagger page.

<div style="text-align: center;">
  <img src="/docs/images/images-server/swagger-ui-where-set-auth-example.png" alt="Authorize button in the HugeGraph Swagger UI">
</div>

Currently, HugeGraph supports setting authentication information in two forms: Basic and Bearer.

<div style="text-align: center;">
  <img src="/docs/images/images-server/swagger-ui-set-auth-example.png" alt="Basic and Bearer credential fields in the Swagger UI authorization dialog">
</div>

## 7 Stop Server

```bash
# From within the Server directory
bin/stop-hugegraph.sh
```

## 8 Debug Server with IntelliJ IDEA

Please refer to [Setup Server in IDEA](/docs/contribution-guidelines/hugegraph-server-idea-setup)
