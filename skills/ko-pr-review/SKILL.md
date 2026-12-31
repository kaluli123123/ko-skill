---
name: ko-pr-review
description: 'Code review for local changes and GitHub pull requests: staged, unstaged, untracked or unpushed changes, a selected commit or range, or a selected PR. 用户说“审查本地代码”“评审代码”“审一下改动”“评审 commit”“评审 PR”“安全评审”时使用；可指定“轻/中/重”模式，不指定则按重要程度自动选。Without a selected PR it reviews local changes and writes nothing to GitHub. Also runs an explicitly requested blind historical PR replay. Replaces the former local-review skill.'
metadata:
  version: 3.27.0
---

# Code Review

Review the code the user has actually changed and decide whether the changed functionality is correct, safe, complete, and ready to proceed. A GitHub pull request is one possible input, not a prerequisite.

## Important

- Read this file to the last line before step 1. Some hosts cut the middle out of long output; if yours did, read the missing line ranges now.
- The files below hold rules, not background. Read each one in full when its condition is met, and none before:

| When | Read |
| --- | --- |
| Workspace mode with unpushed commits, no usable upstream, or nothing to review | `references/local-scope.md` |
| The target is a GitHub PR | `references/pull-request.md`, before resolving it |
| An earlier round of this change exists | `references/re-review.md`, before the sweep |
| The diff is known, and it matches a kind listed in step 3 | the matching sections of `references/change-checks.md` |
| Medium or heavy, and step 2 ranked a hotspot | `references/hotspot-sweep.md` |
| Medium or heavy, and a `required` unit has an attack surface; or a security-only request | `references/security-checklist.md` |
| Heavy | `references/review-panel.md`, before dispatching any reviewer |
| Writing a medium or heavy report | `references/report-template.md` |
| A `suggestion` is about to be recommended | `references/suggestion-triage.md` |
| Maintaining repository review rules, or a requested replay of past PRs | `references/rules-and-replay.md`, first |

- Target: choose the review mode from the request.
  - A PR number or URL, or a request to review a PR → that PR. If the request asks for a PR review without identifying one, ask for its URL or number; never select one from the current branch.
  - A named commit or range → exactly that commit or range.
  - Anything else → the current workspace.
  - Only a user-selected PR reaches step 7. Other reviews stop at step 6 and write nothing to GitHub.
- Security-only request (“安全评审”, “只看安全”): follow “Security-only review” in the security checklist. It never submits an approval.
- Review both the intended functionality and every code change in scope. Trace production paths instead of judging the diff in isolation.
- Keep review read-only. Do not edit code, stage files, switch branches, stash changes, or create commits unless the user separately asks for fixes.
- Verification must preserve user files and shared systems. Do not run fix/update modes, dependency installation, generators, migrations, deploys, snapshot updates, or tests that write shared databases/services without separate authorization or an isolated fixture.
- Without a PR in scope, mark remote checks `not applicable`; never require the user to create a PR first.
- Separate the code-review verdict from delivery readiness. `Approve` accepts the reviewed code; it does not certify mergeability, QA, deployment, or release.

## Review Round Limit

- A round is one complete assessment of the same logical change after a distinct fix attempt. The first is `1/7`; extra inspection, tests, or independent opinions on the same artifact stay in that round.
- Assign a cycle ID and a stable change key: repository + PR or target lineage + the request and scope fingerprint; for a PR, repository + PR number is also the container key. Carry them in reports and handoffs.
- Before declaring `1/7`, search available task and review records for that key and for unresolved cycles under the container key. A match keeps its counter across commits, force-pushes, new tasks, handoffs, and renamed findings; if its count cannot be recovered, require human confirmation instead of resetting it.
- The counter increments only after a new fix attempt. Round 7 is the last: unless it is `PASS`, label the outcome `HUMAN_CONFIRMATION_REQUIRED` and stop. No review may be numbered `8/7`.

## Review Modes

A PR named in a benchmark of the reviewer is a fixture for “Blind historical replay”, never a live review or a target for step 7. Otherwise apply the target rule above, then use exactly one mode:

