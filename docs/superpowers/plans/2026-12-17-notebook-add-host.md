# Notebook add-host Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Let an existing Codex format-1 notebook also work in Claude Code via an explicit preview/apply command, `novel-creator notebook add-host claude --path PATH`.

**Architecture:** A new `src/novel_creator/notebook_host.py` derives the Claude resources from the book's own installed Codex resources. It uses the same rendering helpers `notebook.initialize` uses, which this plan extracts into small reusable functions in `notebook.py`. Preview/apply binding and write safety mirror `notebook.update`. The CLI gains one subcommand. Docs describe the path and its limits.

**Tech Stack:** Python 3.11+ standard library, `unittest`, Git 2.39+.

**Spec:** `docs/superpowers/specs/2026-12-17-notebook-add-host-design.md`

## Global Constraints

- Never write `notebook/`, manuscripts, `.git/index` or history; never stage or commit.
- Do not change bytes produced by `notebook.initialize` for any host/source/language (guarded by `tests/integration/test_notebook_hosts.py`).
- Supported starting layouts: no `.novel-notebook/integration.json` (original Codex), or marker `{"version":1,"host":"codex","skill_source":"plugin"}`. Marker `both` → `already_current`. Anything else is refused with `ToolError(3, ...)` and nothing is written.
- Output marker: `{"version": 1, "host": "both", "skill_source": <unchanged>}` serialized exactly as `initialize` does (`json.dumps(..., indent=2) + '\n'`), written last.
- Argument errors use `ToolError(2, ...)`, refusals `ToolError(3, ...)`, partial apply `ToolError(5, ..., data={'ready': False, 'partial': True, 'written_paths': [...], 'novel_path': ...})`.
- Files under 500 lines; no new dependencies.
- Implementers do not commit; the coordinator commits only with the user's authorization.
- Test runner: `.venv\Scripts\python.exe -m unittest <module> -q` (Windows) / `python -m unittest <module> -q`.

## Review Focus

1. A writer has customized `AGENTS.md` or a Codex skill → the Claude copies carry the customization, and no Codex file changes (Task 2 test `test_custom_edits_carry_over_and_codex_files_unchanged`).
2. An old (0.4-era-like) notebook missing `.codex/agents/` and some skills → only present resources are mirrored, with no error (Task 2 test `test_mirrors_only_present_resources`).
3. A user-made `CLAUDE.md` or `.claude/settings.json` already exists → a differing `CLAUDE.md` is refused; unrelated `.claude/` files are untouched (Task 2 test `test_existing_claude_files`).
4. A crash midway through apply → a fresh preview lists only the remaining work; the marker is still Codex until the end (Task 3 test `test_partial_apply_resumes`).
5. A Windows CRLF checkout of resources → comparisons normalize CRLF the way `notebook.update` does; no spurious refusal (Task 2 test `test_crlf_checkout_converts`).

---

### Task 1: Extract reusable Claude rendering helpers in `notebook.py`

**Files:**
- Modify: `src/novel_creator/notebook.py`
- Test: `tests/integration/test_notebook_hosts.py` (existing, must stay green), `tests/unit/test_notebook_host_render.py` (new)

**Interfaces:**
- Produces:
  - `_claude_instructions(text: str, skill_source: str) -> bytes`: the Claude delta applied to Codex-rendered instruction text. For `project`, replace `.agents/skills/` → `.claude/skills/`. Always replace `` `.codex/agents/` `` → `` `.claude/agents/` ``, hyphenate each `_AGENTS` name, append `CLAUDE.fragment.md`, then `_host_text(text, 'claude', skill_source)`, UTF-8 encoded.
  - `_claude_agent(toml_raw: bytes, agent: str, skill_source: str) -> tuple[str, bytes]`: returns (`.claude/agents/<hyphen-name>.md`, markdown bytes), exactly as `initialize` builds them today.
  - `_instructions(codex, host, skill_source)` keeps its signature and output: plugin prep (outline link, plugin paragraph) on the package text, then `_claude_instructions` for `claude`, else `_host_text`.

- [ ] **Step 1: Write failing unit tests** in `tests/unit/test_notebook_host_render.py`:
  - `test_claude_instructions_from_codex_rendering_matches_init`: for `source in ('project','plugin')`, `_claude_instructions(_instructions(codex,'codex',source).decode('utf-8'), source) == _instructions(codex,'claude',source)`. This is the property `add_host` relies on: a Codex book's `AGENTS.md` converts to the native Claude `CLAUDE.md`.
  - `test_claude_agent_matches_init`: for each `_AGENTS` name, `_claude_agent(toml_bytes, name, 'project')[1]` equals the bytes `initialize(..., host='claude')` writes to `.claude/agents/<hyphen>.md`. Use a temp notebook with the `NotebookInitialization.setUp` git environment.
