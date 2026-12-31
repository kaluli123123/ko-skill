# Suggestion triage

Assess whether a low-severity suggestion is worth another change, CI run, and review. Use local evidence for all three questions:

| Question | Evidence to check |
| --- | --- |
| Can the failure happen? | Trace the real entry point and identify the conditions that reach the failure. |
| Would the proposed change work? | Check the affected path or run the smallest relevant test. |
| Is it worth doing now? | Consider impact, scope, and the cost of another review cycle. |

This assessment applies to `suggestion` only. Base `must_fix` and `should_fix` on evidence, and track pre-existing defects separately. Triage never replaces refutation. Remove a finding only when the evidence disproves it.

Record the decision and rationale with the suggestion. Keep skipped suggestions visible. If material facts are missing, record what is missing and leave the decision open.

Keep source excerpts and review facts local. The optional [formatting helper](../scripts/triage_suggestion.py) reads JSON with a suggestion, a code excerpt and at least three verified facts. It emits a local checklist with the suggestion, facts and questions. It omits the code excerpt and makes no network requests.

Run it from the skill directory, the one that holds `SKILL.md` (`.agents/skills/ko-pr-review/` in a repository checkout):

```bash
python3 scripts/triage_suggestion.py input.json
```
