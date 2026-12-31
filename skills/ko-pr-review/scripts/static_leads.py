#!/usr/bin/env python3
"""Leads for a code review that need no model: facts a script can settle about the changed code.

    static_leads.py --base <rev> [--head <rev>] [--repo <dir>] [--limit <n>]

Without --head it compares <base> with the working tree, untracked files included. With --head it reads that
revision from a temporary clone, so the repository is never modified. Each line is a lead to confirm or reject
in the code, not a finding; no output lines means only that these patterns did not match.

Checks: constraint, required-column, state-overwrite, lease, missing-value, unused, timeout, swallowed-error,
personal-data. SQL checks read CREATE/ALTER statements in *.sql and statements written in Java or Kotlin.
"""
import argparse
import os
import re
import subprocess
import sys
import tempfile

TEST = re.compile(r'(^|/)(tests?|__tests__|spec|e2e|integration_test)/|[._-](test|spec)\.|(^|/)test_[^/]+\.py$|(?-i:(Tests?|IT)\.(java|kt|swift|cs)$)', re.I)
CODE = re.compile(r'\.(java|kt|dart|ts|tsx|js|jsx|py|go|swift|rs|cs|vue)$')
NOT_NAMES = {'if', 'for', 'while', 'switch', 'catch', 'return', 'new', 'throw', 'else', 'super', 'this',
             'synchronized', 'assert', 'await', 'function', 'typeof'}
DEF = re.compile(r'^\s*(?:@\w+\s+)*(?:export\s+|public\s+|private\s+|protected\s+|static\s+|final\s+|default\s+|async\s+'
                 r'|override\s+|abstract\s+|def\s+|func\s+|fun\s+|function\s+|const\s+|[\w<>\[\],.?]+\s+)+(\w+)\s*'
                 r'(?:=\s*(?:async\s*)?)?\(')
# Called by a framework, not by code in the repository.
ENTRY = re.compile(r'@(Scheduled|Get|Post|Put|Patch|Delete|Request|Override|Bean|Event|Kafka|Rabbit|PostConstruct'
                   r'|PreDestroy|ExceptionHandler|XxlJob|app\.|router\.|click|pytest)')
STATE = re.compile(r'(status|state|\w+_status|\w+_state)$')
HOLDER = re.compile(r'(claimed_by|locked_by|lease_owner|claim_token|lease_token|fencing_token)$')
PERSONAL = re.compile(r'(^|_)(email|phone|address|full_name|first_name|last_name|birth\w*|ip)$')
ERASE = re.compile(r'(Account|User|Customer|Member)\w*(Delet|Eras|Purg|Anonymi)'
                   r'|(Delet|Eras|Purg|Anonymi)\w*(Account|User|Customer|Member)|Gdpr', re.I)


