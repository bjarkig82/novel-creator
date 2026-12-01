"""Book-local narration settings. Parse only the two named assignments."""
import json
import re

from .cli import ToolError
from .project_config import ProjectConfigError


# Realtime voices: https://developers.openai.com/api/docs/guides/realtime-conversations
VOICES = ('alloy', 'ash', 'ballad', 'coral', 'echo', 'sage', 'shimmer', 'verse', 'marin', 'cedar')
DEFAULT_VOICE = 'marin'
EXAMPLES = {
    'AUDIOBOOK_VOICE': (
        '# Narrator voice. The default is marin. See audiobook generate --help for supported voices.\n'
        '# AUDIOBOOK_VOICE=marin\n'
    ),
    'AUDIOBOOK_DIRECTION': (
        '# Optional delivery notes for the narrator.\n'
        '# AUDIOBOOK_DIRECTION="Read with quiet curiosity. Pause briefly after important observations."\n'
    ),
}
_ASSIGNMENT = re.compile(
    r'''([ \t]*AUDIOBOOK_(?:VOICE|DIRECTION)[ \t]*=[ \t]*)'''
    r'''("(?:[^"\\]|\\.)*"|'[^']*'|[^#"'\r\n]*?)([ \t]*(?:#.*)?)(\r?\n)?'''
)


def _lines(text):
    # Only LF/CRLF delimit assignments. Preserve all other bytes and final EOL.
    return re.findall(r'[^\n]*\n|[^\n]+$', text)


def _assignment(lines, key):
    found = None
    for index, line in enumerate(lines):
        if not re.match(rf'^[ \t]*(?:export[ \t]+)?{key}(?![A-Za-z0-9_])', line):
            continue
        match = _ASSIGNMENT.fullmatch(line)
        if not match or found is not None:
            raise ProjectConfigError(f'Use a single {key} assignment in the book’s .novel file.')
        found = index, match
    return found


def _value(lines, key):
    found = _assignment(lines, key)
    if not found:
        return None
    raw = found[1][2]
    if raw.startswith('"'):
        try:
            return json.loads(raw)
        except ValueError:
            raise ProjectConfigError(f'Invalid quoted {key} in the book’s .novel file.') from None
    return raw.strip("'")


def _validate(voice, direction):
    if voice is not None and voice not in VOICES:
        raise ToolError(2, 'Unsupported audiobook voice. See audiobook generate --help for supported voices.')
    if direction is not None and (not direction.strip() or not direction.isprintable()):
        raise ToolError(2, 'Audiobook direction must be a nonempty single line of delivery notes.')


def resolve(text, voice=None, direction=None):
    lines = _lines(text)
    if voice is None:
        voice = _value(lines, 'AUDIOBOOK_VOICE')
    if direction is None:
        direction = _value(lines, 'AUDIOBOOK_DIRECTION')
    _validate(voice, direction)
    return voice if voice is not None else DEFAULT_VOICE, direction


def update(raw, *, voice=None, direction=None, examples=False):
    """Preserve every unrelated byte, including the BOM, line endings and comments."""
    _validate(voice, direction)
    bom = b'\xef\xbb\xbf' if raw.startswith(b'\xef\xbb\xbf') else b''
    try:
        text = raw.removeprefix(bom).decode('utf-8')
    except UnicodeError:
        raise ProjectConfigError('The book’s .novel file must contain UTF-8 text.') from None
    lines = _lines(text)
    newline = '\r\n' if '\r\n' in text and '\n' not in text.replace('\r\n', '') else '\n'

    def append(value):
        if lines and not lines[-1].endswith('\n'):
            lines[-1] += newline
        lines.extend(_lines(value.replace('\n', newline)))

    for key, value in (('AUDIOBOOK_VOICE', voice), ('AUDIOBOOK_DIRECTION', direction)):
        if examples:
            if not any(re.match(rf'^[ \t]*#[ \t]*{key}[ \t]*=', line) for line in lines):
                append(EXAMPLES[key])
        elif value is not None:
            found = _assignment(lines, key)
            serialized = value if key == 'AUDIOBOOK_VOICE' else json.dumps(value, ensure_ascii=False)
            if found:
                index, match = found
                lines[index] = match[1] + serialized + match[3] + (match[4] or '')
            else:
                append(f'{key}={serialized}\n')
    return bom + ''.join(lines).encode('utf-8')
