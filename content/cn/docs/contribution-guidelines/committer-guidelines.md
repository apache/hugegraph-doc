---
title: "Apache HugeGraph Committer 指南"
linkTitle: "Apache HugeGraph Committer 指南"
weight: 5
---

> 本文档定义了 Apache HugeGraph Committer 的推选要求、完整操作流程、常见注意事项与最新邮件模板，对齐 ASF 官方文档：https://community.apache.org/newcommitter.html 与官方模板：https://community.apache.org/templates/。
>
> Apache HugeGraph 已于 2026 年 1 月从 Apache Incubator 毕业。邮件与文档中请统一使用 **PMC** 和 **Apache HugeGraph**（**不要**再使用 `PPMC`、`(incubating)` 或 `incubator.apache.org` 链接）。

# 候选人要求

1. 候选人应遵守 [Apache Code of Conduct](https://www.apache.org/foundation/policies/conduct.html)。
2. PMC 成员将通过[邮件列表](https://lists.apache.org/list?dev@hugegraph.apache.org)、[issues](https://github.com/apache/hugegraph/issues)、[PRs](https://github.com/apache/hugegraph/pulls)、[官网文档](https://hugegraph.apache.org/cn/docs/)等渠道评估候选人的持续贡献与协作表现。
3. 评估要点包括：
   1. 与社区成员建设性合作的能力
   2. 指导/培养其他贡献者的能力
   3. 社区参与度
   4. 贡献程度与持续性
   5. 技术技能与判断力

# 推选流程

**推荐流程：**

**`[VOTE]`（讨论与投票合并） → `[RESULTS][VOTE]` → `INVITE` → `ACCEPT` → `ICLA / 建号 / Whimsy` → `WELCOME` → `[ANNOUNCE]` → 同步官网成员列表**

> 早期流程需要先发一封 `[DISCUSS]` 再发 `[VOTE]`，容易重复内容。毕业后的推荐做法是**直接发起一封 `[VOTE]` 邮件，将讨论与投票合并在同一个线程中**（在邮件中列出贡献汇总、链接，并可附带候选人简介）。独立的 `[DISCUSS]` 线程现为**可选**——仅在需要提前对齐或可能存在分歧时使用。

## 端到端速查表（人 / Agent 通用）

| 步骤 | 执行人 | 渠道 / 工具 | 操作内容 | 推进条件 |
| --- | --- | --- | --- | --- |
| 0. 意愿确认 | 提名 PMC 成员 | 私聊 / 私信 | 确认候选人愿意接受 Committer 提名 | 候选人私下同意 |
| 1. `[VOTE]` | 提名 PMC 成员 | `To: private@hugegraph.apache.org`（`lists.apache.org` 网页端或邮件客户端） | 直接发起合并讨论与投票的线程，附上贡献汇总与链接 | 开放 **≥ 72 小时**、**≥ 3 票 binding（PMC）`+1`**、无未解决 `-1` |
| 2. `[RESULTS][VOTE]` | 提名 PMC 成员 | `To: private@hugegraph.apache.org`（`lists.apache.org` 网页端或邮件客户端） | 可选：先在原 `[VOTE]` 线程回复“时间已够、即将关闭”；再新发 `[RESULTS][VOTE]` 并附投票线程链接 | 宣布 `PASSED and closed` |
| 3. `INVITE` | 提名 PMC 成员（或 Chair） | **个人 `@apache.org` 邮箱客户端**（`To: <候选人邮箱>`，`Cc: private@hugegraph.apache.org`） | 按最新 ASF 官方模板发送邀请（含已有 ICLA / Apache ID 分支） | **不要**用 `lists.apache.org` 网页端发送（其 `To:` 锁定为 `private@`） |
| 4. `ACCEPT` 与 ICLA | 候选人 | 私下回复 `private@hugegraph.apache.org`；如需新签 ICLA 则仅发 `secretary@apache.org` | 确认接受并说明现有 Apache ID / ICLA 状态，或提交新 ICLA | **严禁**把 ICLA 邮件或 PDF 抄送/转发到任何邮件组（含 PII 隐私） |
| 5. 开通账号与 Whimsy | ASF Infra + PMC 成员 / Chair | Whimsy（`https://whimsy.apache.org/roster/pmc/hugegraph`） | 账号就绪后加入 committers 列表（新账号需等 `[NOTICE] Account created`） | Apache ID 出现在 HugeGraph committers roster |
| 6. `WELCOME` | 提名 PMC 成员 | `To: private@hugegraph.apache.org, <apache-id>@apache.org` | 发送欢迎邮件，提醒在 `https://gitbox.apache.org/boxer` 绑定 GitHub（需开启 2FA） | 候选人完成 GitHub 绑定 |
| 7. `[ANNOUNCE]` | **PMC**（提名成员或 Chair） | `To: dev@hugegraph.apache.org` | 正式公开宣布新 Committer（鼓励候选人回复做自我介绍） | 公告邮件发出 |
| 8. 同步治理信息 | 维护者 / PMC 成员 | `apache/hugegraph-doc`（`scripts/community_roster.py`） | 核对 ASF Committee / Whimsy 数据，并按需刷新官网成员快照 | 官网信息保持最新 |

## 核心注意事项（避坑清单）

1. **先私下确认意愿。** 在 `private@hugegraph.apache.org` 发起 `[VOTE]` 前，先私下确认候选人愿意接受。
2. **正式 `[ANNOUNCE]` 前必须保密。** PMC 成员和候选人都不要在 `dev@` 正式公告前于社交平台、GitHub、博客等渠道提前公开。
3. **区分发信渠道：`INVITE` 不能用 `lists.apache.org` 网页端发。**
   - `[VOTE]`、关闭提醒、`[RESULTS][VOTE]` 发至 `private@hugegraph.apache.org`，可以直接用 `lists.apache.org` 网页端或个人邮件客户端。
   - **`INVITE` 必须使用个人 `@apache.org` 邮箱客户端发送**，主送 `To: <候选人邮箱>`，抄送 `Cc: private@hugegraph.apache.org`。`lists.apache.org` 网页端的 `To:` 固定为 `private@hugegraph.apache.org`，且候选人不在 `private@` 邮件组内，发过去本人收不到。
   - 邀请信**必须抄送 `private@hugegraph.apache.org`**，方便 PMC 留档并避免重复邀请。
4. **必须包含「已有 ICLA / 已有 Apache ID」分支（A.1 / A.2 / A.3）。** 参与过其他 ASF 项目的候选人可能已有 ICLA 或 Apache ID。旧模板漏掉 A 段，容易导致对方重复签表或不知下一步怎么办（如历史案例中已有账号的候选人被迫反问后续流程）。
5. **严禁抄送或转发 ICLA（保护 PII）。** ICLA 表单包含真实法定姓名、住址、签名等个人隐私信息，只能**单独发送给 `secretary@apache.org`**，绝对不要抄送/转发到 `private@hugegraph.apache.org`、`dev@hugegraph.apache.org` 或提交到 GitHub 仓库。
6. **ICLA 签名与提交要求（以 ASF 最新规则为准）。**
   - 接受：**PDF 手写/手绘签名**（电子笔或打印扫描），或 **GPG 分离签名**（`gpg --armor --detach-sign icla.pdf` 生成 `.asc` 并将公钥上传至公钥服务器）。
   - **不接受：** 直接打字使用花体字体、DocuSign、邮寄或传真。
7. **纯文本与可读人名。** 给 ASF 邮件列表发信尽量使用**纯文本**模式，避免在 `lists.apache.org` 中排版错乱；正文中使用可读人名（如 `Simon Jay`），避免直接用不易读的 ID 代指。
8. **清理毕业前遗留表述。** 统一使用 **PMC**、`Apache HugeGraph`、`Apache ID`，不要再沿用旧模板中的 `PPMC`、`(incubating)`、`SVN ID` 或 `incubator.apache.org` 链接。
9. **`[ANNOUNCE]` 由 PMC 发布，而不是候选人本人。** 完成账号与 Whimsy 授权后，由 PMC（通常是提名成员或 Chair）发 `[ANNOUNCE] New Committer: xxx` 到 `dev@hugegraph.apache.org`，再邀请候选人回复自我介绍。
10. **同步更新文档与成员快照。** 若 ASF 流程有变化或新增了 Committer，应同步更新本指南与官网 `roster.json`。

---

## 步骤 1：发起提名与投票（`[VOTE]`）

任何 HugeGraph PMC 成员均可在 `private@hugegraph.apache.org` 发起提名。直接在一封 `[VOTE]` 邮件中写清楚候选人的贡献摘要、可验证链接，并可选附上候选人的简短自我介绍。

```text
To: private@hugegraph.apache.org
Subject: [VOTE] xxx as a HugeGraph Committer

Hi all,

I'd like to propose inviting xxx (https://github.com/<github-id>) to
become a HugeGraph committer.

[ Candidate's Contribution Summary ]

Some of their notable contributions include:

Core Features and Improvements:
- Feature 1: [ PR/Issue Link ]
- ...

Testing, Documentation, and Release Preparation:
- Item 1: [ PR/Issue Link ]
- ...

Besides code contributions, xxx has been actively reviewing PRs,
investigating bugs, and participating in community discussions.

Please share your thoughts and vote:

[ ] +1: Invite xxx as a HugeGraph committer
[ ] +0: No opinion
[ ] -1: Do not invite xxx as a HugeGraph committer (please explain)

This vote will remain open for at least 72 hours.

My vote: +1

Thanks,
[Your Name]

--------------------------------------------------
(Optional) A short introduction from xxx:
...
```

**投票规则：**
- 仅当前 **PMC 成员** 的投票为 binding。
- 投票期**至少 72 小时**（遇节假日或跨时区可适当延长）。
- 需满足 **≥ 3 票 binding `+1`** 且无未解决的 `-1` 反对意见。
- 如果提名较敏感或需要提前对齐，仍可按需先发一封独立的 `[DISCUSS] xxx as a HugeGraph Committer Candidate` 到 `private@hugegraph.apache.org`，再发起 `[VOTE]`。

### 常用贡献统计查询

可通过 [GitHub Search](https://github.com/search) 收集可验证链接（按需调整仓库列表与时间范围，如增加 `repo:apache/hugegraph-toolchain`、`repo:apache/hugegraph-ai`、`repo:apache/hugegraph-computer`）：

- PR 提交数：
  - `is:pr author:xxx repo:apache/hugegraph repo:apache/hugegraph-doc created:>2026-01-01 updated:<2026-12-31`
- PR 合并数：
  - `is:pr is:merged author:xxx repo:apache/hugegraph repo:apache/hugegraph-doc created:>2026-01-01 updated:<2026-12-31`
- PR Review 数：
  - `is:pr reviewed-by:xxx repo:apache/hugegraph repo:apache/hugegraph-doc created:>2026-01-01 updated:<2026-12-31`
- PR 关联 Issue 数：
  - `linked:issue involves:xxx repo:apache/hugegraph repo:apache/hugegraph-doc created:>2026-01-01 updated:<2026-12-31`
- Issue 提交 / 参与 / 评论数：
  - `type:issue author:xxx repo:apache/hugegraph repo:apache/hugegraph-doc created:>2026-01-01 updated:<2026-12-31`
  - `type:issue involves:xxx repo:apache/hugegraph repo:apache/hugegraph-doc created:>2026-01-01 updated:<2026-12-31`
  - `type:issue commenter:xxx repo:apache/hugegraph repo:apache/hugegraph-doc created:>2026-01-01 updated:<2026-12-31`
- PR 评论数：
  - `type:pr commenter:xxx repo:apache/hugegraph repo:apache/hugegraph-doc created:>2026-01-01 updated:<2026-12-31`
- 代码贡献图：
  - `https://github.com/apache/hugegraph/graphs/contributors?from=2026-01-01&to=2026-12-31&type=c`
  - `https://github.com/apache/hugegraph-doc/graphs/contributors?from=2026-01-01&to=2026-12-31&type=c`
- 邮件列表参与：
  - `https://lists.apache.org/list?dev@hugegraph.apache.org:lte=12M:xxx`

---

## 步骤 2：关闭投票并公布结果（`[RESULTS][VOTE]`）

满足至少 72 小时、≥ 3 票 binding `+1` 且无未解决 `-1` 后：

1. *（可选礼貌步骤）* 在原 `[VOTE]` 线程回复一句，说明时间已足够、即将关闭并公布结果：
   ```text
   Hi all,

   It looks like enough time has passed. I'll close this vote and send out
   the results shortly.

   Thanks,
   [Your Name]
   ```
2. 在 `private@hugegraph.apache.org` **新开线程**发布投票结果，并附上规范的投票链接（`https://lists.apache.org/thread/<id>`）：

```text
To: private@hugegraph.apache.org
Subject: [RESULTS][VOTE] xxx as a HugeGraph Committer

Hi all,

The vote for xxx as a HugeGraph Committer has been open for over 72 hours,
and it has PASSED and is closed now.

The result is as follows:

X PMC +1 Votes:
- Name 1
- Name 2
- Name 3

No +0 or -1 votes.

Vote thread:
https://lists.apache.org/thread/<vote-thread-id>

I'm going to invite xxx to join us soon. Thanks for everyone's support!

Best,
[Your Name]
```

*（如果存在 `+0`、`-1` 或 non-binding 票，请明确区分 binding / non-binding 并列出统计结果。）*

---

## 步骤 3：发送私密邀请邮件（`INVITE`）

> **重要：** 此邮件必须从你的**个人 `@apache.org` 邮箱客户端**发出，**不要**使用 `lists.apache.org` 网页端（其 `To:` 锁定为 `private@hugegraph.apache.org`）。务必主送 `To: <候选人邮箱>`，抄送 `Cc: private@hugegraph.apache.org`。

以下模板同步自 ASF 最新官方模板（[committer-invite.txt](https://community.apache.org/templates/committer-invite.txt)）：

```text
To: <candidate-email>
Cc: private@hugegraph.apache.org
Subject: Invitation to become HugeGraph committer: xxx

Hello xxx,

The HugeGraph Project Management Committee (PMC) hereby offers you
committer privileges to the project. These privileges are offered on
the understanding that you'll use them reasonably and with common sense.
We like to work on trust rather than unnecessary constraints.

Being a committer enables you to more easily make changes without
needing to go through the patch submission process.

Being a committer does not require you to participate any more than you
already do. It does tend to make one even more committed. You will
probably find that you spend more time here.

Of course, you can decline and instead remain as a contributor,
participating as you do now.

This personal invitation is a chance for you to accept or decline in
private. Please let us know in reply to this message
(private@hugegraph.apache.org) whether you accept or decline. Also,
please refrain from sharing that you were invited before the official
announcement by the PMC.

If you accept, you will need an Apache account (id) with privileges.
Please follow these instructions.

A. If you already have an ICLA on file:

    1. If you already have an Apache account, let us know your id and we
    will grant you privileges on the project repositories.

    2. If you have previously sent an ICLA, let us know the email
    address and public name used on the ICLA and your preferred Apache
    id, and we will request your account.

    3. If the email address on the previously submitted ICLA is no
    longer valid, let us know the email address and public name used on
    the new ICLA, and your preferred Apache id. Continue to step B
    below and file your new ICLA.

Look to see if your preferred ID is already taken at
https://people.apache.org/committer-index.html

B. If there is not already an ICLA on file, you need to submit an ICLA:

    1. Details of the ICLA and the forms are found through this link:
    https://www.apache.org/licenses/#clas

    2. Instructions for its completion and return to the Secretary of
    the ASF are found at
    https://www.apache.org/licenses/contributor-agreements.html#submitting

    Do not copy the project or any other individual on your message to
    Secretary, as the form contains Personally Identifiable Information
    that should be kept private.

    3. When you complete the ICLA form, be sure to include in the form
    the Apache HugeGraph project and choose a unique Apache ID. Look to
    see if your preferred ID is already taken at
    https://people.apache.org/committer-index.html
    This will allow the Secretary to notify the PMC when your ICLA has
    been recorded.

When recording of your ICLA is noted, you will receive a follow-up
message with the next steps for establishing you as a committer.

With the expectation of your acceptance, welcome!

The Apache HugeGraph PMC
```

---

## 步骤 4：候选人接受邀请（`ACCEPT`）与签署 ICLA

候选人应选择**全部回复（Reply All）**私下回复接受或婉拒（确保抄送 `private@hugegraph.apache.org`）：

```text
To: <sender-email>
Cc: private@hugegraph.apache.org
Subject: Re: Invitation to become HugeGraph committer: xxx

Hello Apache HugeGraph PMC,

I accept the invitation.

Thanks to the Apache HugeGraph community for recognizing my work. I will
continue to actively participate in Apache HugeGraph.

[按实际情况保留一行：]
- I already have an Apache ID: <apache-id>
- I previously filed an ICLA under <email> / <public name>, and my preferred Apache ID is <id>.
- I have not filed an ICLA yet; I will submit it to secretary@apache.org shortly.

xxx
```

接受后，候选人可订阅 `dev@hugegraph.apache.org`（参考[订阅文档](https://hugegraph.apache.org/cn/docs/contribution-guidelines/subscribe/)）。

### 签署并提交新 ICLA（仅当尚未备案时）

1. 下载 [ICLA PDF](https://www.apache.org/licenses/icla.pdf)。
2. 全部使用英文填写：
   1. **Full name**：名在前、姓在后（如姓在前需勾选对应复选框）。
   2. **Public name**：可选（默认同 `Full name`）。
   3. **Postal Address**：完整英文街道地址（从小到大）。
   4. **Country**：所在国家英文名称。
   5. **E-mail**：建议与邀请邮件一致。
   6. **preferred Apache id(s)**：在 https://people.apache.org/committer-index.html 确认未被占用的 **Apache ID**。
   7. **notify project**：填写 `Apache HugeGraph`。
   8. **Signature**：必须为 **PDF 工具手写/手绘签名**（打印签字扫描亦可），或使用 **GPG 分离签名**（`gpg --armor --detach-sign icla.pdf` 生成 `.asc` 并上传公钥至公钥服务器）。**不接受纯打字花体字体或 DocuSign。**
   9. **Date**：格式 `YYYY-MM-DD`。
3. 将签名后的文件（如 `姓名拼音-icla.pdf`）作为附件，**仅发送给 `secretary@apache.org`**。**严禁抄送 `private@hugegraph.apache.org`、`dev@hugegraph.apache.org` 或任何个人。**（不再接受邮寄和传真。）

```text
To: secretary@apache.org
Subject: ICLA Information

Hello Secretary,

I have accepted the Apache HugeGraph PMC invitation to become a
HugeGraph committer. Please find my signed ICLA attached.

Thank you,
xxx
```

> ASF 官方提交说明：https://www.apache.org/licenses/contributor-agreements.html#submitting
> HugeGraph 历史常见问题：https://github.com/apache/hugegraph/issues/1732

备案完成后，ASF Secretary 会回复候选人并通知 `private@hugegraph.apache.org`：

```text
Dear xxx,

This message acknowledges receipt of your ICLA, which has been filed in
the Apache Software Foundation records.

Your account (with id <apache-id>) has been requested for you and you
should receive email with next steps within the next few days (this
process can take up to a week).

Please refer to https://www.apache.org/foundation/how-it-works.html#developers
for more information about roles at Apache.
```

---

## 步骤 5：账号配置与 Whimsy 授权（`CONFIG`）

按候选人情况走对应分支：

1. **已有 Apache ID**：PMC 成员 / Chair 直接在 [Whimsy PMC Roster](https://whimsy.apache.org/roster/pmc/hugegraph) 将其加入 committers 组。
2. **已有 ICLA 但无账号**：PMC 发起建号申请，等待 `private@hugegraph.apache.org` 收到 `[NOTICE] Account created: name (id)` 后，在 Whimsy 加入 committers 组。
3. **新提交 ICLA**：等待 Secretary 入档回执及 `root@apache.org` 的账号创建通知，再在 Whimsy 加入 committers 组。

新 Committer 完成环境配置：

1. 重置/设置密码：https://id.apache.org/reset/enter（新账号）。
2. 更新个人信息：https://whimsy.apache.org/roster/committer/<apache-id>。
3. 绑定 GitHub 账号：https://gitbox.apache.org/boxer（**需先开启 GitHub 2FA**）。
4. **确认 PMC 成员 / Chair 已在 [Whimsy PMC Roster](https://whimsy.apache.org/roster/pmc/hugegraph) 添加 `<apache-id>`**，否则 GitHub 仓库写权限不会生效。
5. *（可选）* 使用 Apache 账号[申请](https://www.jetbrains.com/shop/eform/apache)免费 JetBrains 全家桶授权。

---

## 步骤 6：发送欢迎邮件（`WELCOME`）

账号就绪并加入 Whimsy committers 列表后，由 PMC 发送欢迎邮件（基于 ASF [committer-welcome.txt](https://community.apache.org/templates/committer-welcome.txt)，已移除过时的 Incubator 与 SVN 段落）：

```text
To: private@hugegraph.apache.org, <apache-id>@apache.org
Subject: Welcome, [First Name], New Committer!

Hello, xxx,

As you know, the ASF Infrastructure has set up your committer account
with the username `<apache-id>` and you have been added to the Apache
HugeGraph committers roster.

You will now be able to merge approved PRs on GitHub for this project.
Please make sure you link your GitHub account with your ASF account
(GitHub 2FA is required):
  https://gitbox.apache.org/boxer

You can manage your account settings at:
  https://id.apache.org/

The developer section of the website describes roles within the ASF and
provides other resources:
  https://www.apache.org/foundation/how-it-works.html
  https://www.apache.org/dev/

You now have expanded access to portions of the Whimsy toolset specific
to committers:
  https://whimsy.apache.org/

As an ASF committer, participation in any ASF community requires
adherence to the ASF Code of Conduct:
  https://www.apache.org/foundation/policies/conduct.html

Naturally, if you don't understand anything be sure to ask us on the
dev@hugegraph.apache.org mailing list. Documentation is maintained by
volunteers and can sometimes be out-of-date or incomplete - of course
you can now help fix that!

A PMC member will announce your election to the dev list, and we
encourage you to introduce yourself there.

[Your Name]
On behalf of the Apache HugeGraph PMC
```

---

## 步骤 7：发布公开公告（`[ANNOUNCE]`）

由 **PMC**（通常是提名成员或 Chair）向 `dev@hugegraph.apache.org` 发送公告邮件，并鼓励新 Committer 回复进行自我介绍：

```text
To: dev@hugegraph.apache.org
Subject: [ANNOUNCE] New Committer: xxx

Hi everyone,

The Project Management Committee (PMC) for Apache HugeGraph has invited
xxx to become a committer and we are pleased to announce that they have
accepted.

xxx has been active in the HugeGraph community and contributed to ...
(Optional) GitHub: https://github.com/<github-id>

Please join us in welcoming xxx to their new role and responsibility in
our project community!

[Your Name]
On behalf of the Apache HugeGraph PMC
```

---

## 步骤 8：更新治理信息与官网成员快照

Apache HugeGraph 已于 2026 年 1 月毕业，治理信息不再通过 Incubator clutch 页面维护，而是通过 ASF committee/project 数据维护：

- [HugeGraph 的 ASF Committee 页面](https://projects.apache.org/committee.html?hugegraph)
- [Whimsy PMC roster 页面](https://whimsy.apache.org/roster/pmc/hugegraph)

刷新官网社区成员快照（参见 `scripts/community_roster.md`）：

```bash
python3 scripts/community_roster.py refresh
python3 scripts/community_roster.py validate --warn-after-days 90
```

若 Whimsy 更新后 ASF 数据未自动同步，请按官方流程联系 Apache Community Development 或 ASF Infra 协助处理。

# 参考

1. https://community.apache.org/newcommitter.html（ASF 官方指南）
2. https://community.apache.org/templates/（ASF 官方邮件模板）
3. https://infra.apache.org/new-committers-guide.html
4. https://www.apache.org/dev/pmc.html#newcommitter
5. https://www.apache.org/licenses/contributor-agreements.html#submitting
6. https://www.apache.org/licenses/cla-faq.html#printer
7. https://people.apache.org/committer-index.html
8. https://github.com/apache/hugegraph/issues/1732（HugeGraph ICLA 常见问题）
