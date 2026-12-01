import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import unittest
from unittest.mock import patch

from novel_creator.cli import ToolError, main
from tests.helpers import git, repository


FIRST = 'manuscript/chapters/chapter-one.md'
SECOND = 'manuscript/chapters/chapter-two.md'
KEY = 'sk-synthetic-fixture-only'


class AudiobookCLI(unittest.TestCase):
    def setUp(self):
        self.root = self.enterContext(repository())
        entry = self.root / '.novel-creator/workflows/entry.md'
        entry.parent.mkdir()
        entry.write_text('# Legacy fixture workflow\n', encoding='utf-8')
        (self.root / '.gitignore').write_text('/.novel\n/audiobook/\n', encoding='utf-8')
        (self.root / '.novel').write_text(f'DEBUGGING=false\nOPENAI_API_KEY={KEY}\nOTHER=untouched\n',
                                          encoding='utf-8')
        (self.root / FIRST).parent.mkdir(parents=True)
        (self.root / FIRST).write_text('# One\n\nOld draft.', encoding='utf-8')
        (self.root / SECOND).write_text('# Tvö\n\nÞóra beið.', encoding='utf-8')
        git(self.root, 'add', '.gitignore', entry.relative_to(self.root).as_posix(), FIRST, SECOND)
        git(self.root, 'commit', '-m', 'Save two synthetic chapter drafts')
        self.head = git(self.root, 'rev-parse', 'HEAD')
        self.enterContext(patch.dict(os.environ, {'OPENAI_API_KEY': 'sk-wrong-environment-key'}))
        self.speech = self.enterContext(patch('novel_creator.audiobook_audio.write_mp3',
                                              side_effect=self.write_audio))
        self.enterContext(patch('novel_creator.audiobook_audio.require_audio_dependencies'))

    @staticmethod
    def write_audio(key, text, stream, **settings):
        stream.write(('Audio for ' + text).encode('utf-8'))

    def run_cli(self, *paths, flags=()):
        args = ['audiobook', 'generate', '--novel', str(self.root), '--json', *flags]
        for path in paths:
            args += ['--chapter', path]
        with contextlib.redirect_stdout(io.StringIO()) as stdout, contextlib.redirect_stderr(io.StringIO()) as stderr:
            code = main(args)
        output = stdout.getvalue() + stderr.getvalue()
        self.assertNotIn(KEY, output)
        self.assertNotIn('sk-wrong-environment-key', output)
        return code, json.loads(stdout.getvalue()), stderr.getvalue()

    @unittest.skipUnless(importlib.util.find_spec('markdown_it'), 'requires the audiobook extra')
    def test_reads_working_drafts_and_outputs_only_requested_chapters_in_order(self):
        (self.root / FIRST).write_text('# One\n\nIntermediate draft.', encoding='utf-8')
        git(self.root, 'add', FIRST)
        staged = git(self.root, 'ls-files', '--stage')
        (self.root / FIRST).write_text('# One\n\nThe new *draft*.', encoding='utf-8')
        code, result, _ = self.run_cli(SECOND, FIRST)
        self.assertEqual(code, 0, result)
        data = result['data']
        self.assertTrue(data['ai_generated'])
        self.assertEqual([item['chapter'] for item in data['files']], [SECOND, FIRST])
        self.assertEqual([Path(item['path']).relative_to(self.root).as_posix() for item in data['files']],
                         ['audiobook/chapters/chapter-two.mp3', 'audiobook/chapters/chapter-one.mp3'])
        self.assertEqual([call.args[0] for call in self.speech.call_args_list], [KEY, KEY])
        self.assertIn('Þóra beið.', self.speech.call_args_list[0].args[1])
        self.assertIn('The new draft.', self.speech.call_args_list[1].args[1])
        self.assertEqual(git(self.root, 'rev-parse', 'HEAD'), self.head)
        self.assertEqual(git(self.root, 'ls-files', '--stage'), staged)
        self.assertEqual(git(self.root, 'status', '--porcelain'), f'MM {FIRST}')

    @unittest.skipUnless(importlib.util.find_spec('markdown_it'), 'requires the audiobook extra')
    def test_project_defaults_and_independent_one_off_overrides(self):
        config = self.root / '.novel'
        original = config.read_bytes()
        cases = (
            (b'', (), 'marin', None),
            (b'AUDIOBOOK_VOICE=cedar\n', (), 'cedar', None),
            (b'AUDIOBOOK_DIRECTION="Quietly."\n', (), 'marin', 'Quietly.'),
            (b'AUDIOBOOK_VOICE=cedar\nAUDIOBOOK_DIRECTION=Quickly.\n',
             ('--direction', 'Read slowly.'), 'cedar', 'Read slowly.'),
            (b'AUDIOBOOK_VOICE=cedar\nAUDIOBOOK_DIRECTION=Quickly.\n',
             ('--voice', 'sage'), 'sage', 'Quickly.'),
        )
        for settings, flags, voice, direction in cases:
            with self.subTest(settings=settings, flags=flags):
                config.write_bytes(original + settings)
                code, result, _ = self.run_cli(FIRST, flags=flags)
                self.assertEqual(code, 0, result)
                self.assertEqual(self.speech.call_args.kwargs, {'voice': voice, 'direction': direction})
                self.assertEqual(config.read_bytes(), original + settings)

    def test_unknown_voice_or_ambiguous_config_fails_privately_before_narration(self):
        config = self.root / '.novel'
        original = config.read_bytes()
        for settings, flags in ((b'', ('--voice', 'private-invalid-value')),
                                (b'AUDIOBOOK_VOICE=private-invalid-value', ()),
                                (b'AUDIOBOOK_DIRECTION="private-invalid-value', ()),
                                (b'AUDIOBOOK_VOICE=marin\nAUDIOBOOK_VOICE=cedar', ())):
            config.write_bytes(original + settings)
            code, result, err = self.run_cli(FIRST, flags=flags)
            self.assertNotEqual(code, 0)
            self.assertNotIn('private-invalid-value', str(result) + err)
        self.speech.assert_not_called()
        self.assertFalse((self.root / 'audiobook').exists())

    def test_invalid_selection_fails_before_narration(self):
        for paths in ((FIRST, FIRST), (FIRST, 'manuscript/history/older.md'),
                      (FIRST, 'manuscript/index.md'), (FIRST, '../elsewhere.md'),
                      (FIRST, 'manuscript/missing.md')):
            with self.subTest(paths=paths):
                code, result, _ = self.run_cli(*paths)
                self.assertNotEqual(code, 0, result)
        self.speech.assert_not_called()
        self.assertFalse((self.root / 'audiobook').exists())

    def test_preflight_identifies_a_missing_chapter_in_the_selection(self):
        missing = 'manuscript/chapters/missing.md'
        code, result, _ = self.run_cli(FIRST, missing)
        self.assertNotEqual(code, 0, result)
        self.assertEqual(result['error']['affected_refs'], [missing])
        self.speech.assert_not_called()

    @unittest.skipUnless(importlib.util.find_spec('markdown_it'), 'requires the audiobook extra')
    def test_conflicting_parent_and_file_destinations_fail_before_narration(self):
        nested = 'manuscript/chapters/chapter-one.mp3/nested.md'
        (self.root / nested).parent.mkdir()
        (self.root / nested).write_text('A synthetic draft.', encoding='utf-8')
        for paths in ((FIRST, nested), (nested, FIRST)):
            with self.subTest(paths=paths):
                code, result, _ = self.run_cli(*paths)
                self.assertNotEqual(code, 0, result)
        self.speech.assert_not_called()
        self.assertFalse((self.root / 'audiobook').exists())

    @unittest.skipUnless(importlib.util.find_spec('markdown_it'), 'requires the audiobook extra')
    def test_temporary_paths_must_be_ignored_before_any_narration(self):
        nested = 'manuscript/elsewhere/chapter-three.md'
        (self.root / nested).parent.mkdir()
        (self.root / nested).write_text('A synthetic draft.', encoding='utf-8')
        (self.root / '.gitignore').write_text(
            '/.novel\n/audiobook/**/*.mp3\n/audiobook/chapters/.novel-audio-*.tmp\n',
            encoding='utf-8')
        code, result, _ = self.run_cli(FIRST, nested)
        self.assertNotEqual(code, 0, result)
        self.assertIn('ignored', result['error']['message'])
        self.speech.assert_not_called()
        self.assertFalse((self.root / 'audiobook').exists())

    def test_missing_or_tracked_key_fails_without_environment_fallback(self):
        secret = self.root / '.novel'
        secret.unlink()
        code, result, _ = self.run_cli(FIRST)
        self.assertNotEqual(code, 0, result)
        self.assertIn('.novel', result['error']['message'])
        secret.write_text(f'OPENAI_API_KEY={KEY}', encoding='utf-8')
        git(self.root, 'add', '-f', '.novel')
        git(self.root, 'commit', '-m', 'Synthetic tracked credential fixture')
        git(self.root, 'rm', '--cached', '.novel')
        code, result, _ = self.run_cli(FIRST)
        self.assertNotEqual(code, 0, result)
        self.assertIn('tracked', result['error']['message'])
        self.speech.assert_not_called()

    def test_redirected_key_and_output_are_rejected(self):
        secret = self.root / '.novel'
        moved = self.root / 'secret-fixture'
        secret.rename(moved)
        try:
            secret.symlink_to(moved)
        except OSError as error:
            self.skipTest(f'symlinks unavailable: {error}')
        code, result, _ = self.run_cli(FIRST)
        self.assertNotEqual(code, 0, result)
        secret.unlink()
        moved.rename(secret)
        (self.root / 'audiobook').symlink_to(self.root / 'manuscript', target_is_directory=True)
        code, result, _ = self.run_cli(FIRST)
        self.assertNotEqual(code, 0, result)
        self.speech.assert_not_called()

    def test_malformed_or_duplicate_key_assignments_are_sanitized(self):
        secret = self.root / '.novel'
        for assignment in (f'OPENAI_API_KEY="{KEY}"',
                           f'OPENAI_API_KEY={KEY}\nOPENAI_API_KEY={KEY}',
                           f'OPENAI_API_KEY={KEY}\nexport OPENAI_API_KEY={KEY}',
                           f'OPENAI_API_KEY={KEY}\nOPENAI_API_KEY: {KEY}'):
            with self.subTest(kind=assignment.splitlines()[-1].split(KEY)[0]):
                secret.write_text(f'DEBUGGING=false\n{assignment}\nOTHER=untouched\n',
                                  encoding='utf-8')
                code, result, diagnostics = self.run_cli(FIRST)
                self.assertNotEqual(code, 0, result)
                self.assertIn('OPENAI_API_KEY', result['error']['message'])
                self.assertNotIn(KEY, repr((result, diagnostics)))
        self.speech.assert_not_called()

    def test_unguarded_key_or_tracked_output_is_rejected(self):
        ignore = self.root / '.gitignore'
        ignore.write_text('/audiobook/\n', encoding='utf-8')
        code, result, _ = self.run_cli(FIRST)
        self.assertNotEqual(code, 0, result)
        self.assertIn('ignored', result['error']['message'])
        ignore.write_text('/.novel\n/audiobook/\n', encoding='utf-8')
        previous = self.root / 'audiobook/chapters/chapter-one.mp3'
        previous.parent.mkdir(parents=True)
        previous.write_bytes(b'previous audio')
        git(self.root, 'add', '-f', previous.relative_to(self.root).as_posix())
        code, result, _ = self.run_cli(FIRST)
        self.assertNotEqual(code, 0, result)
        self.assertIn('tracked', result['error']['message'])
        self.assertEqual(previous.read_bytes(), b'previous audio')
        self.speech.assert_not_called()

    @unittest.skipUnless(importlib.util.find_spec('markdown_it'), 'requires the audiobook extra')
    def test_mid_chapter_failure_preserves_previous_mp3_and_reports_completed_files(self):
        previous = self.root / 'audiobook/chapters/chapter-two.mp3'
        previous.parent.mkdir(parents=True)
        previous.write_bytes(b'previous audio')

        def fail_second(key, text, stream, **settings):
            self.write_audio(key, text, stream)
            if 'Þóra' in text:
                raise ToolError(5, 'OpenAI Realtime disconnected during narration.')

        self.speech.side_effect = fail_second
        code, result, stderr = self.run_cli(FIRST, SECOND)
        self.assertEqual(code, 5)
        self.assertFalse(result['ok'])
        self.assertEqual(result['data']['failed_chapter'], SECOND)
        self.assertEqual([item['chapter'] for item in result['data']['files']], [FIRST])
        self.assertTrue(Path(result['data']['files'][0]['path']).is_file())
        self.assertEqual(previous.read_bytes(), b'previous audio')
        self.assertEqual({p.name for p in previous.parent.iterdir()},
                         {'chapter-one.mp3', 'chapter-two.mp3'})
        self.assertNotIn('Þóra', stderr)
