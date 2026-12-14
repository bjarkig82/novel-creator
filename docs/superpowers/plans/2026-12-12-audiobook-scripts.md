# Audiobook Scripts Implementation Plan

> **For agentic workers:** Use the `superpowers:subagent-driven-development` skill for the implementation and independent reviews required by this repository. Track progress with the checkboxes below.

**Goal** — Create editable scripts with consistent casting and use them automatically when generating chapter MP3s.

**Architecture** — A shared cast guide and chapter scripts provide the performance instructions. A local validator checks the scripts against prepared manuscript text. The existing audiobook command selects and validates inputs before synthesis, then renders ordered passages into the current chapter MP3 format.

**Tech stack** — Python, Markdown, the existing Markdown parser and OpenAI Realtime audiobook backend, pytest, the Codex and Claude skill resources, and the existing project upgrade tools.

**Design** — [Audiobook scripts](../specs/2026-12-12-audiobook-scripts-design.md)

## Global constraints

- Plan against the audiobook sources already present at `origin/main`. At planning time the local `main` was 57 commits behind that ref. Reconcile against the current upstream baseline before implementation and preserve local work.
- Use `audiobook-scripts/` for editable production material and `audiobook/` for ignored MP3s. Keep the audio extra optional. Preparing or checking a script needs no API key or TTS request.
- Keep manuscript wording, punctuation and order according to the existing audiobook text preparation rules. Keep speech, delivery cues and credentials separate.
- Maintain the existing chapter command and old project behavior. Ship script preparation and rendering together for new and existing notebooks and legacy novels. Use focused checks and targeted wheel, sdist and plugin resource verification. Commits, pushes, publication and live rendering against a real book follow the writer's authorization.

## File responsibilities

| Files | Responsibility |
| --- | --- |
| `src/novel_creator/audiobook_scripts.py`, `audiobook_project.py`, `cli.py` | File format, discovery, local validation, safe state changes and script commands |
| `src/novel_creator/audiobook.py`, `audiobook_audio.py`, `cli.py` | Chapter source selection, voice resolution, ordered rendering and output reporting |
| `adapters/codex/{,notebook/}skills/novel-audiobook/SKILL.md`, `plugins/novel-creator/skills/novel-audiobook/SKILL.md`, audiobook routing in `audiobook_project.py` | Author-facing conversation, sample and script workflow in installed books |
| `docs/functionality.md`, `docs/upgrading-projects.md`, scoped resource and test files below | Commands, compatibility, upgrades and verification |

## Review focus

- An empty, broken or redirected script path must never trigger quiet manuscript fallback. Task 1 checks unsafe paths and Task 2 checks failure before synthesis.
- Saving only formatting changes to the file should preserve readiness when the prepared source and the current script still match. Task 1 distinguishes this from changes to spoken content.
- A misleading quote attribution or an intentional hidden speaker should be handled differently. Tasks 1 and 3 cover pending review and intentional ambiguity.
- Switching from narrator to a dedicated voice and back must keep passage order, apply the current voice and avoid inserting chapter-tail silence between passages. Task 2 checks the PCM stream and session changes.
- An existing notebook may have the old audiobook skill already installed or a locally customized copy. Task 3 tests updating the known shipped copy and preserving the customized copy.

## Task 1 — Script format, source validation and readiness

**Files** — Create `src/novel_creator/audiobook_scripts.py` and `tests/unit/test_audiobook_scripts.py`. Modify `src/novel_creator/cli.py`, `src/novel_creator/audiobook_project.py` where needed, and `tests/contract/test_audiobook_cli.py`.

**Interfaces** — `find_script(root: Path, chapter_ref: str) -> Path | None` resolves the canonical chapter script location. `load_script(root: Path, chapter_ref: str, prepared_text: str, *, require_ready: bool = True) -> Script | None` returns `None` only for a missing chapter script. A `Script` has ordered `passages` with `role_id`, `text`, `cue` and attribution state, and a `cast` keyed by role ID with optional `voice` and `direction`. Use `narrator` as the required narrator role. Expose `audiobook script check` and `audiobook script mark-ready` with `--novel`, `--chapter`, applicable `--format` and `--json`. Checking is read-only and reports draft or ready status and pending review. Marking ready requires a fully validated chapter and no pending flags.

- [ ] Add failing tests `test_script_requires_exact_ordered_source_coverage`, `test_sample_validates_only_declared_excerpt`, `test_unchanged_prepared_source_keeps_readiness`, `test_script_rejects_redirected_path`, and `test_pending_attribution_blocks_ready_but_accepted_narrator_does_not`. Assert exact text with punctuation and non-ASCII characters. Assert that deleting, repeating or reordering a spoken line fails. Test stale source text, unknown role IDs, malformed metadata, a concurrent edit before save and a valid direct cue edit on a ready script. Include notebook relocation by stable chapter ID and explicit legacy path relinking.
- [ ] Run `python -m pytest tests/unit/test_audiobook_scripts.py tests/contract/test_audiobook_cli.py -q` and confirm failures for the missing script interfaces.
- [ ] Define a versioned, strictly parsed Markdown grammar. Use a JSON metadata fence for source and readiness, and one metadata record followed by a `spoken` fence per passage. Allow fences longer than any matching run inside the passage. Use a JSON metadata fence in `cast.md` for the role records and allow ordinary surrounding notes. Store SHA-256 of the canonical prepared text, chapter reference and notebook ID where present. Validate passage text against the canonical prepared chapter, allowing only whitespace differences across segment boundaries. Excerpts record the exact start and end of the span and cannot be marked ready. Use explicit attribution states for confirmed, pending, and accepted fallback, with deliberate ambiguity treated as confirmed direction. Use stable notebook IDs for filenames and mirrored legacy paths. Use the existing project path guards and controlled reads and writes. The skill creates or refreshes draft prose blocks and cues. The CLI checks the result and changes readiness only on explicit request. Use existing Markdown-only preparation for local checks without invoking encoder, socket or key loading.
- [ ] Re-run the focused command and confirm it passes, including both book formats and key-free validation. Check that the skill-facing grammar has a round-trip fixture with dialogue, embedded fence characters, and non-ASCII text.

