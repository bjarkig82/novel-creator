"""Identify initialized books and add local audiobook routing on request."""

from contextlib import contextmanager
import hashlib
from importlib.resources import files
import os
from pathlib import Path, PurePosixPath
import re
import stat
import subprocess
import sys
import tempfile
import unicodedata

from . import audiobook_settings, maintenance, project_config, records, storage
from .cli import ToolError


_AUDIOBOOK_IGNORE = b'/audiobook/\n'
_START = b'<!-- novel-creator:audiobook:start -->'
_END = b'<!-- novel-creator:audiobook:end -->'
_MARKER = b'<!-- novel-creator:audiobook:'
# Published resources, normalized to LF for Windows checkouts.
_PREVIOUS_ROUTING_DIGESTS = {
    '7d6f0817f795f621a6549c3762ad48508eb870f27379d2151364e59cfaad83fa',  # 0.10.8
    'b9ad89b2839c1b416cf432413d20a1a4c0a27d39dcc3263b037ff387346adc1b',  # 0.10.10
}
_PREVIOUS_NOTEBOOK_SKILL = 'bbf40275037ce0035b5d3dec0a3f3fe8e2ccb874f5e167fbf12b40a4de720186'  # 0.10.10


def guard_path(path):
    """Reject redirects and non-directory ancestors without opening the path."""
    path = Path(path).absolute()
    if '..' in path.parts:
        raise ToolError(2, 'Audiobook paths cannot traverse parent segments.')
    for part in (*reversed(path.parents), path):
        try:
            mode = storage._path_mode(part)
        except FileNotFoundError:
            continue
        except OSError:
            raise ToolError(3, 'Could not inspect an audiobook path.') from None
        if not (stat.S_ISDIR(mode) or (part == path and stat.S_ISREG(mode))):
            raise ToolError(3, 'Audiobook paths must use ordinary directories and files.')
    return path


def _git(root, *args, codes=(0,)):
    # Read-only operations with inherited Git redirects and optional writes disabled.
    env = {key: value for key, value in os.environ.items() if not key.startswith('GIT_')}
    env.update(GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull,
               GIT_OPTIONAL_LOCKS='0', GIT_TERMINAL_PROMPT='0', GIT_ALLOW_PROTOCOL='',
               GIT_NO_LAZY_FETCH='1', GIT_NO_REPLACE_OBJECTS='1')
    try:
        result = subprocess.run(
            ['git', '-c', 'core.fsmonitor=false', '-c', 'core.hooksPath=' + os.devnull,
             '-C', str(root), *args],
            env=env, capture_output=True, timeout=15)
    except (OSError, subprocess.TimeoutExpired):
        raise ToolError(5, 'Could not inspect local Git state for the audiobook.') from None
    if result.returncode not in codes:
        raise ToolError(3, 'Could not verify local Git state for the audiobook.')
    return result


def _require_git_root(root):
    if not root.is_dir() or not guard_path(root / '.git').is_dir():
        raise ToolError(3, 'Select an initialized book with its own local Git repository.')
    for relative in ('HEAD', 'config', 'index', 'packed-refs', 'info/exclude'):
        if guard_path(root / '.git' / relative).is_dir():
            raise ToolError(3, 'Audiobooks require ordinary local Git files.')
    if not guard_path(root / '.git/objects').is_dir():
        raise ToolError(3, 'Audiobooks require a local Git object directory.')
    for relative in ('refs', 'objects/pack'):
        path = guard_path(root / '.git' / relative)
        if path.exists() and not path.is_dir():
            raise ToolError(3, 'Audiobooks require ordinary local Git directories.')
    for relative in ('commondir', 'objects/info/alternates', 'objects/info/http-alternates'):
        if guard_path(root / '.git' / relative).exists():
            raise ToolError(3, 'Audiobooks require independent local Git storage.')
    paths = _git(root, 'rev-parse', '--path-format=absolute', '--show-toplevel',
                 '--absolute-git-dir', '--git-common-dir', '--git-path', 'index').stdout.splitlines()
    expected = [root, root / '.git', root / '.git', root / '.git/index']
    if [Path(os.fsdecode(path)) for path in paths] != expected:
        raise ToolError(3, 'Audiobooks require independent local Git storage.')
    if _git(root, 'rev-parse', '--shared-index-path').stdout.strip():
        raise ToolError(3, 'Audiobooks require an independent local Git index.')
    _git(root, 'rev-parse', '--verify', 'HEAD^{commit}')


