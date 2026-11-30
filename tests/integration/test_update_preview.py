import base64
import json
from pathlib import Path
import tempfile
import sys
import unittest
from unittest.mock import patch
import zipfile

from novel_creator import update, storage, records, update_release
from novel_creator.audiobook_project import setup as setup_audiobook
from novel_creator.cli import ToolError
from tests.helpers import git
from tests.update_helpers import historical_book, artifact, snapshot, add_writer_work
from tests.update_release_helpers import product_wheel, release_listing


def transport_for(version):
    return release_listing({version: artifact(version)[0].read_bytes(), '0.3.0': product_wheel()[0]})


class PreviewTests(unittest.TestCase):
    def test_existing_ignore_rule_requires_matching_head_and_index(self):
        with historical_book('0.2.0') as book, tempfile.TemporaryDirectory() as cache:
            path = book.root / '.gitignore'
            working = path.read_bytes() + b'\n/.novel\n'
            path.write_bytes(working)
            with patch('novel_creator.update_release.cache_home', return_value=Path(cache)):
                def refuse():
                    with self.assertRaises(ToolError) as caught:
                        update.preview(book.root, transport=transport_for('0.2.0'))
                    self.assertEqual(caught.exception.affected_refs, ['.gitignore'])
                    self.assertEqual(path.read_bytes(), working)
                    self.assertFalse((book.root / '.novel').exists())

                refuse()
                git(book.root, 'add', '.gitignore')
                git(book.root, 'commit', '-m', 'Writer ignores local configuration')
                path.write_bytes(working + b'!/.novel\n')
                git(book.root, 'add', '.gitignore')
                path.write_bytes(working)
                refuse()

    def test_historical_current_release_skips_unrelated_config_directory_and_symlink(self):
        with historical_book('0.2.0') as book, tempfile.TemporaryDirectory() as directory:
            transport = release_listing({'0.2.0': artifact('0.2.0')[0].read_bytes()})
            config = book.root / '.novel'
            config.mkdir()
            child = config / 'preserve.txt'
            child.write_text('writer-owned')
            self.assertEqual(update.preview(book.root, transport=transport)['data']['state'], 'already_current')
            child.unlink()
            config.rmdir()
            try:
                config.symlink_to(Path(directory), target_is_directory=True)
            except OSError:
                self.skipTest('Directory symlinks are unavailable')
            self.assertEqual(update.preview(book.root, transport=transport)['data']['state'], 'already_current')
            self.assertTrue(config.is_symlink())
            with patch('novel_creator.update_release.cache_home', return_value=Path(directory) / 'cache'):
                with self.assertRaises(ToolError) as caught:
                    update.preview(book.root, transport=transport_for('0.2.0'))
                self.assertEqual(caught.exception.affected_refs, ['.novel'])
    def test_verified_default_audiobook_routing_survives_generated_legacy_updates(self):
        with historical_book('0.2.0') as book:
            manifest, raw = update._read_manifest(book.root)
            with zipfile.ZipFile(artifact('0.2.0')[0]) as wheel:
                inventory = {name: wheel.read(name) for name in wheel.namelist()}
            source = update_release.bundle_inventory(inventory, legacy=True)
            default = inventory['novel_creator/codex/AGENTS.production.md']
            instructions = book.root / 'AGENTS.md'
            self.assertEqual(instructions.read_bytes(), default)
            setup_audiobook(book.root)
            installed = instructions.read_bytes()
            self.assertTrue(installed.startswith(default))
            git(book.root, 'add', 'AGENTS.md', '.gitignore')
            git(book.root, 'commit', '-m', 'Save audiobook setup')
            target_default = b'# Updated generated instructions\n'
            block = installed[installed.index(b'<!-- novel-creator:audiobook:start -->'):]
            with_routing = target_default + b'\n' + block
            prepared = {
                'files': source, 'checksums': {path: update_release.digest(value) for path, value in source.items()},
                'modes': dict.fromkeys(source, '100644'), 'version': '0.3.0',
                'artifact': {'sha256': '0' * 64}, 'agents_default': target_default,
            }

            def plan(manifest, raw, source_default, target):
                changes, updated = update._plan_changes(book.root, manifest, raw, source, source_default,
                    dict(prepared, agents_default=target), '00000000-0000-4000-8000-000000000000')
                replacement = next((item['after'] for item in changes if item['path'] == 'AGENTS.md'), None)
                return (base64.b64decode(replacement) if replacement is not None else None), updated

            replacement, updated = plan(manifest, raw, default, target_default)
            self.assertEqual(replacement, with_routing)
            self.assertEqual(updated['ownership']['shared']['AGENTS.md']['generated_default_sha256'],
                             update_release.digest(target_default))
            replacement, _ = plan(manifest, raw, default, with_routing)
            self.assertEqual(replacement, with_routing)
            instructions.write_bytes(installed + b'Custom writer instructions.\n')
            self.assertIsNone(plan(manifest, raw, default, target_default)[0])
            # Simulate the first plan's applied files and verify their subsequent eligibility.
            instructions.write_bytes(with_routing)
            raw = update_release.canonical(updated) + b'\n'
            (book.root / update.MANIFEST).write_bytes(raw)
            git(book.root, 'add', 'AGENTS.md', update.MANIFEST)
            git(book.root, 'commit', '-m', 'Apply first generated default')
            next_default = b'# Later generated instructions\n'
            self.assertEqual(plan(updated, raw, target_default, next_default)[0],
                             next_default + b'\n' + block)

    def test_unsupported_git_is_refused_before_release_lookup(self):
        from tests.update_release_helpers import FakeReleaseTransport
        with historical_book('0.2.0') as book:
            original = storage.git
            def old_git(root, *arguments, **kwargs):
                return b'git version 2.38.0\n' if arguments == ('--version',) else original(root, *arguments, **kwargs)
            before = snapshot(book.root)
            transport = FakeReleaseTransport()
            with patch('novel_creator.storage.git', side_effect=old_git):
                with self.assertRaises(ToolError) as caught:
                    update.preview(book.root, transport=transport)
            self.assertEqual(caught.exception.code, 4)
            self.assertEqual(snapshot(book.root), before)
            self.assertEqual(transport.requests, [])

    def test_unknown_or_boolean_installation_formats_fail_before_release_lookup(self):
        from tests.update_release_helpers import FakeReleaseTransport
        with historical_book('0.2.0') as book:
            path = book.root / update.MANIFEST
            original = records.loads(path.read_bytes())
            transport = FakeReleaseTransport()
            for value in (True, 3, '2'):
                with self.subTest(value=value):
                    path.write_text(json.dumps(dict(original, installation_format=value)))
                    before = snapshot(book.root)
                    with self.assertRaises(ToolError) as caught:
                        update.preview(book.root, transport=transport)
                    self.assertEqual(caught.exception.code, 4)
                    self.assertEqual(snapshot(book.root), before)
                    self.assertEqual(transport.requests, [])

    def test_book_pinned_controller_cannot_preview_or_apply_itself(self):
        with historical_book('0.2.0') as book:
            before = snapshot(book.root)
            with patch('novel_creator.update.__file__', str(book.root / '.novel-creator/src/novel_creator/update.py')):
                with self.assertRaises(ToolError) as caught:
                    update.preview(book.root, transport=transport_for('0.2.0'))
                self.assertEqual(caught.exception.code, 4)
                with self.assertRaises(ToolError):
                    update.apply(book.root, preview_id='00000000-0000-4000-8000-000000000000',
                                 version='0.3.0', expected_head=storage.head(book.root), confirm_quiescent=True)
            self.assertEqual(snapshot(book.root), before)

    def test_historical_preview_preserves_book_custom_instructions_and_staging(self):
        for version in ('0.1.0', '0.2.0'):
            with self.subTest(version=version), historical_book(version) as book, tempfile.TemporaryDirectory() as cache:
                add_writer_work(book.root)
                custom = b'# My private instructions\nKeep this exact wording.\n'
                (book.root / 'AGENTS.md').write_bytes(custom)
                before = snapshot(book.root)
                transport = transport_for(version)
                with patch('novel_creator.update_release.cache_home', return_value=Path(cache)):
                    result = update.preview(book.root, transport=transport)
                self.assertEqual(snapshot(book.root), before)
                data = result['data']
                self.assertEqual(data['state'], 'preview')
                self.assertFalse(data['ready'])
                self.assertEqual(data['target_version'], '0.3.0')
                self.assertNotIn('AGENTS.md', [item['path'] for item in data['changes']])
                self.assertTrue((Path(cache) / 'previews' / (data['preview_id'] + '.json')).is_file())
                for url in transport.requests:
                    self.assertNotIn(str(book.root), url)
                self.assertEqual((book.root / 'AGENTS.md').read_bytes(), custom)

    def test_fingerprint_covers_untracked_index_and_ignored_operational_evidence(self):
        with historical_book('0.2.0') as book:
            initial = update.fingerprint(book.root)
            manuscript = book.root / 'draft.txt'
            manuscript.write_text('one')
            untracked = update.fingerprint(book.root)
            self.assertNotEqual(initial, untracked)
            git(book.root, 'add', 'draft.txt')
            staged = update.fingerprint(book.root)
            self.assertNotEqual(untracked, staged)
            local = book.root / '.novel-creator/local/private-evidence.json'
            local.write_text('{"evidence":true}')
            self.assertNotEqual(staged, update.fingerprint(book.root))

    def test_same_version_is_noop_and_failed_lookup_is_unknown(self):
        with historical_book('0.2.0') as book:
            before = snapshot(book.root)
            transport = release_listing({'0.2.0': artifact('0.2.0')[0].read_bytes()})
            with patch('novel_creator.update_release.prepare', side_effect=AssertionError('unneeded installation')):
                self.assertEqual(update.preview(book.root, transport=transport)['data']['state'], 'already_current')
            self.assertEqual(snapshot(book.root), before)
            transport.responses.clear()
            with self.assertRaises(ToolError):
                update.preview(book.root, transport=transport)
            self.assertEqual(snapshot(book.root), before)

    def test_cache_inside_book_is_refused_before_any_creation(self):
        with historical_book('0.2.0') as book:
            before = snapshot(book.root)
            with patch('novel_creator.update_release.cache_home', return_value=book.root / 'cache'):
                with self.assertRaises(ToolError):
                    update.preview(book.root, transport=transport_for('0.2.0'))
            self.assertEqual(snapshot(book.root), before)

    def test_changed_exclusive_resource_is_refused(self):
        with historical_book('0.2.0') as book, tempfile.TemporaryDirectory() as cache:
            manifest = records.loads((book.root / '.novel-creator/manifest.json').read_bytes())
            resource = next(path for path in manifest['managed_paths'] if path.startswith('.novel-creator/src/'))
            (book.root / resource).write_bytes(b'changed')
            before = snapshot(book.root)
            with patch('novel_creator.update_release.cache_home', return_value=Path(cache)):
                with self.assertRaises(ToolError) as caught:
                    update.preview(book.root, transport=transport_for('0.2.0'))
            self.assertEqual(caught.exception.code, 3)
            self.assertEqual(snapshot(book.root), before)

    def test_distinct_selected_interpreter_is_bound_and_book_race_refuses_preview(self):
        with historical_book('0.2.0') as book, tempfile.TemporaryDirectory() as cache:
            cache = Path(cache)
            python = update_release.create_environment(cache / 'selected', sys.executable)
            before = snapshot(book.root)
            with patch('novel_creator.update_release.cache_home', return_value=cache):
                result = update.preview(book.root, python=python, transport=transport_for('0.2.0'))
                self.assertEqual(result['data']['runtime_python'], python)
                document = records.loads((cache / 'previews' / (result['data']['preview_id'] + '.json')).read_bytes())
                self.assertEqual(document['runtime_python'], python)
                self.assertEqual(document['runtime_fingerprint'], update_release.runtime_info(python)['fingerprint'])
                self.assertEqual(snapshot(book.root), before)
                def race(*args):
                    (book.root / 'concurrent-writer.txt').write_text('keep this work')
                    return {'valid': True}
                with patch('novel_creator.update_release.probe_prepared', side_effect=race):
                    with self.assertRaises(ToolError) as caught:
                        update.preview(book.root, python=python, transport=transport_for('0.2.0'))
                self.assertEqual(caught.exception.code, 3)
                self.assertEqual((book.root / 'concurrent-writer.txt').read_text(), 'keep this work')

    def test_target_collision_and_staged_affected_shared_file_are_preserved(self):
        with historical_book('0.2.0') as book, tempfile.TemporaryDirectory() as cache:
            collision = book.root / '.novel-creator/src/novel_creator/update.py'
            collision.write_bytes(b'writer-owned content')
            with patch('novel_creator.update_release.cache_home', return_value=Path(cache)):
                before = snapshot(book.root)
                with self.assertRaises(ToolError) as caught:
                    update.preview(book.root, transport=transport_for('0.2.0'))
                self.assertEqual(caught.exception.code, 3)
                self.assertEqual(snapshot(book.root), before)
                collision.unlink()
                (book.root / '.gitignore').write_bytes(b'.novel-creator/local/\n# custom staged rules\n')
                git(book.root, 'add', '.gitignore')
                before = snapshot(book.root)
                with self.assertRaises(ToolError) as caught:
                    update.preview(book.root, transport=transport_for('0.2.0'))
                self.assertEqual(caught.exception.code, 3)
                self.assertEqual(snapshot(book.root), before)
