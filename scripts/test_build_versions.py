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

import argparse
import json
from pathlib import Path
import subprocess
import tempfile
import threading
import unittest
from unittest import mock

import build_versions


LATEST = {"id": "latest", "sha": "f" * 40, "archived": False}


def archived(version, sha="a"):
    return {"id": version, "sha": sha * 40, "archived": True, "ref": f"release-{version}.0"}


class BuildVersionsTest(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()
        self.entry = dict(archived("1.7"), stageKey="b" * 64)
        self.args = argparse.Namespace(
            output=self.root / "site", cache_dir=self.root / "cache", stages=self.root / "stages",
            site_origin="https://example.com/", historical_origin=None, force_restage=False,
            workers=2, stage_only=False, skip_validation=False, asf_profile=None, asf_whoami=None,
            plan=self.root / "plan.json", resolved_manifest=self.root / "resolved.json",
            navigation_root=build_versions.versioning.ROOT)

    def stage_one(self, restored, *, run=None, validate=None):
        with mock.patch.object(build_versions.version_cache, "restore", return_value=restored) as restore, \
             mock.patch.object(build_versions.version_cache, "record") as record, \
             mock.patch.object(build_versions.versioning, "validate_stage", side_effect=validate) as check, \
             mock.patch.object(build_versions.subprocess, "run", side_effect=run) as subprocess_run:
            result = build_versions.stage_version(self.entry, self.args)
        return result, restore, record, check, subprocess_run

    def commands(self, run):
        return [call.args[0][2] for call in run.call_args_list]

    def test_cached_stage_is_validated_and_not_restaged(self):
        result, _, record, check, run = self.stage_one(True)
        self.assertEqual(result, "restored")
        check.assert_called_once_with(self.args.stages / "1.7", self.entry, self.entry["sha"])
        run.assert_not_called()
        record.assert_not_called()

    def test_miss_stages_validates_and_records(self):
        result, _, record, check, run = self.stage_one(False)
        self.assertEqual(result, "staged")
        self.assertEqual(self.commands(run), ["stage"])
        command = run.call_args.args[0]
        self.assertEqual(command[command.index("--sha") + 1], self.entry["sha"])
        self.assertEqual(command[command.index("--output") + 1], str(self.args.stages / "1.7"))
        self.assertEqual(command[command.index("--navigation-root") + 1], str(self.args.navigation_root))
        check.assert_called_once()
        record.assert_called_once_with(self.args.cache_dir, self.entry, self.args.stages / "1.7")

    def test_invalid_cached_stage_is_restaged(self):
        result, _, record, check, run = self.stage_one(True, validate=[SystemExit("drift"), None])
        self.assertEqual(result, "staged")
        self.assertEqual(self.commands(run), ["stage"])
        self.assertEqual(check.call_count, 2)
        record.assert_called_once()

    def test_failed_fresh_stage_is_not_cached(self):
        with self.assertRaises(subprocess.CalledProcessError):
            self.stage_one(False, run=subprocess.CalledProcessError(1, "stage"))
        with mock.patch.object(build_versions.version_cache, "restore", return_value=False), \
             mock.patch.object(build_versions.version_cache, "record") as record, \
             mock.patch.object(build_versions.versioning, "validate_stage", side_effect=SystemExit("bad")), \
             mock.patch.object(build_versions.subprocess, "run"):
            with self.assertRaises(SystemExit):
                build_versions.stage_version(self.entry, self.args)
        record.assert_not_called()

    def test_staging_tool_change_during_build_is_not_cached(self):
        # Keep the expected inputs independent of the list checked by the worker.
        for name in ("scripts/versioning.py", "scripts/markdown_blocks.py", "scripts/oink_module.py",
                     "go.mod", "go.sum", "versions.json", "toolchain.json"):
            root = self.root / Path(name).name
            tools = root / "tools"
            self.args.navigation_root = root / "frozen"
            for tree in (tools, self.args.navigation_root):
                (tree / name).parent.mkdir(parents=True)
                (tree / name).write_text("original")
            with self.subTest(name=name), \
                 mock.patch.object(build_versions.versioning, "ROOT", tools), \
                 mock.patch.object(build_versions.version_cache, "restore", return_value=False), \
                 mock.patch.object(build_versions.version_cache, "record") as record, \
                 mock.patch.object(build_versions.versioning, "validate_stage"), \
                 mock.patch.object(build_versions.subprocess, "run",
                                   side_effect=lambda *a, **kw: (tools / name).write_text("edited")) as run:
                with self.assertRaisesRegex(ValueError, "staging tools changed") as error:
                    build_versions.stage_version(self.entry, self.args)
                self.assertIn(name, str(error.exception))
                run.assert_called_once()
                record.assert_not_called()

    def test_forced_restage_does_not_restore(self):
        self.args.force_restage = True
        _, restore, _, _, run = self.stage_one(True)
        restore.assert_not_called()
        self.assertEqual(self.commands(run), ["stage"])

    def test_restore_io_failure_falls_back_to_staging(self):
        for error in (OSError("disk"), ValueError("exists")):
            with self.subTest(error=error), \
                 mock.patch.object(build_versions.version_cache, "restore", side_effect=error), \
                 mock.patch.object(build_versions.version_cache, "record"), \
                 mock.patch.object(build_versions.versioning, "validate_stage"), \
                 mock.patch.object(build_versions.subprocess, "run") as run:
                self.assertEqual(build_versions.stage_version(self.entry, self.args), "staged")
            self.assertEqual(self.commands(run), ["stage"])

    def test_cache_save_failure_does_not_fail_a_validated_stage(self):
        with mock.patch.object(build_versions.version_cache, "restore", return_value=False), \
             mock.patch.object(build_versions.version_cache, "record", side_effect=ValueError("symlink")), \
             mock.patch.object(build_versions.versioning, "validate_stage"), \
             mock.patch.object(build_versions.subprocess, "run"):
            self.assertEqual(build_versions.stage_version(self.entry, self.args), "staged")

    def test_rejects_drifted_or_unkeyed_plan(self):
        manifest = {"versions": [archived("1.7")]}
        with self.assertRaises(ValueError):
            build_versions.selected_entries(manifest, {"versions": [dict(self.entry, sha="c" * 40)]})
        with self.assertRaisesRegex(ValueError, "stage key"):
            build_versions.selected_entries(manifest, {"versions": [archived("1.7")]})
        with self.assertRaisesRegex(ValueError, "do not match|does not match"):
            build_versions.selected_entries(manifest, {"versions": []})
        duplicated = {"versions": manifest["versions"] * 2}
        with self.assertRaisesRegex(ValueError, "unique"):
            build_versions.selected_entries(duplicated, {"versions": []})
        self.assertEqual(build_versions.selected_entries({"versions": [LATEST]}, {"versions": [LATEST]}),
                         [LATEST])

    def test_rejects_worker_counts_outside_final_limit(self):
        for workers in (0, 3):
            with self.subTest(workers=workers):
                self.args.workers = workers
                with self.assertRaisesRegex(ValueError, "workers must be between 1 and 2"):
                    build_versions.execute(self.args)

    def run_execute(self, entries, *, stage=None, ensure=None, reusable=True):
        manifest = {"repository": "https://example.org/docs.git", "versions": entries}
        plan = build_versions.version_cache.make_plan(build_versions.versioning.ROOT, manifest)
        self.args.plan.write_text(json.dumps(plan))
        with mock.patch.object(build_versions.versioning, "load_resolved_manifest", return_value=manifest), \
             mock.patch.object(build_versions.versioning, "prepare_output_directory",
                               side_effect=lambda path, label: path) as prepare, \
             mock.patch.object(build_versions.versioning, "ensure_commit", side_effect=ensure) as commit, \
             mock.patch.object(build_versions, "stage_version", side_effect=stage or (lambda e, a: "staged")) as staged, \
             mock.patch.object(build_versions.version_cache, "reusable",
                               side_effect=reusable if callable(reusable) else lambda c, e: reusable), \
             mock.patch.dict(build_versions.os.environ, {}, clear=False), \
             mock.patch.object(build_versions.subprocess, "run") as run:
            build_versions.os.environ.pop("HUGO_CACHEDIR", None)
            build_versions.execute(self.args)
        prepare.assert_called_once_with(self.args.stages, "stage directory")
        return commit, staged, run

    def test_single_build_and_single_validation_after_staging(self):
        self.args.historical_origin = "https://archive.example.com/"
        commit, staged, run = self.run_execute([LATEST, archived("1.7"), archived("1.5", "c")])
        self.assertEqual(sorted(c.args[0]["id"] for c in staged.call_args_list), ["1.5", "1.7"])
        self.assertEqual(self.commands(run), ["build", "validate"])
        build, validate = (call.args[0] for call in run.call_args_list)
        self.assertEqual(build[build.index("--stages") + 1], str(self.args.stages))
        self.assertEqual(build[build.index("--historical-origin") + 1], "https://archive.example.com/")
        self.assertEqual(validate[validate.index("--site") + 1], str(self.args.output))
        self.assertEqual(validate[validate.index("--workers") + 1], "2")
        self.assertEqual([c.args[0] for c in commit.call_args_list], ["a" * 40, "c" * 40])
        self.assertTrue(self.args.stages.is_dir())

    def test_latest_only_build_contacts_no_history(self):
        commit, staged, run = self.run_execute([LATEST])
        commit.assert_not_called()
        staged.assert_not_called()
        self.assertEqual(self.commands(run), ["build", "validate"])

    def test_stage_only_skips_build_and_validation(self):
        self.args.stage_only = True
        self.args.output = None
        _, staged, run = self.run_execute([LATEST, archived("1.7")])
        staged.assert_called_once()
        run.assert_not_called()

    def test_archive_snapshot_under_a_symlinked_temp_root(self):
        real = self.root / "real"
        real.mkdir()
        alias = self.root / "alias"
        alias.symlink_to(real, target_is_directory=True)

        def stage(entry, args):
            self.assertEqual(args.navigation_root.parent, real)
            self.assertTrue((args.navigation_root / "content/cn/docs/_nav/start.md").is_file())
            return "staged"

        self.args.stage_only = True
        for tmp in (real, alias):
            with self.subTest(tmp=tmp), mock.patch.object(tempfile, "tempdir", str(tmp)):
                self.args.stages = self.root / f"stages-{tmp.name}"
                self.run_execute([LATEST, archived("1.7")], stage=stage)
                self.assertEqual(list(real.iterdir()), [])

    def test_skip_validation_only_builds(self):
        self.args.skip_validation = True
        _, _, run = self.run_execute([LATEST, archived("1.7")])
        self.assertEqual(self.commands(run), ["build"])

    def test_asf_publication_profile_is_forwarded_to_build(self):
        self.args.asf_profile, self.args.asf_whoami = "staging", "asf-site"
        _, _, run = self.run_execute([LATEST])
        build = run.call_args_list[0].args[0]
        self.assertEqual(build[build.index("--asf-profile") + 1], "staging")
        self.assertEqual(build[build.index("--asf-whoami") + 1], "asf-site")

    def test_git_fetches_complete_before_parallel_staging(self):
        events = []
        lock = threading.Lock()

        def ensure(sha, repository, ref):
            with lock:
                events.append(("fetch", sha))

        def stage(entry, _args):
            with lock:
                events.append(("stage", entry["sha"]))
            return "staged"

        entries = [LATEST, archived("1.7"), archived("1.5", "c"), archived("1.3", "d")]
        self.run_execute(entries, stage=stage, ensure=ensure)
        kinds = [kind for kind, _ in events]
        self.assertEqual(kinds, ["fetch"] * 3 + ["stage"] * 3)
        self.assertEqual({sha for kind, sha in events if kind == "fetch"}, {"a" * 40, "c" * 40, "d" * 40})

    def test_overlapping_directories_rejected_before_cleanup(self):
        for stages, cache, output in (
            (self.root / "x", self.root / "x" / "cache", self.root / "site"),
            (self.root / "stages", self.root / "cache", self.root / "cache"),
            (self.root / "site" / "stages", self.root / "cache", self.root / "site"),
        ):
            with self.subTest(stages=stages, cache=cache, output=output):
                self.args.stages, self.args.cache_dir, self.args.output = stages, cache, output
                self.args.plan.write_text(json.dumps({"versions": [LATEST]}))
                with mock.patch.object(build_versions.versioning, "load_resolved_manifest",
                                       return_value={"versions": [LATEST]}), \
                     mock.patch.object(build_versions.versioning, "prepare_output_directory") as prepare:
                    with self.assertRaisesRegex(ValueError, "must not overlap"):
                        build_versions.execute(self.args)
                    prepare.assert_not_called()

    def test_tilde_expansion_cannot_hide_overlap_or_a_symlink(self):
        with mock.patch.dict(build_versions.os.environ, {"HOME": str(self.root)}):
            self.args.stages = Path("~/work/stages")
            self.args.cache_dir = self.root / "work/stages/cache"
            with self.assertRaisesRegex(ValueError, "must not overlap"):
                build_versions.require_disjoint_directories(self.args)
            self.args.cache_dir = Path("~/cache")
            self.args.output = Path("~/cache/site")
            with self.assertRaisesRegex(ValueError, "must not overlap"):
                build_versions.require_disjoint_directories(self.args)
            (self.root / "work").symlink_to(self.root, target_is_directory=True)
            self.args.output = self.root / "out"
            build_versions.require_disjoint_directories(self.args)
            with self.assertRaisesRegex(SystemExit, "symbolic link"):
                build_versions.versioning.prepare_output_directory(self.args.stages, "test")

    def test_navigation_is_frozen_and_checked_against_the_plan(self):
        source = self.root / "source"
        manifest = {"repository": "example", "versions": [LATEST, archived("1.7")]}
        for name in build_versions.version_cache.STAGE_INPUTS:
            path = source / name
            if name.endswith("/_nav"):
                path /= "start.md"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("original")
        entries = build_versions.version_cache.make_plan(source, manifest)["versions"]
        frozen = self.root / "frozen"
        build_versions.freeze_stage_inputs(source, frozen, manifest, entries)
        nav = "content/cn/docs/_nav/start.md"
        (source / nav).write_text("changed")
        self.assertEqual((frozen / nav).read_text(), "original")
        with self.assertRaisesRegex(ValueError, "stage inputs differ"):
            build_versions.freeze_stage_inputs(source, self.root / "changed", manifest, entries)

    def test_hugo_cache_overlap_rejected_before_cleanup(self):
        self.args.plan.write_text(json.dumps({"versions": [LATEST]}))
        for hugo_cache in (self.root / "stages", self.root / "stages" / "hugo",
                           self.root / "site", self.root, self.root / "cache" / "hugo"):
            with self.subTest(hugo_cache=hugo_cache), \
                 mock.patch.dict(build_versions.os.environ, {"HUGO_CACHEDIR": str(hugo_cache)}), \
                 mock.patch.object(build_versions.versioning, "load_resolved_manifest",
                                   return_value={"versions": [LATEST]}), \
                 mock.patch.object(build_versions.versioning, "prepare_output_directory") as prepare, \
                 mock.patch.object(build_versions.subprocess, "run") as run:
                with self.assertRaisesRegex(ValueError, "HUGO_CACHEDIR must not overlap"):
                    build_versions.execute(self.args)
                # prepare_output_directory is the only cleanup path.
                prepare.assert_not_called()
                run.assert_not_called()
        with mock.patch.dict(build_versions.os.environ, {"HUGO_CACHEDIR": str(self.root / "hugo")}), \
             mock.patch.object(build_versions.versioning, "load_resolved_manifest",
                               return_value={"versions": [LATEST]}), \
             mock.patch.object(build_versions.versioning, "prepare_output_directory",
                               side_effect=lambda path, label: path), \
             mock.patch.object(build_versions.subprocess, "run") as run:
            build_versions.execute(self.args)
        self.assertEqual(self.commands(run), ["build", "validate"])

    def test_incomplete_stage_cache_fails_before_cache_can_be_saved(self):
        entries = [LATEST, archived("1.7"), archived("1.5", "c")]
        for index, missing in enumerate(({"1.5"}, {"1.7", "1.5"})):
            with self.subTest(missing=missing):
                self.args.stages = self.root / f"stages-{index}"
                with self.assertRaisesRegex(RuntimeError, "stage cache is incomplete for: "
                                            + ", ".join(v for v in ("1.7", "1.5") if v in missing)):
                    self.run_execute(entries, reusable=lambda cache, entry: entry["id"] not in missing)
        self.args.stage_only, self.args.output = True, None
        self.args.stages = self.root / "stages-only"
        _, _, run = self.run_execute([LATEST, archived("1.7")], reusable=False)
        run.assert_not_called()

    def test_complete_stage_cache_is_checked_with_planned_keys(self):
        seen = []

        def reusable(cache, entry):
            seen.append((cache, entry["id"], entry["stageKey"]))
            return True

        _, _, run = self.run_execute([LATEST, archived("1.7")], reusable=reusable)
        self.assertEqual(self.commands(run), ["build", "validate"])
        # Checked after staging and again after the site validated.
        key = json.loads(self.args.plan.read_text())["versions"][1]["stageKey"]
        self.assertEqual(seen, [(self.args.cache_dir, "1.7", key)] * 2)

    def test_real_cache_receipts_gate_success(self):
        """An empty cache directory can never pass the completeness check."""
        entry = dict(archived("1.7"), stageKey="b" * 64)
        with self.assertRaisesRegex(RuntimeError, "incomplete for: 1.7"):
            build_versions.require_reusable_cache(self.args, [dict(LATEST), entry])
        build_versions.require_reusable_cache(self.args, [dict(LATEST)])

    def test_bounded_workers_collect_failures_and_finish_other_versions(self):
        entries = [LATEST] + [archived(f"1.{i}") for i in range(4)]
        gate = threading.Barrier(2, timeout=5)
        finished = []

        def stage(entry, _args):
            gate.wait()
            finished.append(entry["id"])
            if entry["id"] == "1.0":
                raise RuntimeError("stage failed")
            return "staged"

        with self.assertRaisesRegex(RuntimeError, "failed stages: 1.0"):
            self.run_execute(entries, stage=stage)
        self.assertEqual(sorted(finished), ["1.0", "1.1", "1.2", "1.3"])

    def test_stage_system_exit_is_collected_as_a_failure(self):
        def stage(entry, _args):
            raise SystemExit("stage metadata drift")

        with self.assertRaisesRegex(RuntimeError, "failed stages: 1.7"):
            self.run_execute([LATEST, archived("1.7")], stage=stage)


if __name__ == "__main__":
    unittest.main()
