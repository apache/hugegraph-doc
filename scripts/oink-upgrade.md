# OINK upgrade SOP

OINK is the sole theme module. `go.mod` / `go.sum` pin the release and both checksums; `toolchain.json` pins Hugo and Go for local and CI builds.
Latest and every archived release use the current shell and the same theme locks. Keep HugeGraph branding and behavior in configuration, data, hooks
and public OINK APIs. Do not edit the module cache, vendor a fork, copy native runtimes, or run `go mod tidy`: this site has no Go imports, so `tidy`
can remove the theme requirement.

## Start an upgrade

Read the target's [release notes](https://github.com/pgsty/oink/releases) and [upgrade guidance](https://oink.pgsty.com/zh/docs/admin/upgrade/).
Use a clean independent branch, Python 3.13+, the tools pinned in `toolchain.json`, WebP's `cwebp` / `dwebp`, and Node as required by
`tests/e2e/package.json`. Node is only for browser tests; native CSS needs neither Sass nor a site-build npm dependency.

```sh
# Replace vX.Y.Z with an explicit published release.
scripts/update-oink.sh vX.Y.Z
```

The printed work directory holds all evidence and recovery information. To choose a durable location outside every Git checkout, including enclosing
or linked checkouts, use `--work-dir /path/to/upgrade-evidence`. Network access is needed for Go modules, archived content, npm and Playwright browsers; ports 4173–4175
must be free. `HUGO_BIN`, `GO_BIN` and `PYTHON_BIN` may select task-local executables.

If the previous release requires an older Hugo, set `BEFORE_HUGO_BIN=/path/to/previous/hugo`. This affects only the original checkout's baseline
build, which uses its own build wrapper. The target still uses the pinned current toolchain. The report records both versions; a toolchain change is
part of the measured migration and must not be described as a theme-only benchmark.

When the target requires newer tools, preflight stops before changing locks. Update `toolchain.json`, run
`python3 scripts/site_toolchain.py --sync`, install those versions, and retry. `--check` verifies the derived Go and legacy Netlify settings. Never
lower the upstream minimum to make preflight pass. Production Hugo warnings are blocking; do not hide them through `ignoreLogs` or disable strict checks.
An upstream release may omit `theme.toml`'s optional `min_version`. This does not relax the pinned toolchain, the native CSS minimum or the smoke build;
any declared minimum must remain valid and compatible.

## Automatic steps and review

1. Validate the target release, published module metadata, exact local toolchain and native CSS build, without changing the current locks.
2. Preserve the first lock/inventory backup and original commit; build it in an isolated detached worktree with an empty Hugo cache.
3. Capture representative real desktop/mobile pages, bilingual search timing samples, generated JS/CSS/index bytes and build duration.
4. Upgrade the exact dependency, prune only stale OINK checksums, verify Hugo's published module graph, and compare upstream interfaces.
5. Run the selected validation level and produce Before/After evidence and a concise report; real build/test failures stop immediately.
6. Review reported upstream impacts against that evidence before accepting the baseline. Compare old/target upstream files and the HugeGraph integration;
   adapt only affected behavior, then resume with the same directory.

```sh
# During compatibility work: latest build, source/link checks, search ranking,
# representative captures and search measurements. Does not accept the baseline.
scripts/update-oink.sh vX.Y.Z --resume --accept-reviewed --mode quick --work-dir /path/to/upgrade-evidence

# Final local acceptance: complete version, AI, browser and visual gates.
scripts/update-oink.sh vX.Y.Z --resume --accept-reviewed --mode full --work-dir /path/to/upgrade-evidence
```

`--accept-reviewed` acknowledges an actual compatibility review; it does not bypass tests. Agents may perform the review as authorized by the task.
The default run collects evidence before asking for review acknowledgement. Upstream hash changes alone do not force local edits.
Quick success never updates `scripts/oink-overrides.json`. Only successful full validation advances that inventory. A same-version run validates further
fixes; an incremental patch upgrade starts a fresh directory so the previous accepted release becomes its baseline.

