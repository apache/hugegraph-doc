const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { spawnSync } = require('node:child_process');
const test = require('node:test');

const root = path.resolve(__dirname, '../..');
const groups = Object.fromEntries(['latest', '1.7', '1.5'].map(version => [
  version, { en: `${version}-en`, cn: `${version}-cn` },
]));

// Render the real config partial and hook in a tiny site, without the theme or
// network access, so these checks exercise Hugo's actual map/merge semantics.
function render(version, { enabled = true, sourceGroups = groups } = {}) {
  const directory = fs.mkdtempSync(path.join(os.tmpdir(), 'hg-ai-version-'));
  const write = (file, value) => {
    const target = path.join(directory, file);
    fs.mkdirSync(path.dirname(target), { recursive: true });
    fs.writeFileSync(target, value);
  };
  try {
    for (const file of ['layouts/_partials/ai/config.html', 'layouts/_partials/hooks/body-end.html',
      'assets/js/hugegraph-shell.js', 'assets/js/kapa-adapter.js', 'i18n/en.yaml', 'i18n/zh-CN.yaml']) {
      write(file, fs.readFileSync(path.join(root, file)));
    }
    write('layouts/home.html', '<html><body>{{ partial "hooks/body-end.html" . }}</body></html>');
    // OINK's content/version-identity.html names .Site.Version.Name in native
    // version builds and params.version otherwise; this fixture has no theme.
    write('layouts/_partials/content/version-identity.html',
      '{{ return (dict "name" .Site.Params.version) }}');
    write('hugo.json', JSON.stringify({
      baseURL: 'https://example.org/', defaultContentLanguage: 'en',
      disableKinds: ['taxonomy', 'term', 'RSS', 'sitemap', 'robotsTXT', '404'],
      languages: { en: { languageCode: 'en-US' }, cn: { languageCode: 'zh-CN' } },
      params: { version, brand_color: '#532fc9', ai_search: {
        enabled, provider: 'kapa', website_id: 'test-website', source_groups: sourceGroups,
      } },
    }));
    const result = spawnSync(process.env.HUGO_BIN || 'hugo', ['--source', directory], {
      encoding: 'utf8', timeout: 30_000,
    });
    const pages = {};
    if (result.status === 0) {
      for (const [locale, file] of [['en', 'index.html'], ['cn', 'cn/index.html']]) {
        const html = fs.readFileSync(path.join(directory, 'public', file), 'utf8');
        const match = html.match(/id="hg-ai-config">([\s\S]*?)<\/script>/);
        pages[locale] = { html, config: match && JSON.parse(match[1]) };
      }
    }
    return { ...result, pages };
  } finally {
    fs.rmSync(directory, { recursive: true, force: true });
  }
}

for (const version of ['latest', '1.7', '1.5']) {
  test(`Ask AI selects only ${version}'s language groups and names that version`, () => {
    const result = render(version);
    assert.equal(result.status, 0, result.stderr || result.stdout);
    for (const locale of ['en', 'cn']) {
      const { config, html } = result.pages[locale];
      assert.equal(config.sourceGroupId, `${version}-${locale}`);
      assert.equal(config.version, version);
      assert.equal(config.locale, locale === 'cn' ? 'zh' : 'en');
      assert.ok(config.labels.version.includes(version));
      assert.ok(html.includes(`title="${config.labels.version}"`));
      if (version !== 'latest') assert.equal(html.includes('latest'), false);
    }
  });
}

for (const version of ['1.3', '1.0', 'unknown']) {
  test(`unconfigured ${version} keeps a local notice without a latest group`, () => {
    const result = render(version);
    assert.equal(result.status, 0, result.stderr || result.stdout);
    for (const { html, config } of Object.values(result.pages)) {
      assert.equal(config.sourceGroupId, '');
      assert.ok(config.labels.unavailable.includes(version));
      assert.ok(html.includes('hg-ask-ai-launcher'));
      assert.equal(html.includes('latest-en'), false);
    }
  });
}

test('enabled latest requires an index even when other versions are configured', () => {
  const { latest, ...historicalGroups } = groups;
  const result = render('latest', { sourceGroups: historicalGroups });
  assert.notEqual(result.status, 0);
  assert.match(result.stderr + result.stdout, /source_groups\.latest\.en and \.cn are required/);
});

for (const version of ['latest', '1.7']) {
  for (const missingLocale of ['en', 'cn']) {
    test(`configured ${version} requires its ${missingLocale} group`, () => {
      const result = render(version, { sourceGroups: {
        ...groups, [version]: { ...groups[version], [missingLocale]: '' },
      } });
      assert.notEqual(result.status, 0);
      assert.ok((result.stderr + result.stdout).includes(`source_groups.${version}.en and .cn are required`));
    });
  }
}

for (const sourceGroups of ['invalid', '', ['latest-en'], [], false, null]) {
  test(`enabled AI rejects malformed source_groups: ${JSON.stringify(sourceGroups)}`, () => {
    const result = render('1.7', { sourceGroups });
    assert.notEqual(result.status, 0);
    assert.match(result.stderr + result.stdout, /source_groups must be a map/);
  });
}

