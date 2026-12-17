"""Claude rendering helpers reproduce what notebook.initialize writes."""
from importlib.resources import files
import unittest

from novel_creator import notebook
from tests.integration import test_notebook_init


class ClaudeRenderHelpers(unittest.TestCase):
    setUp = test_notebook_init.NotebookInitialization.setUp

    def test_claude_instructions_from_codex_rendering_matches_init(self):
        codex = files('novel_creator.codex').joinpath('notebook')
        for source in ('project', 'plugin'):
            with self.subTest(source=source):
                rendered = notebook._instructions(codex, 'codex', source).decode('utf-8')
                self.assertEqual(notebook._claude_instructions(rendered, source),
                                 notebook._instructions(codex, 'claude', source))

    def test_claude_agent_matches_init(self):
        notebook.initialize(self.target, title='Bréf Þóru', host='claude')
        codex = files('novel_creator.codex').joinpath('notebook')
        for agent in notebook._AGENTS:
            with self.subTest(agent=agent):
                raw = codex.joinpath('agents', agent + '.toml').read_bytes()
                relative, markdown = notebook._claude_agent(raw, agent, 'project')
                name = agent.replace('_', '-')
                self.assertEqual(relative, f'.claude/agents/{name}.md')
                self.assertEqual(markdown, (self.target / relative).read_bytes())


if __name__ == '__main__':
    unittest.main()
