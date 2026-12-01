# Development

This is a single-maintainer Python project. Use a short plan when useful, make a
focused change, run relevant checks and review the diff. Small fixes need no
separate planning document. Repository instructions are in [AGENTS.md](../AGENTS.md).
The [functionality guide](functionality.md) describes current behavior and limits;
writer onboarding starts at [start here](../workflows/start-here.md).

## Local setup

Use Python 3.11+ and Git 2.39+. From the checkout on Linux Bash:

```bash
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-lock.txt
python -m pip install -e '.[test]'
python -m novel_creator --help
python -m unittest tests.unit.test_notebook_contract -q
```

The test command is a concrete focused example. Select the modules or individual
cases affected by your change and their direct dependencies, following the
[focused testing policy](../AGENTS.md#focused-testing-policy). Expand focused
checks if failures or affected behavior warrant it. Documentation-only changes
normally need reference/link and diff whitespace checks.

On Windows PowerShell, create the environment with `py -3 -m venv .venv` and
activate `.venv\Scripts\Activate.ps1`. If activation is blocked, invoke
`.venv\Scripts\python.exe` directly; no execution-policy change is required.
Use shell-appropriate quoting and disposable novel destinations outside this
checkout and every other Git repository. Initialization requires an existing
Git author/committer identity and does not set one globally.

Tests use temporary repositories and local test identities; they need no model
credentials. Host conversations require the actual Codex capabilities documented
by the installed adapter. Do not copy credentials or disable sandboxing to make
a test work. On Windows, if temporary-directory access is blocked, select an
ordinary writable temporary location for the test process and retain the failure
and environment details. Some real-host saves may require scoped filesystem access.

Debug reports label the saved environment as captured at session start, using
`session.json`'s `started_at`. Package/Python/platform values remain the original
startup snapshot, including when an older session is exported after an upgrade.
Later operations do not refresh it, and it cannot identify each operation's
runtime. Compare explicit later observations separately when investigating an
upgrade; do not replace historical metadata with the exporting runtime.
The label ships in 0.10.3; public 0.10.2 exports still use the
earlier `Environment` heading.

### Retrospective network settings

Optional legacy retrospective Git and GitHub CLI subprocesses preserve the host's
existing `HTTP_PROXY`, `HTTPS_PROXY`, `ALL_PROXY` and `NO_PROXY` settings, including
their lowercase forms. They also preserve `SSL_CERT_FILE`, `SSL_CERT_DIR`,
`REQUESTS_CA_BUNDLE`, `CURL_CA_BUNDLE`, `GIT_SSL_CAINFO` and `GIT_SSL_CAPATH` for
custom certificate authorities. These settings supplement existing authentication;
they do not configure credentials or grant network access.

The subprocess environment remains an explicit allowlist. Caller environment
overrides for the repository, GitHub host, Git configuration and TLS verification
disabling are excluded. Global/system Git configuration stays disabled and prompts
stay off. A proxy or certificate failure still stops the contribution operation;
inspect it without exposing proxy credentials, tokens or private writing.

Synthetic child-process regression checks require no GitHub requests:

```bash
python -m unittest tests.contract.test_retro_transport tests.contract.test_retro_github -q
```

## Packaging

For resource-inclusion changes, build the affected artifacts and perform targeted
content and isolated install checks for the changed resources in both wheel and
source distribution. Select checks that exercise the affected packaging behavior.
The complete wheel verifier below also runs broad legacy and update journeys;
it is a release gate, not a routine check for each task, review, commit or push.

For new package release preparation before publication (or an explicit user
request), run the full Linux suite and complete wheel verification from the configured
environment. Windows runs full or compatibility coverage according to the
[source-bound release policy](testing-and-completion-guide.md#windows-release-selection);
use candidate input `windows_suite: full` to request full Windows coverage.
Compatibility coverage does not establish full Windows qualification.
The local full-suite/build commands are:

```bash
python -m unittest discover -q
python -m pip wheel . --no-deps --wheel-dir dist
python tests/verify_wheel.py dist/novel_creator-0.10.9-py3-none-any.whl
```

Use the actual versioned filename produced by the build. The wheel verifier
installs outside the checkout and checks resource bytes and independent project
behavior. The release workflow also checks source distributions and production
installation. Preserve all release workflow gates and any required full coverage
checks. Local builds do not establish publication or actual Codex behavior.
See [testing guidance](testing-and-completion-guide.md) and
[the release workflow](../.github/workflows/package-release.yml).
For every requested PyPI release, prepare versioned notes and update the
[release history](releases/README.md) following the
[release documentation requirements](../AGENTS.md#pypi-releases).

### Plugin artifacts and installation checks

[0.10.4](releases/0.10.4.md) was published on 2026-11-19 after full Linux and
Windows qualification. The public files match the qualified candidate.
[Release evidence](../tests/evaluations/release-0.10.4.md)

Generate manifests/catalogs
and deterministic archives from the package version, then check for drift
without writes:

```text
python scripts/build_plugins.py
python scripts/build_plugins.py --check
```

These local build examples alone do not establish publication or qualification.
The current default outputs are
`dist/novel-creator-plugin-0.10.9.zip` (plugin root) and
`dist/novel-creator-marketplace-0.10.9.zip` (both catalogs and the plugin tree).
Use `--output DIR` for a disposable destination. Both archives exclude runtime
caches, credentials and bytecode. `tests.contract.test_plugin_bundle` checks
manifest/version consistency, all nineteen entries (seventeen writing skills, audiobook configuration
and setup) and relative links, actual ZIP membership, wheel resources and
source-distribution inputs; it also rebuilds the
plugin from the extracted source distribution. Focused checks are:

```text
python -m unittest tests.unit.test_plugin_bootstrap tests.contract.test_plugin_bundle tests.integration.test_notebook_hosts tests.integration.test_notebook_update -q
```

The following opt-in helpers perform real installations into temporary runtimes
and books, outside the checkout. They can download dependencies; the previous
release helper also downloads frozen hash-verified public 0.7.2, 0.8.0, 0.9.0,
0.10.0, 0.10.1, 0.10.2 and 0.10.3 wheels unless `--previous-wheel PATH`, `--previous-080-wheel PATH`,
`--previous-090-wheel PATH`, `--previous-0100-wheel PATH`,
`--previous-0101-wheel PATH`, `--previous-0102-wheel PATH` and `--previous-0103-wheel PATH` supply them locally.
They are not unittest discovery
modules. They need Python 3.11+, Git 2.39+ and Windows/Linux; they set disposable
Git identities only in subprocess environments and do not modify global settings.

```text
python tests/verify_plugin_install.py --wheel dist/novel_creator-0.10.9-py3-none-any.whl --report /tmp/plugin-install.json
python tests/verify_marketplace_previous.py --wheel dist/novel_creator-0.10.9-py3-none-any.whl --sdist dist/novel_creator-0.10.9.tar.gz --report /tmp/marketplace-previous.json
```

On Windows choose a writable report path such as `$env:TEMP\plugin-install.json`.
Both helpers accept `--plugin PATH`; point it at the actual installed cache to
qualify cached bytes rather than the default source plugin. The first verifies
runtime creation/reuse, English/Icelandic dual-host plugin notebooks, links,
clean Git state and updater refusal without mutation. The second creates real
0.7.2 and 0.8.0 standalone notebooks, applies the installed candidate's supported update,
and checks custom instructions, story files, HEAD and unrelated staging with no
implicit marketplace adoption. The same gate executes the documented manual procedure
in actual public 0.8.0 notebooks for all twelve host/source/language layouts
under installed wheel and source-distribution runtimes. It checks rendered
resource bytes, conflicts, retry, story/custom directions, index and HEAD.
For release 0.10.1 it also executes the exact
[version-pinned session-guidance procedure](https://github.com/bjarkig82/novel-creator/blob/v0.10.1/docs/session-guidance-upgrade.md) against public 0.10.0
notebooks across all twelve layouts, checks actual skills/links and preservation,
and exercises new legacy setup and the explicit previous-release legacy update
under installed wheel and source-distribution runtimes. The older focused
notebook method updater remains distinct from that manual guidance refresh.
The same gate retains those historical journeys and adds public 0.10.1 delivery
under both artifacts: all twelve host/source/language feature-only side-character
and issue-retrospective setups, the two default-layout notebook updates, new
legacy setup and explicit offline trusted-artifact legacy updates. It compares
installed resource bytes and routing/links, preserves writer data, custom roots,
history and raw staging, and checks current/no-op and customized/stale/unsafe
refusals. Current session-guidance checks run their documented reviewed issue
setup prerequisite first.
The 0.10.3 gate also checks actual public 0.10.2 upgrades: new/existing legacy
and notebook delivery, all twelve notebook layouts, issue setup followed by the
exact six-guide procedure, preservation and customized/stale/unsafe refusals.
The [0.10.4 release](releases/0.10.4.md) adds hash-verified public 0.10.3
initialization and upgrades under both installed artifacts. The gate checks the
single conversation-guide refresh in all twelve notebook layouts, targeted
refusals and preservation, and new and updated legacy brainstorming/resume
guides. The [0.10.5 release](releases/0.10.5.md) adds hash-verified public
0.10.4 initialization and upgrades under both installed artifacts. It checks
the exact notebook issue-setup paths, refreshed guides and skill files, routing,
links, protected custom resources and preservation for all twelve layouts. It
also checks new legacy setup and the reviewed legacy framework update. Each
artifact now runs eight source journeys. Native discovery, conversations and
writing quality need direct observation.

Use the [marketplace guide](plugin-marketplaces.md) for host installation and
matching local wheel bootstrap. In release preparation, preserve the full Linux
suite, complete rebuilt-wheel verifier and all existing workflow gates. CLI and
resource changes select full Windows qualification under the
[Windows release policy](testing-and-completion-guide.md#windows-release-selection).
See the [release notes and remaining limits](releases/0.10.2.md).

### Completing GitHub release assets

The manually dispatched [0.9.0 GitHub assets workflow](../.github/workflows/github-release-assets-0.9.0.yml)
completes the published 0.9.0 package release using the normal Actions token.
Its [reviewed selection](../.github/release-assets-0.9.0.json) pins candidate run
43307264896, attempt 1, artifact 13982904277, qualified source
`73973ea1a15dadf38a2123511e420b35fcb3c9fd`, successful publish run
43318747681 attempt 2, the verified annotated tag object and exact ZIP hashes.
[Asset run 43321912238, attempt 1](https://github.com/bjarkig82/novel-creator/actions/runs/43321912238/attempts/1)
completed successfully; the public release and all four independent asset downloads,
hashes and sizes are verified. Dispatch has no inputs and does not
publish to PyPI or replace any package release gate.

The earlier [0.8.0 workflow](../.github/workflows/github-release-assets.yml) and
[selection](../.github/release-assets-0.8.0.json) remain frozen for that release's
recovery/completion; never repoint their pins to a new version.

The helper runs the qualified source's `verify-remote` against the downloaded
candidate, requires successful Windows/Linux public-install checks at the same
source, verifies the remote annotated tag and both public PyPI archives, and
rebuilds the two deterministic plugin ZIPs from the verified candidate sdist.
The workflow's current checkout supplies only the helper and reviewed selection;
it supplies no release payload. An existing public release is reused only after
its exact four-asset inventory and downloaded bytes match. Missing or different
assets fail without replacement; tags are never created, moved or deleted.

For a local read-only rehearsal, use a separate checkout at the selected source,
the downloaded candidate directory, a fresh output directory and a GitHub token
with read access:

```text
python scripts/github_release_assets.py --selection .github/release-assets-0.9.0.json --source QUALIFIED_CHECKOUT --candidate CANDIDATE_DIR --output FRESH_OUTPUT_DIR
python -m unittest tests.contract.test_github_release_assets -q
```

Only `--publish` permits creation of the GitHub release and upload of its four
assets. The helper never overwrites an existing release asset. A partial or
mismatched release requires investigation; rerunning cannot silently repair it.
These checks remain automated evidence, with the native host limits stated in
the generated release notes.

## Compatibility and evidence

Preserve legacy pinned resources, record identity, history, writer authority and
unrelated staged work. A package upgrade does not update a book. Notebook setup
is independent of legacy persistence; ordinary notebook writing has no transcript
capture or legacy runtime dependency. Explicit session debugging is a separate
optional installed-package recorder; leave it off unless requested.

Debugging resources ship in both wheel and source distributions. Focused checks
include `tests.unit.test_debug`, `tests.contract.test_debug_cli`, notebook setup
and resource checks, and `tests.integration.test_notebook_package` for isolated
wheel/source-distribution start, capture and ZIP export. Choose the applicable
modules after inspecting the change. Package-measured phases and agent-recorded
observations must stay distinct; a live Codex smoke test is needed before claiming
public conversation capture in that host. No debug test needs model credentials,
external uploads or a real writer's novel. See
[debugging guidance](../notebook/workflows/debugging.md) for capture boundaries.

Keep checks proportional to the change. Record failures and unsupported coverage
honestly; structural validity does not establish narrative quality. Read/save
latency targets were withdrawn by the owner; timings remain informational. The
published 0.6.0 release adds focused context retrieval, not a measured voice speed claim.
Use fresh `context --view working` and targeted complete records for legacy turns;
the unchanged default full view remains available for compatibility. Installed
wheel/clean-package probes exercise these views in the real pinned runtime and
check inclusion of `memory.py`. See the
[working-context guide](../workflows/working-context.md) and
[release notes](releases/0.6.0.md). No novice recruitment is required for this
single-user project.

Detailed historical observations remain available in
[legacy functional qualification](../tests/evaluations/final-functional-qualification-20261028.md),
[host capture evidence](../tests/evaluations/host-capture.md),
[update qualification](../tests/evaluations/existing-book-update-qualification.md),
[update host evidence](../tests/evaluations/existing-book-update-host.md),
[retrospective qualification](../tests/evaluations/automatic-retrospectives-qualification.md)
and [notebook evidence](../tests/evaluations/agent-story-notebook.md).
Historical task numbers, blocked states and timing targets describe those runs;
use current functionality and evidence scope when reporting today's status.

<a id="unreleased-issue-retrospective-delivery"></a>

## Issue retrospective delivery (0.10.2)

`retro_issue_setup.py` provides explicit format-1 notebook preview/application.
`retro_issue_provenance.py` pins trusted shipped workflow fingerprints from local
0.10.0/0.10.1 artifacts and pre-feature source. Unknown custom resources refuse
replacement. Setup binds bytes/file identities, rendered output, root/Git identity
and HEAD, preserves story/staging/history and exposes partial-state recovery.
The [installed workflow](../workflows/retrospective.md) owns current-session
opt-in, diagnostic/privacy review, exact approval, semantic duplicate comparison
and host-assisted upload. Host attestations cannot prove human observation,
subjective quality, native discovery or uploaded byte integrity. Test transports
must never invoke production GitHub operations. Focused delivery/artifact checks
do not replace release gates or full Linux qualification.
