# Inline preview

For an explicit inline playback request, use the same edited, validated JSON used for ZIP output.

1. Run:
   `python3 -B <skill-dir>/scripts/inline.py <input.json>`
   The script writes the complete self-contained HTML fragment to stdout. Capture it with sufficient output budget (or read a private scratch copy in full if needed). It uses the ZIP player's template, original JavaScript and original CSS and embeds the data safely. The source speaker text and commentary remain plain text.
2. Present the generated fragment in the current chat's supported interactive app/HTML rendering component, with a title such as “PLATON — プレビュー”. Treat this as the user's requested interactive player; use the platform's currently applicable rendering and interaction rules. Embed the complete fragment as raw app content where the surface supports running the original script and its native buttons; keep that content unchanged. Do not place source code in ordinary prose or ask the user to copy it into a browser. No network access, external assets, live AI calls, or separate service are needed.
3. The player starts paused. The icon buttons are grouped by kind: ⏮︎ (“先頭へ”) goes to the start, ▶︎/⏸︎ toggles “再生”/“一時停止” for continuous playback, and ❮/❯ (“1 つ戻る”/“1 つ進む”) moves one event back or forward. The names are available through button tooltips and accessible labels. In the “解説” settings group, “表示” controls commentary visibility and “出たら一時停止” controls automatic pausing at displayed commentary; hidden commentary does not trigger an automatic pause. Use the selector in the “速度” settings group to change playback speed, and the seek bar to change playback position. A collapsed static transcript and decision list are available if the user cannot play the script.
4. If rendering the original interactive fragment is unsupported by the current surface, report that limitation clearly and offer static text or the standard ZIP builder. Never claim a working inline player merely because HTML was generated. Do not expose internal rendering-system details.

The source for both views is the same JSON. Reuse it if the user subsequently asks to export the preview as ZIP; if no longer available, recover the data accurately or disclose that it must be regenerated. Never publish the preview without authorization.