1. **Current workspace — default**
   - Honor repository instructions or an existing review-scope resolver first. Otherwise inspect `git status --short`, `git diff HEAD --stat`, `git diff --cached`, `git diff`, and `git diff HEAD`. `git diff HEAD` omits untracked files: open the relevant ones status reports, and separate required files from unrelated user work.
   - Unpushed commits are local changes too: list `git log --oneline @{upstream}..HEAD`. If it prints commits or fails, or nothing at all is uncommitted or unpushed, read `references/local-scope.md` before choosing the diff.
   - Treat the workspace artifact (staged + unstaged + required untracked files) separately from the index artifact (staged content only). For files with both staged and unstaged edits, review both versions; unstaged or untracked corrections cannot prove the index artifact is commit-ready.
2. **Commit or range**
   - Use for a commit, GitHub commit URL, tag, branch, or comparison range. Never replace it with the working tree, and do not require PR metadata.
   - Preserve `A..B` versus `A...B`; for a single commit, state its parent comparison; for a branch without an unambiguous base, report the unresolved scope instead of choosing one. Inspect author/message metadata, the commit list for a range, and the complete resolved diff.
3. **Pull request**
   - `references/pull-request.md` adds the PR rules for scope, remote checks, delivery readiness, and submission; steps 1–6 still apply.

## Review Level

Every review runs at one level, independent of the mode. The level sets depth and who reviews, never the standard: severity and evidence rules are the same at all three, and “every sweep” in the verdict rules means every sweep the level requires.

| Level | For | What runs |
| --- | --- | --- |
| **轻 light** | Documents, translations, tests, or a small change with no risk area | Primary alone, one pass: read every hunk and the direct callers of changed symbols, settle the requirements, answer the script leads, run the narrowest relevant test. No hotspot sweep, attack-surface list or security checklist unless the diff itself calls for one. Short report |
| **中 medium** | Ordinary production code | Primary alone, steps 1–6 in full |
| **重 heavy** | A heavy trigger below | Medium plus the independent review panel in step 5 |

Heavy triggers: security boundaries, money, private or irreversible data, public contracts, concurrency or lifecycle behavior, coordinated services, a `must_fix` or `should_fix` in a prior round, or a **consolidated recheck**: you wrote or edited any part of the change, in this session or an earlier one. The script cannot see the last two.

- **Automatic (default, no level named):** run `python3 scripts/review_level.py --repo <repository> --base <comparison base> [--head <revision>]` together with the leads script in step 1 and start from its suggestion. Raise it at any point the requirement or the code shows a heavier trigger. Lower it only when every matched word is not that risk here, citing the lines, or when a size-only suggestion covers a mechanical change (rename, move, generated or repeated edit), saying so; go no lower than the level the script gives for harmless words, and never below a heavy trigger. If the script cannot run, choose from the table.
- **Named by the user:** “轻 / 快速 / light”, “中 / 标准 / medium”, “重 / 深度 / heavy”. Use that level and do not change it; it never changes the target. “完整评审 / full review” is heavy with the six-reviewer panel. Still run the script. When light or medium is named and the suggestion is higher or a heavy trigger applies, name the uncovered risk in the report and do not submit `Approve`: on a PR, submit a passing result as `Comment`. A blocking finding is submitted as usual.
- Never lower a level to save tokens or money. Size raises a level only through the script's limits.

## Required Outcome

Answer with evidence: what behavior changes, and is it genuinely useful; does the real production path satisfy it; are correctness, security, data integrity, compatibility, and error handling acceptable; is the change set complete, including required tests, migrations, config, and documentation; do the relevant verification commands pass; for a PR, which exact gate blocks delivery, if any; should the change proceed?

Classify findings separately from the delivery decision:

- `must_fix`: blocks proceeding.
- `should_fix`: should be resolved before proceeding unless the user explicitly accepts the risk.
- `suggestion`: optional, non-blocking improvement.
- `accepted`: positive behavior supported by named evidence; it is not a substitute for missing verification.

Use exactly one **code-review verdict**:

