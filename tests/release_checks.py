"""Conservative Windows release coverage policy and explicit compatibility runner."""
import argparse
import re
import json
from pathlib import Path
import subprocess
import unittest

# Full Windows qualification: Package release run 46678688438, attempt 2.
# Refresh manually only after full qualification at the exact replacement source.
WINDOWS_BASELINE = '71ba9bdff45ddb3869abba86f2e4a548d773b09f'
BASELINE_RUN = '46678688438'
BASELINE_ATTEMPT = '2'
COMPATIBILITY_TESTS = (
    'tests.integration.test_path_redirection',
    'tests.contract.test_cli_encoding',
    'tests.integration.test_languages',
    'tests.integration.test_storage.StorageTests.test_clean_save_continuation_and_retry_leave_managed_index_synchronized',
    'tests.integration.test_recovery.RecoveryTests.test_pending_inspection_and_unchanged_retry',
)
# Only known derived runtime modules and non-sensitive tests are routine.
ROUTINE_TESTS = {
    'tests/contract/test_context.py', 'tests/contract/test_working_context.py',
    'tests/contract/test_release_checks.py', 'tests/contract/test_package_release.py',
    'tests/release_checks.py', 'tests/package_release.py',
}


NOTEBOOK_AGENTS = {
    'adapters/codex/notebook/agents/' + name + '.toml' for name in
    ('novel_scene_writer', 'novel_reviewer', 'novel_researcher',
     'novel_orchestrator', 'novel_chapter_writer', 'novel_brainstormer')
}
PLUGIN_MANIFESTS = {
    '.claude-plugin/marketplace.json',
    'plugins/novel-creator/.claude-plugin/plugin.json',
    'plugins/novel-creator/plugin.json',
}
MANIFEST_VERSION = re.compile(r'[{,][ \t\r\n]*"version"[ \t\r\n]*:[ \t\r\n]*"([0-9]+\.[0-9]+\.[0-9]+)"')


def routine_path(path):
    return (path in {'README.md', 'AGENTS.md', 'src/novel_creator/context.py',
                     'src/novel_creator/memory.py', '.github/workflows/package-release.yml'}
            or path.startswith(('docs/', 'tests/evaluations/'))
            or (path.startswith(('resources/', 'src/novel_creator/resources/', 'workflows/', 'languages/', 'notebook/', 'adapters/codex/'))
                and path.endswith('.md'))
            or path in NOTEBOOK_AGENTS or path in ROUTINE_TESTS)


def _manifest_without_version(contents):
    version_count = 0

    def read_object(pairs):
        nonlocal version_count
        fields = dict(pairs)
        if len(fields) != len(pairs):
            raise ValueError('Duplicate JSON object key')
        version_count += 'version' in fields
        return fields

    def reject_constant(value):
        raise ValueError('Invalid JSON constant: ' + value)

    try:
        json.loads(contents, object_pairs_hook=read_object, parse_constant=reject_constant)
    except (ValueError, RecursionError):
        return None
    matches = list(MANIFEST_VERSION.finditer(contents))
    if version_count != 1 or len(matches) != 1:
        return None
    start, end = matches[0].span(1)
    return contents[:start], contents[end:]


def select_windows_suite(root=None, *, baseline=WINDOWS_BASELINE, full=False):
    root = Path(root) if root is not None else Path.cwd()
    def result(profile, reason):
        return dict(profile=profile, baseline=baseline, reason=reason)
    if full:
        return result('full', 'Manual full qualification requested')
    def git(*args):
        return subprocess.check_output(['git', '-C', str(root), *args], stderr=subprocess.PIPE)
    try:
        if git('rev-parse', '--is-shallow-repository').strip() != b'false':
            return result('full', 'Complete Git history is required')
        git('merge-base', '--is-ancestor', baseline, 'HEAD')
        paths = git('diff', '--no-renames', '--name-only', '-z', baseline, 'HEAD').decode('utf-8').split('\0')
    except (OSError, subprocess.CalledProcessError, UnicodeError):
        return result('full', 'Baseline history is missing, invalid or not an ancestor')
    def version_only(path):
        is_plugin_manifest = path in PLUGIN_MANIFESTS
        if path != 'src/novel_creator/__init__.py' and not is_plugin_manifest:
            return False
        try:
            if is_plugin_manifest and any(
                not git('ls-tree', '--full-tree', ref, '--', path).startswith(b'100644 blob ')
                for ref in (baseline, 'HEAD')
            ):
                return False
            before = git('show', baseline + ':' + path).decode('utf-8')
            after = git('show', 'HEAD:' + path).decode('utf-8')
        except (subprocess.CalledProcessError, UnicodeError):
            return False
        if is_plugin_manifest:
            normalized = _manifest_without_version(before)
            return normalized is not None and normalized == _manifest_without_version(after)
        # Require one plain literal assignment; every other byte must be unchanged.
        pattern = r'(?m)^__version__ = ([\"\'])([0-9]+\.[0-9]+\.[0-9]+)\1$'
        if len(re.findall(pattern, before)) != 1 or len(re.findall(pattern, after)) != 1:
            return False
        return re.sub(pattern, '__version__ = VERSION', before) == re.sub(pattern, '__version__ = VERSION', after)
    sensitive = sorted(path for path in paths if path and not routine_path(path) and not version_only(path))
    if sensitive:
        return result('full', 'Changes require full qualification: ' + ', '.join(sensitive))
    return result('compatibility', 'Cumulative changes are within the routine allowlist')


def validate_windows_suite(data):
    profile = data.get('windows_suite', 'full')  # Historical manifests require full.
    if profile not in ('full', 'compatibility'):
        raise ValueError('Unsupported Windows suite')
    if 'windows_suite' in data:
        if (data.get('windows_baseline') != WINDOWS_BASELINE
                or not isinstance(data.get('windows_reason'), str) or not data['windows_reason']):
            raise ValueError('Invalid Windows qualification policy metadata')
    if profile == 'compatibility':
        try:
            head = subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True, stderr=subprocess.PIPE).strip()
        except (OSError, subprocess.CalledProcessError) as error:
            raise ValueError('Cannot verify candidate source checkout') from error
        if data.get('source_commit') != head:
            raise ValueError('Candidate source checkout does not match manifest')
        if select_windows_suite()['profile'] != 'compatibility':
            raise ValueError('Source changes require full Windows qualification')
    return profile


def load_compatibility_suite(names=COMPATIBILITY_TESTS):
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromNames(names)
    if loader.errors or not suite.countTestCases():
        raise ValueError('Compatibility suite is empty or contains missing test IDs: ' + '\n'.join(loader.errors))
    return suite


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--full', action='store_true', help='Request full Windows qualification')
    mode.add_argument('--run', action='store_true', help='Run the explicit compatibility suite')
    mode.add_argument('--list', action='store_true', help='List explicit compatibility test selections')
    args = parser.parse_args()
    if args.list:
        load_compatibility_suite()
        print('\n'.join(COMPATIBILITY_TESTS))
    elif args.run:
        raise SystemExit(not unittest.TextTestRunner(verbosity=2).run(load_compatibility_suite()).wasSuccessful())
    else:
        print(json.dumps(select_windows_suite(full=args.full), indent=2))


if __name__ == '__main__':
    main()
