import json
from pathlib import Path
import tempfile
import unittest

from novel_creator import storage, validation
from novel_creator.cli import ToolError
from novel_creator.install import initialize
from tests.helpers import git


class SimpleInitialization(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve() / 'Bréf'
        self.root.mkdir()
        git(self.root, 'init', '-b', 'main')
        git(self.root, 'config', 'user.name', 'Disposable Init')
        git(self.root, 'config', 'user.email', 'init@example.invalid')
        self.request = dict(request_type='cli_init_v1', name='Bréf',
                            resolved_destination=str(self.root), title_argument=None, language_argument=None)

    def test_request_is_saved_without_creative_invention(self):
        result = initialize(self.root, '{"title":"Bréf"}', request=self.request)
        self.assertTrue(result['data']['ready'])
        self.assertTrue(Path(result['data']['getting_started_path']).is_file())
        history = storage.read_history(self.root)
        self.assertEqual(history[0]['input_artifacts'][1]['parsed_value'], self.request)
        project = validation.validate_exchange(history[0], [])[result['novel_id']]
        self.assertEqual(project['title']['original_text'], 'Bréf')
        self.assertEqual(project['manuscript_language'], 'en')
        self.assertEqual(project['original_concept']['state'], 'unknown')
        self.assertFalse(history[0]['messages'])
        before = git(self.root, 'rev-parse', 'HEAD')
        again = initialize(self.root, '{}', request=self.request)
        self.assertTrue(again['data']['already_initialized'])
        self.assertEqual(git(self.root, 'rev-parse', 'HEAD'), before)
        manifest = json.loads((self.root / '.novel-creator/manifest.json').read_text())
        from novel_creator import __version__
        self.assertEqual(manifest['bundle_version'], __version__)

    def test_creates_an_ignored_config_outside_setup_state_and_commit(self):
        initialize(self.root, '{}', request=self.request)
        self.assertEqual((self.root / '.novel').read_bytes(), b'DEBUGGING=false\n')
        self.assertEqual(git(self.root, 'check-ignore', '--', '.novel'), '.novel')
        self.assertEqual(git(self.root, 'ls-files', '--', '.novel'), '')
        self.assertNotIn('.novel', json.loads((self.root / '.novel-creator/local/setup/state.json').read_bytes())['files'])

    def test_preserves_preexisting_config_and_writer_ignore_rules(self):
        config = self.root / '.novel'
        existing = b'DEBUGGING=true\nSAMPLE_TOKEN=synthetic-private-init-value\n'
        config.write_bytes(existing)
        ignore = self.root / '.gitignore'
        writer_rules = b'# writer rules\n/.novel\n!/.novel\n'
        ignore.write_bytes(writer_rules)

        initialize(self.root, '{}', request=self.request)

        self.assertEqual(config.read_bytes(), existing)
        self.assertTrue(ignore.read_bytes().startswith(writer_rules))
        self.assertEqual(git(self.root, 'check-ignore', '--', '.novel'), '.novel')

    def test_staged_config_blocks_initialization_before_any_setup(self):
        (self.root / '.novel').write_bytes(b'DEBUGGING=true\n')
        git(self.root, 'add', '--force', '.novel')
        staged = git(self.root, 'ls-files', '--stage')
        with self.assertRaises(ToolError):
            initialize(self.root, '{}', request=self.request)
        self.assertEqual(git(self.root, 'ls-files', '--stage'), staged)
        self.assertFalse((self.root / '.gitignore').exists())
        self.assertFalse((self.root / '.novel-creator').exists())
