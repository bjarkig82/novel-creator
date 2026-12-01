"""Host layouts remain independent notebooks with resolvable project resources."""
import json
from pathlib import Path
import re
import subprocess
import tomllib
import unittest

from novel_creator.cli import ToolError
from novel_creator.notebook import initialize, update
from tests.integration import test_notebook_init
from tests.notebook_resource_checks import SKILL_NAMES


class NotebookHosts(unittest.TestCase):
    setUp = test_notebook_init.NotebookInitialization.setUp

    def test_host_and_delivery_matrix_preserves_language_history_and_links(self):
        for language in ('en', 'is'):
            for host in ('codex', 'claude', 'both'):
                for source in ('project', 'plugin'):
                    with self.subTest(language=language, host=host, source=source):
                        target = self.parent / f'Bréf Þóru {language} {host} {source}'
                        result = initialize(target, language=language, host=host, skill_source=source)
                        self.assertEqual((result['data']['host'], result['data']['skill_source']), (host, source))
                        self.assertEqual((target / 'AGENTS.md').exists(), host in ('codex', 'both'))
                        self.assertEqual((target / 'CLAUDE.md').exists(), host in ('claude', 'both'))
                        self.assertEqual(len(list((target / '.codex/agents').glob('*.toml'))),
                                         6 if host in ('codex', 'both') else 0)
                        agents = list((target / '.claude/agents').glob('*.md'))
                        self.assertEqual(len(agents), 6 if host in ('claude', 'both') else 0)
                        for agent in agents:
                            self.assertIn(f'name: {agent.stem}\n', agent.read_text(encoding='utf-8'))
                            self.assertIn('disclose unavailable capabilities', agent.read_text(encoding='utf-8'))
                            self.assertIn('You are ' + agent.stem, agent.read_text(encoding='utf-8'))
                        for directory, selected in (('.agents', host in ('codex', 'both')),
                                                    ('.claude', host in ('claude', 'both'))):
                            skills = list((target / directory / 'skills').glob('*/SKILL.md'))
                            expected = set(SKILL_NAMES) if source == 'project' and selected else set()
                            self.assertEqual({skill.parent.name for skill in skills}, expected)
                        for path in target.rglob('*'):
                            if path.is_file() and path.suffix in ('.md', '.toml'):
                                for link in re.findall(r'\]\(([^)#]+)(?:#[^)]*)?\)', path.read_text(encoding='utf-8')):
                                    if not re.match(r'[a-z]+:', link):
                                        self.assertTrue((path.parent / link).is_file(), (path, link))
                        roles = (target / '.novel-notebook/workflows/agents.md').read_text(encoding='utf-8')
                        if host in ('claude', 'both'):
                            self.assertIn('`novel-scene-writer`', roles)
                        help_text = (target / '.novel-notebook/workflows/help.md').read_text(encoding='utf-8')
                        self.assertIn('Help is strictly read-only', help_text)
                        if host in ('claude', 'both'):
                            expected = '/novel-creator:novel-clarify' if source == 'plugin' else '/novel-clarify'
                            self.assertIn(expected, help_text)
                        if source == 'plugin':
                            self.assertNotIn('`.agents/skills/`', help_text)
                            self.assertIn('actually enabled `novel-creator` plugin skills', help_text)
                        if host == 'both' and source == 'plugin':
                            self.assertIn('$novel-creator:novel-clarify', help_text)
                        development = (target / '.novel-notebook/workflows/character-development.md').read_text(encoding='utf-8')
                        section = '#explicit-delegation-for-existing-profiles'
                        self.assertIn(section, roles)
                        self.assertIn(section, help_text)
                        self.assertIn('## Explicit delegation for existing profiles', development)
                        self.assertIn('State: proposed', development)
                        self.assertIn('Without explicit delegation, make no notebook file writes', development)
                        self.assertIn('2–3 connected additions', development)
                        self.assertIn('novel-character-develop', help_text)
                        for active in (('codex', 'claude') if host == 'both' else (host,)):
                            invocation = ('$' if active == 'codex' else '/')
                            invocation += ('novel-creator:' if source == 'plugin' else '') + 'novel-character-develop'
                            self.assertIn(invocation, development)
                            instructions = target / ('AGENTS.md' if active == 'codex' else 'CLAUDE.md')
                            root_guidance = instructions.read_text(encoding='utf-8')
                            self.assertIn(invocation, root_guidance)
                            self.assertIn(section, root_guidance)
                            self.assertIn('until the writer clearly approves', root_guidance)
                            if source == 'project':
                                skill = target / ('.agents' if active == 'codex' else '.claude') / 'skills/novel-character-develop/SKILL.md'
                                skill_text = skill.read_text(encoding='utf-8')
                                self.assertIn(invocation, skill_text)
                                self.assertIn('narrow explicit delegation option', skill_text)
                        project = (target / 'notebook/project.md').read_text(encoding='utf-8')
                        self.assertEqual(json.loads(project.split('```json\n')[1].split('```')[0])['language'], language)
                        self.assertEqual(subprocess.check_output(['git', '-C', str(target), 'status', '--porcelain']), b'')

    def test_brainstormer_routes_through_available_entries_or_selected_workflows(self):
        plugin_skills = Path(__file__).resolve().parents[2] / 'plugins/novel-creator/skills'
        for host in ('codex', 'claude', 'both'):
            for source in ('project', 'plugin'):
                with self.subTest(host=host, source=source):
                    target = self.parent / f'brainstormer-{host}-{source}'
                    initialize(target, host=host, skill_source=source)
                    active_hosts = ('codex', 'claude') if host == 'both' else (host,)
                    for active in active_hosts:
                        if active == 'codex':
                            agent = target / '.codex/agents/novel_brainstormer.toml'
                            text = tomllib.loads(agent.read_text(encoding='utf-8'))['developer_instructions']
                        else:
                            agent = target / '.claude/agents/novel-brainstormer.md'
                            text = agent.read_text(encoding='utf-8')
                        directory = plugin_skills if source == 'plugin' else (
                            target / ('.agents' if active == 'codex' else '.claude') / 'skills')
                        available = {('novel-creator:' if source == 'plugin' else '') + path.parent.name
                                     for path in directory.glob('*/SKILL.md')}
                        # Named entries, when present, must use actual host inventory.
                        # Descriptive routing through a pinned workflow is also valid.
                        for symbol, entry in re.findall(r'([$\/])((?:novel-creator:)?novel-[a-z-]+)', text):
                            self.assertEqual(symbol, '$' if active == 'codex' else '/', (agent, entry))
                            self.assertIn(entry, available, (agent, entry))
                        links = [(agent.parent / link).resolve() for link in
                                 re.findall(r'\]\(([^)#]+)(?:#[^)]*)?\)', text)]
                        workflow = target / '.novel-notebook/workflows/character-development.md'
                        self.assertIn(workflow.resolve(), links)
                        for destination in links:
                            self.assertTrue(destination.is_relative_to(target.resolve()))
                            self.assertTrue(destination.is_file())
                        self.assertIn('narrow express delegation for proposed additions', text)
                        self.assertIn('profile enrichment/gap filling', text)

    def test_update_refuses_nondefault_integrations_without_changes(self):
        for host, source in (('both', 'plugin'), ('claude', 'project'), ('codex', 'plugin')):
            with self.subTest(host=host, source=source):
                target = self.parent / f'{host}-{source}'
                initialize(target, host=host, skill_source=source)
                # Unknown or damaged marker content is still protected.
                (target / '.novel-notebook/integration.json').write_text('{unexpected')
                before = {p.relative_to(target): p.read_bytes() for p in target.rglob('*') if p.is_file()}
                with self.assertRaisesRegex(ToolError, 'does not support host/plugin'):
                    update(target)
                after = {p.relative_to(target): p.read_bytes() for p in target.rglob('*') if p.is_file()}
                self.assertEqual(before, after)

    def test_invalid_host_options_do_not_claim_destination(self):
        for kwargs in ({'host': 'other'}, {'skill_source': 'other'}):
            with self.subTest(kwargs=kwargs):
                with self.assertRaises(ToolError):
                    initialize(self.target, **kwargs)
                self.assertFalse(self.target.exists())