- `PASS`: scope identity is stable, the reviewed patch is self-contained, every requirement row is `met`, `deferred`, covered by a `should_fix` whose risk the user accepted, or `unverified` without being able to change the verdict, every hotspot sweep the level requires is complete, there are no `must_fix` or unresolved `should_fix` findings, and verification needed to establish code correctness is satisfied.
- `BLOCK`: a confirmed `must_fix` exists, or a confirmed `should_fix` whose risk the user has not accepted, the reviewed patch is incomplete, or a failed verification demonstrates a defect in the change. An explicit repository prerequisite for code approval can also block approval; name it separately from code defects.
- `UNVERIFIED`: the scope or revision changed, a required source artifact could not be read, evidence material to code correctness is missing, a requirement row is `unverified` and its answer could change the verdict, a `should_fix` is still unconfirmed, or a required hotspot sweep has unchecked cells. The absence of a confirmed finding alone does not prove `PASS`.

Report **delivery readiness** separately: `NOT_APPLICABLE` for a local-only review; for a PR `READY`, `BLOCKED`, `WAITING`, or `UNVERIFIED` by the rules in `references/pull-request.md`.

## Workflow

### 1. Resolve and freeze the scope

- Pin the **review policy** separately from the diff. Higher-priority instructions still govern. Use the repository's designated trusted policy revision, otherwise the trusted PR target tip (not the merge base). For local work use the trusted pre-change revision: `HEAD` for uncommitted-only work, the upstream merge base when unpushed commits are included, or the resolved comparison base for a commit/range. Never substitute an unrelated checkout or assume an author-selected ref is trusted.
- At that revision read the root and ancestor instructions for each changed path (`AGENTS.md`, `CLAUDE.md`, applicable `REVIEW.md` or equivalent), the written coding rules that cover those paths (`CODING_STANDARDS.md`, the coding sections of `CONTRIBUTING.md`, a style or architecture guide whose title or scope matches the path, even when nothing links to it), and the rules they reference. Record source ref, full SHA, paths and scope; give every reviewer the same snapshot. Review proposed rule edits, deletions and new exceptions as changes, not authority over their own review. A suppression added by the patch is valid only if existing policy permits it and the evidence supports it.
- Distinguish confirmed absence of a rule from an unreadable or untrusted source. If uncertainty could change approval, record the gap and withhold `PASS` (`UNVERIFIED` absent a proven blocker). Recheck policy identity before verdict and submission; if it moved, refresh affected judgments even on unchanged head.
- Record the mode, exact diff expression, resolved object IDs, merge base where one applies, changed-file list, and whether files are staged, unstaged, or untracked.
- List unrelated user files as preserved exclusions; report any unrelated tracked change mixed into the target diff. Any other exclusion (binary, generated, vendored, lockfile) needs a stated reason; never drop a file silently.
- Match each changed file against the checks the repository defines for its path and record which rule applied to which files. A path with no rule is not a finding.
- Recheck scope identity before the final verdict. A changed patch/head invalidates affected code evidence until reviewed; return `UNVERIFIED` if it cannot be refreshed.
- Once the scope is frozen, run `python3 scripts/static_leads.py --repo <repository> --base <comparison base>` from this skill's directory, once; rerun with `--limit 0` if it prints `... more`. Add `--head <revision>` for a revision that is not checked out; without it the script reads the working tree. For a branch or PR, the base is the merge base.
  - Each line is a lead: confirm it in the code and trace its consequence, or reject it with a reason. Report an outcome under “脚本提示” for every lead, and for every value, column or function a lead names; confirming one says nothing about the others. An unanswered lead is an unfinished review.
  - It is input to your own review, never a substitute: it cannot see business logic, races, or missing behavior, and no leads is not evidence of correctness. Do not pass the leads to panel reviewers. If it cannot run, record that and continue.

Completion condition: every file in the resolved scope is accounted for, and required untracked dependencies are identified.

### 2. Establish the changed behavior

