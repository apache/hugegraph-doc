# Vermeer packages for HugeGraph

Match the files listed in the vote email
for both SVN and local directory inputs. Server and Toolchain always require
their four core source and binary archives. AI source and Computer source are
optional independently and are checked whenever present. When optional Vermeer
binaries are distributed, the current tool checks the Computer source archive
containing Vermeer and the Linux amd64 and arm64 pair, independent of AI. Never
skip checks of any supplied archive.

| Component | Source | Binary |
| --- | --- | --- |
| Server | required | required |
| Toolchain | required | required |
| AI | optional, checked if present | rejected |
| Computer | optional, required with Vermeer | rejected |
| Vermeer | included in Computer | optional pair (Linux amd64 and arm64) |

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

- `apache-hugegraph-vermeer-linux-amd64-${RELEASE_VERSION}.tar.gz`
- `apache-hugegraph-vermeer-linux-arm64-${RELEASE_VERSION}.tar.gz`

The helper copies release documents to the root
and makes the launcher directly executable by supervisor. It downloads
nothing and creates neither checksums nor signatures.

## Validate the candidate

Supply SHA512 and signature sidecars for every archive. Use the staging
repository from the vote and the candidate signer's key. For a manual RC run,
select `vermeer` when shipping Vermeer without AI. Select `ai+vermeer` when
shipping both.
The default `auto` cannot detect a completely absent pair. In both signed local and
SVN checks, either Vermeer archive automatically requires the full amd64 and
arm64 pair and the accompanying Computer source.

```bash
RELEASE_VERSION='<version-from-vote>'
RC_PATH='<svn-rc-path>'
SIGNER='<signer-uid>'
STAGING='https://repository.apache.org/content/repositories/<staging-id>/'

bash dist/validate-release.sh --with-vermeer --svn-path "$RC_PATH" --staging-repository "$STAGING" "$RELEASE_VERSION" "$SIGNER"
bash dist/validate-release.sh --with-vermeer --staging-repository "$STAGING" "$RELEASE_VERSION" "$SIGNER" "$PACKAGES"
```

Pass `--with-vermeer` before the version to catch a missing pair, even when
both binaries are absent. This requires Computer source. AI is independent.
Use `--with-ai` or `--with-computer` for those components when listed.
Use the CLI for unsigned Vermeer prevalidation. Pass `--with-vermeer` and supply
SHA512 sidecars. Resolve the matching SDK through `--sdk-repository` or the
staging repository. Prevalidation does not establish RC acceptance.

```bash
bash dist/validate-release.sh --source-prevalidation --with-vermeer \
    --sdk-repository "$SDK_REPOSITORY" "$RELEASE_VERSION" unused "$PACKAGES"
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
