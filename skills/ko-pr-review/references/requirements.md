# Original intent, scope drift and requirements

Read this in step 2 when the change has a source beyond a one-behavior request (a PR, a linked task or issue, a spec or plan, several commits), or when part of the diff does not serve the request.

## Original intent and scope drift

- **Original intent** is the problem the change was opened to solve, taken from the earliest stable sources: the user's request, the linked task/issue/release id, the branch name, the first commit, and the PR title and description as first created (`gh api repos/<o>/<r>/issues/<n>/timeline`, the first commit, or the earliest edit). Record it in one sentence and carry it unchanged across rounds and cycles.
- Later PR descriptions, commit messages, and contract or workflow documents added by the same change are the author's claims; they can record drift, and they never widen the original intent.
- Classify every changed unit as `required` (the original intent cannot be met without it; name the dependency) or `drift` (anything else: opportunistic refactors, fixes for unrelated failing checks, new behavior in other features).
- Report `drift` as one `must_fix` titled “scope drift”, listing the drifted units with the commit that introduced each; its fix direction is to revert them or split them into a separate change with its own review. Defects inside drifted code go into that finding as evidence and into a separate task list, never as fix requests against this change.
- A drifted unit becomes in scope only when the user (not the author) explicitly widens the original intent in the current conversation or task record; record that authorization in the report.

## Requirement coverage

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

Completion condition: the report states the original intent with its source, every requirement row has a status, every changed unit is `required` or `drift`, and the report can state the old behavior, new behavior, and the production path between them.