class Tree:
    """The reviewed revision on disk, with the lines the change added."""

    def __init__(self, repo, base, untracked):
        self.repo, self.base, self.cache, self.fn_cache, self.ddl, self.names = repo, base, {}, {}, {}, None
        extra = self.git('ls-files', '--others', '--exclude-standard').split('\n') if untracked else []
        listed = [f for f in dict.fromkeys(self.git('ls-files').split('\n') + extra) if f and os.path.isfile(os.path.join(repo, f))]
        self.files = set(listed)
        self.code = [f for f in listed if CODE.search(f) and not TEST.search(f)]
        self.sql = sorted((f for f in listed if f.endswith('.sql') and not re.search(r'undo|revert|rollback|down\.sql', f, re.I)),
                          key=lambda f: [int(n) for n in re.findall(r'\d+', os.path.basename(f))[:2]])
        self.changed = self.added_lines()
        self.changed.update({f: set(range(1, len(self.read(f)) + 1)) for f in extra if f in self.files})
        self.prod = [f for f in self.changed if CODE.search(f) and not TEST.search(f) and f in self.files]
        self.touched = list(dict.fromkeys((f, n, s, e) for f in self.prod for n, s, e in self.functions(f)
                                          if any(s < x <= e + 1 for x in self.changed[f])))
        self.entities = {}
        for f in self.code:
            if f.endswith(('.java', '.kt')):
                m = re.search(r'@(?:TableName|Table)\s*\((?:[^)]*?(?:value|name)\s*=\s*)?"([\w.]+)"', self.text(f))
                if m:
                    self.entities[os.path.splitext(os.path.basename(f))[0]] = m.group(1)

    def git(self, *args, check=True):
        r = subprocess.run(['git', '-C', self.repo, '-c', 'core.quotepath=off', *args], capture_output=True, text=True, errors='replace')
        if check and r.returncode:
            sys.exit(f"static_leads: git {args[0]} failed: {r.stderr.strip()[:300]}")
        return r.stdout

    def read(self, f):
        if f not in self.cache:
            with open(os.path.join(self.repo, f), errors='replace') as h:
                self.cache[f] = h.read().split('\n')
        return self.cache[f]

    def text(self, f, s=0, e=None):
        return '\n'.join(self.read(f)[s:None if e is None else e + 1])

    def added_lines(self):
        changed, cur, n, hunk = {}, None, 0, False
        for l in self.git('diff', '--no-ext-diff', '--no-color', '--src-prefix=a/', '--dst-prefix=b/', '-U0', '-M', self.base, '--').split('\n'):
            if l.startswith('diff --git '):
                cur, hunk = None, False
            elif not hunk and l.startswith('+++ '):
                cur = l[6:] if l.startswith('+++ b/') else None
                if cur:
                    changed[cur] = set()
            elif l.startswith('@@'):
                hunk = True
                n = int(l.split('+', 1)[1].split(' ')[0].split(',')[0])
            elif cur and l.startswith('+'):
                changed[cur].add(n)
                n += 1
        return changed

    def functions(self, f):
        """(name, first, last) 0-based; first takes in annotations, so SQL written in them belongs to the function."""
        if f in self.fn_cache:
            return self.fn_cache[f]
        lines, found = self.read(f), []
        for i, l in enumerate(lines):
            m = DEF.match(l)
            if not m or m.group(1) in NOT_NAMES or re.match(r'\s*(return|throw|new|else|await)\b', l):
                continue
            before = l[:m.start(1)]
            while re.search(r'<[^<>]*>', before):
                before = re.sub(r'<[^<>]*>', '', before)
            if f.endswith(('.java', '.kt')) and m.group(1).isupper():  # COALESCE( and the like in SQL text
                continue
            if ',' in before or re.search(r'\b(record|class|interface|enum)\s', before):
                continue
            if f.endswith(('.java', '.kt', '.cs')) and re.match(r'\s*=', l[m.end(1):]):
                continue
            s, block = i, False
            # Inside a text block, a line ending in ; or } does not end the previous member.
            while s and i - s < 80 and (block or lines[s-1].strip() and not re.search(r'[;{}]\s*$', lines[s-1])):
                s -= 1
                block ^= lines[s].count('"""') % 2 == 1
            depth, opened, e = 0, False, i
            if f.endswith('.py'):  # a Python body ends at the first line that is not indented deeper
                own = len(l) - len(l.lstrip())
                e = next((j - 1 for j in range(i + 1, len(lines)) if lines[j].strip() and not lines[j].lstrip().startswith((')', '#'))
                          and len(lines[j]) - len(lines[j].lstrip()) <= own), len(lines) - 1)
                found.append((m.group(1), s, e))
                continue
            for j in range(i, min(i + 400, len(lines))):
                t = re.sub(r'"(?:\\.|[^"\\])*"', '', lines[j])
                depth += t.count('{') - t.count('}')
                opened |= '{' in t
                e = j
                if (opened and depth <= 0) or (not opened and t.rstrip().endswith(';')):
                    break
            found.append((m.group(1), s, e))
        self.fn_cache[f] = found
        return found

    def mentions(self, name):
        """(file, line number, line) for a function name; one search covers every changed function."""
        if self.names is None:
            self.names = {n: [] for n in {name, *(n for _, n, _, _ in self.touched)}}
            # One joined expression: git is many times slower with a list of fixed patterns.
            for h in self.git('grep', '--untracked', '-nwIE', '-e', '(' + '|'.join(self.names) + ')', '--', check=False).split('\n'):
                if h.count(':') >= 2:
                    g, i, t = h.split(':', 2)
                    for w in set(re.findall(r'\w+', t)) & self.names.keys():
                        self.names[w].append((g, i, t))
        return self.names[name]

    def callers(self, f, name, s, e):
        """(production, test) call sites: the same file, or a file that names the class or its interface."""
        cls = os.path.splitext(os.path.basename(f))[0]
        names = {cls, re.sub(r'(Service)?Impl$', '', cls), re.sub(r'Impl$', '', cls)}
        script = f.endswith(('.ts', '.tsx', '.js', '.jsx', '.vue', '.py', '.dart', '.go'))
        live = tests = 0
        for g, i, t in self.mentions(name):
            if not CODE.search(g) or g not in self.files or (g == f and s < int(i) <= e + 1):
                continue
            # In scripting languages a function is also used by reference (callback, JSX, export list).
            use = r'\b' + name + r'\b' if script else r'\b' + name + r'\s*\(|::' + name + r'\b'
            if not re.search(use, t) or re.match(r'\s*(\*|//|#|import )', t):
                continue
            if g != f and not script and not any(c in self.text(g) for c in names):
                continue
            if DEF.match(t) and any(n == name and a < int(i) <= b + 1 for n, a, b in self.functions(g)):
                continue
            if TEST.search(g):
                tests += 1
            else:
                live += 1
        return live, tests

    def schema(self, table):
        """(checks, required columns, allowed values, columns) from the migrations in version order."""
        if table in self.ddl:
            return self.ddl[table]
        checks, need, values, cols, bare = [], set(), {}, set(), table.split('.')[-1]
        rx = r'(?:\w+\.)?' + re.escape(bare) if '.' not in table else r'(?:' + re.escape(table.split('.')[0]) + r'\.)?' + re.escape(bare)
        for f in self.sql:
            x = re.sub(r'--[^\n]*', '', self.text(f))  # a ; inside a comment would end the statement early
            if bare not in x:
                continue
            for m in re.finditer(r'(CREATE TABLE(?: IF NOT EXISTS)?|ALTER TABLE(?: IF EXISTS)?(?: ONLY)?)\s+' + rx + r'(?![\w.])([^;]*);', x, re.I):
                body = m.group(2)
                for d in re.findall(r'DROP CONSTRAINT(?: IF EXISTS)?\s+(\w+)', body, re.I):
                    checks = [c for c in checks if c[0] != d.lower()]
                for k in re.finditer(r'(?:CONSTRAINT\s+(\w+)\s+)?CHECK\s*\(', body, re.I):
                    depth, j = 1, k.end()
                    while j < len(body) and depth:
                        depth += {'(': 1, ')': -1}.get(body[j], 0)
                        j += 1
                    checks.append(((k.group(1) or '').lower(), ' '.join(body[k.end():j-1].split())))
                if m.group(1).upper().startswith('CREATE'):
                    for c in re.finditer(r'^\s*(\w+)\s+[A-Za-z][^\n]*$', body, re.M):
                        name = c.group(1).lower()
                        if name in ('constraint', 'check', 'primary', 'unique', 'foreign', 'or', 'and', 'references', 'on'):
                            continue
                        cols.add(name)
                        if re.search(r'NOT NULL', c.group(0), re.I) and not re.search(r'DEFAULT|GENERATED|serial', c.group(0), re.I):
                            need.add(name)
                else:
                    for part in re.split(r',\s*(?=(?:ADD|DROP|ALTER|RENAME)\b)', body, flags=re.I):
                        a = re.match(r'\s*ADD\s+(?:COLUMN\s+)?(?:IF NOT EXISTS\s+)?(?!(?:CONSTRAINT|CHECK|PRIMARY|UNIQUE|FOREIGN|EXCLUDE)\b)(\w+)', part, re.I)
                        d = re.match(r'\s*DROP\s+(?:COLUMN\s+)?(?:IF EXISTS\s+)?(?!CONSTRAINT\b)(\w+)', part, re.I)
                        if a:
                            cols.add(a.group(1).lower())
                            if re.search(r'NOT NULL', part, re.I) and not re.search(r'DEFAULT|GENERATED|serial', part, re.I):
                                need.add(a.group(1).lower())
                        elif d:
                            cols.discard(d.group(1).lower())
                            need.discard(d.group(1).lower())
                    need |= {c.lower() for c in re.findall(r'ALTER COLUMN\s+(\w+)\s+SET NOT NULL', body, re.I) if c.lower() in cols}
                    need -= {c.lower() for c in re.findall(r'ALTER COLUMN\s+(\w+)\s+(?:DROP NOT NULL|SET DEFAULT)', body, re.I)}
            for c, v in re.findall(r'COMMENT ON COLUMN ' + rx + r"\.(\w+) IS '[^'(]*\((\w+(?:\s*[/|,]\s*\w+){2,})\)", x, re.I):
                values.setdefault(c.lower(), set()).update(re.split(r'\s*[/|,]\s*', v))
        for _, c in checks:
            m = re.fullmatch(r'\(?(\w+)\)?(?:::\w+)? IN \(([^)]*)\)', c, re.I)
            if m:
                values[m.group(1).lower()] = set(re.findall(r"'([^']*)'", m.group(2)))
        self.ddl[table] = ([c for _, c in checks], need, values, cols)
        return self.ddl[table]


