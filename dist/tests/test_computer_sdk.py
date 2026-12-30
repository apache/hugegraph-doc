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

"""Exercise the Computer build with an offline Maven fixture."""

import hashlib
from pathlib import Path
import subprocess
import tempfile
import unittest


DIST = Path(__file__).resolve().parents[1]
VERSION = "1.8.0"
GROUP = Path("org/apache/hugegraph")
STAGING = "https://repository.apache.org/content/repositories/orgapachehugegraph-1162/"
LIBRARIES = ("hugegraph-common", "hugegraph-rpc", "hg-pd-common", "hg-pd-grpc",
             "hg-pd-client", "hugegraph-client", "hugegraph-loader")
PARENTS = ("hugegraph", "hugegraph-commons", "hugegraph-pd", "hugegraph-toolchain")


def coordinate(name, extension="jar", version=VERSION):
    return GROUP / name / version / f"{name}-{version}.{extension}"


def install(repository, path, content, origin):
    target = repository / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(content)
    if origin is not None:
        with (target.parent / "_remote.repositories").open("a") as records:
            records.write(f"{target.name}>{origin}=\n")


def dependencies(repository, origin, omit=()):
    for name in LIBRARIES + PARENTS:
        for extension in ("pom", "jar") if name in LIBRARIES else ("pom",):
            path = coordinate(name, extension)
            if path not in omit:
                install(repository, path, str(path).encode(), origin)