- [ ] **Step 2: Run** `python -m unittest tests.unit.test_notebook_host_render -q`. Expect ImportError/FAIL.
- [ ] **Step 3: Implement both helpers and route `_instructions` and `initialize` through them.**
- [ ] **Step 4: Run** `python -m unittest tests.unit.test_notebook_host_render tests.integration.test_notebook_hosts tests.integration.test_notebook_init -q`. Expect PASS.

### Task 2: Preview in `notebook_host.add_host`

**Files:**
- Create: `src/novel_creator/notebook_host.py`
- Test: `tests/integration/test_notebook_add_host.py` (new; `setUp = test_notebook_init.NotebookInitialization.setUp`)

**Interfaces:**
- Consumes: `_host_text`, `_claude_instructions`, `_claude_agent`, `_AGENTS`, `_INTEGRATION` from `novel_creator.notebook`.
- Produces: `add_host(target, host='claude', *, apply=False, preview_id=None, expected_head=None) -> dict`, returning `{'ok': True, 'data': {...}}` with data keys `ready, novel_path, format ('novel-notebook'), host ('both'), skill_source, target_version, reviewed_head, preview_id, changes ([{'path','action'}], action in 'add'|'replace'), already_current, applied, next_action`. `host` other than `'claude'` → `ToolError(2)`.

Derivation (all comparisons CRLF-normalized; outputs LF):
- `CLAUDE.md` = `_claude_instructions(AGENTS.md text, source)`.
- For project source, every `.agents/skills/novel-*/SKILL.md` present → `.claude/skills/<same>/SKILL.md` = `_host_text(text,'claude','project')`.
- Every `.codex/agents/<a>.toml` present, for `a` in `_AGENTS` → `_claude_agent(...)`. A TOML parse failure → `ToolError(3)`.
- Every `.novel-notebook/workflows/*.md` → `_host_text(U,'both',source)`. Here `U` is the text with, for plugin, backticked `` `$novel-creator:novel-x` `` reverted to `` `$novel-x` ``. Require `_host_text(U,'codex',source) == current` (identity for the original layout); otherwise `ToolError(3, 'Unrecognized customized host rendering: <path>')`.
- An existing target equal to the desired output → no change. An existing differing `CLAUDE.md`/`.claude/skills/novel-*`/`.claude/agents/novel-*` → `ToolError(3)`.
- Marker add (original layout) or replace (plugin), listed last in `changes`.
- Validation and safety: mirror `notebook.update` for the format-1 project check, root/`.git` locality, legacy `.novel-creator` refusal, symlink/junction/hard-link refusal, link-target checks and the binding digest. The digest also includes `host`, `source` and the package resource hashes it used.

- [ ] **Step 1: Write failing tests:**
  - `test_preview_equals_native_both_layout`: for `language in ('en','is')` and `source in ('project','plugin')`: init a `codex` book; take a preview; the paths and actions equal the set difference against `initialize(..., host='both', skill_source=source)` (all `add`, workflows `replace`, marker last). The tree is unchanged after preview.
  - `test_custom_edits_carry_over_and_codex_files_unchanged`: append `"\nCustom: keep Þóra's voice.\n"` to `AGENTS.md`; the preview's planned `CLAUDE.md` bytes (expose via apply in Task 3, or a private `_plan(root)` returning `{path: bytes}`) contain that line, and no `AGENTS.md`/`.agents`/`.codex` path appears in `changes`.
  - `test_mirrors_only_present_resources`: delete `.codex/agents/` and `.agents/skills/novel-retro/` (commit); preview has no `.claude/agents/*` and no `.claude/skills/novel-retro/*`.
  - `test_existing_claude_files`: a differing `CLAUDE.md` → `ToolError` code 3. `.claude/settings.json` present → not in `changes` and accepted.
  - `test_refusals_write_nothing`: claude-only book, invalid marker, `host='codex'` (code 2), nested folder path, legacy `.novel-creator` dir, and a plugin workflow edited so the round trip fails. Each raises, and a snapshot of all file bytes is unchanged.
  - `test_both_marker_is_already_current`: a native `both` book → `already_current` True, `changes == []`.
  - `test_crlf_checkout_converts`: rewrite AGENTS.md and a workflow with CRLF; preview succeeds.
