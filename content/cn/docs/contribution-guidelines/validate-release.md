---
title: "验证 Apache 发版"
linkTitle: "验证 Apache 发版"
weight: 3
---

> [!NOTE]
> 这篇文档会持续更新。
> 当前版本源码构建与发行包运行验证统一使用 Java 17（Maven 源码构建仅接受 JDK 17），历史版本 1.7.0 请使用 Java 11。从 1.5.0 版本开始（除 client 外）不再支持 Java 8。
>
> Apache HugeGraph 已于 2026 年 1 月毕业。正式发版由 HugeGraph PMC 在 `dev@hugegraph.apache.org` 投票。

## 自动化发版验证

请使用 Java 17，并按投票邮件填写版本号、SVN 候选目录和 Maven 暂存仓库地址。
工作流和 `dist/validate-release.sh` 都会检查 Server 与 Toolchain 的源码包和二进制包。
其余组件按本次发布清单选择。要检查计划发布的组件有没有漏包，请在命令行的**版本号之前**加上对应参数。

手动检查候选包时，在 `optional_components` 里选投票邮件列出的附加组件。Computer 带 Vermeer 时选 `vermeer`，再加 AI 时选 `ai+vermeer`。
默认的 `auto` 检查所有已提供的包，无法发现整个可选组件漏发。无签名预检工作流只构建核心包，保留 `auto`，其余组件请用命令行预检。

| 本次发布的组件 | 必须提供的文件 | 命令行参数 |
| --- | --- | --- |
| Server 与 Toolchain | 各一份源码包和二进制包 | 默认检查 |
| AI | AI 源码包 | `--with-ai` |
| Computer | Computer 源码包 | `--with-computer` |
| Vermeer | 含 Vermeer 的 Computer 源码包，以及 Linux amd64 和 arm64 两份二进制包 | `--with-vermeer` |
{.wide}

`dist/validate-release.sh` 还支持以下常用选项（同样需放在 `<version>` 之前）：

| 参数 | 说明 |
| --- | --- |
| `--signed-core` | 仅检查已签名的 Server 与 Toolchain 包（**部分验证**，不含额外组件） |
| `--release-year YYYY` | 预期的 `NOTICE` 结束年份（默认为当前 UTC 年份） |
| `--svn-path PATH` | `dev/hugegraph` 下的候选目录路径（默认为版本号） |
| `--staging-repository URL` | Maven 暂存仓库地址 |
| `--source-prevalidation` | 同源码无签名预检，**不构成正式 RC 验收** |
| `--sdk-repository PATH` | 同源码 SDK Maven 仓库路径（仅用于预验证） |
| `--work-dir PATH` | 存放本次新建验证目录的父目录 |
{.wide .expand}

即使没有指定参数，脚本也会检查目录中已有的 AI 或 Computer 源码包。
验证 SVN 或本地正式候选包时，发现任一架构的 Vermeer 包就会要求另一架构的包和配套 Computer 源码。AI 独立可选。
无签名源码预检如需包含 Vermeer，请显式指定 `--with-vermeer`。

每个正式候选包都需要 SHA512 校验文件和 GPG 签名。
工具会检查包内容和许可证，重建随包提供的 Computer 源码，并核对 Vermeer 的目录结构和可执行文件架构。
还需单独验证已发布的可选组件能否正常运行，涉及 Go 依赖和前端资源时另行复核许可。

```bash
RELEASE_VERSION='<version-from-vote>'
RC_PATH='<svn-rc-path>'
SIGNER='<signer-uid>'
STAGING='https://repository.apache.org/content/repositories/<staging-id>/'
# 如需指定组件，请把参数放在 "$RELEASE_VERSION" 前面
bash dist/validate-release.sh --svn-path "$RC_PATH" \
  --staging-repository "$STAGING" "$RELEASE_VERSION" "$SIGNER"
# 本地候选目录示例，本次清单包含 Computer
bash dist/validate-release.sh --with-computer --staging-repository "$STAGING" "$RELEASE_VERSION" "$SIGNER" /path/to/rc 17
```

