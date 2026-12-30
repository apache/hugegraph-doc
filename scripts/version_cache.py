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

"""Exact reuse of staged historical Docs; a receipt never replaces validation.

A stage is the normalized content of one archived release (see
``versioning.py stage``). Its key covers only what changes that output: the
release commit and manifest entry, the staging code, the pinned OINK
migration tool (go.mod/go.sum), the current Docs navigation authority and the
Python version. Editing tests, update_oink.py, layouts or CSS keeps every
stage reusable because the single Hugo build re-renders all versions anyway.
"""

import argparse
import hashlib
import json
import pathlib
import platform
import re
import shutil
import stat
import tempfile

import versioning


SCHEMA = 4
STAGE_TOOLS = (
    "scripts/versioning.py",
    "scripts/markdown_blocks.py",
    "scripts/oink_module.py",
    "go.mod",
    "go.sum",
    "versions.json",
    "toolchain.json",
)
STAGE_INPUTS = (
    *STAGE_TOOLS,
    "data/docs_nav.json",
    *versioning.SHELL_CONTENT_DIRS,
    *(path for path in versioning.SHELL_CONTENT if path.endswith("docs/SUMMARY.md")),
)


def digest_json(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def safe_path(path):
    path = pathlib.Path(path).expanduser().absolute()
    if any(parent.is_symlink() for parent in (path, *path.parents)):
        raise ValueError(f"symlink is not a cache input: {path}")
    return path


def snapshot(path):
    """Hash names, types and bytes, rejecting links and special files."""
    path = safe_path(path)
    if not path.exists():
        return [["", "missing"]]
    result = []
    for item in [path, *sorted(path.rglob("*"))] if path.is_dir() else [path]:
        mode = item.lstat().st_mode
        name = item.relative_to(path).as_posix()
        if stat.S_ISDIR(mode):
            result.append([name, "directory"])
        elif stat.S_ISREG(mode):
            result.append([name, hashlib.sha256(item.read_bytes()).hexdigest()])
        else:
            raise ValueError(f"unsupported cache input: {item}")
    return result


def stage_inputs_digest(root):
    root = pathlib.Path(root)
    return digest_json([[path, snapshot(root / path)] for path in sorted(STAGE_INPUTS)])


def validate_version_id(version):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", version):
        raise ValueError("invalid version identifier")


def version_directory(cache_dir, entry):
    """Different worktrees can stage the same release with different inputs."""
    validate_version_id(entry["id"])
    key = entry.get("stageKey")
    if not isinstance(key, str) or not re.fullmatch(r"[0-9a-f]{64}", key):
        raise ValueError("invalid stage key")
    return safe_path(pathlib.Path(cache_dir) / entry["id"] / key)


def stage_digest(stage, entry):
    """Check the copied bytes and their identity before publishing a slot."""
    metadata_path = safe_path(stage / versioning.STAGE_METADATA)
    if not stage.is_dir() or not metadata_path.is_file():
        raise ValueError("stage is missing its metadata")
    metadata = json.loads(metadata_path.read_text())
    if not isinstance(metadata, dict) or any(
        metadata.get(field) != entry[field] for field in ("id", "sha")
    ):
        raise ValueError("stage metadata does not match planned version")
    return digest_json(snapshot(stage))


def reusable_digest(cache_dir, entry):
    if not entry["archived"]:
        return None
    try:
        directory = version_directory(cache_dir, entry)
        receipt = json.loads(safe_path(directory / "receipt.json").read_text())
        stage = safe_path(directory / "stage")
        tree_digest = receipt["treeDigest"]
        if (receipt["schemaVersion"] == SCHEMA
                and receipt["stageKey"] == entry["stageKey"]
                and isinstance(tree_digest, str)
                and tree_digest == stage_digest(stage, entry)):
            return tree_digest
    except (OSError, ValueError, KeyError, TypeError):
        return None
    return None


def reusable(cache_dir, entry, *, expected_digest=None):
    digest = reusable_digest(cache_dir, entry)
    return digest is not None and (expected_digest is None or digest == expected_digest)


def make_plan(root, manifest, cache_dir=None):
    common = {"schemaVersion": SCHEMA, "inputs": stage_inputs_digest(root),
              "python": platform.python_version()}
    entries = []
    for source in manifest.get("include", manifest["versions"]):
        entry = dict(source)
        validate_version_id(entry["id"])
        if entry["archived"]:
            entry["stageKey"] = digest_json({"common": common, "version": source,
                                             "repository": manifest["repository"]})
            if cache_dir is not None:
                entry["reusable"] = reusable(cache_dir, entry)
        entries.append(entry)
    # The prefix schedules transport of a compatible bundle; exact receipts
    # and stage validation still decide whether each stage is reused.
    cache_prefix = f"stages-v{SCHEMA}-" + digest_json(common) + "-"
    archived = [[e["id"], e["stageKey"]] for e in entries if e["archived"]]
    return {"schemaVersion": SCHEMA, "cachePrefix": cache_prefix,
            "cacheKey": cache_prefix + digest_json(archived), "versions": entries}


def verify_expected_plan(actual, expected):
    """A builder may not drift from the keys the trusted planner prepared."""
    expected_keys = {entry["id"]: entry.get("stageKey") for entry in expected["versions"]}
    if len(expected_keys) != len(expected["versions"]):
        raise ValueError("expected plan contains duplicate versions")
    for entry in actual["versions"]:
        if entry["id"] not in expected_keys or expected_keys[entry["id"]] != entry.get("stageKey"):
            raise ValueError(f"stage inputs differ from prepared plan: {entry['id']}")


def record(cache_dir, entry, stage):
    if not entry["archived"]:
        raise ValueError("latest is built from the repository, not staged")
    stage = safe_path(stage)
    if versioning.paths_overlap(stage.resolve(), safe_path(cache_dir).resolve()):
        raise ValueError("stage and cache directories must not overlap")
    tree_digest = stage_digest(stage, entry)
    destination = version_directory(cache_dir, entry)
    if reusable(cache_dir, entry, expected_digest=tree_digest):
        return
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = pathlib.Path(tempfile.mkdtemp(prefix="record-", dir=destination.parent))
    keep_backup = False
    try:
        staging = temporary / "version"
        staging.mkdir()
        shutil.copytree(stage, staging / "stage", symlinks=True)
        if stage_digest(staging / "stage", entry) != tree_digest:
            raise ValueError("stage changed while recording the cache")
        (staging / "receipt.json").write_text(json.dumps({"schemaVersion": SCHEMA,
            "stageKey": entry["stageKey"], "treeDigest": tree_digest}))
        if reusable(cache_dir, entry, expected_digest=tree_digest):
            return
        replaced = temporary / "replaced"
        try:
            destination.rename(replaced)
        except FileNotFoundError:
            pass
        try:
            staging.rename(destination)
        except OSError:
            if reusable(cache_dir, entry, expected_digest=tree_digest):
                return
            # A peer may already have installed its own non-empty slot.
            if replaced.exists() and not destination.exists():
                try:
                    replaced.rename(destination)
                except OSError as error:
                    if reusable(cache_dir, entry, expected_digest=tree_digest):
                        return
                    keep_backup = True
                    raise OSError(f"cache rollback failed; previous slot retained at {replaced}") from error
            raise
    finally:
        if not keep_backup:
            shutil.rmtree(temporary)


def restore(cache_dir, entry, output):
    expected_digest = reusable_digest(cache_dir, entry)
    if expected_digest is None:
        return False
    output = safe_path(output)
    if output.exists():
        raise ValueError("restore output must not exist")
    if versioning.paths_overlap(output.resolve(), safe_path(cache_dir).resolve()):
        raise ValueError("restore output and cache directories must not overlap")
    try:
        source = safe_path(version_directory(cache_dir, entry) / "stage")
        output.parent.mkdir(parents=True, exist_ok=True)
        # Only clean our private copy. A competing restore may have already
        # published a complete directory at output when rename fails.
        with tempfile.TemporaryDirectory(prefix="restore-", dir=output.parent) as temporary:
            copy = pathlib.Path(temporary) / "stage"
            shutil.copytree(source, copy, symlinks=True)
            if stage_digest(copy, entry) != expected_digest or output.exists():
                return False
            copy.rename(output)
            return True
    except (OSError, shutil.Error, ValueError):
        return False


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    plan = commands.add_parser("plan")
    plan.add_argument("--resolved-manifest", type=pathlib.Path, required=True)
    plan.add_argument("--cache-dir", type=pathlib.Path, required=True)
    plan.add_argument("--output", type=pathlib.Path, required=True)
    plan.add_argument("--expected-plan", type=pathlib.Path)
    for name in ("restore", "record"):
        command = commands.add_parser(name)
        command.add_argument("--plan", type=pathlib.Path, required=True)
        command.add_argument("--version", required=True)
        command.add_argument("--output" if name == "restore" else "--stage", type=pathlib.Path, required=True)
        command.add_argument("--cache-dir", type=pathlib.Path, required=True)
    args = parser.parse_args()
    if args.command == "plan":
        manifest = versioning.load_resolved_manifest(args.resolved_manifest)
        result = make_plan(versioning.ROOT, manifest, args.cache_dir)
        if args.expected_plan:
            verify_expected_plan(result, json.loads(args.expected_plan.read_text()))
        args.output.write_text(json.dumps(result, indent=2) + "\n")
    else:
        plan_data = json.loads(args.plan.read_text())
        entry = next(e for e in plan_data["versions"] if e["id"] == args.version)
        if args.command == "record":
            record(args.cache_dir, entry, args.stage)
        elif not restore(args.cache_dir, entry, args.output):
            raise SystemExit(1)


if __name__ == "__main__":
    main()
