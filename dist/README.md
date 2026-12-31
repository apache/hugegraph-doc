# Apache HugeGraph 发版验证

`validate-release.sh` 与 `.github/workflows/validate-release.yml` 共用校验逻辑。当前验证工具与发行构建使用 Java 17（历史 1.7.0 版本请使用 Java 11），
HugeGraph 的发行名称和项目标识不得包含 `incubator` 或 `incubating`，第三方组件保留原始名称和版本。验证只读取发行文件，不执行发布或 Maven staging 的 release/promote。

## 环境

需要 Java 17（含 `javac`）、Maven、Python 3.9+、GPG、curl、tar、shasum、Perl、file 和标准 Unix 工具。
SVN 下载模式还需要 Subversion；源码预构建需要 Git 和 Linux 的 `libgomp1`。构建 Toolchain 源码时，Hubble 前端需要 Node 24.22.0 或更新的 24.x 稳定版（见 `hugegraph-hubble/hubble-fe/.node-version`），并先运行 `corepack enable`，由 Corepack 提供 `package.json` 固定的 pnpm。
macOS 需要 coreutils。请保留系统的 `/bin/ls`，Hubble 打包时通过 `ls -lde` 读取文件访问控制列表。

## 严格 RC 验证

验包时只对比 `NOTICE` 开头的 HugeGraph 版权截止年份，忽略后续第三方声明的年份。默认使用 UTC 当年。
跨年预演可在工作流填写 `release_year`，或在命令行版本号前加 `--release-year 2027`。年份不符会提示人工复核。

```bash
RELEASE_VERSION='<version-from-vote>'
RC_PATH='<svn-rc-path>'
SIGNER='<signer-uid>'
STAGING='https://repository.apache.org/content/repositories/<staging-id>/'

# 默认候选路径为 dev/hugegraph/${RELEASE_VERSION}
bash dist/validate-release.sh "$RELEASE_VERSION" "$SIGNER"

# SVN 候选目录与发行版本分开指定
bash dist/validate-release.sh --svn-path "$RC_PATH" \
  --staging-repository "$STAGING" \
  "$RELEASE_VERSION" "$SIGNER"

# 已下载的本地发行文件，保留原有位置参数接口，Java 默认 17
bash dist/validate-release.sh --staging-repository "$STAGING" \
  "$RELEASE_VERSION" "$SIGNER" /path/to/rc 17
```

请先核对本次投票清单。脚本始终校验以下四个核心包，每个正式候选包均须附带 `.sha512` 和 `.asc`。

- `apache-hugegraph-${RELEASE_VERSION}-src.tar.gz`
- `apache-hugegraph-${RELEASE_VERSION}.tar.gz`
- `apache-hugegraph-toolchain-${RELEASE_VERSION}-src.tar.gz`
- `apache-hugegraph-toolchain-${RELEASE_VERSION}.tar.gz`

可选组件随版提供时也要完整检查。

- `apache-hugegraph-ai-${RELEASE_VERSION}-src.tar.gz`（与 Computer 和 Vermeer 独立）
- `apache-hugegraph-computer-${RELEASE_VERSION}-src.tar.gz`（与 AI 独立）
- `apache-hugegraph-vermeer-linux-amd64-${RELEASE_VERSION}.tar.gz`（可选，独立于 AI）
- `apache-hugegraph-vermeer-linux-arm64-${RELEASE_VERSION}.tar.gz`（可选，独立于 AI）

从 SVN 下载和指定本地目录时均检查签名、SHA512、内容和许可证。缺包、多包、版本不符或包含 Java Computer 二进制包均会失败。
若签名本地目录或 SVN 检查中出现任意一个 Vermeer 二进制包，工具会自动要求完整双平台配对以及包含 Vermeer 的 Computer 源码包。
为防止漏包，请在版本号前按清单加上 `--with-ai`、`--with-computer` 或 `--with-vermeer`。指定的组件缺失时，正式验证与源码预检都会失败。
其中 `--with-vermeer` 隐含要求 Computer 源码包，但不要求 AI。
手动运行 RC 工作流时，按投票清单选择 `optional_components`。默认 `auto` 仅检查现有包，无法发现整个可选组件漏发。
选择 `vermeer` 会同时要求 Computer 源码，另有 AI 时选 `ai+vermeer`。无签名预检工作流只生成核心包，保留 `auto`，额外组件请用命令行预检。
校验脚本重建提供的 Computer 源码，核对两份 Vermeer 的可执行文件架构、配置和许可文件。完整业务链路仅覆盖 Server 与 Toolchain。
另行复核 Go 依赖和内嵌 UI 的许可，分别验证实际发布的 AI、Computer 和两个平台的 Vermeer 运行结果。详见 [Vermeer 打包说明](vermeer-validation.md)。

签名使用项目 KEYS 中由 `gpg-user` 唯一选定的公钥验证，其他签名者的有效签名也会被拒绝；不修改用户的 GPG 信任设置。仍需按投票邮件核对签名者指纹。
校验通过后才解压构建；Server 与 Toolchain 使用独立、全新的 Maven 仓库，严格 RC 模式不预装本地 Server SDK。
应指定投票邮件中的 staging repository；默认值为 Apache staging group。

源码包与二进制包都要检查根目录 `LICENSE` 的 Apache License 2.0 条款和 `NOTICE` 的项目名与 ASF 版权声明。
源码检查还包括 ASF 文件头、第三方归属、许可冲突、空文件和 Maven 版本。
大于 800KB 的源码文件列为人工复核提示，大小本身不是 ASF 发布禁止条件。
源码构建产物与下载的二进制包分别验证，不能用一次启动替代两者。

## 许可证复核边界

