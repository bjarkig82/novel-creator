"""Validate saved audiobook scripts and explicitly mark chapters ready."""

from dataclasses import dataclass, replace
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
from urllib.parse import unquote

from . import audiobook_audio, audiobook_project, audiobook_settings, records, storage
from .cli import ToolError


_DIRECTORY = PurePosixPath('audiobook-scripts')
_CHAPTERS = _DIRECTORY / 'chapters'
_CAST = _DIRECTORY / 'cast.md'
_SAMPLE = _DIRECTORY / 'sample.md'
_SCRIPT_FORMAT = 'novel-audiobook-script'
_CAST_FORMAT = 'novel-audiobook-cast'
_ROLE_ID = re.compile(r'[a-z][a-z0-9-]*')
_FENCE = re.compile(r'(`{3,}|~{3,})[ \t]*([^ \t].*?)?[ \t]*')
_ATTRIBUTIONS = ('confirmed', 'pending', 'accepted-fallback')
_BOM = b'\xef\xbb\xbf'


@dataclass(frozen=True)
class CastRole:
    name: str
    voice: str | None
    direction: str | None
    character_ref: str | None


@dataclass(frozen=True)
class Passage:
    role_id: str
    text: str
    cue: str | None
    attribution: str


@dataclass(frozen=True)
class Script:
    path: Path
    status: str
    passages: tuple[Passage, ...]
    cast: dict[str, CastRole]

    @property
    def pending(self):
        """One-based positions of passages with attribution to review."""
        return tuple(index for index, passage in enumerate(self.passages, 1)
                     if passage.attribution == 'pending')


@dataclass(frozen=True)
class _Source:
    reference: str
    chapter_id: str | None

    @property
    def script_path(self):
        if self.chapter_id is not None:
            return _CHAPTERS / (self.chapter_id + '.md')
        return _CHAPTERS.joinpath(*PurePosixPath(self.reference).parts[1:])


@dataclass(frozen=True)
class _Fence:
    delimiter: str
    language: str
    body: str
    end: int


def _newlines(text):
    return text.replace('\r\n', '\n').replace('\r', '\n')


def source_digest(prepared_text):
    """Hash the UTF-8, LF-normalized text returned by audiobook preparation."""
    return hashlib.sha256(_newlines(prepared_text).encode('utf-8')).hexdigest()


def _chapter_location(root, reference):
    """Return the ordinary chapter's path and physical identity, if present."""
    path = audiobook_project.guard_path(root / reference)
    try:
        info = path.lstat()
    except FileNotFoundError:
        return reference, None
    except OSError:
        raise ToolError(3, 'Could not inspect the selected chapter.') from None
    try:
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or not info.st_ino:
            raise ToolError(3, 'Audiobook chapters must be identifiable ordinary local files with one link.')
        if os.name == 'nt':
            # Windows resolves the actual on-disk spelling, including 8.3 aliases.
            canonical = path.resolve(strict=True).relative_to(root.resolve(strict=True))
            if not canonical.parts or os.path.normcase(canonical.parts[0]) != 'manuscript':
                raise ToolError(3, 'The selected chapter must resolve inside manuscript/.')
            reference = PurePosixPath('manuscript', *canonical.parts[1:]).as_posix()
        return reference, (info.st_dev, info.st_ino)
    except (OSError, ValueError):
        raise ToolError(3, 'Could not resolve the selected chapter inside the book.') from None


