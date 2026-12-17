# Marketplace setup for new notebooks

The **0.10.9 plugin** is available from the annotated `v0.10.9` source tag.
The matching Python package is available on PyPI. [Release notes](releases/0.10.9.md) ·
[Project upgrades](upgrading-projects.md#upgrade-to-0109)

The 0.10.9 plugin has nineteen entries. Alongside setup and the seventeen
writing entries, `novel-audiobook` helps choose and save narration defaults
when used with the matching 0.10.9 CLI.
The bootstrap requests the exact installed plugin manifest version from PyPI. The
in-repo 0.11.0 candidate plugin therefore requests 0.11.0, which is installable
only after publication; until then use the published tagged plugin or `--wheel`
with a local candidate wheel. `--wheel` remains available
for explicit matching local-artifact validation. Existing plugin books need the
[explicit resource updates](upgrading-projects.md) after updating/enabling the
matching plugin. Cached plugin or Python upgrades alone leave snapshots pinned.
Native plugin enablement and discovery require observation in the actual host.

**Historical 0.9.0 delivery:** published 2026-11-12, it added Character development as the
fifteenth writing entry (sixteen entries including setup). Its drafts/revisions
stay in chat until explicit approval to save current or selected additions.
Use `$novel-creator:novel-character-develop` in Codex or
`/novel-creator:novel-character-develop` in Claude Code. New notebooks receive
the workflow; existing plugin books require the [explicit manual snapshot update](character-development.md#manually-install-into-an-existing-format-1-notebook)
after upgrading/enabling the plugin. Cached plugin updates alone do not rewrite
books. See [release notes](releases/0.9.0.md).

For 0.9.0, full Windows/Linux automated qualification, both public package installation
checks and an independent clean public installation passed. Public wheel/source
hashes and the annotated source tag are verified. The
[GitHub release](https://github.com/bjarkig82/novel-creator/releases/tag/v0.9.0)
contains both qualified distributions and plugin/marketplace ZIPs; all four public
asset downloads, hashes and sizes are verified. The earlier isolated Claude Code
GitHub marketplace
installation reported fifteen skills for 0.8.0; that historical observation does
not establish 0.9.0 or 0.10.1 host inventory. Native Codex/Claude Code conversations, GUI
discovery/reload and specialist interaction remain unverified; CLI installation
and file checks do not establish them.

The plugin creates new independent Markdown notebooks. An existing Codex
notebook can add Claude Code with the 0.11.0 candidate (unpublished)
[`notebook add-host` command](upgrading-projects.md#adding-claude-code-to-an-existing-notebook-0110-candidate);
a legacy-format host port, switching project skills to plugin skills, macOS, MCP
and public-directory submission are deferred. Existing stories continue through
their installed standalone instructions and
[supported update paths](upgrading-projects.md).

## Install the plugin

For the 0.10.9 plugin, clone the tagged marketplace to a separate
folder. Use its full absolute path when adding it to either host.

```text
git clone --depth 1 --branch v0.10.9 https://github.com/bjarkig82/novel-creator.git /absolute/path/to/marketplace
```

In Codex CLI 0.163.0 the install command is `plugin add`.

```text
codex plugin marketplace add /absolute/path/to/marketplace
codex plugin add novel-creator@novel-creator-marketplace
```

In Claude Code:

```text
claude plugin marketplace add /absolute/path/to/marketplace
claude plugin install novel-creator@novel-creator-marketplace
```

Repository availability and PyPI availability are separate: installing the
plugin does not prove the matching Python package has been published.

The permanent plugin name is `novel-creator` and the catalog is
`novel-creator-marketplace`. Enable the plugin in your actual host and inspect
its available skills. The 0.10.9 plugin contains `setup`, seventeen
writing entries and `novel-audiobook`. Setup installs the six writing roles in
the book, so the plugin inventory itself can report zero agents. Expected writing invocation syntax is Codex
`$novel-creator:novel-help` and Claude Code `/novel-creator:novel-help`.
Native menu discovery and these invocations still need confirmation in the
target hosts. Ordinary conversation can continue after setup.

## Create a notebook

Ask the enabled plugin to create a new English or Icelandic notebook, providing
an absolute destination and a working title. An idea is optional. Setup requires
Python 3.11+, Git 2.39+ and your existing Git author/committer identity. It checks
that the destination is new, its parent exists and it is outside every existing
Git repository. It does not request a model key or alter global Git settings.

The agent runs the plugin's standard-library bootstrap using a compatible
Python. Without `--wheel`, it installs the exact plugin manifest version from
PyPI through the configured package index:

```text
python /absolute/path/to/plugin/scripts/bootstrap.py --novel "/path/to/My Novel"
```

For optional local artifact validation, add a matching checkout or extracted
marketplace archive by absolute path in a test host. Supply the corresponding
wheel to its installed bootstrap.

```text
python /absolute/path/to/plugin/scripts/bootstrap.py --wheel /absolute/path/to/novel_creator-0.10.9-py3-none-any.whl --novel "/path/to/My Novel"
```

Here `/absolute/path/to/plugin` is the installed plugin directory, not the
catalog root. Choose the actual compatible Python command on your system.
Bootstrap returns JSON containing `data.runtime_python`, `version` and `reused`.
The agent uses that returned interpreter to run:

```text
RUNTIME_PYTHON -m novel_creator notebook init "My Novel" --path "/path/to/My Novel" --language en --host both --skill-source plugin --json
```

Use `--language is` for Icelandic and optional `--title` for another working
title. The direct CLI also accepts `--host codex`, `--host claude` and
`--skill-source project`; omitting both options preserves the original
Codex/project setup. Never initialize over an existing notebook to change hosts.

The runtime is an isolated virtual environment for the exact plugin version,
outside the plugin cache and the book. Windows uses
`%LOCALAPPDATA%/NovelCreator/runtimes/VERSION`; Linux uses
`$XDG_CACHE_HOME/novel-creator/runtimes/VERSION`, falling back to
`~/.cache/novel-creator/runtimes/VERSION`. Reuse checks the installed version,
dependencies and installation source; a local wheel's SHA-256 binds its
provenance. A changed candidate wheel or switching from wheel to PyPI needs a
separate cache location. Proxy, CA and package-index transport settings are
preserved while pip destination overrides are excluded. See the
[runtime reference](../plugins/novel-creator/references/setup.md).

If the pinned version is missing from the index, report that actual failure;
use a matching local wheel only when it is available for the intended setup.
Install or upgrade the separate 0.10.8 package in your configured environment:

```text
python -m pip install --upgrade novel-creator==0.10.8
```

If setup fails, preserve its partial files and follow the reported recovery
instructions. Known same-source runtime setup can retry its owned partial
environment. Do not blindly delete runtime/book directories, remove an active
lock or repeat successful initialization. The bootstrap creates a runtime;
notebook initialization is a separate step.

## Write in the selected book

Open the initialized book folder itself in the host. Read its applicable
`AGENTS.md`/`CLAUDE.md`, linked workflow snapshots, `notebook/project.md` and
`notebook/working-summary.md` before continuing. Setup cannot guarantee an
automatic host project switch or access to another folder.

The development plugin also offers `novel-audiobook` for narration settings.
Its seventeen writing entries cover book ideas, premises, characters, plots, settings,
outlines, role selection, scenes, chapters, research, review, clarification,
analysis, help, character profile development, complete side-character profiles
and session issue retrospectives. The six roles are orchestrator,
brainstormer, researcher,
scene writer, chapter writer and reviewer. Their native selection and ongoing
specialist turns depend on the host. Help and Analyze remain read-only; Clarify
offers concise suggestions plus custom answers, and only clear writer choices
become accepted facts. Outline stays explicit-only. No per-turn Python or MCP
server is needed; writing uses the host's native file and Git tools.

Plugin notebooks contain host-specific root instructions and role files but no
duplicate `.agents/skills` or `.claude/skills`. Their
`.novel-notebook/integration.json` records the layout version, host selection and
skill source. Cached plugin entries select the intended book explicitly and use
its pinned `.novel-notebook/workflows/`, never a book inferred from the cache path.

## Updates and removal

A plugin update changes cached entries. It does not update a book's saved
workflow snapshots, instructions, role files, prose or Git history. Installing
or upgrading the Python package also leaves books unchanged. Uninstalling the
plugin leaves book data and its independent runtime in place; plugin entries
then require re-enabling a compatible plugin before use.

For existing 0.10.6 plugin notebooks, the [0.10.7 project refresh](upgrading-projects.md#upgrade-to-0107)
covers the notebook's conversation and retrospective guide snapshots. For
earlier notebooks, see the [0.10.6 project refresh](upgrading-projects.md#upgrade-to-0106)
for the separate character guidance step.

The older focused notebook updater supports the original standalone Codex/project layout,
including focused Clarify/Analyze/Help resources and Character development.
It refuses host/plugin integration layouts before writing and is not a marketplace
adoption tool. For Character development in existing plugin or other supported
host layouts, follow the [manual update](character-development.md#manually-install-into-an-existing-format-1-notebook)
with the selected package and matching enabled plugin. This changes only
the feature workflow and bounded root sections and retains older Help; it does
not migrate the whole book snapshot. Existing legacy books use their reviewed
updater without this notebook-only method; see the [upgrade guide](upgrading-projects.md).

For revised 0.10.1 session guidance in existing plugin books, follow the exact
[version-pinned manual preview/apply procedure](https://github.com/bjarkig82/novel-creator/blob/v0.10.1/docs/session-guidance-upgrade.md). It supports all
selected hosts/languages and keeps skills and role files intact. It is separate
from the older method updater and refuses customized snapshots or retained legacy
state. After verified changes, reread selected `AGENTS.md`/`CLAUDE.md` and linked
workflows, inspect actual enabled entries, and use the host's supported
reload/reopen controls, possibly a new chat. File checks do not prove native
discovery, reload, voice delivery or specialist behavior; unsaved chat drafts
have no guaranteed recovery.

For 0.10.2 side-character profiles, follow the [feature-only procedure](side-characters.md#install-or-update-0102).
For issue retrospectives, use the separate [issue-setup preview/application](upgrading-projects.md#session-issue-retrospectives-in-0102).
Both cover supported Codex/Claude Code/both and project/plugin layouts; inspect
actual selected roots, skills/plugin entries and linked book workflows, then
reread/reload them in the host. The [0.10.3 six-guide procedure](session-guidance-upgrade.md)
requires issue setup first. These operations make no notebook save or commit and
do not enable capture, automatic participation or publication.

See [release notes](releases/0.10.2.md),
[development checks](development.md#plugin-artifacts-and-installation-checks) and
[historical 0.9.0 qualification evidence](../tests/evaluations/release-0.9.0.md) for exact scope.
