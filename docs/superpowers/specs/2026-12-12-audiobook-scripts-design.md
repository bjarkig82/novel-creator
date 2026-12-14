# Audiobook scripts

## Goal

Give the writer a short conversation about how the book should sound, then turn those decisions into editable scripts that the existing audiobook generator uses automatically when available. Characters should sound recognizable across chapters and still respond naturally to what happens in a scene. The manuscript remains the source of spoken wording and story order.

## Approaches

- **Separate scripts per chapter.** The writer can read the performance cues and lines in order, and the renderer can eventually use the same artifact. The copied spoken text needs a check against the saved manuscript. The writer chose this approach.
- **Annotations stored separately from the wording.** The manuscript remains the only copy of the text, with a preview that assembles it with the cues. Revising a passage can break the attachment between a cue and its line, and review depends on the assembled view.
- **Cues in the manuscript.** Putting production instructions beside the prose makes the relationship to individual lines obvious. Those instructions would also appear in the author's manuscript editing workflow and would need to be accounted for by manuscript exports.

## Writer workflow

1. The audiobook skill reads the book brief, relevant character and style notes, any existing audiobook choices, and a representative saved scene. Ask about the sound and pace the writer wants where the available context leaves a meaningful choice. Propose a narration direction and a small cast. Start from a hybrid model where the narrator performs most parts and selected recurring characters get dedicated voices. The choice belongs to each book, so the writer can choose a single narrator or a fuller cast.
2. Show one representative scene with narration, dialogue from a lead character, and a smaller part when the manuscript has a suitable example. Use the same format as a full script and identify its source chapter and exact excerpt. The writer can adjust the cast and cues before expanding to a chapter. Once approved, the sample can be saved and its reviewed passages reused in the chapter script if the source still matches. The sample is a script preview. An audio trial remains a separate operation.
3. After the writer approves the approach for the book, save the cast guide and prepare the chapters they request. Reuse the existing cast. Propose a new assignment when a recurring character first needs one. Minor parts use the narrator unless the writer has approved another assignment. The writer can edit cues and assignments and mark a chapter script ready for audio generation.
4. Ask for the audiobook as usual. The existing generator uses the ready script for each selected chapter that has one and reads directly from the manuscript for chapters with no script. It reports which source each MP3 used.

## Cast guide and scripts

Keep production files in a book-local `audiobook-scripts/` directory outside the Git-ignored MP3 output directory. Use a shared `cast.md`, a sample file, and one Markdown file per scripted chapter under `chapters/`. Files can be versioned with the book under its usual save rules. Keys and private runtime settings stay in their existing locations. Writing a script leaves manuscript files, audiobook settings and MP3s untouched.

The cast guide records the book's narration style, stable role IDs, display names, and baseline delivery. Include a preferred supported voice when the writer has chosen one. Characters played by the narrator can share the narrator's voice and have their own delivery notes. Keep a character's role ID when their display name or casting changes. Use existing character references where available, without requiring a character entry for every minor part.

Scripts use structured Markdown that is readable in an editor and can be parsed without interpreting free-form notes. Each script records its source chapter path, notebook chapter ID if available, source fingerprint, and draft or ready status. Each passage records the cast role, any optional local delivery cue, and the exact spoken text. Passage order is playback order. Here is a sketch of the reading experience. The implementation plan can settle the precise Markdown grammar.

> **Narrator**
>
> The radio fell silent.
>
> **Iris** · Quietly, with clipped delivery
>
> “Try it again.”

Reuse the current audiobook text preparation rules for which parts of the Markdown become spoken text. The script covers that text once and in order, with the same wording and punctuation. Speaker labels and cues are separate fields. A single guide entry provides the baseline voice and direction. A local cue can change the performance for a moment without changing the cast assignment.

