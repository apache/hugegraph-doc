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

import errno
import gzip
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import shlex
import socket
import subprocess
import tarfile
import tempfile
import textwrap
import unittest
import zipfile
from unittest.mock import patch

DIST = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("release_smoke", DIST / "release-smoke.py")
SMOKE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(SMOKE)


LICENSE = (DIST.parent / "LICENSE").read_bytes()
NOTICE = b"Apache HugeGraph\nCopyright 2022-2027 The Apache Software Foundation\n"


class ReleaseValidationTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.archive = self.root / "apache-hugegraph-1.8.0-src.tar.gz"

    def tearDown(self):
        self.temp.cleanup()

    def archive_with(self, name, link=False):
        with tarfile.open(self.archive, "w:gz") as archive:
            member = tarfile.TarInfo(name)
            if link:
                member.type = tarfile.SYMTYPE
                member.linkname = "/tmp/outside"
                archive.addfile(member)
            else:
                member.size = 4
                archive.addfile(member, io.BytesIO(b"test"))

    def shell(self, code):
        return subprocess.run(["bash", "-c", f"source {shlex.quote(str(DIST / 'validate-release.sh'))}; {code}"],
                              env=dict(os.environ, COPYFILE_DISABLE="0"), capture_output=True, text=True)

    def check_fixture_port(self, port):
        # Exercise production ports() with real sockets on a disposable TCP port,
        # substituting only its fixed production port numbers.
        real_socket = socket.socket
        class FixtureSocket(real_socket):
            def bind(self, address):
                return super().bind((address[0], port))
            def connect_ex(self, address):
                return super().connect_ex((address[0], port))
        with patch.object(SMOKE.socket, "socket", FixtureSocket):
            SMOKE.ports()

    def test_ports_reuses_time_wait_after_a_real_tcp_connection(self):
        listener = socket.socket()
        listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        listener.bind(("127.0.0.1", 0))
        listener.listen(1)
        port = listener.getsockname()[1]
        client = socket.socket()
        client.settimeout(2)
        client.connect(("127.0.0.1", port))
        accepted, _ = listener.accept()
        accepted.settimeout(2)
        accepted.shutdown(socket.SHUT_WR)
        self.assertEqual(client.recv(1), b"")
        client.close()
        self.assertEqual(accepted.recv(1), b"")
        accepted.close()
        listener.close()
        with socket.socket() as probe:
            self.assertNotEqual(probe.connect_ex(("127.0.0.1", port)), 0)
        with socket.socket() as old_probe:
            with self.assertRaises(OSError) as error:
                old_probe.bind(("127.0.0.1", port))
            self.assertEqual(error.exception.errno, errno.EADDRINUSE)
        self.check_fixture_port(port)

    def test_ports_rejects_loopback_and_wildcard_listeners_without_stopping_them(self):
        for host in ("127.0.0.1", "0.0.0.0"):
            with self.subTest(host=host), socket.socket() as listener:
                listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                listener.bind((host, 0))
                listener.listen(2)
                listener.settimeout(2)
                port = listener.getsockname()[1]
                with self.assertRaisesRegex(RuntimeError, "already listening"):
                    self.check_fixture_port(port)
                # The production availability check has not closed/killed the listener.
                with socket.socket() as client:
                    client.connect(("127.0.0.1", port))
                first, _ = listener.accept()
                first.close()
                second, _ = listener.accept()
                second.close()

    def test_frontend_notices_match_source_and_report_unresolved_records(self):
        source = self.root / "source"
        binary = self.root / "toolchain"
        report = self.root / "report.txt"
        lock = source / "hugegraph-hubble/hubble-fe/pnpm-lock.yaml"
        lock.parent.mkdir(parents=True)
        lock.write_bytes(b"frozen lock")
        locations = [root / "licenses/fe-licenses" for root in
                     (source / "hugegraph-dist/release-docs", binary, binary / "apache-hugegraph-hubble-1.8.0")]
        grant = b"license grant\r\n"
        digest = hashlib.sha256(grant).hexdigest()
        item = {"name": "example", "version": "2.0.0", "status": "text-preserved", "declaredLicense": "MIT",
                "texts": [{"source": "LICENSE", "origin": "installed package", "sha256": digest, "bytes": len(grant)}]}
        bundle = (f"\n{'=' * 72}\nexample@2.0.0\nDeclared package license: MIT\nSource: LICENSE\n"
                  f"Origin: installed package\nSHA-256: {digest}\n{'-' * 72}\n").encode() + grant + b"\n"
        inventory = {"schema": 1, "packageCount": 1, "packages": [item],
                     "lockfileSha256": hashlib.sha256(lock.read_bytes()).hexdigest()}

        def write_all():
            for target in locations:
                target.mkdir(parents=True, exist_ok=True)
                (target / "inventory.json").write_text(json.dumps(inventory))
                (target / "THIRD-PARTY.txt").write_bytes(bundle)

        def check(extra=None):
            dependencies = {"example": {"version": "2.0.0"}, **(extra or {})}
            with patch.object(SMOKE.subprocess, "check_output", return_value=json.dumps([{"dependencies": dependencies}])):
                SMOKE.frontend_licenses(source, binary, "1.8.0", report)

        write_all()
        check()
        with self.assertRaisesRegex(RuntimeError, "Missing Hubble inventory entries"):
            check({"other": {"version": "1.0.0"}})
        for location in locations:
            (location / "THIRD-PARTY.txt").write_bytes(bundle.replace(grant, b"X" * len(grant)))
        with self.assertRaisesRegex(RuntimeError, "Incorrect Hubble license text"):
            check()
        self.assertIn("example@2.0.0", report.read_text())
        inventory["packages"] = [{**item, "texts": [{}]}]
        write_all()
        with self.assertRaisesRegex(RuntimeError, "Missing Hubble license metadata"):
            check()
        inventory["packages"] = [item]
        write_all()
        for location in locations[1:]:
            for name in ("THIRD-PARTY.txt", "inventory.json"):
                path = location / name
                path.write_text("different")
                with self.assertRaisesRegex(RuntimeError, "differ from source"):
                    check()
                path.unlink()
                with self.assertRaises(FileNotFoundError):
                    check()
                write_all()
        for change in ({"texts": []}, {"discrepancy": "ISC vs MIT"}, {"status": "upstream-license-text-required"}):
            inventory["packages"] = [{**item, **change}]
            write_all()
            with self.assertRaisesRegex(RuntimeError, "Unresolved Hubble"):
                check()
            self.assertIn("example@2.0.0", report.read_text())
        absent = {**item, "status": "upstream-license-text-required", "texts": []}
        for license_id in ("MIT", "ISC"):
            inventory["packages"] = [{**absent, "declaredLicense": license_id}]
            write_all()
            check()
            self.assertIn(f"example@2.0.0 ({license_id})", report.read_text())
            with self.assertRaisesRegex(RuntimeError, "Missing Hubble inventory entries"):
                check({"other": {"version": "1.0.0"}})
        for change in ({"declaredLicense": None}, {"declaredLicense": "GPL-3.0"},
                       {"discrepancy": "ISC vs MIT"}, {"texts": None}):
            inventory["packages"] = [{**absent, **change}]
            write_all()
            with self.assertRaisesRegex(RuntimeError, "Unresolved Hubble"):
                check()
        inventory["packages"] = [item]
        write_all()
        report.unlink()
        check()
        self.assertFalse(report.exists())
        lock.write_text("different lock")
        with self.assertRaisesRegex(RuntimeError, "pnpm-lock"):
            check()

    def test_binary_license_checks_actual_pom_and_retains_manual_review(self):
        library = self.root / "distribution/lib/component.jar"
        library.parent.mkdir(parents=True)
        report = self.root / "license-review.txt"
        def pom(licenses):
            return ('<project xmlns="http://maven.apache.org/POM/4.0.0"><licenses>' +
                    ''.join(f'<license><name>{name}</name></license>' for name in licenses) + '</licenses></project>')
        with zipfile.ZipFile(library, "w") as archive:
            archive.writestr("META-INF/maven/example/component/pom.xml", pom(["GPLv2"]))
        with self.assertRaisesRegex(RuntimeError, "Category-X-only declaration"):
            SMOKE.binary_licenses(self.root / "distribution", report)
        # A separate Apache POM in the same shaded JAR cannot hide a GPL-only component.
        with zipfile.ZipFile(library, "a") as archive:
            archive.writestr("META-INF/maven/example/another/pom.xml", pom(["Apache License 2.0"]))
        with self.assertRaisesRegex(RuntimeError, "Category-X-only declaration"):
            SMOKE.binary_licenses(self.root / "distribution", report)
        with zipfile.ZipFile(library, "w") as archive:
            conflict = pom(["GPLv2"]).replace("</name>", "</name><comments>Not Apache licensed</comments>")
            archive.writestr("META-INF/maven/example/component/pom.xml", conflict)
        with self.assertRaisesRegex(RuntimeError, "Category-X-only declaration"):
            SMOKE.binary_licenses(self.root / "distribution", report)
        for denial in ("Without any exceptions", "Does not grant a Classpath exception"):
            with zipfile.ZipFile(library, "w") as archive:
                xml = pom(["GPL-2.0"]).replace("</license>", f"<comments>{denial}</comments></license>")
                archive.writestr("META-INF/maven/example/component/pom.xml", xml)
            with self.assertRaisesRegex(RuntimeError, "Category-X-only declaration"):
                SMOKE.binary_licenses(self.root / "distribution", report)
        for extra in ("<comments>With the Classpath Exception</comments>",
                      "<comments>With the Classpath Exception. Distributed without warranty.</comments>",
                      "<url>https://example.org/classpath</url>"):
            with zipfile.ZipFile(library, "w") as archive:
                xml = pom(["GPL-2.0"]).replace("</license>", extra + "</license>")
                archive.writestr("META-INF/maven/example/component/pom.xml", xml)
            SMOKE.binary_licenses(self.root / "distribution", report)
            self.assertIn("review license selection", report.read_text())
        with zipfile.ZipFile(library, "w") as archive:
            xml = pom([""]).replace("<name></name>", "<url>https://example.org/AGPL-3.0</url>")
            archive.writestr("META-INF/maven/example/component/pom.xml", xml)
        with self.assertRaisesRegex(RuntimeError, "Category-X-only declaration"):
            SMOKE.binary_licenses(self.root / "distribution", report)
        for declarations in (["GPL-2.0", "LGPL-2.1"], ["GPL version 2 or later"], ["BSD-4-Clause"]):
            with zipfile.ZipFile(library, "w") as archive:
                archive.writestr("META-INF/maven/example/component/pom.xml", pom(declarations))
            with self.assertRaisesRegex(RuntimeError, "Category-X-only declaration"):
                SMOKE.binary_licenses(self.root / "distribution", report)
        for declarations in (["Apache License 2.0", "LGPL-2.1"], ["GPL OR Apache License 2.0"],
                             ["GPL-2.0 WITH ClasspathException-2.0"], []):
            with zipfile.ZipFile(library, "w") as archive:
                archive.writestr("META-INF/maven/example/component/pom.xml", pom(declarations))
            SMOKE.binary_licenses(self.root / "distribution", report)
            self.assertIn("MANUAL LICENSING REVIEW", report.read_text())
            self.assertIn("component.jar!", report.read_text())

    def test_runtime_properties_replace_duplicate_active_keys_preserving_other_lines(self):
        config = self.root / "hugegraph-hubble.properties"
        config.write_text("# Keep the standalone documentation\n#pd.enabled=true\npd.enabled=false\n"
                          "pd.enabled = true\nserver.direct_url=http://127.0.0.1:8080\n"
                          "server.direct_url: http://old-server\nserver.port=8088\n")
        assignments = ("pd.enabled=false", "server.direct_url=http://127.0.0.1:8080")
        SMOKE.properties(str(config), *assignments)
        expected = ("# Keep the standalone documentation\n#pd.enabled=true\nserver.port=8088\n"
                    "pd.enabled=false\nserver.direct_url=http://127.0.0.1:8080\n")
        self.assertEqual(config.read_text(), expected)
        SMOKE.properties(str(config), *assignments)
        self.assertEqual(config.read_text(), expected)

    def test_server_response_with_real_gzip_payload_is_decoded(self):
        expected = {"status": {"code": 200}, "result": {"data": [0]}}
        response = io.BytesIO(gzip.compress(json.dumps(expected).encode()))
        response.headers = {"Content-Encoding": "gzip"}
        with patch.object(SMOKE.OPENER, "open", return_value=response):
            self.assertEqual(SMOKE.request("http://127.0.0.1:8080/gremlin", {"gremlin": "g.V().count()"}), expected)

    def test_prometheus_text_from_affected_and_fixed_servers(self):
        # apache/hugegraph#3344 fixed metric names; #3348 fixed repeated families and unquoted labels.
        family = "# TYPE org_apache_hugegraph_backend_cache_Cache_edge_DEFAULT_hugegraph_capacity gauge\n" \
                 "org_apache_hugegraph_backend_cache_Cache_edge_DEFAULT_hugegraph_capacity 1000000\n"
        affected = (family + family + "hugegraph-api.requests 3\n"
                    "metrics_gauges_GET{name=FAILED_REQUEST,} 0\n")
        fixed = ("# HELP hugegraph_info\n" + family + 'hugegraph_info{version="0.73.0.0",} 1.0\n'
                 'metrics_gauges_GET{name="FAILED_REQUEST",} 0\n')
        self.assertEqual(len(SMOKE.prometheus_problems(affected)), 3)
        self.assertEqual(SMOKE.prometheus_problems(fixed), [])

    def test_metrics_waits_for_the_first_report_and_needs_a_labelled_sample(self):
        pages = {"/metrics/gauges": [{}, {"gauge": 1}], "/metrics": "# TYPE a gauge\na 1\n",
                 "/metrics/statistics": "metrics_gauges_GET{name=\"TOTAL_REQUEST\",} 1\n"}
        def fake(url, body=None, hubble=False, raw=False):
            page = pages.get(url[len(SMOKE.SERVER):], {})
            return page.pop(0) if isinstance(page, list) else page
        with patch.object(SMOKE, "request", side_effect=fake), patch.object(SMOKE.time, "sleep") as pause:
            SMOKE.metrics()
            self.assertEqual(pause.call_count, 1)
            pages["/metrics/gauges"] = [{"gauge": 1}]
            pages["/metrics/statistics"] = 'hugegraph_info{version="0.73.0.0",} 1.0\n'
            self.assertRaisesRegex(RuntimeError, "No request sample", SMOKE.metrics)

    def test_extract_expected_root(self):
        self.archive_with("./apache-hugegraph-1.8.0-src/LICENSE")
        SMOKE.extract(str(self.archive), str(self.root / "extracted"))
        self.assertEqual((self.root / "extracted/apache-hugegraph-1.8.0-src/LICENSE").read_text(), "test")

    def test_reject_unsafe_or_wrong_root(self):
        for name in ("../outside", "/outside", "wrong-root/LICENSE", "apache-hugegraph-1.8.0-src/../outside"):
            with self.subTest(name=name):
                self.archive_with(name)
                with self.assertRaises(RuntimeError):
                    SMOKE.extract(str(self.archive), str(self.root / "extracted"))
        self.archive_with("apache-hugegraph-1.8.0-src/link", link=True)
        with self.assertRaises(RuntimeError):
            SMOKE.extract(str(self.archive), str(self.root / "extracted"))

    def test_legacy_package_path_vs_third_party_version(self):
        root = "apache-hugegraph-1.8.0-src/"
        self.archive_with(root + "lib/htrace-core4-4.2.0-incubating.jar")
        SMOKE.extract(str(self.archive), str(self.root / "allowed"))
        self.archive_with(root + "apache-hugegraph-Incubating-1.8.0/lib/service.jar")
        with self.assertRaisesRegex(RuntimeError, "Legacy HugeGraph"):
            SMOKE.extract(str(self.archive), str(self.root / "rejected"))

    def test_binary_archive_rejects_nested_macos_metadata(self):
        self.archive = self.root / "apache-hugegraph-1.8.0.tar.gz"
        for name in ("apache-hugegraph-1.8.0/lib/._hugegraph-core.jar",
                     "apache-hugegraph-1.8.0/__MACOSX/lib/metadata"):
            with self.subTest(name=name):
                self.archive_with(name)
                with self.assertRaisesRegex(RuntimeError, "macOS metadata is not allowed"):
                    SMOKE.extract(str(self.archive), str(self.root / "extracted"))

    def test_checksum_formats_and_mismatch(self):
        self.archive.write_bytes(b"release")
        digest = hashlib.sha512(b"release").hexdigest()
        checksum = Path(str(self.archive) + ".sha512")
        for text in (digest, f"{digest}  {self.archive.name}", f"{digest} *./{self.archive.name}",
                     f"SHA512 ({self.archive.name}) = {digest}"):
            checksum.write_text(text)
            SMOKE.checksum(str(self.archive))
        for other in ("other-" + self.archive.name, self.archive.name + ".bak"):
            checksum.write_text(f"{digest}  {other}")
            with self.assertRaises(RuntimeError):
                SMOKE.checksum(str(self.archive))
        checksum.write_text("0" * 128)
        with self.assertRaises(RuntimeError):
            SMOKE.checksum(str(self.archive))
        checksum.write_text(f"{digest}  another.tar.gz")
        with self.assertRaises(RuntimeError):
            SMOKE.checksum(str(self.archive))

    def write_jar(self, path, artifact, version="1.8.0", duplicate=False):
        path.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(path, "w") as archive:
            name = f"META-INF/maven/org.apache.hugegraph/{artifact}/pom.properties"
            data = f"artifactId={artifact}\ngroupId=org.apache.hugegraph\nversion={version}\n"
            archive.writestr(name, data)
            if duplicate:
                archive.writestr(name, data)

    def version_fixture(self):
        server = self.root / "server"
        toolchain = self.root / "toolchain"
        for artifact in ("hugegraph-core", "hugegraph-api", "hugegraph-dist"):
            self.write_jar(server / "lib" / f"{artifact}-1.8.0.jar", artifact)
        for module, artifact in (("loader", "hugegraph-loader"), ("tools", "hugegraph-tools"), ("hubble", "hubble-be")):
            library = toolchain / f"apache-hugegraph-{module}-1.8.0/lib"
            self.write_jar(library / f"{artifact}-1.8.0.jar", artifact)
            self.write_jar(library / "hugegraph-client-1.8.0.jar", "hugegraph-client")
        return server, toolchain

    def test_embedded_versions_reject_renamed_missing_and_duplicate_artifacts(self):
        server, toolchain = self.version_fixture()
        SMOKE.embedded_versions("1.8.0", server, toolchain)
        client = toolchain / "apache-hugegraph-loader-1.8.0/lib/hugegraph-client-1.8.0.jar"
        self.write_jar(client, "hugegraph-client", "1.7.0")
        with self.assertRaisesRegex(RuntimeError, "Wrong embedded Maven coordinates"):
            SMOKE.embedded_versions("1.8.0", server, toolchain)
        self.write_jar(client, "hugegraph-client", duplicate=True)
        with self.assertRaisesRegex(RuntimeError, "duplicate Maven metadata"):
            SMOKE.embedded_versions("1.8.0", server, toolchain)
        client.unlink()
        with self.assertRaisesRegex(RuntimeError, "Missing self artifacts"):
            SMOKE.embedded_versions("1.8.0", server, toolchain)
        self.write_jar(client.with_name("hugegraph-client-1.7.0.jar"), "hugegraph-client", "1.7.0")
        with self.assertRaisesRegex(RuntimeError, "Mixed embedded version"):
            SMOKE.embedded_versions("1.8.0", server, toolchain)

    def test_extra_renamed_old_jar_rejected_with_correct_self_jars_present(self):
        server, toolchain = self.version_fixture()
        extra = toolchain / "apache-hugegraph-loader-1.8.0/lib/legacy.jar"
        self.write_jar(extra, "hugegraph-client", "1.7.0")
        with self.assertRaisesRegex(RuntimeError, "Mixed embedded version"):
            SMOKE.embedded_versions("1.8.0", server, toolchain)

    def test_shaded_same_version_coordinates_are_allowed(self):
        server, toolchain = self.version_fixture()
        library = server / "lib/hugegraph-core-1.8.0.jar"
        with zipfile.ZipFile(library, "a") as archive:
            archive.writestr("META-INF/maven/org.apache.hugegraph/hugegraph-common/pom.properties",
                             "groupId=org.apache.hugegraph\nartifactId=hugegraph-common\nversion=1.8.0\n")
        SMOKE.embedded_versions("1.8.0", server, toolchain)

    def test_native_loader_shaded_name_and_dependencies_are_allowed(self):
        server, toolchain = self.version_fixture()
        library = toolchain / "apache-hugegraph-loader-1.8.0/lib/apache-hugegraph-loader-1.8.0-shaded.jar"
        self.write_jar(library, "hugegraph-loader")
        with zipfile.ZipFile(library, "a") as archive:
            archive.writestr("META-INF/maven/org.apache.hugegraph/hugegraph-client/pom.properties",
                             "groupId=org.apache.hugegraph\nartifactId=hugegraph-client\nversion=1.8.0\n")
        SMOKE.embedded_versions("1.8.0", server, toolchain)

    def test_client_classpath_excludes_loader_fat_jar_and_keeps_sdk_dependencies(self):
        library = self.root / "lib"
        library.mkdir()
        names = ("hugegraph-client-1.8.0.jar", "hugegraph-common-1.8.0.jar",
                 "hugegraph-loader-1.8.0.jar", "flink-shaded-guava-31.1-jre-17.0.jar")
        for name in (*names, "apache-hugegraph-loader-1.8.0-shaded.jar"):
            (library / name).touch()
        result = self.shell(f"client_classpath {shlex.quote(str(self.root))}")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(result.stdout.strip().split(":"), sorted(str(library / name) for name in names))

    def test_validator_exports_copyfile_disable_to_child_processes(self):
        result = self.shell("python3 -c 'import os; print(os.environ[\"COPYFILE_DISABLE\"])'")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout.strip(), "1")

    def test_selected_signer_rejects_another_valid_signature(self):
        keyring = self.root / "gnupg"
        keyring.mkdir(mode=0o700)
        for identity in ("Release Test Alice <alice@example.invalid>", "Release Test Bob <bob@example.invalid>"):
            subprocess.run(["gpg", "--homedir", str(keyring), "--batch", "--pinentry-mode", "loopback",
                            "--passphrase", "", "--quick-generate-key", identity, "ed25519", "sign", "0"],
                           check=True, capture_output=True)
        self.archive.write_bytes(b"release")
        Path(str(self.archive) + ".sha512").write_text(hashlib.sha512(b"release").hexdigest())
        subprocess.run(["gpg", "--homedir", str(keyring), "--batch", "--local-user", "bob@example.invalid",
                        "--armor", "--detach-sign", str(self.archive)], check=True, capture_output=True)
        code = (f"RUN_DIR={shlex.quote(str(self.root))}; GPG_USER=alice@example.invalid; "
                f"select_signer; PACKAGES=({shlex.quote(str(self.archive))}); verify_integrity")
        result = self.shell(code)
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        # A selector resembling a GPG option must not export the entire project keyring.
        result = self.shell(code.replace("alice@example.invalid", "--armor")
                            .replace("select_signer;", f"rm -rf {shlex.quote(str(self.root / 'signer'))}; select_signer;"))
        self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("Selected release signer not found: --armor", result.stdout)
        ambiguous = code.replace("alice@example.invalid", "example.invalid").replace(
            "select_signer;", f"rm -r {shlex.quote(str(self.root / 'signer'))}; select_signer;")
        result = self.shell(ambiguous)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Ambiguous signer", result.stdout)
        # Use Bob's actual disposable public key; Alice's valid but unrelated key cannot authorize it.
        bob_code = code.replace("alice@example.invalid", "bob@example.invalid").replace(
            "select_signer;", f"rm -rf {shlex.quote(str(self.root / 'signer'))}; select_signer;")
        result = self.shell(bob_code)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        listing = subprocess.run(["gpg", "--homedir", str(keyring), "--batch", "--with-colons",
                                  "--fingerprint", "--", "bob@example.invalid"], check=True, capture_output=True, text=True)
        fingerprint = next(line.split(":")[9] for line in listing.stdout.splitlines() if line.startswith("fpr:"))
        certificate = (keyring / "openpgp-revocs.d" / f"{fingerprint}.rev").read_text()
        certificate = certificate.replace(":-----BEGIN PGP PUBLIC KEY BLOCK-----", "-----BEGIN PGP PUBLIC KEY BLOCK-----")
        subprocess.run(["gpg", "--homedir", str(keyring), "--batch", "--import"], input=certificate,
                       text=True, check=True, capture_output=True)
        result = self.shell(bob_code.replace("GPG_USER=bob@example.invalid", f"GPG_USER={fingerprint}"))
        self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("Expired or revoked release signature", result.stdout)
        status = self.root / "logs/signatures" / f"{self.archive.name}.status"
        self.assertIn("[GNUPG:] REVKEYSIG ", status.read_text())
        subprocess.run(["gpgconf", "--homedir", str(keyring), "--kill", "gpg-agent"], capture_output=True)

    def test_machine_signature_status_rejects_expiry_even_with_validsig(self):
        status = self.root / "signature.status"
        for token in ("EXPKEYSIG", "EXPSIG"):
            status.write_text(f"[GNUPG:] {token} KEY User\n[GNUPG:] VALIDSIG FINGERPRINT details\n")
            result = self.shell(f"check_signature_status {shlex.quote(str(status))}")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Expired or revoked release signature", result.stdout)
        status.write_text("[GNUPG:] GOODSIG KEY User\n")
        result = self.shell(f"check_signature_status {shlex.quote(str(status))}")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Missing VALIDSIG", result.stdout)

    def test_posix_license_boundaries_reject_gpl_and_lgpl_in_notice(self):
        (self.root / "LICENSE").write_text("Apache License, Version 2.0")
        for license in ("GPL", "LGPL", "AGPL-3.0", "GPLv2", "LGPLv3", "GNU General Public License"):
            (self.root / "NOTICE").write_text(f"Bundled component: {license} 2.1\n")
            result = self.shell(f"cd {shlex.quote(str(self.root))}; check_license_categories fixture LICENSE NOTICE")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("prohibited ASF Category X", result.stdout)

    def test_server_launcher_supplies_stdin_and_disables_monitor(self):
        service = self.root / "server"
        (service / "bin").mkdir(parents=True)
        commands = {
            "init-store.sh": f"read password\nprintf '%s' \"$password\" > {shlex.quote(str(self.root / 'init-stdin'))}\n",
            "start-hugegraph.sh": f"printf '%s' \"$*\" > {shlex.quote(str(self.root / 'start-args'))}\n",
            "stop-hugegraph.sh": f"printf '%s' \"$*\" > {shlex.quote(str(self.root / 'stop-args'))}\n",
        }
        for name, body in commands.items():
            command = service / "bin" / name
            command.write_text("#!/bin/sh\n" + body)
            command.chmod(0o755)
        (self.root / "release-smoke.py").write_text("# Test helper: disposable fixture port is closed\n")
        result = self.shell(f"RUN_DIR={shlex.quote(str(self.root))}; SCRIPT_DIR={shlex.quote(str(self.root))}; "
                            f"start_server {shlex.quote(str(service))}; stop_services")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual((self.root / "init-stdin").read_text(), "release-smoke")
        self.assertEqual((self.root / "start-args").read_text(), "-m false")
        self.assertEqual((self.root / "stop-args").read_text(), "-m false")

    def test_failed_store_init_does_not_claim_a_started_server(self):
        service = self.root / "server"
        (service / "bin").mkdir(parents=True)
        init = service / "bin/init-store.sh"
        init.write_text("#!/bin/sh\nexit 11\n")
        init.chmod(0o755)
        stop = service / "bin/stop-hugegraph.sh"
        marker = self.root / "unexpected-stop"
        stop.write_text(f"#!/bin/sh\ntouch {shlex.quote(str(marker))}\n")
        stop.chmod(0o755)
        result = self.shell(f"RUN_DIR={shlex.quote(str(self.root))}; start_server {shlex.quote(str(service))}")
        self.assertEqual(result.returncode, 11)
        self.assertFalse(marker.exists())

    def test_failed_start_and_incomplete_stop_keep_cleanup_ownership(self):
        service = self.root / "service"
        (service / "bin").mkdir(parents=True)
        marker = self.root / "stop-count"
        stop = service / "bin/stop-hubble.sh"
        stop.write_text(f"#!/bin/sh\necho stopped >> {shlex.quote(str(marker))}\n")
        stop.chmod(0o755)
        start = service / "bin/start-hubble.sh"
        start.write_text("#!/bin/sh\nexit 19\n")
        start.chmod(0o755)
        check_marker = self.root / "port-checks"
        (self.root / "release-smoke.py").write_text(
            f"from pathlib import Path\nPath({str(check_marker)!r}).write_text('checked')\n")
        code = (f"RUN_DIR={shlex.quote(str(self.root))}; HUBBLE_DIR={shlex.quote(str(service))}; "
                f"SCRIPT_DIR={shlex.quote(str(self.root))}; (cd \"$HUBBLE_DIR\" && bin/start-hubble.sh)")
        result = self.shell(code)
        self.assertEqual(result.returncode, 19)
        self.assertEqual(marker.read_text().splitlines(), ["stopped"])
        self.assertEqual(check_marker.read_text(), "checked")
        # Simulate the business-level stopped check finding the port still open.
        (self.root / "release-smoke.py").write_text("import sys\nsys.exit(17)\n")
        result = self.shell(f"RUN_DIR={shlex.quote(str(self.root))}; HUBBLE_DIR={shlex.quote(str(service))}; "
                            f"SCRIPT_DIR={shlex.quote(str(self.root))}; stop_services")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(marker.read_text().splitlines(), ["stopped", "stopped", "stopped"])

    def test_exit_cleanup_reports_open_port_and_preserves_original_failure(self):
        marker = self.root / "stops"
        checks = self.root / "checks"
        for module, script in (("hubble", "stop-hubble.sh"), ("server", "stop-hugegraph.sh")):
            directory = self.root / module / "bin"
            directory.mkdir(parents=True)
            command = directory / script
            command.write_text(f"#!/bin/sh\necho {module} >> {shlex.quote(str(marker))}\n")
            command.chmod(0o755)
        (self.root / "release-smoke.py").write_text(
            "import sys\nfrom pathlib import Path\n"
            f"with Path({str(checks)!r}).open('a') as output: output.write(sys.argv[-1] + '\\n')\n"
            "sys.exit(17 if sys.argv[-1] == '8088' else 0)\n")
        code = (f"RUN_DIR={shlex.quote(str(self.root))}; SCRIPT_DIR={shlex.quote(str(self.root))}; "
                f"HUBBLE_DIR={shlex.quote(str(self.root / 'hubble'))}; "
                f"SERVER_DIR={shlex.quote(str(self.root / 'server'))}; exit 7")
        result = self.shell(code)
        self.assertEqual(result.returncode, 7, result.stdout + result.stderr)
        self.assertEqual(marker.read_text().splitlines(), ["hubble", "server"])
        self.assertEqual(checks.read_text().splitlines(), ["8088", "8080"])
        self.assertIn("Service shutdown checks failed during cleanup", result.stdout)
        self.assertIn("VALIDATION FAILED", result.stdout)
        self.assertNotIn("VALIDATION PASSED", result.stdout)

    def test_prepare_failure_survives_ci_tee_pipeline(self):
        # Exercise the real preparation script with a failing Git transport and
        # the same explicit Bash pipefail behavior as the Actions step.
        bin_dir = self.root / "bin"
        bin_dir.mkdir()
        java = bin_dir / "java"
        java.write_text('#!/bin/sh\necho \'openjdk version "17.0.1"\'\n')
        java.chmod(0o755)
        git = bin_dir / "git"
        git.write_text("#!/bin/sh\nif [ \"$1\" = init ]; then mkdir -p \"$3\"; exit 0; fi\n"
                       "if [ \"$3\" = fetch ]; then echo \"COPYFILE_DISABLE=$COPYFILE_DISABLE\"; echo 'transport failed' >&2; exit 23; fi\nexit 0\n")
        git.chmod(0o755)
        environment = dict(os.environ, PATH=str(bin_dir) + os.pathsep + os.environ["PATH"], COPYFILE_DISABLE="0")
        command = (f"bash {shlex.quote(str(DIST / 'prepare-release.sh'))} 1.8.0 "
                   f"{'a' * 40} {'b' * 40} {shlex.quote(str(self.root / 'output'))} "
                   f"2>&1 | tee {shlex.quote(str(self.root / 'build.log'))}")
        result = subprocess.run(["bash", "--noprofile", "--norc", "-e", "-o", "pipefail", "-c", command],
                                env=environment, capture_output=True, text=True)
        self.assertEqual(result.returncode, 23, result.stdout + result.stderr)
        self.assertIn("transport failed", (self.root / "build.log").read_text())
        self.assertIn("COPYFILE_DISABLE=1", (self.root / "build.log").read_text())

    def test_cleanup_preserves_startup_failure(self):
        result = self.shell(f"RUN_DIR={shlex.quote(str(self.root))}; exit 7")
        self.assertEqual(result.returncode, 7, result.stdout + result.stderr)
        self.assertIn("VALIDATION FAILED", result.stdout)
        self.assertNotIn("VALIDATION PASSED", result.stdout)

    def test_required_signature_and_invalid_gpg_fail(self):
        self.archive.write_bytes(b"release")
        Path(str(self.archive) + ".sha512").write_text(hashlib.sha512(b"release").hexdigest())
        code = f"RUN_DIR={shlex.quote(str(self.root))}; PACKAGES=({shlex.quote(str(self.archive))}); verify_integrity"
        result = self.shell(code)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Missing signature", result.stdout)
        (self.root / "gnupg").mkdir(mode=0o700)
        Path(str(self.archive) + ".asc").write_text("invalid signature")
        result = self.shell(code)
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn("RELEASE VALIDATION PASSED", result.stdout)

    def test_image_resource_does_not_waive_compiled_binary(self):
        resource = self.root / "docs/images"
        resource.mkdir(parents=True)
        (self.root / "LICENSE").write_text("Apache License, Version 2.0")
        (resource / "diagram.png").write_bytes(bytes.fromhex("89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c489"))
        result = self.shell(f"cd {shlex.quote(str(self.root))}; check_binary_files fixture")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("Review provenance/licensing", result.stdout)
        self.assertTrue(SMOKE.documented_file("bundles ./src/Foo.java.", Path("src/Foo.java")))
        self.assertFalse(SMOKE.documented_file("lib/sub.jar", Path("other/sub.jar")))
        (resource / "compiled.jar").write_bytes(b"PK\x00\x01\x00")
        result = self.shell(f"cd {shlex.quote(str(self.root))}; check_binary_files fixture")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Undocumented binary file: ./docs/images/compiled.jar", result.stdout)

    def test_google_proto_glob_checks_root_and_nested_headers(self):
        licenses = self.root / "LICENSE"
        pattern = "vermeer/tools/protoc/*/include/google/protobuf/**/*.proto"
        includes = self.root / "vermeer/tools/protoc/linux64/include/google/protobuf"
        (includes / "compiler").mkdir(parents=True)
        files = [includes / "any.proto", includes / "compiler/plugin.proto"]
        notice = """// Copyright 2008 Google Inc.
// Redistribution and use in source and binary forms
// Redistributions of source code must retain
// Redistributions in binary form must reproduce
// Neither the name of Google Inc.
// THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS
// OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.
"""
        for path in files:
            path.write_text(notice)
        licenses.write_text("  " + pattern + "\n")
        SMOKE.source_headers(self.root)
        for path in files:
            path.write_text("// Licensed to the Apache Software Foundation licenses/LICENSE-2.0\n" + notice)
            with self.assertRaisesRegex(RuntimeError, "unexpected ASF header"):
                SMOKE.source_headers(self.root)
            path.write_text(notice.replace("Neither the name of Google Inc.", ""))
            with self.assertRaisesRegex(RuntimeError, "missing Google Protobuf BSD"):
                SMOKE.source_headers(self.root)
            path.write_text(notice)
        outside = self.root / "any.proto"
        outside.write_text(notice)
        with self.assertRaisesRegex(RuntimeError, "any.proto: missing ASF"):
            SMOKE.source_headers(self.root)
        outside.unlink()
        licenses.write_text("**/*.proto")
        with self.assertRaisesRegex(RuntimeError, "missing third-party attribution"):
            SMOKE.source_headers(self.root)
        licenses.write_text("\n".join(str(p.relative_to(self.root)) for p in files))
        SMOKE.source_headers(self.root)

    def test_ai_source_accepts_empty_inline_typing_markers(self):
        for location in ("hugegraph-llm-sdk/src/hugegraph_llm_sdk",
                         "hugegraph-mcp/hugegraph_mcp",
                         "hugegraph-python-client/src/pyhugegraph"):
            module = self.root / location
            module.mkdir(parents=True)
            (module / "__init__.py").write_text("# Python package\n")
            (module / "py.typed").touch()
        package = "apache-hugegraph-ai-1.8.0-src.tar.gz"
        checks = f"check_empty_files_and_dirs {package} && check_binary_files {package}"
        result = self.shell(f"cd {shlex.quote(str(self.root))}; RELEASE_VERSION=1.8.0; {checks}")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_typing_marker_requires_expected_source_package_path_and_empty_file(self):
        module = self.root / "hugegraph-mcp/hugegraph_mcp"
        module.mkdir(parents=True)
        marker = module / "py.typed"
        marker.touch()
        setup = f"cd {shlex.quote(str(self.root))}; RELEASE_VERSION=1.8.0; "
        ai = "apache-hugegraph-ai-1.8.0-src.tar.gz"

        def reject(check, package=ai, filename="py.typed"):
            result = self.shell(f"{setup}{check} {package}")
            self.assertNotEqual(result.returncode, 0, result.stdout)
            self.assertIn(filename, result.stdout + result.stderr)

        reject("check_empty_files_and_dirs")  # Missing Python package.
        (module / "__init__.py").write_text("# Python package\n")
        reject("check_empty_files_and_dirs", "apache-hugegraph-computer-1.8.0-src.tar.gz")
        marker.write_bytes(b"\x00\x01\x02\x03")
        reject("check_binary_files")
        marker.write_bytes(b"")
        (self.root / "py.typed").touch()
        reject("check_empty_files_and_dirs", filename="./py.typed")
        (self.root / "py.typed").unlink()
        (module / "empty.txt").touch()
        reject("check_empty_files_and_dirs", filename="empty.txt")

    def test_missing_required_packages_fail(self):
        result = self.shell(f"RELEASE_VERSION=1.8.0; DIST_DIR={shlex.quote(str(self.root))}; require_packages")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Missing required package", result.stdout)

    def test_extra_same_version_archive_rejected(self):
        for name in ("apache-hugegraph-1.8.0-src", "apache-hugegraph-1.8.0",
                     "apache-hugegraph-toolchain-1.8.0-src", "apache-hugegraph-toolchain-1.8.0"):
            (self.root / f"{name}.tar.gz").write_bytes(b"package")
        code = (f"RELEASE_VERSION=1.8.0; DIST_DIR={shlex.quote(str(self.root))}; "
                "SOURCE_PREVALIDATION=1; require_packages")
        self.assertEqual(self.shell(code).returncode, 0)
        for suffix in (".tar.gz", ".tgz", ".zip", ".tar.xz"):
            extra = self.root / ("apache-hugegraph-other-1.8.0" + suffix)
            extra.write_bytes(b"extra")
            result = self.shell(code)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Unexpected archive", result.stdout)
            extra.unlink()

    def test_optional_ai_computer_sources_are_selected_and_verified(self):
        names = ("apache-hugegraph-1.8.0-src", "apache-hugegraph-1.8.0",
                 "apache-hugegraph-toolchain-1.8.0-src", "apache-hugegraph-toolchain-1.8.0",
                 "apache-hugegraph-ai-1.8.0-src", "apache-hugegraph-computer-1.8.0-src")
        for name in names:
            archive = self.root / f"{name}.tar.gz"
            archive.write_bytes(b"fixture")
            Path(str(archive) + ".sha512").write_text(hashlib.sha512(b"fixture").hexdigest())
        code = (f"RELEASE_VERSION=1.8.0; DIST_DIR={shlex.quote(str(self.root))}; "
                'SOURCE_PREVALIDATION=1; require_packages; verify_integrity; '
                'printf "packages=%s\\n" "${#PACKAGES[@]}"')
        result = self.shell(code)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("packages=6", result.stdout)
        # Optional means optional presence, not optional integrity checks.
        Path(str(self.root / "apache-hugegraph-ai-1.8.0-src.tar.gz") + ".sha512").write_text("0" * 128)
        result = self.shell(code)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Invalid SHA512", result.stdout + result.stderr)

    def vermeer_fixture(self, arch="amd64"):
        source = self.root / arch
        source.mkdir()
        # ELF64 little-endian executable headers for layout checks only.
        elf = b"\x7fELF\x02\x01".ljust(16, b"\0") + b"\x02\x00"
        elf += (62 if arch == "amd64" else 183).to_bytes(2, "little")
        files = {
            "vermeer": elf.ljust(64, b"\0"),
            "supervisord": elf.ljust(64, b"\0"),
            "vermeer.sh": b"# License\n#!/bin/bash\nexit 0\n",
            "mem_supervisor.sh": b"exit 0\n",
            "apps/version/version.go": b'const Version = "1.8.0"\n',
            "config/afs_client.conf": b"excluded",
            "release-docs/LICENSE": LICENSE,
            "release-docs/NOTICE": NOTICE,
            "supervisord-license": b"MIT",
        }
        for name in ("default.ini", "master.ini", "worker.ini", "supervisor.conf"):
            files["config/" + name] = b"configuration"
        for name in ("bootstrap", "bootstrap4-glyphicons", "fontawesome", "glyphicons", "jquery"):
            files[f"release-docs/licenses/LICENSE-{name}.txt"] = b"license"
        for name, data in files.items():
            path = source / name
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_bytes(data)
        return source

    def stage(self, source, arch="amd64"):
        SMOKE.stage_vermeer(source, source / "supervisord", source / "supervisord-license", arch, self.root)
        return self.root / f"apache-hugegraph-vermeer-linux-{arch}-1.8.0.tar.gz"

    def eight_packages(self, vermeer_version="1.8.0"):
        binaries = [self.stage(self.vermeer_fixture(arch), arch) for arch in ("amd64", "arm64")]
        for component in ("", "-toolchain", "-ai", "-computer"):
            for suffix in (("-src", "") if component in ("", "-toolchain") else ("-src",)):
                name = f"apache-hugegraph{component}-1.8.0{suffix}"
                with tarfile.open(self.root / f"{name}.tar.gz", "w:gz") as archive:
                    files = {"LICENSE": LICENSE, "NOTICE": NOTICE,
                             "computer/pom.xml": b"<project><properties><revision>1.8.0</revision></properties></project>"}
                    if component == "-computer" and vermeer_version is not None:
                        header = b"// Licensed to the Apache Software Foundation\n// https://www.apache.org/licenses/LICENSE-2.0\n"
                        files["vermeer/go.mod"] = b"module vermeer\n"
                        files["vermeer/main.go"] = header + b"package main\nfunc main() {}\n"
                        files["vermeer/apps/version/version.go"] = (
                            header + f'package version\nconst Version = "{vermeer_version}"\n'.encode())
                    for item, data in files.items():
                        member = tarfile.TarInfo(f"{name}/{item}")
                        member.size = len(data)
                        archive.addfile(member, io.BytesIO(data))
        for path in self.root.glob("*.tar.gz"):
            Path(str(path) + ".sha512").write_text(hashlib.sha512(path.read_bytes()).hexdigest())
        return binaries

    def vermeer_command(self, command):
        return self.shell(f"RELEASE_VERSION=1.8.0; DIST_DIR={shlex.quote(str(self.root))}; "
                          'RUN_DIR="$DIST_DIR/run"; mkdir -p "$RUN_DIR"; WITH_VERMEER=1; ' + command)

    def test_vermeer_full_local_set_and_routing(self):
        binaries = self.eight_packages()
        result = self.vermeer_command("SOURCE_PREVALIDATION=1; require_packages; verify_integrity; "
                                      "validate_extra_packages")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("Packages selected: 8", result.stdout)
        self.assertIn("Version consistency check passed", result.stdout)
        self.assertIn("RC signatures/download NOT verified", result.stdout)
        for binary in binaries:
            self.assertIn("PASS: SHA512 " + binary.name, result.stdout)
            root = self.root / "run/binary/vermeer" / binary.name.removesuffix(".tar.gz")
            self.assertTrue((root / "vermeer.sh").read_bytes().startswith(b"#!/bin/bash\n# License"))
            self.assertFalse((root / "config/afs_client.conf").exists())
            self.assertEqual((root / "licenses/LICENSE-supervisord.txt").read_bytes(), b"MIT")
        self.assertTrue((self.root / "run/source/extra/apache-hugegraph-ai-1.8.0-src").is_dir())

    def test_vermeer_source_required_only_with_vermeer_binaries(self):
        binaries = self.eight_packages(vermeer_version=None)
        command = "SOURCE_PREVALIDATION=1; require_packages; verify_integrity; validate_extra_packages"
        result = self.vermeer_command(command)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Missing Vermeer source", result.stderr)
        for binary in binaries:
            binary.unlink()
        result = self.vermeer_command("WITH_VERMEER=0; " + command)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_vermeer_source_version_must_match_even_when_pom_matches(self):
        self.eight_packages(vermeer_version="1.7.0")
        result = self.vermeer_command("SOURCE_PREVALIDATION=1; require_packages; verify_integrity; "
                                      "validate_extra_packages")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Vermeer source version 1.7.0", result.stderr)

    def test_vermeer_requires_exact_set(self):
        binaries = self.eight_packages()
        for path in sorted(self.root.glob("*.tar.gz")):
            with self.subTest(missing=path.name):
                saved = path.rename(self.root / "saved")
                result = self.vermeer_command("WITH_AI=1; require_packages")
                saved.rename(path)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("Missing required package", result.stdout)
        for name in ("apache-hugegraph-computer-1.8.0", "vermeer-1.8.0-amd64",
                     "apache-hugegraph-vermeer-linux-386-1.8.0", "apache-hugegraph-vermeer-linux-amd64-1.7.0"):
            with self.subTest(extra=name):
                extra = self.root / f"{name}.tar.gz"
                extra.touch()
                result = self.vermeer_command("require_packages")
                extra.unlink()
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("Unexpected archive", result.stdout)
        unsigned_core = "SOURCE_PREVALIDATION=1; WITH_VERMEER=0; require_packages"
        self.assertNotEqual(self.vermeer_command(unsigned_core).returncode, 0)
        for binary in binaries:
            binary.unlink()
        self.assertEqual(self.vermeer_command(unsigned_core).returncode, 0)
        self.assertEqual(self.vermeer_command("WITH_VERMEER=0; require_packages").returncode, 0)

    def test_renaming_flat_vermeer_archive_does_not_fix_its_root(self):
        archive = self.root / "vermeer-1.8.0-amd64.tar.gz"
        with tarfile.open(archive, "w:gz") as stream:
            for name in ("vermeer", "supervisord", "release-docs/LICENSE", "release-docs/NOTICE"):
                item = tarfile.TarInfo(name)
                item.size = 4
                stream.addfile(item, io.BytesIO(b"data"))
        renamed = archive.rename(self.root / "apache-hugegraph-vermeer-linux-amd64-1.8.0.tar.gz")
        with self.assertRaisesRegex(RuntimeError, "Unexpected archive root"):
            SMOKE.extract(renamed, self.root / "extracted")

    def test_vermeer_integrity_failures(self):
        binaries = self.eight_packages()
        for index, binary in enumerate(binaries, 6):
            result = self.vermeer_command(f'require_packages; PACKAGES=("${{PACKAGES[{index}]}}"); verify_integrity')
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Missing signature: " + binary.name, result.stdout)
            checksum = Path(str(binary) + ".sha512")
            original = checksum.read_bytes()
            checksum.write_text("0" * 128)
            for message in ("Invalid SHA512", "Missing SHA512"):
                result = self.vermeer_command("SOURCE_PREVALIDATION=1; require_packages; verify_integrity")
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(message + ": " + binary.name, result.stdout + result.stderr)
                checksum.unlink(missing_ok=True)
            checksum.write_bytes(original)

    def test_vermeer_wrong_machine_rejected_even_with_matching_checksum(self):
        amd, arm = self.eight_packages()
        for program in ("vermeer", "supervisord"):
            with self.subTest(program=program):
                with tarfile.open(arm) as stream:
                    files = [(item, stream.extractfile(item).read()) for item in stream if item.isfile()]
                with tarfile.open(arm, "w:gz") as stream:
                    for item, data in files:
                        if item.name.split("/", 1)[1] == program:
                            data = (self.root / "amd64" / program).read_bytes()
                        stream.addfile(item, io.BytesIO(data))
                Path(str(arm) + ".sha512").write_text(hashlib.sha512(arm.read_bytes()).hexdigest())
                result = self.vermeer_command("SOURCE_PREVALIDATION=1; require_packages; verify_integrity; "
                                              "validate_extra_packages")
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("PASS: SHA512 " + amd.name, result.stdout)
                self.assertIn("PASS: SHA512 " + arm.name, result.stdout)
                self.assertIn("Expected Linux arm64 ELF: " + program, result.stderr)
                arm.unlink()
                self.stage(self.root / "arm64", "arm64")

    def test_vermeer_layout_and_stage_failures(self):
        source = self.vermeer_fixture()
        with self.assertRaisesRegex(RuntimeError, "arm64 ELF"):
            self.stage(source, "arm64")
        self.assertFalse(list(self.root.glob("*.tar.gz")))
        binary = self.stage(source)
        with self.assertRaises(FileExistsError):
            self.stage(source)
        SMOKE.extract(binary, self.root)
        root = self.root / binary.name.removesuffix(".tar.gz")
        for name in ("vermeer", "supervisord", "vermeer.sh", "config/master.ini",
                     "licenses/LICENSE-jquery.txt", "licenses/LICENSE-supervisord.txt"):
            with self.subTest(name=name):
                path = root / name
                saved = path.rename(self.root / "saved")
                with self.assertRaisesRegex(RuntimeError, "Missing"):
                    SMOKE.vermeer(root, "amd64")
                saved.rename(path)
        (root / "vermeer.sh").chmod(0o644)
        with self.assertRaisesRegex(RuntimeError, "non-executable"):
            SMOKE.vermeer(root, "amd64")
        (root / "vermeer.sh").chmod(0o755)
        (root / "vermeer.sh").write_bytes(b"# Missing interpreter")
        with self.assertRaisesRegex(RuntimeError, "interpreter"):
            SMOKE.vermeer(root, "amd64")

    def test_vermeer_staging_ignores_build_timestamps(self):
        source = self.vermeer_fixture()
        first = self.stage(source).rename(self.root / "first.tar.gz")
        for path in source.rglob("*"):
            os.utime(path, (1, 1))
        self.assertEqual(first.read_bytes(), self.stage(source).read_bytes())

    def test_vermeer_stage_rejects_bad_version_empty_license_and_links(self):
        source = self.vermeer_fixture()
        (source / "config/linked").symlink_to("master.ini")
        with self.assertRaisesRegex(RuntimeError, "Unsupported link"):
            self.stage(source)
        (source / "config/linked").unlink()
        (source / "supervisord-license").write_bytes(b"")
        with self.assertRaisesRegex(RuntimeError, "Empty staging input"):
            self.stage(source)
        (source / "apps/version/version.go").write_text('const Version = "1.8.0-SNAPSHOT"')
        with self.assertRaisesRegex(RuntimeError, "release version"):
            self.stage(source)
        self.assertFalse(list(self.root.glob("*.tar.gz")))

    def test_vermeer_stage_keeps_identical_supervisor_license(self):
        for arch in ("amd64", "arm64"):
            with self.subTest(arch=arch):
                source = self.vermeer_fixture(arch)
                included = source / "release-docs/licenses/LICENSE-supervisord.txt"
                # The original layout has no included copy, so staging adds the supplied text.
                added = self.stage(source, arch).rename(self.root / f"{arch}-added.tar.gz")
                self.assertFalse(included.exists())
                included.write_bytes(b"MIT")
                kept = self.stage(source, arch)
                self.assertEqual(added.read_bytes(), kept.read_bytes())
                self.assertEqual(included.read_bytes(), b"MIT")
                with tarfile.open(kept) as stream:
                    names = [name for name in stream.getnames() if name.endswith("/LICENSE-supervisord.txt")]
                    self.assertEqual(len(names), 1)
                    self.assertEqual(stream.extractfile(names[0]).read(), b"MIT")

    def test_vermeer_stage_rejects_other_included_supervisor_licenses(self):
        source = self.vermeer_fixture()
        supplied = source / "supervisord-license"
        included = source / "release-docs/licenses/LICENSE-supervisord.txt"
        cases = (("different", b"BSD", b"MIT", "Conflicting supervisor license"),
                 ("newline", b"MIT\n", b"MIT", "Conflicting supervisor license"),
                 ("empty included", b"", b"MIT", "Conflicting supervisor license"),
                 ("empty supplied", b"MIT", b"", "Conflicting supervisor license"),
                 ("both empty", b"", b"", "Empty staging input"))
        for name, included_text, supplied_text, message in cases:
            with self.subTest(name=name):
                included.write_bytes(included_text)
                supplied.write_bytes(supplied_text)
                with self.assertRaisesRegex(RuntimeError, message):
                    self.stage(source)
                self.assertEqual(included.read_bytes(), included_text)
                self.assertEqual(supplied.read_bytes(), supplied_text)
                self.assertEqual(list(self.root.iterdir()), [source])
        included.write_bytes(b"MIT")
        supplied.unlink()
        with self.assertRaises(FileNotFoundError):
            self.stage(source)
        supplied.write_bytes(b"MIT")
        included.unlink()
        for target in (supplied, source / "missing"):
            with self.subTest(link=target.name):
                included.symlink_to(target)
                with self.assertRaises(FileExistsError):
                    self.stage(source)
                self.assertTrue(included.is_symlink())
                included.unlink()
        self.assertFalse((source / "missing").exists())
        included.mkdir()
        with self.assertRaises(FileExistsError):
            self.stage(source)
        self.assertEqual(supplied.read_bytes(), b"MIT")
        self.assertEqual(list(self.root.iterdir()), [source])

    def test_vermeer_stage_requires_exact_supervisor_license_name(self):
        source = self.vermeer_fixture()
        exact = source / "release-docs/licenses/LICENSE-supervisord.txt"
        variant = exact.with_name("LICENSE-Supervisord.txt")
        variant.write_bytes(b"MIT")

        def archived_licenses():
            archive = self.stage(source)
            with tarfile.open(archive) as stream:
                names = [Path(name).name for name in stream.getnames()]
            archive.unlink()
            return [name for name in names if name.lower() == exact.name.lower()]

        if exact.exists():  # This filesystem ignores case.
            with self.assertRaisesRegex(FileExistsError, "(?i)LICENSE-supervisord"):
                archived_licenses()
        else:
            self.assertEqual(sorted(archived_licenses()), [variant.name, exact.name])

        # Repeat with case-insensitive lookup of the real entries, so every filesystem covers it.
        def ignoring_case(method):
            def call(path, *args, **kwargs):
                if path.parent.name == "licenses":
                    path = next((item for item in path.parent.iterdir()
                                 if item.name.lower() == path.name.lower()), path)
                return method(path, *args, **kwargs)
            return call

        with patch.object(Path, "is_file", ignoring_case(Path.is_file)), \
                patch.object(Path, "open", ignoring_case(Path.open)):
            with self.assertRaisesRegex(FileExistsError, "(?i)LICENSE-supervisord"):
                archived_licenses()
            self.assertEqual(variant.read_bytes(), b"MIT")
            self.assertEqual(list(self.root.iterdir()), [source])
            variant.rename(exact)
            self.assertEqual(archived_licenses(), [exact.name])

    def test_vermeer_binary_keeps_common_content_checks(self):
        binary = self.stage(self.vermeer_fixture())
        with tarfile.open(binary) as stream:
            files = [(item, stream.extractfile(item).read()) for item in stream if item.isfile()]
        for missing in ("LICENSE", "NOTICE", "licenses/LICENSE-supervisord.txt"):
            with self.subTest(missing=missing):
                with tarfile.open(binary, "w:gz") as stream:
                    for item, data in files:
                        if item.name.split("/", 1)[1] != missing:
                            stream.addfile(item, io.BytesIO(data))
                result = self.vermeer_command(
                    f'validate_package "$DIST_DIR/{binary.name}" vermeer "$(mktemp -d "$RUN_DIR/check.XXXXXX")"')
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(missing, result.stdout + result.stderr)

    def test_signed_candidate_selects_shipped_components_without_flags(self):
        binaries = self.eight_packages()
        command = (f"RELEASE_VERSION=1.8.0; DIST_DIR={shlex.quote(str(self.root))}; "
                   'require_packages; printf "%s\n" "${PACKAGES[@]}"')
        result = self.shell(command)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(set(result.stdout.splitlines()), {str(path) for path in self.root.glob("*.tar.gz")})
        for binary in binaries:
            binary.unlink()
        result = self.shell(command)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(set(result.stdout.splitlines()), {str(path) for path in self.root.glob("*.tar.gz")})

    def test_package_selection_depends_on_components_not_release_number(self):
        for version in ("1.8.0", "1.9.2", "2.0.0"):
            for mode in (0, 1):
                with self.subTest(version=version, source_prevalidation=mode):
                    directory = self.root / f"{version}-{mode}"
                    directory.mkdir()
                    for component in ("", "-toolchain"):
                        for suffix in ("", "-src"):
                            (directory / f"apache-hugegraph{component}-{version}{suffix}.tar.gz").touch()
                    command = (f"RELEASE_VERSION={version}; DIST_DIR={shlex.quote(str(directory))}; "
                               f"SOURCE_PREVALIDATION={mode}; ")
                    def expect(count, options=""):
                        result = self.shell(command + options + 'require_packages; echo "${#PACKAGES[@]}"')
                        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                        self.assertEqual(result.stdout.strip(), str(count))
                    def missing(filename, options):
                        result = self.shell(command + options + "require_packages")
                        self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
                        self.assertIn("Missing required package", result.stdout)
                        self.assertIn(filename.name, result.stdout)

                    ai = directory / f"apache-hugegraph-ai-{version}-src.tar.gz"
                    computer = directory / f"apache-hugegraph-computer-{version}-src.tar.gz"
                    amd64 = directory / f"apache-hugegraph-vermeer-linux-amd64-{version}.tar.gz"
                    arm64 = directory / f"apache-hugegraph-vermeer-linux-arm64-{version}.tar.gz"
                    expect(4)
                    missing(ai, "WITH_AI=1; ")
                    missing(computer, "WITH_COMPUTER=1; ")
                    missing(computer, "WITH_VERMEER=1; ")
                    ai.touch()
                    expect(5, "WITH_AI=1; ")
                    ai.unlink()
                    computer.touch()
                    expect(5, "WITH_COMPUTER=1; ")
                    missing(amd64, "WITH_VERMEER=1; ")
                    amd64.touch()
                    missing(arm64, "WITH_VERMEER=1; ")
                    if mode == 0:
                        missing(arm64, "")
                    arm64.touch()
                    expect(7, "WITH_VERMEER=1; ")
                    if mode == 0:
                        expect(7)
                        computer.unlink()
                        missing(computer, "")
                        computer.touch()
                    ai.touch()
                    expect(8, "WITH_AI=1; WITH_VERMEER=1; ")

    def test_cli_requires_requested_components_even_when_none_are_present(self):
        for component in ("", "-toolchain"):
            for suffix in ("", "-src"):
                (self.root / f"apache-hugegraph{component}-1.9.0{suffix}.tar.gz").touch()
        directory = shlex.quote(str(self.root))
        for flag, required in (("ai", "ai"), ("computer", "computer"), ("vermeer", "computer")):
            with self.subTest(flag=flag):
                result = self.shell("check_java() { :; }; "
                                    f"main --with-{flag} --work-dir {directory} 1.9.0 unused {directory}")
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("Missing required package", result.stdout)
                self.assertIn(f"apache-hugegraph-{required}-1.9.0-src.tar.gz", result.stdout)

    def test_vermeer_svn_and_directory_share_the_same_candidate_check(self):
        # Stop at the first key download. No network or product builds are needed.
        binaries = self.eight_packages()
        package_dir = shlex.quote(str(self.root))
        setup = ('check_java() { :; }; curl() { echo "selected ${#PACKAGES[@]} archives"; return 1; }; '
                 'svn() { mkdir -p "$3"; cp "$FIXTURES"/*.tar.gz "$3/"; }; '
                 f"FIXTURES={package_dir}; ")
        inputs = ("--svn-path 1.8.0/RC1 1.8.0 unused", f"1.8.0 unused {package_dir}")
        for args in inputs:
            with self.subTest(args=args, complete=True):
                result = self.shell(f"{setup}main --work-dir {package_dir} {args}")
                self.assertIn("selected 8 archives", result.stdout)
        missing = binaries[1]
        missing.unlink()
        for args in inputs:
            with self.subTest(args=args, complete=False):
                result = self.shell(f"{setup}main --work-dir {package_dir} {args}")
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("Missing required package", result.stdout)
                self.assertIn(missing.name, result.stdout)
                self.assertNotIn("selected 8 archives", result.stdout)

    def test_vermeer_source_screenshots_need_documentation_and_png_content(self):
        folder = self.root / "vermeer/docs/hubble-integration/2026-10-23"
        folder.mkdir(parents=True)
        (self.root / "LICENSE").write_text("Apache License")
        image = folder / "result.png"
        image.write_bytes(bytes.fromhex("89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c489"))
        code = (f"cd {shlex.quote(str(self.root))}; RELEASE_VERSION=1.8.0; "
                "check_binary_files apache-hugegraph-computer-1.8.0-src.tar.gz")
        self.assertNotEqual(self.shell(code).returncode, 0)
        (folder / "README.md").write_text("[Result](result.png)")
        result = self.shell(code)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("Review provenance/licensing", result.stdout)
        image.write_bytes(b"PK\x03\x04\x00\x00")
        self.assertNotEqual(self.shell(code).returncode, 0)

    def test_summary_is_written_for_failed_phase(self):
        report = self.root / "github-summary.md"
        code = (f"RUN_DIR={shlex.quote(str(self.root))}; RELEASE_VERSION=1.8.0; "
                f"GITHUB_STEP_SUMMARY={shlex.quote(str(report))}; "
                "CURRENT_STEP='source build'; CURRENT_PACKAGE='Computer'; "
                "VALIDATION_WARNINGS=('[source contents][Computer] review a license'); exit 7")
        result = self.shell(code)
        self.assertEqual(result.returncode, 7)
        for text in ("VALIDATION FAILED", "source build / Computer", "review a license"):
            self.assertIn(text, result.stdout)
            self.assertIn(text, report.read_text())

    def test_summary_distinguishes_completed_checks_with_errors(self):
        code = (f"RUN_DIR={shlex.quote(str(self.root))}; RELEASE_VERSION=1.8.0; "
                "VALIDATION_COMPLETE=1; PACKAGES=(server toolchain server-binary toolchain-binary); "
                "VALIDATION_ERRORS=('license error'); summary 1")
        result = self.shell(code)
        self.assertEqual(result.returncode, 1)
        self.assertIn("Checks completed; see errors or cleanup log", result.stdout)
        self.assertNotIn("Stopped at:", result.stdout)

    def test_staging_origin_rejects_central_or_local_sdk(self):
        staging_url = "https://repository.apache.org/content/repositories/orgapachehugegraph-1162/"
        sdk = ("hugegraph-common", "hg-pd-common", "hg-pd-client", "hg-pd-grpc", "hugegraph-core")
        for artifact in sdk:
            directory = self.root / "m2/org/apache/hugegraph" / artifact / "1.8.0"
            directory.mkdir(parents=True)
            metadata = []
            for extension in ("pom", "jar"):
                name = f"{artifact}-1.8.0.{extension}"
                (directory / name).write_bytes(b"downloaded")
                metadata.append(f"{name}>selected-staging=")
            (directory / "_remote.repositories").write_text("\n".join(metadata))
        distribution = self.root / "distribution"
        with self.assertRaisesRegex(RuntimeError, "Missing Toolchain distribution"):
            SMOKE.staging_origin(str(self.root / "m2"), "1.8.0", str(distribution), staging_url)
        (distribution / "lib").mkdir(parents=True)
        with self.assertRaisesRegex(RuntimeError, "No distribution libraries found"):
            SMOKE.staging_origin(str(self.root / "m2"), "1.8.0", str(distribution), staging_url)
        (distribution / "lib/unrelated-1.0.jar").write_bytes(b"third-party")
        SMOKE.staging_origin(str(self.root / "m2"), "1.8.0", str(distribution), staging_url)
        extra = distribution / "lib/hg-pd-new-1.8.0.jar"
        extra.write_bytes(b"additional SDK")
        with self.assertRaises(FileNotFoundError):
            SMOKE.staging_origin(str(self.root / "m2"), "1.8.0", str(distribution), staging_url)
        extra.unlink()
        qualified = "selected-staging-" + hashlib.sha1(staging_url.encode()).hexdigest()
        for artifact in sdk:
            metadata = self.root / "m2/org/apache/hugegraph" / artifact / "1.8.0/_remote.repositories"
            metadata.write_text(metadata.read_text().replace("selected-staging", qualified))
        SMOKE.staging_origin(str(self.root / "m2"), "1.8.0", str(distribution), staging_url)
        no_slash = staging_url.rstrip("/")
        no_slash_origin = "selected-staging-" + hashlib.sha1(no_slash.encode()).hexdigest()
        for artifact in sdk:
            metadata = self.root / "m2/org/apache/hugegraph" / artifact / "1.8.0/_remote.repositories"
            metadata.write_text(metadata.read_text().replace(qualified, no_slash_origin))
        SMOKE.staging_origin(str(self.root / "m2"), "1.8.0", str(distribution), no_slash)
        with self.assertRaisesRegex(RuntimeError, "not fetched from selected staging"):
            SMOKE.staging_origin(str(self.root / "m2"), "1.8.0", str(distribution), staging_url)
        for artifact in sdk:
            metadata = self.root / "m2/org/apache/hugegraph" / artifact / "1.8.0/_remote.repositories"
            metadata.write_text(metadata.read_text().replace(no_slash_origin, qualified))
        metadata = self.root / "m2/org/apache/hugegraph/hugegraph-common/1.8.0/_remote.repositories"
        original = metadata.read_text()
        for origin in ("central", "", "selected-staging-wrong-url"):
            # Keep the JAR valid: each negative case specifically exercises POM provenance.
            lines = original.splitlines()
            lines[0] = f"hugegraph-common-1.8.0.pom>{origin}="
            metadata.write_text("\n".join(lines))
            with self.subTest(origin=origin), self.assertRaisesRegex(RuntimeError, "not fetched from selected staging"):
                SMOKE.staging_origin(str(self.root / "m2"), "1.8.0", str(distribution), staging_url)

    def test_notice_year_uses_project_attribution_only(self):
        (self.root / "LICENSE").write_bytes(LICENSE)
        notice = self.root / "NOTICE"
        notice.write_bytes(NOTICE.replace(b"2027", b"2026") +
                           b"\nDependency\nCopyright 2027 The Apache Software Foundation\n")
        command = f"cd {shlex.quote(str(self.root))}; RELEASE_YEAR=2027; check_required_files fixture"
        result = self.shell(command)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("ends in 2026, expected 2027", result.stdout)
        for years in (b"2027", b"2022-2027", b"(c) 2022 - 2027"):
            notice.write_bytes(NOTICE.replace(b"2022-2027", years).replace(b"\n", b"\r\n"))
            self.assertEqual(SMOKE.release_notices(self.root), "2027")
            self.assertNotIn("WARN:", self.shell(command).stdout)
        notice.write_bytes(NOTICE.replace(b"2022-2027", b"2028-2027"))
        with self.assertRaisesRegex(RuntimeError, "Reversed"):
            SMOKE.release_notices(self.root)
        notice.write_bytes(b"Apache HugeGraph\nDependency\nCopyright 2027 The Apache Software Foundation\n")
        with self.assertRaisesRegex(RuntimeError, "NOTICE"):
            SMOKE.release_notices(self.root)
        invalid = self.shell("main --release-year 27 1.8.0 unused")
        self.assertNotEqual(invalid.returncode, 0)
        self.assertIn("four-digit", invalid.stdout)

    def test_legal_files_for_graduated_release(self):
        license_file, notice = self.root / "LICENSE", self.root / "NOTICE"
        license_file.write_bytes(LICENSE + b"\norg.apache.htrace:htrace-core4:4.2.0-incubating\n")
        notice.write_bytes(NOTICE + b"http://incubator.apache.org/projects/htrace.html\n"
                           b"htrace-4.2.0-incubating\nhugegraph-client-1.8.0\n"
                           b"htrace-4.2.0-incubating (HugeGraph Server dependency)\n"
                           b"Apache HTrace Incubating - HugeGraph dependency\n")
        SMOKE.release_notices(self.root)
        for path, bad in ((notice, b"Apache HugeGraph"), (notice, b" \n"), (license_file, b"MIT"),
                          (license_file, b"Apache License Version 2.0"),
                          (license_file, LICENSE.replace(b"January 2004", b"January 2005")),
                          (notice, NOTICE.replace(b"HugeGraph", b"HugeGraph (Incubating)")),
                          (notice, NOTICE + b"https://github.com/apache/incubator-hugegraph"),
                          (notice, NOTICE + b"apache-hugegraph-tools-incubating-1.7.0"),
                          (notice, NOTICE + b"hugegraph-client-1.5.0-incubating"),
                          (notice, NOTICE + b"HugeGraph-Loader (Incubating)"),
                          (notice, NOTICE + b"Apache HugeGraph is an effort undergoing incubation"),
                          (notice, NOTICE + b"Incubating Apache HugeGraph"),
                          (notice, NOTICE + b"hugegraph-pd (Incubating)"),
                          (notice, NOTICE + b"hugegraph-common-1.5.0 (incubating)"),
                          (notice, NOTICE + b"Apache HugeGraph Server 1.5.0 (incubating)"),
                          (notice, NOTICE + b"Apache HugeGraph\n(Incubating)"),
                          (notice, NOTICE + b"Apache HugeGraph is currently incubating"),
                          (license_file, LICENSE + b"\nhttps://incubator.apache.org/projects/hugegraph.html")):
            original = path.read_bytes()
            with self.subTest(path=path, text=bad[-60:]):
                path.write_bytes(bad)
                with self.assertRaises(RuntimeError):
                    SMOKE.release_notices(self.root)
                path.write_bytes(original)
        for path in (license_file, notice):
            original = path.read_bytes()
            path.unlink()
            with self.assertRaises(FileNotFoundError):
                SMOKE.release_notices(self.root)
            path.write_bytes(original)

    def test_license_headers_use_directory_and_literal_filename_boundaries(self):
        code = f"cd {shlex.quote(str(self.root))}; check_license_headers fixture"
        (self.root / "LICENSE").write_text("domain.go FooXjava other/rebuild.sh")
        for file in ("schema/builder/main.go", "retargeting/Foo.java", "rebuild.sh"):
            path = self.root / file
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_text("no header")
            result = self.shell(code)
            self.assertNotEqual(result.returncode, 0, file)
            self.assertIn(file, result.stderr)
            path.write_text("// Licensed to the Apache Software Foundation (ASF)\n"
                            "// https://www.apache.org/licenses/LICENSE-2.0\n")
        (self.root / "target").mkdir()
        (self.root / "target/generated.java").write_text("output")
        self.assertEqual(self.shell(code).returncode, 0)

        path.write_text(path.read_text() + "// SPDX-License-Identifier: GPL-3.0-only\n")
        self.assertIn("conflicting SPDX", self.shell(code).stderr)
        path.write_text("// third-party code")
        (self.root / "LICENSE").write_text("rebuild.sh from example.org")
        self.assertEqual(self.shell(code).returncode, 0)

    def test_hubble_version_before_maven(self):
        pin = self.root / "hugegraph-hubble/hubble-fe/.node-version"
        pin.parent.mkdir(parents=True)
        pin.write_text("24.22.0\n")
        for version in ("24.14.0", "24.22.0-rc.1", "25.0.0"):
            with patch.object(SMOKE.subprocess, "check_output", return_value=version), self.assertRaises(RuntimeError):
                SMOKE.check_node(self.root)
        with patch.object(SMOKE.subprocess, "check_output", return_value="v24.22.1\n"), \
                patch.object(SMOKE.shutil, "which", return_value="pnpm"):
            SMOKE.check_node(self.root)

    def test_release_pom_uses_project_revision_and_current_scm(self):
        pom = self.root / "pom.xml"
        project = ('<project xmlns="http://maven.apache.org/POM/4.0.0">'
                   '<properties><revision>\n1.8.0\n</revision></properties>'
                   '<description>Apache HugeGraph uses Apache HTrace (Incubating)</description>'
                   '<scm><url>https://github.com/apache/hugegraph</url></scm></project>')
        pom.write_text(project)
        SMOKE.check_revision(pom, "1.8.0")
        for bad in (project.replace("1.8.0", "1.7.0"), project.replace("/hugegraph", "/incubator-hugegraph")):
            pom.write_text(bad)
            with self.assertRaises(RuntimeError):
                SMOKE.check_revision(pom, "1.8.0")

    def test_signed_core_is_partial_and_requires_signatures(self):
        for stem in ("apache-hugegraph", "apache-hugegraph-toolchain"):
            for suffix in ("", "-src"):
                f = self.root / f"{stem}-1.8.0{suffix}.tar.gz"
                f.write_bytes(b"test")
                Path(str(f) + ".sha512").write_text(hashlib.sha512(b"test").hexdigest())
        (self.root / "apache-hugegraph-ai-1.8.0-src.tar.gz").touch()
        code = (f'DIST_DIR={shlex.quote(str(self.root))}; RUN_DIR=$DIST_DIR; RELEASE_VERSION=1.8.0; '
                'STAGING_REPOSITORY=https://repository.apache.org/content/repositories/orgapachehugegraph-1177/; '
                'SIGNED_CORE=1; require_packages; ')
        result = self.shell(code + 'verify_integrity')
        self.assertIn("Missing signature", result.stdout)
        self.assertNotEqual(result.returncode, 0)
        result = self.shell(code + 'VALIDATION_COMPLETE=1; summary 0')
        self.assertIn("Packages selected: 4", result.stdout)
        self.assertIn("SIGNED CORE CHECKS PASSED", result.stdout)
        self.assertNotIn("AUTOMATED RELEASE CHECKS PASSED", result.stdout)
        self.assertNotEqual(self.shell(code + "WITH_AI=1; require_packages").returncode, 0)

    def test_parallel_build_waits_for_both_and_propagates_errors(self):
        for code1, code2 in [(0, 0), (7, 0), (0, 8), (7, 8)]:
            result = self.shell(f'RUN_DIR={shlex.quote(str(self.root))}; SIGNED_CORE=1; '
                                'build_module() { if [[ $2 == server ]]; then return ' + str(code1) +
                                '; else return ' + str(code2) + '; fi; }; build_core server toolchain')
            self.assertEqual(result.returncode, code1 or code2, result.stdout + result.stderr)
            self.assertIn(f"Server={code1} Toolchain={code2}", result.stdout)

    def test_ci_matrix_and_preflight(self):
        workflow = (DIST.parent / ".github/workflows/validate-release.yml").read_text()
        prepare = textwrap.dedent(workflow.split("run: |\n", 1)[1].split("\n  validate:", 1)[0])
        output = self.root / "output"
        def plan(mode, **inputs):
            env = dict(GITHUB_OUTPUT=str(output), MODE=mode, OPTIONAL_COMPONENTS="auto",
                       RELEASE_BRANCH="release-1.8.0", SERVER_SHA="a" * 40, TOOLCHAIN_SHA="b" * 40)
            env.update(inputs)
            output.write_text("")
            result = subprocess.run(["bash", "-e", "-c", prepare], env=env, capture_output=True, text=True)
            if result.returncode:
                return result.stdout
            return json.loads(dict(line.split("=", 1) for line in output.read_text().splitlines())["value"])
        platforms = ["ubuntu-latest", "ubuntu-26.04-arm", "macos-latest"]
        url = "https://repository.apache.org/content/repositories/orgapachehugegraph-1177/"
        self.assertEqual(plan("signed-core", STAGING_REPOSITORY=url), ["ubuntu-latest"])
        self.assertEqual(plan("signed-core", STAGING_REPOSITORY=url, ALL_PLATFORMS="true"), platforms)
        self.assertIn("specific", plan("signed-core"))
        self.assertIn("excludes extras", plan("signed-core", OPTIONAL_COMPONENTS="ai"))
        self.assertEqual(plan("rc"), platforms)
        self.assertEqual(plan("rc", INPUT_YEAR="2027"), platforms)
        self.assertIn("year=2027", output.read_text().splitlines())
        self.assertIn("four-digit", plan("rc", INPUT_YEAR="27"))
        self.assertEqual(plan("source-prevalidation", ALL_PLATFORMS="true"), platforms)
        self.assertEqual(plan("source-prevalidation"), ["ubuntu-latest"])
        self.assertIn("commit SHAs", plan("source-prevalidation", SERVER_SHA="master"))
        self.assertIn("specific", plan("source-prevalidation", USE_STAGING_SDK="true"))

    def test_package_version_and_incubating_rejected(self):
        for name in ("apache-hugegraph-1.8.00-src.tar.gz", "apache-hugegraph-incubating-1.8.0-src.tar.gz",
                     "apache-hugegraph-Incubator-1.8.0.tar.gz"):
            result = self.shell(f"RELEASE_VERSION=1.8.0; check_package_name {shlex.quote(name)}")
            self.assertNotEqual(result.returncode, 0, name)

    def test_unique_directory_rejects_missing_and_ambiguous(self):
        command = f"unique_directory {shlex.quote(str(self.root))} 'apache-hugegraph-server-1.8.0'"
        self.assertNotEqual(self.shell(command).returncode, 0)
        for prefix in ("first", "second"):
            (self.root / prefix / "apache-hugegraph-server-1.8.0").mkdir(parents=True)
        self.assertNotEqual(self.shell(command).returncode, 0)


if __name__ == "__main__":
    unittest.main()
