"""Add Claude Code to an existing Codex format-1 story notebook.

Claude resources are derived from the book's own installed Codex resources with
the same host transforms `notebook init` uses; newer package text is never
swapped in. Story files, staging, the index and history are never written.
"""
from dataclasses import dataclass
import hashlib
from importlib.resources import files
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import tempfile
import tomllib

from .cli import ToolError
from .notebook import _AGENTS, _INTEGRATION, _claude_agent, _claude_instructions, _host_text, update

_FRAGMENT = ('notebook', 'CLAUDE.fragment.md')
_RECONCILE = '; restore it from Git or reconcile it manually, then preview again'


@dataclass
class _Plan:
    root: Path
    head: str
    source: str
    already_current: bool
    desired: dict
    changes: list
    before: dict
    input_identities: dict
    replacement_identities: dict
    preview_id: str


def _safe(path):
    if ('..' in path.parts or path.resolve() != path or
            any(p.is_symlink() or (hasattr(p, 'is_junction') and p.is_junction())
                for p in (path, *path.parents))):
        raise ToolError(3, 'Notebook add-host refuses symlinks, junctions and parent segments')
    return path


def _git_runner(root):
    env = {key: value for key, value in os.environ.items() if not key.startswith('GIT_')}
    env.update(GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull,
               GIT_OPTIONAL_LOCKS='0', GIT_TERMINAL_PROMPT='0')

    def git(*args):
        result = subprocess.run(['git', '-c', 'core.fsmonitor=false', '-C', str(root), *args],
                                env=env, capture_output=True)
        if result.returncode:
            raise ToolError(3, 'Cannot inspect notebook Git identity; preserve files and inspect its repository')
        return result.stdout
    return git


def _text(raw, relative):
    try:
        return raw.replace(b'\r\n', b'\n').decode('utf-8')
    except UnicodeError as error:
        raise ToolError(3, 'Notebook resource is not UTF-8 text: ' + relative) from error


def _unprefixed(text, source):
    """Revert backticked plugin invocations to the unrendered `$novel-x` form."""
    return re.sub(r'`\$novel-creator:(novel-[a-z-]+)`', r'`$\1`', text) if source == 'plugin' else text


def _both_workflow(relative, current, source):
    """Return the `both` rendering of a Codex-rendered (or already `both`) workflow."""
    # An interrupted apply may already have rendered this file for both hosts.
    unrendered = current
    for name in _AGENTS:
        unrendered = unrendered.replace(
            '`' + name + '` (Codex) / `' + name.replace('_', '-') + '` (Claude Code)', '`' + name + '`')
    unrendered = re.sub(r'`\$(?:novel-creator:)?(novel-[a-z-]+)` \(Codex\) or '
                        r'`/(?:novel-creator:)?\1` \(Claude Code\)', r'`$\1`', unrendered)
    unrendered = unrendered.replace("the active host's native", "Codex's native")
    if source == 'project':
        unrendered = unrendered.replace(
            '`.agents/skills/` (Codex) or `.claude/skills/` (Claude Code)', '`.agents/skills/`')
    if _host_text(_unprefixed(unrendered, source), 'both', source) == current:
        return current
    # Partly both-rendered text would be rendered twice and garbled.
    if '(Claude Code)' in current or "the active host's native" in current:
        raise ToolError(3, 'Unrecognized customized host rendering: ' + relative + _RECONCILE)
    # Reverse the Codex rendering, then require the reverse to round-trip exactly.
    unrendered = _unprefixed(current, source)
    if _host_text(unrendered, 'codex', source) != current:
        raise ToolError(3, 'Unrecognized customized host rendering: ' + relative + _RECONCILE)
    return _host_text(unrendered, 'both', source)


