# Exchange format (UTF-8 JSON)

One object. No extra fields. All root fields are required except lang, card and audio_credit; event commentary, images, hold_ms, strong and audio are optional.

- title: nonempty string (human-facing title)
- date_label: nonempty string (date or explicit "日付不明", do not guess)
- summary: nonempty string (what changed and why)
- provenance: nonempty string (what source is available, what is quoted/edited/reconstructed; publication status)
- decisions: array of strings (chosen branches, rejected branches, unresolved or "未決定"; empty if none recorded)
- lang: optional, "ja" (default) or "en". Selects the wording of the page interface (buttons, headings, labels). It does not translate anything: every string in the JSON is shown as written. Omit it for Japanese records; an omitted lang and "ja" build the same bytes.
- card: optional object with exactly url and image. Adds the metadata that lets X and other services show a link card (title, summary, picture) when the page URL is posted. url is the public https address of the page folder, ending in `/`; image is one image reference, PNG only (1200×630 recommended). The page itself loads nothing from it. Add it only when the publication address is decided, and check the picture for sensitive information, because it appears outside the page. An omitted card builds the same bytes as before.
- audio_credit: required when any event has audio, and not allowed otherwise. Nonempty string naming the voices and the synthesis software or performers, and stating that the audio files follow their own terms, not the license of the page. Shown in the page header.
- events: nonempty chronological array of objects, each with speaker (nonempty string), text (nonempty string), optional commentary (nonempty string), optional images (array of image references in display order), optional hold_ms (integer, 1 to 60000), optional strong (true), and optional audio.
- strong: shows the whole text of the event in bold, in both views. Omit it unless true. Do not use it on an utterance in 原文版, because emphasis is an edit.
- hold_ms: the minimum wait in milliseconds at 1× after the event has been fully shown, before playback moves on. It is divided by the playback speed, like the other waits, and never shortens them (500 for text, 1800 with images). Use it to let a short but important utterance stay, for example every utterance of one speaker. It changes timing only, not the text, so it can be used in 原文版.
- audio: recorded sound for the event, an object with text and/or commentary, each a local path `media/NAME.mp3` (same naming rules as images). commentary requires the event to have commentary. Instead of one path, each may be an array of {"voice": name, "src": path}, one per voice with the default first; the player then offers a voice selector for each speaker (and for the commentary). The sound must read the recorded words; corrected readings belong in the synthesis step, never in text. If any event has audio, the player uses only these files and shows no device voice selectors; events without audio play as text. Sound is off until the viewer turns it on. The MP3 signature is checked, the sound is not decoded, so listen before delivery. Check that the voice's terms allow distribution.

Speaker labels distinguish verbatim quotations and summaries where applicable. Commentary is the view author's newly generated observation, not a source participant's remark. Preserve paragraph breaks in text. No HTML or markdown is required: all strings are rendered as plain text, except that an http(s) URL in an event's text becomes a link (in the static transcript always, during playback once its line is complete). Write a link as `name: URL`; the URL itself is the link text.

### Images (optional)

Each image is an object with exactly two nonempty strings:

- src: a local relative path in the form `media/NAME.png` or `media/NAME.svg`. NAME begins with an ASCII letter/digit and contains only ASCII letters/digits, underscores and hyphens. Resolve it relative to the input JSON's directory. Absolute paths, URLs, symbolic links and traversal are rejected.
- alt: alternative text describing the image, rendered as the image's accessible name.

The builder copies each referenced file once into the ZIP, preserving that path. The original JSON continues to contain relative references. The inline generator embeds the same files as derived base64 image URLs; no network is used. Images are displayed after the event text, before its commentary, in both views. During playback an image appears only after the text has been read aloud, or, without sound, after a reading time of 80 ms per character (at least 500), and the commentary follows 1800 ms later, so that neither pushes the previous part off the screen too early. Image-bearing events without a displayed annotation have a slightly longer dwell time. Images stay visible as later events play, disappear when seeking before them, and do not depend on the commentary setting. Image-only events use a short nonempty textual description as their text. Old text-only input is unchanged.

PNG files must have a valid signature, header, chunk structure/CRCs and end marker (pixel data is not decoded). SVG must be UTF-8 and use passive SVG shapes/text/gradients/markers supported by `scripts/media.py`; no scripts, stylesheets, event attributes, foreignObject, external images, external resources or processing instructions. The player uses an image element, not embedded SVG markup. Convert unsupported SVG to PNG. Review all images for sensitive information before delivery.

Example (fictional):
```json
{
  "title": "不要になった集計ツール",
  "date_label": "架空の例",
  "summary": "要求を目的に戻して、既存ツールで解決した。",
  "provenance": "架空の対話。解説は追加した注釈。",
  "decisions": ["採用：既存の集計機能", "棄却：新規開発"],
  "events": [
    {"speaker": "利用者", "text": "集計ツールを作りたい。"},
    {"speaker": "AI", "text": "何を観測したいですか？", "commentary": "手段を仕様にせず目的を確認している。", "images": [{"src": "media/diagram.svg", "alt": "要求から目的へ戻る矢印"}]},
    {"speaker": "利用者", "text": "既存の月別集計で十分だった。"}
  ]
}
```

Supply the example image at `media/diagram.svg` next to the JSON, or omit the images field to run it without external files.

Output: a ZIP containing index.html, style.css, replay.js, replay_data.js and replay.json, plus only the referenced image and audio files (if any). The last is the edited, privacy-checked input representation, not the original private source. The JS data is derived from JSON. The source transcript remains outside the ZIP unless a user explicitly requests otherwise.

Inline preview uses the same JSON and the same player; build the self-contained HTML fragment using scripts/inline.py and the instructions in inline.md. No separate data format is introduced.
