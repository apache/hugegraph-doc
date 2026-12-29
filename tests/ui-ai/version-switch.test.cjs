const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const test = require('node:test');

const shell = require('../../assets/js/hugegraph-shell.js');
const versionOptions = fs.readFileSync(
  path.resolve(__dirname, '../../layouts/_partials/version-options.html'),
  'utf8',
);

function classList() {
  const values = new Set();
  return {
    add(value) { values.add(value); },
    contains(value) { return values.has(value); },
  };
}

test('equivalent targets preserve the current query and hash', () => {
  assert.equal(
    shell.versionTarget(
      {
        url: '/1.7/docs/quickstart/',
        equivalent: true,
        fallback: false,
      },
      {
        href: 'https://hugegraph.apache.org/docs/quickstart/?q=server#install',
        search: '?q=server',
        hash: '#install',
      },
    ),
    'https://hugegraph.apache.org/1.7/docs/quickstart/?q=server#install',
  );
});

test('fallback targets discard the previous query and hash', () => {
  assert.equal(
    shell.versionTarget(
      {
        url: '/1.0/cn/docs/#hg-version-fallback',
        equivalent: false,
        fallback: true,
      },
      {
        href: 'https://hugegraph.apache.org/cn/docs/new-page/?q=server#install',
        search: '?q=server',
        hash: '#install',
      },
    ),
    'https://hugegraph.apache.org/1.0/cn/docs/#hg-version-fallback',
  );
});

test('unmounted archives keep their absolute published target', () => {
  const location = {
    href: 'http://localhost:1313/cn/docs/quickstart/?q=server#install',
    search: '?q=server',
    hash: '#install',
  };
  // Production keeps /versions/<id>/ for archives the build does not mount.
  assert.equal(
    shell.versionTarget(
      { url: 'https://hugegraph.apache.org/versions/1.7/cn/docs/quickstart/', equivalent: true, fallback: false },
      location,
    ),
    'https://hugegraph.apache.org/versions/1.7/cn/docs/quickstart/?q=server#install',
  );
  assert.equal(
    shell.versionTarget(
      { url: 'https://hugegraph.apache.org/versions/1.0/cn/docs/#hg-version-fallback', equivalent: false, fallback: true },
      location,
    ),
    'https://hugegraph.apache.org/versions/1.0/cn/docs/#hg-version-fallback',
  );
  // A staging historical origin serves the native /<id>/ root instead.
  assert.equal(
    shell.versionTarget(
      { url: 'https://hugegraph-oink.staged.apache.org/1.5/cn/docs/quickstart/', equivalent: true, fallback: false },
      location,
    ),
    'https://hugegraph-oink.staged.apache.org/1.5/cn/docs/quickstart/?q=server#install',
  );
});