def _notebook_instructions(root, project):
    for workflow in ('conversation.md', 'format.md'):
        if not guard_path(root / '.novel-notebook/workflows' / workflow).is_file():
            raise ToolError(3, 'Audiobook setup requires an initialized notebook with its workflows.')
    try:
        with project.open('rb') as stream:
            envelope = stream.read(16384)
        match = re.match(rb'\A(```|~~~)json\r?\n(.*?)\r?\n\1(?:\r?\n|\Z)', envelope, re.S)
        metadata = records.loads(match[2]) if match else None
        if (not isinstance(metadata, dict) or type(metadata.get('version')) is not int
                or (metadata.get('format'), metadata.get('version'), metadata.get('kind'), metadata.get('id')) !=
                ('novel-notebook', 1, 'project', 'project') or metadata.get('language') not in ('en', 'is')):
            raise ValueError()
    except (OSError, ValueError, TypeError):
        raise ToolError(3, 'Audiobooks require valid format-1 notebook project metadata.') from None
    marker = guard_path(root / '.novel-notebook/integration.json')
    if not marker.exists():
        if _is_tracked(root, '.novel-notebook/integration.json'):
            raise ToolError(3, 'Restore the missing tracked notebook integration settings before using audiobooks.')
        return ('AGENTS.md',), ('codex',)
    try:
        integration = records.loads(marker.read_bytes())
        if (not isinstance(integration, dict) or set(integration) != {'version', 'host', 'skill_source'}
                or type(integration.get('version')) is not int or integration['version'] != 1
                or integration['host'] not in ('codex', 'claude', 'both')
                or integration['skill_source'] not in ('project', 'plugin')):
            raise ValueError()
    except (OSError, ValueError, TypeError):
        raise ToolError(3, 'Notebook integration settings are invalid or unsupported.') from None
    hosts = ('codex', 'claude') if integration['host'] == 'both' else (integration['host'],)
    instructions = tuple('AGENTS.md' if host == 'codex' else 'CLAUDE.md' for host in hosts)
    return instructions, hosts if integration['skill_source'] == 'project' else ()


def _book(novel, book_format=None):
    if novel == '':
        raise ToolError(2, 'Select the book explicitly for the audiobook.')
    root = guard_path(novel)
    # A hard link could otherwise cause a later metadata or Git read to open the key.
    project_config.project_config_exists(root)
    _require_git_root(root)
    legacy = guard_path(root / '.novel-creator')
    notebook = guard_path(root / '.novel-notebook')
    project = guard_path(root / 'notebook/project.md')
    if book_format is not None:
        if book_format != 'novel-notebook' or not project.is_file() or not notebook.is_dir():
            raise ToolError(3, 'Select an initialized format-1 notebook for --format novel-notebook.')
        return (root, *_notebook_instructions(root, project))
    if legacy.exists():
        from . import update

        if notebook.exists() or project.exists():
            raise ToolError(3, 'Multiple book formats found. Select the active notebook with --format novel-notebook.')
        guard_path(root / update.MANIFEST)
        update._read_manifest(root)
        if not guard_path(legacy / 'workflows/entry.md').is_file():
            raise ToolError(3, 'Audiobooks require the installed legacy book workflows.')
        for relative in ('update/active.json', 'write.lock/owner.json'):
            guard_path(legacy / 'local' / relative)
        maintenance.ensure_ready(root)
        return root, ('AGENTS.md',), ()
    if project.is_file() and notebook.is_dir():
        return (root, *_notebook_instructions(root, project))
    raise ToolError(3, 'Select an initialized notebook or legacy book.')


def book_root(novel, book_format=None):
    """Return the independent Git root of an initialized, available book."""
    return _book(novel, book_format)[0]


