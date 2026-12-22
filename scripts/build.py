"""Generate a self-contained PLATON static view from edited JSON (standard library only)."""
import html
import json
import re
import sys
import zipfile
from pathlib import Path
from string import Template
from media import load_audio, load_images, validate_audio, validate_ref

ASSETS = Path(__file__).resolve().parent.parent / "assets"

# Interface wording per page language. The dialogue itself is never translated here.
UI = {
    "ja": {
        "tagline": "推論の「動くビュー」", "nav_replay": "動くビュー", "nav_memo": "対話メモ", "nav_decision": "決定事項",
        "notes": "解説", "show": "表示", "pause_at_note": "出たら一時停止", "speed": "速度",
        "first": "先頭へ", "play": "再生", "fast": "早送り", "back": "1 つ戻る", "forward": "1 つ進む",
        "seek": "再生位置", "screen": "対話の再生画面",
        "noscript": "再生にはJavaScriptが必要です。以下の静的対話メモはそのまま読めます。",
        "decision_heading": "決定事項と棄却した枝", "memo_heading": "対話メモ（静的表示）",
        "annotation": "解説（追加注釈）", "audio_credit": "音声", "no_decisions": "記録なし",
    },
    "en": {
        "tagline": "A moving view of reasoning", "nav_replay": "Replay", "nav_memo": "Transcript", "nav_decision": "Decisions",
        "notes": "Commentary", "show": "Show", "pause_at_note": "Pause when shown", "speed": "Speed",
        "first": "Back to start", "play": "Play", "fast": "Fast forward", "back": "Step back", "forward": "Step forward",
        "seek": "Replay position", "screen": "Dialogue replay",
        "noscript": "Replay needs JavaScript. The static transcript below is readable as is.",
        "decision_heading": "Decisions and rejected branches", "memo_heading": "Transcript (static)",
        "annotation": "Commentary", "audio_credit": "Audio", "no_decisions": "None recorded",
    },
}

CARD_URL = re.compile(r"https://[A-Za-z0-9.-]+(/[A-Za-z0-9._~-]+)*/", re.ASCII)


def nonempty(value, where):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{where}: expected a nonempty string")
    return value


def validate(data):
    required = {"title", "date_label", "summary", "provenance", "decisions", "events"}
    if not isinstance(data, dict) or not required <= data.keys() or data.keys() - required - {"lang", "card", "audio_credit"}:
        raise ValueError(f"root: expected exactly {sorted(required)} and optionally lang, card and audio_credit")
    if "lang" in data and data["lang"] not in UI:
        raise ValueError(f"lang: expected one of {sorted(UI)}")
    if "card" in data:
        card = data["card"]
        if not isinstance(card, dict) or card.keys() != {"url", "image"}:
            raise ValueError("card: expected exactly url and image")
        if not isinstance(card["url"], str) or not CARD_URL.fullmatch(card["url"]):
            raise ValueError("card.url: expected the public https URL of the page folder, ending in /")
        validate_ref(card["image"], "card.image")
        if not card["image"]["src"].endswith(".png"):
            raise ValueError("card.image.src: expected a PNG (link cards do not show SVG)")
    for key in required - {"decisions", "events"}:
        nonempty(data[key], key)
    if not isinstance(data["decisions"], list):
        raise ValueError("decisions: expected an array")
    for i, value in enumerate(data["decisions"]):
        nonempty(value, f"decisions[{i}]")
    if not isinstance(data["events"], list) or not data["events"]:
        raise ValueError("events: expected a nonempty array")
    for i, event in enumerate(data["events"]):
        if not isinstance(event, dict) or not {"speaker", "text"} <= event.keys() or event.keys() - {"speaker", "text", "commentary", "images", "hold_ms", "strong", "audio"}:
            raise ValueError(f"events[{i}]: invalid event fields")
        for key, value in event.items():
            if key == "images":
                if not isinstance(value, list):
                    raise ValueError(f"events[{i}].images: expected an array")
                for j, image in enumerate(value):
                    validate_ref(image, f"events[{i}].images[{j}]")
            elif key == "audio":
                validate_audio(value, "commentary" in event, f"events[{i}].audio")
            elif key == "hold_ms":
                if type(value) is not int or not 1 <= value <= 60000:
                    raise ValueError(f"events[{i}].hold_ms: expected an integer from 1 to 60000")
            elif key == "strong":
                if value is not True:
                    raise ValueError(f"events[{i}].strong: expected true (omit it otherwise)")
            else:
                nonempty(value, f"events[{i}].{key}")

    # Voice licenses commonly require a credit, so audio without one is an error.
    if any("audio" in event for event in data["events"]) != ("audio_credit" in data):
        raise ValueError("audio_credit: required when any event has audio, and only then")
    if "audio_credit" in data:
        nonempty(data["audio_credit"], "audio_credit")


def serialize(data):
    return json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n"


