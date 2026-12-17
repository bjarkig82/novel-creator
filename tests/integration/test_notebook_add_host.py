"""Adding Claude Code to an existing Codex notebook derives from the book's own files."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import unittest

from novel_creator.cli import ToolError
from novel_creator.notebook import initialize
from novel_creator import notebook_host
from novel_creator.notebook_host import add_host
from tests.integration import test_notebook_init

NAME = 'Bréf Þóru'
MARKER = '.novel-notebook/integration.json'


def files_of(root, *, with_git=False):
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob('*')
            if p.is_file() and (with_git or p.relative_to(root).parts[0] != '.git')}


class NotebookAddHost(unittest.TestCase):
    setUp = test_notebook_init.NotebookInitialization.setUp

    def book(self, folder, **kwargs):
        parent = self.parent / folder
        parent.mkdir()
        initialize(parent / NAME, **kwargs)
        return parent / NAME

    def commit(self, root, message='Writer edit'):
        subprocess.run(['git', '-C', str(root), 'add', '-A'], check=True, capture_output=True)
        subprocess.run(['git', '-C', str(root), 'commit', '-m', message], check=True, capture_output=True)

    def test_preview_equals_native_both_layout(self):
        for language in ('en', 'is'):
            for source in ('project', 'plugin'):
                with self.subTest(language=language, source=source):
                    book = self.book(f'codex-{language}-{source}', language=language,
                                     host='codex', skill_source=source)
                    native = files_of(self.book(f'both-{language}-{source}', language=language,
                                                host='both', skill_source=source))
                    current = files_of(book)
                    before = files_of(book, with_git=True)
                    self.assertLessEqual(set(current), set(native))
                    expected = {path: 'add' if path not in current else 'replace'
                                for path, raw in native.items() if current.get(path) != raw}
                    self.assertEqual(expected[MARKER], 'add' if source == 'project' else 'replace')
                    result = add_host(book)
                    data = result['data']
                    self.assertTrue(result['ok'])
                    changes = data['changes']
                    self.assertEqual({c['path']: c['action'] for c in changes}, expected)
                    self.assertEqual(changes[-1]['path'], MARKER)
                    paths = [c['path'] for c in changes[:-1]]
                    self.assertEqual(paths, sorted(paths))
                    for change in changes:
                        if change['path'].startswith('.novel-notebook/workflows/'):
                            self.assertEqual(change['action'], 'replace')
                        elif change['path'] != MARKER:
                            self.assertEqual(change['action'], 'add')
                    plan = notebook_host._plan(book)
                    self.assertEqual({path: plan.desired[path] for path in expected},
                                     {path: native[path] for path in expected})
                    head = subprocess.check_output(['git', '-C', str(book), 'rev-parse', 'HEAD']).decode().strip()
                    self.assertEqual((data['ready'], data['applied'], data['already_current']), (False, False, False))
                    self.assertEqual((data['format'], data['host'], data['skill_source']),
                                     ('novel-notebook', 'both', source))
                    self.assertEqual((data['novel_path'], data['reviewed_head']), (str(book), head))
                    self.assertRegex(data['preview_id'], r'^[0-9a-f]{64}$')
                    self.assertEqual(add_host(book)['data']['preview_id'], data['preview_id'])
                    self.assertEqual(files_of(book, with_git=True), before)

    def test_custom_edits_carry_over_and_codex_files_unchanged(self):
        for source in ('project', 'plugin'):
            with self.subTest(source=source):
                book = self.book(f'custom-{source}', host='codex', skill_source=source)
                with (book / 'AGENTS.md').open('a', encoding='utf-8') as stream:
                    stream.write("\nCustom: keep Þóra's voice.\n")
                if source == 'project':
                    with (book / '.agents/skills/novel-scene/SKILL.md').open('a', encoding='utf-8') as stream:
                        stream.write('\nCustom scene rule for `$novel-review`.\n')
                self.commit(book)
                plan = notebook_host._plan(book)
                self.assertIn("Custom: keep Þóra's voice.", plan.desired['CLAUDE.md'].decode('utf-8'))
                if source == 'project':
                    self.assertIn('Custom scene rule for `/novel-review`.',
                                  plan.desired['.claude/skills/novel-scene/SKILL.md'].decode('utf-8'))
                for change in add_host(book)['data']['changes']:
                    self.assertFalse(change['path'] == 'AGENTS.md'
                                     or change['path'].startswith(('.agents/', '.codex/')), change)

    def test_mirrors_only_present_resources(self):
        book = self.book('old', host='codex')
        shutil.rmtree(book / '.codex/agents')
        shutil.rmtree(book / '.agents/skills/novel-retro')
        self.commit(book)
        paths = [c['path'] for c in add_host(book)['data']['changes']]
        self.assertFalse([p for p in paths if p.startswith('.claude/agents/')])
        self.assertFalse([p for p in paths if p.startswith('.claude/skills/novel-retro/')])
        self.assertIn('.claude/skills/novel-outline/SKILL.md', paths)
        self.assertIn('CLAUDE.md', paths)

    def test_existing_claude_files(self):
        book = self.book('existing', host='codex')
        desired = notebook_host._plan(book).desired
        for relative in ('CLAUDE.md', '.claude/agents/novel-orchestrator.md',
                         '.claude/skills/novel-scene/SKILL.md'):
            with self.subTest(relative=relative):
                path = book / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(b'My own notes\n')
                before = files_of(book, with_git=True)
                with self.assertRaises(ToolError) as caught:
                    add_host(book)
                self.assertEqual(caught.exception.code, 3)
                self.assertIn(relative, str(caught.exception))
                self.assertEqual(files_of(book, with_git=True), before)
                path.write_bytes(desired[relative].replace(b'\n', b'\r\n'))
                self.assertNotIn(relative, [c['path'] for c in add_host(book)['data']['changes']])
                path.unlink()
        (book / '.claude/settings.json').write_text('{"permissions": {}}\n', encoding='utf-8')
        paths = [c['path'] for c in add_host(book)['data']['changes']]
        self.assertNotIn('.claude/settings.json', paths)
        self.assertIn('CLAUDE.md', paths)

    def assertRefused(self, root, code, target=None, **kwargs):
        before = files_of(root, with_git=True)
        with self.assertRaises(ToolError) as caught:
            add_host(root if target is None else target, **kwargs)
        self.assertEqual(caught.exception.code, code, str(caught.exception))
        self.assertEqual(files_of(root, with_git=True), before)
        return caught.exception

    def test_refusals_write_nothing(self):
        error = self.assertRefused(self.book('claude', host='claude'), 3)
        self.assertIn('Claude-only notebook cannot add Codex', str(error))
        self.assertIn('restore an invalid marker from Git history', str(error))
        book = self.book('codex', host='codex')
        self.assertRefused(book, 2, host='codex')
        self.assertRefused(book, 2, preview_id='0' * 64)
        self.assertRefused(book, 2, apply=True, preview_id='0' * 64)
        self.assertRefused(book, 3, target=book / 'notebook')
        for marker in ('not json', '{"version": 1, "host": "codex", "skill_source": "project"}\n',
                       '{"version": 2, "host": "codex", "skill_source": "plugin"}\n',
                       '{"version": true, "host": "codex", "skill_source": "plugin"}\n',
                       '{"version": 1.0, "host": "codex", "skill_source": "plugin"}\n',
                       '{"version": true, "host": "both", "skill_source": "project"}\n',
                       '{"version": 1.0, "host": "both", "skill_source": "plugin"}\n',
                       '{"version": 1, "host": "codex", "skill_source": "plugin", "extra": 1}\n',
                       '[' * 100000):
            with self.subTest(marker=marker[:80]):
                (book / MARKER).write_text(marker, encoding='utf-8')
                self.assertRefused(book, 3)
        (book / MARKER).unlink()
        (book / '.novel-creator').mkdir()
        self.assertRefused(book, 3)
        (book / '.novel-creator').rmdir()
        agent = book / '.codex/agents/novel_reviewer.toml'
        original = agent.read_bytes()
        for broken in (b'description = "unterminated\n', b'description = "Reviewer"\n',
                       b'developer_instructions = "Review."\n'):
            with self.subTest(agent=broken):
                agent.write_bytes(broken)
                error = self.assertRefused(book, 3)
                self.assertIn('.codex/agents/novel_reviewer.toml', str(error))
        agent.write_bytes(original)
        os.link(book / 'AGENTS.md', self.parent / 'linked-instructions.md')
        self.assertRefused(book, 3)
        (self.parent / 'linked-instructions.md').unlink()
        add_host(book)

        plugin = self.book('plugin', host='codex', skill_source='plugin')
        workflow = plugin / '.novel-notebook/workflows/help.md'
        text = workflow.read_text(encoding='utf-8')
        self.assertIn('`$novel-creator:novel-clarify`', text)
        workflow.write_text(text.replace('`$novel-creator:novel-clarify`', '`$novel-clarify`', 1), encoding='utf-8')
        error = self.assertRefused(plugin, 3)
        self.assertIn('.novel-notebook/workflows/help.md', str(error))

    def test_missing_linked_codex_skill_is_named(self):
        book = self.book('no-outline', host='codex')
        shutil.rmtree(book / '.agents/skills/novel-outline')
        self.commit(book)
        error = self.assertRefused(book, 3)
        self.assertIn('.agents/skills/novel-outline is missing', str(error))
        self.assertIn('Restore it before adding Claude Code', str(error))

    def test_pending_focused_update_is_refused(self):
        book = self.book('pending-update', host='codex')
        (book / '.agents/skills/novel-clarify/SKILL.md').unlink()
        self.commit(book)
        error = self.assertRefused(book, 3)
        self.assertIn('notebook update', str(error))
        self.assertIn('--path', str(error))

    def test_customized_instructions_append_does_not_block(self):
        book = self.book('custom-section', host='codex')
        section = '\n## Writer directions\nKeep Þóra\'s voice in both hosts.\n'
        with (book / 'AGENTS.md').open('a', encoding='utf-8') as stream:
            stream.write(section)
        self.commit(book)
        # The focused updater only proposes its AGENTS.md routing append here.
        from novel_creator.notebook import update
        self.assertEqual(update(book)['data']['changes'], [{'path': 'AGENTS.md', 'action': 'append'}])
        agents = (book / 'AGENTS.md').read_bytes()
        review = add_host(book)['data']
        self.assertFalse(review['already_current'])
        applied = add_host(book, apply=True, preview_id=review['preview_id'],
                           expected_head=review['reviewed_head'])['data']
        self.assertTrue(applied['applied'])
        self.assertIn(section.strip(), (book / 'CLAUDE.md').read_text(encoding='utf-8'))
        self.assertEqual((book / 'AGENTS.md').read_bytes(), agents)
        self.assertEqual(json.loads((book / MARKER).read_text(encoding='utf-8'))['host'], 'both')

    def test_partly_both_rendered_workflow_is_refused(self):
        for relative, single, both in (
                ('.novel-notebook/workflows/help.md', '`$novel-clarify`',
                 '`$novel-clarify` (Codex) or `/novel-clarify` (Claude Code)'),
                ('.novel-notebook/workflows/agents.md', '`novel_scene_writer`',
                 '`novel_scene_writer` (Codex) / `novel-scene-writer` (Claude Code)')):
            with self.subTest(relative=relative):
                book = self.book('mixed-' + Path(relative).stem, host='codex')
                path = book / relative
                text = path.read_text(encoding='utf-8')
                self.assertGreater(text.count(single), 1)
                path.write_text(text.replace(single, both, 1), encoding='utf-8')
                error = self.assertRefused(book, 3)
                self.assertIn('Unrecognized customized host rendering: ' + relative, str(error))
                self.assertIn('restore it from Git or reconcile it manually, then preview again', str(error))

    def test_both_marker_is_already_current(self):
        for source in ('project', 'plugin'):
            with self.subTest(source=source):
                book = self.book(f'both-{source}', host='both', skill_source=source)
                before = files_of(book, with_git=True)
                data = add_host(book)['data']
                self.assertEqual((data['already_current'], data['changes']), (True, []))
                self.assertEqual((data['host'], data['skill_source']), ('both', source))
                self.assertEqual(files_of(book, with_git=True), before)

    def test_crlf_checkout_converts(self):
        for source in ('project', 'plugin'):
            with self.subTest(source=source):
                book = self.book(f'crlf-{source}', host='codex', skill_source=source)
                native = files_of(self.book(f'crlf-native-{source}', host='both', skill_source=source))
                for relative in ('AGENTS.md', '.novel-notebook/workflows/help.md'):
                    path = book / relative
                    path.write_bytes(path.read_bytes().replace(b'\n', b'\r\n'))
                data = add_host(book)['data']
                self.assertIn({'path': '.novel-notebook/workflows/help.md', 'action': 'replace'}, data['changes'])
                plan = notebook_host._plan(book)
                for relative in ('CLAUDE.md', '.novel-notebook/workflows/help.md'):
                    self.assertEqual(plan.desired[relative], native[relative])

    def test_partially_converted_workflows_count_as_done(self):
        for source in ('project', 'plugin'):
            with self.subTest(source=source):
                book = self.book(f'resume-{source}', host='codex', skill_source=source)
                native = self.book(f'resume-native-{source}', host='both', skill_source=source)
                relative = '.novel-notebook/workflows/help.md'
                (book / relative).write_bytes((native / relative).read_bytes())
                paths = [c['path'] for c in add_host(book)['data']['changes']]
                self.assertNotIn(relative, paths)
                self.assertIn('.novel-notebook/workflows/agents.md', paths)


if __name__ == '__main__':
    unittest.main()