def _plan(target):
    """Inspect a notebook and return the reviewed add-host plan without writing."""
    from . import __version__

    root = _safe(Path(target).absolute())
    if not root.is_dir() or not _safe(root / '.git').is_dir():
        raise ToolError(3, 'Notebook add-host requires its independent Git repository root')
    if (root / '.novel-creator').exists():
        raise ToolError(3, 'Legacy novels stay Codex-only; notebook add-host converts only story notebooks')
    git = _git_runner(root)
    if Path(os.fsdecode(git('rev-parse', '--show-toplevel')).strip()).resolve() != root:
        raise ToolError(3, 'Select the notebook repository root, not a nested folder')
    head = git('rev-parse', '--verify', 'HEAD').decode('ascii').strip()
    # Reject bare/shared-index redirects as well as a .git file/worktree redirect.
    if Path(os.fsdecode(git('rev-parse', '--absolute-git-dir')).strip()).resolve() != root / '.git':
        raise ToolError(3, 'Notebook Git directory must be local to its selected root')
    before = {}
    input_identities = {}

    def read(relative, *, required=False):
        path = _safe(root / relative)
        if path.exists() and not path.is_file():
            raise ToolError(3, 'Notebook resource is not a regular file: ' + relative)
        if path.exists():
            identity = path.stat()
            if identity.st_nlink != 1:
                raise ToolError(3, 'Notebook resource must not be hard-linked: ' + relative)
            input_identities[relative] = (identity.st_dev, identity.st_ino)
        raw = path.read_bytes() if path.exists() else None
        if required and raw is None:
            raise ToolError(3, 'Required notebook resource is missing: ' + relative)
        before[relative] = raw
        return raw

    read('.git/index', required=True)
    project_raw = read('notebook/project.md', required=True)
    try:
        envelope = re.match(r'\A(?P<fence>```|~~~)json\r?\n(?P<metadata>.*?)\r?\n(?P=fence)(?:\r?\n|\Z)',
                            project_raw.decode('utf-8'), re.S)
        if envelope is None:
            raise ValueError('Project metadata must start with a matching JSON fence')
        metadata = json.loads(envelope['metadata'])
        valid = (metadata.get('format') == 'novel-notebook' and metadata.get('version') == 1
                 and metadata.get('kind') == 'project' and metadata.get('id') == 'project'
                 and metadata.get('language') in ('en', 'is'))
    except (UnicodeError, ValueError, IndexError, AttributeError):
        valid = False
    if not valid:
        raise ToolError(3, 'Notebook add-host requires an identifiable format-1 project; existing files were preserved')

    marker_raw = read(_INTEGRATION)
    already_current = False
    if marker_raw is None:
        source = 'project'
        # The integration marker added below closes `notebook update`, the only
        # tool that installs missing focused methods in an original-layout book.
        # Its AGENTS.md routing/section append, which any customized AGENTS.md
        # triggers, does not block: only pending skill or workflow work does.
        try:
            pending = [change for change in update(root)['data']['changes']  # read-only preview
                       if change['path'] != 'AGENTS.md']
        except ToolError:
            pending = []  # e.g. customized instructions; add-host checks its own inputs
        if pending:
            raise ToolError(3, 'This notebook has a pending focused-method update. Run '
                               '`novel-creator notebook update --path <notebook path>`, review and apply it, '
                               'checkpoint the result, then preview add-host again; after Claude Code is '
                               'added, notebook update no longer applies to this book')
    else:
        try:
            marker = json.loads(_text(marker_raw, _INTEGRATION))
        except (ValueError, RecursionError):
            marker = None
        if not (isinstance(marker, dict) and set(marker) == {'version', 'host', 'skill_source'}
                and type(marker['version']) is int and marker['version'] == 1):
            marker = None
        if marker is not None and marker['host'] == 'codex' and marker['skill_source'] == 'plugin':
            source = 'plugin'
        elif (marker is not None and marker['host'] == 'both'
              and marker['skill_source'] in ('project', 'plugin')):
            source, already_current = marker['skill_source'], True
        else:
            raise ToolError(3, 'Notebook add-host supports only Codex notebook layouts; '
                               'Claude-only, unknown or invalid integration markers are refused. '
                               'A Claude-only notebook cannot add Codex with this command; restore an '
                               'invalid marker from Git history, then preview again')

    desired = {}
    if not already_current:
        agents = read('AGENTS.md', required=True)
        # Plugin-source AGENTS.md is passed through unreversed and without a
        # round-trip check: _host_text's Claude branch rewrites the rendered
        # `$novel-creator:novel-x` invocations to `/novel-creator:novel-x`.
        desired['CLAUDE.md'] = _claude_instructions(_text(agents, 'AGENTS.md'), source)
        skills = _safe(root / '.agents/skills')
        if source == 'project' and skills.is_dir():
            for entry in sorted(skills.iterdir(), key=lambda p: p.name):
                if re.fullmatch(r'novel-[a-z-]+', entry.name) and _safe(entry).is_dir():
                    relative = f'.agents/skills/{entry.name}/SKILL.md'
                    raw = read(relative)
                    if raw is not None:
                        desired[f'.claude/skills/{entry.name}/SKILL.md'] = _host_text(
                            _text(raw, relative), 'claude', 'project').encode('utf-8')
        for agent in _AGENTS:
            relative = f'.codex/agents/{agent}.toml'
            raw = read(relative)
            if raw is not None:
                try:
                    raw = raw.replace(b'\r\n', b'\n')
                    definition = tomllib.loads(raw.decode('utf-8'))
                    if not all(isinstance(definition.get(key), str)
                               for key in ('description', 'developer_instructions')):
                        raise TypeError('Agent definition needs description and developer_instructions')
                    path, markdown = _claude_agent(raw, agent, source)
                except (tomllib.TOMLDecodeError, UnicodeError, KeyError, TypeError) as error:
                    raise ToolError(3, 'Codex agent definition cannot be converted: ' + relative) from error
                desired[path] = markdown
        workflows = _safe(root / '.novel-notebook/workflows')
        if workflows.is_dir():
            for entry in sorted(workflows.iterdir(), key=lambda p: p.name):
                if entry.suffix == '.md':
                    relative = '.novel-notebook/workflows/' + entry.name
                    current = _text(read(relative, required=True), relative)
                    desired[relative] = _both_workflow(relative, current, source).encode('utf-8')
        desired[_INTEGRATION] = (json.dumps({'version': 1, 'host': 'both', 'skill_source': source},
                                            indent=2) + '\n').encode('utf-8')

    changes = []
    replacement_identities = {}
    for relative in sorted(desired, key=lambda name: (name == _INTEGRATION, name)):
        raw = desired[relative]
        original = before[relative] if relative in before else read(relative)
        if original is None:
            changes.append({'path': relative, 'action': 'add'})
        elif original.replace(b'\r\n', b'\n') == raw:
            continue
        elif relative == _INTEGRATION or relative.startswith('.novel-notebook/workflows/'):
            replacement_identities[relative] = input_identities[relative]
            changes.append({'path': relative, 'action': 'replace'})
        else:
            raise ToolError(3, 'Existing Claude Code resource differs from the converted resource; '
                               'reconcile it manually: ' + relative)
    # Validate links against actual existing files plus the complete planned set.
    # Resources are data; never run notebook-controlled code to inspect a project.
    for relative, raw in desired.items():
        for link in re.findall(r'\]\(([^)#]+)(?:#[^)]*)?\)', raw.decode('utf-8')):
            if re.match(r'^[a-zA-Z][a-zA-Z0-9+.-]*:', link):
                continue
            destination = (root / relative).parent.joinpath(link).resolve()
            if not destination.is_relative_to(root):
                raise ToolError(3, 'Notebook resource link leaves the project: ' + relative)
            linked = destination.relative_to(root).as_posix()
            if linked not in desired:
                skill = re.fullmatch(r'\.claude/skills/(novel-[a-z-]+)/SKILL\.md', linked)
                if skill and read(linked) is None:
                    raise ToolError(3, f"Notebook's Codex skill .agents/skills/{skill[1]} is missing; "
                                       f'{relative} would link to it. Restore it before adding Claude Code.')
                read(linked, required=True)
    fragment = files('novel_creator.claude').joinpath(*_FRAGMENT).read_bytes()
    binding = {'command': 'notebook add-host', 'host': 'both', 'skill_source': source,
               'root': str(root), 'version': __version__, 'head': head,
               'root_identity': (root.stat().st_dev, root.stat().st_ino),
               'git_identity': ((root / '.git').stat().st_dev, (root / '.git').stat().st_ino),
               'input_identities': input_identities,
               'inputs': {name: None if raw is None else hashlib.sha256(raw).hexdigest()
                          for name, raw in sorted(before.items())},
               'replacement_identities': replacement_identities,
               'outputs': {name: hashlib.sha256(raw).hexdigest() for name, raw in sorted(desired.items())},
               'package': {'claude/' + '/'.join(_FRAGMENT): hashlib.sha256(fragment).hexdigest()}}
    digest = hashlib.sha256(json.dumps(binding, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    return _Plan(root, head, source, already_current, desired, changes, before,
                 input_identities, replacement_identities, digest)


def add_host(target, host='claude', *, apply=False, preview_id=None, expected_head=None):
    """Preview, or explicitly apply, adding Claude Code to a Codex notebook as a `both` layout."""
    from . import __version__

    if host != 'claude':
        raise ToolError(2, 'Notebook add-host currently supports only the claude host')
    if apply != (preview_id is not None and expected_head is not None):
        raise ToolError(2, 'Notebook apply requires --apply, --preview and --expected-head together')
    if not apply and (preview_id is not None or expected_head is not None):
        raise ToolError(2, 'Notebook preview does not accept application arguments')
    plan = _plan(target)
    if plan.already_current:
        next_action = 'This notebook already supports Codex and Claude Code; nothing to apply.'
    else:
        next_action = ('Review these Claude Code resource additions and both-host workflow renderings, '
                       'then explicitly apply this preview. Codex files, story files, staging and '
                       'commits are not changed.')
    data = {'ready': False, 'novel_path': str(plan.root), 'format': 'novel-notebook', 'host': 'both',
            'skill_source': plan.source, 'target_version': __version__, 'reviewed_head': plan.head,
            'preview_id': plan.preview_id, 'changes': plan.changes,
            'already_current': plan.already_current, 'applied': False, 'next_action': next_action}
    if not apply:
        return {'ok': True, 'data': data}
    if expected_head != plan.head or preview_id != plan.preview_id:
        raise ToolError(3, 'Notebook add-host preview is stale; take and review a fresh preview before applying')
    git = _git_runner(plan.root)

    def check_git_state():
        if git('rev-parse', '--verify', 'HEAD').decode('ascii').strip() != plan.head:
            raise ToolError(3, 'Notebook HEAD changed during add-host; preserve added resources and take a fresh preview')
        index = _safe(plan.root / '.git/index')
        identity = index.stat()
        if (identity.st_nlink != 1 or (identity.st_dev, identity.st_ino) != plan.input_identities['.git/index']
                or index.read_bytes() != plan.before['.git/index']):
            raise ToolError(3, 'Notebook index changed during add-host; preserve staging and take a fresh preview')

    written = []
    try:
        # The plan orders the integration marker last, so an interrupted apply
        # leaves a Codex marker and a fresh preview lists only the remaining work.
        for change in plan.changes:
            _write_change(plan, change, check_git_state)
            written.append(change['path'])
    except (OSError, ToolError) as error:
        raise ToolError(5, 'Notebook add-host is partial; preserve completed resources and custom files, '
                           'take a fresh preview and explicitly apply the remaining changes',
                        data={'ready': False, 'partial': True, 'written_paths': written,
                              'novel_path': str(plan.root)}) from error
    if plan.changes:
        next_action = ('Claude Code resources are installed as uncommitted changes. Review and checkpoint '
                       'them with your usual scoped Git workflow, then open this folder in Claude Code and '
                       'reopen/reload it in Codex to refresh skill discovery. No story files, staging or '
                       'commits were changed.')
        if plan.source == 'plugin':
            next_action += (' This book takes its skills from the plugin: enable the matching '
                            '`novel-creator` Claude Code plugin before using them in Claude Code.')
    data.update(ready=True, applied=True, next_action=next_action)
    return {'ok': True, 'data': data}


# Deliberately mirrors notebook.update's apply path; apply any safety fix to both.
def _write_change(plan, change, check_git_state):
    """Add one file exclusively, or atomically replace one after identity/content re-checks."""
    relative = change['path']
    path = _safe(plan.root / relative)
    path.parent.mkdir(parents=True, exist_ok=True)
    _safe(path)
    check_git_state()
    raw = plan.desired[relative]
    if change['action'] == 'add':
        with path.open('xb') as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        return

    def check_original():
        _safe(path)
        with path.open('rb') as stream:
            opened = os.fstat(stream.fileno())
            current = path.stat()
            if (not stat.S_ISREG(opened.st_mode) or opened.st_nlink != 1
                    or (opened.st_dev, opened.st_ino) != plan.replacement_identities[relative]
                    or (current.st_dev, current.st_ino) != (opened.st_dev, opened.st_ino)):
                raise ToolError(3, 'Notebook resource changed identity during add-host: ' + relative)
            if stream.read() != plan.before[relative]:
                raise ToolError(3, 'Notebook resource changed during add-host: ' + relative)
            return opened

    original_stat = check_original()
    descriptor, temporary_name = tempfile.mkstemp(prefix='.novel-add-host-', dir=path.parent)
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, 'wb') as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        temporary.chmod(stat.S_IMODE(original_stat.st_mode))
        _safe(temporary)
        check_git_state()
        check_original()
        os.replace(temporary, path)
    finally:
        _safe(temporary)
        temporary.unlink(missing_ok=True)
