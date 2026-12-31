#!/usr/bin/env python3
"""Suggest a review level (light, medium, heavy) from the diff alone. Calls no model and changes nothing.

    review_level.py --base <rev> [--head <rev>] [--repo <dir>]

Without --head it reads the working tree, untracked files included. The suggestion comes from paths, sizes and
words on changed lines, so it is a starting point: the reviewer raises it when the code shows a heavier risk.
"""
import argparse
import os
import re
import subprocess
import sys

SMALL_LINES, SMALL_FILES = 30, 3      # light: a small change with no risk word
RISK_LINES = 150                      # heavy: this much code in an area that is only sometimes risky
BIG_LINES, BIG_FILES = 400, 25        # heavy: size alone

# Heavy wherever the word appears on a changed production line or in its path.
STRONG = {
    'money': 'pay payment payments payout refund refunds invoice invoices checkout stripe paypal iap coupon coupons redeem redemption',
    'identity and access': 'auth oauth login jwt presigned cognito mfa otp password credential credentials permission permissions rbac tenant tenants acl csrf cors',
    'private data': 'gdpr consent patient patients encrypt encryption decrypt crypto secret secrets anonymize erasure',
    'stored data': 'migration migrations purge backfill',
    'concurrency': 'mutex idempotent idempotency lease fencing',
}
# Everyday words here: they rule out light, and are heavy only in a larger change.
WEAK = {
    'orders and prices': 'order orders price pricing subscription subscriptions quota billing',
    'session and sharing': 'session sessions token role roles share signature',
    'storage': 'schema delete transactional retention storage sqlite',
    'device or async': 'ble bluetooth sync upload uploads queue worker workers lock retry retries webhook webhooks scheduler websocket',
}
# Heavy when a changed production line contains it: one such line can lose data or open a hole.
STRONG_LINE = [
    ('identity and access', re.compile(r'\b(?:pre|post)?authoriz(?:e|ed|ation)\b|authenticate|hasRole|hasAuthority|hasPermission|@Secured|@RolesAllowed', re.I)),
    ('stored data', re.compile(r'\b(?:DROP|ALTER)\s+TABLE\b|\bDROP\s+COLUMN\b|\bDELETE\s+FROM\b|\bTRUNCATE\s+TABLE\b|\bdeleteAll\w*\(', re.I)),
    ('code execution and raw HTML', re.compile(r'(?<![.\w])eval\(|\bpickle\.loads?\(|shell\s*=\s*True|ObjectInputStream|getRuntime\(\)\.exec|new Function\('
                                               r'|dangerouslySetInnerHTML|\binnerHTML\s*=')),
    ('concurrency', re.compile(r'\bsynchronized\b|\bFOR UPDATE\b')),
]
# Rules out light; heavy only in a larger change.
WEAK_LINE = [
    ('public contract', re.compile(r'@(?:Get|Post|Put|Delete|Patch|Request)Mapping\b')),
    ('storage', re.compile(r'@Transactional\b')),
    ('device permission', re.compile(r'\bNS\w+UsageDescription\b')),
]
CONTRACT = re.compile(r'(openapi|swagger)[^/]*\.(ya?ml|json)$|\.(proto|graphqls?|avsc)$', re.I)
STYLE = re.compile(r'\.(css|scss|sass|less)$', re.I)
# A source file in a translation folder is a translation only while its changed lines are plain strings.
SOURCE = re.compile(r'\.(java|kt|dart|tsx?|jsx?|mjs|py|go|swift|rs|cs|vue|sql)$', re.I)
STRING_LINE = re.compile(r"""^\s*(?:(?:[\w.$-]+|'[^']*'|"[^"]*")\s*:\s*)?(?:(['"`]).*\1\s*[,;]?|[{\[])?\s*$|^\s*[)}\]]+[,;]?\s*$""")
KINDS = [  # first match wins
    ('rules', re.compile(r'(^|/)(AGENTS|CLAUDE|GEMINI|SKILL|REVIEW)\.md$|(^|/)\.(claude|codex|cursor|agents)/|CODEOWNERS$', re.I)),
    ('dependency', re.compile(r'(^|/)(package-lock\.json|pnpm-lock\.yaml|yarn\.lock|bun\.lockb?|pubspec\.(lock|yaml)|Podfile(\.lock)?|Cargo\.(lock|toml)|poetry\.lock|uv\.lock'
                              r'|go\.(sum|mod)|package\.json|pyproject\.toml|requirements[^/]*\.txt|pom\.xml|[^/]*\.gradle(\.kts)?|gradle\.lockfile|libs\.versions\.toml)$')),
    ('delivery', re.compile(r'(^|/)\.github/|(^|/)(Dockerfile[^/]*|docker-compose[^/]*|Jenkinsfile|\.gitlab-ci\.yml)$|\.tf$|(^|/)(helm|k8s|terraform)/')),
    ('generated', re.compile(r'\.(g|freezed|gen|generated)\.\w+$|(^|/)(dist|vendor|generated)/|\.min\.\w+$|\.snap$')),
    ('test', re.compile(r'(^|/)(tests?|__tests__|e2e|integration_test|spec|fixtures|__mocks__)/|[._-](test|spec)\.\w+$|_test\.\w+$|(^|/)test_[^/]+\.py$|(?-i:(Tests?|IT)\.(java|kt|swift|cs)$)', re.I)),
    ('translation', re.compile(r'(^|/)(locales?|i18n|l10n|translations?|messages|lang)/|\.(arb|strings|xcstrings|po)$', re.I)),
    ('document', re.compile(r'\.(md|mdx|txt|rst|adoc|png|jpe?g|gif|svg|webp|pdf)$|^docs?/', re.I)),
]
COMMENT = re.compile(r'^\s*(//|/?\*|#(?!\[)|<!--|--\s|import\b|package\b|from\s+[\w.]+\s+import\b)')
LOOSER = re.compile(r'\b(it|test|describe)\.(skip|todo|only)\b|\bxit\(|@Disabled|@Ignore\b|continue-on-error|\|\| *true|eslint-disable'
                    r'|ts-(ignore|nocheck|expect-error)|ignore_for_file|// *ignore:|# *noqa|# *type: *ignore|nosec|SuppressWarnings'
                    r'|pytest\.mark\.(skip|xfail)|unittest\.skip|\bpytest\.skip\(|\bskipTest\(|\bt\.Skip(Now|f)?\(|#\[ignore|\bskip:\s*(true|[\'"])')
