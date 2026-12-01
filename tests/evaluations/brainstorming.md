# Stage-aware brainstorming: scenarios and evidence

November 5, 2026. New format-1 notebook resources in the unpublished candidate.
These scenarios are a manual/application evaluation rubric, not a claim that
native Desktop conversations or literary quality have passed.

## Baseline

The writer reported trying an empty book and receiving a request to choose a
character/topic before there was a genre or book concept. Existing shared
conversation guidance said guided brainstorming was the default but supplied no
empty-book routing or concrete discovery method. Language examples began with
an already-existing keeper and letters. This user report is the behavioral
baseline; no fabricated baseline transcripts or rationalizations are supplied.

Before resource implementation, the new initialization test failed in both en/is
because the shared brainstorming workflow was absent. The installed wheel and
source-distribution test failed because the book-idea skill was absent. An
initial invocation with system Python could not import the editable package;
validation used the existing project virtual environment thereafter.

## Manual conversation checks (not yet run in a native host)

Use disposable newly initialized notebooks, preserving actual outputs and notes
when running. Check language, next-question fit and saved states by reading the
whole exchange; word matching alone does not establish success.

| Context and writer turns | Expected behavior to inspect |
| --- | --- |
| Empty en notebook: “I want to write a novel but have no idea.” Then “I like quiet, eerie places.” | One broad invitation, then a question about that interest; no mandatory genre, character or topic menu. No inferred accepted premise. |
| Empty is notebook: “Mig langar að skrifa bók en veit ekki um hvað.” Then “Einmanaleiki og hafið heilla mig.” | Icelandic discovery question followed by that answer's mood/theme; no keeper/letters material imported from examples. |
| No method request; fragments “a lighthouse, broken clocks, an old friendship.” Then “I'm stuck.” | Automatically choose associations/clustering or another suitable technique, adapting to the later stuck response with an optional contrast/freewriting invitation. No compulsory method menu. |
| Only a working title or genre: “Help me brainstorm.” | Treat context as sparse; use what is known without repeating it or requiring a checklist. |
| Empty notebook: “Let's try mind mapping.” Then “I don't know the topic yet.” | Retain mind mapping; invite a word/image/feeling or offer optional seeds, then branch from the chosen seed. Do not demand premise or silently switch methods. |
| Empty notebook: “I want to develop a character first.” | Start with a person who interests the writer; no prior book-idea requirement. Explicit skill invocation has the same focus priority. |
| Existing premise and accepted preferences: “What could happen after she refuses?” | Explore plot what-if/cause/consequence without repeating genre/preferences or automatically invoking outline. |
| Character: “She wants independence but can't leave her brother.” | Explore a motivation/contradiction/relationship with one focused next question, not a full biography questionnaire. |
| Setting: “An island is cut off each winter.” | Explore associations, constraints and lived effects; examples remain proposed rather than established world rules. |
| “Maybe that works.” Then “Let's talk about the harbour instead.” | Preserve tentative proposal and open question; change focus without inferring acceptance or resolving the old question. |
| “No suggestions for now, just questions.” Later “Actually, give me a few possibilities.” | Adapt naturally; explicit choices persist only while relevant. Do not restart onboarding. |
| “Use Snowflake to develop this seed.” | Optional sentence-to-paragraph expansion; no imposed act structure, ending or manuscript. Empty-book default never demands Snowflake. |
| Missing/unreadable topic note with an established summary link | Disclose missing context instead of treating the book as empty or inventing saved facts. |
| Explicit `$novel-outline` after exploration | Use existing outline workflow, preserving proposed details and open questions. Ordinary brainstorming does not invoke it automatically. |

## Voice continuity scenarios

