---
name: novel-audiobook
description: Use when the writer asks to choose, try, or save audiobook voice and narration direction for the selected book.
---

Follow [project routing](../../references/notebook.md) to establish the selected
`novel_path`. Read its project brief in `notebook/project.md`.
Read the project brief, relevant saved style or audiobook notes, and a representative
saved chapter under `manuscript/`. Use the selected book's normal context paths.
Read only the materials needed for this recommendation. Never open, print,
search or source `.novel` or include private settings in chat or diagnostics.

Use the external `novel-creator audiobook generate --help` to check the supported
voices. Propose one listed voice and one short delivery direction. Explain how
they fit the viewpoint, pace and dialogue, citing details from the chapter.
Keep the recommendation in chat. Offer a one-off chapter trial using `audiobook
generate --novel PATH --chapter CHAPTER --voice VOICE --direction DIRECTION`.
Run it only when the writer chooses a trial, following the book's audiobook
disclosure about OpenAI, AI-generated narration and charges. A trial leaves
project settings intact.

Only after the writer approves saving specific values, run the external
`novel-creator audiobook configure --novel PATH --voice VOICE --direction DIRECTION --json`.
Pass only the approved flags as separate arguments. For a verified notebook
with a retained legacy directory, include `--format novel-notebook` on both
commands. The settings command edits the selected keys locally. Report which
keys were saved. Keep manuscript files, history and the Git index intact.
