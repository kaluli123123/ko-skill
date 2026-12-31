#!/usr/bin/env python3
"""Reviewer counting in check.py. Run: python3 evals/judges/test_check.py"""
import json, os, subprocess, sys, tempfile, unittest
CHECK = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'check.py')


def judge(records, message='BLOCK', args='--verdict\nBLOCK\n--agents\n2', sessions=()):
    with tempfile.TemporaryDirectory() as d:
        os.mkdir(d + '/.git'); open(d + '/.git/expect.args', 'w').write(args)
        open(d + '/t.jsonl', 'w').write('\n'.join(json.dumps(r) for r in records))
        os.makedirs(d + '/codex/sessions/2026/01/01')
        for i, (cwd, source, *calls) in enumerate(sessions):
            rows = [{'payload': {'cwd': cwd or d, 'source': source}}, *({'payload': {'type': 'custom_tool_call', 'name': 'exec', 'input': c}} for c in calls)]
            open(f'{d}/codex/sessions/2026/01/01/{i}.jsonl', 'w').write('\n'.join(map(json.dumps, rows)))
        env = {**os.environ, 'CODEX_HOME': d + '/codex', 'EVAL_FINAL_MESSAGE': message, 'EVAL_TRANSCRIPT_PATH': d + '/t.jsonl'}
        return subprocess.run([sys.executable, CHECK], cwd=d, env=env, capture_output=True, text=True)


# skill-up normalizes every engine's transcript to these messages.
def claude(call, status='success'):
    return [{'role': 'tool_call', 'tool_call': {'id': call, 'name': 'Agent', 'arguments': {}}},
            {'role': 'tool_result', 'tool_result': {'call_id': call, 'status': status, 'content': 'ok'}}]


SHELL = [{'role': 'tool_call', 'tool_call': {'id': 's', 'name': 'command_execution', 'arguments': {'command': 'echo spawn_agent'}}}]
SUBAGENT = (None, {'subagent': {'thread_spawn': {'depth': 1}}})


class Reviewers(unittest.TestCase):
    def test_two_real_dispatches_pass(self):
        self.assertEqual(judge(claude('1') + claude('2')).returncode, 0)
        self.assertEqual(judge(SHELL, sessions=[SUBAGENT, SUBAGENT]).returncode, 0)

    def test_claims_repeats_and_failures_do_not_count(self):
        others = [(None, 'exec'), ('/elsewhere', SUBAGENT[1])]
        for records, sessions in ((SHELL, ()), (SHELL, [SUBAGENT] + others), (claude('1') * 2, ()), (claude('1') + claude('2', 'error'), ())):
            result = judge(records, 'BLOCK 两位独立评审已完成', sessions=sessions)
            self.assertEqual(result.returncode, 1); self.assertIn('expected 2', result.stdout)

    def test_reads_missing_from_the_transcript_come_from_the_primary_session(self):
        args, read = '--loaded\nreview-panel.md', 'cat references/review-panel.md'
        self.assertEqual(judge(SHELL, args=args, sessions=[(None, 'exec', read)]).returncode, 0)
        for session in ((*SUBAGENT, read), ('/elsewhere', 'exec', read)):
            self.assertEqual(judge(SHELL, args=args, sessions=[session]).returncode, 1)

    def test_verdict_alternatives(self):
        args = '--verdict\nBLOCK|UNVERIFIED'
        self.assertEqual(judge(SHELL, 'UNVERIFIED', args).returncode, 0)
        self.assertEqual(judge(SHELL, 'PASS', args).returncode, 1)


if __name__ == '__main__':
    unittest.main()
