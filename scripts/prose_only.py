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

"""Allow browser-free builds only for edits to existing Markdown prose."""

import json
import os
from pathlib import Path
import re
import subprocess
import sys

from markdown_blocks import markdown_lines
from versioning import SHA_RE, yaml_frontmatter


def git(*args):
    return subprocess.check_output(["git", *args], encoding="utf-8")


def comparison_base():
    if os.environ["GITHUB_EVENT_NAME"] == "pull_request":
        base = os.environ["PR_BASE_SHA"]
        if SHA_RE.fullmatch(base):
            return git("merge-base", base, "HEAD").strip()
    elif (os.environ["GITHUB_EVENT_NAME"] == "push"
          and os.environ["GITHUB_REF"] == "refs/heads/master"):
        # A cancelled push can leave unpublished changes behind. Compare to the
        # actual production sources, including independently moving archives.
        published = json.loads(git("show", "refs/remotes/origin/asf-site:build-metadata/versions.json"))
        planned = json.loads(Path("resolved/resolved-versions.json").read_text())
        previous = published["versions"]
        current = planned["versions"]
        if (published["schemaVersion"] == 2 and len(previous) == len(current)
                and current[0]["id"] == previous[0]["id"] == "latest"
                and current[0]["sha"] == git("rev-parse", "HEAD").strip()
                and all((a["id"], a["sha"]) == (b["id"], b["sha"])
                        for a, b in zip(previous[1:], current[1:]))):
            return previous[0]["sha"]
    return None


def inspect_page(text):
    """Compare structure and record only high-confidence Markdown diagnostics."""
    front = yaml_frontmatter(text, strict=False)
    if not front or "\x00" in text:
        return None, {}
    offset = text.count("\n", 0, front.end)
    protected = [text[:front.end]]
    issues = {}
    previous = ""
    if "{{" in text:
        return None, {}

    def unclosed(start):
        issues["unclosed code fence"] = [offset + start]

    lines = markdown_lines(text[front.end:], on_unclosed=unclosed)
    for number, (line, in_code) in enumerate(lines, offset + 1):
        if in_code:
            protected.append(line)
            previous = ""
            continue
        # Existing OINK classes such as {.steps} are common on otherwise plain pages.
        if re.fullmatch(r"\s*\{(?:\.[\w-]+\s*)+\}\s*", line):
            protected.append(line)
            previous = ""
            continue
        if re.search(r"<|\{|\b(?:javascript|data|vbscript)\s*:", line, re.I):
            # Markdown inside raw HTML may be literal (for example, in <pre>).
            return None, {}
        if re.match(r"^ {0,3}#{2,6}[^#\s]", line):
            issues.setdefault("missing space after heading marker", []).append(number)
        row = line.strip()
        if re.fullmatch(r"\|(?:[ \t]*:?-+:?[ \t]*\|)+", row):
            if (previous.startswith("|") and previous.endswith("|") and "\\" not in previous
                    and previous.count("|") != row.count("|")):
                issues.setdefault("table header and separator have different widths", []).append(number)
            protected.append(row)
        elif re.match(r"^ {0,3}#{1,6}(?:\s|$)", line) or "[" in line or "]" in line:
            # Headings generate anchors. Links and images can change destinations.
            protected.append(line)
        elif re.fullmatch(r" {0,3}(?:=+|-+)\s*", line):
            protected.append((previous, row))  # Setext headings
        elif markers := re.findall(r"^ {0,3}(?:>|(?:[-+*]|\d{1,9}[.)])(?=\s))|[|`*~]|_{2,}", line):
            protected.append(markers)
        previous = row
    return protected, issues


def page_is_prose(path, before, after):
    old, existing = inspect_page(before)
    new, current = inspect_page(after)
    for message, lines in current.items():
        if len(lines) > len(existing.get(message, [])):
            locations = ", ".join(map(str, lines))
            raise SystemExit(f"{path} (line {locations}): {message}")
    return old is not None and old == new


def prose_only():
    try:
        base = comparison_base()
        if not base or not SHA_RE.fullmatch(base):
            return False
        git("merge-base", "--is-ancestor", base, "HEAD")
        # NUL delimiters preserve unusual paths. Require normal files on both
        # sides and reject additions, removals, mode changes and renames.
        changes = git("diff", "--raw", "-z", "--no-renames", base, "HEAD", "--")
        if not changes:
            return False
        entries = iter(changes.rstrip("\0").split("\0"))
        only_prose = True
        for header, path in zip(entries, entries, strict=True):
            if not re.fullmatch(r"content/(cn|en)/(docs|blog|community|about)/[^\n]+\.md", path):
                only_prose = False
                continue
            if not header.startswith(":100644 100644 ") or not header.endswith(" M"):
                only_prose = False
                if header.startswith(":000000 100644 ") and header.endswith(" A"):
                    page_is_prose(path, "", git("show", f"HEAD:{path}"))
                continue
            # Inspect other modified pages even when a mixed diff already needs browsers.
            if not page_is_prose(path, git("show", f"{base}:{path}"), git("show", f"HEAD:{path}")):
                only_prose = False
        return only_prose
    except (OSError, subprocess.CalledProcessError, ValueError, KeyError, TypeError, IndexError):
        print("Cannot establish a prose-only diff. Running browser tests.", file=sys.stderr)
        return False


if __name__ == "__main__":
    print(f"prose_only={str(prose_only()).lower()}")
