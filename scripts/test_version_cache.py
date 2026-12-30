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

import copy
import json
import pathlib
import shutil
import tempfile
import unittest
from unittest import mock

import version_cache as cache
import versioning


class VersionCacheTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = pathlib.Path(self.temporary.name).resolve()
        self.bundle = self.root / "cache"
        self.manifest = {"repository": "https://example.org/docs.git", "versions": [
            {"id": "latest", "sha": "a" * 40, "archived": False},
            {"id": "1.7", "sha": "b" * 40, "archived": True},
            {"id": "1.5", "sha": "c" * 40, "archived": True}]}
        self.write("hugo.yaml", "theme: oink")
        self.write("versions.json", json.dumps(self.manifest))
        self.write("content/en/docs/page.md", "latest body")
        self.write("content/en/docs/_nav/intro.md", "nav")
        self.write("content/cn/docs/_nav/intro.md", "nav")
        self.write("content/en/docs/SUMMARY.md", "summary")
        self.write("content/cn/docs/SUMMARY.md", "summary")
        self.write("data/docs_nav.json", "{}")
        self.write("scripts/versioning.py", "code")
        self.write("scripts/markdown_blocks.py", "code")
        self.write("scripts/oink_module.py", "code")
        self.write("go.mod", "module x")
        self.write("go.sum", "sum")
        self.write("toolchain.json", "{}")

    def write(self, name, value):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(value)
        return path

    def plan(self):
        return cache.make_plan(self.root, self.manifest, self.bundle)

    def stage(self, name="stage", version="1.7", sha="b" * 40):
        self.write(f"{name}/{versioning.STAGE_METADATA}", json.dumps({"id": version, "sha": sha}))
        self.write(f"{name}/content/en/docs/index.md", "page")
        return self.root / name

    def save(self):
        entry = self.plan()["versions"][1]
        cache.record(self.bundle, entry, self.stage())
        return entry

    def test_stage_inputs_cover_navigation_authority_and_staging_code(self):
        self.assertIn("content/en/docs/_nav", cache.STAGE_INPUTS)
        self.assertIn("content/cn/docs/SUMMARY.md", cache.STAGE_INPUTS)
        for path in ("scripts/update_oink.py", "hugo.yaml", "layouts", "assets"):
            self.assertNotIn(path, cache.STAGE_INPUTS)

    def test_stage_inputs_invalidate(self):
        for path in ("scripts/versioning.py", "scripts/markdown_blocks.py", "scripts/oink_module.py",
                     "go.mod", "go.sum", "versions.json", "toolchain.json", "data/docs_nav.json",
                     "content/en/docs/_nav/intro.md", "content/cn/docs/_nav/new/page.md",
                     "content/en/docs/SUMMARY.md", "content/cn/docs/SUMMARY.md"):
            with self.subTest(path=path):
                before = self.plan()
                self.write(path, "changed " + path)
                after = self.plan()
                self.assertNotEqual(before["cacheKey"], after["cacheKey"])
                self.assertNotEqual(before["cachePrefix"], after["cachePrefix"])
                self.assertNotEqual(before["versions"][1]["stageKey"], after["versions"][1]["stageKey"])

    def test_render_only_inputs_do_not_invalidate(self):
        for path in ("scripts/update_oink.py", "scripts/test_versioning.py", "scripts/test_version_cache.py",
                     "layouts/_partials/navbar.html", "assets/css/project.css", "hugo.yaml",
                     "content/en/docs/page.md", "content/en/blog/post.md"):
            with self.subTest(path=path):
                before = self.plan()
                self.write(path, "changed " + path)
                self.assertEqual(before, self.plan())

    def test_python_version_invalidates(self):
        before = self.plan()
        with mock.patch.object(cache.platform, "python_version", return_value="3.99.0"):
            after = self.plan()
        self.assertNotEqual(before["cacheKey"], after["cacheKey"])
        self.assertNotEqual(before["cachePrefix"], after["cachePrefix"])

    def test_latest_sha_does_not_invalidate_history(self):
        before = self.plan()
        self.manifest["versions"][0]["sha"] = "d" * 40
        after = self.plan()
        self.assertEqual(before["cacheKey"], after["cacheKey"])
        self.assertEqual(before["versions"][1:], after["versions"][1:])
        self.assertNotIn("stageKey", after["versions"][0])
        self.assertNotIn("reusable", after["versions"][0])

    def test_history_sha_only_invalidates_corresponding_version(self):
        before = self.plan()
        self.manifest["versions"][1]["sha"] = "d" * 40
        after = self.plan()
        self.assertNotEqual(before["versions"][1]["stageKey"], after["versions"][1]["stageKey"])
        self.assertEqual(before["versions"][2], after["versions"][2])
        self.assertNotEqual(before["cacheKey"], after["cacheKey"])
        self.assertEqual(before["cachePrefix"], after["cachePrefix"])
        self.assertTrue(after["cacheKey"].startswith(after["cachePrefix"]))

    def test_compatible_bundle_only_reuses_unchanged_history(self):
        self.save()
        before = self.plan()
        self.manifest["versions"][2]["sha"] = "d" * 40
        after = self.plan()
        self.assertEqual(before["cachePrefix"], after["cachePrefix"])
        self.assertTrue(after["versions"][1]["reusable"])
        self.assertFalse(after["versions"][2]["reusable"])

    def test_staging_code_change_rejects_a_previously_valid_stage(self):
        self.save()
        self.assertTrue(self.plan()["versions"][1]["reusable"])
        self.write("scripts/versioning.py", "new staging code")
        self.assertFalse(self.plan()["versions"][1]["reusable"])

    def test_cache_round_trip_and_missing(self):
        self.assertFalse(self.plan()["versions"][1]["reusable"])
        entry = self.save()
        self.assertTrue(self.plan()["versions"][1]["reusable"])
        self.assertTrue(cache.restore(self.bundle, entry, self.root / "restored"))
        self.assertEqual((self.root / "restored/content/en/docs/index.md").read_text(), "page")
        with self.assertRaises(ValueError):
            cache.restore(self.bundle, entry, self.root / "restored")
        self.assertFalse(cache.restore(self.bundle, self.plan()["versions"][2], self.root / "other"))

    def test_cache_cli_copy_cannot_recurse_into_its_input(self):
        entry = self.save()
        stage = self.root / "stage"
        with self.assertRaisesRegex(ValueError, "must not overlap"):
            cache.record(stage / "cache", entry, stage)
        with self.assertRaisesRegex(ValueError, "must not overlap"):
            cache.restore(self.bundle, entry, cache.version_directory(self.bundle, entry) / "stage/output")
        self.assertFalse((stage / "cache").exists())
        self.assertTrue(cache.reusable(self.bundle, entry))

    def test_corruption_and_receipt_mismatch_are_misses(self):
        entry = self.save()
        slot = cache.version_directory(self.bundle, entry)
        cached = slot / "stage/content/en/docs/index.md"
        cached.write_text("corrupt")
        self.assertFalse(cache.reusable(self.bundle, entry))
        cached.write_text("page")
        self.assertTrue(cache.reusable(self.bundle, entry))
        self.assertFalse(cache.reusable(self.bundle, dict(entry, stageKey="wrong")))
        (slot / "receipt.json").write_text("invalid json")
        self.assertFalse(cache.reusable(self.bundle, entry))

    def test_stage_without_metadata_is_a_miss_and_not_recorded(self):
        entry = self.save()
        (cache.version_directory(self.bundle, entry) / "stage" / versioning.STAGE_METADATA).unlink()
        self.assertFalse(cache.reusable(self.bundle, entry))
        bare = self.root / "bare"
        bare.mkdir()
        with self.assertRaises(ValueError):
            cache.record(self.bundle, entry, bare)

    def test_latest_is_never_cached(self):
        latest = self.plan()["versions"][0]
        self.assertFalse(cache.reusable(self.bundle, latest))
        with self.assertRaises(ValueError):
            cache.record(self.bundle, latest, self.stage())

    def test_symlink_and_traversal_rejected(self):
        entry = self.save()
        (cache.version_directory(self.bundle, entry) / "stage/link").symlink_to(self.root / "hugo.yaml")
        self.assertFalse(cache.reusable(self.bundle, entry))
        for version in ("../outside", "/tmp/outside", "..", "."):
            with self.subTest(version=version), self.assertRaises(ValueError):
                cache.version_directory(self.bundle, dict(entry, id=version))
        for key in ("", "x" * 64, "../outside", "a" * 63, None):
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "stage key"):
                cache.record(self.bundle, dict(entry, stageKey=key), self.stage())

    def test_plan_treats_symlink_cache_slot_as_miss_without_touching_target(self):
        entry = self.save()
        original = self.bundle / "1.7"
        target = self.root / "external"
        original.rename(target)
        original.symlink_to(target, target_is_directory=True)
        before = cache.snapshot(target)
        self.assertFalse(self.plan()["versions"][1]["reusable"])
        self.assertFalse(cache.restore(self.bundle, entry, self.root / "restored"))
        with self.assertRaises(ValueError):
            cache.record(self.bundle, entry, self.stage())
        self.assertEqual(before, cache.snapshot(target))
        self.assertTrue(original.is_symlink())

    def test_source_symlink_rejected(self):
        (self.root / "data/docs_nav.json").unlink()
        (self.root / "data/docs_nav.json").symlink_to(self.root / "hugo.yaml")
        with self.assertRaises(ValueError):
            self.plan()

    def test_wrong_stage_metadata_is_not_recorded(self):
        entry = self.save()
        for metadata in ({"id": "1.5", "sha": "b" * 40}, {"id": "1.7", "sha": "d" * 40}):
            with self.subTest(metadata=metadata):
                self.write(f"stage/{versioning.STAGE_METADATA}", json.dumps(metadata))
                with self.assertRaises(ValueError):
                    cache.record(self.bundle, entry, self.root / "stage")
                self.assertTrue(cache.reusable(self.bundle, entry))

    def test_unarchived_version_need_not_be_named_latest(self):
        self.manifest["versions"][0]["id"] = "current"
        before = self.plan()
        self.manifest["versions"][0]["sha"] = "d" * 40
        after = self.plan()
        self.assertEqual(before["cacheKey"], after["cacheKey"])
        self.assertNotIn("stageKey", after["versions"][0])

    def test_expected_plan_accepts_subset_and_rejects_input_mismatch(self):
        expected = self.plan()
        self.manifest["include"] = [self.manifest["versions"][1]]
        cache.verify_expected_plan(self.plan(), expected)
        self.write("content/en/docs/SUMMARY.md", "changed")
        with self.assertRaisesRegex(ValueError, "stage inputs differ"):
            cache.verify_expected_plan(self.plan(), expected)
        with self.assertRaises(ValueError):
            cache.verify_expected_plan({"versions": [{"id": "unknown", "stageKey": "k"}]}, expected)
        expected["versions"].append(expected["versions"][0])
        with self.assertRaisesRegex(ValueError, "duplicate"):
            cache.verify_expected_plan({"versions": []}, expected)

    def test_selection_is_honored_and_ids_are_safe(self):
        self.manifest["include"] = [copy.deepcopy(self.manifest["versions"][0])]
        self.assertEqual([e["id"] for e in self.plan()["versions"]], ["latest"])
        self.manifest["include"] = [dict(self.manifest["versions"][1], id="../outside")]
        with self.assertRaises(ValueError):
            self.plan()

    def test_record_skips_reusable_and_tolerates_concurrent_peer(self):
        entry = self.save()
        stage = self.stage()
        with mock.patch.object(cache.shutil, "copytree") as copytree:
            cache.record(self.bundle, entry, stage)
        copytree.assert_not_called()

        # Replacing a corrupt slot moves it aside instead of deleting destination in place.
        destination = cache.version_directory(self.bundle, entry)
        peer = self.root / "peer"
        shutil.copytree(destination, peer)
        (destination / "receipt.json").write_text("corrupt")
        removed = []
        real_rmtree = cache.shutil.rmtree

        def track_rmtree(path, *args, **kwargs):
            removed.append(pathlib.Path(path))
            return real_rmtree(path, *args, **kwargs)

        with mock.patch.object(cache.shutil, "rmtree", side_effect=track_rmtree):
            cache.record(self.bundle, entry, stage)
        self.assertNotIn(destination, removed)
        self.assertTrue(cache.reusable(self.bundle, entry))

        # A peer populating destination concurrently during final rename is tolerated.
        (destination / "receipt.json").write_text("corrupt")
        real_rename = pathlib.Path.rename

        def raced_rename(path_self, target):
            if target == destination:
                real_rename(peer, target)
                raise FileExistsError("peer already populated destination")
            return real_rename(path_self, target)

        with mock.patch.object(pathlib.Path, "rename", raced_rename):
            cache.record(self.bundle, entry, stage)
        self.assertTrue(cache.reusable(self.bundle, entry))
        self.assertFalse(peer.exists())

    def test_different_keys_for_one_release_remain_independently_restorable(self):
        first = self.save()
        self.write("data/docs_nav.json", "changed")
        second = self.plan()["versions"][1]
        stage = self.stage("other-stage")
        (stage / "content/en/docs/index.md").write_text("other")
        cache.record(self.bundle, second, stage)
        for name, entry, expected in [("one", first, "page"), ("two", second, "other")]:
            output = self.root / name
            self.assertTrue(cache.reusable(self.bundle, entry))
            self.assertTrue(cache.restore(self.bundle, entry, output))
            self.assertEqual((output / "content/en/docs/index.md").read_text(), expected)

    def test_record_rejects_changed_copy_and_keeps_prior_slot(self):
        entry = self.save()
        stage = self.stage("replacement")
        (stage / "content/en/docs/index.md").write_text("replacement")
        old = cache.reusable_digest(self.bundle, entry)
        copytree = shutil.copytree

        def changed_copy(source, target, **kwargs):
            with mock.patch.object(shutil, "copytree", copytree):
                copytree(source, target, **kwargs)
            (target / "content/en/docs/index.md").write_text("changed during copy")

        with mock.patch.object(shutil, "copytree", side_effect=changed_copy):
            with self.assertRaisesRegex(ValueError, "stage changed"):
                cache.record(self.bundle, entry, stage)
        self.assertEqual(cache.reusable_digest(self.bundle, entry), old)

    def test_record_propagates_publish_failure_and_restores_old_slot(self):
        entry = self.save()
        slot = cache.version_directory(self.bundle, entry)
        before = cache.snapshot(slot)
        stage = self.stage("replacement")
        (stage / "content/en/docs/index.md").write_text("replacement")
        rename = pathlib.Path.rename

        def fail_publish(source, target):
            if source.name == "version" and target == slot:
                raise OSError("cannot publish")
            return rename(source, target)

        with mock.patch.object(pathlib.Path, "rename", fail_publish):
            with self.assertRaisesRegex(OSError, "cannot publish"):
                cache.record(self.bundle, entry, stage)
        self.assertEqual(cache.snapshot(slot), before)
        self.assertTrue(cache.reusable(self.bundle, entry))

    def test_failed_record_accepts_matching_peer_during_rollback(self):
        entry = self.save()
        slot = cache.version_directory(self.bundle, entry)
        peer = self.root / "peer"
        shutil.copytree(slot, peer)
        (slot / "receipt.json").write_text("invalid")
        rename = pathlib.Path.rename

        def peer_wins(source, target):
            if target == slot:
                if source.name == "version":
                    raise OSError("cannot publish")
                rename(peer, slot)
            return rename(source, target)

        with mock.patch.object(pathlib.Path, "rename", peer_wins):
            cache.record(self.bundle, entry, self.stage())
        self.assertTrue(cache.reusable(self.bundle, entry))
        self.assertFalse(peer.exists())
        self.assertEqual(list(slot.parent.iterdir()), [slot])

    def test_double_rename_failure_preserves_previous_slot_for_recovery(self):
        entry = self.save()
        slot = cache.version_directory(self.bundle, entry)
        before = cache.snapshot(slot)
        replacement = self.stage("replacement")
        (replacement / "content/en/docs/index.md").write_text("replacement")
        rename = pathlib.Path.rename

        def cannot_publish_or_restore(source, target):
            if target == slot:
                raise OSError("disk failure")
            return rename(source, target)

        with mock.patch.object(pathlib.Path, "rename", cannot_publish_or_restore):
            with self.assertRaisesRegex(OSError, "previous slot retained") as error:
                cache.record(self.bundle, entry, replacement)
        backup, = slot.parent.glob("record-*/replaced")
        self.assertIn(str(backup), str(error.exception))
        self.assertEqual(cache.snapshot(backup), before)

    def test_losing_restore_never_removes_the_winner(self):
        entry = self.save()
        output = self.root / "winner"
        copytree = shutil.copytree

        def race(source, target, **kwargs):
            with mock.patch.object(shutil, "copytree", copytree):
                self.assertTrue(cache.restore(self.bundle, entry, output))
                (output / "peer-marker").touch()
                return copytree(source, target, **kwargs)

        with mock.patch.object(shutil, "copytree", side_effect=race):
            self.assertFalse(cache.restore(self.bundle, entry, output))
        self.assertTrue((output / "peer-marker").is_file())
        self.assertEqual((output / "content/en/docs/index.md").read_text(), "page")
        self.assertEqual(list(self.root.glob("restore-*")), [])

    def test_record_replaces_self_consistent_receipt_with_different_digest(self):
        entry = self.save()
        refreshed = self.stage("stage-refreshed")
        (refreshed / "content/en/docs/index.md").write_text("refreshed page")
        cache.record(self.bundle, entry, refreshed)
        self.assertTrue(cache.reusable(self.bundle, entry))
        self.assertEqual(
            (cache.version_directory(self.bundle, entry) / "stage/content/en/docs/index.md").read_text(),
            "refreshed page",
        )

    def test_restore_rejects_concurrent_swap_and_cleans_output(self):
        entry = self.save()
        other_stage = self.stage("other-stage")
        (other_stage / "content/en/docs/index.md").write_text("other worktree")
        output = self.root / "restored-raced"
        real_copytree = cache.shutil.copytree

        def swapped_copytree(_src, dst, *args, **kwargs):
            with mock.patch.object(cache.shutil, "copytree", real_copytree):
                return real_copytree(other_stage, dst, *args, **kwargs)

        with mock.patch.object(cache.shutil, "copytree", side_effect=swapped_copytree):
            self.assertFalse(cache.restore(self.bundle, entry, output))
        self.assertFalse(output.exists())

        # OSError during copytree also cleans up any partial output and returns False.
        def failing_copytree(_src, dst, *args, **kwargs):
            pathlib.Path(dst).mkdir(parents=True, exist_ok=True)
            raise FileNotFoundError("slot replaced mid-copy")

        with mock.patch.object(cache.shutil, "copytree", side_effect=failing_copytree):
            self.assertFalse(cache.restore(self.bundle, entry, output))
        self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
