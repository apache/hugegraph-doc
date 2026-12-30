const { test, expect } = require("./artifact-test");
const { ai, aiRequest } = require("../ui-ai/site-ai.cjs");

const VERSION_IDS = ["latest", "1.7", "1.5", "1.3", "1.0"];
const EXPECTED_IDS = (process.env.EXPECTED_VERSIONS || VERSION_IDS.join(",")).split(",");
// OINK lists native versions first, then configured external versions.
const MENU_IDS = [
  ...VERSION_IDS.filter(id => EXPECTED_IDS.includes(id)),
  ...VERSION_IDS.filter(id => !EXPECTED_IDS.includes(id)),
];
// Unmounted archives follow versioning.version_root_url: production keeps the
// published /versions/<id>/ form, any other historical origin is native.
const HISTORICAL_ORIGIN = new URL(process.env.HISTORICAL_ORIGIN || "https://hugegraph.apache.org/");

function archiveRoot(version) {
  if (EXPECTED_IDS.includes(version)) return `/${version}`;
  const legacy = HISTORICAL_ORIGIN.href === "https://hugegraph.apache.org/";
  return new URL(legacy ? `versions/${version}` : version, HISTORICAL_ORIGIN).href;
}

async function actionManifest(page) {
  return page.locator("#td-action-manifest").evaluate((node) => JSON.parse(node.textContent));
}

async function versionOption(page, id) {
  const manifest = await actionManifest(page);
  return manifest.actions
    .find((item) => item.id === "switch_version")
    .options.find((item) => item.id === id);
}

test("one native build records the immutable version manifest", async ({ request }) => {
  const response = await request.get("/build-metadata/versions.json");
  expect(response.ok()).toBeTruthy();
  const manifest = await response.json();
  expect(manifest.schemaVersion).toBe(2);
  expect(manifest.hugoProcesses).toBe(1);
  expect(manifest.versions.map((entry) => entry.id)).toEqual(EXPECTED_IDS);
  for (const entry of manifest.versions) {
    expect(entry.sha).toMatch(/^[0-9a-f]{40}$/);
    expect(new URL(entry.baseURL).pathname).toBe(entry.archived ? `/${entry.id}/` : "/");
  }
});

for (const locale of ["en", "cn"]) {
  test(`latest ${locale} exposes the fixed version order`, async ({ page }) => {
    await page.goto(locale === "cn" ? "/cn/docs/" : "/docs/");
    const manifest = await actionManifest(page);
    const action = manifest.actions.find((item) => item.id === "switch_version");
    expect(action.options.map((item) => item.id)).toEqual(MENU_IDS);
    const prefix = locale === "cn" ? "/cn" : "";
    for (const version of VERSION_IDS.slice(1)) {
      const option = action.options.find((item) => item.id === version);
      expect(option.url, version).toBe(`${archiveRoot(version)}${prefix}/docs/`);
    }
  });
}

for (const version of VERSION_IDS.slice(1)) {
  for (const locale of ["en", "cn"]) {
    test(`${version} ${locale} Markdown home links only to available archived content`, async ({ request }) => {
      test.skip(!EXPECTED_IDS.includes(version), "latest-only staging artifact");
      const prefix = `/${version}${locale === "cn" ? "/cn" : ""}`;
      const response = await request.get(`${prefix}/index.md`);
      expect(response.ok()).toBeTruthy();
      const markdown = await response.text();
      const links = [...markdown.matchAll(/\]\(([^)]+)\)/g)].map(match => match[1]);
      const targets = links.map(link => new URL(link, response.url()));
      expect(targets.map(target => target.pathname)).toContain(`${prefix}/docs/`);
      expect(markdown).not.toContain("docker run");
      const origins = [
        new URL(response.url()).origin,
        "https://hugegraph.apache.org",
        "https://hugegraph-oink.staged.apache.org",
      ];
      for (const url of targets) {
        expect(origins).toContain(url.origin);
        expect(url.pathname.startsWith(prefix + "/"), url.href).toBe(true);
        const target = await request.get(url.pathname + url.search);
        expect(target.ok(), `Missing archived Markdown target: ${url.href}`).toBeTruthy();
      }
    });

    test(`${version} ${locale} is archived and directly reachable`, async ({ page }) => {
      test.skip(!EXPECTED_IDS.includes(version), "latest-only staging artifact");
      const prefix = `/${version}${locale === "cn" ? "/cn" : ""}`;
      await page.goto(`${prefix}/docs/`);
      await expect(page.locator('meta[name="robots"]')).toHaveAttribute(
        "content",
        /noindex\s*,?\s*follow/i
      );
      await expect(page.locator(".td-page-notice--primary")).toBeVisible();
      const manifest = await actionManifest(page);
      const action = manifest.actions.find((item) => item.id === "switch_version");
      expect(action.options.map((item) => item.id)).toEqual(MENU_IDS);
    });
  }
}