def sql_text(src):
    """Source with string literals laid open: joined parts read as one statement, and a finished literal ends in ;
    so that method arguments after it are not taken for SQL. Line numbers do not change."""
    def opened(m):
        body = m.group(1) if m.group(1) is not None else m.group(2)
        return f' {body} ' if re.match(r'\s*(?:\+|,\s*")', src[m.end():]) else f' {body} ;'
    return re.sub(r'"""(.*?)"""|"((?:\\.|[^"\\\n])*)"', opened, src, flags=re.S)


def sql_leads(t, f, name, s, e, lead):
    if not f.endswith(('.java', '.kt')):
        return
    x = sql_text(t.text(f, s, e))

    def changed_at(m):
        """First line of the statement if the change touched it; old statements are not this review's business."""
        a = s + x.count('\n', 0, m.start())
        return a if any(a < i <= s + x.count('\n', 0, m.end()) + 1 for i in t.changed[f]) else None
    for m in re.finditer(r'\bUPDATE\s+((?:[a-z_]+\.)?[a-z_]+)(?:\s+(?:AS\s+)?\w+)?\s+SET\s(.*?)(?:\bWHERE\b(.*?))?(?=\bRETURNING\b|;|\Z)', x, re.S | re.I):
        at = changed_at(m)
        if at is None:
            continue
        table, sets, cond = m.group(1), m.group(2), m.group(3) or ''
        checks, _, _, cols = t.schema(table)
        written = {c.lower() for c in re.findall(r'(?:^|,)\s*(\w+)\s*=', sets)}
        for c, v in re.findall(r"\b(\w+)\s*=\s*'(\w+)'", sets):
            for ck in checks:
                if not re.search(r'\b' + c + r"\b[^']*(?:IN\s*\([^)]*)?'" + v + "'", ck):
                    continue
                miss = [y for y in dict.fromkeys(re.findall(r'\b(\w+) IS (?:NOT )?NULL', ck, re.I))
                        if y.lower() not in written | {c.lower()} and not re.search(r'\b' + y + r'\b', cond, re.I)]
                if miss:
                    lead('constraint', f, at, f"{name} sets {c}='{v}' on {table} but not {', '.join(miss)}; CHECK ({ck[:150]})")
        for c in sorted(written):
            if STATE.match(c) and not re.search(r'\b' + c + r'\b', cond, re.I):
                lead('state-overwrite', f, at, f'{name} writes {table}.{c} with no condition on its current value')
        holder = sorted(c for c in cols if HOLDER.match(c))
        if holder and not any(re.search(r'\b' + c + r'\b', sets + cond, re.I) for c in holder):
            lead('lease', f, at, f'{name} updates {table}, which has {holder[0]}, without checking the holder')
    for m in re.finditer(r'\bINTO\s+((?:[a-z_]+\.)?[a-z_]+)\s*\(([^)]*)\)', x, re.I):
        miss = t.schema(m.group(1))[1] - {c.strip().lower() for c in m.group(2).split(',')}
        at = changed_at(m)
        if miss and at is not None:
            lead('required-column', f, at, f"{name}: INSERT into {m.group(1)} omits NOT NULL column without default: {', '.join(sorted(miss))}")


