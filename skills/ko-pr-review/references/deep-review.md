# Medium and heavy review

Read this at the medium and heavy levels, as soon as the level is known. It adds to the steps in SKILL.md; it does not replace them.

## Scope and rules (step 1)

- Pin the **review policy** separately from the diff. Higher-priority instructions still govern. Use the repository's designated trusted policy revision, otherwise the trusted PR target tip (not the merge base). For local work use the trusted pre-change revision: `HEAD` for uncommitted-only work, the upstream merge base when unpushed commits are included, or the resolved comparison base for a commit/range. Never substitute an unrelated checkout or assume an author-selected ref is trusted.
- Record the rule source ref, full SHA, paths and scope; give every reviewer the same snapshot. Review proposed rule edits, deletions and new exceptions as changes. A suppression added by the patch is valid only if existing policy permits it and the evidence supports it.
- Distinguish confirmed absence of a rule from an unreadable or untrusted source. If uncertainty could change approval, record the gap and withhold `PASS` (`UNVERIFIED` absent a proven blocker). Recheck policy identity before verdict and submission; if it moved, refresh affected judgments even on unchanged head.
- Match each changed file against the checks the repository defines for its path and record which rule applied to which files. A path with no rule is not a finding.

## Attack surface and hotspots (step 2)

- Map the **attack surface**: for every changed production or configuration file, the user inputs (request parameters, headers, body, path and URL parts, deep links, uploaded files, device payloads), database queries, authentication and authorization checks, session and state operations, external calls (HTTP clients, webhooks, presigned URLs, queues, model providers), cryptography and secrets, and log or error output carrying user data that its added, changed, or removed lines touch or feed. Write `none` for a file whose lines reach none; tests and documents are `none` unless they configure production.
- Rank **hotspots** by how much hidden damage a defect there could do: `required` units the change touches that involve state written by async work, entry points and wiring, a non-empty attack surface, persistence and contracts, failure and recovery, lifecycle and resources, startup, instances sharing persisted state, types and invariants, or new variants and states. Give them the deep pass first. A `drift` unit gets a ledger pass, not a sweep.

Completion condition: every changed file has its attack surface listed or `none`, and the hotspots are ranked.

## Inspection (step 3)

- Keep a per-file ledger keyed by `(path, status)`; the same path can appear twice when a staged deletion is followed by an untracked recreation. Do not skip a file because it is small or secondary to its group.
- Review related files as one unit: interface and implementation, producer and consumer, DTO/mapper/migration, and locale or config variants of the same resource. Check it for inconsistent updates, missing counterparts, and broken contracts. Work through a large diff in bounded batches of such units.
- At medium and heavy, run the sweep in `references/hotspot-sweep.md` on every hotspot. Following one path finds the first defect; the sweep finds its neighbours. A hotspot reported only in prose counts as unswept, and the decision is `UNVERIFIED`.
- Verify tests assert externally meaningful behavior and cannot pass for the wrong reason. Map each new branch, error path, boundary, and negative validation case to a test or another named piece of evidence, and grade an uncovered one by what its failure would break: data loss, a security hole, or a user-visible error is a finding; a trivial accessor is omitted.
- Report each hotspot's sweep in one line: rows applied, cells checked, defects, unreachable.

Completion condition: every hotspot sweep has no unchecked cells, and every changed line has a defensible relationship to the requested functionality or is reported as scope drift.

## Impact (step 4)

- Identify affected modules, endpoints, schemas, callers, consumers, jobs, and deployment/runtime configuration. The impact scope is the diff plus its unchanged direct neighbours: every caller, consumer, data store, and external interface the changed code reaches. Record them as a short adjacency list (`changed unit → unchanged neighbour → what was checked there`); a neighbour named only as "callers" is unchecked.
- For local changes intended to be committed, distinguish “current workspace passes” from “the exact tracked patch is self-contained”: a build that succeeds only because of an untracked dependency does not prove the latter. If unrelated tracked changes would ship with the same patch, a bounded functional review is not a commit-ready `PASS`.
- When testing a range at its right endpoint, keep the diff anchored to the user's operator (`A` for `A..B`, merge base for `A...B`).

## Verification (step 5)

- Derive required checks from repository instructions, affected package scripts, CI configuration, and changed file types; label any additional checks optional. Run the narrowest behavioral test that proves the changed functionality first, then the affected module's required full test/build command.
- For uncommitted workspace changes, test in place when isolation would omit required local state, and report workspace evidence separately from patch-self-containment evidence.
- Record each command's working directory, exact revision/artifact, exit code, pass/fail/skip counts, evidence level (`static`, `unit/mock`, `integration`, `real runtime`, or `remote CI`), and concrete blocker. Mock-only evidence cannot establish real-runtime behavior.
- Under a read-only sandbox, toolchains that write caches (Flutter, Xcode, Gradle) fail before any test starts with `Operation not permitted`. Record that blocker once and continue statically; every hotspot sweep stays required.
- Keep evidence lean: add an artifact only when it proves a named claim or materially reduces reviewer effort.

Completion condition: each correctness claim names fresh verification evidence or an explicit verification gap; code-approval prerequisites and delivery gates have named sources and separate outcomes.
