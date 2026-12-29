const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { spawnSync } = require('node:child_process');
const test = require('node:test');

const root = path.resolve(__dirname, '../..');

// Builds the real site configuration with fixture content, so the local tabs
// override and content/tabs-group-ranks.html run against OINK's own tab,
// ordinal, Print and Markdown templates.
function build() {
  const destination = fs.mkdtempSync(path.join(os.tmpdir(), 'hg-tabs-ranks-'));
  const result = spawnSync(process.env.HUGO_BIN || 'hugo', [
    '--config', 'hugo.yaml,tests/ui-ai/fixtures/tabs.yaml',
    '--destination', destination, '--quiet',
  ], {
    cwd: root,
    encoding: 'utf8',
    env: { ...process.env, HUGO_CACHEDIR: path.join(destination, '.hugo-cache') },
  });
  const read = file => fs.readFileSync(path.join(destination, file), 'utf8');
  return { result, destination, read };
}

// [container id suffix, panel ids] in document order; Print prefixes each id
// with its page namespace, which is stripped here.
function groups(html) {
  const found = [];
  for (const match of html.matchAll(/class="td-tabs td-tabs--shortcode" id="(?:pg-[0-9a-f]+--)?([^"]+)"|class="td-tabs__panel" id="(?:pg-[0-9a-f]+--)?([^"]+)"/g)) {
    if (match[1]) found.push([match[1].replace(/^td-tabs-[0-9a-f]{8}-/, ''), []]);
    else found.at(-1)[1].push(match[2]);
  }
  return found;
}

// Ordinals count every shortcode Hugo executes: the kbd before the first
// group, plus those inside the fenced code block and the HTML comment.
const docsGroups = [
  ['1', ['lang-java', 'lang-go']],
  ['4', ['other-one']],
  ['5', ['lang-2-java']],
  ['5-0-0', ['lang-3-java']],
  ['6', ['td-tabs-PAGE-6-tab1']],
  ['7-0', ['lang-4-java']],
  // label="Choose group=foo here" group="lang": the real group is lang, and
  // the tab's value=zzz inside its label is not its value.
  ['8', ['lang-5-java']],
  ['9', ['lang-6-java']],
  ['10', ['lang-7-java']],
];

test('tab group ranks follow the source in HTML, Print, Book Print and Markdown', () => {
  const { result, destination, read } = build();
  try {
    assert.equal(result.status, 0, result.stderr || result.stdout);
    const html = read('docs/tabs-ranks/index.html');
    const page = html.match(/id="td-tabs-([0-9a-f]{8})-1"/)[1];
    const expected = docsGroups.map(([ordinal, panels]) =>
      [ordinal, panels.map(id => id.replace('PAGE', page))]);
    assert.deepEqual(groups(html), expected);
    // Each tab button points at its own panel id.
    for (const [, panels] of expected) {
      for (const id of panels) assert.ok(html.includes(`id="${id}-tab" aria-controls="${id}"`), id);
    }
    assert.deepEqual(groups(read('_print/docs/tabs-ranks/index.html')), expected);

    // Book Print renders the book root and its chapter as separate pages.
    assert.deepEqual(groups(read('_print/manual/index.html')), [
      ['0', ['lang-java']], ['1', ['lang-2-java']], ['0', ['lang-java']],
    ]);
    assert.deepEqual(groups(read('manual/index.html')), [['0', ['lang-java']], ['1', ['lang-2-java']]]);

    const markdown = read('docs/tabs-ranks/index.md');
    for (const text of ['**Java**', '**Go**', 'first java', 'nested java', 'stepped java', 'ungrouped', 'quoted java',
      'quoted delimiter', 'raw delimiter']) {
      assert.ok(markdown.includes(text), text);
    }
    assert.doesNotMatch(markdown, /td-tabs|lang-2-java/);
  } finally {
    fs.rmSync(destination, { recursive: true, force: true });
  }
});
