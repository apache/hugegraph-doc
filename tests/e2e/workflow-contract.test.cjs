const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");

const workflow = fs.readFileSync(
  path.resolve(__dirname, "../../.github/workflows/hugo.yml"),
  "utf8"
);

const site = fs.readFileSync(path.resolve(__dirname, "../../.github/actions/build-site/action.yml"), "utf8");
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

test("one runner per automatic event and two for manual publication", () => {
  assert.deepEqual([...workflow.split("\njobs:\n")[1].matchAll(/^  (\w+):$/gm)].map(m => m[1]), ["build", "publish"]);
  const read = jobBody("build");
  const write = jobBody("publish");
  assert.match(read, /^    name: deploy$/m);
  assert.match(read, /^    if: github.event_name == 'pull_request' \|\| \(github.event_name == 'workflow_dispatch' && github.ref == 'refs\/heads\/master'\)$/m);
  assert.match(read, /permissions: \{ contents: read \}/);
  assert.match(read, /ref: \$\{\{ github.event.pull_request.head.sha \|\| github.sha \}\}/);
  assert.match(write, /needs: build\n    if: >-\n      !cancelled\(\) && github.ref == 'refs\/heads\/master' &&\s+\(github.event_name == 'push' \|\|\s+github.event_name == 'workflow_dispatch' && needs.build.result == 'success' &&\s+needs.build.outputs.e2e_result == 'success'\)/);
  assert.match(write, /actions\/checkout@.*\n        if: github.event_name == 'push'\n        with:\n          ref: \$\{\{ github.sha \}\}/);
  assert.equal((workflow.match(/persist-credentials: false/g) ?? []).length, 2);
  assert.match(read, /uses: \.\/resolved\/build-site/);
  assert.match(write, /uses: \.\/\.github\/actions\/build-site/);
  assert.match(stepBody("Build and check master"), /if: github.event_name == 'push'/);
  assert.doesNotMatch(write, /candidate_branch|MANUAL_SHA/);
  assert.doesNotMatch(site, /actions\/checkout|contents: write|secrets\./);
});

test("trusted workflow bounds the candidate module graph without pinning its version", () => {
  const step = stepBody("Verify pinned OINK module");
  assert.match(step, /go list -m -f '\{\{ \.Path \}\}'.*github\.com\/apache\/hugegraph-doc/);
  assert.match(step, /go list -m all \| wc -l.*-eq 2/);
  assert.match(step, /test -z .*\.Replace.*github\.com\/pgsty\/oink/);
  assert.doesNotMatch(step, /github\.com\/pgsty\/oink@v/);
  assert.match(stepBody("Validate source and version tooling"), /python3 scripts\/update_oink\.py --check-baseline/);
  assert.doesNotMatch(stepBody("Validate source and version tooling"), /\n        if:/);
  assert.equal((site.match(/update_oink\.py --check-baseline/g) ?? []).length, 1);
});

