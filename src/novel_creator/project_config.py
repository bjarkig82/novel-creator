"""Private project configuration and its Git boundary."""
import os
from pathlib import Path
import re
import stat
import subprocess

from .cli import ToolError

PROJECT_CONFIG_NAME = '.novel'
AUDIOBOOK_CONFIG_LIMIT = 8192
_IGNORE = b'/.novel'
DEFAULT_PROJECT_CONFIG = b'DEBUGGING=false\n'
_UNSAFE = 'Project configuration requires a regular, unlinked local file'
_INVALID = 'Project configuration DEBUGGING must be a single bare true or false assignment'
_INVALID_OPENAI_KEY = 'Set a single bare OPENAI_API_KEY assignment in the book’s .novel file.'


class ProjectConfigError(ToolError):
    """A sanitized failure safe to surface to the writer."""

    def __init__(self, message, *, ref=PROJECT_CONFIG_NAME):
        super().__init__(3, message, affected_refs=[ref])


def _regular(info):
    return (stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and
            not getattr(info, 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)


def _file_info(path, message):
    try:
        info = path.lstat()
    except FileNotFoundError:
        return None
    except OSError:
        raise ProjectConfigError(message, ref=path.name) from None
    if not _regular(info):
        raise ProjectConfigError(message, ref=path.name)
    return info


def _read(path, message, *, limit=-1):
    info = _file_info(path, message)
    if info is None:
        return None
    flags = os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0) | getattr(os, 'O_NONBLOCK', 0)
    flags |= getattr(os, 'O_BINARY', 0)
    try:
        descriptor = os.open(path, flags)
        with os.fdopen(descriptor, 'rb') as stream:
            opened = os.fstat(stream.fileno())
            current = _file_info(path, message)
            if (not _regular(opened) or current is None or
                    not os.path.samestat(info, opened) or not os.path.samestat(current, opened)):
                raise ProjectConfigError(message, ref=path.name)
            raw = stream.read(limit)
            after = os.fstat(stream.fileno())
            if (opened.st_size, opened.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
                raise ProjectConfigError(message, ref=path.name)
            if limit >= 0 and len(raw) >= limit:
                raise ProjectConfigError(message, ref=path.name)
            return raw
    except OSError:
        raise ProjectConfigError(message, ref=path.name) from None


def project_config_exists(root: Path) -> bool:
    """Check the path without reading it or requiring Git to be initialized."""
    return _file_info(root / PROJECT_CONFIG_NAME, _UNSAFE) is not None


def append_project_config_ignore(raw: bytes) -> bytes:
    """Add the anchored rule after any subsequent negation, preserving original bytes."""
    rule_is_current = False
    for line in raw.removeprefix(b'\xef\xbb\xbf').split(b'\n'):
        line = line.removesuffix(b'\r').rstrip(b' ')
        if line == _IGNORE:
            rule_is_current = True
        elif line.startswith(b'!'):
            rule_is_current = False
    if rule_is_current:
        return raw
    newline = b'\r\n' if b'\r\n' in raw and b'\n' not in raw.replace(b'\r\n', b'') else b'\n'
    separator = newline if raw and not raw.endswith(b'\n') else b''
    return raw + separator + _IGNORE + newline


def _git(root, *args, allowed=(0,)):
    environment = {key: value for key, value in os.environ.items() if not key.startswith('GIT_')}
    environment.update(GIT_TERMINAL_PROMPT='0', GIT_OPTIONAL_LOCKS='0',
                       GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull,
                       GIT_NO_REPLACE_OBJECTS='1', GIT_NO_LAZY_FETCH='1', GIT_ALLOW_PROTOCOL='')
    try:
        result = subprocess.run(['git', '-C', str(root), '-c', 'core.fsmonitor=false', *args],
                                env=environment, capture_output=True, timeout=15)
    except (OSError, subprocess.TimeoutExpired):
        raise ProjectConfigError('Unable to verify project configuration Git safety') from None
    if result.returncode not in allowed:
        raise ProjectConfigError('Unable to verify project configuration Git safety')
    return result


def validate_project_config(root: Path) -> bool:
    """Reject a Git index or HEAD entry and validate the worktree path without reading it."""
    exists = project_config_exists(root)
    ignore_case = os.name == 'nt' or _git(
        root, 'config', '--type=bool', '--get', 'core.ignoreCase', allowed=(0, 1)
    ).stdout.strip() == b'true'
    pathspec = ':(icase,literal).novel' if ignore_case else PROJECT_CONFIG_NAME
    if _git(root, 'ls-files', '--cached', '-z', '--', pathspec).stdout:
        raise ProjectConfigError('Project configuration is tracked in Git; preserve it and remove tracking explicitly')
    head = _git(root, 'rev-parse', '--verify', '--quiet', 'HEAD', allowed=(0, 1))
    if head.returncode == 0:
        args = () if ignore_case else ('--', PROJECT_CONFIG_NAME)
        names = _git(root, 'ls-tree', '--name-only', '-z', 'HEAD', *args).stdout
        if b'.novel' in (names.lower() if ignore_case else names).split(b'\0'):
            raise ProjectConfigError('Project configuration is tracked in Git; preserve it and remove tracking explicitly')
    else:
        # An unborn branch is supported. A broken or detached HEAD fails closed.
        reference = _git(root, 'symbolic-ref', '--quiet', 'HEAD').stdout.strip()
        if not reference.startswith(b'refs/heads/') or _git(
                root, 'show-ref', '--verify', '--quiet', os.fsdecode(reference), allowed=(0, 1)).returncode != 1:
            raise ProjectConfigError('Unable to verify project configuration Git safety')
    return exists


def _require_ignored(root, *, local_only=False):
    args = ('-c', 'core.excludesFile=' + os.devnull) if local_only else ()
    result = _git(root, *args, 'check-ignore', '--quiet', '--no-index', '--', PROJECT_CONFIG_NAME,
                  allowed=(0, 1))
    if result.returncode != 0:
        raise ProjectConfigError('Project configuration must be Git-ignored')


def _remove_failed_creation(path, created):
    # Another process may have replaced the path while the descriptor was open.
    try:
        current = path.lstat()
        if created is not None and _regular(current) and os.path.samestat(created, current):
            path.unlink()
    except OSError:
        pass


def ensure_project_config(root: Path) -> bool:
    """Create the ignored default exclusively, preserving a file created by another caller."""
    exists = validate_project_config(root)
    _require_ignored(root)
    if exists:
        return False
    path = root / PROJECT_CONFIG_NAME
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, 'O_BINARY', 0)
    try:
        descriptor = os.open(path, flags, 0o600)
    except FileExistsError:
        if validate_project_config(root):
            _require_ignored(root)
            return False
        raise ProjectConfigError('Project configuration changed during setup; retry')
    except OSError:
        raise ProjectConfigError('Unable to create private project configuration') from None
    created = None
    try:
        try:
            created = os.fstat(descriptor)
            if os.write(descriptor, DEFAULT_PROJECT_CONFIG) != len(DEFAULT_PROJECT_CONFIG):
                raise OSError('Incomplete default configuration write')
            os.fsync(descriptor)
        finally:
            os.close(descriptor)
    except OSError:
        _remove_failed_creation(path, created)
        raise ProjectConfigError('Unable to write private project configuration') from None
    return True


