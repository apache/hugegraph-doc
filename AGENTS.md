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
  [scripts/oink-features.md](scripts/oink-features.md). **For every documentation PR**, check whether native OINK components make the change clearer before falling back to plain prose/code fences, and always read it before adding a custom renderer, script or stylesheet.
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
  - Do not duplicate the same steps in both a diagram and a checklist table; keep Mermaid diagrams compact rather than tall vertical flowcharts.
  - Break dense multi-clause list items into sub-bullets, use clickable Markdown links instead of bare unclickable repo/page paths, and present copyable email/message templates as envelope callouts (see [Email and message templates](scripts/oink-features.md#email-and-message-templates)).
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

Use [.github/PULL_REQUEST_TEMPLATE.md](.github/PULL_REQUEST_TEMPLATE.md), [contribution.md](contribution.md) and the canonical
[PR writing guide](https://github.com/apache/hugegraph/blob/master/docs/CONTRIBUTING.md#write-the-pr-description).

- Explain the reader’s problem, the decision and its trade-off. Give a concrete page or task.
  End with one line for **Impact** and **Languages**, covering affected routes and EN/CN alignment.
- For text-only changes and typos, a short before/after example is enough. Images and diagrams are optional.
- For visual, layout, navigation, theme, component or runtime changes, put before/after screenshots
  with descriptive alt text near the start of **Main Changes**. Prefer a GIF when motion clarifies an interaction.
  Show the outcome in frame one and keep it visible or label intermediate states.
  Include a compact Unicode flow in a fenced text block. Check both visuals against the latest diff.

Keep titles in English and preserve code, queries and identifiers. Use multiple
images for distinct decisions when one view would be crowded. Reserve trees for branches.

Turn observations into knowledge. Lead verification with a **conclusion**.
Use short Markdown bullets to show how the change helps a reader, which check
would catch the old mistake and what remains unverified. Check current defaults.
Keep decisive evidence visible and fold lengthy supporting cases in closed
`<details>` with a clear `<summary>`. Omit CI summaries, hashes, logs and job IDs.

For complex or unfamiliar changes, ask a fresh read-only reviewer when available.
Give them the finished draft and images first. Can they explain the problem,
decision, evidence and limits? Then compare their reading with the diff and
test evidence. Fix material gaps before publishing.
