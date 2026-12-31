# Rule maintenance and blind replay

## Maintaining repository review rules

When a confirmed `missed-earlier` finding or repeated review feedback exposes a consequential, non-obvious constraint, propose a short rule in the nearest `AGENTS.md` covering the affected paths (root only for repository-wide constraints). State the trigger, outcome to preserve, consequence and a safe alternative. Keep project details out of this shared skill and mechanical checks in CI. During review, suggest only; never edit rules or enforce a proposal as existing policy.

When adding or revising a rule, not on every PR, compare reviews with and without it on the same four small diffs. Prefer sanitized historical cases. For example, if concurrent callers must wait for the current operation:

| Case | Expected review |
| --- | --- |
| Busy branch returns an already completed result | Locate the early completion, cite the rule, explain impact and priority, and suggest returning the in-flight result. |
| Busy branch directly returns the in-flight future | No violation; an explicit `await` is unnecessary. |
| Only the button label changes | No concurrency comment. |
| Safe future reuse plus an unrelated out-of-bounds access | Report the bounds bug, not the safe reuse. |

Narrow noisy rules and replay the cases. Omit rules that add no useful signal. Missing rule evaluations alone do not block an application PR.

## Blind historical replay

Only for an explicitly requested evaluation, never a routine PR gate. Keep fixtures and results isolated from live review records, counters and approvals. Never write to a PR during replay. External uploads or paid runs require separate authorization.

1. **Freeze the cases.** Trace later fixes back to the PRs that introduced the bugs. Verify each known mechanism and trigger before scoring. Pair each PR with a similar change without known defects. Start with three pairs if available; report actual counts. With 20 or more bug-introducing PRs, reserve about a third of the pairs for a final aggregate-only check. Keep related fixes and duplicate mechanisms in the same split.
2. **Blind the reviewer.** Give each run a fresh, read-only snapshot of the original base, pre-merge head, applicable policy and original intent. Keep labels, later history, fixes, review comments, memory and earlier outputs out of reach. Exclude contaminated or unreconstructable cases from both arms and list why. Use the normal inspection and verification rules without live PR actions.
3. **Compare like for like.** Freeze model, effort, tools, fixtures and rubric. Vary only the rule or skill under test, recording both versions. Measure baseline variation with two batches before tuning. Default to three independent runs per PR per batch, including the candidate batch. Keep incomplete comparisons separate; never score failed runs as clean. Evaluate the untouched holdout only after freezing the candidate.
4. **Score after sealing outputs.** Match findings by mechanism and trigger, not wording. Recall = known bugs reported as `must_fix` or `should_fix` in a strict majority of runs divided by known bugs. Miss rate = 1 − recall. Noise = unique issue comments per control review, averaged across runs, excluding independently confirmed real defects. Count duplicates once per run; report blocking noise separately. Use majority only for measurement, never for approval.
5. **Report both arms.** Show counts, denominators, exclusions, regressions and uncertainty. Use `N/A` for empty denominators. On a small pilot report case outcomes, not a generalized improvement. Check whether quieter reviews dropped real findings; do not claim a gain within baseline variation.
