# Novel Creator plugin

Create independent story notebooks and use focused writing methods in Codex or
Claude Code. The 0.11.0 candidate adds the `novel-creator notebook add-host
claude` command, which lets an existing Codex notebook also work in Claude Code;
its plugin entries are otherwise unchanged from 0.10.11. The permanent plugin
name is `novel-creator` in `novel-creator-marketplace`.

The 0.11.0 candidate is unpublished. The latest published plugin source is the
annotated `v0.10.11` tag, and 0.10.11 is the latest CLI on PyPI.
[0.11.0 release notes](https://github.com/bjarkig82/novel-creator/blob/main/docs/releases/0.11.0.md) ·
[Adding Claude Code to an existing notebook](https://github.com/bjarkig82/novel-creator/blob/main/docs/upgrading-projects.md#adding-claude-code-to-an-existing-notebook-0110-candidate)

Historical version 0.9.0 was verified published on PyPI, 2026-11-12. Its
[GitHub release](https://github.com/bjarkig82/novel-creator/releases/tag/v0.9.0)
includes both qualified distributions and plugin/marketplace ZIPs, with all four
public asset downloads, hashes and sizes verified. It supports Windows and Linux
with Python >=3.11 and Git >=2.39. Native host discovery, active-chat reload,
conversations and literary quality remain unverified.
Runtime setup normally installs the exact manifest version from PyPI. Use
`--wheel PATH` for an unpublished local candidate or explicit local
validation; report the actual setup error if the pinned version is unavailable.
No provider keys, MCP server, per-turn Python runtime, or global settings are required.

Start with `setup`, using the enabled host's skill discovery. Writing examples:
Codex `$novel-creator:novel-character`; Claude Code
`/novel-creator:novel-character`. Ordinary conversation can continue after setup.
Project creation does not automatically switch the host to the new folder.
Native specialist controls depend on the host's actual available capabilities.

The [setup skill](skills/setup/SKILL.md) and [runtime reference](references/setup.md)
describe prerequisites and safe recovery. The [project routing reference](references/notebook.md)
explains explicit book selection and cached skill paths. Keep the plugin cache
separate from story folders. Existing legacy novels and adoption of standalone
notebooks are deferred; setup creates only a new destination.

Help and Analyze are read-only; Clarify saves clear answers one question at a
time; Outline requires explicit invocation. Other writing entries preserve
writer authority, existing prose and scoped history through book snapshots.

Character development returns one bounded numbered batch of proposed profile
prose. Drafts and revisions stay in chat until explicit approval to save current
or selected additions. Use `$novel-creator:novel-character-develop` in Codex or
`/novel-creator:novel-character-develop` in Claude Code. Existing plugin books
need the repository's `docs/character-development.md` manual snapshot update;
upgrading cached entries alone leaves their snapshots and instructions pinned.
