# Pull request reviews

Read this when a GitHub PR is the review target. It adds to SKILL.md steps 1–6; it does not replace them.

## Resolve the PR

- Use when the user supplies a PR URL/number or explicitly requests PR approval.
- Read repository/PR identity, title, author, base/head names and object IDs, merge base, commits, changed files, draft/review state, merge state, branch-protection status, and remote checks when GitHub access is available.
- If the PR cannot merge, identify whether the cause is a conflict, stale branch, branch protection, missing review, failed or pending check, unresolved conversation, or another explicit gate.
- Read review states for delivery gates early. In a fresh independent review, inspect the source and record initial candidates before reading specific human or bot findings. Verify those findings against source afterward. When asked to adjudicate existing feedback, read the named feedback first and report a targeted assessment. Record unresolved threads and outstanding `CHANGES_REQUESTED` separately. Treat them as enforced merge gates when required by platform or project rules. Preserve other reviewers’ vetoes.
- Keep local verification distinct from remote CI; neither substitutes for the other.
- Snapshot repository/PR identity, base/head object IDs, merge base, commit list, changed-file count, draft/review/merge state, and named remote checks, so all evidence is tied to the observed head revision.
- A check, review, PR-body metadata, or merge-state change on the same head requires refreshing delivery facts, not discarding code evidence; reassess code only if the new facts affect its scope or correctness.

## Remote checks and delivery gates

- Report **delivery readiness** as `READY`, `BLOCKED`, `WAITING`, or `UNVERIFIED`, separately from the code verdict. List actual platform-required checks and explicit project merge/QA/release gates with their sources, and state the exact merge-gate state. Failed non-required CI remains visible as advisory evidence; do not invent a hard gate. If delivery facts alone are unavailable, retain the code verdict and mark delivery `UNVERIFIED`. `PASS` with delivery `BLOCKED` or `WAITING` is valid and can be approved when authorized, with the remaining conditions disclosed. A check failure that reveals a code defect or leaves material correctness uncertain also counts in the code verdict.
- GitHub check conclusions are the source of truth for remote CI. Failed or pending delivery checks do not by themselves require `Request changes`. Honor a repository rule that explicitly makes a named check a prerequisite for code approval, and cite that rule rather than inferring one from a merge or release requirement.
- In PR mode, read the remote checks against the **actual required set**: base-branch rulesets (`gh api repos/<o>/<r>/rules/branches/<base>`) and classic branch protection (`gh api repos/<o>/<r>/branches/<base>/protection/required_status_checks`; a 404 on that endpoint means no classic required checks, not that rulesets are absent). If neither configures required checks, record `platform required checks: none`; do not promote all CI to required. Separately list explicit project gates and whether they govern code approval, merge, QA, or release, quoting their source. Other checks are advisory to delivery, but their evidence can still reveal a code defect. A required check not started is pending, never green by omission. For repeated runs use the newest attempt of the same trusted check identity and triggering event; do not let another App/creator's success erase a failure. Report failed, pending, skipped, unavailable, and advisory states precisely; local commands cannot establish remote success.
- When the base branch moved after the head's last green run, compare the new base commits with the PR's files (`gh api repos/<o>/<r>/compare/<old-base>...<new-base>`). Overlapping files make the gate `stale` even when GitHub reports the PR mergeable; name the overlapping files.
- For each failed check, decide whether the change causes it: compare its area with the diff and inspect base/recent-run evidence. A pre-existing or flaky failure blocks delivery only if it belongs to an actual required check or explicit project gate; it does not alone block code approval. A regression demonstrated by an advisory check still blocks the code verdict. Recommend a rerun or separate tracking where appropriate; do not rerun without authorization or repair unrelated code to make this PR green.
- Diagnose opaque flow errors with the checker/policy revision pinned by that run and current PR metadata. A generic code such as `OTHER_BLOCKED` does not establish that an outstanding review caused the failure. Verify task-link syntax and accepted resource types against that checker; do not assume the link must be an Issue when commits or other task records are accepted.

### Local verification passes but the PR is still blocked