// Historical content shares the current theme; its technical catalogue needs
// the same authored layout policy without changing archived option values.
for (const version of VERSION_IDS.slice(1)) {
  for (const locale of ["en", "cn"]) {
    test(`${version} ${locale} archived configuration catalogues keep mobile identifiers readable`, async ({ page }) => {
      test.skip(!EXPECTED_IDS.includes(version), "latest-only staging artifact");
      await page.setViewportSize({ width: 390, height: 844 });
      const prefix = `/${version}${locale === "cn" ? "/cn" : ""}`;
      await page.goto(`${prefix}/docs/config/config-option/`);
      for (const details of await page.locator(".td-content details").all()) {
        if (!await details.evaluate(node => node.open)) await details.locator(":scope > summary").click();
      }
      await page.evaluate(() => document.fonts.ready);
      const tables = page.locator(".td-content table");
      expect(await tables.count()).toBeGreaterThan(0);
      // Counts and optional sections differ between immutable releases.
      await expect(page.locator(".td-content table:not(.td-table--wide)")).toHaveCount(0);
      for (const key of ["gremlin.graph", "rocksdb.data_path"]) {
        const cell = page.locator(".td-content tbody tr > td:first-child")
          .filter({ hasText: new RegExp(`^\\s*${key.replaceAll(".", "\\.")}\\s*$`) });
        await expect(cell).toHaveCount(1);
        const wrapper = cell.locator("xpath=ancestor::div[contains(concat(' ', normalize-space(@class), ' '), ' td-table-scroll ')][1]");
        await wrapper.scrollIntoViewIfNeeded();
        const measurement = await cell.evaluate(node => {
          const walker = document.createTreeWalker(node, NodeFilter.SHOW_TEXT);
          const tops = [];
          let text;
          while ((text = walker.nextNode())) {
            if (!text.textContent.trim()) continue;
            const range = document.createRange();
            range.selectNodeContents(text);
            for (const rectangle of range.getClientRects()) {
              if (!tops.some(top => Math.abs(top - rectangle.top) < 1)) tops.push(rectangle.top);
            }
          }
          return { lines: tops.length, font: parseFloat(getComputedStyle(node).fontSize) };
        });
        expect(measurement.lines, key).toBe(1);
        expect(measurement.font, key).toBeGreaterThanOrEqual(14);
        expect(await wrapper.evaluate(node => node.scrollWidth > node.clientWidth + 1)).toBe(true);
        await expect(wrapper).toHaveAttribute("tabindex", "0");
        await wrapper.focus();
        await wrapper.press("ArrowRight");
        await expect.poll(() => wrapper.evaluate(node => node.scrollLeft)).toBeGreaterThan(0);
      }
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1)).toBe(true);
    });
  }
}

const archivedReferenceCatalogues = [
  [VERSION_IDS.slice(1), 'quickstart/toolchain/hugegraph-tools', 1, [['HUGEGRAPH_TRUST_STORE_PASSWORD', 1]]],
  [VERSION_IDS.slice(1), 'quickstart/toolchain/hugegraph-loader', 1, [['single-insert-threads', 1]]],
  [['1.7'], 'clients/restful-api/graphspace', 2, [['internal_algorithm_image_url', 2]]],
  [['1.7'], 'quickstart/toolchain/hugegraph-hubble', 1, [['gremlin.vertex_degree_limit', 1]]],
  [['1.7'], 'quickstart/hugegraph-ai/config-reference', 3, [
    ['OPENAI_TEXT2GQL_LANGUAGE_MODEL', 1], ['LITELLM_TEXT2GQL_LANGUAGE_MODEL', 1], ['OLLAMA_TEXT2GQL_LANGUAGE_MODEL', 1]
  ]],
  [['1.7'], 'quickstart/hugegraph/hugegraph-pd', 1, [['HG_PD_INITIAL_STORE_COUNT', 1]]],
  [['1.7'], 'quickstart/hugegraph/hugegraph-hstore', 1, [['HG_STORE_RAFT_ADDRESS', 1]]]
];

