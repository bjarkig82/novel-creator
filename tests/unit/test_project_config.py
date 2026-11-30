"""Keep project preferences local, safe to initialize, and opaque to the CLI."""
import contextlib
import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from novel_creator.cli import main


def git(root, *args):
    return subprocess.run(['git', '-C', str(root), *args], check=True, capture_output=True)


class ProjectConfigTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        git(self.root, 'init')
        (self.root / '.novel-creator').mkdir()
        (self.root / '.novel-creator/manifest.json').write_text('{}', encoding='utf-8')
        self.config = self.root / '.novel'
        self.ignore = self.root / '.gitignore'

    def preference(self):
        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            code = main(['debug', 'preference', '--novel', str(self.root), '--json'])
        return code, json.loads(stdout.getvalue()), stderr.getvalue()

    def test_preference_is_read_only_and_does_not_return_other_keys(self):
        (self.root / '.novel-creator/local').write_bytes(b'unrelated local file')
        self.assertEqual(self.preference(), (0, {'ok': True, 'data': {'enabled': False}}, ''))
        self.assertFalse(self.config.exists())
        self.ignore.write_bytes(b'/.novel\n')
        raw = b'UNKNOWN=private # opaque\r\n DEBUGGING = TrUe # comment\r\n'
        self.config.write_bytes(raw)
        self.assertEqual(self.preference(), (0, {'ok': True, 'data': {'enabled': True}}, ''))
        self.assertEqual(self.config.read_bytes(), raw)
        self.assertNotEqual(os.environ.get('UNKNOWN'), 'private')

    def test_preference_accepts_a_utf8_bom_before_the_first_assignment(self):
        self.ignore.write_bytes(b'/.novel\n')
        self.config.write_bytes(b'\xef\xbb\xbfDEBUGGING=true\r\n')
        self.assertEqual(self.preference(), (0, {'ok': True, 'data': {'enabled': True}}, ''))

    def test_bad_preference_has_a_sanitized_error(self):
        self.ignore.write_bytes(b'/.novel\n')
        for raw in (b'DEBUGGING=unexpected-private-value\n', b'DEBUGGING=true\nDEBUGGING=false\n',
                    b'DEBUGGING="true"\n', b'DEBUGGING\n', b'UNKNOWN=\xff\n'):
            with self.subTest(raw=raw):
                self.config.write_bytes(raw)
                code, result, stderr = self.preference()
                self.assertNotEqual(code, 0)
                self.assertFalse(result['ok'])
                self.assertNotIn('unexpected-private-value', str(result) + stderr)

    def test_existing_unignored_preference_fails(self):
        self.ignore.write_bytes(b'/.novel\n!/.novel\n')
        raw = b'DEBUGGING=true\n'
        self.config.write_bytes(raw)
        code, result, stderr = self.preference()
        self.assertEqual(code, 3)
        self.assertFalse(result['ok'])
        self.assertIn('Git-ignored', stderr)
        self.assertEqual(self.config.read_bytes(), raw)

    def test_canonical_ignore_is_appended_after_negation_and_preserves_bytes(self):
        from novel_creator import project_config

        raw = b'# \xff\r\n/.novel\r\n!/.novel'
        updated = raw + b'\r\n/.novel\r\n'
        self.assertEqual(project_config.append_project_config_ignore(raw), updated)
        self.assertEqual(project_config.append_project_config_ignore(updated), updated)
        self.ignore.write_bytes(updated)
        git(self.root, 'check-ignore', '--no-index', '--', '.novel')

    def test_default_requires_effective_ignore_and_is_created_once(self):
        from novel_creator import project_config

        with self.assertRaises(project_config.ProjectConfigError):
            project_config.ensure_project_config(self.root)
        self.assertFalse(self.config.exists())
        (self.root / '.gitignore').write_bytes(b'/.novel\n')
        self.assertTrue(project_config.ensure_project_config(self.root))
        self.assertEqual(self.config.read_bytes(), b'DEBUGGING=false\n')
        if os.name == 'posix':
            self.assertEqual(self.config.stat().st_mode & 0o777, 0o600)
        raw = b'OTHER=preserve-without-reading\xff\n'
        self.config.write_bytes(raw)
        self.assertFalse(project_config.ensure_project_config(self.root))
        self.assertEqual(self.config.read_bytes(), raw)

    def test_tracked_index_and_head_are_rejected_even_if_worktree_file_is_missing(self):
        from novel_creator import project_config

        self.config.write_bytes(b'PRIVATE=preserve\n')
        git(self.root, 'add', '--', '.novel')
        with self.assertRaises(project_config.ProjectConfigError):
            project_config.validate_project_config(self.root)
        git(self.root, '-c', 'user.name=Test', '-c', 'user.email=test@example.com',
            'commit', '-qm', 'track config')
        git(self.root, 'rm', '-f', '--', '.novel')
        with self.assertRaises(project_config.ProjectConfigError):
            project_config.validate_project_config(self.root)

    def test_hardlinked_config_is_rejected_without_reading_it(self):
        from novel_creator import project_config

        other = self.root / 'private'
        other.write_bytes(b'DEBUGGING=true\n')
        os.link(other, self.config)
        with self.assertRaises(project_config.ProjectConfigError):
            project_config.validate_project_config(self.root)
        self.assertNotEqual(self.preference()[0], 0)

    def test_case_insensitive_repository_rejects_config_alias_in_index_and_head(self):
        from novel_creator import project_config

        git(self.root, 'config', 'core.ignoreCase', 'true')
        (self.root / '.NOVEL').write_bytes(b'PRIVATE=preserve\n')
        git(self.root, 'add', '--', '.NOVEL')
        with self.assertRaises(project_config.ProjectConfigError):
            project_config.validate_project_config(self.root)
        git(self.root, '-c', 'user.name=Test', '-c', 'user.email=test@example.com',
            'commit', '-qm', 'track config alias')
        git(self.root, 'rm', '-f', '--', '.NOVEL')
        with self.assertRaises(project_config.ProjectConfigError):
            project_config.validate_project_config(self.root)

    def test_sync_failure_removes_own_incomplete_file_and_can_retry(self):
        from novel_creator import project_config

        self.ignore.write_bytes(b'/.novel\n')
        with patch('novel_creator.project_config.os.fsync', side_effect=OSError), \
                self.assertRaises(project_config.ProjectConfigError):
            project_config.ensure_project_config(self.root)
        self.assertFalse(self.config.exists())
        self.assertTrue(project_config.ensure_project_config(self.root))
        self.assertEqual(self.config.read_bytes(), b'DEBUGGING=false\n')

    @unittest.skipUnless(os.name == 'posix', 'renaming an open file requires POSIX')
    def test_sync_failure_preserves_replacement_file(self):
        from novel_creator import project_config

        self.ignore.write_bytes(b'/.novel\n')
        replacement = self.root / 'replacement'
        raw = b'DEBUGGING=true\n'
        replacement.write_bytes(raw)

        def replace_and_fail(descriptor):
            replacement.replace(self.config)
            raise OSError('simulated sync failure')

        with patch('novel_creator.project_config.os.fsync', side_effect=replace_and_fail), \
                self.assertRaises(project_config.ProjectConfigError):
            project_config.ensure_project_config(self.root)
        self.assertEqual(self.config.read_bytes(), raw)
