# Exchange format (UTF-8 JSON)

One object. No extra fields. All fields except event commentary are required.

- title: nonempty string (human-facing title)
- date_label: nonempty string (date or explicit "日付不明", do not guess)
- summary: nonempty string (what changed and why)
- provenance: nonempty string (what source is available, what is quoted/edited/reconstructed; publication status)
- decisions: array of strings (chosen branches, rejected branches, unresolved or "未決定"; empty if none recorded)
- events: nonempty chronological array of objects, each with speaker (nonempty string), text (nonempty string), and optional commentary (nonempty string).

Speaker labels distinguish verbatim quotations and summaries where applicable. Commentary is the view author's newly generated observation, not a source participant's remark. Preserve paragraph breaks in text. No HTML or markdown is required: all strings are rendered as plain text.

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
    {"speaker": "AI", "text": "何を観測したいですか？", "commentary": "手段を仕様にせず目的を確認している。"},
    {"speaker": "利用者", "text": "既存の月別集計で十分だった。"}
  ]
}
```

Output: a ZIP containing index.html, style.css, replay.js, replay_data.js and replay.json. The last is the edited, privacy-checked input representation, not the original private source. The JS data is derived from JSON. The source transcript remains outside the ZIP unless a user explicitly requests otherwise.

Inline preview uses the same JSON and the same player; build the self-contained HTML fragment using scripts/inline.py and the instructions in inline.md. No separate data format is introduced.