for (const version of ['latest', '1.7']) {
  test(`disabled AI stays absent on ${version} even with incomplete groups`, () => {
    const result = render(version, { enabled: false, sourceGroups: { '1.7': { en: '' } } });
    assert.equal(result.status, 0, result.stderr || result.stdout);
    for (const { html, config } of Object.values(result.pages)) {
      assert.equal(config, null);
      assert.equal(/kapa|hg-ai-|hg-ask-ai/.test(html), false);
    }
  });
}

// The same partial inside the real site configuration and theme, with native
// Hugo versions: every version and language root must render its own groups.
const { ai, aiRequest } = require('./site-ai.cjs');
const SITE_GROUPS = ai.source_groups;
const NATIVE_VERSIONS = ['latest', '1.7', '1.5', '1.3', '1.0'];

// Builds tiny Docs roots for every native version; `omitNav` leaves one
// archived version without its staged navigation data.
function buildNative(check, { omitNav = '' } = {}) {
  const directory = fs.mkdtempSync(path.join(os.tmpdir(), 'hg-ai-native-versions-'));
  const write = (file, value) => {
    const target = path.join(directory, file);
    fs.mkdirSync(path.dirname(target), { recursive: true });
    fs.writeFileSync(target, value);
  };
  try {
    const mounts = [];
    for (const version of NATIVE_VERSIONS) {
      for (const locale of ['en', 'cn']) {
        write(`content/${version}/${locale}/docs/_index.md`, `---\ntitle: Docs ${version} ${locale}\n---\n\nFixture.\n`);
        mounts.push({ source: path.join(directory, 'content', version, locale), target: 'content',
          sites: { matrix: { languages: [locale], versions: [version] } } });
      }
      if (version !== 'latest' && version !== omitNav) {
        write(`nav/${version}.json`, JSON.stringify({ schemaVersion: 1, groups: [] }));
      }
    }
    for (const component of ['assets', 'data', 'i18n', 'layouts', 'static']) {
      mounts.push({ source: component, target: component });
    }
    mounts.push({ source: path.join(directory, 'nav'), target: 'data/docs_nav_versions' });
    write('fixture.json', JSON.stringify({
      enableGitInfo: false,
      versions: Object.fromEntries(NATIVE_VERSIONS.map((version, index) => [version, { weight: index + 1 }])),
      module: { mounts },
    }));
    const result = spawnSync(process.env.HUGO_BIN || 'hugo', [
      '--config', `hugo.yaml,${path.join(directory, 'fixture.json')}`,
      '--destination', path.join(directory, 'public'),
    ], {
      cwd: root, encoding: 'utf8', timeout: 120_000,
      env: { ...process.env, HUGO_CACHEDIR: path.join(directory, '.hugo-cache') },
    });
    check(result, route => fs.readFileSync(path.join(directory, 'public', route), 'utf8'));
  } finally {
    fs.rmSync(directory, { recursive: true, force: true });
  }
}

test('the AI request guard covers the adapter and every allowed CSP host', () => {
  const csp = fs.readFileSync(path.join(root, '.htaccess'), 'utf8').match(/^SetEnv CSP_PROJECT_DOMAINS "(.*)"$/m)[1];
  for (const origin of csp.split(/\s+/)) {
    assert.match(origin.replace('*.', 'assets.') + '/resource', aiRequest);
  }
  assert.doesNotMatch('https://hugegraph.apache.org/js/kapa-adapter.js', aiRequest);
});

test('native versions respect the candidate AI mode and exact source groups', () => {
  buildNative((result, read) => {
    assert.equal(result.status, 0, result.stderr || result.stdout);
    for (const version of NATIVE_VERSIONS) {
      for (const locale of ['en', 'cn']) {
        const route = `${version === 'latest' ? '' : `${version}/`}${locale === 'cn' ? 'cn/' : ''}docs/index.html`;
        const html = read(route);
        const match = html.match(/id="?hg-ai-config"?>([\s\S]*?)<\/script>/);
        if (!ai.enabled) {
          assert.equal(match, null, route);
          assert.doesNotMatch(html, /data-hg-ask-ai|hg-ask-ai-launcher|kapa-adapter|data-hg-ai-consent/, route);
          continue;
        }
        assert.ok(match, route);
        const config = JSON.parse(match[1]);
        assert.equal(config.websiteId, ai.website_id, route);
        const group = SITE_GROUPS[version]?.[locale] || '';
        assert.deepEqual([config.version, config.locale, config.sourceGroupId], [version, locale === 'cn' ? 'zh' : 'en', group], route);
        const unavailable = locale === 'cn'
          ? `${version} 版本尚未建立 AI 文档索引，请先使用本地搜索。`
          : `Ask AI has no documentation index for ${version} yet. Please use local search.`;
        assert.equal(config.labels.unavailable, unavailable, route);
        if (!group) assert.equal(config.labels.version, unavailable, route);
        for (const [other, groups] of Object.entries(SITE_GROUPS)) {
          for (const id of Object.values(groups)) {
            if (id !== group) assert.equal(html.includes(id), false, `${route} leaks ${other} group ${id}`);
          }
        }
      }
    }
  });
});

// shell/docs-nav-data.html: an archived version never borrows latest's tree.
test('an archived native version without staged navigation fails the build', () => {
  buildNative(result => {
    assert.notEqual(result.status, 0);
    assert.match(result.stderr + result.stdout,
      /docs navigation: archived version "1\.3" has no data\/docs_nav_versions\/1\.3\.json/);
  }, { omitNav: '1.3' });
});