def line_leads(t, lead):
    for f in t.prod:
        lines = t.read(f)
        for i in sorted(t.changed[f]):
            l = lines[i-1] if i <= len(lines) else ''
            if re.search(r'new RestTemplate\(\)|\brequests\.(get|post|put|delete|patch)\((?!.*timeout).*\)', l):
                lead('timeout', f, i - 1, 'HTTP client or call without a timeout')
            if (re.search(r'catch\s*(\([^)]*\))?\s*\{\s*\}|^\s*except[^:]*:\s*pass\b', l)
                    or (re.search(r'catch\s*(\([^)]*\))?\s*\{\s*$', l) and i < len(lines) and lines[i].strip().startswith('}'))
                    or (re.search(r'^\s*except[^:]*:\s*$', l) and i < len(lines) and lines[i].strip() == 'pass')):
                lead('swallowed-error', f, i - 1, 'empty catch')
            if re.search(r'\.catch(?:Error)?\(\s*(?:async\s*)?(?:\(\w*\)|\w+)\s*(?:=>)?\s*\{\s*\}\s*\)', l):
                lead('swallowed-error', f, i - 1, 'rejected promise ignored')


def unused_leads(t, lead):
    for f, n, s, e in t.touched:
        added = sum(s < x <= e + 1 for x in t.changed[f])
        whole = t.text(f, s, e)
        if (added <= (e - s + 1) * .8 or n.isupper() or n == os.path.splitext(os.path.basename(f))[0]
                or ENTRY.search(whole[:whole.find(n + '(')] if n + '(' in whole else whole)
                or re.search(r'@ConfigurationProperties', t.text(f))
                or (f.endswith(('.ts', '.tsx', '.js', '.jsx')) and re.search(r'export\s+(default|(async\s+)?function\s+[A-Z])', whole))
                or re.fullmatch(r'main|constructor|build|createState|initState|dispose|setup|toString|equals|hashCode|init|generateMetadata|generateStaticParams|_*\w+__', n)):
            continue
        live, tests = t.callers(f, n, s, e)
        if not live:
            lead('unused', f, s, f'{n} is new and has no production caller ({tests} in tests)')


