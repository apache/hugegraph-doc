---
title: "Validate Apache Release"
linkTitle: "Validate Apache Release"
weight: 3
---

> [!NOTE]
> This doc will be updated continuously.
> Use Java 17 to build and verify current HugeGraph release packages (the Maven build accepts only JDK 17), and use Java 11 for historical 1.7.0 releases.
> Since version 1.5.0, components other than the client no longer support Java 8.
>
> Apache HugeGraph graduated in January 2026. The PMC votes on releases on `dev@hugegraph.apache.org`.

## Automated release validation

Use Java 17 and copy the release version, SVN candidate path, and Maven staging repository from the vote email.
The workflow and `dist/validate-release.sh` check the Server and Toolchain source and binary archives.
Match the remaining files to the vote email. To catch a missing optional component, pass the corresponding flag **before** the version.

| Component in the vote | Required files | CLI flag |
| --- | --- | --- |
| Server and Toolchain | One source and one binary archive each | Always checked |
| AI | AI source | `--with-ai` |
| Computer | Computer source | `--with-computer` |
| Vermeer | Computer source including Vermeer, plus Linux amd64 and arm64 binaries | `--with-vermeer` |
{.wide}

`dist/validate-release.sh` also supports these common options, which must appear before `<version>`:

| Option | Description |
| --- | --- |
| `--signed-core` | Check signed Server and Toolchain packages only (**partial validation**; excludes extra components) |
| `--release-year YYYY` | Expected final year in `NOTICE` (defaults to the current UTC year) |
| `--svn-path PATH` | Candidate directory under `dev/hugegraph` (defaults to the version) |
| `--staging-repository URL` | Maven staging repository URL |
| `--source-prevalidation` | Unsigned prevalidation from the same source; **not formal RC acceptance** |
| `--sdk-repository PATH` | Maven repository path for the SDK built from the same source (prevalidation only) |
| `--work-dir PATH` | Parent directory for the new validation directory |
{.wide .expand}

For manual RC runs, set `optional_components` to the extras in the vote. Select `vermeer` for Computer with Vermeer, or `ai+vermeer` to include AI.
The default `auto` checks all supplied packages but cannot detect an optional component missing entirely.
The unsigned workflow builds only core packages. Leave `auto` selected and use the CLI to prevalidate extras.

The validator checks any supplied AI or Computer source even without a flag.
In signed SVN and local checks, either Vermeer binary requires the other architecture and the matching Computer source.
AI is independent. For unsigned prevalidation of Vermeer, pass `--with-vermeer` explicitly.

Every RC archive requires a SHA512 checksum and a GPG signature.
The tool checks package contents and licenses, rebuilds Computer if present, and checks Vermeer layouts and architectures.
Test the optional components you ship separately and review the Go and UI license notices where applicable.

```bash
RELEASE_VERSION='<version-from-vote>'
RC_PATH='<svn-rc-path>'
SIGNER='<signer-uid>'
STAGING='https://repository.apache.org/content/repositories/<staging-id>/'
# Add the planned component flags before "$RELEASE_VERSION".
bash dist/validate-release.sh --svn-path "$RC_PATH" \
  --staging-repository "$STAGING" "$RELEASE_VERSION" "$SIGNER"
# Example for a local candidate that includes Computer.
bash dist/validate-release.sh --with-computer --staging-repository "$STAGING" "$RELEASE_VERSION" "$SIGNER" /path/to/rc 17
```

