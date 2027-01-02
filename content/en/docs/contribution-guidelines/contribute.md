---
title: "Contribute to the HugeGraph Community"
linkTitle: "Contribution Process"
weight: 1
description: "Prepare a HugeGraph pull request with matching docs, affected tests, license updates, both required visuals, and evidence for CI and review."
---

Contributors and coding agents follow the same rules. Read `AGENTS.md` at the repository root and in each affected module, then read
[`docs/CONTRIBUTING.md`](https://github.com/apache/hugegraph/blob/master/docs/CONTRIBUTING.md).
For large or cross-module changes, agree on the scope in [GitHub Issues](https://github.com/apache/hugegraph/issues) first.

```text
  1. Topic branch → 2. Code + docs → 3. Format & test
                                            │
                                            ▼
  6. Merge ← 5. CI + Review ← 4. PR (Unicode + PNG/GIF)
                  ╰── Findings → Revise ──╯
```

![HugeGraph contribution workflow: topic branch, matching docs, affected tests, dual-visual PR description, CI and review loop, merge](/images/docs/diagrams/contribute-workflow.gif)
{width="1400" height="640"}

## 1. Scope, style and commits

1. **Keep one topic per branch.** Develop on a separate branch or worktree off `master`. Preserve existing uncommitted work.
   Stage only relevant files and exclude unrelated refactoring and temporary output.
1. **Match the build and style rules.** Use **JDK 17** and **Maven 3.6.3+** on `master`. Keep Resolver validation enabled on Maven 3.10+.
   Follow `.editorconfig` and `style/checkstyle.xml` for Java. Use four spaces, a 120-column limit and explicit imports.
1. **Write commit and PR titles in English** using `type(scope): description`. Omit the scope if unclear.
   - Choose `feat`, `fix`, `chore`, `docs`, `refactor` or `BREAKING CHANGE`.
   - Start the description with a lowercase verb, keep it under 50 characters and preserve technical identifiers.
   - Summarize the change in 3–5 points in the body. Use `Closes #1234` only when the PR resolves that issue.
{.steps .td-steps-compact}

## 2. Module boundaries and builds

For Toolchain, Computer and AI, follow each repository's `AGENTS.md`. In [apache/hugegraph](https://github.com/apache/hugegraph), Server has two storage paths.

```text
Server (hugegraph-server) — graph engine and REST, Gremlin and Cypher APIs
  ├─ RocksDB — embedded local storage
  └─ HStore adapter → Store client → Store — partitioned data and Raft

PD       — scheduling and metadata for Server and Store
Struct   — shared IDs, query types and binary codecs for Server and Store
Commons  — utilities and RPC with separate build and test flags
```

> [!DETAILS]- Maven modules in the main repository
>
> | Path | Submodules |
> | --- | --- |
> | `hugegraph-server/` | `hugegraph-core/`, `hugegraph-api/`, `hugegraph-example/`, `hugegraph-dist/`, `hugegraph-test/`, `hugegraph-rocksdb/`, `hugegraph-hbase/`, `hugegraph-hstore/` |
> | `hugegraph-pd/` | `hg-pd-common/`, `hg-pd-client/`, `hg-pd-core/`, `hg-pd-service/`, `hg-pd-dist/`, `hg-pd-cli/`, `hg-pd-grpc/`, `hg-pd-test/` |
> | `hugegraph-store/` | `hg-store-common/`, `hg-store-client/`, `hg-store-core/`, `hg-store-node/`, `hg-store-dist/`, `hg-store-cli/`, `hg-store-grpc/`, `hg-store-rocksdb/`, `hg-store-test/` |
> | `hugegraph-commons/` | `hugegraph-common/`, `hugegraph-rpc/` |
> | `hugegraph-cluster-test/` | `hugegraph-clustertest-minicluster/`, `hugegraph-clustertest-dist/`, `hugegraph-clustertest-test/` |
> | Other root modules | `hugegraph-struct/`, `install-dist/` |
>
> `hugegraph-server/hugegraph-hstore/` is the Server adapter. `hugegraph-store/` runs the storage nodes.
> PD and Store generate Java from `.proto` files in their respective `hg-*-grpc/src/main/java/` directories.
> See [Shared foundation modules and Java migration](/docs/guides/shared-foundation-migration/).

The root POM uses Maven's CI-friendly `${revision}`. Run a full install before building a module in isolation.
When building distributed components separately, follow **`Struct → PD → Store → Server`**.

```bash {tab="Full install"}
mvn clean install -DskipTests -Dmaven.javadoc.skip=true
```
```bash {tab="Before pushing"}
mvn editorconfig:format
# Check the formatter diff before staging to exclude unrelated changes.
mvn clean compile -Dmaven.javadoc.skip=true
```
```bash {tab="Affected tests"}
# Core with Memory and API with RocksDB
mvn test -pl hugegraph-server/hugegraph-test -am -P core-test,memory
mvn test -pl hugegraph-server/hugegraph-test -am -P api-test,rocksdb

# Commons skips tests by default. Enable them explicitly.
mvn test -pl hugegraph-commons/hugegraph-common,hugegraph-commons/hugegraph-rpc -DskipCommonsTests=false
```

> [!WARNING]
> **A build that skips tests cannot verify behavior.** For behavior changes, run affected module tests and add regression coverage.
> For documentation alone, check site links, paths and `git diff --check`.

## 3. Documentation and dependency checks {#make-and-verify-changes}

Update in-repository docs **in the same PR** for user-visible feature, configuration or deployment changes.
If the website also needs an update, link a paired [apache/hugegraph-doc](https://github.com/apache/hugegraph-doc) PR and coordinate both merges.
A follow-up issue alone leaves the docs requirement open.

When adding or upgrading dependencies, update all three locations.

- Root `LICENSE` and `NOTICE`
- `install-dist/release-docs/` including `LICENSE`, `NOTICE` and `licenses/`
- `install-dist/scripts/dependency/known-dependencies.txt`

> [!DETAILS]- Regenerate and check the dependency inventory
>
> Build Server, PD and Store distributions at the same revision. From the repository root, run
>
> ```bash
> mvn clean install -DskipTests -Dmaven.javadoc.skip=true
> bash install-dist/scripts/dependency/regenerate_known_dependencies.sh
> ```
>
> Collection must fail if any distribution is missing. POMs alone cannot establish what ships.
> Check Maven runtime dependencies, flat and nested JARs and Spring Boot `BOOT-INF/lib`.
> Review additions, removals, licenses and relevant platform or profile variants.

## 4. Write the PR description

Use the three headings in the [PR template](https://github.com/apache/hugegraph/blob/master/.github/PULL_REQUEST_TEMPLATE.md).
Finish with one line for impact and docs. This example assumes an internal test change.

```markdown
## Problem and context

## Main Changes

## Verifying these changes

**Impact** Tests only · **Docs** `Doc - No Need`
```

Follow the [PR writing guide](https://github.com/apache/hugegraph/blob/master/docs/CONTRIBUTING.md#write-the-pr-description) for each section.

- **Problem and context** — Give a concrete input, setup, observed result, consequence, cause and expected behavior.
  For test-only PRs, open with the incorrect expectation, the corrected expectation and whether production behavior changes.
- **Main Changes** — Explain the decision, rationale, trade-off and what stays unchanged. Include both visuals below.
- **Verifying these changes** — **Lead with a bold conclusion.** Show which result catches the regression, what a control or boundary case rules out
  and which limitations remain. Test the current default configuration first.
  - Keep decisive evidence and limitations visible. Put lengthy supporting cases in a closed `<details>` block with a descriptive `<summary>`.
  - Omit command logs, CI summaries, hashes, job IDs, test totals and image publishing steps.
- **Impact** — Name `Dependencies`, `Configuration`, `Public API` or another specific impact. Use `None` or `Tests only` when applicable.
- **Docs** — Link `Doc - Done` to the updated docs or paired PR. Use `Doc - No Need` for internal changes only. **`Doc - TODO` blocks merge.**

### Required visuals in Main Changes

Except for typo-only fixes, every PR needs **both a compact Unicode diagram and at least one inline PNG or GIF**.
This minimum applies to the whole PR. The visuals can answer different questions. Put the highest-risk comparison first.

**Unicode diagram.** Use a fenced `text` block. Aim for **about 32 columns** for short diagrams and check readability at **360 px with images hidden**.
ASCII sketches, screenshots and Mermaid cannot replace the Unicode diagram. Avoid Graphviz and generic chains of text boxes. Reserve trees for real branches.

```text {tab="Compare fields"}
Key      Source   Copy
prefix   0xFFFE → 0x0000
suffix   k42      k42
value    v7       v7
```
```text {tab="Show a decision"}
One proven owner?
├─ Yes → Copy + verify v7
└─ No  → Stop (no write)
```

**Inline PNG or GIF.** Give each image one question, descriptive alt text and a one-sentence takeaway. Use HTML or SVG for precise geometry and labels.

- Distinguish illustrations from actual reproductions. Label outcomes forced by mocks or stubs, or show only the action under test.
- Label counts as `Calls per case` or `Total calls` and distinguish intermediate values from final results.

**Choose PNG for a comparison readers can make at a glance.** Use a short looping GIF when motion clarifies a state change or decision.
Keep the layout fixed, show the outcome in frame one and pause on key results. Keep the outcome visible or
label intermediate values for readers joining mid-loop.

Aim for **15–20 FPS, 6–15 seconds and under 1 MB**. These targets are flexible.
For example, [graph-id-flow.gif](https://github.com/apache/hugegraph/blob/master/.github/images/graph-id-flow.gif) uses
1400×590 pixels, 20 FPS and 250 frames over 12.5 seconds (about 490 KB).

**Host PR-only visuals separately.** Keep those images and their sources out of PR commits. Upload them to a separate GitHub Gist and embed
**revision-pinned raw URLs**. If upload is unavailable, provide the rendered files, alt text and draft copy. Keep the PR in Draft until the preview loads.

## 5. CI and review

[HugeGraph-Server CI](https://github.com/apache/hugegraph/blob/master/docs/ci.md) starts with the `check-license` precheck.
Branch protection in `.asf.yaml` requires **one approving review** and zero mandatory CI contexts. Investigate every failure.

### How CI selects tests

CI uses paths in the **cumulative PR diff against the merge base**. Titles and descriptions have no effect.
A docs-only commit on a PR with source changes still reruns the selected tests for the cumulative diff. CI neither reuses the previous result
nor skips to prechecks.

| Changed paths | Coverage |
| --- | --- |
| Server | Memory, RocksDB and macOS ARM smoke tests |
| PD, Store, Commons or Struct | Affected modules and known downstream consumers |
| Distributed contracts, protocols or metadata | Additional HStore and Cluster coverage |
| Unknown paths | Conservative fallback to `mainline` |
| Documentation only | Precheck only. Resources, fixtures, configuration, scripts and symlinks do not qualify. |

### Freshness, cancellation and retries

- A stale PR head fails the precheck. Advancing the base branch alone leaves the run valid.
- A new PR head or push to `master` cancels the previous automatic run for the same PR or ref.
- Automatic retries are disabled. Diagnose the failure before using GitHub's native rerun.
- Under **Actions → HugeGraph-Server CI → Run workflow**, select a `test-set` manually.
  Options are `dependencies`, `mainline`, `distributed`, `macos-arm`, `hbase`, `riscv64`, `codeql` and `full`.
  The scheduled full run starts on Mondays at 06:00 (Asia/Singapore).

### Finish review

Check the full diff for stray scripts, logs and generated reports. Verify the description and images against the latest diff on desktop,
then read the description at 360 px with images hidden. For complex changes, arrange an independent read-only review when possible.

Address findings within the agreed scope and rerun affected checks before resolving discussions. A maintainer merges once review requirements are met.
Follow the ASF [Contributor Agreement]({{< ref path="/docs/CLA.md" lang="en" >}}) process.