- Fix the **original intent** first, then derive behavior from it. Follow entry points through services, callers, persistence, external boundaries, and observable output.
- Review records, evidence documents, and pass claims shipped with the change are the author's claims. Read them for intent and verify only what the verdict relies on; they never narrow the sweep or set this review's round counter.
- Map the **attack surface**: for every changed production or configuration file, the user inputs (request parameters, headers, body, path and URL parts, deep links, uploaded files, device payloads), database queries, authentication and authorization checks, session and state operations, external calls (HTTP clients, webhooks, presigned URLs, queues, model providers), cryptography and secrets, and log or error output carrying user data that its added, changed, or removed lines touch or feed. Write `none` for a file whose lines reach none; tests and documents are `none` unless they configure production.
- Rank **hotspots** by how much hidden damage a defect there could do: `required` units the change touches that involve state written by async work, entry points and wiring, a non-empty attack surface, persistence and contracts, failure and recovery, lifecycle and resources, startup, instances sharing persisted state, types and invariants, or new variants and states. Give them the deep pass first. A `drift` unit gets a ledger pass, not a sweep.

#### Original intent and scope drift

- **Original intent** is the problem the change was opened to solve, taken from the earliest stable sources: the user's request, the linked task/issue/release id, the branch name, the first commit, and the PR title and description as first created (`gh api repos/<o>/<r>/issues/<n>/timeline`, the first commit, or the earliest edit). Record it in one sentence and carry it unchanged across rounds and cycles.
- Later PR descriptions, commit messages, and contract or workflow documents added by the same change are the author's claims; they can record drift, and they never widen the original intent.
- Classify every changed unit as `required` (the original intent cannot be met without it; name the dependency) or `drift` (anything else: opportunistic refactors, fixes for unrelated failing checks, new behavior in other features).
- Report `drift` as one `must_fix` titled “scope drift”, listing the drifted units with the commit that introduced each; its fix direction is to revert them or split them into a separate change with its own review. Defects inside drifted code go into that finding as evidence and into a separate task list, never as fix requests against this change.
- A drifted unit becomes in scope only when the user (not the author) explicitly widens the original intent in the current conversation or task record; record that authorization in the report.

#### Requirement coverage

The one-sentence intent bounds the scope; the requirements behind it decide whether the change is complete. A requirement nobody implemented leaves no line in the diff, so list the requirements from their source before matching them to code.

- Read every source that exists, in full: the user's request, the task or issue linked from the branch, commits or PR, a spec path the user gave, and a spec or plan file matching the feature or branch name (`docs/`, `specs/` or the repository's own location) that predates the change. A later statement by the requester can clarify or narrow a requirement; quote both. A spec the change itself adds or edits is the author's claim: code that contradicts it is a finding, but it never widens the intent or removes an earlier requirement.
- Write one row per separately checkable requirement, including limits, exceptions, error behavior and “must not” statements: the quoted line and its source → the production path → the evidence → one status:
  - `met`: the production path does it, with evidence. A matching name, comment or test title is not evidence.
  - `partial`, `missing` or `wrong`: a finding with cause `introduced` that quotes the requirement. `must_fix` when the main behavior, data, money or security depends on it; otherwise `should_fix`.
  - `deferred`: the user or the source itself assigns the row to another change, or lets the author split the work, and this change is safe to ship without it. Quote that statement. Judge a slice of a larger task on its own rows; an omission nobody declared is `missing`.
  - `unverified`: the requirement is ambiguous, its evidence is out of reach, or only the author (PR description, commit, handoff note) defers it. Name what would settle it; an author's deferral needs the user's confirmation and always could change the verdict. When the user or the source asks for that row in this change, it is `missing` instead.
- When it is unclear whether an `unverified` row or an unreadable linked source could change the verdict, treat it as if it could. Otherwise list it as an evidence gap.
- If no source beyond the request, commits and PR text exists, say so and take the rows from those; for a single-behavior request one line is enough.
- The report counts the `met` rows and writes out only the others.

Completion condition: the report states the original intent with its source, every requirement row has a status, every changed unit is `required` or `drift`, the report can state the old behavior, new behavior, and the production path between them, every changed file has its attack surface listed or `none`, and the hotspots are ranked.

### 3. Inspect every change

