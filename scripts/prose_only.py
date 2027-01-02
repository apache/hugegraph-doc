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

"""Decide whether browsers run before publication, after it, or not at all."""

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
    # Compare component content, including inner lines, without disqualifying
    # prose elsewhere on the page. Unknown multiline markup defers to browsers.
    closers = []
    paired = set(re.findall(r"\{\{[<%]\s*/([\w-]+)", text))

    def unclosed(start):
        issues["unclosed code fence"] = [offset + start]

    lines = markdown_lines(text[front.end:], on_unclosed=unclosed)
    for number, (line, in_code) in enumerate(lines, offset + 1):
        if in_code:
            protected.append(line)
            previous = ""
            continue
        if closers or "<" in line or "{" in line:
            protected.append(line)
            previous = ""
            markup = re.sub(r"`[^`\n]*`|<https?://[^>]+>", "", line, flags=re.I)
            if closers and closers[-1] in markup.lower():
                closers.pop()
                continue
            if ("{{" in markup and "}}" not in markup) or ("<" in markup and ">" not in markup):
                return None, {}
            for name in re.findall(r"\{\{[<%]\s*([\w-]+)", markup):
                if name in paired and f"/{name} " not in markup:
                    closers.append(f"/{name.lower()} ")
            # Preserve raw HTML bodies as well as opening tags and attributes.
            html = re.sub(r"\{\{.*?\}\}", "", markup.lower())
            if "<!--" in html and "-->" not in html:
                closers.append("-->")
            for name in re.findall(r"<([a-z][\w-]*)\b", html):
                if name not in {"br", "hr", "img", "input", "source", "wbr"} and f"</{name}>" not in html:
                    closers.append(f"</{name}>")
            continue
        if re.search(r"\b(?:javascript|data|vbscript)\s*:", line, re.I):
            return None, {}
        if re.match(r"^ {0,3}#{2,6}[^#\s]", line):
            issues.setdefault("missing space after heading marker", []).append(number)
        row = line.strip()
        if re.fullmatch(r"\|(?:[ \t]*:?-+:?[ \t]*\|)+", row):
            if (previous.startswith("|") and previous.endswith("|") and "\\" not in previous
                    and previous.count("|") != row.count("|")):
                issues.setdefault("table header and separator have different widths", []).append(number)
            protected.append(row)
        elif re.match(r"^ {0,3}#{1,6}(?:\s|$)", line):
            # Headings generate anchors.
            protected.append(line)
        elif re.fullmatch(r" {0,3}(?:=+|-+)\s*", line):
            protected.append((previous, row))  # Setext headings
        else:
            # Keep list and quote prefixes even on release notes ending in a PR link.
            prefix = re.match(r"^(?: {0,3}>[ \t]?)*(?: {0,3}(?:[-+*]|\d{1,9}[.)])(?=\s))?", line)[0]
            markers = re.findall(r"[|`*~]|_{2,}", line)
            links = re.findall(r"!?\[[^\[\]]*\]\([^()]*\)", line)
            if len(links) != line.count("[") or len(links) != line.count("]"):
                protected.append(line)
            elif prefix or links or markers:
                protected.append((prefix, links, markers))
        previous = row
    return (None if closers else protected), issues


def page_is_prose(path, before, after):
    old, existing = inspect_page(before)
    new, current = inspect_page(after)
    for message, lines in current.items():
        if len(lines) > len(existing.get(message, [])):
            locations = ", ".join(map(str, lines))
            raise SystemExit(f"{path} (line {locations}): {message}")
    return old is not None and old == new


def navigation_stats_only(before, after):
    """Only literal counts and fingerprints in the pinned navigation table may vary."""
    def mask(source):
        prefix, marker, tail = source.partition("\nDOCS_NAV_EXPECTED_STATS = {\n")
        stats, end, suffix = tail.partition("\n}\n")
        if not marker or not end:
            return None
        stats = re.sub(r'(?m)^(        "(?:pages|removed)": )\d+,$', r'\1N,', stats)
        stats = re.sub(r'(?m)^(        "treeSha256": )"[0-9a-f]{64}",$', r'\1HASH,', stats)
        return prefix, stats, suffix

    old = mask(before)
    return old is not None and old == mask(after)


# These guides are not Hugo inputs. Markdown under layouts/ can be a template.
REPOSITORY_GUIDES = {"AGENTS.md", "README.md", "contribution.md", ".github/PULL_REQUEST_TEMPLATE.md"}


def browser_mode():
    try:
        base = comparison_base()
        if not base or not SHA_RE.fullmatch(base):
            return "block"
        git("merge-base", "--is-ancestor", base, "HEAD")
        changes = git("diff", "--raw", "-z", "--no-renames", base, "HEAD", "--")
        if not changes:
            return "block"
        entries = iter(changes.rstrip("\0").split("\0"))
        pages = set()
        other = set()
        only_prose = True
        for header, path in zip(entries, entries, strict=True):
            old, new, _, _, status = header[1:].split()
            if (old, new, status) not in {("100644", "100644", "M"), ("000000", "100644", "A"),
                                         ("100644", "000000", "D")}:
                return "block"
            if path in REPOSITORY_GUIDES or re.fullmatch(r"(?:scripts|dist)/[^/\n]+\.md", path):
                continue
            if not re.fullmatch(r"content/(cn|en)/(docs|blog|community|about)/[^\n]+\.md", path):
                other.add(path if status == "M" else "non-modification")
                continue
            pages.add(path)
            before = git("show", f"{base}:{path}") if status != "A" else ""
            after = git("show", f"HEAD:{path}") if status != "D" else ""
            if not page_is_prose(path, before, after):
                only_prose = False

        if not other:
            return "skip" if only_prose else "defer"
        # A release note may also register a page and refresh its pinned stats.
        if pages and other == {"data/docs_nav.json", "scripts/versioning.py"} and navigation_stats_only(
                git("show", f"{base}:scripts/versioning.py"), git("show", "HEAD:scripts/versioning.py")):
            return "defer"
    except (OSError, subprocess.CalledProcessError, ValueError, KeyError, TypeError, IndexError):
        print("Cannot establish a documentation diff. Requiring browser checks.", file=sys.stderr)
    return "block"


if __name__ == "__main__":
    print(f"browser_mode={browser_mode()}")
