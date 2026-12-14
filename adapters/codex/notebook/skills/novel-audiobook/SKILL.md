---
name: novel-audiobook
description: Use when the writer asks to plan audiobook casting, preview or revise a script, or choose, try, or save narration settings for the selected book.
---

Follow the selected format-1 notebook’s instructions and read its [project brief](../../../notebook/project.md). Resolve chapter choices through the manuscript index and verify which saved file owns each chapter.

## Propose the sound

Read the book brief, relevant character and style notes, any existing cast guide or
approved scripts, and a representative saved scene. Never open, print, search or source
`.novel`. Use `novel-creator audiobook generate --help` for supported voices. Suggest a
narrator and a short direction that fits the viewpoint, pace and dialogue. Begin with a
hybrid cast in which the narrator plays most parts and selected recurring characters
get dedicated voices. Ask about meaningful choices still open. The writer can choose a
single narrator or a fuller cast. Reuse approved role IDs and assignments. Propose a new
assignment when a recurring character first needs one. Use the narrator for minor parts
without a separate approved assignment.

## Show one sample

Choose a scene with narration, a lead character's dialogue and, where available,
a smaller part. Read its canonical prepared wording and paths with

```text
novel-creator audiobook script source --novel PATH --chapter RELATIVE.md --json
```

Use the returned `prepared_text`, `chapter`, `chapter_id`, `source_sha256`,
`path`, `cast_path` and `sample_path`. This reads the saved working chapter, including
uncommitted edits. Keep prepared text out of diagnostics. Add `--format novel-notebook`
to all audiobook commands when the verified notebook retains a legacy directory.

Show the sample in chat in the chapter script format below, with the source
chapter and exact excerpt. Let the writer adjust the cast and cues. Save the
approved cast and sample only when the writer authorizes saving them. Validate the
saved preview with `audiobook script check --novel PATH --chapter RELATIVE.md --sample --json`.
The sample stays a draft and never supplies MP3 passages. Reuse its approved
passages in a chapter script where the current prepared source still matches.

## Draft and review chapters

After the writer approves the approach, prepare the chapters they request. Keep
proposals in chat until the writer authorizes saving the specified production
files. Use `audiobook-scripts/cast.md`, `audiobook-scripts/sample.md`, and the
chapter path from `script source`. Notebook chapter files use
`audiobook-scripts/chapters/<chapter-id>.md`. Legacy files mirror the path under
`manuscript/` inside `audiobook-scripts/chapters/`. Follow the book's save rules.
Before reading or editing production files, verify each path is inside the selected
book, its parents are ordinary directories, and any existing file is an ordinary
single-link file. Stop and report the path if it is redirected. Preserve the
manuscript, private settings, MP3s and Git index. Script authoring and validation
need no API key, audio extra or TTS request.

- Match the prepared wording and order exactly. Keep words and attached punctuation
  together at passage and excerpt boundaries. Break at whitespace or the start or end
  of the source. Join standalone punctuation to adjacent spoken words so that each
  passage and each synthesis chunk has a verifiable spoken opening.
- For uncertain attribution, use `narrator` and `pending` and show the writer the
  flagged passage. After the writer resolves it, record `confirmed` for the agreed
  assignment, or `accepted-fallback` if the writer chooses to keep the narrator.
  For ambiguity intended for the listener, use `narrator`, `confirmed`, and a neutral
  cue. Keep the hidden identity and any later reveal out of the performance.
- Validate the saved draft with `audiobook script check --novel PATH --chapter RELATIVE.md --json`.
  Summarize any report flags. Only if the writer asks to mark the reviewed chapter ready,
  use `audiobook script mark-ready --novel PATH --chapter RELATIVE.md --json`. Pending
  attribution blocks readiness. Valid direct edits to cues and cast assignments are
  used at the next generation, and a shared cast change applies to every script using
  that role. To change existing MP3s, the writer must request regeneration.

### Refresh after a source edit

Read the current saved script, cast and canonical source again. Treat changed
prepared wording as stale. Show the writer what changed. Carry over reviewed
assignments, neutral ambiguity and cues only where the saved passage matches
unambiguously. Surface removed or unmatched cues and uncertain new assignments
for review. An agent refresh returns the chapter to `draft`. After the writer
authorizes the refresh, preserve a recoverable copy of the last saved script.
Use a Git version only if it contains the exact current script bytes. Otherwise
save an approved backup outside the canonical chapter paths. Check that the
script, cast and prepared source still match the versions reviewed before
writing. If any changed, reread and reconcile the new edits. Run `script check`
again after the authorized save. A notebook uses the stable chapter ID to
recognize renames. For a confirmed legacy path move, check the new canonical
path before moving the script and updating `chapter_ref`. If the destination
already has a different script, preserve both copies, report the conflict and
reconcile it with the writer before proceeding.

## File format

Use UTF-8 and fenced blocks without indentation. Use matching fences of three or
more backticks or tildes, long enough to enclose the text. Blank lines may separate
blocks. Use only the documented JSON keys, each once.

The cast guide has one `json` fence with optional Markdown notes around it. Its
object contains `format`, `version` and `roles`. Role IDs match `[a-z][a-z0-9-]*`.
Include `narrator`. Each role has a `name` and may have a supported `voice`,
single-line `direction` and existing `character_ref`. The three optional fields
accept null. A role without a dedicated voice uses the narrator's voice.

```json
{"format":"novel-audiobook-cast","version":1,"roles":{"narrator":{"name":"Narrator","direction":"Quiet curiosity."},"iris":{"name":"Iris","voice":"sage"}}}
```

Begin a script with a `json` fence. Copy the actual source fingerprint. A
notebook needs its stable `chapter_id`; omit it or use null for legacy. Use
`kind: "chapter"` and `status: "draft"` for a chapter draft. For a sample, use
`kind: "sample"`, keep `status: "draft"`, and include
`"excerpt":{"start":N,"end":M}` with zero-based Unicode code-point offsets in
the LF-normalized prepared text. End is exclusive. Use the entire chapter's
fingerprint for either kind.

```json
{"format":"novel-audiobook-script","version":1,"kind":"chapter","chapter_ref":"manuscript/chapters/shore.md","chapter_id":"chapter-shore","source_sha256":"COPY_SOURCE_SHA256","status":"draft"}
```

After the header, repeat a `json` metadata block and a nonempty `spoken` block
for each passage. Metadata contains `role_id`, `attribution` and an optional
single-line or null `cue`. Keep labels and cues out of the spoken text.

```json
{"role_id":"narrator","attribution":"confirmed"}
```
```spoken
The radio fell silent.
```
```json
{"role_id":"iris","attribution":"confirmed","cue":"Quiet, with clipped delivery."}
```
```spoken
“Try it again.”
```

## Audition or generate

Generate audio only after an explicit request from the writer. Before running,
disclose that OpenAI receives the selected text, produces AI-generated narration
and may charge for the request. For a one-off narrator
audition, use `audiobook generate --novel PATH --chapter RELATIVE.md --manuscript-only --voice VOICE --direction DIRECTION --json`.
Pass only the selected flags as separate arguments. The trial leaves book
settings intact. To save specifically approved default values, use
`audiobook configure --novel PATH --voice VOICE --direction DIRECTION --json`
with only the approved flags and report the keys saved.

Regular `audiobook generate` uses a valid ready script automatically and uses
the manuscript where no chapter script exists. It stops before synthesis if
any selected script is draft, stale or invalid. Help the writer review and fix
the script, or use `--manuscript-only` when the writer requests an export
directly from the manuscript. Report the source alongside each completed MP3,
and identify the failed chapter if generation stops.