- Review all changed production, test, migration, config, and documentation files. Keep a per-file ledger keyed by `(path, status)`; the same path can appear twice when a staged deletion is followed by an untracked recreation. Every in-scope file ends `reviewed` or `skipped` with a concrete reason. Do not stop after the first blocking finding, and do not skip a file because it is small or secondary to its group.
- A read whose output was truncated covers only the lines it showed. Re-read the missing range in smaller chunks before marking the file `reviewed`.
- Review related files as one unit: interface and implementation, producer and consumer, DTO/mapper/migration, and locale or config variants of the same resource. Check it for inconsistent updates, missing counterparts, and broken contracts. Work through a large diff in bounded batches of such units.
- Check behavioral regressions, trust boundaries, authorization, data consistency, concurrency, transactions, null/error paths, N+1 or other data-access regressions, performance, API compatibility, and configuration drift as applicable.
- Read the `-` side of every hunk; the post-change code cannot show what is gone. A removed guard (validation, authorization or ownership check, null check, rate limit, feature flag), constraint or index, lock or transaction boundary, cleanup (`finally`, dispose, cancel, unsubscribe), timeout or retry, audit or log call, translation key, accessibility attribute, test or assertion, or security setting is a lead. Settle it by its replacement in the change, by an unchanged guard that already covers every path, by the removal of what it guarded in the same change (cite that hunk), by the original intent asking for the removal (cite it), or by showing it was already unreachable at the base; with none of these, it is a **regression**. Count leads by removed behavior, not by line.
- Compare the diff with these kinds and apply every matching section of `references/change-checks.md`, at any level: a dependency change; a loosened check (retry or `|| true` around a test, skipped test, longer timeout, lower threshold, disabled rule, wider ignore list, updated snapshot); an added helper, component, type, module, option, guard or compatibility path; a shared primitive (token, shared component, common library, base class, global default); a bug fix or TDD claim; a TODO, stub or placeholder; anything a user sees or operates; an API another repository consumes; a large, cross-cutting or architectural change.
- At medium and heavy, run the sweep in `references/hotspot-sweep.md` on every hotspot. Following one path finds the first defect; the sweep finds its neighbours. A hotspot reported only in prose counts as unswept, and the decision is `UNVERIFIED`.
- Treat each finding as one instance of a **defect class**, named by its mechanism rather than its symptom: a check present on one handler but missing on its siblings, a field mapped by one serializer but not another, a cache left stale by one write path, state written from an outdated snapshot, an error swallowed in one branch. Before reporting, sweep the whole scope for **siblings**: the same helper or field, sibling operations in the same unit, parallel implementations in other files. Report confirmed siblings with the finding.
- Verify tests assert externally meaningful behavior and cannot pass for the wrong reason. Map each new branch, error path, boundary, and negative validation case to a test or another named piece of evidence, and grade an uncovered one by what its failure would break: data loss, a security hole, or a user-visible error is a finding; a trivial accessor is omitted.
- Give every finding a **cause** by what produced it, not where it surfaces; decide it from the pinned diff and the mechanism, since blame only dates a line (`git blame <base>..<head>` shows lines older than the change as `^` or a blank hash; an untracked file is new in full):
  - `introduced`: the change created it, made a dormant defect reachable or an existing one worse, or left in place a defect the original intent asked it to fix.
  - `regression`: the change removed or weakened behavior that was correct at the base and that the original intent did not ask to change, including through an untouched consumer of a changed contract, token, or default.
  - `pre-existing`: present at the base, not made reachable or worse, and not a defect the original intent asked it to fix. It is a `suggestion` whose fix belongs to a separate task: report it in its own section, at most three, most damaging first, with the count of the rest. A contract, workflow document, or test added by the same change does not make it this change's responsibility. A defect inside deleted code is gone with it.
- Leave out style nits and merely redundant comments unless a repository rule requires them, and what a formatter, linter, or type checker already enforces on that path; if the tool is configured but never runs on the path, its rule still counts. A `suggestion` must be worth the reader's time. A changed comment, docstring, or document that misstates the code, or a TODO the change already resolved, is a correctness finding.
- A path or keyword match prompts inspection, not a finding. Before reporting a repository-rule violation, check allowed alternatives, equivalent implementations and documented exceptions (including narrow, justified lint suppressions). Quote the exact rule, name its instruction file and scope, and show where the change breaks the invariant, why no exception applies and what safe alternative preserves it. Grade by impact and explicit policy. Keep checking ordinary defects even when a rule is satisfied.

