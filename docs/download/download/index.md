# Download Apache HugeGraph

LLMS index: [llms.txt](/llms.txt)

---

> Instructions:
> 
> - Use published packages. Java 11 is recommended for Server 1.7.0; see the [Server startup guide](/docs/quickstart/hugegraph/hugegraph-server/#21-install-java-11-jdk-11) for other supported JDKs. Check each component's versioned quick start for Toolchain, AI, Vermeer, and other runtime requirements.
> - To verify downloads, use the corresponding hash (SHA512), signature, and [Project Signature Verification KEYS](https://downloads.apache.org/hugegraph/KEYS).
> - Instructions for checking hash (SHA512) and signatures are on the [Validate Release](/docs/contribution-guidelines/validate-release/) page, and you can also refer to [ASF official instructions](https://www.apache.org/dyn/closer.cgi#verify).
> - Note: The version numbers of all components of HugeGraph have been kept consistent, and the version numbers of Maven repositories such as `client/loader/hubble/common` are the same. You can refer to these for dependency references [maven example](https://github.com/apache/hugegraph-toolchain#maven-dependencies).
> - Compatibility note: after HugeGraph graduated in January 2026, download paths moved from `/incubator/hugegraph` to `/hugegraph`. Historical release file names may still include `-incubating-`.
> - To build from source, refer to [build from source](/docs/quickstart/hugegraph/hugegraph-server/).

The `src` suffix identifies a source archive that must be compiled according to the component guide; its directory cannot be used like a binary distribution to run startup scripts. Master may include unreleased configuration or APIs. When using release packages below or versioned container images, check the applicability notes in the documentation.

### Latest Version

<section class="hg-asf-release" id="hg-dl-1-7-0">
  <ul class="hg-asf-release__meta">
    <li><strong>Version:</strong> 1.7.0</li>
    <li><strong>Release Date:</strong> 2025-11-28</li>
    <li><a href="/docs/changelog/hugegraph-1.7.0-release-notes/">Release Notes</a></li>
  </ul>
  <div class="td-asset-list td-asset-list--static hg-asf-release__assets">
    <div class="td-asset-list__table-wrap" tabindex="0" role="region" data-td-asset-table-scroll
      aria-label="Download asset · Apache HugeGraph 1.7.0">
      <table class="td-asset-list__table">
        <caption class="visually-hidden">Download asset · Apache HugeGraph 1.7.0</caption>
        <thead>
          <tr>
            <th scope="col">Component</th>
            <th scope="col">Type</th>
            <th scope="col">Download (ASF mirror)</th>
            <th scope="col">ASC</th>
            <th scope="col">SHA512</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td>Server</td>
            <td>Binary</td>
            <td class="td-asset-list__file">
              <a href="https://www.apache.org/dyn/closer.lua/hugegraph/1.7.0/apache-hugegraph-incubating-1.7.0.tar.gz?action=download" dir="auto"
                aria-label="Download asset: apache-hugegraph-incubating-1.7.0.tar.gz"><code>apache-hugegraph-incubating-1.7.0.tar.gz</code></a>
            </td>
            <td><a href="https://downloads.apache.org/hugegraph/1.7.0/apache-hugegraph-incubating-1.7.0.tar.gz.asc" aria-label="ASC: apache-hugegraph-incubating-1.7.0.tar.gz">ASC</a></td>
            <td><a href="https://downloads.apache.org/hugegraph/1.7.0/apache-hugegraph-incubating-1.7.0.tar.gz.sha512" aria-label="SHA512: apache-hugegraph-incubating-1.7.0.tar.gz">SHA512</a></td>
          </tr>
          <tr>
            <td>Toolchain</td>
            <td>Binary</td>
            <td class="td-asset-list__file">
              <a href="https://www.apache.org/dyn/closer.lua/hugegraph/1.7.0/apache-hugegraph-toolchain-incubating-1.7.0.tar.gz?action=download" dir="auto"
                aria-label="Download asset: apache-hugegraph-toolchain-incubating-1.7.0.tar.gz"><code>apache-hugegraph-toolchain-incubating-1.7.0.tar.gz</code></a>
            </td>
            <td><a href="https://downloads.apache.org/hugegraph/1.7.0/apache-hugegraph-toolchain-incubating-1.7.0.tar.gz.asc" aria-label="ASC: apache-hugegraph-toolchain-incubating-1.7.0.tar.gz">ASC</a></td>
            <td><a href="https://downloads.apache.org/hugegraph/1.7.0/apache-hugegraph-toolchain-incubating-1.7.0.tar.gz.sha512" aria-label="SHA512: apache-hugegraph-toolchain-incubating-1.7.0.tar.gz">SHA512</a></td>
          </tr>
          <tr>
            <td>Server</td>
            <td>Source</td>
            <td class="td-asset-list__file">
              <a href="https://www.apache.org/dyn/closer.lua/hugegraph/1.7.0/apache-hugegraph-incubating-1.7.0-src.tar.gz?action=download" dir="auto"
                aria-label="Download asset: apache-hugegraph-incubating-1.7.0-src.tar.gz"><code>apache-hugegraph-incubating-1.7.0-src.tar.gz</code></a>
            </td>
            <td><a href="https://downloads.apache.org/hugegraph/1.7.0/apache-hugegraph-incubating-1.7.0-src.tar.gz.asc" aria-label="ASC: apache-hugegraph-incubating-1.7.0-src.tar.gz">ASC</a></td>
            <td><a href="https://downloads.apache.org/hugegraph/1.7.0/apache-hugegraph-incubating-1.7.0-src.tar.gz.sha512" aria-label="SHA512: apache-hugegraph-incubating-1.7.0-src.tar.gz">SHA512</a></td>
          </tr>
          <tr>
            <td>Toolchain</td>
            <td>Source</td>
            <td class="td-asset-list__file">
              <a href="https://www.apache.org/dyn/closer.lua/hugegraph/1.7.0/apache-hugegraph-toolchain-incubating-1.7.0-src.tar.gz?action=download" dir="auto"
                aria-label="Download asset: apache-hugegraph-toolchain-incubating-1.7.0-src.tar.gz"><code>apache-hugegraph-toolchain-incubating-1.7.0-src.tar.gz</code></a>
            </td>
            <td><a href="https://downloads.apache.org/hugegraph/1.7.0/apache-hugegraph-toolchain-incubating-1.7.0-src.tar.gz.asc" aria-label="ASC: apache-hugegraph-toolchain-incubating-1.7.0-src.tar.gz">ASC</a></td>
            <td><a href="https://downloads.apache.org/hugegraph/1.7.0/apache-hugegraph-toolchain-incubating-1.7.0-src.tar.gz.sha512" aria-label="SHA512: apache-hugegraph-toolchain-incubating-1.7.0-src.tar.gz">SHA512</a></td>
          </tr>
          <tr>
            <td>AI</td>
            <td>Source</td>
            <td class="td-asset-list__file">
              <a href="https://www.apache.org/dyn/closer.lua/hugegraph/1.7.0/apache-hugegraph-ai-incubating-1.7.0-src.tar.gz?action=download" dir="auto"
                aria-label="Download asset: apache-hugegraph-ai-incubating-1.7.0-src.tar.gz"><code>apache-hugegraph-ai-incubating-1.7.0-src.tar.gz</code></a>
            </td>
            <td><a href="https://downloads.apache.org/hugegraph/1.7.0/apache-hugegraph-ai-incubating-1.7.0-src.tar.gz.asc" aria-label="ASC: apache-hugegraph-ai-incubating-1.7.0-src.tar.gz">ASC</a></td>
            <td><a href="https://downloads.apache.org/hugegraph/1.7.0/apache-hugegraph-ai-incubating-1.7.0-src.tar.gz.sha512" aria-label="SHA512: apache-hugegraph-ai-incubating-1.7.0-src.tar.gz">SHA512</a></td>
          </tr>
          <tr>
            <td>Computer</td>
            <td>Source</td>
            <td class="td-asset-list__file">
              <a href="https://www.apache.org/dyn/closer.lua/hugegraph/1.7.0/apache-hugegraph-computer-incubating-1.7.0-src.tar.gz?action=download" dir="auto"
                aria-label="Download asset: apache-hugegraph-computer-incubating-1.7.0-src.tar.gz"><code>apache-hugegraph-computer-incubating-1.7.0-src.tar.gz</code></a>
            </td>
            <td><a href="https://downloads.apache.org/hugegraph/1.7.0/apache-hugegraph-computer-incubating-1.7.0-src.tar.gz.asc" aria-label="ASC: apache-hugegraph-computer-incubating-1.7.0-src.tar.gz">ASC</a></td>
            <td><a href="https://downloads.apache.org/hugegraph/1.7.0/apache-hugegraph-computer-incubating-1.7.0-src.tar.gz.sha512" aria-label="SHA512: apache-hugegraph-computer-incubating-1.7.0-src.tar.gz">SHA512</a></td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</section>
<p class="hg-asf-release__note">Source archives are the official Apache Software Foundation releases; binary packages are convenience builds made from them. All files are served from ASF mirrors, with signatures and checksums hosted on downloads.apache.org. Source archives generated automatically by GitHub are not ASF releases.</p>

---

### Archived Versions

> Note: `1.3.0` is the last major version compatible with Java8, please switch to or migrate to Java11 as soon as possible (lower versions of Java have potentially more SEC risks and performance impacts). Starting from version `1.5.0`, a Java11 runtime environment is required.

<section class="hg-asf-release" id="hg-dl-1-5-0">
  <h4 class="hg-asf-release__heading">1.5.0</h4>
  <ul class="hg-asf-release__meta">
    <li><strong>Version:</strong> 1.5.0</li>
    <li><strong>Release Date:</strong> 2024-12-10</li>
    <li><a href="/docs/changelog/hugegraph-1.5.0-release-notes/">Release Notes</a></li>
  </ul>
  <div class="td-asset-list td-asset-list--static hg-asf-release__assets">
    <div class="td-asset-list__table-wrap" tabindex="0" role="region" data-td-asset-table-scroll
      aria-label="Download asset · Apache HugeGraph 1.5.0">
      <table class="td-asset-list__table">
        <caption class="visually-hidden">Download asset · Apache HugeGraph 1.5.0</caption>
        <thead>
          <tr>
            <th scope="col">Component</th>
            <th scope="col">Type</th>
            <th scope="col">Download (ASF mirror)</th>
            <th scope="col">ASC</th>
            <th scope="col">SHA512</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td>Server</td>
            <td>Binary</td>
            <td class="td-asset-list__file">
              <a href="https://www.apache.org/dyn/closer.lua/hugegraph/1.5.0/apache-hugegraph-incubating-1.5.0.tar.gz?action=download" dir="auto"
                aria-label="Download asset: apache-hugegraph-incubating-1.5.0.tar.gz"><code>apache-hugegraph-incubating-1.5.0.tar.gz</code></a>
            </td>
            <td><a href="https://downloads.apache.org/hugegraph/1.5.0/apache-hugegraph-incubating-1.5.0.tar.gz.asc" aria-label="ASC: apache-hugegraph-incubating-1.5.0.tar.gz">ASC</a></td>
            <td><a href="https://downloads.apache.org/hugegraph/1.5.0/apache-hugegraph-incubating-1.5.0.tar.gz.sha512" aria-label="SHA512: apache-hugegraph-incubating-1.5.0.tar.gz">SHA512</a></td>
          </tr>
          <tr>
            <td>Toolchain</td>
            <td>Binary</td>
            <td class="td-asset-list__file">
              <a href="https://www.apache.org/dyn/closer.lua/hugegraph/1.5.0/apache-hugegraph-toolchain-incubating-1.5.0.tar.gz?action=download" dir="auto"
                aria-label="Download asset: apache-hugegraph-toolchain-incubating-1.5.0.tar.gz"><code>apache-hugegraph-toolchain-incubating-1.5.0.tar.gz</code></a>
            </td>
            <td><a href="https://downloads.apache.org/hugegraph/1.5.0/apache-hugegraph-toolchain-incubating-1.5.0.tar.gz.asc" aria-label="ASC: apache-hugegraph-toolchain-incubating-1.5.0.tar.gz">ASC</a></td>
            <td><a href="https://downloads.apache.org/hugegraph/1.5.0/apache-hugegraph-toolchain-incubating-1.5.0.tar.gz.sha512" aria-label="SHA512: apache-hugegraph-toolchain-incubating-1.5.0.tar.gz">SHA512</a></td>
          </tr>
          <tr>
            <td>Server</td>
            <td>Source</td>
            <td class="td-asset-list__file">
              <a href="https://www.apache.org/dyn/closer.lua/hugegraph/1.5.0/apache-hugegraph-incubating-1.5.0-src.tar.gz?action=download" dir="auto"
                aria-label="Download asset: apache-hugegraph-incubating-1.5.0-src.tar.gz"><code>apache-hugegraph-incubating-1.5.0-src.tar.gz</code></a>
            </td>
            <td><a href="https://downloads.apache.org/hugegraph/1.5.0/apache-hugegraph-incubating-1.5.0-src.tar.gz.asc" aria-label="ASC: apache-hugegraph-incubating-1.5.0-src.tar.gz">ASC</a></td>
            <td><a href="https://downloads.apache.org/hugegraph/1.5.0/apache-hugegraph-incubating-1.5.0-src.tar.gz.sha512" aria-label="SHA512: apache-hugegraph-incubating-1.5.0-src.tar.gz">SHA512</a></td>
          </tr>
          <tr>
            <td>Toolchain</td>
            <td>Source</td>
            <td class="td-asset-list__file">
              <a href="https://www.apache.org/dyn/closer.lua/hugegraph/1.5.0/apache-hugegraph-toolchain-incubating-1.5.0-src.tar.gz?action=download" dir="auto"
                aria-label="Download asset: apache-hugegraph-toolchain-incubating-1.5.0-src.tar.gz"><code>apache-hugegraph-toolchain-incubating-1.5.0-src.tar.gz</code></a>
            </td>
            <td><a href="https://downloads.apache.org/hugegraph/1.5.0/apache-hugegraph-toolchain-incubating-1.5.0-src.tar.gz.asc" aria-label="ASC: apache-hugegraph-toolchain-incubating-1.5.0-src.tar.gz">ASC</a></td>
            <td><a href="https://downloads.apache.org/hugegraph/1.5.0/apache-hugegraph-toolchain-incubating-1.5.0-src.tar.gz.sha512" aria-label="SHA512: apache-hugegraph-toolchain-incubating-1.5.0-src.tar.gz">SHA512</a></td>
          </tr>
          <tr>
            <td>AI</td>
            <td>Source</td>
            <td class="td-asset-list__file">
              <a href="https://www.apache.org/dyn/closer.lua/hugegraph/1.5.0/apache-hugegraph-ai-incubating-1.5.0-src.tar.gz?action=download" dir="auto"
                aria-label="Download asset: apache-hugegraph-ai-incubating-1.5.0-src.tar.gz"><code>apache-hugegraph-ai-incubating-1.5.0-src.tar.gz</code></a>
            </td>
            <td><a href="https://downloads.apache.org/hugegraph/1.5.0/apache-hugegraph-ai-incubating-1.5.0-src.tar.gz.asc" aria-label="ASC: apache-hugegraph-ai-incubating-1.5.0-src.tar.gz">ASC</a></td>
            <td><a href="https://downloads.apache.org/hugegraph/1.5.0/apache-hugegraph-ai-incubating-1.5.0-src.tar.gz.sha512" aria-label="SHA512: apache-hugegraph-ai-incubating-1.5.0-src.tar.gz">SHA512</a></td>
          </tr>
          <tr>
            <td>Computer</td>
            <td>Source</td>
            <td class="td-asset-list__file">
              <a href="https://www.apache.org/dyn/closer.lua/hugegraph/1.5.0/apache-hugegraph-computer-incubating-1.5.0-src.tar.gz?action=download" dir="auto"
                aria-label="Download asset: apache-hugegraph-computer-incubating-1.5.0-src.tar.gz"><code>apache-hugegraph-computer-incubating-1.5.0-src.tar.gz</code></a>
            </td>
            <td><a href="https://downloads.apache.org/hugegraph/1.5.0/apache-hugegraph-computer-incubating-1.5.0-src.tar.gz.asc" aria-label="ASC: apache-hugegraph-computer-incubating-1.5.0-src.tar.gz">ASC</a></td>
            <td><a href="https://downloads.apache.org/hugegraph/1.5.0/apache-hugegraph-computer-incubating-1.5.0-src.tar.gz.sha512" aria-label="SHA512: apache-hugegraph-computer-incubating-1.5.0-src.tar.gz">SHA512</a></td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</section><section class="hg-asf-release" id="hg-dl-1-3-0">
  <h4 class="hg-asf-release__heading">1.3.0</h4>
  <ul class="hg-asf-release__meta">
    <li><strong>Version:</strong> 1.3.0</li>
    <li><strong>Release Date:</strong> 2024-04-01</li>
    <li><a href="/docs/changelog/hugegraph-1.3.0-release-notes/">Release Notes</a></li>
  </ul>
  <div class="td-asset-list td-asset-list--static hg-asf-release__assets">
    <div class="td-asset-list__table-wrap" tabindex="0" role="region" data-td-asset-table-scroll
      aria-label="Download asset · Apache HugeGraph 1.3.0">
      <table class="td-asset-list__table">
        <caption class="visually-hidden">Download asset · Apache HugeGraph 1.3.0</caption>
        <thead>
          <tr>
            <th scope="col">Component</th>
            <th scope="col">Type</th>
            <th scope="col">Download (ASF mirror)</th>
            <th scope="col">ASC</th>
            <th scope="col">SHA512</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td>Server</td>
            <td>Binary</td>
            <td class="td-asset-list__file">
              <a href="https://www.apache.org/dyn/closer.lua/hugegraph/1.3.0/apache-hugegraph-incubating-1.3.0.tar.gz?action=download" dir="auto"
                aria-label="Download asset: apache-hugegraph-incubating-1.3.0.tar.gz"><code>apache-hugegraph-incubating-1.3.0.tar.gz</code></a>
            </td>
            <td><a href="https://downloads.apache.org/hugegraph/1.3.0/apache-hugegraph-incubating-1.3.0.tar.gz.asc" aria-label="ASC: apache-hugegraph-incubating-1.3.0.tar.gz">ASC</a></td>
            <td><a href="https://downloads.apache.org/hugegraph/1.3.0/apache-hugegraph-incubating-1.3.0.tar.gz.sha512" aria-label="SHA512: apache-hugegraph-incubating-1.3.0.tar.gz">SHA512</a></td>
          </tr>
          <tr>
            <td>Toolchain</td>
            <td>Binary</td>
            <td class="td-asset-list__file">
              <a href="https://www.apache.org/dyn/closer.lua/hugegraph/1.3.0/apache-hugegraph-toolchain-incubating-1.3.0.tar.gz?action=download" dir="auto"
                aria-label="Download asset: apache-hugegraph-toolchain-incubating-1.3.0.tar.gz"><code>apache-hugegraph-toolchain-incubating-1.3.0.tar.gz</code></a>
            </td>
            <td><a href="https://downloads.apache.org/hugegraph/1.3.0/apache-hugegraph-toolchain-incubating-1.3.0.tar.gz.asc" aria-label="ASC: apache-hugegraph-toolchain-incubating-1.3.0.tar.gz">ASC</a></td>
            <td><a href="https://downloads.apache.org/hugegraph/1.3.0/apache-hugegraph-toolchain-incubating-1.3.0.tar.gz.sha512" aria-label="SHA512: apache-hugegraph-toolchain-incubating-1.3.0.tar.gz">SHA512</a></td>
          </tr>
          <tr>
            <td>Server</td>
            <td>Source</td>
            <td class="td-asset-list__file">
              <a href="https://www.apache.org/dyn/closer.lua/hugegraph/1.3.0/apache-hugegraph-incubating-1.3.0-src.tar.gz?action=download" dir="auto"
                aria-label="Download asset: apache-hugegraph-incubating-1.3.0-src.tar.gz"><code>apache-hugegraph-incubating-1.3.0-src.tar.gz</code></a>
            </td>
            <td><a href="https://downloads.apache.org/hugegraph/1.3.0/apache-hugegraph-incubating-1.3.0-src.tar.gz.asc" aria-label="ASC: apache-hugegraph-incubating-1.3.0-src.tar.gz">ASC</a></td>
            <td><a href="https://downloads.apache.org/hugegraph/1.3.0/apache-hugegraph-incubating-1.3.0-src.tar.gz.sha512" aria-label="SHA512: apache-hugegraph-incubating-1.3.0-src.tar.gz">SHA512</a></td>
          </tr>
          <tr>
            <td>Toolchain</td>
            <td>Source</td>
            <td class="td-asset-list__file">
              <a href="https://www.apache.org/dyn/closer.lua/hugegraph/1.3.0/apache-hugegraph-toolchain-incubating-1.3.0-src.tar.gz?action=download" dir="auto"
                aria-label="Download asset: apache-hugegraph-toolchain-incubating-1.3.0-src.tar.gz"><code>apache-hugegraph-toolchain-incubating-1.3.0-src.tar.gz</code></a>
            </td>
            <td><a href="https://downloads.apache.org/hugegraph/1.3.0/apache-hugegraph-toolchain-incubating-1.3.0-src.tar.gz.asc" aria-label="ASC: apache-hugegraph-toolchain-incubating-1.3.0-src.tar.gz">ASC</a></td>
            <td><a href="https://downloads.apache.org/hugegraph/1.3.0/apache-hugegraph-toolchain-incubating-1.3.0-src.tar.gz.sha512" aria-label="SHA512: apache-hugegraph-toolchain-incubating-1.3.0-src.tar.gz">SHA512</a></td>
          </tr>
          <tr>
            <td>AI</td>
            <td>Source</td>
            <td class="td-asset-list__file">
              <a href="https://www.apache.org/dyn/closer.lua/hugegraph/1.3.0/apache-hugegraph-ai-incubating-1.3.0-src.tar.gz?action=download" dir="auto"
                aria-label="Download asset: apache-hugegraph-ai-incubating-1.3.0-src.tar.gz"><code>apache-hugegraph-ai-incubating-1.3.0-src.tar.gz</code></a>
            </td>
            <td><a href="https://downloads.apache.org/hugegraph/1.3.0/apache-hugegraph-ai-incubating-1.3.0-src.tar.gz.asc" aria-label="ASC: apache-hugegraph-ai-incubating-1.3.0-src.tar.gz">ASC</a></td>
            <td><a href="https://downloads.apache.org/hugegraph/1.3.0/apache-hugegraph-ai-incubating-1.3.0-src.tar.gz.sha512" aria-label="SHA512: apache-hugegraph-ai-incubating-1.3.0-src.tar.gz">SHA512</a></td>
          </tr>
          <tr>
            <td>Common</td>
            <td>Source</td>
            <td class="td-asset-list__file">
              <a href="https://www.apache.org/dyn/closer.lua/hugegraph/1.3.0/apache-hugegraph-commons-incubating-1.3.0-src.tar.gz?action=download" dir="auto"
                aria-label="Download asset: apache-hugegraph-commons-incubating-1.3.0-src.tar.gz"><code>apache-hugegraph-commons-incubating-1.3.0-src.tar.gz</code></a>
            </td>
            <td><a href="https://downloads.apache.org/hugegraph/1.3.0/apache-hugegraph-commons-incubating-1.3.0-src.tar.gz.asc" aria-label="ASC: apache-hugegraph-commons-incubating-1.3.0-src.tar.gz">ASC</a></td>
            <td><a href="https://downloads.apache.org/hugegraph/1.3.0/apache-hugegraph-commons-incubating-1.3.0-src.tar.gz.sha512" aria-label="SHA512: apache-hugegraph-commons-incubating-1.3.0-src.tar.gz">SHA512</a></td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</section><section class="hg-asf-release" id="hg-dl-1-2-0">
  <h4 class="hg-asf-release__heading">1.2.0</h4>
  <ul class="hg-asf-release__meta">
    <li><strong>Version:</strong> 1.2.0</li>
    <li><strong>Release Date:</strong> 2023-12-28</li>
    <li><a href="/docs/changelog/hugegraph-1.2.0-release-notes/">Release Notes</a></li>
  </ul>
  <div class="td-asset-list td-asset-list--static hg-asf-release__assets">
    <div class="td-asset-list__table-wrap" tabindex="0" role="region" data-td-asset-table-scroll
      aria-label="Download asset · Apache HugeGraph 1.2.0">
      <table class="td-asset-list__table">
        <caption class="visually-hidden">Download asset · Apache HugeGraph 1.2.0</caption>
        <thead>
          <tr>
            <th scope="col">Component</th>
            <th scope="col">Type</th>
            <th scope="col">Download (ASF mirror)</th>
            <th scope="col">ASC</th>
            <th scope="col">SHA512</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td>Server</td>
            <td>Binary</td>
            <td class="td-asset-list__file">
              <a href="https://www.apache.org/dyn/closer.lua/hugegraph/1.2.0/apache-hugegraph-incubating-1.2.0.tar.gz?action=download" dir="auto"
                aria-label="Download asset: apache-hugegraph-incubating-1.2.0.tar.gz"><code>apache-hugegraph-incubating-1.2.0.tar.gz</code></a>
            </td>
            <td><a href="https://downloads.apache.org/hugegraph/1.2.0/apache-hugegraph-incubating-1.2.0.tar.gz.asc" aria-label="ASC: apache-hugegraph-incubating-1.2.0.tar.gz">ASC</a></td>
            <td><a href="https://downloads.apache.org/hugegraph/1.2.0/apache-hugegraph-incubating-1.2.0.tar.gz.sha512" aria-label="SHA512: apache-hugegraph-incubating-1.2.0.tar.gz">SHA512</a></td>
          </tr>
          <tr>
            <td>Toolchain</td>
            <td>Binary</td>
            <td class="td-asset-list__file">
              <a href="https://www.apache.org/dyn/closer.lua/hugegraph/1.2.0/apache-hugegraph-toolchain-incubating-1.2.0.tar.gz?action=download" dir="auto"
                aria-label="Download asset: apache-hugegraph-toolchain-incubating-1.2.0.tar.gz"><code>apache-hugegraph-toolchain-incubating-1.2.0.tar.gz</code></a>
            </td>
            <td><a href="https://downloads.apache.org/hugegraph/1.2.0/apache-hugegraph-toolchain-incubating-1.2.0.tar.gz.asc" aria-label="ASC: apache-hugegraph-toolchain-incubating-1.2.0.tar.gz">ASC</a></td>
            <td><a href="https://downloads.apache.org/hugegraph/1.2.0/apache-hugegraph-toolchain-incubating-1.2.0.tar.gz.sha512" aria-label="SHA512: apache-hugegraph-toolchain-incubating-1.2.0.tar.gz">SHA512</a></td>
          </tr>
          <tr>
            <td>Server</td>
            <td>Source</td>
            <td class="td-asset-list__file">
              <a href="https://www.apache.org/dyn/closer.lua/hugegraph/1.2.0/apache-hugegraph-incubating-1.2.0-src.tar.gz?action=download" dir="auto"
                aria-label="Download asset: apache-hugegraph-incubating-1.2.0-src.tar.gz"><code>apache-hugegraph-incubating-1.2.0-src.tar.gz</code></a>
            </td>
            <td><a href="https://downloads.apache.org/hugegraph/1.2.0/apache-hugegraph-incubating-1.2.0-src.tar.gz.asc" aria-label="ASC: apache-hugegraph-incubating-1.2.0-src.tar.gz">ASC</a></td>
            <td><a href="https://downloads.apache.org/hugegraph/1.2.0/apache-hugegraph-incubating-1.2.0-src.tar.gz.sha512" aria-label="SHA512: apache-hugegraph-incubating-1.2.0-src.tar.gz">SHA512</a></td>
          </tr>
          <tr>
            <td>Toolchain</td>
            <td>Source</td>
            <td class="td-asset-list__file">
              <a href="https://www.apache.org/dyn/closer.lua/hugegraph/1.2.0/apache-hugegraph-toolchain-incubating-1.2.0-src.tar.gz?action=download" dir="auto"
                aria-label="Download asset: apache-hugegraph-toolchain-incubating-1.2.0-src.tar.gz"><code>apache-hugegraph-toolchain-incubating-1.2.0-src.tar.gz</code></a>
            </td>
            <td><a href="https://downloads.apache.org/hugegraph/1.2.0/apache-hugegraph-toolchain-incubating-1.2.0-src.tar.gz.asc" aria-label="ASC: apache-hugegraph-toolchain-incubating-1.2.0-src.tar.gz">ASC</a></td>
            <td><a href="https://downloads.apache.org/hugegraph/1.2.0/apache-hugegraph-toolchain-incubating-1.2.0-src.tar.gz.sha512" aria-label="SHA512: apache-hugegraph-toolchain-incubating-1.2.0-src.tar.gz">SHA512</a></td>
          </tr>
          <tr>
            <td>Computer</td>
            <td>Source</td>
            <td class="td-asset-list__file">
              <a href="https://www.apache.org/dyn/closer.lua/hugegraph/1.2.0/apache-hugegraph-computer-incubating-1.2.0-src.tar.gz?action=download" dir="auto"
                aria-label="Download asset: apache-hugegraph-computer-incubating-1.2.0-src.tar.gz"><code>apache-hugegraph-computer-incubating-1.2.0-src.tar.gz</code></a>
            </td>
            <td><a href="https://downloads.apache.org/hugegraph/1.2.0/apache-hugegraph-computer-incubating-1.2.0-src.tar.gz.asc" aria-label="ASC: apache-hugegraph-computer-incubating-1.2.0-src.tar.gz">ASC</a></td>
            <td><a href="https://downloads.apache.org/hugegraph/1.2.0/apache-hugegraph-computer-incubating-1.2.0-src.tar.gz.sha512" aria-label="SHA512: apache-hugegraph-computer-incubating-1.2.0-src.tar.gz">SHA512</a></td>
          </tr>
          <tr>
            <td>Common</td>
            <td>Source</td>
            <td class="td-asset-list__file">
              <a href="https://www.apache.org/dyn/closer.lua/hugegraph/1.2.0/apache-hugegraph-commons-incubating-1.2.0-src.tar.gz?action=download" dir="auto"
                aria-label="Download asset: apache-hugegraph-commons-incubating-1.2.0-src.tar.gz"><code>apache-hugegraph-commons-incubating-1.2.0-src.tar.gz</code></a>
            </td>
            <td><a href="https://downloads.apache.org/hugegraph/1.2.0/apache-hugegraph-commons-incubating-1.2.0-src.tar.gz.asc" aria-label="ASC: apache-hugegraph-commons-incubating-1.2.0-src.tar.gz">ASC</a></td>
            <td><a href="https://downloads.apache.org/hugegraph/1.2.0/apache-hugegraph-commons-incubating-1.2.0-src.tar.gz.sha512" aria-label="SHA512: apache-hugegraph-commons-incubating-1.2.0-src.tar.gz">SHA512</a></td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</section><section class="hg-asf-release" id="hg-dl-1-0-0">
  <h4 class="hg-asf-release__heading">1.0.0</h4>
  <ul class="hg-asf-release__meta">
    <li><strong>Version:</strong> 1.0.0</li>
    <li><strong>Release Date:</strong> 2023-02-22</li>
    <li><a href="/docs/changelog/hugegraph-1.0.0-release-notes/">Release Notes</a></li>
  </ul>
  <div class="td-asset-list td-asset-list--static hg-asf-release__assets">
    <div class="td-asset-list__table-wrap" tabindex="0" role="region" data-td-asset-table-scroll
      aria-label="Download asset · Apache HugeGraph 1.0.0">
      <table class="td-asset-list__table">
        <caption class="visually-hidden">Download asset · Apache HugeGraph 1.0.0</caption>
        <thead>
          <tr>
            <th scope="col">Component</th>
            <th scope="col">Type</th>
            <th scope="col">Download (ASF mirror)</th>
            <th scope="col">ASC</th>
            <th scope="col">SHA512</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td>Server</td>
            <td>Binary</td>
            <td class="td-asset-list__file">
              <a href="https://www.apache.org/dyn/closer.lua/hugegraph/1.0.0/apache-hugegraph-incubating-1.0.0.tar.gz?action=download" dir="auto"
                aria-label="Download asset: apache-hugegraph-incubating-1.0.0.tar.gz"><code>apache-hugegraph-incubating-1.0.0.tar.gz</code></a>
            </td>
            <td><a href="https://downloads.apache.org/hugegraph/1.0.0/apache-hugegraph-incubating-1.0.0.tar.gz.asc" aria-label="ASC: apache-hugegraph-incubating-1.0.0.tar.gz">ASC</a></td>
            <td><a href="https://downloads.apache.org/hugegraph/1.0.0/apache-hugegraph-incubating-1.0.0.tar.gz.sha512" aria-label="SHA512: apache-hugegraph-incubating-1.0.0.tar.gz">SHA512</a></td>
          </tr>
          <tr>
            <td>Toolchain</td>
            <td>Binary</td>
            <td class="td-asset-list__file">
              <a href="https://www.apache.org/dyn/closer.lua/hugegraph/1.0.0/apache-hugegraph-toolchain-incubating-1.0.0.tar.gz?action=download" dir="auto"
                aria-label="Download asset: apache-hugegraph-toolchain-incubating-1.0.0.tar.gz"><code>apache-hugegraph-toolchain-incubating-1.0.0.tar.gz</code></a>
            </td>
            <td><a href="https://downloads.apache.org/hugegraph/1.0.0/apache-hugegraph-toolchain-incubating-1.0.0.tar.gz.asc" aria-label="ASC: apache-hugegraph-toolchain-incubating-1.0.0.tar.gz">ASC</a></td>
            <td><a href="https://downloads.apache.org/hugegraph/1.0.0/apache-hugegraph-toolchain-incubating-1.0.0.tar.gz.sha512" aria-label="SHA512: apache-hugegraph-toolchain-incubating-1.0.0.tar.gz">SHA512</a></td>
          </tr>
          <tr>
            <td>Computer</td>
            <td>Binary</td>
            <td class="td-asset-list__file">
              <a href="https://www.apache.org/dyn/closer.lua/hugegraph/1.0.0/apache-hugegraph-computer-incubating-1.0.0.tar.gz?action=download" dir="auto"
                aria-label="Download asset: apache-hugegraph-computer-incubating-1.0.0.tar.gz"><code>apache-hugegraph-computer-incubating-1.0.0.tar.gz</code></a>
            </td>
            <td><a href="https://downloads.apache.org/hugegraph/1.0.0/apache-hugegraph-computer-incubating-1.0.0.tar.gz.asc" aria-label="ASC: apache-hugegraph-computer-incubating-1.0.0.tar.gz">ASC</a></td>
            <td><a href="https://downloads.apache.org/hugegraph/1.0.0/apache-hugegraph-computer-incubating-1.0.0.tar.gz.sha512" aria-label="SHA512: apache-hugegraph-computer-incubating-1.0.0.tar.gz">SHA512</a></td>
          </tr>
          <tr>
            <td>Server</td>
            <td>Source</td>
            <td class="td-asset-list__file">
              <a href="https://www.apache.org/dyn/closer.lua/hugegraph/1.0.0/apache-hugegraph-incubating-1.0.0-src.tar.gz?action=download" dir="auto"
                aria-label="Download asset: apache-hugegraph-incubating-1.0.0-src.tar.gz"><code>apache-hugegraph-incubating-1.0.0-src.tar.gz</code></a>
            </td>
            <td><a href="https://downloads.apache.org/hugegraph/1.0.0/apache-hugegraph-incubating-1.0.0-src.tar.gz.asc" aria-label="ASC: apache-hugegraph-incubating-1.0.0-src.tar.gz">ASC</a></td>
            <td><a href="https://downloads.apache.org/hugegraph/1.0.0/apache-hugegraph-incubating-1.0.0-src.tar.gz.sha512" aria-label="SHA512: apache-hugegraph-incubating-1.0.0-src.tar.gz">SHA512</a></td>
          </tr>
          <tr>
            <td>Toolchain</td>
            <td>Source</td>
            <td class="td-asset-list__file">
              <a href="https://www.apache.org/dyn/closer.lua/hugegraph/1.0.0/apache-hugegraph-toolchain-incubating-1.0.0-src.tar.gz?action=download" dir="auto"
                aria-label="Download asset: apache-hugegraph-toolchain-incubating-1.0.0-src.tar.gz"><code>apache-hugegraph-toolchain-incubating-1.0.0-src.tar.gz</code></a>
            </td>
            <td><a href="https://downloads.apache.org/hugegraph/1.0.0/apache-hugegraph-toolchain-incubating-1.0.0-src.tar.gz.asc" aria-label="ASC: apache-hugegraph-toolchain-incubating-1.0.0-src.tar.gz">ASC</a></td>
            <td><a href="https://downloads.apache.org/hugegraph/1.0.0/apache-hugegraph-toolchain-incubating-1.0.0-src.tar.gz.sha512" aria-label="SHA512: apache-hugegraph-toolchain-incubating-1.0.0-src.tar.gz">SHA512</a></td>
          </tr>
          <tr>
            <td>Computer</td>
            <td>Source</td>
            <td class="td-asset-list__file">
              <a href="https://www.apache.org/dyn/closer.lua/hugegraph/1.0.0/apache-hugegraph-computer-incubating-1.0.0-src.tar.gz?action=download" dir="auto"
                aria-label="Download asset: apache-hugegraph-computer-incubating-1.0.0-src.tar.gz"><code>apache-hugegraph-computer-incubating-1.0.0-src.tar.gz</code></a>
            </td>
            <td><a href="https://downloads.apache.org/hugegraph/1.0.0/apache-hugegraph-computer-incubating-1.0.0-src.tar.gz.asc" aria-label="ASC: apache-hugegraph-computer-incubating-1.0.0-src.tar.gz">ASC</a></td>
            <td><a href="https://downloads.apache.org/hugegraph/1.0.0/apache-hugegraph-computer-incubating-1.0.0-src.tar.gz.sha512" aria-label="SHA512: apache-hugegraph-computer-incubating-1.0.0-src.tar.gz">SHA512</a></td>
          </tr>
          <tr>
            <td>Common</td>
            <td>Source</td>
            <td class="td-asset-list__file">
              <a href="https://www.apache.org/dyn/closer.lua/hugegraph/1.0.0/apache-hugegraph-commons-incubating-1.0.0-src.tar.gz?action=download" dir="auto"
                aria-label="Download asset: apache-hugegraph-commons-incubating-1.0.0-src.tar.gz"><code>apache-hugegraph-commons-incubating-1.0.0-src.tar.gz</code></a>
            </td>
            <td><a href="https://downloads.apache.org/hugegraph/1.0.0/apache-hugegraph-commons-incubating-1.0.0-src.tar.gz.asc" aria-label="ASC: apache-hugegraph-commons-incubating-1.0.0-src.tar.gz">ASC</a></td>
            <td><a href="https://downloads.apache.org/hugegraph/1.0.0/apache-hugegraph-commons-incubating-1.0.0-src.tar.gz.sha512" aria-label="SHA512: apache-hugegraph-commons-incubating-1.0.0-src.tar.gz">SHA512</a></td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</section>

---

Backlinks:

- [Maturity](/community/maturity/)
- [Install/Build HugeGraph-Store](/docs/quickstart/hugegraph/hugegraph-hstore/)
- [Install/Build HugeGraph-PD](/docs/quickstart/hugegraph/hugegraph-pd/)
- [Install/Build HugeGraph Server](/docs/quickstart/hugegraph/hugegraph-server/)
- [Hubble Basics and Standalone](/docs/quickstart/toolchain/hugegraph-hubble/)
- [Load data with HugeGraph-Loader](/docs/quickstart/toolchain/hugegraph-loader/)
- [Manage with Tools](/docs/quickstart/toolchain/hugegraph-tools/)
