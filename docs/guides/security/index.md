# Security Report

LLMS index: [llms.txt](/llms.txt)

---

## Reporting New Security Problems with Apache HugeGraph

> [!WARNING]
> **Production security requirements**
>
> HugeGraph disables user authentication by default. In production, enable authentication and authorization, set `white_ip.status=enable`, maintain the IP allowlist, and grant minimum permissions. Do not expose Gremlin, Cypher, or other query endpoints directly to the public network. See the [IP allowlist API](/docs/clients/restful-api/other/). Isolate the Server process, for example with [Docker or Kubernetes](/docs/quickstart/hugegraph/hugegraph-server/#31-use-docker-container-convenient-for-testdev).
>
> Standard Server configuration writes authentication-proxy audit records to `audit-*.log`. Retain these files and restrict read access. `auth.audit_log_rate` controls the maximum per-user log output rate rather than serving as a dedicated audit-log on/off switch.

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

- The reporter privately sends the HugeGraph security list the affected versions, description, reproduction steps, and impact.
- The project security team works privately with the reporter on a fix. A `CVE` identifier can be requested after initial confirmation.
- The project releases an updated version of the affected software containing the fix.
- At an appropriate time, the project discloses the general issue and how to apply the fix, following ASF rules and omitting sensitive reproduction details.
- CVE publication and related steps follow the ASF security procedures.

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
Count vertices in `DEFAULT-hugegraph` with synchronous `POST /gremlin` by binding `g` to its traversal source:

```json
{"gremlin":"g.V().count()","aliases":{"g":"__g_DEFAULT-hugegraph"}}
```

| Existing code | `policy`-compatible action |
| --- | --- |
| `graph.traversal().V()` | Use `g.V()`. |
| `graph.addVertex(...)` | Use `g.addV('person').property('name', 'alice').iterate()` with a matching schema; pass an ID if required. |
| `graph.authManager()` | Use the REST management APIs, even as an administrator. |
| Trailing `tx().commit()` | Omit outside a Session; use a Session for explicit commit or rollback. |
| Threads or custom Java calls | Run them in your client application. |

- **Permissions and aliases:** With auth enabled, scripts and bytecode need `EXECUTE` on the graph's `GREMLIN`
  resource, including constants; missing it returns HTTP 403 or `FORBIDDEN`. Grant data access separately.
  Omitting `aliases` on a synchronous query requires `EXECUTE` on every registered graph.
- **Sessions:** With auth enabled, resend `aliases` on every Session request, including commit and rollback.
- **Async jobs:** Send `{"gremlin":"g.V().count()"}` to `POST /graphspaces/{space}/graphs/{graph}/jobs/gremlin`
  without `aliases`. The URL selects the target, where `graph` is the graph and `g` is its traversal source.
  Grant `EXECUTE` and task submission permission, then poll
  `GET /graphspaces/{space}/graphs/{graph}/tasks/{task_id}` for `task_status` and `task_result`.
  HTTP 201 confirms submission only.

**Temporary rollback:** Add `-Dhugegraph.script.security.mode=legacy` to each affected Server and Store JVM,
keep existing JVM flags, and restart. This removes the new policy checks and restores the old authorization behavior.
Keep `-s true` on Server and restrict network access. After migration, remove the override and restart each process.

For platform flag placement, timeouts, serializers, Cypher plugins, Store filters, and forwarding details, see the
[Groovy script policies guide](https://github.com/apache/hugegraph/blob/master/docs/security/groovy-script-policies.md).

---

Backlinks:

- [Maturity](/community/maturity/)
- [Release-1.8.0](/docs/changelog/hugegraph-1.8.0-release-notes/)
- [Install/Build HugeGraph Server](/docs/quickstart/hugegraph/hugegraph-server/)