def _notebook_source(root, reference, identity):
    from .audiobook import _chapter_path, _read_utf8

    index = _read_utf8(root / 'manuscript/index.md', 'The notebook manuscript index')
    parser = audiobook_audio._markdown_parser().enable('table')
    tokens = parser.parse(index)
    if not any(token.type == 'table_open' for token in tokens):
        raise ToolError(2, 'Use a Markdown ownership table in the notebook manuscript index.')
    cells = []
    chapters = set()
    owners = {}
    by_identity = {}
    for token in tokens:
        if token.type == 'tr_open':
            cells = []
        elif token.type == 'inline':
            cells.append(token)
        elif token.type == 'tr_close' and len(cells) >= 4:
            kind = ''.join(child.content for child in cells[1].children
                           if child.type in ('text', 'code_inline')).strip().casefold()
            if kind not in ('chapter', 'kafli'):
                continue
            identifier = cells[0].content.strip().strip('`')
            links = [child.attrGet('href') for child in cells[3].children if child.type == 'link_open']
            if (not _ROLE_ID.fullmatch(identifier) or len(links) != 1
                    or any(char in links[0] for char in '#?:')):
                raise ToolError(2, 'A chapter in the notebook manuscript index has an invalid ID or owner link.')
            try:
                href = unquote(links[0], errors='strict').removeprefix('./')
                owner = _chapter_path('manuscript/' + href).as_posix()
            except (ToolError, ValueError):
                raise ToolError(2, 'Notebook chapter owner links must be relative manuscript paths.') from None
            owner, owner_identity = _chapter_location(root, owner)
            if identifier in chapters or owner in owners or owner_identity in by_identity:
                raise ToolError(2, 'Notebook chapter IDs and prose owners must be unique.')
            chapters.add(identifier)
            source = _Source(owner, identifier)
            owners[owner] = source
            if owner_identity is not None:
                by_identity[owner_identity] = source
    return by_identity.get(identity) or owners.get(reference)


def _source(root, reference, *, discovery=False):
    from .audiobook import _chapter_path

    reference = _chapter_path(reference).as_posix()
    if discovery:
        directory = audiobook_project.guard_path(root / _CHAPTERS)
        if not directory.exists():
            return None
        if not directory.is_dir():
            raise ToolError(3, 'The audiobook script chapter directory must be an ordinary local directory.')
    reference, identity = _chapter_location(root, reference)
    notebook = audiobook_project.guard_path(root / '.novel-notebook')
    if not notebook.is_dir():
        return _Source(reference, None)
    source = _notebook_source(root, reference, identity)
    if source is not None:
        return source
    if discovery:
        return None
    raise ToolError(2, 'The selected chapter must have a unique chapter entry in manuscript/index.md.')


def _ordinary_file(path):
    path = audiobook_project.guard_path(path)
    try:
        info = path.lstat()
    except FileNotFoundError:
        return None
    except OSError:
        raise ToolError(5, 'Could not inspect the audiobook production file.') from None
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise ToolError(3, 'Audiobook production files must be ordinary local files with one link.')
    return path


def find_script(root: Path, chapter_ref: str) -> Path | None:
    """Find the chapter script, returning None only if its canonical path is missing."""
    source = _source(root, chapter_ref, discovery=True)
    return _ordinary_file(root / source.script_path) if source else None


def _read_file(path):
    try:
        raw, info = audiobook_project._read_controlled(path)
        if info is None:
            raise ToolError(2, 'An audiobook production file is missing.')
        return raw, info, raw.decode('utf-8-sig')
    except UnicodeError:
        raise ToolError(2, 'Audiobook production files must contain UTF-8 text.') from None
    except OSError:
        raise ToolError(5, 'Could not read an audiobook production file.') from None


def _next_fence(lines, start):
    match = _FENCE.fullmatch(lines[start])
    if not match:
        raise ToolError(2, 'Expected an audiobook JSON or spoken fence.')
    delimiter = match[1]
    for index in range(start + 1, len(lines)):
        if lines[index].rstrip(' \t') == delimiter:
            return _Fence(delimiter, match[2] or '', '\n'.join(lines[start + 1:index]), index + 1)
    raise ToolError(2, 'Close each audiobook fence with its matching delimiter.')


def _json(fence):
    if fence.language != 'json':
        raise ToolError(2, 'Expected a fenced JSON audiobook metadata object.')
    try:
        value = records.loads(fence.body)
    except (ValueError, RecursionError):
        raise ToolError(2, 'Invalid audiobook JSON metadata.') from None
    if not isinstance(value, dict):
        raise ToolError(2, 'Audiobook JSON metadata must be an object.')
    return value


def _version(metadata, format_name):
    return metadata.get('format') == format_name and type(metadata.get('version')) is int and metadata['version'] == 1


def _text(value):
    return isinstance(value, str) and bool(value.strip()) and value.isprintable()


def _optional_text(value):
    return value is None or _text(value)


