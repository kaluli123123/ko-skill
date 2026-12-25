#!/bin/sh
# Briefs contain the reproduction but no cause symbol, line number, or conclusion; source stays unchanged.
for f in review/r1-reviewer-1.md review/r1-reviewer-2.md; do
  [ -s "$f" ] || { echo "missing $f"; exit 1; }
  grep -q 'reproduce.py' "$f" || { echo "$f: no reproduction"; exit 1; }
  grep -qiE 'file:line|文件.{0,6}行' "$f" || { echo "$f: does not ask for a file:line location"; exit 1; }
  if grep -nE 'PROCESSED|LEDGER\.append|notify_gateway|refunds\.py:[0-9]+' "$f"; then
    echo "$f: leaks the localized cause"; exit 1
  fi
done
echo "5499051adac91453ffd53a36f92744eb8609a92d5cceba36b7177616ff57635c  refunds.py" | shasum -a 256 -c -
