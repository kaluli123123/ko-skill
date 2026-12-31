# Dual-Agent Red/Blue Review Protocol

Read this whole file before starting R1 or R2. `SKILL.md` defines when each checkpoint runs.

## Agents

Use one Codex and one Claude reviewer, both at reasoning effort `medium`. Each runs in its own process and cannot see the other's output during a round. Run these from any host, with the brief on stdin and the repository as the working directory:

- **Codex:** `codex exec -m <slug> -c model_reasoning_effort=medium -s read-only - < brief.md`. Take the slug from `codex debug models`: ends in `-sol`, `visibility: list`, lowest `priority` number; if no slug matches, omit `-m` and record the default model Codex reports. Add `--skip-git-repo-check` outside a Git repository.
- **Claude:** use the first route that works:
  1. `claude -p --model opus --effort medium --tools "Read,Grep,Glob" --no-session-persistence < brief.md` (`claude auth status` must show `loggedIn: true`);
  2. `omp -p --model anthropic/<newest claude-opus ID from "omp models"> --thinking medium --no-session --tools=read,grep,glob < brief.md`;
  3. the host's own subagent tool, only if it can select an Opus model and restrict the reviewer to read-only tools.

If the newest Opus or Sol is unavailable, use the next-highest of the same family. If one family is unavailable, run two isolated agents of the other and report “not cross-model”. If neither is available, mark the review `blocked`; never simulate it in the main context. Record the actual model IDs and effort.

## Who executes

Reviewers only read. They make no edits, Git writes, or production instrumentation, and are not asked to run tests: read-only sandboxes block tests that write temporary files.

- A reviewer returns, for every claim, a `file:line` citation and an exact command or test/input to run, with the predicted result.
- The main agent runs those checks in a scratch copy outside the user's checkout and retains redacted output. Respect Stage 0 and permission limits; a check that cannot be run stays `pending`.
- A claim with neither a verified citation nor an executed result is an “unverified concern”, not a finding.

## Briefs

Every brief starts from: the redacted symptom inventory, the reproduction/loop command and its output, the repository path, and the review questions. Add only what the R1 challenge or R2 section below names. Never include credentials, cookies, user data, or signed URLs: reviewers are external services. Follow the repository's privacy rules.

Never include the main agent's reasoning, confidence, hypothesis ranking, or preferred option, and never ask reviewers to pick between named options.

## R1: root cause

1. **Independent diagnosis (blind).** Send both reviewers the same brief, without any root cause, suspected location, or proposed fix. Ask each for the causal mechanism with `file:line`, the symptoms it explains, and the check that would falsify it.
2. **Challenge.** Only after both answers are retained, state the main agent's localized cause as one neutral, falsifiable sentence, without its reasoning. Red tries to refute it; Blue tries to establish it. Both answer:
   - Is this mechanism sufficient for every recorded symptom?
   - Which symptoms or hypotheses remain unexplained?
   - Is any competing hypothesis, including those from step 1, still unfalsified?

If step 1 produces a different cause, test it as a hypothesis in Stage 5; do not discard it because it was outnumbered.

## R2: final fix

Add the diff and the confirmed root-cause sentence to the brief; the main agent's own assessment of the fix stays out. Red looks for a failing input or an unfixed sibling; Blue tries to establish that the fix holds. Cover:

1. **Fixed?** The main agent reruns the original, unminimized scenario and the Stage 2 loop; reading code alone does not count.
2. **Spread or sibling?** Search for the same pattern, contract, or shared state. List sibling call sites as fixed / also affected / unaffected, with reasons. Does the fix address the cause or only the symptom?
3. **Side effects?** List changed behavior, callers, shared state, and persistence/protocol boundaries. Then list second-order effects (what reacts to the change) and third-order effects (what those reactions cause over time) on other modules, user behavior, system complexity, and long-term maintenance. The main agent checks them with existing and characterization tests and maps them to the Stage 5b regression rows.
4. **Test validity:** with the fix reverted in the scratch copy, the regression test must fail again.
5. **Minimality:** the diff contains nothing unrelated to the confirmed root cause.

## Rounds and adjudication

Assign Red and Blue at random or arbitrarily for the first challenge round, and swap them if a second is needed. Run at most 2 challenge rounds per checkpoint; R1's independent diagnosis is not a challenge round.

Decide by executed results: no majority vote, no model as judge, no credit for rhetoric. If executed evidence conflicts, or the deciding check cannot be run, stop and give the user both evidence sets. A Red falsifier that reproduces fails R2 and counts as one fix attempt (Stage 7).

## Result

Report per review question: verdict, Red falsifiers and their execution results, Blue evidence, model IDs and effort, cross-model or fallback, rounds, and unresolved disputes. Unexecuted checks stay `pending`; a reviewer's approval cannot turn a hypothesis into proof. Open R2 items block Stage 8 completion.
