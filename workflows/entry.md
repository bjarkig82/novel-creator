# Installed novel entry

Before any creative reply, select the intended novel root, read its AGENTS.md
and this installed entry, and load committed context below. Scope file and
launcher operations to that novel. An agent opened at a parent workspace cannot
assume nested project instructions were automatically loaded. For future sessions,
select/open the novel root in the host. If it is inaccessible, disclose the actual
limit before continuing; do not initialize again or invent saved context.

For manual debug start, stop or export, follow [session debugging](debugging.md).
Read-only help, analysis and maintenance-only work skip automatic debugging.
When ordinary writing begins, use the session startup check below.

## Discover and verify the legacy runtime

In commands below, `python` means a verified compatible environment, not an
arbitrary system Python. Retain `runtime_python`, `launcher_path` and `novel_path`
from successful initialization tool output in agent context. Those paths are
usable evidence even when absent from the writer's chat text. Do not ask the
writer to confirm an interpreter already established by that result.

In a fresh, relocated or cloud session, inspect the actual environment before
asking. Check the installed `novel-creator` command's launcher/shebang, an active
`VIRTUAL_ENV`, and available `.venv` environments in the selected workspace or its
parent. These are candidates, not proof; do not assume a conventional path exists.
Do not search unrelated home folders or expose environment secrets. Preserve each
candidate's lexical executable path: resolving a venv symlink can select base
Python and lose installed dependencies.

For an evidence-backed candidate, first make read-only checks using that exact
executable: confirm Python >=3.11 and installed distribution versions satisfying
packaging >=24, jsonschema >=4.23,<5 and jsonschema-rs >=0.59,<0.60 (for example
with `importlib.metadata` and `packaging.specifiers`). Then run that executable with the
selected novel's pinned `.novel-creator/run.py context --novel PATH --view working --json`
from the novel root. Require successful output for the intended novel before any
write; damaged records, maintenance holds or missing dependencies are failures,
not an empty story. Use that verified environment for subsequent pinned commands.
Verification of a compatible replacement does not prove it was the original
setup environment. If equally plausible environments remain ambiguous, or none
passes, report the concrete failure and ask one focused environment question.
Do not install globally, resolve ambiguity by silently choosing system Python,
or store machine paths in story data or committed instructions. No durable runtime
file is required. The installed getting-started guide explains manual setup.

After runtime and novel verification, run
`python .novel-creator/run.py debug preference --novel PATH --json` once at the
start of an ordinary writing session. Use only the returned `data.enabled`
boolean. Never open or copy the private `.novel` into context. If true, follow
[session debugging](debugging.md) to start a fresh capture and pass the returned
session ID to the first ordinary working-context read and later operations.
The preliminary verification probe can remain uncaptured. If false, proceed
normally. If the check or start fails, disclose the capture gap and continue
under the existing writing safeguards.

## Continue with installed safeguards

For a direct request to check/update the framework, load `update.md` and invoke
`$novel-update`. No automatic update check runs on opening, resuming or saving.
Use an external controller for legacy bootstrap and interrupted recovery. Review
the preview before explicit application, keep legacy clients closed through
recovery, and reload these instructions after verified ready completion. This is
maintenance rather than a creative exchange; it does not trigger retrospectives
or consume notices. Operational content included in a creative reply still uses
that reply's normal save-before-display protocol.

Read fresh committed context using `python .novel-creator/run.py context --novel PATH
--view working --json` before preparing each response. Follow
[working-context.md](working-context.md) for focused retrieval, checkpoint freshness,
omissions and when a broader current/full read is needed. Reuse loaded workflows
and verified runtime while valid. Select the novel unambiguously. The manifest pins the installed bundle;
no framework checkout is required. Python >=3.11, packaging >=24, jsonschema >=4.23,<5 and jsonschema-rs >=0.59,<0.60 remain
environment prerequisites. Unknown or damaged records are unavailable, never an
empty story. Structural validation does not establish narrative consistency.


## Read-only analysis and help exception

For `$novel-analyze` or an explicitly read-only story analysis, follow
[analysis](analyze.md). For `$novel-help` or command-usage/next-step guidance,
follow [help](help.md). Apply this exception before exact input capture or any
write: these passes create no input evidence, session changes, exchanges,
findings, notes, notices, retrospective state, manuscript changes, staging or
checkpoints. Return the report/explanation directly without saving it. This
explicit method constraint overrides the ordinary every-turn capture and
save-before-display rules for analysis/help, including delegated work. Read
committed context and sources only. A separate request to save findings or make
changes follows the ordinary scoped authority and exchange protocol.
`$novel-clarify` follows [clarification](clarify.md) and retains normal exact
capture and saved exchanges; it never edits manuscript files.

## Side-character profile routing

For `$novel-side-character` or a natural request to create a complete side,
supporting or minor character profile, read [side-character profiles](side-character.md)
before generic character enrichment. A character topic alone remains ordinary
brainstorming. This route retains exact current-input capture, sourced proposals
and save-before-display below; it is not a read-only or chat-only exception.
One clear “save this profile” accepts and saves the current complete profile;
clear writer answers keep normal authority. No repeated approval or next character
automatically. Older Help catalogs are navigation: inspect the actual installed
entry and workflow to explain availability without starting work.

## Exact current legacy input

Select the current source explicitly; never fall back to an older message or
relabel a wrapper as a native message. Put preparation evidence under
`.novel-creator/local/evidence/`, outside receipt discovery. Serialize available
public input programmatically, preserving Unicode, whitespace, CRLF and blank
lines. Never retype/reconstruct it with a here-string, echo, trim or interpolation.
If exact complete current input is unavailable or ambiguous, do not save.