def read_debugging_preference(root: Path) -> bool:
    """Read the single recognized value without interpreting any other keys."""
    if not validate_project_config(root):
        return False
    _require_ignored(root)
    raw = _read(root / PROJECT_CONFIG_NAME, 'Project configuration could not be read safely')
    if raw is None:
        return False
    try:
        text = raw.decode('utf-8-sig')
    except UnicodeError:
        raise ProjectConfigError('Project configuration must be readable UTF-8') from None
    enabled = None
    for line in text.split('\n'):
        line = line.removesuffix('\r').lstrip(' \t')
        if not re.match(r'(?:export[ \t]+)?DEBUGGING(?=[ \t=#]|$)', line):
            continue
        result = re.fullmatch(r'DEBUGGING[ \t]*=[ \t]*(true|false)[ \t]*(?:#.*)?',
                              line, re.IGNORECASE | re.ASCII)
        if enabled is not None or result is None:
            raise ProjectConfigError(_INVALID)
        enabled = result[1].lower() == 'true'
    return enabled is True


def read_audiobook_config(root: Path) -> str:
    """Read only from the selected, protected local configuration."""
    if not validate_project_config(root):
        raise ProjectConfigError(_INVALID_OPENAI_KEY)
    _require_ignored(root, local_only=True)
    raw = _read(root / PROJECT_CONFIG_NAME, 'The book’s .novel file could not be read safely.',
                limit=AUDIOBOOK_CONFIG_LIMIT + 1)
    if raw is None:
        raise ProjectConfigError(_INVALID_OPENAI_KEY)
    try:
        return raw.decode('utf-8-sig')
    except UnicodeError:
        raise ProjectConfigError('The book’s .novel file must contain UTF-8 text.') from None


def openai_api_key(text: str) -> str:
    key = None
    for line in text.split('\n'):
        line = line.removesuffix('\r').lstrip(' \t')
        if not re.match(r'(?:export[ \t]+)?OPENAI_API_KEY(?=[^A-Za-z0-9_]|$)', line):
            continue
        assignment = re.fullmatch(r'OPENAI_API_KEY[ \t]*=[ \t]*(sk-[A-Za-z0-9_-]+)[ \t]*(?:#.*)?',
                                  line)
        if key is not None or assignment is None:
            raise ProjectConfigError(_INVALID_OPENAI_KEY)
        key = assignment[1]
    if key is None:
        raise ProjectConfigError(_INVALID_OPENAI_KEY)
    return key


def read_openai_api_key(root: Path) -> str:
    """Read the recognized API key from the private project configuration."""
    return openai_api_key(read_audiobook_config(root))
