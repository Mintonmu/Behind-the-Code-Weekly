import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

import weekly


class WeeklyTests(unittest.TestCase):
    def test_iso_year_and_timezone(self):
        start = weekly.monday('2020-W01')
        self.assertEqual(start, date(2019, 12, 30))
        self.assertEqual(weekly.timestamp(start), '2019-12-29T16:00:00Z')
        with self.assertRaises(ValueError):
            weekly.monday('2021-W53')

    def test_hunks(self):
        diff = ('@@ -3 +3 @@\n static_assert(old);\n@@ -53,2 +55,2 @@\n'
                '-removed\n context\n+int x = {}; // expected-error {{bad}}')
        sample = weekly.excerpt(diff)
        self.assertEqual(sample, ('诊断', 56, 'int x = {};', 'context\nint x = {}; // expected-error {{bad}}'))
        self.assertIsNone(weekly.excerpt('@@ -1 +1 @@\n-static_assert(old);\n+// static_assert(x);'))

    @patch('weekly.github')
    @patch('weekly.candidates')
    def test_mixed_tracks(self, candidates, api):
        candidates.side_effect = [[('cpp', 'one'), ('cpp2', 'two')], [('c', 'three')], [('ir', 'four')]]
        samples = [
            ('clang/test/SemaCXX/a.cpp', '+static_assert(true);'),
            ('clang/test/Sema/a.c', '+int n = nope; // expected-error {{undeclared}}'),
            ('llvm/test/Transforms/Fold/a.ll', '+; CHECK-NEXT: ret i32 3\n+  %v = add i32 1, 2\n+  ret i32 %v'),
            ('libcxx/test/std/a.cpp', '+static_assert(false == false);'),
        ]
        api.side_effect = [{'files': [{'filename': name, 'patch': '@@ -0,0 +1 @@\n' + diff}]}
                           for name, diff in samples]
        cards = weekly.select(date(2019, 12, 30))
        self.assertEqual(len(cards), 4)
        self.assertIn('C++ · 断言题', cards[0])
        self.assertIn('```c\nint n = nope;\n```', cards[1])
        question, answer = cards[2].split('<details>')
        self.assertIn('ret i32 %v', question)
        self.assertNotIn('ret i32 3', question)
        self.assertIn('ret i32 3', answer)
        self.assertIn('C++ · 断言题', cards[3])

    def test_ir_stays_in_one_function(self):
        diff = '@@ -0,0 +1,3 @@\n+; CHECK: ret i1 true\n+}\n+ret i1 false'
        self.assertIsNone(weekly.excerpt(diff, 'llvm'))

    @patch('weekly.github')
    def test_boundary_and_duplicates(self, api):
        def item(sha, stamp):
            return {'sha': sha, 'commit': {'message': 'test', 'committer': {'date': stamp}}}
        api.return_value = [item('a', '2019-12-29T16:00:00Z'), item('b', '2020-01-05T16:00:00Z')]
        self.assertEqual(weekly.candidates(weekly.monday('2020-W01')), [('a', 'test')])

    @patch('weekly.github')
    @patch('weekly.candidates', return_value=[('abc', 'test')])
    def test_publish(self, candidates, api):
        api.return_value = {'files': [{'filename': 'clang/test/SemaCXX/quiz.cpp',
                                       'patch': '@@ -0,0 +1 @@\n+static_assert(!same);'}]}
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            readme = root / 'README.md'
            readme.write_text('<!-- archive:start -->\n- [2020-W02](x)\n<!-- archive:end -->\n')
            start = weekly.monday('2020-W01')
            weekly.publish(start, root)
            issue = root / 'weekly/2020-W01.md'
            text = issue.read_text(encoding='utf-8')
            self.assertIn('```cpp\nsame\n```', text)
            self.assertIn('static_assert(!same);', text)
            self.assertIn('quiz.cpp#L1', text)
            issue.write_text('edited')
            weekly.publish(start, root)
            self.assertEqual(issue.read_text(), 'edited')
            self.assertEqual(api.call_count, 1)
            archive = readme.read_text(encoding='utf-8')
            self.assertEqual(archive.count('weekly/2020-W01.md'), 1)
            self.assertLess(archive.index('W02'), archive.index('W01'))
            candidates.return_value = []
            weekly.publish(weekly.monday('2020-W03'), root)
            self.assertFalse((root / 'weekly/2020-W03.md').exists())
