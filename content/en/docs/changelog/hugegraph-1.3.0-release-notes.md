---
title: "HugeGraph 1.3.0 Release Notes"
linkTitle: "Release-1.3.0"
weight: 5
date: 2024-03-29
release_url: https://github.com/apache/hugegraph/releases/tag/1.3.0
---

{{< release-card >}}

## Runtime and Security Notes {.update tags="Runtime, Security, AI"}

> [!NOTE]
> - Prefer **Java 11** for `hugegraph`, Toolchain, and Commons. **1.3.0** was the last major release of these modules compatible with Java 8; Computer requires
>   Java 11.
> - Java 8 lacks some security protections available in Java 11. For production or publicly exposed services, use Java 11 and enable
>   [authentication](/docs/config/config-authentication/).
> - This release fixes several security issues. Upgrade to the latest version and enable authentication for online or publicly exposed services.

## Release Highlights

- **Server**: Enabled authentication at Docker startup ([#2403](https://github.com/apache/hugegraph/pull/2403)), added OpenTelemetry tracing
  ([#2477](https://github.com/apache/hugegraph/pull/2477)), optimized adjacent-edge queries ([#2408](https://github.com/apache/hugegraph/pull/2408)), and
  strengthened authentication URL checks ([#2422](https://github.com/apache/hugegraph/pull/2422)).
- **Toolchain and Commons**: Client and Commons support custom `OkHttpClient` and `RestClientConfig` parameters
  ([#590](https://github.com/apache/hugegraph-toolchain/pull/590), [#140](https://github.com/apache/hugegraph-commons/pull/140)).
- **First HugeGraph-AI release**: Added a Python client, LLM-based knowledge graph construction, HugeGraph RAG integration, and a Gradio demo
  ([#5](https://github.com/apache/hugegraph-ai/pull/5), [#7](https://github.com/apache/hugegraph-ai/pull/7),
  [#20](https://github.com/apache/hugegraph-ai/pull/20), [#30](https://github.com/apache/hugegraph-ai/pull/30)).


## hugegraph

> [!DETAILS]- **Show all Server PRs**
>
> **API Changes**
> * feat(api): optimize adjacent-edges query ([#2408](https://github.com/apache/hugegraph/pull/2408))
>
> **Feature Changes**
> - feat: support docker use the auth when starting ([#2403](https://github.com/apache/hugegraph/pull/2403))
> - feat: added the OpenTelemetry trace support ([#2477](https://github.com/apache/hugegraph/pull/2477))
>
> **Bug Fix**
> - fix(core): task restore interrupt problem on restart server ([#2401](https://github.com/apache/hugegraph/pull/2401))
> - fix(server): reinitialize the progress to set up graph auth friendly ([#2411](https://github.com/apache/hugegraph/pull/2411))
> - fix(chore): remove zgc in dockerfile for ARM env ([#2421](https://github.com/apache/hugegraph/pull/2421))
> - fix(server): make CacheManager constructor private to satisfy the singleton pattern ([#2432](https://github.com/apache/hugegraph/pull/2432))
> - fix(server): unify the license headers ([#2438](https://github.com/apache/hugegraph/pull/2438))
> - fix: format and clean code in dist and example modules ([#2441](https://github.com/apache/hugegraph/pull/2441))
> - fix: format and clean code in core module ([#2440](https://github.com/apache/hugegraph/pull/2440))
> - fix: format and clean code in modules ([#2439](https://github.com/apache/hugegraph/pull/2439))
> - fix(server): clean up the code ([#2456](https://github.com/apache/hugegraph/pull/2456))
> - fix(server): remove extra blank lines ([#2459](https://github.com/apache/hugegraph/pull/2459))
> - fix(server): add tip for gremlin api NPE with an empty query ([#2467](https://github.com/apache/hugegraph/pull/2467))
> - fix(server): fix the metric name when promthus collects hugegraph metric, see issue ([#2462](https://github.com/apache/hugegraph/pull/2462))
> - fix(server): `serverStarted` error when execute gremlin example ([#2473](https://github.com/apache/hugegraph/pull/2473))
> - fix(auth): enhance the URL check ([#2422](https://github.com/apache/hugegraph/pull/2422))
>
> **Option Changes**
> * refact(server): enhance the storage path in RocksDB & clean code ([#2491](https://github.com/apache/hugegraph/pull/2491))
>
> **Other Changes**
> - chore: add a license link ([#2398](https://github.com/apache/hugegraph/pull/2398))
> - doc: enhance NOTICE info to keep it clear ([#2409](https://github.com/apache/hugegraph/pull/2409))
> - chore(server): update swagger info for default server profile ([#2423](https://github.com/apache/hugegraph/pull/2423))
> - fix(server): unify license header for protobuf file ([#2448](https://github.com/apache/hugegraph/pull/2448))
> - chore: improve license header checker confs and pre-check header when validating ([#2445](https://github.com/apache/hugegraph/pull/2445))
> - chore: unify to call SchemaLabel.getLabelId() ([#2458](https://github.com/apache/hugegraph/pull/2458))
> - chore: refine the hg-style.xml specification ([#2457](https://github.com/apache/hugegraph/pull/2457))
> - chore: Add a newline formatting configuration and a comment for warning ([#2464](https://github.com/apache/hugegraph/pull/2464))
> - chore(server): clear context after req done ([#2470](https://github.com/apache/hugegraph/pull/2470))

## hugegraph-toolchain

> [!DETAILS]- **Show all Toolchain PRs**
>
> **Feature Changes**
> * fix(loader): update shade plugin for spark loader ([#566](https://github.com/apache/hugegraph-toolchain/pull/566))
> * fix(hubble): yarn install timeout in arm64 ([#583](https://github.com/apache/hugegraph-toolchain/pull/583))
> * fix(loader): support file name with prefix for hdfs source ([#571](https://github.com/apache/hugegraph-toolchain/pull/571))
> * feat(hubble): warp the exception info in HugeClientUtil ([#589](https://github.com/apache/hugegraph-toolchain/pull/589))
>
> **Bug Fix**
> * fix: concurrency issue causing file overwrite due to identical filenames ([#572](https://github.com/apache/hugegraph-toolchain/pull/572))
>
> **Option Changes**
> * feat(client): support user defined OKHTTPClient configs ([#590](https://github.com/apache/hugegraph-toolchain/pull/590))
>
> **Other Changes**
> * doc: update copyright date(year) in NOTICE ([#567](https://github.com/apache/hugegraph-toolchain/pull/567))
> * chore(deps): bump ip from 1.1.5 to 1.1.9 in /hugegraph-hubble/hubble-fe ([#580](https://github.com/apache/hugegraph-toolchain/pull/580))
> * refactor(hubble): enhance maven front plugin ([#568](https://github.com/apache/hugegraph-toolchain/pull/568))
> * chore(deps): bump es5-ext from 0.10.53 to 0.10.63 in /hugegraph-hubble/hubble-fe ([#582](https://github.com/apache/hugegraph-toolchain/pull/582))
> * chore(hubble): Enhance code style in hubble ([#592](https://github.com/apache/hugegraph-toolchain/pull/592))
> * chore: upgrade version to 1.3.0 ([#596](https://github.com/apache/hugegraph-toolchain/pull/596))
> * chore(ci): update profile commit id for 1.3 ([#597](https://github.com/apache/hugegraph-toolchain/pull/597))

## hugegraph-commons

> [!DETAILS]- **Show all Commons PRs**
>
> **Feature Changes**
> * feat: support user defined RestClientConfig/HTTPClient params ([#140](https://github.com/apache/hugegraph-commons/pull/140))
>
> **Other Changes**
> * chore: disable clean flatten for deploy ([#141](https://github.com/apache/hugegraph-commons/pull/141))

## hugegraph-ai

This first hugegraph-ai release includes a Python client, LLM-based knowledge graph construction, HugeGraph RAG integration, and a Gradio demo.

> [!DETAILS]- **Show all AI PRs**
>
> **Feature Changes**
> * feat: initialize hugegraph python client ([#5](https://github.com/apache/hugegraph-ai/pull/5))
> * feat(llm): knowledge graph construction by llm ([#7](https://github.com/apache/hugegraph-ai/pull/7))
> * feat: initialize rag based on HugeGraph ([#20](https://github.com/apache/hugegraph-ai/pull/20))
> * feat(client): add variables api and test ([#24](https://github.com/apache/hugegraph-ai/pull/24))
> * feat: add llm wenxinyiyan & config util & spo_triple_extract ([#27](https://github.com/apache/hugegraph-ai/pull/27))
> * feat: add auth&metric&traverser&task api and ut ([#28](https://github.com/apache/hugegraph-ai/pull/28))
> * feat: refactor construct knowledge graph task ([#29](https://github.com/apache/hugegraph-ai/pull/29))
> * feat: Introduce gradio for creating interactive and visual demo ([#30](https://github.com/apache/hugegraph-ai/pull/30))
>
> **Bug Fix**
> * fix: invalid GitHub label ([#3](https://github.com/apache/hugegraph-ai/pull/3))
> * fix: import error ([#13](https://github.com/apache/hugegraph-ai/pull/13))
> * fix: function getEdgeByPage(): the generated query url does not include the parameter page ([#15](https://github.com/apache/hugegraph-ai/pull/15))
> * fix: issue template ([#23](https://github.com/apache/hugegraph-ai/pull/23))
> * fix: base-ref/head-ref missed in dependency-check-ci on branch push ([#25](https://github.com/apache/hugegraph-ai/pull/25))
>
> **Other Changes**
> * chore: add asf.yaml and ISSUE_TEMPLATE ([#1](https://github.com/apache/hugegraph-ai/pull/1))
> * Bump urllib3 from 2.0.3 to 2.0.7 in /hugegraph-python ([#8](https://github.com/apache/hugegraph-ai/pull/8))
> * chore: create .gitignore file for py ([#9](https://github.com/apache/hugegraph-ai/pull/9))
> * refact: improve project structure & add some basic CI ([#17](https://github.com/apache/hugegraph-ai/pull/17))
> * chore: Update LICENSE and NOTICE ([#31](https://github.com/apache/hugegraph-ai/pull/31))
> * chore: add release scripts ([#33](https://github.com/apache/hugegraph-ai/pull/33))
> * chore: change file chmod 755 ([#34](https://github.com/apache/hugegraph-ai/pull/34))

## Release Details

See the full release notes and contributor lists in each repository:

- [Server Release Notes](https://github.com/apache/hugegraph/releases)
- [Toolchain Release Notes](https://github.com/apache/hugegraph-toolchain/releases)
- [AI Release Notes](https://github.com/apache/hugegraph-ai/releases)
- [Commons Release Notes](https://github.com/apache/hugegraph-commons/releases)
{.cards .td-cards-list}