严格 RC 模式使用全新、相互隔离的 Maven 仓库，不预装本地 Server SDK。
源码构建产物和下载的二进制包分别执行 Server、Client、普通 Loader、Tools 与 Hubble 业务断言，失败后保留日志。
Workflow 的 `source-prevalidation` 模式使用明确的 Server/Toolchain commit SHA 和无签名源码归档。
预检会实际运行 Server 与 Toolchain 的源码构建产物和无签名二进制包。只有选择暂存库模式才会核对远端 SDK 来源。
正式候选包仍须下载、验签并单独验证运行结果。
`license-review-*.txt` 中的许可选择和例外仍需人工复核，明确的 Category-X-only 依赖会阻断验证；自动成功不等于发布批准。
本地预验证和证据目录说明见[验证脚本指南](https://github.com/apache/hugegraph-doc/blob/master/dist/README.md)。

控制台和 GitHub Job Summary 汇总结果、失败阶段、复核提示及日志位置；源码预验证不会显示为 RC 验收通过。

## 验证阶段

当内部的临时发布和打包工作完成后，其他的社区开发者 (尤其是 PMC)
需要按 ASF 发版规范参与验证，可参考：
- [ASF 发布策略](https://www.apache.org/legal/release-policy.html)

确保某个人发布版本的"正确性 + 完整性", 这里需要**每个人**都尽量参与，然后后序**邮件回复**的时候说明自己
**已检查**了哪些项。(下面是核心项)

### 1. 准备工作

如果本地没有 svn 或 gpg 或 wget 环境，建议先安装一下 (windows 推荐使用 WSL2 环境，
或者至少是 `git-bash`), 同时确保安装 Java 17（编译 1.7.0 请使用 Java 11）和 Maven 软件 (≥ 3.6.3)。

```bash
# 1. 安装svn
# ubuntu/debian
sudo apt install subversion -y
# MacOS
brew install subversion
# 验证安装是否成功, 执行以下命令:
svn --version

# 2. 安装gpg
# ubuntu/debian
sudo apt-get install gnupg -y
# MacOS
brew install gnupg
# 验证安装是否成功, 执行以下命令:
gpg --version

# 3. 安装wget
# ubuntu/debian
sudo apt-get install wget -y
# MacOS
brew install wget

# 4. 下载 hugegraph-svn 目录 (版本号注意填写此次验证版本)
svn co https://dist.apache.org/repos/dist/dev/hugegraph/1.x.x/
# (注) 如果出现 svn 下载某个文件速度很慢的情况, 可以考虑 wget 单个文件下载, 如下 (或考虑使用 VPN / 代理)
wget https://dist.apache.org/repos/dist/dev/hugegraph/1.x.x/apache-hugegraph-toolchain-1.x.x.tar.gz
```

### 2. 检查 hash 值

首先需要检查 `source + binary` 包的文件完整性，通过 `shasum` 进行校验，确保和发布到 apache/github 上的
hash 值一致 (一般是 sha512)

```bash
执行命令:
for i in *.tar.gz; do echo $i; shasum -a 512 --check  $i.sha512; done
```

### 3. 检查 gpg 签名

这个就是为了确保发布的包是由**可信赖**的人上传的，假设 tom 签名后上传，其他人应该下载 A 的**公钥**
然后进行**签名确认**, 相关命令：

```bash
# 1. 下载项目可信赖公钥到本地 (首次需要) & 导入
curl  https://downloads.apache.org/hugegraph/KEYS > KEYS
gpg --import KEYS

# 导入后可以看到如下输出, 这代表导入了 x 个用户公钥
gpg: /home/ubuntu/.gnupg/trustdb.gpg: trustdb created
gpg: key BA7E78F8A81A885E: public key "imbajin (apache mail) <jin@apache.org>" imported
gpg: key 818108E7924549CC: public key "vaughn <vaughn@apache.org>" imported
gpg: key 28DCAED849C4180E: public key "coderzc (CODE SIGNING KEY) <zhaocong@apache.org>" imported
....
gpg: Total number processed: x
gpg:               imported: x

# 2. 将完整主密钥指纹与发版投票邮件中的签名者指纹对照
release_signer_fingerprint='<signer-full-fingerprint>'
gpg --fingerprint -- "$release_signer_fingerprint"

# 3. 在子 shell 中验证，失败时停止检查但不退出交互终端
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

必须同时确认验证退出码为零，且 `VALIDSIG` 中的指纹对应投票邮件的签名者；使用签名子密钥时，核对其报告的主密钥指纹。
密钥信任警告本身不表示签名无效，也不能只凭本地化的 `Good signature` 文本判断成功。
即使同时出现 `VALIDSIG` 或退出码为零，遇到 `REVKEYSIG`、`EXPKEYSIG`、`EXPSIG` 仍须停止，交由发版负责人复核或更新候选包。
格式见 [GnuPG 状态说明](https://github.com/gpg/gnupg/blob/master/doc/DETAILS)。

先确认了整体的"完整性 + 一致性", 然后接下来确认具体的内容 (**关键**)

### 4. 检查压缩包内容

分别检查源码包和二进制包，核对两类包的第三方许可与归属声明。

#### A. 源码包

解压 `*hugegraph*src.tar.gz`后，进行如下检查：

1. 对于毕业后的版本，HugeGraph 自身的发行包名、目录名和项目元数据不得带有 `incubator` 或 `incubating`。保留第三方组件的原始版本名。
   检查空文件和空目录。仅 AI 源码包内脚本列明且与 `__init__.py` 同目录的 `py.typed` 标记可以为空。
2. 核对 `LICENSE` 中的 Apache License 2.0 条款，以及 `NOTICE` 中的项目名称和 ASF 版权声明。
3. **不存在** 缺乏 License 的二进制文件
4. 源码文件都包含标准 `ASF License` 头 (这个用插件跑一下为主)
5. 检查每个父 / 子模块的 `pom.xml` 版本号是否一致 (且符合期望)
6. 最后，确保源码可以正常 / 正确编译 (然后看看测试和规范)

PMC 同学请特别注意认真检查 `LICENSE` + `NOTICE` 文件，确保文件严格遵循了 ASF 的发版要求， 
大部分的发版问题都与之相关

```bash
# 本次编译和运行使用 Java 17，历史版本 1.7.0 使用 Java 11。
# java --version

# 尝试在 Unix 环境下编译测试是否正常
mvn -s /path/to/staging-settings.xml -Dmaven.repo.local=/path/to/fresh-m2 \
  clean install -Papache-release -DskipTests -Dgpg.skip=true
```

手动 Maven 命令的 settings 必须指向投票邮件中的 staging repository，并使用全新的本地仓库。
不要预装本地 Server SDK 来掩盖 staging 缺少依赖；自动化验证脚本会生成这些设置。

#### B. 二进制包

解压 `xxx-hugegraph.tar.gz` 后，进行如下检查：

1. 按照与源码包相同的毕业后命名规则核对发行包和目录名。
1. 对照实际打包的组件，核对根目录 `LICENSE`、`NOTICE` 和第三方许可文件。
1. 启动并检查核心服务（更多参考[官网快速上手](https://hugegraph.apache.org/cn/docs/quickstart)）：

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
> 如果二进制包里面引入了第三方依赖，则需要更新 `LICENSE` 加入第三方依赖的许可证；若第三方依赖许可证是 Apache 2.0 且对应项目中包含了 `NOTICE`，则还需要更新我们的 `NOTICE` 文件。

### 5. 检查官网以及 github 等页面

1. 确保官网至少满足 [apache website check](https://whimsy.apache.org/site/project/hugegraph),
   以及没有死链等
2. 更新**下载链接**存在，以及版本更新说明页面更新
3. ...

## 邮件模板

检查完成后，你应该按不同角色回复投票邮件（普通开发者回复 `non-binding`，PMC 成员必须回复 `binding`，这对统计有效投票很重要）。

> [!EXAMPLE] 通用投票选项格式
>
> ```text {lineNos=false wrap=true}
> [] +1 approve
>
> [] +0 no opinion
>
> [] -1 disapprove with the reason
> ```
{icon="fa-regular fa-envelope"}

> [!EXAMPLE] 普通开发者 / Committer 回复模板（`non-binding`）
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

> [!EXAMPLE] PMC 成员回复模板（`binding`）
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
