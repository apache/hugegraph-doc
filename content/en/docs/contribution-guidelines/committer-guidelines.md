---
title: "Apache HugeGraph Committer Guide"
linkTitle: "Apache HugeGraph Committer Guide"
weight: 5
---

> [!IMPORTANT]
> Apache HugeGraph graduated from the Apache Incubator in January 2026. Use **PMC**, **Apache HugeGraph**, and **Apache ID** in emails and docs. Official ASF references: [Adding Committers](https://community.apache.org/newcommitter.html) and [Email Templates](https://community.apache.org/templates/).

## Candidate Requirements

1. Candidates must adhere to the [Apache Code of Conduct](https://www.apache.org/foundation/policies/conduct.html).
2. PMC members evaluate candidates' interactions and sustained contributions across [mailing lists](https://lists.apache.org/list?dev@hugegraph.apache.org), [issues](https://github.com/apache/hugegraph/issues), [pull requests](https://github.com/apache/hugegraph/pulls), and [official documentation](https://hugegraph.apache.org/docs).
3. Evaluation criteria for potential committers include:
   1. Ability to collaborate constructively with community members
   2. Mentorship capabilities
   3. **Community involvement (important)**
   4. Level and consistency of contributions
   5. Technical skills and judgment
4. Candidates should generally have been actively participating in the community for **more than 6 months**, or independently own at least one major module.

## Nomination Process

> [!TIP]
> **To streamline the process and follow current community practice, discussion and voting are combined into a single `[VOTE]` thread.** You no longer need to send a separate `[DISCUSS]` thread before `[VOTE]`—include the contribution summary, links, and optional candidate intro directly in the `[VOTE]` email. A separate `[DISCUSS]` thread is optional when extra pre-alignment is useful.

**Prerequisite:** Confirm privately with the candidate that they are willing to accept before starting Step 1.

### End-to-End Quick Checklist

| Step | Owner | Channel & Action | Key Rule / Gate |
| --- | --- | --- | --- |
| 1. `[VOTE]` | PMC member | `private@` (`lists.apache.org` or mail client): combined discussion + vote | **≥ 72h**, **≥ 3 PMC `+1`**, no unresolved `-1` |
| 2. `[RESULT] [VOTE]` | PMC member | `private@`: optional closing reply, then new `[RESULT] [VOTE]` thread | Mark `PASSED and closed` + vote link |
| 3. `INVITE` | PMC member / Chair | **Personal `@apache.org` mail** (`To: <candidate>`, `Cc: private@`) | Include A.1/A.2/A.3; do **not** use `lists.apache.org` UI |
| 4. `ACCEPT` | Candidate | Reply All to `private@` (report existing ICLA / Apache ID) | If `private@` dropped, CC it (and Chair for A.2) |
| 5. Account & Roster | Chair/Member (`acreq`) + PMC (`roster`) | `A.1` has ID → Roster; `A.2` has ICLA → `acreq.cgi`; `B` no ICLA → `secretary@` | `acreq.cgi`: **Chair/Member only**; Roster: any PMC |
| 6. `WELCOME` | PMC member | `To: private@, <id>@apache.org` | Remind GitHub link at `boxer` (2FA required) |
| 7. `[ANNOUNCE]` | **PMC** | `To: dev@hugegraph.apache.org` | Candidate replies to introduce themselves |
| 8. Governance Sync | Maintainer / PMC | [hugegraph-doc](https://github.com/apache/hugegraph-doc): `github-map.json` + `community_roster.py refresh` | Whimsy syncs LDAP & ASF data automatically |
{.wide .expand}

### Key Rules & Common Pitfalls

> [!WARNING]
> **Three common mistakes to avoid:**
> 1. **Sending `INVITE` via the `lists.apache.org` web UI** — its `To:` field is locked to `private@hugegraph.apache.org`, and the candidate is not subscribed to `private@`. Always send `INVITE` from a personal `@apache.org` mail client (`To: <candidate-email>`, `Cc: private@hugegraph.apache.org`).
> 2. **CC'ing or forwarding ICLA emails/PDFs** — ICLAs contain PII (legal name, address, signature). They must be sent **solely** to `secretary@apache.org`, never to `private@`, `dev@`, or GitHub.
> 3. **Assuming any PMC member can submit `acreq.cgi`** — `https://whimsy.apache.org/officers/acreq.cgi` enforces `Basic realm="ASF Committers with extra karma"` and is restricted to **PMC Chairs and ASF Members**.

1. **Consent & confidentiality.**
   - Confirm privately with the candidate before posting `[VOTE]`.
   - Do not announce publicly (social media, GitHub, blogs) before the official `[ANNOUNCE]` on `dev@hugegraph.apache.org`.
2. **Watch for missing `Reply All`.**
   - Always ensure `private@hugegraph.apache.org` is CC'd in your acknowledgment reply so the acceptance is archived.
   - For **branch A.2 (ICLA on file, no Apache ID)**, also CC the **PMC Chair** with `acreq.cgi` details in that same reply.
3. **Who requests a new account (`acreq.cgi` vs. Secretary).**
   - **New ICLA submission (branch B):** the ASF Secretary records the ICLA and requests the account automatically.
   - **ICLA on file, no Apache ID (branch A.2):** ask the **PMC Chair** (see [Whimsy Committee Roster](https://whimsy.apache.org/roster/committee/hugegraph)) or an **ASF Member** to submit `https://whimsy.apache.org/officers/acreq.cgi`.
   - Once created, **any** HugeGraph PMC member can add the ID in Whimsy Roster.
4. **Always include Section A (A.1 / A.2 / A.3) in `INVITE`** so contributors to other ASF projects do not file a redundant ICLA.
5. **ICLA signature & submission rules.**
   - **Accepted:** electronic hand-drawn/graphic signature, **DocuSign**, or **GPG detached signature** (`gpg --armor --detach-sign icla.pdf` → attach **both** `icla.pdf` and `icla.pdf.asc`; upload public key to `keyserver.ubuntu.com`).
   - **Not accepted:** typing your name (any font), **printing and scanning**, postal mail, fax, zip archives, or links to files.
   - **Sender:** use the exact email address listed inside the ICLA.
6. **Plain text & readable names.** Prefer **plain text** for ASF mailing lists and use readable names (e.g., `Simon Jay`) instead of raw GitHub IDs or usernames (e.g., `simon321`).
7. **Who sends `[ANNOUNCE]`.** The **PMC** posts `[ANNOUNCE] New Committer: xxx` to `dev@hugegraph.apache.org`; the new committer replies to introduce themselves.
8. **Keep docs & roster current.** Sync `data/community/roster.json` after Whimsy updates, and update this guide when ASF procedures change.

---

### Step 1: Start Discussion, Nomination & Vote (`[VOTE]`)

Any HugeGraph PMC member can initiate a committer nomination directly on `private@hugegraph.apache.org`. You can send it via either the **`lists.apache.org` (Pony Mail) web UI** or a **personal email client** (e.g., Gmail configured with your `@apache.org` address)—choose whichever you prefer, but note that the web UI has extra restrictions (e.g., `To:` is locked to the mailing list, plain-text only, and no attachments). Include the candidate's contribution summary, verifiable links, and (optionally) a brief self-introduction.

> [!EXAMPLE] Nomination & Vote Email (`[VOTE]`)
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

**Rules:** Only current **PMC members'** votes are binding. Keep open **≥ 72 hours**; passing requires **≥ 3 binding `+1` votes** and no unresolved `-1` veto.

> [!DETAILS]- Optional: separate `[DISCUSS]` thread (only when extra pre-alignment is needed)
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

> [!DETAILS]- Helpful GitHub Search & mailing list queries for gathering contributions
> Adjust the repositories (e.g., `repo:apache/hugegraph-toolchain`, `repo:apache/hugegraph-ai`, `repo:apache/hugegraph-computer`) and date range:
>
> - PRs authored: `is:pr author:xxx repo:apache/hugegraph repo:apache/hugegraph-doc created:>2026-01-01 updated:<2026-12-31`
> - PRs merged: `is:pr is:merged author:xxx repo:apache/hugegraph repo:apache/hugegraph-doc created:>2026-01-01 updated:<2026-12-31`
> - PRs reviewed: `is:pr reviewed-by:xxx repo:apache/hugegraph repo:apache/hugegraph-doc created:>2026-01-01 updated:<2026-12-31`
> - PRs linked to issues: `linked:issue involves:xxx repo:apache/hugegraph repo:apache/hugegraph-doc created:>2026-01-01 updated:<2026-12-31`
> - Issues authored / involved / commented:
>   - `type:issue author:xxx repo:apache/hugegraph repo:apache/hugegraph-doc created:>2026-01-01 updated:<2026-12-31`
>   - `type:issue involves:xxx repo:apache/hugegraph repo:apache/hugegraph-doc created:>2026-01-01 updated:<2026-12-31`
>   - `type:issue commenter:xxx repo:apache/hugegraph repo:apache/hugegraph-doc created:>2026-01-01 updated:<2026-12-31`
> - PR comments: `type:pr commenter:xxx repo:apache/hugegraph repo:apache/hugegraph-doc created:>2026-01-01 updated:<2026-12-31`
> - Contributor graphs:
>   - `https://github.com/apache/hugegraph/graphs/contributors?from=2026-01-01&to=2026-12-31&type=c`
>   - `https://github.com/apache/hugegraph-doc/graphs/contributors?from=2026-01-01&to=2026-12-31&type=c`
> - Mailing list participation: `https://lists.apache.org/list?dev@hugegraph.apache.org:lte=12M:xxx`

---

### Step 2: Close Vote & Announce Results (`[RESULT] [VOTE]`)

Once **≥ 72 hours** have passed with **≥ 3 binding `+1` votes** and no unresolved `-1`:

{{< tabs >}}
{{< tab label="Optional Closing Reply" >}}
> [!EXAMPLE] Closing Reminder (reply to original `[VOTE]` thread)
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
{{< tab label="[RESULT] [VOTE] (Required)" >}}
> [!EXAMPLE] Vote Results Email (start a new thread)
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

*(Use the canonical `https://lists.apache.org/thread/<id>` permalink. If there were `+0` or `-1` votes, list their counts clearly.)*

---

### Step 3: Send Private Invitation Email (`INVITE`)

Send from your **personal `@apache.org` mail client** (not `lists.apache.org` web UI). Matches the official ASF template ([committer-invite.txt](https://community.apache.org/templates/committer-invite.txt)):

> [!EXAMPLE] Private Invitation Email (`INVITE`)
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

### Step 4: Candidate Acceptance (`ACCEPT`) & ICLA

The candidate replies privately using **Reply All** (so `private@hugegraph.apache.org` is copied). If they reply only to you, include `Cc: private@hugegraph.apache.org` when acknowledging their acceptance.

{{< tabs >}}
{{< tab label="Candidate Acceptance Reply" >}}
> [!EXAMPLE] Candidate Acceptance Email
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
> [Keep the matching line:]
> - I already have an Apache ID: <apache-id>
> - I previously filed an ICLA on <YYYY-MM-DD> under <email> / <public name>, and my preferred Apache ID is <id>.
> - I have not filed an ICLA yet; I will submit it to secretary@apache.org shortly.
>
> xxx
> ```
{icon="fa-regular fa-envelope"}
{{< /tab >}}
{{< tab label="PMC Reply (A.1 / B)" >}}
> [!EXAMPLE] PMC Acknowledgment (A.1 / B)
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
{{< tab label="PMC Reply + Chair acreq (A.2)" >}}
> [!EXAMPLE] PMC Acknowledgment + Chair `acreq.cgi` Request (A.2)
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

After accepting, the candidate should subscribe to `dev@hugegraph.apache.org` (see [subscription guide](https://hugegraph.apache.org/docs/contribution-guidelines/subscribe/)).

#### Submitting a New ICLA (Branch B only)

1. Download the [ICLA PDF](https://www.apache.org/licenses/icla.pdf).
1. Fill in all fields in English: **Full name** (given then family name, or check box if reversed), **Public name** (use a real readable name—never a user ID or nickname), **Postal Address** (full street address including street, building, and unit/apartment number), **Country**, **E-mail**, unique **preferred Apache id(s)** (check `https://people.apache.org/committer-index.html`), **notify project** (`Apache HugeGraph`), and **Date** (`YYYY-MM-DD`).
1. Sign electronically using a **hand-drawn/graphic signature**, **DocuSign**, or a **GPG detached signature** (`gpg --armor --detach-sign icla.pdf` → `icla.pdf.asc`, with the public key uploaded to `keyserver.ubuntu.com`—do **not** email your public key). **Typing your name (any font), printing and scanning, postal mail, fax, zip archives, and links to files are not accepted.**
1. Email from the **exact email address listed in the ICLA**, solely to `secretary@apache.org` (**do NOT CC `private@`, `dev@`, or any individual**). Attach `icla.pdf`—and for the GPG option, attach **both** `icla.pdf` **and** `icla.pdf.asc` in the same email.
{.steps}

> [!EXAMPLE] ICLA Submission Email (no CC)
> - **To:** `secretary@apache.org`
> - **Subject:** `ICLA Information`
> - **Attachments:** `icla.pdf` *(plus `icla.pdf.asc` if GPG-signed)*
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

> See the [ASF contributor agreement submission guide](https://www.apache.org/licenses/contributor-agreements.html#submitting) for complete rules.

> [!DETAILS]- FAQ: Common ICLA rejection reasons
> - **Incomplete `Postal Address`:** Must include street, building, and unit/apartment number.
> - **Invalid `Public name`:** Must be a real readable name, not a user ID or nickname.
> - **Invalid signature:** Typing your name in any font, printing/scanning, or omitting the matching `icla.pdf.asc` for GPG submissions will be rejected.
> - **Mismatched sender address:** Send the email from the exact address listed inside the ICLA form.

When recorded, the ASF Secretary replies to the candidate and notifies `private@hugegraph.apache.org` (and requests the new account automatically when `preferred Apache id` was supplied).

---

### Step 5: Account Creation (`acreq`) & Whimsy Roster (`CONFIG`)

Pick the tab matching the candidate's ICLA/ID status:

{{< tabs >}}
{{< tab label="A.1: Already has Apache ID" >}}
No `acreq` needed. Any HugeGraph PMC member opens [Whimsy Committee Roster](https://whimsy.apache.org/roster/committee/hugegraph), clicks **Add**, enters `<apache-id>`, and adds them as a Committer.
{{< /tab >}}
{{< tab label="A.2: ICLA on file, no ID (Chair / Member)" >}}
Normally already requested in the Step 4 reply thread (`Cc: private@, <chair-id>@apache.org`). If a separate follow-up email is needed:

> [!EXAMPLE] Separate `acreq.cgi` Request Email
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
{{< tab label="B: New ICLA submitted" >}}
Wait for:
1. Secretary ICLA receipt email on `private@hugegraph.apache.org`
2. `[NOTICE] Account created: xxx (<apache-id>)` from `root@apache.org`

Then any HugeGraph PMC member opens [Whimsy Committee Roster](https://whimsy.apache.org/roster/committee/hugegraph), clicks **Add**, and adds `<apache-id>` as a Committer.
{{< /tab >}}
{{< /tabs >}}

> [!NOTE]
> Find the current HugeGraph PMC Chair on [Whimsy Committee Roster](https://whimsy.apache.org/roster/committee/hugegraph). Double-check that the requested ID is not already listed at `https://people.apache.org/committer-index.html` before submitting `acreq.cgi`.

Once the account exists, the new committer completes setup:

1. Set/reset password at [id.apache.org/reset/enter](https://id.apache.org/reset/enter) (new accounts).
1. Review/update personal profile at `https://whimsy.apache.org/roster/committer/<apache-id>`.
1. Link GitHub account at [gitbox.apache.org/boxer](https://gitbox.apache.org/boxer) (**requires GitHub 2FA**).
1. Confirm `<apache-id>` appears in the HugeGraph committers section of [Whimsy Committee Roster](https://whimsy.apache.org/roster/committee/hugegraph)—otherwise GitHub write access will not take effect.
1. *(Optional)* Apply for a free [JetBrains Apache license](https://www.jetbrains.com/shop/eform/apache).
{.steps}

---

### Step 6: Send Welcome Email (`WELCOME`)

Adapted from ASF [committer-welcome.txt](https://community.apache.org/templates/committer-welcome.txt):

> [!EXAMPLE] Welcome Email (`WELCOME`)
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

### Step 7: Public Announcement (`[ANNOUNCE]`)

The **PMC** (usually the nominating PMC member or Chair) sends the announcement email to `dev@hugegraph.apache.org`. The new committer is encouraged to reply and introduce themselves.

> [!EXAMPLE] Public Announcement Email (`[ANNOUNCE]`)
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

### Step 8: Update Governance & Website Roster

Adding the ID in [Whimsy Committee Roster](https://whimsy.apache.org/roster/committee/hugegraph) automatically syncs LDAP and [ASF Committee data for HugeGraph](https://projects.apache.org/committee.html?hugegraph).

To update the website community page ([`/community/`](https://hugegraph.apache.org/community/)) in [apache/hugegraph-doc](https://github.com/apache/hugegraph-doc) (see [scripts/community_roster.md](https://github.com/apache/hugegraph-doc/blob/master/scripts/community_roster.md)), optionally add the human-reviewed GitHub `login` and numeric `user_id` to [data/community/github-map.json](https://github.com/apache/hugegraph-doc/blob/master/data/community/github-map.json), then run:

```bash {lineNos=false}
python3 scripts/community_roster.py refresh
python3 scripts/community_roster.py validate --warn-after-days 90
```

If ASF committee data does not update automatically after a Whimsy change, coordinate with Apache Community Development or ASF Infra.

## References

1. https://community.apache.org/newcommitter.html (ASF official adding committers guide)
2. https://community.apache.org/templates/ (ASF official email templates)
3. https://infra.apache.org/new-committers-guide.html
4. https://www.apache.org/dev/pmc.html#newcommitter
5. https://www.apache.org/licenses/contributor-agreements.html#submitting
6. https://www.apache.org/licenses/cla-faq.html#printer
7. https://people.apache.org/committer-index.html
