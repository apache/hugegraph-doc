const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { spawnSync } = require('node:child_process');
const test = require('node:test');

const root = path.resolve(__dirname, '../..');

function attributes(tag) {
  return Object.fromEntries(
    Array.from(
      tag.matchAll(/([:\w-]+)(?:=(?:"([^"]*)"|'([^']*)'|([^\s>]+)))?/g),
      (match) => [match[1], match[2] ?? match[3] ?? match[4] ?? ''],
    ),
  );
}

function pageContract(site, relative) {
  const html = fs.readFileSync(path.join(site, relative), 'utf8');
  const manifestMatch = html.match(
    /<script[^>]*id=td-action-manifest[^>]*>(.*?)<\/script>/,
  );
  assert.ok(manifestMatch, `action manifest missing from ${relative}`);
  const manifest = JSON.parse(manifestMatch[1]);
  const action = manifest.actions.find(({ id }) => id === 'switch_version');
  const anchors = Array.from(
    html.matchAll(/<a\b[^>]*data-hg-version-id[^>]*>/g),
    (match) => attributes(match[0]),
  );
  return { action, anchors };
}

function nativeOptions(anchors) {
  return new Map(
    anchors.slice(0, 5).map((anchor) => [
      anchor['data-hg-version-id'],
      anchor,
    ]),
  );
}

test('wrapper output keeps Palette choices and native version links identical', () => {
  const fixture = fs.mkdtempSync(path.join(os.tmpdir(), 'hg-version-data-'));
  const fixtureData = path.join(fixture, 'data');
  fs.cpSync(path.join(root, 'data'), fixtureData, { recursive: true });
  const routesPath = path.join(fixtureData, 'version_routes.json');
  const routes = JSON.parse(fs.readFileSync(routesPath, 'utf8'));
  routes.equivalents = [
    ['cn:introduction', 'cn:introduction/readme'],
    ['en:introduction', 'en:introduction/readme'],
  ];
  fs.writeFileSync(routesPath, `${JSON.stringify(routes)}\n`);
  const stages = fs.mkdtempSync(path.join(os.tmpdir(), 'hg-version-stages-'));
  try {
    // Latest-only is the wrapper default; --versions renders 1.7 natively
    // beside latest at /1.7/ in the same Hugo process.
    for (const [args, versions, mount] of [
      [[], ['latest'], ''],
      [['--versions', '1.7', '--baseURL', 'https://example.org/project/'], ['latest', '1.7'], 'project/'],
    ]) {
      const site = fs.mkdtempSync(path.join(os.tmpdir(), 'hg-version-manifest-'));
      try {
        const build = spawnSync(
          path.join(root, 'scripts/hugo.sh'),
          ['build', ...args, '--destination', site],
          {
            cwd: root,
            encoding: 'utf8',
            timeout: 300_000,
            env: {
              ...process.env,
              HG_DOC_HISTORICAL_ORIGIN: undefined,
              HG_DOC_SITE_ORIGIN: undefined,
              HG_DOC_STAGE_DIR: stages,
              HUGO_DATADIR: fixtureData,
            },
          },
        );
        assert.equal(build.status, 0, build.stderr);
        // A custom destination must have the same latest-only sitemap set
        // as a publication build, even when native archives are mounted.
        const sitemaps = fs.readdirSync(site, { recursive: true })
          .filter(file => path.basename(file) === 'sitemap.xml')
          .map(file => file.split(path.sep).join('/')).sort();
        assert.deepEqual(sitemaps, ['cn/sitemap.xml', 'en/sitemap.xml', 'sitemap.xml']);
        if (mount) {
          for (const locale of ['', 'cn/']) {
            const rootPath = `/${mount}${locale}`;
            for (const [file, route] of [
              ['index.html', 'docs/quickstart/'],
              ['index.md', 'docs/quickstart/'],
              ['community/index.html', 'docs/contribution-guidelines/committer-guidelines/'],
              ['community/index.md', 'docs/contribution-guidelines/committer-guidelines/'],
              ['docs/download/download/index.html', 'docs/changelog/hugegraph-1.7.0-release-notes/'],
            ]) {
              const text = fs.readFileSync(path.join(site, locale, file), 'utf8');
              assert.ok(text.includes(rootPath + route), `${locale}${file} lost the deployment prefix`);
            }
          }
          const { action, anchors } = pageContract(site, 'cn/docs/changelog/hugegraph-1.8.0-release-notes/index.html');
          const fallback = action.options.find(option => option.id === '1.7');
          assert.equal(fallback.fallback, true);
          assert.equal(fallback.equivalent, false);
          assert.equal(fallback.url, '/project/1.7/cn/docs/#hg-version-fallback');
          assert.equal(nativeOptions(anchors).get('1.7').href, fallback.url);
        }
        for (const version of versions) {
          const prefix = version === 'latest' ? '' : `${version}/`;
          for (const relative of [
            `${prefix}docs/guides/security/index.html`,
            `${prefix}cn/docs/guides/security/index.html`,
          ]) {
            const { action, anchors } = pageContract(site, relative);
            assert.ok(action);
            assert.deepEqual(
              action.options.map(({ id }) => id),
              ['latest', '1.7', '1.5', '1.3', '1.0'],
            );
            assert.equal(
              action.options.find(({ id }) => id === version).active,
              true,
            );
            const native = nativeOptions(anchors);
            for (const option of action.options) {
              assert.deepEqual(Object.keys(option).sort(), [
                'active',
                'available',
                'disabledReason',
                'equivalent',
                'fallback',
                'id',
                'title',
                'url',
              ]);
              const anchor = native.get(option.id);
              assert.ok(
                anchor,
                `native ${option.id} option missing from ${relative}`,
              );
              assert.equal(option.url, anchor.href);
              assert.equal(
                option.equivalent,
                anchor['data-hg-version-equivalent'] === 'true',
              );
              assert.equal(
                option.fallback,
                anchor['data-hg-version-fallback'] === 'true',
              );
            }
          }

          for (const locale of ['', 'cn/']) {
            const relative = `${prefix}${locale}docs/introduction/index.html`;
            const { action, anchors } = pageContract(site, relative);
            const native = nativeOptions(anchors);
            const direct = action.options.find(({ id }) => id === version);
            assert.equal(direct.equivalent, true);
            assert.equal(direct.fallback, false);
            assert.match(
              direct.url,
              new RegExp(
                `^(?:https://hugegraph\\.apache\\.org)?/${mount}${prefix.replace('.', '\\.')}` +
                  `${locale}docs/introduction/$`,
              ),
            );
            // hugo.sh defaults the historical origin to production, which
            // keeps the published /versions/<id>/ form of unmounted archives.
            const renamed = action.options.find(({ id }) => id === '1.5');
            assert.equal(renamed.equivalent, true);
            assert.equal(renamed.fallback, false);
            assert.equal(
              renamed.url,
              `https://hugegraph.apache.org/versions/1.5/${locale}docs/introduction/readme/`,
            );
            const archived = action.options.find(({ id }) => id === '1.7');
            assert.equal(
              archived.url,
              versions.includes('1.7')
                ? `/${mount}1.7/${locale}docs/introduction/`
                : `https://hugegraph.apache.org/versions/1.7/${locale}docs/introduction/`,
            );
            for (const option of action.options) {
              const anchor = native.get(option.id);
              assert.equal(option.url, anchor.href);
              assert.equal(
                option.equivalent,
                anchor['data-hg-version-equivalent'] === 'true',
              );
              assert.equal(
                option.fallback,
                anchor['data-hg-version-fallback'] === 'true',
              );
            }
          }
        }
      } finally {
        fs.rmSync(site, { recursive: true });
      }
    }
  } finally {
    fs.rmSync(fixture, { recursive: true });
    fs.rmSync(stages, { recursive: true, force: true });
  }
});