- [ ] **Step 2: Run** `python -m unittest tests.integration.test_notebook_add_host -q`. Expect FAIL (module missing).
- [ ] **Step 3: Implement preview in `notebook_host.py`.**
- [ ] **Step 4: Run the same command.** Expect PASS for the preview tests.

### Task 3: Apply, resume and follow-on compatibility

**Files:**
- Modify: `src/novel_creator/notebook_host.py`
- Test: `tests/integration/test_notebook_add_host.py`

**Interfaces:**
- Consumes/Produces: `add_host(..., apply=True, preview_id=ID, expected_head=SHA)`. `apply` requires both, else `ToolError(2)`. A stale ID/HEAD → `ToolError(3, ...preview is stale...)`. On success `applied=True, ready=True`, and next_action says changes are uncommitted: review and checkpoint with the usual scoped Git workflow, then open the folder in Claude Code (and reload in Codex).

- [ ] **Step 1: Write failing tests:**
  - `test_apply_equals_native_both_layout`: for en/is × project/plugin, after applying, every file's bytes equal a same-version `initialize(host='both')` book, except `notebook/*` titles/paths, compared after replacing the title. `git status --porcelain` shows only untracked/modified framework paths. HEAD and `.git/index` bytes are unchanged.
  - `test_stale_preview_and_moved_head_refuse`: a wrong ID → code 3; a commit after preview → code 3; nothing written.
  - `test_partial_apply_resumes`: patch the file write to raise on the 3rd change → `ToolError` code 5 with `written_paths`, and the marker is still absent. A fresh preview lists only the remaining paths; applying it completes; the result is equal to the native layout.
  - `test_follow_on_maintenance_accepts_converted_book`: after applying and a test commit, `novel_creator.debug.setup(root)` succeeds, and `novel_creator.notebook_side_character.update(root)` preview succeeds without error for project and plugin.
- [ ] **Step 2: Run** `python -m unittest tests.integration.test_notebook_add_host -q`. Expect the new tests to FAIL.
- [ ] **Step 3: Implement apply.** Re-check HEAD and the index before every write (as `notebook.update.check_git_state`). Add new files with `open('xb')`. Replace with temp file + `os.replace` after identity/content re-checks. Write the marker last.
- [ ] **Step 4: Run** `python -m unittest tests.integration.test_notebook_add_host tests.unit.test_notebook_host_render tests.integration.test_notebook_hosts -q`. Expect PASS.

### Task 4: CLI subcommand

**Files:**
- Modify: `src/novel_creator/cli.py`
- Test: `tests/contract/test_notebook_cli.py`

**Interfaces:**
- Consumes: `novel_creator.notebook_host.add_host`.
- Produces: `novel-creator notebook add-host {claude} --path PATH [--apply] [--preview ID] [--expected-head SHA] [--json]`, all `Once`/`SwitchOnce`. Human output mirrors `notebook update`: the first line is `Claude Code host added: <path>` when applied, else `Add-host preview: <path>`, then `Reviewed HEAD`, `Preview ID`, one `action: path` line per change, then next_action. An empty `--path` → `ToolError(2)`.

- [ ] **Step 1: Write failing tests:** `test_add_host_dispatch` (patch `novel_creator.notebook_host.add_host`; check the kwargs for preview and apply), `test_add_host_rejects_other_hosts_and_repeats` (`codex`, repeated `--path`/`--json` → code 2, not called), `test_add_host_human_output`.
- [ ] **Step 2: Run** `python -m unittest tests.contract.test_notebook_cli -q`. Expect FAIL.
- [ ] **Step 3: Implement the parser and dispatch,** beside the `notebook update` branch.
- [ ] **Step 4: Run the same command.** Expect PASS.

### Task 5: Documentation

**Files:**
- Modify: `docs/upgrading-projects.md` (new section "Adding Claude Code to an existing notebook (unreleased)"), `docs/functionality.md` (marketplace paragraph: existing notebooks can now add Claude Code; legacy port, project→plugin source switching and Claude→Codex remain deferred), `docs/plugin-marketplaces.md` (adoption sentence), `README.md` (one-line pointer under "New story notebook").

The content covers: the preview → apply sequence with exact commands; what changes and what doesn't; refusals; that the book becomes `host: both`, so the older focused `notebook update` then refuses it, and you should run focused updates first; checkpointing afterwards; opening in Claude Code. Labels: unreleased, available after the next published version, with native Claude Code discovery unverified.

- [ ] **Step 1: Write the docs.**
- [ ] **Step 2: Check links** with a script that resolves every relative Markdown link in the changed files, and run `git diff --check`. Expect no broken links and no whitespace errors.