**Cause:** A remote check is failed or pending, the branch is stale or conflicting, branch protection is unsatisfied, or a required review is missing.

**Action:** Report the supported code verdict separately from the sourced delivery gate. `PASS` may be approved when authorized even while merge-required CI is pending/failed, unless an explicit repository code-approval prerequisite applies. Never claim merge/QA/release readiness or bypass the gate.

### GitHub checks are green but the code has a blocking defect

**Cause:** CI does not cover the failing production path, boundary condition, or incomplete change set found during review.

**Action:** Report the code defect as `must_fix`. Green CI is evidence, not permission to override a blocking finding.

## Submit the verdict

When the user selects a GitHub PR for review, submit the mapped action without asking again unless a governing rule requires separate authorization. Stop at step 6 for local/commit reviews, report-only or recommendation-only requests (for example “能不能 approve？”), or historical replay. Never write to a PR merely discovered from the local branch.

1. Immediately before the write, refresh the target PR's head/base, open/merged state, and governing rules. Do not submit if the PR closed, the head is unreadable or changed, or the reviewed evidence is no longer valid. Refresh CI and review states for delivery reporting; do not wait for them to pass before submitting a code verdict.
2. Map the **code verdict** to a GitHub review event:
   - `PASS` → submit `APPROVE` immediately when authorized. Pending, failed, skipped, or unavailable CI, outstanding reviews, and merge blockers are not reasons to withhold it. Report them separately. Withhold approval only when the user named a review level below what the change needs or a consolidated recheck had no panel (submit `COMMENT` and name the uncovered risk; see “Review Level” in SKILL.md), evidence needed for code correctness is missing, a code finding remains open, or an explicit rule makes a check a code-approval prerequisite.
   - `BLOCK` → `COMMENT` with the confirmed findings or unmet code-approval prerequisite.
   - `UNVERIFIED` → `COMMENT` with the evidence gap, never `APPROVE`.
   - Use `REQUEST_CHANGES` for `BLOCK` only if explicitly requested or required by governing rules, never solely for delivery gates. For an approval-only request, keep non-passing results in chat. Do not dismiss other reviews, bypass checks, merge, or enable auto-merge.
3. Put the full reviewed SHA in the report, replace local paths with repository-relative paths, and link each finding to `https://github.com/<OWNER>/<REPO>/blob/<full reviewed head SHA>/<path>#L<start>-L<end>` with one line of context on each side. Submit with the verified `owner_repo`, `pr`, `reviewed_sha`, `event`, and report file `body_file`:
   ```bash
   gh api --method POST "repos/$owner_repo/pulls/$pr/reviews" \
     -f "event=$event" -f "commit_id=$reviewed_sha" -F "body=@$body_file"
   ```
   The explicit `commit_id` keeps the review tied to the inspected revision if the head moves after the preflight. If the authenticated user is the PR author, use `gh pr comment "$pr" --repo "$owner_repo" --body-file "$body_file"` for an authorized non-passing comment. A self-review at `PASS` cannot approve; post a fallback comment only if authorized.
4. Confirm GitHub recorded the event: check the response or read back the review's `id`, `state` (`APPROVED`, `COMMENTED`, or `CHANGES_REQUESTED`), `commit_id`, and `html_url`. For a plain PR comment, confirm its URL. If the write result is uncertain, look for the matching record before retrying; do not claim success without it. Report the reviewed SHA and action link, or the specific blocker. If the sandbox cannot reach GitHub, return the report and pending action for the authorized caller; do not call it submitted.

## Examples

User says: “评审 PR #42，CI 绿了能不能 approve？”

Result: report without posting, because the user asked whether approval is appropriate. “评审 PR #42” without that qualifier completes step 7 and returns the recorded GitHub action link or its blocker.

User says: “复审 PR #57”，the PR was opened to add a missing file to a Docker build; later commits rewrote a feature's runtime state handling to get an unrelated flaky E2E check green.

Result: original intent = the Docker build input. The build change is reviewed in depth; the runtime rewrite is one `must_fix` “scope drift” whose fix direction is to revert or split it, and defects found there go to a separate task. The flaky check's remedy is a rerun plus a tracking task.