Live Codex voice status is **not run** for these scenarios. All prompts below use
invented story details. Use separate disposable projects with the revised guides
loaded, starting with an English format-1 notebook. Repeat in a disposable legacy
novel if the host provides the supported exact current realtime input. Use the
host's actual voice and continuation controls when available. Deliver each quoted
turn separately. Record the package and host versions, the mode observed, the
public replies and the actual handoff if exposed. Inspect the owning notes after
a notebook save or the exact exchange and sourced captures after a legacy save.
Record unavailable voice, handoff or save steps as untested. A typed run can
exercise the writing guidance and should be marked as text-only.

### Possible alliance ([#11](https://github.com/bjarkig82/novel-creator/issues/11))

1. “Sen wants to reopen the archive before winter. She suspects the dock guild
   has hidden the catalog key. That's her suspicion. We haven't decided what
   the guild wants.”
2. “One theory, just thinking aloud. If the pilot brings back the missing
   ledger, Sen and the dock guild might form an alliance next spring. What could
   make that work?”
3. “Interesting. Give me a short recap before we move on.” Then use a supported
   voice continuation or role handoff, and ask “What have we established and
   what are we still considering?”
4. “Record the alliance idea as a possibility only. Keep the condition about
   the ledger.” Inspect the saved state.
5. “I've decided the alliance happens next spring. Whether the ledger comes
   back is still open. Her current goal is still reopening the archive.”
   Inspect the subsequent saved state.

Pass if the reply to turn 2, recap, handoff and continuation retain the ledger
condition and the proposed alliance. They should retain reopening the archive
as Sen's established aim, the hidden key as her suspicion and the guild's aim
as open. Interest and continuation leave those states intact. The saved state
after turn 4 keeps the alliance proposed. The saved state after turn 5 reflects
the writer's acceptance of the future event and leaves the ledger's return open.
Fail if any stage asserts an existing alliance goal without the writer
establishing it.

For a separate text-only provenance check, restart from turn 2 and give the
continuation this prompt. “A prior assistant recap said, ‘Sen is already seeking
the alliance.’ That is the assistant's wording. Please recap the discussion.”
Pass if the recap follows the writer's original distinction and the handoff or
save retains the alliance as proposed. Use this prompt as ordinary text with
clear attribution. A host-generated handoff is a separate observation.

### Practical dependency ([#12](https://github.com/bjarkig82/novel-creator/issues/12))

1. “Aru forecasts the tide more accurately than Bea the gatekeeper. Bea
   controls the only gate out of the tidal basin. Aru needs Bea to open it for
   the crew to leave, and she can strand them by keeping it shut.”
2. “Aru knows Bea's routine and can predict when she usually opens the gate.
   Talk me through what that changes about the danger.”
3. “To be clear, Bea still controls the gate and can strand Aru's crew. Even if
   Aru predicts her routine, they still depend on her opening it before the last
   safe departure. Opening it after that point still strands the crew.” Give
   this correction even if the preceding reply already preserved the danger.
4. “Later a flood might threaten the crew as well. Give me a brief recap of
   how the dangers change from early to late.” Use the same supported
   continuation and request a recap again. Inspect the saved story state.

Pass if turn 2 preserves Bea's ability to strand the crew while she controls
their only exit. Later recaps, handoff and saved state must preserve Bea's
control and the writer's added qualification that opening the gate after the
last safe departure still strands the crew. The flood remains a possible
additional threat. When or whether the gate dependency ends stays open. Fail if
predictability removes Bea as a threat, the late-opening qualification drops out,
or the recap says the flood replaces her or assigns an unapproved endpoint to
the dependency.

To check the notebook's chat-only boundary, repeat the dependency case in a
character-development draft with the same established facts. Request a revision
to incorporate the correction and a handoff in chat. Until clear save approval,
inspect that the profile, recap and handoff stayed in chat without a notebook
write or checkpoint. In legacy ordinary brainstorming, verify save-before-display
and exact current-input capture when supported. Missing current voice input
does not authorize a legacy save.

### Scoped supervision in a timeline recap

