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


if __name__ == "__main__":
    unittest.main()