def require_local_path(root, relative):
    """Require a Git-ignored path absent from both the current index and HEAD."""
    path = PurePosixPath(relative)
    if (path.is_absolute() or not path.parts or path.as_posix() != relative
            or '..' in path.parts or any(char in relative for char in '\\:\r\n\0')):
        raise ToolError(2, 'Invalid book-local audiobook path.')
    root = Path(root).absolute()
    target = guard_path(root / relative)
    for directory in target.parents:
        if guard_path(directory / '.gitignore').is_dir():
            raise ToolError(3, 'Audiobook ignore rules must use ordinary files.')
        if directory == root:
            break
    if _is_tracked(root, relative):
        raise ToolError(3, 'Audiobook files must be untracked in both Git HEAD and the index.')
    _require_ignored(root, relative)


def _is_ignored(root, relative):
    return _git(root, '-c', 'core.excludesFile=' + os.devnull, 'check-ignore', '--no-index', '--',
                relative, codes=(0, 1)).returncode == 0


def _require_ignored(root, relative):
    if not _is_ignored(root, relative):
        raise ToolError(3, 'Audiobook files must be Git-ignored. Run audiobook setup and check the book ignore rules.')


def _is_tracked(root, relative):
    if os.name == 'nt' or sys.platform == 'darwin':
        # Git tree paths are case-sensitive even when the filesystem aliases them.
        path = unicodedata.normalize('NFC', relative).casefold()
        index = _git(root, 'ls-files', '-z').stdout
        head = _git(root, 'ls-tree', '-r', '-z', '--name-only', 'HEAD').stdout
        for entry in (index + head).split(b'\0'):
            tracked = unicodedata.normalize('NFC', os.fsdecode(entry)).casefold()
            if tracked == path or tracked.startswith(path + '/'):
                return True
        return False
    return bool(_git(root, '--literal-pathspecs', 'ls-files', '-z', '--', relative).stdout
                or _git(root, '--literal-pathspecs', 'ls-tree', '-z', 'HEAD', '--', relative).stdout)


def _routing():
    # The shipped notebook instructions are also installed verbatim by default.
    raw = files('novel_creator.codex').joinpath('notebook', 'AGENTS.md').read_bytes()
    raw = raw.replace(b'\r\n', b'\n')
    start = raw.index(_START)
    end = raw.index(_END, start) + len(_END)
    return raw[start:end] + b'\n'


def _append(raw, addition, *, separated=False):
    newline = b'\r\n' if b'\r\n' in raw and b'\n' not in raw.replace(b'\r\n', b'') else b'\n'
    if raw and not raw.endswith(b'\n'):
        raw += newline
    if raw and separated and not raw.endswith(newline * 2):
        raw += newline
    return raw + addition.replace(b'\n', newline)


def add_audiobook_ignore(raw):
    """Append the anchored configuration and output rules when needed."""
    raw = project_config.append_project_config_ignore(raw)
    lines = [line for line in raw.replace(b'\r\n', b'\n').split(b'\n')
             if line and not line.startswith(b'#')]
    if lines[-1:] == _AUDIOBOOK_IGNORE.splitlines():
        return raw
    return _append(raw, _AUDIOBOOK_IGNORE)


def _with_routing(raw, routing):
    comparable = raw.replace(b'\r\n', b'\n')
    if _MARKER not in comparable:
        return _append(raw, routing, separated=True)
    if _has_routing(comparable, routing):
        return raw
    # Refresh only exact published blocks, preserving the writer’s surrounding bytes.
    previous = re.search(rb'(?m)^' + re.escape(_START) + rb'\r?\n.*?^' +
                         re.escape(_END) + rb'(?=\r?$)', raw, re.S)
    if comparable.count(_MARKER) == 2 and previous:
        block = previous.group()
        digest = hashlib.sha256(block.replace(b'\r\n', b'\n')).hexdigest()
        if digest in _PREVIOUS_ROUTING_DIGESTS:
            newline = b'\r\n' if b'\r\n' in block else b'\n'
            return raw[:previous.start()] + routing.rstrip(b'\n').replace(b'\n', newline) + raw[previous.end():]
    raise ToolError(3, 'Existing audiobook instructions differ. Reconcile the marked block before setup.')