for (const [versions, route, wideCount, identifiers] of archivedReferenceCatalogues) {
  for (const version of versions) {
    for (const locale of ['en', 'cn']) {
      test(`${version} ${locale} archived technical reference ${route} keeps mobile identifiers readable`, async ({ page }) => {
        test.skip(!EXPECTED_IDS.includes(version), 'latest-only staging artifact');
        await page.setViewportSize({ width: 390, height: 844 });
        await page.goto(`/${version}${locale === 'cn' ? '/cn' : ''}/docs/${route}/`);
        await page.evaluate(() => document.fonts.ready);
        const tables = page.locator('.td-content table.td-table--wide');
        await expect(tables).toHaveCount(wideCount);
        for (const [identifier, expectedTables] of identifiers) {
          const matchingTables = tables.filter({ hasText: identifier });
          await expect(matchingTables, identifier).toHaveCount(expectedTables);
          const cells = matchingTables.locator('tbody td').filter({ hasText: identifier });
          const measurements = await cells.evaluateAll((nodes, identifier) => nodes.flatMap(node => {
            const walker = document.createTreeWalker(node, NodeFilter.SHOW_TEXT);
            const results = [];
            let text;
            while ((text = walker.nextNode())) {
              const start = text.textContent.indexOf(identifier);
              if (start < 0) continue;
              const range = document.createRange();
              range.setStart(text, start);
              range.setEnd(text, start + identifier.length);
              results.push({ lines: new Set(Array.from(range.getClientRects(), rect => Math.round(rect.top))).size,
                font: parseFloat(getComputedStyle(text.parentElement).fontSize) });
            }
            return results;
          }), identifier);
          expect(measurements.length, identifier).toBeGreaterThan(0);
          for (const measurement of measurements) {
            expect(measurement.lines, identifier).toBe(1);
            expect(measurement.font, identifier).toBeGreaterThanOrEqual(14);
          }
        }
        for (const table of await tables.all()) {
          const wrapper = table.locator('..');
          await wrapper.scrollIntoViewIfNeeded();
          if (await wrapper.evaluate(node => node.scrollWidth > node.clientWidth + 1)) {
            await expect(wrapper).toHaveAttribute('tabindex', '0');
            await wrapper.focus();
            await wrapper.press('ArrowRight');
            await expect.poll(() => wrapper.evaluate(node => node.scrollLeft)).toBeGreaterThan(0);
          }
        }
        expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1)).toBe(true);
      });
    }
  }
}

// Archives moved from /versions/<id>/ to native /<id>/ roots. The artifact
// server applies the published .htaccess RedirectMatch rules.
for (const version of VERSION_IDS.slice(1)) {
  test(`${version} legacy /versions/ URLs redirect temporarily to the native root`, async ({ request }) => {
    test.skip(!EXPECTED_IDS.includes(version), "latest-only staging artifact");
    for (const [legacy, target] of [
      [`/versions/${version}/en/`, `/${version}/docs/`],
      [`/versions/${version}/%69mg/logo.svg?s=a%2Fb`, "/img/logo.svg?s=a%2Fb"],
      [`/versions/${version}/images/docs/graphs/tinkerpop-modern.png`, "/images/docs/graphs/tinkerpop-modern.png"],
      [`/versions/${version}/webfonts/fa-solid-900.woff2`, "/webfonts/fa-solid-900.woff2"],
      [`/versions/${version}/docs/images/test.png`, `/${version}/docs/images/test.png`],
      [`/versions/${version}/docs/?q=1`, `/${version}/docs/?q=1`],
      [`/versions/${version}/cn/docs/`, `/${version}/cn/docs/`],
      [`/versions/${version}`, `/${version}`],
    ]) {
      const response = await request.get(legacy, { maxRedirects: 0 });
      expect(response.status(), legacy).toBe(302);
      expect(response.headers().location, legacy).toBe(target);
    }
    const followed = await request.get(`/versions/${version}/docs/`);
    expect(followed.ok()).toBeTruthy();
    expect(new URL(followed.url()).pathname).toBe(`/${version}/docs/`);
  });
}

