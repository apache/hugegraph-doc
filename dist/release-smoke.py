#!/usr/bin/env python3
# Licensed to the Apache Software Foundation (ASF) under one or more
# contributor license agreements. See the NOTICE file distributed with this
# work for additional information regarding copyright ownership. The ASF
# licenses this file to You under the Apache License, Version 2.0 (the
# "License"); you may not use this file except in compliance with the License.
# You may obtain a copy of the License at http://www.apache.org/licenses/LICENSE-2.0
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Release archive checks and assertions against disposable local services."""

import base64
import gzip
import hashlib
import http.cookiejar
import json
from itertools import islice
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import socket
import subprocess
import sys
import tarfile
import tempfile
import time
import urllib.error
import urllib.request
import zipfile
import xml.etree.ElementTree as ET

AUTH = "Basic " + base64.b64encode(b"admin:release-smoke").decode()
SERVER = "http://127.0.0.1:8080"
HUBBLE = "http://127.0.0.1:8088"
OPENER = urllib.request.build_opener(
    urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar())
)


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def request(url, body=None, hubble=False, raw=False):
    headers = {"Content-Type": "application/json", "Accept": "text/plain" if raw else "application/json"}
    if not hubble:
        headers["Authorization"] = AUTH
    data = json.dumps(body).encode() if body is not None else None
    with OPENER.open(urllib.request.Request(url, data, headers), timeout=10) as response:
        payload = response.read()
        if response.headers.get("Content-Encoding", "").lower() == "gzip":
            payload = gzip.decompress(payload)
        if raw:
            return payload.decode()
        result = json.loads(payload)
    if hubble:
        require(result.get("status") == 200, f"Hubble business failure: {result}")
        return result["data"]
    return result


def wait_for(check, timeout=120):
    deadline = time.monotonic() + timeout
    last_error = None
    while time.monotonic() < deadline:
        try:
            return check()
        except (OSError, ValueError, RuntimeError, KeyError) as error:
            last_error = error
            time.sleep(2)
    raise RuntimeError(f"Service check timed out: {last_error}")


def gremlin(script):
    response = request(SERVER + "/gremlin", {
        "gremlin": script, "bindings": {}, "language": "gremlin-groovy",
        "aliases": {"g": "__g_DEFAULT-hugegraph"},
    })
    require(response["status"]["code"] == 200, response)
    return response["result"]["data"]


def server():
    def ready():
        response = request(SERVER + "/graphspaces/DEFAULT/graphs")
        require("hugegraph" in response["graphs"], response)
        require(gremlin("g.V().count()") == [0], "Expected a fresh disposable graph")
    wait_for(ready)
    print("PASS: authenticated Server graph API and Gremlin")


METRIC_NAME = re.compile(r"[a-zA-Z_:][a-zA-Z0-9_:]*")
METRIC_LABELS = re.compile(r'\{(?:[a-zA-Z_][a-zA-Z0-9_]*="(?:[^"\\\n]|\\.)*",?)*\}')
METRIC_SAMPLE = re.compile(r"([^\s{#]+)(\{[^}]*\})?\s+\S+")


def prometheus_problems(text):
    problems, families = [], set()
    for line in text.splitlines():
        if line.startswith("# TYPE "):
            name = line.split()[2]
            if name in families:
                problems.append(f"repeated TYPE {name}")
            families.add(name)
            continue
        sample = METRIC_SAMPLE.match(line)
        if not sample:
            continue
        if not METRIC_NAME.fullmatch(sample.group(1)):
            problems.append(f"invalid metric name {sample.group(1)}")
        if sample.group(2) and not METRIC_LABELS.fullmatch(sample.group(2)):
            problems.append(f"invalid labels {line}")
    return problems


def metrics():
    # Repeated families (apache/hugegraph#3348) appear only after ServerReporter's
    # first report, 60 s after startup, so an earlier scrape passes on affected
    # builds. /metrics/gauges returns that report and stays empty until it exists.
    wait_for(lambda: require(request(SERVER + "/metrics/gauges"), "ServerReporter has not reported yet"), 180)
    statistics = request(SERVER + "/metrics/statistics", raw=True)
    # Request samples such as metrics_gauges_GET{name=...} carry the label under test;
    # hugegraph_info{version="..."} is quoted even on affected builds.
    require("{name=" in statistics, "No request sample in /metrics/statistics to check")
    problems = prometheus_problems(request(SERVER + "/metrics", raw=True)) + prometheus_problems(statistics)
    require(not problems, "Invalid Prometheus text: " + "; ".join(problems[:5]))
    print("PASS: no repeated # TYPE, invalid metric name or unquoted label in /metrics and "
          "/metrics/statistics after the first metrics report")


def loader():
    require(gremlin("g.V().hasLabel('person').count()") == [6], "Validation failed")
    require(gremlin("g.V().hasLabel('software').count()") == [2], "Validation failed")
    require(gremlin("g.E().hasLabel('knows').count()") == [2], "Validation failed")
    require(gremlin("g.E().hasLabel('created').count()") == [4], "Validation failed")
    print("PASS: Loader imported six people, two software vertices and six edges")


def hubble():
    def about():
        response = request(HUBBLE + "/about", hubble=True)
        require(response["name"] == "hugegraph-hubble", response)
    wait_for(about)
    request(HUBBLE + "/api/v1.3/auth/login", {"user_name": "admin", "user_password": "release-smoke"}, hubble=True)
    spaces = request(HUBBLE + "/api/v1.3/graphspaces/list", hubble=True)
    require("DEFAULT" in spaces["graphspaces"], spaces)
    schema = request(HUBBLE + "/api/v1.3/graphspaces/DEFAULT/graphs/hugegraph/schema/groovy", hubble=True)
    require("person" in schema["schema"] and "knows" in schema["schema"], schema)
    print("PASS: Hubble login, graphspace and schema export through Server")


def stopped(port):
    def check():
        with socket.socket() as connection:
            connection.settimeout(1)
            require(connection.connect_ex(("127.0.0.1", port)) != 0, f"Port {port} is still open")
    wait_for(check, 30)


def ports():
    for port in (8080, 8088):
        with socket.socket() as probe:
            probe.settimeout(1)
            require(probe.connect_ex(("127.0.0.1", port)) != 0, f"Port {port} is already listening")
        with socket.socket() as connection:
            connection.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            connection.bind(("127.0.0.1", port))


# Project identity is checked separately from third-party attributions. For
# example, htrace-core4-4.2.0-incubating is a real dependency name.
LEGACY_PROJECT = re.compile(
    # Match artifact IDs and project titles, including versioned component names.
    r"\bhugegraph(?:-[a-z0-9.]+)*(?:[-._:/ ]+|\s*\()incubat(?:or|ing)\b|"
    r"\bhugegraph(?:[ -]+(?:ai|computer|server|vermeer|toolchain|client|loader|hubble|tools))?"
    r"(?:[ -]+v?\d+(?:\.\d+)*)?(?:\s*\(|[ :-]+|\s+is\s+(?:currently\s+|an?\s+(?:apache\s+|effort\s+undergoing\s+))?)"
    r"incubat(?:ion|or|ing)\b|"
    # Never join a third-party '-incubating' suffix to the next attribution.
    r"(?<![\w.-])incubat(?:or|ing)(?:[-./:]+| +)(?:apache[-/ ]+)?hugegraph\b|"
    r"incubator\.apache\.org/(?:projects/)?hugegraph|hugegraph\.incubator\.apache\.org",
    re.I,
)


def release_notices(directory):
    root = Path(directory)
    license_text = (root / "LICENSE").read_text(encoding="utf-8-sig")
    notice = (root / "NOTICE").read_text(encoding="utf-8-sig").strip()

    # Compare the terms through section 9, ignoring wrapping, URL scheme and
    # the optional appendix and component notices that follow the terms.
    def terms(text):
        normalized = " ".join(text.split()).replace("https://", "http://")
        body, marker, _ = normalized.partition("END OF TERMS AND CONDITIONS")
        require(marker and body.startswith("Apache License Version 2.0"), "Missing Apache License 2.0 terms in LICENSE")
        return body

    reference = Path(__file__).resolve().parents[1] / "LICENSE"
    require(terms(license_text) == terms(reference.read_text()), "Modified Apache License 2.0 terms in LICENSE")
    # Only the project's leading attribution belongs to this release. Bundled
    # Apache dependencies may have their own, quite different, copyright years.
    match = re.match(
        r"Apache HugeGraph\b[^\r\n]*\r?\n\s*Copyright[ \t]+(?:\(c\)[ \t]+)?"
        r"([0-9]{4})(?:[ \t]*-[ \t]*([0-9]{4}))?[ \t]+The Apache Software Foundation\.?[ \t]*$",
        notice, re.I | re.M)
    require(match, "NOTICE must start with Apache HugeGraph and its ASF copyright")
    start, end = match.groups()
    require(not end or start <= end, "Reversed copyright range in HugeGraph NOTICE")
    for name, text in (("LICENSE", license_text), ("NOTICE", notice)):
        match = LEGACY_PROJECT.search(text)
        if match:
            raise RuntimeError(f"Legacy HugeGraph incubation reference in {name}: {match[0]}")
    return end or start


def documented_file(licenses, relative):
    return any(re.search(r"(?<![\w./-])(?:\./)?" + re.escape(token) + r"(?=\.(?:\s|$)|[^\w./-]|$)", licenses)
               for token in (relative.as_posix(), relative.name))


# Only this compiler include tree may use a wildcard in LICENSE.
PROTOBUF_INCLUDES = "vermeer/tools/protoc/*/include/google/protobuf/**/*.proto"


def check_protobuf_header(header):
    # Google distributes these definitions with the BSD notice in each file.
    return all(marker in header for marker in (
        "Copyright 2008 Google Inc.",
        "Redistribution and use in source and binary forms",
        "Redistributions of source code must retain",
        "Redistributions in binary form must reproduce",
        "Neither the name of Google Inc.",
        'THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS',
        "OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.",
    ))


def source_headers(directory):
    root = Path(directory)
    licenses = (root / "LICENSE").read_text(encoding="utf-8-sig")
    extensions = {".java", ".sh", ".py", ".go", ".js", ".ts", ".jsx", ".tsx", ".c", ".h",
                  ".cpp", ".cc", ".cxx", ".hpp", ".scala", ".groovy", ".gradle", ".rs", ".kt", ".proto"}
    excluded = {"node_modules", "target", "build", "generated", "third_party", "vendor"}
    # Expand a fixed path rather than interpreting arbitrary patterns from an archive.
    protobuf = set(root.glob(PROTOBUF_INCLUDES))
    declared = PROTOBUF_INCLUDES in {line.strip() for line in licenses.splitlines()}
    checked = documented = 0
    problems = []
    for path in root.rglob("*"):
        if path.suffix not in extensions or not path.is_file():
            continue
        relative = path.relative_to(root)
        if path not in protobuf and (excluded.intersection(relative.parts[:-1]) or
                                     path.name.endswith((".min.js", ".pb.go"))):
            continue
        checked += 1
        with path.open(encoding="utf-8", errors="replace") as source:
            header = "".join(islice(source, 30))
        if path in protobuf:
            if "Licensed to the Apache Software Foundation" in header:
                problems.append(f"{relative}: unexpected ASF header on third-party Protobuf source")
            elif not check_protobuf_header(header):
                problems.append(f"{relative}: missing Google Protobuf BSD notice")
            elif declared or documented_file(licenses, relative):
                documented += 1
            else:
                problems.append(f"{relative}: missing third-party attribution in LICENSE")
            continue
        if "Licensed to the Apache Software Foundation" in header and "licenses/LICENSE-2.0" in header:
            if re.search(r"SPDX-License-Identifier:\s*(?:AGPL|LGPL|GPL)(?:v?[0-9]+)?\b", header, re.I):
                problems.append(f"{relative}: conflicting SPDX and ASF headers")
            continue
        # LICENSE can list an exact project-relative path or a standalone filename.
        if documented_file(licenses, relative):
            documented += 1
        else:
            problems.append(f"{relative}: missing ASF header or third-party attribution")
    print(f"Checked {checked} source file(s) for ASF license headers, {documented} documented in LICENSE")
    require(not problems, "\n".join(problems))


def check_node(toolchain):
    pin = Path(toolchain) / "hugegraph-hubble/hubble-fe/.node-version"
    if not pin.is_file():
        return  # Older source archives do not declare this build prerequisite.
    minimum = pin.read_text().strip().lstrip("v")
    actual = subprocess.check_output(["node", "--version"], text=True).strip().lstrip("v")

    def parts(version):
        require(re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version), f"Expected stable Node.js version, got {version}")
        return tuple(map(int, version.split(".")))

    installed, required = parts(actual), parts(minimum)
    require(installed[0] == required[0] and installed >= required,
            f"Hubble requires Node.js >= {minimum} in the same major, found {actual}. See {pin}")
    require(shutil.which("pnpm"), "Hubble needs pnpm. Run corepack enable before building.")


def check_revision(pom, expected):
    root = ET.parse(pom).getroot()
    for path in ("name", "description", "url", "scm/url", "scm/connection", "scm/developerConnection"):
        value = root.findtext("{*}" + path.replace("/", "/{*}")) or ""
        require(not LEGACY_PROJECT.search(value) and not re.fullmatch(r"\s*\(incubating\)\s*", value, re.I), f"Legacy HugeGraph incubation reference in {pom} {path}")
    revision = (root.findtext("{*}properties/{*}revision") or "").strip()
    require(revision == expected, f"Expected revision {expected} in {pom}, found {revision or 'none'}")


def checksum(filename):
    archive = Path(filename)
    digest = hashlib.sha512()
    with archive.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    text = Path(filename + ".sha512").read_text().strip()
    # ASF releases use either a bare digest, shasum or BSD checksum format.
    name = re.escape(archive.name)
    value = digest.hexdigest()
    checksum = f"(?i:{value})"
    formats = (rf"{checksum}(?:[ \t]+[*]?(?:\./)?{name})?", rf"SHA512\s*\({name}\)\s*=\s*{checksum}")
    require(any(re.fullmatch(pattern, text) for pattern in formats), f"Invalid SHA512: {archive.name}")
    print(f"PASS: SHA512 {archive.name}")


def frontend_packages(frontend):
    # Use the same production dependency closure as Toolchain's notice generator.
    tree = json.loads(subprocess.check_output(
        ["pnpm", "list", "--prod", "--depth", "Infinity", "--json"], cwd=frontend))
    require(isinstance(tree, list) and len(tree) == 1, "Expected one Hubble frontend")
    pending, packages = list(tree), set()
    while pending:
        current = pending.pop()
        for name, package in current.get("dependencies", {}).items():
            packages.add(f"{name}@{package['version']}")
            pending.append(package)
    require(packages, "No installed Hubble production dependencies")
    return packages


def check_frontend_notices(source, distribution, version, review):
    """Verify the notices shipped with Toolchain and its standalone Hubble UI."""
    source, distribution = Path(source), Path(distribution)
    notices = Path("licenses/fe-licenses")
    original = source / "hugegraph-dist/release-docs" / notices
    lock = source / "hugegraph-hubble/hubble-fe/pnpm-lock.yaml"
    hubble = distribution / f"apache-hugegraph-hubble-{version}"
    inventory = json.loads((original / "inventory.json").read_bytes())
    require(isinstance(inventory, dict) and inventory.get("schema") == 1, "Unsupported Hubble license inventory")
    packages = inventory.get("packages")
    require(isinstance(packages, list) and packages and len(packages) == inventory.get("packageCount"),
            "Missing or incomplete Hubble license inventory")
    require(hashlib.sha256(lock.read_bytes()).hexdigest() == inventory.get("lockfileSha256"),
            "Hubble license inventory does not match pnpm-lock.yaml")
    for name in ("inventory.json", "THIRD-PARTY.txt"):
        expected = (original / name).read_bytes()
        require(expected.strip(), f"Empty Hubble {name}")
        for root in (distribution, hubble):
            actual = root / notices / name
            require(actual.read_bytes() == expected, f"Hubble notices differ from source: {actual}")

    bundle = (original / "THIRD-PARTY.txt").read_bytes()
    unresolved, seen = [], set()
    for entry in packages:
        require(isinstance(entry, dict) and entry.get("name") and entry.get("version"),
                "Malformed Hubble package record")
        key = f"{entry['name']}@{entry['version']}"
        require(key not in seen, f"Duplicate Hubble package: {key}")
        seen.add(key)
        texts = entry.get("texts")
        license_id = entry.get("declaredLicense")
        if (entry.get("status") == "upstream-license-text-required" and texts == []
                and license_id in ("MIT", "ISC") and not entry.get("discrepancy")):
            review.append(f"{key} ({license_id}) — Missing upstream license text")
            continue
        if (entry.get("status") != "text-preserved" or entry.get("discrepancy") or
                not isinstance(texts, list) or not texts):
            reason = entry.get("discrepancy") or "Missing upstream license text"
            unresolved.append(f"{key} — {reason}")
            continue
        for text in texts:
            require(isinstance(text, dict) and text.get("source") and text.get("origin") and
                    isinstance(text.get("bytes"), int) and text["bytes"] > 0 and text.get("sha256"),
                    f"Missing Hubble license metadata for {key}")
            # The generator appends the verbatim text (which may contain CRLFs)
            # immediately after this header. Verify its bytes, not just the label.
            prefix = (f"\n{'=' * 72}\n{key}\nDeclared package license: {entry.get('declaredLicense')}\n"
                      f"Source: {text['source']}\nOrigin: {text['origin']}\n"
                      f"SHA-256: {text['sha256']}\n{'-' * 72}\n").encode()
            offset = bundle.find(prefix)
            require(offset >= 0, f"Missing Hubble license text for {key}")
            start = offset + len(prefix)
            data = bundle[start:start + text["bytes"]]
            require(len(data) == text["bytes"] and data.strip() and hashlib.sha256(data).hexdigest() == text["sha256"],
                    f"Incorrect Hubble license text for {key}")
    require(not unresolved, "Unresolved Hubble frontend notices:\n" + "\n".join(unresolved))
    missing = frontend_packages(lock.parent) - seen
    require(not missing, f"Missing Hubble inventory entries: {sorted(missing)}")
    return len(packages)


def frontend_licenses(source, distribution, version, report):
    review = []
    try:
        count = check_frontend_notices(source, distribution, version, review)
    except (RuntimeError, OSError, ValueError, subprocess.CalledProcessError) as error:
        Path(report).write_text(f"Hubble frontend license inventory\n{error}\n" + "\n".join(review))
        raise
    if review:
        details = "Hubble frontend notices for manual review:\n" + "\n".join(review)
        Path(report).write_text(details + "\n")
        print(f"WARN: {details}")
    else:
        print(f"PASS: Hubble frontend license inventory ({count} packages)")


def binary_licenses(directory, report):
    # Maven declarations identify bundled components; aggregate NOTICE keyword
    # mentions do not identify the license of an actual packaged dependency.
    prohibited = re.compile(r"\b(?:AGPL|LGPL|GPL)(?:[- ]?v?[0-9]+(?:\.[0-9]+)?)?\b|\b(?:BCL|RSAL|QPL|SSPL|CPOL|NPL-?1(?:\.0)?|CC-BY-NC)\b|GNU .*General Public License|"
                            r"Sleepycat|BSD-4-Clause|Binary Code License|JSR-275|Amazon Software License|"
                            r"Creative Commons Non-Commercial|JSON\.org", re.I)
    exceptions = re.compile(r"classpath|exception|\bCPE\b", re.I)
    conditional = re.compile(r"\b(?:CDDL|CPL|EPL|IPL|MPL|SPL|OFL)(?:[- ]?v?[0-9]+(?:\.[0-9]+)?)?\b|"
                             r"Mozilla Public|Eclipse Public|Common Development|CC-BY", re.I)
    permissive = re.compile(r"Apache|\bMIT\b|\bBSD\b|\bISC\b|Zlib|Boost|W3C|Public Domain|CC0", re.I)

    denial = re.compile(r"\b(?:no|without|not(?:\s+(?:grant|include|provide))?)\s+"
                        r"(?:(?:a|an|the|any|explicit|special|license)\s+)*(?:classpath|exceptions?|CPE)\b", re.I)

    def declaration(item):
        name = (item.findtext("{*}name") or "").strip()
        url = (item.findtext("{*}url") or "").strip()
        comments = item.findtext("{*}comments") or ""
        # URLs can identify a license or its exception. Free-form comments
        # mentioning another license do not establish an alternative grant.
        label = name or url
        if name and prohibited.search(url) and not prohibited.search(name):
            label += " " + url
        detail = url + " " + comments
        if exceptions.search(detail) and not denial.search(detail):
            label += " " + detail.strip()
        return label

    review, errors = [], []
    for library in Path(directory).rglob("lib/*.jar"):
        with zipfile.ZipFile(library) as archive:
            poms = [item for item in archive.infolist()
                    if item.filename.startswith("META-INF/maven/") and item.filename.endswith("/pom.xml")]
            if not poms:
                review.append(f"{library}: no embedded Maven POM; inspect the component license")
            for entry in poms:
                context = f"{library}!{entry.filename}"
                try:
                    root = ET.fromstring(archive.read(entry))
                    labels = [declaration(item) for item in root.findall("{*}licenses/{*}license")]
                except ET.ParseError:
                    labels = []
                if not labels or not all(labels):
                    review.append(f"{context}: missing/invalid license declaration; inspect inherited/actual license")
                else:
                    # 'GPL or later' remains Category X. Only explicit non-X
                    # license evidence or an exception requires choice review.
                    only_x = [bool(prohibited.search(label)) and not exceptions.search(label) and
                              not (conditional.search(prohibited.sub("", label)) or
                                   permissive.search(prohibited.sub("", label))) for label in labels]
                    if all(only_x):
                        errors.append(f"{context}: Category-X-only declaration: {' | '.join(labels)}")
                    elif len(labels) > 1 or any(prohibited.search(label) or exceptions.search(label) or
                                               conditional.search(label) or not permissive.search(label) for label in labels):
                        review.append(f"{context}: review license selection/conditions: {' | '.join(labels)}")
    Path(report).write_text("MANUAL LICENSING REVIEW (automatic checks are not release approval)\n" +
                            "\n".join(review + errors) + "\n")
    print(f"Manual license review: {len(review)} declarations; report: {report}")
    require(not errors, "\n".join(errors))


def properties(filename, *assignments):
    # These runtime overrides are single-line scalar properties. Remove only
    # their active definitions; preserve comments and every other setting.
    updates = dict(item.split("=", 1) for item in assignments)
    pattern = re.compile(r"^\s*(?:" + "|".join(re.escape(key) for key in updates) + r")\s*[=:]")
    path = Path(filename)
    content = "".join(line for line in path.read_text().splitlines(keepends=True) if not pattern.match(line))
    if content and not content.endswith("\n"):
        content += "\n"
    path.write_text(content + "".join(f"{key}={value}\n" for key, value in updates.items()))


def embedded_versions(version, server_directory, toolchain_directory):
    directories = [(Path(server_directory), {"hugegraph-core", "hugegraph-api", "hugegraph-dist"})]
    for module, required in (("loader", {"hugegraph-client", "hugegraph-loader"}),
                             ("tools", {"hugegraph-client", "hugegraph-tools"}),
                             ("hubble", {"hugegraph-client", "hubble-be"})):
        directories.append((Path(toolchain_directory) / f"apache-hugegraph-{module}-{version}", required))
    for directory, required in directories:
        seen = set()
        identities = set()
        for library in (directory / "lib").glob("*.jar"):
            known_name = library.name.startswith(("hugegraph-", "hg-", "hubble-"))
            coordinates = []
            with zipfile.ZipFile(library) as archive:
                for entry in archive.infolist():
                    if not entry.filename.endswith("/pom.properties"):
                        continue
                    properties = dict(line.split("=", 1) for line in archive.read(entry).decode("iso-8859-1").splitlines()
                                      if "=" in line and not line.startswith("#"))
                    if properties.get("groupId") == "org.apache.hugegraph":
                        coordinates.append(properties)
            if not coordinates:
                require(not known_name, f"Missing HugeGraph Maven metadata: {library}")
                continue
            shaded_loader = library.name == f"apache-hugegraph-loader-{version}-shaded.jar"
            require(library.name.endswith(f"-{version}.jar") or shaded_loader,
                    f"Mixed embedded version: {library}")
            require(all(item.get("version") == version for item in coordinates),
                    f"Wrong embedded Maven coordinates: {library}")
            # Shaded JARs may carry several dependency coordinates. Only the
            # main artifact must match its filename; every HugeGraph coordinate
            # must still have the expected version, including renamed extras.
            main = [item for item in coordinates
                    if library.name == f"{item.get('artifactId')}-{version}.jar" or
                    (shaded_loader and item.get("artifactId") == "hugegraph-loader")]
            require(len(main) == 1, f"Missing or duplicate Maven metadata for main artifact: {library}")
            artifact = main[0]["artifactId"]
            # Loader ships both its regular JAR and its explicitly named shaded JAR.
            identity = (artifact, "shaded" if shaded_loader else "main")
            require(identity not in identities and not library.is_symlink(),
                    f"Duplicate or linked self artifact: {library}")
            identities.add(identity)
            seen.add(artifact)
        require(required <= seen, f"Missing self artifacts in {directory}: {sorted(required - seen)}")
    print("PASS: Server and Toolchain self artifacts have matching filenames and embedded Maven versions")


def staging_origin(repository, version, distribution, staging_url):
    repository = Path(repository)
    # Newer Maven Resolver versions qualify repository IDs with the URL hash.
    url_hash = hashlib.sha1(staging_url.encode()).hexdigest()
    origins = ("selected-staging", f"selected-staging-{url_hash}")
    required = {"hugegraph-common", "hg-pd-common", "hg-pd-client", "hg-pd-grpc", "hugegraph-core"}
    distribution = Path(distribution)
    require(distribution.is_dir(), f"Missing Toolchain distribution: {distribution}")
    libraries = list(distribution.rglob("lib/*.jar"))
    require(libraries, f"No distribution libraries found: {distribution}")
    for library in libraries:
        if library.name.startswith(("hugegraph-client-", "hugegraph-loader-", "hugegraph-tools-")):
            require(library.name.endswith(f"-{version}.jar"), f"Mixed Toolchain version: {library.name}")
            continue
        if library.name.startswith(("hugegraph-", "hg-")):
            require(library.name.endswith(f"-{version}.jar"), f"Mixed SDK version: {library.name}")
            required.add(library.name[:-len(f"-{version}.jar")])
    for artifact in sorted(required):
        directory = repository / "org/apache/hugegraph" / artifact / version
        metadata = (directory / "_remote.repositories").read_text().splitlines()
        for extension in ("pom", "jar"):
            name = f"{artifact}-{version}.{extension}"
            require((directory / name).is_file(), f"Missing staged artifact: {name}")
            require(any(f"{name}>{origin}=" in metadata for origin in origins),
                    f"Artifact was not fetched from selected staging: {name}")
    print(f"PASS: {len(required)} SDK coordinates resolved from selected staging")


def vermeer(directory, arch):
    root = Path(directory)
    require(arch in ("amd64", "arm64"), f"Unsupported Vermeer architecture: {arch}")
    machine = {"amd64": 62, "arm64": 183}[arch]
    for name in ("vermeer", "supervisord", "vermeer.sh"):
        path = root / name
        require(path.is_file() and path.stat().st_mode & 0o100, f"Missing or non-executable: {name}")
        with path.open("rb") as stream:
            header = stream.read(64)
        if name == "vermeer.sh":
            require(header.startswith((b"#!/bin/bash\n", b"#!/usr/bin/env bash\n")),
                    "vermeer.sh needs a leading interpreter line")
        else:
            require(len(header) == 64 and header.startswith(b"\x7fELF\x02\x01") and
                    int.from_bytes(header[16:18], "little") in (2, 3) and
                    int.from_bytes(header[18:20], "little") == machine, f"Expected Linux {arch} ELF: {name}")
    for name in ("mem_supervisor.sh", "config/default.ini", "config/master.ini",
                 "config/worker.ini", "config/supervisor.conf"):
        require((root / name).is_file(), f"Missing Vermeer file: {name}")
    require(not (root / "config/afs_client.conf").exists(), "Unexpected config/afs_client.conf")
    for component in ("bootstrap", "bootstrap4-glyphicons", "fontawesome", "glyphicons", "jquery", "supervisord"):
        name = f"licenses/LICENSE-{component}.txt"
        require((root / name).is_file(), f"Missing Vermeer license: {name}")


def vermeer_version(source):
    path = source / "apps/version/version.go"
    version = re.search(r'^const Version = "([0-9]+\.[0-9]+\.[0-9]+)"$', path.read_text(), re.MULTILINE)
    require(version, f"Expected a release version in {path}")
    return version[1]


def vermeer_source(directory, expected):
    source = Path(directory)
    for name in ("go.mod", "main.go"):
        require((source / name).is_file(), f"Missing Vermeer source: {source / name}")
    version = vermeer_version(source)
    require(version == expected, f"Vermeer source version {version} does not match release {expected}")


def stage_vermeer(source, supervisor, supervisor_license, arch, destination):
    """Stage a fresh local archive from build outputs, never rewrite a signed input."""
    source = Path(source)
    version = vermeer_version(source)
    require(arch in ("amd64", "arm64"), "Expected Linux amd64 or arm64")
    name = f"apache-hugegraph-vermeer-linux-{arch}-{version}"
    archive = Path(destination) / f"{name}.tar.gz"
    with tempfile.TemporaryDirectory(dir=destination) as temp:
        root = Path(temp) / name
        root.mkdir()
        for item in ("vermeer", "vermeer.sh", "mem_supervisor.sh"):
            shutil.copyfile(source / item, root / item)
        shutil.copyfile(supervisor, root / "supervisord")
        for item in ("LICENSE", "NOTICE"):
            shutil.copyfile(source / "release-docs" / item, root / item)
        shutil.copytree(source / "release-docs/licenses", root / "licenses", symlinks=True)
        license_path = root / "licenses/LICENSE-supervisord.txt"
        license_text = Path(supervisor_license).read_bytes()
        # Compare the stored name: a case-insensitive lookup also finds other spellings.
        if (license_path.name in os.listdir(license_path.parent) and
                license_path.is_file() and not license_path.is_symlink()):
            # The release documents may already include this license. Never replace different text.
            require(license_path.read_bytes() == license_text, f"Conflicting supervisor license: {license_path.name}")
        else:
            with license_path.open("xb") as out:
                out.write(license_text)
        shutil.copytree(source / "config", root / "config", symlinks=True,
                        ignore=shutil.ignore_patterns("afs_client.conf"))
        # Supervisor invokes the launcher directly. The source has comments before the shebang.
        launcher = root / "vermeer.sh"
        text = launcher.read_text()
        if not text.startswith("#!"):
            require("\n#!/bin/bash\n" in text, "Missing Bash interpreter in vermeer.sh")
            launcher.write_text("#!/bin/bash\n" + text.replace("\n#!/bin/bash\n", "\n", 1))
        for item in ("vermeer", "supervisord", "vermeer.sh"):
            (root / item).chmod(0o755)
        for path in root.rglob("*"):
            require(not path.is_symlink(), f"Unsupported link: {path.name}")
            if path.is_file():
                require(path.stat().st_size, f"Empty staging input: {path.name}")
        vermeer(root, arch)

        def metadata(entry):
            require(entry.isfile() or entry.isdir(), f"Unsupported staging input: {entry.name}")
            entry.mtime = 0
            entry.uid = entry.gid = 0
            entry.uname = entry.gname = ""
            entry.mode = 0o755 if entry.isdir() or entry.mode & 0o111 else 0o644
            return entry

        with gzip.GzipFile(filename=Path(temp) / archive.name, mode="wb", mtime=0) as compressed:
            with tarfile.open(fileobj=compressed, mode="w") as stream:
                stream.add(root, arcname=name, filter=metadata)
        # Keep the destination unchanged on failure or if the archive already exists.
        os.link(Path(temp) / archive.name, archive)
    print(f"Staged unsigned Vermeer archive: {archive.name}")


def extract(filename, destination):
    archive = Path(filename)
    root = archive.name.removesuffix(".tar.gz")
    destination = Path(destination)
    destination.mkdir(parents=True, exist_ok=True)
    with tarfile.open(archive, "r:gz") as stream:
        members = stream.getmembers()
        require(members, f"Empty archive: {archive.name}")
        for member in members:
            path = PurePosixPath(member.name)
            require(not path.is_absolute() and ".." not in path.parts, f"Unsafe archive path: {member.name}")
            require(not any(part.startswith("._") or part == "__MACOSX" for part in path.parts),
                    f"macOS metadata is not allowed in release archives: {member.name}")
            for part in path.parts:
                if part.lower().startswith(("apache-hugegraph", "incubator-hugegraph", "incubating-hugegraph", "hugegraph-")):
                    require(not re.search(r"incubat(?:or|ing)", part, re.I), f"Legacy HugeGraph package name: {member.name}")
            require(path.parts and path.parts[0] == root, f"Unexpected archive root: {member.name}")
            require(member.isfile() or member.isdir(), f"Unsupported archive member: {member.name}")
        # Paths and member types are validated above, including on Python 3.9/3.10 runners.
        options = {"filter": "data"} if hasattr(tarfile, "data_filter") else {}
        stream.extractall(destination, members=members, **options)
    require((destination / root).is_dir(), f"Missing archive root: {root}")


if __name__ == "__main__":
    commands = {
        "server": server, "metrics": metrics, "loader": loader, "hubble": hubble, "ports": ports,
        "stage-vermeer": stage_vermeer, "vermeer": vermeer, "vermeer-source": vermeer_source,
        "documented": lambda name: require(documented_file(Path("LICENSE").read_text(), Path(name)), name),
        "source-headers": source_headers, "release-notices": lambda path: print(release_notices(path)), "check-node": check_node, "check-revision": check_revision,
        "checksum": checksum, "extract": extract, "properties": properties,
        "frontend-licenses": frontend_licenses,
        "binary-licenses": binary_licenses, "staging-origin": staging_origin,
        "embedded-versions": embedded_versions, "stopped": lambda port: stopped(int(port)),
    }
    try:
        commands[sys.argv[1]](*sys.argv[2:])
    except (RuntimeError, OSError, ValueError, ET.ParseError, subprocess.CalledProcessError, tarfile.TarError, zipfile.BadZipFile) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        sys.exit(1)