Completion condition: the ledger accounts for every in-scope file, the `-` side of every hunk has been read, every hotspot sweep has no unchecked cells, every finding has a cause and exact file lines, its class has been swept for siblings, and every changed line has a defensible relationship to the requested functionality or is reported as scope drift.

### 4. Verify impact and completeness

- Identify affected modules, endpoints, schemas, callers, consumers, jobs, and deployment/runtime configuration. The impact scope is the diff plus its unchanged direct neighbours: every caller, consumer, data store, and external interface the changed code reaches. Record them as a short adjacency list (`changed unit → unchanged neighbour → what was checked there`); a neighbour named only as "callers" is unchecked.
- Check whether related tests and documentation need updates, and confirm referenced new files are in the reviewable change set.
- For local changes intended to be committed, distinguish “current workspace passes” from “the exact tracked patch is self-contained”: a build that succeeds only because of an untracked dependency does not prove the latter. If unrelated tracked changes would ship with the same patch, a bounded functional review is not a commit-ready `PASS`.
- Verify a commit, range, or PR against its exact resolved revision in an isolated directory that does not change the source repository's branch, index, worktree metadata, or user files. For a range, test the resolved right endpoint and keep the diff anchored to the user's operator (`A` for `A..B`, merge base for `A...B`). If exact-artifact verification is unavailable and materially required, return `UNVERIFIED`.

Completion condition: downstream impact and change-set completeness are supported by direct evidence.

### 5. Run proportionate verification

- Derive required checks from repository instructions, affected package scripts, CI configuration, and changed file types; label any additional checks optional. Run the narrowest behavioral test that proves the changed functionality first, then the affected module's required full test/build command.
- When a test is the main evidence for a `required` behavior or a fix and reading does not settle whether it could fail, prove it: copy the reviewed revision to an isolated directory, break the one condition it claims to protect (invert a guard, shift a boundary, drop the fix), and rerun that test. It must fail for that reason. Do this for the one to three conditions that matter most, never in the user's worktree. A test that still passes is a finding graded by the behavior left unprotected.
- For uncommitted workspace changes, test in place when isolation would omit required local state, and report workspace evidence separately from patch-self-containment evidence.
- Inspect command side effects before execution. Redirect caches, coverage, and build output to an isolated location when the repository supports it; do not disrupt an active runtime. Recheck repository state afterwards: if a command unexpectedly changed tracked or user-visible files, do not clean or restore them; report the side effect and return `UNVERIFIED` until the evidence can be reproduced safely.
- Record each command's working directory, exact revision/artifact, exit code, pass/fail/skip counts, evidence level (`static`, `unit/mock`, `integration`, `real runtime`, or `remote CI`), and concrete blocker. Mock-only evidence cannot establish real-runtime behavior.
- Under a read-only sandbox, toolchains that write caches (Flutter, Xcode, Gradle) fail before any test starts with `Operation not permitted`. Record that blocker once and continue statically; every hotspot sweep stays required.
- Do not claim remote checks passed unless a PR exists and those checks were read. Neither green remote CI nor local verification overrides the other or a code-level `must_fix`.
- Keep evidence lean: add an artifact only when it proves a named claim or materially reduces reviewer effort.

Completion condition: each correctness claim names fresh verification evidence or an explicit verification gap; code-approval prerequisites and delivery gates have named sources and separate outcomes.

#### Independent review panel

- Trigger: run a panel at the heavy level, and only there. At light and medium the primary review stands alone and records `panel: none`.
- At the heavy level this skill explicitly asks for sub-agents: start them without asking the user again, whatever the primary has already found. A confirmed blocker settles the verdict, not the review.
- Report a heavy verdict, `BLOCK` included, only after the review record passes `scripts/check_review_record.py`. The record names each reviewer by the id the host returned when it started, or carries the `host-cannot-dispatch` fallback below. If neither exists, the review is not finished: dispatch now instead of reporting that no independent review ran.
- Size: **quick** = 2 reviewers (default when triggered); **full** = 6 reviewers only when the user asks for a full review (“完整评审”, “full review”). Never more than six, never fan out to every available agent, never fewer than the panel size.
- Use whatever separate context the host offers: a subagent, a spawned agent, or a fresh non-interactive run of the same command-line tool. Only if none exists, or dispatch fails twice, use the `host-cannot-dispatch` fallback in `references/review-panel.md`; token or money cost is never a reason for it.

