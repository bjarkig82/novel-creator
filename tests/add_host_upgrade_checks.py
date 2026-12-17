"""Public previous-release notebooks gaining Claude Code via `notebook add-host`.

Disposable books only: frozen public initializers create notebooks, and the
installed candidate CLI previews, refuses and applies add-host on them.
"""
import json
import os
import re

try:
    from tests.verify_plugin_install import require, run, snapshot
    from tests.session_guidance_checks import check_links
except ModuleNotFoundError:
    from verify_plugin_install import require, run, snapshot
    from session_guidance_checks import check_links

CUSTOM = b'\n## Writer directions\nPreserve this custom writer direction in both hosts.\n'
MARKER = '.novel-notebook/integration.json'
UNCHANGED = ('AGENTS.md', '.agents/', '.codex/', 'notebook/')


def _changed(before, after):
    return {name for name in before.keys() | after.keys() if before.get(name) != after.get(name)}


def _git_state(book, env, scratch):
    """Raw index bytes and HEAD: staging and history must survive every step."""
    return ((book / '.git/index').read_bytes(),
            run(['git', '-C', book, 'rev-parse', 'HEAD'], env=env, cwd=scratch))


def _refused(command, book, env, scratch, message, expect):
    """Exit-3 refusal for the expected reason, reported as JSON, with no project bytes changed."""
    state, git_state = snapshot(book), _git_state(book, env, scratch)
    result = json.loads(run(command, env=env, cwd=scratch, expected_exit=3))
    require(not result['ok'] and snapshot(book) == state and _git_state(book, env, scratch) == git_state,
            message)
    require(expect in result['error']['message'], message + ': ' + result['error']['message'])
    return result


def _writer_state(book, env, scratch):
    """Story content plus staged and unstaged writer bytes that no step may touch."""
    (book / 'notebook/writer-preserved.md').write_bytes(b'Accepted writer text.\n')
    staged = book / 'writer-staging.txt'
    staged.write_bytes(b'Staged writer version\n')
    run(['git', '-C', book, 'add', '--', staged.name], env=env, cwd=scratch)
    staged.write_bytes(b'Unstaged writer version\n')


def _local_links(book, relatives):
    """Every local Markdown link in these files resolves to a file inside the book."""
    for relative in relatives:
        path = book / relative
        for link in re.findall(r'\]\(([^)#]+)(?:#[^)]*)?\)', path.read_text(encoding='utf-8')):
            if not re.match(r'^[a-zA-Z][a-zA-Z0-9+.-]*:', link):
                target = (path.parent / link).resolve()
                require(target.is_relative_to(book.resolve()) and target.is_file(),
                        'Unresolved add-host link: ' + relative + ' -> ' + link)


def _probe_refusals(add_host, book, env, scratch):
    """Customized CLAUDE.md, hard-linked inputs and a stale preview fail safely."""
    claude = book / 'CLAUDE.md'
    claude.write_bytes(b'# Writer-owned Claude notes\nKeep these exact bytes.\n')
    _refused([*add_host, '--json'], book, env, scratch, 'Customized CLAUDE.md was changed',
             'differs from the converted resource')
    require(claude.read_bytes() == b'# Writer-owned Claude notes\nKeep these exact bytes.\n',
            'Customized CLAUDE.md bytes changed')
    claude.unlink()
    agents = book / 'AGENTS.md'
    original = agents.read_bytes()
    outside = scratch / (book.name + '-agents-hardlink.md')
    outside.write_bytes(original)
    agents.unlink()
    try:
        # Hard links need no Windows developer-mode symlink privilege.
        os.link(outside, agents)
        _refused([*add_host, '--json'], book, env, scratch, 'Hard-linked AGENTS.md was followed',
                 'hard-linked')
        require(outside.read_bytes() == original, 'Refusal changed linked outside bytes')
    finally:
        agents.unlink(missing_ok=True)
        agents.write_bytes(original)
    review = json.loads(run([*add_host, '--json'], env=env, cwd=scratch))['data']
    require(review['changes'] and not review['already_current'], 'Add-host preview listed no work')
    unrelated = book / 'unrelated-after-preview.txt'
    unrelated.write_bytes(b'Committed after the reviewed preview.\n')
    run(['git', '-C', book, 'add', '--', unrelated.name], env=env, cwd=scratch)
    run(['git', '-C', book, 'commit', '-q', '-m', 'Unrelated writer commit', '--', unrelated.name],
        env=env, cwd=scratch)
    require(run(['git', '-C', book, 'rev-parse', 'HEAD'], env=env, cwd=scratch).strip() !=
            review['reviewed_head'], 'Stale-preview commit did not move HEAD')
    _refused([*add_host, '--apply', '--preview', review['preview_id'], '--expected-head',
              review['reviewed_head'], '--json'], book, env, scratch, 'Stale add-host apply changed files',
             'stale')
    require(not (book / 'CLAUDE.md').exists(), 'Stale add-host apply converted the book')


