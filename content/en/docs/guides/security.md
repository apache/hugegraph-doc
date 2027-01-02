---
title: "Security Report"
linkTitle: "Security"
weight: 7
# Archives without their own security page link to this latest guide.
version_shared: true
---

> [!CAUTION]
> **Deployers are the first line of responsibility for production and public-facing security**
>
> Deployers and operators must take primary responsibility for security when HugeGraph is used in production or exposed to the public network.
> Follow **Zero Trust / Least Privilege** and combine multiple layers of defense:
>
> - **Enable authentication before deployment**: Enable authentication and authorization, replace default weak passwords, explicitly set a strong random
>   `auth.token_secret`, and grant least privilege by role and resource.
> - **Keep core ports off the public network**: Do not expose Gremlin, Cypher, PD, Store (whose HTTP interface has no built-in authentication), Vermeer,
>   or management interfaces directly to the public network. Allow access only through a controlled gateway, VPC/private network, or VPN.
> - **Combine access controls**: Use the `white_ip.status = enable` IP allowlist, HTTPS/TLS, a reverse proxy, firewall or security groups, and container
>   or process isolation together. No single mechanism replaces the full set of protections.
> - **Harden runtime and scripts**: Keep the Groovy `policy` enabled, use dedicated TLS certificates instead of the demonstration keystore, and promptly
>   upgrade to supported versions with CVE fixes.
> - **Keep audit records traceable**: Retain `audit-*.log` files and strictly limit read access. `auth.audit_log_rate` limits the maximum log output rate
>   per user; it is not an audit logging on/off switch.
>
> See the [IP allowlist API](/docs/clients/restful-api/other/), [authentication configuration](/docs/config/config-authentication/),
> [HTTPS configuration](/docs/config/config-https/), and [Server quickstart](/docs/quickstart/hugegraph/hugegraph-server/#31-use-docker-container-convenient-for-testdev)
> for process isolation.

![HugeGraph production defenses with TLS at the reverse proxy, Server authentication and RBAC, and network isolation for PD and Store](/images/docs/diagrams/security-defense-layers.png)

## Reporting New Security Problems with Apache HugeGraph

> [!WARNING]
> **Vulnerability reporting scope**
>
> The community has received many reports about the flexibility of graph query languages. Until the security architecture is refactored, known risks from DSL queries executed with **Auth disabled or deliberately skipped, outside an authorized session**, will **not be treated individually as new vulnerabilities**.
>
> Exploitation through **anonymous or unauthorized access despite Auth being enabled**, or **bypassing an IP allowlist or escaping a container** to cause serious privilege violations or system compromise, remains a high-risk security vulnerability. Please report these cases to the community.

Following ASF procedures, the HugeGraph community actively works to resolve security issues.

Report security issues privately to the dedicated security list first. See the [ASF security procedures](https://www.apache.org/security/committers.html) for details.

The security list handles **undisclosed** vulnerabilities and their resolution. Report ordinary software bugs through GitHub Issues/Discussions or the developer mailing list. Messages unrelated to security sent to the security list will be ignored.

Security mailing list: `security@hugegraph.apache.org`

The general vulnerability-handling process is:

1. The reporter privately sends the HugeGraph security list the affected versions, description, reproduction steps, and impact.
1. The project security team works privately with the reporter on a fix. A `CVE` identifier can be requested after initial confirmation.
1. The project releases an updated version of the affected software containing the fix.
1. At an appropriate time, the project discloses the general issue and how to apply the fix, following ASF rules and omitting sensitive reproduction details.
1. CVE publication and related steps follow the ASF security procedures.
{.steps}

## Known Security Vulnerabilities (CVEs)

### [HugeGraph](https://github.com/apache/hugegraph) main repository (Server/PD/Store)

- [CVE-2024-27348](https://www.cve.org/CVERecord?id=CVE-2024-27348): HugeGraph-Server - Command execution in gremlin
- [CVE-2024-27349](https://www.cve.org/CVERecord?id=CVE-2024-27349): HugeGraph-Server - Bypass whitelist in Auth mode
- [CVE-2024-43441](https://www.cve.org/CVERecord?id=CVE-2024-43441): HugeGraph-Server - Fixed JWT Token (Secret)
- [CVE-2025-26866](https://www.cve.org/CVERecord?id=CVE-2025-26866): HugeGraph-Server - RAFT and deserialization vulnerability

### [HugeGraph-Toolchain](https://github.com/apache/hugegraph-toolchain) repository (Hubble/Loader/Client/Tools/..)

- [CVE-2024-27347](https://www.cve.org/CVERecord?id=CVE-2024-27347): HugeGraph-Hubble - SSRF in Hubble connection page

## Upgrade Gremlin scripts for 1.8.0 {#groovy-script-policies}

Server and Store now enable Groovy script policies (`policy`) by default for Gremlin queries,
jobs, schema templates, and Store scan filters. Build and run on **Java 17**.
Remove any JVM option that installs a SecurityManager, because startup fails if one is present.
Test existing queries, serializers, and plugins in a test environment before upgrading production.

> [!DETAILS]- Expand `policy` compatibility table, permissions, and timeout limits
>
> Count vertices in `DEFAULT-hugegraph` with synchronous `POST /gremlin` by binding `g` to its traversal source:
>
> ```json
> {"gremlin":"g.V().count()","aliases":{"g":"__g_DEFAULT-hugegraph"}}
> ```
>
> | Existing code | `policy`-compatible action |
> | --- | --- |
> | `graph.traversal().V()` | Use `g.V()`. |
> | `graph.addVertex(...)` | Use `g.addV('person').property('name', 'alice').iterate()` with a matching schema; pass an ID if required. |
> | `graph.authManager()` | Use the REST management APIs, even as an administrator. |
> | Trailing `tx().commit()` | Omit outside a Session; use a Session for explicit commit or rollback. |
> | Threads or custom Java calls | Run them in your client application. |
>
> - **Permissions and aliases:** With auth enabled, scripts and bytecode need `EXECUTE` on the graph's `GREMLIN`
>   resource, including constants; missing it returns HTTP 403 or `FORBIDDEN`. Grant data access separately.
>   Omitting `aliases` on a synchronous query requires `EXECUTE` on every registered graph.
> - **Sessions:** With auth enabled, resend `aliases` on every Session request, including commit and rollback.
> - **Async jobs:** Send `{"gremlin":"g.V().count()"}` to `POST /graphspaces/{space}/graphs/{graph}/jobs/gremlin`
>   without `aliases`. The URL selects the target, where `graph` is the graph and `g` is its traversal source.
>   Grant `EXECUTE` and task submission permission, then poll
>   `GET /graphspaces/{space}/graphs/{graph}/tasks/{task_id}` for `task_status` and `task_result`.
>   HTTP 201 confirms submission only.
>
> - **Timeout limits in `policy` mode:**
>   - Synchronous Gremlin: `evaluationTimeout` in `conf/gremlin-server.yaml` is in milliseconds. Values from `1` to `30000` are retained;
>     values `<= 0` or greater than `30000` (such as `60000`) produce a startup warning and are capped at **30,000 ms**.
>   - Asynchronous Gremlin jobs: per-graph `task.gremlin_timeout` is in seconds, defaults to **300**, and permits **1–86,400**.
>   - The five-second client script compilation limit is independent. Increasing the asynchronous job timeout does not extend synchronous requests
>     or change `task.wait_timeout`.

> [!WARNING]
> **Authenticator migration and temporary rollback**
>
> - **`ConfigAuthenticator`:** Server authentication is **disabled by default**. In the standard `conf/rest-server.properties`,
>   `auth.authenticator` is commented out and `StandardAuthenticator` is only an example; `bin/enable-auth.sh` enables it.
>   The checked Server Java source contains no `ConfigAuthenticator` implementation, though older toolchain test configurations mentioned it.
>   When migrating to 1.8.0 and enabling authentication, use `StandardAuthenticator` and review the configuration.
> - **Temporary rollback:** Add `-Dhugegraph.script.security.mode=legacy` to each affected Server and Store JVM, keep existing JVM flags,
>   and restart. This removes the new policy checks and restores the old authorization behavior. Keep `-s true` on Server and restrict network
>   access. After migration, remove the override and restart each process.

For platform flag placement, timeouts, serializers, Cypher plugins, Store filters, and forwarding details, see the
[Groovy script policies guide](https://github.com/apache/hugegraph/blob/master/docs/security/groovy-script-policies.md).

## PD and Store network security boundary and debug switches

> [!WARNING]
> **PD and Store do not provide full API-level authentication; isolation is node/network-level**
>
> By design, **PD and Store are internal cluster components and must not be exposed publicly**. They do not implement full API-level authentication/authorization equivalent to HugeGraph Server (for example, Store HTTP management endpoints have no built-in admin auth, and PD REST uses a shared-secret Basic auth key). Their security boundary relies on **node/network-level isolation** — such as **Kubernetes NetworkPolicy, private VPC subnets, security groups, and cluster allowlists** — rather than API-level RBAC. Restrict PD and Store HTTP, gRPC, and Raft ports strictly to cluster nodes and controlled operator paths.

Development `/test` REST routes on PD and Store are unregistered by default and should only be enabled temporarily in isolated development environments:

- **PD:** set `pd.debug-rest.enabled: true` in `conf/application.yml` and restart PD.
- **Store:** append `-Dapp.debug-rest.enabled=true` to the Store service's local `JDK_JAVA_OPTIONS` and restart Store (read only by the Store JVM).

Standard management, health, and metrics routes are unaffected by these switches.

## PD and Store debug REST switches

Development `/test` REST routes are not registered by default. Enable them only temporarily in an isolated development environment:

- **PD:** Set `pd.debug-rest.enabled: true` in `conf/application.yml` and restart PD.
- **Store:** Append `-Dapp.debug-rest.enabled=true` to the Store service's local `JDK_JAVA_OPTIONS` and restart Store. Only the Store JVM reads it.

Normal management, health-check, and metrics routes are unaffected.
