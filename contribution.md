# HugeGraph documentation contribution guide

For the short workflow, start with [README.md](./README.md). This file records the production-equivalent checks for changes to the documentation website.

## Pull request checklist

- [ ] Build the site with the strict production command and keep the complete exit status.
- [ ] Update both `content/en/` and `content/cn/` when the change applies to both languages.
- [ ] For visual, layout, navigation, theme, component or runtime changes, include a compact Unicode flow
  and before/after screenshots with alt text, or use a short GIF in place of screenshots when motion helps.
  For text-only edits and typos, a short before/after example is enough.
- [ ] Preserve public English routes under `/docs/...` and Chinese routes under `/cn/docs/...`.
- [ ] Link the related issue when one exists.

## Pinned toolchain

The site uses the Hugo Module recorded in `go.mod` and `go.sum`:

Toolchain versions are maintained in `toolchain.json`; `go.mod` / `go.sum` pin the theme.
After changing toolchain pins, run `python3 scripts/site_toolchain.py --sync` to update the Go directive and Netlify environment.
CI reads the manifest and rejects drift in those derived copies. Standard Hugo builds the native CSS directly;
no Sass compiler or npm dependencies are needed to build the site. Node.js is needed only for the browser tests,
with its version declared by `tests/e2e/package.json` and CI.

Verify the installed toolchain and locked module:

```bash
hugo version
go version
python3 scripts/site_toolchain.py --check
python3 scripts/oink_module.py
```

For theme updates and breaking-change recovery, follow
[scripts/oink-upgrade.md](scripts/oink-upgrade.md).

For Kapa staging, consent/CSP checks and production activation, follow
[scripts/kapa-rollout.md](scripts/kapa-rollout.md).

## Local preview

```bash
git clone https://github.com/apache/hugegraph-doc.git
cd hugegraph-doc
scripts/hugo.sh server
```

Open <http://localhost:1313/>. The local preview includes the language-aware search index so search behavior can be checked before publication.

The site's [local preview guide](https://hugegraph.apache.org/community/documentation/) includes a real toolchain-check recording and a short preview workflow.

## Strict production build

Run the same production build and diagnostics used by CI:

```bash
scripts/hugo.sh build
```

The wrapper derives the complete version menu from `versions.json` before
starting Hugo. By default it renders latest only; archived releases it does
not render link to their published pages on `https://hugegraph.apache.org/`
(`/versions/<id>/`, which redirects to `/<id>/`), never to a local `/<id>/`
route. Add `--versions 1.7` (a comma-separated list) or
`--all-versions` to stage those releases and render them natively at `/<id>/`
in the same Hugo process; reusable stages are cached under `cache/` in
`HG_DOC_STAGE_DIR` (default `${XDG_CACHE_HOME:-~/.cache}/hugegraph-doc`), and each
invocation mounts its own copy in a temporary directory that it removes on exit,
so concurrent previews and builds do not interfere. Additional Hugo arguments
are passed through unchanged, for example `scripts/hugo.sh server -p 8080`. Set
`HG_DOC_SITE_ORIGIN` or `HG_DOC_HISTORICAL_ORIGIN` only when validating a
publication origin.

The wrapper applies Hugo's configuration, environment, path/i18n diagnostics,
cleanup, and minification flags before your arguments; Hugo's last-wins flag
handling means anything you append (for example `--logLevel debug`) takes
effect. Use `--baseURL` or `HG_DOC_SITE_ORIGIN` when changing the rendered
origin (the flag wins when both are set); a server `--port` is reflected in
the generated local origin.

The shared `scripts/hugo_build.py` gate streams complete diagnostics and fails builds on
every Hugo warning, including retired Sass hooks, missing translations and duplicate target
paths. Full output and Hugo failure status are preserved. Source and rendered output validation remain mandatory for every build.

A successful command proves that Hugo rendered the configured outputs. It does not replace browser checks for navigation, search, language switching, accessibility, mobile layout, print, or Content Security Policy behavior.

## CI queue and reruns

Each PR has its own concurrency group; a new commit cancels its previous run.
Cancelled runs skip report uploads and the final gate instead of holding the
queue with `always()`. A queued job with no runner has not started testing;
repeated reruns do not resolve runner capacity shortages.

One build job stages archived releases (at most two at a time), renders every
selected version in a single Hugo process and validates the combined site once.
Archived stages are reused only when the stage key (release SHA and staging
inputs) and stage digest match, and each restored stage is validated again.
Missing or invalid cache entries restage automatically; manual dispatches never
read or write the stage or Hugo resource caches. Pull requests and pushes must
reproduce the stage keys computed earlier on the same runner, while a manual
candidate plans its own keys because its stage inputs may differ from `master`. The trusted workflow on `master`
resolves the candidate branch to an immutable SHA and reads its numeric `toolchain.json`
pins as data. Its Go directive must match. Candidate scripts and tests run only in
the read-only job. The manual publisher downloads only static files and never
checks out candidate code. Candidates must include the current toolchain
manifest and use native CSS; old Sass-based site shells require their original workflow.
The trusted workflow must already support a new toolchain before staging that candidate.
An upgrade PR cannot change the `master` workflow used by its own pre-merge staging run;
land a separately reviewed workflow prerequisite first, or leave real ASF staging pending.
Historical documentation versions use the current site's shell; Hugo renders
them with latest, so every build checks every selected version again.

Output validation checks pages on at most two processes, then runs the
cross-version checks (search indexes, version switches, URL contract and the
legacy redirect). All checks remain enabled. Stage timings are printed as
`timing <stage>: <seconds>s`; nested timings are included in their parent
duration and must not be added twice. Each event uses at most two runners.