test("only manual dispatch transfers a site between runners", () => {
  assert.match(stepBody("Upload publishable site"), /if: github.event_name == 'workflow_dispatch' && steps.site.outputs.e2e_result == 'success'/);
  assert.match(stepBody("Download validated manual site"), /if: github.event_name == 'workflow_dispatch'/);
  assert.equal((workflow.match(/name: hugegraph-site-.*-\$\{\{ github.run_id \}\}$/gm) ?? []).length, 2);
  assert.match(stepBody("Publish clean site"), /publish_dir: \$\{\{ runner.temp \}\}\/public-site/);
  assert.match(stepBody("Upload publishable site"), /overwrite: true/);
  assert.doesNotMatch(workflow, /resolved-versions-\$\{\{/);
});

function jobBody(name) {
  const body = workflow.match(new RegExp(`^  ${name}:\\n([\\s\\S]*?)(?=^  [a-z_]+:|$(?![\\s\\S]))`, "m"));
  assert.ok(body, `missing job ${name}`);
  return body[1];
}

test("paired upgrade evidence is conditional, advisory and isolated from publication", () => {
  const read = jobBody("build");
  assert.match(read, /--pr-base "\$PR_BASE_SHA" --plan/);
  assert.match(read, /capture_oink_evidence\.py.*--output "\$RUNNER_TEMP\/oink-evidence"/);
  for (const name of ["Plan paired OINK evidence", "Capture paired OINK evidence",
                       "Capture advisory visual states", "Upload advisory visual evidence"]) {
    assert.match(stepBody(name), /continue-on-error: true/);
  }
  assert.match(read, /oink-evidence\/before-browser/);
  assert.match(read, /oink-evidence\/after-browser/);
  assert.doesNotMatch(jobBody("publish"), /capture_oink_evidence/);
  assert.doesNotMatch(workflow, /playwright install|npx playwright/);
  assert.equal((site.match(/run: npm ci/g) ?? []).length, 1);
});

test("all Hugo jobs share the pinned native Hugo compiler setup", () => {
  const action = fs.readFileSync(path.resolve(__dirname, "../../.github/actions/setup-site-tools/action.yml"), "utf8");
  assert.doesNotMatch(workflow + site, /\bHUGO_VERSION:|go-version-file:/);
  assert.match(workflow, /scripts\/site_toolchain\.py --ref "\$SOURCE_SHA" --github-output/);
  assert.equal(site.split("uses: ./resolved/setup-site-tools\n").length - 1, 1);
  for (const tool of ["go", "hugo"]) {
    assert.ok(site.includes(tool + "-version: ${{ env.MANUAL_" + tool.toUpperCase() + "_VERSION || steps.tools.outputs." + tool + "_version }}"));
  }
  assert.match(action, /uses: peaceiris\/actions-hugo@[a-f0-9]{40}/);
  assert.match(action, /extended: false/);
  assert.doesNotMatch(action, /dart-sass|npm|setup-node/);
  assert.doesNotMatch(workflow + site, /DART_SASS_VERSION|dart-sass-version|sass --version/);
});

test("manual checkout keeps the trusted setup even if a candidate replaces it", () => {
  const { execFileSync } = require("node:child_process");
  const os = require("node:os");
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "trusted-site-tools-"));
  const git = (...args) => execFileSync("git", ["-c", "user.name=CI", "-c", "user.email=ci@example.org", ...args],
    {cwd: dir, encoding: "utf8"}).trim();
  try {
    git("init", "-q", "-b", "master");
    const files = [".github/actions/setup-site-tools/action.yml", "scripts/hugo_build.py", "scripts/browser_contracts.sh"];
    for (const file of files) {
      fs.mkdirSync(path.dirname(path.join(dir, file)), {recursive: true});
      fs.writeFileSync(path.join(dir, file), "trusted");
    }
    fs.mkdirSync(path.join(dir, ".github/actions/build-site"));
    fs.writeFileSync(path.join(dir, ".github/actions/build-site/action.yml"), site);
    git("add", ".");
    git("commit", "-qm", "trusted");
    git("switch", "-qc", "candidate");
    git("rm", "-rq", ".github/actions/build-site");
    for (const file of files) fs.writeFileSync(path.join(dir, file), "candidate");
    git("commit", "-qam", "candidate");
    const sha = git("rev-parse", "HEAD");
    git("switch", "-q", "master");
    const temp = path.join(dir, "temp");
    fs.mkdirSync(temp);
    fs.writeFileSync(path.join(temp, "resolved-versions.json"), sha);
    execFileSync("bash", ["-e", "-c", stepScript("Prepare read-only workspace")],
      {cwd: dir, env: {...process.env, BASH_ENV: "", GITHUB_EVENT_NAME: "workflow_dispatch", MANUAL_SHA: sha, RUNNER_TEMP: temp}, stdio: "pipe"});
    assert.equal(git("rev-parse", "HEAD"), sha);
    assert.equal(fs.readFileSync(path.join(dir, "resolved/build-site/action.yml"), "utf8"), site);
    assert.equal(fs.readFileSync(path.join(dir, "resolved/resolved-versions.json"), "utf8"), sha);
    for (const file of files) {
      assert.equal(fs.readFileSync(path.join(dir, "resolved/setup-site-tools", path.basename(file)), "utf8"), "trusted");
    }
  } finally {
    fs.rmSync(dir, {recursive: true, force: true});
  }
});

test("AI fixtures retain strict warning checks from the trusted artifact", () => {
  assert.match(browsers, /python3 "\$tools\/hugo_build\.py" hugo/);
  assert.match(browsers, /--printPathWarnings --printI18nWarnings --logLevel info/);
  assert.match(browsers, /build_fixture enabled 4174/);
  assert.match(browsers, /build_fixture disabled 4175/);
});

test("stage keys and the Hugo resource cache follow their own inputs", () => {
  const body = site;
  assert.match(body, /scripts\/version_cache\.py plan/);
  assert.doesNotMatch(body, /--webp-version/);
  assert.match(body, /apt-get install --yes --no-install-recommends webp/);
  // WebP validates site inputs. Version staging does not use the encoder.
  assert.doesNotMatch(body, /--hugo-version|--go-version|--site-origin "\$SITE_ORIGIN" --historical-origin "\$HISTORICAL_ORIGIN" \\\n\s+--hugo/);
  assert.doesNotMatch(body, /--sass-version/);
  const resourceCache = stepBody("Cache Hugo resources");
  assert.equal((resourceCache.match(/steps\.tools\.outputs\.hugo_version/g) ?? []).length, 2);
  assert.equal((resourceCache.match(/hashFiles\('resolved\/setup-site-tools\/action\.yml'\)/g) ?? []).length, 2);
  assert.doesNotMatch(resourceCache, /group/);
});

