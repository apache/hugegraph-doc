const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");

const workflow = fs.readFileSync(
  path.resolve(__dirname, "../../.github/workflows/hugo.yml"),
  "utf8"
);

const browsers = fs.readFileSync(path.resolve(__dirname, "../../scripts/browser_contracts.sh"), "utf8");

test("only publish receives write permission", () => {
  const jobsStart = workflow.indexOf("\njobs:\n");
  const jobsSource = jobsStart < 0 ? "" : workflow.slice(jobsStart + 7);
  const jobs = [
    ...jobsSource.matchAll(
      /^  ([A-Za-z0-9_-]+):\s*\n((?:(?!^  [A-Za-z0-9_-]+:)[\s\S])*)/gm
    )
  ];
  const permissions = jobs.flatMap(([, job, body]) => {
    const inline = body.match(/^    permissions:\s*\{([^}]*)\}/m);
    const block = body.match(
      /^    permissions:\s*\n((?:^      [^\n]+\n?)+)/m
    );
    return [...(inline?.[1] ?? block?.[1] ?? "").matchAll(
      /\b([A-Za-z0-9_-]+):\s*(read|write)\b/g
    )].map(([, scope, level]) => ({ job, scope, level }));
  });
  assert.ok(jobs.length > 0);
  assert.ok(permissions.length > 0);
  assert.equal(
    permissions.filter((permission) => permission.level === "write").length,
    1
  );
  assert.deepEqual(
    permissions.filter((permission) => permission.level === "write"),
    [{ job: "publish", scope: "contents", level: "write" }]
  );
  assert.doesNotMatch(workflow, /write-all/);
});