def render_images(event, image_sources=None):
    images = event.get("images", [])
    if not images:
        return ""
    sources = image_sources or {}
    return '<div class="event-images">' + "".join(
        '<img src="' + html.escape(sources.get(image["src"], image["src"]))
        + '" alt="' + html.escape(image["alt"]) + '">'
        for image in images
    ) + '</div>'


def render_card(data):
    """Link-card metadata for X and others. Nothing is loaded by the page itself."""
    if "card" not in data:
        return ""
    url, image = data["card"]["url"], data["card"]["image"]
    tags = [("property", "og:type", "article"), ("property", "og:site_name", "PLATON"),
            ("property", "og:title", data["title"]), ("property", "og:description", data["summary"]),
            ("property", "og:url", url), ("property", "og:image", url + image["src"]),
            ("property", "og:image:alt", image["alt"]), ("name", "twitter:card", "summary_large_image")]
    return "".join(f'<meta {kind}="{name}" content="{html.escape(value)}">' for kind, name, value in tags)


# A URL in speaker text becomes a link; everything else stays plain text.
# The same rule is in assets/replay.js (linkParts).
URL_RE = re.compile(r"https?://[^\s<>\"'\u3000-\uffff]+")
URL_TRAIL = ".,;:!?)]}"


def linkify(text):
    out, last = [], 0
    for match in URL_RE.finditer(text):
        url = match.group(0).rstrip(URL_TRAIL)
        if len(url) <= len("https://"):
            continue
        out.append(html.escape(text[last:match.start()]))
        out.append('<a href="' + html.escape(url) + '" target="_blank" rel="noopener">' + html.escape(url) + '</a>')
        last = match.start() + len(url)
    out.append(html.escape(text[last:]))
    return "".join(out)


def render_audio_credit(data):
    if "audio_credit" not in data:
        return ""
    label = UI[data.get("lang", "ja")]["audio_credit"]
    return '<p class="muted">' + html.escape(label + ": " + data["audio_credit"]) + '</p>'


def render(data, image_sources=None):
    esc = html.escape
    lang = data.get("lang", "ja")
    ui = UI[lang]
    memo = []
    for event in data["events"]:
        annotation = ""
        if "commentary" in event:
            annotation = '<h3>' + ui["annotation"] + '</h3><p>' + esc(event["commentary"]) + '</p>'
        memo.append('<section class="turn"><h3>' + esc(event["speaker"]) + ('</h3><p class="strong">' if event.get("strong") else '</h3><p>')
                    + linkify(event["text"]) + '</p>' + render_images(event, image_sources) + annotation + '</section>')
    decisions = "".join("<li>" + esc(d) + "</li>" for d in data["decisions"])
    if not decisions:
        decisions = "<li>" + ui["no_decisions"] + "</li>"
    template = Template((ASSETS / "index.html.template").read_text(encoding="utf-8"))
    return template.substitute(
        page_title=esc("PLATON — " + data["title"]),
        date_label=esc(data["date_label"]), title=esc(data["title"]),
        summary=esc(data["summary"]), provenance=esc(data["provenance"]),
        audio_credit=render_audio_credit(data),
        card=render_card(data), decisions=decisions, memo="\n".join(memo),
        lang=lang, **{k: esc(v) for k, v in ui.items() if k not in ("annotation", "no_decisions", "audio_credit")},
    )


def build(source, output):
    data = json.loads(source.read_text(encoding="utf-8"))
    validate(data)
    media = load_images(data, source.parent)
    media.update(load_audio(data, source.parent))
    entries = {
        "index.html": render(data).encode("utf-8"),
        "replay.json": serialize(data).encode("utf-8"),
        "replay_data.js": ("window.PLATON_EVENTS = " + serialize(data["events"]).rstrip() + ";\n").encode("utf-8"),
        "replay.js": (ASSETS / "replay.js").read_bytes(),
        "style.css": (ASSETS / "style.css").read_bytes(),
    }
    entries.update(sorted(media.items()))
    # Exclusive create; fixed order and timestamp for repeatable output bytes.
    with zipfile.ZipFile(output, "x", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, payload in entries.items():
            info = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            archive.writestr(info, payload)


def main():
    if len(sys.argv) != 3:
        print("Error: expected input JSON and a new output ZIP path.\nUsage: python3 build.py INPUT.json OUTPUT.zip\nExample: python3 build.py replay.json platon.zip\nGenerates an offline PLATON annotated replay.", file=sys.stderr)
        return 2
    try:
        build(Path(sys.argv[1]), Path(sys.argv[2]))
    except (OSError, ValueError, KeyError, zipfile.BadZipFile) as exc:
        print(f"Error: {exc}. Check input or choose a new output path.", file=sys.stderr)
        return 1
    print(f"Created {sys.argv[2]}. Verify ZIP and open index.html after extraction.", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