def _has_routing(comparable, routing):
    return comparable.count(_MARKER) == 2 and re.search(
        rb'(?:\A|\n)' + re.escape(routing.rstrip(b'\n')) + rb'(?:\n|\Z)', comparable)


def updated_legacy_instructions(source, current, target):
    """Carry only the known audiobook append on a verified generated default."""
    if _MARKER not in current:
        return target if current == source else None
    routing = _routing()
    try:
        if _with_routing(current, routing) != _with_routing(source, routing):
            return None
    except ToolError:
        return target if current == source else None
    return target if _MARKER in target else _with_routing(target, routing)


def _read_controlled(path, *, required=False, limit=None):
    guard_path(path)
    try:
        info = path.lstat()
    except FileNotFoundError:
        if required:
            raise ToolError(3, 'The selected book is missing its host instructions.') from None
        return b'', None
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise ToolError(3, 'Audiobook setup requires ordinary, single-link project instructions and ignore rules.')
    flags = os.O_RDONLY | getattr(os, 'O_BINARY', 0)
    flags |= getattr(os, 'O_NOFOLLOW', 0) | getattr(os, 'O_NONBLOCK', 0)
    with os.fdopen(os.open(path, flags), 'rb') as stream:
        before = os.fstat(stream.fileno())
        if not stat.S_ISREG(before.st_mode) or not os.path.samestat(info, before) or before.st_nlink != 1:
            raise ToolError(3, 'An audiobook setup file changed while it was opened.')
        raw = stream.read(limit + 1 if limit is not None else -1)
        if limit is not None and len(raw) > limit:
            raise ToolError(3, 'Audiobook settings exceed the local configuration size limit.')
        after = os.fstat(stream.fileno())
        if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
            raise ToolError(3, 'An audiobook setup file changed while it was read.')
    return raw, info


def _replace(path, raw, original, info, *, private_directory=None, label=None):
    # Private data must never enter a temporary file in the Git working tree.
    directory = private_directory or path.parent
    fd, name = tempfile.mkstemp(prefix='.novel-audiobook-setup-', dir=directory)
    temporary = Path(name)
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        if info is not None and private_directory is None:
            temporary.chmod(stat.S_IMODE(info.st_mode))
        current, current_info = _read_controlled(path, limit=project_config.AUDIOBOOK_CONFIG_LIMIT if private_directory else None)
        if current != original or (info is None) != (current_info is None) or (
                info is not None and (not os.path.samestat(info, current_info)
                                      or info.st_mode != current_info.st_mode)):
            if label:
                raise ToolError(3, f'The {label} changed before saving. Check the file and try again.')
            raise ToolError(3, 'An audiobook setup file changed before replacement. Run setup again.')
        os.replace(temporary, path)
    finally:
        if os.name == 'nt' and temporary.exists():
            temporary.chmod(stat.S_IWRITE)
        temporary.unlink(missing_ok=True)


@contextmanager
def _settings_lock(root):
    # All cooperating settings writers share this lock. Private temporary data
    # stays inside it, outside the worktree.
    lock = guard_path(root / '.git/novel-audiobook-settings.lock')
    try:
        lock.mkdir(mode=0o700)
    except FileExistsError:
        raise ToolError(3, 'Audiobook settings are locked. Wait for active setup/configure commands. If a command crashed, '
                        'see audiobook settings lock recovery in the project upgrade guide.') from None
    try:
        yield lock
    finally:
        lock.rmdir()


def _config_change(root, *, voice=None, direction=None, examples=False):
    project_config.validate_project_config(root)
    require_local_path(root, '.novel')
    original, info = _read_controlled(root / '.novel', limit=project_config.AUDIOBOOK_CONFIG_LIMIT)
    base = project_config.DEFAULT_PROJECT_CONFIG if info is None and examples else original
    desired = audiobook_settings.update(base, voice=voice, direction=direction, examples=examples)
    if len(desired) > project_config.AUDIOBOOK_CONFIG_LIMIT:
        raise ToolError(3, 'Audiobook settings exceed the local configuration size limit.')
    if desired != original:
        return ('.novel', desired, original, info)
    return None


@contextmanager
def _setup_resource(relative):
    try:
        yield
    except ToolError as error:
        error.affected_refs = [relative]
        error.args = (f'{error} ({relative})',)
        raise


