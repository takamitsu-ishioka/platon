"""Generate a standalone HTML fragment for inline PLATON playback."""
import html
import json
import sys
from pathlib import Path
from build import ASSETS, render, serialize, validate


def fragment(data):
    validate(data)
    # Reuse the exact player markup and controls from the original template.
    document = render(data)
    player = '<section id="replay">' + document.split('<section id="replay">', 1)[1].split('</section>', 1)[0] + '</section>'
    first = data["events"][0]
    fallback = '<div class="speaker">' + html.escape(first["speaker"]) + '</div><div class="line">' + html.escape(first["text"]) + '</div>'
    player = player.replace('aria-label="対話の再生画面"></div>', 'aria-label="対話の再生画面">' + fallback + '</div>', 1)
    # Avoid executable markup in user-derived JSON embedded inside a script tag.
    events = serialize(data["events"]).rstrip().replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    css = (ASSETS / "style.css").read_text(encoding="utf-8")
    js = (ASSETS / "replay.js").read_text(encoding="utf-8")
    decisions = "".join("<li>" + html.escape(d) + "</li>" for d in data["decisions"]) or "<li>記録なし</li>"
    memo = document.split('<section id="memo"><h2>対話メモ（静的表示）</h2>', 1)[1].split('</section></main>', 1)[0]
    return (
        "<style>\n" + css + "\nmain{padding:12px 4px}h2{margin-top:8px}details{margin-top:12px}summary{cursor:pointer}\n</style>\n"
        + '<main><p>' + html.escape(data["summary"]) + '</p><p class="muted">' + html.escape(data["provenance"]) + '</p>'
        + player + '<details><summary>決定事項・棄却した枝</summary><ul>' + decisions + '</ul></details>'
        + '<details><summary>対話メモ（全文）</summary>' + memo + '</details></main>\n'
        + '<script>\nwindow.PLATON_EVENTS = ' + events + ';\n</script>\n<script>\n' + js + '\n</script>\n'
    )


def main():
    if len(sys.argv) != 2:
        print("Error: expected input JSON.\nUsage: python3 -B inline.py INPUT.json\nExample: python3 -B inline.py replay.json\nWrites the self-contained inline player to stdout.", file=sys.stderr)
        return 2
    try:
        data = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
        sys.stdout.write(fragment(data))
    except (OSError, ValueError, IndexError, KeyError) as exc:
        print(f"Error: {exc}. Check the input and retry.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
