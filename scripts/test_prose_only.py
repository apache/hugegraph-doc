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

from prose_only import browser_mode, git, page_is_prose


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
        metadata.write_text(json.dumps(self.manifest(self.base, schema=2)))
        git("add", str(metadata))
        git("-c", "user.name=CI", "-c", "user.email=ci@example.org", "commit", "-qm", "published")
        git("update-ref", "refs/remotes/origin/asf-site", "HEAD")
        git("reset", "--hard", self.base)
        self.page.write_text(self.original.replace("旧文案", "新文案"))

    def manifest(self, sha, schema=1):
        return {"schemaVersion": schema, "versions": [{"id": "latest", "sha": sha}, self.archive]}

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
        self.assertEqual(browser_mode(), "skip")
        with patch.dict(os.environ, GITHUB_EVENT_NAME="pull_request", PR_BASE_SHA=self.base):
            self.assertEqual(browser_mode(), "skip")
        with patch.dict(os.environ, GITHUB_EVENT_NAME="workflow_dispatch"):
            self.assertEqual(browser_mode(), "block")
        with patch.dict(os.environ, GITHUB_REF="refs/heads/other"):
            self.assertEqual(browser_mode(), "block")

    def test_repository_guides_do_not_override_page_checks(self):
        for name in ("AGENTS.md", "README.md", "contribution.md", "scripts/oink-features.md",
                     "dist/README.md", ".github/PULL_REQUEST_TEMPLATE.md"):
            path = Path(name)
            path.parent.mkdir(exist_ok=True)
            path.write_text("Guide")
            git("add", name)
        self.page.write_text(self.original)
        self.commit()
        self.assertEqual(browser_mode(), "skip")
        self.page.write_text(self.original + "More prose")
        self.commit()
        self.assertEqual(browser_mode(), "skip")
        self.page.write_text(self.original + "## Nomination process\n")
        self.commit()
        self.assertEqual(browser_mode(), "defer")
        with patch.dict(os.environ, GITHUB_EVENT_NAME="pull_request", PR_BASE_SHA=self.base):
            self.assertEqual(browser_mode(), "defer")

    def test_markdown_templates_and_code_still_block_with_guides(self):
        Path("AGENTS.md").write_text("Guide")
        git("add", "AGENTS.md")
        for name in ("layouts/index.md", "scripts/versioning.py", "tests/fixture.md"):
            with self.subTest(name=name):
                path = Path(name)
                path.parent.mkdir(exist_ok=True)
                path.write_text("change")
                git("add", name)
                self.commit()
                self.assertEqual(browser_mode(), "block")
                git("rm", "-q", name)

    def test_unpublished_change_is_included(self):
        Path("script.js").write_text("alert(1)")
        git("add", "script.js")
        self.commit()
        self.page.write_text(self.original + "More prose")
        self.commit()
        self.assertEqual(browser_mode(), "block")

    def test_uncertain_baseline_or_archive_drift(self):
        self.commit()
        self.archive["sha"] = "b" * 40
        self.page.write_text(self.original + "More prose")
        self.commit()
        self.assertEqual(browser_mode(), "block")
        Path("resolved/resolved-versions.json").write_text("invalid")
        self.assertEqual(browser_mode(), "block")

    def test_non_prose_changes(self):
        for text in ["<script>run()</script>", "{{< card >}}", "{.wide}", "[x](javascript:run())",
                     "title: Changed", "print(2)"]:
            with self.subTest(text=text):
                field = "title: Guide" if text.startswith("title") else "print(1)" if text == "print(2)" else "旧文案"
                self.page.write_text(self.original.replace(field, text))
                self.commit()
                self.assertEqual(browser_mode(), "defer")

    def test_new_deleted_renamed_and_executable_files(self):
        new = self.page.with_name("new.md")
        new.write_text(self.original)
        self.commit()
        self.assertEqual(browser_mode(), "defer")
        self.page.unlink()
        self.commit()
        self.assertEqual(browser_mode(), "defer")
        new.unlink()
        self.commit()
        self.assertEqual(browser_mode(), "defer")
        self.page.write_text(self.original + "More prose")
        self.page.chmod(0o755)
        self.commit()
        self.assertEqual(browser_mode(), "block")

    def test_ordinary_edits_keep_fast_path_even_with_existing_issues(self):
        text = self.original + "\n##Legacy\n\n| A | B |\n|---|---|\n| old | example |\n"
        self.assertTrue(page_is_prose(self.page, text, text.replace("old", "new")))
        styled = self.original + "\n{.wide .expand}\n"
        self.assertTrue(page_is_prose(self.page, styled, styled.replace("旧", "新")))
        self.assertFalse(page_is_prose(self.page, styled, styled.replace(".wide", ".cards")))
        html = self.original + "<pre>\n##example\n</pre>\n"
        self.assertFalse(page_is_prose(self.page, self.original, html))
        code = self.original.replace("print(1)", "##Example\n| A | B |\n|---|")
        self.assertTrue(page_is_prose(self.page, code, code.replace("旧", "新")))

    def test_markdown_structure_requires_browsers(self):
        for old, new in [("## Start", "Start"), ("[guide](a)", "[guide](b)"),
                         ("text", "![diagram](x.png)"), ("**bold**", "**bold*"),
                         ("text", "text\n==="), ("text", "- text"), ("text", "> text")]:
            with self.subTest(new=new):
                self.assertFalse(page_is_prose(self.page, self.original + old, self.original + new))

    def test_new_damage_blocks_even_in_a_mixed_diff(self):
        Path("app.js").write_text("console.log(1)")
        git("add", "app.js")
        for body, message in [("##Start", "heading marker"), ("| A | B |\n|---|", "table header"),
                              ("```text\nexample", "unclosed code fence"), ("~~~\ntext", "unclosed code fence")]:
            with self.subTest(body=body):
                self.page.write_text(self.original + "\n" + body)
                self.commit()
                with self.assertRaisesRegex(SystemExit, "guide.md .*line .*" + message):
                    browser_mode()

    def test_component_and_link_context(self):
        for component in ("`Consumer<Client.Builder>`", "<https://example.org>",
                          "{{< release-card >}}", "{{< tabs >}}\ntext\n{{< /tabs >}}",
                          "<div>\ntext\n</div>", '<img src="logo.png">', "<pre>\n##example\n</pre>"):
            with self.subTest(component=component):
                text = self.original + component + "\n\n> - Fix typo [#42](https://example.org/42)\n"
                self.assertTrue(page_is_prose(self.page, text, text.replace("typo", "wording")))
                self.assertFalse(page_is_prose(self.page, text, text.replace("/42)", "/43)")))
                self.assertFalse(page_is_prose(self.page, text, text.replace("> - ", "")))
                self.assertFalse(page_is_prose(self.page, text, text.replace("> - ", "> ")))
                self.assertFalse(page_is_prose(self.page, text, text.replace(component, "")))
                if "text" in component:
                    self.assertFalse(page_is_prose(self.page, text, text.replace("text", "changed")))

    def test_release_note_with_refreshed_navigation_stats(self):
        script = Path("scripts/versioning.py")
        nav = Path("data/docs_nav.json")
        script.parent.mkdir()
        nav.parent.mkdir()
        source = 'header = 1\nDOCS_NAV_EXPECTED_STATS = {\n        "pages": 100,\n}\n'
        script.write_text(source)
        nav.write_text("{}")
        git("add", "data", "scripts")
        base = self.commit()
        with patch.dict(os.environ, GITHUB_EVENT_NAME="pull_request", PR_BASE_SHA=base):
            self.page.write_text(self.original + "New release")
            nav.write_text('{"page": "new"}')
            script.write_text(source.replace("100", "101"))
            git("add", "data", "scripts")
            self.commit()
            self.assertEqual(browser_mode(), "defer")
            script.write_text(source.replace("100", "101") + "run()\n")
            git("add", "scripts")
            self.commit()
            self.assertEqual(browser_mode(), "block")
