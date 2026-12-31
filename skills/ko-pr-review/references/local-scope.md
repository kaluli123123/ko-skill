# Local scope: unpushed commits, no upstream, nothing to review

Read this in workspace mode when `git log --oneline @{upstream}..HEAD` prints commits or fails, or when nothing is uncommitted or unpushed.

## Unpushed commits

- Unpushed commits are local changes too: list `git log --oneline @{upstream}..HEAD`. With no description of the change in the request, all of them are in scope and together form the requested change. When the request describes the change, commits outside it are preserved exclusions: name each, and state in the verdict that they are not covered and would ship unreviewed with a push.
- Diff committed work from `git merge-base @{upstream} HEAD`, never from the upstream tip, where a diverged upstream shows its own commits as reverse changes. When any unpushed commit is excluded, review the included ones commit by commit. Review `HEAD` → workspace as above, and state the commit count and uncommitted file count separately.

## No usable upstream

Without a usable upstream (none, gone, or a detached HEAD) there is no unambiguous base: say so, review the uncommitted changes, and offer HEAD's commits since its merge base with the integration branch the repository instructions name, if any, as a target instead of choosing it.

## Nothing to review

There is no change to review when nothing is uncommitted or unpushed and no target was named. Offer targets instead of choosing one: state the branch (or the detached SHA), its upstream (or, without one, HEAD's commits since the merge base with the named integration branch, if any), the branch's open PR, and the last commit's short SHA and subject, then wait. `HEAD~1..HEAD` is whatever landed last, often someone else's work, so it is never a silent default.