def _pending_skill_refused(add_host, book, env, scratch):
    """A real pending skill update still blocks an original-layout book, unchanged."""
    skill = book / '.agents/skills/novel-clarify/SKILL.md'
    original = skill.read_bytes()
    skill.unlink()
    try:
        _refused([*add_host, '--json'], book, env, scratch, 'Pending skill update was bypassed',
                 'pending focused-method update')
    finally:
        skill.write_bytes(original)


def _append_only_pending(update, book, env, scratch):
    """Customized instructions leave exactly the AGENTS.md routing append pending."""
    state, git_state = snapshot(book), _git_state(book, env, scratch)
    review = json.loads(run(update, env=env, cwd=scratch))['data']
    require(snapshot(book) == state and _git_state(book, env, scratch) == git_state,
            'Focused update preview changed files')
    require(review['changes'] == [{'path': 'AGENTS.md', 'action': 'append'}] and not review['already_current'],
            f'Expected exactly the AGENTS.md append pending: {review["changes"]}')
    return True


def _check_converted(book, fresh, source, before, after):
    """Exact conversion inventory, init-equivalent Claude resources and preserved Codex bytes."""
    changed = _changed(before, after)
    allowed = {name for name in changed if name in ('CLAUDE.md', MARKER) or name.startswith('.claude/')
               or re.fullmatch(r'\.novel-notebook/workflows/[^/]+\.md', name)}
    require(changed == allowed and {'CLAUDE.md', MARKER} <= changed,
            f'Unexpected add-host changes: {sorted(changed - allowed)}')
    for name, digest in before.items():
        if name.startswith(UNCHANGED) or name not in allowed:
            require(after.get(name) == digest, 'Add-host changed preserved bytes: ' + name)
    agents = sorted(path.name for path in (book / '.claude/agents').glob('novel-*.md'))
    require(len(agents) == 6, f'Expected six Claude roles: {agents}')
    codex_skills = {path.name for path in (book / '.agents/skills').glob('novel-*')}
    claude_skills = {path.parent.name for path in (book / '.claude/skills').glob('novel-*/SKILL.md')}
    if source == 'project':
        require(codex_skills and claude_skills == codex_skills, 'Claude project skills incomplete')
    else:
        require(not codex_skills and not (book / '.claude/skills').exists(),
                'Plugin book gained project skills')
    require(json.loads((book / MARKER).read_text(encoding='utf-8')) ==
            {'version': 1, 'host': 'both', 'skill_source': source}, 'Wrong add-host integration marker')
    claude = (book / 'CLAUDE.md').read_bytes()
    require(CUSTOM.strip() in claude, 'CLAUDE.md lost the custom writer direction')
    # Unmodified resources convert exactly as the candidate renders a new `both` book.
    require(claude.replace(CUSTOM, b'', 1) == (fresh / 'CLAUDE.md').read_bytes(),
            'CLAUDE.md differs from new both-host rendering')
    expected = {name for name in snapshot(fresh)
                if name.startswith(('.claude/', '.novel-notebook/workflows/')) or name == MARKER}
    actual = {name for name in after
              if name.startswith(('.claude/', '.novel-notebook/workflows/')) or name == MARKER}
    require(actual == expected, f'Converted inventory differs: {sorted(actual ^ expected)}')
    for name in expected:
        require((book / name).read_bytes().replace(b'\r\n', b'\n') ==
                (fresh / name).read_bytes().replace(b'\r\n', b'\n'), 'Converted bytes differ: ' + name)
    check_links(book)
    workflows = [p.relative_to(book).as_posix() for p in (book / '.novel-notebook/workflows').glob('*.md')]
    skills = [p.relative_to(book).as_posix() for p in (book / '.claude').rglob('*.md')]
    _local_links(book, ['CLAUDE.md', 'AGENTS.md', *workflows, *skills])


def _init(command, book, language, host, source, env, scratch, message):
    created = json.loads(run([*command, 'notebook', 'init', book.name, '--path', book, '--language', language,
                              '--host', host, '--skill-source', source, '--json'], env=env, cwd=scratch))
    require(created.get('ok') and created['data']['ready'], message)


