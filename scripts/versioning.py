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

"""Resolve, build, and aggregate centrally rendered HugeGraph versions."""

from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from contextlib import contextmanager
import hashlib
import html
import html.parser
import io
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
import urllib.parse
from typing import NoReturn

from hugo_build import run_hugo
from oink_module import download_locked


ROOT = pathlib.Path(__file__).resolve().parents[1]
URL_CONTRACT = ROOT / "dist/url-contract.json"
VERSION_ROUTES = ROOT / "data/version_routes.json"
CANONICAL_ORIGIN = "https://hugegraph.apache.org/"
SHELL_CONTENT_DIRS = (
    "content/en/docs/_nav",
    "content/cn/docs/_nav",
)
SHELL_CONTENT = (
    "content/en/_index.md",
    "content/cn/_index.md",
    "content/en/about/_index.md",
    "content/cn/about/_index.md",
    "content/en/docs/SUMMARY.md",
    "content/cn/docs/SUMMARY.md",
)
SHA_RE = re.compile(r"^[0-9a-f]{40}$")
REPOSITORY_URL = "https://github.com/apache/hugegraph-doc.git"
KNOWN_HISTORICAL_ROUTES = {
    "/docs/quickstart/hugegraph-loader": "/docs/quickstart/toolchain/hugegraph-loader/",
    "/cn/docs/quickstart/hugegraph-loader": "/cn/docs/quickstart/toolchain/hugegraph-loader/",
}
KNOWN_HISTORICAL_ROUTES_BY_VERSION = {
    "1.5": {
        "/docs/introduction": "/docs/introduction/readme/",
        "/cn/docs/introduction": "/cn/docs/introduction/readme/",
    },
}
DOCS_MERGE_EQUIVALENT_PREFERENCES = {
    "en:clients/client/hugegraph-client": "en:clients/hugegraph-client",
    "cn:clients/client/hugegraph-client": "cn:clients/hugegraph-client",
}
ACTION_MANIFEST_RE = re.compile(
    r"(?P<open><script\b[^>]*\bid=[\"']?td-action-manifest[\"']?[^>]*>)"
    r"(?P<body>.*?)"
    r"(?P<close></script>)",
    re.IGNORECASE | re.DOTALL,
)
DOCS_NAV_GROUP_IDS = ("start", "components", "develop", "operate", "reference")
DOCS_NAV_EXPECTED_STATS = {
    "latest": {
        "groups": 5,
        "pages": 100,
        "removed": 4,
        "scopedLinks": 0,
        "treeSha256": "d11065d54a99b270852fe0e4e604545f60fb754f504f9c99622533c138aaf61b",
    },
    "1.7": {
        "groups": 5,
        "pages": 85,
        "removed": 13,
        "scopedLinks": 0,
        "treeSha256": "c87538b82b0e3506eef59417411686ddc188e0f33d0e3a1cda687de8d6f88747",
    },
    "1.5": {
        "groups": 5,
        "pages": 77,
        "removed": 21,
        "scopedLinks": 0,
        "treeSha256": "ac29ab8f0e7020496a3a1afe480687043d751e32c93ffb848e2210e3500cd483",
    },
    "1.3": {
        "groups": 5,
        "pages": 68,
        "removed": 30,
        "scopedLinks": 0,
        "treeSha256": "e8c9b0a64dac6dd3e47827ec5072697eb7d3ed79659e0b5c4a9c5df8e1408d38",
    },
    "1.0": {
        "groups": 5,
        "pages": 59,
        "removed": 27,
        "scopedLinks": 0,
        "treeSha256": "bd45db511d9b6728e1523bd3c5ebd9d18912ee85aeabf79c77bcca7e511f977a",
    },
}
LEGACY_IA_ROUTE_MAP = {
    "introduction/README.md": "introduction/readme.md",
    "quickstart/hugegraph-server.md": "quickstart/hugegraph/hugegraph-server.md",
    "quickstart/hugegraph-hubble.md": "quickstart/toolchain/hugegraph-hubble.md",
    "quickstart/hugegraph-loader.md": "quickstart/toolchain/hugegraph-loader.md",
    "quickstart/hugegraph-tools.md": "quickstart/toolchain/hugegraph-tools.md",
    "quickstart/hugegraph-computer.md": "quickstart/computing/hugegraph-computer.md",
    "quickstart/hugegraph-client.md": "quickstart/client/hugegraph-client.md",
}
LEGACY_IA_SECTIONS = {
    "quickstart/hugegraph": ("HugeGraph", "HugeGraph"),
    "quickstart/toolchain": ("Toolchain", "Toolchain"),
    "quickstart/computing": ("Graph computing", "图计算"),
    "quickstart/client": ("Clients", "客户端"),
}


def srcset_urls(value: str) -> list[str]:
    """Return each URL candidate without treating data-URL commas as separators."""
    urls: list[str] = []
    position = 0
    while position < len(value):
        while position < len(value) and (
            value[position].isspace() or value[position] == ","
        ):
            position += 1
        if position == len(value):
            break

        start = position
        is_data_url = value[start:].lower().startswith("data:")
        while position < len(value) and not value[position].isspace():
            if value[position] == "," and not is_data_url:
                break
            position += 1
        token = value[start:position]
        trailing_commas = len(token) - len(token.rstrip(","))
        token = token.rstrip(",")
        if token:
            urls.append(token)
        if position < len(value) and value[position] == ",":
            position += 1
            continue
        if trailing_commas:
            continue
        while position < len(value) and value[position] != ",":
            position += 1
        if position < len(value):
            position += 1
    return urls


