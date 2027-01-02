---
title: "Apache HugeGraph Committer 指南"
linkTitle: "Apache HugeGraph Committer 指南"
weight: 5
---

> [!IMPORTANT]
> Apache HugeGraph 已于 2026 年 1 月从 Apache Incubator 毕业。邮件与文档请统一使用 **PMC**、**Apache HugeGraph** 和 **Apache ID**。官方参考：[Adding Committers](https://community.apache.org/newcommitter.html) 与 [官方邮件模板](https://community.apache.org/templates/)。

## 候选人要求

1. 候选人应遵守 [Apache Code of Conduct](https://www.apache.org/foundation/policies/conduct.html)。
2. PMC 成员将通过[邮件列表](https://lists.apache.org/list?dev@hugegraph.apache.org)、[issues](https://github.com/apache/hugegraph/issues)、[PRs](https://github.com/apache/hugegraph/pulls)、[官网文档](https://hugegraph.apache.org/cn/docs/)等渠道评估候选人的持续贡献与协作表现。
3. 评估要点包括：
   1. 与社区成员建设性合作的能力
   2. 指导/培养其他贡献者的能力
   3. **社区参与度（重要）**
   4. 贡献程度与持续性
   5. 技术技能与判断力
4. 尽可能保证在社区持续参与的时间**超过半年**，或能够独立 owner 至少一个主要模块。

## 推选流程

> [!TIP]
> **为了简化流程、适应新趋势，社区将讨论与投票两个环节合并到了同一个 `[VOTE]` 线程。** 无需强制先发 `[DISCUSS]` 再发 `[VOTE]`——直接在 `[VOTE]` 邮件中写清贡献汇总、链接和可选简介即可。仅在需要提前对齐或存在潜在分歧时，再按需单开 `[DISCUSS]`。

**前置条件：** 发起步骤 1 前，先私下确认候选人愿意接受提名。

### 端到端速查表

| 步骤 | 执行人 | 渠道与操作 | 关键条件 / 权限 |
| --- | --- | --- | --- |
| 1. `[VOTE]` | PMC 成员 | `private@`（`lists.apache.org` 或邮件客户端）发起合并投票 | **≥ 72 小时**、**≥ 3 PMC `+1`**、无未解决 `-1` |
| 2. `[RESULT] [VOTE]` | PMC 成员 | `private@`：可选关闭提醒后，新发 `[RESULT] [VOTE]` 线程 | 标注 `PASSED and closed` + 投票链接 |
| 3. `INVITE` | PMC 成员 / Chair | **个人 `@apache.org` 邮箱**（`To: <候选人>`，`Cc: private@`） | 保留 A.1/A.2/A.3；**禁用** `lists.apache.org` 网页端 |
| 4. `ACCEPT` | 候选人 | 全部回复至 `private@`（说明 ICLA / Apache ID 状态） | 若漏了 `private@`，回信补 `Cc`（A.2 同步 `Cc` Chair） |
| 5. 建号与授权 | Chair/Member（`acreq`）+ PMC（`roster`） | `A.1` 有 ID → Roster；`A.2` 有 ICLA → `acreq.cgi`；`B` 无 ICLA → `secretary@` | `acreq.cgi` 仅 **Chair/Member**；Roster 任意 PMC |
| 6. `WELCOME` | PMC 成员 | `To: private@, <id>@apache.org` | 提醒在 `boxer` 绑定 GitHub（需 2FA） |
| 7. `[ANNOUNCE]` | **PMC** | `To: dev@hugegraph.apache.org` | 鼓励新 Committer 回复自我介绍 |
| 8. 治理信息同步 | 维护者 / PMC | [hugegraph-doc](https://github.com/apache/hugegraph-doc)：`github-map.json` + `community_roster.py refresh` | Whimsy 自动同步 LDAP 与 ASF 数据 |
{.wide .expand}

### 核心注意事项（避坑清单）

> [!WARNING]
> **最容易踩的三个坑：**
> 1. **在 `lists.apache.org` 网页端发 `INVITE`** — 网页端 `To:` 固定为 `private@hugegraph.apache.org`，候选人不在邮件组里根本收不到。`INVITE` 必须用个人 `@apache.org` 邮箱发（`To: <候选人邮箱>`，`Cc: private@hugegraph.apache.org`）。
> 2. **抄送或转发 ICLA 邮件/PDF** — ICLA 含个人隐私信息（PII：法定姓名、住址、签名），只能**单独发给 `secretary@apache.org`**，严禁抄送 `private@`、`dev@` 或提交至 GitHub。
> 3. **误以为普通 PMC 成员都能提 `acreq.cgi`** — `https://whimsy.apache.org/officers/acreq.cgi` 使用 `Basic realm="ASF Committers with extra karma"`，严格限定仅 **PMC Chair 或 ASF Member** 可访问提交。

1. **确认意愿并保密。**
   - 发起 `[VOTE]` 前，先私下确认候选人意愿。
   - `dev@hugegraph.apache.org` 发布 `[ANNOUNCE]` 前，PMC 与候选人均不得提前在社交平台/GitHub 公开。
2. **留意漏点 `Reply All`。**
   - 回信确认时确保 `Cc: private@hugegraph.apache.org` 留档。
   - 若为 **A.2 分支（已有 ICLA 无账号）**，在同一封回信里同时 `Cc` **PMC Chair** 并附上 `acreq.cgi` 信息。
3. **账号由谁申请（`acreq.cgi` 与 Secretary）。**
   - **新提交 ICLA（分支 B）**：ASF Secretary 在记录 ICLA 时会自动申请账号。
   - **已有 ICLA 但无账号（分支 A.2）**：请 **PMC Chair**（在 [Whimsy Committee Roster](https://whimsy.apache.org/roster/committee/hugegraph) 查看）或 **ASF Member** 通过 `https://whimsy.apache.org/officers/acreq.cgi` 提交建号申请。
   - 账号建好后，**任意** HugeGraph PMC 成员即可在 Whimsy Roster 将其加入 committers。
4. **`INVITE` 必须保留 A 段（A.1 / A.2 / A.3）**，避免已有 Apache ID 或 ICLA 的候选人重复签表。
5. **ICLA 签名与提交要求。**
   - **接受**：电子**手绘/图形签名**、**DocuSign**，或 **GPG 分离签名**（`gpg --armor --detach-sign icla.pdf` → 同一封邮件同时附上 `icla.pdf` 和 `icla.pdf.asc`，公钥上传至 `keyserver.ubuntu.com`）。
   - **不接受**：打字输入姓名（任何字体）、**打印后扫描**、邮寄、传真、压缩包或文件链接。
   - **发件邮箱**：须使用 ICLA 表单中填写的同一邮箱。
6. **纯文本与可读人名。** 给 ASF 邮件列表发信尽量使用**纯文本**，正文使用可读人名（如 `Simon Jay`），避免直接用 GitHub ID 或账号名。
7. **`[ANNOUNCE]` 由 PMC 发布**（发至 `dev@hugegraph.apache.org`），再鼓励新 Committer 回复自我介绍。
8. **同步更新文档与成员快照。** 流程变化或新增 Committer 后，及时同步本指南与官网 `data/community/roster.json`。

---

### 步骤 1：发起讨论、提名与投票（`[VOTE]`）

任何 HugeGraph PMC 成员均可直接在 `private@hugegraph.apache.org` 发起合并讨论与投票的 `[VOTE]` 线程。发起方式可在 **`lists.apache.org`（Pony Mail）网页端** 或 **个人邮箱（如绑定 `@apache.org` 的 Gmail）** 之间按个人习惯选择；但请注意网页版存在额外限制（例如 `To:` 锁定为当前邮件组、仅支持纯文本且不支持附件）。邮件中请附上贡献摘要、可验证链接及可选的候选人简介：

> [!EXAMPLE] 提名与投票邮件（`[VOTE]`）
> - **To:** `private@hugegraph.apache.org`
> - **Subject:** `[VOTE] xxx as a HugeGraph Committer`
>
> ```text {lineNos=false wrap=true}
> Hi all,
>
> I'd like to propose inviting xxx (https://github.com/<github-id>) to
> become a HugeGraph committer.
>
> [ Candidate's Contribution Summary ]
>
> Some of their notable contributions include:
>
> Core Features and Improvements:
> - Feature 1: [ PR/Issue Link ]
> - ...
>
> Testing, Documentation, and Release Preparation:
> - Item 1: [ PR/Issue Link ]
> - ...
>
> Besides code contributions, xxx has been actively reviewing PRs,
> investigating bugs, and participating in community discussions.
>
> Please share your thoughts and vote:
>
> [ ] +1: Invite xxx as a HugeGraph committer
> [ ] +0: No opinion
> [ ] -1: Do not invite xxx as a HugeGraph committer (please explain)
>
> This vote will remain open for at least 72 hours.
>
> My vote: +1
>
> Thanks,
> [Your Name]
>
> --------------------------------------------------
> (Optional) A short introduction from xxx:
> ...
> ```
{icon="fa-regular fa-envelope"}

**规则：** 仅当前 **PMC 成员** 的投票为 binding。开放 **≥ 72 小时**，满足 **≥ 3 票 binding `+1`** 且无未解决 `-1` 反对意见即通过。

> [!DETAILS]- 可选：单独 `[DISCUSS]` 线程（仅在需要提前对齐时使用）
> - **To:** `private@hugegraph.apache.org`
> - **Subject:** `[DISCUSS] xxx as a HugeGraph Committer Candidate`
>
> ```text {lineNos=false wrap=true}
> Hi all,
>
> I'd like to nominate xxx (https://github.com/<github-id>) as a HugeGraph committer.
>
> [ Contribution Summary & Reference Links ]
>
> Please share your thoughts before we start the formal vote.
>
> Thanks,
> [Your Name]
> ```

> [!DETAILS]- 常用贡献统计查询（GitHub Search 与邮件列表）
> 按需调整仓库列表（如增加 `repo:apache/hugegraph-toolchain`、`repo:apache/hugegraph-ai`、`repo:apache/hugegraph-computer`）与时间范围：
>
> - PR 提交数：`is:pr author:xxx repo:apache/hugegraph repo:apache/hugegraph-doc created:>2026-01-01 updated:<2026-12-31`
> - PR 合并数：`is:pr is:merged author:xxx repo:apache/hugegraph repo:apache/hugegraph-doc created:>2026-01-01 updated:<2026-12-31`
> - PR Review 数：`is:pr reviewed-by:xxx repo:apache/hugegraph repo:apache/hugegraph-doc created:>2026-01-01 updated:<2026-12-31`
> - PR 关联 Issue 数：`linked:issue involves:xxx repo:apache/hugegraph repo:apache/hugegraph-doc created:>2026-01-01 updated:<2026-12-31`
> - Issue 提交 / 参与 / 评论数：
>   - `type:issue author:xxx repo:apache/hugegraph repo:apache/hugegraph-doc created:>2026-01-01 updated:<2026-12-31`
>   - `type:issue involves:xxx repo:apache/hugegraph repo:apache/hugegraph-doc created:>2026-01-01 updated:<2026-12-31`
>   - `type:issue commenter:xxx repo:apache/hugegraph repo:apache/hugegraph-doc created:>2026-01-01 updated:<2026-12-31`
> - PR 评论数：`type:pr commenter:xxx repo:apache/hugegraph repo:apache/hugegraph-doc created:>2026-01-01 updated:<2026-12-31`
> - 代码贡献图：
>   - `https://github.com/apache/hugegraph/graphs/contributors?from=2026-01-01&to=2026-12-31&type=c`
>   - `https://github.com/apache/hugegraph-doc/graphs/contributors?from=2026-01-01&to=2026-12-31&type=c`
> - 邮件列表参与：`https://lists.apache.org/list?dev@hugegraph.apache.org:lte=12M:xxx`

---

### 步骤 2：关闭投票并公布结果（`[RESULT] [VOTE]`）

满足 **≥ 72 小时**、**≥ 3 票 binding `+1`** 且无未解决 `-1` 后：

{{< tabs >}}
{{< tab label="可选关闭提醒" >}}
> [!EXAMPLE] 关闭提醒（回复原 `[VOTE]` 线程）
> - **To:** `private@hugegraph.apache.org`
> - **Subject:** `Re: [VOTE] xxx as a HugeGraph Committer`
>
> ```text {lineNos=false wrap=true}
> Hi all,
>
> It looks like enough time has passed. I'll close this vote and send out
> the results shortly.
>
> Thanks,
> [Your Name]
> ```
{icon="fa-regular fa-envelope"}
{{< /tab >}}
{{< tab label="[RESULT] [VOTE]（必需）" >}}
> [!EXAMPLE] 投票结果邮件（新开线程）
> - **To:** `private@hugegraph.apache.org`
> - **Subject:** `[RESULT] [VOTE] xxx as a HugeGraph Committer`
>
> ```text {lineNos=false wrap=true}
> Hi all,
>
> The vote for xxx as a HugeGraph Committer has been open for over 72 hours,
> and it has PASSED and is closed now.
>
> The result is as follows:
>
> +1: <X> binding
> - Name 1
> - Name 2
> - Name 3
>
> +0: <X>
> -1: <X>
>
> Vote thread:
> https://lists.apache.org/thread/<vote-thread-id>
>
> I'm going to invite xxx to join us soon. Thanks for everyone's support!
>
> Best,
> [Your Name]
> ```
{icon="fa-regular fa-envelope"}
{{< /tab >}}
{{< /tabs >}}

*（请使用规范的 `https://lists.apache.org/thread/<id>` 链接。如有 `+0` 或 `-1` 票，请明确列出。）*

---

### 步骤 3：发送私密邀请邮件（`INVITE`）

请使用**个人 `@apache.org` 邮箱客户端**发送（不要使用 `lists.apache.org` 网页端）。模板同步自 ASF 最新官方模板（[committer-invite.txt](https://community.apache.org/templates/committer-invite.txt)）：

> [!EXAMPLE] 私密邀请邮件（`INVITE`）
> - **To:** `<candidate-email>`
> - **Cc:** `private@hugegraph.apache.org`
> - **Subject:** `Invitation to become HugeGraph committer: xxx`
>
> ```text {lineNos=false wrap=true}
> Hello xxx,
>
> The HugeGraph Project Management Committee (PMC) hereby offers you
> committer privileges to the project. These privileges are offered on
> the understanding that you'll use them reasonably and with common sense.
> We like to work on trust rather than unnecessary constraints.
>
> Being a committer enables you to more easily make changes without
> needing to go through the patch submission process.
>
> Being a committer does not require you to participate any more than you
> already do. It does tend to make one even more committed. You will
> probably find that you spend more time here.
>
> Of course, you can decline and instead remain as a contributor,
> participating as you do now.
>
> This personal invitation is a chance for you to accept or decline in
> private. Please let us know in reply to this message
> (private@hugegraph.apache.org) whether you accept or decline. Also,
> please refrain from sharing that you were invited before the official
> announcement by the PMC.
>
> If you accept, you will need an Apache account (id) with privileges.
> Please follow these instructions.
>
> A. If you already have an ICLA on file:
>
>     1. If you already have an Apache account, let us know your id and we
>     will grant you privileges on the project repositories.
>
>     2. If you have previously sent an ICLA, let us know the email
>     address and public name used on the ICLA and your preferred Apache
>     id, and we will request your account.
>
>     3. If the email address on the previously submitted ICLA is no
>     longer valid, let us know the email address and public name used on
>     the new ICLA, and your preferred Apache id. Continue to step B
>     below and file your new ICLA.
>
> Look to see if your preferred ID is already taken at
> https://people.apache.org/committer-index.html
>
> B. If there is not already an ICLA on file, you need to submit an ICLA:
>
>     1. Details of the ICLA and the forms are found through this link:
>     https://www.apache.org/licenses/#clas
>
>     2. Instructions for its completion and return to the Secretary of
>     the ASF are found at
>     https://www.apache.org/licenses/contributor-agreements.html#submitting
>
>     Do not copy the project or any other individual on your message to
>     Secretary, as the form contains Personally Identifiable Information
>     that should be kept private.
>
>     3. When you complete the ICLA form, be sure to include in the form
>     the Apache HugeGraph project and choose a unique Apache ID. Look to
>     see if your preferred ID is already taken at
>     https://people.apache.org/committer-index.html
>     This will allow the Secretary to notify the PMC when your ICLA has
>     been recorded.
>
> When recording of your ICLA is noted, you will receive a follow-up
> message with the next steps for establishing you as a committer.
>
> With the expectation of your acceptance, welcome!
>
> The Apache HugeGraph PMC
> ```
{icon="fa-regular fa-envelope"}

---

### 步骤 4：候选人接受邀请（`ACCEPT`）与签署 ICLA

候选人应使用 **全部回复**（Reply All）私下回复（确保抄送 `private@hugegraph.apache.org`）。若候选人仅单回了发起人，请在回信确认时手动补上 `Cc: private@hugegraph.apache.org` 留档：

{{< tabs >}}
{{< tab label="候选人接受回复" >}}
> [!EXAMPLE] 候选人接受邀请邮件
> - **To:** `<sender-email>`
> - **Cc:** `private@hugegraph.apache.org`
> - **Subject:** `Re: Invitation to become HugeGraph committer: xxx`
>
> ```text {lineNos=false wrap=true}
> Hello Apache HugeGraph PMC,
>
> I accept the invitation.
>
> Thanks to the Apache HugeGraph community for recognizing my work. I will
> continue to actively participate in Apache HugeGraph.
>
> [按实际情况保留一行：]
> - I already have an Apache ID: <apache-id>
> - I previously filed an ICLA on <YYYY-MM-DD> under <email> / <public name>, and my preferred Apache ID is <id>.
> - I have not filed an ICLA yet; I will submit it to secretary@apache.org shortly.
>
> xxx
> ```
{icon="fa-regular fa-envelope"}
{{< /tab >}}
{{< tab label="PMC 确认回复（A.1 / B）" >}}
> [!EXAMPLE] PMC 确认回复（A.1 / B）
> - **To:** `<candidate-email>`
> - **Cc:** `private@hugegraph.apache.org`
> - **Subject:** `Re: Invitation to become HugeGraph committer: xxx`
>
> ```text {lineNos=false wrap=true}
> Hi xxx,
>
> Welcome aboard! We're really happy to have you join us as a HugeGraph committer.
>
> I've copied private@hugegraph.apache.org here for our records. We'll follow up
> with the next steps once your Apache ID / ICLA is ready.
>
> Best,
> [Your Name]
> ```
{icon="fa-regular fa-envelope"}
{{< /tab >}}
{{< tab label="PMC 回信 + 请 Chair 提 acreq（A.2）" >}}
> [!EXAMPLE] PMC 确认回复 + 请 Chair 提 `acreq.cgi`（A.2）
> - **To:** `<candidate-email>`
> - **Cc:** `private@hugegraph.apache.org`, `<chair-id>@apache.org`
> - **Subject:** `Re: Invitation to become HugeGraph committer: xxx`
>
> ```text {lineNos=false wrap=true}
> Hi xxx,
>
> Welcome aboard! We're really happy to have you join us as a HugeGraph committer.
>
> Got your ICLA details (<YYYY-MM-DD>) and confirmed "<apache-id>" is available—no
> need to submit a new ICLA. I've copied private@hugegraph.apache.org and our PMC
> Chair ([Chair Name]) here so we can handle this in one thread.
>
> @[Chair Name]: Since the ICLA is already on file, please help submit the new
> account request here (requires PMC Chair / ASF Member karma):
> https://whimsy.apache.org/officers/acreq.cgi
>
> - Public name: xxx
> - Email: <icla-email>
> - ICLA date: <YYYY-MM-DD>
> - Requested Apache ID: <apache-id>
> - Project: hugegraph
> - Vote thread: https://lists.apache.org/thread/<vote-thread-id>
>
> Once the account is created, I'll add you to the committers roster and follow up
> with the next steps.
>
> Best,
> [Your Name]
> ```
{icon="fa-regular fa-envelope"}
{{< /tab >}}
{{< /tabs >}}

接受后，候选人可订阅 `dev@hugegraph.apache.org`（参考[订阅文档](https://hugegraph.apache.org/cn/docs/contribution-guidelines/subscribe/)）。

#### 签署并提交新 ICLA（仅分支 B）

1. 下载 [ICLA PDF](https://www.apache.org/licenses/icla.pdf)。
1. 全英文填写：**Full name**（名在前、姓在后，或勾选复选框）、**Public name**（填真实可读人名，不要填 ID 或昵称）、**Postal Address**（完整英文地址，精确到街道、楼栋、单元/门牌号）、**Country**、**E-mail**、唯一 **preferred Apache id(s)**（在 `https://people.apache.org/committer-index.html` 查重）、**notify project**（填 `Apache HugeGraph`）与 **Date**（`YYYY-MM-DD`）。
1. 签名须为电子**手绘/图形签名**、**DocuSign**，或 **GPG 分离签名**（`gpg --armor --detach-sign icla.pdf` 生成 `icla.pdf.asc`，并将公钥上传至 `keyserver.ubuntu.com`，**不要**把公钥发给 Apache）。**不接受直接打字输入姓名（无论字体）、打印后扫描、邮寄、传真、压缩包或文件链接。**
1. 须使用 **ICLA 中填写的邮箱地址**，**仅发送给 `secretary@apache.org`**（**严禁抄送 `private@`、`dev@` 或任何个人**）。附件放入 `icla.pdf`；如使用 GPG 签名，必须**在同一封邮件中同时附上 `icla.pdf` 和 `icla.pdf.asc`**。
{.steps}

> [!EXAMPLE] ICLA 提交邮件（切勿抄送他人）
> - **To:** `secretary@apache.org`
> - **Subject:** `ICLA Information`
> - **附件：** `icla.pdf` *（若使用 GPG 签名，需同时附上 `icla.pdf.asc`）*
>
> ```text {lineNos=false wrap=true}
> Hello Secretary,
>
> I have accepted the Apache HugeGraph PMC invitation to become a
> HugeGraph committer. Please find my signed ICLA attached.
>
> Thank you,
> xxx
> ```
{icon="fa-regular fa-envelope"}

> 完整提交规则见 [ASF 贡献者协议提交说明](https://www.apache.org/licenses/contributor-agreements.html#submitting)。

> [!DETAILS]- FAQ：ICLA 常见被退回原因
> - **`Postal Address` 不完整**：需写明街道、楼栋、单元/门牌号。
> - **`Public name` 无效**：须为真实可读人名，不要填 ID 或昵称。
> - **签名不符合要求**：打字输入姓名（任何字体）、打印后扫描，或使用 GPG 签名却漏附 `icla.pdf.asc`，都会被退回。
> - **发件邮箱不一致**：必须使用 ICLA 表单中填写的同一邮箱发送。

备案完成后，ASF Secretary 会回复候选人并通知 `private@hugegraph.apache.org`（若填写了 `preferred Apache id`，会一并代为申请账号）。

---

### 步骤 5：账号申请（`acreq`）与 Whimsy 授权（`CONFIG`）

按候选人情况选择对应分支：

{{< tabs >}}
{{< tab label="A.1：已有 Apache ID" >}}
无需申请 `acreq`。任意 HugeGraph PMC 成员打开 [Whimsy Committee Roster](https://whimsy.apache.org/roster/committee/hugegraph)，点击 **Add**，输入 `<apache-id>` 并添加为 Committer。
{{< /tab >}}
{{< tab label="A.2：已有 ICLA 无账号（需 Chair / Member）" >}}
通常已在步骤 4 的回信线程中一并抄送 PMC Chair 与 `private@` 申请。如需单独补发提醒，可使用以下模板：

> [!EXAMPLE] 单独申请 `acreq.cgi` 邮件
> - **To:** `<chair-id>@apache.org`
> - **Cc:** `private@hugegraph.apache.org`
> - **Subject:** `Request new ASF account for xxx (<apache-id>)`
>
> ```text {lineNos=false wrap=true}
> Hi [Chair Name],
>
> xxx has accepted our committer invitation, and their ICLA is already on
> file (<YYYY-MM-DD>), so their Apache ID needs to be requested separately
> via the Account Request Form rather than through Secretary ICLA filing.
>
> Please submit the new account request here (requires PMC Chair / ASF Member karma):
> https://whimsy.apache.org/officers/acreq.cgi
>
> - Public name: xxx
> - Email: <icla-email>
> - ICLA date: <YYYY-MM-DD>
> - Requested Apache ID: <apache-id> (verified available at committer-index.html)
> - Project: hugegraph
> - Vote thread: https://lists.apache.org/thread/<vote-thread-id>
>
> Once the account is created, I'll add them to the committers roster and
> send the welcome & announcement emails.
>
> Thanks,
> [Your Name]
> ```
{icon="fa-regular fa-envelope"}
{{< /tab >}}
{{< tab label="B：新提交 ICLA" >}}
等待：
1. `private@hugegraph.apache.org` 收到 Secretary 的 ICLA 入档回执
2. `root@apache.org` 发送 `[NOTICE] Account created: xxx (<apache-id>)`

然后任意 HugeGraph PMC 成员打开 [Whimsy Committee Roster](https://whimsy.apache.org/roster/committee/hugegraph)，点击 **Add**，将 `<apache-id>` 添加为 Committer。
{{< /tab >}}
{{< /tabs >}}

> [!NOTE]
> 在 [Whimsy Committee Roster](https://whimsy.apache.org/roster/committee/hugegraph) 可查看当前 HugeGraph PMC Chair。提交 `acreq.cgi` 前请先在 `https://people.apache.org/committer-index.html` 确认 ID 未被占用。

账号创建后，新 Committer 完成环境配置：

1. 重置/设置密码：[id.apache.org/reset/enter](https://id.apache.org/reset/enter)（新账号）。
1. 更新个人信息：`https://whimsy.apache.org/roster/committer/<apache-id>`。
1. 绑定 GitHub 账号：[gitbox.apache.org/boxer](https://gitbox.apache.org/boxer)（**需先开启 GitHub 2FA**）。
1. 确认 `<apache-id>` 已出现在 [Whimsy Committee Roster](https://whimsy.apache.org/roster/committee/hugegraph) 的 Committers 列表中，否则仓库写权限不会生效。
1. *（可选）* 申请免费 [JetBrains Apache 授权](https://www.jetbrains.com/shop/eform/apache)。
{.steps}

---

### 步骤 6：发送欢迎邮件（`WELCOME`）

基于 ASF [committer-welcome.txt](https://community.apache.org/templates/committer-welcome.txt)：

> [!EXAMPLE] 欢迎邮件（`WELCOME`）
> - **To:** `private@hugegraph.apache.org`, `<apache-id>@apache.org`
> - **Subject:** `Welcome, [First Name], New Committer!`
>
> ```text {lineNos=false wrap=true}
> Hello, xxx,
>
> As you know, the ASF Infrastructure has set up your committer account
> with the username `<apache-id>` and you have been added to the Apache
> HugeGraph committers roster.
>
> You will now be able to merge approved PRs on GitHub for this project.
> Please make sure you link your GitHub account with your ASF account
> (GitHub 2FA is required):
>   https://gitbox.apache.org/boxer
>
> You can manage your account settings at:
>   https://id.apache.org/
>
> The developer section of the website describes roles within the ASF and
> provides other resources:
>   https://www.apache.org/foundation/how-it-works.html
>   https://www.apache.org/dev/
>
> You now have expanded access to portions of the Whimsy toolset specific
> to committers:
>   https://whimsy.apache.org/
>
> As an ASF committer, participation in any ASF community requires
> adherence to the ASF Code of Conduct:
>   https://www.apache.org/foundation/policies/conduct.html
>
> Naturally, if you don't understand anything be sure to ask us on the
> dev@hugegraph.apache.org mailing list. Documentation is maintained by
> volunteers and can sometimes be out-of-date or incomplete - of course
> you can now help fix that!
>
> A PMC member will announce your election to the dev list, and we
> encourage you to introduce yourself there.
>
> [Your Name]
> On behalf of the Apache HugeGraph PMC
> ```
{icon="fa-regular fa-envelope"}

---

### 步骤 7：发布公开公告（`[ANNOUNCE]`）

由 **PMC**（通常是提名成员或 Chair）向 `dev@hugegraph.apache.org` 发送公告邮件，并鼓励新 Committer 回复进行自我介绍：

> [!EXAMPLE] 公开公告邮件（`[ANNOUNCE]`）
> - **To:** `dev@hugegraph.apache.org`
> - **Subject:** `[ANNOUNCE] New Committer: xxx`
>
> ```text {lineNos=false wrap=true}
> Hi everyone,
>
> The Project Management Committee (PMC) for Apache HugeGraph has invited
> xxx to become a committer and we are pleased to announce that they have
> accepted.
>
> xxx has been active in the HugeGraph community and contributed to ...
> (Optional) GitHub: https://github.com/<github-id>
>
> Please join us in welcoming xxx to their new role and responsibility in
> our project community!
>
> [Your Name]
> On behalf of the Apache HugeGraph PMC
> ```
{icon="fa-regular fa-envelope"}

---

### 步骤 8：更新治理信息与官网成员快照

在 [Whimsy Committee Roster](https://whimsy.apache.org/roster/committee/hugegraph) 添加后，LDAP 与 [HugeGraph 的 ASF Committee 页面](https://projects.apache.org/committee.html?hugegraph) 会自动同步。

同步更新 [apache/hugegraph-doc](https://github.com/apache/hugegraph-doc) 官网社区页面（[`/cn/community/`](https://hugegraph.apache.org/cn/community/)，参见 [scripts/community_roster.md](https://github.com/apache/hugegraph-doc/blob/master/scripts/community_roster.md)）：如需展示 GitHub 链接与头像，可先在 [data/community/github-map.json](https://github.com/apache/hugegraph-doc/blob/master/data/community/github-map.json) 中人工核对补充 `login` 与数字 `user_id`，再执行：

```bash {lineNos=false}
python3 scripts/community_roster.py refresh
python3 scripts/community_roster.py validate --warn-after-days 90
```

若 Whimsy 更新后 ASF 数据未自动同步，请按官方流程联系 Apache Community Development 或 ASF Infra 协助处理。

## 参考

1. https://community.apache.org/newcommitter.html（ASF 官方指南）
2. https://community.apache.org/templates/（ASF 官方邮件模板）
3. https://infra.apache.org/new-committers-guide.html
4. https://www.apache.org/dev/pmc.html#newcommitter
5. https://www.apache.org/licenses/contributor-agreements.html#submitting
6. https://www.apache.org/licenses/cla-faq.html#printer
7. https://people.apache.org/committer-index.html
