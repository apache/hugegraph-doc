#!/usr/bin/env python3
#
# Licensed to the Apache Software Foundation (ASF) under one or more
# contributor license agreements. See the NOTICE file distributed with
# this work for additional information regarding copyright ownership.
# The ASF licenses this file to You under the Apache License, Version 2.0.

import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import capture_oink_evidence as evidence


class CaptureEvidenceTest(unittest.TestCase):
    def test_nearest_pin_transition_survives_followup_and_go_only_commits(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            env = dict(os.environ, GIT_AUTHOR_NAME="Fixture", GIT_AUTHOR_EMAIL="fixture@example.test",
                       GIT_COMMITTER_NAME="Fixture", GIT_COMMITTER_EMAIL="fixture@example.test")

            def git(*args):
                return subprocess.check_output(["git", *args], cwd=root, env=env, text=True).strip()

            git("init", "--quiet")

            def commit(version, go="1.27.4", comment=""):
                (root / "go.mod").write_text("module github.com/apache/hugegraph-doc\n\ngo " + go +
                                             "\n\nrequire github.com/pgsty/oink " + version + "\n" + comment)
                git("add", "go.mod")
                git("commit", "--quiet", "--allow-empty", "-m", "fixture")
                return git("rev-parse", "HEAD")

            base = commit("v1.5.1")
            commit("v1.6.0")
            before = commit("v1.6.0")  # Latest fix immediately before the upgrade.
            upgraded = commit("v1.8.0")
            commit("v1.8.0", "1.27.5")
            head = commit("v1.8.0", "1.27.5", "// formatting-only change\n")
            self.assertEqual(evidence.comparison(root, base),
                             {"baseHead": before, "head": head, "from": "v1.6.0", "to": "v1.8.0"})
            self.assertIsNone(evidence.comparison(root, upgraded))
            with self.assertRaisesRegex(ValueError, "immutable"):
                evidence.comparison(root, "master")
            # A target branch can advance without this documentation branch
            # rebasing; that must not recapture an unrelated historical upgrade.
            git("checkout", "--quiet", "--detach", before)
            (root / "README.md").write_text("Documentation-only change\n")
            git("add", "README.md")
            git("commit", "--quiet", "-m", "documentation")
            documentation = git("rev-parse", "HEAD")
            self.assertIsNone(evidence.comparison(root, head))
            feature = commit("v1.7.0")
            self.assertEqual(evidence.comparison(root, head),
                             {"baseHead": documentation, "head": feature, "from": "v1.6.0", "to": "v1.7.0"})

    def test_failed_capture_retains_failure_without_accepting_upgrade(self):
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory) / "evidence"
            selected = {"baseHead": "a" * 40, "head": "b" * 40, "from": "v1.6.0", "to": "v1.8.0"}
            pins = {"hugo": "0.170.1", "go": "1.27.4"}
            with patch.object(evidence, "load_toolchain", return_value=pins), \
                 patch.object(evidence.upgrade, "check_toolchain", return_value=pins), \
                 patch.object(evidence.upgrade, "capture_before", side_effect=ValueError("browser unavailable")), \
                 patch.object(evidence.upgrade, "capture_after") as after:
                with self.assertRaisesRegex(ValueError, "browser unavailable"):
                    evidence.capture(work, selected)
                after.assert_not_called()
            report = json.loads((work / "review.json").read_text())
            self.assertEqual(report["status"], "failed")
            self.assertEqual(report["mode"], "ci-evidence-only")
            self.assertEqual(report["baseHead"], selected["baseHead"])
            self.assertNotIn("validationCompleted", report)
            self.assertIsNone(evidence.upgrade.ACTIVE_WORK)
            with self.assertRaisesRegex(ValueError, "never overwritten"):
                evidence.capture(work, selected)

    def test_capture_rejects_different_go_pins_before_any_capture(self):
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory) / "evidence"
            selected = {"baseHead": "a" * 40, "head": "b" * 40, "from": "v1.6.0", "to": "v1.8.0"}
            baseline = {"hugo": "0.170.1", "go": "1.27.3"}
            current = {"hugo": "0.170.1", "go": "1.27.4"}
            with patch.object(evidence, "load_toolchain", side_effect=[baseline, current]), \
                 patch.object(evidence.upgrade, "check_toolchain") as check, \
                 patch.object(evidence.upgrade, "capture_before") as before, \
                 patch.object(evidence.upgrade, "capture_after") as after:
                with self.assertRaisesRegex(ValueError, "matching Go pins"):
                    evidence.capture(work, selected)
                check.assert_not_called()
                before.assert_not_called()
                after.assert_not_called()
            report = json.loads((work / "review.json").read_text())
            self.assertEqual(report["status"], "failed")
            self.assertEqual(report["mode"], "ci-evidence-only")
            self.assertEqual(report["baseHead"], selected["baseHead"])
            self.assertIn("baseline needs Go 1.27.3; current needs Go 1.27.4", report["error"])
            self.assertNotIn("before", report)
            self.assertNotIn("after", report)
            self.assertNotIn("validationCompleted", report)
            self.assertIsNone(evidence.upgrade.ACTIVE_WORK)
            self.assertIsNone(evidence.upgrade.BROWSER_DEPENDENCIES)

    def test_capture_rejects_source_changes_during_before_or_after(self):
        for phase in ("before", "after"):
            for change in ("tracked", "untracked", "commit"):
                with self.subTest(phase=phase, change=change), tempfile.TemporaryDirectory() as directory:
                    root = Path(directory) / "site"
                    root.mkdir()
                    env = dict(os.environ, GIT_AUTHOR_NAME="Fixture", GIT_AUTHOR_EMAIL="fixture@example.test",
                               GIT_COMMITTER_NAME="Fixture", GIT_COMMITTER_EMAIL="fixture@example.test")

                    def git(*args):
                        return subprocess.check_output(["git", *args], cwd=root, env=env, text=True).strip()

                    git("init", "--quiet")
                    (root / "content").mkdir()
                    (root / "content/index.md").write_text("Original content\n")
                    (root / ".gitignore").write_text("static/resources/\n")
                    git("add", ".")
                    git("commit", "--quiet", "-m", "fixture")
                    head = git("rev-parse", "HEAD")
                    selected = {"baseHead": head, "head": head, "from": "v1.6.0", "to": "v1.8.0"}
                    work = Path(directory) / "evidence"

                    def mutate(_):
                        path = root / ("static/resources/extra.css" if change == "untracked" else "content/index.md")
                        path.parent.mkdir(parents=True, exist_ok=True)
                        path.write_text("Changed during capture\n")
                        if change == "commit":
                            git("add", ".")
                            git("commit", "--quiet", "-m", "concurrent change")

                    pins = {"hugo": "0.170.1", "go": "1.27.4"}
                    with patch.object(evidence.upgrade, "ROOT", root), \
                         patch.object(evidence, "load_toolchain", return_value=pins), \
                         patch.object(evidence.upgrade, "check_toolchain", return_value=pins), \
                         patch.object(evidence.upgrade, "capture_before", side_effect=mutate if phase == "before" else None), \
                         patch.object(evidence.upgrade, "capture_after", side_effect=mutate if phase == "after" else None) as after, \
                         patch.object(evidence.upgrade, "performance_comparison", return_value={}):
                        with self.assertRaisesRegex(ValueError, "requires committed sources"):
                            evidence.capture(work, selected)
                    self.assertEqual(after.call_count, int(phase == "after"))
                    report = json.loads((work / "review.json").read_text())
                    self.assertEqual(report["status"], "failed")
                    self.assertEqual(report["head"], head)
                    self.assertNotIn("acceptance", report)
                    self.assertIsNone(evidence.upgrade.ACTIVE_WORK)

    def test_capture_rejects_untracked_inputs_but_allows_ci_outputs(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "site"
            root.mkdir()
            env = dict(os.environ, GIT_AUTHOR_NAME="Fixture", GIT_AUTHOR_EMAIL="fixture@example.test",
                       GIT_COMMITTER_NAME="Fixture", GIT_COMMITTER_EMAIL="fixture@example.test")

            def git(*args):
                return subprocess.check_output(["git", *args], cwd=root, env=env, text=True).strip()

            git("init", "--quiet")
            git("config", "core.quotePath", "true")
            ignores = (evidence.upgrade.ROOT / ".gitignore").read_text()
            (root / ".gitignore").write_text(ignores)
            git("add", ".gitignore")
            git("commit", "--quiet", "-m", "fixture")
            with patch.object(evidence.upgrade, "ROOT", root):
                evidence.require_committed_sources(git("rev-parse", "HEAD"))
            for name in ("public-site/index.html", "tests/e2e/node_modules/package/index.js",
                         "resources/generated.css", "content/en/.DS_Store", "content/cn/中文/.DS_Store",
                         "content/en/line\nbreak/.DS_Store"):
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("CI or ignored output")
            selected = {"baseHead": "a" * 40, "head": git("rev-parse", "HEAD"), "from": "v1.6.0", "to": "v1.8.0"}
            output = Path(directory) / "evidence"
            with patch.object(evidence.upgrade, "ROOT", root), \
                 patch.object(evidence, "comparison", return_value=selected), \
                 patch.object(evidence, "capture") as capture, \
                 patch("sys.argv", ["capture", "--pr-base", "a" * 40, "--output", str(output)]):
                evidence.main()
                capture.assert_called_once_with(output.resolve(), selected)
                capture.reset_mock()
                target = Path(directory) / "untouched"
                target.mkdir()
                alias = Path(directory) / "alias"
                alias.symlink_to(target, target_is_directory=True)
                for unsafe, error in ((root / "static/evidence", "outside every Git checkout"),
                                      (alias, "symbolic link"), (alias / "evidence", "symbolic link")):
                    with self.subTest(output=unsafe), \
                         patch("sys.argv", ["capture", "--pr-base", "a" * 40, "--output", str(unsafe)]), \
                         self.assertRaisesRegex(ValueError, error):
                        evidence.main()
                    capture.assert_not_called()
                self.assertEqual(list(target.iterdir()), [])
                self.assertFalse((root / "static/evidence").exists())
                for name in ("content/en/untracked.md", "assets/css/untracked.css", "static/resources/extra.css", "static/.DS_Store",
                             "content/cn/中文/page.md", "content/en/line\nbreak/page.md", "content/en/.DS_Store\n",
                             "static/中文/.DS_Store"):
                    with self.subTest(input=name):
                        path = root / name
                        path.parent.mkdir(parents=True, exist_ok=True)
                        path.write_text("Uncommitted build input")
                        self.assertEqual(git("diff", "--name-only", "HEAD"), "")
                        if name.startswith("static/"):
                            git("check-ignore", "--quiet", name)
                        with self.assertRaisesRegex(ValueError, "requires committed sources"):
                            evidence.main()
                        capture.assert_not_called()
                        path.unlink()
                # Preserve the broader tracked-file gate, including staged edits.
                (root / ".gitignore").write_text(ignores + "\nextra-ignore\n")
                for staged in (False, True):
                    if staged:
                        git("add", ".gitignore")
                    with self.subTest(staged=staged), self.assertRaisesRegex(ValueError, "requires committed sources"):
                        evidence.main()
                    capture.assert_not_called()
                self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
