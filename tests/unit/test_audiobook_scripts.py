import importlib.util
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from novel_creator import audiobook_scripts as scripts
from novel_creator.cli import ToolError


CHAPTER = 'manuscript/chapters/shore.md'
INDEX = '| Stable ID | Type | Display | Prose owner | Parent | Status |\n' \
        '| --- | --- | --- | --- | --- | --- |\n'
PROSE = 'Íris beið.\n\n„Hæ!“\n\n```\nEndir.'
PARTS = [('narrator', 'Íris beið.'), ('iris', '„Hæ!“'), ('narrator', '```\nEndir.')]


def fence(language, text, delimiter='````'):
    return f'{delimiter}{language}\n{text}\n{delimiter}\n'


def make_script(path, prepared, parts, *, chapter=CHAPTER, chapter_id=None,
                status='draft', excerpt=None, attribution='confirmed', cue=None):
    metadata = {'format': 'novel-audiobook-script', 'version': 1,
                'kind': 'sample' if excerpt else 'chapter', 'chapter_ref': chapter,
                'chapter_id': chapter_id, 'source_sha256': scripts.source_digest(prepared),
                'status': status}
    if excerpt:
        metadata['excerpt'] = dict(zip(('start', 'end'), excerpt))
    raw = fence('json', json.dumps(metadata))
    for role, prose in parts:
        raw += '\n' + fence('json', json.dumps({'role_id': role, 'attribution': attribution, 'cue': cue}))
        raw += fence('spoken', prose)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(raw, encoding='utf-8')
    return raw


class AudiobookScriptTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        cast = self.root / 'audiobook-scripts/cast.md'
        cast.parent.mkdir()
        metadata = {'format': 'novel-audiobook-cast', 'version': 1,
                    'roles': {'narrator': {'name': 'Narrator'},
                              'iris': {'name': 'Íris', 'voice': 'sage', 'direction': 'Calmly.'}}}
        cast.write_text('# Cast\n\n' + fence('json', json.dumps(metadata)) + '\nMore notes.\n', encoding='utf-8')
        self.path = self.root / 'audiobook-scripts/chapters/chapters/shore.md'

    def test_script_requires_exact_ordered_source_coverage(self):
        root, path = self.root, self.path
        make_script(path, PROSE, PARTS, status='ready')
        loaded = scripts.load_script(root, CHAPTER, PROSE)
        self.assertEqual([(p.role_id, p.text) for p in loaded.passages], PARTS)
        self.assertEqual(loaded.cast['iris'].voice, 'sage')
        for changed in (PARTS[:-1], PARTS + [PARTS[-1]], list(reversed(PARTS)),
                        [('narrator', 'Íris  beið.'), *PARTS[1:]],
                        [PARTS[0], ('iris', '„Hæ?“'), PARTS[2]]):
            make_script(path, PROSE, changed, status='ready')
            with self.assertRaisesRegex(ToolError, 'cover'):
                scripts.load_script(root, CHAPTER, PROSE)

    def test_sample_validates_only_declared_excerpt(self):
        root = self.root
        path = root / 'audiobook-scripts/sample.md'
        start = PROSE.index('„')
        end = start + len('„Hæ!“')
        make_script(path, PROSE, [PARTS[1]], excerpt=(start, end))
        self.assertIsNone(scripts.find_script(root, CHAPTER))
        self.assertEqual(scripts.load_sample(root, CHAPTER, PROSE).passages[0].text, '„Hæ!“')
        make_script(path, PROSE, [PARTS[1]], excerpt=(0, end))
        with self.assertRaisesRegex(ToolError, 'cover'):
            scripts.load_sample(root, CHAPTER, PROSE)
        make_script(path, PROSE, [PARTS[1]], excerpt=(start, end), status='ready')
        with self.assertRaisesRegex(ToolError, 'draft'):
            scripts.load_sample(root, CHAPTER, PROSE)

    def test_unchanged_prepared_source_keeps_readiness(self):
        root, path = self.root, self.path
        prepared = 'Íris beið.\n\n„Hæ!“'
        make_script(path, prepared, [('narrator', ' Íris beið. '), ('iris', '\t„Hæ!“')],
                    status='ready', cue='Nearly a whisper.')
        loaded = scripts.load_script(root, CHAPTER, prepared.replace('\n', '\r\n'))
        self.assertEqual(loaded.status, 'ready')
        self.assertEqual(loaded.passages[1].cue, 'Nearly a whisper.')
        self.assertEqual(loaded.passages[1].text, '„Hæ!“')
        with self.assertRaisesRegex(ToolError, 'stale'):
            scripts.load_script(root, CHAPTER, prepared.replace('beið', 'svaf'))

    def test_long_passage_rejects_unverifiable_chunk(self):
        root, path = self.root, self.path
        # Force a paragraph break on either side of the ellipsis in one spoken passage.
        self.enterContext(patch.object(scripts.audiobook_audio, '_CHUNK_CHARS', 7))
        prepared = 'One.\n\n…\n\nTwo arrived.'
        make_script(path, prepared, [('narrator', prepared)], status='ready')
        with self.assertRaisesRegex(ToolError, 'passage 1.*chunk 2.*Join standalone punctuation'):
            scripts.load_script(root, CHAPTER, prepared)

    def test_script_rejects_redirected_path(self):
        root, path = self.root, self.path
        path.parent.mkdir(parents=True)
        try:
            path.symlink_to(root / 'missing-target')
        except OSError:
            self.skipTest('Symlinks unavailable')
        with self.assertRaises(ToolError):
            scripts.find_script(root, CHAPTER)

    def test_script_rejects_hard_link(self):
        root, path = self.root, self.path
        path.parent.mkdir(parents=True)
        try:
            os.link(root / 'audiobook-scripts/cast.md', path)
        except OSError:
            self.skipTest('Hard links unavailable')
        with self.assertRaises(ToolError):
            scripts.find_script(root, CHAPTER)

    def test_script_rejects_directory_at_canonical_path(self):
        root, path = self.root, self.path
        path.mkdir(parents=True)
        with self.assertRaises(ToolError):
            scripts.find_script(root, CHAPTER)

    def test_pending_attribution_blocks_ready_but_accepted_narrator_does_not(self):
        root, path = self.root, self.path
        make_script(path, PROSE, [('narrator', PROSE)], attribution='pending')
        with self.assertRaisesRegex(ToolError, 'draft'):
            scripts.load_script(root, CHAPTER, PROSE)
        self.assertEqual(scripts.load_script(root, CHAPTER, PROSE, require_ready=False).pending, (1,))
        make_script(path, PROSE, [('narrator', PROSE)], status='ready', attribution='pending')
        with self.assertRaisesRegex(ToolError, 'attribution'):
            scripts.load_script(root, CHAPTER, PROSE)
        make_script(path, PROSE, [('narrator', PROSE)], status='ready', attribution='accepted-fallback')
        self.assertEqual(scripts.load_script(root, CHAPTER, PROSE).pending, ())

    def test_unknown_role_and_invalid_metadata_fail(self):
        root, path = self.root, self.path
        make_script(path, PROSE, [('unknown', PROSE)], status='ready')
        with self.assertRaisesRegex(ToolError, 'role'):
            scripts.load_script(root, CHAPTER, PROSE)
        raw = make_script(path, PROSE, PARTS, status='ready')
        path.write_text(raw.replace('"version": 1', '"version": 1, "version": 1'), encoding='utf-8')
        with self.assertRaisesRegex(ToolError, 'JSON'):
            scripts.load_script(root, CHAPTER, PROSE)
        path.write_text(raw.replace('"confirmed"', '[]'), encoding='utf-8')
        with self.assertRaisesRegex(ToolError, 'attribution'):
            scripts.load_script(root, CHAPTER, PROSE)

    @unittest.skipUnless(importlib.util.find_spec('markdown_it'), 'requires the Markdown parser')
    def test_notebook_relocates_by_stable_id(self):
        root = self.root
        (root / '.novel-notebook').mkdir()
        moved = 'manuscript/chapters/moved.md'
        (root / 'manuscript').mkdir()
        (root / 'manuscript/index.md').write_text(
            INDEX + '| `chapter-shore` | Chapter | First | [Shore](chapters/moved.md) | | Revised |\n',
            encoding='utf-8')
        path = root / 'audiobook-scripts/chapters/chapter-shore.md'
        make_script(path, PROSE, PARTS, chapter_id='chapter-shore', status='ready')
        self.assertEqual(scripts.find_script(root, moved), path)
        self.assertEqual(scripts.load_script(root, moved, PROSE).status, 'ready')

    def test_notebook_owner_allows_encoded_filename_but_rejects_raw_fragment_and_query(self):
        root = self.root
        (root / '.novel-notebook').mkdir()
        encoded = 'manuscript/chapters/shore#2.md'
        chapter = root / encoded
        chapter.parent.mkdir(parents=True)
        chapter.write_text(PROSE, encoding='utf-8')
        (root / CHAPTER).write_text(PROSE, encoding='utf-8')
        index = root / 'manuscript/index.md'
        owners = INDEX + (
            '| chapter-encoded | Chapter | Second shore | [Second shore](chapters/shore%232.md) | | Draft |\n'
            '| chapter-shore | Chapter | Shore | [Shore](chapters/shore.md) | | Draft |\n'
        )
        index.write_text(owners, encoding='utf-8')
        path = root / 'audiobook-scripts/chapters/chapter-encoded.md'
        make_script(path, PROSE, PARTS, chapter=encoded, chapter_id='chapter-encoded', status='ready')
        other = root / 'audiobook-scripts/chapters/chapter-shore.md'
        make_script(other, PROSE, PARTS, chapter_id='chapter-shore', status='ready')
        self.assertEqual(scripts.load_script(root, encoded, PROSE).path, path)
        self.assertEqual(scripts.load_script(root, CHAPTER, PROSE).path, other)

        for invalid in ('shore.md#section', 'shore.md?revision=2'):
            index.write_text(owners.replace('shore%232.md', invalid), encoding='utf-8')
            with self.assertRaisesRegex(ToolError, 'invalid ID or owner link'):
                scripts.find_script(root, CHAPTER)

    def test_legacy_path_relink_requires_explicit_metadata_edit(self):
        root, path = self.root, self.path
        raw = make_script(path, PROSE, PARTS, status='ready')
        moved = 'manuscript/chapters/renamed.md'
        self.assertIsNone(scripts.find_script(root, moved))
        path = path.rename(path.with_name('renamed.md'))
        with self.assertRaisesRegex(ToolError, 'source chapter'):
            scripts.load_script(root, moved, PROSE)
        path.write_text(raw.replace(CHAPTER, moved), encoding='utf-8')
        self.assertEqual(scripts.load_script(root, moved, PROSE).status, 'ready')

    @unittest.skipUnless(importlib.util.find_spec('markdown_it'), 'requires the Markdown parser')
    def test_unindexed_notebook_can_discover_manuscript_fallback(self):
        root = self.root
        (root / '.novel-notebook').mkdir()
        self.assertIsNone(scripts.load_script(root, CHAPTER, PROSE))
        self.assertIsNone(scripts.find_script(root, CHAPTER))
        (root / 'audiobook-scripts/chapters').mkdir()
        (root / 'manuscript').mkdir()
        index = root / 'manuscript/index.md'
        with self.assertRaisesRegex(ToolError, 'index.*missing'):
            scripts.load_script(root, CHAPTER, PROSE)
        index.write_text('# Missing ownership table', encoding='utf-8')
        with self.assertRaisesRegex(ToolError, 'ownership table'):
            scripts.load_script(root, CHAPTER, PROSE)
        index.write_text(INDEX + '| chapter-other | Chapter | Other | [Other](chapters/other.md) | | Draft |\n',
                         encoding='utf-8')
        self.assertIsNone(scripts.load_script(root, CHAPTER, PROSE))

    def test_roles_cannot_split_a_word_or_its_punctuation(self):
        root, path = self.root, self.path
        for fragments in (('Ra', 'dio fell.'), ('Radio fell', '.')):
            make_script(path, 'Radio fell.', list(zip(('narrator', 'iris'), fragments)), status='ready')
            with self.assertRaisesRegex(ToolError, 'whole words'):
                scripts.load_script(root, CHAPTER, 'Radio fell.')

    def test_sample_offsets_cannot_split_a_word_or_its_punctuation(self):
        root = self.root
        path = root / 'audiobook-scripts/sample.md'
        prepared = 'Radio fell.'
        for start, end in ((2, len(prepared)), (0, 5), (0, len(prepared) - 1)):
            make_script(path, prepared, [('narrator', prepared[start:end])], excerpt=(start, end))
            if (start, end) == (0, 5):
                self.assertEqual(scripts.load_sample(root, CHAPTER, prepared).passages[0].text, 'Radio')
            else:
                with self.assertRaisesRegex(ToolError, 'whole words'):
                    scripts.load_sample(root, CHAPTER, prepared)

    @unittest.skipUnless(importlib.util.find_spec('markdown_it'), 'requires the Markdown parser')
    def test_notebook_reference_alias_matches_either_side_and_rejects_duplicates(self):
        root = self.root
        (root / '.novel-notebook').mkdir()
        chapter = root / CHAPTER
        chapter.parent.mkdir(parents=True)
        chapter.write_text(PROSE, encoding='utf-8')
        index = root / 'manuscript/index.md'
        owner = '| chapter-shore | Chapter | Shore | [Shore](chapters/shore.md) | | Draft |\n'
        alias = 'manuscript/chapters/SHORE~1.MD'
        location = scripts._chapter_location

        def simulate_windows_short_name(root, reference):
            return location(root, CHAPTER if reference == alias else reference)

        self.enterContext(patch.object(scripts, '_chapter_location', simulate_windows_short_name))
        index.write_text(INDEX + owner, encoding='utf-8')
        path = root / 'audiobook-scripts/chapters/chapter-shore.md'
        make_script(path, PROSE, PARTS, chapter_id='chapter-shore', status='ready')
        self.assertEqual(scripts.find_script(root, alias), path)
        self.assertEqual(scripts.load_script(root, alias, PROSE).status, 'ready')
        index.write_text(INDEX + owner.replace('shore.md', 'SHORE~1.MD'), encoding='utf-8')
        self.assertEqual(scripts.find_script(root, CHAPTER), path)
        self.assertEqual(scripts._source(root, CHAPTER).reference, CHAPTER)
        index.write_text(INDEX + owner +
                         '| chapter-other | Chapter | Other | [Other](chapters/SHORE~1.MD) | | Draft |\n',
                         encoding='utf-8')
        with self.assertRaisesRegex(ToolError, 'unique'):
            scripts.find_script(root, alias)

    @unittest.skipUnless(importlib.util.find_spec('markdown_it'), 'requires the Markdown parser')
    def test_notebook_discovery_distinguishes_case_sensitive_owners(self):
        root = self.root
        (root / '.novel-notebook').mkdir()
        chapter = root / CHAPTER
        chapter.parent.mkdir(parents=True)
        chapter.write_text(PROSE, encoding='utf-8')
        other = chapter.with_name('SHORE.MD')
        if other.exists():
            self.skipTest('Requires a case-sensitive test directory')
        other.write_text(PROSE, encoding='utf-8')
        index = root / 'manuscript/index.md'
        index.write_text(INDEX +
                         '| chapter-shore | Chapter | Shore | [Shore](chapters/shore.md) | | Draft |\n'
                         '| chapter-other | Chapter | Other | [Other](chapters/SHORE.MD) | | Draft |\n',
                         encoding='utf-8')
        path = root / 'audiobook-scripts/chapters/chapter-shore.md'
        make_script(path, PROSE, PARTS, chapter_id='chapter-shore', status='ready')
        self.assertEqual(scripts.find_script(root, CHAPTER), path)
        self.assertIsNone(scripts.find_script(root, other.relative_to(root).as_posix()))
        self.assertFalse(scripts._same_chapter(root, CHAPTER, other.relative_to(root).as_posix()))

    @unittest.skipUnless(os.name == 'nt', 'requires Windows path lookup')
    def test_windows_legacy_case_alias_finds_the_existing_script(self):
        root, path = self.root, self.path
        chapter = root / CHAPTER
        chapter.parent.mkdir(parents=True)
        chapter.write_text(PROSE, encoding='utf-8')
        make_script(path, PROSE, PARTS, status='draft')
        alias = 'manuscript/CHAPTERS/SHORE.MD'
        self.assertEqual(scripts.find_script(root, alias), path)
        with self.assertRaisesRegex(ToolError, 'draft'):
            scripts.load_script(root, alias, PROSE)

    @unittest.skipUnless(importlib.util.find_spec('markdown_it'), 'requires the Markdown parser')
    def test_ready_save_reports_failed_directory_sync_after_replacement(self):
        root, path = self.root, self.path
        chapter = root / CHAPTER
        chapter.parent.mkdir(parents=True)
        chapter.write_text('Íris beið.', encoding='utf-8')
        make_script(path, 'Íris beið.', [('narrator', 'Íris beið.')])
        self.enterContext(patch.object(scripts.audiobook_project, 'book_root', lambda *args: root))

        def fail_sync(directory):
            self.assertEqual(directory, path.parent)
            raise OSError('injected sync failure')

        self.enterContext(patch.object(scripts.storage, 'fsync_directory', fail_sync))
        with self.assertRaisesRegex(ToolError, 'Durability is uncertain') as caught:
            scripts.script_command(root, CHAPTER, action='mark-ready')
        self.assertEqual(
            caught.exception.data,
            {'path': path.relative_to(root).as_posix(), 'status': 'ready',
             'changed': True, 'durability_confirmed': False},
        )
        self.assertEqual(scripts.load_script(root, CHAPTER, 'Íris beið.').status, 'ready')
