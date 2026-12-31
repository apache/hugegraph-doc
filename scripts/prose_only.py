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


def protected_content(text):
    front = yaml_frontmatter(text, strict=False)
    if not front or "\x00" in text or "{{" in text:
        return None
    code = []
    for line, in_code in markdown_lines(text[front.end:]):
        if in_code:
            code.append(line)
        elif re.search(r"<|\{|\b(?:javascript|data|vbscript)\s*:", line, re.I):
            # Hugo permits raw HTML. Even an innocent-looking line may be
            # inside a multi-line HTML element or a Markdown attribute block.
            return None
    return text[:front.end], code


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
        for header, path in zip(entries, entries, strict=True):
            if not header.startswith(":100644 100644 ") or not header.endswith(" M"):
                return False
            if not re.fullmatch(r"content/(cn|en)/(docs|blog|community|about)/[^\n]+\.md", path):
                return False
            before = protected_content(git("show", f"{base}:{path}"))
            if before is None or before != protected_content(git("show", f"HEAD:{path}")):
                return False
        return True
    except (OSError, subprocess.CalledProcessError, ValueError, KeyError, TypeError, IndexError):
        print("Cannot establish a prose-only diff. Running browser tests.", file=sys.stderr)
        return False


if __name__ == "__main__":
    print(f"prose_only={str(prose_only()).lower()}")
