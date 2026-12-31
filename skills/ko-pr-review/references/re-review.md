# Round 2 and later

Read this when an earlier review round of the same change exists.

## Rounds and the change key

- A round is one complete assessment of the same logical change after a distinct fix attempt. The first is `1/7`; extra inspection, tests, or independent opinions on the same artifact stay in that round.
- Before declaring `1/7`, search available task and review records for the change key and for unresolved cycles under the container key. A match keeps its counter across commits, force-pushes, new tasks, handoffs, and renamed findings; if its count cannot be recovered, require human confirmation instead of resetting it.
- The counter increments only after a new fix attempt. Round 7 is the last: unless it is `PASS`, label the outcome `HUMAN_CONFIRMATION_REQUIRED` and stop. No review may be numbered `8/7`.

## Reviewing a later round

- On round 7, `PASS` completes the review. On `BLOCK` or `UNVERIFIED`, stop the automated review-fix loop, label the outcome `HUMAN_CONFIRMATION_REQUIRED`, and summarize unresolved findings, attempted remedies, evidence gaps, and the concrete decision needed.
- Before the sweep, classify the new fix commits against the original intent. A fix commit that touches units outside the original intent extends the drift finding; the recommendation is to revert or split, and the drifted units get no new fix requests in this cycle.
- When the same hotspot has produced findings in two or more rounds and lies outside the original intent, the recommendation is to split it out, not another fix round.
- When findings across two or more rounds share one root cause inside the original intent (each exit resets a flag by hand, each caller repeats a check), say so and recommend the structural fix that removes the class, such as one owner for the state, a `finally`, or a type that rules the state out, instead of another point fix. Name the earlier findings it covers. The current defect keeps its own severity; the redesign is its fix direction, not an extra finding, and stays within the original intent.
- The target is the whole current revision. A caller's focus (for example “重点确认 X 是否修复”) orders the work; it does not narrow it. Verify the fix, then rerun every hotspot sweep on the current revision, including cells the fix did not touch.
- Record `git diff --shortstat <base>` for the current revision next to the previous round's figure (round 1 records the baseline). Growth that neither the original intent nor the fixes for earlier findings of this cycle explain is evidence for the scope drift or overbuilding finding; name the units that grew.
- For each new finding, check whether its cited lines already existed in an earlier reviewed revision (`git log -L`, `git blame`, or `git diff <earlier-head> -- <path>`). Label it `introduced-by-fix (<sha>)`, `missed-earlier (present since <sha>)`, or `pending-confirmed` when an earlier round's pending candidate is now confirmed by new evidence. A `missed-earlier` finding means its class was under-swept: name the matrix row and the cell that should have caught it, record the entry point, state, or assumption the earlier round missed (write `unknown` when it genuinely is; never invent a reason), add the missing cells to that hotspot's matrix (or add the missing row), and rerun the whole matrix for that hotspot across the scope before reporting. Then check every path with the same mechanism for the same omission. A `pre-existing` finding records its origin only; the re-sweep is for defects this change caused.
- When earlier rounds already reported a finding in a hotspot, treat that hotspot as one where reading has failed: follow the interleaving model for it even if the cell count is below the threshold.
- Carry the requirement rows forward and settle each one again on the current revision; a fix can undo a row that was `met`. If the earlier report has no rows, build them from the sources now. An unmet row that was already unmet in an earlier reviewed revision is `missed-earlier`.

## Carrying a cycle forward

- Adding unrelated changes to an existing artifact or PR does not reset its unresolved cycle. A separately scoped target may receive its own cycle, but the combined deliverable cannot `PASS` while an older included cycle remains blocked or escalated.
- Human confirmation chooses the next action: accept an explicitly stated `should_fix` risk, select a fix, narrow or stop the work, or authorize a new bounded cycle. A continued cycle requires a new cycle ID, starts at `1/7`, and retains the prior cycle's `7/7` escalation record. Before a new cycle starts, restate the **original intent** (step 2) and the current **scope drift** list; the new cycle covers that intent, and drifted units are reverted or split out rather than re-bounded into it.
- A finding or evidence gap carries across rounds until revision-bound new evidence or an explicit requirement change resolves it. Risk acceptance cannot erase a `must_fix` or missing evidence material to code correctness. A delivery gate remains blocked until it passes, but does not turn an otherwise passing code review into `BLOCK`. Human confirmation cannot convert code `UNVERIFIED` to `PASS` without resolving the material uncertainty.

### A re-review arrives without a round counter

**Cause:** A handoff or prior review report omitted the iteration state.

**Action:** Resolve the stable change key and recover the counter from the same change's task history, review reports, or artifact lineage. If a matching cycle exists but the count remains unknown, request human confirmation; never reset it to `1/7` merely because the request or agent does not mention prior rounds.

### Each round finds one more defect that was already there

**Cause:** Earlier rounds stopped at the first confirmed instance of a defect class, or the re-review checked only the fix.

**Action:** Follow “Reviewing a later round”: label the finding `missed-earlier`, rerun every hotspot sweep and the class's sibling sweep across the whole scope, and report every confirmed sibling in this round. A `pre-existing` finding records its origin only.
