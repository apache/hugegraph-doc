// Read the candidate's source independently of the rendered hook. The same
// test suite must exercise production, a separate staging project and rollback.
const assert = require('node:assert/strict');
const { execFileSync } = require('node:child_process');
const path = require('node:path');

const config = JSON.parse(execFileSync(process.env.HUGO_BIN || 'hugo', [
  // Without --printZero Hugo omits an explicit enabled: false.
  'config', '--environment', 'production', '--config', 'hugo.yaml', '--format', 'json', '--printZero', '--quiet',
], { cwd: path.resolve(__dirname, '../..'), encoding: 'utf8' }));
const ai = config.params.ai_search;
assert.equal(typeof ai.enabled, 'boolean', 'params.ai_search.enabled must be explicit');
if (ai.enabled) {
  assert.equal(ai.provider, 'kapa');
  assert.ok(ai.website_id.trim(), 'Kapa website ID is required');
  assert.ok(ai.source_groups.latest, 'Kapa latest source groups are required');
  for (const [version, groups] of Object.entries(ai.source_groups)) {
    for (const locale of ['en', 'cn']) {
      assert.ok(groups[locale]?.trim(), 'Missing Kapa source group for ' + version + '.' + locale);
    }
  }
}

// Include the proxy from the published CSP, including in frame requests.
const aiRequest = /^https?:\/\/(?:(?:[\w-]+\.)*(?:kapa\.ai|hcaptcha\.com)|kapa-widget-proxy-[\w.-]+\.run\.app)(?::\d+)?\//i;
module.exports = { ai, aiRequest };
