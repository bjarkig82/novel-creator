"""Applying a reviewed add-host preview, resuming it, and follow-on maintenance."""
import subprocess
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from novel_creator import debug, notebook_host, notebook_side_character, retro_issue_setup
from novel_creator.cli import ToolError
from novel_creator.notebook_host import add_host
from tests.integration import test_notebook_add_host as base, test_notebook_init

MARKER, files_of = base.MARKER, base.files_of


def git(root, *args):
    return subprocess.run(['git', '--no-optional-locks', '-C', str(root), *args],
                          check=True, capture_output=True).stdout.decode('utf-8')


def stage_note(root):
    (root / 'notes.txt').write_text('Writer note\n', encoding='utf-8')
    git(root, 'add', 'notes.txt')


class NotebookAddHostApply(unittest.TestCase):
    setUp = test_notebook_init.NotebookInitialization.setUp
    # Borrow helpers through the module so the Task 2 TestCase is not collected twice.
    book = base.NotebookAddHost.book
    commit = base.NotebookAddHost.commit

    def apply(self, book, data=None):
        data = data or add_host(book)['data']
        return add_host(book, apply=True, preview_id=data['preview_id'], expected_head=data['reviewed_head'])

    def assertSameFiles(self, actual, expected):
        self.assertEqual(sorted(actual), sorted(expected))
        self.assertEqual([path for path in expected if actual[path] != expected[path]], [])

    def test_apply_equals_native_both_layout(self):
        for language in ('en', 'is'):
            for source in ('project', 'plugin'):
                with self.subTest(language=language, source=source):
                    book = self.book(f'codex-{language}-{source}', language=language,
                                     host='codex', skill_source=source)
                    native = files_of(self.book(f'both-{language}-{source}', language=language,
                                                host='both', skill_source=source))
                    head = git(book, 'rev-parse', 'HEAD').strip()
                    git_before = {path: raw for path, raw in files_of(book, with_git=True).items()
                                  if path.startswith('.git/')}
                    preview = add_host(book)['data']
                    data = self.apply(book, preview)['data']
                    self.assertEqual((data['applied'], data['ready'], data['already_current']),
                                     (True, True, False))
                    self.assertEqual(data['changes'], preview['changes'])
                    for phrase in ('uncommitted', 'scoped Git workflow', 'Claude Code', 'Codex'):
                        self.assertIn(phrase, data['next_action'])
                    self.assertEqual('`novel-creator` Claude Code plugin' in data['next_action'],
                                     source == 'plugin')
                    self.assertSameFiles(files_of(book), native)
                    after = files_of(book, with_git=True)
                    self.assertEqual({path: raw for path, raw in after.items() if path.startswith('.git/')},
                                     git_before)
                    self.assertEqual(git(book, 'rev-parse', 'HEAD').strip(), head)
                    status = git(book, 'status', '--porcelain', '--untracked-files=all').splitlines()
                    self.assertTrue(all(line[:3] in ('?? ', ' M ') for line in status), status)
                    self.assertEqual({line[3:] for line in status}, {c['path'] for c in preview['changes']})
                    again = add_host(book)['data']
                    self.assertEqual((again['already_current'], again['changes']), (True, []))
                    done = self.apply(book, again)['data']
                    self.assertEqual((done['ready'], done['changes']), (True, []))
                    self.assertNotIn('installed', done['next_action'])
                    self.assertEqual(files_of(book, with_git=True), after)

    def test_stale_preview_and_moved_head_refuse(self):
        book = self.book('stale', host='codex')
        preview = add_host(book)['data']
        cases = (('wrong id', lambda: None, '0' * 64),
                 ('staged after preview', lambda: stage_note(book), None),
                 ('commit after preview', lambda: git(book, 'commit', '-m', 'Writer note'), None))
        for name, change, preview_id in cases:
            with self.subTest(case=name):
                change()
                before = files_of(book, with_git=True)
                with self.assertRaises(ToolError) as caught:
                    add_host(book, apply=True, preview_id=preview_id or preview['preview_id'],
                             expected_head=preview['reviewed_head'])
                self.assertEqual(caught.exception.code, 3, str(caught.exception))
                self.assertIn('stale', str(caught.exception))
                self.assertEqual(files_of(book, with_git=True), before)
        self.assertFalse((book / 'CLAUDE.md').exists())

    def test_git_state_is_rechecked_before_each_write(self):
        for name, interfere in (('head', lambda b: git(b, 'commit', '--allow-empty', '-m', 'Moved')),
                                ('index', stage_note)):
            with self.subTest(moved=name):
                book = self.book('moved-' + name, host='codex')
                changes = add_host(book)['data']['changes']
                original, calls = notebook_host._write_change, []

                def write(*args, **kwargs):
                    calls.append(args)
                    if len(calls) == 2:
                        interfere(book)
                    return original(*args, **kwargs)

                with patch.object(notebook_host, '_write_change', write), self.assertRaises(ToolError) as caught:
                    self.apply(book)
                self.assertEqual(caught.exception.code, 5)
                self.assertEqual(caught.exception.data['written_paths'], [changes[0]['path']])
                cause = caught.exception.__cause__
                self.assertIsInstance(cause, ToolError)
                self.assertEqual(cause.code, 3)
                self.assertIn(('HEAD' if name == 'head' else 'index') + ' changed during add-host', str(cause))
                self.assertFalse((book / MARKER).exists())

    def test_partial_apply_resumes(self):
        for source in ('project', 'plugin'):
            for fail_at in ('third', 'marker'):
                with self.subTest(source=source, fail_at=fail_at):
                    book = self.book(f'partial-{source}-{fail_at}', host='codex', skill_source=source)
                    native = files_of(self.book(f'partial-native-{source}-{fail_at}',
                                                host='both', skill_source=source))
                    marker_before = (book / MARKER).read_bytes() if source == 'plugin' else None
                    changes = add_host(book)['data']['changes']
                    failing = 3 if fail_at == 'third' else len(changes)
                    original, calls = notebook_host._write_change, []

                    def write(*args, **kwargs):
                        calls.append(args)
                        if len(calls) == failing:
                            raise OSError('simulated crash')
                        return original(*args, **kwargs)

                    with patch.object(notebook_host, '_write_change', write), \
                            self.assertRaises(ToolError) as caught:
                        self.apply(book)
                    error = caught.exception
                    self.assertEqual(error.code, 5)
                    self.assertEqual((error.data['ready'], error.data['partial'], error.data['novel_path']),
                                     (False, True, str(book)))
                    self.assertEqual(error.data['written_paths'], [c['path'] for c in changes[:failing - 1]])
                    if marker_before is None:
                        self.assertFalse((book / MARKER).exists())
                    else:
                        self.assertEqual((book / MARKER).read_bytes(), marker_before)
                    fresh = add_host(book)['data']
                    self.assertEqual(fresh['changes'], changes[failing - 1:])
                    self.assertEqual(self.apply(book, fresh)['data']['applied'], True)
                    self.assertSameFiles(files_of(book), native)

    def test_follow_on_maintenance_accepts_converted_book(self):
        for source in ('project', 'plugin'):
            with self.subTest(source=source):
                book = self.book(f'follow-{source}', host='codex', skill_source=source)
                self.apply(book)
                self.commit(book, 'Add Claude Code')
                side = notebook_side_character.update(book)
                self.assertTrue(side['ok'], side)
                self.assertFalse(side['data']['applied'])
                result = debug.setup(book)
                self.assertEqual(result['format'], 'novel-notebook')
                # A same-version conversion already carries the debugging pointer and
                # the both-host debugging workflow, so setup accepts it unchanged.
                self.assertEqual(result['changed_paths'], [])
                self.assertIn(b'.novel-notebook/workflows/debugging.md', (book / 'CLAUDE.md').read_bytes())
                before = files_of(book, with_git=True)
                retro = retro_issue_setup.setup(SimpleNamespace(novel=str(book), apply=False,
                                                                preview=None, expected_head=None))
                self.assertEqual((retro['host'], retro['skill_source']), ('both', source))
                self.assertEqual((retro['changes'], retro['already_current']), ([], True))
                self.assertEqual(files_of(book, with_git=True), before)


if __name__ == '__main__':
    unittest.main()
