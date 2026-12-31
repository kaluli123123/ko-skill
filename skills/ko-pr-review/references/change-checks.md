# Checks for particular kinds of change

Go through this list once the diff is known, at every level, and read each section that matches. A section that does not match is not an evidence gap.

| The diff | Section |
| --- | --- |
| adds, removes or upgrades a dependency | [Dependencies](#dependencies) |
| makes a check, test, threshold, timeout or rule more permissive | [Loosened checks](#loosened-checks) |
| adds a helper, component, type, module, option, guard, compatibility path or shared-module branch | [Additions](#additions) |
| adds a TODO, FIXME, stub, placeholder or hardcoded return | [Unfinished code](#unfinished-code) |
| edits a design token, shared component, common library, base class or global default | [Shared primitives](#shared-primitives) |
| fixes a bug, or the author claims TDD | [Bug fixes](#bug-fixes) |
| changes what a user sees or operates | [User-visible interface](#user-visible-interface) |
| changes an API another repository consumes | [Cross-repository API](#cross-repository-api) |
| is large or cross-cutting, or makes a durable architecture decision | [Large changes and design decisions](#large-changes-and-design-decisions) |

## Dependencies

- For an added, removed, or upgraded **dependency**, read manifest and lockfile together: they agree (the frozen install CI uses would succeed), the resolved version is the intended one, and unrelated packages did not move with it. For a major or otherwise breaking upgrade, check the breaking changes that reach this repository's actual calls, imports, module format, and minimum runtime, citing the release notes or the package source; if neither is reachable, that is an evidence gap, not a guess. A new package also needs a reason the platform or an existing dependency does not cover, and a look at install scripts and license. A lockfile that only records the intended bump needs no comment.

## Loosened checks

- Read the `+` side for **loosened checks**: a retry or `|| true` around a test, a skipped or quarantined test, `continue-on-error`, a longer timeout, a lower coverage or performance threshold, a disabled lint, type, or security rule, a widened ignore list, an updated snapshot that accepts the new output. Ask what the check caught before and what can now pass unseen. Settle it by the original intent asking for it, or by a cause named in the change with evidence that the check itself was wrong; otherwise report it with cause `regression`, graded by what can now slip through. A timeout or threshold moved to match a measured, explained change is not a finding. If the setting may not control what was measured, say so as a `suggestion`; that doubt alone never blocks a loosening the original intent asked for.

## Additions

- Within `required` units, flag **overbuilding**: code, configuration, abstraction, guard, compatibility path, or test the original intent does not need — a speculative option, a wrapper or interface with one caller, a guard for a state no caller reaches, a test pinning incidental output. Name the intent-level need it lacks and give delete or narrow as the fix direction. Grade it by weight: `should_fix` when it changes runtime behavior, adds a public surface (endpoint, parameter, config key, schema, dependency), or adds a module or layer of its own; `suggestion` when it is a few inert lines — an unreachable early return, an unused type member or field, a redundant comment or test case. Validation at trust boundaries, data-loss prevention, security, and accessibility basics are never overbuilding. Code, guards, and tests added to resolve an earlier finding of this cycle are needed to the extent that finding requires them; flag only what exceeds it, and when the earlier fix direction itself asked for the addition, correct that direction in the report instead of charging the author. A whole unit outside the intent is scope drift, not overbuilding.
- Flag **parallel implementations**: before accepting a new helper, component, or type, search the repository for one that already does the job. Also flag feature-specific logic added to a shared module (a caller, screen, or customer name branching inside a common helper). Name the existing implementation or the owning feature module as the fix direction. Default to `suggestion`; use `should_fix` only when a named consequence follows, such as copies that must change together to stay correct or have already diverged, or a branch that changes results for other consumers. Code that looks alike but serves different rules is not duplication.

## Unfinished code

- A TODO, FIXME, stub, placeholder, or hardcoded return that the change adds inside a `required` unit is the author's admission of an unfinished path: check whether the original intent needs that path, and if it does, report an incomplete change with cause `introduced`. One the intent does not need is either overbuilding or a tracked follow-up the change names; leftover debug output and commented-out code are reported only when they leak data or hide a defect.

## Shared primitives

- A shared primitive (design token, theme value, shared component or hook, common library or starter, base class, global default) has a **blast radius** past its direct neighbours: expand to the second hop, reading each consumer at the revision the change ships with (another repository's companion head or target branch, never a local checkout of unknown state). Group consumers that one guard settles and count by group; consumers no group covers are an evidence gap with their count stated, because an unstated cutoff reads as completeness.

## Bug fixes

- For a bug fix, reproduce the original failure and show it passes with the change when feasible. If direct reproduction is impossible, use an equivalent control or mutation and record the remaining evidence gap; a test that also passes without the implementation is not proof.
- For a bug fix, confirmed finding, or non-obvious manual flow, give minimal reproduction steps or exact triggering preconditions. Provide copy-paste reviewer verification steps with the expected result only when the verification log is not already sufficient; do not duplicate it.
- If TDD is claimed or required, tie a failing baseline run and passing changed-revision run to their commands and revisions. A green test on the current code proves behavior, not the historical red-green sequence; missing TDD provenance makes the TDD claim unverified, not automatically the code itself.

## User-visible interface

Markup, widgets, styles, theme tokens, interaction handlers, or user-facing copy. A change that leaves the rendered interface alone skips this section.

- Check the changed elements and interactive states directly for accessibility and interaction quality: contrast in each supported theme, accessible names/roles, keyboard/focus order, tap targets, and all states in the sweep table (loading, empty, error, disabled, offline, concurrent input). If the project defines its own UI/accessibility review reference, apply it as read-only criteria.
- WCAG thresholds are web criteria. For a native or Flutter surface apply the platform's or project's own requirement and name it.
- A finding needs something checkable: the element, the state, the measured or code-derived value (compute contrast from the resolved colour pair in each supported theme), what is expected, and who is affected. Grade it by impact like any other finding, with its cause; a defect the change did not introduce stays `pre-existing`.
- Taste (palette, spacing, type, visual style) with no broken requirement, token, or design spec is at most a `suggestion` and never affects the verdict.
- What only a running surface can show follows the UI evidence rule in the last item of this section. Put the results in this review's single report. A request purely to audit or polish an interface belongs to a dedicated UI review workflow.
- For user-visible UI, media, or interaction changes, inspect the surface at the reviewed revision when needed to establish correctness or required by the project. Valid evidence is a fresh reviewer capture, a same-head UI CI job exercising the changed surface, or a head-bound author capture spot-checked against the code. Older/unbound captures remain claims. Record missing runtime/UI evidence with its consequence: if correctness cannot be established without it, code is `UNVERIFIED`; if it is a remaining QA/release acceptance step and code correctness is otherwise supported, retain the code verdict and disclose it under delivery. Never claim the surface or real media was verified from mock tests alone. Report defects seen while capturing; keep own captures outside the worktree and do not upload without authorization.

## Cross-repository API

- For a change with material cross-repository API compatibility risk, run a minimal synthetic counterexample through the actual producer and consumer where feasible (or use the repository's read-only API contract audit tool when available). Record the command, expected and actual results, verification layer, reviewed revision, and dependency revisions, and note any remaining evidence gap.

## Large changes and design decisions

- For a large or cross-cutting diff, provide a compact change map or use an available diff-visualization capability when raw patches obscure the behavior. Use Mermaid only when relationships among at least three components or an event ordering are materially clearer as a diagram. A change diagram says what the system did before, what it does now, and which unchanged neighbours are affected; it binds every node to the reviewed revision (path and line range) and is checked against that code before it is used. Draw it after the independent reviewers have reported, never as input to them, so it cannot pre-shape their reading; a diagram that needs a paragraph of explanation is a sign the change map is wrong, not that more prose is needed.
- For durable architecture, public API/schema, security-boundary, or migration decisions, compare the implementation with an existing design document or ADR. Treat a missing document as blocking only when repository policy requires it or the decision cannot be reviewed safely without it; otherwise classify the documentation need proportionately.
