# Findings

Read this as soon as you have one candidate you may report, before grading it. A review with no candidate skips this file.

## Classify

- Treat each finding as one instance of a **defect class**, named by its mechanism rather than its symptom: a check present on one handler but missing on its siblings, a field mapped by one serializer but not another, a cache left stale by one write path, state written from an outdated snapshot, an error swallowed in one branch. Before reporting, sweep the whole scope for **siblings**: the same helper or field, sibling operations in the same unit, parallel implementations in other files. Report confirmed siblings with the finding.
- Give every finding a **cause** by what produced it, not where it surfaces; decide it from the pinned diff and the mechanism, since blame only dates a line (`git blame <base>..<head>` shows lines older than the change as `^` or a blank hash; an untracked file is new in full):
  - `introduced`: the change created it, made a dormant defect reachable or an existing one worse, or left in place a defect the original intent asked it to fix.
  - `regression`: the change removed or weakened behavior that was correct at the base and that the original intent did not ask to change, including through an untouched consumer of a changed contract, token, or default.
  - `pre-existing`: present at the base, not made reachable or worse, and not a defect the original intent asked it to fix. It is a `suggestion` whose fix belongs to a separate task: report it in its own section, at most three, most damaging first, with the count of the rest. A contract, workflow document, or test added by the same change does not make it this change's responsibility. A defect inside deleted code is gone with it.
- Leave out style nits and merely redundant comments unless a repository rule requires them, and what a formatter, linter, or type checker already enforces on that path; if the tool is configured but never runs on the path, its rule still counts. A `suggestion` must be worth the reader's time. A changed comment, docstring, or document that misstates the code, or a TODO the change already resolved, is a correctness finding.
- A path or keyword match prompts inspection, not a finding. Before reporting a repository-rule violation, check allowed alternatives, equivalent implementations and documented exceptions (including narrow, justified lint suppressions). Quote the exact rule, name its instruction file and scope, and show where the change breaks the invariant, why no exception applies and what safe alternative preserves it. Grade by impact and explicit policy. Keep checking ordinary defects even when a rule is satisfied.

## Confirm

- Reopen the cited file at the cited lines for every finding and confirm the quoted code is there at the reviewed revision; correct drifted line numbers (new-file coordinates).
- Then try to refute each finding as a reviewer who believes the code is correct: look for the upstream guard, another hunk that handles it, a definition or override elsewhere, a caller that makes the path unreachable, a test of the exact scenario, the instruction file's scope, and any in-code suppression. A compiler, type-check, or lint failure is reported once, as that failed command.
- Remove a finding only when the code proves it wrong. A plausible finding that could not be confirmed cannot be `must_fix`; report it as `should_fix` with the open question, or as an evidence gap when it is material to the decision.
- An unlikely trigger is not a refutation. When the consequence is a repeated charge or other non-idempotent write, lost or corrupted data, or a security exposure, a candidate dismissed only as rare stays in the report with its trigger, its consequence, and why it is unlikely; grade it `should_fix` or `suggestion` by impact and likelihood. Drop it only when the code makes the trigger unreachable, and cite that code.
- Before recommending a fix for a `suggestion`, assess reachability, effectiveness, and cost with `references/suggestion-triage.md`; keep that rationale and its evidence local. Never use this step to downgrade a `must_fix` or `should_fix` or to expand scope to a `pre-existing` finding.

## Write

- Order findings by `must_fix`, `should_fix`, then `suggestion`, security findings first within each; say explicitly when no blocking finding exists.
- For each finding give its location, cause, why it matters, when it occurs, what outcome it causes, then the fix direction. A `regression` quotes the removed or weakened line beside whatever replaced it. Include a code snippet only when applying it alone resolves the finding; describe a fix that spans several places in prose. For a defect inside drifted code, the fix direction is revert or split. Write each `suggestion` as one line: location, problem, fix.
- When one piece of evidence rules out the most charitable reading of the change, name it and state what it rules out. Never manufacture significance for a routine finding.

Completion condition: every finding has a cause and exact file lines, and its class has been swept for siblings.