The Shell entry point remains intentionally thin. Python owns orchestration and reports, using the standard library and the existing validators,
version cache and parallel build runner. Local and CI checks use the same commands; privileged CI job boundaries remain separate.

For PRs that change the theme pin, the read-only advisory CI visual job also captures paired latest-only evidence on one runner. It selects the commit
immediately before the nearest OINK pin transition within the PR's changes since its merge base, ignoring subsequent fixes and Go-only edits.
Advancing the target branch alone does not trigger capture. `capture_oink_evidence.py` reuses the updater's capture
and measurement functions, uploading screenshots, raw search samples, asset sizes and logs; failed captures retain their failure report.
Keep the checkout unchanged until capture finishes. The helper rechecks committed inputs and the recorded HEAD between captures and before reporting success.
Its `ci-evidence-only` report is not full acceptance and never advances the reviewed inventory. Blocking build/E2E gates remain mandatory.
If the baseline needs a different Hugo, capture fails explicitly; supply its pinned compiler with `BEFORE_HUGO_BIN` when rerunning the helper.
Different baseline/current Go pins stop both captures; the helper currently requires matching Go versions.
Use an empty output directory outside Git checkouts, without symlinked components below the temporary root.
Untracked Hugo inputs, including ignored static files, are rejected before capture. The updater fixes `GOTOOLCHAIN=local` to match CI's pinned toolchain.

## Native multi-version build

Hugo's version and language matrix renders latest at `/` and each archived release in `versions.json` at `/<id>/` (`publishPath`) in one process.
`scripts/build_versions.py` stages archived releases on two workers (fetching their commits from the `versions.json` repository; a latest-only selection
never contacts it), runs one `versioning.py build` and validates the combined site once. Any Hugo warning fails the build.

```sh
scripts/hugo.sh build                      # latest only (default)
scripts/hugo.sh build --versions 1.7       # latest plus 1.7 at /1.7/
scripts/hugo.sh server --all-versions      # every release in versions.json
```

`scripts/hugo.sh` keeps reusable stages in `${HG_DOC_STAGE_DIR:-${XDG_CACHE_HOME:-$HOME/.cache}/hugegraph-doc}/cache`. Each invocation mounts its
stages in its own `${TMPDIR:-/tmp}/hugegraph-hugo.*/stages` directory and removes it on exit, so concurrent previews and builds never replace each
other's stages.

Archived pages are `noindex, follow`, self-canonical and carry no hreflang; latest pages list `en-US`, `zh-CN` and `x-default`. Per-version cascades
(archive notice, noindex, release-branch edit links) are generated for the versions a build renders: a cascade naming an absent version would match every
page. `client-go` remains a latest-only section.

Old `/versions/<id>/…` URLs redirect to `/<id>/…` with `RedirectMatch 302` in `.htaccess`. Each archive's `legacyPublishPath` records its old prefix.
Apache applies the first match. Keep the renamed language controller, shared assets (`img/`, `images/`, `webfonts/`, `css/`, `js/`, `third_party/`,
`favicon.svg` and `robots.txt`) and the old English home alias (`en/` to `/<id>/docs/`) ahead of the general rule. Release-specific `docs/images/`
stays in the archive. Fingerprinted bundles that changed contents have new names.

Keep 302 until Staging and production confirm every archived route. In one reviewed commit, promote all migration rules in `.htaccess` to 301,
update `LEGACY_REDIRECT_STATUS` in `scripts/versioning.py` and `legacyRedirects` in `dist/url-contract.json`, and update the Python and Playwright
expectations. Recheck both the public URLs and their final destinations. Browsers may retain permanent redirects after a rollback.

Archives a build does not mount follow one policy (`version_root_url` in `scripts/versioning.py`), shared by `params.versions`, the switch contract and
`version-doc-link`. Mounted archives stay root-relative at `/<id>/`. An unmounted archive on the production historical origin keeps its
`legacyPublishPath` (`https://hugegraph.apache.org/versions/<id>/...`), which production serves before the cutover and `.htaccess` redirects afterwards;
any other historical origin uses `<origin><id>/...`. `scripts/hugo.sh` passes `--historical-origin https://hugegraph.apache.org/` unless
`HG_DOC_HISTORICAL_ORIGIN` is set or `--all-versions` mounts every release, so local previews never link a local `/<id>/` that returns 404. The output
validator accepts same-host `/versions/<id>/` only for versions the build did not render.