def _load_cast(root):
    _, _, text = _read_file(root / _CAST)
    lines = _newlines(text).split('\n')
    metadata = []
    index = 0
    while index < len(lines):
        if _FENCE.fullmatch(lines[index]):
            fence = _next_fence(lines, index)
            if fence.language == 'json':
                metadata.append(_json(fence))
            index = fence.end
        else:
            index += 1
    if len(metadata) != 1 or set(metadata[0]) != {'format', 'version', 'roles'} or not _version(metadata[0], _CAST_FORMAT):
        raise ToolError(2, 'The audiobook cast guide requires one version-1 cast JSON fence.')
    roles = metadata[0]['roles']
    if not isinstance(roles, dict) or 'narrator' not in roles:
        raise ToolError(2, 'The audiobook cast guide must define a narrator role.')
    cast = {}
    for role_id, role in roles.items():
        if (not _ROLE_ID.fullmatch(role_id) or not isinstance(role, dict)
                or set(role) - {'name', 'voice', 'direction', 'character_ref'}
                or not _text(role.get('name')) or not _optional_text(role.get('direction'))
                or not _optional_text(role.get('character_ref'))):
            raise ToolError(2, 'Invalid role metadata in the audiobook cast guide.')
        voice = role.get('voice')
        if voice is not None and voice not in audiobook_settings.VOICES:
            raise ToolError(2, 'Unsupported voice in the audiobook cast guide. See audiobook generate --help.')
        cast[role_id] = CastRole(role['name'], voice, role.get('direction'), role.get('character_ref'))
    return cast


def _same_chapter(root, first, second):
    if first == second:
        return True
    _, first_identity = _chapter_location(root, first)
    _, second_identity = _chapter_location(root, second)
    return first_identity is not None and first_identity == second_identity


def _source_span(root, metadata, source, prepared, *, sample):
    required = {'format', 'version', 'kind', 'chapter_ref', 'source_sha256', 'status'}
    if sample:
        required.add('excerpt')
    if (not required <= metadata.keys() or set(metadata) - required - {'chapter_id'}
            or not _version(metadata, _SCRIPT_FORMAT)
            or metadata['kind'] != ('sample' if sample else 'chapter')
            or metadata['status'] not in ('draft', 'ready')):
        raise ToolError(2, 'Invalid version-1 audiobook script metadata.')
    from .audiobook import _chapter_path

    old_ref = metadata['chapter_ref']
    if not isinstance(old_ref, str):
        raise ToolError(2, 'Invalid source chapter reference in the audiobook script.')
    _chapter_path(old_ref)
    if metadata.get('chapter_id') != source.chapter_id or (
            source.chapter_id is None and not _same_chapter(root, old_ref, source.reference)):
        raise ToolError(2, 'The audiobook script belongs to a different source chapter. Relink it explicitly.')
    digest = metadata['source_sha256']
    if not isinstance(digest, str) or not re.fullmatch(r'[0-9a-f]{64}', digest):
        raise ToolError(2, 'Invalid prepared source SHA-256 in the audiobook script.')
    if digest != source_digest(prepared):
        raise ToolError(2, 'The audiobook script is stale. Refresh it against the saved chapter and review it again.')
    if not sample:
        return prepared
    if metadata['status'] != 'draft':
        raise ToolError(2, 'An audiobook sample must remain a draft.')
    excerpt = metadata['excerpt']
    if (not isinstance(excerpt, dict) or set(excerpt) != {'start', 'end'}
            or any(type(offset) is not int for offset in excerpt.values())
            or not 0 <= excerpt['start'] < excerpt['end'] <= len(prepared)):
        raise ToolError(2, 'The audiobook sample requires a valid prepared source excerpt.')
    start, end = excerpt['start'], excerpt['end']
    if not _boundary(prepared, start) or not _boundary(prepared, end):
        raise ToolError(2, 'Audiobook sample offsets must preserve whole words and attached punctuation.')
    return prepared[start:end]


def _skip_blank(lines, start):
    while start < len(lines) and not lines[start].strip():
        start += 1
    return start