Strict RC validation builds with fresh, separate Maven repositories and does not preinstall a local Server SDK.
It validates both source-built and downloaded binaries through Server, Client, ordinary Loader, Tools and Hubble business assertions.
Logs remain available after failures. The `source-prevalidation` workflow mode uses exact Server/Toolchain commit SHAs and unsigned archives.
Prevalidation runs the Server and Toolchain builds from source and the unsigned binaries. Only staging mode checks the remote SDK origin.
Download, verify signatures and run the actual RC artifacts separately.
Review `license-review-*.txt` for license choices and exceptions; explicit Category-X-only dependencies block validation.
Automatic success does not approve the release.
The console and GitHub Job Summary show the result, failed phase, review notes and log location. Source prevalidation is clearly separate from RC acceptance.
See [the validator instructions](https://github.com/apache/hugegraph-doc/blob/master/dist/README.md) for local prevalidation and evidence paths.

## Verification

When the internal temporary release and packaging work is completed, other community developers (
especially PMC) need to participate in verification based on ASF release policy and checklist references:
- [ASF release policy](https://www.apache.org/legal/release-policy.html)

To ensure the "correctness + completeness" of someone's published version, here requires **everyone
** to participate as much as possible, and then explain which items you have **checked** in the
subsequent **email reply**.(The following are the core items)

### 1. prepare

If there is no svn or gpg or wget environment locally, it is recommended to install it first 
(windows recommend using WSL2 environment, or at least `git-bash`), also make sure to install java 
(Java 17 for the current release and validator, Java 11 for 1.7.0) and maven software (≥ 3.6.3)

```bash
# 1. install svn
# ubuntu/debian
sudo apt install subversion -y
# MacOS
brew install subversion
# To verify that the installation was successful, execute the following command:
svn --version

# 2. install gpg
# ubuntu/debian
sudo apt-get install gnupg -y
# MacOS
brew install gnupg
# To verify that the installation was successful, execute the following command:
gpg --version

# 3. install wget (we will enhance it later, like use `curl`)
# ubuntu/debian
sudo apt-get install wget -y
# MacOS
brew install wget

# 4. Download the hugegraph-svn directory 
# For version number, pay attention to fill in the verification version
svn co https://dist.apache.org/repos/dist/dev/hugegraph/1.x.x/
# (Note) If svn downloads a file very slowly, 
# you can consider wget to download a single file, as follows (or consider using a proxy)
wget https://dist.apache.org/repos/dist/dev/hugegraph/1.x.x/apache-hugegraph-toolchain-1.x.x.tar.gz
```

### 2. check hash value

First you need to check the file integrity of the `source + binary` package, Verify by `shasum` to
ensure that it is consistent with the hash value published on apache/GitHub (Usually sha512), Here
is the same as the last step of 0x02 inspection.

```bash
execute the following command:
for i in *.tar.gz; do echo $i; shasum -a 512 --check  $i.sha512; done
```

### 3. check gpg signature

This is to ensure that the published package is uploaded by a **reliable** person.
Assuming tom signs and uploads,
others should download A's **public key** and then perform **signature
confirmation**.

Related commands:

```bash
# 1. Download project trusted public key to local (required for the first time) & import
curl  https://downloads.apache.org/hugegraph/KEYS > KEYS
gpg --import KEYS

# After importing, you can see the following output, which means that x user public keys have been imported
gpg: /home/ubuntu/.gnupg/trustdb.gpg: trustdb created
gpg: key BA7E78F8A81A885E: public key "imbajin (apache mail) <jin@apache.org>" imported
gpg: key 818108E7924549CC: public key "vaughn <vaughn@apache.org>" imported
gpg: key 28DCAED849C4180E: public key "coderzc (CODE SIGNING KEY) <zhaocong@apache.org>" imported
...
gpg: Total number processed: x
gpg:               imported: x

# 2. Compare the full primary-key fingerprint with the release vote email
release_signer_fingerprint='<signer-full-fingerprint>'
gpg --fingerprint -- "$release_signer_fingerprint"

# 3. Use a subshell so verification failure does not exit your interactive terminal
(
  for archive in *.tar.gz; do
    gpg --status-fd 1 --verify -- "$archive.asc" "$archive" > "$archive.status" || {
      status=$?
      printf 'Signature verification failed: %s\n' "$archive" >&2
      cat "$archive.status"
      exit "$status"
    }
    cat "$archive.status"
    if grep -Eq '^\[GNUPG:\] (REVKEYSIG|EXPKEYSIG|EXPSIG)( |$)' "$archive.status"; then
      printf 'Expired or revoked signature: %s\n' "$archive" >&2
      exit 1
    fi
    grep -q '^\[GNUPG:\] VALIDSIG ' "$archive.status" || {
      printf 'Missing valid signature: %s\n' "$archive" >&2
      exit 1
    }
  done
)
```

Require exit code zero and a `VALIDSIG` fingerprint matching the vote signer. When a signing subkey is used, compare its reported
primary-key fingerprint. A key-trust warning alone does not invalidate a signature; do not infer success from localized `Good signature` text.
Stop on `REVKEYSIG`, `EXPKEYSIG` or `EXPSIG`, even alongside `VALIDSIG` or exit code zero; ask the release manager to review or update the candidate.
See the [GnuPG status format](https://github.com/gpg/gnupg/blob/master/doc/DETAILS).

First confirm the overall integrity/consistency, and then confirm the specific content (**key**)

### 4. Check the archive contents

Check the source and binary archives separately. Review third-party attributions in both packages.

#### A. source package

After decompressing `*hugegraph*src.tar.gz`, Do the following checks:

1. For post-graduation releases, reject `incubator` and `incubating` in HugeGraph release names, directories and metadata. Keep third-party names.
   Reject empty files and directories except the specific AI source `py.typed` markers listed by the validator next to `__init__.py`.
2. Check the Apache License 2.0 terms in `LICENSE` and the project name and ASF copyright in `NOTICE`.
3. **does not exist** binaries (without LICENSE)
4. The source code files all contain the standard `ASF License` header (this could be done with
   the `Apache RAT` plugin)
5. Check whether the `pom.xml` version number of each parent/child module is consistent (and meet
   expectations)
6. Finally, make sure the source code works/compiles correctly

```bash
# Use Java 17 for this build and Java 11 for historical 1.7.0 releases.
# java --version

# try to compile in the Unix env to check if it works well (-P is optional)
mvn -s /path/to/staging-settings.xml -Dmaven.repo.local=/path/to/fresh-m2 \
  clean install -Papache-release -DskipTests -Dgpg.skip=true
```

The manual Maven command must use settings pointing to the staging repository from the vote email and a fresh local repository.
Do not preinstall local Server SDK artifacts to hide missing staged dependencies. The automated validator configures these settings for you.

#### B. binary package

After decompressing `xxx-hugegraph.tar.gz`, perform the following checks:

1. Check the archive and distribution names for the same post-graduation naming rules.
1. Verify the root `LICENSE` and `NOTICE` against the bundled components and review their third-party license files.
1. Start and check the core services (see the [quick start](/docs/quickstart/)):

   ```bash
   # hugegraph-server
   bin/start-hugegraph.sh

   # hugegraph-loader
   bin/hugegraph-loader.sh -g hugegraph -f example/file/struct.json -s example/file/schema.groovy

   # hugegraph-hubble
   bin/start-hubble.sh
   ```
{.steps}

> [!NOTE]
> If a binary package introduces a third-party dependency, add its license to `LICENSE`. If its license is Apache 2.0 and the project contains
> a `NOTICE`, also update our `NOTICE` file.

### 5. Check the official website and GitHub and other pages

1. Make sure that the official website at least meets [apache website check](https://whimsy.apache.org/site/project/hugegraph),
   and no circular links, etc.
2. Update **download link** and release notes updated
3. ...

## Mail Template

After checking, reply to the vote email as a developer (`non-binding`) or PMC member (`binding`). The distinction matters when counting valid votes.

> [!EXAMPLE] General voting options
>
> ```text {lineNos=false wrap=true}
> [] +1 approve
>
> [] +0 no opinion
>
> [] -1 disapprove with the reason
> ```
{icon="fa-regular fa-envelope"}

> [!EXAMPLE] Developer / Committer reply (`non-binding`)
> - **To:** `dev@hugegraph.apache.org`
>
> ```text {lineNos=false wrap=true}
> +1 (non-binding)
> I checked:
> 1. Download link/tag in mail are valid
> 2. Checksum and GPG signatures are OK
> 3. LICENSE & NOTICE exist
> 4. Build successfully on XX OS version XXX
> 5. No unexpected binary files
> 6. Date is right in the NOTICE file
> 7. Compile from source is fine under JavaX
> 8. No unexpected empty files or directories found
> 9. Test running xxx service OK
> 10. ....
> ```
{icon="fa-regular fa-envelope"}

> [!EXAMPLE] PMC member reply (`binding`)
> - **To:** `dev@hugegraph.apache.org`
>
> ```text {lineNos=false wrap=true}
> +1 (binding)
> I checked:
> 1. Download link/tag in mail are valid
> 2. Checksum and GPG signatures are OK
> 3. LICENSE & NOTICE exist
> 4. Build successfully on XX OS Version XX
> 5. No unexpected binary files
> 6. Date is right in the NOTICE file
> 7. Compile from source is fine under JavaXX
> 8. No unexpected empty files or directories found
> 9. Test running XXX service OK
> 10. ....
> ```
{icon="fa-regular fa-envelope"}
