# Add Claude Code to existing notebooks: design

Status: approved direction (2026-12-17); unreleased.

## Intent

Writers can already create **new** notebooks for Claude Code (`notebook init
--host claude|both`, Claude Code plugin). Notebooks that already exist for Codex
cannot add Claude Code: setup refuses existing folders and the focused updater
refuses host layouts. This change adds an explicit, reviewable command
that lets an existing Codex notebook also work in Claude Code. Nothing in the
story or its history changes.

## Goals

- `novel-creator notebook add-host claude --path PATH [--json]` previews; the same
  command with `--apply --preview ID --expected-head SHA` applies. This matches the
  existing `notebook update` preview/apply binding.
- After applying, the book is a `host: both` notebook. It works in Codex exactly as
  before and in Claude Code via `CLAUDE.md`, `.claude/skills/novel-*` (project
  source) and `.claude/agents/novel-*.md`.
- Later maintenance commands (`debug setup`, `retro issue setup`, side-character
  retrofit, session-guidance refresh) keep working, because they read
  `.novel-notebook/integration.json` and expect workflows rendered for that host.
- Docs (upgrading guide, functionality, marketplace page, README pointer) describe
  the path and its limits.

## Non-goals and anti-goals

- No legacy-format (`.novel-creator/`) Claude port; it stays Codex-only, stated plainly.
- No adding Codex to a Claude-only notebook (refused; possible later mirror).
- No version upgrade: the command converts the book's own pinned resources and
  never swaps in newer package text. Updating resources stays with the existing updaters.
- Anti-goals: any change to `notebook/`, manuscripts, Git history, staging or the
  index; any commit; overwriting a pre-existing `CLAUDE.md` or Claude skill/agent;
  claiming native Claude Code discovery was verified.

## Approaches considered

1. **Derive Claude resources from the book's own installed Codex resources (chosen).**
   Render each with the same host transforms `notebook init` uses. Custom edits
   carry over and the book stays on its pinned version. For an unmodified book, the
   result is byte-identical to `notebook init --host both` at the same version,
   which makes a strong regression test.
2. **Copy current package resources.** This is simpler, but it silently mixes
   versions inside one book and drops custom edits. Rejected.
3. **A thin `CLAUDE.md` that `@`-imports `AGENTS.md`.** This keeps a single source of
   truth, but the paths and names inside would still be Codex ones, and it
   diverges from the layout later updaters expect. Rejected.

Refinement of the approved sketch: the sketch said the command would refuse
customized Codex resources. Deriving from the book's own files makes that
unnecessary for content. Refusal is kept where a transform cannot be safely
reversed (see below).

## Behavior

Supported starting layouts:
- the original Codex layout (no integration marker; resources unrendered), and
- the Codex plugin layout (`{"host":"codex","skill_source":"plugin"}`).

Refused, with nothing written: Claude-only or `both` markers (`both` with all
targets matching is reported `already_current`), invalid markers, legacy novels,
non-format-1 projects, non-root paths, Git dirs not local to the root, symlinks,
junctions, hard links, and parent segments. An existing `CLAUDE.md`,
`.claude/skills/novel-*` or `.claude/agents/novel-*` whose bytes differ from the
desired output is also refused, and the writer reconciles it manually. Other
`.claude/` content (for example settings) is untouched.

Planned changes:
- **Add** `CLAUDE.md`. Take the book's `AGENTS.md` as source text S, apply the
  Claude instruction transform (paths, hyphenated role names, appended
  `CLAUDE.fragment.md`, host invocation rendering), as `_instructions` does today
  for package text.
- **Add**, for project source, `.claude/skills/<name>/SKILL.md` for every
  `.agents/skills/novel-*/SKILL.md` the book actually has, rendered for Claude.
- **Add** `.claude/agents/<hyphen-name>.md` for every `.codex/agents/novel_*.toml`
  the book has, using init's TOML → Markdown front-matter conversion. A TOML file
  that will not parse is refused.
- **Replace** each `.novel-notebook/workflows/*.md` with its `both` rendering.
- **Add or replace** `.novel-notebook/integration.json` with
  `{"version":1,"host":"both","skill_source":<unchanged>}`. This is written last.
- `AGENTS.md`, `.agents/skills/*` and `.codex/agents/*` are unchanged; `both`
  renders Codex files with the Codex host.

Getting source text S for an existing file: for the original layout, S is the file
as written. For the plugin layout, S comes from reversing the Codex/plugin
rendering. The command then checks that rendering S back for the old host
reproduces the original bytes exactly; otherwise it refuses that file as an
unrecognized customization.

Resumability: a file whose current bytes already equal the desired output counts
as done. Because the marker is written last, a partial apply followed by a fresh
preview finishes the remaining work. A complete `both` book previews as
`already_current`.

Application safety mirrors `notebook.update`. The preview ID binds the root and Git
identity, HEAD, input hashes/identities and output hashes. Apply re-checks HEAD and
the index before each write, adds new files exclusively, replaces files atomically
with identity checks, and never stages or commits. Output says to review and
checkpoint with the usual scoped Git workflow, then open the folder in Claude Code.

## Left to the builder

The module layout (a new `notebook_host.py`, not growing `notebook.py`), a small
refactor so `_instructions` accepts source text, the exact JSON fields (mirroring
`notebook update`), error wording and test structure. Tests are focused contract
tests: an init-equivalence test for both starting layouts in en and is, custom-edit
carry-over, refusals, stale preview, the partial-apply resume, and the follow-on
`debug setup` and side-character retrofit still accepting the converted book.

## Deviations recorded during implementation

- Plugin-layout `AGENTS.md` is not reversed or round-trip checked before it
  becomes `CLAUDE.md`. The Codex/plugin-rendered text goes straight to the Claude
  instruction transform, which relies on `_host_text`'s Claude branch rewriting
  `$novel-creator:novel-x` to `/novel-creator:novel-x`. The init-equivalence
  tests cover the result.
- Any valid `both` marker is reported `already_current` without checking its
  target files. Native `both` books are complete by construction, and a partial
  apply never writes the marker, so a `both` marker only follows a finished
  conversion.
- An original-layout book with pending notebook update work on skills or
  workflows (a focused `notebook update` preview change to any path other than
  `AGENTS.md`) is refused. Adding the marker would close that updater, the only
  tool that installs missing focused methods, so the writer runs and checkpoints
  `notebook update` first and then previews add-host again. A pending change
  limited to the `AGENTS.md` routing/section append, which any customized
  `AGENTS.md` triggers, does not block. Books that the updater itself refuses
  (for example customized instructions) are not blocked by this check.