Both ASF hosts serve the site at the domain root. Previews with a `baseURL` path prefix exercise version and language switching, search and aliases.
Root-relative URLs in raw HTML and Markdown links to asset files can still point to the host root. Apache redirect rules also assume a domain-root
deployment. The output validator checks that the files exist in the artifact. For subdirectory-only hosting, check embedded assets and their links over HTTP.

Archived article bodies (`.td-content`) must not link into latest or another archive's Docs; shared `/blog/`, `/community/`, `/about/` and the security
guide are the reviewed exceptions. Emitted Markdown pages and RSS feeds get the same destination checks: every internal target must exist, archives stay
in their edition and Docs targets keep their language.

### Recorded 1.9.0 reconciliations

- `layouts/_partials/search/index-array.txt` (same-name override): with Hugo 0.170.1, a custom `text/plain` output format (OINK's LLMS outputs) makes
  `.txt` partials parse as HTML templates, so the native index escaped `.prefix`, `.tail`, `.body` and `.ref` as `&#34;` and produced invalid JSON. The
  override pipes those fields through `safeHTML`. Remove it when upstream or Hugo fixes the template type; the native search checks will fail if it is
  still needed.
- `layouts/_partials/code/register-id.html` and `layouts/_partials/content/field-anchor.html` (same-name overrides): upstream reads the
  page-level `tdCodeIDOwners` / `tdFieldAnchors` maps from `.Store` without a lock while another render writes them with `SetInMap`. In the
  multi-version build this stopped Hugo 0.170.1 with `fatal error: concurrent map read and map write`. The overrides keep the same duplicate-id and
  anchor rules but store one locked `Store` entry per key. Remove them when upstream stops reading shared inner maps.
- `layouts/_shortcodes/tabs.html` (same-name override): upstream numbers peer tab groups with a page counter that every render of the shortcode
  increments. The single build can render one page's HTML content more than once, so a page with a single `java-client-example` group sometimes
  received `java-client-example-2-*` ids and different bytes between identical builds. The override takes the rank from the page source instead: the
  pure `layouts/_partials/content/tabs-group-ranks.html` helper (cached per page, no `.Store` writes) ranks each `tabs` call by its shortcode ordinal
  key in source order, so every render and output format agrees. Shortcodes inside code blocks and comments still count, because Hugo still runs them
  there. Remove both files when upstream assigns the suffix per instance; compare two cold full builds before removing them.
- `layouts/_partials/shell/sidebar-panel.html`: the `shell/config.html` cache key includes the base URL, version and role, as in `navbar.html`, so
  one version's shell config is never reused for another.
- OINK 1.9.0 added `assets/js/language-preference.js`, which the local file of the same name silently replaced. The local controller is now
  `hg-language-preference.js`. `update_oink.py` reports such new same-name collisions (`newCollisions` in `review.json`), and `--check-baseline` names
  every added or removed same-name override, including a new local shadow of an upstream file the inventory already watches.
- The local `seo-alternates.html` and `version-target.html` overrides were removed in favor of native alternates and version targets.
- `version-options.html` builds one ordered version list from native `content/version-targets.html` for the navbar, drawer and action manifest;
  `data/version_routes.json` supplies reviewed equivalents, otherwise the version's Docs root with `#hg-version-fallback`. Native `version_link` stays
  off while latest is served at `/` without `/latest/` routes.
- Docs navigation overrides (`section-index.html`, `shell/docs-nav-sections.html`, `shell/docs-sidebar-tree.html`) read per-version navigation through
  the local `shell/docs-nav-data.html`.

## Evidence and failure recovery

| Evidence | Meaning |
| --- | --- |
| `report.md`, `review.json` | Current status, review impacts, command results, durations, comparison and exact recovery/resume commands |
| `logs/` | Per-command combined stdout/stderr, including failed commands and actual historical cache outcomes |
| `before/`, `after/` | Paired latest-only page captures; `before/` also retains the first lock/inventory backup |
| `after-site/` | Full aggregate-site visual captures, separate from the paired latest-only evidence |
| `before-metrics.json`, `after-metrics.json` | Latest-only artifact bytes, estimated gzip bytes, build duration and actual tool versions |
| `before-browser/`, `after-browser/` | Raw cold/warm bilingual search samples and summaries from the same browser harness |
| `before-source/`, `baseline-site/` | Original detached checkout and its built site; the original commit never follows later edits |
| `build-plan.json`, `stages/`, `site/` | Stage cache keys, prepared archived sources and the validated single-build site |

Generated asset totals include all emitted JS/CSS files, not initial-page transfer. Estimated gzip sizes do not claim CDN compression behavior. Build
numbers are single observations from isolated empty Hugo caches; repeat them if making a performance claim. Browser timing samples carry their query,
language, browser and run conditions. Keep upstream headline numbers separate from HugeGraph measurements.

Failures retain the evidence and local adaptations. Fix the reported problem and reuse the original `--work-dir` with `--resume`. If baseline capture
failed before dependency mutation, resume accepts only the original unchanged locks. Never relabel a partially upgraded page as the Before capture.
If Go updated the target pin but was interrupted before writing its checksums, the matching original transaction reruns the exact target `go get`
and then applies the same strict checksum and module-graph verification. A fresh resume directory or same-version backup cannot authorize that repair;
use the original transaction or restore its locks. Writable artifact paths must not be symbolic links, including when resuming.
The updater does not automatically revert code, commit, push or publish.

A task-local installed Chromium can be selected with `PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH` (resolved to an executable file before any build).
Each invocation, including resume, runs `npm ci` before browser validation; later stages in that invocation reuse it only while the checkout and lock match.
Playwright rechecks its managed browser cache on each setup, including resume. Full acceptance still requires the Firefox/WebKit checks;
unavailable browsers are a failed prerequisite, not a skip that counts as a pass. CI installs the pinned Playwright browsers.

## Compatibility review map

| Integration | Local entry | Required evidence |
| --- | --- | --- |
| Native CSS and branding | `assets/css/project*`, CSS bundle hooks, `data/`, `i18n/` | Six reader presets, light/dark, responsive and Print; no retired Sass hooks or CSP data-URL regression |
| Navigation and keyboard behavior | `navbar.html`, `footer.html`, shell hooks | Native overflow/version menus, top help panel, history, mobile utilities, keyboard focus and IME |
| Full-text and field search | Site search config, `.fields`, field anchors | All existing ranking cases, split/body indexes, lazy loading and exact parameter destinations |
| Page actions and Duo View | `actions/manifest.html`, compare public interfaces | Page-scoped real translation availability, lazy panes, mobile tabs and history |
| Historical shell and languages | `hg-language-preference.js`, `hugegraph-shell.js`, version partials | Existing URLs, language/version navigation, no duplicate controllers |
| Kapa and consent | `kapa-adapter.js`, body/footer hooks | No AI request before consent or when disabled; no duplicate widget inside comparison panes |
| SEO and content outputs | Alternates, content/Print/Markdown hooks | Canonical/hreflang, real translations, RSS/Print/Markdown isolation and readable component fallbacks |
| Native versions and stage cache | `versioning.py`, `version_cache.py`, `build_versions.py`, `versions.json` | All releases in one warning-free build; stage keys follow staging inputs; restored stages revalidated |

The inventory stores upstream hashes, not copied sources. Its `files` map watches matching local overrides, CSS selectors and the search/fields/
navigation/appearance/comparison interfaces, plus consumed keyboard, history, rich-copy, media, Timeline and Update entry points. Its separate sorted
`overrides` list records exactly which upstream `layouts/`, `assets/`, `i18n/` and `data/` files a local file of the same name replaces. A watched file can
appear in `files` without being overridden, so `--check-baseline` compares the current override set with `overrides` exactly and names every addition or
removal. Hash additions, removals and changes, and override additions or removals, require review; full acceptance writes both fields.
Unchanged hashes alone do not prove interaction compatibility. Prefer deleting
redundant overrides when the target's native implementation meets the site's requirements.

Native reading history stays in the browser's local storage, scoped to the site's base path. Native versions are one site, so latest and archived
pages share one history (each entry keeps its version path). Turning off single-key shortcuts does not disable history; check its clear/remove
controls as well as the keyboard preference. Keep native reading-width and rich-copy behavior.

Use `.fields` only for real parameter definitions where stable anchors and layout improve navigation. Preserve explicit public IDs. Keep ordinary tables
compact and avoid bulk conversion of archived parameter tables. Check current and archived content against shared CSS changes.

## Duo View contracts

Keep `params.ui.compare: true` and Slate as the default reader preset. Native OINK discovers real same-origin HTML translations in Docs, Book and Blog,
providing the page button, Command Palette action, `B` shortcut, Sync Scroll, lazy loading, mobile tabs, history and retry behavior. Do not add a second
comparison controller or route map. HugeGraph has bilingual Docs and Blog content; test Book when real translated Book pages exist.

| Content | English | Chinese |
| --- | --- | --- |
| Latest Docs | `/docs/…` | `/cn/docs/…` |
| Each archived release in `versions.json` | `/<id>/docs/…` | `/<id>/cn/docs/…` |
| Blog shared by every release shell | `/blog/…` | `/cn/blog/…` |

Check entry from both languages. Native desktop panes and mobile tabs must remain readable. Missing/draft/non-HTML translations must not expose an entry;
Print, Markdown and RSS must not carry the reader. Sync Scroll may align approximately when headings differ; improve important shared IDs where evidence
shows poor alignment instead of rewriting the content tree.

An iframe is an ordinary same-origin page. Keep article runtimes such as tables, diagrams, images and code active, while suppressing the top-level shell,
language preference and Kapa initialization inside `window.OinkComparePane`. Before opening, neither the second document nor its reader runtime should load.

## Full acceptance and cache behavior

Full mode runs source/link tests, a fresh strict latest build, the single all-version build and its output validation, both AI modes, Firefox/WebKit
compatibility checks, the complete Chromium regression suite, visual checks and measured search samples. A temporary oversized Markdown fixture also exercises
native index splitting, Save-Data and failed-body retry;
these fixture checks do not claim a production performance benefit. This includes the original search-ranking requirements,
field destinations, six themes, mobile layouts, native components, keyboard behavior, Kapa/consent and ASF CSP. Review representative Before/After images
and a short interaction GIF; keep the full captures as diagnostic evidence rather than putting every screenshot into a PR.

Every build renders every selected version again. The stage cache stores migrated release content under `<version>/<stageKey>/` so worktrees with
different inputs can share the cache. Keys cover the release SHA, `versioning.py`, `oink_module.py`, the locks, `versions.json`, `toolchain.json`,
Docs navigation and the Python version. Both workers read one snapshot of the navigation inputs checked against the plan. A fresh stage rechecks
the working tree's tools and locks against the snapshot before saving. If they changed, rerun with a fresh plan. WebP tools validate
site assets and do not participate in staging. Editing tests, `update_oink.py` or templates keeps stages reusable.
Restored stages are validated again; invalid receipts rebuild. Resume reuses only this existing validated cache path. Quick mode cannot certify missing
historical or browser checks. Have an independent agent review the final combined diff for correctness, security, performance,
compatibility, native reuse and unnecessary complexity.

Release checks clear preview replacements/themes, set `GOWORK=off` and `HUGO_MODULE_WORKSPACE=off`, reject `_vendor`, and verify the Hugo graph. A correct
`go.mod` alone does not prove the rendered site used that module.

## ASF Staging and publication

Open non-Draft ORG and ASF PRs from the same branch. PR approval or a local full pass is not an ASF Staging pass. The trusted workflow on ASF `master`
selects an immutable candidate commit and reads its validated toolchain manifest as data; do not run candidate-controlled setup scripts with publication
credentials. Use the workflow's staging operation after the necessary trusted workflow changes are available on ASF `master`.

```text
operation: staging-next
scope: full
candidate_branch: <candidate branch available in the ASF repository>
confirmation: publish asf-staging-oink
```

This upgrade replaces the legacy per-version CLI (`versioning.py build/validate --version` matrix groups followed by `aggregate`) with the single
native build. The `master` workflow before it cannot build such a candidate. A push to ASF `master` publishes `asf-site` immediately, so merging first
and staging afterwards would put an unstaged build in production. Run this one-time migration in this order:

1. Pass ORG PR CI on the candidate branch.
2. Land a small, reviewed, backward-compatible bridge on ASF `master` that can build the candidate in Staging only (for example a temporary staging job
   that runs the candidate's `build_versions.py` with trusted setup), without changing what a `master` push publishes.
3. Run full Staging for the candidate on `https://hugegraph-oink.staged.apache.org/`. Link the workflow run, candidate SHA and real-host evidence
   listed below in the PR. Replay the published `asf-site` archive paths, including images, fonts and both languages, and account for retired bundles.
4. The merging committer checks that the accepted Staging SHA still matches the PR head before approving and merging. Repeat Staging after
   any candidate change. The merge push publishes `asf-site`. Remove the bridge once this workflow is on `master`.

Once this workflow is on `master`, future OINK upgrade candidates use `staging-next` through `workflow_dispatch` directly. Pull requests and pushes
must reproduce the stage keys from `prepare` (`--expected-plan`). A manual candidate may change stage inputs (`go.mod`, staging code or navigation
data), so it plans its own keys and never reads or writes the shared stage or Hugo resource caches. `prepare` still fixes the source SHA, toolchain,
selection, manifest entries (`versions.json` entry changes require updating `master` or a staging bridge first), origins and publication target.

Staging must wait for E2E success. Record the candidate SHA and workflow run; inspect the real staged origin's bilingual/version routes, same-origin iframe
policy, canonical/hreflang, search, native components, Kapa consent, Print/RSS/Markdown and responsive captures. Changes to the trusted workflow may need a
separate reviewed preparation step before it can build the new candidate. Do not work around that boundary by executing the candidate's publisher.

Production is a separately authorized operation after Staging evidence is accepted. This upgrade command does not dispatch production, write `asf-site`
or merge PRs. `netlify.toml` remains a derived legacy-preview configuration, not another release authority.

## Rollback and cleanup

Revert the complete focused upgrade commit/series, including locks, toolchain, compatibility changes and reviewed inventory. Do not reset unrelated work or
only downgrade the theme lock under newer incompatible overrides. Validate the reverted release with its matching tools, rebuild all configured versions,
and compare Staging with retained Before evidence. Production rollback uses the same explicit release authorization; never patch generated output by hand.

For uncommitted recovery, inspect `review.json`'s exact recovery command: it restores only the first lock/inventory backup and retains adaptations. Toolchain
and source edits need their own focused restore/revert. A fresh `--resume` backup may already pin the target, which the report explicitly records.

If reverting the native URL migration, protect bookmarks created after cutover. Remove the forward redirects and include the reverse rule below in
the reverted shell's root `.htaccess` and its validator. Rehearse the rollback on Staging and verify each language and version without redirect loops.

```apache
RedirectMatch 302 "^/(1\.7|1\.5|1\.3|1\.0)(/.*)?$" "/versions/$1$2"
```

If both a stage cache write and its rollback fail, the error gives the path to the previous slot under `record-*/replaced`. Once all builds using
that cache have stopped, rebuild the affected release and verify its receipt before removing the specific `record-*` directory named in the error.

Keep evidence through acceptance. When it is no longer needed, remove the detached baseline with `git worktree remove /path/to/upgrade-evidence/before-source`
before deleting the external work directory. Retain release/rollback commit IDs and workflow links in the PR or upgrade report.
