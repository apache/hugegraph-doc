---
title: "Tools Quick Start"
linkTitle: "Manage with Tools"
weight: 3
---

## Overview {#1-hugegraph-tools-overview}

HugeGraph-Tools manages graphs and asynchronous tasks, executes Gremlin, backs up, restores and migrates graphs, and backs up authentication data.
It also retains deployment commands for early historical Server/Studio versions.

> [!TIP]
> To run Tools tests locally, see the [Toolchain local testing guide](/docs/guides/dev-test/toolchain-local-test/).

## Get HugeGraph-Tools {#2-get-hugegraph-tools}

HugeGraph-Tools is included in the Toolchain distribution. You can obtain it via:

- [Download the 1.7.0 binary package](#21-download-the-compiled-archive) — Download the official released Toolchain tarball.
- [Compile released 1.7.0 from source](#22-clone-source-code-to-compile-and-install) — Build release 1.7.0 using Git tag or source archive with JDK 11.
- [Build current master source](#build-current-source) — Build latest master Tools with JDK 17.
{.cards}

### Download the 1.7.0 binary package {#21-download-the-compiled-archive}

The following example uses the released HugeGraph-Toolchain `1.7.0` package. Check the [download page](/docs/download/download/) for releases.

```bash
export VERSION=1.7.0
export ARCHIVE="apache-hugegraph-toolchain-incubating-${VERSION}"
wget "https://downloads.apache.org/hugegraph/${VERSION}/${ARCHIVE}.tar.gz"
tar zxf "${ARCHIVE}.tar.gz"
# hugegraph-tools ships inside the toolchain package, in a directory
# whose version suffix is the same as the archive's
cd "${ARCHIVE}/apache-hugegraph-tools-incubating-${VERSION}"
```

### Build release 1.7.0 from source {#22-clone-source-code-to-compile-and-install}

Choose one source below. Both build the released `1.7.0` Tools; install Maven and JDK 11 first. The archive route also requires `wget`.
Each example ends in the generated Tools directory, where `bin/hugegraph help` lists the available commands.

```bash {tab="Git tag"}
git clone --branch 1.7.0 --single-branch https://github.com/apache/hugegraph-toolchain.git
cd hugegraph-toolchain
mvn package -pl hugegraph-tools -am -DskipTests -ntp
cd hugegraph-tools/apache-hugegraph-tools-incubating-1.7.0
bin/hugegraph help
```

```bash {tab="Source archive"}
export VERSION=1.7.0
export ARCHIVE="apache-hugegraph-toolchain-incubating-${VERSION}"
wget "https://downloads.apache.org/hugegraph/${VERSION}/${ARCHIVE}-src.tar.gz"
tar zxf "${ARCHIVE}-src.tar.gz"
cd "${ARCHIVE}-src"
mvn package -pl hugegraph-tools -am -DskipTests -ntp
cd "hugegraph-tools/apache-hugegraph-tools-incubating-${VERSION}"
bin/hugegraph help
```

The build also writes `hugegraph-tools/target/apache-hugegraph-tools-incubating-1.7.0.tar.gz` relative to the source root.

### Build current master source {#build-current-source}

To use unreleased features from the master branch, build Tools from source (master is currently based on 1.8; requires JDK 17, Maven 3.6.3+, and Python 3.9+):

1. **Clone Toolchain source**

   ```bash
   git clone --branch master --single-branch https://github.com/apache/hugegraph-toolchain.git
   cd hugegraph-toolchain
   ```

1. **Build matching Server SDK**

   Retrieve the pinned 40-character Server commit SHA, download the source, and install the SDK into an isolated Maven repository.
   `checkout-server.sh` does not accept the branch name `master`:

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

   See the [Java 17 migration guide](https://github.com/apache/hugegraph-toolchain/blob/master/docs/java17-migration.md) for details.

1. **Package Tools**

   ```bash
   mvn -Dmaven.repo.local="$candidate_dir/m2" \
     -Dsdk.validation.mode=candidate \
     package -pl hugegraph-tools -am -DskipTests -Dmaven.javadoc.skip=true -ntp
   cd hugegraph-tools/apache-hugegraph-tools-*
   bin/hugegraph help
   ```
{.steps}

Keep the SDK repository while using this source build. The master build directory does not contain `incubating`.

## Usage and command reference {#3-how-to-use}

> [!NOTE]
> **Version scope:** The command safety guarantees in this section apply to **master / 1.8.0+**: `schedule-backup` rejects passwords in cron
> and rotates completed backups only after success, and `migrate` refuses to change a `LOADING` target's mode. Do not rely on these protections
> in **1.7.0**: scheduled backups can write passwords to cron and rotate backups after failure, and migration can change a `LOADING` target's mode.

### Feature overview {#31-function-overview}

From the extracted or built Tools directory, run `bin/hugegraph help` for all commands, or `bin/hugegraph help <subcommand>` for current options.

```text {class="td-code-command" lineNos=false}
Usage: hugegraph [options] [command] [command options]
```

| Category | Commands |
| --- | --- |
| Graph management | `graph-mode-set`, `graph-mode-get`, `graph-list`, `graph-get`, `graph-clear`, `graph-create`, `graph-clone`, `graph-drop` |
| Asynchronous tasks | `task-list`, `task-get`, `task-delete`, `task-cancel`, `task-clear` |
| Gremlin execution | `gremlin-execute`, `gremlin-schedule` |
| Backup / restore / migration | `backup`, `restore`, `migrate`, `schedule-backup`, `dump` |
| Authentication data backup / restore | `auth-backup`, `auth-restore` |
| Legacy Server / Studio deployment | `deploy`, `clear`, `start-all`, `stop-all` |
{.wide .expand}

### Global options and environment variables {#32-options-global-variable}

Set these on the command line or in environment variables. `export` applies to the current shell and its child commands.

| Option | Environment variable | Default / description |
| --- | --- | --- |
| `--url` | `HUGEGRAPH_URL` | `http://127.0.0.1:8080`; scheme selects the protocol |
| `--graph` | `HUGEGRAPH_GRAPH` | `hugegraph` |
| `--user` | `HUGEGRAPH_USERNAME` | With authentication enabled, provide or omit together with `--password` |
| `--password` | `HUGEGRAPH_PASSWORD` | Used with `--user`; `schedule-backup` forbids an explicit argument |
| `--timeout` | `HUGEGRAPH_TIMEOUT` | Connection timeout, default `30` seconds |
| `--trust-store-file` | `HUGEGRAPH_TRUST_STORE_FILE` | HTTPS only; empty uses `conf/hugegraph.truststore` |
| `--trust-store-password` | `HUGEGRAPH_TRUST_STORE_PASSWORD` | HTTPS only; empty uses built-in truststore password; `schedule-backup` forbids an explicit argument |
| `--throw-mode` | — | Default `false` prints errors and exits; `true` throws exceptions, mainly for tests |
{.wide .expand}

> [!WARNING]
> `schedule-backup` **rejects** explicit `--password` and `--trust-store-password` arguments. Supply `HUGEGRAPH_PASSWORD` and
> `HUGEGRAPH_TRUST_STORE_PASSWORD` in the startup environment **when cron runs**, for example by loading them in `bin/hugegraph` from a file readable
> only by the backup account. Environment variables set only while registering the command do not apply to later scheduled runs.

These examples count vertices on a local Server without authentication. For an authenticated Server, provide both username and password.

```bash {tab="CLI flags"}
./bin/hugegraph --url http://127.0.0.1:8080 --graph hugegraph gremlin-execute --script 'g.V().count()'
```

```bash {tab="Environment variables"}
export HUGEGRAPH_URL=http://127.0.0.1:8080
export HUGEGRAPH_GRAPH=hugegraph
./bin/hugegraph gremlin-execute --script 'g.V().count()'
```

You can also set these variables at the top of `bin/hugegraph`. The script reads `JAVA_HOME` (warns if unset; needed for HTTPS) and `JAVA_OPTIONS`
(defaults to `-Xms512m` and an `-Xmx` calculated from free memory when empty).

### Graph management commands {#33-graph-management-type-graph-mode-set-graph-mode-get-graph-list-graph-get-graph-clear-graph-create-graph-clone-and-graph-drop}

| Command | Key options | Description |
| --- | --- | --- |
| `graph-mode-set` | `-m`/`--graph-mode` (required) | Set restore mode: `NONE`, `RESTORING`, `MERGING`, `LOADING` |
| `graph-mode-get` | — | Get restore mode |
| `graph-list` | — | List all graphs on Server |
| `graph-get` | — | Get current graph and storage backend type |
| `graph-clear` | `-c`/`--confirm-message` (required) | Clear schema and data; confirmation is `I'm sure to delete all data` **without literal double quotes** |
| `graph-create` | `-n`/`--name` (default `g`), `-f`/`--file` | Create a graph from a configuration file |
| `graph-clone` | `-n`/`--name` (default `g`), `--clone-graph-name` (default `hugegraph`) | Clone an existing graph |
| `graph-drop` | `-c`/`--confirm-message` (required) | Remove the graph; confirmation is `I'm sure to drop the graph` **without literal double quotes** |
{.wide .expand}

> [!NOTE]
> - Quotes around `--confirm-message` in a shell command control tokenization and are not part of the text sent to Server.
> - `graph-create`, `graph-clone`, `graph-clear`, and `graph-drop` raise `--timeout` to at least `300` seconds.
> - Set a new target to `RESTORING` before restoring a backup unchanged; use `MERGING` before merging into an existing graph.

### Asynchronous task management commands {#34-asynchronous-task-management-typetask-listtask-gettask-deletetask-cancel-and-task-clear}

| Command | Key options | Description |
| --- | --- | --- |
| `task-list` | `--status`, `--limit` (default `-1`; explicit values must be positive) | List tasks; statuses are case insensitive: `UNKNOWN`, `NEW`, `QUEUED`, `RESTORING`, `RUNNING`, `SUCCESS`, `CANCELLED`, `FAILED` |
| `task-get` | `--task-id` (required) | Show task details |
| `task-delete` | `--task-id` (required) | Delete a task record |
| `task-cancel` | `--task-id` (required) | Cancel a task |
| `task-clear` | `--force` | Clear completed tasks; with `--force`, cancel unfinished tasks first and clear all |
{.wide .expand}

### Gremlin execution commands {#35-gremlin-typegremlin-execute-and-gremlin-schedule}

> [!WARNING]
> Gremlin can modify data or invoke system calls. Use it only in trusted networks; configure Server [authentication](/docs/config/config-authentication/)
> and an IP allowlist, and restrict execution access to authorized users.

| Command | Key options | Description |
| --- | --- | --- |
| `gremlin-execute` | `-f`/`--file` or `-s`/`--script` (exactly one required), `-a`/`--aliases`, `-b`/`--bindings`, `-l`/`--language` (default `gremlin-groovy`) | Execute synchronously and return results |
| `gremlin-schedule` | `-f`/`--file` or `-s`/`--script` (exactly one required), `-b`/`--bindings`, `-l`/`--language` (default `gremlin-groovy`) | Submit asynchronously and immediately return a task ID |
{.wide .expand}

`--file` is a UTF-8 script; `--aliases` and `--bindings` use `key1=value1,key2=value2,...`.

### Backup, restore, and migration commands {#36-backuprestore-type}

#### `backup`

Back up graph schema or data to local disk or HDFS in JSON or text format:

- `--format`: `json` (default) or `text`; only JSON can be restored.
- `--all-properties`, `--properties`, `--label`: effective only for text; with `--label`, `--huge-types` must contain only `vertex` or `edge`.
- `--compress`: defaults to `true`.
- `-d`/`--directory`: defaults to `./{graphName}` locally or `{fs.default.name}/{graphName}` on HDFS.
- `-t`/`--huge-types`: comma-separated `all` (six types), `schema` (four schema types), or a combination of `vertex`, `edge`, `vertex_label`,
  `edge_label`, `property_key`, `index_label`.
- `-l`/`--log`: log directory, default `./logs`.
- `--retry`: retries, default `3`.
- `-T`/`--thread-num`: threads, default `Math.min(10, Math.max(4, CPUs / 2))`.
- `-s`/`--split-size`: default and minimum `1048576` (1M).
- `-D`: HDFS dynamic settings, for example `-Dfs.default.name=hdfs://localhost:9000`.

If `--timeout` is below `120` seconds, `backup` and the backup phase of `migrate` use `120` seconds.

#### `restore`

Restore a JSON backup to a target already in `RESTORING` or `MERGING` mode:

- `-d`/`--directory`, `-t`/`--huge-types`, `-l`/`--log`, `--retry`, `-T`/`--thread-num`, and `-D` mean the same as for `backup`.
- `--clean` deletes `--directory` after restoration, default `false`. Use only when there are no active writers and retained data is no longer needed.

> [!WARNING]
> **Restore failure**: Keep the backup and compare it with target schema and data before retrying.
> - `Failed to read` can occur after some writes have succeeded.
> - `The write outcome is unknown` means Server may have applied the write. For indexes, run `task-list` and wait for the matching build to finish.
> - Vertex and edge batches are subject to retry policies; check persisted data even without an unknown-outcome message.

#### `migrate`

Migrate the connected source graph to another HugeGraph Server:

- Target options: `--target-graph` (default `hugegraph`), `--target-url` (default `http://127.0.0.1:8081`), `--target-user`, `--target-password`,
  `--target-timeout`, `--target-trust-store-file`, and `--target-trust-store-password`.
- Backup and concurrency options: `-d`/`--directory`, `-t`/`--huge-types`, `-l`/`--log`, `--retry`, `-T`/`--thread-num`, `-s`/`--split-size`, `-D`, as
  for `backup`.
- `-m`/`--graph-mode`: target mode during migration, `RESTORING` (default) or `MERGING`.
- `--keep-local-data`: default `false`; automatic backup cleanup occurs only after migration succeeds and the target's original mode is restored.

> [!WARNING]
> **Exclusive output directories and migration failures**:
> - `backup`, `dump`, `auth-backup`, and `migrate` exclusively occupy their output directories, writing a `.hugegraph-backup` marker locally or on
>   HDFS. `migrate` requires a dedicated empty or nonexistent directory. Use a new directory for each migration or retry, and separate `--log`
>   directories for concurrent tasks. If a killed process leaves a marker, retry with a new directory.
> - If source backup shards still fail after retries, migration stops before restoring the target and retains downloaded chunks and `*_shards`
>   diagnostics. A new run clears old `*_shards` files from the log directory; save them or choose a new `--log` before retrying.
> - If the target is in **`LOADING`** mode, migration stops before changing mode or writing and retains the backup. Wait for Loader to finish and
>   retry with a new directory. A Server conflict while entering migration mode also stops without overwriting the mode.
> - If failure occurs **before any write is attempted**, migration tries to restore the target's original mode and retains the backup.
> - After **a write has been attempted**, failure may leave partial data; migration **retains the backup** and leaves the target **in maintenance
>   mode**. Keep it out of application traffic, inspect the data or rebuild a separate target from the retained backup, then check `graph-mode-get`
>   and restore the original mode using `graph-mode-set -m <original-mode>`. If restoring the mode after success fails, the tool reports the expected
>   original mode and retained backup path.

#### `schedule-backup`

Schedule `backup -t all` with crontab (local filesystem only), writing `{directory}/{graph}/hugegraph-backup-{yyMMddHHmm}/`:

- `-d`/`--directory` (required): relative paths resolve from the `hugegraph-tools` root. The parent `{directory}` must already exist, and
  `{directory}/{graph}` must not exist; the script runs `mkdir "$graph_dir"`.
- `--backup-num`: completed backups to retain, default `3`.
- `--interval`: five-field Linux crontab expression, default `"0 0 * * *"` (daily at 00:00).

> [!NOTE]
> - Completed `hugegraph-backup-*` directories rotate only after a **successful** backup, always keeping the newly published backup.
> - Ordinary failures retain up to `--backup-num` separate `.hugegraph-backup-failed-*` directories per graph, outside the completed quota.
>   Interrupted or unmarked staging directories require manual inspection and are not rotated.
> - Each graph has a `.hugegraph-backup-logs` directory; the next run may overwrite shard diagnostics. Save needed logs before retrying.
> - Explicit `--password` and `--trust-store-password` are rejected. Supply `HUGEGRAPH_PASSWORD` and `HUGEGRAPH_TRUST_STORE_PASSWORD` at execution
>   time; also pass `--trust-store-file` for a custom truststore or a changed built-in password. When migrating an existing schedule, configure
>   runtime credentials first, then remove password options and values from the cron entry; old explicit options take precedence.

#### `dump`

Export all vertices and edges (default `JsonFormatter`, output `vertex vertex-edge1 vertex-edge2...`). To customize the format, extend `Formatter` in
`hugegraph-tools/src/main/java/org/apache/hugegraph/formatter` and select it with `-f`:

- `-f`/`--formatter`: default `JsonFormatter`.
- `-d`/`--directory`, `-l`/`--log`, `--retry`, `-T`/`--thread-num`, `-s`/`--split-size`, `-D`: as for `backup`.

### Authentication data backup and restore {#37-authentication-data-backuprestore-type}

| Command | Key options | Description |
| --- | --- | --- |
| `auth-backup` | `-t`/`--types`, `--directory` (no `-d`), `--retry` (default `3`), `-D` | Back up authentication data; default local `./auth-backup-restore`, HDFS `{fs.default.name}/auth-backup-restore` |
| `auth-restore` | `-t`/`--types`, `--directory` (no `-d`), `--retry` (default `3`), `--strategy` (`stop`/`ignore`, default `stop`), `--init-password`, `-D` | Restore authentication data; `--init-password` is required when `--types` includes `user` |
{.wide .expand}

`--types` accepts `all` or a comma-separated combination of `user`, `group`, `target`, `belong`, and `access`. `belong` requires `user` and `group`;
`access` requires `group` and `target`.

### Legacy Server / Studio deployment (historical versions) {#38-install-the-deployment-type}

> [!WARNING]
> These commands apply only to early historical versions (Server `0.6.1~0.10.4`, Studio `0.6.1~0.10.0`), not current Server or Hubble.
> For new deployments see [Server Quick Start](/docs/quickstart/hugegraph/hugegraph-server/) and [Hubble Quick Start](/docs/quickstart/toolchain/hugegraph-hubble/).

| Command | Key options | Description |
| --- | --- | --- |
| `deploy` | `-v` (required), `-p` (required), `-m` (required for uninstalled/cached packages), `-u` (optional HTTPS) | Download, verify, and install Server and Studio |
| `clear` | `-p` (required) | Remove Server and Studio directories and tarballs; refuses while running and prompts before each removal |
| `start-all` | `-v`, `-p` (required) | Start installed Server and Studio |
| `stop-all` | — | Stop Server and Studio |
{.wide .expand}

`deploy` verification and download rules:

- `-v` must be listed in `bin/version-map.yaml` (`0.6`, `0.7`, `0.8`, `0.9`, `0.10`); the resolved `-p` path must not contain whitespace.
- For uninstalled packages, **including locally cached archives**, `-m` must provide a trusted `sha256sum`-format SHA-256 manifest using exact archive
  names; both Server and Studio are verified before extracting either.
- Default download prefixes are `https://github.com/apache` for Server (`apache/hugegraph`) and `https://github.com/hugegraph` for Studio
  (`hugegraph/hugegraph-studio`).
- `-u` requires an **HTTPS** mirror prefix, used for both packages and saved in `~/hugegraph-download-url-prefix`. Downloads use curl with certificate
  verification and HTTPS redirects.
- `deploy`, `start-all`, `clear`, and `stop-all` pass directly to `bin/*.sh`; global options and environment variables do not apply.

<span id="39-specific-command-parameters"></span>

> [!DETAILS]- View current CLI help
>
> To avoid stale parameter lists, use the help from the installed package:
>
> ```bash
> bin/hugegraph help
> bin/hugegraph help <subcommand>
> ```

### Common command examples {#310-specific-command-example}

#### 1. Execute Gremlin {#1-gremlin-statement}

```bash
# Execute synchronously
./bin/hugegraph --url http://127.0.0.1:8080 --graph hugegraph gremlin-execute --script 'g.V().count()'

# Execute asynchronously
./bin/hugegraph --url http://127.0.0.1:8080 --graph hugegraph gremlin-schedule --script 'g.V().count()'
```

#### 2. Show task status

```bash
./bin/hugegraph --url http://127.0.0.1:8080 --graph hugegraph task-list
./bin/hugegraph --url http://127.0.0.1:8080 --graph hugegraph task-list --limit 5
./bin/hugegraph --url http://127.0.0.1:8080 --graph hugegraph task-list --status success
```

#### 3. Set and show graph mode

```bash
./bin/hugegraph --url http://127.0.0.1:8080 --graph hugegraph graph-mode-set -m RESTORING
./bin/hugegraph --url http://127.0.0.1:8080 --graph hugegraph graph-mode-get
./bin/hugegraph --url http://127.0.0.1:8080 --graph hugegraph graph-list
```

#### 4. Cleanup Graph

```bash {class="td-code-command" lineNos=false}
./bin/hugegraph --url http://127.0.0.1:8080 --graph hugegraph graph-clear -c "I'm sure to delete all data"
```

<span id="6-periodic-backup-graph"></span>

#### 5. Backup and scheduled backup {#5-backup-graph}

```bash
# One full backup
./bin/hugegraph --url http://127.0.0.1:8080 --graph hugegraph backup -t all --directory ./backup-test

# Register a scheduled backup (./backup must exist and ./backup/hugegraph must not exist;
# provide the authentication password at runtime via HUGEGRAPH_PASSWORD)
mkdir -p ./backup
./bin/hugegraph --url http://127.0.0.1:8080 --graph hugegraph schedule-backup -d ./backup --interval "*/2 * * * *"
```

#### 6. Restore a graph {#7-recovery-graph}

```bash
# Set graph mode
./bin/hugegraph --url http://127.0.0.1:8080 --graph hugegraph graph-mode-set -m RESTORING

# Restore graph
./bin/hugegraph --url http://127.0.0.1:8080 --graph hugegraph restore -t all --directory ./backup-test

# Restore graph mode
./bin/hugegraph --url http://127.0.0.1:8080 --graph hugegraph graph-mode-set -m NONE
```

#### 7. Graph migration {#8-graph-migration}

```bash {class="td-code-command" lineNos=false}
./bin/hugegraph --url http://127.0.0.1:8080 --graph hugegraph migrate --target-url http://127.0.0.1:8090 --target-graph hugegraph
```

> [!NOTE]
> A source backup failure stops migration without writing changes to the target. After an attempted restore write fails, the target remains in maintenance
> mode and the backup is retained. Inspect `*_shards` diagnostics in `./logs/` and target `graph-mode-get` status; retry with a new backup directory.
