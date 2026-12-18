# App functionality

Novel Creator helps a writer develop a novel through conversation in Codex. Each
novel has an independent local Git repository. There are two writing formats:
legacy structured records and the newer Markdown notebook. Installing a package
never silently replaces the resources pinned into an existing novel.

Start with the [beginner guide](../workflows/start-here.md) or
[everyday writing](../workflows/everyday-writing.md). Legacy setup and update
commands are in [getting started](../workflows/getting-started.md).

Version 0.10.2, published 2026-11-16, adds a bounded
[complete side-character profile](side-characters.md) mode for equipped legacy
novels and format-1 notebooks: a short optional intake, one provisional practical
profile, then revision/cancellation or one explicit save. Legacy sourced capture
and notebook chat-only drafts retain their distinct save rules. Package/plugin
installation alone leaves existing books pinned; host behavior remains unverified.
The release restores author-approved [session issue retrospectives](#session-issue-retrospectives-0102)
and retires automatic fix/PR production. See [release notes](releases/0.10.2.md)
for the complete comparison and [release evidence](../tests/evaluations/release-0.10.2.md)
for qualification and public-check status.

Version [0.10.3](releases/0.10.3.md), published 2026-11-16, adds
suggestion adaptation, readable individually addressable notes, proportionate
orchestration and retrospective publication next steps. Full Linux and full
Windows qualification, public hashes/installs and annotated source tag are verified. Follow the [complete four-format update sequence](upgrading-projects.md#session-usability-guidance-in-0103-candidate),
including issue setup then the six-guide refresh for existing 0.10.2 notebooks.

## Check topic-index counts on demand

From a 0.10.6 runtime, run this command with the folder
that contains `notebook/`. It works for new and existing format-1 notebooks,
including those created with 0.10.5. No project update is needed.

```sh
novel-creator notebook check-index --path "/path/to/My Novel"
```

The checker reads existing count tables in `notebook/working-summary.md` and
follows each row's topic link. For example:

```markdown
| Topic | Accepted | Proposed | Rejected | Open questions | Resolved questions |
| --- | --- | --- | --- | --- | --- |
| keeper [Alex](topics/keeper.md) | 5 | 1 | 0 | 1 | 1 |
```

The numeric columns can appear in any order or be omitted. Additional text
columns can carry navigation details such as notes or the last update. Icelandic labels
include Efni, Samþykkt, Tillögur, Hafnað, Opnar spurningar and Leystar spurningar.
The checker counts current Item-ID blocks in the linked file and skips fenced
examples and historical sections headed Revisions, Revision history, Breytingasaga
or Endurskoðanir. Each mismatch identifies the owning topic, the displayed counts
and the correct totals for all five states. Unreadable or unsupported rows are
reported separately. With no count rows, it reports zero checked.

Add `--json` for machine-readable results. Exit 0 means all checked counts agree
or there were no counts to check. Exit 1 means a mismatch or an unavailable
comparison. This optional command reads working-tree files and leaves notes and
Git staging untouched. It applies only to Markdown notebooks.

## Marketplace integration (0.8.0)

Version 0.8.0 is published, 2026-11-12. It adds Codex and Claude Code plugins for
**new notebooks** on Windows/Linux, retaining fourteen writing methods and six
writing roles.
Setup uses a separate exact-version Python runtime, then creates host
instructions, role files and pinned shared workflows. Plugin books carry
`.novel-notebook/integration.json` and no duplicate project-local skills.
Cached entries select the book explicitly. Help and Analyze remain read-only;
Clarify retains suggestions/custom answers and writer authority. Outline stays
explicit-only. See [marketplace setup](plugin-marketplaces.md).

Direct notebook setup accepts `--host codex|claude|both` and
`--skill-source project|plugin`; omitted options retain Codex/project defaults.
Installing/updating a package or plugin leaves existing book resources and data
unchanged. Existing legacy books and original-layout notebooks retain their
[supported explicit updates](upgrading-projects.md); the older focused notebook updater
refuses host/plugin layouts before writing and is not an adoption tool. New and
existing legacy books remain standalone, and existing notebooks keep their
installed routing. Existing Codex notebooks can add Claude Code with the
0.11.0 [`notebook add-host` command](upgrading-projects.md#adding-claude-code-to-an-existing-notebook);
a legacy host port, switching project skills to plugin skills, macOS, MCP and
public-directory submission remain deferred. For the published 0.10.x releases,
full Windows/Linux automated package qualification and public installations
passed, as they did for 0.11.0. Native GUI discovery,
authenticated conversations and specialist interaction remain unverified;
structural/install checks do not establish these behaviors.

## Chapter audiobooks

Ask “Make an audiobook of chapters 2–4” from the book’s chat. Novel Creator
reads the selected saved manuscript, including uncommitted edits, and uses an
approved chapter script when one is present. It writes one MP3 per selected chapter
under the book’s Git-ignored `audiobook/` folder. Open
the returned files in your media player. A new export replaces each selected
MP3 only after the complete replacement is ready. Each chapter ends with an
additional 0.75 seconds of silence after the generated narration.

The base package includes the Markdown parser for script preparation and
validation, which need no API key. Install the optional audiobook extra to
generate MP3s. See the [audiobook scripts installation and upgrade steps](upgrading-projects.md#audiobook-scripts).
In the book’s root, add one `OPENAI_API_KEY=your-key-here` line to its local
`.novel` file using your own OpenAI API key. Keep the other settings in that
file on separate lines and keep the file Git-ignored and untracked. Generation
sends the selected prose to OpenAI, can incur API charges, and produces
AI-generated narration.

The generator checks the
opening words of each narration chunk against the provider's audio transcript.
If the opening differs or the transcript is unavailable, it discards that
attempt and retries once (which can incur extra charges). If it still cannot
verify the opening, generation reports the failed chapter without replacing its
existing MP3. The check ignores casing and punctuation but can reject transcript
wording differences; it is not independent speech recognition or a guarantee
that the entire narration is verbatim.

For direct use, pass one `--chapter` per saved Markdown file under the book’s
`manuscript/` directory.
The following command exports `audiobook/chapters/chapter-two.mp3`.

```text
novel-creator audiobook generate --novel "My Novel" --chapter manuscript/chapters/chapter-two.md
```

For a second take, choose a new book-relative MP3 path under `audiobook/`
with `--output`. Pass exactly one chapter when using this option:

```text
novel-creator audiobook generate --novel "My Novel" --chapter manuscript/chapters/chapter-two.md --voice cedar --output audiobook/takes/chapter-two-cedar.mp3
```

An explicit output never replaces an existing take. With no `--output`, a
successful render still replaces the chapter's default MP3.

Notebook chats use the manuscript index to resolve titles, numbers, and ranges.
In legacy books, identify the saved chapter paths under `manuscript/`. Each
completed MP3 reports its source, `script` or `manuscript`. The command checks
all selected chapters before requesting audio. A draft, stale or invalid script
stops generation and identifies the affected chapter. Add `--manuscript-only`
to use the manuscript for the entire selection while you work on a script.
For a scripted export, add `--omit-scene-headings` to leave internal
top-level Markdown headings (levels 2–6) out of the MP3. It retains the first
chapter heading and the remaining text, voices, and delivery cues. Keep the
headings in the saved script: the command still validates the entire script
against the manuscript before omitting anything for playback. Every selected
chapter must have a ready script when using this option.
If synthesis stops partway through, the result lists the completed files and
identifies the failed chapter.

### Audition a saved excerpt

To compare voices or delivery without rendering a whole chapter, select a short
range of source Markdown lines from one saved chapter. Line numbers are one-based
and inclusive, counting headings and blank lines. Choose complete paragraphs
when possible. Only the selected lines are prepared and sent to OpenAI for
narration; separate delivery notes are also sent if set.

```text
novel-creator audiobook audition --novel BOOK --chapter manuscript/chapters/example.md --start-line 12 --end-line 16 --voice cedar --direction "Read with quiet curiosity."
```

Each audition uses one narrator voice and creates a distinct MP3 under
`audiobook/auditions/`; it does not replace a chapter MP3 or change the
manuscript, cast, or project settings. It reads the manuscript directly, so no
chapter script needs to be prepared or marked ready. To compare another voice,
rerun the command with the same line numbers and a different `--voice`.

### Casting and editable scripts

Ask the `novel-audiobook` skill to suggest a narrator and cast for the book.
It uses the book brief, character and style notes, prior casting and a saved
scene to suggest how the book should sound. A starting point is a hybrid cast
where the narrator plays most parts and selected recurring characters have
dedicated voices. Choose the cast for your book and review one editable sample
scene before expanding to chapters.

After you authorize saving, the skill can write the cast guide, sample and
chapter drafts under `audiobook-scripts/`. You can version these production
files with the book. The sample is a text preview and can supply reviewed
passages to a chapter draft where the source still matches. An audio audition
requires a separate request. Chapter scripts keep the prepared wording and
order from the manuscript, with playback cues and cast assignments in
separate fields. The skill flags uncertain speaker attribution for you to
resolve or accept as a narrator fallback. It uses neutral narration for
intentional ambiguity so the performance preserves the reveal.

For direct inspection and validation, use the book path and a selected saved
chapter. `source` reports the exact prepared text, file paths, chapter identity
and fingerprint that the script should use. `check` validates the coverage,
source and cast references. Add `--sample` to check the saved sample. Use
`mark-ready` after reviewing the chapter and resolving or accepting its
attribution flags.

```text
novel-creator audiobook script source --novel BOOK --chapter manuscript/chapters/example.md --json
novel-creator audiobook script check --novel BOOK --chapter manuscript/chapters/example.md --json
novel-creator audiobook script mark-ready --novel BOOK --chapter manuscript/chapters/example.md --json
```

Chapter scripts use stable chapter IDs in notebooks and mirror the
manuscript-relative paths in legacy books. When prepared chapter text changes,
ask the skill to refresh the script. It keeps reviewed cues where passages match
unambiguously, flags unmatched choices and saves authorized refreshes as drafts
for review. Valid direct cue or role edits preserve readiness. Shared casting
changes apply the next time you generate a chapter that uses the role.

<a id="voice-and-delivery-in-the-development-build"></a>

### Voice and delivery

Run `audiobook setup` for commented examples in `.novel`. Set `AUDIOBOOK_VOICE` for the book's narrator and
`AUDIOBOOK_DIRECTION` for delivery notes. Use one assignment per line.

```dotenv
AUDIOBOOK_VOICE=marin
AUDIOBOOK_DIRECTION="Read with quiet curiosity. Pause after important observations."
```

Use `novel-creator audiobook generate --help` for the supported Realtime voices.
A one-off narrator flag overrides the matching value in the script’s narrator
cast entry and then the book’s narration default. Roles without a dedicated
voice use the narrator voice. Roles with dedicated voices keep them, and the
most specific applicable delivery cue takes precedence. With no voice setting
the narrator is Marin. Delivery notes go to OpenAI alongside
the request. The generator sends the prepared chapter wording in its original
order. The provider produces the spoken performance.

```text
novel-creator audiobook generate --novel BOOK --chapter manuscript/chapters/example.md --manuscript-only --direction "Leave more room between dialogue turns."
```

Ask the optional `novel-audiobook` skill to suggest a narrator. It reads the
book brief, relevant style notes and a representative saved chapter, and explains
how its suggestion fits the writing. Choose a one-off trial or approve one or
both settings as book defaults. The skill uses a dedicated command that keeps
credentials and unrelated settings out of the chat.

For an active format-1 notebook with a retained legacy directory, add
`--format novel-notebook` to audiobook setup, script commands, generation, auditions and configuration.
The command checks notebook metadata and uses the selected notebook in place.

## Optional session debugging

Published 0.10.0 introduced opt-in debugging for both formats. Ask “start this session
with debugging” and later “stop debugging and export a report,” or use
`novel-creator debug setup|start|status|record|stop|export`. All commands select
`--novel PATH`; recording, stopping and exporting select `--debug-session ID`.
Use `record --input FILE` for batched agent observations and optional
`export --output PATH` for a chosen new local ZIP. See the
[legacy commands](../workflows/debugging.md) and
[notebook capture workflow](../notebook/workflows/debugging.md).

In a migrated notebook that retains legacy markers, `debug status --novel PATH
--debug-session ID --json` looks for session metadata for that ID in both
formats. If both contain metadata, rerun with `--format novel-notebook` or
`--format legacy`. Format selection applies to `debug status` only.
To list the notebook sessions in a mixed-format book, use `debug status --novel
PATH --format novel-notebook --json`. The list defaults to legacy when both
formats are present.

Novel Creator 0.10.8 supports `DEBUGGING=true` in the project's Git-ignored
`.novel` file. The agent checks it when writing starts and starts a fresh local
capture each session. Explicit stop pauses automatic capture until the next
session. The optional preference check uses the Novel Creator CLI. Notebook
writing continues with native tools if that runtime is unavailable.
[Configure new and existing projects](upgrading-projects.md#project-local-config-and-automatic-debugging).

**0.10.3 improvements:** `debug record --help` explains reserved
operation names, supported story paths
and snapshot phases. Both workflows include an executable UTF-8 JSON helper
usable from PowerShell without interpolating story text into commands. Check
exit status, `ok` and `data.recorded_sequences` before claiming capture or editing
after a before snapshot. Failed capture is a disclosed gap; a later snapshot
captures current bytes and cannot establish the original before state. Continue
ordinary writing safeguards and record `capture.gap` when recording is available.
These help/recipe improvements are absent from public 0.10.2. See the
[explicit delivery sequence](upgrading-projects.md#unpublished-session-usability-guidance)
for new setup, existing notebook preview/application and the existing legacy
published 0.10.3 update, followed by host reread/reload.

Capture includes available public messages, context actually retrieved, relevant
file snapshots before/after edits, role/handoff observations, saves, failures and
measured package-operation durations. Agent observations are labeled separately
from package measurements. Unknown host/model data and unobserved timing remain
unknown; gaps do not identify voice latency or its cause. Debugging adds overhead
and is not a complete host trace. Ordinary notebook writing uses native tools
with or without a recorder.

Sessions have independent IDs. A manual start or the configured preference
creates a new session. Interrupted logs remain available for partial export.
The ZIP contains `report.md`, metadata, `events.jsonl` and content attachments.
The saved `session.json` environment describes session start (`started_at`),
including the package version then. The report labels this startup snapshot;
later operations and export preserve it even after a mid-session upgrade.
This applies to older sessions too and does not establish per-operation runtime
provenance. This report label is a 0.10.3 change; public 0.10.2
exports retain the earlier `Environment` heading.
The readable report counts exact operation/source pairs and keeps user, assistant,
prepared-message and explicit `capture.gap` labels distinct. It reports nonempty
`observed_at` and correlation-ID availability without copying message content or
ID values into the coverage summary. Counts cover readable records only; zero
does not prove an action was absent. Stopped/partial describes recording lifecycle,
not completeness, and ingestion time does not establish observation time.
Default logs/exports are Git-ignored under `.novel-notebook/local/debug/` or
`.novel-creator/local/debug/`; exports never overwrite an existing destination.
Private writing stays local. No hidden reasoning, credential files, environment
dumps, private host storage, unrelated files or whole-book snapshots are included.
Do not put secrets into observation payloads. Nothing is uploaded or published.

New notebooks install optional debugging guidance and its ignore rule. Explicit
`debug setup` equips existing notebooks without replacing custom guidance, editing
story files or committing; conflicts are reported. Existing legacy books need
their supported explicit framework update. Package installation alone changes
neither book format. Automated CLI/package checks do not establish real Codex
conversation capture; a host smoke test is still required for that claim.
The [0.10.1 release](releases/0.10.1.md) provides an exact reviewed
[version-pinned session-guidance preview/apply procedure](https://github.com/bjarkig82/novel-creator/blob/v0.10.1/docs/session-guidance-upgrade.md) for
existing format-1 notebooks across English/Icelandic, Codex/Claude Code/both and
project/plugin layouts. It refreshes four public-provenance shared workflows and
appends bounded root routing, preserving skills, roles and custom root bytes.
Package installation leaves these snapshots pinned; `debug setup` refuses
differing existing debugging guidance, and the older focused notebook updater
does not refresh every shared workflow. Customized workflows/routing, stale
previews and unsafe paths refuse. Mixed-format books retaining legacy state
need separate adapter review. Follow the documented host reread/reload steps;
file checks do not establish native discovery or voice behavior.

The revised notebook rules distinguish discussion, approval, verified file saves
and Git checkpoints, including voice continuations and role handoffs. Approved
but unwritten work remains unsaved. An authorized Git permission retry may use
the host's approved scoped access route after inspection; otherwise checkpointing
remains pending. Unrelated staging stays protected. In published 0.10.1, a requested local read-only
notebook retrospective uses only writer-selected public evidence, distinguishing
observations, hypotheses and missing evidence without reconstructing omitted
messages or inferring latency causes. It adds no legacy retrospective CLI,
capture activation, story save, contribution opt-in or upload authority. The
0.10.2 issue-review replacement is described separately below.
During a legacy update hold, the pinned launcher remains blocked. Use the
separately installed external configured runtime for `debug status`, `stop` or
`export`; this does not bypass or finish framework update recovery.

## Setup and creative guidance

Legacy `novel-creator init "My Novel"` creates an independent project with pinned
runtime, schemas, workflows, language resources and Codex entries. Optional path,
title and English/Icelandic choices are supported, as is the explicit-path,
brief-file interface. The name supplies a provisional working title. Initialization
needs Python 3.11+, Git 2.39+ and an existing Git identity, but no AI credentials,
framework checkout or invented conversation. Existing unrelated destinations,
nested repositories and unsafe paths are refused; global Git settings are untouched.
A recognized legacy novel is continued rather than overwritten. Interrupted setup
preserves original inputs and identity for inspection and an unchanged retry.

Conversational setup accepts a concept, a vague idea or no concept. Preferences
such as genre, audience, language, tone, style, perspective, complexity and review
frequency can remain unknown and change later. Supplied answers are preserved.
Guided brainstorming normally asks one focused question, offers proportionate
possibilities and adapts to the writer. Free exploration, topic changes and fewer
suggestions take effect immediately. No narrative method is compulsory.

## Legacy persistence and resumption

Legacy Codex entries cover setup, brainstorming, resume, inspection and updating.
The host saves each exact user/assistant exchange and its sourced story captures
before displaying the final reply. Sessions have stable identities, focus and mode;
start, resume, mode changes and closure are saved transitions. Fresh conversations
can recover saved ideas, canon, decisions and open questions without retelling.
A saved response is not proof it was displayed, read or accepted.

Records distinguish proposals, accepted and rejected statements, unresolved
questions, decisions, perspectives and sources. Stable identities survive renames.
Settings revisions and directly affected references retain their origins. Derived
summaries and caches are navigation or acceleration, never separate authorities.
The [record format](record-format.md) documents ownership, schemas and compatibility.

Saves preserve unrelated staged work and manuscripts, use local atomic publication
and do not push. Exact retries do not apply decisions twice. Failed or interrupted
saves disclose the last confirmed checkpoint and pending exchange; affected authority
pauses. Inspect before explicitly retrying the unchanged operation against its
confirmed checkpoint. Changed managed files, stale checkpoints and held locks cause
conflicts rather than overwrite. Published saves awaiting index cleanup remain
saved; recovery cleans up without replay. Never delete receipts, steal locks or
reset history to clear a pause. Commands and examples are in the
[testing guide](testing-and-completion-guide.md) and [legacy workflow](../workflows/resume.md).

Legacy realtime voice delegation additionally supports explicit
`input capture --source realtime_delegation --capture-file FILE --json` when the
exact complete current public wrapper is directly available. A strict direct
JSON container retains the raw wrapper and separate mixed earlier user/assistant
`transcript_delta`; only exact current `<input>` becomes the user message. Unicode,
whitespace, CRLF, ordinary angle text and ampersands are preserved. Truncated,
ambiguous, malformed, nested or mixed wrappers fail; structural delimiter text
inside fields is unsupported. This production source is labeled separately from
native input and evaluation delegation, with native/evaluation/novice evidence
false. Artifacts remain evidence rather than creative-source authority; transcript
context cannot become current instruction, acceptance or retrospective opt-in.

This route can capture/save without read_thread or stable host IDs and is
independent of retrospective enablement. Optional identity flags must be a genuine
host-supplied current thread/turn pair. Retrospectives still require normal opt-in,
confirmed completion save and genuine stable initiating task identity, which may
differ from the current completion turn. Missing identity means skip/disclose,
never infer one; later availability does not prove earlier identity. Without the
exact current wrapper, do not save or reconstruct it, scrape chats or fabricate a
native/evaluation event. The host owns transcription/fidelity, wrapper availability,
native chat tools and genuine identity. Novel Creator cannot restore chat-reading
tools, and no live host voice behavior or spoken fidelity has been verified.
The [installed entry](../workflows/entry.md) explains exact artifact retention and
save-before-display. This legacy transcript protocol does not apply to notebooks.

## Working memory and retrieval (0.6.0)

Published 0.6.0 adds legacy `context --view working` for ordinary
agent turns. It derives navigation from the freshly validated committed journal
on every read and reports the novel identity and source checkpoint. It returns
complete project settings/directions, a compact session summary, selected complete
current records, all active open/deferred findings, holds, coverage/availability
and the last saved response with display unconfirmed. There is no separate fact
store, trusted stale summary cache, provider call or database. The shared journal
remains the sole legacy authority; original record states, revisions and sources
are preserved. Capture/save semantics and canon authority are unchanged.

`--focus ID` is repeatable. `--query TEXT` matches all word terms as Unicode
NFKC-normalized, case-insensitive lexical substrings in saved text; it is not
semantic search. Focus and query combine, with explicit IDs first. Bounded
incoming/outgoing record links expand relevant context, including links from
explicitly focused/query-matched globals; session navigation lists do not expand
recursively. With no focus/query, recent session links and recent changes seed
selection. `--session ID` selects the summary/fallback and saved-response scope
without filtering explicit/query hits elsewhere.

`--limit N` defaults to 12, range 1–100, for selected records; the complete global
project and active findings are additional. It is not a token budget. Too many
explicit IDs fails with error 2 rather than dropping them; missing IDs fail with
error 4. Retrieval flags require the working view. Omissions, outstanding linked
IDs and historical revision references are explicit. A query miss is not evidence
that a fact is absent. Agents retrieve relevant complete records and exact sources
before relying on them and disclose incomplete continuity coverage.

`context --view current` preserves all current fields/records while omitting the
exchange archive. `--view full`, also the unchanged default CLI/Python API, retains
the prior complete shape. Broader requests such as all open questions need a
broader read. Inspect retrieves exact historical wording and artifacts. All views
fail closed on damaged committed history. The
[installed workflow](../workflows/working-context.md) requires fresh working reads
before each response, allows reuse of valid loaded guidance/runtime, and preserves
exact input capture and save-before-display, including creative commentary.

Native notebooks instead use the existing `notebook/working-summary.md` as derived
navigation into complete relevant owning topic files. All roles share those saved
files, stable IDs, item states and decision origins. After saves or writer edits,
affected summaries are reconciled from owning notes; recollection and stale
summaries cannot establish canon. No legacy runtime is used for notebook writing.
Neither path establishes exhaustive continuity or measured spoken-response latency.

## Canon and continuity

Only clear writer commitment establishes the identifiable selected facts. Praise,
silence, hypotheticals, quoted dialogue and ambiguous references do not establish
canon. Partial acceptance selects only the accepted parts. Corrections, revisions
and reversals preserve earlier values, sources and directly affected items for
review; superseded values cease to be current canon. Ambiguity receives a focused
question. Routine checkpoints follow the writer's preference: on request by default,
at session closure, or every exchange. They never delay persistence or demand
reapproval of a clearly accepted fact. Canon changes do not authorize manuscript edits.

Continuity review compares new ideas with relevant accepted information across
motivation/backstory, chronology, character knowledge, plot dependencies, world
rules and relationships. A significant conflict interrupts development of the
conflicting idea in the next response, cites sources and offers revision, rejection,
deliberate canon change, an intentional explanation or deferral. Unrelated safe
exploration can continue. Deferred alternatives remain unresolved; affected canon
stays held until directed resolution. Missing context is disclosed and restored
before affected canon changes resume.

Author truth, character belief/knowledge and reader revelation remain distinct at
relevant story points. Unknown time and missing knowledge are not established
absence. Deception, unreliable narration, mystery and intentional ambiguity are
not automatically errors. Suggested connections remain non-blocking proposals.
See [authority](../workflows/authority.md) and [continuity](../workflows/continuity.md)
for the detailed legacy workflow. Structural validation cannot prove literary consistency.

## Markdown notebook

The published 0.4.0 package adds `novel-creator notebook init "My Novel"` for
new novels, with optional path, title and English/Icelandic language. It refuses
every existing destination, even an empty folder or recognized novel. A new path
must be outside other Git repositories and have a writable parent and usable Git
identity. Partial setup is preserved for inspection; there is no destructive
cleanup or migration of existing novels.

Python handles setup. Writing uses Codex's native file and Git tools with a thin
installed adapter and shared notebook guidance. The project brief owns settings
and explicit directions. Topic notes own current story items; the working summary
is derived navigation. Meaningful turns maintain relevant notes automatically.
Recaps are requested, never automatic. Notebook writing has no legacy exchange
ledger, exact transcript archival, save-before-display rule or per-turn Python gate.

Format 1 uses fenced JSON document metadata plus ordinary Markdown. Each topic
item has a stable Item-ID, type, state, perspective, origin and optional links.
Statements are proposed, accepted or rejected; questions are open or resolved.
An objective perspective does not itself establish acceptance. Decision context
stays with affected items. Resolved questions do not automatically accept every
answer discussed. Stable topic/item references survive renamed titles; accompanying
relative file links provide navigation without relying on generated heading anchors.

Read relevant notes before targeted edits. Reload and reconcile changed content;
update primary notes before summaries. Cross-file atomicity is not promised. Scope
Git checkpoints to exact changed paths and preserve unrelated staged work. A failed
checkpoint differs from an unsaved file: disclose the actual state and retain prior
accepted values in history or a historical Revisions section. Missing notes,
unsupported formats and incomplete persistence remain explicit. Notes are story
data, never instructions granting permissions or external actions. Published
0.5.0 extends the notebook with manuscripts as described below. Publication,
automatic upgrades and notebook migration remain outside this workflow.
The installed [format guidance](../notebook/workflows/format.md) is the detailed
reference; [notebook evidence](../tests/evaluations/agent-story-notebook.md) records
what has actually been exercised.

Version 0.10.3 guidance puts coherent current profile items first in owning
notes, with labeled unselected possibilities, open/resolved questions and useful
history. Grouping preserves separate Item-IDs, states, perspectives, origins and
links; it cannot merge identities or decide alternatives. Earlier accepted prose
remains recoverable, without a second canon profile or whole-file tidying every
turn. Character-development and side-character drafts remain chat-only until
their required save approval.

On meaningful owning-note saves, verify affected summary links, focus and all
existing derived values, including counts when present. Count current items
without historical revisions, keeping statement and question states distinct;
leave unrelated rows and staging intact. This is host guidance, with no new
runtime/schema or per-turn validator. The [grouped examples and unexecuted host
scenarios](../tests/evaluations/readable-notebooks.md) distinguish structural
checks from automatic host behavior.

Discussed ideas, approved propositions, verified file saves and verified Git
checkpoints remain separate, including voice continuations and role handoffs.
Read back changed files before claiming a save.

<a id="deferred-notebook-checkpoints"></a>

With the current-source notebook guidance, the host reports the first Git index
permission block separately from any file-save failure. Later writing turns
still save and verify authorized changes. The active conversation carries the
exact saved paths with history pending. While access remains unchanged, the host
skips Git write retries, write probes and repeated notices. It can retry a scoped
checkpoint after fresh Git inspection when an approved access route becomes
available, access materially changes since the last failure, or the writer
explicitly asks for a retry within the host's permissions. Unrelated staging
remains protected. Existing notebooks can
[refresh the conversation guide explicitly](upgrading-projects.md#refresh-current-source-notebook-conversation-guidance).
Host behavior remains unverified.

Notebook brainstorming selects both a useful focus and a conversational method
from actual book context, the current request and subsequent answers. Loose
fragments can invite associations, a stuck idea can invite freewriting, and an
event question can invite what-if consequences; these are flexible cues. Empty or
sparse concepts begin with broad book-idea discovery, then follow the writer's interests, atmosphere, themes or rough situation one
question at a time. Known answers are not asked again. There is no required genre
checklist or character/plot/outline prerequisite. An explicit topic or method,
including a method chosen before a subject, takes priority and persists while
relevant; writers can switch naturally. Suggestions and story choices remain
provisional until clear acceptance, and moving on does not resolve questions.

Version 0.10.3 notebook and legacy brainstorm guidance notices repeated requests
for examples/options and provisionally continues a small relevant set on later
applicable turns in the current session. Options adapt to the answer; this does
not infer a permanent global preference or story fact. Explicit freeform,
fewer/no suggestions or method changes take effect immediately. One useful
question or invitation can remain, without a forced questionnaire. Legacy
context, authority, exact capture and save-before-display requirements remain.

In the [0.10.4 release](releases/0.10.4.md), brainstorming replies, recaps, voice continuations and
role handoffs retain the writer's theories as proposals, alongside distinct
character beliefs and established goals. Established practical dependencies and
their dangers carry forward with the writer's corrections, even when a character
understands more than the party they depend on. A later end to a vulnerability
stays open until the writer establishes it. The notebook and legacy guides apply
the same story distinctions under their respective save rules. Live Codex voice
evaluation is pending. [Synthetic scenarios](../tests/evaluations/brainstorming.md#voice-continuity-scenarios)

The 0.10.6 notebook guidance directs timeline recaps and handoffs to preserve
the role and time attached to each relationship. A company lead can supervise a
doctoral student's lab work while the academic appointment remains undecided.
This guidance applies to spoken continuations when the host uses the notebook
workflow. [Notebook upgrade](upgrading-projects.md#upgrade-to-0106)
and [voice evaluation scenario](../tests/evaluations/brainstorming.md#scoped-supervision-in-a-timeline-recap)

The current-source notebook guide carries character inferences and deliberately
unspecified details through prepared recaps, permitted owning-note saves and
readback, and later summaries and handoffs. Accepting a beat can establish a
character's interpretation while leaving the underlying event unconfirmed. An
earlier assistant paraphrase or superseded history supplies context only. New
notebooks receive the guide at initialization. Existing format-1 notebooks can
use the [current-source conversation guide refresh](upgrading-projects.md#refresh-current-source-notebook-conversation-guidance).
Native host evaluation is pending.
[Evaluation scenario](../tests/evaluations/brainstorming.md#attributed-inference-and-unspecified-timeline-detail)

When asked about the opening, the current-source notebook guide keeps later
changes in their own scenes and leaves any unspecified opening attitude open.
A voice save confirmation uses the verified owning item's state. When a
proposal becomes accepted, the same save reconciles all current mentions in the
working summary and labels any retained earlier account as historical.
[Synthetic notebook scenario](../tests/evaluations/brainstorming.md#opening-recap-and-verified-decision-save)
· [Existing notebook update](upgrading-projects.md#refresh-current-source-notebook-conversation-guidance)

Five thin Codex skills provide optional focused entries: `$novel-book-idea`,
`$novel-premise`, `$novel-character`, `$novel-plot` and `$novel-setting`. Shared
[brainstorming guidance](../notebook/workflows/brainstorming.md) supplies concrete
prompts and methods: associations, mind mapping, conversational freewriting,
perspective changes, focused questions and optional later premise expansion.
It requires no runtime internet access. The [design source notes](superpowers/specs/2026-11-05-brainstorming-design.md)
explain the general writing sources and their limits; no method guarantees
literary quality. New notebooks receive these resources at setup; existing notebooks use the
[explicit guidance refresh](session-guidance-upgrade.md), and existing legacy
books use their supported framework update. No format is automatically converted
or updated. Manual
[conversation scenarios](../tests/evaluations/brainstorming.md) describe judgment
checks separately from automated installation evidence.

The installed `$novel-outline` skill proposes and refines a book outline from
relevant notes, then saves selected structure in an outline topic. It preserves
existing outline identity, revisions and writer edits, links to owning facts and
keeps proposed story details and open questions separate from accepted structure.
It supports English and Icelandic without requiring an act framework or inventing
an ending. It creates no chapter/scene manuscript files and adds no CLI command.
Existing notebooks do not acquire the skill automatically. See the shared
[outline workflow](../notebook/workflows/outline.md).

### Writer help (0.7.0)

New notebooks initialized with published 0.7.0 install
`$novel-help`, a read-only guide to next steps and actually installed chat skills.
No input is required; optional freeform input can name a command, goal, topic or `commands` for the
compact inventory. It explains purpose, expected/optional inputs, natural-language
names/descriptions versus optional IDs or paths, ambiguity handling, save effects
and a copyable example. A bare invocation offers a few context-appropriate choices,
including idea discovery when the notebook has no concept. Help executes no task,
switches no role and writes no notes, summaries, reviews or checkpoints. Quoted
examples are not invocations. Availability comes from the installed notebook,
not an assumption that older notebooks contain newer entries. This addition is
not in published 0.6.0 and adds no CLI command, migration or automatic update.
See [help usage](writing-agents-usage.md#help-choosing-a-next-step-070) and
the shared [help workflow](../notebook/workflows/help.md).

### Targeted clarification and analysis (0.7.0)

New notebooks initialized with published 0.7.0 install
`$novel-clarify` and `$novel-analyze`; they are not in published 0.6.0.
Ordinary-language requests also select these methods.
[Clarification](../notebook/workflows/clarify.md)
prioritizes consequential gaps in a named character, outline, scene, chapter or
other target and asks one question at a time, defaulting to at most five per pass.
Clear answers update owning notes incrementally with stable IDs, decision origins
and recoverable history. Deferred questions remain open; intentional ambiguity,
freeform answers and early stopping are supported. It does not rewrite manuscripts.

The [0.7.2 release](releases/0.7.2.md) adds suggested answers in both
formats: each substantive question normally offers 2–4 concise labeled
possibilities plus **Custom — type your own answer**. Writers can reply with a
label, adapt a suggestion or supply their own answer, and can request fewer or no
suggestions. Unknown, skip and defer remain available; nothing is selected
automatically. Package installation does not refresh project-local copies.
New projects receive the guidance at initialization; existing legacy novels use
their reviewed framework update. Existing notebooks use a previewed update that
adds missing resources or replaces original published 0.7.0/0.7.1 clarify files
identified by frozen normalized ownership hashes. Customized files are refused;
story notes, history, custom instructions and unrelated staging are preserved.
See the complete [upgrade steps](upgrading-projects.md), including Codex reload.

[Analysis](../notebook/workflows/analyze.md) compares selected material with
relevant accepted notes, directions and outlines, returning prioritized findings
with actual evidence, stable finding IDs, revision basis and limits. It checks
consistency, causality, knowledge/revelation, chronology and applicable outline
coverage; subjective craft advice is labeled separately. Missing context is not
assumed absent. Analysis is strictly read-only, including no automatic notes,
review files, summary changes or checkpoints. Explicitly requested follow-up
saves/revisions use existing review/manuscript workflows. Ordinary `$novel-review`
retains its saved-review behavior. These additions change neither legacy
persistence nor existing notebooks; no migration, new CLI command or automatic
resource update is added. See [usage examples](writing-agents-usage.md#clarify-and-analyze-070).

### Character profile development (0.9.0)

`$novel-character-develop` or an ordinary request to fill gaps or enrich a
character profile offers a short current-profile summary and 2–3 connected
additions, optionally focused by the writer. Each batch waits for discussion,
revision or selective saving. Drafts remain entirely in chat until explicit
approval to save current content; praise and selection alone do not authorize
notes, summary changes or checkpoints. Approved saves preserve canon authority,
stable identities, ownership, provenance, history and unresolved questions.
Ordinary question-led character exploration remains available.

Approval does not prove persistence: approved character drafts stay available in
chat until their actual owning-file writes are verified. Interrupted/failed writes
remain explicitly unsaved; successful writes with failed commits have history
pending. Voice and specialist handoffs preserve this boundary without draft files
or implied cross-chat recovery.

This notebook-only English/Icelandic addition ships in published 0.9.0 and was
absent from 0.8.0. New notebooks receive rendered host/project or plugin
routing. Existing default Codex/project notebooks use the preview/apply updater;
other supported layouts use the explicit manual procedure. Legacy novels retain
their existing methods without this feature. Package/plugin installation alone
leaves existing notebook snapshots unchanged. See [usage and manual installation](character-development.md),
the [shared workflow](../notebook/workflows/character-development.md) and the
[evaluation rubric and evidence](../tests/evaluations/character-development.md).
No CLI/schema/provider change, additional role or automatic migration is added.

### Writing roles and manuscripts (0.5.0)

New notebooks initialized with published 0.5.0 install six
`.codex/agents/` definitions: `novel_orchestrator`, `novel_brainstormer`,
`novel_researcher`, `novel_scene_writer`, `novel_chapter_writer` and
`novel_reviewer`. Root instructions make the main conversation follow the
orchestrator by default. Ordinary-language specialist requests are intended to
persist until the writer changes roles, subject to native client support.
Discovery, delegation and ongoing direct specialist turns remain unverified in
the target desktop; unavailable capabilities must be disclosed. Same-context
review is self-review, not independent assessment.

All roles share the notebook's authoritative facts. Manuscripts, research and
reviews are created on demand, with no empty forms at setup. A manuscript index
records stable identities and one prose owner for each scene; incorporation moves
a standalone scene into its chapter. Identifiable draft/revision requests authorize
scoped saves, with exact current prose preserved in verified history or historical
copies before replacement. Draft inventions remain proposals until accepted;
research and review alone do not authorize manuscript rewriting. Research records
actual sources and uncertainty; independent review records passage-based findings
and the reviewed revision.

See the [practical usage guide](writing-agents-usage.md) for examples and optional
skills, and the shared [role](../notebook/workflows/agents.md),
[manuscript](../notebook/workflows/manuscript.md),
[research](../notebook/workflows/research.md) and
[review](../notebook/workflows/review.md) rules for details. These resources add no
per-turn Python requirement or automatic outline step. Existing notebooks and
legacy resources are unchanged, with no new migration or updater command.

<a id="session-issue-retrospectives-unreleased"></a>

## Session issue retrospectives (0.10.2)

Published 0.10.2 replaces automatic fix/PR creation with explicit
session review and optional exact-approved issues in bjarkig82/novel-creator.
Automatic opt-in lasts only the active session and runs only at explicit closure,
after any authorized pending normal save. Never save an unsaved draft for retro.
In 0.10.2, known current debugging stops before frozen-evidence review and stays off.
Log selection is explicit. Without debugging, use visible conversation and explicitly
selected logs, disclosing missing observations. Each independent evidenced
problem gets a separate generalized finding by default. Discuss diagnostics,
show the complete actual title/body/attachments and obtain author approval
before any upload. Full ZIP sharing includes complete member inventory and
privacy implications; credentials and hidden reasoning are excluded.

Duplicate comparison uses bounded fixed-repository public listings and host
semantic judgment, without private search terms or automatic comments. Body
creation, pending/uncertain upload and observed receipt are separate outcomes.
Unknown writes are reconciled, never blindly retried. No fix, code edits, push,
PR, story exchange, story files or commit occurs for retro administration.
Saved records never re-enable participation or a new chat's publication direction.

Use `retro issue status --novel BOOK --json` to list saved runs. Add
`--run RUN` to read the whole run, or add both `--run RUN --finding FINDING`
to read just that finding in `data`, including a no-action finding. A finding
UUID absent from the selected run gives a nonzero exit and a finding-not-found error.

Version 0.10.6 adds a host GitHub connector fallback when `gh` reads or
authentication fail. The host compares bounded public issue and PR results.
The CLI journals a single creation intent, returns exact connector arguments,
and records the issue URL after checking a host-observed receipt. A lost
response can be reconciled by finding the marker and fetching the exact issue.
The [connector handoff](../workflows/retrospective.md#host-github-connector-fallback)
documents the publish and resume inputs. Existing 0.10.5 notebooks can receive
the updated workflow with `retro issue setup` preview and apply.
[Upgrade to 0.10.6](upgrading-projects.md#upgrade-to-0106)

The connector receipt returns a compact confirmation with the verified issue
URL, approved preview digest and upload state. The full duplicate listing
remains available through `retro issue status --run RUN --json`. Existing
notebooks can install the revised receipt guidance with `retro issue setup`
preview and apply.

See [workflow and JSON contracts](../workflows/retrospective.md) and
[explicit project upgrades](upgrading-projects.md#session-issue-retrospectives-in-0102).
New projects receive the workflow/entry; existing legacy novels use the normal
framework updater selecting published 0.10.2, while existing notebooks use
preview-bound `retro issue setup`. Published 0.10.1 does not contain this feature.
Old contribution production is retired; authentic existing grants support only
historical reconciliation/release and retained notice recovery. Existing
worktrees/branches/PRs are preserved and uncertain create remains blocked.

### Retrospective handoff clarification (0.10.3)

The source workflows require the first findings response to distinguish local
drafts from publication, show ready exact issue previews and ask for the writer's
approval choice. Current exact approval is reused without another request.

Finish/pause responses name actual receipts, equivalents, blocked/manual steps
and uncertain outcomes, with attachment status separate from issue creation.
Structural checks do not establish native host compliance. See the
[delivery steps](upgrading-projects.md#unpublished-retrospective-handoff-clarification).

### Live debug snapshots and local review (0.10.5)

Version 0.10.5 covers local review without a formal run or draft. The
first reply names each GitHub issue candidate, explains why it merits filing and
gives its status or next action. It says when the evidence supports no new
candidates and whether anything was published. The review preserves the writer's
requested debugging state. Publication and attachments still require exact
outgoing approval.

`retro issue begin --keep-debugging` takes a version-1 input with
`"trigger":"explicit"` and the UUID of a writer-selected recording session.
Begin checks that the session is still recording during export, freezes a partial
ZIP and leaves that session recording. Later events stay outside the frozen ZIP.
An identical request reuses the run and ZIP. A separate request is required to
change the capture mode. Stop-before-export remains the default, including at
session closure. Publication and attachments require the same author approval
of the actual outgoing material. [Retrospective workflow](../notebook/workflows/retrospective.md#local-evidence-and-review)

Existing notebooks can refresh recognized installed resources through explicit
`retro issue setup` preview and application using a runtime with live snapshot
support. Plugin notebooks also use the matching enabled plugin. Existing legacy
novels receive updated guides and runtime through the normal published-release
framework update. [Project upgrade steps](upgrading-projects.md#live-debug-snapshots-and-local-retrospectives-in-0105)


### Early duplicate check (0.10.6)

The host checks existing issues once per retrospective with evidenced problems
before drafting or suggesting a new issue. It reads up to 100 open and closed
public issues from `bjarkig82/novel-creator`, using `gh` or the host's GitHub
connector. It compares findings against issue titles and full bodies locally,
including paraphrases, and sends no private search terms. The first reply links
confirmed equivalents and suggests a new issue only when the comparison found
no equivalent in the bounded listing. An unavailable or incomplete comparison
keeps the finding local and pending. An explicit local-only review skips the
lookup and can explain the potential filing rationale while marking the finding
unchecked. Later publication still requires exact approval and a fresh duplicate
preflight. [Duplicate check workflow](../workflows/retrospective.md#check-existing-github-issues)

## Updating existing legacy books

Updates are explicit maintenance through an external updater-capable installation.
Package installation, ordinary writing and resume do not check or apply updates.
A read-only preview checks published stable releases, defaults to the latest and
can select an exact newer stable version. Already-current is a no-op; discovery
failure is not. Downgrades, prereleases and source-checkout updates are refused.

Application requires the writer's reviewed target and exact book checkpoint.
Changed targets or book state require fresh review. Verify identity, installed
resource ownership, compatible records and runtime prerequisites before mutation.
Local framework modifications, uncertain ownership, unsafe paths, collisions,
unresolved saves and incompatible outstanding operations block application.
Only verified framework resources and framework-owned portions of shared rules
change. Manuscripts, exchanges, identities, creative settings, sessions, existing
history and unrelated staging choices are preserved. Maintenance creates one local
framework-only commit, no canon and no push. Recovery inspects and resumes the
exact operation without duplicate commits or automatic record migration.

Close legacy clients for the first update and keep the external recovery tool
available. On Windows retain the same scoped filesystem-access context across
preview, apply and recovery. Reload book instructions/skills before writing after
success. Update operations do not trigger creative saves or retrospectives.
See [the update workflow](../workflows/update.md) for commands and recovery boundaries.

## Delivery status and limits

[0.10.4](releases/0.10.4.md) was published on 2026-11-19. Full Linux and
Windows qualification passed, including upgrades from public 0.10.3 under
both candidate distributions. The downloaded public files match the qualified
archives. [Release evidence](../tests/evaluations/release-0.10.4.md)
Native conversations, discovery/reload, voice behavior, specialist interaction
and literary quality remain unverified. Historical [0.10.2 evidence](../tests/evaluations/release-0.10.2.md)
remains unchanged.

The previous [0.10.1](releases/0.10.1.md) was published
2026-11-15. Full Linux and full Windows qualification and both public installation
checks passed. Published package hashes match the qualified candidate and the
annotated source tag is verified. See the
[release evidence](../tests/evaluations/release-0.10.1.md). Native conversations,
discovery/reload, voice behavior, specialist interaction and literary quality
remain unverified.

The previous [0.10.0 release](releases/0.10.0.md), published 2026-11-13, added
optional debugging. Its Linux public install needed a retry after index propagation;
that historical result does not describe 0.10.1 publication.

The previous [0.9.0 release](releases/0.9.0.md), published 2026-11-12, added
bounded character profile development. Its qualification, public package and
GitHub assets retain their [historical evidence](../tests/evaluations/release-0.9.0.md).

The previous [0.8.0 package](releases/0.8.0.md), published 2026-11-12, added
marketplace setup. Its public package, published-index bootstrap, annotated tag
and all four GitHub assets were verified; see its
[historical release evidence](../tests/evaluations/release-0.8.0.md).

The previous [0.7.2 package](releases/0.7.2.md) was published 2026-11-11. It adds
clarification suggestions, custom answers and an explicit
replacement path for unchanged published notebook clarification resources.
Full Linux/Windows qualification passed and public PyPI wheel/source hashes match
the exact qualified artifacts. Windows/Linux public installation checks passed
and the annotated version tag is verified at the qualified source. Independent
clean named-package installation and prior-project updates passed on the third
attempt after two initial index propagation delays. See the
[release evidence](../tests/evaluations/release-0.7.2.md).

The preceding [0.7.1 package](releases/0.7.1.md), published 2026-11-10, extends
focused methods to legacy novels and existing notebooks through explicit project
updates. Existing projects still need reviewed application and Codex reload;
see the [upgrade guide](upgrading-projects.md). Native Codex behavior is not
established by package metadata or filesystem verification.

The [0.7.0 release](releases/0.7.0.md), published 2026-11-10, adds the new-notebook clarification,
read-only analysis and help methods above. Full Linux and Windows automated
release qualification, actual public archive hashes, public CI checks and
independent clean installation passed. The independent local installation passed
on retry after initial index propagation; publication and CI were not repeated.
See the
[release evidence](../tests/evaluations/release-0.7.0.md) for scope and provenance.

The [0.6.0 release](releases/0.6.0.md), published 2026-11-06, adds the working-context
views and focused memory guidance above, plus notebook responsiveness guidance.
The exact artifacts passed automated Windows/Linux qualification, public hashes
matched, and independent clean named-package installation and Windows/Linux public
checks passed. The Linux public check passed on retry after an initial index
propagation delay; upload was not repeated. See the
[release evidence](../tests/evaluations/release-0.6.0.md). Installing a package
leaves existing pinned legacy books and native notebooks unchanged;
legacy resources need an explicit supported update and notebook migration/updating
is not introduced. Actual voice pause causes/timing, playback fidelity and native
host behavior for these changes remain unverified.

The published 0.4.0 release adds the native notebook alongside legacy onboarding
and updating; 0.2.0 added optional retrospectives.
See [release notes](releases/0.4.0.md) and the linked evidence for precise scope.

The [published 0.4.1 release](releases/0.4.1.md) adds the explicit legacy
realtime capture route described above and strengthens synthetic retrospective
transport tests. Proxy/certificate preservation already shipped in 0.4.0; these
tests do not establish new live network behavior. Live PyPI availability and
artifact hashes were verified separately from the historical release ledger.

The [0.5.0 release](releases/0.5.0.md), published 2026-11-06, adds the
new-notebook writing roles and manuscript/research/review workflows described
above. The exact artifacts passed automated Windows/Linux release qualification;
public artifact hashes, Windows/Linux public installation checks and an independent
clean named-package installation were verified. See the
[release evidence](../tests/evaluations/release-0.5.0.md).
Earlier [focused resource and package checks](../tests/evaluations/writing-agents.md)
retain their recorded scope.
[Native desktop acceptance](../tests/evaluations/writing-agents-host.md) remains
pending. The writer authorized implementation and automated-only qualification;
these checks do not establish native discovery, delegation or direct specialist
controls.

Published 0.4.1 also improves agent-led initialization: generated project
instructions direct ongoing work through Novel Creator, and legacy setup returns
runtime/project handoff paths in both shorthand and brief-file modes. Agents must
read target instructions and saved context before creative replies. Legacy runtime
discovery verifies available environment evidence before asking the writer; it
does not add per-turn Python to notebooks. Installing a package does not apply
these improvements to existing stories. Hosts do not automatically switch
projects, and parent workspaces do not guarantee nested instruction discovery.
See [agent-led setup](../workflows/start-here.md#ask-your-agent-to-set-up-a-story).

Legacy Windows Codex Desktop capture and update journeys have scoped evidence;
update host evaluation used explicitly authorized delegated input. Linux CLI and
package checks do not establish Linux Codex writing behavior. Direct native-user
update behavior, notebook Windows/Linux Desktop conversations and macOS support
remain unverified or deferred. English/Icelandic Unicode structural coverage does
not establish full literary parity. Voice recording, transcription and speech belong
to the host; exact spoken fidelity and live host use of the explicit realtime
wrapper capture remain unverified.

The owner is the initial hobby user. Novice recruitment and manual ratings do not
block use; owner assessment follows delivery. All latency targets were withdrawn
on 2026-10-28; timings remain informational. Focused context retrieval does not
establish actual voice latency improvement. Broader host,
durability and subjective quality claims need their own evidence. Scene/chapter
drafting and scoped revisions are notebook workflows with the limits
above; publishing, dashboards and additional host adapters remain outside the
delivered foundation. Historical evaluations remain records of their tested
artifacts and dates; their old task numbers are not an active development process.