def _verify_codex(old, candidate, scratch, env, source, language, source_version):
    book = scratch / f'AddHost codex {source} {language}'
    fresh = scratch / ('New both ' + book.name)
    _init(old, book, language, 'codex', source, env, scratch, 'Previous Codex notebook not ready')
    _init(candidate, fresh, language, 'both', source, env, scratch, 'Candidate both-host notebook not ready')
    update = [*candidate, 'notebook', 'update', '--path', book, '--json']
    if source == 'project':
        # Original layout: resources are already current, so add-host is not blocked.
        state = snapshot(book)
        pending = json.loads(run(update, env=env, cwd=scratch))['data']
        require(pending['already_current'] and not pending['changes'] and snapshot(book) == state,
                f'Previous original-layout notebook has pending updates: {pending["changes"]}')
    else:
        _refused(update, book, env, scratch, 'Focused updater changed a marker notebook',
                 'integration layouts')
    add_host = [*candidate, 'notebook', 'add-host', 'claude', '--path', book]
    _probe_refusals(add_host, book, env, scratch)
    if source == 'project':
        _pending_skill_refused(add_host, book, env, scratch)
    agents = book / 'AGENTS.md'
    agents.write_bytes(agents.read_bytes() + CUSTOM)
    _writer_state(book, env, scratch)
    # The customized path converts directly; its pending AGENTS.md append does not block.
    append_pending = source == 'project' and _append_only_pending(update, book, env, scratch)
    before = snapshot(book)
    index, head = _git_state(book, env, scratch)
    review = json.loads(run([*add_host, '--json'], env=env, cwd=scratch))['data']
    require(snapshot(book) == before and _git_state(book, env, scratch) == (index, head),
            'Add-host preview changed project files')
    require(review['skill_source'] == source and review['changes'], 'Unexpected add-host preview')
    applied = json.loads(run([*add_host, '--apply', '--preview', review['preview_id'],
                              '--expected-head', review['reviewed_head'], '--json'],
                             env=env, cwd=scratch))['data']
    require(applied['applied'] and applied['ready'], 'Reviewed add-host was not applied')
    after = snapshot(book)
    _check_converted(book, fresh, source, before, after)
    require((book / 'AGENTS.md').read_bytes().endswith(CUSTOM), 'Add-host changed custom AGENTS.md')
    require(_git_state(book, env, scratch) == (index, head), 'Add-host changed raw staging or history')
    current = json.loads(run([*add_host, '--json'], env=env, cwd=scratch))['data']
    require(current['already_current'] and not current['changes'] and snapshot(book) == after,
            'Repeated add-host preview was not current')
    _refused(update, book, env, scratch, 'Focused updater changed a converted notebook',
             'integration layouts')
    retro = json.loads(run([*candidate, 'retro', 'issue', 'setup', '--novel', book, '--json'],
                           env=env, cwd=scratch))
    require(retro['ok'] and snapshot(book) == after, 'Issue setup preview failed on converted book')
    require(_git_state(book, env, scratch) == (index, head), 'Follow-on preview changed staging or history')
    return {'source_version': source_version, 'host': 'codex', 'skill_source': source,
            'language': language, 'focused_update_preview': (
                'already_current' if source == 'project' else 'refused_marker_layout'),
            'customized_agents_append_pending_not_blocking': append_pending,
            'pending_skill_update_refused': source == 'project',
            'add_host': 'applied_both', 'init_equivalent_claude_resources': True,
            'customized_claude_md_hardlink_and_stale_apply_refused': True,
            'story_custom_instructions_history_and_staging_preserved': True,
            'links_resolve': True, 'repeat_preview_already_current': True,
            'retro_issue_setup_preview': (
                'already_current' if retro['data'].get('already_current') else 'pending')}


def _verify_existing_both(old, candidate, scratch, env, source, language, source_version):
    """A previous-release `both` book is already current: nothing written, staged or committed."""
    book = scratch / f'AddHost both {source} {language}'
    _init(old, book, language, 'both', source, env, scratch, 'Previous both-host notebook not ready')
    for name in ('AGENTS.md', 'CLAUDE.md'):
        (book / name).write_bytes((book / name).read_bytes() + CUSTOM)
    _writer_state(book, env, scratch)
    before, git_state = snapshot(book), _git_state(book, env, scratch)
    command = [*candidate, 'notebook', 'add-host', 'claude', '--path', book, '--json']
    review = json.loads(run(command, env=env, cwd=scratch))['data']
    require(review['already_current'] and review['changes'] == [] and review['skill_source'] == source,
            f'Previous both-host notebook was not current: {review["changes"]}')
    require(snapshot(book) == before and _git_state(book, env, scratch) == git_state,
            'Add-host preview changed a current both-host notebook')
    return {'source_version': source_version, 'host': 'both', 'skill_source': source, 'language': language,
            'add_host': 'already_current_unchanged'}


def _verify_claude_only(old, candidate, scratch, env, source, language, source_version):
    book = scratch / f'AddHost claude {source} {language}'
    _init(old, book, language, 'claude', source, env, scratch, 'Previous Claude-only notebook not ready')
    _writer_state(book, env, scratch)
    _refused([*candidate, 'notebook', 'add-host', 'claude', '--path', book, '--json'], book, env, scratch,
             'Claude-only add-host refusal changed files', 'Claude-only')
    return {'source_version': source_version, 'host': 'claude', 'skill_source': source,
            'language': language, 'add_host': 'refused_unchanged'}


def verify_add_host_upgrade(python, old_product, old_cli, scratch, env, *, source_version):
    """Frozen public notebooks under the candidate CLI: Codex books gain Claude Code."""
    old = [python, '-I', '-B', '-c', old_cli, old_product]
    candidate = [python, '-I', '-B', '-m', 'novel_creator']
    cases = [_verify_codex(old, candidate, scratch, env, source, language, source_version)
             for source in ('project', 'plugin') for language in ('en', 'is')]
    for source, language in (('project', 'en'), ('plugin', 'is')):
        cases.append(_verify_existing_both(old, candidate, scratch, env, source, language, source_version))
        cases.append(_verify_claude_only(old, candidate, scratch, env, source, language, source_version))
    return cases
