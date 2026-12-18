"""Exercise audiobook setup against disposable books."""
import contextlib
import io
import json
import os
from pathlib import Path
import stat
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from novel_creator import audiobook_project
from novel_creator.audiobook_project import book_root, guard_path, require_local_path, setup
from novel_creator.cli import ToolError, main
from novel_creator.install import initialize as initialize_legacy
from novel_creator.notebook import initialize as initialize_notebook


_START = b'<!-- novel-creator:audiobook:start -->'
_END = b'<!-- novel-creator:audiobook:end -->'
_PREVIOUS = Path(__file__).resolve().parents[1] / 'fixtures/audiobook-0.10.10'
_SKILL = 'skills/novel-audiobook/SKILL.md'


def published_resource(name):
    # Git can check out Markdown fixtures with CRLF on Windows.
    return (_PREVIOUS / name).read_bytes().replace(b'\r\n', b'\n')


def routing(raw):
    start = raw.index(_START)
    end = raw.index(_END, start) + len(_END)
    return raw[start:end]


class AudiobookSetup(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.parent = Path(scratch.name).resolve()
        self.root = self.parent / 'Novel'
        config = self.parent / '.gitconfig'
        config.write_text('[user]\nname = Audiobook Test\nemail = audio@example.invalid\n',
                          encoding='utf-8')
        environment = {key: value for key, value in os.environ.items() if not key.startswith('GIT_')}
        environment.update(GIT_CONFIG_GLOBAL=str(config), GIT_CONFIG_NOSYSTEM='1')
        self.enterContext(patch.dict(os.environ, environment, clear=True))
        self.enterContext(patch.dict(os.environ, HOME=str(self.parent),
                                     USERPROFILE=str(self.parent),
                                     XDG_CONFIG_HOME=str(self.parent / 'config')))

    def git(self, *args):
        return subprocess.check_output(['git', '-C', str(self.root), *args])

    def assert_configured(self, *instructions):
        self.assertEqual(self.git('check-ignore', '--', '.novel', 'audiobook/part/chapter.mp3').splitlines(),
                         [b'.novel', b'audiobook/part/chapter.mp3'])
        for name in instructions:
            raw = (self.root / name).read_bytes()
            self.assertEqual(raw.count(_START), 1)
            self.assertEqual(raw.count(_END), 1)
            self.assertIn(b'novel-creator audiobook generate --novel PATH --chapter RELATIVE.md --json',
                          routing(raw))
            self.assertIn(b'audiobook script source', routing(raw))
            self.assertIn(b'--manuscript-only', routing(raw))

    def test_new_default_notebook_has_local_rules_and_routing(self):
        initialize_notebook(self.root)
        self.assertEqual((self.root / '.novel').read_bytes(), b'DEBUGGING=false\n')
        self.assert_configured('AGENTS.md')
        self.assertIn('audiobook script mark-ready',
                      (self.root / '.agents' / _SKILL).read_text(encoding='utf-8'))
        self.assertEqual(setup(self.root)['changed_paths'], ['.novel'])
        self.assertEqual(setup(self.root)['changed_paths'], [])

    def test_new_plugin_notebook_has_same_routing_in_both_hosts(self):
        initialize_notebook(self.root, host='both', skill_source='plugin')
        self.assertEqual((self.root / '.novel').read_bytes(), b'DEBUGGING=false\n')
        self.assert_configured('AGENTS.md', 'CLAUDE.md')
        self.assertEqual(routing((self.root / 'AGENTS.md').read_bytes()),
                         routing((self.root / 'CLAUDE.md').read_bytes()))

    def test_new_legacy_book_has_local_rules_and_routing(self):
        initialize_legacy(self.root, '{"title":"Legacy"}')
        self.assertEqual((self.root / '.novel').read_bytes(), b'DEBUGGING=false\n')
        self.assert_configured('AGENTS.md')
        self.assertIn('audiobook script mark-ready',
                      (self.root / '.agents' / _SKILL).read_text(encoding='utf-8'))
        self.assertEqual(setup(self.root)['changed_paths'], ['.novel'])
        self.assertEqual(setup(self.root)['changed_paths'], [])

    def test_plugin_and_legacy_retrofits_preserve_custom_bytes_and_staging(self):
        for layout in ('plugin', 'legacy'):
            with self.subTest(layout=layout):
                self.root = self.parent / layout
                if layout == 'plugin':
                    initialize_notebook(self.root, host='both', skill_source='plugin')
                    names = ('AGENTS.md', 'CLAUDE.md')
                else:
                    self.root.mkdir()
                    (self.root / 'AGENTS.md').write_bytes(b'Custom legacy instructions\r\n')
                    initialize_legacy(self.root, '{"title":"Legacy"}')
                    self.assertEqual((self.root / 'AGENTS.md').read_bytes(),
                                     b'Custom legacy instructions\r\n')
                    names = ('AGENTS.md',)
                (self.root / '.novel').unlink()
                expected = {}
                for name in names:
                    path = self.root / name
                    original = path.read_bytes()
                    if _START in original:
                        block = routing(original)
                        original = original.replace(block + b'\n', b'')
                    expected[name] = original + b'\r\nCustom writer rules'
                    path.write_bytes(expected[name])
                    path.chmod(0o640)
                ignore = b'# Custom ignore rules\r\n/.novel\r\n!/.novel'
                (self.root / '.gitignore').write_bytes(ignore)
                story = self.root / 'chapter.md'
                story.write_bytes(b'Original saved story')
                self.git('add', '--', 'chapter.md')
                story.write_bytes(b'Unstaged story edits')
                index = (self.root / '.git/index').read_bytes()
                head = self.git('rev-parse', 'HEAD')
                changed = setup(self.root)
                self.assertEqual(changed['novel_path'], str(self.root))
                self.assertCountEqual(changed['changed_paths'], ('.gitignore', *names, '.novel'))
                self.assert_configured(*names)
                private = (self.root / '.novel').read_bytes()
                self.assertTrue(private.startswith(b'DEBUGGING=false\n'))
                self.assertIn(b'# AUDIOBOOK_VOICE=marin', private)
                for name in names:
                    path = self.root / name
                    self.assertTrue(path.read_bytes().startswith(expected[name]))
                    if os.name != 'nt':
                        self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o640)
                self.assertTrue((self.root / '.gitignore').read_bytes().startswith(ignore))
                self.assertEqual(story.read_bytes(), b'Unstaged story edits')
                self.assertEqual((self.root / '.git/index').read_bytes(), index)
                self.assertEqual(self.git('rev-parse', 'HEAD'), head)
                self.assertEqual(setup(self.root)['changed_paths'], [])

    def test_setup_preserves_the_writers_empty_config_without_seeding_unrelated_settings(self):
        initialize_notebook(self.root)
        config = self.root / '.novel'
        config.write_bytes(b'')
        setup(self.root)
        self.assertNotIn(b'DEBUGGING=', config.read_bytes())
        self.assertIn(b'# AUDIOBOOK_DIRECTION=', config.read_bytes())

    def test_saving_selected_defaults_preserves_private_values_and_comments(self):
        initialize_notebook(self.root)
        config = self.root / '.novel'
        original = (b'\xef\xbb\xbf# Original settings\r\nDEBUGGING=true\r\nOPENAI_API_KEY=sk-example\r\n'
                    b'PRIVATE=do-not-display\r\n AUDIOBOOK_VOICE = marin  # Writer comment\r\n'
                    b'AUDIOBOOK_DIRECTION="Steady." # Preserve this')
        config.write_bytes(original)
        self.assertEqual(setup(self.root)['changed_paths'], ['.novel'])
        before = config.read_bytes()
        self.assertTrue(before.startswith(original))
        self.assertEqual(before.count(b'# AUDIOBOOK_DIRECTION='), 1)
        self.assertEqual(before.count(b'# AUDIOBOOK_VOICE='), 1)
        self.assertNotIn(b'\n', before.replace(b'\r\n', b''))
        self.assertEqual(setup(self.root)['changed_paths'], [])
        self.assertEqual(config.read_bytes(), before)
        def cli(*args):
            with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()) as err:
                code = main(['audiobook', 'configure', '--novel', str(self.root), '--json', *args])
            for secret in ('sk-example', 'do-not-display'):
                self.assertNotIn(secret, out.getvalue() + err.getvalue())
            return code

        self.assertNotEqual(cli('--voice', 'unsupported'), 0)
        self.assertEqual(config.read_bytes(), before)
        self.assertEqual(cli('--direction', 'Pause at "yes" # softly.'), 0)
        updated = before.replace(b'"Steady."', br'"Pause at \"yes\" # softly."')
        self.assertEqual(config.read_bytes(), updated)
        self.assertEqual(cli('--voice', 'cedar'), 0)
        self.assertEqual(config.read_bytes(), updated.replace(b'= marin  #', b'= cedar  #'))
        self.git('add', '-f', '.novel')
        self.assertNotEqual(cli('--voice', 'alloy'), 0)
        self.assertEqual(config.read_bytes(), updated.replace(b'= marin  #', b'= cedar  #'))

    def test_old_notebook_skill_install_and_customized_or_redirected_skill(self):
        for host, source in (('both', 'project'), ('both', 'plugin')):
            root = self.parent / source
            initialize_notebook(root, host=host, skill_source=source)
            skills = [directory + '/skills/novel-audiobook/SKILL.md' for directory in ('.agents', '.claude')]
            if source == 'project':
                for relative in skills:
                    self.assertTrue((root / relative).is_file())
                subprocess.check_call(['git', '-C', str(root), 'rm', '-q', *skills])
                subprocess.check_call(['git', '-C', str(root), 'commit', '-qm', 'Earlier notebook fixture'])
            changed = setup(root)['changed_paths']
            for relative in skills:
                self.assertEqual((root / relative).is_file(), source == 'project')
                self.assertEqual(relative in changed, source == 'project')
            if source == 'project':
                (root / skills[0]).write_text('Customized audiobook skill')
                with self.assertRaisesRegex(ToolError, 'customized'):
                    setup(root)
                self.assertEqual((root / skills[0]).read_text(), 'Customized audiobook skill')
                try:
                    (root / skills[0]).unlink()
                    (root / skills[0]).symlink_to(root / skills[1])
                except OSError:
                    continue
                with self.assertRaises(ToolError):
                    setup(root)

    def test_legacy_preview_recognizes_published_and_appended_routing(self):
        old = published_resource('routing.md')
        new = audiobook_project._routing()
        self.assertNotEqual(old, new)
        default = b'Generated book instructions.\n'
        target = b'New generated book instructions.\n\n' + new
        update = audiobook_project.updated_legacy_instructions
        self.assertEqual(update(default + b'\n' + old, default + b'\n' + old, target), target)
        self.assertEqual(update(default, default + b'\n' + old, target), target)
        self.assertIsNone(update(default, default + b'Writer instructions.\n\n' + old, target))
        self.assertIsNone(update(default + b'\n' + old,
                                 default + b'\n' + old.replace(b'Only an explicit', b'Custom approval'), target))

    def old_audiobook_notebook(self):
        initialize_notebook(self.root, host='both')
        # Preserve writer bytes around the exact published 0.10.10 block.
        previous = routing(published_resource('routing.md'))
        for name in ('AGENTS.md', 'CLAUDE.md'):
            path = self.root / name
            raw = path.read_bytes()
            path.write_bytes((raw.replace(routing(raw), previous)
                              + b'\nWriter\'s adjacent instructions.').replace(b'\n', b'\r\n'))
        current = {}
        for host in ('.agents', '.claude'):
            path = self.root / host / _SKILL
            current[path] = path.read_bytes()
            path.write_bytes(published_resource('novel-audiobook.skill.md').replace(b'\n', b'\r\n'))
        self.git('add', '--', 'AGENTS.md', 'CLAUDE.md', '.agents', '.claude')
        self.git('commit', '-qm', 'Published audiobook resources with writer instructions')
        return current

    def test_published_notebook_audiobook_resources_upgrade_only_owned_content(self):
        skills = self.old_audiobook_notebook()
        original = {name: (self.root / name).read_bytes() for name in ('AGENTS.md', 'CLAUDE.md')}
        writer_files = {
            'audiobook-scripts/sample.md': b'Writer sample',
            'audiobook-scripts/cast.md': b'Writer casting',
            'audiobook-scripts/chapters/chapter.md': b'Writer script',
            'manuscript/chapters/chapter.md': b'Writer manuscript',
            'audiobook/chapters/chapter.mp3': b'Existing MP3',
            '.novel': (b'PRIVATE=kept\n# AUDIOBOOK_VOICE=marin\n'
                       b'# AUDIOBOOK_DIRECTION="A prior setup example."\n'
                       b'AUDIOBOOK_DIRECTION="Keep it steady."\n'),
        }
        for name, raw in writer_files.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
        self.git('add', '--', 'manuscript/chapters/chapter.md')
        (self.root / 'manuscript/chapters/chapter.md').write_bytes(b'Unstaged manuscript')
        writer_files['manuscript/chapters/chapter.md'] = b'Unstaged manuscript'
        index = self.git('ls-files', '--stage', '-z')
        head = self.git('rev-parse', 'HEAD')
        self.assertCountEqual(setup(self.root)['changed_paths'],
                              [*original, *(path.relative_to(self.root).as_posix() for path in skills)])
        self.assertEqual(setup(self.root)['changed_paths'], [])
        self.assertEqual(self.git('ls-files', '--stage', '-z'), index)
        self.assertEqual(self.git('rev-parse', 'HEAD'), head)
        for name, raw in original.items():
            current = (self.root / name).read_bytes()
            self.assertEqual(current, raw.replace(routing(raw), routing(current)))
            self.assertIn(b'audiobook script source', routing(current))
            self.assertNotIn(b'\n', current.replace(b'\r\n', b''))
        for path, raw in skills.items():
            self.assertEqual(path.read_bytes(), raw.replace(b'\r\n', b'\n').replace(b'\n', b'\r\n'))
        for name, raw in writer_files.items():
            self.assertEqual((self.root / name).read_bytes(), raw)
        self.assertEqual(self.git('ls-files', '--others', '--exclude-standard', '--',
                                  'audiobook-scripts/sample.md'),
                         b'audiobook-scripts/sample.md\n')

    def test_published_notebook_custom_and_redirected_resources_report_path_without_writes(self):
        self.old_audiobook_notebook()
        paths = ('AGENTS.md', 'CLAUDE.md', '.agents/' + _SKILL, '.claude/' + _SKILL, '.novel')
        originals = {name: (self.root / name).read_bytes() for name in paths}
        for name in paths[:4]:
            with self.subTest(path=name):
                path = self.root / name
                edited = (originals[name] + b'Writer skill' if name.endswith('SKILL.md')
                          else originals[name].replace(b'Only an explicit', b'Writer override for an explicit'))
                path.write_bytes(edited)
                with self.assertRaises(ToolError) as error:
                    setup(self.root)
                self.assertEqual(error.exception.affected_refs, [name])
                self.assertIn(name, str(error.exception))
                for resource, raw in originals.items():
                    self.assertEqual((self.root / resource).read_bytes(), edited if resource == name else raw)
                path.write_bytes(originals[name])

        path = self.root / '.claude' / _SKILL
        mode = audiobook_project.storage._path_mode
        with patch.object(audiobook_project.storage, '_path_mode',
                          side_effect=lambda candidate: stat.S_IFLNK if candidate == path else mode(candidate)):
            with self.assertRaises(ToolError) as error:
                setup(self.root)
        self.assertEqual(error.exception.affected_refs, [path.relative_to(self.root).as_posix()])
        for name, raw in originals.items():
            self.assertEqual((self.root / name).read_bytes(), raw)

    def test_setup_refuses_changed_skill_after_preflight(self):
        self.old_audiobook_notebook()
        skill = self.root / '.agents' / _SKILL
        original_config = (self.root / '.novel').read_bytes()
        config_change = audiobook_project._config_change

        def edit_skill_after_preflight(*args, **kwargs):
            skill.write_bytes(b'Concurrent writer edits')
            return config_change(*args, **kwargs)

        with patch.object(audiobook_project, '_config_change', side_effect=edit_skill_after_preflight):
            with self.assertRaisesRegex(ToolError, 'changed before replacement') as error:
                setup(self.root)
        self.assertEqual(error.exception.affected_refs, ['.agents/' + _SKILL])
        self.assertEqual(error.exception.data['changed_paths'], ['AGENTS.md', 'CLAUDE.md'])
        self.assertEqual(skill.read_bytes(), b'Concurrent writer edits')
        self.assertEqual((self.root / '.novel').read_bytes(), original_config)

    def test_mixed_notebook_with_deleted_integration_marker_never_defaults_host(self):
        initialize_notebook(self.root, host='both', skill_source='plugin')
        (self.root / '.novel-creator').mkdir()
        marker = '.novel-notebook/integration.json'
        (self.root / marker).unlink()
        config = self.root / '.novel'
        before = config.read_bytes()
        with self.assertRaisesRegex(ToolError, 'missing tracked'):
            setup(self.root, 'novel-notebook')
        self.git('add', '-u', marker)
        with self.assertRaisesRegex(ToolError, 'missing tracked'):
            setup(self.root, 'novel-notebook')
        self.assertEqual(config.read_bytes(), before)
        self.assertFalse((self.root / '.agents/skills/novel-audiobook').exists())

    def test_existing_settings_lock_refuses_without_reading_or_touching_private_values(self):
        from novel_creator.audiobook_project import configure

        initialize_notebook(self.root)
        before = (self.root / '.novel').read_bytes()
        lock = self.root / '.git/novel-audiobook-settings.lock'
        lock.mkdir()
        (lock / 'active-temporary').write_bytes(b'private fixture')
        with self.assertRaisesRegex(ToolError, 'lock recovery'):
            configure(self.root, direction='Slowly.')
        self.assertEqual((self.root / '.novel').read_bytes(), before)
        self.assertEqual((lock / 'active-temporary').read_bytes(), b'private fixture')

    def test_private_config_preflight_and_necessary_partial_change(self):
        from novel_creator.project_config import AUDIOBOOK_CONFIG_LIMIT

        initialize_notebook(self.root)
        config = self.root / '.novel'
        ignore = self.root / '.gitignore'
        instructions = self.root / 'AGENTS.md'
        instructions.write_bytes(b'Writer guidance.\n')
        lock = self.root / '.git/novel-audiobook-settings.lock'
        private = b'sk-fake-private-value'
        # A missing output ignore and missing routing would normally be repaired.
        ignore.write_bytes(b'/.novel\n')
        for raw in (b'X' * (AUDIOBOOK_CONFIG_LIMIT + 1), private + b'\xff'):
            config.write_bytes(raw)
            with self.assertRaises(ToolError) as caught:
                setup(self.root)
            self.assertNotIn(private.decode(), str(caught.exception))
            self.assertEqual(ignore.read_bytes(), b'/.novel\n')
            self.assertEqual(instructions.read_bytes(), b'Writer guidance.\n')
            self.assertEqual(config.read_bytes(), raw)
            self.assertFalse(lock.exists())

        # When an existing private file first needs an ignore rule, that one
        # completed change is reported if the protected read then fails.
        ignore.write_bytes(b'# Custom\n')
        with self.assertRaises(ToolError) as caught:
            setup(self.root)
        self.assertEqual(caught.exception.data['changed_paths'], ['.gitignore'])
        self.assertNotIn(private.decode(), repr(caught.exception.result()))
        self.assertEqual(instructions.read_bytes(), b'Writer guidance.\n')
        self.assertFalse(lock.exists())

        lock.mkdir()
        config.write_bytes(b'# valid\n')
        ignore.write_bytes(b'# Custom\n')
        with self.assertRaisesRegex(ToolError, 'locked'):
            setup(self.root)
        self.assertEqual(ignore.read_bytes(), b'# Custom\n')
        self.assertEqual(instructions.read_bytes(), b'Writer guidance.\n')
        self.assertTrue(lock.is_dir())

    def test_bad_integration_or_conflicting_marker_blocks_all_writes(self):
        initialize_notebook(self.root, host='both', skill_source='plugin')
        ignore = self.root / '.gitignore'
        ignore.write_bytes(b'custom')
        marker = self.root / '.novel-notebook/integration.json'
        valid = marker.read_bytes()
        marker.write_bytes(b'{"version":1,"host":"both","skill_source":"other"}')
        with self.assertRaises(ToolError):
            setup(self.root)
        self.assertEqual(ignore.read_bytes(), b'custom')
        marker.write_bytes(valid)
        (self.root / 'CLAUDE.md').write_bytes(_START + b'\ncustom\n' + _END)
        with self.assertRaises(ToolError):
            setup(self.root)
        self.assertEqual(ignore.read_bytes(), b'custom')

    def test_redirected_root_and_resources_are_rejected(self):
        initialize_notebook(self.root)
        alias = self.parent / 'Alias'
        try:
            alias.symlink_to(self.root, target_is_directory=True)
        except (NotImplementedError, OSError):
            self.skipTest('Disposable environment does not support symlinks')
        with self.assertRaises(ToolError):
            setup(alias)
        path = self.root / 'AGENTS.md'
        moved = self.parent / 'Outside.md'
        path.rename(moved)
        original = moved.read_bytes()
        path.symlink_to(moved)
        with self.assertRaises(ToolError):
            setup(self.root)
        self.assertEqual(moved.read_bytes(), original)
        with self.assertRaises(ToolError):
            guard_path(self.root / 'notebook/project.md/child')

    def test_local_paths_require_ignores_and_are_untracked_in_head_and_index(self):
        initialize_notebook(self.root)
        require_local_path(self.root, '.novel')
        require_local_path(self.root, 'audiobook/chapter.mp3')
        with self.assertRaises(ToolError):
            require_local_path(self.root, 'chapter.mp3')
        key = self.root / '.novel'
        key.write_bytes(b'placeholder')
        self.git('add', '-f', '--', '.novel')
        with self.assertRaises(ToolError):
            require_local_path(self.root, '.novel')
        self.git('commit', '-m', 'Track test placeholder')
        self.git('rm', '--cached', '--', '.novel')
        with self.assertRaises(ToolError):
            require_local_path(self.root, '.novel')

    def test_setup_rejects_staged_or_committed_key_before_writes(self):
        initialize_notebook(self.root)
        ignore = self.root / '.gitignore'
        ignore.write_bytes(b'# Custom rules\n')
        instructions = self.root / 'AGENTS.md'
        original = instructions.read_bytes()
        instructions.write_bytes(original.replace(routing(original) + b'\n', b''))
        originals = [path.read_bytes() for path in (ignore, instructions)]
        (self.root / '.novel').write_bytes(b'placeholder')
        self.git('add', '-f', '--', '.novel')
        with self.assertRaises(ToolError):
            setup(self.root)
        self.assertEqual(originals, [path.read_bytes() for path in (ignore, instructions)])
        self.git('commit', '-m', 'Track placeholder')
        self.git('rm', '--cached', '--', '.novel')
        with self.assertRaises(ToolError):
            setup(self.root)
        self.assertEqual(originals, [path.read_bytes() for path in (ignore, instructions)])

    def test_key_hardlink_alias_is_rejected_before_git_or_metadata_reads(self):
        initialize_notebook(self.root)
        project = self.root / 'notebook/project.md'
        (self.root / '.novel').unlink()
        try:
            os.link(project, self.root / '.novel')
        except (NotImplementedError, OSError):
            self.skipTest('Disposable environment does not support hard links')
        with (patch('subprocess.run', side_effect=AssertionError('Git was called')),
              patch.object(Path, 'open', side_effect=AssertionError('A file was read')),
              self.assertRaisesRegex(ToolError, 'unlinked')):
            setup(self.root)

    def test_setup_checks_the_effective_output_ignore_before_returning_ready(self):
        initialize_notebook(self.root)
        from novel_creator import audiobook_project
        with patch.object(audiobook_project, '_AUDIOBOOK_IGNORE', b''):
            (self.root / '.gitignore').write_bytes(b'/.novel\n')
            with self.assertRaisesRegex(ToolError, 'must be Git-ignored'):
                setup(self.root)

    def test_mixed_formats_are_rejected(self):
        initialize_notebook(self.root)
        (self.root / '.novel-creator').mkdir()
        with self.assertRaises(ToolError):
            setup(self.root)

    def test_explicit_mixed_notebook_setup_and_generation(self):
        initialize_notebook(self.root)
        archive = self.root / '.novel-creator/old-notes'
        archive.parent.mkdir()
        archive.write_bytes(b'Retained legacy history')
        chapter = 'manuscript/chapters/crossing.md'
        (self.root / chapter).parent.mkdir(parents=True, exist_ok=True)
        (self.root / chapter).write_text('# Crossing\n\nA boat arrived.')
        (self.root / '.novel').write_bytes(b'OPENAI_API_KEY=sk-synthetic\n')
        def cli(action, *extra):
            with contextlib.redirect_stdout(io.StringIO()) as output, contextlib.redirect_stderr(io.StringIO()):
                code = main(['audiobook', action, '--novel', str(self.root), '--json', *extra])
            return code, json.loads(output.getvalue())

        selected = ('--format', 'novel-notebook')
        self.assertEqual(cli('setup')[0], 3)
        self.assertEqual(cli('setup', *selected)[0], 0)
        def synthesize(key, text, stream, **kwargs):
            stream.write(b'offline audio')
        with (patch('novel_creator.audiobook_audio.require_audio_dependencies'),
              patch('novel_creator.audiobook_audio.prepare_text', return_value='A boat arrived.'),
              patch('novel_creator.audiobook_audio.write_mp3', side_effect=synthesize) as speech):
            code, result = cli('generate', *selected, '--chapter', chapter)
            self.assertEqual(code, 0, result)
            mp3 = Path(result['data']['files'][0]['path'])
            self.assertEqual(mp3.read_bytes(), b'offline audio')
            self.git('add', '-f', mp3.relative_to(self.root))
            self.assertEqual(cli('generate', *selected, '--chapter', chapter)[0], 3)
            self.git('add', '-f', '.novel')
            self.assertEqual(cli('setup', *selected)[0], 3)
            speech.assert_called_once()
        (self.root / 'notebook/project.md').write_text('# Invalid metadata')
        self.assertEqual(cli('setup', *selected)[0], 3)
        self.assertEqual(archive.read_bytes(), b'Retained legacy history')

    def test_notebook_audition_reads_only_the_excerpt_without_a_script(self):
        initialize_notebook(self.root)
        chapter = 'manuscript/chapters/crossing.md'
        (self.root / chapter).parent.mkdir(parents=True, exist_ok=True)
        (self.root / chapter).write_text('# Crossing\n\nA boat arrived.\n\nIt left again.', encoding='utf-8')
        key = b'OPENAI_API_KEY=sk-synthetic\nAUDIOBOOK_VOICE=sage\n'
        (self.root / '.novel').write_bytes(key)

        def synthesize(api_key, text, stream, **kwargs):
            stream.write(b'offline audio')

        command = ['audiobook', 'audition', '--novel', str(self.root), '--format', 'novel-notebook',
                   '--chapter', chapter, '--start-line', '3', '--end-line', '3', '--json']
        with (patch('novel_creator.audiobook_audio.require_audio_dependencies'),
              patch('novel_creator.audiobook_audio.write_mp3', side_effect=synthesize) as speech,
              contextlib.redirect_stdout(io.StringIO()) as output, contextlib.redirect_stderr(io.StringIO())):
            code = main(command)
        self.assertEqual(code, 0, output.getvalue())
        speech.assert_called_once()
        self.assertEqual(speech.call_args.args[:2], ('sk-synthetic', 'A boat arrived.'))
        self.assertEqual(speech.call_args.kwargs['voice'], 'sage')
        result, = json.loads(output.getvalue())['data']['files']
        self.assertEqual(Path(result['path']).read_bytes(), b'offline audio')
        self.assertEqual((self.root / '.novel').read_bytes(), key)

    def test_generation_rejects_unverified_opening_without_replacing_mp3(self):
        from tests.unit.test_audiobook_audio import RealtimeConnection, extras_available
        if not extras_available:
            self.skipTest("Install novel-creator[audiobook] for provider tests")
        initialize_notebook(self.root)
        chapter = 'manuscript/chapters/crossing.md'
        (self.root / chapter).parent.mkdir(parents=True, exist_ok=True)
        (self.root / chapter).write_text('# Crossing\n\nA boat arrived.', encoding='utf-8')
        (self.root / '.novel').write_bytes(b'OPENAI_API_KEY=sk-synthetic\n')
        destination = self.root / 'audiobook/chapters/crossing.mp3'
        destination.parent.mkdir(parents=True)
        destination.write_bytes(b'existing MP3')
        command = ['audiobook', 'generate', '--novel', str(self.root), '--json', '--chapter', chapter]
        bad = 'Of course, here is your chapter. Crossing. A boat arrived.'
        connection = RealtimeConnection(transcripts=[bad, bad])
        with (patch('websockets.sync.client.connect', return_value=connection),
              contextlib.redirect_stdout(io.StringIO()) as output,
              contextlib.redirect_stderr(io.StringIO())):
            code = main(command)
        result = json.loads(output.getvalue())
        self.assertEqual(code, 5, result)
        self.assertIn('Could not verify the narration opening', output.getvalue())
        self.assertNotIn(bad, output.getvalue())
        self.assertEqual(result['data']['failed_chapter'], chapter)
        self.assertEqual(result['data']['files'], [])
        self.assertEqual(destination.read_bytes(), b'existing MP3')
        self.assertEqual(list(destination.parent.iterdir()), [destination])
        connection = RealtimeConnection(transcripts=[bad, 'Crossing. A boat arrived.'])
        with (patch('websockets.sync.client.connect', return_value=connection),
              contextlib.redirect_stdout(io.StringIO()) as output,
              contextlib.redirect_stderr(io.StringIO())):
            code = main(command)
        self.assertEqual(code, 0, output.getvalue())
        self.assertTrue(destination.read_bytes().startswith(b'\xff'))
        self.assertEqual(len(connection.requests), 3)
        self.assertEqual(list(destination.parent.iterdir()), [destination])

    def test_empty_path_does_not_select_current_book(self):
        initialize_notebook(self.root)
        with patch('os.getcwd', return_value=str(self.root)), self.assertRaises(ToolError):
            book_root('')

    def test_atomic_replace_failure_leaves_completed_files_and_retries(self):
        initialize_notebook(self.root)
        ignored = self.root / '.gitignore'
        ignored.write_bytes(b'# Existing rules\n')
        instructions = self.root / 'AGENTS.md'
        initial = instructions.read_bytes()
        original = initial.replace(routing(initial) + b'\n', b'')
        instructions.write_bytes(original)
        replace = os.replace

        def fail_instructions(source, destination):
            if destination == instructions:
                raise PermissionError('Injected replace failure')
            replace(source, destination)

        with patch('novel_creator.audiobook_project.os.replace', side_effect=fail_instructions):
            with self.assertRaises(ToolError):
                setup(self.root)
        self.assertTrue(ignored.read_bytes().endswith(b'/.novel\n/audiobook/\n'))
        self.assertEqual(instructions.read_bytes(), original)
        self.assertFalse(list(self.root.glob('.novel-audiobook-setup-*')))
        self.assertEqual(setup(self.root)['changed_paths'], ['AGENTS.md', '.novel'])
        self.assert_configured('AGENTS.md')
