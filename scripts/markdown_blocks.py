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

"""Identify Markdown code lines consistently in archive migration and export checks."""

from collections.abc import Iterator
import re


_QUOTE = re.compile(r"^ {0,3}> ?")
_LIST = re.compile(r"^ {0,3}(?:[-+*]|\d{1,9}[.)])(?P<gap> +|$)")
_FENCE = re.compile(r"^ {0,3}(?P<marker>`{3,}|~{3,})(?P<info>.*)$")
_HEADING = re.compile(r"^ {0,3}#{1,6}(?: |$)")


def markdown_lines(text: str) -> Iterator[tuple[str, bool]]:
    """Yield original lines paired with whether they belong to a code block."""
    # A continuation requires a list indent (columns) or a quote marker (None).
    containers: list[int | None] = []
    fence = None
    paragraph = False
    for line in text.splitlines(keepends=True):
        body = line.rstrip("\r\n").expandtabs(4)
        for level, indent in enumerate(containers):
            if indent is None:
                if quote := _QUOTE.match(body):
                    body = body[quote.end():]
                    continue
            elif not body.strip(" ") or body.startswith(" " * indent):
                body = body[indent:]
                continue
            # An unindented continuation of a paragraph still belongs to
            # its item. The next indented fence uses that same item width.
            if paragraph and body.strip(" ") and not (
                _QUOTE.match(body) or _LIST.match(body) or _FENCE.match(body) or _HEADING.match(body)
            ):
                break
            # On leaving a container, process this line in the enclosing one.
            del containers[level:]
            fence = None
            paragraph = False
            break

        if fence is not None:
            if re.fullmatch(rf" {{0,3}}{re.escape(fence[0])}{{{len(fence)},}} *", body):
                fence = None
            yield line, True
            continue

        while body:
            if quote := _QUOTE.match(body):
                containers.append(None)
                body = body[quote.end():]
            elif item := _LIST.match(body):
                # After the marker, 1–4 spaces count toward the item width.
                # For an empty item or indented code only one space counts.
                gap = len(item["gap"])
                width = item.start("gap") + (gap if 1 <= gap <= 4 and item.end() < len(body) else 1)
                containers.append(width)
                body = body[width:]
            else:
                break
            paragraph = False

        opening = _FENCE.match(body)
        if opening and not (opening["marker"][0] == "`" and "`" in opening["info"]):
            fence = opening["marker"]
            paragraph = False
            yield line, True
        elif not paragraph and body.startswith("    "):
            # Indented code cannot interrupt a paragraph.
            yield line, True
        else:
            paragraph = bool(body.strip(" ")) and not _HEADING.match(body)
            yield line, False