test("stage cache restores by prefix, saves only new complete keys and never serves manual candidates", () => {

  assert.match(site, /echo "prefix=\$\(jq -r \.cachePrefix cache-plan\.json\)"/);
  const restore = stepBody("Restore archived stage cache");
  assert.match(restore, /restore-keys: \$\{\{ runner\.os \}\}-\$\{\{ steps\.stage-plan\.outputs\.prefix \}\}/);
  assert.match(restore, /if: github\.event_name != 'workflow_dispatch'/);
  const save = stepBody("Save validated stage cache");
  assert.match(save, /if: github\.event_name != 'workflow_dispatch' && steps\.stage-cache\.outputs\.cache-hit != 'true'/);
  assert.match(save, /key: \$\{\{ runner\.os \}\}-\$\{\{ steps\.stage-plan\.outputs\.key \}\}/);
  assert.ok(site.indexOf("- name: Build and validate all selected versions") < site.indexOf("- name: Save validated stage cache"));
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
  assert.equal((site.match(/uses: actions\/cache(?:\/restore|\/save)?@/g) ?? []).length, cacheSteps.length);
  assert.match(workflow, /^  HUGO_CACHEDIR: \/tmp\/hugo-resources$/m);
  assert.match(stepBody("Cache Hugo resources"), /path: \$\{\{ env\.HUGO_CACHEDIR \}\}/);
  const build = stepBody("Build and validate all selected versions");
  assert.match(build, /EVENT_NAME: \$\{\{ github\.event_name \}\}/);
  assert.match(build, /if \[\[ "\$EVENT_NAME" != workflow_dispatch \]\]; then\n\s+expected=\(--expected-plan resolved\/cache-plan\.json\)/);
  // The single build always validates the combined site; only hugo.sh stages.
  assert.doesNotMatch(build, /--skip-validation|--stage-only/);
  for (const output of ["go_version", "hugo_version", "selection",
    "site_origin", "historical_origin", "artifact_prefix"]) {
    assert.ok(site.includes(`env.MANUAL_${output.toUpperCase()}`), output);
  }
  assert.match(stepBody("Prepare read-only workspace"), /git checkout --detach "\$MANUAL_SHA"/);
});

test("superseded runs can cancel reporting and publication", () => {
  assert.match(workflow, /group:.*format\('pr-\{0\}', github.event.pull_request.number\)/);
  assert.match(workflow, /cancel-in-progress: true/);
  assert.doesNotMatch(workflow, /if: always\(\)/);
  assert.match(jobBody("publish"), /!cancelled\(\)/);
});

