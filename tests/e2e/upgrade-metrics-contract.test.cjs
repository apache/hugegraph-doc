// Licensed to the Apache Software Foundation (ASF) under one or more
// contributor license agreements. See the NOTICE file distributed with
// this work for additional information regarding copyright ownership.
// The ASF licenses this file to You under the Apache License, Version 2.0.

const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { spawnSync } = require('node:child_process');
const test = require('node:test');

function listMetrics(enabled, indexes, check) {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'oink-metrics-discovery-'));
  try {
    for (const [locale, content] of Object.entries(indexes)) {
      fs.writeFileSync(path.join(root, `offline-search-index.${locale}.fixture.json`), content);
    }
    const output = path.join(root, 'measurements');
    const env = { ...process.env, SITE_ROOT: root };
    if (enabled) env.UPGRADE_METRICS_DIR = output;
    else delete env.UPGRADE_METRICS_DIR;
    const result = spawnSync(process.execPath, [
      path.join(__dirname, 'node_modules/@playwright/test/cli.js'),
      'test', 'upgrade-metrics.spec.js', '--list', '--reporter=line',
    ], { cwd: __dirname, env, encoding: 'utf8', timeout: 20_000 });
    assert.ifError(result.error);
    check(result, result.stdout + result.stderr);
    assert.equal(fs.existsSync(output), false, 'listing must not generate performance evidence');
  } finally {
    fs.rmSync(root, { recursive: true, force: true });
  }
}

test('disabled upgrade metrics can be discovered without artifact indexes', () => {
  listMetrics(false, {}, (result, log) => {
    assert.equal(result.status, 0, log);
    assert.match(log, /Total: 20 tests in 1 file/);
  });
});

test('enabled upgrade metrics reject missing or malformed indexes during discovery', () => {
  for (const [indexes, error] of [
    [{}, /Missing en search index for upgrade measurements/],
    [{ en: '[]' }, /Missing cn search index for upgrade measurements/],
    [{ en: '{broken', cn: '[]' }, /SyntaxError/],
  ]) {
    listMetrics(true, indexes, (result, log) => {
      assert.notEqual(result.status, 0, log);
      assert.match(log, error);
    });
  }
});

test('enabled upgrade metrics discover all samples with valid indexes', () => {
  listMetrics(true, { en: '[]', cn: '[]' }, (result, log) => {
    assert.equal(result.status, 0, log);
    assert.match(log, /Total: 20 tests in 1 file/);
  });
});
