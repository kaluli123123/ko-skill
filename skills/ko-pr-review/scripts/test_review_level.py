#!/usr/bin/env python3
"""Regression tests for review_level.py. Run: python3 scripts/test_review_level.py"""
import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import review_level  # noqa: E402

SCRIPT = os.path.abspath(review_level.__file__)


def level(files):
    return review_level.classify({p: (add, gone, False) for p, (add, gone) in files.items()})[0]


class Classify(unittest.TestCase):
    def test_documents_translations_and_tests_are_light(self):
        self.assertEqual(level({'docs/payment.md': (['refund'] * 500, []), 'lib/l10n/app_de.arb': (['"pay": "x"'], []),
                                'src/test/java/PayTest.java': (['assertEquals(1, 1);'], [])}), 'light')

    def test_small_plain_change_is_light_and_larger_is_medium(self):
        self.assertEqual(level({'src/Footer.tsx': (['const a = 1;'] * 5, [])}), 'light')
        self.assertEqual(level({'src/Footer.tsx': (['const a = 1;'] * 31, [])}), 'medium')
        self.assertEqual(level({f'src/F{i}.tsx': (['const a = 1;'], []) for i in range(4)}), 'medium')

    def test_one_line_in_a_heavy_area_is_heavy(self):
        self.assertEqual(level({'src/A.java': (['refundClient.send(id);'], [])}), 'heavy')
        self.assertEqual(level({'src/A.java': ([], ['checkPermission(user);'])}), 'heavy')
        self.assertEqual(level({'db/migration/V9__x.sql': (['ALTER TABLE a ADD b int;'], [])}), 'heavy')

    def test_comments_imports_and_random_uuid_do_not_count(self):
        self.assertEqual(level({'src/A.ts': (['// refund later', 'import { pay } from "./x";', 'const id = crypto.randomUUID();'], [])}), 'light')

    def test_everyday_area_depends_on_size(self):
        self.assertEqual(level({'lib/sync/list.dart': (['final a = 1;'], [])}), 'medium')
        self.assertEqual(level({'lib/sync/list.dart': (['final a = 1;'] * 151, [])}), 'heavy')

    def test_size_alone_is_heavy(self):
        self.assertEqual(level({'src/Footer.tsx': (['const a = 1;'] * 401, [])}), 'heavy')

    def test_weaker_checks_rules_dependencies_and_delivery_are_not_light(self):
        self.assertEqual(level({'src/a.test.ts': (["it.skip('x')"], [])}), 'medium')
        self.assertEqual(level({'src/a.test.ts': ([], ['expect(a).toBe(1);'])}), 'medium')
        self.assertEqual(review_level.classify({'src/a.test.ts': ([], ['x'], True)})[0], 'medium')
        for p in ('AGENTS.md', 'package.json', '.github/workflows/ci.yml', 'tsconfig.json'):
            self.assertEqual(level({p: (['x'], [])}), 'medium', p)

    def test_production_files_that_only_look_like_tests_or_translations(self):
        risky = (['refundClient.send(id);'], [])
        for p in ('src/SubscriptionFeatureLimit.java', 'src/Audit.kt', 'src/Edit.swift', 'src/Contest.java',
                  'src/messages/RefundConsumer.ts', 'src/main/java/x/i18n/Pay.java'):
            self.assertEqual(level({p: risky}), 'heavy', p)
        for p in ('src/PayTest.java', 'src/PayIT.java', 'src/PayTests.kt', 'test_payment.py', 'tools/test_payment.py'):
            self.assertEqual(level({p: (['refund(1)'], [])}), 'light', p)
        self.assertEqual(level({'src/i18n/messages.ts': (["  pay: 'Pay now',", "  'refund.title': `Refund`,", '  nested: {', '  },', '};'], [])}), 'light')

    def test_small_dangerous_lines_are_heavy(self):
        for p, l in (('src/A.java', '@PreAuthorize("hasRole(1)")'), ('src/a.ts', 'await authorize(user, record);'),
                     ('db/V9__x.sql', 'DROP TABLE users;'), ('db/V9__x.sql', 'ALTER TABLE a DROP COLUMN b;'), ('db/fix.sql', 'delete from recordings;'),
                     ('src/a.js', 'return eval(req.body.x);'), ('api.py', 'return pickle.loads(b)'), ('api.py', 'run(cmd, shell=True)'),
                     ('src/a.tsx', '<div dangerouslySetInnerHTML={{__html: h}} />'), ('src/A.java', 'synchronized (this) {')):
            self.assertEqual(level({p: ([l], [])}), 'heavy', l)
            self.assertEqual(level({p: ([], [l])}), 'heavy', 'removed ' + l)
        self.assertEqual(level({'train.py': (['model.eval()'], [])}), 'light')

    def test_public_contracts_and_transactions_are_at_least_medium(self):
        for p, l in (('api/openapi.yaml', '  /v1/users:'), ('api/user.proto', 'string name = 1;'), ('src/A.java', '@GetMapping("/x")'),
                     ('src/A.java', '@Transactional')):
            self.assertEqual(level({p: ([], [l])}), 'medium', l)

    def test_style_sheets_comments_and_blank_lines_do_not_raise(self):
        self.assertEqual(level({'src/login.css': (['color: red;'], [])}), 'light')
        self.assertEqual(level({'src/a.ts': (['// x', ''] * 300, [])}), 'light')

    def test_skipped_tests_in_other_languages(self):
        for p, l in (('tests/test_a.py', '@pytest.mark.skip(reason="x")'), ('tests/test_a.py', '@unittest.skip("x")'),
                     ('a_test.go', 't.Skip("x")'), ('tests/a.rs', '#[ignore]'), ('test/a_test.dart', "test('x', () {}, skip: true);")):
            self.assertEqual(level({p: ([l], [])}), 'medium', l)
        self.assertEqual(level({'test_api.py': ([], ['self.assertEqual(a, b)'])}), 'medium')

    def test_other_reasons_stay_visible_beside_a_risk_word(self):
        files = {'src/coupon.js': (['const c = 1;'], [], False), 'test/a.test.js': (["it.skip('x')"], [], False)}
        got, reasons = review_level.classify(files)
        self.assertEqual(got, 'heavy')
        self.assertTrue(any('a check may be weaker' in r for r in reasons), reasons)
        self.assertTrue(any('harmless here: medium' in r for r in reasons), reasons)