test("required browsers run on the local site before any publish", () => {
  assert.match(site, /SITE_ROOT: \$\{\{ runner.temp \}\}\/public-site/);
  assert.match(site, /id: e2e/);
  assert.match(site, /run: bash resolved\/setup-site-tools\/browser_contracts.sh test:ci/);
  assert.match(browsers, /playwright install --with-deps chromium firefox webkit/);
  assert.ok(site.indexOf("- name: Verify rendered download contracts") < site.indexOf("id: e2e"));
  assert.doesNotMatch(site, /actions\/download-artifact|actions-gh-pages/);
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

test("manual preparation must finish before the candidate switch", () => {
  for (const step of ["Resolve trusted event plan", "Resolve candidate toolchain as data", "Resolve immutable version manifest"]) {
    assert.match(stepBody(step), /if: github.event_name == 'workflow_dispatch'/);
    assert.doesNotMatch(stepBody(step), /continue-on-error/);
    assert.ok(workflow.indexOf(step) < workflow.indexOf("Prepare read-only workspace"));
  }
  assert.match(stepBody("Prepare read-only workspace"), /if \[\[ "\$GITHUB_EVENT_NAME" == workflow_dispatch/);
  assert.match(stepBody("Prepare automatic build in place"), /if: github.event_name != 'workflow_dispatch'/);
});

test("all versions render in one native build and keep full validation", () => {
  const build = site;
  assert.doesNotMatch(workflow, /strategy:|matrix\.|fromJSON\(needs\.prepare\.outputs\.groups\)/);
  assert.equal((site.match(/scripts\/build_versions\.py/g) ?? []).length, 1);
  assert.match(build, /--workers 2/);
  assert.match(build, /--stages "\$RUNNER_TEMP\/stages"/);
  assert.doesNotMatch(workflow, /versioning\.py (?:aggregate|build|validate)\b/);
  assert.doesNotMatch(workflow, /--version (?:latest|"\$version")/);
  assert.match(jobBody("publish"), /keep_files: false/);
});

test("cache outages cannot block an already validated site", () => {
  assert.match(stepBody("Save validated stage cache"), /continue-on-error: true/);
  assert.match(stepBody("Restore archived stage cache"), /continue-on-error: true/);
  assert.equal((site.match(/continue-on-error:/g) ?? []).length, 2);
  assert.doesNotMatch(stepBody("Run blocking browser contracts"), /continue-on-error:/);
});

function stepBody(name) {
  const source = workflow + "\n" + site.replace(/^/gm, "  ");
  return source.split(`      - name: ${name}\n`)[1].split(/\n      - (?:name:|uses:)/)[0];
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

test("deferred checks run only after publication, in the same workspace", () => {
  const write = jobBody("publish");
  assert.match(stepBody("Run non-browser checks"), /browser_mode == 'skip' \|\| steps.changes.outputs.browser_mode == 'defer'[\s\S]+npm run test:unit/);
  assert.match(stepBody("Run blocking browser contracts"), /browser_mode != 'skip' && steps.changes.outputs.browser_mode != 'defer'/);
  assert.match(stepBody("Select browser checks"), /if: github.event_name != 'workflow_dispatch'/);
  assert.match(site, /value: \$\{\{ steps.changes.outputs.browser_mode \|\| 'block' \}\}/);
  assert.match(site, /value: \$\{\{ steps.e2e.outcome \}\}/);
  assert.ok(write.indexOf("Build and check master") < write.indexOf("Publish clean site"));
  assert.ok(write.indexOf("Publish clean site") < write.indexOf("Check the published documentation"));
  assert.match(stepBody("Check the published documentation"), /if: github.event_name == 'push' && steps.site.outputs.browser_mode == 'defer'/);
  assert.match(stepBody("Check the published documentation"), /SITE_ROOT: \$\{\{ runner.temp \}\}\/public-site/);
  assert.doesNotMatch(stepBody("Check the published documentation"), /continue-on-error/);
});

test("publication requires current master, matching browser outcome and a fixed target", () => {
  const {spawnSync} = require("node:child_process");
  const os = require("node:os");
  const directory = fs.mkdtempSync(path.join(os.tmpdir(), "publication-browser-gate-"));
  const output = path.join(directory, "output");
  function run(extra) {
    fs.writeFileSync(output, "");
    const command = 'git() { echo current; }\n' + stepScript("Verify fixed publication target");
    const child = spawnSync("bash", ["--noprofile", "--norc", "-p", "-e", "-c", command], {
      cwd: directory, env: {...process.env, BASH_ENV: "", RUNNER_TEMP: directory, GITHUB_OUTPUT: output,
        GITHUB_SHA: "current", GITHUB_REF: "refs/heads/master", GITHUB_EVENT_NAME: "push", OPERATION: "", ...extra}
    });
    return child.status === 0 ? fs.readFileSync(output, "utf8").trim() : null;
  }
  try {
    fs.mkdirSync(path.join(directory, "public-site/build-metadata"), {recursive: true});
    fs.writeFileSync(path.join(directory, "public-site/build-metadata/versions.json"), "{}");
    for (const mode of ["skip", "defer", "block", ""]) {
      for (const result of ["success", "failure", "skipped", "cancelled", ""]) {
        const valid = mode === "block" ? result === "success" : mode !== "" && result === "skipped";
        assert.equal(run({BROWSER_MODE: mode, E2E_RESULT: result}), valid ? "branch=asf-site" : null);
      }
    }
    for (const extra of [{GITHUB_REF: "refs/heads/other"}, {GITHUB_SHA: "stale"}, {GITHUB_EVENT_NAME: "pull_request"}]) {
      assert.equal(run({BROWSER_MODE: "skip", E2E_RESULT: "skipped", ...extra}), null);
    }
    for (const [operation, branch] of [["staging-next", "asf-staging-oink"], ["production-history-refresh", "asf-site"]]) {
      const manual = {GITHUB_EVENT_NAME: "workflow_dispatch", OPERATION: operation,
        CONFIRMATION: "publish " + branch, MANUAL_RESULT: "success"};
      assert.equal(run(manual), "branch=" + branch);
      assert.equal(run({...manual, MANUAL_RESULT: "skipped"}), null);
      assert.equal(run({...manual, CONFIRMATION: ""}), null);
    }
  } finally {
    fs.rmSync(directory, {recursive: true, force: true});
  }
});