二进制包的 LICENSE/NOTICE/licenses 关键词命中带上下文列为人工复核提示；它可能描述未打包资源或许可替代项，不能据此断言依赖违规。
脚本读取实际 JAR 内嵌 Maven POM 的许可声明，明确无替代项/例外的 Category-X-only 声明仍失败；
多许可、例外、Category B、缺少声明或继承信息写入 `license-review-*.txt`，需对照实际组件源码和发布资料复核。
Hubble 前端清单须匹配源码中的 pnpm 锁文件，且 Toolchain 与 Hubble 两层发行目录都须附带与源码一致的清单和许可汇编。
若清单明确标记上游未附许可原文，且该版本声明 MIT 或 ISC、无声明冲突、文本列表为空，脚本会发出警告并将包名和版本写入 `license-review-hubble.txt` 供人工复核。
声明冲突、清单缺项、其他未解决的许可文本问题或文本校验失败仍会使最终结果失败。
源包原有 Category X 检查保留。CI 成功表示自动检查通过，不表示许可复核已完成或发布已获批准。
许可选择及 ClasspathException 条件遵循 [ASF 第三方许可政策](https://www.apache.org/legal/resolved.html) 中的相应规则。

## 无真实 RC 时的源码预验证

```bash
RELEASE_VERSION='<version-from-vote>'
# 输出目录必须不存在，使用两个完整 commit SHA 以便恢复同一构建
bash dist/prepare-release.sh "$RELEASE_VERSION" <server-commit-sha> <toolchain-commit-sha> /path/to/prevalidation
bash dist/validate-release.sh --source-prevalidation --sdk-repository /path/to/prevalidation/m2 \
  "$RELEASE_VERSION" unused /path/to/prevalidation/packages
```

默认预检始终要求 Server 与 Toolchain 的四个核心包，额外提供的 AI 或 Computer 源码也会被检查。
在无签名源码预检中校验 Vermeer 必须显式加上 `--with-vermeer`（同时要求 Computer 源码和双平台配对，不要求 AI），`--with-ai` 与 `--with-computer` 同样可以检查是否漏包。

此模式实际构建 `git archive` 导出的源码，使用同源 Server 安装的 SDK，再生成二进制包和 SHA512。
预检会分别运行从源码构建的 Server 与 Toolchain 和本次生成的无签名二进制包，核对读写与导入等操作。
默认使用同源 SDK，只有选择暂存库模式才检查远端 SDK 来源。预检不下载正式候选包，也不核验其签名。正式候选包仍须单独验收。

CI 的 `use_staging_sdk` 仅作用于源码预验证：开启后，首次打包与后续重建都消费 `staging_repository` 中的 SDK，
并检查远端来源和首批二进制 SDK 一致性，不预装本地 Server SDK。此时必须指定具体的
`https://repository.apache.org/content/repositories/orgapachehugegraph-<编号>/`，不接受聚合地址。默认关闭，保持同源 SDK 预验证。
命令行可将 staging URL 作为 `prepare-release.sh` 的第 5 个参数；验证时传同一个 `--staging-repository`，不传 `--sdk-repository`。
staged 模式不会比对 SDK 内容与所选 Server 提交是否一致；同版本的旧 staging 仓库也可能通过，请确认仓库对应本次候选。
两种源码模式均生成未签名包，不验证真实 RC 下载或签名，不能代替严格 RC 验证。

## 核心链路与证据

每组包均在独立目录中运行 RocksDB Server，等待 API 和 Gremlin 可用后执行以下检查：

- Client 创建 schema、写入顶点/边、查询并清理。
- 普通 Loader 导入自带 file 示例，并断言数据数量。
- Tools 执行 Gremlin、task-list 和 backup，检查实际非空备份文件。
- Hubble 检查 `/about` 业务状态，登录、读取 graphspace 和 Server schema，再检查停止结果。

脚本只修改自己的解压目录，保留失败日志并清理本次启动的服务。任一关键检查失败返回非零。
每次运行创建新的 `dist/validation/<version>.<run-id>/`，`--work-dir` 可指定父目录。
目录包含 `validation.log`、源码和二进制运行日志、隔离 Maven 仓库及 Tools 备份；不要将该目录提交到 Git。

CI 的 `rc` 模式在 Linux x64、Linux Arm64 和 macOS Arm64 上使用 Java 17 验证。
`source-prevalidation` 默认使用 Ubuntu x64，
可通过 `all_platforms` 扩大。失败时上传验证日志。源码模式必须提供两个完整 commit SHA。

## 本地检查

```bash
bash -n dist/validate-release.sh
bash -n dist/prepare-release.sh
shellcheck dist/validate-release.sh dist/prepare-release.sh
actionlint .github/workflows/validate-release.yml
python3 -m unittest discover -s dist/tests
```

参见 [英文验证指南](../content/en/docs/contribution-guidelines/validate-release.md)、
[中文验证指南](../content/cn/docs/contribution-guidelines/validate-release.md) 和
[ASF 发布策略](https://www.apache.org/legal/release-policy.html)。

控制台和 GitHub Job Summary 汇总结果、失败阶段、复核提示及日志位置；源码预验证不会显示为 RC 验收通过。

## 单独验证 Server 和 Toolchain 签名包

在 Actions 手动选择 `signed-core`，保持可选组件为 `auto`，填写本轮 Server 的独立 Maven 暂存地址。
默认运行 Linux x64，勾选 `all_platforms` 可扩展到三个平台。命令行对应 `--signed-core`。
此模式仅选取 Server 和 Toolchain 各自的源码包与二进制包，检查签名、SHA-512、许可和 SDK 来源。
两次 Maven 构建使用独立本地仓库并行执行，日志保存在 `logs/`。运行检查仍按顺序执行以避免端口冲突。
此结果仅覆盖四个核心包。投票前仍需用 `rc` 模式核对完整发布清单。