ASSERT = re.compile(r'\b(expect|assert\w*|verify)\b')
CHECK_CONFIG = re.compile(r'^\.?(eslint|tsconfig|vitest|jest|playwright|analysis_options|sonar|codecov|nycrc|ruff|mypy|checkstyle|detekt)', re.I)
ORDER = ['light', 'medium', 'heavy']
NAMES = {'light': '轻', 'medium': '中', 'heavy': '重'}


def index(table):
    return {w: area for area, ws in table.items() for w in ws.split()}


STRONG_OF, WEAK_OF = index(STRONG), index(WEAK)


def words(s):
    return {w.lower() for w in re.findall(r'[A-Z]+(?![a-z])|[A-Z]?[a-z]+', s)}


def kind(path):
    return next((k for k, rx in KINDS if rx.search(path)), 'code')


def classify(files):
    """files: {path: (added lines, deleted lines, deleted file?)} -> (level, reasons)."""
    strong, weak, looser, special, lines, code = {}, {}, [], set(), 0, 0
    for path, (add, gone, deleted) in files.items():
        k = kind(path)
        real = [l for l in add + gone if l.strip() and not COMMENT.match(l)]
        if k == 'translation' and SOURCE.search(path) and not all(STRING_LINE.match(l) for l in real):
            k = 'code'
        if any(LOOSER.search(l) for l in add) and k not in ('document', 'translation', 'generated'):
            looser.append(path)
        elif CHECK_CONFIG.search(os.path.basename(path)):
            looser.append(path)
        elif k == 'test' and (deleted or sum(bool(ASSERT.search(l)) for l in gone) > sum(bool(ASSERT.search(l)) for l in add)):
            looser.append(path)
        if k in ('rules', 'dependency', 'delivery'):
            special.add(k)
        if k != 'code':
            continue
        code += 1
        lines += len(real)
        if STYLE.search(path):
            continue
        in_path = words(path.split('/src/')[-1] if '/src/' in path else path)
        changed = set().union(*(words(l.replace('crypto.randomUUID', '')) for l in real), in_path)
        for w in sorted(changed):
            if w in STRONG_OF:
                strong.setdefault(STRONG_OF[w], set()).add(w)
            elif w in WEAK_OF and w in in_path:
                weak.setdefault(WEAK_OF[w], set()).add(w)
        for table, found in ((STRONG_LINE, strong), (WEAK_LINE, weak)):
            for area, rx in table:
                hit = next(filter(None, map(rx.search, real)), None)
                if hit:
                    found.setdefault(area, set()).add(hit.group(0).strip('( '))
        if CONTRACT.search(path):
            weak.setdefault('public contract', set()).add(os.path.basename(path))

    def show(areas):
        return '; '.join(f"{a} ({', '.join(sorted(ws)[:3])})" for a, ws in sorted(areas.items()))
    size = f'{lines} changed production lines in {code} files'
    other = []  # what still holds when every matched risk word turns out to be harmless
    if looser:
        other.append(f'a check may be weaker: {looser[0]}' + (f' and {len(looser) - 1} more' if len(looser) > 1 else ''))
    if special:
        other.append(f"changes {', '.join(sorted(special))} files")
    big = lines > BIG_LINES or code > BIG_FILES
    if big or lines > SMALL_LINES or code > SMALL_FILES:
        other.append(size)
    rest = 'heavy' if big else 'medium' if other else 'light'
    if strong or weak:
        level = 'heavy' if strong or big or lines > RISK_LINES else 'medium'
        risk = [f'touches {show(strong)}'] if strong else [f'changes {show(weak)}']
        return level, risk + other + ([f'if every risk word is harmless here: {rest}'] if rest != level else [])
    return rest, other or [f'{lines} changed production lines, no risk area' if code else 'documents, translations, tests or generated files only']


