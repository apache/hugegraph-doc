# HugeGraph documentation

Bilingual Hugo site using OINK as a pinned Go module. English routes live under
`/docs/`, Chinese routes under `/cn/docs/`; archived releases render natively at
`/<id>/` in the same Hugo build and share the current site shell.

## Task entry points

- Preview or build: `scripts/hugo.sh server` / `scripts/hugo.sh build` (latest
  only); add `--versions 1.7` or `--all-versions` for archived releases.
- Content and contribution checks: [contribution.md](contribution.md).
- OINK upgrades, customization boundaries and recovery:
  [scripts/oink-upgrade.md](scripts/oink-upgrade.md).
- Version builds and publishing: `scripts/build_versions.py` stages archives,
  renders every version in one Hugo process and validates once; see
  `scripts/versioning.py` and `.github/workflows/hugo.yml`. Release selection
  and the archive repository come from `versions.json`.
- Browser regression: `tests/e2e/package.json` and its Playwright configuration.
  Node dependencies are for tests, not the Hugo site build.
- Native component selection, working syntax and site integration:
  [scripts/oink-features.md](scripts/oink-features.md) (including [reference exemplar pages](scripts/oink-features.md#reference-exemplar-pages)). **For every documentation PR**, check whether native OINK components make the change clearer before falling back to plain prose/code fences, and always read it before adding a custom renderer, script or stylesheet.
- Image loading and album selection:
  [Gallery versus Expo](scripts/oink-features.md#image-loading-and-albums).
  Expo's previews, preloading and layout optimizations do not apply to Gallery.

Read the entry relevant to the task; small content edits do not require the full
upgrade or deployment workflow. Use `go.mod` / `go.sum` for the theme and
`toolchain.json` for Hugo/Go pins; sync platform-specific copies with
`python3 scripts/site_toolchain.py --sync` after changing the toolchain.

## Project constraints

- Keep English and Chinese documentation aligned when a change applies to both.
- Wrap new Markdown prose at 160 characters; preserve existing one-line paragraphs and use placeholders for generated IDs.
- Preserve public routes, historical-version navigation and language switching.
  Old `/versions/<id>/` URLs use a temporary `RedirectMatch 302` in `.htaccess`;
  change it to 301 only after staging and production confirm every archived route.
- When removing shared compatibility styles, check archived content against the
  current shell too. Apply necessary native component markers in the archived
  stage migration (`versioning.py stage`); do not rewrite release branches or add a runtime controller.
- Keep HugeGraph branding and behavior in site configuration, data, hooks and
  public OINK APIs. Do not edit the module cache or vendor a theme fork.
- Keep documentation **high-entropy and scannable**:
  - State only what readers need **now and going forward**—drop historical comparisons, "removed obsolete X" notes, and meta labels (e.g., "for humans and agents").
  - Do not duplicate the same steps in both a diagram and a checklist table; keep Mermaid diagrams compact, quote labels with parentheses/special characters (e.g. `-->|"Label (Note)"|`), and verify new/edited Mermaid diagrams in a browser (CI does not parse every diagram).
  - Start body sections at `##` (the page `title` is already `<h1>`), use `filetree` instead of plain `text` for annotated directory trees, and break dense multi-clause list items into sub-bullets. Use clickable Markdown links instead of bare unclickable repo/page paths, and present copyable email/message templates as envelope callouts (see [Email and message templates](scripts/oink-features.md#email-and-message-templates)).
- Prefer native Markdown and public configuration: Cards for parallel choices,
  Steps for ordered actions, Tabs for equivalent examples, FileTree for annotated
  directories (`wrap=true` for complete comments), and `.wide` only for technical
  tables that need intact identifiers; add `.expand` when the native reader helps.
  Keep ordinary tables compact; existing `.td-table--wide` remains compatible.
- Use Gallery for screenshots within an explanation and Expo for standalone image
  albums. Use Mermaid for relationships and flows, Markmap for text outlines, and
  ECharts for quantitative comparisons with source tables and test conditions.
  Adopt components where they clarify real content; keep assets local and runtimes
  loaded only where used, and check their Print/Markdown fallbacks.
- Record necessary upstream template overrides in the upgrade inventory; when
  upstream changes them, reconcile the customization with the new implementation.
- AI resources load only after explicit user consent; disabled AI must make no
  third-party AI requests.
- Validate behavior affected by the change. Theme/runtime changes require strict
  builds and browser checks; visual/navigation changes also need before/after
  screenshots. A rendered site alone does not prove interaction compatibility.
- Before pushing documentation edits, run `bash dist/validate-links.sh`. For
  title, description, keyword, route or substantial body changes, also run the
  source tests with CI's Python, Hugo and WebP tools; build
  and validate a fresh latest artifact. Run `tests/e2e/search-ranking.spec.js`
  when search-facing content changes; keep metadata accurate instead of
  weakening ranking checks. Small prose edits need only focused checks.
- Independent work may run in parallel. Review the final combined diff independently
  for changes affecting runtime behavior or multiple components; local content
  edits can use self-review.
- Local builds and disposable tests may run without repeated confirmation. Remote
  writes and publishing follow the user's explicit task scope.

## PR descriptions

Before drafting or updating a PR, read the [template](.github/PULL_REQUEST_TEMPLATE.md),
[contribution.md](contribution.md)
and the [writing guide](https://github.com/apache/hugegraph/blob/master/docs/CONTRIBUTING.md#write-the-pr-description).

- Keep titles in English. Preserve code, queries and identifiers.
- Explain the reader’s problem with a concrete page or task, the decision and its trade-offs.
- Turn observations into knowledge. Lead verification with conclusions,
  decisive evidence and limitations. Distinguish measured results from
  predictions and mock outcomes.
- Keep key evidence visible. Fold lengthy supporting details in closed
  `<details>` blocks. Omit CI summaries, hashes and routine logs.
- For text-only changes and typos, a short before/after example is enough.
  Images and diagrams are optional for these edits, even when the shared guide requires them.
- For layout, navigation, theme, component, runtime or other visual changes, show
  before/after PNG screenshots and a compact Unicode flow under **Main Changes**.
  Reserve trees for real branches. Split crowded views and use GIFs only when motion helps.
- End with **Impact** and **Languages** on one line covering affected routes and EN/CN alignment.
- Verify the draft and rendered PNG/GIF assets against the latest diff.
  For complex changes, use an independent read-only reviewer when available.