class DocumentParser(html.parser.HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.urls: list[tuple[str, str]] = []
        self.canonical: list[str] = []
        self.hreflang: list[tuple[str, str]] = []
        self.meta: list[dict[str, str]] = []
        self.toc_nav_labels: list[list[str]] = []
        self.version_links: list[dict[str, str]] = []
        self.search_sources: dict[str, list[str]] = {"index": [], "body": []}
        self.search_surface = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = {key.lower(): value or "" for key, value in attrs}
        if values.get("id") == "td-shell-search":
            self.search_surface = True
            for kind, sources in self.search_sources.items():
                # Keep duplicate attributes visible to the binding check.
                sources.extend(value or "" for key, value in attrs if key == f"data-td-{kind}-src")
        if "data-td-shell-search-open" in values or (
            tag == "body" and "td-shell-chrome" in values.get("class", "").split()
        ):
            self.search_surface = True
        if tag.lower() == "nav" and "TableOfContents" in [
            value or "" for key, value in attrs if key.lower() == "id"
        ]:
            self.toc_nav_labels.append(
                [value or "" for key, value in attrs if key.lower() == "aria-label"]
            )
        for attribute in (
            "href",
            "xlink:href",
            "src",
            "action",
            "poster",
            "data-td-index-src",
            "data-td-body-src",
            "data-td-url",
            "data-td-action-url",
            "data-td-image-zoom",
        ):
            if values.get(attribute):
                self.urls.append((attribute, values[attribute]))
        if tag.lower() in {"button", "input"} and values.get("formaction"):
            self.urls.append(("formaction", values["formaction"]))
        if tag.lower() == "object" and values.get("data"):
            self.urls.append(("data", values["data"]))
        for attribute in ("srcset", "imagesrcset"):
            if values.get(attribute):
                self.urls.extend(
                    (attribute, value)
                    for value in srcset_urls(values[attribute])
                )
        if tag == "link" and values.get("rel", "").lower() == "canonical":
            self.canonical.append(values.get("href", ""))
        if (
            tag == "link"
            and values.get("rel", "").lower() == "alternate"
            and values.get("hreflang")
        ):
            self.hreflang.append((values["hreflang"], values.get("href", "")))
        if tag == "meta":
            self.meta.append(values)
        if tag == "a" and "data-hg-version-id" in values:
            self.version_links.append(values)


def refresh_target(parser: DocumentParser) -> str | None:
    refresh = [
        item.get("content", "")
        for item in parser.meta
        if item.get("http-equiv", "").lower() == "refresh"
    ]
    if not refresh:
        return None
    if len(refresh) != 1:
        fail(f"expected one refresh directive, found {len(refresh)}")
    match = re.search(r"(?:^|;)\s*url\s*=\s*(.+)\s*$", refresh[0], re.IGNORECASE)
    if not match:
        fail(f"malformed refresh directive: {refresh[0]}")
    return match.group(1).strip(" \"'")


def require_version_switch_matches_native(
    parser: DocumentParser, options: list[dict], relative: str
) -> None:
    """Require every native version link to match its Palette option."""
    if not isinstance(options, list):
        fail(f"version switch options are invalid in {relative}")
    by_id: dict[str, dict] = {}
    for option in options:
        version_id = option.get("id") if isinstance(option, dict) else None
        if (
            not isinstance(version_id, str)
            or not version_id
            or version_id in by_id
            or not isinstance(option.get("url"), str)
            or not isinstance(option.get("available"), bool)
            or not isinstance(option.get("active"), bool)
            or not isinstance(option.get("equivalent"), bool)
            or not isinstance(option.get("fallback"), bool)
        ):
            fail(f"version switch options are invalid in {relative}")
        by_id[version_id] = option

    expected_ids = {
        version_id
        for version_id, option in by_id.items()
        if option["available"]
    }
    observed_ids = {
        link.get("data-hg-version-id", "") for link in parser.version_links
    }
    if observed_ids != expected_ids:
        fail(
            f"native version link set mismatch in {relative}: "
            f"{sorted(observed_ids)!r} != {sorted(expected_ids)!r}"
        )

    for link in parser.version_links:
        version_id = link["data-hg-version-id"]
        option = by_id[version_id]
        observed = {
            "url": link.get("href", ""),
            "equivalent": link.get("data-hg-version-equivalent") == "true",
            "fallback": link.get("data-hg-version-fallback") == "true",
            "active": link.get("aria-current") == "page",
        }
        expected = {
            "url": option["url"],
            "equivalent": option["equivalent"],
            "fallback": option["fallback"],
            "active": option["active"],
        }
        if observed != expected:
            fail(
                f"native version link mismatch in {relative} for "
                f"{version_id}: {observed!r} != {expected!r}"
            )


def require_safe_url_scheme(value: str, source: str) -> bool:
    """Reject active or ambiguous schemes; return whether target validation applies."""
    if value.startswith("//"):
        fail(f"protocol-relative URL in {source}: {value}")
    if any(
        char.isspace() or ord(char) < 0x20 or ord(char) == 0x7F for char in value
    ):
        fail(f"whitespace/control URL in {source}: {value}")
    parts = urllib.parse.urlsplit(value)
    scheme = parts.scheme.lower()
    if scheme in {"mailto", "tel"}:
        return False
    if scheme not in {"", "http", "https"}:
        fail(f"forbidden URL scheme in {source}: {value}")
    if scheme in {"http", "https"} and not parts.netloc:
        fail(f"HTTP(S) URL has no authority in {source}: {value}")
    return True


def fail(message: str) -> NoReturn:
    raise SystemExit(message)


def registered_worktree_roots() -> tuple[pathlib.Path, ...]:
    """Enumerate every checkout sharing this repository, failing closed."""
    try:
        result = subprocess.run(
            ["git", "worktree", "list", "--porcelain", "-z"],
            cwd=ROOT,
            check=False,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
    except OSError as exc:
        fail(f"cannot enumerate protected Git worktrees: {exc}")
    if result.returncode != 0:
        detail = os.fsdecode(result.stderr).strip()
        fail(f"cannot enumerate protected Git worktrees: {detail or result.returncode}")
    roots = []
    for field in result.stdout.split(b"\0"):
        if not field.startswith(b"worktree "):
            continue
        raw = os.fsdecode(field.removeprefix(b"worktree "))
        path = pathlib.Path(raw)
        if not raw or not path.is_absolute():
            fail(f"invalid Git worktree path: {raw!r}")
        roots.append(path.resolve())
    if not roots:
        fail("cannot enumerate protected Git worktrees: no checkout paths")
    return tuple(roots)


def require_output_outside_git_checkouts(output: pathlib.Path, label: str) -> None:
    """Reject registered, prunable, and unregistered checkout paths."""
    protected = set(registered_worktree_roots())
    protected.add(ROOT.resolve())
    for checkout in protected:
        if (
            output == checkout
            or output in checkout.parents
            or checkout in output.parents
        ):
            fail(f"{label} must be outside every Git checkout: {output}")
    for candidate in (output, *output.parents):
        marker = candidate / ".git"
        if marker.exists() or marker.is_symlink():
            fail(f"{label} must be outside every Git checkout: {output}")


def require_no_symlinked_output_components(
    path: pathlib.Path,
    label: str,
    controlled_roots: set[pathlib.Path],
) -> pathlib.Path:
    """Reject existing symlinks below a trusted temp root before resolution."""
    absolute = pathlib.Path(os.path.abspath(os.fspath(path)))
    lexical_roots = {
        pathlib.Path(os.path.abspath(os.fspath(root))) for root in controlled_roots
    }
    lexical_roots.update(root.resolve() for root in controlled_roots)
    anchors = [
        root
        for root in lexical_roots
        if absolute == root or root in absolute.parents
    ]
    anchor = max(anchors, key=lambda item: len(item.parts)) if anchors else None
    candidate = absolute
    while candidate != anchor and candidate != candidate.parent:
        if candidate.is_symlink():
            fail(f"{label} must not contain a symbolic link: {candidate}")
        candidate = candidate.parent
    return absolute


def paths_overlap(first: pathlib.Path, second: pathlib.Path) -> bool:
    return first == second or first in second.parents or second in first.parents


def prepare_output_directory(path: pathlib.Path, label: str) -> pathlib.Path:
    raw = path.expanduser()
    controlled_roots = {
        pathlib.Path(tempfile.gettempdir()),
        pathlib.Path("/tmp"),
    }
    runner_temp = os.environ.get("RUNNER_TEMP")
    if runner_temp:
        runner_temp_root = require_no_symlinked_output_components(
            pathlib.Path(runner_temp).expanduser(),
            "RUNNER_TEMP",
            controlled_roots,
        )
        controlled_roots.add(runner_temp_root)
    raw_absolute = require_no_symlinked_output_components(
        raw, label, controlled_roots
    )
    output = raw_absolute.resolve()
    allowed_roots = {root.resolve() for root in controlled_roots}
    if not any(root != output and root in output.parents for root in allowed_roots):
        fail(f"{label} must be below a controlled temporary directory: {output}")
    require_output_outside_git_checkouts(output, label)
    if output.exists():
        if output.is_symlink() or not output.is_dir():
            fail(f"{label} is not a removable directory: {output}")
        shutil.rmtree(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    return output


def run(command: list[str], *, cwd: pathlib.Path = ROOT) -> str:
    result = subprocess.run(
        command,
        cwd=cwd,
        check=True,
        stdout=subprocess.PIPE,
        stderr=None,
        text=True,
    )
    return result.stdout.strip()


def load_manifest(path: pathlib.Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("schemaVersion") != 1:
        fail("versions manifest schemaVersion must be 1")
    versions = data.get("versions")
    if not isinstance(versions, list) or not versions:
        fail("versions manifest must contain a non-empty versions array")
    ids: set[str] = set()
    refs: set[str] = set()
    paths: set[str] = set()
    unarchived = []
    for index, entry in enumerate(versions):
        required = {"id", "name", "ref", "publishPath", "archived", "githubBranch"}
        if not isinstance(entry, dict) or not required.issubset(entry):
            fail(f"invalid version entry: {entry!r}")
        # Resolved manifests add each selected source commit.
        unknown_fields = set(entry) - required - {"legacyPublishPath", "sha"}
        if unknown_fields:
            fail(f"unknown version fields: {sorted(unknown_fields)!r}")
        version_id = entry["id"]
        values = {
            "id": version_id,
            "name": entry["name"],
            "ref": entry["ref"],
            "githubBranch": entry["githubBranch"],
        }
        if not all(isinstance(value, str) and value for value in values.values()):
            fail(f"version string fields must be non-empty: {entry!r}")
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", version_id):
            fail(f"unsafe version id: {version_id!r}")
        for field in ("ref", "githubBranch"):
            value = entry[field]
            if (
                not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._/-]*", value)
                or value.endswith("/")
                or "//" in value
                or ".." in value
            ):
                fail(f"unsafe version {field}: {value!r}")
        if not isinstance(entry["archived"], bool):
            fail(f"version archived state must be boolean: {entry!r}")
        if not isinstance(entry["publishPath"], str):
            fail(f"version publishPath must be a string: {entry!r}")
        publish_path = entry["publishPath"].strip("/")
        if (
            entry["publishPath"] != publish_path
            or "\\" in publish_path
            or "?" in publish_path
            or "#" in publish_path
        ):
            fail(f"unsafe publish path for {version_id}: {entry['publishPath']!r}")
        if version_id in ids or entry["ref"] in refs or publish_path in paths:
            fail(f"duplicate version id or publish path: {version_id}")
        if not entry["archived"]:
            unarchived.append(version_id)
            if index != 0 or publish_path:
                fail("the first manifest version must be the unarchived site root")
            if "legacyPublishPath" in entry:
                fail("the unarchived site root has no legacy publish path")
        else:
            # Native Hugo versions publish below /<id>/. The former
            # /versions/<id>/ tree remains reachable through .htaccess.
            if publish_path != version_id:
                fail(f"archived version {version_id} must publish at /{version_id}/")
            if entry.get("legacyPublishPath") != f"versions/{version_id}":
                fail(
                    f"archived version {version_id} must declare "
                    f"legacyPublishPath versions/{version_id}"
                )
        if ".." in pathlib.PurePosixPath(publish_path).parts:
            fail(f"unsafe publish path for {version_id}: {publish_path}")
        entry["publishPath"] = publish_path
        ids.add(version_id)
        refs.add(entry["ref"])
        paths.add(publish_path)
    if len(unarchived) != 1:
        fail("versions manifest must contain exactly one unarchived version")
    if data.get("repository") != REPOSITORY_URL:
        fail(f"versions manifest repository must be {REPOSITORY_URL}")
    return data


def load_resolved_manifest(path: pathlib.Path) -> dict:
    resolved = load_manifest(path)
    expected = load_manifest(ROOT / "versions.json")
    if resolved.get("repository") != expected.get("repository"):
        fail("resolved manifest repository does not match versions.json")
    if manifest_version_ids(resolved) != manifest_version_ids(expected):
        fail("resolved manifest version order does not match versions.json")
    fields = (
        "id", "name", "ref", "publishPath", "archived", "githubBranch",
        "legacyPublishPath",
    )
    included = {item.get("id") for item in resolved.get("include", resolved["versions"])}
    for expected_entry, resolved_entry in zip(
        expected["versions"], resolved["versions"]
    ):
        if any(
            resolved_entry.get(field) != expected_entry.get(field) for field in fields
        ):
            fail(
                f"resolved manifest entry drifted from versions.json: {resolved_entry!r}"
            )
        sha = resolved_entry.get("sha")
        # Unselected archives are intentionally left unresolved so a
        # latest-only build never contacts the historical repository.
        if sha is None and resolved_entry["id"] not in included:
            continue
        if not SHA_RE.fullmatch(sha or ""):
            fail(f"resolved manifest has invalid SHA: {resolved_entry!r}")
    return resolved


def require_metadata_matches(entry: dict, metadata: dict, source: pathlib.Path) -> None:
    fields = (
        "id",
        "name",
        "ref",
        "publishPath",
        "legacyPublishPath",
        "archived",
        "githubBranch",
        "sha",
    )
    mismatches = [field for field in fields if metadata.get(field) != entry.get(field)]
    if mismatches:
        fail(f"version metadata mismatch in {source}: {', '.join(mismatches)}")


def resolve_remote(repository: str, ref: str) -> str:
    output = run(["git", "ls-remote", "--heads", repository, f"refs/heads/{ref}"])
    rows = [row.split() for row in output.splitlines() if row.strip()]
    if len(rows) != 1 or len(rows[0]) != 2 or not SHA_RE.fullmatch(rows[0][0]):
        fail(f"cannot resolve exactly one branch SHA for {ref}: {output!r}")
    return rows[0][0]


def manifest_version_ids(manifest: dict) -> tuple[str, ...]:
    return tuple(entry["id"] for entry in manifest["versions"])


def selected_version_ids(raw: str | None, manifest: dict) -> tuple[str, ...]:
    version_ids = manifest_version_ids(manifest)
    if raw is None:
        return version_ids
    selected = tuple(part.strip() for part in raw.split(",") if part.strip())
    if not selected or len(set(selected)) != len(selected):
        fail("selected versions must be a non-empty unique comma-separated list")
    unknown = set(selected) - set(version_ids)
    if unknown:
        fail(f"unknown selected versions: {', '.join(sorted(unknown))}")
    return tuple(version for version in version_ids if version in selected)


def commit_available(sha: str) -> bool:
    return (
        subprocess.run(
            ["git", "cat-file", "-e", f"{sha}^{{commit}}"],
            cwd=ROOT,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        ).returncode
        == 0
    )


def ensure_commit(sha: str, repository: str, ref: str) -> None:
    """Fetch a resolved historical commit from the manifest repository.

    Forks and CI checkouts do not necessarily carry the ASF release branches
    under ``origin``; the pinned repository in versions.json is authoritative.
    """
    if not SHA_RE.fullmatch(sha):
        fail(f"invalid source SHA: {sha}")
    if commit_available(sha):
        return
    for refspec in (f"refs/heads/{ref}", sha):
        result = subprocess.run(
            ["git", "fetch", "--no-tags", "--quiet", repository, refspec],
            cwd=ROOT,
            check=False,
        )
        if result.returncode == 0 and commit_available(sha):
            return
    fail(f"cannot fetch {sha} ({ref}) from {repository}")


def local_branch_sha(repository: str, ref: str) -> str:
    """Prefer a local remote-tracking branch, then the manifest repository."""
    result = subprocess.run(
        ["git", "rev-parse", "--verify", "--quiet", f"refs/remotes/origin/{ref}^{{commit}}"],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    sha = result.stdout.strip()
    if result.returncode == 0 and SHA_RE.fullmatch(sha):
        return sha
    return resolve_remote(repository, ref)


def prepare(args: argparse.Namespace) -> None:
    manifest = load_manifest(args.manifest)
    selected = selected_version_ids(args.select, manifest)
    resolved = []
    for entry in manifest["versions"]:
        item = dict(entry)
        if not entry["archived"]:
            sha = run(["git", "rev-parse", f"{args.latest_sha}^{{commit}}"])
        elif entry["id"] not in selected:
            # Unselected archives never contact the historical repository.
            item["sha"] = None
            resolved.append(item)
            continue
        elif args.local:
            sha = local_branch_sha(manifest["repository"], entry["ref"])
        else:
            sha = resolve_remote(manifest["repository"], entry["ref"])
        if not SHA_RE.fullmatch(sha):
            fail(f"resolved value is not a commit SHA for {entry['id']}: {sha}")
        item["sha"] = sha
        resolved.append(item)
    result = {
        "schemaVersion": 1,
        "repository": manifest["repository"],
        "versions": resolved,
        "include": [item for item in resolved if item["id"] in selected],
    }
    rendered = json.dumps(
        result, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    )
    if args.output:
        args.output.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)


FRONTMATTER_LEAD_RE = re.compile(r"\A\ufeff?(?:[ \t]*\r?\n)*")
FRONTMATTER_OPENING_RE = re.compile(r"---[ \t]*(?:\r?\n|\Z)")
FRONTMATTER_CLOSING_RE = re.compile(r"(?m)^---[ \t]*(?:\r?\n|\Z)")


class FrontMatter(tuple):
    """Offsets of one leading YAML block: (start, body_start, body_end, end).

    ``start`` is the opening delimiter after an optional BOM and blank lines,
    ``body_start``/``body_end`` delimit the YAML text and ``end`` follows the
    closing delimiter line.
    """

    start = property(lambda self: self[0])
    body_start = property(lambda self: self[1])
    body_end = property(lambda self: self[2])
    end = property(lambda self: self[3])


def yaml_frontmatter(
    source: str, path: object = "<memory>", *, strict: bool = True
) -> FrontMatter | None:
    """Locate the leading YAML front matter as Hugo reads it.

    Hugo skips a UTF-8 BOM and blank lines before the opening delimiter, and
    both delimiters must be complete ``---`` lines. Returns None when the
    source has no leading YAML block. Only a probe for a second block in the
    Markdown body may treat an unmatched horizontal rule as ordinary prose.
    """
    start = FRONTMATTER_LEAD_RE.match(source).end()
    opening = FRONTMATTER_OPENING_RE.match(source, start)
    if opening is None or not opening.group().endswith("\n"):
        return None
    closing = FRONTMATTER_CLOSING_RE.search(source, opening.end())
    if closing is None:
        if not strict:
            return None
        fail(f"unterminated YAML front matter: {path}")
    return FrontMatter((start, opening.end(), closing.start(), closing.end()))


def strip_menu_frontmatter(path: pathlib.Path) -> None:
    if not path.is_file():
        return
    source = path.read_text(encoding="utf-8")
    bounds = yaml_frontmatter(source, path)
    if bounds is None:
        fail(f"cannot remove menu from non-YAML front matter: {path}")
    frontmatter = source[bounds.body_start : bounds.body_end].splitlines(keepends=True)
    output = [source[: bounds.body_start]]
    index = 0
    while index < len(frontmatter):
        line = frontmatter[index]
        if re.fullmatch(r"menu:\s*", line):
            index += 1
            while index < len(frontmatter):
                candidate = frontmatter[index]
                if candidate.strip() and candidate[:1] not in {" ", "\t"}:
                    break
                index += 1
            continue
        output.append(line)
        index += 1
    output.append(source[bounds.body_end :])
    path.write_text("".join(output), encoding="utf-8")


def base_url(origin: str, publish_path: str) -> str:
    normalized_origin = origin.rstrip("/") + "/"
    if not publish_path:
        return normalized_origin
    return urllib.parse.urljoin(normalized_origin, publish_path.rstrip("/") + "/")


def deployment_prefix(site_origin: str) -> str:
    """Public mount path without a trailing slash, empty for a domain root."""
    return urllib.parse.urlsplit(site_origin).path.rstrip("/")


def ensure_frontmatter(
    path: pathlib.Path, *, title: str, link_title: str, weight: int
) -> int:
    """Add navigation metadata to a legacy Markdown page without replacing its body."""
    source = path.read_text(encoding="utf-8")
    if yaml_frontmatter(source, path) is not None:
        return 0
    if source.lstrip("\ufeff \t\r\n").startswith(("+++", "{")):
        fail(f"unsupported non-YAML front matter: {path}")
    path.write_text(
        "---\n"
        f'title: "{title}"\n'
        f'linkTitle: "{link_title}"\n'
        f"weight: {weight}\n"
        "---\n\n"
        f"{source}",
        encoding="utf-8",
    )
    return 1


def add_frontmatter_alias(path: pathlib.Path, alias: str) -> None:
    source = path.read_text(encoding="utf-8")
    bounds = yaml_frontmatter(source, path)
    if bounds is None:
        fail(f"cannot add route alias without YAML front matter: {path}")
    frontmatter = source[bounds.body_start : bounds.body_end]
    if re.search(r"(?m)^aliases\s*:", frontmatter):
        fail(f"historical page already declares aliases: {path}")
    separator = "" if not frontmatter or frontmatter.endswith("\n") else "\n"
    source = (
        source[: bounds.body_end]
        + f"{separator}aliases:\n  - {alias}\n"
        + source[bounds.body_end :]
    )
    path.write_text(source, encoding="utf-8")


def migrate_legacy_information_architecture(
    assembly: pathlib.Path, version: str
) -> int:
    """Move 1.3/1.0 flat pages into the current five-group route hierarchy."""
    if version not in {"1.3", "1.0"}:
        return 0
    changed = 0
    for language in ("en", "cn"):
        docs = assembly / "content" / language / "docs"
        for section, titles in LEGACY_IA_SECTIONS.items():
            index = docs / section / "_index.md"
            if not index.exists():
                index.parent.mkdir(parents=True, exist_ok=True)
                title = titles[0] if language == "en" else titles[1]
                index.write_text(
                    f'---\ntitle: "{title}"\nlinkTitle: "{title}"\n---\n',
                    encoding="utf-8",
                )
                changed += 1
        for old_relative, new_relative in LEGACY_IA_ROUTE_MAP.items():
            source = docs / old_relative
            if not source.is_file():
                continue
            target = docs / new_relative
            if target.exists():
                if not source.samefile(target):
                    fail(f"historical route migration target already exists: {target}")
                intermediate = source.with_name(source.name + ".route-migration-tmp")
                source.rename(intermediate)
                source = intermediate
            target.parent.mkdir(parents=True, exist_ok=True)
            source.rename(target)
            changed += 1
        summary = docs / "SUMMARY.md"
        text = summary.read_text(encoding="utf-8")
        for old_relative, new_relative in LEGACY_IA_ROUTE_MAP.items():
            text = text.replace(old_relative, new_relative)
        summary.write_text(text, encoding="utf-8")
    return changed


def ensure_search_metadata(
    path: pathlib.Path, *, keywords: tuple[str, ...], boost: float
) -> int:
    """Add search hints to an existing YAML front matter block once."""
    source = path.read_text(encoding="utf-8")
    bounds = yaml_frontmatter(source, path)
    if bounds is None:
        fail(f"cannot add search metadata without YAML front matter: {path}")
    frontmatter = source[bounds.body_start : bounds.body_end]
    if re.search(r"(?m)^search_keywords\s*:", frontmatter):
        return 0
    metadata = "" if not frontmatter or frontmatter.endswith("\n") else "\n"
    metadata += "search_keywords:\n" + "".join(
        f"  - {keyword}\n" for keyword in keywords
    )
    metadata += f"search_boost: {boost:g}\n"
    path.write_text(
        source[: bounds.body_end] + metadata + source[bounds.body_end :],
        encoding="utf-8",
    )
    return 1


def ensure_search_excluded(path: pathlib.Path) -> int:
    """Exclude a rendered utility page from OINK's offline search index."""
    source = path.read_text(encoding="utf-8")
    bounds = yaml_frontmatter(source, path)
    if bounds is None:
        fail(f"cannot add search exclusion without YAML front matter: {path}")
    frontmatter = source[bounds.body_start : bounds.body_end]
    match = re.search(r"(?m)^search_exclude\s*:\s*(\S+)\s*$", frontmatter)
    if match:
        if match.group(1) == "true":
            return 0
        fail(f"unexpected search_exclude value in {path}: {match.group(1)}")
    separator = "" if not frontmatter or frontmatter.endswith("\n") else "\n"
    path.write_text(
        source[: bounds.body_end]
        + f"{separator}search_exclude: true\n"
        + source[bounds.body_end :],
        encoding="utf-8",
    )
    return 1


def docs_content_routes(assembly: pathlib.Path, language: str) -> set[str]:
    """Return case-normalized GetPage routes backed by one language's Docs."""
    docs_root = assembly / f"content/{language}/docs"
    if not docs_root.is_dir():
        fail(f"Docs content root is missing: {docs_root}")
    routes: set[str] = set()
    for path in docs_root.rglob("*.md"):
        source = path.read_text(encoding="utf-8")
        bounds = yaml_frontmatter(source, path)
        if bounds is not None:
            frontmatter = source[bounds.body_start : bounds.body_end]
            if re.search(r"(?m)^draft\s*:\s*true\s*$", frontmatter):
                continue
        relative = path.relative_to(docs_root)
        if path.name == "_index.md":
            route = pathlib.PurePosixPath("/docs", *relative.parent.parts).as_posix()
        else:
            route = pathlib.PurePosixPath(
                "/docs", *relative.with_suffix("").parts
            ).as_posix()
        routes.add(route.rstrip("/").lower())
    return routes


def docs_nav_page_for_routes(page: str, routes: set[str]) -> str | None:
    """Resolve a declared latest route against latest or pinned historical content."""
    normalized = page.rstrip("/").lower()
    candidates = [normalized]
    if normalized == "/docs/introduction":
        candidates.append("/docs/introduction/readme")
    if "/api-performance" in normalized:
        candidates.append(normalized.replace("/api-performance", "/api-preformance"))
    if normalized.startswith("/docs/guides/architectural/"):
        candidates.append(
            normalized.replace("/docs/guides/architectural/", "/docs/guides/")
        )
    if normalized.startswith("/docs/guides/dev-test/"):
        candidates.append(
            normalized.replace("/docs/guides/dev-test/", "/docs/guides/")
        )
    return next((candidate for candidate in candidates if candidate in routes), None)


def docs_nav_url(page: str) -> str:
    """Return Hugo's language-neutral RelPermalink key for Docs navigation."""
    return page.rstrip("/") + "/"


def docs_navigation_tree_sha256(sections: list[dict]) -> str:
    """Fingerprint exact group membership, order, routes, and hierarchy."""
    return hashlib.sha256(
        json.dumps(sections, ensure_ascii=False, sort_keys=True).encode("utf-8")
    ).hexdigest()


def materialize_docs_navigation(
    assembly: pathlib.Path, publish_path: str
) -> dict[str, int]:
    """Adapt the five-group IA to the checked-out bilingual Docs snapshot.

    The authored ``groups`` tree is latest-oriented. Historical builds retain
    the same task groups while missing later pages are removed and the two
    legacy route spellings are resolved. Derived maps are regenerated so the
    OINK sidebar, pager, section index, and NAVJSON share one authority.
    """
    nav_path = assembly / "data/docs_nav.json"
    try:
        source = json.loads(nav_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        fail(f"cannot read Docs navigation source {nav_path}: {exc}")
    if source.get("schemaVersion") != 1 or not isinstance(source.get("groups"), list):
        fail("data/docs_nav.json must contain schemaVersion 1 and a groups array")
    groups = source["groups"]
    if [group.get("id") for group in groups if isinstance(group, dict)] != list(
        DOCS_NAV_GROUP_IDS
    ):
        fail(
            "Docs navigation groups must be start, components, develop, operate, reference"
        )

    # Native versions resolve root-relative manual_link values inside the
    # reader's own version; group links no longer need path scoping.
    scoped_links = 0

    routes = docs_content_routes(assembly, "en") & docs_content_routes(assembly, "cn")
    groups_for_materialization = groups
    # Releases before the ToolChain regrouping still store those pages at flat
    # paths. Keep their sidebars populated with the historical layout instead
    # of dropping entries when building archives. Computer and benchmark keep
    # their public flat URLs, so their authored parent-child relationships are
    # safe to retain across both current and historical builds.
    regrouped_toolchain = (
        "/docs/quickstart/toolchain/visualization" in routes
        and "/docs/quickstart/toolchain/import" in routes
        and "/docs/quickstart/toolchain/export-migration" in routes
    )
    regrouped_computing = (
        "/docs/quickstart/computing/hugegraph-computer" in routes
        and "/docs/quickstart/computing/hugegraph-computer-config" in routes
    )
    regrouped_benchmark = (
        "/docs/performance/hugegraph-benchmark-0.5.6" in routes
        and "/docs/performance/hugegraph-benchmark-0.4.4" in routes
    )
    regrouped_clients = "/docs/clients/client" in routes
    if (
        not regrouped_toolchain
        or not regrouped_computing
        or not regrouped_benchmark
        or not regrouped_clients
    ):
        groups_for_materialization = json.loads(json.dumps(groups))
        for group in groups_for_materialization:
            if group.get("id") == "develop" and not regrouped_clients:
                clients_node = next(
                    (
                        node
                        for node in group.get("children", [])
                        if node.get("page") == "/docs/clients"
                    ),
                    None,
                )
                if clients_node is not None:
                    restful_node = next(
                        (
                            c
                            for c in clients_node.get("children", [])
                            if c.get("page") == "/docs/clients/restful-api"
                        ),
                        None,
                    )
                    clients_node["children"] = [
                        {"page": "/docs/clients/hugegraph-client"},
                        {"page": "/docs/clients/gremlin-console"},
                    ]
                    if restful_node is not None:
                        clients_node["children"].append(restful_node)

                if not any(
                    node.get("page") == "/docs/quickstart/client"
                    for node in group.get("children", [])
                ):
                    quickstart_client_node = {
                        "page": "/docs/quickstart/client",
                        "children": [
                            {"page": "/docs/quickstart/client/hugegraph-client"},
                            {
                                "page": "/docs/quickstart/client/hugegraph-client-python"
                            },
                            {
                                "page": "/docs/quickstart/client/hugegraph-client-go"
                            },
                        ],
                    }
                    clients_index = next(
                        (
                            i
                            for i, node in enumerate(group.get("children", []))
                            if node.get("page") == "/docs/clients"
                        ),
                        -1,
                    )
                    if clients_index != -1:
                        group["children"].insert(
                            clients_index + 1, quickstart_client_node
                        )
                    else:
                        group["children"].append(quickstart_client_node)

                new_children = []
                for node in group.get("children", []):
                    if node.get("page") in (
                        "/docs/guides/architectural",
                        "/docs/guides/dev-test",
                    ):
                        continue
                    new_children.append(node)
                new_children.extend([
                    {"page": "/docs/guides/architectural"},
                    {"page": "/docs/guides/desgin-concept"},
                    {"page": "/docs/guides/custom-plugin"},
                    {"page": "/docs/guides/toolchain-local-test"},
                    {"page": "/docs/guides/toplingdb"},
                ])
                group["children"] = new_children
                continue
            if group.get("id") == "components":
                for node in group.get("children", []):
                    if (
                        node.get("page") == "/docs/quickstart/toolchain"
                        and not regrouped_toolchain
                    ):
                        node["children"] = [
                            {"page": "/docs/quickstart/toolchain/hugegraph-hubble"},
                            {"page": "/docs/quickstart/toolchain/hugegraph-loader"},
                            {
                                "page": "/docs/quickstart/toolchain/hugegraph-spark-connector"
                            },
                            {"page": "/docs/quickstart/toolchain/hugegraph-tools"},
                        ]
                    if (
                        node.get("page") == "/docs/quickstart/computing"
                        and not regrouped_computing
                    ):
                        node["children"] = [
                            {"page": "/docs/quickstart/computing/hugegraph-vermeer"},
                            {"page": "/docs/quickstart/computing/hugegraph-computer"},
                            {
                                "page": "/docs/quickstart/computing/hugegraph-computer-config"
                            },
                        ]
                continue
            if group.get("id") != "operate" or regrouped_benchmark:
                continue
            for node in group.get("children", []):
                if node.get("page") != "/docs/performance":
                    continue
                for index, child in enumerate(node.get("children", [])):
                    if (
                        child.get("page")
                        == "/docs/performance/hugegraph-benchmark-0.5.6"
                        and any(
                            item.get("page")
                            == "/docs/performance/hugegraph-benchmark-0.5.6/hugegraph-benchmark-0.4.4"
                            for item in child.get("children", [])
                        )
                    ):
                        node["children"][index : index + 1] = [
                            {
                                "page": "/docs/performance/hugegraph-benchmark-0.4.4"
                            },
                            {
                                "page": "/docs/performance/hugegraph-benchmark-0.5.6"
                            },
                        ]
                        break
    seen_pages: set[str] = set()
    removed = 0

    def adapt(node: dict, *, group: bool = False) -> dict | None:
        nonlocal removed
        if not isinstance(node, dict) or not isinstance(node.get("page"), str):
            fail(f"invalid Docs navigation node: {node!r}")
        resolved = docs_nav_page_for_routes(node["page"], routes)
        if resolved is None:
            removed += 1
            return None
        if resolved in seen_pages:
            fail(f"duplicate Docs navigation page: {resolved}")
        seen_pages.add(resolved)
        children = []
        for child in node.get("children", []):
            adapted = adapt(child)
            if adapted is not None:
                children.append(adapted)
        if group and not children:
            fail(f"Docs navigation group is empty: {node.get('id')}")
        return {
            "page": resolved,
            "url": f"@group/{node['id']}" if group else docs_nav_url(resolved),
            "children": children,
            **({"group": node["id"]} if group else {}),
        }

    sections = [adapt(group, group=True) for group in groups_for_materialization]
    if any(section is None for section in sections):
        fail("one or more Docs navigation group pages are missing")

    active_path_by_url: dict[str, list[str]] = {}
    children_by_url: dict[str, list[str]] = {
        docs_nav_url("/docs"): [section["page"] for section in sections]
    }

    def index_node(node: dict, ancestors: list[str]) -> None:
        current_path = [*ancestors, node["url"]]
        if not node.get("group"):
            active_path_by_url[node["url"]] = current_path
            if node["children"]:
                children_by_url[node["url"]] = [
                    child["page"] for child in node["children"]
                ]
        for child in node["children"]:
            index_node(child, current_path)

    for section in sections:
        index_node(section, [])

    materialized = {
        "schemaVersion": 1,
        "groups": groups,
        "sections": sections,
        "active_path_by_url": active_path_by_url,
        "children_by_url": children_by_url,
    }
    nav_path.write_text(
        json.dumps(materialized, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return {
        "groups": len(sections),
        "pages": len(active_path_by_url),
        "removed": removed,
        "scopedLinks": scoped_links,
        "treeSha256": docs_navigation_tree_sha256(sections),
    }


LEGACY_WECHAT_IMAGE_RE = re.compile(
    r'<img\b(?=[^>]*\bsrc="(?:https://github\.com/apache/(?:incubator-)?hugegraph-doc/'
    r"blob/master/assets/images/wechat\.png\?raw=true|https://raw\.githubusercontent\.com/"
    r'apache/(?:incubator-)?hugegraph-doc/master/assets/images/wechat\.png)")'
    r'(?=[^>]*\bwidth="(?P<width>200|300)")[^>]*?/?>',
    re.IGNORECASE,
)


def replace_legacy_wechat_images(source: str, language: str) -> tuple[str, int]:
    """Localize legacy WeChat images regardless of their historical alt text."""
    if language not in {"en", "cn"}:
        fail(f"unsupported legacy image language: {language}")
    alt = (
        "Apache HugeGraph WeChat QR Code"
        if language == "en"
        else "Apache HugeGraph 微信公众号二维码"
    )

    def replacement(match: re.Match) -> str:
        width = int(match.group("width"))
        height = 63 if width == 200 else 94
        return (
            f"![{alt}](/images/docs/community/wechat.png)"
            f'{{width="{width}" height="{height}"}}'
        )

    return LEGACY_WECHAT_IMAGE_RE.subn(replacement, source)


def repair_historical_performance_routes(path: pathlib.Path) -> int:
    """Restore the misspelled directory name used by pinned historical refs."""
    source = path.read_text(encoding="utf-8")
    corrected = source.count("performance/api-performance")
    historical = source.count("performance/api-preformance")
    if corrected + historical != 3:
        fail(
            f"expected 3 historical performance routes in {path}, "
            f"found {corrected + historical}"
        )
    if corrected == 0:
        return 0
    path.write_text(
        source.replace("performance/api-performance", "performance/api-preformance"),
        encoding="utf-8",
    )
    return corrected


MARKDOWN_ATX_HEADING_RE = re.compile(
    r"^(?P<indent> {0,3})(?P<marks>#{1,6})(?P<spacing>[ \t]+)(?P<body>.*)$"
)
MARKDOWN_FENCE_OPEN_RE = re.compile(
    r"^ {0,3}(?P<marker>`{3,}|~{3,})(?:[^\r\n]*)?(?:\r?\n)?$"
)


def normalize_historical_server_headings(path: pathlib.Path) -> int:
    """Promote legacy Server headings without touching fenced examples."""
    source = path.read_text(encoding="utf-8")
    lines = source.splitlines(keepends=True)
    headings: list[tuple[int, re.Match[str]]] = []
    fence_character: str | None = None
    fence_length = 0

    for index, line in enumerate(lines):
        line_without_ending = line.rstrip("\r\n")
        if fence_character is not None:
            closing = re.match(
                rf"^ {{0,3}}{re.escape(fence_character)}{{{fence_length},}}[ \t]*$",
                line_without_ending,
            )
            if closing:
                fence_character = None
                fence_length = 0
            continue

        opening = MARKDOWN_FENCE_OPEN_RE.match(line)
        if opening:
            marker = opening.group("marker")
            fence_character = marker[0]
            fence_length = len(marker)
            continue

        heading = MARKDOWN_ATX_HEADING_RE.match(line_without_ending)
        if heading:
            headings.append((index, heading))

    if fence_character is not None:
        fail(f"unterminated Markdown fence in historical Server page: {path}")
    if not headings:
        fail(f"no Markdown headings found in historical Server page: {path}")

    first_level = len(headings[0][1].group("marks"))
    if first_level == 2:
        shift = 0
    elif first_level == 3:
        shift = 1
    else:
        fail(
            f"unexpected first heading level in historical Server page {path}: "
            f"h{first_level}"
        )

    previous_level: int | None = None
    for _, heading in headings:
        normalized_level = len(heading.group("marks")) - shift
        if normalized_level < 2:
            fail(f"heading would collide with the page title in {path}")
        if previous_level is not None and normalized_level > previous_level + 1:
            fail(
                f"heading level skips from h{previous_level} to h{normalized_level} "
                f"in {path}"
            )
        previous_level = normalized_level

    if shift == 0:
        return 0

    for index, heading in headings:
        newline = "\r\n" if lines[index].endswith("\r\n") else "\n"
        if not lines[index].endswith(("\n", "\r")):
            newline = ""
        lines[index] = (
            heading.group("indent")
            + heading.group("marks")[shift:]
            + heading.group("spacing")
            + heading.group("body")
            + newline
        )
    path.write_text("".join(lines), encoding="utf-8")
    return len(headings)


LEGACY_EXACT_CONTENT_FIXES = {
    "1.5": (
        (
            "cn",
            "docs/quickstart/computing/hugegraph-computer.md",
            "/docs/clients/restful-api/graphs/"
            "#634-modify-graphs-read-mode-this-operation-requires-administrator-privileges",
            "/docs/clients/restful-api/graphs/"
            "#634-设置某个图的读模式该操作需要管理员权限",
            1,
        ),
        (
            "cn",
            "docs/quickstart/hugegraph/hugegraph-server.md",
            "/cn/docs/quickstart/hugegraph-server/"
            "#511-%E5%90%AF%E5%8A%A8-server-%E7%9A%84%E6%97%B6%E5%80%99"
            "%E5%88%9B%E5%BB%BA%E7%A4%BA%E4%BE%8B%E5%9B%BE",
            "/cn/docs/quickstart/hugegraph-server/"
            "#518-%E5%90%AF%E5%8A%A8-server-%E7%9A%84%E6%97%B6%E5%80%99"
            "%E5%88%9B%E5%BB%BA%E7%A4%BA%E4%BE%8B%E5%9B%BE",
            1,
        ),
        (
            "cn",
            "docs/quickstart/hugegraph/hugegraph-server.md",
            "#33-使用-docker-容器",
            "#31-使用-docker-容器-便于测试",
            1,
        ),
        (
            "en",
            "docs/quickstart/hugegraph/hugegraph-server.md",
            "/docs/config/config-authentication"
            "#Use-docker-to-enble-authentication-mode",
            "/docs/config/config-authentication/"
            "#use-docker-to-enable-authentication-mode",
            1,
        ),
        (
            "en",
            "docs/quickstart/hugegraph/hugegraph-server.md",
            "#33-use-docker-container",
            "#31-use-docker-container-convenient-for-testdev",
            1,
        ),
        (
            "en",
            "docs/quickstart/hugegraph/hugegraph-server.md",
            '<img src="/docs/images/images-server/31docker-option.jpg" '
            'alt="image" style="width:33%;">',
            '<img src="/docs/images/images-server/31docker-option.jpg" '
            'alt="Docker Desktop settings for a HugeGraph container" '
            'style="width:33%;">',
            1,
        ),
        (
            "en",
            "docs/quickstart/hugegraph/hugegraph-server.md",
            '<img src="/docs/images/images-server/swagger-ui.png" alt="image">',
            '<img src="/docs/images/images-server/swagger-ui.png" '
            'alt="HugeGraph RESTful API endpoints in Swagger UI">',
            1,
        ),
        (
            "en",
            "docs/quickstart/hugegraph/hugegraph-server.md",
            '<img src="/docs/images/images-server/'
            'swagger-ui-where-set-auth-example.png" alt="image">',
            '<img src="/docs/images/images-server/'
            'swagger-ui-where-set-auth-example.png" '
            'alt="Authorize button in the HugeGraph Swagger UI">',
            1,
        ),
        (
            "en",
            "docs/quickstart/hugegraph/hugegraph-server.md",
            '<img src="/docs/images/images-server/'
            'swagger-ui-set-auth-example.png" alt="image">',
            '<img src="/docs/images/images-server/'
            'swagger-ui-set-auth-example.png" '
            'alt="Basic and Bearer credential fields in the Swagger UI '
            'authorization dialog">',
            1,
        ),
        (
            "cn",
            "docs/quickstart/hugegraph/hugegraph-server.md",
            '<img src="/docs/images/images-server/31docker-option.jpg" '
            'alt="image" style="width:33%;">',
            '<img src="/docs/images/images-server/31docker-option.jpg" '
            'alt="Docker Desktop 中 HugeGraph 容器的运行设置" '
            'style="width:33%;">',
            1,
        ),
        (
            "cn",
            "docs/quickstart/hugegraph/hugegraph-server.md",
            '<img src="/docs/images/images-server/swagger-ui.png" alt="image">',
            '<img src="/docs/images/images-server/swagger-ui.png" '
            'alt="Swagger UI 中的 HugeGraph RESTful API 接口列表">',
            1,
        ),
        (
            "cn",
            "docs/quickstart/hugegraph/hugegraph-server.md",
            '<img src="/docs/images/images-server/'
            'swagger-ui-where-set-auth-example.png" alt="image">',
            '<img src="/docs/images/images-server/'
            'swagger-ui-where-set-auth-example.png" '
            'alt="HugeGraph Swagger UI 中的 Authorize 按钮">',
            1,
        ),
        (
            "cn",
            "docs/quickstart/hugegraph/hugegraph-server.md",
            '<img src="/docs/images/images-server/'
            'swagger-ui-set-auth-example.png" alt="image">',
            '<img src="/docs/images/images-server/'
            'swagger-ui-set-auth-example.png" '
            'alt="Swagger UI 授权对话框中的 Basic 和 Bearer 凭据输入框">',
            1,
        ),
    ),
    "1.7": (
        (
            "cn",
            "docs/quickstart/computing/hugegraph-computer.md",
            "/docs/clients/restful-api/graphs/"
            "#634-modify-graphs-read-mode-this-operation-requires-administrator-privileges",
            "/docs/clients/restful-api/graphs/"
            "#634-设置某个图的读模式该操作需要管理员权限",
            1,
        ),
    ),
}


def apply_exact_legacy_content_fixes(assembly: pathlib.Path, version: str) -> int:
    """Apply version, language, and path-bound historical content repairs."""
    fixes = LEGACY_EXACT_CONTENT_FIXES.get(version)
    if fixes is None:
        fail(f"unsupported exact legacy content-fix version: {version}")
    fixed = 0
    for language, relative, old, new, expected_count in fixes:
        path = assembly / "content" / language / relative
        source = path.read_text(encoding="utf-8")
        count = source.count(old)
        if count == 0 and source.count(new) == expected_count:
            # A newer source snapshot may already contain this normalized
            # historical link. Treat that state as idempotently repaired.
            continue
        if count != expected_count:
            fail(
                f"expected {expected_count} exact historical content match(es) "
                f"for {version}/{language}/{relative}, found {count}"
            )
        path.write_text(source.replace(old, new), encoding="utf-8")
        fixed += count
    return fixed


def first_existing_path(assembly: pathlib.Path, candidates: tuple[str, ...]) -> pathlib.Path:
    """Resolve one version-specific content path without guessing missing files."""
    matches = [assembly / candidate for candidate in candidates if (assembly / candidate).is_file()]
    if len(matches) != 1:
        fail(f"expected exactly one historical path, found {len(matches)}: {candidates!r}")
    return matches[0]


def ensure_legacy_config_tables_wide(
    path: pathlib.Path,
    headers: tuple[tuple[str, ...], ...] = (("config option", "default value", "description"),),
    required_row: str | None = None,
    config_key_row: str | None = None,
) -> int:
    """Opt frozen technical catalogs into OINK's native horizontal table layout."""
    source = path.read_text(encoding="utf-8")
    lines = source.splitlines(keepends=True)
    allowed_headers = {tuple(cell.lower() for cell in header) for header in headers}
    result: list[str] = []
    fence: str | None = None
    fixed = 0
    index = 0

    def parts(line: str) -> tuple[str, str]:
        # Consume only Markdown's permitted table/fence indentation. Residual
        # whitespace belongs to an indented code example, including in quotes.
        match = re.match(r"^( {0,3}(?:>[ \t]? {0,3})?)(.*)$", line.rstrip("\r\n"))
        assert match
        return match[1], match[2]

    while index < len(lines):
        prefix, body = parts(lines[index])
        if fence is not None:
            if re.fullmatch(rf"{re.escape(fence[0])}{{{len(fence)},}}[ \t]*", body):
                fence = None
        else:
            opening = MARKDOWN_FENCE_OPEN_RE.match(body) if body.startswith(("```", "~~~")) else None
            if opening:
                fence = opening.group("marker")
            elif (body.startswith("|")
                  and tuple(cell.strip().lower() for cell in body.strip().strip("|").split("|"))
                  in allowed_headers
                  and index + 1 < len(lines)
                  and parts(lines[index + 1])[0].strip() == prefix.strip()
                  and re.fullmatch(r"\|(?:[ \t]*:?-{3,}:?[ \t]*\|){"
                                   + str(len(body.strip().strip("|").split("|"))) + "}",
                                   parts(lines[index + 1])[1].strip())):
                end = index + 2
                while end < len(lines) and parts(lines[end])[0].strip() == prefix.strip() and parts(lines[end])[1].startswith("|"):
                    end += 1
                result.extend(lines[index:end])
                table_rows = lines[index + 2:end]
                if required_row and not any(required_row in line for line in table_rows):
                    index = end
                    continue
                classes = ["td-table--wide"]
                if config_key_row and any(config_key_row in line for line in table_rows):
                    classes.append("hg-config-keys")
                attribute = parts(lines[end])[1].strip() if end < len(lines) and parts(lines[end])[0].strip() == prefix.strip() else ""
                if attribute.startswith("{") and attribute.endswith("}"):
                    missing_classes = [
                        class_name
                        for class_name in classes
                        if not re.search(
                            rf"(?<![\w-]){re.escape(class_name)}(?![\w-])",
                            attribute,
                        )
                    ]
                    if missing_classes:
                        closing = lines[end].rfind("}")
                        class_markers = " ".join(f".{class_name}" for class_name in missing_classes)
                        result.append(lines[end][:closing] + " " + class_markers + lines[end][closing:])
                        fixed += 1
                    else:
                        result.append(lines[end])
                    end += 1
                else:
                    if not result[-1].endswith("\n"):
                        result[-1] += "\n"
                    class_markers = " ".join(f".{class_name}" for class_name in classes)
                    result.append(prefix + "{" + class_markers + "}\n")
                    fixed += 1
                index = end
                continue
        result.append(lines[index])
        index += 1
    if fixed:
        path.write_text("".join(result), encoding="utf-8")
    return fixed


def apply_known_legacy_fixes(assembly: pathlib.Path, version: str) -> int:
    fixed = 0
    if version in {"1.7", "1.5", "1.3", "1.0"}:
        if version in LEGACY_EXACT_CONTENT_FIXES:
            fixed += apply_exact_legacy_content_fixes(assembly, version)
        for language in ("en", "cn"):
            language_prefix = "/cn" if language == "cn" else ""
            legacy_metadata = (
                ("CLA.md", "Contributor Agreement", "Contributor Agreement"),
                (
                    "performance/hugegraph-benchmark-0.4.4.md",
                    "HugeGraph 0.4.4 Benchmark"
                    if language == "en"
                    else "HugeGraph 0.4.4 性能测试",
                    "HugeGraph 0.4.4 Benchmark"
                    if language == "en"
                    else "HugeGraph 0.4.4 性能测试",
                ),
            )
            for relative, title, link_title in legacy_metadata:
                page = assembly / f"content/{language}/docs/{relative}"
                if page.is_file():
                    fixed += ensure_frontmatter(
                        page, title=title, link_title=link_title, weight=100
                    )
            cla = assembly / f"content/{language}/docs/CLA.md"
            if cla.is_file():
                fixed += ensure_search_excluded(cla)
            search_metadata = (
                (
                    "config/config-option.md",
                    ("gremlin.graph", "rest-server.properties", "hugegraph.properties"),
                ),
                (
                    "quickstart/hugegraph/hugegraph-hstore.md",
                    (
                        "server.port",
                        "REST port" if language == "en" else "REST 端口",
                        "Store REST port" if language == "en" else "Store REST 端口",
                    ),
                ),
            )
            for relative, keywords in search_metadata:
                page = assembly / f"content/{language}/docs/{relative}"
                if page.is_file():
                    fixed += ensure_search_metadata(page, keywords=keywords, boost=1.5)
            # Frozen technical catalogs formerly depended on global table CSS.
            # Bind native layout to audited paths and headers, never all tables.
            config_headers = (("config option", "default value", "description"),)
            catalogs = [
                ("config/config-option.md", config_headers, None),
                ("config/config-computer.md", config_headers, None),
                ("quickstart/toolchain/hugegraph-tools.md", (
                    ("Global Variable", "Environment Variable", "Example"),
                    ("全局变量", "环境变量", "示例"),
                ), None),
                ("quickstart/toolchain/hugegraph-loader.md", (
                    ("Parameter", "Default value", "Required or not", "Description"),
                    ("参数", "默认值", "是否必传", "描述信息"),
                ), None),
            ]
            if version == "1.7":
                environment_headers = (
                    ("Variable", "Required", "Default", "Description"),
                    ("变量", "必填", "默认值", "描述"),
                )
                catalogs.extend([
                    ("clients/restful-api/graphspace.md", (
                        ("Name", "Required", "Type", "Default", "Range/Note", "Description"),
                        ("Name", "Required", "Type", "Range/Note", "Description"),
                        ("名称", "是否必填", "类型", "默认值", "取值范围", "说明"),
                    ), None),
                    ("quickstart/toolchain/hugegraph-hubble.md", (
                        ("Configuration Item", "Default Value", "Description"),
                        ("配置项", "默认值", "说明"),
                    ), "gremlin.vertex_degree_limit"),
                    ("quickstart/hugegraph-ai/config-reference.md", (
                        ("Purpose", "API base", "Key", "Model", "Default maximum tokens"),
                        ("Purpose", "Host", "Port", "Model"),
                        ("用途", "API 地址", "密钥", "模型", "最大 token 默认值"),
                        ("用途", "主机", "端口", "模型"),
                    ), None),
                    ("quickstart/hugegraph/hugegraph-pd.md", environment_headers, None),
                    ("quickstart/hugegraph/hugegraph-hstore.md", environment_headers, None),
                ])
            for relative, headers, required_row in catalogs:
                page = assembly / f"content/{language}/docs/{relative}"
                if page.is_file():
                    config_key_row = (
                        "rocksdb.use_direct_io_for_flush_and_compaction"
                        if relative == "config/config-option.md"
                        else None
                    )
                    fixed += ensure_legacy_config_tables_wide(
                        page,
                        headers,
                        required_row,
                        config_key_row=config_key_row,
                    )
            summary_path = assembly / f"content/{language}/docs/SUMMARY.md"
            if version in {"1.7", "1.5"}:
                fixed += repair_historical_performance_routes(summary_path)
            fixed += normalize_historical_server_headings(
                first_existing_path(
                    assembly,
                    (
                        f"content/{language}/docs/quickstart/hugegraph/hugegraph-server.md",
                        f"content/{language}/docs/quickstart/hugegraph-server.md",
                    ),
                )
            )
            replacements = []
            if language == "cn":
                replacements.append(
                    (
                        "/cn/docs/quickstart/hugegraph-server",
                        "/cn/docs/quickstart/hugegraph/hugegraph-server",
                    )
                )
            replacements.extend(
                [
                    ("/en/docs/", "/docs/"),
                    (
                        "/dcos/clients/restful-api",
                        f"{language_prefix}/docs/clients/restful-api/",
                    ),
                    (
                        "/docs/quickstart/hugegraph-studio",
                        f"{language_prefix}/docs/quickstart/toolchain/hugegraph-hubble",
                    ),
                    (
                        "/docs/quickstart/hugegraph-server",
                        f"{language_prefix}/docs/quickstart/hugegraph/hugegraph-server",
                    ),
                    (
                        "/clients/gremlin-console.html",
                        f"{language_prefix}/docs/clients/gremlin-console/",
                    ),
                    (
                        "/clients/hugegraph-api.html",
                        f"{language_prefix}/docs/clients/restful-api/",
                    ),
                    (
                        "./hugegraph-style.xml",
                        "https://github.com/apache/hugegraph/blob/"
                        f"release-{version}.0/style/checkstyle.xml",
                    ),
                ]
            )
            image_urls = {
                "http://tinkerpop.apache.org/docs/3.4.0/images/tinkerpop-modern.png": "/images/docs/graphs/tinkerpop-modern.png",
                "https://hugegraph.apache.org/docs/images/gradio-kg.png": "/images/docs/hugegraph-ai/gradio-kg.jpg",
                "https://github.com/user-attachments/assets/f3366d46-2e31-4638-94c4-7214951ef77a": "/images/docs/hugegraph-ai/quick-start-01.png",
                "https://github.com/user-attachments/assets/33698062-e46b-4757-8b5e-93e8f10eae65": "/images/docs/hugegraph-ai/quick-start-02.png",
                "https://github.com/user-attachments/assets/26641e09-249f-4b3a-8013-16dc9383d333": "/images/docs/hugegraph-ai/quick-start-03.jpg",
                "https://github.com/user-attachments/assets/b49e269f-eaec-40b1-8d8f-9e409821d75d": "/images/docs/hugegraph-ai/quick-start-04.png",
                "https://github.com/user-attachments/assets/7d4496a3-d44c-4491-9463-8e93595dfa45": "/images/docs/hugegraph-ai/quick-start-05.jpg",
                "https://github.com/user-attachments/assets/fc678369-261d-49ea-a289-1ca6ade5ca55": "/images/docs/hugegraph-ai/quick-start-06.png",
                "https://github.com/user-attachments/assets/d2a72f45-488c-4099-968b-a11816655ba0": "/images/docs/hugegraph-ai/quick-start-07.png",
                "https://github.com/user-attachments/assets/d2a72f45-488c-4499-968b-a11816655ba0": "/images/docs/hugegraph-ai/quick-start-07.png",
                "https://github.com/user-attachments/assets/fd150f87-27f8-48e5-8a55-319ec039b7e0": "/images/docs/hugegraph-ai/quick-start-08.png",
            }
            replacements.extend(image_urls.items())
            replacements.extend(
                [
                    (
                        "[![License](https://img.shields.io/badge/license-Apache%202-0E78BA.svg)](https://www.apache.org/licenses/LICENSE-2.0.html)",
                        "[Apache License 2.0](https://www.apache.org/licenses/LICENSE-2.0.html)",
                    ),
                    (
                        "[![Ask DeepWiki](https://deepwiki.com/badge.svg)](https://deepwiki.com/apache/incubator-hugegraph-ai)",
                        "[Ask DeepWiki](https://deepwiki.com/apache/incubator-hugegraph-ai)",
                    ),
                    (
                        "[![contributors graph](https://contrib.rocks/image?repo=apache/incubator-hugegraph-ai)](https://github.com/apache/incubator-hugegraph-ai/graphs/contributors)",
                        "[View the HugeGraph-AI contributors](https://github.com/apache/incubator-hugegraph-ai/graphs/contributors).",
                    ),
                ]
            )
            contribution_images = (
                (
                    '<img width="884" alt="image" src="https://user-images.githubusercontent.com/9625821/159643158-8bf72c0a-93c3-4a58-8912-7b2ab20ced1d.png">',
                    "Fork the HugeGraph repository on GitHub"
                    if language == "en"
                    else "在 GitHub 上 Fork HugeGraph 仓库",
                    "/images/docs/contribution/github-fork.png",
                    884,
                    462,
                ),
                (
                    '<img width="1280" alt="image" src="https://user-images.githubusercontent.com/9625821/163524204-7fe0e6bf-9c8b-4b1a-ac65-6a0ac423eb16.png">',
                    "Authenticate a Git push with a personal access token"
                    if language == "en"
                    else "使用个人访问令牌认证 Git 推送",
                    "/images/docs/contribution/github-authentication.png",
                    1280,
                    422,
                ),
                (
                    '<img width="1280" alt="image" src="https://user-images.githubusercontent.com/9625821/163522445-2a50a72a-dea2-434f-9868-3a0d40d0d037.png">',
                    "Verify the commit email address in GitHub"
                    if language == "en"
                    else "在 GitHub 中验证提交邮箱",
                    "/images/docs/contribution/github-email.png",
                    1280,
                    592,
                ),
            )
            replacements.extend(
                (
                    raw,
                    f'![{alt}]({url}){{width="{width}" height="{height}"}}',
                )
                for raw, alt, url, width, height in contribution_images
            )
            for path in sorted((assembly / f"content/{language}").rglob("*.md")):
                text = path.read_text(encoding="utf-8")
                rendered, wechat_count = replace_legacy_wechat_images(text, language)
                fixed += wechat_count
                for old, new in replacements:
                    count = rendered.count(old)
                    rendered = rendered.replace(old, new)
                    fixed += count
                if rendered != text:
                    path.write_text(rendered, encoding="utf-8")
        if fixed < 4:
            fail(f"expected known historical route fixes for {version}, found {fixed}")
    return fixed


def is_canonical_origin(origin: str) -> bool:
    """Return whether ``origin`` is the production site origin."""
    parts = urllib.parse.urlsplit(origin.rstrip("/") + "/")
    canonical = urllib.parse.urlsplit(CANONICAL_ORIGIN)
    return (
        parts.scheme == canonical.scheme
        and parts.netloc.lower() in {canonical.netloc, canonical.netloc + ":443"}
        and parts.path == canonical.path
    )


def version_root_url(
    entry: dict,
    origin: str,
    historical_origin: str | None,
    mounted: frozenset[str] | set[str] | tuple[str, ...],
) -> str:
    """Return the URL prefix (no trailing slash) of one version's routes.

    One policy serves the version menu, the switch contract and
    ``version-doc-link``. Latest lives on ``origin``; it is listed as an
    absolute entry only when it is the single rendered version. A mounted
    archive is same-origin and root-relative (``/<publishPath>``). An
    unmounted archive uses ``historical_origin`` (default ``origin``): on
    production it keeps the ``legacyPublishPath`` form, which the
    pre-cutover site serves and the post-cutover ``.htaccess`` redirects to
    the native root; any other origin serves the native ``/<id>/`` root.
    """
    if not entry["archived"]:
        return origin.rstrip("/")
    if entry["id"] in mounted:
        return native_version_root(entry, origin)
    entry_origin = historical_origin if historical_origin is not None else origin
    path = entry["publishPath"]
    if is_canonical_origin(entry_origin):
        path = entry.get("legacyPublishPath") or ""
        if not path:
            fail(f"unmounted archive {entry['id']} has no legacyPublishPath")
    return base_url(entry_origin, path).rstrip("/")


def version_urls(
    manifest: dict,
    origin: str,
    language: str = "en",
    historical_origin: str | None = None,
    mounted: frozenset[str] | set[str] | tuple[str, ...] = (),
) -> list[dict]:
    """Language Docs-root URL of every configured version, in manifest order."""
    if language not in {"en", "cn"}:
        fail(f"unsupported version-menu language: {language}")
    language_prefix = "cn/" if language == "cn" else ""
    return [
        {
            "version": entry["id"],
            "name": entry["name"],
            "url": (
                version_root_url(entry, origin, historical_origin, mounted)
                + f"/{language_prefix}docs/"
            ),
            "pagelinks": False,
        }
        for entry in manifest["versions"]
    ]


def language_version_params(
    manifest: dict,
    origin: str,
    language: str,
    historical_origin: str | None = None,
    mounted: frozenset[str] | set[str] | tuple[str, ...] = (),
) -> dict:
    """Build language-preserving version selector and archive-banner params."""
    if language not in {"en", "cn"}:
        fail(f"unsupported version-menu language: {language}")
    return {
        "version_menu": "Releases" if language == "en" else "版本",
        "versions": version_urls(manifest, origin, language, historical_origin, mounted),
        "url_latest_version": urllib.parse.urljoin(
            origin.rstrip("/") + "/",
            "cn/docs/" if language == "cn" else "docs/",
        ),
    }


def require_safe_url_syntax(value: str) -> None:
    """Reject separators whose browser meaning differs from RFC urlsplit."""
    if "\\" in value:
        fail(f"unsafe URL syntax: {value}")


def require_safe_http_authority(parts: urllib.parse.SplitResult, value: str) -> None:
    """Reject authority syntax that browsers normalize differently from urlsplit."""
    if parts.scheme.lower() not in {"http", "https"} or not parts.netloc:
        return
    if not parts.netloc.isascii() or any(
        char in parts.netloc for char in ("@", "\\", "%")
    ):
        fail(f"unsafe URL authority: {value}")


def normalize_logical_docs_route(_version: str, relative: str) -> str:
    """Normalize reviewed route moves without treating aliases as pages."""
    normalized = relative.strip("/")
    normalized = normalized.replace(
        "performance/api-preformance", "performance/api-performance"
    )
    return normalized


def docs_target_parts(target: str) -> tuple[str, str]:
    """Return locale and relative Docs path for one route-map target."""
    normalized = target.strip("/")
    if normalized == "docs":
        return "en", ""
    if normalized.startswith("docs/"):
        return "en", normalized.removeprefix("docs/")
    if normalized == "cn/docs":
        return "cn", ""
    if normalized.startswith("cn/docs/"):
        return "cn", normalized.removeprefix("cn/docs/")
    fail(f"route-map target is outside Docs: {target}")


def canonical_docs_pages(root: pathlib.Path, version: str) -> dict[str, str]:
    """Inventory canonical Docs pages, excluding redirect aliases and print views."""
    pages: dict[str, str] = {}
    for language, docs_root in (
        ("en", root / "docs"),
        ("cn", root / "cn/docs"),
    ):
        if not docs_root.is_dir():
            fail(f"route-map Docs root is missing for {version}: {docs_root}")
        for path in sorted(docs_root.rglob("index.html")):
            document = DocumentParser()
            document.feed(path.read_text(encoding="utf-8"))
            if refresh_target(document):
                continue
            relative = path.parent.relative_to(docs_root).as_posix()
            relative = "" if relative == "." else relative
            logical_relative = normalize_logical_docs_route(version, relative)
            logical_id = f"{language}:{logical_relative}"
            target = (
                ("cn/docs/" if language == "cn" else "docs/")
                + (relative.rstrip("/") + "/" if relative else "")
            )
            previous = pages.get(logical_id)
            if previous is not None and previous != target:
                fail(
                    f"ambiguous canonical route for {version} {logical_id}: "
                    f"{previous} and {target}"
                )
            pages[logical_id] = target
    return pages


def docs_alias_equivalence_edges(
    root: pathlib.Path,
    entry: dict,
    canonical_pages: dict[str, str],
    expected_base: str | None = None,
) -> set[tuple[str, str]]:
    """Return locale-preserving logical edges declared by static Docs aliases.

    ``expected_base`` is the version's exact rendered baseURL from
    ``build-metadata/versions.json``; Hugo writes absolute alias targets
    against it. Without one, only root-relative aliases can resolve.
    """
    version = entry["id"]
    prefix = "/" + entry["publishPath"].strip("/") if entry["publishPath"] else ""
    if expected_base is None:
        expected_base = base_url("https://artifact.invalid/", entry["publishPath"])
    elif not isinstance(expected_base, str) or not urllib.parse.urlsplit(
        expected_base
    ).path.endswith(f"{prefix}/"):
        fail(f"route-map artifact baseURL is invalid for {version}: {expected_base!r}")
    prefix = deployment_prefix(expected_base)
    aliases: dict[str, tuple[str, str, pathlib.Path]] = {}
    for language, docs_root in (
        ("en", root / "docs"),
        ("cn", root / "cn/docs"),
    ):
        if not docs_root.is_dir():
            fail(f"route-map Docs root is missing for {version}: {docs_root}")
        for path in sorted(docs_root.rglob("index.html")):
            document = DocumentParser()
            document.feed(path.read_text(encoding="utf-8"))
            redirect = refresh_target(document)
            if redirect is None:
                continue
            target_path = validate_artifact_alias_target(
                redirect,
                root,
                entry,
                expected_base,
                path.relative_to(root).as_posix(),
            )
            if prefix and (
                target_path == prefix or target_path.startswith(prefix + "/")
            ):
                target_path = target_path[len(prefix) :] or "/"
            try:
                target_language, target_relative = docs_target_parts(target_path)
            except SystemExit:
                continue
            if target_language != language:
                fail(
                    f"route-map alias changes locale for {version}: "
                    f"{path.relative_to(root)} -> {redirect}"
                )
            source_relative = path.parent.relative_to(docs_root).as_posix()
            source_relative = "" if source_relative == "." else source_relative
            source_route = (
                ("cn/docs/" if language == "cn" else "docs/")
                + (source_relative.rstrip("/") + "/" if source_relative else "")
            )
            target_route = (
                ("cn/docs/" if target_language == "cn" else "docs/")
                + (target_relative.rstrip("/") + "/" if target_relative else "")
            )
            source_id = (
                f"{language}:"
                f"{normalize_logical_docs_route(version, source_relative)}"
            )
            previous = aliases.get(source_route)
            alias = (source_id, target_route, path)
            if previous is not None and previous != alias:
                fail(
                    f"route-map alias is ambiguous for {version}: "
                    f"{source_route}"
                )
            aliases[source_route] = alias

    canonical_ids_by_target = {
        target: logical_id for logical_id, target in canonical_pages.items()
    }
    canonical_targets = set(canonical_ids_by_target)
    edges: set[tuple[str, str]] = set()
    for source_route, (source_id, target_route, path) in aliases.items():
        visited = {source_route}
        candidate = target_route
        while candidate not in canonical_targets:
            if candidate in visited:
                fail(
                    f"route-map alias cycle for {version}: "
                    f"{path.relative_to(root)} -> {candidate}"
                )
            visited.add(candidate)
            chained = aliases.get(candidate)
            if chained is None:
                fail(
                    f"route-map alias target is missing for {version}: "
                    f"{path.relative_to(root)} -> {candidate}"
                )
            candidate = chained[1]
        target_id = canonical_ids_by_target[candidate]
        if source_id != target_id:
            edges.add(tuple(sorted((source_id, target_id))))
    return edges


def equivalence_groups(
    edges: set[tuple[str, str]], logical_ids: set[str]
) -> list[list[str]]:
    """Build deterministic disjoint components from reviewed alias edges."""
    graph: dict[str, set[str]] = {}
    for left, right in edges:
        if left not in logical_ids or right not in logical_ids:
            continue
        graph.setdefault(left, set()).add(right)
        graph.setdefault(right, set()).add(left)
    groups = []
    unseen = set(graph)
    while unseen:
        pending = [min(unseen)]
        component = set()
        while pending:
            logical_id = pending.pop()
            if logical_id in component:
                continue
            component.add(logical_id)
            pending.extend(sorted(graph.get(logical_id, ()), reverse=True))
        unseen.difference_update(component)
        if len(component) > 1:
            groups.append(sorted(component))
    return sorted(groups)


def generate_version_routes(
    artifact_roots: dict[str, pathlib.Path],
    manifest: dict,
    base_urls: dict[str, str] | None = None,
) -> dict:
    """Generate the reviewed cross-version logical page map deterministically."""
    version_ids = manifest_version_ids(manifest)
    if set(artifact_roots) != set(version_ids):
        fail(
            "route-map artifacts must contain exactly: "
            + ", ".join(version_ids)
        )
    inventories = {
        version: canonical_docs_pages(artifact_roots[version], version)
        for version in version_ids
    }
    logical_ids = sorted(
        {logical_id for pages in inventories.values() for logical_id in pages}
    )
    entries = {entry["id"]: entry for entry in manifest["versions"]}
    alias_edges = set().union(
        *(
            docs_alias_equivalence_edges(
                artifact_roots[version],
                entries[version],
                inventories[version],
                None if base_urls is None else base_urls[version],
            )
            for version in version_ids
        )
    )
    result = {
        "schemaVersion": 1,
        "versions": list(version_ids),
        "pages": {
            logical_id: {
                version: inventories[version].get(logical_id)
                for version in version_ids
            }
            for logical_id in logical_ids
        },
        "equivalents": equivalence_groups(alias_edges, set(logical_ids)),
    }
    validate_version_routes(result, manifest)
    return result


def validate_version_routes(data: dict, manifest: dict) -> dict:
    """Fail closed on route-map shape, ordering, locale, and target syntax."""
    version_ids = manifest_version_ids(manifest)
    if not isinstance(data, dict) or set(data) != {
        "schemaVersion",
        "versions",
        "pages",
        "equivalents",
    }:
        fail("invalid version route-map top-level fields")
    if data["schemaVersion"] != 1 or data["versions"] != list(version_ids):
        fail("invalid version route-map schema or version order")
    pages = data["pages"]
    if not isinstance(pages, dict) or not pages:
        fail("version route-map pages must be a non-empty object")
    for logical_id, targets in pages.items():
        if (
            not isinstance(logical_id, str)
            or ":" not in logical_id
            or logical_id.split(":", 1)[0] not in {"en", "cn"}
        ):
            fail(f"invalid version route-map logical ID: {logical_id!r}")
        language, relative = logical_id.split(":", 1)
        if (
            relative.startswith("/")
            or relative.endswith("/")
            or ".." in pathlib.PurePosixPath(relative).parts
        ):
            fail(f"invalid version route-map logical path: {logical_id}")
        if not isinstance(targets, dict) or list(targets) != list(version_ids):
            fail(f"invalid version route-map target order: {logical_id}")
        for version, target in targets.items():
            if target is None:
                continue
            if (
                not isinstance(target, str)
                or target.startswith("/")
                or not target.endswith("/")
                or "?" in target
                or "#" in target
                or ".." in pathlib.PurePosixPath(target).parts
                or target.startswith("versions/")
            ):
                fail(
                    f"invalid version route-map target for "
                    f"{logical_id} {version}: {target!r}"
                )
            target_language, target_relative = docs_target_parts(target)
            if target_language != language:
                fail(
                    f"version route-map target changes locale: "
                    f"{logical_id} -> {target}"
                )
            if normalize_logical_docs_route(version, target_relative) != relative:
                fail(
                    f"version route-map target/logical mismatch for "
                    f"{logical_id} {version}: {target}"
                )
    equivalents = data["equivalents"]
    if not isinstance(equivalents, list):
        fail("version route-map equivalents must be an array")
    if not all(
        isinstance(group, list)
        and all(isinstance(logical_id, str) for logical_id in group)
        for group in equivalents
    ):
        fail("invalid version route-map equivalent group types")
    if equivalents != sorted(equivalents):
        fail("version route-map equivalent groups must be ordered")
    seen_equivalents: set[str] = set()
    for group in equivalents:
        if (
            not isinstance(group, list)
            or len(group) < 2
            or group != sorted(group)
            or len(group) != len(set(group))
        ):
            fail(f"invalid version route-map equivalent group: {group!r}")
        missing = set(group).difference(pages)
        if missing:
            fail(
                "version route-map equivalent IDs are missing: "
                + ", ".join(sorted(missing))
            )
        locales = {logical_id.split(":", 1)[0] for logical_id in group}
        if len(locales) != 1:
            fail(f"version route-map equivalent group changes locale: {group!r}")
        overlap = seen_equivalents.intersection(group)
        if overlap:
            fail(
                "version route-map equivalent ID is ambiguous: "
                + ", ".join(sorted(overlap))
            )
        seen_equivalents.update(group)
        for source_id in group:
            for version in version_ids:
                if pages[source_id][version] is not None:
                    continue
                candidates = [
                    pages[candidate_id][version]
                    for candidate_id in group
                    if candidate_id != source_id
                    and pages[candidate_id][version] is not None
                ]
                if len(candidates) > 1:
                    preferred_id = DOCS_MERGE_EQUIVALENT_PREFERENCES.get(source_id)
                    if (
                        preferred_id
                        and preferred_id in group
                        and pages[preferred_id][version] is not None
                    ):
                        continue
                    fail(
                        f"version route-map equivalent target is ambiguous for "
                        f"{source_id} {version}: {candidates!r}"
                    )
    return data


def load_version_routes(
    path: pathlib.Path = VERSION_ROUTES, manifest: dict | None = None
) -> dict:
    manifest = manifest or load_manifest(ROOT / "versions.json")
    if not path.is_file():
        fail(f"version route-map is missing: {path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        fail(f"cannot load version route-map {path}: {error}")
    return validate_version_routes(data, manifest)


def _canonical_docs_target(
    document: DocumentParser, entry: dict, site_origin: str = CANONICAL_ORIGIN
) -> str | None:
    """Read canonical routing from an already parsed page."""
    if len(document.canonical) != 1:
        return None
    path = urllib.parse.urlsplit(document.canonical[0]).path
    prefix = native_version_root(entry, site_origin)
    if not path.startswith(prefix + "/"):
        return None
    path = path[len(prefix):]
    normalized = path.strip("/")
    if normalized == "docs" or normalized.startswith("docs/"):
        return normalized + "/"
    if normalized == "cn/docs" or normalized.startswith("cn/docs/"):
        return normalized + "/"
    return None


def logical_id_for_target(
    route_map: dict, version: str, target: str
) -> str | None:
    matches = [
        logical_id
        for logical_id, targets in route_map["pages"].items()
        if targets[version] == target
    ]
    if len(matches) > 1:
        fail(f"ambiguous route-map target for {version}: {target}")
    return matches[0] if matches else None


def resolved_logical_target(
    route_map: dict, logical_id: str, version: str
) -> str | None:
    """Prefer the canonical logical ID, then its unique reviewed equivalent."""
    direct = route_map["pages"][logical_id][version]
    if direct is not None:
        return direct
    group = next(
        (
            candidates
            for candidates in route_map["equivalents"]
            if logical_id in candidates
        ),
        (),
    )
    alternatives = [
        route_map["pages"][candidate_id][version]
        for candidate_id in group
        if candidate_id != logical_id
        and route_map["pages"][candidate_id][version] is not None
    ]
    if len(alternatives) > 1:
        preferred_id = DOCS_MERGE_EQUIVALENT_PREFERENCES.get(logical_id)
        if (
            preferred_id
            and preferred_id in group
            and route_map["pages"][preferred_id][version] is not None
        ):
            return route_map["pages"][preferred_id][version]
        fail(
            f"version route-map equivalent target is ambiguous for "
            f"{logical_id} {version}: {alternatives!r}"
        )
    return alternatives[0] if alternatives else None


def target_exists(root: pathlib.Path, relative: str) -> bool:
    relative = urllib.parse.unquote(relative).lstrip("/")
    parts = pathlib.PurePosixPath(relative).parts
    if ".." in parts:
        return False
    candidate = root.joinpath(*parts)
    return candidate.is_file() or (candidate / "index.html").is_file()


def validate_artifact_alias_target(
    value: str,
    root: pathlib.Path,
    entry: dict,
    expected_base: str,
    source: str,
) -> str:
    """Require an ordinary refresh alias to resolve inside its version artifact."""
    if (
        not value
        or not value.startswith(("http://", "https://", "/"))
        or any(char in value for char in ("?", "#", "%", "\\"))
        or any(
            char.isspace() or ord(char) < 0x20 or ord(char) == 0x7F
            for char in value
        )
    ):
        fail(f"alias target is not canonical in {source}: {value}")
    absolute_http = value.startswith(("http://", "https://"))
    require_safe_url_syntax(value)
    if not require_safe_url_scheme(value, source):
        fail(f"alias target uses a non-HTTP protocol in {source}: {value}")
    try:
        target = urllib.parse.urlsplit(value)
        base = urllib.parse.urlsplit(expected_base)
        require_safe_http_authority(target, value)
        require_safe_http_authority(base, expected_base)
    except (TypeError, ValueError) as exc:
        fail(f"alias target is malformed in {source}: {value}: {exc}")
    if (
        base.scheme.lower() not in {"http", "https"}
        or not base.netloc
        or base.query
        or base.fragment
    ):
        fail(f"artifact baseURL is malformed for {entry['id']}: {expected_base}")
    if absolute_http and (not target.scheme or not target.netloc):
        fail(f"absolute alias target has no authority in {source}: {value}")
    if target.netloc and (
        target.scheme.lower() != base.scheme.lower()
        or target.netloc.lower() != base.netloc.lower()
    ):
        fail(f"alias target leaves the configured origin in {source}: {value}")
    path = target.path
    segments = path.split("/")
    if (
        not path.startswith("/")
        or "//" in path
        or any(segment in {".", ".."} for segment in segments)
    ):
        fail(f"alias target path is unsafe in {source}: {value}")
    prefix = base.path.rstrip("/")
    if prefix and not (path == prefix or path.startswith(prefix + "/")):
        fail(f"alias target escapes version {entry['id']} in {source}: {value}")
    relative = path[len(prefix) :] if prefix else path
    if not target_exists(root, relative):
        fail(f"alias target is missing in {source}: {value}")
    return path


def validate_llms_full_outputs(
    root: pathlib.Path, entry: dict, expected_base: str
) -> None:
    """Require locale-bound latest corpora and prohibit them in archives."""
    outputs = {
        "en": root / "docs/llms-full.txt",
        "cn": root / "cn/docs/llms-full.txt",
    }
    if entry["archived"]:
        leaked = [
            path.relative_to(root).as_posix()
            for path in outputs.values()
            if path.exists()
        ]
        if leaked:
            fail(
                "historical artifact must not contain LLMSFULL output: "
                + ", ".join(leaked)
            )
        return
    prefix = deployment_prefix(expected_base)
    contracts = {
        "en": (
            urllib.parse.urljoin(expected_base, "docs/index.md"),
            "LLMS index:",
            f"]({prefix}/llms.txt)",
            "LLMS 索引：",
        ),
        "cn": (
            urllib.parse.urljoin(expected_base, "cn/docs/index.md"),
            "LLMS 索引：",
            f"]({prefix}/cn/llms.txt)",
            "LLMS index:",
        ),
    }
    for language, path in outputs.items():
        label = "English" if language == "en" else "Chinese"
        if not path.is_file():
            fail(f"{label} LLMSFULL output is missing: {path.relative_to(root)}")
        text = path.read_text(encoding="utf-8")
        canonical_source, marker, index_link, forbidden = contracts[language]
        if (
            marker not in text
            or index_link not in text
            or forbidden in text
        ):
            fail(f"{label} LLMSFULL locale contract is invalid")
        source_rows = [
            line for line in text.splitlines() if line.startswith("Source:")
        ]
        sources = [line.removeprefix("Source:").strip() for line in source_rows]
        if (
            not sources
            or any(not line.startswith("Source: ") for line in source_rows)
            or any(not value for value in sources)
        ):
            fail(f"{label} LLMSFULL source is missing or malformed")
        if sources[0] != canonical_source:
            fail(f"{label} LLMSFULL canonical source is not first")
        expected_parts = urllib.parse.urlsplit(expected_base)
        locale_root = "cn/docs/" if language == "cn" else "docs/"
        expected_path_prefix = urllib.parse.urlsplit(
            urllib.parse.urljoin(expected_base, locale_root)
        ).path
        canonical_sources: set[str] = set()
        for value in sources:
            if "?" in value or "#" in value or "%" in value:
                fail(f"{label} LLMSFULL source is not canonical: {value}")
            try:
                require_safe_url_syntax(value)
                parts = urllib.parse.urlsplit(value)
                require_safe_http_authority(parts, value)
            except (TypeError, ValueError) as exc:
                fail(f"{label} LLMSFULL source is malformed: {value}: {exc}")
            decoded_path = urllib.parse.unquote(parts.path)
            path_segments = parts.path.split("/")
            if (
                any(char.isspace() for char in value)
                or parts.scheme.lower() != expected_parts.scheme.lower()
                or parts.netloc != expected_parts.netloc
                or parts.query
                or parts.fragment
                or "\\" in decoded_path
                or "//" in parts.path
                or any(segment in {".", ".."} for segment in path_segments)
                or not decoded_path.startswith(expected_path_prefix)
                or not decoded_path.endswith(".md")
                or ".." in pathlib.PurePosixPath(decoded_path).parts
            ):
                fail(f"{label} LLMSFULL source is outside its artifact: {value}")
            canonical = urllib.parse.urlunsplit(
                (
                    parts.scheme.lower(),
                    parts.netloc.lower(),
                    decoded_path,
                    "",
                    "",
                )
            )
            if canonical in canonical_sources:
                fail(f"{label} LLMSFULL source is duplicated: {value}")
            canonical_sources.add(canonical)


def validate_social_image_metadata(
    document: DocumentParser,
    relative: str,
    root: pathlib.Path,
    expected_base: str,
    *,
    allow_missing: bool = False,
) -> None:
    """Require matching same-artifact Open Graph and Twitter image targets."""
    values: dict[str, list[str]] = {"og:image": [], "twitter:image": []}
    for item in document.meta:
        if item.get("property", "").lower() == "og:image":
            values["og:image"].append(item.get("content", ""))
        if item.get("name", "").lower() == "twitter:image":
            values["twitter:image"].append(item.get("content", ""))
    if allow_missing and not values["og:image"] and not values["twitter:image"]:
        return
    if any(len(items) != 1 or not items[0] for items in values.values()):
        fail(f"social image metadata is missing or duplicated in {relative}")
    og_image = values["og:image"][0]
    twitter_image = values["twitter:image"][0]
    if og_image != twitter_image:
        fail(f"social image metadata differs in {relative}")
    value = og_image
    if "?" in value or "#" in value or "%" in value or "\\" in value:
        fail(f"social image URL is not canonical in {relative}: {value}")
    try:
        parts = urllib.parse.urlsplit(value)
        base = urllib.parse.urlsplit(expected_base)
        require_safe_http_authority(parts, value)
    except (TypeError, ValueError) as exc:
        fail(f"social image URL is malformed in {relative}: {value}: {exc}")
    if parts.scheme:
        if (
            parts.scheme.lower() != "https"
            or parts.netloc.lower() != base.netloc.lower()
        ):
            fail(f"social image URL is outside the artifact in {relative}: {value}")
    elif parts.netloc or not value.startswith("/"):
        fail(f"social image URL must be absolute in {relative}: {value}")
    base_path = base.path.rstrip("/") + "/"
    image_path = parts.path
    if not image_path.startswith(base_path):
        fail(f"social image URL is outside the artifact in {relative}: {value}")
    artifact_relative = image_path[len(base_path) :]
    suffix = pathlib.PurePosixPath(artifact_relative).suffix.lower()
    if (
        not artifact_relative
        or artifact_relative.startswith("/")
        or ".." in pathlib.PurePosixPath(artifact_relative).parts
        or suffix not in {".gif", ".jpeg", ".jpg", ".png", ".svg", ".webp"}
    ):
        fail(f"social image URL is not an image in {relative}: {value}")
    target = root / pathlib.PurePosixPath(artifact_relative)
    if not target.is_file():
        fail(f"social image target is missing in {relative}: {value}")


@contextmanager
def timed_stage(label: str):
    """Emit elapsed wall time even when a validation fails."""
    started = time.monotonic()
    try:
        yield
    finally:
        print(f"timing {label}: {time.monotonic() - started:.3f}s", flush=True)


COMPONENT_MOUNTS = ("assets", "data", "i18n", "layouts", "static")
NAV_DATA_TARGET = "data/docs_nav_versions"
LEGACY_REDIRECT_STATUS = 302


def version_menu_entries(
    manifest: dict,
    origin: str,
    language: str,
    historical_origin: str | None,
    native: set[str],
) -> list[dict]:
    """External version-menu entries for releases outside this Hugo build.

    Native versions come from OINK's own version targets; listing them again
    in params.versions would duplicate menu items. A single rendered version
    is not native in OINK, so every version is then listed; unmounted
    archives follow ``version_root_url``.
    """
    listed = set() if len(native) == 1 else native
    return [
        item
        for item in version_urls(manifest, origin, language, historical_origin, native)
        if item["version"] not in listed
    ]


def matrix_config(
    manifest: dict,
    selected: tuple[str, ...],
    stages: dict[str, pathlib.Path],
    nav_data: pathlib.Path | None,
    site_origin: str,
    historical_origin: str | None = None,
) -> dict:
    """Derive the native version matrix and its explicit module mounts."""
    entries = [entry for entry in manifest["versions"] if entry["id"] in selected]
    if not entries or entries[0]["archived"]:
        fail("native builds must include the unarchived latest version")
    native = {entry["id"] for entry in entries}
    mounts = []
    for entry in entries:
        for language in ("en", "cn"):
            if entry["archived"]:
                stage = stages.get(entry["id"])
                if stage is None:
                    fail(f"missing stage for {entry['id']}")
                source = str((stage / "content" / language).resolve())
            else:
                source = f"content/{language}"
            mounts.append({
                "source": source,
                "target": "content",
                "sites": {"matrix": {"languages": [language], "versions": [entry["id"]]}},
            })
    for component in COMPONENT_MOUNTS:
        mounts.append({"source": component, "target": component})
        if component == "data" and len(entries) > 1:
            if nav_data is None:
                fail("multi-version builds require staged Docs navigation data")
            mounts.append({"source": str(nav_data.resolve()), "target": NAV_DATA_TARGET})
    config = {
        "baseURL": base_url(site_origin, ""),
        "versions": {
            entry["id"]: {"weight": index}
            for index, entry in enumerate(manifest["versions"], 1)
            if entry["id"] in native
        },
        "module": {"mounts": mounts},
        # Hugo matches a cascade whose versions are all absent against every
        # page, so only rendered archives receive one.
        "cascade": [
            {
                "target": {"sites": {"matrix": {"versions": [entry["id"]]}}},
                "params": {
                    "version_status": "archived",
                    "noindex": True,
                    "repo": {"branch": entry["githubBranch"]},
                },
            }
            for entry in entries
            if entry["archived"]
        ],
        "params": {
            "version_menu": "Releases",
            "version_menu_pagelinks": False,
            "versions": version_menu_entries(
                manifest, site_origin, "en", historical_origin, native
            ),
            "url_latest_version": urllib.parse.urljoin(
                site_origin.rstrip("/") + "/", "docs/"
            ),
        },
        "languages": {
            language: {
                "params": {
                    **language_version_params(
                        manifest, site_origin, language, historical_origin, native
                    ),
                    "versions": version_menu_entries(
                        manifest, site_origin, language, historical_origin, native
                    ),
                }
            }
            for language in ("en", "cn")
        },
    }
    # Hugo renders an empty sitemap per archived language even when OINK
    # excludes it from the index. Target Hugo's virtual sitemap page so the
    # wrapper and publication builds agree for every destination.
    archives = [entry["id"] for entry in entries if entry["archived"]]
    if archives:
        config["cascade"].append({
            "target": {"path": "/_sitemap.xml", "sites": {"matrix": {"versions": archives}}},
            "build": {"render": "never"},
        })
    return config


def combine_navigation_data(
    stages: dict[str, pathlib.Path], destination: pathlib.Path
) -> pathlib.Path:
    destination.mkdir(parents=True, exist_ok=True)
    for version, stage in stages.items():
        source = stage / f"data/docs_nav_versions/{version}.json"
        if not source.is_file():
            fail(f"stage navigation is missing: {source}")
        shutil.copy2(source, destination / f"{version}.json")
    return destination


def render_config(args: argparse.Namespace) -> None:
    """Write the manifest-derived override used by direct Hugo commands."""
    manifest = load_manifest(args.manifest)
    selected = selected_version_ids(args.select or "latest", manifest)
    stages = {}
    if len(selected) > 1:
        if args.stages is None:
            fail("--stages is required when archived versions are selected")
        stages = {
            version: args.stages / version for version in selected if version != "latest"
        }
    nav_data = (
        combine_navigation_data(stages, args.output.parent / "docs_nav_versions")
        if stages
        else None
    )
    override = matrix_config(
        manifest, selected, stages, nav_data, args.site_origin, args.historical_origin
    )
    rendered = json.dumps(override, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
    args.output.write_text(rendered, encoding="utf-8")
    print(f"rendered Hugo config for {','.join(selected)} -> {args.output}")


def hugo_environment(go_executable: str) -> dict:
    environment = os.environ.copy()
    go_directory = str(pathlib.Path(go_executable).resolve().parent)
    environment["PATH"] = go_directory + os.pathsep + environment.get("PATH", "")
    return environment


def resolved_go() -> str:
    go = os.environ.get("GO_BIN", "go")
    go_executable = shutil.which(go)
    if go_executable is None:
        fail(f"Go executable is unavailable: {go}")
    return str(pathlib.Path(go_executable).resolve())


LATEST_SOURCE_PATHS = ("content", "static")


def require_no_ignored_sources(root: pathlib.Path) -> None:
    """Git ignores do not apply to Hugo's live content and static mounts."""
    ignored = run([
        "git", "ls-files", "--others", "--ignored", "--exclude-standard",
        "--", *LATEST_SOURCE_PATHS,
    ], cwd=root)
    if ignored:
        fail("ignored files are outside the validation snapshot:\n" + ignored)


def latest_source_tree(root: pathlib.Path, head: str) -> str:
    """Tree of ``head`` with the live latest sources, as validation snapshots it.

    A temporary index starts from ``head`` and ``git add -A`` takes
    ``content`` and ``static`` from the working tree, so tracked edits and
    deletions and untracked unignored files count while ignored untracked
    files do not. The real index, HEAD and refs are untouched.
    ``update_oink.validation_snapshot`` commits exactly this tree.
    """
    with tempfile.TemporaryDirectory(prefix="hg-latest-index-") as directory:
        environment = dict(os.environ, GIT_INDEX_FILE=str(pathlib.Path(directory) / "index"))

        def git(*arguments: str) -> str:
            return subprocess.run(
                ["git", *arguments],
                cwd=root,
                env=environment,
                check=True,
                stdout=subprocess.PIPE,
                text=True,
            ).stdout.strip()

        git("read-tree", head)
        git("add", "-A", "--", *LATEST_SOURCE_PATHS)
        return git("write-tree")


def require_latest_checkout(latest_sha: str, root: pathlib.Path = ROOT) -> None:
    """Hugo compiles latest from this checkout; it must be the resolved commit.

    CI requires HEAD to be the resolved commit and clean latest content and
    static trees, so build metadata naming the commit cannot describe
    different bytes. Local previews keep working on uncommitted edits, and a
    local build may name the unreferenced validation snapshot that
    ``update_oink.py`` commits for them: its single parent must be HEAD and
    its tree must equal HEAD with the live content and static trees.
    """
    if not SHA_RE.fullmatch(latest_sha or ""):
        fail(f"resolved latest SHA is invalid: {latest_sha!r}")
    head = run(["git", "rev-parse", "--verify", "HEAD^{commit}"], cwd=root)
    if os.environ.get("CI") == "true":
        if head != latest_sha:
            fail(f"checkout HEAD {head} is not the resolved latest commit {latest_sha}")
        dirty = run([
            "git", "status", "--porcelain=v1", "--untracked-files=all",
            "--ignored=matching", "--", *LATEST_SOURCE_PATHS,
        ], cwd=root)
        if dirty:
            fail(
                "CI builds require clean latest content and static trees:\n" + dirty
            )
        return
    require_no_ignored_sources(root)
    if head == latest_sha:
        return
    lineage = subprocess.run(
        ["git", "rev-list", "--parents", "-n", "1", f"{latest_sha}^{{commit}}", "--"],
        cwd=root,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
    ).stdout.split()
    if lineage != [latest_sha, head]:
        fail(
            f"checkout HEAD {head} is not the resolved latest commit {latest_sha} "
            "or the single parent of its validation snapshot"
        )
    snapshot_tree = run(["git", "rev-parse", f"{latest_sha}^{{tree}}"], cwd=root)
    live_tree = latest_source_tree(root, head)
    if snapshot_tree != live_tree:
        fail(
            f"validation snapshot {latest_sha} does not match the live "
            f"{' and '.join(LATEST_SOURCE_PATHS)} trees on HEAD {head}; "
            "take a new snapshot"
        )


def require_safe_build_output(
    output: pathlib.Path, stages: pathlib.Path, archives: list[str]
) -> None:
    """Protect staged releases even when calling the build CLI directly."""
    destination = output.expanduser().resolve()
    source = stages.expanduser().resolve()
    if source.is_relative_to(destination) or any(
        paths_overlap(destination, (source / version).resolve()) for version in archives
    ):
        fail("site output and stage directory must not overlap")
    cache = os.environ.get("HUGO_CACHEDIR")
    if cache and paths_overlap(destination, pathlib.Path(cache).expanduser().resolve()):
        fail("HUGO_CACHEDIR must not overlap the site output")


def build_site(args: argparse.Namespace) -> None:
    """Build every selected version and language with one Hugo process."""
    manifest = load_resolved_manifest(args.resolved_manifest)
    selected = tuple(item["id"] for item in manifest["include"])
    if not selected or selected[0] != "latest":
        fail("native builds must include latest")
    by_id = {entry["id"]: entry for entry in manifest["versions"]}
    stages = {}
    stage_metadata = {}
    for version in selected[1:]:
        stage = (args.stages.expanduser() / version).resolve()
        stage_metadata[version] = validate_stage(stage, by_id[version], by_id[version]["sha"])
        stages[version] = stage
    go_executable = resolved_go()
    with timed_stage("module-verify"):
        try:
            module = download_locked(ROOT, go_executable)
        except (ValueError, OSError, subprocess.CalledProcessError) as error:
            fail(f"OINK module verification failed: {error}")
    # Before any output: build metadata will name this commit.
    require_latest_checkout(by_id["latest"]["sha"])
    require_safe_build_output(
        args.output, args.stages, [key for key, item in by_id.items() if item["archived"]]
    )
    output = prepare_output_directory(args.output, "site output")
    with tempfile.TemporaryDirectory(prefix="hugegraph-matrix-") as temp_name:
        work = pathlib.Path(temp_name)
        nav_data = combine_navigation_data(stages, work / "docs_nav_versions") if stages else None
        config = matrix_config(
            manifest, selected, stages, nav_data, args.site_origin, args.historical_origin
        )
        config_path = work / "version-config.json"
        config_path.write_text(json.dumps(config, ensure_ascii=False), encoding="utf-8")
        command = [
            os.environ.get("HUGO_BIN", "hugo"),
            "--config", f"hugo.yaml,{config_path}",
            "--destination", str(output),
            "--cleanDestinationDir",
            "--gc",
            "--minify",
            "--environment", "production",
            "--printPathWarnings",
            "--printI18nWarnings",
            "--logLevel", "info",
        ]
        started = time.monotonic()
        # One Hugo process renders every version and language; warnings block.
        run_hugo(command, cwd=ROOT, env=hugo_environment(go_executable))
        hugo_seconds = round(time.monotonic() - started, 3)
    error_documents = write_error_documents(output, manifest)
    finalize_publication(output, args)
    metadata_dir = output / "build-metadata"
    metadata_dir.mkdir()
    resolved = []
    for version in selected:
        item = dict(by_id[version])
        item["baseURL"] = base_url(args.site_origin, item["publishPath"])
        if version in stage_metadata:
            item["stage"] = {
                key: stage_metadata[version][key]
                for key in ("migration", "docsNavigation")
            }
        resolved.append(item)
    (metadata_dir / "versions.json").write_text(
        json.dumps(
            {"schemaVersion": 2, "hugoProcesses": 1, "hugoSeconds": hugo_seconds,
             "oink": module["Version"], "versions": resolved},
            ensure_ascii=False, sort_keys=True, indent=2,
        ) + "\n",
        encoding="utf-8",
    )
    route_map = load_version_routes(manifest=manifest)
    (metadata_dir / "version-routes.json").write_text(
        json.dumps(route_map, ensure_ascii=False, sort_keys=False, indent=2) + "\n",
        encoding="utf-8",
    )
    for version in selected[1:]:
        shutil.copy2(
            stages[version] / "data/version_source_map.json",
            metadata_dir / f"version-source-map-{version}.json",
        )
    print(
        f"built {', '.join(selected)} with 1 Hugo process in {hugo_seconds}s; "
        f"{error_documents} error documents -> {output}"
    )


def finalize_publication(output: pathlib.Path, args: argparse.Namespace) -> None:
    asf_text = (ROOT / ".asf.yaml").read_text(encoding="utf-8")
    profile = getattr(args, "asf_profile", None)
    whoami = getattr(args, "asf_whoami", None)
    if profile or whoami:
        if not profile or not whoami:
            fail("ASF staging profile and whoami must be set together")
        old_staging = "staging:\n  profile: ~\n  whoami: asf-staging"
        new_staging = f"staging:\n  profile: {profile}\n  whoami: {whoami}"
        if asf_text.count(old_staging) != 1:
            fail("cannot locate the exact ASF staging block")
        asf_text = asf_text.replace(old_staging, new_staging)
    (output / ".asf.yaml").write_text(asf_text, encoding="utf-8")


STAGE_SCHEMA = 1
STAGE_METADATA = ".stage.json"
HISTORICAL_SOURCE_PATHS = ("content/en/docs", "content/cn/docs")
LATEST_SHARED_SECTIONS = ("about", "blog", "community")


def extract_tree(sha: str, paths: tuple[str, ...], destination: pathlib.Path) -> None:
    """Materialize selected paths of one commit without a checkout."""
    archive = subprocess.run(
        ["git", "archive", "--format=tar", sha, "--", *paths],
        cwd=ROOT,
        check=True,
        capture_output=True,
    )
    with tarfile.open(fileobj=io.BytesIO(archive.stdout)) as tree:
        tree.extractall(destination, filter="data")


def source_relative_paths(assembly: pathlib.Path) -> dict[str, str]:
    """Map every staged Markdown file to its path in the release branch."""
    return {
        path.relative_to(assembly).as_posix(): path.relative_to(assembly).as_posix()
        for path in sorted((assembly / "content").rglob("*.md"))
    }


def apply_route_moves_to_source_map(source_map: dict[str, str], version: str) -> int:
    """Follow LEGACY_IA_ROUTE_MAP so moved pages keep their original path."""
    if version not in {"1.3", "1.0"}:
        return 0
    moved = 0
    for language in ("en", "cn"):
        for old_relative, new_relative in LEGACY_IA_ROUTE_MAP.items():
            old = f"content/{language}/docs/{old_relative}"
            new = f"content/{language}/docs/{new_relative}"
            if old in source_map:
                source_map[new] = source_map.pop(old)
                moved += 1
    return moved


LEGACY_IA_VERSIONS = ("1.3", "1.0")
LEGACY_IA_ALIASES_PER_VERSION = 2 * len(LEGACY_IA_ROUTE_MAP)


def legacy_route_aliases() -> list[tuple[str, str, str, str]]:
    """Return (language, original page, moved page, retired route) per alias.

    Routes are language-relative (``docs/...``); a release publishes them
    below ``/<id>/`` and ``/<id>/cn/``.
    """
    aliases = []
    for language in ("en", "cn"):
        for old_relative, new_relative in LEGACY_IA_ROUTE_MAP.items():
            old_route = "docs/" + old_relative.removesuffix(".md")
            old_route = old_route.replace("/README", "") + "/"
            aliases.append((language, old_relative, new_relative, old_route))
    return aliases


def add_legacy_route_aliases(assembly: pathlib.Path, version: str) -> int:
    """Let Hugo publish the pre-regrouping flat routes as native aliases.

    Every mapped page must exist in both languages of 1.3 and 1.0: a missing
    target would silently drop a public historical URL.
    """
    if version not in LEGACY_IA_VERSIONS:
        return 0
    added = 0
    for language, _old_relative, new_relative, old_route in legacy_route_aliases():
        target = assembly / "content" / language / "docs" / new_relative
        if not target.is_file():
            fail(
                f"legacy route alias target is missing for {version} "
                f"{language}: docs/{new_relative} (alias /{old_route})"
            )
        add_frontmatter_alias(target, f"/{old_route}")
        added += 1
    if added != LEGACY_IA_ALIASES_PER_VERSION:
        fail(f"expected {LEGACY_IA_ALIASES_PER_VERSION} legacy aliases for {version}, added {added}")
    return added


def frontmatter_bounds(source: str) -> tuple[int, int] | None:
    """Return the YAML front-matter body bounds, or None for a headless file."""
    bounds = yaml_frontmatter(source)
    return None if bounds is None else (bounds.body_start, bounds.body_end)


def inject_source_provenance(
    assembly: pathlib.Path, source_map: dict[str, str], branch: str
) -> int:
    """Point edit/history actions at the release branch's real source file.

    OINK maps a page's physical filename through ``repo.path_base``. Staged
    files live outside the repository, and some were moved, so each page names
    its exact origin. Pages synthesized by staging have no source to edit.
    """
    changed = 0
    for path in sorted((assembly / "content").rglob("*.md")):
        relative = path.relative_to(assembly).as_posix()
        original = source_map.get(relative)
        if original is None:
            block = (
                "repo:\n"
                f"  branch: {branch}\n"
                "  urls:\n"
                "    edit: false\n"
                "    history: false\n"
                "    create_child: false\n"
            )
        else:
            if not re.fullmatch(r"[A-Za-z0-9._/-]+", original):
                fail(f"unsupported historical source path: {original}")
            block = (
                "repo:\n"
                f"  branch: {branch}\n"
                "  path_base:\n"
                "    from: '^.*$'\n"
                f"    to: {original}\n"
            )
        source = path.read_text(encoding="utf-8")
        bounds = yaml_frontmatter(source, path)
        if bounds is None:
            if source.lstrip("\ufeff \t\r\n").startswith(("+++", "{")):
                fail(f"unsupported historical front matter: {path}")
            source = "---\n" + block + "---\n" + source
        else:
            frontmatter = source[bounds.body_start : bounds.body_end]
            if re.search(r"(?m)^(?:repo|github_repo|github_branch|github_subdir|path_base_for_github_subdir)\s*:", frontmatter):
                fail(f"historical page already declares repository settings: {path}")
            separator = "" if not frontmatter or frontmatter.endswith("\n") else "\n"
            # Start the staged file at its delimiter; Hugo ignores the
            # stripped BOM and blank lines, later tools need not.
            source = (
                source[bounds.start : bounds.body_end]
                + separator
                + block
                + source[bounds.body_end :]
            )
        path.write_text(source, encoding="utf-8")
        changed += 1
    return changed


def stage_shared_links(assembly: pathlib.Path) -> int:
    """Keep links into latest-only shared sections as ordinary site links."""
    changed = 0
    for language in ("en", "cn"):
        prefix = "/cn" if language == "cn" else ""
        blog_ref = (
            '{{< ref path="/blog/hugegraph/toplingdb/'
            f'toplingdb-quick-start.md" lang="{language}">}}}}'
        )
        latest_blog = f"{prefix}/blog/hugegraph/toplingdb/toplingdb-quick-start/"
        for path in sorted((assembly / f"content/{language}/docs").rglob("*.md")):
            text = path.read_text(encoding="utf-8")
            if blog_ref in text:
                path.write_text(text.replace(blog_ref, latest_blog), encoding="utf-8")
                changed += 1
    return changed


HISTORICAL_DOCS_URL = (
    r"(?P<origin>(?i:(?:https?:)?//hugegraph\.apache\.org))?"
    r"(?P<path>/(?:cn/)?docs(?:/[^\s)\"'<>#?]*)?)"
    r"(?P<rest>[#?][^\s)\"'<>]*)?(?=[\s)>\"']|$)"
)
HISTORICAL_DOCS_LINK_RE = re.compile(
    r"(?:(?P<markdown>\]\(\s*<?)|(?P<attribute>(?<![\w-])(?i:href|src)\s*=\s*[\"']?))"
    + HISTORICAL_DOCS_URL
)
HISTORICAL_SRCSET_RE = re.compile(
    r"""(?<![\w-])(?P<attr>srcset\s*=\s*(?P<quote>["']))(?P<value>.*?)(?P=quote)""",
    re.IGNORECASE | re.DOTALL,
)
HISTORICAL_ALIAS_RE = re.compile(r"(?m)^\s*-\s*['\"]?(/(?:cn/)?docs/[^'\"\s]*)")
HISTORICAL_CHANGELOG_RE = re.compile(
    r"/(?:cn/)?docs/changelog/hugegraph-0\.[^/]+-release-notes"
)
MARKDOWN_QUOTE_RE = re.compile(r"^ {0,3}> ?")
MARKDOWN_LIST_RE = re.compile(r"^ {0,3}(?:[-+*]|\d{1,9}[.)])(?P<gap> +|$)")
MARKDOWN_FENCE_LINE_RE = re.compile(r"^ *(?P<marker>`{3,}|~{3,})(?P<info>.*)$")
MARKDOWN_PROTECTED_RE = re.compile(
    r"<!--.*?-->|(?<!`)(?P<ticks>`+)(?!`)(?:(?!\n[ \t]*\n).)+?(?<!`)(?P=ticks)(?!`)", re.DOTALL
)


def markdown_rewrite_segments(source: str) -> list[tuple[str, bool]]:
    """Split Markdown into (text, rewritable) pieces that concatenate to source.

    Protect front matter, fenced code and inline code spans. An unclosed
    fence lasts until its list item, block quote or document ends.
    """
    pieces: list[tuple[str, bool]] = []
    position = 0
    bounds = yaml_frontmatter(source)
    if bounds is not None:
        pieces.append((source[: bounds.end], False))
        position = bounds.end
    pending: list[str] = []

    def flush() -> None:
        text = "".join(pending)
        pending.clear()
        cursor = 0
        for span in MARKDOWN_PROTECTED_RE.finditer(text):
            pieces.append((text[cursor : span.start()], True))
            pieces.append((span.group(), False))
            cursor = span.end()
        pieces.append((text[cursor:], True))

    fence: str | None = None
    # Each container requires a list continuation indent or a quote marker
    # (None). Only expand tabs for matching. Preserve the original line bytes.
    containers: list[int | None] = []
    for line in source[position:].splitlines(keepends=True):
        body = line.rstrip("\r\n").expandtabs(4)
        for level, indent in enumerate(containers):
            if indent is None:
                quote = MARKDOWN_QUOTE_RE.match(body)
                if quote:
                    body = body[quote.end():]
                    continue
            elif not body.strip(" ") or body.startswith(" " * indent):
                body = body[indent:]
                continue
            # A sibling or dedented line belongs to the enclosing block.
            # Reprocess it below, including when it opens another fence.
            del containers[level:]
            fence = None
            break
        if fence is not None:
            pieces.append((line, False))
            if re.fullmatch(rf" {{0,3}}{re.escape(fence[0])}{{{len(fence)},}} *", body):
                fence = None
            continue
        while body:
            if quote := MARKDOWN_QUOTE_RE.match(body):
                containers.append(None)
                body = body[quote.end():]
            elif item := MARKDOWN_LIST_RE.match(body):
                # CommonMark counts 1–4 spaces after a marker. Excess
                # spaces indent the content and an empty item counts one.
                gap = len(item["gap"])
                width = item.start("gap") + (gap if 1 <= gap <= 4 and item.end() < len(body) else 1)
                containers.append(width)
                body = body[width:]
            else:
                break
        opening = MARKDOWN_FENCE_LINE_RE.match(body)
        if opening and not (
            opening["marker"][0] == "`" and "`" in opening["info"]
        ):
            flush()
            # Some release examples are indented code after a lazy list
            # continuation. Preserve them only within their four-column block.
            if opening.start("marker") >= 4:
                containers.append(4)
            fence = opening["marker"]
            pieces.append((line, False))
            continue
        pending.append(line)
    flush()
    return [piece for piece in pieces if piece[0]]


def normalize_historical_links(
    assembly: pathlib.Path, version: str, publish_path: str | None = None
) -> int:
    """Resolve historical Docs links inside their release before Hugo renders.

    Markdown destinations become root-relative so Hugo's link hook resolves
    them in the same version. Raw HTML ``href``/``src`` attributes bypass that
    hook, so they gain the explicit ``/<publishPath>`` prefix. Retired
    routes, missing translations and unpublished 0.x release notes fall back
    to the reviewed route, the other language or the changelog index; Hugo's
    strict link check and the output validator cover the result. Front
    matter, fenced code and inline code are never rewritten.
    """
    publish_path = (version if publish_path is None else publish_path).strip("/")
    if not re.fullmatch(r"[0-9]+\.[0-9]+", publish_path):
        fail(f"historical links need an archived publish path, not {publish_path!r}")
    routes = {
        **KNOWN_HISTORICAL_ROUTES,
        **KNOWN_HISTORICAL_ROUTES_BY_VERSION.get(version, {}),
    }
    published = {
        ("/cn" if language == "cn" else "") + route
        for language in ("en", "cn")
        for route in docs_content_routes(assembly, language)
    }
    for path in (assembly / "content").rglob("*.md"):
        source = path.read_text(encoding="utf-8")
        bounds = frontmatter_bounds(source)
        if bounds is not None:
            published.update(
                alias.rstrip("/").lower()
                for alias in HISTORICAL_ALIAS_RE.findall(source[bounds[0] : bounds[1]])
            )

    def resolve(path: str) -> str | None:
        normalized = path.rstrip("/") or "/"
        if normalized in routes:
            return routes[normalized]
        if normalized.lower() in published:
            return None
        counterpart = (
            normalized.removeprefix("/cn")
            if normalized.startswith("/cn/")
            else "/cn" + normalized
        )
        if counterpart.lower() in published:
            return counterpart + "/"
        if HISTORICAL_CHANGELOG_RE.fullmatch(normalized):
            index = ("/cn" if normalized.startswith("/cn/") else "") + "/docs/changelog"
            if index in published:
                return index + "/"
        return None

    changed = 0

    def html_url(match: re.Match) -> str:
        nonlocal changed
        changed += 1
        return f"/{publish_path}" + (resolve(match["path"]) or match["path"]) + (match["rest"] or "")

    def replace_srcset(match: re.Match) -> str:
        remaining = match["value"]
        result = match["attr"]
        for url in srcset_urls(remaining):
            before, _, remaining = remaining.partition(url)
            candidate = re.fullmatch(HISTORICAL_DOCS_URL, url)
            result += before + (html_url(candidate) if candidate else url)
        return result + remaining + match["quote"]

    def replace(match: re.Match) -> str:
        nonlocal changed
        if match["attribute"]:
            return match["attribute"] + html_url(match)
        target = resolve(match["path"])
        if target is None and not match["origin"]:
            return match[0]
        changed += 1
        return match["markdown"] + (target or match["path"]) + (match["rest"] or "")

    for path in sorted((assembly / "content").rglob("*.md")):
        source = path.read_text(encoding="utf-8")
        updated = "".join(
            HISTORICAL_SRCSET_RE.sub(replace_srcset, HISTORICAL_DOCS_LINK_RE.sub(replace, text))
            if rewritable else text
            for text, rewritable in markdown_rewrite_segments(source)
        )
        if updated != source:
            path.write_text(updated, encoding="utf-8")
    return changed


def stage_version(
    entry: dict,
    sha: str,
    output: pathlib.Path,
    *,
    module_dir: pathlib.Path,
    repository: str,
    navigation_root: pathlib.Path = ROOT,
) -> dict:
    """Normalize one archived release's Docs into a Hugo content stage."""
    if not entry["archived"]:
        fail("latest is built from the repository, not staged")
    ensure_commit(sha, repository, entry["ref"])
    migration_script = module_dir / "bin/migrations/oink06.py"
    if not migration_script.is_file():
        fail(f"pinned OINK migration tool is absent: {migration_script}")
    migration_python = os.environ.get("OINK_PYTHON", sys.executable)
    # The tool runs from the module cache; never write bytecode beside it.
    migration_env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    output = prepare_output_directory(output, "version stage")
    with tempfile.TemporaryDirectory(prefix=f"hugegraph-stage-{entry['id']}-") as temp_name:
        assembly = pathlib.Path(temp_name) / "site"
        assembly.mkdir()
        extract_tree(sha, HISTORICAL_SOURCE_PATHS, assembly)
        source_map = source_relative_paths(assembly)
        # The current navigation authority replaces each release's own menus.
        for relative in SHELL_CONTENT_DIRS:
            target = assembly / relative
            if target.exists():
                shutil.rmtree(target)
            shutil.copytree(navigation_root / relative, target)
            for path in target.rglob("*.md"):
                source_map.pop(path.relative_to(assembly).as_posix(), None)
        for relative in SHELL_CONTENT:
            if not relative.endswith("docs/SUMMARY.md"):
                continue
            target = assembly / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            legacy_html = target.with_suffix(".html")
            if legacy_html.exists():
                legacy_html.unlink()
            shutil.copy2(navigation_root / relative, target)
            source_map.pop(relative, None)
        for language in ("en", "cn"):
            strip_menu_frontmatter(assembly / f"content/{language}/docs/_index.md")
        (assembly / "data").mkdir()
        shutil.copy2(navigation_root / "data/docs_nav.json", assembly / "data/docs_nav.json")
        migration_report = assembly / ".oink06-migration.json"
        subprocess.run(
            [
                migration_python, str(migration_script), "migrate",
                "--site", str(assembly), "--paths", "content", "--write",
                "--json", str(migration_report), "--quiet",
            ],
            cwd=assembly,
            env=migration_env,
            check=True,
        )
        shared_links = stage_shared_links(assembly)
        route_migrations = migrate_legacy_information_architecture(
            assembly, entry["id"]
        )
        apply_route_moves_to_source_map(source_map, entry["id"])
        known_fixes = apply_known_legacy_fixes(assembly, entry["id"])
        link_fixes = normalize_historical_links(
            assembly, entry["id"], entry["publishPath"]
        )
        # After route rewrites, so the retired flat addresses stay intact.
        route_aliases = add_legacy_route_aliases(assembly, entry["id"])
        docs_navigation = materialize_docs_navigation(assembly, entry["publishPath"])
        subprocess.run(
            [
                migration_python, str(migration_script), "check",
                "--site", str(assembly), "--paths", "content",
            ],
            cwd=assembly,
            env=migration_env,
            check=True,
        )
        source_map = {
            staged: original
            for staged, original in source_map.items()
            if (assembly / staged).is_file()
        }
        provenance = inject_source_provenance(
            assembly, source_map, entry["githubBranch"]
        )
        shutil.copytree(assembly / "content", output / "content")
        nav_target = output / f"data/docs_nav_versions/{entry['id']}.json"
        nav_target.parent.mkdir(parents=True)
        shutil.copy2(assembly / "data/docs_nav.json", nav_target)
        (output / "data/version_source_map.json").write_text(
            json.dumps(
                {"schemaVersion": 1, "version": entry["id"], "sha": sha,
                 "branch": entry["githubBranch"], "files": source_map},
                ensure_ascii=False, sort_keys=True, indent=2,
            ) + "\n",
            encoding="utf-8",
        )
        migration_data = json.loads(migration_report.read_text(encoding="utf-8"))
    metadata = {
        "schemaVersion": STAGE_SCHEMA,
        **{key: entry[key] for key in (
            "id", "name", "ref", "publishPath", "legacyPublishPath",
            "archived", "githubBranch")},
        "sha": sha,
        "migration": {
            "files": len(migration_data.get("files", [])),
            "changed": sum(
                1 for item in migration_data.get("files", []) if item.get("changed")
            ),
            "findings": sum(
                len(item.get("findings", []))
                for item in migration_data.get("files", [])
            ),
            "knownFixes": known_fixes,
            "linkFixes": link_fixes,
            "sharedLinks": shared_links,
            "routeMigrations": route_migrations,
            "routeAliases": route_aliases,
            "provenancePages": provenance,
            "residual": 0,
        },
        "docsNavigation": docs_navigation,
    }
    (output / STAGE_METADATA).write_text(
        json.dumps(metadata, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"staged {entry['id']}@{sha} -> {output}", flush=True)
    return metadata


def validate_stage(stage: pathlib.Path, entry: dict, sha: str) -> dict:
    """Check a fresh or restored stage before Hugo consumes it."""
    metadata_path = stage / STAGE_METADATA
    if not metadata_path.is_file():
        fail(f"missing stage metadata: {metadata_path}")
    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    expected = dict(entry)
    expected["sha"] = sha
    require_metadata_matches(expected, metadata, metadata_path)
    if metadata.get("schemaVersion") != STAGE_SCHEMA:
        fail(f"unsupported stage schema in {metadata_path}")
    expected_navigation = DOCS_NAV_EXPECTED_STATS[entry["id"]]
    if metadata.get("docsNavigation") != expected_navigation:
        fail(
            f"Docs navigation metadata mismatch for {entry['id']}: "
            f"{metadata.get('docsNavigation')!r} != {expected_navigation!r}"
        )
    for language in ("en", "cn"):
        docs = stage / f"content/{language}/docs"
        if not (docs / "_index.md").is_file():
            fail(f"stage is missing {language} Docs: {docs}")
        for shared in LATEST_SHARED_SECTIONS:
            if (stage / f"content/{language}/{shared}").exists():
                fail(f"stage contains latest-only section {language}/{shared}")
    nav = stage / f"data/docs_nav_versions/{entry['id']}.json"
    data = json.loads(nav.read_text(encoding="utf-8"))
    if docs_navigation_tree_sha256(data.get("sections", [])) != expected_navigation["treeSha256"]:
        fail(f"staged Docs navigation drifted for {entry['id']}")
    for path in stage.rglob("*"):
        if path.is_symlink():
            fail(f"stage contains a symbolic link: {path}")
    source_map_path = stage / "data/version_source_map.json"
    try:
        source_map = json.loads(source_map_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        fail(f"stage source map is unreadable: {source_map_path}: {error}")
    if (
        not isinstance(source_map, dict)
        or source_map.get("version") != entry["id"]
        or source_map.get("sha") != sha
        or source_map.get("branch") != entry["githubBranch"]
        or not isinstance(source_map.get("files"), dict)
    ):
        fail(f"stage source map does not match {entry['id']}@{sha}")
    validate_stage_markdown(stage, entry, source_map["files"])
    expected_aliases = (
        LEGACY_IA_ALIASES_PER_VERSION if entry["id"] in LEGACY_IA_VERSIONS else 0
    )
    if metadata.get("migration", {}).get("routeAliases") != expected_aliases:
        fail(
            f"stage route alias count for {entry['id']} is "
            f"{metadata.get('migration', {}).get('routeAliases')!r}, "
            f"expected {expected_aliases}"
        )
    return metadata


STAGE_FRONTMATTER_KEY_RE = re.compile(r"\A\s*[A-Za-z_][\w-]*[ \t]*:")


def validate_stage_markdown(
    stage: pathlib.Path, entry: dict, source_map: dict[str, str]
) -> None:
    """Require one titled YAML block, exact provenance and legacy aliases.

    A second leading block (for example provenance prepended before a block
    that started with a blank line) renders the real metadata as body text.
    """
    branch = entry["githubBranch"]
    aliases_by_file: dict[str, list[str]] = {}
    if entry["id"] in LEGACY_IA_VERSIONS:
        for language, _old_relative, new_relative, old_route in legacy_route_aliases():
            aliases_by_file.setdefault(
                f"content/{language}/docs/{new_relative}", []
            ).append(f"/{old_route}")
    found_aliases = 0
    staged_files = set()
    for path in sorted((stage / "content").rglob("*.md")):
        relative = path.relative_to(stage).as_posix()
        staged_files.add(relative)
        source = path.read_text(encoding="utf-8")
        bounds = yaml_frontmatter(source, path)
        if bounds is None or bounds.start != 0:
            fail(f"staged page must start with YAML front matter: {relative}")
        frontmatter = source[bounds.body_start : bounds.body_end]
        rest = source[bounds.end :]
        second = yaml_frontmatter(rest, path, strict=False)
        if second is not None and STAGE_FRONTMATTER_KEY_RE.match(
            rest[second.body_start : second.body_end]
        ):
            fail(f"staged page has a second front matter block: {relative}")
        title = re.search(r"(?m)^title[ \t]*:[ \t]*(.*?)[ \t]*$", frontmatter)
        if title is None or not title.group(1).strip("'\"").strip():
            fail(f"staged page has no title: {relative}")
        repository = re.findall(r"(?m)^repo[ \t]*:", frontmatter)
        if len(repository) != 1 or f"\n  branch: {branch}\n" not in frontmatter:
            fail(f"staged page lacks one {branch} provenance block: {relative}")
        original = source_map.get(relative)
        if original is None:
            if not all(
                f"\n    {action}: false\n" in frontmatter
                for action in ("edit", "history", "create_child")
            ):
                fail(f"synthetic staged page exposes repository actions: {relative}")
        elif f"\n    to: {original}\n" not in frontmatter:
            fail(f"staged page lost its release source path: {relative} -> {original}")
        expected_aliases = aliases_by_file.get(relative, [])
        declared = [
            match["route"] for match in re.finditer(
                r"""(?m)^  - (?P<quote>["']?)(?P<route>/(?:cn/)?docs/[^\s'"]*)(?P=quote)[ \t]*$""",
                frontmatter,
            )
        ]
        for alias in expected_aliases:
            if declared.count(alias) != 1:
                fail(f"staged page lacks legacy alias {alias}: {relative}")
            found_aliases += 1
    missing_sources = sorted(set(source_map).difference(staged_files))
    if missing_sources:
        fail(f"stage source map names absent pages: {missing_sources[:5]!r}")
    if entry["id"] in LEGACY_IA_VERSIONS and found_aliases != LEGACY_IA_ALIASES_PER_VERSION:
        fail(
            f"expected {LEGACY_IA_ALIASES_PER_VERSION} legacy aliases in "
            f"{entry['id']}, found {found_aliases}"
        )


def legacy_publish_patterns(manifest: dict) -> list[str]:
    """Escaped publish paths of every archive with a retired /versions/ tree."""
    legacy = []
    for entry in manifest["versions"]:
        if not entry.get("legacyPublishPath"):
            continue
        if entry["legacyPublishPath"] != f"versions/{entry['publishPath']}":
            fail(f"unsupported legacy publish path: {entry['legacyPublishPath']}")
        legacy.append(re.escape(entry["publishPath"]))
    if not legacy:
        fail("versions manifest has no legacy publish paths")
    return legacy


def legacy_redirect_rule(manifest: dict) -> str:
    """One reviewed rule maps retired /versions/<id>/ URLs to native /<id>/.

    302 keeps the move reversible while the native layout is new; switch to
    301 once staging and production confirm every route (oink-upgrade.md).
    """
    legacy = legacy_publish_patterns(manifest)
    return (
        f'RedirectMatch {LEGACY_REDIRECT_STATUS} '
        f'"^/versions/({"|".join(legacy)})(/.*)?$" "/$1$2"'
    )


def legacy_redirect_exceptions(manifest: dict) -> str:
    """Shared assets and retired language aliases need specific targets.

    The local language controller kept its fingerprint when renamed. Nested
    Docs images are release-specific and still use the general rule.
    """
    versions = "|".join(legacy_publish_patterns(manifest))
    start = f'RedirectMatch {LEGACY_REDIRECT_STATUS} "^/versions/'
    return "\n".join((
        start + f"(?:{versions})/" + r'js/(language-preference\.min\.[0-9a-f]{64}\.js)$" "/js/hg-$1"',
        start + f"(?:{versions})/" + r'((?:img|images|webfonts|css|js|third_party)/.+|favicon\.svg|robots\.txt)$" "/$1"',
        start + f"({versions})/" + r'en(?:/index\.html|/)?$" "/$1/docs/"',
    ))


HTACCESS_REDIRECT_RE = re.compile(
    r'^RedirectMatch[ \t]+(?P<status>\d+)[ \t]+"(?P<pattern>[^"]+)"'
    r'(?:[ \t]+"(?P<target>[^"]+)")?[ \t]*$'
)


def htaccess_redirects(text: str) -> list[tuple[int, re.Pattern, str | None]]:
    """Parse RedirectMatch rules in file order; Apache applies the first match."""
    rules = []
    for line in text.splitlines():
        match = HTACCESS_REDIRECT_RE.match(line)
        if match:
            rules.append(
                (int(match["status"]), re.compile(match["pattern"]), match["target"])
            )
    return rules


def apply_htaccess_redirects(
    rules: list[tuple[int, re.Pattern, str | None]], path: str
) -> tuple[int, str | None] | None:
    """Return (status, location) of the first matching rule, like mod_alias."""
    for status, pattern, target in rules:
        match = pattern.search(path)
        if match is None:
            continue
        if target is None:
            return status, None
        location = re.sub(
            r"\$(\d)", lambda reference: match.group(int(reference[1])) or "", target
        )
        return status, location
    return None


def htaccess_contract(manifest: dict) -> str:
    return (
        'RedirectMatch 404 "(?i)(?:^|/)\\.git(?:/|$)"\n'
        + legacy_redirect_exceptions(manifest) + "\n"
        + legacy_redirect_rule(manifest) + "\n"
        "ErrorDocument 404 /404.html\n"
        'SetEnv CSP_PROJECT_DOMAINS "https://widget.kapa.ai https://proxy.kapa.ai https://kapa-widget-proxy-la7dkmplpq-uc.a.run.app https://hcaptcha.com https://*.hcaptcha.com"\n'
    )


def write_error_documents(output: pathlib.Path, manifest: dict) -> int:
    """Install the root Apache contract and a localized 404 beside each site."""
    template = (ROOT / ".htaccess").read_text(encoding="utf-8")
    directives = "\n".join(line for line in template.splitlines() if not line.startswith("#")) + "\n"
    if directives != htaccess_contract(manifest):
        fail("unexpected root .htaccess contract")
    root_page = output / "404.html"
    if not root_page.is_file():
        fail("root 404.html is required before writing .htaccess")
    root_target = output / ".htaccess"
    if root_target.exists():
        fail("error-document collision: .htaccess")
    root_target.write_text(template, encoding="utf-8")
    count = 1
    for page in sorted(output.rglob("404.html")):
        relative = page.relative_to(output).as_posix()
        if relative == "404.html":
            continue
        target = page.parent / ".htaccess"
        if target.exists():
            fail(f"error-document collision: {target.relative_to(output).as_posix()}")
        target.write_text(f"ErrorDocument 404 /{relative}\n", encoding="utf-8")
        count += 1
    return count


def validate_aggregate_version_routes(
    output: pathlib.Path,
    route_map: dict,
    selected: set[str],
    manifest: dict,
) -> None:
    """Prove every selected route target exists and every selected null is real."""
    validate_version_routes(route_map, manifest)
    version_ids = manifest_version_ids(manifest)
    publish_paths = {
        entry["id"]: entry["publishPath"] for entry in manifest["versions"]
    }
    selected = set(selected)
    unknown = selected.difference(version_ids)
    if unknown:
        fail(f"cannot validate unknown route-map versions: {sorted(unknown)!r}")
    for version in version_ids:
        if version not in selected:
            continue
        if version not in publish_paths:
            fail(f"route-map publish path is missing for {version}")
        version_root = output / publish_paths[version]
        actual = canonical_docs_pages(version_root, version)
        for logical_id, targets in route_map["pages"].items():
            expected = targets[version]
            observed = actual.get(logical_id)
            if expected is None:
                if observed is not None:
                    fail(
                        f"route-map null target exists for "
                        f"{version} {logical_id}: {observed}"
                    )
                continue
            if observed is None:
                fail(
                    f"route-map target is missing for "
                    f"{version} {logical_id}: {expected}"
                )
            if observed != expected:
                fail(
                    f"route-map target drift for {version} {logical_id}: "
                    f"{observed} != {expected}"
                )
        extras = sorted(set(actual).difference(route_map["pages"]))
        if extras:
            fail(
                f"canonical Docs pages are absent from route-map for "
                f"{version}: {extras}"
            )


NATIVE_SEARCH_RE = re.compile(
    r"offline-search-(?P<kind>index|body)\."
    r"(?:(?P<version>[0-9]+\.[0-9]+)\.)?(?P<language>en|cn)\.(?P<digest>[0-9a-f]{32})\.json"
)
LATEST_ONLY_OUTPUTS = (
    "about", "blog", "client-go", "community", "cn/about", "cn/blog", "cn/community",
)


def native_version_root(entry: dict, site_origin: str = CANONICAL_ORIGIN) -> str:
    """Return the public path prefix of one native version."""
    return deployment_prefix(site_origin) + ("/" + entry["publishPath"] if entry["publishPath"] else "")


def native_version_switch_options(
    entries: list[dict],
    route_map: dict,
    current: dict,
    current_target: str | None,
    local_path: str,
    site: pathlib.Path,
    *,
    manifest: dict | None = None,
    site_origin: str = CANONICAL_ORIGIN,
    historical_origin: str | None = None,
) -> list[dict]:
    """Expected switch options for one page, mirroring version-options.html.

    ``entries`` are the versions rendered by this Hugo build, ``manifest``
    lists every configured version. A single rendered version is not native
    in OINK, so every version then comes from ``params.versions`` (see
    ``version_menu_entries``). Native options come first: Docs pages follow
    the reviewed route map, else that version's Docs root with
    #hg-version-fallback; homes map to homes; other pages use the same path
    when the target version publishes it, else that version's home; error
    documents offer every version's home. External options are absolute
    Docs-root URLs from ``version_root_url``: latest on ``site_origin``, an
    unmounted archive on ``historical_origin`` (default ``site_origin``),
    in its ``legacyPublishPath`` form on production. On Docs pages they
    follow the same route map and fallback.
    """
    language = "cn" if local_path.startswith("cn/") else "en"
    docs_prefix = "cn/docs/" if language == "cn" else "docs/"
    logical_id = None
    if current_target is not None:
        logical_id = logical_id_for_target(route_map, current["id"], current_target)
        if logical_id is None:
            fail(
                f"current canonical Docs page is absent from route-map: "
                f"{current['id']} {current_target}"
            )
    manifest = manifest or {"versions": entries}
    native = entries if len(entries) > 1 else []
    native_ids = {entry["id"] for entry in native}
    options = []
    for entry in native:
        root = native_version_root(entry, site_origin)
        equivalent = fallback = False
        if logical_id is not None:
            target = resolved_logical_target(route_map, logical_id, entry["id"])
            if target is not None:
                url, equivalent = f"{root}/{target}", True
            else:
                url, fallback = f"{root}/{docs_prefix}#hg-version-fallback", True
        else:
            home = "cn/" if language == "cn" else ""
            peer = site / entry["publishPath"] / local_path / "index.html"
            if local_path.endswith("404.html"):
                # Error documents have no peer; every version offers its home.
                url = f"{root}/{home}"
            elif local_path == home or entry["id"] == current["id"] or (
                peer.is_file() and not refresh_target_from_file(peer)
            ):
                url, equivalent = f"{root}/{local_path}", True
            else:
                url = f"{root}/{home}"
        options.append(
            {
                "active": entry["id"] == current["id"],
                "available": True,
                "disabledReason": "",
                "equivalent": equivalent,
                "fallback": fallback,
                "id": entry["id"],
                "title": entry["name"],
                "url": url,
            }
        )
    menu = {
        item["version"]: item["url"]
        for item in version_urls(
            manifest, site_origin, language, historical_origin, native_ids
        )
    }
    for entry in manifest["versions"]:
        if entry["id"] in native_ids:
            continue
        docs_url = menu[entry["id"]]
        # version-options.html strips the language Docs suffix to find the root.
        root = docs_url.removesuffix("/" + docs_prefix)
        equivalent = fallback = False
        url = docs_url
        if logical_id is not None:
            target = resolved_logical_target(route_map, logical_id, entry["id"])
            if target is not None:
                url, equivalent = f"{root}/{target}", True
            else:
                url, fallback = f"{root}/{docs_prefix}#hg-version-fallback", True
        options.append(
            {
                # OINK marks an external entry active only outside a native matrix.
                "active": not native and entry["id"] == current["id"],
                "available": True,
                "disabledReason": "",
                "equivalent": equivalent,
                "fallback": fallback,
                "id": entry["id"],
                "title": entry["name"],
                "url": url,
            }
        )
    return options


def refresh_target_from_file(path: pathlib.Path) -> str | None:
    document = DocumentParser()
    document.feed(path.read_text(encoding="utf-8"))
    return refresh_target(document)


def page_edition(
    relative: str, entries: list[dict]
) -> tuple[dict, str]:
    """Return the rendered edition and language of one artifact path."""
    head, _, rest = relative.partition("/")
    current = next(
        (entry for entry in entries if entry["archived"] and entry["publishPath"] == head),
        None,
    )
    if current is None:
        current, rest = entries[0], relative
    return current, "cn" if rest.startswith("cn/") else "en"


def search_binding_required(
    relative: str, document: DocumentParser, entries: list[dict]
) -> bool:
    """Whether a rendered HTML page must load its edition's search index.

    Redirects, error documents, Print views and the client-go vanity page
    carry no search. OINK also disables search on non-shell content types
    (``shell/search-enabled.html``), which then render no search control,
    dialog or shell chrome; any page that offers one of them, every Docs
    page and every home page must bind the index.
    """
    head, _, rest = relative.partition("/")
    local = rest if any(
        entry["archived"] and entry["publishPath"] == head for entry in entries
    ) else relative
    if (
        local == "client-go/index.html"
        or local.endswith("404.html")
        or local.startswith(("_print/", "cn/_print/"))
    ):
        return False
    if refresh_target(document) is not None:
        return False
    if local in {"index.html", "cn/index.html"} or local.startswith(
        ("docs/", "cn/docs/")
    ):
        return True
    return document.search_surface


def native_search_bindings(
    site: pathlib.Path, entries: list[dict], site_origin: str = CANONICAL_ORIGIN
) -> dict[tuple[str, str, str], str]:
    """Each (version, language) has one fresh index bound to its own pages.

    Index entries carry a title and a ref inside their exact edition and
    language. An optional split body file must pair with its index, and
    rendered pages must load the digests of their own cell.
    """
    expected = {
        (entry["id"], language) for entry in entries for language in ("en", "cn")
    }
    prefix = deployment_prefix(site_origin)
    by_id = {entry["id"]: entry for entry in entries}
    archived_roots = tuple(
        native_version_root(item) + "/" for item in entries if item["archived"]
    )
    files: dict[tuple[str, str, str], list[pathlib.Path]] = {}
    for path in sorted(site.rglob("offline-search-*.json")):
        match = NATIVE_SEARCH_RE.fullmatch(path.name)
        if match is None or path.parent != site:
            fail(f"unexpected search resource: {path.relative_to(site)}")
        if hashlib.md5(path.read_bytes()).hexdigest() != match["digest"]:
            fail(f"stale search resource fingerprint: {path.name}")
        key = (match["version"] or "latest", match["language"])
        if key not in expected:
            fail(f"search resource for an unbuilt site: {path.name}")
        files.setdefault((match["kind"], *key), []).append(path)
    bound: dict[tuple[str, str, str], str] = {}
    for version, language in sorted(expected):
        indexes = files.get(("index", version, language), [])
        bodies = files.get(("body", version, language), [])
        if len(indexes) != 1:
            fail(
                f"native search indexes are missing or duplicated for {version} "
                f"{language}: expected one, found {len(indexes)}: "
                f"{[path.name for path in indexes]!r}"
            )
        if len(bodies) > 1:
            fail(f"duplicate search bodies for {version} {language}: {[path.name for path in bodies]!r}")
        entry = by_id[version]
        root = native_version_root(entry)
        language_root = edition_language_root(entry, language)
        refs: set[str] = set()
        for kind, path in (("index", indexes[0]), *(("body", body) for body in bodies)):
            bound[(kind, version, language)] = prefix + "/" + path.name
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except json.JSONDecodeError as error:
                fail(f"invalid search JSON in {path.name}: {error}")
            if not isinstance(data, list) or not data:
                fail(f"empty search resource: {path.name}")
            for item in data:
                ref = item.get("ref") if isinstance(item, dict) else None
                if not isinstance(ref, str) or not ref.startswith("/") or ref.startswith("//"):
                    fail(f"invalid search entry in {path.name}")
                if kind == "index":
                    title = item.get("title")
                    if not isinstance(title, str) or not title.strip():
                        fail(f"search entry has no title in {path.name}: {ref}")
                    refs.add(ref)
                elif ref not in refs:
                    fail(f"search body has no paired index entry in {path.name}: {ref}")
                elif not isinstance(item.get("body"), str):
                    fail(f"search body entry has no text in {path.name}: {ref}")
                if "/_nav/" in ref.lower():
                    fail(f"private Docs navigation route leaked into search: {ref}")
                ref_path = urllib.parse.urlsplit(ref).path
                if not ref_path.startswith(prefix + "/"):
                    fail(f"search ref leaves site base in {path.name}: {ref}")
                ref_path = ref_path[len(prefix):]
                if root and not ref_path.startswith(root + "/"):
                    fail(f"search ref leaves version {version} in {path.name}: {ref}")
                if not root and ref_path.startswith(archived_roots):
                    fail(f"latest search indexes an archived page: {ref}")
                in_chinese = ref_path.startswith(edition_language_root(entry, "cn"))
                if (language == "cn") != in_chinese or not ref_path.startswith(language_root):
                    fail(f"search ref leaves language {language} in {path.name}: {ref}")
                if not target_exists(site, ref_path):
                    fail(f"search ref target is missing in {path.name}: {ref}")
    return bound


def validate_search_binding(
    relative: str, document: DocumentParser, entries: list[dict],
    bound: dict[tuple[str, str, str], str],
) -> None:
    """Use the same parsed HTML as the language and version switch checks."""
    attributes = document.search_sources
    if not attributes["index"] and not attributes["body"]:
        if not search_binding_required(relative, document, entries):
            return
        fail(f"HTML shell page has no native search index binding: {relative}")
    current, language = page_edition(relative, entries)
    for kind in ("index", "body"):
        expected_url = bound.get((kind, current["id"], language))
        observed = attributes[kind]
        if observed != ([expected_url] if expected_url else []):
            fail(
                f"search {kind} binding mismatch in {relative}: "
                f"{observed!r} != {expected_url!r}"
            )


def validate_native_search(
    site: pathlib.Path, entries: list[dict], site_origin: str = CANONICAL_ORIGIN
) -> int:
    """Validate search independently of other site contracts."""
    bound = native_search_bindings(site, entries, site_origin)
    for page in sorted(site.rglob("*.html")):
        document = DocumentParser()
        document.feed(page.read_text(encoding="utf-8"))
        validate_search_binding(page.relative_to(site).as_posix(), document, entries, bound)
    return sum(1 for kind, *_ in bound if kind == "index")


def contract_file_for_path(public_path: str) -> str:
    """Return the artifact file Apache serves for one public path."""
    if public_path == "/":
        return "index.html"
    return public_path.lstrip("/") + ("index.html" if public_path.endswith("/") else "")


def validate_legacy_redirect_contract(
    site: pathlib.Path,
    entries: list[dict],
    redirects: list,
    htaccess: str,
    manifest: dict,
) -> int:
    """Retired /versions/ URLs must reach a published file through .htaccess.

    Shared root static assets have one artifact copy; archived pages exist
    only when their release is in this build, but the mapping always holds.
    """
    rules = htaccess_redirects(htaccess)
    built = {entry["publishPath"] for entry in entries if entry["archived"]}
    configured = {entry["publishPath"] for entry in manifest["versions"] if entry["archived"]}
    checked = 0
    for redirect in redirects:
        path, location = redirect.get("path"), redirect.get("location")
        file_path, markers = redirect.get("file"), redirect.get("contains")
        if (
            not isinstance(path, str)
            or not path.startswith("/versions/")
            or not isinstance(location, str)
            or not location.startswith("/")
            or location.startswith("//")
            or redirect.get("status") != LEGACY_REDIRECT_STATUS
            or file_path != contract_file_for_path(location)
            or ".." in pathlib.PurePosixPath(file_path).parts
            or not isinstance(markers, list)
            or not all(isinstance(marker, str) and marker for marker in markers)
        ):
            fail(f"invalid legacy redirect contract: {redirect!r}")
        observed = apply_htaccess_redirects(rules, path)
        if observed != (redirect["status"], location):
            fail(f"legacy redirect mismatch for {path}: {observed!r} != {(redirect['status'], location)!r}")
        head = location.lstrip("/").partition("/")[0]
        if head in configured and head not in built:
            continue
        target = site / file_path
        if not target.is_file():
            fail(f"legacy redirect target is missing for {path}: {location}")
        body = target.read_text(encoding="utf-8", errors="replace")
        for marker in markers:
            if marker not in body:
                fail(f"legacy redirect marker missing for {path}: {marker}")
        checked += 1
    return checked


def validate_url_contract(
    site: pathlib.Path,
    entries: list[dict],
    manifest: dict | None = None,
    htaccess: str | None = None,
) -> int:
    contract = json.loads(URL_CONTRACT.read_text(encoding="utf-8"))
    if (
        contract.get("schemaVersion") != 1
        or not isinstance(contract.get("routes"), list)
        or not isinstance(contract.get("legacyRedirects"), list)
        or not contract["legacyRedirects"]
    ):
        fail(f"invalid URL contract: {URL_CONTRACT}")
    manifest = manifest or load_manifest(ROOT / "versions.json")
    htaccess = (
        htaccess if htaccess is not None else (ROOT / ".htaccess").read_text(encoding="utf-8")
    )
    checked = validate_legacy_redirect_contract(
        site, entries, contract["legacyRedirects"], htaccess, manifest
    )
    by_id = {entry["id"]: entry for entry in entries}
    for route in contract["routes"]:
        public_path, file_path = route.get("path"), route.get("file")
        markers = route.get("contains")
        if (
            not isinstance(public_path, str)
            or not public_path.startswith("/")
            or not isinstance(file_path, str)
            or ".." in pathlib.PurePosixPath(file_path).parts
            or not isinstance(markers, list)
            or not all(isinstance(marker, str) and marker for marker in markers)
        ):
            fail(f"invalid URL contract route: {route!r}")
        expected_file = contract_file_for_path(public_path)
        if file_path != expected_file:
            fail(f"URL contract path/file mismatch: {public_path} -> {file_path}")
        versions = route.get("versions")
        if not isinstance(versions, list) or not versions:
            fail(f"URL contract route names no versions: {route!r}")
        for version in versions:
            entry = by_id.get(version)
            if entry is None:
                if version not in manifest_version_ids(manifest):
                    fail(f"URL contract names an unknown version: {version}")
                continue
            target = site / entry["publishPath"] / file_path
            if not target.is_file():
                fail(f"URL contract target missing for {version}: {public_path}")
            body = target.read_text(encoding="utf-8")
            for marker in markers:
                if marker not in body:
                    fail(f"URL contract marker missing for {version} {public_path}: {marker}")
            checked += 1
    return checked


LANGUAGE_OPTION_TITLES = {"en-US": "English", "zh-CN": "简体中文"}
ARCHIVE_NOTICE_RE = re.compile(
    r"fa-box-archive td-page-notice__icon[^>]*>\s*</i>(?P<body>.*?)</p>", re.DOTALL
)
LATEST_NOTICE_LINK_RE = re.compile(
    r"<a\b[^>]*\bhref=[\"']?(?P<href>[^\"'\s>]+)[^>]*\bdata-td-link=[\"']?latest\b"
)


def edition_language_root(entry: dict, language: str) -> str:
    """Return ``/``, ``/cn/``, ``/<id>/`` or ``/<id>/cn/`` for one edition."""
    return native_version_root(entry) + ("/cn/" if language == "cn" else "/")


def validate_language_switch_contract(
    action_data: dict,
    relative: str,
    site: pathlib.Path,
    current: dict,
    local_path: str,
    archived_roots: tuple[str, ...],
    site_origin: str = CANONICAL_ORIGIN,
) -> None:
    """Require one exact language switch that stays inside the page's edition.

    Each option names the translated peer when the edition publishes it as a
    real page, else that language's home in the same edition; a switch never
    crosses into latest or another release.
    """
    actions = action_data.get("actions")
    if not isinstance(actions, list):
        fail(f"action manifest has no actions array in {relative}")
    switches = [
        action
        for action in actions
        if isinstance(action, dict) and action.get("id") == "switch_language"
    ]
    if (
        len(switches) != 1
        or switches[0].get("available") is not True
        or not isinstance(switches[0].get("options"), list)
    ):
        fail(f"language switch contract missing in {relative}")
    options = switches[0]["options"]
    if [
        option.get("id") if isinstance(option, dict) else None for option in options
    ] != list(LANGUAGE_OPTION_TITLES):
        fail(f"language switch options mismatch in {relative}")
    current_language = "zh-CN" if local_path.startswith("cn/") else "en-US"
    english_local = local_path.removeprefix("cn/")
    for option in options:
        language = option["id"]
        edition_root = edition_language_root(
            current, "cn" if language == "zh-CN" else "en"
        )
        url = option.get("url")
        if (
            option.get("title") != LANGUAGE_OPTION_TITLES[language]
            or option.get("available") is not True
            or option.get("active") is not (language == current_language)
        ):
            fail(f"language switch metadata mismatch in {relative}: {language}")
        if not isinstance(url, str) or not url.startswith("/") or url.startswith("//"):
            fail(f"language switch URL is not edition-relative in {relative}: {url!r}")
        prefix = deployment_prefix(site_origin)
        if not url.startswith(prefix + "/"):
            fail(f"language switch leaves site base in {relative}: {url!r}")
        url = url[len(prefix):]
        path = urllib.parse.urlsplit(url).path
        inside = path.startswith(edition_root) or path == edition_root.rstrip("/")
        if language == "en-US":
            inside = inside and not path.startswith(edition_language_root(current, "cn"))
        if not current["archived"]:
            inside = inside and not path.startswith(archived_roots)
        if not inside:
            fail(
                f"language switch leaves edition {current['id']} in {relative}: "
                f"{language} -> {url}"
            )
        peer_local = english_local if language == "en-US" else "cn/" + english_local
        peer = site / current["publishPath"] / peer_local
        peer_file = peer if peer_local.endswith(".html") else peer / "index.html"
        if peer_file.is_file() and not refresh_target_from_file(peer_file):
            expected = native_version_root(current) + "/" + peer_local
        else:
            expected = edition_root
        if url != expected:
            fail(
                f"language switch URL mismatch in {relative}: "
                f"{language} {url} != {expected}"
            )


def validate_archive_notice(
    text: str, relative: str, current: dict, archived_roots: tuple[str, ...],
    site_origin: str = CANONICAL_ORIGIN,
) -> None:
    """Archived shell pages carry one banner linking back into latest."""
    notices = list(ARCHIVE_NOTICE_RE.finditer(text))
    if not current["archived"]:
        if notices:
            fail(f"latest page carries an archive notice: {relative}")
        return
    if len(notices) != 1:
        fail(f"archived page needs exactly one archive notice: {relative}")
    body = notices[0]["body"]
    links = LATEST_NOTICE_LINK_RE.findall(body)
    if current["name"] not in re.sub(r"<[^>]+>", "", body) or len(links) != 1:
        fail(f"archive notice does not name {current['id']} and latest: {relative}")
    target = resolve_site_path(html.unescape(links[0]), site_origin)
    if target is None or target.startswith(archived_roots):
        fail(f"archive notice does not link to latest in {relative}: {links[0]}")


def validate_switch_page(
    path: pathlib.Path,
    site: pathlib.Path,
    entries: list[dict],
    route_map: dict,
    site_origin: str = CANONICAL_ORIGIN,
    manifest: dict | None = None,
    historical_origin: str | None = None,
    search_bindings: dict[tuple[str, str, str], str] | None = None,
) -> int:
    """Validate one rendered page's shell contracts; return 1 when checked.

    Every non-redirect HTML shell page carries an action manifest. Only the
    Go vanity redirect is exempt, and error documents are checked whenever
    they carry one.
    """
    relative = path.relative_to(site).as_posix()
    head, _, rest = relative.partition("/")
    current = next(
        (entry for entry in entries if entry["archived"] and entry["publishPath"] == head),
        None,
    )
    if current is None:
        current, rest = entries[0], relative
    archived_roots = tuple(
        native_version_root(entry) + "/" for entry in entries if entry["archived"]
    )
    text = path.read_text(encoding="utf-8")
    manifests = list(ACTION_MANIFEST_RE.finditer(text))
    document = DocumentParser()
    document.feed(text)
    if search_bindings is not None:
        validate_search_binding(relative, document, entries, search_bindings)
    redirect = refresh_target(document)
    is_error_document = rest.endswith("404.html")
    if not manifests:
        if redirect is not None or rest == "client-go/index.html" or is_error_document:
            return 0
        fail(f"HTML shell page has no action manifest: {relative}")
    if redirect is not None:
        fail(f"redirect page carries an action manifest: {relative}")
    if len(manifests) != 1:
        fail(f"unexpected action manifest count in {relative}")
    try:
        action_data = json.loads(manifests[0].group("body"))
    except json.JSONDecodeError as error:
        fail(f"malformed action manifest in {relative}: {error}")
    if not isinstance(action_data, dict) or not isinstance(action_data.get("actions"), list):
        fail(f"action manifest has no actions array in {relative}")
    switch = next(
        (
            item
            for item in action_data["actions"]
            if isinstance(item, dict) and item.get("id") == "switch_version"
        ),
        None,
    )
    # Archived pages share the site's static images with latest.
    validate_social_image_metadata(
        document,
        relative,
        site,
        base_url(site_origin, ""),
        allow_missing=False,
    )
    local_path = rest.removesuffix("index.html")
    is_print = local_path.startswith(("_print/", "cn/_print/"))
    if is_print:
        local_path = local_path.replace("_print/", "", 1)
    validate_language_switch_contract(
        action_data, relative, site, current, local_path, archived_roots, site_origin
    )
    if not is_print and not is_error_document:
        validate_archive_notice(text, relative, current, archived_roots, site_origin)
    expected = native_version_switch_options(
        entries,
        route_map,
        current,
        _canonical_docs_target(document, current, site_origin),
        local_path,
        site,
        manifest=manifest,
        site_origin=site_origin,
        historical_origin=historical_origin,
    )
    if switch is None or switch.get("options") != expected:
        observed = switch.get("options") if switch else None
        fail(
            f"version switch contract mismatch in {relative}: "
            f"{json.dumps(observed, sort_keys=True)} != {json.dumps(expected, sort_keys=True)}"
        )
    if not is_print:
        require_version_switch_matches_native(document, expected, relative)
    return 1


def resolve_site_path(value: str, site_origin: str) -> str | None:
    """Map a same-origin URL under the configured mount to its artifact path."""
    parts = urllib.parse.urlsplit(value)
    origin = urllib.parse.urlsplit(site_origin)
    if parts.scheme or parts.netloc:
        if (parts.scheme.lower(), parts.netloc.lower()) != (
            origin.scheme.lower(),
            origin.netloc.lower(),
        ):
            return None
    prefix = deployment_prefix(site_origin)
    if parts.query or parts.fragment or not parts.path.startswith(prefix + "/"):
        return None
    return parts.path[len(prefix):]


def page_actions(path: pathlib.Path, relative: str) -> dict[str, dict]:
    match = ACTION_MANIFEST_RE.search(path.read_text(encoding="utf-8"))
    if match is None:
        fail(f"page has no action manifest: {relative}")
    try:
        data = json.loads(match.group("body"))
    except json.JSONDecodeError as error:
        fail(f"malformed action manifest in {relative}: {error}")
    return {
        action.get("id"): action
        for action in data.get("actions", [])
        if isinstance(action, dict)
    }


def validate_legacy_route_aliases(
    site: pathlib.Path, entries: list[dict], manifest: dict, site_origin: str
) -> int:
    """Every retired 1.3/1.0 flat route is a same-edition alias of its page.

    Refresh and canonical agree on the moved page in the same release and
    language, that page is real, and its edit/history actions still name the
    pre-move file on the release branch. Synthetic section pages created by
    staging expose no repository actions.
    """
    repository = manifest["repository"].removesuffix(".git")
    checked = 0
    for entry in entries:
        if entry["id"] not in LEGACY_IA_VERSIONS:
            continue
        base = base_url(site_origin, entry["publishPath"])
        source_map_path = site / f"build-metadata/version-source-map-{entry['id']}.json"
        try:
            source_map = json.loads(source_map_path.read_text(encoding="utf-8"))["files"]
        except (OSError, UnicodeError, json.JSONDecodeError, KeyError, TypeError) as error:
            fail(f"source map is unreadable for {entry['id']}: {error}")
        branch = entry["githubBranch"]
        for language, old_relative, new_relative, old_route in legacy_route_aliases():
            prefix = "cn/" if language == "cn" else ""
            alias_relative = f"{entry['publishPath']}/{prefix}{old_route}index.html"
            alias = site / alias_relative
            if not alias.is_file():
                fail(f"legacy alias is missing: /{alias_relative.removesuffix('index.html')}")
            document = DocumentParser()
            document.feed(alias.read_text(encoding="utf-8"))
            page_route = "docs/" + new_relative.removesuffix(".md") + "/"
            expected = urllib.parse.urljoin(base, prefix + page_route)
            if refresh_target(document) != expected or document.canonical != [expected]:
                fail(
                    f"legacy alias {alias_relative} must refresh and canonicalize to "
                    f"{expected}: {refresh_target(document)!r} {document.canonical!r}"
                )
            target_relative = f"{entry['publishPath']}/{prefix}{page_route}index.html"
            target = site / target_relative
            if not target.is_file():
                fail(f"legacy alias target is missing: {target_relative}")
            page = DocumentParser()
            page.feed(target.read_text(encoding="utf-8"))
            if refresh_target(page) is not None or page.canonical != [expected]:
                fail(f"legacy alias target is not a canonical page: {target_relative}")
            original = f"content/{language}/docs/{old_relative}"
            staged = f"content/{language}/docs/{new_relative}"
            if source_map.get(staged) != original:
                fail(
                    f"moved page lost its pre-move source in {entry['id']}: "
                    f"{staged} -> {source_map.get(staged)!r}"
                )
            actions = page_actions(target, target_relative)
            for action_id, kind in (("edit_page", "edit"), ("view_history", "commits")):
                action = actions.get(action_id, {})
                if (
                    action.get("available") is not True
                    or action.get("url") != f"{repository}/{kind}/{branch}/{original}"
                ):
                    fail(
                        f"moved page {target_relative} {action_id} must name "
                        f"{branch}/{original}: {action.get('url')!r}"
                    )
            checked += 1
        for section in LEGACY_IA_SECTIONS:
            for language in ("en", "cn"):
                prefix = "cn/" if language == "cn" else ""
                relative = f"{entry['publishPath']}/{prefix}docs/{section}/index.html"
                if not (site / relative).is_file():
                    fail(f"synthetic legacy section is missing: {relative}")
                actions = page_actions(site / relative, relative)
                for action_id in ("edit_page", "view_history", "create_child_page"):
                    action = actions.get(action_id, {})
                    if action.get("available") is not False or action.get("url"):
                        fail(f"synthetic page {relative} exposes {action_id}")
    expected_count = LEGACY_IA_ALIASES_PER_VERSION * sum(
        entry["id"] in LEGACY_IA_VERSIONS for entry in entries
    )
    if checked != expected_count:
        fail(f"expected {expected_count} legacy aliases, checked {checked}")
    return checked


def validate_archived_home_aliases(
    site: pathlib.Path, entries: list[dict], site_origin: str
) -> int:
    """Each archived home opens that release's own Docs in the same language."""
    checked = 0
    for entry in entries:
        if not entry["archived"]:
            continue
        for prefix in ("", "cn/"):
            relative = f"{entry['publishPath']}/{prefix}index.html"
            path = site / relative
            if not path.is_file():
                fail(f"archived home is missing: {relative}")
            target = refresh_target_from_file(path)
            expected = f"/{entry['publishPath']}/{prefix}docs/"
            if target is None or resolve_site_path(target, site_origin) != expected:
                fail(f"archived home {relative} must refresh to {expected}: {target!r}")
            checked += 1
    return checked


def validate_latest_docs_navigation(root: pathlib.Path = ROOT) -> dict:
    """Latest renders data/docs_nav.json directly; pin its reviewed tree."""
    path = root / "data/docs_nav.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        fail(f"latest Docs navigation is unreadable: {path}: {error}")
    sections = data.get("sections") if isinstance(data, dict) else None
    paths = data.get("active_path_by_url") if isinstance(data, dict) else None
    if not isinstance(sections, list) or not isinstance(paths, dict):
        fail(f"latest Docs navigation is not materialized: {path}")
    observed = {
        "groups": len(sections),
        "pages": len(paths),
        "treeSha256": docs_navigation_tree_sha256(sections),
    }
    expected = {
        key: DOCS_NAV_EXPECTED_STATS["latest"][key]
        for key in ("groups", "pages", "treeSha256")
    }
    if observed != expected:
        fail(f"latest Docs navigation drifted: {observed!r} != {expected!r}")
    return observed


def validate_legacy_redirects(manifest: dict, template: str) -> int:
    """Verify both shared assets and version-specific paths for every release."""
    rules = htaccess_redirects(template)
    if not rules or any(
        target is not None and status != LEGACY_REDIRECT_STATUS
        for status, _pattern, target in rules
    ):
        fail("legacy /versions/ redirects are missing from .htaccess")
    checked = 0
    for entry in manifest["versions"]:
        if not entry["archived"]:
            continue
        legacy, native = f"/{entry['legacyPublishPath']}", f"/{entry['publishPath']}"
        cases = {
            legacy: native,
            legacy + "/": native + "/",
            legacy + "/docs/": native + "/docs/",
            legacy + "/cn/docs/config/": native + "/cn/docs/config/",
            legacy + "/img/logo.svg": "/img/logo.svg",
            legacy + "/img/social/card.png": "/img/social/card.png",
            legacy + "/favicon.svg": "/favicon.svg",
            legacy + "/robots.txt": "/robots.txt",
            legacy + "/images/docs/graphs/tinkerpop-modern.png": "/images/docs/graphs/tinkerpop-modern.png",
            legacy + "/docs/images/test.png": native + "/docs/images/test.png",
            legacy + "/webfonts/fa-solid-900.woff2": "/webfonts/fa-solid-900.woff2",
            legacy + "/third_party/mermaid/test.js": "/third_party/mermaid/test.js",
            legacy + "/js/chunks/test.js": "/js/chunks/test.js",
            legacy + "/css/test.css": "/css/test.css",
            legacy + "/en/": native + "/docs/",
            legacy + "/en/index.html": native + "/docs/",
        }
        controller = "language-preference.min." + "a" * 64 + ".js"
        cases[legacy + "/js/" + controller] = "/js/hg-" + controller
        for source, location in cases.items():
            observed = apply_htaccess_redirects(rules, source)
            if observed != (LEGACY_REDIRECT_STATUS, location):
                fail(f"legacy redirect does not map {source} to {location}: {observed!r}")
            checked += 1
    return checked


def validate_site(args: argparse.Namespace) -> None:
    """Validate one native multi-version output before publication."""
    manifest = load_resolved_manifest(args.resolved_manifest)
    selected = [item["id"] for item in manifest["include"]]
    by_id = {entry["id"]: entry for entry in manifest["versions"]}
    entries = [by_id[version] for version in selected]
    if not entries or entries[0]["archived"]:
        fail("native validation must include the unarchived latest version")
    historical_origin = getattr(args, "historical_origin", None)
    site = args.site.resolve()
    workers = args.workers
    if workers not in {1, 2}:
        fail("validation workers must be 1 or 2")
    metadata_path = site / "build-metadata/versions.json"
    if not metadata_path.is_file():
        fail(f"missing build metadata: {metadata_path}")
    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    if (not isinstance(metadata, dict) or metadata.get("schemaVersion") != 2
            or metadata.get("hugoProcesses") != 1):
        fail("build metadata does not describe a single native Hugo build")
    built = metadata.get("versions")
    if not isinstance(built, list) or not all(isinstance(item, dict) for item in built):
        fail("build metadata has no valid versions list")
    if [item.get("id") for item in built] != selected:
        fail(f"built versions do not match selected {selected!r}")
    for entry, item in zip(entries, built):
        require_metadata_matches(entry, item, metadata_path)
        if item.get("baseURL") != base_url(args.site_origin, entry["publishPath"]):
            fail(f"build metadata baseURL mismatch for {entry['id']}")
        if entry["archived"]:
            navigation = item.get("stage", {}).get("docsNavigation")
            if navigation != DOCS_NAV_EXPECTED_STATS[entry["id"]]:
                fail(
                    f"Docs navigation metadata mismatch for {entry['id']}: "
                    f"{navigation!r} != {DOCS_NAV_EXPECTED_STATS[entry['id']]!r}"
                )
            for shared in LATEST_ONLY_OUTPUTS:
                if (site / entry["publishPath"] / shared).exists():
                    fail(f"archived version {entry['id']} publishes latest-only {shared}")
        validate_llms_full_outputs(
            site / entry["publishPath"],
            entry,
            base_url(args.site_origin, entry["publishPath"]),
        )
    validate_latest_docs_navigation()
    template = (ROOT / ".htaccess").read_text(encoding="utf-8")
    if (site / ".htaccess").read_text(encoding="utf-8") != template:
        fail("published .htaccess differs from the repository contract")
    redirects = validate_legacy_redirects(manifest, template)
    error_documents = 0
    for page in sorted(site.rglob("404.html")):
        relative = page.relative_to(site).as_posix()
        if relative == "404.html":
            continue
        rule = page.parent / ".htaccess"
        if not rule.is_file() or rule.read_text(encoding="utf-8") != f"ErrorDocument 404 /{relative}\n":
            fail(f"error document rule missing for {relative}")
        error_documents += 1
    if error_documents != len(entries) * 2 - 1:
        fail(f"expected {len(entries) * 2 - 1} nested error documents, found {error_documents}")
    with timed_stage("output-validation"):
        subprocess.run(
            [
                sys.executable, str(ROOT / "dist/validate-site-output.py"),
                str(site), args.site_origin, "--workers", str(workers),
            ],
            cwd=ROOT,
            check=True,
        )
    with timed_stage("version-contracts"):
        bindings = native_search_bindings(site, entries, args.site_origin)
        searches = sum(1 for kind, *_ in bindings if kind == "index")
        contract_routes = validate_url_contract(site, entries, manifest, template)
        route_map = load_version_routes(manifest=manifest)
        validate_aggregate_version_routes(site, route_map, set(selected), manifest)
        homes = validate_archived_home_aliases(site, entries, args.site_origin)
        aliases = validate_legacy_route_aliases(site, entries, manifest, args.site_origin)
        pages = sorted(site.rglob("*.html"))
        check = partial(
            validate_switch_page,
            site=site,
            entries=entries,
            route_map=route_map,
            site_origin=args.site_origin,
            manifest=manifest,
            historical_origin=historical_origin,
            search_bindings=bindings,
        )
        if workers == 2:
            with ProcessPoolExecutor(max_workers=2) as executor:
                switch_pages = sum(executor.map(check, pages, chunksize=32))
        else:
            switch_pages = sum(map(check, pages))
    if switch_pages == 0:
        fail("version validation did not inspect any action manifest")
    print(
        f"validated {', '.join(selected)}: {switch_pages} version switches, "
        f"{searches} search indexes, {contract_routes} contract routes, "
        f"{redirects} legacy redirects, {homes} archived homes, "
        f"{aliases} legacy aliases, {error_documents + 1} error documents"
    )


def built_base_urls(site: pathlib.Path, manifest: dict) -> dict[str, str]:
    """Read each version's exact rendered baseURL from a complete build."""
    metadata_path = site / "build-metadata/versions.json"
    try:
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        fail(f"route-map build metadata is unreadable: {metadata_path}: {error}")
    versions = metadata.get("versions") if isinstance(metadata, dict) else None
    if not isinstance(versions, list):
        fail(f"route-map build metadata has no versions list: {metadata_path}")
    built = [item.get("id") if isinstance(item, dict) else None for item in versions]
    if built != list(manifest_version_ids(manifest)):
        fail(
            "route-map generation needs a complete build of "
            + ", ".join(manifest_version_ids(manifest))
            + f"; found {', '.join(map(str, built))}"
        )
    result = {}
    # The latest entry defines the shared site origin, including any mount.
    for entry, item in zip(manifest["versions"], versions):
        value = item.get("baseURL")
        if item.get("publishPath") != entry["publishPath"] or not isinstance(value, str):
            fail(f"route-map build metadata is invalid for {entry['id']}")
        require_safe_url_syntax(value)
        try:
            parts = urllib.parse.urlsplit(value)
            require_safe_http_authority(parts, value)
            parts.port  # Reject a malformed or out-of-range port.
        except ValueError as error:
            fail(f"route-map baseURL is invalid for {entry['id']}: {error}")
        if (
            parts.scheme not in {"http", "https"}
            or not parts.netloc
            or parts.query
            or parts.fragment
            or not parts.path.endswith("/")
            or "//" in parts.path
            or any(segment in {".", ".."} for segment in parts.path.split("/"))
            or "%" in parts.path
            or any(char.isspace() for char in value)
            or value != base_url(result.get("latest", value), entry["publishPath"])
        ):
            fail(f"route-map baseURL is invalid for {entry['id']}: {value!r}")
        result[entry["id"]] = value
    return result


def generate_routes(args: argparse.Namespace) -> None:
    """Regenerate data/version_routes.json from a complete native build."""
    manifest = load_manifest(args.manifest)
    site = args.site.resolve()
    roots = {
        entry["id"]: site / entry["publishPath"] for entry in manifest["versions"]
    }
    data = generate_version_routes(roots, manifest, built_base_urls(site, manifest))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(data, ensure_ascii=False, sort_keys=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"generated {len(data['pages'])} logical version routes -> {args.output}")


def stage_command(args: argparse.Namespace) -> None:
    manifest = load_manifest(args.manifest)
    entry = next(
        (item for item in manifest["versions"] if item["id"] == args.version), None
    )
    if entry is None:
        fail(f"unknown version {args.version}")
    try:
        module = download_locked(ROOT, resolved_go())
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        fail(f"OINK module verification failed: {error}")
    stage_version(
        entry,
        args.sha,
        args.output,
        module_dir=pathlib.Path(module["Dir"]),
        repository=manifest["repository"],
        navigation_root=args.navigation_root,
    )


def parser() -> argparse.ArgumentParser:
    result = argparse.ArgumentParser(description=__doc__)
    result.add_argument("--manifest", type=pathlib.Path, default=ROOT / "versions.json")
    commands = result.add_subparsers(dest="command", required=True)

    prepare_parser = commands.add_parser("prepare")
    prepare_parser.add_argument("--local", action="store_true")
    prepare_parser.add_argument("--latest-sha", default="HEAD")
    prepare_parser.add_argument("--select")
    prepare_parser.add_argument("--output", type=pathlib.Path)
    prepare_parser.set_defaults(func=prepare)

    stage_parser = commands.add_parser("stage")
    stage_parser.add_argument("--version", required=True)
    stage_parser.add_argument("--sha", required=True)
    stage_parser.add_argument("--navigation-root", type=pathlib.Path, default=ROOT)
    stage_parser.add_argument("--output", type=pathlib.Path, required=True)
    stage_parser.set_defaults(func=stage_command)

    config_parser = commands.add_parser("config")
    config_parser.add_argument("--select")
    config_parser.add_argument("--stages", type=pathlib.Path)
    config_parser.add_argument("--site-origin", default=CANONICAL_ORIGIN)
    config_parser.add_argument("--historical-origin")
    config_parser.add_argument("--output", type=pathlib.Path, required=True)
    config_parser.set_defaults(func=render_config)

    build_parser = commands.add_parser("build")
    build_parser.add_argument("--resolved-manifest", type=pathlib.Path, required=True)
    build_parser.add_argument("--stages", type=pathlib.Path, required=True)
    build_parser.add_argument("--site-origin", required=True)
    build_parser.add_argument("--historical-origin")
    build_parser.add_argument("--output", type=pathlib.Path, required=True)
    build_parser.add_argument("--asf-profile")
    build_parser.add_argument("--asf-whoami")
    build_parser.set_defaults(func=build_site)

    validate_parser = commands.add_parser("validate")
    validate_parser.add_argument("--resolved-manifest", type=pathlib.Path, required=True)
    validate_parser.add_argument("--site", type=pathlib.Path, required=True)
    validate_parser.add_argument("--site-origin", required=True)
    validate_parser.add_argument("--historical-origin")
    validate_parser.add_argument("--workers", type=int, default=1)
    validate_parser.set_defaults(func=validate_site)

    routes_parser = commands.add_parser("routes", aliases=["generate-routes"])
    routes_parser.add_argument("--site", type=pathlib.Path, required=True)
    routes_parser.add_argument(
        "--output", type=pathlib.Path, default=VERSION_ROUTES
    )
    routes_parser.set_defaults(func=generate_routes)
    return result


def main() -> None:
    args = parser().parse_args()
    args.manifest = args.manifest.resolve()
    if hasattr(args, "resolved_manifest"):
        args.resolved_manifest = args.resolved_manifest.resolve()
    args.func(args)


if __name__ == "__main__":
    main()