## Task 2 — Automatic script-aware chapter rendering

**Files** — Modify `src/novel_creator/audiobook.py`, `src/novel_creator/audiobook_audio.py`, `src/novel_creator/cli.py`, `tests/contract/test_audiobook_cli.py` and `tests/unit/test_audiobook_audio.py`.

**Interfaces** — `generate(novel, references, *, book_format=None, voice=None, direction=None, manuscript_only=False)` adds CLI `--manuscript-only`. Each completed file entry retains `chapter` and `path` and adds `source` equal to `script` or `manuscript`. `write_script_mp3(key: str, passages: Sequence[SpeechPassage], output: BinaryIO) -> None` consumes ordered resolved `SpeechPassage` values with `text`, `voice` and `direction`. Keep the signature of `write_mp3` and share the existing encoder and verified narration paths.

- [ ] Add failing tests `test_generate_automatically_mixes_script_and_manuscript`, `test_invalid_script_stops_batch_before_synthesis`, `test_manuscript_only_bypasses_script_lookup`, `test_script_voice_and_direction_precedence`, and `test_script_uses_one_chapter_tail_across_voice_switches`. Parametrize invalid selection for draft, stale, malformed and redirected files. Assert that a failed later passage never replaces the previous MP3 and that an earlier completed chapter remains reported. Inspect mocked synthesis inputs to verify order, voice, the text-only speech payload, separate direction and one final encoder flush.
- [ ] Run `python -m pytest tests/unit/test_audiobook_audio.py tests/contract/test_audiobook_cli.py -q` and confirm failures for the missing scripted renderer behavior.
- [ ] Prepare and validate the whole selection before opening a provider connection. Resolve narrator flags, narrator cast defaults and project defaults in that order. Dedicated voices keep their cast assignments. Add role delivery and then local cues in order of specificity. Render ordered voice runs through one chapter encoder and one final silence and flush. Open a fresh session on voice changes and preserve opening-transcript checks on sent chunks. Use the prepared script or manuscript snapshot throughout one render. Reuse the guarded temporary MP3 publication and partial-failure reporting. Only explicit manuscript-only mode bypasses script discovery for the selected chapters.
- [ ] Re-run both modules and `tests/unit/test_audiobook_scripts.py`. Confirm passing fallback, scripted rendering and old CLI results with the new source field.

## Task 3 — Author workflow and upgrade paths

**Files** — Update both Codex `novel-audiobook` skills, the plugin's `novel-audiobook` skill, routing and `_notebook_skills` in `src/novel_creator/audiobook_project.py`, and update logic in `src/novel_creator/update.py` only where it owns the applicable resource replacement. Update `docs/functionality.md` and `docs/upgrading-projects.md`. Extend `tests/integration/test_audiobook_setup.py`, `tests/integration/test_session_guidance_upgrade.py` as applicable, and `tests/contract/test_plugin_bundle.py`.

**Interfaces** — Use the existing `novel-audiobook` entry point for the casting discussion, preview, refresh and author approval. Use Task 1's script commands and Task 2's `audiobook generate` behavior. Keep the existing `audiobook setup` and pinned update workflows as the project entry points.

- [ ] Add failing tests for skill and routing availability on new legacy and notebook projects, upgrade from the previous published version for both formats, and plugin delivery. Cover already installed official skill bytes, custom skill or instructions, a redirected destination, stale preview, preservation of unrelated staging and a second setup run. Assert that approved replacements change only owned resources and leave production files, manuscript and private config intact unless audiobook setup explicitly needs to add its existing config examples.
- [ ] Run the affected cases in `tests/integration/test_audiobook_setup.py`, applicable `tests/integration/test_session_guidance_upgrade.py` cases and `tests/contract/test_plugin_bundle.py`. Confirm failures for the missing script workflow or update support.
- [ ] Teach the skill to read the relevant context, propose hybrid casting per book, show one editable sample scene, preserve intentional ambiguity, and refresh changed scripts without silently losing author cues. Give it the exact grammar, approved save rules, commands, and a short example. Route script requests without generating audio. Upgrade official project-local resources only through known baseline matching or the existing checked preview and apply flow. Leave customized resources for the writer to reconcile with a precise path. Document package installation, project update and reloading project instructions and skills in Codex.
- [ ] Re-run the affected integration and resource checks. Build the wheel and sdist with `python -m build` and verify the affected resources in both archives and isolated installs. Build and check the plugin bundle with `python scripts/build_plugins.py` and `python scripts/build_plugins.py --check`. Exercise new setup and the supported upgrade path from the prior published version for both formats using installed artifacts in disposable projects. Record whether native Codex discovery was observed separately from the artifact checks.

## Completion review

- [ ] Independently review each slice and the final diff for requirement compliance and code quality. Preserve the existing release gates. Review playback source reports, upgrade docs, and the scoped Git diff with whitespace checks.
- [ ] Walk a disposable dialogue-heavy scene through sample, cast revision, chapter script, readiness, source edits and refresh. Verify that wording and story order survive and that the hidden speaker stays neutral. With authorized synthesis, render two short passages from different chapters with a recurring cast member. Listen for wording, voice consistency and audible seams. Record any limits separately from the structural and mocked checks.