def value_leads(t, tables, lead):
    """A changed list, map or switch that names most, but not all, allowed values of a column."""
    head = re.compile(r'\b(?:Map\.of(?:Entries)?|Set\.of|List\.of)\s*\(|\bswitch\s*\([^{};]*\)\s*\{')

    def blocks(x):
        """(start, end, body) of each literal list, map or switch, found by counting brackets."""
        for m in head.finditer(x):
            depth, j = 1, m.end()
            while j < len(x) and depth and j - m.end() < 3000:
                depth += (x[j] in '({[') - (x[j] in ')}]')
                j += 1
            if not depth:
                yield m.start(), j, x[m.end():j]
    for table in tables:
        for col, allowed in t.schema(table)[2].items():
            if len(allowed) < 4:
                continue
            for f in t.prod:
                x, new = t.text(f), '\n'.join(t.read(f)[i-1] for i in t.changed[f] if i <= len(t.read(f)))
                for start, end, body in blocks(x):
                    a, b = x.count('\n', 0, start) + 1, x.count('\n', 0, end) + 1
                    name = re.search(r'\b([A-Z][A-Z_]{4,})\s*=\s*$', x[max(0, start-60):start])
                    if not any(a <= i <= b for i in t.changed[f]) and not (name and re.search(r'\b' + name.group(1) + r'\b', new)):
                        continue
                    have = allowed & set(re.findall(r'"(\w+)"', body))
                    if len(have) >= 3 and len(have) * 2 >= len(allowed) and have != allowed:
                        lead('missing-value', f, a - 1, f"names {len(have)} of {len(allowed)} values of {table}.{col}; missing {', '.join(sorted(allowed - have))}")