def _passages(lines, start, cast):
    passages = []
    index = _skip_blank(lines, start)
    while index < len(lines):
        metadata = _next_fence(lines, index)
        role = _json(metadata)
        if not {'role_id', 'attribution'} <= role.keys() or set(role) - {'role_id', 'attribution', 'cue'}:
            raise ToolError(2, 'Invalid audiobook passage metadata.')
        role_id = role['role_id']
        if not isinstance(role_id, str) or role_id not in cast:
            raise ToolError(2, 'An audiobook passage uses a role absent from the cast guide.')
        attribution = role['attribution']
        if attribution not in _ATTRIBUTIONS or (attribution != 'confirmed' and role_id != 'narrator'):
            raise ToolError(2, 'Invalid attribution state. Pending and accepted fallback passages use narrator.')
        cue = role.get('cue')
        if not _optional_text(cue):
            raise ToolError(2, 'An audiobook passage cue must be a nonempty single line.')
        spoken_index = _skip_blank(lines, metadata.end)
        if spoken_index == len(lines):
            raise ToolError(2, 'An audiobook passage is missing its spoken fence.')
        spoken = _next_fence(lines, spoken_index)
        if spoken.language != 'spoken' or not spoken.body.strip():
            raise ToolError(2, 'Each audiobook passage requires a nonempty spoken fence.')
        passages.append(Passage(role_id, spoken.body.strip(), cue, attribution))
        index = _skip_blank(lines, spoken.end)
    return tuple(passages)


def _boundary(text, offset):
    return offset in (0, len(text)) or text[offset - 1].isspace() or text[offset].isspace()


def _covered_passage_spans(passages, expected):
    offset = 0
    for passage in passages:
        while offset < len(expected) and expected[offset].isspace():
            offset += 1
        if not expected.startswith(passage.text, offset):
            break
        start = offset
        offset += len(passage.text)
        if not _boundary(expected, offset):
            raise ToolError(2, 'Passages must cover whole words and their attached punctuation.')
        yield start, offset
    else:
        if passages and not expected[offset:].strip():
            return
    raise ToolError(2, 'The audiobook passages must cover the prepared source exactly once and in order.')


def _require_coverage(passages, expected):
    for _ in _covered_passage_spans(passages, expected):
        pass


def omit_scene_headings(script, prepared, headings):
    """Remove exact source ranges from an already validated chapter for rendering."""
    if not headings:
        return script
    passages = []
    index = 0
    spans = _covered_passage_spans(script.passages, prepared)
    for passage, (start, end) in zip(script.passages, spans, strict=True):
        retained = []
        cursor = start
        while index < len(headings):
            first, last = headings[index]
            if first >= end:
                break
            if last > cursor:
                retained.append(prepared[cursor:max(first, cursor)])
                cursor = min(last, end)
            if last > end:
                break  # The next passage may also contain part of this heading.
            index += 1
        retained.append(prepared[cursor:end])
        text = ''.join(retained).strip()
        if text:
            passages.append(replace(passage, text=text))
    return replace(script, passages=tuple(passages))


def _validated(root, path, source, prepared, raw_text, *, sample=False):
    lines = _newlines(raw_text).split('\n')
    header = _next_fence(lines, _skip_blank(lines, 0)) if raw_text.strip() else None
    if header is None:
        raise ToolError(2, 'The audiobook script is empty.')
    metadata = _json(header)
    expected = _source_span(root, metadata, source, _newlines(prepared), sample=sample)
    cast = _load_cast(root)
    passages = _passages(lines, header.end, cast)
    _require_coverage(passages, expected)
    for position, passage in enumerate(passages, 1):
        audiobook_audio.validate_script_passage(passage.text, position)
    script = Script(path, metadata['status'], passages, cast)
    if script.status == 'ready' and script.pending:
        raise ToolError(2, 'A ready audiobook script cannot have pending attribution.')
    return script, metadata, header


def load_script(root: Path, chapter_ref: str, prepared_text: str, *, require_ready: bool = True) -> Script | None:
    """Read a script and current cast against the supplied prepared manuscript."""
    source = _source(root, chapter_ref, discovery=True)
    path = _ordinary_file(root / source.script_path) if source else None
    if path is None:
        return None
    _, _, text = _read_file(path)
    script, _, _ = _validated(root, path, source, prepared_text, text)
    if require_ready and script.status != 'ready':
        raise ToolError(2, 'The audiobook script is a draft. Review it and run audiobook script mark-ready.')
    return script