test('version-doc-link follows the configured version entries for unmounted releases', () => {
  const shortcode = fs.readFileSync(
    path.resolve(__dirname, '../../layouts/_shortcodes/version-doc-link.html'),
    'utf8',
  );
  // Mounted releases resolve the native page; others use params.versions,
  // which versioning.py derives from versions.json and the historical origin.
  assert.match(shortcode, /range hugo\.Sites/);
  assert.match(shortcode, /range \.Page\.Site\.Params\.versions/);
  assert.match(shortcode, /errorf "version-doc-link: %s is neither rendered nor listed/);
  // Only a direct hugo build without generated entries uses the production default.
  assert.match(
    shortcode,
    /if and \(not \$href\) \(not \.Page\.Site\.Params\.versions\) -\}\}\s*\{\{- \$href = printf "https:\/\/hugegraph\.apache\.org\/versions\/%s%s\/%s"/,
  );
  assert.equal(shortcode.match(/https:\/\/hugegraph\.apache\.org\/versions\//g).length, 1);
});

test('version targets reject executable URL schemes', () => {
  assert.equal(
    shell.versionTarget(
      { url: 'javascript:alert(1)', equivalent: false, fallback: false },
      { href: 'https://hugegraph.apache.org/docs/', search: '', hash: '' },
    ),
    '',
  );
});

test('route lookup strips the native version and language root from the permalink', () => {
  assert.match(
    versionOptions,
    /\$siteRoot := strings\.TrimPrefix "\/" \$p\.Site\.Home\.RelPermalink/,
  );
  assert.match(
    versionOptions,
    /\$relative := strings\.TrimPrefix \$siteRoot \(strings\.TrimPrefix "\/" \$p\.RelPermalink\)/,
  );
  // Native peers come first; the reviewed route map only fills Docs gaps.
  assert.match(versionOptions, /partialCached "content\/version-targets\.html"/);
  assert.match(versionOptions, /#hg-version-fallback/);
  // version-manifest.test.cjs verifies real mounted fallback and peer URLs.
});

test('palette executor and all anchors use the same target semantics', () => {
  const assigned = [];
  const executor = {};
  const anchors = [
    {
      dataset: {
        hgVersionEquivalent: 'true',
        hgVersionFallback: 'false',
      },
      attrs: {
        href: '/1.7/docs/quickstart/',
      },
      getAttribute(name) { return this.attrs[name]; },
      setAttribute(name, value) { this.attrs[name] = value; },
    },
    {
      dataset: {
        hgVersionEquivalent: 'false',
        hgVersionFallback: 'true',
      },
      attrs: {
        href: '/1.0/docs/#hg-version-fallback',
      },
      getAttribute(name) { return this.attrs[name]; },
      setAttribute(name, value) { this.attrs[name] = value; },
    },
  ];
  const documentObject = {
    querySelectorAll(selector) {
      assert.equal(selector, 'a[data-hg-version-id]');
      return anchors;
    },
  };
  const location = {
    href: 'https://hugegraph.apache.org/docs/quickstart/?q=server#install',
    search: '?q=server',
    hash: '#install',
    assign(value) { assigned.push(value); },
  };
  const windowObject = {
    location,
    OinkActions: {
      registerExecutor(id, callback) { executor[id] = callback; },
    },
  };

  shell.initVersionSwitching(windowObject, documentObject);

  assert.equal(
    anchors[0].attrs.href,
    'https://hugegraph.apache.org/1.7/docs/quickstart/?q=server#install',
  );
  assert.equal(
    anchors[1].attrs.href,
    'https://hugegraph.apache.org/1.0/docs/#hg-version-fallback',
  );
  executor.switch_version({
    value: {
      url: '/1.7/docs/quickstart/',
      equivalent: true,
      fallback: false,
    },
  });
  assert.deepEqual(assigned, [anchors[0].attrs.href]);
});

test('fallback notice is localized, visible, and consumed exactly once', () => {
  const appended = [];
  const replacements = [];
  const location = {
    href: 'https://hugegraph.apache.org/cn/docs/#hg-version-fallback',
    pathname: '/cn/docs/',
    search: '',
    hash: '#hg-version-fallback',
  };
  const documentObject = {
    body: { prepend(node) { appended.push(node); } },
    createElement(name) {
      return {
        name,
        classList: classList(),
        attrs: {},
        dataset: {},
        setAttribute(key, value) { this.attrs[key] = value; },
        textContent: '',
      };
    },
  };
  const windowObject = {
    location,
    history: {
      state: { page: 1 },
      replaceState(state, title, url) {
        replacements.push([state, title, url]);
        location.hash = '';
      },
    },
  };
  const config = {
    docsRoot: '/cn/docs/',
    versionFallbackMessage:
      '目标版本没有此页面，已转到该版本的文档首页。',
  };

  shell.consumeVersionFallback(windowObject, documentObject, config);
  shell.consumeVersionFallback(windowObject, documentObject, config);

  assert.deepEqual(replacements, [[{ page: 1 }, '', '/cn/docs/']]);
  assert.equal(appended.length, 1);
  assert.equal(appended[0].attrs.role, 'status');
  assert.equal(appended[0].attrs['aria-live'], 'polite');
  assert.equal(appended[0].attrs['aria-atomic'], 'true');
  assert.equal(appended[0].dataset.hgVersionFallbackNotice, '');
  assert.equal(appended[0].textContent, config.versionFallbackMessage);
  assert.equal(appended[0].classList.contains('hg-version-fallback'), true);
});