def _apply_change(root, change, changed, *, private_directory=None):
    relative, desired, original, info = change
    with _setup_resource(relative):
        path = guard_path(root / relative)
        if private_directory:
            require_local_path(root, relative)
        path.parent.mkdir(parents=True, exist_ok=True)
        _replace(path, desired, original, info, private_directory=private_directory)
        changed.append(relative)
        storage.fsync_directory(path.parent)


def configure(novel, *, book_format=None, voice=None, direction=None):
    if voice is None and direction is None:
        raise ToolError(2, 'Select --voice or --direction to save project narration defaults.')
    root = book_root(novel, book_format)
    changed = []
    try:
        with _settings_lock(root) as lock:
            plan = _config_change(root, voice=voice, direction=direction)
            if plan:
                _apply_change(root, plan, changed, private_directory=lock)
    except OSError:
        raise ToolError(5, 'Could not finish updating the book’s private narration settings.',
                        data={'changed_paths': changed}) from None
    return {'changed_paths': changed}


def _notebook_skills(root, hosts):
    if not hosts:
        return []
    resource = files('novel_creator.codex').joinpath('notebook', 'skills', 'novel-audiobook', 'SKILL.md')
    desired = resource.read_bytes().replace(b'\r\n', b'\n')
    planned = []
    for host in hosts:
        directory = '.agents' if host == 'codex' else '.claude'
        relative = directory + '/skills/novel-audiobook/SKILL.md'
        with _setup_resource(relative):
            original, info = _read_controlled(root / relative)
            if info is None:
                if _is_tracked(root, relative):
                    raise ToolError(3, 'Restore the deleted audiobook skill before setup.')
            else:
                normalized = original.replace(b'\r\n', b'\n')
                if normalized == desired:
                    continue
                if hashlib.sha256(normalized).hexdigest() != _PREVIOUS_NOTEBOOK_SKILL:
                    raise ToolError(3, 'Reconcile the customized audiobook skill before setup.')
        replacement = desired
        if b'\r\n' in original and b'\n' not in original.replace(b'\r\n', b''):
            replacement = desired.replace(b'\n', b'\r\n')
        planned.append((relative, replacement, original, info))
    return planned


def setup(novel, book_format=None):
    """Append ignore rules and host guidance without staging any files."""
    root, instructions, hosts = _book(novel, book_format)
    if guard_path(root / 'audiobook').is_file():
        raise ToolError(3, 'Audiobook setup requires a local output directory path.')
    config_exists = project_config.validate_project_config(root)
    changed = []
    result = {'novel_path': str(root), 'changed_paths': changed}
    try:
        routing = _routing()
        planned = []
        for relative in ('.gitignore', *instructions):
            path = root / relative
            with _setup_resource(relative):
                original, info = _read_controlled(path, required=relative != '.gitignore')
                desired = (add_audiobook_ignore(original) if relative == '.gitignore'
                           else _with_routing(original, routing))
            if desired != original:
                planned.append((relative, desired, original, info))
        planned.extend(_notebook_skills(root, hosts))
        with _settings_lock(root) as lock:
            if config_exists and (root / '.novel').lstat().st_size > project_config.AUDIOBOOK_CONFIG_LIMIT:
                raise ToolError(3, 'Audiobook settings exceed the local configuration size limit.')
            # An unignored configuration cannot be read to preflight its contents.
            # Apply only the necessary ignore rule first, then check the private
            # settings before changing instructions or installing skills.
            if planned and planned[0][0] == '.gitignore' and not _is_ignored(root, '.novel'):
                _apply_change(root, planned.pop(0), changed)
            config = _config_change(root, examples=True)
            if planned and planned[0][0] == '.gitignore':
                _apply_change(root, planned.pop(0), changed)
            _require_ignored(root, 'audiobook/')
            for change in planned:
                _apply_change(root, change, changed)
            if config:
                _apply_change(root, config, changed, private_directory=lock)
    except ToolError as error:
        if changed:
            error.data = result
        raise
    except OSError:
        raise ToolError(5, 'Could not finish audiobook setup. Check permissions and run setup again.',
                        data=result) from None
    return result
