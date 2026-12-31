#!/usr/bin/env python3
"""Regression tests for static_leads.py. Run: python3 scripts/test_static_leads.py"""
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, 'static_leads.py')
SQL = '''CREATE TABLE shop.item (
    id int8 NOT NULL,
    order_id int8 NOT NULL,
    email varchar(99), -- kept for support; never shown
    state varchar(20) NOT NULL DEFAULT 'NEW',
    released_at timestamptz,
    claimed_by varchar(50),
    CONSTRAINT state_check CHECK (state IN ('NEW', 'PACKED', 'SENT', 'DONE', 'RELEASED')),
    CONSTRAINT released_check CHECK ((state = 'RELEASED') = (released_at IS NOT NULL))
);
'''
MAPPER = '''package shop;
public interface ItemMapper {
    @Update("""
            UPDATE shop.item
            SET state = 'RELEASED'%s
            WHERE id = #{id}%s
            """)
    int release(@Param("id") Long id);
}
'''
SERVICE = '''package shop;
public class ItemService {
    private final ItemMapper itemMapper;
    public void run(Long id) {
        itemMapper.release(id);
    }
}
'''


class StaticLeads(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.repo = self.tmp.name
        self.git('init', '-q', '-b', 'main')
        self.write('src/db/V1__item.sql', SQL)
        self.commit()

    def git(self, *a):
        return subprocess.run(['git', '-C', self.repo, '-c', 'user.name=t', '-c', 'user.email=t@example.invalid', *a],
                              check=True, capture_output=True, text=True).stdout

    def write(self, path, text):
        full = os.path.join(self.repo, path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, 'w') as h:
            h.write(text)

    def commit(self):
        self.git('add', '-A')
        self.git('commit', '-q', '-m', 'x')

    def run_script(self, *a):
        r = subprocess.run([sys.executable, '-I', SCRIPT, '--repo', self.repo, *(a or ('--base', 'HEAD'))], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stderr, '')
        return r.stdout

    def test_update_that_breaks_a_check_constraint(self):
        self.write('src/ItemMapper.java', MAPPER % ('', ''))
        out = self.run_script()
        self.assertIn('[constraint]', out)
        self.assertIn('released_at', out)
        self.assertIn('[state-overwrite]', out)
        self.assertIn('[lease]', out)

    def test_correct_update_is_quiet(self):
        self.write('src/ItemMapper.java', MAPPER % (', released_at = now()', " AND state <> 'RELEASED' AND claimed_by = #{me}"))
        self.write('src/ItemService.java', SERVICE)
        self.write('src/UserErasure.java', 'class UserErasure {\n    String sql = "DELETE FROM shop.item";\n}\n')
        self.write('src/Job.java', 'class Job {\n    @Scheduled(fixedDelay = 1)\n    void tick() { new ItemService(null).run(1L); }\n}\n')
        self.assertNotIn('- [', self.run_script())

    def test_dropped_constraint_is_not_reported(self):
        self.write('src/db/V2__drop.sql', 'ALTER TABLE shop.item DROP CONSTRAINT released_check;\n')
        self.write('src/ItemMapper.java', MAPPER % ('', ''))
        self.assertNotIn('[constraint]', self.run_script())

    def test_unused_counts_same_file_and_argument_calls(self):
        self.write('src/ItemMapper.java', MAPPER % ('', ''))
        self.assertIn('release is new and has no production caller', self.run_script())
        self.write('src/ItemService.java', SERVICE)
        out = self.run_script()
        self.assertNotIn('release is new', out)
        self.assertIn('run is new and has no production caller', out)

    def test_missing_value_in_a_map(self):
        body = 'class Rank {\n    static final Map<String, Integer> STATE_RANK = Map.of(\n            "NEW", 1, "PACKED", 2, "SENT", 3, "DONE", 4);\n'
        body += '    int rank(String s) { return STATE_RANK.get(s); } // UPDATE shop.item\n}\n'
        self.write('src/Rank.java', body)
        out = self.run_script()
        self.assertIn('[missing-value]', out)
        self.assertIn('missing RELEASED', out)

    def test_insert_without_required_column(self):
        self.write('src/AddMapper.java', 'interface AddMapper {\n    @Insert("INSERT INTO shop.item (id, state) VALUES (#{id}, \'NEW\')")\n    int add(Long id);\n}\n')
        out = self.run_script()
        self.assertIn('omits NOT NULL column without default: order_id', out)
        self.assertIn('[personal-data]', out)

    def test_personal_data_named_by_the_eraser_is_quiet(self):
        self.write('src/AccountDeletionService.java', 'class AccountDeletionService {\n    String sql = "DELETE FROM shop.item WHERE user_id = ?";\n}\n')
        self.commit()
        self.write('src/AddMapper.java', 'interface AddMapper {\n    @Insert("INSERT INTO shop.item (id, order_id) VALUES (1, 2)")\n    int add(Long id);\n}\n')
        self.assertNotIn('[personal-data]', self.run_script())

    def test_timeout_and_swallowed_error(self):
        self.write('app/c.py', 'import requests\n\n\ndef load(u):\n    try:\n        return requests.get(u)\n    except OSError:\n        pass\n\n\nload("x")\n')
        out = self.run_script()
        self.assertIn('[timeout] app/c.py:6', out)
        self.assertIn('[swallowed-error] app/c.py:7', out)
        self.write('app/c.py', 'import requests\n\n\ndef load(u):\n    return requests.get(u, timeout=3)\n\n\nload("x")\n')
        self.assertNotIn('- [', self.run_script())

    def test_component_used_in_jsx_and_callback_by_reference(self):
        self.write('web/a.tsx', 'export function Row() { return null; }\nfunction pick() { return 1; }\nexport const list = [1].map(pick);\n')
        self.write('web/b.tsx', "import { Row } from './a';\nexport const page = <Row />;\n")
        self.assertNotIn('[unused]', self.run_script())

    def test_head_revision_is_read_without_touching_the_repository(self):
        self.git('checkout', '-q', '-b', 'topic')
        self.write('src/ItemMapper.java', MAPPER % ('', ''))
        self.commit()
        self.git('checkout', '-q', 'main')
        self.write('src/dirty.txt', 'keep')
        before = self.git('status', '--porcelain') + self.git('worktree', 'list')
        self.assertIn('[constraint]', self.run_script('--base', 'main', '--head', 'topic'))
        self.assertEqual(before, self.git('status', '--porcelain') + self.git('worktree', 'list'))

    def one_line(self, sql, args='Long id'):
        self.write('src/ItemMapper.java', f'package shop;\npublic interface ItemMapper {{\n    @Update({sql})\n    int release({args});\n}}\n')
        return self.run_script()

    def test_method_arguments_are_not_part_of_the_statement(self):
        names = '@Param("state") String state, @Param("released_at") String released_at, @Param("claimed_by") String claimed_by'
        for sql in ('"UPDATE shop.item SET state = \'RELEASED\' WHERE id = #{id}"',
                    '"UPDATE shop.item SET state = \'RELEASED\' " +\n        "WHERE id = #{id}"',
                    '{"UPDATE shop.item SET state = \'RELEASED\'", "WHERE id = #{id}"}',
                    '"""\n    UPDATE shop.item SET state = \'RELEASED\'\n    WHERE id = #{id}\n    """'):
            out = self.one_line(sql, names)
            for kind in ('[constraint]', '[state-overwrite]', '[lease]'):
                self.assertIn(kind, out, sql)

    def test_a_condition_in_a_later_part_of_the_statement_counts(self):
        out = self.one_line('"UPDATE shop.item SET state = \'DONE\' " +\n        "WHERE id = #{id} " +\n        "AND state = \'SENT\' AND claimed_by = #{me}"')
        self.assertNotIn('[state-overwrite]', out)
        self.assertNotIn('[lease]', out)

    def test_lower_case_sql_and_no_schema_prefix(self):
        self.assertIn('[constraint]', self.one_line('"update shop.item set state = \'RELEASED\' where id = #{id}"'))
        out = self.one_line('"UPDATE item SET state = \'RELEASED\' WHERE id = #{id}"')
        self.assertIn('[constraint]', out)
        self.assertIn('[personal-data]', out)

    def test_columns_added_and_dropped_later(self):
        self.write('src/db/V2__item.sql', 'ALTER TABLE shop.item ADD COLUMN currency varchar(3) NOT NULL, ADD COLUMN note numeric(9, 2) NOT NULL DEFAULT 0;\n'
                                          'ALTER TABLE shop.item DROP COLUMN order_id;\n')
        out = self.one_line('"INSERT INTO shop.item (id) VALUES (#{id})"').replace('@Update', '@Insert')
        lead = next(l for l in out.split('\n') if '[required-column]' in l)
        self.assertIn('currency', lead)
        self.assertNotIn('order_id', lead)
        self.assertNotIn('note', lead)

    def test_switch_that_misses_a_value(self):
        body = ''.join(f'            case {q}: n = {i}; break;\n' for i, q in enumerate(('"NEW"', '"PACKED"', '"SENT"', '"DONE"')))
        self.write('src/Labels.java', 'package shop;\nclass Labels {\n    int f(String s) {\n        int n = 0;\n        jdbc.query("SELECT state FROM shop.item");\n'
                                      '        switch (s) {\n' + body + '        }\n        return n;\n    }\n}\n')
        out = self.run_script()
        self.assertIn('[missing-value]', out)
        self.assertIn('RELEASED', out)

    def test_diff_prefix_settings_and_plus_lines_hide_nothing(self):
        self.write('src/a.py', '++ x\nimport requests\n\n\ndef go():\n    requests.get("x")\n')
        self.git('add', '-A')
        self.assertIn('[timeout]', self.run_script())
        for key in ('diff.noprefix', 'diff.mnemonicPrefix'):
            self.git('config', key, 'true')
            self.assertIn('[timeout]', self.run_script(), key)
            self.git('config', '--unset', key)

    def test_production_file_ending_in_it_and_python_tests(self):
        self.write('src/ItemDeposit.java', (MAPPER % ('', '')).replace('ItemMapper', 'ItemDeposit'))
        self.write('test_api.py', 'def test_export():\n    assert 1\n')
        out = self.run_script()
        self.assertIn('[constraint] src/ItemDeposit.java', out)
        self.assertNotIn('test_api.py', out)

    def test_every_lead_can_be_read(self):
        self.write('src/a.py', 'import requests\n' + 'requests.get("x")\n' * 45)
        out = self.run_script()
        self.assertIn('--limit 0', out)
        self.assertEqual(self.run_script('--base', 'HEAD', '--limit', '0').count('[timeout]'), 45)

    def test_rejected_promise_that_is_ignored(self):
        self.write('src/a.ts', 'load().catch(() => {});\n')
        self.assertIn('[swallowed-error]', self.run_script())

    def test_unknown_revision_fails(self):
        r = subprocess.run([sys.executable, '-I', SCRIPT, '--repo', self.repo, '--base', 'nope'], capture_output=True, text=True)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn('cannot resolve nope', r.stderr)


if __name__ == '__main__':
    unittest.main()