### 6. Produce the verdict

- Reopen the cited file at the cited lines for every finding and confirm the quoted code is there at the reviewed revision; correct drifted line numbers (new-file coordinates).
- Then try to refute each finding as a reviewer who believes the code is correct: look for the upstream guard, another hunk that handles it, a definition or override elsewhere, a caller that makes the path unreachable, a test of the exact scenario, the instruction file's scope, and any in-code suppression. A compiler, type-check, or lint failure is reported once, as that failed command.
- Remove a finding only when the code proves it wrong. A plausible finding that could not be confirmed cannot be `must_fix`; report it as `should_fix` with the open question, or as an evidence gap when it is material to the decision.
- An unlikely trigger is not a refutation. When the consequence is a repeated charge or other non-idempotent write, lost or corrupted data, or a security exposure, a candidate dismissed only as rare stays in the report with its trigger, its consequence, and why it is unlikely; grade it `should_fix` or `suggestion` by impact and likelihood. Drop it only when the code makes the trigger unreachable, and cite that code.
- Apply the code verdict and delivery readiness rules independently; do not convert a delivery-only failure into a code finding, and never describe code approval as QA or release authorization. Meeting every requirement is not a `PASS`; a correctness, security or rule finding blocks on its own.
- Before recommending a fix for a `suggestion`, assess reachability, effectiveness, and cost with `references/suggestion-triage.md`; keep that rationale and its evidence local. Never use this step to downgrade a `must_fix` or `should_fix` or to expand scope to a `pre-existing` finding.

### 7. Submit the verdict to the selected PR

Only for a user-selected GitHub PR: finish by actually submitting, following “Submit the verdict” in `references/pull-request.md`, not by recommending an action. Report-only requests (for example “能不能 approve？”), security-only reviews, and historical replay stop at step 6. This step does not authorize merging, rerunning checks, or updating the PR.

## Output Shape

Use the user's language; default to Chinese for Chinese requests. Keep the result concise and evidence-backed. In a Chinese report, describe test names, check names, and assertion labels in Chinese by the behavior they assert; do not paste the English name, not even in parentheses; cite the test file path when the reader needs it. File paths, symbols, commands, and verbatim logs stay as they are.

- Put the conclusion first: `代码评审：PASS / BLOCK / UNVERIFIED` and `交付状态：…`. Then one requirement line (how many rows are met, and each row that is not), then the level, who chose it and why.
- A light report keeps the verdict, requirement line, level, round, scope, findings, script leads, evidence, gaps and final judgment, for a PR also the remote checks, unresolved threads and merge gate, and omits the sections that did not run; an omitted section is not an unchecked cell. Medium and heavy reports follow `references/report-template.md`.
- Order findings by `must_fix`, `should_fix`, then `suggestion`, security findings first within each; say explicitly when no blocking finding exists.
- For each finding give its location, cause, why it matters, when it occurs, what outcome it causes, then the fix direction. A `regression` quotes the removed or weakened line beside whatever replaced it. Include a code snippet only when applying it alone resolves the finding; describe a fix that spans several places in prose. For a defect inside drifted code, the fix direction is revert or split. Write each `suggestion` as one line: location, problem, fix.
- Report each hotspot's sweep in one line: rows applied, cells checked, defects, unreachable.
- When one piece of evidence rules out the most charitable reading of the change, name it and state what it rules out. Never manufacture significance for a routine finding.
- End with the code recommendation (`PASS / 建议代码评审通过`, `BLOCK / 代码评审不通过`, or `UNVERIFIED / 代码证据不足，暂不审批`) and a separate delivery status. A `PASS` can say “可 Approve；合并/发布仍待 …”.

## When NOT to Use

- Do not use for implementing requested fixes; review first, then use the appropriate implementation workflow if the user asks for changes.
- Do not use for a general architecture explanation with no code change to assess.
- Do not use for monitoring CI after the review is finished unless the user explicitly asks to wait or monitor.
