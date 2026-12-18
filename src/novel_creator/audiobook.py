"""Generate book-local audio for selected chapters, using ready scripts when available."""

from dataclasses import dataclass
from functools import partial
import os
from pathlib import PurePosixPath, PureWindowsPath
import stat
import unicodedata
import uuid

from . import audiobook_audio, audiobook_project, audiobook_scripts, audiobook_settings, project_config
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


def _read_config(root):
    if audiobook_project.guard_path(root / '.gitignore').is_dir():
        raise ToolError(3, 'Audiobook ignore rules must use ordinary files.')
    return project_config.read_audiobook_config(root)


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


def _take_path(relative):
    path = PurePosixPath(relative)
    if (len(path.parts) < 2 or path.parts[0] != 'audiobook' or path.as_posix() != relative
            or path.suffix.lower() != '.mp3' or any(char in '<>:"\\|?*' for char in relative)
            or any(ord(char) < 32 or ord(char) == 127 for char in relative)
            or any(part in ('.', '..') or part.endswith((' ', '.'))
                   or PureWindowsPath(part).is_reserved() for part in path.parts)):
        raise ToolError(2, '--output requires a book-relative MP3 path under audiobook/.')
    return path


def _select_chapters(root, references, *, output=None):
    if output is not None:
        references = tuple(references)
        if len(references) != 1:
            raise ToolError(2, '--output requires exactly one selected chapter.')
        take = _take_path(output)
    chapters = []
    seen = set()
    directories = set()
    for reference in references:
        source = _chapter_path(reference)
        destination = (take if output is not None else
                       PurePosixPath('audiobook', *source.parts[1:]).with_suffix('.mp3'))
        normalized = PurePosixPath(unicodedata.normalize('NFC', destination.as_posix()).casefold())
        if normalized in seen or normalized in directories or seen.intersection(normalized.parents):
            raise ToolError(2, 'Select each chapter once and use chapter paths with separate MP3 destinations.')
        seen.add(normalized)
        directories.update(normalized.parents)
        temporary = destination.with_name(f'.novel-audio-{uuid.uuid4().hex}.tmp').as_posix()
        try:
            markdown = _read_utf8(root / reference, 'The selected chapter')
            target = _output_path(root, destination.as_posix())
            if output is not None and target.exists():
                raise ToolError(2, '--output must name a new file; choose a different path for this take.')
            _output_path(root, temporary)
        except ToolError as error:
            error.affected_refs = [reference]
            raise
        chapters.append(Chapter(reference, destination.as_posix(), temporary, markdown))
    return chapters


def _resolve_passages(script, config, voice, direction):
    narrator = script.cast['narrator']
    narrator_voice, narrator_direction = audiobook_settings.resolve(
        config,
        voice if voice is not None else narrator.voice,
        direction if direction is not None else narrator.direction,
    )
    passages = []
    for passage in script.passages:
        role = script.cast[passage.role_id]
        if passage.role_id == 'narrator':
            passage_voice = narrator_voice
            notes = (narrator_direction, passage.cue)
        elif role.voice is None:
            passage_voice = narrator_voice
            notes = (narrator_direction, role.direction, passage.cue)
        else:
            passage_voice = role.voice
            notes = (role.direction, passage.cue)
        delivery = '\n'.join(note for note in notes if note)
        passages.append(audiobook_audio.SpeechPassage(passage.text, passage_voice, delivery or None))
    return tuple(passages)


def _publish_mp3(root, chapter, render, *, keep_existing=False):
    path = _output_path(root, chapter.destination)
    temporary = _output_path(root, chapter.temporary)
    path.parent.mkdir(parents=True, exist_ok=True)
    audiobook_project.guard_path(temporary)
    fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, 'O_BINARY', 0), 0o600)
    try:
        with os.fdopen(fd, 'wb') as stream:
            render(stream)
            stream.flush()
            if stream.tell() == 0:
                raise ToolError(5, 'OpenAI returned no narration audio.')
            os.fsync(stream.fileno())
        _output_path(root, chapter.destination)
        if keep_existing:
            # Publish the finished file only if its name is still free. Checking
            # before os.replace would let a concurrent render lose its take.
            try:
                os.link(temporary, path)
            except FileExistsError:
                raise ToolError(2, '--output already exists; no earlier take was replaced.') from None
        else:
            os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)
    return str(path)


