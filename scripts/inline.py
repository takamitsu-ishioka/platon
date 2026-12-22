"""Generate a standalone HTML fragment for inline PLATON playback."""
import copy
import html
import json
import sys
from pathlib import Path
from build import ASSETS, UI, linkify, render, render_audio_credit, render_images, serialize, validate
from media import inline_audio, inline_sources, load_audio, load_images

# Headings of the two collapsed parts, per page language.
DETAILS = {
    "ja": {"decisions": "決定事項・棄却した枝", "memo": "対話メモ（全文）"},
    "en": {"decisions": "Decisions and rejected branches", "memo": "Transcript (full text)"},
}


def fragment(data, root=None):
    validate(data)
    root = root if root is not None else Path.cwd()
    sources = inline_sources(load_images(data, root))
    sounds = inline_audio(load_audio(data, root))
    lang = data.get("lang", "ja")
    ui, details = UI[lang], DETAILS[lang]
    # Reuse the exact player markup and controls from the original template.
    document = render(data, sources)
    player = '<section id="replay">' + document.split('<section id="replay">', 1)[1].split('</section>', 1)[0] + '</section>'
    first = data["events"][0]
    fallback = '<div class="speaker">' + html.escape(first["speaker"]) + '</div><div class="line">' + linkify(first["text"]) + '</div>' + render_images(first, sources)
    player = player.replace('aria-label="' + ui["screen"] + '"></div>', 'aria-label="' + ui["screen"] + '">' + fallback + '</div>', 1)
    # Avoid executable markup in user-derived JSON embedded inside a script tag.
    inline_events = copy.deepcopy(data["events"])
    for event in inline_events:
        for image in event.get("images", []):
            image["src"] = sources[image["src"]]
        if "audio" in event:
            event["audio"] = {key: [dict(choice, src=sounds[choice["src"]]) for choice in value] if isinstance(value, list) else sounds[value] for key, value in event["audio"].items()}
    events = serialize(inline_events).rstrip().replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    css = (ASSETS / "style.css").read_text(encoding="utf-8")
    js = (ASSETS / "replay.js").read_text(encoding="utf-8")
    decisions = "".join("<li>" + html.escape(d) + "</li>" for d in data["decisions"]) or "<li>" + ui["no_decisions"] + "</li>"
    memo = document.split('<section id="memo"><h2>' + ui["memo_heading"] + '</h2>', 1)[1].split('</section></main>', 1)[0]
    return (
        "<style>\n" + css + "\nmain{padding:12px 4px}h2{margin-top:8px}details{margin-top:12px}summary{cursor:pointer}\n</style>\n"
        + '<main><p>' + html.escape(data["summary"]) + '</p><p class="muted">' + html.escape(data["provenance"]) + '</p>' + render_audio_credit(data)
        + player + '<details><summary>' + details["decisions"] + '</summary><ul>' + decisions + '</ul></details>'
        + '<details><summary>' + details["memo"] + '</summary>' + memo + '</details></main>\n'
        # The player reads the page language from the root element; a fragment has none of its own.
        + ('' if lang == "ja" else '<script>document.documentElement.lang = "' + lang + '";</script>\n')
        + '<script>\nwindow.PLATON_EVENTS = ' + events + ';\n</script>\n<script>\n' + js + '\n</script>\n'
    )


def main():
    if len(sys.argv) != 2:
        print("Error: expected input JSON.\nUsage: python3 -B inline.py INPUT.json\nExample: python3 -B inline.py replay.json\nWrites the self-contained inline player to stdout.", file=sys.stderr)
        return 2
    try:
        source = Path(sys.argv[1])
        data = json.loads(source.read_text(encoding="utf-8"))
        sys.stdout.write(fragment(data, source.parent))
    except (OSError, ValueError, IndexError, KeyError) as exc:
        print(f"Error: {exc}. Check the input and retry.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
