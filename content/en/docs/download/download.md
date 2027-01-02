---
title: "Download Apache HugeGraph"
linkTitle: "Download"
weight: 2
search_keywords: [HugeGraph download, release artifacts, SHA512]
search_boost: 3
---


> [!NOTE]
> - Use published packages. Current Server and Toolchain `master` use **Java 17**. Java 11 is recommended for Server 1.7.0; see the
>   [Server startup guide](/docs/quickstart/hugegraph/hugegraph-server/#21-install-java-11-jdk-11) for other supported JDKs.
>   Check each versioned quick start for AI, Vermeer, and other component runtime requirements.
> - Verify downloads using the corresponding SHA512 hash, signature, and [project KEYS](https://downloads.apache.org/hugegraph/KEYS).
> - See [Validate Release](/docs/contribution-guidelines/validate-release/) and the [ASF verification instructions](https://www.apache.org/dyn/closer.cgi#verify).
> - Major release components generally share version numbers. Check the actual release version before using Maven dependencies such as
>   `client/loader/hubble/common`; see the [Maven example](https://github.com/apache/hugegraph-toolchain#maven-dependencies).
> - After HugeGraph graduated in January 2026, download paths moved from `/incubator/hugegraph` to `/hugegraph`.
>   Historical release filenames may still include `-incubating-`.
> - To build from source, see the [build guide](/docs/quickstart/hugegraph/hugegraph-server/).

The `src` suffix identifies a source archive that must be compiled according to the component guide; its directory cannot be used like a binary distribution to run startup scripts. Master may include unreleased configuration or APIs. When using release packages below or versioned container images, check the applicability notes in the documentation.

## Latest Version

{{< asf-downloads latest >}}

---

## Archived Versions

Earlier archived releases are also available in the [ASF Archive](https://archive.apache.org/dist/hugegraph/).

> [!DETAILS]- Runtime requirements for historical releases
> 1. Migrate to the latest release; the community no longer maintains pre-`1.0.0` releases (non-ASF versions).
> 2. `1.3.0` is the last major version compatible with Java 8. Older Java versions carry potential security and performance risks.
> 3. Starting with `1.5.0`, Java 11 is required; current `master` (1.8.0+) requires Java 17.

{{< asf-downloads archived >}}
