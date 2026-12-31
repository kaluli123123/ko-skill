"""SKILL.md must survive one read, and its references must resolve.

Codex keeps about 10,000 tokens (4 bytes each) of a tool result and cuts the middle out of the rest.
"""
import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
LIMIT = 36_000  # any reference
CORE = 20_000  # SKILL.md is loaded in full by every review


class SkillSize(unittest.TestCase):
    def test_every_file_fits_one_read(self):
        for path in [ROOT / 'SKILL.md', *(ROOT / 'references').glob('*.md')]:
            self.assertLessEqual(path.stat().st_size, LIMIT, f'{path.name}: split it')
        self.assertLessEqual((ROOT / 'SKILL.md').stat().st_size, CORE, 'SKILL.md: move conditional rules to references/')

    def test_references_exist_and_are_reachable(self):
        named = set(re.findall(r'`references/([\w-]+\.md)`', (ROOT / 'SKILL.md').read_text()))
        files = {p.name for p in (ROOT / 'references').glob('*.md')}
        self.assertEqual(set(), named - files)
        # These two are opened from another reference, not from SKILL.md.
        self.assertEqual({'interleaving-model.md', 'review-record.md'}, files - named)


if __name__ == '__main__':
    unittest.main()