def read_diff(repo, base, head):
    def git(*a):
        r = subprocess.run(['git', '-C', repo, '-c', 'core.quotepath=off', *a], capture_output=True, text=True, errors='replace')
        if r.returncode:
            sys.exit(f"review_level: git {a[0]} failed: {r.stderr.strip()[:300]}")
        return r.stdout
    files, path, hunk = {}, None, False
    for l in git('diff', '--no-ext-diff', '--no-color', '--src-prefix=a/', '--dst-prefix=b/', '-U0', '-M', base, *([head] if head else []), '--').split('\n'):
        if l.startswith('diff --git '):
            path, hunk = l.rsplit(' b/', 1)[-1], False
            files[path] = ([], [], False)
        elif path is None:
            continue
        elif l.startswith('@@'):
            hunk = True
        elif not hunk:
            if l.startswith('deleted file'):
                files[path] = ([], [], True)
        elif l.startswith('+'):
            files[path][0].append(l[1:])
        elif l.startswith('-'):
            files[path][1].append(l[1:])
    if not head:
        top = git('rev-parse', '--show-toplevel').strip()
        for f in git('-C', top, 'ls-files', '--others', '--exclude-standard').split('\n'):
            full = os.path.join(top, f)
            if f and os.path.isfile(full):
                with open(full, errors='replace') as h:
                    files[f] = (h.read(1_000_000).splitlines(), [], False)
    return files


def main():
    p = argparse.ArgumentParser(description='Suggest a review level from the diff.')
    p.add_argument('--repo', default='.')
    p.add_argument('--base', required=True)
    p.add_argument('--head', help='review this revision instead of the working tree')
    a = p.parse_args()
    files = read_diff(a.repo, a.base, a.head)
    if not files:
        sys.exit('review_level: nothing changed')
    level, reasons = classify(files)
    print(f"suggested level: {level} ({NAMES[level]}) - {'; '.join(reasons)}")


if __name__ == '__main__':
    main()