When the agent cannot confidently identify the speaker, use a narrator-delivered passage and flag the attribution for review. When the ambiguity is intentional for the listener, use a neutral performance that preserves it and keep that direction in the script even if the author knows who is speaking. Preserve later reveals by using neutral casting for the passage and keeping production cues out of the spoken text.

## Validation and revisions

- Resolve the saved chapter through the manuscript index in a notebook and use the established manuscript path in a legacy novel. Apply existing audiobook file and project boundary checks to both formats. Use stable chapter identity for notebook script names and mirror the manuscript-relative path for legacy scripts.
- Validate the saved source fingerprint, passage coverage, order, and cast references. An excerpt validates against its identified source range and is never a ready chapter script. A chapter can be marked ready when validation passes, the writer resolves or accepts every flagged attribution, and the writer asks to mark it ready. Accepting a flag can keep the narrator fallback. Intentional ambiguity is a delivery choice and can appear in a ready script.
- A writer's direct edits to cues or assignments preserve ready status when the current script still passes validation and has no pending attribution flags. The workflow checks the current files whenever it reviews or updates a script. An agent refresh returns the script to draft for the writer to review again.
- When the source changes, report the script as stale. Offer to refresh it against the current chapter, preserving cues where a passage can be matched unambiguously and surfacing the rest for review. Keep the last saved script recoverable and protect concurrent edits. Renames in notebook projects can be reconciled through chapter identity. A legacy path change needs to be confirmed before relinking.
- Changing a cast entry updates the shared role for every script that uses it. Keep role references valid and surface any unresolved role before marking a script ready. The current cast guide applies to future renders. Previously exported MP3s need an explicit regeneration to reflect a cast change.

## MP3 generation

- Find the script by the same chapter identity or path used to save it. Preflight the whole selection before the first synthesis request. For a matching ready script, verify the current chapter, cast, and script and resolve voice and delivery for each passage. With no matching script, use the existing manuscript path. A sample never counts as a chapter script.
- If a chapter has a draft, stale or invalid script, report the affected chapter and how to resolve the problem before making a TTS request. Provide an explicit manuscript-only mode for the entire request. This lets the writer generate a regular narration while a script is still in progress and makes the source selection intentional. Chapters with and without ready scripts can appear in the same request.
- For scripted chapters, the cast guide supplies the baseline voice and direction. A role with no dedicated voice uses the narrator's voice. For narrator playback, explicit `--voice` and `--direction` values override the cast guide's narrator defaults, which in turn override the existing project defaults. Role-specific direction and passage cues supplement that baseline where applicable, with the most specific cue taking precedence. Overrides for the narrator leave dedicated cast voices in place.
- Reuse the current speech provider and MP3 output path. Send only the exact spoken text as the text to read and send applicable delivery cues separately. Keep passages in script order. Preserve the existing opening-transcript check for synthesized chunks, output safety, complete replacement of each chapter file, end-of-chapter silence and reporting of already completed files on partial failure. Keep the existing single-narrator behavior for manuscript playback.

## Delivery scope

Deliver the conversation, sample, cast guide, chapter scripts, local validation, and automatic MP3 integration together. Add the script workflow to the existing `novel-audiobook` skill and keep narrator recommendation and configuration available. Script creation works without an audiobook API key or a TTS request. Support new and existing legacy novels and notebooks through their normal installation and project update paths, including verification of the installed skill and any workflow links.

For the script feature, cover saved source selection in both formats, multilingual wording and punctuation, consistent cast references across chapters, dialogue attribution, preservation of intended ambiguity, stale and manually edited scripts, and safe updates for existing projects. For the renderer, check mixed chapter selection, invalid scripts before any synthesis request, manuscript-only mode, voice and cue precedence, passage order, and output preservation on generation failure. Review a dialogue-heavy scene as a writer would, validate the file, and use an authorized live render to listen for wording fidelity, audible seams and recurring voice consistency. Report any limits on live verification. The builder can choose the validation command shape, exact grammar and playback implementation while keeping the workflow and guarantees above.
