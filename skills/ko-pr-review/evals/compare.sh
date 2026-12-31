#!/bin/bash
# Compare two versions of this skill on the same cases.
# usage: compare.sh <old-skill-dir> <new-skill-dir> <output-dir> [extra skill-up run flags]
# The copies are renamed so an installed ko-pr-review cannot shadow the version under test.
set -e
suite=$(cd "$(dirname "$0")" && pwd); old=$1; new=$2; out=$3; shift 3; mkdir -p "$out"; out=$(cd "$out" && pwd)
# Turn base/ + change/ into a git repository: base is committed, change is the work to review.
build() ( cd "$1"; git init -q -b main; mv expect.args .git/expect.args
  git config user.email eval@example.com; git config user.name eval
  printf '.claude\n.codex\n.agents\nbase\nchange\n' >> .git/info/exclude
  cp -R base/. .; rm -rf base; git add -A; git commit -qm "Base"
  if [ -x .tools/gh ]; then
    git clone -q --bare . .git/remote.git; git remote add origin https://github.com/acme-demo/notes.git
    git config url../.git/remote.git.insteadOf https://github.com/acme-demo/notes.git
    git checkout -qb coupon; cp -R change/. .; rm -rf change; git add -A; git commit -qm "Normalize coupon codes"
    git push -q origin coupon; git checkout -q main; git fetch -q origin; git branch -qD coupon
  else cp -R change/. .; rm -rf change; fi )
for v in old new; do
  d="$out/$v/review-under-test"; rm -rf "$d"; mkdir -p "$d"; cp -R "${!v}/." "$d"; rm -rf "$d/evals"; cp -R "$suite" "$d/evals"
  sed -i.bak 's/^name: .*/name: review-under-test/' "$d/SKILL.md"; rm "$d/SKILL.md.bak"
  sed -i.bak 's/用 ko-pr-review 技能/用 review-under-test 技能/' "$d"/evals/cases/*.yaml; rm "$d"/evals/cases/*.bak
  for r in "$d"/evals/fixtures/repos/*/; do build "$r"; done
  skill-up run "$d/evals/eval.yaml" --output-dir "$out/$v/results" "$@" > "$out/$v.log" 2>&1 & 
done
wait; tail -n 15 "$out/old.log" "$out/new.log"
# Compare tokens, not money: prices differ between tools and models. Use --engine to run the same cases on another tool.
python3 - "$out" <<'PY'
import glob, json, sys
def load(v):
    f = sorted(glob.glob(f'{sys.argv[1]}/{v}/results/iteration-*/result.json'), key=lambda p: int(p.split('iteration-')[1].split('/')[0]))
    return {c['case_id']: c for c in json.load(open(f[-1]))['case_results']} if f else {}
old, new = load('old'), load('new')
print(f"{'case':12} {'old in/out tokens':>22} {'new in/out tokens':>22}")
for k in sorted(old | new):
    s = [f"{c.get('input_tokens', 0):,}/{c.get('output_tokens', 0):,} {c.get('status', '')}" if (c := x.get(k)) else '-' for x in (old, new)]
    print(f'{k:12} {s[0]:>22} {s[1]:>22}')
PY