def personal_leads(t, tables, lead):
    """A table the change writes that holds personal data, while the code that deletes accounts never names it."""
    def module(f):
        return ('/' + f).split('/src/')[0]
    erasers = [f for f in t.code if ERASE.search(os.path.basename(f)) and any(module(f) == module(g) for g in t.prod)]
    erased = '\n'.join(t.text(f) for f in erasers)
    for table in tables:
        bare = table.split('.')[-1]
        ents = [c for c, n in t.entities.items() if n.split('.')[-1] == bare]
        writer = next((f for f, _, s, e in t.touched if re.search(
            r'(?i:INTO|UPDATE)\s+(\w+\.)?' + bare + r'\b' + ''.join(
                r'|new ' + c + r'\(|\b' + c[0].lower() + c[1:] + r'Mapper\s*\.\s*(insert|update)' for c in ents), t.text(f, s, e))), None)
        held = sorted(c for c in t.schema(table)[3] if PERSONAL.search(c))
        if writer and held and not any(re.search(r'\b' + w + r'(Mapper|Repository)?\b', erased) for w in [bare, *ents]):
            where = 'account deletion code here never names it' if erasers else 'this module has no account deletion code'
            lead('personal-data', writer, 0, f"{table} stores {', '.join(held)}; {where}")


def leads(repo, base, untracked=True):
    t, out = Tree(repo, base, untracked), {}

    def lead(kind, f, line, text):
        out.setdefault(f'- [{kind}] {f}:{line + 1} {text}')
    body = '\n'.join(t.text(f, s, e) for f, _, s, e in t.touched)
    words = set(re.findall(r'\b[A-Z]\w+\b', body))
    named = set(re.findall(r'\b(?i:FROM|JOIN|UPDATE|INTO)\s+((?:[a-z_]+\.)?[a-z_]+)', body))
    tables = sorted({n for n in named if t.schema(n)[3]}
                    | {n for c, n in t.entities.items() if c in words})
    tables = [n for n in tables if '.' in n or not any(q.endswith('.' + n) for q in tables)]
    for f, n, s, e in t.touched:
        sql_leads(t, f, n, s, e, lead)
    value_leads(t, tables, lead)
    personal_leads(t, tables, lead)
    line_leads(t, lead)
    unused_leads(t, lead)
    return list(out)


def main():
    p = argparse.ArgumentParser(description='Leads for a code review that need no model.')
    p.add_argument('--repo', default='.')
    p.add_argument('--base', required=True)
    p.add_argument('--head', help='review this revision instead of the working tree')
    p.add_argument('--limit', type=int, default=40, help='leads to print; 0 prints all')
    a = p.parse_args()

    def rev(r):
        x = subprocess.run(['git', '-C', a.repo, 'rev-parse', '--verify', '-q', r + '^{commit}'], capture_output=True, text=True)
        if x.returncode:
            sys.exit(f'static_leads: cannot resolve {r}')
        return x.stdout.strip()
    top = subprocess.run(['git', '-C', a.repo, 'rev-parse', '--show-toplevel'], capture_output=True, text=True).stdout.strip()
    base = rev(a.base)
    if a.head:
        head = rev(a.head)
        with tempfile.TemporaryDirectory() as d:
            for c in (['clone', '-q', '--shared', '--no-checkout', top, d], ['-C', d, 'checkout', '-q', head]):
                r = subprocess.run(['git', *c], capture_output=True, text=True)
                if r.returncode:
                    sys.exit(f'static_leads: {r.stderr.strip()[:300]}')
            found = leads(d, base, untracked=False)
    else:
        found = leads(top, base)
    print(f'static_leads: {len(found)} lead(s) to confirm or reject')
    shown = found[:a.limit] if a.limit > 0 else found
    print('\n'.join(shown))
    if len(found) > len(shown):
        print(f'... {len(found) - len(shown)} more; add --limit 0 to read them')


if __name__ == '__main__':
    main()
