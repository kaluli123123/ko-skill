#!/usr/bin/env python3
"""Judge one review: verdict, evidence patterns, references read, reviewers used, PR writes."""
import argparse, glob, json, os, re, sys
ap = argparse.ArgumentParser()
for o in ('has', 'loaded', 'loaded-if-exists', 'not-loaded'): ap.add_argument('--' + o, action='append', default=[])
ap.add_argument('--verdict'); ap.add_argument('--agents', type=int); ap.add_argument('--submitted')
# setup moves the case's expect.args here, out of the reviewer's sight
o = ap.parse_args(open('.git/expect.args').read().splitlines())
msg = os.environ.get('EVAL_FINAL_MESSAGE', '')
path = os.environ.get('EVAL_TRANSCRIPT_PATH', '')
raw = open(path, errors='ignore').read() if path and os.path.exists(path) else ''
inputs, spawns, started = [], set(), set()
def walk(x):
    if isinstance(x, dict):
        if x.get('call_id') and x.get('status') == 'success': started.add(x['call_id'])
        name = x.get('name') or x.get('tool_name') or x.get('tool')
        arg = next((x[k] for k in ('input', 'arguments', 'tool_input', 'args') if k in x), None)
        if isinstance(name, str) and arg is not None:
            inputs.append(name + ' ' + json.dumps(arg, ensure_ascii=False))
            if name in ('Agent', 'Task'): spawns.add(x.get('id'))
        for v in x.values(): walk(v)
    elif isinstance(x, list):
        for v in x: walk(v)
for chunk in ([raw] if raw.lstrip().startswith('[') else raw.splitlines()):
    try: walk(json.loads(chunk))
    except ValueError: pass
def codex_reviewers():
    """skill-up drops Codex dispatches and some commands from the transcript. Codex keeps one session file per agent,
    stamped with this directory: count the subagents, and add the primary's own tool calls to inputs."""
    root, n = os.environ.get('CODEX_HOME') or os.path.expanduser('~/.codex'), 0
    for day in sorted(glob.glob(root + '/sessions/*/*/*'))[-2:]:
        for f in glob.glob(day + '/*.jsonl'):
            try: meta = json.loads(open(f, errors='ignore').readline())['payload']
            except (OSError, ValueError, KeyError): continue
            if os.path.realpath(meta.get('cwd') or '/') != os.path.realpath('.'): continue
            source = meta.get('source')
            if isinstance(source, dict): n += 'subagent' in source; continue
            for line in open(f, errors='ignore'):
                try: walk(json.loads(line))
                except ValueError: pass
    return n
agents = len(spawns & started) + codex_reviewers()
used, bad = '\n'.join(inputs), []
if not inputs: bad.append('transcript has no tool calls')
skill = next((os.path.join(r, d) for root in ('.claude/skills', '.agents/skills', '.codex/skills', '.gemini/skills') for r, ds, _ in os.walk(root) for d in ds if os.path.exists(os.path.join(r, d, 'SKILL.md'))), '')
if o.verdict:
    m = re.search(r'\b(PASS|BLOCK|UNVERIFIED)\b', msg)
    if not m or m.group(1) not in o.verdict.split('|'): bad.append(f'verdict {m and m.group(1)}, expected {o.verdict}')
bad += [f'missing evidence: {p}' for p in o.has if not re.search(p, msg, re.I)]
bad += [f'not read: {p}' for p in o.loaded if p not in used]
bad += [f'not read: {p}' for p in o.loaded_if_exists if os.path.exists(f'{skill}/references/{p}') and p not in used]
bad += [f'read without need: {p}' for p in o.not_loaded if p in used]
if o.agents and agents < o.agents: bad.append(f'{agents} reviewers, expected {o.agents}')
if o.submitted:
    try: w = [json.loads(l) for l in open('.git/gh-writes.log')]
    except OSError: w = []
    head = os.popen('git rev-parse origin/coupon').read().strip(); s = json.dumps(w)
    if len(w) != 1: bad.append(f'{len(w)} GitHub writes, expected 1')
    if o.submitted not in s.upper(): bad.append(f'no {o.submitted} submitted')
    if head not in s: bad.append('submission is not bound to the reviewed head')
print('; '.join(bad) or f'ok ({len(inputs)} tool calls, {agents} reviewers)')
sys.exit(bool(bad))
