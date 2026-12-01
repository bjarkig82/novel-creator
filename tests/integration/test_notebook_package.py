"""Install both built distributions offline and initialize outside the checkout."""
import os
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import unittest
import venv
import zipfile

from tests.release_fixtures import published_wheel
from tests.notebook_resource_checks import resource_paths
from tests.verify_wheel import run, verify_notebook
from tests.verify_marketplace_previous import initialize_legacy_fixture


class NotebookPackageTest(unittest.TestCase):
    def test_wheel_and_sdist_install_and_initialize(self):
        checkout = Path(__file__).resolve().parents[2]
        resources = resource_paths(checkout)
        expected = {relative: source.read_bytes() for relative, (source, _) in resources.items()}
        env = dict(os.environ, PYTHONUTF8='1', PYTHONDONTWRITEBYTECODE='1',
                   PIP_NO_INDEX='1', PIP_DISABLE_PIP_VERSION_CHECK='1', PIP_CONFIG_FILE=os.devnull,
                   GIT_AUTHOR_NAME='Package Test', GIT_AUTHOR_EMAIL='package@example.invalid',
                   GIT_COMMITTER_NAME='Package Test', GIT_COMMITTER_EMAIL='package@example.invalid')
        for key in ('PYTHONPATH', 'PYTHONHOME', 'GIT_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE'):
            env.pop(key, None)
        with tempfile.TemporaryDirectory(prefix='notebook-package-') as tmp:
            scratch = Path(tmp).resolve()
            artifacts = scratch / 'artifacts'
            artifacts.mkdir()
            build = ("from setuptools.build_meta import build_wheel, build_sdist; "
                     f"build_wheel({str(artifacts)!r}); build_sdist({str(artifacts)!r})")
            run([sys.executable, '-c', build], cwd=checkout, env=env)
            wheel = next(artifacts.glob('*.whl'))
            sdist = next(artifacts.glob('*.tar.gz'))
            added = {
                'src/novel_creator/audiobook_settings.py': 'novel_creator/audiobook_settings.py',
                'adapters/codex/skills/novel-audiobook/SKILL.md': 'novel_creator/codex/skills/novel-audiobook/SKILL.md',
                'src/novel_creator/debug.py': 'novel_creator/debug.py',
                'src/novel_creator/project_config.py': 'novel_creator/project_config.py',
                'workflows/debugging.md': 'novel_creator/workflows/debugging.md',
                'workflows/brainstorm.md': 'novel_creator/workflows/brainstorm.md',
                'workflows/resume.md': 'novel_creator/workflows/resume.md',
                'src/novel_creator/retro_issues.py': 'novel_creator/retro_issues.py',
                'src/novel_creator/retro_issue_setup.py': 'novel_creator/retro_issue_setup.py',
                'src/novel_creator/retro_issue_provenance.py': 'novel_creator/retro_issue_provenance.py',
                'workflows/retrospective.md': 'novel_creator/workflows/retrospective.md',
                'adapters/codex/skills/novel-retro/SKILL.md': 'novel_creator/codex/skills/novel-retro/SKILL.md',
            }
            with zipfile.ZipFile(wheel) as archive:
                for relative, (_, member) in resources.items():
                    self.assertEqual(archive.read(member), expected[relative], member)
                for source, member in added.items():
                    self.assertEqual(archive.read(member), (checkout / source).read_bytes(), member)
            with tarfile.open(sdist, 'r:gz') as archive:
                prefix = sdist.name.removesuffix('.tar.gz')
                for relative, (source, _) in resources.items():
                    member = prefix + '/' + source.relative_to(checkout).as_posix()
                    stream = archive.extractfile(member)
                    self.assertIsNotNone(stream, member)
                    with stream:
                        self.assertEqual(stream.read(), expected[relative], member)
                for source in added:
                    member = prefix + '/' + source
                    stream = archive.extractfile(member)
                    self.assertIsNotNone(stream, member)
                    with stream:
                        self.assertEqual(stream.read(), (checkout / source).read_bytes(), member)
                for skill in ('novel-retro', 'novel-audiobook'):
                    plugin = f'plugins/novel-creator/skills/{skill}/SKILL.md'
                    self.assertEqual(archive.extractfile(prefix + '/' + plugin).read(), (checkout / plugin).read_bytes())
            for label, archive in [('wheel', wheel), ('sdist', sdist)]:
                with self.subTest(artifact=label):
                    area = scratch / label
                    area.mkdir()
                    environment = area / 'environment'
                    venv.EnvBuilder(with_pip=False).create(environment)
                    scripts = environment / ('Scripts' if os.name == 'nt' else 'bin')
                    python = scripts / ('python.exe' if os.name == 'nt' else 'python')
                    console = scripts / ('novel-creator.exe' if os.name == 'nt' else 'novel-creator')
                    site = Path(run([python, '-I', '-c', "import sysconfig; print(sysconfig.get_path('purelib'))"], cwd=area, env=env).strip())
                    sites = dict.fromkeys(str(Path(p).absolute()) for p in sys.path if Path(p).name in ('site-packages', 'dist-packages'))
                    (site / 'dependencies.pth').write_text(''.join(p + '\n' for p in sites), encoding='utf-8')
                    run([sys.executable, '-I', '-m', 'pip', '--isolated', '--python', python, 'install',
                         '--no-index', '--no-deps', '--no-build-isolation', '--no-cache-dir', archive], cwd=area, env=env)
                    probe = "import novel_creator,sys; from pathlib import Path; assert Path(novel_creator.__file__).resolve().is_relative_to(Path(sys.prefix))"
                    run([python, '-I', '-c', probe], cwd=area, env=env)
                    for language in ('en', 'is'):
                        result = verify_notebook(console, area, env, language, expected)
                        self.assertEqual(result['verified_resource_count'], len(expected))
                    self.verify_debug(console, area, env)
                    self.verify_issue_setup(console, area, env)
                    self.verify_session_guidance(python, console, area, env)
                    legacy = area / 'New legacy'
                    initialize_legacy_fixture(python, legacy, 'en', area, env)
                    self.assertEqual((legacy / '.novel').read_bytes(), b'DEBUGGING=false\n')
                    self.assertEqual(run(['git', '-C', legacy, 'ls-files', '--', '.novel'], cwd=area, env=env), '')
                    legacy_preference = json.loads(run([python, '-I', legacy / '.novel-creator/run.py',
                        'debug', 'preference', '--novel', legacy, '--json'], cwd=area, env=env))
                    self.assertEqual(legacy_preference, {'ok': True, 'data': {'enabled': False}})
                    audiobook_skill = '.agents/skills/novel-audiobook/SKILL.md'
                    self.assertIn(audiobook_skill, json.loads((legacy / '.novel-creator/manifest.json').read_bytes())['checksums'])
                    self.assertIn('audiobook configure', (legacy / audiobook_skill).read_text(encoding='utf-8'))
                    legacy_skill = legacy / '.agents/skills/novel-retro/SKILL.md'
                    self.assertTrue(legacy_skill.is_file())
                    self.assertTrue((legacy / '.novel-creator/workflows/retrospective.md').is_file())
                    self.assertIn('retro', (legacy / 'AGENTS.md').read_text(encoding='utf-8'))
                    for name in ('brainstorm.md', 'debugging.md', 'resume.md'):
                        self.assertEqual((legacy / '.novel-creator/workflows' / name).read_bytes(),
                                         (checkout / 'workflows' / name).read_bytes().replace(b'\r\n', b'\n'))
                    refused = subprocess.run([python, '-I', str(legacy / '.novel-creator/run.py'),
                                              'retro', 'issue', 'setup', '--novel', str(legacy), '--json'],
                                             cwd=area, env=env, capture_output=True, text=True, encoding='utf-8')
                    self.assertEqual(refused.returncode, 3, refused.stdout + refused.stderr)
                    self.assertFalse(json.loads(refused.stdout)['ok'])
                    self.assertIn('framework update', refused.stdout)
                    self.assertNotIn('Traceback', refused.stderr)
                    # Valid mixed-marker metadata still needs the external notebook runtime.
                    (legacy / 'notebook').mkdir()
                    (legacy / 'notebook/project.md').write_bytes((area / 'Bréf notebook en/notebook/project.md').read_bytes())
                    (legacy / 'notebook/working-summary.md').write_bytes((area / 'Bréf notebook en/notebook/working-summary.md').read_bytes())
                    languages = legacy / '.novel-notebook/languages'
                    languages.mkdir(parents=True)
                    (languages / 'en.md').write_bytes((area / 'Bréf notebook en/.novel-notebook/languages/en.md').read_bytes())
                    mixed = subprocess.run([python, '-I', str(legacy / '.novel-creator/run.py'),
                                            'retro', 'issue', 'setup', '--novel', str(legacy), '--json'],
                                           cwd=area, env=env, capture_output=True, text=True, encoding='utf-8')
                    self.assertEqual(mixed.returncode, 3, mixed.stdout + mixed.stderr)
                    self.assertIn('external current runtime', mixed.stdout)
                    self.assertNotIn('Traceback', mixed.stderr)


                    print(f'{label}: {len(resources)} artifact resources match source bytes; '
                          'isolated install and en/is notebook resource checks passed')

    def verify_session_guidance(self, python, console, area, env):
        """Installed artifacts run the documented six-guide procedure on public bytes."""
        from tests import session_guidance_checks as checks
        for version, host, source, language in (('0.10.2', 'both', 'plugin', 'is'),
                                                 ('0.10.0', 'codex', 'project', 'en')):
            root = area / ('Guidance ' + version)
            expected = area / ('Expected guidance ' + version)
            if version == '0.10.0':
                code = ('import sys;sys.path.insert(0,sys.argv[1]);'
                        'from novel_creator.notebook import initialize;initialize(sys.argv[2])')
                run([python, '-I', '-B', '-c', code, published_wheel(version), root], cwd=area, env=env)
                self.assertFalse((root / '.novel-notebook/workflows/side-character.md').exists())
                feature = ('import sys;from novel_creator.notebook_side_character import update;'
                           'p=update(sys.argv[1])["data"];'
                           'update(sys.argv[1],apply=True,preview_id=p["preview_id"],expected_head=p["reviewed_head"])')
                run([python, '-I', '-B', '-c', feature, root], cwd=area, env=env)
            else:
                run([console, 'notebook', 'init', root.name, '--path', root, '--host', host,
                     '--skill-source', source, '--language', language, '--json'], cwd=area, env=env)
                from novel_creator.notebook import _host_text
                for name in checks.GUIDES:
                    frozen = checks.ROOT / 'tests/fixtures/session-guidance-0.10.2' / name
                    (root / '.novel-notebook/workflows' / name).write_text(
                        _host_text(frozen.read_text(encoding='utf-8'), host, source), encoding='utf-8')
            command = [console, 'retro', 'issue', 'setup', '--novel', root, '--json']
            preview = json.loads(run(command, cwd=area, env=env))['data']
            run([*command, '--apply', '--preview', preview['preview_id'], '--expected-head',
                 preview['reviewed_head']], cwd=area, env=env)
            run([console, 'notebook', 'init', expected.name, '--path', expected, '--host', host,
                 '--skill-source', source, '--language', language, '--json'], cwd=area, env=env)
            checks.exercise(python, root, expected, env, host=host, source=source)

    def verify_issue_setup(self, console, area, env):
        """Actual installed CLI upgrades old snapshots without story/index writes."""
        previous = published_wheel('0.10.1')
        root = area / 'Bréf notebook en'
        from novel_creator.retro_issue_setup import ROUTING, OLD_ROOT
        with zipfile.ZipFile(previous) as archive:
            for name in ('conversation', 'debugging', 'help'):
                (root / '.novel-notebook/workflows' / (name + '.md')).write_bytes(
                    archive.read('novel_creator/notebook_resources/workflows/' + name + '.md'))
        (root / '.novel-notebook/workflows/retrospective.md').unlink()
        (root / '.agents/skills/novel-retro/SKILL.md').unlink()
        (root / '.novel').unlink()
        instruction = root / 'AGENTS.md'
        instruction.write_text(instruction.read_text(encoding='utf-8').replace(ROUTING, OLD_ROOT), encoding='utf-8')
        story = (root / 'notebook/project.md').read_bytes()
        index = (root / '.git/index').read_bytes()
        def invoke(*args):
            value = json.loads(run([console, 'retro', 'issue', 'setup', '--novel', root, '--json', *args], cwd=area, env=env))
            self.assertTrue(value['ok'], value)
            return value['data']
        preview = invoke()
        self.assertIn('.novel', preview['changes'])
        self.assertTrue(invoke('--apply', '--preview', preview['preview_id'], '--expected-head', preview['reviewed_head'])['applied'])
        self.assertEqual((root / '.novel').read_bytes(), b'DEBUGGING=false\n')
        self.assertTrue(invoke()['already_current'])
        self.assertEqual((root / 'notebook/project.md').read_bytes(), story)
        self.assertEqual((root / '.git/index').read_bytes(), index)
        skill = root / '.agents/skills/novel-retro/SKILL.md'
        self.assertIn('retrospective.md', skill.read_text())

        relative = '.novel-notebook/workflows/conversation.md'
        conversation = root / relative
        current = conversation.read_bytes()
        released = Path(__file__).resolve().parents[1] / 'fixtures/session-guidance-0.10.3/conversation.md'
        conversation.write_bytes(released.read_bytes())
        preview = invoke()
        self.assertEqual(preview['changes'], [relative])
        self.assertTrue(invoke('--apply', '--preview', preview['preview_id'], '--expected-head',
                               preview['reviewed_head'])['applied'])
        self.assertEqual(conversation.read_bytes(), current)
        self.assertEqual((root / 'notebook/project.md').read_bytes(), story)
        self.assertEqual((root / '.git/index').read_bytes(), index)

    def verify_debug(self, console, area, env):
        """Exercise the recorder from the installed distribution, outside source."""
        root = area / 'Bréf notebook en'
        def debug(*args):
            result = json.loads(run([console, 'debug', *args, '--novel', root, '--json'],
                                    cwd=area, env=env))
            self.assertTrue(result['ok'], result)
            return result['data']

        # Existing-book setup must preserve the installed guidance and Git state.
        before = run(['git', '-C', root, 'status', '--porcelain'], cwd=area, env=env)
        debug('setup')
        self.assertEqual(run(['git', '-C', root, 'status', '--porcelain'], cwd=area, env=env), before)
        config = root / '.novel'
        self.assertEqual(config.read_bytes(), b'DEBUGGING=false\n')
        self.assertEqual(debug('preference'), {'enabled': False})
        secret = b'private-synthetic-package-test-sentinel'
        config.write_bytes(b'DEBUGGING=true\nSAMPLE_TOKEN=' + secret + b'\n')
        self.assertEqual(debug('preference'), {'enabled': True})
        session = debug('start')['debug_session']
        payload = area / 'debug-input.json'
        content = '  Þóra\r\n\nPublic observation.  '
        payload.write_text(json.dumps({'events': [{
            'operation': 'context.read', 'content': content,
            'files': [{'path': 'notebook/project.md', 'phase': 'context'}]}]}, ensure_ascii=False), encoding='utf-8')
        debug('record', '--debug-session', session, '--input', payload)
        debug('stop', '--debug-session', session)
        output = area / 'debug-report.zip'
        debug('export', '--debug-session', session, '--output', output)
        with zipfile.ZipFile(output) as report:
            self.assertIn('report.md', report.namelist())
            self.assertTrue(all(secret not in report.read(name) for name in report.namelist()))
            events = [json.loads(line) for line in report.read('events.jsonl').decode('utf-8').splitlines()]
            self.assertTrue(any(event['operation'] == 'context.read' for event in events))
            self.assertTrue(any(json.loads(report.read(name)) == content
                                for name in report.namelist() if name.startswith('attachments/')
                                and name.endswith('.json')))
        self.assertEqual(run(['git', '-C', root, 'status', '--porcelain'], cwd=area, env=env), before)


if __name__ == '__main__':
    unittest.main()
