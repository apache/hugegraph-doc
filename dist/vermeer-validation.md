# Vermeer packages for HugeGraph 1.8.0

Signed 1.8.0 candidates use the same eight archives for both SVN and
directory inputs. Unsigned Server and Toolchain prevalidation keeps its
four-package default. Use `--with-vermeer` to rehearse all eight.

| Component | Source | Binary |
| --- | --- | --- |
| Server | required | required |
| Toolchain | required | required |
| AI | required | rejected |
| Computer | required | rejected |
| Vermeer | included in Computer | Linux x86_64 (amd64) and Linux arm64 both required |

## Stage from build outputs

The flat archive from `vermeer/build.sh` has several top-level entries and
keeps its legal files under `release-docs`. Renaming it cannot satisfy the
single-root archive check. Stage a fresh archive before computing checksums
or signing. Never modify an existing candidate to make validation pass.

Use a clean Vermeer build tree with the matching `vermeer` executable, generated
UI assets, configuration, launch scripts and release documents. Supply the
matching supervisor executable and its license text separately. Review the
dependencies of both programs per architecture with `go version -m`. Include
the reviewed attributions, license texts and notices in `release-docs` before
staging. The helper copies these inputs and adds the supervisor license. If
`release-docs/licenses/LICENSE-supervisord.txt` already exists, it must be a
regular file identical to the supplied text. The helper cannot infer license
coverage from executable headers. Use one build directory per architecture.
Stage both binaries in the same package directory.

```bash
for arch in amd64 arm64; do
    python3 dist/release-smoke.py stage-vermeer "$BUILDS/$arch" "$BUILDS/$arch/supervisord" \
        "$SUPERVISOR_LICENSE" "$arch" "$PACKAGES"
done
```

Both archives must have a single directory matching the filename without
`.tar.gz`.

- `apache-hugegraph-vermeer-linux-amd64-1.8.0.tar.gz`
- `apache-hugegraph-vermeer-linux-arm64-1.8.0.tar.gz`

The helper copies release documents to the root
and makes the launcher directly executable by supervisor. It downloads
nothing and creates neither checksums nor signatures.

## Validate the candidate

Supply SHA512 and signature sidecars for every archive. Use the staging
repository from the vote and the candidate signer's key. The workflow runs
the same checks as the command for an SVN candidate.

```bash
bash dist/validate-release.sh --svn-path "$RC_PATH" --staging-repository "$STAGING" 1.8.0 "$SIGNER"
bash dist/validate-release.sh --staging-repository "$STAGING" 1.8.0 "$SIGNER" "$PACKAGES"
```

For an unsigned rehearsal, use the matching SDK repository and supply
SHA512 sidecars. The result covers prevalidation only.

```bash
bash dist/validate-release.sh --source-prevalidation --with-vermeer \
    --sdk-repository "$SDK_REPOSITORY" 1.8.0 unused "$PACKAGES"
```

Extra archives, including a legacy Computer binary, fail selection.
Empty `py.typed` files in the three typed AI packages declare inline typing
support under PEP 561. The validator recognizes those paths only in an AI
source archive and only alongside their package initializer. The Computer
source check sends linked PNG screenshots in dated Hubble integration
guides to the existing provenance review.

Vermeer checks cover the archive root, required files, executable modes,
ELF class and machine, launch script, configuration and license texts. They
do not execute the payload or establish binary provenance. Compare the Go
build metadata, embedded UI and supervisor inventory with the source and
license records. Test the runtime separately on each platform. A successful
cross-build does not demonstrate native execution. The Maven license report
alone cannot establish coverage of Go dependencies.

## Runtime check

Provide writable space for `vermeer_data` beside the executable. For a
fresh deployment, allocate workers in the configured group or omit
`worker_group` to use the common pool. Verify worker availability before
submitting a load and checking a known computation result on each platform.
