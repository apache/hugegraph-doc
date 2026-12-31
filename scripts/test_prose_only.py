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

import contextlib
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from prose_only import git, prose_only


class ProseTest(unittest.TestCase):
    def setUp(self):
        self.enterContext(contextlib.chdir(self.enterContext(tempfile.TemporaryDirectory())))
        self.enterContext(patch.dict(os.environ, GITHUB_EVENT_NAME="push", GITHUB_REF="refs/heads/master"))
        git("init", "-q", "-b", "master")
        self.page = Path("content/cn/docs/guide.md")
        self.page.parent.mkdir(parents=True)
        self.original = "---\ntitle: Guide\n---\n旧文案\n\n```python\nprint(1)\n```\n"
        self.page.write_text(self.original)
        self.base = self.commit()
        self.archive = {"id": "1.7", "sha": "a" * 40}
        metadata = Path("build-metadata/versions.json")
        metadata.parent.mkdir()
        metadata.write_text(json.dumps(self.manifest(self.base)))
        git("add", str(metadata))
        git("-c", "user.name=CI", "-c", "user.email=ci@example.org", "commit", "-qm", "published")
        git("update-ref", "refs/remotes/origin/asf-site", "HEAD")
        git("reset", "--hard", self.base)
        self.page.write_text(self.original.replace("旧文案", "新文案"))

    def manifest(self, sha):
        return {"schemaVersion": 2, "versions": [{"id": "latest", "sha": sha}, self.archive]}

    def commit(self):
        git("add", "-A", "content")
        git("-c", "user.name=CI", "-c", "user.email=ci@example.org", "commit", "-qm", "edit")
        sha = git("rev-parse", "HEAD").strip()
        if hasattr(self, "archive"):
            Path("resolved").mkdir(exist_ok=True)
            Path("resolved/resolved-versions.json").write_text(json.dumps(self.manifest(sha)))
        return sha

    def test_body_only_on_push_and_pr(self):
        self.commit()
        self.assertTrue(prose_only())
        with patch.dict(os.environ, GITHUB_EVENT_NAME="pull_request", PR_BASE_SHA=self.base):
            self.assertTrue(prose_only())
        with patch.dict(os.environ, GITHUB_EVENT_NAME="workflow_dispatch"):
            self.assertFalse(prose_only())
        with patch.dict(os.environ, GITHUB_REF="refs/heads/other"):
            self.assertFalse(prose_only())

    def test_unpublished_change_is_included(self):
        Path("script.js").write_text("alert(1)")
        git("add", "script.js")
        self.commit()
        self.page.write_text(self.original + "More prose")
        self.commit()
        self.assertFalse(prose_only())

    def test_uncertain_baseline_or_archive_drift(self):
        self.commit()
        self.archive["sha"] = "b" * 40
        self.page.write_text(self.original + "More prose")
        self.commit()
        self.assertFalse(prose_only())
        Path("resolved/resolved-versions.json").write_text("invalid")
        self.assertFalse(prose_only())

    def test_non_prose_changes(self):
        for text in ["<script>run()</script>", "{{< card >}}", "{.wide}", "[x](javascript:run())",
                     "title: Changed", "print(2)"]:
            with self.subTest(text=text):
                field = "title: Guide" if text.startswith("title") else "print(1)" if text == "print(2)" else "旧文案"
                self.page.write_text(self.original.replace(field, text))
                self.commit()
                self.assertFalse(prose_only())

    def test_new_deleted_renamed_and_executable_files(self):
        new = self.page.with_name("new.md")
        new.write_text(self.original)
        self.commit()
        self.assertFalse(prose_only())
        self.page.unlink()
        self.commit()
        self.assertFalse(prose_only())
        new.unlink()
        self.commit()
        self.assertFalse(prose_only())
        self.page.write_text(self.original + "More prose")
        self.page.chmod(0o755)
        self.commit()
        self.assertFalse(prose_only())
