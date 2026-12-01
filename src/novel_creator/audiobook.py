"""Generate book-local audio from explicitly selected manuscript files."""

from dataclasses import dataclass
import os
from pathlib import PurePosixPath
import stat
import unicodedata
import uuid

from . import audiobook_audio, audiobook_project, audiobook_settings, project_config
from .cli import ToolError


@dataclass(frozen=True)
class Chapter:
    source: str
    destination: str
    temporary: str
    markdown: str


def _read_utf8(path, label):
    path = audiobook_project.guard_path(path)
    try:
        before = path.lstat()
        if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
            raise ToolError(2, f'{label} must be an ordinary local file.')
        flags = os.O_RDONLY | getattr(os, 'O_BINARY', 0)
        flags |= getattr(os, 'O_NOFOLLOW', 0) | getattr(os, 'O_NONBLOCK', 0)
        with os.fdopen(os.open(path, flags), 'rb') as stream:
            opened = os.fstat(stream.fileno())
            if (not os.path.samestat(before, opened) or not stat.S_ISREG(opened.st_mode)
                    or opened.st_nlink != 1):
                raise ToolError(3, f'{label} changed while opening it. Try again.')
            raw = stream.read()
            after = os.fstat(stream.fileno())
            if (opened.st_size, opened.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
                raise ToolError(3, f'{label} changed while reading it. Try again.')
        return raw.decode('utf-8-sig')
    except FileNotFoundError:
        raise ToolError(2, f'{label} is missing.') from None
    except UnicodeError:
        raise ToolError(2, f'{label} must contain UTF-8 text.') from None
    except OSError:
        raise ToolError(5, f'Could not read {label}. Check its path and permissions.') from None


def _settings(root, voice, direction):
    if audiobook_project.guard_path(root / '.gitignore').is_dir():
        raise ToolError(3, 'Audiobook ignore rules must use ordinary files.')
    text = project_config.read_audiobook_config(root)
    return project_config.openai_api_key(text), audiobook_settings.resolve(text, voice, direction)


def _chapter_path(reference):
    path = PurePosixPath(reference)
    if (len(path.parts) < 2 or path.parts[0] != 'manuscript' or path.as_posix() != reference
            or path.suffix.lower() != '.md' or path.name.casefold() == 'index.md'
            or '\\' in reference or ':' in reference or any(ord(char) < 32 or ord(char) == 127 for char in reference)
            or any(part.startswith('.') or part.endswith((' ', '.')) for part in path.parts)
            or any(part.casefold() in {'history', 'scenes'} for part in path.parts[1:-1])):
        raise ToolError(2, 'Select saved chapter Markdown using paths under manuscript/.')
    return path


def _output_path(root, relative):
    path = audiobook_project.guard_path(root / relative)
    if path.exists() and not path.is_file():
        raise ToolError(2, 'The audiobook output path must be an ordinary file.')
    audiobook_project.require_local_path(root, relative)
    return path


def _select_chapters(root, references):
    chapters = []
    seen = set()
    directories = set()
    for reference in references:
        source = _chapter_path(reference)
        destination = PurePosixPath('audiobook', *source.parts[1:]).with_suffix('.mp3')
        normalized = PurePosixPath(unicodedata.normalize('NFC', destination.as_posix()).casefold())
        if normalized in seen or normalized in directories or seen.intersection(normalized.parents):
            raise ToolError(2, 'Select each chapter once and use chapter paths with separate MP3 destinations.')
        seen.add(normalized)
        directories.update(normalized.parents)
        temporary = destination.with_name(f'.novel-audio-{uuid.uuid4().hex}.tmp').as_posix()
        try:
            markdown = _read_utf8(root / reference, 'The selected chapter')
            _output_path(root, destination.as_posix())
            _output_path(root, temporary)
        except ToolError as error:
            error.affected_refs = [reference]
            raise
        chapters.append(Chapter(reference, destination.as_posix(), temporary, markdown))
    return chapters


def _publish_mp3(root, chapter, key, text, settings):
    path = _output_path(root, chapter.destination)
    temporary = _output_path(root, chapter.temporary)
    path.parent.mkdir(parents=True, exist_ok=True)
    audiobook_project.guard_path(temporary)
    fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, 'O_BINARY', 0), 0o600)
    try:
        with os.fdopen(fd, 'wb') as stream:
            audiobook_audio.write_mp3(key, text, stream, voice=settings[0], direction=settings[1])
            stream.flush()
            if stream.tell() == 0:
                raise ToolError(5, 'OpenAI returned no narration audio.')
            os.fsync(stream.fileno())
        _output_path(root, chapter.destination)
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)
    return str(path)


def generate(novel, references, *, book_format=None, voice=None, direction=None):
    root = audiobook_project.book_root(novel, book_format)
    chapters = _select_chapters(root, references)
    key, settings = _settings(root, voice, direction)
    audiobook_audio.require_audio_dependencies()
    prepared = []
    for chapter in chapters:
        text = audiobook_audio.prepare_text(chapter.markdown)
        if not text:
            raise ToolError(2, 'The selected chapter has no readable text to narrate.',
                            affected_refs=[chapter.source])
        prepared.append((chapter, text))

    files = []
    for chapter, text in prepared:
        details = {'files': files, 'failed_chapter': chapter.source, 'ai_generated': True}
        try:
            path = _publish_mp3(root, chapter, key, text, settings)
        except ToolError as error:
            raise ToolError(error.code, str(error), affected_refs=[chapter.source], data=details) from None
        except KeyboardInterrupt:
            raise ToolError(5, 'Audiobook generation was interrupted.',
                            affected_refs=[chapter.source], data=details) from None
        except OSError:
            raise ToolError(5, 'Could not write the chapter MP3. Check the output path and permissions.',
                            affected_refs=[chapter.source], data=details) from None
        files.append({'chapter': chapter.source, 'path': path})
    return {'files': files, 'ai_generated': True}
