<!-- novel-creator:audiobook:start -->
## Chapter audiobooks

Only an explicit audiobook or narration request authorizes this operation. Requests
for help or explanation are read-only. In a notebook, resolve chapter numbers,
ranges, titles and IDs through the manuscript index and verify the current
saved files that own those chapters. In a legacy book, use explicitly
established saved Markdown paths below `manuscript/`. Ask only to resolve
ambiguity. Do not save chat drafts, create a writing exchange or checkpoint,
or capture manuscript text or the key for diagnostics.

Before running, tell the writer that the selected saved text goes to OpenAI,
the voice is AI-generated, and API charges may apply. From an audiobook-enabled
Novel Creator package environment, invoke
`novel-creator audiobook generate --novel PATH --chapter RELATIVE.md --json`,
repeating `--chapter` in the selected order. Pass explicit arguments without
shell interpolation of manuscript content or reading the key through tools.
The command writes MP3s under the ignored `audiobook/` directory. Report the
completed MP3 paths and the failed chapter if generation stops.
For a verified notebook that retains its legacy directory, add
`--format novel-notebook`. To choose a voice and delivery direction, use the
installed novel-audiobook skill when available. Recommendations stay in chat
until the writer chooses a trial or approves saving specific defaults.
<!-- novel-creator:audiobook:end -->