test("1.0 flat Server URL remains a static alias", async ({ request }) => {
  test.skip(!EXPECTED_IDS.includes("1.0"), "latest-only staging artifact");
  const response = await request.get(
    "/1.0/docs/quickstart/hugegraph-server/"
  );
  expect(response.ok()).toBeTruthy();
  const body = await response.text();
  expect(body).toMatch(
    /http-equiv=["']?refresh["']?[^>]+quickstart\/hugegraph\/hugegraph-server/
  );
  expect(body).toMatch(
    /rel=["']?canonical["']?[^>]+\/1\.0\/docs\/quickstart\/hugegraph\/hugegraph-server\//
  );
});

test("desktop and mobile selectors preserve query and hash for an equivalent page", async ({
  page
}) => {
  test.skip(!EXPECTED_IDS.includes("1.7"), "latest-only staging artifact");
  await page.goto("/docs/quickstart/hugegraph/?query=server#server");
  const option = await versionOption(page, "1.7");
  expect(option.equivalent).toBe(true);
  expect(option.fallback).toBe(false);

  const desktop = page.locator(
    ".td-nav-hover-menu.td-nav-version-menu a[data-hg-version-id='1.7']"
  );
  const href = await desktop.getAttribute("href");
  expect(new URL(href, page.url()).search).toBe("?query=server");
  expect(new URL(href, page.url()).hash).toBe("#server");
  expect(new URL(href, page.url()).pathname).toBe(new URL(option.url, page.url()).pathname);
  await page.locator(".td-nav-hover-menu.td-nav-version-menu [data-td-nav-hover-trigger]").hover();
  await expect(desktop).toBeVisible();
  await desktop.click();
  await expect(page).toHaveURL((url) =>
    url.pathname === new URL(option.url, page.url()).pathname &&
    url.search === "?query=server" &&
    url.hash === "#server"
  );

  await page.goto("/docs/quickstart/hugegraph/?query=server#server");
  await page.setViewportSize({ width: 390, height: 844 });
  await page.locator("[data-td-shell-drawer-open]").click();
  const drawer = page.locator(
    "#td-shell-sidebar a[data-hg-version-id='1.7']"
  );
  await expect(drawer).toHaveAttribute("href", href);
  await drawer.click();
  await expect(page).toHaveURL((url) =>
    url.pathname === new URL(option.url, page.url()).pathname &&
    url.search === "?query=server" &&
    url.hash === "#server"
  );
});

test("Palette version choice uses the same equivalent target", async ({ page }) => {
  test.skip(!EXPECTED_IDS.includes("1.7"), "latest-only staging artifact");
  await page.goto("/docs/quickstart/hugegraph/?query=server#server");
  const option = await versionOption(page, "1.7");
  await page.locator("[data-td-shell-search-open]").first().click();
  const input = page.locator("#td-shell-search .td-shell-search__input");
  await input.fill("Releases");
  await page
    .locator('[role="option"]')
    .filter({ hasText: /^Releases$/ })
    .first()
    .click();
  await page
    .locator('[role="option"]')
    .filter({ hasText: /^1\.7$/ })
    .click();
  await expect(page).toHaveURL((url) =>
    url.pathname === new URL(option.url, page.url()).pathname &&
    url.search === "?query=server" &&
    url.hash === "#server"
  );
});

test("historical selectors preserve the readme route across desktop, mobile, and Palette", async ({
  page
}) => {
  test.skip(
    !["1.7", "1.5", "1.3"].every((version) => EXPECTED_IDS.includes(version)),
    "latest-only staging artifact"
  );

  await page.goto(
    "/1.7/docs/introduction/readme/?query=history#overview"
  );
  let option = await versionOption(page, "1.5");
  expect(option.equivalent).toBe(true);
  expect(option.fallback).toBe(false);
  expect(new URL(option.url, page.url()).pathname).toBe(
    "/1.5/docs/introduction/readme/"
  );
  const desktop = page.locator(
    ".td-nav-hover-menu.td-nav-version-menu a[data-hg-version-id='1.5']"
  );
  await page.locator(".td-nav-hover-menu.td-nav-version-menu [data-td-nav-hover-trigger]").hover();
  await desktop.click();
  await expect(page).toHaveURL((url) =>
    url.pathname === "/1.5/docs/introduction/readme/" &&
    url.search === "?query=history" &&
    url.hash === "#overview"
  );

  await page.goto(
    "/1.7/cn/docs/introduction/readme/?query=history#overview"
  );
  await page.setViewportSize({ width: 390, height: 844 });
  await page.locator("[data-td-shell-drawer-open]").click();
  const mobile = page.locator(
    "#td-shell-sidebar a[data-hg-version-id='1.3']"
  );
  await page.locator("#td-shell-sidebar .hg-version-overflow summary").click();
  await mobile.click();
  await expect(page).toHaveURL((url) =>
    url.pathname === "/1.3/cn/docs/introduction/readme/" &&
    url.search === "?query=history" &&
    url.hash === "#overview"
  );

  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto(
    "/1.3/docs/introduction/readme/?query=history#overview"
  );
  option = await versionOption(page, "1.5");
  expect(new URL(option.url, page.url()).pathname).toBe(
    "/1.5/docs/introduction/readme/"
  );
  await page.locator("[data-td-shell-search-open]").first().click();
  const input = page.locator("#td-shell-search .td-shell-search__input");
  await input.fill("Releases");
  await page
    .locator('[role="option"]')
    .filter({ hasText: /^Releases$/ })
    .first()
    .click();
  await page
    .locator('[role="option"]')
    .filter({ hasText: /^1\.5$/ })
    .click();
  await expect(page).toHaveURL((url) =>
    url.pathname === "/1.5/docs/introduction/readme/" &&
    url.search === "?query=history" &&
    url.hash === "#overview"
  );
});

test("introduction aliases resolve bidirectionally without merging canonical pages", async ({
  page
}) => {
  test.skip(
    !["1.7", "1.5", "1.3", "1.0"].every((version) =>
      EXPECTED_IDS.includes(version)
    ),
    "latest-only staging artifact"
  );

  await page.goto("/docs/introduction/?query=history#overview");
  let option = await versionOption(page, "1.5");
  expect(option.equivalent).toBe(true);
  expect(option.fallback).toBe(false);
  expect(new URL(option.url, page.url()).pathname).toBe(
    "/1.5/docs/introduction/readme/"
  );
  await page.locator(".td-nav-hover-menu.td-nav-version-menu [data-td-nav-hover-trigger]").hover();
  await page
    .locator(".td-nav-hover-menu.td-nav-version-menu a[data-hg-version-id='1.5']")
    .click();
  await expect(page).toHaveURL((url) =>
    url.pathname === "/1.5/docs/introduction/readme/" &&
    url.search === "?query=history" &&
    url.hash === "#overview"
  );

  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/cn/docs/introduction/?query=history#overview");
  await page.locator("[data-td-shell-drawer-open]").click();
  await page.locator("#td-shell-sidebar .hg-version-overflow summary").click();
  await page
    .locator("#td-shell-sidebar a[data-hg-version-id='1.3']")
    .click();
  await expect(page).toHaveURL((url) =>
    url.pathname === "/1.3/cn/docs/introduction/readme/" &&
    url.search === "?query=history" &&
    url.hash === "#overview"
  );

  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto(
    "/1.7/docs/introduction/readme/?query=history#overview"
  );
  option = await versionOption(page, "latest");
  expect(new URL(option.url, page.url()).pathname).toBe("/docs/introduction/");
  await page.locator("[data-td-shell-search-open]").first().click();
  await page.locator("#td-shell-search .td-shell-search__input").fill("Releases");
  await page
    .locator('[role="option"]')
    .filter({ hasText: /^Releases$/ })
    .first()
    .click();
  await page
    .locator('[role="option"]')
    .filter({ hasText: /^latest$/ })
    .click();
  await expect(page).toHaveURL((url) =>
    url.pathname === "/docs/introduction/" &&
    url.search === "?query=history" &&
    url.hash === "#overview"
  );

  for (const locale of ["en", "cn"]) {
    const prefix = locale === "cn" ? "/cn" : "";
    await page.goto(`/1.7${prefix}/docs/introduction/`);
    option = await versionOption(page, "latest");
    expect(new URL(option.url, page.url()).pathname).toBe(
      `${prefix}/docs/introduction/`
    );
    expect(option.equivalent).toBe(true);
    expect(option.fallback).toBe(false);
  }
});

for (const locale of ["en", "cn"]) {
  test(`${locale} missing page falls back to its docs root once`, async ({ page }) => {
    test.skip(!EXPECTED_IDS.includes("1.0"), "latest-only staging artifact");
    const prefix = locale === "cn" ? "/cn" : "";
    await page.goto(`${prefix}/docs/guides/security/?query=discard#discard`);
    const option = await versionOption(page, "1.0");
    expect(option.fallback).toBe(true);
    expect(option.equivalent).toBe(false);
    expect(new URL(option.url, page.url()).pathname).toBe(`/1.0${prefix}/docs/`);
    expect(new URL(option.url, page.url()).search).toBe("");
    expect(new URL(option.url, page.url()).hash).toBe("#hg-version-fallback");

    await page.evaluate((target) => {
      window.OinkActions.run("switch_version", { value: target });
    }, option);
    await page.waitForURL((url) => url.pathname === `/1.0${prefix}/docs/`);
    await expect(
      page.locator("[data-hg-version-fallback-notice]")
    ).toHaveCount(1);
    expect(new URL(page.url()).search).toBe("");
    expect(new URL(page.url()).hash).toBe("");
    await page.reload();
    await expect(
      page.locator("[data-hg-version-fallback-notice]")
    ).toHaveCount(0);
  });
}

function localePrefix(locale) {
  return locale === "cn" ? "/cn" : "";
}

// Static assets of the retired /versions/<id>/ tree come from the shared site
// root; .htaccess sends them there before the general archive rule.
for (const [version, legacy, target] of [
  ["1.7", "/versions/1.7/img/logo.svg", "/img/logo.svg"],
  ["1.5", "/versions/1.5/img/logo.svg", "/img/logo.svg"],
  ["1.3", "/versions/1.3/favicon.svg", "/favicon.svg"],
]) {
  test(`${legacy} redirects temporarily to the shared ${target}`, async ({ request }) => {
    test.skip(!EXPECTED_IDS.includes(version), "latest-only staging artifact");
    const redirect = await request.get(legacy, { maxRedirects: 0 });
    expect(redirect.status()).toBe(302);
    expect(redirect.headers().location).toBe(target);
    const followed = await request.get(legacy);
    expect(followed.status()).toBe(200);
    expect(new URL(followed.url()).pathname).toBe(target);
    expect(followed.headers()["content-type"]).toMatch(/^image\/svg\+xml\b/);
    expect(await followed.text()).toContain("<svg");
  });
}

// Mirrors LEGACY_IA_ROUTE_MAP in scripts/versioning.py: 1.3 and 1.0 keep the
// pre-regrouping flat routes as native aliases of the moved pages.
const LEGACY_IA_ROUTES = [
  ["docs/introduction/", "docs/introduction/readme/"],
  ["docs/quickstart/hugegraph-server/", "docs/quickstart/hugegraph/hugegraph-server/"],
  ["docs/quickstart/hugegraph-hubble/", "docs/quickstart/toolchain/hugegraph-hubble/"],
  ["docs/quickstart/hugegraph-loader/", "docs/quickstart/toolchain/hugegraph-loader/"],
  ["docs/quickstart/hugegraph-tools/", "docs/quickstart/toolchain/hugegraph-tools/"],
  ["docs/quickstart/hugegraph-computer/", "docs/quickstart/computing/hugegraph-computer/"],
  ["docs/quickstart/hugegraph-client/", "docs/quickstart/client/hugegraph-client/"],
];

test("legacy flat routes cover every 1.3 and 1.0 edition and language", () => {
  expect(LEGACY_IA_ROUTES).toHaveLength(7);
  expect(["1.3", "1.0"].length * 2 * LEGACY_IA_ROUTES.length).toBe(28);
});

for (const version of ["1.3", "1.0"]) {
  for (const locale of ["en", "cn"]) {
    test(`${version} ${locale} legacy flat routes stay in their edition and language`, async ({ page, request }) => {
      test.skip(!EXPECTED_IDS.includes(version), "latest-only staging artifact");
      const prefix = `/${version}${localePrefix(locale)}`;
      const language = locale === "cn" ? "zh-CN" : "en-US";
      for (const [legacy, moved] of LEGACY_IA_ROUTES) {
        const alias = await request.get(`${prefix}/${legacy}`);
        expect(alias.ok(), legacy).toBeTruthy();
        const body = await alias.text();
        const refresh = body.match(/http-equiv=["']?refresh["']?\s+content=["']?0;\s*url=([^"'\s>]+)/i);
        expect(refresh, `${prefix}/${legacy} must be an alias`).toBeTruthy();
        expect(new URL(refresh[1], alias.url()).pathname).toBe(`${prefix}/${moved}`);
        expect(body).toMatch(new RegExp(`<html lang=["']?${language}\\b`));
        const target = await request.get(`${prefix}/${moved}`);
        expect(target.ok(), `${prefix}/${moved}`).toBeTruthy();
        const html = await target.text();
        expect(html).not.toMatch(/http-equiv=["']?refresh/i);
        expect(html).toMatch(new RegExp(`<html[^>]*\\blang=["']?${language}\\b`));
      }
      // A browser follows the alias to the moved page of the same edition.
      const [legacy, moved] = LEGACY_IA_ROUTES[1];
      await page.goto(`${prefix}/${legacy}`);
      await page.waitForURL(url => url.pathname === `${prefix}/${moved}`);
      await expect(page.locator("html")).toHaveAttribute("lang", language);
    });
  }
}

// Current REST API pages point readers at the same page of older releases.
// A full build links the mounted release and must contain the target; a build
// without that release links it like the version switcher (archiveRoot).
const REST_HISTORY_PAGES = ["", "auth/", "graphs/"];
for (const locale of ["en", "cn"]) {
  test(`${locale} REST API history links follow the releases in this build`, async ({ page, request }) => {
    const prefix = localePrefix(locale);
    let count = 0;
    for (const relative of REST_HISTORY_PAGES) {
      const route = `${prefix}/docs/clients/restful-api/${relative}`;
      const expected = ["1.7", "1.5"].map(version =>
        `${archiveRoot(version)}${prefix}/docs/clients/restful-api/${relative}`);
      await page.goto(route);
      const hrefs = await page.locator(".td-content a[href]").evaluateAll(links => links
        .map(link => link.getAttribute("href"))
        .filter(href => /^(?:https:\/\/[^/]+)?(?:\/versions)?\/1\.[0-9]+\//.test(href)));
      expect(hrefs, route).toEqual(expected);
      count += hrefs.length;
      const markdown = await (await request.get(`${route}index.md`)).text();
      for (const href of expected) expect(markdown, `${route}index.md`).toContain(`](${href})`);
      for (const href of expected.filter(href => href.startsWith("/"))) {
        const target = await request.get(href);
        expect(target.ok(), href).toBeTruthy();
        expect(new URL(target.url()).pathname).toBe(href);
      }
    }
    expect(count).toBe(6);
  });
}

// Each version and language root renders its own Kapa source group; older
// releases without an index keep a localized local notice, even after consent
// was granted elsewhere and inside Duo View panes.
const KAPA_UNAVAILABLE = {
  en: version => `Ask AI has no documentation index for ${version} yet. Please use local search.`,
  cn: version => `${version} 版本尚未建立 AI 文档索引，请先使用本地搜索。`,
};
const KAPA_MOCK_BUNDLE = `
(function () {
  var queued = window.Kapa && window.Kapa.q ? window.Kapa.q.slice() : [];
  window.__kapaCalls = window.__kapaCalls || [];
  window.Kapa = function (method, value) {
    window.__kapaCalls.push([method, value]);
    if (method === 'render' && value && value.onRender) value.onRender();
  };
  queued.forEach(function (args) { window.Kapa.apply(null, Array.from(args)); });
})();`;

async function checkAIConfig(scope, version, locale) {
  if (!ai.enabled) {
    await expect(scope.locator(
      '#hg-ai-config, [data-hg-ask-ai], [data-hg-ai-consent], script[src*="kapa-adapter"], script[data-hg-kapa-widget]'
    )).toHaveCount(0);
    expect(await scope.evaluate(() => typeof window.Kapa)).toBe("undefined");
    return;
  }
  const configNode = scope.locator("#hg-ai-config");
  await expect(configNode).toHaveCount(1);
  const config = await configNode.evaluate(node => JSON.parse(node.textContent));
  const unavailable = KAPA_UNAVAILABLE[locale](version);
  const group = ai.source_groups[version]?.[locale] || "";
  expect({
    websiteId: config.websiteId, version: config.version, locale: config.locale,
    sourceGroupId: config.sourceGroupId, unavailable: config.labels.unavailable,
  }).toEqual({
    websiteId: ai.website_id, version, locale: locale === "cn" ? "zh" : "en",
    sourceGroupId: group, unavailable,
  });
  if (!group) expect(config.labels.version).toBe(unavailable);
}

for (const version of VERSION_IDS) {
  for (const locale of ["en", "cn"]) {
    test(`${version} ${locale} Ask AI selects only this release's Kapa source group`, async ({ page }) => {
      test.skip(!EXPECTED_IDS.includes(version), "latest-only staging artifact");
      test.setTimeout(60_000);
      const external = [];
      await page.route(aiRequest, route => {
        external.push(route.request().url());
        return route.request().url().startsWith("https://widget.kapa.ai/kapa-widget.bundle.js")
          ? route.fulfill({ status: 200, contentType: "text/javascript", body: KAPA_MOCK_BUNDLE })
          : route.abort();
      });
      await page.addInitScript(key => localStorage.setItem(key, "granted"), `hg-ai-consent:v2:${ai.website_id}`);
      const route = `${version === "latest" ? "" : `/${version}`}${localePrefix(locale)}/docs/`;
      await page.goto(route);
      await checkAIConfig(page, version, locale);
      // Remembered consent never loads AI before an explicit request.
      await page.waitForLoadState("load");
      expect(external).toEqual([]);

      // Duo View panes render their own release config and never bind AI.
      await page.locator("[data-td-compare-open]").click();
      const dialog = page.locator("dialog[data-td-compare]");
      const frames = dialog.locator(".td-compare__body:not([aria-busy]) > iframe[data-td-compare-frame]");
      await expect(frames).toHaveCount(2, { timeout: 15_000 });
      for (const [index, paneLocale] of [locale, locale === "en" ? "cn" : "en"].entries()) {
        const frame = await (await frames.nth(index).elementHandle()).contentFrame();
        await frame.waitForFunction(() => window.OinkComparePane === true);
        await checkAIConfig(frame, version, paneLocale);
        expect(await frame.evaluate(() => document.querySelector(".hg-ask-ai-launcher")?.dataset.hgAiBound)).toBeUndefined();
        await expect(frame.locator("script[data-hg-kapa-widget]")).toHaveCount(0);
      }
      await dialog.locator("[data-td-compare-close]").click();
      await expect(dialog).toHaveCount(0);
      expect(external).toEqual([]);

      if (!ai.enabled) {
        await page.locator("[data-td-shell-search-open]").first().click();
        await page.locator("#td-shell-search .td-shell-search__input").fill("server");
        await expect(page.getByRole("option").first()).toBeVisible();
        await checkAIConfig(page, version, locale);
        expect(external).toEqual([]);
        return;
      }
      await page.locator(".hg-ask-ai-launcher").click();
      await expect(page.locator("[data-hg-ai-consent]")).toBeHidden();
      const group = ai.source_groups[version]?.[locale];
      if (group) {
        await expect.poll(() => external.length).toBe(1);
        const script = page.locator("script[data-hg-kapa-widget]");
        await expect(script).toHaveAttribute("data-source-group-ids-include", group);
        await expect(script).toHaveAttribute("data-language", locale === "cn" ? "zh" : "en");
        await expect.poll(() => page.evaluate(() => window.__kapaCalls || [])).toContainEqual(["setSourceGroupIDs", [group]]);
        const calls = await page.evaluate(() => window.__kapaCalls.filter(([method]) => method === "setSourceGroupIDs"));
        expect(calls).toEqual([["setSourceGroupIDs", [group]]]);
        expect(external).toEqual([expect.stringMatching(/^https:\/\/widget\.kapa\.ai\/kapa-widget\.bundle\.js(?:\?|$)/)]);
      } else {
        await expect(page.locator("[data-hg-ai-status]")).toHaveText(KAPA_UNAVAILABLE[locale](version));
        await expect(page.locator("script[data-hg-kapa-widget]")).toHaveCount(0);
        expect(await page.evaluate(() => typeof window.Kapa)).toBe("undefined");
        expect(external).toEqual([]);
      }
    });
  }
}
