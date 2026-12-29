#!/usr/bin/env python3
#
# Licensed to the Apache Software Foundation (ASF) under one or more
# contributor license agreements. See the NOTICE file distributed with
# this work for additional information regarding copyright ownership.
# The ASF licenses this file to You under the Apache License, Version 2.0.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Stage archived versions, then build and validate every version at once.

Staging is independent per release and runs on up to two workers, restoring
exact cache hits. Rendering is one Hugo process for the whole version and
language matrix (``versioning.py build``), followed by one validation pass.
"""

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time

import version_cache
import versioning


def log(version, message, started):
    print(f"[version {version}] {message} ({time.monotonic() - started:.2f}s)", flush=True)


def stage_version(entry, args):
    started = time.monotonic()
    output = args.stages / entry["id"]
    if not args.force_restage:
        try:
            restored = version_cache.restore(args.cache_dir, entry, output)
        except (OSError, ValueError) as error:
            log(entry["id"], f"cache restore unavailable; restaging: {error}", started)
            restored = False
        if restored:
            try:
                versioning.validate_stage(output, entry, entry["sha"])
            except SystemExit as error:
                log(entry["id"], f"cached stage failed validation; restaging: {error}", started)
            else:
                log(entry["id"], "cache restored and validated", started)
                return "restored"
    subprocess.run(
        [sys.executable, str(versioning.ROOT / "scripts/versioning.py"), "stage",
         "--version", entry["id"], "--sha", entry["sha"], "--output", str(output),
         "--navigation-root", str(args.navigation_root)],
        cwd=versioning.ROOT, check=True,
    )
    versioning.validate_stage(output, entry, entry["sha"])
    # The child uses the working tree's scripts and locks, unlike the frozen
    # navigation files. Never put a changed tool's output under the old key.
    for name in version_cache.STAGE_TOOLS:
        if version_cache.snapshot(versioning.ROOT / name) != version_cache.snapshot(args.navigation_root / name):
            raise ValueError(f"staging tools changed during the build: {name}")
    try:
        version_cache.record(args.cache_dir, entry, output)
    except (OSError, ValueError) as error:
        log(entry["id"], f"cache save unavailable: {error}", started)
    log(entry["id"], "staged", started)
    return "staged"


def selected_entries(manifest, plan):
    selected = manifest.get("include", manifest["versions"])
    if not selected or len({e["id"] for e in selected}) != len(selected):
        raise ValueError("resolved selection must be nonempty and unique")
    expected = {e["id"]: e for e in manifest["versions"]}
    if any(e != expected.get(e["id"]) for e in selected):
        raise ValueError("resolved selection does not match resolved versions")
    entries = plan["versions"]
    if [e["id"] for e in entries] != [e["id"] for e in selected]:
        raise ValueError("cache plan does not match selected versions")
    for entry, source in zip(entries, selected):
        if any(entry.get(key) != value for key, value in source.items()):
            raise ValueError("cache plan source differs from resolved manifest")
        if entry["archived"] and not re.fullmatch(r"[0-9a-f]{64}", entry.get("stageKey", "")):
            raise ValueError("cache plan has an invalid stage key")
    return entries


def freeze_stage_inputs(source, destination, manifest, entries):
    """All workers must read the same navigation bytes that the planner hashed."""
    for name in version_cache.STAGE_INPUTS:
        path = version_cache.safe_path(source / name)
        target = destination / name
        target.parent.mkdir(parents=True, exist_ok=True)
        if path.is_dir():
            shutil.copytree(path, target, symlinks=True)
        else:
            shutil.copy2(path, target)
    version_cache.verify_expected_plan(
        version_cache.make_plan(destination, manifest), {"versions": entries}
    )


def stage_all(args, manifest, entries):
    archived = [entry for entry in entries if entry["archived"]]
    args.stages = versioning.prepare_output_directory(args.stages, "stage directory")
    args.stages.mkdir(parents=True)
    # Git mutations are shared; finish them before parallel staging starts.
    for entry in archived:
        versioning.ensure_commit(entry["sha"], manifest["repository"], entry["ref"])
    print(f"stage workers: {args.workers}; available CPUs: {os.cpu_count()}", flush=True)
    results, failures = {}, []
    with ThreadPoolExecutor(max_workers=args.workers) as executor:
        futures = {executor.submit(stage_version, entry, args): entry["id"] for entry in archived}
        for future in as_completed(futures):
            try:
                results[futures[future]] = future.result()
            except (Exception, SystemExit) as error:
                failures.append(futures[future])
                print(f"[version {futures[future]}] FAILED: {error}", file=sys.stderr, flush=True)
    if failures:
        raise RuntimeError(f"failed stages: {', '.join(sorted(failures))}")
    return results


def require_disjoint_directories(args):
    """Fail before any cleanup when removable trees could hit a cache."""
    # Keep the unresolved paths for prepare_output_directory's symlink check.
    args.stages = args.stages.expanduser().absolute()
    args.cache_dir = args.cache_dir.expanduser().absolute()
    paths = [args.stages.resolve(), args.cache_dir.resolve()]
    if args.output:
        args.output = args.output.expanduser().absolute()
        paths.append(args.output.resolve())
    for index, first in enumerate(paths):
        for second in paths[index + 1:]:
            if versioning.paths_overlap(first, second):
                raise ValueError("stage, cache and output directories must not overlap")
    configured = os.environ.get("HUGO_CACHEDIR")
    if configured:
        hugo_cache = Path(configured).expanduser().resolve()
        if any(versioning.paths_overlap(hugo_cache, path) for path in paths):
            raise ValueError(
                "HUGO_CACHEDIR must not overlap the stage, cache or output directories")


def require_reusable_cache(args, entries):
    """Every selected archive must have an exact, complete cache receipt.

    CI saves the stage cache under the plan's immutable key after this script
    succeeds, so a missing or partial receipt must fail the build instead of
    publishing an incomplete cache under a complete key.
    """
    missing = [entry["id"] for entry in entries
               if entry["archived"] and not version_cache.reusable(args.cache_dir, entry)]
    if missing:
        raise RuntimeError(f"stage cache is incomplete for: {', '.join(missing)}")


def execute(args):
    if not 1 <= args.workers <= 2:
        raise ValueError("workers must be between 1 and 2")
    manifest = versioning.load_resolved_manifest(args.resolved_manifest)
    entries = selected_entries(manifest, json.loads(args.plan.read_text()))
    require_disjoint_directories(args)
    started = time.monotonic()
    with tempfile.TemporaryDirectory(prefix="hg-stage-inputs-") as directory:
        # The system temp root itself may be an alias (e.g. /var on macOS).
        args.navigation_root = Path(directory).resolve()
        if any(entry["archived"] for entry in entries):
            freeze_stage_inputs(versioning.ROOT, args.navigation_root, manifest, entries)
        results = stage_all(args, manifest, entries)
    print(f"timing stages: {time.monotonic() - started:.3f}s "
          f"({', '.join(f'{k}={v}' for k, v in sorted(results.items())) or 'latest only'})",
          flush=True)
    if args.stage_only:
        return
    require_reusable_cache(args, entries)
    script = str(versioning.ROOT / "scripts/versioning.py")
    build = [sys.executable, script, "build", "--resolved-manifest", str(args.resolved_manifest),
             "--stages", str(args.stages), "--site-origin", args.site_origin,
             "--output", str(args.output)]
    if args.historical_origin:
        build += ["--historical-origin", args.historical_origin]
    if args.asf_profile or args.asf_whoami:
        build += ["--asf-profile", args.asf_profile or "", "--asf-whoami", args.asf_whoami or ""]
    subprocess.run(build, cwd=versioning.ROOT, check=True)
    if args.skip_validation:
        return
    validate = [sys.executable, script, "validate", "--resolved-manifest", str(args.resolved_manifest),
                "--site", str(args.output), "--site-origin", args.site_origin,
                "--workers", str(args.workers)]
    if args.historical_origin:
        validate += ["--historical-origin", args.historical_origin]
    subprocess.run(validate, cwd=versioning.ROOT, check=True)
    # Validation must not have disturbed the receipts CI is about to save.
    require_reusable_cache(args, entries)
    print(f"timing total: {time.monotonic() - started:.3f}s", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("resolved-manifest", "plan", "cache-dir", "stages"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--site-origin", default=versioning.CANONICAL_ORIGIN)
    parser.add_argument("--historical-origin")
    parser.add_argument("--workers", type=int, choices=(1, 2), default=2)
    parser.add_argument("--force-restage", action="store_true")
    parser.add_argument("--stage-only", action="store_true",
                        help="prepare stages for scripts/hugo.sh without building")
    parser.add_argument("--skip-validation", action="store_true")
    parser.add_argument("--asf-profile")
    parser.add_argument("--asf-whoami")
    args = parser.parse_args()
    if not args.stage_only and args.output is None:
        parser.error("--output is required unless --stage-only is set")
    execute(args)


if __name__ == "__main__":
    main()
