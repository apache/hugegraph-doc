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

from collections.abc import Callable, Iterator
import re


_QUOTE = re.compile(r"^ {0,3}> ?")
_LIST = re.compile(r"^ {0,3}(?:[-+*]|(?P<number>[0-9]{1,9})[.)])(?P<gap> +|$)")
_FENCE = re.compile(r"^ {0,3}(?P<marker>`{3,}|~{3,})(?P<info>.*)$")
_HEADING = re.compile(r"^ {0,3}#{1,6}(?: |$)")
_SETEXT = re.compile(r"^ {0,3}(?:=+|-+) *$")
_THEMATIC = re.compile(r"^ {0,3}(?P<rule>[-*_])(?: *(?P=rule)){2,} *$")
_FOOTNOTE = re.compile(r"^ {0,3}\[\^[^\]]+\]: ?")
_DEFINITION = re.compile(r"^: +")


def _item_width(body: str, paragraph: bool) -> int:
    """Return the continuation indent, or zero for a literal list marker."""
    item = _LIST.match(body)
    if not item:
        return 0
    empty = item.end() == len(body)
    # Only nonempty items (ordered lists starting at one) interrupt prose.
    # A sibling starts after the previous item has closed its paragraph.
    if paragraph and (empty or (item["number"] and int(item["number"]) != 1)):
        return 0
    gap = len(item["gap"])
    return item.start("gap") + (gap if 1 <= gap <= 4 and not empty else 1)


def markdown_lines(
    text: str, *, on_unclosed: Callable[[int], None] | None = None
) -> Iterator[tuple[str, bool]]:
    """Yield original lines paired with whether they belong to a code block."""
    # A continuation requires a list indent (columns) or a quote marker (None).
    containers: list[int | None] = []
    fence = None
    paragraph = False
    empty_item = False
    term = False
    for number, line in enumerate(text.splitlines(keepends=True), 1):
        body = line.rstrip("\r\n").expandtabs(4)
        lazy = False
        for level, indent in enumerate(containers):
            if indent is None:
                if quote := _QUOTE.match(body):
                    body = body[quote.end():]
                    continue
            elif empty_item and level == len(containers) - 1 and not body.strip(" "):
                containers.pop()
                break
            elif not body.strip(" ") or body.startswith(" " * indent):
                body = body[indent:]
                continue
            # An unindented continuation of a paragraph still belongs to
            # its item. The next indented fence uses that same item width.
            if paragraph and body.strip(" ") and not (
                _QUOTE.match(body) or _LIST.match(body) or _FENCE.match(body)
                or _HEADING.match(body) or _THEMATIC.match(body)
                or _FOOTNOTE.match(body) or (term and _DEFINITION.match(body))
            ):
                lazy = True
                break
            # On leaving a container, process this line in the enclosing one.
            del containers[level:]
            fence = None
            paragraph = False
            break

        empty_item = False
        if lazy:
            # A lazy continuation is prose even if it looks like an underline.
            yield line, False
            continue
        if fence is not None:
            if re.fullmatch(rf" {{0,3}}{re.escape(fence[0])}{{{len(fence)},}} *", body):
                fence = None
            yield line, True
            continue

        while body:
            # A thematic break takes precedence over a list of empty items.
            if _THEMATIC.match(body) or (paragraph and _SETEXT.match(body)):
                body = ""
                term = False
                break
            if quote := _QUOTE.match(body):
                containers.append(None)
                body = body[quote.end():]
            elif width := _item_width(body, paragraph):
                containers.append(width)
                body = body[width:]
                empty_item = not body.strip(" ")
            elif note := _FOOTNOTE.match(body):
                containers.append(4)
                body = body[note.end():]
            elif term and (definition := _DEFINITION.match(body)):
                containers.append(definition.end())
                body = body[definition.end():]
            else:
                break
            paragraph = False

        opening = _FENCE.match(body)
        if opening and not (opening["marker"][0] == "`" and "`" in opening["info"]):
            fence = opening["marker"]
            fence_start = number
            paragraph = False
            term = False
            yield line, True
        elif not paragraph and body.startswith("    "):
            # Indented code cannot interrupt a paragraph.
            term = False
            yield line, True
        else:
            paragraph = bool(body.strip(" ")) and not _HEADING.match(body)
            if body.strip(" "):
                term = paragraph
            yield line, False
    # Lists and block quotes may implicitly close a nested fence.
    if on_unclosed and fence and not containers:
        on_unclosed(fence_start)
