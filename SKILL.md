---
name: platon
description: Convert provided or visible conversation transcripts, work logs, and recollections into a PLATON (推論の動くビュー／動解) inline annotated playback in ChatGPT or offline static HTML and ZIP using a fixed player. Use when the user asks to PLATON化, インライン再生, 試写, create a moving note or 動く事例集, or show how a reasoning path developed with pauses and commentary rather than only its conclusion.
---

# PLATON

PLATON is a moving view of recorded reasoning, one view of the LLint concept, not a new inference engine. Preserve observations, choices, discarded alternatives and changes of premise instead of inventing a clean success story. Use the fixed player shipped here; never reimplement it for each conversation.

## Workflow
1. Identify the requested source and scope. Use only dialogue or logs actually available. If material is missing, state the limitation; do not present a reconstruction as a verbatim transcript. A recollection is not a recorded dialogue. Use the user's language (Japanese by default for Japanese material). For an English page set root `lang` to `"en"` (interface wording only). A translated record must say so in provenance and speaker labels and point to the original; a translation is not a verbatim transcript.
2. Keep the sequence and important original user utterances where safe. Condense verbose assistant/tool output if useful, marking each summarized speaker as 編集要約 or equivalent. Explicitly state when edited/abridged. Distinguish source quotations, summaries, and new commentary. Never invent quotes, outcomes, dates, or private/internal reasoning.
3. Identify observable turning points: questions revealing a purpose, premise changes, comparisons, rejected branches, backtracking, choices, and remaining uncertainty. Attach concise explanatory commentary to those events, not every line. Make each commentary explain the *reason for the transition*, not repeat the event. Preserve failures and discarded branches where relevant.
4. Before writing deliverable data, inspect for credentials, identifying information, employer/customer secrets, private URLs and other sensitive content. Do not include raw private logs in output. When public suitability is uncertain, keep that material out of a publishable version; request the user's decision if a redaction or release matters. A private draft does not constitute permission to publish. Never upload to a public site without an explicit user request and any required confirmation.
5. Produce the JSON described in [references/exchange.md](references/exchange.md), using the existing source as primary information. Include a clear title, short summary, source/provenance and decision/branch list, and chronological events. For diagrams or images present in the source, include optional images references and the corresponding local PNG or passive SVG files; distinguish reconstructed illustrations from original assets in provenance. Review image contents for sensitive information as well. The target is a faithful, accessible view, not a word-for-word export unless explicitly requested and available.
6. Select the output mode based on the request:
   - Default or ZIP requested: follow the ZIP workflow below.
   - インライン再生 / 試写 / preview requested: follow the inline workflow below; do not create a ZIP unless requested.
   - Both requested: generate both from the same validated JSON, without re-editing content.
7. State any edits, missing source, inferred classifications or verification limits. Mention the need for separate public-release review if applicable.

## ZIP workflow
Run the bundled builder from its actual path, with input JSON and a *new* output ZIP path:
   `python3 <skill-dir>/scripts/build.py <input.json> <output.zip>`
   Run ZIP integrity tests and inspect the generated static text for completeness and safe escaping. Keep the bundled replay.js/style.css/template unchanged. The zip works locally via opening index.html, without network/API/server. Do not generate a replacement engine, add external dependencies, or require live AI calls.
Deliver the ZIP as a private saved file; use the Library skill when available.

## Inline workflow
Read [references/inline.md](references/inline.md). Generate the standalone interactive fragment with the bundled inline generator, passing the same edited JSON. Display the actual interactive player in the chat response using the available inline app-rendering capability if supported; do not return merely a code fence, HTML file link, or picture as if it were an inline player. Reuse the generated fragment and fixed engine; do not invent a new player. If the current surface cannot render an interactive app, explicitly state this and offer the static view or ZIP instead. Do not claim actual rendering or successful playback without evidence. The inline player is a preview, not publication.

## Fixed player
The PLATON player has three groups of icon buttons: ⏮︎ (“先頭へ”), ▶︎/⏸︎ (one button that toggles “再生”/“一時停止”), and ❮/❯ (“1 つ戻る”/“1 つ進む”). Button names are available through their tooltips and accessible labels. In the “解説” settings group, “表示” controls commentary visibility and “出たら一時停止” controls automatic pausing when displayed commentary appears. Hidden commentary does not trigger an automatic pause. The “速度” settings group contains the playback speed selector. The player also supports seeking and static full text. There is no separate playback-mode selector. Each event has a speaker, text, optional commentary, and optional images. Images appear after the event text in both playback and the static memo; use the exchange format and shared builder/inline generator, not raw HTML in text. Preserve this behavior unless the user explicitly asks for a player revision.

A quality improvement to content should change JSON or these instructions; an intentional player change should update the shared asset and be tested once, not be regenerated ad hoc per output.