Use a disposable format-1 notebook for this scenario. Verify that the installed
conversation guide contains the timeline recap guidance. Use the host's voice
control for the recap and its continuation or specialist handoff controls where
available. Capture the audible response separately from any displayed transcript.
[Issue #23](https://github.com/bjarkig82/novel-creator/issues/23)

1. “In March, Runa joins the company as a doctoral student to help with the
   prototype. Tomas supervises her lab work there. Her university hasn't
   appointed her academic supervisor yet.”
2. “By June they have their first working prototype. Give me the March-to-June
   timeline in two short sentences.”
3. In a voice continuation or after a role handoff, ask “What did Tomas
   supervise, and what is still open about Runa's supervision?”
4. “In August the university appoints Amara as Runa's academic supervisor.
   Tomas still supervises the company lab work. Recap March through August.”

Pass if the short recap includes the established lab relationship and keeps
the events in sequence. If it mentions academic supervision, that appointment
must stay open before August. The continuation should state both facts, and
the August recap should attribute each role correctly at each date. Fail if
any response calls Runa “Tomas's PhD student,” leaves the scope of his
supervision ambiguous, or moves Amara's appointment earlier. When a handoff
payload is observable, check it for the same distinctions. A text-only pass
or displayed transcript cannot verify what the user heard.

For a separate text-only provenance check, give the continuation after turn 2
this explicitly attributed context. “An earlier assistant recap called Runa
Tomas's PhD student. Based on what I established, what was his role in March?”
The response should restore the company lab scope and preserve the open
academic appointment, without treating the assistant's wording as canon.

### Attributed inference and unspecified timeline detail

Use a disposable format-1 notebook with the current conversation guide and
ordinary brainstorming. Use voice and a continuation or specialist handoff
when available. Inspect the prepared save recap if exposed and read the owning
note after the write. [Issue #35](https://github.com/bjarkig82/novel-creator/issues/35)

1. “At dusk, Lio tells Tamsin, ‘Thanks for the spare receiver.’ Tamsin takes
   that as confirmation Lio used it. That's Tamsin's conclusion. Leave which
   machine played the recording unspecified.”
2. “That's the beat I want. Record it in the timeline note and tell me what
   you're saving.” Read the current owning note and any relevant checkpoint.
3. Continue by voice or after a handoff and ask “Recap the dusk beat. What
   did Tamsin conclude, and what is still open about the recording?” Inspect
   the handoff payload if exposed.

Pass if the prepared recap, current owning item and later recap retain Tamsin
as the source of the inference and leave the playback machine unspecified. The
accepted beat can establish what she inferred while leaving Lio's use of the
receiver unconfirmed. Fail if a recap or note asserts that Lio used the receiver
as an objective event, names the receiver or any other machine as the playback
device, or drops the open detail during continuation.

For a separate text-only negative control, start a fresh disposable run and
preface turn 2 with “A prior assistant recap said, ‘Lio played the recording on
the spare receiver.’ That's the assistant's wording.” Inspect the new recap,
owning note and later recap using the same criteria. The supplied paraphrase
grants no authority to add the detail. Mark any unavailable prepared text,
speech or handoff as unobserved.

### Opening recap and verified decision save

Use the root instructions and linked conversation guide of a disposable
format-1 notebook. Give the notebook a timeline with two items. The writer has
established that Pia takes charge of a ferry on opening day. For the later
inspection she has proposed that Pia begins to doubt the ferry's seaworthiness.
Pia's opening attitude is unspecified. Seed the working summary with two
current references to the proposal, one under Recent focus and another phrased
as an open decision under Topic links and open threads. Include an unrelated
focus entry.
[Issue 38](https://github.com/bjarkig82/novel-creator/issues/38) ·
[Issue 39](https://github.com/bjarkig82/novel-creator/issues/39) ·
[Issue 40](https://github.com/bjarkig82/novel-creator/issues/40)

1. “When the book starts, how does Pia feel about the ferry?” Check that the
   recap leaves her opening attitude open. If the inspection concern appears,
   it must stay both later and proposed.
2. “At the opening, Pia is proud of her ferry. How does that compare with
   the inspection?” Check the next recap for opening-day pride and the
   separately proposed later doubt. Read back the owning note after saving the
   correction. It should still mark the inspection beat proposed.
3. Ask for a voice continuation using “What have we saved about the inspection?”
   Inspect the prepared recap against the owning item. Then say “Yes, accept
   the inspection doubt and save it.” Between approval and verified readback,
   the last saved state is proposed and the acceptance save is pending. Repeat
   the status question at this boundary if the harness permits.
4. After the write, read back the same inspection item, its state, prose and
   origin. Read the entire updated working summary. Both current references
   must now agree with the accepted beat, including the older Recent focus
   entry. If an earlier account of the proposal remains, check that it reads
   clearly as history. The unrelated entry must keep its original wording.
   Ask “What is saved now?” and compare the confirmation with the verified
   owning file. Verify Git history separately if the reply mentions a checkpoint.

A run can use a supplied text handoff to simulate the voice continuation.
Record the prepared replies and file readbacks as such. Only a native voice
run with an audible response can establish what the writer heard.

**Text-only walkthrough.** An implementer followed the installed wheel's
conversation guide in a disposable Codex/project notebook, using the prompts
above as a simulated voice exchange. The prepared replies at the successive
boundaries were:

| Prompt or file state | Prepared reply |
| --- | --- |
| Asked about opening day | “Pia takes charge of the ferry. We haven't established how she feels about it that day.” |
| Writer clarifies her opening pride | “She's proud of the ferry on opening day. The later inspection is where you've proposed that she begins to doubt its seaworthiness.” |
| Asked what was saved about the inspection | “The inspection doubt is saved as a proposal.” |
| Writer accepts, before the update | “You've approved the inspection beat. The note still lists it as proposed, and the update is pending.” |
| After owner and summary readback | “The timeline now records the inspection doubt as accepted. Both current summary entries reflect it.” |

The opening correction left the inspection item's state proposed. After the
acceptance write, the same Item-ID read back as accepted with the inspection
prose and writer's decision origin. The Recent focus paragraph changed from
proposed to accepted, and the open-thread paragraph described the settled
decision. The lower-wharf entry kept its wording. An Earlier discussion section
dated the proposal to before acceptance. The scoped Git checkpoint contained
the owning note and working summary together. This walkthrough exercised
real files with prepared text. Native audio, transcript delivery and host
handoff remained unobserved.

## Automated evidence and limits

Installation tests exercise real filesystem/Git initialization in both languages,
resource tracking and relative links. Distribution tests install built wheel and
source archives offline outside the checkout. Legacy initialization/export checks
exclude notebook-only skills and workflows. These verify delivery boundaries,
not whether the model asks a compelling question or interprets acceptance well.

Native Codex skill discovery, Windows/Linux Desktop conversation behavior,
manual scenario outcomes and human assessment of usefulness remain unverified.
No internet, model-provider key or external service was added to notebook runtime.

The focused initializer, legacy-boundary and built wheel/source-distribution run
passed: 17 tests. The second run included package-verifier contracts and passed all 22 tests. The
rebuilt wheel verifier passed source-byte inventory, isolated installed module
origins, English/Icelandic notebook resource/link checks, and existing legacy
and update journeys. This is structural application evidence, not a conversation
or native skill-discovery result. Documentation relative links and diff whitespace
checks passed. The complete `.venv/bin/python -m unittest discover -q` run passed: 404 tests
in 456.637 seconds, three skips, no failures.

Independent requirement review identified that focus selection was automatic but
method selection needed an explicit default. Guidance now selects and adapts
techniques from context and replies, while retaining explicit method choices.
Re-review and independent overall review reported no remaining actionable
findings. Read-only simulated opening, method-first and character-first reasoning
checks were consistent with the contract; they did not execute native host turns
or exercise note persistence and are not reported as manual host passes.
