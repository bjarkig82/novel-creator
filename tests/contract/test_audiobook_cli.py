import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import stat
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

    def run_cli(self, *paths, flags=(), json_output=True, action='generate'):
        args = ['audiobook', action, '--novel', str(self.root), *flags]
        if json_output:
            args.append('--json')
        for path in paths:
            args += ['--chapter', path]
        with contextlib.redirect_stdout(io.StringIO()) as stdout, contextlib.redirect_stderr(io.StringIO()) as stderr:
            code = main(args)
        output = stdout.getvalue() + stderr.getvalue()
        self.assertNotIn(KEY, output)
        self.assertNotIn('sk-wrong-environment-key', output)
        result = json.loads(stdout.getvalue()) if json_output else stdout.getvalue()
        return code, result, stderr.getvalue()

    @unittest.skipUnless(importlib.util.find_spec('markdown_it'), 'requires the Markdown parser')
    def test_audition_uses_only_selected_saved_lines_and_keeps_separate_audio(self):
        chapter = self.root / FIRST
        saved = b'# One\r\n\r\nNever include this.\r\n\r\nListen to *this*.\r\nThen this.\r\n\r\nNot this either.\r\n'
        chapter.write_bytes(saved)
        preview = self.root / 'audiobook/chapters/chapter-one.mp3'
        preview.parent.mkdir(parents=True)
        preview.write_bytes(b'full chapter')
        head = git(self.root, 'rev-parse', 'HEAD')
        takes = []
        for voice in ('cedar', 'sage'):
            code, result, _ = self.run_cli(
                FIRST, action='audition',
                flags=('--start-line', '5', '--end-line', '6', '--voice', voice,
                       '--direction', 'Read softly.'),
            )
            self.assertEqual(code, 0, result)
            file, = result['data']['files']
            path = Path(file['path'])
            self.assertTrue(path.is_relative_to(self.root / 'audiobook/auditions'))
            self.assertEqual((file['chapter'], file['start_line'], file['end_line']), (FIRST, 5, 6))
            self.assertEqual(self.speech.call_args.args[:2], (KEY, 'Listen to this. Then this.'))
            self.assertEqual(self.speech.call_args.kwargs, {'voice': voice, 'direction': 'Read softly.'})
            takes.append(path)
        self.assertNotEqual(*takes)
        self.assertTrue(all(path.is_file() for path in takes))
        self.assertEqual(preview.read_bytes(), b'full chapter')
        self.assertEqual(chapter.read_bytes(), saved)
        self.assertEqual(git(self.root, 'rev-parse', 'HEAD'), head)

    def test_invalid_audition_bounds_stop_before_any_audio(self):
        for start, end in (('0', '2'), ('3', '2'), ('1', '4'), ('2', '2')):
            with self.subTest(start=start, end=end):
                code, result, _ = self.run_cli(
                    FIRST, action='audition', flags=('--start-line', start, '--end-line', end),
                )
                self.assertNotEqual(code, 0, result)
                self.assertEqual(result['error']['affected_refs'], [FIRST])
        self.speech.assert_not_called()
        self.assertFalse((self.root / 'audiobook').exists())

    @unittest.skipUnless(importlib.util.find_spec('markdown_it'), 'requires the Markdown parser')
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
        self.assertEqual([item['source'] for item in data['files']], ['manuscript', 'manuscript'])
        self.assertEqual([Path(item['path']).relative_to(self.root).as_posix() for item in data['files']],
                         ['audiobook/chapters/chapter-two.mp3', 'audiobook/chapters/chapter-one.mp3'])
        self.assertEqual([call.args[0] for call in self.speech.call_args_list], [KEY, KEY])
        self.assertIn('Þóra beið.', self.speech.call_args_list[0].args[1])
        self.assertIn('The new draft.', self.speech.call_args_list[1].args[1])
        self.assertEqual(git(self.root, 'rev-parse', 'HEAD'), self.head)
        self.assertEqual(git(self.root, 'ls-files', '--stage'), staged)
        self.assertEqual(git(self.root, 'status', '--porcelain'), f'MM {FIRST}')

    @unittest.skipUnless(importlib.util.find_spec('markdown_it'), 'requires the Markdown parser')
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

    @unittest.skipUnless(importlib.util.find_spec('markdown_it'), 'requires the Markdown parser')
    def test_alternate_takes_keep_both_outputs_and_refuse_reuse(self):
        default = 'audiobook/chapters/chapter-one.mp3'
        alternate = 'audiobook/takes/chapter-one-cedar.mp3'
        code, result, _ = self.run_cli(FIRST)
        self.assertEqual(code, 0, result)
        original = (self.root / default).read_bytes()
        self.speech.side_effect = lambda key, text, stream, **settings: stream.write(b'generated cedar take')
        code, result, _ = self.run_cli(FIRST, flags=('--output', alternate, '--voice', 'cedar'))
        self.assertEqual(code, 0, result)
        self.assertEqual(Path(result['data']['files'][0]['path']), self.root / alternate)
        self.assertEqual(self.speech.call_args.kwargs['voice'], 'cedar')
        self.assertEqual((self.root / default).read_bytes(), original)
        self.assertEqual((self.root / alternate).read_bytes(), b'generated cedar take')
        self.speech.reset_mock()
        code, result, _ = self.run_cli(FIRST, flags=('--output', alternate))
        self.assertNotEqual(code, 0, result)
        self.speech.assert_not_called()

    def test_alternate_output_rejects_invalid_paths_and_multiple_chapters(self):
        for output in ('outside.mp3', str(self.root / 'audiobook/take.mp3'),
                       'audiobook/../escape.mp3', 'audiobook//take.mp3',
                       'audiobook/take.wav', 'audiobook/CON.mp3',
                       'audiobook/sub./take.mp3', r'audiobook\take.mp3'):
            with self.subTest(output=output):
                code, result, _ = self.run_cli(FIRST, flags=('--output', output))
                self.assertNotEqual(code, 0, result)
        code, result, _ = self.run_cli(FIRST, SECOND, flags=('--output', 'audiobook/take.mp3'))
        self.assertNotEqual(code, 0, result)
        self.speech.assert_not_called()
        self.assertFalse((self.root / 'audiobook').exists())

    def test_alternate_output_refuses_redirected_paths(self):
        output = self.root / 'audiobook'
        output.mkdir()
        outside = self.root / 'outside'
        outside.mkdir()
        sentinel = outside / 'take.mp3'
        sentinel.write_bytes(b'keep')
        try:
            (output / 'redirect').symlink_to(outside, target_is_directory=True)
            (output / 'take.mp3').symlink_to(sentinel)
        except OSError as error:
            self.skipTest(f'Cannot create test symlinks: {error}')
        for relative in ('audiobook/redirect/take.mp3', 'audiobook/take.mp3'):
            with self.subTest(relative=relative):
                code, result, _ = self.run_cli(FIRST, flags=('--output', relative))
                self.assertNotEqual(code, 0, result)
        self.assertEqual(sentinel.read_bytes(), b'keep')
        self.speech.assert_not_called()

    @unittest.skipUnless(importlib.util.find_spec('markdown_it'), 'requires the Markdown parser')
    def test_alternate_output_does_not_replace_a_take_created_during_render(self):
        take = 'audiobook/takes/race.mp3'
        target = self.root / take

        def other_take_wins(key, narration, stream, **settings):
            target.write_bytes(b'first take')
            self.write_audio(key, narration, stream, **settings)

        self.speech.side_effect = other_take_wins
        code, result, _ = self.run_cli(FIRST, flags=('--output', take))
        self.assertNotEqual(code, 0, result)
        self.assertEqual(target.read_bytes(), b'first take')
        self.assertEqual(list(target.parent.iterdir()), [target])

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

    @unittest.skipUnless(importlib.util.find_spec('markdown_it'), 'requires the Markdown parser')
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

    @unittest.skipUnless(importlib.util.find_spec('markdown_it'), 'requires the Markdown parser')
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

    @unittest.skipUnless(importlib.util.find_spec('markdown_it'), 'requires the Markdown parser')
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

    def run_script(self, action, chapter=FIRST, *flags):
        args = ['audiobook', 'script', action, '--novel', str(self.root), '--chapter', chapter, '--json', *flags]
        with contextlib.redirect_stdout(io.StringIO()) as stdout, contextlib.redirect_stderr(io.StringIO()) as stderr:
            code = main(args)
        self.assertNotIn(KEY, stdout.getvalue() + stderr.getvalue())
        return code, json.loads(stdout.getvalue())

    def prepare_script_fixture(self, chapter=FIRST, *flags, roles=None):
        code, result = self.run_script('source', chapter, *flags)
        self.assertEqual(code, 0, result)
        source = result['data']
        cast = {'format': 'novel-audiobook-cast', 'version': 1,
                'roles': roles or {'narrator': {'name': 'Narrator'}}}
        cast_path = self.root / source['cast_path']
        cast_path.parent.mkdir(exist_ok=True)
        cast_path.write_text('```json\n' + json.dumps(cast) + '\n```\n', encoding='utf-8')
        return source

    def save_script_fixture(self, source, *, attribution='confirmed', excerpt=None,
                            status='draft', passages=None):
        metadata = {'format': 'novel-audiobook-script', 'version': 1,
                    'kind': 'sample' if excerpt else 'chapter', 'chapter_ref': source['chapter'],
                    'chapter_id': source['chapter_id'], 'status': status, 'source_sha256': source['source_sha256']}
        spoken = source['prepared_text']
        relative = source['path']
        if excerpt:
            start, end = excerpt
            metadata['excerpt'] = {'start': start, 'end': end}
            spoken = spoken[start:end]
            relative = source['sample_path']
        passage = {'role_id': 'narrator', 'attribution': attribution}
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        raw = '```json\n' + json.dumps(metadata) + '\n```\n\n'
        for passage, spoken in passages or [(passage, spoken)]:
            raw += '```json\n' + json.dumps(passage) + '\n```\n' + '```spoken\n' + spoken + '\n```\n'
        path.write_bytes(raw.replace('\n', '\r\n').encode('utf-8-sig'))
        return path

    @unittest.skipUnless(importlib.util.find_spec('markdown_it'), 'requires the Markdown parser')
    def test_generate_automatically_mixes_script_and_manuscript(self):
        source = self.prepare_script_fixture()
        self.save_script_fixture(source, status='ready')

        def render_script(key, passages, stream):
            stream.write(b'Script audio')
            (self.root / SECOND).write_text('Revised during rendering.', encoding='utf-8')

        with patch('novel_creator.audiobook_audio.write_script_mp3', side_effect=render_script) as render:
            code, result, _ = self.run_cli(FIRST, SECOND)
        self.assertEqual(code, 0, result)
        files = result['data']['files']
        self.assertEqual([(item['chapter'], item['source']) for item in files],
                         [(FIRST, 'script'), (SECOND, 'manuscript')])
        self.assertEqual(Path(files[0]['path']).read_bytes(), b'Script audio')
        self.assertEqual(render.call_args.args[0], KEY)
        self.assertEqual(render.call_args.args[1][0].text, source['prepared_text'])
        self.assertEqual(self.speech.call_args.args[:2], (KEY, 'Tvö\n\nÞóra beið.'))

    @unittest.skipUnless(importlib.util.find_spec('markdown_it'), 'requires the Markdown parser')
    def test_omits_only_internal_headings_after_validating_ready_script(self):
        (self.root / FIRST).write_text(
            '# One\n\nBefore breakfast.\n\n## At the gate\n\n'
            'At the gate\n\n### Long Farewell\n\n"Goodbye," Iris said.\n', encoding='utf-8')
        source = self.prepare_script_fixture(roles={
            'narrator': {'name': 'Narrator'},
            'iris': {'name': 'Iris', 'voice': 'coral'},
        })
        narrator = {'role_id': 'narrator', 'attribution': 'confirmed'}
        iris = {'role_id': 'iris', 'attribution': 'confirmed', 'cue': 'Softly.'}
        passages = [(narrator, 'One\n\nBefore breakfast.'),
                    (narrator, 'At the gate\n\nAt the gate'),
                    (narrator, 'Long'), (narrator, 'Farewell'),
                    (iris, '"Goodbye,"'), (narrator, 'Iris said.')]
        script = self.save_script_fixture(source, status='ready', passages=passages)
        script_before = script.read_bytes()
        with patch('novel_creator.audiobook_audio.write_script_mp3',
                   side_effect=lambda key, parts, stream: stream.write(b'Audio')) as render:
            code, result, _ = self.run_cli(FIRST)
            self.assertEqual(code, 0, result)
            self.assertEqual([part.text for part in render.call_args.args[1]],
                             [spoken for _, spoken in passages])
            default_take = Path(result['data']['files'][0]['path'])
            alternate = 'audiobook/takes/without-scene-headings.mp3'
            code, result, _ = self.run_cli(FIRST, flags=('--omit-scene-headings', '--output', alternate))
            self.assertEqual(code, 0, result)
            self.assertEqual(Path(result['data']['files'][0]['path']), self.root / alternate)
            self.assertEqual((self.root / alternate).read_bytes(), b'Audio')
            self.assertEqual(default_take.read_bytes(), b'Audio')
            actual = [(part.text, part.voice, part.direction) for part in render.call_args.args[1]]
            self.assertEqual(actual, [('One\n\nBefore breakfast.', 'marin', None),
                                      ('At the gate', 'marin', None),
                                      ('"Goodbye,"', 'coral', 'Softly.'),
                                      ('Iris said.', 'marin', None)])
            self.assertEqual(script.read_bytes(), script_before)

            render.reset_mock()
            for invalid in (passages[:2] + passages[4:], [*passages[:-1], (narrator, 'Iris whispered.')]):
                self.save_script_fixture(source, status='ready', passages=invalid)
                code, result, error = self.run_cli(FIRST, flags=('--omit-scene-headings',))
                self.assertNotEqual(code, 0, result)
                self.assertIn('cover the prepared source exactly once and in order', error)
            render.assert_not_called()
        self.speech.assert_not_called()

    @unittest.skipUnless(importlib.util.find_spec('markdown_it'), 'requires the Markdown parser')
    def test_omit_scene_headings_requires_script_for_every_selected_chapter(self):
        self.save_script_fixture(self.prepare_script_fixture(), status='ready')
        with patch('novel_creator.audiobook_audio.write_script_mp3') as render:
            code, result, error = self.run_cli(FIRST, SECOND, flags=('--omit-scene-headings',))
            self.assertNotEqual(code, 0, result)
            self.assertIn('ready audiobook script', error)
            self.assertEqual(result['error']['affected_refs'], [SECOND])
            render.assert_not_called()
        self.speech.assert_not_called()

    @unittest.skipUnless(importlib.util.find_spec('markdown_it'), 'requires the Markdown parser')
    def test_generate_reports_source_without_changing_plain_paths(self):
        self.save_script_fixture(self.prepare_script_fixture(), status='ready')
        with patch('novel_creator.audiobook_audio.write_script_mp3',
                   side_effect=lambda key, passages, stream: stream.write(b'Script audio')):
            code, stdout, stderr = self.run_cli(FIRST, SECOND, json_output=False)
        self.assertEqual(code, 0, stderr)
        self.assertEqual(stdout.splitlines(), [
            str(self.root / 'audiobook/chapters/chapter-one.mp3'),
            str(self.root / 'audiobook/chapters/chapter-two.mp3'),
        ])
        self.assertIn(f'Rendered {FIRST} from script.', stderr)
        self.assertIn(f'Rendered {SECOND} from manuscript.', stderr)

    @unittest.skipUnless(importlib.util.find_spec('markdown_it'), 'requires the Markdown parser')
    def test_invalid_script_stops_batch_before_synthesis(self):
        from novel_creator import storage

        source = self.prepare_script_fixture(SECOND)
        original_chapter = (self.root / SECOND).read_bytes()
        for problem, message in (('draft', 'draft'), ('stale', 'stale'), ('malformed', 'JSON'),
                                 ('redirected', 'ordinary directories and files')):
            with self.subTest(problem=problem):
                status = 'draft' if problem == 'draft' else 'ready'
                script = self.save_script_fixture(source, status=status)
                (self.root / SECOND).write_bytes(original_chapter)
                if problem == 'stale':
                    (self.root / SECOND).write_text('A private revision.', encoding='utf-8')
                if problem == 'malformed':
                    script.write_text('```json\nprivate wrong JSON\n```', encoding='utf-8')

                path_mode = storage._path_mode

                def mode(path):
                    if problem == 'redirected' and path == script:
                        return stat.S_IFLNK
                    return path_mode(path)

                with (
                    patch.object(storage, '_path_mode', side_effect=mode),
                    patch('novel_creator.audiobook_audio.write_script_mp3') as render,
                ):
                    code, result, stderr = self.run_cli(FIRST, SECOND)
                self.assertNotEqual(code, 0)
                self.assertEqual(result['error']['affected_refs'], [SECOND])
                self.assertIn(message, stderr)
                self.assertIn(SECOND, stderr)
                self.assertIn('--manuscript-only', stderr)
                self.assertNotIn('private', stderr)
                self.assertFalse((self.root / 'audiobook').exists())
                self.speech.assert_not_called()
                render.assert_not_called()

    @unittest.skipUnless(importlib.util.find_spec('markdown_it'), 'requires the Markdown parser')
    def test_unverifiable_passage_stops_rendering_and_readiness(self):
        (self.root / SECOND).write_text('One. … Two.', encoding='utf-8')
        source = self.prepare_script_fixture(SECOND)
        narrator = {'role_id': 'narrator', 'attribution': 'confirmed'}
        passages = [(narrator, part) for part in ('One.', '…', 'Two.')]
        self.save_script_fixture(source, status='ready', passages=passages)
        with patch('novel_creator.audiobook_audio.write_script_mp3') as render:
            code, result, stderr = self.run_cli(FIRST, SECOND)
        self.assertEqual(code, 2, result)
        self.assertEqual(result['error']['affected_refs'], [SECOND])
        self.assertIn('passage 2', stderr)
        self.assertIn('Join standalone punctuation', stderr)
        self.speech.assert_not_called()
        render.assert_not_called()
        self.assertFalse((self.root / 'audiobook').exists())

        path = self.save_script_fixture(source, passages=passages)
        draft = path.read_bytes()
        for action in ('check', 'mark-ready'):
            with self.subTest(action=action):
                code, result = self.run_script(action, SECOND)
                self.assertEqual(code, 2, result)
                self.assertEqual(result['error']['affected_refs'], [SECOND])
                self.assertIn('Join standalone punctuation', result['error']['message'])
                self.assertEqual(path.read_bytes(), draft)

        self.save_script_fixture(source, passages=[(narrator, 'One. …'), (narrator, 'Two.')])
        code, result = self.run_script('mark-ready', SECOND)
        self.assertEqual(code, 0, result)
        self.assertEqual(result['data']['status'], 'ready')

    @unittest.skipUnless(importlib.util.find_spec('markdown_it'), 'requires the Markdown parser')
    def test_manuscript_only_bypasses_script_lookup(self):
        self.save_script_fixture(self.prepare_script_fixture())
        with patch('novel_creator.audiobook_scripts.load_script',
                   side_effect=AssertionError('manuscript-only looked up a script')):
            code, result, _ = self.run_cli(FIRST, flags=('--manuscript-only',))
        self.assertEqual(code, 0, result)
        self.assertEqual(result['data']['files'][0]['source'], 'manuscript')
        self.speech.assert_called_once()

    @unittest.skipUnless(importlib.util.find_spec('markdown_it'), 'requires the Markdown parser')
    def test_script_voice_and_direction_precedence(self):
        roles = {
            'narrator': {'name': 'Narrator', 'voice': 'cedar', 'direction': 'Baseline cast.'},
            'guest': {'name': 'Guest', 'voice': 'coral', 'direction': 'Guest delivery.'},
            'neighbor': {'name': 'Neighbor', 'direction': 'Neighbor delivery.'},
        }
        (self.root / FIRST).write_text('One. Two. Three.', encoding='utf-8')
        config = self.root / '.novel'
        config.write_bytes(config.read_bytes() +
                           b'AUDIOBOOK_VOICE=ash\nAUDIOBOOK_DIRECTION=Book delivery.\n')
        passages = [
            ({'role_id': 'narrator', 'attribution': 'confirmed'}, 'One.'),
            ({'role_id': 'guest', 'attribution': 'confirmed', 'cue': 'Guest cue.'}, 'Two.'),
            ({'role_id': 'neighbor', 'attribution': 'confirmed', 'cue': 'Neighbor cue.'}, 'Three.'),
        ]
        for baseline, flags, voice, direction in (
            (roles['narrator'], (), 'cedar', 'Baseline cast.'),
            (roles['narrator'], ('--voice', 'sage', '--direction', 'One-time delivery.'),
             'sage', 'One-time delivery.'),
            ({'name': 'Narrator'}, (), 'ash', 'Book delivery.'),
        ):
            with self.subTest(voice=voice):
                source = self.prepare_script_fixture(roles={**roles, 'narrator': baseline})
                self.save_script_fixture(source, status='ready', passages=passages)
                with patch('novel_creator.audiobook_audio.write_script_mp3',
                           side_effect=lambda key, parts, stream: stream.write(b'Audio')) as render:
                    code, result, _ = self.run_cli(FIRST, flags=flags)
                self.assertEqual(code, 0, result)
                parts = render.call_args.args[1]
                self.assertEqual([(part.text, part.voice, part.direction.splitlines()) for part in parts], [
                    ('One.', voice, [direction]),
                    ('Two.', 'coral', ['Guest delivery.', 'Guest cue.']),
                    ('Three.', voice, [direction, 'Neighbor delivery.', 'Neighbor cue.']),
                ])

    @unittest.skipUnless(importlib.util.find_spec('markdown_it'), 'requires the Markdown parser')
    def test_later_script_passage_failure_keeps_existing_mp3_and_reports_earlier_file(self):
        source = self.prepare_script_fixture(SECOND)
        self.save_script_fixture(source, status='ready', passages=[
            ({'role_id': 'narrator', 'attribution': 'confirmed'}, 'Tvö'),
            ({'role_id': 'narrator', 'attribution': 'confirmed'}, 'Þóra beið.'),
        ])
        previous = self.root / 'audiobook/chapters/chapter-two.mp3'
        previous.parent.mkdir(parents=True)
        previous.write_bytes(b'Last complete MP3')

        def failing_script(key, passages, stream):
            self.assertEqual([part.text for part in passages], ['Tvö', 'Þóra beið.'])
            stream.write(b'Partial MP3 from the first passage')
            raise ToolError(5, 'Could not verify the narration opening.')

        with patch('novel_creator.audiobook_audio.write_script_mp3', side_effect=failing_script):
            code, result, stderr = self.run_cli(FIRST, SECOND)
        self.assertEqual(code, 5, result)
        self.assertEqual(result['data']['failed_chapter'], SECOND)
        self.assertEqual([(item['chapter'], item['source']) for item in result['data']['files']],
                         [(FIRST, 'manuscript')])
        self.assertTrue(Path(result['data']['files'][0]['path']).is_file())
        self.assertEqual(previous.read_bytes(), b'Last complete MP3')
        self.assertEqual({item.name for item in previous.parent.iterdir()}, {
            'chapter-one.mp3', 'chapter-two.mp3',
        })
        self.assertNotIn('Þóra', stderr)

    def test_script_cli_validates_locally_and_marks_only_explicitly(self):
        from novel_creator import audiobook_project

        key = self.root / '.novel'
        key.unlink()
        self.enterContext(patch.dict('sys.modules', {
            'lameenc': None, 'websockets': None,
            'websockets.exceptions': None, 'websockets.sync.client': None,
        }))
        self.enterContext(patch('novel_creator.project_config.read_audiobook_config',
                                side_effect=AssertionError('local script commands opened settings')))
        deps = self.enterContext(patch('novel_creator.audiobook_audio.require_audio_dependencies',
                                       side_effect=AssertionError('local script commands loaded audio libraries')))
        source = self.prepare_script_fixture(SECOND)
        self.assertEqual(source['prepared_text'], 'Tvö\n\nÞóra beið.')
        path = self.save_script_fixture(source, attribution='pending')
        pending = path.read_bytes()
        code, checked = self.run_script('check', SECOND)
        self.assertEqual(code, 0, checked)
        self.assertEqual(checked['data']['status'], 'draft')
        self.assertEqual(checked['data']['pending_passages'], [1])
        code, refused = self.run_script('mark-ready', SECOND)
        self.assertNotEqual(code, 0, refused)
        self.assertEqual(refused['error']['affected_refs'], [SECOND])
        self.assertEqual(path.read_bytes(), pending)
        path.write_bytes(pending.replace(b'"pending"', b'"accepted-fallback"'))

        draft = path.read_bytes()
        concurrent = draft.replace(b'"accepted-fallback"', b'"confirmed", "cue": "Softly."')
        replace = audiobook_project._replace

        def concurrent_edit(*args, **kwargs):
            path.write_bytes(concurrent)
            return replace(*args, **kwargs)

        with patch.object(audiobook_project, '_replace', side_effect=concurrent_edit):
            code, refused = self.run_script('mark-ready', SECOND)
        self.assertNotEqual(code, 0, refused)
        self.assertIn('changed before saving', refused['error']['message'])
        self.assertEqual(path.read_bytes(), concurrent)

        staged = git(self.root, 'ls-files', '--stage')
        code, ready = self.run_script('mark-ready', SECOND)
        self.assertEqual(code, 0, ready)
        self.assertEqual(ready['data']['status'], 'ready')
        self.assertTrue(ready['data']['changed'])
        marked = path.read_bytes()
        self.assertTrue(marked.startswith(b'\xef\xbb\xbf'))
        self.assertEqual(marked.split(b'```\r\n\r\n', 1)[1], concurrent.split(b'```\r\n\r\n', 1)[1])
        code, already_ready = self.run_script('mark-ready', SECOND)
        self.assertEqual(code, 0, already_ready)
        self.assertFalse(already_ready['data']['changed'])
        self.assertEqual(path.read_bytes(), marked)
        self.assertEqual(git(self.root, 'ls-files', '--stage'), staged)
        self.assertFalse((self.root / 'audiobook').exists())
        self.speech.assert_not_called()
        deps.assert_not_called()

    @unittest.skipUnless(importlib.util.find_spec('markdown_it'), 'requires the Markdown parser')
    def test_script_cli_checks_a_sample_in_the_selected_notebook(self):
        workflows = self.root / '.novel-notebook/workflows'
        workflows.mkdir(parents=True)
        for name in ('conversation.md', 'format.md'):
            (workflows / name).touch()
        project = self.root / 'notebook/project.md'
        project.parent.mkdir()
        project.write_text('```json\n{"format":"novel-notebook","version":1,"kind":"project",'
                           '"id":"project","language":"is"}\n```\n', encoding='utf-8')
        index = self.root / 'manuscript/index.md'
        index.write_text('| Auðkenni | Tegund | Titill | Skrá | Kafli | Staða |\n'
                         '| --- | --- | --- | --- | --- | --- |\n'
                         '| `chapter-is` | Kafli | Tvö | [Tvö](chapters/chapter-two.md) | | Drög |\n',
                         encoding='utf-8')
        flags = ('--format', 'novel-notebook')
        source = self.prepare_script_fixture(SECOND, *flags)
        self.assertEqual(source['path'], 'audiobook-scripts/chapters/chapter-is.md')
        sample = self.save_script_fixture(source, excerpt=(5, len(source['prepared_text'])))
        code, checked = self.run_script('check', SECOND, *flags, '--sample')
        self.assertEqual(code, 0, checked)
        self.assertEqual(checked['data']['kind'], 'sample')
        self.assertEqual(checked['data']['status'], 'draft')
        self.assertEqual(sample.relative_to(self.root).as_posix(), checked['data']['path'])
        code, missing = self.run_script('mark-ready', SECOND, *flags)
        self.assertNotEqual(code, 0, missing)
        self.assertIn('missing', missing['error']['message'])
        self.speech.assert_not_called()