- PRs run only the read-only `deploy` check.
- A push to `master` runs one build. For documentation, the same runner publishes
  the local site. For site code, the build uploads the site after the blocking
  browser suite passes. A separate `publish` job downloads that artifact by ID.
- Manual dispatches build the candidate in `deploy` and use the same separate
  publisher. The publisher never checks out source or runs candidate scripts.

Both the `master` and `publish` jobs have `contents: write`. The second runner
lets maintainers retry publication without rebuilding. The master build retains
write permission because it can publish documentation directly. Checkout does
not persist credentials.

For pull requests, `scripts/prose_only.py` checks changes since the merge base.
For pushes to `master`, it compares the checkout to the source recorded in
`asf-site:build-metadata/versions.json`, including any unpublished changes from
cancelled runs. Archived source commits must still match. All paths require
the validated site and Node checks to pass before publication.

| Changes | Browser checks |
| --- | --- |
| Wording in existing English or Chinese Markdown under docs, blog, community or about | Skip browsers and visual captures when protected markup stays unchanged. |
| Page additions, removals, headings, links, code blocks or component changes in those directories | Run once after a successful push publication. PRs build and validate without browsers. |
| Site code, other mixed changes, unknown baselines or manual dispatches | Require browsers before publication. |

Changes to `AGENTS.md`, `README.md`, `contribution.md`, `.github/PULL_REQUEST_TEMPLATE.md`
and Markdown guides directly under `scripts/` or `dist/` leave the page decision
unchanged. On their own they skip browsers. Markdown templates under `layouts/`
still require browsers before publication.

The classifier compares component lines and bodies, so a release card elsewhere on
the page does not disqualify a typo fix. A release note may include edits to
`data/docs_nav.json` and updates to the literal page counts, removal counts and
tree hashes in `DOCS_NAV_EXPECTED_STATS`. This combination uses post-publication
checks. Any other change to the script requires browsers before publication.

The same step checks added and modified Markdown for an increase in missing spaces
after heading markers (`##` through `######`), mismatched column counts between
pipe-delimited headers and separators, and unclosed top-level code fences.
These errors stop the build and report the file and line. Existing counts are
the baseline. Code examples are excluded from heading and table checks.

Deferred browser checks run on the same runner after publishing to `asf-site`.
The job summary records publication before those checks start. A failed suite
marks the workflow red and leaves the site live. Inspect the Playwright report and fix or revert the source change on
`master` as appropriate. Visual captures remain advisory. A newer push may
cancel a superseded run, including unfinished post-publication checks. Rerunning a
documentation job repeats the build and publication. For site code, rerun only
the failed `publish` job while the artifact is available. For either push path,
publication requires the original commit to still be the tip of `master`.

## SeaTunnel documentation versions

The `latest` SeaTunnel guides use the 3.0+ minimum-version label and link to
upstream latest/Next documentation. Concrete versions in installation commands are
examples, with the engine and plugins kept at the same version. When preparing the
HugeGraph 1.8.0 documentation snapshot, pin its SeaTunnel references and installation
version to 3.0.0 in the release branch; keep the `latest` guides tracking upstream.

latest 文档使用 SeaTunnel 3.0+ 等最低版本说明，并引用上游 latest/Next 文档；安装命令中的具体版本仅作为示例，引擎和插件保持同版。
准备 HugeGraph 1.8.0 文档快照时，在发布分支中将 SeaTunnel 文档引用和安装版本固定为 3.0.0，latest 文档继续跟随上游。

## Native content components

Use the focused [OINK feature reference](scripts/oink-features.md) for component
selection, copyable syntax and real HugeGraph source examples. It covers the
native components used by this site, including the table reader, release cards and Duo View,
and the public interfaces used by the site shell. Read the relevant section
before adding a renderer, shortcode, script or stylesheet.

### Image loading and albums

Use Gallery for screenshots within an explanation and Expo for a standalone
album. Their preview and preloading behavior differs; see
[image loading and albums](scripts/oink-features.md#image-loading-and-albums)
before changing content or claiming a performance improvement.

### Content and output checks

The feature reference also records Markmap/ECharts constraints, complete code
copying, optional terminal recordings and content metadata rules. Check the
affected HTML interactions and Print/Markdown fallbacks; check RSS for content
that appears in a feed. Keep English and Chinese pages aligned and public routes
stable.

## Repository structure

- `content/en/` and `content/cn/` contain the bilingual source pages.
- `hugo.yaml` owns routing, languages, outputs, search, navigation, and OINK parameters.
- The HTML and Markdown homepages share [English](data/landing/en.yaml) and [Chinese](data/landing/cn.yaml) copy.
- The [platform list](data/landing/platforms.yaml) maps each logo to its ID in the [SVG sprite](assets/img/landing-platforms.svg).
- `data/footer/<language>.yaml` owns the bilingual footer.
- `i18n/zh-CN.yaml` carries only HugeGraph-specific Simplified Chinese labels; generic interface translations come from OINK for the preserved `cn` URL language key; the file is named after the `zh-CN` locale because Hugo resolves translations by locale, not by the URL key.
- `assets/` and `static/` contain site-owned brand and compatibility assets.

OINK is a module dependency. Do not copy or edit generated module-cache files. Site-specific overrides belong in the corresponding root `layouts/`, `assets/`, or data path and require focused regression evidence.

### Homepage checks

From `tests/e2e`, run `SITE_ROOT=/path/to/built/site npm test -- landing.spec.js landing-motion.spec.js` to check layout, navigation and motion.
For archived homepage changes, also run `versioning.spec.js` against a site assembled with the historical releases.

## 中文说明

提交前请同时检查中英文页面、公开 URL、搜索结果和语言切换。视觉或导航变更必须提供修改前后的桌面与移动端截图。构建成功只证明模板可以渲染，不能替代真实浏览器、无障碍、打印和 CSP 检查。