def generate(novel, references, *, book_format=None, voice=None, direction=None,
             manuscript_only=False, output=None, omit_scene_headings=False):
    if omit_scene_headings and manuscript_only:
        raise ToolError(2, '--omit-scene-headings requires ready audiobook scripts, not --manuscript-only.')
    root = audiobook_project.book_root(novel, book_format)
    chapters = _select_chapters(root, references, output=output)
    config = _read_config(root)
    key = project_config.openai_api_key(config)
    prepared = []
    for chapter in chapters:
        text, scene_headings = audiobook_audio.prepare_chapter(chapter.markdown)
        if not text.strip():
            raise ToolError(2, 'The selected chapter has no readable text to narrate.',
                            affected_refs=[chapter.source])
        try:
            script = None if manuscript_only else audiobook_scripts.load_script(root, chapter.source, text)
        except ToolError as error:
            raise ToolError(error.code, f'{chapter.source} — {error} '
                            'Use --manuscript-only to narrate directly from the manuscript.',
                            affected_refs=[chapter.source]) from None
        if omit_scene_headings:
            if script is None:
                raise ToolError(2, '--omit-scene-headings requires a ready audiobook script for each chapter.',
                                affected_refs=[chapter.source])
            script = audiobook_scripts.omit_scene_headings(script, text, scene_headings)
            for position, passage in enumerate(script.passages, 1):
                audiobook_audio.validate_script_passage(passage.text, position)
        if script is None:
            chapter_voice, chapter_direction = audiobook_settings.resolve(config, voice, direction)
            render = partial(audiobook_audio.write_mp3, key, text, voice=chapter_voice, direction=chapter_direction)
            source = 'manuscript'
        else:
            passages = _resolve_passages(script, config, voice, direction)
            render = partial(audiobook_audio.write_script_mp3, key, passages)
            source = 'script'
        prepared.append((chapter, render, source))
    audiobook_audio.require_audio_dependencies()

    files = []
    for chapter, render, source in prepared:
        details = {'files': files, 'failed_chapter': chapter.source, 'ai_generated': True}
        try:
            path = _publish_mp3(root, chapter, render, keep_existing=output is not None)
        except ToolError as error:
            raise ToolError(error.code, str(error), affected_refs=[chapter.source], data=details) from None
        except KeyboardInterrupt:
            raise ToolError(5, 'Audiobook generation was interrupted.',
                            affected_refs=[chapter.source], data=details) from None
        except OSError:
            raise ToolError(5, 'Could not write the chapter MP3. Check the output path and permissions.',
                            affected_refs=[chapter.source], data=details) from None
        files.append({'chapter': chapter.source, 'path': path, 'source': source})
    return {'files': files, 'ai_generated': True}


def audition(novel, reference, start_line, end_line, *, book_format=None, voice=None, direction=None):
    """Narrate an explicit Markdown source range without preparing a chapter script."""
    root = audiobook_project.book_root(novel, book_format)
    source = _chapter_path(reference)
    try:
        markdown = _read_utf8(root / reference, 'The selected chapter')
        normalized = markdown.replace('\r\n', '\n').replace('\r', '\n')
        lines = normalized.removesuffix('\n').split('\n')
        if not 1 <= start_line <= end_line <= len(lines):
            raise ToolError(2, 'Select an inclusive line range within the saved chapter.')
        excerpt = '\n'.join(lines[start_line - 1:end_line])
        text = audiobook_audio.prepare_text(excerpt)
        if not text.strip():
            raise ToolError(2, 'The selected lines have no readable text to narrate.')

        output_dir = PurePosixPath('audiobook', 'auditions')
        filename = f'{source.stem[:42]}-lines-{start_line}-{end_line}-{uuid.uuid4().hex}.mp3'
        destination = (output_dir / filename).as_posix()
        temporary = (output_dir / f'.novel-audio-{uuid.uuid4().hex}.tmp').as_posix()
        _output_path(root, destination)
        _output_path(root, temporary)

        config = _read_config(root)
        key = project_config.openai_api_key(config)
        narrator_voice, narrator_direction = audiobook_settings.resolve(config, voice, direction)
        render = partial(audiobook_audio.write_mp3, key, text, voice=narrator_voice,
                         direction=narrator_direction)
        audiobook_audio.require_audio_dependencies()
        path = _publish_mp3(root, Chapter(reference, destination, temporary, excerpt), render)
    except ToolError as error:
        error.affected_refs = [reference]
        raise
    except KeyboardInterrupt:
        raise ToolError(5, 'Audiobook audition was interrupted.', affected_refs=[reference]) from None
    except OSError:
        raise ToolError(5, 'Could not write the audition MP3. Check the output path and permissions.',
                        affected_refs=[reference]) from None

    return {'files': [{'chapter': reference, 'path': path, 'source': 'manuscript',
                       'start_line': start_line, 'end_line': end_line}], 'ai_generated': True}