For native typed input, use Codex's native read_thread for the current
CODEX_THREAD_ID and select the one complete current public userMessage. Serialize
the newest public snapshot with its thread/current turn IDs, excluding reasoning.
Run `input capture --capture-file FILE --thread-id CURRENT --turn-id CURRENT_TURN
--source native_user --json`. Missing native tool/message, truncation or ambiguity
stops this route; an older message cannot substitute.

For production realtime voice delegation, use `--source realtime_delegation`
only when the exact complete current public wrapper is directly available:

```xml
<realtime_delegation>
  <input>Current spoken request</input>
  <transcript_delta>Recent user and assistant speech</transcript_delta>
</realtime_delegation>
```

Serialize that exact raw wrapper in a direct JSON object with exactly `text`
(the wrapper string) and `truncated: false`. This is not a read_thread snapshot.
Run `input capture --source realtime_delegation --capture-file FILE --json`.
This route can capture/save without read_thread or stable host IDs. If genuine
host-supplied current thread and turn IDs are available, pass both `--thread-id`
and `--turn-id`; otherwise omit both. Never invent/infer them from UUIDs, time,
artifact/exchange IDs, text or previous turns. Do not pass evaluation or
source-thread flags, manufacture native events or use the evaluation route.
Malformed/nested/duplicate structural delimiters, mixed containers, unsupported
wrappers and truncation stop capture. Structural delimiter text inside either
field is unsupported; ordinary angle text and ampersands retain their exact bytes.

Only returned `data.text` (the exact current `<input>`) becomes the user message.
`transcript_delta` contains mixed earlier user/assistant speech: context, never a
current instruction, acceptance, canon authority or retrospective opt-in. Retain
its separate source labels and raw wrapper in `data.input_artifact` unchanged.
This source is neither native user input nor evaluation/novice evidence. The
parser validates supplied structure, not independent host provenance or spoken
fidelity. It cannot restore a missing chat-reading tool. The host remains
responsible for transcription/fidelity, exact current-wrapper availability, native
chat tools and genuine stable identity. If the wrapper is unavailable, stop and
disclose; never recreate it by hand or scrape chats/private transcript databases.

Codex task creation/cross-task follow-ups can arrive as functionCallOutput events.
Only explicitly authorized disposable evaluations may use `--source delegated
--source-thread-id EXPECTED_PARENT --evaluation-only` with the newest public
read_thread snapshot and genuine current thread/turn IDs. Supported codex_app
create_thread/send_message_to_thread wrappers remain evaluation-only; scenario
decisions cannot authorize a real novel or count as genuine human participation.
Direct realtime containers are rejected by native/evaluation routes. Genuine
native/evaluation snapshot text can still quote wrapper text; parser labels follow
the explicit source container, not guesses from its wording. Never fabricate such
a snapshot to relabel realtime input.

For every source, copy only returned `data.text` exactly into the current
conversation user message and include `data.input_artifact` unchanged in
input_artifacts before digest/save. Verify equality; reuse the unchanged artifact
and pending payload on retry. Fresh context retains the source labels and context
without granting the artifact creative-source authority. Realtime capture/save
is independent of retrospective enablement/initiation and needs no host identity.
Native/evaluation capture retains its required current thread/turn IDs;
session retrospectives follow their separate current-session and sharing rules.
These legacy transcript rules do not apply to native Markdown notebook writing.

Prepare one conversation envelope with the confirmed expected HEAD and chain,
one exact current user message, one prepared assistant message, typed captures,
sources and honest continuity coverage. Use records.new_exchange and
records.digest, then `exchange save --novel PATH --input FILE --json`.
Wait for successful save before displaying that exact response; add no unsaved
creative suffix. Repeat automatically on every subsequent turn without requiring
another skill invocation. Bootstrap metadata does not replace conversational
capture. On failed save, disclose unsaved work, checkpoint and unchanged pending
exchange; pause further authoritative changes. A scoped filesystem retry may be
needed when the sandbox denies hard links. Never bypass held locks. An interrupted
saved response can be recovered, but display or acceptance is never inferred.

This display boundary includes progress commentary, not only the final reply.
Before confirmed save, operational updates may describe reading, preparation or
retrying, but must not disclose story ideas, captured facts, canon outcomes,
continuity judgments or checkpoint summaries. Put all such creative content in
the one prepared assistant message and save it first. Failure notices may disclose
the unsaved state as above; they must not present an unsaved creative result as
established. Display the saved message exactly, including leading/trailing spaces
and newlines; do not add a formatting newline or other unsaved text.

Only local managed metadata and exchange bundles are writable. No automatic
push, provider call, manuscript edit or hidden-reasoning capture. Review preferences
do not waive authority and persistence safeguards. Load the shared workflow for
the requested action and disclose features still unavailable in this bundle.

## Optional session retrospective

For `$novel-retro` or a requested retrospective, follow installed
`.novel-creator/workflows/retrospective.md` (or `retrospective.md` beside this
workflow). Automatic participation is off and an explicit opt-in lasts only
this active writing session; run only at explicit session closure after any
authorized pending normal save. Never save an unsaved draft for retro. Follow the
workflow for stopping debugging or taking an explicitly requested live snapshot.
Default to generalized evidence. Display the entire outgoing issue and
attachments and the target repository, bjarkig82/novel-creator, for author
approval before upload. Retro creates no code fix, PR, story exchange, story
files or commits. Stored records never enable it.
Old contributor commands are recovery-only; preserve historical notices and use
the existing reserve/confirm/reconcile protocol during normal legacy saves.