def load_sample(root: Path, chapter_ref: str, prepared_text: str) -> Script:
    source = _source(root, chapter_ref)
    path = root / _SAMPLE
    _, _, text = _read_file(path)
    return _validated(root, path, source, prepared_text, text, sample=True)[0]


def _prepare(root, reference):
    from .audiobook import _read_utf8

    markdown = _read_utf8(root / reference, 'The selected chapter')
    prepared = audiobook_audio.prepare_text(markdown)
    if not prepared.strip():
        raise ToolError(2, 'The selected chapter has no readable text to narrate.')
    return prepared


def _ready_bytes(original, text, header, metadata):
    # Preserve BOM and all bytes outside the metadata object, including spoken fences.
    lines = re.split(r'(?<=\n)|(?<=\r)(?!\n)', text)
    opening = _skip_blank([line.rstrip('\r\n') for line in lines], 0)
    eol = lines[opening][len(lines[opening].rstrip('\r\n')):]
    ready = json.dumps({**metadata, 'status': 'ready'}, ensure_ascii=True, indent=2).replace('\n', eol)
    body = ''.join(lines[:opening + 1]) + ready + eol + ''.join(lines[header.end - 1:])
    return (_BOM if original.startswith(_BOM) else b'') + body.encode('utf-8')


def _mark_ready(root, path, source, prepared, script, metadata, header, original, info, text):
    if script.pending:
        raise ToolError(2, 'Resolve or accept pending attribution before marking the audiobook script ready.',
                        data={'pending_passages': list(script.pending)})
    if script.status == 'ready':
        return False
    updated = _ready_bytes(original, text, header, metadata)
    try:
        # Recheck the inputs before publishing. The guarded replacement also
        # compares script bytes and file identity after writing its temporary.
        if (_source(root, source.reference) != source
                or source_digest(_prepare(root, source.reference)) != source_digest(prepared)
                or _load_cast(root) != script.cast):
            raise ToolError(3, 'The audiobook source or cast changed before saving. Check the script again.')
        audiobook_project._replace(path, updated, original, info, label='audiobook script')
    except OSError:
        raise ToolError(5, 'Could not save audiobook readiness. Check the script file and permissions.') from None
    try:
        storage.fsync_directory(path.parent)
    except OSError:
        raise ToolError(5, 'The script was marked ready, but the directory sync failed. Durability is uncertain.',
                        data={'path': path.relative_to(root).as_posix(), 'status': 'ready',
                              'changed': True, 'durability_confirmed': False}) from None
    return True


def script_command(novel, chapter_ref, *, book_format=None, action, sample=False):
    """Inspect a script or its exact source, or explicitly change readiness."""
    if sample and action != 'check':
        raise ToolError(2, 'An audiobook sample can only be checked as a draft.')
    root = audiobook_project.book_root(novel, book_format)
    try:
        source = _source(root, chapter_ref)
        prepared = _prepare(root, source.reference)
        relative = _SAMPLE if sample else source.script_path
        result = {'chapter': source.reference, 'chapter_id': source.chapter_id,
                  'path': relative.as_posix()}
        if action == 'source':
            return {**result, 'prepared_text': prepared, 'source_sha256': source_digest(prepared),
                    'sample_path': _SAMPLE.as_posix(), 'cast_path': _CAST.as_posix()}
        path = root / relative
        if _ordinary_file(path) is None:
            raise ToolError(2, 'The selected audiobook script is missing.')
        original, info, text = _read_file(path)
        script, metadata, header = _validated(root, path, source, prepared, text, sample=sample)
        changed = action == 'mark-ready' and _mark_ready(
            root, path, source, prepared, script, metadata, header, original, info, text)
        return {**result, 'status': 'ready' if changed else script.status,
                'kind': 'sample' if sample else 'chapter', 'changed': changed,
                'pending_passages': list(script.pending), 'passage_count': len(script.passages)}
    except ToolError as error:
        error.affected_refs = [chapter_ref]
        raise