test("build consumers check out the immutable prepared source SHA", () => {
  assert.match(workflow, /echo "source_sha=\$latest_sha"/);
  const refs = [...workflow.matchAll(/^\s+ref: \$\{\{([^}]+)\}\}/gm)].map((match) => match[1]);
  assert.equal(refs.length, 3);
  assert.doesNotMatch(refs[0], /candidate_branch/);
  assert.equal(refs.slice(1).filter((ref) => ref.includes("needs.prepare.outputs.source_sha")).length, 2);
  assert.doesNotMatch(workflow, /test \"\$GITHUB_REF\" = \"refs\/heads\/\$candidate\"/);
  assert.match(workflow, /test \"\$GITHUB_REF\" = \"refs\/heads\/master\"/);
});

test("trusted workflow bounds the candidate module graph without pinning its version", () => {
  const step = stepBody("Verify pinned OINK module");
  assert.match(step, /go list -m -f '\{\{ \.Path \}\}'.*github\.com\/apache\/hugegraph-doc/);
  assert.match(step, /go list -m all \| wc -l.*-eq 2/);
  assert.match(step, /test -z .*\.Replace.*github\.com\/pgsty\/oink/);
  assert.doesNotMatch(step, /github\.com\/pgsty\/oink@v/);
  assert.match(stepBody("Validate source and version tooling"), /python3 scripts\/update_oink\.py --check-baseline/);
  assert.doesNotMatch(stepBody("Validate source and version tooling"), /\n        if:/);
  assert.equal((workflow.match(/update_oink\.py --check-baseline/g) ?? []).length, 1);
});

test("dependency artifacts keep stable names across selective reruns", () => {
  assert.match(workflow, /name: resolved-versions-\$\{\{ github\.run_id \}\}/);
  assert.match(workflow, /name: hugegraph-site-\$\{\{ needs\.prepare\.outputs\.artifact_prefix \|\| 'production' \}\}-\$\{\{ github\.run_id \}\}/);
  assert.doesNotMatch(workflow, /-versions-\$\{\{ matrix\.group\.id \}\}/);
  assert.doesNotMatch(workflow, /name: (?:resolved-versions|hugegraph-site-[^\n]+)-\$\{\{ github\.run_id \}\}-\$\{\{ github\.run_attempt \}\}/);
  assert.equal((workflow.match(/\n\s+overwrite: true/g) ?? []).length, 2);
});

function jobBody(name) {
  const body = workflow.match(new RegExp(`^  ${name}:\\n([\\s\\S]*?)(?=^  [a-z_]+:|$(?![\\s\\S]))`, "m"));
  assert.ok(body, `missing job ${name}`);
  return body[1];
}

test("paired upgrade evidence is conditional, advisory and isolated from publication", () => {
  const visual = jobBody("visual");
  assert.match(visual, /continue-on-error: true/);
  assert.match(visual, /permissions: \{ contents: read \}/);
  assert.match(visual, /fetch-depth: 0/);
  assert.match(visual, /if: github\.event_name == 'pull_request'/);
  assert.match(visual, /--pr-base "\$PR_BASE_SHA" --plan/);
  assert.equal((visual.match(/if: steps\.upgrade-evidence\.outputs\.changed == 'true'/g) ?? []).length, 3);
  const paired = visual.split("      - name: Capture paired OINK evidence\n")[1].split("      - name:")[0];
  assert.match(paired, /if: \$\{\{ !cancelled\(\) && steps\.upgrade-evidence\.outputs\.changed == 'true' \}\}/);
  assert.match(visual, /capture_oink_evidence\.py.*--output "\$RUNNER_TEMP\/oink-evidence"/);
  assert.match(visual, /oink-evidence\/before-browser/);
  assert.match(visual, /oink-evidence\/after-browser/);
  assert.doesNotMatch(visual, /test:ci|--accept-reviewed|before-source/);
  assert.doesNotMatch(jobBody("publish"), /needs\.visual/);
});

test("all Hugo jobs share the pinned native Hugo compiler setup", () => {
  const action = fs.readFileSync(path.resolve(__dirname, "../../.github/actions/setup-site-tools/action.yml"), "utf8");
  assert.doesNotMatch(workflow, /HUGO_VERSION:|go-version-file:/);
  assert.match(workflow, /scripts\/site_toolchain\.py --ref "\$SOURCE_SHA" --github-output/);
  const build = jobBody("build");
  assert.doesNotMatch(jobBody("prepare"), /actions\/setup-(go|node)|Setup site tools/);
  assert.equal(build.split("uses: ./resolved/setup-site-tools\n").length - 1, 1);
  for (const tool of ["go", "hugo"]) {
    assert.ok(build.includes(tool + "-version: ${{ needs.prepare.outputs." + tool + "_version || steps.tools.outputs." + tool + "_version }}"));
  }
  assert.match(action, /uses: peaceiris\/actions-hugo@[a-f0-9]{40}/);
  assert.match(action, /extended: false/);
  assert.doesNotMatch(action, /dart-sass|npm|setup-node/);
  assert.doesNotMatch(workflow, /DART_SASS_VERSION|dart-sass-version|sass --version/);
});

test("manual candidate sources receive the trusted tool action via prepared artifacts", () => {
  const { spawnSync } = require("node:child_process");
  const os = require("node:os");
  const directory = fs.mkdtempSync(path.join(os.tmpdir(), "trusted-site-tools-"));
  try {
    const source = path.join(directory, ".github/actions/setup-site-tools");
    fs.mkdirSync(source, {recursive: true});
    const action = fs.readFileSync(path.resolve(__dirname, "../../.github/actions/setup-site-tools/action.yml"));
    fs.writeFileSync(path.join(source, "action.yml"), action);
    const helper = fs.readFileSync(path.resolve(__dirname, "../../scripts/hugo_build.py"));
    fs.mkdirSync(path.join(directory, "scripts"));
    fs.writeFileSync(path.join(directory, "scripts/hugo_build.py"), helper);
    fs.writeFileSync(path.join(directory, "scripts/browser_contracts.sh"), browsers);
    const result = spawnSync("bash", ["-e", "-c", stepScript("Package trusted compiler setup for candidate builds")], {
      cwd: directory, env: {...process.env, BASH_ENV: ""}
    });
    assert.equal(result.status, 0, result.stderr.toString());
    assert.deepEqual(fs.readFileSync(path.join(directory, "setup-site-tools/action.yml")), action);
    assert.deepEqual(fs.readFileSync(path.join(directory, "setup-site-tools/hugo_build.py")), helper);
    assert.equal(fs.readFileSync(path.join(directory, "setup-site-tools/browser_contracts.sh"), "utf8"), browsers);
    assert.match(stepBody("Upload resolved version manifest"), /path: \|[\s\S]*^            setup-site-tools\//m);
    // Consumers download the trusted bundle after checking out the candidate;
    // setup therefore works even when its source has no local action directory.
    for (const job of ["build"]) {
      const body = jobBody(job);
      assert.ok(body.indexOf("path: resolved") < body.indexOf("uses: ./resolved/setup-site-tools"));
      assert.doesNotMatch(body, /uses: \.\/\.github\/actions\/setup-site-tools/);
    }
  } finally {
    fs.rmSync(directory, {recursive: true, force: true});
  }
});

test("AI fixtures retain strict warning checks from the trusted artifact", () => {
  assert.match(browsers, /python3 "\$tools\/hugo_build\.py" hugo/);
  assert.match(browsers, /--printPathWarnings --printI18nWarnings --logLevel info/);
  assert.match(browsers, /build_fixture enabled 4174/);
  assert.match(browsers, /build_fixture disabled 4175/);
});

test("stage keys and the Hugo resource cache follow their own inputs", () => {
  for (const job of ["build"]) {
    const body = jobBody(job);
    assert.match(body, /scripts\/version_cache\.py plan/);
    assert.doesNotMatch(body, /--webp-version/);
    assert.match(body, /apt-get install --yes --no-install-recommends webp/);
    // WebP validates site inputs. Version staging does not use the encoder.
    assert.doesNotMatch(body, /--hugo-version|--go-version|--site-origin "\$SITE_ORIGIN" --historical-origin "\$HISTORICAL_ORIGIN" \\\n\s+--hugo/);
    assert.doesNotMatch(body, /--sass-version/);
  }
  const resourceCache = stepBody("Cache Hugo resources");
  assert.equal((resourceCache.match(/steps\.tools\.outputs\.hugo_version/g) ?? []).length, 2);
  assert.equal((resourceCache.match(/hashFiles\('resolved\/setup-site-tools\/action\.yml'\)/g) ?? []).length, 2);
  assert.doesNotMatch(resourceCache, /group/);
});

test("stage cache restores by prefix, saves only new complete keys and never serves manual candidates", () => {
  const prepare = jobBody("prepare");
  assert.doesNotMatch(prepare, /actions\/cache/);
  assert.match(jobBody("build"), /echo "prefix=\$\(jq -r \.cachePrefix cache-plan\.json\)"/);
  const restore = stepBody("Restore archived stage cache");
  assert.match(restore, /restore-keys: \$\{\{ runner\.os \}\}-\$\{\{ steps\.stage-plan\.outputs\.prefix \}\}/);
  assert.match(restore, /if: github\.event_name != 'workflow_dispatch'/);
  const save = stepBody("Save validated stage cache");
  assert.match(save, /if: github\.event_name != 'workflow_dispatch' && steps\.stage-cache\.outputs\.cache-hit != 'true'/);
  assert.match(save, /key: \$\{\{ runner\.os \}\}-\$\{\{ steps\.stage-plan\.outputs\.key \}\}/);
  const build = jobBody("build");
  assert.ok(build.indexOf("- name: Build and validate all selected versions") < build.indexOf("- name: Save validated stage cache"));
  assert.match(stepBody("Build and validate all selected versions"), /--expected-plan resolved\/cache-plan\.json/);
  assert.doesNotMatch(workflow, /history_hit|history-lookup|lookup-only|group_pattern/);
});

test("manual candidates skip shared caches and plan their own stage keys", () => {
  // Every cache step is skipped for workflow_dispatch; nothing else in the
  // build job reads or writes a GitHub cache.
  const cacheSteps = ["Cache Hugo resources", "Restore archived stage cache", "Save validated stage cache"];
  for (const name of cacheSteps) {
    assert.match(stepBody(name), /\n        if: github\.event_name != 'workflow_dispatch'(?: && |\n)/, name);
  }
  assert.equal((jobBody("build").match(/uses: actions\/cache(?:\/restore|\/save)?@/g) ?? []).length, cacheSteps.length);
  assert.match(jobBody("build"), /^      HUGO_CACHEDIR: \/tmp\/hugo-resources$/m);
  assert.match(stepBody("Cache Hugo resources"), /path: \$\{\{ env\.HUGO_CACHEDIR \}\}/);
  const build = stepBody("Build and validate all selected versions");
  assert.match(build, /EVENT_NAME: \$\{\{ github\.event_name \}\}/);
  assert.match(build, /if \[\[ "\$EVENT_NAME" != workflow_dispatch \]\]; then\n\s+expected=\(--expected-plan resolved\/cache-plan\.json\)/);
  // The single build always validates the combined site; only hugo.sh stages.
  assert.doesNotMatch(build, /--skip-validation|--stage-only/);
  // Prepare stays authoritative for every value other than stage keys.
  for (const output of ["source_sha", "python_version", "go_version", "hugo_version", "selection",
    "site_origin", "historical_origin", "publish_branch", "artifact_prefix"]) {
    assert.ok(workflow.includes(`needs.prepare.outputs.${output}`), output);
  }
  assert.match(jobBody("build"), /uses: \.\/resolved\/setup-site-tools/);
});

test("superseded runs can cancel reporting and the required gate", () => {
  assert.match(workflow, /group:.*format\('pr-\{0\}', github.event.pull_request.number\)/);
  assert.match(workflow, /cancel-in-progress: true/);
  assert.doesNotMatch(workflow, /if: always\(\)/);
  assert.match(jobBody("build"), /if: \$\{\{ !cancelled\(\) \}\}/);
});

test("the build job runs blocking browser tests on its local site", () => {
  const build = jobBody("build");
  assert.doesNotMatch(workflow, /^  e2e:/m);
  assert.doesNotMatch(workflow, /^  aggregate:/m);
  assert.match(build, /SITE_ROOT: \$\{\{ runner.temp \}\}\/public-site/);
  assert.match(build, /id: e2e/);
  assert.match(build, /run: bash resolved\/setup-site-tools\/browser_contracts.sh test:ci/);
  assert.match(browsers, /playwright install --with-deps chromium firefox webkit/);
  assert.ok(build.indexOf("- name: Upload publishable site") < build.indexOf("id: e2e"));
  assert.match(build, /^    name: deploy$/m);
  assert.match(build, /^    needs: prepare$/m);
  assert.doesNotMatch(workflow, /^  deploy:/m);
  assert.match(jobBody("publish"), /needs: \[prepare, build\]/);
  assert.match(jobBody("visual"), /needs: \[prepare, build, publish\]/);
});

test("browser gate fails early on compatibility errors and requires both suites", () => {
  const { spawnSync } = require("node:child_process");
  const script = 'npx() { :; }\npython3() { :; }\nnpm() { echo "$*"; test "$2" != "$FAIL_SUITE"; }\n' + browsers;
  for (const suite of ["test:ci", "test:chromium"]) {
    for (const failure of ["", "test:browsers", suite]) {
      const result = spawnSync("bash", ["-c", script, "browser_contracts.sh", suite], {
        cwd: path.resolve(__dirname, "../.."), encoding: "utf8",
        env: {...process.env, BASH_ENV: "", RUNNER_TEMP: "/tmp", PRODUCTION_ORIGIN: "https://example.org/", FAIL_SUITE: failure}
      });
      assert.equal(result.status === 0, failure === "", result.stderr);
      assert.deepEqual(result.stdout.trim().split("\n"), failure === "test:browsers"
        ? ["run test:browsers"] : ["run test:browsers", `run ${suite}`]);
    }
  }
});

test("manual builds reject failed, skipped and cancelled preparation", () => {
  const { spawnSync } = require("node:child_process");
  const build = jobBody("build");
  assert.match(build, /if: \$\{\{ !cancelled\(\) \}\}/);
  assert.match(build, /steps:\n      - name: Require trusted preparation for manual candidates/);
  assert.ok(build.indexOf('test "$PREPARE_RESULT" = success') < build.indexOf("- uses: actions/checkout@"));
  assert.match(build, /PREPARE_RESULT: \$\{\{ needs.prepare.result \}\}/);
  assert.match(jobBody("prepare"), /^    if: github\.event_name == 'workflow_dispatch'$/m);
  assert.match(stepBody("Require trusted preparation for manual candidates"), /if: github\.event_name == 'workflow_dispatch'/);
  assert.match(stepBody("Prepare automatic build in place"), /if: github\.event_name != 'workflow_dispatch'/);
  assert.match(build, /actions\/download-artifact@.*\n        if: github\.event_name == 'workflow_dispatch'/);
  const gate = stepScript("Require trusted preparation for manual candidates");
  const run = env => spawnSync("bash", ["--noprofile", "--norc", "-p", "-e", "-c", gate], {env: {...process.env, BASH_ENV: "", ...env}}).status;
  assert.equal(run({PREPARE_RESULT: "success"}), 0);
  for (const result of ["failure", "skipped", "cancelled", ""]) {
    assert.notEqual(run({PREPARE_RESULT: result}), 0, `PREPARE_RESULT=${result}`);
  }
});

test("all versions render in one native build and keep full validation", () => {
  const build = jobBody("build");
  assert.doesNotMatch(workflow, /strategy:|matrix\.|fromJSON\(needs\.prepare\.outputs\.groups\)/);
  assert.equal((workflow.match(/scripts\/build_versions\.py/g) ?? []).length, 1);
  assert.match(build, /--workers 2/);
  assert.match(build, /--stages "\$RUNNER_TEMP\/stages"/);
  assert.doesNotMatch(workflow, /versioning\.py (?:aggregate|build|validate)\b/);
  assert.doesNotMatch(workflow, /--version (?:latest|"\$version")/);
  assert.match(jobBody("publish"), /keep_files: false/);
});

test("cache outages cannot block an already validated site", () => {
  assert.match(stepBody("Save validated stage cache"), /continue-on-error: true/);
  assert.match(jobBody("build"), /id: stage-cache\n        continue-on-error: true/);
  assert.equal((jobBody("build").match(/continue-on-error:/g) ?? []).length, 2);
  assert.doesNotMatch(jobBody("prepare"), /continue-on-error:/);
  assert.doesNotMatch(stepBody("Run blocking browser contracts"), /continue-on-error:/);
});

test("fingerprints use the same resolved Python patch on all version runners", () => {
  assert.match(jobBody("prepare"), /python_version: \$\{\{ steps.python.outputs.python-version \}\}/);
  assert.match(jobBody("build"), /python-version: \$\{\{ needs.prepare.outputs.python_version \|\| '3.13' \}\}/);
});

function stepBody(name) {
  return workflow.split(`      - name: ${name}\n`)[1].split(/\n      - (?:name:|uses:)/)[0];
}

function realPython(env = process.env) {
  const { execFileSync } = require("node:child_process");
  const executable = execFileSync(env.PYTHON_BIN || "python3", ["-c", "import sys; print(sys.executable)"],
    {encoding: "utf8", env}).trim();
  assert.ok(path.isAbsolute(executable), executable);
  return executable;
}

test("the planner interpreter resolves to an absolute path for every PYTHON_BIN form", () => {
  const { execFileSync } = require("node:child_process");
  const absolute = execFileSync("python3", ["-c", "import sys; print(sys.executable)"], {encoding: "utf8"}).trim();
  const unset = {...process.env};
  delete unset.PYTHON_BIN;
  for (const env of [unset, {...process.env, PYTHON_BIN: "python3"}, {...process.env, PYTHON_BIN: absolute}]) {
    const resolved = realPython(env);
    assert.equal(fs.realpathSync(resolved), fs.realpathSync(absolute), env.PYTHON_BIN || "unset");
  }
});

function stepScript(name) {
  return stepBody(name).split("        run: |\n")[1].split("\n")
    .filter(line => line.startsWith("          ")).map(line => line.slice(10)).join("\n");
}

test("every event builds through one command and only staging adds ASF flags", () => {
  const { spawnSync } = require("node:child_process");
  const os = require("node:os");
  const directory = fs.mkdtempSync(path.join(os.tmpdir(), "single-build-"));
  const name = "Build and validate all selected versions";
  assert.doesNotMatch(stepBody(name), /\n        if:/);
  try {
    fs.writeFileSync(path.join(directory, "python3"), '#!/bin/sh\nprintf "%s\\n" "$@" >> "$RUNNER_TEMP/python.log"\nprintf -- "--\\n" >> "$RUNNER_TEMP/python.log"\n', {mode: 0o755});
    for (const [prefix, event] of [["staging", "workflow_dispatch"], ["production", "workflow_dispatch"],
      ["production", "push"], ["production", "pull_request"]]) {
      fs.rmSync(path.join(directory, "python.log"), {force: true});
      const result = spawnSync("bash", ["--noprofile", "--norc", "-p", "-e", "-o", "pipefail", "-c", stepScript(name)], {cwd: directory,
        env: {...process.env, BASH_ENV: "", PATH: `${directory}:${process.env.PATH}`, PREFIX: prefix, EVENT_NAME: event,
          RUNNER_TEMP: directory, SITE_ORIGIN: "https://staging.example/", HISTORICAL_ORIGIN: "https://history.example/"}});
      assert.equal(result.status, 0, result.stderr.toString());
      const calls = fs.readFileSync(path.join(directory, "python.log"), "utf8").trim().split("\n--\n")
        .map(call => call.replace(/\n--$/, "").split("\n"));
      assert.equal(calls.length, 2);
      assert.deepEqual(calls[0].slice(0, 2), ["scripts/version_cache.py", "plan"]);
      assert.ok(!calls[0].includes("--webp-version"));
      // Trusted events must reproduce the prepared keys; manual candidates
      // plan their own because they never touch the shared stage cache.
      const expected = calls[0].indexOf("--expected-plan");
      if (event === "workflow_dispatch") {
        assert.equal(expected, -1, event);
        assert.ok(!calls[0].includes(""), "empty argument passed for the omitted plan");
      } else {
        assert.deepEqual(calls[0].slice(expected, expected + 2), ["--expected-plan", "resolved/cache-plan.json"], event);
      }
      assert.ok(!calls[1].includes("--skip-validation") && !calls[1].includes("--stage-only"));
      const build = calls[1];
      assert.equal(build[0], "scripts/build_versions.py");
      assert.deepEqual(build.slice(build.indexOf("--output"), build.indexOf("--output") + 2), ["--output", `${directory}/public-site`]);
      assert.equal(build.includes("--asf-profile"), prefix === "staging");
      if (prefix === "staging") {
        assert.deepEqual(build.slice(-4), ["--asf-profile", "oink", "--asf-whoami", "asf-staging-oink"]);
      }
    }
  } finally {
    fs.rmSync(directory, {recursive: true, force: true});
  }
});

test("manual candidates with changed stage inputs build while trusted events reject drift", () => {
  const { spawnSync } = require("node:child_process");
  const os = require("node:os");
  const repository = path.resolve(__dirname, "../..");
  const directory = fs.mkdtempSync(path.join(os.tmpdir(), "candidate-stage-plan-"));
  // Resolve the real interpreter before the recording wrapper named python3
  // shadows it on PATH; a bare "python3" would exec the wrapper itself.
  const python = realPython();
  // Copy only the planner and its stage inputs; versioning.ROOT follows the
  // copied scripts, so each tree hashes its own go.mod, navigation and manifest.
  const tree = name => {
    const root = path.join(directory, name);
    for (const file of ["scripts/version_cache.py", "scripts/versioning.py", "scripts/oink_module.py",
      "scripts/markdown_blocks.py", "scripts/hugo_build.py", "go.mod", "go.sum", "versions.json",
      "toolchain.json", "data/docs_nav.json"]) {
      fs.mkdirSync(path.dirname(path.join(root, file)), {recursive: true});
      fs.copyFileSync(path.join(repository, file), path.join(root, file));
    }
    return root;
  };
  const bin = path.join(directory, "bin");
  fs.mkdirSync(bin);
  // The real planner runs; the builder is recorded instead of staging releases.
  fs.writeFileSync(path.join(bin, "python3"), `#!/bin/sh
case "$1" in
  scripts/version_cache.py) exec ${JSON.stringify(python)} -s "$@" ;;
  scripts/build_versions.py) printf '%s\\n' "$*" > "$RUNNER_TEMP/build.log"; exit 0 ;;
esac
exit 97
`, {mode: 0o755});
  const run = (root, name, env) => spawnSync("bash", ["--noprofile", "--norc", "-p", "-e", "-o", "pipefail", "-c", stepScript(name)], {
    cwd: root, encoding: "utf8",
    env: {...process.env, BASH_ENV: "", PYTHONDONTWRITEBYTECODE: "1", PATH: `${bin}:${process.env.PATH}`, ...env}
  });
  try {
    const trusted = tree("trusted");
    const manifest = JSON.parse(fs.readFileSync(path.join(trusted, "versions.json"), "utf8"));
    manifest.versions = manifest.versions.map((entry, index) => ({...entry, sha: String(index + 1).repeat(40)}));
    fs.writeFileSync(path.join(trusted, "resolved-versions.json"), JSON.stringify(manifest));
    fs.mkdirSync(path.join(trusted, "resolved"));
    const prepared = run(trusted, "Compute archived stage fingerprints", {
      RUNNER_TEMP: path.join(directory, "prepare-temp"), GITHUB_OUTPUT: path.join(directory, "prepare-output")
    });
    assert.equal(prepared.status, 0, prepared.stderr);
    const plan = JSON.parse(fs.readFileSync(path.join(trusted, "resolved", "cache-plan.json"), "utf8"));
    assert.ok(plan.versions.filter(entry => entry.archived).length > 0);

    const build = (name, mutate) => {
      const root = tree(name);
      mutate?.(root);
      fs.mkdirSync(path.join(root, "resolved"));
      for (const file of ["resolved-versions.json", "cache-plan.json"]) {
        fs.copyFileSync(path.join(trusted, "resolved", file), path.join(root, "resolved", file));
      }
      return event => {
        const temp = fs.mkdtempSync(path.join(directory, `${name}-${event}-`));
        const result = run(root, "Build and validate all selected versions", {
          EVENT_NAME: event, PREFIX: "staging", RUNNER_TEMP: temp,
          SITE_ORIGIN: "https://staging.example/", HISTORICAL_ORIGIN: "https://history.example/"
        });
        return {result, temp};
      };
    };
    // An OINK upgrade candidate: new theme pin, navigation and reformatted
    // manifest (same entries), so every archived stage key differs.
    const candidate = build("candidate", root => {
      const goMod = path.join(root, "go.mod");
      fs.writeFileSync(goMod, fs.readFileSync(goMod, "utf8").replace(/(github\.com\/pgsty\/oink )v[0-9.]+/, "$1v99.0.0"));
      const nav = path.join(root, "data/docs_nav.json");
      fs.writeFileSync(nav, JSON.stringify(JSON.parse(fs.readFileSync(nav, "utf8"))) + "\n");
      const versions = path.join(root, "versions.json");
      fs.writeFileSync(versions, JSON.stringify(JSON.parse(fs.readFileSync(versions, "utf8")), null, 4) + "\n");
    });
    for (const event of ["pull_request", "push"]) {
      const {result, temp} = candidate(event);
      assert.notEqual(result.status, 0, event);
      assert.match(result.stderr, /stage inputs differ from prepared plan/, event);
      assert.ok(!fs.existsSync(path.join(temp, "build.log")), `${event} must not build drifted stages`);
    }
    const {result, temp} = candidate("workflow_dispatch");
    assert.equal(result.status, 0, result.stderr);
    const own = JSON.parse(fs.readFileSync(path.join(temp, "cache-plan.json"), "utf8"));
    const prepareKeys = Object.fromEntries(plan.versions.map(entry => [entry.id, entry.stageKey]));
    for (const entry of own.versions.filter(entry => entry.archived)) {
      assert.notEqual(entry.stageKey, prepareKeys[entry.id], entry.id);
      assert.equal(entry.reusable, false, entry.id);
    }
    assert.notEqual(own.cacheKey, plan.cacheKey);
    const command = fs.readFileSync(path.join(temp, "build.log"), "utf8");
    assert.match(command, /^scripts\/build_versions\.py --resolved-manifest resolved\/resolved-versions\.json /);
    assert.ok(command.includes(`--plan ${temp}/cache-plan.json`));
    assert.match(command, /--asf-profile oink --asf-whoami asf-staging-oink/);
    assert.doesNotMatch(command, /--skip-validation|--stage-only/);

    // Unchanged inputs still satisfy the strict trusted-event comparison.
    const unchanged = build("unchanged");
    for (const event of ["pull_request", "push", "workflow_dispatch"]) {
      const {result} = unchanged(event);
      assert.equal(result.status, 0, `${event}: ${result.stderr}`);
    }
  } finally {
    fs.rmSync(directory, {recursive: true, force: true});
  }
});

test("manual candidate tools come from immutable data, never its executable helper", () => {
  const { spawnSync } = require("node:child_process");
  const os = require("node:os");
  const directory = fs.mkdtempSync(path.join(os.tmpdir(), "candidate-toolchain-plan-"));
  const env = {...process.env, BASH_ENV: "", GOTOOLCHAIN: "local",
    GIT_AUTHOR_NAME: "Workflow contract", GIT_AUTHOR_EMAIL: "workflow@localhost",
    GIT_COMMITTER_NAME: "Workflow contract", GIT_COMMITTER_EMAIL: "workflow@localhost"};
  const git = (...args) => {
    const result = spawnSync("git", args, {cwd: directory, env, encoding: "utf8"});
    assert.equal(result.status, 0, result.stderr);
    return result.stdout.trim();
  };
  const execute = (name, extra) => spawnSync("bash", ["--noprofile", "--norc", "-p", "-e", "-c", stepScript(name)], {
    cwd: directory, encoding: "utf8", env: {...env, ...extra}
  });
  try {
    git("init", "--quiet", "--initial-branch=master");
    git("remote", "add", "origin", directory);
    fs.mkdirSync(path.join(directory, "scripts"));
    const helper = fs.readFileSync(path.resolve(__dirname, "../../scripts/site_toolchain.py"));
    fs.writeFileSync(path.join(directory, "scripts/site_toolchain.py"), helper);
    fs.writeFileSync(path.join(directory, "versions.json"), JSON.stringify({
      versions: [{id: "latest", archived: false, ref: "master"}]
    }));
    fs.writeFileSync(path.join(directory, "toolchain.json"), JSON.stringify({hugo: "0.170.1", go: "1.27.4"}));
    fs.writeFileSync(path.join(directory, "go.mod"), "module github.com/apache/hugegraph-doc\n\ngo 1.27.4\n");
    git("add", ".");
    git("-c", "core.hooksPath=/dev/null", "commit", "--quiet", "-m", "trusted workflow");
    git("switch", "--quiet", "-c", "candidate");
    fs.writeFileSync(path.join(directory, "toolchain.json"), JSON.stringify({hugo: "0.171.0", go: "1.28.0"}));
    fs.writeFileSync(path.join(directory, "go.mod"), "module github.com/apache/hugegraph-doc\n\ngo 1.28.0\n");
    fs.writeFileSync(path.join(directory, "scripts/site_toolchain.py"), "raise RuntimeError('candidate code executed')\n");
    git("add", ".");
    git("-c", "core.hooksPath=/dev/null", "commit", "--quiet", "-m", "future candidate");
    const sha = git("rev-parse", "HEAD");
    git("switch", "--quiet", "master");
    const output = path.join(directory, "plan-output");
    const plan = execute("Resolve trusted event plan", {
      EVENT_NAME: "workflow_dispatch", EVENT_SHA: git("rev-parse", "HEAD"),
      OPERATION: "staging-next", SCOPE: "latest", CANDIDATE_BRANCH: "candidate",
      CONFIRMATION: "publish asf-staging-oink", GITHUB_REF: "refs/heads/master",
      PRODUCTION_ORIGIN: "https://production.example/", STAGING_ORIGIN: "https://staging.example/",
      GITHUB_OUTPUT: output, RUNNER_TEMP: directory
    });
    assert.equal(plan.status, 0, plan.stderr);
    assert.ok(fs.readFileSync(output, "utf8").includes(`source_sha=${sha}\n`));
    const toolOutput = path.join(directory, "tool-output");
    const tools = execute("Resolve candidate toolchain as data", {SOURCE_SHA: sha, GITHUB_OUTPUT: toolOutput});
    assert.equal(tools.status, 0, tools.stderr);
    assert.equal(fs.readFileSync(toolOutput, "utf8"), "hugo_version=0.171.0\ngo_version=1.28.0\n");
    assert.deepEqual(fs.readFileSync(path.join(directory, "scripts/site_toolchain.py")), helper);
  } finally {
    fs.rmSync(directory, {recursive: true, force: true});
  }
});

test("only documented changes bypass pre-publication browsers", () => {
  const build = jobBody("build");
  const visual = jobBody("visual");
  assert.match(stepBody("Run non-browser checks"), /browser_mode == 'skip' \|\| steps.changes.outputs.browser_mode == 'defer'[\s\S]+npm run test:unit/);
  assert.match(stepBody("Run blocking browser contracts"), /browser_mode != 'skip' && steps.changes.outputs.browser_mode != 'defer'/);
  assert.match(stepBody("Select browser checks"), /if: github\.event_name != 'workflow_dispatch'/);
  assert.match(build, /browser_mode: \$\{\{ steps.changes.outputs.browser_mode \|\| 'block' \}\}/);
  assert.match(visual, /browser_mode == 'defer' && github.event_name == 'push' && needs.publish.result == 'success'/);
  assert.match(visual, /continue-on-error: \$\{\{ needs.build.outputs.browser_mode != 'defer' \}\}/);
  assert.match(stepBody("Check the published documentation artifact"), /browser_mode == 'defer'[\s\S]+bash scripts\/browser_contracts.sh test:chromium/);
  assert.match(jobBody("publish"), /browser_mode == 'skip' \|\| needs.build.outputs.browser_mode == 'defer'\) &&\s+needs.build.outputs.e2e_result == 'skipped'/);
  for (const job of ["visual", "publish"]) {
    assert.match(jobBody(job), /!cancelled\(\) && needs\.build\.result == 'success'/);
  }
});

test("only explicit production doc pushes can publish with skipped browsers", () => {
  const { spawnSync } = require("node:child_process");
  const os = require("node:os");
  const directory = fs.mkdtempSync(path.join(os.tmpdir(), "publication-browser-gate-"));
  assert.match(jobBody("build"), /e2e_result: \$\{\{ steps\.e2e\.outcome \}\}/);
  assert.match(jobBody("publish"), /needs\.build\.outputs\.e2e_result == 'success'/);
  try {
    fs.mkdirSync(path.join(directory, "public-site/build-metadata"), {recursive: true});
    fs.writeFileSync(path.join(directory, "public-site/build-metadata/versions.json"), "{}");
    const production = {TARGET: "asf-site", PREFIX: "production", GITHUB_REF: "refs/heads/master", GITHUB_EVENT_NAME: "push"};
    for (const override of [{}, {GITHUB_REF: "refs/heads/other"}, {GITHUB_EVENT_NAME: "workflow_dispatch"},
      {TARGET: "asf-staging-oink", PREFIX: "staging"}]) {
      for (const mode of ["skip", "defer", "block", ""]) {
        for (const result of ["success", "failure", "skipped", "cancelled", ""]) {
          const child = spawnSync("bash", ["--noprofile", "--norc", "-p", "-e", "-c", stepScript("Verify fixed publication target")], {
            cwd: directory, env: {...process.env, BASH_ENV: "", BROWSER_MODE: mode, E2E_RESULT: result, ...production, ...override}
          });
          const expected = mode === "block" ? result === "success"
            : mode !== "" && Object.keys(override).length === 0 && result === "skipped";
          assert.equal(child.status === 0, expected, JSON.stringify({override, mode, result}));
        }
      }
    }
  } finally {
    fs.rmSync(directory, {recursive: true, force: true});
  }
});