class ComputerSdkTest(unittest.TestCase):
    def setUp(self):
        workspace = tempfile.TemporaryDirectory()
        self.addCleanup(workspace.cleanup)
        self.root = Path(workspace.name) / "work directory"
        self.project = self.root / "computer"
        self.project.mkdir(parents=True)
        self.sdk = self.root / "supplied"
        self.toolchain = self.root / "m2/toolchain"
        self.computer = self.root / "m2/computer"
        self.downloads = self.root / "downloads"
        self.downloads.mkdir()
        self.before = self.root / "before.txt"

    def build(self, local=False, signed=False, url=STAGING):
        # Record the seed before simulating any downloads. A fresh signed run
        # must have no SDK, even after Toolchain installed its own artifacts.
        script = r"""
source "$1"
RUN_DIR="$2"
RELEASE_VERSION="$3"
STAGING_REPOSITORY="$4"
SOURCE_PREVALIDATION="$5"
SDK_REPOSITORY="$6"
prepare_maven
mvn() {
    [[ $PWD == "$RUN_DIR/computer" ]]
    [[ $1 == clean && $2 == package ]]
    local dest="$RUN_DIR/m2/computer"
    [[ ${!#} == "-Dmaven.repo.local=$dest" ]]
    mkdir -p "$dest"
    (cd "$dest" && find . -type f | sort) > "$RUN_DIR/before.txt"
    cp -R "$RUN_DIR/downloads/." "$dest/"
}
build_computer "$RUN_DIR/computer"
"""
        return subprocess.run(["bash", "-c", script, "check", str(DIST / "validate-release.sh"),
                               str(self.root), VERSION, url, "0" if signed else "1",
                               str(self.sdk) if local else ""], capture_output=True, text=True)

    def assert_passed(self, result):
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("PASS: Computer source build", result.stdout)

    def assert_rejected(self, result, reason):
        self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn(reason, result.stdout + result.stderr)
        self.assertNotIn("PASS: Computer source build", result.stdout)

    def source_build(self, omit=(), origin=""):
        # prepare_maven supplies the Server SDK. Toolchain contributes the
        # locally installed Client, Loader and parent POM before Computer runs.
        toolchain = {coordinate(name, extension) for name in ("hugegraph-client", "hugegraph-loader")
                     for extension in ("pom", "jar")}
        toolchain.add(coordinate("hugegraph-toolchain", "pom"))
        dependencies(self.sdk, origin, set(omit) | toolchain)
        for path in toolchain.difference(omit):
            install(self.toolchain, path, b"installed by Toolchain", "")

    def test_same_source_seed_includes_client_loader_and_parents(self):
        self.source_build()
        install(self.toolchain, Path("org/other/lib.jar"), b"third party", "central")
        install(self.sdk, coordinate("hugegraph-rpc", version="1.7.0"), b"old", "")
        install(self.sdk, coordinate("hugegraph-api"), b"unused", "")
        self.assert_passed(self.build(local=True))
        files = set(self.before.read_text().splitlines())
        expected = {f"./{coordinate(name)}" for name in LIBRARIES}
        expected.update(f"./{coordinate(name, 'pom')}" for name in LIBRARIES + PARENTS)
        self.assertEqual(files, expected)
        for name in ("hugegraph-client", "hugegraph-loader"):
            self.assertEqual((self.computer / coordinate(name)).read_bytes(), b"installed by Toolchain")
            self.assertFalse((self.sdk / coordinate(name)).exists())
        self.assertEqual((self.computer / coordinate("hugegraph-rpc")).read_bytes(),
                         (self.sdk / coordinate("hugegraph-rpc")).read_bytes())

    def test_untracked_files_from_supplied_sdk_are_local(self):
        self.source_build(origin=None)
        self.assert_passed(self.build(local=True))

    def test_missing_rpc_stops_rehearsal_before_remote_fallback(self):
        missing = coordinate("hugegraph-rpc")
        self.source_build(omit=[missing])
        install(self.downloads, missing, b"remote", "selected-staging")
        self.assert_rejected(self.build(local=True), missing.name)
        self.assertFalse(self.before.exists())

    def test_loader_must_be_installed_before_computer_build(self):
        missing = coordinate("hugegraph-loader", "pom")
        self.source_build(omit=[missing])
        self.assert_rejected(self.build(local=True), missing.name)
        self.assertFalse(self.before.exists())

    def test_remote_sdk_must_not_be_copied_to_a_local_rehearsal(self):
        self.source_build(origin="staged-releases")
        self.assert_rejected(self.build(local=True), "hugegraph-common")
        self.assertFalse(self.before.exists())

    def test_local_rehearsal_detects_remote_replacement(self):
        self.source_build()
        path = coordinate("hugegraph-rpc")
        install(self.downloads, path, b"remote", "central")
        self.assert_rejected(self.build(local=True), path.name)

    def test_signed_build_starts_with_an_empty_repository(self):
        dependencies(self.toolchain, "")
        dependencies(self.downloads, "selected-staging")
        self.assert_passed(self.build(signed=True))
        self.assertEqual(self.before.read_text(), "")

    def test_signed_build_rejects_local_sdk_before_maven(self):
        self.source_build()
        self.assert_rejected(self.build(local=True, signed=True), "--sdk-repository")
        self.assertFalse(self.before.exists())

    def test_remote_prevalidation_checks_the_qualified_repository_id(self):
        url = STAGING.rstrip("/")
        origin = "selected-staging-" + hashlib.sha1(url.encode()).hexdigest()
        dependencies(self.downloads, origin)
        self.assert_passed(self.build(url=url))
        self.assertEqual(self.before.read_text(), "")

    def test_remote_prevalidation_rejects_another_staging_url(self):
        dependencies(self.downloads, "selected-staging-wrong-url")
        self.assert_rejected(self.build(), "selected staging")

    def test_signed_run_checks_loader_metadata_even_if_the_jar_is_correct(self):
        path = coordinate("hugegraph-loader", "pom")
        dependencies(self.downloads, "selected-staging", omit=[path])
        install(self.downloads, path, b"fallback", "staged-releases")
        self.assert_rejected(self.build(signed=True), path.name)

    def test_signed_run_rejects_a_client_from_central(self):
        path = coordinate("hugegraph-client")
        dependencies(self.downloads, "selected-staging", omit=[path])
        install(self.downloads, path, b"wrong", "central")
        self.assert_rejected(self.build(signed=True), path.name)

    def test_signed_run_rejects_missing_parent_pom(self):
        path = coordinate("hugegraph-pd", "pom")
        dependencies(self.downloads, "selected-staging", omit=[path])
        self.assert_rejected(self.build(signed=True), path.name)

    def test_signed_run_also_checks_transitive_dependencies(self):
        dependencies(self.downloads, "selected-staging")
        extra = coordinate("hugegraph-struct")
        install(self.downloads, extra, b"untracked", None)
        self.assert_rejected(self.build(signed=True), extra.name)

    def test_signed_run_rejects_mixed_versions(self):
        dependencies(self.downloads, "selected-staging")
        extra = coordinate("hugegraph-struct", version="1.7.0")
        install(self.downloads, extra, b"old", "selected-staging")
        self.assert_rejected(self.build(signed=True), extra.name)


if __name__ == "__main__":
    unittest.main()