class CommandLine(unittest.TestCase):
    def run_in(self, repo, *a):
        return subprocess.run([sys.executable, SCRIPT, '--repo', repo, *a], capture_output=True, text=True)

    def test_working_tree_commit_and_errors(self):
        with tempfile.TemporaryDirectory() as d:
            def git(*a):
                subprocess.run(['git', '-C', d, '-c', 'user.name=t', '-c', 'user.email=t@example.invalid', *a], check=True, capture_output=True)
            git('init', '-q', '-b', 'main')
            git('commit', '-q', '--allow-empty', '-m', 'x')
            self.assertIn('nothing changed', self.run_in(d, '--base', 'HEAD').stderr)
            with open(os.path.join(d, 'pay.py'), 'w') as h:
                h.write('refund(1)\n')
            self.assertIn('heavy (重)', self.run_in(d, '--base', 'HEAD').stdout)  # untracked file
            git('add', '-A')
            git('commit', '-q', '-m', 'y')
            self.assertIn('money (pay, refund)', self.run_in(d, '--base', 'HEAD^', '--head', 'HEAD').stdout)
            self.assertNotEqual(self.run_in(d, '--base', 'nope').returncode, 0)
            for key in ('diff.noprefix', 'diff.mnemonicPrefix'):
                git('config', key, 'true')
                os.makedirs(os.path.join(d, 'docs'), exist_ok=True)
                with open(os.path.join(d, 'docs', 'a.sh'), 'w') as h:
                    h.write('x\n')
                git('add', '-A')
                self.assertIn('light', self.run_in(d, '--base', 'HEAD').stdout, key)
                git('config', '--unset', key)


if __name__ == '__main__':
    unittest.main()
