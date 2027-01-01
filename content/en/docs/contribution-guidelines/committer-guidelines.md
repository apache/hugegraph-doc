---
title: "Apache HugeGraph Committer Guide"
linkTitle: "Apache HugeGraph Committer Guide"
weight: 5
---

> This document defines the requirements, end-to-end process, operational pitfalls, and email templates for electing an Apache HugeGraph Committer. It aligns with the official ASF guide: https://community.apache.org/newcommitter.html and templates: https://community.apache.org/templates/.
>
> Apache HugeGraph graduated from the Apache Incubator in January 2026. Always use **PMC** and **Apache HugeGraph** (do **not** use `PPMC`, `(incubating)`, or `incubator.apache.org` links).

# Candidate Requirements

1. Candidates must adhere to the [Apache Code of Conduct](https://www.apache.org/foundation/policies/conduct.html).
2. PMC members evaluate candidates' interactions and sustained contributions across [mailing lists](https://lists.apache.org/list?dev@hugegraph.apache.org), [issues](https://github.com/apache/hugegraph/issues), [pull requests](https://github.com/apache/hugegraph/pulls), and [official documentation](https://hugegraph.apache.org/docs).
3. Evaluation criteria for potential committers include:
   1. Ability to collaborate constructively with community members
   2. Mentorship capabilities
   3. Community involvement
   4. Level and consistency of contributions
   5. Technical skills and judgment

# Nomination Process

**Recommended flow:**

**`[VOTE]` (Discussion + Vote combined) → `[RESULTS][VOTE]` → `INVITE` → `ACCEPT` → `ICLA / Account / Whimsy` → `WELCOME` → `[ANNOUNCE]` → Website Roster Sync**

> Historically, HugeGraph required a separate `[DISCUSS]` thread followed by a `[VOTE]` thread. Starting with post-graduation nominations, **you may combine discussion and voting directly in a single `[VOTE]` thread** to avoid repeating the same material. A separate `[DISCUSS]` thread is now **optional**—use it only if you want extra pre-alignment or expect concerns.

## End-to-End Quick Checklist

| Step | Owner | Channel / Tool | Action | Gate / Next Trigger |
| --- | --- | --- | --- | --- |
| 0. Consent | Nominating PMC member | Private message / email | Confirm the candidate is willing to accept a committer nomination | Candidate agrees privately |
| 1. `[VOTE]` | Nominating PMC member | `To: private@hugegraph.apache.org` (`lists.apache.org` UI or mail client) | Start combined discussion + vote thread with contribution summary and links | Open **≥ 72 hours**, **≥ 3 binding (PMC) `+1`**, no unresolved `-1` veto |
| 2. `[RESULTS][VOTE]` | Nominating PMC member | `To: private@hugegraph.apache.org` (`lists.apache.org` UI or mail client) | Optional short closing reply on `[VOTE]`, then start a new `[RESULTS][VOTE]` thread with vote link | Vote marked `PASSED and closed` |
| 3. `INVITE` | Nominating PMC member (or PMC Chair) | **Personal `@apache.org` email client** (`To: <candidate-email>`, `Cc: private@hugegraph.apache.org`) | Send the official ASF invitation template (covers existing ICLA / Apache ID cases) | Do **not** use `lists.apache.org` web compose (`To:` is locked to `private@`) |
| 4. `ACCEPT` & ICLA | Candidate | Reply privately to `private@hugegraph.apache.org`; ICLA (if needed) to `secretary@apache.org` only | Candidate accepts privately and reports existing Apache ID / ICLA status, or submits a new ICLA | **Never** CC/forward ICLA PDFs to any mailing list (contains PII) |
| 5. Account & Whimsy | ASF Infra + PMC member / Chair | Whimsy (`https://whimsy.apache.org/roster/pmc/hugegraph`) | Grant commit privileges once account exists (new accounts wait for `[NOTICE] Account created`) | Apache ID appears in HugeGraph committers roster |
| 6. `WELCOME` | Nominating PMC member | `To: private@hugegraph.apache.org, <apache-id>@apache.org` | Send welcome email reminding the committer to link GitHub at `https://gitbox.apache.org/boxer` (2FA required) | Candidate links GitHub account |
| 7. `[ANNOUNCE]` | **PMC** (nominating member or Chair) | `To: dev@hugegraph.apache.org` | Publicly announce the new committer (candidate can reply to introduce themselves) | Public announcement posted |
| 8. Governance Sync | Maintainer / PMC member | `apache/hugegraph-doc` (`scripts/community_roster.py`) | Verify ASF committee/Whimsy data and refresh the website roster snapshot if needed | Website member list stays up to date |

## Key Rules & Common Pitfalls

1. **Get consent before nominating.** Confirm privately with the candidate before starting `[VOTE]` on `private@hugegraph.apache.org`.
2. **Keep the nomination confidential until `[ANNOUNCE]`.** Neither PMC members nor the candidate should post about the nomination or invitation publicly (social media, GitHub, blogs, etc.) before the official announcement on `dev@hugegraph.apache.org`.
3. **Use the right sender and tool for `INVITE`.**
   - `[VOTE]`, closing reminders, and `[RESULTS][VOTE]` go to `private@hugegraph.apache.org` and may be sent via the `lists.apache.org` web UI or your mail client.
   - **`INVITE` must be sent from your personal `@apache.org` email client** with `To: <candidate-email>` and `Cc: private@hugegraph.apache.org`. The `lists.apache.org` web composer locks `To:` to `private@hugegraph.apache.org`, and the candidate is not subscribed to `private@`.
   - Always `Cc: private@hugegraph.apache.org` on `INVITE` so the PMC has an archive record and avoids duplicate invitations.
4. **Always check for an existing ICLA or Apache ID first.** Candidates who have contributed to other ASF projects may already have an ICLA or Apache account. The invitation template must include **Section A (A.1 / A.2 / A.3)** so they do not submit a duplicate ICLA or get stuck wondering what to do next.
5. **Protect PII — never CC or forward ICLA emails or forms.** ICLA PDFs contain personal identifying information (full legal name, address, signature). Instruct candidates to send them **only** to `secretary@apache.org`—never CC `private@hugegraph.apache.org`, `dev@hugegraph.apache.org`, or commit them to GitHub.
6. **Follow ASF ICLA signature rules.**
   - Accepted: hand-drawn/handwritten signature (in a PDF editor or printed & scanned) or GPG detached signature (`gpg --armor --detach-sign icla.pdf` producing `icla.pdf.asc`, with the public key uploaded to a public keyserver).
   - **Not accepted:** typing your name in a stylized font, DocuSign, postal mail, or fax.
7. **Plain text & readable names.** Prefer **plain text** when emailing ASF lists so formatting renders cleanly on `lists.apache.org`. Use readable names (e.g., `Simon Jay`) instead of raw GitHub/Apache IDs (e.g., `simon321`).
8. **Post-graduation wording.** Use **PMC** and **Apache HugeGraph** everywhere. Do not copy old templates containing `PPMC`, `(incubating)`, `SVN ID`, or `incubator.apache.org` links.
9. **The PMC sends `[ANNOUNCE]`, not the candidate.** After account setup and Whimsy roster updates are complete, the PMC sends `[ANNOUNCE] New Committer: xxx` to `dev@hugegraph.apache.org`, and the new committer is encouraged to reply and introduce themselves.
10. **Keep `committer-guidelines.md` and `roster.json` current.** When the ASF process changes or a new committer is added, update the official website docs and roster snapshot accordingly.

---

## Step 1: Initiate Nomination & Vote (`[VOTE]`)

Any HugeGraph PMC member can initiate a committer nomination on `private@hugegraph.apache.org`. Include a clear summary of the candidate's contributions, verifiable links, and (optionally) a brief self-introduction from the candidate directly in the `[VOTE]` email.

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

**Rules:**
- Only current **PMC members'** votes are binding.
- Keep the vote open for **at least 72 hours** (often longer if needed for time zones/holidays).
- Passing requires **≥ 3 binding `+1` votes** and no unresolved `-1` veto.
- If a nomination is sensitive or needs prior alignment, you may optionally open a separate `[DISCUSS] xxx as a HugeGraph Committer Candidate` thread on `private@hugegraph.apache.org` before starting `[VOTE]`.

### Helpful Contribution Queries

You can gather verifiable links using [GitHub Search](https://github.com/search) (adjust the repositories and date range as needed, e.g., add `repo:apache/hugegraph-toolchain`, `repo:apache/hugegraph-ai`, `repo:apache/hugegraph-computer`):

- PRs authored:
  - `is:pr author:xxx repo:apache/hugegraph repo:apache/hugegraph-doc created:>2026-01-01 updated:<2026-12-31`
- PRs merged:
  - `is:pr is:merged author:xxx repo:apache/hugegraph repo:apache/hugegraph-doc created:>2026-01-01 updated:<2026-12-31`
- PRs reviewed:
  - `is:pr reviewed-by:xxx repo:apache/hugegraph repo:apache/hugegraph-doc created:>2026-01-01 updated:<2026-12-31`
- PRs linked to issues:
  - `linked:issue involves:xxx repo:apache/hugegraph repo:apache/hugegraph-doc created:>2026-01-01 updated:<2026-12-31`
- Issues authored / participated / commented:
  - `type:issue author:xxx repo:apache/hugegraph repo:apache/hugegraph-doc created:>2026-01-01 updated:<2026-12-31`
  - `type:issue involves:xxx repo:apache/hugegraph repo:apache/hugegraph-doc created:>2026-01-01 updated:<2026-12-31`
  - `type:issue commenter:xxx repo:apache/hugegraph repo:apache/hugegraph-doc created:>2026-01-01 updated:<2026-12-31`
- PR comments:
  - `type:pr commenter:xxx repo:apache/hugegraph repo:apache/hugegraph-doc created:>2026-01-01 updated:<2026-12-31`
- Contributor graphs:
  - `https://github.com/apache/hugegraph/graphs/contributors?from=2026-01-01&to=2026-12-31&type=c`
  - `https://github.com/apache/hugegraph-doc/graphs/contributors?from=2026-01-01&to=2026-12-31&type=c`
- Mailing list participation:
  - `https://lists.apache.org/list?dev@hugegraph.apache.org:lte=12M:xxx`

---

## Step 2: Close Vote & Announce Results (`[RESULTS][VOTE]`)

Once at least 72 hours have passed and the required binding `+1` votes are reached with no unresolved `-1`:

1. *(Optional courtesy step)* Reply briefly to the original `[VOTE]` thread noting that enough time has passed and you will close the vote and send out the results shortly:
   ```text
   Hi all,

   It looks like enough time has passed. I'll close this vote and send out
   the results shortly.

   Thanks,
   [Your Name]
   ```
2. Start a **new thread** on `private@hugegraph.apache.org` with the canonical vote thread link (`https://lists.apache.org/thread/<id>`):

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

*(If there are `+0`, `-1`, or non-binding votes, list them clearly with their counts and binding/non-binding status.)*

---

## Step 3: Send Private Invitation Email (`INVITE`)

> **Important:** Send this email from your **personal `@apache.org` email client**, **not** from the `lists.apache.org` web UI (its `To:` field is locked to `private@hugegraph.apache.org`). Always put the candidate in `To:` and `private@hugegraph.apache.org` in `Cc:`.

This template matches the latest official ASF template ([committer-invite.txt](https://community.apache.org/templates/committer-invite.txt)):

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

## Step 4: Candidate Acceptance (`ACCEPT`) & ICLA

The candidate replies privately (using **Reply All** so `private@hugegraph.apache.org` receives it) to accept or decline:

```text
To: <sender-email>
Cc: private@hugegraph.apache.org
Subject: Re: Invitation to become HugeGraph committer: xxx

Hello Apache HugeGraph PMC,

I accept the invitation.

Thanks to the Apache HugeGraph community for recognizing my work. I will
continue to actively participate in Apache HugeGraph.

[Choose the matching line:]
- I already have an Apache ID: <apache-id>
- I previously filed an ICLA under <email> / <public name>, and my preferred Apache ID is <id>.
- I have not filed an ICLA yet; I will submit it to secretary@apache.org shortly.

xxx
```

After accepting, the candidate should subscribe to `dev@hugegraph.apache.org` (see [subscription guide](https://hugegraph.apache.org/docs/contribution-guidelines/subscribe/)).

### Submitting a New ICLA (only if not already on file)

1. Download the [ICLA PDF](https://www.apache.org/licenses/icla.pdf).
2. Fill in all fields in English:
   1. **Full name**: Given name followed by family name (or check the box if family name is first).
   2. **Public name**: Optional (defaults to `Full name`).
   3. **Postal Address**: Complete English street address.
   4. **Country**: Country of residence in English.
   5. **E-mail**: Preferably the same email used in the invitation.
   6. **preferred Apache id(s)**: Choose a unique Apache ID not listed at https://people.apache.org/committer-index.html.
   7. **notify project**: `Apache HugeGraph`.
   8. **Signature**: Must be **handwritten/hand-drawn** in the PDF (or signed with a **GPG detached signature** `icla.pdf.asc` via `gpg --armor --detach-sign icla.pdf` with your public key uploaded to a public keyserver). **Typed stylized fonts and DocuSign are not accepted.**
   9. **Date**: `YYYY-MM-DD`.
3. Send the completed PDF (e.g., `name-icla.pdf`) **solely to `secretary@apache.org`**. **Do NOT CC `private@hugegraph.apache.org`, `dev@hugegraph.apache.org`, or any other individual.** (Postal mail and fax are no longer accepted.)

```text
To: secretary@apache.org
Subject: ICLA Information

Hello Secretary,

I have accepted the Apache HugeGraph PMC invitation to become a
HugeGraph committer. Please find my signed ICLA attached.

Thank you,
xxx
```

> Full official submission rules: https://www.apache.org/licenses/contributor-agreements.html#submitting
> Historical HugeGraph FAQ: https://github.com/apache/hugegraph/issues/1732

When recorded, the ASF Secretary replies to the candidate and notifies `private@hugegraph.apache.org`:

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

## Step 5: Account Setup & Whimsy Roster (`CONFIG`)

Follow the matching branch after acceptance:

1. **Candidate already has an Apache ID:** PMC member / Chair adds the ID directly to the HugeGraph committers group in [Whimsy PMC Roster](https://whimsy.apache.org/roster/pmc/hugegraph).
2. **Candidate has an ICLA on file, no Apache ID:** PMC requests account creation; wait for `[NOTICE] Account created: name (id)` on `private@hugegraph.apache.org`, then add the ID in Whimsy.
3. **New ICLA submitted:** Wait for the Secretary acknowledgment (and `[NOTICE] Account created: name (id)` email from `root@apache.org`), then add the ID in Whimsy.

The new committer then completes account setup:

1. Set/reset password at https://id.apache.org/reset/enter (for new accounts).
2. Review/update personal profile at https://whimsy.apache.org/roster/committer/<apache-id>.
3. Link GitHub account at https://gitbox.apache.org/boxer (**requires GitHub 2FA**).
4. **Confirm the PMC member/Chair has added `<apache-id>` on [Whimsy PMC Roster](https://whimsy.apache.org/roster/pmc/hugegraph)** — otherwise GitHub repository write access will not take effect.
5. *(Optional)* Apply for a free JetBrains license with your Apache account at https://www.jetbrains.com/shop/eform/apache.

---

## Step 6: Send Welcome Email (`WELCOME`)

Once the account is created and added to the HugeGraph committers roster, send this email (adapted from ASF [committer-welcome.txt](https://community.apache.org/templates/committer-welcome.txt), with obsolete Incubator/SVN lines removed):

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

## Step 7: Public Announcement (`[ANNOUNCE]`)

The **PMC** (usually the nominating PMC member or Chair) sends the announcement email to `dev@hugegraph.apache.org`. The new committer is encouraged to reply and introduce themselves.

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

## Step 8: Update Governance & Website Roster

Since Apache HugeGraph graduated in January 2026, governance information is maintained in ASF committee/project data rather than Incubator clutch pages:

- [ASF Committee data for HugeGraph](https://projects.apache.org/committee.html?hugegraph)
- [Whimsy PMC roster page](https://whimsy.apache.org/roster/pmc/hugegraph)

To refresh the visitor-facing team list snapshot in `apache/hugegraph-doc` (see `scripts/community_roster.md`):

```bash
python3 scripts/community_roster.py refresh
python3 scripts/community_roster.py validate --warn-after-days 90
```

If ASF committee data does not update automatically after a Whimsy change, coordinate with Apache Community Development or ASF Infra.

# References

1. https://community.apache.org/newcommitter.html (ASF official adding committers guide)
2. https://community.apache.org/templates/ (ASF official email templates)
3. https://infra.apache.org/new-committers-guide.html
4. https://www.apache.org/dev/pmc.html#newcommitter
5. https://www.apache.org/licenses/contributor-agreements.html#submitting
6. https://www.apache.org/licenses/cla-faq.html#printer
7. https://people.apache.org/committer-index.html
8. https://github.com/apache/hugegraph/issues/1732 (HugeGraph ICLA FAQ)
